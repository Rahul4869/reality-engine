"""What film one's desk and the owner asked of our own movement on 1 January 2027: mouths by the real voice, no rocking heads, weather and light in every shot, a second pose at the beat of the deed, no half-empty picture, never the same look twice."""

import numpy as np

from whatifs import ownfilm as OF, ownmove as OM, recipes as R

WORDS = [{"w": w, "t": t, "e": t + .3, "who": "A" if t < 2 else ""} for w, t in (("come", .2), ("here", .6), ("now", 1.2), ("and", 2.2), ("it", 2.6), ("falls", 3.1), ("down", 3.6))]


def eye(**k):
    return {"id": "s1", "ok": True, "fault": "", "heads": [{"who": "A", "at": [.3, .35], "r": .07, "mouth": [.31, .41, .015]}, {"who": "B", "at": [.72, .42], "r": .06, "mouth": None}], "hands": [], "does": [{"who": "B", "how": "raise", "hand": [.66, .6, .04], "joint": [.7, .7]}],
            "hangs": [], "floats": [], "water": [], "lights": [[.9, .15, .06]], "recipe": "impact", "second": "two_talk", "land": "falls", "speaks": [{"who": "A", "at": [[.2, 1.5]]}], **k}


def scene(**k): return {"scene": "s1", "secs": 5.0, "tall": False, "words": WORDS, **k}


def test_a_mouth_goes_by_the_loudness_of_the_real_voice():
    from whatifs import wholedraw as WD
    rate = 24000; t = np.arange(rate * 5) / rate; x = np.sin(2 * np.pi * 200 * t) * ((t > .2) & (t < .7) | (t > 1.1) & (t < 1.5)); voice = OM.loud(x, rate, 0.0, 5.0)
    assert len(voice) >= 120 and voice[8] >= "7" and voice[21] == "0" and voice[30] >= "7"
    p = R.plan(scene(voice=voice), eye()); acts = [(s["at"], a) for s in p["shots"] for a in s["acts"] if a["k"] == "flat"]; assert acts and all(a["w"][0] == "said" for _t, a in acts)
    at, a = acts[0]; k = lambda sec: WD.k_of(a["w"], sec - at); assert k(.35) < 0 < .9 < k(.88)      # wide open on the word, shut between two words
    assert all(a["w"][0] == "talk" for s in R.plan(scene(), eye())["shots"] for a in s["acts"] if a["k"] == "flat")      # no voice at hand: by beats, as before


def test_a_head_moves_for_a_reason_or_stays():
    for name in R.RECIPES:
        for n in range(2):
            p = R.plan(scene(variant=n), eye(recipe=name, second=name)); S = p["shots"]
            for i, s in enumerate(S):
                end = S[i + 1]["at"] if i + 1 < len(S) else p["secs"]; speaks = s["at"] < 1.5; lands = s["at"] <= 3.1 < end
                turns = [a for a in s["acts"] if a.get("head") and a["k"] == "turn" and a["core"] == .62]
                assert not [a for a in turns if a["w"][0] == "swing"], (name, "a head rocks to and fro")
                assert len(turns) <= speaks + lands, (name, i, len(turns))


def test_every_shot_has_weather_gloss_and_a_camera_that_is_on_its_way():
    p = R.plan(scene(), eye(air="rain"))
    for s in p["shots"]:
        k = [f["k"] for f in s["fx"]]; assert k[0] == "gloss" and "rain" in k
    assert R.plan(scene(), eye())["shots"][0]["fx"][-1]["k"] in ("fall", "rain", "dark", "glow", "burst", "ring", "flash")
    assert all(f["k"] != "fall" or f["n"] for s in R.plan(scene(), eye(air="none"))["shots"] for f in s["fx"])


def test_gloss_lights_the_lamp_and_not_the_face():
    from whatifs import wholedraw as WD
    import cv2, os, tempfile
    d = tempfile.mkdtemp(); im = np.full((270, 480, 3), 60, np.uint8); cv2.circle(im, (140, 95), 30, (200, 225, 250), -1); cv2.circle(im, (400, 60), 20, (200, 235, 255), -1); cv2.imwrite(os.path.join(d, "a.png"), im)
    D = WD.Drawing(d, "a.png", [(140 / 480, 95 / 270, .065)], 480, 270, 24, d); v = {"cx": .5, "cy": .5 * 270 / 480, "z": 1.0, "r": 0.0}
    o = D.lit(im.copy(), [{"k": "gloss", "a": .5, "full": 0}], v, 1.0, 24).astype(int); near = lambda x, y: o[y, x].sum() - im[y, x].astype(int).sum()
    assert near(400, 88) > 12 and near(400, 88) > 3 * max(1, near(140, 133)) and near(140, 95) <= 30


def test_whoever_the_words_are_about_is_looked_at():
    heads = R._clean_places({"heads": eye()["heads"]})["heads"]; heads[1]["told"] = [[2.0, 5.0]]
    assert R._told(heads, 2.0, 3.0)["who"] == "B" and R._told(heads, 0.0, 1.9) is None


def test_the_second_pose_meets_the_first_at_the_beat_and_from_the_same_place(tmp_path):
    import cv2
    im = cv2.resize(np.random.default_rng(1).integers(0, 255, (27, 48, 3), np.uint8), (1672, 941), interpolation=cv2.INTER_CUBIC); a, b = str(tmp_path / "a.png"), str(tmp_path / "b.png"); cv2.imwrite(a, im); cv2.imwrite(b, im[:, ::-1])
    j = {"key": "v1", "first": a, "secs": 5.0, "tall": False, "scene": {"words": WORDS, "hits": []}}; two = OF._poses(j, eye(), b, eye())
    assert [q["key"] for q in two] == ["v1a", "v1b"] and two[0]["secs"] == two[1]["from"] and abs(two[0]["secs"] - 3.1) < .03 and abs(sum(q["secs"] for q in two) - 5) < 1e-3
    assert two[0]["eye"]["speaks"] and not two[1]["eye"]["speaks"]      # the line of the first half moves no mouth in the second
    for q in two: q["eye"]["id"] = q["key"]
    plans = OM.planned(two, str(tmp_path / "w")) if (tmp_path / "w").mkdir() is None else {}; end, start = plans["v1a"]["shots"][-1]["cam"][-1], plans["v1b"]["shots"][0]["cam"][0]
    assert plans["v1b"]["same_view"] and end[1:4] == start[1:4] and not any(h[0] <= OM.HARD_S for h in plans["v1b"]["shots"][0]["hits"])      # a straight cut: no shake


def test_a_second_pose_that_does_not_fit_is_left_out():
    a, b = eye(), eye(same=True); assert OF._fits(a, b)
    assert not OF._fits(a, eye()) and not OF._fits(a, {**b, "ok": False}) and not OF._fits(a, {**b, "heads": b["heads"][:1]})
    assert not OF._fits(a, {**b, "heads": [{**b["heads"][0], "r": .15}, b["heads"][1]]}) and not OF._fits(None, b)
    J = [{"key": str(n)} for n in range(7)]; lot = OF._paired(J, {k: {"key": k + "t"} for k in "135"}, 5); pos = {q["key"]: i for i, q in enumerate(lot)}
    assert all(pos[k + "t"] == pos[k] + 1 and pos[k] // 5 == pos[k + "t"] // 5 for k in "135") and len(lot) == 10


def test_the_finished_film_says_how_much_it_moves_and_is_never_held_for_it(tmp_path):
    import cv2, inspect
    from whatifs import comiccheck as CC
    base = cv2.resize(np.random.default_rng(3).integers(0, 255, (18, 40, 3), np.uint8), (640, 288), interpolation=cv2.INTER_CUBIC); f = str(tmp_path / "f.mp4"); w = cv2.VideoWriter(f, cv2.VideoWriter_fourcc(*"mp4v"), 24, (480, 270))
    for n in range(24 * 9): k = min(n, 72) * 2; w.write(base[9:279, k:k + 480])
    w.release(); got = CC.liveliness(f); assert got["quiet"] == [[3, 6]] and got["movement_low"] < 1
    code = inspect.getsource(CC.code_faults); at = code.index("liveliness(path)"); assert "add(" not in code[at:code.index("lack_faults(rec)", at)]      # a note, no fault


def test_a_fast_move_is_no_jump_and_one_torn_step_is(tmp_path, monkeypatch):
    rs = np.random.default_rng(5); f = tmp_path / "c.mp4"; f.write_bytes(b"x"); walk = lambda steps: [np.full((90, 160), v, np.float32) + rs.normal(0, .2, (90, 160)).astype(np.float32) for v in np.cumsum([60] + steps)]
    plan = {"secs": 1.0, "shots": [{"at": 0.0, "hits": [], "cam": []}]}; big = OM.JUMP * 1.3
    monkeypatch.setattr(OM, "_little", lambda _p: (walk([1] * 9 + [big] * 5 + [1] * 10), 24)); assert OM.check(str(f), plan) != "it jumps"
    monkeypatch.setattr(OM, "_little", lambda _p: (walk([1] * 11 + [big] + [1] * 12), 24)); assert OM.check(str(f), plan) == "it jumps"


def test_on_the_phone_no_cut_shows_the_same_view_again():
    near = {"heads": [{"who": "A", "at": [.45, .4], "r": .3, "mouth": None}], "does": [], "lights": [], "speaks": []}
    for name in R.RECIPES:
        p = R.plan({"scene": "s1", "secs": 2.4, "tall": True, "words": []}, {**eye(recipe=name, second=name, land=""), **near}); S = p["shots"]
        assert all(R._differs(a["cam"][-1], b["cam"][0]) for a, b in zip(S, S[1:])), name
    assert len(R.plan(scene(), eye())["shots"]) > 1


def test_a_ring_opens_round_a_face_and_never_over_it():
    p = R.plan(scene(), eye(recipe="power_grows", second="power_grows")); rings = [f for s in p["shots"] for f in s["fx"] if f["k"] == "ring"]
    assert rings
    for f in rings:
        for h in p["heads"]:
            if np.hypot(h["at"][0] - f["at"][0], (h["at"][1] - f["at"][1]) * 9 / 16) < h["r"]: assert f["r0"] >= 1.1 * h["r"]


def test_the_camera_is_on_its_way_and_never_too_fast_to_read():
    heads = [{"who": "A", "at": [.3, .5], "r": .05, "mouth": None}]; shot = lambda at, a, b: {"at": at, "cam": [[0.0, *a, 0.0, "io"], [1.0, *b, 0.0, "lin"]], "fx": [], "acts": []}; near = lambda s: np.log(s["cam"][1][3] / s["cam"][0][3])
    S = [shot(0.0, (.5, .5, 1.0), (.5, .5, 1.0)), shot(1.5, (.35, .5, 1.8), (.35, .5, 1.8))]; R._going(S, 3.0, {"heads": heads}, 16 / 9, 2.9, False)
    for s in S: assert abs(near(s)) > .1 or abs(s["cam"][1][1] - s["cam"][0][1]) > .05
    F = [shot(0.0, (.5, .5, 2.6), (.5, .5, 1.0))]; R._going(F, .9, {"heads": []}, 16 / 9, 2.9, False); assert abs(near(F[0])) < .33
    for s in S:
        for k in s["cam"]: assert not R._cut_heads_count(k, heads, 16 / 9)


def test_no_crowd_stands_there_without_its_faces():
    crowd = [.17, .19, .34, .13]; low = [0, .335, .47, 2.0, 0, "io"]
    assert R._faceless(low, crowd) > .4 and not R._faceless([0, .5, .5, 1.0, 0, "io"], crowd) and not R._faceless([0, .7, .6, 2.9, 0, "io"], crowd) and not R._faceless(low, None)
    item = R._clean_item({"id": "a", "ok": True, "heads": [], "recipe": "stare", "crowd": crowd}, {"scene": "a"}); assert item["crowd"] == crowd
    assert "crowd" not in R._clean_item({"id": "a", "ok": True, "heads": [], "recipe": "stare", "crowd": None}, {"scene": "a"})
    worst = lambda c: max(R._faceless(k, crowd) for s in R.plan(scene(), eye(recipe="blow", second="blow", **({"crowd": c} if c else {})))["shots"] for k in (s["cam"][0], s["cam"][-1])); assert worst(crowd) <= worst(None)


def test_a_mouth_painted_shut_opens_when_its_man_speaks():
    from whatifs import wholedraw as WD
    assert '\\"lips\\"' in R.ORDER or '"lips"' in R.ORDER      # the reader is asked for it in the same look
    shut = [{"who": "A", "at": [.3, .35], "r": .07, "mouth": None, "lips": [.31, .41, .012]}]
    item = R._clean_item({"id": "s1", "ok": True, "heads": shut, "recipe": "stare"}, {"scene": "s1"}); assert item["heads"][0]["lips"] == [.31, .41, .012]
    for h in ({"mouth": [.31, .41, .015]}, {"lips": [.8, .9, .012]}): assert not R._clean_item({"id": "s1", "ok": True, "heads": [{**shut[0], **h}], "recipe": "stare"}, {"scene": "s1"})["heads"][0].get("lips")      # open already, or not on this face
    said = [(s["at"] + q["w"][1], s["at"] + q["w"][2]) for s in R.plan(scene(), eye(heads=shut))["shots"] for q in s.get("say", [])]
    assert said and min(a for a, _b in said) >= .19 and max(b for _a, b in said) <= 1.51
    assert not [1 for s in R.plan(scene(), eye())["shots"] if s.get("say")]                     # a mouth painted open is pressed shut and opened, as before
    assert WD.open_of(["said", 0.0, 1.0, "9" * 25], .5) == 1 and WD.open_of(["said", 0.0, 1.0, "0" * 25], .5) < .05 and WD.open_of(["said", 0.0, 1.0, "9" * 25], 1.2) == 0
    im = np.full((450, 800, 3), 180, np.uint8); y0, y1, x0, x1, was = WD.said_open(im, 450 / 800, [.31, .41, .012], 1.0); assert im[int(.41 * 450) - 2, int(.31 * 800)].max() < 60 and (im != 180).any(axis=2).sum() < 1500
    im[y0:y1, x0:x1] = was; assert (im == 180).all()                                            # the painting itself is never spoiled


def test_no_strange_hand_hangs_in_from_the_edge():
    heads = [{"who": "A", "at": [.43, .475], "r": .046, "mouth": None}, {"who": "B", "at": [.71, .58], "r": .044, "mouth": None}]; does = [{"who": "A", "how": "raise", "hand": [.54, .655, .032], "joint": [.44, .6]}]
    P = R._clean_places({"heads": heads, "does": does}); near = lambda x, z=2.8: [[0, x, .58, z, 0, "io"], [1, x, .58, z, 0, "io"]]
    assert R._stray(near(.71), P, 16 / 9) == 1 and R._stray(near(.78), P, 16 / 9) == 0 and R._stray(near(.57, 1.5), P, 16 / 9) == 0      # aside, or so wide that its man is there
    giant = R._clean_places({"heads": [{**heads[0], "r": .09}, heads[1]], "does": does}); assert R._stray(near(.71), giant, 16 / 9) == 0      # the hand of a giant is a threat
    for name in R.RECIPES:
        for tall in (False, True):
            p = R.plan(scene(tall=tall), eye(heads=heads, does=does, lights=[], recipe=name, second=name, speaks=[])); S = p["shots"]
            bad = [i for i, s in enumerate(S) if R._stray(s["cam"], P, 9 / 16 if tall else 16 / 9) and (S[i + 1]["at"] if i + 1 < len(S) else 5) - s["at"] > .5]; assert not bad, (name, tall, bad)


def test_no_painting_stands_longer_than_four_seconds_without_something_new():
    words = [{"w": w, "t": t, "e": t + .3, "who": ""} for w, t in (("it", .2), ("hangs", 4.0), ("there", 8.0))]
    for great in (None, {"at": [.5, .12, .4, .2], "goes": "presses", "word": ""}):
        for air in ("rain", "dust"):
            for tall in (False, True):
                p = R.plan({"scene": "s1", "secs": 9.0, "tall": tall, "words": words}, eye(recipe="quiet_talk", second="stare", land="", speaks=[], air=air, **({"great": great} if great else {})))
                assert p["stands"] <= (R.HOLD_MOST_TALL if tall else R.HOLD_MOST) + .35, (great, air, tall, p["stands"]); assert any(s.get("event") for s in p["shots"])
                T = [*R._news(p["shots"], {"heads": []}, True), 9.0]; assert max(b - a for a, b in zip(T, T[1:])) <= (R.HAPPENS_TALL if tall else R.HAPPENS) + .35      # something moves somebody or the light: a new view alone is a still being zoomed
                for q in p["shots"]:
                    for g in q["fx"]:
                        if g["k"] == "glow" and q.get("event") and g["t0"] in q["event"]: assert g["a"] <= .12 and all(np.hypot(h["at"][0] - g["at"][0], h["at"][1] - g["at"][1]) > h["r"] for h in p["heads"])
                if great and not tall: assert [a for s in p["shots"] for a in s["acts"] if a.get("great")]      # the great thing itself comes nearer
    assert "stands" in R.plan(scene(), eye()) and R._clean_great({"at": [.5, .1, .4, .2], "goes": "flies"})["goes"] == "stays" and R._clean_great({"at": [.5, .1]}) is None


def test_no_second_head_stands_at_the_edge_of_the_painting():
    from whatifs import wholedraw as WD
    A = 9 / 16; gy, gx = np.mgrid[0:90, 0:160].astype(np.float32); gx, gy = (gx + .5) / 160, (gy + .5) / 160; head = (.3, .245, .125)
    down = [{"k": "pull", "at": [.3, .245], "r": [.3, .3], "core": .6, "d": [0, .12], "w": ["on"]}]
    for heads, most in (([head], .021), ([(.3, .2, .125)], .005)):      # a face near the edge, and one that touches it
        bx, by = WD.bend(gx, gy, down, 0, A, heads); assert by.min() < -.05 * A      # so far it would have opened
        x, y = WD.inside(gx, gy, bx, by, A, heads); assert y.min() >= 0 and x.min() >= 0
        moved = gy - y; assert 0 < moved.max() <= most * A + .01 and ((by < 0).sum() > 3 * (y <= 0).sum() or most < .01)
    bx, by = WD.bend(gx, gy, [{**down[0], "d": [0, .01]}], 0, A, [head]); x, y = WD.inside(gx, gy, bx, by, A, [head]); assert abs(y - np.clip(by, 0, A)).max() < 1e-6      # a small movement is left as it is
    from pathlib import Path
    assert "BORDER_REFLECT" not in Path(WD.__file__).read_text(encoding="utf-8")


def test_a_crown_the_painting_holds_is_not_cut_where_the_camera_rests():
    for top, n in ((.1, 0), (0.0, 1)):
        h = [{"who": "K", "at": [.5, .36 if not n else .24], "r": .09, "top": top, "mouth": None}]
        for name in ("begging", "grief", "stare", "towering", "quiet_talk"):
            p = R.plan(scene(secs=3.0), eye(heads=h, does=[], lights=[], recipe=name, second=name, speaks=[], land="")); S = p["shots"][-1]; k = S["cam"][-1]
            assert k[2] - .5 / k[3] <= top + .002, (name, top, k)
            if n: assert S["par"] < .02      # at the painting's own edge the depth takes nothing away above
    assert "top" not in R._norm_head({"who": "K", "at": [.5, .3], "r": .09, "top": .6})


def test_robes_without_faces_over_somebody_are_looked_under():
    crowd = [.17, .19, .34, .13]; assert R._faceless([0, .34, .47, 2.9, 0, "io"], crowd) > 1.5 * R._faceless([0, .34, .56, 2.9, 0, "io"], crowd) > 0
