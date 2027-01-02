"""WHAT SHIPS IS WHAT WE WANT (help desk 4, 24 Dec 2026): stories on, the second title on, one bought set of makers a film. The rehearsal, the demo, the sweep and the simulator's
older lives walk the older road BY NAME; a story life starts on his Sheet as it is, with nothing helped along. Fake mode, no keys."""
import inspect
import pytest
from whatifs import core, manage as MG
from tools import demo as DM, livesim as L, rehearsal as RH, sweep as SW

SHIPS = {"STORY_ON": "TRUE", "STORY_NEW_TITLE_ON": "TRUE", "FREE_MOTION_ON": "FALSE", "MAKER_LINE_ON": "FALSE", "PROGRAM_UPLOADS_ON": "EARNED"}      # the last: 2 Jan 2027, a person puts films up until drafts and then the program are earned (AG8); the older road uploads by program

def test_the_older_road_has_one_name_and_is_the_other_side_of_what_ships():
    assert set(RH.OLD_ROAD) == set(SHIPS) and all(core.DEFAULTS[k][0] == v != RH.OLD_ROAD[k] for k, v in SHIPS.items())

def test_the_demo_the_sweep_and_the_rehearsal_walk_the_older_road_by_name():
    for k, v in SHIPS.items(): core.set_setting(k, v)
    DM.own_sheet(); assert {k: core.S(k) for k in SHIPS} == RH.OLD_ROAD
    assert RH.OLD_ROAD.items() <= SW.TEST_SETTINGS.items() and "OLD_ROAD.items()" in inspect.getsource(RH.run)

def test_the_older_lives_name_their_road_and_a_story_life_gets_what_ships():
    for n, x in L.LIVES.items():
        cells = L.cells_of(x)
        if x.get("story"): assert not {k for k in SHIPS if k in cells} - ({"FREE_MOTION_ON"} if x.get("machine") else set()), n
        else: assert RH.OLD_ROAD.items() <= cells.items(), n

def test_a_cell_given_by_hand_wins(): assert L.cells_of({"cells": {"STORY_ON": "TRUE", "X": "1"}}) == dict(RH.OLD_ROAD, STORY_ON="TRUE", X="1")

@pytest.mark.parametrize("story", ["TRUE", "FALSE"])
def test_a_story_life_begins_without_the_word_he_has_not_given(monkeypatch, story):
    """SCENE_FELT_OK is his alone and stands on FALSE on his Sheet: a story asks for it nowhere, so its life must run without it."""
    from whatifs import caretaker as CT
    monkeypatch.setattr(CT, "_policy_answer", lambda *a, **k: "ok"); core.set_setting("SCENE_FELT_OK", "FALSE"); core.set_setting("STORY_ON", story); L.resume()
    assert core.S("SCENE_FELT_OK", bool) is (story == "FALSE")

def test_the_story_road_has_a_life_with_every_trouble():
    x = L.LIVES["i"]; assert x["story"] and x["troubles"] is L.TROUBLES and x["short_min"] == L.LIVES["g"]["short_min"]
