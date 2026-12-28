"""The ringed ripple is off the painted films' menu (28 Dec 2026): a plan that still names it gets the front of pressed air instead, or nothing, never a fault."""
from whatifs import paintplan as PP

RIPPLE = {"piece": "ripple", "at": [.1, .8], "to": [.8, .3], "t0": .2, "t1": 1.2}


def pieces(layer):
    got = PP.plan({"n": 1, "secs": 3, "camera": "still", "layers": [layer]}, {}, [])
    return [l for l in got["layers"] if "piece" in l]


def test_the_menu_does_not_offer_the_ripple():
    assert "piece: ripple" not in PP.menu() and "piece: roar" in PP.menu()


def test_a_plan_that_names_it_gets_the_front_of_pressed_air():
    (got,) = pieces(dict(RIPPLE))
    assert got["piece"] == "roar" and got["go"] == [[.2, 0], [1.2, 1]] and [p[:2] for p in got["path"]] == [[.1, .8], [.8, .3]]


def test_a_ripple_with_no_way_is_dropped():
    assert [l["piece"] for l in pieces({"piece": "ripple"})] == ["sky"]
