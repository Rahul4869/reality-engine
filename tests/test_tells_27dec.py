"""TELLS (27 Dec 2026): a movement counts only when it TELLS - somebody wants something, does it, and
something changes. Code never invents a deed: the rows writer thinks in deeds before drawing, and after
drawing a viewer without words (three pictures a row, no words) sends back rows that tell nothing. The
measured share of motion only finds the still places; it never chooses a deed. Made-up rows only."""
import copy, json

import pytest

from whatifs import core, moves as MV, stagewrite as ST, stagerows as SR, viewer as VW

LONG = "the hero waits by the door and says nothing much at all today my friend"
FELL = "the company fell today and everyone in the office gasped out loud in shock"

FIVE = ("Every row, before you choose its action: what does he WANT here, what does he DO about it, what CHANGES? A viewer without sound must be able to tell it.",
        "Standing and talking is the last choice: he talks while he does the thing the words are about, or the thing itself fills the picture.",
        "Never a gesture for its own sake: no pointing, waving or nodding that tells nothing.",
        "What flies, falls, breaks or runs is in the row when the words speak of it.",
        "A moment that hurts or stuns may stand still: say still_why in five words; at most one row in six.")


def _lines(*says):
    from whatifs import comicwrite as CW
    return [CW.read_line({"say": s, "who": "hero", "place": "kitchen", "face": "calm"}) for s in says]


def _row(line=0, action="talk", size="waist", move="still", on="hero", **more):
    r = {"line": line, "word": 0, "kind": "scene", "place": "kitchen", "set": "kitchen", "light": "day",
         "camera": {"view": "front", "on": on, "size": size, "move": move},
         "who": [{"person": "hero", "spot": "left", "to_spot": "right" if action == "walk" else None,
                  "action": action, "target": None, "faces": "you", "face": "calm", "holds": None}],
         "things": [], "insert": None, "beats": [], "wants": "he wants tea", "sound": ""}
    r.update(more)
    return r


ROOMS = [{"place": "kitchen", "set": "kitchen"}]
TELLS_ASK = ("These rows only stand and talk. For each: WANTS, DOES, CHANGES in one line, then the row again "
             "with an action, a target, a thing or an insert that shows it; or still_why.")


def _rewritten(entry):
    """The writer's answer for one asked row: he walks to the door and tries the handle (a deed that tells)."""
    r = copy.deepcopy(entry["row"])
    r["who"][0].update(action="walk", to_spot="right")
    r["does"] = "walks to the door and tries the handle"
    return dict(r, i=entry["i"])


class _Ask:
    """The rows writer, counting its calls: answers the tells ask with deeds for the rows it was given."""

    def __init__(self, make=_rewritten):
        self.calls, self.make = [], make

    def __call__(self, role, prompt, **kw):
        self.calls.append((kw.get("step"), prompt))
        asked = json.loads(prompt.split("THE ROWS\n", 1)[1].split("\n\n")[0])
        return {"rows": [self.make(x) for x in asked]}


def _purse(**kw):
    from whatifs import comicwrite as CW
    return CW.Purse("TELLS1", spent=lambda ep: 0.0, **kw)


# ------------------------------------------------------------------ code never invents a deed
def test_the_company_fell_brings_no_fall_and_code_lays_no_pointing(setting):
    setting("MOVE_LAW_ON", "TRUE")
    lines = _lines(FELL, LONG)
    rows = [_row(move="push_in"), _row(line=1)]
    got = ST.move_mend(rows, lines)
    assert got[0]["who"][0]["action"] == "talk"           # not "fall": the word fell in the words is no deed
    assert got[0]["camera"]["move"] == "still"           # only the camera moved: it stands now
    for r in got:                                        # code lays no pointing, reaching or gesture beats
        assert all(p["action"] not in ("fall", "point", "reach") for p in r["who"])
        assert all(b.get("action") not in ("point", "reach") for b in r["beats"])
    for gone in ("_FIT", "fit_deed", "apply_deed", "gesture_beats"):
        assert not hasattr(ST, gone), gone
    assert not hasattr(MV, "mend_rows") and not hasattr(MV, "mend_rounds")
    assert "gestures every 1.2" not in " ".join(ST.move_faults(rows, lines))
    assert "gesture" not in ST.move_mend.__doc__.lower()


def test_move_mend_still_brings_an_acting_room_shot_one_size_nearer(setting):
    setting("MOVE_LAW_ON", "TRUE")
    lines = _lines(LONG, LONG)
    rows = [_row(action="walk", size="room"), _row(line=1, action="walk", size="room", on="all")]
    got = ST.move_mend(rows, lines)
    assert got[0]["camera"]["size"] == "whole"           # one size nearer: he acts and fills the picture
    assert got[1]["camera"]["size"] == "room"            # this row shows the place ("all"): it stands


# ------------------------------------------------------------------ the rows writer thinks in deeds
def test_the_move_lines_are_the_five_of_the_law(setting):
    assert tuple(ST.MOVE_LINES) == FIVE
    setting("MOVE_LAW_ON", "TRUE")
    system = ST.shots_system({"hero"})
    for line in FIVE:
        assert line in system
    setting("MOVE_LAW_ON", "FALSE")
    assert FIVE[0] not in ST.shots_system({"hero"})


def test_does_and_still_why_are_kept_by_norm_and_never_drawn_as_text(setting):
    setting("MOVE_LAW_ON", "TRUE")
    lines = _lines(LONG)
    raw = {"line": 0, "word": 0, "kind": "scene", "place": "kitchen", "light": "day",
           "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
           "who": [{"person": "hero", "spot": "left", "action": "walk", "to_spot": "right",
                    "target": None, "faces": "you", "face": "calm", "holds": None}],
           "things": [], "insert": None, "beats": [], "wants": "he wants tea", "sound": "",
           "does": "walks to the door and tries the handle then stops",
           "still_why": "struck dumb by the news here now"}
    got = ST.norm(copy.deepcopy(raw), lines, ROOMS, {"hero"})
    assert got["does"] == "walks to the door and tries the handle then stops"[:0] or len(got["does"].split()) <= 12
    assert got["does"].startswith("walks to the door")
    assert got["still_why"] and len(got["still_why"].split()) <= 5
    assert SR.clean(got)["does"] == got["does"]          # the stage's own cleaning lets them through
    assert got["does"] not in got["wants"]               # kept in the script, never drawn as text


# ------------------------------------------------------------------ before drawing, once
def test_a_quiet_row_goes_back_to_the_writer_exactly_once_and_its_new_row_is_used(setting):
    setting("MOVE_LAW_ON", "TRUE")
    lines = _lines(LONG, LONG)
    rows = [_row(), _row(line=1, action="walk")]
    ask = _Ask()
    got = ST.tells_rewrite(rows, lines, ROOMS, _purse(), ask)
    assert [s for s, _p in ask.calls] == ["reshoot"]     # one call, the writer's own step
    prompt = ask.calls[0][1]
    assert TELLS_ASK in prompt
    assert LONG in prompt                                # its line, and the rows before and after it
    assert '"i": 0' in prompt and "hero" in prompt and "pad" in prompt
    assert got[0]["who"][0]["action"] == "walk" and got[0]["does"].startswith("walks")
    assert got[1] == rows[1]                             # the row that already acts is untouched


def test_a_row_with_still_why_is_left_alone(setting):
    setting("MOVE_LAW_ON", "TRUE")
    lines = _lines(*([LONG] * 6))
    rows = [_row(action="walk") for _ in range(5)] + [_row(line=5, still_why="struck dumb by it")]
    ask = _Ask()
    got = ST.tells_rewrite(rows, lines, ROOMS, _purse(), ask)
    assert ask.calls == [] and got == rows


def test_at_most_one_row_in_six_may_stand_still_the_later_ones_are_asked_again(setting):
    setting("MOVE_LAW_ON", "TRUE")
    lines = _lines(*([LONG] * 12))
    rows = ([_row(still_why="struck dumb by it"), _row(line=1, still_why="stunned by the news"),
             _row(line=2, still_why="too hurt to move")]
            + [_row(line=i, action="walk") for i in range(3, 12)])
    ask = _Ask()
    got = ST.tells_rewrite(rows, lines, ROOMS, _purse(), ask)
    assert len(ask.calls) == 1
    prompt = ask.calls[0][1]
    assert '"i": 2' in prompt and '"i": 0' not in prompt and '"i": 1' not in prompt
    assert got[0]["still_why"] and got[1]["still_why"]            # the first two of twelve stand
    assert got[2]["who"][0]["action"] == "walk" and not got[2].get("still_why")


def test_no_money_nothing_is_asked_and_the_rows_stay(setting):
    setting("MOVE_LAW_ON", "TRUE")
    lines = _lines(LONG)
    rows = [_row()]
    ask = _Ask()
    got = ST.tells_rewrite(rows, lines, ROOMS, _purse(keep=9999.0, stop=1.0), ask)
    assert ask.calls == [] and got == rows               # no room: the rows stay, the film goes on


# ------------------------------------------------------------------ after drawing: the viewer without words
def test_the_strips_prompt_asks_without_any_words_of_the_film():
    q = VW.STRIP_QUESTION
    assert "You know nothing of this film" in q and "answer NOTHING" in q
    assert "what does the person want, what does he do, what changes" in q
    assert "stands, talks or moves his arms" in q


def test_a_lot_of_motion_that_tells_nothing_goes_back_a_named_deed_stands():
    rows = [_row(), _row(line=1), _row(line=2), _row(line=3, still_why="too hurt to move"),
            _row(line=4, hold=1.0, freeze=["hero"])]
    intervals = [(i * 3.0, (i + 1) * 3.0, i) for i in range(5)]
    strips = {"told": {1: "he wants the door open; he pulls the handle; it opens"}, "nothing": [0]}
    said = {"swipe": [{"from": 9.0, "to": 12.0, "why": "nothing happens"}]}
    shares = [9.0, 0.4, 0.4, 0.1, 0.1]                    # row 0 moves a lot, row 1 hardly at all
    back = VW.tells_back(rows, intervals, strips, said, shares)
    assert [b["row"] for b in back] == [0, 2]             # 1 named its deed; 3 and 4 may stand still
    assert back[0]["saw"]


def test_same_picture_too_long_by_mean_difference_not_by_hash():
    def samples(diff, secs=4.5):
        out = []
        for k in range(int(secs * 2)):
            out.append({"t": k * 0.5, "row": 0, "mean": 200.0, "seen": 3, "light": "day",
                        "place": "kitchen", "diff": diff})
        for s in out[1:]:
            s["diff"] = diff
        return out
    assert {(x["row"], x["why"]) for x in VW.code_stretches(samples(0.4))} == {(0, "same picture too long")}
    assert VW.code_stretches(samples(25.0)) == []


def test_the_four_stage_mends_change_the_drawn_row():
    dark = _row(light="night")
    got = VW.stage_mend(dark, "dark")
    assert got["light"] == "evening" and got["wants"] == dark["wants"]
    empty = _row()
    got = VW.stage_mend(empty, "empty")
    assert VW.seen_of(got) > VW.seen_of(empty) and "[viewer:" not in got["wants"]
    face = _row(size="whole", on="all")
    got = VW.stage_mend(face, "face missing")
    assert got["camera"]["on"] == "hero" and got["camera"]["size"] in ("face", "waist")
    unreadable = _row(size="whole")
    got = VW.stage_mend(unreadable, "cannot read it")
    assert got["camera"]["size"] == "waist"               # the camera nearer, really drawn


def _viewer_script():
    lines = _lines(LONG, "the city wakes and the hero watches from the door quietly")
    rows = [_row(action="walk"), _row(line=1)]
    return {"drawer": "stage", "lines": lines, "rows": rows, "rooms": ROOMS, "paper": {}}


def _viewer_v(script):
    from whatifs import comicwrite as CW
    clock = CW.estimate(script["lines"])
    return {"seconds": float(clock["words"][-1]["t1"] or 4.0), "clock": clock, "units": []}


def test_a_strip_answered_nothing_is_sent_back_with_the_strangers_words_and_only_its_scene_is_drawn_again(tmp_path, monkeypatch, setting):
    from whatifs import comicfilm as CF
    setting("VIEWER_ON", "TRUE"); setting("VIEWER_MENDS_MOST", "2"); setting("MOVE_LAW_ON", "TRUE")
    script, v = _viewer_script(), None
    script = _viewer_script(); v = _viewer_v(script); wd = str(tmp_path)
    p = {"id": "TELLS1", "title": "t", "plan": {}, "flags": {}}
    clock0 = copy.deepcopy(v["clock"])
    evs, drew = [], []
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None)
    monkeypatch.setattr(CF, "mend", lambda p_, s_, e_, wd_: evs.append(copy.deepcopy(e_)) or 0)
    monkeypatch.setattr(CF, "scenes", lambda *a, **k: drew.append(1))
    monkeypatch.setattr(CF, "sound", lambda *a, **k: {"path": wd + "/film.mp4", "missed": [], "sounds": []})
    back = [{"row": 1, "why": "tells", "saw": "he only stands and talks", "from": 3.0, "to": 6.0, "place": "kitchen"}]
    measures = iter([{"mend": [], "lame": [], "back": back, "strips": {"told": {}, "nothing": [1]}, "strongest": []},
                     {"mend": [], "lame": [], "back": [], "strips": {"told": {1: "he tries the door"}}, "strongest": []}])
    ask = _Ask()
    CF._viewer(p, script, v, wd, measure=lambda *a, **k: next(measures), ask=ask)
    assert len(ask.calls) == 1 and "a stranger saw: he only stands and talks" in ask.calls[0][1]
    assert script["rows"][1]["who"][0]["action"] == "walk"          # the writer's new row is drawn
    assert script["rows"][0]["who"][0]["action"] == "walk" and script["rows"][0] == _row(action="walk")
    assert evs == [{"mend": [{"scene": 1}]}]                        # its scene alone drawn again
    assert drew and v["clock"] == clock0                             # words, clock and sound stay


def test_what_still_tells_nothing_is_recorded_and_told_to_the_next_writer(tmp_path, monkeypatch, setting):
    from whatifs import comicfilm as CF
    setting("VIEWER_ON", "TRUE"); setting("VIEWER_MENDS_MOST", "1"); setting("MOVE_LAW_ON", "TRUE")
    script = _viewer_script(); v = _viewer_v(script); wd = str(tmp_path)
    p = {"id": "TELLS9", "title": "t", "plan": {}, "flags": {}}
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None)
    monkeypatch.setattr(CF, "mend", lambda *a, **k: 0)
    monkeypatch.setattr(CF, "scenes", lambda *a, **k: None)
    monkeypatch.setattr(CF, "sound", lambda *a, **k: {"path": wd + "/film.mp4", "missed": [], "sounds": []})
    back = [{"row": 1, "why": "tells", "saw": "NOTHING", "from": 3.0, "to": 6.0, "place": "kitchen"}]
    measure = lambda *a, **k: {"mend": [], "lame": [], "back": back, "strips": {"told": {}, "nothing": [1]}, "strongest": []}
    quiet_ask = _Ask(make=lambda e: dict(copy.deepcopy(e["row"]), i=e["i"]))   # never fixes it
    made = CF._viewer(p, script, v, wd, measure=measure, ask=quiet_ask)         # never a hold
    say = script["lines"][1]["say"]
    assert script["tells"] == [f"row 2: he stands and talks while the words say {say}"]
    assert MV.commonest() and "still: deed talk, place kitchen" in MV.writer_lines()[0]
    assert "still: deed talk, place kitchen" in ST.shots_system({"hero", "Nina"})
    rec = CF.record(p, script, v, {"sounds": [], "missed": []})
    assert rec["tells"] == script["tells"]


# ------------------------------------------------------------------ a Short only from rows that tell
def test_a_short_is_cut_only_from_rows_that_tell(setting):
    from tests.test_scenecut_26dec import film
    from whatifs import scenecut as SC
    script, voice = film()
    setting("MOVE_LAW_ON", "TRUE")
    assert SC.choose(script, voice) is None                       # before any viewer: quiet rows tell nothing
    for r in script["rows"]:
        r["who"][0]["action"] = "walk"; r["who"][0]["to_spot"] = "right"
    assert SC.choose(script, voice) is not None                   # not quiet: they may be cut
    script["told"] = []                                           # the viewer looked and named no deed
    assert SC.choose(script, voice) is None
    script["told"] = list(range(len(script["rows"])))
    assert SC.choose(script, voice) is not None                   # every row's deed was named
