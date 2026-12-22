"""YEARS K1 (22 Dec 2026): the channel's own income is read by itself, once a month, and moves neither the mode nor the plan nor any money.
Offline: YouTube's answers are planted (its page of the report and of the currency parameter was read on 22 Dec 2026)."""
import pytest
from whatifs import core, governor as G
from tests.years_kit import DAYS, make, month_before, T


@pytest.fixture
def year(setting, monkeypatch):
    y = make(setting, monkeypatch); yield y; y.stop()


# ------------------------------------------------------------------ F1: an income row plans nothing
@pytest.mark.parametrize("tapped", [False, True])
@pytest.mark.parametrize("day", DAYS)
def test_an_income_row_moves_no_mode_no_count_and_no_money(year, day, tapped):
    now = year.at(day)
    if tapped: year.tapped()
    before = year.plan(); assert before["mode"] == "standard" and before["n_long"] == 4
    year.earned(month_before(now), 40); assert G.last_month_revenue() == 40
    assert year.plan() == before


def test_a_big_income_does_not_lift_the_cap_either(year):
    now = year.at("2027-07-01"); cap = year.plan()["cap"]; year.earned(month_before(now), 90000); assert year.plan()["cap"] == cap
    year.tapped(); assert year.plan()["cap"] == 13250


def test_his_money_tab_offers_no_mode_that_income_would_switch_on(year):
    """Income moves nothing, so the third mode ('it switches on by itself when revenue arrives') is not offered, and a tap left from an older page says the truth."""
    from whatifs import dash as DS
    year.at("2027-02-01"); assert [m["id"] for m in DS._modes()] == ["lean", "standard"]
    ok, note = DS.route("MODE|growth"); assert ok and G.budget_mode() == "standard" and "switches on by itself" not in note and "Income" in note, note
    core.set_setting("GROWTH_BY_INCOME_ON", "TRUE"); assert [m["id"] for m in DS._modes()] == ["lean", "standard", "growth"]      # the older rule stands behind its cell


def test_a_growth_mode_typed_by_hand_stays_a_growth_mode(year):
    year.at("2027-02-01"); core.set_setting("BUDGET_MODE", "growth"); assert G.budget_mode() == "growth"
