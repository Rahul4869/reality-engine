"""WHO CALLS IS SEEN CALLING (2 Jan 2027): while a call sounds the shot shows the caller's whole head, and no cut falls inside it. Offline, made-up voices only."""
import math, random

import pytest
from tests.test_calls_2jan import _story
from whatifs import calls as CALL, ownfilm as OF, ownmove as OM, paintalive as PA, recipes as RC

ODD, MARA = {"who": "Odd", "at": [.35, .4], "r": .07, "mouth": None, "speaks": []}, {"who": "Mara", "at": [.7, .42], "r": .06, "mouth": None, "speaks": []}
FOLK = [{"name": "Odd"}, {"name": "Mara"}]


def told(seed, heads):
    """A scene in which Odd calls, as the film's road hands it over: (scene, the reader's answer put right, its seconds)."""
    lines, _was, v, q, scenes, _at = _story(seed); s = next(s for s in scenes if s["t0"] <= q["t0"] < s["t1"])
    sc = OF.scene_of({"lines": lines, "painted": {"shots": [{"t0": s["t0"], "lines": s["lines"], "flow": {"who": [{"name": h["who"]} for h in heads]}}]}}, v, 0, {"secs": s["secs"]})
    return sc, CALL.heads({"k": {"heads": [dict(h) for h in heads], "speaks": {}, "ok": True}}, [{"key": "k", "scene": sc}])["k"], s["secs"]


def whole(p, t, who="Odd", room=1.2):
    """Is his head whole, with room, in the view at second t (the camera between its keys)?"""
    i = max(i for i, s in enumerate(p["shots"]) if s["at"] <= t + 1e-6); s = p["shots"][i]; end = p["shots"][i + 1]["at"] if i + 1 < len(p["shots"]) else p["secs"]; u = (t - s["at"]) / (end - s["at"]); C = s["cam"]
    a, b = next(((a, b) for a, b in zip(C, C[1:]) if a[0] - 1e-6 <= u <= b[0] + 1e-6), (C[-1], C[-1])); f = (u - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0; k = [x + (y - x) * f for x, y in zip(a[1:4], b[1:4])]
    h = next(h for h in p["heads"] if h["who"] == who); return RC._head_state(*k, {**h, "r": h["r"] * room}, 9 / 16 if p["tall"] else 16 / 9)[0] == "whole"


def test_who_calls_is_seen_whole_all_through_his_call_and_no_cut_falls_in_it(monkeypatch):
    """Before this: in one moment of six he was out of view or cut, and 20 of 800 plans cut in the middle of his call."""
    monkeypatch.setattr(PA, "own_only", lambda *a: True); torn, lost, moments = [], [], 0
    for seed in range(60):
        sc, eye, secs = told(seed, [ODD, MARA] if seed % 2 else [dict(ODD, at=[.5, .4])]); a, b = sc["calls"][0][1:]
        for tall in (False, True):
            p = RC.plan({**sc, "scene": f"s{seed}", "secs": secs, "tall": tall, "pic": "a.png"}, eye); at = [s["at"] for s in p["shots"]] + [secs]; d = [y - x for x, y in zip(at, at[1:])]
            torn += [(seed, tall, t) for t in at[1:-1] if a + .01 < t < b - .01]
            for n in range(9): t = a + (b - a) * (n + .5) / 9; moments += 1; lost += [(seed, tall, round(t, 2))] * (not whole(p, t))
            assert len(d) <= max(-(-secs // 3.2), 4) and (len(d) == 1 or min(d) >= 1.14) and max(d) <= 4.55, (seed, tall, d)
    assert torn == [] and lost == [] and moments > 900, (torn, lost)


def test_where_nobody_knows_where_he_stands_the_wide_look_is_taken_and_who_is_not_there_changes_nothing():
    sc = {"scene": "s1", "secs": 4.4, "pic": "a.png", "who": FOLK, "words": [{"w": "Here!", "t": 1.9, "e": 2.8}]}; heads = [dict(ODD, who="P1"), dict(MARA, who="P2")]
    for recipe in sorted(RC.RECIPES):
        eye = {"ok": True, "heads": heads, "recipe": recipe, "second": "stare", "land": ""}
        p = RC.plan({**sc, "calls": [["Odd", 1.9, 2.8]]}, eye); at = [s["at"] for s in p["shots"]] + [4.4]
        assert all(k[3] <= RC.CALL_WIDE for s, a, b in zip(p["shots"], at, at[1:]) if min(b, 2.8) - max(a, 1.9) > .05 for k in s["cam"]), recipe
    gone = RC.plan({**sc, "calls": [["", .2, .9]]}, eye); was = RC.plan(sc, eye); assert [s["cam"] for s in gone["shots"]] == [s["cam"] for s in was["shots"]]      # he is not in this picture, and his call lies where no cut may fall anyhow


# ------------------------------------------------------------------ no call: the plan of before. The two functions that place the cuts, word for word as they were
def was_timing_plan(secs, beats=(), lands=None, starts=(), quiet=False, fewest=1, most=4, cap=RC.SHOT_MAX_S, reveal=False, seed=""):
    """(the seconds of each shot, which of them holds the landing). A cut falls one picture before the word that brings a second thing (_beats); a shot with one thing stays whole up to `cap`, and a longer one is parted unevenly where the voice pauses."""
    secs = max(0.1, float(secs))
    least = math.ceil(RC.CALM_MIN_S * RC.FPS) / RC.FPS      # no cut of ours makes a shorter shot: where the word lies nearer, the shot stays whole
    end = secs - RC.END_S
    cuts = []
    need = lambda C: sum(max(1, math.ceil((b - a) / cap - 1e-6)) for a, b in zip([0.0, *C], [*C, secs]))
    before = lambda t: RC._snap_t(max(0.0, t - 1.0 / RC.FPS))
    if secs >= 2.0 * RC.SHOT_MIN_S:
        if reveal:      # the picture that is revealed stands: nothing cuts it but the word it comes on, and only where it then stands long enough
            beats = [t for t in beats[:1] if t == lands and RC.HOLD_S[0] <= secs - t <= cap]
            if not beats and secs > cap:
                beats = [was_parted(0.0, secs, secs - sum(RC.HOLD_S) / 2, secs - RC.HOLD_S[1], secs - RC.HOLD_S[0], starts)]
        room = min(most - 1, 1 if secs <= cap + 1e-6 else 2 if secs <= 1.5 * cap else 3)
        for t in map(before, beats):
            if len(cuts) < room and all(abs(t - c) >= least - 1e-6 for c in (0.0, end, *cuts)) and t < end and need(sorted([*cuts, t])) <= most:
                cuts = sorted([*cuts, t])
        for _ in range(8):
            ends = [0.0, *cuts, secs]
            long, i = max((b - a, -n) for n, (a, b) in enumerate(zip(ends, ends[1:])))
            if long <= cap + 1.0 / RC.FPS and len(cuts) + 1 >= fewest or long < 2.0 * least + RC.END_S:
                break
            a, b = ends[-i], ends[-i + 1]
            share = 0.38 if RC._seed_int(f"{seed}{len(cuts)}") % 2 else 0.62      # never two equal halves
            cuts = sorted([*cuts, was_parted(a, b, a + share * long, max(a + least, b - cap if long <= 2 * cap else 0.0), min(min(b, end) - least, a + cap), starts)])
    ends = [0.0, *cuts, secs]
    at = None if lands is None else max(i for i, c in enumerate(ends[:-1]) if c <= RC._snap_t(RC._clamp(lands, 0.0, max(0.0, secs - 0.05))) + 1e-6)
    return [round(b - a, 4) for a, b in zip(ends, ends[1:])], at


def was_parted(a, b, want, lo, hi, starts):
    """Where a stretch is parted: before the word nearest to `want` that follows a pause, else before any word, else just there."""
    ok = [(abs(t - want) - good, t) for t, good in starts if lo - 1e-6 <= t - 1.0 / RC.FPS <= hi + 1e-6]
    return RC._snap_t(RC._clamp(min(ok)[1] - 1.0 / RC.FPS if ok else want, lo, hi))


def test_without_a_call_every_cut_falls_where_it_fell():
    rnd = random.Random(7)
    for n in range(400):
        secs = round(rnd.uniform(.9, 7.0), 2); spot = lambda: round(rnd.uniform(.05, secs), 2); beats = [spot() for _ in range(rnd.randint(0, 5))]; starts = [(spot(), rnd.choice((0.0, .7, 1.2))) for _ in range(rnd.randint(0, 12))]; lands = rnd.choice([None, *beats])
        a = (secs, beats, lands, starts, n % 3 == 0, rnd.randint(1, 2), rnd.randint(2, 4), rnd.choice((3.2, 4.5)), n % 5 == 0, str(n)); assert RC._timing_plan(*a) == was_timing_plan(*a), a


def test_without_a_call_nothing_of_it_is_even_asked(monkeypatch):
    def no(*_a, **_k): raise AssertionError("no call sounds here")
    sc = {"scene": "s1", "secs": 5.2, "pic": "a.png", "who": FOLK, "words": [{"w": "Here,", "t": 1.0, "e": 1.5}, {"w": "now", "t": 1.9, "e": 2.8}]}; plans = lambda **k: [RC.plan({**sc, "tall": t, **k}, {"ok": True, "heads": [ODD, MARA], "recipe": r, "second": "stare", "land": "now"}) for r in sorted(RC.RECIPES) for t in (False, True)]
    was = plans(); assert plans(calls=[]) == was and not any("calls" in p for p in was); monkeypatch.setattr(RC, "caller_in", no); monkeypatch.setattr(RC, "caller", no); assert plans() == was
    assert OF._cuts({"heads": [ODD, MARA]}, .316, 5.2, sc) and OF._called(sc, 1.0, 2.0) == {}


# ------------------------------------------------------------------ the phone's looks at a wide painting, and the two poses of one scene
@pytest.mark.parametrize("a, b", [(.3, 1.6), (1.6, 3.0), (2.4, 3.6), (3.6, 4.9)])
@pytest.mark.parametrize("who", ["Odd", "Mara"])
def test_on_the_phone_the_look_that_stands_while_he_calls_is_on_him(who, a, b):
    sc = {"words": [{"w": w, "t": t, "e": t + .3} for w, t in (("then", .1), ("rope,", 1.3), ("falls", 2.0), ("down", 3.1), ("still", 4.0))], "who": FOLK}; eye = {"heads": [ODD, MARA], "land": "falls"}
    L = OF._cuts(eye, .316, 5.2, {**sc, "calls": [[who, a, b]]}); t = 0.0; h = {"Odd": ODD, "Mara": MARA}[who]; assert sum(s for _x, s in L) == pytest.approx(5.2) and len(L) <= len(OF._cuts(eye, .316, 5.2, sc)) and min(s for _x, s in L) >= OF.LOOK_S - .01
    for x, s in L:
        assert not a + .05 < t < b - .05
        if min(b, t + s) - max(a, t) > .05: assert x <= h["at"][0] - h["r"] and h["at"][0] + h["r"] <= x + .316
        t += s


def test_a_second_pose_waits_for_the_end_of_the_call_and_each_piece_has_the_call_on_its_own_clock():
    sc = {"words": [{"w": "falls", "t": 2.2, "e": 2.5}], "who": FOLK, "calls": [["Odd", 1.5, 2.5]], "hits": []}; eye = {"heads": [ODD, MARA], "land": "falls", "speaks": {}}
    one, two = OF._poses({"key": "v1", "first": "a.png", "secs": 5.0, "scene": sc}, eye, "b.png", eye); assert one["secs"] == pytest.approx(2.5, abs=.05) and one["scene"]["calls"] == [["Odd", 1.5, 2.5]] and two["scene"]["calls"] == []
    early, late = OF._poses({"key": "v1", "first": "a.png", "secs": 5.0, "scene": {**sc, "calls": [["Odd", 3.0, 4.0]]}}, eye, "b.png", eye); assert early["scene"]["calls"] == [] and late["scene"]["calls"][0][1] == pytest.approx(3.0 - early["secs"], abs=.01)
    plain = {k: v for k, v in sc.items() if k != "calls"}; was = OF._poses({"key": "v1", "first": "a.png", "secs": 5.0, "scene": plain}, eye, "b.png", eye); assert was[0]["secs"] == pytest.approx(2.2, abs=.03) and not any("calls" in j["scene"] for j in was)


def test_the_two_poses_meet_in_a_view_that_holds_who_calls():
    cam = lambda x, y, z: [[0.0, x, y, z, 0.0, "io"], [1.0, x, y, z, 0.0, "io"]]; shot = lambda c: {"at": 0.0, "cam": c, "hits": [], "rumble": [], "fx": [], "whip": 0, "acts": []}; folk = [dict(ODD, at=[.2, .4]), MARA]
    a = {"secs": 2.0, "tall": False, "heads": folk, "shots": [shot(cam(.35, .4, 1.5))], "calls": [["Odd", 1.0, 2.0]]}; b = {"secs": 3.0, "tall": False, "heads": folk, "shots": [shot(cam(.75, .45, 1.7))]}
    assert OM._same_view(a, b) and all(RC.caller_in(a, 0, k) for k in a["shots"][0]["cam"])
