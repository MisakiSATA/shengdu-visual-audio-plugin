#!/usr/bin/env bash
# One-command, fully offscreen pre-flight check for SoundRoute.
#
# Runs:
#   1. qmllint on every applet QML file
#   2. msgfmt --check on every po/*.po catalog (when catalogs exist)
#   3. the offscreen preview render through scripts/preview.sh
#
# It never opens a window, never touches audio routing, and never runs the
# audio regression tests from tests/.
#
# Usage:
#   ./scripts/check.sh                 # all checks
#   ./scripts/check.sh --no-preview    # skip rendering (e.g. no PyQt6)
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLUGIN_DIR="$ROOT/plugin/com.misakisata.soundroute"

export QT_QPA_PLATFORM=offscreen
export QT_QUICK_BACKEND=software
export KDE_FULL_SESSION=true
export KDE_SESSION_VERSION=6
export XDG_CURRENT_DESKTOP=KDE
export QT_QPA_PLATFORMTHEME=KDE

RUN_PREVIEW=1
for arg in "$@"; do
    case "$arg" in
        --no-preview) RUN_PREVIEW=0 ;;
        -h|--help)
            sed -n '2,16p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
            exit 0
            ;;
        *)
            echo "Unknown option: $arg" >&2
            exit 2
            ;;
    esac
done

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/soundroute-check.XXXXXX")"
cleanup() {
    rm -rf "$TMP_DIR"
}
trap cleanup EXIT

FAILED=0
SKIPPED=0

pass() {
    printf '  \033[32mPASS\033[0m %s\n' "$1"
}

skip() {
    printf '  \033[33mSKIP\033[0m %s\n' "$1"
    SKIPPED=$((SKIPPED + 1))
}

fail() {
    printf '  \033[31mFAIL\033[0m %s\n' "$1"
    FAILED=$((FAILED + 1))
}

echo "SoundRoute pre-flight check"
echo

# --- 1. QML lint -----------------------------------------------------------
echo "[1/3] QML lint"
shopt -s nullglob
QML_FILES=("$PLUGIN_DIR"/contents/ui/*.qml)
if [ -d "$ROOT/tests" ]; then
    QML_FILES+=("$ROOT"/tests/*.qml)
fi
if [ "${#QML_FILES[@]}" -eq 0 ]; then
    fail "no QML files found under $PLUGIN_DIR/contents/ui"
elif ! command -v qmllint >/dev/null 2>&1; then
    fail "qmllint is missing (install qt6-declarative)"
elif qmllint "${QML_FILES[@]}"; then
    pass "qmllint: ${#QML_FILES[@]} QML files"
else
    fail "qmllint reported errors"
fi
echo

# --- 2. Translation catalogs ----------------------------------------------
echo "[2/3] Translation catalogs"
PO_FILES=("$ROOT"/po/*.po)
if [ "${#PO_FILES[@]}" -eq 0 ]; then
    skip "no po/*.po catalogs yet"
elif ! command -v msgfmt >/dev/null 2>&1; then
    fail "msgfmt is missing (install gettext)"
else
    PO_OK=1
    for po in "${PO_FILES[@]}"; do
        if msgfmt --check -o "$TMP_DIR/check.mo" "$po"; then
            echo "    ok: ${po#"$ROOT"/}"
        else
            echo "    invalid: ${po#"$ROOT"/}" >&2
            PO_OK=0
        fi
    done
    if [ "$PO_OK" -eq 1 ]; then
        pass "msgfmt --check: ${#PO_FILES[@]} catalogs"
    else
        fail "msgfmt --check rejected at least one catalog"
    fi
fi
echo

# --- 3. Offscreen preview --------------------------------------------------
echo "[3/3] Offscreen preview"
if [ "$RUN_PREVIEW" -eq 0 ]; then
    skip "disabled by --no-preview"
elif ! python3 -I -c 'import PyQt6.QtQuick' >/dev/null 2>&1; then
    fail "PyQt6 is missing (install python-pyqt6, or use --no-preview)"
elif SOUNDROUTE_PREVIEW_OUT="$TMP_DIR/preview.png" \
        "$ROOT/scripts/preview.sh" "$TMP_DIR/preview.png" >"$TMP_DIR/preview.log" 2>&1; then
    tail -n 2 "$TMP_DIR/preview.log" | sed 's/^/    /'
    pass "offscreen render ($(wc -c < "$TMP_DIR/preview.png") bytes)"
else
    sed 's/^/    /' "$TMP_DIR/preview.log" >&2
    fail "offscreen preview failed"
fi
echo

if [ "$FAILED" -eq 0 ]; then
    if [ "$SKIPPED" -eq 0 ]; then
        echo "Result: PASS"
    else
        echo "Result: PASS (${SKIPPED} skipped)"
    fi
    exit 0
fi

echo "Result: FAIL (${FAILED} failed, ${SKIPPED} skipped)"
exit 1
