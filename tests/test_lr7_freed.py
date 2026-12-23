"""FREED RUPEES FIND WORK (the last rows, order 7, 23 Dec 2026): what the borrowed machine's free clips did not cost goes to better first lines for every Short still owed, then to whole further
Shorts, then to a reserve - by the plan's own arithmetic, inside the cap. Nothing at all while that machine is not proven (whatifs/freemotion.freed_inr is 0, or the module is not in the tree).
The machine is planted. Offline."""
import inspect
import os
import sys
import types

import pytest

from tests.test_p1_share import month  # noqa: F401 (the fixture: his month, form D alone, a planted clock)
from whatifs import core, costguard as CG, digests as DG, freed as FR, governor as G, makeup as MU, shorthook as SHH, shorts2 as SH

NOW = "2027-01-05 12:00"


@pytest.fixture
def machine(month, monkeypatch, setting):
    """machine(rupees): the borrowed machine is proven and its clips of this month saved so much."""
    import whatifs
    setting("SHORT_HOOK_SCORE_ON", "TRUE"); setting("SHORT_HOOK_TRIES", "0"); setting("FREED_WORK_ON", "TRUE"); month.at(NOW); m = types.ModuleType("whatifs.freemotion"); m.freed_inr = lambda: 0.0
    monkeypatch.setitem(sys.modules, "whatifs.freemotion", m); monkeypatch.setattr(whatifs, "freemotion", m, raising=False)
    def go(inr): m.freed_inr = lambda: float(inr); month.fresh(); return FR.plan()
    go.month = month; return go


def one(): return CG.hook_call_inr("judge") + CG.hook_call_inr("rewrite")
def count(): return MU.month_count("2027-01", core.now_utc())


def test_not_proven_means_byte_for_byte_as_before(machine, monkeypatch):
    p = machine(0); n, room, lines = count(), G.production_room_inr(), CG.lines("short", fmt="D")
    assert (p["saved_inr"], FR.tries(), FR.more(), FR.held_inr(), FR.week()) == (0, 0, 0, 0.0, [])
    monkeypatch.setitem(sys.modules, "whatifs.freemotion", None); monkeypatch.delattr("whatifs.freemotion"); machine.month.fresh()      # no such module in the tree
    assert (count(), G.production_room_inr(), CG.lines("short", fmt="D")) == (n, room, lines) and FR.plan() == p


def test_first_the_openings_of_every_short_still_owed(machine):
    base = count(); room = G.production_room_inr(); p = machine(base * one() * 3 + 5)
    assert p["tries"] == 3 and p["shorts"] == 0 and p["openings_inr"] == pytest.approx(base * 3 * one()) and p["reserve_inr"] == pytest.approx(5, abs=0.01) and count() == base
    assert G.production_room_inr() == pytest.approx(room - 5, abs=0.01)          # only the reserve is kept out of what production may plan with
    assert machine(base * one() * 1.5)["tries"] == 1 and machine(1)["tries"] == 0      # a little money: a try for each, or none
    machine(5000); L = {l["key"]: l for l in CG.lines("short", fmt="D")}; assert L["short_hook_rewrite"]["n"] == 3      # the estimate counts what will be asked


def test_then_whole_further_shorts_then_the_reserve_and_never_more_than_one_a_day(machine):
    base = count(); p = machine(base * 3 * one() + 2.5 * machine(5000)["short_inr"]); assert p["shorts"] == min(2, 31 - base) == 2 and count() == base + 2
    assert p["saved_inr"] == pytest.approx(p["openings_inr"] + p["shorts"] * p["short_inr"] + p["reserve_inr"]) and p["short_inr"] >= G.motion_share()["clips_inr"]      # never at the price of the others
    assert G._shorts_owed(core.now_utc(), 0) == base + 2                         # the share counts them from the first day
    big = machine(90000); assert count() == 31 and big["reserve_inr"] > 0 and G.production_room_inr() <= G.remaining_inr()      # January has 31 days; the cap is the cap


def test_a_try_that_was_paid_is_counted_and_the_past_month_gets_none(machine):
    base = count(); machine.month.made(1); r = core.store().rows("Specials")[-1]; core.store().update("Specials", "id", r["id"], {"hook_tries": 3}); p = machine(base * 3 * one())
    assert p["tries"] == 3 and p["openings_inr"] == pytest.approx(base * 3 * one()); n = MU.month_count("2026-12", core.now_utc()); machine(90000); assert MU.month_count("2026-12", core.now_utc()) == n


def test_the_cell_off_keeps_it_all_unspent(machine, setting):
    base = count(); room = G.production_room_inr(); setting("FREED_WORK_ON", "FALSE"); p = machine(4000)
    assert (p["tries"], p["shorts"], p["reserve_inr"], count()) == (0, 0, 4000, base) and G.production_room_inr() == pytest.approx(room - 4000)


def test_the_first_line_is_really_tried_and_the_week_says_it(machine, monkeypatch):
    from tests.test_update2_h2 import SC, _sc
    from whatifs.org import shortseat as SEAT
    monkeypatch.setattr(SEAT, "script_issues", lambda *a, **k: []); monkeypatch.setattr(SHH, "score", lambda sc, ep: 5.0); asked = []
    monkeypatch.setattr(SHH, "rewrite", lambda sc, ep, fmt, was: asked.append(1) or f"line {len(asked)}"); machine(0); SHH.before_spend(_sc(), "D", "SHF1", [], {}); assert asked == []
    p = machine(5000); SHH.before_spend(_sc(), "D", "SHF2", [], {}); assert len(asked) == 3 and SC
    line, = FR.week(); assert "Rs 5,000" in line and f"{p['shorts']} more Short" in line and "reserve" in line and line in DG.own_lines()


def test_the_live_callers_and_the_machines_own_name():
    for f in (G.production_room_inr, G._shorts_owed, MU._carry_m, CG.lines, SHH.before_spend): assert "FR." in inspect.getsource(f) or f is CG.lines, f
    assert core.DEFAULTS["FREED_WORK_ON"][0] == "TRUE" and "FR.tries(" in open(CG.__file__, encoding="utf-8").read()
    if os.path.isfile(os.path.join(os.path.dirname(G.__file__), "freemotion.py")):      # once the machine is joined: its name must be the one read here, and nobody else takes the money out twice
        from whatifs import freemotion as FM
        assert callable(FM.freed_inr) and "FM.freed_inr" not in inspect.getsource(G.production_room_inr)
