"""Keyboard selection/routing, Ctrl+Z undo and the toast's Undo action.

Arrow keys are only used to move the highlight; Enter is pressed once the
highlight is on a temporary null sink, so no silence is ever sent to a real
device.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import harness as h

h.skip_unless_audio("undo/keyboard")
view = h.load_view(h.ROOT / "live_panel_test.qml")
QTest = h.QTest
Qt = h.Qt

APP = "SoundRouteUndoTest"


def sink_card_indexes():
    indexes = {}
    for position, card in enumerate(h.find_all(view, "SinkCard")):
        sink = card.property("sink")
        if sink is not None:
            indexes[int(sink.property("index"))] = position
    return indexes


def move_highlight_to(panel, target_position):
    guard = 0
    while panel.property("keyboardSinkIndex") != target_position and guard < 200:
        current = panel.property("keyboardSinkIndex")
        step = -1 if current < 0 or current > target_position else 1
        QTest.keyClick(view, Qt.Key.Key_Left if step < 0 else Qt.Key.Key_Right,
                       Qt.KeyboardModifier.NoModifier)
        h.wait(80)
        guard += 1
    return panel.property("keyboardSinkIndex") == target_position


try:
    with h.AudioFixture() as audio:
        h.wait(1400)
        sink_a = audio.load_sink("sr_undo_a")
        sink_b = audio.load_sink("sr_undo_b")
        audio.start_stream("sr_undo_a", APP, "Undo Test")
        h.wait(1000)

        panel = view.rootObject().property("panelItem")
        panel.forceActiveFocus()
        h.wait(150)
        print("SOURCE-COUNT", panel.property("sourceCount"), flush=True)
        print("ACTIVE-FOCUS", panel.property("activeFocus"), flush=True)
        if panel.property("sourceCount") < 1:
            print("SOURCE-MISSING-FAIL", flush=True)
            sys.exit(9)

        # Select our own app with a number key.  Other applications may be
        # playing on the machine, so key 1 is not necessarily ours.
        source_cards = [card for card in h.find_all(view, "StreamCard")
                        if card.property("visible")]
        our_position = next(i for i, card in enumerate(source_cards)
                            if card.property("title") == APP)
        if our_position > 8:
            print("KEYBOARD-SELECT-POSITION-UNSUPPORTED-FAIL", our_position,
                  flush=True)
            sys.exit(13)
        key = getattr(Qt.Key, f"Key_{our_position + 1}")
        QTest.keyClick(view, key, Qt.KeyboardModifier.NoModifier)
        h.wait(300)
        print("SELECTED-BY-KEY", panel.property("selectedGroupKey"),
              "title", panel.property("selectedTitle"), flush=True)
        if not panel.property("selectedGroupKey"):
            print("KEYBOARD-SELECT-FAIL", flush=True)
            sys.exit(2)
        if panel.property("selectedTitle") != APP:
            print("KEYBOARD-SELECT-WRONG-APP-FAIL", flush=True)
            sys.exit(14)

        before = h.stream_sink(h.find_stream_index(APP))
        print("KEYBOARD-SINK-INDEX", panel.property("keyboardSinkIndex"), flush=True)
        positions = sink_card_indexes()
        if sink_b not in positions or sink_a not in positions:
            print("NULL-SINK-CARD-MISSING-FAIL", positions, flush=True)
            sys.exit(10)
        if not move_highlight_to(panel, positions[sink_b]):
            print("KEYBOARD-MOVE-FAIL", panel.property("keyboardSinkIndex"),
                  positions[sink_b], flush=True)
            sys.exit(11)
        print("KEYBOARD-SINK-INDEX-AFTER", panel.property("keyboardSinkIndex"),
              flush=True)

        QTest.keyClick(view, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier)
        h.wait(600)
        after = h.stream_sink(h.find_stream_index(APP))
        print("KEYBOARD-ROUTE", before, "->", after, "expected", sink_b, flush=True)
        if before != sink_a or after != sink_b:
            print("KEYBOARD-ROUTE-FAIL", flush=True)
            sys.exit(3)
        if not panel.property("undoAvailable"):
            print("UNDO-STACK-EMPTY", flush=True)
            sys.exit(4)

        QTest.keyClick(view, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        h.wait(600)
        restored = h.stream_sink(h.find_stream_index(APP))
        print("UNDO-RESTORED", restored, "expected", before, flush=True)
        if restored != before:
            print("UNDO-FAIL", flush=True)
            sys.exit(5)

        # Route again, then use the toast's on-screen Undo action.
        our_card = next(card for card in h.find_all(view, "StreamCard")
                        if card.property("title") == APP
                        and card.property("visible"))
        panel.selectSource(our_card.property("stream"))
        h.wait(200)
        if not move_highlight_to(panel, positions[sink_b]):
            print("TOAST-UNDO-SETUP-MOVE-FAIL", flush=True)
            sys.exit(12)
        panel.routeToKeyboardSink()
        h.wait(600)
        routed_again = h.stream_sink(h.find_stream_index(APP))
        if routed_again == before:
            print("TOAST-UNDO-SETUP-FAIL", flush=True)
            sys.exit(6)

        undo_labels = []
        for item in h.walk(view.rootObject()):
            try:
                if (item.property("visible")
                        and item.property("text") in ("Undo", "撤销")):
                    undo_labels.append(item)
            except Exception:
                pass
        if not undo_labels:
            print("TOAST-UNDO-NOT-FOUND", flush=True)
            sys.exit(7)
        label = undo_labels[0]
        QTest.mouseClick(view, Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier, h.scene_center(label))
        h.wait(600)
        toast_restored = h.stream_sink(h.find_stream_index(APP))
        print("TOAST-UNDO", routed_again, "->", toast_restored,
              "expected", before, flush=True)
        if toast_restored != before:
            print("TOAST-UNDO-FAIL", flush=True)
            sys.exit(8)

    h.finish_qml()
    print("UNDO-KEYBOARD-PASS", flush=True)
finally:
    h.wait(200)
