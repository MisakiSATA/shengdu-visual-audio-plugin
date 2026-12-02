#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
qmllint "$ROOT"/plugin/com.misakisata.soundroute/contents/ui/*.qml
echo "QML lint passed."
