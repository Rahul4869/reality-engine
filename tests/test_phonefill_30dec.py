"""RULES 58 and 59 (30 Dec 2026): the sheet's own frame never reaches a field, a place fills the upright frame at every moment, a painted moment is cut round its face, one caption at a time."""
import os, sys
import numpy as np
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from whatifs import paintbuy as PB, paintcut as PC, shortab as AB


def noise(h, w, lo=60, hi=170, seed=3):
    import cv2
    g = np.random.RandomState(seed).randint(lo, hi, (max(4, h // 12), max(4, w // 12), 3)).astype(np.uint8)
    return cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR)


def test_a_white_line_with_a_sliver_of_the_neighbour_goes():
    im = noise(460, 820); im[4:8] = 252; im[8:10] = 6; im[:, :3] = 250; im[:, 3:5] = 4; im[-2:] = 3
    out = PB._off_frame(im)
    assert out.shape[0] < 452 and out.shape[1] < 816 and out.shape[0] > 435 and out.shape[1] > 800
    for line in (out[0], out[-1], out[:, 0], out[:, -1]): assert 30 < line.mean() < 200


def test_a_picture_without_a_frame_and_a_dark_night_stay_whole():
    im = noise(460, 820); assert PB._off_frame(im).shape == im.shape
    night = noise(460, 820, 0, 9); assert PB._off_frame(night).shape == night.shape
    snow = noise(460, 820, 236, 255); assert PB._off_frame(snow).shape == snow.shape


CAMS = [{"keys": [[0, .5, .3, 1.5, 0, "io"], [2, .5, .5, 1.0, 0, "lin"]]}, {"push": [1.0, 1.12]}, {"push": [1.08, 1.0], "at": [.5, .3]}, {"push": [1.04, 1.04], "slide": [0, .06]}]


@pytest.mark.parametrize("cam", CAMS)
@pytest.mark.parametrize("peak", [(.05, .05), (.5, .5), (.95, .9)])
@pytest.mark.parametrize("size", [1.0, 1.06, 1.3])
def test_a_place_reaches_every_edge_at_every_moment(cam, peak, size):
    info = {"w": 1216, "h": 806}; at = cam.get("at") or [.5, .5]; near = 0
    sh = PC._held_in(info, peak, (540, 620), at, size, near, cam); keyed = "keys" in cam
    for z in ([1.0] if keyed else np.linspace(*cam["push"], 5)):
        f = max(PC.W / info["w"], PC.H / info["h"]) * (1 + (z - 1) * (.45 + near)) * size
        for whole, part, a, s, sl in ((PC.W, info["w"], at[0], sh[0], (cam.get("slide") or [0, 0])[0]), (PC.H, info["h"], at[1], sh[1], (cam.get("slide") or [0, 0])[1])):
            go = abs(sl * (near - .3)) * PC.W; edge = a * whole + s * PC.W - a * part * f
            if part * f - whole >= 2 * go: assert edge + go <= .6 and edge - go + part * f >= whole - .6, (z, edge)


def test_a_moment_is_cut_round_its_face():
    fields = {"m": {"pic": "a/m.png", "moment": True, "face": [.8, .3]}}
    assert PC._face_at(fields, "m", "b/m.up160.png") == [.8, .3] or tuple(PC._face_at(fields, "m", "b/m.up160.png")) == (.8, .3)
    assert PC._face_at(fields, "m", "b/other.png") is None and PC._face_at({"m": {"pic": "a/m.png"}}, "m", "a/m.png") is None
    info = {"w": 1325, "h": 740}; sh = PC._held_in(info, (.8, .3), (PC.W / 2, .36 * PC.H), [.5, .5], 1.06, 0, {"push": [1, 1]})
    f = max(PC.W / 1325, PC.H / 740) * 1.06; x = PC.W / 2 + sh[0] * PC.W + (.8 - .5) * 1325 * f
    assert .3 * PC.W < x < .7 * PC.W


def test_the_look_at_a_moment_sheet_names_the_faces(monkeypatch, tmp_path):
    monkeypatch.setattr(PB, "_images", lambda fs: list(fs))
    sheet = {"beings": ["the boy"], "fields": [{"name": "a"}, {"name": "b"}]}
    ok, _ = PB._check_moment(["a", "b"], sheet, lambda *a, **k: {"ok": True, "fault": "", "faces": [[.7, .3], "nowhere"]}, None)
    assert ok is True and sheet["fields"][0]["face"] == [.7, .3] and "face" not in sheet["fields"][1]


def test_one_caption_at_a_time():
    units = [{"words": [{"w": "One.", "s": 0.0, "e": 1.0}]}, {"words": [{"w": "Two", "s": 1.05, "e": 1.3}, {"w": "three.", "s": 1.3, "e": 1.7}]}, {"words": [{"w": "Four.", "s": 3.0, "e": 3.4}]}]
    g = AB.caption_groups(units, 2); assert all(a[1] <= b[0] + 1e-9 for a, b in zip(g, g[1:])) and g[1][1] == pytest.approx(1.82) and all(e > s for s, e, _w in g)
