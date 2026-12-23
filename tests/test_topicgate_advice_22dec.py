"""Desk, 22 Dec 2026 (TOPS_BRIEF point 2; STALE_AFTER_JANUARY A2): THE TOPIC GATE, ONCE PROVEN, NEVER STOPS ALL MAKING. Proven and later not ready (its model moved, too
few of its pairs are left, a run that failed) it gives its word only, as before its first pass, until it is proven again - and the pipeline starts that proof by itself.
'The money door said no' is no fail. No key, no network, no money, no workflow."""
import json, os
import pytest, yaml
from whatifs import core, costguard as CG, drift as DR, models as M, publicdoor as PD, topicgate as TG
from tests.test_s1e_topic_gate import LINE, ROBLOX, TITLE, _bench, _calib, _model, _sc, _world
from tests.test_reproof import H, _drift_on, _gone, _kinds, _public, _ready, _run, _said, _tested_and_waiting, desk, world      # noqa: F401 (fixtures)
from tests.test_models_22dec import D, FLASH, HELIUM, PRO

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_never = lambda *a, **k: (_ for _ in ()).throw(AssertionError("a judge that is not in force is never paid"))


def _on(mid):
    """The model in use for the film judge (and so behind the topic gate) on tab Models."""
    st = core.store(); M._models = None
    if any(r.get("role") == "gem_pro" for r in st.rows("Models")): st.update("Models", "role", "gem_pro", {"model": mid})
    else: st.append("Models", [{"role": "gem_pro", "provider": "google", "model": mid, "chosen_at": core.iso()}])


def _other_model():
    """The gate's one pass was made on a model that is no longer the one in use."""
    core.store().update("Feature_Ledger", "episode_id", TG.CALIB_ID, {"evidence": json.dumps({"version": TG.version(), "model": "an-older-pro"})})


# ------------------------------------------------------------------ advice only while it is not ready
@pytest.mark.parametrize("how", ["a fail", "changed"])
def test_proven_and_not_ready_it_gives_its_word_only_on_every_road(monkeypatch, how, setting):
    from whatifs import shorthook as SHH, shorts2 as SH
    monkeypatch.setattr(PD, "judge_ready", lambda form=None: (True, "ready")); _calib("pass"); assert TG.in_force()
    _calib("fail") if how == "a fail" else _calib("pass", version="an older judge")
    assert TG.proven() and not TG.ready()[0] and not TG.in_force(); monkeypatch.setattr(TG, "_ask", _never)
    assert PD.may_start("short")[0] is True and not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "judge_void"]      # RED: "No Short or long video is made"
    assert TG.judge("p", LINE, "short", title=TITLE) == (TG.ADVICE, TG.UNPROVEN) and TG.judge("p", ROBLOX, "short", title=TITLE)[0] == TG.ADVICE
    _bench("your roblox house floods", "the ocean leaves"); assert SH.pick_topic()["premise"] == "your roblox house floods" and TG.bank("short") == []
    assert SHH.topic_held(_sc(LINE), "SHA1", {"premise": "p"}) == [] and TG.voice_guard(LINE, "SHA1") is None
    assert "topic_gate" not in [l["key"] for l in CG.lines("short", fmt="D")]                          # nothing it does not ask is planned
    _calib("pass"); assert TG.in_force(); _model(monkeypatch)
    assert TG.judge("p", ROBLOX, "short", title=TITLE)[0] == "fail" and "topic_gate" in [l["key"] for l in CG.lines("short", fmt="D")]      # proven again: it holds again


def test_an_old_card_that_says_nothing_is_made_is_closed(monkeypatch):
    from whatifs import notify as NT
    monkeypatch.setattr(PD, "judge_ready", lambda form=None: (True, "ready")); NT.send("judge_void", "No Short or long video is made", dedupe_key=PD.VOID_KEY + "|topic")
    _calib("pass"); _calib("fail"); assert PD.may_start("short")[0] and [r["status"] for r in core.store().rows("Owner_Actions")] == ["ANSWERED"]


# ------------------------------------------------------------------ the money door's no is no fail
def test_a_no_of_the_money_door_is_never_written_as_a_fail(monkeypatch):
    from whatifs import governor as G
    _calib("pass"); yes = G.extras_allowed; monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (False, "no room")); monkeypatch.setattr(TG, "_ask", _never)
    row = TG.calibrate(fetch=_never); ev = json.loads(row["evidence"])
    assert row["status"] == "void" and "money door" in ev["why"] and TG.ready()[0] and TG.in_force()   # nothing was looked at: the proof that stands, stands
    said = [r["text"] for r in core.store().rows("Owner_Actions")]; assert len(said) == 1 and "was not checked" in said[0] and "did not pass" not in said[0] and "No Short" not in said[0], said
    _calib("pass", version="an older judge"); TG.calibrate(fetch=_never); assert TG.ready() == (False, "the topic gate changed since its last calibration")      # nor is it a pass
    core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": TG.CALIB_ID, "stage": TG.STAGE, "feature": TG.CALIBRATED, "status": "pass", "evidence": json.dumps({"version": TG.version()})},
                                           {"ts": core.iso(), "episode_id": TG.CALIB_ID, "stage": TG.STAGE, "feature": TG.CALIBRATED, "status": "fail", "evidence": json.dumps({"version": TG.version(), "why": "the money door said no"})}])
    assert TG.ready()[0]                                                                              # one written as a fail before this job is read as what it was
    monkeypatch.setattr(G, "extras_allowed", yes)


def test_too_few_pairs_left_is_a_fail_that_stops_nothing(monkeypatch):
    monkeypatch.setattr(PD, "judge_ready", lambda form=None: (True, "ready")); _calib("pass"); T = TG.titles([i for p in TG.PAIRS for i in p]); [T.pop(p[1]) for p in TG.PAIRS[:4]]
    row = TG.calibrate(fetch=lambda ids: T); assert row["status"] == "fail" and not TG.in_force() and PD.may_start("short")[0]
    said = [r["text"] for r in core.store().rows("Owner_Actions")]; assert "only 11 of 15" in said[0] and "No Short" not in said[0] and "only notes" in said[0], said


# ------------------------------------------------------------------ its row names the model that was asked; its version does not move
def test_its_proof_holds_for_the_model_it_was_made_on(monkeypatch):
    _on("pro-a"); v = TG.version(); assert TG._model() == ""                                          # the role board_g has no model of its own on tab Models: the version cannot name it
    TG._write("pass", {}, {}, 4.0); assert TG.in_force() and json.loads(core.store().rows("Feature_Ledger")[-1]["evidence"])["model"] == "pro-a"
    _on("pro-b"); assert TG.version() == v and TG.ready() == (False, "the topic gate was proven on another model than the one in use") and not TG.in_force()      # RED: still in force, on a model nobody proved
    TG._write("fail", {}, {}, 4.0); assert not TG.in_force(); _on("pro-a"); assert TG.in_force()      # back on the first model: its own proof stands
    assert TG.version() == v


# ------------------------------------------------------------------ it joins the proofs and their self-start
def test_it_is_one_of_the_proofs_and_holds_no_model_by_itself(desk):
    assert DR.PROOFS["board_g"][0] == "topic_gate" and DR.PROOFS["board_g"][2] == "topic" and DR.proofs_on("board_g") == []
    TG._write("pass", {}, {}, 4.0); assert [p["proof"] for p in DR.proofs_on("board_g")] == ["topic_gate"] and [p["proof"] for p in DR.proofs_on("gem_pro")] == ["film_judge"]
    assert desk.RP.bound("board_g") <= 600.0


def test_the_pipeline_proves_it_again_by_itself_once_for_each_model(desk, monkeypatch):
    assert not TG.proven()                                                                          # its very first proof: test_its_very_first_proof_starts_by_itself
    TG._write("pass", {}, {}, 4.0); desk.tick(); assert desk.sent == []                              # in force
    _other_model(); assert not TG.in_force() and _ready()[0]
    for _ in range(4): desk.tick(); desk.day += D
    assert desk.sent == [("calibrate.yml", {"form": "D", "mode": "topic", "model": PRO})], desk.sent
    assert len([r for r in _kinds("proof_start") if r["role"] == "board_g"]) == 1 and not _said("No Short") and not _said("has started")      # nothing stops: nothing to tell him
    monkeypatch.setenv("JUDGE_MODEL", PRO); monkeypatch.setenv("JUDGE_MODE", "topic"); assert desk.RP.begin("topic_gate")
    TG._write("fail", {}, {}, 4.0, "its two runs do not agree")
    for _ in range(3): desk.day += 30 * D; desk.tick()
    assert len(desk.sent) == 1 and not TG.in_force() and _ready()[0]                                 # that model did not pass: its word stays advice, nothing is paid again
    _on(HELIUM); from tests.test_k2_losses import _proven; _proven(); desk.tick(); assert len(desk.sent) == 2 and desk.sent[1][1] == {"form": "D", "mode": "topic", "model": HELIUM}      # another model in use: once


def test_its_very_first_proof_starts_by_itself(desk):
    """H5 (23 Dec 2026): until now the first proof waited for a hand, and the gate held nothing. RED: no row at all - nothing was started."""
    desk.tick(); assert desk.sent == [("calibrate.yml", {"form": "D", "mode": "topic", "model": PRO})] and not TG.proven(), desk.sent
    for _ in range(3): desk.tick(); desk.day += H
    assert len(desk.sent) == 1                                                                       # once
    TG._write("fail", {}, {}, 4.0, "its two runs do not agree")
    for _ in range(3): desk.day += 30 * D; desk.tick()
    assert len(desk.sent) == 1 and not TG.in_force() and _ready()[0]                                 # a model that did not pass is not asked again, and nothing stops


def test_an_hour_without_titles_is_asked_again_after_a_day(desk, monkeypatch):
    TG._write("pass", {}, {}, 4.0); _other_model(); desk.tick(); assert len(desk.sent) == 1
    TG.calibrate(fetch=lambda ids: (_ for _ in ()).throw(RuntimeError("quota"))); row = core.store().rows("Feature_Ledger")[-1]
    core.store().update_where("Feature_Ledger", {"feature": TG.CALIBRATED, "status": row["status"]}, {"ts": DR.iso()}) if row["status"] != "pass" else None
    desk.day += 2 * H; desk.tick(); assert len(desk.sent) == 1                                       # not every half hour
    desk.day += D; desk.tick(); assert len(desk.sent) == 2                                            # RED: one bad hour of YouTube, and the gate was never proven again


def test_it_waits_for_money_a_pause_and_the_film_judge(desk, monkeypatch):
    from whatifs import governor
    TG._write("pass", {}, {}, 4.0); _other_model()
    core.set_setting("PAUSED", "TRUE"); desk.tick(); core.set_setting("PAUSED", "FALSE"); core.set_setting("PROOF_SELF_ON", "FALSE"); desk.tick(); core.set_setting("PROOF_SELF_ON", "TRUE")
    m = pytest.MonkeyPatch()      # undone by hand: the proof's serial runner knows no `context` (tests/test_v12_floor.py)
    try: m.setattr(governor, "extras_allowed", lambda *a, **k: (False, "no room")); desk.tick()
    finally: m.undo()
    try: m.setattr(PD, "judge_ready", lambda form=None: (False, "not ready")); desk.tick()
    finally: m.undo()
    assert desk.sent == []; desk.tick(); assert len(desk.sent) == 1
    core.set_setting("PAUSED", "TRUE"); monkeypatch.setenv("JUDGE_MODEL", PRO); monkeypatch.setenv("JUDGE_MODE", "topic"); assert desk.RP.begin("topic_gate") is False      # he paused after the start
    core.set_setting("PAUSED", "FALSE"); desk.day += D; desk.tick(); assert len(desk.sent) == 2


def test_a_newer_judge_takes_its_topic_proof_along(desk, monkeypatch):
    TG._write("pass", {}, {}, 4.0); _public(5); _tested_and_waiting(desk, monkeypatch); desk.tick(); _run(desk, "pass", topic="pass"); assert TG.in_force(); desk.tick()
    assert M.model("gem_pro") == HELIUM and TG.in_force()                                             # proven beside the model in use, in force the moment that model is
    for _ in range(3): desk.day += D; desk.tick()
    assert len(desk.sent) == 1


def test_after_a_forced_move_a_topic_gate_that_fails_does_not_keep_the_film_judge_out(desk, monkeypatch):
    TG._write("pass", {}, {}, 4.0); _gone(desk, monkeypatch, [FLASH, HELIUM], dead=(PRO,)); desk.tick(); assert desk.sent[-1][1]["model"] == HELIUM
    _run(desk, "pass", topic="fail"); desk.tick()
    assert _ready()[0] and PD.may_start("short")[0] and not TG.in_force() and len(desk.sent) == 1 and M.model("gem_pro") == HELIUM      # RED: the film judge's pass was thrown away and all making stopped
    assert not (DR._tstate().get("gem_pro") or {}).get("reproof") and not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "model_dead"]      # it is proven: no other model is tried, no card says it is not


def test_the_workflow_has_a_road_for_the_topic_gate_alone():
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "calibrate.yml"), encoding="utf-8")); steps = wf["jobs"]["calibrate"]["steps"]
    assert set(wf[True]["workflow_dispatch"]["inputs"]["mode"]["options"]) == {"door", "design", "stills", "topic"}
    runs = {n: next(s for s in steps if f"whatifs.{n} calibrate" in str(s.get("run"))) for n in ("stillsproof", "topicgate", "filmjudge")}
    does = lambda s, mode: eval(str(s["if"]).replace("inputs.mode", "mode").replace("&&", " and "), {}, {"mode": mode})
    assert {m: [n for n, s in runs.items() if does(s, m)] for m in ("door", "design", "stills", "topic")} == {"door": ["topicgate", "filmjudge"], "design": ["topicgate", "filmjudge"], "stills": ["stillsproof"], "topic": ["topicgate"]}
