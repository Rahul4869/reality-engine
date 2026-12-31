"""PATCH2 lane P (publish and the money log). P1 an upload whose open session could not be asked on its last tries leaves ONE ledger row and ONE alarm,
and the next run asks YouTube first - never a second copy on a guess. P2 a fal job that was SENT and whose answer was lost or cannot be read leaves
its cost row, marked unsettled. P3 free footage is asked once; only a PAID file is fetched again. P7 the two PATCH1 A1 fixes that had no failing
test: the restyle row and the still on the Model Steward's road. Fake mode, no keys, no network: every real-path test stands in the requests."""
import json, os, types
import pytest, requests
from whatifs import core, media as MD


def _rows(ep):
    core.flush_costs()
    return [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == ep]

def _inr(usd): return round(usd * core.S("USD_INR", float), 2)

class _R:
    """A stand-in reply: status, JSON body (unreadable=True: a body json() cannot read), headers, and raise_for_status as requests has it."""
    def __init__(self, code, body=None, headers=None, unreadable=False):
        self.status_code = code; self._b = body if body is not None else {}; self.headers = headers or {}; self.text = json.dumps(self._b); self._bad = unreadable
    def json(self):
        if self._bad: raise ValueError("Expecting value: line 1 column 1 (char 0)")
        return self._b
    def raise_for_status(self):
        if self.status_code >= 400: raise requests.HTTPError(f"{self.status_code}: {self.text}")

class _Stream:
    """A stand-in streamed download, as `requests.get(..., stream=True)` gives it."""
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def raise_for_status(self): pass
    def iter_content(self, n): yield b"paid-bytes"

def _made(cmd, **k):
    """A stand-in `subprocess.run` for restyle's ffmpeg call: its output file (the last argument) is written, nothing is run."""
    with open(cmd[-1], "wb") as f: f.write(b"src")

RESTYLE = {"id": "m/restyle", "min_s": 1, "max_s": 10, "usd_s": {"-": 0.1}}          # a restyle row: 1-10 seconds at 0.1 USD a second


# ------------------------------------------------------------------ P1: an upload lost while asking is told once; YouTube is asked before any new upload
WORDS = ("The upload of EPPATCH2UP may or may not have reached YouTube: the connection was lost while asking. If it is there, it goes public by itself "
         "at Thu 1 Jan, 3:30 pm unless it is looked at in YouTube Studio first. Nothing is uploaded again until YouTube has been looked at - the next "
         "run checks there first.")      # JOIN4: his India time (JOIN3 P3, his item 638) - was "at 2099-01-01 10:00 UTC"

def test_an_upload_lost_while_asking_is_told_once_and_youtube_is_asked_before_any_new_upload(monkeypatch, tmp_path, setting):
    """The REAL yt_upload on stand-in requests, the ledger on: the start answers a session, every chunk answers 500, the question to the session is
    lost on BOTH remaining tries. It gives up as before and now leaves ONE Upload_Hashes row "upload_unknown <bytes> <session>" and ONE alarm
    (pipeline_stop, key upunknown|<episode>, the desk's words; D3: when the copy would go public by itself). The next run's `orphan` asks that session
    FIRST: lost again - it raises (nothing is uploaded); it holds the video - the row takes the id and the id is adopted, no second start; a session
    holding part of a video settles to no video; D1: an answer that does not say (a 503) raises and keeps the row. Without the ledger, or with no
    script, the alarm says that nothing checks first. PLANTED: the give-up handler removed; `orphan` skipping the unknown row; a 503 read as no video."""
    from whatifs import publish as PUB
    setting("ANTI_MYTH_ON", "TRUE"); monkeypatch.setitem(core.JOB, "episode", "EPPATCH2UP")
    S1, S2, S3 = (PUB.UP + "videos?uploadType=resumable&upload_id=" + s for s in ("s1", "s2", "s3"))          # D2: sessions live under YouTube's own upload address
    v = tmp_path / "p2.mp4"; v.write_bytes(b"p2-bytes"); starts, asks, answers = [], [], ["lost", "lost"]
    def post(url, **k):
        starts.append(url); return _R(200, {}, {"Location": S1})
    def put(url, headers=None, **k):
        if str((headers or {}).get("Content-Range", "")).startswith("bytes */"):          # a session is asked how much it holds
            a = answers.pop(0); asks.append((url, a))
            if a == "lost": raise requests.ConnectionError("planted: the question was lost")
            if a == "noid": return _R(200, {"id": ""})                                       # REVIEW_P round 2: a finished upload whose id is empty
            return _R(200, {"id": "VIDPATCH2"}) if a == "done" else (_R(503, {"error": {"code": 503}}) if a == "busy" else _R(308, {}, {"Range": "bytes=0-3"}))
        return _R(500, {"error": {"code": 500, "message": "backendError"}})                # every chunk: a server error
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "x"})
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": True)
    monkeypatch.setattr(PUB.requests, "post", post); monkeypatch.setattr(PUB.requests, "put", put); monkeypatch.setattr(PUB.time, "sleep", lambda s: None)
    def led(): return [(r["yt_id"], r["kind"], r["script_sha"], r["public_at"]) for r in core.store().rows("Upload_Hashes")]
    def alarms(ep): return [x for x in core.store().rows("Owner_Actions") if x.get("dedupe_key") == f"upunknown|{ep}"]
    with pytest.raises(RuntimeError, match="could not be asked"):
        PUB.yt_upload(str(v), "t", "d", [], publish_at="2099-01-01T10:00:00Z", verify=False, hd_gate=False, script_sha="s-p2")
    mark = f"upload_unknown 8 {S1}"
    assert len(starts) == 1 and [a for _u, a in asks] == ["lost", "lost"] and led() == [(mark, "long", "s-p2", "")], (starts, asks, led())
    assert core.store().rows("Upload_Hashes")[0]["file_sha"] == PUB._file_sha(str(v))
    al = alarms("EPPATCH2UP")
    assert len(al) == 1 and al[0]["kind"] == "pipeline_stop" and al[0]["text"] == WORDS, al
    answers.append("lost")                                                                                  # the next run: the session is asked first
    with pytest.raises(RuntimeError, match="could not be asked"): PUB.orphan("s-p2")
    assert led() == [(mark, "long", "s-p2", "")] and len(starts) == 1                                       # nothing settled, nothing uploaded
    answers.append("done")
    assert PUB.orphan("s-p2") == "VIDPATCH2" and led() == [("VIDPATCH2", "long", "s-p2", "")] and len(starts) == 1, (led(), starts)      # adopted, never sent again
    assert PUB.orphan("s-p2") == "VIDPATCH2" and len(asks) == 4                                             # settled: not asked again
    core.store().append("Upload_Hashes", [{"ts": core.iso(core.now_utc()), "yt_id": f"upload_unknown 8 {S2}", "kind": "long", "file_sha": "f",
                                           "script_sha": "s-p2b", "public_at": ""}])
    answers.append("part")
    assert PUB.orphan("s-p2b") == "" and asks[-1] == (S2, "part") and led()[-1] == ("", "long", "s-p2b", ""), (asks, led())      # part of a video = no video
    assert len(alarms("EPPATCH2UP")) == 1                                                                   # still ONE alarm
    core.store().append("Upload_Hashes", [{"ts": core.iso(core.now_utc()), "yt_id": f"upload_unknown 8 {S3}", "kind": "long", "file_sha": "f",
                                           "script_sha": "s-p2c", "public_at": ""}])
    answers.append("busy")                                                                                  # REVIEW_P D1: a 503 to the question is no answer: nothing settled, nothing uploaded
    with pytest.raises(RuntimeError, match="could not be asked"): PUB.orphan("s-p2c")      # 24 Dec 2026: a 5xx is "ask later"
    assert led()[-1] == (f"upload_unknown 8 {S3}", "long", "s-p2c", "") and asks[-1] == (S3, "busy"), led()
    answers.append("noid")                                                                                  # REVIEW_P round 2: a 200 whose id is empty is a finished upload, never "no video"
    with pytest.raises(RuntimeError, match="answered done with no id"): PUB.orphan("s-p2c")
    assert led()[-1] == (f"upload_unknown 8 {S3}", "long", "s-p2c", "") and asks[-1] == (S3, "noid"), led()
    monkeypatch.setitem(core.JOB, "episode", "EPPATCH2UQ"); answers.extend(["lost", "lost"])                # without the ledger: the alarm says what is true
    with pytest.raises(RuntimeError, match="could not be asked"): PUB.yt_upload(str(v), "t", "d", [], verify=False, hd_gate=False, ledger=False)
    al = alarms("EPPATCH2UQ")
    assert len(al) == 1 and al[0]["text"].endswith("nothing here checks it first, so it can be uploaded a second time.") and len(led()) == 3 and len(starts) == 2, (al, led())
    assert " If it is there, it may already be public. " in al[0]["text"], al                               # D3: an upload sent public (no slot) says so
    monkeypatch.setitem(core.JOB, "episode", "EPPATCH2UR"); answers.extend(["lost", "lost"])                # REVIEW_P: a long upload with no script (Case Files, spinoff.py) - no `orphan` ever asks its row
    with pytest.raises(RuntimeError, match="could not be asked"): PUB.yt_upload(str(v), "t", "d", [], verify=False, hd_gate=False)
    al = alarms("EPPATCH2UR")
    assert len(al) == 1 and al[0]["text"].endswith("nothing here checks it first, so it can be uploaded a second time.") and led()[-1] == (mark, "long", "", "") and len(starts) == 3, (al, led())

def test_a_ledger_row_naming_another_address_gets_no_request_and_nothing_is_uploaded(monkeypatch, setting):
    """PATCH2 D2 (REVIEW_P): a ledger row is a Sheet cell. An "upload_unknown" row whose address is not under YouTube's own upload address (PUB.UP) -
    another host, a look-alike host, or no address at all - is never asked: no request leaves and the owner's Google token is never taken; `orphan`
    raises, so the episode uploads nothing (episode.py:1001 runs before its upload, outside any try); the row stays; ONE alarm (upbad|<episode>).
    PLANTED: the address check removed (the planted host is asked, answers done, and its id is adopted)."""
    from whatifs import publish as PUB
    setting("ANTI_MYTH_ON", "TRUE"); monkeypatch.setitem(core.JOB, "episode", "EPPATCH2BAD"); calls = []
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: calls.append("token") or {"Authorization": "x"})
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": True)
    for verb in ("get", "post", "put"): monkeypatch.setattr(PUB.requests, verb, lambda url, *a, **k: calls.append(url) or _R(200, {"id": "VIDBAD"}))
    bad = ["upload_unknown 8 https://evil.example/upload/youtube/v3/videos?upload_id=x",                    # another host
           "upload_unknown 8 https://www.googleapis.com.evil.example/upload/youtube/v3/videos?upload_id=y",   # a look-alike host
           "upload_unknown 8"]                                                                              # no address at all
    core.store().append("Upload_Hashes", [{"ts": core.iso(core.now_utc()), "yt_id": m, "kind": "long", "file_sha": "f", "script_sha": f"s-bad{i}", "public_at": ""}
                                          for i, m in enumerate(bad)])
    for i in range(len(bad)):
        with pytest.raises(RuntimeError, match="names no YouTube upload address"): PUB.orphan(f"s-bad{i}")
    assert calls == [] and [r["yt_id"] for r in core.store().rows("Upload_Hashes")] == bad, calls        # not one request, not one token; every row kept
    al = [x for x in core.store().rows("Owner_Actions") if x.get("dedupe_key") == "upbad|EPPATCH2BAD"]
    assert len(al) == 1 and al[0]["kind"] == "pipeline_stop" and "nothing is uploaded" in al[0]["text"], al

def test_a_lost_chunk_is_logged_without_its_upload_session(monkeypatch, tmp_path):
    """PATCH2 D5 (REVIEW_P): requests' error text holds the session's address with its upload_id; the chunk retry's log line (the public Actions log)
    carries "upload_id=***" instead. PLANTED: the line put back to log the raw error."""
    from whatifs import publish as PUB
    v = tmp_path / "d5.mp4"; v.write_bytes(b"d5"); logs = []; loc = PUB.UP + "videos?uploadType=resumable&upload_id=SECRET-SESSION-1"
    def put(url, headers=None, **k):
        if str((headers or {}).get("Content-Range", "")).startswith("bytes */"): return _R(200, {"id": "VIDD5"})
        raise requests.ConnectionError(f"Max retries exceeded with url: {url} (planted)")
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "x"}); monkeypatch.setattr(PUB.time, "sleep", lambda s: None)
    monkeypatch.setattr(PUB.requests, "post", lambda url, **k: _R(200, {}, {"Location": loc})); monkeypatch.setattr(PUB.requests, "put", put)
    monkeypatch.setattr(PUB, "log", lambda msg, *a, **k: logs.append(str(msg)))
    assert PUB.yt_upload(str(v), "t", "d", [], ledger=False, verify=False, hd_gate=False) == "VIDD5"
    said = [m for m in logs if m.startswith("upload chunk retry: ")]
    assert len(said) == 6 and all("upload_id=***" in m and "SECRET-SESSION-1" not in m for m in said), said


# ------------------------------------------------------------------ P2: a fal job that was sent and whose answer was lost or unreadable
def test_a_fal_job_whose_answer_was_lost_or_unreadable_leaves_its_unsettled_row(monkeypatch, tmp_path):
    """fal_run: a submit SENT whose answer timed out on the read, a 2xx submit answer that cannot be read, and a COMPLETED job whose answer cannot be
    read are FalUnsettled (fal may bill them); a submit that never connected stays a plain error. Through a buyer the lost submit leaves its Cost_Log
    row, marked unsettled (PATCH1 A1's row). PLANTED: either raise put back to a plain RuntimeError."""
    monkeypatch.setattr(MD.time, "sleep", lambda s: None)
    def lost(url, **k): raise requests.exceptions.ReadTimeout("read timed out")
    monkeypatch.setattr(MD.requests, "post", lost)
    with pytest.raises(MD.FalUnsettled, match="^fal submit unread"): MD.fal_run("m/x", {})
    def never(url, **k): raise requests.exceptions.ConnectTimeout("never connected")
    monkeypatch.setattr(MD.requests, "post", never)
    with pytest.raises(requests.exceptions.ConnectTimeout) as e: MD.fal_run("m/x", {})
    assert not isinstance(e.value, MD.FalUnsettled)                                                         # nothing was sent: nothing is billed
    monkeypatch.setattr(MD.requests, "post", lambda url, **k: _R(200, unreadable=True))
    with pytest.raises(MD.FalUnsettled, match="^fal submit answer unreadable"): MD.fal_run("m/x", {})
    monkeypatch.setattr(MD.requests, "post", lambda url, **k: _R(200, {"status_url": "https://q.invalid/status", "response_url": "https://q.invalid/result"}))
    monkeypatch.setattr(MD.requests, "get", lambda url, **k: _R(200, {"status": "COMPLETED"}) if url.endswith("/status") else _R(200, unreadable=True))
    with pytest.raises(MD.FalUnsettled, match="^fal reply unreadable"): MD.fal_run("m/x", {})
    monkeypatch.setattr(MD.requests, "post", lost)
    with pytest.raises(MD.FalUnsettled): MD._fal_video("m/x", "http://i", None, "p", str(tmp_path / "c.mp4"), "EPPATCH2F", True, 0.5)
    rows = _rows("EPPATCH2F")
    assert len(rows) == 1 and (rows[0]["item"], rows[0]["provider"], rows[0]["basis"]) == ("hero_clip", "fal", "unsettled"), rows
    assert float(rows[0]["inr"]) == pytest.approx(_inr(0.5)), rows


# ------------------------------------------------------------------ P3: free footage is asked once; a paid file is fetched again
def test_a_free_clip_is_asked_once_and_a_paid_picture_is_fetched_again(monkeypatch, tmp_path, setting):
    """A dead link of FREE footage (NASA, Pexels) fails at once - one request, no wait - and its caller takes the next candidate; a PAID file whose
    download drops once (a picture, a clip, a restyle) is fetched again (PATCH1 A1), never bought again. PLANTED: a free caller on the paid road (a
    wait, then three requests); a paid caller on the one-try road (the drop ends it)."""
    gets = []
    def get(url, **k):
        if "images-api.nasa.gov" in url:
            return _R(200, {"collection": {"items": [{"href": "https://n/0", "data": [{"nasa_id": "d4", "title": "Storm from orbit", "keywords": []}]}]}})
        if url.startswith("https://n/"): return _R(200, ["http://files/d4~medium.mp4"])
        if "api.pexels.com" in url:
            return _R(200, {"videos": [{"id": 13, "url": "https://www.pexels.com/video/ocean-waves-from-above-13/", "duration": 9, "user": {"name": "C"},
                                        "video_files": [{"width": 1920, "link": "https://files/13"}]}]})
        gets.append(url); raise requests.exceptions.ConnectionError(f"dead link {len(gets)}")
    monkeypatch.setattr(MD.requests, "get", get); monkeypatch.setattr(MD.time, "sleep", lambda s: pytest.fail("a free clip never waits"))
    monkeypatch.setattr(MD, "env", lambda k: "k" if k == "PEXELS_KEY" else "")
    with pytest.raises(requests.exceptions.ConnectionError, match="dead link 1"): MD._nasa("storm", str(tmp_path / "n.mp4"))
    with pytest.raises(requests.exceptions.ConnectionError, match="dead link 2"): MD._pexels("waves", str(tmp_path / "x.mp4"))
    assert gets == ["https://files/d4~medium.mp4", "https://files/13"], gets                                # one request each
    gets.clear()
    def once_down(url, **k):
        gets.append(url)
        if len(gets) == 1: raise requests.exceptions.ConnectionError("the line dropped")
        return _Stream()
    monkeypatch.setattr(MD.requests, "get", once_down); monkeypatch.setattr(MD.time, "sleep", lambda s: None)
    monkeypatch.setattr(MD, "FAKE", False); monkeypatch.setattr(MD, "fal_allowed", lambda: True); setting("MODEL_STEWARD_ON", "FALSE")
    monkeypatch.setattr(MD, "fal_run", lambda model, args, timeout=900: {"images": [{"url": "https://x.invalid/i.jpg"}]})
    p = str(tmp_path / "s.jpg")
    assert MD.still("a harbour at night", p, "EPPATCH2D") == (p, "https://x.invalid/i.jpg") and gets == ["https://x.invalid/i.jpg"] * 2, gets
    with open(p, "rb") as f: assert f.read() == b"paid-bytes"
    gets.clear(); monkeypatch.setattr(MD, "fal_run", lambda model, args, timeout=900: {"video": {"url": "https://x.invalid/v.mp4"}})      # a paid clip
    c = str(tmp_path / "c.mp4")
    assert MD._fal_video("m/x", "http://i", None, "p", c, "EPPATCH2D", True, 0.5) == c and gets == ["https://x.invalid/v.mp4"] * 2, gets
    from whatifs import clips as CL                                                                         # a paid restyle: fetched again, then judged
    gets.clear(); monkeypatch.setattr(MD, "fal_run", lambda model, args, timeout=900: {"video": {"url": "https://x.invalid/r.mp4"}})
    monkeypatch.setattr(CL, "restyle", lambda within_line=True: RESTYLE); monkeypatch.setattr(CL, "shape_ok", lambda a, b: (False, "planted: the shape is not judged here"))
    monkeypatch.setattr(MD, "subprocess", types.SimpleNamespace(run=_made))
    with pytest.raises(RuntimeError, match="planted: the shape"): MD.restyle(str(tmp_path / "cut.mp4"), "p", str(tmp_path / "r.mp4"), "EPPATCH2D", 3.0)
    assert gets == ["https://x.invalid/r.mp4"] * 2 and not os.path.exists(str(tmp_path / "r.mp4.part")), gets


# ------------------------------------------------------------------ P7: PATCH1 A1's two fixes that no test turned red (PREDICT_BREAKS 4, F1 and F2)
def test_a_restyle_fal_took_but_never_returned_leaves_its_cost_row(monkeypatch, tmp_path):
    """F1: a restyle job fal took and never returned leaves its Cost_Log row in seconds, marked unsettled, then the error goes on and no part file is
    left. PLANTED: the row's line removed (only `raise` left)."""
    from whatifs import clips as CL
    monkeypatch.setattr(MD, "FAKE", False); monkeypatch.setattr(MD, "fal_allowed", lambda: True); monkeypatch.setattr(CL, "restyle", lambda within_line=True: RESTYLE)
    monkeypatch.setattr(MD, "subprocess", types.SimpleNamespace(run=_made))                                # the source at the row's size: a stand-in file
    def unsettled(model, args, timeout=900): raise MD.FalUnsettled("fal timeout")
    monkeypatch.setattr(MD, "fal_run", unsettled); monkeypatch.setattr(MD, "_dl", lambda url, path: pytest.fail("nothing came back: nothing may be downloaded"))
    with pytest.raises(MD.FalUnsettled, match="fal timeout"): MD.restyle(str(tmp_path / "cut.mp4"), "p", str(tmp_path / "r.mp4"), "EPPATCH2R", 3.0)
    rows = _rows("EPPATCH2R")
    assert len(rows) == 1 and (rows[0]["item"], rows[0]["provider"], rows[0]["basis"], int(rows[0]["units"])) == ("restyle_clip", "fal", "unsettled", 3), rows
    assert float(rows[0]["inr"]) == pytest.approx(_inr(0.1 * 3)) and not os.path.exists(str(tmp_path / "r.mp4.part")), rows

def test_a_picture_on_the_stewards_road_leaves_a_row_for_each_job_fal_took(monkeypatch, tmp_path, setting):
    """F2: a still on the Model Steward's road (MODEL_STEWARD_ON TRUE) - the first model's job, taken by fal and never returned, leaves ONE
    unsettled row, and no other model is paid for the same picture (24 Dec 2026), then the error goes on. PLANTED: `_run` put back to `fal_run` on the watched try."""
    from whatifs import steward as STW
    monkeypatch.setattr(MD, "FAKE", False); monkeypatch.setattr(MD, "fal_allowed", lambda: True); setting("MODEL_STEWARD_ON", "TRUE")
    tried = []
    def unsettled(model, args, timeout=900): tried.append(model); raise MD.FalUnsettled("fal timeout")
    monkeypatch.setattr(MD, "fal_run", unsettled); monkeypatch.setattr(MD, "_dl", lambda url, path: pytest.fail("nothing came back: nothing may be downloaded"))
    monkeypatch.setattr(STW, "report_failure", lambda role, mid, err: "m/next-still"); monkeypatch.setattr(STW, "report_success", lambda mid: pytest.fail("nothing worked"))
    with pytest.raises(MD.FalUnsettled, match="fal timeout"): MD.still("a harbour at night", str(tmp_path / "s.jpg"), "EPPATCH2S")
    rows = _rows("EPPATCH2S"); w, h = core.S("STILL_W", int), core.S("STILL_H", int)
    assert tried == [core.S("FAL_STILL_MODEL")], tried
    assert [(r["item"], r["provider"], r["basis"]) for r in rows] == [("image", "fal", "unsettled")], rows
    assert all(float(r["inr"]) == pytest.approx(_inr(MD.still_usd(w, h))) for r in rows), rows
