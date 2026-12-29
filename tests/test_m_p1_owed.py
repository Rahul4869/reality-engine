"""P1 of job 26 (the desk's rulings of 18 Dec; DUET/JOB26/TAP_FIGURES.md section 2, ruling G24): after a pause the month owes its count less what was
made, whatever the reason a place was not made. At most 3 Shorts an India day, each at least 4 hours after the last, and only while what is owed in the
days left needs it. What a month does not make is carried until it is made. Owed Shorts the month's money cannot hold wait for his word on ONE figure;
nothing is dropped. HELD_WAIT_H and every other door still ask."""
import datetime as dt, json, collections
import pytest
from whatifs import core, makeup as MU, shorts2 as SH, governor as G, notify as NT
from whatifs.notify import IST
from tests.test_partb_to import clock, _walk      # noqa: F401 - the one clock every module reads, moved by the test

UTC = dt.timezone.utc
def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
def iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

# his Specials tab as the desk SAW it on 18 Dec: POSTED 7 and 10 Dec; HELD 6, 9, 14, 16 Dec; FILE_HELD 15 Dec (made 2, lost 5)
HIS_SPECIALS_DEC = [("2026-12-06 06:00", "HELD at the short gate", False), ("2026-12-07 06:00", "POSTED", True), ("2026-12-09 06:00", "HELD at the short gate", False),
                    ("2026-12-10 06:00", "POSTED", True), ("2026-12-14 06:00", "HELD at the short gate", False), ("2026-12-15 06:00", "FILE_HELD (short_moving)", True),
                    ("2026-12-16 06:00", "HELD at the short gate", False)]

def _his_december():
    core.store().append("Specials", [{"kind": "short", "id": f"SH{i}", "ts": iso(T(ts)), "status": st, "made": iso(T(ts) + dt.timedelta(minutes=40)) if made else ""}
                                     for i, (ts, st, made) in enumerate(HIS_SPECIALS_DEC)])

@pytest.fixture
def his_plan(monkeypatch):
    from tests.conftest import OLD_CLIPS, OLD_MOTION, OLD_SIGHTS      # noqa: F401
    for k in ("SHORTS_TRACK_ON", "SHORTS_START_HOUR_IST", "SHORTS_NEED_MASTERS", "MAKEUP_ON", "SHORTS_PER_WEEK", "SHORTS_WEEKLY_CAP", "PUSH_MONTH_SHORTS", "PUSH_SHORTS_PER_WEEK"):
        core.set_setting(k, core.DEFAULTS[k][0])
    core.set_setting("SHORTS_PER_MONTH", "12"); core.set_setting("MAKEUP_CARRY", "")
    core.set_setting("PUSH_ON", "TRUE"); core.set_setting("PUSH_UNTIL", "2027-01-31")      # the push runs: December's count is 18 (T5d)
    core.set_setting("SPLIT_ON", "FALSE")                                                  # the month's money has its own tests below
    fit = {"fits": True, "free_inr": 5000.0}
    monkeypatch.setattr(G, "month_fit", lambda *a, **k: dict(fit))
    return fit

def _made_dec(): return MU.short_made("2026-12")

def _per_india_day(times): return collections.Counter(t.astimezone(IST).date() for t in times)


def test_after_a_pause_the_month_owes_its_count_less_made(clock, his_plan):
    """Resume 24 Dec 07:00 IST: 16 owed in 8 days - two a day reach 18 on 31 Dec. RED: only the 5 lost places were owed, at one a day."""
    _his_december()
    assert _made_dec() == 2 and MU.month_count("2026-12", T("2026-12-24 01:30")) == 18
    times = _walk(clock, T("2026-12-24 01:30"), T("2027-01-01 00:00"), step_min=10)
    assert _made_dec() == 18, (len(times), _per_india_day(times))
    assert max(_per_india_day(times).values()) <= 3

def test_after_a_later_pause_three_a_day_reach_the_count(clock, his_plan):
    """G24's second case: Resume 26 Dec 07:00 IST, owed 16 in 6 days - three a day reach 18 on 31 Dec."""
    _his_december()
    times = _walk(clock, T("2026-12-26 01:30"), T("2027-01-01 00:00"), step_min=10)
    assert _made_dec() == 18, (len(times), _per_india_day(times))
    assert max(_per_india_day(times).values()) == 3

def test_never_four_a_day_and_five_hours_apart(clock, his_plan):
    """A clock walked 72 h with more owed than three days can make: at most 3 made in an India day, each at least 5 hours after the one before (L43; it was 4)."""
    _his_december()
    times = _walk(clock, T("2026-12-29 01:30"), T("2027-01-01 01:30"), step_min=10)
    assert times and max(_per_india_day(times).values()) <= 3
    assert all((b - a).total_seconds() >= MU.OWED_GAP_MIN_H * 3600 for a, b in zip(times, times[1:])), times
    assert MU.OWED_GAP_MIN_H == 5 and MU.OWED_DAY_MAX == 3

def test_a_held_try_still_waits_held_wait_h(his_plan):
    """Owed does not shorten the wait after a held try (shorts2.HELD_WAIT_H)."""
    _his_december()
    now = T("2026-12-24 12:00")
    core.store().append("Specials", [{"kind": "short", "id": "SHok", "ts": iso(now - dt.timedelta(hours=10)), "status": "POSTED", "made": iso(now - dt.timedelta(hours=10))},
                                     {"kind": "short", "id": "SHheld", "ts": iso(now - dt.timedelta(hours=2)), "status": "HELD at the short gate", "made": ""}])
    ok, why = SH.cadence(now)
    assert not ok and "was held or failed" in why, why

def test_no_gate_is_skipped_for_an_owed_short(clock, his_plan, monkeypatch):
    """The same run: an owed Short asks the cadence with skip_wait never set (no time door is left out for it)."""
    _his_december()
    seen = []; real = SH.cadence
    def spy(now=None, skip_wait=False):
        seen.append(skip_wait); return real(now, skip_wait)
    monkeypatch.setattr(SH, "cadence", spy)
    assert _walk(clock, T("2026-12-24 01:30"), T("2026-12-25 01:30"), step_min=10)
    assert seen and not any(seen)

def _december_of(made_n, lost=()):
    rows = [{"kind": "short", "id": f"D{i}", "ts": iso(T(f"2026-12-{i + 1:02d} 06:00")), "status": "POSTED", "made": iso(T(f"2026-12-{i + 1:02d} 06:40"))} for i in range(made_n)]
    core.store().append("Specials", rows)

def test_what_a_month_does_not_make_is_carried_until_made(his_plan):
    """31 Dec owes 5 (13 of 18 made, none of them lost to a gate): January's count is its own 27 (the rate's sum) and the 5. On 15 Jan, 2 of them still owed are still
    owed. RED: only LOST places were carried, and only through the first week."""
    _december_of(13)
    jan = T("2027-01-01 02:00")
    assert MU.turn(jan)[0] == 5 and MU.carried("2027-01")[0] == 5      # P2: this fixture has no long video in December - 19 and 26 Dec are P2's
    assert MU.month_count("2027-01", jan) == 27 + 5      # 25 Dec 2026: the code's own 23-or-27 for January is out (long films first, point 15): 27 by the rate
    core.store().append("Specials", [{"kind": "short", "id": f"J{d}", "ts": iso(T(f"2027-01-{d:02d} 06:00")), "status": "POSTED", "made": iso(T(f"2027-01-{d:02d} 06:40"))} for d in range(1, 4)])
    assert MU.month_count("2027-01", T("2027-01-15 12:00")) == 27 + 5      # 25 Dec 2026: the code's own 23-or-27 for January is out (long films first, point 15): 27 by the rate

def _owed_cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == MU.OWED_KIND]

def test_a_carried_short_the_money_cannot_hold_waits_and_nobody_is_asked(his_plan):
    """month_fit false: the 5 are still owed (carried through January) and no card asks for money (the open rows, row 9, 23 Dec 2026; his items 814, 830). It was one card with one figure and its tap."""
    _december_of(13); his_plan["fits"] = False
    jan = T("2027-01-01 02:00")
    assert MU.turn(jan)[0] == 5 and MU.month_count("2027-01", jan) == 32      # 25 Dec 2026: the code's own 23-or-27 for January is out (long films first, point 15): 27 by the rate
    assert _owed_cards() == []

def test_the_week_cap_gives_way_only_to_owed_shorts(his_plan):
    """The cadence's own Shorts stop at the week cap; owed ones pass it (still at most 3 a day). RED: refused at the cap."""
    core.set_setting("PUSH_ON", "FALSE"); core.set_setting("SHORTS_PER_WEEK", "3"); core.set_setting("SHORTS_WEEKLY_CAP", "3")
    made = [T(f"2026-12-{d:02d} 12:00") for d in (1, 4, 8, 12, 16, 19, 21, 23)]
    core.store().append("Specials", [{"kind": "short", "id": f"M{i}", "ts": iso(t), "status": "POSTED", "made": iso(t)} for i, t in enumerate(made)])
    now = T("2026-12-25 12:00")
    assert SH.cadence(now) == (True, "")                                    # 8 of 12 made, 7 days left at 3 a week: 4 owed above the pace
    core.set_setting("SHORTS_PER_MONTH", "11")                              # the pace reaches 11: nothing owed - the cadence's own week stops it
    assert SH.cadence(now) == (False, "3 of 3 Shorts were made in the last 7 days")

def test_the_split_never_cuts_the_count(his_plan, monkeypatch):
    """Money short: the Shorts wait for the money, no card is sent, and the month still owes them (the open rows, row 9: it was one card with one figure)."""
    core.set_setting("SPLIT_ON", "TRUE"); _his_december()
    now = T("2026-12-24 12:00")
    monkeypatch.setattr(G, "split", lambda now=None: {"fits": False, "fit": 2, "plan": 18, "days_left": 8, "free_inr": 0.0})
    ok, why = SH.cadence(now)
    assert not ok and "money pays 2 Shorts" in why, why
    assert _owed_cards() == [] and MU.month_count("2026-12", now) == 18

def test_room_for_one_reads_the_months_count(his_plan, monkeypatch):
    """The month's count while the push runs is 18, not SHORTS_PER_MONTH's 12: a 13th Short has room."""
    _december_of(12)
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, ""))      # desk A3: the stand-in takes the run's day
    assert SH.room_for_one(T("2026-12-20 12:00")) is True


@pytest.fixture(autouse=True)
def push_months(monkeypatch):
    """26 Dec 2026 (ruling 28): the push's money and counts end with December (push.LAST_MONTH). These tests hold the push's own working for the months they were written with, so that last month is set far off."""
    from whatifs import push
    monkeypatch.setattr(push, "LAST_MONTH", "9999-12")
