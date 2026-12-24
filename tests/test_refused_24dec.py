"""24 Dec 2026, A REFUSED STORY NEVER VANISHES (help desk 4): the film the judge refused comes back with another opening, and a story whose tries are used up goes to the drawer with one line to him. Offline: no key, no network, no money."""
import json
from whatifs import core, publicdoor as PD, shorts2 as SH, storypics as SP, storyshort as ST
from tests import test_story_run as TR
from tests.test_story_run import quick, road      # noqa: F401 - fixtures

LIST, CAST = ST.first_list, ST.cast      # as they ship (tests/conftest.py old_stories puts the five older stories in their place; those have no second opening)

def _refuse(sid): core.store().update("Specials", "id", sid, {"status": "FILE_HELD (film_verdict)"}); PD._put(sid, "film_verdict", "fail", {})
def _told(sid): return json.loads(next(r["json"] for r in ST.rows() if r["short_id"] == sid))
def _name(sid): return next(r["slate"] for r in core.store().rows("Specials") if r["id"] == sid)[len(ST.MARK):]
def _lines(word): return [r["text"] for r in core.store().rows("Owner_Actions") if word in str(r.get("text"))]

def test_every_story_that_lies_ready_has_a_second_opening_that_does_not_break_it():
    assert [st["id"] for st in LIST() if SP._other(st) is None] == []

def test_the_second_film_of_a_refused_story_opens_another_way(quick, setting, monkeypatch):      # noqa: F811
    monkeypatch.setattr(ST, "first_list", LIST); monkeypatch.setattr(ST, "cast", CAST); setting("STORY_FILM_MAX_INR", "0"); a = TR.go(); assert a["ok"]; one = _told(a["id"]); _refuse(a["id"]); b = TR.go(now=TR.NOW + TR.H(30)); assert b["ok"] and _name(b["id"]) == _name(a["id"]); two = _told(b["id"]); pic = lambda st: st["beats"][0]["shots"][0]["start"]
    assert pic(two) != pic(one) and pic(two) in [o["picture"] for o in one["openings"]] and two["opened"].startswith("opening ") and "refused" in two["opened"] and two["beats"][1:] == one["beats"][1:]

def test_a_story_whose_films_were_all_refused_goes_to_the_drawer_with_one_line(quick, setting):      # noqa: F811
    setting("STORY_FILM_MAX_INR", "0"); films = []
    for i in range(ST.FIRST_TRIES): films.append(TR.go(now=TR.NOW + TR.H(30 * i))["id"]); _refuse(films[-1])
    title = _told(films[0])["title"]; assert len({_name(x) for x in films}) == 1 and _lines("drawer") == []
    for i in (2, 3): assert _name(TR.go(now=TR.NOW + TR.H(30 * i))["id"]) != _name(films[0])
    said = _lines("drawer"); assert len(said) == 1 and title in said[0] and "Nothing for you to do" in said[0]

def test_a_story_that_was_made_or_has_a_try_left_is_in_no_drawer(quick, setting):      # noqa: F811
    setting("STORY_FILM_MAX_INR", "0"); a = TR.go()["id"]; b = TR.go(now=TR.NOW + TR.H(30))["id"]; _refuse(b); TR.go(now=TR.NOW + TR.H(60)); assert _name(a) != _name(b) and _lines("drawer") == []
