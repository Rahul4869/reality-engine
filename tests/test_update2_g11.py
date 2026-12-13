"""UPDATE2 G11: the weekly message to the owner gains ONE block, text only - "This week's community post, ready to paste:" and one question about
the next what-if, built by code from the next planned topic (the next long video's premise, else the bench's best ready premise); the brief has no
model call and none is added. The block keeps its room like the desk's line: at most 8 lines and 700 characters; the daily message has no block.
Fake mode."""
import datetime as dt
from whatifs import core, digests as DG

Z = "%Y-%m-%dT%H:%M:%SZ"


def test_the_next_long_video_gives_the_weeks_question():
    now = core.now_utc()
    core.store().append("Episodes", [{"episode_id": "EPOLDX", "status": "LIVE", "premise": "What if it rained up?", "slot_et": (now - dt.timedelta(days=3)).strftime(Z)},
                                     {"episode_id": "EPNEXT", "status": "PLANNING", "premise": "What if the Moon fell?", "slot_et": (now + dt.timedelta(days=4)).strftime(Z)},
                                     {"episode_id": "EPLATE", "status": "PLANNING", "premise": "What if Mars came close?", "slot_et": (now + dt.timedelta(days=11)).strftime(Z)}])
    assert DG.community_post(now) == "This week's community post, ready to paste:\nWhat would you do first if the Moon fell?"
    top = DG.head("weekly", now)
    assert "This week's community post, ready to paste:\nWhat would you do first if the Moon fell?" in top and "Needs you" in top, top
    assert len(top) <= 700 and len(top.splitlines()) <= 8, top
    assert "community post" not in DG.head("daily", now)
    from whatifs import notify as NT
    for k in range(6): NT.send("pipeline_stop", f"Alarm number {k}: something needs a look.", tier="now", dedupe_key=f"g11|{k}")
    top = DG.head("weekly", now)
    assert "community post" not in top and top.count("ALARM open:") >= 4, top                  # a full week: the alarms keep their places, no post


def test_the_bench_stands_in_and_nothing_planned_sends_no_block():
    now = core.now_utc()
    assert DG.community_post(now) == "" and "community post" not in DG.head("weekly", now)
    core.store().append("Premise_Bench", [{"premise": "What if your shadow walked away?", "status": "READY", "added": now.strftime(Z), "score": "9"}])
    assert DG.community_post(now).endswith("\nWhat would you do first if your shadow walked away?"), DG.community_post(now)
