"""JOB 19 item 7 (job 14 F2): THE SLOT ON THE 1ST COUNTS IN ITS OWN MONTH. Once the clock's month has made its count of long videos, a slot of the
next month already inside PRODUCE_AHEAD_HOURS starts as far ahead as every other slot - and only that slot: a slot of the full month is never
started by it. The red case of job 14 is tests/test_duet_year_clock.py. Fake mode, the clock moved as job 14 moves it."""
import datetime as dt
import pytest
from whatifs import core
from whatifs.core import DEFAULTS, set_setting

UTC = dt.timezone.utc
def at(*a): return dt.datetime(*a, tzinfo=UTC)


@pytest.fixture
def clock():
    t = [at(2027, 4, 29, 12, 7)]
    was = core.now_utc.__code__
    core._duet_clock = lambda: t[0]
    core.now_utc.__code__ = (lambda: _duet_clock()).__code__      # noqa: F821 - resolved in core's globals
    yield t
    core.now_utc.__code__ = was
    del core._duet_clock


def _fresh():
    core._base["v"] = None; core._session.clear(); core._settings_cache = None
    from whatifs.org import finance as FIN; FIN.forget()


def _april():
    core.store().append("Episodes", [{"episode_id": f"EP2027040{i}0000", "status": "LIVE", "slot_et": f"2027-04-{d:02d}T14:00:00Z", "updated": f"2027-04-{d:02d}T15:00:00Z"}
                                     for i, d in enumerate((3, 10, 17, 24), start=1)])


def _may_slot():
    from whatifs import manage as M
    return next(s for s in M.next_slots(4, after=at(2027, 4, 29, 12, 7)) if s.strftime("%Y-%m-%d") == "2027-05-01")


def test_a_full_month_still_refuses_while_the_next_months_slot_is_not_yet_near(clock):
    from whatifs import governor as G
    set_setting("VOICE", "A"); _april(); slot = _may_slot()
    clock[0] = slot - dt.timedelta(hours=float(DEFAULTS["PRODUCE_AHEAD_HOURS"][0]) + 5); _fresh()
    ok, why = G.can_start_episode()
    assert not ok and "this month's are done" in why, why


def test_the_switch_off_counts_the_clocks_month_as_before(clock):
    from whatifs import governor as G
    set_setting("VOICE", "A"); _april(); slot = _may_slot()
    set_setting("SLOT_MONTH_ON", "FALSE")
    clock[0] = slot - dt.timedelta(hours=29); _fresh()
    ok, why = G.can_start_episode()
    assert not ok and "this month's are done" in why, why


def test_the_gate_opened_for_the_next_month_never_starts_a_slot_of_the_full_month(clock, monkeypatch):
    """A slot of April still free inside the window (here: a planted Friday 30 April slot beside Saturday 1 May): April has made its 4, so the
    tick starts the May slot, never the April one."""
    from whatifs import manage as M
    set_setting("VOICE", "A"); _april(); may = _may_slot()
    apr = may - dt.timedelta(hours=20)
    assert apr.strftime("%Y-%m") == "2027-04"
    monkeypatch.setattr(M, "next_slots", lambda n=3, after=None: [apr, may])
    clock[0] = may - dt.timedelta(hours=29); _fresh()
    assert M._produce_slot(core.store().rows("Episodes")) == may.strftime("%Y-%m-%dT%H:%M:%SZ")
