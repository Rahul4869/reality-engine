"""A BET BETWEEN THE BARS IS NOT SETTLED (TINY_NUMBERS row 12, OPEN_ROWS row 21, 23 Dec 2026). A rule that truly helped by six points was thrown away about eight times in ten, because ten Shorts
a side cannot show so little. Now a gap between the two bars lets the trial go on; only a real loss (as far under as a win is over) retires it, and 90 days still end it as unanswered."""
import datetime as dt
import pytest
from whatifs import core, playbook as PB
from tests import test_learn_trial as T
from tests.test_learn_trial import NOW, DAY, _world      # noqa: F401 (its fixture sets the same world)

@pytest.fixture(autouse=True)
def _share(setting): setting("SHORT_TRIAL_GAP_900", "0"); setting("SHORT_TRIAL_UNSETTLED_ON", "TRUE")

@pytest.mark.parametrize("on,off", [(0.50, 0.44), (0.44, 0.44), (0.44, 0.50)])
def test_six_points_either_way_goes_on(on, off):
    rid = T.rule(); other = T.rule("Start with the sound of the thing.", "queued"); T.played(rid, 10, 10, on, off); PB.short_daily(NOW)
    assert T.row(rid)["status"] == "trial" and T.row(other)["status"] == "queued" and int(T.row(rid)["plays_on"]) == 10

def test_a_real_loss_retires_and_a_real_win_is_kept():
    rid = T.rule(); T.played(rid, 10, 10, 0.30, 0.60); PB.short_daily(NOW); assert T.row(rid)["status"] == "retired" and "did worse" in T.row(rid)["note"]
    rid = T.rule("End the last line on the first one's word."); T.played(rid, 10, 10, 0.60, 0.44); PB.short_daily(NOW); assert T.row(rid)["status"] == "active"

def test_more_shorts_settle_it_later():
    rid = T.rule(); T.played(rid, 10, 10, 0.50, 0.44); PB.short_daily(NOW); assert T.row(rid)["status"] == "trial"
    T.played(rid, 10, 10, 0.70, 0.44); PB.short_daily(NOW); r = T.row(rid); assert r["status"] == "active" and int(r["plays_on"]) == 20

def test_ninety_days_still_end_it():
    rid = T.rule(since=NOW - 90 * DAY); T.played(rid, 10, 10, 0.50, 0.44); PB.short_daily(NOW); r = T.row(rid)
    assert r["status"] == "retired" and "not settled" in r["note"] and "10 Shorts told to" in r["note"]

def test_the_counts_past_900_have_the_same_middle(setting):
    setting("SHORT_TRIAL_GAP_900", "3")
    for text, on, off, want in (("One thing leads from the first line to the last.", 4, 2, "trial"), ("The second picture answers the first one.", 1, 5, "retired"), ("The number climbs from line to line.", 6, 2, "active")):
        rid = T.rule(text); core.store().update("Playbook", "rule_id", rid, {"plays_on": 10, "sum_on": on, "plays_off": 10, "sum_off": off}); PB.judge_shorts(core.store(), NOW)
        assert T.row(rid)["status"] == want, (text, T.row(rid)); core.store().update("Playbook", "rule_id", rid, {"status": "retired"})

def test_switched_off_the_old_rule_stands(setting):
    setting("SHORT_TRIAL_UNSETTLED_ON", "FALSE"); rid = T.rule(); T.played(rid, 10, 10, 0.50, 0.44); PB.short_daily(NOW); assert T.row(rid)["status"] == "retired"
