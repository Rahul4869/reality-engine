"""Job 95: small things that decide January. Offline, WI_FAKE=1, invented rows only."""
import datetime as dt

from whatifs import core, publish as PUB, scenecut as SC, scoreboard as SB, ypp as YPP

NOW = dt.datetime(2027, 1, 10, 9, 0, tzinfo=dt.timezone.utc)


# ------------------------------------------------------------------ 1. the Partner Programme: a week's pace, the whole list, no small-step card before its day
def _cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "ypp_tier"]


def _on():
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("YPP_FIRST_BARS", core.DEFAULTS["YPP_FIRST_BARS"][0])


def test_the_pace_needs_a_week_of_readings():
    _on(); core.store().append("Scoreboard", [{"src": "t", "date": "2027-01-02", "subs": 100, "hours": 10.0, "shorts_90": 1000},
                                              {"src": "t", "date": "2027-01-09", "subs": 170, "hours": 20.0, "shorts_90": 2000}])
    assert SB.PACE_DAYS == 7 and SB._pace(SB._rows(), "subs", int) == 10.0


def test_no_small_step_card_before_its_day_and_the_full_card_names_the_whole_list(monkeypatch):
    _on(); assert core.DEFAULTS["SMALL_STEP_FROM"][0] == "2027-02-01"
    core.store().append("Scoreboard", [{"src": "t", "date": "2027-01-10", "subs": 520, "hours": 3010.0, "shorts_90": 10}])
    assert SB.apply_now(NOW) is None and _cards() == []                                     # the small step is reached, its card waits for 1 Feb
    monkeypatch.setattr(YPP, "progress", lambda now=None: {"subs": 520, "hours": 3010.0, "shorts_views_90d": 10, "uploads_90d": 5, "at": "x"})
    core.set_setting("YPP_WATCH_ON", "TRUE"); YPP.check(NOW); assert _cards() == []           # ... and the old 500-tier card too
    feb = dt.datetime(2027, 2, 1, 9, 0, tzinfo=dt.timezone.utc)
    assert SB.apply_now(feb) and len(_cards()) == 1 and "first tier" in _cards()[0]["text"]
    core.store().append("Scoreboard", [{"src": "t", "date": "2027-02-02", "subs": 1100, "hours": 8100.0, "shorts_90": 10}])
    SB.apply_now(feb + dt.timedelta(days=1)); t = _cards()[-1]["text"]
    for words in ("2-Step Verification", "terms", "AdSense", "inside Studio only", "In Progress", "delete, hide or rename nothing"): assert words in t, words


# ------------------------------------------------------------------ 2. never two Shorts of ONE long film in a row
LID, OTHER = "SC20270101090000", "SC20270102090000"


def _long(lid, pub):
    core.store().append("Specials", [{"ts": core.iso(pub), "id": lid, "kind": "setfilm", "format": "comic", "title": "T", "yt_id": "vid" + lid[-6:], "status": "POSTED"}])


def _short(sid, lid, ts, posted=False):
    row = {"ts": core.iso(ts), "id": sid, "kind": "short", "format": "D", "slate": f"story:{lid}.2", "turns": f"story_scene_of={lid};story_scene=2", "title": "S",
           "yt_id": "y" + sid if posted else "", "status": "POSTED" if posted else "APPROVED"}
    core.store().append("Specials", [row]); return row


def test_the_second_short_of_a_film_waits_for_another_post_at_most_six_days(monkeypatch, setting):
    setting("SCENE_ON", "TRUE"); monkeypatch.setattr(PUB, "yt_status", lambda *_: "public")
    pub = NOW - dt.timedelta(days=4); _long(LID, pub)
    _short("SH1", LID, pub + dt.timedelta(days=1), posted=True)
    two = _short("SH2", LID, pub + dt.timedelta(days=2))
    assert SC.post_wait(two, NOW) == ""                                                       # 1 Jan 2027: nothing else lies ready: an empty day is worse
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=1)), "made": core.iso(NOW - dt.timedelta(days=1)), "id": "SH9", "kind": "short", "format": "D", "slate": "story:own.1", "title": "S", "status": "APPROVED"}])
    assert "another post" in SC.post_wait(two, NOW)                                          # the newest post is its own film's first Short
    assert SC.post_wait(two, pub + dt.timedelta(days=6, minutes=1)) == ""                     # day 6 after the film: it goes anyway
    _long(OTHER, NOW - dt.timedelta(hours=1))
    assert SC.post_wait(two, NOW) == ""                                                       # another post is out: it may go


# ------------------------------------------------------------------ 3. the day line no longer stops a film the month's cap has room for
def test_the_day_line_lets_a_planned_film_of_the_16th_go_while_the_cap_has_room(monkeypatch, setting):
    from whatifs import facts as FCT, governor as G
    d16 = dt.datetime(2027, 1, 16, 9, 0, tzinfo=dt.timezone.utc); setting("FACTS_OVER", "2027-01")
    monkeypatch.setattr(G, "cap_inr", lambda: 13250.0); monkeypatch.setattr(G, "long_price", lambda: 1300.0)
    monkeypatch.setattr(G, "own_spend_inr", lambda now=None: 9000.0)                         # over the day line (Rs 6,839 by the 16th)
    monkeypatch.setattr(G, "remaining_inr", lambda: 13250.0 - 9000.0)                         # ... but the month has room for a film at the full price
    assert FCT.held(d16) is False                                                             # the film's own date rule decides
    monkeypatch.setattr(G, "own_spend_inr", lambda now=None: 12500.0); monkeypatch.setattr(G, "remaining_inr", lambda: 750.0)
    assert FCT.held(d16) is True                                                              # the month's cap still stops the one too many


# ------------------------------------------------------------------ 5. a Short made before the marking but after JUDGE_FROM passes
def test_a_short_made_after_judge_from_but_before_the_marking_is_ours(setting):
    setting("YT_CHANNEL_MOVED_AT", "2027-01-05T00:00:00Z"); setting("JUDGE_FROM", "2027-01-02T00:00:00Z")
    assert PUB.old_channel_film({"id": "SH1", "kind": "short", "made": "2027-01-01T12:00:00Z"})           # before JUDGE_FROM: the old channel's
    assert not PUB.old_channel_film({"id": "SH2", "kind": "short", "made": "2027-01-03T12:00:00Z"})       # after it: ours, it passes
    setting("JUDGE_FROM", ""); assert PUB.old_channel_film({"id": "SH2", "kind": "short", "made": "2027-01-03T12:00:00Z"})      # no JUDGE_FROM: as before


# ------------------------------------------------------------------ 6. ideas on a day
def test_the_ideas_round_runs_on_its_day_whatever_the_stock_and_the_cell_empties_after(monkeypatch, setting):
    from whatifs import comicidea as CI
    monkeypatch.setattr(CI, "stock", lambda: 0); monkeypatch.setattr(CI.W, "on", lambda: False)      # the stock is full: no round of its own
    assert core.DEFAULTS["IDEAS_ROUND_DAY"][0] == "" and CI.needed() is False
    setting("IDEAS_ROUND_DAY", "2027-01-20"); real = CI.round_day
    monkeypatch.setattr(CI, "round_day", lambda now=None: real(dt.datetime(2027, 1, 19, 20, 0, tzinfo=dt.timezone.utc)))      # 20 Jan, 01:30 in India
    assert CI.needed() is True and CI.needed() is True and core.S("IDEAS_ROUND_DAY") == "2027-01-20"      # yes all that day: weekly runs one round a day
    assert real(dt.datetime(2027, 1, 21, 9, 0, tzinfo=dt.timezone.utc)) is False and core.S("IDEAS_ROUND_DAY") == ""      # the day passed: the cell is empty again
    monkeypatch.setattr(CI, "round_day", real); assert CI.needed() is False


# ------------------------------------------------------------------ 7. films per month
def test_films_per_month_by_its_own_cell(setting):
    from whatifs import governor as G
    assert core.DEFAULTS["COMIC_FILMS_BY_MONTH"][0] == ""                                     # shipped empty (CHANGED 03:00 IST)
    setting("COMIC_FILMS_MONTH", "14"); setting("MIX_LONG", "")
    setting("COMIC_FILMS_BY_MONTH", '{"2027-01": 5}')
    assert G.comic_month(dt.datetime(2027, 1, 9, tzinfo=dt.timezone.utc)) == 5
    assert G.comic_month(dt.datetime(2027, 2, 9, tzinfo=dt.timezone.utc)) == 14               # February: the standing cell
    setting("COMIC_FILMS_BY_MONTH", "{broken"); assert G.comic_month(dt.datetime(2027, 1, 9, tzinfo=dt.timezone.utc)) == 14
