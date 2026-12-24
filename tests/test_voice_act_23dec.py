"""THE VOICE TEST (the desk, 23 Dec 2026; the owner's word of that day: "Voice test, max Rs 100"): cards named voice-act-... have a stop of their own, Rs 100 for all of them
together, and a voice take of any card may say how steady it is spoken. No other stop moves. Fake mode, no keys, no network."""
import pytest
from whatifs import samplekinds as SK, samples as SMP
from tests.test_m0_samples import Hub, Seller, _buy, _gate, _ledger, _run, _worth, world  # noqa: F401 (world: the fixture)
from tests.test_stills_step_22dec import PAST
from tests.test_voices_step_22dec import _card, _spent, _voice

def _act(items=None, name="voice-act-two"): return _card(items or [_voice()], card_id=name)

class Steady(Seller):
    """The fake seller that also takes a steadiness, and writes it down only when it was asked for."""
    def __call__(self, kind, text, **kw):
        x = {k: kw.pop(k) for k in ("stability",) if k in kw}; a = super().__call__(kind, text, **kw); self.calls[-1].update(x); return a

def _tested(inr, run=104, name="voice-act-23dec"): return _run(ledger=_ledger(run, card=name, step="voices", rows=_worth(inr)), step="voices")


def test_the_voice_test_has_its_own_100_and_every_card_of_it_counts(world):
    g, *_ = _gate(world, Hub({103: _spent("voices", 18.18)}), card=_act()); assert g["go"] and g["ceiling_inr"] == 100.0      # what the older voices runs took is not taken from it
    g, *_ = _gate(world, Hub({103: _spent("voices", 18.18), 104: _tested(9)}), card=_act()); assert g["go"] and g["ceiling_inr"] == pytest.approx(91.0)
    g, *_ = _gate(world, Hub({104: _tested(60), 105: _tested(40.01, 105, "voice-act-three")}), card=_act()); assert not g["go"] and "no money is left" in g["why"]


def test_the_other_voices_cards_keep_their_30_and_the_test_is_not_counted_in_it(world):
    g, *_ = _gate(world, Hub({103: _spent("voices", 18.18), 104: _tested(90)}), card=_card([_voice()])); assert g["go"] and g["ceiling_inr"] == pytest.approx(11.82)
    g, *_ = _gate(world, Hub({103: _spent("voices", 30.01)}), card=_card([_voice()], card_id="my-voice-act-1")); assert not g["go"] and "no money is left" in g["why"]      # only a name that begins so


def test_the_test_stays_inside_the_month_and_moves_no_other_stop(world):
    g, *_ = _gate(world, Hub({**PAST, 103: _spent("stills", 95)}), card=_act()); assert g["go"] and g["ceiling_inr"] == 100.0      # 504 are used by the sample runs
    g, *_ = _gate(world, Hub({**PAST, 103: _spent("stills", 95)}), card=_card([_voice()])); assert not g["go"] and "no money is left" in g["why"]
    assert SMP.ceiling("voices", {}, 12.0, card_id="voice-act-two") == 12.0
    past = {"1": {"inr": 90.0, "step": "voices", "card_id": "voice-act-23dec"}}
    assert SMP.ceiling("r2", past, 5000.0) == 410.0 and SMP.ceiling("stills", past, 5000.0) == 70.0 and SMP.ceiling("voices", past, 5000.0) == 30.0


@pytest.mark.parametrize("bad", [-0.1, 1.01, "0.3", True, None])
def test_a_steadiness_is_a_number_from_0_to_1(bad):
    probs = SMP.check_card(_card([_voice(stability=bad)]), {}); assert any("stability: a number from 0 to 1" in x for x in probs), probs


def test_a_steadiness_belongs_to_an_elevenlabs_take_only():
    assert SMP.check_card(_card([_voice(stability=0.3), _voice(1, stability=0), _voice(2, stability=1)]), {}) == []
    for kind in ("voice_google", "pic_google"):
        it = {"key": "x", "kind": kind, "text": "TEST WORDS", "stability": 0.3, **({"voice": "Kore"} if kind == "voice_google" else {})}
        assert any(f"stability: {kind} takes none" in x for x in SMP.check_card(_card([it]), {})), kind


def test_it_is_handed_on_and_an_item_without_one_is_asked_as_before(tmp_path):
    s = Steady(); _L, st = _buy(tmp_path, _act([_voice(stability=0.3), _voice(1)]), s, ceiling=30.0)
    assert st == ["paid"] * 2 and s.calls[0]["stability"] == 0.3 and "stability" not in s.calls[1]


def test_the_seller_gets_it_and_half_stays_the_rule(monkeypatch):
    sent = []; monkeypatch.setenv("FAL_KEY", "k"); monkeypatch.setattr(SK, "_fal", lambda model, body, http: (sent.append(body), ("failed", {}, "422"))[1])
    for x in (0.0, 0.3, None): SK.call("voice_el_v4", "TEST WORDS", voice="Brian", stability=x)
    assert [b["stability"] for b in sent] == [0.0, 0.3, 0.5]
    for x in (2, True, "0.3"): assert SK.call("voice_el_v4", "TEST WORDS", voice="Brian", stability=x)["state"] == "failed"
    assert SK.call("music_1min", "TEST WORDS", stability=0.3)["state"] == "failed" and len(sent) == 3

def test_a_used_up_500_no_longer_shuts_the_voice_test_and_its_own_100_still_does(world):
    """24 Dec 2026: his Rs 100 lay inside the Rs 500 of the sample runs, of which Rs 489 were gone: the test could not buy what he had allowed. His 500 (item 853) was for the sample runs, his 100 (item 1232) for the voices."""
    full = {"1": {"inr": 500.0, "step": "r2", "card_id": "k12"}}; act = lambda inr: {"2": {"inr": inr, "step": "voices", "card_id": "voice-act-23dec"}}
    assert SMP.ceiling("voices", {**full, **act(8.92)}, 5000.0, card_id="voice-act-shoes") == pytest.approx(91.08) and SMP.ceiling("voices", {**full, **act(100.0)}, 5000.0, card_id="voice-act-shoes") == 0.0
    assert SMP.ceiling("voices", full, 40.0, card_id="voice-act-shoes") == 40.0 and SMP.ceiling("voices", full, 0.0, card_id="voice-act-shoes") == 0.0      # never past the month's room

@pytest.mark.parametrize("step, card", [("voices", "voices-22dec"), ("voices", "my-voice-act-1"), ("stills", "first-pictures"), ("r1s1", "voice-act-film"), ("r2", "voice-act-film")])
def test_every_other_card_stays_inside_the_500_and_the_voice_test_counts_in_it(step, card):
    past = {"1": {"inr": 490.0, "step": "r2", "card_id": "k12"}, "2": {"inr": 8.0, "step": "voices", "card_id": "voice-act-23dec"}}; assert SMP.ceiling(step, past, 5000.0, card_id=card) <= 2.0
    past["1"]["inr"] = 500.0; assert SMP.ceiling(step, past, 5000.0, card_id=card) == 0.0      # and the name alone opens nothing: pictures and clips under it stay inside
