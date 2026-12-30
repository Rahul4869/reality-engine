"""Off the painted films' menu (28 Dec 2026): the ringed ripple and every body code draws. Since 29 Dec also the old roar and every flat drawn place. A plan that still names one gets light at its source (ripple, roar) or goes without, never a fault."""
import pytest

from whatifs import paintplan as PP

RIPPLE = {"piece": "ripple", "at": [.1, .8], "to": [.8, .3], "t0": .2, "t1": 1.2}
OFF = ["ripple", "tremble", "fist", "man", "knee", "mouth", "giant", "roar", "wave", "sea", "city", "earth", "sun", "ranks"]


def pieces(*layers):
    got = PP.plan({"n": 1, "secs": 3, "camera": "still", "layers": list(layers)}, {}, [])
    return [l for l in got["layers"] if "piece" in l]


def test_the_menu_does_not_offer_them():
    menu = PP.menu()
    assert [n for n in OFF if f"piece: {n} -" in menu] == [] and "piece: bolts" in menu and "piece: dust" in menu


def test_a_plan_that_names_the_ripple_gets_light_at_its_source():
    sky, got = pieces(dict(RIPPLE))
    assert sky["piece"] == "sky" and got["piece"] == "bolts" and got["at"] == [.1, .8] and got["t0"] == .2


@pytest.mark.parametrize("name", OFF)
def test_a_shot_that_named_only_it_gets_the_sky(name):
    assert [l["piece"] for l in pieces({"piece": name})] == (["sky", "bolts"] if PP.NOT_OFFERED[name] else ["sky"])


def test_beside_other_things_it_is_simply_left_out():
    assert [l["piece"] for l in pieces({"piece": "embers"}, {"piece": "man"}, {"piece": "knee"})] == ["sky", "embers"]      # and nothing stands before black
