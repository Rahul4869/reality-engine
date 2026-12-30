"""A moment typed by hand brings its own people and lasts as long as it lasts: the count of people in a shot leaves it out, and no time without a card is a fault any more. See docs/CURRENT/SYSTEM.md."""
from whatifs import comicwrite as CW, stagerows as SR, stagewrite as SW

LINES = [{"say": "one two three four five six", "who": "", "place": "kitchen", "face": "calm"} for _ in range(30)]
ROOMS = [{"place": "kitchen", "set": "kitchen"}]


def clock(each):
    w = [{"w": x, "t0": i * each + k * 0.3, "t1": i * each + k * 0.3 + 0.3} for i, l in enumerate(LINES) for k, x in enumerate(l["say"].split())]; w[-1]["t1"] = len(LINES) * each
    return {"words": w, "lines": [{"first": i * 6, "last": i * 6 + 5, "who": ""} for i in range(len(LINES))]}


def row(i, names=("hero",), **more):
    who = [{"person": n, "spot": s, "to_spot": None, "action": "idle", "target": None, "faces": None, "face": "calm", "holds": None} for n, s in zip(names, ("left", "right", "front", "back"))]
    return dict(SW.norm({"line": i, "word": 0, "kind": "scene", "camera": {"view": "front", "on": "all", "size": "waist", "move": "still"}, "who": who, "things": [], "beats": []}, LINES, ROOMS, set(names)), **more)


def card(i): return SW.norm({"line": i, "word": 0, "kind": "insert", "insert": {"what": "note", "text": "MY RULE", "with": ""}, "camera": {"on": "all", "size": "thing"}, "who": [], "things": [], "beats": []}, LINES, ROOMS, {"hero"})


def many(r): return [f for f in SW.row_faults(r, LINES, {"hero", "nina", "clerk", "driver"}, ROOMS) if "people in one shot" in f]


def test_four_people_stand_only_in_a_moment_typed_by_hand():
    four = ("hero", "Nina", "clerk", "driver"); assert SR.WHO_MOST == 3
    assert many(row(0, four)) and not many(row(0, four, own="strap"))


def test_a_moment_typed_by_hand_makes_no_time_without_a_card_a_fault():
    c = clock(3.5); plain = [card(0)] + [row(i) for i in range(1, 12)] + [card(12)] + [row(i) for i in range(13, 20)] + [card(20)] + [row(i) for i in range(21, 30)]; gone = lambda rows: [f for f in SW.off_why(rows, LINES, c) if "without a card" in f or "insert" in f]
    assert gone(plain) == [], "42 s without a card was a fault; no card is demanded any more"
    hand = [dict(r, own="strap") if r["kind"] == "scene" and 2 <= r["line"] < 10 else r for r in plain]
    assert gone(hand) == []


def test_what_is_not_typed_by_hand_still_counts_for_the_lengths():
    c = clock(4.4); rows = [card(0)] + [dict(row(i), **({"own": "strap"} if i < 3 else {})) for i in range(1, 14)] + [card(14)] + [row(i) for i in range(15, 22)] + [card(22)] + [row(i) for i in range(23, 30)]
    assert not any("without a card" in f for f in SW.off_why(rows, LINES, c)) and SW.off_why(rows, LINES, c) != [], "the lengths still count; only the card is gone"
