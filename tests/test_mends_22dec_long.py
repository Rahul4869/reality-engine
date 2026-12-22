"""MENDS 22 Dec, point 1 (WALK_22DEC B2): NO FALSE WORD ON LONG VIDEOS. No long video can start while no proven judge can pass one
(publicdoor.JUDGED_KINDS without "long", governor._long_shut) - so the month's turn carries none, no make-up slot is offered, no card asks money for
one and no line says one is made; the days that passed while they were shut are not owed when their door opens. Fake mode, no keys."""
import pytest
from whatifs import core, governor as G, makeup as MU, publicdoor as PD
from tests.test_roles_b3 import T, eps, shorts, plan      # noqa: F401 - plan is the make-up's fixture

JAN = T("2027-01-01 12:00")


@pytest.fixture
def shut(plan, monkeypatch):
    monkeypatch.setattr(PD, "JUDGED_KINDS", ("short",)); monkeypatch.setattr(PD, "LEGACY", False)
    return plan

def _at(monkeypatch, now):
    for m in (G, MU): monkeypatch.setattr(m, "now_utc", lambda: now)

def _said(): return [r["text"] for r in core.store().rows("Owner_Actions")]


def test_the_turn_carries_no_long_video_and_says_nothing_of_one_while_none_can_start(shut, monkeypatch):
    _at(monkeypatch, JAN)
    assert MU.long_missed("2026-12", eps=[], now=JAN) == 2                                # 19 and 26 December passed in his pause
    shorts(*[(f"2026-12-{d:02d} 12:00", True) for d in range(1, 13)])                      # every Short of December's 12 is made: only the long videos are short
    assert MU.turn(JAN) == (0, 0) and core.S("MAKEUP_CARRY") == "2027-01:0:0"
    assert not [t for t in _said() if "long video" in t], _said()
    assert G._makeup_room() == 0                                                           # no place above the month's maximum for a film nobody can judge


def test_no_make_up_slot_no_card_and_no_promise_of_one_more_while_none_can_start(shut, monkeypatch):
    now = T("2026-12-20 15:00"); _at(monkeypatch, now)
    eps(("2026-12-12T15:00:00Z", "LIVE", "y2"), ("2026-12-19T15:00:00Z", "KILLED", "y3"))      # a film he refused after its upload: "one more long video is made this month"
    assert MU.long_slots(now=now) == [] and _said() == []
    shut["fits"] = False; assert MU.long_slots(now=now) == [] and _said() == []              # and no "Add Rs" for it


def test_the_days_they_were_shut_are_not_owed_when_their_door_opens(shut, monkeypatch):
    core.set_setting("LONG_SHUT_MONTH", "2027-01"); core.set_setting("MAKEUP_CARRY", "2027-01:0:0")
    monkeypatch.setattr(PD, "JUDGED_KINDS", ("short", "long"))
    feb = T("2027-02-01 12:00"); _at(monkeypatch, feb)
    assert MU.long_missed("2027-01", eps=[], now=feb) == 0 and MU.long_left_over("2027-01", eps=[], now=feb) == 0
    eps(("2027-01-30T15:00:00Z", "FAILED", ""))
    assert MU.long_left_over("2027-01", now=feb) == 1                                      # guard: a film really tried and lost after the door opened is made up as before
    assert MU.long_missed("2027-02", eps=[], now=T("2027-02-07 12:00")) == 1               # guard: the next month's missed day is owed as before
