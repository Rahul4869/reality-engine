"""Row L39 (24 Dec 2026): the practice stand-ins answer as the real sellers do, and the code reads those answers. Offline: the livesim world is asked at the wire, nothing calls out."""
import json, types
import pytest
from whatifs import core, eleven as EL, models as M, publish as PUB

T0 = 1798000000.0

@pytest.fixture
def world(tmp_path):
    from tools import livesim_world as W
    life = types.SimpleNamespace(dir=str(tmp_path), seed="1", special={}, total=lambda w, v, t: 15); return W.World(life, W.Kit(str(tmp_path / "kit")))

class Answer:
    def __init__(self, got): self.status_code, self.headers, self.content = got[0], got[1], got[2]; self.text = got[2].decode("utf-8", "replace")
    def json(self): return json.loads(self.text)

@pytest.fixture
def wire(world, monkeypatch):
    """publish.py and models.py as they are live, their requests answered by the world."""
    from urllib.parse import urlencode
    def call(m):
        def go(url, headers=None, params=None, json=None, data=None, timeout=0, **k):
            body = __import__("json").dumps(json).encode() if json is not None else data or b""; q = urlencode(params or {})
            return Answer(world.handle(T0, "test", m, url + (("&" if "?" in url else "?") + q if q else ""), dict(headers or {}), body, {}))
        return go
    for mod in (PUB, M): monkeypatch.setattr(mod, "FAKE", False)
    monkeypatch.setattr(PUB, "gheaders", lambda *a, **k: {"Authorization": "Bearer yt"}); monkeypatch.setattr(PUB.requests, "get", call("GET")); monkeypatch.setattr(M.requests, "post", call("POST")); return world

def test_the_practice_voice_gives_the_times_of_letters_as_the_real_one(world):
    voice = "https://queue.fal.run/elevenlabs/tts/eleven-v4"; said = "[softly] What if nobody lied? One day."
    r = Answer(world.handle(T0, "test", "POST", voice, {}, json.dumps({"text": said, "timestamps": True}).encode(), {})).json(); out = Answer(world.handle(T0 + 60, "test", "GET", r["response_url"], {}, b"", {})).json()
    ts = out["timestamps"]; assert all(set(p) == {"characters", "character_start_times_seconds", "character_end_times_seconds"} and len(p["characters"]) == len(p["character_start_times_seconds"]) == len(p["character_end_times_seconds"]) for p in ts) and len(ts) > 1
    words = EL.word_list(ts); assert [w for w, _s, _e in words] == ["What", "if", "nobody", "lied?", "One", "day."] and all(s < e for _w, s, e in words) and all(a[2] <= b[1] for a, b in zip(words, words[1:]))

def test_a_channel_without_a_film_has_no_uploads_list_and_its_first_film_still_goes_up(wire):
    """YouTube answers 404 playlistNotFound for the uploads of a channel that has none. Read as "cannot be asked", the first film of a new channel waited for ever."""
    assert PUB.uploads() == [] and PUB.on_channel("What if nobody lied?", None) in (None, "")

def test_the_same_404_on_a_channel_that_has_films_is_no_empty_list(wire, monkeypatch):
    """YouTube loses the list at times (Google's tracker, issue 581922005). With films on the channel nothing is concluded: the film waits."""
    real = PUB.requests.get
    def get(url, **k):
        r = real(url, **k)
        if "channels" in url: j = r.json(); j["items"][0]["statistics"]["videoCount"] = "3"; r.text = json.dumps(j)
        return r
    monkeypatch.setattr(PUB.requests, "get", get)
    with pytest.raises(RuntimeError, match="could not be read"): PUB.uploads()

def test_a_private_film_on_a_channel_that_shows_none_is_seen(wire, monkeypatch):
    """The channel's own count holds public films only (YouTube's page of channels), so "0" is no proof: a private copy a person put up is asked for by name before the channel is called empty."""
    wire.videos["OUR001xxxxx"] = {"snippet": {"title": "What if nobody lied?"}, "status": {"privacyStatus": "private"}, "at": T0 - 60}; real = PUB.requests.get
    def get(url, **k):
        if "playlistItems" in url: return Answer((404, {}, b'{"error": {"errors": [{"reason": "playlistNotFound"}]}}'))
        r = real(url, **k)
        if url.endswith("channels"): j = r.json(); j["items"][0]["statistics"]["videoCount"] = "0"; r.text = json.dumps(j)
        return r
    monkeypatch.setattr(PUB.requests, "get", get); assert [v[:2] for v in PUB.uploads()] == [("OUR001xxxxx", "What if nobody lied?")]

@pytest.mark.parametrize("answer", [{"promptFeedback": {"blockReason": "SAFETY"}, "usageMetadata": {"promptTokenCount": 900}},
                                    {"candidates": [{"finishReason": "PROHIBITED_CONTENT", "index": 0}], "usageMetadata": {"promptTokenCount": 900}},
                                    {"candidates": [{"finishReason": "RECITATION", "content": {"parts": [{"text": "It begins and"}]}}], "usageMetadata": {"promptTokenCount": 900}}], ids=["the question", "the answer", "half an answer"])
def test_a_refusal_of_googles_is_a_refusal_and_not_an_empty_answer(monkeypatch, answer):
    """Code 200 with nothing in it: an empty text, and half a text, were handed on as the answer, or asked and paid of the same model again."""
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "model", lambda r: "gemini-x"); monkeypatch.setattr(M.requests, "post", lambda *a, **k: types.SimpleNamespace(status_code=200, text="", json=lambda: answer))
    with pytest.raises(M.Declined): M._gemini("gem_flash", "s", "p", 100, 0.2, False, False)
    assert [r for r in core.store().rows("Cost_Log") if r["provider"] == "google"] or core._cost_buf      # what it cost is on record

def test_the_practice_google_can_refuse_too(wire, monkeypatch):
    wire.faults["gemini"] = "blocked"; mid = wire.google_models()[0]["name"].split("/")[-1]; monkeypatch.setattr(M, "model", lambda r: mid)
    with pytest.raises(M.Declined): M._gemini("gem_flash", "s", "p", 100, 0.2, False, True)

def test_no_figures_yet_is_a_reply_without_rows(world):
    r = Answer(world.handle(T0, "test", "GET", "https://youtubeanalytics.googleapis.com/v2/reports?ids=channel%3D%3DMINE&startDate=2026-12-01&endDate=2026-12-20&metrics=views&dimensions=day", {"Authorization": "Bearer yt"}, b"", {})).json(); assert "columnHeaders" in r and "rows" not in r

def test_the_practice_meta_lists_the_reels_that_went_out(wire, monkeypatch):
    """It answered "no Reel" for ever; the real lists name each with its words (GET <account>/media, GET <page>/video_reels), from `since` on."""
    monkeypatch.setattr(PUB, "MH", lambda: {}); core.set_setting("IG_TRIAL_REELS_ON", "FALSE"); at = core.dt.datetime.fromtimestamp(T0, core.dt.timezone.utc)
    for to, p in (("Instagram", "instagram"), ("Facebook", "facebook")):
        assert PUB.reel_there(p, ["The shoes"], at) == ""
        wire.posts.append({"t": T0, "to": to, "id": "77", "text": "The shoes"}); assert PUB.reel_there(p, ["The shoes"], at) == "77" and PUB.reel_there(p, ["Rain"], at) == ""
        assert PUB.reel_there(p, ["The shoes"], at + core.dt.timedelta(hours=2)) == ""
