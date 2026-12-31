"""Build list row 32 (24 Dec 2026): YouTube may mark a video "made for kids" days after it went up (no comments, no notifications, less reach). A Short is asked again for its first 7 days, as a long video always was."""
import datetime as dt, inspect
from whatifs import core, costguard as CG, manage as MG, publish as PUB

NOW = dt.datetime(2027, 1, 10, 12, tzinfo=dt.timezone.utc)

def _short(i, days, yt="", kind="short"): core.store().append("Specials", [{"id": f"SH{i}", "kind": kind, "ts": core.iso(NOW - dt.timedelta(days=days)), "status": "POSTED", "title": f"What If {i}?", "yt_id": yt}])

def test_a_short_is_asked_again_for_its_first_seven_days(monkeypatch, setting):
    setting("KIDS_GUARD_ON", "TRUE"); asked, told = [], []; monkeypatch.setattr(CG.NT, "mail", lambda kind, subject, dedupe_key="", html="": told.append((kind, dedupe_key))); monkeypatch.setattr(PUB, "yt_status_full", lambda vid: asked.append(vid) or {"madeForKids": vid == "new"})
    _short(1, 1, "new"); _short(2, 6, "week"); _short(3, 8, "old"); _short(4, 1); CG.kids_shorts(NOW); assert sorted(asked) == ["new", "week"]
    assert told == [("kids_flag", "kids|new")]      # its key: notify sends one alert a film, however often it is asked

def test_the_daily_job_asks(): assert "CG.kids_shorts()" in inspect.getsource(MG.learn)
