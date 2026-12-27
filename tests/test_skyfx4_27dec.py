"""The fourth pieces (whatifs/skyfx4.py): lines that light up where the ripple washes over them, a picture that shivers and then stands, a sawtooth front that a hand can bend, a ribbon that carries earlier pictures."""
import cv2, numpy as np, pytest
from whatifs import skyfx as SF

W, H = 320, 180
def pic(t, *do, base=(60, 40, 30)): return SF.draw({"w": W, "h": H, "fps": 60, "secs": 3, "base": list(base), "do": list(do)}, round(t * 60)).astype(int)
SKY = {"piece": "sky", "horizon": 1.2, "wind": 0}
B = {"piece": "ripple", "at": [.1, .7], "to": [.8, .4], "t0": .2, "t1": 1.0, "col": [255, 150, 40], "light": [255, 240, 205], "thin": .5}
SAW = {"piece": "saw", "path": [[.9, .5, .02], [.4, .6, .08], [.3, .2, .05]], "go": [[.2, 0], [1.2, 1]]}
def new(t, q, *u): return np.abs(pic(t, *u, q) - pic(t, *u)).max(2) > 30


def test_a_thin_ripple_has_less_ink_than_a_thick_one(): f = lambda k: (np.abs(pic(.8, {**B, "thin": k}) - pic(.8)).max(2) > 90).sum(); assert 0 < f(.4) < .75 * f(1.2)


def test_the_lines_of_what_it_passes_light_up_and_only_there():
    a, b = pic(.7, SKY, {**B, "wash": 1}), pic(.7, SKY, B); d = (a - b)[..., 0]; assert (d[80:140, 40:190] > 25).sum() > 60 and (d[:, 280:] > 25).sum() == 0


def test_the_whole_picture_shivers_for_half_a_second_and_then_stands():
    q = {"piece": "tremble", "t0": .5, "dur": .5}; m = lambda t: np.abs(pic(t, SKY, q) - pic(t, SKY)).mean(); assert m(.45) == 0 and min(m(.6), m(.7), m(.8)) > .8 and m(1.02) == 0
    s = np.abs(pic(.7, SKY, q) - pic(.7 + 1 / 60, SKY, q)).mean(2); assert min(s[:60, :100].mean(), s[100:, 220:].mean(), s[60:120, 100:220].mean()) > .2


def test_the_front_of_teeth_comes_from_far_and_grows_and_turns_up():
    x = lambda t: np.where(new(t, SAW)); assert len(x(.15)[0]) == 0 and x(.5)[1].min() > .5 * W and x(1.3)[1].min() < .36 * W and x(.7)[0].min() > .3 * H and x(1.3)[0].min() < .25 * H


def test_teeth_are_teeth():
    m = new(1.3, SAW)[90:130, 110:240]; low = np.array([np.where(c)[0].max() if c.any() else 0 for c in m.T]); assert (np.abs(np.diff(np.sign(np.diff(low)[np.diff(low) != 0]))) > 0).sum() >= 6


def test_white_is_white_black_is_black():
    f = lambda c: pic(1.3, {**SAW, "col": c}, base=(120, 120, 120)); assert (f("white").min(2) > 225).sum() > 300 and (f("black").max(2) < 45).sum() > 300


def test_the_tail_can_follow_so_that_it_leaves(): assert new(1.8, {**SAW, "tail": [[1.3, 0], [1.7, 1]]}).sum() == 0


def test_a_ribbon_carries_earlier_pictures_one_can_see_through(tmp_path):
    im = np.zeros((90, 60, 3), np.uint8); im[:] = (0, 250, 0); im[10:85, 15:45] = (60, 90, 240); p = str(tmp_path / "p.png"); cv2.imwrite(p, im); q = {**SAW, "path": [[1.0, .5, .1], [0, .5, .1]], "col": "black"}
    a, b = pic(1.4, {**q, "pics": [{"pic": p, "s": .5, "h": .004}]}), pic(1.4, {**q, "pics": [{"pic": p, "s": .5, "h": .3}]}); d = (b - a)[..., 2]; assert 25 < np.percentile(d[70:110, 145:175], 90) < 200 and np.abs(b - a)[:, :100].max() == 0


def painted(tmp_path, name="f.png"):
    im = np.zeros((200, 120, 3), np.uint8); im[:] = (0, 250, 0); im[20:190, 30:90] = (150, 90, 60); im[100:104, 30:90] = (10, 10, 10); p = str(tmp_path / name); cv2.imwrite(p, im); return p


def test_gold_grows_over_a_painted_figure_from_one_place_and_keeps_its_ink(tmp_path):
    from whatifs import paintlive as PL
    painted(tmp_path); L = PL.Layer({"pic": "f.png", "green": 1, "gold": {"at": [.5, .95], "k": [[1, 0], [2, 1], [3, 1], [4, 0]]}}, str(tmp_path)); f = lambda t: L.seen(t, 0); g = lambda t: ((f(t)[..., 2] > f(t)[..., 0] + 40) & (L.a > .5))
    assert g(.5).sum() == 0 and g(1.5)[150:185, 40:80].mean() > .7 and g(1.5)[25:60, 40:80].mean() < .1 and g(2.5)[25:185, 35:85].mean() > .85 and f(2.5)[102, 60].max() < 90
    assert np.allclose(f(4.5), f(.5)) and 0 < g(3.5).sum() < g(2.5).sum()


def test_gold_runs_along_a_way_and_back():
    q = {"piece": "seam", "path": [[.1, .8], [.5, .6], [.9, .7]], "k": [[.2, 0], [1.2, 1], [2, 1], [2.8, 0]], "w": .02}; x = lambda t: np.where(new(t, q))[1]; assert len(x(.1)) == 0 and x(.7).max() < x(1.4).max() and x(1.4).max() > .8 * W and len(x(2.9)) == 0


RANKS = {"piece": "ranks", "horizon": .3, "rows": 12, "t0": .5, "speed": 1.0}
def test_spears_snap_upright_row_after_row_as_the_ripple_passes(tmp_path):
    p = painted(tmp_path); q = {**RANKS, "pics": [p], "from": "near"}; top = lambda t, a, b: np.abs(pic(t, q) - pic(t, {**q, "t0": 99}))[a:b].max(2) > 30; assert top(.45, 0, H).sum() == 0 and top(.75, 90, H).sum() > 40 and top(.75, 0, 66).sum() < 12 and top(2.5, 40, 66).sum() > 12


def test_there_are_as_many_as_the_rows_can_hold(tmp_path):
    from whatifs.skyfx4 import places
    n = sum(len(r["x"]) for r in places({"horizon": .35}, 9 / 16)); assert n >= 10000


def test_they_fold_down_and_leave_the_sky_free(tmp_path):
    p = painted(tmp_path); q = {**RANKS, "pics": [p], "rows": 4, "deep": 2, "fold": 1.2}; hi = lambda t: np.where(np.abs(pic(t, q) - pic(t)).max(2).max(1) > 30)[0].min(); mass = lambda t: (np.abs(pic(t, q) - pic(t)).max(2) > 30).sum(); assert hi(2.8) > hi(1.1) and mass(2.8) < .8 * mass(1.1)


BIG = {**RANKS, "rows": 40, "deep": 12}
def test_one_sees_the_ripple_run_over_the_heads(tmp_path):
    p = painted(tmp_path); blue = lambda t: (lambda d: ((d[..., 0] > 40) & (d[..., 0] > d[..., 2] + 15)))(pic(t, {**BIG, "pics": [p]}) - pic(t, {**BIG, "pics": [p], "blue": 0})); y = lambda t: np.where(blue(t))[0].mean(); assert blue(.45).sum() == 0 and blue(.8).sum() > 200 and y(.7) > y(1.1) + 8 and blue(2.2).sum() < 20


def test_who_folds_down_can_have_a_painting_of_his_own(tmp_path):
    p = painted(tmp_path); im = np.zeros((100, 120, 3), np.uint8); im[:] = (0, 250, 0); im[10:95, 20:100] = (230, 60, 230); cv2.imwrite(str(tmp_path / "k.png"), im); q = {**RANKS, "pics": [p], "low": [str(tmp_path / "k.png")], "rows": 4, "deep": 2, "fold": 1.2}; pink = lambda t: (lambda i: ((i[..., 0] > 150) & (i[..., 2] > 150) & (i[..., 1] < 130)).sum())(pic(t, q)); assert pink(1.1) == 0 and pink(2.8) > 800


def test_an_army_that_stands_still_breathes(tmp_path):
    p = painted(tmp_path); q = {**RANKS, "pics": [p], "rows": 4, "deep": 2, "blue": 0}; assert np.abs(pic(2.2, q) - pic(2.5, q)).mean() > .3


def test_far_rows_stand_in_no_pattern():
    from whatifs.skyfx4 import places
    r = places({}, 9 / 16); o = np.array([((q["x"][q["x"] > .9][0] - .9) / (q["s"] * .80)) for q in r[:60]]); assert np.abs(np.exp(2j * np.pi * np.diff(o, 2)).mean()) < .4      # from row to row the shift itself must not run on evenly


def test_the_ripple_is_born_round_not_with_cut_sides(tmp_path):
    p = painted(tmp_path); q = {"piece": "ranks", "horizon": .3, "rows": 40, "t0": .5, "speed": .95, "pics": [p]}; high = lambda t: (np.abs(pic(t, q) - pic(t, {**q, "blue": 0})).max(2) > 40).sum(0)
    for t in (.517, .534, .55): assert high(t).max() > 20 and np.abs(np.diff(high(t)[::8])).max() < 14, t      # its height grows from the edge inward, it is no wall
