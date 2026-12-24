"""RIGHT ON THE FIRST TRY, row 4 (24 Dec 2026; the owner's item 1281): the first-try book. What failed at the first try in three films puts its own sentence into every later order, until it stops helping. Fake mode, no keys."""
import datetime as dt
import json, os
import pytest
from whatifs import core, dash as DS, digests as DGS, storypics as SP, storyshort as ST
from tests.test_steady_24dec import shop      # noqa: F401 - fixture
from tests.test_story_pics import eye, first      # noqa: F401 - fixture

def film(n, fails=0, kind="finger", what="picture", says=(), of=8, day="2026-12-24"):
    rows = {"picture": [of, of, {}], "clip": [7, 7, {}], "voice": [2, 2, {}], "says": list(says)}; rows[what] = [of, of - fails, {kind: fails} if fails else {}]
    core.store().append("Stories", [{"ts": f"{day}T0{n % 10}:00:00Z", "kind": "tries", "id": f"S{n}|tries", "short_id": f"S{n}", "json": json.dumps(rows)}])

def says(what="picture"):
    from whatifs import storytries as TRY
    return TRY.says()[what]

def test_three_films_with_a_finger_change_the_fourth_films_order_and_one_film_changes_nothing(shop):
    st = first(); film(1, fails=5); film(2); film(3); assert says() == []                                # one film, however often: a chance
    film(4, fails=1); assert says() == []; film(5, fails=1); assert [k for k, _t in says()] == ["finger"]
    shop(st); from whatifs import storytries as TRY
    heard = [t["words"] for t in SP._count("SHD1")["tries"] if t["what"] == "picture"]; people = [w for w in heard if "two arms" in w]; assert people and all("one thumb and four fingers" in w for w in people) and len(people) < len(heard) + 1      # every later order of a person hears it
    TRY.note("SHD1", None); assert json.loads(ST.rows("tries")[-1]["json"])["says"] == ["picture|finger"]                                  # and the film's row says so

def test_without_a_book_no_order_is_changed(shop):
    st = first(); shop(st); assert not [t for t in SP._count("SHD1")["tries"] if "one thumb and four fingers" in t["words"]] and says("clip") == []

def test_the_sentence_goes_when_it_stops_helping_and_stays_while_it_helps():
    for n in range(3): film(n, fails=2)
    for n in range(3, 8): film(n, fails=1, says=["picture|finger"])
    assert [k for k, _t in says()] == ["finger"]                                                            # half as many as before: it helps
    for n in range(8, 18): film(n, fails=2, says=["picture|finger"])
    assert says() == []                                                                                     # as many as before: out
    for n in range(18, 24): film(n, fails=2)
    assert says() == []                                                                                     # and it does not come back

def test_what_a_film_ordered_is_written_down_by_its_first_try_alone(eye):
    from whatifs import storytries as TRY
    c = SP._count("S9"); f = lambda what, k, w, faults, by="bought": {"what": what, "shot": k, "by": by, "path": f"{k}{w}.png", "words": w, "faults": faults}
    c["tries"] = [f("picture", 1, "a", []), f("picture", 2, "b", [("finger", "six")]), f("picture", 2, "b2", []), f("picture", 3, "c", [("scene", "x")]), f("picture", 3, "c", []), f("clip", 1, "d", [("still", "x"), ("arm", "y")])]
    TRY.note("S9", {"timeline": {"tts_stats": {"chunks": 3, "line_by_line": 1}}}); TRY.note("S9", {"timeline": {}})
    r = ST.rows("tries"); assert len(r) == 1 and json.loads(r[0]["json"]) == {"picture": [3, 2, {"finger": 1}], "clip": [1, 0, {"still": 1, "arm": 1}], "voice": [3, 2, {}], "says": []}      # two files of one order: one good one is enough

def test_a_film_nobody_ordered_for_writes_nothing_and_a_broken_row_stops_nothing():
    from whatifs import storytries as TRY
    TRY.note("S8", None); assert ST.rows("tries") == []; core.store().append("Stories", [{"ts": core.iso(), "kind": "tries", "id": "x|tries", "json": "{"}]); assert says() == [] and TRY.line() == ""

def test_he_sees_one_line_of_it_with_the_months_money_and_once_a_month_in_his_message(monkeypatch):
    from whatifs import storytries as TRY
    from tests.test_years_24dec import plain
    now = core.parse_iso("2027-01-03T06:00:00Z"); film(1, fails=4); film(2); line = TRY.line(now)
    assert line == "Right at the first try, the last 30 days: of 10 ordered pictures, clips and voices 9 were used as they first came."; plain(line)
    monkeypatch.setattr(TRY, "now_utc", lambda: now); assert DS._money()["first_try"] == line
    page = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mission_control", "mission_control.html"), encoding="utf-8").read(); assert "m.first_try" in page
    assert line in DGS.head("weekly", now) and line not in DGS.head("weekly", now + dt.timedelta(days=7)) and line not in DGS.head("daily", now)
