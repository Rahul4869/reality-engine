"""DUET 20 finding 20: the scoreboard line names an earlier reading's day as he reads every other owner text - notify.his_time's own day ("Sat 14
Nov"), never the raw 2026-11-14. Fake mode (the strategy tests' planted readings)."""
import datetime as dt
from whatifs import notify as NT, scoreboard as SB
from tests.test_v12_strategy import plant, SB_NOW


def test_an_earlier_readings_day_is_his_kind_of_date(setting):
    setting("STRATEGY_ON", "TRUE"); plant({"date": "2026-11-14", "subs": 40})
    day = NT.his_time(dt.datetime(2026, 11, 14, 12, tzinfo=dt.timezone.utc)).split(",")[0]
    assert day == "Sat 14 Nov", day
    s = SB.line(SB_NOW)
    assert s.endswith("(the numbers of Sat 14 Nov: today's could not be read)") and "2026-11-14" not in s, s
    plant({"date": "2026-11-15", "subs": 40})
    assert SB.line(SB_NOW).endswith("(the numbers of Sun 15 Nov: today's reading comes with the daily learning job)"), SB.line(SB_NOW)


def test_a_date_that_cannot_be_read_is_shown_as_it_came():
    assert SB._his_day("not a date") == "not a date" and SB._his_day("2026-12-11") == "Fri 11 Dec"
