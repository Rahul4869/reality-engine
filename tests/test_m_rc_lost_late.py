"""R-c of job 26 (MENDS_TYPIST1_T6_T8_T9.md, R-c): a Short made in one month and given up in a later one - its failed hand-over given up when it grew
too old to hand again (shorts2.HANDOVER_OLD), or his Remake (specials.REMADE) - was counted as made when its month turned, so its place was never
carried. (After P2 the carry's second figure is the long videos this fixture's months owe; these tests read the Short part.) Its place is now carried into the month it is given up in, once (MAKEUP_CARRY + 1). A Short given up in its own month needs nothing: that
month owes it already (P1). MAKEUP_ON FALSE: nothing is carried (old bytes). MENDS 22 Dec 2: only in a month without a number of his - these tests run with
the push over (December's count 12: 9 left after 3 made) - and only while that month's money pays it (tests/test_mends_22dec_carry.py)."""
import datetime as dt
from whatifs import core, makeup as MU, shorts2 as SH, specials as SP, notify as NT
from tests.test_partb_to import clock      # noqa: F401 - the one clock every module reads, moved by the test
from tests.test_m_p1_owed import T, iso, his_plan, _his_december      # noqa: F401

def _waiting(sid, ts):
    """A December Short whose hand-over failed and is retried (counted as made, as T9 counts it)."""
    t = T(ts)
    core.store().append("Specials", [{"kind": "short", "id": sid, "ts": iso(t), "made": iso(t + dt.timedelta(minutes=40)), "checks": "pass",
                                      "status": SH.HANDOVER_RETRY.format(when=iso(t + dt.timedelta(hours=2)))}])

def _status(sid): return next(r.get("status") for r in core.store().rows("Specials") if r.get("id") == sid)


def test_a_december_short_given_up_in_january_is_carried_into_january(clock, his_plan):
    core.set_setting("PUSH_ON", "FALSE")
    _his_december(); _waiting("SHX", "2026-12-20 06:00"); core.set_setting("CARD_OLD_DAYS", "14")
    clock[0] = T("2027-01-01 01:00"); MU.turn(T("2027-01-01 01:00"))
    assert MU.carried("2027-01")[0] == 9                                            # 12 owed, 3 made (SHX counted as made while it is retried)
    clock[0] = T("2027-01-05 06:00"); SH.hand_again(now=T("2027-01-05 06:00"))
    assert _status("SHX") == SH.HANDOVER_OLD
    assert MU.carried("2027-01")[0] == 10                                            # RED: 9 - its place was never owed again
    SH.hand_again(now=T("2027-01-06 06:00")); assert MU.carried("2027-01")[0] == 10   # once

def test_given_up_before_januarys_turn_is_carried_once(clock, his_plan):
    core.set_setting("PUSH_ON", "FALSE")
    _his_december(); _waiting("SHX", "2026-12-20 06:00"); core.set_setting("CARD_OLD_DAYS", "14")
    clock[0] = T("2027-01-04 00:10"); SH.hand_again(now=T("2027-01-04 00:10"))            # the first look of January is this give-up
    assert _status("SHX") == SH.HANDOVER_OLD and MU.carried("2027-01")[0] == 10
    MU.turn(T("2027-01-04 01:00")); assert MU.carried("2027-01")[0] == 10

def test_given_up_in_its_own_month_changes_no_carry(clock, his_plan):
    _his_december(); _waiting("SHX", "2026-12-02 06:00"); core.set_setting("CARD_OLD_DAYS", "14")
    clock[0] = T("2026-12-20 06:00"); MU.turn(T("2026-12-20 06:00")); was = core.S("MAKEUP_CARRY"); before = MU.short_made("2026-12")
    SH.hand_again(now=T("2026-12-20 06:00"))
    assert _status("SHX") == SH.HANDOVER_OLD and MU.short_made("2026-12") == before - 1      # December owes it itself (P1)
    assert core.S("MAKEUP_CARRY") == was

def test_his_remake_in_january_of_a_december_short_is_carried(clock, his_plan, monkeypatch):
    core.set_setting("PUSH_ON", "FALSE")
    from whatifs import builds as BL
    _his_december()
    core.store().append("Specials", [{"kind": "short", "id": "SHR", "ts": iso(T("2026-12-30 06:00")), "made": iso(T("2026-12-30 06:40")), "status": "AWAITING_APPROVAL"}])
    clock[0] = T("2027-01-01 01:00"); MU.turn(T("2027-01-01 01:00")); assert MU.carried("2027-01")[0] == 9
    monkeypatch.setattr(BL, "dispatch", lambda *a, **k: True)
    aid = NT.send("special_ready", "Your new Short waits for your Approve (nothing is posted yet).", [("Approve", "SPECIAL APPROVE SHR"), ("Remake", "SPECIAL REMAKE short")],
                  "SHR", tier="now", dedupe_key="special|SHR")
    aid = aid if isinstance(aid, str) else next(r["id"] for r in core.store().rows("Owner_Actions") if r.get("episode_id") == "SHR")
    clock[0] = T("2027-01-02 06:00"); NT.answer(aid, "SPECIAL REMAKE short")
    assert _status("SHR") == SP.REMADE and MU.carried("2027-01")[0] == 10               # RED: 9

def test_off_carries_nothing(clock, his_plan):
    core.set_setting("PUSH_ON", "FALSE")
    _his_december(); _waiting("SHX", "2026-12-20 06:00"); core.set_setting("CARD_OLD_DAYS", "14")
    clock[0] = T("2027-01-01 01:00"); MU.turn(T("2027-01-01 01:00")); core.set_setting("MAKEUP_ON", "FALSE")
    SH.hand_again(now=T("2027-01-05 06:00")); assert _status("SHX") == SH.HANDOVER_OLD and MU.carried("2027-01")[0] == 9
