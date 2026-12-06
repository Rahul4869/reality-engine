"""v12 B7b step 3 - a rollback is a problem on the record, a class and a lesson (DESIGN_B7b step 3, issue 31): the engine's rollback leaves ONE
problem memo from the lever's owner to the department that asked (class `Rollback`, a stop class of step 1), never a card for him; a later
verified change of the target closes it; a target taken back ROLLBACK_LESSON_MIN times inside FAILURE_LESSON_DAYS is ONE failure lesson for
both departments, written in the Council's session. The engine is run for real (tests/test_v12_exec.py 139), on the test's own clock."""
import datetime as dt
import pytest
from whatifs import core
from whatifs.org import memos as MEM, palace as PAL, repairs as RP, execute as EXE, runner as RUN, levers as LV
from whatifs.org import council as COUNCIL

T0 = dt.datetime(2026, 11, 2, 12, 0, tzinfo=dt.timezone.utc)
H, D = dt.timedelta(hours=1), dt.timedelta(days=1)
KEY = "JOKE_EVERY_SEC_LONG"
LATER = T0 + 15 * D                                                 # the next change of the same target, after the first was taken back
AGAIN = f"Change {KEY} once more"

@pytest.fixture(autouse=True)
def loop(setting):
    setting("REPAIR_LOOP_ON", "TRUE"); setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE")
    setting("ORG_PROMPT_INJECT", "FALSE")                           # the engine is judged alone (tests/test_v12_exec.py `_engine_alone`)
    return setting

def _take(b): b.take(); return {"x": 1}

def _apply(value=10, at=T0, frm="D1", subject=None):
    """A setting ticket from `frm` to the lever's owner D4, applied by the engine at `at` (tests/test_v12_exec.py `applied_setting`, on the test's clock)."""
    t = MEM.write({"type": "ticket", "from_dept": frm, "to_depts": ["D4"], "subject": subject or f"Change {KEY} for the next videos",
                   "body": {"lever_class": "B", "target": KEY, "value": value, "acceptance_test": "the next video passes its check with the new value",
                            "rollback": "put the earlier value back"}, "done_when": "the change is verified by later evidence or rolled back"}, now=at)
    RUN.run("D4", "write", _take, episode="EP1", now=at, measure=lambda o: {"units": 30}); EXE.reconcile(now=at)
    assert EXE._get(t["id"], core.store())["state"] == "applied"
    return t

def _rolled(value=10, at=T0, **k):
    """... then taken back by the engine: no evidence inside the window (tests/test_v12_exec.py 139) - the same `why` every time."""
    t = _apply(value, at, **k)
    assert EXE.reconcile(now=at + 14 * D + H)["moved"] == {t["id"]: "applied -> rolled_back"}
    return t

def _verified(at):
    """A video made after the change of `at` passed every check of the lever: the engine verifies the change (tests/test_v12_exec.py 97)."""
    RUN.run("D4", "write", _take, episode="EP2", now=at + H, measure=lambda o: {"units": 30})
    core.store().append("Feature_Ledger", [{"ts": core.iso(at + H), "episode_id": "EP2", "stage": "script", "feature": f, "status": "PASS",
                                            "evidence": "measured by the gate"} for f in LV.LEVERS[KEY]["checks"]])
    return EXE.reconcile(now=at + 2 * H)["moved"]

def _memos(): return MEM.find(core.store(), live=False, type="problem_memo", error_class="Rollback")

def _lesson(st=None): return PAL.get(PAL.item_id(f"fl:lever:{KEY}"), st or core.store())

def test_a_rollback_leaves_one_problem_memo_to_the_sender():
    t = _rolled(); ms = _memos(); row = EXE._get(t["id"], core.store())
    assert len(ms) == 1 and ms[0]["from_dept"] == "D4" and ms[0]["to_depts"] == ["D1"] and ms[0]["body"]["error_class"] == "Rollback"
    assert ms[0]["dedupe_key"] == f"rollback|B|{KEY}" and ms[0]["links"].get("trigger") == f"lever B {KEY}" and not ms[0]["episode_id"]
    assert ms[0]["evidence"][0]["source"] == f"Lever_Changes:{row['change_id'] or row['id']}" and "is back at" in ms[0]["evidence"][0]["finding"]
    assert ms[0]["body"]["what_failed"] == f"the change of {KEY} to 10 was taken back: no evidence within 14 days"

def test_a_second_rollback_of_the_same_target_is_the_same_memo_one_attempt_more():
    _rolled(); first = _memos()[0]["id"]; _rolled(at=LATER, subject=AGAIN)          # the SAME new value and the SAME why: only the change differs
    ms = _memos()
    assert [m["id"] for m in ms] == [first] and ms[0]["attempt"] == 2 and ms[0]["status"] in MEM.LIVE

def test_a_rollback_memo_never_becomes_a_card_for_him():
    _rolled(); mid = _memos()[0]["id"]
    for i in range(1, 6): MEM.watchdog(now=T0 + 14 * D + H + i * 10 * D)      # aged past every clock of the ladder
    m = MEM.get(mid)
    assert m["level"] >= 2 and not m["owner_visible"] and m["status"] in MEM.LIVE
    assert not [r for r in core.store().rows("Owner_Actions") if r["kind"] == "org_stuck" and "was taken back by the engine" in str(r.get("text"))]

def test_a_fault_in_the_loop_never_stops_a_rollback(monkeypatch):
    said = []
    def boom(*a, **k): raise RuntimeError("the loop broke")
    monkeypatch.setattr(RP, "rollback_memo", boom); monkeypatch.setattr(EXE, "log", lambda msg, *a, **k: said.append(str(msg)))
    t = _rolled()
    assert EXE._get(t["id"], core.store())["state"] == "rolled_back" and MEM.get(t["id"])["status"] == "resolved" and _memos() == []
    assert any("left no memo (RuntimeError: the loop broke)" in s for s in said)

def test_a_verified_change_of_the_target_closes_the_rollback_memo():
    _rolled(); mid = _memos()[0]["id"]; t2 = _apply(12, LATER, subject=AGAIN)
    assert _verified(LATER) == {t2["id"]: "applied -> verified"}
    m = MEM.get(mid)
    assert m["status"] == "resolved" and m["resolution"]["kind"] == "repair_verified" and m["resolution"]["by"] == "D4" and m["resolution"]["ref"].startswith("Lever_Changes:")

def test_one_rollback_is_not_yet_a_lesson():
    _rolled()
    assert RP.rolled(core.store(), T0 + 20 * D) == [] and _lesson() is None
    assert RP.stops(core.store(), T0 + 20 * D)[("D4", f"lever B {KEY}", "Rollback")]["n"] == 1      # a class all the same (step 1)

def test_two_rollbacks_of_one_target_are_one_lesson_for_the_sender_and_the_levers_owner():
    _rolled(); _rolled(at=LATER, subject=AGAIN)
    done = RP.rolled(core.store(), T0 + 30 * D); r = _lesson()
    assert len(done) == 1 and done[0].get("result") != "refused" and r is not None and r["status"] == "accepted" and r["kind"] == "failure_lesson"
    assert sorted(r["departments"]) == ["D1", "D4"] and r["title"] == f"Own data: {KEY} was taken back 2 times, the last inside 30 days"
    assert "no evidence within 14 days" in r["summary"] and r["summary"].endswith("Do not ask for this change again without new evidence.")

def test_the_council_session_writes_the_rollback_lessons(monkeypatch):
    _rolled(); _rolled(at=LATER, subject=AGAIN); seen = []

    class Stop(Exception): pass

    class Brief:
        session_id = "S-TEST"; memos = []
        def take(self): return {}

    def findings(st_, now_):
        seen.append(_lesson(st_)); raise Stop()
    monkeypatch.setattr(COUNCIL, "now_utc", lambda: T0 + 30 * D); monkeypatch.setattr(COUNCIL, "findings", findings)
    with pytest.raises(Stop): COUNCIL.session(Brief())
    assert len(seen) == 1 and seen[0] is not None and seen[0]["status"] == "accepted"

def test_a_rollback_lesson_the_palace_refuses_is_said_with_its_reason(monkeypatch):
    """RULINGS_U3i 3: `rolled` says a refused rollback lesson aloud with its reason, as `lessons` does (tests/test_v12_repair_7.py 92)."""
    _rolled(); _rolled(at=LATER, subject=AGAIN); logs = []; real = PAL.check

    def check(item, now=None):
        c, p = real(item, now)
        return c, (p + ["planted refusal"]) if str((item or {}).get("key") or "").startswith("fl:lever:") else p
    monkeypatch.setattr(PAL, "check", check); monkeypatch.setattr(RP, "log", lambda msg, level="INFO", *a, **k: logs.append((level, msg)))
    done = RP.rolled(core.store(), T0 + 30 * D)
    assert [d["result"] for d in done] == ["refused"] and _lesson() is None
    warn = [m for lv, m in logs if lv == "WARN"]
    assert len(warn) == 1 and PAL.item_id(f"fl:lever:{KEY}") in warn[0] and "planted refusal" in warn[0] and "rollback lesson" in warn[0]


def test_off_a_rollback_is_as_before(setting):
    setting("REPAIR_LOOP_ON", "FALSE"); t = _rolled(); _rolled(at=LATER, subject=AGAIN)
    assert _memos() == [] and RP.rolled(core.store(), T0 + 30 * D) == [] and _lesson() is None
    assert MEM.get(t["id"])["resolution"]["kind"] == "rolled_back"

def test_a_target_that_is_gone_leaves_no_rollback_memo():
    t = _apply(); core.set_setting(KEY, "12")                       # he typed a value by hand: the engine's change is gone (tests/test_v12_exec.py 130)
    assert EXE.reconcile(now=T0 + H)["moved"] == {t["id"]: "applied -> rolled_back"} and _memos() == []
    assert [r["action"] for r in core.store().rows("Lever_Changes") if r["ticket_id"] == t["id"]][-1] == "rollback_skipped"

def test_a_verified_change_by_another_department_closes_it_too():
    t = _rolled(); mid = _memos()[0]["id"]; row = dict(EXE._get(t["id"], core.store()), dept="D9", change_id="LC-B7B-OTHER")
    RP.rollback_clear(row, core.store(), LATER)
    m = MEM.get(mid)
    assert m["status"] == "resolved" and m["resolution"]["by"] == "D4" and m["resolution"]["ref"] == "Lever_Changes:LC-B7B-OTHER"

# ---------------- FIX-B7b-2: RULINGS_U3e 1 (a stop is dated by its last occurrence) and 2 (a memo only for a change really taken back)
def _stamps(): return [(m["created"], [e.get("date") for e in m["evidence"]], m["updated"]) for m in _memos()]

# MEASURED (FIX-B7b-2): `_rolled()` writes the memo at T0 + 14 d + 1 h (created 2026-11-16T13:00Z); `_rolled(at=LATER)` recurs at T0 + 29 d + 1 h
# (evidence 2026-12-01). The ruling's days (50, 40) assumed "created T0, recurred T0 + 15 d"; the days below put its premise on these real stamps.
def test_a_cleared_rollback_is_not_a_lesson_again():
    _rolled(); t2 = _rolled(at=LATER, subject=AGAIN); at = T0 + 61 * D      # the window opens 2026-12-03: the last time is outside, the clear inside
    RP.rollback_clear(EXE._get(t2["id"], core.store()), core.store(), at)      # a later verified change cleared it: the clear is not a stop
    assert RP.rolled(core.store(), at) == [] and not [k for k in RP.stops(core.store(), at) if "Rollback" in k], _stamps()

def test_a_rollback_that_recurs_is_dated_by_its_last_time():
    _rolled(); _rolled(at=LATER, subject=AGAIN)
    c = RP.stops(core.store(), T0 + 46 * D).get(("D4", f"lever B {KEY}", "Rollback"))      # the window opens 2026-11-18: created outside, the recurrence inside
    assert c is not None and c["n"] == 2, _stamps()

def test_a_recurrence_on_the_windows_first_day_still_counts():
    """READERS_B7bc_tg 1: a recurrence's evidence DAY is read as its END (RULINGS_U3e 1) - the window opens 2026-12-01 12:00Z, the recurrence's day is 2026-12-01."""
    _rolled(); _rolled(at=LATER, subject=AGAIN)
    c = RP.stops(core.store(), T0 + 59 * D).get(("D4", f"lever B {KEY}", "Rollback"))
    assert c is not None and c["n"] == 2, _stamps()

def test_a_skipped_rollback_writes_no_memo():
    t = _apply(); core.set_setting(KEY, "12")                       # a third value by hand: `_undo_setting` finds no engine value to take back
    MEM.reject(t["id"], "owner", "dropped by the owner from the stuck-item message")      # the ticket closed while live: the undo runs (tests/test_v12_exec.py 184), never the gone road
    assert EXE.reconcile(now=T0 + H)["moved"] == {t["id"]: "applied -> rolled_back"} and _memos() == []
    assert not [k for k in RP.stops(core.store(), T0 + H) if "Rollback" in k]
    assert [r["action"] for r in core.store().rows("Lever_Changes") if r["ticket_id"] == t["id"]][-1] == "rollback_skipped"
