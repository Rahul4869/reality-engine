"""CLIP START (22 Dec 2026): a paid clip starts 3.6 to 5.4 grey levels DARKER than the picture it is made from (measured on 4 of our banked clips),
and the code allowed 3: a first picture at 79.8 was kept, its clip was paid and started at 74.3, under the film judge's 75 - the film then failed. The
margin above that gate is 6 now; the gate's own number is not touched. Fake mode, no keys, no network."""
import os

import cv2
import numpy as np

from tests.test_pr14_short_pictures import film, on
from whatifs import filmjudge as FJ, media as MD, shorts2 as SH
from whatifs.org import shortseat as SEAT

LOSS_MAX = 5.4      # the largest of the four measured drops from the picture to its clip's first frame


def _picture(h, w, luma):
    """A picture of the mean grey `luma` (to a tenth) with a wide spread: its left half 30 under, its right half 30 over, and the tenths as single rows one level up."""
    low = int(luma); up = round((luma - low) * 10)
    row = np.where(np.arange(w) < w // 2, low - 30, low + 30).astype(np.uint8); g = np.repeat(row[None, :], h, axis=0)
    g[np.arange(h) % 10 < up] += 1
    return cv2.cvtColor(g, cv2.COLOR_GRAY2BGR)


def _made(tmp_path, monkeypatch, ep, luma):
    """The Short made with a first picture of `luma`: what it bought, in the order it was bought."""
    got = []; real, anim = MD.still, MD.animate
    def still(prompt, path, ep_, seed=None, w=None, h=None, **k):
        got.append(("picture", seed)); real(prompt, path, ep_, seed=seed, w=w, h=h, **k)
        if seed == f"{ep}|0": cv2.imwrite(path, _picture(h, w, luma)); got.append(("grey", SEAT.light_of(path)["luma"]))
        return path, None
    def animate(*a, **k): got.append(("clip", os.path.basename(a[3]))); return anim(*a, **k)
    monkeypatch.setattr(MD, "still", still); monkeypatch.setattr(MD, "animate", animate)
    sc = film(); wd = str(tmp_path / "w"); os.makedirs(wd); v = SH.voice(sc, ep, wd); pl = SH.plan(sc, v["timeline"], "S1")
    return got, SH.make(sc, v, pl, ep, wd)


def test_a_first_picture_at_79_8_is_made_again_before_any_clip_is_bought(tmp_path, monkeypatch, setting):
    on(setting); got, m = _made(tmp_path, monkeypatch, "SHCS1", 79.8)
    assert got[:2] == [("picture", "SHCS1|0"), ("grey", 79.8)], got[:3]
    again, clip = got.index(("picture", "SHCS1|0|light")) if ("picture", "SHCS1|0|light") in got else None, next(i for i, x in enumerate(got) if x[0] == "clip")
    assert again is not None and again < clip and m["first"]["remade"], (got[:4], m["first"])
    assert m["first"]["luma"] - LOSS_MAX >= FJ.GATES["frame0_light"][0], m["first"]      # the picture its clip IS bought from


def test_the_darkest_first_picture_that_is_kept_still_starts_its_clip_over_the_film_judges_gate():
    assert FJ.GATES["frame0_light"][0] == 75.0                                           # the gate itself has not moved
    assert SH.first_floor({"luma_min": 70.0}) - LOSS_MAX >= 75.0, SH.first_floor({"luma_min": 70.0})
