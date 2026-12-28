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


def test_the_fist_comes_and_when_it_hears_stands_without_a_shiver():
    q = {"piece": "fist", "at": [.6, .5], "t0": 0, "t1": 1, "heard": .6}; s = lambda a: np.abs(pic(a, q) - pic(a + 1 / 60, q)).mean(); assert s(.5) > .3 and s(.7) < s(.5) and s(2.0) < .05


def test_a_block_with_cut_corners_never_crosses_itself():
    from whatifs.skyfx3 import block
    P = np.array(block(.1, .2, .5, .3, .4, .3)); a = np.roll(P, -1, 0) - P; b = np.roll(a, -1, 0); z = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]; assert len(P) == 8 and (z > 0).all()


def test_the_gold_can_be_drawn_in_two_halves_so_that_a_figure_stands_inside_it():
    a, b, c = (gold(pic(.9, {**R, **k})) for k in ({}, {"half": "near"}, {"half": "far"})); assert b.sum() > 20 and c.sum() > 20 and (b & c).sum() < .35 * min(b.sum(), c.sum()) and (gold(pic(.9, {**R, "half": "far"}, {**R, "half": "near"})) & a).sum() > .8 * a.sum()


def test_a_smaller_city_makes_what_stands_before_it_larger():
    tall = lambda k: (np.abs(pic(.1, {"piece": "city", "horizon": .8, "size": k, "lamps": 0}) - pic(.1)).max(2) > 5)[:int(.8 * H)].sum(); assert 0 < tall(.4) < .6 * tall(1)


def test_dust_runs_to_both_sides_from_the_blow():
    q = {"piece": "dust", "at": [.5, .9], "t0": .5}; wide = lambda t: np.ptp(np.where(np.abs(pic(t, q) - pic(t)).max(2) > 5)[1]); assert (pic(.4, q) == pic(.4)).all() and 20 < wide(.7) < wide(1.4)


def test_wisps_of_cloud_leave_the_middle_free_and_are_blown_away():
    q = {"piece": "veil", "y": [.4], "x": .5, "free": .2, "t0": 1.0}; d = lambda t: np.abs(pic(t, q) - pic(t)).max(2) > 5; a = d(.5); assert a[:, :90].sum() > 200 and a[:, 145:175].sum() == 0 and d(2.6).sum() == 0


def test_a_city_is_crushed_only_under_the_blow():
    q = {"piece": "city", "horizon": .8, "lamps": 0, "crush": {"at": .5, "t0": .5, "r": .12}}; a, b = pic(.4, q), pic(1.5, q); d = np.abs(a - b).max(2) > 5; assert d[:, 130:190].sum() > 60 and d[:, :70].sum() == 0 and d[:, 250:].sum() == 0


def test_stones_fly_up_from_the_blow_and_come_down_again():
    q = {"piece": "dust", "at": [.5, .9], "t0": .2, "h": .001, "stones": 30}; top = lambda t: np.where(np.abs(pic(t, q) - pic(t)).max(2) > 12)[0]; assert len(top(.15)) == 0 and top(.35).min() > top(.6).min() + 5 and len(top(2.9)) == 0


def test_a_blade_leaves_an_arc_that_runs_and_is_gone():
    q = {"piece": "slash", "at": [.5, .6], "r": .25, "a0": 0, "a1": 200, "t0": .5, "t1": .7}; m = lambda t: np.abs(pic(t, q) - pic(t)).max(2) > 40; assert m(.45).sum() == 0 and m(.58)[:, 190:].sum() > 50 and m(.58)[:, :120].sum() == 0 and m(.70)[:, :120].sum() > 50 and m(1.1).sum() == 0
