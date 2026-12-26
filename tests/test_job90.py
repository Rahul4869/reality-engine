"""JOB 90: the long film's writer held to today's plan. Made-up stories only."""
import json, os, re
import pytest
from whatifs import comicwrite as CW, comicfilm as CF, filmlaws as FL, core
from tests import test_comicwrite as T


@pytest.fixture(autouse=True)
def plan(monkeypatch): monkeypatch.setattr(CF, "SECONDS", (480.0, 660.0))


def cell(monkeypatch, **cells):
    had = {k: v[0] for k, v in core.DEFAULTS.items()}
    monkeypatch.setattr(core, "settings", lambda refresh=False: dict(had, **cells))


# A: the length comes from comicfilm.SECONDS
def test_a_the_length_and_the_order_come_from_the_films_seconds(monkeypatch, tmp_path):
    assert CW.order_s() == (540, 600) and CW.all_words() == (1344, 1848)
    lines = T.good() * 2; assert any("not 480 to 660" in f for f in CW.counts(lines, CW.estimate(lines)))
    seen = []
    class W(T.Writer):
        def __call__(self, role, prompt, **kw): seen.append((kw["step"], kw["system"])); return super().__call__(role, prompt, **kw)
    CW.run(T.IDEA, "A1", ask=W(), spent=lambda ep: 0.0, work=str(tmp_path))
    words = next(s for k, s in seen if k == "words")
    assert "540 to 600 seconds" in words and "8 to 11 minutes" in words and "9 to 14" not in words and "1,340 to 1,850 words" in CW.law() and "540 to 840" not in CW.law()


def test_a_a_stage_film_is_told_it_is_jointed_people_who_do_things(monkeypatch):
    assert "drawn comic" in CW._system(CW.SPINE)
    cell(monkeypatch, COMIC_DRAWER="stage"); s = CW._system(CW.SPINE)
    assert "jointed people who DO things" in s and "camera stands still" in s and "drawn comic:" not in s


# D: the first ten seconds are three steps
def test_d_the_opening_is_three_steps_of_two_to_four_seconds_with_the_power_in_the_first():
    assert FL.faults(FL.named(T.good()), "long") == []
    ls = T.good(); ls[1]["say"] += " and waits there for long"; got = FL.faults(FL.named(ls), "long"); assert any('"proof" lasts' in s and "2 to 4" in s for s in got), got
    ls = T.good(); ls[0].pop("power"); assert any("first sentence" in s for s in FL.faults(FL.named(ls), "long"))
    for w in ("three steps", "2 to 4 s", "second question", "by second 2.5", "by second 2", "first sentence"): assert w in CW.WORDS_ASK, w


# E: the big moments, one list in the paper
def a_moment(**kw):
    return dict({"line": 0, "word": "", "at": 0.0, "build": [{"from": -1.0, "to": 0.0, "sound": "beep", "cut": "near"}], "out_from": 0.0, "out_to": 1.5, "hit_sound": "gong", "face_from": "calm", "face_to": "surprised"}, **kw)


def test_e_the_paper_holds_one_list_of_moments_and_a_moment_line_may_hold_three_seconds(tmp_path):
    got = CW.run(T.IDEA, "E1", ask=T.Writer(), spent=lambda ep: 0.0, work=str(tmp_path))
    ms = got["paper"]["moments"]
    assert len(ms) == 5 and all(set(m) == set(a_moment()) for m in ms) and not any("moment" in l for l in got["lines"]) and all(got["lines"][m["line"]]["big"] for m in ms)
    line = {"say": "he waits", "place": "p", "hold": 3}
    assert CW.read_line(line)["hold"] == 1.5 and CW.read_line(dict(line, moment={"word": ""}))["hold"] == 3.0 and CW._hold({"hold": 3, "big": True}) == 3.0


@pytest.mark.parametrize("spoil", [dict(face_to=""), dict(build=[]), dict(build=[{"from": -1, "to": 0, "sound": "", "cut": "near"}]), dict(at=None), dict(out_to=1.0), dict(out_to=3.5)])
def test_e_an_empty_field_or_a_wrong_length_is_a_fault(spoil):
    ls = T.good(); ls[30]["moment"].update(spoil); got = FL.faults(FL.named(ls), "long"); assert len(got) == 1 and "moment" in got[0], got


def test_e_moments_at_gives_film_seconds_from_the_word_the_end_and_a_silent_line():
    lines = [CW.read_line({"say": s, "place": "p"}) for s in ("the kettle sings now", "SILENCE [the cup falls, 4]", "he sits down")]
    clock = CW.estimate(lines); assert clock["lines"][1] == {"first": 4, "last": 4, "who": ""} and clock["words"][4]["w"] == "" and clock["words"][4]["t1"] - clock["words"][4]["t0"] == pytest.approx(4)
    paper = {"moments": [a_moment(word="sings", at=0.5), a_moment(line=1, word=0, at=1.0), a_moment(line=2)]}
    a, b, c = CW.moments_at(paper, clock); w = clock["words"]
    assert a["hit"] == pytest.approx(w[2]["t0"] + 0.5, abs=0.01) and a["build"][0]["from"] == pytest.approx(a["hit"] - 1, abs=0.01) and a["out_to"] == pytest.approx(a["hit"] + 1.5, abs=0.01)
    assert b["hit"] == pytest.approx(w[4]["t0"] + 1.0, abs=0.01) and c["hit"] == pytest.approx(w[-1]["t1"], abs=0.01) and c["hit_sound"] == "gong"
