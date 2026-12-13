"""v12 B7b step 1 - a stopped run is a class (DESIGN_B7b step 1): `_stop` takes only the memos of a crash or a run never finished (key `crash|`)
and of a rollback (key `rollback|`) - never a gate's memo, never Finance's, Risk's, Strategy's or the ladder's, never the contract's own breach or
the Shorts' stop. `stops` counts what `_stop` takes, one class a department's run and its error; a run that keeps stopping is ONE idea item the
Council's jury hears (`source`, at the number of a check's class), never a writers' lesson."""
import datetime as dt
import pytest
from whatifs.core import store
from whatifs.org import memos as MEM, repairs as RP, runner as RUN

NOW = dt.datetime(2026, 11, 27, 9, 0, tzinfo=dt.timezone.utc)

@pytest.fixture(autouse=True)
def loop(setting):
    setting("REPAIR_LOOP_ON", "TRUE"); setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE")
    return setting

def _memo(ep, err, key=None, check=None, cls=None, dept="D6", trigger="render"):
    """A problem memo in the runner's own crash form (`RUN._crash_memo`); `key`, `check` and `cls` make it another department's memo."""
    m = RUN._crash_memo(dept, trigger, ep, err, "SESSB7B1", NOW)
    if key: m["dedupe_key"] = key
    if check: m["body"]["check"] = check
    if cls: m["body"]["error_class"] = cls
    return MEM.get(MEM.write(dict(m, episode_id=ep), now=NOW)["id"])

def test_a_gates_memo_is_never_a_stop_class():
    crash = _memo("EPB7B1A", RuntimeError("the encoder stopped"))
    gate = _memo("EPB7B1B", RuntimeError("the gate held it"), check="opening_footage")      # BOTH `check` and `error_class`, and a `crash|` key
    assert gate["body"]["check"] and gate["body"]["error_class"] and gate["dedupe_key"].startswith("crash|")
    assert RP._stop(crash) and not RP._stop(gate)
    assert [c["memos"] for c in RP.stops(now=NOW).values()] == [[crash["id"]]]          # `stops` counts the crash alone

def test_a_memo_of_finance_risk_strategy_or_the_ladder_is_never_a_stop_class():
    crash = _memo("EPB7B1C", RuntimeError("the encoder stopped"))
    other = [_memo("EPB7B1C", RuntimeError("x"), key=f"{kind}|EPB7B1C", cls=cls, dept=d) for kind, cls, d in
             (("overrun", "cost_overrun", "D11"), ("risk", "claim_risk", "D9"), ("strategy", "strategy_stuck", "D1"), ("followup", "followup_overdue", "D6"))]
    assert all(m["body"]["error_class"] for m in other) and len({m["id"] for m in other}) == 4
    assert RP._stop(crash) and not [m["id"] for m in other if RP._stop(m)]
    assert [c["memos"] for c in RP.stops(now=NOW).values()] == [[crash["id"]]]

def test_the_contracts_own_breach_and_the_shorts_stop_are_not_counted():
    crash = _memo("EPB7B1D", RuntimeError("the encoder stopped"))
    skip = [_memo("EPB7B1D", type(n, (Exception,), {})(f"{n} raised"), trigger=t) for n, t in (("ContractBreach", "render"), ("ShortStop", "short"))]
    assert [m["body"]["error_class"] for m in skip] == ["ContractBreach", "ShortStop"] and all(m["dedupe_key"].startswith("crash|") for m in skip)
    assert RP._stop(crash) and not [m["id"] for m in skip if RP._stop(m)]
    assert [c["memos"] for c in RP.stops(now=NOW).values()] == [[crash["id"]]]

def test_a_rollback_and_a_run_never_finished_are_stop_classes():
    never = _memo("EPB7B1E", type("Abandoned", (Exception,), {})("the run never finished"))
    back = _memo("EPB7B1E", RuntimeError("rolled back"), key="rollback|EPB7B1E|D6", cls="RolledBack")
    assert RP._stop(never) and RP._stop(back)

def _heard(): return [i for i in RP.source(store(), NOW) if i["ref"].startswith("stop:")]

def test_a_run_that_stopped_three_videos_is_one_class():
    ids = [_memo(ep, RuntimeError("the encoder stopped"))["id"] for ep in ("EPB7S1", "EPB7S2", "EPB7S3")]
    s = RP.stops(now=NOW); c = s.get(("D6", "render", "RuntimeError")) or {}
    assert list(s) == [("D6", "render", "RuntimeError")] and c["n"] == 3 and c["memos"] == ids and c["episodes"] == ["EPB7S1", "EPB7S2", "EPB7S3"]
    assert c["to"] == ["D6"] and "the encoder stopped" in c["words"]

def test_two_errors_of_one_run_are_two_classes():
    _memo("EPB7S4", RuntimeError("the encoder stopped")); _memo("EPB7S4", ValueError("a frame was empty"))
    assert sorted(RP.stops(now=NOW)) == [("D6", "render", "RuntimeError"), ("D6", "render", "ValueError")]

def test_a_stop_without_an_episode_counts_its_recurrences():
    m = _memo("", RuntimeError("the tick stopped")); store().update(MEM.TAB, "id", m["id"], {"attempt": 3})      # the same stop of no episode, seen three times
    assert RP.stops(now=NOW)[("D6", "render", "RuntimeError")]["n"] == 3

def test_the_council_hears_a_run_that_keeps_stopping_and_not_one_below_the_number():
    for ep in ("EPB7S5", "EPB7S6"): _memo(ep, RuntimeError("the encoder stopped"))
    assert _heard() == []                                           # two videos are not yet a class
    _memo("EPB7S7", RuntimeError("the encoder stopped")); items = _heard()
    assert len(items) == 1 and items[0]["src"] == "repair" and items[0]["depts"] == ["D6"] and items[0]["urgency"] == "P1"
    assert items[0]["ref"].startswith("stop:2026-11:") and items[0]["title"] == "D6 render: RuntimeError 3 times, the last inside 30 days"
    assert items[0]["evidence"][0]["source"].startswith("Memos:") and items[0]["evidence"][0]["type"] == "own data"

def test_two_stop_classes_never_share_a_ref():
    for ep in ("EPB7S8", "EPB7S9", "EPB7SA"): _memo(ep, RuntimeError("the encoder stopped")); _memo(ep, ValueError("a frame was empty"))
    refs = [i["ref"] for i in _heard()]
    assert len(refs) == 2 and len(set(refs)) == 2 and all(len(r) <= 40 for r in refs)

def test_off_no_stop_class_is_heard(setting):
    for ep in ("EPB7SB", "EPB7SC", "EPB7SD"): _memo(ep, RuntimeError("the encoder stopped"))
    setting("REPAIR_LOOP_ON", "FALSE")
    assert _heard() == [] and RP.stops(now=NOW)[("D6", "render", "RuntimeError")]["n"] == 3      # off, `stops` is still a pure count

def test_a_stop_class_is_never_a_writers_lesson():
    for ep in ("EPB7SE", "EPB7SF", "EPB7SG"): _memo(ep, RuntimeError("the encoder stopped"))
    assert len(RP.stops(now=NOW)) == 1 and len(_heard()) == 1 and RP.lessons(store(), NOW) == []      # a crash is code, not words

# ---------------- FIX-B7b-2: RULINGS_U3e 1 (a stop is dated by its last occurrence) and CODEREVIEW_B7b_1 5 (d)
def test_a_crash_resolved_late_is_not_counted_again():
    old = NOW - dt.timedelta(days=40)
    m = RUN._crash_memo("D6", "render", "EPB7B1R", RuntimeError("the encoder stopped"), "SESSB7B1", old)
    mid = MEM.write(dict(m, episode_id="EPB7B1R"), now=old)["id"]
    MEM.resolve(mid, "D6", "repair_verified", "Sessions:x", "", store(), NOW - dt.timedelta(days=1))      # a resolve inside the window is not a stop
    assert RP.stops(now=NOW) == {}

def test_two_crashes_are_never_a_rollback_lesson():
    _memo("EPB7B1A", RuntimeError("the encoder stopped")); _memo("EPB7B1B", RuntimeError("the encoder stopped"))
    assert [c["n"] for c in RP.stops(now=NOW).values()] == [2] and RP.rolled(store(), NOW) == []      # n 2 >= ROLLBACK_LESSON_MIN, a crash class: never `rolled`'s lesson
