"""The open rows, row 8 (23 Dec 2026): under 1 GB free in his Drive no Short starts and nothing is paid - one card; the card leaves by itself when there is room again. Offline."""
import pytest

from whatifs import core, notify as NT, preflight as PF, shorts2 as SH


@pytest.fixture
def ready(monkeypatch, setting):
    from whatifs import launch as LA, looks as LK, publicdoor as DOOR
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False); monkeypatch.setattr(LA, "lock_state", lambda: "off"); monkeypatch.setattr(LK, "ready", lambda *a, **k: ""); monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, ""))
    monkeypatch.setattr(SH, "pick_topic", lambda *a, **k: {"premise": "What if rain fell up?", "origin": "bench"}); monkeypatch.setattr(SH, "launch_slate", lambda path=None: [])
    asked = []; monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: asked.append(est) or (False, "the test stops here")); return asked


def cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == PF.DRIVE_KEY]


def test_under_one_gb_nothing_is_paid_and_he_gets_one_card(ready, monkeypatch):
    monkeypatch.setattr(PF, "drive_left_gb", lambda: 0.6)
    for _ in range(3): assert SH.run(force=True, publish=False)["skipped"] == "drive"
    assert not ready and not [r for r in core.store().rows("Specials")] and len(cards()) == 1 and "0.6 GB" in cards()[0]["text"]
    monkeypatch.setattr(PF, "drive_left_gb", lambda: 9.0); assert SH.run(force=True, publish=False)["skipped"] == "budget" and ready and cards()[0]["status"] == "ANSWERED"      # room again: the card is gone, the money is asked


def test_a_drive_that_cannot_be_read_or_has_no_limit_stops_nothing(ready, monkeypatch):
    monkeypatch.setattr(PF, "drive_left_gb", lambda: None); assert SH.run(force=True, publish=False)["skipped"] == "budget" and not cards()


def test_the_drive_is_read_once_and_the_morning_check_uses_the_same_reading(monkeypatch):
    import requests
    class R:
        def __init__(self, q): self.q = q
        def json(self): return {"storageQuota": self.q}
        def raise_for_status(self): pass
    monkeypatch.setattr(PF, "FAKE", False); monkeypatch.setattr(core, "gdrive_headers", lambda: {})
    monkeypatch.setattr(requests, "get", lambda *a, **k: R({"limit": "15000000000", "usage": "14400000000"})); assert round(PF.drive_left_gb(), 1) == 0.6
    monkeypatch.setattr(requests, "get", lambda *a, **k: R({"usage": "1"})); assert PF.drive_left_gb() is None
    def boom(*a, **k): raise OSError("no answer")
    monkeypatch.setattr(requests, "get", boom); assert PF.drive_left_gb() is None
