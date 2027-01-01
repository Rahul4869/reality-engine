"""JOB 105 (1 Jan 2027), list A items 6, 7 and 10: the month's extra place goes to the film begin() really takes, a month of one film is not kept for a hit,
and the deep voice is lifted once from the untouched voice however often the sound is made. Offline, made-up ideas only."""
import datetime as dt, json
from whatifs import comicfilm as CF, core
from tests.test_comicfilm import NOW, road      # noqa: F401  (fixture: the ideas idea-kettle and idea-spoon wait)
from tests.test_job98_stops import month, _paper_row, _mark_first, _begun      # noqa: F401

D28 = dt.datetime(2026, 12, 28, 9, tzinfo=dt.timezone.utc)


# ------------------------------------------------------------------ ITEM 6: the hit's place is not taken by another film
def test_a_full_month_with_an_ordered_paper_gives_no_place_above_the_number_when_begin_would_not_take_the_hit(month):
    _begun(6, dt.datetime(2026, 12, 2, 9, tzinfo=dt.timezone.utc)); _mark_first("idea-spoon")
    _paper_row("SCORD", step="ordered")                           # a plain paper that waits for its order: begin() takes it before any idea
    ok = CF.room(D28); p = CF.begin(D28)
    assert p and p["id"] == "SCORD" and not p.get("first")       # begin's own order
    assert not ok                                                 # so the one place above the number was not for it


def test_a_full_month_with_an_owed_film_gives_no_place_above_the_number(month):
    _begun(6, dt.datetime(2026, 12, 2, 9, tzinfo=dt.timezone.utc)); _mark_first("idea-spoon")
    _paper_row("SCOWE", step="pictures", short="none: waited out", owed=True, idea="idea-owed")
    core.store().append("Stories", [{"ts": core.iso(NOW), "kind": CF.IDEA, "id": "idea-owed", "json": json.dumps({"title": "The Owed Chair", "wish": "a chair that waits", "state": "waiting", "kept": "SCOWE"})}])
    ok = CF.room(D28); p = CF.begin(D28)
    assert p and p["id"] == "SCOWE" and not p.get("first")
    assert not ok


def test_a_full_month_still_gives_the_hit_its_place_when_begin_takes_the_hit(month):
    _begun(6, dt.datetime(2026, 12, 2, 9, tzinfo=dt.timezone.utc))
    _paper_row("SCHIT", step="ordered", first=True)               # the hit's own paper is the one begin() takes
    ok = CF.room(D28); p = CF.begin(D28)
    assert ok and p["id"] == "SCHIT"


# ------------------------------------------------------------------ ITEM 7: a month of one film
def test_a_month_of_one_film_is_not_kept_for_a_hit(month, monkeypatch):
    from whatifs import governor as G
    monkeypatch.setattr(G, "comic_month", lambda now=None: 1)
    assert CF.room(dt.datetime(2026, 12, 5, 9, tzinfo=dt.timezone.utc))      # its only place: an ordinary idea takes it on the 5th
    monkeypatch.setattr(G, "comic_month", lambda now=None: 2)
    _begun(1, dt.datetime(2026, 12, 2, 9, tzinfo=dt.timezone.utc))
    assert not CF.room(dt.datetime(2026, 12, 5, 9, tzinfo=dt.timezone.utc))  # two a month: the last is still kept for a hit until the 25th
