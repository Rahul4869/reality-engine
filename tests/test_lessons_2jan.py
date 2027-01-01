"""The lessons of the hand-made film, each through the function that does it. Offline, made pictures and sounds."""


# ------------------------------------------------------------------ sound
import os, subprocess

import numpy as np
import pytest
import soundfile as sf

from whatifs import breath as BR, comicfilm as CF, stagesound as SO, storyvoice as SV

SR = 48000


def _b1_noise(n, seed=1): return np.random.default_rng(seed).standard_normal(n)


def _b1_db(x): return 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-12)


def test_r91_the_films_voice_road_lifts_a_speaker_far_under_the_others(monkeypatch, setting, tmp_path):
    monkeypatch.setenv("FAL_KEY", "dummy-offline")
    for k, v in (("VOICE_BREATH_ON", "TRUE"), ("TTS_CACHE_ON", "FALSE"), ("BUDGET_FLOOR_INR", "20000"), ("BUDGET_CEILING_INR", "20000"), ("DEEP_VOICE_ON", "FALSE"), ("SOUND_NEW_ON", "FALSE")): setting(k, v)
    real = BR.one_voice

    def quiet_giant(wave, units, lines, sr):      # the giant's take came out 12 dB soft
        out = np.array(real(wave, units, lines, sr))
        for u in units:
            if u.get("who") == "Giant": out[int(u["start"] * sr):int(u["end"] * sr)] *= 0.25
        return out
    monkeypatch.setattr(BR, "one_voice", quiet_giant)
    lines = [{"who": "", "say": "The king had one night left.", "place": "hall"}, {"who": "Giant", "say": "You will not have it.", "place": "hall"}]
    got = CF.speak({"id": "B1R91", "title": "t", "plan": {}}, lines, str(tmp_path))
    x, sr = sf.read(os.path.join(str(tmp_path), "voice.wav"))
    level = {u["who"]: SV._speaking_db(BR._words_of(x, sr, BR._said(u))) for u in got["units"]}
    assert level["Giant"] >= level[""] - 3.3, level


def test_r91_only_a_raise_and_only_for_the_one_far_under():
    units = [{"line": i, "who": w, "start": 0.2 + 2 * i, "end": 1.7 + 2 * i, "words": [{"w": "so", "s": 0.2 + 2 * i, "e": 1.7 + 2 * i}]} for i, w in enumerate(("", "A", "B"))]
    y = np.zeros(6 * SR)
    for u, a in zip(units, (0.1, 0.09, 0.02)): i, j = int(u["start"] * SR), int(u["end"] * SR); y[i:j] = a * _b1_noise(j - i, 3)
    z = BR.no_voice_under(y, units, [{"say": "so"}] * 3, SR)
    assert np.array_equal(z[:int(3.9 * SR)], y[:int(3.9 * SR)]) and 9 < _b1_db(z[int(4.3 * SR):int(5.6 * SR)]) - _b1_db(y[int(4.3 * SR):int(5.6 * SR)]) < 12


def _b1_bed(monkeypatch, tmp_path, hit_at, mark="", alone=()):
    """A painted film of 30 lines of 4.4 s (words end 3.4 s into a line), the picture striking hit_at s into line 8, the music held at 0.1: (its level in dB at a second, that strike's second)."""
    from tests.test_k43b_31dec import _film
    from whatifs import score as SC, storysound as SS
    monkeypatch.setattr(SC, "on", lambda s, total: True)
    monkeypatch.setattr(SC, "wave", lambda script, clock, total, fid, blow=None: (np.full(int(total * SS._SR), 0.1), []))
    script, v, hits = _film(great=(8,), hit_at=hit_at, mark=mark)
    script["painted"]["shots"][8]["layers"].append({"piece": "hit", "t0": hit_at})
    if alone: v["clock"]["alone"] = [list(a) for a in alone]
    CF.bed(script, v["clock"], v["seconds"], "B1", str(tmp_path / "bed.wav"), SS._SR)
    y = sf.read(str(tmp_path / "bed.wav"))[0]
    return lambda t: 20 * np.log10(np.abs(y[int(t * SS._SR)]) / 0.1 + 1e-12), hits[8]


def test_r5_every_other_sound_is_gone_half_a_second_before_a_hit(monkeypatch, tmp_path):
    level, hit = _b1_bed(monkeypatch, tmp_path, 1.8)
    assert max(level(hit - d) for d in (0.48, 0.35, 0.2, 0.05)) < -50 and level(hit - 1.0) > -1


def test_r88_a_great_blow_stays_with_its_picture_and_the_silence_lies_before_it(monkeypatch, tmp_path):
    level, hit = _b1_bed(monkeypatch, tmp_path, 3.3, mark="climax")
    great = [b["t"] for b in SO.LAST["blows"] if b.get("great")]
    assert great and min(abs(t - hit) for t in great) <= 0.1, (great, hit)
    assert level(hit + .1) > -25      # and with the blow the bed is back
    assert SO.LAST["quiet_before"][0][0] in great


def _b1_sound(monkeypatch, setting, tmp_path, quiet_before=(), ring=False):
    """The film's real sound road over a made bed: words to 1.0 s and from 2.35 s, nothing in between; ring = a tone under all of it to the last sample. (the mix's samples, its rate)."""
    wd = str(tmp_path / "film"); os.makedirs(wd, exist_ok=True)
    for k in ("PHONE_BLOW_ON", "SOUND_NEW_ON"): setting(k, "FALSE")
    units = [{"line": i, "who": "", "start": a, "end": b, "text": "hello", "words": [{"w": "hello", "s": a, "e": b}]} for i, (a, b) in enumerate(((0.2, 1.0), (2.35, 3.2)))]
    x = np.zeros(4 * SR)
    for u in units: i, j = int(u["start"] * SR), int(u["end"] * SR); x[i:j] = 0.2 * _b1_noise(j - i, 5)
    sf.write(os.path.join(wd, "voice.wav"), x.astype(np.float32), SR)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=64x36:r=30", "-t", "4", "-c:v", "libx264", "-preset", "ultrafast", os.path.join(wd, "silent.mp4")], check=True, timeout=120)

    def bed(script, clock, total, fid, path, rate):
        SO.LAST.update(blows=[], quiet_before=list(quiet_before))
        t = np.arange(int(total * rate)) / rate
        sf.write(path, (0.05 * np.sin(2 * np.pi * 440 * t) if ring else np.zeros(len(t))).astype(np.float32), rate); return []
    monkeypatch.setattr(CF, "bed", bed); monkeypatch.setattr(CF, "papers", lambda: []); monkeypatch.setattr(SO, "lift", lambda path: None)
    rows = [{"line": i, "word": 0, "kind": "scene", "place": "forest", "set": ""} for i in range(2)]
    CF.sound({"id": "B1S"}, {"rows": rows, "lines": [{"say": "hello", "who": ""}] * 2, "plan": {"palette": "warm"}, "painted": {}}, {"seconds": 4.0, "clock": CF.clock_of(units), "units": units}, wd, reader=lambda _p: None)
    y, r = sf.read(os.path.join(wd, "mix.wav"), always_2d=True)
    return y.mean(1), r


def _b1_part(y, r, a, b): return _b1_db(y[int(a * r):int(b * r)])


def test_r97_a_silence_of_over_1_2_s_in_a_long_film_gets_its_place(monkeypatch, setting, tmp_path):
    y, r = _b1_sound(monkeypatch, setting, tmp_path)
    assert _b1_part(y, r, 1.3, 2.1) > -45, _b1_part(y, r, 1.3, 2.1)


def test_r5_the_silence_before_a_hit_is_not_filled_again(monkeypatch, setting, tmp_path):
    y, r = _b1_sound(monkeypatch, setting, tmp_path, quiet_before=[(2.3, 0.6)])
    assert _b1_part(y, r, 1.8, 2.25) < -55 and _b1_part(y, r, 1.2, 1.55) > -45


def test_r102_the_long_films_last_moment_goes_softly_out(monkeypatch, setting, tmp_path):
    y, r = _b1_sound(monkeypatch, setting, tmp_path, ring=True)
    before, last = _b1_part(y, r, 3.3, 3.5), _b1_part(y, r, 3.98, 4.0)
    assert last < before - 20 and _b1_part(y, r, 3.6, 3.7) > before - 6, (before, last)


def test_r79_no_music_where_a_moment_is_put_in_even_with_no_blow(monkeypatch, tmp_path):
    level, _hit = _b1_bed(monkeypatch, tmp_path, 1.8, alone=[[2, 12.2, 13.2]])      # a put-in moment far from the one hit
    assert max(level(t) for t in (12.3, 12.6, 13.0)) < -50 and level(11.9) > -1 and level(13.7) > -1


def test_r10_a_loop_mend_is_followed_by_another_loudness_measure(setting, tmp_path):
    from whatifs import scenecut as SC, shortab as AB
    setting("SHORT_LUFS", "-14"); setting("SHORT_TRUE_PEAK_DB", "-1")
    t = np.arange(4 * SR) / SR; x = np.sin(2 * np.pi * 440 * t) * np.where(t < 3.4, 0.004, 0.4)      # nearly all its loudness sits in the end the mend turns down
    wav, silent = str(tmp_path / "in.wav"), str(tmp_path / "silent.mp4"); sf.write(wav, x.astype(np.float32), SR)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=270x480:r=25:d=4", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", silent], check=True, timeout=120)
    out = SC.join(silent, wav, None, str(tmp_path / "out.mp4"), 4.0, loops=True)
    assert abs(AB.loudness(out)[0] + 14) <= 1.3, AB.loudness(out)


def test_r56_a_voice_far_off_its_speaker_is_named_in_the_log(monkeypatch, setting, tmp_path, capsys):
    monkeypatch.setenv("FAL_KEY", "dummy-offline")
    for k, v in (("VOICE_BREATH_ON", "TRUE"), ("TTS_CACHE_ON", "FALSE"), ("BUDGET_FLOOR_INR", "20000"), ("BUDGET_CEILING_INR", "20000"), ("DEEP_VOICE_ON", "FALSE"), ("SOUND_NEW_ON", "FALSE"), ("ONE_VOICE_ON", "TRUE")): setting(k, v)

    def one_stranger(wave, units, lines, sr):      # every line a hum at its speaker's pitch, the fourth an octave up
        out = np.array(wave)
        for u in units:
            i, j = int(u["start"] * sr), int(u["end"] * sr); f = 240 if u["line"] == 3 else 118 + u["line"]
            out[i:j] = sum(np.sin(2 * np.pi * f * k * np.arange(j - i) / sr) / k for k in range(1, 6)) * 0.1
        return out
    monkeypatch.setattr(BR, "one_voice", one_stranger)
    lines = [{"who": "", "say": f"The king had {n} nights left.", "place": "hall"} for n in ("six", "five", "four", "three", "two", "one")]
    CF.speak({"id": "B1R56", "title": "t", "plan": {}}, lines, str(tmp_path))
    said = [t for t in capsys.readouterr().out.splitlines() if "far off" in t]
    assert len(said) == 1 and "line 4 " in said[0], said


# ------------------------------------------------------------------ pictures and movement
import math, os

import cv2, numpy as np

from whatifs import ownmove as OM, paintfilm as PF, recipes as R, wholedraw as WD


def _b2_painting(d, name, heads, w=640, h=360):
    """A plain painting with round heads of ours: skin, two ink eyes. heads = [(x, y, r)], x and r in parts of the width."""
    im = np.zeros((h, w, 3), np.uint8); im[:] = (110, 80, 50)
    for hx, hy, hr in heads:
        x, y, r = int(hx * w), int(hy * h), int(hr * w); cv2.circle(im, (x, y), r, (170, 200, 240), -1, cv2.LINE_AA)
        for s in (-1, 1): cv2.ellipse(im, (x + int(s * r * .35), y), (max(2, int(r * .12)), max(3, int(r * .22))), 0, 0, 360, (5, 5, 5), -1, cv2.LINE_AA)
    path = os.path.join(str(d), name); cv2.imwrite(path, im); return path


def _b2_cut(plan, head):
    """The camera keys of a plan that cut this head."""
    x, y, r = head; h = {"at": [x, y], "r": r}; asp = 16 / 9
    return [(i, k) for i, s in enumerate(plan["shots"]) for k in s["cam"] if R._head_state(k[1], k[2], k[3], h, asp)[0] == "cut"]


def test_r34_a_look_that_names_no_head_still_cuts_no_face(tmp_path):
    head = (.13, .3, .09); _b2_painting(tmp_path, "edge.png", [head])
    for i, recipe in enumerate(("stare", "loneliness", "blow")):
        plan = OM.planned([{"key": f"s{i}", "first": str(tmp_path / "edge.png"), "secs": 4.0, "eye": {"ok": True, "heads": [], "recipe": recipe}}], str(tmp_path))[f"s{i}"]
        assert not _b2_cut(plan, head), (recipe, _b2_cut(plan, head))


def test_r34_the_barest_telling_cuts_no_face_either(tmp_path):
    head = (.13, .3, .09); pic = _b2_painting(tmp_path, "edge.png", [head]); out = str(tmp_path / "bare.mp4"); OM._bare(pic, 2.0, out, 320, 180)
    c = cv2.VideoCapture(out); n = 0
    while True:
        ok, f = c.read()
        if not ok: break
        n += 1; b, g, r = (f[..., i].astype(int) for i in range(3)); ys, xs = np.nonzero((r > 190) & (g > 150) & (b > 120) & (r - b > 35))
        assert len(xs) and xs.min() > 1 and ys.min() > 1, f"picture {n}: the head is cut by the edge"
    assert n > 20


def _b2_near(boxes):
    x = {"was": [], "cam": {"push": [1.03, 1.12], "at": [.5, .5]}, "layers": [{"film": {"pic": "a.mp4", "skip": 0.0, "speed": 1.0, "t0": 0.0, "own": True, "faces": [[k * .25, boxes] for k in range(21)]}}]}
    return PF._near_cut(x, 5.0, {"a.mp4": [[k * .25, .3, .4, .1] for k in range(21)]})


def test_r80_no_near_cut_whose_frame_goes_through_a_face():
    mine, other = [.23, .22, .37, .58], [.6, .3, .74, .66]
    assert _b2_near([mine]) is not None, "one face, whole in the near view"
    assert _b2_near([mine, [.85, .3, .97, .6]]) is not None, "a face wholly outside does not stop it"
    assert _b2_near([mine, other]) is None


def _b2_talking(r):
    head = {"who": "a", "at": [.5, .45], "r": r, "mouth": [.5, .45 + r, r * .25], "speaks": [[0.2, 2.8]]}
    return R.plan({"scene": "s1", "pic": "s1.png", "secs": 3.0}, {"id": "s1", "ok": True, "heads": [head], "recipe": "stare"})


def _b2_mouths(plan):
    return [a for s in plan["shots"] for a in s["acts"] if a["k"] == "flat" and a["w"][0] == "talk"]


def test_r3_the_mouth_of_a_large_face_is_not_bent():
    assert _b2_mouths(_b2_talking(.04)), "a small face talks"
    big = _b2_talking(.13)      # .46 of the picture's height before the camera comes nearer
    assert not _b2_mouths(big) and any(a["k"] == "turn" and a.get("head") for s in big["shots"] for a in s["acts"])


def test_r86_light_on_a_face_or_the_moon_and_on_water_stays_small():
    head = {"who": "a", "at": [.3, .55], "r": .09}; moon = [.8, .15, .08]; water = [.6, .85, .3, .12]
    places = R._clean_places({"heads": [head], "lights": [moon], "water": [water]})
    def glows(at):
        raw = [R._shot([R._cam_key(0.0, .5, .5, 1.0), R._cam_key(1.0, .5, .5, 1.05)], [], [R._fx_glow(at, .08, a=.6)], [], [], 0, None)]
        shots, _ = R._finalize_shots(raw, places, 3.0, None, "s1")
        return [f["a"] for s in shots for f in s["fx"] if f["k"] == "glow"]
    for at, most in ((head["at"], .12), (moon[:2], .12), (water[:2], .28)):
        assert glows(at) and max(glows(at)) <= most, (at, glows(at))
    assert max(glows([.6, .45])) == .6

ASP = 16 / 9


def _b2_shots(places, cam, acts=(), fx=()):
    raw = [R._shot([R._cam_key(0.0, *cam), R._cam_key(1.0, *cam)], list(acts), list(fx), [], [], 0, None)]
    return R._finalize_shots(raw, places, 3.0, None, "s1")[0]


def test_r47_a_near_view_keeps_the_hat_and_the_beard_in_the_frame():
    r, fy = .24, .45
    x = {"was": [], "cam": {"push": [1.03, 1.12], "at": [.5, .5]}, "layers": [{"film": {"pic": "a.mp4", "skip": 0.0, "speed": 1.0, "t0": 0.0}}]}
    got = PF._near_cut(x, 5.0, {"a.mp4": [[k * .25, .5, fy, r] for k in range(21)]})
    for _t, _x, y, z, _e in got[0]["cam"]["keys"][2:]:
        assert y - .5 / z <= fy - 1.45 * r and y + .5 / z >= fy + 1.45 * r, (y, z)


def test_r85_without_named_water_nothing_waves_and_a_head_in_the_water_stands_still():
    head = {"who": "a", "at": [.5, .68], "r": .06}
    plan = R.plan({"scene": "s1", "pic": "s1.png", "secs": 5.0}, {"id": "s1", "ok": True, "heads": [head], "recipe": "splash"})
    assert not [a for s in plan["shots"] for a in s["acts"] if a["k"] == "wave"]
    wet = R._living_acts(R._clean_places({"water": [[.5, .7, .45, .2]]}), None, include_heads=False)
    yy, xx = np.mgrid[0:90, 0:160].astype(np.float32); X, Y = xx / 160, yy / 160; A = 9 / 16; at = (int(.68 * A * 160), 80)
    gx, gy = WD.bend(X.copy(), Y.copy(), wet, .3, A, [(.5, .68, .06)])[:2]
    assert abs(float(gx[at] - X[at])) + abs(float(gy[at] - Y[at])) < 1e-6 and float(np.abs(gx - X).max()) > 1e-4, "the head stands, the water round it moves"


def test_r35_two_heads_that_nearly_touch_get_no_near_view():
    two = [{"at": [.44, .45], "r": .06, "child": False}, {"at": [.57, .45], "r": .06, "child": False}]
    assert R._child_adult_violation(R._cam_key(0, .5, .45, 1.6), two, ASP)
    assert not R._child_adult_violation(R._cam_key(0, .5, .45, 1.2), two, ASP)
    assert max(k[3] for s in _b2_shots(R._clean_places({"heads": two}), (.5, .45, 1.6)) for k in s["cam"]) <= 1.25


def _b2_hand(hand, head):
    places = R._clean_places({"heads": [{"who": "a", "at": head, "r": .08}], "hands": [hand], "does": [{"who": "a", "how": "raise", "hand": hand}]})
    return places, [a for a in R._body_acts(places, ASP, 1.0, 3.0, True, 1) if a["k"] == "pull" and not a.get("head")]


def test_r37_no_hand_is_pulled_when_it_lies_on_a_head():
    assert _b2_hand([.7, .7, .04], [.3, .35])[1], "a free hand is pulled"
    assert not _b2_hand([.37, .38, .04], [.3, .35])[1]


def test_r84_the_reach_of_a_hand_ends_before_the_next_outline():
    places = R._clean_places({"heads": [{"who": "a", "at": [.2, .3], "r": .08}], "hands": [[.6, .7, .05]], "lights": [[.72, .7, .04]], "does": [{"who": "a", "how": "raise", "hand": [.6, .7, .05]}]})
    acts = [a for a in R._body_acts(places, ASP, 1.0, 3.0, True, 1) if a["k"] == "pull" and not a.get("head")]
    assert acts and all(max(a["r"] if isinstance(a["r"], list) else [a["r"]]) <= .081 for a in acts), acts


def test_r96_what_the_edge_cuts_is_not_bent():
    cut = {"k": "pull", "at": [.02, .5], "r": [.1, .1], "d": [.02, 0], "w": ["swing", .4, 0]}; free = {**cut, "at": [.5, .5]}
    plan = {"shots": [{"cam": [[0, .5, .5, 1.0], [1, .5, .5, 1.1]], "acts": [cut, free]}], "heads": []}
    OM.steady(plan, [])
    assert plan["shots"][0]["acts"] == [free]


def test_r60_a_glow_in_the_eyes_stays_small():
    head = {"who": "a", "at": [.5, .45], "r": .1}
    glows = [f for s in _b2_shots(R._clean_places({"heads": [head]}), (.5, .45, 1.0), fx=[R._fx_glow(head["at"], .2, a=.6)]) for f in s["fx"] if f["k"] == "glow"]
    assert glows and all(f["r"] <= .031 for f in glows), glows


# ------------------------------------------------------------------ orders to the painter and the writer
from whatifs import comiccheck as CC, comicfilm as CF, flowplan as FP, governor as G, paintalive as PA, paintbuy as PB, setjudge as SJ, supervisor as SUP, telling as TL

_b3_PEOPLE = [{"name": "Ana", "called": "the round-headed tall woman in the blue coat", "look": "adult, slim, brown skin, black hair", "clothes": "a blue coat, grey trousers, black boots", "child": False}]


def _b3_sheet(first, flow="wide"):
    scene = {"n": 1, "place": "a harbour at dusk", "who": ["Ana"], "view": "whole bodies, from the front", "first": first, "lines": [1]}
    sheet = FP.scene_sheets([scene], _b3_PEOPLE)[0]
    return dict(sheet, id="flow_01") if flow == "wide" else FP.cast_sheets(FP.people_of(_b3_PEOPLE))[0]


def _b3_sent(sheet, tmp_path):
    """The words that really go to the painter for this sheet."""
    got = []

    def buy(kind, text, ep, path, refs=(), **kw):
        got.append((kind, text))
        with open(path, "wb") as f: f.write(b"x")
        return path

    PB.buy_sheet("B3P", dict(sheet, text=FP.order(sheet)), str(tmp_path / "w"), buy=buy, pays=lambda need: True, force=True)
    return got[0]


def test_r64_the_painter_is_told_what_shows_between_standing_legs(tmp_path):
    for flow in ("wide", "cast"):
        kind, text = _b3_sent(_b3_sheet("Ana stands on the pier.", flow), tmp_path / flow)
        assert "Where a standing person's legs are apart, the gap shows only the place behind." in text, flow
        from whatifs import samplekinds as SK
        assert len(text) <= SK.text_most(kind)


def test_r90_a_fall_a_blow_or_a_change_is_painted_while_it_happens(tmp_path):
    _kind, text = _b3_sent(_b3_sheet("Ana strikes the bell."), tmp_path)
    assert "A fall, a blow or a change that a field tells is painted while it happens, mid-way." in text


def test_r43_each_thing_is_its_owners_alone(tmp_path):
    _kind, text = _b3_sent(_b3_sheet("Ana holds up her hat."), tmp_path)
    assert "Each hat, crown and thing is its owner's alone." in text


def test_r101_the_skin_round_a_mouth_is_asked_clean(tmp_path):
    _kind, text = _b3_sent(_b3_sheet("Ana eats a bun."), tmp_path)
    assert "The skin round every mouth is clean and of one even colour." in text
    assert "red spot" not in text      # never named: a thing named is painted


def test_r48_a_fall_into_water_is_painted_at_the_splash(tmp_path):
    line = "A fall into water is painted at the splash, the whole body still seen."
    _kind, wet = _b3_sent(_b3_sheet("Ana falls backwards into the water."), tmp_path / "wet")
    _kind, dry = _b3_sent(_b3_sheet("Ana sits down on a bench."), tmp_path / "dry")
    assert line in wet and line not in dry


def test_r36_the_director_paints_a_scenes_first_line(monkeypatch):
    monkeypatch.setattr(PA, "own_only", lambda: True)      # as shipped: the longer order
    said = FP.asked()
    assert "Paint its first line: no later gift or turn." in said and len(said) <= 4900 and len(FP.ORDER) <= 4900


def test_r89_a_place_is_first_seen_wide_and_who_sat_still_sits():
    assert "Who sat or lay still does." in FP.asked()
    got = FP.sides([{"place": "the hall", "view": "close, from the left side"}, {"place": "the hall", "view": "close on her eyes, from the front"},
                    {"place": "the yard", "view": "wide, near the gate"}])
    assert got[0]["view"] == "whole bodies, filling the height, from the left side"
    assert got[1]["view"] == "close on her eyes, from the front" and got[2]["view"] == "wide, near the gate"


def test_r89_the_great_moments_near_picture_is_not_a_places_first_where_another_can_come():
    from whatifs import scenerules as SR
    scene = lambda n, place: {"n": n, "lines": [n], "place": place, "who": ["Ana"], "view": "whole bodies, from the front", "first": "Ana stands.", "goes": [{"at": 0.0, "does": "Ana turns."}], "hits": [], "t0": 4.0 * n - 4, "t1": 4.0 * n, "secs": 4.0}
    rows = [{"say": "One."}, {"say": "Two.", "climax": True}, {"say": "Three."}]
    made, _notes = SR.settle({"people": _b3_PEOPLE, "scenes": [scene(1, "the hall"), scene(2, "the hall"), scene(3, "the yard")]}, None, rows, None)
    assert made["scenes"][0]["view"].startswith("whole bodies") and made["scenes"][1]["view"].startswith("from the knees up, close")


def test_r100_the_scene_after_a_strike_keeps_its_own_painting():
    scenes = [{"n": k + 1, "place": "hill", "t0": 40.0 + 4 * k, "lines": [k + 1]} for k in range(6)]
    rows = [{"say": "x", **({"strike": True} if k == 2 else {})} for k in range(6)]
    assert 4 not in [s["n"] for s in FP.painted_ones(scenes, 4)]      # without the strike this one would do without
    got = [s["n"] for s in FP.painted_ones(scenes, 4, rows)]
    assert 4 in got and len(got) == 4      # as many paintings as before


def test_r50_the_reader_of_all_scenes_asks_for_a_named_mark(setting):
    setting("SCENE_RULES_ON", "TRUE")
    assert "done or happens, or a mark or thing they name on somebody" in SUP.order()


def test_r87_the_writer_is_told_a_joke_comes_twice_at_most(monkeypatch):
    seen = []
    monkeypatch.setattr(TL, "_ask", lambda purse, ask, step, system, prompt, read: seen.append(system) or "")
    TL.anew({"title": "What if your chair could talk?"}, "a story", "shorter", None, None)
    assert "A joke of one kind comes at most twice." in seen[0]
    assert len(TL.law()) + len(TL.TELL) <= 2630


def test_r41_after_mends_the_viewer_is_asked_about_the_moments_he_named(tmp_path, monkeypatch):
    path = tmp_path / "film.mp4"; path.write_bytes(b"the mended film")
    asked = []
    monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 10_000.0)
    monkeypatch.setattr(CC, "viewer_inr", lambda seconds: 1.0)
    monkeypatch.setattr(SJ, "copy_of", lambda pieces, out: out)
    monkeypatch.setattr(CC, "_watch", lambda film, question, seconds, fid: asked.append(question) or {"about": "a woman", "leave": [], "lost": [], "viral": "yes"})
    for name, value in (("_fits", True), ("_pays", None), ("_keep", None)): monkeypatch.setattr(CF, name, lambda *a, _v=value, **k: _v)
    before = {"about": "a woman", "viral": False, "thing": "the bell never rings", "moments": [{"second": 3.0, "kind": "picture", "wrong": "two heads", "instead": "one head"}]}
    p = {"id": "B3V", "viewer_mend": True, "viewer_said": {"digest": "the film before", "said": before}}
    CF._one_viewer(p, {}, {"path": str(path)}, {"seconds": 10.0})
    assert len(asked) == 1 and "two heads (should be: one head)" in asked[0] and "the bell never rings" in asked[0]


# ------------------------------------------------------------------ letters, covers and ends
import copy, re, subprocess

import numpy as np
import pytest
import soundfile as sf
from PIL import Image, ImageChops
from whatifs import comiccheck as CC, filefix as FIX, filmteaser as FT, paintfilm as PF, render as RN, scenecut as SC, shortab as AB

_B4_TITLE = "The Man Who Sold the Whole Sea to a Very Old Cat"


def _b4_segs(to, fps=30):
    return [{"from": 0, "to": round(to * fps), "shot_from": 0, "fps": fps, "frames": round(to * fps), "shot": 0, "plan": {"layers": [], "secs": to}}]


def _b4_said(who, text, at):
    ws = [{"w": w, "s": at + i * .3, "e": at + i * .3 + .28} for i, w in enumerate(text.split())]
    return {"who": who, "text": text, "start": at, "end": ws[-1]["e"], "words": ws}


def _b4_unit(who, text, at):
    return {"line": int(at), "who": who, "text": text, "start": at, "end": at + 1.0, "words": []}


def test_r77_a_long_end_line_stands_long_enough_and_the_last_picture_is_longer(setting):
    setting("SMALL_WRITING_ON", "TRUE"); setting("WHO_ASKED_ON", "TRUE")
    script = {"paper": {"sub_ask": "Subscribe before the sea wakes", "next_film": _B4_TITLE}, "plan": {"asked_by": "Sam"}, "painted": {"plans": [{}]}}
    to = PF.lives_on(script, {"clock": {"words": [{"w": "x", "t0": 0.0, "t1": 20.0}]}})
    marks = PF._sub_ask(_b4_segs(to), script)[0]["plan"]["letters"]
    ask, nxt, card = [[m for m in marks if m.get(k)] for k in ("ask", "next")] + [[m for m in marks if "IDEA" in m["text"]]]
    for a, b, words in ((ask[0]["t0"], ask[0]["t1"], ask[0]["text"]), (nxt[0]["t0"], to, nxt[0]["text"]), (card[0]["t0"], card[0]["t1"], card[0]["text"])):
        assert b - a >= max(1.5, .25 * len(words.split())) - .05, words
    assert to > 26.0 and card[0]["t0"] >= 20.0 - .05


def test_r24_the_long_films_end_letters_leave_the_face(setting):
    setting("SMALL_WRITING_ON", "TRUE")
    painted = {"plans": [{}], "tail_to": 30.0, "shots": [{"layers": [{"place": "p"}]}], "fields": {"p": {"faces": [[.5, .84, .08]]}}}
    marks = PF._sub_ask(_b4_segs(30.0), {"paper": {"sub_ask": "Subscribe before the sea wakes"}, "painted": painted})[0]["plan"]["letters"]
    for m in marks:
        (x0, y0), (x1, y1) = m["quad"][0], m["quad"][2]
        assert not (x0 < .55 and .45 < x1 and y0 < .94 and .775 < y1), m["quad"]


def test_r24_the_shorts_end_words_leave_the_eyes(tmp_path):
    eye = [300, 1150, 780, 1300]
    path = SC.captions([], str(tmp_path / "a.ass"), small=[(30.0, 34.0, "{\\fs96\\b1}WHO PAYS?", 540, 1285, 2)], eyes=[(31.0, eye)])
    y = int(re.search(r"\\an2\\pos\(540,(\d+)\)", open(path, encoding="utf-8").read())[1])
    assert y <= eye[1], y


def test_r93_the_cover_takes_a_longer_line_or_one_sentence_of_it():
    end = _b4_unit("other", "Bye.", 5.0)
    assert SC.spoken_cover([_b4_unit("hero", "The door will not open today.", 0.0), end], hero=("hero",)) == "The door will not open today."
    assert SC.spoken_cover([_b4_unit("hero", "Nobody listened to him at all that day. The sea is gone.", 0.0), end], hero=("hero",)) == "The sea is gone."


def test_r93_the_covers_line_stands_clear_of_the_whole_face(tmp_path):
    frame, out = str(tmp_path / "f.png"), str(tmp_path / "c.jpg"); Image.new("RGB", (1080, 1920), (40, 80, 110)).save(frame)
    said = [_b4_unit("hero", "Could you not?", 0.0), _b4_unit("other", "He stood in the doorway holding the old brass key.", 2.0)]
    SC.cover(frame, "What if a key fell?", out, said=said, hero=("hero",), eyes=[[300, 900, 780, 1050]])
    im = Image.open(out).convert("RGB")
    box = ImageChops.difference(im, Image.new("RGB", im.size, im.getpixel((5, 5)))).convert("L").point(lambda v: 255 if v > 40 else 0).getbbox()
    face = (300, 900, 780, 1350)      # brows to chin
    assert box and not (box[0] < face[2] and face[0] < box[2] and box[1] < face[3] and face[1] < box[3]), box


def test_r76_the_follow_ask_is_the_storys_own(setting):
    from tests.test_filmteaser_1jan import LID, NOW, SAYS, film, short
    for k, v in (("SCENE_TEASER_ON", "TRUE"), ("SCENE_TEASER_S", "4"), ("META_ON", "FALSE"), ("RELATED_LINK_SURE", "FALSE")): setting(k, v)
    script, voice = film(says=SAYS); script["paper"]["sub_ask"] = "Subscribe, or the kettle tells him"; p = short()
    FT.plan(LID, {"made": []}, p, {"id": LID, "title": "What if your kettle could fly?", "yt_id": "v"}, script, voice, "/x", 27.6, now=NOW, keep=lambda: None,
            ask=lambda *a: {"pick": 0, "line": "", "then": "The cat pours tea."}, moves=lambda *a: 9.0, status="public")
    words = lambda s: " ".join(re.sub(r"\{[^}]*\}", "", s).replace("\\N", " ").split())
    assert words(FT.small(p)[0][2]) == "SUBSCRIBE, OR THE KETTLE TELLS HIM THE CAT POURS TEA."
    assert words(FT.ending(dict(p["tease"], end="follow"))[0]) == "FOLLOW, OR THE KETTLE TELLS HIM THE CAT POURS TEA."


def test_r25_the_caption_file_names_the_hero_after_another_speaker():
    got = RN.captions({"units": [_b4_said("Mina", "Who took it?", 0.0), _b4_said("hero", "I did not.", 3.0), _b4_said("hero", "Ask the cat.", 6.0), _b4_said("", "He left.", 9.0), _b4_said("hero", "Come back.", 12.0)]})
    assert [t for _a, _b, t in got] == ["MINA: Who took it?", "YOU: I did not.", "Ask the cat.", "He left.", "Come back."]


def test_r31_a_caption_never_ends_on_his_her_or_its():
    for small in ("his", "her", "its"):
        ws = [{"w": w, "s": i * .3, "e": i * .3 + .25} for i, w in enumerate(f"big dogs ran {small} mill down.".split())]
        groups = AB._sentence_groups(ws, 2)
        assert not [g for g in groups[:-1] if g[-1]["w"] == small], [[x["w"] for x in g] for g in groups]


def test_r21_the_black_strip_is_gone_before_the_teaser_is_added(setting, monkeypatch, tmp_path):
    from tests.test_sceneshort_27dec import _rich_film
    setting("PAINTED_ON", "TRUE")
    script, voice = _rich_film(); script["painted"] = {"plans": [{}]}
    p = dict(SC.pick_scenes(script, voice, n=1, learned=[])[0], ep="SHB4")
    silent = str(tmp_path / "silent.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0x808080:s=320x568:r=10,drawbox=x=312:y=0:w=8:h=568:color=black:t=fill", "-t", "2", "-pix_fmt", "yuv420p", silent], check=True)
    assert FIX.strips(silent)[2] >= 8
    seen = []
    class Stop(Exception): pass
    def add(lid, st, p, long_, script, voice, wd, src, silent, *a, **k): seen.append(FIX.strips(silent)); raise Stop
    monkeypatch.setattr(SC.SF, "_back", lambda *a, **k: {}); monkeypatch.setattr(SC, "cut_sound", lambda src, parts, out, **k: out); monkeypatch.setattr(FT, "add", add)
    with pytest.raises(Stop): SC._finish("L", {}, p, {"title": "t"}, script, voice, str(tmp_path), str(tmp_path), silent, None)
    assert seen == [(0, 0, 0, 0)]


def test_r78_a_gap_filled_where_letters_stand_is_logged(monkeypatch, tmp_path):
    sr = 16000; tone = .2 * np.sin(2 * np.pi * 300 * np.arange(2 * sr) / sr); path = str(tmp_path / "a.wav")
    said = []; monkeypatch.setattr(CC, "log", lambda msg, *a, **k: said.append(msg))
    for words, want in (("THE END", True), ("", False)):
        said.clear(); sf.write(path, np.concatenate([tone, np.zeros(3 * sr), tone]), sr)
        assert CC.fill_holes(path, {}, {}, rows=[{"kind": "scene", "place": "kitchen", "words": words}], spans=[(0, 175)], least_s=1.0)
        assert any("letters stand" in m for m in said) is want, said
