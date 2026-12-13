"""v12 B7 step 3 - the check `problem_loop_closed` (DESIGN_B7 step 3 with REVIEW CHANGE 2 and RULINGS_U2b ruling 2): the loop's record OF THIS
VIDEO, judged at its final gate - a problem closed by a repair is proven by the gate's PASS row, no class is repaired more often than its row of
the book allows, no repair run is without its memo. A repair that did not work is a hold, never a fault of the record."""
import pytest
from whatifs import contract as CON
from whatifs.core import store
from whatifs.org import memos as MEM, registry as REG, repairs as RP, rnd as RND, runner as RUN, wraps as WR

EP = "EPB7S3"
FID = "opening_footage"
WHY = "the archive could not be read"

@pytest.fixture(autouse=True)
def loop(setting):
    setting("REPAIR_LOOP_ON", "TRUE"); setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE")
    return setting

def _repair(ep=EP, fid=FID, key=None):
    """A D6 `repair` run THROUGH THE RUNNER whose act returns `_out(...)`: the Sessions row and the Memos row are the runner's own; its key is its
    try's (RULINGS_U1g 5: `RP.run_key`)."""
    return RUN.work("D6", "repair", ep, lambda b: RP._out(b, ep, "script", [(fid, WHY)], {"fixed": True}), measure=RP.m_repair, key=key or RP.run_key(ep, fid))

def _gate(status, ep=EP, fid=FID):
    """A real D8 script-gate run with the gate's own hooks; its ledger row for `fid` says `status`."""
    g = {"ok": status == "PASS", "failed": [] if status == "PASS" else [(fid, WHY)], "rows": [{"feature": fid, "status": status}]}
    return RUN.work("D8", "script_gate", ep, lambda b: g, measure=WR.m_gate, lesson=WR.gate_lessons, emit=WR.gate_memos(ep, "script"), settle=WR.gate_settle(ep, "script"))

def _one(ep=EP, **k):
    r = MEM.find(None, live=False, episode_id=ep, **k); assert len(r) == 1, r
    return r[0]

def _verdict(ep=EP): return CON.p_problem_loop_closed({"ep": ep})

def test_a_clean_record_passes_and_says_what_was_repaired():
    _repair(); _gate("PASS")
    assert RP.issues(EP) == [] and _verdict() == (CON.PASS, "1 repairs on record: 1 proven by the gate, 0 refused, 0 waiting for their gate")

def test_a_problem_closed_by_an_unproven_repair_fails():
    _repair(); rm, pm = _one(type="repair_memo"), _one(type="problem_memo")
    MEM.resolve(pm["id"], "D8", "repair_memo", rm["id"])                                            # forged by the test: no gate run proved the repair
    want = f"problem {pm['id']} was closed by a repair the gate never proved"
    assert RP.issues(EP) == [want] and _verdict() == (CON.FAIL, want)                                # the repair memo is still waiting
    MEM.resolve(rm["id"], "D8", "repair_refused", f"Feature_Ledger:{EP}:script:{FID}:PASS")          # a PASS ref under another kind is no proof either
    assert RP.issues(EP) == [want] and _verdict()[0] == CON.FAIL

def test_a_repair_verified_without_a_pass_row_fails():
    _repair(); rm, pm = _one(type="repair_memo"), _one(type="problem_memo")
    MEM.resolve(pm["id"], "D8", "repair_memo", rm["id"]); MEM.resolve(rm["id"], "D8", "repair_verified", f"Feature_Ledger:{EP}:script:{FID}:FAIL")
    assert RP.issues(EP) == [f"problem {pm['id']} was closed by a repair the gate never proved"] and _verdict()[0] == CON.FAIL

def test_a_second_repair_of_a_one_try_class_fails():
    _repair(); _repair()
    assert [str(r.get("key")) for r in store().rows(RUN.STAB) if (r.get("dept"), r.get("trigger"), r.get("episode_id")) == ("D6", "repair", EP)] == [f"{FID}|1", f"{FID}|2"]
    assert len(MEM.find(None, live=False, type="repair_memo", episode_id=EP)) == 2 and RP.row(FID)["tries"] == 1
    assert RP.issues(EP) == [f"{FID} of {EP} was repaired 2 times (the book allows 1)"] and _verdict()[0] == CON.FAIL

def test_a_repair_run_without_its_memo_fails():
    RUN.work("D6", "repair", EP, lambda b: {"fixed": False}, measure=RP.m_repair, key=FID)          # an "ok" run whose Out holds no repair memo
    sid = RUN.last_session("D6", "repair", EP); assert sid
    v = _verdict(); assert RP.issues(EP) == [f"repair run {sid} left no repair memo"] and v[0] == CON.FAIL and sid in v[1]

def test_a_repair_that_did_not_work_fails_nothing():
    _repair(); _gate("FAIL")
    assert _one(type="repair_memo")["resolution"]["kind"] == "repair_refused" and _one(type="problem_memo")["status"] in MEM.LIVE
    assert RP.issues(EP) == [] and _verdict() == (CON.PASS, "1 repairs on record: 0 proven by the gate, 1 refused, 0 waiting for their gate")

def test_off_is_not_judged(setting):
    setting("REPAIR_LOOP_ON", "FALSE"); assert _verdict() == (CON.NA, "the repair loop is switched off (REPAIR_LOOP_ON)")
    setting("REPAIR_LOOP_ON", "TRUE"); setting("ORG_ON", "FALSE"); assert _verdict()[0] == CON.NA

def test_it_is_an_org_check_never_a_show_metric():
    assert "problem_loop_closed" in RND.ORG_CHECKS and "problem_loop_closed" not in RND.metrics() and RND.SHOW_CHECKS == 82      # RUL-MU2r1 G8: 62 -> 67, the five added on the U1 stack (rnd.py line 23): look_bar, short_look (DRAWN-b), psyche_tags, short_psyche, cliffhanger (V4b); the other two clauses read true alone  # GJ-J1 (v12 V5 step 12, miss 307): + evidence_first, moved by its MEASURED value  # MG-3: 72 -> 73 MEASURED on the merged tree (94 - 21; GJ-J7 13ff9b5 compilation_words, a show check)  # JOB 3: 75 -> 80 BY DESIGN (+ short_story, short_type, short_open_move, short_scenes, short_bed)
    assert [f[1] for f in CON.FEATURES if f[0] == "problem_loop_closed"] == ["final"] and REG.check_owner("problem_loop_closed") == "D8"

def test_a_fault_on_another_videos_record_holds_nothing_here():
    RUN.work("D6", "repair", "EPB7S3B", lambda b: {"fixed": False}, measure=RP.m_repair, key=FID)  # a fault on another video's record
    _repair(); _gate("PASS")
    assert RP.issues("EPB7S3B") and _verdict("EPB7S3B")[0] == CON.FAIL
    assert RP.issues(EP) == [] and _verdict()[0] == CON.PASS

def test_a_video_with_no_repair_reads_na_never_pass():
    """Code review 1 of B7 finding 9 (RULINGS_U3d 4): a video with no repair memo has nothing for the loop to prove - N/A, never a PASS counted in the
    final gate's pass rate; repaired and proven by its gate, it passes as before."""
    assert _verdict() == (CON.NA, "no repair on this video: the loop had nothing to prove")
    _repair(); _gate("PASS")
    assert _verdict()[0] == CON.PASS
