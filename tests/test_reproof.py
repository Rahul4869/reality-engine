"""Desk, 22 Dec 2026 (models, point 3): the paid proofs follow the models by themselves. A newer model is proven BESIDE the proven one and both change together;
a proven model its maker stops serving is replaced and its proof started once by the pipeline. No key, no network, no money, no workflow."""
import datetime as dt, json, os, runpy, sys
import pytest, yaml
from whatifs import builds as BLD, core, drift as DR, filmjudge as FJ, manage as MG, models as M, publicdoor as DOOR, stillsproof as SPF, topicgate as TG
from tests.test_short_fixes import _drift_on, _tab, _models_tab, _cards      # noqa: F401 (_drift_on: the drift switched on)
from tests.test_k2_losses import _proven
from tests.test_models_22dec import world, _google, _sec, _st, _tested, BETTER, PRO, FLASH, HELIUM, NEON, CARBON, D, G      # noqa: F401 (world is a fixture)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LITHIUM, H = G + "lithium", dt.timedelta(hours=1)      # a cheaper line: its stills proof fits Rs 55 (at Helium's price it does not)
ROLE_OF = {"door": "gem_pro", "stills": "gem_flash"}


@pytest.fixture
def desk(world, monkeypatch):
    """The live Sheet with both proofs standing, his pipeline running, GitHub faked: d.sent = the workflows started, d.live = GitHub's list of runs."""
    from whatifs import reproof as RP
    world.google = _google(more=_sec(LITHIUM, "$0.70", "$3.50")); world.sent = []; world.live = []; world.asked = []
    for m in (FJ, SPF, TG): monkeypatch.setattr(m, "iso", lambda t=None: world.day.strftime("%Y-%m-%dT%H:%M:%SZ"))
    monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs=None, **k: world.sent.append((wf, dict(inputs or {}))) or True)
    monkeypatch.setattr(MG, "_gh", lambda path: {"workflow_runs": list(world.live)}); monkeypatch.setattr(M, "PROVING", {}); monkeypatch.setattr(DR, "_REVIVED", {})
    monkeypatch.delenv("JUDGE_MODEL", raising=False); core.set_setting("PAUSED", "FALSE")
    M._models = None; _proven(); assert DOOR.judge_ready()[0] is True
    world.tick = lambda: RP.tick(world.day); world.RP = RP
    return world


@pytest.fixture(autouse=True)
def _no_topic_run(monkeypatch):
    """H5 (23 Dec 2026): a topic gate that was never proven starts its own first proof; here only the two judges' proofs are counted (its tests: test_topicgate_advice_22dec.py)."""
    from whatifs import reproof as RP
    monkeypatch.setattr(RP, "_topic", lambda now: "")


def _at55():
    """His cell typed at Rs 55: what a bound that a proof does not fit does."""
    core.set_setting("STILLS_PROOF_MOST_INR", "55"); core.set_setting("STILLSCAP100_DONE", "stamped")


def _public(n):
    """n Shorts of ours seen public on YouTube."""
    core.store().append("Release_Sheet", [{"id": f"SHP{i}", "platform": "youtube", "native_id": f"v{i}", "sent": "{}", "ts": "2026-12-20T10:00:00Z"} for i in range(n)])


def _run(d, status, rupees=300.0, why="", topic=None, hours=2):
    """What the job calibrate.yml started last does: the model it was given, the run's own row (written by the run's own function), the job ends."""
    from whatifs import reproof as RP
    inp = d.sent[-1][1]; os.environ["JUDGE_MODEL"] = inp.get("model", ""); d.day += hours * H; M._models = None
    try:
        if inp["mode"] == "stills":
            assert RP.begin("stills_look"); row = SPF._tell(SPF.write_row(status, {}, rupees, why), 1)
        else:
            if RP.begin("topic_gate") and topic: TG._tell(TG._write(topic, {}, {}, 4.0, "" if topic == "pass" else "its two runs do not agree"), True)
            assert RP.begin("film_judge"); row = FJ.write_row("D", status, 1.0, {}, rupees, why); FJ._tell(row, 1)
        return row
    finally: os.environ.pop("JUDGE_MODEL", None); M.PROVING.clear(); M._models = None


def _ready(): M._models = None; return DOOR.judge_ready()
def _kinds(k): return [r for r in core.store().rows("Model_Changes") if r.get("kind") == k]
def _said(word): return [r for r in core.store().rows("Owner_Actions") if word in str(r.get("text"))]


def _tested_and_waiting(d, monkeypatch, ids=(PRO, FLASH, HELIUM), role="gem_pro"):
    """A newer model passed its shadow test while five Shorts are public: it waits for the proof, nothing has moved."""
    ran = []; _tested(monkeypatch, BETTER, ran); d.see(list(ids)); DR.advance(d.day)
    return ran


# ------------------------------------------------------------------ (a) a newer model: proven beside the one in use, then both change together
def test_no_upgrade_proof_before_five_shorts_are_public(desk, monkeypatch):
    _public(4); ran = _tested_and_waiting(desk, monkeypatch); desk.tick()
    assert ran == [] and desk.sent == [] and _models_tab()["gem_pro"] == PRO and _ready()[0]              # no paid test of a move that cannot be made
    _public(5); DR.advance(desk.day)
    assert ("gem_pro", HELIUM) in ran and _st("gem_pro")["state"] == "proof" and _models_tab()["gem_pro"] == PRO, _st("gem_pro")      # RED: held for ever


def test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together(desk, monkeypatch):
    _public(5); _tested_and_waiting(desk, monkeypatch); assert _models_tab()["gem_pro"] == PRO and _ready()[0] and desk.sent == []
    desk.tick(); assert desk.sent == [("calibrate.yml", {"form": "D", "mode": "door", "model": HELIUM})]
    for _ in range(3): desk.day += H; desk.tick()
    assert len(desk.sent) == 1                                                                            # it is asked once
    row = _run(desk, "pass", hours=0); assert row["feature"] != FJ.FEATURE and json.loads(row["evidence"])["model"] == HELIUM
    assert _ready()[0] and _models_tab()["gem_pro"] == PRO and not _said("film judge was checked")        # not a day without a judge; no line about a judge that did not change
    desk.tick()
    assert _models_tab()["gem_pro"] == HELIUM and _ready()[0], _ready()                                   # the model and its proof, together
    assert _st("gem_pro")["state"] == "settled" and not _kinds("proof_fell")
    c = _cards("text_model_switch"); assert len(c) == 1 and "same paid proof" in c[0]["text"] and "no Short" not in c[0]["text"], c
    n = len(core.store().rows("Feature_Ledger")); desk.tick(); assert len(core.store().rows("Feature_Ledger")) == n and len(desk.sent) == 1


def test_his_go_back_brings_the_older_model_and_its_own_proof_back(desk, monkeypatch):
    _public(5); _tested_and_waiting(desk, monkeypatch); desk.tick(); _run(desk, "pass"); desk.tick(); assert _models_tab()["gem_pro"] == HELIUM
    DR._go_back(_cards("text_model_switch")[0], "BACK gem_pro")
    assert _models_tab()["gem_pro"] == PRO and _ready()[0] and not _kinds("proof_fell"), _ready()


def test_a_newer_model_that_fails_the_proof_is_never_taken_and_nothing_stops(desk, monkeypatch):
    _public(5); _tested_and_waiting(desk, monkeypatch); desk.tick(); _run(desk, "fail"); desk.tick()
    assert _models_tab()["gem_pro"] == PRO and _ready()[0] and HELIUM in _st("gem_pro")["rejected"] and not _said("did not pass")
    desk.see([PRO, FLASH, HELIUM], day=desk.day + 7 * D); DR.advance(desk.day); desk.tick(); assert len(desk.sent) == 1


def test_at_most_one_upgrade_proof_a_month_over_both_judges(desk, monkeypatch):
    core.set_setting("ONE_CHANGE_ON", "FALSE")      # moved by design (SAFECHANGE 2): two changes within four weeks is not this test's matter; the second waits: tests/test_safechange_book.py
    _public(5); _tested_and_waiting(desk, monkeypatch, ids=(PRO, FLASH, HELIUM, LITHIUM)); states = {r: _st(r)["state"] for r in ("gem_pro", "gem_flash")}
    assert states == {"gem_pro": "proof", "gem_flash": "proof"} and _st("gem_flash")["cand"] == LITHIUM, DR._tstate()
    for _ in range(3): desk.tick(); desk.day += H
    first = ROLE_OF[desk.sent[0][1]["mode"]]; assert len(desk.sent) == 1; _run(desk, "pass"); desk.tick()
    for _ in range(3): desk.day += D; desk.tick()
    assert len(desk.sent) == 1 and _ready()[0]
    desk.day = dt.datetime(2027, 1, 1, 7, 0, tzinfo=dt.timezone.utc); desk.tick()
    assert len(desk.sent) == 2 and ROLE_OF[desk.sent[1][1]["mode"]] != first


def test_a_proof_that_cannot_fit_its_bound_is_never_started_and_its_test_never_paid(desk, monkeypatch):
    """The stills proof at $1.50 / $7.50 needs about Rs 96; at a bound of Rs 55 (his own figure here; the default is 100 since 22 Dec, tests/test_stillsbound_22dec.py): the look stays on its model, and nothing is spent."""
    _at55()
    _public(5); ran = _tested_and_waiting(desk, monkeypatch); desk.tick()
    assert not [x for x in ran if x[0] == "gem_flash"] and _models_tab()["gem_flash"] == FLASH and not [s for s in desk.sent if s[1]["mode"] == "stills"]
    monkeypatch.setattr(FJ, "_ours", lambda st: [(f"SHO{i}", f"d{i}", "", "[]") for i in range(4)])      # four films of ours, as the last run had
    assert desk.RP.fits("gem_flash", LITHIUM, core.S("STILLS_PROOF_MOST_INR", float)) and not desk.RP.fits("gem_flash", HELIUM, core.S("STILLS_PROOF_MOST_INR", float))
    assert desk.RP.fits("gem_pro", HELIUM, 600) and desk.RP.fits("gem_pro", NEON, 600) and not desk.RP.fits("gem_pro", HELIUM, 200)


def test_the_topic_gate_of_a_candidate_is_kept_apart_and_counts_where_the_gate_is_in_force(desk, monkeypatch):
    TG._write("pass", {}, {}, 4.0); assert TG.ready()[0]
    _public(5); _tested_and_waiting(desk, monkeypatch); desk.tick(); _run(desk, "pass", topic="fail")
    assert TG.ready()[0] and _ready()[0] and not _said("topic gate was checked")                          # RED without a row of its own: the gate in force would have shut
    desk.tick(); assert _models_tab()["gem_pro"] == PRO and HELIUM in _st("gem_pro")["rejected"]          # it would judge the topics too


# ------------------------------------------------------------------ (b) the maker stops serving a proven model
def _gone(d, monkeypatch, ids, dead, role="gem_pro"):
    """Google answers 'not found' for the model in use; the other ids answer."""
    d.see(list(ids)); monkeypatch.setattr(DR, "_answers", lambda r, mid: (d.asked.append(mid), (False, "RuntimeError: Gemini 404: no longer available") if mid in dead else (True, ""))[1])
    M._refresh_models(role); M._models = None


def test_a_judge_its_maker_retires_is_replaced_and_its_proof_started_once(desk, monkeypatch):
    _gone(desk, monkeypatch, [FLASH, HELIUM, NEON], dead=(PRO,)); assert _models_tab()["gem_pro"] == HELIUM and not _ready()[0]
    assert "starts that proof by itself" in _cards("text_model_switch")[0]["text"] and "does not start" not in _cards("text_model_switch")[0]["text"]
    desk.tick(); assert desk.sent == [("calibrate.yml", {"form": "D", "mode": "door", "model": HELIUM})], desk.sent      # before any public Short: this is no upgrade
    for _ in range(3): desk.day += H; desk.tick()
    assert len(desk.sent) == 1 and len(_said("has started")) == 1, _said("has started")                   # once, and one plain line
    row = _run(desk, "pass", hours=0); assert row["feature"] == FJ.FEATURE and _ready()[0]                # the model in use: the run's row is the door's
    for _ in range(3): desk.day += D; desk.tick()
    assert len(desk.sent) == 1 and not _cards("model_dead")


def test_a_failed_proof_tries_the_next_candidate_once_and_then_he_gets_one_card(desk, monkeypatch):
    _gone(desk, monkeypatch, [FLASH, HELIUM, NEON, CARBON], dead=(PRO,)); desk.tick(); _run(desk, "fail"); desk.tick()
    assert _models_tab()["gem_pro"] == NEON and [s[1]["model"] for s in desk.sent] == [HELIUM, NEON], desk.sent
    _run(desk, "fail")
    for _ in range(4):
        desk.tick(); desk.day += D
        for r in _cards("model_dead"): core.store().update("Owner_Actions", "id", r["id"], {"status": "EXPIRED"})      # closed: still told once
    assert len(desk.sent) == 2; c = _cards("model_dead"); assert len(c) == 1 and HELIUM in c[0]["text"] and NEON in c[0]["text"], c


def test_a_new_line_that_comes_after_the_card_is_proven_by_itself(desk, monkeypatch):
    """After 10 January nobody looks: the channel must not stay shut because two models failed once."""
    _gone(desk, monkeypatch, [FLASH, HELIUM], dead=(PRO,)); desk.tick(); _run(desk, "fail"); desk.tick(); assert len(desk.sent) == 1 and len(_cards("model_dead")) == 1
    _tested(monkeypatch, BETTER); desk.see([FLASH, HELIUM, NEON], day=desk.day + 30 * D); DR.advance(desk.day); assert _models_tab()["gem_pro"] == NEON, _st("gem_pro")
    desk.tick(); assert [s[1]["model"] for s in desk.sent] == [HELIUM, NEON]
    _run(desk, "pass"); desk.tick(); assert _ready()[0]


def test_a_run_that_never_wrote_its_row_counts_as_failed_and_one_that_refused_to_start_is_asked_once_more(desk, monkeypatch):
    _gone(desk, monkeypatch, [FLASH, HELIUM, NEON], dead=(PRO,)); desk.tick(); _run(desk, "fail", rupees=0.0, why="the money door said no")
    desk.tick(); assert len(desk.sent) == 1; desk.day += D + H; desk.tick(); assert [s[1]["model"] for s in desk.sent] == [HELIUM, HELIUM]      # Rs 0: no film was looked at
    desk.day += 3 * H; desk.tick(); assert len(desk.sent) == 2; desk.day += 2 * H; desk.tick()             # five hours, no row
    assert [s[1]["model"] for s in desk.sent] == [HELIUM, HELIUM, NEON]


def test_helium_may_take_the_look_at_the_pictures_too(desk, monkeypatch):
    """The owner's yes, 22 Dec 2026: Rs 100. RED at 55: "the proof does not fit the money it may use", and a retired Flash left the channel without its look."""
    desk.see([PRO, FLASH, HELIUM, NEON]); _public(5); assert DR.price_known(HELIUM) and DR.price_known(NEON); M._models = None
    assert desk.RP.may_upgrade("gem_flash", HELIUM, desk.day)[0] is True and desk.RP.fits("gem_flash", NEON, desk.RP.bound("gem_flash")) is False
    desk.day = dt.datetime(2027, 1, 12, 6, 0, tzinfo=dt.timezone.utc); _gone(desk, monkeypatch, [PRO, HELIUM], dead=(FLASH,), role="gem_flash"); desk.tick()
    assert desk.sent == [("calibrate.yml", {"form": "D", "mode": "stills", "model": HELIUM})] and not _cards("model_dead")
    _run(desk, "pass", rupees=75.0); desk.tick(); assert _models_tab()["gem_flash"] == HELIUM and DOOR.stills_proven()[0]


def test_a_stills_proof_starts_on_the_room_it_needs_not_on_its_whole_bound(desk, monkeypatch):
    desk.see([PRO, FLASH, HELIUM, LITHIUM]); assert DR.price_known(LITHIUM); monkeypatch.setattr(FJ, "run_bound", lambda: 60.0); assert desk.RP.money_says("gem_flash", LITHIUM)[0] is True and desk.RP.money_says("gem_flash", HELIUM)[0] is False


def test_a_stills_model_that_is_gone_with_no_other_the_bound_can_prove_is_told_once(desk, monkeypatch):
    _at55()
    _gone(desk, monkeypatch, [PRO, HELIUM], dead=(FLASH,), role="gem_flash"); assert _models_tab()["gem_flash"] == HELIUM
    for _ in range(3): desk.tick(); desk.day += D
    c = _cards("model_dead"); assert desk.sent == [] and len(c) == 1 and "Rs 55" in c[0]["text"], c
    assert desk.RP.fits("gem_flash", LITHIUM, 55); core.store().replace("Owner_Actions", [])


def test_a_dear_first_choice_gives_way_to_one_the_bound_can_prove(desk, monkeypatch):
    _at55()
    _gone(desk, monkeypatch, [PRO, HELIUM], dead=(FLASH,), role="gem_flash"); assert _models_tab()["gem_flash"] == HELIUM
    monkeypatch.setattr(DR, "_answers", lambda r, mid: (True, "")); from tests.test_short_fixes import _live
    _live(monkeypatch, [PRO, HELIUM, LITHIUM], claude=desk.base, said=desk.paid); desk.tick()
    assert _models_tab()["gem_flash"] == LITHIUM and desk.sent == [("calibrate.yml", {"form": "D", "mode": "stills", "model": LITHIUM})]


def test_a_look_that_meets_not_found_sets_the_replacement_going(desk, monkeypatch):
    """The film judge and the stills look ask Google directly: a 404 there never reached the road that replaces a model."""
    class R: status_code, text = 404, "models/x is no longer available"
    desk.see([FLASH, HELIUM]); monkeypatch.setattr(M.requests, "post", lambda *a, **k: R()); monkeypatch.setenv("GEMINI_KEY", "x")
    monkeypatch.setattr(DR, "_answers", lambda r, mid: (mid != PRO, "" if mid != PRO else "Gemini 404: not found"))
    with pytest.raises(RuntimeError): M._gemini("gem_pro", "s", "p", 10, 0.0, False, True)
    assert _models_tab()["gem_pro"] == PRO; desk.tick()
    assert _models_tab()["gem_pro"] == HELIUM and len(_kinds("proof_fell")) == 1


def test_a_proven_model_that_left_its_makers_list_is_asked_and_replaced(desk, monkeypatch):
    monkeypatch.setattr(DR, "_answers", lambda r, mid: (desk.asked.append(mid), (False, "Gemini 404: not found") if mid == PRO else (True, ""))[1])
    desk.see([FLASH, HELIUM]); assert desk.asked[:1] == [PRO] and _models_tab()["gem_pro"] == HELIUM and len(_kinds("proof_fell")) == 1
    desk.asked.clear(); desk.see([FLASH, HELIUM, NEON]); assert _models_tab()["gem_pro"] == HELIUM


def test_a_proven_model_missing_from_the_list_that_still_answers_stays(desk, monkeypatch):
    monkeypatch.setattr(DR, "_answers", lambda r, mid: (True, "")); desk.see([FLASH, HELIUM]); assert _models_tab()["gem_pro"] == PRO and _ready()[0]


# ------------------------------------------------------------------ (c) how it is started
def test_nothing_is_started_while_he_has_it_paused_and_a_pause_stops_the_job_itself(desk, monkeypatch):
    _gone(desk, monkeypatch, [FLASH, HELIUM], dead=(PRO,)); core.set_setting("PAUSED", "TRUE"); desk.tick(); assert desk.sent == []
    core.set_setting("PAUSED", "FALSE"); desk.tick(); assert len(desk.sent) == 1
    core.set_setting("PAUSED", "TRUE"); os.environ["JUDGE_MODEL"] = HELIUM; n = len(core.store().rows("Feature_Ledger"))
    try: assert desk.RP.begin("film_judge") is False and len(core.store().rows("Feature_Ledger")) == n    # he paused after the start: no look, no row
    finally: os.environ.pop("JUDGE_MODEL")
    core.set_setting("PAUSED", "FALSE"); desk.day += H; desk.tick(); assert len(desk.sent) == 2           # after his Resume it is started again


def test_his_own_start_runs_in_a_pause_as_ever(desk):
    core.set_setting("PAUSED", "TRUE"); assert desk.RP.begin("film_judge") and desk.RP.begin("topic_gate") and desk.RP.begin("stills_look") and M.PROVING == {}
    os.environ["JUDGE_MODEL"] = HELIUM; DR._put("gem_pro", x=1); core.set_setting("MODEL_PRICES", json.dumps({HELIUM: {"in": 1.5, "out": 7.5}}))
    try: assert desk.RP.begin("film_judge") and M.model("gem_pro") == HELIUM                              # typed by him: nobody else started it
    finally: os.environ.pop("JUDGE_MODEL")


def test_never_twice_at_once_and_never_blind(desk, monkeypatch):
    _gone(desk, monkeypatch, [FLASH, HELIUM], dead=(PRO,)); desk.live = [{"status": "in_progress"}]; desk.tick(); assert desk.sent == []
    def broken(path): raise RuntimeError("GitHub answered 502")
    monkeypatch.setattr(MG, "_gh", broken); assert not desk.tick() and desk.sent == []
    monkeypatch.setattr(MG, "_gh", lambda path: {"workflow_runs": [{"status": "completed"}]}); desk.tick(); assert len(desk.sent) == 1


def test_a_start_github_refuses_is_no_try(desk, monkeypatch):
    _gone(desk, monkeypatch, [FLASH, HELIUM], dead=(PRO,)); monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: False); desk.tick(); assert not _kinds("proof_start") and not _said("has started")
    monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs=None, **k: desk.sent.append((wf, inputs)) or True); desk.tick(); assert len(desk.sent) == 1 and len(_said("has started")) == 1


def test_the_months_money_door_is_asked_before_the_start(desk, monkeypatch):
    from whatifs import governor
    _gone(desk, monkeypatch, [FLASH, HELIUM], dead=(PRO,)); asked = []
    monkeypatch.setattr(governor, "extras_allowed", lambda est, kind="extra": (asked.append((round(est), kind)), (False, "growth allowance used"))[1])
    desk.tick(); assert desk.sent == [] and asked and asked[-1] == (600, "extra") and not _said("has started")
    monkeypatch.setattr(governor, "extras_allowed", lambda est, kind="extra": (True, "ok")); monkeypatch.setattr(governor, "month_spend_of", lambda p: 600.0)
    desk.tick(); assert desk.sent == []                                                                   # Rs 99 of the month's growth room are left: the set does not fit
    monkeypatch.setattr(governor, "month_spend_of", lambda p: 0.0); desk.tick(); assert len(desk.sent) == 1


def test_switched_off_the_pipeline_starts_no_proof(desk, monkeypatch):
    core.set_setting("PROOF_SELF_ON", "FALSE"); _public(5); ran = _tested_and_waiting(desk, monkeypatch); assert ran == []
    _gone(desk, monkeypatch, [FLASH, HELIUM], dead=(PRO,)); desk.tick(); assert desk.sent == [] and "does not start it by itself" in _cards("text_model_switch")[0]["text"]


def test_the_real_tick_starts_it_and_the_paused_tick_does_not(desk, monkeypatch, setting):
    from tests.test_m_judge_ready import _tick_dispatch
    _gone(desk, monkeypatch, [FLASH, HELIUM], dead=(PRO,)); sent = _tick_dispatch(monkeypatch, setting)
    setting("PAUSED", "TRUE"); MG.tick(); assert sent == []
    setting("PAUSED", "FALSE"); MG.tick(); assert [s for s in sent if s[0] == "calibrate.yml"] == [("calibrate.yml", {"form": "D", "mode": "door", "model": HELIUM})], sent


def test_the_workflow_hands_the_model_over_and_the_three_steps_ask_first(desk, monkeypatch, capsys):
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "calibrate.yml"), encoding="utf-8")); inp = wf[True]["workflow_dispatch"]["inputs"]
    assert inp["model"]["required"] is False and inp["model"]["default"] == "" and wf["jobs"]["calibrate"]["env"]["JUDGE_MODEL"] == "${{ inputs.model }}"      # never typed into a command line
    import signal; monkeypatch.setattr(signal, "signal", lambda s, h: None); monkeypatch.setattr(desk.RP, "begin", lambda kind: seen.append(kind) and False); seen = []
    n = len(core.store().rows("Feature_Ledger"))
    for name in ("filmjudge", "stillsproof", "topicgate"):
        monkeypatch.setattr(sys, "argv", [name, "calibrate", "D", "door"])
        with pytest.raises(SystemExit) as e: runpy.run_module("whatifs." + name, run_name="__main__")
        assert not e.value.code, name
    assert seen == ["film_judge", "stills_look", "topic_gate"] and len(core.store().rows("Feature_Ledger")) == n


def test_a_name_that_is_no_model_id_or_has_no_price_is_never_proven(desk, monkeypatch):
    for bad in ("x; rm -rf /", HELIUM + "9"):
        monkeypatch.setenv("JUDGE_MODEL", bad); assert desk.RP.begin("film_judge") is False and M.PROVING == {}


def test_a_dearer_judge_is_sized_at_its_own_price(desk):
    core.set_setting("MODEL_PRICES", json.dumps({PRO: {"in": 2, "out": 12}, NEON: {"in": 3, "out": 15}, HELIUM: {"in": 1.5, "out": 7.5}})); M._models = None; now = FJ._look_inr()
    M.PROVING["gem_pro"] = NEON; assert FJ._look_inr() == pytest.approx(1.5 * now)                         # RED: priced as the model in use: the run would stop half way, all paid
    M.PROVING["gem_pro"] = HELIUM; assert FJ._look_inr() == pytest.approx(now)


def test_a_size_that_cannot_be_read_waits_and_blames_no_model(desk, monkeypatch):
    _gone(desk, monkeypatch, [FLASH, HELIUM, NEON], dead=(PRO,)); real = FJ.bases
    monkeypatch.setattr(FJ, "bases", lambda folder=None: (_ for _ in ()).throw(ValueError("1 of 3 banked clips are missing"))); desk.tick()
    assert desk.sent == [] and _models_tab()["gem_pro"] == HELIUM and not _cards("model_dead")
    monkeypatch.setattr(FJ, "bases", real); desk.tick(); assert [s[1]["model"] for s in desk.sent] == [HELIUM]


def test_the_successor_is_sized_at_its_own_price_too(desk):
    core.set_setting("MODEL_PRICES", json.dumps({PRO: {"in": 2, "out": 12}, NEON: {"in": 3, "out": 15}})); M._models = None; now = FJ._look_inr()
    _tab(gem_pro=NEON, gem_flash=FLASH); M._models = None; assert FJ._look_inr() == pytest.approx(1.5 * now)


def test_a_model_is_never_rolled_back_to_one_its_maker_withdrew(desk, monkeypatch):
    _gone(desk, monkeypatch, [FLASH, HELIUM], dead=(PRO,)); assert _st("gem_pro")["prev"] == PRO
    DR.roll_back("gem_pro", "its closing look failed"); assert _models_tab()["gem_pro"] == HELIUM         # RED: back to an id Google answers 'not found' for


def test_the_months_figures_never_reach_the_public_log(desk, monkeypatch, capsys):
    from whatifs import governor
    monkeypatch.setenv("GITHUB_ACTIONS", "true"); _public(5); _tested_and_waiting(desk, monkeypatch)
    monkeypatch.setattr(governor, "extras_allowed", lambda est, kind="extra": (False, "growth allowance used (Rs 4321 of Rs 7000)")); capsys.readouterr(); desk.tick()
    assert "4321" not in capsys.readouterr().out and desk.sent == []


def test_a_judge_without_its_proof_comes_before_any_newer_model(desk, monkeypatch):
    _public(5); _tested_and_waiting(desk, monkeypatch, ids=(PRO, FLASH, HELIUM, LITHIUM)); assert _st("gem_pro")["state"] == "proof"
    monkeypatch.setattr(DR, "_answers", lambda r, mid: (True, "")); DR._put("gem_flash", reproof="2026-12-22T06:00:00Z", state="probation"); core.store().replace("Feature_Ledger", [r for r in core.store().rows("Feature_Ledger") if r["feature"] != DOOR.STILLS_PROOF])
    M._models = None; assert desk.RP.may_upgrade("gem_pro", HELIUM, desk.day)[1] == "a judge waits for its own proof first"      # the month's money goes to the judge the channel stands still for
    desk.tick(); assert [s[1]["mode"] for s in desk.sent] == ["stills"]


def test_a_newer_line_does_not_push_out_the_one_that_waits_for_its_proof(desk, monkeypatch):
    _public(5); _tested_and_waiting(desk, monkeypatch); desk.tick(); assert len(desk.sent) == 1
    monkeypatch.setattr(DR, "candidates", lambda role, *a, **k: [NEON] if role == "gem_pro" else []); desk.see([PRO, FLASH, HELIUM, NEON], day=desk.day + H)
    assert _st("gem_pro")["cand"] == HELIUM and _st("gem_pro")["state"] == "proof", _st("gem_pro")        # RED: the paid run's answer would have been lost


def test_after_the_card_a_later_model_is_proven_at_most_once_in_four_weeks(desk, monkeypatch):
    _gone(desk, monkeypatch, [FLASH, HELIUM, NEON, CARBON], dead=(PRO,)); desk.tick(); _run(desk, "fail"); desk.tick(); _run(desk, "fail"); desk.tick(); assert len(desk.sent) == 2
    DR.switch_text("gem_pro", CARBON, "its shadow test passed"); desk.day += 10 * D; desk.tick(); assert len(desk.sent) == 2
    desk.day += 19 * D; desk.tick(); assert len(desk.sent) == 3 and desk.sent[-1][1]["model"] == CARBON


def test_the_automatic_repair_never_merges_a_change_to_what_starts_a_paid_proof():
    from tools import repair as RP
    assert {"whatifs/drift.py", "whatifs/reproof.py"} <= set(RP.PROTECTED)
