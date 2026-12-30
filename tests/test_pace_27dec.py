"""27 Dec 2026: the pace of a long film. The word times of six films of 1 to 36 million views gave 2.27 to 3.49 words a second over the whole film and 0.6 to 2.3 quiets over 2 s a minute; our first paper 1.56 and 3.4: each reply waited for its typed second."""
import pytest
from whatifs import comiccheck as CC, comicfilm as CF, comicwrite as CW

def L(i, n=5, **k): return dict({"say": " ".join(f"word{i}x{j}" for j in range(n)), "who": ("hero", "Mina")[i % 2]}, **k)
def slow(): return [L(i, at=round(i * 3.4, 2)) for i in range(60)]          # five words, then it waits for its second
def quick(): return [L(i, **({"hold": 0.8} if i % 6 == 0 else {})) for i in range(60)]


def test_a_paper_that_waits_for_its_seconds_is_named_and_a_quick_one_is_not():
    F = CF.pace_faults(slow()); assert any("words a second" in f for f in F) and any(f.startswith("line 1: ") and "before the reply" in f for f in F), F
    assert CF.pace_faults(quick()) == []
    q = lambda x: {"title": "What If?", "lines": x, "paper": {"people": []}}
    assert [f for p, f in CF.own_faults(q(slow())) if p == "pace"] and not [f for p, f in CF.own_faults(q(quick())) if p == "pace"]


def test_many_quiets_are_named_though_the_words_are_many():
    lines = [x for i in range(60) for x in ([L(i, 11)] + ([{"say": "SILENCE [he looks, 2.5]", "who": ""}] if i % 3 == 0 else []))]
    F = CF.pace_faults(lines); assert len(F) == 1 and "quiets" in F[0], F


def test_a_scene_made_by_hand_and_a_hold_may_rest():
    lines = quick(); lines[20]["opens"] = True; lines[21]["in"] = 5.0; lines[22]["in"] = 8.0
    assert CF.pace_faults(lines) == []
    lines[21].pop("in"); lines[21]["at"] = 60.0; assert [f for f in CF.pace_faults(lines) if f.startswith("line 20: ")]


def test_the_clock_before_the_voice_is_laid_as_the_voice_will_be():
    c = CF.plan_clock(slow()); T, end = CW.times(c); assert abs(T[10][0] - 34) < 0.05 and abs(end - (59 * 3.4 + 5 / CW.WPS)) < 0.1 and len(c["lines"]) == 60
    c = CF.plan_clock([{"say": "SILENCE [a door, 1.5]", "who": ""}, L(0), {"say": "SILENCE [rain, 1]", "who": ""}, L(1)]); T, _e = CW.times(c); assert [round(a, 1) for a, _b in T] == [0.0, 1.5, 3.3, 4.5]


def test_a_written_paper_meets_the_same_law():
    talk = [L(i, 6, hold=1.4) for i in range(80)]; at = lambda ls: [f for f in CW.counts(ls, CW.estimate(ls)) if "words a second" in f]
    assert at(talk) and not at([dict(l, hold=0) for l in talk])


def test_nothing_is_paid_for_a_slow_paper(monkeypatch):
    monkeypatch.setattr(CF, "asked", lambda: ("kettle", 84.0)); monkeypatch.setattr(CF, "papers", lambda: []); said = []; monkeypatch.setattr(CF, "log", lambda m, *a: said.append(m))
    for lines, ok in ((slow(), False), (quick(), True)):
        monkeypatch.setattr(CF.ST, "paper_of", lambda *_: {"lines": lines, "people": [{"name": "hero"}, {"name": "Mina"}]}); assert bool(CF._own_due()) is ok
    assert "pace" in said[0] and "word1x" not in said[0]


@pytest.mark.parametrize("desk, sec, held", [(True, 455.0, False), (True, 380.0, True), (False, 430.0, True), (False, 455.0, False)])
def test_a_quick_paper_of_the_desk_may_be_shorter(desk, sec, held):
    lo, hi = CF.length_of({"desk": "kettle"} if desk else {}); assert (not lo <= sec <= hi) is held and CC.length_of({"desk": desk}) == (lo - 2, hi + 2)


def test_the_voices_themselves_meet_the_same_law_and_a_slow_reading_is_told(monkeypatch):
    said = []; monkeypatch.setattr(CF, "log", lambda m, *a: said.append(m)); p = {"id": "SC-P"}
    assert CF.pace_faults(quick(), CF.plan_clock(quick())) == [] and CF.tell_pace(p, quick(), CF.plan_clock(quick())) == [] and not said and "pace" not in p
    drawl = CF.plan_clock(quick()); [w.update(t0=w["t0"] * 1.7, t1=w["t1"] * 1.7) for w in drawl["words"]]      # the same quick paper, read slowly
    F = CF.tell_pace(p, quick(), drawl); assert any("words a second" in f for f in F) and p["pace"] == F[:6] and len(said) == 1 and "word1x" not in said[0], said
    CF.tell_pace(p, quick(), drawl); assert len(said) == 1, "a job that takes the kept voices up again does not tell it twice"
