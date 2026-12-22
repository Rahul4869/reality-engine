"""v12 B8b steps 4, 6, 7 (DESIGN_B8b, section 2a) - the doctor's notes become rules and checks: every note is logged with a type from a closed list (a clean script is
counted too); a type whose rule is running and that code can count is measured on every script the room writes and joins the writer's ONE revision; the check
doctor_learned asks only "did our own measure run"; the note rate since the rule against the days before it is the rule's exam. Fake notes, planted Candidates rows
and Doctor_Notes rows, fixed times passed in (no clock, no unseeded randomness), no keys, no network."""
import datetime as dt
import pytest
from whatifs import core, contract as CON, room2 as R2, models as M, doctor as DOC
from whatifs.core import store, iso
from whatifs.org import learning as LRN, rnd as RND, registry as REG, memos as MEM
from tests.test_v12_v4c_4 import _open as _open_doctor, SC, OLD4, NOW as DOC_NOW

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)
PAYOFF = "payoff: the question 'who took the key' is opened but never answered; answer it before the end"


def _rows(tab="Doctor_Notes"): return store().rows(tab)


def _grad(t, state="running since 2026-12-01"):
    """A planted Candidates row: the rulebook's trial of the doctor-note rule of type t, in the state given."""
    store().append("Candidates", [{"id": f"C-{t}", "ts": iso(NOW), "kind": "machine", "title": f"doctor note: {t}", "how": "{}", "sources": "[]", "policy": "{}",
                                   "filed_by": "D10", "state": state, "ticket": "", "note": ""}])


# ------------------------------------------------------------------ step 4: every note is logged with a type from a closed list
def test_a_type_the_list_does_not_hold_is_other():
    n = LRN.notes("EP1", [{"type": "logic_hole", "note": "a"}, {"type": "made_up_by_a_model", "note": "b"}, {"type": "slow_beat", "note": "c"}], "fable", now=NOW)
    rs = _rows(); assert n == 3 and [r["type"] for r in rs] == ["logic_hole", "other", "slow_beat"] and all(r["episode_id"] == "EP1" and r["maker"] == "fable" for r in rs)
    assert set(r["type"] for r in rs) - {"other"} <= set(LRN.NOTE_TYPES)


def test_a_note_is_stored_scrubbed_and_cut():
    LRN.notes("EP2", [{"type": "slow_beat", "note": "see key=ABCDEFGHIJKLMN12345 " + "y" * 300, "beat": "b" * 90}], "fable", now=NOW)
    r = _rows()[0]; assert len(r["note"]) == 200 and "ABCDEFGHIJKLMN12345" not in r["note"] and r["note"].startswith("see key=***") and len(r["beat"]) == 40


def test_notes_off_writes_nothing(setting):
    setting("DOCTOR_NOTES_ON", "FALSE")
    assert LRN.notes("EP3", [{"type": "slow_beat", "note": "a"}], "fable", now=NOW) == 0 and LRN.notes("EP3", [], "fable", now=NOW) == 0 and _rows() == []


def test_a_script_with_no_note_is_counted_as_doctored():
    assert LRN.notes("EP4", [], "fable", now=NOW) == 1
    rs = _rows(); assert len(rs) == 1 and rs[0]["type"] == "none" and rs[0]["episode_id"] == "EP4" and rs[0]["note"] == ""
    LRN.notes("EP5", [{"type": "none", "note": "a model's own word"}], "fable", now=NOW)              # a model's own type "none" is NOT the clean mark
    assert [r["type"] for r in _rows() if r["episode_id"] == "EP5"] == ["other"] and "none" not in LRN.NOTE_TYPES


def test_a_retried_call_logs_nothing_twice():
    items = [{"type": "slow_beat", "note": "a"}, {"type": "logic_hole", "note": "b"}]
    assert LRN.notes("EP6", items, "fable", now=NOW) == 2 and LRN.notes("EP6", items, "fable", now=NOW) == 0 and len(_rows()) == 2
    setting_max = core.S("DOCTOR_NOTES_MAX", int); assert LRN.notes("EP7", [{"type": "slow_beat", "note": str(i)} for i in range(setting_max + 5)], "fable", now=NOW) == setting_max


def test_the_doctors_site_logs_each_note_and_a_clean_script(setting, monkeypatch):
    """V4c's site (doctor.run) calls LRN.notes once after the reply - also when the reply holds no edit - and a log that fails never stops a script."""
    _open_doctor(setting, monkeypatch)
    edit = {"line": 4, "old": OLD4, "new": OLD4[:-1] + ", truly.", "why": "the loop is never closed", "drive": "d", "type": "unpaid_setup"}
    monkeypatch.setattr(DOC, "read", lambda script, playbook="", ep="": [edit]); monkeypatch.setattr(DOC, "_pair", lambda a, b, ep: "first" if "truly" in a else "second")
    DOC.run(SC, "EPD1", now=DOC_NOW)
    rs = [r for r in _rows() if r["episode_id"] == "EPD1"]; assert [(r["type"], r["note"], r["beat"], r["maker"]) for r in rs] == [("unpaid_setup", "the loop is never closed", "4", M.route("doctor")[0])]
    monkeypatch.setattr(DOC, "read", lambda script, playbook="", ep="": [])
    DOC.run(SC + "\nOne more line.", "EPD2", now=DOC_NOW)
    assert [r["type"] for r in _rows() if r["episode_id"] == "EPD2"] == ["none"]
    monkeypatch.setattr(LRN, "notes", lambda *a, **k: 1 / 0)                                               # a log that fails: the script still goes on
    monkeypatch.setattr(DOC, "read", lambda script, playbook="", ep="": [edit])
    assert DOC.run(SC + "\nA third line.", "EPD3", now=DOC_NOW) and len(store().rows("Doctor")) == 3


# FIX-GJ-J10 (RULING_GJ J10-2): the doctor's reply carries a `type`; without it every real note is "other", no type graduates, and steps 6-7 never fire
def test_the_doctor_is_asked_for_a_type_of_the_closed_list(monkeypatch):
    """The ask names every NOTE_TYPES word and "other": in the sentence that says what each mends, and as the `type` of the JSON shape asked for."""
    seen = []
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, *a, **k: seen.append((role, str(system))) or {"edits": []})
    assert DOC.read(SC, playbook="p", ep="EP-TYPE") == [] and [r for r, _ in seen] == ["doctor"]
    head, shape = seen[0][1].split("PLAYBOOK:")[0].split("Return JSON only:")
    assert "Name each edit's TYPE" in head and '"other" when none fits' in head and all(t in head for t in LRN.NOTE_TYPES), head
    assert '"type": "<' + "|".join(LRN.NOTE_TYPES + ("other",)) + '>"' in shape, shape


def test_a_real_shaped_reply_stores_its_type(setting, monkeypatch):
    """The real site and the real read with the fake doctor's reply (no type planted by the test): the Doctor_Notes row is "slow_beat", not "other"."""
    _open_doctor(setting, monkeypatch)
    monkeypatch.setattr(DOC, "_pair", lambda a, b, ep: "first" if "truly" in a else "second")
    DOC.run(SC, "EPT1", now=DOC_NOW)
    rs = [r for r in _rows() if r["episode_id"] == "EPT1"]
    assert [(r["type"], r["note"], r["beat"]) for r in rs] == [("slow_beat", "a plainer ending", "4")], rs


def test_three_doctored_scripts_from_fake_replies_give_graduated_its_type(setting, monkeypatch):
    """The chain from fake replies alone: three doctored scripts log the typed note; the type the rows hold is a type whose rule the rulebook can run
    (`graduated`) and that step 6 measures. (note_rules, job J11, files the trial from these rows; here the trial's Candidates row is planted.)"""
    _open_doctor(setting, monkeypatch)
    monkeypatch.setattr(DOC, "_pair", lambda a, b, ep: "first" if "truly" in a else "second")
    for i in range(3): DOC.run(SC + f"\nLine number {i} ends it.", f"EPC{i}", now=DOC_NOW)
    types = [r["type"] for r in _rows()]
    t = types[0]; assert len(types) == 3 and types == [t] * 3 and t in LRN.NOTE_TYPES and t in LRN.NOTE_MEASURES, types
    assert not LRN.graduated(t) and LRN.self_notes(TEXT, {}, loops=LOOPS) == {}
    _grad(t)
    assert LRN.graduated(t) and list(LRN.self_notes(TEXT, {}, loops=LOOPS)) == [t]


# ------------------------------------------------------------------ step 6: the code measure that catches it without the doctor; check doctor_learned
LOOPS = [{"open": "who took the key", "closed_in_beat": ""}]
TEXT = "## BEAT 1\nYou stand in the dark hall and the lamp goes out.\n## BEAT 2\nSomeone took the key and nobody says who."


def test_a_type_whose_trial_does_not_run_measures_nothing():
    assert LRN.self_notes(TEXT, {}, loops=LOOPS) == {}                                                       # no Candidates row at all
    _grad("unpaid_setup", "trial")                                                                           # a row that is not running
    assert LRN.self_notes(TEXT, {}, loops=LOOPS) == {}
    _grad("slow_beat", "dropped: x"); assert LRN.self_notes(TEXT, {}, loops=LOOPS) == {}
    store().update("Candidates", "id", "C-unpaid_setup", {"state": "running since 2026-12-01"})
    got = LRN.self_notes(TEXT, {}, loops=LOOPS)
    assert list(got) == ["unpaid_setup"] and len(got["unpaid_setup"]) == 1 and got["unpaid_setup"][0].startswith("payoff: the question 'who took the key'")
    assert "logic_hole" not in LRN.NOTE_MEASURES and "unsourced_claim" not in LRN.NOTE_MEASURES            # card rules by design: code cannot count them


def test_a_learned_finding_joins_the_one_revision(setting, monkeypatch):
    _grad("unpaid_setup"); setting("RETENTION_GATE_ON", "FALSE")
    monkeypatch.setitem(LRN.NOTE_MEASURES, "unpaid_setup", lambda script, spine, loops=None: [PAYOFF, PAYOFF + " (again)", "payoff: a third", "payoff: a fourth", "payoff: a fifth"])
    seen = []; real = M.ask
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, *a, **k: (seen.append((role, prompt)), real(role, system, prompt, *a, **k))[1])
    d = {}; script, verdict = R2.write({"premise": "What if the Moon vanished?", "promise": {}}, "BRIEF", d, "EPLEARN")
    rev = [p for r, p in seen if r == "rewrite"]
    assert len(rev) == 1 and PAYOFF in rev[0] and "payoff: a fourth" in rev[0] and "payoff: a fifth" not in rev[0], rev          # ONE revision; at most DOCTOR_SELF_MAX findings
    assert d["doctor_learned"] == {"types": ["unpaid_setup"], "found": {"unpaid_setup": 5}, "at": iso()[:10], "on": True} and d["room_v2"].get("revised_with", 0) >= 4


def test_a_learned_finding_buys_no_call_the_cost_model_does_not_hold(setting, monkeypatch):
    """TO VERIFY (i): a script whose fixes are only learned findings costs the ONE revision the long video's "writing" line already holds (costguard: every text call,
    its task count None) - the paid-call counter sees exactly one `rewrite` and no call of any other new kind."""
    from tests import paid_calls as PC
    from whatifs import costguard as CG
    _grad("unpaid_setup"); setting("RETENTION_GATE_ON", "FALSE")
    monkeypatch.setitem(LRN.NOTE_MEASURES, "unpaid_setup", lambda script, spine, loops=None: [PAYOFF])
    c = PC.watch(monkeypatch)
    d = {}; R2.write({"premise": "What if the Moon vanished?", "promise": {}}, "BRIEF", d, "EPCOST")
    assert c["text:rewrite"] == 1 and set(c) <= {k for k in c if k.startswith("text:")} | {"vision"}, dict(c)
    writing = next(l for l in CG.lines("long") if l["key"] == "writing")
    assert "text:" in writing["calls"] and writing["calls"]["text:"] is None


def test_without_a_running_rule_the_room_still_records_that_nothing_was_due(setting):
    d = {}; R2.write({"premise": "What if the Moon vanished?", "promise": {}}, "BRIEF", d, "EPNONE")
    assert d["doctor_learned"] == {"types": [], "found": {}, "at": iso()[:10], "on": True}


def test_a_learned_measure_that_did_not_run_fails_doctor_learned():
    _grad("unpaid_setup"); room = {"drafts": ["a"], "winner": "a", "scores": [1.0]}
    res, why = CON.p_doctor_learned({"d": {"room_v2": room, "doctor_learned": {"types": [], "found": {}}}})
    assert res == CON.FAIL and "a learned measure did not run: unpaid_setup" in why
    res, why = CON.p_doctor_learned({"d": {"room_v2": room}}); assert res == CON.FAIL                       # the key itself is missing
    res, _ = CON.p_doctor_learned({"d": {"room_v2": room, "doctor_learned": {"types": ["unpaid_setup"], "found": {"unpaid_setup": 0}}}}); assert res == CON.PASS


def test_doctor_learned_never_fails_on_a_count():
    _grad("unpaid_setup"); _grad("slow_beat")
    res, why = CON.p_doctor_learned({"d": {"room_v2": {}, "doctor_learned": {"types": ["slow_beat", "unpaid_setup"], "found": {"slow_beat": 99, "unpaid_setup": 40}}}})
    assert res == CON.PASS and "99" in why


def test_a_script_the_room_did_not_write_is_na_never_failed():
    _grad("unpaid_setup")
    res, why = CON.p_doctor_learned({"d": {}}); assert res == CON.NA and "the room did not write this script" in why
    assert CON.p_doctor_learned({})[0] == CON.NA


def test_doctor_learned_is_na_with_nothing_due_or_the_notes_off(setting):
    assert CON.p_doctor_learned({"d": {"room_v2": {}}})[0] == CON.NA                                          # no type is running as a rule
    _grad("slow_beat"); setting("DOCTOR_NOTES_ON", "FALSE")
    assert CON.p_doctor_learned({"d": {"room_v2": {}}})[0] == CON.NA


def test_doctor_learned_is_the_organisations_check():
    assert "doctor_learned" in RND.ORG_CHECKS and "doctor_learned" not in RND.metrics()                         # a code fault of ours, never a research topic
    stage = {f[0]: f[1] for f in CON.FEATURES}; assert stage["doctor_learned"] == "script" and REG.CHECK_OWNER["doctor_learned"] == "D10"
    assert RND.SHOW_CHECKS == 83 and len(stage) - len(RND.ORG_CHECKS) == RND.SHOW_CHECKS                      # the measured value (the memo's 62 is the older count)  # MG-3: 72 -> 73 MEASURED on the merged tree (94 - 21; GJ-J7 13ff9b5 compilation_words, a show check)  # JOB 3: 75 -> 80 BY DESIGN (+ short_story, short_type, short_open_move, short_scenes, short_bed)


# ------------------------------------------------------------------ step 7: the doctor's notes are the exam of the rule they made
F = NOW


def _scripts(prefix, n, ts, hit=0, t="unpaid_setup", other="none"):
    """n doctored scripts at time ts, `hit` of them with a note of type t; the rest one row of `other` (a clean script is ONE row "none")."""
    store().append("Doctor_Notes", [{"id": f"{prefix}{i}", "ts": iso(ts), "episode_id": f"{prefix}E{i}", "type": t if i < hit else other, "beat": "", "note": "x", "maker": "fable"}
                                    for i in range(n)])


def _case(t="unpaid_setup", n=6):
    cid = LRN.file("question", f"note:{t}", f"doctor note {t} falls once its rule runs", "note_rate", "down", "note_rate", n, F + 28 * DAY, now=F)
    return next(r for r in store().rows("Docket") if r["id"] == cid)


def _heard(case):
    c = LRN.hear(case, store(), F + 28 * DAY)
    return c if c["verdict"] else LRN.hear(c, store(), F + 60 * DAY)           # a case short on its day gets ONE extension, then it is answered


def test_the_note_rate_counts_only_scripts_since_the_rule():
    _scripts("B", 6, F - 5 * DAY, hit=6); _scripts("S", 6, F + 2 * DAY, hit=0)
    c = _case(); r = LRN._read_note_rate(c, store(), F + 28 * DAY)
    assert r["n"] == 6 and r["value"] == 0.0 and r["base"] == 1.0 - 0.15 and "6 of 6 scripts before, 0 of 6 since" in r["why"]
    assert _heard(c)["verdict"] == "held"


def test_a_stopped_doctor_is_not_measured_never_zero():
    _scripts("B", 6, F - 5 * DAY, hit=3); c = _case()                           # the doctor wrote nothing since the rule's day
    r = LRN._read_note_rate(c, store(), F + 28 * DAY); assert r["n"] == 0 and r["value"] is None
    done = _heard(c); assert done["verdict"] == "unanswered" and done["value"] in ("", None) and "not measured" in done["why"]


def test_a_clean_script_lowers_the_rate():
    _scripts("B", 6, F - 5 * DAY, hit=5); _scripts("S", 8, F + 2 * DAY, hit=1)       # seven of the eight since are "none" rows: 1 of 8, never 1 of 1
    c = _case(); r = LRN._read_note_rate(c, store(), F + 28 * DAY)
    assert r["n"] == 8 and r["value"] == 1 / 8 and "5 of 6 scripts before, 1 of 8 since" in r["why"] and _heard(c)["verdict"] == "held"


def test_a_fall_inside_the_margin_is_not_held():
    _scripts("B", 9, F - 5 * DAY, hit=5); _scripts("S", 6, F + 2 * DAY, hit=3)       # 5 of 9 against 3 of 6 is no fall (the base is 0.406)
    c = _case(); r = LRN._read_note_rate(c, store(), F + 28 * DAY)
    assert round(r["base"], 3) == 0.406 and r["value"] == 0.5 and _heard(c)["verdict"] == "failed"


def test_a_thin_before_window_is_not_measured():
    _scripts("B", 5, F - 5 * DAY, hit=5); _scripts("S", 8, F + 2 * DAY, hit=0)       # under DOCTOR_NOTE_MIN_N scripts before the rule: nothing to fall from
    c = _case(); r = LRN._read_note_rate(c, store(), F + 28 * DAY)
    assert r["n"] == 0 and r["value"] is None and r["base"] is None and _heard(c)["verdict"] == "unanswered"
    _scripts("O", 9, F - 40 * DAY, hit=9)                                         # scripts older than DOCTOR_NOTE_DAYS are not "before" either
    assert LRN._read_note_rate(c, store(), F + 28 * DAY)["n"] == 0


def test_a_small_share_can_still_hold():
    _scripts("B", 20, F - 5 * DAY, hit=0)
    for i in range(3): store().update("Doctor_Notes", "id", f"B{i}", {"type": "slow_beat"})                       # 3 of 20 before: slow_beat
    for i in range(3, 6): store().update("Doctor_Notes", "id", f"B{i}", {"type": "unpaid_setup"})                 # 3 of 20 before: unpaid_setup
    _scripts("S", 20, F + 2 * DAY, hit=0)
    store().update("Doctor_Notes", "id", "S0", {"type": "slow_beat"})                                              # 1 of 20 since
    store().update("Doctor_Notes", "id", "S1", {"type": "unpaid_setup"}); store().update("Doctor_Notes", "id", "S2", {"type": "unpaid_setup"})        # 2 of 20 since
    held, failed = _case("slow_beat"), _case("unpaid_setup")
    assert round(LRN._read_note_rate(held, store(), F)["base"], 3) == 0.075 and _heard(held)["verdict"] == "held" and _heard(failed)["verdict"] == "failed"


def test_a_note_verdict_is_told_to_d1_and_d10_with_the_two_counts():
    _scripts("B", 6, F - 5 * DAY, hit=5); _scripts("S", 8, F + 2 * DAY, hit=1)
    c = _heard(_case()); LRN.MOVERS["question"](c, store(), F + 60 * DAY)
    memo = next(m for m in MEM.rows() if m["type"] == "performance_memo" and m["dedupe_key"] == f"verdict|{c['id']}")
    assert sorted(memo["to_depts"]) == ["D1", "D10"] and "5 of 6 scripts before, 1 of 8 since" in memo["body"]["changes"][0]
