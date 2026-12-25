"""Mend 1 of 5 before the Resume (desk, 22 Dec 2026; point 1 of the read of pull request 56): one Short is sent by ONE run - SENDING is on record before the first
upload and every other run leaves it alone for SENDING_H; a run that died is looked for on the channel before anything is sent again. No keys, no network."""
import datetime as dt, json, os, shutil
import pytest
from whatifs import core, release as REL, publish as PUB, publicdoor as DOOR, specials as SP
from tests.test_v12_release import _count, _row, _recs, _no_faults, _checked_shorts, NOW      # noqa: F401 (two autouse fixtures of that file)
from tests.test_m9_public_door import _door_on, _made                                               # noqa: F401 (the real door: a Short goes out on its judge's pass only)

NONE = {"youtube": 0, "instagram": 0, "facebook": 0}
ONE = {"youtube": 1, "instagram": 1, "facebook": 1}

class Cut(BaseException):
    """The job is killed: nothing of it runs any more."""

@pytest.fixture(autouse=True)
def _an_empty_channel():
    """The offline platforms keep their uploads in the work folder of the whole session: every test starts with a channel of its own."""
    shutil.rmtree(os.path.join(core.WORK, "_platform"), ignore_errors=True)

def _ready(monkeypatch, setting, sid):
    """A checked Short that waits for his Good: made, nothing handed to Publishing."""
    DOOR.record(sid, "pass", {"marks": [5]}, _made(monkeypatch, setting, sid), "j1"); _clock(monkeypatch); return _count(monkeypatch)

def _during(monkeypatch, name, act):
    """`act` runs while `name` (a platform's upload) is on its way, once."""
    real, seen = getattr(PUB, name), []
    def wrap(*a, **k):
        if not seen: seen.append(1); act()
        return real(*a, **k)
    monkeypatch.setattr(PUB, name, wrap)

def _clock(monkeypatch, minutes=0):
    """The clock of whatifs.release stands `minutes` after NOW; returns that time."""
    t = NOW + dt.timedelta(minutes=minutes); monkeypatch.setattr(REL, "now_utc", lambda: t); return t

# ------------------------------------------------------------------ 1. one Short, one run
@pytest.mark.parametrize("call", ["yt_upload", "ig_reel", "fb_reel"])
def test_a_tick_during_his_good_never_sends_the_short_a_second_time(monkeypatch, setting, call):
    n = _ready(monkeypatch, setting, "SHFM1"); saw = {}
    def tick(): saw.update({p: (r["state"], r["note"]) for p, r in _recs("SHFM1").items()}, worked=REL.settle(NOW + dt.timedelta(minutes=5)))
    _during(monkeypatch, call, tick)
    assert SP.approve("SHFM1") == "posted SHFM1"
    assert n == ONE, n                                                                    # RED: two of a platform
    assert saw["worked"] == [] and saw["facebook"][0] == "SENDING" and "being sent since 20" in saw["facebook"][1], saw      # on record before the first upload, with its time
    assert all(r["state"] == REL.DONE for r in _recs("SHFM1").values()) and _row("SHFM1")["status"] == "POSTED"

def test_his_good_while_a_tick_is_sending_it_sends_nothing_and_harms_no_record(monkeypatch, setting):
    n = _ready(monkeypatch, setting, "SHFM2"); said = []
    _during(monkeypatch, "yt_upload", lambda: said.append(SP.approve("SHFM2")))
    assert SP.approve("SHFM2") == "posted SHFM2" and n == ONE, n
    assert "is approved and waits: it is being sent right now" in said[0] and _row("SHFM2")["status"] == "POSTED"

def test_two_runs_that_both_read_queued_the_last_mark_written_sends_and_the_other_stops(monkeypatch, setting):
    n = _ready(monkeypatch, setting, "SHFM3"); core.store().update("Specials", "id", "SHFM3", {"status": "APPROVED"}); REL.queue("SHFM3", NOW)
    old = REL._fresh("SHFM3"); real, stale, out = REL._fresh, [], []
    monkeypatch.setattr(REL, "_fresh", lambda sid: stale.pop() if stale else real(sid))
    def other():                                                                          # between this run's mark and its reading back: a second run that had read QUEUED before the mark
        if not out: out.append("in"); stale.extend([dict(old), dict(old)]); out.append(REL._release("SHFM3", None, None, NOW))
    monkeypatch.setattr(REL, "_claim_wait", other)
    mine = REL._release("SHFM3", None, None, NOW)
    assert n == ONE and out[1]["yt_id"] and "being sent right now" in mine["waiting"], (n, mine)

def test_a_run_too_slow_to_be_sure_of_its_mark_sends_nothing_and_the_short_goes_out_after_the_hold(monkeypatch, setting):
    n = _ready(monkeypatch, setting, "SHFM4"); monkeypatch.setattr(REL, "CLAIM_LATE_S", -1)
    assert "is approved and waits" in SP.approve("SHFM4") and n == NONE and _recs("SHFM4")["youtube"]["state"] == REL.SENDING
    monkeypatch.setattr(REL, "CLAIM_LATE_S", 8); assert REL.settle(_clock(monkeypatch, 359)) == [] and n == NONE
    assert REL.settle(_clock(monkeypatch, 361)) == ["SHFM4"] and n == ONE and _row("SHFM4")["status"] == "POSTED"
    assert REL.CLAIM_LATE_S < REL.CLAIM_WAIT_S                                            # the proof of the claim rests on it

def test_a_run_that_was_overtaken_stops_at_its_next_platform(monkeypatch, setting):
    n = _ready(monkeypatch, setting, "SHFM5")
    _during(monkeypatch, "yt_upload", lambda: REL._save("SHFM5", "instagram", NOW, note=REL._stamp("another-run")))
    SP.approve("SHFM5"); assert n == dict(NONE, youtube=1) and _recs("SHFM5")["youtube"]["native_id"], n

# ------------------------------------------------------------------ 1b. a run that died while it was sending
def _dies(monkeypatch, setting, sid, name, after):
    """His Good, and the job is killed in `name` - before it, or `after` it went through."""
    setting("ANTI_MYTH_ON", "TRUE"); n = _ready(monkeypatch, setting, sid); real = getattr(PUB, name)      # the upload ledger is written, as it ships (the suite's older tests run without)
    def killed(*a, **k):
        if after: real(*a, **k)
        raise Cut()
    monkeypatch.setattr(PUB, name, killed)
    with pytest.raises(Cut): print("ANSWER", SP.approve(sid))
    monkeypatch.setattr(PUB, name, real); return n

def test_a_run_that_died_before_its_upload_is_left_alone_for_the_hold_then_sent_once(monkeypatch, setting):
    n = _dies(monkeypatch, setting, "SHFM6", "yt_upload", after=False)
    assert {r["state"] for r in _recs("SHFM6").values()} == {REL.SENDING}
    assert REL.settle(_clock(monkeypatch, 359)) == [] and "is approved and waits" in SP.approve("SHFM6") and n == NONE
    ok, why = REL.report("SHFM6"); assert not ok and "YouTube Shorts: is being sent" in why
    assert REL.settle(_clock(monkeypatch, 361)) == ["SHFM6"] and n == ONE and _row("SHFM6")["status"] == "POSTED"

@pytest.mark.parametrize("name,after", [("_ledger_done", False), ("_ledger_done", True)])
def test_an_upload_that_went_through_before_the_run_died_is_found_and_never_sent_again(monkeypatch, setting, name, after):
    """Cut before the upload ledger's row (only the channel knows) and right after it (the ledger knows)."""
    n = _dies(monkeypatch, setting, "SHFM7", name, after); assert n == dict(NONE, youtube=1) and not _recs("SHFM7")["youtube"]["native_id"]
    assert REL.settle(_clock(monkeypatch, 361)) == ["SHFM7"] and n == ONE, n
    y = _recs("SHFM7")["youtube"]; assert y["native_id"] == "FAKE_SHFM7.mp4" and y["state"] == REL.DONE and _row("SHFM7")["yt_id"] == y["native_id"] and _row("SHFM7")["status"] == "POSTED"
    sent = [json.loads(r["evidence"]) for r in core.store().rows("Feature_Ledger") if r["episode_id"] == "SHFM7" and r["feature"] == DOOR.SENT and "FAKE_SHFM7.mp4" in r["evidence"]]
    assert [x["digest"] for x in sent] == [_row("SHFM7")["sha"]]                           # record_adopted knows the cut
    assert DOOR._shorts_public(y["ts"][:7]) == 1                                          # one Short of the month, not two, not none

def test_an_upload_of_a_dead_run_is_found_before_the_rule_can_close_its_record(monkeypatch, setting):
    n = _dies(monkeypatch, setting, "SHFM8", "_ledger_done", after=False); monkeypatch.setattr(REL, "rule", lambda sid, word=False: "its place this month is taken")
    REL.settle(_clock(monkeypatch, 361))
    assert _recs("SHFM8")["youtube"]["native_id"] == "FAKE_SHFM8.mp4" and _row("SHFM8")["status"] == "POSTED" and n["youtube"] == 1

def test_when_youtube_cannot_be_asked_nothing_is_sent_again(monkeypatch, setting):
    n = _dies(monkeypatch, setting, "SHFM9", "_ledger_done", after=False); real = PUB.on_channel
    for r in core.store().rows("Upload_Hashes"): core.store().update("Upload_Hashes", "yt_id", r["yt_id"], {"yt_id": ""})      # the address of its upload is lost too (24 Dec 2026): only the channel itself can say
    monkeypatch.setattr(PUB, "on_channel", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("YouTube playlistItems 503")))
    REL.settle(_clock(monkeypatch, 361)); assert n == dict(NONE, youtube=1) and _recs("SHFM9")["youtube"]["state"] == REL.SENDING
    monkeypatch.setattr(PUB, "on_channel", real); REL.settle(_clock(monkeypatch, 390)); assert n["youtube"] == 1 and _recs("SHFM9")["youtube"]["native_id"] == "FAKE_SHFM9.mp4"

def test_the_channel_is_read_by_title_time_and_what_no_record_holds(monkeypatch):
    class R:
        def __init__(self, b, code=200): self.b, self.status_code = b, code
        def json(self): return self.b
    asked, items = [], [("vNew", "A title", "2026-12-22T10:00:00Z"), ("vHeld", "Mine", "2026-12-22T09:30:00Z"), ("vMine", " Mine ", "2026-12-22T09:00:00Z"), ("vOld", "Older", "2026-12-20T09:00:00Z")]
    def get(url, headers=None, params=None, timeout=None):
        asked.append((url.rsplit("/", 1)[1], params))
        return R({"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UUx"}}}]} if "channels" in url else
                 {"items": [{"snippet": {"resourceId": {"videoId": v}, "title": t, "publishedAt": at}} for v, t, at in items]})
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {}); monkeypatch.setattr(PUB.requests, "get", get)
    core.store().append("Release_Sheet", [{"id": "SHX", "platform": "youtube", "native_id": "vHeld", "state": "DONE"}])
    since = dt.datetime(2026, 12, 22, 9, 5, tzinfo=dt.timezone.utc)
    assert PUB.on_channel("Mine", since) == "vMine" and PUB.on_channel("Older", since) == "" and PUB.on_channel("Nobody's", since) == "" and PUB.on_channel("", since) == ""
    assert asked[1] == ("playlistItems", {"part": "snippet", "playlistId": "UUx", "maxResults": 50}) and asked[0][1]["mine"] == "true"
    monkeypatch.setattr(PUB.requests, "get", lambda *a, **k: R({}, 403))
    with pytest.raises(RuntimeError): PUB.on_channel("Mine", since)

def test_the_claim_reads_the_sheet_itself_never_the_ticks_kept_copy():
    s = core.SheetStore("x"); hdr = core.TABS["Release_Sheet"]; live = {"state": "QUEUED"}; asks = []
    def req(method, url, **kw): asks.append(method); return {"values": [hdr, [{"id": "SHK", "platform": "youtube", "state": live["state"]}.get(h, "") for h in hdr]]}
    s._req = req; old = core._store; core._store = s
    try:
        assert REL.records("SHK")[0]["state"] == "QUEUED"; live["state"] = "SENDING"
        assert REL.records("SHK")[0]["state"] == "QUEUED" and len(asks) == 1               # the kept copy
        assert REL._fresh("SHK")["youtube"]["state"] == "SENDING" and len(asks) == 2       # Google, once
    finally: core._store = old

def test_two_first_rows_of_one_platform_are_one_record_the_first(monkeypatch):
    core.store().append("Release_Sheet", [{"id": "SHD2", "platform": "youtube", "state": "DONE", "native_id": "v1"}, {"id": "SHD2", "platform": "youtube", "state": "SENDING", "native_id": ""}])
    assert [(r["state"], r["native_id"]) for r in REL.records("SHD2")] == [("DONE", "v1")]
