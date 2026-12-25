"""Row B8 (24 Dec 2026): SHOWN TO NOBODY, found the same day. Two hours after a film went public one ordered list is asked of YouTube's own answer and stops at the first no; what the pipeline may mend it mends, a
cause that needs him is ONE card with its step, a film that is merely not shown yet is none. And the first three films of a new channel wait for each other. Offline."""
import datetime as dt, json
import pytest

from whatifs import core, launch as LA, manage as MG, publicdoor as DOOR, publish as PUB, release as REL, shown as SHOWN
from tests.test_v12_release import _count, _row, _shipped_cells, _short

BEGAN = dt.datetime(2026, 12, 24, 1, tzinfo=dt.timezone.utc); H = dt.timedelta(hours=1); T0 = BEGAN + 24 * H


@pytest.fixture(autouse=True)
def channel(monkeypatch, setting):
    """A new channel that began on 24 December, the story road on; `films` = what YouTube says of each film over its plain answer, `asks` = how often it was asked."""
    for k, v in (("JUDGE_FROM", core.iso(BEGAN)), ("STORY_ON", "TRUE"), ("SHOWN_LOOKED", "{}"), ("PAUSED", "FALSE"), ("UPLOAD_LOCK", "off"), ("QUIET_HOURS_IST", "00:00-00:00")): setting(k, v)      # without his quiet hours: by night a card would wait and these tests would be red
    PUB.FAKE_FAULTS.clear(); PUB.FAKE_FAULTS["youtube"] = {"video": {}}; real = SHOWN._ask; asks = []
    monkeypatch.setattr(SHOWN, "_ask", lambda ids: asks.append(list(ids)) or real(ids)); yield PUB.FAKE_FAULTS["youtube"]["video"], asks; PUB.FAKE_FAULTS.clear()

def film(sid, at=T0, views=0, title="", privacy="public", **said):
    """One film of ours, up since `at`, and what YouTube shows of it."""
    vid = f"yt{sid}"; title = title or f"The film {sid}"; st = core.store()
    st.append("Specials", [{"id": sid, "kind": "short", "ts": core.iso(at), "made": core.iso(at), "title": title, "yt_id": vid, "status": "POSTED"}])
    st.append("Ladder", [{"id": sid, "topic": sid, "yt_id": vid, "posted": core.iso(at), "state": "POSTED"}])
    PUB._fake_put("youtube", vid, sent={"snippet": {"title": title}, "status": {"privacyStatus": privacy}}, fixed={}); says(vid, views, **said); return vid

def says(vid, views, **said): PUB.FAKE_FAULTS["youtube"]["video"][vid] = {"statistics": {"viewCount": str(views)}, **said}      # no commentCount: as YouTube answers when they are off
def cards(kind=None): return [r for r in core.store().rows("Owner_Actions") if r.get("status") == "OPEN" and (kind is None or r.get("kind") == kind)]
def state(vid): return json.loads(core.S("SHOWN_LOOKED"))["films"].get(vid, {})


# ------------------------------------------------------------------ the clock: two hours after, at whatever tick comes, and few calls
def test_the_first_look_comes_two_hours_after_a_film_went_public_whenever_the_tick_comes(channel):
    _v, asks = channel; vid = film("SHA", views=40); assert SHOWN.look(T0 + 1.9 * H) == 0 and asks == []
    assert SHOWN.look(T0 + 6 * H) == 1 and asks == [[vid]] and state(vid)["say"] == "shown" and state(vid)["views"] == 40
    for h in range(7, 60): SHOWN.look(T0 + h * H)
    assert len(asks) == 1 and cards() == []                                                 # a film that is shown is not asked for again

def test_a_film_that_is_merely_not_shown_yet_is_no_card_and_costs_under_ten_calls_a_day(channel):
    _v, asks = channel; vid = film("SHA", views=3); film("SHB", at=T0 + 4 * H, views=0)
    for q in range(8, 4 * 24): SHOWN.look(T0 + q / 4 * H)                                   # a tick every quarter of an hour
    assert cards() == [] and state(vid) == dict(state(vid), say="waits", views=3)
    a_day = json.loads(core.S("SHOWN_LOOKED")); assert 3 <= len(asks) <= 6 and a_day["units"] < 10

def test_films_of_the_old_channel_are_never_asked_for_and_without_a_beginning_nothing_is(channel, setting):
    _v, asks = channel; film("SHOLD", at=BEGAN - 5 * H); assert SHOWN.look(BEGAN + H) == 0 and asks == []
    film("SHA"); setting("JUDGE_FROM", ""); assert SHOWN.look(T0 + 3 * H) == 0 and asks == []

def test_an_answer_youtube_did_not_give_changes_nothing_and_is_asked_again_an_hour_later(channel, monkeypatch):
    vid = film("SHA", privacy="private"); n = []; good = SHOWN._ask; monkeypatch.setattr(SHOWN, "_ask", lambda ids: n.append(1)); SHOWN.look(T0 + 3 * H); SHOWN.look(T0 + 3.5 * H)
    assert len(n) == 1 and cards() == [] and state(vid) == {}; monkeypatch.setattr(SHOWN, "_ask", good); SHOWN.look(T0 + 4 * H); assert state(vid)


# ------------------------------------------------------------------ the list, in its order
def test_1_a_film_that_stayed_private_is_opened_by_the_pipeline_when_its_door_says_yes(channel, monkeypatch):
    vid = film("SHA", privacy="private"); monkeypatch.setattr(DOOR, "may_go_public", lambda fid, *a, **k: (fid == "SHA", "")); SHOWN.look(T0 + 3 * H)
    assert PUB.yt_read(vid)["privacy"] == "public" and cards() == [] and state(vid)["say"] == "opened"; says(vid, 60); SHOWN.look(T0 + 9 * H); assert state(vid)["say"] == "shown"

def test_1_never_opened_against_the_judge_or_in_a_pause_and_he_gets_one_card(channel, setting):
    vid = film("SHA", privacy="private"); setting("PAUSED", "TRUE"); SHOWN.look(T0 + 3 * H); assert cards() == [] and PUB.yt_read(vid)["privacy"] == "private"
    setting("PAUSED", "FALSE"); SHOWN.look(T0 + 9 * H); SHOWN.look(T0 + 15 * H); c, = cards(); assert PUB.yt_read(vid)["privacy"] == "private"      # no pass of the film judge: the door says no
    assert "The film SHA" in c["text"] and "not public" in c["text"] and f"studio.youtube.com/video/{vid}/edit" in c["text"]
    PUB.yt_set_privacy(vid, "public"); says(vid, 25); SHOWN.look(T0 + 21 * H); assert cards() == [] and state(vid)["say"] == "shown"      # he did it: the card leaves by itself

def test_1_a_film_with_viewers_that_is_private_now_was_taken_down_by_somebody_and_stays_down(channel, monkeypatch):
    vid = film("SHA", privacy="private", views=80); monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "")); SHOWN.look(T0 + 3 * H)
    assert PUB.yt_read(vid)["privacy"] == "private" and [c["dedupe_key"] for c in cards()] == [f"film_changed|{vid}|private"]
    from whatifs.org import risk as RISK
    core.store().append("Monitor48", [{"yt_id": vid, "v24": "80"}]); core.set_setting("OWN_FILMS_FIRST", core.iso(BEGAN)); RISK.run(T0 + 12 * H, only=("platform_flag",)); assert len(cards()) == 1      # the daily look tells the same thing: one card

def test_1_a_film_with_an_hour_of_its_own_or_one_that_waits_for_hd_is_left_alone(channel):
    vid = film("SHA", privacy="private", status={"privacyStatus": "private", "uploadStatus": "processed", "publishAt": core.iso(T0 + 30 * H)}); SHOWN.look(T0 + 3 * H); assert cards() == [] and state(vid)["say"] == "timed"
    two = film("SHB", privacy="private"); core.store().append("HD_Wait", [{"vid": two, "kind": "short", "uploaded": core.iso(T0), "cap_min": 600, "state": "WAITING"}]); SHOWN.look(T0 + 9 * H); assert cards() == [] and PUB.yt_read(two)["privacy"] == "private"

def test_2_a_film_still_in_processing_is_told_only_after_half_a_day(channel):
    vid = film("SHA", status={"privacyStatus": "public", "uploadStatus": "uploaded"}); SHOWN.look(T0 + 3 * H); assert cards() == [] and state(vid)["say"] == "processing"
    SHOWN.look(T0 + 13 * H); SHOWN.look(T0 + 19 * H); c, = cards(); assert "processing" in c["text"]
    says(vid, 30); SHOWN.look(T0 + 25 * H); assert cards() == []

@pytest.mark.parametrize("said,key,word", [
    ({"contentDetails": {"duration": "PT50S", "contentRating": {"ytRating": "ytAgeRestricted"}}}, "film_changed|ytSHA|limited", "adults"),
    ({"contentDetails": {"duration": "PT50S", "regionRestriction": {"blocked": ["US", "IN", "GB"]}}}, "film_changed|ytSHA|limited", "3 countries"),
    ({"contentDetails": {"duration": "PT50S", "regionRestriction": {"allowed": ["DE"]}}}, "film_changed|ytSHA|limited", "only in 1 country"),
    ({"status": {"privacyStatus": "public", "uploadStatus": "processed", "madeForKids": True}}, "kids|ytSHA", "made for kids"),
    ({"contentDetails": {"duration": "PT3M20S"}}, "short_shape|ytSHA", "200 seconds"),
    ({"fileDetails": {"videoStreams": [{"widthPixels": 1920, "heightPixels": 1080}]}}, "short_shape|ytSHA", "not upright")])
def test_3_and_4_what_limits_a_film_is_one_card_with_its_step_also_when_some_saw_it(channel, said, key, word):
    film("SHA", views=50, **said)
    for h in (3, 9, 15): SHOWN.look(T0 + h * H)
    c, = cards(); assert c["dedupe_key"] == key and word in c["text"] and "studio.youtube.com" in c["text"], c["text"]
    core.store().update("Owner_Actions", "id", c["id"], {"status": "ANSWERED"}); SHOWN.look(T0 + 21 * H); assert cards() == []      # seen is seen

def test_a_drawn_film_that_says_yes_to_the_ai_question_is_one_card_and_nothing_is_written_to_it(channel, monkeypatch):
    """Row L52: also one a person put up whole; an old realistic film says yes rightly."""
    from whatifs import storyshort as ST
    yes = {"status": {"privacyStatus": "public", "uploadStatus": "processed", "containsSyntheticMedia": True}}; monkeypatch.setattr(PUB, "yt_set_label", lambda *a, **k: pytest.fail("a public film is not touched"))
    film("SHA", views=50, **yes); film("SHOLD", views=50, **yes); core.store().update("Specials", "id", "SHA", {"slate": ST.MARK + "x"})
    for h in (3, 9): SHOWN.look(T0 + h * H)
    c, = cards(); assert c["dedupe_key"] == "film_changed|ytSHA|answer" and "AI" in c["text"] and "studio.youtube.com/video/ytSHA/edit" in c["text"]
    says("ytSHA", 60); SHOWN.look(T0 + 15 * H); assert cards() == [] and state("ytSHA")["say"] == "shown"

def test_comments_that_are_off_are_one_card_and_only_youtubes_plain_word_counts(channel, monkeypatch):
    off = {"ytSHA": True, "ytSHB": None, "ytSHC": False}; monkeypatch.setattr(PUB, "yt_comments_off", lambda vid: off[vid])
    film("SHA", views=50); film("SHB", views=50); film("SHC", views=50); SHOWN.look(T0 + 3 * H); SHOWN.look(T0 + 9 * H)
    c, = cards(); assert c["dedupe_key"] == "film_changed|ytSHA|comments" and "comments are off" in c["text"]; off["ytSHA"] = False; SHOWN.look(T0 + 15 * H); assert cards() == []

def test_a_film_whose_comments_youtube_counts_is_not_asked_for_them(channel, monkeypatch):
    monkeypatch.setattr(PUB, "yt_comments_off", lambda vid: pytest.fail("asked")); film("SHA", views=50, statistics={"viewCount": "50", "commentCount": "0"}); SHOWN.look(T0 + 3 * H); assert state("ytSHA")["say"] == "shown"

@pytest.mark.parametrize("code,reason,said", [(403, "commentsDisabled", True), (403, "quotaExceeded", None), (500, "", None), (200, "", False)])
def test_whether_comments_are_off_is_youtubes_own_reason(monkeypatch, code, reason, said):
    import types; monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {})
    monkeypatch.setattr(PUB.requests, "get", lambda *a, **k: types.SimpleNamespace(status_code=code, text="", json=lambda: {"error": {"errors": [{"reason": reason}]}})); assert PUB.yt_comments_off("v") is said

def test_the_first_no_is_the_one_he_reads(channel):
    film("SHA", privacy="private", contentDetails={"duration": "PT4M", "regionRestriction": {"blocked": ["US"]}}); SHOWN.look(T0 + 3 * H); c, = cards(); assert "not public" in c["text"] and "countr" not in c["text"]

def test_a_film_youtube_refused_goes_to_the_watch_book_at_once_and_closes_the_uploads(channel, monkeypatch):
    from whatifs.org import risk as RISK
    vid = film("SHA", status={"privacyStatus": "public", "uploadStatus": "rejected", "rejectionReason": "duplicate"}); monkeypatch.setattr(RISK, "_video_states", lambda ids: {i: {"upload": "rejected", "reason": "duplicate", "privacy": "public"} for i in ids})
    SHOWN.look(T0 + 3 * H); assert core.S("UPLOAD_LOCK") == "on" and [c["dedupe_key"] for c in cards()] == [f"risk_lock|{vid}"]

def test_the_only_film_of_a_channel_that_vanished_is_told_too(channel, monkeypatch):
    vid = film("SHA"); monkeypatch.setattr(SHOWN, "_ask", lambda ids: {}); SHOWN.look(T0 + 3 * H); c, = cards(); assert c["dedupe_key"] == f"film_changed|{vid}|gone" and "gone" in c["text"]

def test_5_the_same_film_or_title_twice_on_this_channel(channel):
    one, two = film("SHA", views=900), film("SHB", at=T0 + 21 * H, views=2); st = core.store()
    st.append(PUB.LEDGER, [{"yt_id": one, "kind": "short", "file_sha": "f1", "public_at": core.iso(T0)}, {"yt_id": two, "kind": "short", "file_sha": "f1", "public_at": core.iso(T0 + 21 * H)}])
    SHOWN.look(T0 + 24 * H); c, = cards(); assert c["dedupe_key"] == f"film_changed|{two}|twice" and f"youtu.be/{one}" in c["text"] and "delete" in c["text"]

def test_5_a_copy_put_up_by_hand_that_no_record_holds_is_found_by_its_title_and_asked_for_once(channel, monkeypatch):
    n = []; real = PUB.uploads; monkeypatch.setattr(PUB, "uploads", lambda: n.append(1) or real()); PUB._fake_put("youtube", "byhand", sent={"snippet": {"title": "The film SHA"}, "status": {"privacyStatus": "public"}}, at=core.iso(T0))
    film("SHA", views=1); SHOWN.look(T0 + 3 * H); SHOWN.look(T0 + 9 * H); c, = cards(); assert "youtu.be/byhand" in c["text"] and len(n) == 1
    PUB._fake_put("youtube", "byhand", fixed={"privacy": "private"}); SHOWN.look(T0 + 15 * H); assert cards() == [] and len(n) == 1      # the copy is gone: the card leaves by itself

def test_the_question_asked_of_youtube_is_one_call_and_a_foreign_film_does_not_blind_it(monkeypatch):
    monkeypatch.undo(); urls = []; monkeypatch.setattr(core, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {})
    class A:
        def __init__(self, code): self.status_code, self.text = code, "x"
        def json(self): return {"items": [{"id": "v1", "status": {"privacyStatus": "public"}}]}
    codes = [200]; monkeypatch.setattr(PUB.requests, "get", lambda url, params=None, **k: urls.append((url, params)) or A(codes[min(len(urls), len(codes)) - 1]))
    assert SHOWN._ask(["v1", "v2"]) == {"v1": {"id": "v1", "status": {"privacyStatus": "public"}}} and len(urls) == 1 and urls[0][1]["id"] == "v1,v2" and "fileDetails" in urls[0][1]["part"]
    urls.clear(); codes[:] = [403, 200]; assert SHOWN._ask(["v1"]) and len(urls) == 2 and "Details" in urls[1][1]["part"] and "fileDetails" not in urls[1][1]["part"]
    urls.clear(); codes[:] = [500]; assert SHOWN._ask(["v1"]) is None


# ------------------------------------------------------------------ the first three films wait for each other
def test_the_next_film_waits_until_the_one_before_was_shown_or_two_days_are_over(channel):
    assert SHOWN.may_follow(T0) == (True, ""); vid = film("SHA", views=4); SHOWN.look(T0 + 3 * H); ok, why = SHOWN.may_follow(T0 + 21 * H); assert not ok and "4" in why
    assert SHOWN.may_follow(T0 + 48 * H)[0]; says(vid, 20); SHOWN.look(T0 + 21 * H); assert SHOWN.may_follow(T0 + 21 * H)[0]

def test_from_the_fourth_film_on_nothing_waits_and_the_old_channel_and_the_older_roads_never_do(channel, setting):
    for i in range(3): film(f"SH{i}", at=T0 + i * H)
    now = T0 + 5 * H; assert not SHOWN.may_follow(now)[0]; setting("STORY_ON", "FALSE"); assert SHOWN.may_follow(now)[0]; setting("STORY_ON", "TRUE")
    setting("JUDGE_FROM", ""); assert SHOWN.may_follow(now)[0]; setting("JUDGE_FROM", core.iso(T0 + 4 * H)); assert SHOWN.may_follow(now)[0]; setting("JUDGE_FROM", core.iso(BEGAN))
    film("SH3", at=T0 + 4 * H); assert SHOWN.may_follow(now)[0]                              # four are out: one a day, as ever

def test_a_count_that_stands_on_another_tab_is_enough(channel):
    vid = film("SHA"); core.store().append("Monitor48", [{"yt_id": vid, "v24": "31"}]); assert SHOWN.may_follow(T0 + 25 * H)[0]

def test_a_tab_that_cannot_be_read_holds_nothing(channel, monkeypatch): monkeypatch.setattr(SHOWN, "films", lambda now: 1 / 0); assert SHOWN.may_follow(T0) == (True, "")

def test_the_road_a_finished_film_waits_for_a_hand_posted_one_and_goes_by_itself(channel, monkeypatch, setting):
    """The film the desk put up by hand counts as the first one; the pipeline's own is whole, on no platform, and leaves at the tick after the first was shown."""
    monkeypatch.setattr(DOOR, "LEGACY", True); _shipped_cells(setting); setting("SHORT_LOCALIZE_ON", "FALSE"); setting("PUBLIC_GAP_H", "4"); setting("STORY_ON", "FALSE"); monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: False)
    n = _count(monkeypatch); _short(monkeypatch, setting, "SHB", now=T0); monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True); setting("STORY_ON", "TRUE"); PUB.FAKE_FAULTS["youtube"]["channel"] = "ours"
    monkeypatch.setattr(PUB, "_right_channel", lambda: None); vid = film("SHOES", at=T0, views=6); SHOWN.look(T0 + 5 * H); REL.settle(T0 + 6 * H)
    assert n == {"youtube": 0, "instagram": 0, "facebook": 0} and _row("SHB")["status"].startswith("UPLOAD_WAITING (the film before it")
    says(vid, 45); SHOWN.look(T0 + 11 * H); REL.settle(T0 + 11 * H); assert _row("SHB")["yt_id"] and n["youtube"] == 1

def test_the_tick_looks_paused_or_not(channel, monkeypatch, setting):
    n = []; monkeypatch.setattr(SHOWN, "look", lambda *a: n.append(1)); setting("PAUSED", "TRUE"); MG.tick(); assert n == [1]
