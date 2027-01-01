"""Job 115 (hostile reading of update 3), finding: a film laid aside because our own program left its scenes still pictures (ownfilm.TORN, own_torn) says nothing to the brake of a row (_unmoved gives None),
so however many such films come in a row, a new one is written, voiced and painted every day for the same end - the brake's "one new long film a week" never comes. _unmoved's own words count them. RED until mended.
No key, no network; everybody is invented."""
import datetime as dt

from whatifs import comicfilm as CF, ownfilm as OF

T0 = dt.datetime(2027, 2, 1, 12, 0, tzinfo=dt.timezone.utc)


def _torn_paper(k):
    d = {"id": f"CFTORN{k}", "title": f"film {k}", "step": "painted", "own_torn": 4, "own_torn_since": (T0 + dt.timedelta(days=k)).isoformat(), "closed": (T0 + dt.timedelta(days=k, hours=24)).isoformat()}
    return {"id": d["id"], "short_id": f"none: laid aside: {OF.TORN}: 7 of its 20 came out as still pictures, and they are drawn again", "ts": d["closed"]}, d


def test_a_torn_film_counts_as_one_whose_pictures_did_not_move():
    r, d = _torn_paper(0)
    assert CF._unmoved(str(r["short_id"]), d) is True


def test_two_torn_films_in_a_row_put_the_brake_on():
    assert CF._brake_row([_torn_paper(0), _torn_paper(1)], T0 + dt.timedelta(days=3)) is True
