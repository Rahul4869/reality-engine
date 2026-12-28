"""The practice life tells a film held for a fault apart from a crash (28 Dec 2026), and picks its stand-in's faults by the story, never by the clock."""
import inspect, json, os

from tools import livesim as L, livesim_words as W


def test_a_film_held_for_a_fault_that_stayed_is_told_apart_from_a_crash(tmp_path):
    rec = tmp_path / "last_error.txt"
    rec.write_text("NO FILM: a fault stays in the picture of shot 13 (leg: an extra leg)\n", encoding="utf-8")
    assert L.held_for_a_fault(str(rec)).startswith("NO FILM: a fault stays in the picture of shot 13")
    for other in ("NO FILM: the month's money does not cover one more\n", "Traceback (most recent call last):\n  a crash\n", ""):
        rec.write_text(other, encoding="utf-8")
        assert L.held_for_a_fault(str(rec)) == "", other
    assert L.held_for_a_fault(str(tmp_path / "none")) == ""


def test_the_stand_in_picks_its_faults_by_the_story_and_not_by_the_films_id():
    src = inspect.getsource(W.vision)
    assert 'h01("story_look", *k, n)' in src and "k = (_name(ep), " in src and 'h01("story_sure", p[-900:], n)' in src and "str(ep), p" not in src


def test_the_practice_life_expects_the_first_list_in_the_turn_the_worlds_give_it():
    from tools import livesim_checks as C
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "data", "story")
    js = lambda *p: json.load(open(os.path.join(d, *p), encoding="utf-8"))
    first = [js("first", n)["id"] for n in js("first.json")["stories"]]
    assert C.in_their_turn(first, [{"key": "WORLDS_ON", "value": "FALSE"}]) == first
    turned = C.in_their_turn(first, [])
    assert sorted(turned) == sorted(first) and turned[:4] == ["invisible", "float", "voices", "photo-of-tomorrow"], turned[:6]


def test_the_order_check_opens_no_store_the_later_jobs_would_inherit(monkeypatch):
    from tools import livesim_checks as C
    from whatifs import core
    monkeypatch.setattr(core, "_store", None)
    monkeypatch.setattr(core, "_settings_cache", None)
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "data", "story")
    js = lambda *p: json.load(open(os.path.join(d, *p), encoding="utf-8"))
    C.in_their_turn([js("first", n)["id"] for n in js("first.json")["stories"]], [])
    assert core._store is None and core._settings_cache is None
