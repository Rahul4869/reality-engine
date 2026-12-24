"""Rows B22 and L36 (24 Dec 2026): a story film's FILE is put on the channel by a person, as private, for uploads by code get no first tries in the Shorts feed of a small channel. The pipeline makes and judges it, one short card carries its link, the pipeline
finds the video, writes title, text, tags, cover and captions, opens it at its hour and sends it to Instagram and Facebook. Up to five films may wait; after POST_BY_HAND_H hours the pipeline uploads the oldest one itself. A film a person posted whole is never written to. Offline."""
import inspect, re
import pytest
from PIL import Image
from whatifs import core, ladder as LAD, notify as NT, publicdoor as PD, publish as PUB, release as REL, shorts2 as SH, shown as SHOWN, specials as SPC, storyshort as ST
from whatifs.storyshort import first_list as shipped
from tests import test_story_run as TR
from tests.test_story_run import quick, road      # noqa: F401 - fixtures

VID = "AbCdEfGh_-1"; UP = TR.NOW + TR.H(3); LATER = TR.NOW + TR.H(5)
def row(sid): return next(r for r in core.store().rows("Specials") if r["id"] == sid)
LONG = {}      # {video: the length YouTube shows}, when it is not the film's own
def rows_(): return [r for r in core.store().rows("Specials") if r["status"] == SH.HAND_WAITS]
def cards(sid=""): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == "post_film" and (not sid or r["episode_id"] == sid)]
def title(sid): return REL.want_youtube(REL.texts(row(sid)))[0]["snippet"]["title"]

@pytest.fixture
def judge(monkeypatch):
    """The film judge that says what the test wants."""
    says = {"now": "pass"}; monkeypatch.setattr(PD, "judge_ready", lambda *a, **k: (True, "")); monkeypatch.setattr(PD, "_judge", lambda: lambda fid, kind, path: (says["now"], {"version": "v", "digest": REL.master(row(fid), None)[1]})); return says

@pytest.fixture
def film(quick, judge, monkeypatch, setting):      # noqa: F811
    """A finished film of a day on which a person posts, and the channel as YouTube shows it: channel = [(id, title, when)]."""
    setting("POST_BY_HAND_ON", "TRUE"); channel = []; monkeypatch.setattr(PUB, "uploads", lambda *a, **k: list(channel)); sent = []; monkeypatch.setattr(PUB, "yt_duration_s", lambda v: LONG[v] if v in LONG else float(next(iter(rows_()))["sec"] or 0))
    monkeypatch.setattr(SHOWN, "_ask", lambda ids: {v: {"status": {"privacyStatus": (PUB._fake_get("youtube", v).get("sent") or {}).get("status", {}).get("privacyStatus", "public")}, "snippet": {"publishedAt": core.iso(UP)}} for v in ids if v in [c[0] for c in channel]})
    for name in ("yt_upload", "ig_reel", "fb_reel"): monkeypatch.setattr(PUB, name, lambda *a, _n=name, _r=getattr(PUB, name), **k: sent.append(_n) or _r(*a, **k))
    r = TR.go(); assert r["ok"], r
    return r["id"], channel, sent

def test_it_ships_switched_on_and_switched_off_nothing_of_it_is_seen(quick, judge):
    assert core.DEFAULTS["POST_BY_HAND_ON"][0] == "TRUE" and core.DEFAULTS["POST_BY_HAND_H"][0] == "168"; r = TR.go(); assert r["status"].startswith("AWAITING") and SH.hand_cards(LATER) == 0 and cards() == [] and PD.may_start("short", LATER, form="D")[0]

def test_the_card_comes_only_after_the_film_judges_yes_and_once(film):
    sid, _c, sent = film; assert row(sid)["status"] == SH.HAND_WAITS and SH.hand_cards(TR.NOW) == 0 and cards() == []      # nobody is asked to post a film the judge has not seen
    assert PD.sweep(TR.NOW, only=sid)["judged"] == [sid] and SH.hand_cards(TR.NOW) == 1 and SH.hand_cards(LATER) == 0 and len(cards(sid)) == 1 and sent == []

def test_the_card_is_short_and_the_file_bears_the_films_title(film, monkeypatch):
    sid, *_ = film; PD.sweep(TR.NOW, only=sid); named = []; monkeypatch.setattr(PUB, "drive_rename", lambda fid, name: named.append((fid, name)) or True); core.store().update("Specials", "id", sid, {"file": "drive:FILM1", "title": 'What If: "Your" Shoes?'}); SH.hand_cards(TR.NOW); t = cards(sid)[0]["text"]
    assert "drive.google.com/file/d/FILM1/view" in t and "PRIVATE" in t and len(t) < 420 and len(t.splitlines()) <= 3 and cards(sid)[0]["status"] == "OPEN"
    assert len(named) == 1 and named[0][0] == "FILM1" and named[0][1].endswith(".mp4") and not re.search(r'[\\/:*?"<>|]', named[0][1]) and PUB.plain(named[0][1][:-4]) == PUB.plain(title(sid))

def test_up_to_five_films_may_wait_before_no_other_is_started(film, quick):      # noqa: F811
    sid, *_ = film; assert PD.may_start("short", LATER, form="D")[0]; more = [dict(row(sid), id=f"SHX{i}") for i in (1, 2, 3, 4)]; core.store().append("Specials", more[:3]); assert PD.may_start("short", LATER, form="D")[0]
    core.store().append("Specials", more[3:]); n = len(quick); spent = len(core.store().rows("Cost_Log")); r = TR.go(now=TR.NOW + TR.H(24)); assert not r["ok"] and r["skipped"] == "by_hand" and len(quick) == n and len(core.store().rows("Cost_Log")) == spent
    ok, why = PD.may_start("long", LATER); assert not ok and "by hand" in why

def test_a_film_that_waits_for_a_person_is_a_made_film_everywhere(film):
    """It said HELD at first: then the month's count, the hours between two films, the number of the next film and the silence card all took it for one that was lost."""
    from whatifs import silence, storycold as COLD
    sid, *_ = film; r = row(sid); assert not SH._kept(r) and not SH._held(r) and not SH.story_no(r) and SH.made_this_month(LATER) == 1 and SH.stock(LATER) == 1 and COLD.ask("story:another") == "TRUE"
    said = silence.reason(LATER); assert "a person" in said[0], said

def test_a_film_the_judge_refuses_is_never_put_to_anybody_and_the_next_one_may_start(film, judge):
    sid, *_ = film; judge["now"] = "fail"; PD.sweep(TR.NOW, only=sid); assert row(sid)["status"] == "FILE_HELD (film_verdict)" and SH.hand_cards(LATER) == 0 and cards() == [] and PD.may_start("short", LATER, form="D")[0]

def test_the_pipeline_never_posts_it_itself(film):
    sid, _c, sent = film; PD.sweep(TR.NOW, only=sid); REL.approved(sid); SPC.approve(sid); REL.settle(LATER); assert sent == [] and row(sid)["status"] == SH.HAND_WAITS

def test_a_public_one_is_found_by_its_title_and_the_next_film_may_start(film):
    sid, channel, _s = film; PD.sweep(TR.NOW, only=sid); SH.hand_cards(TR.NOW); assert SH.posted_by_hand(LATER) == 0; channel.append((VID, title(sid), core.iso(UP)))
    assert SH.posted_by_hand(LATER) == 1 and (row(sid)["status"], row(sid)["yt_id"]) == ("POSTED", VID) and core.parse_iso(LAD.row(sid)["posted"]) == UP
    assert cards(sid)[0]["status"] != "OPEN" and PD.may_start("short", LATER, form="D")[0] and SH.posted_by_hand(LATER) == 0

@pytest.mark.parametrize("on_channel", [lambda t: [(VID, t + " two", core.iso(UP))], lambda t: [(VID, t, core.iso(UP)), ("OtherVideo1", t, core.iso(UP))], lambda t: [(VID, t, core.iso(TR.NOW - TR.H(48)))]], ids=["another title", "two of one title", "older than the film"])
def test_what_is_not_surely_this_film_changes_nothing(film, on_channel):
    sid, channel, _s = film; PD.sweep(TR.NOW, only=sid); channel += on_channel(title(sid)); assert SH.posted_by_hand(LATER) == 0 and row(sid)["status"] == SH.HAND_WAITS and not row(sid)["yt_id"]

def test_a_channel_that_cannot_be_read_changes_nothing(film, monkeypatch):
    sid, *_ = film; monkeypatch.setattr(PUB, "uploads", lambda *a, **k: (_ for _ in ()).throw(OSError("no line"))); assert SH.posted_by_hand(LATER) == 0 and row(sid)["status"] == SH.HAND_WAITS

def test_its_typed_address_is_the_second_way(film):
    sid, channel, _s = film; channel.append((VID, "a title typed on the phone", core.iso(UP))); core.store().update("Specials", "id", sid, {"yt_id": f"https://youtu.be/{VID}"}); assert SH.posted_by_hand(LATER) == 1 and row(sid)["status"] == "POSTED"

def test_once_it_is_public_it_goes_to_instagram_and_facebook_and_never_to_youtube_again(film, monkeypatch):
    monkeypatch.setattr(REL, "probe", lambda p: {"w": 360, "h": 640, "sec": 40.0, "fps": 30.0}); sid, channel, sent = film; PD.sweep(TR.NOW, only=sid); channel.append((VID, title(sid), core.iso(UP))); SH.posted_by_hand(LATER); REL.settle(LATER)
    assert sorted(sent) == ["fb_reel", "ig_reel"] and row(sid)["status"] == "POSTED" and row(sid)["yt_id"] == VID and row(sid)["ig"] and row(sid)["fb"]
    REL.settle(LATER + TR.H(1)); assert sorted(sent) == ["fb_reel", "ig_reel"]

def test_a_film_that_was_queued_and_then_posted_by_hand_stays_posted(quick, judge, monkeypatch):      # noqa: F811
    """Its records still stood QUEUED: the release rule's no ("posted by hand already") wrote HELD over POSTED."""
    r = TR.go(); sid = r["id"]; REL.queue(sid, TR.NOW); core.store().update("Specials", "id", sid, {"yt_id": f"https://youtu.be/{VID}"})
    monkeypatch.setattr(SHOWN, "_ask", lambda ids: {VID: {"status": {"privacyStatus": "public"}, "snippet": {"publishedAt": core.iso(UP)}}}); assert SH.posted_by_hand(LATER) == 1
    REL.settle(LATER); REL.settle(LATER + TR.H(1)); assert row(sid)["status"] == "POSTED" and row(sid)["yt_id"] == VID

def test_the_trial_film_keeps_its_own_road(quick, judge, monkeypatch, setting):      # noqa: F811
    setting("POST_BY_HAND_ON", "TRUE"); setting("PAUSED", "TRUE"); old = ST.first_list; monkeypatch.setattr(ST, "first_list", lambda: [x for x in shipped() if x["id"] == "shoes"] + old())
    r = SH.run(force=True, rehearse=True, now=TR.NOW); assert r["ok"] and row(r["id"])["status"] == SH.TRIAL_KEPT and SH.hand_cards(LATER) == 0 and cards() == [] and PD.may_start("short", LATER, form="D")[0]

# ------------------------------------------------------------------ the file is put up as PRIVATE (row L36): the pipeline does the rest
def private(channel, name, vid=VID):
    """What a person did: the file put up as private in Studio, which takes the file's name for a title and nothing else."""
    PUB._fake_put("youtube", vid, sent={"snippet": {"title": name, "description": "", "tags": [], "categoryId": "22"}, "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False}}); channel.append((vid, name, core.iso(UP)))

@pytest.fixture
def ready(film, monkeypatch, setting):
    """The film judged and its card out; every check of the platforms as it ships."""
    LONG.clear(); setting("HD_GATE_ON", "TRUE"); setting("PAUSED", "FALSE"); monkeypatch.setattr(PUB, "story_waits", lambda: ""); monkeypatch.setattr(REL, "probe", lambda p: {"w": 360, "h": 640, "sec": 40.0, "fps": 30.0}); sid, channel, sent = film; PD.sweep(TR.NOW, only=sid); SH.hand_cards(TR.NOW); core.store().update("Owner_Actions", "id", cards(sid)[0]["id"], {"created": core.iso(TR.NOW)}); yield sid, channel, sent; LONG.clear()

def test_a_private_one_gets_its_words_its_cover_and_its_hour_from_the_pipeline(ready, tmp_path):
    sid, channel, sent = ready; Image.new("RGB", (1080, 1920), "red").save(tmp_path / "c.jpg"); core.store().update("Specials", "id", sid, {"cover": "drive:" + PUB.drive_upload(str(tmp_path / "c.jpg"), "c.jpg")[0]}); name = SH.file_name(title(sid))[:-4]; private(channel, name); assert SH.posted_by_hand(LATER) == 1 and cards(sid)[0]["status"] != "OPEN" and not rows_()
    REL.settle(LATER); r = row(sid); got = PUB.yt_read(VID); sn = REL.want_youtube(REL.texts(r), REL.ai_answer(r))[0]; assert "yt_upload" not in sent and (r["status"], r["yt_id"]) == ("POSTED", VID), (r["status"], sent)
    assert (got["title"], got["description"], got["tags"], got["category"], got["ai"]) == (sn["snippet"]["title"], sn["snippet"]["description"], sn["snippet"]["tags"], sn["snippet"]["categoryId"], sn["status"]["containsSyntheticMedia"])
    assert got["privacy"] == "public" and got["cover"] and sorted(sent) == ["fb_reel", "ig_reel"] and r["ig"] and r["fb"]; SH.posted_by_hand(LATER); REL.settle(LATER + TR.H(1)); assert sorted(sent) == ["fb_reel", "ig_reel"] and row(sid)["status"] == "POSTED"

def test_it_waits_private_for_its_hour_like_every_film(ready, monkeypatch):
    sid, channel, sent = ready; private(channel, title(sid)); monkeypatch.setattr(REL, "_near", lambda *a: True); SH.posted_by_hand(LATER); REL.settle(LATER); assert PUB.yt_read(VID)["privacy"] == "private" and row(sid)["status"].startswith("UPLOAD_WAITING") and sent == []
    monkeypatch.setattr(REL, "_near", lambda *a: False); REL.settle(LATER + TR.H(100)); assert PUB.yt_read(VID)["privacy"] == "public" and "yt_upload" not in sent      # also more than three days later: never a second copy

def test_words_that_youtube_did_not_take_leave_it_private_and_are_sent_again(ready, monkeypatch):
    sid, channel, sent = ready; private(channel, title(sid)); SH.posted_by_hand(LATER); monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {"refuse": ("dress",)}); REL.settle(LATER); assert PUB.yt_read(VID)["privacy"] == "private" and "yt_upload" not in sent
    monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {}); REL.settle(LATER + TR.H(1)); assert PUB.yt_read(VID)["privacy"] == "public" and PUB.yt_read(VID)["description"] and "yt_upload" not in sent

def test_a_phone_that_gave_it_another_name_is_no_matter_when_its_length_fits(ready):
    sid, channel, _s = ready; private(channel, "VID 20261224"); assert SH.posted_by_hand(LATER) == 1 and not rows_()

@pytest.mark.parametrize("sec", [12.0, 0.0, None], ids=["another length", "not processed yet", "not read"])
def test_a_video_whose_length_is_not_the_films_is_left_alone(ready, sec):
    sid, channel, _s = ready; private(channel, title(sid)); LONG[VID] = sec; assert SH.posted_by_hand(LATER) == 0 and row(sid)["status"] == SH.HAND_WAITS and PUB.yt_read(VID)["description"] == ""

def test_a_film_the_judge_has_not_passed_is_not_taken(film):
    sid, channel, _s = film; private(channel, title(sid)); assert SH.posted_by_hand(LATER) == 0 and row(sid)["status"] == SH.HAND_WAITS

def test_two_waiting_films_are_told_apart_and_none_is_taken_twice(ready):
    sid, channel, _s = ready; two = dict(row(sid), id="SHX1", title="What if you had one wish left"); core.store().append("Specials", [two]); private(channel, "VID 1"); assert SH.posted_by_hand(LATER) == 0      # both are as long: nobody knows which it is
    private(channel, title(sid), vid="Second_1234"); assert SH.posted_by_hand(LATER) == 1 and row(sid)["status"] != SH.HAND_WAITS and row("SHX1")["status"] == SH.HAND_WAITS

def test_after_seven_days_the_pipeline_uploads_it_itself(ready):
    sid, _c, sent = ready; assert SH.posted_by_hand(TR.NOW + TR.H(167)) == 0 and row(sid)["status"] == SH.HAND_WAITS; SH.posted_by_hand(TR.NOW + TR.H(169)); assert row(sid)["status"] != SH.HAND_WAITS and cards(sid)[0]["status"] != "OPEN"
    REL.settle(TR.NOW + TR.H(169)); assert sent.count("yt_upload") == 1 and row(sid)["status"] == "POSTED"

def test_a_file_put_up_just_before_that_is_found_and_not_sent_again(ready):
    sid, channel, sent = ready; SH.posted_by_hand(TR.NOW + TR.H(169)); private(channel, SH.file_name(title(sid))[:-4]); LONG[VID] = float(row(sid)["sec"]); REL.settle(TR.NOW + TR.H(169)); assert "yt_upload" not in sent and row(sid)["yt_id"] == VID

def test_in_a_pause_the_seven_days_do_not_run_out(ready, setting):
    sid, _c, sent = ready; setting("PAUSED", "TRUE"); SH.posted_by_hand(TR.NOW + TR.H(199)); assert row(sid)["status"] == SH.HAND_WAITS and cards(sid)[0]["status"] == "OPEN" and sent == []

def more(sid, n, h=24):
    """n further finished films, one made every h hours after the first, each judged, with its card and its own title and length."""
    out = []
    for i in range(1, n + 1):
        t = core.iso(TR.NOW + TR.H(h * i)); x = dict(row(sid), id=f"SHX{i}", ts=t, made=t, title=f"What if number {i} came to your door", sec=30.0 + 3 * i, script=f"The words of film {i}."); core.store().append("Specials", [x]); core.store().append("Ladder", [dict(LAD.row(sid), id=x["id"])]); PD.record(x["id"], "pass", {}, x["sha"], "v"); out.append(x["id"])
    SH.hand_cards(TR.NOW)
    for i, x in enumerate(out, 1): core.store().update("Owner_Actions", "id", cards(x)[0]["id"], {"created": core.iso(TR.NOW + TR.H(h * i))})
    return out

def test_only_the_oldest_goes_up_by_the_pipeline_and_the_others_wait_on(ready):
    sid, *_ = ready; more(sid, 2); late = TR.NOW + TR.H(168 + 49); SH.posted_by_hand(late); assert [r["id"] for r in rows_()] == ["SHX1", "SHX2"]
    SH.posted_by_hand(late + TR.H(1)); assert [r["id"] for r in rows_()] == ["SHX1", "SHX2"]      # while it is on its way no second one is sent: a person may still put them up
    core.store().update("Specials", "id", sid, {"status": "POSTED"}); SH.posted_by_hand(late + TR.H(2)); assert [r["id"] for r in rows_()] == ["SHX2"]

def test_two_reminders_a_film_and_never_two_messages_a_day(ready, monkeypatch, setting):
    sid, *_ = ready; more(sid, 1, h=2); told = []; monkeypatch.setattr(NT, "_deliver_now", lambda r: told.append(r["episode_id"]) or True); at = lambda h: SH.hand_cards(TR.NOW + TR.H(h))
    at(23); assert told == []
    at(25); at(25.5); assert told == [sid]; at(27); assert told == [sid]      # the second film's day came two hours later: one message a day speaks for both
    at(95); assert told == [sid]; at(97); at(99); at(130); at(160); assert told == [sid, sid]
    setting("PAUSED", "TRUE"); core.store().update("Owner_Actions", "id", cards(sid)[0]["id"], {"count": "", "last_at": ""}); at(161); assert told == [sid, sid]      # nobody is pressed in a pause

def test_two_videos_that_may_be_it_stand_on_its_card_and_nothing_is_written_or_sent(ready):
    sid, channel, sent = ready; private(channel, "VID 1"); private(channel, "VID 2", vid="Second_1234"); first = cards(sid)[0]["text"]; assert SH.posted_by_hand(LATER) == 0
    t = cards(sid)[0]["text"]; assert t.startswith(first) and len(t.splitlines()) == len(first.splitlines()) + 1 and VID in t and "Second_1234" in t
    SH.posted_by_hand(TR.NOW + TR.H(169)); REL.settle(TR.NOW + TR.H(169)); assert row(sid)["status"] == SH.HAND_WAITS and sent == [] and PUB.yt_read(VID)["description"] == ""      # also after seven days: one of them is this film, a third copy would be a double
    channel.pop(); assert SH.posted_by_hand(LATER) == 1 and not rows_()

def test_one_video_that_may_be_two_films_is_told_on_both_cards(ready):
    sid, channel, _s = ready; more(sid, 1, h=1); core.store().update("Specials", "id", "SHX1", {"sec": row(sid)["sec"]}); private(channel, "VID 1"); assert SH.posted_by_hand(LATER) == 0
    assert all(VID in cards(x)[0]["text"] for x in (sid, "SHX1")) and title("SHX1") in cards(sid)[0]["text"]

@pytest.mark.parametrize("when", ["at the seven days", "right before the upload"])
def test_a_channel_that_cannot_be_read_is_never_sent_a_copy(ready, monkeypatch, when):
    sid, channel, sent = ready; late = TR.NOW + TR.H(169)
    if when.startswith("right"): SH.posted_by_hand(late)
    monkeypatch.setattr(PUB, "uploads", lambda *a, **k: (_ for _ in ()).throw(OSError("no line"))); SH.posted_by_hand(late); REL.settle(late); assert "yt_upload" not in sent and row(sid)["status"] != "POSTED"

def test_five_put_up_together_open_one_after_the_other(ready):
    sid, channel, sent = ready; ids = [sid] + more(sid, 4, h=0.5); vids = {}
    for i, x in enumerate(ids): vids[x] = f"Video_{i}_abc"; private(channel, title(x), vid=vids[x]); LONG[vids[x]] = float(row(x)["sec"])
    seen = {}
    for h in range(8, 24 * 6, 4):
        now = TR.NOW + TR.H(h); SH.posted_by_hand(now); REL.settle(now)
        for x in ids:
            if x not in seen and PUB.yt_read(vids[x])["privacy"] == "public": seen[x] = h
    at = [seen.get(x) for x in ids]; assert None not in at and at == sorted(at) and all(b - a >= 20 for a, b in zip(at, at[1:])) and "yt_upload" not in sent, at

# ------------------------------------------------------------------ a film a person posted whole is never written to (help desk 4, 24 Dec 2026: film 1 is posted without any touch of the API, film 2 the new way, and their first days are laid side by side)
WRITES = {"yt_set_paid": (True,), "yt_set_label": (True,), "yt_thumbnail": ("c.jpg",), "yt_captions": ("c.srt",), "yt_playlist": ("What if",), "yt_finish": ({"tags": ["a"]},), "yt_comment": ("Which door?",), "yt_set_title": ("Another title",), "yt_set_description": ("Another text",)}

@pytest.fixture
def whole(film):
    """The film as a person posted it: public, with everything on it."""
    sid, channel, sent = film; PD.sweep(TR.NOW, only=sid); channel.append((VID, title(sid), core.iso(UP))); PUB._fake_put("youtube", VID, sent={"snippet": {"title": title(sid), "description": "his text", "tags": [], "categoryId": "22"}, "status": {"privacyStatus": "public"}}); SH.posted_by_hand(LATER); return sid

@pytest.mark.parametrize("name", sorted(WRITES))
def test_nothing_writes_to_a_film_a_person_posted_whole(whole, monkeypatch, name):
    put = []; monkeypatch.setattr(PUB, "_fake_put", lambda *a, **k: put.append(a)); assert not getattr(PUB, name)(VID, *WRITES[name]) and put == []
    core.store().replace("Release_Sheet", []); assert not getattr(PUB, name)(VID, *WRITES[name]) and put == []      # the trial film: posted by hand, no record of a release

def test_a_film_the_pipeline_opened_is_written_to_as_before(ready):
    sid, channel, _s = ready; private(channel, title(sid)); SH.posted_by_hand(LATER); REL.settle(LATER); assert row(sid)["status"] == "POSTED" and PUB.yt_set_label(VID, True) and PUB.yt_set_title(VID, "Another title") and PUB.yt_comment(VID, "Which door?")

def test_the_days_after_it_leave_the_whole_film_as_it_is(whole, monkeypatch, setting):
    monkeypatch.setattr(REL, "probe", lambda p: {"w": 360, "h": 640, "sec": 40.0, "fps": 30.0}); setting("PAUSED", "FALSE"); setting("SHORT_OWN_COMMENT_ON", "TRUE"); put = []; real = PUB._fake_put; monkeypatch.setattr(PUB, "_fake_put", lambda p, v, **k: put.append((v, k)) or real(p, v, **k))
    for h in (1, 5, 24, 30): REL.settle(LATER + TR.H(h)); SH.posted_by_hand(LATER + TR.H(h)); LAD.own_comment(LATER + TR.H(h))
    assert [x for x in put if x[0] == VID] == [] and row(whole)["status"] == "POSTED"

def test_every_function_that_changes_a_video_asks_first():
    """A new one must ask too. Not asked: what takes a film back or deletes it, and the first words of a private one."""
    free = {"yt_upload", "yt_delete", "yt_dress", "yt_set_privacy", "yt_schedule", "yt_reply"}; found = {n for n, f in vars(PUB).items() if n.startswith("yt_") and callable(f) and re.search(r"requests\.(put|post|delete)\(", inspect.getsource(f))}
    assert found - free == set(WRITES) and all(hasattr(getattr(PUB, n), "__wrapped__") for n in WRITES)
