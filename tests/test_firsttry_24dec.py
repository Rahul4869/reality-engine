"""RIGHT ON THE FIRST TRY (24 Dec 2026; the owner's item 1281; help desk 4's five rows): the pipeline asks before it pays what the desk asked by hand. Fake mode, no keys."""
import copy, json
import pytest
from whatifs import core, costguard as CG, models as M, storyrun as RUN, storyshort as ST
from tests.test_story_write import FAULTS, asked, codes, raw      # noqa: F401 - fixture

@pytest.fixture(autouse=True)
def _on(setting): setting("STORY_SECOND_READER_ON", core.DEFAULTS["STORY_SECOND_READER_ON"][0])

def roles(a): return [x[0] for x in a.log]
def told(n): return raw() | {"why_twice": f"version {n}"}
NOTE = {"jury": [{"leave": [{"beat": 3, "why": "the spoon goes on too long"}]}]}
HOLE = {"nowhere": [{"beat": 6, "what": "a bus driver nobody has seen"}]}


# ------------------------------------------------------------------ 1. the version that is filmed is read by a second reader
def test_a_rewrite_with_a_new_hole_is_found_and_mended_before_a_picture_is_paid(asked):
    asked.say.update(NOTE, story_writer=[told(1), told(2), told(3)], story_reader=[HOLE]); st, notes = ST.write("S1")
    assert roles(asked) == ["story_writer", "jury", "story_writer", "story_reader", "story_writer"] and st["why_twice"] == "version 3" and notes == []
    again = asked.log[4][2]; assert "a bus driver nobody has seen" in again and "version 2" in again and "version 1" not in again and "the spoon goes on too long" not in again      # it mends the rewrite, and only what is new

def test_a_rewrite_without_a_hole_costs_no_further_call(asked):
    asked.say.update(NOTE, story_writer=[told(1), told(2)], story_reader=[{"leave": [{"beat": 2, "why": "slow"}], "same_reaction": [3], "one_change": "a taste"}]); st, notes = ST.write("S1")
    assert roles(asked) == ["story_writer", "jury", "story_writer", "story_reader"] and st["why_twice"] == "version 2" and notes == []      # a matter of taste moves nothing: only what a viewer would not follow

def test_a_third_version_that_is_worse_is_not_filmed_and_the_hole_is_said(asked):
    worse = told(3); FAULTS["no_plant"](worse); FAULTS["hero"](worse); asked.say.update(NOTE, story_writer=[told(1), told(2), worse], story_reader=[HOLE]); st, notes = ST.write("S1")
    assert st["why_twice"] == "version 2" and len(notes) == 1 and "a bus driver nobody has seen" in notes[0]

def test_a_draft_that_needed_no_rewrite_is_not_read_again(asked):
    asked.say["story_reader"] = [HOLE]; ST.write("S1"); assert roles(asked) == ["story_writer", "jury"]

@pytest.mark.parametrize("away", [RuntimeError("down"), "", None])
def test_a_second_reader_that_is_silent_holds_nothing(asked, away):
    asked.say.update(NOTE, story_writer=[told(1), told(2)], story_reader=[away]); st, notes = ST.write("S1"); assert st["why_twice"] == "version 2" and notes == []

def test_the_second_reader_comes_from_another_maker_and_never_sees_what_the_first_one_said(asked):
    chain = lambda role: M.ROUTES[role][0]; assert (chain("jury") in M.CLAUDE_FAMILIES) != (chain("story_reader") in M.CLAUDE_FAMILIES) and chain("story_reader") != chain("story_writer")
    asked.say.update(NOTE, story_writer=[told(1), told(2)]); ST.write("S1"); _r, system, prompt = asked.log[3]; assert "the spoon goes on too long" not in system + prompt and ST._file("CRITIQUE.md").strip() in system and "OPENINGS" not in prompt

def test_its_money_is_in_the_plan_and_it_can_be_switched_off(asked, setting):
    L = {x["key"]: x for x in RUN.lines([])}; assert 0 < L["second_reader"]["inr"] <= 20 and "story_reader" in CG.PRODUCTION
    setting("STORY_SECOND_READER_ON", "FALSE"); assert "second_reader" not in {x["key"] for x in RUN.lines([])}; asked.say.update(NOTE); ST.write("S1"); assert "story_reader" not in roles(asked)


# ------------------------------------------------------------------ 2. the desk's own three questions
def test_the_second_the_better_situation_and_the_last_picture_reach_the_rewrite(asked):
    asked.say["jury"] = [{"cheap": "the sneeze", "swipe_at": {"second": 21, "why": "nothing new since the bus"}, "new_situation": {"beat": 5, "what": "his boss smiles and every phone in the office rings"}, "end": "the cup turns clear in her hand"}]
    ST.write("S1"); system, again = asked.log[1][1], asked.log[2][2]; assert all(f'"{k}"' in system for k in ("swipe_at", "new_situation", "end"))
    assert "second 21" in again and "nothing new since the bus" in again and "beat 5" in again and "every phone in the office rings" in again and "the cup turns clear in her hand" in again

@pytest.mark.parametrize("answer", [{"swipe_at": {"second": 21, "why": "slow"}, "new_situation": {"beat": 5, "what": "x y z"}, "end": "a better one"}, {"swipe_at": 7, "new_situation": "none", "end": ["x"]}, {"swipe_at": {"second": "soon"}, "new_situation": {"beat": 99, "what": "x"}, "end": "none"}])
def test_a_wish_alone_pays_no_rewrite_and_nonsense_breaks_nothing(asked, answer):
    asked.say["jury"] = [answer]; _st, notes = ST.write("S1"); assert roles(asked) == ["story_writer", "jury"] and notes == []


# ------------------------------------------------------------------ 3. what the owner said a film must do (items 1137, 1268, 1296, 1297) and the plan's rhythm
NEW = {"untrue": [{"beat": 4, "line": "Every lie weighs a ton", "what": "his lies lift him"}], "all_well": "from second 20 to second 33 nothing goes wrong", "hero_gone": "he is not seen from second 12 to second 23", "unfelt": [{"beat": 5, "what": "he is wet through and nobody hears or sees that it is cold"}], "one_sense": [{"beat": 6, "what": "with the sound off nobody knows that she lied"}]}

def test_an_untrue_line_a_long_calm_a_lost_hero_and_an_unfelt_body_are_mended_in_the_rewrite(asked):
    asked.say["jury"] = [NEW]; ST.write("S1"); system, again = asked.log[1][1], asked.log[2][2]; assert all(f'"{k}"' in system for k in (*NEW, "dream"))
    assert all(w in again for w in ("Every lie weighs a ton", "his lies lift him", "from second 20 to second 33", "from second 12 to second 23", "hears or sees that it is cold", "with the sound off nobody knows"))

@pytest.mark.parametrize("k, said", [("untrue", "his lies lift him"), ("hero_gone", "from second 12 to second 23")])
def test_an_untrue_line_and_a_lost_hero_are_heavy(asked, k, said):
    asked.say.update(NOTE, story_writer=[told(1), told(2), told(3)], story_reader=[{k: NEW[k]}, {}]); st, notes = ST.write("S1"); assert st["why_twice"] == "version 3" and notes == [] and said in asked.log[4][2]

def test_what_no_body_feels_or_one_sense_misses_is_a_note(asked):
    asked.say.update(NOTE, story_writer=[told(1), told(2)], story_reader=[{k: NEW[k] for k in ("unfelt", "one_sense", "all_well")}]); ST.write("S1"); assert roles(asked) == ["story_writer", "jury", "story_writer", "story_reader"]      # not heavy: no third version is paid

def test_what_a_viewer_pictures_for_himself_is_kept_as_a_note_and_never_pays_a_rewrite(asked):
    asked.say["jury"] = [{"dream": "I stop time and pull my own dog off the road"}]; st, notes = ST.write("S1"); assert roles(asked) == ["story_writer", "jury"] and notes == [] and "pull my own dog off the road" in ST._note(st, notes)
    asked.log.clear(); asked.say["jury"] = [{"dream": ""}]; st, notes = ST.write("S2"); assert roles(asked) == ["story_writer", "jury"] and "nobody dreams on" in ST._note(st, notes)
    asked.log.clear(); asked.say["jury"] = [{}]; st, notes = ST.write("S3"); assert "dream" not in ST._note(st, notes)      # not answered = not said

def test_the_book_tells_the_writer_to_leave_the_viewer_dreaming():
    b = ST.book(); assert "he dreams on: when the film is over the viewer thinks of what HE would do with it" in b.split("## 3. RULES THAT HOLD")[1].split("## 4.")[0]
