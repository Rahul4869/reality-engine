"""JOB 14 (b), A YEAR IN PRACTICE - WHAT GROWS. Everything the pipeline writes and never removes, measured in fake mode where the code writes it
(the tick's own rows, the hourly and per-tick readings of a published video) and computed for twelve months of 4 long videos and 12 Shorts:
the Sheet against Google's cell limit, Drive against the free 15 GB, and whether he is warned before either is full.
The test that FAILS names a product fault (file:line in DUET/REPORT_JOB_14.md)."""
import collections, datetime as dt, json
import pytest
from whatifs import core
from whatifs.core import DEFAULTS, iso, set_setting
from tests.test_duet_year_clock import clock, at, _fresh_process, _as_shipped      # noqa: F401 - the clock fixture

SHEET_CELL_LIMIT = 10_000_000          # Google Sheets: 10 million cells a spreadsheet (empty cells of the grid count)
NEW_TAB_ROWS = 1000                    # a tab made by addSheet without gridProperties.rowCount has 1000 rows (core.SheetStore.ensure_tabs)
TICKS_A_DAY = 48                       # pipeline.yml: cron "7,37 * * * *"

# Rows a finished film leaves on each tab, counted by its id in two fake-mode rehearsals of this line (tools/rehearsal.py, WI_FAKE=1 WI_SMALL=1):
# three long videos (EP202612080208-0210) and two Shorts (SH/SHB202612110938, on 88b65b2, the parent of 76c98aa). Lines a job logs without the
# film's id are not in it, so these are lower bounds; the readings by the hour and by the tick are measured below and added on top.
LONG_ROWS = {"Feature_Ledger": 80.0, "Run_Log": 69.3, "Cost_Log": 30.3, "Org_Audit": 15.3, "Sessions": 15.0, "Takeaways": 15.0, "Jury_Log": 10.0, "Hook_Candidates": 8.3,
             "Floor_Log": 5.3, "Ladder": 5.0, "Owner_Actions": 4.7, "Packaging_Tests": 3.0, "Premise_Scores": 2.7, "Memos": 2.3, "Impact_Maps": 2.0, "Palace_Items": 2.0,
             "Cache_Stats": 1.7, "Card_Contests": 1.7, "Premises": 1.0, "Episodes": 1.0, "Reaction_Map": 1.0, "Table_Read": 1.0, "Owners_Cut": 1.0, "Slop_Scores": 1.0,
             "Script_Fingerprints": 1.0, "Breakout_Scores": 1.0, "Video_Features": 1.0, "Forecasts": 1.0, "Experiments": 1.0, "Role_ROI": 1.0, "Look_Log": 1.0,
             "Owner_Verdicts": 1.0, "Appetite_Plans": 1.0, "Cut_Map": 0.7, "Lessons": 0.3, "Localizations": 0.3, "Monitor48": 0.3, "Tickets": 0.3, "Lever_Changes": 0.3}
SHORT_ROWS = {"Cost_Log": 18.5, "Feature_Ledger": 18.5, "Sessions": 8.0, "Takeaways": 8.0, "Org_Audit": 8.0, "Run_Log": 6.5, "Jury_Log": 6.0, "Release_Sheet": 1.5,
              "Video_Features": 1.0, "Forecasts": 1.0, "Specials": 1.0, "Premise_Bench": 1.0, "Cache_Stats": 1.0, "Ladder": 1.0, "Look_Log": 1.0, "Card_Contests": 1.0,
              "Localizations": 0.5, "Owner_Actions": 0.5, "Palace_Items": 0.5, "Memos": 0.5}


def _cells(rows_by_tab):
    """Cells of the grid a number of rows takes on each tab: every appended row is a new grid row (INSERT_ROWS) as wide as the tab's grid."""
    return sum(n * core.grid_columns(len(core.TABS[t])) for t, n in rows_by_tab.items() if t in core.TABS)


def _cli_tick():
    """What `python -m whatifs.cli tick` does, in this process: the tick, its cards shown once, its 'sheet calls' line, the flush to Run_Log."""
    from whatifs import manage as M, notify as NT
    _fresh_process(); core.JOB["name"] = "tick"; NT.DEFER[0] = True
    try: a = M.tick(); NT.show()
    finally: NT.DEFER[0] = False; core.log("sheet calls: " + json.dumps(core.sheet_calls()))
    core.flush_log(); core.flush_costs()
    return a


def _count(): return {t: len(core.store().rows(t)) for t in core.TABS}


def _day_of_ticks(clock, start):
    clock[0] = start
    for _ in range(TICKS_A_DAY): _cli_tick(); clock[0] += dt.timedelta(minutes=30)


def test_an_idle_day_of_ticks_writes_rows_that_nothing_removes(clock):
    """Measured: one day of the shipped tick on a Sheet with nothing to make (after a day to settle). Every tick leaves at least its 'sheet
    calls' line on Run_Log (cli.py), and no code ever removes a Run_Log row."""
    _as_shipped(); set_setting("VOICE", "A")
    _day_of_ticks(clock, at(2027, 3, 1, 0, 7))
    before = _count(); _day_of_ticks(clock, at(2027, 3, 2, 0, 7)); after = _count()
    grew = {t: after[t] - before[t] for t in core.TABS if after[t] != before[t]}
    assert grew.get("Run_Log", 0) >= TICKS_A_DAY, grew                   # one line a tick at least, kept for ever
    import glob, os
    src = "".join(open(p, encoding="utf-8").read() for p in glob.glob(os.path.join(os.path.dirname(core.__file__), "**", "*.py"), recursive=True))
    assert 'replace("Run_Log"' not in src and "replace('Run_Log'" not in src  # nothing trims the log tab
    year = {t: n * 365 for t, n in grew.items()}
    print(f"\nidle tick, a day: {grew}; a year: {sum(year.values())} rows, {_cells(year)} cells")


def test_a_published_video_is_read_by_the_hour_and_by_the_tick_for_two_days(clock):
    """Measured: what a published long video and a published Short add while they are young - the tick's views snapshot (breakout.monitor,
    tab Snapshots: every tick inside BREAKOUT_WINDOW_H), the hourly reading of the long video's first 48 hours (appetite.read, tab Appetite),
    the 24/48-hour marks (Monitor48)."""
    _as_shipped(); set_setting("VOICE", "A")
    pub = at(2027, 3, 6, 14, 0)
    core.store().append("Episodes", [{"episode_id": "EP202703040000", "status": "LIVE", "slot_et": iso(pub), "yt_id": "fakeLongYear", "updated": iso(pub)}])
    core.store().append("Appetite_Plans", [{"ep": "EP202703040000", "yt_id": "fakeLongYear", "ts": iso(pub)}])
    core.store().append("Specials", [{"kind": "short", "id": "SH202703061400", "ts": iso(pub), "made": iso(pub), "status": "POSTED", "yt_id": "fakeShortYear"}])
    core.store().append("Ladder", [{"id": "SH202703061400", "state": "POSTED", "yt_id": "fakeShortYear", "posted": iso(pub), "topic": "SH202703061400"}])
    before = _count(); clock[0] = pub + dt.timedelta(minutes=7)
    while clock[0] < pub + dt.timedelta(hours=76):
        _cli_tick(); clock[0] += dt.timedelta(minutes=30)
    after = _count(); grew = {t: after[t] - before[t] for t in ("Snapshots", "Appetite", "Monitor48", "Run_Log", "Analytics") if after[t] != before[t]}
    print(f"\ntwo published videos, their first 76 hours: {grew}")
    assert grew.get("Snapshots", 0) >= 2 * 2 * 48 - 4                    # both videos, two ticks an hour, for 48 hours at least
    assert grew.get("Appetite", 0) >= 47                                  # hours 1 to 48 of the long video


def test_a_year_of_4_long_videos_and_12_shorts_a_month_stays_inside_the_sheets_cell_limit(clock):
    """Computed from the measures above and the films' rows: the Sheet after twelve months of the plan, against Google's 10 million cells.
    The grid of a new tab is 1000 rows x max(26, columns + 4) (core.grid_columns), and every appended row adds a row to the grid."""
    _as_shipped(); set_setting("VOICE", "A")
    _day_of_ticks(clock, at(2027, 3, 1, 0, 7))
    before = _count(); _day_of_ticks(clock, at(2027, 3, 2, 0, 7)); after = _count()
    idle_day = {t: after[t] - before[t] for t in core.TABS if after[t] != before[t]}
    base = sum(NEW_TAB_ROWS * core.grid_columns(len(c)) for c in core.TABS.values())
    per_long = dict(LONG_ROWS, Snapshots=2 * 48, Appetite=48)            # the readings measured in the test above, per video
    per_short = dict(SHORT_ROWS, Snapshots=2 * 48)
    month = _cells({t: n * 30 for t, n in idle_day.items()}) + 4 * _cells(per_long) + 12 * _cells(per_short)
    cells = [base + m * month for m in range(0, 61)]
    full = next((m for m, c in enumerate(cells) if c >= SHEET_CELL_LIMIT), None)
    print(f"\nSheet grid: {base} cells empty ({len(core.TABS)} tabs), +{month} a month; after 12 months {cells[12]} of {SHEET_CELL_LIMIT}; full in month {full}")
    assert cells[12] < SHEET_CELL_LIMIT                                  # a year fits
    assert full is None or full > 12


def test_drive_running_out_of_room_reaches_him_before_it_is_full(monkeypatch):
    """Drive holds every Short's master and cover for ever at the shipped SHORT_MASTER_KEEP_DAYS 0, the footage of every promoted Short for ever
    (ladder.read deletes only a passed-over Short's), the last DRIVE_ARCHIVE_KEEP long masters, the weekly Sheet backups and every checkpoint while a
    film is made. The one look at its free space is preflight.run's 'drive space' line (under 3 GB): critical=False, so preflight.check only logs a
    WARN and production goes on - no card, no WhatsApp, no e-mail, no dashboard alarm reaches him before uploads start failing."""
    from whatifs import preflight as PF, clips as CL, models as MO
    import requests
    class R:
        def json(self): return {"storageQuota": {"limit": str(15 * 10 ** 9), "usage": str(int(14.2 * 10 ** 9))}}      # 0.8 GB left of the free 15 GB
    def no_net(*a, **k): raise RuntimeError("no network in this test")
    monkeypatch.setattr(requests, "get", lambda url, *a, **k: R() if "drive/v3/about" in str(url) else no_net())
    monkeypatch.setattr(requests, "post", no_net)
    monkeypatch.setattr(PF, "FAKE", False)                               # the live path of run(): offline it stops before the Drive look
    for k in ("ANTHROPIC_KEY", "GEMINI_KEY", "FAL_KEY", "SHEET_ID", "G_REFRESH", "G_CLIENT_ID", "G_CLIENT_KEY"): monkeypatch.setenv(k, "x")
    monkeypatch.setattr(PF, "_google_signin", lambda add: add("google sign-in", True, "token refreshed"))
    monkeypatch.setattr(MO, "model", lambda *a, **k: "stand-in")
    monkeypatch.setattr(CL, "preflight", lambda *a, **k: (True, "ok"))
    monkeypatch.setattr(CL, "restyle_preflight", lambda *a, **k: (True, "ok"))
    monkeypatch.setattr(core, "gdrive_headers", lambda: {"Authorization": "Bearer test"})
    rows = PF.run(need_voice=False)
    line = next((r for r in rows if r[0] == "drive space"), None)
    assert line is not None and line[1] is False                          # the check saw it
    from whatifs import notify as NT
    sent = []; real_send = NT.send
    monkeypatch.setattr(NT, "send", lambda *a, **k: sent.append(a[:2]) or real_send(*a, **k))
    before = {t: len(core.store().rows(t)) for t in ("Owner_Actions", "WA_Outbox")}
    ok, why = PF.check(need_voice=False)
    assert ok, why                                                        # every critical check green: production starts
    told = {t: len(core.store().rows(t)) - n for t, n in before.items()}; told["notify.send"] = len(sent)
    assert any(told.values()), f"Drive has 0.8 GB left: preflight said '{line[2]}' as a WARN line only - nothing reached him ({told})"


def test_a_year_of_shorts_on_the_ladder_keeps_every_master_and_every_promoted_shorts_footage(clock, monkeypatch):
    """Measured on the fake Drive's deletes: twelve months of 12 Shorts a month, 4 of them promoted and used each month, every one public on every
    platform; ladder.read (the cleaner of Drive) runs every day. At the shipped defaults it deletes only the footage of the passed-over Shorts."""
    from whatifs import ladder as LAD, publish as PUB, release as REL
    _as_shipped()
    for k in ("SHORT_MASTER_KEEP_DAYS", "LADDER_WINDOW_DAYS"): set_setting(k, DEFAULTS[k][0])
    gone = []
    monkeypatch.setattr(PUB, "drive_delete", lambda fid: gone.append(fid) or True)
    monkeypatch.setattr(PUB, "seen_public", lambda *a, **k: None)
    st = core.store(); day = at(2027, 1, 1, 9, 0); made = 0
    while day < at(2028, 1, 1):
        if day.day in (1, 3, 6, 8, 11, 13, 16, 18, 21, 23, 26, 28):     # 12 a month
            made += 1; sid = f"SH{day:%Y%m%d}0900"; promoted = day.day in (1, 8, 16, 23)
            st.append("Specials", [{"kind": "short", "id": sid, "ts": iso(day), "made": iso(day), "status": "POSTED", "yt_id": f"y{sid}", "file": f"drive:m{sid}", "cover": f"drive:c{sid}"}])
            st.append("Release_Sheet", [{"id": sid, "platform": p, "state": REL.DONE} for p in ("youtube", "instagram", "facebook")])
            st.append("Ladder", [{"id": sid, "state": "USED" if promoted else "POSTED", "yt_id": f"y{sid}", "posted": iso(day), "footage": f"z{sid}", "topic": sid}])
        clock[0] = day; LAD.read(day); day += dt.timedelta(days=1)
    masters = [f for f in gone if f.startswith("m")]; zips = [f for f in gone if f.startswith("z")]
    kept_zips = made - len(zips)
    print(f"\na year: {made} Shorts made; Drive deletes {len(masters)} masters, {len(zips)} footage archives; keeps {made} masters and covers and {kept_zips} archives")
    assert made == 144 and not masters                                    # SHORT_MASTER_KEEP_DAYS 0: every master and cover stays
    assert kept_zips >= 48                                                # the 48 promoted Shorts' footage stays for good, with the last window's
