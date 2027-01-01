"""Job 115 (hostile reading of update 3), finding: comicfilm.seen_public asks YouTube about the first 50 private rows only (videos.list takes 50 ids), so a film behind them that is public is
never counted as posted - no Shorts, no first comment, no day two - and a dated first film never leaves FIRST_DATED. RED until mended. No key, no network; every id is invented."""
import datetime as dt

from whatifs import comicfilm as CF, publish as PUB
from whatifs.core import iso, store

NOW = dt.datetime(2027, 3, 1, 12, 0, tzinfo=dt.timezone.utc)


def _look_as_youtube(public):
    """The stand-in answers as videos.list does: at most 50 ids a call (publish.yt_look's own rule)."""
    def look(ids):
        return {v: {"privacy": "public" if v in public else "private", "published": iso(NOW - dt.timedelta(hours=3))} for v in [str(i) for i in ids][:50]}
    return look


def _private_rows(n, last_status="PRIVATE (the desk looks at it and opens it)"):
    rows = [{"ts": iso(NOW - dt.timedelta(days=90 - k)), "id": f"FILM{k}", "kind": CF.KIND, "format": CF.FORMAT, "title": f"film {k}", "yt_id": f"VID{k}",
             "status": "PRIVATE (the desk looks at it and opens it)"} for k in range(n)]
    rows[-1]["status"] = last_status
    store().append("Specials", rows)


def test_a_public_film_behind_fifty_private_ones_counts_as_posted(monkeypatch):
    _private_rows(51)
    monkeypatch.setattr(PUB, "yt_look", _look_as_youtube({"VID50"}))
    CF.seen_public(NOW)
    assert next(r for r in store().rows("Specials") if r["id"] == "FILM50")["status"] == "POSTED"


def test_a_dated_first_film_behind_fifty_private_ones_leaves_its_date(monkeypatch):
    _private_rows(51, last_status=CF.FIRST_DATED)
    monkeypatch.setattr(PUB, "yt_look", _look_as_youtube({"VID50"}))
    CF.seen_public(NOW)
    assert next(r for r in store().rows("Specials") if r["id"] == "FILM50")["status"] == "POSTED"
