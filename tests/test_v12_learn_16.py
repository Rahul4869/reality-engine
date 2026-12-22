"""v12 B8 step 16 - miss 279 (P31, P-F; hand-over (ix)): the strong blind judge of the drawn scenes. A model of another family is shown the candidate
pictures of a drawn moment unnamed and in an order no maker can steer, with the sentences heard, and picks the picture that SHOWS the middle sentence or
none (the still); a judge that cannot look never lets a free scene through; past the cap of judged moments no free scene is used; check drawn_plan fails a
free scene that reached the plan without a look; the Director's own card meets the spoken lines before the code draws a scene from it. No clock, no
unseeded randomness."""
import copy, json, os
import numpy as np
import cv2
import pytest, time_machine
from whatifs import allin as AI, core, drawn as DRAWN, scenes as SCN, media as MD, models as MDL, costguard as CG, governor as G, clips as CL
from tests import conftest as CF, paid_calls as PC

G_COUNT = {"kind": "counter", "label": "Pillows airborne", "from": 0, "to": 8_000_000_000, "unit": ""}
LINES = ["You wake up and the pillows are gone.", "Eight billion pillows rise over every city tonight.", "You watch them go.", "Then the sky fills up.",
         "Eight billion pillows rise again over the sea.", "You hold on.", "Eight billion pillows rise one last time.", "The end."]
EP = "EP203112010001"
NONE_WHY = "the judge found no picture that shows the sentence"
FAILED = "the judge could not look"


def _units(lines=LINES): return [{"i": k, "text": t, "start": k * 4.0, "end": k * 4.0 + 3.7, "words": [], "speaker": "GUIDE"} for k, t in enumerate(lines)]


def _film(graphic_at=(1,), lines=LINES):
    units = _units(lines); shots = [{"type": "graphic", "graphic": dict(G_COUNT), "prompt": "p"} if k in graphic_at else {"type": "still", "prompt": "p"} for k in range(len(units))]
    return shots, units, units[-1]["end"] + 0.3


def _scene(variant=0): return dict(DRAWN.from_graphic(MD.clean_graphic(G_COUNT))[0], variant=variant)


def _free():
    """The scene's own free form with its bar moved - a real rearrangement the kit lays out (its last picture differs from the template's)."""
    f = copy.deepcopy(DRAWN.expand(_scene())); bar = next(it for it in f["items"] if it["id"] == "bar"); bar["at"] = [1, 4.5]; bar["span"] = [10, 0.3]
    return f


def _reply(free=True):
    r = {"template": "count", "slots": _scene()["slots"], "cues": []}
    if free: r["free"] = _free()
    return r


def _on(setting, judge="TRUE"):
    setting("DRAWN_FREE_ON", "TRUE"); setting("DRAWN_FREE_SHARE_PCT", "100"); setting("DRAWN_JUDGE_ON", judge); setting("DRAWN_SCRIPT_CHECK_ON", "FALSE")


def _go(reply, ep=EP, look=True, used=None, lines=LINES):
    shots, units, total = _film(lines=lines)
    return SCN._one(shots, units, ep, 1, total, reply, {"count": 1}, {} if used is None else used, look=look)      # last = count 1 -> this moment is variant 0


def _judge(monkeypatch, pick="A", why="planted", fail=None):
    """Plants the judge's doorway: every look is recorded (role, system, user text, the views, each picture's bytes read while the call is open)."""
    seen = []
    def look(role, system, prompt, views, **kw):
        seen.append({"role": role, "system": str(system), "prompt": prompt, "views": copy.deepcopy(views), "kw": kw,
                     "pics": [open(f, "rb").read() for v in views for f in v["frames"]]})
        if fail is not None: raise fail
        return {"pick": pick(views) if callable(pick) else pick, "why": why} if pick is not None else {"why": why}
    monkeypatch.setattr(MDL, "ask_watch", look)
    return seen


def _pic(b): return cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)


def _last_frame(rec, lines=LINES):
    """The picked scene's own last frame, 640 px wide, laid out again from the record."""
    shots, units, total = _film(lines=lines)
    sc = {k: rec[k] for k in ("template", "variant", "slots", "cues")}; sc["v"] = 1
    if "free" in rec: sc["free"] = rec["free"]
    L = SCN._lays(sc, units, 1, total); fr = DRAWN.frame(L, float(L["dur"]))
    return cv2.resize(fr, (640, max(1, int(round(fr.shape[0] * 640 / fr.shape[1])))), interpolation=cv2.INTER_AREA)


def test_none_means_the_still(setting, monkeypatch):
    _on(setting); seen = _judge(monkeypatch, pick="NONE")
    rec = _go(_reply())
    assert rec["by"] == "" and rec["why"] == NONE_WHY and "free" not in rec and len(seen) == 1
    assert rec["judge"] == {"n": len(seen[0]["views"]), "looked": True, "pick": "none", "why": NONE_WHY}
    assert len(seen[0]["views"]) == 2      # free and the writer's scene; the code's scene equals the writer's and is shown once


def test_the_judges_letter_is_mapped_back_to_its_scene(setting, monkeypatch):
    _on(setting); got = {}
    for letter in ("A", "B"):
        seen = _judge(monkeypatch, pick=letter, why="it shows the pillows rising " * 10)
        rec = _go(_reply()); assert rec["by"] in ("free", "writer") and rec["judge"]["looked"] is True and rec["judge"]["pick"] == rec["by"]
        assert len(rec["judge"]["why"]) == 160 and rec["why"] == ""      # the judge's line, cut; the record's own why as at HEAD
        k = [v["label"] for v in seen[0]["views"]].index(letter)
        assert np.array_equal(_pic(seen[0]["pics"][k]), _last_frame(rec)), letter      # the picture under the letter IS the scene that is used
        got[letter] = rec["by"]
    assert sorted(got.values()) == ["free", "writer"]      # each letter its own scene
    assert ("free" in _go(_reply())) == (got["B"] == "free")


def test_the_pictures_are_shuffled_and_unnamed(setting, monkeypatch):
    _on(setting); seen = _judge(monkeypatch, pick="A"); at_a = []
    for e in range(20):
        ep = f"EP2031120100{e:02d}"; rec = _go(_reply(), ep=ep); at_a.append(rec["by"])
        s = seen[-1]; texts = SCN._three(_units(), 1)
        assert s["role"] == "scene_judge" and s["prompt"] == "HEARD: " + json.dumps(list(texts))
        for w in ("writer", "code", "free"): assert w not in s["prompt"].lower() and w not in json.dumps([v["label"] for v in s["views"]]).lower()
        assert [v["label"] for v in s["views"]] == ["A", "B"] and all(set(v) == {"label", "frames"} for v in s["views"])
        assert [os.path.basename(f) for v in s["views"] for f in v["frames"]] == ["a.png", "b.png"]
        for b in s["pics"]:
            assert b[:8] == b"\x89PNG\r\n\x1a\n" and not any(t in b for t in (b"tEXt", b"iTXt", b"zTXt", b"eXIf")) and _pic(b).shape[1] == 640      # no name, no maker, no metadata
    assert set(at_a) == {"free", "writer"}      # over 20 episode ids the free scene is not always one letter
    assert at_a == [_go(_reply(), ep=f"EP2031120100{e:02d}")["by"] for e in range(20)]      # the order is a hash of episode, moment and candidate: the same twice


def test_a_judge_that_cannot_look_never_lets_a_free_scene_through(setting, monkeypatch):
    _on(setting); seen = _judge(monkeypatch, fail=RuntimeError("no model could look for scene_judge"))
    rec = _go(_reply())
    assert len(seen) == 1 and rec["by"] == "writer" and "free" not in rec
    assert rec["judge"] == {"n": 1, "looked": False, "pick": "writer", "why": FAILED}      # template and code scenes stand under verify, as at HEAD


def test_an_answer_outside_the_letters_is_a_failed_look(setting, monkeypatch):
    _on(setting)
    for bad in ("C", "D", "", "AB", "a b", "1", None):
        seen = _judge(monkeypatch, pick=bad); rec = _go(_reply())
        assert len(seen) == 1 and rec["by"] == "writer" and "free" not in rec and rec["judge"]["looked"] is False and rec["judge"]["why"] == FAILED, bad
    seen = _judge(monkeypatch, pick=" b "); assert _go(_reply())["judge"]["looked"] is True      # a letter of the pictures, spaced or small, is an answer
    for r in ({"pick": "D"}, {"pick": ""}, {"why": "no pick"}):
        monkeypatch.setattr(MDL, "ask_watch", lambda *a, r=r, **k: r)
        with pytest.raises(ValueError, match="no letter of the pictures"): SCN.judge(EP, 1, SCN._three(_units(), 1), [(_scene(), "writer", SCN._lays(_scene(), *_film()[1:2], 1, _film()[2]))])


def test_the_cap_of_judged_moments_holds(setting, monkeypatch):
    _on(setting); setting("DRAWN_ON", "TRUE"); setting("DRAWN_SHARE_PCT", "100"); setting("DRAWN_MIN_S", "1.0"); setting("DRAWN_JUDGE_MAX", "1")
    monkeypatch.setattr(SCN, "ask", lambda ep, wanted: {w["unit"]: dict(_reply(), unit=w["unit"]) for w in wanted}); monkeypatch.setattr(SCN, "last_used", lambda: {"count": 1})
    c = PC.watch(monkeypatch)                                       # the paid-call counter of the cost model: the judge's look is a watch of its role
    shots, units, total = _film((1, 4)); d = {}; SCN.place(shots, units, EP, d, total, True)
    recs = d["drawn"]["scenes"]
    assert c["watch:scene_judge"] == 1 and [r["judge"]["looked"] for r in recs] == [True, False]
    assert recs[1]["judge"]["why"] == "over the video's cap of judged moments" and recs[1]["by"] != "free"
    setting("DRAWN_JUDGE_MAX", "0"); c.clear(); d = {}; SCN.place(shots, units, EP, d, total, True)
    assert c["watch:scene_judge"] == 0 and not any(r["by"] == "free" for r in d["drawn"]["scenes"]) and all(r["by"] for r in d["drawn"]["scenes"])


def test_switched_off_no_judge_is_called(setting, monkeypatch):
    _on(setting, judge="FALSE"); seen = _judge(monkeypatch, pick="A")
    rec = _go(_reply())
    assert seen == [] and rec["judge"]["looked"] is False and rec["by"] == "writer"
    assert SCN.judge(EP, 1, SCN._three(_units(), 1), [(_scene(), "writer", None)]) == (0, "", False) and seen == []


def test_judge_switched_off_no_free_scene_is_used(setting, monkeypatch):
    _on(setting, judge="FALSE"); _judge(monkeypatch, pick="A")
    assert _go(_reply())["by"] == "writer"                            # R1 102 (i): judge off - index 0 is no longer the free scene, used unjudged
    _on(setting); seen = _judge(monkeypatch, pick=lambda views: "A")
    rec = _go(_reply(), look=False)                                   # over the cap: the same line drops the free candidate, and no look is paid
    assert rec["by"] == "writer" and seen == [] and rec["judge"] == {"n": 1, "looked": False, "pick": "writer", "why": "over the video's cap of judged moments"}


def test_a_free_scene_without_the_judges_pick_fails_drawn_plan(setting, monkeypatch):
    _on(setting); setting("DRAWN_ON", "TRUE"); setting("DRAWN_SHARE_PCT", "100"); setting("DRAWN_MIN_S", "1.0")
    monkeypatch.setattr(SCN, "ask", lambda ep, wanted: {1: dict(_reply(), unit=1)}); monkeypatch.setattr(SCN, "last_used", lambda: {"count": 1})
    shots, units, total = _film(); free_at = None
    for letter in ("A", "B"):
        _judge(monkeypatch, pick=letter); d = {}; out = SCN.place(shots, units, EP, d, total, True)
        if d["drawn"]["scenes"][0]["by"] == "free": free_at = (d, out)
    d, out = free_at; st, why = SCN.plan_report(out, units, d, total)
    assert st == "PASS" and why.endswith("judged 1, none 0, not looked 0"), why
    d["drawn"]["scenes"][0]["judge"]["looked"] = False
    assert SCN.plan_report(out, units, d, total) == ("FAIL", "line 1: a free scene reached the plan without the judge's pick")
    del d["drawn"]["scenes"][0]["judge"]; assert SCN.plan_report(out, units, d, total)[0] == "FAIL"      # a record with no look at all
    _judge(monkeypatch, pick="NONE"); d2 = {}; out2 = SCN.place(shots, units, EP, d2, total, True)
    assert SCN.plan_report(out2, units, d2, total) == ("PASS", "the drawn arm held: 0 of 1 explaining moments carry a scene (none; none repeats the last drawn video's), "
                                                       f"1 keep the number card: {NONE_WHY}; judged 1, none 1, not looked 0")


def test_a_directors_card_the_voice_never_says_is_not_drawn(setting, monkeypatch):
    _on(setting, judge="FALSE"); setting("DRAWN_SCRIPT_CHECK_ON", "TRUE")
    quiet = list(LINES); quiet[1] = "The pillows rise over every city tonight."      # the voice never says the card's numbers
    rec = _go(None, lines=quiet)
    assert rec["by"] == "" and rec["off_script"].startswith("a number the voice never says") and rec["judge"]["n"] == 0
    said = list(LINES); said[1] = "From 0 to 8 billion pillows airborne over every city tonight."
    rec = _go(None, lines=said); assert rec["by"] == "code" and rec["off_script"] == ""      # the card the voice says is drawn
    setting("DRAWN_SCRIPT_CHECK_ON", "FALSE"); rec = _go(None, lines=quiet)
    assert rec["by"] == "code" and rec["off_script"] == ""      # switched off: HEAD - the Director's card is drawn unchecked


def test_the_judge_is_of_another_family_than_the_writer():
    assert MDL.ROUTES["scene_judge"] == ("board_g", "judge") and "scene_judge" in CG.PRODUCTION
    judge, writer = MDL.CHAINS[MDL.ROUTES["scene_judge"][0]], MDL.CHAINS[MDL.ROUTES["scene"][0]]
    fam = {p for p, _ in judge}
    assert len(fam) == 1 and "gem_flash" not in {r for _, r in judge}          # one family, never a cheap fall-back
    assert fam.isdisjoint({writer[0][0]})                                      # never the family the writer's scenes are written by
    k = max(i for i, (p, _) in enumerate(writer) if p == writer[0][0])          # NEEDS RULING (TYPED_GJ_J4): the scene chain falls back to Gemini only after its last Claude rung
    assert all(p != writer[0][0] for p, _ in writer[k + 1:]) and all(p == writer[0][0] for p, _ in writer[:k + 1])


def test_the_judge_has_its_line_and_the_month_still_fits(setting):
    pinned = [k for d in (CF.OLD_CLIPS, CF.OLD_MOTION, CF.OLD_INSIDE, CF.OLD_VIEW, CF.OLD_STRATEGY, CF.OLD_DRAWN, CF.OLD_LOOK, CF.OLD_LIVING, CF.OLD_SCREENS, CF.OLD_V4B,
                                    CF.OLD_V4C, CF.OLD_OBS, CF.OLD_COUNCIL, CF.OLD_REPAIR, CF.OLD_LEARN) for k in d if not k.endswith("_FLIPS_DONE")] + ["FORMAT_FORCE", "LADDER_ON",
                                    "DEEP_TRIAL_ON", "CREATIVE_REVIEW_FIRST_N", "MONTH_CAP_OVERRIDES"]
    for k in pinned:
        if k in core.DEFAULTS: setting(k, core.DEFAULTS[k][0])        # the cells as the code ships them (tests/test_v12_mru1e.py's way)
    assert core.S("DRAWN_JUDGE_ON", bool) and core.S("DRAWN_SCRIPT_CHECK_ON", bool) and core.S("DRAWN_JUDGE_MAX", int) == 6
    assert core.S("DRAWN_JUDGE_EST_INR", float) == core.S("VIEW_FLOOR_EST_INR", float) / 4 == 10
    setting("DRAWN_SHARE_PCT", "25")                                  # shipped: the month's plan counts the share's expected value, as drawn_scenes does
    ln = [l for l in CG.lines("long") if l["key"] == "drawn_judge"]
    assert len(ln) == 1 and (ln[0]["n"], ln[0]["unit_inr"], ln[0]["inr"], ln[0]["stage"]) == (1.5, 10.0, 15.0, "ai_writing") and ln[0]["calls"] == {"watch:scene_judge": 6}
    for day, most in (("2026-12-16", ""), ("2027-01-16", dict(AI.cells(False))["BUDGET_CEILING_INR"])):      # THE CALENDAR (22 Dec 2026): Google's Flash costs twice as much from 1 January 2027 (manage.N3_PRICES, "then"): before that day the month fits at the seed limit, after it at the limit his own tap writes (the smaller of its two)
        if most: setting("BUDGET_FLOOR_INR", most); setting("BUDGET_CEILING_INR", most)
        with time_machine.travel(core.parse_iso(day + "T12:00:00Z"), tick=False):
            pk = CL.choice(); assert pk and pk["fits"] and G.line_usd_s() >= CL.usd_s(pk["row"]) and G.split()["fits"], (day, G.split())      # the month still fits (governor.split with the line on)
    for L in (CG.lines("long", drawn=True), (setting("DRAWN_SHARE_PCT", "100"), CG.lines("long"))[1]):      # a video of the arm: every judged moment of the cap, a ceiling
        ln = [l for l in L if l["key"] == "drawn_judge"]; assert [(l["n"], l["inr"], l["calls"]) for l in ln] == [(6, 60.0, {"watch:scene_judge": 6})]
    setting("DRAWN_SHARE_PCT", "25"); assert not [l for l in CG.lines("long", drawn=False) if l["key"] == "drawn_judge"]      # a video outside the arm: no look, no line
    setting("DRAWN_JUDGE_ON", "FALSE"); assert not [l for l in CG.lines("long") if l["key"] == "drawn_judge"]
    setting("DRAWN_JUDGE_ON", "TRUE"); setting("DRAWN_ON", "FALSE"); assert not [l for l in CG.lines("long") if l["key"] == "drawn_judge"]


def test_every_candidate_asks_its_variant_and_an_empty_list_is_heads_own_return(setting, monkeypatch):
    _on(setting); seen = _judge(monkeypatch, pick="A")
    rec = _go(_reply(), used={"count": [0, 1]})                         # every candidate's composition is used twice: none lays, no look is paid
    assert seen == [] and rec["by"] == "" and rec["why"] == "its composition is used twice already" and rec["template"] == "count" and rec["judge"]["n"] == 0
    rec = _go(_reply(), used={"count": [0]})                            # variant 1: the free form (made for variant 0) is refused, the writer's scene is judged alone
    assert len(seen) == 1 and len(seen[0]["views"]) == 1 and rec["by"] == "writer" and rec["variant"] == 1 and rec["judge"]["n"] == 1


def _picks_free_look(monkeypatch):
    """RUL-GJ2 J4-1: the judge's doorway planted to pick the free scene whenever it is shown (laid[0], shown at its hash place) - the paid-call counter sees each look."""
    def look(role, system, prompt, views, **kw):
        i = LINES.index(json.loads(prompt[len("HEARD: "):])[1])
        return {"pick": "ABC"[SCN._shown(EP, i, len(views)).index(0)], "why": "planted: the free scene"}
    monkeypatch.setattr(MDL, "ask_watch", look)


def test_a_writer_answered_by_the_judges_family_gets_no_look(setting, monkeypatch):
    _on(setting); setting("DRAWN_ON", "TRUE"); setting("DRAWN_SHARE_PCT", "100"); setting("DRAWN_MIN_S", "1.0")
    monkeypatch.setattr(SCN, "ask", lambda ep, wanted: {w["unit"]: dict(_reply(), unit=w["unit"]) for w in wanted}); monkeypatch.setattr(SCN, "last_used", lambda: {"count": 1})
    _picks_free_look(monkeypatch); c = PC.watch(monkeypatch); shots, units, total = _film((1, 4))
    monkeypatch.setattr(MDL, "last_call", lambda: {"provider": "gemini", "role": "gem_pro"})      # the writer's call fell to Gemini: the judge's own family
    d = {}; SCN.place(shots, units, EP, d, total, True); recs = d["drawn"]["scenes"]
    assert c["watch:scene_judge"] == 0 and not any(r["by"] == "free" for r in recs) and all(r["by"] for r in recs)      # template and code scenes stand under verify
    laid = [r for r in recs if r["judge"]["n"]]; assert laid and all(r["judge"]["looked"] is False and r["judge"]["why"] == SCN.SAME_FAMILY for r in laid)
    monkeypatch.setattr(MDL, "last_call", lambda: {"provider": "claude", "role": "sonnet"})      # the writer's planned family: the blind judge looks
    c.clear(); d = {}; SCN.place(shots, units, EP, d, total, True); recs = d["drawn"]["scenes"]
    assert c["watch:scene_judge"] >= 1 and any(r["judge"]["looked"] is True for r in recs) and any(r["by"] == "free" for r in recs)


def test_the_rehearsal_forces_one_video_into_the_arm_and_the_month_keeps_the_share(setting):
    pinned = [k for d in (CF.OLD_CLIPS, CF.OLD_MOTION, CF.OLD_INSIDE, CF.OLD_VIEW, CF.OLD_STRATEGY, CF.OLD_DRAWN, CF.OLD_LOOK, CF.OLD_LIVING, CF.OLD_SCREENS, CF.OLD_V4B,
                                    CF.OLD_V4C, CF.OLD_OBS, CF.OLD_COUNCIL, CF.OLD_REPAIR, CF.OLD_LEARN) for k in d if not k.endswith("_FLIPS_DONE")] + ["FORMAT_FORCE", "LADDER_ON",
                                    "DEEP_TRIAL_ON", "CREATIVE_REVIEW_FIRST_N", "MONTH_CAP_OVERRIDES"]
    for k in pinned:
        if k in core.DEFAULTS: setting(k, core.DEFAULTS[k][0])        # the cells as the code ships them (tests/test_v12_mru1e.py's way)
    setting("DRAWN_SHARE_PCT", "25"); setting("DRAWN_ARM_FORCE", "")
    out = [e for e in (f"EP2099123123{n:02d}" for n in range(100)) if not SCN.arm(e)][:2]; assert len(out) == 2
    judge = lambda L: [(l["n"], l["inr"]) for l in L if l["key"] == "drawn_judge"]
    before = (judge(CG.lines("long")), G.line_usd_s()); assert before[0] == [(1.5, 15.0)]      # no video named: the share's expected value
    setting("DRAWN_ARM_FORCE", out[0])
    assert SCN.arm(out[0]) is True and SCN.arm(out[1]) is False                                  # the one forced video, no other
    assert (judge(CG.lines("long")), G.line_usd_s()) == before                                   # the month's plan keeps the shipped share
    assert judge(CG.lines("long", drawn=SCN.arm(out[0]))) == [(6, 60.0)]                         # the forced video's own estimate: every judged moment of the cap


def test_a_counter_that_counts_up_from_zero_is_on_script():
    card = lambda **kw: DRAWN.from_graphic(MD.clean_graphic(dict({"kind": "counter", "label": "Pillows", "from": 0, "to": 8_000_000_000, "unit": ""}, **kw)))[0]
    for said in ("8 billion pillows rise over every city tonight.",):      # RUL-GJ2 R2-3: the "Eight billion" (number words) leg is struck - verify reads no number spoken in words; joins open issue 259 (iii)
        texts = ("You wake up.", said, "You watch them go.")
        assert card()["template"] == "count" and card()["slots"]["from"] == 0
        assert SCN.verify(card(), None, texts) == "", said                                       # the start at 0 is where the counter counts from
        assert SCN.verify(card(**{"from": 7_000_000_000}), None, texts).startswith("a number the voice never says: "), said      # a non-zero start is a claim
        assert SCN.verify(card(to=9_000_000_000), None, texts) != "", said


def test_the_family_guard_reads_only_this_videos_writer_call(setting, monkeypatch):
    """RUL-GJ2 R2-1: the family guard reads THIS video's writer call or nothing - never an older call's record left on the thread."""
    _on(setting); setting("DRAWN_ON", "TRUE"); setting("DRAWN_SHARE_PCT", "100"); setting("DRAWN_MIN_S", "1.0")
    monkeypatch.setattr(SCN, "last_used", lambda: {"count": 1}); _picks_free_look(monkeypatch); c = PC.watch(monkeypatch); shots, units, total = _film((1, 4))
    MDL._note_call("gemini", "gem_pro", "x")                                   # an older call's record of the judge's family left on the thread
    monkeypatch.setattr(SCN, "ask", lambda ep, wanted: {w["unit"]: dict(_reply(), unit=w["unit"]) for w in wanted})      # a planted writer: no model call
    d = {}; SCN.place(shots, units, EP, d, total, True); recs = d["drawn"]["scenes"]
    assert c["watch:scene_judge"] >= 1 and not any(r["judge"]["why"] == SCN.SAME_FAMILY for r in recs)
    def gem_writer(ep, wanted):                                                 # a writer whose own call was answered by Gemini: J4-1's live behaviour
        MDL._note_call("gemini", "gem_pro", "x"); return {w["unit"]: dict(_reply(), unit=w["unit"]) for w in wanted}
    monkeypatch.setattr(SCN, "ask", gem_writer); c.clear(); d = {}; SCN.place(shots, units, EP, d, total, True); recs = d["drawn"]["scenes"]
    assert c["watch:scene_judge"] == 0 and not any(r["by"] == "free" for r in recs) and all(r["judge"]["why"] == SCN.SAME_FAMILY for r in recs if r["judge"]["n"])
