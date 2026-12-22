"""THE STILLS STEP (the desk, 22 Dec 2026): the sample maker's step "stills" buys pictures only, on the man's kept sheet, with its own stop of Rs 70 inside
the Rs 500 of all sample runs. The tests of tests/test_first_pictures.py (branch desk/slate-22dec, 192be05c) that need samples.py alone, word for word; the
others come with the slate. Fake mode, no keys, no network."""
import os
import pytest
from whatifs import looks as LK, samples as SMP
from tests.test_m0_samples import Hub, Seller, _buy, _gate, _item, _ledger, _run, _worth, world  # noqa: F401 (world: the fixture)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEPT = "kept:sheet_B"


def _card(items=None, **kw):
    return dict({"card_id": "first-pictures", "step": "stills", "prev_runs": [], "items": items or [_item(f"p{i}", refs=[KEPT]) for i in range(5)]}, **kw)

PAST = {101: _run(ledger=_ledger(101, card="run-one", rows=_worth(257.61))), 102: _run(ledger=_ledger(102, card="run-one", step="r2", rows=_worth(151.57)))}      # as counted on 22 Dec: Rs 409.18

def test_the_stills_step_has_its_own_stop_of_70_and_the_500_of_all_runs_holds(world):
    stills = lambda inr, card="other-stills": _run(ledger=_ledger(103, card=card, step="stills", rows=_worth(inr)), step="stills")
    g, gh, p = _gate(world, Hub(PAST), card=_card()); assert g["go"] and g["ceiling_inr"] == 70.0 and gh["step"] == "stills" and gh["prev"] == "false", g
    g, *_ = _gate(world, Hub({**PAST, 103: stills(30)}), card=_card([_item("p1", refs=[KEPT])])); assert g["go"] and g["ceiling_inr"] == pytest.approx(40.0)      # every stills run together, not each
    g, *_ = _gate(world, Hub({**PAST, 103: stills(70)}), card=_card()); assert not g["go"] and "no money is left" in g["why"]
    g, *_ = _gate(world, Hub({**PAST, 104: _run(ledger=_ledger(104, card="run-two", step="r2", rows=_worth(60)))}), card=_card([_item("p1")])); assert g["ceiling_inr"] == pytest.approx(500 - 409.18 - 60)
    g, *_ = _gate(world, Hub({**PAST, 104: _run(ledger=_ledger(104, card="run-two", step="r2", rows=_worth(60)))}), card=_card()); assert not g["go"] and "pass this run's ceiling" in g["why"]      # five at their bounds: Rs 35.10
    g, *_ = _gate(world, Hub(PAST), card=dict(_card([_item("p1")]), step="r1s1")); assert not g["go"] and "no money is left" in g["why"]      # run 1's own stop: untouched
    past = {"1": {"inr": 60.0, "step": "stills"}, "2": {"inr": 380.0, "step": "r2"}}
    assert SMP.ceiling("r2", past, 5000.0) == 60.0 and SMP.ceiling("r1s2", past, 5000.0) == 60.0 and SMP.ceiling("stills", past, 5000.0) == 10.0 and SMP.ceiling("stills", {}, 25.0) == 25.0


@pytest.mark.parametrize("card, why", [(_card([_item("c", "clip_h3max_768_3s", start="p1")]), "step stills buys pictures only"), (_card([_item("v", "voice_el_v4", voice="v1")]), "step stills buys pictures only"),
                                       (_card(prev_runs=["101"]), "prev_runs: [] for stills"), (_card([_item("p1", refs=["kept:sheet_A"])]), "'kept:sheet_A' is no earlier item"),
                                       (_card([_item("p1", refs=[KEPT])], step="r1s1"), f"'{KEPT}' is no earlier item")], ids=["clip", "voice", "prev", "unknown_sheet", "kept_in_run_1"])
def test_a_stills_card_buys_pictures_on_the_kept_sheet_and_nothing_else(card, why):
    probs = SMP.check_card(card, {}); assert any(why in x for x in probs), probs


def test_the_kept_sheets_own_bytes_go_with_each_picture_and_a_changed_file_is_refused(tmp_path, monkeypatch):
    sheet = open(os.path.join(ROOT, "whatifs", "data", "figure", "sheet_B.png"), "rb").read(); s = Seller()
    L, st = _buy(tmp_path / "1", _card(), s, ceiling=70.0)
    assert st == ["paid"] * 5 and all(c["refs"] == [(sheet, "image/png")] and c["kind"] == "pic_google" for c in s.calls)
    monkeypatch.setattr(LK, "SHEET_KEPT", {"B": (LK.SHEET_KEPT["B"][0], "0" * 64)}); s = Seller()
    L, st = _buy(tmp_path / "2", _card(), s, ceiling=70.0)
    assert st == ["held"] * 5 and s.calls == [] and "source not bought: " + KEPT in L["rows"][0]["why"] and SMP.count_inr(L) == 0      # another man is never bought
