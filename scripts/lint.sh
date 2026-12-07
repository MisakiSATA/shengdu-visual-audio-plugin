#!/usr/bin/env bash
# Lint every QML file with the Qt 6 qmllint.
#
# Qt 5 and Qt 6 both ship a "qmllint"; on distributions that keep the Qt 6
# tools out of PATH (Arch and Fedora put them in /usr/lib/qt6/bin) a bare
# "qmllint" call silently picks the wrong one. Resolve the Qt 6 tool first and
# fail loudly when only an older one is available.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [ -n "${QMLLINT:-}" ]; then
    LINT="$QMLLINT"
elif [ -x /usr/lib/qt6/bin/qmllint ]; then
    LINT=/usr/lib/qt6/bin/qmllint
elif [ -x /usr/lib64/qt6/bin/qmllint ]; then
    LINT=/usr/lib64/qt6/bin/qmllint
elif command -v qmllint >/dev/null 2>&1; then
    LINT="$(command -v qmllint)"
else
    echo "qmllint was not found; install the Qt 6 declarative tools." >&2
    exit 1
fi

VERSION="$("$LINT" --version 2>/dev/null | head -n 1 || true)"
case "$VERSION" in
    *" 6."*) ;;
    *) echo "error: $LINT reports '$VERSION'; Qt 6 qmllint is required." >&2
       exit 1 ;;
esac

FILES=(
    "$ROOT"/plugin/com.misakisata.soundroute/contents/ui/*.qml
    "$ROOT"/tests/*.qml
)

"$LINT" "${FILES[@]}"
echo "QML lint passed ($VERSION, ${#FILES[@]} files)."
