"""P4 (the desk, 18 Dec): January's push runs 6 Shorts a week by itself, from a dated setting; a rate he typed still wins."""
import datetime as dt, json
import pytest
from whatifs import core, push as PU

def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)

def _push(monkeypatch, now):
    monkeypatch.setattr(PU, "now_utc", lambda: now)
    for k, v in (("PUSH_ON", "TRUE"), ("PUSH_UNTIL", "2027-01-31"), ("SHORTS_PER_MONTH", "12")): core.set_setting(k, v)

def test_the_push_rate_follows_its_dated_setting(monkeypatch):
    jan = T("2027-01-01 06:00"); _push(monkeypatch, jan)
    assert PU.terms(jan, 3, 12) == (6, 27, 24.0)                                    # 25 Dec 2026: the code's own 23-or-27 for January is out (long films first, point 15): the rate's sum, ceil(6 x 31 / 7)
    assert json.loads(core.DEFAULTS["PUSH_WEEK_SHORTS"][0]) == {"2027-01": 6}
    dec = T("2026-12-31 06:00")
    assert PU.terms(dec, 3, 12) == (5, 18, 24.0)                                    # December: 5 a week, his 18 (T5d)
    feb = T("2027-02-01 06:00")
    assert not PU.on(feb) and PU.terms(feb, 3, 12) == (3, 12, None)                # the push ended by its date

def test_a_rate_he_typed_still_wins(monkeypatch):
    jan = T("2027-01-10 06:00"); _push(monkeypatch, jan)
    core.set_setting("PUSH_SHORTS_PER_WEEK", "7")
    assert PU.terms(jan, 3, 12)[0] == 7 and PU.terms(jan, 3, 12)[1] == 31

def test_a_month_without_a_dated_rate_keeps_the_cell(monkeypatch):
    jan = T("2027-01-10 06:00"); _push(monkeypatch, jan)
    core.set_setting("PUSH_WEEK_SHORTS", "{}")
    assert PU.terms(jan, 3, 12) == (5, 23, 24.0)


@pytest.fixture(autouse=True)
def push_months(monkeypatch):
    """26 Dec 2026 (ruling 28): the push's money and counts end with December (push.LAST_MONTH). These tests hold the push's own working for the months they were written with, so that last month is set far off."""
    from whatifs import push
    monkeypatch.setattr(push, "LAST_MONTH", "9999-12")
