#!/usr/bin/env bash
# Remove the SoundRoute applet for the current user.
# This script never restarts plasmashell; it only prints a hint.
set -uo pipefail

ID="com.misakisata.soundroute"

if ! command -v kpackagetool6 >/dev/null 2>&1; then
    echo "kpackagetool6 was not found. Install the 'kpackage' package first." >&2
    exit 1
fi

if kpackagetool6 --type Plasma/Applet --remove "$ID"; then
    echo "Removed SoundRoute (${ID})."
else
    echo "SoundRoute (${ID}) is not installed, or removal failed."
fi

cat <<'TIP'

If a panel or the system tray still shows the applet, remove it from the
panel edit mode and restart Plasma yourself (this script never does):
  systemctl --user restart plasma-plasmashell.service
TIP
