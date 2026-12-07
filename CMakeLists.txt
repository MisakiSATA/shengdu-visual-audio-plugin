# SPDX-License-Identifier: MIT
#
# Build/install rules for the SoundRoute Plasma applet.
#
# The applet is pure QML: "building" means staging the KPackage and compiling
# the gettext catalogs. No network access is needed; a C/C++ compiler is only
# probed when available, to use Plasma's own CMake install macros.
#
#   cmake -S . -B build -DCMAKE_INSTALL_PREFIX=/tmp/soundroute-prefix
#   cmake --build build
#   cmake --install build
#
# The installed tree is:
#   <prefix>/share/plasma/plasmoids/com.misakisata.soundroute/

cmake_minimum_required(VERSION 3.21)

set(PACKAGE_ID "com.misakisata.soundroute")
set(PACKAGE_SOURCE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/plugin/${PACKAGE_ID}")

if(NOT EXISTS "${PACKAGE_SOURCE_DIR}/metadata.json")
    message(FATAL_ERROR "Cannot find ${PACKAGE_SOURCE_DIR}/metadata.json")
endif()

# Keep the CMake project version in sync with the shipped KPlugin metadata.
file(READ "${PACKAGE_SOURCE_DIR}/metadata.json" METADATA_JSON)
string(JSON METADATA_ID GET "${METADATA_JSON}" KPlugin Id)
string(JSON METADATA_VERSION GET "${METADATA_JSON}" KPlugin Version)

if(NOT "${METADATA_ID}" STREQUAL "${PACKAGE_ID}")
    message(FATAL_ERROR
        "metadata.json declares Id '${METADATA_ID}', expected '${PACKAGE_ID}'")
endif()

project(SoundRoute VERSION "${METADATA_VERSION}" LANGUAGES NONE
        DESCRIPTION "Graphical PipeWire/PulseAudio routing applet for KDE Plasma 6")

include(GNUInstallDirs)

set(PACKAGE_STAGE_DIR "${CMAKE_CURRENT_BINARY_DIR}/package/${PACKAGE_ID}")
set(GLOBAL_LOCALE_DIR "${CMAKE_CURRENT_BINARY_DIR}/locale")
set(TRANSLATION_DOMAIN "plasma_applet_${PACKAGE_ID}")

# The package-local contents/locale catalog is what Plasma loads for the
# applet (domain plasma_applet_<plugin-id>). The extra copy under the standard
# locale directory is only a convenience for offscreen previews/tests that
# run outside plasmashell; the installed applet does not need it.
if(DEFINED KDE_INSTALL_LOCALEDIR AND NOT "${KDE_INSTALL_LOCALEDIR}" STREQUAL "")
    set(LOCALE_INSTALL_DIR "${KDE_INSTALL_LOCALEDIR}")
else()
    set(LOCALE_INSTALL_DIR "${CMAKE_INSTALL_LOCALEDIR}")
endif()

# ---------------------------------------------------------------------------
# Stage the package (source tree is never modified)
# ---------------------------------------------------------------------------

message(STATUS "Staging Plasma applet ${PACKAGE_ID} ${PROJECT_VERSION}")
file(REMOVE_RECURSE "${PACKAGE_STAGE_DIR}")
file(REMOVE_RECURSE "${GLOBAL_LOCALE_DIR}")
file(COPY "${PACKAGE_SOURCE_DIR}/" DESTINATION "${PACKAGE_STAGE_DIR}")

foreach(REQUIRED_FILE metadata.json contents/ui/main.qml)
    if(NOT EXISTS "${PACKAGE_STAGE_DIR}/${REQUIRED_FILE}")
        message(FATAL_ERROR "Staged package is incomplete: missing ${REQUIRED_FILE}")
    endif()
endforeach()

# ---------------------------------------------------------------------------
# Translations
#
# Plasma registers the domain plasma_applet_<plugin-id> for every applet and
# looks the catalog up in the package's contents/locale directory, so the
# .mo file name must be plasma_applet_<plugin-id>.mo. po/ is optional: when
# it does not exist yet the build still succeeds and only prints a note.
# ---------------------------------------------------------------------------

find_program(MSGFMT_EXECUTABLE NAMES msgfmt)
file(GLOB PO_FILES CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/po/*.po")

if(PO_FILES)
    if(NOT MSGFMT_EXECUTABLE)
        message(WARNING
            "Found gettext catalogs but msgfmt is not installed. "
            "Translations will NOT be built; install gettext to include them.")
    else()
        foreach(PO_FILE IN LISTS PO_FILES)
            get_filename_component(LANGUAGE "${PO_FILE}" NAME_WE)
            set(LOCALE_DIR
                "${PACKAGE_STAGE_DIR}/contents/locale/${LANGUAGE}/LC_MESSAGES")
            file(MAKE_DIRECTORY "${LOCALE_DIR}")

            set(MO_FILE "${LOCALE_DIR}/${TRANSLATION_DOMAIN}.mo")
            execute_process(
                COMMAND "${MSGFMT_EXECUTABLE}" --check --statistics
                        -o "${MO_FILE}" "${PO_FILE}"
                RESULT_VARIABLE MSGFMT_RESULT
                OUTPUT_VARIABLE MSGFMT_STDOUT
                ERROR_VARIABLE MSGFMT_STDERR)

            if(NOT MSGFMT_RESULT EQUAL 0)
                message(FATAL_ERROR
                    "msgfmt failed for ${PO_FILE}:\n${MSGFMT_STDERR}")
            endif()

            # The package copy is the primary, installed-applet catalog.
            # Also stage a copy under share/locale: it is not needed by the
            # applet, but lets offscreen previews/tests resolve the domain
            # outside plasmashell.
            set(GLOBAL_MO_DIR
                "${GLOBAL_LOCALE_DIR}/${LANGUAGE}/LC_MESSAGES")
            file(MAKE_DIRECTORY "${GLOBAL_MO_DIR}")
            file(COPY_FILE "${MO_FILE}"
                "${GLOBAL_MO_DIR}/${TRANSLATION_DOMAIN}.mo")

            set(MSGFMT_REPORT "${MSGFMT_STDOUT}${MSGFMT_STDERR}")
            string(STRIP "${MSGFMT_REPORT}" MSGFMT_REPORT)
            if(MSGFMT_REPORT STREQUAL "")
                set(MSGFMT_REPORT "compiled ${MO_FILE}")
            endif()
            message(STATUS "Translations ${LANGUAGE}: ${MSGFMT_REPORT}")
        endforeach()

        install(DIRECTORY "${GLOBAL_LOCALE_DIR}/"
                DESTINATION "${LOCALE_INSTALL_DIR}")
    endif()
else()
    message(STATUS
        "No po/*.po files found - skipping translations. "
        "The applet still installs and uses its source strings.")
endif()

# A no-op target so that the usual `cmake --build` step is meaningful and
# reports what was staged. Everything is prepared at configure time.
add_custom_target(soundroute ALL
    COMMAND ${CMAKE_COMMAND} -E echo
            "SoundRoute ${PROJECT_VERSION}: package staged in ${PACKAGE_STAGE_DIR}"
    VERBATIM)

# ---------------------------------------------------------------------------
# Install
#
# Prefer Plasma's own CMake macro (it lands in share/plasma/plasmoids), then
# KPackage's macro with the same destination, and fall back to a plain
# install(DIRECTORY) on systems without either framework.
# ---------------------------------------------------------------------------

# Qt's CMake config probes FindThreads and C++ sources, which need the C and
# C++ languages enabled. Enable them only when compilers exist; the applet
# itself is pure QML and installs with the plain install(DIRECTORY) fallback
# otherwise.
include(CheckLanguage)
check_language(C)
check_language(CXX)
if(CMAKE_C_COMPILER AND CMAKE_CXX_COMPILER)
    enable_language(C)
    enable_language(CXX)
endif()

# The Plasma/KPackage install macros need ECM. Probe it first so that a
# missing ECM produces our plain install(DIRECTORY) fallback instead of a
# hard failure inside the framework's CMake config.
find_package(ECM QUIET)

if(ECM_FOUND AND CMAKE_C_COMPILER AND CMAKE_CXX_COMPILER)
    find_package(Plasma QUIET)
elseif(NOT ECM_FOUND)
    message(STATUS
        "ECM not found: skipping the Plasma/KPackage CMake macro probes "
        "and using the install(DIRECTORY) fallback")
else()
    message(STATUS
        "No C/C++ compiler found: skipping the Plasma/KPackage CMake macro "
        "probes and using the install(DIRECTORY) fallback")
endif()

if(Plasma_FOUND AND COMMAND plasma_install_package)
    message(STATUS "Plasma CMake macros found: using plasma_install_package()")
    plasma_install_package("${PACKAGE_STAGE_DIR}" "${PACKAGE_ID}")
    set(PLASMOID_INSTALL_DIR
        "${CMAKE_INSTALL_PREFIX}/${KDE_INSTALL_DATADIR}/plasma/plasmoids/${PACKAGE_ID}")
else()
    if(ECM_FOUND AND CMAKE_C_COMPILER AND CMAKE_CXX_COMPILER)
        find_package(KF6Package QUIET)
    endif()
    if(KF6Package_FOUND AND COMMAND kpackage_install_package)
        message(STATUS
            "KPackage CMake macros found: using kpackage_install_package()")
        kpackage_install_package("${PACKAGE_STAGE_DIR}" "${PACKAGE_ID}"
                                 plasmoids plasma)
        set(PLASMOID_INSTALL_DIR
            "${CMAKE_INSTALL_PREFIX}/${KDE_INSTALL_DATADIR}/plasma/plasmoids/${PACKAGE_ID}")
    else()
        message(STATUS
            "Neither Plasma nor KPackage CMake macros found: "
            "falling back to install(DIRECTORY ...)")
        install(DIRECTORY "${PACKAGE_STAGE_DIR}/"
                DESTINATION
                    "${CMAKE_INSTALL_DATADIR}/plasma/plasmoids/${PACKAGE_ID}"
                PATTERN "*.qmlc" EXCLUDE)
        set(PLASMOID_INSTALL_DIR
            "${CMAKE_INSTALL_FULL_DATADIR}/plasma/plasmoids/${PACKAGE_ID}")
    endif()
endif()

message(STATUS "Install prefix: ${CMAKE_INSTALL_PREFIX}")
message(STATUS "Plasmoid install path: ${PLASMOID_INSTALL_DIR}")
