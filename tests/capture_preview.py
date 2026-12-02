"""Silent, offscreen preview renderer for the SoundRoute Plasma applet.

This is a development tool only. It loads the panel through QQuickView on the
offscreen QPA platform, using read-only KDE volume models plus mock playback
sources. No window appears and no audio state is changed.
"""
import os
import sys
from pathlib import Path

from PyQt6.QtCore import QPoint, QTimer, QUrl, Qt, qInstallMessageHandler
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQuick import QQuickView

qml = os.environ.get(
    "SOUNDROUTE_PREVIEW_QML",
    str(Path(__file__).resolve().parent / "preview.qml"),
)
out = os.environ.get(
    "SOUNDROUTE_PREVIEW_OUT",
    str(Path(__file__).resolve().parent / "preview-capture.png"),
)

_diagnostics = []

def message_handler(mode, context, message):
    if "Error" in message or "error" in message or "Invalid" in message:
        _diagnostics.append(message)

qInstallMessageHandler(message_handler)

app = QGuiApplication(sys.argv)
view = QQuickView()
view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
view.resize(940, 620)
view.setColor(Qt.GlobalColor.transparent)
view.setSource(QUrl.fromLocalFile(qml))
if view.status() == QQuickView.Status.Error:
    for error in view.errors():
        print(error.toString(), file=sys.stderr)
    sys.exit(1)

view.show()

def capture():
    image = view.grabWindow()
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(str(path))
    for line in _diagnostics:
        print("QML:", line, file=sys.stderr)
    print(f"{image.width()}x{image.height()} -> {path}")
    app.quit()

# Give the asynchronous PulseAudio/PipeWire models time to populate.
QTimer.singleShot(2200, capture)
app.exec()
