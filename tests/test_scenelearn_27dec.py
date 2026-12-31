"""THE UPRIGHT SHORTS LEARN (27 Dec 2026): a scene Short keeps what it is, our own numbers after 7 days lean the next choice, one in four stays free, and five shown with none passed cut the other way. Offline, made-up films and rows."""
import datetime as dt
import json

import pytest

from whatifs import core, scenecut as SC

NOW = dt.datetime(2026, 12, 27, 9, 0, tzinfo=dt.timezone.utc)


def _film(a_dur=4.4, b_dur=3.4, sparse_a=False, sparse_b=False, filler_dur=3.5):
    """Line 0 What-if (hall), scene A lines 1-6 (kitchen: consequence start, answer end), scene B lines 7-12
    (garden: deed start, question end), filler 13-18 (roof), line 19 the film's own answer."""
    acts = ["jump", "talk", "run", "talk", "point", "wave"]
    specs = [("What if a kettle could roll home by itself?", "hall",
              {"face": "calm", "tone": "calm"}, 3.5, "talk")]

    def scene_a(k):
        rows = [
            ("A brick drops on the table at once!", {"face": "scared", "tone": "urgent"}),
            ("The kettle tips and tea floods the floor!", {"face": "angry", "tone": "calm", "plant": "tea"}),
            ("He runs around the table holding his cup!", {"face": "surprised", "tone": "calm"}),
            ("The chair cracks under the heavy kettle!", {"danger": True, "face": "surprised", "tone": "sharp"}),
            ("Everyone stares at the kettle on the floor!", {"strike": True, "danger": True, "face": "scared", "tone": "urgent"}),
            ("The cat drinks the tea and the room goes quiet.", {"pay": "tea", "face": "surprised", "tone": "shout"}),
        ]
        say, meta = rows[k]
        if sparse_a and k in (1, 3):
            meta = {"face": "calm", "tone": "calm", **({"plant": "tea"} if k == 1 else {})}
        return (say, "kitchen", meta, a_dur, acts[k])

    def scene_b(k):
        rows = [
            ("Morning light falls on the garden path.", {"face": "calm", "tone": "calm"}),
            ("The kettle tips and tea floods the path!", {"danger": True, "face": "scared", "tone": "tense"}),
            ("He runs around the bench holding his cup!", {"strike": True, "face": "angry", "tone": "shout"}),
            ("The bench cracks under the heavy kettle!", {"danger": True, "face": "surprised", "tone": "sharp"}),
            ("Everyone stares at the kettle on the path!", {"strike": True, "danger": True, "face": "scared", "tone": "urgent"}),
            ("Who will lift the kettle off the path now?", {"face": "surprised", "tone": "sharp"}),
        ]
        say, meta = rows[k]
        if sparse_b and k == 3:
            meta = {"face": "calm", "tone": "calm"}
        return (say, "garden", meta, b_dur, acts[k])

    specs += [scene_a(k) for k in range(6)] + [scene_b(k) for k in range(6)]
    for k in range(6):
        if k == 5:
            specs.append(("The pigeon wears the tiny hat and everyone laughs.", "roof",
                          {"joke": 1, "face": "laugh", "tone": "warm"}, filler_dur, "wave"))
        else:
            specs.append((f"Is the roof quiet in the morning light {k}?", "roof",
                          {"face": "calm", "tone": "calm"}, filler_dur, "talk"))
    specs.append(("So the kettle always rolls home by itself.", "roof",
                  {"answer": True, "face": "calm", "tone": "warm"}, 3.5, "talk"))
    lines, words, ls, us, rows = [], [], [], [], []
    t = 0.0
    for idx, (say, place, meta, dur, act) in enumerate(specs):
        lines.append({"say": say, "who": "hero", "place": place, **meta})
        ws = say.split(); d = dur / len(ws); first = len(words)
        got = [{"w": x, "s": round(t + k * d, 3), "e": round(t + (k + 1) * d, 3)} for k, x in enumerate(ws)]
        words += [{"w": g["w"], "t0": g["s"], "t1": g["e"]} for g in got]
        ls.append({"first": first, "last": len(words) - 1, "who": "hero"})
        us.append({"line": idx, "who": "hero", "start": got[0]["s"], "end": got[-1]["e"], "words": got})
        rows.append({"line": idx, "word": 0, "kind": "scene", "place": place, "set": place,
                     "camera": {"size": "waist", "on": "all", "move": "still"},
                     "who": [{"person": "TOM", "action": act, "face": meta.get("face", "calm"), "at": "a"},
                             {"person": "ANN", "action": "listen", "face": "calm", "at": "b"}]})
        t = round(got[-1]["e"] + 0.4, 3)
    script = {"lines": lines, "rows": rows, "paper": {"moments": [{"line": 6}, {"line": 12}]}, "plan": {}, "drawer": "stage"}
    return script, {"seconds": words[-1]["t1"], "units": us, "clock": {"words": words, "lines": ls}}


def _about(opens, ends, sec, first_face=False, first_deed=False):
    return {"opens": opens, "ends": ends, "seconds": sec, "length": "short" if sec <= 32 else "long",
            "first_tone": "urgent" if opens == "consequence" else "calm", "people": 2,
            "place": "garden", "places": ["garden"], "hook": "A TEST HOOK", "hook_words": ["A", "TEST", "HOOK"],
            "kind": "not known", "rank": 0, "first_face": first_face, "first_deed": first_deed,
            "tail_s": 0.3, "turned": "", "lean": "leaned"}


def _plant(ep, views, about, days=12, feed=None, yt=True, special=True, lifetime=True, with_about=True):
    lid = "L" + ep; ts = NOW - dt.timedelta(days=days)
    if special:
        core.store().append("Specials", [{"ts": core.iso(ts), "id": ep, "kind": "short", "format": "D",
                                          "slate": f"story:{lid}.1", "turns": f"story_scene_of={lid};story_scene=1",
                                          "title": f"Scene {ep}", "yt_id": f"vid{ep}" if yt else "", "status": "POSTED",
                                          "views_7d": str(views), "made": core.iso(ts), "sec": str(about["seconds"])}])
    if lifetime:
        core.store().append("Lifetime", [{"yt_id": f"vid{ep}", "video_key": ep, "kind": "short",
                                          "published": core.iso(ts), "covered": "4", "at3": "71",
                                          "days": json.dumps([[0, views, int(views * 0.8), int(views * 0.8), 0, 0]]),
                                          "sources": json.dumps({"SHORTS": [[0, views if feed is None else feed, 0]]}),
                                          "marks": json.dumps({"7": [7, views]})}])
    made = {"ep": ep, "scene": 1, "at": core.iso(ts), "lid": lid}
    if with_about: made["about"] = about
    SC._keep(lid, {"made": [made], "now": None, "plan": [], "no": ""}, ts)
    return lid


def _plant_lean_history():
    low = _about("consequence", "answer", 40, first_face=True, first_deed=True)
    high = _about("deed", "question", 27, first_face=False, first_deed=True)
    for n, ep in enumerate(("LB1", "LB2", "LB3")): _plant(ep, 1000, dict(low), days=14 - n)
    for n, ep in enumerate(("HB1", "HB2", "HB3")): _plant(ep, 5000 + 100 * n, dict(high), days=11 - n)


def _by_ij(picks, i, j):
    return next(c for c in picks if c["i"] == i and c["j"] == j)


# ------------------------------------------------------------------ 1. what a scene is
def test_scene_about_is_kept_in_the_pick_and_the_choice():
    script, voice = _film()
    picks = SC.pick_scenes(script, voice, n=3)
    a, b = _by_ij(picks, 1, 6), _by_ij(picks, 7, 12)
    for c, opens, ends, tone in ((a, "consequence", "answer", "urgent"), (b, "deed", "question", "calm")):
        ab = c["about"]
        assert ab["opens"] == opens and ab["ends"] == ends and ab["first_tone"] == tone
        assert ab["seconds"] == c["seconds"] and ab["people"] == 2 and ab["hook_words"] == c["hook"].split()
        assert ab["places"] and ab["place"] == ab["places"][0] and ab["kind"] == "not known"
        assert ab["rank"] == picks.index(c)
    assert a["about"]["place"] == "kitchen" and b["about"]["place"] == "garden"
    assert a["about"]["first_face"] is True and b["about"]["first_face"] is False and b["about"]["first_deed"] is True
    c = SC.choose(script, voice)
    assert c["about"]["opens"] in ("consequence", "deed", "talk") and c["about"]["rank"] == 0
    talk = SC.scene_about(script, voice, {"i": 13, "j": 17, "s": 13, "seconds": 20.0, "places": ["roof"],
                                         "hook": "ROOF QUIET NOW", "t0": SC.times(voice)[13][0], "t1": SC.times(voice)[17][1],
                                         "pre": False, "w": 0})
    assert talk["opens"] == "talk" and talk["first_tone"] == "calm" and talk["people"] == 2


def test_the_record_survives_into_the_scenes_own_row(monkeypatch):
    monkeypatch.setattr(SC.SF, "clean", lambda *a, **k: None)
    about = _about("consequence", "answer", 28, first_face=True, first_deed=True)
    st = {"made": [], "now": None, "plan": [], "no": ""}
    p = {"ep": "SHREC1", "scene": 2, "about": about, "lean": "leaned", "turned": "consequence", "tries": 1}
    SC._closed("LREC", st, p, NOW, {"ok": True, "id": "SHREC1", "did": "was made"})
    made, = SC._state("LREC")["made"]
    assert made["ep"] == "SHREC1" and made["about"] == about and made["lean"] == "leaned" and made["lid"] == "LREC"


# ------------------------------------------------------------------ 2. what came of it
def test_learned_rows_carry_views_and_who_stayed_after_seven_days():
    _plant("ST1", 1000, _about("deed", "question", 27, first_deed=True), days=10)
    _plant("ST2", 9000, _about("deed", "question", 27, first_deed=True), days=3)
    rows = SC.learn_rows(NOW)
    assert [r["ep"] for r in rows] == ["ST1"]
    r, = rows
    assert r["views"] == 1000 and r["glance"] == 80 and r["at3"] == 71 and r["watched_pct"] == 80.0
    assert r["about"]["opens"] == "deed"


def test_unshown_lost_private_and_recordless_teach_nothing():
    low = _about("consequence", "answer", 40, first_face=True, first_deed=True)
    high = _about("deed", "question", 27, first_deed=True)
    for n, ep in enumerate(("UL1", "UL2", "UL3")): _plant(ep, 1000, dict(low), days=14 - n)
    for n, ep in enumerate(("UH1", "UH2", "UH3")): _plant(ep, 5000, dict(high), days=11 - n, feed=40)      # shown to almost nobody
    _plant("LOST1", 99999, dict(high), days=10, special=False, lifetime=False)                            # its Specials row is gone
    _plant("PRIV1", 99999, dict(high), days=10, yt=False, lifetime=False)                                 # private: no address
    _plant("NOAB1", 99999, dict(high), days=10, with_about=False)                                         # no record of what it was
    rows = SC.learn_rows(NOW)
    assert [r["ep"] for r in rows] == ["UL1", "UL2", "UL3"]
    script, voice = _film()
    assert SC.pick_scenes(script, voice, n=3)[0]["i"] == 1      # the plain winner stands: three lows teach no lean


# ------------------------------------------------------------------ 3. the choice leans
def test_no_lean_before_six_shown():
    low = _about("consequence", "answer", 40, first_face=True, first_deed=True)
    high = _about("deed", "question", 27, first_deed=True)
    _plant("NL1", 1000, dict(low), days=14); _plant("NL2", 1000, dict(low), days=13)
    for n, ep in enumerate(("NH1", "NH2", "NH3")): _plant(ep, 5000, dict(high), days=12 - n)
    _plant("NRECENT", 99999, dict(high), days=2)      # made, but its seven days are not in
    assert len(SC.learn_rows(NOW)) == 5
    script, voice = _film()
    picks = SC.pick_scenes(script, voice, n=3)
    assert picks[0]["i"] == 1 and all(c["lean_bonus"] == 0 for c in picks)


def test_lean_with_three_on_each_side_flips_the_plain_winner():
    _plant_lean_history()
    script, voice = _film()
    plain = SC.pick_scenes(script, voice, n=3, learned=[])
    assert plain[0]["i"] == 1, [(c["i"], c["j"], c["score"]) for c in plain]
    picks = SC.pick_scenes(script, voice, n=3)
    assert picks[0]["i"] == 7 and picks[0]["lean"] == "leaned" and picks[0]["lean_bonus"] > 0
    a = next(c for c in picks if c["j"] == 6)      # the A-ending pick (its full run or the run starting a line later)
    assert a["lean_bonus"] < 0 and a["lean"] == "leaned"


def test_one_in_four_picks_is_free_on_purpose():
    _plant_lean_history()
    _plant("FREE1", 99999, _about("deed", "question", 27, first_deed=True), days=2)      # seventh made scene: the free one
    assert len(SC.learn_rows(NOW)) == 6
    script, voice = _film()
    picks = SC.pick_scenes(script, voice, n=3)
    assert picks[0]["i"] == 1 and all(c["lean"] == "free" and c["lean_bonus"] == 0 for c in picks)


def test_learn_off_is_the_plain_choice_but_the_record_stays(setting):
    _plant_lean_history(); setting("SCENE_LEARN_ON", "FALSE")
    script, voice = _film()
    picks = SC.pick_scenes(script, voice, n=3)
    assert picks[0]["i"] == 1 and picks[0]["about"]["opens"] == "consequence" and picks[0]["lean_bonus"] == 0
    assert core.DEFAULTS["SCENE_LEARN_ON"][0] == "TRUE"


# ------------------------------------------------------------------ 4. five shown and none passed
def _plant_five(about, views=(1000, 1000, 1000, 1000, 1000)):
    for n, (ep, v) in enumerate(zip(("TF1", "TF2", "TF3", "TF4", "TF5"), views)):
        _plant(ep, v, dict(about), days=12 - n)


def test_five_failed_cut_the_consequence_way_once(setting, capsys):
    _plant_five(_about("deed", "question", 40, first_deed=True))
    script, voice = _film(a_dur=3.6, b_dur=4.4, sparse_a=True)
    plain = SC.pick_scenes(script, voice, n=3, learned=[])
    assert plain[0]["i"] == 7, [(c["i"], c["j"], c["score"]) for c in plain]
    picks = SC.pick_scenes(script, voice, n=3)
    assert picks[0]["i"] == 1 and picks[0]["about"]["turned"] == "consequence"
    assert picks[0]["about"]["seconds"] <= 32 and picks[0]["about"]["ends"] == "answer"
    lessons = [r for r in core.store().rows("Stories") if r.get("kind") == "lesson" and r.get("id") == "LSN-scene-turn-consequence"]
    assert len(lessons) == 1
    sentence = "Five shown scene Shorts passed none. Next five open on the consequence, last at most 32 seconds, face or deed first, ending on the answer."
    assert json.loads(lessons[0]["json"])["say"] == sentence
    assert sentence in capsys.readouterr().out
    SC.pick_scenes(script, voice, n=3)
    lessons = [r for r in core.store().rows("Stories") if r.get("kind") == "lesson" and r.get("id") == "LSN-scene-turn-consequence"]
    assert len(lessons) == 1 and sentence not in capsys.readouterr().out      # said once


def test_five_failed_cut_the_opposite_way_when_they_were_cut_that_way_already():
    _plant_five(_about("consequence", "answer", 27, first_face=True, first_deed=True))
    script, voice = _film(a_dur=4.4, b_dur=5.0, sparse_b=True)
    plain = SC.pick_scenes(script, voice, n=3, learned=[])
    assert plain[0]["i"] == 1
    picks = SC.pick_scenes(script, voice, n=3)
    assert picks[0]["i"] == 7 and picks[0]["about"]["turned"] == "other"
    assert picks[0]["about"]["opens"] == "deed" and picks[0]["about"]["seconds"] > 32 and picks[0]["about"]["ends"] == "question"
    lessons = [r for r in core.store().rows("Stories") if r.get("kind") == "lesson" and r.get("id") == "LSN-scene-turn-other"]
    assert len(lessons) == 1 and "another way" in json.loads(lessons[0]["json"])["say"]


def test_one_of_the_five_passed_and_nothing_turns():
    _plant_five(_about("deed", "question", 40, first_deed=True), views=(1000, 1000, 1000, 1000, 2000))
    script, voice = _film(a_dur=3.6, b_dur=4.4, sparse_a=True)
    picks = SC.pick_scenes(script, voice, n=3)
    assert picks and all(c["about"]["turned"] == "" for c in picks)
    assert not [r for r in core.store().rows("Stories") if r.get("kind") == "lesson"]


def test_no_consequence_scene_falls_back_to_the_plain_gates():
    _plant_five(_about("deed", "question", 40, first_deed=True))
    script, voice = _film(a_dur=7.0, b_dur=4.4, sparse_a=True, filler_dur=7.0)      # every consequence-opening answer run is too long for the consequence way
    picks = SC.pick_scenes(script, voice, n=3)
    assert picks and picks[0]["about"]["turned"] == ""


def test_turns_form_no_longer_writes_story_form_while_the_3d_road_is_off(setting, monkeypatch):
    from whatifs import storyshort as ST, turns as TURN
    for i in range(1, 6):
        ts = NOW - dt.timedelta(days=10 - i)
        core.store().append("Specials", [{"ts": core.iso(ts), "id": f"SH3D{i}", "kind": "short", "slate": "story:x",
                                          "title": f"Film {i}", "status": "POSTED", "made": core.iso(ts), "sec": "30"}])
        core.store().append("Lifetime", [{"yt_id": f"yt3d{i}", "video_key": f"SH3D{i}", "kind": "short",
                                          "published": core.iso(ts), "covered": "4", "days": "[]",
                                          "sources": json.dumps({"SHORTS": [[0, 400, 0]]}),
                                          "marks": json.dumps({"3": [3.1, 400]})}])
    monkeypatch.setattr(ST, "FORM_B", "THE SECOND FORM", raising=False)
    setting("STORY_FORM", "A"); setting("STORY_3D_ON", "FALSE")
    assert TURN._form(NOW) == "" and core.S("STORY_FORM") == "A"
    setting("STORY_3D_ON", "TRUE")      # the same five still turn the 3D road, as before
    assert TURN._form(NOW) == "form" and core.S("STORY_FORM") == "B"


# ------------------------------------------------------------------ the gates of today stay
def test_the_gates_of_today_still_hold_every_pick():
    _plant_lean_history()
    script, voice = _film()
    for c in SC.pick_scenes(script, voice, n=3):
        assert SC.RUN_S[0] <= c["t1"] - c["t0"] <= SC.RUN_S[1]
        assert len(c["places"]) <= 2 and SC.SHORT_S[0] <= c["seconds"] <= SC.SHORT_S[1]
        assert not any(script["lines"][k].get("answer") or script["lines"][k].get("story_end") for k in range(c["i"], c["j"] + 1))
        assert not SC._is_explain(script["lines"][c["j"]]) and SC._good_end(script["lines"], c["i"], c["j"], SC.moments(script))


# ------------------------------------------------------------------ K45: only a Short YouTube has tested teaches (lifetime.judged, the owner's line)
def test_a_short_under_the_owners_line_teaches_nothing_and_the_choice_stays_free(setting):
    low = _about("consequence", "answer", 40, first_face=True, first_deed=True)
    high = _about("deed", "question", 27, first_deed=True)
    for n, ep in enumerate(("KL1", "KL2", "KL3")): _plant(ep, 400, dict(low), days=14 - n)      # over 100 feed views, under 900: never tested
    for n, ep in enumerate(("KH1", "KH2", "KH3")): _plant(ep, 5000, dict(high), days=11 - n)
    _plant("KE1", 899, dict(low), days=10); _plant("KE2", 900, dict(low), days=9)
    assert sorted(r["ep"] for r in SC.learn_rows(NOW)) == ["KE2", "KH1", "KH2", "KH3"]
    script, voice = _film()
    picks = SC.pick_scenes(script, voice, n=3)
    assert picks[0]["i"] == 1 and all(c["lean_bonus"] == 0 and c["lean"] == "free" for c in picks)
    setting("JUDGED_ON", "FALSE"); assert len(SC.learn_rows(NOW)) == 8      # the owner's switch off: every shown number counts, as before
