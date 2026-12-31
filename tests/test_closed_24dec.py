"""24 Dec 2026, what an outside reader's three simulated lives showed: nothing paid begins while YouTube is not proven open, what his silence approved meanwhile counts, and a clip is never held whole in memory."""
import datetime as dt, subprocess
import pytest
from whatifs import core, episode as EP, launch as LA, release as REL, shorts2 as SH, storypics as SP
from tests.channel_mark import mark_our_channel

NOW = dt.datetime(2026, 12, 27, 9, 0, tzinfo=dt.timezone.utc)

class Past(Exception): """The run went on behind the door."""

@pytest.fixture
def unread(setting, monkeypatch):
    """The free upload check is due and cannot run (YouTube does not answer): launch.upload_check then returns words and raises nothing."""
    from whatifs import publish as PUB
    setting("UPLOAD_LOCK", "unknown"); setting("UPLOAD_CHECK_AT", ""); monkeypatch.setattr(LA, "FAKE", False); monkeypatch.setattr(LA, "_test_clip", lambda d: "clip.mp4")
    def away(*a, **k): raise RuntimeError("YouTube 503")
    monkeypatch.setattr(PUB, "yt_upload", away); monkeypatch.setattr(PUB, "channel_print", away)      # by itself the check only reads which channel the key opens (26 Dec 2026)
    def past(*a, **k): raise Past()
    from whatifs import publicdoor as DOOR
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); monkeypatch.setattr(SH, "order_due", past); return past

def test_no_short_begins_while_the_upload_check_could_not_run(unread, setting):
    for _ in "12": assert SH.run(force=True, now=NOW) == {"ok": False, "skipped": "upload_check_unread"}      # at the check itself, and in the six hours before it is asked again
    setting("UPLOAD_LOCK", "off")
    with pytest.raises(Past): SH.run(force=True, now=NOW)

def test_no_long_video_begins_then_either(unread, monkeypatch, setting):
    setting("OWNER_VERDICT_ON", "TRUE"); setting("OWNER_VERDICT_SINCE", "2026-12-01T00:00:00Z"); setting("PREFLIGHT_ON", "TRUE")
    monkeypatch.setattr(EP.PF, "check", unread)
    assert EP.produce("2026-12-28T17:00:00Z", episode_id="EPCL1") == {"ok": False, "skipped": "upload_check_unread"}
    setting("UPLOAD_LOCK", "off")
    with pytest.raises(Past): EP.produce("2026-12-28T17:00:00Z", episode_id="EPCL1")

def _silent(sid, h): core.store().append("Specials", [{"id": sid, "kind": "short", "status": "AWAITING_APPROVAL", "checks": "pass", "made": core.iso(NOW - dt.timedelta(hours=h)), "ts": core.iso(NOW - dt.timedelta(hours=h))}]); \
    core.store().append("Owner_Actions", [{"id": "A" + sid, "kind": "special_ready", "episode_id": sid, "status": "DEFAULTED", "created": core.iso(NOW - dt.timedelta(hours=h))}])

def test_films_his_silence_approved_while_youtube_is_shut_hold_the_next_purchase_and_he_is_told(setting, monkeypatch):
    from whatifs import notify as NT
    mark_our_channel(); setting("UPLOAD_LOCK", "unknown"); _silent("SHCL1", 60); assert REL.no_way_up(NOW) == ""; _silent("SHCL2", 40)
    core.store().append("Specials", [{"id": "SHCL3", "kind": "short", "status": "UPLOAD_WAITING (uploads are not confirmed open)", "checks": "pass", "made": core.iso(NOW - dt.timedelta(hours=30)), "ts": core.iso(NOW - dt.timedelta(hours=30))}])
    assert sorted(REL.shut_out(NOW)) == ["SHCL1", "SHCL2", "SHCL3"] and "3 finished Shorts wait" in REL.no_way_up(NOW)
    got = []; monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: got.append((kind, text))); REL.way_up_tell(NOW); assert len(got) == 1 and "3 finished Shorts have waited" in got[0][1]
    setting("UPLOAD_LOCK", "off"); assert REL.shut_out(NOW) == []      # open again: the next tick sends them

def test_a_film_that_waits_for_his_own_answer_is_not_counted(setting):
    setting("UPLOAD_LOCK", "unknown"); _silent("SHCL4", 5); _silent("SHCL5", 5)
    for s in ("SHCL4", "SHCL5"): core.store().update("Owner_Actions", "id", "A" + s, {"status": "OPEN"})
    assert REL.shut_out(NOW) == []

def test_a_clip_is_read_picture_by_picture_and_only_the_wanted_ones_are_kept(tmp_path, monkeypatch):
    import cv2
    p = str(tmp_path / "c.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "gradients=s=160x284:d=2:r=24:speed=0.2", "-pix_fmt", "yuv420p", p], check=True)
    kept, real = [], cv2.VideoCapture
    class Cap:
        def __init__(s, *a): s.c = real(*a)
        def read(s, *a): ok, f = s.c.read(*a); kept.append(ok); return ok, f
        def retrieve(s, *a): ok, f = s.c.retrieve(*a); kept.append(ok); return ok, f
        def __getattr__(s, k): return getattr(s.c, k)
    whole = real(p); every = []
    while (x := whole.read())[0]: every.append(x[1])
    monkeypatch.setattr(cv2, "VideoCapture", Cap); got = SP.frames(p, 5); assert len(got) == 5 and sum(kept) == 5
    import numpy as np
    for i, im in enumerate(got): assert (np.asarray(im)[:, :, ::-1] == every[round(i * (len(every) - 1) / 4)]).all()
    assert len(SP.frames(p)) == max(5, round(SP.A_SECOND * 2)) and SP.frames(str(tmp_path / "none.mp4")) == []
