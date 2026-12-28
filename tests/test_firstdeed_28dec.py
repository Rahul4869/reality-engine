"""THE FIRST DEED (done by second 5), WHO DOES WHAT, and the three law lines (28 Dec 2026)."""
import pytest
from whatifs import comicwrite as CW, filmlaws as FL
from whatifs import paintplan as PP
from whatifs import storyshort as SS


def law_lines():
    t = SS._file("LONG_LAW.md")
    return {l.split(".")[0]: l for l in t.splitlines() if l.startswith("L") and l[1:2].isdigit()}


def test_the_first_deed_is_done_by_second_5():
    assert FL.STEP_BY_S == (1.0, 5.0, 8.0)
    t = law_lines()
    assert list(t) == [f"L{n}" for n in range(1, len(FL.SHORT_TEXT.splitlines()) + 1)] and len(t) == 15
    assert "done by second 5" in t["L2"]
    assert len(FL.SHORT_TEXT.splitlines()) == len(t)


def test_the_second_30_words_are_gone_from_the_law_words():
    assert "by second 30" not in CW.SPINE
    assert "by second 30" not in CW.MEND
    assert "the first by second 5" in CW.SPINE


def _paper(clock, lines, opening):
    return {"lines": lines, "clock": clock, "opening": opening}


def test_the_first_deed_check_names_the_line_and_its_second():
    clock = {"words": [{"w": "a", "t0": 0.0, "t1": 0.5}, {"w": "b", "t0": 6.0, "t1": 6.5}],
             "lines": [{"first": 0, "last": 0}, {"first": 1, "last": 1}]}
    lines = [{"say": "a", "opening": "impossible"}, {"say": "b", "opening": "proof"}]
    got = FL.faults(_paper(clock, lines, {"impossible": 0, "proof": 1}), "long")
    first = [s for s in got if "the first deed is done by second 5" in s]
    assert first, got
    assert "line 1 (at 6.0 s)" in first[0] and "not by second 6:" in first[0]


def test_no_line_before_the_deed_may_explain():
    clock = {"words": [{"w": "a", "t0": 0.0, "t1": 0.5}, {"w": "b", "t0": 0.5, "t1": 1.0},
                        {"w": "c", "t0": 1.5, "t1": 2.0}], "lines": [{"first": 0, "last": 0}, {"first": 1, "last": 1}, {"first": 2, "last": 2}]}
    lines = [{"say": "the rule is that the bus leaves"}, {"say": "b c", "opening": "impossible"}, {"say": "c", "opening": "proof"}]
    got = FL.faults(_paper(clock, lines, {"impossible": 1, "proof": 2}), "long")
    assert any("before the first deed" in s for s in got), got


def test_a_calm_line_with_a_person_in_it_is_no_fault_once_the_danger_stands_before_it():
    lines = [{"say": "a", "loss": True}, {"say": "b", "calm": True, "who": "hero"}]
    assert not [s for s in FL.faults({"lines": lines}, "long") if "calm moment" in s]


def test_the_three_law_lines_are_in_the_long_law():
    t = law_lines()
    assert "ONE TOUCH" in t["L12"] and "within the first 45 seconds" in t["L12"] and '"touch"' in t["L12"]
    assert "CALM MOMENT INSIDE A FIGHT" in t["L13"] and "danger already in the picture behind it" in t["L13"]
    assert '"it" MUST BE SEEN' in t["L14"] and "never only said" in t["L14"]
    for k in ("L12", "L13", "L14"):
        assert "Example" in t[k]


def test_the_orders_say_the_law_sentences():
    for step in (CW.SPINE, CW.WORDS_ASK):
        assert "The first deed of the power, or the first impossible event without a power, is done by second 5" in step
    assert "Right (two lines)" in CW.SPINE and "Wrong (two lines)" in CW.SPINE
    assert "within the first 45 seconds" in CW.WORDS_ASK
    assert "danger already in the picture behind it" in CW.WORDS_ASK
    assert "never only said" in CW.WORDS_ASK


def test_a_painted_shot_with_only_a_camera_move_is_refused():
    v = {"layers": [{"place": "shore"}], "camera": "push"}
    F = PP._view_faults(v, 1, {}, {}, {}, {}, None, "", None)
    assert any("nothing acts or reacts" in s for s in F), F


def test_the_shot_order_says_who_does_what():
    out = PP.shots_system([])
    assert "Before you write a shot, say who does what in it that a deaf viewer would retell" in out and "done by second 5" in out
    assert "Before you write a shot" not in PP.order({"kind": "place", "of": "shore", "look": "A shore", "layout": "grid", "ground": "none", "fields": []})
