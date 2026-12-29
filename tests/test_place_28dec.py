"""One figure out of a sheet of four, a thing or a figure on a path of its own, and a camera that carries everything with it (whatifs/paintlive.py)."""
import json
import cv2, numpy as np, pytest
from whatifs import paintshot as LV, paintlive as PL

W, H = 320, 180


@pytest.fixture
def box(tmp_path):
    im = np.zeros((100, 400, 3), np.uint8); im[:] = (0, 250, 0)
    for i, c in enumerate(((200, 40, 40), (40, 40, 200), (200, 40, 200), (40, 200, 220))): im[20:90, 100 * i + 30:100 * i + 70] = c
    cv2.imwrite(str(tmp_path / "four.png"), im); one = np.zeros((100, 100, 3), np.uint8); one[:] = (0, 250, 0); one[10:90, 45:55] = 255; cv2.imwrite(str(tmp_path / "bar.png"), one); cv2.imwrite(str(tmp_path / "grey.png"), np.full((90, 160, 3), 100, np.uint8)); return tmp_path


def show(box, t, *L, **k):
    P = LV.film([LV.place("grey.png"), *L], secs=2, w=W, h=H, fps=20, camera={"push": [1, 1]}, **k); return PL.draw(P, PL.stage(P, str(box)), round(t * 20)).astype(int)
def spot(im): m = np.abs(im - 100).max(2) > 60; y, x = np.where(m); return (x.mean() / W, y.mean() / H, np.ptp(y) / H, np.ptp(x) / W) if len(x) else None


def test_one_field_of_a_sheet_is_one_figure(box):
    for i, big in ((0, 0), (1, 2)): im = show(box, 0, LV.stand("four.png", [[0, .5, .5, .5]], green=1, cell=[i, 4])); x, y, h, w = spot(im); assert abs(x - .5) < .02 and im[90, 160].argmax() == big and w < .25


def test_a_thing_goes_its_way_and_grows(box):
    q = LV.stand("bar.png", [[0, .2, .5, .3], [1, .7, .4, .6]], green=1); a, b, c = (spot(show(box, t, q)) for t in (0, .5, 1.5)); assert abs(a[0] - .2) < .02 and .25 < b[0] < .65 and abs(c[0] - .7) < .02 and abs(c[1] - .4) < .03 and c[2] > 1.7 * a[2]


def test_it_turns_round_its_pin_a_whole_way_and_keeps_its_size(box):
    q = LV.stand("bar.png", [[0, .5, .5, .5, 0], [1, .5, .5, .5, 90]], green=1); a, b = spot(show(box, 0, q)), spot(show(box, 1.2, q)); assert a[2] * H > 3 * a[3] * W and b[3] * W > 3 * b[2] * H and abs(b[3] * W - a[2] * H) < 5


def test_what_a_picture_does_not_hold_is_empty_not_drawn_out(box):
    cv2.imwrite(str(box / "full.png"), np.full((50, 50, 3), 250, np.uint8)); assert spot(show(box, 0, LV.stand("full.png", [[0, .5, .5, .3]])))[3] < .2


def test_the_camera_can_travel_and_carries_the_pieces_with_it(box):
    q = [LV.stand("bar.png", [[0, .5, .5, .3]], green=1), LV.piece("man", at=[.25, .65], h=.1, dark=[255, 255, 255])]; cam = [[0, .5, .5, 1], [1, .3, .55, 2]]; P = lambda t, **k: show(box, t, *q, **k); a, b = spot(P(0)), spot(P(1.5, cuts=[LV.view(0, look=cam)])); assert b[2] > 1.4 * a[2] and np.allclose(a, spot(P(0, cuts=[LV.view(0, look=cam)])), atol=.02)


def test_a_view_does_not_jump_while_it_travels(box):
    cam = [[0, .5, .5, 1], [1, .3, .55, 1.6], [2, .3, .3, 1.6]]; K = [PL.keyed(cam, n / 60) for n in range(130)]; d = np.abs(np.diff(K, axis=0)); assert d.max() < .03 and np.allclose(K[60], [.3, .55, 1.6], atol=.01) and np.allclose(K[-1], [.3, .3, 1.6])


def test_a_mouth_drawn_with_flow_can_come_from_a_sheet(box):
    P = LV.film([LV.place("grey.png"), LV.poses({"pic": "four.png", "green": 1, "cell": [0, 4], "to": [.5, .9], "size": .5}, {"pic": "four.png", "green": 1, "cell": [1, 4], "t": 1, "take": .1, "flow": 1})], secs=2, w=W, h=H, fps=20); L = PL.stage(P, str(box)); a, b = (PL.draw(P, L, n)[110, 160].argmax() for n in (4, 30)); assert (a, b) == (0, 2)


def test_every_number_of_a_piece_can_change_with_time(box):
    q = LV.piece("man", at=[.5, .9], h={"keys": [[0, .1], [1, .3]]}, dark=[255, 255, 255]); a, b, c = (spot(show(box, t, q))[2] for t in (0, .5, 1.5)); assert a < b < c and c > 2.4 * a


def test_a_moving_painting_can_stop_dead(box):
    q = lambda **k: LV.stand("bar.png", [[0, .5, .5, .5]], green=1, fields=[{"kind": "pull", "at": [.5, .5], "r": .6, "d": [.2, 0], "when": {"f": 1.1}}], **k); assert np.abs(show(box, 1.2, q()) - show(box, 1.45, q())).max() > 100 and np.abs(show(box, 1.2, q(freeze=.8)) - show(box, 1.45, q(freeze=.8))).max() == 0 and np.abs(show(box, .3, q()) - show(box, .3, q(freeze=.8))).max() == 0


def test_a_disc_of_a_painting_turns_while_the_rest_stands(box):
    d = [.5, .5, .25]; q = lambda g: [LV.stand("bar.png", [[0, .5, .5, .9]], green=1, hole=d), LV.stand("bar.png", [[0, .5, .5, .9, 0], [1, .5, .5, .9, g]], green=1, disc=d)]; a, b = show(box, 1.5, *q(0)), show(box, 1.5, *q(90)); full = show(box, 1.5, LV.stand("bar.png", [[0, .5, .5, .9]], green=1)); assert np.abs(a - full).mean() < 1.5 and (b[90, 130:145] > 200).all() and (b[30, 160] > 200).all() and (b[70, 160] < 130).all()


def test_a_view_says_how_finely_a_close_look_is_drawn(box):
    cam = [[0, .5, .5, 1], [1, .5, .5, 2.4]]; P = LV.film([LV.place("grey.png")], secs=2, w=W, h=H, fps=20, cuts=[LV.view(0, look=cam, fine=2), LV.view(1, look=cam)]); assert [PL.view(P, i)["w"] for i in (0, 1)] == [2 * W, 1.1 * W]


def test_a_field_leaves_out_what_belongs_to_its_neighbour_and_keeps_what_its_own_figure_reaches_over(box):
    im = np.zeros((100, 200, 3), np.uint8); im[:] = (0, 250, 0); im[20:90, 30:70] = (200, 40, 40); im[40:50, 60:108] = (200, 40, 40); im[20:90, 130:170] = (40, 40, 200); im[70:80, 92:140] = (40, 40, 200); cv2.imwrite(str(box / "over.png"), im)
    a = show(box, 0, LV.stand("over.png", [[0, .5, .5, .5]], green=1, cell=[0, 2])); assert not (a[:, :, 2] - a[:, :, 0] > 60).any()
    n, w = (spot(show(box, 0, LV.stand("over.png", [[0, .5, .5, .5]], green=1, cell=c))) for c in ([0, 2], [0, 2, .2])); assert w[3] > n[3] + .015 and abs(w[2] - n[2]) < .01


def test_the_morning_sun_can_be_calm(box):
    q = lambda **k: show(box, .5, LV.piece("sun", at=[.5, .5], r=[.05, .05], t0=0, t1=9, dark=0, **k)); r = lambda im: im[90 - 26, 160 - 40:160 + 40].astype(int); assert np.abs(q() - q(fire=0)).max() > 40 and np.ptp(np.diff(q(fire=0)[90, 185:300, 1])) < 14


def test_two_figures_that_touch_are_parted_at_the_border_of_their_fields(box):
    im = np.zeros((100, 200, 3), np.uint8); im[:] = (0, 250, 0); im[20:90, 30:70] = (200, 40, 40); im[20:90, 130:170] = (40, 40, 200); im[50:56, 70:130] = (200, 40, 200); cv2.imwrite(str(box / "hand.png"), im)
    for i in (0, 1):
        for pad in (0, .2): x, y, h, w = spot(show(box, 0, LV.stand("hand.png", [[0, .5, .5, .5]], green=1, cell=[i, 2, pad]))); assert h > .3 and .15 < w < .3
