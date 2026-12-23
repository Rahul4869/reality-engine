"""STAGE 1, row 1 (24 Dec 2026): what films 2 to 6 need that no story had before: two titles, other clothes than on the sheet, two people with a bubble each, and the set's own row. The fresh title is the film's title; the plain one is its "other_title": the first one tried when nobody was shown the film, and the small line in the picture when the title is too long for it."""
import copy
import pytest
from PIL import Image
from whatifs import core, storycold as COLD, storypics as SP, storyrun as STR, storyshort as ST
from tests.test_follow1_title import NOW, RAW, film, yt      # noqa: F401 - fixture
from tests.test_story_pics import eye      # noqa: F401 - fixture
from tests.test_story_write import raw

PLAIN = "What If Every Lie Tasted Like Soap?"      # RAW's film: "grandmother" and "lie" are its topic words

def test_the_other_title_is_kept_as_one_short_line_and_is_empty_when_there_is_none():
    said = lambda v: ST.read(dict(raw(), other_title=v))["other_title"]
    assert said("  What If You\n Could Read  Minds? ") == "What If You Could Read Minds?" and len(said("word " * 60)) <= 100 and said(7) == said(None) == said(["x"]) == "" and ST.read(raw())["other_title"] == ""
    assert ST.faults(ST.read(dict(raw(), other_title=PLAIN))) == ST.faults(ST.read(raw()))      # it is never a reason to refuse

def test_a_film_nobody_was_shown_gets_its_other_title_first(yt):
    film(other_title=PLAIN); assert COLD.new_title(NOW) == PLAIN and yt.sent == [("ytSH1", PLAIN)] and core.store().rows("Specials")[0]["title"] == PLAIN

@pytest.mark.parametrize("other", ["", RAW["title"], "What If The Weather Was Bad All Day?", "What If Every Single Lie That Anybody Ever Told You Tasted Like Soap In Your Mouth?"])
def test_the_rules_of_a_new_title_hold_for_it_too_and_then_the_storys_own_lines_are_tried(yt, other):      # none, the one that stands there, one that names no topic word, one of more than 60 letters
    film(other_title=other); t = COLD.new_title(NOW); assert t and t != other and t in [o["say"].rstrip(".") for o in RAW["openings"]] + [RAW["own_question"]]

LONG = "What If You Read Her Mind And Saw Another Man At The Cafe?"
@pytest.mark.parametrize("title, other, words, line", [
    ("What If You Could Stop Time?", "What If Clocks Stood Still?", ["stop time", "clocks"], "What If You Could Stop Time?"),                 # the title whole
    (LONG, "What If You Could Read Minds?", ["read minds", "read her mind"], "What If You Could Read Minds?"),                                # else the other one whole
    ("What If You Were Boss And Swapped The Stairs For A Slide?", "What If Your Boss Had To Work For You?", ["boss", "work"], "Your Boss Had To Work For You?"),      # else a cut of the other one
    (LONG, "What If Everybody You Met Today Had A Bubble Over His Head?", ["read her mind", "another man"], ""),                               # the other one names no topic word: it is no line; and no cut of the title fits
    ("What If You Could Hear Every Thing Your Mother Thinks?", "", ["hear", "thinks"], "You Could Hear Every Thing Your Mother Thinks?"),      # no other one: as before
    ("What If You Could Hear Every Thing Your Mother Thinks?", "What If Old Cats Hear Every Single Thing A Mouse Thinks?", ["hear", "thinks", "cats"], "You Could Hear Every Thing Your Mother Thinks?")])      # the only cut of the other one that fits has lost its cats: then the title's cut
def test_the_small_line_is_a_title_whole_before_it_is_a_cut_of_one(title, other, words, line):
    st = dict(ST.read(copy.deepcopy(RAW)), title=title, other_title=other, topic_words=words); assert STR.topic_line(st) == line
    if not other: st.pop("other_title"); assert STR.topic_line(st) == line      # a story kept before today has no such field


# ------------------------------------------------------------------ the pictures and the set's row
def one_with(**more): r = raw(); r["beats"][0]["shots"][0].update(more); return ST.read(r)

def test_other_clothes_than_on_the_sheet_are_drawn_and_are_no_fault(eye, tmp_path):
    k = next(k for k, x in enumerate(ST.shots(ST.read(raw())), 1) if len(x["figures"]) == 1); st = ST.read(raw()); ST.shots(st)[k - 1]["wears"] = "yellow pyjamas with small ducks"
    for short in (False, True): w = SP.picture_words(st, k, short=short); assert "in other clothes than there: yellow pyjamas with small ducks" in w and "same clothes" not in w and "same face, same hair" in w
    p = str(tmp_path / "a.png"); Image.new("RGB", (9, 16)).save(p); SP.look(p, st, k, p, "SHST"); assert "yellow pyjamas with small ducks" in eye.asked[-1][0] and "that is right" in eye.asked[-1][0]
    assert ST.shots(one_with(wears="a hat"))[0]["wears"] == "a hat" and "wears" not in ST.shots(one_with())[0] and '"wears"' in ST.form()

def test_two_people_may_each_have_a_bubble():
    two, st = "TWO bubbles: in hers he has a crown, in his she has one", one_with(bubble="a kitten"); w = SP.picture_words(st, 1); assert "Inside ONE large thought bubble: a kitten." in w
    w = SP.picture_words(one_with(bubble=two), 1); assert two + "." in w and "ONE large thought bubble" not in w

def test_the_sets_own_row_is_written_once_with_its_first_story():
    st = dict(ST.read(raw()), set="set-one"); assert ST.rows("set") == []; ST.keep(st, "SHA"); ST.keep(st, "SHB"); r = ST.rows("set"); assert [(x["id"], str(x["short_id"] or "")) for x in r] == [("set-one", "")] and ST.set_waits("SHA") and ST.set_waits("SHB") and len(ST.rows()) == 2
    ST.keep({k: v for k, v in st.items() if k != "set"}, "SHC"); assert len(ST.rows("set")) == 1 and not ST.set_waits("SHC")
