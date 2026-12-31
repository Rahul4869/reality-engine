"""Income and claims (27 Dec 2026), fake mode only (WI_FAKE=1): no key, no network, nothing bought.

A. ypp.progress counts the channel's own subscribers (a fresh Scoreboard row first, then the
   subscriber count scoreboard reads; the old gained-minus-lost only where that cannot be read)
   and public films of Episodes, Stories and Specials in the last 90 days, once each.
B. Once a month from the 3rd, governor.fetch_youtube_revenue writes ONE estimate row for last
   month into Revenue_Log - never twice (the mark is written after the row, or after a readable
   zero; a failed call is asked again the next day, at most ten days in a month), never over a
   row the owner typed, nothing while the channel earns nothing or YouTube refuses. An estimate
   never raises the cap at all: the cap's base is counted from typed revenue alone.
C. Weekly, ypp.claim_watch cards a public film with at least 1,000 views in 28 days and exactly
   $0 estimated revenue while the channel earned in the same days: one card a film, never before
   the channel earned something.
"""
import datetime as dt
import pytest
from whatifs import core, governor as G, notify as NT, scoreboard as SB, ypp

NOW = dt.datetime(2026, 12, 20, 12, 0, tzinfo=dt.timezone.utc)


def _days_ago(n, base=NOW):
    return core.iso(base - dt.timedelta(days=n))


def _progress_reply(monkeypatch, subs_calls=None):
    def q(start, end, metrics, dims="creatorContentType"):
        if "Minutes" in metrics:
            return {"rows": [["videoOnDemand", 600.0, 3, 1], ["SHORTS", 6000.0, 2, 0]]}
        return {"rows": [["SHORTS", 900], ["videoOnDemand", 40]]}
    monkeypatch.setattr(ypp, "_query", q)


# ------------------------------------------------------------------ A: subscribers and uploads
def test_a_channel_subscriber_count_replaces_gained_minus_lost(monkeypatch):
    _progress_reply(monkeypatch)
    calls = []
    monkeypatch.setattr(SB, "_subs", lambda: calls.append(1) or 777)
    p = ypp.progress(NOW)
    assert p["subs"] == 777 and calls == [1], p
    assert set(p) == {"subs", "hours", "shorts_views_90d", "uploads_90d", "at"}, p
    assert p["hours"] == 10.0 and p["shorts_views_90d"] == 900, p


def test_a_a_fresh_scoreboard_row_is_used_with_no_second_subscriber_call(monkeypatch):
    _progress_reply(monkeypatch)
    core.store().append("Scoreboard", [{"date": "2026-12-20", "subs": "999", "hours": "10", "shorts_90": "900"}])

    def boom():
        raise AssertionError("a fresh subscriber number stands on the Scoreboard: it is not asked again")
    monkeypatch.setattr(SB, "_subs", boom)
    assert ypp.progress(NOW)["subs"] == 999


def test_a_an_unreadable_subscriber_count_keeps_the_old_way_and_says_so(monkeypatch):
    _progress_reply(monkeypatch)
    monkeypatch.setattr(SB, "_subs", lambda: None)
    p = ypp.progress(NOW)
    assert p["subs"] == 4, p                       # (3 gained - 1 lost) + (2 gained - 0 lost), as before
    core.flush_log()
    assert any("subscriber count could not be read" in r.get("message", "") for r in core.store().rows("Run_Log"))


def _seed_uploads():
    st = core.store()
    st.append("Episodes", [
        {"episode_id": "EP1", "slot_et": _days_ago(10), "title": "One", "status": "LIVE", "yt_id": "v_ep1"},
        {"episode_id": "EP2", "slot_et": _days_ago(10), "title": "Two", "status": "LIVE", "yt_id": "v_ep2"},
        {"episode_id": "EPOLD", "slot_et": _days_ago(100), "title": "Old", "status": "LIVE", "yt_id": "v_old"},
        {"episode_id": "EPPRIV", "slot_et": _days_ago(5), "title": "Private", "status": "MADE", "yt_id": "v_priv"},
        {"episode_id": "EPNONE", "slot_et": _days_ago(5), "title": "No address", "status": "LIVE", "yt_id": ""},
    ])
    st.append("Specials", [
        {"ts": _days_ago(20), "id": "S1", "kind": "short", "title": "Short one", "yt_id": "v_s1", "status": "POSTED"},
        {"ts": _days_ago(20), "id": "S2", "kind": "setfilm", "title": "Long one", "yt_id": "v_s2", "status": "POSTED"},
        {"ts": _days_ago(20), "id": "SDUP", "kind": "short", "title": "Same film again", "yt_id": "v_ep1", "status": "POSTED"},
        {"ts": _days_ago(5), "id": "SHELD", "kind": "short", "title": "Held", "yt_id": "v_held", "status": "FILE_HELD"},
        {"ts": _days_ago(100), "id": "SOLD", "kind": "short", "title": "Old short", "yt_id": "v_sold", "status": "POSTED"},
    ])
    st.append("Stories", [
        {"ts": _days_ago(20), "kind": "story", "id": "ST1", "short_id": "S1", "title": "Short one"},
        {"ts": _days_ago(20), "kind": "story", "id": "ST2", "short_id": "S2", "title": "Long one"},
    ])


def test_a_uploads_count_public_films_of_the_three_tabs_once_each(monkeypatch):
    _progress_reply(monkeypatch)
    monkeypatch.setattr(SB, "_subs", lambda: 777)
    _seed_uploads()
    p = ypp.progress(NOW)
    assert p["uploads_90d"] == 4, p                # EP1, EP2, S1 and S2; the same film twice and old or private films are not counted again


# ------------------------------------------------------------------ B: YouTube income into the Sheet
def _revenue_query(monkeypatch, rows, calls=None):
    def q(start, end, metrics, dims="creatorContentType"):
        if calls is not None:
            calls.append((start, end, metrics, dims))
        assert "estimatedRevenue" in metrics, metrics
        return None if rows is None else {"rows": rows}
    monkeypatch.setattr(ypp, "_query", q)
    return q


def test_b_one_estimate_row_for_last_month_in_rupees(monkeypatch, setting):
    setting("USD_INR", "100")
    calls = []
    _revenue_query(monkeypatch, [["videoOnDemand", 10.0], ["shorts", 2.5]], calls)
    got = G.fetch_youtube_revenue(NOW)
    assert got == pytest.approx(1250.0), got
    assert calls == [("2026-11-01", "2026-11-30", "estimatedRevenue", "creatorContentType")], calls
    rows = core.store().rows("Revenue_Log")
    assert len(rows) == 1 and rows[0]["month"] == "2026-11", rows
    assert float(rows[0]["inr_received"]) == pytest.approx(1250.0), rows
    assert "estimat" in (rows[0].get("source", "") + " " + rows[0].get("note", "")).lower(), rows


def test_b_never_twice_for_a_month(monkeypatch, setting):
    setting("USD_INR", "100")
    calls = []
    _revenue_query(monkeypatch, [["videoOnDemand", 10.0]], calls)
    assert G.fetch_youtube_revenue(NOW) == pytest.approx(1000.0)
    assert G.fetch_youtube_revenue(NOW + dt.timedelta(days=2)) is None
    assert len(calls) == 1 and len(core.store().rows("Revenue_Log")) == 1


def test_b_a_row_the_owner_typed_is_never_written_over(monkeypatch, setting):
    setting("USD_INR", "100")
    core.store().append("Revenue_Log", [{"month": "2026-11", "source": "", "inr_received": "5000", "note": ""}])
    calls = []
    _revenue_query(monkeypatch, [["videoOnDemand", 10.0]], calls)
    assert G.fetch_youtube_revenue(NOW) is None
    assert calls == [], calls
    rows = core.store().rows("Revenue_Log")
    assert len(rows) == 1 and rows[0]["inr_received"] == "5000", rows


def test_b_nothing_while_the_channel_earns_nothing_or_youtube_refuses(monkeypatch, setting):
    setting("USD_INR", "100")
    _revenue_query(monkeypatch, [["videoOnDemand", 0.0], ["shorts", 0.0]])
    assert G.fetch_youtube_revenue(NOW) is None
    assert core.store().rows("Revenue_Log") == []


def test_b_youtube_refusing_writes_nothing_and_is_asked_again_tomorrow(monkeypatch, setting):
    setting("USD_INR", "100")
    calls = []
    _revenue_query(monkeypatch, None, calls)
    assert G.fetch_youtube_revenue(NOW) is None
    assert G.fetch_youtube_revenue(NOW + dt.timedelta(days=1)) is None
    assert len(calls) == 2 and core.store().rows("Revenue_Log") == []      # a failed call is asked again the next day (at most ten days in a month: test_gapmends_27dec.py)


def test_b_nothing_before_the_3rd(monkeypatch, setting):
    setting("USD_INR", "100")
    calls = []
    _revenue_query(monkeypatch, [["videoOnDemand", 10.0]], calls)
    assert G.fetch_youtube_revenue(dt.datetime(2026, 12, 2, 12, 0, tzinfo=dt.timezone.utc)) is None
    assert calls == [] and core.store().rows("Revenue_Log") == []


def test_b_a_crash_during_the_ask_writes_nothing_and_is_asked_again_tomorrow(monkeypatch, setting):
    setting("USD_INR", "100")
    calls = []

    def boom(start, end, metrics, dims="creatorContentType"):
        calls.append(start)
        raise RuntimeError("the job died here")

    monkeypatch.setattr(ypp, "_query", boom)
    assert G.fetch_youtube_revenue(NOW) is None
    assert G.fetch_youtube_revenue(NOW + dt.timedelta(days=1)) is None
    assert len(calls) == 2 and core.store().rows("Revenue_Log") == []      # nothing was marked done before the question, so tomorrow asks again


def test_b_an_estimate_never_raises_the_cap_at_all(setting):
    setting("BUDGET_MODE", "growth"); setting("BUDGET_FLOOR_INR", "5000"); setting("BUDGET_CEILING_INR", "6000")
    setting("REVENUE_SHARE", "0.10"); setting("GROWTH_REVENUE_SHARE", "0.25"); setting("BREAKOUT_FUND_ON", "FALSE")
    last = (core.now_utc().replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
    core.store().append("Revenue_Log", [{"month": last, "source": "YouTube Analytics (estimate)",
                                          "inr_received": "100000", "note": "estimate by YouTube"}])
    assert G.last_month_revenue() == pytest.approx(100000.0)      # the estimate is read as last month's revenue (nothing typed stands)...
    assert G.cap_inr() == pytest.approx(5000.0), G.cap_inr()      # ...but the cap's base is counted from typed revenue alone: the floor, growth share and all


# ------------------------------------------------------------------ C: a claim that blocks nothing
def _seed_claim_films():
    core.store().append("Specials", [
        {"ts": _days_ago(40), "id": "SC1", "kind": "short", "title": "Claimed film", "yt_id": "v_claim", "status": "POSTED"},
        {"ts": _days_ago(40), "id": "SE1", "kind": "short", "title": "Earning film", "yt_id": "v_earn", "status": "POSTED"},
        {"ts": _days_ago(40), "id": "SC2", "kind": "short", "title": "Quiet film", "yt_id": "v_quiet", "status": "POSTED"},
    ])


def _claim_query(monkeypatch, per_video, channel=3.5):
    def q(start, end, metrics, dims="creatorContentType"):
        if dims == "video":
            assert "estimatedRevenue" in metrics and "views" in metrics, metrics
            return {"rows": per_video}
        assert "estimatedRevenue" in metrics, metrics
        return {"rows": [["videoOnDemand", channel]]}
    monkeypatch.setattr(ypp, "_query", q)


def _claim_cards():
    return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "copyright_claim"]


def test_c_one_card_for_a_public_film_with_views_and_exactly_no_income(monkeypatch):
    _seed_claim_films()
    _claim_query(monkeypatch, [["v_claim", 1500, 0.0], ["v_earn", 2000, 3.5], ["v_quiet", 999, 0.0], ["v_unknown", 5000, 0.0]])
    assert ypp.claim_watch(NOW) == ["v_claim"]
    cards = _claim_cards()
    assert len(cards) == 1, cards
    text = cards[0]["text"]
    assert "Claimed film" in text and "copyright claim" in text and "studio.youtube.com/video/v_claim/copyright" in text, text
    assert "If you do nothing" in text and "nothing else changes" in text, text
    assert ypp.claim_watch(NOW + dt.timedelta(days=7)) == [] and len(_claim_cards()) == 1
    assert NT.KINDS["copyright_claim"] == (NT.CARD, "needs") and NT.REASONS["copyright_claim"] == NT.ONLY_HE
    assert 3 < len(NT.NAMES["copyright_claim"]) <= 24


def test_c_exactly_1000_views_counts(monkeypatch):
    _seed_claim_films()
    _claim_query(monkeypatch, [["v_claim", 1000, 0], ["v_earn", 10, 0.25]])
    assert ypp.claim_watch(NOW) == ["v_claim"] and len(_claim_cards()) == 1


def test_c_no_card_before_the_channel_has_earned_something(monkeypatch):
    _seed_claim_films()
    _claim_query(monkeypatch, [["v_claim", 5000, 0.0], ["v_earn", 5000, 0.0]], channel=0.0)
    assert ypp.claim_watch(NOW) == [] and _claim_cards() == []


def test_c_a_missing_revenue_figure_is_never_read_as_zero(monkeypatch):
    _seed_claim_films()
    _claim_query(monkeypatch, [["v_claim", 5000], ["v_earn", 5000, 1.0]])
    assert ypp.claim_watch(NOW) == [] and _claim_cards() == []
