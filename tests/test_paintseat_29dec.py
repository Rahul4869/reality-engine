"""Tests for seating painted beings in their place (whatifs/paintseat.py, 29 Dec 2026)."""
import importlib, os
import cv2, numpy as np
import pytest
from whatifs import core, cloud_paint, paintlive as PL, paintplan as PP, paintcut as PC


def _save(path, im):
    cv2.imwrite(str(path), im)
    return str(path)


def _place(tmp_path, name, bgr, w=320, h=180, right_bgr=None):
    im = np.zeros((h, w, 3), np.uint8)
    im[:] = bgr
    if right_bgr is not None:
        im[:, w // 2:] = right_bgr
    return _save(tmp_path / name, im)


def _figure(tmp_path, name, bgr, w=120, h=200, cut_bottom=False, ink=True, glow=True):
    """A figure with feet at the bottom (or cut off at bottom) on plain green ground."""
    im = np.zeros((h, w, 3), np.uint8)
    im[:] = (0, 255, 0)
    y0 = 20
    y1 = h if cut_bottom else h - 18
    im[y0:y1, 28:w - 28] = bgr
    if not cut_bottom:
        # two distinct feet at the bottom
        im[y1 - 24:y1, 46:w - 46] = (0, 255, 0)
    if ink:
        im[y0:y0 + 5, 28:w - 28] = (8, 8, 10)
        im[y0:y1, 28:33] = (8, 8, 10)
        im[y0:y1, w - 33:w - 28] = (8, 8, 10)
    if glow:
        im[y0 + 18:y0 + 34, 48:w - 48] = (250, 250, 252)
    return _save(tmp_path / name, im)


def _simple_plan(place_pic, fig_pic, seat="ground", size=0.32, shift=(0.0, 0.02), w=320, h=180, secs=1.0):
    L_fig = {"pic": fig_pic, "green": 1, "near": 0.5, "size": size, "shift": list(shift)}
    if seat is not None:
        L_fig["seat"] = seat
    return {
        "w": w, "h": h, "fps": 20, "secs": secs,
        "cam": {"push": [1.0, 1.0]},
        "layers": [
            {"pic": place_pic, "near": 0, "size": 1.0},
            L_fig,
        ],
    }


def test_cell_and_cloud_module():
    assert "PAINT_CONTACT_ON" in core.DEFAULTS
    assert core.DEFAULTS["PAINT_CONTACT_ON"][0] == "TRUE"
    assert "paintseat" in cloud_paint.PAINT_MODULES


def test_off_is_byte_for_byte_old_frame(tmp_path, setting):
    from whatifs import paintseat
    place = _place(tmp_path, "place.png", (30, 45, 70), right_bgr=(180, 190, 210))
    fig = _figure(tmp_path, "fig.png", (180, 160, 140))
    P = _simple_plan(place, fig, seat="ground")

    setting("PAINT_CONTACT_ON", "FALSE")
    importlib.reload(paintseat)
    layers_off = PL.stage(P, str(tmp_path))
    f_off = PL.draw(P, layers_off, 0)

    # Compare against raw Layer draw without paintseat ever touching it
    old_stage_fn = getattr(paintseat, "prepare", None)
    assert callable(old_stage_fn)
    L0 = PL.Layer(P["layers"][0], str(tmp_path))
    L1 = PL.Layer(P["layers"][1], str(tmp_path))
    f_raw = PL.draw(P, [L0, L1], 0)
    assert np.array_equal(f_off, f_raw)

    setting("PAINT_CONTACT_ON", "TRUE")
    layers_on = PL.stage(P, str(tmp_path))
    f_on = PL.draw(P, layers_on, 0)
    assert not np.array_equal(f_on, f_off)


def test_light_numbers_bright_on_dark_and_dark_on_bright(tmp_path, setting):
    from whatifs import paintseat
    setting("PAINT_CONTACT_ON", "TRUE")

    # Bright being on dark place -> gain clamped at 0.74, ink stays black, glow stays bright
    dark_place = _place(tmp_path, "dark.png", (20, 22, 28))
    bright_fig = _figure(tmp_path, "bright.png", (200, 200, 200), ink=True, glow=True)
    P1 = _simple_plan(dark_place, bright_fig, seat="ground")
    L1 = PL.stage(P1, str(tmp_path))
    info1 = getattr(L1[1], "_seat_light", None)
    assert info1 is not None
    assert abs(info1["gain"] - 0.74) < 0.01
    # Check ink line stayed black and glow stayed bright
    raw1 = PL.Layer(P1["layers"][1], str(tmp_path)).rgb
    ink_mask = (0.114 * raw1[..., 0] + 0.587 * raw1[..., 1] + 0.299 * raw1[..., 2]) / 255.0 < 0.12
    glow_mask = (0.114 * raw1[..., 0] + 0.587 * raw1[..., 1] + 0.299 * raw1[..., 2]) / 255.0 > 0.93
    assert np.allclose(L1[1].rgb[ink_mask & (L1[1].a > 0.5)], raw1[ink_mask & (L1[1].a > 0.5)], atol=1.0)
    assert np.allclose(L1[1].rgb[glow_mask & (L1[1].a > 0.5)], raw1[glow_mask & (L1[1].a > 0.5)], atol=1.0)

    # Dark being on bright warm place -> gain clamped at 1.10, colour moves toward warm place
    warm_place = _place(tmp_path, "warm.png", (120, 200, 245))
    dark_fig = _figure(tmp_path, "darkfig.png", (50, 50, 50), ink=False, glow=False)
    P2 = _simple_plan(warm_place, dark_fig, seat="ground")
    L2 = PL.stage(P2, str(tmp_path))
    info2 = getattr(L2[1], "_seat_light", None)
    assert info2 is not None
    assert abs(info2["gain"] - 1.10) < 0.01
    mid = L2[1].rgb[L2[1].a > 0.9]
    # Red channel should now exceed blue channel (moved toward warm place BGR=(120,200,245))
    assert float(mid[:, 2].mean()) > float(mid[:, 0].mean()) + 2.0

    # Rim: side difference >= 6% gives rim on brighter side; < 6% gives no rim
    split_place = _place(tmp_path, "split.png", (30, 30, 40), right_bgr=(220, 210, 180))
    P3 = _simple_plan(split_place, dark_fig, seat="ground")
    L3 = PL.stage(P3, str(tmp_path))
    assert L3[1]._seat_light["bright_side"] == "right"
    assert 0.0 < L3[1]._seat_light["rim_strength"] <= 0.55

    even_place = _place(tmp_path, "even.png", (100, 100, 100), right_bgr=(103, 103, 103))
    P4 = _simple_plan(even_place, dark_fig, seat="ground")
    L4 = PL.stage(P4, str(tmp_path))
    assert L4[1]._seat_light["rim_strength"] == 0.0


def test_same_light_numbers_for_all_poses(tmp_path, setting):
    setting("PAINT_CONTACT_ON", "TRUE")
    place = _place(tmp_path, "p.png", (40, 50, 70), right_bgr=(200, 190, 170))
    fig_a = _figure(tmp_path, "fa.png", (180, 170, 160))
    fig_b = _figure(tmp_path, "fb.png", (90, 110, 130))
    P = {
        "w": 320, "h": 180, "fps": 20, "secs": 1.0,
        "cam": {"push": [1.0, 1.0]},
        "layers": [
            {"pic": place, "near": 0, "size": 1.0},
            {"near": 0.5, "seat": "ground", "poses": [
                {"pic": fig_a, "green": 1, "t": 0.0, "to": [0.35, 0.85], "size": 0.55, "foot": [0.5, 0.95]},
                {"pic": fig_b, "green": 1, "t": 0.5, "to": [0.65, 0.85], "size": 0.55, "foot": [0.5, 0.95]},
            ]},
        ],
    }
    L = PL.stage(P, str(tmp_path))
    la = L[1].P[0]["layer"]._seat_light
    lb = L[1].P[1]["layer"]._seat_light
    assert la is not None and lb is not None
    assert la["gain"] == lb["gain"]
    assert la["bright_side"] == lb["bright_side"]
    assert la["rim_strength"] == lb["rim_strength"]
    assert np.allclose(la["place_bgr"], lb["place_bgr"])


def test_no_seat_for_flying_leaping_cutoff_or_sky(tmp_path, setting):
    setting("PAINT_CONTACT_ON", "TRUE")
    place = _place(tmp_path, "ground.png", (120, 130, 140))
    fig = _figure(tmp_path, "fig.png", (150, 150, 150))
    cut_fig = _figure(tmp_path, "cut.png", (150, 150, 150), cut_bottom=True)

    # 0. Sanity: normal standing figure on ground DOES get a seat
    L_ok = PL.stage(_simple_plan(place, fig, seat="ground"), str(tmp_path))
    assert getattr(L_ok[1], "_seat", None) is not None

    # 1. Flying (vertical travel > 4% of height)
    P_fly = {
        "w": 320, "h": 180, "fps": 20, "secs": 1.0,
        "cam": {"push": [1.0, 1.0]},
        "layers": [
            {"pic": place, "near": 0, "size": 1.0},
            {"pic": fig, "green": 1, "near": 0.5, "path": [[0.0, 0.3, 0.7, 0.4, 0], [1.0, 0.7, 0.3, 0.4, 0]], "pin": [0.5, 0.5]},
        ],
    }
    L_fly = PL.stage(P_fly, str(tmp_path))
    assert getattr(L_fly[1], "_seat", None) is None

    # 2. Leaping (poses with hop > 0)
    P_leap = {
        "w": 320, "h": 180, "fps": 20, "secs": 1.0,
        "cam": {"push": [1.0, 1.0]},
        "layers": [
            {"pic": place, "near": 0, "size": 1.0},
            {"near": 0.5, "poses": [
                {"pic": fig, "green": 1, "t": 0.0, "to": [0.3, 0.85], "size": 0.5, "foot": [0.5, 0.95]},
                {"pic": fig, "green": 1, "t": 0.5, "to": [0.7, 0.85], "size": 0.5, "foot": [0.5, 0.95], "hop": 0.15},
            ]},
        ],
    }
    L_leap = PL.stage(P_leap, str(tmp_path))      # M5 second step: a hop takes the shadow only for the frames in the air, no longer for the whole shot
    from whatifs import paintseat as SE
    dark = lambda t: float(200 - SE.before(np.full((180, 320, 3), 200, np.float32), L_leap[1], P_leap, t, 320, 180, 1.0, [0.5, 0.5], np.zeros(2)).min())
    assert L_leap[1]._seat and dark(0.0) > 100 and dark(0.43) == 0 and dark(0.9) > 100

    # 3. Cut-off being (runs to/below 0.985 of frame height)
    P_cut = _simple_plan(place, cut_fig, seat="ground", size=0.95, shift=(0.0, 0.15))
    L_cut = PL.stage(P_cut, str(tmp_path))
    assert getattr(L_cut[1], "_seat", None) is None

    # 4. In the sky (piece sky or place name with sky)
    P_sky = {
        "w": 320, "h": 180, "fps": 20, "secs": 1.0,
        "cam": {"push": [1.0, 1.0]},
        "layers": [
            {"piece": "sky"},
            {"pic": fig, "green": 1, "near": 0.5, "size": 0.5, "shift": [0.0, 0.0]},
        ],
    }
    L_sky = PL.stage(P_sky, str(tmp_path))
    assert getattr(L_sky[1], "_seat", None) is None

    sky_place = _place(tmp_path, "open_sky_clouds.png", (200, 170, 120))
    P_sky2 = _simple_plan(sky_place, fig, seat=None)
    L_sky2 = PL.stage(P_sky2, str(tmp_path))
    assert getattr(L_sky2[1], "_seat", None) is None


def test_shadow_moves_with_feet(tmp_path, setting):
    setting("PAINT_CONTACT_ON", "TRUE")
    place = _place(tmp_path, "pier.png", (180, 190, 200))
    fig = _figure(tmp_path, "fig.png", (160, 150, 140))
    P = {
        "w": 320, "h": 180, "fps": 20, "secs": 1.0,
        "cam": {"push": [1.0, 1.0]},
        "layers": [
            {"pic": place, "near": 0, "size": 1.0},
            {"near": 0.5, "seat": "ground", "poses": [
                {"pic": fig, "green": 1, "t": 0.0, "to": [0.25, 0.82], "size": 0.5, "foot": [0.5, 0.95]},
                {"pic": fig, "green": 1, "t": 0.8, "to": [0.75, 0.82], "size": 0.5, "foot": [0.5, 0.95]},
            ]},
        ],
    }
    L = PL.stage(P, str(tmp_path))
    f0 = PL.draw(P, L, 0)
    f1 = PL.draw(P, L, 18)
    # Shadow strip right under feet (y~142..146)
    band0 = f0[141:147, :, :].mean(axis=(0, 2))
    band1 = f1[141:147, :, :].mean(axis=(0, 2))
    assert float(band0.min()) < 165 and float(band1.min()) < 165
    assert 40 < int(np.argmin(band0)) < 130
    assert 190 < int(np.argmin(band1)) < 290


def test_water_moves_between_two_times(tmp_path, setting):
    setting("PAINT_CONTACT_ON", "TRUE")
    sea = _place(tmp_path, "sunset_sea.png", (140, 120, 170))
    fig = _figure(tmp_path, "fig.png", (180, 160, 140))
    P = _simple_plan(sea, fig, seat="water", size=0.32, shift=(0.0, 0.02), secs=2.0)
    L = PL.stage(P, str(tmp_path))
    assert getattr(L[1], "_seat", None) is not None
    assert L[1]._seat["kind"] == "water"
    f0 = PL.draw(P, L, 0)
    f1 = PL.draw(P, L, 15)
    # Even with static camera and static figure, water ripples & foam move between t=0 and t=0.75
    diff = np.abs(f1.astype(np.int16) - f0.astype(np.int16))
    assert int(diff[110:, :, :].max()) > 5
    assert int((diff[110:, :, :] > 2).sum()) > 100


def test_upright_cut_carries_seat(tmp_path, setting):
    setting("PAINTED_ON", "TRUE")
    setting("PAINT_CONTACT_ON", "TRUE")
    sea = _place(tmp_path, "sea_shore.png", (150, 130, 160), w=640, h=360)
    fig = _figure(tmp_path, "hero.png", (170, 160, 150), w=160, h=280)
    files = {
        "sea_shore": {"pic": sea, "kind": "place"},
        "hero_stand": {"pic": fig, "kind": "figure", "ground": "green", "box": [0.2, 0.1, 0.8, 0.92]},
    }
    shot = {
        "secs": 2.0,
        "camera": "still",
        "layers": [
            {"place": "sea_shore"},
            {"alive": "hero_stand", "size": "whole", "at": "centre"},
        ],
    }
    P = PP.plan(shot, files)
    assert P["layers"][1].get("seat") == "water"

    # Upright cut from the same plan preserves seat and stages it
    up = PC._transform(P, shot, files, str(tmp_path))
    being_layers = [L for L in up["layers"] if isinstance(L, dict) and L.get("seat") == "water"]
    assert len(being_layers) == 1
    up_staged = PL.stage(up, str(tmp_path))
    assert any(getattr(x, "_seat", None) and x._seat["kind"] == "water" for x in up_staged)


def test_unmeasurable_being_draws_as_before_and_goes_on(tmp_path, setting):
    setting("PAINT_CONTACT_ON", "TRUE")
    place = _place(tmp_path, "place.png", (120, 140, 160))
    # Pure green image -> completely empty alpha after keying (unmeasurable)
    empty = np.zeros((100, 100, 3), np.uint8)
    empty[:] = (0, 255, 0)
    empty_pic = _save(tmp_path / "empty.png", empty)
    P = _simple_plan(place, empty_pic, seat="ground")
    L = PL.stage(P, str(tmp_path))
    frame = PL.draw(P, L, 0)
    assert frame.shape == (180, 320, 3)
    assert getattr(L[1], "_seat", None) is None


def test_no_seat_for_knees_or_waist_up_in_plan(tmp_path, setting):
    setting("PAINTED_ON", "TRUE")
    setting("PAINT_CONTACT_ON", "TRUE")
    pier = _place(tmp_path, "pier_day.png", (150, 140, 130), w=640, h=360)
    fig = _figure(tmp_path, "hero.png", (170, 160, 150), w=160, h=280)
    files = {
        "pier_day": {"pic": pier, "kind": "place"},
        "hero_stand": {"pic": fig, "kind": "figure", "ground": "green", "box": [0.2, 0.1, 0.8, 0.92]},
    }
    for sz in ("waist", "chest", "knees"):
        shot = {"secs": 1.0, "camera": "still", "layers": [{"place": "pier_day"}, {"alive": "hero_stand", "size": sz, "at": "centre"}]}
        P = PP.plan(shot, files)
        assert P["layers"][1].get("seat") == "none", sz
        L = PL.stage(P, str(tmp_path))
        assert getattr(L[1], "_seat", None) is None, sz


def test_walk_setting_reload_and_next_day_plan_to_draw(tmp_path, setting, monkeypatch):
    """WALK: real core.set_setting on fake store -> module reload -> next day call -> plan carries seat -> stage/draw & upright cut pick it up."""
    from whatifs import paintseat
    setting("PAINTED_ON", "TRUE")
    pier = _place(tmp_path, "wooden_pier.png", (160, 150, 140), w=640, h=360)
    fig = _figure(tmp_path, "hero.png", (190, 175, 160), w=320, h=180)
    files = {
        "wooden_pier": {"pic": pier, "kind": "place"},
        "hero_stand": {"pic": fig, "kind": "figure", "ground": "green", "box": [0.2, 0.1, 0.8, 0.92]},
    }
    shot = {"secs": 1.0, "camera": "still", "layers": [{"place": "wooden_pier"}, {"alive": "hero_stand", "size": "whole", "at": "centre"}]}

    # Day 1: OFF via real store cell, reload modules, plan + stage + draw
    core.set_setting("PAINT_CONTACT_ON", "FALSE")
    importlib.reload(paintseat)
    importlib.reload(PL)
    P_off = PP.plan(shot, files)
    assert P_off["layers"][1].get("seat") == "ground"
    L_off = PL.stage(P_off, str(tmp_path))
    assert getattr(L_off[1], "_seat", None) is None
    f_off = PL.draw(P_off, L_off, 0)

    # Next day: flip to TRUE via real store cell, reload modules, re-run real callers (plan -> stage -> draw & paintcut)
    core.set_setting("PAINT_CONTACT_ON", "TRUE")
    importlib.reload(paintseat)
    importlib.reload(PL)
    P_on = PP.plan(shot, files)
    assert P_on["layers"][1].get("seat") == "ground"
    L_on = PL.stage(P_on, str(tmp_path))
    assert getattr(L_on[1], "_seat", None) and L_on[1]._seat["kind"] == "ground"
    f_on = PL.draw(P_on, L_on, 0)
    assert not np.array_equal(f_on, f_off)

    # Upright cut picks up the same plan row and keeps the seat
    up = PC._transform(P_on, shot, files, str(tmp_path))
    assert any(isinstance(x, dict) and x.get("seat") == "ground" for x in up["layers"])
    L_up = PL.stage(up, str(tmp_path))
    assert any(getattr(x, "_seat", None) and x._seat["kind"] == "ground" for x in L_up)


def test_a_moment_field_gets_no_seat_and_no_light(tmp_path, setting):
    """A moment painted whole is a place: nothing is seated on it and no light step touches it."""
    setting("PAINTED_ON", "TRUE")
    setting("PAINT_CONTACT_ON", "TRUE")
    whole = _place(tmp_path, "mom_on_the_sea.png", (60, 90, 120), w=640, h=360, right_bgr=(200, 180, 150))
    files = {"mom_sea": {"pic": whole, "kind": "place", "moment": True}}
    P = PP.plan({"secs": 1.0, "camera": "still", "layers": [{"place": "mom_sea"}]}, files)
    L = PL.stage(P, str(tmp_path))
    assert not any("seat" in x for x in P["layers"])
    assert not any(getattr(x, "_seat", None) or getattr(x, "_seat_light", None) for x in L)
    on = PL.draw(P, L, 0)
    setting("PAINT_CONTACT_ON", "FALSE")
    assert np.array_equal(on, PL.draw(P, PL.stage(P, str(tmp_path)), 0))


def test_an_eyelid_has_the_colour_of_the_lit_skin(tmp_path, setting):
    """A blink on a dark place must not show the skin of before the place's light."""
    from whatifs import paintseat
    setting("PAINT_CONTACT_ON", "TRUE")
    fig = _figure(tmp_path, "face.png", (150, 180, 230), w=160, h=280, ink=False, glow=False)
    eye = {"up": [[0.42, 0.3], [0.5, 0.28], [0.58, 0.3]], "low": [[0.42, 0.33], [0.5, 0.34], [0.58, 0.33]], "skin": [0.5, 0.45]}
    sub = PL.Layer({"pic": fig, "green": 1, "lids": [eye]}, str(tmp_path))
    before = sub.lids[0]["col"].copy()
    paintseat._apply_light(sub, {"gain": 0.74, "place_bgr": np.array([60, 30, 20], np.float32), "place_lum": 0.12, "bright_side": None, "rim_strength": 0.0, "rim_col": None})
    assert sub.lids[0]["col"].sum() < before.sum() - 30
