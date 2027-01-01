"""UPDATE2 H2 (his order, 13 Dec 2026 07:09 UTC): every Short's first line is scored by the hook lab's own judge BEFORE any voice, still or clip
is bought; under the bar (CONTRACT_HOOK_MIN_SCORE) the line alone is rewritten, at most SHORT_HOOK_TRIES times, the best one is kept and the Short
goes on - never held; a failed call never stops it ("hook not scored"); the score and the tries go on its row; switch off = yesterday's path. Fake mode."""
import datetime as dt
import time_machine
from whatifs import core, shorthook as SHH, shorts2 as SH, hooks as HK, models as M, notify as NT, costguard as CG
from whatifs.org import shortseat as SEAT

SC = {"title": "Your Sand Weighs A Mountain", "promise": "a grain of sand", "beats": [
    {"role": "hook", "line": "A grain of sand in your palm weighs a mountain."},
    {"role": "turn", "line": "Your hand drops through the floor."},
    {"role": "payoff", "line": "The sand keeps falling, and so does your palm."}]}


def _sc(): return {k: (list(dict(b) for b in v) if k == "beats" else v) for k, v in SC.items()}


def test_the_first_line_is_scored_before_any_voice_and_its_score_is_on_the_row(setting, monkeypatch):
    setting("SHORT_HOOK_SCORE_ON", "TRUE"); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    monkeypatch.setattr(SH, "pick_topic", lambda order=None, now=None, fmt=None: {"premise": "What if a grain of sand weighed as much as a mountain?"})
    seen = []; real = SHH.score
    monkeypatch.setattr(SHH, "score", lambda sc, ep: seen.append("score") or real(sc, ep))
    def voice(*a, **k): seen.append("voice"); raise RuntimeError("the test stops at the first spend")
    monkeypatch.setattr(SH, "voice", voice)
    SH.run(force=True, publish=False, now=core.now_utc())
    assert seen[:2] == ["score", "voice"], seen                                                      # scored, then the first money (the voice)
    row = [r for r in core.store().rows("Specials") if r.get("kind") == "short"][-1]
    assert float(row["hook_score"]) >= core.S("CONTRACT_HOOK_MIN_SCORE", float) and str(row["hook_tries"]) == "0", row      # the practice Short passes the fake judge


def test_under_the_bar_three_tries_at_most_and_the_best_line_is_kept(setting, monkeypatch):
    setting("SHORT_HOOK_SCORE_ON", "TRUE"); setting("SHORT_HOOK_TRIES", "3"); monkeypatch.setattr(SEAT, "script_issues", lambda *a, **k: [])      # THE ONE PR: ships 0 (the desk's ruling); 3 typed here
    scores = {SC["beats"][0]["line"]: 5.0, "one": 6.0, "two": 5.5, "three": 6.2}; asked = []
    monkeypatch.setattr(SHH, "score", lambda sc, ep: scores[SHH._first(sc)])
    monkeypatch.setattr(SHH, "rewrite", lambda sc, ep, fmt, was: asked.append(was) or ["one", "two", "three", "four"][len(asked) - 1])
    rec = {}; out = SHH.before_spend(_sc(), "A", "SHH1", [], rec)
    assert len(asked) == 3 and SHH._first(out) == "three" and rec == {"hook_score": 6.2, "hook_tries": 3}, (asked, rec)
    assert [b["line"] for b in out["beats"][1:]] == [b["line"] for b in SC["beats"][1:]]               # only the opening line is rewritten
    scores["two"] = 7.0; asked.clear(); rec = {}; out = SHH.before_spend(_sc(), "A", "SHH2", [], rec)
    assert len(asked) == 2 and SHH._first(out) == "two" and rec == {"hook_score": 7.0, "hook_tries": 2}      # at the bar: no more tries


def test_the_fake_path_under_the_bar_never_holds_and_a_failed_judge_never_stops_it(setting, monkeypatch):
    setting("SHORT_HOOK_SCORE_ON", "TRUE"); setting("SHORT_HOOK_TRIES", "3"); setting("CONTRACT_HOOK_MIN_SCORE", "9.5"); monkeypatch.setattr(SEAT, "script_issues", lambda *a, **k: [])
    rec = {}; out = SHH.before_spend(_sc(), "A", "SHH3", [], rec)                                      # the fake judge gives 8.62: under this bar every time
    assert rec["hook_tries"] == 3 and 8 < rec["hook_score"] < 9.5 and SHH._first(out) == SC["beats"][0]["line"], rec      # no line beat it: the writer's stays
    def boom(*a, **k): raise RuntimeError("quota")
    monkeypatch.setattr(HK, "_judge", boom); rec = {}; out = SHH.before_spend(_sc(), "A", "SHH4", [], rec)
    assert out == _sc() and rec == {"hook_score": SHH.NOT_SCORED, "hook_tries": 0}


@time_machine.travel(dt.datetime(2026, 12, 31, 12, tzinfo=dt.timezone.utc), tick=True)      # its rupees are December's: one call of the judge costs Rs 1.07 at Google's doubled prices of January 2027
def test_switch_off_is_yesterdays_path_and_the_cost_line_counts_the_worst_case(setting, monkeypatch):
    setting("SHORT_HOOK_SCORE_ON", "FALSE")
    def no_call(*a, **k): raise AssertionError("no call while the switch is off")
    monkeypatch.setattr(M, "ask", no_call); sc = _sc(); rec = {}
    assert SHH.before_spend(sc, "A", "SHH5", [], rec) is sc and rec == {}
    assert "short_hook_score" not in {l["key"] for l in CG.lines("short", fmt="A")}
    setting("SHORT_HOOK_SCORE_ON", "TRUE")
    ln = next(l for l in CG.lines("short", fmt="A") if l["key"] == "short_hook_score")      # THE ONE PR (the desk's ruling; pins moved by design): shipped, ONE judge call at its true price
    assert ln["n"] == 1 and abs(ln["inr"] - CG.hook_call_inr("judge")) < 0.01 and 0.3 < ln["inr"] < 0.6 and "short_hook_rewrite" not in {l["key"] for l in CG.lines("short", fmt="A")}, ln
    setting("SHORT_HOOK_TRIES", "3"); L = {l["key"]: l for l in CG.lines("short", fmt="A")}                                      # raised on his word: the worst case, true prices
    assert L["short_hook_score"]["n"] == 4 and L["short_hook_rewrite"]["n"] == 3 and 0.05 < CG.hook_call_inr("rewrite") < 0.3, L
