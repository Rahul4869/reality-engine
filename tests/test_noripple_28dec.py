"""Off the painted films' menu (28 Dec 2026): the ringed ripple and every body code draws. A plan that still names one gets a front of pressed air (the ripple) or goes without, never a fault."""
import pytest

from whatifs import paintplan as PP

RIPPLE = {"piece": "ripple", "at": [.1, .8], "to": [.8, .3], "t0": .2, "t1": 1.2}
OFF = ["ripple", "tremble", "fist", "man", "knee", "mouth", "giant"]


def pieces(*layers):
    got = PP.plan({"n": 1, "secs": 3, "camera": "still", "layers": list(layers)}, {}, [])
    return [l for l in got["layers"] if "piece" in l]


def test_the_menu_does_not_offer_them():
    menu = PP.menu()
    assert [n for n in OFF if f"piece: {n} -" in menu] == [] and "piece: roar" in menu and "piece: ranks" in menu


def test_a_plan_that_names_the_ripple_gets_the_front_of_pressed_air():
    (got,) = pieces(dict(RIPPLE))
    assert got["piece"] == "roar" and got["go"] == [[.2, 0], [1.2, 1]] and [p[:2] for p in got["path"]] == [[.1, .8], [.8, .3]]


@pytest.mark.parametrize("name", OFF)
def test_a_shot_that_named_only_it_gets_the_sky(name):
    assert [l["piece"] for l in pieces({"piece": name})] == ["sky"]


def test_beside_other_things_it_is_simply_left_out():
    assert [l["piece"] for l in pieces({"piece": "embers"}, {"piece": "man"}, {"piece": "knee"})] == ["embers"]
