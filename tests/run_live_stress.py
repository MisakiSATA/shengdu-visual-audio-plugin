"""Live stress: stream add/remove, grouping, card recycling and routing."""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import harness as h

h.skip_unless_audio("live stress")
OUTDIR = Path("/tmp/soundroute-stress")
OUTDIR.mkdir(exist_ok=True)

view = h.load_view(h.ROOT / "live_panel_test.qml")

APP_A = "SoundRouteStressA"
APP_B = "SoundRouteStressB"
APP_DUP = "SoundRouteDup"


def card_snapshot():
    cards = []
    for card in h.find_all(view, "StreamCard"):
        stream = card.property("stream")
        cards.append({
            "index": stream.property("index") if stream else None,
            "title": card.property("title"),
            "origin": card.property("origin"),
            "device": card.property("deviceIndex"),
            "route": card.property("routeTitle"),
            "volume": card.property("volumeValue"),
            "muted": card.property("muted"),
            "active": card.property("active"),
            "streamCount": card.property("streamCount"),
            "visible": card.property("visible"),
        })
    return cards


def sink_snapshot():
    sinks = []
    for card in h.find_all(view, "SinkCard"):
        sink = card.property("sink")
        sinks.append({
            "index": sink.property("index") if sink else None,
            "title": card.property("title"),
            "isDefault": card.property("isDefault"),
            "currentTarget": card.property("currentTarget"),
        })
    return sinks


def dump(label):
    root = view.rootObject()
    panel = root.property("panelItem")
    data = {
        "label": label,
        "inputCount": root.property("inputCount"),
        "sourceGroupCount": panel.property("sourceCount"),
        "sinkCount": root.property("sinkCount"),
        "cards": card_snapshot(),
        "sinks": sink_snapshot(),
    }
    print("STATE " + json.dumps(data, ensure_ascii=False), flush=True)
    return data


def ensure_unique_cards(state):
    indexes = [card["index"] for card in state["cards"]]
    if len(indexes) != len(set(indexes)):
        raise AssertionError("duplicate stream cards: " + repr(indexes))
    if len(indexes) != state["sourceGroupCount"]:
        raise AssertionError(f"group card count {len(indexes)} != "
                             f"sourceCount {state['sourceGroupCount']}")
    visible = [card for card in state["cards"] if card["visible"]]
    if len(visible) != state["sourceGroupCount"]:
        raise AssertionError(f"visible group cards {len(visible)} != "
                             f"sourceCount {state['sourceGroupCount']}")


try:
    with h.AudioFixture() as audio:
        h.wait(1800)
        baseline = dump("baseline")
        ensure_unique_cards(baseline)

        sink_a = audio.load_sink("sr_stress_a")
        sink_b = audio.load_sink("sr_stress_b")
        h.wait(400)

        audio.start_stream("sr_stress_a", APP_A, "Stress A")
        h.wait(1000)
        state_1 = dump("added-A")
        ensure_unique_cards(state_1)
        assert any(card["title"] == APP_A for card in state_1["cards"]), \
            "A card missing"

        audio.start_stream("sr_stress_a", APP_B, "Stress B")
        h.wait(1000)
        state_2 = dump("added-B")
        ensure_unique_cards(state_2)

        # Two streams with the same app name, mirroring YesPlayMusic.
        stream_d1 = audio.start_stream("sr_stress_a", APP_DUP, "Dup 1")
        h.wait(700)
        audio.start_stream("sr_stress_b", APP_DUP, "Dup 2")
        h.wait(1000)
        state_3 = dump("added-duplicate-app")
        ensure_unique_cards(state_3)
        dup_cards = [card for card in state_3["cards"]
                     if card["title"] == APP_DUP and card["visible"]]
        assert len(dup_cards) == 1 and dup_cards[0]["streamCount"] == 2, \
            f"expected one grouped duplicate-app card, got {dup_cards}"
        print("DUP-CARDS " + json.dumps(dup_cards, ensure_ascii=False), flush=True)

        panel = view.rootObject().property("panelItem")
        dup_card = next(o for o in h.find_all(view, "StreamCard")
                        if o.property("title") == APP_DUP)
        target_card = next(o for o in h.find_all(view, "SinkCard")
                           if o.property("sink")
                           and o.property("sink").property("index") == sink_b)
        stream_object = dup_card.property("stream")
        stream_index = stream_object.property("index")
        before_route = h.stream_sink(stream_index)
        panel.selectSource(stream_object)
        h.wait(250)
        dump("selected-duplicate")
        panel.routeSelectedTo(target_card.property("sink"))
        h.wait(600)
        after_route = h.stream_sink(stream_index)
        dump("routed-duplicate")
        assert before_route == sink_a, f"expected test stream on A, got {before_route}"
        assert after_route == sink_b, f"expected test stream on B, got {after_route}"
        print(f"ROUTE {stream_index}: {before_route} -> {after_route}", flush=True)

        # Remove the first duplicate; the second must collapse to one stream.
        audio.stop_stream(stream_d1)
        h.wait(900)
        state_4 = dump("removed-dup-1")
        ensure_unique_cards(state_4)
        remaining_dup = [card for card in state_4["cards"]
                         if card["title"] == APP_DUP and card["visible"]]
        assert len(remaining_dup) == 1 and remaining_dup[0]["streamCount"] == 1, \
            f"grouped duplicate did not collapse: {remaining_dup}"

        h.wait(500)
        view.grabWindow().save(str(OUTDIR / "final.png"))
        print("CAPTURE " + str(OUTDIR / "final.png"), flush=True)

    h.finish_qml()
    print("STRESS-PASS", flush=True)
finally:
    h.wait(200)
