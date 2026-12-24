"""GAP A, row 1 (24 Dec 2026): the free Claude credit ends on a day of its own, so the stories are written ahead on it in his pause too - the lane "story" alone, never his money, never past the day's room; each order is written three times
and the judge keeps the best one. Fake mode, a fixed clock, no keys."""
import json, re, sys
import pytest
from whatifs import cli, core, models as M, preprod as PP, storyshort as ST
from whatifs.org import finance as FIN
from tests.test_story_write import raw, asked      # noqa: F401 - a fixture
from tests.test_v12_v4c_2 import _open, _plant, NOW, LINE
from tests.test_row30_24dec import other, road, title      # noqa: F401 - a fixture: the lanes open, three places on the shelf

IN_PAUSE = [("PAUSED", "TRUE"), ("PAUSED_UNTIL", "2026-12-20T00:00:00Z")]
def pause(setting, key="PAUSED", value="TRUE"): setting(key, value); FIN.forget()


# ------------------------------------------------------------------ his pause
@pytest.mark.parametrize("key, value", IN_PAUSE)
def test_paused_and_a_credit_with_an_end_writes_ahead(road, setting, key, value):
    pause(setting, key, value); assert ST.ahead_due(NOW) and ST.write_ahead(NOW)["written"] == 3 and all(str(e).startswith("CRD-story-") for e in road.eps)

@pytest.mark.parametrize("cells", [{"CLAUDE_CREDIT_LINES": "[]", "CLAUDE_CREDIT_USD_MONTH": "0"}, {"CLAUDE_CREDIT_LINES": json.dumps([{"usd": 200, "from": "2026-12-01"}])}, {"CLAUDE_CREDIT_LINES": "", "CLAUDE_CREDIT_UNTIL": ""},
                                   {"CREDIT_TRUE_ZERO_OK": "FALSE"}, {"STORY_AHEAD_IN_PAUSE_ON": "FALSE"}, {"STORY_ON": "FALSE"}, {"CREDIT_WIDE_ON": "FALSE"}])
def test_paused_and_no_credit_that_ends_or_only_bought_money_or_the_cell_off_writes_nothing(road, setting, monkeypatch, cells):
    monkeypatch.setattr(ST, "STOCK_LEAST", 3)      # nothing lies ready: the month's own money would write one, but never in a pause
    [setting(k, v) for k, v in cells.items()]; pause(setting); assert not ST.ahead_due(NOW) and ST.write_ahead(NOW)["written"] == 0 and road.eps == []

@pytest.mark.parametrize("key, value", IN_PAUSE)
def test_no_other_lane_runs_in_a_pause(setting, monkeypatch, key, value):
    _open(setting, monkeypatch); pause(setting, key, value); ran = []
    for lane in [k for k in FIN.LANES if k != "story"]:
        assert FIN.wide_run(lane, 1, lambda: ran.append(lane), NOW) == ("closed", "the pipeline is paused"), lane
        with pytest.raises(M.LaneClosed, match="the pipeline is paused"): M.ask("writer", "s", "p", want_json=False, episode=f"CRD-{lane}-20261211-0")
    assert ran == [] and FIN.wide_why(NOW) == "the pipeline is paused" and not FIN.wide_open(NOW) and FIN.wide_day(NOW) == 0.0 and FIN.sweep(NOW) == []
    from whatifs import costguard as CG; assert "nothing is paid for them until they open, but the stories written ahead are." in CG.credit_line(NOW)["line"]
    assert FIN.wide_run("story", 1, lambda: "x", NOW) == ("ran", "x") and M.ask("writer", "s", "p", want_json=False, episode="CRD-story-20261211-0") is not None
    with pytest.raises(M.LaneClosed): M.ask("writer", "s", "p", want_json=False, episode="CRD-storyteller-20261211-0")      # the lane's own name, no longer one

def test_the_hourly_job_starts_in_a_pause_for_the_stories_alone(road, setting, monkeypatch, capsys):
    drafts = []; monkeypatch.setattr(PP, "_draft", lambda *a: drafts.append(a) or "yes"); monkeypatch.setattr(ST, "now_utc", lambda: NOW); pause(setting)
    def job(*argv): monkeypatch.setattr(sys, "argv", ["whatifs.cli", "preprod", *argv]); cli.main(); return capsys.readouterr().out.strip().splitlines()[-1]
    assert job("--check") == "yes"; job("--force"); assert len(ST.rows("ahead")) == 3 and job("--check") == "no" and drafts == []      # never the long video's draft, forced or not
    setting("STORY_AHEAD_N", "9"); setting("STORY_AHEAD_IN_PAUSE_ON", "FALSE"); n = len(road.eps); assert job("--check") == job() == "paused - nothing to do" and len(road.eps) == n and drafts == []

def test_the_clock_itself_starts_that_job_in_a_pause_and_only_for_the_stories(road, setting, monkeypatch):
    from whatifs import builds as BLD, quietday as QD
    sent = []; monkeypatch.setattr(BLD, "dispatch", lambda f, i, **k: sent.append(f) or True); monkeypatch.setattr(PP, "_draft", lambda *a: "yes"); monkeypatch.setattr(ST, "now_utc", lambda: NOW); pause(setting)
    QD.after("paused", NOW, NOW); assert sent == ["preprod.yml"]; setting("PREPROD_ASKED_AT", ""); setting("STORY_AHEAD_IN_PAUSE_ON", "FALSE"); QD.after("paused", NOW, NOW); assert sent == ["preprod.yml"]

def test_a_shut_channel_stops_the_stories_too(road, setting, monkeypatch, capsys):
    monkeypatch.setattr(ST, "now_utc", lambda: NOW); setting("CHANNEL_SHUT_AT", "2026-12-11T00:00:00Z|closed|"); assert not FIN.ahead_in_pause(NOW)
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "preprod"]); cli.main(); assert "paused - nothing to do" in capsys.readouterr().out and road.eps == [] and "ahead" not in PP.run()


# ------------------------------------------------------------------ the day's room, and the floor
def test_the_days_room_is_never_passed(road, setting, monkeypatch):
    est = core.S("STORY_AHEAD_EST_INR", float); setting("STORY_AHEAD_N", "30"); pause(setting); most = FIN.wide_day(NOW, "story"); n = []
    def write(ep, *a, **k): n.append(ep); _plant(ep, est, day="2026-12-11"); return dict(ST.read(other(len(n)))), []
    monkeypatch.setattr(ST, "write", write); got = ST.write_ahead(NOW); spent = est * len(n)
    assert got["written"] >= 1 and 0 < spent <= most and "no room" in got["why"] and len(n) == len(set(n)); assert ST.write_ahead(NOW)["written"] == 0 and est * len(n) == spent

def test_the_allowance_is_what_a_story_costs():
    from whatifs import storyrun as STR
    L = {x["key"]: x["inr"] for x in STR.lines([])}; need = sum(L.get(k, 0) for k in ("writing", "story_retell", "story_judge")); assert float(core.DEFAULTS["STORY_AHEAD_EST_INR"][0]) >= 1.5 * need      # two drafts, and the room for a second mend and the readers

def test_the_floor_does_not_hold_the_stories_back_on_a_line_that_ends_within_thirty_days(setting, monkeypatch):
    _open(setting, monkeypatch); assert FIN.wide_room(NOW, "story") == FIN.wide_room(NOW) + 2970 == 19800.0      # 20 days left
    long = [{"usd": 200, "from": "2026-12-10", "until": "2027-01-11"}]; setting("CREDIT_WINDOW_MAX_D", "40"); _open(setting, monkeypatch, long); assert FIN.wide_room(NOW, "story") == FIN.wide_room(NOW)      # 31 days left: it holds


# ------------------------------------------------------------------ three tries an order, and the best one is kept
def _tries(road, monkeypatch, *stories):
    left = list(stories)
    def write(ep, order, now, **k):
        x = left.pop(0)
        if isinstance(x, Exception): raise x
        return dict(ST.read(other(x[0]))), ["a note"] * x[1]
    monkeypatch.setattr(ST, "write", write); return left

def _best(road, says): road.say["jury"] = [says] if not callable(says) else [{}]; return road

def test_each_order_is_written_three_times_and_the_judge_keeps_the_best(road, setting, monkeypatch):
    setting("STORY_AHEAD_N", "1"); left = _tries(road, monkeypatch, (1, 0), (2, 5), (3, 5)); asks = []
    def ask(role, system, prompt, **k): asks.append((role, prompt, k["episode"])); return {"best": next(c for c in "ABC" if title(2) in prompt.split(f"FILM {c}")[1].split("FILM ")[0]), "why": "the end"}
    monkeypatch.setattr(M, "ask", ask); got = ST.write_ahead(NOW); assert got["written"] == 1 and left == [] and [r["title"] for r in ST.rows("ahead")] == [title(2)]
    assert len(asks) == 1 and asks[0][0] == "jury" and asks[0][2].startswith("CRD-story-") and all(title(i) in asks[0][1] for i in (1, 2, 3)) and "a note" not in asks[0][1]

@pytest.mark.parametrize("says", [{}, {"best": ""}, {"best": "Z"}, None, "B", RuntimeError("away")])
def test_a_judge_that_names_none_leaves_the_one_with_the_fewest_notes(road, setting, monkeypatch, says):
    setting("STORY_AHEAD_N", "1"); _tries(road, monkeypatch, (1, 2), (2, 0), (3, 1)); road.say["jury"] = [says]; ST.write_ahead(NOW); assert [r["title"] for r in ST.rows("ahead")] == [title(2)]

def test_one_order_is_one_story_also_when_a_try_is_refused_or_the_room_ends(road, setting, monkeypatch):
    setting("STORY_AHEAD_N", "1"); _tries(road, monkeypatch, ST.Held("again"), (2, 0), (3, 0)); assert ST.write_ahead(NOW)["written"] == 1 and len(ST.rows("ahead")) == 1
    setting("STORY_AHEAD_N", "3"); left = _tries(road, monkeypatch, (4, 0), (5, 0), (6, 0)); real = FIN.wide_run; k = []
    monkeypatch.setattr(FIN, "wide_run", lambda *a: k.append(1) or (("no room", "the day's share is used") if len(k) > 1 else real(*a))); got = ST.write_ahead(NOW)
    assert got["written"] == 1 and len(left) == 2 and ST.rows("ahead")[-1]["title"] == title(4) and "no room" in got["why"]      # what was paid for is kept

def test_his_idea_is_one_order_and_counted_once_when_no_try_of_it_stands(road, setting, monkeypatch):
    monkeypatch.setattr(ST, "ideas", lambda: [{"id": "sun", "idea": "one percent of the sun"}]); setting("STORY_AHEAD_N", "1"); _tries(road, monkeypatch, ST.Held("again"), ST.Held("again")); got = ST.write_ahead(NOW)
    assert got["written"] == 0 and "refused" in got["why"] and [r["id"] for r in ST.rows("idea")] == ["sun"]
    _tries(road, monkeypatch, (1, 0), (2, 0), (3, 0)); ST.write_ahead(NOW); assert json.loads(ST.rows("ahead")[0]["json"])["idea"] == "sun" and ST.open_idea() is None

def test_the_months_own_money_still_writes_one_story_once(road, setting, monkeypatch):
    from whatifs import storyrun as STR
    setting("CREDIT_TRUE_ZERO_OK", "FALSE"); FIN.forget(); monkeypatch.setattr(ST, "STOCK_LEAST", 3); monkeypatch.setattr(STR, "_pays", lambda *a: (True, "")); left = _tries(road, monkeypatch, (1, 0), (2, 0)); assert ST.write_ahead(NOW)["written"] == 1 and len(left) == 1
