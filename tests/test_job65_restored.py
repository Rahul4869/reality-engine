"""JOB 65 part 4 - AFTER A RESTORED SHEET the count of the month's money holds what was spent since the copy was made: it is read back from the record
kept beside the Sheet (unwatched.keep_spend and check_spend). A practice life: a job a day, each paying; on the fourth day a copy of three days ago is
put back; the next job's sum is right before its first paid call, every lost row comes back once under its own film, and nothing is counted twice."""
import sys
import pytest
from tests.test_b_years_24dec import DAY, H, T0, _at, _cards
from tests.test_v12_drift import _FakeKV
from whatifs import cli, core, dash as D, governor as G, manage as MG


def test_a_copy_of_three_days_ago_loses_no_rupee_before_the_next_paid_call(monkeypatch, tmp_path, setting):
    setting("BUDGET_FLOOR_INR", "2000"); setting("BUDGET_CEILING_INR", "2000")
    kv = _FakeKV({"alarms": []}); monkeypatch.setattr(D, "_kv", lambda: kv); monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "out.txt"))
    seen = []
    def job(at, ep, inr):
        with core._clock: core._cost_buf.clear(); core._session.clear()
        core._base["v"] = None; core._settings_cache = None
        def tick():
            seen.append((round(core.month_spend(), 2), round(G.remaining_inr(), 2)))      # what the door sees right before this job's first paid call
            if inr: core.cost("clip", "fal", 1, inr / core.S("USD_INR", float), ep)
            return {"action": "none"}
        monkeypatch.setattr(MG, "tick", tick); monkeypatch.setattr(sys, "argv", ["cli", "tick"])
        with _at(at): cli.main()
        return seen[-1]
    import json
    job(T0, "SH1", 100); copy = json.dumps(core.store().d)                              # the copy of day 0, after its job
    for d, ep, inr in ((1, "SH2", 200), (2, "SH3", 300), (3, "SH4", 400)): job(T0 + d * DAY, ep, inr)
    core.store().d = json.loads(copy); core.store().save(); core._settings_cache = None  # day 3 evening: the copy of three days ago is put back
    spent, left = job(T0 + 3 * DAY + 6 * H, "SH5", 50)
    assert spent == pytest.approx(1000, abs=1), "the rows of three days were lost with the old copy"
    assert left == pytest.approx(G.cap_inr() - 1000, abs=2)
    back = [r for r in core.store().rows("Cost_Log") if r.get("basis") == "restored"]
    assert sorted((r["episode_id"], round(float(r["inr"]))) for r in back) == [("SH2", 200), ("SH3", 300), ("SH4", 400)], "each under its own film: its film's own count sees it"
    assert job(T0 + 4 * DAY, "SH6", 0)[0] == pytest.approx(1050, abs=1) and len([r for r in core.store().rows("Cost_Log") if r.get("basis") == "restored"]) == 3      # counted once
    assert not _cards("advice")
