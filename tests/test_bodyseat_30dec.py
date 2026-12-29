"""RULES 57 (30 Dec 2026): a whole being painted in a tall field is seated by its own head and feet; the camera goes to its face; the drawn sky fills the frame."""
import os, sys
import numpy as np
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from whatifs import paintplan as PP

BOX = [.2, .05, .8, .97]; EYES = [{"up": [[.42, .14], [.46, .14]], "low": [[.42, .15], [.46, .15]]}, {"up": [[.54, .14], [.58, .14]], "low": [[.54, .15], [.58, .15]]}]
TALL = {"wh": [418, 941], "box": BOX, "eyes": EYES}


def edges(seat, w=1920, h=1080, pw=418, ph=941):
    """Where the top and the foot of the being stand in the frame, in parts of its height."""
    size, shift, _ = seat; f = size * max(w / pw, h / ph); cy = .5 + shift[1] * w / h
    return cy + (BOX[1] - .5) * ph * f / h, cy + (BOX[3] - .5) * ph * f / h


@pytest.mark.parametrize("word", list(PP.BODY))
@pytest.mark.parametrize("at", [[0, 0], [-.18, 0], [0, .09], [0, -.09]])
def test_the_eyes_are_always_in_the_picture(word, at):
    size, shift, eyes = PP._body_seat("x.png", word, at, TALL)
    assert .05 < eyes[0] < .95 and .05 < eyes[1] < .62, (word, at, eyes)


@pytest.mark.parametrize("word", ["small", "whole"])
def test_small_and_whole_show_head_and_feet(word):
    top, foot = edges(PP._body_seat("x.png", word, [0, 0], TALL))
    assert top >= .03 and foot <= 1.0 and abs((foot - top) - PP.BODY[word]) < .01


@pytest.mark.parametrize("word", ["large", "waist", "face"])
def test_a_closer_word_cuts_the_feet_never_the_head(word):
    top, foot = edges(PP._body_seat("x.png", word, [0, 0], TALL))
    assert foot > 1.0 and (top >= 0 or word == "face")


def test_a_wide_field_or_nothing_measured_stays_as_it_was():
    assert PP._body_seat("x.png", "whole", [0, 0], dict(TALL, wh=[1600, 900])) is None
    assert PP._body_seat("x.png", "whole", [0, 0], {"wh": [418, 941]}) is None


def test_a_meant_aim_is_kept_and_a_loose_one_is_not():
    shot = {"layers": [{"alive": "a"}, {"piece": "hit", "at": [.8, .7], "t0": .5}]}
    assert PP._aimed(shot, [.78, .68]) and not PP._aimed(shot, [.5, .5])


def test_every_size_word_is_told_to_the_director():
    said = "\n".join(PP.menu()) if isinstance(PP.menu(), list) else str(PP.menu())
    assert set(PP.BODY) == set(PP.SIZES) == set(PP.BODY_SAYS)
    for w in PP.SIZES: assert PP.BODY_SAYS[w] in said


def test_the_sky_put_behind_a_shot_without_a_place_leaves_no_black_strip():
    from whatifs import skyfx
    im = np.zeros((90, 160, 3), np.float32)
    assert skyfx.sky(im.copy(), {"horizon": 1.25}, .5)[-6:].max(axis=2).min() > 8
