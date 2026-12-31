"""JOB 45 (desk, 20 Dec): M4 MOVED TO THE STILLS - one figure, one style checked on a Short's pictures before any clip, not on the finished film. The door is the
door row (passing on everything but design: filmjudge.door_minus_design) AND a passing stills proof row; film_verdict asks no design look and wants the Short's
own stills answer to be pass; the pair looks stop once the publish gate's verdict is decided. Offline (WI_FAKE=1), answers stubbed."""
import datetime as dt, itertools, json, os
import pytest
from whatifs import core, publicdoor as PD, filmjudge as FJ, shorts2 as SH
try: from whatifs import stillsproof as SPF          # new in this job: imported this way so each test on the previous commit fails on its own (red), not the file at collection
except ImportError: SPF = None
from tests.test_m4_design_look import RUN2_VERSION, RUN2_MODEL, RUN2_MARKS
from tests.test_s1d_joins import _made, _looks, YES, T0
from tests.s1j_kit import make_film

MAIN_VERSION = RUN2_VERSION          # filmjudge.version() on main before this job (4402e767), with the model run 2 was proven under: it must not move


def ledger(): return core.store().rows("Feature_Ledger")

def door(status="fail", marks=None, version=None):
    PD._put("JUDGE-D", PD.CALIBRATED, status, {"form": "D", "version": version or FJ.version(), "model": RUN2_MODEL, "marks": marks or RUN2_MARKS, "rupees": 177.19, "run": "1"})

def proof(status="pass", version=None):
    core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": PD.STILLS_EP, "stage": PD.STAGE, "feature": PD.STILLS_PROOF, "status": status,
                                            "evidence": json.dumps({"version": version or SPF.version(), "marks": {}, "rupees": 0, "run": "t"}), "promise": ""}])


# ---- version() DOES NOT MOVE ---------------------------------------------------------------------------------------------------------------------
def test_the_door_version_is_the_one_main_had_before_this_job(monkeypatch):
    monkeypatch.setattr(FJ, "_model", lambda: RUN2_MODEL)
    assert FJ.version() == MAIN_VERSION


# ---- ITEM 2: THE DOOR = THE DOOR ROW (BUT DESIGN) + A PASSING STILLS PROOF ROW -------------------------------------------------------------------------
def test_judge_ready_wants_a_stills_proof_row_beside_a_door_row_that_passes_but_for_design(monkeypatch):
    monkeypatch.setattr(PD, "LEGACY", False)
    door()                                                                                     # run 2's row: fails on M4's design part alone
    ok, why = PD.judge_ready("D"); assert ok is False and "stills look is not proven" in why
    proof(); ok, why = PD.judge_ready("D"); assert ok is True and "stills look is proven" in why, why
    assert PD.judge_ready()[0] is True                                                         # asked without a form: the newest door row's
    assert not [r for r in ledger() if r.get("feature") == FJ.DESIGN_FEATURE]                  # no film-level design row was needed


def test_the_door_stays_shut_on_a_stale_or_failing_proof_or_a_door_row_that_fails_more_than_design(monkeypatch):
    monkeypatch.setattr(PD, "LEGACY", False)
    door(); proof(version="000000000000"); assert PD.judge_ready("D") == (False, "the stills look changed since its proof")
    proof("fail"); assert PD.judge_ready("D") == (False, "the stills look's newest proof did not pass")
    proof(); assert PD.judge_ready("D")[0] is True
    door(marks=dict(RUN2_MARKS, M6="10/12 pairs to the pro, 0 to ours, 7/12 orders agree")); assert PD.judge_ready("D") == (False, "the film judge's newest calibration did not pass")
    door(version="111111111111"); assert PD.judge_ready("D") == (False, "the film judge changed since its last calibration")
    door("pass", marks=dict(RUN2_MARKS, M4="6/6 tops, 4/4 figure, 1/1 design")); assert PD.judge_ready("D")[0] is True


def test_the_stills_proof_version_moves_with_the_rule_the_lists_and_the_model(monkeypatch):
    v = SPF.version()
    monkeypatch.setattr(SH, "STILLS_RULE", SH.STILLS_RULE + " x"); assert SPF.version() != v; monkeypatch.undo()
    monkeypatch.setattr(SPF, "NEGATIVES", SPF.NEGATIVES[:-1]); assert SPF.version() != v; monkeypatch.undo()
    monkeypatch.setattr(SPF, "_model", lambda: "another"); assert SPF.version() != v


# ---- ITEM 2: film_verdict ASKS NO DESIGN LOOK; THE SHORT'S STILLS ANSWER MUST BE PASS ------------------------------------------------------------------
def _ready(monkeypatch):
    monkeypatch.setattr(PD, "LEGACY", False); door("pass", marks=dict(RUN2_MARKS, M4="6/6 tops, 4/4 figure, 1/1 design")); proof()

def _no_design(monkeypatch):
    asked = []; monkeypatch.setattr(FJ, "design_look", lambda *a, **k: asked.append(a) or {"design_changes": True, "why": "redrawn"}); return asked


def test_a_short_whose_stills_answer_failed_cannot_pass_and_buys_no_look(monkeypatch, tmp_path):
    _ready(monkeypatch); film = make_film(tmp_path / "f.mp4", 60, shot=1.6); asked = _no_design(monkeypatch)
    _made("SJ45F", film); PD.record_stills("SJ45F", "fail", {"noes": ["figure"], "inserts": []}); seen = _looks(monkeypatch, [YES], ["ours"])
    s, ev = FJ.film_verdict("SJ45F", "short")
    assert s == "fail" and ev["stills"] == "fail" and ev["remake"] is True and "figure is not drawn the same" in ev["why"] and "remake" in ev["why"]
    assert seen == [] and seen.pairs == [] and asked == []                                     # nothing bought: the stills answer is read for free
    assert PD.sweep(T0)["judged"] == [] or PD.verdict("SJ45F")[0] == "fail"


def test_a_void_or_missing_stills_answer_waits_and_counts_no_try(monkeypatch, tmp_path):
    _ready(monkeypatch); film = make_film(tmp_path / "f.mp4", 60, shot=1.6); _no_design(monkeypatch)
    _made("SJ45V", film); PD.record_stills("SJ45V", "void", {"why": "the look did not answer"}); seen = _looks(monkeypatch, [YES], ["ours"])
    s, ev = FJ.film_verdict("SJ45V", "short"); assert s == "void" and "stills answer is void" in ev["why"] and seen == [] and not PD._rows("SJ45V", FJ.TRIED)
    keep = PD.record_stills; PD.record_stills = lambda *a, **k: None          # a Short with no stills answer at all (the helper writes a pass)
    try: _made("SJ45N", film)
    finally: PD.record_stills = keep
    s, ev = FJ.film_verdict("SJ45N", "short"); assert s == "void" and "no answer on record" in ev["why"]
    for h in range(3): assert PD.sweep(T0 + dt.timedelta(hours=h))["judged"] == []
    assert PD.verdict("SJ45V")[0] == "void" and PD.waited_h("SJ45V") == 2.0                    # it waits as a void look does: its judged hours grow, the door's own end still comes


def test_a_short_with_a_passing_stills_answer_is_judged_with_no_design_look(monkeypatch, tmp_path):
    _ready(monkeypatch); film = make_film(tmp_path / "f.mp4", 60, shot=1.6); asked = _no_design(monkeypatch)
    _made("SJ45P", film); PD.record_stills("SJ45P", "pass", {}); seen = _looks(monkeypatch, [YES], ["ours"])
    s, ev = FJ.film_verdict("SJ45P", "short")
    assert s == "pass" and ev["stills"] == "pass" and asked == [] and len(seen.pairs) == 2 and ev["pair_looks"] == 2 and ev["chosen"] == "1/5"      # one pair won both orders: decided


def test_the_money_door_no_longer_holds_three_design_looks(monkeypatch, tmp_path):
    from whatifs import governor as G
    _ready(monkeypatch); film = make_film(tmp_path / "f.mp4", 60, shot=1.6); _no_design(monkeypatch)
    _made("SJ45M", film); PD.record_stills("SJ45M", "pass", {}); seen = _looks(monkeypatch, [YES], ["ours"])
    most = (FJ.LIVE_LOOKS + FJ.LIVE_THIRD) * FJ._worst_inr(60.0) + FJ.LIVE_PAIRS * FJ._worst_inr(60.0 + FJ.SECONDS)
    monkeypatch.setattr(G, "production_room_inr", lambda: most - 0.01); assert FJ.film_verdict("SJ45M", "short")[0] == "void" and seen == []
    monkeypatch.setattr(G, "production_room_inr", lambda: most); assert FJ.film_verdict("SJ45M", "short")[0] == "pass"


# ---- ITEM 4: THE PAIR LOOKS STOP ONCE THE VERDICT IS DECIDED - THE SAME VERDICT ON EVERY SEQUENCE ------------------------------------------------------
def test_early_stop_gives_the_full_verdict_on_every_answer_sequence():
    n = 2 * FJ.PUBLISH_TOPS; total = worst = 0
    for seq in itertools.product(("ours", "pro"), repeat=n):
        word, said, asked = PD.choice_early(lambda i: seq[i])
        full = FJ.publish_choice(list(seq))
        assert word == full[0], (seq, word, full)
        assert all(seq[i] == a for i, a in asked) and [i for i, _a in asked] == sorted(i for i, _a in asked)      # asked in order, each its own answer
        total += len(asked); worst = max(worst, len(asked))
    assert worst == n and abs(total / 2 ** n - 4.576) < 0.001          # worst case all 10; at a 50% choice rate 4.58 pair looks on average (every sequence equally likely)


def test_a_void_pair_look_holds_and_a_look_never_asked_never_changes_the_verdict():
    n = 2 * FJ.PUBLISH_TOPS
    for seq in itertools.product(("ours", "pro", None), repeat=n):
        if None not in seq: continue
        word, said, asked = PD.choice_early(lambda i: seq[i])
        if word == "hold": assert asked[-1][1] is None and all(a is not None for _i, a in asked[:-1])          # a void look ends it at once, as before
        else:                                                                                  # decided before any void look was reached: every answer it could have given leaves the verdict
            assert all(a is not None for _i, a in asked)
            holes = [i for i, x in enumerate(seq) if x is None]
            for fill in itertools.product(("ours", "pro"), repeat=len(holes)):
                s = list(seq)
                for i, f in zip(holes, fill): s[i] = f
                assert FJ.publish_choice(s)[0] == word


def test_a_lost_pair_buys_no_second_look_and_a_won_pair_ends_the_looks():
    assert [i for i, _a in PD.choice_early(lambda i: "pro")[2]] == [0, 2, 4, 6, 8]                 # each pair lost at its first look: its second is never bought - fail on 5 looks
    assert PD.choice_early(lambda i: "pro")[:2] == ("fail", "0/5")
    assert PD.choice_early(lambda i: "ours")[:2] == ("pass", "1/5") and len(PD.choice_early(lambda i: "ours")[2]) == 2
    assert FJ.PUBLISH_PASS == (1, 5) and FJ.PUBLISH_TOPS == 5                                     # the rule and the tops, as they stand: never changed here


def test_film_verdict_stops_the_pair_looks_and_a_void_one_is_still_a_try(monkeypatch, tmp_path):
    _ready(monkeypatch); film = make_film(tmp_path / "f.mp4", 60, shot=1.6); _no_design(monkeypatch)
    _made("SJ45L", film); PD.record_stills("SJ45L", "pass", {}); seen = _looks(monkeypatch, [YES], ["pro"])
    s, ev = FJ.film_verdict("SJ45L", "short"); assert s == "fail" and len(seen.pairs) == 5 and ev["why"] == "the choice: beside 5 tops it won both orders in 0/5 pairs"
    _made("SJ45H", film); PD.record_stills("SJ45H", "pass", {}); seen = _looks(monkeypatch, [YES], ["ours", None])
    s, ev = FJ.film_verdict("SJ45H", "short"); assert s == "void" and len(seen.pairs) == 2 and len(PD._rows("SJ45H", FJ.TRIED)) == 1


# ---- ITEM 1: THE STILLS ANSWER IS RECORDED WITH THE SHORT ----------------------------------------------------------------------------------------
def test_the_stills_answer_is_pass_fail_or_void_on_the_same_figure_and_one_style():
    yes = {k: "yes" for k in SH.stills_asked()}
    v = SH.stills_verdict({"answers": yes, "remake": [], "inserts": [3]}, 5)
    assert SH.stills_answer(v) == {"answer": "pass", "noes": [], "inserts": [2], "why": ""}      # an insert NAMED, never failed
    assert SH.stills_answer(SH.stills_verdict({"answers": dict(yes, light="no", depth="no"), "remake": []}, 5))["answer"] == "pass"      # the look bar's points mend pictures, they never hold
    assert SH.stills_answer(SH.stills_verdict({"answers": dict(yes, figure="no"), "remake": []}, 5))["noes"] == ["figure"]
    assert SH.stills_answer(SH.stills_verdict({"answers": dict(yes, style="no"), "remake": []}, 5))["answer"] == "fail"
    assert SH.stills_answer(None, "slow")["answer"] == "void"
    with pytest.raises(ValueError): PD.record_stills("X", "maybe")
    assert PD.stills_answer("NONE") == ("void", {})


@pytest.mark.parametrize("look, want", [(None, "pass"), (lambda k: {"answers": dict({x: "yes" for x in SH.stills_asked()}, figure="no"), "remake": [{"n": 2, "key": "figure", "show": "a man in a blue coat"}]}, "fail"),
                                        (lambda k: {"garbled": 1}, "void")])
def test_a_make_writes_its_stills_answer_and_a_fail_remakes_the_named_pictures(tmp_path, monkeypatch, setting, look, want):
    from tests.test_stage1b import _stills
    ep = f"SJ45R{want}"; ev, pl, lines, _ = _stills(tmp_path, monkeypatch, setting, ep, look=look, ends=None if want == "pass" else SH.PictureHeld)      # MOVED BY DESK B1b: a no that stands after its mend stops the Short before its clips | BY MEND 2: so does a look that gave no answer twice
    a, e = PD.stills_answer(ep); assert a == want, (a, e)
    if want == "fail": assert e["noes"] == ["figure"] and e.get("remade") and sum(1 for x in ev if x[0] == "still") > len([s for s in pl["shots"] if s["src"] == "picture"])


def test_a_make_with_the_look_switched_off_records_a_void_answer(tmp_path, monkeypatch, setting):
    from tests.test_stage1b import _stills
    _stills(tmp_path, monkeypatch, setting, "SJ45OFF", cell="FALSE")
    a, e = PD.stills_answer("SJ45OFF"); assert a == "void" and "switched off" in e["why"]


# ---- ITEM 3: THE RULE, THE PROOF'S PASS RULE, THE RUN ------------------------------------------------------------------------------------------------
def test_the_rule_is_in_the_stills_look_and_in_the_proofs_question():
    for t in (SH.stills_prompt(6), SPF.question(6)):
        assert "SAME figure is drawn the same in every picture where it appears" in t and "DELIBERATE INSERTS are allowed" in t and "thermal or camera view" in t and '"inserts"' in t
    assert SPF.rule() == SH.STILLS_RULE and SPF.question(4) == SH.stills_prompt(4)


def test_the_proof_set_is_the_desks():
    assert SPF.POSITIVES == () and SPF.NEGATIVES == ("9_WNQtFkz3U", "hzKoTQZznos", "F52q3YmVZMg")
    assert SPF.SCORED == ("yFdXrZv39fs", "YM9hir6xUbQ", "-zkLyHzl030", "T2IXHs8UKd0", "yqHUi3iHDEA") and SPF.MIN_NEGATIVES == 3 and SPF.PASSES == 2          # JOB 55 (rulings of 22 Dec): yFdXrZv39fs and YM9hir6xUbQ are scored, our own sets are in (test_job55_own_pair.py)
    assert core.S("STILLS_PROOF_MOST_INR", float) == 100.0          # item 1039: Flash costs twice as much from January (was 55, JOB 55)
    keys = list(core.DEFAULTS); assert keys[keys.index("SHORT_STILLS_LOOK_ON") + 1] == "STILLS_PROOF_MOST_INR"


def test_the_proofs_pass_rule_on_faked_answers():
    T, F, N = True, False, None
    pos = {"yFdXrZv39fs": [T, T], "plant 0": [T, T], "plant 1": [T, T], "plant 2": [T, T]}; neg = {k: [F, F] for k in SPF.NEGATIVES}
    assert SPF.proof_verdict(pos, neg)[0] is True
    assert SPF.proof_verdict(dict(pos, **{"plant 1": [T, F]}), neg)[0] is False                    # a positive flagged on one pass only
    assert SPF.proof_verdict(dict(pos, yFdXrZv39fs=[T, N]), neg)[0] is False                      # a void look counts against
    assert SPF.proof_verdict(pos, dict(neg, hzKoTQZznos=[F, T]))[0] is False                      # one negative flagged once
    assert SPF.proof_verdict(pos, dict(neg, hzKoTQZznos=[F, N]))[0] is False                      # a negative not read twice is not clean
    three = {k: [F, F] for k in SPF.NEGATIVES[:3]}; assert SPF.proof_verdict(pos, three)[0] is True
    assert SPF.proof_verdict(pos, {k: [F, F] for k in SPF.NEGATIVES[:2]})[0] is False             # fewer than 3 negatives: never a pass


def test_a_look_that_names_an_insert_does_not_flag_and_a_figure_no_does():
    yes = {k: "yes" for k in SH.stills_asked()}
    assert SPF.flagged({"answers": yes, "remake": [], "inserts": [2, 4]}, 6) is False
    assert SPF.flagged({"answers": dict(yes, figure="no"), "remake": []}, 6) is True and SPF.flagged({"answers": dict(yes, style="no")}, 6) is True
    assert SPF.flagged(None, 6) is None and SPF.flagged({"answers": {"figure": "yes"}}, 6) is None


def _offline_run(monkeypatch, tmp_path, answers, most=None, room=600.0):
    from whatifs import governor as G
    films = {**{v: ("pos", v) for v in SPF.POSITIVES}, **{f"plant {i}": ("pos", ["x"] * 6) for i in range(3)},
             **{v: ("neg", v) for v in SPF.NEGATIVES}, **{v: ("scored", v) for v in SPF.SCORED}, **SPF.own_sets()}          # their films by address (an id), our plants as frames, our own sets (JOB 55)
    monkeypatch.setattr(SPF, "_films", lambda work, clips: dict(films)); monkeypatch.setattr(FJ, "bases", lambda folder=None: [(n, "x") for _k, a, b in FJ.DESIGN_PLANTS for n in (a, b)])
    monkeypatch.setattr(FJ, "run_bound", lambda: room); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    monkeypatch.setattr(core, "now_utc", lambda: dt.datetime(2026, 12, 21, tzinfo=dt.timezone.utc))          # JOB 55: priced at December's cells - Flash doubles on 1 Jan 2027, and unpinned these runs would refuse from that day
    if most is not None: core.set_setting("STILLS_PROOF_MOST_INR", str(most))
    order = [f for f in films if SPF.SCORED_LOOKED or films[f][0] != "scored"]; seen = []          # JOB 51: the run looks at the scored films only when SCORED_LOOKED
    def look(src, ep):
        f = order[len(seen) % len(order)]; seen.append(f); return answers(f, films[f][0])
    return SPF.calibrate(work=str(tmp_path / "w"), look=look), seen


def test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule(monkeypatch, tmp_path):
    yes = {k: "yes" for k in SH.stills_asked()}
    row, seen = _offline_run(monkeypatch, tmp_path, lambda f, role: {"answers": dict(yes, figure="no") if role == "pos" else yes, "remake": [], "inserts": [1] if role == "neg" else []})
    assert row["status"] == "pass" and row["episode_id"] == PD.STILLS_EP and row["feature"] == PD.STILLS_PROOF and len(seen) == 2 * 9, (row, seen)          # JOB 51: the scored films are left out of this run; JOB 55: 3 negatives, 3 plants, our own 3 sets
    assert json.loads(row["evidence"])["version"] == SPF.version() and PD.stills_proven()[0] is True


def test_the_scored_films_never_fail_the_proof(monkeypatch, tmp_path):
    yes = {k: "yes" for k in SH.stills_asked()}
    monkeypatch.setattr(SPF, "SCORED_LOOKED", True)          # JOB 51: they are left out of this run; when they are looked at again they still never count
    row, _ = _offline_run(monkeypatch, tmp_path, lambda f, role: {"answers": dict(yes, figure="no") if role in ("pos", "scored") else yes, "remake": []}, most=90)          # all 14 films: Rs 78.36 with the worst one more look (JOB 55)
    assert row["status"] == "pass" and "5/5 flagged (not counted)" in json.loads(row["evidence"])["marks"]["scored"]


def test_the_run_refuses_to_start_with_fewer_than_three_negatives_and_on_a_short_room(monkeypatch, tmp_path):
    yes = {k: "yes" for k in SH.stills_asked()}
    monkeypatch.setattr(SPF, "NEGATIVES", SPF.NEGATIVES[:2]); row, seen = _offline_run(monkeypatch, tmp_path, lambda f, r: {"answers": yes})
    assert row["status"] == "fail" and "refuses to start" in json.loads(row["evidence"])["why"] and seen == []
    monkeypatch.undo(); row, seen = _offline_run(monkeypatch, tmp_path, lambda f, r: {"answers": yes}, room=10.0)
    assert row["status"] == "fail" and "room is under" in json.loads(row["evidence"])["why"] and seen == []


def test_a_set_that_does_not_fit_its_bound_buys_nothing(monkeypatch, tmp_path):
    yes = {k: "yes" for k in SH.stills_asked()}
    row, seen = _offline_run(monkeypatch, tmp_path, lambda f, r: {"answers": yes}, most=48)          # JOB 55: priced Rs 37.28 + the worst one more look Rs 10.91: Rs 48 does not hold it
    assert row["status"] == "fail" and "the set is priced" in json.loads(row["evidence"])["why"] and seen == []


def test_frames_cut_one_picture_per_shot(tmp_path):
    film = make_film(tmp_path / "f.mp4", 6, shot=1.5)
    got = SPF.frames(str(film), str(tmp_path / "fr")); assert len(got) == len(FJ._cuts(str(film))) + 1 >= 2 and all(os.path.isfile(p) for p in got)


def test_every_design_plant_the_real_builder_makes_gives_one_frame_a_shot(tmp_path):
    """JOB 50 (run 50795489913 stopped at Rs 0, "one shot is no set"): the hue plant turns colours on ONE clip, so the cut reader finds no cut in it. Our own plants
    are cut at their known shot edges: the run's own _films, on the banked clips and filmjudge.design_plant, gives every plant DESIGN_SHOTS frames."""
    films = SPF._films(str(tmp_path), dict(FJ.bases()))
    plants = {f: src for f, (role, src) in films.items() if f.startswith("plant ")}
    assert len(plants) == len(FJ.DESIGN_PLANTS) and any("(hue)" in f for f in plants), plants
    for f, src in plants.items():
        assert len(src) == FJ.DESIGN_SHOTS and all(os.path.isfile(p) for p in src), (f, src)


def test_a_plant_is_cut_at_its_own_shot_edges_and_one_not_built_as_designed_is_refused(tmp_path, monkeypatch):
    film = make_film(tmp_path / "f.mp4", FJ.DESIGN_SHOTS * FJ.DESIGN_SHOT_S, shot=FJ.DESIGN_SHOT_S)
    monkeypatch.setattr(FJ, "_cuts", lambda path: [])          # a plant whose cuts no reader finds (the hue plant) is still cut at its known edges
    got = SPF.frames(str(film), str(tmp_path / "fr"), shots=FJ.DESIGN_SHOTS); assert len(got) == FJ.DESIGN_SHOTS and all(os.path.isfile(p) for p in got)
    short = make_film(tmp_path / "s.mp4", 2.0, shot=1.0)          # far shorter than DESIGN_SHOTS shots of DESIGN_SHOT_S: not a plant as designed, never cut by guesswork
    with pytest.raises(RuntimeError, match="not as designed"): SPF.frames(str(short), str(tmp_path / "fs"), shots=FJ.DESIGN_SHOTS)
    with pytest.raises(RuntimeError, match="one shot is no set"): SPF.frames(str(film), str(tmp_path / "fd"))          # a film we did not build: the cut reader alone


def test_the_workflow_runs_the_stills_proof_only_in_its_own_mode_and_never_the_door(monkeypatch):
    import yaml
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); wf = yaml.safe_load(open(os.path.join(root, ".github", "workflows", "calibrate.yml"), encoding="utf-8"))
    assert wf[True]["workflow_dispatch"]["inputs"]["mode"]["options"] == ["door", "design", "stills"]
    steps = {s.get("name", ""): s for s in wf["jobs"]["calibrate"]["steps"]}
    st = next(s for n, s in steps.items() if n.startswith("Prove the stills look")); assert st["if"] == "inputs.mode == 'stills'" and "python -m whatifs.stillsproof calibrate" in st["run"]
    assert steps["Calibrate the film judge"]["if"] == "inputs.mode != 'stills'" and wf["jobs"]["calibrate"]["steps"][-1]["run"] == 'python -m whatifs.filmjudge calibrate "$JUDGE_FORM" "$JUDGE_MODE"'


# ---- 21 DEC (his ruling): NO DOWNLOAD - THEIR FILMS BY THEIR PUBLIC ADDRESS ------------------------------------------------------------------------------
def test_their_films_are_read_by_address_at_high_resolution_and_nothing_is_downloaded(monkeypatch):
    from whatifs import models as M
    sent = []; yes = {k: "yes" for k in SH.stills_asked()}
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "_gemini", lambda role, system, prompt, mt, t, s_, j, **k: sent.append((role, system, prompt, mt, k)) or json.dumps({"answers": yes, "inserts": [3]}))
    from whatifs import governor as G; monkeypatch.setattr(G, "monthly_cap_reached", lambda **k: False)
    r = SPF.address_look("9_WNQtFkz3U"); assert r["answers"] == yes and SPF.flagged(r, SPF.SHOTS_NAMED) is False
    role, system, prompt, mt, k = sent[0]
    assert role == "gem_flash" == SPF.ROLE and system == SH.STILLS_SYSTEM and prompt == SPF.address_question() and mt == SPF.ANSWER_ROOM == 4000
    assert k["video"] == (FJ.address("9_WNQtFkz3U"), FJ.SECONDS, "high") == (FJ.address("9_WNQtFkz3U"), FJ.SECONDS, SPF.ADDRESS_ROAD) and "images" not in k      # fileData + 0 to 75 s; JOB 51: HIGH
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "stillsproof.py"), encoding="utf-8").read()
    assert "yt_dlp" not in src and "subprocess" not in src and "def fetch" not in src
    monkeypatch.setattr(M, "_gemini", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Gemini 400"))); assert SPF.address_look("9_WNQtFkz3U") is None      # a failed call is void, never another model


def test_the_address_question_is_the_stills_question_but_for_its_opening():
    q, live = SPF.address_question(), SH.stills_prompt(SPF.SHOTS_NAMED)
    assert q.startswith(SPF.ADDRESS_LEAD) and q[len(SPF.ADDRESS_LEAD):] == live[live.index("Answer every question"):]
    assert SH.STILLS_RULE in q and all(f"{k} - " in q for k in SH.stills_asked())


def test_the_set_is_priced_at_the_address_road_inside_the_bound(monkeypatch):
    import datetime as _dt
    monkeypatch.setattr(core, "now_utc", lambda: _dt.datetime(2026, 12, 21, tzinfo=_dt.timezone.utc))          # JOB 51: priced at the cells of 21 Dec (Flash doubles on 1 Jan 2027)
    srcs = {**{v: v for v in SPF.POSITIVES + SPF.NEGATIVES}, **{f"plant {i}": ["x"] * 6 for i in range(3)}, **{f: p for f, (_r, p) in SPF.own_sets().items()}}          # JOB 51: the scored films are left out of this run
    plan = SPF.size(srcs, core.S("STILLS_PROOF_MOST_INR", float)); assert plan is not None and plan["looks"] == 18
    assert 37.0 < plan["priced"] < 37.6 and plan["priced"] + plan["spare"] <= 55.0, plan                                     # JOB 55: Rs 37.28 priced + Rs 10.91 the worst one more look
    assert 2.9 < SPF.look_inr("x") < 3.1 and SPF.worst_inr("x") > SPF.worst_inr(["x"] * 6)                                   # JOB 52: an address look at HIGH and our frames both ask gem_flash alone


def test_the_workflow_installs_nothing_for_the_stills_mode():
    text = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows", "calibrate.yml"), encoding="utf-8").read()
    assert "yt-dlp" not in text and "yt_dlp" not in text


# ---- 26 Dec 2026: A SCENE OF OUR STAGE - NOBODY LOOKED AT ITS STILLS, SO THE PAID LOOKS ARE ASKED FOR THE FIGURES -----------------------------------------
@pytest.mark.parametrize("figure, said", [(True, "pass"), (False, "fail")])
def test_a_scene_whose_stills_nobody_looked_at_is_judged_by_the_paid_looks_figures_and_all(monkeypatch, tmp_path, figure, said):
    _ready(monkeypatch); film = make_film(tmp_path / "f.mp4", 60, shot=1.6); _no_design(monkeypatch); _made("SJ45S", film)
    core.store().update("Specials", "id", "SJ45S", {"slate": "story:SF1.2"}); PD.record_stills("SJ45S", "void", {"why": "NOT CHECKED", "judge_looks": True})
    _looks(monkeypatch, [dict(YES, same_figure=figure)], ["ours"]); s, ev = FJ.film_verdict("SJ45S", "short")
    assert s == said and (ev["stills"] == "not checked") and (figure or "figure changes" in ev["why"]), ev
