"""STAGE 1, row 1 (24 Dec 2026): the first list names its stories, each in a file of its own; one that cannot be read stops only itself. The words of a story live in its file alone: nothing here repeats one."""
import json, os
import pytest
from whatifs import freemotion as FM, samplekinds as SK, shorts2 as SH, storypics as SP, storyrun as STR, storyshort as ST
from tests.test_story_pics import eye, road      # noqa: F401 - fixtures
from tests.test_story_run import _shorts, road as film_road, spoken      # noqa: F401 - fixture
from tests.test_s1d_joins import YES, _looks
from tests.test_story_write import raw
from whatifs.storyshort import cast, first_list      # as they ship: tests/conftest.py gives the older tests the five stories and two people they were written for

@pytest.fixture(autouse=True)
def as_shipped(monkeypatch): monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list)

def names(): return json.loads(ST._file("first.json"))["stories"]


def test_every_story_of_the_list_can_be_read_and_nothing_in_it_is_broken():
    assert names() and [n[:-5] for n in names()] == [st["id"] for st in first_list()] and "invisible.json" in names()
    for st in first_list():
        assert ST.broken(ST.faults(st)) == [], (st["id"], ST.faults(st)); assert st["set"] and ST.shots(st)[0]["hero"]
        assert SP._other_opening(st), st["id"]      # its first shot has a second way to open the film (row 15)

def test_its_people_are_the_kept_ones_and_no_sheet_is_bought(road, tmp_path):
    kept = {c["id"]: c for c in cast()}
    for st in first_list():
        for f in st["figures"]: assert all(f[k] == kept[f["id"]][k] for k in ("who", "voice", "words")), (st["id"], f["id"])
        by, _go = road(st); assert set(SP.sheets(st, "SHST", str(tmp_path), by)) == {f["id"] for f in st["figures"]} and by[0].asked == by[1].asked == []

def test_every_word_that_goes_to_a_maker_passes_its_door():
    for st in first_list():
        for k, x in enumerate(ST.shots(st), 1):
            w, s, c = SP.picture_words(st, k), SP.picture_words(st, k, short=True), SP.clip_words(st, k); assert all(t.isascii() for t in (w, s, c)) and len(s) <= SK.TEXT_MOST, (st["id"], k)
            assert FM._words({"words": w}, "edit")[1] == "" and FM._words({"words": c}, "clip")[1] == "", (st["id"], k)

def test_a_story_that_cannot_be_read_stops_only_itself_with_one_line(monkeypatch, capsys):
    real, at = ST._file, lambda n: os.path.join("first", n); mine = {"first.json": json.dumps({"stories": ["a.json", "b.json", "c.json", "gone.json"]}), at("a.json"): "{", at("b.json"): json.dumps(dict(raw(), id="b")), at("c.json"): json.dumps(dict(raw(), id="c", beats=[]))}
    monkeypatch.setattr(ST, "_file", lambda n: mine[n] if n in mine else real(n)); assert [st["id"] for st in ST.first_list()] == ["b"]; said = capsys.readouterr().out      # broken, whole, no beats, not there
    assert [said.count(f"the story {n} ") for n in ("a.json", "b.json", "c.json", "gone.json")] == [1, 0, 1, 1]

def test_the_old_five_are_kept_aside_and_are_told_no_more():
    old = json.loads(ST._file("first_old.json"))["stories"]; assert len(old) == 5 and not {x["id"] for x in old} & {st["id"] for st in first_list()}

def test_every_story_of_the_list_has_its_small_line_its_cover_and_its_plan():
    for st in first_list(): pl = STR.plan(st, spoken(st)); assert STR.topic_line(st) and STR.cover_of(st)[0] in ST.pictures(st) and len(pl["shots"]) == len(ST.shots(st)), st["id"]

def test_the_first_story_goes_the_whole_road_offline_to_his_card(film_road, monkeypatch, setting):
    """The words may change up to the last hour: this is what tells whether the road still carries them. Every maker its own offline stand-in; he is paused, nothing goes out."""
    _looks(monkeypatch, [YES]); setting("PAUSED", "TRUE"); setting("SHORTS_TRACK_ON", "FALSE"); SH.run(force=True, rehearse=True); r, = _shorts()
    assert r["slate"] == ST.MARK + first_list()[0]["id"] and r["checks"] == "pass" and "AWAITING" in r["status"] and r["file"].startswith("drive:") and not r["yt_id"], r
