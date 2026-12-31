"""JOB 15 (every outside service fails in every way): YOUTUBE - the upload (`publish.yt_upload`, a resumable session), the schedule
(`yt_schedule`) and the reading of the numbers (`yt_stats`, `yt_views`) - on their REAL path (publish.FAKE off) against a planted network, and the
Google sign-in under them (`core.google_access`). One failure at a time: the sign-in missing or refused, the quota used up, a time-out, a reply of
the wrong shape, an upload cut half way. What is proven: one session a video (never a second copy), the requests and waits bounded, one alarm."""
import os, pytest, requests
from whatifs import core, publish as PUB, drift as DR
from whatifs.core import S
from tests import duet_outage_kit as K

UPL = "upload/youtube/v3/videos"
SESSION = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&upload_id=XYZ"
QUOTA = K.Resp(403, {"error": {"code": 403, "message": "The request cannot be completed because you have exceeded your quota.", "errors": [{"reason": "quotaExceeded", "domain": "youtube.quota"}]}})


@pytest.fixture
def live(monkeypatch, tmp_path):
    K.real(monkeypatch, PUB)
    monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "Bearer t-test"})
    core.set_setting("ANTI_MYTH_ON", "TRUE"); core.set_setting("YT_QUOTA_ON", "TRUE"); core.set_setting("HD_GATE_ON", "FALSE")
    f = tmp_path / "master.mp4"; f.write_bytes(b"\x00" * 4096)
    return str(f)


def _up(path, sha="sha-script-1"):
    return PUB.yt_upload(path, "What if the tide stopped", "desc", ["tide"], publish_at="2026-12-13T14:00:00Z", verify=False, script_sha=sha)


def _yt(start=None, put=None):
    """YouTube's upload: the session start (POST) and every PUT (a chunk, or the question 'how much do you have')."""
    def answer(method, url, kw):
        if method == "POST" and UPL in url: r = start or K.Resp(200, {}, {"Location": SESSION})
        elif method == "PUT" and url == SESSION: r = put(kw) if put else K.Resp(200, {"id": "VID1"})
        else: raise AssertionError(f"JOB 15: a request to an unplanted address: {method} {url}")
        return r() if callable(r) else r
    return answer


def test_an_upload_cut_half_way_resumes_in_the_same_session(live, monkeypatch):
    """The connection is cut in the middle of the file: the same session is asked where it stands and the rest is sent - ONE session, ONE video."""
    seen = {"n": 0}
    def put(kw):
        seen["n"] += 1
        if seen["n"] == 1: raise requests.exceptions.ConnectionError("connection reset by peer (planted, half way)")
        return K.Resp(200, {"id": "VID1"})
    net = K.install(monkeypatch, _yt(put=put)); K.waits(monkeypatch)
    assert _up(live) == "VID1"
    assert net.count(UPL, "POST") == 1
    assert [r.get("yt_id") for r in core.store().rows("Upload_Hashes")] == ["VID1"]


def test_an_upload_that_never_answers_is_bounded_and_told_once(live, monkeypatch):
    """Every PUT is cut: at most 6 chunk tries and one question a retry (3 retries); the session is never replaced (one start), a ledger row
    'upload_unknown' keeps it, and ONE alarm tells him - not one a try."""
    net = K.install(monkeypatch, _yt(put=lambda kw: K.cut())); slept = K.waits(monkeypatch)
    with pytest.raises(RuntimeError):
        _up(live)
    alarms = [r for r in K.owner_rows() if r.get("kind") == "pipeline_stop"]
    print(f"JOB15 youtube cut for good: {net.count(UPL, 'POST')} starts, {net.count(SESSION, 'PUT')} PUTs, {sum(slept):.0f} s of waits, {len(alarms)} alarm(s)")
    assert net.count(UPL, "POST") == 1 and net.count(SESSION, "PUT") <= 8 and len(alarms) == 1
    assert any(str(r.get("yt_id")).startswith(PUB.UNKNOWN_UP) for r in core.store().rows("Upload_Hashes"))


def test_the_next_run_asks_the_lost_session_before_any_new_upload(live, monkeypatch):
    """Recovery: YouTube is back and the lost session holds the whole video - the next run's look (`publish.orphan`) adopts its id; nothing is
    uploaded again."""
    net = K.install(monkeypatch, _yt(put=lambda kw: K.cut())); K.waits(monkeypatch)
    with pytest.raises(RuntimeError): _up(live)
    net2 = K.install(monkeypatch, _yt(put=lambda kw: K.Resp(200, {"id": "VID1"})))
    assert PUB.orphan("sha-script-1") == "VID1" and net2.count(UPL, "POST") == 0


def test_a_final_answer_of_the_wrong_shape_never_uploads_a_second_copy(live, monkeypatch):
    """FAULT (a second copy on YouTube): the last chunk is answered 200 (the video exists) but its body holds no id (the wrong shape). The retry asks
    the session, which answers 200 again without an id; `_resume_point` reads that as 'session unusable' (publish.py:36-37, `except Exception: return
    None`) and `go` opens a NEW session and uploads the whole file again (publish.py:283-284, `else: session.clear()`): two videos."""
    net = K.install(monkeypatch, _yt(put=lambda kw: K.Resp(200, {"kind": "youtube#video"}))); K.waits(monkeypatch)
    try: _up(live)
    except Exception as e: print(f"JOB15 youtube wrong shape: raised {type(e).__name__}: {str(e)[:120]}")
    print(f"JOB15 youtube wrong shape: {net.count(UPL, 'POST')} sessions started, {net.count(SESSION, 'PUT')} PUTs")
    assert net.count(UPL, "POST") == 1, f"{net.count(UPL, 'POST')} upload sessions were started after YouTube answered 200 (the video exists)"


def test_the_quota_used_up_holds_the_upload_without_asking_again(live, monkeypatch):
    """quotaExceeded on the session start: the bucket is marked for YouTube's day and ONE yt_quota card goes; the retry sends NO request
    (QuotaHeld) - never hammered; the video waits."""
    net = K.install(monkeypatch, _yt(start=QUOTA)); K.waits(monkeypatch)
    with pytest.raises(Exception) as ex:
        _up(live)
    cards = [r.get("kind") for r in K.owner_rows()]
    print(f"JOB15 youtube quota: {net.count(UPL, 'POST')} starts, raised {type(ex.value).__name__}, cards {cards}")
    assert net.count(UPL, "POST") == 1 and DR.yt_exceeded("upload") and cards.count("yt_quota") <= 1
    with pytest.raises(DR.QuotaHeld): _up(live)
    assert net.count(UPL, "POST") == 1


@pytest.mark.parametrize("case,ans", [("key missing", K.Resp(400, {"error": "invalid_request", "error_description": "Missing required parameter: refresh_token"})),
                                      ("key refused", K.Resp(400, {"error": "invalid_grant", "error_description": "Token has been expired or revoked."})),
                                      ("time-out", K.timeout)])
def test_a_dead_sign_in_sends_no_upload_and_is_bounded(live, monkeypatch, case, ans):
    """The Google sign-in under every YouTube call fails: no upload request is ever sent, at most three sign-in tries (core.retry's 3), then it
    raises; a revoked sign-in is told by the pre-flight's out-of-band alarm (preflight._google_signin)."""
    monkeypatch.setattr(PUB, "gheaders", core.gheaders)
    for k in ("G_CLIENT_ID", "G_CLIENT_KEY"): monkeypatch.setenv(k, "x")
    if case != "key missing": monkeypatch.setenv("G_REFRESH", "x")
    core._gtok["main"].update(v=None, exp=0)
    def answer(method, url, kw):
        if "oauth2.googleapis.com" in url: return ans() if callable(ans) else ans
        raise AssertionError(f"JOB 15: an upload request without a sign-in: {method} {url}")
    net = K.install(monkeypatch, answer); K.waits(monkeypatch)
    with pytest.raises(Exception): _up(live)
    assert net.count("oauth2") <= 3 and net.count(UPL) == 0


def test_reading_the_numbers_through_an_outage_writes_no_zero(live, monkeypatch):
    """Reading the numbers: a refused, a timed-out or a wrong-shape read is LEFT OUT (never a zero views), one request a batch, no retry storm."""
    for ans in (K.Resp(401, {"error": {"code": 401}}), K.timeout, K.Resp(200, "<html>502</html>")):
        net = K.install(monkeypatch, lambda m, u, kw, a=ans: a() if callable(a) else a)
        assert PUB.yt_stats(["A", "B"]) == {} and len(net.calls) == 1
        assert PUB.yt_views("A") is None


def test_reading_a_status_of_the_wrong_shape_raises_for_its_caller(live, monkeypatch):
    """yt_status / yt_status_full read `.json()` with no guard (publish.py:570, 576): a 502 page raises ValueError to the caller - recorded
    here as what happens (the callers' own try decides)."""
    K.install(monkeypatch, lambda m, u, kw: K.Resp(502, "<html>502 Bad Gateway</html>"))
    with pytest.raises(ValueError): PUB.yt_status("A")


def test_a_schedule_refused_raises_and_sends_one_write(live, monkeypatch):
    """The schedule: a refused write raises (its caller keeps the video private) after ONE read and ONE write - no retry storm."""
    def answer(method, url, kw):
        if method == "GET": return K.Resp(200, {"items": [{"status": {"privacyStatus": "private"}}]})
        return K.Resp(403, {"error": {"code": 403, "message": "forbidden"}})
    net = K.install(monkeypatch, answer)
    with pytest.raises(RuntimeError): PUB.yt_schedule("VID1", "2026-12-14T14:00:00Z")
    assert len(net.calls) == 2
