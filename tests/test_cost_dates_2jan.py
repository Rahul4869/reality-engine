"""1 January 2027: a cost whose date was typed day first counts in its own month on every day of the year, in the pipeline's sum and in the owner's view alike. Offline."""
import datetime as dt

import pytest
import time_machine

from whatifs import core, owner_view as OV

DAYS = ["2027-01-02", "2027-01-12", "2027-01-13", "2027-01-31", "2027-02-02"]


def _spent(rows):
    for n, (ts, inr) in enumerate(rows): core.store().append("Cost_Log", [{"ts": ts, "episode_id": "EP1", "item": "clip", "provider": "fal", "inr": inr, "cid": f"c{n}"}])
    core._base["v"] = None
    return core.month_spend(), OV.money()["month_spend"]


@pytest.mark.parametrize("sep", ["-", ".", "/"])
@pytest.mark.parametrize("day", DAYS)
def test_a_day_first_date_of_today_is_this_months_cost(day, sep):
    with time_machine.travel(f"{day}T12:00:00+00:00", tick=True):
        y, m, d = day.split("-")
        assert _spent([(sep.join((d, m, y)), "1500")]) == (1500.0, 1500)


@pytest.mark.parametrize("day", DAYS)
def test_a_cost_of_last_month_is_not_this_months(day):
    with time_machine.travel(f"{day}T12:00:00+00:00", tick=True):
        last = (dt.date.fromisoformat(day).replace(day=1) - dt.timedelta(days=1)).strftime("%d-%m-%Y")
        assert _spent([(last, "900"), (day, "40")]) == (40.0, 40)


def test_a_sum_nobody_can_read_on_a_day_first_date_of_this_month_is_counted_as_unread():
    with time_machine.travel("2027-01-02T12:00:00+00:00", tick=True):
        core.store().append("Cost_Log", [{"ts": "02-01-2027", "episode_id": "EP1", "item": "clip", "provider": "fal", "inr": "#REF!", "cid": "c1"}]); core._base["v"] = None
        assert core.unread_costs() == 1 and core.cost_month("02-01-2027") == "2027-01"


@pytest.mark.parametrize("raw, want", [("02-01-2027", "2027-01"), ("13-01-2027", "2027-01"), ("31.01.2027", "2027-01"), ("01-03-2027", "2027-03"), ("3/1/2027", "2027-03"), ("01/03/2027", "2027-03"), ("13/1/2027", "2027-01"),
                                       ("1/13/2027", "2027-01"), ("2027-01-02", "2027-01"), ("Mar 2027", "2027-03"), ("46447", "2027-03"), ("13-13-2027", ""), ("note", ""), ("", "")])
def test_the_month_of_a_typed_date(raw, want):
    assert core.month_key(raw) == want


def test_a_cost_is_never_of_a_month_that_has_not_come():
    at = dt.datetime(2027, 1, 20, tzinfo=dt.timezone.utc)
    assert core.cost_month("02/01/2027", at) == "2027-01" and core.month_key("02/01/2027") == "2027-02" and core.cost_month("3/1/2027", at.replace(month=4)) == "2027-03"
