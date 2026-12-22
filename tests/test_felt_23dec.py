"""THE FELT FORM (23 Dec 2026, FELT_BRIEF): a Short that is ONE thing done to ONE body and grows worse - the body ladder before any sentence, the shots counted by code.
The trial Short was fourteen facts read over fourteen posed pictures; our own order had asked for that. Point 1: what the writer answers is counted here on the answer itself."""
import re
import copy
import json
import pytest
from whatifs import contract as CON, core, felt as FELT, formats as FMT, governor as G, looks as LK, models as M, room2 as R2, samplekinds as SK, shortab as AB, shorthook as SHH, shorts2 as SH
from whatifs.org import shortseat as SEAT


def _script():
    """A felt script that keeps every count: seven rungs, 28 shots, one of them without a word, right before the worst rung."""
    parts = ["feet", "knees", "thighs", "waist", "chest", "mouth", "lungs"]
    rungs = [{"n": i + 1, "force": f"the corn takes his {p}", "part": p, "seen": f"corn packed around his {p}", "fight": "he pulls and it packs tighter" if i in (1, 3, 5) else "", "worse": f"because rung {i} let the corn close in" if i else "",
              "light": "bright noon light from the hatch" if i < 3 else "one shaft of light in grey dust", "gear": "dusty", "from": i * 10, "to": i * 10 + 9, "fx": "none", "sound": "dry corn pouring"} for i, p in enumerate(parts)]
    views = ["own-eyes-down", "extreme-close", "own-hands", "medium"]
    says = ["Fall into dry corn,", "and it throws you.", "Both your feet are already gone", "before you can even turn around.", "You pull one knee,", "and the other sinks deeper.", "The corn fills every gap", "your leg leaves behind it.",
            "Both your thighs are locked now.", "Ten men could not", "pull you out of here.", "The ladder is still right there.", "One arm too far away from you.", "You throw all your weight at it,", "and the corn answers with", "a hand's width of you.",
            "Now it reaches your ribs.", "Breathe out, and it moves in.", "Breathe in, and nothing moves.", "", "Now the corn is at your mouth.", "You shut your lips tight,", "and the dust finds your nose.", "Your chest cannot ever open again.", "Your eyes go dark first,",
            "then one hand feels air.", "They cut the wall open,", "and the corn lets you go."]
    rung_of = [1] * 4 + [2] * 4 + [3] * 4 + [4] * 4 + [5] * 4 + [6] * 4 + [7] * 4
    shots = [{"rung": r, "cam": f"{r}{'ab'[i % 2]}", "view": views[i % 4], "seen": f"my legs in corn, dry corn pressing hard on both my {parts[r - 1]}" if i % 4 in (0, 2) else f"the man's {parts[r - 1]} pressed by corn, jaw tight, eyes wide",
              "move": "corn pours in around him", "worse": f"the corn stands {i} fingers higher" if i else "", "say": s} for i, (r, s) in enumerate(zip(rung_of, says))]
    for s, (cam, view, seen, move) in zip(shots, [("1a", "own-eyes-down", "my bare legs falling at dry corn, my feet about to hit it", "my legs drop into the corn"), ("1b", "medium", "the man thrown upward out of bursting corn, arms wide, eyes wide", "his body flies up with the corn"),
                                                  ("1b", "extreme-close", "the man's face, eyes wide, mouth torn open, corn flying past it", "corn hits his cheeks"), ("1a", "own-hands", "my hands and knees sinking in corn, both feet gone", "corn pours in over my knees")]): s.update(cam=cam, view=view, seen=seen, move=move)      # FELT2: the fall, the flip, his face
    return {"title": "What if you fell into a corn silo?", "promise": "Corn swallows you standing up", "event": {"force": "the weight of the corn", "want": "the ladder", "trap": "every pull packs it tighter", "line": "at the chest he cannot breathe"}, "thing": {"name": "corn", "look": "dry golden corn"}, "flip": {"shot": 2, "from": "down", "to": "up", "sound": "a dull burst of corn"},
            "place": "inside a tall corn silo", "gear": "orange T-shirt with one broad white band, navy knee-length shorts, white sneakers", "gauge": {"name": "CORN", "unit": "cm"}, "worst": 6, "rungs": rungs, "shots": shots,
            "facts": [{"said": "Ten men could not pull you out of here.", "basis": "the pull on a man buried to the waist is several times his weight"}]}


@pytest.fixture(autouse=True)
def _pace(setting): setting("SHORT_WPS", "3.0")      # the guide's pace as it ships (the older tests' lump keeps the one of before)


def _misses(**k):
    sc = copy.deepcopy(_script()); [f(sc) for f in k.get("do", ())]; return " | ".join(FELT.misses(sc))


# ------------------------------------------------------------------ 1. the counts on the answer
def test_a_script_that_keeps_every_count_has_no_miss(setting):
    assert FELT.misses(_script()) == []


def _views(sc, old, new):
    for s in sc["shots"]:
        if s["view"] in old: s["view"] = new


@pytest.mark.parametrize("name, do, word", [
    ("five rungs", lambda sc: (sc.update(rungs=sc["rungs"][:5], worst=4), [s.update(rung=min(5, s["rung"])) for s in sc["shots"]]), "5 rungs"),
    ("a rung without its cause", lambda sc: sc["rungs"][3].update(worse=""), "rung 4 does not say why"),
    ("danger comes late", lambda sc: [s.update(seen="a wide green field under the sun", move="grass bends") for s in sc["shots"][:2]], "shot 1 does not show his body"),
    ("too few own eyes", lambda sc: _views(sc, ("own-eyes-down", "own-hands"), "medium"), "own-eyes"),
    ("too few extreme closes", lambda sc: _views(sc, ("extreme-close",), "medium"), "extreme-close"),
    ("three shots without a body", lambda sc: [sc["shots"][i].update(seen="grain pouring from a steel spout") for i in (5, 9, 13)], "without a body"),
    ("a simile", lambda sc: sc["shots"][5].update(say="it grips like a fist."), "like a"),
    ("other clothes", lambda sc: sc["shots"][9].update(seen="the man in a grey raincoat, corn at his thighs"), "raincoat"),
    ("too few words", lambda sc: [s.update(say=" ".join(s["say"].split()[:2])) for s in sc["shots"]], "words"),
    ("no held breath before the worst", lambda sc: sc["shots"][19].update(say="and it takes"), "without words"),
    ("the worst comes too early", lambda sc: sc.update(worst=3), "at most 15%"),
    ("no release", lambda sc: (sc.update(worst=7), sc["shots"][19].update(say="hold on"), sc["shots"][23].update(say="")), "release"),
    ("nine words in a shot", lambda sc: sc["shots"][6].update(say="The corn fills every single gap that you leave"), "9 words"),
    ("21 shots", lambda sc: sc.update(shots=sc["shots"][:21]), "21 shots"),
    ("a posed man", lambda sc: sc["shots"][3].update(seen="the man standing calmly in corn"), "calm"),
    ("a gauge that turns back", lambda sc: sc["rungs"][2].update({"from": 5, "to": 3}), "gauge"),
    ("a view nobody knows", lambda sc: sc["shots"][3].update(view="drone"), "drone"),
    ("the film jumps back a rung", lambda sc: sc["shots"][12].update(rung=1, cam="1a"), "goes back"),
    ("an effect nobody knows", lambda sc: sc["rungs"][2].update(fx="lens flare"), "lens flare"),
])
def test_each_count_is_named_when_it_is_missed(setting, name, do, word):
    said = _misses(do=[do]); assert word in said, f"{name}: {said or 'nothing missed'}"


# ------------------------------------------------------------------ 2. the road: the order, the script as the road reads it, one rewrite, held
@pytest.fixture
def felt_on(monkeypatch, setting): setting("FELT_FORM_ON", "TRUE"); monkeypatch.setattr(G, "d_clip_s", lambda now=None: 14 * LK.clip_s())      # a month that pays a Short 14 clips


def test_the_felt_form_ships_off_and_is_form_d_only(setting):
    assert core.DEFAULTS["FELT_FORM_ON"][0] == "FALSE" and not FELT.on("D")
    setting("FELT_FORM_ON", "TRUE"); assert FELT.on("D") and not FELT.on("A") and not FELT.on("")


def test_the_writer_is_ordered_an_event_and_none_of_the_five_list_rules(felt_on):
    b = FMT.short_brief("D"); assert b == FELT.brief() and b.isascii()
    for w in ("ONE accident happening to one man", "BODY LADDER", "THE SWAP TEST", "6 to 8 RUNGS", "extreme-close", "own-eyes-down", "RECIPE", '"worst"', '"gauge"'): assert w in b, w
    for w in ("told along a COUNT", "One picture a SCENE", "one scene for each step", "at least one scene in four", "ONE sentence of 8 to 12 words", "the camera holds still", "The numbers live in the labels"): assert w not in b, w
    assert "{" not in b.split("JSON only:")[0], "a number of the order was not filled in"
    assert FMT.short_tokens("D") >= 7000      # the answer is 28 shots long, not 16 lines


def test_the_openers_of_the_last_shorts_reach_the_order(felt_on):
    assert "'if you fall'" in FMT.short_brief("D", avoid=["if you fall"]) and FMT.short_brief("D", avoid=["if you fall"]).startswith(FELT.brief()[:4000])


def test_the_road_reads_a_felt_script_as_its_rungs_in_the_order_they_are_said(felt_on):
    sc = FELT.carry(_script()); b = sc["beats"]
    assert len(b) == 7 and [x["role"] for x in b] == ["condition"] + ["count"] * 5 + ["ending"] and " ".join(FMT.short_lines(sc)) == FELT.text(sc)
    assert FMT.short_kept_report(sc, "D")["problems"] == [] and SH.valid(sc, "D") == [] and FELT.carry(sc)["beats"] == b      # carried twice = once
    assert SH.valid({"title": "What if?", "beats": b}, "D") and SH.valid(FELT.carry(dict(_script(), shots=[])), "D") and SH.valid("no", "D")      # a list of lines, an empty film, no object


def test_the_seat_names_the_misses_and_not_the_lists_own_rules(felt_on):
    sc = FELT.carry(_script()); assert SEAT.script_issues(sc, "D") == [], SEAT.script_issues(sc, "D")
    sc = _script(); sc["shots"][5]["say"] = "it grips you like a fist."; r = SEAT.script_issues(FELT.carry(sc), "D")
    assert len(r) == 1 and r[0].startswith("THE FILM: ") and "like a" in r[0], r


def _written(monkeypatch, answers):
    """shorts2.write with the model's answers scripted: every request it sends, and what came of them."""
    asked = []; left = list(answers)
    def many(calls): asked.extend(calls); return [copy.deepcopy(left.pop(0)) for _ in calls]
    def one(role, system, prompt, **k): asked.append(dict(role=role, system=system, prompt=prompt, **k)); return copy.deepcopy(left.pop(0))
    monkeypatch.setattr(M, "ask_many", many); monkeypatch.setattr(M, "ask", one); monkeypatch.setattr(R2, "jury", lambda items, *a, **k: (asked.append({"jury": items, "rubric": a[0]}), (0, {}))[1])
    return SH.write({"premise": "What if you fell into a corn silo?"}, "D", "", "SHFELTW", []), asked


def test_a_miss_is_sent_back_once_named_and_then_the_short_is_held(monkeypatch, setting, felt_on):
    setting("SHORTS_VARIANTS", "1"); bad = _script(); bad["shots"][5]["say"] = "it grips you like a fist."
    sc, asked = _written(monkeypatch, [bad, bad, bad, bad]); w = [a for a in asked if a.get("role") == "short_writer"]
    assert [a["fake_key"] for a in w] == ["short_script", "short_fix"] and "no 'like a'" in w[1]["prompt"] and '"rungs"' in w[1]["prompt"], [a["fake_key"] for a in w]
    assert all(a["system"].startswith(FELT.brief()[:4000]) for a in w)
    st, why = CON.p_short_story({"short": {"script": sc, "format": "D"}}); assert st == CON.FAIL and "like a" in why
    sc, asked = _written(monkeypatch, [bad, _script()]); assert FELT.misses(sc) == [] and sc["beats"]
    st, why = CON.p_short_story({"short": {"script": sc, "format": "D"}}); assert st == CON.PASS and "worst" in why, why


def test_the_jury_sees_the_pictures_beside_the_words(monkeypatch, setting, felt_on):
    setting("SHORTS_VARIANTS", "2"); _sc, asked = _written(monkeypatch, [_script(), _script()]); j = next(a for a in asked if "jury" in a)
    assert "my legs in corn" in j["jury"][0] and "Fall into dry corn," in j["jury"][0] and "body" in j["rubric"]


def test_the_held_road_is_not_walked_again_by_a_mend(monkeypatch, setting, felt_on):
    """One rewrite, then held: neither the free mend nor the gate's mend writes a felt script a third time."""
    monkeypatch.setattr(M, "ask", lambda *a, **k: pytest.fail("a further rewrite was asked for"))
    bad = _script(); bad["shots"][5]["say"] = "it grips you like a fist."; sc = FELT.carry(bad); held = [("short_story", "x")]
    assert SH._free_mend(sc, held, "SHFELTM", "D", "", [], {"premise": "x"}, False, []) == (sc, held)
    g = {"ok": False, "failed": held}; assert SH._gate_mend(sc, {}, {}, g, "SHFELTM", "D", "", [], "", {"premise": "x"}, False)[3] is g
    assert SHH.before_spend(sc, "D", "SHFELTM", [], {}) is sc      # its first line is no text apart from its picture: never scored, never rewritten alone


@pytest.mark.parametrize("name, do, word", [
    ("a camera longer than its clip", lambda sc: [s.update(cam="2a") for s in sc["shots"] if s["rung"] == 2], "2a"),
    ("a sentence that runs into the next rung", lambda sc: sc["shots"][7].update(say="your leg leaves behind"), "rung 2 ends inside a sentence")])
def test_what_one_clip_and_one_rung_can_carry_is_counted(name, do, word): assert word in _misses(do=[do]), _misses(do=[do])


def test_a_thing_he_is_given_is_no_change_of_clothes():
    """A film about air holds an oxygen mask; it is no part of what he wears, and no reason to hold the film."""
    assert _misses(do=[lambda sc: sc["shots"][9].update(seen="the man's lips under a clear oxygen mask, corn at his thighs")]) == ""


def test_the_order_and_the_count_know_how_many_cameras_the_month_pays(monkeypatch, felt_on):
    monkeypatch.setattr(G, "d_clip_s", lambda now=None: 12 * LK.clip_s()); assert FELT.cams() == 12 and "at most 12 cameras" in FMT.short_brief("D")
    sc = FELT.carry(_script()); assert sc["cams_most"] == 12; r = " ".join(FELT.misses(sc)); assert "14 cameras" in r and "at most 12" in r and "fewer rungs" in r, r      # the fixture has 14
    monkeypatch.setattr(G, "d_clip_s", lambda now=None: 40 * LK.clip_s()); assert FELT.cams() == 16 and FELT.misses(FELT.carry(_script())) == []


def test_a_month_that_cannot_pay_the_clips_makes_no_felt_short(monkeypatch, tmp_path, setting, felt_on):
    """Money short = fewer rungs, and under the fewest no film: never a man slid about as a still. Said before anything is paid."""
    setting("SHORT_SHEET_FILE", str(tmp_path / "sheet.png")); monkeypatch.setattr(FELT, "unchecked", lambda: ""); monkeypatch.setattr(G, "d_clip_s", lambda now=None: 9 * LK.clip_s()); why = LK.ready(); assert "9 clips" in why and "10" in why, why
    monkeypatch.setattr(G, "d_clip_s", lambda now=None: 10 * LK.clip_s()); assert LK.ready() == ""
    monkeypatch.setattr(G, "d_clip_s", lambda now=None: 1 * LK.clip_s()); setting("FELT_FORM_ON", "FALSE"); assert LK.ready() == ""


# ------------------------------------------------------------------ 3. the plan: a clip a camera, its shots cut from other seconds of it
def _voice(sc, pause=0.15, word=0.32):
    """A real-looking voice timeline of a carried script: a unit a sentence, a time a word, the hush before the flip and the held breath as FELT.breathe makes them."""
    units, t, n = [], 0.25, 0; f = FELT.flip_at(sc); k = sum(len(FELT.said(s).split()) for s in FELT.shots(sc)[:f]) if f else -1
    for x in FELT.sentences(sc):
        ws = []
        for w in x.split():
            if n == k: t += FELT.HUSH_S + FELT.HIT_S
            n += 1; ws.append({"w": w, "s": round(t, 3), "e": round(t + word - 0.01, 3)}); t += word
        units.append({"text": x, "start": ws[0]["s"], "end": ws[-1]["e"], "words": ws}); t += pause
        if sum(len(u["words"]) for u in units) == FELT.breath_at(sc): t += FELT.BREATH_S - pause      # the held breath, as FELT.breathe makes it
    return {"units": units, "duration": round(t + 0.45, 2)}


@pytest.fixture
def plan(monkeypatch, felt_on):
    monkeypatch.setattr(G, "d_clip_s", lambda now=None: 14 * LK.clip_s()); sc = FELT.carry(_script()); return sc, SH.plan(sc, _voice(sc), "D")


def test_every_shot_stands_where_its_words_are_said(plan):
    sc, pl = plan; sh = pl["shots"]; tl = _voice(sc); words = [w for u in tl["units"] for w in u["words"]]
    assert len(sh) == 29 and sh[0]["start"] == 0 and sh[-1]["src"] == "loop" and sh[-1]["end"] == pl["seconds"] and all(a["end"] == b["start"] for a, b in zip(sh, sh[1:]))
    k = 0
    for s, shot in zip(FELT.shots(sc), sh):
        n = len(FELT.said(s).split())
        if n and k: assert abs(shot["start"] + (FELT.HIT_S if s is FELT.shots(sc)[1] else 0) - words[k]["s"]) <= 0.2, (s["say"], shot["start"], words[k])      # FELT2: the flip is seen before its first word
        k += n


def test_one_picture_and_one_clip_a_camera_and_no_still(plan):
    sc, pl = plan; sh = pl["shots"][:-1]; bought = [s for s in sh if s["src"] == "picture"]
    assert len(bought) == len({s["cam"] for s in FELT.shots(sc)}) == 14 and {s["type"] for s in sh} == {"kling"} and all(s["buy"] == LK.clip_s() for s in bought)
    for s in sh:
        if s["src"] == "same":
            a = sh[s["of"]]; before = [x for x in sh[:s["i"]] if x["cam"] == s["cam"]][-1]; assert a["src"] == "picture" and a["cam"] == s["cam"] and not s["buy"] and s["at"] > (before.get("at") or 0) and s["zoom"] != before.get("zoom", 1.0), s      # other seconds, other framing
    assert all((s["i"] in {x["of"] for x in sh if x["src"] == "same"}) for s in bought)      # ... used by 2 shots or more


def test_the_plan_meets_the_film_judges_pace(plan):
    sc, pl = plan; r = AB.pace_report(pl, "D"); assert r["in_pace"] and r["problems"] == [] and all(s["cam"] for s in pl["shots"][:-1]), r


def test_the_clips_of_the_opening_and_of_the_worst_rung_are_the_bought_ones(monkeypatch, felt_on):
    monkeypatch.setattr(FELT, "free", lambda: True); sc = FELT.carry(_script()); sh = [s for s in SH.plan(sc, _voice(sc), "D")["shots"] if s["src"] == "picture"]
    assert all(s["maker"] == ("paid" if s["start"] < 10 or s["beat"] == 5 else "free") for s in sh) and {s["maker"] for s in sh} == {"paid", "free"}, [(s["start"], s["maker"]) for s in sh]
    monkeypatch.setattr(FELT, "free", lambda: False); monkeypatch.setattr(G, "d_clip_s", lambda now=None: 14 * LK.clip_s()); assert {s["maker"] for s in SH.plan(sc, _voice(sc), "D")["shots"] if s["src"] == "picture"} == {"paid"}


def test_a_man_is_never_a_still_slid_by_depth(monkeypatch, plan):
    """The two roads that turned a paid clip into a slid still (a picture nobody read, the trial's money) hold a felt Short instead."""
    sc, pl = plan
    with pytest.raises(SH.PictureHeld, match="still"): AB.as_still(pl["shots"], pl["shots"][4])
    monkeypatch.setattr(G, "trial_clips", lambda n, inr, sounds=0.0: 9)
    with pytest.raises(SH.PictureHeld): SH._trial_clips("SHFELTT", pl, pl["shots"])
    assert {s["type"] for s in pl["shots"]} == {"kling"}
    assert SH._neighbour(pl["shots"][4], {"order": [0, 1, 4], "passed": {0, 1}}) is None      # no stand-in beside the picture it was taken from


# ------------------------------------------------------------------ 4. what the pictures and the clips are asked with, and what the eye asks
LONG = "Corn packed hard around both my thighs, my two fists clawing at one knee that will not come, kernels pouring into the gap behind it, my shins gone, the steel wall of the silo close on both sides of me"

def test_a_picture_is_ordered_force_and_body_first_then_gear_then_light(plan):
    sc, pl = plan
    for s in pl["shots"][:-1]:
        t = LK.words(s); seen, gear, light = (LK.plain(x) for x in (s["picture"], FELT.worn_here(s), s["felt"]["light"]))      # FELT2: an extreme close-up names only the piece that is in it
        assert 0 == t.find(seen) < t.find(gear) < t.find(light) < t.find("game-engine"), t      # the look's words are the rest
        assert len(t) <= SK.TEXT_MOST and "reference sheet" in t and "9:16" in t and t.isascii(), (len(t), t)
    down, close = (next(LK.words(s) for s in pl["shots"] if s["felt"]["view"] == v) for v in ("own-eyes-down", "extreme-close")); assert "his own eyes" in down and "fills" in close and "his own eyes" not in close


def test_the_first_three_are_never_cut_and_a_correction_stands_before_them(plan):
    _sc, pl = plan; s = dict(pl["shots"][3], picture=LONG); s["felt"] = dict(s["felt"], gear="a white space suit with a round clear helmet, thick white gloves, white boots and a grey pack on the back, one blue stripe on each arm", light="one shaft of hard white light from the hatch through thick yellow dust, everything else in brown shade")
    show = "His thighs squeezed by the corn from both sides, " * 3; asked = []
    from whatifs import sellers as SL
    door, SL.buy = SL.buy, lambda kind, text, *a, **k: asked.append(text)
    try: LK.buyer(s, "sheet.png")(LK.words(s) + SH.PICTURE_NOT_SHOWN.format(picture=LONG) + SH.PICTURE_SIMPLE, "f.png", "SHFELTP", first=f"{show[:158]}.")
    finally: SL.buy = door
    t = asked[0]; assert t.startswith(LK.plain(show[:150])) and all(LK.plain(x) in t for x in (LONG, s["felt"]["gear"], s["felt"]["light"])) and len(t) <= SK.TEXT_MOST and "9:16" in t, (len(t), t)


def test_a_clip_is_asked_with_the_moves_of_its_shots_in_their_order_and_no_still_camera(plan):
    sc, pl = plan; a = next(s for s in pl["shots"] if s["src"] == "picture" and s["i"]); mine = [s for s in FELT.shots(sc) if s["cam"] == a["cam"]]
    mine[0]["move"], mine[1]["move"] = "his fists haul one knee up", "the other leg drops deeper"; pl = SH.plan(sc, _voice(sc), "D"); t = LK.clip_words(pl["shots"][a["i"]])
    assert 0 <= t.find("fists haul") < t.find("drops deeper") and "already begun" in t and "camera holds still" not in t and "no text" in t and t.isascii() and len(t) <= SK.TEXT_MOST, t


@pytest.mark.parametrize("answer, ok, word", [
    ({"part": "both thighs", "force": "corn pressing", "seen": True, "posed": False, "clean": True, "why": "fine", "show": ""}, True, ""),
    ({"part": "whole man", "force": "none", "seen": False, "posed": False, "clean": True, "why": "corn lies flat", "show": "corn squeezing both thighs"}, False, "corn squeezing both thighs"),
    ({"part": "both thighs", "force": "corn pressing", "seen": True, "posed": True, "clean": True, "why": "he looks at us", "show": ""}, False, "knees"),
    ({"part": "both thighs", "force": "corn"}, None, "")])
def test_the_eye_asks_which_part_which_force_is_it_seen_and_is_he_calm(monkeypatch, tmp_path, plan, answer, ok, word):
    _sc, pl = plan; s = next(x for x in pl["shots"] if x["beat"] == 1); img = tmp_path / "f.png"; img.write_bytes(b"\x89PNG"); asked = []
    monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, **k: (asked.append(prompt), dict(answer))[1])
    r = SH._picture_eye(str(img), "x", s["picture"], "SHFELTE", shot=s); q = asked[0]
    for w in ("part of", "force", "posed", "calm", s["felt"]["force"], s["felt"]["part"]): assert w in q, w
    if ok is None: assert r is None
    else: assert r["ok"] is ok and word in r["show"] and set(r) >= {"ok", "shows", "clean", "why", "show"}, r      # a posed man is a fault even when everything else is right


def test_a_picture_written_anew_keeps_the_body_and_the_force(monkeypatch, plan):
    sc, pl = plan; s = pl["shots"][5]; asked = []; monkeypatch.setattr(SH, "_budget_ok", lambda e: (True, ""))
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: (asked.append(system), {"picture": ""})[1])
    SH._picture_road(sc, s, "f5.png", "x", s["picture"], "x", "SHFELTA", 720, 1280, {"order": [], "passed": set()}, None)
    assert "no hands or faces close up" not in asked[0] and "the same part of his body" in asked[0] and "the same force" in asked[0], asked


def test_the_held_breath_is_made_in_the_voice_before_the_worst_rung(tmp_path, felt_on):
    """One hole under a second, by code: the wav and every time after it move together; a voice without the form is left as it is."""
    import numpy as np, soundfile as sf
    sc = FELT.carry(_script()); units, t = [], 0.25
    for x in FELT.sentences(sc):
        ws = [{"w": w, "s": round(t + .32 * i, 3), "e": round(t + .32 * i + .31, 3)} for i, w in enumerate(x.split())]; units.append({"text": x, "start": ws[0]["s"], "end": ws[-1]["e"], "words": ws}); t = ws[-1]["e"] + 0.15
    sr = 24000; d = round(t + 0.4, 3); a = np.zeros(int(d * sr))
    for u in units: a[int(u["start"] * sr):int(u["end"] * sr)] = 0.3
    wav = str(tmp_path / "v.wav"); sf.write(wav, a, sr, subtype="PCM_16"); v = {"wav": wav, "timeline": {"units": units, "duration": d}, "seconds": d}
    got = FELT.breathe(dict(v), sc); us = got["timeline"]["units"]; k = next(i for i, u in enumerate(us) if u["text"].endswith("nothing moves.")); hole = us[k + 1]["start"] - us[k]["end"]
    assert sc["shots"][19]["say"] == "" and abs(hole - FELT.BREATH_S) < 0.01 and hole < 1, (hole, us[k])
    b, _ = sf.read(got["wav"]); assert abs(len(b) / sr - got["seconds"]) < 0.01 and abs(got["seconds"] - d - (FELT.BREATH_S - 0.15) - (FELT.HUSH_S + FELT.HIT_S - 0.01)) < 0.01 and got["timeline"]["duration"] == got["seconds"]
    assert np.abs(b[int((us[k]["end"] + .02) * sr):int((us[k + 1]["start"] - .02) * sr)]).max() < 0.01 and np.abs(b[int((us[k + 1]["start"] + .02) * sr)]) > 0.2 and us[k + 1]["words"][0]["s"] == us[k + 1]["start"]
    assert FELT.breathe(got, sc) == got and FELT.breathe(dict(v), {"beats": []})["seconds"] == d      # made once; no felt script: nothing


def test_a_first_picture_too_dark_is_made_again_with_its_light_words_and_the_view_is_never_spoiled(plan):
    """The words other steps put behind a picture (clear light for frame 1) reach a felt order behind its first three; the ones that would push his hands out of the frame do not."""
    _sc, pl = plan; s = next(x for x in pl["shots"] if x["felt"]["view"] == "own-hands"); t = LK._fit(s, SH.FIRST_LIGHT + SH.PICTURE_NOT_CLEAN + SH.PICTURE_SIMPLE + SH.PICTURE_NOT_SHOWN.format(picture=s["picture"]), "", True)[0]
    assert "lit brightly and clearly" in t and t.find(LK.plain(s["felt"]["light"])) < t.find("lit brightly") and "out of the frame" not in t and "out of frame" not in t and "five fingers" in t and t.count(LK.plain(s["picture"])) == 1 and "9:16" in t, t


# ------------------------------------------------------------------ 5. the screen, the free effects and the sound
def _events(path):
    def sec(x): h, m, s = x.split(":"); return int(h) * 3600 + int(m) * 60 + float(s)
    return [(sec(r[1]), sec(r[2]), r[3], re.sub(r"\{[^}]*\}", "", r[9]).strip()) for r in (ln.split(",", 9) for ln in open(path, encoding="utf-8").read().splitlines() if ln.startswith("Dialogue:"))]


def test_the_screen_holds_one_caption_and_one_gauge_and_nothing_else(tmp_path, plan):
    """The ruling's own test: at most two text events live at any moment of the .ass file; the top line is gone at 2.8 s; the gauge reads what the rung on screen says."""
    sc, pl = plan; ev = _events(AB.ass(_voice(sc), str(tmp_path / "c.ass"), pl, 1080, 1920)); styles = {e[2] for e in ev}
    assert styles == {"Top", "Cap", "Gauge"} and max(e[1] for e in ev if e[2] == "Top") <= 2.8 + 1e-6 and min(e[0] for e in ev if e[2] == "Gauge") >= 2.8 - 1e-6, styles
    for k in range(int(pl["seconds"] * 20)): live = [e for e in ev if e[0] - 1e-6 <= k / 20 + 0.01 < e[1] - 1e-6]; assert len(live) <= 2 and len({e[2] for e in live}) == len(live), (k / 20, live)
    name = sc["gauge"]["name"].upper(); g = [e for e in ev if e[2] == "Gauge"]; assert all(e[3].startswith(name + "\\N") for e in g), g[:3]      # FELT2: its name in a small line over its figure
    for n, r in enumerate(sc["rungs"]):
        a, b = min(s["start"] for s in pl["shots"][:-1] if s["beat"] == n), max(s["end"] for s in pl["shots"][:-1] if s["beat"] == n); lo, hi = sorted((float(r["from"]), float(r["to"])))
        v = [float(re.search(r"(-?[\d,.]+)", e[3][len(name):]).group(1).replace(",", "")) for e in g if a - 1e-6 <= e[0] and e[1] <= b + 0.02]; assert (v or n == 0) and all(lo - 1e-6 <= x <= hi + 1e-6 for x in v), (n + 1, v, lo, hi)
    assert any(e[0] < pl["loop_at"] + 0.3 and e[1] > pl["seconds"] - 0.1 and str(sc["rungs"][0]["from"]) in e[3].replace(",", "") for e in g)      # over the loop's picture (the first one again) the first value again


def test_the_effects_come_from_the_closed_list_and_never_darken_the_first_frame(plan):
    sc, pl = plan; fx = {}
    for s in pl["shots"]: fx.setdefault(pl["felt"]["rungs"][s["beat"]]["fx"], []).append((s["i"], FELT.effect(s, pl, 1080, 1920)))
    assert all(FELT.effect(s, dict(pl, felt=dict(pl["felt"], rungs=[dict(r, fx=k) for r in pl["felt"]["rungs"]])), 1080, 1920) == "" for s in (pl["shots"][0], pl["shots"][-1]) for k in ("flash", "black", "darken", "tunnel"))
    for k, w in (("darken", "eq=brightness"), ("tunnel", "vignette"), ("shake", "crop"), ("flash", "white"), ("black", "black")):
        q = dict(pl, felt=dict(pl["felt"], rungs=[dict(r, fx=k) for r in pl["felt"]["rungs"]])); mine = [s for s in pl["shots"] if s["beat"] == 3]; t = [FELT.effect(s, q, 1080, 1920) for s in mine]
        assert (w in t[-1] and not any(t[:-1])) if k == "tunnel" else w in t[0] and (all(w in x for x in t) if k in ("darken", "shake") else not any(t[1:])), (k, t)      # the sight closes in the rung's last shot: a rung in the dark shows no cuts
    assert FELT.effect(pl["shots"][9], dict(pl, felt=dict(pl["felt"], rungs=[dict(r, fx="none") for r in pl["felt"]["rungs"]])), 1080, 1920) == "" and FELT.effect({"i": 3, "beat": 0}, {}, 1080, 1920) == ""


def test_an_effect_is_seen_on_the_joined_picture_and_is_no_extra_cut(tmp_path, plan):
    import subprocess, cv2
    from whatifs import filmjudge as FJ
    _sc, pl = plan; W, H = 270, 480; a, b = tmp_path / "a.mp4", tmp_path / "b.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=270x480:r=30:d=2", "-f", "lavfi", "-i", "anullsrc", "-shortest", "-pix_fmt", "yuv420p", str(a)], check=True)
    def at(path, n): c = cv2.VideoCapture(str(path)); c.set(cv2.CAP_PROP_POS_FRAMES, n); return c.read()[1].astype(float)
    s = dict([x for x in pl["shots"][:-1] if x["beat"] == 3][0]); s.update(end=s["start"] + 2.0); pl = dict(pl, shots=[x for x in pl["shots"] if x["beat"] != 3] + [s]); sound = tmp_path / "s.wav"; import numpy as np, soundfile as sf; sf.write(str(sound), np.zeros(192000), 48000); plain = at(a, 1).mean()
    ass = str(tmp_path / "e.ass"); open(ass, "w").write("[Script Info]\\nPlayResX: 270\\nPlayResY: 480\\n[V4+ Styles]\\n[Events]\\n".replace("\\n", "\n"))
    from whatifs import specials as SP
    old, SP._vsize = SP._vsize, lambda: (W, H)
    try:
        for k in ("flash", "black", "tunnel", "darken", "shake"):
            q = dict(pl, felt=dict(pl["felt"], rungs=[dict(r, fx=k) for r in pl["felt"]["rungs"]])); SH._assemble([s, dict(s, loop=True)], [str(a)] * 2, str(sound), ass, AB.fonts_dir(), str(b), 4.0, pl=q); one, late = at(b, 1), at(b, 40); jump = lambda n: abs(at(b, n + 1) - at(b, n)).mean()
            if k == "flash": assert one.mean() > 235 and abs(at(b, 4).mean() - plain) < 25
            if k == "black": assert one.mean() < 20 and abs(late.mean() - plain) < 25
            if k == "darken": assert late.mean() < 0.8 * plain
            if k == "tunnel": assert late[:40, :40].mean() < 0.4 * at(a, 40)[:40, :40].mean() and late[220:260, 115:155].mean() > 0.6 * at(a, 40)[220:260, 115:155].mean()
            if k == "shake": assert jump(2) > 2 * jump(40)      # a blow at the cut, over before the next one (a shaking picture hides the cut after it)
            assert all(c < 0.6 or abs(c - 2.0) < 0.05 for c in FJ._cuts(str(b))), (k, FJ._cuts(str(b)))      # what it adds to the judge's cuts stands at the rung's own cut
    finally: SP._vsize = old


@pytest.mark.parametrize("said, kind", [("thin hiss of escaping air", "hiss"), ("corn rushing, then muffled", "roar"), ("stone cracking under his feet", "crack"), ("huge body hitting stone", "boom"), ("heartbeat pounding, then fading", "heart"),
                                        ("knees creaking, stones grinding", "creak"), ("air pressed out, slabs groaning", "hiss"), ("deep water roar", "roar"), ("", "boom")])
def test_a_sound_cue_is_what_the_rung_says(said, kind):
    import numpy as np
    assert FELT.cue_kind(said) == kind; x = FELT.cue(kind, "s", 24000); assert 0.4 <= len(x) / 24000 <= 1.0 and np.isfinite(x).all() and 0.5 <= np.abs(x).max() <= 1.0


def test_each_rung_has_its_cue_the_voice_gives_way_and_the_hole_is_silent(tmp_path, plan):
    import numpy as np, soundfile as sf
    sc, pl = plan; sr = 24000; n = int(pl["seconds"] * sr); rng = np.random.default_rng(1); tl = _voice(sc); v = np.zeros(n)
    for u in tl["units"]: v[int(u["start"] * sr):int(u["end"] * sr)] = 0.1 * rng.standard_normal(int(u["end"] * sr) - int(u["start"] * sr))
    bed, voice = str(tmp_path / "bed.wav"), str(tmp_path / "v.wav"); sf.write(bed, AB.BED_RMS * rng.standard_normal(n), sr); sf.write(voice, v, sr)
    b2, v2 = FELT.score(bed, voice, pl, str(tmp_path)); B, V = sf.read(b2)[0], sf.read(v2)[0]; assert b2 != bed and v2 != voice and len(B) == n
    def rms(x, a, b): return float(np.sqrt(np.mean(x[int(a * sr):int(b * sr)] ** 2))) + 1e-9
    starts = [x["start"] for x in pl["scenes"]]; assert [c["at"] for c in FELT.cues(pl)] == [pl["shots"][1]["start"]] + starts[1:]      # FELT2: the hit of the flip, then a cue a rung
    for c in FELT.cues(pl)[1:]:      # on its own layer every cue second stands 6 dB over the two before it, and the voice gives way under it
        at = c["at"]; assert 20 * np.log10(rms(B, at, at + 1) / rms(B, at - 2, at)) >= 6, c
        assert rms(V, at + .02, at + .3) < 0.6 * max(1e-3, rms(v, at + .02, at + .3)) or rms(v, at + .02, at + .3) < 1e-3
    a, b = FELT.hole(pl); assert 0.5 < b - a < 1.0 and abs(b - starts[pl["felt"]["worst"] - 1]) < 0.25 and rms(B, a + .06, b - .02) < 0.02 * AB.BED_RMS
    mix = AB.mix(b2, v2, str(tmp_path / "m.wav")); M_, r = sf.read(mix); M_ = M_.mean(1); at = starts[pl["felt"]["worst"] - 1]; assert 20 * np.log10(rms(M_, at, at + 1) / rms(M_, at - 2, at)) >= 6      # the ruling's own test, on the whole mix, at the worst rung
    assert pl["sounds"]["skip"] and not pl["sounds"].get("hits")      # the cue is the hit: no second one of the house's under it
    assert FELT.score(bed, voice, {"scenes": []}, str(tmp_path)) == (bed, voice)


def test_the_helmet_of_a_suit_with_a_visor_is_its_gear():
    def dress(gear): return lambda sc: (sc.update(gear=gear), [s.update(seen="the man inside his helmet, corn at his thighs") for s in sc["shots"][9:10]])
    assert "helmet" not in _misses(do=[dress("white space suit with a clear round visor, grey t-shirt, jeans, white trainers")]) and "helmet" in _misses(do=[dress("grey t-shirt, jeans, white trainers")])


@pytest.mark.parametrize("word", [0.30, 0.345, 0.385])
def test_a_slower_or_a_quicker_guide_never_costs_the_film(monkeypatch, felt_on, word):
    """The guide says 2.6 to 3.2 words a second (the judge's own band): the plan cuts the longest shots of a slow one once more, closer, in the same clip - nothing paid, no Short held after its voice is."""
    sc = FELT.carry(_script()); tl = _voice(sc, 0.1, word); pl = SH.plan(sc, tl, "D"); r = AB.pace_report(pl, "D"); sh = pl["shots"][:-1]; assert r["in_pace"] and r["problems"] == [], (word, r)
    assert len({s["cam"] for s in sh if s["src"] == "picture"}) == 14 == sum(1 for s in sh if s["src"] == "picture") and [s["i"] for s in pl["shots"]] == list(range(len(pl["shots"]))) and all(max(z := (s["zoom"], sh[s["i"] - 1].get("zoom", 1.0))) / min(z) >= AB.VIEW_ZOOM - 1e-6 for s in sh if s["src"] == "same" and sh[s["i"] - 1]["cam"] == s["cam"])
    assert " ".join(s["said"] for s in sh if s["said"]) == FELT.text(sc) and sum(1 for s in sh if not s["said"]) == 1 and len(sh) >= 28 and max(s["slow"] for s in sh) <= 1.3


def test_the_place_has_its_room_in_the_films_of_the_order():
    """The six films' own words (the two kept for offline): every picture is told where he is, inside the seller's 900 characters."""
    import json
    lost = []
    for f in json.load(open("whatifs/data/felt_offline.json", encoding="ascii")):
        rs = {r["n"]: r for r in f["rungs"]}
        for s in f["shots"]:
            r = rs[s["rung"]]; t, gone = FELT.order({"picture": s["seen"], "felt": {"view": s["view"], "gear": f["gear"], "worn": r.get("gear"), "light": r["light"], "place": f["place"], "force": r["force"], "part": r["part"]}})
            assert LK.plain(s["seen"]).rstrip(".") in t and len(t) <= SK.TEXT_MOST and t.count("game-engine") == 1; lost += [(s["n"] if "n" in s else s["seen"][:30], x[:40]) for x in gone]
    assert not lost, lost


def test_the_gauge_has_a_short_name_and_the_top_line_one_page(tmp_path, plan):
    """SEEN on the first joined film: 'CORN ABOVE YOUR SOLES 12 inches' was too small to read on a phone, and the top line was cut into two pages."""
    assert "gauge" in _misses(do=[lambda sc: sc["gauge"].update(name="Corn above your soles")]) and "14 letters" in FELT.ORDER
    sc, pl = plan; pl["promise"]["text"] = "The corn that climbs you"; ev = _events(AB.ass(_voice(sc), str(tmp_path / "c.ass"), pl, 1080, 1920)); top = [e for e in ev if e[2] == "Top"]
    assert len(top) == 1 and top[0][0] == 0 and top[0][3].replace("\\N", " ") == "THE CORN THAT CLIMBS YOU", top
    pl["felt"]["gauge"] = {"name": "Corn", "unit": "inches"}; assert all(g[2].isupper() for g in FELT.gauge(pl)); pl["felt"]["gauge"] = {"name": "Depth", "unit": "m"}; assert FELT.gauge(pl)[0][2].endswith(" m")


def test_a_felt_films_scenes_are_its_rungs_and_an_effect_is_no_scene(monkeypatch, plan):
    sc, pl = plan; st = [x["start"] for x in pl["scenes"]]; pl["felt"]["rungs"][2]["fx"], pl["felt"]["rungs"][3]["fx"] = "flash", "black"; cuts = sorted([s["start"] for s in pl["shots"][1:-1]] + [st[2] + 0.1, st[3] + 0.5])
    monkeypatch.setattr(AB, "cuts_of", lambda path, until, strength=False: [(c, 0.3) for c in cuts if c < until]); r = AB.scenes_report("x.mp4", pl, "D"); assert r["problems"] == [] and r["found"] == len(sc["rungs"]) == 7, r
    monkeypatch.setattr(AB, "cuts_of", lambda path, until, strength=False: [(c, 0.3) for c in cuts if c < until and c != st[4]]); assert "is missing" in " ".join(AB.scenes_report("x.mp4", pl, "D")["problems"])


def test_the_second_rung_begins_inside_the_opening_whatever_the_guides_pace(monkeypatch, felt_on):
    """The opening holds at least three bought clips before second 9 (SHORT_OPEN_FLOOR, as it was): rung 1 has two cameras, so rung 2 begins before second 9 even when the guide speaks at 2.6 words a second."""
    assert "at most 22 words" in FELT.ORDER and "rung 1 says" in _misses(do=[lambda sc: sc["shots"][1].update(say=sc["shots"][1]["say"] + " and it never once stops for you at all")])
    sc = FELT.carry(_script()); assert sum(len(FELT.said(s).split()) for s in sc["shots"] if s["rung"] == 1) <= 22; pl = SH.plan(sc, _voice(sc, 0.12, 0.38), "D"); r = AB.pace_report(pl, "D"); assert pl["open"]["clips"] >= 3 and r["problems"] == [], r


def test_the_months_sum_counts_one_picture_and_one_clip_a_camera(monkeypatch, setting):
    from whatifs import costguard as CG
    monkeypatch.setattr(G, "d_clip_s", lambda now=None: 12 * LK.clip_s()); old = CG.short_shots("D"); assert old[0] == 12 and old[2] > 20
    setting("FELT_FORM_ON", "TRUE"); n, per, pics, sec = CG.short_shots("D"); assert (n, per, pics) == (12, LK.clip_s(), 13) and sec == old[3]          # one more try of frame 1
    for f in json.load(open("whatifs/data/felt_offline.json", encoding="utf-8")):
        sc = FELT.carry(f); assert FELT.misses(sc) == []; pl = SH.plan(sc, _voice(sc), "D"); assert sum(1 for s in pl["shots"] if s["src"] == "picture") <= n                         # the plan never holds more than was counted


def test_a_picture_is_told_to_keep_his_face_out_of_the_words(felt_on):
    """One caption line stands at two thirds of the height and the gauge at the top: the face, and the part that fills the frame, are ordered between them - and it still fits in 900 characters."""
    for v in ("medium", "extreme-close"): assert "in the upper half" in FELT.FRAMES[v], v
    for f in json.load(open("whatifs/data/felt_offline.json", encoding="utf-8")):
        sc = FELT.carry(f); pl = SH.plan(sc, _voice(sc), "D"); hit = [s for s in pl["shots"] if s["src"] == "picture" and s["felt"]["view"] in ("medium", "extreme-close")]
        t = [FELT.order(s)[0] for s in hit]; assert hit and all(FELT.FRAMES[s["felt"]["view"]] in x and len(x) <= 900 for s, x in zip(hit, t)), [len(x) for x in t]


def test_the_shake_leaves_the_films_first_cut_alone(plan):
    """MEASURED 23 Dec 2026 on a whole joined film: with the blow on it the first cut read 0.29 and was no cut for the film judge (0.30), without it 0.32 - and one unread first cut holds the whole Short."""
    _sc, pl = plan; pl["felt"]["rungs"][0]["fx"] = "shake"; first = [s for s in pl["shots"] if s["beat"] == 0]
    e = [bool(FELT.effect(s, pl, 1080, 1920)) for s in first]; assert e[0] and not e[1] and all(e[2:]) and len(e) > 2, e
