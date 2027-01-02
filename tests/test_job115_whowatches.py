"""Job 115 (hostile reading of update 3), finding: whowatches.read asks the channel first inside the one try of the whole step, so a channel question YouTube refuses (every tick the same) leaves every
long film unread for good - its day 3, its day 7 and its wishes - with one log line a day and nothing on the page. RED until mended. No key, no network; every id is invented."""
import datetime as dt

from whatifs import shown as SHOWN, whowatches as WW

NOW = dt.datetime(2027, 2, 10, 12, 0, tzinfo=dt.timezone.utc)


def test_a_refused_channel_question_does_not_keep_the_films_unread(monkeypatch, setting):
    setting("WHO_WATCHES_ON", "TRUE")
    film = {"id": "FILMW", "yt_id": "WWWWWWWWWWW", "title": "an invented film"}
    monkeypatch.setattr(SHOWN, "long_films", lambda now: [(film, NOW - dt.timedelta(days=4))])
    def ask(yt_id, start, end):
        if yt_id is None: raise RuntimeError("YouTube Analytics answered 400")      # the channel's question, refused
        return [["age18-24", "male", 40.0], ["age25-34", "female", 60.0]]
    monkeypatch.setattr(WW, "_ask", ask)
    for k in range(3): WW.read(NOW + dt.timedelta(hours=k))
    assert "3" in (WW.row("FILMW").get("days") or {}), "the film's day 3 was never read"
