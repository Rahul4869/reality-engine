"""RIGHT ON THE FIRST TRY, row 3 (24 Dec 2026; the owner's item 1281): a picture that no maker draws right at the first try is turned into a simpler one that tells the same, before it is paid. Fake mode, no keys."""
import copy
import pytest
from whatifs import core, costguard as CG, models as M, storyrun as RUN, storyshort as ST
from whatifs.storyshort import first_list      # as it ships (tests/conftest.py)
from tests.test_story_write import asked, raw      # noqa: F401 - fixture

@pytest.fixture(autouse=True)
def _on(setting): setting("STORY_DRAW_ON", core.DEFAULTS["STORY_DRAW_ON"][0])

def roles(a): return [x[0] for x in a.log]
def with_start(say, shot=5):
    r = raw(); k = 0
    for b in r["beats"]:
        for x in b["shots"]:
            k += 1
            if k == shot: x["start"] = say
    return r
HAD = ST.shots(ST.read(raw()))[4]["start"] + " "      # what the story leans on stays in the picture
COUNTED = HAD + "A school yard in the sun: exactly twenty children stand in a row, counted, and the young man in the MOSS-GREEN cardigan points at the last one."
SIMPLE = HAD + "A school yard in the sun: a long row of children runs out of the picture, the first ones near, and the young man in the MOSS-GREEN cardigan points at the last one."

@pytest.mark.parametrize("say, why", [
    (COUNTED, "count"), ("Seven red balloons hang under the ceiling.", "count"), ("On the wall stands a sign that says \"Closed\".", "writing"), ("She holds a page with small writing up to us.", "writing"),
    ("He looks at himself in the mirror over the sink.", "mirror"), ("Her fingers push a thread through the eye of a needle.", "thin"), ("A crowd behind the glass, every face with its mouth open.", "crowd")])
def test_code_names_what_is_seldom_right_at_the_first_try(say, why):
    from whatifs import storydraw as D
    assert [w for _k, w, _x in D.hard(ST.read(with_start(say)))] == [why]

@pytest.mark.parametrize("say", ["At eleven o'clock at night four people sit at a long table, both his hands on it.", "He is fifty feet tall and stands behind the houses.", "A man of seventy years reads a book on a bench.", "Hundreds of tiny lights far below him.", "A blue pen lies in his hand."])
def test_code_leaves_alone_what_can_be_drawn(say):
    from whatifs import storydraw as D
    assert D.hard(ST.read(with_start(say))) == []

def test_twenty_children_in_a_row_counted_are_refused_and_rewritten_before_a_picture_is_paid(asked):
    asked.say.update(story_writer=[with_start(COUNTED)], jury=[{}], story_draw=[{"shots": [{"shot": 5, "why": "count", "start": SIMPLE, "end": "He has turned to us."}]}])
    st, notes = ST.write("S1"); assert roles(asked)[-1] == "story_draw" and roles(asked).count("story_writer") == 1 and notes == []
    assert ST.shots(st)[4]["start"] == SIMPLE and ST.shots(st)[4]["end"] == "He has turned to us." and st["simpler"] == {"hard": 1, "kept": 1}
    prompt = asked.log[-1][2]; assert "twenty children" in prompt and "SHOT 5" in prompt

def test_shoes_passes_untouched():
    from whatifs import storydraw as D
    shoes = next(x for x in first_list() if x["id"] == "shoes"); was = copy.deepcopy(shoes); assert D.hard(shoes) == []
    assert D.simpler(shoes, "S1")["beats"] == was["beats"]

@pytest.mark.parametrize("bad", [
    {"shot": 5, "start": COUNTED, "end": "x"},                                                   # as hard as before
    {"shot": 5, "start": SIMPLE.replace("MOSS-GREEN ", ""), "end": "x"},                         # it lost what the man always wears
    {"shot": 5, "start": "A dog sleeps under a red bench by the sea.", "end": "x"},              # another picture
    {"shot": 99, "start": SIMPLE, "end": "x"}, {"shot": 5, "start": SIMPLE + " x" * 300, "end": "x"}, {"shot": "three"}])
def test_a_rewrite_that_is_no_simpler_or_another_picture_is_not_taken_and_it_is_said(asked, bad):
    asked.say.update(story_writer=[with_start(COUNTED)], jury=[{}], story_draw=[{"shots": [bad]}]); st, notes = ST.write("S1")
    assert ST.shots(st)[4]["start"] == COUNTED and len(notes) == 1 and "shot 5" in notes[0] and "twenty" in notes[0]

def test_no_answer_holds_nothing_and_the_switch_is_one(asked, setting):
    asked.say.update(story_writer=[with_start(COUNTED), with_start(COUNTED)], jury=[{}, {}], story_draw=[RuntimeError("down")]); st, notes = ST.write("S1"); assert ST.shots(st)[4]["start"] == COUNTED and len(notes) == 1
    setting("STORY_DRAW_ON", "FALSE"); n = len(asked.log); ST.write("S2"); assert "story_draw" not in roles(asked)[n:]

def test_a_rewrite_that_is_paid_anyway_hears_it_too_and_the_writer_is_told_beforehand(asked):
    asked.say.update(story_writer=[with_start(COUNTED), raw()], jury=[{"leave": [{"beat": 3, "why": "the spoon goes on too long"}]}], story_draw=[{"shots": []}]); ST.write("S1")
    second = [x for x in asked.log if x[0] == "story_writer"][1][2]; assert "shot 5" in second.split("Mend exactly this")[1] and "twenty children" in second.split("Mend exactly this")[1]
    assert "more than four things that are counted" in ST.form()

def test_its_price_stands_in_the_films_own_lines():
    assert M.ROUTES["story_draw"] == ("sonnet", "judge") and "story_draw" in CG.PRODUCTION and core.DEFAULTS["STORY_DRAW_ON"][0] == "TRUE"
    L = {x["key"]: x for x in RUN.lines([])}; assert 0 < L["story_draw"]["inr"] <= 4
