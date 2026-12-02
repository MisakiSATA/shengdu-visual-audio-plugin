import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PyQt6.QtCore import QEventLoop, QTimer, QUrl, qInstallMessageHandler
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQuick import QQuickView, QQuickItem

ROOT = Path(__file__).resolve().parent
OUTDIR = Path("/tmp/soundroute-stress")
OUTDIR.mkdir(exist_ok=True)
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

def card_snapshot():
    cards = []
    for o in find_all("StreamCard"):
        stream = o.property("stream")
        cards.append({
            "index": stream.property("index") if stream else None,
            "title": o.property("title"),
            "origin": o.property("origin"),
            "device": o.property("deviceIndex"),
            "route": o.property("routeTitle"),
            "volume": o.property("volumeValue"),
            "muted": o.property("muted"),
            "active": o.property("active"),
            "streamCount": o.property("streamCount"),
            "visible": o.property("visible"),
        })
    return cards

def sink_snapshot():
    sinks = []
    for o in find_all("SinkCard"):
        sink = o.property("sink")
        sinks.append({
            "index": sink.property("index") if sink else None,
            "title": o.property("title"),
            "isDefault": o.property("isDefault"),
            "currentTarget": o.property("currentTarget"),
        })
    return sinks

def dump(label):
    root = view.rootObject()
    cards = card_snapshot()
    sinks = sink_snapshot()
    panel = root.property("panelItem")
    data = {
        "label": label,
        "inputCount": root.property("inputCount"),
        "sourceGroupCount": panel.property("sourceCount"),
        "sinkCount": root.property("sinkCount"),
        "cards": cards,
        "sinks": sinks,
    }
    print("STATE " + json.dumps(data, ensure_ascii=False), flush=True)
    return data

def pactl(*args):
    return subprocess.run(["pactl", *args], check=True, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout

def sink_index(name):
    out = pactl("list", "short", "sinks")
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[1] == name:
            return int(parts[0])
    raise RuntimeError(f"sink not found: {name}")

def stream_sink(stream_index):
    out = pactl("list", "sink-inputs")
    current = None
    for line in out.splitlines():
        if line.startswith("Sink Input #"):
            current = int(line.split("#", 1)[1])
        elif current == stream_index and line.strip().startswith("Sink:"):
            return int(line.split(":", 1)[1].strip())
    return None

def load_sink(name):
    return int(pactl("load-module", "module-null-sink", f"sink_name={name}",
                     "rate=48000", "channels=2",
                     f"sink_properties=device.description={name}").strip())

def start_stream(sink, app_name, stream_name):
    p = subprocess.Popen(
        ["pacat", "--playback", "--raw", "--device=" + sink,
         "--rate=48000", "--channels=2", "--format=float32le",
         "--stream-name=" + stream_name, "--client-name=" + stream_name,
         "--property=application.name=" + app_name,
         "--property=application.process.binary=soundroutetest"],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return p

def stop_stream(p):
    if p and p.poll() is None:
        p.terminate()
        try:
            p.wait(timeout=2)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(timeout=2)

def ensure_unique_cards(state):
    indexes = [c["index"] for c in state["cards"]]
    if len(indexes) != len(set(indexes)):
        raise AssertionError("duplicate stream cards: " + repr(indexes))
    if len(indexes) != state["sourceGroupCount"]:
        raise AssertionError(f"group card count {len(indexes)} != sourceCount {state['sourceGroupCount']}")
    visible = [c for c in state["cards"] if c["visible"]]
    if len(visible) != state["sourceGroupCount"]:
        raise AssertionError(f"visible group cards {len(visible)} != sourceCount {state['sourceGroupCount']}")

mods = []
streams = []
try:
    wait(1800)
    baseline = dump("baseline")
    ensure_unique_cards(baseline)

    modA = load_sink("sr_stress_a")
    mods.append(modA)
    modB = load_sink("sr_stress_b")
    mods.append(modB)
    wait(500)
    sinkA = sink_index("sr_stress_a")
    sinkB = sink_index("sr_stress_b")

    pA = start_stream("sr_stress_a", "SoundRouteStressA", "Stress A")
    streams.append(pA)
    wait(1000)
    s1 = dump("added-A")
    ensure_unique_cards(s1)
    assert any(c["origin"] == "Soundroutetest" and c["title"] == "SoundRouteStressA" for c in s1["cards"]), "A card missing"

    pB = start_stream("sr_stress_a", "SoundRouteStressB", "Stress B")
    streams.append(pB)
    wait(1000)
    s2 = dump("added-B")
    ensure_unique_cards(s2)

    # Two streams with the same app name, mirroring YesPlayMusic's duplicate streams.
    pD1 = start_stream("sr_stress_a", "SoundRouteDup", "Dup 1")
    streams.append(pD1)
    wait(700)
    pD2 = start_stream("sr_stress_b", "SoundRouteDup", "Dup 2")
    streams.append(pD2)
    wait(1000)
    s3 = dump("added-duplicate-app")
    ensure_unique_cards(s3)
    dup_cards = [c for c in s3["cards"] if c["title"] == "SoundRouteDup" and c["visible"]]
    assert len(dup_cards) == 1 and dup_cards[0]["streamCount"] == 2, \
        f"expected one grouped duplicate-app card, got {dup_cards}"
    print("DUP-CARDS " + json.dumps(dup_cards, ensure_ascii=False), flush=True)

    # Route the first duplicate stream from sink A to sink B through the panel's own route function.
    panel = view.rootObject().property("panelItem")
    card_objs = find_all("StreamCard")
    dup_obj = next(o for o in card_objs if o.property("title") == "SoundRouteDup")
    sink_objs = find_all("SinkCard")
    target_obj = next(o for o in sink_objs if o.property("sink") and o.property("sink").property("index") == sinkB)
    stream_obj = dup_obj.property("stream")
    stream_idx = stream_obj.property("index")
    before_route = stream_sink(stream_idx)
    panel.selectSource(stream_obj)
    wait(250)
    selected_state = dump("selected-duplicate")
    panel.routeSelectedTo(target_obj.property("sink"))
    wait(600)
    after_route = stream_sink(stream_idx)
    routed_state = dump("routed-duplicate")
    assert before_route == sinkA, f"expected test stream on A, got {before_route}"
    assert after_route == sinkB, f"expected test stream on B, got {after_route}"
    print(f"ROUTE {stream_idx}: {before_route} -> {after_route}", flush=True)

    # Remove first duplicate; the second stream and other cards must remain correctly mapped.
    stop_stream(pD1)
    wait(900)
    s4 = dump("removed-dup-1")
    ensure_unique_cards(s4)
    remaining_dup = [c for c in s4["cards"] if c["title"] == "SoundRouteDup" and c["visible"]]
    assert len(remaining_dup) == 1 and remaining_dup[0]["streamCount"] == 1, \
        f"grouped duplicate did not collapse to one stream: {remaining_dup}"

    # Remove B; remaining cards must still be correct.
    stop_stream(pB)
    wait(900)
    s5 = dump("removed-B")
    ensure_unique_cards(s5)

    view.grabWindow().save(str(OUTDIR / "final.png"))
    print("CAPTURE " + str(OUTDIR / "final.png"), flush=True)
    print("QML-ERRORS " + json.dumps(QML_ERRORS, ensure_ascii=False), flush=True)
    print("STRESS-PASS", flush=True)
finally:
    for p in streams:
        stop_stream(p)
    wait(400)
    for mod in mods:
        try:
            pactl("unload-module", str(mod))
        except Exception as exc:
            print("CLEANUP-MODULE-FAIL", mod, exc, file=sys.stderr)
    print("CLEANED", flush=True)
