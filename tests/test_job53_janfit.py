"""JOB 53 (Duet, 22 Dec 2026) - item 1: the film judge's publish gate is priced at its real 13 looks. Item 2 (January decided 23 or 27 by the code) is OUT since 25 Dec 2026
(long films first, point 15): January follows the rate like every month - 27 by the shipped cells - and no line about it is sent. Fake mode only."""
import datetime as dt
import pytest
from whatifs import core, push as PU


def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)


JAN = T("2027-01-01 12:00")                 # the planned month's date the fit harness uses (tests/test_s1z_fit.py)


@pytest.fixture
def push(setting):
    """The push runs to 31 Jan with its cells as they ship (PUSH_WEEK_SHORTS {"2027-01": 6}: 27 by the rate's sum)."""
    setting("PUSH_ON", "TRUE"); setting("PUSH_UNTIL", "2027-01-31")


# ------------------------------------------------------------------ item 1: the publish gate at its real 13 looks
def test_the_publish_gate_is_priced_at_13_looks_and_names_no_design_look(setting):
    """RED on ad9bcee1: the line counted LIVE_DESIGN too (16). JOB 45 (#38) took the design looks out of film_verdict (M4 moved to the stills)."""
    from whatifs import costguard as CG, filmjudge as FJ
    L = {l["key"]: l for l in CG.lines("short", fmt="D", seconds=60.0)}["film_judge"]
    assert L["n"] == FJ.LIVE_LOOKS + FJ.LIVE_THIRD + FJ.LIVE_PAIRS == 13 and L["calls"] == {"video:gem_pro": 13}, L
    assert "design" not in L["what"].lower(), L["what"]


# ------------------------------------------------------------------ January by its rate; his cells win
def test_his_own_january_cell_wins(push, setting):
    setting("PUSH_MONTH_SHORTS", '{"2026-12": 18, "2027-01": 25}')
    assert PU.terms(JAN, 3, 12)[1] == 25


def test_a_weekly_rate_he_typed_still_sets_january(push, setting):
    """tests/test_m_p4_january.py: a rate he typed wins over the desk's dated rate - and so over the desk's own."""
    setting("PUSH_SHORTS_PER_WEEK", "7")
    assert PU.terms(JAN, 3, 12)[1] == 31


def test_never_below_the_plans_own_count(push):
    assert PU.terms(JAN, 3, 30)[1] == 30


def test_no_money_cell_moves(push):
    D = core.DEFAULTS
    assert (D["PUSH_WEEK_SHORTS"][0], D["PUSH_MONTH_SHORTS"][0], D["SHORTS_PER_MONTH"][0]) == ('{"2027-01": 6}', '{"2026-12": 18}', "12")
    assert (D["BUDGET_FLOOR_INR"][0], D["BUDGET_CEILING_INR"][0], D["MONTH_RESERVE_INR"][0]) == ("6370", "6370", "300")


@pytest.fixture(autouse=True)
def push_months(monkeypatch):
    """26 Dec 2026 (ruling 28): the push's money and counts end with December (push.LAST_MONTH). These tests hold the push's own working for the months they were written with, so that last month is set far off."""
    from whatifs import push
    monkeypatch.setattr(push, "LAST_MONTH", "9999-12")
