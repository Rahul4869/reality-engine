"""A body that travels through five or six paintings of one movement (whatifs/poses.py "flow"), several views inside one plan (whatifs/paintshot.py view), and dust that is torn, stands in two depths and falls back (whatifs/skyfx2.py)."""
import json
import cv2, numpy as np, pytest
from whatifs import paintshot as LV, paintlive as PL, poses as PO, skyfx as SF

W, H = 320, 180


@pytest.fixture
def fall(tmp_path):
    for i, top in enumerate((20, 60, 95, 120, 130)):
        im = np.zeros((200, 200, 3), np.uint8); im[:] = (20, 220, 30); cv2.rectangle(im, (70 + 8 * i, top), (130 + 8 * i, 194), (60, 40, 60 + 40 * i), -1); cv2.imwrite(str(tmp_path / f"{i}.png"), im)
    return tmp_path


AT = [0, .5, .56, .62, .68]
def chain(**k): return {"poses": [{"pic": f"{i}.png", "green": 1, "foot": [.5, .97], "to": [.5, .9], "size": .7, "t": t, **({"flow": 1, "take": .06} if i else {}), **(k if i == 4 else {})} for i, t in enumerate(AT)]}
def body(A, t): s = A.now(t); c = np.array(s.layer.mass) * [s.layer.w, s.layer.h] - s.foot; return s.pos + s.M @ c


def test_the_weight_of_the_body_goes_down_without_a_jump_through_five_paintings(fall):
    A = PO.Acts(chain(), str(fall), 1080, 1920); y = np.array([body(A, .40 + n / 240)[1] for n in range(80)]); d = np.diff(y); assert len({A.where(.40 + n / 240).pose for n in range(80)}) == 5
    assert d.min() > -1.5 and d.max() < .12 * (y[-1] - y[0]) and y[-1] - y[0] > 150


def test_each_painting_is_itself_at_its_own_second_and_never_much_bent(fall):
    A = PO.Acts(chain(), str(fall), 1080, 1920)
    for i, t in enumerate(AT): s = A.where(t + 1e-6); assert s.pose == i and abs(s.squash - 1) < .02 and abs(s.lean) < 8
    assert all(.7 < A.where(.4 + n / 240).squash < 1.35 for n in range(80))


def test_no_wind_up_and_no_bounce_between_neighbours_only_where_it_lands(fall):
    A = PO.Acts(chain(), str(fall), 1080, 1920); assert A.where(.41).squash == 1 and all(abs(A.where(.68 + k / 60).squash - 1) < .01 for k in range(1, 20))
    B = PO.Acts(chain(land=1), str(fall), 1080, 1920); assert max(abs(B.where(.68 + k / 60).squash - 1) for k in range(1, 20)) > .03


def test_a_held_painting_holds(fall):
    L = chain(); L["poses"][3]["t"] = 1.4; L["poses"][4]["t"] = 1.46; A = PO.Acts(L, str(fall), 1080, 1920); assert {A.where(t).pose for t in (.6, .7, 1.0, 1.33)} == {2} and np.ptp([body(A, t)[1] for t in (.63, .8, 1.0, 1.3)]) < 2


def test_at_most_one_smeared_picture_between_neighbours(fall):
    A = PO.Acts(chain(), str(fall), 1080, 1920); s = [A.now(n / 60).smear > 0 for n in range(24, 48)]; assert 2 <= sum(s) <= 4


def flat(p, c): cv2.imwrite(str(p), np.full((90, 160, 3), c, np.uint8))
@pytest.fixture
def rooms(tmp_path):
    flat(tmp_path / "r.png", (0, 0, 200)); flat(tmp_path / "g.png", (0, 200, 0)); im = np.full((900, 1600, 3), (200, 0, 0), np.uint8); im[600:, 1200:] = 255; cv2.imwrite(str(tmp_path / "b.png"), im); return tmp_path


def shots(rooms, P): (rooms / "p.json").write_text(json.dumps(P)); LV.main(str(rooms / "p.json"), str(rooms / "o")); return [cv2.imread(str(f)).astype(int) for f in sorted((rooms / "o").glob("f*.jpg"))]


def test_three_views_stand_in_one_plan_and_change_from_one_picture_to_the_next(rooms):
    P = LV.film([LV.place("b.png")], secs=.5, w=W, h=H, fps=20, cuts=[LV.view(0), LV.view(.2, [LV.place("g.png")]), LV.view(.35, [LV.place("r.png")])]); f = shots(rooms, P); assert len(f) == 10 and [int(x[60, 60].argmax()) for x in f] == [0] * 4 + [1] * 3 + [2] * 3


def test_a_view_can_look_closer_into_the_same_picture(rooms):
    P = LV.film([LV.place("b.png")], secs=.2, w=W, h=H, fps=20, camera={"push": [1, 1]}, cuts=[LV.view(0), LV.view(.1, look=[.75, .67, 3])]); f = shots(rooms, P); white = lambda x: (x.min(2) > 200); assert f[3].shape == (H, W, 3) and .05 < white(f[0]).mean() < .12 and .15 < white(f[3]).mean() < .4


def test_the_clock_runs_on_through_the_cuts_and_each_view_has_its_own_camera(rooms):
    q = LV.piece("hit", at=[.5, .5], t0=.2, k=1); base = [LV.place("b.png"), q]; a = shots(rooms, LV.film(base, secs=.4, w=W, h=H, fps=20, camera={"push": [1, 1]})); b = shots(rooms, LV.film(base, secs=.4, w=W, h=H, fps=20, camera={"push": [1, 1]}, cuts=[LV.view(0), LV.view(.15)])); assert all((x == y).all() for x, y in zip(a, b))


def test_the_background_of_a_close_view_can_be_soft(rooms):
    sharp = lambda **k: np.abs(np.diff(shots(rooms, LV.film([LV.place("b.png"), LV.piece("man", at=[.3, .9], h=.2)], secs=.05, w=W, h=H, fps=20, cuts=[LV.view(0, **k)]))[0][160, 200:], axis=0)).max(); assert sharp(soft=[1, .02]) < .5 * sharp()


def test_the_first_view_starts_with_the_plan():
    with pytest.raises(AssertionError): LV.film([], secs=1, cuts=[LV.view(.3)])


D = {"piece": "dust", "at": [.5, .85], "t0": .1, "h": 1, "free": .12}
def pic(t, *do): return SF.draw({"w": 480, "h": 270, "fps": 60, "secs": 3, "base": [60, 40, 30], "do": list(do)}, round(t * 60)).astype(int)
def new(t, **k): return np.abs(pic(t, {**D, **k}) - pic(t)).max(2) > 30


def test_dust_rises_fast_and_falls_back():
    top = lambda t: np.where(new(t).sum(1) > 6)[0].min(); assert new(.05).sum() == 0 and top(.5) < 190 and top(1.9) > top(.5) + 25 and new(2.6).sum() < .5 * new(.6).sum()


def test_dust_is_torn_not_a_band():
    m = new(.7).astype(np.uint8); n = cv2.connectedComponents(m)[0] - 1 + cv2.connectedComponents((1 - m).astype(np.uint8))[0] - 2; up = np.array([np.where(c)[0].min() if c.any() else 270 for c in m.T]); assert n >= 6 and np.abs(np.diff(up)).max() > 12


def test_dust_stands_in_two_depths():
    a, b = new(.7, half="far"), new(.7, half="near"); assert a.sum() > 300 and b.sum() > 300 and np.where(a.sum(1) > 6)[0].min() < np.where(b.sum(1) > 6)[0].min(); f = lambda h: pic(.7, {**D, "half": h})[a if h == "far" else b].mean(); assert f("far") != f("near")


def test_the_tears_are_large_not_crumbs():
    m = new(.8).astype(np.uint8); n, _, st, _ = cv2.connectedComponentsWithStats(m); small = sum(s[4] < 12 for s in st[1:]); assert small <= 12, small


def test_a_seam_that_goes_dim_turns_brown_never_green(tmp_path):
    im = np.zeros((40, 40, 3), np.uint8); im[:20] = (60, 230, 255); im[20:] = (40, 150, 255); cv2.imwrite(str(tmp_path / "s.png"), im); L = PL.Layer({"pic": "s.png", "ember": [[0, 1], [1, .3]]}, str(tmp_path)); c = L.seen(2, 0).astype(float)
    for y in (8, 32): b, g, r = c[y, 20]; assert r > 1.5 * g and g > b and r < 170
