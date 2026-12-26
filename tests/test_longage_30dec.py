"""30 Dec 2026: a long film's age counts from the hour it became public, the door counts it among the long films, and a stop of the long films is not called a stop of everything."""
import datetime as dt, json
import pytest
from whatifs import brain as BR, comicfilm as CF, core, hdgate as HG, lifetime as LIFE, notify as NT, publicdoor as DOOR, publish as PUB, shown as SHOWN
from tests.test_longlearn_26dec import D, H, NOW, _film, _short, quiet      # noqa: F401  (quiet is a fixture)


def _hd(fid, state, at=""): core.store().append(HG.TAB, [{"vid": "yt_" + fid, "kind": "long", "uploaded": core.iso(NOW - 3 * D), "state": state, "public_at": at}])
def _pub(fid): return next((pub for key, _y, pub, _k in LIFE._public() if key == fid), None)


def test_the_age_of_a_long_film_counts_from_the_hour_it_became_public_not_from_the_day_it_was_made():
    _film("SF1", 9 * D); _hd("SF1", HG.PUBLIC, core.iso(NOW - 2 * D))
    _film("SF2", 9 * D); core.store().append(PUB.LEDGER, [{"yt_id": "yt_SF2", "public_at": core.iso(NOW - 1 * D)}])
    _film("SF3", 9 * D); _short("SH1", 9 * D)
    assert _pub("SF1") == core.iso(NOW - 2 * D) and _pub("SF2") == core.iso(NOW - 1 * D)
    assert _pub("SF3") == core.iso(NOW - 9 * D) and _pub("SH1") == core.iso(NOW - 9 * D)      # nothing else is known; a Short as before


def test_a_long_film_the_gate_still_holds_private_has_no_age_yet():
    _film("SF1", 3 * D); _hd("SF1", HG.WAITING)
    assert _pub("SF1") is None and all(k != "SF1" for k, *_x in BR._short_ids()) and SHOWN.long_films(NOW) == []


def test_a_long_film_with_a_day_of_its_own_counts_from_that_day():
    at = core.now_utc() + 2 * D
    _film("SF1", 1 * D); CF._try("SF1", {"n": 0, "at": core.iso(at)}, NOW); assert _pub("SF1") is None      # not public before its day
    _film("SF2", 9 * D); CF._try("SF2", {"n": 0, "at": core.iso(core.now_utc() - 2 * H)}, NOW); assert _pub("SF2") == core.iso(core.now_utc() - 2 * H)[:16] + _pub("SF2")[16:]


@pytest.mark.parametrize("kind, asked", [("setfilm", "setfilm"), ("long", "long"), ("short", "short")])
def test_the_door_asks_for_a_long_film_as_a_long_film(monkeypatch, kind, asked):
    got = []; monkeypatch.setattr(DOOR, "film_of", lambda vid: ("F1", kind)); monkeypatch.setattr(DOOR, "may_go_public", lambda fid, road, path=None, kind="short", now=None, vid="": (got.append(kind), (False, "no"))[1])
    assert HG.go_public("ytF1", NOW) == (False, "held: no") and got == [asked]


def test_a_stop_of_the_long_films_says_so():
    from whatifs import silence as SIL
    row = {"kind": "pipeline_stop", "dedupe_key": SIL.LONG_KEY, "text": "No long film has gone public since 1 January: no idea waits."}
    assert NT.headline(row) == "Long videos stopped" and NT.stand(row)[2] == NT.SHORTS_GO_ON
