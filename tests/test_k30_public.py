"""K30 part 5, read as an attacker: what could go public without being meant to (a film begun by a hand run, the first painted film, the cards for his phone). Offline, WI_FAKE=1. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json

import pytest
from whatifs import comicfilm as CF, core, drift as DR, notify as NT, publish as PUB, release as REL, setplan as SPL
from tests.test_k30_private import NOW, LATER, roads, _paper, _made, _row, _jobs      # noqa: F401


def _private_of(fid): return next(d for _r, d in CF.papers() if d["id"] == fid).get("private")


# ------------------------------------------------------------------ a film begun by a hand run carries it from its first write
def test_the_film_begun_after_a_hand_film_gave_way_stays_private(roads, monkeypatch, setting):
    _paper(); _paper("SC2", step="ready"); monkeypatch.setattr(CF, "room", lambda now: True)
    monkeypatch.setattr(CF, "make", lambda p, wd, now: (_ for _ in ()).throw(CF.GiveWay("its pictures could not be finished")))
    assert CF._film(NOW, True)["gave_way"] and CF.current()["id"] == "SC2"      # by hand, COMIC_ON FALSE: the next one is begun at once
    setting("COMIC_ON", "TRUE"); _jobs(monkeypatch, "made")
    CF._film(LATER, False)                       # a scheduled job ends it
    assert roads == [("upload", "private", None)]


def test_a_job_killed_right_after_a_hand_run_began_a_film_leaves_it_private(roads, monkeypatch, setting):
    _paper("SC2", step="ready"); monkeypatch.setattr(CF, "room", lambda now: True); real = CF._keep; writes = []
    def keep(p, now=None):
        if writes: raise KeyboardInterrupt      # the job dies before its second write of the paper
        writes.append(1); real(p, now)
    monkeypatch.setattr(CF, "_keep", keep)
    with pytest.raises(KeyboardInterrupt): CF._film(NOW, True)
    monkeypatch.setattr(CF, "_keep", real); setting("COMIC_ON", "TRUE"); _jobs(monkeypatch, "made")
    CF._film(LATER, False)
    assert roads == [("upload", "private", None)]


def test_a_film_a_scheduled_job_begins_is_not_marked(roads, monkeypatch, setting):
    setting("COMIC_ON", "TRUE"); _paper("SC2", step="ready"); monkeypatch.setattr(CF, "room", lambda now: True)
    assert CF.begin(NOW)["id"] == "SC2" and not _private_of("SC2")


# ------------------------------------------------------------------ K25: once judged the first painted film, it stays private
def test_the_first_painted_film_put_back_stays_private_though_another_went_up_meanwhile(roads, monkeypatch, setting):
    setting("COMIC_ON", "TRUE"); setting("PAINT_FIRST_PRIVATE", "TRUE"); _paper(); _made(); _row(); ok = PUB.yt_upload
    SPL._row(CF.REC, "SC1", NOW, json=json.dumps({"drawer": "painted"}))
    monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: (_ for _ in ()).throw(DR.QuotaHeld("no request was sent")))
    CF.send(CF.unsent(NOW), False, NOW); monkeypatch.setattr(PUB, "yt_upload", ok)
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SC0", "kind": "setfilm", "format": "comic", "title": "Title Two", "status": "PRIVATE (x)", "yt_id": "old", "file": "drive:g"}])
    SPL._row(CF.REC, "SC0", NOW, json=json.dumps({"drawer": "painted"}))
    CF.run(LATER)
    assert roads == [("upload", "private", None)]


from tests.test_comicfilm import road, NOW as CNOW      # noqa: E402,F401


def test_the_first_painted_film_whose_door_answers_in_a_later_job_still_goes_up_private(road, monkeypatch, setting):
    """The judge at the door gave no verdict in the film's own job; the tick's judge passed it later and the next job only sends."""
    from whatifs import publicdoor as DOOR
    setting("COMIC_DRAWER", "cutout"); setting("PAINT_FIRST_PRIVATE", "TRUE"); real = CF.record
    monkeypatch.setattr(CF, "record", lambda *a: dict(real(*a), drawer="painted"))
    road.door.append(("void", {})); got = CF.run(CNOW); fid = got["id"]; assert got["waits"] and road.up == []
    DOOR.record(fid, "pass", digest=REL.sha(CF.os.path.join(CF.WORK, fid, "film.mp4")))
    CF.run(CNOW + dt.timedelta(hours=1))
    assert [u[0] for u in road.up] == ["private"]


# ------------------------------------------------------------------ no card for his phone says "Public" of a film meant private or held on purpose
def _phone(setting):
    setting("POST_BY_HAND_ON", "TRUE"); setting("LONG_BY_HAND", ""); setting("YT_CHANNEL_MARK", "x" * 16); cards = len(NT.open_rows())
    return REL.by_phone(core.now_utc() + dt.timedelta(days=3)), len(NT.open_rows()) - cards


def test_a_handed_in_private_film_youtube_never_took_is_not_given_to_his_phone(roads, monkeypatch, setting):
    """A film handed in without a future hour goes up private and has no paper: only the record of its send says so."""
    _row(status="HANDED")
    monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: (_ for _ in ()).throw(DR.QuotaHeld("no request was sent")))
    for at in (NOW, NOW + dt.timedelta(days=core.WAIT_D, hours=1)):
        CF.send(next(r for r in core.store().rows("Specials") if r["id"] == "SC1"), True, at)
    assert core.store().rows("Specials")[0]["status"].startswith("HELD (YouTube took no request")
    assert _phone(setting) == (0, 0)


@pytest.mark.parametrize("fmt,status", [("alone", "HELD"), ("hour", "HELD (a film in it left the channel)")])
def test_a_long_film_that_must_stay_private_is_not_given_to_his_phone(roads, setting, fmt, status):
    """The long film without Shorts goes up private only; the joined film is held because one of its films left the channel."""
    _row(status=status); core.store().update("Specials", "id", "SC1", {"format": fmt})
    assert _phone(setting) == (0, 0) and core.store().rows("Specials")[0]["status"] == status


def test_a_long_film_youtube_did_not_take_still_goes_to_his_phone(roads, setting):
    _row(status="HELD (its upload broke 4 times)")
    assert _phone(setting) == (1, 1)
