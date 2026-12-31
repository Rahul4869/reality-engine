"""v12 B9 steps 8 and 8b (DESIGN_B9 3.L.4, 3.N.1): his two Partner Program switches; the bar in the weekly head; apply-now - ONE card the day
the bar of that day is met; one teller; the page shows the Scoreboard's numbers for the bar, never a second sum. No clock: NOW is fixed."""
import datetime as dt, json, os
import pytest
from whatifs import core, dash as DS, digests as DG, scoreboard as SB, ypp as YPP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOW = dt.datetime(2026, 11, 27, 4, 0, tzinfo=dt.timezone.utc)          # YPP_BARS' first entry (until 2027-01-31) is the bar of NOW: 1,000 / 4,000 h / 10,000,000
KEY = "ypp_bar:1000:4000:10000000"
@pytest.fixture(autouse=True)
def _small_step_open(setting): setting("SMALL_STEP_FROM", "")      # job 95 (1): these days lie before the small step's day; empty = its card at once, as these tests were written


def plant(*rows): core.store().append("Scoreboard", [dict({"src": "test"}, **r) for r in rows])
def tier_rows(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "ypp_tier"]
def head_lines(kind="weekly"):
    h = DG.head(kind, NOW); return h.splitlines() if isinstance(h, str) else [str(x) for x in h]

# ------------------------------------------------------------------ step 8 (3.L.4): the two switches
def test_the_two_program_switches_exist_and_are_off():
    for k in ("SHORTS_SERIES_ON", "HYPE_ASK_ON"):
        assert core.DEFAULTS[k][0] == "FALSE" and "nothing in production reads it yet" in core.DEFAULTS[k][1], k
        assert core.S(k, bool) is False, k
    assert DS.SETTINGS_MAP["shorts_series"] == ("SHORTS_SERIES_ON", "bool") and DS.SETTINGS_MAP["hype_ask"] == ("HYPE_ASK_ON", "bool")
    assert "shorts_series" not in DS.LATER and "hype_ask" not in DS.LATER

def test_a_tap_sets_each():
    assert DS.route("SET|shorts_series|on")[0] is True and core.S("SHORTS_SERIES_ON", bool) is True and core.S("HYPE_ASK_ON", bool) is False
    assert DS.route("SET|hype_ask|on")[0] is True and core.S("HYPE_ASK_ON", bool) is True
    assert DS.route("SET|shorts_series|off")[0] is True and core.S("SHORTS_SERIES_ON", bool) is False

def test_the_page_reads_the_two_switches(setting):
    assert DS._program(True) == {"shorts_series": False, "hype_ask": False} and DS._program(False) == {}
    setting("SHORTS_SERIES_ON", "TRUE"); setting("HYPE_ASK_ON", "TRUE")
    assert DS._program(True) == {"shorts_series": True, "hype_ask": True}
    assert '"desk": _desk(on), "program": _program(on)}' in open(os.path.join(ROOT, "whatifs", "dash.py"), encoding="utf-8").read()     # the snapshot carries it
    html = open(os.path.join(ROOT, "mission_control", "mission_control.html"), encoding="utf-8").read()
    for label in ("Shorts Series - kept for the day you are in the Partner Program; nothing changes today",
                  "Ask for Hype - kept for the day you are in the Partner Program; nothing changes today"):
        assert label in html, label
    assert html.count("nothing changes today") == 2 and "(S.program || {})[key]" in html and 'data-box="program"' in html

# ------------------------------------------------------------------ step 8b (3.N.1): the bar in the weekly head (COVERED, pinned) and apply-now
def test_the_weekly_head_carries_the_bar(setting):
    setting("STRATEGY_ON", "TRUE"); plant({"date": "2026-11-26", "subs": 40, "hours": 12.4, "shorts_90": 200000})
    sb = [l for l in head_lines() if l.startswith("Scoreboard: ")]
    assert len(sb) == 1 and "40 of 1,000 subscribers" in sb[0], head_lines()
    setting("STRATEGY_ON", "FALSE")
    assert not [l for l in head_lines() if l.startswith("Scoreboard: ")]

def test_apply_now_is_one_card_the_day_the_bar_is_met(setting):
    setting("STRATEGY_ON", "TRUE"); plant({"date": "2026-11-27", "subs": 1000, "hours": 4000, "shorts_90": 0})
    assert SB.apply_now(NOW)
    rows = tier_rows(); assert len(rows) == 1, rows
    r = rows[0]; assert r["dedupe_key"] == KEY and r["tier"] == "now", r
    assert "Studio > Earn" in r["text"] and "this card does not count them" in r["text"] and "Fri 27 Nov" in r["text"] and "2026-11-27" not in r["text"], r["text"]      # UPDATE2 D10: his kind of date (scoreboard._his_day)
    assert "1 to 30 days" not in r["text"]                                    # V42: no dated fact of the review's length - the sentence ends at "tap it."
    SB.apply_now(NOW); plant({"date": "2026-11-28", "subs": 1010, "hours": 4010, "shorts_90": 0}); SB.apply_now(NOW + dt.timedelta(days=1))
    assert len(tier_rows()) == 1, tier_rows()

def test_apply_now_is_silent_under_the_bar(setting):
    setting("STRATEGY_ON", "TRUE")
    for i, r in enumerate(({"subs": 999, "hours": 4001, "shorts_90": 0}, {"subs": "", "hours": 4001, "shorts_90": 0}, {"subs": 1001, "hours": 3999, "shorts_90": 9999999})):
        plant(dict(r, date=f"2026-11-2{i + 1}")); assert SB.apply_now(NOW) is None and tier_rows() == [], r
    plant({"date": "2026-11-27", "subs": 1000, "hours": 0, "shorts_90": 10000000})
    assert SB.apply_now(NOW) and len(tier_rows()) == 1 and "10,000,000 of 10,000,000 Shorts views in 90 days" in tier_rows()[0]["text"]

def test_apply_now_follows_the_bar_of_the_day(setting):
    setting("STRATEGY_ON", "TRUE")
    setting("YPP_BARS", json.dumps([{"until": "2026-11-26", "subs": 500, "hours": 3000, "shorts": 3000000}, {"until": "", "subs": 1000, "hours": 4000, "shorts": 10000000}]))
    plant({"date": "2026-11-27", "subs": 600, "hours": 3500, "shorts_90": 0})       # meets only the first bar, whose day is past
    assert SB.apply_now(NOW) is None and tier_rows() == []

def test_apply_now_is_off_with_strategy_off(setting):
    setting("STRATEGY_ON", "FALSE"); plant({"date": "2026-11-27", "subs": 1000, "hours": 4000, "shorts_90": 0})
    assert SB.apply_now(NOW) is None and tier_rows() == []

@pytest.mark.parametrize("strategy, subs, bar500, sent", [("TRUE", 620, True, False), ("TRUE", 620, False, True), ("TRUE", "", False, True), ("FALSE", 620, False, True)])
def test_one_teller(setting, monkeypatch, strategy, subs, bar500, sent):
    """RULINGS_U3d 7: one teller PER BAR - ypp.check's 500-tier card is silent only on a day whose Scoreboard bar IS the tier (apply_now tells it); between
    500 and 1000 subscribers under the 1,000 bar of the day (case 2, the gap CR-B9 finding 2 found) ypp.check tells him. YPP_BARS' default has 1,000 in every entry."""
    monkeypatch.setattr(YPP, "progress", lambda now=None: {"subs": 620, "hours": 3100.0, "shorts_views_90d": 0, "uploads_90d": 6, "at": "t"})   # over the typed tier
    setting("YPP_WATCH_ON", "TRUE"); setting("STRATEGY_ON", strategy); plant({"date": "2026-11-27", "subs": subs, "hours": 3100, "shorts_90": 0})
    if bar500: setting("YPP_BARS", json.dumps([{"until": "", "subs": 500, "hours": 3000, "shorts": 3000000}]))
    assert YPP.check()["subs"] == 620 and json.loads(core.S("YPP_PROGRESS"))["subs"] == 620       # YPP_PROGRESS is written as today in every case
    assert [r["dedupe_key"] for r in tier_rows()] == (["ypp_tier_500"] if sent else []), tier_rows()

def _ypp_over_the_tier(monkeypatch, setting):
    monkeypatch.setattr(YPP, "progress", lambda now=None: {"subs": 620, "hours": 3100.0, "shorts_views_90d": 0, "uploads_90d": 6, "at": "t"})   # over the typed tier
    setting("YPP_WATCH_ON", "TRUE"); setting("STRATEGY_ON", "TRUE")

def test_a_bar_that_cannot_be_read_still_sends_the_500_card(setting, monkeypatch):
    """READERS_B9_sf 1: a hand-edited YPP_BARS entry that cannot be read (subs "x") never makes ypp.check raise after YPP_PROGRESS was written - it fails
    toward telling him: the 500-tier card is sent."""
    _ypp_over_the_tier(monkeypatch, setting); plant({"date": "2026-11-27", "subs": 620, "hours": 3100, "shorts_90": 0})
    setting("YPP_BARS", json.dumps([{"until": "", "subs": "x", "hours": 3000, "shorts": 3000000}]))
    assert YPP.check()["subs"] == 620 and json.loads(core.S("YPP_PROGRESS"))["subs"] == 620
    assert [r["dedupe_key"] for r in tier_rows()] == ["ypp_tier_500"], tier_rows()

def test_a_failed_hours_read_does_not_silence_the_500_card(setting, monkeypatch):
    """READERS_B9_sf 2: ypp.check stays silent only when the Scoreboard's own newest row MEETS the bar of the day (apply_now will tell it). Bar 500, a row
    with subs 620 and a failed (blank) hours/Shorts reading is not met - apply_now says nothing - so the 500-tier card is sent."""
    _ypp_over_the_tier(monkeypatch, setting)
    setting("YPP_BARS", json.dumps([{"until": "", "subs": 500, "hours": 3000, "shorts": 3000000}])); plant({"date": "2026-11-27", "subs": 620, "hours": "", "shorts_90": ""})
    assert SB.apply_now(NOW) is None and YPP.check()["subs"] == 620
    assert [r["dedupe_key"] for r in tier_rows()] == ["ypp_tier_500"], tier_rows()

def test_the_page_and_the_head_show_the_same_bar(setting):
    setting("STRATEGY_ON", "TRUE")
    core.store().append("Analytics", [{"episode_id": "EPL1", "yt_id": "l1", "views": "5000", "avg_view_sec": "200", "subs": "30", "shorts_views": "777"}])
    today = DS._progress()
    assert (today["subs"], today["watch_hours"], today["shorts_views_90d"], today["kpis"]["hours_week"]["label"]) == (30, 278, 777, "Watch hours (all videos)"), today
    plant({"date": "2026-11-27", "subs": 40, "hours": 12.4, "shorts_90": 200000})
    p = DS._progress(); sb = next(l for l in head_lines() if l.startswith("Scoreboard: ")); hw = p["kpis"]["hours_week"]
    assert (p["subs"], p["watch_hours"], p["shorts_views_90d"], hw["v"]) == (40, 12, 200000, 12.4), p
    assert f"{p['subs']} of 1,000 subscribers" in sb and f"{p['shorts_views_90d']:,} of 10,000,000 in 90 days" in sb and f"{hw['v']:.1f} of 4,000 in 12 months" in sb, sb
    assert hw["label"] == "Watch hours (long videos, 12 months - the Scoreboard's reading)" and "(YouTube Help" in hw["good"] and p["old_bar_deadline"] == "2027-01-31"
    plant({"date": "2026-11-28", "subs": "", "hours": 12.4, "shorts_90": 200000})
    assert DS._progress() == today                                             # the newest row has no subscriber reading: today's sums and labels, key for key
    plant({"date": "2026-11-29", "subs": 41, "hours": 12.5, "shorts_90": 200001}); setting("STRATEGY_ON", "FALSE")
    assert DS._progress() == today

def test_the_daily_learning_job_asks_apply_now(setting, monkeypatch):
    from whatifs import manage as MG
    monkeypatch.setattr(SB, "now_utc", lambda: NOW)                            # the planted row is dated the job's day: `keep` adds nothing, `apply_now` reads it
    setting("STRATEGY_ON", "TRUE"); plant({"date": "2026-11-27", "subs": 1000, "hours": 4000, "shorts_90": 0})
    MG.learn()
    assert [r["date"] for r in core.store().rows("Scoreboard")] == ["2026-11-27"]
    assert [r["dedupe_key"] for r in tier_rows()] == [KEY], tier_rows()

def test_a_closed_apply_card_is_not_sent_again_with_screens_off(setting):
    """FIX-B9a (CR-B9 item 5): apply_now runs every day; with TWO_SCREENS_ON off notify's once-rule does not run - a CLOSED card of the same bar is
    never sent again."""
    setting("STRATEGY_ON", "TRUE"); setting("TWO_SCREENS_ON", "FALSE"); plant({"date": "2026-11-27", "subs": 1000, "hours": 4000, "shorts_90": 0})
    first = SB.apply_now(NOW); assert first and len(tier_rows()) == 1, tier_rows()
    core.store().update("Owner_Actions", "id", first, {"status": "DONE"})
    assert SB.apply_now(NOW + dt.timedelta(days=1)) == first and len(tier_rows()) == 1, tier_rows()

@pytest.mark.parametrize("screens", ["TRUE", "FALSE"])
def test_a_bar_met_again_after_a_fall_is_not_carded_again(setting, screens):
    """RULINGS_U3n 1 (CODEREVIEW_B9_2 D): ONE card per bar - a reading under the bar and the same bar met again weeks later send no second card, the first
    one closed, with TWO_SCREENS_ON either way: nothing records that he applied or is in the Program and the 90-day Shorts views and 12-month hours move
    every day, so a second urgent card cannot tell 'missed' from 'already in'; the bar met again is on the weekly head's line every week."""
    setting("STRATEGY_ON", "TRUE"); setting("TWO_SCREENS_ON", screens); plant({"date": "2026-11-27", "subs": 1000, "hours": 4000, "shorts_90": 0})
    first = SB.apply_now(NOW); assert first and len(tier_rows()) == 1, tier_rows()
    core.store().update("Owner_Actions", "id", first, {"status": "DONE"})
    plant({"date": "2026-12-01", "subs": 990, "hours": 3900, "shorts_90": 0}); assert SB.apply_now(NOW + dt.timedelta(days=4)) is None      # the fall
    plant({"date": "2027-01-20", "subs": 1100, "hours": 4100, "shorts_90": 0})                          # met again, the same bar (YPP_BARS' first entry runs to 2027-01-31)
    assert SB.apply_now(NOW + dt.timedelta(days=54)) == first and len(tier_rows()) == 1, tier_rows()
    sb = [l for l in head_lines() if l.startswith("Scoreboard: ")]
    assert len(sb) == 1 and "1100 of 1,000 subscribers (reached)" in sb[0], sb

def test_a_blank_scoreboard_reading_keeps_the_analytics_value(setting):
    """FIX-B9a (CR-B9 item 10): a blank Scoreboard hours / shorts_90 is no reading - the page keeps the Analytics value and its label, never a false zero."""
    setting("STRATEGY_ON", "TRUE")
    core.store().append("Analytics", [{"episode_id": "EPL1", "yt_id": "l1", "views": "5000", "avg_view_sec": "200", "subs": "30", "shorts_views": "777"}])
    plant({"date": "2026-11-27", "subs": 40, "hours": "", "shorts_90": ""})
    p = DS._progress()
    assert (p["subs"], p["watch_hours"], p["shorts_views_90d"], p["kpis"]["hours_week"]["label"]) == (40, 278, 777, "Watch hours (all videos)"), p

def test_a_real_zero_hours_reading_is_kept(setting):
    """READERS_B9_tg 5: a Scoreboard hours reading of "0" (normal early on a Shorts-first channel) is a reading - the page shows 0 long hours with the
    long-video label, never the all-videos Analytics hours; only the blank shorts_90 falls back per field."""
    setting("STRATEGY_ON", "TRUE")
    core.store().append("Analytics", [{"episode_id": "EPL1", "yt_id": "l1", "views": "5000", "avg_view_sec": "200", "subs": "30", "shorts_views": "777"}])
    plant({"date": "2026-11-27", "subs": 40, "hours": "0", "shorts_90": ""})
    p = DS._progress()
    assert (p["watch_hours"], p["shorts_views_90d"], p["kpis"]["hours_week"]["label"]) == (0, 777, "Watch hours (long videos, 12 months - the Scoreboard's reading)"), p

def test_a_blank_scoreboard_hours_says_where_the_number_came_from(setting):
    """READERS_B9_sf 3: when the Scoreboard's hours were blank the page's hours come from Analytics (all videos) - the snapshot carries a note and the
    meter prints it, so no one reads Shorts-inclusive hours as progress to the long-video bar; a real reading carries no note."""
    setting("STRATEGY_ON", "TRUE")
    core.store().append("Analytics", [{"episode_id": "EPL1", "yt_id": "l1", "views": "5000", "avg_view_sec": "200", "subs": "30", "shorts_views": "777"}])
    plant({"date": "2026-11-27", "subs": 40, "hours": "", "shorts_90": ""})
    assert DS._progress()["watch_hours_note"] == "Analytics, all videos - the Scoreboard's reading was blank"
    plant({"date": "2026-11-28", "subs": 41, "hours": 12.4, "shorts_90": ""})
    assert "watch_hours_note" not in DS._progress()
    html = open(os.path.join(ROOT, "mission_control", "mission_control.html"), encoding="utf-8").read()
    assert '(p.watch_hours_note ? " " + esc(p.watch_hours_note) : "")' in html
