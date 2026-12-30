"""JOB M5, second step: what was first seen and left on the picture side (29 Dec 2026). Offline: made-up fields only."""
import os, re, shutil
import cv2, numpy as np
import pytest

from whatifs import core, paintband as PB, paintfilm as PF, paintlive as PL, paintplan as PP, paintseat as SE, paintshot as PS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 480, 270


def _save(path, im):
    cv2.imwrite(str(path), im)
    return str(path)


def _flat(tmp_path, name, bgr, w=W, h=H):
    return _save(tmp_path / name, np.full((h, w, 3), bgr, np.uint8))


def _man(tmp_path, name="man.png"):
    """A figure with two legs on clear ground."""
    im = np.zeros((600, 300, 4), np.uint8)
    for a, b in (((130, 380), (110, 570)), ((170, 380), (190, 570))):
        cv2.line(im, a, b, (70, 90, 200, 255), 40)
    cv2.rectangle(im, (80, 200), (220, 390), (70, 90, 200, 255), -1)
    cv2.circle(im, (150, 125), 75, (150, 185, 235, 255), -1)
    return _save(tmp_path / name, im)


def _lum(frame, box):
    y0, y1, x0, x1 = box
    return float(frame[y0:y1, x0:x1].astype(float).mean())


def _body_box(L, P, j=-1):
    """A small patch in the middle of the figure's body, on a still camera."""
    x0, y0, x1, y1 = SE._box_in_frame(L[j], P, 0.0, P["w"], P["h"])
    cx, cy, bw, bh = (x0 + x1) / 2, y0 + .48 * (y1 - y0), x1 - x0, y1 - y0
    return int(cy - .06 * bh), int(cy + .06 * bh), int(cx - .15 * bw), int(cx + .15 * bw)


def _rise_then_fall(xs, slack=.5):
    top = int(np.argmax(xs))
    return all(b >= a - slack for a, b in zip(xs[:top], xs[1:top + 1])) and all(b <= a + slack for a, b in zip(xs[top:], xs[top + 1:]))


# 1
def test_the_figures_light_follows_a_place_that_turns_to_night(tmp_path):
    man, day, night = _man(tmp_path), _flat(tmp_path, "day.png", (220, 225, 230)), _flat(tmp_path, "night.png", (30, 22, 18))
    fig = {"pic": man, "near": .5, "size": .2, "seat": "ground"}

    def film(back):
        P = PS.film([back, dict(fig)], secs=2.0, camera={"push": [1, 1]}, w=W, h=H, fps=30)
        L = PL.stage(P, "")
        return P, L
    turns = {"near": 0, "change": {"from": {"pic": day, "near": 0}, "to": {"pic": night, "near": 0}, "way": "left", "at": .5, "secs": .6}}
    P, L = film(turns)
    box = _body_box(L, P)
    lum = [_lum(PL.draw(P, L, n), box) for n in range(60)]
    at_day, at_night = (_lum(PL.draw(Q, M, 0), box) for Q, M in (film({"pic": day, "near": 0}), film({"pic": night, "near": 0})))
    assert at_day - at_night > 15 and abs(lum[0] - at_day) < 2 and abs(lum[-1] - at_night) < 2, (at_day, at_night, lum[0], lum[-1])
    drops = [a - b for a, b in zip(lum, lum[1:])]
    assert min(drops) > -.5 and max(drops) < .25 * (at_day - at_night), (min(drops), max(drops))      # smooth, never back
    assert _lum(PL.draw(P, L, 0), box) == lum[0]      # a frame drawn again, out of order, is the same


def test_the_figure_in_front_of_a_force_is_lit_by_its_flash(tmp_path):
    man, night = _man(tmp_path), _flat(tmp_path, "night.png", (30, 22, 18))
    def rgba(c):
        im = np.zeros((60, 60, 4), np.uint8); im[:] = (*c, 255); return im
    pics = {"front": rgba((200, 120, 60)), "body": rgba((200, 120, 60))}
    force = PS.force(pics["front"], [[.1, .5, .15], [.45, .55, .15]], go=[.3, .9], end="hit", say=False, force="x", pics=pics, near=.5)
    fig = {"pic": man, "near": .6, "size": .2, "seat": "ground"}
    P = PS.film([{"pic": night, "near": 0}, force, fig], secs=2.0, camera={"push": [1, 1]}, w=W, h=H, fps=30)
    L = PL.stage(P, "")
    box = _body_box(L, P)
    lum = [_lum(PL.draw(P, L, n), box) for n in range(60)]
    assert max(lum) > lum[0] + 8 and abs(lum[-1] - lum[0]) < 1, (lum[0], max(lum), lum[-1])
    assert 25 <= int(np.argmax(lum)) <= 33 and _rise_then_fall(lum), lum      # at the hit (0.9 s), one rise and one fall
    assert max(abs(b - a) for a, b in zip(lum, lum[1:])) < .5 * (max(lum) - lum[0]), lum


# 2
def _shade(P, L, n, fps):
    """How strong the ground shadow of the last layer is on one frame (0 = none), and where its middle lies."""
    out = SE.before(np.full((P["h"], P["w"], 3), 200, np.float32), L[-1], P, n / fps, P["w"], P["h"], 1.0, [.5, .5], np.zeros(2))
    dark = 200 - out[..., 0]
    if dark.max() <= 0:
        return 0.0, None
    return float(dark.max() / 200), float((dark * np.arange(P["h"])[:, None]).sum() / dark.sum())


def test_a_hop_loses_the_shadow_only_while_the_feet_are_in_the_air(tmp_path):
    man, place = _man(tmp_path), _flat(tmp_path, "yard.png", (120, 130, 140))
    pose = {"pic": man, "size": .5, "foot": [.5, .95]}
    lay = {"near": .5, "seat": "ground", "poses": [dict(pose, t=0, to=[.35, .85]), dict(pose, t=1.0, to=[.65, .85], hop=.15, take=.5)]}
    P = PS.film([{"pic": place, "near": 0}, lay], secs=1.6, camera={"push": [1, 1]}, w=W, h=H, fps=60)
    L = PL.stage(P, "")
    assert L[1]._seat and L[1]._seat["kind"] == "ground"
    got = [_shade(P, L, n, 60) for n in range(96)]
    k = [g[0] for g in got]
    assert k[10] > .7 and k[90] > .7 and k[45] == 0, (k[10], k[45], k[90])
    steps = [b - a for a, b in zip(k, k[1:])]
    assert max(abs(s) for s in steps) < .3, max(steps)      # faded over a few frames
    assert sum(1 for a, b in zip(k, k[1:]) if (a == 0) != (b == 0)) == 2      # gone once, back once
    assert max(abs(g[1] - got[10][1]) for g in got[:40] if g[1] is not None) < 2      # and it stays on the ground while it fades


def test_a_late_push_does_not_take_the_water_line_from_the_whole_shot(tmp_path):
    man, sea = _man(tmp_path), _flat(tmp_path, "sea.png", (130, 90, 40))
    P = PS.film([{"pic": sea, "near": 0}, {"pic": man, "near": .5, "size": .22, "shift": [0, .02], "seat": "water"}],
                secs=2.0, camera={"push": [1.0, 1.3], "ease": "io"}, w=W, h=H, fps=30)
    L = PL.stage(P, "")
    assert SE._box_in_frame(L[1], P, 0.0, W, H)[3] < .985 * H < SE._box_in_frame(L[1], P, 2.0, W, H)[3]      # the push takes the feet out late
    assert L[1]._seat and L[1]._seat["kind"] == "water"
    first = PL.draw(P, L, 0).astype(int)
    assert int(((first.min(axis=2) > 170) & (np.arange(H)[:, None] > H // 2)).sum()) > 30      # its foam


def test_feet_that_stay_out_of_the_picture_have_no_shadow_and_a_leap_is_dry_in_the_air(tmp_path):
    man, sea = _man(tmp_path), _flat(tmp_path, "sea.png", (130, 90, 40))
    pose = {"pic": man, "size": .5, "foot": [.5, .95]}
    lay = {"near": .5, "seat": "water", "poses": [dict(pose, t=0, to=[.35, .85]), dict(pose, t=1.0, to=[.65, .85], hop=.15, take=.5)]}
    P = PS.film([{"pic": sea, "near": 0}, lay], secs=1.6, camera={"push": [1, 1]}, w=W, h=H, fps=60)
    L = PL.stage(P, "")
    assert L[1]._seat and L[1]._seat["kind"] == "water"
    sub = L[1].P[0]["layer"]
    foot = lambda: float(sub.a[int(sub.abox[0].stop) - 8:].max())
    PL.draw(P, L, 6); wet = foot()
    PL.draw(P, L, 45); dry = foot()      # mid-air (the second pose is shown from 0.75 s)
    air = L[1].P[L[1].now(45 / 60, 60).pose]["layer"]
    assert wet < .5 and float(air.a[int(air.abox[0].stop) - 8:].max()) > .9, (wet, dry)
    PL.draw(P, L, 6)
    assert foot() == wet


def test_a_figure_in_the_water_in_front_of_a_hit_is_drawn(tmp_path):
    """The hit's glow handed the frame on in another number type, and the water line drawn next raised: the whole shot fell to the safe one."""
    man, sea = _man(tmp_path), _flat(tmp_path, "sea.png", (130, 90, 40))
    im = np.zeros((60, 60, 4), np.uint8); im[:] = (200, 120, 60, 255)
    force = PS.force(im, [[.1, .5, .15], [.45, .55, .15]], go=[.3, .9], end="hit", say=False, force="x", pics={"front": im}, near=.5)
    P = PS.film([{"pic": sea, "near": 0}, force, {"pic": man, "near": .6, "size": .2, "seat": "water"}], secs=2.0, camera={"push": [1, 1]}, w=W, h=H, fps=30)
    L = PL.stage(P, "")
    assert L[2]._seat and L[2]._seat["kind"] == "water"
    for n in (0, 28, 33, 59):
        assert PL.draw(P, L, n).shape == (H, W, 3)


# 3
def test_a_changed_drawer_never_reuses_a_kept_segment(tmp_path, monkeypatch):
    src = os.path.join(ROOT, "whatifs")
    for n in os.listdir(src):
        if n.endswith(".py"):
            shutil.copy(os.path.join(src, n), tmp_path / n)
    monkeypatch.setattr(PF, "__file__", str(tmp_path / "paintfilm.py"))
    was = PF._drawer_fp()
    for name in ("paintlive", "paintseat", "paintband", "paintmove", "paintshot", "paintfilm", "poses", "skyfx", "skyfx2", "skyfx3", "skyfx4", "skyfx5"):
        with open(tmp_path / f"{name}.py", "ab") as f:
            f.write(b"# changed\n")
        now = PF._drawer_fp()
        assert now != was, name
        was = now


# 4
def test_the_bare_sky_fills_the_whole_picture(tmp_path):
    for w, h in ((W, H), (H, W)):
        alone = PS.film([PS.piece("sky")], secs=1.0, w=w, h=h, fps=10)
        behind = PS.film([PS.piece("sky"), {"pic": _man(tmp_path), "near": .5, "size": .15, "shift": [0, 0]}], secs=1.0, w=w, h=h, fps=10)
        for P in (alone, behind):
            f = PL.draw(P, PL.stage(P, ""), 5)
            assert float((f.max(axis=2) < 8).mean()) < .001 and f[-4:].mean() > 40, (w, h, float((f.max(axis=2) < 8).mean()))
            assert "horizon" not in P["layers"][0]      # the plan is not written into


# 5
def _radii(monkeypatch, size, t):
    seen = {}
    monkeypatch.setattr(PB, "band", lambda out, q, t: seen.update(path=q["path"]) or out)
    im = np.full((40, 40, 4), 255, np.uint8)
    force = PL.Force(PS.force(im, [[.2, .5, size], [.8, .5, size]], go=[0, 1], end="stay", say=False, force="x", pics={"front": im}), "", W, H)
    force.paint(np.zeros((H, W, 3), np.float32), t, W, H, 1.0, [.5, .5], np.zeros(2))
    return [p[2] for p in seen["path"]]


def test_the_force_cells_for_breath_and_width_change_the_drawing(monkeypatch, setting):
    setting("PAINT_FORCE_BREATH", "0")
    plain = _radii(monkeypatch, .3, .4)[0]
    assert plain == pytest.approx(.3 * H / 2 / W)
    assert _radii(monkeypatch, .01, .4)[0] == pytest.approx(.12 / 2) and _radii(monkeypatch, 3.0, .4)[0] == pytest.approx(.6 / 2)
    setting("PAINT_FORCE_WIDTH_MIN", "0.3"); setting("PAINT_FORCE_WIDTH_MAX", "0.4")
    assert _radii(monkeypatch, .01, .4)[0] == pytest.approx(.15) and _radii(monkeypatch, 3.0, .4)[0] == pytest.approx(.2)
    setting("PAINT_FORCE_WIDTH_MIN", "0.12"); setting("PAINT_FORCE_WIDTH_MAX", "0.6"); setting("PAINT_FORCE_BREATH", "0.08"); setting("PAINT_FORCE_BREATH_HZ", "0.5")
    swell = [_radii(monkeypatch, .3, n / 20)[0] / plain for n in range(41)]      # two seconds: one breath
    assert max(swell) == pytest.approx(1.08, abs=.002) and min(swell) == pytest.approx(.92, abs=.002) and swell[10] == pytest.approx(1.08, abs=.002)


# 6
def test_the_hired_image_and_the_workflows_run_one_opencv():
    read = lambda *p: open(os.path.join(ROOT, *p), encoding="utf-8").read()
    pin = re.search(r"^opencv-python-headless>=([\d.]+),<=\1$", read("requirements.txt"), re.M)      # an exact pin in the form the other tests read as bounded
    assert pin, "requirements.txt names no one version"
    for name in ("cloud_paint.py", "cloud_motion.py"):
        assert set(re.findall(r'opencv-python-headless==([\d.]+)', read("whatifs", name))) == {pin.group(1)}, name
    for wf in os.listdir(os.path.join(ROOT, ".github", "workflows")):
        for spec in re.findall(r'opencv-python-headless([<>=!~][^"\s]*)', read(".github", "workflows", wf)):
            assert spec == f">={pin.group(1)},<={pin.group(1)}", (wf, spec)


# 7
def _crowd(tmp_path):
    im = np.zeros((H, W, 3), np.uint8); im[:] = (150, 150, 160)
    g = np.random.RandomState(3)      # never evenly spaced: an even row looks the same moved by one step
    for y in (60, 120, 200, 235):
        x = 8
        while x < W - 30:
            a = int(g.randint(6, 16))
            cv2.rectangle(im, (x, y), (x + a, y + 28), (40, 30, int(g.randint(60, 140))), -1)
            x += a + int(g.randint(6, 30))
    return _save(tmp_path / "crowd.png", im)


def _plan(tmp_path, look, secs=3.0, extra=(), kind="place"):
    files = {"f1": {"pic": _crowd(tmp_path), "ground": "green"}, "walker": {"pic": _man(tmp_path), "ground": "green"}}
    sheets = [{"id": "s1", "kind": kind, "of": "square", "look": look, "ground": "green", "fields": [{"name": "f1", "text": "x"}]},
              {"id": "s2", "kind": "figure", "of": "ana", "look": "a tall woman", "ground": "green", "fields": [{"name": "walker", "text": "x"}]}]
    first = {"place": "f1"} if kind == "place" else {"thing": "f1", "size": "large", "at": "centre"}
    P = PP.plan({"n": 1, "secs": secs, "layers": [first, *extra], "camera": "still", "hits": [], "words": ""}, files, sheets)
    P["w"], P["h"], P["fps"] = W, H, 30
    return P


def _sideways(P, L, n, rows):
    """How far the painted figures of a band of rows stand sideways of where they stood at the first frame, in pixels (by the centre of their darkness)."""
    def centre(k):
        dark = np.clip(130 - cv2.cvtColor(PL.draw(P, L, k), cv2.COLOR_BGR2GRAY)[rows].astype(float), 0, None).sum(axis=0)
        return float((dark * np.arange(dark.size)).sum() / dark.sum())
    return centre(n) - centre(0)


def test_a_painted_crowd_alone_has_one_quiet_movement_of_its_front_row(tmp_path):
    P = _plan(tmp_path, "a great crowd of townsfolk filling the square")
    L = PL.stage(P, "")
    front = [_sideways(P, L, n, slice(228, 262)) for n in range(0, 90, 3)]
    back = [_sideways(P, L, n, slice(55, 95)) for n in range(0, 90, 3)]
    assert max(front) - min(front) > .8 and max(abs(x) for x in back) < .25, (min(front), max(front), max(abs(x) for x in back))      # two depths
    assert max(abs(x) for x in front) < .012 * W      # quiet
    moves = [x for x in np.diff(front) if abs(x) > .03]
    assert sum(1 for a, b in zip(moves, moves[1:]) if a * b < 0) <= 3, front      # never trembling
    Q = _plan(tmp_path, "a great crowd", kind="things")
    assert any(f.get("kind") == "pull" for f in Q["layers"][-1]["fields"])


def test_only_a_lone_long_crowd_gets_that_movement(tmp_path):
    moved = lambda P: [f for x in P["layers"] for f in x.get("fields") or [] if f.get("in")]
    assert moved(_plan(tmp_path, "a giant standing over the hills"))
    assert not moved(_plan(tmp_path, "a great crowd", secs=2.0))      # not longer than two seconds
    assert not moved(_plan(tmp_path, "a quiet empty square"))         # no crowd
    assert not moved(_plan(tmp_path, "an empty square, no crowd"))
    assert not moved(_plan(tmp_path, "a great crowd", extra=({"alive": "walker", "size": "whole", "at": "centre"},)))      # somebody acts in front
