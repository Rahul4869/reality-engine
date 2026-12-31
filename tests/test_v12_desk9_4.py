"""v12 B9 step 4 - D0 IS WIRED (DESIGN_B9 3.K.4; issues 30, 34): the owner's desk is the Owner Office's run 'desk' under the runner when a tick has an
input to weigh; a tick with nothing new, and a capped input that only waits for the 1st, stay a bare tick. Times are passed as `now=`; the REAL tick
job of manage reads the clock itself, and no assert here depends on its value."""
import json
import pytest
from whatifs import core
from whatifs.org import desk as DESK, registry as REG, runner as RUN

LABELS = {"kind": "other", "restated": "more of the night sky in every Short", "department": "none", "raises_breakout": False, "why": "a wish about the look",
          "needs_code": False, "new_arm": False}

@pytest.fixture(autouse=True)
def _clock_on(fresh_store, setting, monkeypatch):
    setting("DESK_CLOCK_ON", "TRUE"); setting("STRATEGY_ON", "TRUE"); setting("TWO_SCREENS_ON", "TRUE")
    monkeypatch.setattr(DESK, "weigh", lambda text: dict(LABELS))

def T(s): return core.parse_iso(s)
def _d0(): return [s for s in core.store().rows("Sessions") if s.get("dept") == "D0" and s.get("trigger") == "desk"]
def _desk(): return core.store().rows("Owner_Desk")
_tk = lambda: [t for t in core.store().rows(RUN.TTAB) if t.get("dept") == "D0" and t.get("trigger") == "desk"]
def _tick():
    from whatifs import manage as MG
    return MG.tick()
def _capped(ref, n):
    return {"n": n, "ref": ref, "sha": f"sha-{ref}", "channel": "dashboard", "verbatim": "Five long videos a month.", "verdict": "",
            "how": f"this month's money for reading your inputs {DESK.CAPPED} the 1st", "due": "2099-12-01T03:30:00Z"}

def test_d0_is_wired_and_no_longer_pending():
    assert "D0" in REG.ENTRY and "D0" not in REG.PENDING and REG.entry_issues() == [] and REG.runnable("D0")

def test_the_desks_check_is_owned_by_d0():
    """DQ-T1 (the brief of T-B9-2): step 4 makes D0 a wired department, so the desk's own check is D0's."""
    assert REG.CHECK_OWNER["owner_memos_honoured"] == "D0" and REG.check_owner("owner_memos_honoured") == "D0"

def test_the_tick_with_a_new_input_is_a_d0_run():
    core.store().append("Owner_Input", [{"input": "More of the night sky in every Short, please."}])
    _tick()
    s = _d0(); assert len(s) == 1 and s[0]["status"] == "ok", s                # ok, never a breach: RULINGS_U3b 2
    r = _desk()[-1]; assert r["verbatim"] == "More of the night sky in every Short, please." and r["verdict"], r

def test_a_tick_with_nothing_new_writes_no_session():
    _tick(); assert _d0() == []
    core.store().append("Owner_Input", [{"input": "Slower music under the hook, please."}])
    _tick(); _tick(); assert len(_d0()) == 1 and _desk()[-1]["verdict"], _d0()          # the input once; the tick after it is bare again

def test_the_paused_tick_still_answers(setting):
    setting("PAUSED", "TRUE")
    core.store().append("Owner_Input", [{"input": "Warmer colours in the Shorts, please."}])
    out = _tick()
    assert out == {"action": "paused"} and _desk()[-1]["verbatim"] == "Warmer colours in the Shorts, please." and _desk()[-1]["verdict"], (out, _desk())
    assert len(_d0()) == 1

def test_has_work_sees_a_row_not_yet_weighed():
    st = core.store(); now = T("2026-11-27T12:00:00Z")
    assert DESK.has_work(now=now) is False
    st.append("Owner_Desk", [{"n": 1, "ref": "a-1", "sha": "sha-a-1", "channel": "dashboard", "verbatim": "More stars.", "verdict": ""}])
    assert DESK.has_work(now=now) is True
    st.update("Owner_Desk", "ref", "a-1", {"verdict": "NOTED"}); assert DESK.has_work(now=now) is False
    st.append("Owner_Input", [{"input": "A new line of his."}]); assert DESK.has_work(now=now) is True

def test_a_capped_input_waiting_for_the_first_writes_no_session():
    st = core.store(); st.append("Owner_Desk", [_capped("a-9", 1)])
    assert DESK.has_work(now=T("2099-11-27T12:00:00Z")) is False and DESK.has_work(now=T("2099-11-30T12:00:00Z")) is True
    _tick(); assert _d0() == []                                     # the bare tick weighs it as today: no Sessions row of D0
    st.append("Owner_Desk", [_capped("a-10", 2)])
    DESK.run(now=T("2099-11-30T12:00:00Z")); assert len(_d0()) == 1    # inside the last day before its due: a D0 run again

def test_a_normal_d0_run_is_ok_and_reports_its_desk():
    """RULINGS_U3b 2: D0's run 'desk' reports its own output - nothing left unanswered, all of it answered - so LEARN keeps it 'ok'."""
    core.store().append("Owner_Input", [{"input": "A slower hook on the Shorts, please."}])
    _tick()
    s = _d0(); assert len(s) == 1 and s[0]["status"] == "ok" and not s[0].get("error"), s
    t = _tk(); assert len(t) == 1 and not t[0].get("novel"), t
    m = json.loads(t[0]["measures"]) if isinstance(t[0]["measures"], str) else t[0]["measures"]; assert m["left_unanswered"] == 0 and m["answered_pct"] == 100, m

def test_an_input_the_desk_could_not_answer_is_reported_and_a_capped_one_is_not():
    """RULINGS_U3b 2: the remainder is read from the desk (an input the model could not weigh is absent from the tick's return); a row capped until the 1st is not left."""
    st = core.store()
    st.append("Owner_Desk", [{"n": 1, "ref": "a-1", "sha": "sha-a-1", "channel": "dashboard", "verbatim": "More stars.", "verdict": "", "how": ""}, _capped("a-9", 2)])
    assert DESK.m_desk([{"verdict": "NOTED"}]) == {"left_unanswered": 1, "answered_pct": 50.0}
    st.update("Owner_Desk", "ref", "a-1", {"verdict": "NOTED"})
    assert DESK.m_desk([{"verdict": "NOTED"}]) == {"left_unanswered": 0, "answered_pct": 100.0}
    assert DESK.m_desk(None) == {"left_unanswered": 0, "answered_pct": 100.0} == DESK.m_desk([])      # only the capped row is left: nothing owed

def test_a_capped_row_past_its_hour_is_left(monkeypatch):
    """RULINGS_U3r B (ii) (CODEREVIEW_B9_2 B ii): RULINGS_U3b 2 leaves out of `left` a row capped UNTIL THE 1st - in its last day too (0 of 0 is 100).
    Once its `due` has passed, has_work weighs it again and a run that leaves it unanswered left it owed: it counts. A capped row with no promised hour
    (the clock was off) is not left."""
    st = core.store(); st.append("Owner_Desk", [_capped("a-9", 2)])
    monkeypatch.setattr(DESK, "now_utc", lambda: core.parse_iso("2099-11-30T12:00:00Z"))        # its last day: it still waits for the 1st
    assert DESK.m_desk([]) == {"left_unanswered": 0, "answered_pct": 100.0}
    monkeypatch.setattr(DESK, "now_utc", lambda: core.parse_iso("2099-12-01T03:31:00Z"))        # one minute past its hour, still unanswered
    assert DESK.m_desk([]) == {"left_unanswered": 1, "answered_pct": 0.0}
    st.update("Owner_Desk", "ref", "a-9", {"due": ""})                                           # no promised hour: today's rule
    assert DESK.m_desk([]) == {"left_unanswered": 0, "answered_pct": 100.0}

def test_two_inputs_in_one_tick_is_not_a_finding():
    """RULINGS_U3b 2: how many lines he writes is his day, not the desk's work - two inputs in one tick after four of one is no new finding."""
    for text in ("Warmer stars, please.", "A quieter hook, please.", "Fewer words on screen, please.", "A darker sky, please."):
        core.store().append("Owner_Input", [{"input": text}]); _tick()
    core.store().append("Owner_Input", [{"input": "Slower cuts, please."}, {"input": "A softer voice, please."}]); _tick()
    s = _d0(); assert len(s) == 5 and all(x["status"] == "ok" for x in s), s
    t = _tk(); assert len(t) == 5 and not t[-1].get("novel") and not t[-1].get("signature"), t[-1]

def test_a_desk_whose_load_fails_still_weighs_his_input(monkeypatch, capsys):
    """CR-B9 finding 6 (RULINGS_U3d 9): D0's run breaks at LOAD (the Palace cannot serve D0) - the bare tick weighs his input in the same call, and says so."""
    monkeypatch.setattr(RUN.PAL, "playbook", lambda *a, **k: {"playbook_id": ""})
    core.store().append("Owner_Input", [{"input": "A slower hook on the Shorts, please."}])
    _tick()
    r = _desk()[-1]; assert r["verbatim"] == "A slower hook on the Shorts, please." and r["verdict"], r
    assert "the owner's desk could not LOAD" in capsys.readouterr().out

def test_a_load_failure_is_filed_once_and_closed_by_a_clean_run(monkeypatch):
    """CODEREVIEW_B9_3 ruling of READERS_B9_sf 5: a LOAD failure of D0 is never silent - ONE problem memo of D0 (two failing ticks, one memo), its inputs still weighed;
    the next clean D0 run closes it."""
    from whatifs.org import memos as MEM
    real = RUN.PAL.playbook                                                                  # (RUL-U3A) no monkeypatch.context: the proof's serial runner does not give it (test_v12_floor, law L10)
    monkeypatch.setattr(RUN.PAL, "playbook", lambda *a, **k: {"playbook_id": ""})          # the Palace cannot serve D0
    core.store().append("Owner_Input", [{"input": "A slower hook on the Shorts, please."}]); _tick()
    core.store().append("Owner_Input", [{"input": "A warmer sky in the Shorts, please."}]); _tick()
    rows = _desk(); assert len(rows) == 2 and all(r["verdict"] for r in rows), rows
    ms = [m for m in MEM.find(type="problem_memo", from_dept="D0") if "LOAD" in (m["subject"] + json.dumps(m["body"]))]
    assert len(ms) == 1, ms
    mid = ms[0]["id"]
    monkeypatch.setattr(RUN.PAL, "playbook", real)                                          # the Palace serves D0 again: the next run is clean
    core.store().append("Owner_Input", [{"input": "A softer voice in the Shorts, please."}]); _tick()
    assert MEM.get(mid)["status"] == "resolved", MEM.get(mid)

def _desk_memo():
    """A problem memo to D0 in the gate's form (wraps.py gate_memos): a FAILED owner_memos_honoured."""
    from whatifs.org import memos as MEM
    ep = "EP-D0-1"; fid = "owner_memos_honoured"
    return MEM.write({"type": "problem_memo", "from_dept": "D8", "to_depts": [REG.check_owner(fid)], "subject": f"{fid} failed at the script gate for {ep}",
                      "body": {"what_failed": f"contract check {fid}: an input a day past its grace with no answer and no late notice", "where": f"{ep} script gate",
                               "attempt": 1, "check": fid, "stage": "script"},
                      "done_when": f"check {fid} passes for {ep}, or the owner waives it", "episode_id": ep, "dedupe_key": f"gate|{ep}|script|{fid}",
                      "evidence": [{"source": f"Feature_Ledger:{ep}:script:{fid}", "date": core.iso()[:10], "type": "own data", "finding": "no answer and no late notice"}]})["id"]

def _emit(s): return next(x for x in json.loads(s["steps"]) if x["step"] == "EMIT")

def test_a_problem_memo_to_the_desk_goes_up_at_its_first_run():
    """CR-B9 finding 7 (RULINGS_U3e 6): D0's ACT is native - a memo it loads goes up the ladder at once (the desk cannot repair its own code), and the
    runner's coverage check holds D0 to it; a run with no memo is no breach."""
    from whatifs.org import memos as MEM
    mid = _desk_memo(); assert MEM.get(mid)["level"] == 0
    core.store().append("Owner_Input", [{"input": "More of the night sky in every Short, please."}])
    _tick()
    m = MEM.get(mid); assert m["level"] >= 1 and m["holder"] != "D0", m
    s = _d0(); assert len(s) == 1 and s[0]["status"] == "ok" and not s[0].get("error"), s
    assert _emit(s[0])["handled"] == 1, _emit(s[0])
    core.store().append("Owner_Input", [{"input": "Warmer stars, please."}])
    _tick()                                                                        # leg 2: the same tick without the memo
    s = _d0(); assert len(s) == 2 and s[1]["status"] == "ok" and not s[1].get("error") and _emit(s[1])["handled"] == 0, s

def test_a_breach_that_is_not_at_load_is_never_swallowed(monkeypatch, capsys):
    """READERS_B9_tg 1 (RULINGS_U3d 9): only a LOAD breach falls back to the bare tick; every other breach of D0 (here EMIT's 'loaded and ignored', the coverage
    check that holds D0 to its ACT) is raised and never told as 'could not LOAD'."""
    def boom(*a, **k): raise RUN.ContractBreach("EMIT", "inbound memo M-1 (problem_memo) was loaded and ignored")
    monkeypatch.setattr(RUN, "work", boom)
    core.store().append("Owner_Input", [{"input": "A slower hook on the Shorts, please."}])
    with pytest.raises(RUN.ContractBreach): DESK.run(now=T("2026-12-01T10:00:00Z"))
    assert "could not LOAD" not in capsys.readouterr().out

def test_the_runners_crash_memo_about_the_desk_is_closed_by_a_clean_run_not_sent_up():
    """READERS_B9_tg 2: the runner's memo about D0's own run (runner.py _crash_memo: from D0, to D0, body.error_class) is skipped by D0's `_act` - the next clean
    run closes it as repair_verified (runner.py 329-331); it is never escalated, never marked deferred."""
    from whatifs.org import memos as MEM
    mid = MEM.write({"type": "problem_memo", "from_dept": "D0", "to_depts": ["D0"], "subject": "D0 desk stopped: TimeoutError",
                     "body": {"what_failed": "the desk run stopped with TimeoutError: weigh timed out", "where": "D0 desk", "attempt": 1, "error_class": "TimeoutError"},
                     "done_when": "a D0 desk run finishes all six steps", "links": {"trigger": "desk"},
                     "evidence": [{"source": "Sessions:S-X", "date": "2026-11-20", "type": "own data", "finding": "weigh timed out"}],
                     "dedupe_key": "crash|D0|desk||TimeoutError"})["id"]
    assert MEM.get(mid)["level"] == 0
    core.store().append("Owner_Input", [{"input": "More of the night sky in every Short, please."}])
    _tick()
    m = MEM.get(mid); assert m["level"] == 0 and not m.get("escalations") and m["status"] != "open", m
    s = _d0(); assert len(s) == 1 and s[0]["status"] == "ok", s
