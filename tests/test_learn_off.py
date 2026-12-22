"""LEARN E (22 Dec 2026): what cannot work while only Shorts are made is off. The weekly paid rule research (its rules can only be judged on long videos) is not
called while no long video was public in the last 60 days, and the weekly trend scout watches eight what-if Shorts channels, where his cell still held the old
eight big ones. No keys, no network."""
import datetime as dt
import pytest
from whatifs import core, manage as MG, playbook as PB, smallwatch as SW

OLD = "@WhatIfScienceShow,@kurzgesagt,@veritasium,@Vsauce,@RealLifeLore,@TheInfographicsShow,@zackdfilms,@MrBeast"

@pytest.fixture
def asked(monkeypatch):
    n = []; monkeypatch.setattr(PB, "research", lambda *a, **k: n.append(1)); return n

def film(status, days_ago): core.store().append("Episodes", [{"episode_id": f"EP{status}{days_ago}", "status": status, "yt_id": "y", "slot_et": core.iso(core.now_utc() - dt.timedelta(days=days_ago))}])

def test_the_paid_rule_research_rests_while_no_long_video_was_public_for_60_days(asked):
    MG.trend_scout(); assert asked == [] and len(PB.rows()) >= 7                         # the seed rules stay, the rest of the weekly job ran
    film("HOLD_QC", 5); film("SCHEDULED", 1); film("LIVE", 61); MG.trend_scout(); assert asked == []
    assert core.store().rows("Trend_Brief")

@pytest.mark.parametrize("status", ["LIVE", "LIVE1"])
def test_it_comes_back_by_itself_with_a_long_video(asked, status):
    film(status, 59); MG.trend_scout(); assert asked == [1]

def test_the_old_list_moves_once_to_the_first_eight_what_if_shorts_channels(setting):
    eight = [c["handle"] for c in SW.seed()["channels"][:8]]
    assert core.DEFAULTS["TREND_CHANNELS"][0] == ",".join(eight) and all(c["field"] == "core" for c in SW.seed()["channels"][:8])
    setting("LEARN_TREND_DONE", ""); setting("TREND_CHANNELS", OLD)
    assert MG.learn_trends_upgrade(core.store()) == ["TREND_CHANNELS"] and core.S("TREND_CHANNELS") == ",".join(eight)
    setting("TREND_CHANNELS", OLD); assert MG.learn_trends_upgrade(core.store()) == [] and core.S("TREND_CHANNELS") == OLD      # stamped: put back by hand it stays

def test_a_list_he_typed_is_left_alone(setting):
    setting("LEARN_TREND_DONE", ""); setting("TREND_CHANNELS", "@kurzgesagt,@MyOwnPick")
    assert MG.learn_trends_upgrade(core.store()) == [] and core.S("TREND_CHANNELS") == "@kurzgesagt,@MyOwnPick" and core.S("LEARN_TREND_DONE").endswith("none")

def test_both_jobs_that_move_cells_move_it():
    src = open(MG.__file__, encoding="utf-8").read(); assert src.count("try: learn_trends_upgrade(st)") == src.count("try: learn_retire_upgrade(st)") == 2
