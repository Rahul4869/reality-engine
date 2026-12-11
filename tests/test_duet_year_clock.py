"""JOB 14 (a), A YEAR IN PRACTICE - THE CLOCK. The pipeline's one clock (core.now_utc, held by reference in every module) is moved through
twelve months from 12 Dec 2026: the 1st of every month, 31 Dec to 1 Jan 2027 (Google's voice price steps that day), a 28-day and a 31-day month,
the ISO week 53 of 2026, the leap day of 2028 and a long video's Saturday slot across a month's end. Fake mode, no key, no network.
The tests that FAIL name a product fault (file:line in DUET/REPORT_JOB_14.md); the others prove a turn that holds."""
import collections, datetime as dt, re
import pytest
from whatifs import core
from whatifs.core import DEFAULTS, iso, set_setting

UTC = dt.timezone.utc
def at(*a): return dt.datetime(*a, tzinfo=UTC)


@pytest.fixture
def clock():
    """Moves the clock every module reads: every `from whatifs.core import now_utc` holds the SAME function object, so its code is swapped for one
    that reads core._duet_clock (a test-only name), and put back after the test."""
    t = [at(2026, 12, 12, 10, 7)]
    was = core.now_utc.__code__
    core._duet_clock = lambda: t[0]
    core.now_utc.__code__ = (lambda: _duet_clock()).__code__      # noqa: F821 - resolved in core's globals, where the fixture put it
    assert core.now_utc() == t[0]
    yield t
    core.now_utc.__code__ = was
    del core._duet_clock


def _fresh_process():
    """What a new GitHub job starts with: no spend base read yet, no cached Cost_Log, the settings read again."""
    core._base["v"] = None; core._session.clear(); core._settings_cache = None
    from whatifs.org import finance as FIN; FIN.forget()


def _cost(ts, inr, ep="EP202701150000"):
    core.store().append("Cost_Log", [{"ts": ts, "episode_id": ep, "item": "duet year", "provider": "fal", "units": 1, "inr": inr}])


# ------------------------------------------------------------------ FAULT: a job that runs across the month's turn
def test_a_job_that_runs_across_the_months_turn_counts_only_the_new_months_money(clock):
    """A Short job the tick starts at 23:37 on 31 Jan, or a long video's production, is still running after midnight UTC. core._spend_base reads
    the month's spend ONCE per process, for the month of its first call, and core.month_spend adds every cost of the process (`_session`) on top.
    After midnight the job still holds January's whole spend as February's: the gates (governor.production_room_inr, models' monthly_cap_reached
    before every paid call) see February as spent. A fresh job at the same minute sees February empty."""
    from whatifs import governor as G
    _cost("2027-01-20T10:00:00Z", 4600.0)
    clock[0] = at(2027, 1, 31, 23, 40); _fresh_process()
    assert core.month_spend() == pytest.approx(4600.0)                  # January as the job reads it at 23:40
    clock[0] = at(2027, 2, 1, 0, 20)                                     # the SAME job, twenty minutes into February
    in_job = (core.month_spend(), G.production_room_inr(), G.monthly_cap_reached())
    _fresh_process()
    fresh = (core.month_spend(), G.production_room_inr(), G.monthly_cap_reached())
    assert fresh[0] == pytest.approx(0.0)                                # a new job: nothing was spent in February
    assert in_job[0] == pytest.approx(fresh[0]) and in_job[1] == pytest.approx(fresh[1]), (
        f"the job that started in January counts Rs {in_job[0]:.0f} as February's spend (a fresh job: Rs {fresh[0]:.0f}); its room for production is "
        f"Rs {in_job[1]:.0f} instead of Rs {fresh[1]:.0f}; monthly_cap_reached={in_job[2]} (fresh: {fresh[2]})")


# ------------------------------------------------------------------ FAULT: the Saturday slot on the 1st
def _april_long_videos():
    """The four long videos of April 2027 (Saturdays 3, 10, 17, 24), published."""
    core.store().append("Episodes", [{"episode_id": f"EP2027040{i}0000", "status": "LIVE", "slot_et": f"2027-04-{d:02d}T14:00:00Z", "updated": f"2027-04-{d:02d}T15:00:00Z"}
                                     for i, d in enumerate((3, 10, 17, 24), start=1)])


def test_the_saturday_slot_on_the_1st_is_started_as_far_ahead_as_every_other_slot(clock):
    """Saturday 1 May 2027 (and Saturday 1 Jan 2028) is a long video's slot. Production starts PRODUCE_AHEAD_HOURS (30) before a slot, so on Friday
    30 April - but governor.can_start_episode counts the long videos of the CLOCK's month (April: 4 of 4) instead of the slot's month (May: 0), and
    refuses 'this month's are done'. The slot is started only at the first tick of 1 May (00:07 UTC), about 14 hours before it instead of 30: the
    retry and the owner's review that the 30 hours are there for no longer fit."""
    from whatifs import manage as M, governor as G
    set_setting("VOICE", "A"); _april_long_videos()
    clock[0] = at(2027, 4, 29, 12, 7)
    slot = next(s for s in M.next_slots(4) if s.strftime("%Y-%m-%d") == "2027-05-01")
    s = slot.strftime("%Y-%m-%dT%H:%M:%SZ")
    clock[0] = at(2027, 5, 1, 0, 7); _fresh_process()                    # control: the first tick of May starts it - the month is the only blocker
    assert M._produce_slot(core.store().rows("Episodes")) == s
    clock[0] = slot - dt.timedelta(hours=29); _fresh_process()           # inside PRODUCE_AHEAD_HOURS, on Friday 30 April
    assert clock[0].strftime("%Y-%m") == "2027-04" and (slot - clock[0]).total_seconds() / 3600 <= float(DEFAULTS["PRODUCE_AHEAD_HOURS"][0])
    ok, why = G.can_start_episode()
    assert ok, f"the slot of {s} is refused on {clock[0]:%a %d %b %H:%M} UTC: {why}"
    assert M._produce_slot(core.store().rows("Episodes")) == s


# ------------------------------------------------------------------ FAULT: February cannot hold the month's 12 Shorts
def test_february_makes_the_months_count_of_shorts(clock):
    """His plan is 12 Shorts a month (core.py, the note of SHORTS_PER_MONTH: the live Sheet holds 12). The cadence also allows SHORTS_PER_WEEK (3) in
    ANY 7 days (shorts2.cadence). A 28-day month holds 12 only if its first week is empty of January's Shorts - it never is: January's last
    Shorts fill February's first days. Walked here every 30 minutes (the tick's clock), a Short made when the cadence says due."""
    from whatifs import shorts2 as SH
    for k in ("SHORTS_PER_WEEK", "SPLIT_ON", "SHORTS_TRACK_ON", "SHORTS_START_HOUR_IST", "SHORTS_NEED_MASTERS"): set_setting(k, DEFAULTS[k][0])
    set_setting("SHORTS_PER_MONTH", "12")
    made = collections.Counter(); clock[0] = at(2027, 1, 1, 0, 7); n = 0
    while clock[0] < at(2027, 3, 1):
        if SH.due(clock[0]):
            t = clock[0] + dt.timedelta(minutes=40); n += 1
            core.store().append("Specials", [{"kind": "short", "id": f"SH{t:%Y%m%d%H%M}", "ts": iso(t), "made": iso(t), "status": "POSTED", "yt_id": f"y{n}"}])
            made[t.strftime("%Y-%m")] += 1
        clock[0] += dt.timedelta(minutes=30)
    assert made["2027-01"] == 12                                         # a 31-day month holds the plan
    assert made["2027-02"] == 12, f"February 2027 made {made['2027-02']} Shorts of the 12 planned (January: {made['2027-01']})"


# ------------------------------------------------------------------ the turns that hold
ALLOWED = (re.compile(r"^ladder gate: no long video is started"),)       # a long video waits for a promoted Short: by design in an empty Sheet


def _as_shipped():
    """Every cell the older tests' setup (tests/conftest.py) turns away from the shipped default is put back to it: the product as delivered."""
    from tests import conftest as CF
    keys = set()
    for name in dir(CF):
        v = getattr(CF, name)
        if name.startswith("OLD_") and isinstance(v, dict): keys |= set(v)
    keys |= {"CREATIVE_REVIEW_FIRST_N", "FORMAT_FORCE", "LADDER_ON", "DEEP_TRIAL_ON", "DUTIES_ON"}
    for k in sorted(keys):
        if k in DEFAULTS: set_setting(k, DEFAULTS[k][0])
    return keys


@pytest.mark.parametrize("shipped", [False, True], ids=["older_tests_setup", "as_shipped"])
def test_a_year_of_ticks_turns_every_month_cleanly(clock, shipped):
    """The tick (manage.tick, as `python -m whatifs.cli tick` runs it, a fresh process each time) at the last minutes of every month and the first
    of the next, through twelve months: it never raises, logs no WARN or ERROR but the allowed ones, carries last month's spend into the month's
    record (governor.rollover_month), stamps the month on the once-a-month cells, and counts only the month's own Cost_Log rows."""
    from whatifs import manage as M, notify as NT
    set_setting("VOICE", "A")
    if shipped: assert len(_as_shipped()) > 50
    times = [at(2026, 12, 12, 10, 7)]
    y, m = 2026, 12
    for _ in range(13):
        first = at(y + (m == 12), m % 12 + 1, 1)
        times += [at(y, m, 15, 10, 7), first - dt.timedelta(minutes=23), first + dt.timedelta(minutes=7), first + dt.timedelta(minutes=37)]
        y, m = first.year, first.month
    seen = []; recorded = {}
    def rows_of(mk): return sum(float(r.get("inr") or 0) for r in core.store().rows("Cost_Log") if str(r.get("ts", "")).startswith(mk))
    for t in times:
        clock[0] = t
        if t.day == 15 and t.hour == 10: _cost(iso(t - dt.timedelta(minutes=1)), 100.0 * t.month)      # one paid row in the middle of every month
        mk = t.strftime("%Y-%m"); before = core.S("LAST_MONTH_SPEND_INR", float)
        _fresh_process(); core._logbuf.clear(); core.JOB["name"] = "tick"; NT.DEFER[0] = True
        try: a = M.tick(); NT.show()
        finally: NT.DEFER[0] = False
        core.flush_costs()
        bad = [r["message"] for r in core._logbuf if r["level"] in ("WARN", "ERROR") and not any(p.search(r["message"]) for p in ALLOWED)]
        assert not bad, f"{t:%Y-%m-%d %H:%M}: {bad[:3]}"
        assert isinstance(a, dict) and a.get("action")
        _fresh_process()
        assert core.month_spend() == pytest.approx(rows_of(mk)), f"{t}: the month's spend is not the month's own Cost_Log rows"
        assert rows_of(mk) >= (100.0 * t.month if t.day >= 15 else 0.0)
        assert str(core.S("BREAKOUT_FUND_MONTH")) == mk                  # the rollover ran in this month
        if t.day > 1: recorded[mk] = core.S("LAST_MONTH_SPEND_INR", float)      # what the month's last tick leaves for the rollover
        if t.day == 1 and t.minute == 7:
            line = next((r["message"] for r in core._logbuf if r["message"].startswith(f"month {mk}:")), "")
            prev = (t - dt.timedelta(days=1)).strftime("%Y-%m")
            got = re.search(r"spent Rs (\d+)\)", line)
            assert got and float(got.group(1)) == pytest.approx(round(before)) and before == pytest.approx(recorded[prev]), (t, line, before)
            assert recorded[prev] >= 100.0 * int(prev[5:]) - 1e-6 or prev == "2026-12"      # last month's paid row is in the carry
            seen.append(mk)
    assert len(seen) == 13 and seen[0] == "2027-01" and seen[-1] == "2028-01"


def test_googles_voice_price_steps_once_at_the_years_turn(clock):
    """tts_gemini.price_out / price_in and models._flash_cells switch on 1 Jan 2027 (UTC) and never back."""
    from whatifs import tts_gemini as TG, models as MO
    clock[0] = at(2026, 12, 31, 23, 59, 59)
    assert (TG.price_out(), TG.price_in()) == (float(DEFAULTS["PRICE_GEM_TTS_OUT"][0]), float(DEFAULTS["PRICE_GEM_TTS_IN"][0]))
    assert MO._flash_cells() == (float(DEFAULTS["PRICE_GEM_FLASH_IN"][0]), float(DEFAULTS["PRICE_GEM_FLASH_OUT"][0]))
    for t in (at(2027, 1, 1), at(2027, 6, 30, 12), at(2027, 12, 31, 23, 59), at(2028, 2, 29, 12)):
        clock[0] = t
        assert (TG.price_out(), TG.price_in()) == (float(DEFAULTS["PRICE_GEM_TTS_OUT_2027"][0]), float(DEFAULTS["PRICE_GEM_TTS_IN_2027"][0]))
        assert MO._flash_cells() == (float(DEFAULTS["PRICE_GEM_FLASH_IN_2027"][0]), float(DEFAULTS["PRICE_GEM_FLASH_OUT_2027"][0]))


def test_week_and_month_keys_hold_at_the_iso_week_53_and_the_leap_day(clock):
    """2026 has an ISO week 53 (28 Dec 2026 to 3 Jan 2027); 2028 has 29 February. Every week key the code writes is ISO year + ISO week, and the
    month helpers count the real days."""
    from whatifs import governor as G, machine_time as MT, replan as RP
    from whatifs.org import risk as RK
    for t, wk in ((at(2026, 12, 28), "2026-W53"), (at(2027, 1, 1), "2026-W53"), (at(2027, 1, 3, 23), "2026-W53"), (at(2027, 1, 4), "2027-W01"), (at(2027, 12, 31), "2027-W52")):
        assert RK._wk_s(t) == wk and f"{t:%G-W%V}" == wk
    set_setting("FEATURES_WEEK", "2026-W53")                             # facts_watch reads it back with date.fromisocalendar
    from whatifs import facts_watch as FW
    assert FW._too_soon(at(2027, 1, 3)) and not FW._too_soon(at(2027, 1, 4, 9))
    for t, days in ((at(2027, 2, 10), 28), (at(2028, 2, 10), 29), (at(2027, 4, 10), 30), (at(2027, 1, 10), 31)):
        clock[0] = t
        sats = sum(1 for d in range(1, days + 1) if dt.date(t.year, t.month, d).weekday() == 5)
        assert G.slots(t) == sats and RP.days_left(t) == days - 10 + 1
    clock[0] = at(2028, 2, 29, 12)
    assert MT.reading(clock[0])["days_left"] == 1                         # the machine-time month renews on 1 March
    assert G.slots(clock[0], left=True) == 0                             # no Saturday is left in February 2028 after the 29th (a Tuesday)
