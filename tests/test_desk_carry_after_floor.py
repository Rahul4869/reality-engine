"""Help desk 3 ruling 6.2 (19 Dec 2026): after his one tap the 1 Jan carry (governor.rollover_month) takes only what the month's own plan leaves
free - the planned Shorts and long videos come first; before the tap the carry is as it was. Fake mode, no keys."""
from whatifs import core, governor as G
from tests.test_m_allin_tap import his, _card, _tap, _at   # noqa: F401  (the tap test's own fixture and helpers)

REAL_FUND = G.breakout_fund_inr

def _roll(his, monkeypatch, unspent=4000, free=None, boom=False, tap=True):
    monkeypatch.setattr(G, "breakout_fund_inr", REAL_FUND); core.set_setting("BREAKOUT_FUND_ON", "TRUE")      # the fund ships off since 26 Dec 2026 (long films first); how it carries while it is on
    if tap: _tap(_card())
    st = core.store(); keep = [r for r in st.rows("Settings") if r["key"] not in ("LAST_MONTH_CAP_INR", "LAST_MONTH_SPEND_INR", "BREAKOUT_FUND_MONTH")]
    st.replace("Settings", keep + [{"key": "LAST_MONTH_CAP_INR", "value": "15203", "note": ""},
                                   {"key": "LAST_MONTH_SPEND_INR", "value": str(15203 - unspent), "note": ""}]); core._settings_cache = None
    _at(his, "2027-01-01 06:00")
    if free is not None: monkeypatch.setattr(G, "plan_parts", lambda: {"left": float(free), "secs": 0.0, "u": 117.0})
    if boom: monkeypatch.setattr(G, "plan_parts", lambda: 1 / 0)
    G.rollover_month(); core._settings_cache = None
    return round(core.S("BREAKOUT_FUND_INR", float) + core.S("QUALITY_FUND_INR", float))

def test_after_the_tap_a_short_month_gets_no_carry(his, monkeypatch):
    assert _roll(his, monkeypatch, free=-500) == 0

def test_after_the_tap_a_month_with_room_keeps_the_whole_carry(his, monkeypatch):
    assert _roll(his, monkeypatch, free=5000) == 1000

def test_after_the_tap_the_carry_is_what_the_plan_leaves(his, monkeypatch):
    assert _roll(his, monkeypatch, free=400) == 400

def test_before_the_tap_the_carry_is_as_it_was(his, monkeypatch):
    assert _roll(his, monkeypatch, free=-500, tap=False) == 1000

def test_an_unread_plan_leaves_no_carry(his, monkeypatch):
    assert _roll(his, monkeypatch, boom=True) == 0
