"""P4 (the desk, 18 Dec): January's push runs 6 Shorts a week by itself, from a dated setting; a rate he typed still wins."""
import datetime as dt, json
from whatifs import core, push as PU

def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)

def _push(monkeypatch, now):
    monkeypatch.setattr(PU, "now_utc", lambda: now)
    for k, v in (("PUSH_ON", "TRUE"), ("PUSH_UNTIL", "2027-01-31"), ("SHORTS_PER_MONTH", "12")): core.set_setting(k, v)

def test_the_push_rate_follows_its_dated_setting(monkeypatch):
    jan = T("2027-01-01 06:00"); _push(monkeypatch, jan)
    assert PU.terms(jan, 3, 12) == (6, 23, 24.0)                                    # MOVED BY JOB 53 item 2 (his item 873): 23 until December's first tries earn 27 (push.jan_count; nothing measured here); was ceil(6 x 31 / 7) = 27
    assert json.loads(core.DEFAULTS["PUSH_WEEK_SHORTS"][0]) == {"2027-01": 3}      # MOVED BY item 1115: 3 a week ships; the 6 above is the older cell (conftest OLD_JANUARY)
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
