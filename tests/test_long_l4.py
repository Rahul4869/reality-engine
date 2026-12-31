"""LONG L4 (COMPANY_AUDIT_L G1, B4): the batch wait of pre-production is bounded by the job's own guard (models.PREPROD["deadline"]), with room for
the close - never by the batch's own wait alone. A virtual clock; no keys, no network, no sleeping."""
import os, yaml
from whatifs import core, models as M, governor as G


class _Rsp:
    def __init__(self, js=None, text=""): self.status_code, self._js, self.text = 200, js, text
    def json(self): return self._js


def _batch(monkeypatch, deadline_after_s, wait_min=30):
    clk = [1_000_000.0]; seen = []
    class Net:
        def post(self, url, headers=None, json=None, timeout=None):
            seen.append(("post", url, clk[0])); return _Rsp({"id": "b1"})
        def get(self, url, headers=None, timeout=None):
            seen.append(("get", url, clk[0])); shut = next((t for k, u, t in seen if k == "post" and u.endswith("/cancel")), None)
            if url == "res": return _Rsp(text='{"result": {"type": "canceled"}}')
            return _Rsp({"processing_status": "ended", "results_url": "res"} if shut and clk[0] >= shut + (M.BATCH_CLOSE_LOOKS - 1) * M.BATCH_CLOSE_GAP_S else {"processing_status": "in_progress"})      # 24 Dec 2026: only a batch that has ended without an answer is bought again (models.BatchOpen): here at the last look
    monkeypatch.setattr(M.time, "time", lambda: clk[0]); monkeypatch.setattr(M.time, "sleep", lambda s: clk.__setitem__(0, clk[0] + s))
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "requests", Net())
    monkeypatch.setattr(M, "env", lambda k, *a, **kw: "test-key"); monkeypatch.setattr(M, "model", lambda role, *a, **k: "claude-test-1")
    monkeypatch.setattr(G, "claude_allowed", lambda *a, **k: True); monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False); monkeypatch.setattr(G, "opus_allowed", lambda *a, **k: True)
    monkeypatch.setattr(M, "ask", lambda *a, **k: (M._note_call("claude", "sonnet", "claude-test-1", 0.0), "DIRECT")[1])
    monkeypatch.setitem(M.PREPROD, "on", deadline_after_s is not None); monkeypatch.setitem(M.PREPROD, "deadline", clk[0] + (deadline_after_s or 0))
    t0 = clk[0]; out = M.ask_batch("brief", "s", "p", want_json=False, force=True, episode="EPLONGL4", max_wait_min=wait_min)
    cancel = next(t for k, u, t in seen if k == "post" and u.endswith("/cancel"))
    return out, cancel - t0, clk[0] - t0


def test_the_batch_wait_ends_before_the_jobs_guard_with_room_for_the_close(monkeypatch):
    out, cancel_s, done_s = _batch(monkeypatch, deadline_after_s=300)                      # the guard 5 minutes away, the batch's own wait 30 minutes
    room = M.BATCH_CLOSE_LOOKS * M.BATCH_CLOSE_GAP_S
    assert out == "DIRECT" and cancel_s <= 300 - room, (cancel_s, room)                    # closed in time for its bounded close
    assert done_s <= 300 + 1, done_s                                                       # and the call is over by the guard


def test_without_the_guard_the_wait_is_the_batchs_own(monkeypatch):
    out, cancel_s, _ = _batch(monkeypatch, deadline_after_s=None, wait_min=30)            # another job (no pre-production): as before
    assert out == "DIRECT" and 30 * 60 <= cancel_s < 30 * 60 + 61, cancel_s


def test_the_guard_leaves_the_close_and_the_direct_call_inside_the_workflows_limit():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    job = yaml.safe_load(open(os.path.join(root, ".github", "workflows", "preprod.yml"), encoding="utf-8"))["jobs"]["preprod"]
    guard_min = core.S("PREPROD_JOB_MAX_HOURS", float) * 60 - 15                           # preprod.run: the deadline is 15 minutes before the cell's hours
    assert guard_min + 15 <= job["timeout-minutes"], (guard_min, job["timeout-minutes"])   # after the guard: the direct call and the save, before GitHub ends the job
