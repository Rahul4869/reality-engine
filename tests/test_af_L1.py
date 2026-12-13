"""AF-L1 (the owner's audit, ruling part 1 item a): a pause stops every Short. A Short handed to Publishing while the pipeline is paused
(PAUSED, or PAUSED_UNTIL ahead - the policy watch, his timed pause) is queued and waits; his Approve of a Short during a pause waits too; the
pass of the first tick after the pause sends it. The cadence is not due while PAUSED_UNTIL is ahead. Fake mode, stand-in platforms, no network."""
import datetime as dt
import pytest
from whatifs import core, shorts2 as SH, release as REL, publish as PUB, notify as NT, specials as SP

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 16, 6, 0, tzinfo=UTC)          # a Wednesday, 11:30 in India
H = dt.timedelta(hours=1)
NONE = {"youtube": 0, "instagram": 0, "facebook": 0}
ALL = {"youtube": 1, "instagram": 1, "facebook": 1}

@pytest.fixture(autouse=True)
def _no_faults():
    PUB.FAKE_FAULTS.clear(); yield; PUB.FAKE_FAULTS.clear()

@pytest.fixture(autouse=True)
def _checked_shorts(setting):
    """K1 (MEND list, review 1): only a Short whose every gate ran and passed reaches Publishing or his Approve - and the gate of the finished
    file runs only on the motion ladder. These Shorts are made on the SHIPPED clip and motion cells (as tests/test_v12_motion.py makes them)."""
    from tests.conftest import OLD_CLIPS, OLD_MOTION
    for k in list(OLD_CLIPS) + list(OLD_MOTION): setting(k, core.DEFAULTS[k][0])

def _quiet(monkeypatch):
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)

def _bench(*premises):
    core.store().append("Premise_Bench", [{"bench_id": f"B{i}", "premise": p, "headline": p, "family": "", "ptype": "collective", "status": "READY", "claude_score": 9, "gemini_score": 9,
                                           "combined": 9 - i / 10, "added": core.iso()} for i, p in enumerate(premises)])

def _recs(sid): return {r["platform"]: r for r in REL.records(sid)}
def _row(sid): return next(r for r in core.store().rows("Specials") if r["id"] == sid)

def _waiting_for_approve(monkeypatch, setting, sid):
    """One real (offline) Short, made and kept for his Approve: nothing handed to Publishing yet, uploads open."""
    _quiet(monkeypatch); _bench("What if the Moon left tonight?"); setting("SHORTS_REVIEW_FIRST_N", "3")
    r = SH.run(force=True, now=NOW, episode_id=sid); assert r["ok"], r
    assert r["status"] == "AWAITING_APPROVAL" and SH._made(_row(sid)) and not REL.records(sid)
    return r

def _count(monkeypatch):
    """Counts the uploads that really leave for a platform."""
    n = dict(NONE)
    for key, name in (("youtube", "yt_upload"), ("instagram", "ig_reel"), ("facebook", "fb_reel")):
        real = getattr(PUB, name)
        def wrap(*a, _real=real, _k=key, **k): n[_k] += 1; return _real(*a, **k)
        monkeypatch.setattr(PUB, name, wrap)
    return n

def test_a_short_handed_over_during_a_pause_waits_and_goes_out_when_it_ends(monkeypatch, setting):
    setting("PAUSED", "FALSE"); setting("PAUSED_UNTIL", ""); setting("SHORTS_TRACK_ON", "TRUE"); setting("SHORTS_NEED_MASTERS", "FALSE")
    assert SH.cadence(NOW)[0] and SH.due(NOW) is True                                                  # the cadence is due
    setting("PAUSED_UNTIL", core.iso(core.now_utc() + H))
    assert SH.due(NOW) is False                                                                         # a timed pause stops the cadence (before: only PAUSED was read)
    setting("PAUSED_UNTIL", "")
    n = _count(monkeypatch); r = _waiting_for_approve(monkeypatch, setting, "SHAFL1"); sid = "SHAFL1"
    setting("PAUSED_UNTIL", core.iso(core.now_utc() + H))                                              # the pause starts while the Short is on its way
    REL.short(sid, path=r["path"], now=NOW + H)
    assert n == NONE and not _row(sid)["yt_id"]                                                         # nothing on the stand-in YouTube, Instagram or Facebook
    assert _recs(sid)["youtube"]["state"] == REL.QUEUED and _row(sid)["status"] == "UPLOAD_WAITING (the pipeline is paused)"
    REL.settle(NOW + 2 * H); assert n == NONE and _recs(sid)["youtube"]["state"] == REL.QUEUED          # the pass during the pause sends nothing either
    setting("PAUSED_UNTIL", "")                                                                         # the pause ends
    assert REL.settle(NOW + 3 * H) == [sid] and n == ALL and _row(sid)["yt_id"] and _row(sid)["status"] == "POSTED"

def test_his_approve_of_a_short_during_a_pause_waits_and_the_pass_sends_it_after(monkeypatch, setting):
    n = _count(monkeypatch); _waiting_for_approve(monkeypatch, setting, "SHAFL2"); sid = "SHAFL2"
    setting("PAUSED", "TRUE")
    said = SP.approve(sid)
    assert "is approved and waits" in said and n == NONE and not _row(sid)["yt_id"], said              # before: his Approve read no pause - three public uploads
    assert _recs(sid)["youtube"]["state"] == REL.QUEUED and _row(sid)["status"] == "UPLOAD_WAITING (the pipeline is paused)"
    setting("PAUSED", "FALSE")
    assert REL.settle(NOW + H) == [sid] and n == ALL and _row(sid)["yt_id"] and _row(sid)["status"] == "POSTED"
    REL.settle(NOW + 2 * H); assert n == ALL                                                           # never sent twice
