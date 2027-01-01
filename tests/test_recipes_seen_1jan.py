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
    assert not any(RC._headless(k, heads, RC.WIDE_ASP) for s in S for k in (s["cam"][0], s["cam"][-1])) and any(sees(S[0], h, last) == "whole" for h in heads for last in (False, True))


def test_whoever_speaks_is_looked_at():
    near = lambda **k: [s for s in told("begging", **k)["shots"] if s["at"] >= 2.4 and s["cam"][0][3] >= 1.35][0]
    assert sees(near(), MAN, False) == "whole" and sees(near(speaks=[{"who": "Ada", "at": [[2.5, 4.9]]}]), GIRL, False) == "whole" and sees(near(speaks=[{"who": "Ada", "at": [[2.5, 4.9]]}]), MAN, False) == "out"


def test_the_deeds_own_shot_begins_on_its_word_and_a_quiet_word_has_no_ring_no_blow():
    p = told("blow", 1); s = max((s for s in p["shots"] if s["at"] <= 2.5), key=lambda s: s["at"]); assert p["marks"] == [{"t": 2.5, "kind": "blow"}] and 0 <= 2.5 - s["at"] <= 2 / 24 + 1e-3 and any(f["k"] == "flash" for f in s["fx"])
    for r in RC.RINGLESS: assert not any(f["k"] == "ring" for v in (0, 1) for s in told(r, v)["shots"] for f in s["fx"]), r
    for r in RC.QUIET_RECIPES: assert not told(r)["marks"] and not any(s["hits"] for s in told(r)["shots"]), r


def test_a_shot_that_stands_too_long_is_told_in_two():
    for r in RC.RECIPES:
        for v in (0, 1):
            S = told(r, v, land="late")["shots"]; L = [b - a for a, b in zip([s["at"] for s in S], [*(s["at"] for s in S[1:]), 5.0])]; assert len(S) == RC.SHOTS_MOST or max(L) <= RC.LONG_S + .6, (r, v, L)


def test_a_light_laid_on_a_face_is_half_as_strong():
    f = [f for s in told("triumph")["shots"] for f in s["fx"] if f["k"] == "glow" and abs(f["at"][0] - .3) < .03 and abs(f["at"][1] - .35) < .05]; assert f and max(x["a"] for x in f) <= .25
