"""What ten scenes drawn beside film one showed on 1 January 2027, each as a rule of the recipes (whatifs/recipes.py). No network, no picture; everybody here is invented."""
import pytest

from whatifs import recipes as RC

MAN, GIRL = {"who": "Nora", "at": [.3, .35], "r": .06, "mouth": [.31, .4, .012]}, {"who": "Ada", "at": [.72, .4], "r": .05, "mouth": [.71, .44, .01]}
WORDS = [{"w": "One", "t": .3}, {"w": "deed", "t": 2.5}, {"w": "late", "t": 4.0}]


def told(recipe, variant=0, heads=(MAN, GIRL), land="deed", secs=5.0, **more):
    return RC.plan({"scene": "s1", "pic": "a.png", "secs": secs, "words": WORDS, "pic_w": 3344, "variant": variant}, {"ok": True, "heads": [dict(h) for h in heads], "recipe": recipe, "second": "stare", "land": land, **more})


def sees(shot, h, last=True): k = shot["cam"][-1 if last else 0]; return RC._head_state(k[1], k[2], k[3], h, RC.WIDE_ASP)[0]


def test_a_near_shot_is_as_near_as_its_own_head_asks():
    small, big = [max(k[3] for s in told("stare", heads=[{**MAN, "r": r}])["shots"] for k in s["cam"]) for r in (.05, .13)]; assert small > 2.2 > 1.9 > big


@pytest.mark.parametrize("recipe", sorted(RC.RECIPES))
@pytest.mark.parametrize("variant", [0, 1])
def test_nobody_stands_headless_where_a_shot_begins_or_ends_and_no_scene_opens_on_a_post(recipe, variant):
    S = told(recipe, variant, hands=[[.3, .62, .04]], lights=[[.9, .8, .05]])["shots"]; heads = [{**h, "child": False} for h in (MAN, GIRL)]
    hand = lambda k: k[3] >= 1.85 and RC._in_view(k, [.3, .62], .03, RC.WIDE_ASP)      # the acting hand itself from near is no headless man
    assert not any(RC._headless(k, heads, RC.WIDE_ASP) and not hand(k) for s in S for k in (s["cam"][0], s["cam"][-1])) and any(sees(S[0], h, last) == "whole" for h in heads for last in (False, True))


def test_whoever_speaks_is_looked_at():
    near = lambda **k: [s for s in told("begging", **k)["shots"] if s["at"] >= 2.4 and s["cam"][0][3] >= 1.35][0]
    assert sees(near(), MAN, False) == "whole" and sees(near(speaks=[{"who": "Ada", "at": [[2.5, 4.9]]}]), GIRL, False) == "whole" and sees(near(speaks=[{"who": "Ada", "at": [[2.5, 4.9]]}]), MAN, False) == "out"


def test_the_deeds_own_shot_begins_on_its_word_and_a_quiet_word_has_no_ring_no_blow():
    p = told("blow", 1); s = max((s for s in p["shots"] if s["at"] <= 2.5), key=lambda s: s["at"]); assert p["marks"] == [{"t": 2.5, "kind": "blow"}] and 0 <= 2.5 - s["at"] <= 2 / 24 + 1e-3 and any(f["k"] == "flash" for f in s["fx"])
    for r in RC.RINGLESS: assert not any(f["k"] == "ring" for v in (0, 1) for s in told(r, v)["shots"] for f in s["fx"]), r
    for r in RC.QUIET_RECIPES: assert not told(r)["marks"] and not any(s["hits"] for s in told(r)["shots"]), r


def test_no_shot_stands_longer_than_it_may():      # 2 Jan 2027: 4.5 s where the words show one thing, it was 2.5
    for r in RC.RECIPES:
        for v in (0, 1):
            S = told(r, v, land="late")["shots"]; L = [b - a for a, b in zip([s["at"] for s in S], [*(s["at"] for s in S[1:]), 5.0])]; assert max(L) <= RC.SHOT_MAX_S + .01, (r, v, L)


def test_a_light_laid_on_a_face_is_half_as_strong():
    f = [f for s in told("triumph")["shots"] for f in s["fx"] if f["k"] == "glow" and abs(f["at"][0] - .3) < .03 and abs(f["at"][1] - .35) < .05]; assert f and max(x["a"] for x in f) <= .25


# The desk's own look at the ten scenes (1 Jan 2027): somebody acts with the body, the end is not the beginning again, no eye shuts in a blow, the view without anybody lives, no forehead is cut in the hit.
ARM = [{"who": "Nora", "how": "raise", "hand": [.38, .5, .03], "joint": [.32, .58]}]
RC_ALL = [(r, v) for r in sorted(RC.RECIPES) for v in (0, 1)]


def gone(s): return [a for a in s["acts"] if a["k"] in ("pull", "turn", "size") and (a.get("w") or [""])[0] == "go"]


def test_in_every_scene_somebody_does_something_with_the_body_and_it_is_seen():
    for recipe, variant in RC_ALL:
        S = told(recipe, variant, does=ARM, hands=[[.38, .5, .03]])["shots"]; D = [s for s in S if any(abs(a["at"][0] - .37) < .03 and abs(a["at"][1] - .485) < .04 for a in gone(s))]; assert len(D) == 1, (recipe, variant)
        assert any(RC._in_view(k, [.38, .5], .01, RC.WIDE_ASP) for k in (D[0]["cam"][0], D[0]["cam"][-1]))
        assert any(gone(s) for s in told(recipe, variant)["shots"])      # no hand in sight: shoulders and breath


def test_the_reader_names_the_hand_that_acts_and_a_broken_word_never_fails_a_painting():
    assert '"does"' not in RC.ORDER and "- does:" in RC.ORDER and RC.SCHEMA["properties"]["items"]["items"]["properties"]["does"]["maxItems"] == 2
    a = RC.read({"items": [{"id": "s1", "ok": True, "heads": [MAN], "recipe": "blow", "second": "stare", "land": "", "speaks": [], "does": [{"who": "Nora", "how": "flies", "hand": "left"}, 7, {"who": "Nora", "how": "hold", "hand": [.3, .2, .04], "joint": [.3, .3]}]}]}, [{"scene": "s1", "secs": 4}])["s1"]
    assert a["ok"] and [d["how"] for d in a["does"]] == ["pull", "hold"] and a["does"][0]["hand"] is None and a["does"][1]["joint"] == [.3, .3]


def test_the_last_shot_is_never_the_first_one_again():
    for recipe, variant in RC_ALL:
        S = told(recipe, variant, does=ARM, hands=[[.38, .5, .03]], lights=[[.55, .7, .05]])["shots"]; assert len(S) == 1 or not RC._again(S[-1]["cam"], S[0]["cam"]), [s["cam"] for s in S]


def test_no_eye_shuts_in_a_shouting_or_striking_face_nor_near_the_great_moment():
    for r, v in RC_ALL:
        p = told(r, v); great = [m["t"] for m in p["marks"]] + [s["at"] + h[0] for s in p["shots"] for h in s["hits"]]; B = [s["at"] + b for s in p["shots"] for b in s["blink"]]
        assert not (r in RC.LOUD and B) and all(abs(b - g) >= .6 - 1e-6 for b in B for g in great), (r, v)


def test_a_view_without_anybody_lives_and_is_short():
    p = told("loneliness", heads=(), lights=[[.5, .25, .17]], water=[[.5, .6, .5, .1]], floats=[[.5, .46, .03]], secs=4.0); S = p["shots"]
    assert all(any(f["k"] == "birds" for f in s["fx"]) and any(a["k"] == "turn" and abs(a["at"][1] - .46) < .01 for a in s["acts"]) and any(a["k"] == "wave" and a["dir"] > 1.5 for a in s["acts"]) for s in S)
    assert max(b - a for a, b in zip([s["at"] for s in S], [*(s["at"] for s in S[1:]), 4.0])) <= 2.5
    assert not any(f["k"] == "birds" for s in told("triumph", lights=[[.5, .25, .17]])["shots"] for f in s["fx"] if sees(s, MAN) == "whole")


def test_no_forehead_is_cut_by_the_upper_edge_on_the_cameras_whole_way():
    big = {**MAN, "at": [.3, .25], "r": .122}; low = big["at"][1] - big["r"] * RC.WIDE_ASP
    for recipe, v in [(r, v) for r in ("power_grows", "blow", "storm", "fall", "magic_out") for v in (0, 1)]:
        for s in told(recipe, v, heads=[big, {**GIRL, "at": [.9, .17], "r": .03}], hands=[[.57, .61, .06]], does=[{"who": "Nora", "how": "step", "hand": [.57, .61, .06]}])["shots"]:
            for a, b in zip(s["cam"], s["cam"][1:]):
                for i in range(7):
                    x, y, z = (a[j] + (b[j] - a[j]) * i / 6 for j in (1, 2, 3)); top, eyes = (low - y) * z + .5, (.25 + .06 * RC.WIDE_ASP - y) * z + .5
                    assert not (top < -.005 and eyes > 0 and 0 < (.3 - x) * z + .5 < 1), (recipe, v, s["cam"])


def test_no_hole_opens_behind_a_limb_and_nothing_beside_it_is_smeared():
    """The desk's law of 14:18: our movement bends the one painting, it cuts nothing out of it; how far it is drawn out is measured, and a limb that would smear what lies round it moves less far."""
    for r, v in RC_ALL:
        for how in RC.HOWS:
            for s in told(r, v, does=[{**ARM[0], "how": how}], hands=[[.38, .5, .03]], hangs=[[.25, .55, .08]])["shots"]:
                far, fold = RC._stretch(s["acts"], RC.WIDE_ASP); assert far <= RC.STRETCH_MOST + .01 and fold >= .29 and not any(f["k"] == "piece" for f in s["fx"]), (r, v, how, far, fold)
    wild = [RC._act_pull([.4, .5], .08, .07, 0.0, ["go", 0, .3])]; assert RC._stretch(wild, RC.WIDE_ASP)[1] < .3; tame = RC._unstretched(wild, RC.WIDE_ASP)
    assert RC._stretch(tame, RC.WIDE_ASP)[0] <= RC.STRETCH_MOST and 0 < tame[0]["d"][0] < .07


def test_one_head_turns_without_pressing_the_head_beside_it_flat():
    heads = [{"who": "king", "at": [.315, .33], "r": .088}, {"who": "boy", "at": [.505, .375], "r": .045}]; asp = 16 / 9
    for a in ({"k": "pull", "at": [.315, .4708], "r": [.2112, .26], "d": [0.0, -.0422], "core": .68, "head": [.315, .33, .088]}, {"k": "turn", "at": [.315, .33], "pin": [.315, .4972], "r": [.154, .154], "core": .62, "deg": 4.0, "head": [.315, .33, .088]}):
        def pressed(b):      # how much longer or shorter the boy's head becomes, over its own size
            x, y = b["at"][0], b["at"][1] / asp; out = []
            for t in range(24):
                px, py = .505 + .045 * RC.math.cos(t * RC.math.pi / 12), .375 / asp + .045 * RC.math.sin(t * RC.math.pi / 12); q = RC.math.hypot((px - x) / b["r"][0], (py - y) / b["r"][1]); e = min(1.0, max(0.0, (q - b["core"]) / (1 - b["core"]))); w = 1 - e * e * (3 - 2 * e); d = RC.math.hypot(b["d"][0], b["d"][1] / asp) if b["k"] == "pull" else RC.math.radians(b["deg"]) * RC.math.hypot(px - b["pin"][0], py - b["pin"][1] / asp); out.append(d * w)
            return (max(out) - min(out)) / .09
        b = RC._spared(a, heads, asp); assert (a["k"] == "turn" or pressed(a) > .08) and pressed(b) <= .065 and RC._spared(a, heads[:1], asp)["r"] == a["r"]
    free = {"k": "turn", "at": [.5, .5], "pin": [.5, .6], "r": [.3, .3], "core": .6, "deg": 3}; assert RC._spared(free, heads, asp) == free      # an act of no head: the engine itself spares the faces


def test_the_last_picture_is_a_whole_face_never_a_hand_under_half_a_face():
    low = {"ok": True, "heads": [{"who": "king", "at": [.5, .24], "r": .115, "mouth": None}], "hands": [[.5, .55, .06]], "hangs": [], "water": [], "lights": [[.5, .5, .06]], "recipe": "magic_out", "second": "stare", "land": "hands", "speaks": [], "does": [{"who": "king", "how": "hold", "hand": [.5, .55, .06], "joint": [.4, .6]}]}
    two = {"ok": True, "heads": [{"who": "a", "at": [.385, .31], "r": .095, "mouth": None}, {"who": "b", "at": [.605, .21], "r": .1, "mouth": None}], "hands": [[.4, .595, .035]], "hangs": [], "water": [], "lights": [[.33, .6, .03]], "recipe": "quiet_talk", "second": "stare", "land": "", "speaks": [], "does": [{"who": "b", "how": "raise", "hand": [.4, .595, .035], "joint": [.5, .55]}]}
    for n, eye in enumerate((low, two)):
        for tag, secs in (("x", 3.6), ("y", 4.6), ("z", 5.2)):
            q = RC.plan({"scene": f"{tag}{n}", "secs": secs, "words": [{"w": "hands", "t": secs * .6}]}, {**eye, "id": f"{tag}{n}"}); k = q["shots"][-1]["cam"][-1]
            assert any(RC._head_state(*k[1:4], h, 16 / 9)[0] == "whole" for h in q["heads"]), (n, tag, k)
