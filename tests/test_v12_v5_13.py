"""v12 V5 step 13 (REVIEW CHANGE 12 c, RULINGS_U2k 8.0, RUL-MU2r2 H4 (4)): the features reading's cadence check is asked whatever OBSERVATORY_ON says -
it sits ABOVE the `if not on()` guard of `observatory.schedule_issues`, so it speaks in the launch state (OBSERVATORY_ON FALSE) too, and a fresh Sheet
(ORG_SINCE one day back, no features row) does not say it on its first day."""
import datetime as dt
from whatifs import core, observatory as OBS

NOW = dt.datetime(2026, 11, 27, 12, 0, tzinfo=dt.timezone.utc)
D = dt.timedelta(days=1)
LINE = "the features reading has waited 3 weeks or more for room under OBS_CAP_INR"


def _no_room(setting, since):
    """The launch state: the Observatory off, the weekly features reading on, the cap's room under FEATURES_EST_INR (cap 0), the organisation installed `since`."""
    setting("OBSERVATORY_ON", "FALSE"); setting("FEATURE_WATCH_ON", "TRUE"); setting("OBS_CAP_INR", "0"); setting("ORG_SINCE", core.iso(since))
    assert OBS.room_inr(core.store(), NOW) < core.S("FEATURES_EST_INR", float)


def test_three_weeks_without_room_for_the_features_reading_fail_the_cadence_check(setting):
    assert OBS.schedule_issues() == []                                                  # RULINGS_U2i 4: silent with its defaults
    _no_room(setting, NOW - 22 * D)                                                     # half run 1 (RULINGS_U2k 8.0): OBSERVATORY_ON FALSE, 22 days, no features row
    assert OBS.schedule_issues(now=NOW) == [LINE]
    setting("ORG_SINCE", core.iso(NOW - D))                                             # half run 2 (RULINGS_U2k 8.0): ORG_SINCE one day back, the same otherwise
    assert OBS.schedule_issues(now=NOW) == []                                           # a fresh Sheet does not say it on its first day
    assert OBS.schedule_issues(now=NOW + 21 * D) == [LINE]                              # 22 days after the install it is named
    core.store().append("Cost_Log", [{"ts": core.iso(NOW - 2 * D), "role": "features", "basis": "measured"}])
    assert OBS.schedule_issues(now=NOW) == []                                           # a features reading two days ago: nothing waits
    setting("FEATURE_WATCH_ON", "FALSE")
    assert OBS.schedule_issues(now=NOW + 30 * D) == []                                  # the weekly reading off: nothing is owed
