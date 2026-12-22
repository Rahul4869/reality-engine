"""G2 step 5 (22 Dec 2026), break 3 of the test life: YouTube refuses our account for good. Shorts went on being made and paid (Rs 2,252 in ten days), none went
out and he was never told. Now no Short starts while two tries failed since the last upload AND YouTube still refuses a free read; he is told, and it opens by itself."""
import pytest
from tests.test_hitjoin_22dec import T, Started, world, rows      # noqa: F401 (the live cells, the proven judge, every ask of the real run)
from whatifs import core, publicdoor as DOOR, publish as PUB, release as REL, shorts2 as SH

DAY = T("2026-12-27 10:00")

def rec(sid, at, state, nid="", tries=0, note="", platform="youtube"):
    core.store().append("Release_Sheet", [{"ts": at, "id": sid, "platform": platform, "kind": "short", "native_id": nid, "state": state, "tries": tries, "checked": at, "note": note}])
def alarms(): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == DOOR.YOUTUBE_KEY]
def refuse(monkeypatch, said): monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {"account": said})
def start(w):
    w.now = DAY; n = len(rows())
    try: got = SH.run(publish=False, now=w.now)
    except Started: got = "started"
    return got, len(rows()) - n


def test_no_short_starts_while_youtube_refuses_and_he_is_told_once(world, monkeypatch):
    rec("SH1", "2026-12-26T10:00:00Z", REL.DONE, "yt1", 1); rec("SH2", "2026-12-27T08:00:00Z", REL.RETRY, tries=2, note="try 2: 401 authError")
    refuse(monkeypatch, "401 UNAUTHENTICATED")
    got, new = start(world); assert got != "started" and got["skipped"] == "youtube" and new == 0, got                    # no row, no paid call
    a = alarms(); assert len(a) == 1 and a[0]["kind"] == "uploads_private" and "no new Short is started" in a[0]["text"] and "https://studio.youtube.com" in a[0]["text"], a
    assert not DOOR.may_start("short", DAY)[0] and len(alarms()) == 1                                                    # the tick's own question: no job is sent, the same alarm


def test_it_opens_by_itself_when_youtube_answers_again(world, monkeypatch):
    rec("SH2", "2026-12-27T08:00:00Z", REL.FAILED, tries=3); refuse(monkeypatch, "403 channelSuspended")
    assert not DOOR.may_start("short", DAY)[0]
    refuse(monkeypatch, ""); assert DOOR.may_start("short", DAY)[0] and alarms()[0]["status"] == "ANSWERED"


@pytest.mark.parametrize("state,nid,tries,platform", [(REL.DONE, "yt2", 1, "youtube"), (REL.RETRY, "", 1, "youtube"), (REL.RETRY, "", 0, "youtube"), (REL.FAILED, "", 3, "instagram")])
def test_youtube_is_not_even_asked_while_uploads_go_out(world, monkeypatch, state, nid, tries, platform):
    """One failed try is weather; a wait at our own door or for the quota is no try; Instagram is another matter."""
    rec("SH2", "2026-12-27T08:00:00Z", state, nid, tries, platform=platform); refuse(monkeypatch, "401 UNAUTHENTICATED")
    monkeypatch.setattr(PUB, "yt_account", lambda: (_ for _ in ()).throw(AssertionError("asked")))
    assert DOOR.may_start("short", DAY)[0] and alarms() == []


def test_a_read_that_only_failed_is_no_refusal(monkeypatch):
    """The free read itself: 401 and 403 are a refusal, the used-up quota, a 500 and a lost connection are not."""
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {}); got = {}
    class R:
        def __init__(s, code, j): s.status_code, s._j, s.text = code, j, str(j)
        def json(s): return s._j
    monkeypatch.setattr(PUB.requests, "get", lambda *a, **k: got["r"] if not isinstance(got["r"], Exception) else (_ for _ in ()).throw(got["r"]))
    said = lambda r: (got.update(r=r), PUB.yt_account())[1]
    assert said(R(200, {"items": [{"id": "UC1"}]})) == "" and said(R(500, {})) == "" and said(OSError("no route")) == ""
    assert said(R(403, {"error": {"errors": [{"reason": "quotaExceeded"}]}})) == "" and said(R(403, {"error": {"errors": [{"reason": "rateLimitExceeded"}]}})) == ""
    assert "401" in said(R(401, {"error": {"errors": [{"reason": "authError"}]}})) and "channelSuspended" in said(R(403, {"error": {"errors": [{"reason": "channelSuspended"}]}}))
    assert "no channel" in said(R(200, {"items": []}))


def test_the_switch_off_asks_nothing(world, setting, monkeypatch):
    rec("SH2", "2026-12-27T08:00:00Z", REL.FAILED, tries=3); refuse(monkeypatch, "401 UNAUTHENTICATED"); setting("SHORT_YOUTUBE_HOLD_ON", "FALSE")
    assert DOOR.may_start("short", DAY)[0] and alarms() == []


def test_a_fresh_short_with_one_try_does_not_open_the_door_again(world, monkeypatch):
    """The life of 22 Dec: each new Short had one try when the next was due, so three more were paid. Tries are counted since the last Short that went up."""
    rec("SH0", "2026-12-25T08:00:00Z", REL.FAILED, tries=3); rec("SH1", "2026-12-26T08:00:00Z", REL.DONE, "yt1", 1); refuse(monkeypatch, "401 authError")
    rec("SH2", "2026-12-27T07:00:00Z", REL.RETRY, tries=1); assert DOOR.may_start("short", DAY)[0]                        # one failed try since the last upload
    rec("SH3", "2026-12-27T08:00:00Z", REL.RETRY, tries=1); assert not DOOR.may_start("short", DAY)[0] and len(alarms()) == 1
