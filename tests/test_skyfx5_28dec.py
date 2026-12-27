"""The loud front: rows of teeth that come at us and grow, the water torn open under them (whatifs/skyfx5.py)."""
import numpy as np
from whatifs import skyfx as SF, skyfx5 as S5

W, H = 640, 360; IM = np.zeros((H, W, 3), np.float32); IM[:] = (150, 110, 60); IM[:150] = (220, 190, 150)
WAY = [[.95, .44, .03], [.80, .50, .07], [.58, .64, .17], [.36, .88, .36]]
Q = {"path": WAY, "go": [[0, 0], [1, 1]], "seed": 3}
d = lambda t, **k: np.abs(S5.roar(IM, {**Q, **k}, t) - IM).max(2)


def test_it_grows_toward_us():
    size = []
    for t in (.3, .6, .97): m = d(t, trench=0, spray=0) > 40; y, x = np.where(m); size.append(np.ptp(y) / H)
    assert size[0] < size[1] < size[2] and size[2] > .5 and np.ptp(x) / W > .33


def test_the_water_lies_open_under_it_and_nowhere_above_the_horizon():
    a = S5.roar(IM, {**Q, "trench": 1, "spray": 0}, .97) ; b = S5.roar(IM, {**Q, "trench": 0, "spray": 0}, .97); m = np.abs(a - b).max(2) > 25; assert m[170:].mean() > .04 and not m[:140].any(); y = 200; r = a[y, np.flatnonzero(m[y])]; assert r.min() < 60 and r.max() > 225


def test_what_lies_behind_the_teeth_is_still_there_but_shimmers():
    im = IM.copy(); im[:, ::16] = 20; a, b = (S5.roar(im, {**Q, "trench": 0, "spray": 0}, .97 + e) for e in (0, .02)); m = d(.97, trench=0, spray=0) > 15; dark = (a.max(2) < 120) & m; assert dark.sum() > .01 * m.sum() and np.abs(a - b)[m].mean() > 2


def test_no_line_runs_all_round_it():
    a = S5.roar(IM, {**Q, "trench": 0, "spray": 0}, .97); ink = a.max(2) < 70; m = d(.97, trench=0, spray=0) > 15; import cv2; rim = m & (cv2.erode(m.astype(np.uint8), np.ones((3, 3))) == 0); near = cv2.dilate(ink.astype(np.uint8), np.ones((5, 5))) > 0; assert .10 < near[rim].mean() < .62


def test_its_tail_dissolves():
    a = d(1.6, tail=[[1.0, 0], [2, 1]], trench=0, spray=0); assert (a > 40).any() and not (d(2.1, tail=[[1.0, 0], [2, 1]], trench=0, spray=0) > 5).any()


def test_tiles_come_only_from_the_roofs_and_only_once_it_has_passed_them():
    k = {"trench": 0, "spray": 0, "roofs": [[.70, .30], [.90, .30]], "tiles": 40}; assert np.abs(S5.roar(IM, {**Q, **k}, .05) - S5.roar(IM, {**Q, **k, "tiles": 0}, .05)).max() < 1; m = np.abs(S5.roar(IM, {**Q, **k}, .3) - S5.roar(IM, {**Q, **k, "tiles": 0}, .3)).max(2) > 20; y, x = np.where(m); assert m.any() and .10 < y.min() / H and x.max() / W < .93


def test_it_can_stand_on_end_and_climb():
    up = {"path": [[.4, 1.0, .09], [.42, .6, .09], [.43, -.4, .09]], "trench": 0, "spray": 0}; a, b = (np.where(np.abs(S5.roar(IM, {**Q, **up}, t) - IM).max(2) > 40)[0].min() for t in (.3, .7)); assert b < a - 60


def test_a_plan_can_call_it(): assert SF.PIECES["roar"] is S5.roar


def test_no_edge_runs_under_the_feet():
    """The lowest hard step of each column: along a drawn edge it is as high as in the next column, in torn foam it jumps."""
    im = IM.copy(); im[150:] = 40; m = np.abs(S5.roar(im, {**Q, "trench": 0, "spray": 0}, .97) - im).max(2)[:, 150:320]; low = np.array([max(np.flatnonzero(np.abs(np.diff(c)) > 14), default=0) for c in m.T]); assert (np.abs(np.diff(low)) <= 1).mean() < .9


def test_water_follows_it_up():
    up = {"path": [[.4, .95, .2], [.42, .6, .2], [.43, -.4, .2]], "trench": 0, "seed": 3, "go": [[0, 0], [.2, 1]]}; m = np.abs(S5.roar(IM, up, .5) - S5.roar(IM, {**up, "spray": 0}, .5)).max(2) > 15; assert m[60:300, 200:330].mean() > .25


def test_nothing_of_it_stays_once_it_has_left_the_picture():
    up = {"path": [[.4, .95, .2], [.42, .6, .2], [.43, -.6, .2]], "trench": 0, "spray": 0, "go": [[0, 0], [.2, 1]], "leave": .15}; assert (d(.18, **up) > 40).any() and not (d(.6, **up) > 5).any()
