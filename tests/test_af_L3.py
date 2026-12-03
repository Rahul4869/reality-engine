"""AF-L3 - the owner's audit, ruling part 1 items c and g (N/AUDIT_3DEC/RULING_AUDIT.md).
c: ask_batch closes an abandoned batch (cancel, then read until it ended) and uses its answer, so one request is never paid twice.
g: at the monthly cap a paid text call and a paid picture send nothing (the stops in models.ask and media.still / media.animate are exercised).
No keys, no network (models.requests / media.fal_run are replaced), no sleeping, the real governor where the ruling asks for it."""
import pytest
from whatifs import core, models as M, media as MD, governor as G
from whatifs.core import store

ANSWER = "the batch's answer"


class _Rsp:
    def __init__(self, js=None, text=""): self.status_code, self._js, self.text = 200, js, text
    def json(self): return self._js
    def raise_for_status(self): pass


def test_a_batch_whose_status_read_fails_is_cancelled_read_and_never_paid_twice(monkeypatch):
    """Audit c: the first status read of a batch fails (a network fault): the batch is cancelled and read until it has ended, its one succeeded
    answer is used and booked once (basis measured_batch), and no direct call is made - before the fix the same request was paid again in full."""
    seen, direct, looks = [], [], [0]
    msg = {"content": [{"type": "text", "text": ANSWER}], "stop_reason": "end_turn", "usage": {"input_tokens": 1000, "output_tokens": 500}}
    class Net:
        def post(self, url, headers=None, json=None, timeout=None):
            seen.append(("post", url)); return _Rsp({"id": "b1"})
        def get(self, url, headers=None, timeout=None):
            seen.append(("get", url))
            if url.endswith("/b1"):
                looks[0] += 1
                if looks[0] == 1: raise ConnectionError("planted: the first status read fails")
                return _Rsp({"processing_status": "ended", "results_url": "https://results.example/out", "request_counts": {"succeeded": 1}})
            return _Rsp(text=__import__("json").dumps({"result": {"type": "succeeded", "message": msg}}))
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "requests", Net()); monkeypatch.setattr(M.time, "sleep", lambda s: None)
    monkeypatch.setattr(M, "env", lambda k, *a, **kw: "test-key")
    monkeypatch.setattr(M, "model", lambda role, *a, **k: "claude-test-1")
    monkeypatch.setattr(G, "claude_allowed", lambda *a, **k: True); monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False); monkeypatch.setattr(G, "opus_allowed", lambda *a, **k: True)
    monkeypatch.setattr(M, "ask", lambda *a, **k: direct.append(k) or "DIRECT")
    out = M.ask_batch("brief", "s", "p", want_json=False, force=True, episode="EPAFL3C")
    core.flush_costs()
    rows = [r for r in store().rows("Cost_Log") if r["episode_id"] == "EPAFL3C"]
    assert ("post", M.ANTH + "messages/batches/b1/cancel") in seen, seen                       # the abandoned batch was cancelled
    assert out == ANSWER and direct == [], (out, direct)                                          # the batch's answer, never a second paid one
    assert not [u for k, u in seen if k == "post" and u == M.ANTH + "messages"], seen              # nothing went to the direct messages address
    assert len(rows) == 1 and rows[0]["basis"] == "measured_batch", rows                         # booked exactly once


def test_a_batch_that_never_ends_goes_direct_and_books_the_worst_case_once(monkeypatch):
    """Audit c, the "open" case, through the timeout branch: the wait is over and the batch does not end after its cancel. It is cancelled once and looked at
    BATCH_CLOSE_LOOKS times (the helper never runs twice), the direct call answers, and ONE row, basis batch_unread, books the batch's worst case: the
    direct call's measured dollars x PRICE_BATCH_DISCOUNT."""
    seen, direct = [], []
    class Net:
        def post(self, url, headers=None, json=None, timeout=None):
            seen.append(("post", url)); return _Rsp({"id": "b1"})
        def get(self, url, headers=None, timeout=None):
            seen.append(("get", url)); return _Rsp({"processing_status": "in_progress"})
    def _direct(*a, **k):
        direct.append(k); M._note_call("claude", "sonnet", "claude-test-1", 0.02); return "DIRECT"      # the direct call's measured dollars (the stand-in writes no row of its own)
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "requests", Net()); monkeypatch.setattr(M.time, "sleep", lambda s: None)
    monkeypatch.setattr(M, "env", lambda k, *a, **kw: "test-key")
    monkeypatch.setattr(M, "model", lambda role, *a, **k: "claude-test-1")
    monkeypatch.setattr(G, "claude_allowed", lambda *a, **k: True); monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False); monkeypatch.setattr(G, "opus_allowed", lambda *a, **k: True)
    monkeypatch.setattr(M, "ask", _direct)
    out = M.ask_batch("brief", "s", "p", want_json=False, force=True, episode="EPAFL3O", max_wait_min=-1)      # -1: the wait is already over, so the timeout branch runs at once
    core.flush_costs()
    rows = [r for r in store().rows("Cost_Log") if r["episode_id"] == "EPAFL3O"]
    assert out == "DIRECT" and len(direct) == 1 and direct[0].get("_direct") is True, (out, direct)      # the same request, once, direct
    assert seen.count(("post", M.ANTH + "messages/batches/b1/cancel")) == 1 and [k for k, _ in seen].count("get") == M.BATCH_CLOSE_LOOKS, seen      # one cancel, a bounded number of looks, never a second close
    assert len(rows) == 1 and rows[0]["basis"] == "batch_unread", rows                                  # the worst case is on the ledger, once
    assert float(rows[0]["inr"]) == pytest.approx(0.02 * core.S("PRICE_BATCH_DISCOUNT", float) * core.S("USD_INR", float), abs=0.011), rows


def test_at_the_cap_a_paid_text_call_and_a_paid_picture_send_nothing(monkeypatch, tmp_path):
    """Audit g: with Cost_Log rows planted until the REAL governor says the month's cap is reached, models.ask raises the cap's own sentence (the one
    release.py's J1 branch looks for) and media.still / media.animate raise "fal credit exhausted" - and neither the model API nor fal is sent anything."""
    for _ in range(400):
        if G.monthly_cap_reached() and G.monthly_cap_reached(maintenance=True): break
        store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "EPAFL3G", "item": "claude_sonnet", "provider": "anthropic", "units": "1", "inr": "1000", "basis": "measured"}])
        core.refresh_spend()
    assert G.monthly_cap_reached() and G.monthly_cap_reached(maintenance=True)                  # the cap is reached by the rows alone
    posted, fal = [], []
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(MD, "FAKE", False); monkeypatch.setattr(M.time, "sleep", lambda s: None)
    monkeypatch.setattr(M.requests, "post", lambda *a, **k: posted.append((a, k)) or None)
    monkeypatch.setattr(MD, "fal_run", lambda *a, **k: fal.append((a, k)) or None)
    monkeypatch.setattr(M.requests, "get", lambda *a, **k: posted.append((a, k)) or None)      # with the cap's stop removed nothing may reach the network: the model list is not asked for ...
    monkeypatch.setattr(M, "model", lambda role, *a, **k: "claude-test-1"); monkeypatch.setattr(M, "env", lambda k, *a, **kw: "test-key")      # ... and no key is looked for
    with pytest.raises(RuntimeError) as ei:
        M.ask("sonnet", "s", "p", want_json=False, episode="EPAFL3G")
    assert str(ei.value).startswith("monthly budget cap reached"), str(ei.value)                # release.py's J1 test: nothing was paid, no try, no row
    with pytest.raises(RuntimeError, match="fal credit exhausted"):
        MD.still("a quiet sea at dawn", str(tmp_path / "still.png"), "EPAFL3G")
    with pytest.raises(RuntimeError, match="fal credit exhausted"):
        MD.animate("https://example.invalid/still.png", None, "the sea moves", str(tmp_path / "clip.mp4"), "EPAFL3G")
    assert posted == [] and fal == [], (posted, fal)                                             # nothing was sent: no model call, no picture


def test_a_batch_unread_row_is_not_counted_as_direct_in_the_hunt_scan(setting):
    """AF-L3r (finance.py hunt_scan): a batch_unread row (a never-ended batch's worst case, booked at the batch discount) is not "direct at full price".
    One overhead role (premortem), all its rows before the credit line opened: a full-price row (direct), a measured_batch row and a batch_unread row
    (neither direct). Fixture style of tests/test_v12_v4c_15.py (the `setting` cells, Cost_Log rows appended to the fake store, a fixed NOW)."""
    import datetime as dt, json
    from whatifs.core import iso
    from whatifs.org import finance as FIN
    now = dt.datetime(2026, 12, 11, 6, 0, tzinfo=dt.timezone.utc)
    line = {"usd": 200, "from": "2026-12-08", "until": "2026-12-31"}                              # the rows of 2 Dec lie inside no credit line
    for k, v in {"USD_INR": "99", "CLAUDE_CREDIT_LINES": json.dumps([line]), "CLAUDE_CREDIT_USD_MONTH": "200", "CLAUDE_CREDIT_FROM": line["from"],
                 "CLAUDE_CREDIT_UNTIL": line["until"]}.items(): setting(k, v)
    FIN.forget()
    def row(inr, basis, ts):
        r = {c: "" for c in core.TABS["Cost_Log"]}; r.update(ts=ts, item="premortem", role="premortem", inr=str(inr), basis=basis); return r
    store().append("Cost_Log", [row(40, "measured", "2026-12-02T01:00:00Z"), row(500, "measured_batch", "2026-12-02T02:00:00Z"),
                                row(300, "batch_unread", "2026-12-02T03:00:00Z"), row(7, "measured", iso(now))])          # the last one: inside the line, not direct
    scan = [x for x in FIN.hunt_scan(now, store()) if x["role"] == "premortem"]
    assert len(scan) == 1, scan
    # batch_unread is NOT direct; it IS counted in the line's month total `inr` (_top_lines sums every non-summary row) and in the role's rows (`mine`, the cache share)
    assert scan[0]["inr"] == 847.0 and scan[0]["direct_n"] == 1 and scan[0]["direct_inr"] == 40.0, scan          # before the fix: direct_n 2, direct_inr 340.0
