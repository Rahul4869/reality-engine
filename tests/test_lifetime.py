"""Desk M1 (22 Dec 2026): every public video is measured for its whole life - public views at widening ages to day 90, its daily numbers and where its
views came from each day, and one plain verdict - also while the pipeline is paused, reading only. The winner's clock (breakout.monitor) is untouched."""
import copy, datetime as dt, json, os, shutil, subprocess
import pytest
import time_machine
from whatifs import core, brain as BR, breakout as BRK, dash as DS, lifetime as LIFE, manage as MG
from tests.test_v12_ladder import _on, _quiet, _short

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 22, 6, 0, tzinfo=UTC)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def _post(sid, days_old, kind="short", status="POSTED", now=NOW):
    core.store().append("Specials", [{"ts": core.iso(now - dt.timedelta(days=days_old)), "id": sid, "kind": kind, "title": "T " + sid, "yt_id": "yt_" + sid, "status": status}])

def _row(sid): return next((r for r in core.store().rows(LIFE.TAB) if r["video_key"] == sid), None)

def _youtube(monkeypatch, daily=None, public=None, sources=None):
    """The three reads on a stub: returns the calls made as (what, ids)."""
    calls = []
    monkeypatch.setattr(BRK, "_views", lambda ids: calls.append(("public", tuple(ids))) or {y: (public or {}).get(y, 50) for y in ids if (public or {}).get(y, 50) is not None})
    def days(y, t, now):
        calls.append(("days", y)); v = (daily or {}).get(y, [])
        return None if v is None else [{"i": i, "views": x, "engaged": x // 2, "avp": 60.0, "shares": 0, "subs": 0} for i, x in enumerate(v)]
    monkeypatch.setattr(BR, "_short_days", days)
    monkeypatch.setattr(LIFE, "_sources", lambda y, t, now: calls.append(("sources", y)) or (sources or {}).get(y, {}))
    return calls

# ------------------------------------------------------------------ the verdict
def _d(*views): return [[i, v, 0, 0, 0, 0] for i, v in enumerate(views) if v]

def test_a_video_no_day_of_which_reached_the_line_never_got_a_first_push():
    assert LIFE.verdict(_d(34, 20, 5), 9, 100) == ("none", "Never got a first push in its first 9 days (best day 34 views)")

def test_a_push_that_ended_names_the_day_it_stopped():
    assert LIFE.verdict(_d(40, 4100, 900, 409, 80, 12), 7, 100) == ("stopped", "Pushed on day 2, then stopped on day 4 (best day 4,100 views)")

def test_a_push_is_not_called_stopped_before_three_quiet_days_are_read():
    days = _d(40, 4100, 900, 80, 12)
    assert LIFE.verdict(days, 5, 100) == ("growing", "Still growing: pushed on day 2 (best day 4,100 views)")
    assert LIFE.verdict(days, 6, 100)[0] == "stopped"                                  # the third quiet day has no row at all: YouTube leaves a day without views out

def test_a_late_push_turns_the_verdict():
    assert LIFE.verdict(_d(30, 10, 0, 0, 0, 0, 0, 0), 8, 100)[0] == "none"
    assert LIFE.verdict(_d(30, 10, 0, 0, 0, 0, 0, 0, 700), 9, 100) == ("growing", "Still growing: pushed on day 9 (best day 700 views)")

def test_before_seven_days_are_read_it_is_too_early_to_say():
    assert LIFE.verdict(_d(34, 20), 6, 100) == ("early", "Too early to say: 6 of its first 7 days are read")
    assert LIFE.verdict(_d(34, 2000), 2, 100)[0] == "growing"                           # a push already seen is said at once

def test_no_daily_numbers_is_no_push_only_when_the_public_count_proves_it():
    assert LIFE.verdict([], 9, 100, public=60) == ("none", "Never got a first push in its first 9 days (60 views in all)")
    assert LIFE.verdict([], 9, 100, public=5000) == ("early", "Too early to say: YouTube gives no daily numbers for it yet")
    assert LIFE.verdict([], 9, 100, public=None)[0] == "early"                          # nothing read is never a zero

def test_the_push_line_follows_the_channels_own_videos_once_it_has_enough():
    def peers(n, best, kind="short", covered=20): return [{"yt_id": f"p{i}", "kind": kind, "best": best, "covered": covered} for i in range(n)]
    assert LIFE.push_line("short", peers(9, 5000), "me") == 100
    assert LIFE.push_line("short", peers(10, 5000), "me") == 1000
    assert LIFE.push_line("short", peers(10, 40), "me") == 100                          # a channel nobody was shown does not lower the line to its own size
    assert LIFE.push_line("short", peers(10, 5000, kind="long"), "me") == 100           # compared with its own kind only
    assert LIFE.push_line("short", peers(10, 5000, covered=6), "me") == 100             # ... and with videos whose first seven days are read
    assert LIFE.push_line("short", peers(9, 5000) + [{"yt_id": "me", "kind": "short", "best": 9, "covered": 20}], "me") == 100

# ------------------------------------------------------------------ public counts at widening ages
def test_public_views_are_kept_past_48_hours_at_widening_ages_with_the_true_age(monkeypatch):
    calls = _youtube(monkeypatch, public={"yt_S1": 70}); _post("S1", 0)
    for h in range(0, 24 * 95, 12): LIFE.tick(NOW + dt.timedelta(hours=h))
    marks = LIFE.life("S1")["marks"]
    assert sorted(marks) == [1, 2, 3, 7, 14, 30, 60, 90] and all(m <= x["age_days"] < m + 0.6 and x["views"] == 70 for m, x in marks.items()), marks
    assert len([c for c in calls if c[0] == "public"]) == 8                               # one videos.list a mark, none in between

def test_a_mark_that_was_missed_is_never_made_up(monkeypatch):
    _youtube(monkeypatch); _post("S1", 40); LIFE.tick(NOW)
    assert list(LIFE.life("S1")["marks"]) == [30] and LIFE.life("S1")["marks"][30]["age_days"] == 40.0

def test_a_count_youtube_did_not_give_is_asked_again_and_never_written_as_zero(monkeypatch):
    _youtube(monkeypatch, public={"yt_S1": None}); _post("S1", 3); LIFE.tick(NOW); assert LIFE.life("S1")["marks"] == {}
    _youtube(monkeypatch, public={"yt_S1": 12}); LIFE.tick(NOW + dt.timedelta(minutes=30)); assert LIFE.life("S1")["marks"][3]["views"] == 12

# ------------------------------------------------------------------ the daily series and its sources
def test_the_daily_series_and_the_source_of_each_day_are_kept_and_read_back_by_one_function(monkeypatch):
    src = {"yt_S1": {"SHORTS": [[0, 300, 150], [1, 80, 30]], "YT_SEARCH": [[1, 9, 9]]}}
    _youtube(monkeypatch, daily={"yt_S1": [910, 0, 265]}, sources=src); _post("S1", 9); LIFE.tick(NOW); v = LIFE.life("yt_S1")
    assert v == LIFE.life("S1") and LIFE.life("nobody") is None
    assert v["days"] == [{"day": 0, "views": 910, "engaged": 455, "watched_pct": 60.0, "shares": 0, "subs": 0}, {"day": 2, "views": 265, "engaged": 132, "watched_pct": 60.0, "shares": 0, "subs": 0}]
    assert v["sources"] == {"SHORTS": [{"day": 0, "views": 300, "engaged": 150}, {"day": 1, "views": 80, "engaged": 30}], "YT_SEARCH": [{"day": 1, "views": 9, "engaged": 9}]}
    assert (v["state"], v["best"], v["covered"], v["kind"]) == ("stopped", 910, 6, "short") and v["verdict"].startswith("Pushed on day 1, then stopped on day 4")

def test_a_failed_read_keeps_what_was_read_and_waits_for_the_next_day(monkeypatch):
    _youtube(monkeypatch, daily={"yt_S1": [310]}, sources={"yt_S1": {"SHORTS": [[0, 310, 100]]}}); _post("S1", 5); LIFE.tick(NOW); was = LIFE.life("S1")
    calls = _youtube(monkeypatch, daily={"yt_S1": None}); t = NOW + dt.timedelta(hours=21); LIFE.tick(t); LIFE.tick(t + dt.timedelta(minutes=30))
    assert [c for c in calls if c[0] == "days"] == [("days", "yt_S1")]
    now = LIFE.life("S1"); assert (now["days"], now["sources"], now["verdict"]) == (was["days"], was["sources"], was["verdict"])
    _youtube(monkeypatch, daily={"yt_S1": [310, 5]}, sources={"yt_S1": None}); LIFE.tick(t + dt.timedelta(hours=21))
    now = LIFE.life("S1"); assert len(now["days"]) == 2 and now["sources"] == was["sources"]      # the sources alone refused: the days are kept, the older sources stay

def test_reads_are_daily_for_two_weeks_then_weekly_and_end_after_day_90(monkeypatch):
    calls = _youtube(monkeypatch, daily={"yt_S1": [5]}); _post("S1", 0)
    for h in range(0, 24 * 130, 6): LIFE.tick(NOW + dt.timedelta(hours=h))
    n = len([c for c in calls if c[0] == "days"]); assert 20 <= n <= 28, n                # about 12 daily, 11 weekly and the last one - never one a tick
    assert LIFE.life("S1")["closed"] and len(core.store().rows(LIFE.TAB)) == 1
    before = len(calls); LIFE.tick(NOW + dt.timedelta(days=200)); assert len(calls) == before      # a closed video asks YouTube nothing

def test_one_tick_reads_a_few_videos_and_the_next_ticks_the_rest(monkeypatch):
    calls = _youtube(monkeypatch)
    for i in range(LIFE.READS_TICK + 3): _post(f"S{i}", 5)
    LIFE.tick(NOW); assert len([c for c in calls if c[0] == "days"]) == LIFE.READS_TICK
    LIFE.tick(NOW + dt.timedelta(minutes=30)); assert len({c[1] for c in calls if c[0] == "days"}) == LIFE.READS_TICK + 3

def test_only_public_videos_are_measured_each_as_its_kind(monkeypatch):
    _youtube(monkeypatch); _post("SHELD", 5, status="HELD"); _post("SOK", 5); _post("CASE", 5, kind="casefiles")
    core.store().append("Episodes", [{"episode_id": f"E{s}", "yt_id": f"v{s}", "status": s, "slot_et": core.iso(NOW - dt.timedelta(days=5))} for s in ("LIVE", "STUCK_PRIVATE", "SCHEDULED")]
                        + [{"episode_id": "ENEXT", "yt_id": "vnext", "status": "LIVE", "slot_et": core.iso(NOW + dt.timedelta(days=1))}])
    LIFE.tick(NOW); assert {r["video_key"]: r["kind"] for r in core.store().rows(LIFE.TAB)} == {"SOK": "short", "CASE": "long", "ELIVE": "long"}

def test_the_request_asks_the_day_and_the_source_together_with_the_sign_in_it_has(monkeypatch):
    import requests
    from whatifs import publish as PUB
    sent = []
    class R:
        def __init__(s, b): s.b = b
        def json(s): return s.b
    answer = {"rows": [["2026-12-12", "SHORTS", 300, 150], ["2026-12-13", "YT_SEARCH", 9, 9], ["2026-12-13", "SHORTS", 80, 30]]}
    monkeypatch.setattr(core, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "x"})
    monkeypatch.setattr(requests, "get", lambda url, **kw: sent.append((url, kw["params"])) or R(answer))
    t = dt.datetime(2026, 12, 13, 3, 0, tzinfo=UTC)                                     # 03:00 UTC is still 12 Dec in the Pacific days YouTube counts
    assert LIFE._sources("abc", t, NOW) == {"SHORTS": [[0, 300, 150], [1, 80, 30]], "YT_SEARCH": [[1, 9, 9]]}
    url, p = sent[0]; assert url == "https://youtubeanalytics.googleapis.com/v2/reports" and len(sent) == 1
    assert (p["dimensions"], p["metrics"], p["filters"], p["startDate"], p["endDate"]) == ("day,insightTrafficSourceType", "views,engagedViews", "video==abc", "2026-12-12", "2026-12-22")
    answer.clear(); answer["error"] = {"code": 403}; assert LIFE._sources("abc", t, NOW) is None

# ------------------------------------------------------------------ the bound
def test_the_tab_holds_one_row_a_video_and_a_closed_row_is_folded(monkeypatch):
    src = {"yt_S1": {f"SOURCE_{k}": [[i, 10, 5] for i in range(90)] for k in range(22)}}           # every source YouTube names, on every day
    _youtube(monkeypatch, daily={"yt_S1": [100] * 100}, sources=src); _post("S1", 0)
    LIFE.tick(NOW + dt.timedelta(days=91)); r = _row("S1"); assert max(len(str(v)) for v in r.values()) < 50000      # Google's limit of characters in one cell
    assert len(LIFE.life("S1")["days"]) == 90
    LIFE.tick(NOW + dt.timedelta(days=94)); v = LIFE.life("S1"); assert v["closed"] and len(core.store().rows(LIFE.TAB)) == 1
    assert [d["day"] for d in v["days"]] == list(range(28)) + list(range(28, 90, 7)) and sum(d["views"] for d in v["days"]) == 9000 and {d["watched_pct"] for d in v["days"]} == {60.0}
    assert sum(d["views"] for d in v["sources"]["SOURCE_0"]) == 900 and len(v["sources"]["SOURCE_0"]) == 28 + 9 and v["best"] == 100

def test_a_sheet_that_has_no_such_tab_yet_never_stops_the_tick_and_is_measured_once_the_learning_job_made_it(monkeypatch, setting):
    _quiet(monkeypatch); _post("S1", 3); st = core.store(); st.d.pop(LIFE.TAB); real = st.rows
    def rows(tab):
        if tab not in st.d: raise RuntimeError(f"Sheets 400: Unable to parse range: {tab}")
        return real(tab)
    monkeypatch.setattr(st, "rows", rows); setting("PAUSED", "TRUE")
    with time_machine.travel(NOW, tick=False):
        assert MG.tick() == {"action": "paused"} and LIFE.TAB not in st.d
        st.ensure_tabs(); MG.tick()                                                       # manage.learn's first step, every day, paused or not
    assert _row("S1")["yt_id"] == "yt_S1"

# ------------------------------------------------------------------ paused stays paused; the winner's clock does not move
def _tabs(d, *less): return {t: [{c: v for c, v in x.items() if c != "cid"} for x in r] for t, r in d.items() if t not in less}      # cid: a cost row's own random id

@pytest.mark.parametrize("cell", ["PAUSED", "PAUSED_UNTIL"])
def test_a_paused_tick_measures_and_does_nothing_else(monkeypatch, setting, cell):
    from whatifs import builds as BLD
    _quiet(monkeypatch); started = []; monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: started.append(a) or True)
    for k in ("TWO_SCREENS_ON", "HD_GATE_ON"): setting(k, "TRUE")
    setting(cell, "TRUE" if cell == "PAUSED" else "2027-02-01T00:00:00Z"); _post("S1", 3); st = core.store(); born = copy.deepcopy(st.d); after = {}
    with time_machine.travel(NOW, tick=False):
        for on in ("FALSE", "TRUE"):
            st.d = copy.deepcopy(born); core._settings_cache = None; setting("LIFE_ON", on)
            assert MG.tick() == {"action": "paused"}; after[on] = copy.deepcopy(st.d)
    assert after["FALSE"][LIFE.TAB] == [] and [r["video_key"] for r in after["TRUE"][LIFE.TAB]] == ["S1"] and json.loads(after["TRUE"][LIFE.TAB][0]["marks"])
    ran = {k: _tabs(v, LIFE.TAB, "Settings") for k, v in after.items()}; assert ran["TRUE"] == ran["FALSE"]      # not a card, a message, a cost line, a mark of the winner's clock or a status more
    cells = {k: [r for r in v["Settings"] if r["key"] != "LIFE_ON"] for k, v in after.items()}; assert cells["TRUE"] == cells["FALSE"] and started == []

def test_a_running_tick_measures_too(monkeypatch, setting):
    _quiet(monkeypatch); _post("S1", 3)
    with time_machine.travel(NOW, tick=False): MG.tick()
    assert _row("S1") and LIFE.life("S1")["marks"][3]["views"] >= 0

def test_the_winner_decision_is_the_same_with_and_without_the_life_reading(monkeypatch, setting):
    _quiet(monkeypatch); _on(setting); st = core.store()
    for i in range(3): _short(f"SHO{i}", f"po{i}", 9, now=NOW, v24=100 * (i + 1), v48=900 + 100 * i)      # TINY NUMBERS (23 Dec 2026): films YouTube tested, 900 views and more
    _short("SHH", "What if the Moon left tonight?", 0, now=NOW - dt.timedelta(hours=25)); _short("SHM", "pm", 0, now=NOW - dt.timedelta(hours=25))
    views = {"yt_SHH": 600, "yt_SHM": 599}; monkeypatch.setattr(BRK, "_views", lambda ids: {y: views.get(y, 5) for y in ids})
    born = copy.deepcopy(st.d); out = {}
    with time_machine.travel(NOW, tick=False):
        for on in (False, True):
            st.d = copy.deepcopy(born); core._settings_cache = None; found = []
            for h in (0, 1, 24, 25):
                if on: LIFE.tick(NOW + dt.timedelta(hours=h))
                found += BRK.monitor(NOW + dt.timedelta(hours=h))
            out[on] = (found, {t: copy.deepcopy(st.d[t]) for t in ("Monitor48", "Snapshots", "Breakout_Queue", "Ladder")})
            assert len(st.rows(LIFE.TAB)) == (5 if on else 0)
    assert out[True] == out[False]
    assert [(f["key"], f["mark"], f["views"], f["base"]) for f in out[True][0]] == [("SHH", 24, 600.0, 200)]      # the decision itself, as main ad9bcee1 takes it

# ------------------------------------------------------------------ where he reads it
def test_his_dashboard_says_each_videos_verdict_in_plain_words(monkeypatch, tmp_path):
    _youtube(monkeypatch, daily={"yt_S1": [30, 41, 6]}); now = core.now_utc(); _post("S1", 12, now=now); _post("S2", 0.1, now=now); LIFE.tick(now)
    vids = DS._videos(); assert {r["id"]: r["life"] for r in vids["recent"]} == {"S1": "Never got a first push in its first 9 days (best day 41 views). 48 hours: step 1 of 3, did not get the full first test (71 views; its 48-hour mark was missed, so this is from its daily views of days 0 and 1)", "S2": "Too early to say"}      # JOB 56: the 48-hour step beside the verdict; S1 came before any mark, so from days 0 and 1 (30 + 41)
    assert DS.unsourced({"videos": vids}) == []
    if not shutil.which("node"): pytest.skip("node not installed")
    p = tmp_path / "snap.json"; p.write_text(json.dumps({"videos": json.loads(json.dumps(vids, default=str))}), encoding="utf-8")
    run = subprocess.run(["node", "mission_control/render_check.mjs", "mission_control/mission_control.html", str(p), "--dump"], capture_output=True, text=True, encoding="utf-8", timeout=60, cwd=ROOT)
    assert "Never got a first push in its first 9 days (best day 41 views)" in json.loads(run.stdout.strip().splitlines()[-1])["videos"], run.stdout[-600:]

def test_a_dashboard_without_a_reading_shows_its_videos_as_before(monkeypatch):
    _post("S1", 5, now=core.now_utc()); st = core.store(); real = st.rows
    def rows(tab):
        if tab == LIFE.TAB: raise RuntimeError("Sheets 400: Unable to parse range")
        return real(tab)
    monkeypatch.setattr(st, "rows", rows); assert [(r["id"], r["life"]) for r in DS._videos()["recent"]] == [("S1", "")]
