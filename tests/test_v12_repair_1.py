"""v12 B7 step 1 - the book, the repair run, the proof (DESIGN_B7 step 1 with its REVIEW CHANGES 3 and 8): one repair memo a try, written by the
repairing department to QA (D8), its problem the gate's own memo, closed BY the repair memo only on the gate's PASS row of a later run."""
import pytest
from whatifs.org import memos as MEM, repairs as RP, runner as RUN, wraps as WR

EP = "EPB7S1"
FID = "opening_footage"
WHY = "the archive could not be read"

@pytest.fixture(autouse=True)
def loop(setting):
    setting("REPAIR_LOOP_ON", "TRUE"); setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE")
    return setting

def _repair(ep=EP, fid=FID, why=WHY):
    """A D6 `repair` run whose act returns `_out(...)`, as the archive's re-fetch does."""
    return RUN.work("D6", "repair", ep, lambda b: RP._out(b, ep, "script", [(fid, why)], {"fixed": True}), measure=RP.m_repair, key=fid)

def _gate(status, ep=EP, fid=FID):
    """A real D8 script-gate run with the gate's own hooks; its ledger row for `fid` says `status`."""
    g = {"ok": status == "PASS", "failed": [] if status == "PASS" else [(fid, WHY)], "rows": [{"feature": fid, "status": status}]}
    return RUN.work("D8", "script_gate", ep, lambda b: g, measure=WR.m_gate, lesson=WR.gate_lessons, emit=WR.gate_memos(ep, "script"), settle=WR.gate_settle(ep, "script"))

def _one(ep=EP, **k):
    r = MEM.find(None, live=False, episode_id=ep, **k); assert len(r) == 1, r
    return r[0]

def test_every_pair_of_proofs_is_taken_by_memos_resolve():
    """V2 (REVIEW CHANGE 8): every pair `proofs` hands the runner is resolved once by hand first - the runner settles with no try, so a refused pair would stop the gate run."""
    _repair(); rm, pm = _one(type="repair_memo"), _one(type="problem_memo")
    MEM.resolve(pm["id"], "D8", "repair_memo", rm["id"]); MEM.resolve(rm["id"], "D8", "repair_verified", f"Feature_Ledger:{EP}:script:{FID}:PASS")
    _repair(ep="EPB7S1B"); r2 = _one(ep="EPB7S1B", type="repair_memo"); MEM.resolve(r2["id"], "D8", "repair_refused", f"Feature_Ledger:EPB7S1B:script:{FID}:FAIL")
    _repair(ep="EPB7S1C"); r3 = _one(ep="EPB7S1C", type="repair_memo"); MEM.resolve(r3["id"], "D8", "repair_refused", "Episodes:EPB7S1C:DROPPED")
    assert [MEM.get(i)["status"] for i in (pm["id"], rm["id"], r2["id"], r3["id"])] == ["resolved"] * 4

def test_the_book_never_gives_more_tries_than_the_law(monkeypatch, setting):
    monkeypatch.setitem(RP.BOOK, "x_check", {"act": "refetch", "tries": 2, "paid": False, "fix": "a fix of more than ten letters"})
    assert RP.tries("x_check") == 2 and RP.tries(FID) == 1 and RP.tries("no_row_of_the_book") == 0
    setting("REPAIR_MAX", "1"); assert RP.tries("x_check") == 1 and RP.tries(FID) == 1

def test_with_the_loop_off_nothing_is_tried(setting):
    setting("REPAIR_LOOP_ON", "FALSE"); assert not RP.on() and RP.tries(FID) == 0
    out = [("M1", "repair_verified", "x")]; assert RP.proofs(EP, "script", {FID: "PASS"}, out) is out

def test_with_the_organisation_off_nothing_is_tried_and_no_memo_is_written(setting):
    for k in ("ORG_ON", "PALACE_ON"):
        setting(k, "FALSE"); assert not RP.on() and RP.tries(FID) == 0
        n = len(MEM.rows()); out = [("M1", "repair_verified", "x")]
        assert RP.proofs(EP, "script", {FID: "PASS"}, out) is out and len(MEM.rows()) == n
        assert RP.rewrite(EP, "2026-12-01T15:00:00Z", [(FID, "x")]) is False and len(MEM.rows()) == n      # RUL-MU2fix 29: a call that COULD write a memo
        setting(k, "TRUE")
    assert RP.on() and RP.tries(FID) == 1

def test_a_repair_run_leaves_one_repair_memo_to_qa():
    _repair(); rm, pm = _one(type="repair_memo"), _one(type="problem_memo")
    assert rm["to_depts"] == ["D8"] and rm["from_dept"] == "D6" and rm["body"]["problem_ref"] == pm["id"] and pm["dedupe_key"] == f"gate|{EP}|script|{FID}"
    assert rm["links"]["try"] == 1 and rm["links"]["check"] == FID and rm["links"]["stage"] == "script" and rm["links"]["act"] == "refetch" and rm["urgency"] == "P1"
    assert RP.tried(EP, FID) == 1 and RP.tried(EP, "viewer_promise") == 0 and rm["session_id"] == RUN.last_session("D6", "repair", EP)
    assert pm["to_depts"] == ["D6"] and pm["attempt"] == 1 and rm["status"] in MEM.LIVE

def test_the_gates_own_memo_is_never_counted_twice_by_the_repair():
    first = MEM.write(WR.gate_memo(EP, "script", FID, "the gate's own words for the broken archive"))
    assert RP.problem(EP, "script", FID, WHY) == first["id"]
    _repair(); pm = _one(type="problem_memo")
    assert pm["id"] == first["id"] and pm["attempt"] == 1 and _one(type="repair_memo")["body"]["problem_ref"] == first["id"]

def test_a_pass_after_a_repair_closes_the_problem_by_the_repair_memo():
    _repair(); _gate("PASS"); pm, rm = _one(type="problem_memo"), _one(type="repair_memo")
    assert pm["status"] == "resolved" and pm["resolution"]["kind"] == "repair_memo" and pm["resolution"]["ref"] == rm["id"] and pm["resolution"]["by"] == "D8"
    assert rm["status"] == "resolved" and rm["resolution"]["kind"] == "repair_verified" and rm["resolution"]["ref"] == f"Feature_Ledger:{EP}:script:{FID}:PASS"

def test_a_fail_after_a_repair_refuses_the_repair():
    _repair(); _gate("FAIL"); pm, rm = _one(type="problem_memo"), _one(type="repair_memo")
    assert rm["status"] == "resolved" and rm["resolution"]["kind"] == "repair_refused" and rm["resolution"]["ref"] == f"Feature_Ledger:{EP}:script:{FID}:FAIL"
    assert pm["status"] in MEM.LIVE and pm["attempt"] == 2

def test_the_gate_memo_is_the_memo_it_was(monkeypatch):
    monkeypatch.setattr(WR, "iso", lambda *a, **k: "2026-11-27T09:00:00Z")
    assert WR.gate_memo("EP1", "script", "joke_density", "a gap of 74 s") == {
        "type": "problem_memo", "from_dept": "D8", "to_depts": ["D4"], "subject": "joke_density failed at the script gate for EP1",
        "body": {"what_failed": "contract check joke_density: a gap of 74 s", "where": "EP1 script gate", "attempt": 1, "check": "joke_density", "stage": "script"},
        "done_when": "check joke_density passes for EP1, or the owner waives it", "episode_id": "EP1", "dedupe_key": "gate|EP1|script|joke_density",
        "evidence": [{"source": "Feature_Ledger:EP1:script:joke_density", "date": "2026-11-27", "type": "own data", "finding": "a gap of 74 s"}]}
