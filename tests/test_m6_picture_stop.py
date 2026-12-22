"""T7 of the mends plan (F12, F13, F33; ruling DH): each picture of a Short is judged BEFORE its clip is bought. An unreadable look is looked at
again within its looks; a picture still faulty after its re-makes stops the Short before its clip (PictureHeld: a lost place, never made again);
a picture the eye never read, and every picture after the eye was closed for time or slowness, becomes a still moved by code - no clip is bought
on a picture nobody checked. Fake mode only; the eye (models.ask_vision) is driven by each test (harness: tests/test_picture_mend_15dec.py)."""
import datetime as dt
import os

import pytest

from tests.test_picture_mend_15dec import DIRTY, FINE, _clock, _kling, _make, _of
from whatifs import core, makeup as MU, models as M, notify as NT, publish as PUB, shorts2 as SH

NOW = dt.datetime(2026, 12, 16, 6, 0, tzinfo=dt.timezone.utc)


def _stills(monkeypatch):
    """A spy on the still road of make() (a picture moved by code): the shot indexes it was asked for."""
    seen, real = [], SH._sight_still
    def spy(img, out, s, ep): seen.append(s["i"]); return real(img, out, s, ep)
    monkeypatch.setattr(SH, "_sight_still", spy); return seen


def test_an_unreadable_look_is_looked_at_again_within_its_looks(tmp_path, monkeypatch, setting):
    """F12: one unreadable answer kept the picture as made and its clip was bought on it; now it is looked at again (2 looks), within the
    1 + PICTURE_FIX_TRIES looks the money door counted, and nothing is made again for it."""
    ep = "SHM6A"
    ev, made, lines, _ = _make(tmp_path, monkeypatch, setting, ep, answer=lambda i, n, mk: None if (i == _kling(mk)["i"] and n == 1) else FINE)
    k = _kling(made)["i"]
    assert len(_of(ev, "eye", k)) == 2 <= 1 + SH.PICTURE_FIX_TRIES, ev
    assert [ev[n][2] for n in _of(ev, "still", k)] == [f"{ep}|{k}"] and len(_of(ev, "clip", k)) == 1 and _of(ev, "eye", k)[1] < _of(ev, "clip", k)[0], ev


def test_a_picture_still_faulty_stops_before_its_clip(tmp_path, monkeypatch, setting):
    """F13: a picture still faulty after its re-makes went on to its paid clip; now the Short stops there (PictureHeld) and that clip is never bought."""
    ep = "SHM6B"; k = {}
    monkeypatch.setattr(SH, "_picture_road", lambda *a, **kw: {"ok": False, "bought": 0, "road": ""})      # JOB 54 item 3: both other roads shut - the hold as before (the roads: tests/test_job54_short_mends.py)
    def answer(i, n, mk):
        k["i"] = _kling(mk)["i"]; return DIRTY if i == k["i"] else FINE
    try: _make(tmp_path, monkeypatch, setting, ep, answer=answer, whole=True); err = None
    except Exception as e: err = e
    assert err is not None and type(err).__name__ == "PictureHeld", err
    assert f"picture {k['i'] + 1} still faulty after {SH.PICTURE_FIX_TRIES} re-makes" in str(err) and "held before its clip was bought" in str(err), err
    assert not os.path.exists(str(tmp_path / "w" / f"c{k['i']}.mp4")), "its clip was bought"


def _short(monkeypatch, setting):
    from tests.conftest import OLD_CLIPS, OLD_MOTION
    for c in list(OLD_CLIPS) + list(OLD_MOTION): setting(c, core.DEFAULTS[c][0])
    setting("SHORTS_REVIEW_FIRST_N", "0"); setting("SHORT_PICTURE_MEND_ON", "TRUE")
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    core.store().append("Premise_Bench", [{"bench_id": "B0", "premise": "What if the Moon left tonight?", "headline": "What if the Moon left tonight?",
                                           "family": "", "ptype": "collective", "status": "READY", "claude_score": 9, "gemini_score": 9, "combined": 9,
                                           "added": core.iso()}])


def test_the_held_short_is_a_lost_place_and_not_made_again(monkeypatch, setting):
    """F33: the held Short is on record FAILED (picture ...), not made, counted as a lost place; the make is never tried again on it."""
    _short(monkeypatch, setting); sid = "SH202612160621"; again = []
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: DIRTY)
    monkeypatch.setattr(SH, "_make_again", lambda *a, **k: again.append(1))
    SH.run(force=True, now=NOW, episode_id=sid)
    row = [r for r in core.store().rows("Specials") if r.get("id") == sid]
    assert len(row) == 1 and str(row[0].get("status") or "").startswith("FAILED (picture") and not str(row[0].get("made") or "").strip(), row
    assert MU.short_lost(NOW.strftime("%Y-%m")) == 1 and not again, (MU.short_lost(NOW.strftime("%Y-%m")), again)


def test_a_picture_never_read_becomes_a_still_moved_by_code(tmp_path, monkeypatch, setting):
    """DH: a picture the eye could not read, after its one re-read, is moved by code as a still - no clip is bought on it, nothing new is paid."""
    ep = "SHM6D"; stills = _stills(monkeypatch); first = []
    def answer(i, n, mk):
        if not first: first.append(_kling(mk)["i"])
        return None if i == first[0] else FINE
    ev, made, lines, m = _make(tmp_path, monkeypatch, setting, ep, answer=answer, whole=True)
    k = first[0]; shot = next(s for s in made if s["i"] == k); assert shot["type"] == "still" and shot.get("move"), shot      # CUTS (22 Dec 2026): the plan says what the shot became, so its later views are stills too
    assert len(_of(ev, "eye", k)) == 2 and [ev[n][2] for n in _of(ev, "still", k)] == [f"{ep}|{k}"], ev      # one re-read, no re-make
    assert not _of(ev, "clip", k) and k in stills, (ev, stills)
    assert m and os.path.exists(m["path"]), m                                                                  # made, not lost


@pytest.mark.parametrize("why", ["time", "slow"])
def test_an_eye_closed_for_time_or_slowness_turns_the_rest_to_stills(tmp_path, monkeypatch, setting, why):
    """DH: once the eye is closed (too little of the job's time, or a look too slow), every later picture is not read: each is a still moved by
    code, no clip is bought on it; the Short is made, not lost. MOVED BY MEND 2: when the job's time has run out for the one look over all the pictures
    too, the film judge can never pass the Short - it stops there, nothing bought and nothing moved by code, its place owed."""
    import threading, time
    ep = "SHM6E" + why[0].upper(); stills = _stills(monkeypatch); slow = []
    if why == "time": _clock(monkeypatch, 24)
    else: monkeypatch.setattr(SH, "PICTURE_LOOK_S", 0.2, raising=False)
    def answer(i, n, mk):
        if why == "slow" and i == 0 and n == 1: slow.append(threading.current_thread()); time.sleep(1.5)
        return FINE
    if why == "time":
        ev, made, lines, _ = _make(tmp_path, monkeypatch, setting, ep, answer=answer, ends=SH.StillsHeld)
        assert not [e for e in ev if e[0] in ("eye", "clip")] and stills == [], (ev, stills); return
    try: ev, made, lines, m = _make(tmp_path, monkeypatch, setting, ep, answer=answer, whole=True)
    finally:
        for t in slow:
            if t is not threading.current_thread(): t.join(5)
    pics = [s["i"] for s in made]
    assert not [i for i in pics if _of(ev, "clip", i)] and set(pics) <= set(stills), (ev, stills)
    assert m and os.path.exists(m["path"]), m
