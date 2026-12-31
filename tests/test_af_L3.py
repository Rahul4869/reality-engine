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


def _m4_net(monkeypatch, result):
    """The batch door with one planted result item; every batch body sent is kept."""
    sent, direct = [], []
    class Net:
        def post(self, url, headers=None, json=None, timeout=None):
            if url.endswith("messages/batches"): sent.append(json["requests"][0]["params"])
            return _Rsp({"id": "b4"})
        def get(self, url, headers=None, timeout=None):
            if url.endswith("/b4"): return _Rsp({"processing_status": "ended", "results_url": "https://results.example/out"})
            return _Rsp(text=__import__("json").dumps({"result": result}))
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "requests", Net()); monkeypatch.setattr(M.time, "sleep", lambda s: None)
    monkeypatch.setattr(M, "env", lambda k, *a, **kw: "test-key"); monkeypatch.setattr(M, "model", lambda role, *a, **k: "claude-test-1")
    monkeypatch.setattr(M, "_NO_SAMPLING", set())
    monkeypatch.setattr(G, "claude_allowed", lambda *a, **k: True); monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False); monkeypatch.setattr(G, "opus_allowed", lambda *a, **k: True)
    monkeypatch.setattr(M, "ask", lambda *a, **k: direct.append(k) or "DIRECT")
    lines = []; real = M.log; monkeypatch.setattr(M, "log", lambda m, *a, **k: (lines.append(str(m)), real(m, *a, **k))[1])
    return sent, direct, lines


def test_m4_a_batch_never_carries_the_temperature_its_model_refused_and_an_errored_result_says_why(monkeypatch):
    """LIVE_AUDIT M4 (F4; runs 47942123245, 48166262245, 48438597370: 'batch path not used for premortem (batch result errored) - normal call
    instead' - full price every time). The direct call drops `temperature` after the model's 400 (Opus 5.5 / Sonnet 5.5 refuse it) and the drift
    book keeps 'sampling|<model>' in DRIFT_KNOWN, but the batch body still carried it, so every batch result errored. MENDED: a batch body leaves
    out the temperature this job or the drift book knows its model refused; an errored result names its error in the log line, and one that
    names the temperature teaches the job (and the drift book) at once."""
    msg = {"content": [{"type": "text", "text": ANSWER}], "stop_reason": "end_turn", "usage": {"input_tokens": 1000, "output_tokens": 500}}
    sent, direct, _ = _m4_net(monkeypatch, {"type": "succeeded", "message": msg})
    core.set_setting("DRIFT_KNOWN", '{"sampling|claude-test-1": "2026-12-07"}')
    assert M.ask_batch("premortem", "s", "p", want_json=False, force=True, episode="EPM4A") == ANSWER and direct == []
    assert len(sent) == 1 and "temperature" not in sent[0], sent                                   # the half-price answer, no refused setting
    err = {"type": "errored", "error": {"type": "error", "error": {"type": "invalid_request_error", "message": "temperature is not supported for this model"}}}
    sent, direct, lines = _m4_net(monkeypatch, err)
    core.set_setting("DRIFT_KNOWN", "{}"); core.set_setting("DRIFT_ON", "TRUE")      # the shipped drift book (conftest's OLD_DRIFT turns it off for older tests)
    assert M.ask_batch("auditor", "s", "p", want_json=False, force=True, episode="EPM4B") == "DIRECT" and len(direct) == 1
    said = [l for l in lines if l.startswith("batch path not used for auditor")]; assert len(said) == 1 and "temperature is not supported" in said[0], lines
    assert "temperature" in sent[0] and "claude-test-1" in M._NO_SAMPLING and "sampling|claude-test-1" in core.S("DRIFT_KNOWN")      # learned once
    M.ask_batch("auditor", "s", "p", want_json=False, force=True, episode="EPM4C"); assert "temperature" not in sent[1], sent      # the next batch goes without it


def test_a_batch_that_never_ends_is_booked_at_its_most_and_never_bought_directly(monkeypatch):
    """Audit c, the "open" case, through the timeout branch: the wait is over and the batch does not end after its cancel. It is cancelled once and looked at
    BATCH_CLOSE_LOOKS times (the helper never runs twice); 24 Dec 2026: no direct call is made (it was the same order paid twice) - ONE row, basis
    batch_unread, books the most the batch can cost, and BatchOpen says that the next run reads it."""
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
    with pytest.raises(M.BatchOpen): M.ask_batch("brief", "s", "p", want_json=False, force=True, episode="EPAFL3O", max_wait_min=-1)      # -1: the wait is already over, so the timeout branch runs at once
    core.flush_costs()
    rows = [r for r in store().rows("Cost_Log") if r["episode_id"] == "EPAFL3O"]
    assert direct == [], direct
    assert seen.count(("post", M.ANTH + "messages/batches/b1/cancel")) == 1 and [k for k, _ in seen].count("get") == M.BATCH_CLOSE_LOOKS, seen      # one cancel, a bounded number of looks, never a second close
    assert len(rows) == 1 and rows[0]["basis"] == "batch_unread", rows                                  # the worst case is on the ledger, once
    room = M._claude_body("sonnet", "s", "p", 6000, 0.8, False, M.effort_for("brief", M.route("brief")[1]))[3]
    assert float(rows[0]["inr"]) == pytest.approx(M.claude_usd("sonnet", {"input_tokens": 0, "output_tokens": room}, "claude-test-1")[0] * core.S("PRICE_BATCH_DISCOUNT", float) * core.S("USD_INR", float), abs=0.05), rows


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
