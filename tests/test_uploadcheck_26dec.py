"""The upload check by hand: one dark clip goes up private on a channel that is not ours, is read back and stays. By itself nothing is sent, and our own channel never gets it."""
import hashlib, os
import pytest
from whatifs import core, drift as DR, hdgate as HG, launch as LA, publish as PUB, release as REL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _print(name): return hashlib.sha256(name.encode()).hexdigest()[:16]
def _sent(): return [r for r in core.store().rows(PUB.LEDGER)]

@pytest.fixture
def clip(monkeypatch, setting, tmp_path):
    """The check on its real road, its clip a small file; two channels: "old" and "ours"."""
    monkeypatch.delenv("G_REFRESH_YT", raising=False); monkeypatch.setattr(REL, "POLL_S", 0)
    def make(td):
        p = os.path.join(str(tmp_path), "check.mp4"); open(p, "wb").write(b"dark"); return p
    monkeypatch.setattr(LA, "_test_clip", make); PUB.FAKE_FAULTS["youtube"] = {"channel": "old"}
    for k, v in (("ANTI_MYTH_ON", "TRUE"), ("HD_GATE_ON", "TRUE"), ("UPLOAD_LOCK", "unknown"), ("YT_CHANNEL_MARK", ""), ("YT_CHANNEL_OURS", "")): setting(k, v)
    yield setting
    PUB.FAKE_FAULTS.pop("youtube", None)

def test_by_hand_the_clip_goes_up_private_with_its_answer_and_is_read_back(clip):
    said = LA.upload_check(force=True); r = _sent(); got = PUB.yt_read("FAKE_check.mp4")
    assert got["privacy"] == "private" and got["ai"] is True and got["title"] == "Upload check " + core.iso()[:10]
    assert len(r) == 1 and r[0]["yt_id"] == "FAKE_check.mp4" and r[0]["file_sha"] == hashlib.sha256(b"dark").hexdigest() and not r[0]["public_at"]
    assert "private" in said and "AI answer: yes" in said and "HD: yes" in said and LA.lock_state() == "off"

def test_it_stays_and_nothing_ever_makes_it_public_or_deletes_it(clip, monkeypatch):
    gone = []; monkeypatch.setattr(PUB.requests, "delete", lambda *a, **k: gone.append(a)); LA.upload_check(force=True)
    h = HG.row("FAKE_check.mp4"); assert h["state"] == HG.KEPT and h["hd"] == "yes" and h["state"] != HG.WAITING
    HG.tick(core.now_utc()); assert not HG.go_public("FAKE_check.mp4")[0]
    assert gone == [] and PUB.yt_read("FAKE_check.mp4")["privacy"] == "private" and not hasattr(PUB, "yt_delete")

def test_an_answer_that_did_not_hold_or_no_hd_is_said(clip):
    PUB.FAKE_FAULTS["youtube"].update(drift={"ai": False}, sd=True); said = LA.upload_check(force=True)
    assert "AI answer: no" in said and "HD: no" in said and HG.row("FAKE_check.mp4")["state"] == HG.KEPT

def test_when_the_lock_reads_unknown_the_hourly_run_only_reads_and_never_sends(clip):
    """UPLOAD_LOCK "unknown" (a new channel, a cleared cell): the run by itself asks YouTube which channel the key opens and opens the uploads; no clip is sent, whichever channel it is."""
    assert LA.due_check() and LA.upload_check() == "passed" and _sent() == [] and LA.uploads_open() and not LA.due_check()

def test_by_itself_a_key_that_opens_no_channel_opens_nothing(clip):
    for v in ("mute", ""):
        PUB.FAKE_FAULTS["youtube"] = {"channel": v}; clip("UPLOAD_CHECK_AT", ""); clip("UPLOAD_LOCK", "unknown")
        if v == "": PUB.channel_print, was = (lambda old=False: ""), PUB.channel_print
        try: assert LA.upload_check() == "upload check could not run" and not LA.uploads_open() and _sent() == []
        finally:
            if v == "": PUB.channel_print = was

@pytest.mark.parametrize("how", ["own key", "marked", "written down"])
def test_our_own_channel_never_gets_the_clip_not_even_by_hand(clip, monkeypatch, how):
    PUB.FAKE_FAULTS["youtube"] = {"channel": "ours", "channel_old": "old"}
    if how == "own key": monkeypatch.setenv("G_REFRESH_YT", "x")
    clip({"own key": "SET_NOTHING", "marked": "YT_CHANNEL_MARK", "written down": "YT_CHANNEL_OURS"}[how], _print("ours") if how == "marked" else "ours")
    assert LA.upload_check(force=True).startswith("not sent: this key opens our own channel") and _sent() == []
    assert LA.upload_check() == "passed" and _sent() == []      # by itself it reads and sends nothing, there too

def test_with_our_channel_marked_the_old_key_still_reaches_the_old_channel(clip):
    """The day the new channel has its key the check runs with the old one alone (the workflow hands it no other): no card about a wrong channel, one private clip there."""
    from whatifs import notify as NT
    clip("YT_CHANNEL_MARK", _print("ours")); n = len(NT.needs()); assert "private" in LA.upload_check(force=True) and len(_sent()) == 1 and len(NT.needs()) == n
    with pytest.raises(PUB.WrongChannel): PUB.yt_upload(LA._test_clip("."), "A film", "d", ["t"])      # every film still meets the guard

def test_the_workflow_hands_the_check_the_old_key_only():
    y = open(os.path.join(ROOT, ".github", "workflows", "upload_check.yml"), encoding="utf-8").read()
    assert "secrets.G_REFRESH }}" in y and "G_REFRESH_YT" not in y

def test_a_lock_once_found_is_not_opened_by_a_private_clip(clip):
    clip("UPLOAD_LOCK", "on"); LA.upload_check(force=True); assert LA.lock_state() == "on"

def test_an_upload_that_breaks_is_no_pass(clip):
    PUB.FAKE_FAULTS["youtube"]["fail"] = True; assert LA.upload_check(force=True) == "upload check could not run" and LA.lock_state() == "unknown"

def test_while_trust_is_not_earned_yet_only_this_private_clip_on_another_channel_goes(clip, tmp_path):
    """2 Jan 2027 (P14): EARNED refused the test clip too, though trust is earned on OUR channel; a film, a public clip and our own channel stay refused, FALSE refuses everything."""
    clip("PROGRAM_UPLOADS_ON", "EARNED"); said = LA.upload_check(force=True); assert "private" in said and "figures of 28 days: read" in said and len(_sent()) == 1
    f = tmp_path / "f.mp4"; f.write_bytes(b"film")
    for k in (dict(privacy="private"), dict(privacy="public", guard=False), dict(guard=False, publish_at="2027-02-01T00:00:00Z")):
        with pytest.raises(PUB.ByHand): PUB.yt_upload(str(f), "A film", "words", [], **k)
    clip("YT_CHANNEL_MARK", PUB.channel_print()); assert "never goes there" in LA.upload_check(force=True) and len(_sent()) == 1
    clip("YT_CHANNEL_MARK", ""); clip("PROGRAM_UPLOADS_ON", "FALSE"); assert LA.upload_check(force=True).startswith("not sent: PROGRAM_UPLOADS_ON is FALSE") and len(_sent()) == 1
