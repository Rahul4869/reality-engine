"""PATCH1 lane L-B (publish: a wrong public video, a re-upload). Fake mode, no network: every real-path test stands in the requests it would send.
B1 a Reel that never finishes is not published; B2 a Drive upload tries again and never hands out a link that did not open; B3 a session that cannot
be asked is asked again, never replaced; B4 an upload no row holds is told at once and adopted, never uploaded twice; B5 no Short starts while the
upload check cannot run and the lock is not proven open."""
import datetime as dt, json, os, shutil
import pytest
import requests
from whatifs import core, notify as NT


class _R:
    """A stand-in reply: status, JSON body, headers, and raise_for_status as requests has it."""
    def __init__(self, code, body=None, headers=None):
        self.status_code = code; self._b = body if body is not None else {}; self.headers = headers or {}; self.text = json.dumps(self._b)
    def json(self): return self._b
    def raise_for_status(self):
        if self.status_code >= 400: raise requests.HTTPError(f"{self.status_code}: {self.text}")


# ------------------------------------------------------------------ B1 (B12): a Reel that never finishes processing is never published
def test_a_reel_that_never_finishes_is_not_published(monkeypatch):
    """Instagram answers IN_PROGRESS to all 60 polls: `_ig_finish` raises and sends NO media_publish. A container FINISHED on its third poll is
    published once (the new `else` never fires after a break). PLANTED: the `else` removed - the 61st request is a publish."""
    from whatifs import publish as PUB
    polls, posts, state = [], [], {"answers": None}
    def get(url, **k):
        polls.append(url)
        a = state["answers"].pop(0) if state["answers"] else "IN_PROGRESS"
        return _R(200, {"status_code": a})
    monkeypatch.setattr(PUB, "_meta_key", lambda: "K")
    monkeypatch.setattr(PUB.requests, "get", get)
    monkeypatch.setattr(PUB.requests, "post", lambda url, **k: posts.append(url) or _R(200, {"id": "IGPOST"}))
    monkeypatch.setattr(PUB.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError, match="not FINISHED after 60 polls - nothing was published"): PUB._ig_finish("IG1", "C1")
    assert posts == [] and len(polls) == 60, (posts, len(polls))
    polls.clear(); state["answers"] = ["IN_PROGRESS", "IN_PROGRESS", "FINISHED"]
    assert PUB._ig_finish("IG1", "C2") == "IGPOST" and len(polls) == 3 and len(posts) == 1 and posts[0].endswith("IG1/media_publish"), (polls, posts)


# ------------------------------------------------------------------ B2 (B11): the Drive upload is tried again; a link is handed out only when it opened
def _drive_bench(monkeypatch, post, put, delete=None):
    from whatifs import publish as PUB
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gdrive_headers", lambda: {"Authorization": "x"})
    monkeypatch.setattr(PUB.requests, "post", post); monkeypatch.setattr(PUB.requests, "put", put)
    monkeypatch.setattr(PUB.requests, "delete", delete or (lambda url, **k: pytest.fail(f"nothing may be deleted here: {url}")))
    monkeypatch.setattr(PUB.time, "sleep", lambda s: None)
    return PUB

def test_drive_upload_tries_again_after_a_lost_start(monkeypatch, tmp_path):
    """The first start POST is lost on the network: the upload starts again, sends the file once and returns its id. PLANTED: no retry - the
    ConnectionError ends the archive."""
    f = tmp_path / "b2.mp4"; f.write_bytes(b"b2-bytes"); starts, puts = [], []
    def post(url, **k):
        starts.append(url)
        if len(starts) == 1: raise requests.ConnectionError("planted: the start was lost")
        return _R(200, {}, {"Location": "https://up.example/drive"})
    def put(url, data=None, **k):
        puts.append(data.read() if hasattr(data, "read") else data); return _R(200, {"id": "FID1"})
    PUB = _drive_bench(monkeypatch, post, put)
    fid, url = PUB.drive_upload(str(f), "b2.mp4")
    assert fid == "FID1" and "id=FID1" in url and len(starts) == 2 and puts == [b"b2-bytes"], (starts, puts)

def test_a_drive_link_that_did_not_open_is_never_handed_out(monkeypatch, tmp_path):
    """public=True and Drive answers 403 to "anyone can read" three times: no link is returned (RuntimeError naming the file and the status) and the
    private file is deleted once. A permission Drive accepts hands the link out and deletes nothing. PLANTED: the status check of share() removed."""
    f = tmp_path / "b2p.mp4"; f.write_bytes(b"b2p"); perms, gone, answer = [], [], {"code": 403}
    def post(url, **k):
        if url.endswith("/permissions"): perms.append(url); return _R(answer["code"], {"error": {"code": answer["code"]}} if answer["code"] >= 300 else {"id": "anyoneWithLink"})
        return _R(200, {}, {"Location": "https://up.example/drive"})
    PUB = _drive_bench(monkeypatch, post, lambda url, **k: _R(200, {"id": "FID2"}), lambda url, **k: gone.append(url) or _R(204, {}))
    with pytest.raises(RuntimeError, match=r"the public link of FID2 was not opened \(403\)"): PUB.drive_upload(str(f), "b2p.mp4", public=True)
    assert len(perms) == 3 and gone == ["https://www.googleapis.com/drive/v3/files/FID2"], (perms, gone)
    perms.clear(); gone.clear(); answer["code"] = 200
    fid, url = PUB.drive_upload(str(f), "b2p.mp4", public=True)
    assert fid == "FID2" and "id=FID2" in url and len(perms) == 1 and gone == [], (perms, gone)


# ------------------------------------------------------------------ B3 (M7): the open session is asked again, never replaced
def test_resume_point_says_unknown_on_a_network_fault(monkeypatch):
    """A question to the open session that is lost on the network answers ("unknown", None) - never None, which starts a new upload. The other
    answers are as before. PLANTED: `return None` put back."""
    from whatifs import publish as PUB
    monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "x"})
    def lost(url, **k): raise requests.ConnectionError("planted: the question was lost")
    monkeypatch.setattr(PUB.requests, "put", lost)
    assert PUB._resume_point("https://up.example/s", 10) == ("unknown", None)
    monkeypatch.setattr(PUB.requests, "put", lambda url, **k: _R(200, {"id": "V1"}))
    assert PUB._resume_point("https://up.example/s", 10) == ("done", "V1")
    monkeypatch.setattr(PUB.requests, "put", lambda url, **k: _R(308, {}, {"Range": "bytes=0-4"}))
    assert PUB._resume_point("https://up.example/s", 10) == ("at", 5)
    monkeypatch.setattr(PUB.requests, "put", lambda url, **k: _R(404, {}))
    assert PUB._resume_point("https://up.example/s", 10) is None                     # a session YouTube says is gone: a new one, as before

def test_a_session_that_cannot_be_asked_never_starts_a_second_upload(monkeypatch, tmp_path):
    """The REAL yt_upload on stand-in requests: the start POST answers a session, the first chunk answers 500, the question to the session is
    lost once, then the session answers that it holds VID9. The upload returns VID9 and exactly ONE start POST was sent. PLANTED: `return None`
    put back in _resume_point (or the "unknown" raise removed in go()): a second start POST."""
    from whatifs import publish as PUB
    v = tmp_path / "b3.mp4"; v.write_bytes(b"b3-bytes"); starts, asks, chunks = [], [], []
    answers = ["lost", "done"]
    def post(url, **k):
        starts.append(url); return _R(200, {}, {"Location": "https://up.example/session"})
    def put(url, headers=None, **k):
        if str((headers or {}).get("Content-Range", "")).startswith("bytes */"):          # the session is asked how much it holds
            a = answers.pop(0); asks.append(a)
            if a == "lost": raise requests.ConnectionError("planted: the question was lost")
            return _R(200, {"id": "VID9"})
        chunks.append(url); return _R(500, {"error": {"code": 500, "message": "backendError"}})      # the first chunk: a server error
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "x"})
    monkeypatch.setattr(PUB.requests, "post", post); monkeypatch.setattr(PUB.requests, "put", put); monkeypatch.setattr(PUB.time, "sleep", lambda s: None)
    assert PUB.yt_upload(str(v), "t", "d", [], ledger=False, verify=False, hd_gate=False) == "VID9"
    assert len(starts) == 1 and asks == ["lost", "done"] and len(chunks) == 1, (starts, asks, chunks)


# ------------------------------------------------------------------ B4 (M7-cut + E4): an upload no row holds is told at once and never uploaded again
def test_the_ledger_names_an_upload_no_row_holds(setting):
    """`orphan`: the newest ledger row of this kind and script, never seen public, at most ORPHAN_H hours old, whose yt_id no Episodes row holds.
    "" when an Episodes row holds it, when it was seen public, when it is 80 hours old, for another kind, with ANTI_MYTH_ON FALSE, for an empty or
    another script. PLANTED: the Episodes test dropped."""
    from whatifs import publish as PUB
    setting("ANTI_MYTH_ON", "TRUE"); st = core.store(); now = core.now_utc()
    def ledger(*rows): st.replace("Upload_Hashes", [dict({"ts": core.iso(now), "yt_id": "V1", "kind": "long", "file_sha": "f", "script_sha": "s", "public_at": ""}, **r) for r in rows])
    ledger({}); assert PUB.orphan("s") == "V1" and PUB.orphan("other") == "" and PUB.orphan("") == ""
    st.append("Episodes", [{"episode_id": "EPB4A", "yt_id": "V1", "status": "FAILED"}]); assert PUB.orphan("s") == ""        # a row holds it: nothing to adopt
    st.replace("Episodes", []); assert PUB.orphan("s") == "V1"
    ledger({"public_at": core.iso(now)}); assert PUB.orphan("s") == ""                                                           # seen public: never adopted
    ledger({"ts": core.iso(now - dt.timedelta(hours=80))}); assert PUB.orphan("s") == ""                                         # older than ORPHAN_H
    ledger({"kind": "short"}); assert PUB.orphan("s") == "" and PUB.orphan("s", kind="short") == "V1"
    ledger({"ts": core.iso(now - dt.timedelta(hours=10))}, {"yt_id": "V2"}); assert PUB.orphan("s") == "V2"                     # the newest
    ledger({}); setting("ANTI_MYTH_ON", "FALSE"); assert PUB.orphan("s") == ""                                                   # the doors off: as before

B4_EP = "EP209912031141"          # this file's one whole production: an id no other test file uses

def test_a_video_uploaded_without_a_row_is_told_and_not_uploaded_again(monkeypatch, setting):
    """A whole fake production (the test_af_L2 bench), ANTI_MYTH_ON TRUE: the Sheet refuses the row of the upload once. The production fails, the
    video is set private, he has ONE pipeline_stop alarm (key norow|<ep>) naming it. The slot made again resumes the same episode: the upload
    ledger's id is adopted, the row holds it, and yt_upload ran ONCE in total. PLANTED: `vid = PUB.orphan(_ssha)` replaced by `vid = ""` (two uploads).
    CONFIRM AT FIRST RUN: the second pass's status (expected AWAITING_APPROVAL: an adopted video takes the review road) and that it resumes."""
    from whatifs import episode as EP, manage as MG, publish as PUB
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": True)
    monkeypatch.setattr(V, "KokoroBackend", lambda blend: ToneVoice()); MG.setup(); core.set_setting("VOICE", "C")
    setting("SALVO_ON", "FALSE"); setting("ANTI_MYTH_ON", "TRUE")
    ups = []; real_up = PUB.yt_upload
    monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: ups.append(a[0]) or real_up(*a, **k))
    privs = []; real_priv = PUB.yt_set_privacy                                                                                  # PATCH2 P5: the privacy CALL is asked, never the session-wide stand-in's record
    monkeypatch.setattr(PUB, "yt_set_privacy", lambda v, p: privs.append((v, p)) or real_priv(v, p))
    st = core.store(); real_upd = st.update; refused = []
    def upd(tab, key_col, key, changes):
        if tab == "Episodes" and changes.get("status") == "UPLOADED" and not refused:
            refused.append(key); raise RuntimeError("planted: the Sheet refused the row of the upload")
        return real_upd(tab, key_col, key, changes)
    monkeypatch.setattr(st, "update", upd)
    slot = (core.now_utc() + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
    def row(): return next((x for x in core.store().rows("Episodes") if x.get("episode_id") == B4_EP), {})
    r2 = None
    try:
        with pytest.raises(RuntimeError, match="planted: the Sheet refused"): EP.produce(slot, episode_id=B4_EP)
        assert refused == [B4_EP] and row().get("status") == "FAILED" and not row().get("yt_id"), row()
        led = [x for x in st.rows("Upload_Hashes") if x.get("kind") == "long"]
        assert len(led) == 1 and len(ups) == 1, (led, ups)                                                                         # the upload went through and the ledger knows it
        vid = led[0]["yt_id"]
        al = [x for x in st.rows("Owner_Actions") if x.get("dedupe_key") == f"norow|{B4_EP}"]
        assert len(al) == 1 and al[0]["kind"] == "pipeline_stop" and vid in al[0]["text"] and "It is private on YouTube now." in al[0]["text"] \
            and "will not be uploaded again" in al[0]["text"], al
        assert privs == [(vid, "private")], privs                                                                                 # the handler asked YouTube for private, once (pass 2 adds its own calls)
        r2 = EP.produce(slot)                                                                                                     # the fault is spent: the slot is made again
    finally: shutil.rmtree(os.path.join(core.WORK, B4_EP), ignore_errors=True)
    assert len(ups) == 1, (r2, ups)                                                                                               # never uploaded a second time
    assert row().get("yt_id") == vid, (r2, row())
    assert row().get("status") == "AWAITING_APPROVAL", (r2, row().get("status"))                                                 # CONFIRM AT FIRST RUN
    assert len([x for x in NT.open_rows() if x.get("dedupe_key") == f"review|{B4_EP}"]) == 1, [x.get("dedupe_key") for x in NT.open_rows()]
    assert len([x for x in st.rows("Owner_Actions") if x.get("dedupe_key") == f"norow|{B4_EP}"]) == 1                            # still ONE alarm


# ------------------------------------------------------------------ B5 (MED8): no Short starts while the upload check cannot run and the lock is unproven
class _Past(Exception):
    """Raised by the first step after the upload check: the run went on past it (nothing of the Short is made)."""

def _spent(): return len(core.store().rows("Cost_Log")) + len(core._cost_buf)

def test_a_short_is_not_started_when_the_upload_check_cannot_run(monkeypatch):
    """`launch.due_check` raises. (a) uploads_open False -> run returns skipped upload_check_unread and nothing is spent; (c) uploads_open raises ->
    the same (fail closed); (b) uploads_open True -> the run goes on past the check (today's WARN). PLANTED: the `return` removed."""
    from whatifs import shorts2 as SH, launch as LA
    def boom(): raise RuntimeError("planted: the upload check could not run")
    def past(*a, **k): raise _Past("past the upload check")
    monkeypatch.setattr(LA, "due_check", boom); monkeypatch.setattr(SH, "order_due", past)
    now = dt.datetime(2026, 12, 5, 9, 0, tzinfo=dt.timezone.utc); before = _spent()
    monkeypatch.setattr(LA, "uploads_open", lambda: False)
    assert SH.run(force=True, now=now) == {"ok": False, "skipped": "upload_check_unread"} and _spent() == before
    monkeypatch.setattr(LA, "uploads_open", boom)
    assert SH.run(force=True, now=now) == {"ok": False, "skipped": "upload_check_unread"} and _spent() == before
    monkeypatch.setattr(LA, "uploads_open", lambda: True)
    with pytest.raises(_Past): SH.run(force=True, now=now)


# ---------------------------------------------------------------- LIVE_AUDIT M5 (D3): a video with no count is skipped, never a crash
def test_m5_the_view_reader_skips_a_video_whose_count_is_none_and_goes_on(monkeypatch):
    """LIVE_AUDIT M5 (D3; every learn run, e.g. 47553307087: 'view count failed for b60bT4S-lq4: int() argument must be ... not 'NoneType'').
    MENDED: a video YouTube does not answer (private, removed) or whose count it hides gives None with one plain line naming it - no crash text -
    and the next video is still read; a count YouTube gives is returned as before."""
    from whatifs import publish as PUB
    lines = []; monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {})
    monkeypatch.setattr(PUB, "log", lambda m, lvl="INFO", *a, **k: lines.append((lvl, str(m))))
    answers = {"gone1": {"items": []}, "hid22": {"items": [{"statistics": {"likeCount": "3"}}]}, "seen3": {"items": [{"statistics": {"viewCount": "41"}}]}}
    monkeypatch.setattr(PUB.requests, "get", lambda url, **k: _R(200, answers[url.rsplit("id=", 1)[1]]))
    assert [PUB.yt_views(v) for v in ("gone1", "hid22", "seen3")] == [None, None, 41]
    assert len(lines) == 2 and not any("int()" in m or "NoneType" in m or "failed" in m for _, m in lines), lines
    assert lines[0] == ("INFO", "no public view count for gone1 (YouTube gave none: private, removed or hidden) - skipped"), lines
