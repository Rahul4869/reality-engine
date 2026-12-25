"""Row 25 (24 Dec 2026, 06:05Z): fal refused its own list of models (403) to our key, though the list is open to everybody (asked without a key on 24 Dec 2026: 200). A newer version of the voice is still found, he is told of it once,
and the voice in use goes on. Offline."""
import pytest, requests
from whatifs import core, eleven as EL, scout as SC

class A:
    def __init__(self, code, body=None): self.status_code, self.body = code, body
    def json(self): return self.body
    def raise_for_status(self):
        if self.status_code >= 400: raise requests.HTTPError(f"{self.status_code} Client Error: Forbidden")

LIST = {"models": [{"endpoint_id": f"elevenlabs/tts/eleven-{v}", "metadata": {"status": "active"}} for v in ("v4", "v4-turbo", "v5")]}

@pytest.fixture
def fal(monkeypatch):
    """fal's list as it answers: `fal(with a key, without one)`; the calls are kept."""
    monkeypatch.setenv("FAL_KEY", "test-key"); monkeypatch.setattr(EL, "FAKE", False); calls = []
    def make(keyed, plain):
        def get(url, params=None, headers=None, timeout=None): calls.append(bool((headers or {}).get("Authorization"))); return keyed if calls[-1] else plain
        monkeypatch.setattr(requests, "get", get); return calls
    return make

def told(): return [r for r in core.store().rows("Owner_Actions")]

def test_a_list_refused_to_our_key_is_read_without_it_and_he_is_told_once(fal):
    calls = fal(A(403), A(200, LIST)); mine = EL.model_id()
    for _ in range(3): EL.newer()
    r, = told(); assert "version 5" in r["text"] and "Nothing for you to do" in r["text"] and EL.model_id() == mine == "elevenlabs/tts/eleven-v4" and calls[:2] == [True, False]

def test_a_list_refused_to_everybody_alarms_nobody_and_the_voice_goes_on(fal):
    fal(A(403), A(403))
    for _ in range(3): assert EL.newer() == ""
    assert told() == [] and EL.model_id() == "elevenlabs/tts/eleven-v4" and EL.live_voices(EL.model_id()) == EL.DOC_VOICES      # the voices we know: none is called gone because a list was shut

def test_a_list_that_answers_our_key_is_asked_once(fal):
    calls = fal(A(200, LIST), A(500)); EL.newer(); assert calls == [True] and len(told()) == 1

def test_another_sellers_refusal_is_never_asked_without_its_key(fal):
    calls = fal(A(401), A(200, {}))
    with pytest.raises(requests.HTTPError): SC._get(f"{SC.AA}/media", None, {"Authorization": "x"})
    assert calls == [True]
