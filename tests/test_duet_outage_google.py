"""JOB 15 (every outside service fails in every way): GOOGLE'S MODELS beyond the text door - the voice (`tts_gemini.synth`), the pictures
(`anim.gemini_image` and its fall-back `anim.start_frame`) and the look test (`models.ask_watch`, the doorway of the judged floor, the look bar and
the drawn scenes' judge) - on their REAL path against a planted network. One failure at a time; the requests, the waits and the paid rows counted."""
import json, pytest, requests
from whatifs import core, models as M, tts_gemini as T, anim as AN, media as MD
from tests import duet_outage_kit as K

GEM, ANTH = "generativelanguage.googleapis.com", "api.anthropic.com"
REFUSED = K.Resp(400, {"error": {"code": 400, "message": "API key not valid. Please pass a valid API key.", "status": "INVALID_ARGUMENT"}})
DENIED = K.Resp(403, {"error": {"code": 403, "message": "Method doesn't allow unregistered callers. Please use API Key.", "status": "PERMISSION_DENIED"}})
QUOTA = K.Resp(429, {"error": {"code": 429, "message": "You exceeded your current quota, please check your plan and billing details.", "status": "RESOURCE_EXHAUSTED"}})
GONE = K.Resp(404, {"error": {"code": 404, "message": "models/m-gem_tts is not found for API version v1beta", "status": "NOT_FOUND"}})


@pytest.fixture
def keys(monkeypatch):
    monkeypatch.setenv("GEMINI_KEY", "k-test"); monkeypatch.setenv("ANTHROPIC_KEY", "k-test")
    monkeypatch.setattr(M, "_models", {r: "m-" + r for r in ("opus", "sonnet", "fable", "haiku", "gem_pro", "gem_flash", "gem_image", "gem_tts")})


def _only(r):
    def answer(method, url, kw):
        if GEM not in url and ANTH not in url: raise AssertionError(f"JOB 15: a request to an unplanted address: {url}")
        return r() if callable(r) else r
    return answer


# ---------------------------------------------------------------- the voice
def _synth():
    return T.synth([("NARRATOR", "The tide comes in at noon.", "")], {"NARRATOR": "Kore"}, "EPOUT2")


@pytest.mark.parametrize("case,ans,most", [
    ("key missing", REFUSED, 1), ("key refused", DENIED, 1),                       # a refused key: retrying cannot help (tts_gemini.py synth, the 400-404 break)
    ("quota used up", QUOTA, 4), ("model gone", GONE, 1),
    ("time-out", K.timeout, 4), ("wrong shape", K.Resp(200, {"steps": []}), 4)])
def test_one_voice_request_is_bounded(keys, monkeypatch, case, ans, most):
    """One voice request that fails: at most TTS_MAX_RETRIES (4) requests, the waits capped at 90 s each, then TTSFailed (the narration falls to Kokoro, voice.py:337)."""
    if case == "key missing": monkeypatch.delenv("GEMINI_KEY")
    K.real(monkeypatch, T); net = K.install(monkeypatch, _only(ans)); slept = K.waits(monkeypatch, clock=True)
    with pytest.raises(T.TTSFailed):
        _synth()
    print(f"JOB15 voice {case}: {len(net.calls)} requests, {sum(slept):.0f} s of waits")
    assert len(net.calls) <= most and sum(slept) <= 4 * 90 + 60


def test_a_voice_timeout_is_on_record_once_per_request(keys, monkeypatch):
    """A voice request sent and never answered may be billed: ONE row for its input side per request (basis timeout_unread)."""
    K.real(monkeypatch, T); net = K.install(monkeypatch, _only(K.timeout)); K.waits(monkeypatch, clock=True)
    with pytest.raises(T.TTSFailed): _synth()
    rows = [r for r in K.cost_rows("google") if r.get("basis") == "timeout_unread"]
    assert len(rows) == len(net.calls) == 4


def test_a_voice_answer_without_audio_is_paid_and_on_record(keys, monkeypatch):
    """A 200 with no audio was billed: each one is ONE row (basis unreadable_audio), at most four - none lost, none doubled."""
    K.real(monkeypatch, T)
    net = K.install(monkeypatch, _only(K.Resp(200, {"steps": [], "usage": {"output_tokens": 300, "input_tokens": 50}}))); K.waits(monkeypatch, clock=True)
    with pytest.raises(T.TTSFailed): _synth()
    rows = [r for r in K.cost_rows("google") if r.get("basis") == "unreadable_audio"]
    assert len(rows) == len(net.calls) == 4


def test_the_voice_back_the_next_request_answers(keys, monkeypatch):
    """Recovery: after a refused key the next request is sent as normal and answered."""
    K.real(monkeypatch, T)
    ok = T._fake_reply(T._body([("NARRATOR", "The tide comes in at noon.", "")], {"NARRATOR": "Kore"})); ok["usage"] = {"output_tokens": 50, "input_tokens": 10}
    state = {"down": True}
    net = K.install(monkeypatch, _only(lambda: DENIED if state["down"] else K.Resp(200, ok))); K.waits(monkeypatch, clock=True)
    with pytest.raises(T.TTSFailed): _synth()
    state["down"] = False
    audio, sec = _synth()
    assert sec > 0 and len(net.calls) == 2


# ---------------------------------------------------------------- the pictures (Google's image model)
@pytest.mark.parametrize("case,ans", [("key refused", DENIED), ("quota used up", QUOTA), ("model gone", GONE), ("time-out", K.timeout),
                                      ("wrong shape", K.Resp(200, {"candidates": [{"content": {"parts": [{"text": "no picture"}]}}]}))])
def test_a_start_picture_falls_back_to_one_still(keys, monkeypatch, tmp_path, case, ans):
    """A scene's start picture from Google's image model fails: ONE request, then ONE ordinary still with the same words (anim.start_frame) -
    nothing paid on Google's side for a failure, the scene keeps a picture."""
    K.real(monkeypatch, AN); net = K.install(monkeypatch, _only(ans)); K.waits(monkeypatch, clock=True)
    stills = []
    monkeypatch.setattr(MD, "still", lambda prompt, path, ep, **k: (stills.append(path), MD.fake_image(path, 64, 36, "s"))[1])
    monkeypatch.setattr(AN, "_refs", lambda who, workdir, ep: [])
    shot = {"anim": {"world": "place", "line": "the tide"}, "prompt": "the harbour at noon"}
    path, how = AN.start_frame(shot, str(tmp_path / "f.jpg"), "EPOUT2", str(tmp_path))
    assert how == "fallback-still" and len(stills) == 1 and len(net.calls) == 1
    assert not [r for r in K.cost_rows("google") if r.get("item") == "image_ref"]


# ---------------------------------------------------------------- the look test (models.ask_watch)
@pytest.mark.parametrize("case,ans", [("key refused", DENIED), ("quota used up", QUOTA), ("model gone", GONE), ("time-out", K.timeout),
                                      ("wrong shape", K.Resp(200, "<html>502</html>"))])
def test_one_look_is_bounded(keys, monkeypatch, tmp_path, case, ans):
    """ONE look whose every model fails: at most two waits a call (90 s and 240 s: `left` is shared across the chain), one request a model per try -
    a handful of requests, then RuntimeError (the check that asked says VOID or HELD; it never passes a film it could not judge)."""
    K.real(monkeypatch, M); net = K.install(monkeypatch, _only(ans)); slept = K.waits(monkeypatch, clock=True)
    pic = tmp_path / "f.jpg"; MD.fake_image(str(pic), 64, 36, "s")
    with pytest.raises(RuntimeError):
        M.ask_watch("floor_gemini", "You watch.", "Which opening?", [{"label": "A", "frames": [str(pic)]}])
    print(f"JOB15 look {case}: {len(net.calls)} requests, {sum(slept):.0f} s of waits")
    assert len(net.calls) <= 3 and sum(slept) <= 90 + 240
