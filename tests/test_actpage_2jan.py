"""actpage: each function, with the painted run page where it is at hand (ACT_PAGE or ../act/gem_run1.png),
else with a run page painted here from the grey guide. No network, no money."""
import os
import sys

import cv2 as cv
import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "whatifs")):
    if os.path.isfile(os.path.join(_p, "actpage.py")):
        sys.path.insert(0, _p)
        break
from whatifs import actpage as A


def synth():
    """The run guide as a painter would give it back: white ground, no lines, a blue coat, brown boots."""
    g = A._read(A.guide("run"))
    out = np.full_like(g, 255)
    for i in range(8):
        y, x = i // 4 * 512, i % 4 * 512
        c = g[y + 4:y + 508, x + 4:x + 508]
        grey = (c.max(2) < 249) & (c.max(2).astype(int) - c.min(2) < 12)
        tile = out[y + 4:y + 508, x + 4:x + 508]
        v = c[:, :, 0].astype(float)[grey][:, None] / 200.0
        rows = np.where(grey)[0]
        colour = np.where(rows[:, None] < 360, np.float32([170, 110, 60]), np.float32([40, 70, 110]))
        tile[grey] = np.clip(v * colour, 0, 255).astype(np.uint8)
    return out


def painted():
    for p in (os.environ.get("ACT_PAGE"), os.path.join(HERE, "..", "act", "gem_run1.png")):
        if p and os.path.isfile(p):
            return A._read(p)
    return None


PAGES = ["synth"] + (["real"] if painted() is not None else [])


@pytest.fixture(params=PAGES)
def page(request):
    p = synth() if request.param == "synth" else painted()
    return cv.resize(p, (2048, 1024), interpolation=cv.INTER_AREA)


def cell(p, i):
    y, x = i // 4 * 512, i % 4 * 512
    return p[y:y + 512, x:x + 512]


def place():
    p = np.full((1080, 1920, 3), (150, 140, 120), np.uint8)
    p[900:] = (110, 105, 100)
    return p


def middle(frame, bg):
    """Centre of what differs from the place, shadow left out."""
    ys, xs = np.where((np.abs(frame.astype(int) - bg.astype(int)).max(2) > 70))
    return float(xs.mean()), float(ys.mean()), int(ys.max())


def test_guides_and_words():
    assert len(A.library()) == 31
    for name, e in A.library().items():
        assert os.path.isfile(A.guide(name))
        assert len(e["say"].split()) <= 12
        assert e["crop"] in ("full", "half") and e["view"] in ("side", "front34", "back34", "front")
        assert len(e["hold"]) == len(e["travel"]) == len(e["foot"]) == 8
        assert e["from"] in ("stand", "crouch", "sit", "lie", "run") and e["to"] in ("stand", "crouch", "sit", "lie", "run")
    with pytest.raises(KeyError):
        A.guide("fly")


@pytest.mark.parametrize("name", sorted(A.library()))
def test_each_guide_passes_its_own_checks(name):
    r = A.checks(A.guide(name), name)
    assert r["ok"] and r["figures"] == 8, r["wrong"]
    g = A._read(A.guide(name))
    for i in range(8):
        c = cell(g, i)
        ink = (c.max(2) < 225) & (c.max(2).astype(int) - c.min(2) < 12)
        ink[:3] = ink[-3:] = False
        ink[:, :3] = ink[:, -3:] = False
        ys, xs = np.where(ink)
        assert xs.min() >= 8 and xs.max() <= 503 and ys.min() >= 8 and ys.max() <= 475, (name, i, xs.min(), xs.max(), ys.min())


def test_cells(page):
    got = A.cells(page, "run")
    assert len(got) == 8 and all(d["ok"] for d in got), [d["wrong"] for d in got]
    for i, d in enumerate(got):
        a = d["rgba"]
        assert a.shape == (512, 512, 4) and a[0, 0, 3] == 0 and a[:, :, 3].max() == 255
        low = np.where((a[:, :, 3] > 90).any(1))[0].max()
        assert abs(low - (473 if i not in (3, 7) else low)) <= 4


def test_big_rgba_page(page):
    big = cv.resize(page, (2816, 1408), interpolation=cv.INTER_CUBIC)
    big = np.dstack([big, np.full(big.shape[:2], 255, np.uint8)])
    assert A.checks(big, "run")["good"] == 8


def test_checks(page):
    r = A.checks(page, "run")
    assert r == dict(r, ok=True, figures=8, height=True, foot=True, colours=True, outline=True, good=8, drop=[], usable=True)


def _order(frames_line):
    seen = [frames_line[0]]
    for i in frames_line[1:]:
        if i != seen[-1]:
            seen.append(i)
    return seen


def _line(good, seconds=1.5, name="run"):
    return [i for i, _ in A._timeline(A.entry(name), good, int(seconds * 24), 0, 1.0)]


def test_one_missing_figure(page):
    cell(page, 2)[:] = 255
    r = A.checks(page, "run")
    assert r["drop"] == [2] and r["figures"] == 7 and r["wrong"][2] == ["missing"] and r["usable"]
    good = [i for i in range(8) if i != 2]
    first = _line(good, 0.75)
    assert 2 not in first and first.count(1) == _line(list(range(8)), 0.75).count(1) + A.entry("run")["hold"][2]
    assert _order(first)[:7] == good[:len(_order(first))]
    assert len(list(A.play(place(), A.cells(page, "run"), "run", seconds=1))) == 24


def test_one_floating_figure(page):
    c = cell(page, 5)
    c[:] = cv.warpAffine(c, np.float32([[1, 0, 0], [0, 1, -45]]), (512, 512), borderValue=(255, 255, 255))
    r = A.checks(page, "run")
    assert r["drop"] == [5] and "floating" in r["wrong"][5] and not r["foot"]


def test_one_coat_of_another_colour(page):
    c = cell(page, 6)
    hsv = cv.cvtColor(c, cv.COLOR_BGR2HSV)
    blue = (hsv[:, :, 0] > 90) & (hsv[:, :, 0] < 135) & (hsv[:, :, 1] > 60)
    hsv[:, :, 0][blue] = 4
    c[blue] = cv.cvtColor(hsv, cv.COLOR_HSV2BGR)[blue]
    r = A.checks(page, "run")
    assert r["drop"] == [6] and r["wrong"][6] == ["other colours"] and not r["colours"]


def test_play_travels_and_mirrors(page):
    got = A.cells(page, "run")
    bg = place()
    frames = list(A.play(bg, got, "run", {"from": [0.15, 0.9], "size": 0.5}, 1.0))
    assert len(frames) == 24 and frames[0].shape == bg.shape and np.array_equal(bg, place())
    a, b = middle(frames[0], bg), middle(frames[-1], bg)
    assert b[0] > a[0] + 500 and abs(a[2] - 972) < 40
    back = list(A.play(bg, got, "run", {"from": [0.85, 0.9], "size": 0.5, "mirror": True}, 1.0))
    assert middle(back[-1], bg)[0] < middle(back[0], bg)[0] - 500


def test_play_arrives(page):
    got = A.cells(page, "run")
    bg = place()
    frames = list(A.play(bg, got, "run", {"from": [200, 950], "to": [1500, 950], "size": 500}, 2.0))
    assert abs(middle(frames[-1], bg)[0] - 1500) < 110


def test_the_shadow_lies_under_him(page):
    got = A.cells(page, "run")
    bg = place()
    with_, without = (next(A.play(bg, got, "run", {"shadow": s}, 0.1)) for s in (True, False))
    ys = np.where((with_.astype(int) - without.astype(int)).min(2) < -10)[0]
    assert len(ys) > 400 and 940 < ys.mean() < 1040
    lit = next(A.play(bg, got, "run", {"light": [80, 160, 255]}, 0.1))
    assert not np.array_equal(lit, with_)


def test_loops_change_their_hold_but_not_their_pace():
    one = sum(A.entry("run")["hold"])
    line = _line(list(range(8)), 5 * one / 24)
    rounds = [line[k * one:(k + 1) * one] for k in range(5)]
    assert len(set(map(tuple, rounds))) > 2 and all(_order(r) == list(range(8)) for r in rounds)


def test_once_only_action_stands_at_its_end():
    line = _line(list(range(8)), 4, "slap_table")
    assert _order(line) == list(range(8)) and line[-48:] == [7] * 48
    assert _order(_line(list(range(8)), 0.5, "slap_table")) == list(range(8))


def test_half_figure_never_floats():
    got = A.cells(A.guide("point"), "point")
    bg = np.full((1080, 1920, 3), (200, 160, 120), np.uint8)
    f = next(A.play(bg, got, "point", {"from": [0.5, 0.6]}, 0.1))
    assert (np.abs(f[-1].astype(int) - bg[-1].astype(int)).max(1) > 60).sum() > 100
    behind = next(A.play(bg, got, "point", {"from": [0.5, 0.6], "behind": True}, 0.1))
    assert np.array_equal(behind[-1], bg[-1])


def test_nothing_good_gives_the_place_alone():
    got = A.cells(np.full((1024, 2048, 3), 255, np.uint8), "run")
    assert not any(d["ok"] for d in got)
    bg = place()
    assert all(np.array_equal(f, bg) for f in A.play(bg, got, "run", seconds=0.5))


def test_the_time_is_never_equal_and_the_hit_is_held():
    for name, e in A.library().items():
        assert len(set(e["hold"])) > 1 or e["loop"], name
        if not e["loop"] and not name.startswith("crouch_peek"):
            assert e["hold30"][e["hit"]] == 12 and e["hold30"][e["windup"]] == 9 and e["hold30"][0] == 6, name
    e = A.entry("point")
    line = [i for i, _ in A._timeline(e, list(range(8)), 60, 0, 1.0, 30)]
    assert [line.count(i) for i in range(7)] == [6, 9, 2, 2, 12, 4, 5]


def test_camera_eases_in_on_the_wind_up_and_jolts_at_the_hit():
    e = A.entry("point")
    line = [i for i, _ in A._timeline(e, list(range(8)), 60, 0, 1.0, 30)]
    cam = A.camera("point", line, 30)
    hit = line.index(e["hit"])
    assert cam[0] == (1.0, 0.0, 0.0) and cam[line.index(e["windup"]) + 8][0] > 1.05
    assert [j for j, c in enumerate(cam) if c[1] or c[2]] == [hit, hit + 1, hit + 2]
    assert cam[-1][0] > cam[hit + 6][0]
    assert all(a[0] <= b[0] for a, b in zip(A.camera("run", [0] * 30), A.camera("run", [0] * 30)[1:]))


def test_at_most_two_stretched_pictures():
    got = A.cells(A.guide("point"), "point")
    bg = np.full((540, 960, 3), (200, 160, 120), np.uint8)
    o = {"camera": False, "fps": 30}
    a = list(A.play(bg, got, "point", o, 2.0))
    b = list(A.play(bg, got, "point", dict(o, smear=False), 2.0))
    differ = [j for j in range(len(a)) if not np.array_equal(a[j], b[j])]
    assert 1 <= len(differ) <= 2, differ
    s = A.smear(got[1]["rgba"], got[4]["rgba"])
    assert s is not None and (s[:, :, 3] > 90).sum() > (got[4]["rgba"][:, :, 3] > 90).sum()


def test_he_runs_at_us_and_grows():
    got = A.cells(A.guide("run_at_us"), "run_at_us")
    bg = np.full((1080, 1920, 3), (200, 160, 120), np.uint8)
    frames = list(A.play(bg, got, "run_at_us", {"size": 0.5, "camera": False, "from": [0.5, 0.75]}, 1.3))
    def tall_and_low(f):
        ys = np.where((np.abs(f.astype(int) - bg.astype(int)).max(2) > 60).any(1))[0]
        return ys.max() - ys.min(), ys.max()
    (h0, y0), (h1, y1) = tall_and_low(frames[0]), tall_and_low(frames[-1])
    assert h1 > h0 * 1.25 and y1 > y0 + 20
