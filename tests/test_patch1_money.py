"""PATCH1 lane L-A - THE MONEY LOG: a paid call that never came back still leaves its Cost_Log row. A1 (M4): a fal job fal took and may bill
(a timeout, a finished job whose result cannot be fetched) is written, marked unsettled; a paid file is fetched again, never bought again. A2 (M5): a
text or voice call that was SENT and timed out on the read leaves a row for its input side (timeout_unread); a voice answer whose audio cannot be read
leaves its row (unreadable_audio). A3 (M6a): a broken price lookup no longer drops a Gemini row. Fake mode, no keys, no network."""
import pytest, requests
from whatifs import core, clips as CL, drift as DR, media as MD, models as M, tts_gemini as TG


def _rows(ep):
    core.flush_costs()
    return [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == ep]

def _inr(usd): return round(usd * core.S("USD_INR", float), 2)

class _R:
    """A stand-in reply of `requests`: a status, a JSON body, a text."""
    def __init__(self, code, j=None, text=""): self.status_code, self._j, self.text, self.headers = code, j, text, {}
    def json(self): return self._j

def _fal_unsettled(monkeypatch, setting):
    """The paid road of media.py with fal_run planted to raise what a job fal took but never returned raises."""
    monkeypatch.setattr(MD, "FAKE", False); monkeypatch.setattr(MD, "fal_allowed", lambda: True)
    setting("MODEL_STEWARD_ON", "FALSE"); setting("CLIP_VALUE_ON", "FALSE")
    def unsettled(model, args, timeout=900): raise MD.FalUnsettled("fal timeout")
    monkeypatch.setattr(MD, "fal_run", unsettled)
    monkeypatch.setattr(MD, "_dl", lambda url, path: pytest.fail("nothing came back: nothing may be downloaded"))


# ------------------------------------------------------------------ A1 (M4): fal
def test_a_fal_job_that_times_out_leaves_its_cost_row(monkeypatch, tmp_path, setting):
    _fal_unsettled(monkeypatch, setting)
    with pytest.raises(MD.FalUnsettled, match="fal timeout"): MD._fal_video("m/x", "http://i", None, "p", str(tmp_path / "c.mp4"), "EPX", True, 0.5)
    rows = _rows("EPX")
    assert len(rows) == 1 and rows[0]["item"] == "hero_clip" and rows[0]["provider"] == "fal" and rows[0]["basis"] == "unsettled", rows
    assert float(rows[0]["inr"]) == pytest.approx(_inr(0.5)) and int(rows[0]["units"]) == int(CL.OLD_CLIP_S), rows

def test_a_picture_fal_took_but_never_returned_leaves_its_cost_row(monkeypatch, tmp_path, setting):
    _fal_unsettled(monkeypatch, setting)
    with pytest.raises(MD.FalUnsettled): MD.still("a harbour at night", str(tmp_path / "s.jpg"), "EPS")
    rows = _rows("EPS"); w, h = core.S("STILL_W", int), core.S("STILL_H", int)
    assert len(rows) == 1 and rows[0]["item"] == "image" and rows[0]["provider"] == "fal" and rows[0]["basis"] == "unsettled", rows
    assert float(rows[0]["inr"]) == pytest.approx(_inr(MD.still_usd(w, h))) and int(rows[0]["units"]) == 1, rows

def test_fal_run_calls_an_unreachable_result_unsettled_and_a_refused_one_failed(monkeypatch):
    said = {"result": []}
    monkeypatch.setattr(MD.requests, "post", lambda url, **k: _R(200, {"status_url": "https://q.invalid/status", "response_url": "https://q.invalid/result"}))
    def get(url, **k):
        if url.endswith("/status"): return _R(200, {"status": "COMPLETED"})
        x = said["result"].pop(0)
        if isinstance(x, Exception): raise x
        return x
    monkeypatch.setattr(MD.requests, "get", get); monkeypatch.setattr(MD.time, "sleep", lambda s: None)
    said["result"] = [_R(503, text="busy"), _R(503, text="busy"), _R(503, text="busy")]
    with pytest.raises(MD.FalUnsettled, match="fal result 503"): MD.fal_run("m/x", {})
    assert said["result"] == []                                                                  # asked three times, then called unsettled
    said["result"] = [requests.exceptions.ConnectionError("down")] * 3
    with pytest.raises(MD.FalUnsettled, match="unreachable"): MD.fal_run("m/x", {})                # no answer at all: the job is finished and billed all the same
    said["result"] = [_R(422, text="a failed generation")]
    with pytest.raises(RuntimeError, match="fal result 422") as e: MD.fal_run("m/x", {})
    assert not isinstance(e.value, MD.FalUnsettled)                                               # a refused generation is not billed: a plain failure
    with pytest.raises(MD.FalUnsettled, match="^fal timeout"): MD.fal_run("m/x", {}, timeout=0)    # the words "fal timeout" stay first
    assert issubclass(MD.FalUnsettled, RuntimeError)                                              # the Steward and every caller still see a RuntimeError

def test_a_failed_download_is_fetched_again_not_bought_again(monkeypatch, tmp_path):
    class _Stream:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def raise_for_status(self): pass
        def iter_content(self, n): yield b"paid-bytes"
    gets = []
    def once_down(url, **k):
        gets.append(url)
        if len(gets) == 1: raise requests.exceptions.ConnectionError("the line dropped")
        return _Stream()
    monkeypatch.setattr(MD.requests, "get", once_down); monkeypatch.setattr(MD.time, "sleep", lambda s: None)
    p = str(tmp_path / "clip.mp4")
    assert MD._paid_dl("https://x.invalid/v.mp4", p) == p and len(gets) == 2, gets          # PATCH2 P3: the paid road (free footage keeps _dl's one try)
    with open(p, "rb") as f: assert f.read() == b"paid-bytes"
    gets.clear()
    def always_down(url, **k):
        gets.append(url); raise requests.exceptions.ConnectionError(f"down {len(gets)}")
    monkeypatch.setattr(MD.requests, "get", always_down)
    with pytest.raises(requests.exceptions.ConnectionError, match="down 3"): MD._paid_dl("https://x.invalid/v.mp4", p)
    assert len(gets) == 3, gets                                                                   # three tries, then the last error


# ------------------------------------------------------------------ A2 (M5): a sent call that timed out on the read
def test_a_claude_call_that_times_out_leaves_an_input_row(monkeypatch):
    def timed_out(body, headers): raise requests.exceptions.ReadTimeout("read timed out")
    monkeypatch.setattr(M, "_post", timed_out); monkeypatch.setattr(M, "model", lambda role: "fake-sonnet-1")
    with pytest.raises(requests.exceptions.ReadTimeout): M._claude("sonnet", "sys", "p " * 800, 500, None, False, "EPT")
    rows = _rows("EPT")
    assert len(rows) == 1 and rows[0]["item"] == "claude_sonnet" and rows[0]["provider"] == "anthropic" and rows[0]["basis"] == "timeout_unread", rows
    assert int(rows[0]["in_tok"]) == (3 + 1600) // 4 and int(rows[0]["out_tok"]) == 0 and int(rows[0]["units"]) == 0 and float(rows[0]["inr"]) > 0, rows
    assert rows[0]["model"] == "fake-sonnet-1", rows
    def never_connected(body, headers): raise requests.exceptions.ConnectTimeout("never connected")
    monkeypatch.setattr(M, "_post", never_connected)
    with pytest.raises(requests.exceptions.ConnectTimeout): M._claude("sonnet", "sys", "p " * 800, 500, None, False, "EPT")
    assert len(_rows("EPT")) == 1                                                                 # a connect error sent nothing: no row

def test_a_gemini_call_that_times_out_leaves_an_input_row(monkeypatch):
    def timed_out(url, **k): raise requests.exceptions.ReadTimeout("read timed out")
    monkeypatch.setattr(M.requests, "post", timed_out); monkeypatch.setattr(M, "model", lambda role: "fake-gem-7")
    with pytest.raises(requests.exceptions.ReadTimeout): M._gemini("gem_flash", "s", "p" * 800, 100, 0.2, False, False, episode="EPT")
    rows = _rows("EPT"); est = (1 + 800) // 4
    assert len(rows) == 1 and rows[0]["item"] == "gemini_flash" and rows[0]["provider"] == "google" and rows[0]["basis"] == "timeout_unread", rows
    assert int(rows[0]["in_tok"]) == est and int(rows[0]["out_tok"]) == 0 and int(rows[0]["units"]) == 0, rows
    assert float(rows[0]["inr"]) == pytest.approx(_inr((est * M._flash_cells()[0] + (100 + M.THINK_ROOM) * M._flash_cells()[1]) / 1e6)), rows      # 24 Dec 2026: at the most it can cost, its answer's whole room
    #      # PR11 G3a: the Flash cells of the day (they step on 1 Jan 2027)

TEXT = "The tide leaves before anyone looks."

def _voice(monkeypatch, setting, post):
    monkeypatch.setattr(TG, "FAKE", False); monkeypatch.setattr(TG, "_pace", lambda: None); monkeypatch.setattr(TG.time, "sleep", lambda s: None)
    monkeypatch.setattr(TG, "tts_model", lambda: "fake-tts"); monkeypatch.setattr(TG.requests, "post", post); setting("TTS_MAX_RETRIES", "1")

def test_a_voice_call_that_times_out_leaves_an_input_row(monkeypatch, setting):
    def timed_out(url, **k): raise requests.exceptions.ReadTimeout("read timed out")
    _voice(monkeypatch, setting, timed_out)
    LONG = TEXT * 60                                                                              # 2,160 characters -> in_e 570 -> 0.03 rupees: a short text rounds to 0.0 and the price check could not fail
    with pytest.raises(TG.TTSFailed): TG.synth([("A", LONG, "")], {"A": "Kore"}, episode="EPV")
    rows = _rows("EPV"); in_e = int(len(LONG) / 4 + 30)
    assert len(rows) == 1 and rows[0]["item"] == "gemini_tts" and rows[0]["provider"] == "google" and rows[0]["basis"] == "timeout_unread", rows
    assert int(rows[0]["units"]) == 0 and int(rows[0]["in_tok"]) == in_e and int(rows[0]["out_tok"]) == 0, rows
    said = len(LONG.split()) / TG.SLOWEST_WPS * TG.TOK_PER_SEC                                     # 24 Dec 2026: with the sound it may have made
    assert float(rows[0]["inr"]) == pytest.approx(_inr((in_e * TG.price_in() + said * TG.price_out()) / 1e6)), rows

def test_a_voice_answer_that_cannot_be_read_still_leaves_its_cost_row(monkeypatch, setting):
    _voice(monkeypatch, setting, lambda url, **k: _R(200, {"usage": {"total_output_tokens": 500, "total_input_tokens": 40}}))
    with pytest.raises(TG.TTSFailed): TG.synth([("A", TEXT, "")], {"A": "Kore"}, episode="EPU")
    rows = _rows("EPU")
    assert len(rows) == 1 and rows[0]["item"] == "gemini_tts" and rows[0]["basis"] == "unreadable_audio" and int(rows[0]["units"]) == 500, rows
    assert float(rows[0]["inr"]) == pytest.approx(_inr((500 * TG.price_out() + 40 * TG.price_in()) / 1e6)), rows


# ------------------------------------------------------------------ A3 (M6a): the Gemini row
def test_gemini_cost_row_survives_a_broken_price_lookup(monkeypatch, setting):
    setting("DRIFT_ON", "TRUE")
    def broken(role, mid): raise KeyError("in")
    monkeypatch.setattr(DR, "price_row", broken); monkeypatch.setattr(M, "model", lambda role: "fake-gem-7")
    reply = {"modelVersion": "fake-gem-7", "candidates": [{"content": {"parts": [{"text": "ok"}]}, "finishReason": "STOP"}],
             "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 100}}
    monkeypatch.setattr(M.requests, "post", lambda url, **k: _R(200, reply))
    assert M._gemini("gem_flash", "s", "p", 100, 0.2, False, False, episode="EPG") == "ok"
    rows = _rows("EPG"); usd = (1000 * M._flash_cells()[0] + 100 * M._flash_cells()[1]) / 1e6      # PR11 G3a: the Flash cells of the day (they step on 1 Jan 2027)
    assert len(rows) == 1 and rows[0]["item"] == "gemini_flash" and rows[0]["basis"] == "measured" and int(rows[0]["in_tok"]) == 1000 and int(rows[0]["out_tok"]) == 100, rows
    assert float(rows[0]["inr"]) == pytest.approx(_inr(usd)), rows                                # priced at the two Flash cells
    core.take_degraded()
    def refused(*a, **k): raise RuntimeError("the cost log is down")
    monkeypatch.setattr(M, "cost", refused)
    assert M._gemini("gem_flash", "s", "p", 100, 0.2, False, False, episode="EPG") == "ok"          # a paid reply is never thrown away ...
    assert "a Gemini cost row was not written" in core.take_degraded()                            # ... and a row that is not written is said, never a silent pass
