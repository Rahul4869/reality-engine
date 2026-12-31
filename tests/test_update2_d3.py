"""UPDATE2 D3 (Duet 20D finding 3): a blind voice card that fails is never paid again without limit. Each paid try is counted in its own cell
(ELEVEN_TRIAL_TRIES, '<YYYY-MM> <n>'), stamped BEFORE anything is paid; at most ELEVEN_TRIAL_TRIES_MAX tries a month (ships 2); and the card has
its own line in costguard.lines. Case: ELEVEN_MONTH_USD 0 (Eleven cannot speak): take 1 falls back to Google and fails - three calls pay at most
two Google takes, the third pays nothing. Fake mode (the fal stand-in of tests/test_tools_v_eleven.py)."""
import pytest
from whatifs import core, costguard as CG, voice_trial as VL
from tests.test_tools_v_eleven import fal, tts      # noqa: F401  (the fixture and its TTS requests)
from tests.test_duet20_f12_blind_door import short  # noqa: F401  (the made Short and its Google calls)


def _gemini_rows(): return [r for r in core.store().rows("Cost_Log") if r.get("item") == "gemini_tts"]


def test_the_cells_ship_two_tries_a_month():
    assert core.DEFAULTS["ELEVEN_TRIAL_TRIES_MAX"][0] == "2" and core.DEFAULTS["ELEVEN_TRIAL_TRIES"][0] == ""
    keys = list(core.DEFAULTS); i = keys.index("ELEVEN_TRIAL_AT")
    assert {"ELEVEN_TRIAL_TRIES", "ELEVEN_TRIAL_TRIES_MAX"} <= set(keys[i - 2:i + 3]), keys[i - 2:i + 3]      # beside the ELEVEN_ cells


def test_a_failing_card_pays_at_most_two_tries_and_the_third_pays_nothing(fal, short, setting):      # noqa: F811 (the fixtures, imported above)
    sh, calls = short; setting("ELEVEN_MONTH_USD", "0")
    paid = []
    for _ in range(3):
        assert VL.trial(short=sh) == {} and not core.S("ELEVEN_TRIAL_AT")
        paid.append((len(calls), len(_gemini_rows())))
    assert paid[0][0] > 0, paid                                          # the first try really paid a Google take (the case reproduced)
    assert paid[2] == paid[1], paid                                      # the third call paid nothing
    assert paid[1][0] <= 2 * paid[0][0], paid                            # at most two tries paid
    assert core.S("ELEVEN_TRIAL_TRIES").split()[1] == "2"


def test_a_new_month_gives_the_tries_again(fal, short, setting):      # noqa: F811 (the fixtures, imported above)
    sh, calls = short; setting("ELEVEN_MONTH_USD", "0"); setting("ELEVEN_TRIAL_TRIES", "2026-01 2")      # last spent in another month
    VL.trial(short=sh)
    assert len(calls) > 0 and core.S("ELEVEN_TRIAL_TRIES") == core.now_utc().strftime("%Y-%m") + " 1"


def test_the_blind_card_has_its_own_costguard_line():
    L = CG.lines("voice_trial")
    assert len(L) == 1 and L[0]["key"] == "voice_trial" and L[0]["n"] == 2 and L[0]["unit_inr"] > 0, L
    assert abs(L[0]["unit_inr"] - VL.try_inr()) < 0.01 and "ELEVEN_TRIAL_TRIES_MAX" in L[0]["what"]
