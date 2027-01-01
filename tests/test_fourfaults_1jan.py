"""1 Jan 2027: four faults another reader proved in update 2, each with the run that showed it. Offline, fake makers."""
import json, os
import pytest
from whatifs import comicfilm as CF, freemotion as FM, governor as G, movers as MV, paintalive as PA, samplekinds as SK
from tests.test_movers_1jan import NEXT, Moved, film, flowing, go, month, moving, quiet      # noqa: F401 - fixtures

DEAR = "clip_mischief2_wide_5s"      # dearer than the machine's own paid part: it is asked after all of the machine's dollars


def test_a_fault_in_the_middle_of_a_lot_forgets_no_clip_that_is_paid(film, monkeypatch):      # noqa: F811
    p, s, wd, desk = film(20, brings=lambda n, go: False); keep, broke = CF._keep, []
    def _keep(*a, **k):
        if desk.sold and not broke: broke.append(1); raise RuntimeError("503: the sheet did not answer")
        return keep(*a, **k)
    monkeypatch.setattr(CF, "_keep", _keep); known = go(p, s, wd, desk); had = {n for n, _k, _t in desk.sold}; assert broke and len(had) >= 3
    assert len(known["views"]) + len(known.get("bought") or {}) == len(had) and p["beside_inr"] == pytest.approx(len(desk.sold) * MV.inr(NEXT), abs=.02)      # every one of them moves or lies ready, and every one is counted
    go(p, s, wd, desk, had=json.loads(json.dumps(known))); assert len({n for n, _k, _t in desk.sold}) == len(desk.sold) == 20      # and none is bought a second time


def test_a_short_is_asked_the_whole_price_of_the_dollars_it_takes_from_a_film(month, monkeypatch):      # noqa: F811
    """Free dollars a Short takes push the films onto paid ones: that is asked of the month too, and so is each film's own stop."""
    month(f"modal,{DEAR}"); need, over = PA.SHORT_USD, .1; cost = (need - over) * 117 + PA.bought_inr(over)      # the maker is named before its price is read: until then a scene is priced at Google's
    def asked(inr, **k): month(f"modal,{DEAR}", inr=inr, **k); monkeypatch.setattr(PA, "month_usd_left", lambda: (need, 10 * PA.FILM_USD + need - over)); return PA.short_usd()
    assert cost > 60 and asked(20.0) == pytest.approx(need - over) == asked(cost - 1) and asked(cost + 1) == need
    assert asked(5000.0, stop=600.0 + cost / 10 + .2) == need and asked(5000.0, stop=600.0 + cost / 10 - 1) < need

def test_neither_a_short_nor_a_clip_more_takes_the_months_reserve(month, monkeypatch, setting):      # noqa: F811
    setting("PAINT_GREAT_CLIPS", "2"); month(); inr = PA.bought_inr(PA.SHORT_USD) + 1; month(inr=inr); assert PA.short_usd() == PA.SHORT_USD      # priced once the maker is named, as above: at Google's price the reserve taken away was never felt
    clip = PA.great_inr(MV.great_kind(5.0) or PA.sold(5.0)); month(inr=10 * clip + 1); monkeypatch.setattr(G, "_pace_left", lambda *a: 10); assert PA.extra_great(10) == 1
    left = G.reserve_left_inr(CF.now_utc()); assert left > 0
    for what, inr_ in ((lambda: PA.extra_great(10), 10 * clip + 1), (PA.short_usd, inr)): month(inr=inr_); room = G.production_room_inr; monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: room() - left); assert what() == 0


def test_where_nobody_else_can_be_asked_the_machines_missing_key_is_told(film, monkeypatch):      # noqa: F811
    p, *_ = film(3); known = {"why": "the machine's key or its client is missing"}; [monkeypatch.delenv(k, raising=False) for k in FM.KEYS]; monkeypatch.setattr(PA, "FAKE", False); monkeypatch.setattr(PA, "ready", lambda: False)
    assert MV.paid(p) == MV.able(p) == [NEXT] and PA._shut(p, known) == "" and PA._reach(p)      # another maker stands behind it, and can be asked
    monkeypatch.setattr(SK, "_key", lambda pr: ""); assert MV.paid(p) and not MV.able(p) and PA._shut(p, known) == "key" and not PA._reach(p)


def test_a_judge_who_falls_silent_at_the_second_way_brakes_nobody(film):      # noqa: F811
    p, s, wd, desk = film(20, brings=lambda n, go: False, bad=lambda n, k: True); real, twice = desk.ask, lambda n: sum(1 for m, _k, _t in desk.sold if m == n) > 1
    def ask(system, prompt, images, ep): return None if system != PA.DIRECT and Moved.table and all(twice(desk.of[k]) for k in Moved.table) else real(system, prompt, images, ep)
    known = PA.order(p, s, wd, desk.take, ask, room=9.0); assert len(desk.sold) == 24 and len(known["bought"]) == 12 and not p.get("alive_brakes")      # what nobody looked at lies ready for the next visit
