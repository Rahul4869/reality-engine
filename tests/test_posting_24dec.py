"""24 Dec 2026, the posting side of the new channel (gap rows B7, A8, B10, B2, B6, A7). No key, no network, no money."""
import datetime as dt, json
import pytest
from whatifs import core, hdgate as HG, ladder as LAD, launch as LA, notify as NT, publicdoor as DOOR, publish as PUB, release as REL, shorts2 as SH, storycold as COLD
from whatifs.org import risk as RISK

NOW = dt.datetime(2027, 1, 20, 12, tzinfo=dt.timezone.utc); D, H = dt.timedelta(days=1), dt.timedelta(hours=1); z = core.iso


@pytest.fixture(autouse=True)
def _clean(): PUB.FAKE_FAULTS.clear(); yield; PUB.FAKE_FAULTS.clear()

def cards(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]
def rows(tab, **k): return [r for r in core.store().rows(tab) if all(str(r.get(a)) == str(b) for a, b in k.items())]


# ------------------------------------------------------------------ B7: the old channel's films close nothing here
@pytest.fixture
def look(monkeypatch, setting):
    """OLD was public before our first Resume, NEW was made before it and public after it; gone = what YouTube does not show our key."""
    setting("UPLOAD_LOCK", "off"); setting("JUDGE_FROM", z(NOW - 5 * D)); gone = set(); film = lambda k, made: {"id": k, "kind": "short", "ts": z(made), "made": z(made), "title": f"Film {k}", "yt_id": "y" + k, "status": "POSTED"}
    core.store().append("Specials", [film("OLD", NOW - 40 * D), film("OLD2", NOW - 41 * D), film("NEW", NOW - 6 * D)]); core.store().append(LAD.TAB, [{"id": "NEW", "yt_id": "yNEW", "state": "POSTED", "posted": z(NOW - 3 * D)}])
    ok = {"upload": "processed", "reason": "", "rating": "", "blocked": [], "privacy": "public"}; monkeypatch.setattr(RISK, "_video_states", lambda ids: {i: dict(ok) for i in ids if i not in gone}); return gone

def _look(when=NOW): RISK.run(when, only=("platform_flag",))

def test_b7_an_old_film_taken_down_on_the_old_channel_is_no_finding_and_a_new_one_is(look):
    look.add("yOLD"); _look(); assert not cards("risk_gone") and not rows("Decisions", key="platform_flag") and core.S("UPLOAD_LOCK") == "off"
    look.add("yNEW"); _look(NOW + D); c, = cards("risk_gone"); assert "Film NEW" in c["text"]      # made before the Resume, public after it: ours

def test_b7_the_only_film_of_the_new_channel_is_still_missed_when_it_is_gone(look):
    """The old films are still asked for: that YouTube knows them proves that it answered."""
    look.add("yNEW"); _look(); assert len(cards("risk_gone")) == 1

def test_b7_a_card_from_before_the_move_closes_nothing_once_the_date_is_there(look, setting):
    setting("JUDGE_FROM", ""); look.add("yOLD"); _look(); c, = cards("risk_gone")
    setting("JUDGE_FROM", z(NOW)); RISK._gone_default(c); assert core.S("UPLOAD_LOCK") == "off"
    setting("JUDGE_FROM", ""); RISK._gone_default(c); assert core.S("UPLOAD_LOCK") == "on"

def test_b7_a_marked_channel_and_no_date_yet_nothing_of_ours_is_out_on_it(look, setting): setting("JUDGE_FROM", ""); setting("YT_CHANNEL_MARK", "x" * 16); look.update(("yOLD", "yNEW")); _look(); assert not cards("risk_gone")


# ------------------------------------------------------------------ A8: no mark of the new channel, no story anywhere
@pytest.fixture
def road(monkeypatch, setting):
    """The release road with its door open; road(sid, story=True) = one finished Short that waits; road.n = what left for each platform."""
    from tests import test_v12_release as TR
    monkeypatch.setattr(DOOR, "LEGACY", True); TR._shipped_cells(setting); setting("SHORT_LOCALIZE_ON", "FALSE"); monkeypatch.delenv("G_REFRESH_YT", raising=False)
    class Road:
        T, row, recs = TR.NOW, staticmethod(TR._row), staticmethod(TR._recs); n = TR._count(monkeypatch)
        def __call__(self, sid, story=True, premise="What if the Moon left tonight?"):
            setting("STORY_ON", "FALSE"); monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: False); TR._short(monkeypatch, setting, sid, premise=premise)
            if story: core.store().update("Specials", "id", sid, {"slate": f"story:{sid.lower()}"})
            setting("STORY_ON", "TRUE"); monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True)
    return Road()

def _opens(channel, old="UC-old"): PUB.FAKE_FAULTS["youtube"] = {"channel": channel, "channel_old": old, "channel_name": "Our films"}

def test_a8_with_no_mark_and_no_key_of_its_own_a_story_waits_on_every_platform_with_one_card(road, monkeypatch, setting):
    road("SHA8"); _opens("UC-old")
    for k in range(1, 4): REL.settle(road.T + k * H)
    r = road.recs("SHA8"); assert road.n == {"youtube": 0, "instagram": 0, "facebook": 0} and r["youtube"]["state"] == REL.RETRY and int(r["youtube"]["tries"]) == 0 and str(r["youtube"]["note"]).startswith("waiting: ")
    assert road.row("SHA8")["status"].startswith("UPLOAD_WAITING (") and REL.shut_out(road.T + 3 * H) == ["SHA8"]      # it counts among the films YouTube does not take: with two of them nothing new is paid for
    c, = cards("pipeline_stop"); assert "old channel" in c["text"] and "Google Sign-in (one time)" in c["text"] and "G_REFRESH_YT" in c["text"] and NT.stand(c)[1] == "Films wait to go up"
    monkeypatch.setenv("G_REFRESH_YT", "new"); setting("YT_CHANNEL_OURS", "UC-new"); _opens("UC-new"); REL.settle(road.T + 4 * H)      # his step is done: marked by the first film itself, and it goes
    assert road.row("SHA8")["yt_id"] and road.n["youtube"] == 1 and core.S("YT_CHANNEL_MARK") and not [x for x in NT.open_rows() if x["kind"] == "pipeline_stop"]

def test_a8_a_key_that_is_not_proven_sends_the_story_nowhere_too(road, monkeypatch):
    """Instagram and Facebook went out while YouTube waited for the proof."""
    road("SHA8B"); monkeypatch.setenv("G_REFRESH_YT", "new"); _opens("UC-third"); REL.settle(road.T + H); assert set(road.n.values()) == {0} and len(cards("pipeline_stop")) == 1 and cards("pipeline_stop")[0]["text"] == PUB.UNMARKED["unnamed"]
    assert "Our films" in next(r for r in core.store().rows("Setup_Status") if r["step"] == "youtube_channel")["detail"]      # no channel named: the card says the hold, the Sheet says what the key opens

@pytest.mark.parametrize("story, on", [(False, "TRUE"), (True, "FALSE")])
def test_a8_a_film_of_the_older_kind_and_a_pipeline_without_stories_go_as_before(road, setting, story, on):
    """JOB K30 G2: on a marked channel; with no mark nothing is uploaded."""
    road("SHA8C", story); setting("STORY_ON", on); _opens("UC-old"); setting("YT_CHANNEL_MARK", PUB.channel_print()); REL.settle(road.T + H); assert road.row("SHA8C")["yt_id"] and road.n["youtube"] == 1 and not cards("pipeline_stop")

def test_a8_a_marked_channel_gets_its_story(road, setting): road("SHA8D"); _opens("UC-one"); setting("YT_CHANNEL_MARK", PUB.channel_print()); REL.settle(road.T + H); assert road.row("SHA8D")["yt_id"]


# ------------------------------------------------------------------ B10: a film put up by hand keeps the next one a day away
def _by_hand(sid, at): core.store().append(LAD.TAB, [{"id": sid, "topic": sid, "yt_id": "yt" + sid, "posted": z(at), "state": "POSTED"}])

@pytest.mark.parametrize("hours, waits", [(1, True), (19, True), (21, False)])
def test_b10_a_story_waits_a_day_after_a_film_that_was_put_up_by_hand(road, setting, hours, waits):
    setting("PUBLIC_GAP_H", "20"); road("SHB10"); _by_hand("SHHAND", road.T - hours * H); assert REL._near("SHB10", road.T) is waits and REL._same_day("SHB10", road.T) is waits
    setting("PUBLIC_GAP_H", "0"); assert REL._near("SHB10", road.T) is False

def test_b10_it_counts_once_and_never_against_itself(road):
    """The month's even spread counts these times: a film with a record on the release sheet and a step on the ladder is one film."""
    t = road.T - 3 * H; _by_hand("SHA", t); _by_hand("SHB", t - D); REL._save("SHB", "youtube", t - D, state=REL.DONE, native_id="ytSHB")
    outs = lambda *a: sorted(at for _id, at in REL.outs(*a)); assert outs() == [t - D, t] and outs("SHA") == [t - D] and outs("SHB") == [t]


# ------------------------------------------------------------------ B6: a new channel is marked, and what the Sheet kept of the old one goes by itself
OLD = {"REACH_JOB_ID": "job-of-the-old-one", "REACH_LAST_CREATED": "2026-12-15T08:00:00Z", "YPP_PROGRESS": '{"subs": 6}', "OWN_FILMS_FIRST": "2026-12-23T16:57:00Z"}

@pytest.fixture
def sheet(monkeypatch, setting):
    """The Sheet as it stands on the day of the move; sheet() = Setup is run with the key of this channel; sheet.lines = the log."""
    lines = []; monkeypatch.setattr(PUB, "log", lambda t, *a, **k: lines.append(t)); monkeypatch.setenv("G_REFRESH_YT", "new")
    def fill():
        for k, v in OLD.items(): core.set_setting(k, v)
    def setup(channel, old="UC-old"): setting("YT_CHANNEL_OURS", channel); _opens(channel, old); return PUB.mark_channel()
    setup.lines, setup.fill = lines, fill; fill(); setting("JUDGE_FROM", "")
    core.store().append("Lifetime", [{"yt_id": "y1", "video_key": "S1", "kind": "short", "published": "2026-12-01T10:00:00Z", "best": 900, "state": "none", "verdict": "Never got a first push", "closed": ""},
                                     {"yt_id": "y2", "video_key": "S2", "kind": "short", "published": "2026-10-01T10:00:00Z", "best": 50, "state": "none", "verdict": "Too early to say", "closed": "2026-12-20T00:00:00Z"}]); return setup

def _cells(): return {k: core.S(k) for k in OLD}

def test_b6_what_speaks_of_the_old_channel_is_emptied_written_down_and_never_deleted(sheet):
    from whatifs import lifetime as LIFE
    assert sheet("UC-new") == "" and _cells() == dict.fromkeys(OLD, "") and core.S("YT_CHANNEL_MARK"); line, = [x for x in sheet.lines if "emptied" in x]
    assert all(f"{k} was '{v}'" in line for k, v in OLD.items()) and "UC-" not in line
    a, b = rows("Lifetime"); assert a["closed"] and b["closed"] == "2026-12-20T00:00:00Z" and all(r["verdict"].startswith("Of the old channel. ") for r in (a, b)) and (a["best"], b["best"]) in ((900, 50), ("900", "50"))
    assert core.S("JUDGE_FROM") and [LIFE.judged(5000, r["published"]) for r in (a, b)] == ["old", "old"]      # whatever stood on the old channel teaches nothing here

@pytest.mark.parametrize("emptied", [False, True])
def test_b6_the_same_channel_again_empties_nothing(sheet, setting, emptied):
    sheet("UC-new"); sheet.fill(); began = core.S("JUDGE_FROM"); setting("JUDGE_FROM", "2026-12-26T00:00:00Z"); core.store().update("Lifetime", "yt_id", "y1", {"verdict": "Growing", "closed": ""})
    if emptied: setting("YT_CHANNEL_MARK", "")
    assert began and sheet("UC-new") == "" and _cells() == OLD and core.S("JUDGE_FROM") == "2026-12-26T00:00:00Z" and rows("Lifetime")[0]["closed"] == "" and len([x for x in sheet.lines if "emptied" in x]) == 1

def test_b6_another_move_years_later_does_it_again(sheet, setting): sheet("UC-new"); sheet.fill(); setting("YT_CHANNEL_MARK", ""); sheet("UC-third"); assert _cells() == dict.fromkeys(OLD, "") and rows("Lifetime")[0]["verdict"].count("Of the old channel. ") == 1

def test_b6_a_first_mark_with_the_one_old_key_is_the_channel_we_always_had(sheet, monkeypatch): monkeypatch.delenv("G_REFRESH_YT"); assert sheet("UC-old") == "" and core.S("YT_CHANNEL_MARK") and _cells() == OLD and not core.S("JUDGE_FROM")

def test_b6_a_channel_that_is_not_taken_empties_nothing(sheet, setting): setting("YT_CHANNEL_OURS", "UC-new"); _opens("UC-third"); assert PUB.mark_channel() == "stranger" and _cells() == OLD


# ------------------------------------------------------------------ A7: three days of rest, and the first film after it goes out another way
def _story(sid, status, cell="", slate="story:x"):
    core.store().append("Specials", [{"id": sid, "kind": "short", "slate": slate, "title": f"Film {sid}", "status": status, "ts": z(NOW - 2 * D), "made": z(NOW - 2 * D), "yt_id": cell}]); core.store().append(LAD.TAB, [{"id": sid, "topic": sid, "state": "MADE"}])

def _told_story(sid, **k):
    import copy
    from tests.test_follow1_cold import RAW
    from whatifs import storyshort as ST
    st = dict(ST.read(copy.deepcopy(RAW)), id=sid.lower(), topic_words=["shadow"], title="What if your shadow walked away?", other_title="Your shadow has a life of its own", **k); ST.keep(st, sid); core.store().update("Specials", "id", sid, {"title": st["title"]}); return st

def _rested(end): core.set_setting("STORY_COLD_TOLD", json.dumps({"rest": ["A", "B", "C"], "rested": z(end)}))

def test_a7_the_rest_is_three_days(setting):
    assert core.DEFAULTS["STORY_REST_DAYS"][0] == "3"; setting("PAUSED", "FALSE")
    for i in range(3):
        core.store().append("Specials", [{"id": f"S{i}", "kind": "short", "slate": "story:x", "title": f"F{i}", "status": "POSTED", "made": z(NOW - 9 * D)}])
        core.store().append("Lifetime", [{"yt_id": f"y{i}", "video_key": f"S{i}", "kind": "short", "published": z(NOW - (8 - i) * D), "covered": 4, "days": "[]", "sources": json.dumps({"SHORTS": [[0, 10, 0]]}), "marks": json.dumps({"3": [3.1, 12]})}])
    assert COLD.rest(NOW) and core.S("POSTING_RESTS_UNTIL") == z(NOW + 3 * D)

def test_a7_the_first_film_after_the_rest_has_its_other_title_and_the_second_its_own(road, setting):
    road("SHA7A"); _opens("UC-one"); setting("YT_CHANNEL_MARK", PUB.channel_print()); st = _told_story("SHA7A"); _rested(road.T); REL.settle(road.T + H); vid = road.row("SHA7A")["yt_id"]
    assert PUB.yt_read(vid)["title"] == st["other_title"] == road.row("SHA7A")["title"]
    road("SHA7B", premise="What if rain fell upward?"); st = _told_story("SHA7B"); REL.settle(road.T + 26 * H); assert PUB.yt_read(road.row("SHA7B")["yt_id"])["title"] == st["title"]

def test_a7_a_second_try_keeps_the_title_of_the_first_and_without_a_rest_nothing_changes(road):
    road("SHA7C"); st = _told_story("SHA7C"); r = road.row("SHA7C"); assert COLD.after_rest_title(r)["title"] == st["title"]
    _rested(road.T); new = COLD.after_rest_title(r); assert new["title"] == st["other_title"] == road.row("SHA7C")["title"] and COLD.after_rest_title(road.row("SHA7C"))["title"] == st["other_title"]

def test_a7_a_story_with_no_second_title_goes_out_as_it_is(road): road("SHA7D"); st = _told_story("SHA7D", openings=[], own_question=""); core.store().replace("Stories", [dict(r, json=json.dumps(dict(json.loads(r["json"]), other_title=""))) for r in core.store().rows("Stories")]); _rested(road.T); assert COLD.after_rest_title(road.row("SHA7D"))["title"] == st["title"]

def test_a7_a_story_written_in_the_rest_opens_another_way_until_one_is_out(setting):
    from tests.test_follow1_cold import RAW
    assert COLD.plan() == COLD.NONE; _rested(NOW + D); p = COLD.plan(); assert p["opens"] in COLD.OPENS and p["opens"] in p["say"] and not p["left"]
    st = COLD.mark({"followed": "its own"}, p); assert st["opens_as"] == p["opens"] and "rest" in st["followed"] and COLD.missed({"shape": "", "well": "x"}, p) == []      # no shape is asked for and no story that lies ready is passed over
    _story("SHOUT", "POSTED", "AbCdEfGh_-1"); core.store().update(LAD.TAB, "id", "SHOUT", {"posted": z(NOW + D + H), "state": "POSTED"}); assert COLD.plan() == COLD.NONE


# ------------------------------------------------------------------ B20: the first comment under a story asks for the viewer's own what-if and thanks the one whose comment became a film
def _asked_story(sid, **k):
    import copy
    from tests.test_follow1_question import Q, RAW
    from whatifs import storyshort as ST
    ST.keep(dict(ST.read(dict(copy.deepcopy(RAW), own_question=Q)), **k), sid); return Q, {"id": sid, "hook": "story", "premise": RAW["title"], "title": "x"}

@pytest.fixture
def named(monkeypatch, setting):
    """The writer is asked to name the comment its story came from, and stories are made (the invitation is said only then)."""
    setting("STORY_3D_ON", "TRUE")
    from whatifs import storyshort as ST
    f = ST.form() + '"from_comment"'; monkeypatch.setattr(ST, "form", lambda: f)

def test_b20_the_question_then_the_invitation_and_the_long_film_after_it(named):
    q, r = _asked_story("SH20"); assert LAD.own_text(r) == q + "\nOr tell me your own what-if: the best one becomes a film." and LAD.own_text(r, "https://youtu.be/L").endswith("a film.\n\nFull story: https://youtu.be/L")
    assert "Or tell me" not in LAD.own_text(dict(r, hook="pov"))      # a Short of the older kind keeps its text

def test_b20_no_promise_while_no_story_can_name_its_comment(monkeypatch):
    from whatifs import storyshort as ST
    f = ST.form().replace('"from_comment"', ""); monkeypatch.setattr(ST, "form", lambda: f); q, r = _asked_story("SH20"); assert LAD.own_text(r) == q

@pytest.mark.parametrize("by, says", [("@mia.draws-7", "by @mia.draws-7"), ("Bo", "by Bo"), ("@best.deals.com", ""), ("www.x.io", ""), ("Mia Lopez", ""), ("mia" + "@" + "mail.org", ""), ("@telegram_win", ""), ("", ""), (None, ""), ("+49 151 23456789", "")])
def test_b20_the_viewer_is_thanked_by_the_name_he_chose_when_it_is_a_clean_word(named, by, says):
    _q, r = _asked_story("SH20", from_comment={"said": "what if my shadow walked away", "by": by}); assert LAD.own_text(r, "https://youtu.be/L").endswith("\n\nThis one came from a comment" + (" " + says if says else "") + ". Thank you!")

@pytest.mark.parametrize("cell", ["", "Bo", ["Bo"], 7])
def test_b20_a_story_from_no_comment_thanks_nobody(named, cell): _q, r = _asked_story("SH20", from_comment=cell); assert "Thank you" not in LAD.own_text(r)


# ------------------------------------------------------------------ the desk, 24 Dec 2026: a hit's follow-up stands beside the film of the day
@pytest.fixture
def day(setting):
    """A month of 12, every Short a story; film(id, hours ago) = one that was made."""
    for k, v in (("SHORTS_BESIDE_LONG", "31"), ("STORY_ON", "TRUE"), ("SHORTS_PER_MONTH", "12"), ("PUSH_ON", "FALSE"), ("HIT_DAILY_ON", "TRUE"), ("LAST_MONTH_CAP", "13250"), ("JUDGE_FROM", z(NOW - 15 * D))): setting(k, v)
    def film(sid, hours, **kw): t = z(NOW - hours * H); core.store().append("Specials", [dict({"ts": t, "made": t, "id": sid, "kind": "short", "slate": f"story:{sid.lower()}", "status": "POSTED", "yt_id": "y" + sid, "premise": sid, "title": sid}, **kw)])
    film("SHWIN", 80); core.store().append(LAD.QUEUE, [{"ts": z(NOW - 2 * H), "video_key": "SHWIN", "status": "ORDERED", "plan": "1 follow-up Short", "premise": "SHWIN"}]); return film

def test_beside_the_follow_up_is_made_on_the_day_that_has_its_film_and_one_a_day(day, monkeypatch):
    monkeypatch.setattr(SH, "planned_today", lambda now=None: False); day("SHDAY", 5)
    assert not SH.cadence(NOW)[0] and SH.cadence(NOW, ahead=True)[0] and SH.extra_due(NOW)["video_key"] == "SHWIN" and SH.hit_ahead(NOW)      # it was tomorrow's
    day("SHF", 1, follow_of="SHWIN"); assert SH.extra_due(NOW) is None and not SH.hit_ahead(NOW)      # never a second one that day

def test_beside_a_follow_up_is_not_the_film_of_its_day(day, setting):
    setting("STORY_FILMS_AHEAD", "0"); day("SHF", 5, follow_of="SHWIN"); assert "a day" not in SH.cadence(NOW)[1]      # what holds the next one is the even pace of the month, not the day
    day("SHDAY", 5); assert "at most 1 a day" in SH.cadence(NOW)[1]

@pytest.mark.parametrize("sid, other, hours, near, later", [("SHF", "SHDAY", 4, True, False), ("SHF", "SHDAY", 5, False, False), ("SHDAY", "SHF", 5, False, False), ("SHF", "BRKF", 5, True, True), ("SHDAY", "SHDAY2", 5, True, True)])
def test_beside_the_two_go_public_five_hours_apart_and_each_kind_a_day(day, setting, sid, other, hours, near, later):
    setting("PUBLIC_GAP_H", "20")
    for s in (sid, other): day(s, 9, status="UPLOAD_WAITING", yt_id="", **({"follow_of": "SHWIN"} if s.endswith("F") else {}))
    REL._save(other, "youtube", NOW, state=REL.DONE, native_id="y" + other); core.store().append(LAD.TAB, [{"id": other, "yt_id": "y" + other, "state": "POSTED", "posted": z(NOW - hours * H)}])
    assert REL._near(sid, NOW) is near and REL._same_day(sid, NOW) is later

def test_beside_its_posting_hour_is_the_next_one_five_hours_away(day, setting):
    from whatifs import storyrun as STR
    setting("PUBLIC_GAP_H", "20"); setting("STORY_SLOTS_ET", "9,13,18"); day("SHF", 9, follow_of="SHWIN", yt_id=""); core.store().append(LAD.TAB, [{"id": "SHDAY", "yt_id": "ySHDAY", "state": "POSTED", "posted": z(NOW - H)}])
    ny = lambda d, h: dt.datetime(2027, 1, d, h + 5, tzinfo=dt.timezone.utc); assert STR.slot(NOW, hit=True) == ny(20, 13) and STR.slot(NOW) == ny(21, 9)

def test_beside_never_a_fourth_film_in_one_india_day(day, setting, monkeypatch):
    """Made: one film of the day and one follow-up. Public: 20 hours between two films of the day still leave room for two of them in one India day. Since 2 Jan 2027 three may go out on one day (SHORTS_DAY_MOST): with two follow-ups between them it would be four."""
    monkeypatch.setattr(SH, "planned_today", lambda now=None: False); day("SHDAY", 5); day("SHF", 1, follow_of="SHWIN"); assert not SH.cadence(NOW)[0] and SH.extra_due(NOW) is None and not SH.hit_ahead(NOW)
    setting("PUBLIC_GAP_H", "20"); day("SHNEW", 2, status="UPLOAD_WAITING", yt_id=""); day("SHF2", 1, follow_of="SHWIN")
    for sid, hours in (("SHDAY", 17), ("SHF2", 11), ("SHF", 5)): core.store().append(LAD.TAB, [{"id": sid, "yt_id": "y" + sid, "state": "POSTED", "posted": z(NOW - hours * H)}])      # 00:30, 06:30 and 12:30 in India
    assert not REL._near("SHNEW", NOW + 6 * H) and REL._same_day("SHNEW", NOW + 6 * H) and not REL._same_day("SHNEW", NOW + 7 * H)      # 23:30, and half past midnight

@pytest.mark.parametrize("extra", [True, False])
def test_beside_ten_days_of_a_hit_walked_have_a_film_of_the_day_and_a_follow_up_and_never_a_third(day, monkeypatch, extra):
    """Every three hours what storyrun asks: an extra follow-up, a planned Short that is due, or one that comes early for the hit; made at once. extra = the money has room for extra ones too."""
    from collections import Counter
    from whatifs import governor as G, makeup as MU, push as PU
    monkeypatch.setattr(PU, "on", lambda now=None: extra); monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (extra, "planted")); monkeypatch.setattr(SH, "room_for_one", lambda now=None: True); monkeypatch.setattr(MU, "_paid_for", lambda now: 40)
    india = lambda t: (t + 5.5 * H).date(); own, hits = Counter(), Counter()
    for k in range(80):
        t = NOW + 3 * k * H; q = SH.extra_due(t); order = bool(q)
        if not q and not SH.cadence(t)[0] and not SH.hit_ahead(t): continue
        q = q or SH.planned_follow(t); sid = f"{'BRK' if order else 'SH'}{k:03d}"; (hits if q else own)[india(t)] += 1
        core.store().append("Specials", [dict({"ts": z(t), "made": z(t), "id": sid, "kind": "short", "slate": f"story:{k}", "status": "POSTED", "yt_id": "y" + sid, "premise": sid, "title": sid}, **({"follow_of": q["video_key"]} if q else {}))])
        if q: LAD.order_done(q["video_key"], sid, t)
    whole = [india(NOW) + k * D for k in range(1, 10)]; assert set(own.values()) == {1} == set(hits.values()), (own, hits)
    assert [own[d] for d in whole] == [1] * 9 and [hits[d] for d in whole[:6]] == [1] * 6, (own, hits)
