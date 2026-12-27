"""26 Dec 2026: with the half-price looks on, no story film of a practice life came out. The half-price request leaves on a thread of its own, and there the practice world did not know who had asked:
every look was answered with {"ok": true}, which is no look. The real Google reads the question itself; the world does now too, and bills half."""
import json, re, threading
import pytest
from tools import livesim_film as F, livesim_world as W

URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-x:generateContent"

def _asked_on(name, monkeypatch):
    monkeypatch.setattr(threading.Thread, "start", threading.Thread.start); F.carry(); got = {}
    monkeypatch.setattr(F, "words", lambda: (f"seen: {(getattr(F.TLS, 'ctx', None) or {}).get('prompt')}", [], None)); F._now("ask_vision", prompt="the picture of shot 1")
    try: t = threading.Thread(target=lambda: got.update(F.hint("POST", URL, b"")), name=name); t.start(); t.join(9)
    finally: F.TLS.ctx = None
    return got

def test_a_half_price_look_on_its_own_thread_is_answered_as_the_one_who_asked(monkeypatch):
    got = _asked_on("gemini-flex-gemini-x", monkeypatch); assert got["role"] == "ask_vision" and got["text"] == "seen: the picture of shot 1"

def test_any_other_thread_carries_nothing(monkeypatch):
    assert _asked_on("a-worker", monkeypatch)["text"] == "seen: None"

def test_the_world_bills_a_half_price_look_at_half_and_says_so():
    src = open(W.__file__, encoding="utf-8").read(); assert W.flex_of(json.dumps({"serviceTier": "flex"}).encode()) == (0.5, {"serviceTier": "flex"}) and W.flex_of(b"{}") == (1.0, {})
    assert re.search(r"self\.pay\(t, \"google\", google_usd\(t, mid, tin, out \+ think\) \* half", src)
