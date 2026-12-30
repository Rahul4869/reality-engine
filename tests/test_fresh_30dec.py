"""A test file leaves nothing behind in the modules (tests/_fresh.py)."""
from tests import _fresh
from whatifs import governor as G, core


def test_what_a_file_leaves_behind_goes_back():
    fits, out, trial = G.fits, dict(G._OUT), dict(G._TRIAL)
    G._OUT["inr"] = 900.0; G._TRIAL["film"] = 1; G.fits = None; core.FAKE, was = False, core.FAKE
    done = _fresh.back()
    assert G.fits is fits and G._OUT == out == {"inr": 0.0} and G._TRIAL == trial == {} and core.FAKE is was is True
    assert {"whatifs.governor._OUT", "whatifs.governor._TRIAL", "whatifs.governor.fits", "whatifs.core.FAKE"} <= set(done)


def test_a_second_going_back_finds_nothing_of_that():
    assert not {"whatifs.governor._OUT", "whatifs.governor._TRIAL", "whatifs.governor.fits", "whatifs.core.FAKE"} & set(_fresh.back())


def test_a_films_folder_goes_and_what_was_there_stays():
    import os
    w = _fresh._work(); assert w and "wi_tests_" in w
    os.makedirs(os.path.join(w, "SH_LEFT")); open(os.path.join(w, "SH_LEFT", "cast.jpg"), "wb").close(); kept = set(_fresh._WORK) & set(os.listdir(w))
    _fresh.back(); assert not os.path.exists(os.path.join(w, "SH_LEFT")) and kept <= set(os.listdir(w))
