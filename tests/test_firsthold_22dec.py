"""A FIRST PICTURE THAT STAYS A NO IS HELD BEFORE A CLIP IS BOUGHT, AND ONLY BEHIND A PASSED PROOF (22 Dec 2026, point 4): shorts2._first_held. No key, no network, no money."""
import datetime as dt
import pytest
from tests.test_beat_22dec import CALM, YES, _first
from tests.test_firstproof_22dec import FP, _reads  # noqa: F401 (FP is the fixture: the proof's money door open)
from tests.test_s1d_clips import _d_run
from tests.test_stage1b import FINE
from whatifs import beat as BEAT, core, ladder as LAD, makeup as MU, models as M, notify as NT, publicdoor as DOOR, shorts2 as SH

NOW = dt.datetime(2026, 12, 23, 6, 0, tzinfo=dt.timezone.utc)

@pytest.fixture
def proof(FP): return lambda *wrong: FP.calibrate(look=_reads(FP, wrong))["status"]


# ------------------------------------------------------------------ make(): held before its clip, behind a pass alone
def test_behind_a_passed_proof_a_no_after_its_two_tries_stops_before_any_clip_with_the_reason(tmp_path, monkeypatch, setting, proof):
    assert proof() == "pass"; pics, looks, pl, _ = _first(tmp_path, monkeypatch, setting, "SHFH1", looks=(CALM,), ends=SH.FirstHeld)      # (_first: no clip was bought)
    assert len(pics) == 3 and looks == 3 and pl["beat"]["first_picture"]["ok"] is False and SH._STEPS_SEEN["SHFH1"]["stills"] == "h"
    assert pl["ended"].startswith("first_picture: ") and CALM["seen"][:30] in pl["ended"] and CALM["moment"] in pl["ended"], pl["ended"]
    assert issubclass(SH.FirstHeld, SH.PictureHeld) and not issubclass(SH.FirstHeld, SH.StillsHeld)                               # never made again in the job, and never his message

@pytest.mark.parametrize("why", ["none", "failed", "changed", "unread", "cell"])
def test_without_a_passed_proof_of_this_very_look_a_no_goes_on_as_today(tmp_path, monkeypatch, setting, proof, why):
    if why == "failed": assert proof("1a", "3a") == "fail"
    if why in ("changed", "unread", "cell"): assert proof() == "pass"
    if why == "changed": monkeypatch.setattr(BEAT, "FIRST_LOOK", BEAT.FIRST_LOOK + " ")
    if why == "unread": monkeypatch.setattr(DOOR, "_rows", lambda *a: (_ for _ in ()).throw(RuntimeError("the Sheet did not answer")))
    if why == "cell": setting("SHORT_FIRST_HOLD_ON", "FALSE")
    pics, looks, pl, _ = _first(tmp_path, monkeypatch, setting, "SHFH2" + why, looks=(CALM,)); assert len(pics) == 3 and looks == 3 and pl["beat"]["first_picture"]["ok"] is False

@pytest.mark.parametrize("why", ["yes at last", "not measured", "maker down", "no time", "file mend"])
def test_only_a_no_the_tries_were_really_spent_on_is_held(tmp_path, monkeypatch, setting, proof, why):
    assert proof() == "pass"; k = {"looks": (CALM,)}
    if why == "yes at last": k["looks"] = (CALM, CALM, YES)
    if why == "not measured": k["looks"] = (RuntimeError("no answer"),)
    if why == "no time":                                                                                                          # the job's clock is short after the first look, while a try could still be made
        clock, real, ask = [50], BEAT.first_picture, BEAT.look; monkeypatch.setattr(SH, "time_left_min", lambda: clock[0])
        monkeypatch.setattr(BEAT, "look", lambda *a: (ask(*a), clock.__setitem__(0, 5))[0]); monkeypatch.setattr(BEAT, "first_picture", lambda *a: (real(*a), clock.__setitem__(0, 50))[0])
    if why == "maker down":
        from whatifs import looks as LK
        real = LK.buyer
        def buyer(s, sheet):
            b = real(s, sheet)
            def buy(p, out, ep, seed=None, **kw):
                if "|beat" in str(seed): raise RuntimeError("the maker is down")
                return b(p, out, ep, seed=seed, **kw)
            return buy
        monkeypatch.setattr(LK, "buyer", buyer)
    if why == "file mend": k["redo"] = {0: SH.PICTURE_MOVES}
    _p, looks, pl, _ = _first(tmp_path, monkeypatch, setting, "SHFH3" + why[:3], **k); assert looks >= 1 and pl["beat"]["first_picture"].get("ok") is {"yes at last": True, "not measured": None}.get(why, False)      # (_first: it reached its clips and captions)

def test_a_first_picture_the_look_over_all_had_made_again_into_a_no_is_held_when_the_tries_are_spent(tmp_path, monkeypatch, setting, proof):
    def mend(sc, shots, own, wd, ep, w, h, eye): return 1, {0}
    assert proof() == "pass"; monkeypatch.setattr(SH, "_stills_mend", mend); monkeypatch.setattr(SH, "_stills_record", lambda *a: {"answer": "pass"})
    _p, looks, pl, _ = _first(tmp_path, monkeypatch, setting, "SHFH4", looks=(CALM, CALM, YES, CALM), stills=True, ends=SH.FirstHeld); assert looks == 4 and pl["beat"]["first_picture"]["ok"] is False
    _p, looks, pl, _ = _first(tmp_path, monkeypatch, setting, "SHFH5", looks=(YES, CALM), stills=True); assert looks == 2             # one re-make alone: a try is left, so it goes on as today


# ------------------------------------------------------------------ run(): the topic goes back with the reason, nothing is said to him
def _run(monkeypatch, tmp_path, setting, sid, **topic):
    _d_run(monkeypatch, tmp_path, setting); setting("SHORT_PICTURE_MEND_ON", "TRUE"); setting("SHORT_BEAT_ON", "TRUE"); setting("SHORT_SIGHTS_ON", "TRUE"); sent, clips, again = [], [], []
    if topic: monkeypatch.setattr(SH, "pick_topic", lambda order=None, now=None, fmt=None: dict({"premise": "What if a tornado crossed your road?", "follow_of": "", "family": "F01"}, **topic))
    monkeypatch.setattr(M, "ask_vision", lambda s, prompt, images, episode=None, **k: dict(CALM) if "You are shown the FIRST picture" in prompt else dict(FINE))
    monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: sent.append((kind, text)))
    from whatifs import looks as LK
    monkeypatch.setattr(LK, "clip", lambda *a, **k: clips.append(a[2])); monkeypatch.setattr(SH, "_make_again", lambda *a, **k: again.append(1))
    r = SH.run(force=True, publish=True, now=NOW, episode_id=sid); return r, next(x for x in core.store().rows("Specials") if x.get("id") == sid), sent, clips, again

def test_the_held_short_goes_back_with_its_reason_its_place_is_owed_and_he_hears_nothing(monkeypatch, tmp_path, setting, proof):
    assert proof() == "pass"; r, row, sent, clips, again = _run(monkeypatch, tmp_path, setting, "SH202612230901")
    assert (r["ok"], r["held"], r["failed"], clips, again, sent) == (False, True, ["first_picture"], [], [], []), (r, clips, again, sent)
    assert str(row["status"]).startswith("HELD (first_picture: ") and row["status"].endswith(")") and len(row["status"]) <= 120 and CALM["seen"][:30] in row["status"] and SH._held(row), row["status"]
    p = row["premise"].strip().lower(); assert MU.short_lost("2026-12") == 1 and SH.made_this_month(NOW) == 0 and not any(p in x for x in SH._spent_premises())      # a lost place, and the topic is free for one more try
    r, row, sent, clips, _ = _run(monkeypatch, tmp_path, setting, "SH202612240901"); assert r["held"] and sent == [] == clips and p in SH._spent_premises()[1]                # held twice: another topic from then on

def test_a_held_follow_up_keeps_its_order_open_with_the_reason(monkeypatch, tmp_path, setting, proof):
    assert proof() == "pass"; said = []; monkeypatch.setattr(LAD, "order_tried", lambda key, why, now=None: said.append((key, why)))
    monkeypatch.setattr(SH, "order_due", lambda now=None: {"video_key": "yt|win", "plan": "1 follow-up Short", "status": "ORDERED"})
    r, _row, sent, clips, _ = _run(monkeypatch, tmp_path, setting, "SH202612230902", follow_of="yt|win"); assert r["held"] and clips == [] == sent and [k for k, _w in said][-1:] == ["yt|win"] and "first_picture" in said[-1][1], said

def test_a_picture_the_picture_eye_stops_is_a_crash_as_before(monkeypatch, tmp_path, setting, proof):
    assert proof() == "pass"; monkeypatch.setattr(BEAT, "first_picture", lambda *a, **k: (_ for _ in ()).throw(SH.PictureHeld("picture 1 still faulty")))
    _r, row, _s, clips, _a = _run(monkeypatch, tmp_path, setting, "SH202612230903"); assert row["status"].startswith("FAILED (") and clips == []
