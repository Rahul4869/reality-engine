"""DASH1 Y: his 15-day yardstick - one plain line in the plan from the posts and the Scoreboard rows already stored, then it leaves by itself. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
import pytest
from whatifs import core, dash as DS

def _day(n): return (core.now_utc() - dt.timedelta(days=n)).strftime("%Y-%m-%dT%H:%M:%SZ")
def _date(n): return (core.now_utc() + dt.timedelta(hours=5, minutes=30) - dt.timedelta(days=n)).date().isoformat()

def _seed(first_ago):
    core.store().append("Specials", [
        {"ts": _day(first_ago + 5), "id": "S0", "kind": "short", "yt_id": "fake0", "status": "POSTED", "views_7d": "99999", "title": "Before the window"},
        {"ts": _day(first_ago), "id": "S1", "kind": "short", "yt_id": "fake1", "status": "POSTED", "views_7d": "4500", "title": "First"},
        {"ts": _day(max(0, first_ago - 1)), "id": "S2", "kind": "short", "yt_id": "fake2", "status": "POSTED", "views_7d": "12000", "title": "Second"}])
    core.store().append("Scoreboard", [{"date": _date(first_ago + 1), "subs": "100", "src": "YouTube Analytics"}, {"date": _date(0), "subs": "160", "src": "YouTube Analytics"}])

def test_the_line_counts_his_days_from_the_first_post(setting):
    setting("FIRST15_FROM", _date(3)); _seed(3)
    assert DS._yardstick() == ("Day 4 of 15: your best post has 12,000 views; the channel gained 60 subscribers. "
                               "Your yardstick: 1 crore views on one post and 21,500 subscribers by day 15.")
    setting("TWO_SCREENS_ON", "TRUE")
    assert DS._yardstick() in DS.build_snapshot()["plan"]["lines"]

def test_nothing_before_the_first_post_a_closing_line_then_nothing(setting):
    setting("FIRST15_FROM", _date(-1)); _seed(3)
    assert DS._yardstick() == ""                                                   # no post on or after the date yet
    setting("FIRST15_FROM", _date(16))
    core.store().append("Specials", [{"ts": _day(16), "id": "S9", "kind": "short", "yt_id": "fake9", "status": "POSTED", "views_7d": "800", "title": "Old first"}])
    assert DS._yardstick() == "Your first 15 days: best post 99,999 views."        # day 17: the closing line; no Scoreboard row on or before its first day - the subscribers are left out
    setting("FIRST15_FROM", _date(18))
    core.store().append("Specials", [{"ts": _day(18), "id": "S8", "kind": "short", "yt_id": "fake8", "status": "POSTED", "views_7d": "700", "title": "Older first"}])
    assert DS._yardstick() == ""                                                   # past day 17 it has left

@pytest.mark.parametrize("hm", [(12, 0), (18, 31), (23, 59)])
def test_the_day_count_is_the_same_at_every_hour_of_the_utc_day(setting, monkeypatch, hm):
    fixed = dt.datetime(2026, 12, 20, *hm, tzinfo=dt.timezone.utc)                  # from 18:30 UTC it is already the next India day: a post is counted by its India date
    monkeypatch.setattr(core, "now_utc", lambda: fixed); monkeypatch.setattr(DS, "now_utc", lambda: fixed)
    setting("FIRST15_FROM", _date(3)); _seed(3)
    assert DS._yardstick(fixed).startswith("Day 4 of 15: "), (hm, DS._yardstick(fixed))
