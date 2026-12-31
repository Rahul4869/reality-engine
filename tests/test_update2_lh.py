"""UPDATE2 LH (his order, 13 Dec 2026: every script's hook is scored before any money; under the bar it is rewritten, up to 3 tries): the long video's
hook lab writes and judges a FRESH set when a judged round chose no line - at most HOOK_TRIES rounds; the best round is kept and a line is applied only
when it reaches the bar, as before; after the last round the film goes on as before; HOOK_TRIES 1 = the one round of before. Fake mode."""
import inspect
from whatifs import core, hooks as HK, costguard as CG, episode as EP

SCRIPT = "## BEAT 1\n[calm] The Moon drifts closer to you every night.\n## BEAT 2\n[calm] Your tides climb the street.\n## BEAT 3\n[calm] By the end you hold your breath."
SPINE = {"premise": "What if the Moon came closer every night?"}


def _rounds(monkeypatch, totals, passing=False):
    """The judge gives every line of round k the total totals[k]; counts its calls."""
    calls = []
    def judge(script, cands, ask_fn, episode):
        v = totals[min(len(calls), len(totals) - 1)]; calls.append(v)
        return {c["id"]: {"clarity": v, "relevance": v, "curiosity": v, "promise_accuracy": v, "unsupported_claim": False, "note": "t"} for c in cands}
    monkeypatch.setattr(HK, "_judge", judge)
    if passing: monkeypatch.setattr(HK, "validate_line", lambda line, script: []); monkeypatch.setattr(HK, "stake", lambda line: True)
    return calls


def test_under_the_bar_three_rounds_at_most_and_the_best_round_is_kept(setting, monkeypatch):
    setting("HOOK_TRIES", "3"); calls = _rounds(monkeypatch, [5.0, 6.5, 6.0], passing=True)
    rec = HK.build_record(SCRIPT, SPINE, "EPLH1")
    assert calls == [5.0, 6.5, 6.0] and rec["rounds"] == 3 and rec["chosen_id"] is None, (calls, rec.get("rounds"))
    assert rec["candidates"][0]["total"] == 6.5 and "3 rounds" in rec["notes"][-1]                       # the best round's lines are the record
    out = HK.decide(rec, SCRIPT); assert out == SCRIPT and rec["status"] == "needs_human_choice"          # after the last round: as before, the film goes on


def test_a_round_that_reaches_the_bar_ends_the_loop_and_its_line_is_applied(setting, monkeypatch):
    setting("HOOK_TRIES", "3"); setting("HOOK_APPLY_MODE", "auto"); calls = _rounds(monkeypatch, [5.0, 9.0, 9.5], passing=True)
    rec = HK.build_record(SCRIPT, SPINE, "EPLH2")
    assert calls == [5.0, 9.0] and rec["rounds"] == 2 and rec["chosen_id"] is not None, (calls, rec)


def test_hook_tries_1_is_the_one_round_of_before_and_the_cost_line_counts_the_rounds(setting, monkeypatch):
    setting("HOOK_TRIES", "1"); calls = _rounds(monkeypatch, [5.0, 9.0], passing=True)
    rec = HK.build_record(SCRIPT, SPINE, "EPLH3")
    assert calls == [5.0] and "rounds" not in rec and rec["chosen_id"] is None
    lab = lambda: next(l for l in CG.lines("long") if l["key"] == "hook_lab")
    assert lab()["n"] == 1 and lab()["inr"] == core.S("HOOK_LAB_EST_INR", float)
    setting("HOOK_TRIES", "3"); assert lab()["n"] == 3 and lab()["inr"] == 3 * core.S("HOOK_LAB_EST_INR", float)


def test_the_loop_ends_before_any_voice_or_picture_and_the_fake_judge_passes_the_first_round(setting):
    setting("HOOK_TRIES", "3")
    src = inspect.getsource(EP)
    assert src.index("HOOKS.run_hooks(script") < src.index("narrate(voiced") and "HOOKS.build_record(" not in src      # the rounds run inside run_hooks
    film = ("## BEAT 1\n[calm] Eight billion people do it at exactly noon, and you are one of them.\n## BEAT 2\n[calm] The water starts to change colour. "
            "By noon, the coastline has moved.\n## BEAT 3\n[calm] Nobody has written that number down. You find out what happens to you.")      # the practice film's own words
    rec = HK.build_record(film, {"premise": "What if eight billion people did it at noon?"}, "EPLH4")    # the fakes as they are: one round
    assert rec["chosen_id"] is not None
    assert "rounds" not in rec, rec.get("notes")
