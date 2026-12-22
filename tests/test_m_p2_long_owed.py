"""JOB 26 P2 (the desk's ruling of 18 Dec): a long video's day that passed in a pause, or that machine time held, is owed like a lost one; December
counts its publishing days from the owner's start (LONG_OWED_FROM); a long video carried into a month is kept until it is made (not its first week
only); a long video the month's money cannot hold waits, and asks him for nothing (LONG_BRIEF point 5). Fake mode, no keys."""
import pytest
from tests.test_roles_b3 import T, eps, SUN, plan      # noqa: F401 - plan is the make-up's fixture
from whatifs import core, makeup as MU, governor as G, manage as MG

RESUME = T("2026-12-24 01:30")       # 07:00 India time: his Resume after the pause of 16-24 Dec


def _cards(kind):
    return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]


def test_a_saturday_passed_in_a_pause_is_owed(plan, monkeypatch):
    monkeypatch.setattr(G, "now_utc", lambda: RESUME); monkeypatch.setattr(MU, "now_utc", lambda: RESUME)
    eps(("2026-12-12T15:00:00Z", "LIVE", "y2"))                                          # 19 Dec passed in the pause: no row at all
    assert MU.long_missed("2026-12", now=RESUME) == 1
    assert MU.long_lost("2026-12", now=RESUME) == 1                                      # RED before P2: 0 (only a slot with a row was lost)
    assert MU.long_slots(now=RESUME) == [T("2026-12-24 15:00")]                          # the first day that is not a publishing day, 12 hours on or more
    core.store().append("Episodes", [{"episode_id": "EPM", "slot_et": "2026-12-24T15:00:00Z", "status": "PLANNING", "yt_id": ""}])
    assert MU.long_slots(now=RESUME) == []                                               # never a second one


def test_december_counts_publishing_days_from_his_start(plan):
    now = T("2026-12-27 12:00")
    assert MU.long_missed("2026-12", eps=[], now=now) == 2                              # 19 and 26 Dec; 5 and 12 Dec are before 14 Dec
    core.set_setting("LONG_OWED_FROM", "{}")
    assert MU.long_missed("2026-12", eps=[], now=now) == 4                              # without his start, from the 1st
    core.set_setting("LONG_OWED_FROM", '{"2026-12": "2026-12-20"}')
    assert MU.long_missed("2026-12", eps=[], now=now) == 1                              # the dated setting is read, not typed in code
    rows = [{"episode_id": "E1", "slot_et": "2026-12-26T15:00:00Z", "status": "LIVE", "yt_id": "y"}]
    assert MU.long_missed("2026-12", eps=rows, now=now) == 0                            # a day holding a row is not missed (a lost row is long_lost's)
    assert MU.long_missed("2026-12", eps=[], now=T("2026-12-26 14:00")) == 0           # a slot not yet passed is not missed


def test_a_day_held_for_machine_time_is_owed(plan, monkeypatch):
    sat = T("2026-12-19 08:00")
    eps(("2026-12-12T15:00:00Z", "LIVE", "y2"))
    for m in (G, MU, MG): monkeypatch.setattr(m, "now_utc", lambda: sat)
    monkeypatch.setattr(MG, "audit_gate", lambda eps: (True, ""))
    from whatifs import publicdoor as DOOR, machine_time as MT
    monkeypatch.setattr(DOOR, "may_start", lambda kind: (True, ""))
    monkeypatch.setattr(G, "can_start_episode", lambda: (True, ""))
    monkeypatch.setattr(MT, "room", lambda kind: (False, "the month's machine time is used"))
    before = len(core.store().rows("Episodes"))
    assert MG._produce_slot(core.store().rows("Episodes")) is None                       # the real tick: held for machine time
    assert len(core.store().rows("Episodes")) == before                                  # the hold writes no row for the slot
    for m in (G, MU): monkeypatch.setattr(m, "now_utc", lambda: SUN)
    assert MU.long_lost("2026-12", now=SUN) == 1                                         # RED before P2: 0
    assert MU.long_slots(now=SUN) == [T("2026-12-21 15:00")]


def test_a_long_not_made_up_is_carried_to_the_next_months_first_free_weekday_until_made(plan, monkeypatch):
    eps(("2026-12-12T15:00:00Z", "LIVE", "y2"), ("2026-12-26T15:00:00Z", "LIVE", "y4"))   # 19 Dec passed unmade and was not made up in December
    jan = T("2027-01-01 12:00")
    for m in (G, MU): monkeypatch.setattr(m, "now_utc", lambda: jan)
    assert MU.turn(jan) == (0, 1)
    assert MU.long_slots(now=jan) == [T("2027-01-03 15:00")]                             # the first day of January that is not a publishing day
    eps(("2027-01-02T15:00:00Z", "LIVE", "j1"), ("2027-01-09T15:00:00Z", "LIVE", "j2"))
    late = T("2027-01-10 12:00")
    for m in (G, MU): monkeypatch.setattr(m, "now_utc", lambda: late)
    assert MU.long_slots(now=late) == [T("2027-01-11 15:00")]                            # RED before P2: [] after the first week
    core.store().append("Episodes", [{"episode_id": "EPC", "slot_et": "2027-01-11T15:00:00Z", "status": "LIVE", "yt_id": "jc"}])
    assert MU.long_slots(now=late) == []                                                 # made: no more owed


def test_a_long_the_money_cannot_hold_waits_and_asks_him_for_nothing(plan, monkeypatch):
    """MOVED BY LONG_BRIEF point 5 (his items 814, 830): no raise of the month is ever asked of him - the "Add Rs" card for a long video is gone for good.
    The video waits as before: no slot, no money spent, still owed and carried. (Until 22 Dec: one card with one figure.)"""
    for m in (G, MU): monkeypatch.setattr(m, "now_utc", lambda: SUN)
    eps(("2026-12-12T15:00:00Z", "LIVE", "y2"))
    plan["fits"] = False
    for _ in range(3): assert MU.long_slots(now=SUN) == []                               # it waits: no slot, no money spent
    assert _cards(MU.OWED_KIND) == [] and not any("Add Rs" in str(r) for r in core.store().rows("Owner_Actions"))
    assert MU.long_missed("2026-12", now=SUN) == 1                                       # still owed: nothing dropped


def test_an_old_card_for_a_long_video_raises_nothing(plan, monkeypatch):
    """A card sent before the change can still be open on his screens: a tap on it moves no money and says why. The Shorts' own card is as before."""
    from whatifs import notify as NT
    for m in (G, MU): monkeypatch.setattr(m, "now_utc", lambda: SUN)
    before = core.S("MONTH_CAP_OVERRIDES"), core.S("OWED_MONEY_TAPS")
    aid = NT.send("owed_money", "1 long video owed this month costs Rs 700 more than this month's money holds; it is made when you say so.", [("Add Rs 700", "OWEDMONEY 2026-12 700")], default="they wait", expires_h=100, dedupe_key="owed_money|2026-12")
    assert "nothing was raised" in NT.answer(aid, "OWEDMONEY 2026-12 700", who="dash") and (core.S("MONTH_CAP_OVERRIDES"), core.S("OWED_MONEY_TAPS")) == before
