"""Row 22 of the open rows (23 Dec 2026): a long video's topic goes through the topic judge before any money is spent on it. The judge's word orders the pitches and stands beside each one; it holds
nothing, and it never moves a topic real viewers chose, his own topic or a promised one. Fake mode; no key, no money."""
import json

import pytest

from tests.test_s1e_topic_gate import _calib, _model
from tests.test_v811 import _bench_row
from tests.test_v12_ladder import _on, _quiet, _short
from whatifs import core, costguard as CG, manage as MG, room as ROOM, topicgate as TG

A, B, C = "What if your shadow lagged ten seconds behind you?", "What if the ocean stood still at noon?", "What if every mirror showed tomorrow?"
DRAW = {"strategies": {"family": "F09_space"}, "playbook": {}}
_never = lambda *a, **k: (_ for _ in ()).throw(AssertionError("a judge that is not in force is never paid"))


@pytest.fixture
def pick(monkeypatch, setting):
    """scout_and_pick with the bench A, B, C (best first): each call returns the pitches the Showrunner was given; `log` = the calls in their order."""
    setting("SETUP_FILLS_BENCH", "FALSE"); setting("LONG_TOPIC_JUDGE_ON", "TRUE"); MG.setup()
    core.store().append("Premise_Bench", [_bench_row(1, A, "9.0", "F06_nature"), _bench_row(2, B, "8.6", "F07_time"), _bench_row(3, C, "8.2", "F08_rules")])
    seen = {"log": []}; real = ROOM.ask; ask = TG._ask
    def showrunner(role, system, prompt="", *a, **k):
        seen["log"].append(role)
        if role == "showrunner": seen["system"] = system; seen["n"] = seen.get("n", 0) + 1
        return real(role, system, prompt, *a, **k)
    monkeypatch.setattr(ROOM, "ask", showrunner)
    fill = ROOM.P.fill
    def keep(t, **k):
        if "pitches" in k: seen["pitches"] = json.loads(k["pitches"])
        return fill(t, **k)
    monkeypatch.setattr(ROOM.P, "fill", keep)
    def go(ep="EPT1"): seen["spine"] = ROOM.scout_and_pick(dict(DRAW), ROOM.context(), ep); return [p["premise"] for p in seen["pitches"]]
    go.seen = seen; return go


def judge(monkeypatch, marks, log=None):
    """The judge in force; `marks` = {word of a title: its yeses} (7 for any other)."""
    _calib("pass"); assert TG.in_force(); calls = _model(monkeypatch, score=lambda c: next((n for w, n in marks.items() if w in c["title"].lower()), 7)); inner = TG._ask
    if log is not None: monkeypatch.setattr(TG, "_ask", lambda *a, **k: (log.append("judge"), inner(*a, **k))[1])
    return calls


def test_the_judge_orders_the_pitches_before_the_first_paid_step_and_holds_none(pick, monkeypatch):
    judge(monkeypatch, {"shadow": 3}, pick.seen["log"]); assert pick() == [B, C, A]
    assert pick.seen["log"].index("judge") < pick.seen["log"].index("showrunner") and [p["topic_judge"] for p in pick.seen["pitches"]] == ["passed", "passed", "not passed"]
    assert "topic_judge" in pick.seen["system"]                                      # the Showrunner is told what the word is
    rows = [json.loads(r["evidence"]) for r in core.store().rows("Feature_Ledger") if r.get("feature") == TG.VERDICT]; assert {(e["kind"], e["episode"]) for e in rows} == {("long", "EPT1")} and len(rows) == 3


def test_when_none_passes_a_topic_is_still_made(pick, monkeypatch):
    judge(monkeypatch, {"what": 2}); assert pick() == [A, B, C] and pick.seen["spine"]["premise"]


def test_not_proven_it_is_never_paid_and_its_free_word_puts_a_stay_away_topic_last(pick, monkeypatch):
    monkeypatch.setattr(TG, "_ask", _never); assert pick() == [A, B, C] and not any("topic_judge" in p for p in pick.seen["pitches"]) and "topic_judge" not in pick.seen["system"]
    core.store().update("Premise_Bench", "bench_id", "B1", {"premise": "What if the Titanic sailed past your window?", "headline": "What if the Titanic sailed past your window?", "status": "READY"})
    for b in ("B2", "B3"): core.store().update("Premise_Bench", "bench_id", b, {"status": "READY"})
    got = pick("EPT2"); assert got[-1].startswith("What if the Titanic") and len(got) == 3


def test_a_topic_real_viewers_chose_and_his_own_are_never_moved(pick, monkeypatch, setting):
    _quiet(monkeypatch); _on(setting); setting("JUDGED_ON", "FALSE"); won = "What if your street froze in one night?"; _short("SHA", won, 6, now=core.now_utc(), eng=400)
    from whatifs import ladder as LAD
    assert LAD.gate()[2]["id"] == "SHA"; calls = judge(monkeypatch, {"t sha": 1, "owner": 1}); assert pick()[0] == won and pick.seen["spine"]["premise"] == won
    assert len(calls) == TG.RUNS and not any("topic_judge" in p for p in pick.seen["pitches"]) and [r["status"] for r in core.store().rows("Feature_Ledger") if r.get("feature") == TG.VERDICT] == ["fail"]      # written down, no more
    setting("OWNER_NEXT_PREMISE", json.dumps({"premise": "What if the owner chose?", "headline": "What if the owner chose?", "brief_id": "OB1"})); assert pick("EPT2")[0] == "What if the owner chose?"


def test_a_video_pays_for_three_at_most_and_never_twice_for_one_topic(pick, monkeypatch):
    core.store().append("Premise_Bench", [_bench_row(4, "What if the wind kept every word you said?", "8.1", "F05_body"), _bench_row(5, "What if doors opened onto yesterday?", "8.0", "F04_society")])
    calls = judge(monkeypatch, {}); assert len(pick()) == 5 and len(calls) == TG.PICK_MOST * TG.RUNS
    for i in range(1, 6): core.store().update("Premise_Bench", "bench_id", f"B{i}", {"status": "READY"})
    calls.clear(); pick("EPT1"); assert len(calls) == 2 * TG.RUNS                    # the two it had not reached; the three judged before are free


def test_a_fault_of_the_judge_leaves_todays_order(pick, monkeypatch):
    _calib("pass"); monkeypatch.setattr(TG, "judge", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Sheets 503"))); assert pick() == [A, B, C]


def test_the_switch_and_the_estimate(pick, monkeypatch, setting):
    keys = lambda: [l["key"] for l in CG.lines("long")]; assert "topic_judge_long" not in keys(); judge(monkeypatch, {"shadow": 3}); assert "topic_judge_long" in keys()
    line = next(l for l in CG.lines("long") if l["key"] == "topic_judge_long"); assert line["inr"] == pytest.approx(TG.PICK_MOST * TG.EST_INR)
    setting("LONG_TOPIC_JUDGE_ON", "FALSE"); monkeypatch.setattr(TG, "_ask", _never); assert pick() == [A, B, C] and "topic_judge_long" not in keys()
