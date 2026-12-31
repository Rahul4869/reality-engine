"""Help desk 3 ruling 7.3 (19 Dec 2026; his item 640: a winner is followed daily for 7 days): a push Short on a winner was paid ONLY from the
push's winner part (PUSH_MONEY January winner Rs 900 = about 2 of the 7 daily Shorts at Rs 368.65). Least change: past its part it may draw the
month's free room after the floor's plan (the month's Shorts, long videos and reserve first, every second at the hero's price - ruling 6.2's
figure), then the breakout pocket - less what push Shorts already drew past their part; what they draw from the pocket is never drawn again by a
breakout follow-up. Fake mode, the pieces planted."""
import pytest
from whatifs import core, governor as G, push as PU

SHORT = 368.65


@pytest.fixture
def box(monkeypatch):
    b = {"part": 900.0, "spent": 0.0, "free": 0.0, "pocket": 0.0}
    monkeypatch.setattr(PU, "winner_part", lambda now=None: b["part"])
    monkeypatch.setattr(PU, "winner_spend", lambda now=None: b["spent"])
    monkeypatch.setattr(PU, "winner_left", lambda now=None: max(0.0, b["part"] - b["spent"]))
    monkeypatch.setattr(G, "plan_free_inr", lambda: b["free"])
    monkeypatch.setattr(G, "breakout_fund_left_inr", lambda: b["pocket"])
    return b

def _days(b):
    n = 0
    for _ in range(7):
        ok, why = G.extras_allowed(SHORT, kind="push")
        if not ok: break
        b["spent"] += SHORT; n += 1
    return n


def test_without_free_room_the_part_pays_two_of_the_seven(box):
    assert _days(box) == 2


def test_the_free_room_after_the_plan_pays_all_seven(box):
    box["free"] = 7 * SHORT - 900 + 1                                                         # Rs 1,682 free after the month's own plan
    assert _days(box) == 7
    ok, why = G.extras_allowed(SHORT, kind="push"); assert not ok and "free room" in why, why


def test_then_the_breakout_pocket_and_never_twice(box, monkeypatch):
    box["free"] = 400.0; box["pocket"] = 1000.0
    assert _days(box) == 6                                                                    # 900 + 400 + 1,000 = 2,300: six Shorts (2,211.90)
    used = G.push_pocket_used_inr(); assert used == pytest.approx(6 * SHORT - 900 - 400, abs=0.01)
    monkeypatch.setattr(G, "own_spend_inr", lambda now=None: 0.0)
    ok, _ = G.extras_allowed(1000 - used + 1, kind="breakout"); ok2, why2 = G.extras_allowed(1000 - used - 1, kind="breakout")
    assert ok2 and why2 == "breakout fund"                                                   # what is left of the pocket
    assert not (ok and _ == "breakout fund")                                                  # the push's draw is not drawn again from the pocket


def test_the_free_room_is_the_plans_own_figure(monkeypatch):
    from whatifs import clips as CL
    monkeypatch.setattr(G, "plan_parts", lambda: {"left": 5000.0, "secs": 100.0, "u": 117.0})
    monkeypatch.setattr(CL, "hero_usd_s", lambda: 0.035)
    assert G.plan_free_inr() == pytest.approx(5000.0 - 0.035 * 100 * 117)
    monkeypatch.setattr(G, "plan_parts", lambda: 1 / 0)
    assert G.plan_free_inr() == 0.0                                                           # an unread plan leaves no free room


def test_past_its_part_production_is_never_squeezed(box, monkeypatch):
    box["free"] = 5000.0; seen = []
    monkeypatch.setattr(G, "_production_kept", lambda est: seen.append(round(est, 2)) or (False, "paused to protect production (planted)"))
    assert _days(box) == 2 and seen == [round(3 * SHORT - 900, 2)]                            # its own part needs no check; past it, production's check speaks
    assert G.extras_allowed(SHORT, kind="push") == (False, "paused to protect production (planted)")
