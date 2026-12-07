"""The last open code points of 7 Dec 2026 (NOTES/PR13_FINISH/BRIEF.md): one test group an item. No keys, no network, no paid call."""
import os
import pytest
from whatifs import core

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class _R:
    def __init__(self, status, body): self.status_code, self._b = status, body
    def json(self):
        if isinstance(self._b, Exception): raise self._b
        return self._b
    @property
    def text(self): return str(self._b)

# ---------------- 1: a WhatsApp send Meta refuses says why (Meta's code and short reason; never a token, never a phone number whole)
META_REFUSAL = {"error": {"message": "(#131047) Re-engagement message", "type": "OAuthException", "code": 131047, "error_subcode": 2494010,
                          "error_data": {"messaging_product": "whatsapp", "details": "Message failed to send because more than 24 hours have passed since "
                                                                                     "the customer last replied to this number 919876543210."},
                          "fbtrace_id": "AbCdEfGh123"}}

def _refused(monkeypatch, reply):
    from whatifs import wa as WA
    import requests
    said = []
    monkeypatch.setenv("WA_TOKEN", "EAAtoken-planted-0123456789abcdef"); monkeypatch.setenv("WA_PHONE_ID", "1234567890123"); monkeypatch.setenv("OWNER_WA", "919876543210")
    monkeypatch.setattr(WA, "FAKE", False); monkeypatch.setattr(WA, "log", lambda msg, level="INFO": said.append((level, msg)))
    monkeypatch.setattr(requests, "post", lambda *a, **k: reply)
    return WA, said

def test_a_refused_whatsapp_send_logs_metas_code_and_reason(monkeypatch):
    WA, said = _refused(monkeypatch, _R(400, META_REFUSAL))
    assert WA.wire_raw("v27.0", {"type": "text", "text": {"body": "hi"}}) == ""
    line = " ".join(m for _, m in said)
    assert "131047" in line and "2494010" in line and "24 hours" in line, said        # Meta's own code, subcode and short reason
    assert "EAAtoken" not in line and "919876543210" not in line and "1234567890123" not in line, line
    assert "400" in line

def test_a_refusal_without_metas_error_body_still_says_the_status(monkeypatch):
    WA, said = _refused(monkeypatch, _R(502, ValueError("not json")))
    assert WA.wire_raw("v27.0", {"type": "text", "text": {"body": "hi"}}) == ""
    line = " ".join(m for _, m in said)
    assert "502" in line and "EAAtoken" not in line and "919876543210" not in line, said

def test_a_refused_image_upload_logs_metas_code(monkeypatch, tmp_path):
    WA, said = _refused(monkeypatch, _R(400, META_REFUSAL))
    png = tmp_path / "c.png"; png.write_bytes(b"\x89PNG\r\n\x1a\n")
    assert WA.send_image(str(png), "chart") == ""
    line = " ".join(m for _, m in said)
    assert "131047" in line and "919876543210" not in line and "EAAtoken" not in line, said
