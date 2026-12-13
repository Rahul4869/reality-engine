"""LONG L1 (COMPANY_AUDIT_L B1): the room's critic verdict acts BEFORE the picture money - the script gate's one rewrite takes a LIST of reasons (the
critic's verdict today); the final gate reads the stored verdict and calls no critic after the money is spent. Fake mode, no keys, no network."""
import datetime as dt, os, shutil
from whatifs import core, contract as CON, episode as EP, manage as MG, models as MD


def _verdict(hook):
    sc = {k: 8 for k in ("hook_strength", "curiosity_gap", "escalation", "unpredictable_answer", "science_plausible", "pacing_variety", "humour_cringe_free",
                         "originality_vs_recent", "policy_safe", "title_thumb_promise_kept", "sounds_human", "psychological_pull")}
    sc["hook_strength"] = hook
    return {"scores": sc, "verdict": "PASS" if hook >= 7 else "REVISE", "mean": round(sum(sc.values()) / len(sc), 2), "fixes": {"writer": "open on the danger"}}

def _start(monkeypatch, setting, hook, rewrite=None):
    """A production whose room critic gives `hook` for the hook (REVISE under 7), the repair loop on; what the rewrite, the cards, the picture step
    and every critic call saw."""
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    from whatifs import publish as PUB
    from whatifs.org import repairs as RP
    setting("REPAIR_LOOP_ON", "TRUE"); setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE")
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(V, "KokoroBackend", lambda blend: ToneVoice()); MG.setup(); core.set_setting("VOICE", "C")
    seen = {"rewrite": [], "card": [], "assets": 0, "critic": 0}
    monkeypatch.setattr(EP.ROOM, "critic", lambda spine, script, ctx, episode: _verdict(hook))
    real_rw, real_card, real_assets, real_ask = RP.rewrite, CON.owner_card, EP._assets, MD.ask
    monkeypatch.setattr(RP, "rewrite", lambda ep, slot, failed, est=0.0: (seen["rewrite"].append([f for f, _ in failed]), real_rw(ep, slot, failed, est) if rewrite is None else rewrite)[1])
    monkeypatch.setattr(CON, "owner_card", lambda ep, stage, failed, extra="", **k: (seen["card"].append((stage, [f for f, _ in failed], extra)), real_card(ep, stage, failed, extra, **k))[1])
    def assets(*a, **k): seen["assets"] += 1; return real_assets(*a, **k)
    monkeypatch.setattr(EP, "_assets", assets)
    def ask(role, *a, **k):
        if role == "critic" and "MEASURED CHECKS" in " ".join(map(str, a)) + str(k.get("prompt", "")) + str(k.get("system", "")): seen["critic"] += 1      # the final gate's own critic call (its prompt names the measured checks)
        return real_ask(role, *a, **k)
    monkeypatch.setattr(MD, "ask", ask)
    return seen

def _made(ep):
    slot = (core.now_utc() + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
    try: return EP.produce(slot, episode_id=ep)
    finally: shutil.rmtree(os.path.join(core.WORK, ep), ignore_errors=True)

def _row(ep): return next(e for e in core.store().rows("Episodes") if e["episode_id"] == ep)


def test_a_revise_verdict_is_written_once_more_at_the_script_gate_before_any_picture(monkeypatch, setting):
    seen = _start(monkeypatch, setting, 5); ep = "EP209905010900"; r = _made(ep)
    assert r.get("ok") is False and r.get("skipped") == "rewrite" and r["problems"] == ["contract:self_review"], r
    assert seen["rewrite"] == [["self_review"]] and seen["card"] == [] and seen["assets"] == 0, seen
    assert _row(ep)["status"] == "DROPPED", _row(ep)

def test_a_revise_verdict_below_the_bar_that_is_not_written_again_is_held_before_any_picture(monkeypatch, setting):
    seen = _start(monkeypatch, setting, 5, rewrite=False); ep = "EP209905020900"; r = _made(ep)
    assert r.get("held") is True and r["problems"] == ["contract:self_review"], r
    assert seen["card"] == [("script", ["self_review"], "No picture money was spent.")] and seen["assets"] == 0, seen
    assert _row(ep)["status"] == "HOLD_QC", _row(ep)

def test_a_revise_verdict_the_final_gate_passes_goes_on_and_no_critic_is_called_after_the_money(monkeypatch, setting):
    seen = _start(monkeypatch, setting, 6.5, rewrite=False); ep = "EP209905030900"; r = _made(ep)
    assert r.get("ok") and r.get("episode") == ep, r
    assert seen["rewrite"] == [["self_review"]] and seen["card"] == [] and seen["assets"] == 1 and seen["critic"] == 0, seen
    led = [x for x in core.store().rows("Feature_Ledger") if x.get("episode_id") == ep and x.get("feature") == "self_review"]
    assert [(x["stage"], x["status"]) for x in led] == [("final", "PASS")] and "the room's critic: REVISE" in led[0]["evidence"], led

def test_a_passing_verdict_makes_no_critic_call_at_the_final_gate(monkeypatch, setting):
    seen = _start(monkeypatch, setting, 8); ep = "EP209905040900"; r = _made(ep)
    assert r.get("ok") and seen["rewrite"] == [] and seen["critic"] == 0 and seen["assets"] == 1, (r, seen)

def test_the_self_review_is_read_from_the_stored_verdict_and_a_missing_one_never_holds():
    cr = CON.critique({"room": {"critic": _verdict(5)}}, "EPX")
    assert {k: cr[k] for k in ("hook", "humour", "accuracy")} == {"hook": 5.0, "humour": 8.0, "accuracy": 8.0} and cr["verdict"] == "REVISE" and "open on the danger" in cr["notes"]
    assert CON.p_critique({"critique": cr})[0] == CON.FAIL and CON.p_critique({"critique": CON.critique({"room": {"critic": _verdict(8)}}, "EPX")})[0] == CON.PASS
    for room in ({}, {"critic": {}}, {"critic": {"verdict": "REVISE"}}, None):
        assert CON.p_critique({"critique": CON.critique({"room": room}, "EPX")})[0] == CON.PASS, room      # REVIEW1 B3: was N/A - no stored verdict now runs the self-review of before once (the offline critic scores 7-8); one that cannot run FAILS (tests/test_review1_b.py)
