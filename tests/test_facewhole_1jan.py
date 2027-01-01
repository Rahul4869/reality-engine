"""1 January 2027, from film one: in 72 of 268 shots the picture's edge stood through somebody's eyes, and seven bent paintings folded over themselves. A face is whole in the picture or not in it, a bend never folds; both free, nothing is held."""
import copy, os
import cv2
import numpy as np
import pytest

from whatifs import facewhole as FW, paintcut as PC, paintfilm as PF, paintlive as PL, paintshot as PS

W, H = 960, 540


def _paint(folder, heads, name="a.png", w=W, h=H):
    """A sea-blue painting with round pale heads: (x, y, r) in parts of its width and height, r of its width."""
    im = np.zeros((h, w, 3), np.uint8); im[:] = (120, 80, 30); cv2.ellipse(im, (w - 1, int(.8 * h)), (int(.05 * w), int(.07 * w)), 0, 0, 360, (150, 200, 240), -1)      # a pale vase at the rim is no face
    for x, y, r in heads:
        cv2.circle(im, (int(x * w), int(y * h)), int(r * w), (150, 200, 240), -1)
        for e in (-.32, 0, .32): cv2.ellipse(im, (int((x + e * r) * w), int(y * h - .05 * r * w)), (int(.09 * r * w), int(.2 * r * w)), 0, 0, 360, (10, 10, 10), -1)
    cv2.imwrite(str(folder / name), im); return name


def _plan(cam, name="a.png", secs=4.0, w=W, h=H, **kw): return {**PS.film([PS.place(name)], secs=secs, camera=cam, w=w, h=h, fps=30), **kw}


def _cut(plan, folder):
    """The seconds in which a head really stands cut in the drawn pictures: its round touches the rim and more than a sliver and less than all of it is there."""
    L = PL.stage(plan, str(folder)); n = int(plan["secs"] * 30); bad = 0
    for k in np.linspace(0, n - 1, 12).astype(int):
        for x, y, r in FW.rounds(PL.draw(plan, L, int(k)).astype(np.float32)):
            asp = plan["w"] / plan["h"]; bad += bool(FW._state(np.float64(x), np.float64(y), np.float64(r), asp)[0])
    return bad * plan["secs"] / 12


@pytest.mark.parametrize("cam", [{"push": [1.4, 1.6], "at": [.5, .42]}, {"push": [1.0, 1.12], "at": [.5, .42]}, {"keys": [[0, .5, .5, 1.25, 0, "io"], [4, .5, .5, 1.35, 0]], "word": "push"}])
def test_no_camera_stands_with_its_edge_through_a_face(tmp_path, cam):
    at = .04 if cam.get("push", [0])[0] == 1.0 else .13; name = _paint(tmp_path, [(at, .5, .07), (.55, .45, .09)]); P = _plan(cam); before = _cut(P, tmp_path); assert before > 1, before
    FW.settle(P, PL.stage(P, str(tmp_path))); assert _cut(P, tmp_path) <= FW.CUT_S, P["cam"]


def test_the_camera_moves_as_little_as_it_can_and_a_right_view_not_at_all(tmp_path):
    _paint(tmp_path, [(.5, .45, .09)]); P = _plan({"push": [1.0, 1.12], "at": [.5, .42]}); was = copy.deepcopy(P); FW.settle(P, PL.stage(P, str(tmp_path))); assert P == was
    _paint(tmp_path, [(.13, .5, .07), (.55, .45, .09)]); P = _plan({"push": [1.4, 1.6], "at": [.5, .42]}); FW.settle(P, PL.stage(P, str(tmp_path))); a, b = P["cam"]["push"]; assert b > a and max(abs(a - 1.4), abs(b - 1.6)) < .5 and all(isinstance(v, float) for v in P["cam"]["push"] + P["cam"]["at"])


def test_whoever_comes_in_crosses_the_edge_by_right(tmp_path):
    _paint(tmp_path, [(.13, .5, .07), (.55, .45, .09)]); P = _plan({"push": [1.4, 1.6], "at": [.5, .42]}, edge=True); was = copy.deepcopy(P); FW.settle(P, PL.stage(P, str(tmp_path))); assert P == was
    script = {"painted": {"fields": {"f": {"pic": "x/a.png", "eyes": [[.7, .3, .2]]}}, "shots": [{"flow": {"goes": [{"does": "She walks in from the left."}]}}, {"flow": {"goes": [{"does": "He holds her hand."}]}}]}}
    one, two, bare = FW.known([{"layers": [{"pic": "a.png"}]}, {"layers": [{"pic": "a.png"}]}, {}], [0, 1, 0], script); assert one["edge"] and one["faces"] == two["faces"] == [[.7, .3, .2]] and "edge" not in two and bare == {}


def test_a_giants_face_is_known_from_the_look(tmp_path):
    im = np.zeros((H, W, 3), np.uint8); im[:] = (90, 60, 20); cv2.circle(im, (120, 260), 80, (60, 120, 40), -1); cv2.imwrite(str(tmp_path / "a.png"), im); P = _plan({"push": [1.4, 1.6], "at": [.5, .42]}); L = PL.stage(P, str(tmp_path))
    FW.settle(P, L); assert P["cam"]["push"] == [1.4, 1.6]; P["faces"] = [[.125, .48, .148]]; FW.settle(P, L); assert P["cam"] != {"push": [1.4, 1.6], "at": [.5, .42]}


def test_two_faces_that_nearly_touch_are_never_brought_nearer(tmp_path):
    """The camera comes no nearer to such a pair, and mending somebody else's cut face does not bring them nose to nose either."""
    _paint(tmp_path, [(.42, .5, .08), (.565, .55, .055)]); P = _plan({"push": [1.0, 1.5], "at": [.5, .5]}); FW.settle(P, PL.stage(P, str(tmp_path))); a, b = P["cam"]["push"]; assert (1 + .45 * (b - 1)) / (1 + .45 * (a - 1)) <= FW.NEARER + .01
    _paint(tmp_path, [(.42, .5, .08), (.565, .55, .055), (.02, .5, .06)]); P = _plan({"push": [1.0, 1.0], "at": [.5, .5]}); FW.settle(P, PL.stage(P, str(tmp_path))); assert 1 + .45 * (max(P["cam"]["push"]) - 1) <= FW.NEARER + .01
    _paint(tmp_path, [(.30, .5, .06), (.70, .5, .06)]); P = _plan({"push": [1.0, 1.3], "at": [.5, .5]}); FW.settle(P, PL.stage(P, str(tmp_path))); assert P["cam"]["push"] == [1.0, 1.3]      # two who stand apart: the camera may come


def test_the_upright_short_is_framed_too_and_a_film_begun_before_goes_through(tmp_path, setting, monkeypatch):
    setting("PAINT_FINISH_ON", "FALSE"); _paint(tmp_path, [(.13, .5, .12), (.6, .4, .16)], w=540, h=960); P = {**_plan({"push": [1.4, 1.6], "at": [.5, .42]}, w=540, h=960, secs=.6), "at": 0}; seen = []
    was = FW.settle; monkeypatch.setattr(FW, "settle", lambda Q, L, ep="": seen.append(was(Q, L)["cam"]) or Q); PC.draw([P], str(tmp_path), str(tmp_path / "wd"), str(tmp_path / "s.mp4")); assert seen and seen[0] != P["cam"] and os.path.getsize(tmp_path / "s.mp4") > 1000
    from tests.test_powerword_1jan import _flow_film
    s, v = _flow_film(); segs = PF.segments(s, v); assert segs and PF.files(s, v)      # a paper of before knows no eyes and no edge
    s2 = copy.deepcopy(s); f = next(iter(s2["painted"]["fields"].values())); f["eyes"] = [[.3, .3, .2]]; assert PF.files(s2, v) != PF.files(s, v) or not any(g["plan"].get("faces") for g in PF.segments(s2, v))


def test_a_view_that_cannot_be_measured_stays_as_planned(tmp_path, monkeypatch, capsys):
    _paint(tmp_path, [(.13, .5, .07)]); P = _plan({"push": [1.4, 1.6], "at": [.5, .42]}); was = copy.deepcopy(P); monkeypatch.setattr(FW, "rounds", lambda im: 1 / 0); FW.settle(P, PL.stage(P, str(tmp_path))); assert P == was and "keeps its planned camera" in capsys.readouterr().out


# ------------------------------------------------------------------ a bend that folds
def _least(L, t):
    dx, dy = L.moved(t); (xy, xx), (yy, yx) = np.gradient(dx), np.gradient(dy); return float(((1 + xx) * (1 + yy) - xy * yx).min())


def test_a_bend_never_folds_the_painting_and_a_gentle_one_is_left_alone(tmp_path):
    _paint(tmp_path, [(.5, .5, .1)]); hard = {"kind": "pull", "at": [.5, .5], "r": .12, "d": [.12, .0]}; soft = {**hard, "d": [.01, .0]}
    raw = PL.Layer({"pic": "a.png", "fields": [hard]}, str(tmp_path)); dx, _dy = raw._bent(0.0); assert 1 + np.gradient(dx)[1].min() < 0      # as it was ordered it folds
    assert _least(raw, 0.0) > .05 and np.abs(raw.moved(0.0)[0]).max() > 5
    calm = PL.Layer({"pic": "a.png", "fields": [soft]}, str(tmp_path)); assert calm.unfolded(0.0) == 1 and np.array_equal(calm.moved(0.0)[0], calm._bent(0.0)[0])
    part = (slice(100, 300), slice(200, 700)); assert np.allclose(raw.moved(0.0, part)[0], raw.moved(0.0)[0][part])      # every part of the picture is held by the same share
