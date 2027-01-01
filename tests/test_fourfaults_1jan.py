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
