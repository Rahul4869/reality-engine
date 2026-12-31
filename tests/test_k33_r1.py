"""K33 r1: the first of January with nobody there, a wrong switch and a changed price. Offline, WI_FAKE=1. See docs/CURRENT/SYSTEM.md."""
import datetime as dt

import pytest

from whatifs import comicfilm as CF, comicwrite as CW, core, flowplan as FP, paintfilm as PF

from tests.test_flowplan_30dec import answer, film
from tests.test_k25_first_private import NOW, _film, roads      # noqa: F401  (roads is a fixture)


@pytest.mark.parametrize("typed", ["", "  ", "TURE", "ja"])
def test_a_blank_or_misspelt_first_private_switch_still_keeps_the_first_film_private(roads, setting, typed):
    setting("PAINT_FIRST_PRIVATE", typed)
    got = CF.send(_film("SC1"), False, NOW)
    assert roads == [("upload", "private", None)] and got["status"].startswith("PRIVATE")


@pytest.mark.parametrize("typed", ["", "TURE"])
def test_a_blank_or_misspelt_alive_or_flow_switch_never_makes_the_films_still(setting, typed):
    from whatifs import flowplan as FP, paintalive as PA
    setting("PAINT_ALIVE_ON", typed); setting("PAINT_FLOW_ON", typed)
    assert PA.on() and FP.on()
    setting("PAINT_ALIVE_ON", "FALSE"); assert not PA.on()      # the word itself still switches it off


@pytest.mark.parametrize("where", ["before the director", "at the director", "at the sheets"])
def test_a_price_that_puts_a_voiced_film_over_its_own_stop_does_not_hold_every_later_film(tmp_path, monkeypatch, setting, where):
    """The voice is paid and a sheet now costs more than the film's stop carries: no month's money ever lifts that, so K30's rule for the own stop counts."""
    from whatifs import governor as G
    def ask(role, prompt, step="", **k):
        if where == "at the director": raise CW.Held("money: Rs 400 spent + Rs 60 at most for paint_shots + Rs 30 kept is over Rs 450")      # what its purse says
        return answer(prompt)
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask)
    if where == "before the director":
        monkeypatch.setattr(FP, "sheets_room", lambda p_, want, first=0: 1)
    elif where == "at the sheets":
        real = CF._pays
        def pays(p_, what, need, after):
            if what.startswith("the painted sheet"): raise CF.Held("money: Rs 400 are spent or out, short by Rs 90")
            return real(p_, what, need, after)
        monkeypatch.setattr(CF, "_pays", pays)
    monkeypatch.setattr(CF, "rest_inr", lambda *a: 0.0); monkeypatch.setattr(G, "film_holds", lambda *a: True); monkeypatch.setattr(G, "film_over", lambda: None)
    monkeypatch.setattr(CF.SF, "_rows", lambda p_: {"script": {}, "voice": {}}); monkeypatch.setattr(CF, "room", lambda now: False)
    monkeypatch.setattr(CF, "make", lambda p_, wd_, now: PF.prepare(p_, script, v, wd))
    for day in range(2 * CF.WAIT_D + 2):
        if not CF.current(): break
        CF._film(NOW + dt.timedelta(days=day), False)
    assert not CF.current() and not bought, "it is still the film in the making: no other film is ever begun"


@pytest.mark.parametrize("typed", ["", "TURE"])
def test_a_blank_or_misspelt_story_switch_never_brings_the_older_road_back(setting, typed):
    from whatifs import storyshort as STY
    setting("STORY_ON", typed)
    assert STY.on()
    setting("STORY_ON", "FALSE"); assert not STY.on()
