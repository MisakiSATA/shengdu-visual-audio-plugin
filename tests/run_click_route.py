"""Real PipeWire routing: select an app card, then click an output card.

Only temporary null sinks are used.  The stream carries silence and the
default output is never changed.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import harness as h

h.skip_unless_audio("click routing")
view = h.load_view(h.ROOT / "live_panel_test.qml")
QTest = h.QTest
Qt = h.Qt

try:
    with h.AudioFixture() as audio:
        h.wait(1600)
        sink_a = audio.load_sink("sr_click_a")
        sink_b = audio.load_sink("sr_click_b")
        app_name = "SoundRouteClick"
        audio.start_stream("sr_click_a", app_name, "Click Test")
        h.wait(1000)

        stream_index = h.find_stream_index(app_name)
        print("TEST-STREAM", stream_index, "sink", h.stream_sink(stream_index),
              flush=True)

        cards = h.find_all(view, "StreamCard")
        sinks = h.find_all(view, "SinkCard")
        source_card = next(o for o in cards if o.property("title") == app_name)
        target_card = next(o for o in sinks if o.property("sink")
                           and o.property("sink").property("index") == sink_b)
        panel = view.rootObject().property("panelItem")

        # Clicking a sink without a selected source must give feedback, not
        # route anything.
        QTest.mouseClick(view, Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier,
                         h.scene_center(target_card))
        h.wait(350)
        toast_visible = panel.property("toastVisible")
        toast_text = panel.property("toastText") or ""
        print("NO-SELECTION-TOAST", toast_visible, toast_text, flush=True)
        if not toast_visible or "app" not in toast_text.lower():
            print("NO-SELECTION-FEEDBACK-FAIL", flush=True)
            sys.exit(4)
        if h.stream_sink(stream_index) != sink_a:
            print("NO-SELECTION-ROUTED-ANYWAY-FAIL", flush=True)
            sys.exit(5)

        print("CLICK-SOURCE", h.scene_center(source_card).x(),
              h.scene_center(source_card).y(), flush=True)
        QTest.mouseClick(view, Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier,
                         h.scene_center(source_card))
        h.wait(400)
        selected = panel.property("selectedStream")
        print("SELECTED", str(selected),
              selected.property("index") if selected else None, flush=True)
        view.grabWindow().save("/tmp/soundroute-selected-live.png")
        QTest.mouseMove(view, h.scene_center(target_card), 100)
        h.wait(300)
        view.grabWindow().save("/tmp/soundroute-selected-hover.png")

        print("CLICK-SINK", h.scene_center(target_card).x(),
              h.scene_center(target_card).y(), flush=True)
        QTest.mouseClick(view, Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier,
                         h.scene_center(target_card))
        h.wait(800)
        routed = h.stream_sink(stream_index)
        print("ROUTED", routed, "expected", sink_b, flush=True)
        print("CARD-AFTER-1", source_card.property("deviceIndex"),
              source_card.property("routeTitle"), flush=True)
        if routed != sink_b:
            print("CLICK-ROUTE-FAIL", flush=True)
            sys.exit(2)

        # Select again and route back; verifies a repeated click flow.
        QTest.mouseClick(view, Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier,
                         h.scene_center(source_card))
        h.wait(400)
        target_card_2 = next(o for o in sinks if o.property("sink")
                             and o.property("sink").property("index") == sink_a)
        print("CLICK-SINK-2", h.scene_center(target_card_2).x(),
              h.scene_center(target_card_2).y(), flush=True)
        QTest.mouseClick(view, Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier,
                         h.scene_center(target_card_2))
        h.wait(800)
        routed_2 = h.stream_sink(stream_index)
        print("ROUTED-2", routed_2, "expected", sink_a, flush=True)
        print("CARD-AFTER-2", source_card.property("deviceIndex"),
              source_card.property("routeTitle"), flush=True)
        if routed_2 != sink_a:
            print("CLICK-ROUTE-FAIL-2", flush=True)
            sys.exit(3)

    h.finish_qml()
    print("CLICK-ROUTE-PASS", flush=True)
finally:
    h.wait(200)
