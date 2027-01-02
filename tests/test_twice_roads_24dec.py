"""Row L41 (24 Dec 2026): the roads on which one film could still go up twice, after "No film is ever on YouTube twice". Offline."""
import pytest
from whatifs import core, publicdoor as PD, publish as PUB, release as REL, shorts2 as SH
from tests import test_story_run as TR
from tests.test_story_run import quick, road      # noqa: F401 - fixtures
from tests.test_ownhand_24dec import LATER, LONG, VID, WEEK, both, film, judge, put_up, public, ready, row, title      # noqa: F401 - fixtures

def counts(sent): return {n: sent.count(n) for n in ("yt_upload", "ig_reel", "fb_reel")}
ONCE = {"yt_upload": 0, "ig_reel": 1, "fb_reel": 1}

def test_a_sheet_put_back_to_the_days_a_film_waited_posts_no_second_reel(ready):
    """Its row "a person put it up" was in the older copy, what went out since was not: YouTube's film was known and the Reels went out again."""
    sid, channel, sent = ready; put_up(channel, title(sid)); SH.posted_by_hand(LATER); old = {t: core.store().rows(t) for t in ("Specials", REL.TAB, "Ladder", "HD_Wait", PUB.LEDGER, "Feature_Ledger")}
    REL.settle(LATER); assert public(channel) == [VID] and counts(sent) == ONCE
    for t, rs in old.items(): core.store().replace(t, rs)
    for h in (30, 60, 90): SH.posted_by_hand(LATER + TR.H(h)); REL.settle(LATER + TR.H(h))
    assert counts(sent) == ONCE and row(sid)["yt_id"] == VID and row(sid)["status"] == "POSTED"

def test_a_sheet_put_back_to_before_the_pipelines_own_upload_posts_no_second_reel(ready):
    sid, channel, sent = ready; SH.posted_by_hand(WEEK); old = {t: core.store().rows(t) for t in ("Specials", REL.TAB, "Ladder", "HD_Wait", PUB.LEDGER, "Feature_Ledger")}
    REL.settle(WEEK); own = row(sid)["yt_id"]; assert own and counts(sent) == dict(ONCE, yt_upload=1); channel.append((own, title(sid), core.iso(WEEK))); LONG[own] = float(row(sid)["sec"])
    for t, rs in old.items(): core.store().replace(t, rs)
    for h in (30, 60, 90): SH.posted_by_hand(WEEK + TR.H(h)); REL.settle(WEEK + TR.H(h))
    assert counts(sent) == dict(ONCE, yt_upload=1) and row(sid)["yt_id"] == own

def test_the_films_own_file_posted_public_under_another_title_is_the_film(ready):
    """YouTube names the file it got (row L54): its own name proves it, public or private. Nothing is asked and no second copy goes up."""
    sid, channel, sent = ready; name = SH.file_name(SH._hand_title(row(sid))); channel.append((VID, "Shoes that remember", core.iso(LATER))); LONG[VID] = float(row(sid)["sec"])
    PUB._fake_put("youtube", VID, sent={"snippet": {"title": "Shoes that remember"}, "status": {"privacyStatus": "public"}}, file={"name": name})
    SH.posted_by_hand(WEEK); REL.settle(WEEK); assert "yt_upload" not in sent and row(sid)["yt_id"] == VID and row(sid)["status"] == "POSTED"

@pytest.mark.parametrize("sec", [0.0, None], ids=["not processed yet", "not read"])
def test_a_file_whose_length_youtube_has_not_read_yet_is_waited_for(ready, sec):
    """Put up minutes before the pipeline's own turn: it was taken by its title alone, without a fingerprint, and the public door stayed shut for good."""
    sid, channel, sent = ready; SH.posted_by_hand(WEEK); put_up(channel, title(sid), how="private"); LONG[VID] = sec; channel[-1] = (*channel[-1][:2], core.iso(WEEK - TR.H(1))); REL.settle(WEEK); assert "yt_upload" not in sent and not row(sid)["yt_id"]
    LONG[VID] = float(row(sid)["sec"]); REL.settle(WEEK + TR.H(1)); assert public(channel) == [] and row(sid)["status"] == SH.HAND_WAITS and sent == []      # QUIET1: he opens it, no program does
    PUB._fake_put("youtube", VID, sent={**PUB._fake_get("youtube", VID)["sent"], "status": {"privacyStatus": "public"}}); SH.posted_by_hand(WEEK + TR.H(2)); REL.settle(WEEK + TR.H(2)); assert public(channel) == [VID] and row(sid)["yt_id"] == VID and counts(sent) == ONCE

@pytest.mark.parametrize("on_channel", [True, False])
def test_the_channel_is_asked_also_when_the_film_is_on_instagram_already(ready, monkeypatch, on_channel):
    """YouTube's answer was lost, Instagram went out, and after three days the ledger's row is too old to count: the channel itself was not asked, for "something of it is out"."""
    sid, channel, sent = ready; SH.posted_by_hand(WEEK); REL._save(sid, "youtube", WEEK, state=REL.RETRY); REL._save(sid, "instagram", WEEK, state=REL.DONE, native_id="IG7", checked=core.iso(WEEK)); core.store().update("Specials", "id", sid, {"ig": "IG7"})
    if on_channel: PUB._fake_put("youtube", "Lost_video1", sent={"snippet": {"title": title(sid)}, "status": {"privacyStatus": "public"}}); channel.append(("Lost_video1", title(sid), core.iso(WEEK))); LONG["Lost_video1"] = float(row(sid)["sec"])
    REL.settle(WEEK + TR.H(80)); assert counts(sent) == {"yt_upload": 0 if on_channel else 1, "ig_reel": 0, "fb_reel": 1} and (row(sid)["yt_id"] == "Lost_video1") is on_channel      # Facebook still gets its first

def test_a_row_copied_by_hand_under_another_id_is_not_a_second_film(ready):
    sid, channel, sent = ready; put_up(channel, title(sid)); SH.posted_by_hand(LATER); REL.settle(LATER); assert counts(sent) == ONCE
    two = dict(row(sid), id="SHCOPY", status="APPROVED", yt_id="", ig="", fb=""); core.store().append("Specials", [two]); PD.record("SHCOPY", "pass", {}, two["sha"], "v"); REL.queue("SHCOPY", LATER)
    for h in (30, 60, 90): REL.settle(LATER + TR.H(h))
    assert counts(sent) == ONCE and not row("SHCOPY")["ig"] and not row("SHCOPY")["yt_id"]

def test_a_release_record_wiped_by_hand_is_not_a_film_that_never_went_out(ready):
    """The film's own row still names what is out; its lines on tab Release_Sheet are gone, one of them or all."""
    sid, channel, sent = ready; put_up(channel, title(sid)); SH.posted_by_hand(LATER); REL.settle(LATER); assert counts(sent) == ONCE
    core.store().replace(REL.TAB, [dict(r, checked="", state=REL.OPEN) for r in core.store().rows(REL.TAB) if r["platform"] == "youtube"]); REL.short(sid, now=LATER + TR.H(1)); assert counts(sent) == ONCE and row(sid)["ig"] and row(sid)["fb"]
    core.store().replace(REL.TAB, []); core.store().update("Specials", "id", sid, {"status": "APPROVED"}); REL.queue(sid, LATER)
    for h in (30, 60): REL.settle(LATER + TR.H(h))
    assert counts(sent) == ONCE and row(sid)["yt_id"] == VID and row(sid)["ig"] and row(sid)["fb"]

@pytest.mark.parametrize("by_hand", [False], ids=["put up by the pipeline"])      # QUIET1: what a person put up is opened by himself alone
def test_a_wiped_record_of_a_film_that_is_still_private_is_opened_and_not_called_finished(ready, monkeypatch, by_hand):
    """YouTube did not take the change to public yet, and then the film's line was wiped: it is opened later, never sent again and never called finished while nobody sees it."""
    from whatifs import hdgate as HG
    sid, channel, sent = ready; t = LATER if by_hand else WEEK; opens = HG.go_public
    if by_hand: put_up(channel, title(sid))
    SH.posted_by_hand(t); monkeypatch.setattr(HG, "go_public", lambda *a, **k: (False, "not set")); REL.settle(t); vid = row(sid)["yt_id"]; n = sent.count("yt_upload"); assert vid and n == (0 if by_hand else 1) and PUB.yt_read(vid)["privacy"] == "private"
    if not by_hand: channel.append((vid, title(sid), core.iso(t))); LONG[vid] = float(row(sid)["sec"])
    core.store().replace(REL.TAB, [r for r in core.store().rows(REL.TAB) if r["platform"] != "youtube"]); core.store().update("Specials", "id", sid, {"status": "APPROVED"}); REL.queue(sid, t); monkeypatch.setattr(HG, "go_public", opens)
    REL.short(sid, now=t + TR.H(1)); y = next(r for r in REL.records(sid) if r["platform"] == "youtube"); assert y["native_id"] == vid and y["state"] != REL.DONE; HG.tick(t + TR.H(3)); REL.settle(t + TR.H(4)); assert PUB.yt_read(vid)["privacy"] == "public" and sent.count("yt_upload") == n and row(sid)["yt_id"] == vid and (sent.count("ig_reel"), sent.count("fb_reel")) == (1, 1)

# ------------------------------------------------------------------ his reader's two gaps (25 Dec 2026)
def _public(channel, sid):
    channel.append((VID, title(sid), core.iso(WEEK))); PUB._fake_put("youtube", VID, sent={"snippet": {"title": title(sid)}, "status": {"privacyStatus": "public"}}); LONG[VID] = float(row(sid)["sec"])

def test_a_film_a_person_posts_public_after_its_card_ran_out_still_gets_its_reels(ready):
    """Its days were over and it stood in the queue (APPROVED): found public, it looked like an older Sheet, and Instagram and Facebook were left out for good. They are asked, and they have none."""
    sid, channel, sent = ready; SH.posted_by_hand(WEEK); assert row(sid)["status"] == "APPROVED"; _public(channel, sid); core.set_setting("IG_TRIAL_REELS_ON", "FALSE")      # as shipped
    for h in (0, 1): REL.settle(WEEK + TR.H(h))
    r = row(sid); assert counts(sent) == ONCE and (r["status"], r["yt_id"]) == ("POSTED", VID) and r["ig"] and r["fb"]

def test_a_sheet_put_back_to_the_hour_an_address_was_typed_posts_no_second_reel(ready):
    """The same by the other way a person's video gets on record: its address typed into the row of a film that stood in the queue."""
    sid, channel, sent = ready; SH.posted_by_hand(WEEK); put_up(channel, "VID 1"); core.store().update("Specials", "id", sid, {"yt_id": VID}); old = {t: core.store().rows(t) for t in ("Specials", REL.TAB, "Ladder", "HD_Wait", PUB.LEDGER, "Feature_Ledger")}
    REL.settle(WEEK); assert counts(sent) == ONCE
    for t, rs in old.items(): core.store().replace(t, rs)
    for h in (30, 60, 90): SH.posted_by_hand(WEEK + TR.H(h)); REL.settle(WEEK + TR.H(h))
    assert counts(sent) == ONCE and row(sid)["yt_id"] == VID and row(sid)["status"] == "POSTED"

@pytest.mark.parametrize("trials", ["TRUE", "FALSE"])
def test_with_trial_reels_on_his_film_still_reaches_instagram_once_and_as_an_ordinary_reel(ready, monkeypatch, setting, trials):
    """Meta does not say whether a Trial Reel is on its list. His film's Reel is never one, so the list can be believed: it goes out at once, and no second one after a Sheet put back."""
    setting("IG_TRIAL_REELS_ON", trials); monkeypatch.setattr(PUB, "trial_ok", lambda: trials == "TRUE"); sid, channel, sent = ready; put_up(channel, title(sid)); SH.posted_by_hand(LATER); old = {t: core.store().rows(t) for t in ("Specials", REL.TAB)}
    REL.settle(LATER); assert counts(sent) == ONCE and "trial_params" not in REL._js(REL._fresh(sid)["instagram"]["sent"], {})
    for t, rs in old.items(): core.store().replace(t, rs)
    for h in (1, 30): REL.settle(LATER + TR.H(h))
    assert counts(sent) == ONCE

def test_a_film_he_put_up_waits_for_a_platform_that_does_not_say_and_goes_out_once_it_does(ready, monkeypatch):
    sid, channel, sent = ready; put_up(channel, title(sid)); SH.posted_by_hand(LATER); monkeypatch.setitem(PUB.FAKE_FAULTS, "instagram", {"list": True}); REL.settle(LATER); assert counts(sent) == dict(ONCE, ig_reel=0)
    monkeypatch.setitem(PUB.FAKE_FAULTS, "instagram", {})
    for h in (1, 2, 30): REL.settle(LATER + TR.H(h))
    assert counts(sent) == ONCE and row(sid)["ig"] and row(sid)["fb"]

@pytest.mark.parametrize("answers", [True, False], ids=["it answers later", "it never answers"])
def test_a_platform_that_does_not_say_whether_the_reel_is_there_is_asked_for_a_day(ready, monkeypatch, answers):
    """No answer sends nothing; the question ends after a day, for a second Reel is worse than a missing one. Facebook, which answers, has its Reel at once."""
    sid, channel, sent = ready; SH.posted_by_hand(WEEK); _public(channel, sid); core.set_setting("IG_TRIAL_REELS_ON", "FALSE"); monkeypatch.setitem(PUB.FAKE_FAULTS, "instagram", {"list": True})
    for h in (0, 1, 23): REL.settle(WEEK + TR.H(h)); assert counts(sent) == dict(ONCE, ig_reel=0) and REL._fresh(sid)["instagram"]["state"] == REL.RETRY
    if answers: monkeypatch.setitem(PUB.FAKE_FAULTS, "instagram", {})
    for h in (23.5, 25, 40): REL.settle(WEEK + TR.H(h))
    assert counts(sent) == dict(ONCE, ig_reel=int(answers)) and REL._fresh(sid)["instagram"]["state"] == (REL.DONE if answers else REL.SKIPPED) and row(sid)["status"] == "POSTED"

def test_a_reel_is_known_by_its_words_and_an_error_or_a_full_page_is_no_no(monkeypatch):
    """Meta's own lists: GET <account>/media (caption) and GET <page>/video_reels (description), each from the hour the film was made."""
    import types
    core.set_setting("IG_TRIAL_REELS_ON", "FALSE"); got = {}; asked = []; monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "MH", lambda: {}); monkeypatch.setattr(PUB.requests, "get", lambda url, headers=None, params=None, timeout=0: asked.append((url, params)) or types.SimpleNamespace(json=lambda: got["now"]))
    got["now"] = {"data": [{"id": "1", "caption": "Another film"}, {"id": "2", "caption": "The  shoes\nremember "}, {"id": "3", "description": "The shoes remember"}, {"id": "4"}]}; at = core.parse_iso("2026-12-20T10:00:00Z")
    assert PUB.reel_there("instagram", ["x", "The shoes remember"], at) == "2" and PUB.reel_there("facebook", ["The shoes remember"], at) == "3" and PUB.reel_there("facebook", ["Rain"], at) == ""
    assert asked[0][0].endswith("/media") and asked[1][0].endswith("/video_reels") and all(q["since"] == int(at.timestamp()) - 3600 for _u, q in asked)
    for bad in ({"error": {"code": 190}}, {"data": [{"id": str(i), "caption": "x"} for i in range(50)]}):
        got["now"] = bad
        with pytest.raises(PUB.Unsure): PUB.reel_there("instagram", ["Rain"], at)
    got["now"] = {"data": []}; core.set_setting("IG_TRIAL_REELS_ON", "TRUE")      # Meta does not say whether a Trial Reel is on the list: not being there is no proof
    with pytest.raises(PUB.Unsure): PUB.reel_there("instagram", ["Rain"], at)

@pytest.mark.parametrize("typed", ["https://youtu.be/AbCdEfGh_-Z", "wrong address", VID], ids=["no such video", "no address at all", "hidden and of another length"])
def test_an_address_that_is_surely_not_the_film_holds_nothing_up(ready, typed):
    """A typing mistake in the row of a film that stood in the queue held it until its window was over, and nobody was told."""
    sid, channel, sent = ready; SH.posted_by_hand(WEEK); put_up(channel, "VID 1", how="private"); LONG[VID] = 12.0; core.store().update("Specials", "id", sid, {"yt_id": typed}); REL.settle(WEEK)
    r = row(sid); assert counts(sent) == dict(ONCE, yt_upload=1) and r["status"] == "POSTED" and r["yt_id"] not in ("", typed) and PUB.yt_read(VID)["privacy"] == "private"

def test_a_public_video_whose_address_was_typed_is_the_film(ready):
    """As the hand road takes it: a person says it is the film."""
    sid, channel, sent = ready; SH.posted_by_hand(WEEK); put_up(channel, "VID 1"); core.store().update("Specials", "id", sid, {"yt_id": VID}); REL.settle(WEEK)
    assert counts(sent) == ONCE and (row(sid)["status"], row(sid)["yt_id"]) == ("POSTED", VID)

def test_a_reel_that_went_out_under_the_storys_other_title_is_known(ready, monkeypatch):
    """After a rest the film goes out under its other title; an older Sheet names the first one."""
    from whatifs import storycold as COLD
    sid, channel, sent = ready; asked = []; own = title(sid); monkeypatch.setattr(COLD, "_stories", lambda: [(sid, {"title": own})]); monkeypatch.setattr(COLD, "_other_title", lambda st, t: "The other title")
    monkeypatch.setattr(PUB, "reel_there", lambda p, words, since: asked.append(words) or "R1"); core.store().update("Specials", "id", sid, {"title": "The other title"})
    r = row(sid); have = {p: {"state": REL.RETRY, "sent": '{"asked_since": "2026-12-30T14:30:00Z"}'} for p in ("instagram", "facebook")}; assert REL._there(r, have, WEEK) == {}
    assert len(asked) == 2 and all(any(own in w for w in ws) and any("The other title" in w for w in ws) for ws in asked)

def test_a_hidden_video_as_long_as_the_film_whose_address_was_typed_waits_for_the_person(ready):
    """QUIET1: before, the pipeline opened it."""
    sid, channel, sent = ready; SH.posted_by_hand(WEEK); put_up(channel, "VID 1", how="private"); core.store().update("Specials", "id", sid, {"yt_id": f"https://youtu.be/{VID}"}); REL.settle(WEEK)
    assert sent == [] and public(channel) == [] and row(sid)["status"] == SH.HAND_WAITS

@pytest.mark.parametrize("what", ["the video", "its length"])
def test_an_address_youtube_does_not_answer_about_waits_and_a_length_never_read_ends_after_a_day(ready, monkeypatch, what):
    from whatifs import shown as SHOWN
    sid, channel, sent = ready; SH.posted_by_hand(WEEK); put_up(channel, "VID 1", how="private"); core.store().update("Specials", "id", sid, {"yt_id": VID}); real = SHOWN._ask
    if what == "the video": monkeypatch.setattr(SHOWN, "_ask", lambda ids: None)
    else: LONG[VID] = 0.0
    for h in (0, 23): REL.settle(WEEK + TR.H(h)); assert sent == [] and row(sid)["status"].startswith("UPLOAD_WAITING") and row(sid)["yt_id"] == VID
    monkeypatch.setattr(SHOWN, "_ask", real); REL.settle(WEEK + TR.H(25)); assert counts(sent) == (dict(ONCE, yt_upload=1) if what == "its length" else {k: 0 for k in ONCE}) and row(sid)["status"] == ("POSTED" if what == "its length" else SH.HAND_WAITS)
