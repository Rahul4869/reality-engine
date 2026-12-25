"""What two strangers found in the first stories the pipeline wrote alone (25 Dec 2026) and its own judge had let through: a man without a voice who speaks, an ask on the stroke of midnight, a name nobody knows, a
narrator who keeps accounts, a wish or a danger that comes too late, a story that gets smaller. The ask is counted by code; the others are asked of the judge. Its answers here are written by hand: that a reader FINDS these faults is no matter of this file."""
import copy
import pytest
from whatifs import models as M, storycold as COLD, storyshort as ST
from whatifs.storyshort import first_list as shipped      # as it ships (tests/conftest.py)
from tests.test_story_write import raw

def tale(): return ST.read(raw())

LINE = {"say": "New rule: you subscribe. Sorry.", "tone": "wicked"}

def judged(monkeypatch, **said): monkeypatch.setattr(M, "ask", lambda *a, **k: dict(said)); return dict(ST.judge(tale(), "SHT")[0])

def shaped(shots, silence, answered):
    """A story with so many pictures a beat, its held breath at (beat, shot), its question answered in beat `answered`."""
    st = copy.deepcopy(tale()); b = st["beats"][0]; one = b["shots"][0]; st["beats"] = []
    for k, n in enumerate(shots, 1): q = copy.deepcopy(b); q["shots"] = [dict(copy.deepcopy(one), seconds=2.0) for _ in range(n)]; q["sound"]["silence"] = silence[1] if k == silence[0] else 0; q["lines"] = [{"who": ST.NARRATOR, "tone": ST.TONES[0], "say": f"Line {k}."}]; st["beats"].append(q)
    st["one_question"] = dict(st["one_question"], answered=answered); return st

@pytest.mark.parametrize("beat, fits", [(1, False), (2, False), (3, True), (4, False), (5, False), (6, False), (7, False), (8, False), (0, False)])
def test_the_ask_stands_where_all_is_well_and_never_near_the_turn(beat, fits):
    st = shaped((1, 2, 2, 2, 2, 3, 3), (5, 2), 6)      # RULES: midnight strikes in picture 9, all of it falls from picture 10 on; the old line stood at the end of beat 5
    assert COLD.ask_fits(st, beat) is fits

def test_an_ask_that_does_not_fit_is_not_said_and_the_writer_hears_of_it(monkeypatch):
    monkeypatch.setattr(COLD, "ask", lambda slate="": "TRUE"); st = shaped((1, 2, 2, 2, 2, 3, 3), (5, 2), 6)
    bad, good = dict(st, ask_line=dict(LINE, beat=5)), dict(st, ask_line=dict(LINE, beat=3)); assert COLD.asked(bad, "x") == ("", bad); a, said = COLD.asked(good, "x"); assert a == "TRUE" and said["beats"][2]["lines"][-1]["say"] == LINE["say"]
    note = lambda s: [say for c, say in ST.faults(s) if c == "ask"]; assert len(note(bad)) == 1 and "turn" in note(bad)[0] and note(good) == [] and note(st) == [] and "ask" not in ST.BROKEN and "turning point" in COLD.ASK_SAY

def test_every_ask_on_the_shelf_fits():
    has = {st["id"]: COLD.ask_fits(st, st["ask_line"]["beat"]) for st in shipped() if st.get("ask_line")}; assert has and all(has.values()), has

def test_a_rule_that_does_not_hold_is_heavy(monkeypatch):
    got = judged(monkeypatch, rule_broken=[{"beat": 2, "what": "he has no voice till midnight and speaks"}]); assert "he has no voice till midnight and speaks" in got["rule_broken"] and "rule_broken" in ST.HEAVY and "rule_broken" not in judged(monkeypatch, rule_broken=[])

@pytest.mark.parametrize("wish, danger, words", [(2, 5, ()), (2, 0, ("go wrong",)), (0, 3, ("wants",)), (2, 90, ("go wrong",)), (90, 90, ("wants", "go wrong"))])
def test_the_wish_and_the_danger_are_clear_in_the_first_third(monkeypatch, wish, danger, words):
    said = judged(monkeypatch, clear_by={"wish": wish, "danger": danger}).get("clear_by", ""); assert bool(said) is bool(words) and all(w in said for w in words)

@pytest.mark.parametrize("said", [None, {}, "early", {"wish": "soon", "danger": 3}, {"wish": 2}])
def test_an_answer_that_is_no_answer_is_no_note(monkeypatch, said): assert "clear_by" not in judged(monkeypatch, clear_by=said)

def test_a_story_that_shrinks_is_told_so(monkeypatch): assert "a street lamp" in judged(monkeypatch, smaller=[{"beat": 2, "what": "the sun has become a street lamp"}])["smaller"]

def test_the_judge_is_asked_for_each_of_them():
    q = {k: ST.JUDGE[ST.JUDGE.index(f'"{k}": '):][:620] for k in ("nowhere", "stiff", "rule_broken", "clear_by", "smaller")}
    for k, words in {"nowhere": ("a name",), "stiff": ("keeps accounts",), "rule_broken": ("without a voice", "undone"), "clear_by": ("wish", "danger", "0 for never"), "smaller": ("smaller", "quiet last")}.items(): assert all(w in q[k] for w in words), (k, q[k])
    asked = [k for _w, ks in ST.SIDES.values() for k in ks]; assert {"rule_broken", "clear_by", "smaller"} <= set(asked) and all(f'"{k}": ' in ST.side(n) for n, (_w, ks) in ST.SIDES.items() for k in ks)
