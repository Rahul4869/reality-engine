"""A crowd is one painting, and nobody is shown twice the same way: both are said in the order, checked in the plan, asked about once more and then a note. No key, no net."""
import copy

import pytest

from whatifs import comicwrite as CW, paintplan as PP
from tests.test_paintplan2_28dec import CLOCK, GOOD, GOOD_CLOCK_SHOTS, LINES, TIMES, FakeAsk, _purse, _sheets

CROWD, TWICE = "one figure copied", "shown the same way"
WAY_CROWD = ("painted WHOLE", "moment field", "place field with the crowd in it", "every face in the front row different", "no pattern")
WAY_TWICE = "from the front, from above, from below, or close on the face"


def _f(name, text, of="hero", kind="figure", **kw):
    return {"id": f"{kind}_{of}", "kind": kind, "of": of, **kw, "fields": [{"name": name, "text": text}]}


SHEETS = [
    {"id": "fig_hero", "kind": "figure", "of": "hero", "fields": [
        {"name": "hero_back", "text": "hero seen from behind, arms spread, cloak and hair flying"},
        {"name": "hero_front", "text": "hero seen straight from the front, near hand huge"},
        {"name": "hero_stand", "text": "hero standing tall, coat torn and flying"}]},
    _f("soldier", "one soldier holding a spear", of="soldier"),
    {"id": "stride_hero", "kind": "move", "stride": True, "of": "hero", "fields": [{"name": f"step{i}", "text": "one stride"} for i in range(1, 5)]},
    _f("face_hero", "hero face close, mouth open", kind="faces"),
    _f("yard", "the yard", of="yard", kind="place"),
]


def _rows(*seen):
    return [{"n": i + 1, "who": "", "place": "yard", "say": "So it goes.", "seen": s} for i, s in enumerate(seen)]


def _shot(n, *layers, **kw):
    return {"n": n, "secs": 2, "layers": [{"place": "yard"}, *layers], "camera": "push", "words": "", "hits": [], **kw}


def _fly(field="hero_back", size="small"):
    return {"alive": field, "from": [0.1, 0.6], "to": [0.9, 0.3], "size": size}


def _found(shots, rows, word):
    return [f for f in PP.shot_faults(shots, rows, SHEETS) if word in f]


# ---------------------------------------------------------------- a crowd is never one figure copied

def _copies(n):
    return [{"alive": "soldier", "size": "small", "at": "centre"} for _ in range(n)]


def test_one_field_four_times_in_a_view_is_a_fault_with_the_way_out(setting):
    setting("PAINTED_ON", "TRUE")
    F = _found([_shot(1, *_copies(4))], _rows("an army at the wall"), CROWD)
    assert len(F) == 1 and F[0].startswith("shot 1:") and "'soldier'" in F[0] and all(w in F[0] for w in WAY_CROWD), F
    assert PP.taste(F[0])


def test_copies_count_once_as_a_crowded_picture_but_other_crowding_stays(setting):
    setting("PAINTED_ON", "TRUE")
    assert not _found([_shot(1, *_copies(6))], _rows("an army"), "a crowded picture")      # else the older law would swap the painted shot for a safe one
    others = [{"alive": f, "size": "small"} for f in ("hero_back", "hero_front", "hero_stand")]
    assert _found([_shot(1, *_copies(4), *others)], _rows("an army and a hero"), "a crowded picture")


def test_three_times_is_no_fault_and_poses_over_time_are_no_copies(setting):
    setting("PAINTED_ON", "TRUE")
    assert not _found([_shot(1, *_copies(3))], _rows("three soldiers"), CROWD)
    poses = {"poses": ["hero_back", "hero_front", "hero_back", "hero_front", "hero_back", "hero_front", "hero_back"], "when": [0, .2, .4, .6, .8, 1, 1.2]}
    assert not _found([_shot(1, poses)], _rows("hero turns"), CROWD)


def test_copies_in_a_cut_and_copied_runners_are_found(setting):
    setting("PAINTED_ON", "TRUE")
    cuts = [{"secs": 1, "layers": [{"place": "yard"}, *_copies(1)], "camera": "push", "size": "whole"},
            {"secs": 1, "layers": [{"place": "yard"}, *_copies(5)], "camera": "still", "size": "small"}]
    F = _found([_shot(1, *_copies(1), cuts=cuts)], _rows("an army"), CROWD)
    assert len(F) == 1 and "cut 2:" in F[0] and "5 times" in F[0], F
    runners = [{"stride": "stride_hero", "from": [.1, .9], "to": [.8, .9], "size": "small"} for _ in range(4)]
    assert _found([_shot(1, *runners)], _rows("they run"), CROWD)


# ---------------------------------------------------------------- nobody is shown twice the same way

def _three(a, b):
    """Two shots with another one between them: the neighbour check cannot see them."""
    return [_shot(1, a), _shot(2, {"face": "face_hero", "speaks": False}), _shot(3, b)]


def test_the_same_flying_picture_far_apart_is_a_fault_with_the_way_out(setting):
    setting("PAINTED_ON", "TRUE")
    F = _found(_three(_fly(), _fly(size=0.6)), _rows("hero over the town", "hero face", "hero over the sea"), TWICE)
    assert len(F) == 1 and F[0].startswith("shot 3:") and "shot 1" in F[0] and "'hero_back'" in F[0] and "in the air" in F[0] and WAY_TWICE in F[0], F
    assert PP.taste(F[0])


@pytest.mark.parametrize("seen", ["hero flies over the town", "the hero is falling past the roofs", "you fly over the town", "hero takes off and flies", "hero high in the air"])
def test_flight_told_by_the_script_counts_though_the_figure_stands(setting, seen):
    setting("PAINTED_ON", "TRUE")
    a = {"alive": "hero_back", "size": "whole", "at": "centre"}
    assert _found(_three(a, dict(a)), _rows(seen, "hero face", seen), TWICE)


def test_running_counts_as_a_stride_and_as_a_figure(setting):
    setting("PAINTED_ON", "TRUE")
    stride = {"stride": "stride_hero", "from": [.1, .9], "to": [.8, .9], "size": "whole", "pace": "run"}
    F = _found(_three(stride, dict(stride)), _rows("a street", "hero face", "a street"), TWICE)
    assert F and "running" in F[0], F
    assert not _found(_three(dict(stride, pace="walk"), dict(stride, pace="walk")), _rows("a street", "hero face", "a street"), TWICE)
    a = {"alive": "hero_front", "size": "whole", "at": "centre"}
    assert _found(_three(a, dict(a)), _rows("hero runs", "hero face", "hero runs"), TWICE)


def test_another_picture_or_the_face_or_standing_is_no_fault(setting):
    setting("PAINTED_ON", "TRUE")
    flies = _rows("hero flies", "hero face", "hero flies")
    assert not _found(_three(_fly(), _fly("hero_front")), flies, TWICE)      # another painted view
    assert not _found(_three(_fly(), _fly(size="face")), flies, TWICE)       # close on him
    stand = {"alive": "hero_stand", "size": "whole", "at": "centre"}           # his coat flies, he does not
    assert not _found(_three(stand, dict(stand)), _rows("hero waits", "hero face", "snow falls and birds fly"), TWICE)


def test_the_whole_film_is_looked_over_across_the_parts_of_the_clock(setting):
    setting("PAINTED_ON", "TRUE")
    rows = _rows("hero flies", "hero flies")
    first = dict(_shot(1, _fly()), lines=[1], t0=0.0, t1=2.0)
    later = dict(_shot(2, _fly()), lines=[2], t0=2.0, t1=4.0)
    times = [[0.0, 2.0], [2.0, 4.0]]
    F = PP.clock_shot_faults([later], rows, times, SHEETS, interval=(2.0, 4.0), line_idxs=[1], n_start=2, prev_shot=first, with_look=False, before=[first])
    assert [f for f in F if TWICE in f and f.startswith("shot 2:") and "shot 1" in f], F


# ---------------------------------------------------------------- the order says both before the plan is made

def test_the_orders_say_both_rules_and_what_the_moments_are_for(setting):
    setting("PAINTED_ON", "TRUE")
    for text in (PP.sheets_system(), PP.shots_system([]), PP._clock_system([])):
        assert text.count("is never one figure copied") == 1 and text.count("never shown twice") == 1
    assert "the strongest instants of a crowd or a giant" in PP.sheets_system() and "At most 2 such sheets" in PP.sheets_system()


# ---------------------------------------------------------------- asked about once more, then a note; no new ask

def _both_faults():
    """The good clock reply with four lanterns of one painting in a view, and one flying picture used in two shots far apart."""
    bad = copy.deepcopy(GOOD_CLOCK_SHOTS); by = {s["n"]: s for s in bad["shots"]}
    for n in (4, 10): by[n]["layers"] = [by[n]["layers"][0], _fly("storm_stand", "whole")]      # two shots far apart whose lines nobody walks or runs in (D1: its picture is a flying one, else it floats)
    c = by[14]
    c["layers"] = c["layers"] + [{"thing": "lantern", "path": "fall"} for _ in range(4)]
    return bad


@pytest.mark.parametrize("bad, asks", [(False, 1), (True, 2)], ids=["clean", "both"])
def test_the_ask_count_of_a_clean_walk_and_of_a_walk_with_both_faults(setting, bad, asks):
    sheets, sheet_ask = _sheets(setting)
    reply = _both_faults() if bad else GOOD_CLOCK_SHOTS
    fake = FakeAsk(shots=[reply, reply, reply])      # the writer does not mend: a third ask would be taken too
    got = PP.shots(LINES, sheets, CLOCK, _purse(), fake)
    assert sheet_ask.n("paint_sheets") == 1 and fake.n("paint_shots") == asks
    assert got and not any(s.get("safe") for s in got)      # a note: the painted shots stay as written
    if bad:
        assert CROWD in fake.calls[1]["prompt"] and TWICE in fake.calls[1]["prompt"]
        left = PP.clock_shot_faults(got, LINES, TIMES, sheets)
        assert any(CROWD in f for f in left) and any(TWICE in f for f in left) and all(PP.taste(f) for f in left), left


def _storm_that_flies(sheets):
    """D1: these tests send the storm through the air, so its picture is a flying one (a standing one would float, a fault of its own)."""
    for s in sheets:
        for f in s["fields"]:
            if f["name"] == "storm_stand": f["text"] = "storm being flying tall"
    return sheets


@pytest.mark.parametrize("room, asks", [(True, 2), (False, 1)])
def test_these_notes_alone_are_asked_again_only_from_spare_money(setting, room, asks):
    sheets = _storm_that_flies(_sheets(setting)[0])
    reply = _both_faults()
    faults = PP.clock_shot_faults(reply["shots"], LINES, TIMES, sheets)
    only = [f for f in faults if CROWD in f or TWICE in f or "a crowded picture" in f or "same main field" in f]
    assert faults == only, faults
    for s in reply["shots"]:      # keep only what the two new laws say
        s["layers"] = [l for l in s["layers"] if "thing" not in l]
    faults = PP.clock_shot_faults(reply["shots"], LINES, TIMES, sheets)
    assert faults and all(TWICE in f for f in faults), faults
    purse = _purse(); purse.note_room = lambda: room
    fake = FakeAsk(shots=[reply, reply])
    got = PP.shots(LINES, sheets, CLOCK, purse, fake)
    assert fake.n("paint_shots") == asks and got and not any(s.get("safe") for s in got)


def test_a_later_part_is_told_what_an_earlier_part_showed(setting, monkeypatch):
    sheets = _storm_that_flies(_sheets(setting)[0]); monkeypatch.setattr(PP, "PART_LINES", 1)
    rows = [{"n": i, "who": "storm", "place": "shore", "say": "So it goes.", "seen": "storm flies over the shore"} for i in (1, 2)]
    clock = [[0.0, 4.0], [4.0, 8.0]]      # each line too long to share a shot: one part each

    def reply(n, size):
        return {"shots": [{"n": n, "lines": [n], "t0": 4.0 * n - 4, "t1": 4.0 * n, "secs": 4.0, "camera": "push", "hits": [],
                           "layers": [{"place": "shore_as"}, _fly("storm_stand", size)]}]}

    fake = FakeAsk(shots=[reply(1, "whole"), reply(2, "whole"), reply(2, "whole")])
    got = PP.shots(rows, sheets, clock, _purse(), fake)
    assert fake.n("paint_shots") == 3 and TWICE in fake.calls[2]["prompt"] and "as in shot 1" in fake.calls[2]["prompt"]
    assert len(got) == 2 and not any(s.get("safe") for s in got)


def test_the_road_without_a_clock_asks_once_more_then_keeps_the_shots(setting):
    setting("PAINTED_ON", "TRUE")
    rows = _rows("hero flies", "hero face", "hero flies")
    reply = {"shots": _three(_fly(), _fly())}
    reply["shots"][1]["layers"] += [{"thing": "stone", "path": "fall"} for _ in range(4)]
    reply["shots"][1]["camera"] = "still"      # three pushes in a row would be a fault of their own
    sheets = SHEETS + [_f("stone", "one stone", of="props", kind="things")]
    fake = FakeAsk(shots=[reply, reply, reply])
    got = PP.shots(rows, sheets, _purse(), fake)
    assert fake.n("paint_shots") == 2 and CROWD in fake.calls[1]["prompt"] and TWICE in fake.calls[1]["prompt"]
    assert not any(s.get("safe") for s in got), got


def test_money_that_refuses_the_second_ask_keeps_the_paid_shots(setting):
    setting("PAINTED_ON", "TRUE")
    rows = _rows("hero flies", "hero face", "hero flies")
    reply = {"shots": _three(_fly(), _fly())}
    calls = []

    def ask(role, prompt, **kw):
        calls.append(prompt)
        if len(calls) > 1: raise CW.Held("money: no more")
        return copy.deepcopy(reply)

    got = PP.shots(rows, SHEETS, _purse(), ask)
    assert len(calls) == 2 and len(got) == 3 and not any(s.get("safe") for s in got)
