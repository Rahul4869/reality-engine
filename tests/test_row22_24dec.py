"""Row 22 (24 Dec 2026): a story whose judge does not answer costs nothing more: it is kept as written, the judge alone is asked again at the next tick, three times; then it goes on without one."""
import datetime as dt, json
import pytest
from whatifs import core, shorts2 as SH, storyrun as STR, storyshort as ST
from tests.test_story_write import RAW, raw, asked      # noqa: F401 (a fixture)

NOW = dt.datetime(2027, 1, 20, 12, 0, tzinfo=dt.timezone.utc)
AWAY = RuntimeError("away")
def roles(asked): return [r for r, _s, _p in asked.log]
@pytest.fixture(autouse=True)
def nothing_ready(monkeypatch): monkeypatch.setattr(ST, "HITS_LEAST", 5); monkeypatch.setattr(ST, "first_list", lambda: []); monkeypatch.setattr(ST, "ideas", lambda: [])

def test_a_silent_judge_is_asked_again_and_the_writer_is_not_paid_twice(asked):
    asked.say["jury"] = [AWAY]
    with pytest.raises(ST.Unjudged): ST.story("SH1", now=NOW)
    assert roles(asked) == ["story_writer", "jury"] and ST.rows() == []
    asked.say["jury"] = [{}]; got = ST.story("SH2", now=NOW); assert roles(asked)[2:] == ["jury"] and got["story"]["title"] == RAW["title"] and [r["short_id"] for r in ST.rows()] == ["SH2"]
    ST.past(); n = len(asked.log); asked.say["story_writer"] = [raw() | {"title": "What If Rain Fell Up?"}]
    try: ST.story("SH3", now=NOW)
    except ST.Held: pass
    assert roles(asked)[n] == "story_writer"                       # what was judged is not taken again

def test_after_three_silences_it_goes_on_without_a_judge_and_says_so(asked):
    asked.say["jury"] = [AWAY]
    for i in range(ST.JUDGE_WAITS):
        with pytest.raises(ST.Unjudged): ST.story(f"SH{i}", now=NOW)
    got = ST.story("SH9", now=NOW); assert ST.JUDGE_WAITS == 3 and roles(asked).count("story_writer") == 1 and roles(asked).count("jury") == 4 and any("nobody judged it" in x for x in got["story_notes"])

def test_a_judge_that_is_back_at_the_last_ask_is_no_missing_judge(asked):
    asked.say["jury"] = [AWAY, AWAY, AWAY, {}]
    for i in range(3):
        with pytest.raises(ST.Unjudged): ST.story(f"SH{i}", now=NOW)
    assert ST.story("SH9", now=NOW)["story_notes"] == []

def test_what_the_judge_says_later_still_reaches_the_rewrite(asked):
    asked.say["jury"] = [None, {"leave": [{"beat": 3, "why": "the spoon goes on too long"}]}]
    with pytest.raises(ST.Unjudged): ST.story("SH1", now=NOW)
    ST.story("SH2", now=NOW); assert roles(asked) == ["story_writer", "jury", "jury", "story_writer"] and "the spoon goes on too long" in asked.log[-1][2] and "YOUR DRAFT" in asked.log[-1][2]

def test_a_winners_draft_is_not_taken_for_another_order(asked):
    asked.say["jury"] = [AWAY]
    with pytest.raises(ST.Unjudged): ST.story("SH1", {"after": "OLD1", "title": "What If Rain Fell Upwards?"}, NOW)
    with pytest.raises(ST.Unjudged): ST.story("SH2", now=NOW)
    assert roles(asked) == ["story_writer", "jury"] * 2
    asked.say["jury"] = [{}]; ST.story("SH3", {"after": "OLD1", "title": "What If Rain Fell Upwards?"}, NOW); assert roles(asked)[4:] == ["jury"]

def test_his_idea_is_not_used_up_by_a_silent_judge(asked, monkeypatch):
    monkeypatch.setattr(ST, "ideas", lambda: [{"id": "three-wishes", "idea": "You may grant three wishes in one day"}]); asked.say["jury"] = [AWAY]
    with pytest.raises(ST.Unjudged): ST.story("SH1", now=NOW)
    assert ST.rows("idea") == []; asked.say["jury"] = [{}]; ST.story("SH2", now=NOW); assert json.loads(ST.rows()[-1]["json"])["idea"] == "three-wishes"

def _held(sid, why, hours): core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(hours=hours)), "id": sid, "kind": "short", "status": f"HELD ({why})"[:120], "slate": "story:new", "made": ""}])

def test_the_next_tick_may_ask_again_and_three_silences_never_stop_the_shorts(setting):
    setting("STORY_ON", "TRUE"); setting("RESUMED_AT", ""); [_held(f"SH{i}", ST.UNJUDGED + ": asked again", h) for i, h in enumerate((14, 8, 2))]; assert SH.cadence(NOW)[0], SH.cadence(NOW)
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(hours=2)), "id": "SHX", "kind": "short", "status": "FAILED (it broke)", "slate": "story:new", "made": ""}]); assert not SH.cadence(NOW)[0]

def test_the_road_ends_there_with_its_row_and_nothing_is_drawn(monkeypatch, setting):
    from whatifs import storypics as SP, ladder as LAD
    tried = []; ends = []; monkeypatch.setattr(LAD, "order_tried", lambda k, why, now=None: tried.append(why)); monkeypatch.setattr(SH, "_put", lambda r: ends.append(r["status"])); monkeypatch.setattr(SP, "frame_zero", lambda *a: 1 / 0)
    assert issubclass(ST.Unjudged, ST.Held); r = STR._ends("SH1", "OLD1", NOW, str(ST.Unjudged({})), {"id": "SH1"}, "HELD", {"held": True}); assert r["held"] and not tried[0].startswith("held") and ST.UNJUDGED in ends[0]
