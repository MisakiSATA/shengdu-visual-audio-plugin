#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Render the panel offscreen: no window is shown and no audio is changed.
export QT_QPA_PLATFORM=offscreen
export QT_QUICK_BACKEND=software
export KDE_FULL_SESSION=true
export KDE_SESSION_VERSION=6
export XDG_CURRENT_DESKTOP=KDE
export QT_QPA_PLATFORMTHEME=KDE
export SOUNDROUTE_PREVIEW_QML="${SOUNDROUTE_PREVIEW_QML:-$ROOT/tests/preview.qml}"
export SOUNDROUTE_PREVIEW_OUT="${1:-$ROOT/tests/preview-capture.png}"

python3 -I "$ROOT/tests/capture_preview.py"
echo "Preview written to $SOUNDROUTE_PREVIEW_OUT"
