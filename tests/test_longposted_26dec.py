"""The steps after a long story film is posted, and his screens (26 Dec 2026): rows 35-44, 57, 65-74 and 14 of the old-world list. Fake mode, no keys, no network."""
import datetime as dt, json

import pytest

from whatifs import core, dash, hdgate as HG, joinfilm as JF, ladder as LAD, notify as NT, owner_view as OV, publicdoor as DOOR, publish as PUB, release as REL, seo as SEO, shorts2 as SH, shortslab as SL, shown as SHOWN, storyshort as ST
from whatifs.org import strategy as STR

NOW = core.now_utc().replace(microsecond=0)
H = lambda h: dt.timedelta(hours=h)


def add(sid, kind="short", ago=2, **kw):
    r = {"id": sid, "kind": kind, "ts": core.iso(NOW - H(ago)), "made": core.iso(NOW - H(ago)), "title": f"What if {sid}", "status": "POSTED", "yt_id": f"yt{sid}", **kw}
    core.store().append("Specials", [r]); return r


def long(sid="SF1", ago=2, **kw): return add(sid, "setfilm", ago, format="comic", **kw)


def scene(sid, film="SF1", part="1", **kw): return add(sid, turns=f"story_scene_of={film};story_scene={part}", **kw)


def spec(sid): return next(r for r in core.store().rows("Specials") if r["id"] == sid)


def cards(prefix): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(prefix)]


@pytest.fixture
def said(monkeypatch):
    got = []; monkeypatch.setattr(PUB, "yt_comment", lambda v, t: got.append((v, t)) or f"c{len(got)}"); return got


def test_the_scene_mark_is_read_from_turns_and_a_plain_short_has_none():
    assert SHOWN.scene_mark({"turns": "story_scene_of=SF1;story_scene=3"}) == ("SF1", "3")
    assert SHOWN.scene_mark({"turns": "what=x"}) == ("", "") and SHOWN.scene_mark({}) == ("", "")


def test_a_public_long_film_gets_one_first_comment_from_its_row_or_its_title(said, setting):
    setting("PAUSED", "FALSE"); setting("SHORT_OWN_COMMENT_ON", "TRUE"); long("SF1"); long("SF2", ago=80); long("SF3", first_comment="x")      # SF2 is old; a row's own words come from the dict the reader hands on
    assert LAD.own_comment(NOW) == 2 and {v for v, _t in said} == {"ytSF1", "ytSF3"}
    assert dict(said)["ytSF1"] == '"What if SF1": what would you have done first?'
    assert LAD.own_comment(NOW) == 0 and len(said) == 2
    assert LAD._long_question({"first_comment": "Would you tell her?", "title": "t"}) == "Would you tell her?"


def test_a_long_film_the_gate_still_holds_private_is_not_public():
    long("SF1"); core.store().append(HG.TAB, [{"vid": "ytSF1", "state": HG.WAITING}])
    assert SHOWN.long_films(NOW) == []


def test_every_public_long_film_joins_one_playlist_once_and_a_refusal_is_asked_three_times_at_most(monkeypatch, setting):
    setting("PAUSED", "FALSE"); long("SF1"); got = []; take = [False]
    monkeypatch.setattr(PUB, "yt_playlist", lambda v, name, about="": got.append((v, name)) or take[0])
    for d in (0, 0.5, 1.1, 2.2, 3.3, 4.4): SEO.long_list(NOW + H(24 * d))
    assert len(got) == 3 and {n for _v, n in got} == {SEO.LONG_LIST[0]}
    long("SF2"); take[0] = True; SEO.long_list(NOW); SEO.long_list(NOW + H(1))
    assert [v for v, _n in got[3:]] == ["ytSF2"]


def test_the_gate_tick_sends_one_end_screen_card_a_long_film_and_closes_it_in_a_week(setting, monkeypatch):
    setting("PAUSED", "FALSE"); setting("TWO_SCREENS_ON", "TRUE"); long("SF1")
    monkeypatch.setattr(PUB, "yt_read", lambda v: {"privacy": "public"}); monkeypatch.setattr(PUB, "yt_playlist", lambda *a, **k: True)
    HG.tick(NOW); HG.tick(NOW + H(1))
    c, = cards("end_screen|"); assert c["dedupe_key"] == "end_screen|SF1" and "https://studio.youtube.com/video/ytSF1/edit" in c["text"] and "end screen" in c["text"] and all(x in c["text"] for x in ("best for viewer", "our playlist", "Subscribe")) and cards("linkpack|film|") == []
    assert core.parse_iso(c["expires_at"]) - core.parse_iso(c["created"]) == dt.timedelta(days=7) and NT.optional(c)


def test_a_scene_short_names_its_own_long_film_and_a_story_short_the_newest(said, setting):
    setting("PAUSED", "FALSE"); long("SF1", ago=30); long("SF2", ago=10)
    scene("SC1"); add("ST1", slate="story:a"); add("PL1")
    url = {p["key"]: (p["url"], p["how"]) for p in SL.pairs(NOW)}
    assert url["SC1"] == ("https://youtu.be/ytSF1", "made from it") and url["ST1"] == ("https://youtu.be/ytSF2", "newest")
    assert url["PL1"] == ("", "newest") and "SF1" not in url      # a Short of another kind as before; a long film is no Short
    st = core.store()
    assert LAD._long_link({"id": "SC1"}, st, NOW) == ("https://youtu.be/ytSF1", "Full story: ")
    assert LAD._long_link({"id": "ST1", "hook": "story"}, st, NOW) == ("https://youtu.be/ytSF2", "A long one: ")
    assert LAD._long_link({"id": "PL1", "hook": "pov"}, st, NOW) == ("", "")


def test_without_long_films_a_shorts_pairs_and_link_are_as_before():
    add("ST1", slate="story:a")
    assert [(p["key"], p["url"]) for p in SL.pairs(NOW)] == [("ST1", "")] and LAD._long_link({"id": "ST1", "hook": "story"}, core.store(), NOW) == ("", "")


def refused(sid, state):
    core.store().append(REL.TAB, [{"ts": core.iso(NOW), "id": sid, "platform": "youtube", "state": state, "tries": 3, "note": "try 3: refused"}])


def test_a_refused_scene_short_goes_the_way_of_his_phone(setting, monkeypatch):
    """A channel is marked, as after Setup: with none marked nothing is handed to his phone (JOB K30 G2, a meant wait)."""
    setting("YT_CHANNEL_MARK", "x" * 16)
    setting("PAUSED", "FALSE"); setting("POST_BY_HAND_ON", "TRUE")
    long("SF1", ago=48); monkeypatch.setattr(PUB, "yt_status", lambda v: "public")      # 29 Dec 2026: a Short's card waits for its long film, public since a day
    scene("SC1", status="UPLOAD_FAILED", yt_id="", file="drive:abc", ago=30); add("PL1", status="UPLOAD_FAILED", yt_id="", file="drive:def", ago=30)
    for s in ("SC1", "PL1"): DOOR.record(s, "pass", {}, "d1"); refused(s, REL.FAILED)
    assert REL.by_phone(NOW) == 1 and spec("SC1")["status"] == SH.HAND_WAITS and spec("PL1")["status"] == "UPLOAD_FAILED"
    assert REL.records("SC1")[0]["state"] == REL.SKIPPED
    assert SH.hand_cards(NOW) == 1; c, = cards("special|SC1"); assert c["kind"] == "post_film" and "abc" in c["text"]
    REL.settle(NOW); assert spec("SC1")["status"] == SH.HAND_WAITS      # nothing sends it or gives it up while it waits for the person


def test_a_held_long_film_gets_the_card_and_is_found_on_the_channel(monkeypatch, setting):
    """A channel is marked, as after Setup: with none marked nothing is handed to his phone (JOB K30 G2, a meant wait)."""
    setting("YT_CHANNEL_MARK", "x" * 16)
    setting("PAUSED", "FALSE"); setting("POST_BY_HAND_ON", "TRUE")
    long("SF1", status="HELD", yt_id="", file="drive:abc", cover="drive:cov", premise="A boy wakes up tall."); long("SF2", status="HELD", yt_id="", file="drive:x")
    DOOR.record("SF1", "pass", {}, "d1"); up = {}
    monkeypatch.setattr(PUB, "on_channel", lambda title, since=None: up.get(title, "")); monkeypatch.setattr(PUB, "yt_status", lambda v: "public")
    assert REL.by_phone(NOW) == 1 and REL.by_phone(NOW) == 0      # SF2 has no pass of the judge
    c, = cards("special|SF1"); t = c["text"]
    assert c["kind"] == "post_film" and all(x in t for x in ("abc/view", "cov/view", "\nWhat if SF1\n", "\nDescription: ", "Not for kids, AI: ", ", Public, ", "Tap Done"))
    up["What if SF1"] = "ytNEW"; REL.by_phone(NOW + H(1))
    assert (spec("SF1")["status"], spec("SF1")["yt_id"]) == ("POSTED", "ytNEW") and cards("special|SF1")[0]["status"] != "OPEN"


def test_the_way_of_his_phone_is_shut_with_its_switch(setting):
    setting("PAUSED", "FALSE"); setting("POST_BY_HAND_ON", "FALSE"); long("SF1", status="HELD", yt_id="", file="drive:abc"); DOOR.record("SF1", "pass", {}, "d1")
    assert REL.by_phone(NOW) == 0 and spec("SF1")["status"] == "HELD"


def test_facebook_gets_the_reels_own_cover_once(monkeypatch, setting, tmp_path):
    setting("SHORT_THUMB_ON", "TRUE"); pic = tmp_path / "c.jpg"; pic.write_bytes(b"x")
    assert PUB.fb_reel_cover("F9", str(pic)) is True and PUB._fake_get("facebook", "F9")["cover"] == "c.jpg"
    monkeypatch.setattr(DOOR, "ask", lambda *a, **k: ""); monkeypatch.setattr(PUB, "fb_read", lambda v: {}); got = []
    monkeypatch.setattr(PUB, "fb_reel_cover", lambda v, p: got.append((v, p)) or True)
    tx = {"facebook": {"description": "d"}}; send = lambda rec: REL._facebook({"id": "SH1"}, "f.mp4", "a" * 64, str(pic), tx, rec, NOW)[3]
    rc = send({"native_id": "F1"}); assert rc["cover"][0] == REL.SENT and got == [("F1", str(pic))]
    send({"native_id": "F1", "receipts": rc}); assert len(got) == 1


def test_a_scene_short_is_one_of_our_story_films_and_its_long_film_is_not():
    assert SHOWN.story_film({"slate": "story:a"}) and SHOWN.story_film({"turns": "story_scene_of=SF1;story_scene=1"})
    assert not SHOWN.story_film({"kind": "setfilm"}) and not SHOWN.story_film({"slate": ""})


def test_the_copy_guard_sees_a_second_copy_of_a_scene_short(monkeypatch, setting):
    setting("SHOWN_LOOK_ON", "TRUE"); setting("POST_BY_HAND_ON", "TRUE"); r = scene("SC1", script="One line.", file="drive:a")
    monkeypatch.setattr(PUB, "unheld_new", lambda since=None: [("ytCOPY", SH._hand_title(r), NOW)])
    assert SHOWN.copies(NOW) == 1 and cards("film_changed|ytCOPY|copy")


def test_the_dashboard_shows_posted_long_films_first(setting):
    long("SF1", ago=30, views_7d="120"); add("SH1", ago=1)
    top = dash._released_long(NOW)[0]; assert (top["id"], top["kind"], top["views"]) == ("SF1", "long", 120)
    assert [x["id"] for x in dash._videos()["recent"]] == ["SF1", "SH1"]


def test_a_long_film_waiting_to_be_sent_is_next():
    long("SF1", status=DOOR.NO_VERDICT, yt_id="")
    assert dash._videos()["next"]["title"] == "What if SF1"


def test_set_films_count_as_long_films_and_the_old_ladder_rests_with_comic_on(setting):
    long("SF1"); add("SH1")
    assert STR.uploads(NOW) == (1, 1)
    setting("SHORTS_TRACK_ON", "TRUE"); setting("LADDER_ON", "TRUE"); setting("COMIC_ON", "TRUE"); ok, why, row = LAD.gate(); assert ok and row is None and "rests" in why
    setting("COMIC_ON", "FALSE"); assert "rests" not in LAD.gate()[1]


def test_a_long_film_with_few_views_holds_no_reel_back(monkeypatch, setting):
    setting("STORY_ON", "TRUE"); monkeypatch.setattr(SHOWN, "on", lambda: True)
    monkeypatch.setattr(SHOWN, "films", lambda now: [("SF1", "ytSF1", NOW - H(1), "long")]); assert SHOWN.may_follow(NOW) == (True, "")
    monkeypatch.setattr(SHOWN, "films", lambda now: [("SH1", "ytSH1", NOW - H(1), "short"), ("SF1", "ytSF1", NOW, "long")]); assert not SHOWN.may_follow(NOW)[0]


def test_two_long_films_are_not_opened_on_one_day(monkeypatch):
    long("SF1", ago=0); monkeypatch.setattr(DOOR, "film_of", lambda v: ("SF2", "setfilm")); monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "pass")); monkeypatch.setattr(PUB, "yt_read", lambda v: {})
    assert HG.go_public("ytSF2", NOW) == (False, "held: another long film went public today: one a day")
    assert HG.go_public("ytSF2", NOW + H(48)) == (False, "not read")      # another day: the gate goes on as ever


def test_a_scene_short_is_not_joined_into_a_film_again():
    for r in (scene("SC1", file="drive:a"), add("ST1", file="drive:b")):
        core.store().append(ST.TAB, [{"kind": "story", "id": r["id"], "short_id": r["id"], "title": r["title"]}]); DOOR.record(r["id"], "pass", {}, "d")
    assert [r["id"] for r in JF.finished()] == ["ST1"]


def test_his_view_and_the_weeks_mail_count_the_long_films_name_the_best_and_say_the_plan(setting):
    for k, v in (("STORY_ON", "TRUE"), ("COMIC_ON", "TRUE"), ("SHORTS_TRACK_ON", "TRUE")): setting(k, v)
    long("SF1", ago=0, views_7d="40"); long("SF2", ago=0, views_7d="900")
    plan = OV.strategy()["plan"]; assert "Long films this month: 2 public; best: 'What if SF2', 900 views." in plan and OV.plan_line() in plan
    setting("COMIC_FILMS_MONTH", "9"); setting("COMIC_WEEK_THEN", "7")      # no count of the plan is typed: each is read from its cell
    assert "up to 9 long films" in OV.plan_line() and "7 a week after three in a row" in OV.plan_line()


def test_his_film_idea_is_one_waiting_row_first_in_the_queue_and_never_twice():
    core.store().append(ST.TAB, [{"ts": core.iso(NOW - H(300)), "kind": "comicidea", "id": "CIold", "title": "older", "json": json.dumps({"state": "waiting"})}])
    msg = {"text": "A girl finds a door\nin her own shadow.", "card": "filmidea"}
    assert dash._input(msg, "a1") == (True, "Saved: your film idea is first in the queue.")
    rows = sorted(ST.rows("comicidea"), key=lambda r: str(r["ts"])); mine = json.loads(rows[0]["json"])
    assert rows[0]["title"] == "A girl finds a door in her own shadow." and (mine["state"], mine["source"], mine["pitch"]) == ("waiting", "owner", rows[0]["title"])
    assert dash._input(msg, "a2")[0] and len(ST.rows("comicidea")) == 2


def test_the_page_has_the_field_and_sends_it_the_way_it_sends_his_words():
    page = open("mission_control/mission_control.html", encoding="utf-8").read()
    assert 'id="ideaBox"' in page and '"filmidea"' in page and "My film idea" in page


def test_a_long_film_that_only_waits_stays_on_its_road_and_its_card_goes_out_after_three_days(monkeypatch, setting):
    """A channel is marked, as after Setup: with none marked nothing is handed to his phone (JOB K30 G2, a meant wait)."""
    setting("YT_CHANNEL_MARK", "x" * 16)
    setting("PAUSED", "FALSE"); setting("POST_BY_HAND_ON", "TRUE"); long("SF1", status=DOOR.NO_VERDICT, yt_id="", file="drive:abc"); DOOR.record("SF1", "pass", {}, "d1")
    monkeypatch.setattr(PUB, "on_channel", lambda title, since=None: "")
    assert REL.by_phone(core.now_utc()) == 0 and spec("SF1")["status"] == DOOR.NO_VERDICT      # it is only waiting for its job
    assert REL.by_phone(core.now_utc() + H(25)) == 0 and spec("SF1")["status"] == DOOR.NO_VERDICT      # K53: only late, so no card takes it after a day
    assert REL.by_phone(core.now_utc() + H(73)) == 1 and spec("SF1")["status"] == DOOR.NO_VERDICT and len(cards("special|SF1")) == 1      # K53: the card goes out beside its road
