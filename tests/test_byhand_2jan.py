"""2 January 2027: no program puts a film on YouTube (PROGRAM_UPLOADS_ON FALSE). Every finished long film then lies ready for the person with its card, the first painted one too, whatever LONG_BY_HAND says; none waits in SENDING for an upload nobody makes.
Found by the play of seven days alone: its first painted film was meant private, passed the card by, was refused at the door and stood for ever."""
import json

import pytest

from tests.test_longbyhand import NOW, H, before_the_law, bought_drawings, cards, channel, hand, rec, road, row      # noqa: F401 - fixtures
from whatifs import comicfilm as CF, core, publicdoor as DOOR, publish as PUB, setplan as SPL, shorts2 as SH, spinoff as SPO


@pytest.fixture
def shut(road, channel, setting, monkeypatch):
    """The switch off and the real lowest door."""
    setting("PROGRAM_UPLOADS_ON", "FALSE"); setting("LONG_BY_HAND", ""); setting("PAINT_FIRST_PRIVATE", "TRUE")
    def door(*a, **k): raise PUB.ByHand("upload refused: PROGRAM_UPLOADS_ON is FALSE, a person puts every film up - nothing was sent")      # as the real one (tests/test_minimum_2jan.py)
    monkeypatch.setattr(SPO, "_publish_long", door); monkeypatch.setattr(PUB, "yt_upload", door)
    return setting

def painted(fid): SPL._row(CF.REC, fid, NOW, json=json.dumps({"drawer": "painted"}))


@pytest.mark.parametrize("first", [True, False])
def test_every_finished_film_lies_ready_with_its_card_the_first_painted_one_too(shut, channel, monkeypatch, first):
    monkeypatch.setattr(CF, "_first_painted", lambda fid, was=CF._first_painted: painted(fid) or was(fid)) if first else None
    r = CF.run(NOW); assert r["ok"], r; fid = r["id"]
    assert row(fid)["status"] == SH.HAND_WAITS and hand(fid)["state"] == "wait" and hand(fid)["word"] == "public" and len(cards()) == 1 and not row(fid).get("yt_id") and not channel.writes
    shut("PROGRAM_UPLOADS_ON", "TRUE"); painted(fid); assert CF._first_painted(fid)      # where the program uploads, the first painted one still waits for a look


def _lies(fid, status):
    core.store().update("Specials", "id", fid, {"status": status, "yt_id": ""})
    core.store().replace("Owner_Actions", []) if hasattr(core.store(), "replace") else None

def test_a_film_that_was_being_sent_when_the_switch_went_off_goes_to_the_card(shut, channel):
    fid = CF.run(NOW)["id"]; _lies(fid, CF.SENDING); CF._try(fid, {"n": 0, "after": core.iso(NOW - H(1)), "first": core.iso(NOW - H(30))}, NOW)
    assert CF.send(row(fid), False, NOW)["status"] == DOOR.NO_VERDICT == row(fid)["status"] and not row(fid).get("yt_id")
    assert CF.send(row(fid), False, NOW + H(1))["status"] == SH.HAND_WAITS and not channel.writes


def test_a_film_meant_to_stay_private_lies_finished_and_nobody_is_asked_to_put_it_up(shut, channel, capsys):
    fid = CF.run(NOW)["id"]; _lies(fid, DOOR.NO_VERDICT); n = len(cards())
    assert CF.send(row(fid), True, NOW)["status"] == DOOR.NO_VERDICT and len(cards()) == n and not row(fid).get("yt_id") and not channel.writes
    assert "finished and kept, sent nowhere" in capsys.readouterr().out
