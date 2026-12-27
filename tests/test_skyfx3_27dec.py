"""The third pieces of the sky (whatifs/skyfx3.py): a golden ripple that takes its time to arrive, a black jag that runs the other way, a sea and a fist for them to meet."""
import numpy as np, pytest
from whatifs import skyfx as SF

W, H = 320, 180
def pic(t, *do, base=(60, 40, 30)): return SF.draw({"w": W, "h": H, "fps": 60, "secs": 3, "base": list(base), "do": list(do)}, round(t * 60)).astype(int)
R = {"piece": "ripple", "at": [.1, .8], "to": [.8, .3], "t0": .2, "t1": 1.2}
J = {"piece": "jag", "at": [.8, .3], "to": [.1, .8], "t0": .2, "t1": .6}
def gold(im): return (im[..., 2] > 150) & (im[..., 0] < im[..., 2] - 60)
def reach(m, x, y): Y, X = np.where(m); return np.hypot(X - x * W, Y - y * H).max() if len(X) else 0


@pytest.mark.parametrize("q", [R, J, {"piece": "sea"}, {"piece": "fist", "t0": 0, "t1": .5}])
def test_every_piece_is_known_and_the_same_each_time(q): assert (pic(.7, q) == pic(.7, q)).all() and np.abs(pic(.7, q) - pic(.7)).max() > 50


def test_the_gold_leaves_the_mouth_runs_and_arrives_at_its_time():
    d = np.hypot(.7 * W, .5 * H); a = [reach(gold(pic(t, R)), .1, .8) for t in (.15, .4, .8, 1.2)]; assert a[0] == 0 and 5 < a[1] < a[2] < a[3] and abs(a[3] - d) < .08 * W


def test_what_it_runs_through_trembles_and_what_it_has_not_reached_does_not():
    s = {"piece": "sky", "horizon": 1.2}; g = pic(.5, s, R) - pic(.5, s); assert np.abs(g[100:150, 30:80]).mean() > 2 and np.abs(g[:40, 270:]).max() == 0


def test_the_gold_is_thrown_back():
    q = {**R, "back": .8, "gone": 1.6}; a = [reach(gold(pic(t, q)), .1, .8) for t in (.78, 1.1, 1.7)]; assert a[0] > a[1] > a[2] == 0


def test_the_jag_is_black_with_a_light_rim_and_grows_towards_its_end():
    base = (120, 120, 120); a = [reach(pic(t, J, base=base).max(2) < 40, .8, .3) for t in (.15, .3, .45, .62)]; im = pic(.62, J, base=base); assert a[0] == 0 and 0 < a[1] < a[2] < a[3] and (im.min(2) > 215).sum() > 30


def test_the_fist_comes_trembles_when_it_hears_and_stands():
    q = {"piece": "fist", "at": [.6, .5], "t0": 0, "t1": 1, "heard": .6}; s = lambda a: np.abs(pic(a, q) - pic(a + 1 / 60, q)).mean(); assert s(.5) > .3 and s(.7) > .3 and s(2.0) < .05


def test_a_block_with_cut_corners_never_crosses_itself():
    from whatifs.skyfx3 import block
    P = np.array(block(.1, .2, .5, .3, .4, .3)); a = np.roll(P, -1, 0) - P; b = np.roll(a, -1, 0); z = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]; assert len(P) == 8 and (z > 0).all()


def test_the_gold_can_be_drawn_in_two_halves_so_that_a_figure_stands_inside_it():
    a, b, c = (gold(pic(.9, {**R, **k})) for k in ({}, {"half": "near"}, {"half": "far"})); assert b.sum() > 20 and c.sum() > 20 and (b & c).sum() < .35 * min(b.sum(), c.sum()) and (gold(pic(.9, {**R, "half": "far"}, {**R, "half": "near"})) & a).sum() > .8 * a.sum()
