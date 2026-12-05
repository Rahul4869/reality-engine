"""v12 V5 step 13 (REVIEW CHANGE 12 c, RULINGS_U2k 8.0, RUL-MU2r2 H4 (4)): the features reading's cadence check is asked whatever OBSERVATORY_ON says -
it sits ABOVE the `if not on()` guard of `observatory.schedule_issues`, so it speaks in the launch state (OBSERVATORY_ON FALSE) too, and a fresh Sheet
(ORG_SINCE one day back, no features row) does not say it on its first day."""
import datetime as dt
from whatifs import core, observatory as OBS

NOW = dt.datetime(2026, 11, 27, 12, 0, tzinfo=dt.timezone.utc)
D = dt.timedelta(days=1)
LINE = "the features reading has waited 3 weeks or more for room under OBS_CAP_INR"
LINE_D2 = "the features reading has waited 3 weeks or more for room under R&D's cap (ORG_CAPS_INR D2)"
LINE_BOTH = "the features reading has waited 3 weeks or more for room under OBS_CAP_INR and R&D's cap (ORG_CAPS_INR D2)"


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


def test_the_features_line_reads_the_room_that_holds_the_reading_not_only_the_observatory_cap(setting):
    """RUL-MU2r SF F1: the weekly reading waits on R&D's cap (facts_watch._room: D2's cap less its spend, less this month's features calls, plus one
    estimate), not on OBS_CAP_INR. The Observatory's own cap untouched (room 150 against 8) and D2's cap used up: a reading 22 days old is named."""
    from whatifs import facts_watch as FW
    setting("OBSERVATORY_ON", "FALSE"); setting("FEATURE_WATCH_ON", "TRUE"); setting("ORG_SINCE", core.iso(NOW - 22 * D))
    assert OBS.room_inr(core.store(), NOW) >= core.S("FEATURES_EST_INR", float) and FW._room(core.store(), NOW)       # room under both caps
    assert OBS.schedule_issues(now=NOW) == []                                                                       # the reading is not held: nothing waits
    setting("ORG_CAPS_INR", '{"D2": 0}')
    assert OBS.room_inr(core.store(), NOW) >= core.S("FEATURES_EST_INR", float) and not FW._room(core.store(), NOW)   # only R&D's cap is used up
    assert OBS.schedule_issues(now=NOW) == [LINE_D2]                                                                # RUL-MU2s 6: held by R&D's cap alone - the line names R&D's cap, not OBS_CAP_INR
    setting("OBS_CAP_INR", "0"); assert OBS.schedule_issues(now=NOW) == [LINE_BOTH]                                 # both caps short: both named


def test_the_features_line_is_asked_while_the_observatory_is_on_too(setting):
    """RUL-MU2r TG F5: the line sits above the `on()` guard AND is carried into every later return (`p0 = pf + ...`): with the Observatory ON, the same
    no-room / 22-day state names it - alone beside a valid watch-list, and first beside the missing-watch-list line."""
    _no_room(setting, NOW - 22 * D); setting("OBSERVATORY_ON", "TRUE")
    out = OBS.schedule_issues(now=NOW)
    assert out[0] == LINE and len(out) == 2 and "names no channel" in out[1]                                         # no watch-list: the features line first
    setting("OBS_WATCHLIST", "lane:UCobs01")
    assert OBS.schedule_issues(now=NOW) == [LINE]                                                                   # a valid watch-list, no room for 3 watches: the line alone
    setting("OBS_WATCHLIST", "lane:UCobs01, nowhere:UCobs02")
    out = OBS.schedule_issues(now=NOW)
    assert out[0] == LINE and len(out) == 2 and "cannot read" in out[1]                                              # an unreadable entry: the line first, then that line


def test_the_features_line_follows_the_newest_features_row_and_no_summary_row_counts(setting):
    """RUL-MU2r TG F6: the `seen` road. A features row older than 21 days names the line; a "summary" row is no reading; a newer features row clears it."""
    _no_room(setting, NOW - 60 * D)

    def row(ts, basis): core.store().append("Cost_Log", [{"ts": core.iso(ts), "role": "features", "basis": basis}])
    row(NOW - 22 * D, "measured")
    assert OBS.schedule_issues(now=NOW) == [LINE]                                                                   # the newest features row is 22 days old
    row(NOW - D, "summary")
    assert OBS.schedule_issues(now=NOW) == [LINE]                                                                   # a summary row a day ago is no reading
    row(NOW - 2 * D, "measured")
    assert OBS.schedule_issues(now=NOW) == []                                                                       # a newer reading: nothing waits (the newest, not the oldest)


def test_an_unreadable_org_since_with_no_features_row_names_the_line(setting):
    """RUL-MU2r TG F6: the `since is None` road - the install date cannot be read and no features row exists: the reading counts as waiting."""
    _no_room(setting, NOW - D); setting("ORG_SINCE", "")
    assert core.parse_iso(core.S("ORG_SINCE") or "") is None
    assert OBS.schedule_issues(now=NOW) == [LINE]


def test_the_features_line_reaches_rnds_cadence_check_once_whatever_observatory_on_says(setting):
    """RUL-MU2s 4 (RD-MU2s SF F1 = TG F1; RULINGS_U2k 8.0): the real road - rnd.cadence_issues, the only caller of schedule_issues - names the line in the
    launch state (OBSERVATORY_ON FALSE) and exactly once with the Observatory on."""
    from whatifs.org import rnd as RND
    for k in ("ORG_ON", "PALACE_ON", "RESEARCH_ON"): setting(k, "TRUE")                 # cadence_issues judges nothing while the organisation or research is off (rnd.py:485)
    _no_room(setting, NOW - 22 * D)                                                     # OBSERVATORY_ON FALSE, OBS_CAP_INR 0, ORG_SINCE 22 days back (past GRACE_H 48), no features row
    p, _, na = RND.cadence_issues(core.store(), NOW); assert not na and p.count(LINE) == 1, (p, na)
    setting("OBSERVATORY_ON", "TRUE")
    p, _, na = RND.cadence_issues(core.store(), NOW); assert not na and p.count(LINE) == 1, (p, na)
