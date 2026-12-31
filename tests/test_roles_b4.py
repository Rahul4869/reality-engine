"""ROLES B4 (his item 636): the Partner Programme counts what YouTube counts. His brief line shows BOTH gates - the first tier (500 + 3,000 hours or
3 million Shorts views) and the full gate (1,000 + 4,000 hours or 10 million; from 1 Feb 2027 8,000 hours or 20 million, from the bars' cell by its
date) - each as have / need with "at this pace: about N weeks" or "not at this pace", never a promise; ONE apply card the day EITHER gate is met.
Cell YPP_FIRST_BARS: empty = the line and the cards as before (old bytes)."""
import datetime as dt, json
from whatifs import core, scoreboard as SB, ypp as YPP, notify as NT

NOW = dt.datetime(2026, 11, 16, 4, 0, tzinfo=dt.timezone.utc)
def plant(*rows): core.store().append("Scoreboard", [dict({"src": "test"}, **r) for r in rows])
def on():
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("YPP_FIRST_BARS", core.DEFAULTS["YPP_FIRST_BARS"][0])
    core.set_setting("SMALL_STEP_FROM", "")      # job 95 (1): these days lie before the small step's day; empty = its card at once, as these tests were written
def cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "ypp_tier"]

def test_the_first_tier_ships_in_its_own_cell_beside_the_full_gate_and_its_rise():
    first = json.loads(core.DEFAULTS["YPP_FIRST_BARS"][0]); full = json.loads(core.DEFAULTS["YPP_BARS"][0])
    assert [(b["subs"], b["hours"], b["shorts"]) for b in first] == [(500, 3000, 3000000)]
    assert [(b["until"], b["subs"], b["hours"], b["shorts"]) for b in full] == [("2027-01-31", 1000, 4000, 10000000), ("", 1000, 8000, 20000000)]

def test_his_line_shows_both_gates_have_and_need_and_the_pace_in_weeks():
    on()
    plant({"date": "2026-10-19", "subs": 12, "hours": 4.5, "shorts_90": 60000}, {"date": "2026-11-16", "subs": 40, "hours": 12.5, "shorts_90": 200000})
    s = SB.line(NOW)
    assert s.startswith("Scoreboard: first tier (500 subscribers and 3,000 long watch hours or 3,000,000 Shorts views): 40 / 500 subscribers, 12.5 / 3,000 hours, "
                        "200,000 / 3,000,000 Shorts views - at this pace: about 80 weeks | full gate (1,000 subscribers and 4,000 long watch hours or 10,000,000 Shorts views): "
                        "40 / 1,000 subscribers, 12.5 / 4,000 hours, 200,000 / 10,000,000 Shorts views - at this pace: about 280 weeks."), s
    assert "The bars rise on Mon 1 Feb 2027: 8,000 hours or 20,000,000 Shorts views." in s and "(the numbers of" not in s
    # subscribers 460 at 1 a day = 460 days; hours 2,987.5 at 0.29 a day = 10,457 days; Shorts 2.8 M at 5,000 a day = 560 days: the faster road (560) and
    # the subscribers (460) - the later of the two is the gate's: 560 days = 80 weeks. The full gate: max(960, min(13,957, 1,960)) = 1,960 days = 280 weeks.
    assert SB.gate_days(SB._rows(), {"subs": 500, "hours": 3000, "shorts": 3000000}) == 560

def test_the_pace_is_said_as_it_is_never_a_promise():
    on()
    plant({"date": "2026-11-16", "subs": 40, "hours": 12.5, "shorts_90": 200000})
    assert SB.line(NOW).count("no pace yet: 7 days of readings are needed") == 2
    core.store().append("Scoreboard", [{"date": "2026-10-19", "subs": 40, "hours": 12.5, "shorts_90": 200000, "src": "test"}])
    assert SB.line(NOW).count("not at this pace") == 2                               # nothing moved in a week or more: no week count is invented
    plant({"date": "2026-11-17", "subs": 600, "hours": 3100, "shorts_90": 200000})
    assert "Shorts views - met |" in SB.line(NOW + dt.timedelta(days=1))

def test_the_line_changes_on_1_feb_2027_by_itself():
    on(); plant({"date": "2027-02-01", "subs": 40, "hours": 12.5, "shorts_90": 200000})
    after = SB.line(dt.datetime(2027, 2, 1, 4, 0, tzinfo=dt.timezone.utc))
    assert "full gate (1,000 subscribers and 8,000 long watch hours or 20,000,000 Shorts views)" in after and "The bars rise" not in after
    assert "first tier (500 subscribers and 3,000 long watch hours or 3,000,000 Shorts views)" in after

def test_one_apply_card_the_day_either_gate_is_met_and_never_again_for_it():
    on(); plant({"date": "2026-11-16", "subs": 520, "hours": 3010.0, "shorts_90": 10})
    aid = SB.apply_now(NOW)
    assert aid and len(cards()) == 1 and "first tier" in cards()[0]["text"]
    assert SB.apply_now(NOW) == aid and len(cards()) == 1          # the same gate is told once
    plant({"date": "2026-11-17", "subs": 1100, "hours": 4100.0, "shorts_90": 10})
    SB.apply_now(NOW + dt.timedelta(days=1))
    assert len(cards()) == 2 and "full gate" in cards()[1]["text"] and "first tier" not in cards()[1]["text"]

def test_both_gates_met_the_same_day_are_one_card():
    on(); plant({"date": "2026-11-16", "subs": 1200, "hours": 10.0, "shorts_90": 11000000})
    SB.apply_now(NOW)
    assert len(cards()) == 1 and "first tier" in cards()[0]["text"] and "full gate" in cards()[0]["text"]
    assert SB.apply_now(NOW) and len(cards()) == 1

def test_the_scoreboard_is_the_one_teller_so_the_old_500_card_stays_silent(monkeypatch):
    on(); plant({"date": "2026-11-16", "subs": 520, "hours": 3010.0, "shorts_90": 10})
    monkeypatch.setattr(YPP, "progress", lambda now=None: {"subs": 520, "hours": 3010.0, "shorts_views_90d": 10, "uploads_90d": 5, "at": "x"})
    core.set_setting("YPP_WATCH_ON", "TRUE"); YPP.check(NOW)
    assert cards() == []

def test_the_old_value_is_the_one_bar_line_and_its_cards_as_before():
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("YPP_FIRST_BARS", "")
    plant({"date": "2026-10-19", "subs": 12, "hours": 12.5, "shorts_90": 200000}, {"date": "2026-11-16", "subs": 40, "hours": 12.5, "shorts_90": 200000})
    assert SB.line(NOW).startswith("Scoreboard: 40 of 1,000 subscribers (about 960 days at this pace) | Shorts views that count: 200,000 of 10,000,000 in 90 days")
    plant({"date": "2026-11-17", "subs": 520, "hours": 3010.0, "shorts_90": 10})
    assert SB.apply_now(NOW + dt.timedelta(days=1)) is None                           # the full gate alone, as before
