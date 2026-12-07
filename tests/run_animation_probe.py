"""Activity-bar animation, mute gating and panel-collapse gating."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import harness as h

h.skip_unless_audio("animation probe")
view = h.load_view(h.ROOT / "live_panel_test.qml")

APP = f"SoundRouteAnim{os.getpid()}"

try:
    with h.AudioFixture() as audio:
        h.wait(1400)
        audio.load_sink("sr_anim_test")
        audio.start_stream("sr_anim_test", APP, "Anim Test")
        h.wait(1000)

        card = next(o for o in h.find_all(view, "StreamCard")
                    if o.property("title") == APP)
        bars = next(o for o in h.walk(card)
                    if o.metaObject().className().startswith("AudioBars"))
        rectangles = [o for o in h.walk(bars)
                      if o.metaObject().className().startswith("QQuickRectangle")
                      and abs(o.width() - 2.2) < 0.01]
        heights_0 = [round(o.height(), 2) for o in rectangles]
        h.wait(260)
        heights_1 = [round(o.height(), 2) for o in rectangles]
        print("BARS-ACTIVE", bars.property("active"),
              "H0", heights_0, "H1", heights_1, flush=True)
        if heights_0 == heights_1:
            print("ANIMATION-FAIL: bar heights did not change", flush=True)
            sys.exit(2)

        panel = view.rootObject().property("panelItem")
        panel.setProperty("animationsEnabled", False)
        h.wait(200)
        print("BARS-WHEN-CLOSED", bars.property("active"), flush=True)
        if bars.property("active"):
            print("ANIMATION-GATING-FAIL", flush=True)
            sys.exit(9)
        panel.setProperty("animationsEnabled", True)
        h.wait(200)
        if not bars.property("active"):
            print("ANIMATION-RESUME-FAIL", flush=True)
            sys.exit(10)

        h.pactl("set-sink-input-mute", str(h.find_stream_index(APP)), "1")
        h.wait(500)
        print("BARS-MUTED-ACTIVE", bars.property("active"), flush=True)
        if bars.property("active"):
            print("ANIMATION-FAIL: bars still active after mute", flush=True)
            sys.exit(3)

    h.finish_qml()
    print("ANIMATION-PASS", flush=True)
finally:
    h.wait(200)
