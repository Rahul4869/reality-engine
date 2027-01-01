"""Two findings of the checker (29 Dec 2026): a long film under YouTube's first test is never called Strong (K19); two Shorts a film only while the week makes three films and the month has room (K21)."""
import datetime as dt
from whatifs import comicfilm as CF, core, dash, scenecut as SC

NOW = dt.datetime(2027, 1, 20, 12, 0, tzinfo=dt.timezone.utc)


def test_a_long_film_nobody_saw_is_not_strong():
    assert dash._verdict(8, [4, 4, 4], "long") == "Not tested yet"
    assert dash._verdict(8, [4, 4, 4], "short") == "Not tested yet"
    assert dash._verdict(30000, [10000, 11000, 12000], "long") == "Strong"


def _month(monkeypatch, made, week):
    core.set_setting("SCENE_SHORTS", "2"); core.set_setting("SCENE_SHORTS_MONTH", "20"); core.set_setting("COMIC_WEEK_FIRST", "3"); core.set_setting("COMIC_WEEK_THEN", "5")      # the cells of that day; since 1 Jan 2027 they ship as 3 and 75, 6 and 7
    monkeypatch.setattr(CF, "week_most", lambda now: week)
    monkeypatch.setattr(SC.ST, "rows", lambda kind: [{"id": f"L{i}"} for i in range(made)])
    monkeypatch.setattr(SC, "_state", lambda i: {"made": [{"at": "2027-01-10T10:00:00Z", "scene": 1, "ep": "e"}], "now": None, "no": ""})


def test_two_shorts_at_three_films_a_week_one_at_five(monkeypatch):
    _month(monkeypatch, 3, 3); assert SC.limit() == 2 and SC.room(NOW) == 2
    _month(monkeypatch, 3, 5); assert SC.room(NOW) == 1


def test_the_month_is_full_at_twenty_and_every_film_keeps_its_first(monkeypatch):
    _month(monkeypatch, 19, 3); assert SC.room(NOW) == 2
    _month(monkeypatch, 20, 3); assert SC.room(NOW) == 1
    assert SC.room(dt.datetime(2027, 2, 1, 1, 0, tzinfo=dt.timezone.utc)) == 2      # a new month begins new


def test_what_cannot_be_counted_means_one(monkeypatch):
    def boom(now): raise RuntimeError("no store")
    monkeypatch.setattr(CF, "week_most", boom); assert SC.room(NOW) == 1


def test_due_asks_the_room():
    import inspect
    assert "cap = room(now)" in inspect.getsource(SC.due)
