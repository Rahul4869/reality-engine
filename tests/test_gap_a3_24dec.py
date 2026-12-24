"""GAP A, row 3 (24 Dec 2026): a story in which a reader still finds, after the second mend, what a viewer does not forgive is not filmed: it is held and the next one is taken. Since the owner's items 1312 and 1313 (RULES_CHECK_FILMS, rows 3, 18, 20) that is only what is not safe; the five of the first ruling are notes. Fake mode, no keys."""
import json
import pytest
from whatifs import core, storyshort as ST
from whatifs.storyshort import first_list as SHIPPED
from tests.test_story_write import FAULTS, asked, raw      # noqa: F401 - a fixture

@pytest.fixture(autouse=True)
def _on(setting, monkeypatch): setting("STORY_SECOND_READER_ON", "TRUE"); monkeypatch.setattr(ST, "HITS_LEAST", 5)      # the made-up story of the tests has five sounds: nothing in it is to be mended by itself

def roles(a): return [x[0] for x in a.log]
def told(n): return raw() | {"why_twice": f"version {n}"}
NOTE = {"jury": [{"leave": [{"beat": 3, "why": "the spoon goes on too long"}]}]}
HEAVY = {"unsafe": "he jumps from a roof to try it"}
TASTE = {"made_up": [{"beat": 6, "what": "the power suddenly works on cars"}], "untrue": [{"beat": 4, "line": "Every lie weighs a ton", "what": "his lies lift him"}], "no_one_question": "five sketches in a row", "last_line": "it speaks of the weather", "cheap": "it laughs at her age"}
THREE = lambda: [told(1), told(2), told(3)]

@pytest.mark.parametrize("k", list(TASTE))
def test_a_matter_of_taste_is_a_note_and_never_a_hold(asked, k):
    asked.say.update(NOTE, story_writer=THREE(), story_reader=[{k: TASTE[k]}]); st, _n = ST.write("S1"); assert st["title"] and roles(asked).count("story_reader") == 1 and set(ST.HOLD_HEAVY) == {"unsafe"}


@pytest.mark.parametrize("k", list(HEAVY))
def test_what_is_still_there_after_the_second_mend_is_not_filmed(asked, k):
    asked.say.update(NOTE, story_writer=THREE(), story_reader=[{k: HEAVY[k]}])
    with pytest.raises(ST.Held) as e: ST.write("S1")
    assert roles(asked) == ["story_writer", "jury", "story_writer", "story_reader", "story_writer", "story_reader"] and ST.HOLD_HEAVY[k] in str(e.value)      # the last version is read too
    assert not any(w in str(e.value) for w in ("jumps", "roof"))      # the job's log is public and the story is not out

@pytest.mark.parametrize("k", list(HEAVY))
def test_what_the_second_mend_took_away_holds_nothing(asked, k):
    asked.say.update(NOTE, story_writer=THREE(), story_reader=[{k: HEAVY[k]}, {}]); st, notes = ST.write("S1"); assert st["why_twice"] == "version 3" and notes == []

def test_a_second_mend_that_made_it_worse_is_not_filmed_and_neither_is_what_it_should_have_mended(asked):
    worse = told(3); FAULTS["no_plant"](worse); FAULTS["hero"](worse); asked.say.update(NOTE, story_writer=[told(1), told(2), worse], story_reader=[HEAVY])
    with pytest.raises(ST.Held): ST.write("S1")

def test_a_draft_whose_rewrite_was_worse_is_held_when_its_own_judge_named_one(asked):
    worse = told(2); FAULTS["no_plant"](worse); FAULTS["hero"](worse); asked.say.update(jury=[HEAVY], story_writer=[told(1), worse])
    with pytest.raises(ST.Held): ST.write("S1")
    asked.say.update(NOTE, story_writer=[told(1), worse]); st, notes = ST.write("S2"); assert st["why_twice"] == "version 1" and notes      # a matter of taste is still a note

def test_every_other_note_and_a_silent_reader_hold_nothing_and_cost_no_further_call(asked):
    asked.say.update(NOTE, story_writer=THREE(), story_reader=[{"nowhere": [{"beat": 6, "what": "a bus driver"}]}]); st, _n = ST.write("S1"); assert roles(asked).count("story_reader") == 1 and st["why_twice"] == "version 3"
    asked.say.update(NOTE, story_writer=THREE(), story_reader=[HEAVY, RuntimeError("down")]); assert ST.write("S2")[0]["why_twice"] == "version 3"

def test_the_cell_switches_it(asked, setting):
    assert core.DEFAULTS["STORY_HOLD_HEAVY_ON"][0] == "TRUE"; setting("STORY_HOLD_HEAVY_ON", "FALSE")
    asked.say.update(NOTE, story_writer=THREE(), story_reader=[HEAVY]); st, notes = ST.write("S1"); assert st["why_twice"] == "version 3" and notes == [] and roles(asked).count("story_reader") == 1

def test_the_film_job_takes_the_next_story_that_lies_ready(asked, monkeypatch):
    monkeypatch.setattr(ST, "wish", lambda now=None: {"id": "owner|1", "wish": "a day without gravity"})      # a topic he sent is written before the ready ones are told
    asked.say.update(NOTE, story_writer=THREE(), story_reader=[HEAVY]); got = ST.story("SH1")
    assert got["title"] == ST.first_list()[0]["title"] and [r["short_id"] for r in ST.rows()] == ["SH1"] and "idea" not in got["story"] and any("not filmed" in n for n in got["story_notes"])
    assert [r["id"] for r in ST.rows("idea")] == ["owner|1"]      # the held one is counted as every story that could not be written
    monkeypatch.setattr(ST, "first_list", lambda: []); asked.say.update(NOTE, story_writer=THREE())
    with pytest.raises(ST.Held): ST.story("SH2")

def test_a_winners_next_film_is_never_swapped_for_another_story(asked):
    asked.say.update(NOTE, story_writer=THREE(), story_reader=[HEAVY])
    with pytest.raises(ST.Held): ST.story("SH1", {"after": "OLD1", "title": "What If Rain Fell Upwards?"})

def test_the_judge_asks_so_what_and_whether_the_film_gives_more_than_its_title(asked):
    assert '"so_what": ' in ST.JUDGE and "so what?" in ST.JUDGE and '"no_more": ' in ST.JUDGE and "more than the title" in ST.JUDGE
    asked.say.update(jury=[{"so_what": "nobody ever wished for that", "no_more": "a man who floats, no more"}]); ST.write("S1"); again = asked.log[2][2]; assert "nobody ever wished for that" in again and "a man who floats, no more" in again
    asked.log.clear(); asked.say.update(jury=[{"so_what": "", "no_more": "none"}]); ST.write("S2"); assert roles(asked) == ["story_writer", "jury"]

def test_none_of_our_own_eighteen_is_held(monkeypatch):
    monkeypatch.setattr(ST, "first_list", SHIPPED); ours = SHIPPED(); assert len(ours) == 18 and [st["id"] for st in ours if ST.broken(ST.faults(st))] == []
