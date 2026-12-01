"""v12 B9 step 2 - LATE IS NEVER SILENT (DESIGN_B9 3.K.2): an input without an answer one grace past its promised hour is weighed once more by the
tick, then told to him ONCE with a reason from a closed table, as a row of his list (kind desk_late, tier week) - never the memo's urgent stuck alarm.
Times are passed as `now=`; no clock and no randomness."""
import datetime as dt, json
import pytest
from whatifs import core, notify as NT
from whatifs.org import desk as DESK, memos as MEM

@pytest.fixture(autouse=True)
def _clock_on(fresh_store, setting):
    setting("DESK_CLOCK_ON", "TRUE"); setting("STRATEGY_ON", "TRUE"); setting("TWO_SCREENS_ON", "TRUE")

def T(s): return core.parse_iso(s)
T0 = "2026-11-27T12:00:00Z"
H = dt.timedelta(hours=1)
def _rows(): return core.store().rows("Owner_Desk")
def _kind(k): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == k]
def _fail(monkeypatch):
    def boom(text): raise RuntimeError("the model did not answer")
    monkeypatch.setattr(DESK, "weigh", boom)
LABELS = {"kind": "other", "restated": "more of the night sky in every Short", "department": "none", "raises_breakout": False, "why": "a wish about the look",
          "needs_code": False, "new_arm": False}
def _capped(setting, ref):
    setting("DESK_MONTHLY_CAP_INR", "0")
    DESK.take("Night sky in the Shorts, please.", "dashboard", ref=ref, now=T(T0)); return _rows()[-1]

def _climb(mid, want=2):
    """The watchdog run again and again, `now` one hour past the memo's next due time (ack_due while it is open or escalated, sla_due after); at most
    6 passes - FAILS if the memo never reaches level `want`. Never sets or assumes whether the Council can run. Returns the time of the last pass."""
    t = T(T0)
    for _ in range(6):
        m = MEM.get(mid)
        if m["level"] >= want: break
        t = T(m["ack_due"] if m["status"] in ("open", "escalated") else m["sla_due"]) + H
        MEM.watchdog(now=t)
    assert MEM.get(mid)["level"] >= want, MEM.get(mid)
    return t

def test_at_head_a_waiting_input_becomes_a_stuck_alarm(setting):
    """V9 (F3, the fault of today, documented with the clock off): an input that only waits for the 1st climbs to his level and becomes an urgent card
    that asks a question with no answer."""
    setting("DESK_CLOCK_ON", "FALSE")
    mid = _capped(setting, "h-1")["memo"]; assert mid and MEM.get(mid)["status"] == "open"
    t = _climb(mid); MEM.watchdog(now=t + H)
    stuck = [r for r in _kind("org_stuck") if mid in str(r.get("dedupe_key"))]
    assert stuck and stuck[0]["tier"] == "now" and stuck[0]["urgent"] == "TRUE" and "has not been carried out in time" in stuck[0]["text"], stuck

def test_a_waiting_input_raises_no_stuck_alarm(setting):
    mid = _capped(setting, "h-2")["memo"]
    t = _climb(mid); MEM.watchdog(now=t + H)
    assert MEM.get(mid)["level"] >= 2 and not [r for r in _kind("org_stuck") if mid in str(r.get("dedupe_key"))], _kind("org_stuck")

def test_the_desks_own_memo_does_not_climb_in_its_first_hour(setting):
    mid = _capped(setting, "h-3")["memo"]
    MEM.watchdog(now=T(T0) + 2 * H)
    assert MEM.get(mid)["level"] == 0 and MEM.get(mid)["status"] == "acknowledged", MEM.get(mid)

def test_a_late_input_is_weighed_once_more_before_he_is_told(monkeypatch):
    _fail(monkeypatch)
    DESK.take("More of the night sky in every Short, please.", "dashboard", ref="l-1", now=T(T0)); d = T(_rows()[-1]["due"])
    monkeypatch.setattr(DESK, "weigh", lambda text: dict(LABELS))
    DESK.tick(now=d + H + dt.timedelta(minutes=1))
    r = _rows()[-1]; assert r["verdict"] == "PARKED" and not r["late"] and not _kind("desk_late"), (r, _kind("desk_late"))

def test_he_is_told_once_with_the_reason(monkeypatch):
    _fail(monkeypatch)
    DESK.take("More of the night sky in every Short, please.", "dashboard", ref="l-2", now=T(T0)); d = T(_rows()[-1]["due"])
    t1 = d + H + dt.timedelta(minutes=1); DESK.tick(now=t1)
    rows = _kind("desk_late"); first = _rows()[-1]["late"]
    assert len(rows) == 1 and "has no answer yet: it could not be read yet. What happens next: it is tried again" in rows[0]["text"] and first, (rows, _rows()[-1])
    assert DESK.late(t1 + H / 2) == []               # a second look at the same row tells nothing (the next tick's third try STOREs it: weigh_row's tries)
    DESK.tick(now=t1 + H)
    assert len(_kind("desk_late")) == 1 and _rows()[-1]["late"] == first, (_kind("desk_late"), _rows()[-1])

def test_the_cap_reason_names_the_first(setting):
    d = T(_capped(setting, "l-3")["due"]); DESK.tick(now=d + H + dt.timedelta(minutes=1))
    rows = _kind("desk_late")
    assert len(rows) == 1 and "this month's money for reading your inputs is used. What happens next: it is read on the 1st" in rows[0]["text"], rows

def test_before_the_grace_nothing_is_told(setting):
    d = T(_capped(setting, "l-4")["due"]); DESK.tick(now=d + H / 2)
    assert not _kind("desk_late") and not _rows()[-1]["late"], (_kind("desk_late"), _rows()[-1])

def test_an_answered_input_is_never_called_late(monkeypatch):
    monkeypatch.setattr(DESK, "weigh", lambda text: dict(LABELS))
    DESK.take("More of the night sky in every Short, please.", "dashboard", ref="l-5", now=T(T0)); r = _rows()[-1]
    assert r["verdict"] and r["due"], r
    DESK.tick(now=T(r["due"]) + 5 * H)
    assert DESK.late(T(r["due"]) + 6 * H) == [] and not _kind("desk_late") and not _rows()[-1]["late"], _kind("desk_late")

def test_late_is_a_list_row_never_an_alarm(setting):
    d = T(_capped(setting, "l-6")["due"]); DESK.tick(now=d + H + dt.timedelta(minutes=1))
    row = _kind("desk_late")[0]
    assert row["tier"] == "week" and not row["urgent"] and json.loads(row["buttons"]) == [] and NT.klass("desk_late") not in (NT.ALARM, NT.HOLD), row
    assert NT.KINDS["desk_late"] == NT.KINDS["desk"]

def test_off_no_late_row(setting):
    setting("DESK_CLOCK_ON", "FALSE")
    _capped(setting, "l-7"); DESK.tick(now=T(T0) + dt.timedelta(days=10))
    assert DESK.late(T(T0) + dt.timedelta(days=11)) == [] and not _kind("desk_late") and not _rows()[-1].get("late"), _kind("desk_late")

def test_a_capped_input_still_capped_on_the_first_is_told_late_not_moved(setting):
    """Step 1's break B9-B069 (REVIEW change 10): the cap's promise is written once - on the 1st, still over the cap, the row keeps its `due` and is told
    late once ("this month's money"), never given a silently moving date."""
    r0 = _capped(setting, "l-8"); d1 = r0["due"]; assert DESK.CAPPED in r0["how"], r0
    DESK.tick(now=T(d1) + H + dt.timedelta(minutes=1))
    r = _rows()[-1]; rows = _kind("desk_late")
    assert r["due"] == d1 and DESK.CAPPED in r["how"] and len(rows) == 1 and "this month's money" in rows[0]["text"], (r, rows)

def test_holds_ends_at_the_edge_unless_he_was_told(setting):
    """FIX-B9a (CR-B9 item 3): the stuck card is held up to one grace and the check's day of slack past the promised hour, or once the late notice is
    written - never without a bound."""
    row = _capped(setting, "h-8"); mid = row["memo"]; assert mid and row.get("due"), row
    edge = T(row["due"]) + dt.timedelta(hours=core.S("DESK_LATE_GRACE_H", float) + DESK.LATE_SLACK_H)
    assert DESK.holds(mid, now=edge) and not DESK.holds(mid, now=edge + H)
    core.store().update("Owner_Desk", "ref", "h-8", {"late": "2026-11-28T12:00:00Z A-1"})
    assert DESK.holds(mid, now=edge + H)

def test_a_row_late_never_ran_for_gets_its_stuck_card_back(setting):
    """FIX-B9a (CR-B9 item 3): `late` never ran for the row (TWO_SCREENS_ON off, D0's LOAD failed, the tick raised) - past the edge the watchdog's
    card comes back: never a row on which nobody tells him."""
    row = _capped(setting, "h-9"); mid = row["memo"]
    t = max(_climb(mid), T(row["due"]) + dt.timedelta(hours=core.S("DESK_LATE_GRACE_H", float) + DESK.LATE_SLACK_H)) + H
    MEM.watchdog(now=t)
    assert not _rows()[-1].get("late") and [r for r in _kind("org_stuck") if mid in str(r.get("dedupe_key"))], _kind("org_stuck")

def test_the_watchdog_hands_its_own_clock_to_the_hold(setting, monkeypatch):
    """READERS_B9_tg 6: the watchdog's `now` reaches holds() through _desk_holds - the wall clock (stubbed here at T0, before the edge) never decides: a
    watchdog pass past the edge brings the stuck card back whatever today's date is."""
    monkeypatch.setattr(DESK, "now_utc", lambda: T(T0))
    row = _capped(setting, "h-6"); mid = row["memo"]
    edge = T(row["due"]) + dt.timedelta(hours=core.S("DESK_LATE_GRACE_H", float) + DESK.LATE_SLACK_H)
    MEM.watchdog(now=max(_climb(mid), edge) + H)
    assert [r for r in _kind("org_stuck") if mid in str(r.get("dedupe_key"))], _kind("org_stuck")

def test_holds_ends_when_the_late_notice_is_no_longer_kept(setting):
    """READERS_B9_sf 4: the late notice holds the stuck card only while it is kept on his list (INFORM_KEEP_H = 336 h); a notice older than that holds
    nothing - the card is not held without an end."""
    row = _capped(setting, "h-5"); mid = row["memo"]
    edge = T(row["due"]) + dt.timedelta(hours=core.S("DESK_LATE_GRACE_H", float) + DESK.LATE_SLACK_H); now = edge + 340 * H
    core.store().update("Owner_Desk", "ref", "h-5", {"late": core.iso(now - 337 * H) + " A-1"})
    assert not DESK.holds(mid, now=now) and DESK.holds(mid, now=now - 2 * H)

def test_a_failed_desk_read_holds_no_stuck_card(setting, monkeypatch):
    """FIX-B9a (CR-B9 item 8): a failed read of Owner_Desk inside the watchdog holds nothing - the stuck card still goes and the watchdog does not raise."""
    mid = _capped(setting, "h-7")["memo"]; t = _climb(mid)
    def boom(*a, **k): raise RuntimeError("the sheet did not answer")
    monkeypatch.setattr(DESK, "holds", boom)
    MEM.watchdog(now=t + H)
    assert [r for r in _kind("org_stuck") if mid in str(r.get("dedupe_key"))], _kind("org_stuck")
