"""CLIP WORDS (22 Dec 2026; P1 part C): the thing in a form-D Short's picture moves by itself, in one clear motion, while the camera holds still - as
the samples its look was chosen on were bought. Every other form keeps its clips' words. Fake mode, no keys, no network."""
import pytest
from whatifs import anim as ANIM, looks as LK, shorts2 as SH
from tests import test_s1d_look as LT

BEGUN = "The movement has already begun in the first frame. The camera holds still. "


def _full(text): return text if text.endswith((".", "!", "?")) else text + "."


# ------------------------------------------------------------------ commit 1: the camera holds still
def test_a_form_d_clip_is_asked_with_a_still_camera(monkeypatch, tmp_path, setting):
    setting("SHORT_PICTURE_MEND_ON", "FALSE")
    _bought, shots, _sheet, err = LT._make(tmp_path, monkeypatch, setting, "SHCW1"); assert err is None, err
    assert LT.CLIPS
    for c in LT.CLIPS:
        assert "The camera holds still" in c["text"] and "moves around" not in c["text"] and "stays close" not in c["text"], c["text"]
        assert c["text"] == BEGUN + _full(shots[c["i"]]["picture"]) + f" {ANIM.AVOID}.", c["text"]


@pytest.mark.parametrize("end, said", [("a lump of water on his face", "a lump of water on his face."), ("The corn sinks.", "The corn sinks."), ("a road, ", "a road."), ("Look!", "Look!")])
def test_the_pictures_words_end_with_one_full_stop(end, said):
    assert LK.clip_words({"picture": end}) == BEGUN + said + f" {ANIM.AVOID}."


def test_every_other_form_keeps_its_words():
    tail = f" a kettle floats. {ANIM.AVOID}."
    assert SH._sight_motion("a kettle floats", "close") == "The thing in this picture is alive from the first frame; the camera stays close on it and moves around it." + tail
    assert SH._sight_motion("a kettle floats", "unseen") == "The thing in this picture is alive from the first frame; the camera travels through it, showing what eyes cannot see." + tail
    assert SH._sight_motion("a kettle floats") == ("The thing in this picture is alive from the first frame; the camera is the viewer's own eyes and moves as they would here - "
                                                   "stepping in, looking up, turning toward it." + tail)
    assert SH._motion_prompt("a kettle floats", "chain") == "The camera keeps moving forward from this exact frame, without a cut." + tail
    assert SH._motion_prompt("a kettle floats", "picture") == "The impossible thing is already happening in the first frame; a slow first-person move forward." + tail


def test_a_picture_that_stands_in_moves_by_its_own_words(monkeypatch, tmp_path, setting):
    """Job 54 on form D: a shot that shows its neighbour's picture seen closer is asked with the neighbour's words, never its own."""
    setting("SHORT_PICTURE_MEND_ON", "FALSE"); real = SH._stills_record
    def stands(ep, eye, redo):
        a, b = [s["i"] for s in shots if s.get("src") == "picture" and s["type"] == "kling"][-2:]; at.extend((a, b))
        shots[b]["stands"] = a; return real(ep, eye, redo)
    shots, at = [], []; shape = LT.SEAT.shape
    monkeypatch.setattr(LT.SEAT, "shape", lambda *a, **k: (lambda pl: (shots.extend(pl["shots"]), pl)[1])(shape(*a, **k)))
    monkeypatch.setattr(SH, "_stills_record", stands)
    _bought, _shots, _sheet, err = LT._make(tmp_path, monkeypatch, setting, "SHCW2"); assert err is None, err
    said = {c["i"]: c["text"] for c in LT.CLIPS}; a, b = at; assert shots[a]["picture"] != shots[b]["picture"], shots[a]
    assert said[b] == said[a] and shots[b]["picture"] not in said[b], said[b]
