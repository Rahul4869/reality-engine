"""GAP A, row 2 (24 Dec 2026): the stories that already wait - the first list and the shelf - count as told for whoever finds a new one, and an idea of the owner's whose film lies ready is never ordered again. Fake mode, no keys."""
import copy, json, os
import pytest
from whatifs import storyshort as ST
from whatifs.storyshort import first_list as SHIPPED      # the list as it ships: the older tests know five other stories (conftest.old_stories)
from tests.test_story_write import asked, raw      # noqa: F401 - a fixture

@pytest.fixture(autouse=True)
def as_it_ships(monkeypatch): monkeypatch.setattr(ST, "first_list", SHIPPED)

def paper(name): return json.load(open(os.path.join(ST.DATA, "first", f"{name}.json"), encoding="ascii"))
def part(words, head): return words.split(head)[1].split("\n\n")[0]


def test_a_word_for_word_copy_of_a_story_that_waits_is_refused(asked):
    copy_ = paper("stop-time"); copy_.pop("id"); asked.say["story_writer"] = [copy_]
    with pytest.raises(ST.Held, match="this is the story of 'What If Time Stopped While You Held Your Breath"): ST.write("S1")

def test_the_same_story_under_another_title_and_power_is_refused_too(asked):
    copy_ = paper("the-reply") | {"title": "What If Glass Could Sing?", "power": "every window hums a tune"}; copy_.pop("id"); asked.say["story_writer"] = [copy_]
    with pytest.raises(ST.Held, match="What If You Saw The Reply"): ST.write("S1")

def test_every_waiting_story_stands_in_the_writers_order_and_before_the_judge(asked):
    titles = [st["title"] for st in ST.first_list()]; assert len(titles) == 18
    told = part(ST.ask_words(), "ALREADY TOLD"); assert all(t in told for t in titles)
    ST.write("S1"); assert all(t in asked.log[1][2].split("\n\n")[0] for t in titles) and asked.log[1][0] == "jury"

def test_a_waiting_story_is_named_once_when_it_is_told_and_what_was_told_alone_stays_as_it_was(asked):
    st = ST.first_list()[1]; assert ST.past() == []; ST.keep(st, "SH1")
    assert [q["title"] for q in ST.past()] == [st["title"]] and len(ST.past(True)) == 18 and sum(q["title"] == st["title"] for q in ST.past(True)) == 1 and ST.past(True)[0]["title"] == st["title"]

def test_the_shelf_comes_after_the_first_list_as_it_is_told(asked):
    ST.keep(dict(ST.read(raw()), id="mine"), "", kind="ahead"); assert len(ST.past(True)) == 19 and ST.past(True)[-1]["id"] == "mine" and ST.past() == []

def test_his_idea_whose_film_lies_ready_is_not_ordered_before_or_after_it_is_told():
    assert ST.ideas()[0]["id"] == "three-wishes" and ST.open_idea()["id"] == "one-percent-of-the-sun"
    ST.keep(next(st for st in ST.first_list() if st["id"] == "three-wishes"), "SH1"); assert json.loads(ST.rows()[0]["json"])["idea"] == "three-wishes" and ST.open_idea()["id"] == "one-percent-of-the-sun"

def test_an_idea_without_a_film_is_still_ordered(monkeypatch):
    monkeypatch.setattr(ST, "first_list", lambda: [x for x in SHIPPED() if x["id"] != "three-wishes"]); assert ST.open_idea()["id"] == "three-wishes"
