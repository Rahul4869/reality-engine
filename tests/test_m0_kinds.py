"""M0 v3 (NOTES/PLAN_SAMPLE_MAKER_18DEC.md R14 (3), T-B): whatifs/samplekinds.py - the one table of kinds and the one call of each.
Every call goes through a FAKE transport handed as `http`; a real socket connect raises (no network in any test)."""
import ast, base64, io, json, math, os, re, socket, wave
import pytest
import requests

from whatifs import samplekinds as SK, tts_gemini as TG

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIND_NAMES = {"pic_google", "pic_google_wide", "pic_google_wide2k", "pic_gpt_wide", "pic_plain", "clip_heygen_768_5s", "clip_h3max_768_3s", "clip_h3turbo_768_3s", "clip_h3turbo_768_2s",
              "clip_omni_720_3s", "clip_omni_wide_3s", "clip_omni_wide_5s", "clip_omni_tall_5s", "clip_omni_wide_8s", "clip_omni_tall_8s", "voice_el_v4", "voice_el_turbo", "voice_google", "music_1min", "music_made"}
NEXT = ("clip_mischief480_wide_5s", "clip_longcat480_wide_5s", "clip_longcat480_tall_5s", "clip_mischief1_wide_5s", "clip_longcat_wide_5s", "clip_longcat_tall_5s", "clip_mischief2_wide_5s", "clip_mischief2_tall_5s", "clip_heygen480_wide_5s", "clip_heygen480_tall_5s")      # the next makers of a painted film's scenes (movers.py, 1 Jan 2027)
KIND_NAMES |= set(NEXT)
FIELDS = {"bound", "provider", "model", "max_refs", "start", "voice", "ext"}
FAL_KEY, GEM_KEY = "falkeyTESTONLY123", "gemkeyTESTONLY456"


@pytest.fixture(autouse=True)
def _no_network_and_test_keys(monkeypatch):
    def refuse(*a, **k): raise RuntimeError("a test tried a real network connection")
    monkeypatch.setattr(socket.socket, "connect", refuse); monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setenv("FAL_KEY", FAL_KEY); monkeypatch.setenv("GEMINI_KEY", GEM_KEY)
    t = [0.0]; monkeypatch.setattr(SK, "_clock", lambda: t[0]); monkeypatch.setattr(SK, "_sleep", lambda s: t.__setitem__(0, t[0] + s))      # no wait is real


def _png(color=(200, 10, 10)):
    from PIL import Image
    b = io.BytesIO(); Image.new("RGB", (8, 8), color).save(b, "PNG"); return b.getvalue()


def _jpeg():
    from PIL import Image
    b = io.BytesIO(); Image.new("RGB", (8, 8), (10, 200, 10)).save(b, "JPEG"); return b.getvalue()


PNG, JPG, MP4 = _png(), _jpeg(), b"\x00\x00\x00\x18ftypmp42fake-clip"
PCM = b"\x01\x00" * 480
START, REF1, REF2 = (PNG, "image/png"), (JPG, "image/jpeg"), (_png((1, 2, 3)), "image/png")


def _uri(pair): return "data:%s;base64,%s" % (pair[1], base64.b64encode(pair[0]).decode("ascii"))


class R:
    """A requests-like answer."""
    def __init__(self, code=200, body=None, content=b"", headers=None): self.status_code, self.body, self.content, self.headers = code, body, content, headers or {}
    def iter_content(self, n): return (self.content[i:i + n] for i in range(0, len(self.content), n))
    def close(self): pass
    def json(self):
        if self.body is None or isinstance(self.body, Exception): raise ValueError("not json")
        return self.body


class Fake:
    """A transport routed by URL: fal submit / status / result / file, Google's interactions. Each route takes a list of answers (an exception
    in the list is raised); every request is recorded with its headers."""
    def __init__(self, **routes): self.routes, self.calls = {k: list(v) for k, v in routes.items()}, []

    def _next(self, route):
        q = self.routes.get(route)
        if not q: raise AssertionError("no answer scripted for " + route)
        x = q.pop(0) if len(q) > 1 else q[0]
        if isinstance(x, BaseException): raise x
        return x

    def post(self, url, headers=None, json=None, timeout=None):
        self.calls.append(("POST", url, json, dict(headers or {})))
        return self._next("gem" if url == SK.GEM else "submit")

    def get(self, url, headers=None, timeout=None, **kw):
        self.calls.append(("GET", url, kw, dict(headers or {})))
        return self._next("models" if url == SK.GEM_MODELS else "status" if url.endswith("/status") else "result" if url.startswith(SK.FAL) else "file")


def _fal_ok(reply, data):
    return Fake(submit=[R(200, {"request_id": "r1", "status_url": SK.FAL + "m/requests/r1/status", "response_url": SK.FAL + "m/requests/r1"})],
                status=[R(202, {"status": "IN_QUEUE"}), R(200, {"status": "COMPLETED"})], result=[R(200, reply)], file=[R(200, content=data)])


VOICE_NAMES = ["voice-flash-tts-9", "voice-flash-lite-tts-10", "voice-pro-tts-preview-11", "voice-tts-12", "text-flash-3"]      # Google's list, made up
MODEL_LIST = R(200, {"models": [{"name": "models/" + n} for n in VOICE_NAMES]})
VOICE_MODEL = TG.pick_tts(VOICE_NAMES)                                      # the pipeline's own pick (drift.py:321-323), never a typed name


def _gem_ok(reply): return Fake(gem=[R(200, reply)], models=[MODEL_LIST])


def _step(kind, data): return {"steps": [{"type": "model_output", "content": [{"type": kind, "data": base64.b64encode(data).decode("ascii")}]}]}


FAL_REPLY = {"png": {"images": [{"url": "https://v3.fal.media/files/a.png"}]}, "mp4": {"video": {"url": "https://v3.fal.media/files/a.mp4"}},
             "wav": {"audio": {"url": "https://v3.fal.media/files/a.pcm"}, "timestamps": [{"characters": list("TEST"), "character_start_times_seconds": [0.0, 0.1, 0.2, 0.3], "character_end_times_seconds": [0.1, 0.2, 0.3, 0.4]}]}}
ARGS = {"pic_google": dict(refs=(REF1, REF2)), "pic_google_wide": dict(refs=(REF1, REF2)), "pic_google_wide2k": dict(refs=(REF1, REF2)), "pic_gpt_wide": dict(refs=(REF1, REF2)), "pic_plain": {}, "clip_heygen_768_5s": dict(start=START), "clip_h3max_768_3s": dict(start=START, refs=(REF1, REF2)),
        "clip_h3turbo_768_3s": dict(start=START), "clip_h3turbo_768_2s": dict(start=START), "clip_omni_720_3s": dict(start=START, refs=(REF1, REF2)), "clip_omni_wide_3s": dict(start=START), "clip_omni_wide_5s": dict(start=START), "clip_omni_tall_5s": dict(start=START), "clip_omni_wide_8s": dict(start=START), "clip_omni_tall_8s": dict(start=START),
        "voice_el_v4": dict(voice="Brian"), "voice_el_turbo": dict(voice="Brian"), "voice_google": dict(voice="Kore"), "music_1min": {}, "music_made": {}, **{k: dict(start=START) for k in NEXT}}


def _ok(kind):
    """A transport that answers one good call of `kind`."""
    if SK.KINDS[kind]["provider"] == "fal": return _fal_ok(FAL_REPLY[SK.KINDS[kind]["ext"]], {"png": JPG, "mp4": MP4, "wav": PCM}[SK.KINDS[kind]["ext"]])
    if kind == "music_made": return _gem_ok(_step("audio", b"ID3fake-song"))
    return _gem_ok(_step({"pic_google": "image", "pic_google_wide": "image", "pic_google_wide2k": "image", "clip_omni_720_3s": "video", "clip_omni_wide_3s": "video", "clip_omni_wide_5s": "video", "clip_omni_tall_5s": "video", "clip_omni_wide_8s": "video", "clip_omni_tall_8s": "video", "voice_google": "audio"}[kind], {"pic_google": PNG, "pic_google_wide": PNG, "pic_google_wide2k": PNG, "clip_omni_720_3s": MP4, "clip_omni_wide_3s": MP4, "clip_omni_wide_5s": MP4, "clip_omni_tall_5s": MP4, "clip_omni_wide_8s": MP4, "clip_omni_tall_8s": MP4, "voice_google": PCM}[kind]))


def _no_secret(out):
    s = json.dumps({k: (v if k != "data" else None) for k, v in out.items()})
    assert FAL_KEY not in s and GEM_KEY not in s and "Traceback" not in s, s
    assert set(out) == {"state", "usd", "data", "extra", "model", "why"} and isinstance(out["why"], str) and out["why"].isascii()


# ------------------------------------------------------------------ the table
def test_the_table_has_exactly_the_kinds_and_fields_of_r14():
    assert set(SK.KINDS) == KIND_NAMES
    for k, v in SK.KINDS.items():
        assert set(v) == FIELDS, k
        assert isinstance(v["bound"], float) and 0 < v["bound"] <= 0.6, k
        assert v["provider"] in ("fal", "google") and isinstance(v["model"], str) and v["model"], k
        assert isinstance(v["max_refs"], int) and 0 <= v["max_refs"] <= 6 and v["ext"] in ("png", "mp4", "wav", "mp3"), k
        assert v["start"] is k.startswith("clip_") and v["voice"] is k.startswith("voice_"), k
    assert SK.KINDS["clip_h3max_768_3s"]["max_refs"] == 2                       # R14 (1): H3 Max at most 2 references
    assert {k: SK.KINDS[k]["bound"] for k in PAGES} == {"pic_gpt_wide_4x": 0.141, "pic_gpt_wide_6": 0.126, "pic_gpt_wide_6x": 0.169, "pic_gpt_wide_9": 0.126}
    assert {k: v["bound"] for k, v in SK.KINDS.items() if k not in PAGES} == {
        "pic_google": 0.06, "pic_google_wide": 0.06, "pic_google_wide2k": 0.09, "pic_gpt_wide": 0.11, "pic_plain": 0.003, "clip_heygen_768_5s": 0.175, "clip_h3max_768_3s": 0.35, "clip_h3turbo_768_3s": 0.15,
        "clip_h3turbo_768_2s": 0.09, "clip_omni_720_3s": 0.25, "clip_omni_wide_3s": 0.25, "clip_omni_wide_5s": 0.38, "clip_omni_tall_5s": 0.38, "clip_omni_wide_8s": 0.6, "clip_omni_tall_8s": 0.6, "voice_el_v4": 0.04, "voice_el_turbo": 0.02, "voice_google": 0.05, "music_1min": 0.6, "music_made": 0.10,
        "clip_mischief480_wide_5s": 0.025, "clip_longcat480_wide_5s": 0.0275, "clip_longcat480_tall_5s": 0.0275, "clip_mischief1_wide_5s": 0.05, "clip_longcat_wide_5s": 0.055, "clip_longcat_tall_5s": 0.055, "clip_mischief2_wide_5s": 0.10, "clip_mischief2_tall_5s": 0.10, "clip_heygen480_wide_5s": 0.10, "clip_heygen480_tall_5s": 0.10}


def test_every_kind_has_one_call_and_one_bound():
    assert set(SK.BODY) == set(SK.KINDS)                                         # one fixed request body a kind, one bound a kind
    for k, v in SK.KINDS.items():
        assert v["provider"] == ("google" if k in ("pic_google", "pic_google_wide", "pic_google_wide2k", "clip_omni_720_3s", "clip_omni_wide_3s", "clip_omni_wide_5s", "clip_omni_tall_5s", "clip_omni_wide_8s", "clip_omni_tall_8s", "voice_google", "music_made") else "fal"), k
    with pytest.raises(TypeError): SK.call("clip_heygen_768_5s", "TEST WORDS", start=START, seconds=15)      # nobody can ask a longer clip
    with pytest.raises(TypeError): SK.call("pic_plain", "TEST WORDS", size="4K")                             # ... or a bigger picture


# ------------------------------------------------------------------ the request body of each kind (size and seconds fixed by main)
WANT = {
    "pic_plain": {"prompt": "TEST WORDS", "image_size": {"width": 720, "height": 1280}, "num_images": 1, "enable_safety_checker": True, "num_inference_steps": 4},
    "clip_heygen_768_5s": {"prompt": "TEST WORDS", "image_url": _uri(START), "duration": 5, "resolution": "768p", "seed": SK.SEED},
    "clip_h3max_768_3s": {"prompt": "TEST WORDS", "image_url": _uri(START), "reference_image_urls": [_uri(REF1), _uri(REF2)], "duration": 3.0,
                          "resolution": "768P", "aspect_ratio": "9:16", "prompt_expansion_mode": "disabled", "seed": SK.SEED},
    "clip_h3turbo_768_3s": {"prompt": "TEST WORDS", "image_url": _uri(START), "duration": 3.0, "resolution": "768P", "prompt_expansion_mode": "disabled", "seed": SK.SEED},
    "clip_h3turbo_768_2s": {"prompt": "TEST WORDS", "image_url": _uri(START), "duration": 1.5, "resolution": "768P", "prompt_expansion_mode": "disabled", "seed": SK.SEED},
    "voice_el_v4": {"text": "TEST WORDS", "voice": "Brian", "stability": 0.5, "seed": SK.SEED, "output_format": "pcm_24000", "timestamps": True},
    "voice_el_turbo": {"text": "TEST WORDS", "voice": "Brian", "stability": 0.5, "seed": SK.SEED, "output_format": "pcm_24000", "timestamps": True},
    "music_1min": {"prompt": "TEST WORDS", "music_length_ms": 60000, "force_instrumental": True, "output_format": "pcm_48000"},
    "pic_google": {"model": "gemini-nano-banana-3", "input": [{"type": "image", "mime_type": "image/jpeg", "data": base64.b64encode(JPG).decode("ascii")},
                                                              {"type": "image", "mime_type": "image/png", "data": base64.b64encode(REF2[0]).decode("ascii")},
                                                              {"type": "text", "text": "TEST WORDS"}],
                   "response_format": {"type": "image", "aspect_ratio": "9:16", "image_size": "1K"}, "generation_config": {"thinking_level": "minimal"}},
    "clip_omni_720_3s": {"model": "gemini-omni-1.2-flash", "input": [{"type": "image", "mime_type": "image/png", "data": base64.b64encode(PNG).decode("ascii")},
                                                                     {"type": "image", "mime_type": "image/jpeg", "data": base64.b64encode(JPG).decode("ascii")},
                                                                     {"type": "image", "mime_type": "image/png", "data": base64.b64encode(REF2[0]).decode("ascii")},
                                                                     {"type": "text", "text": "TEST WORDS"}],
                         "response_format": {"type": "video", "aspect_ratio": "9:16", "resolution": "720p", "duration": "3s"}},
    "voice_google": {"model": VOICE_MODEL, "input": [{"type": "user_input", "content": [{"type": "text", "text": "TEST WORDS", "annotations": [{"type": "speech_metadata"}]}]}],
                     "response_format": {"type": "audio"}, "generation_config": {"speech_config": [{"voice": "Kore"}]}},
}
WANT["pic_google_wide"] = dict(WANT["pic_google"], response_format={"type": "image", "aspect_ratio": "16:9", "image_size": "1K"})      # the long film of a set (23 Dec 2026): the same order, wide
WANT["clip_omni_wide_3s"] = {"model": "gemini-omni-1.2-flash", "input": [{"type": "image", "mime_type": "image/png", "data": base64.b64encode(PNG).decode("ascii")}, {"type": "text", "text": "TEST WORDS"}],
                             **{k: v for k, v in WANT["clip_omni_720_3s"].items() if k not in ("model", "input")}, "response_format": {"type": "video", "aspect_ratio": "16:9", "resolution": "720p", "duration": "3s"}}
WANT["clip_mischief1_wide_5s"] = {"prompt": "TEST WORDS", "image_url": _uri(START), "resolution": "720p", "duration": 5, "prompt_processing": "original", "seed": SK.SEED}
WANT["clip_mischief480_wide_5s"] = dict(WANT["clip_mischief1_wide_5s"], resolution="480p")
for _k, _shape in (("wide", "16:9"), ("tall", "9:16")):
    WANT[f"clip_longcat480_{_k}_5s"] = {"prompt": "TEST WORDS", "image_url": _uri(START), "num_frames": 75, "fps": 15, "enable_prompt_expansion": False, "seed": SK.SEED}
    WANT[f"clip_mischief2_{_k}_5s"] = {"prompt": "TEST WORDS", "image_url": _uri(START), "duration": 5, "aspect_ratio": _shape, "audio": False, "prompt_processing": "original", "seed": SK.SEED}
    WANT[f"clip_longcat_{_k}_5s"] = {"prompt": "TEST WORDS", "image_url": _uri(START), "num_frames": 150, "fps": 30, "enable_prompt_expansion": False, "seed": SK.SEED}
    WANT[f"clip_heygen480_{_k}_5s"] = {"prompt": "TEST WORDS", "image_url": _uri(START), "duration": 5, "resolution": "480p", "prompt_enhancement": "disabled", "seed": SK.SEED}
for _k, _shape in (("clip_omni_wide_5s", "16:9"), ("clip_omni_tall_5s", "9:16"), ("clip_omni_wide_8s", "16:9"), ("clip_omni_tall_8s", "9:16")): WANT[_k] = dict(WANT["clip_omni_wide_3s"], response_format={"type": "video", "aspect_ratio": _shape, "resolution": "720p", "duration": _k[-2:]})      # a whole scene of a flowing film and of its Short (30 Dec 2026)
WANT["pic_gpt_wide"] = {"prompt": "TEST WORDS", "image_urls": [_uri(REF1), _uri(REF2)], "image_size": {"width": 1920, "height": 1072}, "quality": "high", "reasoning_effort": "high", "num_images": 1,
                        "output_format": "png", "background": "opaque", "enable_safety_checker": True}      # the finer painter (30 Dec 2026)
PAGES = {"pic_gpt_wide_4x": (1920, 1072, "xhigh"), "pic_gpt_wide_6": (2880, 1072, "high"), "pic_gpt_wide_6x": (2880, 1072, "xhigh"), "pic_gpt_wide_9": (2560, 1440, "high")}      # the larger page and the finer level (paintpage.py, 1 Jan 2027)
KIND_NAMES |= set(PAGES)
for _k, (_w, _h, _q) in PAGES.items():
    WANT[_k] = dict(WANT["pic_gpt_wide"], image_size={"width": _w, "height": _h}, quality=_q); ARGS[_k] = dict(refs=(REF1, REF2))
WANT["pic_google_wide2k"] = dict(WANT["pic_google_wide"], response_format={"type": "image", "aspect_ratio": "16:9", "image_size": "2K"})      # the painted sheet at 2K (28 Dec 2026): the same order, twice as fine
for _k in ("pic_google_wide", "pic_google_wide2k"): WANT[_k] = dict(WANT[_k], generation_config={"thinking_level": "medium"})      # K38: a film's way back thinks at its maker's default
WANT["music_made"] = {"model": "lyria-4", "input": [{"type": "text", "text": "TEST WORDS"}]}      # K38: a film's own piece of music


@pytest.mark.parametrize("kind", sorted(KIND_NAMES))
def test_the_request_body_of_each_kind(kind):
    fk = _ok(kind); out = SK.call(kind, "TEST WORDS", http=fk, **ARGS[kind])
    assert out["state"] == "paid" and out["model"] == (VOICE_MODEL if kind == "voice_google" else SK.KINDS[kind]["model"]), out["why"]; _no_secret(out)
    posts = [c for c in fk.calls if c[0] == "POST"]; assert len(posts) == 1                      # ONE paid request, never a second
    _m, url, body, head = posts[0]
    assert body == WANT[kind]
    if SK.KINDS[kind]["provider"] == "fal":
        assert url == SK.FAL + SK.KINDS[kind]["model"] and head["Authorization"] == "Key " + FAL_KEY and "x-goog-api-key" not in head
        assert all(c[3].get("Authorization") == "Key " + FAL_KEY for c in fk.calls if c[1].startswith(SK.FAL))
        assert all(not c[3] for c in fk.calls if not c[1].startswith(SK.FAL))                    # the file's own host never sees a key
    else:
        assert url == SK.GEM == "https://generativelanguage.googleapis.com/v1beta/interactions" and head["x-goog-api-key"] == GEM_KEY and "Authorization" not in head
    assert ("X-Fal-Store-IO" in head) is (kind in NEXT) and head.get("X-Fal-Store-IO", "0") == "0"      # the next makers' orders are not kept by fal; every other order goes out as before
    ext = SK.KINDS[kind]["ext"]; d = out["data"]
    assert (ext == "png" and d[:8] == b"\x89PNG\r\n\x1a\n") or (ext == "mp4" and d == MP4) or (ext == "wav" and d[:4] == b"RIFF") or (ext == "mp3" and d == b"ID3fake-song")
    if ext == "wav":
        with wave.open(io.BytesIO(d)) as w: assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 48000 if kind == "music_1min" else 24000)
    if kind.startswith("voice_el"): assert out["extra"] == {"timestamps": FAL_REPLY["wav"]["timestamps"]}


def test_the_heygen_body_is_the_pipelines_own_row_and_a_seed():
    from whatifs import clips, core
    row = next(m for m in json.loads(core.DEFAULTS["CLIP_MODELS"][0]) if m["id"] == SK.KINDS["clip_heygen_768_5s"]["model"])
    assert {k: v for k, v in WANT["clip_heygen_768_5s"].items() if k != "seed"} == clips.args(row, _uri(START), "TEST WORDS", 5)      # clips.py:93-101


SEEDED = ("clip_heygen_768_5s", "clip_h3max_768_3s", "clip_h3turbo_768_3s", "clip_h3turbo_768_2s", "voice_el_v4", "voice_el_turbo", *NEXT)


@pytest.mark.parametrize("kind", sorted(KIND_NAMES))
def test_a_seed_per_try(kind):
    """The coordinator's addition (1): BUY hands a seed made from the item's key, so a second try is another take; None keeps the fixed seed."""
    for seed, want in ((777, 777), (0, 0), (None, SK.SEED)):
        fk = _ok(kind); out = SK.call(kind, "TEST WORDS", http=fk, seed=seed, **ARGS[kind]); assert out["state"] == "paid", out
        body = [c for c in fk.calls if c[0] == "POST"][0][2]
        if kind in SEEDED: assert body == dict(WANT[kind], seed=want), (kind, seed)
        else: assert body == WANT[kind] and "seed" not in str(body), (kind, seed)        # a kind without a seed field never gets one


def test_the_google_voice_model_is_the_pipelines_own_pick():
    """Plan Guard K11: no model name typed. The voice model is picked as the pipeline picks role gem_tts (drift.gemini_roles -> tts_gemini.pick_tts over
    Google's live list; no preview while PREVIEW_ALLOWED_ROLES keeps its code default ""); no list or no pick = nothing bought."""
    assert SK.KINDS["voice_google"]["model"] == "gem_tts"                       # the table names the Models tab's role, not an id
    fk = _ok("voice_google"); out = SK.call("voice_google", "TEST WORDS", voice="Kore", http=fk)
    assert out["state"] == "paid" and out["model"] == VOICE_MODEL == "voice-flash-tts-9" and [c[2]["model"] for c in fk.calls if c[0] == "POST"] == [VOICE_MODEL]
    lst = [c for c in fk.calls if c[0] == "GET"]; assert [(c[1], c[3]) for c in lst] == [(SK.GEM_MODELS, {"x-goog-api-key": GEM_KEY})]
    two = Fake(gem=[R(200, _step("audio", PCM))], models=[R(200, {"models": [{"name": "models/text-flash-3"}], "nextPageToken": "p2"}), MODEL_LIST])
    assert SK.call("voice_google", "TEST WORDS", voice="Kore", http=two)["model"] == VOICE_MODEL and two.calls[1][2]["params"]["pageToken"] == "p2"      # every page read
    for models in ([R(200, {"models": [{"name": "models/voice-pro-tts-preview-11"}, {"name": "models/voice-flash-lite-tts-10"}]})], [R(500, None)], [R(200, None)],
                   [requests.exceptions.ReadTimeout("x " + GEM_KEY)]):
        fk = Fake(gem=[R(200, _step("audio", PCM))], models=models); out = SK.call("voice_google", "TEST WORDS", voice="Kore", http=fk)
        assert (out["state"], out["usd"], out["data"]) == ("failed", 0.0, None) and not [c for c in fk.calls if c[0] == "POST"], out; _no_secret(out)
    src = open(os.path.join(ROOT, "whatifs", "samplekinds.py"), encoding="utf-8").read()
    assert not re.search(r"gemini-\d", src) and re.fullmatch(r"[^\n]+ See docs/CURRENT/SYSTEM\.md\.", ast.get_docstring(ast.parse(src), clean=False))      # one line


# ------------------------------------------------------------------ the bounds and the refusals before any request
def test_bounds_are_never_below_mains_price_cells():
    from whatifs import core, media
    D = lambda k: float(core.DEFAULTS[k][0]); B = {k: v["bound"] for k, v in SK.KINDS.items()}
    hg = next(m for m in json.loads(core.DEFAULTS["CLIP_MODELS"][0]) if m["id"] == SK.KINDS["clip_heygen_768_5s"]["model"])["usd_s"]
    assert B["pic_plain"] >= media.still_usd(720, 1280) and B["clip_heygen_768_5s"] >= round(5 * max(hg["768p"], 0.035), 9)      # 0.035: fal's page, 18 Dec
    assert B["voice_el_v4"] >= 0.5 * D("PRICE_ELEVEN_V4_USD_1K") and B["voice_el_turbo"] >= 0.5 * D("PRICE_ELEVEN_TURBO_USD_1K")
    assert B["music_1min"] >= D("PRICE_ELEVEN_MUSIC_USD_MIN") and B["clip_h3max_768_3s"] >= 3 * 0.08 and B["clip_h3turbo_768_3s"] >= 3.7 * 0.04
    assert B["clip_h3turbo_768_2s"] >= 2.2 * 0.04 and B["clip_omni_720_3s"] >= 3 * 0.07 and B["pic_google"] >= 0.0336 and B["pic_google_wide2k"] >= 0.0504
    audio, text = math.ceil(500 / 5.6 * 25), 500 + 40
    assert B["voice_google"] >= (audio * max(D("PRICE_GEM_TTS_OUT"), D("PRICE_GEM_TTS_OUT_2027")) + text * max(D("PRICE_GEM_TTS_IN"), D("PRICE_GEM_TTS_IN_2027"))) / 1e6


@pytest.mark.parametrize("case", ["refs_over_max", "start_on_a_picture", "no_start_on_a_clip", "voice_on_a_picture", "no_voice", "bad_voice",
                                  "voice_text_501", "text_901", "empty_text", "unknown_kind", "ref_not_a_pair", "no_key", "bad_seed", "seed_too_big"])
def test_refs_past_a_kinds_max_are_refused(case, monkeypatch):
    kind, kw = {"refs_over_max": ("clip_h3max_768_3s", dict(start=START, refs=(REF1, REF2, REF1))), "start_on_a_picture": ("pic_google", dict(start=START)),
                "no_start_on_a_clip": ("clip_omni_720_3s", {}), "voice_on_a_picture": ("pic_plain", dict(voice="Brian")), "no_voice": ("voice_el_v4", {}),
                "bad_voice": ("voice_google", dict(voice="Kore; rm -rf")), "voice_text_501": ("voice_el_v4", dict(voice="Brian", text="A" * 501)),
                "text_901": ("pic_plain", dict(text="A" * 901)), "empty_text": ("pic_plain", dict(text="")), "unknown_kind": ("clip_kling_4k", {}),
                "ref_not_a_pair": ("pic_google", dict(refs=(b"raw",))), "no_key": ("pic_plain", {}),
                "bad_seed": ("clip_heygen_768_5s", dict(start=START, seed="7")), "seed_too_big": ("voice_el_v4", dict(voice="Brian", seed=2 ** 32))}[case]
    if case == "no_key": monkeypatch.delenv("FAL_KEY")
    text = kw.pop("text", "TEST WORDS"); fk = Fake()
    out = SK.call(kind, text, http=fk, **kw)
    assert (out["state"], out["usd"], out["data"]) == ("failed", 0.0, None) and fk.calls == [], (case, out)      # nothing asked, nothing counted
    _no_secret(out)


# ------------------------------------------------------------------ the settle rule: the real cost where the reply shows it, else the bound
def test_the_settle_rule_of_each_kind():
    def paid(kind, reply=None, text="TEST WORDS"):
        if reply is None: fk = _ok(kind)
        elif SK.KINDS[kind]["provider"] == "fal": fk = _fal_ok(reply, MP4)
        else: fk = _gem_ok(reply)
        out = SK.call(kind, text, http=fk, **ARGS[kind]); assert out["state"] == "paid", out; return out["usd"]
    assert paid("pic_plain") == 0.003 and paid("clip_heygen_768_5s") == 0.175 and paid("music_1min") == 0.6
    assert paid("voice_el_v4", text="A" * 250) == pytest.approx(0.02) and paid("voice_el_turbo", text="A" * 500) == pytest.approx(0.02)
    for k in ("clip_h3turbo_768_3s", "clip_h3turbo_768_2s", "clip_omni_720_3s", "clip_omni_wide_3s", "voice_google", "pic_google", "pic_google_wide2k", "pic_gpt_wide", "clip_h3max_768_3s"):
        assert paid(k) == SK.KINDS[k]["bound"], k                                                    # nothing in the reply says the cost: the bound
    assert paid("clip_h3max_768_3s", {"video": {"url": "https://v3.fal.media/a.mp4"}, "reference_tokens": 3000}) == pytest.approx(0.24)
    assert paid("clip_h3max_768_3s", {"video": {"url": "https://v3.fal.media/a.mp4"}, "reference_tokens": 5096}) == pytest.approx(0.26)
    for odd in (-1, -5000, True, 3.5, "3000"):                                                  # K18: an odd figure is never read as a cost below the bound
        assert paid("clip_h3max_768_3s", {"video": {"url": "https://v3.fal.media/a.mp4"}, "reference_tokens": odd}) == 0.35, odd
    v = _step("audio", PCM); v["usage"] = {"total_output_tokens": 1000, "total_input_tokens": 100}
    assert paid("voice_google", v) == pytest.approx(1000 * 18e-6 + 100 * 1e-6)
    p = _step("image", PNG); p["usage"] = {"total_output_tokens": 1120, "total_input_tokens": 2000, "total_thought_tokens": 100}
    assert paid("pic_google", p) == pytest.approx(2000 * 1.5e-6 + 1120 * 30e-6 + 100 * 7.5e-6)
    p["usage"]["total_output_tokens"] = 5000; assert paid("pic_google", p) > SK.KINDS["pic_google"]["bound"]     # above the bound is said, never hidden


# ------------------------------------------------------------------ R2: what a fault costs (failed = 0, unsettled = the bound)
SUBMIT = R(200, {"request_id": "r1", "status_url": SK.FAL + "m/requests/r1/status", "response_url": SK.FAL + "m/requests/r1"})
DONE = R(200, {"status": "COMPLETED"})


def _key_in(e): return type(e)("boom " + FAL_KEY + " " + GEM_KEY)


@pytest.mark.parametrize("case,routes,state", [
    ("submit_4xx", dict(submit=[R(403, {"detail": "balance " + FAL_KEY})]), "failed"),
    ("submit_422", dict(submit=[R(422, {"detail": "bad"})]), "failed"),
    ("connect_timeout", dict(submit=[_key_in(requests.exceptions.ConnectTimeout())]), "failed"),
    ("read_timeout", dict(submit=[_key_in(requests.exceptions.ReadTimeout())]), "unsettled"),
    ("submit_5xx", dict(submit=[R(502, None)]), "unsettled"),
    ("submit_2xx_unreadable", dict(submit=[R(200, None)]), "unsettled"),
    ("submit_no_job_address", dict(submit=[R(200, {"request_id": "r1"})]), "unsettled"),
    ("job_address_off_fal", dict(submit=[R(200, {"request_id": "r1", "status_url": "https://evil.example/s", "response_url": "https://evil.example/r"})]), "unsettled"),
    ("status_failed", dict(submit=[SUBMIT], status=[R(200, {"status": "FAILED"})]), "unsettled"),
    ("never_finishes", dict(submit=[SUBMIT], status=[R(202, {"status": "IN_PROGRESS"})]), "unsettled"),
    ("status_unreadable_then_done", dict(submit=[SUBMIT], status=[requests.exceptions.ReadTimeout(), DONE], result=[R(200, FAL_REPLY["mp4"])], file=[R(200, content=MP4)]), "paid"),
    ("result_422", dict(submit=[SUBMIT], status=[DONE], result=[R(422, {"detail": "content"})]), "unsettled"),
    ("result_5xx", dict(submit=[SUBMIT], status=[DONE], result=[R(500, None)]), "unsettled"),
    ("result_unreadable", dict(submit=[SUBMIT], status=[DONE], result=[R(200, None)]), "unsettled"),
    ("result_no_file", dict(submit=[SUBMIT], status=[DONE], result=[R(200, {"video": {}})]), "unsettled"),
    ("file_not_fetched", dict(submit=[SUBMIT], status=[DONE], result=[R(200, FAL_REPLY["mp4"])], file=[requests.exceptions.ConnectionError()]), "unsettled"),
    ("file_empty", dict(submit=[SUBMIT], status=[DONE], result=[R(200, FAL_REPLY["mp4"])], file=[R(200, content=b"")]), "unsettled"),
])
def test_r2_classes_fal(case, routes, state, monkeypatch):
    t = [0.0]; monkeypatch.setattr(SK, "_clock", lambda: t[0]); monkeypatch.setattr(SK, "_sleep", lambda s: t.__setitem__(0, t[0] + s))
    fk = Fake(**routes); out = SK.call("clip_h3turbo_768_3s", "TEST WORDS", start=START, http=fk)
    assert out["state"] == state, (case, out)
    assert out["usd"] == {"failed": 0.0, "unsettled": 0.15, "paid": 0.15}[state] and (out["data"] is None) == (state != "paid")
    assert len([c for c in fk.calls if c[0] == "POST"]) == 1 and not [c for c in fk.calls if "evil.example" in c[1]]      # one try; no key to another host
    assert t[0] <= SK.WAIT_S + 60; _no_secret(out)


@pytest.mark.parametrize("case,answer,state", [
    ("4xx", R(400, {"error": {"message": "bad " + GEM_KEY}}), "failed"),
    ("429", R(429, {"error": {}}), "failed"),
    ("connect_timeout", _key_in(requests.exceptions.ConnectTimeout()), "failed"),
    ("read_timeout", _key_in(requests.exceptions.ReadTimeout()), "unsettled"),
    ("connection_dropped", _key_in(requests.exceptions.ConnectionError()), "unsettled"),
    ("5xx", R(503, None), "failed"),          # MOVED 25 Dec 2026 (it was "unsettled", booked at the bound): Google bills no request it answers with a 4xx or a 5xx (its page Billing), and an outage booked as spent money ate the films' own stops
    ("2xx_unreadable", R(200, None), "unsettled"),
    ("2xx_without_a_file", R(200, {"steps": [{"type": "model_output", "content": [{"type": "text", "text": "no"}]}]}), "unsettled"),
    ("2xx_a_link_not_the_file", R(200, {"steps": [{"type": "model_output", "content": [{"type": "video", "uri": "https://x.googleapis.com/f"}]}]}), "unsettled"),
    ("2xx_bad_base64", R(200, {"steps": [{"type": "model_output", "content": [{"type": "video", "data": "%%%"}]}]}), "unsettled"),
])
@pytest.mark.parametrize("kind", ["clip_omni_720_3s", "pic_google", "voice_google"])
def test_r2_classes_google(kind, case, answer, state):
    fk = Fake(gem=[answer], models=[MODEL_LIST]); out = SK.call(kind, "TEST WORDS", http=fk, **ARGS[kind])
    assert out["state"] == state, (case, out)
    assert out["usd"] == (0.0 if state == "failed" else SK.KINDS[kind]["bound"]) and out["data"] is None
    assert [c[1] for c in fk.calls if c[0] == "POST"] == [SK.GEM]; _no_secret(out)


G_LINK = "https://generativelanguage.googleapis.com/v1beta/files/abc:download?alt=media"


def _as_link(uri): return R(200, {"steps": [{"type": "model_output", "content": [{"type": "video", "mime_type": "video/mp4", "uri": uri}]}]})


def test_omnis_clip_as_a_link_is_fetched_only_from_googles_own_host():
    """The coordinator's addition (2): the link is fetched once, from generativelanguage.googleapis.com only, with the key in x-goog-api-key, no redirect followed."""
    fk = Fake(gem=[_as_link(G_LINK)], file=[R(200, content=MP4)]); out = SK.call("clip_omni_720_3s", "TEST WORDS", http=fk, **ARGS["clip_omni_720_3s"])
    assert (out["state"], out["usd"], out["data"]) == ("paid", 0.25, MP4); _no_secret(out)
    gets = [c for c in fk.calls if c[0] == "GET"]
    assert [(c[1], c[3], c[2].get("allow_redirects")) for c in gets] == [(G_LINK, {"x-goog-api-key": GEM_KEY}, False)]


@pytest.mark.parametrize("case,uri,answer", [
    ("another_host", "https://storage.googleapis.com/f.mp4", None), ("a_look_alike_host", "https://generativelanguage.googleapis.com.example.net/f", None),
    ("a_user_part", "https://generativelanguage.googleapis.com" + "@" + "example.net/f", None),  # joined at the @: the package's personal-data scan (tests/test_v12_b10.py) reads a literal user@host as an e-mail
    ("http", "http://generativelanguage.googleapis.com/v1beta/files/abc", None),
    ("another_port", "https://generativelanguage.googleapis.com:8443/f", None), ("not_a_string", 42, None),
    ("a_redirect", G_LINK, R(302, None, headers={"Location": "https://example.net/f.mp4"})), ("a_404", G_LINK, R(404, None)),
    ("over_60_mb_said", G_LINK, R(200, content=MP4, headers={"Content-Length": str(60 * 1024 * 1024 + 1)})), ("over_60_mb_read", G_LINK, "big"),
    ("not_a_clip", G_LINK, R(200, content=b'{"name": "files/abc", "state": "PROCESSING"}')), ("a_dropped_fetch", G_LINK, requests.exceptions.ReadTimeout()),
])
def test_omnis_link_anywhere_else_is_never_fetched(case, uri, answer, monkeypatch):
    if answer == "big": monkeypatch.setattr(SK, "LINK_MOST", 8); answer = R(200, content=MP4)
    fk = Fake(gem=[_as_link(uri)], file=[answer if answer is not None else AssertionError("fetched")]); out = SK.call("clip_omni_720_3s", "TEST WORDS", http=fk, **ARGS["clip_omni_720_3s"])
    assert (out["state"], out["usd"], out["data"]) == ("unsettled", 0.25, None), (case, out); _no_secret(out)
    gets = [c for c in fk.calls if c[0] == "GET"]
    assert len(gets) == (1 if uri == G_LINK else 0) and all(c[1] == G_LINK for c in gets), gets          # a refused link, a redirect's target: never asked
    assert not [c for c in fk.calls if GEM_KEY in str(c[3]) and not c[1].startswith("https://generativelanguage.googleapis.com/")]


def test_a_picture_that_is_not_readable_is_unsettled():
    fk = _fal_ok(FAL_REPLY["png"], b"not a picture"); out = SK.call("pic_plain", "TEST WORDS", http=fk)
    assert (out["state"], out["usd"], out["data"]) == ("unsettled", 0.003, None); _no_secret(out)


# ------------------------------------------------------------------ what the module may touch
def test_the_module_books_nothing_and_reads_only_its_two_keys():
    src = open(os.path.join(ROOT, "whatifs", "samplekinds.py"), encoding="utf-8").read(); tree = ast.parse(src)
    mods = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    froms = {(n.module, a.name) for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names}
    assert mods <= {"__future__", "base64", "io", "os", "re", "threading", "time", "wave", "requests", "PIL", "whatifs", "urllib.parse"}, mods
    assert {f for f in froms if f[0] == "whatifs"} <= {("whatifs", "tts_gemini"), ("whatifs", "newpainter")}, froms                   # never samples, steward, governor, core's books
    names = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)} | {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    for bad in ("cost", "store", "safe_append", "door", "tell_account", "fal_allowed", "set_setting", "log", "makedirs", "getenv", "remove", "replace"):
        assert bad not in names, bad
    assert "open" not in {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}                       # no file is opened: the bytes go back to BUY
    envs = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get"
            and isinstance(n.func.value, ast.Attribute) and n.func.value.attr == "environ"]
    assert sorted(e.args[0].value for e in envs) == ["FAL_KEY", "GEMINI_KEY"] and src.count("environ") == 2


# ------------------------------------------------------------------ S8, S5 (readers): every file a kind gives goes up to Drive typed right
DRIVE_TYPE = {"png": "image/png", "mp4": "video/mp4", "wav": "audio/wav", "mp3": "audio/mpeg"}


@pytest.mark.parametrize("ext", sorted(DRIVE_TYPE))
def test_each_kinds_file_goes_up_typed_right(ext, monkeypatch, tmp_path):
    assert {v["ext"] for v in SK.KINDS.values()} <= set(DRIVE_TYPE)
    from whatifs import publish
    seen = {}

    class Ans:
        status_code, headers = 200, {"Location": "https://www.googleapis.com/upload/drive/v3/files?upload_id=1"}
        def raise_for_status(self): pass
        def json(self): return {"id": "f1"}
    def post(url, headers=None, json=None, timeout=None): seen["type"] = headers["X-Upload-Content-Type"]; return Ans()
    monkeypatch.setattr(publish, "FAKE", False); monkeypatch.setattr(publish, "gdrive_headers", lambda: {"Authorization": "Bearer t"})
    monkeypatch.setattr(publish.requests, "post", post); monkeypatch.setattr(publish.requests, "put", lambda *a, **k: Ans())
    monkeypatch.setattr(publish, "S", lambda k, *a: "")
    p = tmp_path / ("take." + ext); p.write_bytes(PNG)
    publish.drive_upload(str(p), "take." + ext)
    assert seen["type"] == DRIVE_TYPE[ext]


def test_the_next_makers_prices_and_addresses():
    """fal's own pages, read 1 Jan 2027: what five seconds cost, and the address each price stands on. No maker is asked for the name that is only an older one of the same model."""
    want = {"clip_mischief480_wide_5s": (0.025, "tbc/mischief/mischief-1/image-to-video"), "clip_mischief1_wide_5s": (0.05, "tbc/mischief/mischief-1/image-to-video"),
            **{f"clip_longcat480_{s}_5s": (0.025, "fal-ai/longcat-video/distilled/image-to-video/480p") for s in ("wide", "tall")}, **{f"clip_longcat_{s}_5s": (0.05, "fal-ai/longcat-video/distilled/image-to-video/720p") for s in ("wide", "tall")},
            **{f"clip_mischief2_{s}_5s": (0.10, "tbc/mischief/mischief-2/image-to-video") for s in ("wide", "tall")}, **{f"clip_heygen480_{s}_5s": (0.10, "heygen/heygen-video/image-to-video") for s in ("wide", "tall")}}
    assert set(want) == set(NEXT) == set(SK.NEXT_MAKERS)
    for k, (usd, model) in want.items():
        fk = _ok(k); out = SK.call(k, "TEST WORDS", http=fk, **ARGS[k]); assert (out["state"], out["usd"], out["model"]) == ("paid", usd, model), (k, out["usd"], out["model"])
        assert usd <= SK.KINDS[k]["bound"] and SK.text_most(k) >= 900, k


def test_a_seed_mischief_takes():
    """Its page: 0 to 2,147,483,647. A seed above that would be refused, and the scene with it."""
    for k in NEXT:
        fk = _ok(k); SK.call(k, "TEST WORDS", http=fk, seed=2 ** 32 - 1, **ARGS[k]); sent = [c for c in fk.calls if c[0] == "POST"][0][2]["seed"]
        assert sent == (2 ** 31 - 1 if "mischief" in k else 2 ** 32 - 1), k
