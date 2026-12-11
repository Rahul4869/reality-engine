"""JOB 19 item 3 (job 15 F1): NO DUPLICATE UPLOAD. A final 200 from YouTube whose answer holds no readable video id is "done, id unknown": the
upload is never tried again, no second session is opened, a ledger row keeps the session (the next run asks it first) and ONE alarm tells him.
The red case of job 15 is tests/test_duet_outage_youtube.py. Real path of publish.yt_upload against a planted network; fake mode otherwise."""
import pytest
from whatifs import core, publish as PUB
from tests import duet_outage_kit as K
from tests.test_duet_outage_youtube import live, _up, _yt, UPL, SESSION      # noqa: F401 (the fixture)


def test_done_without_an_id_is_held_with_one_alarm_and_never_uploaded_again(live, monkeypatch):
    net = K.install(monkeypatch, _yt(put=lambda kw: K.Resp(200, {"kind": "youtube#video"}))); K.waits(monkeypatch)
    with pytest.raises(PUB.UploadIdLost): _up(live)
    assert net.count(UPL, "POST") == 1 and net.count(SESSION, "PUT") == 1, net.calls
    alarms = [r for r in K.owner_rows() if r.get("kind") == "pipeline_stop"]
    assert len(alarms) == 1 and "did not say which video it is" in alarms[0]["text"] and "not uploaded again" in alarms[0]["text"], alarms
    rows = [r for r in core.store().rows("Upload_Hashes") if str(r.get("yt_id")).startswith(PUB.UNKNOWN_UP)]
    assert len(rows) == 1 and SESSION in rows[0]["yt_id"], rows
    # the next run: the session is asked first; it still says done with no id - nothing is uploaded, it raises
    net2 = K.install(monkeypatch, _yt(put=lambda kw: K.Resp(200, {"kind": "youtube#video"})))
    with pytest.raises(RuntimeError, match="no id"): PUB.orphan("sha-script-1")
    assert net2.count(UPL, "POST") == 0


def test_a_session_asked_again_that_says_done_without_an_id_is_never_replaced(live, monkeypatch):
    """The first chunk is cut; the question to the session answers 200 with no id: held at once - no second session (publish.py: never session.clear())."""
    seen = {"n": 0}
    def put(kw):
        seen["n"] += 1
        if seen["n"] == 1: raise K.requests.exceptions.ConnectionError("cut (planted)") if hasattr(K, "requests") else RuntimeError("x")
        return K.Resp(200, {"kind": "youtube#video"})
    net = K.install(monkeypatch, _yt(put=put)); K.waits(monkeypatch)
    with pytest.raises(PUB.UploadIdLost): _up(live)
    assert net.count(UPL, "POST") == 1


def test_resume_point_reads_done_without_an_id_as_done(monkeypatch):
    monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "x"})
    monkeypatch.setattr(PUB.requests, "put", lambda url, **k: K.Resp(200, {"kind": "youtube#video"}))
    assert PUB._resume_point("https://up.example/s", 10) == ("done", None)


def test_the_alarm_names_the_video_by_its_title_never_by_an_id(live, monkeypatch):
    """JOB 19 (3): the words he reads name the video as he knows it - its title - never the episode id or the file's name."""
    monkeypatch.setitem(core.JOB, "episode", "EP202612130900")
    K.install(monkeypatch, _yt(put=lambda kw: K.Resp(200, {"kind": "youtube#video"}))); K.waits(monkeypatch)
    with pytest.raises(PUB.UploadIdLost): _up(live)
    text = [r for r in K.owner_rows() if r.get("kind") == "pipeline_stop"][0]["text"]
    assert text.startswith('The upload of "What if the tide stopped" reached YouTube') and "EP2026" not in text and "master.mp4" not in text, text
