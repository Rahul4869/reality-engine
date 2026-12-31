"""24 Dec 2026: what two branches of update 2 mean only together. Offline: no key, no network, no money."""
import sys
import pytest
from whatifs import cli, core, manage as MG, unwatched as UNW

@pytest.mark.parametrize("how", ["to its end", "left early", "crashed"])
def test_every_way_out_of_a_job_keeps_what_it_paid_outside_the_sheet(monkeypatch, setting, how):
    """The Short's job prints its result and returns in the middle: the one that pays the most would have kept nothing."""
    kept = []; monkeypatch.setattr(UNW, "keep_spend", lambda cmd, now=None: kept.append((cmd, len(core.store().rows("Cost_Log")))) or True); setting("PAUSED", "FALSE")
    def tick(*a, **k):
        core.cost("clip", "fal", 1, 0.2)
        if how == "crashed": raise RuntimeError("the line broke")
        return {"action": "none"}
    monkeypatch.setattr(MG, "tick", tick)
    if how == "left early":
        core.cost("clip", "fal", 1, 0.2); monkeypatch.setattr(sys, "argv", ["cli", "remix", "SH1; rm"]); cli.main(); assert kept == [("remix", 1)]
    else:
        monkeypatch.setattr(sys, "argv", ["cli", "tick"])
        if how == "crashed":
            with pytest.raises(RuntimeError): cli.main()
        else: cli.main()
        assert kept and kept[-1] == ("tick", 1)
