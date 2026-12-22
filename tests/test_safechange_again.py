"""SAFECHANGE point 3 (22 Dec 2026): the first work of a new writer is looked at harder. While a writing or picture model is on trial, a Short the film judge
refuses counts against it (point 1), and its topic is made once more with the OLD model before it is given up - in the place the refused one left, at a Short's own money."""
import json
import pytest
from whatifs import core, drift as DR, models as M, shorts2 as SH, changes as CH, notify as NT, publicdoor as DOOR
from whatifs.core import iso
from tests.conftest import OLD_DRIFT
from tests import safechange_kit as K
from tests.safechange_kit import T0, D, OLD, NEW, G


class Stop(RuntimeError): pass


@pytest.fixture(autouse=True)
def road(fresh_store, monkeypatch):
    """A Short's run up to its writer: what the writer was given and which models answered then."""
    for k in OLD_DRIFT: core.set_setting(k, core.DEFAULTS[k][0])
    core.set_setting("PAUSED", "FALSE"); SH._STEPS_SEEN.clear(); seen = []; monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    monkeypatch.setattr(SH, "pick_topic", lambda order=None, now=None, fmt=None: {"premise": "a new topic", "origin": "bench"})
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, ""))                       # the judge is proven
    def write(topic, fmt, arch, ep, hist, **k):
        seen.append({"premise": topic["premise"], "fmt": fmt, "ep": ep, "opus": M.model("opus"), "hero": core.S("FAL_HERO_MODEL"), "hist": [h["id"] for h in hist]}); raise Stop("the test stops at the writer")
    monkeypatch.setattr(SH, "write", write); return seen


def refused(n=101, at=T0 + D, premise="What if the sea froze tonight?", **k):
    sid = K.short(n, at, False, **k); core.store().update("Specials", "id", sid, {"premise": premise, "format": "S1", "script": "one"}); return sid
def run(days, **k): M._models = None; return SH.run(force=True, publish=False, now=T0 + days * D, **k)
def last(): return core.store().rows("Specials")[-1]


def test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one(road, monkeypatch):
    K.before(); K.on_probation(monkeypatch); sid = refused(); run(3)
    assert [(s["premise"], s["fmt"], s["opus"]) for s in road] == [("What if the sea froze tonight?", "S1", OLD)] and sid not in road[0]["hist"]      # not held as a copy of the one refused
    assert K.in_use("opus") == NEW and M.model("opus") == NEW                                   # in that one run alone: the new one stays on trial
    assert json.loads(last()["steps"])["again_of"] == sid
    run(6); assert road[1]["premise"] == "a new topic" and road[1]["opus"] == NEW               # once, never again


def test_the_second_one_is_not_made_a_third_time_and_says_nothing_about_the_new_model(road, monkeypatch):
    K.before(); K.on_probation(monkeypatch); refused(); K.short(102, T0 + 3 * D, False, steps={"file": "1", "again_of": "SH0101", "old": "opus"}); run(6)
    assert road[0]["premise"] == "a new topic"
    c = CH.on_trial(T0 + 6 * D)[0]; assert CH.read(c, CH.shorts())["judge"]["n"] == 1


def test_only_a_writer_or_a_picture_maker_on_trial_gets_this(road, monkeypatch):
    refused(); run(3); assert road[-1]["premise"] == "a new topic"                              # nothing is on trial: a refused topic is given up, as before
    K.on_probation(monkeypatch, role="gem_pro", old=G + "a-pro", new=G + "b-pro"); refused(103, T0 + 2 * D); run(4)
    assert road[-1]["premise"] == "a new topic"                                                 # a new JUDGE refused it: the milder old one is never asked for a second opinion


def test_a_new_clip_makers_refused_short_is_made_by_the_old_maker(road, monkeypatch):
    from whatifs import steward as STW
    core.set_setting("FAL_HERO_MODEL", "m/a"); core.set_setting("PRICE_KLING_USD", "0.42"); monkeypatch.setattr(STW, "iso", lambda *a: iso(T0)); STW.switch("hero", {"id": "m/b", "usd": 0.3}, "tested better (8 vs 6)")
    refused(); run(3)
    assert road[0]["hero"] == "m/a" and core.S("FAL_HERO_MODEL") == "m/b" and core.S("PRICE_KLING_USD", float) == 0.3
    assert next(r["value"] for r in core.store().rows("Settings") if r["key"] == "FAL_HERO_MODEL") == "m/b"      # the Sheet's own cell was never touched


def test_an_order_of_a_winner_goes_first(road, monkeypatch):
    K.on_probation(monkeypatch); refused(); monkeypatch.setattr(SH, "order_due", lambda now=None: {"video_key": "SHX", "premise": "p"}); from whatifs import ladder as LAD
    monkeypatch.setattr(LAD, "order_tried", lambda *a, **k: None); monkeypatch.setattr(SH, "pick_topic", lambda order=None, now=None, fmt=None: {"premise": "the winner", "origin": "breakout", "follow_of": "SHX"})
    run(3); assert road and road[0]["premise"] == "the winner" and road[0]["opus"] == NEW


def test_an_old_model_that_no_longer_answers_never_costs_the_new_one_its_place(road, monkeypatch):
    K.on_probation(monkeypatch); c = CH.on_trial(T0 + D)[0]; CH.use_old(c)
    try:
        assert M.model("opus") == OLD
        assert DR.report_failure("opus", RuntimeError("Claude 404: model not found")) is None and K.in_use("opus") == NEW and DR._tstate()["opus"]["state"] == "probation"
        assert M.model("opus") == NEW                                                           # and the Short goes on with the one in use
    finally: CH.use_old(None)


def test_a_404_of_the_old_model_is_answered_by_the_one_in_use(road, monkeypatch):
    from tests.test_short_fixes import _live
    said = _live(monkeypatch, claude=[{"id": NEW, "created_at": "2027-01-01T00:00:00Z"}], dead={OLD}); K.on_probation(monkeypatch); monkeypatch.setattr(M.time, "sleep", lambda s: None)
    CH.use_old(CH.on_trial(T0 + D)[0]); n = len(K.cards())
    try: M.ask("opus", "s", "p", want_json=False, max_tokens=50)
    finally: CH.use_old(None)
    assert said[:2] == [OLD, NEW] and K.in_use("opus") == NEW and DR._tstate()["opus"]["state"] == "probation" and len(K.cards()) == n, said


def test_the_last_refused_topic_gets_its_second_try_after_the_new_model_went_back_too(road, monkeypatch):
    K.on_probation(monkeypatch); sid = refused(); c = CH.on_trial(T0 + 2 * D)[0]; DR.roll_back("opus", "x"); CH.close(c, "went back", T0 + 2 * D); run(3)
    assert road[0]["premise"] == "What if the sea froze tonight?" and road[0]["opus"] == OLD and json.loads(last()["steps"])["again_of"] == sid


def test_a_short_that_waited_for_its_voice_goes_on_with_the_old_maker(road, monkeypatch):
    K.on_probation(monkeypatch); refused(); row = {"id": "SH202701070600", "steps": json.dumps({"again_of": "SH0101", "old": "opus"})}
    assert CH.second_try(T0 + 4 * D, row)["change"]["role"] == "opus"


def test_switched_off_a_refused_topic_is_given_up_as_before(road, monkeypatch):
    core.set_setting("OLD_MODEL_RETRY_ON", "FALSE"); K.on_probation(monkeypatch); refused(); run(3); assert road[0]["premise"] == "a new topic"


# ---- G3 (22 Dec 2026): joined with the launch slate, the hits and the trial Short, which this branch did not know
def _slate(monkeypatch, sid): monkeypatch.setattr(SH, "pick_topic", lambda order=None, now=None, fmt=None: {"premise": "the launch topic", "origin": "slate", "slate_id": sid, "first_sentence": "What if the sea froze?", "refused": "too slow"})


def test_a_refused_launch_topic_comes_back_by_its_own_road_and_only_the_model_is_the_old_one(road, monkeypatch):
    """Made as a bench topic it would lose its fixed first sentence, its facts, the man's clothes and its count of two noes."""
    K.before(); K.on_probation(monkeypatch); sid = refused(); core.store().update("Specials", "id", sid, {"slate": "L2"}); _slate(monkeypatch, "L2"); run(3)
    assert [(s["premise"], s["opus"]) for s in road] == [("the launch topic", OLD)] and json.loads(last()["steps"])["again_of"] == sid and last()["slate"] == "L2"
    run(6); assert road[1]["opus"] == NEW                                                       # once


def test_while_another_launch_topic_is_due_the_refused_one_waits_and_nothing_of_it_is_noted(road, monkeypatch):
    K.before(); K.on_probation(monkeypatch); sid = refused(); core.store().update("Specials", "id", sid, {"slate": "L2"}); _slate(monkeypatch, "L1"); run(3)
    assert road[0]["opus"] == NEW and "again_of" not in json.loads(last().get("steps") or "{}")
    _slate(monkeypatch, "L2"); run(6); assert road[1]["opus"] == OLD and json.loads(last()["steps"])["again_of"] == sid


def test_a_hits_follow_up_goes_first_and_the_trial_short_never_takes_this_road(road, monkeypatch):
    K.on_probation(monkeypatch); sid = refused(); monkeypatch.setattr(SH, "planned_follow", lambda now=None: {"video_key": "SHX", "premise": "p"})
    monkeypatch.setattr(SH, "pick_topic", lambda order=None, now=None, fmt=None: {"premise": "the hit's next" if order else "a new topic", "origin": "bench"}); run(3)
    assert road[0]["premise"] == "the hit's next" and road[0]["opus"] == NEW and "again_of" not in json.loads(last().get("steps") or "{}")
    monkeypatch.setattr(SH, "_slate_topic", lambda fmt: {"premise": "the trial", "origin": "slate", "slate_id": "L1", "first_sentence": "What if the sea froze?"}); from whatifs import looks as LK
    monkeypatch.setattr(LK, "ready", lambda *a: ""); monkeypatch.setattr(SH, "_budget_ok", lambda *a, **k: (True, "")); run(4, rehearse=True)
    assert road[1]["premise"] == "the trial" and road[1]["opus"] == NEW
    monkeypatch.setattr(SH, "planned_follow", lambda now=None: None); run(6); assert road[2]["premise"] == "What if the sea froze tonight?" and road[2]["opus"] == OLD      # its place was kept
