"""STAGE 1, row 5a (23 Dec 2026): a shot may show a PART of a person, a crowd far behind, or somebody inside a thought bubble; a hero picture is filmed with or without a person; the camera moves on hero shots and on
shots without a person; a thing alone is large and near, with its whole place behind it. Stand-in makers and eyes only."""
import pytest
from whatifs import storypics as SP, storyshort as ST
from tests.test_story_pics import _pic, bad, eye, fine, first, road, scene      # noqa: F401 - fixtures
from tests.test_story_write import codes, raw


def _one(**k):
    """(a story, the number of a shot of one person alone that has its own picture, that shot with `k` in it)."""
    st = first(); i = next(i for i in ST.pictures(st) if i > 1 and len(ST.shots(st)[i - 1]["figures"]) == 1 and ST.shots(st)[i - 1]["seconds"] > 1); x = ST.shots(st)[i - 1]; x.update(k); return st, i, x


def test_the_three_fields_are_read_and_a_shot_without_them_is_as_before():
    r = raw(); r["beats"][0]["shots"][0].update(part="one foot in an orange sock", crowd="", bubble=False); st = ST.read(r); x = ST.shots(st)[0]
    assert x["part"] == "one foot in an orange sock" and not {"crowd", "bubble"} & set(x) and not [k for y in ST.shots(ST.read(raw())) for k in y if k in ("part", "crowd", "bubble")]
    f = ST.form(); assert all(f'"{k}"' in f for k in ("part", "crowd", "bubble"))

def test_a_part_of_a_person_is_asked_for_without_the_rest_of_him():
    st, k, x = _one(part="one foot in an orange sock"); w, s, c = SP.picture_words(st, k), SP.picture_words(st, k, short=True), SP.clip_words(st, k); who = SP._who(st, x["figures"])[0]
    for t in (w, s): assert f"Only one foot in an orange sock of {who}" in t and "two arms" not in t and "two hands" not in t
    assert "two arms" not in c and "two hands" not in c and "reference picture" in w and SP.STYLE not in w
    st, k, _x = _one(); assert "two arms, two hands" in SP.picture_words(st, k) and "two arms and two hands" in SP.clip_words(st, k)      # a whole person: as before

def test_a_foot_alone_passes_the_look_and_its_next_try_is_not_told_of_arms(eye, tmp_path, road):
    st, k, x = _one(part="one foot in an orange sock"); eye.says("You look for faults", bad("missing_person", "only a foot"), bad("melted")); p = _pic(tmp_path / "a.png")
    assert SP.look(p, st, k, None, "SHST")["faults"] == [] and "one foot in an orange sock" in eye.asked[0][0] and "missing_person = " not in eye.asked[0][0].split("The kinds:")[0]
    eye.next.clear(); eye.says(f'The scene: "{scene(st, k)}"\n', bad("finger"), fine()); by, go = road(st); go()
    again = next(w for what, w in by[0].asked[2:] if what == "pictures"); assert [w[0] for w in again] == [k] and "two arms" not in again[0][1]

def test_small_people_far_behind_are_a_crowd_and_no_extra_person(eye, tmp_path):
    st, k, _x = _one(crowd="six people at the bus stop"); w = SP.picture_words(st, k); assert "Far behind, small" in w and "six people at the bus stop" in w and "six people at the bus stop" in SP.clip_words(st, k)
    eye.says("You look for faults", bad("extra_person", "people behind"), bad("double")); p = _pic(tmp_path / "a.png")
    assert SP.look(p, st, k, None, "SHST")["faults"] == [] and "six people at the bus stop" in eye.asked[0][0] and [f[0] for f in SP.look(p, st, k, None, "SHST")["faults"]] == ["double"]      # the same man twice stays a fault

def test_somebody_in_a_thought_bubble_is_no_second_person(eye, tmp_path):
    st, k, _x = _one(bubble="himself, small, with a crown"); assert "thought bubble" in SP.picture_words(st, k) and "himself, small, with a crown" in SP.picture_words(st, k)
    eye.says("You look for faults", bad("double", "he is there twice"), bad("extra_person"), bad("arm")); p = _pic(tmp_path / "a.png")
    assert [SP.look(p, st, k, None, "SHST")["faults"] for _ in range(3)] == [[], [], [("arm", "left")]] and "himself, small, with a crown" in eye.asked[0][0]

def test_a_hero_picture_is_filmed_with_or_without_a_person(road):
    st = first(); k = next(i for i in ST.pictures(st) if not ST.shots(st)[i - 1]["figures"]); assert k not in ST.filmed(st); ST.shots(st)[k - 1]["hero"] = True; assert k in ST.filmed(st)
    by, go = road(st, machine=False); r = go(); assert k in [w[0] for what, want in by[0].asked if what == "clips" for w in want] and k not in r["by_code"]      # the bought road too

def test_up_to_four_hero_pictures_are_no_fault_and_the_writer_is_asked_for_one_or_two():
    def heroes(n):
        r = raw(); xs = [x for b in r["beats"] for x in b["shots"]]
        for i, x in enumerate(xs): x["hero"] = i < n
        return "hero" in codes(ST.read(r))
    assert [heroes(n) for n in (0, 1, 2, 4, 5)] == [True, False, False, False, True] and 'one or two shots with "hero": true' in ST.form()

def test_the_camera_moves_on_hero_shots_and_where_nobody_is_and_stands_still_elsewhere():
    st, k, x = _one(camera="close, from the side, a slow push in", hero=False); assert "The camera stays still." in SP.clip_words(st, k) and "push in" not in SP.clip_words(st, k)
    x["hero"] = True; w = SP.clip_words(st, k); assert "The camera: a slow push in." in w and "stays still" not in w
    x["camera"] = "close, still"; assert "The camera stays still." in SP.clip_words(st, k)
    none = next(i for i in ST.pictures(st) if not ST.shots(st)[i - 1]["figures"]); ST.shots(st)[none - 1]["camera"] = "low, tilts up the legs"; assert "The camera: tilts up the legs." in SP.clip_words(st, none)

def test_a_thing_alone_is_large_and_near_and_its_place_stands_whole_behind_it():
    st = first(); k = next(i for i in ST.pictures(st) if not ST.shots(st)[i - 1]["figures"]); w = SP.picture_words(st, k)
    assert all(t in w for t in ("very large", "near the camera", "middle third", "whole place")) and "blurred" not in w and "morning" not in SP.THING and "Nobody else is in the picture." in w
    ST.shots(st)[k - 1]["crowd"] = "a queue of people"; assert "Nobody else" not in SP.picture_words(st, k) and "a queue of people" in SP.picture_words(st, k)
