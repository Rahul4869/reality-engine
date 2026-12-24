"""24 Dec 2026, what the films cut by hand did and the code did not (the rows of the ruling "hand steps beside the code"): the first picture keeps the act it was written for, a line is not spoken before its silence, the last word is heard,
a voice from far stays far, the last picture is no crop. Stand-in makers, eyes and voices only: no key, no network, no money."""
import copy, os
import pytest
from whatifs import storypics as SP, storyshort as ST
from whatifs.storyshort import cast, first_list      # as they ship: tests/conftest.py gives the older tests the five stories and two people they were written for
from tests.test_stage1_frame0 import DARK, pics, story, stranger      # noqa: F401 - fixtures
from tests.test_story_pics import bad, eye, first, road, scene      # noqa: F401 - fixtures

SEES = {"can": "she can feel it", "odd": ""}

@pytest.fixture
def shipped(monkeypatch):
    """shipped(id): a story of the first list as it ships."""
    monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list); return lambda n: next(x for x in ST.first_list() if x["id"] == n)

def drawn(by): return [(k, w) for m in by for what, v in m.asked if what == "pictures" for k, w, *_ in v if k == 1]


# ------------------------------------------------------------------ row 1: the first picture and the act that was written for it
@pytest.mark.parametrize("name", ["shoes", "float"])
def test_a_first_picture_of_the_list_that_is_missed_is_drawn_again_with_what_was_missed_in_front_and_never_swapped(shipped, pics, stranger, tmp_path, name):
    st = shipped(name); keep = copy.deepcopy(st); by, _make = pics(st); got, said = SP.frame_zero(st, "SHST", str(tmp_path / "wd")); one, two = drawn(by)
    assert got is st and st == keep and said["status"] == "missed" and len(stranger.asked) == 2 and "the better one is used" in said["why"]      # its picture, line, act, camera, hits and layers are its own still
    assert st["power"].rstrip(".")[:60] in two[1][:200] and two[1].endswith(one[1]) and st["power"].rstrip(".")[:60] not in one[1][:200]

def test_a_story_of_the_list_that_is_understood_the_second_time_goes_on_as_named(shipped, pics, stranger, tmp_path):
    st = shipped("shoes"); stranger.say = [DARK, {"can": "their shoes turn to the one they love", "odd": ""}]; by, _make = pics(st); got, said = SP.frame_zero(st, "SHST", str(tmp_path / "wd")); assert got is st and said["status"] == "named" and len(drawn(by)) == 2
    assert SP._waits(st, str(tmp_path / "wd"))[0].endswith("first.png")      # and make takes that picture

def test_a_directed_story_is_no_other_and_one_whose_picture_stays_faulty_is_drawn_once_more_before_it_is_held(pics, stranger, monkeypatch, tmp_path):
    st = dict(story(), id="somebody-elses", directed="by hand"); by, _make = pics(st); got, _said = SP.frame_zero(st, "SHST", str(tmp_path / "a")); assert got is st and [st["openings"][0]["picture"][:40] in w for _k, w in drawn(by)] == [True, True]
    monkeypatch.setattr(SP, "look", lambda *a: {"faults": [("hand", "six")], "appeal": 1.0, "draw": ""}); by, _make = pics(st)
    with pytest.raises(SP.Held, match="shot 1"): SP.frame_zero(st, "SHSU", str(tmp_path / "b"))
    assert len(drawn(by)) == 2 * 2 * SP.ROUNDS

def test_what_an_earlier_try_brought_is_not_drawn_a_third_time(shipped, pics, stranger, tmp_path):
    st = shipped("shoes"); wd = str(tmp_path / "wd"); pics(st); SP.frame_zero(st, "SHST", wd); open(os.path.join(wd, SP.BACK), "w").write("{}"); by, _make = pics(st); stranger.asked.clear()
    got, said = SP.frame_zero(st, "SHS2", wd); assert got is st and said["status"] == "missed" and drawn(by) == [] and len(stranger.asked) == 1

def _invented(picture):
    st = dict(story(), id="invented-1"); x = ST.shots(st)[0]; x.update(start="The young woman holds a cup beside the red bag.", act="She lifts the cup.", end="The cup is at her mouth.", camera="close, still"); st["beats"][0]["sound"]["hits"] = []
    st["openings"] = [{"say": "a", "screen": "", "picture": x["start"]}, {"say": ST.spoken(st)[0]["say"], "screen": "", "picture": picture}]; return st

def test_an_invented_story_opens_the_other_way_only_with_a_picture_its_act_belongs_to(pics, stranger, tmp_path):
    st = _invented("In the rain the young woman lifts a cup to the sky."); stranger.say = [DARK, SEES]; pics(st); got, _said = SP.frame_zero(st, "SHST", str(tmp_path / "a")); assert got["opened"].startswith("opening 2")
    st = _invented("The young woman runs through the rain."); stranger.say = [DARK, SEES]; by, _make = pics(st); got, _said = SP.frame_zero(st, "SHSU", str(tmp_path / "b")); assert got is st and len(drawn(by)) == 2      # there is no cup to lift in it

def test_a_first_picture_that_make_cannot_get_whole_is_the_same_one_too(road, eye, monkeypatch):
    st = first(); st["openings"] = [{"say": "b", "screen": "", "picture": "A red kettle stands alone on a table in the morning"}]; was = ST.shots(st)[0]["start"]; real = SP.look
    monkeypatch.setattr(SP, "look", lambda p, s, k, sh, ep: {"faults": [("arm", "a third arm")], "appeal": 1.0, "draw": ""} if k == 1 and p.endswith("png") and not SP._count(ep).get("wrong") else real(p, s, k, sh, ep))
    by, go = road(st); r = go(); assert ST.shots(st)[0]["start"] == was and r["stood_in"] == [] and len(drawn(by)) == 2 * SP.ROUNDS + 1 and len([w for _k, w in drawn(by) if w.startswith("Seen at the first look")]) == 1
