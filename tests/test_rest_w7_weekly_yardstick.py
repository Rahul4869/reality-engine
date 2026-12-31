"""REST W7: the weekly message carries the dashboard's 15-day yardstick line, word for word, from the one source (dash._yardstick). See docs/CURRENT/SYSTEM.md."""
import datetime as dt
from whatifs import core, dash as DS, digests as DG

def _day(n): return (core.now_utc() - dt.timedelta(days=n)).strftime("%Y-%m-%dT%H:%M:%SZ")
def _date(n): return (core.now_utc() + dt.timedelta(hours=5, minutes=30) - dt.timedelta(days=n)).date().isoformat()

def _seed(first_ago):
    core.store().append("Specials", [
        {"ts": _day(first_ago), "id": "S1", "kind": "short", "yt_id": "fake1", "status": "POSTED", "views_7d": "4500", "title": "First"},
        {"ts": _day(max(0, first_ago - 1)), "id": "S2", "kind": "short", "yt_id": "fake2", "status": "POSTED", "views_7d": "12000", "title": "Second"}])
    core.store().append("Scoreboard", [{"date": _date(first_ago + 1), "subs": "100", "src": "YouTube Analytics"}, {"date": _date(0), "subs": "160", "src": "YouTube Analytics"}])

def test_the_weekly_message_carries_the_dashboards_yardstick_line(setting):
    setting("FIRST15_FROM", _date(3)); _seed(3)
    y = DS._yardstick(); assert y.startswith("Day ") and " of 15: your best post has 12,000 views" in y, y
    assert y in DG.head("weekly").split("\n")
    setting("TWO_SCREENS_ON", "TRUE"); assert y in DS.build_snapshot()["plan"]["lines"]          # the same words on the dashboard

def test_no_line_before_the_first_post_and_none_in_the_morning_message(setting):
    setting("FIRST15_FROM", _date(3)); _seed(3)
    assert DS._yardstick() not in DG.head("daily")
    setting("FIRST15_FROM", _date(-1))
    assert DS._yardstick() == "" and "yardstick" not in DG.head("weekly")
