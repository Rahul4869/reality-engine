"""JOB 65 part 1 - four answers of sellers the code did not read: fal's own safety flag on a picture (a refusal, never a picture), Google's voice
marked not finished (no answer), an Instagram Reel still being worked on after ten minutes (kept with its container, asked again, never made twice),
and a fal job that says COMPLETED with an error inside (a failed job, its result never fetched). Fake mode, no keys, no network: every seller is a stand-in."""
import base64, io, os, pytest
from PIL import Image
from whatifs import core, governor as G, media as MD, outbook as OB, publish as PUB, samplekinds as SK, sellers as SL


def _png(c=(0, 0, 0)):
    b = io.BytesIO(); Image.new("RGB", (72, 128), c).save(b, "PNG"); return b.getvalue()

def _rows(ep):
    core.flush_costs()
    return [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == ep]


class _R:
    def __init__(self, j=None, code=200, content=b""): self.j, self.status_code, self.content, self.headers = j, code, content, {}
    def json(self):
        if self.j is None: raise ValueError("no json")
        return self.j


class _Fal:
    """fal's queue as a stand-in: submit, status, result, the file. `status` is what the status address says; every address asked is kept."""
    def __init__(self, status, result): self.status, self.result, self.asked = status, result, []
    def post(self, url, **k): self.asked.append(("post", url)); return _R({"status_url": SK.FAL + "x/requests/1/status", "response_url": SK.FAL + "x/requests/1"})
    def get(self, url, **k):
        self.asked.append(("get", url))
        if url.endswith("/status"): return _R(self.status)
        if url.startswith(SK.FAL): return _R(self.result)
        return _R(None, content=_png())


def _road(monkeypatch, http):
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(G, "fal_allowed", lambda: True)
    monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False); monkeypatch.setattr(G, "makers_shut", lambda *a, **k: False)
    monkeypatch.setattr(SK, "_key", lambda p: "k"); monkeypatch.setattr(SK, "_sleep", lambda s: None)
    monkeypatch.setattr(OB, "Numbered", lambda: http)


# ------------------------------------------------------------------ (a) the safety flag: a refusal, booked, never written, never looked at
def test_a_flagged_picture_is_a_refusal(monkeypatch, tmp_path):
    fal = _Fal({"status": "COMPLETED"}, {"images": [{"url": "https://files.example.invalid/p.png"}], "has_nsfw_concepts": [True]}); _road(monkeypatch, fal)
    out = str(tmp_path / "p.png")
    with pytest.raises(SL.Refused, match="safety") as e: SL.buy("pic_plain", "a road at night", "SH65A", out)
    assert isinstance(e.value, RuntimeError) and not isinstance(e.value, SL.Unsettled)
    assert not os.path.exists(out)                                                   # never written: nothing downstream looks at it
    rows = _rows("SH65A"); assert len(rows) == 1 and str(rows[0].get("basis") or "") != "unsettled", rows      # it was paid: booked at what it cost
    assert SL.booked_inr() is not None
    # an unflagged answer is a picture, as before
    fal2 = _Fal({"status": "COMPLETED"}, {"images": [{"url": "https://files.example.invalid/p.png"}], "has_nsfw_concepts": [False]}); monkeypatch.setattr(OB, "Numbered", lambda: fal2)
    assert SL.buy("pic_plain", "a road at night", "SH65B", out) == out and os.path.exists(out)


def test_a_flagged_picture_of_media_goes_to_the_next_maker(monkeypatch, tmp_path):
    """The long videos' still (media.still): a flagged picture is a refusal - the steward's next maker draws it, and the flagged one is booked."""
    monkeypatch.setattr(MD, "FAKE", False); monkeypatch.setattr(MD, "fal_allowed", lambda: True)
    asked = []
    def buy(usd, m, args, **k):
        asked.append(m); return {"images": [{"url": "https://files.example.invalid/" + m}], "has_nsfw_concepts": [m == "maker-one"]}
    monkeypatch.setattr(MD, "fal_buy", buy); monkeypatch.setattr(MD, "_paid_dl", lambda url, path: open(path, "wb").write(_png((9, 9, 9))))
    with pytest.raises(RuntimeError, match="safety"): MD.still("a road", str(tmp_path / "s.png"), "EP65A", model="maker-one")      # an explicit maker: the refusal is raised to its caller
    assert not os.path.exists(str(tmp_path / "s.png")) and len(_rows("EP65A")) == 1
    from whatifs import steward as STW
    monkeypatch.setattr(core, "S", lambda k, t=str: {"MODEL_STEWARD_ON": True, "FAL_STILL_MODEL": "maker-one"}.get(k, core.DEFAULTS.get(k, [""])[0] if t is str else t(core.DEFAULTS.get(k, ["0"])[0]) if t is not bool else str(core.DEFAULTS.get(k, ["FALSE"])[0]).upper() == "TRUE"))
    monkeypatch.setattr(MD, "S", core.S)
    monkeypatch.setattr(STW, "report_failure", lambda role, m, e: "maker-two"); monkeypatch.setattr(STW, "report_success", lambda m: None)
    del asked[:]
    p, _url = MD.still("a road", str(tmp_path / "t.png"), "EP65B")
    assert asked == ["maker-one", "maker-two"] and os.path.exists(p)


# ------------------------------------------------------------------ (b) Google's voice not finished: no answer
def test_b_a_voice_not_finished_is_no_answer(monkeypatch, tmp_path):
    audio = base64.b64encode(b"\x00\x01" * 2400).decode()
    class _Gem:
        def __init__(self, status): self.status = status
        def post(self, url, **k): return _R({"status": self.status, "steps": [{"content": [{"type": "audio", "data": audio}]}]})
        def get(self, url, **k): return _R({"models": [{"name": "models/voice-a"}]})
    monkeypatch.setattr(SK, "_voice_model", lambda http: "voice-a")
    _road(monkeypatch, _Gem("incomplete")); out = str(tmp_path / "v.wav")
    with pytest.raises(SL.Unsettled, match="not finished"): SL.buy("voice_google", "Then the ice gave way.", "SH65C", out, voice="Puck")
    assert not os.path.exists(out)
    rows = _rows("SH65C"); assert len(rows) == 4 and sum(r["basis"] == "unsettled" for r in rows) == 2, rows      # each billed try has its row; the second unfinished one of the whole and of the half at their bound      # 27 Dec A2: tried again, then in two halves (here every answer unfinished): the whole at its bound and the first half at its bound, never taken
    monkeypatch.setattr(OB, "Numbered", lambda: _Gem("completed"))
    assert SL.buy("voice_google", "Then the ice gave way.", "SH65D", out, voice="Puck") == out and os.path.exists(out)


# ------------------------------------------------------------------ (d) COMPLETED with an error inside: a failed job, its result never fetched
def test_d_completed_with_an_error_is_a_failed_job(monkeypatch, tmp_path):
    fal = _Fal({"status": "COMPLETED", "error": "the runner broke", "error_type": "runner_disconnected"}, {"video": {"url": "https://files.example.invalid/c.mp4"}}); _road(monkeypatch, fal)
    start = str(tmp_path / "s.png"); open(start, "wb").write(_png((90, 40, 10))); out = str(tmp_path / "c.mp4")
    with pytest.raises(SL.Unsettled, match="error"): SL.buy("clip_h3turbo_768_3s", "the wind turns", "SH65E", out, start=start)
    assert ("get", SK.FAL + "x/requests/1") not in fal.asked and not os.path.exists(out)      # its result is never fetched as a film
    # media's own queue: fal_run raises as for a failed job, fal_settle gives nothing
    monkeypatch.setattr(MD, "FH", lambda: {}); monkeypatch.setattr(MD.time, "sleep", lambda s: None)
    fal2 = _Fal({"status": "COMPLETED", "error_type": "internal"}, {"video": {"url": "x"}})
    monkeypatch.setattr(MD.requests, "post", fal2.post); monkeypatch.setattr(MD.requests, "get", fal2.get)
    with pytest.raises(RuntimeError, match="fal failed") as e: MD.fal_run("some/model", {"prompt": "p"})
    assert not isinstance(e.value, MD.FalUnsettled) and ("get", SK.FAL + "x/requests/1") not in fal2.asked
    u = MD.FalUnsettled("x"); u.poll = (SK.FAL + "x/requests/1/status", SK.FAL + "x/requests/1")
    monkeypatch.setattr(MD, "FAKE", False)
    assert MD.fal_settle(u) is None and ("get", SK.FAL + "x/requests/1") not in fal2.asked


# ------------------------------------------------------------------ (c) a Reel still being worked on: kept, asked again for a day, never made twice
class _IG:
    def __init__(self, codes): self.codes, self.published, self.media, self.containers = list(codes), [], [], 0
    def post(self, url, data=None, **k):
        if url.endswith("/media"): self.containers += 1; return _R({"id": f"C{self.containers}", "uri": "https://rupload.example.invalid/x"})
        if url.endswith("/media_publish"): self.published.append(data["creation_id"]); self.media.append({"id": "M1", "caption": "cap"}); return _R({"id": "M1"})
        return _R({"success": True})
    def get(self, url, params=None, **k):
        if url.endswith("/media"): return _R({"data": list(self.media)})
        return _R({"status_code": self.codes.pop(0) if len(self.codes) > 1 else self.codes[0]})


def test_c_a_reel_in_progress_is_kept_and_asked_again(monkeypatch, tmp_path):
    vid = str(tmp_path / "r.mp4"); open(vid, "wb").write(b"0" * 100)
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "_meta_key", lambda: "k"); monkeypatch.setattr(PUB.time, "sleep", lambda s: None)
    monkeypatch.setattr(PUB, "_rupload", lambda url, path: True)
    real_s = PUB.S; monkeypatch.setattr(PUB, "S", lambda k, t=str: "IGU" if k == "IG_USER_ID" else False if k == "IG_TRIAL_REELS_ON" else real_s(k, t))
    ig = _IG(["IN_PROGRESS"]); monkeypatch.setattr(PUB.requests, "post", ig.post); monkeypatch.setattr(PUB.requests, "get", ig.get)
    kept = []
    with pytest.raises(PUB.Unsure, match="still being worked on"): PUB.ig_reel(None, "cap", video_path=vid, before=kept.append)
    assert len(kept) == 1 and kept[0]["container"] == "C1" and kept[0].get("waiting") and ig.published == []      # kept with its container id, nothing published
    box = kept[0]
    with pytest.raises(PUB.Unsure): PUB.reel_out("instagram", box)                  # the next tick: still being worked on - asked again, not made again
    assert ig.containers == 1 and ig.published == []
    ig.codes = ["FINISHED"]; assert PUB.reel_out("instagram", box) == "M1" and ig.published == ["C1"] and ig.containers == 1      # ready: the SAME container is published
    # a day gone, still being worked on: before a second one may be made, the account is asked whether the first is out
    ig2 = _IG(["IN_PROGRESS"]); ig2.media = [{"id": "M9", "caption": "cap"}]; monkeypatch.setattr(PUB.requests, "post", ig2.post); monkeypatch.setattr(PUB.requests, "get", ig2.get)
    old = dict(box, at=core.iso(core.now_utc() - __import__("datetime").timedelta(hours=25)))
    assert PUB.reel_out("instagram", old) == "M9" and ig2.containers == 0 and ig2.published == []
    ig2.media = []; assert PUB.reel_out("instagram", old) == "" and ig2.published == []      # surely not out, and a day over: a new one may be made
