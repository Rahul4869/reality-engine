from whatifs import core
def _go(flush):
    b = core.lifetime_spend_usd("google"); core.cost("gemini_pro", "google", 1, 0.40, "E1")
    cid = core.COST_LAST.cid
    if flush: core.flush_costs()
    assert core.cost_restate(cid, 0.05); pass


    assert abs(core.lifetime_spend_usd("google") - b - 0.05) < 1e-6
def test_at_once_unwritten(): _go(False)
def test_at_once_written(): _go(True)
