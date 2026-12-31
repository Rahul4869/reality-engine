"""Hunt A 1: a grave fault the stranger saw, and no second look can be had (orders 766, 768: it holds)."""
import pytest
from whatifs import comiccheck as CC, governor as G, release as REL
from tests.test_k46_grave import GRAVE
from tests.test_m14_stranger_mends import said


def _down(path, prompt, ep): raise TimeoutError("the seller does not answer")


@pytest.mark.parametrize("why", ["the film's money ends here", "the seller does not answer"])
def test_a_grave_fault_nobody_could_look_at_again_holds_the_film_at_the_door(monkeypatch, tmp_path, why):
    film = tmp_path / "f.mp4"; film.write_bytes(b"x" * 100); digest = REL.sha(str(film))
    rec = {"looked": digest, "stranger": {"digest": digest, "said": {**said([{**GRAVE, "kind": "picture"}]), "leave": [], "lost": []}}, "title": "t", "rows": [], "lines": []}
    monkeypatch.setattr(REL, "master", lambda row, path=None: (str(film), digest)); monkeypatch.setattr(CC, "record", lambda row, wd: rec); monkeypatch.setattr(CC, "code_faults", lambda p, r: ([], {"seconds": 60}))
    monkeypatch.setattr(CC, "_closer", lambda path, t, still, out: path); monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 5000.0)
    if why.startswith("the film's money"): monkeypatch.setattr(CC, "SURE_ROOM", lambda inr: False)      # the maker's own hook at the door: the film's stop holds no second look
    status, ev = CC.verdict({"id": "S46"}, again=_down if why.startswith("the seller") else (lambda path, prompt, ep: {"broken": []}))
    assert status == "fail", (status, ev.get("why"))
