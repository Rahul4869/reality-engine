"""27 Dec 2026: a dearer dollar does not stop the films: the rupee limits of ONE film follow USD_INR from 117.9 up to a quarter more; the month's limit and every cell of the owner stay as they are."""
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, core, governor as G, unwatched as UW


def _fresh(tmp_path, monkeypatch):
    monkeypatch.setenv("WI_FAKE", "1")
    monkeypatch.setenv("WI_WORK", str(tmp_path / "work"))
    st = core.LocalStore(str(tmp_path / "store.json"))
    st.ensure_tabs()
    monkeypatch.setattr(core, "_store", st)
    monkeypatch.setattr(core, "_settings_cache", None)
    core.refresh_spend()
    return st


def test_comicwrite_inr_scales_one_film_clamped_and_leaves_month_and_owner_cells(tmp_path, monkeypatch):
    _fresh(tmp_path, monkeypatch)
    core.set_setting("PAINTED_ON", "FALSE")      # the old stage road
    base_cap = G.cap_inr()
    base_owner_max = core.S("COMIC_FILM_MAX_INR", float)

    # At or below 117.9: never below today's figures (1.0x)
    for fx in ("90", "117.9"):
        core.set_setting("USD_INR", fx)
        assert CW.inr(CW.STOP_INR) == 450.0
        assert CW.inr(CW.KEEP_INR) == 185.0
        p = CW.Purse("CF1")
        assert p.stop == 450.0 and p.keep == 185.0
        assert CW.more_inr(CW.OWN_TRIES) == pytest.approx(40.0)

    # Above 117.9: scales proportionally by USD_INR / 117.9
    core.set_setting("USD_INR", "130.0")
    k = 130.0 / 117.9
    assert CW.inr(CW.STOP_INR) == round(450.0 * k, 2)
    assert CW.inr(CW.KEEP_INR) == round(185.0 * k, 2)
    p = CW.Purse("CF1")
    assert p.stop == round(450.0 * k, 2) and p.keep == round(185.0 * k, 2)
    assert CW.more_inr(CW.OWN_TRIES) == pytest.approx(round(28 * k, 2) + round(12 * k, 2))
    assert G.cap_inr() == base_cap
    assert core.S("COMIC_FILM_MAX_INR", float) == base_owner_max

    # Far above 117.9: clamped at 1.25x
    core.set_setting("USD_INR", "200.0")
    assert CW.inr(CW.STOP_INR) == round(450.0 * 1.25, 2)
    assert CW.inr(CW.KEEP_INR) == round(185.0 * 1.25, 2)
    p2 = CW.Purse("CF1")
    assert p2.stop == 562.5 and p2.keep == 231.25
    assert G.cap_inr() == base_cap
    assert core.S("COMIC_FILM_MAX_INR", float) == base_owner_max


def test_what_a_film_still_needs_follows_the_same_rate(tmp_path, monkeypatch):
    """What is kept for the rest of a film grows with the limits, else a film would start that cannot be paid to its end."""
    _fresh(tmp_path, monkeypatch); src = open(CF.__file__, encoding="utf-8").read() + open(UW.__file__, encoding="utf-8").read()
    import re
    assert not re.search(r"(?<!inr\()CW\.STEP_INR\[", src), "a step's rupees read past the rate"
