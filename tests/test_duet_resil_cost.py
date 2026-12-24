"""JOB 19 item 6 (job 15 F9): A COST ROW IS NEVER WRITTEN TWICE. Every Cost_Log row carries its own id (cid); a write that failed may still have
been applied (its answer lost), so its rows are looked up before they are written again - the books never show one purchase twice, and a row is
never lost. The red case of job 15 is tests/test_duet_outage_messages.py. Fake mode (the local store)."""
import requests
from whatifs import core


def _mine(ep): return [r for r in core._store.rows("Cost_Log") if r.get("episode_id") == ep]


def test_every_row_has_its_own_id():
    core.cost("image", "fal", 1, 0.003, "EPCID1"); core.cost("image", "fal", 1, 0.003, "EPCID1"); core.flush_costs()
    ids = [r["cid"] for r in _mine("EPCID1")]
    assert len(ids) == 2 and all(ids) and len(set(ids)) == 2 and "cid" in core.TABS["Cost_Log"]


def test_a_lost_answer_whose_look_fails_too_is_written_once_later(monkeypatch):
    """The append is applied but its answer lost; the next flush cannot read Cost_Log either: the rows wait (never written blind), then the look
    works and finds them - one row in the books."""
    st = core._store; real_a, real_r = st.append, st.rows; state = {"lose": True, "blind": True}
    def append(tab, rows):
        out = real_a(tab, rows)
        if tab == "Cost_Log" and state["lose"]: state["lose"] = False; raise requests.exceptions.ReadTimeout("lost after the write")
        return out
    def rows(tab):
        if tab == "Cost_Log" and state["blind"]: state["blind"] = False; raise requests.exceptions.ConnectionError("the look failed")
        return real_r(tab)
    core.cost("hero_clip", "fal", 5, 0.005, "EPCID2")    # under a rupee, so it waits (24 Dec 2026: a dearer one is written at once); bought first: the month's spend is read here, before the store goes wrong
    monkeypatch.setattr(st, "append", append); monkeypatch.setattr(st, "rows", rows)
    core.flush_costs()
    core.flush_costs()                                   # the look fails: nothing written, the row waits
    assert core._cost_buf and len(_mine("EPCID2")) == 1
    core.flush_costs()                                   # the look works: the row is there already - not written again
    assert not core._cost_buf and len(_mine("EPCID2")) == 1


def test_a_refused_write_is_written_once_when_the_sheet_is_back(monkeypatch):
    st = core._store; real = st.append; state = {"down": True}
    def append(tab, rows):
        if tab == "Cost_Log" and state["down"]: raise RuntimeError("Sheets 503")
        return real(tab, rows)
    monkeypatch.setattr(st, "append", append)
    core.cost("image", "fal", 1, 0.003, "EPCID3"); core.flush_costs()
    state["down"] = False; core.flush_costs(); core.flush_costs()
    assert len(_mine("EPCID3")) == 1 and not core._cost_buf
