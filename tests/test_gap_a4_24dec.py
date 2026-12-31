"""GAP A, row 4 (24 Dec 2026): the writer is asked for the cover, for the words of the first frame and for a second, plainer title, in the words the road reads them in. Fake mode, no keys."""
import json, re
import pytest
from whatifs import storycold as COLD, storyrun as STR, storyshort as ST
from tests.test_story_write import RAW, asked, raw      # noqa: F401 - a fixture

THREE = {"other_title": "What If Your Lies Had A Taste?", "first_frame": "SHE TASTES EVERY LIE", "thumb": {"shot": 1, "words": "TWO LIES"}}


@pytest.mark.parametrize("k", list(THREE))
def test_the_form_asks_for_each_and_the_road_keeps_it(k):
    assert f'"{k}": ' in ST.FORM and "@@" not in ST.form(); st = ST.read(raw() | THREE); assert st[k] == THREE[k]

def test_what_the_form_promises_is_what_the_road_reads():
    f = " ".join(ST.form().split()); assert f"at most {STR.TOPIC_MOST} words" in f.split('"first_frame": ')[1][:200] and f"at most {COLD.TITLE_MOST} letters" in f.split('"other_title": ')[1][:200]
    a = f.split('"thumb": ')[1][:500]; assert '"shot": <' in a and '"words": ' in a and "counted through the whole film from 1" in a
    st = ST.read(raw() | THREE); assert STR.topic_line(st) == THREE["first_frame"] and STR.cover_of(st) == (ST.base(st, 1), "TWO LIES") and COLD._other_title(st, st["title"]) == THREE["other_title"]

def test_the_rule_for_a_cover_stands_in_one_line():
    a = ST.form().split('"thumb": ')[1].split("\n")[0]; assert "one number or two words" in a and "IN the scene" in a and "never a sentence, never the title" in a

def test_a_new_story_brings_them_through_its_rewrite(asked):
    asked.say.update(jury=[{"leave": [{"beat": 3, "why": "slow"}]}], story_writer=[raw() | THREE]); st, _notes = ST.write("S1"); draft = asked.log[2][2]
    assert all(st[k] == v for k, v in THREE.items()) and all(json.dumps(v, separators=(",", ":")) in draft for v in THREE.values())
