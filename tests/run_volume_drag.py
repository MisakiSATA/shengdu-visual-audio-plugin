import json
import os
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QEventLoop, QPoint, QPointF, QTimer, QUrl, Qt, qInstallMessageHandler
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQuick import QQuickView, QQuickItem
from PyQt6.QtTest import QTest

ROOT = Path(__file__).resolve().parent
QML_ERRORS = []

def handler(mode, context, message):
    if any(token in message for token in ("Error", "error", "Invalid", "undefined", "Unable", "Cannot", "TypeError", "not declared", "deprecated")):
        QML_ERRORS.append(message)
        print("QML:", message, flush=True)

qInstallMessageHandler(handler)
app = QGuiApplication(sys.argv)
view = QQuickView()
view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
view.resize(940, 620)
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

def scene_xy(item, fx, fy):
    p = item.mapToScene(QPointF(item.width() * fx, item.height() * fy))
    return QPoint(int(round(p.x())), int(round(p.y())))

def pactl(*args):
    return subprocess.run(["pactl", *args], check=True, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout

def load_sink(name):
    return int(pactl("load-module", "module-null-sink", f"sink_name={name}",
                     "rate=48000", "channels=2",
                     f"sink_properties=device.description={name}").strip())

def stream_volume(idx):
    current = None
    for line in pactl("list", "sink-inputs").splitlines():
        if line.startswith("Sink Input #"):
            current = int(line.split("#", 1)[1])
        elif current == idx and line.strip().startswith("Volume:"):
            pct = line.split("%")[0].split()[-3] if False else None
            # e.g. front-left: 65536 / 100% / 0.00 dB, ...
            import re
            m = re.search(r"(\d+)%", line)
            return int(m.group(1)) if m else None
    return None

def find_stream_index(app_name):
    for block in pactl("list", "sink-inputs").split("\n\n"):
        if f'application.name = "{app_name}"' in block:
            return int(block.split("Sink Input #", 1)[1].split("\n", 1)[0])
    return None

mods = []
streams = []
try:
    wait(1600)
    mod = load_sink("sr_vol_test")
    mods.append(mod)
    wait(400)
    app_name = f"SoundRouteVolume{os.getpid()}"
    p = subprocess.Popen(
        ["pacat", "--playback", "--raw", "--device=sr_vol_test",
         "--rate=48000", "--channels=2", "--format=float32le",
         "--stream-name=Volume Test", "--client-name=Volume Test",
         "--property=application.name=" + app_name,
         "--property=application.process.binary=soundroutetest"],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    streams.append(p)
    wait(900)
    stream_idx = find_stream_index(app_name)
    print("STREAM", stream_idx, "initial-volume", stream_volume(stream_idx), flush=True)

    card = next(o for o in find_all("StreamCard") if o.property("title") == app_name)
    bars = [o for o in walk(card) if o.metaObject().className().startswith("VolumeBar")]
    print("VOLUME-BARS", len(bars), flush=True)
    bar = bars[0]

    start = scene_xy(bar, 0.85, 0.5)
    end = scene_xy(bar, 0.20, 0.5)
    print("DRAG", start.x(), start.y(), "->", end.x(), end.y(), flush=True)
    QTest.mousePress(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    for i in range(1, 8):
        x = start.x() + (end.x() - start.x()) * i // 7
        y = start.y()
        QTest.mouseMove(view, QPoint(x, y), 20)
        wait(25)
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
    wait(700)
    final = stream_volume(stream_idx)
    print("FINAL-VOLUME", final, "CARD-VALUE", card.property("volumeValue"), flush=True)

    # Click mute on the same test card and verify.
    mute_area = next((o for o in walk(card) if o.metaObject().className().startswith("QQuickMouseArea")
                      and o.property("Accessible.name") in ("静音", "取消静音")), None)
    # Accessible.name is not a QObject property in this context; use coordinate instead.
    # mute button sits at x=22, y=height-17 relative to card.
    mute_pt = scene_xy(card, 22.0 / card.width(), (card.height() - 17.0) / card.height())
    print("MUTE-CLICK", mute_pt.x(), mute_pt.y(), flush=True)
    QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, mute_pt)
    wait(500)
    muted = "Mute: yes" in pactl("list", "sink-inputs").split(f"Sink Input #{stream_idx}", 1)[1].split("Sink Input #", 1)[0]
    print("MUTED", muted, "CARD-MUTED", card.property("muted"), flush=True)
    print("QML-ERRORS", json.dumps(QML_ERRORS, ensure_ascii=False), flush=True)
    if not final or final > 60 or not muted:
        print("VOLUME-INTERACTION-FAIL", flush=True)
        sys.exit(2)
    print("VOLUME-INTERACTION-PASS", flush=True)
finally:
    for p in streams:
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(timeout=2)
            except subprocess.TimeoutExpired:
                p.kill()
    wait(300)
    for mod in mods:
        try:
            pactl("unload-module", str(mod))
        except Exception as exc:
            print("CLEANUP-FAIL", exc, file=sys.stderr)
    print("CLEANED", flush=True)
