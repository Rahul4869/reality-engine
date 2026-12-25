"""24 Dec 2026: a film our own director made is never held by our own rules, nor covered with notes. FLOAT (one room and the roof, 36 s, six voices, first cut at 1.0 s, one clip) and STOP TIME (37 s, two clips) as they were directed by hand;
beside them every story of our own list that says it was directed. This test stays for ever. Fake mode, no keys."""
import json, os

import pytest

from whatifs import storyshort as ST
from whatifs.storyshort import first_list as SHIPPED      # as they ship (tests/conftest.py)
from tests import two_films as TWO
from tests.test_story_write import raw

FILMS = {"float": TWO.float_, "stop-time": TWO.stop_time}

@pytest.mark.parametrize("n, sec, clips", [("float", 36.0, 1), ("stop-time", 37.0, 2)])
def test_a_directed_film_is_never_held_and_has_three_notes_at_the_most(n, sec, clips):
    st = ST.read(FILMS[n]()); found = ST.faults(st); assert abs(ST.seconds(st) - sec) < 0.2 and len(ST.shots(st)) == 17 and len(ST.pictures(st)) == 8 and len(ST.filmed(st)) == clips
    assert ST.broken(found) == [], found
    assert len(found) <= 3, found

def test_every_story_of_ours_that_was_directed_keeps_that():
    for st in SHIPPED():
        if st.get("directed"): found = ST.faults(st); assert ST.broken(found) == [] and len(found) <= 3, (st["id"], found)

def test_a_plant_may_pay_off_anywhere_after_the_turn_and_one_that_never_does_is_a_note():
    r = TWO.float_(); st = ST.read(r); assert st["plant"]["pays"] == 6 < len(st["beats"]) - 1 and "no_plant" not in [c for c, _s in ST.faults(st)]      # the father's slippers: seen in beat 1, understood in beat 6 of 9
    r["plant"] = dict(r["plant"], what="the red balloon"); f = ST.faults(ST.read(r)); assert "no_plant" in [c for c, _s in f] and ST.broken(f) == []
    r = TWO.float_(); r["plant"] = dict(r["plant"], what="the orange sock"); r["mood"] = dict(r["mood"], second="TENDER", turn_beat=9); assert "no_plant" in [c for c, _s in ST.faults(ST.read(r))]      # seen before the turn alone: it pays nothing

@pytest.mark.parametrize("camera, way", [("locked, close", 1.0), ("from the front, the camera holds", 1.0), ("low, looking up at him, it does not move", 1.0), ("from above, still", 1.05), ("close, from the front", 1.13), ("locked, then a slow push in", 1.13)])
def test_a_locked_camera_does_not_push_in(camera, way):
    from whatifs import storytake as TK
    a, b = TK.moves(camera, {"at": [0.4, 0.6], "zoom": 1.2}, 1.5); assert b["zoom"] == pytest.approx(1.2 * way, abs=1e-3) and a["zoom"] == 1.2 and a["at"] == [0.4, 0.6] and b["at"][0] == 0.4; crown = 0.6 - 0.5 / 1.2 + 0.013; assert b["at"][1] <= 0.6 and b["at"][1] - 0.5 / b["zoom"] <= crown      # it goes nearer to the upper part: a crown a finger under the edge stays in the picture

def test_the_writer_knows_the_word_and_no_move_is_not_kept_as_a_move():
    said = lambda camera: ST.move_of({"camera": camera, "figures": ["YOU"], "hero": False}); assert "(locked = no move at all)" in ST.form()
    assert said("low, it does not move") == "" and said("low, a slow push in") == "a slow push in" and said("close, it moves in") == "it moves in"

def test_one_room_is_right_when_the_trouble_grows_at_every_step():
    st = ST.read(TWO.float_()); assert "one_room" not in [c for c, _s in ST.faults(st)] and len({x["place"] for x in ST.shots(st)}) == 2
    r = raw(); spot = r["places"][0]["id"]
    for b in r["beats"]:
        b["place"] = spot; b["figures"] = r["beats"][0]["figures"]
        for x in b["shots"]: x.pop("place", None); x.pop("figures", None)
    f = ST.faults(ST.read(r)); assert "one_room" in [c for c, _s in f] and not any("one place" in say for say in ST.broken(f))

def test_the_form_says_the_same_as_the_check():
    f = " ".join(ST.form().split()); assert (ST.SPEAKERS, ST.FIGURES, ST.BEAT_S) == (6, 6, (1.2, 9.0)) and "six voices with the narrator at the most" in f and "at most two short lines" in f and "a cut after one second is right when the next shot goes on with the same deed" in f and "the trouble grows at every step" in f
    assert "at its table" in ST.JUDGE

def test_what_code_moves_in_layers_stands_not_still_and_needs_no_clip(monkeypatch):
    st = ST.read(TWO.float_()); x = ST.shots(st)[15]; x["seconds"] = 5.5; assert "frozen" in [c for c, _s in ST.faults(st)]
    x["layers"] = {"pieces": [], "ground": ""}; assert "frozen" not in [c for c, _s in ST.faults(st)] and 16 not in ST.filmed(st)

def test_who_sits_at_the_table_in_the_first_picture_does_not_come_out_of_nowhere():
    r = TWO.float_(); r["beats"][0]["shots"][0]["figures"] = ["YOU"]; r["beats"][0]["figures"] = ["YOU"]; r["beats"][0]["shots"][1]["figures"] = ["YOU"]; st = ST.read(r); assert "nowhere" not in [c for c, _s in ST.faults(st)]
    r["beats"][0]["shots"][0]["start"] = r["beats"][0]["shots"][0]["start"].replace("the whole family round the table", "a table"); assert "nowhere" in [c for c, _s in ST.faults(ST.read(r))]
