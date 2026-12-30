"""A film's YouTube id keeps its letters' case on every road of the weekly card's answer (a claim names the film by it)."""
import pytest
from whatifs import core, notify as NT, preview as PV, shown as SHOWN, unwatched as UNW
from whatifs import dash as D

VID = "aB3xYz_-9Qk"


@pytest.mark.parametrize("road", ["mail", "issue", "dash", "typed in small letters"])
def test_the_claim_stands_on_exactly_that_id(monkeypatch, road):
    got = []
    monkeypatch.setattr(SHOWN, "claim", lambda vid, *a, **k: got.append(vid) or "recorded")
    UNW.register()
    card = NT.send(UNW.STUDIO_KIND, "Which film?", [("Film 1", f"STUDIO FILM {VID}")], tier="now", default="nothing is recorded", expires_h=24, dedupe_key=f"studio|{road}")
    aid = card if isinstance(card, str) else core.store().rows("Owner_Actions")[-1]["id"]
    if road == "mail": NT.answer(aid, f"STUDIO FILM {VID}", who="link")
    elif road == "issue": PV.decide(f"ACT {aid} STUDIO FILM {VID}")
    elif road == "dash": assert D.route(f"ACT|{aid}|0")[0]
    else: NT.answer(aid, f"studio film {VID}", who="wa")
    assert got == [VID]
