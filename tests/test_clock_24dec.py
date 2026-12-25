"""24 Dec 2026, row 35: the outside clock (mission_control/worker.js) keeps the posting hours and carries his taps. When its GitHub key had
ended it wrote so in its own store and told nobody. The pipeline reads that store at every tick and tells him, once, and takes the card back."""
import json
from whatifs import caretaker as CT, core, dash as DS, notify as NT

ITEM = "Relay key (GH_DISPATCH_TOKEN, Cloudflare)"

class _KV:
    def __init__(s, **v): s.v = v
    def get(s, key): assert key == "wd_status"; return json.dumps(s.v) if s.v else None
    def put(s, *a): raise AssertionError("no relay key here: no letter is written")

def _is(monkeypatch, **v): monkeypatch.setattr(DS, "_kv", lambda: _KV(**v)); CT.clock_check()
def _cards(): return [r for r in NT.open_rows() if r.get("kind") == "expiry"]

def test_a_dead_key_of_the_outside_clock_is_told_once_and_leaves_by_itself(monkeypatch):
    core.store().append("Expiry_Calendar", [{"item": ITEM, "expires": "", "renew": "Regenerate it", "reminded": ""}])
    _is(monkeypatch, at=core.iso(), seen="http 401"); _is(monkeypatch, at=core.iso(), seen="http 401"); card, = _cards()
    assert "has ended" in card["text"] and "your taps" in card["text"].lower() and "Regenerate" in card["text"] and "401" not in card["text"]
    _is(monkeypatch, at=core.iso(), seen="runs"); assert _cards() == []

def test_a_key_that_works_or_a_clock_that_cannot_be_read_tells_him_nothing(monkeypatch):
    _is(monkeypatch, at=core.iso(), seen="runs"); _is(monkeypatch, at=core.iso(), seen="http 403"); _is(monkeypatch); monkeypatch.setattr(DS, "_kv", lambda: None); CT.clock_check(); assert _cards() == []

def test_every_tick_reads_the_clock(monkeypatch):
    import inspect; from whatifs import manage as MG
    assert "CT.clock_check()" in inspect.getsource(MG.clocks) and inspect.getsource(MG.tick).count("clocks()") == 2
