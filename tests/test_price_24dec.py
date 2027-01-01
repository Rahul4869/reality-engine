"""A story that costs more than its film may is known before a word of it is spoken (24 Dec 2026, a practice life: Rs 86 to 96 a try for words and voice, again and again). Offline only."""
import copy
import pytest
import time_machine
from whatifs import costguard as CG, governor as G, storyrun as STR, storyshort as ST
from whatifs.storyshort import first_list as SHIPPED
ON = ("STORY_ON", "STORY_VIEW_ON", "STORY_DRAW_ON", "STORY_UGLY_ON", "STORY_RETELL_ON", "STORY_MARKS_ON", "STORY_SECOND_WORDS_ON", "STORY_SECOND_READER_ON", "STORY_HOLD_HEAVY_ON", "STORY_FRAMES_ON")

@pytest.fixture
def shipped(setting):
    for k in ON: setting(k, "TRUE")
    setting("STORY_FILM_MAX_INR", "450"); setting("FREE_MOTION_ON", "FALSE")

def _dear(st):
    """The same story with every shot a picture and a clip of its own."""
    for x in (x for b in st["beats"] for x in b["shots"]): x.update(hero=True); [x.pop(k, None) for k in ("take", "same", "near", "flip", "layers")]
    return st

def test_the_sum_is_the_one_the_run_makes(shipped):
    have = 450 - G.TRIAL_END_INR - G.TRIAL_ORDER_INR - G._after_inr() - sum(x["inr"] for x in STR.lines([]) if x["key"] in STR.BEFORE)
    for p, c in ((8, 7), (9, 7), (8, 8), (12, 5)):
        shots = [{"src": "picture" if i < p else "", "type": "clip" if i < c else "still", "i": i, "start": i * 4, "end": i * 4 + 4} for i in range(max(p, c))]
        need = sum(x["inr"] for x in CG.lines("short", fmt=STR.FORM, shots=shots, seconds=45.0) if x["stage"] == "visuals")
        assert STR.dear(p, c) == pytest.approx(max(0.0, need - have), abs=0.02), (p, c)

@pytest.mark.parametrize("day", ["2026-12-31T08:00:00Z", "2027-01-01T08:00:00Z"])      # the full size costs more than a film may, in January (Google's prices step) and since the looks are counted right in December too (storyrun.LOOK_TOK, measured on 1 Jan 2027: a look had been counted at a third of its price); what the writer is told still fits
def test_the_size_rule_itself_fits_and_what_is_told_to_the_writer_does_too(shipped, day):
    with time_machine.travel(day, tick=True):
        assert STR.dear(ST.PICTURES, ST.most_clips()) > 0 and STR.dear(*ST.planned()) == 0 and STR.dear(16, 12) > 50

def test_a_story_past_its_film_s_money_is_told_so_and_held(shipped):
    st = _dear(copy.deepcopy(SHIPPED()[1])); say = [t for c, t in ST.faults(st) if c == "price"]
    assert len(say) == 1 and "is not filmed" in say[0] and ST.broken(ST.faults(st))

def test_no_ceiling_no_price(setting):
    setting("STORY_FILM_MAX_INR", "0"); assert STR.dear(40, 40) == 0 and not [1 for c, _t in ST.faults(_dear(copy.deepcopy(SHIPPED()[1]))) if c == "price"]

def test_none_of_our_own_is_too_dear_its_writing_is_paid_already(shipped):
    assert [st["id"] for st in SHIPPED() if [1 for c, _t in ST.faults(st) if c == "price"]] == ["shoes"]      # its 10 pictures and 9 clips are past the ceiling since storyrun.LOOK_TOK, measured on 1 Jan 2027: a look had been counted at a third of its price: it is told so and not begun; all the others fit

def test_a_shelf_story_with_paid_pictures_is_finished_though_prices_rose(shipped):
    st = dict(_dear(copy.deepcopy(SHIPPED()[1])), id="SHA20261224"); assert ST._late(st, [])      # nothing of it is paid: it stays on the shelf
    ST.store().append(ST.TAB, [{"ts": "2026-12-24T06:00:00Z", "kind": "paid", "id": "SHA20261224|paid", "short_id": "SH202612240600", "json": "{}"}]); assert not ST._late(st, [])      # what is still missing is asked by the run itself, which knows what is paid
