"""2 Jan 2027: before the program's first upload of a public long film the channel is asked whether the film is there already (a person may have put it up): never two of one film. Offline."""
import datetime as dt
from whatifs import comicfilm as CF, core, publish as PUB
from tests.test_k30_private import NOW, roads, _made, _paper, _row      # noqa: F401


def _world(setting, monkeypatch, found, status="public"):
    setting("COMIC_ON", "TRUE"); _paper(); _made(); _row(); asked = []
    monkeypatch.setattr(PUB, "on_channel", lambda title, since=None: asked.append(title) or (found() if callable(found) else found)); monkeypatch.setattr(PUB, "yt_status", lambda v: status); return asked


def _now(): return next(r for r in core.store().rows("Specials") if r["id"] == "SC1")


def test_a_film_a_person_put_up_is_taken_over_and_not_sent_again(roads, monkeypatch, setting):
    asked = _world(setting, monkeypatch, "yt_his"); got = CF.send(CF.unsent(NOW), False, NOW); assert asked and roads == [] and got["yt_id"] == "yt_his" and _now()["yt_id"] == "yt_his" and _now()["status"] == "POSTED"


def test_one_that_is_not_there_goes_up_as_before(roads, monkeypatch, setting):
    _world(setting, monkeypatch, ""); CF.send(CF.unsent(NOW), False, NOW); assert len(roads) == 1


def test_a_channel_that_cannot_be_read_sends_nothing_and_one_not_public_waits_then_says_so_once(roads, monkeypatch, setting):
    def dead(): raise RuntimeError("no answer")
    _world(setting, monkeypatch, dead); row = CF.unsent(NOW); assert CF.send(row, False, NOW)["status"] == row["status"] and roads == [] and not _now().get("yt_id")
    monkeypatch.setattr(PUB, "on_channel", lambda title, since=None: "yt_hid"); monkeypatch.setattr(PUB, "yt_status", lambda v: "private"); assert CF.send(CF.unsent(NOW), False, NOW)["status"] == row["status"] and roads == []
    CF.send(CF.unsent(NOW), False, NOW + dt.timedelta(days=core.WAIT_D, hours=1)); assert roads == [] and _now()["status"].startswith("HELD (a video with its title")
