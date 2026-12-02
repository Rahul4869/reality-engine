"""v12 B8 step 14b - the optimizer (MISS3 (c)): ONE reflective rewrite of one card's rule text a week, live only through a duel its examined judge scores.
Proven by FAKE contests, a fake site (briefs, writer, code gates, judge) and a counted `ask`: no model is called, no clock, no randomness."""
import datetime as dt
import pytest
from whatifs import core, models as MDL, costguard as CG, governor as GOV
from whatifs.core import store
from whatifs.org import learning as LRN, exam as EX

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)
NEWTEXT = "NEWTEXT: open on the stake in the first line, in plain words a stranger follows, before any background"


@pytest.fixture(autouse=True)
def loop_on():
    core.set_setting("LEARN_LOOP_ON", "TRUE")


def K(card, i, win="fable", lose="opus", now=NOW):
    return LRN.contest(card, f"E{i}", win, lose, "jury", "the opening names the stake in its first line", st=store(), now=now)


def widen(card, n=8, now=NOW, lose_one=False):
    """n two-maker contests of `card`, the strong maker winning all (all but one with lose_one)."""
    for i in range(n): K(card, f"{card}{i}", win="opus" if lose_one and i == 0 else "fable", lose="fable" if lose_one and i == 0 else "opus", now=now)


class Rig:
    def __init__(self, mp, prefer="new", gates=(), exam=True, money=True):
        self.asks, self.judged = [], []
        mp.setattr(MDL, "ask", lambda role, *a, **k: (self.asks.append(role), {"text": NEWTEXT})[1])
        mp.setattr(EX, "passes", lambda card, now=None: exam)
        mp.setattr(GOV, "extras_allowed", lambda est, kind="extra", ref=None: (money, "ok" if money else "paused: no room"))
        self.site = {"briefs": lambda n: [f"brief{i}" for i in range(n)], "write": lambda b, text, ep: f"{b}|{text}", "gates": lambda d: list(gates), "judge": self._judge}
        self.prefer = prefer
        for c in ("hook", "title"): mp.setitem(LRN.OPT_SITES, c, self.site)

    def _judge(self, a, b, ep):
        self.judged.append(ep)
        if self.prefer == "tie": return None
        new_first = "NEWTEXT" in a
        return "first" if new_first == (self.prefer == "new") else "second"


def _rows(): return store().rows("Optimizer")


def test_the_card_with_the_widest_gap_is_optimized_first(monkeypatch):
    rig = Rig(monkeypatch)
    widen("hook"); widen("title", lose_one=True)
    assert LRN.gap(store(), NOW) == {"hook": {"n": 8, "share": 1.0}, "title": {"n": 8, "share": 0.875}}
    assert LRN._opt_order(store(), NOW) == ["hook", "title"]
    got = LRN.optimize(NOW, store())
    assert [r["card"] for r in got] == ["hook"] and rig.asks == ["optimizer"] and [r["card"] for r in _rows()] == ["hook"]      # OPT_CARDS_PER_RUN is 1: one reflection, one card


def test_a_rewrite_that_loses_its_duel_is_refused_and_the_old_card_stays(monkeypatch):
    rig = Rig(monkeypatch, prefer="old")
    LRN.card_set("hook", "an older rule text that has stood for a while now", "seed", store(), NOW - 30 * DAY)
    widen("hook")
    row = LRN.optimize(NOW, store())[0]
    assert row["state"] == "refused" and (row["wins_new"], row["wins_old"]) == (0, 6) and "the rewrite won 0 of 6" in row["reason"]
    assert LRN.card_text("hook") == "an older rule text that has stood for a while now" and len(store().rows("Card_Text")) == 1
    assert "optimizer, hook: round 1 refused - refused: the rewrite won 0 of 6" in LRN.summary(store(), NOW)
    rig.prefer = "tie"                                                                                   # a tie adopts (item 113 (4): ties or beats)
    row = LRN._opt_duel("hook", LRN.card_text("hook"), NEWTEXT, NOW + DAY)
    assert row["state"] == "adopted" and LRN.card_text("hook") == NEWTEXT and [r["state"] for r in store().rows("Card_Text")] == ["old", "live"]


def test_the_optimizer_is_a_line_of_the_cost_model():
    line = [l for l in CG._org_lines() if l["key"] == "optimizer"][0]
    assert line["n"] == 4.3 and line["unit_inr"] == 60.0 and line["inr"] == 258.0 and line["calls"] == {"text:optimizer": 1}
    core.set_setting("OPT_ROUND_EST_INR", "100"); assert [l for l in CG._org_lines() if l["key"] == "optimizer"][0]["inr"] == 430.0
    core.set_setting("OPTIMIZER_ON", "FALSE"); assert not [l for l in CG._org_lines() if l["key"] == "optimizer"]
    assert MDL.route("optimizer")


def test_no_round_while_the_cards_judge_fails_its_exam(monkeypatch):
    rig = Rig(monkeypatch, exam=False)
    widen("hook")
    assert [r["state"] for r in LRN.optimize(NOW, store())] == [] and rig.asks == [] and rig.judged == []
    assert [(r["state"], r["reason"]) for r in _rows()] == [("skipped", "the judge of hook has not passed its exam: no round")]
    assert "optimizer, hook: the judge of hook has not passed its exam: no round" in LRN.summary(store(), NOW)
    monkeypatch.undo()                                                                                  # the real gate: no exam row of the card -> False, no call
    assert EX.passes("hook", NOW) is False


def test_a_card_at_its_round_cap_waits(monkeypatch):
    rig = Rig(monkeypatch)
    widen("hook")
    for k in (3, 5): LRN._opt_row(store(), "hook", NOW - k * DAY, "refused", "the rewrite won 1 of 6", 1)
    assert LRN.optimize(NOW, store()) == [] and rig.asks == []
    assert "optimizer, hook: hook waits: 2 rounds in 28 days" in LRN.summary(store(), NOW)
    core.set_setting("OPT_ROUNDS_MAX", "3"); assert len(LRN.optimize(NOW, store())) == 1 and rig.asks == ["optimizer"]


def test_a_rewrite_that_breaks_a_code_gate_is_refused(monkeypatch):
    rig = Rig(monkeypatch, gates=("too_long",))
    widen("hook")
    row = LRN.optimize(NOW, store())[0]
    assert row["state"] == "refused" and row["reason"] == "broke too_long" and rig.judged == [] and LRN.card_text("hook") == "" and store().rows("Card_Text") == []


def test_no_round_when_the_governor_refuses(monkeypatch):
    rig = Rig(monkeypatch, money=False)
    widen("hook")
    assert LRN.optimize(NOW, store()) == [] and rig.asks == [] and rig.judged == []
    assert [(r["state"], r["reason"]) for r in _rows()] == [("skipped", "no room in the month for an optimizer round")]


def test_a_card_with_no_fresh_contest_gets_no_round(monkeypatch):
    rig = Rig(monkeypatch)
    widen("hook", now=NOW - 57 * DAY)
    assert LRN._opt_order(store(), NOW) == [] and LRN.optimize(NOW, store()) == [] and rig.asks == []
    assert "optimizer, hook: no fresh contest - its gap is not known" in LRN.summary(store(), NOW)
    K("hook", "fresh", now=NOW)                                                                         # one new two-maker row: the card is first in the order again
    assert LRN._opt_order(store(), NOW) == ["hook"] and len(LRN.optimize(NOW, store())) == 1 and rig.asks == ["optimizer"]
