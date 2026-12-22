"""JOB 24 B (the desk, 15 Dec 2026): a long slot SKIPPED below the bar or DROPPED keeps the month's count whole - the make-up counts it a lost
place, its own money door still decides. No keys, no network: fake mode."""
from whatifs import core
import pytest


@pytest.mark.parametrize("gone", ["SKIPPED", "DROPPED"])
def test_b_a_skipped_or_dropped_long_slot_is_made_up_in_the_same_month_and_an_uploaded_or_refilled_one_is_not(monkeypatch, gone):
    """DEAD END (65c8fc7): a long video SKIPPED below the bar (premise.skip_slot) or DROPPED (his silence on the stranger's card, whose words promise
    'the next long video takes its place this month', or a rewrite whose fresh episode never went up) left its slot neither lost nor made: the
    make-up counted only FAILED, HOLD_QC and KILLED, and governor.long_videos_this_month leaves both out, so the month ended a long video short.
    MENDED: both are lost places; the make-up's own money door (governor.month_fit) still decides, a slot whose video went up or whose fresh episode
    is under way is never made up, and MAKEUP_ON FALSE keeps the old bytes."""
    from tests.test_roles_b3 import T, eps, SUN
    from whatifs import makeup as MU, governor as G, publicdoor as PD
    monkeypatch.setattr(PD, "JUDGED_KINDS", ("short", "long"))      # MENDS 22 Dec 1: a long video's make-up is asked only while one can start
    for k, v in (("SHORTS_PER_MONTH", "12"), ("SPLIT_ON", "FALSE"), ("PUBLISH_HOUR_ET", "10:00"), ("MAKEUP_ON", "TRUE"), ("MAKEUP_CARRY", "")):
        core.set_setting(k, v)
    monkeypatch.setattr(G, "max_long_videos", lambda: 4); monkeypatch.setattr(G, "publish_days", lambda: "Sat")
    fit = {"fits": True, "free_inr": 1000.0}; monkeypatch.setattr(G, "month_fit", lambda *a, **k: dict(fit))
    monkeypatch.setattr(G, "now_utc", lambda: SUN); monkeypatch.setattr(MU, "now_utc", lambda: SUN)
    eps(("2026-12-05T15:00:00Z", gone, ""), ("2026-12-12T15:00:00Z", "LIVE", "y2"), ("2026-12-19T15:00:00Z", "LIVE", "y3"))
    assert MU.long_lost("2026-12", now=SUN) == 1 and MU.long_left_over("2026-12", now=SUN) == 1
    assert MU.long_slots(now=SUN) == [T("2026-12-21 15:00")]                          # the next free day of the month, at the publish hour
    assert MU.long_room(now=SUN) == 0                                                  # the count door was never closed by it: no extra room is opened
    fit["fits"] = False; assert MU.long_slots(now=SUN) == []                           # the month's money still decides
    fit["fits"] = True; core.set_setting("MAKEUP_ON", "FALSE"); assert MU.long_slots(now=SUN) == []      # the old bytes
    core.set_setting("MAKEUP_ON", "TRUE")
    core.store().append("Episodes", [{"episode_id": "EPF", "slot_et": "2026-12-05T15:00:00Z", "status": "PRODUCING", "yt_id": ""}])
    assert MU.long_lost("2026-12", now=SUN) == 0 and MU.long_slots(now=SUN) == []    # its slot's fresh episode is under way: never a second video
    core.store().update("Episodes", "episode_id", "EPF", {"status": "LIVE", "yt_id": "y1"})
    assert MU.long_lost("2026-12", now=SUN) == 0                                       # it went up: nothing is lost
