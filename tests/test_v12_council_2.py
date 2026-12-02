"""v12 B6b step 2 - the engine compiles before anyone decides; what the Board already judged: a dry run changes nothing and says what apply would,
an idea enters the Palace as a test, a case that aired is never changed by lever, a rejection is closed by a decision that cites it, an accepted fact
becomes a ticket the engine executes, a fact the engine would refuse is never decided as a change, an assessment nobody can recompute is refused and
the Board is told, and a decision is read by Learning (and Strategy when it is on). No clock: times are passed."""
import datetime as dt, json
import pytest
from whatifs import core, cli as CLI
from whatifs.org import memos as MEM, board as BRD, palace as PAL, registry as REG, runner as ORG
from whatifs.org import execute as EXE
try: from whatifs.org import council as COUNCIL
except ImportError: COUNCIL = None          # red on the step's base: every test fails on its own

@pytest.fixture(autouse=True)
def _council_sits():
    core.set_setting("INVEST_CASE_ON", "TRUE")      # v12 B10 K8e: the Council is tested at real mode's value (core.py INVEST_CASE_ON TRUE)
    core.set_setting("COUNCIL_ON", "TRUE"); yield

def st(): return core.store()
def today(): return core.iso()[:10]
def ev(): return [{"source": "Feature_Ledger row", "date": today(), "type": "own data", "finding": "the check failed with a 74 second gap"}]
def round_(): return CLI.council_round()
def age_sessions(days=8):
    for s in st().rows("Sessions"):
        if s.get("dept") == "C": st().update("Sessions", "id", s["id"], {"started": core.iso(core.now_utc() - dt.timedelta(days=days))})
def shares(want): return {q: (0.0 if d == "risk" or (want == "reject" and d == "evidence") else 1.0) for q, d, _t in BRD.QUESTIONS}

def am(kind, want, key="q1"):
    """A research memo and the Board's assessment of it, whose checklist shares give BRD.verdict the wanted verdict (both written with COUNCIL_ON TRUE)."""
    preds = [{"action": 0, "metric": "ctr", "direction": "up", "horizon_videos": 2}] if kind == "technique" else []
    rb = {"question": f"Does the {kind} finding {key} hold for the show?", "findings": [f"The measured finding {key} holds for a channel like ours. [youtube.com]"], "confidence": 0.7,
          "proposed_actions": ["Use the finding in the next video."], "expected_impact": "higher 30-second retention", "target_depts": ["D4"], "kind": kind, "evidence_ceiling": 10,
          "predictions": preds, "cases": [{"action": 0, "number": "long_hours_per_video_28d", "by": "more watch hours per long video", "horizon_videos": 2}]}      # v12 B10 K8c: the researcher's number (INVEST gate)
    r = MEM.write({"type": "research_memo", "from_dept": "D2", "to_depts": ["D3"], "subject": f"Research {key}: a {kind} question", "evidence": ev(), "body": rb,
                   "owner_visible": False, "dedupe_key": f"research|{key}"})
    fams = {"claude": shares(want), "gemini": shares(want)}; min_ev = float(core.S("BOARD_MIN_EVIDENCE", float))
    v, sc = BRD.verdict(fams, 10, 0.0, kind, len(preds), "", min_ev); assert v == want
    a = MEM.write({"type": "assessment_memo", "from_dept": "D3", "to_depts": ["C"], "subject": f"Assessment ({v}): {r['subject']}"[:140],
                   "body": {"memo_ref": r["id"], "scores": sc, "verdict": v, "jury": ["claude:opus", "gemini:gem_pro"], "rationale": f"{v.upper()} by code on the test's own checklist shares.",
                            "checklist": {"families": fams, "min_evidence": min_ev, "orders": 2}, "canary": "rejected by claude, gemini (memo B)", "kind": kind,
                            "evidence_ceiling": 10, "author_family": "", "predictions": len(preds), "cost_inr": 0.0},
                   "evidence": ev(), "links": {"research": r["id"], "session": "S-BOARD"}, "owner_visible": False, "dedupe_key": f"assess|{r['id']}"})
    assert BRD.assessment_issues(a) == []
    return r, a

def decisions(): return [m for m in MEM.rows() if m["type"] == "decision_memo" and m["from_dept"] == "C"]
def tickets(): return [m for m in MEM.rows() if m["type"] == "ticket"]
ITEM = {"kind": "tool_fact", "title": "Shorts may carry one pinned comment", "summary": "A Short may carry one pinned comment that links the long video.",
        "departments": ["D4"], "stages": ["all"], "topic_tags": ["research", "tool"], "evidence": None, "priority": 2}
def item(**k): return dict(ITEM, evidence=ev(), **k)
def ticket(cls="A", target="palace:fact|pinned", value=None, dept="D4", tid="M-TEST01", key="t1"):
    return {"id": tid, "type": "ticket", "from_dept": "C", "to_depts": [dept], "subject": "A ticket of the test", "done_when": "the Execution Engine verified the change or took it back",
            "body": {"lever_class": cls, "target": target, "value": item() if value is None else value, "acceptance_test": "a later run of D4 is served the item", "rollback": "retire the item",
                     "case": COUNCIL._code_case("A ticket of the test", ["M-ABC123"], "a later run of D4 is served the item", core.now_utc())},      # v12 B10 K8e: code's own case (the INVEST gate is on)
            "dedupe_key": f"test|{key}"}
def written(t): return MEM.write({k: v for k, v in t.items() if k != "id"})
def decided(t):
    """v12 B10 K8e: the Council's decision that cites the written ticket - in real mode the session always writes it (council.py), and the INVEST gate reads its word (execute._start)."""
    return MEM.write({"type": "decision_memo", "from_dept": "C", "to_depts": t["to_depts"], "subject": "TEST: the Council's decision that cites the ticket",
                      "body": {"decision": "Do it: the change of the test.", "why": "TEST: the Council's word the INVEST gate reads (execute._start).", "memos_cited": ["M-ABC123"],
                               "lever_class": t["body"]["lever_class"], "tickets": [t["id"]], "owner_approval": False}})
TABS = ("Tickets", "Lever_Changes", PAL.TAB)


def test_a_dry_run_changes_nothing_and_says_what_apply_would():
    t = ticket(); before = {x: st().rows(x) for x in TABS}
    why, plan = EXE.dry_run(t)
    assert why == "" and plan and plan["target"] == f"palace:{PAL.item_id('fact|pinned')}"
    assert {x: st().rows(x) for x in TABS} == before
    why, plan = EXE.dry_run(ticket(target="b4-push-in")); assert plan is None and why == "the target of a knowledge or rule lever is 'palace:<item key or id>'"
    why, plan = EXE.dry_run(ticket(cls="E", target="whatifs/episode.py")); assert plan is None and "not the Council's to order" in why
    w = written(t); decided(w)                                                  # v12 B10 K8e: the apply of a medium change starts on C's word
    assert EXE.apply(w) == "applied"                                   # one planner for both


def test_an_idea_enters_the_palace_as_a_test_never_as_accepted():
    for word, want in (("test", "testing"), ("", "accepted")):
        val = item(title=f"Idea {word or 'plain'}: one pinned comment", summary=f"A Short may carry one pinned comment ({word or 'plain'}) that links the long video.",
                   **({"as": word} if word else {}))
        w = written(ticket(target=f"palace:idea|{word}", value=val, key=f"idea{word}")); decided(w)
        assert EXE.apply(w) == "applied"
        it = PAL.get(PAL.item_id(f"idea|{word}")); assert it["status"] == want and "as" not in it
        if want == "testing": assert it["summary"] in json.dumps(PAL.playbook("D4", record=False), default=str)


def test_a_case_that_aired_is_never_changed_by_lever():
    for tags, refused in ((["case-record", "aired-202611200900"], True), (["case-record"], False)):
        key = f"case|{len(tags)}"; title = f"The case of the {len(tags)} tags"
        PAL.add(item(key=key, kind="world_canon", title=title, topic_tags=tags), "council")
        t = ticket(target=f"palace:{key}", value=item(kind="world_canon", title=title, topic_tags=tags, summary="Another summary of the case that the show put on air."), key=key)
        why, plan = EXE.dry_run(t)
        if refused:
            assert plan is None and "never changed by lever" in why
            w = written(t); decided(w); assert EXE.apply(w) == "refused"
        else: assert why == "" and plan


def test_the_board_said_no_and_the_council_closes_it_with_a_decision():
    r, a = am("technique", "reject"); round_()
    ds = decisions(); assert len(ds) == 1; d = ds[0]
    assert d["body"]["lever_class"] == "none" and d["body"]["tickets"] == [] and {r["id"], a["id"]} <= set(d["body"]["memos_cited"]) and not tickets()
    e = MEM.get(a["id"]); assert e["status"] == "resolved" and e["resolution"]["kind"] == "decision_memo" and d["id"] in json.dumps(e["resolution"])
    rows = [x for x in st().rows("Council_Log") if x["kind"] == "decision"]; assert len(rows) == 1 and (rows[0]["item_ref"], rows[0]["decision"]) == (f"memo:{a['id']}", d["id"])
    assert EXE.decision_issues()[0] == []


def test_an_accepted_fact_becomes_a_ticket_the_engine_executes():
    r, a = am("tool", "accept"); round_()
    d = decisions()[0]; assert d["body"]["lever_class"] == "A" and len(d["body"]["tickets"]) == 1
    t = MEM.get(d["body"]["tickets"][0])
    assert t["type"] == "ticket" and t["from_dept"] == "C" and t["to_depts"][0] in r["body"]["target_depts"] and REG.runnable(t["to_depts"][0]) and t["body"]["decision_ref"] == d["id"]
    EXE.engine_tick()
    assert next(x for x in st().rows("Tickets") if x["id"] == t["id"])["state"] == "applied"
    it = PAL.get(t["body"]["target"].split(":", 1)[1]) or PAL.get(PAL.item_id(t["body"]["target"].split(":", 1)[1]))
    assert it["status"] == "accepted" and [e["source"] for e in it["evidence"]] == [e["source"] for e in r["evidence"]]
    assert it["derived_from"] == [r["id"], a["id"], t["id"], d["id"]]         # CHOICE (T-B6b-2): the planner adds the ticket and its decision after K8's two (execute.py _plan_knowledge refs)
    age_sessions(); r2, a2 = am("policy", "accept", key="q2"); round_()
    d2 = decisions()[-1]; assert d2["body"]["lever_class"] == "D" and MEM.get(d2["body"]["tickets"][0])["body"]["value"]["kind"] == "policy_rule"


def test_a_fact_the_engine_would_refuse_is_never_decided_as_a_change():
    core.set_setting("EXEC_RULES_PER_DEPT", "1")
    st().append("Tickets", [dict(EXE._row_of(ticket(cls="D", tid="M-RULE01"), core.now_utc()), state="applied")])
    r, a = am("policy", "accept"); round_()
    d = decisions()[0]
    assert d["body"]["lever_class"] == "none" and "the rulebook of" in d["body"]["why"] and d["links"]["refused"] and d["body"]["tickets"] == [] and not tickets()
    assert MEM.get(a["id"])["status"] == "resolved"


def test_an_assessment_nobody_can_recompute_is_refused_and_the_board_is_told():
    r, a = am("tool", "accept")
    st().update("Memos", "id", a["id"], {"body": json.dumps(dict(a["body"], verdict="reject"))})
    round_()
    assert MEM.get(a["id"])["status"] == "rejected" and not decisions()
    assert any(m["type"] == "problem_memo" and m["from_dept"] == "C" and m["to_depts"] == ["D3"] and str(m["dedupe_key"]).startswith("council|untrusted|") for m in MEM.rows())


def test_a_decision_is_read_by_learning_and_by_strategy_when_it_is_on():
    core.set_setting("STRATEGY_ON", "FALSE"); am("technique", "reject"); round_()
    age_sessions(); core.set_setting("STRATEGY_ON", "TRUE"); am("technique", "reject", key="q2"); round_()
    d1, d2 = decisions(); assert (d1["to_depts"], d2["to_depts"]) == (["D10"], ["D10", "D1"])
    ORG.work("D10", "daily", "", lambda b: {"n": 1}, measure=dict)
    e = MEM.get(d1["id"]); assert e["status"] == "resolved" and e["resolution"]["kind"] == "read_by_all"
