"""Rows B22 and L36 (24 Dec 2026): a story film's FILE is put on the channel by a person, as private, for uploads by code get no first tries in the Shorts feed of a small channel. The pipeline makes and judges it, one short card carries its link, the pipeline
finds the video, writes title, text, tags, cover and captions, opens it at its hour and sends it to Instagram and Facebook. Up to five films may wait; after POST_BY_HAND_H hours the pipeline uploads the oldest one itself. A film a person posted whole is never written to. Offline."""
import inspect, re
import pytest
from PIL import Image
from whatifs import core, hdgate as HG, ladder as LAD, notify as NT, publicdoor as PD, publish as PUB, release as REL, shorts2 as SH, shown as SHOWN, specials as SPC, storyshort as ST
from whatifs.storyshort import first_list as shipped
from tests import test_story_run as TR
from tests.test_story_run import quick, road      # noqa: F401 - fixtures
from whatifs import reachhelps as REACH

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
    setting("QUIET_HOURS_IST", "00:00-00:00"); setting("POST_BY_HAND_ON", "TRUE"); channel = []; monkeypatch.setattr(PUB, "uploads", lambda *a, **k: list(channel)); sent = []; monkeypatch.setattr(PUB, "yt_duration_s", lambda v: LONG[v] if v in LONG else float((rows_() or [x for x in core.store().rows("Specials") if x.get("sec")])[0]["sec"] or 0))
    monkeypatch.setattr(SHOWN, "_ask", lambda ids: {v: {"status": {"privacyStatus": (PUB._fake_get("youtube", v).get("sent") or {}).get("status", {}).get("privacyStatus", "public")}, "snippet": {"publishedAt": core.iso(UP)}} for v in ids if v in [c[0] for c in channel]})
    for name in ("yt_upload", "ig_reel", "fb_reel"): monkeypatch.setattr(PUB, name, lambda *a, _n=name, _r=getattr(PUB, name), **k: sent.append(_n) or _r(*a, **k))
    r = TR.go(); assert r["ok"], r
    return r["id"], channel, sent

def test_it_ships_switched_on_and_switched_off_nothing_of_it_is_seen(quick, judge):
    assert core.DEFAULTS["POST_BY_HAND_ON"][0] == "TRUE" and core.DEFAULTS["POST_BY_HAND_H"][0] == "24"; r = TR.go(); assert r["status"].startswith("AWAITING") and SH.hand_cards(LATER) == 0 and cards() == [] and PD.may_start("short", LATER, form="D")[0]

def test_the_card_comes_only_after_the_film_judges_yes_and_once(film):
    sid, _c, sent = film; assert row(sid)["status"] == SH.HAND_WAITS and SH.hand_cards(TR.NOW) == 0 and cards() == []      # nobody is asked to post a film the judge has not seen
    assert PD.sweep(TR.NOW, only=sid)["judged"] == [sid] and SH.hand_cards(TR.NOW) == 1 and SH.hand_cards(LATER) == 0 and len(cards(sid)) == 1 and sent == []

def test_an_older_copy_of_a_film_on_this_machine_does_not_stand_in_the_way_of_the_right_one(film):
    """A film mended in one job: the copy of the first file still lay beside it, and the film was refused as "not the master", for good."""
    import os
    sid, *_ = film; d = os.path.join(core.WORK, sid); os.makedirs(d, exist_ok=True); open(os.path.join(d, sid + ".mp4"), "wb").write(b"the file of before"); assert REL.master(row(sid))[1] == row(sid)["sha"]
    core.store().update("Specials", "id", sid, {"sha": "0" * 64})
    with pytest.raises(RuntimeError, match="not the master"): REL.master(row(sid))      # what Drive holds is not it either: refused as ever

def test_no_other_place_tells_him_to_post_the_film_whole():
    """The line of its kind points to the one place where everything is ready, and repeats no step (HAND1)."""
    from whatifs import plain
    said = plain.__dict__; line = next(v["post_film"] for v in said.values() if isinstance(v, dict) and "post_film" in v and isinstance(v["post_film"], tuple))
    assert "Post this" in line[2] and "copy" not in line[2] and "post it" not in line[2]

def test_the_card_is_short_and_the_file_bears_the_films_title(film, monkeypatch):
    sid, *_ = film; PD.sweep(TR.NOW, only=sid); named = []; monkeypatch.setattr(PUB, "drive_rename", lambda fid, name: named.append((fid, name)) or True); core.store().update("Specials", "id", sid, {"file": "drive:FILM1", "title": 'What If: "Your" Shoes?'}); SH.hand_cards(TR.NOW); t = cards(sid)[0]["text"]
    assert "drive.google.com/file/d/FILM1/view" in t and ", Schedule " in t and "Never leave it Private." in t and len(t) <= 640 and len(t.splitlines()) <= 12 and "Goes public " in t and cards(sid)[0]["status"] == "OPEN"
    assert len(named) == 1 and named[0][0] == "FILM1" and named[0][1].endswith(".mp4") and not re.search(r'[\\/:*?"<>|]', named[0][1]) and PUB.plain(named[0][1][:-4]) == PUB.plain(title(sid))

def test_up_to_five_films_may_wait_before_no_other_is_started(film, quick):      # noqa: F811
    sid, *_ = film; seen(900); assert PD.may_start("short", LATER, form="D")[0]; more = [dict(row(sid), id=f"SHX{i}") for i in (1, 2, 3, 4)]; core.store().append("Specials", more[:3]); assert PD.may_start("short", LATER, form="D")[0]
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

@pytest.mark.parametrize("on_channel", [lambda t: [(VID, t + " two", core.iso(UP))], lambda t: [(VID, t, core.iso(TR.NOW - TR.H(48)))]], ids=["another title", "older than the film"])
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
def private(channel, name, vid=VID, size=0, file="", how="private", at=UP):
    """What a person did: the file put up as private in Studio, which takes the file's name for a title and nothing else. size, file = what YouTube says of the file it got."""
    PUB._fake_put("youtube", vid, file={"name": file or "VID_20261224.mp4", "size": size}, sent={"snippet": {"title": name, "description": "", "tags": [], "categoryId": "22"}, "status": {"privacyStatus": how, "selfDeclaredMadeForKids": False}}); channel.insert(0, (vid, name, core.iso(at)))      # newest first, as YouTube lists them

@pytest.fixture
def ready(film, monkeypatch, setting):
    """The film judged and its card out; every check of the platforms as it ships."""
    LONG.clear(); setting("HD_GATE_ON", "TRUE"); setting("PAUSED", "FALSE"); monkeypatch.setattr(PUB, "story_waits", lambda: ""); monkeypatch.setattr(REL, "probe", lambda p: {"w": 360, "h": 640, "sec": 40.0, "fps": 30.0}); sid, channel, sent = film; PD.sweep(TR.NOW, only=sid); SH.hand_cards(TR.NOW); core.store().update("Owner_Actions", "id", cards(sid)[0]["id"], {"created": core.iso(TR.NOW)}); yield sid, channel, sent; LONG.clear()

def test_a_private_one_gets_its_words_its_cover_and_its_hour_from_the_pipeline(ready, tmp_path):
    sid, channel, sent = ready; Image.new("RGB", (1080, 1920), "red").save(tmp_path / "c.jpg"); core.store().update("Specials", "id", sid, {"cover": "drive:" + PUB.drive_upload(str(tmp_path / "c.jpg"), "c.jpg")[0]}); name = SH.file_name(title(sid))[:-4]; private(channel, name); assert SH.posted_by_hand(LATER) == 1 and cards(sid)[0]["status"] != "OPEN" and not rows_()
    REL.settle(LATER); r = row(sid); got = PUB.yt_read(VID); sn = REL.want_youtube(REACH.held(REL.texts(r)), REL.ai_answer(r))[0]; assert "yt_upload" not in sent and (r["status"], r["yt_id"]) == ("POSTED", VID), (r["status"], sent)      # held: a Short goes up without its hashtags, they follow hours later (HASHTAGS_AFTER_H)
    assert (got["title"], got["description"], got["tags"], got["category"], got["ai"]) == (sn["snippet"]["title"], sn["snippet"]["description"], sn["snippet"]["tags"], sn["snippet"]["categoryId"], sn["status"]["containsSyntheticMedia"])
    assert got["privacy"] == "public" and got["cover"] and sorted(sent) == ["fb_reel", "ig_reel"] and r["ig"] and r["fb"]; SH.posted_by_hand(LATER); REL.settle(LATER + TR.H(1)); assert sorted(sent) == ["fb_reel", "ig_reel"] and row(sid)["status"] == "POSTED"

def test_it_waits_private_for_its_hour_like_every_film(ready, monkeypatch):
    sid, channel, sent = ready; private(channel, title(sid)); monkeypatch.setattr(REL, "_near", lambda *a: True); SH.posted_by_hand(LATER); REL.settle(LATER); assert PUB.yt_read(VID)["privacy"] == "private" and row(sid)["status"].startswith("UPLOAD_WAITING") and sent == []
    monkeypatch.setattr(REL, "_near", lambda *a: False); REL.settle(LATER + TR.H(100)); assert PUB.yt_read(VID)["privacy"] == "public" and "yt_upload" not in sent      # also more than three days later: never a second copy

def test_words_that_youtube_did_not_take_leave_it_private_and_are_sent_again(ready, monkeypatch):
    sid, channel, sent = ready; private(channel, title(sid)); SH.posted_by_hand(LATER); monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {"refuse": ("dress",)}); REL.settle(LATER); assert PUB.yt_read(VID)["privacy"] == "private" and "yt_upload" not in sent
    monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {}); REL.settle(LATER + TR.H(1)); assert PUB.yt_read(VID)["privacy"] == "public" and PUB.yt_read(VID)["description"] and "yt_upload" not in sent

# ------------------------------------------------------------------ length alone never decides (row L54, 24 Dec 2026): a private video of somebody's family, as long as the film, would have been opened
OWN = 4321
@pytest.fixture
def sized(ready, monkeypatch):
    """The film's file in Drive is OWN bytes long."""
    monkeypatch.setattr(PUB, "drive_size", lambda fid: OWN); return ready

def test_a_family_video_as_long_as_the_film_is_never_touched_and_the_film_goes_out_all_the_same(sized):
    sid, channel, sent = sized; private(channel, "Mama's birthday", size=OWN + 1); was = PUB._fake_get("youtube", VID)
    for h in (5, 60, 169, 175): SH.posted_by_hand(TR.NOW + TR.H(h)); REL.settle(TR.NOW + TR.H(h))
    assert PUB._fake_get("youtube", VID) == was and PUB.yt_read(VID)["privacy"] == "private" and sent.count("yt_upload") == 1 and row(sid)["status"] == "POSTED" and row(sid)["yt_id"] != VID      # after its seven days the pipeline puts it up itself

def test_a_private_video_that_may_be_it_is_asked_about_on_its_card_once(sized):
    """A phone may send the file smaller and under another name: its title decides then."""
    sid, channel, _s = sized; private(channel, "VID 1", size=OWN // 2); first = cards(sid)[0]["text"]; SH.posted_by_hand(LATER); SH.posted_by_hand(LATER + TR.H(1)); c, = cards(sid); assert c["text"].startswith(first) and len(c["text"].splitlines()) == len(first.splitlines()) + 1 and VID in c["text"] and "title" in c["text"].splitlines()[-1]
    PUB._fake_put("youtube", VID, sent={"snippet": {"title": title(sid)}, "status": {"privacyStatus": "private"}}); channel[:] = [(VID, title(sid), core.iso(UP))]; assert SH.posted_by_hand(LATER + TR.H(2)) == 1 and not rows_()

@pytest.mark.parametrize("said", [{"size": OWN}, {"file": "THE NAME"}, {"file": "THE NAME (1)"}, {"file": "THE ID"}], ids=["its size to the byte", "the name we gave it", "a second download", "its number"])
def test_our_file_under_any_title_is_taken(sized, said):
    sid, channel, _s = sized; said = dict(said, **({"file": said["file"].replace("THE NAME", SH.file_name(title(sid))[:-4]).replace("THE ID", sid) + ".mp4"} if "file" in said else {})); private(channel, "VID 20261224", **said); assert SH.posted_by_hand(LATER) == 1 and not rows_()
    REL.settle(LATER); assert row(sid)["yt_id"] == VID and PUB.yt_read(VID)["privacy"] == "public"

def test_an_older_cut_of_the_film_stays_private_and_the_pipeline_sends_the_right_one(sized):
    """After a mend (storyrun: a new sound) an earlier download has the film's name, its title and its length, and another size: it was opened (the Dot, 25 Dec 2026)."""
    sid, channel, sent = sized; name = SH.file_name(title(sid)); private(channel, name[:-4], size=OWN + 7, file=name); assert SH.posted_by_hand(LATER) == 0 and VID in cards(sid)[0]["text"] and "stays private" in cards(sid)[0]["text"]
    for h in (0, 1, 2): SH.posted_by_hand(WEEK + TR.H(h)); REL.settle(WEEK + TR.H(h))
    assert PUB.yt_read(VID)["privacy"] == "private" and sent.count("yt_upload") == 1 and row(sid)["status"] == "POSTED" and row(sid)["yt_id"] != VID

def test_an_older_cut_that_everybody_sees_already_is_the_film(sized):
    """Never a second one beside it."""
    sid, channel, sent = sized; name = SH.file_name(title(sid)); private(channel, name[:-4], size=OWN + 7, file=name, how="public"); SH.posted_by_hand(LATER); assert row(sid)["yt_id"] == VID and "yt_upload" not in sent

def test_the_right_file_beside_an_older_cut_is_taken(sized):
    sid, channel, _s = sized; name = SH.file_name(title(sid)); private(channel, name[:-4], vid="OldCut_1234", size=OWN + 7, file=name); private(channel, name[:-4], size=OWN, file=name); assert SH.posted_by_hand(LATER) == 1 and PD.hand_vid(sid) == VID

def test_of_two_private_videos_the_one_with_our_size_is_it(sized):
    sid, channel, _s = sized; private(channel, "Mama's birthday", vid="Family_1234", size=99); private(channel, "VID 1", size=OWN); assert SH.posted_by_hand(LATER) == 1 and PD.hand_vid(sid) == VID

def test_our_file_with_another_length_is_not_it(sized):
    sid, channel, _s = sized; private(channel, "VID 1", size=OWN); LONG[VID] = 12.0; assert SH.posted_by_hand(LATER) == 0 and row(sid)["status"] == SH.HAND_WAITS

def test_our_file_that_youtube_has_not_read_yet_keeps_the_pipeline_from_sending_a_second_one(sized):
    sid, channel, sent = sized; private(channel, "VID 1", size=OWN, at=WEEK - TR.H(1)); LONG[VID] = 0.0; SH.posted_by_hand(WEEK); REL.settle(WEEK); assert "yt_upload" not in sent and row(sid)["status"] == SH.HAND_WAITS

def test_a_file_whose_size_nobody_can_read_is_no_yes(ready, monkeypatch):
    sid, channel, _s = ready; monkeypatch.setattr(PUB, "drive_size", lambda fid: None); private(channel, "VID 1", size=0); assert SH.posted_by_hand(LATER) == 0 and VID in cards(sid)[0]["text"]

def test_before_it_opens_its_length_is_asked_once_more(sized):
    """Cut in the editor of Studio after it was taken."""
    sid, channel, _s = sized; private(channel, title(sid), size=OWN); SH.posted_by_hand(LATER); LONG[VID] = 12.0; REL.settle(LATER); assert PUB.yt_read(VID)["privacy"] == "private" and [c for c in core.store().rows("Owner_Actions") if c.get("dedupe_key") == f"hdblock|{VID}"]

def test_a_length_that_is_not_read_right_before_it_opens_waits_for_the_next_tick(sized):
    sid, channel, _s = sized; private(channel, title(sid), size=OWN); SH.posted_by_hand(LATER); LONG[VID] = None; REL.settle(LATER); assert PUB.yt_read(VID)["privacy"] == "private"; LONG.clear(); HG.tick(LATER + TR.H(1)); assert PUB.yt_read(VID)["privacy"] == "public"

@pytest.mark.parametrize("code,body,said", [(200, {"items": [{"fileDetails": {"fileName": "a.mp4", "fileSize": "77"}, "status": {"privacyStatus": "private"}, "contentDetails": {"duration": "PT46S"}}]}, {"name": "a.mp4", "size": 77, "sec": 46.0, "privacy": "private"}), (200, {"items": []}, {}), (500, {}, None)], ids=["said", "gone", "no answer"])
def test_what_youtube_says_of_a_file(monkeypatch, code, body, said):
    import types; monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {}); monkeypatch.setattr(PUB.requests, "get", lambda *a, **k: types.SimpleNamespace(status_code=code, json=lambda: body)); assert PUB.yt_file("v") == said

@pytest.mark.parametrize("sec", [12.0, 0.0, None], ids=["another length", "not processed yet", "not read"])
def test_a_video_whose_length_is_not_the_films_is_left_alone(ready, sec):
    sid, channel, _s = ready; private(channel, title(sid)); LONG[VID] = sec; assert SH.posted_by_hand(LATER) == 0 and row(sid)["status"] == SH.HAND_WAITS and PUB.yt_read(VID)["description"] == ""

def test_a_film_the_judge_has_not_passed_is_not_taken(film):
    sid, channel, _s = film; private(channel, title(sid)); assert SH.posted_by_hand(LATER) == 0 and row(sid)["status"] == SH.HAND_WAITS

def test_two_waiting_films_are_told_apart_and_none_is_taken_twice(ready):
    sid, channel, _s = ready; two = dict(row(sid), id="SHX1", title="What if you had one wish left"); core.store().append("Specials", [two]); private(channel, "VID 1"); assert SH.posted_by_hand(LATER) == 0      # both are as long: nobody knows which it is
    private(channel, title(sid), vid="Second_1234"); assert SH.posted_by_hand(LATER) == 1 and row(sid)["status"] != SH.HAND_WAITS and row("SHX1")["status"] == SH.HAND_WAITS

def test_after_seven_days_the_pipeline_uploads_it_itself(ready, setting, monkeypatch):
    """The cell at the week it had before 25 Dec 2026 (it ships 24: tests/test_day_25dec.py)."""
    monkeypatch.setattr(NT, "away", lambda *a, **k: False)      # he answers meanwhile: three days without a word of his end the hours too (job 107 (1), 1 Jan 2027: tests/test_job107_quiet_alone.py)
    sid, _c, sent = ready; setting("POST_BY_HAND_H", "168"); assert SH.posted_by_hand(TR.NOW + TR.H(167)) == 0 and row(sid)["status"] == SH.HAND_WAITS; SH.posted_by_hand(TR.NOW + TR.H(169)); assert row(sid)["status"] != SH.HAND_WAITS and cards(sid)[0]["status"] != "OPEN"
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
    sid, *_ = ready; setting("POST_BY_HAND_H", "168"); more(sid, 1, h=2); told = []; monkeypatch.setattr(NT, "_deliver_now", lambda r: told.append(r["episode_id"]) or True); at = lambda h: SH.hand_cards(TR.NOW + TR.H(h))
    at(23); assert told == []
    at(25); at(25.5); assert told == [sid]; at(27); assert told == [sid]      # the second film's day came two hours later: one message a day speaks for both
    at(95); assert told == [sid]; at(97); at(99); at(130); at(160); assert told == [sid, sid]
    setting("PAUSED", "TRUE"); core.store().update("Owner_Actions", "id", cards(sid)[0]["id"], {"count": "", "last_at": ""}); at(161); assert told == [sid, sid]      # nobody is pressed in a pause

TWO = "Second_1234"
@pytest.mark.parametrize("first,second,film_is", [({}, {}, VID), ({}, {"size": 4321}, TWO), ({}, {"how": "public"}, TWO), ({"size": 4321}, {"how": "public"}, TWO), ({"how": "public"}, {"how": "public"}, VID)],
                         ids=["the one put up first", "the one that is our file", "the one everybody sees already", "public goes before our file", "both public: the first"])
def test_of_two_videos_with_its_title_one_is_the_film_at_once_and_the_other_gets_the_copy_card(ready, monkeypatch, first, second, film_is):
    """Help desk 4, 24 Dec 2026: the same film twice; nothing is won by waiting."""
    monkeypatch.setattr(PUB, "drive_size", lambda fid: 4321); sid, channel, sent = ready; private(channel, title(sid), **first); private(channel, title(sid), vid=TWO, at=UP + TR.H(1), **second); other = {VID: TWO, TWO: VID}[film_is]; was = PUB._fake_get("youtube", other)
    SH.posted_by_hand(LATER); REL.settle(LATER); SHOWN.copies(LATER + TR.H(9)); c, = copies(); assert row(sid)["status"] == "POSTED" and row(sid)["yt_id"] == film_is and "yt_upload" not in sent and other in c["text"] and PUB._fake_get("youtube", other) == was

# ------------------------------------------------------------------ no state of this road waits without an end (help desk 4, 24 Dec 2026)
def ends(sid, own=VID):
    """Seven days after its card the pipeline puts the film up itself, and it goes out."""
    for h in (5, 60, 169, 170, 175): SH.posted_by_hand(TR.NOW + TR.H(h)); REL.settle(TR.NOW + TR.H(h))
    return row(sid)["status"] == "POSTED" and row(sid)["yt_id"] not in ("", own)

def test_its_title_on_a_video_of_another_length_is_told_and_ends_after_seven_days(ready):
    sid, channel, sent = ready; private(channel, title(sid)); LONG[VID] = 12.0; SH.posted_by_hand(LATER); t = cards(sid)[0]["text"].splitlines()[-1]; assert VID in t and "as long" in t
    LONG.clear(); LONG[VID] = 12.0; assert ends(sid) and sent.count("yt_upload") == 1 and PUB.yt_read(VID)["privacy"] == "private"

@pytest.mark.parametrize("typed", ["https://youtu.be/Nowhere_123", "later", "https://youtu.be/" + VID], ids=["no such video", "no address", "a video of another length"])
def test_an_address_in_its_row_that_is_not_the_film_ends_too(ready, typed):
    sid, channel, sent = ready; private(channel, "VID 1"); LONG[VID] = 12.0; core.store().update("Specials", "id", sid, {"yt_id": typed}); assert ends(sid) and sent.count("yt_upload") == 1

def test_an_address_nobody_could_look_up_holds_the_upload_back(ready, monkeypatch):
    sid, channel, sent = ready; core.store().update("Specials", "id", sid, {"yt_id": "https://youtu.be/" + VID}); monkeypatch.setattr(SHOWN, "_ask", lambda ids: None); SH.posted_by_hand(WEEK); assert row(sid)["status"] == SH.HAND_WAITS

def test_put_up_as_unlisted_it_is_the_film_like_a_private_one(ready):
    sid, channel, sent = ready; private(channel, title(sid), how="unlisted"); SH.posted_by_hand(LATER); REL.settle(LATER); assert row(sid)["yt_id"] == VID and PUB.yt_read(VID)["privacy"] == "public" and PUB.yt_read(VID)["description"] and "yt_upload" not in sent

def test_our_file_public_under_another_title_is_the_film_and_no_second_one_is_sent(sized):
    sid, channel, sent = sized; private(channel, "My film", size=OWN, how="public"); SH.posted_by_hand(LATER); assert row(sid)["status"] == "POSTED" and row(sid)["yt_id"] == VID and PUB.yt_read(VID)["description"] == ""

@pytest.mark.parametrize("name", ["title", "VID 1"])
def test_a_video_youtube_never_finishes_reading_holds_it_for_a_day_and_no_longer(sized, name):
    sid, channel, sent = sized; private(channel, title(sid) if name == "title" else name, size=OWN, at=WEEK - TR.H(2)); LONG[VID] = 0.0
    SH.posted_by_hand(WEEK); REL.settle(WEEK); assert row(sid)["status"] == SH.HAND_WAITS and "yt_upload" not in sent
    for h in (24, 25, 30): SH.posted_by_hand(WEEK + TR.H(h)); REL.settle(WEEK + TR.H(h))
    assert sent.count("yt_upload") == 1 and row(sid)["status"] == "POSTED" and row(sid)["yt_id"] != VID

def test_a_film_that_waits_for_a_person_does_not_leave_the_ladder(ready, setting):
    """After the ladder's window its file could be put up and was never taken: neither opened nor sent by the pipeline."""
    sid, channel, _s = ready; late = TR.NOW + TR.H(24 * 40); setting("PAUSED", "TRUE"); LAD.read(late); setting("PAUSED", "FALSE"); private(channel, title(sid)); assert LAD.row(sid)["state"] == "MADE" and SH.posted_by_hand(late) == 1

def test_one_video_that_may_be_two_films_is_told_on_both_cards(ready):
    sid, channel, _s = ready; more(sid, 1, h=1); core.store().update("Specials", "id", "SHX1", {"sec": row(sid)["sec"]}); private(channel, "VID 1"); assert SH.posted_by_hand(LATER) == 0
    assert all(VID in cards(x)[0]["text"] for x in (sid, "SHX1"))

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

# ------------------------------------------------------------------ no film is ever on YouTube twice (help desk 4, 24 Dec 2026: YouTube holds copies back, by channel)
WEEK = TR.NOW + TR.H(169)
def public(channel): return [v for v, *_ in channel if PUB.yt_read(v)["privacy"] == "public"]
def copies(): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key")).endswith("|copy")]

@pytest.fixture
def both(ready, monkeypatch):
    """After seven days the pipeline uploads the film itself, and in those very minutes a person puts the file up."""
    sid, channel, sent = ready; real = PUB.yt_upload
    def up(*a, **k): vid = real(*a, **k); channel.append((vid, title(sid), core.iso(WEEK))); private(channel, title(sid)); LONG.update({vid: float(row(sid)["sec"]), VID: float(row(sid)["sec"])}); return vid
    monkeypatch.setattr(PUB, "yt_upload", up); return ready

@pytest.mark.parametrize("book", ["TRUE", "FALSE"])      # the upload ledger, on and off
@pytest.mark.parametrize("gate", ["TRUE", "FALSE"])
def test_a_person_and_the_pipeline_put_it_up_in_the_same_minutes_and_one_opens(both, setting, monkeypatch, gate, book):
    sid, channel, sent = both; setting("ANTI_MYTH_ON", book); setting("HD_GATE_ON", gate); gone = []; monkeypatch.setattr(PUB.requests, "delete", lambda *a, **k: gone.append(a)); SH.posted_by_hand(WEEK); REL.settle(WEEK); own = next(v for v, *_ in channel if v != VID)
    assert sent.count("yt_upload") == 1 and public(channel) == [VID] and row(sid)["yt_id"] == VID and gone == []      # the person's is the one that opens, the other stays private: nothing is deleted without a card
    for h in range(1, 60, 6): SH.posted_by_hand(WEEK + TR.H(h)); REL.settle(WEEK + TR.H(h)); SHOWN.copies(WEEK + TR.H(h))
    assert public(channel) == [VID] and sent.count("yt_upload") == 1 and [own in c["text"] for c in copies()] == [True] and gone == []

@pytest.mark.parametrize("gate", ["TRUE", "FALSE"])
def test_the_pipelines_own_late_upload_opens_whatever_the_hd_cell_says(ready, setting, gate):
    sid, _c, sent = ready; setting("HD_GATE_ON", gate); SH.posted_by_hand(WEEK); REL.settle(WEEK); assert sent.count("yt_upload") == 1 and row(sid)["status"] == "POSTED" and PUB.yt_read(row(sid)["yt_id"])["privacy"] == "public"

def test_a_file_put_up_as_private_opens_with_the_hd_cell_off_too(ready, setting):
    sid, channel, sent = ready; setting("HD_GATE_ON", "FALSE"); private(channel, title(sid)); SH.posted_by_hand(LATER); REL.settle(LATER); assert public(channel) == [VID] and row(sid)["status"] == "POSTED" and core.S("UPLOAD_LOCK") == "off" and "yt_upload" not in sent

@pytest.mark.parametrize("book", ["TRUE", "FALSE"])
@pytest.mark.parametrize("gate", ["TRUE", "FALSE"])
def test_a_job_that_dies_right_after_its_late_upload_opens_that_one_and_sends_no_other(ready, monkeypatch, setting, gate, book):
    monkeypatch.setattr(REL, "now_utc", lambda: WEEK)      # "being sent since" is stamped by the real clock: on 30 Dec 2026 that caught up with the test's own hours, and it went red by the calendar
    sid, channel, sent = ready; setting("HD_GATE_ON", gate); setting("ANTI_MYTH_ON", book); real = SH.one_of_two; monkeypatch.setattr(SH, "one_of_two", lambda *a: (_ for _ in ()).throw(KeyboardInterrupt())); SH.posted_by_hand(WEEK)
    with pytest.raises(KeyboardInterrupt): REL.settle(WEEK)
    monkeypatch.setattr(SH, "one_of_two", real); own = "FAKE_" + sid + ".mp4"; channel.append((own, title(sid), core.iso(WEEK))); LONG[own] = float(row(sid)["sec"])
    for h in (3, 5): REL.settle(WEEK + TR.H(h)); assert row(sid)["status"] != "POSTED" and sent.count("yt_upload") == 1      # it may still be at work: left alone
    for h in (1, 2, 3): REL.settle(WEEK + TR.H(REL.SENDING_H + h))
    assert sent.count("yt_upload") == 1 and row(sid)["status"] == "POSTED" and PUB.yt_read(row(sid)["yt_id"])["privacy"] == "public"

def test_a_copy_put_up_after_the_film_is_out_is_told_once_and_never_taken_for_another_film(ready, setting):
    sid, channel, sent = ready; setting("POST_BY_HAND_H", "168"); more(sid, 1, h=1); core.store().update("Specials", "id", "SHX1", {"sec": row(sid)["sec"]}); private(channel, title(sid)); SH.posted_by_hand(LATER); REL.settle(LATER); assert row(sid)["status"] == "POSTED"
    private(channel, SH.file_name(title(sid))[:-4], vid="Second_1234"); LONG["Second_1234"] = float(row(sid)["sec"]); at = LATER + TR.H(9)
    for h in range(0, 30, 5): SH.posted_by_hand(at + TR.H(h)); REL.settle(at + TR.H(h)); SHOWN.copies(at + TR.H(h))
    assert public(channel) == [VID] and row("SHX1")["status"] == SH.HAND_WAITS and len(copies()) == 1 and "Second_1234" in copies()[0]["text"] and "delete" in copies()[0]["text"].lower()
    channel.pop(0); SHOWN.copies(at + TR.H(40)); assert copies()[0]["status"] != "OPEN"      # deleted: its card leaves by itself

@pytest.mark.parametrize("status", [SH.TRIAL_KEPT, "FILE_HELD (film_verdict)"], ids=["the trial film", "refused by the judge"])
def test_the_trial_film_and_a_refused_one_reach_no_channel_ever(ready, status):
    sid, channel, sent = ready; core.store().update("Specials", "id", sid, {"status": status}); PD.record(sid, "fail", {}, row(sid)["sha"], "v"); REL.approved(sid); SPC.approve(sid)
    for h in (1, 100, 169, 300): SH.posted_by_hand(TR.NOW + TR.H(h)); REL.settle(TR.NOW + TR.H(h))
    assert sent == [] and row(sid)["status"] == status

def test_a_film_whose_file_is_on_the_channel_gets_no_other_file(ready):
    from whatifs import storyrun as STR
    sid, channel, _s = ready; private(channel, title(sid)); SH.posted_by_hand(LATER); core.store().update("Ladder", "id", sid, {"footage": "drive:x"}); was = row(sid); r = STR.remix(sid); assert not r["ok"] and "channel" in r["why"] and row(sid) == was and STR.again(sid, "the rows: look_ok is a no") == "" and row(sid) == was

# ------------------------------------------------------------------ how many may wait (help desk 4, 24 Dec 2026): two until one film had YouTube's first test, then five, and a hit's follow-up two more
def seen(v48, sid="SHOLD", at=None):
    """A film of this channel that has been out for days, and its public views at 48 hours."""
    t = core.iso(at or TR.NOW - TR.H(24 * 4)); core.store().append("Specials", [{"ts": t, "id": sid, "kind": "short", "format": "D", "slate": ST.MARK + sid, "title": sid, "made": t, "status": "POSTED", "yt_id": "y" + sid}]); core.store().append("Monitor48", [{"yt_id": "y" + sid, "kind": "short", "video_key": sid, "published": t, "v48": v48}])
def waiting(sid, n, **k): core.store().append("Specials", [dict(row(sid), id=f"SHW{i}", **k) for i in range(n)])
def may(): return PD.may_start("short", LATER, form="D")
def hit(v48=9000):
    seen(v48); core.store().append("Breakout_Queue", [{"ts": core.iso(TR.NOW - TR.H(24)), "video_key": "SHOLD", "status": "APPROVED", "plan": "1 more", "premise": "What if the win?"}])

@pytest.mark.parametrize("status", [SH.HAND_WAITS, "UPLOAD_WAITING (another film of ours went public less than 20 h ago)"], ids=["for a person", "for its hour"])
def test_on_a_channel_nobody_was_shown_two_finished_films_wait_and_no_third_is_paid(film, status):
    sid, *_ = film; assert may()[0]; waiting(sid, 1, status=status); ok, why = may(); assert not ok and "900" in why and PD.skipped(why) == "by_hand"
    seen(120); assert not may()[0]; seen(899, "SHB"); assert not may()[0]
    seen(900, "SHC"); assert may()[0]; waiting(sid, 4); ok, why = may(); assert not ok and "by hand" in why      # the first film that passed 900: from now on up to five

def test_a_film_held_for_its_kids_mark_is_none_of_the_two_that_may_wait(ready, monkeypatch, setting):
    """Row L52: it stays private for good, so it may never stand in the way of the next one."""
    setting("JUDGE_FROM", core.iso(TR.NOW - TR.H(24))); sid, channel, _s = ready; private(channel, title(sid)); SH.posted_by_hand(LATER); monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {"drift": {"kids": True}})
    for h in (0, 3, 9, 30): REL.settle(LATER + TR.H(h)); SHOWN.look(LATER + TR.H(h))
    assert PUB.yt_read(VID)["privacy"] == "private" and may()[0]; waiting(sid, 1, status=SH.HAND_WAITS, yt_id=""); assert may()[0]      # the held one and one that waits: the next still starts
    core.store().append("Specials", [dict(row("SHW0"), id="SHW9")]); assert not may()[0]
    assert [c["dedupe_key"] for c in core.store().rows("Owner_Actions") if VID in str(c.get("dedupe_key"))] == [f"kids|{VID}", f"hdblock|{VID}"]      # its two cards of the gate, and none of the look two hours later
    assert SHOWN.may_follow(LATER + TR.H(1))[0]      # nor does the next one wait two days for viewers it cannot have

@pytest.mark.parametrize("v48", ["", "a lot"], ids=["no number", "no number one can read"])
def test_views_nobody_can_read_have_not_passed(film, v48):
    sid, *_ = film; waiting(sid, 1); seen(v48); assert not may()[0]

def test_a_film_of_the_old_channel_counts_for_nothing(film, setting):
    sid, *_ = film; waiting(sid, 1); setting("JUDGE_FROM", core.iso(TR.NOW - TR.H(24))); seen(50000); assert not may()[0]

def test_a_table_that_cannot_be_read_is_no_yes_and_is_said_once(film, monkeypatch):
    sid, *_ = film; waiting(sid, 1); real = type(core.store()).rows; said = []; monkeypatch.setattr(SH, "log", lambda m, *a, **k: said.append(m)); SH._NO_48.clear()
    monkeypatch.setattr(type(core.store()), "rows", lambda self, tab, *a, **k: (_ for _ in ()).throw(OSError("no line")) if tab == "Monitor48" else real(self, tab, *a, **k)); assert not may()[0] and not may()[0] and len([m for m in said if "48 hours" in m]) == 1

def test_nobody_puts_a_file_up_for_thirty_days_and_films_still_go_out(ready, setting):
    """Two that wait never stop the channel for good (help desk 4, 24 Dec 2026): from the first film on a person is away; a new film is made whenever one may start. The month's top of ten Shorts (25 Dec 2026) is not what is asked here."""
    setting("SHORTS_BESIDE_LONG", "31"); setting("PUBLIC_GAP_H", "20"); sid, channel, sent = ready; n = 0; out = {}
    for h in range(6, 24 * 30 + 1, 6):
        now = TR.NOW + TR.H(h)
        if h % 24 == 0 and SH.hand_full() == "":
            n += 1; t = core.iso(now); x = f"SHA{n:02d}"; core.store().append("Specials", [dict(row(sid), id=x, ts=t, made=t, title=f"What if number {n} came to your door", script=f"The words of film {n}.", status=SH.HAND_WAITS, yt_id="", ig="", fb="")]); core.store().append("Ladder", [{"id": x, "topic": x, "state": "MADE"}])
            PD.record(x, "pass", {}, row(x)["sha"], "v"); SH.hand_cards(now); core.store().update("Owner_Actions", "id", cards(x)[0]["id"], {"created": t})
        SH.posted_by_hand(now); REL.settle(now)
        for r in core.store().rows("Specials"):
            if r["status"] == "POSTED" and r["id"] not in out: out[r["id"]] = h / 24
    days = sorted(out.values()); gap = max(b - a for a, b in zip([0] + days, days + [30])); print("AWAY", len(days), "films public on days", days, "longest silence", gap); assert len(days) >= 6 and gap <= 8 and sent.count("yt_upload") == len(days)

def test_a_hits_follow_up_starts_while_five_wait_and_two_at_most(film, quick, setting):      # noqa: F811
    from whatifs import push as PU
    sid, *_ = film; setting("HIT_DAILY_ON", "TRUE"); setting("SCENE_FELT_OK", "TRUE"); hit(); waiting(sid, 4); assert not may()[0]; r = TR.go(now=TR.NOW + TR.H(24)); assert r["ok"] and row(r["id"])["follow_of"] == "SHOLD" and row(r["id"])["status"] == SH.HAND_WAITS, r
    assert PD.may_start("short", LATER, form="D", follow=True)[0]; core.store().append("Specials", [dict(row(r["id"]), id="SHF2")]); n = len(quick); r3 = TR.go(now=TR.NOW + TR.H(72)); assert not r3["ok"] and r3["skipped"] == "by_hand" and len(quick) == n      # five and two: nothing starts

def test_a_follow_up_opens_before_an_older_film_that_is_ready_the_same_day(ready, setting):
    sid, channel, _s = ready; setting("PUBLIC_GAP_H", "20"); seen(9000); x, = more(sid, 1, h=2); core.store().update("Specials", "id", x, {"follow_of": "SHOLD"}); private(channel, title(sid)); private(channel, title(x), vid="Second_1234"); LONG.update({VID: float(row(sid)["sec"]), "Second_1234": 33.0})
    at = TR.NOW + TR.H(8); SH.posted_by_hand(at); REL.settle(at); assert public(channel) == ["Second_1234"]
    for h in range(12, 60, 4): REL.settle(TR.NOW + TR.H(h))
    assert sorted(public(channel)) == sorted([VID, "Second_1234"])

# ------------------------------------------------------------------ a film a person posted whole is never written to (help desk 4, 24 Dec 2026: film 1 is posted without any touch of the API, film 2 the new way, and their first days are laid side by side)
WRITES = {"yt_set_paid": (True,), "yt_set_label": (True,), "yt_thumbnail": ("c.jpg",), "yt_captions": ("c.srt",), "yt_playlist": ("What if",), "yt_finish": ({"tags": ["a"]},), "yt_comment": ("Which door?",), "yt_set_title": ("Another title",), "yt_set_description": ("Another text",), "yt_add_hashtags": (["#whatif"],)}
NOT_DONE = {"yt_add_hashtags": "person"}      # its word for "not done" (publish._hands_off); the others answer with nothing

@pytest.fixture
def whole(film):
    """The film as a person posted it: public, with everything on it."""
    sid, channel, sent = film; PD.sweep(TR.NOW, only=sid); channel.append((VID, title(sid), core.iso(UP))); PUB._fake_put("youtube", VID, sent={"snippet": {"title": title(sid), "description": "his text", "tags": [], "categoryId": "22"}, "status": {"privacyStatus": "public"}}); SH.posted_by_hand(LATER); return sid

@pytest.mark.parametrize("name", sorted(WRITES))
def test_nothing_writes_to_a_film_a_person_posted_whole(whole, monkeypatch, name):
    put = []; monkeypatch.setattr(PUB, "_fake_put", lambda *a, **k: put.append(a)); not_done = lambda: (getattr(PUB, name)(VID, *WRITES[name]) or None) == NOT_DONE.get(name)
    assert not_done() and put == []
    core.store().replace("Release_Sheet", []); assert not_done() and put == []      # the trial film: posted by hand, no record of a release

def test_a_film_the_pipeline_opened_is_written_to_as_before(ready):
    sid, channel, _s = ready; private(channel, title(sid)); SH.posted_by_hand(LATER); REL.settle(LATER); assert row(sid)["status"] == "POSTED" and PUB.yt_set_label(VID, True) and PUB.yt_set_title(VID, "Another title") and PUB.yt_comment(VID, "Which door?")

def test_the_days_after_it_leave_the_whole_film_as_it_is(whole, monkeypatch, setting):
    monkeypatch.setattr(REL, "probe", lambda p: {"w": 360, "h": 640, "sec": 40.0, "fps": 30.0}); setting("PAUSED", "FALSE"); setting("SHORT_OWN_COMMENT_ON", "TRUE"); put = []; real = PUB._fake_put; monkeypatch.setattr(PUB, "_fake_put", lambda p, v, **k: put.append((v, k)) or real(p, v, **k))
    for h in (1, 5, 24, 30): REL.settle(LATER + TR.H(h)); SH.posted_by_hand(LATER + TR.H(h)); LAD.own_comment(LATER + TR.H(h))
    assert [x for x in put if x[0] == VID] == [] and row(whole)["status"] == "POSTED"

def test_every_function_that_changes_a_video_asks_first():
    """A new one must ask too. Not asked: what takes a film back, and the first words of a private one."""
    free = {"yt_upload", "yt_dress", "yt_set_privacy", "yt_schedule", "yt_reply"}; found = {n for n, f in vars(PUB).items() if n.startswith("yt_") and callable(f) and re.search(r"requests\.(put|post|delete)\(", inspect.getsource(f))}
    assert found - free == set(WRITES) and all(hasattr(getattr(PUB, n), "__wrapped__") for n in WRITES)

# ------------------------------------------------------------------ put up AND scheduled in Studio (1 Jan 2027): the hour a person set there stands
def _scheduled(monkeypatch, channel, sid, hours):
    at = core.iso(LATER + TR.H(hours)); private(channel, title(sid))
    rec = PUB._fake_get("youtube", VID); PUB._fake_put("youtube", VID, sent={**rec["sent"], "status": {**rec["sent"]["status"], "publishAt": at}}); ask = SHOWN._ask
    monkeypatch.setattr(SHOWN, "_ask", lambda ids: {v: {**x, "status": {**x["status"], **({"publishAt": p} if (p := (PUB._fake_get("youtube", v).get("sent") or {}).get("status", {}).get("publishAt")) else {})}} for v, x in ask(ids).items()}); return at

def test_a_short_scheduled_in_studio_keeps_its_hour_and_is_ours_once_it_is_public(ready, monkeypatch):
    """It was taken for a plain private file: its schedule was removed and it was public at once, twenty days early."""
    sid, channel, sent = ready; at = _scheduled(monkeypatch, channel, sid, 24 * 20)
    for h in (0, 1, 24 * 9): SH.posted_by_hand(LATER + TR.H(h)); REL.settle(LATER + TR.H(h)); SH.hand_cards(LATER + TR.H(h)); got = PUB.yt_read(VID); assert got["privacy"] == "private" and got["publish_at"] == at and sent == []
    assert (row(sid)["status"], row(sid)["yt_id"]) == (SH.HAND_WAITS, VID) and [c["status"] != "OPEN" for c in cards(sid)] == [True] and SH.on_way(rows_(), LATER) == []      # nobody is reminded, and it stands in no other film's way
    PUB._fake_put("youtube", VID, sent={**PUB._fake_get("youtube", VID)["sent"], "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}}); then = LATER + TR.H(24 * 20 + 1)
    assert SH.posted_by_hand(then) == 1 and row(sid)["status"] == "POSTED"; REL.settle(then); assert sorted(sent) == ["fb_reel", "ig_reel"]

def test_one_whose_hour_in_studio_passed_and_that_is_still_private_goes_on_as_before(ready, monkeypatch):
    sid, channel, sent = ready; _scheduled(monkeypatch, channel, sid, 1); assert SH.posted_by_hand(LATER) == 1 and row(sid)["yt_id"] == VID
    assert SH.posted_by_hand(LATER + TR.H(2)) == 1; REL.settle(LATER + TR.H(2)); assert row(sid)["status"] == "POSTED" and "yt_upload" not in sent

def test_scheduled_before_its_card_was_sent_it_gets_no_card(film, monkeypatch):
    sid, channel, _s = film; PD.sweep(TR.NOW, only=sid); _scheduled(monkeypatch, channel, sid, 24 * 20); assert SH.posted_by_hand(LATER) == 1 and SH.hand_cards(LATER) == 0 and cards(sid) == [] and row(sid)["status"] == SH.HAND_WAITS
