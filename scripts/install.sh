#!/usr/bin/env bash
# Install or upgrade the SoundRoute applet for the current user.
#
# The applet is copied to a temporary staging directory, po/*.po catalogs are
# compiled into it with msgfmt, and the staged copy is handed to
# kpackagetool6. The source tree is never modified.
#
# This script never restarts plasmashell; it only prints a hint.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PACKAGE="$ROOT/plugin/com.misakisata.soundroute"
ID="com.misakisata.soundroute"
TRANSLATION_DOMAIN="plasma_applet_${ID}"

if ! command -v kpackagetool6 >/dev/null 2>&1; then
    echo "kpackagetool6 was not found. Install the 'kpackage' package first." >&2
    exit 1
fi

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/soundroute-install.XXXXXX")"
cleanup() {
    rm -rf "$TMP_DIR"
}
trap cleanup EXIT

STAGE="$TMP_DIR/$ID"
mkdir -p "$STAGE"
cp -a "$PACKAGE/." "$STAGE/"
# Only ship catalogs compiled from the current po/ tree.
rm -rf "$STAGE/contents/locale"

shopt -s nullglob
PO_FILES=("$ROOT"/po/*.po)

if [ "${#PO_FILES[@]}" -gt 0 ]; then
    if command -v msgfmt >/dev/null 2>&1; then
        LANGUAGES=()
        for po in "${PO_FILES[@]}"; do
            lang="$(basename "$po" .po)"
            locale_dir="$STAGE/contents/locale/$lang/LC_MESSAGES"
            mkdir -p "$locale_dir"
            msgfmt --check -o "$locale_dir/$TRANSLATION_DOMAIN.mo" "$po"
            LANGUAGES+=("$lang")
        done
        echo "Included translations: ${LANGUAGES[*]}"
    else
        echo "msgfmt (gettext) was not found; installing WITHOUT translations." >&2
        echo "Install the 'gettext' package and rerun to include them." >&2
    fi
else
    echo "No po/*.po catalogs found; installing without translations."
fi

if kpackagetool6 --type Plasma/Applet --upgrade "$STAGE" >/dev/null 2>&1; then
    echo "Updated SoundRoute (${ID})."
else
    kpackagetool6 --type Plasma/Applet --install "$STAGE"
    echo "Installed SoundRoute (${ID})."
fi

cat <<'TIP'

Next steps (your panel is not modified automatically):
  1. Right-click the panel -> Enter Edit Mode -> Add Widgets.
  2. Search for "SoundRoute" (or 声渡音频路由 in a Chinese locale)
     and drag it onto the panel.
  3. To keep it in the system tray instead: right-click the tray ->
     Configure System Tray -> Extra Items -> enable SoundRoute.
  4. Wheel on the icon adjusts volume, middle-click toggles mute,
     left-click opens the routing panel.

Plasma caches loaded QML. If an update still shows the old UI, restart
Plasma yourself (the installer never does this):
  systemctl --user restart plasma-plasmashell.service

Uninstall with: ./scripts/uninstall.sh
TIP
