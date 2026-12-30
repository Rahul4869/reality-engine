"""JOB 68 part 3 (26 Dec 2026): a look that was left waiting is booked once. When the wait runs out, ONE row stands for the half-price request that is still
out, at the most it can cost at half price and marked not known (basis timeout_unread, as models._unread_row); an answer that still comes while the job
lives turns that row into its true price - one row for one request, never two, never none, also when the row was already written to the Sheet. The money
held covers both requests while both are out; a broken line while waiting goes the same way; a refusal bills nothing. Scripted stand-in for Google."""
import threading
import pytest
import requests
from whatifs import core, models as M, governor as G
from tests import duet_outage_kit as K


@pytest.fixture
def live(monkeypatch):
    K.real(monkeypatch, M)
    known = {r: "m-" + r for r in ("opus", "sonnet", "fable", "haiku", "gem_pro", "gem_flash")}
    monkeypatch.setattr(M, "_models", dict(known)); monkeypatch.setattr(M, "discover_models", lambda **k: dict(known))
    monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False)
    monkeypatch.setenv("GEMINI_KEY", "k-test"); monkeypatch.setenv("ANTHROPIC_KEY", "k-test")
    core.set_setting("BATCH_ON", "FALSE"); core.set_setting("FLEX_LOOKS_ON", "TRUE"); K.waits(monkeypatch)
    monkeypatch.setattr(M, "_flex_join", lambda t, wait: t.join(0.05))          # the wait runs out at once unless the answer is there
    M._CUR.task = ""; M._CALL.task = ""; M._CALL.last = {}
    gate = threading.Event(); done = threading.Event(); late = {"answer": None}; held = []
    def net(method, url, kw):
        if (kw.get("json") or {}).get("serviceTier") == "flex":
            if late["answer"] == "now": return _ok(tier="flex")
            gate.wait(5); a = late["answer"]
            try:
                if isinstance(a, Exception): raise a
                return a
            finally: done.set()
        held.append(G._OUT["inr"]); return _ok(tier="standard")
    seen = K.install(monkeypatch, net)
    yield {"gate": gate, "done": done, "late": late, "held": held, "net": seen}
    gate.set(); M._CUR.task = ""; M._CALL.task = ""


def _ok(tier=None, in_tok=1000, out_tok=200):
    u = {"promptTokenCount": in_tok, "candidatesTokenCount": out_tok}
    if tier: u["serviceTier"] = tier
    return K.Resp(200, {"candidates": [{"content": {"parts": [{"text": '{"ok": 1}'}]}, "finishReason": "STOP"}], "usageMetadata": u})

def _rows(): return K.cost_rows("google")

def _late(live, answer):
    """The left half-price request answers now; returns once its own thread has ended (its row is then settled)."""
    live["late"]["answer"] = answer; live["gate"].set(); assert live["done"].wait(5)
    for t in [t for t in threading.enumerate() if t.name.startswith("gemini-flex-")]: t.join(5)

def _most_half(role="gem_flash"):
    pin, pout, _ = M._gem_prices(role, "m-" + role)
    return round((M._gem_in_most("You judge pictures.", "Describe.", [("image/png", "AAAA")]) * pin + (4000 + M.THINK_ROOM) * pout) / 1e6 * M.FLEX_DISCOUNT * core.S("USD_INR", float), 2)

def _true_half(role="gem_flash", in_tok=1000, out_tok=200):
    pin, pout, _ = M._gem_prices(role, "m-" + role)
    return round((in_tok * pin + out_tok * pout) / 1e6 * M.FLEX_DISCOUNT * core.S("USD_INR", float), 2)

def _look(): return M.ask_vision("You judge pictures.", "Describe.", [("image/png", "AAAA")], episode="SHBOOK", roles=("gem_flash", "gem_flash"))


@pytest.mark.parametrize("written", [False, True], ids=["late-before-the-flush", "late-after-the-flush"])
def test_a_left_look_is_one_row_at_its_most_then_its_true_price(live, monkeypatch, written):
    flush = core.flush_costs
    if not written: monkeypatch.setattr(core, "flush_costs", lambda: None)              # the row is still in the job's own buffer when its answer comes
    assert _look() == {"ok": 1}                                                          # the wait ran out: the look's next try asked normally
    if written: flush()
    with core._clock: buf = [r for r in core._cost_buf if r["provider"] == "google"]
    left = [r for r in (core.store().rows("Cost_Log") if written else buf) if r.get("basis") == "timeout_unread"]
    assert len(left) == 1 and float(left[0]["inr"]) == pytest.approx(_most_half(), abs=0.01) and int(left[0]["out_tok"] or 0) == 0
    assert bool(buf) is not written
    before = core.month_spend("google")
    _late(live, _ok(tier="flex"))
    assert core.month_spend("google") == pytest.approx(before - _most_half() + _true_half(), abs=0.02)      # the month's count follows the row
    monkeypatch.setattr(core, "flush_costs", flush); rows = _rows()
    assert len(rows) == 2                                                                # two requests, two rows: never a third
    one = [r for r in rows if r["cid"] == left[0]["cid"]]
    assert len(one) == 1 and one[0]["basis"] == "measured_flex" and float(one[0]["inr"]) == pytest.approx(_true_half(), abs=0.01)


def test_the_money_held_covers_both_requests_while_both_are_out(live):
    _look()
    pin, pout, _ = M._gem_prices("gem_flash", "m-gem_flash")
    dear = (M._gem_in_most("You judge pictures.", "Describe.", [("image/png", "AAAA")]) * pin + (4000 + M.THINK_ROOM) * pout) / 1e6 * core.S("USD_INR", float)
    assert live["held"] and live["held"][0] == pytest.approx(dear * (1 + M.FLEX_DISCOUNT), rel=0.01)      # the normal try out beside the left half-price one
    _late(live, _ok(tier="flex"))
    assert G._OUT["inr"] == pytest.approx(0.0, abs=0.001)


def test_a_late_refusal_bills_nothing(live):
    _look(); cid = [r for r in _rows() if r.get("basis") == "timeout_unread"][0]["cid"]
    _late(live, K.Resp(503, {"error": {"code": 503, "message": "flex queue full", "status": "UNAVAILABLE"}}))
    row = [r for r in _rows() if r["cid"] == cid]
    assert len(row) == 1 and float(row[0]["inr"]) == 0.0 and row[0]["basis"] == "flex_refused"


def test_a_late_broken_line_stays_at_its_most(live):
    _look(); _late(live, requests.exceptions.ReadTimeout("read timed out (planted)"))
    left = [r for r in _rows() if r.get("basis") == "timeout_unread"]
    assert len(left) == 1 and float(left[0]["inr"]) == pytest.approx(_most_half(), abs=0.01)


def test_a_broken_line_while_waiting_is_one_row_at_half_its_most_then_the_normal_try(live, monkeypatch):
    seen = []
    def net(method, url, kw):
        seen.append(dict(kw.get("json") or {}))
        if seen[-1].get("serviceTier") == "flex": raise requests.exceptions.ReadTimeout("read timed out (planted)")
        return _ok(tier="standard")
    K.install(monkeypatch, net)
    assert M.ask_vision("You judge pictures.", "Describe.", [("image/png", "AAAA")], episode="SHBOOK") == {"ok": 1} and len(seen) == 2 and "serviceTier" not in seen[1]      # the lost road is not asked again (core.lost): the next road, normally
    rows = _rows(); left = [r for r in rows if r.get("basis") == "timeout_unread"]
    assert len(rows) == 2 and len(left) == 1 and float(left[0]["inr"]) == pytest.approx(_most_half(), abs=0.01)      # half price at most, never the full price


def test_a_refusal_bills_nothing(live, monkeypatch):
    K.install(monkeypatch, lambda m, u, kw: K.Resp(503, {"error": {"code": 503, "message": "flex queue full"}}) if (kw.get("json") or {}).get("serviceTier") == "flex" else _ok(tier="standard"))
    assert _look() == {"ok": 1}
    rows = _rows(); assert len(rows) == 1 and rows[0]["basis"] == "measured"


def test_an_answer_in_time_is_one_row_of_its_true_price(live):
    live["late"]["answer"] = "now"
    assert _look() == {"ok": 1}
    rows = _rows(); assert len(rows) == 1 and rows[0]["basis"] == "measured_flex" and float(rows[0]["inr"]) == pytest.approx(_true_half(), abs=0.01)
