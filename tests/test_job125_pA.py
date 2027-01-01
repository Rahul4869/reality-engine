"""Job 125 (pA): (2) a month's limit that cannot be read never lets the cap stand higher than the last limit read this month (none read: the lower of
BUDGET_CEILING_INR and the cap cells' most); (4) a Cost_Log row that cannot be dated counts in the month it was first seen, at its highest price, never
in a later one - an unreadable one shuts that month only. Offline, WI_FAKE=1; every figure invented."""
import datetime as dt
import pytest
from whatifs import core, governor as G

DEC = dt.datetime(2026, 12, 20, 9, 0, tzinfo=dt.timezone.utc)
JAN = dt.datetime(2027, 1, 5, 9, 0, tzinfo=dt.timezone.utc)


def _at(monkeypatch, when):
    monkeypatch.setattr(core, "now_utc", lambda: when); monkeypatch.setattr(G, "now_utc", lambda: when)
    core._base["v"] = None


def _new_process():
    """What a new job knows: only the Sheet (the memory of the last process is gone)."""
    getattr(core, "_seen_memo", {}).update(store=None, undated={}, limits={}); core._base["v"] = None; core._settings_cache = None


def _cells(setting):
    setting("BUDGET_CEILING_INR", "7000"); setting("BUDGET_ALL_IN_INR", "6500"); setting("GITHUB_MONTH_MOST_INR", "125")      # the cap cells' most: 6375


def _broken(*a, **k): raise RuntimeError("made-up read failure")


# ---------------------------------------------------------------- point 2: the all-in limit
def test_an_unread_allin_limit_keeps_the_last_one_read_this_month(monkeypatch, setting):
    from whatifs import allin as AI
    _cells(setting); _at(monkeypatch, JAN)
    monkeypatch.setattr(AI, "limit", lambda mk, ov: 5000.0)
    assert G._allin_clamp(9000.0, None) == 5000.0
    monkeypatch.setattr(AI, "limit", _broken)
    assert G._allin_clamp(9000.0, None) == 5000.0          # was 9000: the cap as computed
    _new_process()
    assert G._allin_clamp(9000.0, None) == 5000.0          # the state row keeps it for the next job
    assert G._allin_clamp(3000.0, None) == 3000.0          # never higher than the cap itself


def test_an_allin_limit_never_read_this_month_is_the_lower_of_the_ceiling_and_the_cells(monkeypatch, setting):
    from whatifs import allin as AI
    _cells(setting); _at(monkeypatch, DEC)
    monkeypatch.setattr(AI, "limit", lambda mk, ov: 4000.0)
    assert G._allin_clamp(9000.0, None) == 4000.0          # read in December
    _at(monkeypatch, JAN); monkeypatch.setattr(AI, "limit", _broken)
    assert G._allin_clamp(9000.0, None) == 6375.0          # last month's read does not stand in January
    setting("BUDGET_CEILING_INR", "6000")
    assert G._allin_clamp(9000.0, None) == 6000.0
    assert G._allin_clamp(2000.0, None) == 2000.0


# ---------------------------------------------------------------- point 2: the push's limit
def test_an_unread_push_limit_keeps_the_last_one_read_this_month(monkeypatch, setting):
    from whatifs import push as PU
    _cells(setting); _at(monkeypatch, JAN)
    monkeypatch.setattr(PU, "limit_all_in", lambda *a: 8000.0)
    assert G._push_clamp(9000.0) == 7875.0
    monkeypatch.setattr(PU, "limit_all_in", _broken)
    assert G._push_clamp(9000.0) == 7875.0                 # was 9000
    _new_process()
    assert G._push_clamp(9000.0) == 7875.0


def test_a_push_limit_never_read_is_the_lower_of_the_ceiling_and_the_cells(monkeypatch, setting):
    from whatifs import push as PU
    _cells(setting); _at(monkeypatch, JAN)
    monkeypatch.setattr(PU, "limit_all_in", _broken)
    assert G._push_clamp(9000.0) == 6375.0
    assert G._push_clamp(1000.0) == 1000.0


# ---------------------------------------------------------------- point 4: a row that cannot be dated
def _row(ts, inr, cid, usd=""):
    return {"ts": ts, "episode_id": "EP-MADE-UP", "item": "made_up_item", "provider": "fal", "inr": inr, "cid": cid, "usd": usd}


def test_an_undated_row_counts_in_the_month_first_seen_at_its_highest_price_and_never_later(monkeypatch):
    core.store().append("Cost_Log", [_row("2026-12-02T10:00:00Z", "50", "d1"), _row("no date here", "100", "u1", usd="1")])
    _at(monkeypatch, DEC)
    assert core.month_spend() == pytest.approx(50 + 117)   # its highest price: its own dollar at Rs 117 is more than the Rs 100 typed
    _at(monkeypatch, JAN); core.refresh_spend()
    assert core.month_spend() == 0                         # was Rs 100 again in January (and in every month after)
    _new_process(); _at(monkeypatch, JAN)
    assert core.month_spend() == 0


def test_an_undated_unreadable_row_shuts_the_month_first_seen_only(monkeypatch):
    core.store().append("Cost_Log", [_row("", "a lot", "u2")])
    _at(monkeypatch, DEC)
    assert core.unread_costs() == 1 and G.costs_unread()
    _at(monkeypatch, JAN); core.refresh_spend()
    assert core.unread_costs() == 0 and not G.costs_unread()      # was shut in January and every month after
    _new_process(); _at(monkeypatch, JAN)
    assert core.unread_costs() == 0


def test_an_undated_row_first_seen_now_still_counts_now(monkeypatch):
    core.store().append("Cost_Log", [_row("", "a lot", "u3"), _row("??", "40", "u4")])
    _at(monkeypatch, JAN)
    assert core.unread_costs() == 1 and core.month_spend() == pytest.approx(40)
    _new_process(); _at(monkeypatch, JAN)
    assert core.unread_costs() == 1 and core.month_spend() == pytest.approx(40)


def test_a_dated_unreadable_row_still_shuts_its_own_month(monkeypatch):
    core.store().append("Cost_Log", [_row("2027-01-03T08:00:00Z", "a lot", "x1")])
    _at(monkeypatch, JAN)
    assert core.unread_costs() == 1


def test_the_owner_is_not_told_nothing_is_bought_for_an_undated_row_of_an_earlier_month(monkeypatch):
    from whatifs import unwatched as U
    told = []; monkeypatch.setattr(U, "_say_once", lambda text, key, *a, **k: told.append(key))
    core.store().append("Cost_Log", [_row("", "a lot", "u5"), _row("", "30", "u6")])
    _at(monkeypatch, DEC); U._mend_unread({}, DEC)
    assert any(k.startswith("cost_unread|") for k in told) and any(k.startswith("cost_day|") for k in told)
    told.clear(); _new_process(); _at(monkeypatch, JAN); U._mend_unread({}, JAN)
    assert told == []                                      # was: "nothing is bought until a number stands there" in every month after
