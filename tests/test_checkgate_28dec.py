"""THE CHECK'S OWN MONEY (the desk, 28 Dec 2026): a backup road of the stills is bought only where the film holds it; a mended film is looked at by its stills and watched whole once, at the
door, with the check's question. Fake callables, no keys."""
import pytest
from whatifs import comicfilm as CF, comiccheck as CC, loudcover as LC, models as M, release as REL


def test_a_backup_road_without_room_is_no_answer_and_nothing_is_bought(monkeypatch):
    asked, said = [], []
    monkeypatch.setattr(M, "FAKE", False)
    monkeypatch.setattr(M, "learn_paused", lambda: False)
    monkeypatch.setattr("whatifs.governor.monthly_cap_reached", lambda **k: False)
    monkeypatch.setattr(M.time, "sleep", lambda s: None)
    def road(role, *a, **k):
        asked.append(role); raise RuntimeError("503 busy")
    monkeypatch.setattr(M, "_gemini", road)
    assert M.ask_vision("s", "p", [("image/jpeg", "x")], room=lambda role: said.append(role) or False) is None
    assert asked == [M.VISION_ROLES[0]] and said == [M.VISION_ROLES[1]]
    asked.clear()
    assert M.ask_vision("s", "p", [("image/jpeg", "x")], room=lambda role: True) is None and len(asked) > 1


def _door(monkeypatch, tmp_path, broken):
    film = tmp_path / "film.mp4"; film.write_bytes(b"x")
    rec = {"rows": [], "clock": {}, "title": "t", "lines": [], "looked": "D1", "mended": True}
    monkeypatch.setattr(REL, "master", lambda row, path=None: (str(film), "D1"))
    monkeypatch.setattr(CC, "record", lambda row, wd: rec)
    monkeypatch.setattr(CC, "code_faults", lambda p, r: ([], {"seconds": 500.0}))
    monkeypatch.setattr(CC, "not_checked", lambda r: [])
    monkeypatch.setattr(CC, "_mark", lambda *a: "")
    monkeypatch.setattr("whatifs.setjudge.copy_of", lambda parts, out: str(film))
    monkeypatch.setattr("whatifs.governor.production_room_inr", lambda: 10000.0)
    seen = []
    def see(*a): raise AssertionError("the stills were seen already")
    def watch(small, prompt, seconds, episode=None):
        seen.append(prompt)
        return {"broken": broken, "misfit": []}
    return CC.verdict({"id": "F1"}, str(film), see=see, watch=watch), seen


def test_the_door_watches_a_mended_film_once_and_a_fault_is_a_no(monkeypatch, tmp_path):
    (status, ev), seen = _door(monkeypatch, tmp_path, [{"second": 3, "what": "the picture is black"}])
    assert status == "fail" and seen == [CC.WATCH_Q] and "black" in ev["why"]


def test_the_door_passes_a_mended_film_that_its_watch_finds_whole(monkeypatch, tmp_path):
    (status, _ev), seen = _door(monkeypatch, tmp_path, [])
    assert status == "pass" and seen == [CC.WATCH_Q]


def test_our_second_check_of_a_mended_film_sees_its_stills_only(monkeypatch, tmp_path):
    film = tmp_path / "film.mp4"; film.write_bytes(b"x")
    monkeypatch.setattr("whatifs.governor.production_room_inr", lambda: 10000.0)
    monkeypatch.setattr(CC, "page", lambda *a: "page.jpg")
    monkeypatch.setattr(CC, "_still_prompt", lambda *a: "q")
    def watch(*a): raise AssertionError("the door watches it")
    got = CC.looks(str(film), {"rows": [], "clock": {}}, "F1", 500.0, see=lambda *a: {"broken": [], "misfit": []}, watch=watch, only="stills")
    assert list(got) == [] and got.watched is False


def test_the_ideas_call_is_reserved_once(monkeypatch, setting):
    setting("LOUD_COVER_ON", "TRUE")
    monkeypatch.setattr(CF, "pictures_most", lambda p: 0)
    p = {"id": "F1", "seconds": 500.0, "flags": {}, "verdict": None, "step": "script"}
    open_ = CF.drawn_later_inr(dict(p), 500.0)
    paid = CF.drawn_later_inr(dict(p, loud_ideas=[{"x": 1}]), 500.0)
    assert round(open_ - paid, 2) == LC.IDEAS_INR


def test_a_look_has_two_prices_its_own_gate_the_most_and_a_sum_ahead_the_usual():
    assert CF.door_inr(525.0, own=True) == CC.watch_inr(525.0) > CC.watch_inr(525.0, usual=True) == CF.door_inr(525.0)
    assert CF.look_inr(525.0, most=True) > CF.look_inr(525.0, own=True) > CF.look_inr(525.0)


def test_a_credit_written_papers_rows_are_not_the_films_money():
    from whatifs import core
    core.store().append("Cost_Log", [{"episode_id": "CRD-x", "inr": 236.0, "role": "script"}])
    assert CF._spent("SC1") == 0 and CF._spent("CRD-x") == 236.0
