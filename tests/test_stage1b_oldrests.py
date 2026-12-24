"""STAGE 1b row 13 (24 Dec 2026): WHILE THE STORY ROAD MAKES THE FILMS, NOTHING OF THE OLD ROAD IS PAID OR ASKED: its topics, its topic judge, its long videos, its weekly research, Board and Council. No card is sent for it, the money
kept back for it goes to the Shorts, and with STORY_ON off everything is as it was. Fake mode, no keys, no network."""
import datetime as dt
import pytest
from whatifs import cli, core, governor as G, premise as PR, publicdoor as DOOR, seedbook as SEED, topicgate as TPG, topicroad as ROAD
from whatifs.org import board as BRD, council as COUNCIL, memos as MEM, registry as REG, rnd as RND, runner as ORG
from tests.test_m_judge_ready import _ready

OLD = ("long", "compilation", "casefiles")
NOW = dt.datetime(2027, 1, 12, 12, tzinfo=dt.timezone.utc)
def cards(): return [r.get("dedupe_key") for r in core.store().rows("Owner_Actions")]


@pytest.fixture(autouse=True)
def _on(monkeypatch, setting):
    monkeypatch.setattr(DOOR, "JUDGED_KINDS", ("short",) + OLD); monkeypatch.setattr(DOOR, "LEGACY", False); setting("STORY_ON", "TRUE"); setting("PAUSED", "FALSE"); _ready()      # a judge is proven on each of them


# ------------------------------------------------------------------ the old long videos
@pytest.mark.parametrize("kind", OLD)
def test_an_old_long_video_does_not_start_while_stories_are_made_and_nobody_is_told(kind, setting):
    ok, why = DOOR.may_start(kind); assert ok is False and "story road" in why and cards() == [] and DOOR.skipped(why)
    setting("STORY_ON", "FALSE"); assert DOOR.may_start(kind)[0] is True

def test_not_even_the_line_that_long_videos_wait_for_their_judge_is_sent(monkeypatch):
    monkeypatch.setattr(DOOR, "JUDGED_KINDS", ("short",)); assert DOOR.may_start("long")[0] is False and cards() == []

def test_a_short_starts_as_before(): assert DOOR.may_start("short", form="D") == DOOR.judge_ready("D") and DOOR.judge_ready("D")[0]

def test_no_alarm_says_that_long_videos_have_stopped(setting):
    core.store().append("Episodes", [{"episode_id": "EPOLD", "status": "LIVE", "yt_id": "v", "slot_et": "2026-11-10T15:00:00Z", "updated": "2026-11-12T00:00:00Z", "uploaded_at": "2026-11-09T00:00:00Z"}])
    assert MEM.stall(now=NOW) == ""
    setting("STORY_ON", "FALSE"); assert MEM.stall(now=NOW) != ""                    # guard: the old road is on and none is made
    setting("STORY_ON", "TRUE"); assert MEM.stall(now=NOW) == "" and [r["status"] for r in core.store().rows("Owner_Actions") if str(r["dedupe_key"]).startswith(MEM.STALL_KEY)] == ["ANSWERED"]      # it leaves his screen

def test_their_kept_money_goes_to_the_shorts(setting):
    assert G.long_kept(NOW, 4) == 0
    setting("STORY_ON", "FALSE"); assert G.long_kept(NOW, 4) == 4                 # judged and no story road: each one's money is kept, as before

def test_the_month_in_which_the_story_road_is_switched_off_keeps_no_more_than_one(setting):
    G.long_shut_note(NOW); setting("STORY_ON", "FALSE"); assert core.S("LONG_SHUT_MONTH") == "2027-01" and G.long_kept(NOW, 4) == 1


# ------------------------------------------------------------------ its topics and their judge
def test_no_topic_of_the_old_road_is_written_judged_or_proven(monkeypatch, setting):
    from whatifs import models as M
    asked = []; monkeypatch.setattr(PR, "score", lambda *a, **k: asked.append("score") or {}); monkeypatch.setattr(SEED, "judge", lambda *a, **k: asked.append("seed")); monkeypatch.setattr(TPG, "calibrate", lambda *a, **k: asked.append("proof"))
    for n in ("ask", "ask_batch"): monkeypatch.setattr(M, n, lambda role, *a, **k: asked.append(role) or {})
    setting("TOPIC_EXAM_OK", "TRUE"); setting("TOPIC_ROAD_ON", "TRUE")
    assert PR.refill_bench() == PR.refill_bench(force=True) == PR.regenerate_bank() == PR.regenerate_bank(force=True) == 0 and ROAD.first_proof() is None and SEED.daily() == {} and asked == []
    setting("STORY_ON", "FALSE"); PR.regenerate_bank(force=True); SEED.daily(); assert "premise_bank" in asked and "seed" in asked      # the old road asks, as before

def test_a_refill_that_a_pause_owed_is_not_paid_after_the_resume(monkeypatch, setting):
    setting("PAUSED", "TRUE"); PR.refill_bench(); assert str(core.S("PREMISE_REFILL_OWED") or "") == ""


# ------------------------------------------------------------------ its research, its Board, its Council
def test_the_weekly_research_the_board_and_the_council_rest_and_the_free_daily_look_goes_on(monkeypatch, setting):
    setting("COUNCIL_ON", "TRUE"); ran = []; monkeypatch.setattr(ORG, "run", lambda d, t, *a, **k: ran.append((d, t))); monkeypatch.setattr(ORG, "work", lambda d, t, *a, **k: ran.append((d, t)))
    monkeypatch.setattr(MEM, "find", lambda *a, **k: [{"type": "research_memo", "to_depts": ["D3"], "level": 0}]); monkeypatch.setattr(COUNCIL, "_work", lambda *a: ([{"urgency": "P0"}], 0))
    assert RND.deep_due() is False and BRD.due() is False and COUNCIL.on() is False and COUNCIL.due() is False
    cli.research_round(); assert cli.council_round() is False and ran == [("D2", "daily")]
    setting("STORY_ON", "FALSE"); assert RND.deep_due() and BRD.due() and COUNCIL.due()

def test_a_department_that_rests_can_not_act_and_keeps_no_money(setting):
    setting("COUNCIL_ON", "TRUE"); caps = REG.caps(); assert not REG.runnable("C") and not REG.runnable("D3") and REG.runnable("D2")      # D2's free daily look and the platform's facts go on
    left = G._org_wired_caps(); assert not {"D2", "D3", "C"} & set(left)
    setting("STORY_ON", "FALSE"); old = G._org_wired_caps(); assert {k: v for k, v in old.items() if k not in ("D2", "D3", "C")} == left and sum(old[k] for k in ("D2", "D3", "C")) == caps["D2"] + caps["D3"] + caps["C"] > 0

def test_the_old_long_videos_gates_do_not_miss_what_rests(monkeypatch, setting):
    p, _s, na = COUNCIL.held_issues(); assert p == [] and na
    core.set_setting("ORG_SINCE", core.iso(core.now_utc() - dt.timedelta(days=60))); p, _s, na = RND.cadence_issues(); assert not [x for x in p if "week" in x.lower() and "research" in x.lower()], p
    assert COUNCIL.overdue() in (False, "", None, [])


# ------------------------------------------------------------------ one text of what this channel is
def test_every_reader_that_still_works_is_told_what_the_channel_is_now(setting):
    from whatifs import facts_watch as FW
    now = core.channel_is(); assert "court" not in now and "stories" in now and "3D" in now
    for t in (BRD.BOARD_SYSTEM, RND.RESEARCH_SYSTEM, FW.SYSTEM): assert core.CHANNEL_IS in t and "courtroom" not in t.replace("the show's courtroom", "")
    assert now in core.channel_text(FW.SYSTEM)
    setting("STORY_ON", "FALSE"); assert core.channel_is() == "a YouTube channel of stop-motion courtroom comedies about science what-ifs"      # letter for letter as it was
