"""MENDS 22 Dec 2026, point 6 (his standing order 811; recheck 9): THE CLAUDE CREDIT IS USED until its line ends on 10 January 2027. CREDIT_AHEAD_ON
ships TRUE: the month's plan - and a form-D Short's share of the clips - counts what the open line will still pay of the writing, less the USD 40 he
keeps for other use. No cap, no reserve and no stop reads it, and it is gone by itself on the day the line ends or is used up. His Sheet of 18 Dec."""
import json
import pytest
from whatifs import core, governor as G, manage as MG, shorts2 as SH, allin as AI
from whatifs.org import finance as FIN
from tests.test_p1_share import month, _real_clock_after      # noqa: F401

USD = 117


@pytest.fixture
def his(month):
    """After his one tap with the push on: December 15,203, January 13,250."""
    for k, v in dict(AI.cells(True)).items(): month.setting(k, v)      # the repository is public: 13,250 a month
    month.setting("MONTH_CAP_OVERRIDES", "2026-12=15203"); month.setting("PUSH_ON", "TRUE"); return month


def _plan(m, on):
    m.setting("CREDIT_AHEAD_ON", "TRUE" if on else "FALSE"); m.fresh(); s = G.split(m.now); sh = G.share_now(m.now)
    return {"fit": s["fit"], "free": s["free_inr"], "clips": sh["clips"], "one": s["short_inr"],
            "stops": (G.cap_inr(), G.production_room_inr(), s["reserve_inr"], G.monthly_cap_reached(), SH._budget_ok(300.0, m.now)[0], SH._budget_ok(99999.0, m.now)[0], G.extras_allowed(50.0)[0], G.own_spend_inr(m.now))}


def test_it_ships_true_and_his_sheet_moves_once(setting):
    assert core.DEFAULTS["CREDIT_AHEAD_ON"][0] == "TRUE"
    setting("CREDIT_AHEAD_ON", "FALSE"); setting("CREDIT_AHEAD_MOVED", "")
    assert MG.creditahead_upgrade(core.store()) == ["CREDIT_AHEAD_ON"] and core.S("CREDIT_AHEAD_ON", bool) is True
    setting("CREDIT_AHEAD_ON", "FALSE"); assert MG.creditahead_upgrade(core.store()) == [] and core.S("CREDIT_AHEAD_ON", bool) is False      # his own FALSE afterwards stays
    assert open(MG.__file__, encoding="utf-8").read().count("try: creditahead_upgrade(st)") == 2                                          # the daily job and setup


@pytest.mark.parametrize("when,made", [("2026-12-26 12:00", 0), ("2026-12-31 12:00", 4), ("2027-01-01 12:00", 0), ("2027-01-05 12:00", 3), ("2027-01-10 12:00", 7)])
def test_no_cap_no_reserve_and_no_stop_moves_and_no_short_leaves_the_plan(his, when, made):
    his.at(when); his.made(made, inr=530)
    off, on = _plan(his, False), _plan(his, True)
    assert on["stops"] == off["stops"], (when, off, on)
    assert on["fit"] == off["fit"] and on["clips"] >= off["clips"] and on["free"] + on["one"] * (on["fit"] - made) >= off["free"] + off["one"] * (off["fit"] - made), (when, off, on)


def test_in_january_the_credit_becomes_clips(his):
    his.at("2027-01-01 12:00"); off, on = _plan(his, False), _plan(his, True)
    a = FIN.ahead(his.now, 1, 18); assert a > 0 and on["clips"] > off["clips"], (a, off, on)
    his.at("2026-12-26 12:00"); assert _plan(his, True)["clips"] == _plan(his, False)["clips"] == 12                                    # December: the most already


def test_it_falls_back_by_itself_when_the_line_ends_or_is_used_up(his):
    his.at("2027-01-11 12:00"); assert _plan(his, True) == _plan(his, False) and FIN.ahead(his.now, 1, 18) == 0.0                       # the day after the line's last
    his.at("2027-01-05 12:00"); his.setting("CREDIT_AHEAD_ON", "TRUE"); assert FIN.ahead(his.now, 1, 15) > 0
    core.store().append("Cost_Log", [{"ts": "2026-12-20T08:00:00Z", "episode_id": "X", "item": "claude", "provider": "anthropic", "units": 1, "inr": (200 - 40) * USD, "basis": "measured"}]); his.fresh()
    assert FIN.lane(his.now) and FIN.ahead(his.now, 1, 15) == 0.0                                                                      # his USD 40 are left: the plan counts nothing on them
    off, on = _plan(his, False), _plan(his, True); assert on == off


def test_the_months_count_never_leans_on_the_credit(his):
    """G3 (23 Dec 2026): the switch alone let January be raised from 23 Shorts to 27 on a credit that ends on the 10th (tests/test_p1_share.py was red). The share asked for a COUNT leaves it out."""
    his.at("2027-01-01 12:00")
    for n in (23, 27):
        got = []
        for on in ("FALSE", "TRUE"): his.setting("CREDIT_AHEAD_ON", on); his.fresh(); got.append(G.motion_share(his.now, n))
        assert got[0] == got[1] and got[0], (n, got)


def test_without_a_line_or_a_figure_nothing_is_counted(his):
    his.at("2027-01-01 12:00"); his.setting("CLAUDE_CREDIT_LINES", ""); assert _plan(his, True) == _plan(his, False)
    his.setting("CLAUDE_CREDIT_LINES", json.dumps([{"usd": 200, "from": "2026-12-13", "until": "2027-01-10"}])); his.setting("STRATEGY_ON", "FALSE"); assert _plan(his, True) == _plan(his, False)
