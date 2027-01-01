"""Job 91 (6): A FILM THAT IS PUBLIC COUNTS AS PUBLIC. A film the pipeline sent private that YouTube shows public becomes POSTED, once, with YouTube's
own public hour. Offline, WI_FAKE=1."""
import datetime as dt, json

from whatifs import comicfilm as CF, core, publish as PUB, setplan as SPL, shown as SHOWN

NOW = dt.datetime(2027, 1, 3, 9, 0, tzinfo=dt.timezone.utc)


def _private(fid, vid):
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=2)), "id": fid, "kind": "setfilm", "format": "comic", "title": "Title", "yt_id": vid,
                                      "status": "PRIVATE (the desk looks at it and opens it)"}])
    SPL._row(CF.SENDS, f"{fid}|send", NOW, json=json.dumps({"private": True, "first_only": True}))


def _row(fid): return next(r for r in core.store().rows("Specials") if r["id"] == fid)


def test_a_private_film_a_person_opened_becomes_posted_with_youtubes_hour_once(monkeypatch):
    _private("SC1", "v1"); _private("SC2", "v2"); looks = []
    def look(ids):
        looks.append(list(ids))
        return {"v1": {"privacy": "public", "published": "2027-01-02T18:30:00Z"}, "v2": {"privacy": "private", "published": "2027-01-01T08:00:00Z"}}
    monkeypatch.setattr(PUB, "yt_look", look)
    assert CF.seen_public(NOW) == ["SC1"] and len(looks) == 1
    assert _row("SC1")["status"] == "POSTED" and _row("SC2")["status"].startswith("PRIVATE")
    assert CF._tried("SC1")["at"] == "2027-01-02T18:30:00Z" and not CF.meant_private("SC1")
    assert [r["id"] for r, t in SHOWN.long_films(NOW)] == ["SC1"] and SHOWN.long_films(NOW)[0][1] == core.parse_iso("2027-01-02T18:30:00Z")
    assert CF.seen_public(NOW) == []                                                         # once


def test_no_answer_from_youtube_changes_nothing(monkeypatch):
    _private("SC1", "v1"); monkeypatch.setattr(PUB, "yt_look", lambda ids: None)
    assert CF.seen_public(NOW) == [] and _row("SC1")["status"].startswith("PRIVATE")


def test_marking_a_channel_keeps_its_own_first_films(monkeypatch, setting):
    """Job 91 (7): the newly marked channel already has two public uploads and a private one: JUDGE_FROM is the hour of the oldest PUBLIC one, and
    the Lifetime rows of its own videos are not closed; a row of another video still is."""
    from whatifs import lifetime as LIFE
    setting("YT_CHANNEL_WAS", "old-channel"); monkeypatch.setattr(PUB, "iso", lambda: core.iso(NOW))
    monkeypatch.setattr(PUB, "uploads", lambda: [("n3", "c", "2027-01-02T10:00:00Z"), ("n2", "b", "2026-12-28T10:00:00Z"), ("n1", "a", "2026-12-20T10:00:00Z")])
    monkeypatch.setattr(PUB, "yt_look", lambda ids: {"n3": {"privacy": "public", "published": "2027-01-02T10:00:00Z"}, "n2": {"privacy": "public", "published": "2026-12-29T07:00:00Z"},
                                                     "n1": {"privacy": "private", "published": "2026-12-20T10:00:00Z"}})
    core.store().append(LIFE.TAB, [{"yt_id": "n2", "video_key": "SC2", "kind": "long", "verdict": ""}, {"yt_id": "x9", "video_key": "OLD", "kind": "long", "verdict": ""}])
    PUB._moved("new-channel")
    assert core.S("JUDGE_FROM") == "2026-12-29T07:00:00Z"
    rows = {r["yt_id"]: r for r in core.store().rows(LIFE.TAB)}
    assert not rows["n2"].get("closed") and rows["x9"]["closed"] == core.iso(NOW) and rows["x9"]["verdict"].startswith(PUB.OLD_CHANNEL)


def test_a_channel_with_no_public_upload_or_no_answer_counts_from_now(monkeypatch, setting):
    setting("YT_CHANNEL_WAS", "old-channel"); monkeypatch.setattr(PUB, "iso", lambda: core.iso(NOW))
    monkeypatch.setattr(PUB, "uploads", lambda: (_ for _ in ()).throw(RuntimeError("YouTube playlistItems 500")))
    PUB._moved("new-channel"); assert core.S("JUDGE_FROM") == core.iso(NOW)
