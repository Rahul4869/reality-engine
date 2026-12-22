"""QC MEND 15 Dec (the owner, 15 Dec 2026: "what good does QC do when the output was not made as per quality standards and was pushed out at QC?").
On 14 Dec the Short SH202612140304 passed 6 of the short gate's 7 checks and was thrown away for one line of short_story ("scene(s) 1 do not show the
subject"), and the cadence then waited 24 h. Two mends, both on the existing roads:
PART 1, AT THE WRITING - the writer's fix of the measured problems runs up to WRITE_FIX_TRIES rounds before the voice is paid; a later round is taken
only when its shape is valid and it leaves FEWER measured problems.
PART 2, AT THE GATE - a Short the short gate still holds (any check but short_contract; short_open alone stays the opening retry's) is mended on the
spot from the gate's own words, up to GATE_MEND_TRIES rewrites, each followed by the WHOLE normal road; SHORT_GATE_MEND_ON FALSE = held as before.
No keys, no network: fake mode, the offline stand-ins of the tests (tests/conftest.py)."""
import datetime as dt, json
from whatifs import core, models as M

MOON = "What if the Moon left tonight?"
T0 = dt.datetime(2026, 12, 3, 6, 0, tzinfo=dt.timezone.utc)
OFF = "a quiet beach at sunset"                         # a picture with no word of the subject 'a tiny moon'


def _a(scene_off=None, **extra):
    """The offline writer's Short of format A (its subject 'a tiny moon'); scene_off = the scene (1-based) whose picture does not show the subject."""
    from whatifs import fakes as FK
    sc = json.loads(FK.fake_reply("short_script", f"PREMISE: {MOON}\nSHORT FORMAT: A\n"))
    if scene_off: sc["beats"][scene_off - 1]["picture"] = OFF
    return dict(sc, **extra)


def _writer(monkeypatch, first, fixes=(), mends=()):
    """The writer's answers by fake key: its scripts = `first`; its fixes and its gate mends in order (the last one again when the list runs out).
    Spies: every text call (its fake key, the Cost_Log mark at that moment, the episode) and every prompt by key."""
    from whatifs import fakes as FK
    spy = {"asks": [], "prompts": {}}; real_fr = FK.fake_reply; n = {}
    def fr(key, prompt):
        spy["prompts"].setdefault(key, []).append(prompt)
        lst = {"short_fix": list(fixes), "short_gate_mend": list(mends)}.get(key)
        if key == "short_script": return json.dumps(first)
        if lst:
            n[key] = n.get(key, 0) + 1; return json.dumps(lst[min(n[key], len(lst)) - 1])
        return real_fr(key, prompt)
    monkeypatch.setattr(FK, "fake_reply", fr); real_ask = M.ask
    def ask(role, system, prompt, *a, **k):
        spy["asks"].append((k.get("fake_key") or role, getattr(getattr(core, "COST_MARK", None), "name", ""), k.get("episode"))); return real_ask(role, system, prompt, *a, **k)
    monkeypatch.setattr(M, "ask", ask)
    return spy


def _keys(spy): return [k for k, _, _ in spy["asks"]]


def _short(monkeypatch, first, fixes=(), mends=(), on="TRUE", money=None, fmt="A", at_gate=False):
    """A whole fake Short of `fmt` up to its first paid picture (stubbed to stop there). Spies as _writer, plus every voice (its folder), every short
    gate (its failed checks), the pictures paid, the money door's amounts and the log. `at_gate` (JOB 34 Z6): the free check before the voice is set
    aside, for the tests of the mend AT THE GATE; every other caller of this helper (tests/test_duet25_mends_t6t8.py too) keeps the real free check."""
    from whatifs import shorts2 as SH, publish as PUB, notify as NT, media as MD, contract as CON
    core.set_setting("SHORT_FORMAT_FORCE", fmt); core.set_setting("PSYCHE_TAGS_ON", "TRUE"); core.set_setting("SHORT_GATE_MEND_ON", on); core.set_setting("SHORT_NEXT_BEST_ON", "FALSE")      # row 4 of 23 Dec 2026 has its own tests (tests/test_ow4_hard.py)
    monkeypatch.setattr(SH, "_GATE_MENDED", set(), raising=False); monkeypatch.setattr(SH, "_OPEN_RETRIED", set(), raising=False)
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    core.store().append("Premise_Bench", [{"bench_id": "B0", "premise": MOON, "status": "READY", "combined": 9}])
    from whatifs import publicdoor as DOOR                # JOB 26 T11 (list): this file meets the real door - a paid start asks for a calibrated film judge, so its Sheet holds the offline stand-in's row
    from whatifs import formats as FMT_J                  # JOB 30 E10 (the join with stage 1 and the film judge): a Short asks the judge of its OWN form, and a pass counts for the judge's CURRENT version - a row for every form of the table (D the newest), as tests/test_m9_public_door.py plants it
    from whatifs import filmjudge as FJ_D          # JOB 39: the design row below
    for f_j in [x for x in FMT_J.SHORTS if x != "D"] + ["D"]:
        DOOR._put("JUDGE-" + f_j, DOOR.CALIBRATED, "pass", {"form": "stand-in", "version": DOOR._judge_version() or "stand-in", "mark": 0, "marks": [], "rupees": 0, "run": "test_qc_mend_15dec"})
        DOOR._put(f"JUDGE-{f_j}-design", FJ_D.DESIGN_FEATURE, "pass", {"form": f_j, "door_version": DOOR._judge_version(), "design_version": FJ_D.design_version(), "marks": "test", "rupees": 0, "run": "test_qc_mend_15dec"})          # JOB 39: the M4 caller patch - the door also needs a passing design row (filmjudge.design_ready)
        from whatifs import stillsproof as SPF_J; DOOR._put(DOOR.STILLS_EP, DOOR.STILLS_PROOF, "pass", {"version": SPF_J.version(), "marks": "test", "rupees": 0, "run": "t"})      # MOVED BY JOB 45: the door also needs a passing stills proof row
    if at_gate:                                            # JOB 34 Z6: the tests of the mend AT THE GATE, after the voice - since T10 (job 26) the free check holds a script with a text fault before any voice
        from whatifs import shorthook as SHH               # (its own tests: tests/test_m_t10_free_first.py), so those scripts reach the gate only with that check set aside, as in tests/test_short_fixes.py
        monkeypatch.setattr(SHH, "free_text", lambda *a, **k: [])
    spy = _writer(monkeypatch, first, fixes, mends); spy.update(voices=[], gates=[], paid=[])
    real_v = SH.voice
    def voice(sc, ep, wd, sub="voice"):
        spy["voices"].append((sub, getattr(getattr(core, "COST_MARK", None), "name", ""))); return real_v(sc, ep, wd, *([sub] if sub != "voice" else []))
    monkeypatch.setattr(SH, "voice", voice); real_run = CON.run
    def run(stage, ctx, ep, *a, **k):
        out = real_run(stage, ctx, ep, *a, **k); spy["gates"].append((stage, sorted(f for f, _ in out["failed"]))); return out
    monkeypatch.setattr(CON, "run", run)
    monkeypatch.setattr(MD, "still", lambda *a, **k: (spy["paid"].append("still"), (_ for _ in ()).throw(RuntimeError("picture paid")))[1])
    monkeypatch.setattr(MD, "animate", lambda *a, **k: (spy["paid"].append("clip"), (_ for _ in ()).throw(RuntimeError("clip paid")))[1])
    if money is not None:
        tries = []; monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (tries.append(est), money(len(tries)))[1]); spy["money"] = tries      # desk A3: the stand-in takes the run's day
    lines = []; real_log = SH.log
    monkeypatch.setattr(SH, "log", lambda m, *a, **k: (lines.append(str(m)), real_log(m, *a, **k))[1]); spy["log"] = lines
    return spy


def _specials(ep): return [r for r in core.store().rows("Specials") if r.get("id") == ep]


def _ep(): return "SH" + T0.strftime("%Y%m%d%H%M")


# ---------------------------------------------------------------- PART 1: quality made in at the writing, before the voice is paid
def test_1_a_scene_that_does_not_show_the_subject_is_mended_at_the_writing_in_a_second_round(monkeypatch):
    """BROKEN (14 Dec): ONE rewrite, taken even when the measured problem stayed - the Short went on to the paid voice with 'scene(s) 1 do not show the
    subject' and the gate threw it away. MENDED: the first rewrite still has the fault, so the same writer is asked again with the NEWEST measured
    problems only (no judges' note) and the newest script; the second rewrite is clean and goes on. One log line says how many rounds ran."""
    from whatifs import shorts2 as SH
    from whatifs.org import shortseat as SEAT
    spy = _writer(monkeypatch, _a(1), fixes=[_a(1), _a()]); lines = []; real_log = SH.log
    monkeypatch.setattr(SH, "log", lambda m, *a, **k: (lines.append(str(m)), real_log(m, *a, **k))[1])
    assert any("scene(s) 1 do not show the subject 'a tiny moon'" in i for i in SEAT.script_issues(_a(1), "A"))      # the 14 Dec fault, measured before the voice
    sc = SH.write({"premise": MOON}, "A", "question", "SHQM1", [])
    assert _keys(spy).count("short_fix") == 2 == len(spy["prompts"]["short_fix"]) and SH.WRITE_FIX_TRIES == 3
    assert SEAT.script_issues(sc, "A") == [] and sc["beats"][0]["picture"] != OFF and sc["_write"]["fixed"] == 1 and sc["_write"]["left"] == 0, sc["_write"]
    p2 = spy["prompts"]["short_fix"][1]
    assert "round 2 of 3" in p2 and "scene(s) 1 do not show the subject 'a tiny moon'" in p2 and "BLIND JUDGES" not in p2 and OFF in p2.split("The Short:\n", 1)[1]
    said = [l for l in lines if "the writer's fix ran" in l]; assert said == ["Short SHQM1: the writer's fix ran 2 round(s) of at most 3 before the voice; nothing measured is left"], lines


def test_2_a_later_round_that_is_worse_or_has_not_the_shape_never_replaces_the_script(monkeypatch):
    """Round 1 is today's rule (K15b: a valid rewrite of a script with measured problems is taken). A later round is taken ONLY when its shape is valid
    AND it leaves FEWER measured problems: round 2 has no shape, round 3 is worse (the scene's fault and an ask) - the script of round 1 goes on,
    all three rounds were asked, and the line says what was left."""
    from whatifs import shorts2 as SH
    from whatifs.org import shortseat as SEAT
    worse = _a(1, mark="r3"); worse["beats"][3]["line"] = "Then it sinks through the floor. Subscribe for more."
    spy = _writer(monkeypatch, _a(1, mark="r0"), fixes=[_a(1, mark="r1"), {"title": "x", "beats": [{"line": "one"}], "mark": "r2"}, worse])
    assert len(SEAT.script_issues(worse, "A")) > len(SEAT.script_issues(_a(1), "A")) == 1 and SH.valid({"title": "x", "beats": [{"line": "one"}]}, "A")
    lines = []; real_log = SH.log; monkeypatch.setattr(SH, "log", lambda m, *a, **k: (lines.append(str(m)), real_log(m, *a, **k))[1])
    sc = SH.write({"premise": MOON}, "A", "question", "SHQM2", [])
    assert _keys(spy).count("short_fix") == 3 and sc.get("mark") == "r1" and "Subscribe" not in json.dumps(sc), sc.get("mark")      # round 1's script, never round 2's nor round 3's
    assert sc["_write"]["fixed"] == 1 and sc["_write"]["left"] == 1
    said = [l for l in lines if "the writer's fix ran" in l]
    assert len(said) == 1 and "ran 3 round(s) of at most 3" in said[0] and "1 measured problem(s) left: THE STORY: scene(s) 1 do not show the subject" in said[0], said
    _writer(monkeypatch, _a(1, mark="r0"), fixes=[_a(1, mark="r1")]); real_ask = M.ask; n = []
    def ask(role, system, prompt, *a, **k):                                                                              # a later round whose call fails ...
        if k.get("fake_key") == "short_fix":
            n.append(1)
            if len(n) == 2: raise RuntimeError("the model did not answer")
        return real_ask(role, system, prompt, *a, **k)
    monkeypatch.setattr(M, "ask", ask); lines.clear()
    sc = SH.write({"premise": MOON}, "A", "question", "SHQM2B", [])
    assert sc.get("mark") == "r1" and len(n) == 2 and [l for l in lines if "round 2 of the writer's fix failed (the model did not answer) - the script as it stands goes on" in l], lines      # ... never costs the Short its script


# ---------------------------------------------------------------- PART 2: a fault the gate can name is mended on the spot, never a thrown-away Short
def test_3_a_short_held_for_short_story_alone_is_mended_at_the_gate_and_made(monkeypatch):
    """The writer's three rounds left the scene's fault (its fixes kept it), the short gate holds the Short for short_story ALONE. MENDED: the same
    writer, the Short's own brief, told the gate's own words, rewrites it; the WHOLE road runs again (tags, the voice whole in a new folder, the plan,
    the seat, every check of the short gate); it passes and goes on to be made (its first picture is the first thing paid after the gate). Every
    paid call of the mend carries the mark GATE_MEND."""
    from whatifs import shorts2 as SH
    spy = _short(monkeypatch, _a(1), fixes=[_a(1)], mends=[_a()], at_gate=True); ep = _ep()
    r = SH.run(force=True, now=T0)
    assert spy["gates"] == [("short", ["short_story"]), ("short", [])], spy["gates"]                                   # held for short_story alone, then every check passed
    assert spy["paid"] == ["still"] and r["ok"] is False and "picture paid" in r["why"], r                            # past the gate: the pictures were reached (stubbed to stop here)
    assert _keys(spy).count("short_fix") == 3 and _keys(spy).count("short_gate_mend") == 1 and _keys(spy).count("psyche_tags") == 2
    mark = {k: m for k, m, e in spy["asks"] if e == ep}
    assert mark["short_gate_mend"] == SH.GATE_MEND == mark["psyche_tags"] == "short_gate_mend" and [m for k, m, _ in spy["asks"] if k in ("short_script", "short_fix")] == [""] * 6
    assert spy["voices"] == [("voice", ""), ("voice_gate_mend_1", SH.GATE_MEND)], spy["voices"]
    p = spy["prompts"]["short_gate_mend"][0]
    assert "THE SHORT GATE HELD THIS SHORT (mend 1 of 2)" in p and "- short_story: " in p and "scene(s) 1 do not show the subject 'a tiny moon'" in p and "keep the idea and everything that works" in p
    assert p.startswith("PREMISE: " + MOON) and OFF in p.split("The Short:\n", 1)[1]                                   # the writer's own brief, the Short as it was held
    ses = [(s["dept"], s["trigger"]) for s in core.store().rows("Sessions") if s.get("episode_id") == ep]
    assert ses[:7] == [("D14", "write"), ("D7", "short_voice"), ("D13", "short_seat"), ("D8", "short_gate"), ("D7", "short_voice"), ("D13", "short_seat"), ("D8", "short_gate")], ses
    said = [l for l in spy["log"] if "so the writer mended exactly that" in l]
    assert said == [f"Short {ep}: held for short_story, so the writer mended exactly that (try 1 of 2) and the whole road ran again (tags, voice, plan, every check of the short gate) -> passed"], spy["log"]
    newest = {}
    for x in core.store().rows("Feature_Ledger"):
        if x.get("episode_id") == ep and x.get("stage") == "short": newest[x["feature"]] = x["status"]
    assert newest["short_story"] == "PASS" and len(_specials(ep)) == 1, newest                                         # the ledger's newest rows are the mended Short's; one Specials row


def test_4_switched_off_a_held_short_is_held_as_before_and_nothing_more_is_paid(monkeypatch):
    """SHORT_GATE_MEND_ON FALSE: held at the first gate - one voice, one gate, no mend call, no row marked short_gate_mend: today's road."""
    from whatifs import shorts2 as SH
    spy = _short(monkeypatch, _a(1), fixes=[_a(1)], mends=[_a()], on="FALSE", at_gate=True); ep = _ep()
    r = SH.run(force=True, now=T0)
    assert r == {"ok": False, "held": True, "id": ep, "kind": "short", "format": "A", "failed": ["short_story"], "premise": MOON}, r
    assert spy["gates"] == [("short", ["short_story"])] and spy["voices"] == [("voice", "")] and "short_gate_mend" not in _keys(spy) and spy["paid"] == []
    core.flush_costs(); assert not [c for c in core.store().rows("Cost_Log") if str(c.get("role") or "").startswith("short_gate_mend")]
    assert [(s["dept"], s["trigger"]) for s in core.store().rows("Sessions") if s.get("episode_id") == ep] == [("D14", "write"), ("D7", "short_voice"), ("D13", "short_seat"), ("D8", "short_gate")]
    assert not [l for l in spy["log"] if "mended" in l or "not mended" in l] and [x["status"] for x in _specials(ep)] == ["HELD (short_story)"]


def test_5_the_money_door_refusing_the_mend_holds_the_short_as_before_with_one_line_why(monkeypatch):
    """The mend asks the opening retry's money door (the rewrite at the format's size, the tags, the voice, and the pictures still to buy). Refused:
    HELD as before, one line says why, nothing of the mend is paid."""
    from whatifs import shorts2 as SH, stranger as STRG
    from whatifs import costguard as CG
    spy = _short(monkeypatch, _a(1), fixes=[_a(1)], mends=[_a()], money=lambda n: (n == 1, "Rs 10 left after this, Rs 900 kept for 1 long slot(s)"), at_gate=True); ep = _ep()
    r = SH.run(force=True, now=T0)
    assert r["held"] and r["failed"] == ["short_story"] and len(spy["money"]) == 3 and spy["gates"] == [("short", ["short_story"])] and "short_gate_mend" not in _keys(spy)
    from whatifs.core import S
    assert spy["money"][1] == S("SHORT_VARIANT_EST_INR", float)                                                        # JOB 24 A1: the writer's round 2 asks the door first (refused here: not paid)
    assert spy["money"][2] > STRG.miss_inr(1.0, True, "A") + CG.voice_inr(1.0)                                         # the rewrite, the tags, the voice and the pictures still to buy
    why = [l for l in spy["log"] if "not mended" in l]
    assert len(why) == 1 and "held for short_story; not mended - the month's money refused the mend" in why[0] and "kept for 1 long slot" in why[0], spy["log"]
    assert [x["status"] for x in _specials(ep)] == ["HELD (short_story)"] and spy["voices"] == [("voice", "")] and ep not in SH._GATE_MENDED


def test_6_tries_used_up_hold_the_short_once_with_the_newest_reason(monkeypatch):
    """Both mends are still held (the second for another scene): HELD once - one Specials row (the held count, the three-in-a-row stop and the 24 h
    wait count it once), its line and the ledger with the NEWEST gate's words; no picture paid; never a second round for the id in this job."""
    from whatifs import shorts2 as SH
    spy = _short(monkeypatch, _a(1), fixes=[_a(1)], mends=[_a(1), _a(2)], at_gate=True); ep = _ep()
    r = SH.run(force=True, now=T0)
    assert r["held"] and r["failed"] == ["short_story"] and spy["paid"] == [] and spy["gates"] == [("short", ["short_story"])] * 3, spy["gates"]
    assert _keys(spy).count("short_gate_mend") == 2 == SH.GATE_MEND_TRIES and [v for v, _ in spy["voices"]] == ["voice", "voice_gate_mend_1", "voice_gate_mend_2"]
    assert "scene(s) 1 do not show" in spy["prompts"]["short_gate_mend"][1]                                            # the second try is told the newest gate's words
    row = _specials(ep); assert len(row) == 1 and row[0]["status"] == "HELD (short_story)"
    held = [l for l in spy["log"] if l.startswith(f"Short {ep} (A) HELD at the short gate, not made, no picture paid: short_story: scene(s) 2 do not show the subject")]
    assert len(held) == 1, spy["log"]
    newest = {}
    for x in core.store().rows("Feature_Ledger"):
        if x.get("episode_id") == ep and x.get("stage") == "short": newest[x["feature"]] = str(x.get("evidence"))
    assert "scene(s) 2 do not show the subject" in newest["short_story"], newest["short_story"]
    tries = [l for l in spy["log"] if "so the writer mended exactly that" in l]
    assert len(tries) == 2 and "(try 1 of 2)" in tries[0] and "(try 2 of 2)" in tries[1] and "-> held: short_story: scene(s) 2 do not show the subject 'a tiny moon'" in tries[1], tries
    ok, why = SH.cadence(T0 + dt.timedelta(hours=1)); assert not ok and "held or failed 1 hours ago" in why
    assert SH._gate_mend("SC", "V", "PL", {"ok": False, "failed": [("short_story", "x")]}, ep, "A", "", [], "", {}, False)[0] == "SC"      # never a second round for the id


def test_7_a_hold_that_includes_short_contract_is_never_mended(monkeypatch):
    """short_contract is a process check (did every department run), not a fault of the script: a hold that includes it is never mended - nothing is
    asked, nothing is paid, not even the money door."""
    from whatifs import shorts2 as SH
    core.set_setting("SHORT_GATE_MEND_ON", "TRUE"); monkeypatch.setattr(SH, "_GATE_MENDED", set(), raising=False)
    asked = []; monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: asked.append(est) or (True, ""))      # desk A3: the stand-in takes the run's day
    monkeypatch.setattr(M, "ask", lambda *a, **k: asked.append(k.get("fake_key")))
    for failed in ([("short_story", "x"), ("short_contract", "y")], [("short_contract", "y")]):
        g = {"ok": False, "failed": failed}
        assert SH._gate_mend("SC", "V", "PL", g, "SHQM7", "A", "", [], "", {"premise": MOON}, False) == ("SC", "V", "PL", g)
    assert asked == [] and "SHQM7" not in SH._GATE_MENDED


SHORTER = "Your moon just changed its mind. You reach out, and it answers a moment late."
TOO_LONG = ["Tonight your moon slowly changed its whole mind about you and told nobody at all.",
            "Tonight your moon slowly changed its mind about you and told nobody at all.",
            "Tonight the moon slowly changed its whole mind about you and told no one."]      # three rewrites whose hooks all still end after 3 s (tests/test_short_fixes.py)


def test_8_the_opening_retry_runs_first_and_alone_for_a_hold_of_short_open_alone(monkeypatch):
    """A hold for short_open ALONE stays the opening retry's (SHORT_FIXES F3, LIVE_AUDIT M1): its three rewrites run, the gate mend never runs after
    them; the call site asks the opening retry first, then the gate mend."""
    from whatifs import shorts2 as SH, fakes as FK
    first = json.loads(FK.fake_reply("short_script", f"PREMISE: {MOON}\nSHORT FORMAT: S1\n"))
    first["beats"][0]["line"] = "Tonight your moon quietly changed its mind about you and told nobody. You reach out, and it answers a moment late."
    spy = _short(monkeypatch, first, fixes=[first], mends=[first], fmt="S1", at_gate=True); core.set_setting("SHORT_OPEN_RETRY_ON", "TRUE")
    n = []; real_fr = FK.fake_reply
    def fr(key, prompt):
        if key == "short_open_line": n.append(1); return json.dumps({"line": TOO_LONG[len(n) - 1]})
        return real_fr(key, prompt)
    monkeypatch.setattr(FK, "fake_reply", fr); ep = _ep()
    r = SH.run(force=True, now=T0)
    assert r["held"] and r["failed"] == ["short_open"] and spy["gates"] == [("short", ["short_open"])] * 4, spy["gates"]
    assert _keys(spy).count("short_open_line") == 3 and "short_gate_mend" not in _keys(spy) and ep not in SH._GATE_MENDED
    assert [v for v, _ in spy["voices"]] == ["voice"] + ["voice_open_retry"] * 3 and not [l for l in spy["log"] if "mended" in l]
    import inspect
    src = inspect.getsource(SH.run); a = src.index("sc, v, pl, g = _open_retry("); b = src.index("sc, v, pl, g = _gate_mend("); c = src.index("sc, v, pl, g = _ear(")
    assert a < b < c                                                                                                     # the opening retry first, then the gate mend, then the ear
