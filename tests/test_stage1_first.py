"""STAGE 1, row 1 (24 Dec 2026): the first list names its stories, each in a file of its own; one that cannot be read stops only itself. The words of a story live in its file alone: nothing here repeats one."""
import json, os
import pytest
from whatifs import freemotion as FM, samplekinds as SK, storypics as SP, storyrun as STR, storyshort as ST
from tests.test_story_pics import eye, road      # noqa: F401 - fixtures
from tests.test_story_run import spoken
from tests.test_story_write import raw
from whatifs.storyshort import cast, first_list      # as they ship: tests/conftest.py gives the older tests the five stories and two people they were written for

@pytest.fixture(autouse=True)
def as_shipped(monkeypatch): monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list)

ORDER = ["invisible", "float", "shoes", "the-powers", "deleted", "voices", "photo-of-tomorrow", "hundred-feet-tall", "the-reply", "fly-unseen", "dreams", "repair", "stop-time", "shadow", "one-day-back", "double", "take-back", "three-wishes", "talk-to-animals"]      # help desk 4, 25 Dec 2026, from the strangers who read each on paper
SETONE = {"shoes", "stop-time", "float", "invisible", "take-back", "read-minds", "hundred-feet-tall", "boss"}

def names(): return json.loads(ST._file("first.json"))["stories"]


def test_every_story_of_the_list_can_be_read_and_nothing_in_it_is_broken():
    assert names() and [n[:-5] for n in names()] == [st["id"] for st in first_list()] and "invisible.json" in names()
    for st in first_list():
        assert ST.broken(ST.faults(st)) == [], (st["id"], ST.faults(st)); assert st.get("set") == ("set-one" if st["id"] in SETONE else "set-two") and ST.shots(st)[0]["hero"]
        assert SP._other_opening(st), st["id"]      # its first shot has a second way to open the film (row 15)

def test_its_people_are_the_kept_ones_and_no_sheet_is_bought(road, tmp_path):
    kept = {c["id"]: c for c in cast()}
    for st in first_list():
        new = [f["id"] for f in st["figures"] if not kept.get(f["id"], {}).get("file")]; assert set(new) <= {"GRUBB", "TATTOO", "PAINTER", "DRIVER", "MUM", "TOM", "COLLEAGUE", "TEALADY", "MOTHER", "FATHER", "GRANDMOTHER", "HAT", "GRANDPA", "BROTHER", "NEIGHBOR", "LISTENER", "HUNGRY", "BOY", "OLDWOMAN", "MAYOR", "VERA", "PUSHER", "ILSE", "OTTO", "NORA", "CHIEF", "WALTER", "PIGEON"}, (st["id"], new)      # nobody kept is drawn; these have no kept sheet yet: the free machine draws one, once
        for f in st["figures"]: assert f["id"] not in kept or all(f[k] == kept[f["id"]][k] for k in ("who", "voice", "words")), (st["id"], f["id"])
        wd = tmp_path / st["id"]; wd.mkdir(); by, _go = road(st); assert set(SP.sheets(st, "SHST", str(wd), by)) == {f["id"] for f in st["figures"]} and by[0].asked == ([("sheets", new)] if new else []) and by[1].asked == []

def test_every_word_that_goes_to_a_maker_passes_its_door():
    for st in first_list():
        for k, x in enumerate(ST.shots(st), 1):
            w, s, c = SP.picture_words(st, k), SP.picture_words(st, k, short=True), SP.clip_words(st, k); assert all(t.isascii() for t in (w, s, c)) and len(s) <= SK.text_most("pic_google"), (st["id"], k)
            assert FM._words({"words": w}, "edit")[1] == "" and FM._words({"words": c}, "clip")[1] == "", (st["id"], k)

def test_a_story_that_cannot_be_read_stops_only_itself_with_one_line(monkeypatch, capsys):
    real, at = ST._file, lambda n: os.path.join("first", n); mine = {"first.json": json.dumps({"stories": ["a.json", "b.json", "c.json", "gone.json"]}), at("a.json"): "{", at("b.json"): json.dumps(dict(raw(), id="b")), at("c.json"): json.dumps(dict(raw(), id="c", beats=[]))}
    monkeypatch.setattr(ST, "_file", lambda n: mine[n] if n in mine else real(n)); assert [st["id"] for st in ST.first_list()] == ["b"]; said = capsys.readouterr().out      # broken, whole, no beats, not there
    assert [said.count(f"the story {n} ") for n in ("a.json", "b.json", "c.json", "gone.json")] == [1, 0, 1, 1]

def test_the_whole_set_is_told_in_its_order_and_every_sound_of_it_is_a_recording():
    from whatifs import storysound as SS
    assert [st["id"] for st in first_list()] == ORDER
    for st in first_list():
        assert [say for c, say in ST.faults(st) if c == "sound"] == []; r = [b["sound"]["room"] for b in st["beats"] if b["sound"]["room"] not in ("", "bathroom")]; assert r and all(SS.library().get(SS.place(x), {}).get("place") for x in r), (st["id"], r)

def test_no_opening_says_the_line_of_the_beat_after_it():
    for st in first_list():
        for o in st["openings"]: a, b = ST.own(o["say"]), ST.own(" ".join(l["say"] for l in st["beats"][1]["lines"])); assert len(a & b) < 0.6 * min(len(a), len(b)), (st["id"], o["say"])

def test_the_old_five_are_kept_aside_and_are_told_no_more():
    old = json.loads(ST._file("first_old.json"))["stories"]; assert len(old) == 5 and not {x["id"] for x in old} & {st["id"] for st in first_list()}

def test_every_story_of_the_list_has_its_small_line_its_cover_and_its_plan():
    for st in first_list(): pl = STR.plan(st, spoken(st)); assert STR.topic_line(st) and STR.cover_of(st)[0] in ST.pictures(st) and len(pl["shots"]) == len(ST.shots(st)), st["id"]
