"""v12 F305 - miss 305: the turned look. A free-written drawn scene that B8's blind judge picked is shown to the same judge a SECOND time, in a slot it
did not have, beside a planted picture of another sentence (a gold scene of the kit that shares no word and no number with the lines heard); it is used
only when the judge picks it again. A pick of the planted picture, of the other scene or of none loses it: the template or code scene stands, else the
still. No clock, no unseeded randomness."""
import copy, json, os
import numpy as np
import cv2
import pytest, time_machine
from whatifs import allin as AI, core, drawn as DRAWN, scenes as SCN, media as MD, models as MDL, costguard as CG, governor as G, clips as CL
from tests import conftest as CF, paid_calls as PC

G_COUNT = {"kind": "counter", "label": "Pillows airborne", "from": 0, "to": 8 * 10 ** 9, "unit": ""}      # written as a product: a packed text never carries a run of ten digits
LINES = ["You wake up and the pillows are gone.", "Eight billion pillows rise over every city tonight.", "You watch them go.", "Then the sky fills up.",
         "Eight billion pillows rise again over the sea.", "You hold on.", "Eight billion pillows rise one last time.", "The end."]
EP = "EP203112050001"
HITS = {"compare": "moon", "count": "float", "flow": "cup", "ladder": "planes", "part": "oxygen"}      # one word of each gold scene that no other gold has
MAKERS = ("writer", "code", "free", "canary", "planted")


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


def _on(setting, turn="TRUE"):
    setting("DRAWN_FREE_ON", "TRUE"); setting("DRAWN_FREE_SHARE_PCT", "100"); setting("DRAWN_JUDGE_ON", "TRUE"); setting("DRAWN_SCRIPT_CHECK_ON", "FALSE")
    setting("DRAWN_TURN_ON", turn)


def _pic_of(L):
    """A candidate's last frame, 640 px wide - the picture the judge hands over for it."""
    fr = DRAWN.frame(L, float(L["dur"]))
    return cv2.resize(fr, (640, max(1, int(round(fr.shape[0] * 640 / fr.shape[1])))), interpolation=cv2.INTER_AREA)


def _looks(monkeypatch, answer=lambda role, names: "A"):
    """Plants the judge's doorway (models.ask_watch) for both looks. Every call is recorded: its role, its user text, the file names handed over, and
    which candidate each letter shows - found by the PICTURE itself (each candidate of the `laid` the judge was handed, laid out as the judge lays it),
    never by the order the code means to use. `answer(role, names)` -> a letter, "NONE", or an exception to raise."""
    seen, known = [], []
    real = SCN.judge
    def wrap(ep, i, texts, laid, **kw):
        known[:] = [(c[1], _pic_of(c[2])) for c in laid]
        return real(ep, i, texts, laid, **kw)
    monkeypatch.setattr(SCN, "judge", wrap)
    def look(role, system, prompt, views, **kw):
        names = {}
        for v in views:
            p = cv2.imdecode(np.frombuffer(open(v["frames"][0], "rb").read(), np.uint8), cv2.IMREAD_COLOR)
            names[v["label"]] = next((by for by, a in known if a.shape == p.shape and np.array_equal(a, p)), "?")
        seen.append({"role": role, "prompt": prompt, "names": names, "files": [os.path.basename(f) for v in views for f in v["frames"]], "kw": kw})
        a = answer(role, names)
        if isinstance(a, BaseException): raise a
        return {"pick": a, "why": f"{role}: planted"}
    monkeypatch.setattr(MDL, "ask_watch", look)
    return seen


def _letter(names, by): return next(k for k, v in names.items() if v == by)


def _picks(first="free", second="free"):
    """An answer that picks a candidate by what it shows: `first` in the first look, `second` in the turned look ("NONE" = none)."""
    def answer(role, names):
        want = second if role == "scene_turn" else first
        return want if want == "NONE" or isinstance(want, BaseException) else _letter(names, want)
    return answer


def _laid3():
    """Three candidates of one moment that lay out to three different pictures: the free form, the template scene, its other composition."""
    shots, units, total = _film(); sc0, sc1 = _scene(0), _scene(1)
    fsc, why = DRAWN.clean(dict(sc0, free=_free())); assert not why, why
    laid = [(fsc, "free", SCN._lays(fsc, units, 1, total)), (sc0, "writer", SCN._lays(sc0, units, 1, total)), (sc1, "code", SCN._lays(sc1, units, 1, total))]
    pics = [_pic_of(c[2]) for c in laid]
    assert not any(np.array_equal(pics[a], pics[b]) for a, b in ((0, 1), (0, 2), (1, 2)))      # three pictures a judge can tell apart
    return laid, units, total


def _eps(n): return [f"EP2031120500{k:02d}" for k in range(n)]


# ---------------------------------------------------------------- SECTION 1: steps 1-5

def test_the_turned_look_is_of_the_judges_own_chain(setting):
    assert MDL.ROUTES["scene_turn"] == MDL.ROUTES["scene_judge"] == ("board_g", "judge") and "scene_turn" in CG.PRODUCTION
    judge, writer = MDL.CHAINS[MDL.ROUTES["scene_turn"][0]], MDL.CHAINS[MDL.ROUTES["scene"][0]]
    fam = {p for p, _ in judge}
    assert len(fam) == 1 and fam.isdisjoint({writer[0][0]})                   # one family, never the family the writer's scenes are written by
    k = max(i for i, (p, _) in enumerate(writer) if p == writer[0][0])         # B8's assertion as TYPED_GJ_J4 typed it (its NEEDS RULING 1, not re-decided here)
    assert all(p != writer[0][0] for p, _ in writer[k + 1:]) and all(p == writer[0][0] for p, _ in writer[:k + 1])
    assert MDL.ask_watch("scene_turn", "s", "HEARD: []", [])["pick"] == "B" and MDL.ask_watch("scene_judge", "s", "HEARD: []", [])["pick"] == "A"      # offline: the turned look answers the second picture


def test_the_turned_look_reads_the_first_looks_order(setting, monkeypatch):
    _on(setting); laid, units, total = _laid3(); seen = _looks(monkeypatch)
    for ep in _eps(10):
        SCN.judge(ep, 1, SCN._three(units, 1), laid)
        sh = SCN._shown(ep, 1, 3)
        assert seen[-1]["names"]["A"] == laid[sh[0]][1] and [seen[-1]["names"][x] for x in "ABC"] == [laid[j][1] for j in sh], (ep, seen[-1]["names"], sh)


def test_the_planted_picture_shares_nothing_with_the_lines_heard(setting):
    _on(setting); shots, units, total = _film()
    can = SCN.canary(("Pillows fill the room.", "About 21 of them fall.", "Then it rains."), [], units, 1, total)
    assert can is not None and can[1] == "canary" and can[0]["template"] not in ("count", "part", "ladder") and isinstance(can[2], dict)
    flow_only = ("Pillows fill the moon.", "About 21 of them fall.", "Then it rains.")      # it shares a word or a number with every gold but the flow
    assert SCN.canary(flow_only, [], units, 1, total)[0]["template"] == "flow"
    assert SCN.canary(flow_only, [DRAWN.TEMPLATES["flow"]["gold"]], units, 1, total) is None      # with a flow among the pictures shown: never the flow
    for t in sorted(DRAWN.TEMPLATES):                                          # every gold: lines that share nothing with it alone -> it comes back and lays out
        texts = ("We saw " + " and ".join(HITS[o] for o in sorted(HITS) if o != t) + ".", "It was quiet.", "Then nothing.")
        can = SCN.canary(texts, [], units, 1, total)
        assert can is not None and can[0] == DRAWN.TEMPLATES[t]["gold"] and can[1] == "canary" and can[2] == SCN._lays(can[0], units, 1, total), (t, can and can[0]["template"])


def test_no_planted_picture_means_no_free_scene(setting, monkeypatch):
    _on(setting); laid, units, total = _laid3(); seen = _looks(monkeypatch)
    every = ("The moon and the pillows float.", "A cup of oxygen.", "Then planes.")      # a word of all five golds
    assert SCN.canary(every, [c[0] for c in laid], units, 1, total) is None
    assert SCN.turned(EP, 1, every, laid, 0, units, total) == (False, "no planted picture fits this line", {"asked": False, "canary": False})
    assert seen == []                                                          # no model call


def test_the_free_picture_never_keeps_its_slot(setting, monkeypatch):
    _on(setting); laid, units, total = _laid3(); seen = _looks(monkeypatch, _picks()); texts = SCN._three(units, 1); had_all = set()
    for ep in _eps(40):
        SCN.judge(ep, 1, texts, laid); had = _letter(seen[-1]["names"], "free")
        n = len(seen); SCN.turned(ep, 1, texts, laid, 0, units, total); assert len(seen) == n + 1 and seen[-1]["role"] == "scene_turn"
        now = seen[-1]["names"]
        assert _letter(now, "free") != had, (ep, had, now)
        assert now == ({"A": "canary", "B": "free", "C": "writer"} if had == "A" else {"A": "free", "B": "canary", "C": "writer"}), (ep, had, now)      # the scene that stands if the free one falls stands last
        had_all.add(had)
    assert had_all == {"A", "B", "C"}                                          # the free pick stood first, second and third in the first look


def test_picked_again_the_free_scene_stays(setting, monkeypatch):
    _on(setting); laid, units, total = _laid3(); seen = _looks(monkeypatch, _picks(second="free"))
    assert SCN.turned(EP, 1, SCN._three(units, 1), laid, 0, units, total) == (True, "scene_turn: planted", {"asked": True, "canary": False})
    assert [s["role"] for s in seen] == ["scene_turn"]


def test_a_pick_of_the_planted_picture_loses_the_free_scene(setting, monkeypatch):
    _on(setting); laid, units, total = _laid3(); _looks(monkeypatch, _picks(second="canary"))
    assert SCN.turned(EP, 1, SCN._three(units, 1), laid, 0, units, total) == (False, "the judge picked a picture of another sentence", {"asked": True, "canary": True})


def test_a_pick_of_the_other_scene_loses_the_free_scene(setting, monkeypatch):
    _on(setting); laid, units, total = _laid3(); _looks(monkeypatch, _picks(second="writer"))
    assert SCN.turned(EP, 1, SCN._three(units, 1), laid, 0, units, total) == (False, "the free scene was not picked again from another slot", {"asked": True, "canary": False})


def test_the_turned_look_names_no_maker(setting, monkeypatch):
    _on(setting); laid, units, total = _laid3(); seen = _looks(monkeypatch, _picks()); texts = SCN._three(units, 1)
    SCN.turned(EP, 1, texts, laid, 0, units, total)
    t = seen[-1]; assert t["role"] == "scene_turn" and sorted(t["names"]) == ["A", "B", "C"] and sorted(t["names"].values()) == ["canary", "free", "writer"]
    assert not [w for w in MAKERS if w in t["prompt"].lower()] and t["prompt"] == "HEARD: " + json.dumps(list(texts))
    assert sorted(t["files"]) == ["a.png", "b.png", "c.png"]


# ---------------------------------------------------------------- SECTION 2: steps 6-10

def _go(reply, ep=EP):
    shots, units, total = _film()
    return SCN._one(shots, units, ep, 1, total, reply, {"count": 1}, {})      # last = count 1 -> this moment is variant 0


def _only_free_lays(monkeypatch):
    """A stand-in: the template scene (writer's and code's) is refused on this line, the free form and the planted picture lay out."""
    real = SCN._lays
    def lays(sc, *a):
        if sc.get("template") == "count" and "free" not in sc: raise DRAWN.Refused("refused by the test")
        return real(sc, *a)
    monkeypatch.setattr(SCN, "_lays", lays)


def _place_on(setting, monkeypatch, at=(1,)):
    setting("DRAWN_ON", "TRUE"); setting("DRAWN_SHARE_PCT", "100"); setting("DRAWN_MIN_S", "1.0")
    monkeypatch.setattr(SCN, "ask", lambda ep, wanted: {w["unit"]: dict(_reply(), unit=w["unit"]) for w in wanted if w["unit"] in at})
    monkeypatch.setattr(SCN, "last_used", lambda: {"count": 1})


def test_none_in_the_turned_look_is_the_still(setting, monkeypatch):
    _on(setting); seen = _looks(monkeypatch, _picks(second="NONE")); rec = _go(_reply())
    assert [s["role"] for s in seen] == ["scene_judge", "scene_turn"] and sorted(seen[1]["names"].values()) == ["canary", "free", "writer"]      # a template scene was laid out
    assert rec["by"] == "" and rec["why"] == "the turned look found no picture that shows the sentence" and rec["judge"]["pick"] == "none"
    assert rec["judge"]["turn"] == {"asked": True, "canary": False, "none": True, "kept": False, "why": "the turned look found no picture that shows the sentence"}


def test_a_lost_free_scene_leaves_the_template_scene(setting, monkeypatch):
    _on(setting); seen = _looks(monkeypatch, _picks(second="canary")); rec = _go(_reply())
    assert rec["by"] == "writer" and "free" not in rec and rec["judge"]["pick"] == "writer" and rec["judge"]["looked"] is True
    assert rec["judge"]["turn"] == {"asked": True, "canary": True, "kept": False, "why": "the judge picked a picture of another sentence"} and rec["judge"]["why"] == rec["judge"]["turn"]["why"]
    _only_free_lays(monkeypatch); seen.clear(); rec = _go(_reply())               # no other scene laid out: the still
    assert [s["role"] for s in seen] == ["scene_judge", "scene_turn"] and sorted(seen[1]["names"].values()) == ["canary", "free"]
    assert rec["by"] == "" and rec["why"] == "the judge picked a picture of another sentence" and rec["judge"]["turn"]["kept"] is False


def test_a_lost_look_leaves_no_other_free_scene(setting, monkeypatch):
    """REV1 2. B8's `_one` gives a moment ONE free candidate (reply["free"] is one form) - so a stand-in hands the judge a second one: the test guards
    the day a moment gets two (TYPED_GJ_J5)."""
    _on(setting); seen = _looks(monkeypatch, _picks(second="canary")); shots, units, total = _film()
    f2 = _free(); next(it for it in f2["items"] if it["id"] == "bar")["at"] = [1, 3.5]
    fsc2, why = DRAWN.clean(dict(_scene(0), free=f2)); assert not why, why
    extra = (fsc2, "free", SCN._lays(fsc2, units, 1, total)); inner = SCN.judge
    def two(ep, i, texts, laid, **kw):
        if kw.get("role", "scene_judge") == "scene_judge" and not any(c is extra for c in laid): laid.insert(1, extra)      # the second free candidate stands before the template scene
        return inner(ep, i, texts, laid, **kw)
    monkeypatch.setattr(SCN, "judge", two)
    rec = _go(_reply())
    assert sorted(seen[0]["names"].values()) == ["free", "free", "writer"] and rec["by"] == "writer" and "free" not in rec
    _only_free_lays(monkeypatch); rec = _go(_reply())
    assert sorted(seen[-2]["names"].values()) == ["free", "free"] and rec["by"] == "" and rec["judge"]["turn"]["canary"] is True


def test_switched_off_no_turned_look_is_asked(setting, monkeypatch):
    _on(setting, turn="FALSE"); seen = _looks(monkeypatch, _picks()); rec = _go(_reply())
    assert [s["role"] for s in seen] == ["scene_judge"] and rec["by"] == "free" and "turn" not in rec["judge"]      # B8's one look decides


def test_the_cap_of_turned_looks_holds(setting, monkeypatch):
    _on(setting); _place_on(setting, monkeypatch, at=(1, 4, 6)); setting("DRAWN_TURN_MAX", "2")
    monkeypatch.setattr(SCN, "_variant", lambda t, ep, i, used, last: 0)       # a stand-in: the composition rule (a template twice a video) would leave no third count scene
    _looks(monkeypatch, _picks()); c = PC.watch(monkeypatch)                    # the paid-call counter of the cost model
    shots, units, total = _film((1, 4, 6)); d = {}; SCN.place(shots, units, EP, d, total, True); recs = d["drawn"]["scenes"]
    assert [r["unit"] for r in recs] == [1, 4, 6] and c["watch:scene_judge"] == 3 and c["watch:scene_turn"] == 2
    assert [r["by"] for r in recs] == ["free", "free", "writer"] and [r["judge"]["turn"]["asked"] for r in recs] == [True, True, False]
    assert recs[2]["judge"]["why"] == recs[2]["judge"]["turn"]["why"] == "over the video's cap of turned looks"
    setting("DRAWN_TURN_MAX", "0"); c.clear(); d = {}; SCN.place(shots, units, EP, d, total, True)
    assert c["watch:scene_turn"] == 0 and [r["by"] for r in d["drawn"]["scenes"]] == ["writer"] * 3


def test_a_turned_look_that_cannot_look_never_lets_a_free_scene_through(setting, monkeypatch):
    _on(setting); _looks(monkeypatch, _picks(second=RuntimeError("the provider failed"))); rec = _go(_reply())
    assert rec["by"] == "writer" and rec["judge"]["looked"] is False and rec["judge"]["why"] == SCN.LOOK_FAILED and rec["judge"]["turn"]["failed"] is True and rec["judge"]["turn"]["asked"] is False      # RUL-GJ2 J5-3: the failed turned look stays on record as failed, never as an answer
    _looks(monkeypatch, lambda role, names: "Z" if role == "scene_turn" else _letter(names, "free")); rec = _go(_reply())      # an answer that is no letter
    assert rec["by"] == "writer" and rec["judge"]["why"] == SCN.LOOK_FAILED
    _only_free_lays(monkeypatch); _looks(monkeypatch, _picks(second=RuntimeError("the provider failed"))); rec = _go(_reply())
    assert rec["by"] == "" and rec["judge"]["why"] == SCN.LOOK_FAILED


def test_a_free_scene_without_the_second_pick_fails_drawn_plan(setting, monkeypatch):
    _on(setting); _place_on(setting, monkeypatch); _looks(monkeypatch, _picks())
    shots, units, total = _film(); d = {}; out = SCN.place(shots, units, EP, d, total, True); rec = d["drawn"]["scenes"][0]
    assert rec["by"] == "free" and rec["judge"]["turn"]["kept"] is True
    st, why = SCN.plan_report(out, units, d, total)
    assert st == "PASS" and why.endswith("; judged 1, none 0, not looked 0. Turned 1, lost 0"), why      # turn.kept True: not that problem
    del rec["judge"]["turn"]
    assert SCN.plan_report(out, units, d, total) == ("FAIL", "line 1: a free scene reached the plan without being picked twice")
    setting("DRAWN_TURN_ON", "FALSE"); st, why = SCN.plan_report(out, units, d, total)
    assert st == "PASS" and why.endswith("; judged 1, none 0, not looked 0"), why      # switched off: not that problem, B8's sentence as it was


def test_a_free_scene_from_before_the_switch_is_not_put_back(setting, monkeypatch):
    _on(setting, turn="FALSE"); _place_on(setting, monkeypatch); _looks(monkeypatch, _picks())
    shots, units, total = _film(); d = {}; out = SCN.place(shots, units, EP, d, total, True); rec = d["drawn"]["scenes"][0]
    assert rec["by"] == "free" and "turn" not in rec["judge"] and out[1]["scene"]["by"] == "free"      # planned with the switch off
    setting("DRAWN_TURN_ON", "TRUE"); back = SCN.place(shots, units, EP, d, total, False)      # a resume with it on
    assert "scene" not in back[1] and rec["by"] == "" and rec["why"] == "a free scene not picked twice is not put back"
    assert SCN.plan_report(back, units, d, total)[0] != "FAIL", SCN.plan_report(back, units, d, total)


def test_the_feature_counts_turned_and_lost(setting):
    setting("DRAWN_ON", "TRUE"); _on(setting); base = {"template": "count", "variant": 0}
    d = {"drawn": {"arm": True, "scenes": [dict(base, unit=1, by="free", judge={"looked": True, "turn": {"asked": True, "kept": True}}),
                                           dict(base, unit=4, by="writer", judge={"looked": True, "turn": {"asked": True, "kept": False}}),
                                           dict(base, unit=6, by="writer", judge={"looked": True, "turn": {"asked": False, "kept": False}})]}}
    f = SCN.feature(d); assert (f["drawn_turned"], f["drawn_turn_lost"], f["drawn_free"]) == (2, 1, 1), f
    f = SCN.feature(d, shown={1}); assert (f["drawn_turned"], f["drawn_turn_lost"]) == (2, 1), f      # over ALL moments: it measures the judge, not the film
    for x in d["drawn"]["scenes"]: x["judge"].pop("turn")
    assert not {"drawn_turned", "drawn_turn_lost"} & set(SCN.feature(d))


def test_the_second_look_has_its_line_and_the_month_still_fits(setting):
    pinned = [k for d in (CF.OLD_CLIPS, CF.OLD_MOTION, CF.OLD_INSIDE, CF.OLD_VIEW, CF.OLD_STRATEGY, CF.OLD_DRAWN, CF.OLD_LOOK, CF.OLD_LIVING, CF.OLD_SCREENS, CF.OLD_V4B,
                                    CF.OLD_V4C, CF.OLD_OBS, CF.OLD_COUNCIL, CF.OLD_REPAIR, CF.OLD_LEARN, CF.OLD_TURN) for k in d if not k.endswith("_FLIPS_DONE")] + [
                                    "FORMAT_FORCE", "LADDER_ON", "DEEP_TRIAL_ON", "CREATIVE_REVIEW_FIRST_N", "MONTH_CAP_OVERRIDES"]
    for k in pinned:
        if k in core.DEFAULTS: setting(k, core.DEFAULTS[k][0])        # the cells as the code ships them (tests/test_v12_mru1e.py's way)
    assert core.S("DRAWN_TURN_ON", bool) and core.S("DRAWN_FREE_ON", bool) and core.S("DRAWN_JUDGE_ON", bool) and core.S("DRAWN_TURN_MAX", int) == 2
    assert core.S("DRAWN_JUDGE_EST_INR", float) == 10                # NO new price cell: the same look of the same chain
    setting("DRAWN_SHARE_PCT", "25")                                  # shipped: the month's plan counts the share's expected value, as drawn_judge does
    ln = [l for l in CG.lines("long") if l["key"] == "drawn_turn"]
    assert len(ln) == 1 and (ln[0]["n"], ln[0]["unit_inr"], ln[0]["inr"], ln[0]["stage"]) == (0.5, 10.0, 5.0, "ai_writing") and ln[0]["calls"] == {"watch:scene_turn": 2}
    for day, most in (("2026-12-16", ""), ("2027-01-16", dict(AI.cells(False))["BUDGET_CEILING_INR"])):      # THE CALENDAR (22 Dec 2026): Google's Flash costs twice as much from 1 January 2027 (manage.N3_PRICES, "then"): before that day the month fits at the seed limit, after it at the limit his own tap writes (the smaller of its two)
        if most: setting("BUDGET_FLOOR_INR", most); setting("BUDGET_CEILING_INR", most)
        with time_machine.travel(core.parse_iso(day + "T12:00:00Z"), tick=False):
            pk = CL.choice(); assert pk and pk["fits"] and G.line_usd_s() >= CL.usd_s(pk["row"]) and G.split()["fits"], (day, G.split())      # the month still fits with the line on
    for L in (CG.lines("long", drawn=True), (setting("DRAWN_SHARE_PCT", "100"), CG.lines("long"))[1]):      # a video of the arm: the cap's looks, a ceiling (Rs 20)
        assert [(l["n"], l["inr"], l["calls"]) for l in L if l["key"] == "drawn_turn"] == [(2, 20.0, {"watch:scene_turn": 2})]
    for k in ("DRAWN_JUDGE_ON", "DRAWN_FREE_ON", "DRAWN_TURN_ON"):
        setting(k, "FALSE"); assert not [l for l in CG.lines("long") if l["key"] == "drawn_turn"], k; setting(k, "TRUE")
    setting("DRAWN_SHARE_PCT", "25"); assert not [l for l in CG.lines("long", drawn=False) if l["key"] == "drawn_turn"]      # outside the arm: no look, no line


def test_offline_a_free_scene_survives_both_looks(setting, monkeypatch):
    """Fake mode, no stand-in for either look: B8's fake judge answers A, the fake turned look B - a free scene the first look picked FIRST is kept, so the
    rehearsal walks the kept road. No stand-in for the writer either (RUL-GJ2 J5-2): B8's offline writer reads FREE apart and sends its own free form."""
    _on(setting); setting("DRAWN_ON", "TRUE"); setting("DRAWN_MIN_S", "1.0")
    for k in ("DRAWN_SHARE_PCT", "DRAWN_FREE_SHARE_PCT", "DRAWN_TURN_MAX"): setting(k, core.DEFAULTS[k][0])      # the shipped arms and cap
    monkeypatch.setattr(SCN, "last_used", lambda: {"count": 1})
    c = PC.watch(monkeypatch); shots, units, total = _film((1, 4)); found, tried = None, 0
    for k in range(600):
        ep = f"EP20311205{k:04d}"
        if not (SCN.arm(ep) and any(SCN.free_arm(ep, i) for i in (1, 4))): continue      # in both arms
        c.clear(); d = {}; SCN.place(shots, units, ep, d, total, True); tried += 1
        assert c["watch:scene_turn"] <= core.S("DRAWN_TURN_MAX", int)
        if any(r["by"] == "free" and r["judge"]["turn"]["kept"] for r in d["drawn"]["scenes"]): found = (ep, dict(c), d); break
    assert found, tried
    ep, calls, d = found
    assert calls["watch:scene_turn"] == PC.V12F305_TURN_ADDED["watch:scene_turn"], (ep, calls)      # the measured count of tests/paid_calls.py
    assert SCN.plan_report(SCN.place(shots, units, ep, d, total, False), units, d, total)[0] == "PASS"


def test_the_offline_writer_reads_free_apart_and_sends_a_free_form():
    """RUL-GJ2 J5-2: B8's offline writer read SLOTS greedily, so every call that carried scenes.ask's FREE list raised (JSONDecodeError) and the video lost
    every writer's scene. It reads FREE apart and sends its own verified scene's free form (one item's colour changed) for the listed moments only."""
    from whatifs import fakes as FK
    shots, units, total = _film((1, 4))
    wanted = [{"unit": i, "before": SCN._three(units, i)[0], "line": SCN._three(units, i)[1], "after": SCN._three(units, i)[2], "seconds": round(SCN._dur(units, i, total), 2),
               "graphic": MD.clean_graphic(shots[i].get("graphic"))} for i in (1, 4)]      # the prompt shape of scenes.ask
    plain = json.loads(FK.fake_reply("scene", "SLOTS: " + json.dumps(wanted)))["scenes"]
    assert [x["unit"] for x in plain] == [1, 4] and not any("free" in x for x in plain)
    for fl in ([1], [4], [1, 4]):
        got = json.loads(FK.fake_reply("scene", "SLOTS: " + json.dumps(wanted) + " FREE: " + json.dumps(fl)))["scenes"]      # no raise
        assert [{k: v for k, v in x.items() if k != "free"} for x in got] == plain, fl          # the same scenes as without FREE
        assert [x["unit"] for x in got if "free" in x] == fl, fl                                # a free form for the listed moments, none for an unlisted one
        for x in got:
            if "free" not in x: continue
            sc, why = DRAWN.clean({"v": 1, "template": x["template"], "variant": 0, "slots": x["slots"], "cues": x["cues"]}); assert why == "", why
            assert DRAWN.clean(dict(sc, free=x["free"]))[1] == "" and x["free"] != DRAWN.expand(sc), fl      # a free form clean accepts, not the template's own


def test_a_turned_look_that_raises_counts_against_the_cap(setting, monkeypatch):
    """RUL-GJ2 J5-3: a turned look that raises stays on record as failed (never as the judge's answer) and counts against DRAWN_TURN_MAX."""
    _on(setting); _place_on(setting, monkeypatch, at=(1, 4)); setting("DRAWN_TURN_MAX", "1")
    monkeypatch.setattr(SCN, "_variant", lambda t, ep, i, used, last: 0)       # a stand-in: the composition rule would leave no second count scene (T9's set-up)
    _looks(monkeypatch, _picks(second=RuntimeError("the provider failed"))); c = PC.watch(monkeypatch)
    shots, units, total = _film((1, 4)); d = {}; SCN.place(shots, units, EP, d, total, True); recs = d["drawn"]["scenes"]
    assert [r["unit"] for r in recs] == [1, 4] and c["watch:scene_turn"] == 1                           # ONE turned look in the video: the failed one counted
    t0 = recs[0]["judge"]["turn"]; assert t0["failed"] is True and t0["asked"] is False and t0["kept"] is False and recs[0]["judge"]["why"] == SCN.LOOK_FAILED
    assert recs[1]["judge"]["why"] == recs[1]["judge"]["turn"]["why"] == "over the video's cap of turned looks"
    assert not any(r["by"] == "free" for r in recs) and "drawn_turned" not in SCN.feature(d)            # the failed look is no answer of the judge
