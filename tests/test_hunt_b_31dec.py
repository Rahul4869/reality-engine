"""FAULT HUNT B (31 Dec 2026): what goes wrong when nobody watches. Offline."""
import pytest

from whatifs import comiccheck as CC, governor as G, release as REL
from tests.test_m14_stranger_mends import said


def _door(monkeypatch, tmp_path, wrong):
    film = tmp_path / "f.mp4"; film.write_bytes(b"x" * 100); digest = REL.sha(str(film))
    moment = {"second": 9.0, "wrong": wrong, "instead": "as told", "kind": "picture"}
    rec = {"looked": digest, "stranger": {"digest": digest, "said": {**said([moment]), "leave": [], "lost": []}}, "title": "t", "rows": [], "lines": []}
    monkeypatch.setattr(REL, "master", lambda row, path=None: (str(film), digest)); monkeypatch.setattr(CC, "record", lambda row, wd: rec)
    monkeypatch.setattr(CC, "code_faults", lambda p, r: ([], {"seconds": 60})); monkeypatch.setattr(CC, "_closer", lambda path, t, still, out: path)


# ------------------------------------------------------------------ 1. a grave fault nobody could look at again, seen by the stranger
@pytest.mark.parametrize("wrong", ["suddenly bare", "adult as child", "extra head or arm"])
@pytest.mark.parametrize("why", ["the month's money", "the film's money"])
def test_1_the_door_holds_a_grave_fault_nobody_could_look_at_again(monkeypatch, tmp_path, wrong, why):
    _door(monkeypatch, tmp_path, wrong)
    monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 0.0 if why == "the month's money" else 5000.0)
    monkeypatch.setattr(CC, "SURE_ROOM", (lambda inr: False) if why == "the film's money" else None)
    assert CC.verdict({"id": "S46"}, again=lambda *a: pytest.fail("no look is bought"))[0] == "fail"
