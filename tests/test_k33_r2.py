"""K33 read as an attacker (sellers down, killed jobs, two jobs at once): what waits for ever, is lost or is paid twice. Offline, WI_FAKE=1. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json

import pytest

from whatifs import comicfilm as CF, core, flowplan as FP, paintfilm as PF

NOW = dt.datetime(2027, 1, 1, 9, tzinfo=dt.timezone.utc)


def _flowing(monkeypatch, setting, tmp_path, stop_it):
    """A flowing film with its voice paid and one idea row; every job ends in the wait that stop_it(p) makes."""
    from whatifs import governor as G, setplan as SPL
    for k in ("PAINTED_ON", "PAINT_FLOW_ON", "PAINT_ALIVE_ON", "COMIC_ON"): setting(k, "TRUE")
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "w")); monkeypatch.setattr(CF, "rest_inr", lambda *a: 0.0); monkeypatch.setattr(G, "film_holds", lambda *a: True); monkeypatch.setattr(G, "film_over", lambda: None)
    monkeypatch.setattr(CF.SF, "_rows", lambda p: {"script": {}, "voice0": {}, "voice": {}}); monkeypatch.setattr(CF, "room", lambda now: True)
    SPL._row(CF.IDEA, "idea1", NOW, json=json.dumps({"title": "Title One", "state": "taken"}))
    SPL._row(CF.PAPER, "SC1", NOW, json=json.dumps({"id": "SC1", "title": "Title One", "idea": "idea1", "step": "pictures", "jobs": 1, "begun": core.iso(NOW), "plan": {}}))
    monkeypatch.setattr(CF, "make", lambda p, wd, now: stop_it(p))


def _flow_stop(p):      # flowplan.begin, when the film's stop carries too few sheets: it raises exactly this
    FP._wait(p, CF.Held("money: its stop carries 1 painter sheets for 40 scenes"), {})


def _painter_stop(p):      # paintfilm.prepare, when the film's stop left the sheets out: _fallback gets exactly such words
    PF._fallback(p, {"painted": {"sheets": [], "flow": {}}}, "", "money: only 1 of 4 painter sheets are usable")


def _ask_stop(p):      # paintfilm.prepare, when the film's stop refused the sheet ask itself
    PF._fallback(p, {"painted": {"sheets": []}}, "", "its painter sheets were not asked (money: Rs 90 spent + Rs 40 still to come at usual is over Rs 100 (paint_sheets))")


@pytest.mark.parametrize("stop_it", [_flow_stop, _painter_stop, _ask_stop])
def test_a_flowing_film_over_its_own_stop_does_not_hold_every_other_film_for_ever(setting, monkeypatch, tmp_path, stop_it):
    _flowing(monkeypatch, setting, tmp_path, stop_it)
    for day in range(30): CF._film(NOW + dt.timedelta(days=day), False)
    paper = next(d for _r, d in CF.papers() if d["id"] == "SC1")
    assert CF.current() is None and not CF._owed(), ("the film still holds the machine after 30 days", paper.get("stuck"), paper.get("over_stop"))
    assert paper.get("over_stop") == 2 and "own_stop" not in paper      # tried once more, then the others go on; what is paid stays on its paper


@pytest.mark.parametrize("seller_down", [False, True])
def test_only_money_alone_is_a_wait_for_the_films_own_stop(tmp_path, monkeypatch, setting, seller_down):
    """The painter down is a wait that can pass: the film stays held and finished first, also when the money left one sheet out beside it."""
    from tests.test_flowplan_30dec import answer, film
    from whatifs import paintbuy as PB
    p, script, v, wd, _bought = film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: answer(prompt))
    buys = []
    def pays(q, what, need, after):
        if "painted sheet" in what:
            buys.append(what)
            if len(buys) > seller_down: raise CF.Held("money: no room for this sheet")
    monkeypatch.setattr(CF, "_pays", pays); monkeypatch.setattr(PB, "sheet_ready", lambda *a, **k: {"ready": False, "fault": "the seller is down"})
    with pytest.raises(CF.Waits) as got: PF.prepare(p, script, v, wd)
    assert isinstance(got.value, CF.Dear) is (not seller_down), str(got.value)
