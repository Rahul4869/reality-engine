"""REVIEW1 LIST B (NOTES/LIVE_AUDIT/REVIEW1_MEND_BRIEF.md, 11 Dec 2026): the checks, the release, the money. Each test fails on ec6203f for the case
the review found and passes after its mend. No real call: every request to a service is captured."""
import json, socket
import pytest
from whatifs import core
from tests.test_mend_11dec import _ans, _PREM, _TITLE


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    """No test here reaches any service: a connection out of this process is refused (a model list asked in real mode included)."""
    def refuse(*a, **k): raise ConnectionRefusedError("no network in tests/test_review1_b.py")
    monkeypatch.setattr(socket.socket, "connect", refuse); monkeypatch.setattr(socket, "create_connection", refuse)


class _R:
    """A stand-in reply of `requests`: a status and a JSON body."""
    def __init__(self, code, j=None, text=""): self.status_code, self._j, self.text, self.headers = code, j, text, {}
    def json(self): return self._j


def _thinking_service(sent, thinks=4000, answers=700):
    """Google's service as its page tells it (the thinking guide, read 11 Dec 2026: the output limit "sets the maximum number of tokens a response
    can generate, including thought tokens"): the model thinks `thinks` tokens, then writes the answer of `answers` tokens; a reply that does not
    fit the request's maxOutputTokens is cut (finishReason MAX_TOKENS) and still billed for what was made."""
    def post(url, headers=None, json=None, timeout=None, **k):
        sent.append(json); room = int(json["generationConfig"]["maxOutputTokens"])
        cut = thinks + answers > room
        body = {"modelVersion": "fake-pro-3", "candidates": [{"content": {"parts": [] if cut else [{"text": _json.dumps(_ans())}]},
                                                              "finishReason": "MAX_TOKENS" if cut else "STOP"}],
                "usageMetadata": {"promptTokenCount": 900, "thoughtsTokenCount": min(thinks, room), "candidatesTokenCount": 0 if cut else answers}}
        return _R(200, body)
    return post

_json = json


# ------------------------------------------------------------------ B1 (area 2 no. 1): the stranger's call on the real service
def test_b1_the_strangers_call_has_room_to_think_and_still_answer_and_inr_prices_that_room(monkeypatch, tmp_path):
    """Review 1 area 2 no. 1: each stranger call allowed 2,500 output tokens (1,800 of thinking room + 700 for the answer) and Gemini's thinking
    shares that limit; a Pro model that thinks 4,000 tokens on one look (half the room the house's other video judge, org/floor.py, gives a look)
    was cut, paid, and read as COULD NOT LOOK. MENDED: the request carries the house's thinking room for a look and room for the whole answer;
    inr() prices exactly that room, so the money door counts the most the call can be billed."""
    from whatifs import stranger as STRG, models as M, governor as G
    from whatifs.org import floor as FL
    monkeypatch.setattr(STRG, "FAKE", False); monkeypatch.setattr(M, "FAKE", False)
    monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False); monkeypatch.setattr(M, "model", lambda role: "fake-pro-3")
    sent = []; monkeypatch.setattr(M.requests, "post", _thinking_service(sent))
    wav = tmp_path / "voice.wav"; wav.write_bytes(b"RIFF" + b"\0" * 64)
    r = STRG.hear(str(wav), _PREM, _TITLE, "SH209912119101")
    assert len(sent) == 1 and r["status"] == "pass", (r, [s["generationConfig"] for s in sent])
    room = sent[0]["generationConfig"]["maxOutputTokens"]
    assert STRG.THINK >= FL.THINK and room == STRG.OUT_TOK == STRG.THINK + STRG.ANSWER and STRG.ANSWER >= 1000, (room, STRG.THINK)
    u = core.S("USD_INR", float); pin, pout = core.S("PRICE_GEM_PRO_IN", float), core.S("PRICE_GEM_PRO_OUT", float)
    assert STRG.inr(30) == round(((30 * 100 + STRG.IN_TOK) * pin + room * pout) / 1e6 * u, 2)          # the money door's figure is the room the request carries
