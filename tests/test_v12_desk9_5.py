"""v12 B9 step 5 - THE TWO DASHBOARD SWITCHES ANSWER AGAIN (DESIGN_B9 step 5, 3.L.1; issue 102): the entries the comment had swallowed are entries,
a tap sets the cell, and the page's demo shows the real monthly cap. No clock, no randomness."""
import re
import pytest
from whatifs import core, dash as DS, governor as G

@pytest.fixture(autouse=True)
def _clock_on(fresh_store, setting):
    setting("DESK_CLOCK_ON", "TRUE"); setting("STRATEGY_ON", "TRUE"); setting("TWO_SCREENS_ON", "TRUE")

def test_the_two_switches_are_entries_again():
    for key, cell in (("localizations", "LOCALIZATIONS_ON"), ("affiliate_block", "AFFILIATE_ON")):
        assert DS.SETTINGS_MAP.get(key) == (cell, "bool") and cell in core.DEFAULTS, key

def test_a_tap_on_localizations_sets_the_cell(setting):
    setting("LOCALIZATIONS_ON", "FALSE")
    out = DS.route("SET|localizations|on")      # the verb as dash.route splits it (dash.py 383: on "|")
    assert out[0] is True and "not allowed" not in str(out[1]) and core.S("LOCALIZATIONS_ON") == "TRUE", out

def test_the_demo_cap_is_the_cells_default():
    html = open("mission_control/mission_control.html", encoding="utf-8").read()
    m = re.search(r"month_spend: \d+, cap: (\d+),", html)
    assert m and int(m.group(1)) == round(G.cap_inr()) == int(float(core.DEFAULTS["BUDGET_CEILING_INR"][0])), (m and m.group(1), G.cap_inr())

def test_every_entry_of_the_map_names_a_real_cell():
    """every switch of the page names a cell of core.DEFAULTS, except the entries dash.LATER names, whose cell arrives with a later release (RULINGS_U3b 1)"""
    assert DS.LATER == () and set(DS.LATER) <= set(DS.SETTINGS_MAP)      # a new name in LATER is a new ruling, never a typist's way out; JOB 4 (c): native_test_reminder left it the day its cell came
    for key, pair in DS.SETTINGS_MAP.items():
        assert isinstance(pair, tuple) and len(pair) == 2 and all(isinstance(x, str) and x for x in pair), key
        assert (pair[0] in core.DEFAULTS) != (key in DS.LATER), key      # a real cell, or marked later: never both, never neither

def test_a_later_switch_says_so_and_writes_no_cell(monkeypatch):
    """LATER's own test (RULINGS_U3b 1): a tap on a switch whose cell is not built yet is told so and writes nothing. JOB 4 (c): the cell of
    native_test_reminder came, so it left the list - the rule is proven on it as it stood, and its tap now writes its cell."""
    monkeypatch.setattr(DS, "LATER", ("native_test_reminder",))
    out = DS.route("SET|native_test_reminder|on")
    assert out == (False, "that switch arrives with a later release"), out
    assert not [r for r in core.store().rows("Settings") if r.get("key") == "NATIVE_TEST_REMINDER_ON"]
    monkeypatch.setattr(DS, "LATER", ())
    out = DS.route("SET|native_test_reminder|off"); assert out[0] is True and core.S("NATIVE_TEST_REMINDER_ON", bool) is False, out
