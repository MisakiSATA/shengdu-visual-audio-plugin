"""Print translated strings through the real Ki18n QML context.

Run with LANGUAGE/LANG and XDG_DATA_HOME pointing at a prefix that contains
locale/<lang>/LC_MESSAGES/com.misakisata.soundroute.mo.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PyQt6.QtCore import qInstallMessageHandler

import harness as h


def handler(mode, context, message):
    if "RESULT|" in message:
        print(message.split("RESULT|", 1)[1], flush=True)
    elif "Error" in message or "error" in message:
        print("QML:", message, flush=True)


qInstallMessageHandler(handler)

view = h.load_view(h.ROOT / "i18n_probe.qml", width=100, height=100)
h.wait(400)
print("PROBE-DONE", flush=True)
