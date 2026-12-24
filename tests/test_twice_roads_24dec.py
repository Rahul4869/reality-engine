"""Row L41 (24 Dec 2026): the roads on which one film could still go up twice, after "No film is ever on YouTube twice". Offline."""
import pytest
from whatifs import core, publicdoor as PD, publish as PUB, release as REL, shorts2 as SH
from tests import test_story_run as TR
from tests.test_story_run import quick, road      # noqa: F401 - fixtures
from tests.test_ownhand_24dec import LATER, LONG, VID, WEEK, both, film, judge, private, public, ready, row, title      # noqa: F401 - fixtures

def counts(sent): return {n: sent.count(n) for n in ("yt_upload", "ig_reel", "fb_reel")}
ONCE = {"yt_upload": 0, "ig_reel": 1, "fb_reel": 1}

def test_a_sheet_put_back_to_the_days_a_film_waited_posts_no_second_reel(ready):
    """Its row "a person put it up" was in the older copy, what went out since was not: YouTube's film was known and the Reels went out again."""
    sid, channel, sent = ready; private(channel, title(sid)); SH.posted_by_hand(LATER); old = {t: core.store().rows(t) for t in ("Specials", REL.TAB, "Ladder", "HD_Wait", PUB.LEDGER, "Feature_Ledger")}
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

def test_a_film_a_person_posted_whole_under_another_title_gets_no_second_copy(ready):
    """Public, as long as the film, known to nobody: it may be the film. Its card says so, and the pipeline uploads nothing after the seven days."""
    sid, channel, sent = ready; channel.append((VID, "Shoes that remember", core.iso(LATER))); PUB._fake_put("youtube", VID, sent={"snippet": {"title": "Shoes that remember"}, "status": {"privacyStatus": "public"}}); LONG[VID] = float(row(sid)["sec"])
    for h in (0, 1, 24): SH.posted_by_hand(WEEK + TR.H(h)); REL.settle(WEEK + TR.H(h))
    assert sent == [] and row(sid)["status"] == SH.HAND_WAITS and any(VID in str(c["text"]) for c in core.store().rows("Owner_Actions") if c["kind"] == "post_film")
    core.store().update("Specials", "id", sid, {"yt_id": f"https://youtu.be/{VID}"}); from whatifs import shown as SHOWN; assert (SHOWN._ask([VID]) or {}) and SH.posted_by_hand(WEEK + TR.H(25)) == 1 and row(sid)["status"] == "POSTED"

def test_the_films_own_file_posted_public_under_another_title_is_the_film(ready):
    """YouTube names the file it got (row L54): its own name proves it, public or private. Nothing is asked and no second copy goes up."""
    sid, channel, sent = ready; name = SH.file_name(SH._hand_title(row(sid))); channel.append((VID, "Shoes that remember", core.iso(LATER))); LONG[VID] = float(row(sid)["sec"])
    PUB._fake_put("youtube", VID, sent={"snippet": {"title": "Shoes that remember"}, "status": {"privacyStatus": "public"}}, file={"name": name})
    SH.posted_by_hand(WEEK); REL.settle(WEEK); assert "yt_upload" not in sent and row(sid)["yt_id"] == VID and row(sid)["status"] == "POSTED"

@pytest.mark.parametrize("sec", [0.0, None], ids=["not processed yet", "not read"])
def test_a_file_whose_length_youtube_has_not_read_yet_is_waited_for(ready, sec):
    """Put up minutes before the pipeline's own turn: it was taken by its title alone, without a fingerprint, and the public door stayed shut for good."""
    sid, channel, sent = ready; SH.posted_by_hand(WEEK); private(channel, title(sid)); LONG[VID] = sec; REL.settle(WEEK); assert "yt_upload" not in sent and not row(sid)["yt_id"]
    LONG[VID] = float(row(sid)["sec"]); REL.settle(WEEK + TR.H(1)); assert public(channel) == [VID] and row(sid)["yt_id"] == VID and counts(sent) == ONCE

@pytest.mark.parametrize("on_channel", [True, False])
def test_the_channel_is_asked_also_when_the_film_is_on_instagram_already(ready, monkeypatch, on_channel):
    """YouTube's answer was lost, Instagram went out, and after three days the ledger's row is too old to count: the channel itself was not asked, for "something of it is out"."""
    sid, channel, sent = ready; SH.posted_by_hand(WEEK); REL._save(sid, "youtube", WEEK, state=REL.RETRY); REL._save(sid, "instagram", WEEK, state=REL.DONE, native_id="IG7", checked=core.iso(WEEK)); core.store().update("Specials", "id", sid, {"ig": "IG7"})
    if on_channel: PUB._fake_put("youtube", "Lost_video1", sent={"snippet": {"title": title(sid)}, "status": {"privacyStatus": "public"}}); channel.append(("Lost_video1", title(sid), core.iso(WEEK))); LONG["Lost_video1"] = float(row(sid)["sec"])
    REL.settle(WEEK + TR.H(80)); assert counts(sent) == {"yt_upload": 0 if on_channel else 1, "ig_reel": 0, "fb_reel": 1} and (row(sid)["yt_id"] == "Lost_video1") is on_channel      # Facebook still gets its first

def test_a_row_copied_by_hand_under_another_id_is_not_a_second_film(ready):
    sid, channel, sent = ready; private(channel, title(sid)); SH.posted_by_hand(LATER); REL.settle(LATER); assert counts(sent) == ONCE
    two = dict(row(sid), id="SHCOPY", status="APPROVED", yt_id="", ig="", fb=""); core.store().append("Specials", [two]); PD.record("SHCOPY", "pass", {}, two["sha"], "v"); REL.queue("SHCOPY", LATER)
    for h in (30, 60, 90): REL.settle(LATER + TR.H(h))
    assert counts(sent) == ONCE and not row("SHCOPY")["ig"] and not row("SHCOPY")["yt_id"]

def test_a_release_record_wiped_by_hand_is_not_a_film_that_never_went_out(ready):
    """The film's own row still names what is out; its lines on tab Release_Sheet are gone, one of them or all."""
    sid, channel, sent = ready; private(channel, title(sid)); SH.posted_by_hand(LATER); REL.settle(LATER); assert counts(sent) == ONCE
    core.store().replace(REL.TAB, [dict(r, checked="", state=REL.OPEN) for r in core.store().rows(REL.TAB) if r["platform"] == "youtube"]); REL.short(sid, now=LATER + TR.H(1)); assert counts(sent) == ONCE and row(sid)["ig"] and row(sid)["fb"]
    core.store().replace(REL.TAB, []); core.store().update("Specials", "id", sid, {"status": "APPROVED"}); REL.queue(sid, LATER)
    for h in (30, 60): REL.settle(LATER + TR.H(h))
    assert counts(sent) == ONCE and row(sid)["yt_id"] == VID and row(sid)["ig"] and row(sid)["fb"]

def test_an_address_typed_into_the_row_stops_the_upload_before_it_is_public(ready):
    sid, channel, sent = ready; SH.posted_by_hand(WEEK); core.store().update("Specials", "id", sid, {"yt_id": f"https://youtu.be/{VID}"}); REL.settle(WEEK); assert sent == [] and VID in row(sid)["yt_id"]

@pytest.mark.parametrize("by_hand", [True, False], ids=["put up by a person", "put up by the pipeline"])
def test_a_wiped_record_of_a_film_that_is_still_private_is_opened_and_not_called_finished(ready, monkeypatch, by_hand):
    """YouTube did not take the change to public yet, and then the film's line was wiped: it is opened later, never sent again and never called finished while nobody sees it."""
    from whatifs import hdgate as HG
    sid, channel, sent = ready; t = LATER if by_hand else WEEK; opens = HG.go_public
    if by_hand: private(channel, title(sid))
    SH.posted_by_hand(t); monkeypatch.setattr(HG, "go_public", lambda *a, **k: (False, "not set")); REL.settle(t); vid = row(sid)["yt_id"]; n = sent.count("yt_upload"); assert vid and n == (0 if by_hand else 1) and PUB.yt_read(vid)["privacy"] == "private"
    if not by_hand: channel.append((vid, title(sid), core.iso(t))); LONG[vid] = float(row(sid)["sec"])
    core.store().replace(REL.TAB, [r for r in core.store().rows(REL.TAB) if r["platform"] != "youtube"]); core.store().update("Specials", "id", sid, {"status": "APPROVED"}); REL.queue(sid, t); monkeypatch.setattr(HG, "go_public", opens)
    REL.short(sid, now=t + TR.H(1)); y = next(r for r in REL.records(sid) if r["platform"] == "youtube"); assert y["native_id"] == vid and y["state"] != REL.DONE; HG.tick(t + TR.H(3)); REL.settle(t + TR.H(4)); assert PUB.yt_read(vid)["privacy"] == "public" and sent.count("yt_upload") == n and row(sid)["yt_id"] == vid and (sent.count("ig_reel"), sent.count("fb_reel")) == (1, 1)
