"""Row B2 (24 Dec 2026): a story film the desk posted by hand enters the pipeline by its address, typed into the yt_id cell of its row: any made story film, counted from the minute YouTube says it went public, and never sent a second time. Offline."""
import datetime as dt
import pytest
from whatifs import core, ladder as LAD, notify as NT, publish as PUB, release as REL, shorts2 as SH, shown as SHOWN, specials as SPC
from tests import test_story_run as TR
from tests.test_story_run import quick, road      # noqa: F401 - fixtures

VID = "AbCdEfGh_-1"; UP = TR.NOW + TR.H(1); LATER = TR.NOW + TR.H(5)
def row(sid): return next(r for r in core.store().rows("Specials") if r["id"] == sid)

@pytest.fixture
def film(quick, monkeypatch):      # noqa: F811
    """A finished story film that waits for his card; says(state, minute) = what YouTube answers about VID."""
    r = TR.go(); assert r["ok"]; core.store().update("Specials", "id", r["id"], {"status": "AWAITING_APPROVAL"}); ans = {}
    def says(privacy, at=UP): ans.clear(); ans.update({VID: {"status": {"privacyStatus": privacy}, "snippet": {"publishedAt": core.iso(at)}}} if privacy else {})
    monkeypatch.setattr(SHOWN, "_ask", lambda ids: dict(ans)); sent = []; monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: sent.append(a) or "SECOND_COPY"); return r["id"], says, sent

@pytest.mark.parametrize("status", ["AWAITING_APPROVAL", SH.TRIAL_KEPT, "FILE_HELD (film_verdict)", "UPLOAD_WAITING (uploads are not open)"])
def test_the_address_of_any_made_story_film_makes_it_a_posted_short_from_its_true_minute(film, status):
    sid, says, _ = film; core.store().update("Specials", "id", sid, {"status": status, "yt_id": f"https://youtube.com/shorts/{VID}?si=x"}); says("public")
    assert SH.posted_by_hand(LATER) == 1 and (row(sid)["status"], row(sid)["yt_id"]) == ("POSTED", VID)
    x = LAD.row(sid); assert x["state"] == "POSTED" and core.parse_iso(x["posted"]) == UP and SH.posted_by_hand(LATER) == 0      # not from the minute the cell was read

@pytest.mark.parametrize("first", ["private", "unlisted", ""])
def test_a_film_nobody_can_see_yet_is_counted_from_the_day_it_is_public(film, first):
    sid, says, _ = film; core.store().update("Specials", "id", sid, {"status": SH.TRIAL_KEPT, "yt_id": VID}); says(first)
    assert SH.posted_by_hand(LATER) == 0 and row(sid)["status"] == SH.TRIAL_KEPT; says("public", LATER); assert SH.posted_by_hand(LATER + TR.H(1)) == 1 and core.parse_iso(LAD.row(sid)["posted"]) == LATER

def test_it_is_never_sent_a_second_time_and_its_card_closes(film):
    sid, says, sent = film; NT.send("special_ready", "It goes out by itself.", [("Approve", f"APPROVE {sid}")], default="it goes out", expires_h=1, episode=sid, dedupe_key=f"special|{sid}")
    core.store().update("Specials", "id", sid, {"yt_id": VID}); says("public"); assert SH.posted_by_hand(LATER) == 1
    assert not [r for r in NT.open_rows() if r.get("dedupe_key") == f"special|{sid}"]; SPC.approve(sid); REL.approved(sid); assert sent == [] and row(sid)["status"] == "POSTED" and row(sid)["yt_id"] == VID

def test_a_film_the_pipeline_sent_itself_is_not_taken_for_one_posted_by_hand(film):
    sid, says, _ = film; core.store().append(PUB.LEDGER, [{"ts": core.iso(UP), "yt_id": VID}]); core.store().update("Specials", "id", sid, {"status": "HD_WAITING", "yt_id": VID}); says("public")
    assert SH.posted_by_hand(LATER) == 0 and row(sid)["status"] == "HD_WAITING"

def test_a_film_of_the_older_road_and_one_that_was_never_made_have_no_such_door(film):
    sid, says, _ = film; says("public"); core.store().update("Specials", "id", sid, {"yt_id": VID, "slate": ""}); assert SH.posted_by_hand(LATER) == 0
    core.store().update("Specials", "id", sid, {"slate": "story:x", "made": ""}); assert SH.posted_by_hand(LATER) == 0
