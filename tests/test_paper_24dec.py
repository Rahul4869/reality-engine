"""24 Dec 2026: what the desk's own paper of a story says of its first frame, its cover and a second clip out of one picture is in the film. No key, no network, no money."""
import copy, datetime as dt
import pytest
from whatifs import core, storyrun as STR, storyshort as ST
from tests.test_story_write import raw

def two(**k):
    r = raw(); x = r["beats"][-1]["shots"][-1]; [x.pop(c, None) for c in ("same", "like", "reverse", "take", "near", "flip", "light")]; x.update({"same": 1, "seconds": 3.0, "figures": [r["figures"][0]["id"]], **k}); return r

def test_the_words_the_paper_wrote_for_the_first_frame_are_the_small_line():
    r = raw(); old = STR.topic_line(ST.read(copy.deepcopy(r))); r["first_frame"] = "INVISIBLE / EXCEPT ONE SOCK"; st = ST.read(r); assert old and STR.topic_line(st) == "INVISIBLE EXCEPT ONE SOCK"
    r["first_frame"] = "one two three four five six seven eight nine"; assert STR.topic_line(ST.read(r)) == old      # too long to be read in two seconds

def test_the_cover_is_the_one_the_paper_names():
    r = raw(); own = STR.cover_of(ST.read(copy.deepcopy(r))); k = next(x for x in ST.pictures(ST.read(copy.deepcopy(r))) if x != own[0]); r["thumb"] = {"shot": k, "words": "SHE SEES YOU"}; assert STR.cover_of(ST.read(r)) == (k, "SHE SEES YOU")
    r["thumb"] = {"shot": 99, "words": "SHE SEES YOU"}; assert STR.cover_of(ST.read(r)) == own; r["thumb"] = {"shot": k, "words": "far too many words for a cover"}; assert STR.cover_of(ST.read(r)) == (k, "")

def test_an_earlier_picture_may_be_filmed_a_second_time_and_be_seen_nearer():
    st = ST.read(two(take="clip", near="the little violin")); n = len(ST.shots(st)); x = ST.shots(st)[-1]; assert "take" not in x and x["near"] == "the little violin" and n in ST.filmed(st) and n not in ST.pictures(st) and ST.owner(st, n) == n
    r = two(take="clip"); r["beats"][-1]["shots"][-1].pop("same")
    with pytest.raises(ST.Unread, match="stands on no earlier shot"): ST.read(r)


# ------------------------------------------------------------------ what the watched lives showed (24 Dec 2026): two alarms that were not honest
def test_at_a_months_end_the_alarm_of_silence_goes_by_the_days_that_are_left(setting, monkeypatch):
    """Six Shorts in the last six days of December: a week went by without one and he heard nothing, for the alarm counted six over a whole month."""
    from whatifs import makeup as MU, shorts2 as SH, silence as SIL
    setting("SHORTS_BESIDE_LONG", "31"); setting("STORY_ON", "TRUE"); setting("SPLIT_ON", "FALSE"); monkeypatch.setattr(MU, "month_count", lambda mk, now=None: 6 if mk == "2026-12" else 22); monkeypatch.setattr(SH, "made_this_month", lambda now=None: 0)
    assert SIL.limit_days(dt.datetime(2026, 12, 26, 9, tzinfo=dt.timezone.utc)) == 3 == SIL.limit_days(dt.datetime(2027, 1, 10, 9, tzinfo=dt.timezone.utc))
    from whatifs import governor as G; monkeypatch.setattr(G, "motion_share", lambda now=None, count=None: {"pays": 4}); assert SIL.limit_days(dt.datetime(2027, 1, 1, 9, tzinfo=dt.timezone.utc)) > 7      # four in a whole month: a week without one is the plan (Job 67 part 2: the money's four, for no count of a cell lengthens a story's silence)

@pytest.mark.parametrize("h, told", [(9.5, False), (13, True)])
def test_the_watchdogs_alarm_leaves_githubs_slow_clock_alone(setting, monkeypatch, h, told):
    """GitHub's own clock lies up to nine hours apart (its ticks of December): an alarm at six came twice a week with nothing wrong."""
    from whatifs import notify as NT
    from whatifs.org import runner as RN
    now = dt.datetime(2027, 1, 20, 9, tzinfo=dt.timezone.utc); setting("PAUSED", "FALSE"); setting("ORG_WATCHDOG_AT", core.iso(now - dt.timedelta(hours=h))); monkeypatch.setattr(RN, "on", lambda: True)
    got = []; monkeypatch.setattr(NT, "send", lambda kind, *a, **k: got.append(kind)); assert RN.daily_check(now=now)["told"] is told and got == ["org_watchdog"] * told
