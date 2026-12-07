"""Grouped routing, persistence and external-change survival.

Two temporary null sinks are used.  The test proves that the panel's saved
target is applied once to a newly appearing stream, but that a route changed
outside the panel (as pavucontrol would) is never yanked back.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import harness as h

h.skip_unless_audio("grouped routing")
view = h.load_view(h.ROOT / "live_panel_test.qml")
QTest = h.QTest
Qt = h.Qt

APP = "SoundRouteDupLive" + str(__import__("os").getpid())
BINARY = APP.lower().replace(" ", "")


def click(item):
    QTest.mouseClick(view, Qt.MouseButton.LeftButton,
                     Qt.KeyboardModifier.NoModifier, h.scene_center(item))
    h.wait(350)


try:
    with h.AudioFixture() as audio:
        h.wait(1400)
        sink_a = audio.load_sink("sr_dup_a")
        sink_b = audio.load_sink("sr_dup_b")

        root = view.rootObject()
        panel = root.property("panelItem")
        saved_targets = {
            BINARY: {"index": sink_a, "name": h.sink_name_for(sink_a)}
        }
        root.property("fakeConfigItem").setProperty(
            "routeTargets", json.dumps(saved_targets))
        panel.loadRouteTargets()
        panel.scheduleGroupRefresh()

        for n in (1, 2):
            audio.start_stream("sr_dup_a", APP, f"Duplicate {n}")
        h.wait(1200)

        loaded = h.sink_inputs(APP)
        print("LOADED-ROUTES", loaded, "expected-sink", sink_a, flush=True)
        if len(loaded) != 2 or any(sink != sink_a for _, sink in loaded):
            print("ROUTE-PERSIST-LOAD-FAIL", flush=True)
            sys.exit(12)

        cards = [o for o in h.find_all(view, "StreamCard")
                 if o.property("title") == APP]
        visible_cards = [o for o in cards if o.property("visible")]
        print("GROUP", "raw-cards", len(cards), "visible", len(visible_cards),
              "sourceCount", panel.property("sourceCount"),
              "streamCount", visible_cards[0].property("streamCount")
              if visible_cards else None,
              "sinks", h.sink_inputs(APP), flush=True)
        if len(visible_cards) != 1:
            print("GROUPING-FAIL", flush=True)
            sys.exit(2)
        if visible_cards[0].property("streamCount") != 2:
            print("STREAM-COUNT-FAIL", flush=True)
            sys.exit(3)

        view.grabWindow().save("/tmp/soundroute-grouped.png")
        source_card = visible_cards[0]
        target_card = next(o for o in h.find_all(view, "SinkCard")
                           if o.property("sink")
                           and o.property("sink").property("index") == sink_a)

        click(source_card)
        view.grabWindow().save("/tmp/soundroute-grouped-selected.png")
        QTest.mouseMove(view, h.scene_center(target_card), 80)
        h.wait(250)
        view.grabWindow().save("/tmp/soundroute-grouped-hover.png")
        click(target_card)

        routed = h.sink_inputs(APP)
        print("ROUTED-ALL", routed, "expected-sink", sink_a, flush=True)
        saved = json.loads(root.property("savedRoutes") or "{}")
        print("SAVED-ROUTES", saved, flush=True)
        if not saved:
            print("ROUTE-PERSIST-SAVE-FAIL", flush=True)
            sys.exit(11)
        if list(saved.keys()) != [BINARY]:
            print("SAVED-KEY-UNSTABLE-FAIL", list(saved.keys()), flush=True)
            sys.exit(13)
        if len(routed) != 2 or any(sink != sink_a for _, sink in routed):
            print("DUPLICATE-ROUTE-FAIL", flush=True)
            sys.exit(4)

        # A new stream from the same app inherits the saved target once.
        audio.start_stream("sr_dup_a", APP, "Duplicate 3")
        h.wait(1300)
        routed_new = h.sink_inputs(APP)
        print("NEW-STREAM-AUTO-ROUTE", routed_new, "expected-sink", sink_a,
              flush=True)
        if len(routed_new) != 3 or any(sink != sink_a for _, sink in routed_new):
            print("NEW-STREAM-ROUTE-FAIL", flush=True)
            sys.exit(5)

        # Change one stream's route outside the panel (like pavucontrol).
        external_index = routed_new[0][0]
        h.move_sink_input(external_index, sink_b)
        h.wait(900)
        existing_after_external = h.stream_sink(external_index)
        print("EXTERNAL-CHANGE", external_index, "->", existing_after_external,
              "expected", sink_b, flush=True)
        if existing_after_external != sink_b:
            print("EXTERNAL-CHANGE-REVERTED-FAIL", flush=True)
            sys.exit(14)
        print("EXTERNAL-CHANGE-SURVIVES-PASS", flush=True)

        # A stream created after the external change still adopts the saved
        # target, while the externally routed stream keeps its own route.
        audio.start_stream("sr_dup_a", APP, "Duplicate 4")
        h.wait(1300)
        routed_after = h.sink_inputs(APP)
        print("AFTER-EXTERNAL-NEW-STREAM", routed_after, flush=True)
        if h.stream_sink(external_index) != sink_b:
            print("EXTERNAL-CHANGE-REVERTED-BY-NEW-STREAM-FAIL", flush=True)
            sys.exit(15)
        if len(routed_after) != 4:
            print("NEW-STREAM-COUNT-FAIL", flush=True)
            sys.exit(16)

        # Route the whole group again to the second sink.
        source_card = next(o for o in h.find_all(view, "StreamCard")
                           if o.property("title") == APP and o.property("visible"))
        click(source_card)
        target_card_2 = next(o for o in h.find_all(view, "SinkCard")
                             if o.property("sink")
                             and o.property("sink").property("index") == sink_b)
        click(target_card_2)
        h.wait(600)
        routed_again = h.sink_inputs(APP)
        print("ROUTED-ALL-AGAIN", routed_again, "expected-sink", sink_b,
              flush=True)
        if any(sink != sink_b for _, sink in routed_again):
            print("SECOND-ROUTE-FAIL", flush=True)
            sys.exit(6)

        # Grouped volume and mute apply to every stream in the app group.
        source_card = next(o for o in h.find_all(view, "StreamCard")
                           if o.property("title") == APP and o.property("visible"))
        bars = [o for o in h.walk(source_card)
                if o.metaObject().className().startswith("VolumeBar")]
        if bars:
            bar = bars[0]
            start = h.scene_xy(bar, 0.85, 0.5)
            end = h.scene_xy(bar, 0.35, 0.5)
            QTest.mousePress(view, Qt.MouseButton.LeftButton,
                             Qt.KeyboardModifier.NoModifier, start)
            for i in range(1, 6):
                x = start.x() + (end.x() - start.x()) * i // 5
                QTest.mouseMove(view, h.QPoint(x, start.y()), 20)
                h.wait(25)
            QTest.mouseRelease(view, Qt.MouseButton.LeftButton,
                               Qt.KeyboardModifier.NoModifier, end)
            h.wait(700)
            volumes = h.stream_volumes(APP)
            print("GROUP-VOLUMES", volumes, flush=True)
            if not volumes or any(v is None or v > 55 for v in volumes):
                print("GROUP-VOLUME-FAIL", flush=True)
                sys.exit(7)

            # The mute button sits at x=22, y=height-17 relative to the card.
            mute_point = h.scene_xy(source_card,
                                    22.0 / source_card.width(),
                                    (source_card.height() - 17.0) / source_card.height())
            QTest.mouseClick(view, Qt.MouseButton.LeftButton,
                             Qt.KeyboardModifier.NoModifier, mute_point)
            h.wait(500)
            states = h.muted_states(APP)
            print("GROUP-MUTED", states, flush=True)
            if not states or not all(states):
                print("GROUP-MUTE-FAIL", flush=True)
                sys.exit(8)

    h.finish_qml()
    print("DUPLICATE-ROUTE-PASS", flush=True)
finally:
    h.wait(200)
