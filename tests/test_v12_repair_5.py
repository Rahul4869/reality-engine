"""v12 B7 step 5 - out of tries (DESIGN_B7 step 5 + REVIEW CHANGE 5): a check that keeps failing videos is ONE class the Council's jury hears,
once a month while it lasts (the episode's own problem never waits at the Council); Shorts held or crashed three in a row stop the cadence for
SHORT_STOP_WAIT_H hours with ONE memo, and a made Short ends the stop."""
import datetime as dt
import pytest
from whatifs import core, shorts2 as SH
from whatifs.org import memos as MEM, repairs as RP, registry as REG, schemas as SC, wraps as WR

T0 = dt.datetime(2026, 11, 20, 12, 0, tzinfo=dt.timezone.utc)
FID = "one_story"

@pytest.fixture(autouse=True)
def loop(setting):
    setting("REPAIR_LOOP_ON", "TRUE"); setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE")
    return setting

def _failed(eps, fid=FID, stage="script", now=T0):
    st = core.store(); out = []
    for ep in eps:
        m = WR.gate_memo(ep, stage, fid, f"the test's measured words for {ep}"); m["evidence"][0]["date"] = core.iso(now)[:10]      # the test's clock, never the machine's
        out.append(MEM.write(m, st, now)["id"])
    return out

def test_a_class_is_counted_by_the_videos_it_held():
    ids = _failed(["EP1", "EP2", "EP3"])
    c = RP.classes(core.store(), T0)[(FID, "script")]
    assert c["n"] == 3 and c["episodes"] == ["EP1", "EP2", "EP3"] and c["memos"] == ids and "EP3" in c["words"]

def test_a_class_without_an_episode_counts_its_recurrences():
    st = core.store(); mid = _failed([""])[0]
    st.update(MEM.TAB, "id", mid, {"attempt": 3})                  # the same problem of no episode, seen three times
    assert RP.classes(st, T0)[(FID, "script")]["n"] == 3

def test_the_council_hears_only_a_class_that_keeps_holding_videos():
    st = core.store(); _failed(["EP1", "EP2"])
    assert RP.source(st, T0) == []                                  # two videos are not yet a class
    _failed(["EP3"])
    items = RP.source(st, T0)
    assert len(items) == 1 and items[0]["src"] == "repair" and items[0]["depts"] == [REG.check_owner(FID)] and items[0]["urgency"] == "P1"
    assert items[0]["ref"].startswith("repair:26-11:") and items[0]["title"] == f"Check {FID} failed on 3 videos in 30 days"
    assert items[0]["evidence"][0]["type"] == "own data" and items[0]["evidence"][0]["source"].startswith("Memos:")

def test_a_class_that_persists_is_heard_again_the_next_month():
    st = core.store(); _failed(["EP1", "EP2", "EP3"])
    nov, nov2, dec = (RP.source(st, t)[0]["ref"] for t in (T0, T0 + dt.timedelta(hours=1), T0 + dt.timedelta(days=12)))
    assert nov == nov2 and nov != dec                               # one item a month while it lasts: the jury's ref is the month's

def test_two_classes_whose_names_start_alike_are_two_items():
    st = core.store()
    _failed(["EP1", "EP2", "EP3"], fid="a_check_whose_long_name_starts_alike_one"); _failed(["EP4", "EP5", "EP6"], fid="a_check_whose_long_name_starts_alike_two")
    refs = [i["ref"] for i in RP.source(st, T0)]
    assert len(refs) == 2 and len(set(refs)) == 2 and all(len(r) <= 40 for r in refs)

def test_an_episodes_problem_never_waits_at_the_council():
    assert "problem_memo" not in SC.COUNCIL_HEARS

def _shorts(*rows):
    core.store().append("Specials", [dict({"kind": "short", "format": "S1", "premise": "x"}, id=f"SH{i}", ts=core.iso(t), **r) for i, (t, r) in enumerate(rows)])

def _held3():
    _shorts(*[(T0 + dt.timedelta(hours=h), {"status": "HELD (short_plain)", "made": ""}) for h in (0, 1, 2)])
    return T0 + dt.timedelta(hours=2)

def _stops(): return MEM.find(core.store(), live=False, type="problem_memo", error_class="ShortStop")

def test_three_shorts_in_a_row_stop_the_cadence_for_three_days(setting):
    setting("SPLIT_ON", "FALSE"); last = _held3()
    due, why = SH.cadence(last + dt.timedelta(hours=30))
    assert due is False and why.startswith("3 Shorts in a row were held or crashed: the next try waits 72 hours")
    assert SH.cadence(last + dt.timedelta(hours=73)) == (True, "")
    assert len(_stops()) == 1

def test_a_made_short_ends_the_stop_and_closes_its_memo(setting):
    setting("SPLIT_ON", "FALSE"); last = _held3()
    assert SH.cadence(last + dt.timedelta(hours=30))[0] is False and len(MEM.find(core.store(), type="problem_memo", error_class="ShortStop")) == 1
    made = last + dt.timedelta(hours=74); _shorts((made, {"status": "posted", "made": core.iso(made)}))
    SH.cadence(made + dt.timedelta(hours=SH.gap_h() + 1))
    assert MEM.find(core.store(), type="problem_memo", error_class="ShortStop") == [] and len(_stops()) == 1

def test_the_stop_is_one_memo_however_often_the_tick_asks(setting):
    setting("SPLIT_ON", "FALSE"); last = _held3()
    for h in (30, 31, 32): assert SH.cadence(last + dt.timedelta(hours=h))[0] is False
    assert len(_stops()) == 1

def test_off_the_cadence_is_as_before(setting):
    setting("SPLIT_ON", "FALSE"); setting("REPAIR_LOOP_ON", "FALSE"); last = _held3()
    assert SH.cadence(last + dt.timedelta(hours=30)) == (True, "") and _stops() == []

def test_with_the_loop_off_the_council_hears_no_repair_class(setting):
    """RULINGS_U2k 6 (a): step 5's switch is REPAIR_LOOP_ON (DESIGN_B7 501) - off, the Council hears no repair class."""
    st = core.store(); _failed(["EP1", "EP2", "EP3"])
    setting("REPAIR_LOOP_ON", "FALSE"); assert RP.source(st, T0) == []
    setting("REPAIR_LOOP_ON", "TRUE"); assert len(RP.source(st, T0)) == 1
