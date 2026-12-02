import json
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
    if any(token in message for token in ("Error", "error", "Invalid", "undefined", "Unable", "Cannot", "TypeError")):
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

def scene_center(item):
    p = item.mapToScene(QPointF(item.width() / 2, item.height() / 2))
    return QPoint(int(round(p.x())), int(round(p.y())))

def pactl(*args):
    return subprocess.run(["pactl", *args], check=True, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout

def load_sink(name):
    return int(pactl("load-module", "module-null-sink", f"sink_name={name}",
                     "rate=48000", "channels=2",
                     f"sink_properties=device.description={name}").strip())

def sink_index(name):
    for line in pactl("list", "short", "sinks").splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[1] == name:
            return int(parts[0])
    raise RuntimeError("sink not found " + name)

def stream_sink(idx):
    current = None
    for line in pactl("list", "sink-inputs").splitlines():
        if line.startswith("Sink Input #"):
            current = int(line.split("#", 1)[1])
        elif current == idx and line.strip().startswith("Sink:"):
            return int(line.split(":", 1)[1].strip())
    return None

def find_stream_index(app_name):
    current = None
    name = None
    mute = None
    for line in pactl("list", "sink-inputs").splitlines():
        if line.startswith("Sink Input #"):
            current = int(line.split("#", 1)[1])
            name = None
        elif "application.name = " in line:
            name = line.split('"')[1]
        elif current is not None and name == app_name:
            pass
    # easier: parse blocks
    for block in pactl("list", "sink-inputs").split("\n\n"):
        if f'application.name = "{app_name}"' in block:
            return int(block.split("Sink Input #", 1)[1].split("\n", 1)[0])
    return None

mods = []
streams = []
try:
    wait(1800)
    modA = load_sink("sr_click_a")
    mods.append(modA)
    wait(500)
    sinkA = sink_index("sr_click_a")
    existing = []
    for line in pactl("list", "short", "sinks").splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[1] not in ("sr_click_a",):
            existing.append(int(parts[0]))
    if not existing:
        raise RuntimeError("need at least one existing sink for click test")
    sinkB = existing[0]
    sinkC = sinkA  # route back to the temporary sink

    p = subprocess.Popen(
        ["pacat", "--playback", "--raw", "--device=sr_click_a",
         "--rate=48000", "--channels=2", "--format=float32le",
         "--stream-name=Click Test", "--client-name=Click Test",
         "--property=application.name=SoundRouteClick",
         "--property=application.process.binary=soundroutetest"],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    streams.append(p)
    wait(1000)
    stream_idx = find_stream_index("SoundRouteClick")
    print("TEST-STREAM", stream_idx, "sink", stream_sink(stream_idx), flush=True)

    cards = find_all("StreamCard")
    sinks = find_all("SinkCard")
    source_card = next(o for o in cards if o.property("title") == "SoundRouteClick")
    target_card = next(o for o in sinks if o.property("sink") and o.property("sink").property("index") == sinkB)
    panel = view.rootObject().property("panelItem")

    # Clicking a sink without a selected source must give feedback, not route anything.
    no_selection_pt = scene_center(target_card)
    QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, no_selection_pt)
    wait(350)
    print("NO-SELECTION-TOAST", panel.property("toastVisible"), panel.property("toastText"), flush=True)
    if not panel.property("toastVisible") or "应用模块" not in (panel.property("toastText") or ""):
        print("NO-SELECTION-FEEDBACK-FAIL", flush=True)
        sys.exit(4)

    print("CLICK-SOURCE", scene_center(source_card).x(), scene_center(source_card).y(), flush=True)
    QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, scene_center(source_card))
    wait(400)
    selected = panel.property("selectedStream")
    print("SELECTED", str(selected), selected.property("index") if selected else None, flush=True)
    view.grabWindow().save("/tmp/soundroute-selected-live.png")
    QTest.mouseMove(view, scene_center(target_card), 100)
    wait(300)
    view.grabWindow().save("/tmp/soundroute-selected-hover.png")

    print("CLICK-SINK", scene_center(target_card).x(), scene_center(target_card).y(), flush=True)
    QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, scene_center(target_card))
    wait(800)
    routed = stream_sink(stream_idx)
    print("ROUTED", routed, "expected", sinkB, flush=True)
    print("CARD-AFTER-1", source_card.property("deviceIndex"), source_card.property("routeTitle"), flush=True)
    if routed != sinkB:
        print("CLICK-ROUTE-FAIL", flush=True)
        sys.exit(2)

    # Select again and route back to Easy Effects; verifies repeated click flow.
    QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, scene_center(source_card))
    wait(400)
    target_card2 = next(o for o in sinks if o.property("sink") and o.property("sink").property("index") == sinkC)
    print("CLICK-SINK-2", scene_center(target_card2).x(), scene_center(target_card2).y(), flush=True)
    QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, scene_center(target_card2))
    wait(800)
    routed2 = stream_sink(stream_idx)
    print("ROUTED-2", routed2, "expected", sinkC, flush=True)
    print("CARD-AFTER-2", source_card.property("deviceIndex"), source_card.property("routeTitle"), flush=True)
    print("QML-ERRORS", json.dumps(QML_ERRORS, ensure_ascii=False), flush=True)
    if routed2 != sinkC:
        print("CLICK-ROUTE-FAIL-2", flush=True)
        sys.exit(3)
    print("CLICK-ROUTE-PASS", flush=True)
finally:
    if streams:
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
