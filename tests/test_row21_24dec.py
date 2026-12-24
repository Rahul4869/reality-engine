"""Row 21 (24 Dec 2026): a Short that becomes a hit between day 3 and day 30 gets its seven days of follow-ups like one that took off at once."""
import datetime as dt, json
import pytest
from whatifs import breakout as BR, core, notify as NT, shorts2 as SH

NOW = dt.datetime(2027, 1, 20, 12, 0, tzinfo=dt.timezone.utc)
def ago(days): return core.iso(NOW - dt.timedelta(days=days))

@pytest.fixture
def film(setting, monkeypatch):
    sent = []; monkeypatch.setattr(NT, "send", lambda *a, **k: sent.append(a) or {}); setting("JUDGE_FROM", ago(60)); setting("SCENE_FELT_OK", "TRUE")
    monkeypatch.setattr(BR, "_views", lambda ids: {})
    def one(sid, days, views):
        core.store().append("Specials", [{"ts": ago(days + 1), "id": sid, "kind": "short", "status": "POSTED", "made": ago(days + 1), "yt_id": "yt" + sid, "title": sid, "premise": sid}])
        core.store().append("Ladder", [{"id": sid, "yt_id": "yt" + sid, "title": sid, "state": "PUBLIC"}])
        core.store().append("Lifetime", [{"yt_id": "yt" + sid, "video_key": sid, "kind": "short", "published": ago(days), "marks": json.dumps({"2": [2, 1200], "7": [7, views]}), "days": "[]"}])
    one.sent = sent; return one

def orders(): return [q["video_key"] for q in core.store().rows("Breakout_Queue")]

def test_a_film_that_takes_off_on_day_13_is_followed_for_seven_days_from_now(film):
    film("SH1", 13, 25000); BR.monitor(NOW); assert orders() == ["SH1"]
    assert SH.open_hit(NOW + dt.timedelta(days=6))["video_key"] == "SH1"      # its days run from the order, not from the day it went up
    BR.monitor(NOW + dt.timedelta(hours=6)); assert orders() == ["SH1"]       # once
    assert "after 13 days" in film.sent[0][1] and "312" not in film.sent[0][1]

def test_a_film_under_the_line_older_than_thirty_days_or_from_before_the_start_orders_nothing(film, setting):
    film("SH2", 13, 19000); film("SH3", 31, 90000); BR.monitor(NOW); assert orders() == []
    setting("JUDGE_FROM", ago(5)); film("SH4", 13, 90000); BR.monitor(NOW); assert orders() == []

def test_a_tab_that_cannot_be_read_stops_nothing_else(film, monkeypatch):
    from whatifs import lifetime as LIFE
    def gone(*a, **k): raise RuntimeError("no tab")
    monkeypatch.setattr(LIFE, "shorts_at", gone); film("SH5", 13, 25000); assert BR.monitor(NOW) == [] and orders() == []
