"""Board L70 (25 Dec 2026): a film is not lost for the clip of its first shot. Shown twice with a wrong person or an extra limb it is made a third time when the money is there; then its own checked picture is moved by code, as for every other shot."""
import pytest
from whatifs import storypics as SP, storyshort as ST
from tests.test_checker_24dec import YES, fine, first, grave, looks, shop      # noqa: F401 - fixtures

@pytest.fixture
def one(looks):
    st = first(); ST.shots(st)[0]["hero"] = True; assert 1 in ST.filmed(st); looks.second = YES; return st

def test_a_third_clip_of_the_first_shot_is_ordered_and_kept_when_it_is_whole(shop, looks, one):
    looks.first = {1: [grave(), grave("missing_person", "she is not there"), fine()]}; r = shop(one); assert shop.clips.count(1) == 3 and r["stood_in"] == [] and 1 not in r["by_code"]

def test_after_three_bad_ones_its_own_picture_is_moved_and_the_film_is_made(shop, looks, one):
    looks.first = {1: [grave()]}; r = shop(one); assert shop.clips.count(1) == 3 and r["stood_in"] == [1] and 1 in r["by_code"] and len(r["clips"]) == len(ST.shots(one))

def test_without_money_for_a_third_it_goes_straight_to_its_picture(shop, looks, one, monkeypatch):
    looks.first = {1: [grave()]}; may = SP.StandIn._may; monkeypatch.setattr(SP.StandIn, "_may", lambda self, kind, key: None if key == 1 and "clip" in kind and shop.clips.count(1) > 1 else may(self, kind, key)); r = shop(one); assert shop.clips.count(1) == 2 and r["stood_in"] == [1]

def test_every_other_shot_keeps_its_two_tries(shop, looks, one):
    k = ST.filmed(one)[-1]; looks.first = {k: [grave()]}; r = shop(one); assert shop.clips.count(k) == 2 and r["stood_in"] == [k]

def test_a_first_shot_whose_clip_never_came_or_whose_picture_is_bad_still_holds_the_film(shop, looks, one):
    looks.pics = {1: [grave()]}
    with pytest.raises(SP.Held): shop(one)
    assert not SP._many_spared([1], [1]) and SP._many_spared([1]) and SP._many_spared([1, 2], [1]) and SP._many_spared([1, 4, 6], [1])
