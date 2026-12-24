"""The writer's part of the ask trial (storycold.asked): the line is kept with the story, asked for only in a film of the trial, and films 2 and 4 of the first list have theirs."""
import copy
import pytest
from whatifs import storycold as COLD, storyshort as ST
from whatifs.storyshort import first_list      # as it ships: tests/conftest.py gives the older tests an older list
from tests.test_follow1_question import RAW

LINE = {"beat": 6, "say": "Subscribe, or the sock goes too.", "tone": "amused"}

@pytest.mark.parametrize("v, kept", [(LINE, True), (dict(LINE, say="Subscribe to our channel for many more films"), False), (dict(LINE, beat="x"), False), ("Subscribe.", False), (None, False)])
def test_the_story_keeps_a_short_line_and_nothing_else(v, kept): st = ST.read(dict(copy.deepcopy(RAW), ask_line=v)); assert st.get("ask_line") == (LINE if kept else None) and ST.read(copy.deepcopy(st)).get("ask_line") == st.get("ask_line")

def test_the_writer_is_asked_for_it_in_a_film_of_the_trial_only(monkeypatch):
    assert "ONE ASK" not in ST.ask_words() and '"ask_line"' in ST.form(); monkeypatch.setattr(COLD, "ask", lambda slate="": "TRUE"); assert COLD.ASK_SAY in ST.ask_words()

@pytest.mark.parametrize("n", [2, 4])
def test_the_second_and_the_fourth_film_of_the_first_list_have_a_line_that_fits(n, monkeypatch):
    st = first_list()[n - 1]; monkeypatch.setattr(COLD, "ask", lambda slate="": "TRUE"); a, said = COLD.asked(st, "x"); lines = [l["say"] for l in ST.spoken(said)]
    assert a == "TRUE" and lines.count(st["ask_line"]["say"]) == 1 and lines[-1] != st["ask_line"]["say"] and ST.NO_ASK.search(st["ask_line"]["say"]) and not ST.NO_ASK.search(ST.text(st)) and COLD.asked(said, "x")[1] == said
