"""Launch checks: the zero-cost upload check, the private-lock detector and the uploads-open rule. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import hashlib, os, subprocess, tempfile, time
from whatifs.core import S, env, log, scrub, set_setting, iso, now_utc, parse_iso, FAKE
from whatifs import notify as NT
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709


def lock_state():
    v = str(S("UPLOAD_LOCK") or "unknown").strip().lower()
    return v if v in ("on", "off", "unknown") else "unknown"


def uploads_open():
    """True when a public upload is known to work: the upload check passed (UPLOAD_LOCK = off) or the old API audit is approved."""
    if lock_state() == "off": return True
    try:
        from whatifs.manage import audit_state
        return audit_state() == "approved" and lock_state() != "on"
    except Exception: return False


def _status(key, ok, msg):
    try:
        from whatifs.manage import status
        status(key, ok, msg)
    except Exception as e: log(f"Setup_Status {key} not written: {e}", "WARN")


def _test_clip(out_dir):
    """A 20-second, 1280x720 clip (dark frame + quiet tone). Pure ffmpeg, no paid call."""
    path = os.path.join(out_dir, "upload_check.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0x151A2E:s=1280x720:r=30:d=20",
           "-f", "lavfi", "-i", "sine=frequency=220:sample_rate=48000:duration=20", "-shortest",
           "-c:v", "libx264", *TC.TAGS, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", path]
    subprocess.run(cmd, check=True, timeout=120)
    return path


HD_WAIT_S = 1200          # so long the check by hand waits for YouTube's sharp copy of its clip

def _ours(PUB):
    """Does the key this job holds open our own channel: a key of its own, the channel Setup marked, or the one whose id is written down? None = YouTube did not say."""
    got = PUB.channel_print(); mine = str(S("YT_CHANNEL_OURS") or "").strip()
    return None if not got else bool(env("G_REFRESH_YT")) or got in (str(S("YT_CHANNEL_MARK") or "").strip(), hashlib.sha256(mine.encode()).hexdigest()[:16] if mine else "")

def _open_uploads():
    """A lock that was found stays: a private clip and a free read do not prove it gone."""
    if lock_state() != "on": set_setting("UPLOAD_LOCK", "off"); set_setting("API_AUDIT_STATUS", "approved"); _status("youtube_api_audit", True, "not needed: YouTube lifted the private lock on 2 Nov 2026")

def _could_not(why):
    set_setting("UPLOAD_CHECK_AT", iso()); _status("upload_check", False, f"could not run yet: {why[:160]} (it retries in 6 h; nothing is spent)")
    log(f"upload check could not run: {why}", "WARN"); return "upload check could not run"

def free_check():
    """The upload check's free reading alone: does our key open a channel? No clip is made or sent, so the tick's machine, which has no ffmpeg, may ask it too. Never raises."""
    if lock_state() == "off": return "upload check already passed (UPLOAD_LOCK = off)"
    from whatifs import publish as PUB
    try:
        if _ours(PUB) is None: return _could_not("YouTube did not say which channel our key opens")
        set_setting("UPLOAD_CHECK_AT", iso()); _open_uploads(); _status("upload_check", True, "passed: our key opens a channel; no clip was sent (by hand: the workflow Upload check)"); log("upload check passed: UPLOAD_LOCK = off"); return "passed"
    except Exception as e: return _could_not(scrub(e))


def upload_check(force=False):
    """The free upload check. By itself, before the first paid call of a Sheet that never ran it: one read, does our key open a channel; NO clip is sent. By hand (force: the workflow "Upload check"): one dark clip goes up PRIVATE with its AI answer,
    its hash and its row on tab HD_Wait, is read back and STAYS; nothing is deleted, and our own channel never gets it. Whether a film can be public is said by the HD gate at the first one (lock_detected). Never raises."""
    if not force: return free_check()
    from whatifs import hdgate as HG, publish as PUB, release as REL
    try:
        ours = _ours(PUB)
        if ours is None: return _could_not("YouTube did not say which channel our key opens")
        if ours: return "not sent: this key opens our own channel, and the dark clip never goes there"
        with tempfile.TemporaryDirectory() as td: vid = PUB.yt_upload(_test_clip(td), f"Upload check {iso()[:10]}", "A dark test clip of twenty seconds. It stays private.", ["test"], privacy="private", ai_label=True, verify=False, guard=False)
        end = time.time() + HD_WAIT_S; t0 = now_utc(); got = PUB.yt_read(vid)
        while not HG.ready(got) and time.time() < end and not FAKE: time.sleep(REL.POLL_S); PUB.fresh(vid); got = PUB.yt_read(vid) or got
        HG.keep(vid, got, t0)
    except PUB.ByHand: log(said := "not sent: PROGRAM_UPLOADS_ON is FALSE, the program's door refused the clip, as it must"); return said
    except Exception as e: return _could_not(scrub(e))
    set_setting("UPLOAD_CHECK_AT", iso()); _open_uploads()
    said = f"the clip is up, {got.get('privacy') or 'its privacy was not read'}, and stays; AI answer: { {True: 'yes', False: 'no'}.get(got.get('ai'), 'YouTube does not show it')}; HD: {'yes' if HG.ready(got) else 'no'}; the channel's figures of 28 days: {PUB.yt_figures()}"
    _status("upload_check", got.get("privacy") == "private" and got.get("ai") is not False, said); log("upload check: " + said); return said


def due_check():
    """True when the upload check should run now: the lock state is unknown and the last attempt is older than 6 hours."""
    if lock_state() != "unknown": return False
    last = parse_iso(S("UPLOAD_CHECK_AT"))
    return not last or (now_utc() - last).total_seconds() > 6 * 3600


def lock_detected(vid, issues):
    """Called when YouTube kept an upload private against our request. Holds production through the gate (no money wasted)."""
    set_setting("UPLOAD_LOCK", "on")
    _status("upload_check", False, "LOCKED: YouTube kept an upload private. New videos are paused (nothing is spent). See the email.")
    log(f"UPLOAD LOCK detected on {vid}: {'; '.join(issues)}", "ERROR")
    last = parse_iso(S("UPLOAD_LOCK_ALERT_AT"))
    if last and (now_utc() - last).total_seconds() < 86400: return
    set_setting("UPLOAD_LOCK_ALERT_AT", iso())
    try:
        from whatifs import publish as PUB
        NT.mail("uploads_private", "URGENT: YouTube is keeping uploads private again", dedupe_key="uploads_private", html=
                  "<p>An upload came back <b>private</b> even though the pipeline asked for it to be visible. New videos are paused, so no money is spent on videos nobody can see.</p>"
                  f"<p>Video: <a href='https://studio.youtube.com/video/{vid}/edit'>open in Studio</a>.</p>"
                  "<p>What happens next: new videos wait. You can publish a finished video yourself: open it in the YouTube Studio app and set it to Public (about 1 minute).</p>"
                  "<p>When a video can be public again, switch off \"Upload lock\" on your dashboard, under Settled, Controls. Production then goes on.</p>")
    except Exception as e: log(f"lock alert email failed: {e}", "WARN")
