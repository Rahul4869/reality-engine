"""v12 B6b step 1 - the chair and the ladder: the Council is wired behind COUNCIL_ON, the ladder stops at it only for the memo types it can decide,
a memo stranded above it comes back once (never one he was told about), a session is due when something waits and the week is over, its round runs
in the daily learning job and never in a pause, its playbook holds every limit, and an idea waits for it and not for him. No clock: times are passed."""
import datetime as dt, json
import pytest
from whatifs import core, cli as CLI, governor as G, manage as MG
from whatifs.org import memos as MEM, registry as REG, schemas as SC, board as BRD, palace as P
from whatifs.org.schemas import MemoError
try: from whatifs.org import council as COUNCIL
except ImportError: COUNCIL = None          # red on the step's base: every test fails on its own

H = dt.timedelta(hours=1)

@pytest.fixture(autouse=True)
def _council_sits():
    core.set_setting("INVEST_CASE_ON", "TRUE")      # v12 B10 K8e: the Council is tested at real mode's value (core.py INVEST_CASE_ON TRUE)
    core.set_setting("COUNCIL_ON", "TRUE"); yield

def st(): return core.store()
def today(): return core.iso()[:10]
def ev(): return [{"source": "Feature_Ledger row", "date": today(), "type": "own data", "finding": "the check failed with a 74 second gap"}]
def problem(to="D4", frm="D8", **k):
    m = {"type": "problem_memo", "from_dept": frm, "to_depts": [to], "subject": "joke density failed at the script gate",
         "body": {"what_failed": "joke_density: a gap of 74 seconds", "where": "EP1 script gate", "attempt": 1}, "done_when": "the check passes for EP1 or the owner waives it", "evidence": ev()}
    m.update(k); return m
GOOD = {      # copied from tests/test_v12_org.py 30-50
    "research_memo": {"type": "research_memo", "from_dept": "D2", "to_depts": ["D3"], "subject": "Question hooks hold the first three seconds", "evidence": ev(),
                      "body": {"question": "Do question hooks hold better?", "findings": ["Three outliers open on a question."], "confidence": 0.6,
                               "proposed_actions": ["Test a question hook as an experiment arm."], "expected_impact": "higher 30-second retention", "target_depts": ["D4"]}},
    "assessment_memo": {"type": "assessment_memo", "from_dept": "D3", "to_depts": ["C"], "subject": "Assessment of the question hook research",
                        "body": {"memo_ref": "M-ABC123", "verdict": "test", "jury": ["family one", "family two"], "rationale": "Evidence is thin but the cost of a test is low.",
                                 "scores": {"evidence": 5, "novelty": 6, "impact": 7, "feasibility": 9, "cost": 9, "risk": 2}}},
    "creative_memo": {"type": "creative_memo", "from_dept": "D4", "to_depts": ["C"], "subject": "A nostalgia cold open as an experiment",
                      "body": {"idea": "Open on a sensory memory before the case begins.", "kind": "experiment", "rationale": "The owner named nostalgia as a breakout flavour."}},
}
def memo(t, **k): return dict(GOOD[t], **k)
def session_row(sid, started): st().append("Sessions", [{"id": sid, "key": sid, "dept": "C", "trigger": "session", "status": "ok", "started": core.iso(started)}])
def ids(ms): return [m["id"] for m in ms]
def shares(want): return {q: (0.0 if d == "risk" or (want == "reject" and d == "evidence") else 1.0) for q, d, _t in BRD.QUESTIONS}
def am(kind, want, key="q1"):
    """A research memo and the Board's assessment of it, whose checklist shares give BRD.verdict the wanted verdict (both written with COUNCIL_ON TRUE)."""
    preds = [{"action": 0, "metric": "ctr", "direction": "up", "horizon_videos": 2}] if kind == "technique" else []
    rb = {"question": f"Does the {kind} finding {key} hold for the show?", "findings": [f"The measured finding {key} holds for a channel like ours. [youtube.com]"], "confidence": 0.7,
          "proposed_actions": ["Use the finding in the next video."], "expected_impact": "higher 30-second retention", "target_depts": ["D4"], "kind": kind, "evidence_ceiling": 10,
          "predictions": preds}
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
for _t in GOOD: GOOD[_t]["owner_visible"] = False      # as their production writers type them (board.py 211, rnd.py 367, cite.py 102); an "ask" memo is owner-visible by default (schemas.py 285)


def test_the_council_is_wired_and_its_switch_makes_it_absent():
    assert REG.ENTRY["C"] == (("whatifs/cli.py", "session"),) and "C" not in REG.PENDING
    assert REG.entry_issues() == [] and REG.data_issues() == []
    assert REG.runnable("C")
    a = MEM.write(memo("assessment_memo")); assert (a["level"], a["status"], a["holder"]) == (0, "open", "C")
    core.set_setting("COUNCIL_ON", "FALSE"); assert REG.runnable("C") is False
    b = MEM.write(memo("assessment_memo", dedupe_key="off")); assert (b["level"], b["status"]) == (2, "escalated")


def test_the_ladder_stops_at_the_council_only_for_what_it_hears():
    t0 = core.now_utc(); p = MEM.write(problem(), now=t0)
    MEM.watchdog(now=t0 + 3 * H); e = MEM.get(p["id"]); assert (e["level"], e["holder"]) == (2, "owner")         # one pass, never level 1
    r = MEM.write(memo("research_memo"), now=t0); t1 = core.parse_iso(r["ack_due"]) + H
    MEM.watchdog(now=t1); e = MEM.get(r["id"]); assert (e["level"], e["holder"]) == (1, "C") and r["id"] in ids(MEM.inbox("C", now=t1))


def test_no_money_is_held_for_a_council_that_is_off():
    left_on, room_on = G.org_left_inr(), G.month_room_inr()
    core.set_setting("COUNCIL_ON", "FALSE"); assert (left_on, G.org_left_inr()) == (570.0, 420.0)
    assert round(G.month_room_inr() - room_on, 2) == 150.0


def test_a_stranded_memo_comes_back_once_and_never_after_he_was_told():
    core.set_setting("COUNCIL_ON", "FALSE")
    a = MEM.write(memo("assessment_memo")); assert a["level"] == 2
    told = MEM.write(memo("assessment_memo", dedupe_key="told")); MEM.note_owner_told(told["id"], "card-1")
    seen = MEM.write(memo("assessment_memo", dedupe_key="seen")); st().update("Memos", "id", seen["id"], {"owner_visible": "TRUE"})
    core.set_setting("COUNCIL_ON", "TRUE")
    w = ids(COUNCIL.waiting()); assert a["id"] in w and told["id"] not in w and seen["id"] not in w
    assert COUNCIL.take_up() == [a["id"]]
    e = MEM.get(a["id"]); assert (e["level"], e["status"], e["holder"]) == (0, "open", "C") and (e["escalations"][-1]["from"], e["escalations"][-1]["to"]) == (2, 0)
    assert a["id"] in ids(MEM.inbox("C")) and any(r["kind"] == "reclaim" and r["run_id"] == a["id"] for r in st().rows("Org_Audit"))
    for mid in (told["id"], seen["id"]):
        with pytest.raises(MemoError, match="already told"): MEM.reclaim(mid, "C", "taken up by a test")
    with pytest.raises(MemoError, match="only the Council"): MEM.reclaim(a["id"], "D4", "taken up by a test")
    assert COUNCIL.take_up() == []                                                                                   # once


def test_a_research_memo_goes_back_to_the_board_only_when_the_board_is_well():
    r = MEM.write(memo("research_memo")); st().update("Memos", "id", r["id"], {"level": 2, "holder": "owner", "status": "escalated"})
    v = MEM.write(problem(to="D3", frm="D3", dedupe_key="board|void"))
    assert COUNCIL.take_up() == [] and MEM.get(r["id"])["level"] == 2
    st().update("Memos", "id", v["id"], {"status": "resolved"})
    assert COUNCIL.take_up() == [r["id"]]
    e = MEM.get(r["id"]); assert (e["level"], e["holder"]) == (0, "D3") and BRD.due()


def test_a_session_is_due_only_when_something_waits_and_the_week_is_over():
    t = core.now_utc()
    assert COUNCIL.due(now=t) is False
    MEM.write(memo("assessment_memo")); assert COUNCIL.due(now=t) is True
    session_row("S-C1", t); assert COUNCIL.due(now=t) is False
    st().update("Sessions", "id", "S-C1", {"started": core.iso(t - dt.timedelta(days=8))}); assert COUNCIL.due(now=t) is True
    st().update("Sessions", "id", "S-C1", {"started": core.iso(t)}); MEM.write(memo("assessment_memo", dedupe_key="p0", urgency="P0")); assert COUNCIL.due(now=t) is True
    core.set_setting("COUNCIL_ON", "FALSE"); assert COUNCIL.due(now=t) is False


def test_the_round_runs_in_the_learning_job_and_never_in_a_pause(monkeypatch):
    from whatifs.org import runner as RUN
    r, a = am("technique", "reject")
    monkeypatch.setattr(MG, "paused", lambda: True)
    assert CLI.council_round() is False and not [r for r in st().rows("Sessions") if r.get("dept") == "C"] and MEM.get(a["id"])["status"] in SC.LIVE and not [m for m in MEM.rows() if m["type"] == "decision_memo" and m["from_dept"] == "C"]
    monkeypatch.setattr(MG, "paused", lambda: False)
    assert CLI.council_round() is True
    rows = [r for r in st().rows("Sessions") if r.get("dept") == "C"]
    assert len(rows) == 1 and (rows[0]["trigger"], rows[0]["status"]) == ("session", "ok") and RUN.verify(rows[0]) == []      # six receipts, chained
    ds = [m for m in MEM.rows() if m["type"] == "decision_memo" and m["from_dept"] == "C"]; e = MEM.get(a["id"]); assert len(ds) == 1 and e["status"] == "resolved" and e["resolution"]["kind"] == "decision_memo" and a["id"] in ds[0]["body"]["memos_cited"]
    assert CLI.council_round() is False                                                                              # the same day: not due


def test_the_councils_playbook_holds_every_limit():
    core.set_setting("PALACE_PLAYBOOK_TOKENS_BY_DEPT", '{"D4": 2400}'); P.ensure_seed()
    assert MG.v12b6b_upgrade(st()) == ["C"] and P.cap_for("C") == 3000 and P.playbook("C", record=False)["limits_left_out"] == []
    assert json.loads(core.S("PALACE_PLAYBOOK_TOKENS_BY_DEPT"))["D4"] == 2400 and MG.v12b6b_upgrade(st()) == []
    core.set_setting("V12B6B_FLIPS_DONE", ""); core.set_setting("PALACE_PLAYBOOK_TOKENS_BY_DEPT", '{"C": 2200}')
    assert MG.v12b6b_upgrade(st()) == [] and core.S("PALACE_PLAYBOOK_TOKENS_BY_DEPT") == '{"C": 2200}'


def test_an_idea_waits_for_the_council_and_not_for_him():
    t0 = core.now_utc(); session_row("S-C0", t0)
    c = MEM.write(memo("creative_memo", urgency="P2"), now=t0 + H); mid = c["id"]
    assert (c["level"], c["holder"], c["ack_due"]) == (0, "C", core.iso(t0 + 169 * H))                              # addressed to the Council: its own level, the type's own clock (84 x 2.0 h from the write)
    for h in (85, 110, 24 * 7):
        MEM.watchdog(now=t0 + h * H); e = MEM.get(mid)
        assert (e["level"], e["holder"], e["owner_notified"]) == (0, "C", "") and mid in ids(COUNCIL.waiting()), (h, e["level"], e["ack_due"])
    assert COUNCIL.due(now=t0 + 24 * 7 * H) is True
    MEM.watchdog(now=t0 + 170 * H); e = MEM.get(mid)                                                             # its own clock ran out with no session: one rung up, still the Council's
    assert (e["level"], e["holder"], e["ack_due"], e["sla_due"]) == (1, "C", core.iso(t0 + (170 + 216) * H), core.iso(t0 + (170 + 216) * H)), e      # the Council's week and two days
    for h in (200, 24 * 12, 385):
        MEM.watchdog(now=t0 + h * H); e = MEM.get(mid)
        assert (e["level"], e["holder"], e["owner_notified"]) == (1, "C", "") and mid in ids(COUNCIL.waiting()), (h, e["level"], e["ack_due"])
    MEM.watchdog(now=t0 + 387 * H); assert MEM.get(mid)["level"] == 2                                             # nothing waits unseen
    p0 = MEM.write(memo("creative_memo", urgency="P0", dedupe_key="p0"), now=t0)
    MEM.escalate(p0["id"], "a test", now=t0); e = MEM.get(p0["id"])
    assert e["level"] == 1 and e["ack_due"] == core.iso(t0 + MEM.ESCALATE_ACK_H * H)                              # a P0 memo keeps ESCALATE_ACK_H
    core.set_setting("COUNCIL_ON", "FALSE"); off = MEM.write(memo("creative_memo", urgency="P2", dedupe_key="off"), now=t0)
    assert (off["ack_due"], off["sla_due"]) == (core.iso(t0 + MEM.ESCALATE_ACK_H * H), core.iso(t0 + MEM._esc_hours(2, "P2") * H))      # HEAD's clocks


def test_the_council_cap_keeps_the_writers_cap_when_the_cell_is_empty():
    """Code review 1 (FIX-B6b-b, findings 15 and 30): an empty PALACE_PLAYBOOK_TOKENS_BY_DEPT cell is read as the writers' cap B6a sets (never as "no
    caps"), so the upgrade keeps D4's 2,400 beside C's 3,000; a cell that is not JSON is left alone and the flag says so; both call sites run it."""
    core.set_setting("V12B6B_FLIPS_DONE", ""); core.set_setting("PALACE_PLAYBOOK_TOKENS_BY_DEPT", "")
    assert MG.v12b6b_upgrade(st()) == ["C"] and json.loads(core.S("PALACE_PLAYBOOK_TOKENS_BY_DEPT")) == {"D4": 2400, "C": 3000}
    core.set_setting("V12B6B_FLIPS_DONE", ""); core.set_setting("PALACE_PLAYBOOK_TOKENS_BY_DEPT", "not json")
    assert MG.v12b6b_upgrade(st()) == [] and "not JSON" in core.S("V12B6B_FLIPS_DONE") and core.S("PALACE_PLAYBOOK_TOKENS_BY_DEPT") == "not json"
    src = open(MG.__file__, encoding="utf-8").read(); assert src.count("try: v12b6b_upgrade(st)") == 2
