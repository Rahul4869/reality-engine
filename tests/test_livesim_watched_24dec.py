"""THE WATCHED LIVES (24 Dec 2026, WATCHED_RUNS.md part E): what tools/livesim.py had to learn before a life can be read by an observer. Fake mode, no keys. The longer lives here run on Linux in GitHub's strict run (WI_NO_SKIPS=1) or with LIVESIM_SHORT=1."""
import os, sys
import pytest
from whatifs import core

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ------------------------------------------------------------------ G5. the simulated sellers bill a voice by its seconds, as Google's page does
@pytest.mark.parametrize("at, rate", [("2026-12-29T06:00:00Z", 9.0), ("2027-01-12T06:00:00Z", 18.0)])
def test_the_simulated_google_bills_a_voice_as_its_own_reply_says(at, rate):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import livesim_world as W
    assert W.voice_usd(core.parse_iso(at).timestamp(), 250) == pytest.approx((250 * rate + 100 * rate / 18) / 1e6)      # ten seconds: 250 tokens of sound, 100 of text at half a dollar, one from January
    src = open(os.path.join(ROOT, "tools", "livesim_world.py"), encoding="utf-8").read(); assert 'self.pay(t, "google", 0.02)' not in src

def test_the_life_calls_a_hundredth_that_is_billed_and_not_booked_a_fault():
    src = open(os.path.join(ROOT, "tools", "livesim_checks.py"), encoding="utf-8").read(); assert "month * 1.25 + 150" not in src and "month * 1.01 + 10" in src
