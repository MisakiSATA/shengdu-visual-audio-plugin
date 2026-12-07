"""Volume-bar drag and mute click on an application card."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import harness as h

h.skip_unless_audio("volume drag")
view = h.load_view(h.ROOT / "live_panel_test.qml")
QTest = h.QTest
Qt = h.Qt

APP = f"SoundRouteVolume{os.getpid()}"

try:
    with h.AudioFixture() as audio:
        h.wait(1600)
        audio.load_sink("sr_vol_test")
        audio.start_stream("sr_vol_test", APP, "Volume Test")
        h.wait(900)

        stream_index = h.find_stream_index(APP)
        print("STREAM", stream_index,
              "initial-volume", h.stream_volume(stream_index), flush=True)

        card = next(o for o in h.find_all(view, "StreamCard")
                    if o.property("title") == APP)
        bars = [o for o in h.walk(card)
                if o.metaObject().className().startswith("VolumeBar")]
        print("VOLUME-BARS", len(bars), flush=True)
        if not bars:
            print("VOLUME-BAR-MISSING-FAIL", flush=True)
            sys.exit(5)
        bar = bars[0]

        start = h.scene_xy(bar, 0.85, 0.5)
        end = h.scene_xy(bar, 0.20, 0.5)
        print("DRAG", start.x(), start.y(), "->", end.x(), end.y(), flush=True)
        QTest.mousePress(view, Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier, start)
        for i in range(1, 8):
            x = start.x() + (end.x() - start.x()) * i // 7
            QTest.mouseMove(view, h.QPoint(x, start.y()), 20)
            h.wait(25)
        QTest.mouseRelease(view, Qt.MouseButton.LeftButton,
                           Qt.KeyboardModifier.NoModifier, end)
        h.wait(700)
        final = h.stream_volume(stream_index)
        print("FINAL-VOLUME", final,
              "CARD-VALUE", card.property("volumeValue"), flush=True)

        mute_point = h.scene_xy(card,
                                22.0 / card.width(),
                                (card.height() - 17.0) / card.height())
        print("MUTE-CLICK", mute_point.x(), mute_point.y(), flush=True)
        QTest.mouseClick(view, Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier, mute_point)
        h.wait(500)
        muted = h.stream_muted(stream_index)
        print("MUTED", muted, "CARD-MUTED", card.property("muted"), flush=True)

        if not final or final > 60 or not muted:
            print("VOLUME-INTERACTION-FAIL", flush=True)
            sys.exit(2)

    h.finish_qml()
    print("VOLUME-INTERACTION-PASS", flush=True)
finally:
    h.wait(200)
