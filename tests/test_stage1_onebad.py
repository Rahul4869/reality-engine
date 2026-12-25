"""STAGE 1, row 15 (23 Dec 2026): one shot whose fault stays does not lose the film. It goes on from the last frame of the clip before it, closer, moved by code; the first shot takes the story's other opening; more than
two such shots, or two in a row, are no film. Stand-in makers and eyes only."""
import copy
import pytest
from PIL import Image
from whatifs import storypics as SP, storyshort as ST
from tests.test_story_pics import bad, eye, fine, first, road, scene      # noqa: F401 - fixtures


def _mids(st, n):
    """n pictures of their own in the middle of the film, none next to another, none the start of a second shot."""
    xs = ST.shots(st); used = [ST.base(st, k) for k in range(1, len(xs) + 1)]; out = []
    for k in ST.pictures(st)[2:]:
        if used.count(k) == 1 and (not out or k - out[-1] > 1) and k in ST.filmed(st): out.append(k)
    return out[:n]

def spoil(eye, st, ks):
    for k in ks: eye.says(f'The scene: "{scene(st, k)}"\n', bad("arm", "a third arm"))


def test_a_fault_that_stays_in_one_shot_goes_on_from_the_last_frame_before_it_closer_and_the_film_is_made(road, eye):
    st = first(); k, = _mids(st, 1); spoil(eye, st, [k]); by, go = road(st); r = go(); assert len(r["clips"]) == len(ST.shots(st)) and r["stood_in"] == [k] and k in r["by_code"] and k - 1 not in r["by_code"]
    im = Image.open(r["pictures"][k - 1]); assert im.width < 9 and im.height < 16 and im.getpixel((0, 0)) == (1, 1, 1)      # the LAST frame of the stand-in clip before it (9 x 16; its first is 0, 0, 0), closer: nobody jumps back in time
    assert len([1 for m in by for what, want in m.asked if what == "pictures" and k in [w_[0] for w_ in want]]) == 2 * SP.ROUNDS      # two tries with each maker, as before
    assert k not in [w_[0] for m in by for what, want in m.asked if what == "clips" for w_ in want]                                  # and no clip is paid for it

def test_two_such_shots_are_a_film_and_three_are_none(road, eye):
    st = first(); ks = _mids(st, 3); assert len(ks) == 3; spoil(eye, st, ks[:2]); by, go = road(st); assert go()["stood_in"] == ks[:2]
    spoil(eye, st, ks); by, go = road(st)
    with pytest.raises(SP.Held, match=rf"a fault stays in the picture of shot {ks[0]} \(arm: a third arm\)"): go()
    assert not [a for m in by for a in m.asked if a[0] == "clips"]      # no clip is paid for

def test_two_such_shots_in_a_row_are_no_film(road, eye):
    st = first(); own = ST.pictures(st); k = next(k for k in own[2:] if k + 1 in own); spoil(eye, st, [k, k + 1]); by, go = road(st)
    with pytest.raises(SP.Held, match=f"shot {k} "): go()

def test_where_the_shot_before_has_no_clip_its_picture_is_taken(road, eye):
    st = first(); k, = _mids(st, 1); spoil(eye, st, [k]); by, go = road(st, free={"gone": {("c", k - 1)}}, paid={"gone": {("c", k - 1)}}); xs = ST.shots(st)[k - 2]; xs["figures"], xs["hero"] = [], False; r = go()
    a, b = Image.open(r["pictures"][k - 2]), Image.open(r["pictures"][k - 1]); assert r["stood_in"] == [k] and a.size == (48, 85) and b.width == round(48 * 0.88) - round(48 * 0.12) and {k - 1, k} <= set(r["by_code"])

def test_the_films_row_tells_which_shots_were_mended(monkeypatch):
    from whatifs import shorts2 as SH
    monkeypatch.setattr(SH, "_STEPS_SEEN", {}); SH._note_stood("SHA", []); SH._note_stood("SHB", [9]); assert SH._STEPS_SEEN == {"SHB": {"stood_in": [9]}}

def test_a_picture_nobody_brings_is_such_a_shot_too(road):
    st = first(); k, = _mids(st, 1); by, go = road(st, free={"gone": {("p", k)}}, paid={"gone": {("p", k)}}); assert go()["stood_in"] == [k]

def test_the_first_shot_takes_the_other_opening_or_the_film_is_held(road, eye):
    def first(): st = dict(copy.deepcopy(ST.first_list()[0]), id="invented-1"); ST.shots(st)[0].update(start="A red kettle stands on a table", act="The kettle begins to sing.", end="The kettle sings.", camera="still"); st["beats"][0]["sound"]["hits"] = []; return st      # of no list, and its first act belongs to both pictures (tests/test_hands_24dec.py)
    st = first(); st["openings"] = [{"say": "a", "screen": "", "picture": ST.shots(st)[0]["start"]}, {"say": "b", "screen": "", "picture": "A red kettle stands alone on a table in the morning"}]; spoil(eye, st, [1]); by, go = road(st); r = go()
    assert r["stood_in"] == [1] and ST.shots(st)[0]["start"] == "A red kettle stands alone on a table in the morning" and 1 not in r["by_code"] and any(x[0] == 1 and "red kettle" in x[1] for a in by[0].asked if a[0] == "pictures" for x in a[1])
    for left in ([], [{"say": "a", "screen": "", "picture": scene(first(), 1)}]):      # no other one is there
        st = first(); st["openings"] = left; spoil(eye, st, [1]); by, go = road(st)
        with pytest.raises(SP.Held, match="picture of shot 1 "): go()
    st = first(); st["openings"] = [{"say": "b", "screen": "", "picture": "A blue kettle sings alone"}]; spoil(eye, st, [1]); eye.says("A blue kettle", bad("hand")); by, go = road(st)
    with pytest.raises(SP.Held, match="picture of shot 1 "): go()

def test_a_person_whose_clip_stays_faulty_keeps_his_own_picture_moved_by_code(road, eye):
    st = first(); k, = _mids(st, 1); x = ST.shots(st)[k - 1]; eye.says(f'{x["start"]} -> {x["end"]}'.replace('"', "'"), bad("hand", "a third hand")); by, go = road(st); r = go()
    assert r["stood_in"] == [k] and k in r["by_code"] and Image.open(r["pictures"][k - 1]).size == (48, 85)      # its picture was looked at and is whole: not the one before it
    eye.next.clear(); st = first(); x = ST.shots(st)[0]; x["hero"] = True; eye.says(f'{x["start"]} -> {x["end"]}'.replace('"', "'"), bad("hand", "a third hand")); by, go = road(st)
    r = go(); assert r["stood_in"] == [1] and 1 in r["by_code"]      # L70 (25 Dec 2026): after its third try the first shot's own looked-at picture is moved by code too; the film is not lost for it
