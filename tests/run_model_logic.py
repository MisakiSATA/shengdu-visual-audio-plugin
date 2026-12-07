"""Offline model tests: saved targets, identity keys, keyboard fallback, M key.

No PipeWire and no audio devices are needed: mutable mock stream/sink objects
stand in for Plasma's PulseObject models, so an "external" route change is just
a property write, exactly like pavucontrol changing deviceIndex.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import harness as h

view = h.load_view(h.ROOT / "mock_panel.qml")
Qt = h.Qt
QTest = h.QTest

root = view.rootObject()
panel = root.property("panelItem")
streams = {
    name: root.property(name)
    for name in ("streamA", "streamA2", "streamA3", "streamB", "streamC",
                 "streamD", "streamE", "streamF", "streamUnknown")
}
sinks = {name: root.property(name) for name in ("sinkA", "sinkB", "sinkC")}
add_stream = root.addStream
remove_stream = root.removeStream

SINK_A = sinks["sinkA"].property("index")
SINK_B = sinks["sinkB"].property("index")
SINK_C = sinks["sinkC"].property("index")


def fail(message, code):
    print(message, flush=True)
    sys.exit(code)


def target(index, name):
    return {"index": index, "name": name}


def set_targets(mapping):
    root.setRouteTargets(json.dumps(mapping))
    h.wait(120)


def as_py(value):
    if hasattr(value, "toVariant"):
        return value.toVariant()
    return value


def cache():
    return as_py(panel.property("groupCache")) or {}


def keys():
    return sorted(cache().keys())


def entry(key):
    return cache().get(key)


def device(stream):
    return int(stream.property("deviceIndex"))


h.wait(400)

# ---------------------------------------------------------------------------
# 1) Saved target applied once on first appearance.
# ---------------------------------------------------------------------------
set_targets({"yesplaymusic": target(SINK_B, "mock_sink_b")})
add_stream(streams["streamA"])
h.wait(500)
print("FIRST-APPEARANCE", device(streams["streamA"]), "keys", keys(), flush=True)
if device(streams["streamA"]) != SINK_B:
    fail("SAVED-TARGET-NOT-APPLIED-FAIL", 2)
if panel.property("sourceCount") != 1 or keys() != ["yesplaymusic"]:
    fail("GROUPING-FAIL", 3)
if entry("yesplaymusic")["sinkIndexes"] != [SINK_B]:
    fail("CACHE-TARGET-FAIL", 4)

# ---------------------------------------------------------------------------
# 2) An external route change must survive the structural refresh.
# ---------------------------------------------------------------------------
streams["streamA"].setProperty("deviceIndex", SINK_A)
h.wait(400)
print("EXTERNAL-ROUTE", device(streams["streamA"]),
      "cache", entry("yesplaymusic")["sinkIndexes"], flush=True)
if device(streams["streamA"]) != SINK_A:
    fail("EXTERNAL-ROUTE-REVERTED-FAIL", 5)
if entry("yesplaymusic")["sinkIndexes"] != [SINK_A]:
    fail("CACHE-NOT-UPDATED-FAIL", 6)
print("EXTERNAL-ROUTE-SURVIVES-PASS", flush=True)

# A second, brand-new stream of the same app still gets the saved target once.
add_stream(streams["streamA2"])
h.wait(500)
print("NEW-STREAM", device(streams["streamA2"]),
      "old-stream", device(streams["streamA"]), flush=True)
if device(streams["streamA2"]) != SINK_B or device(streams["streamA"]) != SINK_A:
    fail("NEW-STREAM-TARGET-FAIL", 7)

streams["streamA2"].setProperty("deviceIndex", SINK_A)
h.wait(400)
if device(streams["streamA2"]) != SINK_A:
    fail("EXTERNAL-ROUTE-REVERTED-FAIL-2", 8)
add_stream(streams["streamA3"])
h.wait(500)
if device(streams["streamA3"]) != SINK_B:
    fail("THIRD-STREAM-TARGET-FAIL", 9)
if device(streams["streamA"]) != SINK_A or device(streams["streamA2"]) != SINK_A:
    fail("OLD-STREAM-REAPPLIED-FAIL", 10)

# ---------------------------------------------------------------------------
# 3) Identity keys: identity-only, stable across display names, no merging of
#    different binaries that share a generic application name.
# ---------------------------------------------------------------------------
add_stream(streams["streamB"])   # binary mpv, app name "Chromium"
add_stream(streams["streamC"])   # binary yesplaymusic.bin -> same identity
add_stream(streams["streamD"])   # binary mpv, app name "My Player"
add_stream(streams["streamE"])   # anonymous stream
h.wait(700)
print("IDENTITY-KEYS", keys(), "sourceCount", panel.property("sourceCount"),
      flush=True)
if panel.property("sourceCount") != 3 or keys() != ["mpv", "stream:107",
                                                    "yesplaymusic"]:
    fail("IDENTITY-GROUPING-FAIL", 11)
if entry("yesplaymusic")["count"] != 4:
    fail("YESPLAYMUSIC-GROUP-COUNT-FAIL", 12)
if entry("mpv")["count"] != 2:
    fail("MPV-GROUP-COUNT-FAIL", 13)
if any("|" in key for key in keys()):
    fail("LEGACY-STYLE-KEY-STILL-USED-FAIL", 14)

# Same binary, different display title: the saved target must still follow.
set_targets({"mpv": target(SINK_B, "mock_sink_b")})
remove_stream(streams["streamB"])
remove_stream(streams["streamD"])
h.wait(600)
if "mpv" in keys():
    fail("MPV-GROUP-NOT-REMOVED-FAIL", 15)
add_stream(streams["streamD"])
h.wait(600)
print("TITLE-CHANGE-TARGET", device(streams["streamD"]), flush=True)
if device(streams["streamD"]) != SINK_B:
    fail("IDENTITY-NOT-STABLE-ACROSS-TITLE-FAIL", 16)
remove_stream(streams["streamD"])
h.wait(500)

# ---------------------------------------------------------------------------
# 4) Legacy "title|binary" keys are ignored and pruned, without crashing.
# ---------------------------------------------------------------------------
set_targets({"vlc|vlc": target(SINK_B, "mock_sink_b")})
if "vlc|vlc" in (as_py(panel.property("groupTargets")) or {}):
    fail("LEGACY-KEY-NOT-PRUNED-FAIL", 17)
add_stream(streams["streamF"])
h.wait(500)
print("LEGACY-KEY-IGNORED", device(streams["streamF"]), flush=True)
if device(streams["streamF"]) != SINK_C:
    fail("LEGACY-KEY-APPLIED-FAIL", 18)

# A stream whose device is not in the sink list stays untouched when Enter is
# pressed without a keyboard target.
add_stream(streams["streamUnknown"])
h.wait(500)
panel.selectSource(streams["streamUnknown"])
h.wait(200)
print("KEYBOARD-NO-TARGET", panel.property("keyboardSinkIndex"), flush=True)
if panel.property("keyboardSinkIndex") != -1:
    fail("KEYBOARD-FALLBACK-TO-FIRST-SINK-FAIL", 19)
panel.routeToKeyboardSink()
h.wait(200)
toast = panel.property("toastText") or ""
print("ENTER-WITHOUT-TARGET", panel.property("toastVisible"), toast, flush=True)
if not panel.property("toastVisible") or "output" not in toast.lower():
    fail("ENTER-WITHOUT-TARGET-NO-HINT-FAIL", 20)
if device(streams["streamUnknown"]) != 9999:
    fail("ENTER-WITHOUT-TARGET-ROUTED-FAIL", 21)
panel.moveKeyboardSink(1)
h.wait(150)
if panel.property("keyboardSinkIndex") != 0:
    fail("KEYBOARD-RIGHT-FAIL", 22)
panel.routeToKeyboardSink()
h.wait(300)
print("KEYBOARD-ROUTED", device(streams["streamUnknown"]), flush=True)
if device(streams["streamUnknown"]) != SINK_A:
    fail("KEYBOARD-ROUTE-FAIL", 23)

# ---------------------------------------------------------------------------
# 5) M only mutes without Ctrl/Alt/Meta modifiers.
# ---------------------------------------------------------------------------
panel.selectSource(streams["streamA"])
h.wait(200)
for name in ("streamA", "streamA2", "streamA3", "streamC"):
    streams[name].setProperty("muted", False)
h.wait(200)
panel.forceActiveFocus()
h.wait(100)
QTest.keyClick(view, Qt.Key.Key_M, Qt.KeyboardModifier.ControlModifier)
h.wait(250)
muted_after_ctrl = [streams[name].property("muted")
                    for name in ("streamA", "streamA2", "streamA3", "streamC")]
print("CTRL-M-MUTED", muted_after_ctrl, flush=True)
if any(muted_after_ctrl):
    fail("CTRL-M-MUTED-FAIL", 24)
QTest.keyClick(view, Qt.Key.Key_M, Qt.KeyboardModifier.NoModifier)
h.wait(250)
muted_after_plain = [streams[name].property("muted")
                     for name in ("streamA", "streamA2", "streamA3", "streamC")]
print("M-MUTED", muted_after_plain, flush=True)
if not all(muted_after_plain):
    fail("PLAIN-M-NOT-MUTED-FAIL", 25)

# ---------------------------------------------------------------------------
# 6) External change to an app without any saved target also survives.
# ---------------------------------------------------------------------------
streams["streamF"].setProperty("deviceIndex", SINK_A)
h.wait(400)
print("EXTERNAL-NO-TARGET", device(streams["streamF"]), flush=True)
if device(streams["streamF"]) != SINK_A:
    fail("EXTERNAL-NO-TARGET-REVERTED-FAIL", 26)

h.finish_qml()
print("MODEL-LOGIC-PASS", flush=True)
