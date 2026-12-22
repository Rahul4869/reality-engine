"""REST W2 (the desk's ruling, 13 Dec 2026): his tap on a mode wins - the automatic growth switch never moves a mode he tapped; his tap on Growth hands it back. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
from whatifs import core, governor as G, preview as PV, publish as PUB, dash as DS


def _revenue():
    last = (core.now_utc().replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
    core.store().append("Revenue_Log", [{"month": last, "inr_received": "10000"}])


def test_a_tap_on_standard_holds_when_revenue_arrives(monkeypatch, setting):
    setting("GROWTH_BY_INCOME_ON", "TRUE")      # YEARS F1 (a pin moved by design): the older rule stands behind this cell
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    _revenue()
    assert core.S("GROWTH_AUTO_ON", bool) and G.budget_mode() == "growth"                     # no tap: growth by itself, as before
    assert DS.route("MODE|standard")[0] and G.budget_mode() == "standard"                     # his tap wins
    assert PV.decide("MODE RUNWAY") == "runway" and G.budget_mode() == "runway"
    assert PV.decide("MODE STANDARD") == "standard" and G.budget_mode() == "standard"


def test_a_tap_on_growth_hands_the_mode_back_to_the_revenue(monkeypatch, setting):
    setting("GROWTH_BY_INCOME_ON", "TRUE")      # YEARS F1 (a pin moved by design)
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    PV.decide("MODE STANDARD"); _revenue(); assert G.budget_mode() == "standard"
    ok, note = DS.route("MODE|growth")
    assert ok and G.budget_mode() == "growth" and "by itself" in note, note
    m = {x["id"]: x["text"] for x in DS._modes()}
    assert "until you tap another" in m["standard"] and "A tap here" in m["growth"], m
