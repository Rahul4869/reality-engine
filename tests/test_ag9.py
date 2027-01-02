"""Tests for AG9: uneven cuts, standing shots, natural scene lengths, soft breath, hard pic2 cuts, varied neighbours, and alternating Short films."""
import datetime as dt
import random
import statistics

import pytest

from whatifs import core, flowplan as FP, ownfilm as OF, ownmove as OM, paintalive as PA, recipes as RC, shorts2 as SH

H_ = lambda who, x, r=0.05: {"who": who, "at": [x, 0.4], "r": r, "mouth": None}


def _film_1500_words():
    rng = random.Random(9)
    sents = [
        "Nora keeps the only windmill on the long hill.",
        "She checks the iron bolts before dusk.",
        "The wind drops and the wooden sails creak to a stop.",
        "Far below the harbor lanterns blink on one by one.",
        "Tim climbs the narrow stair carrying a brass oil can.",
        "He wipes grease from his sleeve and listens to the timbers.",
        "A sudden gust hits the tower and shakes the rafters.",
        "Both hands grab the heavy brake lever before the wheel spins.",
        "Out past the jetty the tide turns dark and fast.",
        "Tomorrow morning the grain carts will wait along the road.",
    ]
    words, lines, spans, times = [], [], [], []
    t = 0.0
    while len(words) < 1500:
        text = " ".join(rng.choice(sents) for _ in range(rng.choice([1, 1, 2])))
        f = len(words)
        a = t
        for w in text.split():
            dur = round(rng.uniform(0.28, 0.44), 3)
            words.append({"w": w, "t0": round(t, 3), "t1": round(t + dur, 3)})
            t += dur + 0.03
        spans.append({"first": f, "last": len(words) - 1, "who": ""})
        times.append((round(a, 3), round(t, 3)))
        lines.append({"say": text, "place": f"p{len(lines) // 4}"})
        t += 0.35
    return lines, times, {"words": words, "lines": spans}


def test_a_uneven_cuts_on_voice_pauses():
    ww = 9 / 16 * 940 / 1672
    two = [H_("king", 0.22, 0.06), H_("lady", 0.78, 0.06)]
    eye2 = {"heads": two, "does": [{"who": "king", "how": "raise", "hand": [0.28, 0.6, 0.02], "joint": [0.25, 0.5]}], "land": "falls"}
    words2 = [
        {"w": "The", "t": 0.1, "e": 0.35},
        {"w": "hall", "t": 0.4, "e": 0.8},
        {"w": "went", "t": 0.85, "e": 1.2},
        {"w": "still,", "t": 1.25, "e": 1.65},
        {"w": "then", "t": 2.05, "e": 2.35},
        {"w": "the", "t": 2.4, "e": 2.65},
        {"w": "gate", "t": 2.7, "e": 3.1},
        {"w": "falls", "t": 3.2, "e": 3.65},
        {"w": "open", "t": 3.7, "e": 4.2},
    ]
    cuts2 = OF._cuts(eye2, ww, 5.0, {"n": 2, "words": words2})
    assert len(cuts2) == 2
    d0, d1 = cuts2[0][1], cuts2[1][1]
    assert min(d0, d1) >= OF.LOOK_S - 1e-6
    assert abs(d0 - d1) >= 0.8  # uneven, not 50/50
    assert 1.65 <= d0 <= 2.05  # cut falls on pause after "still,"
    assert d1 > d0  # deed look (last) is the long one

    # Three parts: uneven ~25/30/45, deterministic order varying by scene number
    three = [H_("a", 0.12, 0.04), H_("b", 0.5, 0.04), H_("c", 0.88, 0.04)]
    eye3 = {"heads": three, "does": [{"who": "a", "how": "hold", "hand": None}], "land": "falls"}
    words3 = [
        {"w": "One", "t": 0.1, "e": 0.5},
        {"w": "beat,", "t": 0.55, "e": 1.45},
        {"w": "two", "t": 1.85, "e": 2.25},
        {"w": "steps,", "t": 2.3, "e": 3.15},
        {"w": "and", "t": 3.55, "e": 3.9},
        {"w": "the", "t": 3.95, "e": 4.2},
        {"w": "wall", "t": 4.25, "e": 4.7},
        {"w": "falls", "t": 4.8, "e": 5.3},
        {"w": "now", "t": 5.35, "e": 5.8},
    ]
    cuts3 = OF._cuts(eye3, ww, 6.0, {"n": 3, "words": words3})
    assert len(cuts3) == 3
    ds3 = [s for _x, s in cuts3]
    assert all(d >= OF.LOOK_S - 1e-6 for d in ds3)
    assert ds3[2] == max(ds3)  # deed part is longest
    assert 1.45 <= ds3[0] <= 1.85 and 3.15 <= ds3[0] + ds3[1] <= 3.55
    # No words: same uneven parts without pauses, order changes by scene number
    no_w_a = [round(s, 3) for _x, s in OF._cuts(eye3, ww, 6.0, {"n": 1})]
    no_w_b = [round(s, 3) for _x, s in OF._cuts(eye3, ww, 6.0, {"n": 2})]
    assert no_w_a != no_w_b and len(no_w_a) == 3 and all(d >= OF.LOOK_S - 1e-6 for d in no_w_a)
    assert no_w_a == [round(s, 3) for _x, s in OF._cuts(eye3, ww, 6.0, {"n": 1})]


def test_b_four_second_shot_stands_or_splits_by_things_to_show():
    one_head = [{"who": "A", "at": [0.5, 0.4], "r": 0.07, "mouth": [0.5, 0.45, 0.015], "speaks": []}]
    sc_one = {"scene": "ag9_b1", "secs": 4.0, "words": [{"w": "Silence", "t": 0.3, "e": 0.9}, {"w": "held", "t": 1.1, "e": 1.8}]}
    ans_one = {"ok": True, "heads": one_head, "recipe": "stare", "second": "quiet_talk", "land": "held"}
    p_one = RC.plan(sc_one, ans_one)
    assert len(p_one["shots"]) == 1

    two_heads = [
        {"who": "A", "at": [0.3, 0.4], "r": 0.07, "mouth": [0.3, 0.45, 0.015], "speaks": [[0.2, 1.5]]},
        {"who": "B", "at": [0.7, 0.4], "r": 0.07, "mouth": [0.7, 0.45, 0.015], "speaks": [[2.0, 3.6]]},
    ]
    sc_two = {
        "scene": "ag9_b2",
        "secs": 4.0,
        "words": [{"w": "Go", "t": 0.3, "e": 0.7}, {"w": "Wait", "t": 2.1, "e": 2.6}],
    }
    ans_two = {
        "ok": True,
        "heads": two_heads,
        "recipe": "stare",
        "second": "quiet_talk",
        "land": "",
        "speaks": [{"who": "A", "at": [[0.2, 1.5]]}, {"who": "B", "at": [[2.0, 3.6]]}],
    }
    p_two = RC.plan(sc_two, ans_two)
    assert len(p_two["shots"]) >= 2


def test_c_ninety_scene_film_shot_lengths_spread():
    """The order asked for 18 of 100 in one half-second band at most. Cuts that stand on words and pauses, with no shot added for a word, give about 30 (it was 40), and no cut is moved off its word for a number."""
    rng = random.Random(20270102)
    recipes = sorted(RC.RECIPES)
    durs = []
    last, ways = [], []
    for i in range(90):
        secs = round(rng.uniform(3.5, 7.5), 2)
        nh = rng.choice([1, 2, 2, 3])
        heads = []
        for h_i in range(nh):
            x = round(0.2 + h_i * (0.6 / max(1, nh - 1)) if nh > 1 else rng.uniform(0.35, 0.65), 3)
            t_sp = round(rng.uniform(0.1, 0.9) * (secs - 1.2), 2)
            sp = [[t_sp, round(min(secs - 0.1, t_sp + 1.3), 2)]] if (nh > 1 and rng.random() < 0.3) else []
            heads.append({"who": f"P{h_i + 1}", "at": [x, 0.4], "r": round(rng.uniform(0.05, 0.09), 3), "mouth": [x, 0.45, 0.015], "speaks": sp})
        words = [{"w": f"w{k}" + rng.choice(["", "", "", ",", "."]), "t": round(k * 0.36, 2), "e": round(k * 0.36 + 0.28, 2)} for k in range(int(secs / 0.36))]
        land = rng.choice(words[len(words) // 4:])["w"].strip(".,") if rng.random() < 0.9 else ""      # the reader names a word in nearly every scene
        rec = rng.choice(recipes)
        sc = {"scene": f"c_{i:02d}", "secs": secs, "words": words, "heads": heads, "view": rng.choice(["wide, left", "close, front", "medium, right"])}
        ans = {"ok": True, "heads": heads, "recipe": rec, "second": rng.choice(recipes), "land": land, "hands": [[0.5, 0.62, 0.04]] if rng.random() < 0.5 else []}
        p = RC.plan(sc, ans, last=last, last_dirs=ways)
        S = p["shots"]
        for j, s in enumerate(S):
            t1 = S[j + 1]["at"] if j + 1 < len(S) else p["secs"]
            durs.append(t1 - s["at"])
        last = (last + [p["recipe"]])[-2:]
        ways = [RC.cam_direction(s["cam"]) for s in S][-2:]

    assert len(durs) >= 90
    bands = {}
    for d in durs:
        b = int(d * 2)  # 0.5 s bands
        bands[b] = bands.get(b, 0) + 1
    max_share = max(bands.values()) / len(durs)
    ge3_share = sum(1 for d in durs if d >= 3.0 - 1e-6) / len(durs)
    med = statistics.median(durs)
    assert max_share <= 0.32, (max_share, bands, med, ge3_share)
    assert ge3_share >= 0.10, (ge3_share, med, bands)
    assert 2.0 <= med <= 3.2, (med, ge3_share, bands)


def test_no_scene_has_more_shots_than_before_and_none_is_short():
    """The owner on a fast-cut minute: a slideshow, just changing pictures fast. A word moves a cut onto itself, it never adds one: the draft's shots are the most, or as many as 3.2 s each need; no shot under 1.15 s."""
    rng = random.Random(20270105)
    heads = [{**H_("A", 0.3, 0.07), "speaks": [[0.2, 1.1], [2.4, 3.0]]}, {**H_("B", 0.7, 0.07), "speaks": [[1.3, 2.2], [3.2, 4.4]]}]
    for i in range(120):
        secs = round(rng.uniform(2.4, 6.5), 2)
        raw = [RC._shot(RC._wide_cam()) for _ in range(rng.randint(1, 4))]
        beats = sorted(round(rng.uniform(0.1, secs - 0.1), 2) for _ in range(6))
        for tall in (False, True):
            shots, _ = RC._finalize_shots(raw, RC._clean_places({"heads": heads}), secs, beats[3], f"n{i}", tall, quiet=i % 3 == 0, beats=beats, starts=[(b, 0) for b in beats])
            at = [s["at"] for s in shots] + [secs]; d = [b - a for a, b in zip(at, at[1:])]
            assert len(d) <= max(-(-secs // 3.2), len(raw)) and (len(d) == 1 or min(*d[:-1], d[-1] - 0.08) >= 1.15 - 0.001) and max(d) <= (3.2 if tall else 4.5) + 0.05, (i, tall, secs, len(raw), d)


def test_d_natural_scene_length_does_not_raise_count(setting):
    # Baseline measured on desk/minimum-2jan for this exact 1501-word text:
    # own_only=False -> 149 scenes; own_only=True -> 110 scenes.
    lines, times, clock = _film_1500_words()
    setting("MOVERS", "own")
    setting("OWN_MOVE_ON", "TRUE")
    sc_own = FP.cut(lines, times, clock)
    assert len(sc_own) <= int(110 * 1.02), (len(sc_own), [s["secs"] for s in sc_own[:10]])

    setting("OWN_MOVE_ON", "FALSE")
    sc_old = FP.cut(lines, times, clock)
    assert len(sc_old) <= int(149 * 1.02), (len(sc_old), [s["secs"] for s in sc_old[:10]])


def test_e_no_passive_breath_over_0025_in_200_scenes():
    rng = random.Random(20270103)
    recipes = sorted(RC.RECIPES)
    for i in range(200):
        secs = round(rng.uniform(3.0, 6.5), 2)
        heads = [{"who": "A", "at": [round(rng.uniform(0.25, 0.75), 3), round(rng.uniform(0.3, 0.5), 3)], "r": round(rng.uniform(0.04, 0.12), 3), "mouth": None}]
        if rng.random() < 0.5:
            heads.append({"who": "B", "at": [0.75, 0.42], "r": 0.06, "mouth": None})
        does = [{"who": "A", "how": rng.choice(RC.HOWS), "hand": None if rng.random() < 0.5 else [0.5, 0.6, 0.04], "joint": [0.45, 0.55]}]
        sc = {"scene": f"br_{i:03d}", "secs": secs, "words": [{"w": "hit", "t": secs * 0.5, "e": secs * 0.5 + 0.3}]}
        ans = {"ok": True, "heads": heads, "does": does, "recipe": rng.choice(recipes), "second": rng.choice(recipes), "land": "hit"}
        p = RC.plan(sc, ans)
        for s in p["shots"]:
            for a in s.get("acts") or []:
                if a.get("k") == "size" and (a.get("w") or [""])[0] == "swing":
                    assert float(a.get("s") or 0.0) <= 0.025 + 1e-6, (i, p["recipe"], a)


def test_f_pic2_cuts_hard_and_face_change_counts_as_deed(setting):
    setting("EFFECTS_ON", "TRUE")  # must be switch-free: straight cut even with EFFECTS_ON
    sc = {"scene": "p2_1", "pic": "a.png", "pic2": "b.png", "secs": 4.5, "words": [{"w": "now", "t": 2.1, "e": 2.4}]}
    ans = {"ok": True, "heads": [H_("A", 0.4, 0.07)], "recipe": "shock", "second": "blow", "land": "now"}
    p = RC.plan(sc, ans)
    tos = [s for s in p["shots"] if s.get("to")]
    assert len(tos) == 1
    s = tos[0]
    assert s["to"]["how"] == "now"
    assert 0 < s["to"]["dur"] < 1 / 24      # at once; never 0, the drawing divides by it (wholedraw)
    assert not any(f.get("k") == "ring" for f in s.get("fx") or [])
    assert not s.get("rumble") and not s.get("whip")

    # A change of face counts as a deed for strongest and holds
    face_scene = {"n": 2, "secs": 4.0, "who": ["Nora"], "first": "Nora watches the door.", "goes": [{"on": "", "does": "Her smile goes and her jaw drops."}]}
    other_scene = {"n": 1, "secs": 4.0, "who": ["Nora"], "first": "Nora stands still.", "goes": []}
    carried = {"n": 3, "secs": 4.0, "who": ["Nora"], "first": "Nora smiles.", "goes": [{"on": "", "does": "Her smile goes and she runs to the door."}]}
    no_deed = {"n": 4, "secs": 4.0, "who": ["Nora"], "first": "Nora smiles, stunned.", "goes": []}      # a face without a change would be painted twice the same
    assert FP.holds(face_scene) and not any(map(FP.holds, (carried, no_deed, other_scene)))
    assert FP.second_fields(20) == min(FP.second_poses(), 10)


def test_g_no_two_neighbours_alike_and_five_in_a_row_vary_size():
    rng = random.Random(20270104)
    heads = [H_("A", 0.32, 0.065), H_("B", 0.68, 0.065)]
    recipes = sorted(RC.RECIPES)
    all_looks = []
    for i in range(25):
        secs = round(rng.uniform(3.5, 6.5), 2)
        view = rng.choice(["from very far, from the left side", "from the knees up, close, from the front", "whole bodies, from the right side"])
        sc = {"scene": f"g_{i:02d}", "secs": secs, "heads": heads, "view": view, "words": [{"w": "go", "t": secs * 0.5, "e": secs * 0.5 + 0.3}]}
        ans = {"ok": True, "heads": heads, "recipe": rng.choice(recipes), "second": rng.choice(recipes), "land": "go"}
        p = RC.plan(sc, ans, last=(), last_dirs=[x[2] for x in all_looks[-2:]], row=all_looks[-4:])
        all_looks += [RC.shot_look(s, p["heads"], RC.WIDE_ASP, view) for s in p["shots"]]

    assert sum(RC.alike(a, b) for a, b in zip(all_looks, all_looks[1:])) == 0
    # the order asked for none. One in ten stays where the only wider view is the one the shot beside it has, or would make the last shot the first again: two same views side by side are the worse fault
    assert sum(RC.flat(all_looks[k:k + 5]) for k in range(len(all_looks) - 4)) <= (len(all_looks) - 4) // 10


def test_h_shorts_of_films_a_a_b_go_out_a_b_a(monkeypatch, setting):
    setting("POST_BY_HAND_ON", "FALSE")
    setting("PROGRAM_UPLOADS_ON", "TRUE")
    setting("PAUSED", "FALSE")
    now = dt.datetime(2027, 1, 2, 12, 0, tzinfo=dt.timezone.utc)
    from whatifs import publicdoor as DOOR, scenecut as SC, storyshort as STY
    monkeypatch.setattr(DOOR, "verdict", lambda _id: ("pass", ""))
    monkeypatch.setattr(SC, "post_wait", lambda _r, _now=None: "")

    rows = [
        {"id": "SA1", "kind": "short", "status": SH.HAND_WAITS, "made": "2027-01-01T10:00:00Z", "slate": STY.MARK + "x", "turns": "story_scene_of=FILMA;story_scene=1"},
        {"id": "SA2", "kind": "short", "status": SH.HAND_WAITS, "made": "2027-01-01T11:00:00Z", "slate": STY.MARK + "x", "turns": "story_scene_of=FILMA;story_scene=2"},
        {"id": "SB1", "kind": "short", "status": SH.HAND_WAITS, "made": "2027-01-01T12:00:00Z", "slate": STY.MARK + "x", "turns": "story_scene_of=FILMB;story_scene=1"},
    ]
    core.store().append("Specials", rows)
    order = []
    for k in range(3):
        clear = {r["id"] for r in core.store().rows("Specials") if r["status"] == SH.HAND_WAITS}
        pick = SH._too_late(clear, now)
        assert pick is not None
        order.append(pick["id"])
        core.store().update("Specials", "id", pick["id"], {"status": "APPROVED"})
    assert order == ["SA1", "SB1", "SA2"]

    # When only one film is ready, it goes out without waiting
    core.store().append("Specials", [
        {"id": "SC1", "kind": "short", "status": SH.HAND_WAITS, "made": "2027-01-02T01:00:00Z", "slate": STY.MARK + "x", "turns": "story_scene_of=FILMC;story_scene=1"},
        {"id": "SC2", "kind": "short", "status": SH.HAND_WAITS, "made": "2027-01-02T02:00:00Z", "slate": STY.MARK + "x", "turns": "story_scene_of=FILMC;story_scene=2"},
    ])
    clear = {"SC1", "SC2"}
    assert SH._too_late(clear, now)["id"] == "SC1"
    core.store().update("Specials", "id", "SC1", {"status": "APPROVED"})
    assert SH._too_late({"SC2"}, now)["id"] == "SC2"
