"""A deed in painted poses (whatifs/poses.py): a wind-up, a quick stretch with an ink smear of one or two pictures, too far, settle; loose parts come later; never a cross fade. And one plan for all pieces (whatifs/paintshot.py)."""
import json
import cv2, numpy as np, pytest
from whatifs import paintshot as LV, paintlive as PL, poses as PO

W, H, FPS = 320, 180, 60


@pytest.fixture
def two(tmp_path):
    for name, box, c in (("a", (60, 40, 100, 150), (40, 60, 230)), ("b", (50, 90, 120, 150), (230, 80, 40))):
        im = np.zeros((160, 160, 3), np.uint8); im[:] = (20, 220, 30); cv2.rectangle(im, box[:2], box[2:], c, -1); cv2.imwrite(str(tmp_path / (name + ".png")), im)
    cv2.imwrite(str(tmp_path / "back.png"), np.full((180, 320, 3), 200, np.uint8)); return tmp_path


def acts(**k): return {"poses": [{"pic": "a.png", "green": 1, "foot": [.5, .94], "to": [.25, .9], "size": .6}, {"pic": "b.png", "green": 1, "foot": [.5, .94], "to": [.7, .9], "size": .6, "t": 1.0, "take": .15, **k}]}
def shown(two, L, secs=2.0):
    P = {"w": W, "h": H, "fps": FPS, "secs": secs, "cam": {"push": [1, 1]}, "layers": [{"pic": "back.png"}, L]}; S = [LV.layer(x, str(two), W, H) for x in P["layers"]]; return lambda t: PL.draw(P, S, round(t * FPS)).astype(int)
def red(im): return (im[..., 2] > 170) & (im[..., 0] < 90)
def blue(im): return (im[..., 0] > 170) & (im[..., 2] < 90)
def mid(m): return np.where(m)[1].mean()


def test_each_pose_stands_in_its_place_before_and_after(two):
    f = shown(two, acts()); assert red(f(.3)).any() and not blue(f(.3)).any() and blue(f(1.9)).any() and not red(f(1.9)).any()
    assert abs(mid(red(f(.3))) - .25 * W) < 3 and abs(mid(blue(f(1.9))) - .7 * W) < 5


def test_it_winds_up_the_other_way_goes_too_far_and_settles(two):
    f = shown(two, acts()); assert mid(red(f(.82))) < mid(red(f(.3))) - 1
    after = [mid(blue(f(1 + k / 60))) for k in range(1, 24)]; assert max(after) > mid(blue(f(1.95))) + 1 and abs(after[-1] - mid(blue(f(1.95)))) < 2


def test_never_a_cross_fade_the_change_is_one_picture_with_at_most_two_smeared(two):
    L = LV.layer(acts(), str(two), W, H); at = [L.now(n / FPS) for n in range(120)]; assert [a.pose for a in at] == sorted(a.pose for a in at) and {a.pose for a in at} == {0, 1} and 1 <= sum(a.smear > 0 for a in at) <= 2
    f = shown(two, acts())
    for n in range(48, 66):
        im = f(n / FPS); part = red(im) | blue(im) | (np.abs(im - 200).max(2) < 12); edge = cv2.dilate(cv2.Canny(im.astype(np.uint8), 60, 160), np.ones((3, 3))) > 0; assert (part | edge).mean() > .985, n


def test_a_jump_leaves_the_ground_and_a_change_on_the_spot_still_moves(two):
    low = lambda im: np.where(red(im) | blue(im))[0].max(); f = shown(two, acts(hop=.2)); assert low(f(.93)) < low(f(.3)) - 8
    L = acts(); L["poses"][1].update(to=[.25, .9], dir=[0, 1]); f = shown(two, L); assert np.ptp([np.where(blue(f(1 + k / 60)))[0].min() for k in range(1, 20)]) >= 2


def test_loose_parts_come_later_than_the_body(two):
    L = acts(late=[{"at": [.7, .6], "r": .25, "lag": .12}]); q = LV.layer(L, str(two), W, H); n = q.now(1.02).layer; dx, dy = n.moved(1.02); assert dx[int(.6 * n.h), int(.7 * n.w)] < -3 and abs(dx[int(.94 * n.h), int(.25 * n.w)]) < .5
    dx, dy = q.now(1.9).layer.moved(1.9); assert np.abs(dx).max() < 1


def test_pictures_are_the_same_whatever_was_drawn_before(two):
    f, g = shown(two, acts(late=[{"at": [.7, .6], "r": .25}])), shown(two, acts(late=[{"at": [.7, .6], "r": .25}])); f(1.5); f(.2); assert (f(1.05) == g(1.05)).all()


def test_one_plan_holds_figures_poses_and_the_pieces_of_the_sky(two):
    man = LV.living("a.png", green=1, hair={"still": [[.3, .5], [.7, .5], [.7, 1], [.3, 1]]}, breath=[.5, .6], near=.5); assert {f["kind"] for f in man["fields"]} == {"wave", "swell", "pull"}
    P = LV.film([LV.place("back.png"), LV.piece("sky"), man, LV.poses(*acts()["poses"]), LV.piece("lines", at=[.5, .5], t0=0)], secs=.1, w=W, h=H, camera={"push": [1, 1.05]}); (two / "p.json").write_text(json.dumps(P)); LV.main(str(two / "p.json"), str(two / "o")); assert len(list((two / "o").glob("f*.jpg"))) == 6


def test_an_unknown_piece_or_handle_is_refused():
    with pytest.raises(AssertionError): LV.piece("skyy")
    with pytest.raises(TypeError): LV.living("a.png", hiar={})


def test_a_man_in_a_green_jacket_is_cut_from_magenta(tmp_path):
    im = np.zeros((90, 90, 3), np.uint8); im[:] = (240, 20, 240); cv2.rectangle(im, (30, 20), (60, 80), (30, 110, 50), -1); cv2.imwrite(str(tmp_path / "m.png"), im); q = PL.Layer({"pic": "m.png", "magenta": 1}, str(tmp_path)); assert q.a[5, 5] == 0 and q.a[50, 45] == 1 and abs(q.rgb[50, 45] - [30, 110, 50]).max() < 1
    assert LV.living("m.png", magenta=1)["magenta"] == 1


def test_a_change_on_the_spot_smears_less_than_a_leap(tmp_path):
    im = np.zeros((200, 200, 4), np.uint8); im[40:195, 70:130] = 255; cv2.imwrite(str(tmp_path / "x.png"), im); p = {"pic": "x.png", "to": [.3, .9], "t": 0}
    smear = lambda **k: PO.Acts({"poses": [p, {**p, "t": 1, "take": .1, **k}]}, str(tmp_path), 540, 960).now(.95).smear; assert 0 < smear() <= .02 * 960 < smear(to=[.7, .9])


def test_seams_that_glow_go_dim_and_nothing_else_does(tmp_path):
    im = np.full((100, 100, 3), (60, 70, 90), np.uint8); im[40:60] = (60, 190, 255); cv2.imwrite(str(tmp_path / "x.png"), im); L = PL.Layer({"pic": "x.png", "ember": [[1, 1], [2, .2]]}, str(tmp_path))
    a, b = L.seen(.5, 0), L.seen(3, 0); assert np.allclose(a, im, atol=1) and b[50, 50].mean() < .6 * a[50, 50].mean() and np.allclose(a[10, 10], b[10, 10])


def test_sparks_have_their_own_stretch_of_time():
    P = {"w": 320, "h": 180, "fps": 60, "secs": 3, "sparks": [{"at": [.5, .5], "n": 30, "speed": .2, "t0": 1, "t1": 2}]}; s = [int(PL.draw(P, [], round(t * 60)).max()) for t in (.5, 1.5, 2.5)]; assert s[0] == 0 < s[1] and s[2] == 0


def test_skin_keeps_its_light_when_the_seams_go_dim(tmp_path):
    im = np.full((60, 60, 3), (138, 178, 244), np.uint8); cv2.imwrite(str(tmp_path / "s.png"), im); L = PL.Layer({"pic": "s.png", "ember": [[0, 1], [1, 0]]}, str(tmp_path)); assert np.allclose(L.seen(2, 0), im, atol=3)


def test_a_body_that_gives_way_sinks_before_it_is_in_the_next_pose(tmp_path):
    im = np.zeros((200, 200, 4), np.uint8); im[40:195, 70:130] = 255; cv2.imwrite(str(tmp_path / "x.png"), im); p = {"pic": "x.png", "to": [.5, .9], "t": 0}; A = PO.Acts({"poses": [p, {**p, "t": 1, "take": .12, "wind": .2, "sink": .13}]}, str(tmp_path), 540, 960)
    q = [A.where(t).squash for t in (.6, .8, .86, .93, .945, 1.0)]; assert q[0] > .99 > q[1] > q[2] >= q[3] and abs(q[3] - .87) < .02 and abs(q[4] - 1) < .03 and A.where(.93).pose == 0 and A.where(.945).pose == 1
