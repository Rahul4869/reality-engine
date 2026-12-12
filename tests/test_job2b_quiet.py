"""JOB 2B N2 (LIVE_AUDIT M7; audit rows G5/G6): what reaches the owner needs an act of his.
G5 - run 48455670239: "memo M-090ED9DE0883 escalated to the owner: not resolved in time" - seven department memos climbed to him by their clocks
on 6-10 Dec while no video was in the making (whatifs/org/memos.py escalate, called by watchdog). MENDED (cell OWNER_ACT_ONLY_ON): while no long
video is in the making, a clock never lifts a department memo to him - it stays at the Council (or with its department where the Council has no rule
for it) and climbs at the first pass after a video is in the making; his own words (owner_memo) and a P0 still climb as before, and a memo another
step lifts on purpose (desk, engine, release) still climbs.
G6 - run 47729475097: "owner message queued (model_dead): quiet hours or daily cap" - drift.gone's card "... Nothing to do; the pipeline looks for
the replacement at every run" went to him as an alarm (tier now). MENDED: drift.gone still writes it on his list once a day (never degraded in
silence), but it pings him (tier now) only when the card asks something of him - the judged floor sends each long video to him to watch."""
import datetime as dt
from whatifs import core
from whatifs.org import memos as MEM
from tests.test_v12_org import problem, owner_memo, H

def _cards(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]

def test_g5_a_late_department_memo_stays_below_him_while_no_video_is_in_the_making(setting):
    setting("OWNER_ACT_ONLY_ON", "TRUE")
    t0 = core.now_utc(); mid = MEM.write(problem(), now=t0)["id"]
    rep = MEM.watchdog(now=t0 + 3 * H); m = MEM.get(mid)
    assert rep["escalated"] == [] and m["level"] == 0 and m["holder"] != "owner" and not _cards("org_stuck"), (rep, m["level"], m["holder"])
    assert MEM.watchdog(now=t0 + 30 * H)["escalated"] == [] and MEM.get(mid)["level"] == 0                       # every later pass: still below him
    core.store().append("Episodes", [{"episode_id": "EPM1", "status": "VISUALS", "updated": core.iso(t0), "slot_et": core.iso(t0 + 30 * H)}])
    rep = MEM.watchdog(now=t0 + 31 * H); m = MEM.get(mid)                                                        # a video in the making: the ladder as before
    assert rep["escalated"] == [mid] and m["level"] == 2 and m["holder"] == "owner" and len(_cards("org_stuck")) == 1, (rep, m["level"])

def test_g5_his_own_words_still_climb_and_the_switch_off_is_the_ladder_as_before(setting):
    setting("OWNER_ACT_ONLY_ON", "TRUE")
    t0 = core.now_utc(); own = MEM.write(owner_memo(), now=t0)
    MEM.watchdog(now=t0 + 30 * H); assert MEM.get(own["id"])["level"] == 2, MEM.get(own["id"])                    # his instruction not carried out: he hears
    setting("OWNER_ACT_ONLY_ON", "FALSE")
    t1 = core.now_utc(); mid = MEM.write(problem(dedupe_key="other"), now=t1)["id"]
    assert MEM.watchdog(now=t1 + 3 * H)["escalated"] == [mid] and MEM.get(mid)["level"] == 2

def _gone(monkeypatch, setting, floor):
    from tests.test_finish_7dec import _drift_on, G
    DR = _drift_on(monkeypatch); setting("VIEW_FLOOR_ON", "TRUE" if floor else "FALSE"); setting("VIEWER_SEAT_ON", "TRUE")
    DR.gone("gem_pro", G + "2.5-pro", dt.datetime(2026, 1, 10, 6, 0, tzinfo=dt.timezone.utc))
    return _cards("model_dead")

def test_g6_a_dead_model_the_backup_carries_waits_on_his_list_and_pings_him_only_when_it_asks_his_eye(monkeypatch, setting):
    setting("OWNER_ACT_ONLY_ON", "TRUE")
    told = _gone(monkeypatch, setting, floor=False)
    assert len(told) == 1 and told[0]["tier"] == "week" and "Nothing to do" in told[0]["text"] and told[0]["status"] == "OPEN", told      # on his list, no ping
    core.store().replace("Owner_Actions", [])
    told = _gone(monkeypatch, setting, floor=True)
    assert len(told) == 1 and told[0]["tier"] == "now" and "comes to you to watch first" in told[0]["text"], told                         # it asks his eye: he is told at once
    core.store().replace("Owner_Actions", []); setting("OWNER_ACT_ONLY_ON", "FALSE")
    told = _gone(monkeypatch, setting, floor=False); assert len(told) == 1 and told[0]["tier"] == "now", told                             # the switch off: as before
