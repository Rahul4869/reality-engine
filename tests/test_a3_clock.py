"""Desk A3 (22 Dec 2026): two clock faults, found by the free rehearsal going red or green by the hour (DUET/REPORT_JOB_46.md).
(a) tools/rehearsal.py built the long episode's id from the run's clock ("EP" + the UTC minute): the fake film is seeded by the id, so a pull request
    could go red or green by the hour. The id is now one fixed stand-in (tools/sweep.py's own START: the path GitHub's Checks run is the sweep's
    rehearsal mode with a fixed id) - the same id, so the same fake film, at any hour.
(b) shorts2._budget_ok asked governor.episodes_left_this_month() for no day, so a run given its own `now` still counted the real calendar's Saturdays.
Each rule both ways. No keys, no network."""
import datetime as dt, inspect, re
import pytest
from whatifs import core, governor as G, publicdoor as DOOR, shorts2 as SH

UTC = dt.timezone.utc


# ------------------------------------------------------------------ (a) the rehearsal's episode id does not read the clock
def test_the_rehearsals_episode_id_is_the_same_at_any_hour(monkeypatch):
    from tools import rehearsal as REH
    ids = []
    for clock in (dt.datetime(2026, 12, 20, 9, 2, tzinfo=UTC), dt.datetime(2026, 12, 22, 23, 41, tzinfo=UTC), dt.datetime(2027, 1, 3, 0, 0, tzinfo=UTC)):
        monkeypatch.setattr(core, "now_utc", lambda c=clock: c)
        ids.append(REH.episode_id())
    assert len(set(ids)) == 1 and re.fullmatch(r"EP\d{12}", ids[0]) and ids[0] == REH.STAND_IN_EP, ids
    assert REH.episode_id("EP209901020900") == "EP209901020900"                         # a fixed id given by the sweep still wins, as before


def test_the_stand_in_id_is_the_sweeps_own_first_id_and_in_the_future():
    """The sweep's ids are future-dated on purpose (the organisation's checks judge an episode made after ORG_SINCE): the stand-in is the first of them,
    so the rehearsal that GitHub runs is the one the sweep already walks - and it is not a past id, so no replay wrap is switched on."""
    from tools import rehearsal as REH, sweep as SW
    assert REH.STAND_IN_EP == SW.fixed_ids(1)[0]
    assert dt.datetime.strptime(REH.STAND_IN_EP[2:], "%Y%m%d%H%M").replace(tzinfo=UTC) > dt.datetime(2098, 1, 1, tzinfo=UTC)


def test_the_rehearsal_builds_no_id_from_the_clock():
    """Pins the text: run() takes its id from episode_id(), and no line of the file turns the run's minute into an "EP" id."""
    from tools import rehearsal as REH
    src = inspect.getsource(REH)
    assert 'epid = episode_id(ep_id)' in inspect.getsource(REH.run), "run() must take the long episode's id from episode_id()"
    assert not re.search(r'"EP"\s*\+\s*now_utc\(\)', src), "an episode id built from the wall clock is back in tools/rehearsal.py"


# ------------------------------------------------------------------ (b) _budget_ok counts the long slots on the run's own day
def _room(monkeypatch, seen=None):
    """A month with money to spare and ten long slots allowed, so that the only number left to move is the count of Saturdays the day leaves."""
    monkeypatch.setattr(G, "production_room_inr", lambda: 1e6); monkeypatch.setattr(G, "full_episode_inr", lambda *a, **k: 100.0)
    monkeypatch.setattr(G, "max_long_videos", lambda: 10); monkeypatch.setattr(G, "long_videos_this_month", lambda *a, **k: 0)


def test_budget_ok_asks_the_governor_for_the_run_s_own_day(monkeypatch):
    _room(monkeypatch); seen = []; monkeypatch.setattr(DOOR, "JUDGED_KINDS", ("short", "long"))      # BATCH 2: a long video may start - the rule this test is about; while none may, the moving opening keeps the money of one (below)
    monkeypatch.setattr(G, "episodes_left_this_month", lambda now=None: seen.append(now) or 3)
    day = dt.datetime(2026, 11, 2, 12, 0, tzinfo=UTC)
    ok, why = SH._budget_ok(50.0, day)
    assert seen == [day] and ok and "kept for 3 long slot(s)" in why, (seen, why)
    SH._budget_ok(50.0); assert seen[1:] == [None], seen                         # no day given: the governor's own clock, as before
    monkeypatch.setattr(DOOR, "JUDGED_KINDS", ("short",)); monkeypatch.setattr(DOOR, "LEGACY", False)
    assert "kept for 1 long slot(s)" in SH._budget_ok(50.0, day)[1] and seen[2:] == [day], seen              # P1: no long video may start: one is kept, and the day asked is still the run's own


def test_the_count_of_long_slots_follows_the_day_given(monkeypatch, setting):
    _room(monkeypatch); setting("PUBLISH_DAYS", "Sat"); monkeypatch.setattr(DOOR, "JUDGED_KINDS", ("short", "long"))      # BATCH 2: as above
    nov, late = dt.datetime(2026, 11, 2, 12, 0, tzinfo=UTC), dt.datetime(2026, 12, 27, 12, 0, tzinfo=UTC)
    assert "kept for 4 long slot(s)" in SH._budget_ok(50.0, nov)[1], SH._budget_ok(50.0, nov)      # Saturdays 7, 14, 21, 28 Nov are still to come
    assert "kept for 1 long slot(s)" in SH._budget_ok(50.0, late)[1], SH._budget_ok(50.0, late)    # none left in December after the 26th: the governor answers at least 1
    monkeypatch.setattr(DOOR, "JUDGED_KINDS", ("short",)); monkeypatch.setattr(DOOR, "LEGACY", False)      # P1: no long video may start - one is kept, and none in the month's last days (LONG_RELEASE_DAYS), both by the day given
    assert "kept for 1 long slot(s)" in SH._budget_ok(50.0, nov)[1] and "kept for 0 long slot(s)" in SH._budget_ok(50.0, late)[1], (SH._budget_ok(50.0, nov), SH._budget_ok(50.0, late))


def test_a_short_run_given_its_own_day_asks_the_money_door_on_that_day(setting, monkeypatch):
    """run(now=X) reaches the money check of the format's estimate: that check is asked X, not the real calendar (red on main: it was asked nothing)."""
    from tests.test_v12_short import _quiet, _bench
    from whatifs import publicdoor as DOOR
    _quiet(monkeypatch); _bench("What if the Moon left tonight?"); asked = []
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, ""))                  # this test is about the money door, not the film judge's
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: asked.append(now) or (False, "stopped here"))
    day = dt.datetime(2026, 11, 2, 6, 0, tzinfo=UTC)
    r = SH.run(force=True, publish=False, now=day)
    assert r.get("skipped") == "budget" and asked == [day], (r, asked)
