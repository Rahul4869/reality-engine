"""LONG FILMS FIRST (25 Dec 2026): while the story road makes long films by itself (STORY_ON and COMIC_ON) the month's money and count are theirs first and Shorts take what is left; with COMIC_ON FALSE every sum stays as it was. Fake mode, no keys, no network."""
import datetime as dt, json
import pytest
from whatifs import caretaker as CT, core, costguard as CG, dash as DS, governor as G, makeup as MU, manage as MG, notify as NT, publicdoor as DOOR, push as PU, release as REL, setfilm as SF, setplan as SPL, shorts2 as SH, turns as TU, unwatched as UNW
from whatifs import builds as BLD

UTC = dt.timezone.utc
H = dt.timedelta(hours=1)
def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
JAN1, JAN30, JAN31 = T("2027-01-01 12:00"), T("2027-01-30 12:00"), T("2027-01-31 12:00")

def plant(monkeypatch, now):
    for m in (G, PU, MU, SH): monkeypatch.setattr(m, "now_utc", lambda: now)

@pytest.fixture
def money(setting, monkeypatch):
    """The story road on, the month's room and a Short's price planted, no share and no bridge."""
    for k, v in (("STORY_ON", "TRUE"), ("SHORTS_TRACK_ON", "TRUE"), ("MONTH_RESERVE_INR", "0"), ("SHORT_MOTION_ON", "FALSE"), ("SHORTS_PER_MONTH", "12"), ("SET_ON", "FALSE")): setting(k, v)
    room = [9922.0]
    monkeypatch.setattr(G, "production_room_inr", lambda: room[0]); monkeypatch.setattr(G, "short_inr", lambda: 100.0); monkeypatch.setattr(G, "yields", lambda now=None: {"bridge": None, "off": frozenset(), "variety_usd": 0.0})
    plant(monkeypatch, JAN1)
    return room

def longs(n, mk="2027-01", status="POSTED", first=0):
    core.store().append("Specials", [{"id": f"SF{i}", "kind": "setfilm", "ts": f"{mk}-02T10:00:00Z", "status": status, "yt_id": f"ytSF{i}"} for i in range(first, first + n)])


# ------------------------------------------------------------------ a: the road off, as before (passes on the unchanged code too)
def test_with_comic_off_every_sum_is_as_before(money, setting):
    sp = G.split(JAN1)
    assert (sp["plan"], sp["fit"], sp["long_left"], sp["need_long_inr"], sp["more"]) == (12, 12, 0, 0, 99)
    assert G.long_kept(JAN1) == 0 and MU.month_count("2027-01", JAN1) == 31 and PU.terms(JAN1, 3, 12) == (3, 12, None)


# ------------------------------------------------------------------ b, c: the long films' money first
def test_twelve_long_films_are_kept_and_shorts_take_the_rest(money, setting):
    setting("COMIC_ON", "TRUE")
    assert G.max_long_videos() == 12 and G.long_price() == 450 and G.long_price(True) == 450 and G.long_kept(JAN1) == 12
    sp = G.split(JAN1)
    assert (sp["plan"], sp["need_long_inr"], sp["long_left"], sp["fit"], sp["bridge"]) == (10, 5400, 12, 10, None)
    p = G.plan_parts()
    assert (p["n_long"], p["n_short"], p["long_other"], p["long_s"]) == (12, 10, 450, 0) and p["left"] == pytest.approx(p["room"] - p["reserve"] - 5400 - 10 * p["short_other"])

def test_the_films_made_are_counted_and_the_days_left_bound_what_is_kept(money, setting):
    setting("COMIC_ON", "TRUE"); longs(9); longs(2, status="FILE_HELD (film_verdict)", first=20); longs(2, status="HELD", first=30); longs(3, mk="2026-12", first=40)
    assert G.long_videos_this_month(JAN1) == 9 and G.long_kept(JAN30) == 2 and G.long_kept(JAN31) == 1
    assert G.long_kept(JAN1) == 3

def test_money_for_six_films_leaves_no_short_and_nothing_past_the_kept_money(money, setting):
    setting("COMIC_ON", "TRUE"); money[0] = 2700.0
    sp = G.split(JAN1); assert sp["fit"] == sp["made"] == 0 and sp["more"] == 0
    ok, why = G.extras_allowed(100.0); assert not ok and "12 video" in why, why

def test_the_share_takes_the_long_films_off_before_it_counts_what_a_month_pays(money, setting):
    for k, v in (("COMIC_ON", "TRUE"), ("SHORT_MOTION_ON", "TRUE"), ("SHORT_SHARE_S1", "0"), ("SHORT_SHARE_S2", "0"), ("SHORT_SHARE_S3", "0"), ("SHORT_SHARE_D", "100")): setting(k, v)
    money[0] = 2700.0; sh = G.motion_share(JAN1)
    assert sh["owed"] == 10 and sh["kept"] == 12 and sh["pays"] == 0, sh
    money[0] = 50000.0; assert G.motion_share(JAN1)["pays"] == 10


# ------------------------------------------------------------------ d, e: the counts
def test_no_short_beside_long_is_no_error(money, setting, monkeypatch):
    setting("COMIC_ON", "TRUE"); setting("SHORTS_BESIDE_LONG", "0"); monkeypatch.setattr(REL, "no_way_up", lambda now=None: "")
    ok, why = SH.cadence(JAN1); assert not ok and "of 0 Shorts" in why, why
    assert MU.month_count("2027-01", JAN1) == 0 and MU.short_terms(JAN1, 3, 12, 0)[1] == 0 and G.split(JAN1)["plan"] == 0
    assert DOOR.month_full("short", "", JAN1) and DOOR.month_full("short", "BRK1", JAN1) == ""      # a hit's follow-up is asked by its own road

def test_follow_ups_past_a_small_count_divide_by_nothing(money, setting, monkeypatch):
    setting("COMIC_ON", "TRUE"); setting("SHORTS_BESIDE_LONG", "2"); setting("HIT_DAILY_ON", "TRUE"); setting("SPLIT_ON", "FALSE"); monkeypatch.setattr(REL, "no_way_up", lambda now=None: "")
    core.store().append("Specials", [{"kind": "short", "id": f"SH{i}", "ts": core.iso(JAN31 - (i + 2) * 24 * H), "status": "POSTED", "made": core.iso(JAN31 - (i + 2) * 24 * H), "follow_of": "x" if i else ""} for i in range(3)])
    assert SH.cadence(JAN31) is not None

@pytest.mark.parametrize("said,most", [('{"2027-01": 18}', 10), ('{"2027-01": 4}', 4), ("", 10)])
def test_the_push_never_raises_the_shorts_above_it(money, setting, said, most):
    for k, v in (("COMIC_ON", "TRUE"), ("PUSH_ON", "TRUE"), ("PUSH_UNTIL", "2027-01-31"), ("PUSH_MONTH_SHORTS", said)): setting(k, v)
    assert PU.terms(JAN1, 3, 12)[1:] == (most, None) and MU.month_count("2027-01", JAN1) == most and MU.short_terms(JAN1, 3, 12, 0)[1] == most and G.split(JAN1)["plan"] == most


# ------------------------------------------------------------------ f, g: the two old turns, out
def test_january_is_not_decided_and_nothing_is_said_about_it(setting, monkeypatch):
    setting("PUSH_ON", "TRUE"); setting("PUSH_UNTIL", "2027-01-31"); plant(monkeypatch, JAN1)
    assert PU.terms(JAN1, 3, 12)[1] == 27      # the rate (6 a week) over 31 days, like every month
    assert not [r for r in core.store().rows("Feature_Ledger") if r.get("stage") == "push"] and not [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key")).startswith("push|jan")]

def _films(views, now):
    longs(len(views), mk="2027-01")
    core.store().append("Lifetime", [{"yt_id": f"ytSF{i}", "video_key": f"SF{i}", "kind": "long", "published": core.iso(now - dt.timedelta(days=20)), "covered": 14, "days": "[]", "sources": "{}", "marks": json.dumps({"14": [14.1, v]})} for i, v in enumerate(views)])

def _cells(): return {r["key"]: r.get("value") for r in core.store().rows("Settings") if r["key"] != "STORY_TURNS"}
def _cards(): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key")).startswith("plan_turn|kind")]

def test_five_small_long_films_give_one_card_and_write_no_cell(setting):
    now = T("2027-01-25 06:00")
    for k, v in (("STORY_ON", "TRUE"), ("PAUSED", "FALSE"), ("JUDGE_FROM", "2026-01-01T00:00:00Z")): setting(k, v)
    _films([100, 999, 50, 700, 300], now); was = _cells()
    assert TU.daily(now) == ["kind"] and TU.daily(now + dt.timedelta(days=1)) == [] and len(_cards()) == 1 and _cells() == was
    assert "999" in _cards()[0]["text"] and "do nothing" in _cards()[0]["text"]

@pytest.mark.parametrize("views", [[100, 1200, 50, 700, 300], [100, 200, 50, 700]])
def test_one_at_1200_or_only_four_give_no_card(setting, views):
    now = T("2027-01-25 06:00")
    for k, v in (("STORY_ON", "TRUE"), ("PAUSED", "FALSE"), ("JUDGE_FROM", "2026-01-01T00:00:00Z")): setting(k, v)
    _films(views, now); assert TU.daily(now) == [] and not _cards()


# ------------------------------------------------------------------ h: the hours between films
NOW = T("2027-01-10 12:00")

@pytest.mark.parametrize("hours,near", [(5, True), (7, False)])
def test_a_long_film_and_a_short_keep_six_hours(setting, hours, near):
    setting("PUBLIC_GAP_H", "20"); longs(1); core.store().update("Specials", "id", "SF0", {"ts": core.iso(NOW - hours * H)})
    assert REL._near("SHNEW", NOW) is near
    core.store().update("Specials", "id", "SF0", {"status": "PRIVATE (the desk looks at it and opens it)"}); assert REL._near("SHNEW", NOW) is False

@pytest.mark.parametrize("hours,near", [(5, True), (7, False)])
def test_an_older_long_video_keeps_six_hours_too(setting, hours, near):
    setting("PUBLIC_GAP_H", "20"); core.store().append("Episodes", [{"episode_id": "EPL", "yt_id": "ytL", "status": "LIVE", "slot_et": core.iso(NOW - hours * H)}])
    assert REL._near("SHNEW", NOW) is near

def test_two_shorts_keep_twenty_and_a_long_film_is_no_short_of_the_day(setting):
    setting("PUBLIC_GAP_H", "20"); core.store().append("Ladder", [{"id": "SHX", "yt_id": "ytSHX", "posted": core.iso(NOW - 19 * H), "state": "POSTED"}])
    assert REL._near("SHNEW", NOW) is True and REL._near("SHNEW", NOW + 2 * H) is False
    longs(1); assert "SF0" not in [i for i, _t in REL.outs(long=False)]

def test_the_long_films_job_waits_for_no_other_run(setting, monkeypatch):
    sent = []; setting("SET_ON", "TRUE"); setting("PAUSED", "FALSE")
    monkeypatch.setattr(SF, "due", lambda now=None: "plan"); monkeypatch.setattr(BLD, "dispatch", lambda w, i: sent.append(i) or True); monkeypatch.setattr(MG, "_gh", lambda *a, **k: {"workflow_runs": [{"status": "in_progress"}]})
    assert SF.start(NOW) is True and sent == [{"kind": "set"}]
    wf = open(".github/workflows/special.yml", encoding="utf-8").read(); assert "inputs.kind == 'set' && 'film'" in wf


# ------------------------------------------------------------------ the public count and what is owed
def test_the_door_counts_the_long_story_films_of_the_month(money, setting):
    setting("COMIC_ON", "TRUE"); longs(11)
    assert DOOR.month_full("setfilm", "SFnew", JAN1) == "" and DOOR.month_full("long", "EPnew", JAN1) == ""
    longs(1, first=50); assert DOOR.month_full("setfilm", "SFnew", JAN1) and DOOR.month_full("long", "EPnew", JAN1) and DOOR.month_full("setfilm", "SF50", JAN1) == ""

def test_no_long_video_is_owed_while_stories_run(setting):
    setting("STORY_ON", "TRUE"); now = T("2026-12-30 12:00")
    eps = [{"episode_id": "E1", "slot_et": "2026-12-19 10:00", "status": "FAILED", "yt_id": ""}]
    assert MU.long_lost("2026-12", eps, now) == 0 and MU.long_left_over("2026-12", eps, now) == 0 and MU.long_slots(eps, now) == []


# ------------------------------------------------------------------ e, i: what he reads, and the price of the writing
def test_what_he_reads_names_the_long_films_first(money, setting, monkeypatch):
    setting("COMIC_ON", "TRUE"); monkeypatch.undo(); setting("STORY_ON", "TRUE"); setting("COMIC_ON", "TRUE"); setting("SHORTS_TRACK_ON", "TRUE")
    longs(1, mk=core.iso()[:7])
    assert any("1 of 12 long films and 0 of 10 Shorts made" in l for l in DS._plain_plan()), DS._plain_plan()
    setting("DASH_TIDY_ON", "TRUE"); assert all("12 long videos and 10 Shorts" in m["text"] or "up to 12 long videos" in m["text"] for m in DS._modes())
    assert "12 long films" in CT.cadence_words() and "10 Shorts a month" in CT.cadence_words()
    told = []; monkeypatch.setattr(NT, "send", lambda k, t, *a, **kw: told.append(t))
    with pytest.raises(SF.Waits): SF._no_money({"title": "T", "id": "x", "alone": True}, "SF1", 100.0, "why")
    assert told and "Shorts go on" not in told[0]

def test_the_months_films_for_claude_leave_twelve_long_films_first(money, setting, monkeypatch):
    setting("COMIC_ON", "TRUE"); monkeypatch.setattr(G, "month_room_inr", lambda: 7000.0); monkeypatch.setattr(CG, "lines", lambda *a, **k: []); monkeypatch.setattr(CG, "total", lambda L: 100.0)
    assert UNW.month_films() == 16

def test_the_price_of_the_writing_follows_the_route(setting, monkeypatch):
    for k, v in (("SCRIPT_MODEL", "opus"), ("PRICE_OPUS_IN", "10"), ("PRICE_OPUS_OUT", "50"), ("PRICE_SONNET_IN", "1"), ("PRICE_SONNET_OUT", "5"), ("MODEL_ROUTES", "")): setting(k, v)
    u = core.S("USD_INR", float); seen = []
    monkeypatch.setattr(G, "extras_allowed", lambda inr, **k: seen.append(inr) or (True, "")); assert SPL._pays(SPL.SCRIPT_TOK, 2, "x")
    one = (SPL.SCRIPT_TOK[0] * 10 + SPL.SCRIPT_TOK[1] * 50) / 1e6 * u
    assert seen == [pytest.approx(2 * one)]
    assert SF.price(1, 0, SPL.SCRIPT_S, 1)["lines"]["script"] == pytest.approx(2 * one, abs=0.1)
