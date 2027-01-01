"""Job 91 (2): THE FIRST FILM NEVER WAITS FOR EVER. "First" means that no painted film that PASSED is public yet; one private because it hardly moves, or
kept by hand, does not use that guard up. A film private ONLY because it was the first, that passed every check and that nobody opened, asks the door
again after PAINT_FIRST_WAIT_H hours (0 = as before) and takes the next free day. Offline, WI_FAKE=1."""
import datetime as dt, json

from tests.test_k25_first_private import NOW, _film, roads  # noqa: F401 - that file's roads, for these tests too
from whatifs import comicfilm as CF, core, publicdoor as DOOR, publish as PUB, setplan as SPL


def _row(fid): return next(r for r in core.store().rows("Specials") if r["id"] == fid)


def test_a_painted_film_private_because_it_hardly_moves_does_not_use_the_guard_up(roads):
    _film("SC0", yt_id="old"); core.store().update("Specials", "id", "SC0", {"status": "PRIVATE (it hardly moves)"})
    CF.send(_film("SC1"), False, NOW)
    assert roads == [("upload", "private", None)], roads                                    # SC1 is still the first one a person looks at


def test_the_second_one_made_while_the_first_waits_waits_too(roads):
    first = _film("SC0"); core.store().update("Specials", "id", "SC0", {"ts": core.iso(NOW - dt.timedelta(hours=8))})      # its upload was refused: no id yet
    CF.send(_film("SC1"), False, NOW)
    assert roads == [("upload", "private", None)] and CF._tried("SC1").get("first_only") is True      # job 89's reading is replaced: it waits, PAINT_FIRST_WAIT_H at most


def _first_up(roads, monkeypatch, opened=False):
    CF.send(_film("SC1"), False, NOW); assert roads == [("upload", "private", None)]
    sha = CF._tried("SC1")["sha"]; assert sha; DOOR.record("SC1", "pass", digest=sha)      # no stand-in for the door's sent row: a private upload left none, and no first film could ever open
    monkeypatch.setattr(PUB, "yt_status_full", lambda vid: {"privacyStatus": "public" if opened else "private"})
    dated = []; monkeypatch.setattr(PUB, "yt_schedule", lambda vid, at: dated.append((vid, at)) or True); return dated


def test_nobody_opened_the_first_one_so_it_takes_the_next_free_day_after_48_hours(roads, monkeypatch, setting):
    dated = _first_up(roads, monkeypatch)
    assert CF.first_wait(NOW + dt.timedelta(hours=47)) == 0 and dated == []                 # not before its hours
    assert CF.first_wait(NOW + dt.timedelta(hours=49)) == 1 and len(dated) == 1 and dated[0][0] == "vid1"
    assert _row("SC1")["status"] == CF.FIRST_DATED and CF._tried("SC1")["at"] == dated[0][1]      # job 104 (5): dated, still private: not POSTED yet
    _film("SC2"); assert CF._first_painted("SC2")                                           # only dated: the next one still takes the private look
    assert CF.first_wait(NOW + dt.timedelta(hours=60)) == 0                                  # once
    monkeypatch.setattr(PUB, "yt_look", lambda ids: {"vid1": {"privacy": "public", "published": core.iso(NOW + dt.timedelta(hours=61))}})
    assert CF.seen_public(NOW + dt.timedelta(hours=62)) == ["SC1"] and _row("SC1")["status"] == "POSTED" and not CF.meant_private("SC1")
    assert not CF._first_painted("SC2")                                                     # a passed public one used the guard up


def test_zero_hours_is_the_road_of_before(roads, monkeypatch, setting):
    setting("PAINT_FIRST_WAIT_H", "0"); dated = _first_up(roads, monkeypatch)
    assert CF.first_wait(NOW + dt.timedelta(days=30)) == 0 and dated == [] and _row("SC1")["status"].startswith("PRIVATE")


def test_one_a_person_opened_is_left_alone(roads, monkeypatch):
    dated = _first_up(roads, monkeypatch, opened=True)
    assert CF.first_wait(NOW + dt.timedelta(hours=49)) == 0 and dated == []


def test_no_pass_or_another_reason_stays_private(roads, monkeypatch):
    dated = _first_up(roads, monkeypatch); DOOR.record("SC1", "fail", digest="sha-SC1")
    assert CF.first_wait(NOW + dt.timedelta(hours=49)) == 0 and dated == []
    DOOR.record("SC1", "pass", digest="sha-SC1"); SPL._row(CF.PAPER, "SC1", NOW, json=json.dumps({"id": "SC1", "desk": True, "private": True}))
    assert CF.first_wait(NOW + dt.timedelta(hours=49)) == 0 and dated == []                  # the desk's film never opens by itself
