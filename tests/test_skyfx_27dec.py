"""Pieces at the scale of the sky (whatifs/skyfx.py) and the painting that lives (whatifs/paintlive.py): what they promise, on small pictures."""
import json
import cv2, numpy as np, pytest
from whatifs import paintlive as PL, skyfx as SF

W, H = 320, 180
def pic(t, *do, base=(60, 40, 30)): return SF.draw({"w": W, "h": H, "fps": 60, "secs": 2, "base": list(base), "do": list(do)}, round(t * 60))
ALL = {"sky": {"ring": {"at": [.5, .5], "t0": .2}}, "city": {}, "stars": {"n": 300, "die": {"t0": .2, "t1": 1.5}}, "giant": {}, "earth": {"at": [.5, .4], "ring": {"at": [.1, -.8], "t0": .2}}, "meteor": {"at": [.5, .4], "stop": 1}, "man": {"at": [.5, 1]}, "ground": {"at": [.5, .8], "t0": .2}, "bolts": {"at": [.5, .6], "t0": .2}, "embers": {"at": [.5, .9], "t0": .2}, "lines": {"at": [.5, .5], "t0": .2}, "hit": {"at": [.5, .5], "t0": .2}, "sun": {"at": [.5, .5], "t0": .2, "t1": 1.5, "r": [.3, .02]}}


@pytest.mark.parametrize("name", list(SF.PIECES))
def test_every_piece_changes_the_picture_and_is_the_same_each_time(name):
    a, b = pic(.25, {"piece": name, **ALL[name]}), pic(.25, {"piece": name, **ALL[name]}); assert (a == b).all() and np.abs(a.astype(int) - pic(.25)).max() > 25


def test_the_stars_go_out_and_the_giant_has_none():
    q = {"piece": "stars", "n": 900, "die": {"t0": .2, "t1": 1.6}}; light = [int((pic(t, q).max(2) > 150).sum()) for t in (0, .9, 1.9)]; assert light[0] > light[1] > light[2] == 0
    g = pic(1.9, {"piece": "stars", "n": 900}, {"piece": "giant", "at": [.5, 1.05], "size": .6}); assert g[130:170, 150:170].max() < 30


def test_the_blow_is_two_pictures_of_24_black_and_white_and_the_second_is_the_first_turned_round():
    do = [{"piece": "sky"}, {"piece": "hit", "at": [.5, .5], "t0": .5}]; f = [SF.draw({"w": W, "h": H, "fps": 24, "secs": 2, "do": do}, n) for n in (11, 12, 13, 14)]
    grey = [int(np.ptp(x.astype(int), axis=2).max()) < 20 for x in f]; assert grey == [False, True, True, False] and np.abs(f[1].astype(int) + f[2] - 255).mean() < 12


def test_the_ring_clears_the_sky_from_its_middle_outward():
    q = {"piece": "sky", "horizon": .8, "ring": {"at": [.5, .5], "t0": .2, "far": 5, "dur": 2, "col": [0, 0, 0]}}; calm = pic(.1, q).astype(int); early, late = (np.abs(pic(t, q).astype(int) - calm).max(2) > 12 for t in (.35, 1.6)); assert late[:140].mean() > early[:140].mean()


@pytest.fixture
def plan(tmp_path):
    im = np.zeros((90, 160, 3), np.uint8); im[:] = (20, 220, 30); cv2.rectangle(im, (50, 20), (110, 89), (90, 140, 230), -1); cv2.imwrite(str(tmp_path / "man.png"), im); cv2.imwrite(str(tmp_path / "back.png"), np.full((90, 160, 3), 200, np.uint8))
    L = {"pic": "man.png", "green": 1, "near": .6, "fields": [{"kind": "wave", "still": [[.3, .5], [.7, .5], [.7, 1], [.3, 1]], "r": .2, "amp": .03, "f": 1, "len": .2}], "lids": [{"up": [[.4, .6], [.45, .57], [.5, .6]], "low": [[.4, .61], [.45, .65], [.5, .61]], "skin": [.45, .8]}]}; return tmp_path, L


def test_the_green_goes_the_face_stays_and_the_hair_moves(plan):
    d, L = plan; q = PL.Layer(L, str(d)); assert q.a[5, 5] == 0 and q.a[60, 80] == 1
    dx, dy = q.moved(.3); assert abs(dx[60, 80]) == 0 == abs(dy[60, 80]) and np.abs(dx[:20]).max() > 1


def test_the_lids_change_the_eye_and_nothing_else(plan):
    d, L = plan; q = PL.Layer(L, str(d)); m = np.abs(q.seen(0, 1.0) - q.seen(0, 0)).max(2) > 3; y, x = np.where(m); assert m.any() and y.min() > 40 and y.max() < 70 and x.min() > 48 and x.max() < 96


def test_the_rain_comes_to_a_stand():
    R = {"stop": 1.0, "in": .3}; assert PL.fallen(R, 1.4)[0] == PL.fallen(R, 9)[0] and PL.fallen(R, 9)[1] == 0 and PL.fallen(R, .5)[1] == 1


def test_a_whole_plan_is_drawn(plan):
    d, L = plan; (d / "p.json").write_text(json.dumps({"w": 160, "h": 90, "fps": 10, "secs": .3, "rain": {"n": 40, "stop": .1}, "layers": [{"pic": "back.png"}, L], "sweep": [{"x0": .1, "x1": .9, "t0": 0, "t1": .3, "w": .2, "top": [.5, -.2]}]})); PL.main(str(d / "p.json"), str(d / "o")); assert len(list((d / "o").glob("f*.jpg"))) == 3
