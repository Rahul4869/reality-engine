"""The motion test's own purse (samples.MOTION_TEST): Rs 250 over all its cards, pictures and clips together, beside the 500, and nothing of it for any other card."""
import json, pytest
from whatifs import samplekinds as SK, samples as SMP

RATE = SMP.USD_INR_FLOOR


def ran(*rows): return {str(n): {"inr": float(inr), "step": step, "card_id": cid, "card_hash": "", "facts": {}} for n, (cid, step, inr) in enumerate(rows, 1)}


FULL = (("tornado-1", "r1s1", 49.65), ("tornado-1", "r1s2", 207.96), ("tornado-1", "r2", 151.57), ("first-pictures", "stills", 53.14), ("voice-ice", "voices", 12.13), ("voice-act-shoes", "voices", 41.89), ("voice-film-one-c3", "voices", 262.52))


def test_the_motion_test_has_its_own_stop_over_pictures_and_clips_together():
    assert SMP.MOTION_TEST_MOST_INR == 250.0
    left = lambda step, *more: SMP.ceiling(step, ran(*FULL, *more), 1e6, RATE, "motion-test-pics")
    assert left("r1s1") == left("r1s2") == 250.0                                                    # the 500 is used up, and it has nothing to do with that
    assert left("r1s2", ("motion-test-pics", "r1s1", 50.0)) == 200.0 and left("r1s1", ("motion-test-b", "r1s2", 60.0), ("motion-test-pics", "r1s1", 50.0)) == 140.0      # every card of the test, whatever its step
    assert left("r1s2", ("motion-test-pics", "r1s1", 56.0), ("motion-test-b", "r1s2", 194.0)) == 0.0 == left("r1s1", ("motion-test-b", "r1s2", 300.0))      # 250 used: nothing
    assert SMP.ceiling("r1s1", ran(*FULL), 31.0, RATE, "motion-test-pics") == 31.0 and SMP.ceiling("r1s1", ran(*FULL), 0.0, RATE, "motion-test-pics") == 0.0      # never past the month's room


@pytest.mark.parametrize("step", SMP.STEPS)
def test_no_other_card_gets_anything_from_it(step):
    for cid in ("tornado-2", "motion-1", "motiontest-1", "my-motion-test-1", "voice-ice-2"): assert SMP.ceiling(step, ran(*FULL), 1e6, RATE, cid) == 0.0, cid      # the 500 stays shut
    if step not in SMP.RUN1: assert SMP.ceiling(step, ran(*FULL), 1e6, RATE, "motion-test-x") == 0.0                                                 # a card of another step does not open it by its name
    assert (SMP.RUN1_MOST_INR, SMP.BOTH_MOST_INR, SMP.STILLS_MOST_INR, SMP.VOICES_MOST_INR, SMP.VOICE_ACT_MOST_INR, SMP.VOICE_FILM_MOST_INR, SMP.VOICE_FILM_OWN_INR, SMP.R1S2_RESERVE_USD) == (300.0, 500.0, 70.0, 30.0, 100.0, 140.0, {"one": 218.0}, 2.04)
    fresh = {s: SMP.ceiling(s, {}, 1e6, RATE, "tornado-2") for s in SMP.STEPS}; assert fresh == {"r1s1": pytest.approx(300 - 2.04 * RATE), "r1s2": 300.0, "r2": 500.0, "stills": 70.0, "voices": 30.0}
    assert SMP.ceiling("r2", ran(("motion-test-b", "r1s2", 200.0)), 1e6, RATE, "tornado-2") == 300.0      # what the test spends still counts in the 500 of every other card


def _card(kind, cid="motion-test-b"):
    return {"card_id": cid, "step": "r1s2", "prev_runs": ["1"], "items": [{"key": "a.1", "kind": kind, "text": "TEST WORDS", **({"start": "a"} if SK.KINDS[kind]["start"] else {"voice": "Kore"} if SK.KINDS[kind]["voice"] else {})}]}


def test_the_test_buys_only_its_paintings_and_the_makers_on_trial():
    known = {"a": "1/a.png"}
    for k in (*SK.NEXT_MAKERS, "pic_google", "pic_google_wide"): assert SMP.check_card(_card(k), known) == [], k
    for k in ("clip_omni_720_3s", "clip_heygen_768_5s", "clip_h3max_768_3s", "music_1min", "voice_google", "pic_gpt_wide"):
        assert any("the motion test buys" in p for p in SMP.check_card(_card(k), known)), k
        assert SMP.check_card(_card(k, "tornado-2"), known) == [], k                                 # every other card as before
