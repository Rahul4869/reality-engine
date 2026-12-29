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
    ok, _ = PB._check_moment(["a", "b"], sheet, lambda *a, **k: {"ok": True, "fault": "", "faces": [[[.7, .3], [.2, .4]], "nowhere"]}, None)
    assert ok is True and sheet["fields"][0]["face"] == [.7, .3] and sheet["fields"][0]["face2"] == [.2, .4] and "face" not in sheet["fields"][1]
    PB._check_moment(["a", "b"], sheet, lambda *a, **k: {"ok": True, "fault": "", "faces": [[.6, .2], [[.5, .5]]]}, None)      # one face said plainly is read too
    assert sheet["fields"][0]["face"] == [.6, .2] and sheet["fields"][1]["face"] == [.5, .5] and "face2" not in sheet["fields"][1]


def test_one_caption_at_a_time():
    units = [{"words": [{"w": "One.", "s": 0.0, "e": 1.0}]}, {"words": [{"w": "Two", "s": 1.05, "e": 1.3}, {"w": "three.", "s": 1.3, "e": 1.7}]}, {"words": [{"w": "Four.", "s": 3.0, "e": 3.4}]}]
    g = AB.caption_groups(units, 2); assert all(a[1] <= b[0] + 1e-9 for a, b in zip(g, g[1:])) and g[1][1] == pytest.approx(1.82) and all(e > s for s, e, _w in g)


# ------------------------------------------------------------------ RULES 62: the narrow frame in a wide painting
def _wide_pic(tmp_path, name="m.png", w=1520, h=850):
    import cv2
    p = str(tmp_path / name); cv2.imwrite(p, noise(h, w)); return p


def _view(tmp_path, field, layers=None, secs=2.0, hits=None, camera="push"):
    from whatifs import paintplan as PP
    fields = {"m": dict({"pic": _wide_pic(tmp_path), "points": {}, "ground": "none"}, **field)}
    shot = {"n": 1, "secs": secs, "t0": 0.0, "camera": camera, "layers": layers or [{"place": "m"}], **({"hits": hits} if hits else {})}
    P = PP.plan(shot, {k: {"pic": v["pic"], "ground": v.get("ground", "none")} for k, v in fields.items()}, [{"id": "s", "kind": "place", "moment": bool(field.get("moment")), "fields": [{"name": "m"}], "ground": "none"}])
    return PC.upright([P], [shot], fields, 0, 1, folder=str(tmp_path))[0]


def _mid(L, w, h):
    """The share of the painting that stands in the middle of the frame at each key."""
    s = h and w * PC.H / h * 1.004; return [round(.5 + (.5 - k[1]) * PC.W / s, 2) for k in L["path"]]


def test_two_faces_the_view_goes_from_one_to_the_other(tmp_path):
    P = _view(tmp_path, {"moment": True, "face": [.75, .3], "face2": [.25, .3]}, hits=[{"t": 1.2, "at": [.8, .4]}]); L = P["layers"][0]
    m = _mid(L, 1520, 850); assert L.get("pan") and abs(m[0] - .25) < .03 and abs(m[-1] - .75) < .03


def test_one_face_the_picture_stands_on_it(tmp_path):
    P = _view(tmp_path, {"moment": True, "face": [.7, .3]}); L = P["layers"][0]
    assert not L.get("pan") and not L.get("path"); size = max(PC.W / 1520, PC.H / 850) * L.get("size", 1); info = PC._info(PC._resolve(L["pic"], str(tmp_path)))
    f = max(PC.W / info["w"], PC.H / info["h"]) * L.get("size", 1); x = .5 + L["shift"][0] + (.7 - .5) * info["w"] * f / PC.W; assert .35 < x < .65 and size


def test_an_empty_place_is_travelled_through_and_a_short_one_is_not(tmp_path):
    L = _view(tmp_path, {}, secs=2.0)["layers"][0]; assert L.get("pan") and abs(L["path"][0][1] - L["path"][-1][1]) > .1
    assert not _view(tmp_path, {}, secs=.7)["layers"][0].get("pan")


def test_no_place_is_a_sky_or_a_sky_and_its_sea_and_dust_stays_off_a_moment(tmp_path):
    from whatifs import paintplan as PP
    names = lambda s: [L["piece"] for L in PP._open_air(s)]
    assert names({"layers": [{"thing": "ship_at_speed"}]}) == ["sky", "sea"] and names({"layers": [{"thing": "red_hat"}]}) == ["sky"]
    P = _view(tmp_path, {"moment": True}, layers=[{"place": "m"}, {"piece": "dust", "at": [.5, .8], "t0": .2}]); assert not any(L.get("piece") == "dust" for L in P["layers"])
    P = _view(tmp_path, {}, layers=[{"place": "m"}, {"piece": "dust", "at": [.5, .8], "t0": .2}]); assert any(L.get("piece") == "dust" for L in P["layers"])


def test_another_view_of_a_place_only_for_a_real_gain(tmp_path):
    a, b, c = _wide_pic(tmp_path, "a.png", 760, 440), _wide_pic(tmp_path, "b.png", 760, 460), _wide_pic(tmp_path, "c.png", 760, 900)
    fields = {"ship_above": {"pic": a}, "ship_water": {"pic": b}}; was, PC._DRY = PC._DRY, True
    try:
        assert PC._choose_place(a, "ship_above", fields, str(tmp_path)) == a
        assert PC._choose_place(a, "ship_above", dict(fields, ship_close={"pic": c}), str(tmp_path)) == c
    finally: PC._DRY = was
