"""THE VOICES STEP (the desk, 22 Dec 2026): the sample maker's step "voices" buys voice takes only, as a card of its own, with its own stop of Rs 30 over
every voices run together, inside the Rs 500 of all sample runs. Fake mode, no keys, no network."""
import pytest
from whatifs import samples as SMP
from tests.test_m0_samples import Hub, Seller, _buy, _gate, _item, _ledger, _run, _worth, world  # noqa: F401 (world: the fixture)
from tests.test_stills_step_22dec import PAST

IDS = ("JBFqnCBsd6RMkjVDRZzb", "6WwXjDDEMyNmFG95zycZ", "8dEUmyPMdDdK91vboYih", "gOupLcAkjEnguROwi4oS", "fnYMz3F5gMEDGMWcH1ex")

def _voice(n=0, **kw): return _item(f"voice.{n}", "voice_el_v4", voice=IDS[n], **kw)

def _card(items=None, **kw):
    return dict({"card_id": "lasting-voices", "step": "voices", "prev_runs": [], "items": items or [_voice(n) for n in range(5)]}, **kw)

def _spent(step, inr, run=103): return _run(ledger=_ledger(run, card="other-" + step, step=step, rows=_worth(inr)), step=step)


def test_the_voices_step_has_its_own_stop_of_30_and_the_second_run_counts_the_first(world):
    assert (SMP.RUN1_MOST_INR, SMP.BOTH_MOST_INR, SMP.STILLS_MOST_INR, SMP.VOICES_MOST_INR, SMP.R1S2_RESERVE_USD) == (300.0, 500.0, 70.0, 30.0, 2.04)      # the older stops and the clips' reserve as they were
    g, gh, p = _gate(world, Hub(PAST), card=_card()); assert g["go"] and g["ceiling_inr"] == 30.0 and gh["step"] == "voices" and gh["prev"] == "false", g
    g, *_ = _gate(world, Hub({**PAST, 103: _spent("voices", 9)}), card=_card([_voice()])); assert g["go"] and g["ceiling_inr"] == pytest.approx(21.0)
    g, *_ = _gate(world, Hub({**PAST, 103: _spent("voices", 9)}), card=_card([_voice(n, text="a" * 500) for n in range(5)])); assert not g["go"] and "pass this run's ceiling" in g["why"]      # five of 500 letters at the price and a tenth (28 Dec: by letters)
    g, *_ = _gate(world, Hub({**PAST, 103: _spent("voices", 30.01)}), card=_card([_voice()])); assert not g["go"] and "no money is left" in g["why"]


def test_all_steps_together_never_pass_500(world):
    g, *_ = _gate(world, Hub({**PAST, 103: _spent("stills", 53.14)}), card=_card()); assert g["go"] and g["ceiling_inr"] == 30.0      # as it stands on 22 Dec: Rs 37.68 left of the 500
    g, *_ = _gate(world, Hub({**PAST, 103: _spent("stills", 70)}), card=_card([_voice()])); assert g["go"] and g["ceiling_inr"] == pytest.approx(500 - 409.18 - 70)
    past = {str(n): {"inr": inr, "step": step} for n, (step, inr) in enumerate((("r1s1", 100.0), ("r1s2", 150.0), ("r2", 160.0), ("stills", 60.0), ("voices", 20.0)))}      # Rs 490 of all
    assert SMP.ceiling("voices", past, 5000.0) == 10.0 == SMP.ceiling("stills", past, 5000.0) == SMP.ceiling("r2", past, 5000.0) == SMP.ceiling("r1s2", past, 5000.0)      # a voices run counts in every other step's total
    past["9"] = {"inr": 10.0, "step": "voices"}; assert [SMP.ceiling(s, past, 5000.0) for s in SMP.STEPS] == [0.0] * len(SMP.STEPS)
    assert SMP.ceiling("voices", {}, 12.0) == 12.0      # never past the month's room


@pytest.mark.parametrize("card, why", [(_card([_item("c", "clip_h3max_768_3s", start="p1")]), "step voices buys voice takes only"), (_card([_item("p1")]), "step voices buys voice takes only"),
                                       (_card([_item("m", "music_1min")]), "step voices buys voice takes only"), (_card(prev_runs=["101"]), "prev_runs: [] for voices"),
                                       (dict(_card(), step="stills"), "step stills buys pictures only")], ids=["clip", "picture", "music", "prev", "voices_in_stills"])
def test_a_voices_card_buys_voice_takes_and_nothing_else(card, why):
    probs = SMP.check_card(card, {}); assert any(why in x for x in probs), probs


def test_five_ids_are_bought_once_each_and_the_older_steps_keep_their_order(tmp_path):
    assert SMP.check_card(_card(), {}) == []
    s = Seller(); L, st = _buy(tmp_path / "1", _card(), s, ceiling=30.0)
    assert st == ["paid"] * 5 and [c["voice"] for c in s.calls] == list(IDS) and {c["kind"] for c in s.calls} == {"voice_el_v4"}
    assert SMP.STEPS[:4] == ("r1s1", "r1s2", "r2", "stills") and "r2" not in SMP.FIRST and "r1s2" not in SMP.FIRST      # what a card may build on is as it was
