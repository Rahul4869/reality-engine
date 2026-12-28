"""The real bill (29 Dec 2026): on day 3 the month before's Cost_Log is laid beside the seller's own meter,
the factor real/book is held to 0.6..1.4 in a cell, and the month's plan multiplies that provider's forecast."""
import datetime as dt, importlib, json, sys
import pytest
from whatifs import core
from whatifs.core import S

UTC = dt.timezone.utc


def at(t):
    for m in [m for k, m in sys.modules.items() if k.startswith("whatifs") and hasattr(m, "now_utc")]:
        m.now_utc = lambda t=t: t


def T(y, m, d, h=6): return dt.datetime(y, m, d, h, tzinfo=UTC)


def pay(month, provider, inr, usd=None):
    core.store().append("Cost_Log", [{"ts": f"{month}-18T00:00:00Z", "episode_id": "EP1", "item": "llm", "provider": provider,
                                      "inr": inr, "usd": "" if usd is None else usd, "basis": "measured"}])


def test_day_three_lays_the_books_beside_fals_meter_and_keeps_the_clamped_factor(setting, monkeypatch):
    from whatifs import realbill as RB, scout as SC
    setting("USD_INR", "100")
    pay("2027-01", "fal", 1000, 10.0)
    pay("2027-01", "anthropic", 500, 5.0)
    bal = {"v": 100.0}
    monkeypatch.setattr(SC, "fal_balance", lambda: bal["v"])
    at(T(2027, 1, 1)); RC = importlib.reload(RB); RC.run(T(2027, 1, 1))
    bal["v"] = 86.0
    at(T(2027, 1, 31)); RC.run(T(2027, 1, 31))
    # day 2: nothing is decided yet
    bal["v"] = 85.0
    at(T(2027, 2, 2)); RC.run(T(2027, 2, 2))
    assert S("REALBILL_FACTOR_FAL", float) == 1.0
    # day 3: real spend = 100 - 86 = 14 USD, book = 10 USD -> 1.4
    at(T(2027, 2, 3)); RC.run(T(2027, 2, 3))
    assert S("REALBILL_FACTOR_FAL", float) == pytest.approx(1.4)
    assert S("REALBILL_FACTOR_ANTHROPIC", float) == 1.0      # no readable meter: factor 1 plus a line
    assert RC.factor("fal") == pytest.approx(1.4)
    last = json.loads(S("REALBILL_LAST"))
    assert last["month"] == "2027-01" and last["providers"]["fal"]["book_usd"] == pytest.approx(10.0)
    assert not [r for r in core.store().rows("Owner_Actions") if "meter" in str(r.get("text"))]      # no meter is a log line, no card
    # Reload and the next day: the same month is not run twice.
    bal["v"] = 10.0
    at(T(2027, 2, 4)); RC = importlib.reload(RB); RC.run(T(2027, 2, 4))
    assert S("REALBILL_FACTOR_FAL", float) == pytest.approx(1.4)


def test_the_factor_moves_the_months_plan_on_the_live_road_and_nothing_at_one(setting):
    from whatifs import governor as G
    for k, v in (("STORY_ON", "TRUE"), ("COMIC_ON", "TRUE"), ("SCENE_ON", "TRUE"), ("STORY_3D_ON", "FALSE")): setting(k, v)
    assert G.long_first() and G.short_redrawn()
    base = G.plan_parts()
    setting("REALBILL_FACTOR_FAL", "1.4")
    up = G.plan_parts()
    assert up["long_other"] > base["long_other"] and up["left"] < base["left"]      # the long film's voices are fal's
    assert up["room"] == base["room"] and up["n_long"] == base["n_long"]
    setting("REALBILL_FACTOR_FAL", "1")
    assert G.plan_parts() == base


def test_the_sellers_come_from_the_cost_rows_own_column(setting):
    from whatifs import realbill as RB
    setting("REALBILL_FACTOR_FAL", "1.4")
    assert RB.scale(10.0, {"item": "gemini_tts", "stage": "tts"}) == 10.0      # Google's voice is not fal's
    assert RB.scale(10.0, {"item": "image", "stage": "visuals"}) == pytest.approx(14.0)
    setting("REALBILL_LAST", json.dumps({"items": {"image": {"google": 1.0}}}))
    assert RB.scale(10.0, {"item": "image", "stage": "visuals"}) == 10.0      # the rows say Google billed it


def test_a_top_up_never_makes_the_forecast_cheaper_and_the_card_says_what_differs(setting, monkeypatch):
    from whatifs import realbill as RB, scout as SC
    setting("USD_INR", "100")
    pay("2027-01", "fal", 1000, 10.0)
    bal = {"v": 100.0}
    monkeypatch.setattr(SC, "fal_balance", lambda: bal["v"])
    for d, v in ((1, 100.0), (15, 140.0), (31, 137.0)):
        bal["v"] = v; at(T(2027, 1, d)); RB.run(T(2027, 1, d))
    at(T(2027, 2, 3)); RB.run(T(2027, 2, 3))
    assert S("REALBILL_FACTOR_FAL", float) == 1.0
    assert not [r for r in core.store().rows("Owner_Actions") if "real bill" in str(r.get("text"))]
    pay("2027-03", "fal", 1000, 10.0)
    for d, v in ((1, 100.0), (15, 90.0), (31, 80.0)):
        bal["v"] = v; at(T(2027, 3, d)); RB.run(T(2027, 3, d))
    at(T(2027, 4, 3)); RB.run(T(2027, 4, 3))
    cards = [r["text"] for r in core.store().rows("Owner_Actions") if "real bill of 2027-03" in str(r.get("text"))]
    assert len(cards) == 1 and "booked 10 USD" in cards[0] and "billed 20 USD" in cards[0] and "pays for about" in cards[0], cards


def test_a_month_without_whole_meter_readings_keeps_the_factor_at_one(setting, monkeypatch):
    from whatifs import realbill as RB
    setting("USD_INR", "100")
    bal = {"v": 100.0}
    from whatifs import scout as SC
    monkeypatch.setattr(SC, "fal_balance", lambda: bal["v"])
    import datetime as dt
    def at(t):
        for m in [m for k, m in sys.modules.items() if k.startswith("whatifs") and hasattr(m, "now_utc")]:
            m.now_utc = lambda t=t: t
    at(dt.datetime(2027, 1, 1, 6, tzinfo=dt.timezone.utc))
    import importlib
    RC = importlib.reload(RB); RC.run(dt.datetime(2027, 1, 1, 6, tzinfo=dt.timezone.utc))
    bal["v"] = 90.0
    at(dt.datetime(2027, 1, 2, 6, tzinfo=dt.timezone.utc))
    RC.run(dt.datetime(2027, 1, 2, 6, tzinfo=dt.timezone.utc))
    # one reading only: the month is not whole, so the factor stays 1
    at(dt.datetime(2027, 1, 3, 6, tzinfo=dt.timezone.utc))
    RC.run(dt.datetime(2027, 1, 3, 6, tzinfo=dt.timezone.utc))
    assert S("REALBILL_FACTOR_FAL", float) == 1.0
