"""JOB 25 PART A (1) and (2): the month's Shorts and the long videos under a faked clock - a pause from 16 Dec 2026, a Resume on 22, 24 or 26 Dec,
the month's turn, January's count and the Saturdays. Each test is a RED test: it fails on main 6ea856a for the reason its docstring gives."""
import datetime as dt
import pytest, time_machine
from whatifs import core, shorts2 as SH, makeup as MU, governor as G, manage as MG

def T(*a): return dt.datetime(*a, tzinfo=dt.timezone.utc)
def iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

SHIPPED = ("MAKEUP_ON", "MAKEUP_CARRY", "SPLIT_ON", "SHORTS_PER_WEEK", "SHORTS_PER_MONTH", "SHORTS_WEEKLY_CAP", "PUSH_ON", "PUSH_UNTIL", "PUSH_SHORTS_PER_WEEK",
           "SHORTS_START_HOUR_IST", "SHORTS_TRACK_ON", "SHORTS_NEED_MASTERS", "PAUSED", "PAUSED_UNTIL", "STANDARD_MAX_LONG_PER_MONTH", "PUBLISH_DAYS",
           "PUBLISH_HOUR_ET", "BUDGET_SAFETY_MARGIN")

@pytest.fixture
def shipped():
    """The cells as core.DEFAULTS ships them (conftest sets older values for some of them)."""
    for k in SHIPPED: core.set_setting(k, core.DEFAULTS[k][0])
    core._settings_cache = None

def made(*days, month=(2026, 12), hour=12):
    core.store().append("Specials", [{"ts": iso(T(*month, d, hour)), "id": f"S{month[1]}-{d}-{hour}", "kind": "short", "status": "POSTED",
                                      "made": iso(T(*month, d, hour, 40))} for d in days])

def _said(*words):
    return [r.get("text") for r in core.store().rows("Owner_Actions") if any(w in str(r.get("text") or "") for w in words)]

# ------------------------------------------------------------------ (1) the counts he set
def test_december_runs_on_twelve_shorts_not_his_eighteen(shipped):
    """His December count is 18 Shorts, but with the cells as they ship the pipeline stops December at 12 and makes no 13th."""
    made(1, 3, 5, 8, 10, 12, 14, 16, 18, 20, 22, 23)                   # 12 made, none in the last 7 days of 31 Dec 14:00
    with time_machine.travel(T(2026, 12, 31, 14, 0), tick=False):
        due, why = SH.cadence(T(2026, 12, 31, 14, 0))
    assert due, f"December stops at the cells' count, not his 18: {why}"

def test_january_is_held_to_three_shorts_a_week_not_his_six(shipped):
    """His January count is 6 Shorts a week, but with the cells as they ship the pipeline refuses the 4th Short of any 7 days in January."""
    made(4, 6, 8, month=(2027, 1))                                       # 3 made in the 7 days before 10 Jan 14:00
    with time_machine.travel(T(2027, 1, 10, 14, 0), tick=False):
        due, why = SH.cadence(T(2027, 1, 10, 14, 0))
    assert due, f"January is counted at the cells' weekly count, not his 6: {why}"

def test_one_month_cell_cannot_hold_eighteen_for_december_and_six_a_week_for_january(shipped):
    """Even with the cells set for his December (18 a month, 6 a week), January stops at 18 Shorts by 24 Jan and makes none in its last week, short of his 6 a week."""
    core.set_setting("SHORTS_PER_MONTH", "18"); core.set_setting("SHORTS_PER_WEEK", "6")
    made(1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, month=(2027, 1))      # 6 a week for three weeks: 18 made
    with time_machine.travel(T(2027, 1, 24, 14, 0), tick=False):
        due, why = SH.cadence(T(2027, 1, 24, 14, 0))
    assert due, f"January's week 4 gets no Short because one month cell holds 18: {why}"

# ------------------------------------------------------------------ (1) the pause: one tick every 30 minutes, the real due() decides
def _play(pause_from, resume, until):
    """Every tick from pause_from to until (the pipeline's 30-minute clock): PAUSED as he set it, shorts2.due() asked as manage.tick asks it; a Short it
    says is due is made at once (a POSTED row stands in for the making). Returns the times a Short was started."""
    t = pause_from + dt.timedelta(minutes=7); out = []
    while t < until:
        core.set_setting("PAUSED", "TRUE" if t < resume else "FALSE")
        with time_machine.travel(t, tick=False):
            core._settings_cache = None
            if SH.due(t):
                core.store().append("Specials", [{"ts": iso(t), "id": f"SH{len(out)}", "kind": "short", "status": "POSTED", "made": iso(t + dt.timedelta(minutes=40))}])
                out.append(t)
        t += dt.timedelta(minutes=30)
    return out

@pytest.mark.parametrize("resume_day", [22, 24, 26])
def test_shorts_the_pause_kept_from_december_are_never_made_up_nor_told(shipped, resume_day):
    """After his pause from 16 Dec, December ends with fewer Shorts than its own count, the month's turn carries none of them and no line tells him."""
    started = _play(T(2026, 12, 16), T(2026, 12, resume_day, 0, 7), T(2027, 1, 1, 6, 0))      # runs past the month's first look (1 Jan 00:07 UTC)
    dec = [t for t in started if t.month == 12]; plan = core.S("SHORTS_PER_MONTH", int)
    told = _said("Short")
    assert len(dec) >= plan or told, (f"Resume {resume_day} Dec: {len(dec)} of {plan} December Shorts made ({[t.day for t in dec]}), "
                                      f"MAKEUP_CARRY {core.S('MAKEUP_CARRY')!r}, no line to him")

# ------------------------------------------------------------------ (1) the month's turn
def _held(*days):
    core.store().append("Specials", [{"ts": iso(T(2026, 12, d, 18)), "id": f"H{d}", "kind": "short", "status": "HELD at the short gate", "made": ""} for d in days])

def test_a_lost_short_the_new_months_money_cannot_hold_is_dropped_without_a_word(shipped, monkeypatch):
    """A December Short lost at its gate that January's money cannot hold is dropped at the month's turn and he is never told."""
    made(1, 3, 5, 8, 10, 13, 15, 18, 20, 22); _held(2, 9)                # 10 made, 2 lost: the month 2 short of 12
    monkeypatch.setattr(G, "month_fit", lambda *a, **k: {"fits": False, "free_inr": -200.0})
    jan = T(2027, 1, 1, 6, 0)
    with time_machine.travel(jan, tick=False):
        took = MU.turn(jan)
    assert took == (0, 0) and _said("Short"), f"turn {took}, MAKEUP_CARRY {core.S('MAKEUP_CARRY')!r}: 2 lost Shorts dropped, no line to him"

def test_a_carry_found_after_the_first_week_promises_a_first_week_that_has_passed(shipped, monkeypatch):
    """When the month's first look comes after its first week (a pause into January), he is told the lost Shorts are made in the first week, but none of them is ever made."""
    made(1, 3, 5, 8, 10, 13, 15, 18, 20, 22); _held(2, 9)
    monkeypatch.setattr(G, "month_fit", lambda *a, **k: {"fits": True, "free_inr": 1000.0})
    jan10 = T(2027, 1, 10, 12, 0)
    with time_machine.travel(jan10, tick=False):
        took = MU.turn(jan10); terms = MU.short_terms(jan10, 3, 12, 0)
    told = _said("first week")
    assert not (took[0] and told and terms[1] == 12), f"turn on 10 Jan carried {took}, told {told!r}, yet January runs on {terms} (the carry ignored)"

# ------------------------------------------------------------------ (2) the long videos
@pytest.fixture
def longs(shipped, monkeypatch):
    monkeypatch.setattr(G, "month_fit", lambda *a, **k: {"fits": True, "free_inr": 1000.0})      # the money holds a make-up: only the count decides

def test_a_saturday_passed_in_the_pause_is_never_made_up(longs):
    """The Saturday 19 Dec slot that passed in his pause leaves December one long video short, and the code never makes it up nor carries it."""
    core.store().append("Episodes", [{"episode_id": "EP5", "slot_et": "2026-12-05T15:00:00Z", "status": "LIVE", "yt_id": "y5"},
                                     {"episode_id": "EP12", "slot_et": "2026-12-12T15:00:00Z", "status": "LIVE", "yt_id": "y12"}])
    core.set_setting("PAUSED", "TRUE")
    for t in (T(2026, 12, 18, 9, 7), T(2026, 12, 19, 15, 7)):            # the ticks that would have made and released 19 Dec's video
        with time_machine.travel(t, tick=False):
            core._settings_cache = None
            assert MG.tick() == {"action": "paused"}
    assert not [e for e in core.store().rows("Episodes") if str(e.get("slot_et")).startswith("2026-12-19")]      # the pause leaves no row for the slot
    core.set_setting("PAUSED", "FALSE")
    now = T(2026, 12, 22, 0, 7)
    with time_machine.travel(now, tick=False):
        core._settings_cache = None
        slots = MU.long_slots(now=now); lost = MU.long_lost("2026-12", now=now)
    jan = T(2027, 1, 1, 6, 0)
    with time_machine.travel(jan, tick=False):
        took = MU.turn(jan)
    assert slots or took[1], f"19 Dec passed in the pause: long_lost {lost}, make-up slots {slots}, carried into January {took}"

def test_a_carried_long_video_not_made_in_the_first_week_is_dropped_without_a_word(longs):
    """A long video carried into January that is not made in its first week (a pause until 10 Jan) is dropped and he is never told."""
    core.store().append("Episodes", [{"episode_id": f"EP{d}", "slot_et": f"2026-12-{d:02d}T15:00:00Z", "status": st, "yt_id": y}
                                     for d, st, y in ((5, "LIVE", "y5"), (12, "LIVE", "y12"), (19, "LIVE", "y19"), (26, "FAILED", ""))])
    jan = T(2027, 1, 1, 6, 0)
    with time_machine.travel(jan, tick=False):
        assert MU.turn(jan) == (0, 1)                                    # carried, with the line "made in this month's first week"
    n0 = len(core.store().rows("Owner_Actions"))
    late = T(2027, 1, 10, 12, 0)
    with time_machine.travel(late, tick=False):
        core._settings_cache = None
        slots = MU.long_slots(now=late); room = MU.long_room(now=late)
    after = core.store().rows("Owner_Actions")[n0:]
    assert slots or room or after, f"10 Jan: the carried long video has no slot ({slots}), no room ({room}) and no line to him"
