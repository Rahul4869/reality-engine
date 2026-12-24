"""Row B22 (24 Dec 2026): a film finished without uploading, a test of the phone app. The pipeline makes and judges it, one card carries everything to copy, a person posts it, the pipeline finds it on the channel by its exact title,
and sends it to Instagram and Facebook like every other. Off as shipped; while one such film waits no other is started or bought. Offline."""
import pytest
from whatifs import core, ladder as LAD, notify as NT, publicdoor as PD, publish as PUB, release as REL, shorts2 as SH, shown as SHOWN, specials as SPC, storyshort as ST
from whatifs.storyshort import first_list as shipped
from tests import test_story_run as TR
from tests.test_story_run import quick, road      # noqa: F401 - fixtures

VID = "AbCdEfGh_-1"; UP = TR.NOW + TR.H(3); LATER = TR.NOW + TR.H(5)
def row(sid): return next(r for r in core.store().rows("Specials") if r["id"] == sid)
def cards(sid=""): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == "post_film" and (not sid or r["episode_id"] == sid)]
def title(sid): return REL.want_youtube(REL.texts(row(sid)))[0]["snippet"]["title"]

@pytest.fixture
def judge(monkeypatch):
    """The film judge that says what the test wants."""
    says = {"now": "pass"}; monkeypatch.setattr(PD, "judge_ready", lambda *a, **k: (True, "")); monkeypatch.setattr(PD, "_judge", lambda: lambda fid, kind, path: (says["now"], {"version": "v", "digest": REL.master(row(fid), None)[1]})); return says

@pytest.fixture
def film(quick, judge, monkeypatch, setting):      # noqa: F811
    """A finished film of a day on which a person posts, and the channel as YouTube shows it: channel = [(id, title, when)]."""
    setting("POST_BY_HAND_ON", "TRUE"); channel = []; monkeypatch.setattr(PUB, "uploads", lambda *a, **k: list(channel)); sent = []
    monkeypatch.setattr(SHOWN, "_ask", lambda ids: {v: {"status": {"privacyStatus": "public"}, "snippet": {"publishedAt": core.iso(UP)}} for v in ids if v in [c[0] for c in channel]})
    for name in ("yt_upload", "ig_reel", "fb_reel"): monkeypatch.setattr(PUB, name, lambda *a, _n=name, _r=getattr(PUB, name), **k: sent.append(_n) or _r(*a, **k))
    r = TR.go(); assert r["ok"], r
    return r["id"], channel, sent

def test_it_ships_switched_off_and_then_nothing_of_it_is_seen(quick, judge):
    assert core.DEFAULTS["POST_BY_HAND_ON"][0] == "FALSE"; r = TR.go(); assert r["status"].startswith("AWAITING") and SH.hand_cards(LATER) == 0 and cards() == [] and PD.may_start("short", LATER, form="D")[0]

def test_the_card_comes_only_after_the_film_judges_yes_and_once(film):
    sid, _c, sent = film; assert row(sid)["status"] == SH.HAND_KEPT and SH._kept(row(sid)) and SH.hand_cards(TR.NOW) == 0 and cards() == []      # nobody is asked to post a film the judge has not seen
    assert PD.sweep(TR.NOW, only=sid)["judged"] == [sid] and SH.hand_cards(TR.NOW) == 1 and SH.hand_cards(LATER) == 0 and len(cards(sid)) == 1 and sent == []

def test_the_card_carries_all_that_is_copied(film):
    sid, *_ = film; PD.sweep(TR.NOW, only=sid); core.store().update("Specials", "id", sid, {"file": "drive:FILM1", "cover": "drive:COVER1"}); SH.hand_cards(TR.NOW); t = cards(sid)[0]["text"]; sn = REL.want_youtube(REL.texts(row(sid)))[0]["snippet"]
    assert "drive.google.com/file/d/FILM1/view" in t and "drive.google.com/file/d/COVER1/view" in t and sn["title"] in t and sn["description"] in t and ", ".join(sn["tags"]) in t and "answer No" in t and cards(sid)[0]["status"] == "OPEN"

def test_no_card_of_a_shipped_story_is_cut(film):
    sid, *_ = film
    for st in shipped():
        t = SH.hand_text(dict(row(sid), title=st["title"], premise=st["title"], script=ST.text(st), slate=ST.MARK + st["id"], file="drive:" + "x" * 33, cover="drive:" + "y" * 33)); assert len(t) <= 1500 and t.isascii() is not None, (st["id"], len(t))

def test_while_it_waits_no_other_film_is_started_or_bought_and_the_run_says_why(film, quick):      # noqa: F811
    n = len(quick); spent = len(core.store().rows("Cost_Log")); r = TR.go(now=TR.NOW + TR.H(24)); assert not r["ok"] and r["skipped"] == "by_hand" and "posted by hand" in r["why"] and len(quick) == n and len(core.store().rows("Cost_Log")) == spent
    ok, why = PD.may_start("long", LATER); assert not ok and "posted by hand" in why

def test_a_film_the_judge_refuses_is_never_put_to_anybody_and_the_next_one_may_start(film, judge):
    sid, *_ = film; judge["now"] = "fail"; PD.sweep(TR.NOW, only=sid); assert row(sid)["status"] == "FILE_HELD (film_verdict)" and SH.hand_cards(LATER) == 0 and cards() == [] and PD.may_start("short", LATER, form="D")[0]

def test_the_pipeline_never_posts_it_itself(film):
    sid, _c, sent = film; PD.sweep(TR.NOW, only=sid); REL.approved(sid); SPC.approve(sid); REL.settle(LATER); assert sent == [] and row(sid)["status"] == SH.HAND_KEPT

def test_it_is_found_by_its_exact_title_and_the_next_film_may_start(film):
    sid, channel, _s = film; PD.sweep(TR.NOW, only=sid); SH.hand_cards(TR.NOW); assert SH.posted_by_hand(LATER) == 0; channel.append((VID, title(sid), core.iso(UP)))
    assert SH.posted_by_hand(LATER) == 1 and (row(sid)["status"], row(sid)["yt_id"]) == ("POSTED", VID) and core.parse_iso(LAD.row(sid)["posted"]) == UP
    assert cards(sid)[0]["status"] != "OPEN" and PD.may_start("short", LATER, form="D")[0] and SH.posted_by_hand(LATER) == 0

@pytest.mark.parametrize("on_channel", [lambda t: [(VID, t + "!", core.iso(UP))], lambda t: [(VID, t, core.iso(UP)), ("OtherVideo1", t, core.iso(UP))], lambda t: [(VID, t, core.iso(TR.NOW - TR.H(48)))]], ids=["another title", "two of one title", "older than the film"])
def test_what_is_not_surely_this_film_changes_nothing(film, on_channel):
    sid, channel, _s = film; channel += on_channel(title(sid)); assert SH.posted_by_hand(LATER) == 0 and row(sid)["status"] == SH.HAND_KEPT and not row(sid)["yt_id"]

def test_a_channel_that_cannot_be_read_changes_nothing(film, monkeypatch):
    sid, *_ = film; monkeypatch.setattr(PUB, "uploads", lambda *a, **k: (_ for _ in ()).throw(OSError("no line"))); assert SH.posted_by_hand(LATER) == 0 and row(sid)["status"] == SH.HAND_KEPT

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
