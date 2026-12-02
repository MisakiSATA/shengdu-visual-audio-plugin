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
ERRORS = []

def handler(mode, context, message):
    if any(token in message for token in ("Error", "error", "Invalid", "undefined", "Unable", "Cannot", "TypeError")):
        ERRORS.append(message)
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

def sink_index(name):
    for line in pactl("list", "short", "sinks").splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[1] == name:
            return int(parts[0])
    raise RuntimeError("sink not found " + name)

def sink_inputs(app_name):
    result = []
    for block in pactl("list", "sink-inputs").split("\n\n"):
        if f'application.name = "{app_name}"' not in block:
            continue
        idx = int(block.split("Sink Input #", 1)[1].split("\n", 1)[0])
        sink = int(block.split("\n\tSink: ", 1)[1].split("\n", 1)[0])
        result.append((idx, sink))
    return result

def find_stream_indexes(app_name):
    return [idx for idx, _ in sink_inputs(app_name)]

def stream_volumes(app_name):
    values = []
    for block in pactl("list", "sink-inputs").split("\n\n"):
        if f'application.name = "{app_name}"' not in block:
            continue
        import re
        m = re.search(r"Volume:.*?(\d+)%", block)
        values.append(int(m.group(1)) if m else None)
    return values

def muted_states(app_name):
    states = []
    for block in pactl("list", "sink-inputs").split("\n\n"):
        if f'application.name = "{app_name}"' not in block:
            continue
        states.append("Mute: yes" in block)
    return states

def start_stream(sink, app_name, name):
    return subprocess.Popen(
        ["pacat", "--playback", "--raw", "--device=" + sink,
         "--rate=48000", "--channels=2", "--format=float32le",
         "--stream-name=" + name, "--client-name=" + name,
         "--property=application.name=" + app_name,
         "--property=application.process.binary=soundroutetest"],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

def stop_stream(p):
    if p and p.poll() is None:
        p.terminate()
        try:
            p.wait(timeout=2)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(timeout=2)

mods = []
streams = []
try:
    wait(1400)
    mod = int(pactl("load-module", "module-null-sink", "sink_name=sr_dup_a",
                    "rate=48000", "channels=2").strip())
    mods.append(mod)
    wait(300)
    sinkA = sink_index("sr_dup_a")
    existing = [int(line.split("\t")[0]) for line in pactl("list", "short", "sinks").splitlines()
                if len(line.split("\t")) >= 2 and line.split("\t")[1] != "sr_dup_a"]
    if not existing:
        raise RuntimeError("no existing sink to use as target")
    target1 = existing[0]
    target2 = existing[1] if len(existing) > 1 else existing[0]

    def sink_name_for(index):
        for line in pactl("list", "short", "sinks").splitlines():
            parts = line.split("\t")
            if len(parts) >= 2 and int(parts[0]) == index:
                return parts[1]
        return ""

    app_name = f"SoundRouteDupLive{os.getpid()}"
    saved_targets = {
        app_name.lower() + "|soundroutetest": {
            "index": target1,
            "name": sink_name_for(target1)
        }
    }
    root = view.rootObject()
    root.property("fakeConfigItem").setProperty("routeTargets", json.dumps(saved_targets))
    root.property("panelItem").loadRouteTargets()
    for n in (1, 2):
        streams.append(start_stream("sr_dup_a", app_name, f"Duplicate {n}"))
    wait(1200)

    panel = view.rootObject().property("panelItem")
    loaded = sink_inputs(app_name)
    print("LOADED-ROUTES", loaded, "expected-sink", target1, flush=True)
    if len(loaded) != 2 or any(sink != target1 for _, sink in loaded):
        print("ROUTE-PERSIST-LOAD-FAIL", flush=True)
        sys.exit(12)
    cards = [o for o in find_all("StreamCard") if o.property("title") == app_name]
    visible_cards = [o for o in cards if o.property("visible")]
    print("GROUP", "raw-cards", len(cards), "visible", len(visible_cards),
          "sourceCount", panel.property("sourceCount"),
          "streamCount", visible_cards[0].property("streamCount") if visible_cards else None,
          "sinks", sink_inputs(app_name), flush=True)
    if len(visible_cards) != 1 or panel.property("sourceCount") != 1:
        print("GROUPING-FAIL", flush=True)
        sys.exit(2)
    if visible_cards[0].property("streamCount") != 2:
        print("STREAM-COUNT-FAIL", flush=True)
        sys.exit(3)

    view.grabWindow().save("/tmp/soundroute-grouped.png")
    source_card = visible_cards[0]
    sink_cards = find_all("SinkCard")
    target_card = next(o for o in sink_cards if o.property("sink")
                       and o.property("sink").property("index") == target1)

    QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                     scene_center(source_card))
    wait(350)
    view.grabWindow().save("/tmp/soundroute-grouped-selected.png")
    QTest.mouseMove(view, scene_center(target_card), 80)
    wait(250)
    view.grabWindow().save("/tmp/soundroute-grouped-hover.png")
    QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                     scene_center(target_card))
    wait(700)

    routed = sink_inputs(app_name)
    print("ROUTED-ALL", routed, "expected-sink", target1, flush=True)
    saved = json.loads(view.rootObject().property("savedRoutes") or "{}")
    print("SAVED-ROUTES", saved, flush=True)
    if not saved:
        print("ROUTE-PERSIST-SAVE-FAIL", flush=True)
        sys.exit(11)
    if len(routed) != 2 or any(sink != target1 for _, sink in routed):
        print("DUPLICATE-ROUTE-FAIL", flush=True)
        sys.exit(4)

    # A new stream from the same app should inherit the chosen target.
    streams.append(start_stream("sr_dup_a", app_name, "Duplicate 3"))
    wait(1300)
    routed_new = sink_inputs(app_name)
    print("NEW-STREAM-AUTO-ROUTE", routed_new, "expected-sink", target1, flush=True)
    if len(routed_new) != 3 or any(sink != target1 for _, sink in routed_new):
        print("NEW-STREAM-ROUTE-FAIL", flush=True)
        sys.exit(5)

    # Route the whole group again to a second sink.
    if target2 != target1:
        QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                         scene_center(source_card))
        wait(300)
        target_card2 = next(o for o in find_all("SinkCard") if o.property("sink")
                            and o.property("sink").property("index") == target2)
        QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                         scene_center(target_card2))
        wait(700)
        routed_again = sink_inputs(app_name)
        print("ROUTED-ALL-AGAIN", routed_again, "expected-sink", target2, flush=True)
        if any(sink != target2 for _, sink in routed_again):
            print("SECOND-ROUTE-FAIL", flush=True)
            sys.exit(6)

    # Grouped volume and mute should apply to every stream in the app group.
    source_card = next(o for o in find_all("StreamCard")
                       if o.property("title") == app_name and o.property("visible"))
    bars = [o for o in walk(source_card) if o.metaObject().className().startswith("VolumeBar")]
    if bars:
        bar = bars[0]
        start = scene_center(bar)
        start = QPoint(int(round(bar.mapToScene(QPointF(bar.width() * 0.85, bar.height() / 2)).x())),
                       int(round(bar.mapToScene(QPointF(bar.width() * 0.85, bar.height() / 2)).y())))
        end = QPoint(int(round(bar.mapToScene(QPointF(bar.width() * 0.35, bar.height() / 2)).x())),
                     int(round(bar.mapToScene(QPointF(bar.width() * 0.35, bar.height() / 2)).y())))
        QTest.mousePress(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
        for i in range(1, 6):
            QTest.mouseMove(view, QPoint(start.x() + (end.x() - start.x()) * i // 5, start.y()), 20)
            wait(25)
        QTest.mouseRelease(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
        wait(700)
        volumes = stream_volumes(app_name)
        print("GROUP-VOLUMES", volumes, flush=True)
        if not volumes or any(v is None or v > 55 for v in volumes):
            print("GROUP-VOLUME-FAIL", flush=True)
            sys.exit(7)

        mute_pt = QPoint(int(round(source_card.mapToScene(QPointF(22, source_card.height() - 17)).x())),
                         int(round(source_card.mapToScene(QPointF(22, source_card.height() - 17)).y())))
        QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, mute_pt)
        wait(500)
        states = muted_states(app_name)
        print("GROUP-MUTED", states, flush=True)
        if not states or not all(states):
            print("GROUP-MUTE-FAIL", flush=True)
            sys.exit(8)

    print("QML-ERRORS", json.dumps(ERRORS, ensure_ascii=False), flush=True)
    print("DUPLICATE-ROUTE-PASS", flush=True)
finally:
    for p in streams:
        stop_stream(p)
    wait(400)
    for mod in mods:
        try:
            pactl("unload-module", str(mod))
        except Exception as exc:
            print("CLEANUP-FAIL", exc, file=sys.stderr)
    print("CLEANED", flush=True)
