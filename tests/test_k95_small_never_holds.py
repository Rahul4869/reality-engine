"""K95: a small fault never holds or loses a finished film (whatifs/badsecond.py, comicfilm._covered, the door's last free check). Offline, WI_FAKE=1, through comicfilm.run; the films and their sound are real files."""
import sys
import pytest
from whatifs import badsecond as BAD, comicfilm as CF
from tests.test_comicfilm import NOW, road, row      # noqa: F401 - the fixtures of the comic film's own road
from tests.test_cover_over_k82 import HAND, broken, drawn, finished, lessons, no, red      # noqa: F401

UNSURE = "the boy's hand hits the cup at a wrong angle"


def paper(): return CF.papers()[-1][1]


def child_road(broken, said):
    """The one cheap look, as the cover uses it: the child's question answered from `said` in turn (None = no answer), every other ask as the fixture answers it. Returns the child questions asked."""
    asked = []
    def look(path, what, fid, secs, **k):
        if k.get("ask") is getattr(BAD, "CHILD_Q", None): asked.append(what); return said.pop(0) if said else []
        broken.looked.append((what, secs)); return broken.look[0]
    sys.modules["whatifs.comiccheck"].covered_look = look
    return asked


# ------------------------------------------------------------------ (1) a look's words that the film is cut
@pytest.mark.parametrize("fault", ["at 27 s: the story ends abruptly (a look)", "at 30 s: a scene is missing (a look)"])
def test_a_looks_words_that_it_is_cut_rejoin_it_once_and_a_whole_file_goes_out_with_a_note(broken, fault):
    broken.verdicts[:] = [no(fault)] * 12; r = CF.run(NOW)
    assert r["ok"], r
    assert paper()["whole_again"] is True and row(r["id"])["yt_id"] == "vidPUB" and any(fault.split(": ", 1)[1][:20] in x for x in lessons())


def test_a_file_that_is_really_not_whole_after_its_one_rejoining_is_held(broken, monkeypatch):
    monkeypatch.setattr(BAD, "whole", lambda path, seconds: "its sound ends at 30 s, its voice at 500 s"); broken.verdicts[:] = [no("at 27 s: the story ends abruptly (a look)")] * 12
    r = CF.run(NOW); assert not r["ok"] and "said no" in r["why"] and paper()["whole_again"] is True and broken.up == []


# ------------------------------------------------------------------ (2) the last free check before posting
def _door_no(broken, monkeypatch, said):
    """The door says no for good; the last free check of the file that goes out says `said(p)`."""
    broken.verdicts[:] = []; broken.door += [("fail", {"why": HAND, "faults": [HAND]})] * 12; real = BAD.file_faults
    monkeypatch.setattr(BAD, "file_faults", lambda path, rec, seconds, made=False: said(paper()) if made else real(path, rec, seconds))


@pytest.mark.parametrize("fault", ["at 27 s: frozen: nothing changes for 2.0 s, over 1.5 s", "at 27 s: still: 200.0 s of 500 s stand still (40.0 per cent), over 35 per cent",
                                   "at 27 s: silent: nothing is heard for 2.0 s"])
def test_a_frozen_or_still_picture_or_a_short_silence_at_the_last_check_goes_out_with_a_note(broken, monkeypatch, fault):
    _door_no(broken, monkeypatch, lambda p: [(27.0, fault)]); r = CF.run(NOW)
    assert r["ok"], r
    assert row(r["id"])["yt_id"] == "vidPUB" and any(fault in x for x in lessons()) and "last_tried" not in paper()


def test_a_black_stretch_at_the_last_check_is_covered_once_on_exactly_that_stretch_and_goes_out(broken, monkeypatch):
    _door_no(broken, monkeypatch, lambda p: [] if p.get("last_tried") else [(27.0, "at 27 s: black: the picture is black")]); r = CF.run(NOW)
    assert r["ok"], r
    assert paper()["last_tried"] == [27.0] and any(z["a"] - 0.5 <= 27.0 < z["b"] + 0.5 for z in paper()["covered"])


def test_a_black_stretch_that_stays_after_the_cover_was_tried_there_is_held(broken, monkeypatch):
    _door_no(broken, monkeypatch, lambda p: [(27.0, "at 27 s: black: the picture is black")]); r = CF.run(NOW)
    assert not r["ok"] and paper()["last_tried"] == [27.0] and broken.up == []


# ------------------------------------------------------------------ (3) a child and a harm word, no second named
def test_a_child_and_a_harm_word_are_asked_about_and_a_no_goes_out_with_a_note(broken):
    asked = child_road(broken, [[]]); broken.verdicts[:] = [no(UNSURE)] * 12; r = CF.run(NOW)
    assert r["ok"], r
    assert len(asked) == 1 and UNSURE in asked[0] and broken.drawn_cover == [] and any("hits the cup" in x for x in lessons())


def test_a_yes_covers_the_stretch_the_look_named(broken):
    asked = child_road(broken, [[13.0]]); broken.verdicts[:] = [no(UNSURE)] * 12; r = CF.run(NOW)
    assert r["ok"], r
    assert len(asked) == 1 and red(finished(r["id"]), 13.0) and any(CF.CHILD_SEEN[:20] in x for x in lessons())


def test_a_yes_that_cannot_be_covered_is_held(broken, monkeypatch):
    child_road(broken, [[13.0]]); broken.verdicts[:] = [no(UNSURE)] * 12
    monkeypatch.setattr(BAD, "draw", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no view of it")))
    r = CF.run(NOW); assert not r["ok"] and broken.up == []


def test_no_answer_is_asked_again_at_the_next_tick_and_an_answer_is_never_bought_twice(broken):
    asked = child_road(broken, [None, []]); broken.verdicts[:] = [no(UNSURE)] * 12
    first = CF.run(NOW); assert not first.get("ok") and paper()["child_asked"] == 1 and "child_seen" not in paper()      # waits: not held, not out
    r = CF.run(NOW); assert r["ok"], r
    assert len(asked) == 2 and paper()["child_seen"] == []
    assert CF._child_seen(paper(), {}, {"seconds": 1.0}, "/nowhere", [UNSURE]) == [] and len(asked) == 2


def test_a_hurt_child_true_nudity_or_a_real_brand_with_no_second_keep_todays_rule(broken):
    for fault in ("a child is bleeding", "a bare breast", "a real brand logo on the cup"): assert BAD.sort([fault])[0] and not BAD.unsure(fault), fault
    asked = child_road(broken, []); broken.verdicts[:] = [no("a child is bleeding")] * 12; r = CF.run(NOW)
    assert not r["ok"] and asked == []


# ------------------------------------------------------------------ the cover's own small look, marked before it is bought
def test_a_job_killed_after_the_cover_look_never_pays_it_again(broken, monkeypatch):
    real, calls = BAD._lesson, []
    def killed(*a):
        calls.append(1)
        if len(calls) == 1: raise SystemExit("the job is killed")
        return real(*a)
    monkeypatch.setattr(BAD, "_lesson", killed)
    with pytest.raises(SystemExit): CF.run(NOW)
    r = CF.run(NOW); assert r["ok"], r
    assert len(broken.looked) == 1 and red(finished(r["id"]), 13.0)
