"""T5d (his item 800, 18 Dec): December's Shorts count with the push on is 18, his word; a month with no entry keeps the rate's count."""
import datetime as dt, json
from whatifs import core, push as PU, makeup as MU

def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)

def _push(monkeypatch, now):
    monkeypatch.setattr(PU, "now_utc", lambda: now)
    for k, v in (("PUSH_ON", "TRUE"), ("PUSH_UNTIL", "2027-01-31"), ("SHORTS_PER_MONTH", "12")): core.set_setting(k, v)

def test_december_counts_18_with_the_push_on(monkeypatch):
    now = T("2026-12-20 06:00"); _push(monkeypatch, now)
    assert json.loads(core.DEFAULTS["PUSH_MONTH_SHORTS"][0]) == {"2026-12": 18}
    assert PU.terms(now, 3, 12) == (5, 18, 24.0)
    assert MU.month_count("2026-12", now) == 18

def test_a_month_without_an_entry_keeps_the_rates_count(monkeypatch):
    now = T("2026-12-20 06:00"); _push(monkeypatch, now)
    core.set_setting("PUSH_MONTH_SHORTS", "{}")
    assert PU.terms(now, 3, 12) == (5, -(-5 * 31 // 7), 24.0)                       # 23: the rate over 31 days, as before
    core.set_setting("PUSH_MONTH_SHORTS", "not json")
    assert PU.terms(now, 3, 12)[1] == 23                                                  # a bad cell is no entry

def test_an_entry_never_counts_below_the_months_own_count(monkeypatch):
    now = T("2026-12-20 06:00"); _push(monkeypatch, now)
    core.set_setting("PUSH_MONTH_SHORTS", '{"2026-12": 4}')
    assert PU.terms(now, 3, 12)[1] == 12

def test_with_the_push_off_the_entry_changes_nothing(monkeypatch):
    now = T("2026-12-20 06:00"); _push(monkeypatch, now); core.set_setting("PUSH_ON", "FALSE")
    assert PU.terms(now, 3, 12) == (3, 12, None)
