"""1 Jan 2027: a Short out of a long film is priced by its pictures that are really painted and moved anew, never by one fixed sum. Offline, WI_FAKE=1."""
import pytest

from whatifs import cloud_motion as CM, flowplan as FP, paintalive as PA


def test_eight_new_moves_and_three_new_pages_are_the_price_of_before():
    got = FP.short_price({"secs": [4.6] * 8, "scenes": 12})
    assert got["moves"] == 8 and got["pages"] == 3
    assert got["usd"] == pytest.approx(0.8, abs=0.03) and got["inr"] == pytest.approx(FP.short_inr(), abs=0.01)


def test_the_fewer_pictures_are_new_the_cheaper_but_a_machine_that_starts_is_always_counted():
    usd = [FP.short_price({"secs": [4.6] * n, "scenes": n})["usd"] for n in range(9)]
    assert usd[0] == 0.0 and usd == sorted(usd) and len(set(usd)) == 9
    start = CM.takes_s([], False) * CM.RATE
    assert all(u > start for u in usd[1:])      # its start is paid whether it moves one picture or eight
    assert usd[2] - usd[1] == pytest.approx(usd[8] - usd[7], abs=0.002) and usd[2] - usd[1] < 0.1 * start


def test_what_rides_in_a_start_that_is_paid_already_costs_its_moves_alone():
    own, rides = (FP.short_price({"secs": [4.6] * 2, "scenes": 2, "rides": r}) for r in (False, True))
    assert own["usd"] - rides["usd"] == pytest.approx(CM.takes_s([], False) * CM.RATE, abs=0.002) and rides["usd"] > 0 and own["inr"] == rides["inr"]
    assert FP.short_price({"secs": [4.6] * 2, "scenes": 2, "rides": "no"})["usd"] == own["usd"]      # only a plain yes saves the start


def test_a_short_of_the_films_own_scenes_alone_costs_nothing():
    assert FP.short_price({"secs": [], "scenes": 0}) == {"usd": 0.0, "inr": 0.0, "moves": 0, "pages": 0}


def test_four_new_scenes_stand_on_one_page_and_a_painting_that_is_not_moved_costs_no_machine():
    inr = [FP.short_price({"secs": [], "scenes": n})["inr"] for n in (1, 4, 5)]
    assert inr[0] == inr[1] > 0 and inr[2] == pytest.approx(2 * inr[0], abs=0.02)
    assert FP.short_price({"secs": [], "scenes": 1})["usd"] == 0.0


@pytest.mark.parametrize("new", [None, {}, {"secs": None, "scenes": 2}, {"secs": [4.0]}, {"secs": ["long"], "scenes": 1}, {"secs": [4.0], "scenes": "two"}, {"secs": [4.0], "scenes": -1},
                                 {"secs": [float("nan")], "scenes": 1}])
def test_what_is_not_chosen_or_not_readable_is_priced_as_a_whole_new_short(new):
    got = FP.short_price(new)
    assert got["usd"] == PA.SHORT_USD and got["inr"] == pytest.approx(FP.short_inr(), abs=0.01) and got["moves"] is None


def test_a_short_with_more_than_the_usual_is_counted_dearer_than_the_cell():
    assert FP.short_price({"secs": [5.0] * 14, "scenes": 14})["usd"] > PA.SHORT_USD
