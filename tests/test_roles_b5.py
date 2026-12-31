"""ROLES B5 (his item 639, "we need to act more aggressively until jan end"): the push to 31 Jan. Dated cells, shipped OFF (PUSH_ON FALSE = the old
bytes); ONE card, once; only his tap on Start turns it on; the money by month through the per-month cap override (MONTH_CAP_OVERRIDES); the Shorts
at the push's rate; a winner's daily Short paid only from the winner's part; after the date or his Stop the cells go back by themselves.
The figures are cells: the tests read them from the cells, never from numbers of their own beyond the shipped defaults."""
import datetime as dt, inspect, json
import pytest
from whatifs import core, push as PU, governor as G, shorts2 as SH, makeup as MU, manage as MG, notify as NT, ladder as LAD

def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
def iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")
NOW = T("2026-12-12 06:00")

@pytest.fixture
def clock(monkeypatch):
    box = {"now": NOW}
    for mod in (G, PU, MU): monkeypatch.setattr(mod, "now_utc", lambda: box["now"])
    for k, v in (("PUSH_OFFERED", ""), ("MONTH_CAP_OVERRIDES", "2026-11=5226"), ("SPLIT_ON", "FALSE"), ("SHORTS_PER_WEEK", "3"), ("SHORTS_PER_MONTH", "12"), ("SHORTS_WEEKLY_CAP", "10")):
        core.set_setting(k, v)
    return box

def rows(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]

def started(clock):
    aid = PU.daily(clock["now"]); NT.answer(aid, "PUSH START"); return aid

def test_the_cells_ship_off_with_their_dates_and_off_is_the_old_bytes(clock):
    D = core.DEFAULTS
    assert [D[k][0] for k in ("PUSH_ON", "PUSH_UNTIL", "PUSH_SHORTS_PER_WEEK", "PUSH_WINNER_DAYS")] == ["FALSE", "2027-01-31", "5", "7"]
    assert json.loads(D["PUSH_MONEY"][0]) == {"2026-12": {"add": 1400, "winner": 550}, "2027-01": {"limit": 9000, "winner": 900}}
    cap0, room0 = G.cap_inr(), G.production_room_inr()
    assert PU.terms(NOW, 3, 12) == (3, 12, None) and PU.order_due(NOW) is None and PU.winner_left(NOW) == 0 and PU.limit_all_in(NOW) is None
    assert not G.extras_allowed(1, kind="push")[0] and G.cap_inr() == cap0 and G.production_room_inr() == room0
    for f, s in ((SH.cadence, "PU.terms("), (SH.extra_due, "PU.order_due(now)"), (SH.run, "extra_due(now)"), (SH.due, "extra_due(now)"), (SH.run, "PU.kind(ep)"), (G.cap_inr, "_push_clamp("), (G.production_room_inr, "_push_winner_left()"), (MG.learn, "PU.daily()")):
        assert s in inspect.getsource(f), s

def test_one_card_once_and_only_his_start_turns_it_on_through_the_month_cap_override(clock):
    cap0 = G.cap_inr(); m = PU.money(); add = m["2026-12"]["add"]; lim = m["2027-01"]["limit"]
    aid = PU.daily(NOW)
    card = rows("push"); assert len(card) == 1 and card[0]["id"] == aid
    assert card[0]["text"].startswith(f"Push to 31 Jan: 5 Shorts a week, limit Rs {cap0 + add:,.0f} December / Rs {lim:,.0f} January"), card[0]["text"]
    assert json.loads(card[0]["buttons"]) == [["Start", "PUSH START"], ["Keep present plan", "PUSH KEEP"]]
    assert PU.daily(NOW) is None and len(rows("push")) == 1 and not core.S("PUSH_ON", bool)        # once; silence keeps the present plan
    NT.answer(aid, "PUSH START")
    ov = PU._parse(core.S("MONTH_CAP_OVERRIDES"))
    assert core.S("PUSH_ON", bool) and ov["2026-11"] == "5226" and ov["2027-01"] == f"{lim:.0f}" and G.cap_inr() == pytest.approx(cap0 + add, abs=1)
    line = rows("push_on"); assert len(line) == 1 and line[0]["text"].startswith("Push on until 31 Jan: Rs ") and json.loads(line[0]["buttons"]) == [["Stop", "PUSH STOP"]]
    assert line[0]["expires_at"] > core.S("PUSH_UNTIL")                                              # his panel line stands until the push ends (not the 14-day close)

def test_the_shorts_run_at_the_pushs_rate_and_the_months_count_follows(clock):
    core.store().append("Specials", [{"ts": iso(T(f"2026-12-{d:02d} 12:00")), "id": f"SH{d}", "kind": "short", "status": "POSTED", "made": iso(T(f"2026-12-{d:02d} 12:10"))} for d in (6, 8, 10)])
    assert SH.cadence(NOW) == (False, "3 of 3 Shorts were made in the last 7 days")                  # off: as before
    started(clock); core.set_setting("PUSH_MONTH_SHORTS", "{}")                          # T5d: a month without his count follows the rate
    w = core.S("PUSH_SHORTS_PER_WEEK", int)
    assert PU.terms(NOW, 3, 12) == (w, -(-w * 31 // 7), 24.0 * max(1, 7 // w)) and SH.cadence(NOW) == (True, "")

def test_the_winners_daily_short_on_its_format_at_most_one_a_day(clock):
    st = core.store()
    st.append("Specials", [{"ts": iso(T("2026-12-10 12:00")), "id": "SHW", "kind": "short", "format": "S2", "premise": "a winner", "status": "POSTED", "made": iso(T("2026-12-10 12:10"))}])
    st.append(LAD.QUEUE, [{"ts": iso(T("2026-12-11 12:00")), "video_key": "SHW", "status": "DONE", "plan": "1 follow-up Short", "left": 0, "due": "", "done": "BRK1"}])
    assert PU.order_due(NOW) is None                                                                 # off: the one follow-up of before only
    started(clock)
    q = PU.order_due(NOW); assert q and q["video_key"] == "SHW" and q["push"] and q["format"] == "S2"
    st.append("Specials", [{"ts": iso(T("2026-12-12 01:00")), "id": "PSH202612120100", "kind": "short", "status": "POSTED", "made": iso(T("2026-12-12 01:10"))}])
    assert PU.order_due(NOW) is None                                                                 # one a day
    assert PU.order_due(T("2026-12-13 06:00"))["video_key"] == "SHW"
    assert PU.order_due(T("2026-12-18 13:00"))["video_key"] == "SHW"                                  # no last day (the desk, 24 Dec 2026)
    st.append("Specials", [{"ts": iso(T(f"2026-12-0{d} 01:00")), "id": f"PSH20261200{d}", "kind": "short", "status": "POSTED", "made": "x"} for d in range(1, 9)])
    assert PU.order_due(T("2026-12-13 06:00"))["video_key"] == "SHW"                                  # and no month's count of winner Shorts
    assert PU.kind("PSH1") == "push" and PU.kind("BRK1") == "breakout" and SH._followup({"id": "PSH1"})

def test_the_winners_part_is_the_only_money_of_its_shorts_and_production_never_spends_it(clock):
    room0 = G.production_room_inr(); cap0 = G.cap_inr()
    started(clock); part = PU.money()["2026-12"]["winner"]; add = PU.money()["2026-12"]["add"]
    assert PU.winner_left(NOW) == part and G.production_room_inr() == pytest.approx(room0 + add - part, abs=1)      # the faster cadence's share is production's; the winner's is not
    assert G.extras_allowed(part + 1, kind="push")[0] is False and G.extras_allowed(part - 1, kind="push") == (True, "the push's winner part")
    core.store().append("Cost_Log", [{"ts": iso(NOW), "episode_id": "PSH202612120600", "inr": part - 10, "provider": "fal", "role": "short", "item": "clip"}])
    assert PU.winner_left(NOW) == pytest.approx(10) and not G.extras_allowed(11, kind="push")[0]
    assert G.cap_inr() == pytest.approx(cap0 + add, abs=1)                                           # the limit is the cap: never passed

def test_the_months_turn_gives_january_its_all_in_limit_the_breakout_fund_inside_it(clock):
    started(clock)
    clock["now"] = jan = T("2027-01-05 06:00")
    for k, v in (("BREAKOUT_FUND_ON", "TRUE"), ("BREAKOUT_FUND_MONTH", "2027-01"), ("BREAKOUT_FUND_INR", "800")): core.set_setting(k, v)
    lim = PU.money()["2027-01"]["limit"]
    assert G.cap_inr() == lim - core.S("GITHUB_MONTH_MOST_INR", float) and PU.winner_part(jan) == PU.money()["2027-01"]["winner"] and PU.terms(jan, 3, 12)[0] == 6      # P4: January's dated rate (PUSH_WEEK_SHORTS)

def test_after_31_jan_the_cells_go_back_by_themselves_and_his_stop_does_the_same(clock):
    started(clock)
    clock["now"] = T("2027-01-31 19:00")                                                             # 1 Feb in India: over
    assert not PU.on(clock["now"]) and PU.terms(clock["now"], 3, 12) == (3, 12, None)
    for k, v in (("BREAKOUT_FUND_ON", "TRUE"), ("BREAKOUT_FUND_MONTH", "2027-01"), ("BREAKOUT_FUND_INR", "800")): core.set_setting(k, v)
    assert G.cap_inr() == PU.money()["2027-01"]["limit"] - core.S("GITHUB_MONTH_MOST_INR", float)      # until the daily job ends it, January's limit still holds (all-in: GitHub's most kept out, the tools join part B h8)
    PU.daily(clock["now"])
    assert not core.S("PUSH_ON", bool) and core.S("MONTH_CAP_OVERRIDES") == "2026-11=5226" and not [r for r in rows("push_on") if r["status"] == "OPEN"]
    assert PU.daily(clock["now"]) is None and len(rows("push")) == 1                                 # never offered again

def test_his_stop_puts_the_cells_back_and_a_value_he_changed_stays_his(clock):
    started(clock)
    d = PU._parse(core.S("MONTH_CAP_OVERRIDES")); d["2027-01"] = "9500"; core.set_setting("MONTH_CAP_OVERRIDES", PU._join(d))
    assert PU.limit_all_in(T("2027-01-05 06:00")) is None                                            # his own January figure is not held to the push's limit
    NT.answer(rows("push_on")[0]["id"], "PUSH STOP")
    assert not core.S("PUSH_ON", bool) and PU._parse(core.S("MONTH_CAP_OVERRIDES")) == {"2026-11": "5226", "2027-01": "9500"}

def test_together_with_the_make_up_the_weekly_safety_cap_still_bounds_it(clock):
    started(clock); core.set_setting("MAKEUP_ON", "TRUE"); core.set_setting("PUSH_MONTH_SHORTS", "{}")      # T5d: the rate's count (23), where the make-up is needed
    late = T("2026-12-25 12:00"); clock["now"] = late
    core.store().append("Specials", [{"ts": iso(T(f"2026-12-0{d} 18:00")), "id": f"SHX{d}", "kind": "short", "status": "HELD", "made": ""} for d in (2, 3)])
    w, m, _g = PU.terms(late, 3, 12)
    assert MU.short_terms(late, w, m, 14) == (max(w, 7 * MU.OWED_DAY_MAX), m, MU.owed_gap(late, m - 14))      # P1 (job 26, G24): owed Shorts ride above the week's
    core.set_setting("SHORTS_WEEKLY_CAP", "5"); assert MU.short_terms(late, w, m, 14)[0] == max(w, 7 * MU.OWED_DAY_MAX)          # cap; at most 3 an India day bound them


@pytest.fixture(autouse=True)
def push_months(monkeypatch):
    """26 Dec 2026 (ruling 28): the push's money and counts end with December (push.LAST_MONTH). These tests hold the push's own working for the months they were written with, so that last month is set far off."""
    from whatifs import push
    monkeypatch.setattr(push, "LAST_MONTH", "9999-12")
