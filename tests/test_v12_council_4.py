"""v12 B6b step 4 - the check council_held: it steps aside when there is nothing to judge, a memo that waits past the week fails until the Council
meets (a production job runs the session first), a decision nobody made in a session, one that is not the Board's verdict, a ticket that does not name
its decision and a closed memo the decision does not cite all fail, the Council never spends past its cap unasked, and a spent cap never holds a video.
No clock: times are passed."""
import datetime as dt, json
import pytest, time_machine
from whatifs import core, cli as CLI, contract as CON
from whatifs.org import memos as MEM, board as BRD, registry as REG, rnd as RND
try: from whatifs.org import council as COUNCIL
except ImportError: COUNCIL = None          # red on the step's base: every test fails on its own

D = dt.timedelta(days=1)
def NOW(): return core.now_utc()

@pytest.fixture(autouse=True)
def _council_sits():
    core.set_setting("INVEST_CASE_ON", "TRUE")      # v12 B10 K8e: the Council is tested at real mode's value (core.py INVEST_CASE_ON TRUE)
    core.set_setting("COUNCIL_ON", "TRUE"); core.set_setting("ORG_SINCE", core.iso(NOW() - 30 * D)); yield

def st(): return core.store()
def ev(now=None): return [{"source": "Feature_Ledger row", "date": core.iso(now)[:10] if now else core.iso()[:10], "type": "own data", "finding": "the check failed with a 74 second gap"}]
def round_(): return CLI.council_round()
def decisions(): return [m for m in MEM.rows() if m["type"] == "decision_memo" and m["from_dept"] == "C"]
def problems(): return COUNCIL.held_issues()[0]
def has(words): return any(words in x for x in problems())
def put_body(mid, **ch): st().update("Memos", "id", mid, {"body": json.dumps(dict(MEM.get(mid)["body"], **ch))})
def spend(inr): st().append("Org_Audit", [{"ts": core.iso(), "dept": "C", "budget": "org", "cost_inr": inr, "kind": "run", "run_id": "S-SPEND"}])
def shares(want): return {q: (0.0 if d == "risk" or (want == "reject" and d == "evidence") else 1.0) for q, d, _t in BRD.QUESTIONS}

def am(kind, want, key="q1", now=None, urg="P1"):
    """As in tests/test_v12_council_2.py: a research memo and the Board's assessment of it whose checklist gives the wanted verdict."""
    preds = [{"action": 0, "metric": "ctr", "direction": "up", "horizon_videos": 2}] if kind == "technique" else []
    rb = {"question": f"Does the {kind} finding {key} hold for the show?", "findings": [f"The measured finding {key} holds for a channel like ours. [youtube.com]"], "confidence": 0.7,
          "proposed_actions": ["Use the finding in the next video."], "expected_impact": "higher 30-second retention", "target_depts": ["D4"], "kind": kind, "evidence_ceiling": 10,
          "predictions": preds, "cases": [{"action": 0, "number": "long_hours_per_video_28d", "by": "more watch hours per long video", "horizon_videos": 2}]}      # v12 B10 K8c: the researcher's number (INVEST gate)
    r = MEM.write({"type": "research_memo", "from_dept": "D2", "to_depts": ["D3"], "subject": f"Research {key}: a {kind} question", "evidence": ev(now), "body": rb,
                   "owner_visible": False, "dedupe_key": f"research|{key}"}, now=now)
    fams = {"claude": shares(want), "gemini": shares(want)}; min_ev = float(core.S("BOARD_MIN_EVIDENCE", float))
    v, sc = BRD.verdict(fams, 10, 0.0, kind, len(preds), "", min_ev); assert v == want
    a = MEM.write({"type": "assessment_memo", "from_dept": "D3", "to_depts": ["C"], "urgency": urg, "subject": f"Assessment ({v}): {r['subject']}"[:140],
                   "body": {"memo_ref": r["id"], "scores": sc, "verdict": v, "jury": ["claude:opus", "gemini:gem_pro"], "rationale": f"{v.upper()} by code on the test's own checklist shares.",
                            "checklist": {"families": fams, "min_evidence": min_ev, "orders": 2}, "canary": "rejected by claude, gemini (memo B)", "kind": kind,
                            "evidence_ceiling": 10, "author_family": "", "predictions": len(preds), "cost_inr": 0.0},
                   "evidence": ev(now), "links": {"research": r["id"], "session": "S-BOARD"}, "owner_visible": False, "dedupe_key": f"assess|{r['id']}"}, now=now)
    assert BRD.assessment_issues(a) == []
    return r, a


def test_the_check_steps_aside_when_there_is_nothing_to_judge():
    core.set_setting("COUNCIL_ON", "FALSE"); assert "switched off" in COUNCIL.held_issues()[2] and CON.p_council_held({})[0] == CON.NA
    core.set_setting("COUNCIL_ON", "TRUE"); core.set_setting("ORG_SINCE", core.iso(NOW() - 3 * D)); assert "judged from 8 days" in COUNCIL.held_issues()[2]
    core.set_setting("ORG_SINCE", core.iso(NOW() - 30 * D)); assert "nothing has waited" in COUNCIL.held_issues()[2] and CON.p_council_held({})[0] == CON.NA


def test_a_memo_that_waits_past_the_week_fails_until_the_council_meets():
    am("technique", "reject", now=NOW() - 9 * D)
    assert has("has not met") and CON.p_council_held({})[0] == CON.FAIL
    assert COUNCIL.overdue() is True
    CLI.council_catch_up()
    v, line = CON.p_council_held({}); assert v == CON.PASS and line.startswith("1 session(s)"), line


def test_a_decision_nobody_made_in_a_session_fails():
    MEM.write({"type": "decision_memo", "from_dept": "C", "to_depts": ["D10"], "subject": "Council: a decision nobody made", "owner_visible": False, "dedupe_key": "forged",
               "body": {"decision": "Change the hook of every video at once.", "why": "Because a test wrote it by hand.", "memos_cited": ["M-NONE01"], "lever_class": "none",
                        "tickets": [], "owner_approval": False}})
    assert has("was not made in a session of the Council")


def test_a_decision_that_is_not_the_boards_verdict_fails():
    r, a = am("technique", "reject"); round_(); d = decisions()[0]
    assert problems() == []
    put_body(d["id"], lever_class="A"); assert has("says lever class A but the assessment's verdict is reject")
    put_body(d["id"], lever_class="none"); assert problems() == []
    put_body(a["id"], verdict="accept"); assert has("is not the code's verdict")


def test_a_ticket_must_name_its_decision_and_a_closed_memo_must_be_cited():
    r, a = am("tool", "accept"); round_(); d = decisions()[0]; tid = d["body"]["tickets"][0]
    assert problems() == []
    put_body(tid, decision_ref=""); assert has("does not name this decision")
    put_body(tid, decision_ref=d["id"]); assert problems() == []
    put_body(d["id"], memos_cited=[r["id"]]); assert has("does not cite it")


def test_the_council_never_spends_past_its_cap_unasked():
    spend(200); assert has("spent Rs 200") and CON.p_council_held({})[0] == CON.FAIL
    am("technique", "reject", urg="P0"); assert not has("spent Rs")


def test_council_held_is_the_organisations_own_check():
    row = next(f for f in CON.FEATURES if f[0] == "council_held"); assert row[1] == "script"
    assert REG.check_owner("council_held") == "C" and "council_held" in RND.ORG_CHECKS and "council_held" not in RND.metrics() and REG.data_issues() == []


@time_machine.travel(dt.datetime(2026, 12, 16, 12, 0, tzinfo=dt.timezone.utc), tick=False)      # THE CALENDAR (22 Dec 2026): a day of its own - in a month's last CATCH_UP_H hours overdue() already asks the next month, whose cap is not spent
def test_a_spent_cap_never_holds_a_video():
    core.set_setting("ORG_SINCE", core.iso(NOW() - 30 * D))
    spend(REG.caps()["C"]); t9 = NOW() - 9 * D
    st().append("Sessions", [{"id": "S-OLD", "key": "S-OLD", "dept": "C", "trigger": "session", "status": "ok", "started": core.iso(t9)}])
    r, a = am("technique", "reject", now=t9)
    assert not has("has not met")
    v, line = CON.p_council_held({}); assert v != CON.FAIL and "1 wait for the month to turn" in line, line
    assert COUNCIL.overdue() is False
    st().update("Memos", "id", a["id"], {"urgency": "P0"}); assert has("has not met") and CON.p_council_held({})[0] == CON.FAIL
    st().update("Memos", "id", a["id"], {"urgency": "P1"}); assert not has("has not met")
    nm = (NOW().replace(day=1) + 32 * D).replace(day=1, hour=1)                                 # the month turned: the cap is free, so the memo is late again
    assert any("has not met" in x for x in COUNCIL.held_issues(now=nm)[0])
    st().append("Sessions", [{"id": "S-NEXT", "key": "S-NEXT", "dept": "C", "trigger": "session", "status": "ok", "started": core.iso(nm)}])       # the round ran (CHOICE: a session row at that time)
    assert not any("has not met" in x for x in COUNCIL.held_issues(now=nm + dt.timedelta(hours=1))[0])


@pytest.mark.parametrize("old, big, held", [(-10, 60, False), (40, 10, True)])
def test_one_costly_session_over_cap_does_not_hold_the_month(old, big, held):
    """Code review 1 finding 12 (RULINGS_U2l): the spend check leaves out the newest session's own cost - one costly session never holds the month; money
    over the cap before it still fails."""
    cap = float(REG.caps().get("C") or 0)
    def audit(rid, inr): st().append("Org_Audit", [{"ts": core.iso(), "dept": "C", "budget": "org", "cost_inr": inr, "kind": "run", "run_id": rid}])
    audit("S-OLD", cap + old); audit("S-BIG", big)
    st().append("Sessions", [{"id": "S-OLD", "dept": "C", "trigger": "session", "status": "ok", "started": core.iso(NOW() - dt.timedelta(hours=1))}])          # READERS_B6b_tg TG3: the newest is S-BIG, never the older
    st().append("Sessions", [{"id": "S-BIG", "dept": "C", "trigger": "session", "status": "ok", "started": core.iso(NOW())}])
    assert has("spent Rs") is held


@pytest.mark.parametrize("name", ["due", "take_up"])
def test_a_council_precheck_crash_is_logged_and_never_stops_the_job(monkeypatch, name):
    """Code review 1 finding 13 (RULINGS_U2l, KEEP): a crash before the session is a WARN line that names it, and the job goes on."""
    said = []
    def boom(*a, **k): raise RuntimeError("boom")
    if name == "take_up": monkeypatch.setattr(COUNCIL, "due", lambda *a, **k: True)
    monkeypatch.setattr(COUNCIL, name, boom); monkeypatch.setattr(CLI, "log", lambda m, *a, **k: said.append((m, a)))
    assert CLI.council_round() is False and any("RuntimeError: boom" in m and "WARN" in a for m, a in said)


def test_a_spent_cap_waits_and_a_p0_sits():
    """Code review 1 finding 21 (FIX-B6b-d): with the month's cap spent a due session waits - council_round says False and no session row is written; an
    owner question (P0) sits all the same (the round passes urgency=COUNCIL.urgency() to the runner)."""
    spend(REG.caps()["C"]); am("technique", "reject")
    mine = lambda: [r for r in st().rows("Sessions") if r.get("dept") == "C"]
    assert COUNCIL.due() is True and COUNCIL.urgency() == "P1"
    assert round_() is False and mine() == [] and decisions() == []
    am("technique", "reject", key="q2", urg="P0")
    assert COUNCIL.urgency() == "P0" and round_() is True and mine() and decisions()


def test_the_spend_check_lets_the_room_of_one_session_through():
    """Code review 1 finding 22 (FIX-B6b-d): exactly the cap plus the room one session may cost (SESSION_EST_INR) is not past the cap; one rupee more is."""
    lim = float(REG.caps()["C"]) + COUNCIL.SESSION_EST_INR
    spend(lim); assert not has("spent Rs")
    spend(1); assert has("spent Rs")


def test_an_owner_question_the_council_answered_this_month_still_covers_its_spend():
    """Code review 1 finding 22 (FIX-B6b-d): a P0 memo the Council resolved by a decision this month counts as asked, not only one still waiting."""
    am("technique", "reject", urg="P0"); round_()
    assert [m for m in MEM.rows() if m["urgency"] == "P0" and m["status"] == "resolved"]
    spend(200); assert not has("spent Rs")


def test_a_forged_decision_of_findings_an_unclear_fact_or_an_unknown_basis_fails():
    """Code review 1 finding 29 (FIX-B6b-d): a stored decision of basis findings must be a lever A decision with tickets, a fact read as unclear changes
    nothing, and a basis the Council does not have is refused. (The whole list of issues is read: the check shows only the first two of a decision.)"""
    am("technique", "reject"); round_(); d = decisions()[0]; ln = dict(d["links"]); assert problems() == []
    def issues(): return COUNCIL.decision_issues(MEM.get(d["id"]), {x["id"]: x for x in MEM.rows()}, st())
    def put(**ch): st().update("Memos", "id", d["id"], {"links": json.dumps(dict(ln, **ch))})
    put(basis="findings"); assert any("accepts findings with lever class none and 0 ticket(s)" in x for x in issues())
    put(basis="mystery"); assert any("its basis is not one the Council has" in x for x in issues())
    put(basis="jury", reading="unclear"); put_body(d["id"], lever_class="A", tickets=["M-NONE01"])
    assert any("reads the fact as unclear but says lever class A with 1 ticket(s)" in x for x in issues())


@pytest.mark.parametrize("mult, told", [(3, True), (1, False)])
def test_the_newest_sessions_big_overrun_is_told_and_never_held(mult, told):
    """RULINGS_U3j 5b (READERS_B6b_sf N-b): a newest session that cost over twice the estimate is a WARN line, and holds nothing."""
    cap = float(REG.caps().get("C") or 0); big = mult * COUNCIL.SESSION_EST_INR
    for rid, inr in (("S-OLD", cap - 10), ("S-BIG", big)): st().append("Org_Audit", [{"ts": core.iso(), "dept": "C", "budget": "org", "cost_inr": inr, "kind": "run", "run_id": rid}])
    st().append("Sessions", [{"id": "S-BIG", "dept": "C", "trigger": "session", "status": "ok", "started": core.iso(NOW())}])
    core._logbuf.clear(); assert has("spent Rs") is False
    assert bool([x for x in core._logbuf if "S-BIG" in x["message"] and "its overrun is told" in x["message"]]) is told
