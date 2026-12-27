"""24 Dec 2026, what was still open in the writer's and the years' part. Fake mode, no keys, no network."""
import pytest
from whatifs import core, hdgate as HG, launch as LA, publicdoor as DOOR, release as REL, storyshort as ST
from tests.test_follow2_gap import _clean, _long, _up      # noqa: F401 - fixture
from tests.test_v12_release import H, NOW, _row, _short

def _story(sid): core.store().update("Specials", "id", sid, {"slate": f"{ST.MARK}{sid.lower()}"})

# ------------------------------------------------------------------ one film a day, after a rest too (help desk 4: "ONE film a day at most, evenly over the month")
def test_stories_that_waited_go_out_one_a_day_and_no_faster(monkeypatch, setting):
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: False); ids = ["SHDAY1", "SHDAY2", "SHDAY3"]
    for sid, p in zip(ids, ("What if the Moon left tonight?", "What if rain fell upward?", "What if the wind stopped?")): _short(monkeypatch, setting, sid, premise=p); _story(sid)
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True); out = lambda: [s for s in ids if _row(s)["yt_id"]]; seen = []
    for k in range(1, 49): REL.settle(NOW + k * H); seen.append(len(out()))
    assert seen[0] == 1 and seen[18] == 1 and seen[22] == 2 and seen[38] == 2 and seen[47] == 3, seen
    assert not [r for r in core.store().rows("Owner_Actions") if "a day" in str(r.get("text"))]      # no card, no line

@pytest.mark.parametrize("hours, waits", [(0, True), (19, True), (20, False), (40, False)])
def test_a_story_waits_for_the_next_day_of_another_short(monkeypatch, setting, hours, waits):
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: False); _short(monkeypatch, setting, "SHDAY4"); _story("SHDAY4"); _up("SHX", hours); assert REL._same_day("SHDAY4", NOW) is waits

def test_a_long_video_and_a_short_of_another_kind_keep_the_hours_between_films_alone(monkeypatch, setting):
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: False); _short(monkeypatch, setting, "SHDAY5"); _long("SCHEDULED", 6); _story("SHDAY5"); assert REL._same_day("SHDAY5", NOW) is False      # the long video of a set and its day's Short
    core.store().update("Specials", "id", "SHDAY5", {"slate": ""}); _up("SHX", 6); assert REL._same_day("SHDAY5", NOW) is False

# ------------------------------------------------------------------ row 51: a story the pipeline invents can have any everyday sound
# heard twice by a blind ear and taken for something else both times (24 Dec 2026): the file stays, its line is gone, so no writer is offered it
STRUCK = tuple("balloon_pop bird_wings bite_apple blender boat box_open brush_teeth building_site burp car_start cash_register cat_purr cave chalk church clock_strike coin_spin coins crow dog_howl door_handle drawer drill drip_cave egg_crack elephant farm fire_whoosh forest fridge_open frog hair_dryer harbour hen hiccup horse_walk ice_crack knife_sharpen lake_night match meadow mosquito mouse oven_door owl pan_hit pig popcorn radio_static rain_street rain_window razor sheep shuffle slap steps_leaves steps_metal stir_cup tram_bell velcro washing_machine wolf zip"
               " rubble clock_tick pigeon_coo horse_neigh car_alarm bus_door church_bells dog_pant man_scream bird_song ball_kick pencil_write horse_gallop chair_scrape glass_break slurp steps_stone splash_small tape phone_vibrate truck_pass".split())

def test_the_library_is_large_free_to_use_and_every_file_is_the_one_its_line_names():
    import hashlib, os
    from whatifs import storysound as SS
    lib = SS.library(); assert len(SS.placed()) >= 270 and sum(bool(x.get("place")) for x in lib.values()) >= 40
    for n, x in lib.items():
        with open(os.path.join(SS.RECORDED, n + ".ogg"), "rb") as f: assert hashlib.sha256(f.read()).hexdigest() == x["sha256"], n
        if x["maker"] == "our own code": assert x["licence"] == "our own" and x["from"] == "no recording: made by code"; continue
        assert x["licence"] == "CC0 1.0" and x["maker"] and x["from"].startswith("freesound.org sound "), n
    assert {f[:-4] for f in os.listdir(SS.RECORDED) if f.endswith(".ogg")} == set(lib) | set(STRUCK)

def test_a_struck_sound_is_not_offered_to_the_writer():
    import os, re
    from whatifs import storyshort as ST, storysound as SS
    offered = set(SS.placed()); form = set(re.search(r'"what": "one of ([^"]*)"', ST.form())[1].split(", "))
    assert len(STRUCK) == 84 and not set(STRUCK) & (offered | form | set(SS.library())) and offered <= form
    assert all(os.path.exists(os.path.join(SS.RECORDED, n + ".ogg")) for n in STRUCK)

def test_no_story_we_tell_names_a_sound_that_is_not_on_the_list():
    """A name that is not on the list is not heard, and nothing says so on the screen: each story of first.json, every hit (she-feels-it is not told)."""
    import json
    from whatifs import storyshort as ST, storysound as SS
    said = {n: {h["what"] for b in json.loads(ST._file(f"first/{n}"))["beats"] for h in b["sound"]["hits"]} for n in json.loads(ST._file("first.json"))["stories"]}
    assert len(said) >= 17 and all(said.values()) and {n: sorted(v - set(SS.placed())) for n, v in said.items() if v - set(SS.placed())} == {}
