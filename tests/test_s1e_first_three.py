"""JOB 30 E7 (the desk, 18 Dec 2026): THE FIRST THREE FORM-D SHORTS ARE ONE AN INDIA DAY. On top of job 26's P1 (the month owes its count less what
is made; G24: at most 3 Shorts an India day, 4 hours apart): the first 3 Shorts of form D are made one an India day - he sees each with its sound
before the next (E8) - as long as the month's count can still be reached at 3 a day after them. When it cannot, G24 alone. While no form-D
Short is made, and after the day of the third, nothing changes. Fake mode; no key; the clock is the tests' own."""
import datetime as dt
import pytest
from whatifs import core, makeup as MU, shorts2 as SH, looks as LK
from whatifs.notify import IST
from tests.test_partb_to import clock                                                      # noqa: F401 - the one clock every module reads
from tests.test_m_p1_owed import his_plan, _his_december, _made_dec, _per_india_day, T     # noqa: F401 - job 26's own December (made 2, count 18)


def _walk(clock, start, end, fmt="D", step_min=10):
    """Job 26's walk (tests/test_partb_to._walk) with the form on every row: whenever a Short is due, one is made 40 minutes later."""
    out = []; clock[0] = start; n = 0
    while clock[0] < end:
        if SH.due(clock[0]):
            t = clock[0] + dt.timedelta(minutes=40); n += 1; out.append(t)
            core.store().append("Specials", [{"kind": "short", "id": f"SH{t:%Y%m%d%H%M}", "ts": core.iso(t), "made": core.iso(t), "status": "POSTED", "yt_id": f"y{n}", "format": fmt}])
        clock[0] += dt.timedelta(minutes=step_min)
    return out

def _day(d): return dt.date(2026, 12, d)


def test_the_first_three_are_one_a_day(clock, his_plan):
    """Resume 21 Dec 07:00 IST, 16 owed: one a day on 21, 22 and 23 Dec, then at most 3 a day, and 18 are reached by 31 Dec."""
    _his_december()
    assert _made_dec() == 2 and MU.month_count("2026-12", T("2026-12-21 01:30")) == 18 and LK.FIRST_D == 3
    times = _walk(clock, T("2026-12-21 01:30"), T("2027-01-01 00:00")); per = _per_india_day(times)
    assert [per[_day(d)] for d in (21, 22, 23)] == [1, 1, 1], per                           # the first three: one an India day
    assert max(per[_day(d)] for d in range(24, 32)) <= MU.OWED_DAY_MAX and max(per[_day(d)] for d in range(24, 32)) >= 2, per      # then G24: more than one a day, never more than 3
    assert _made_dec() == 18, (len(times), per)                                             # ... and the month's count is reached
    assert all((b - a).total_seconds() >= MU.OWED_GAP_MIN_H * 3600 for a, b in zip(times, times[1:])), times

def test_the_day_of_the_third_has_no_second_short(clock, his_plan):
    _his_december()
    _walk(clock, T("2026-12-21 01:30"), T("2026-12-23 10:00"))                              # the third is made on the morning of 23 Dec (India time)
    assert SH.d_made() == 3
    hold, why = SH.first_three(T("2026-12-23 14:00"), 13)
    assert hold and "one a day" in why and "3 of 3" in why, why
    assert SH.first_three(T("2026-12-23 19:00"), 13) == (False, "")                         # 24 Dec in India: the rule is over, G24 goes on

def test_when_three_a_day_after_them_cannot_reach_the_count_g24_alone(clock, his_plan):
    """Resume 29 Dec 07:00 IST: 16 owed in 3 days - one a day would lose places three a day can still make, so the rule steps aside."""
    _his_december()
    times = _walk(clock, T("2026-12-29 01:30"), T("2027-01-01 00:00")); per = _per_india_day(times)
    assert per[_day(29)] == MU.OWED_DAY_MAX == 3 and SH.first_three(T("2026-12-29 12:00"), 15) == (False, ""), per

def test_the_last_day_one_a_day_still_reaches_the_count_is_the_last_day_of_the_rule(clock, his_plan):
    """The edge, worked out: after the first of the three, 15 are still owed - 2 more firsts and 13 others. Resume 25 Dec leaves 25 Dec + 2 days of
    firsts + 4 days at 3 a day = 12 places: one short of 13, so G24 alone. Resume 24 Dec leaves 5 such days = 15 places: the rule holds."""
    _his_december()
    core.store().append("Specials", [{"kind": "short", "id": "SHD1", "ts": core.iso(T("2026-12-24 02:00")), "made": core.iso(T("2026-12-24 02:40")), "status": "POSTED", "yt_id": "d1", "format": "D"}])
    assert SH.first_three(T("2026-12-24 09:00"), 15)[0] is True
    st = core.store(); st.update("Specials", "id", "SHD1", {"ts": core.iso(T("2026-12-25 02:00")), "made": core.iso(T("2026-12-25 02:40"))})
    assert SH.first_three(T("2026-12-25 09:00"), 15) == (False, "")

def test_while_no_form_d_short_is_made_nothing_changes(clock, his_plan):
    """The Shorts keep their older forms (stage 1's move waits for the figure's sheet): job 26's own first case, to the Short - two a day from the first day."""
    _his_december()
    assert SH.d_made() == 0 and SH.first_three(T("2026-12-24 09:00"), 15) == (False, "")
    times = _walk(clock, T("2026-12-24 01:30"), T("2027-01-01 00:00"), fmt="A"); per = _per_india_day(times)
    assert _made_dec() == 18 and per[_day(24)] == 2 and max(per.values()) <= 3, per

def test_the_cadence_says_why_in_his_words(clock, his_plan):
    _his_december()
    _walk(clock, T("2026-12-21 01:30"), T("2026-12-21 04:00")); assert SH.d_made() == 1
    clock[0] = T("2026-12-21 09:00"); due, why = SH.cadence(clock[0])
    assert not due and why == "the first 3 Shorts in the new form are made one a day (India time): 1 of 3 are made, the next one tomorrow", why
