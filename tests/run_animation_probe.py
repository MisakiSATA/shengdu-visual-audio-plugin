import os
import subprocess
import sys
import time
from pathlib import Path

from PyQt6.QtCore import QEventLoop, QTimer, QUrl, qInstallMessageHandler
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQuick import QQuickView, QQuickItem

ROOT = Path(__file__).resolve().parent
ERRORS = []

def handler(mode, context, message):
    if any(token in message for token in ("Error", "error", "Invalid", "undefined", "Unable", "Cannot", "TypeError")):
        ERRORS.append(message)
        print("QML:", message, flush=True)

qInstallMessageHandler(handler)
app = QGuiApplication(sys.argv)
view = QQuickView()
view.setSource(QUrl.fromLocalFile(str(ROOT / "live_panel_test.qml")))
if view.status() == QQuickView.Status.Error:
    for error in view.errors():
        print(error.toString(), file=sys.stderr)
    sys.exit(1)
view.show()

def wait(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()

def walk(obj):
    yield obj
    if isinstance(obj, QQuickItem):
        for child in obj.childItems():
            yield from walk(child)

def find_all(prefix):
    return [o for o in walk(view.rootObject()) if o.metaObject().className().startswith(prefix)]

def pactl(*args):
    return subprocess.run(["pactl", *args], check=True, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout

def find_stream_index(app_name):
    for block in pactl("list", "sink-inputs").split("\n\n"):
        if f'application.name = "{app_name}"' in block:
            return int(block.split("Sink Input #", 1)[1].split("\n", 1)[0])
    raise RuntimeError("stream not found")

mods = []
streams = []
try:
    wait(1400)
    mod = int(pactl("load-module", "module-null-sink", "sink_name=sr_anim_test",
                    "rate=48000", "channels=2").strip())
    mods.append(mod)
    wait(300)
    app_name = f"SoundRouteAnim{os.getpid()}"
    p = subprocess.Popen(
        ["pacat", "--playback", "--raw", "--device=sr_anim_test",
         "--rate=48000", "--channels=2", "--format=float32le",
         "--stream-name=Anim Test", "--client-name=Anim Test",
         "--property=application.name=" + app_name,
         "--property=application.process.binary=soundroutetest"],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    streams.append(p)
    wait(1000)
    card = next(o for o in find_all("StreamCard") if o.property("title") == app_name)
    bars = next(o for o in walk(card) if o.metaObject().className().startswith("AudioBars"))
    rectangles = [o for o in walk(bars) if o.metaObject().className().startswith("QQuickRectangle")
                  and abs(o.width() - 2.2) < 0.01]
    h0 = [round(o.height(), 2) for o in rectangles]
    wait(260)
    h1 = [round(o.height(), 2) for o in rectangles]
    print("BARS-ACTIVE", bars.property("active"), "H0", h0, "H1", h1, flush=True)
    if h0 == h1:
        print("ANIMATION-FAIL: bar heights did not change", flush=True)
        sys.exit(2)

    panel = view.rootObject().property("panelItem")
    panel.setProperty("animationsEnabled", False)
    wait(200)
    print("BARS-WHEN-CLOSED", bars.property("active"), flush=True)
    if bars.property("active"):
        print("ANIMATION-GATING-FAIL", flush=True)
        sys.exit(9)
    panel.setProperty("animationsEnabled", True)
    wait(200)
    if not bars.property("active"):
        print("ANIMATION-RESUME-FAIL", flush=True)
        sys.exit(10)
    # Mute the test stream and confirm bars stop at the inactive height.
    pactl("set-sink-input-mute", str(find_stream_index(app_name)), "1")
    wait(500)
    print("BARS-MUTED-ACTIVE", bars.property("active"), flush=True)
    if bars.property("active"):
        print("ANIMATION-FAIL: bars still active after mute", flush=True)
        sys.exit(3)
    print("QML-ERRORS", ERRORS, flush=True)
    print("ANIMATION-PASS", flush=True)
finally:
    for p in streams:
        if p.poll() is None:
            p.terminate()
            try: p.wait(timeout=2)
            except subprocess.TimeoutExpired: p.kill()
    wait(300)
    for mod in mods:
        try: pactl("unload-module", str(mod))
        except Exception as exc: print("CLEANUP", exc, file=sys.stderr)
    print("CLEANED", flush=True)
