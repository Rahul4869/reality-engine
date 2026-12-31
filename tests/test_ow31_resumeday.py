"""The day of his Resume (the desk's answer of 23 Dec 2026 to row 19): the daily job was cut at its 60 minutes. The bank's rows go to the Sheet in one write, and the job waits at most
BATCH_JOB_WAIT_MIN minutes in all for half-price answers; what would wait longer is started by the next daily job. Offline: the clock and the wire are the test's own."""
import json

import pytest

from whatifs import cli, core, governor as G, models as M, premise as PR
from tests.test_sheet_reads import _google, _stub

BANK = [{"premise": p, "headline": "", "family": "", "ptype": "body"} for p in ("What if rain fell upwards tonight?", "What if your shadow could speak?", "What if glass turned to sand?", "What if every dog vanished?",
        "What if gravity doubled at noon?", "What if the Moon came home?", "What if nobody slept again?")]


@pytest.fixture(autouse=True)
def _day(monkeypatch): monkeypatch.setitem(core.JOB, "name", "learn"); monkeypatch.setitem(M.WAITED, "s", 0.0)


# ---- ONE WRITE ----------------------------------------------------------------------------------------------------------------------------------------
def test_many_rows_of_the_sheet_are_changed_in_one_request(monkeypatch):
    sheet = {"Premises": [["premise_id", "premise", "status"], ["A", "a", "FRESH"], ["B", "b", "USED"], ["C", "c", "FRESH"]]}; sh, sent, _s, _c = _stub(monkeypatch, _google(sheet))
    assert sh.update_many("Premises", "premise_id", {"A": {"status": "RETIRED"}, "C": {"status": "RETIRED"}, "Z": {"status": "RETIRED"}}) == 2
    assert [m for m, _u, _k in sent] == ["GET", "POST"] and sent[1][1].endswith("/values:batchUpdate"), sent
    assert sent[1][2]["json"] == {"valueInputOption": "RAW", "data": [{"range": "Premises!C2", "values": [["RETIRED"]]}, {"range": "Premises!C4", "values": [["RETIRED"]]}]}      # only the changed cells: no other word is written back
    assert sh.update_many("Premises", "premise_id", {"Z": {"status": "x"}}) == 0 and len(sent) == 3                                                                           # nothing to change: nothing is written


def test_the_new_bank_retires_the_old_one_in_one_write(monkeypatch):
    st = core.store(); st.replace("Premises", [{"premise_id": f"P{i}", "premise": f"an old one {i}", "status": "USED" if i == 3 else "FRESH"} for i in range(40)])
    n = []; monkeypatch.setattr(type(st), "update", lambda *a, **k: n.append(a)); monkeypatch.setattr(M, "ask_batch", lambda *a, **k: {"premises": BANK}); core.set_setting("PREMISE_BANK_MONTH", "")
    n.clear(); assert PR.regenerate_bank(force=True) == 7; rows = {r["premise_id"]: r["status"] for r in st.rows("Premises")}
    assert not [a for a in n if a[1] == "Premises"] and rows["P3"] == "USED" and list(rows.values()).count("RETIRED") == 39 and list(rows.values()).count("FRESH") == 7, rows


# ---- THE WAIT MOVES TO THE NEXT JOB -------------------------------------------------------------------------------------------------------------------
class _Rsp:
    def __init__(self, js=None, text=""): self.status_code, self._js, self.text = 200, js, text
    def json(self): return self._js


def _wire(monkeypatch, takes_s):
    """Anthropic's batch door: a batch is done `takes_s` seconds after it was sent; the clock moves only when the code sleeps."""
    clock, sent, direct, box = [1000.0], [], [], {}
    msg = {"content": [{"type": "text", "text": "half price"}], "stop_reason": "end_turn", "usage": {"input_tokens": 10, "output_tokens": 5}}
    class Net:
        def post(self, url, headers=None, json=None, timeout=None):
            if url.endswith("messages/batches"): sent.append(url); box["at"] = clock[0]
            return _Rsp({"id": f"b{len(sent)}"})      # each order its own number, as the seller gives it: the tab Text_Batches knows an order by it
        def get(self, url, headers=None, timeout=None):
            if "messages/batches/" in url: return _Rsp({"processing_status": "ended" if clock[0] - box["at"] >= takes_s else "in_progress", "results_url": "https://results.example/out"})
            return _Rsp(text=json.dumps({"result": {"type": "succeeded", "message": msg}}))
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "requests", Net()); monkeypatch.setattr(M.time, "sleep", lambda s: clock.__setitem__(0, clock[0] + s)); monkeypatch.setattr(M.time, "time", lambda: clock[0])
    monkeypatch.setattr(M, "env", lambda k, *a, **kw: "test-key"); monkeypatch.setattr(M, "model", lambda role, *a, **k: "claude-test-1")
    for k, v in (("claude_allowed", True), ("monthly_cap_reached", False), ("opus_allowed", True)): monkeypatch.setattr(G, k, lambda *a, v=v, **kw: v)
    monkeypatch.setattr(M, "ask", lambda *a, **k: direct.append(clock[0]) or "full price"); return clock, sent, direct


def _call(): return M.ask_batch("brief", "s", "p", want_json=False, force=True, episode="EPOW31")


def test_the_daily_job_waits_no_longer_than_its_minutes_in_all(monkeypatch, setting):
    setting("BATCH_JOB_WAIT_MIN", "12"); clock, sent, direct = _wire(monkeypatch, 170); t0 = clock[0]; got = [_call() for _ in range(10)]
    assert got[:3] == ["half price"] * 3 and got[-1] == "full price" and clock[0] - t0 <= 12 * 60 + M.BATCH_CLOSE_LOOKS * M.BATCH_CLOSE_GAP_S and len(sent) + len(direct) == 10, (got, clock[0] - t0)      # ten answers waited 28 minutes on 26 Dec
    assert M.wait_over("the Review Board")


def test_another_job_and_the_cell_at_0_wait_as_before(monkeypatch, setting):
    clock, sent, direct = _wire(monkeypatch, 170); monkeypatch.setitem(core.JOB, "name", "preprod"); assert [_call() for _ in range(10)] == ["half price"] * 10 and not M.wait_over("x")
    monkeypatch.setitem(core.JOB, "name", "learn"); setting("BATCH_JOB_WAIT_MIN", "0"); assert _call() == "half price" and not M.wait_over("x")


def test_what_would_wait_is_started_by_the_next_daily_job(monkeypatch, setting):
    from whatifs.org import board as BRD, council as COUNCIL, rnd as RND, runner as ORG
    from whatifs import manage as MG, observatory as OBS
    ran = []; monkeypatch.setattr(ORG, "run", lambda d, w, *a, **k: ran.append((d, w))); monkeypatch.setattr(ORG, "work", lambda *a, **k: None); monkeypatch.setattr(BRD, "due", lambda *a, **k: True); monkeypatch.setattr(MG, "paused", lambda *a: False)
    monkeypatch.setattr(COUNCIL, "on", lambda: True); monkeypatch.setattr(COUNCIL, "due", lambda *a, **k: True); monkeypatch.setattr(COUNCIL, "take_up", lambda *a, **k: ran.append("taken up")); monkeypatch.setattr(COUNCIL, "urgency", lambda *a: "P1")
    monkeypatch.setattr(RND, "deep_due", lambda *a: False); monkeypatch.setattr(OBS, "due", lambda *a: False)
    asked = []; monkeypatch.setattr(M, "ask_batch", lambda *a, **k: asked.append(1) or {"premises": BANK}); setting("PREMISE_BANK_MONTH", ""); setting("BATCH_JOB_WAIT_MIN", "12")
    M.WAITED["s"] = 12 * 60.0; cli.research_round(); assert cli.council_round() is False and PR.regenerate_bank() == 0 and ran == [] and asked == [] and PR.bank_due()                         # nothing asked, nothing paid, still due
    M.WAITED["s"] = 5 * 60.0; assert cli.council_round() is False and ran == []                                     # 7 minutes left: a session is three waits, it does not begin what it cannot end
    M.WAITED["s"] = 0.0; cli.research_round(); assert cli.council_round() is True and PR.regenerate_bank() == 7 and ran == [("D3", "assess"), "taken up", ("C", "session")]                 # the next job
