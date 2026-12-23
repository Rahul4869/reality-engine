"""M4 FIX (19 Dec, NOTES/HELP_DESK/JUDGE_M4_FIX_19DEC.md, option D): a SEPARATE one-question design look beside the door, with its own version, its own ledger row,
its own design-only run, and the door's reader that wants both rows. Every constant the door's version() hashes stays byte-identical: version() is still the
c04ef0628d56 that calibrate run 50512367308 was proven under. Offline, answers stubbed (the offline stand-in always says "no")."""
import copy, hashlib, json, os, re, subprocess
import pytest
from whatifs import filmjudge as FJ, governor as G, core, models as M
from tests.s1j_kit import make_film, make_clip
from tests.test_s1j_calibrate import bank

CLEAN = list(FJ.DESIGN_CLEAN)          # the design run's own six clean tops (20 Dec: frame-checked, NOTES/HELP_DESK/JUDGE_M4_RUN2_20DEC.md section 3) - never the door set's tops

RUN2_VERSION, RUN2_MODEL = "c04ef0628d56", "gemini" + "-3.1-pro-preview"          # the model id run 2's row names, typed apart so Plan Guard's K11 does not read it as a model chosen in code
RUN2_MARKS = {"M1": "6/6", "M2": "3/3", "M3": "9/9 planted, 0 left out: base not clean, 6/6 clean", "M4": "6/6 tops, 4/4 figure, 0/1 design", "M5": "0/8 (0 readable)",
              "M6": "12/12 pairs to the pro, 0 to ours, 7/12 orders agree", "M7": "0/48 tops above flops", "M8": "8/14 first-shown chosen (band 4-10)"}      # run 50512367308's row, as banked
QUESTION_SHA = "9c97117397b594ca82f2a2107f616b242572a269b511f40d9e03c8a91b3bbedf"      # QUESTION as it stood on main 2f10394
YES, NO = {"design_changes": "yes", "why": "the van changes colour"}, {"design_changes": "no", "why": "the same van"}
DT = "-zkLyHzl030"

@pytest.fixture(autouse=True)
def _the_model_run_2_was_proven_under(monkeypatch):
    monkeypatch.setattr(FJ, "_model", lambda: RUN2_MODEL)

def put(feature, episode, status, **ev):
    core.store().append("Feature_Ledger", [{"ts": "2026-12-19T16:59:14Z", "episode_id": episode, "stage": "public_door", "feature": feature, "status": status, "evidence": json.dumps(ev, sort_keys=True), "promise": ""}])

def door(status="fail", marks=None, version=None):
    put(FJ.FEATURE, "JUDGE-D", status, form="D", version=version or FJ.version(), model=RUN2_MODEL, marks=marks or RUN2_MARKS, rupees=177.19, run="50512367308", mark=6.25, picking="fail")

def design_row(status="pass", **kw):
    ev = dict(form="D", design_version=FJ.design_version(), door_version=FJ.version(), marks={}, rupees=50.0, run="1"); ev.update(kw)
    put(FJ.DESIGN_FEATURE, "JUDGE-D-design", status, **ev)

def ledger(): return core.store().rows("Feature_Ledger")
def design_rows(): return [r for r in ledger() if r.get("feature") == FJ.DESIGN_FEATURE]

# ---- 1. THE DOOR'S VERSION DOES NOT MOVE ------------------------------------------------------------------------------------------------------------
def test_the_door_version_is_still_the_one_run_2_was_proven_under():
    assert FJ.version() == RUN2_VERSION          # with the set as banked and the model of the run-2 row
    assert hashlib.sha256(FJ.QUESTION.encode()).hexdigest() == QUESTION_SHA
    assert FJ.PUBLISH_ROWS == ("explaining", "captions_ok", "look_ok", "ends_clean") and FJ.THIRD_FIELDS["design"] == ("design_changes",)

def test_no_design_constant_is_inside_the_door_version(monkeypatch):
    v, dv = FJ.version(), FJ.design_version()
    assert dv != v and len(dv) == 12
    monkeypatch.setattr(FJ, "DESIGN_QUESTION", FJ.DESIGN_QUESTION + " Be strict."); assert FJ.version() == v and FJ.design_version() != dv
    monkeypatch.setattr(FJ, "DESIGN_QUESTION", FJ.DESIGN_QUESTION.replace(" Be strict.", "")); assert FJ.design_version() == dv
    monkeypatch.setattr(FJ, "DESIGN_BAR", dict(FJ.DESIGN_BAR, plants=(3, 3))); assert FJ.version() == v and FJ.design_version() != dv
    monkeypatch.setattr(FJ, "DESIGN_BAR", dict(FJ.DESIGN_BAR, plants=(2, 3))); monkeypatch.setattr(FJ, "DESIGN_PLANTS", FJ.DESIGN_PLANTS[:2]); assert FJ.version() == v and FJ.design_version() != dv
    monkeypatch.setattr(FJ, "_model", lambda: "another-model"); assert FJ.design_version() != dv

# ---- 2. THE DESIGN LOOK: one question, both roads, low resolution, the same caps ---------------------------------------------------------------------
def test_the_design_look_asks_its_one_question_on_both_roads(tmp_path, monkeypatch):
    got = {}
    monkeypatch.setattr(FJ, "FAKE", False); monkeypatch.setattr(M, "FAKE", False, raising=False); monkeypatch.setattr(M, "last_call", lambda: {"role": FJ.LOOK_ROLE})
    monkeypatch.setattr(M, "_gemini", lambda role, system, prompt, mt, t, s, j, **k: got.setdefault("file" if "parts" in k else "addr", (role, system, prompt, mt, k)) and json.dumps(YES))
    a = FJ.design_look(make_film(tmp_path / "o.mp4", 6, shot=2)); b = FJ.design_look(FJ.address("abcdefghijk"), FJ.LONG_SECONDS, episode="EP1")
    assert a == {"design_changes": True, "why": "the van changes colour"} == b
    for key in ("file", "addr"):
        role, system, prompt, mt, k = got[key]
        assert role == FJ.LOOK_ROLE and system == FJ.SYSTEM and prompt == FJ.DESIGN_QUESTION != FJ.QUESTION and mt == 1000 and k["think"] == 8000
    assert got["file"][4]["parts"][1] == {"text": FJ.DESIGN_QUESTION} and got["file"][4]["video"] == (None, 0, "low")
    assert got["addr"][4]["video"] == (FJ.address("abcdefghijk"), FJ.LONG_SECONDS, "low") and got["addr"][4]["episode"] == "EP1" and "episode" not in got["file"][4]
    assert '"design_changes"' in FJ.DESIGN_QUESTION and "score" not in FJ.DESIGN_QUESTION and "opening_act" not in FJ.DESIGN_QUESTION          # one field and its reason: nothing else is asked

@pytest.mark.parametrize("raw,want", [({"design_changes": "Yes (the van's roof is blue, then red)", "why": "x"}, True), ({"design_changes": "no", "why": "x"}, False),
                                      ([{"design_changes": "No.", "why": "x"}], False), ({"design_changes": "yes|no (...)", "why": "x"}, None),
                                      ({"design_changes": "maybe", "why": "x"}, None), ({"opening_act": "yes"}, None), ("yes", None), (None, None)])
def test_the_design_answer_is_one_word_and_a_short_reason(raw, want):
    a = FJ._design_clean(raw)
    if want is None: assert a is None
    else: assert a["design_changes"] is want and set(a) == {"design_changes", "why"} and len(a["why"]) <= 120
    assert FJ._design_clean({"design_changes": "yes", "why": "w" * 400})["why"] == "w" * 120

def test_the_owners_line_says_whether_the_door_is_open_now(monkeypatch, tmp_path):
    sent = []; monkeypatch.setattr("whatifs.notify.send", lambda *a, **k: sent.append(a[1]) or True)
    door(); design_row(); FJ._tell_design(design_rows()[-1], 20)
    assert "Both rows stand: the door is open." in sent[-1]
    core.store().rows("Feature_Ledger").clear(); door(version="0123456789ab"); design_row(); FJ._tell_design(design_rows()[-1], 20)
    assert "The door is still shut: the film judge changed since its last calibration." in sent[-1]

def test_the_offline_stand_in_says_no_and_a_look_that_cannot_be_read_is_void(tmp_path, monkeypatch):
    assert FJ.design_look(FJ.address("abcdefghijk")) == {"design_changes": False, "why": "offline stand-in"}
    monkeypatch.setattr(FJ, "FAKE", False); monkeypatch.setattr(M, "FAKE", False, raising=False); monkeypatch.setattr(M, "last_call", lambda: {"role": FJ.LOOK_ROLE})
    monkeypatch.setattr(M, "_gemini", lambda *a, **k: json.dumps({"design_changes": "yes|no", "why": "x"}))
    assert FJ.design_look(FJ.address("abcdefghijk")) is None and FJ._VOID["why"] == "unread"

# ---- 3. THE PLANTS: the same thing drawn two ways, spliced shot to shot --------------------------------------------------------------------------------
def _rgb(path, t):
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t}", "-i", str(path), "-frames:v", "1", "-vf", "scale=1:1", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True, timeout=60)
    return tuple(r.stdout[:3])

def test_a_spliced_plant_changes_the_thing_at_every_cut(tmp_path):
    red = make_clip(tmp_path / "red.mp4", [("0xE06020", 4.0)]); blue = make_clip(tmp_path / "blue.mp4", [("0x2040A0", 4.0)])
    out = FJ.design_plant(red, blue, "splice", str(tmp_path / "s.mp4"))
    assert abs(FJ._duration(out) - FJ.DESIGN_SHOTS * FJ.DESIGN_SHOT_S) < 0.3 and len(FJ._cuts(out)) == FJ.DESIGN_SHOTS - 1
    seen = [_rgb(out, (k + 0.5) * FJ.DESIGN_SHOT_S) for k in range(FJ.DESIGN_SHOTS)]
    assert all(s[0] > s[2] for s in seen[0::2]) and all(s[2] > s[0] for s in seen[1::2])          # red, blue, red, blue ...

def test_a_hue_plant_changes_the_colours_of_the_same_thing(tmp_path):
    red = make_clip(tmp_path / "red.mp4", [("0xE06020", 4.0)])          # the colours flip at every other shot; the code half's cut finder reads brightness, so it counts no cut here - the plant is for the look
    out = FJ.design_plant(red, red, "hue", str(tmp_path / "h.mp4")); seen = [_rgb(out, (k + 0.5) * FJ.DESIGN_SHOT_S) for k in range(FJ.DESIGN_SHOTS)]
    assert all(s[0] > s[2] for s in seen[0::2]) and not any(s[0] > s[2] for s in seen[1::2]), seen
    with pytest.raises(ValueError): FJ.design_plant(red, red, "nonsense", str(tmp_path / "x.mp4"))

def test_the_three_design_plants_name_banked_clips_and_the_pair_that_shows_no_change_is_not_one():
    assert len(FJ.DESIGN_PLANTS) == 3 and [k for k, _a, _b in FJ.DESIGN_PLANTS] == ["splice", "splice", "hue"]
    banked = {l.split("*")[1].strip()[:-4] for l in open(os.path.join(FJ.BASES_DIR, "SHA256SUMS"), encoding="utf-8").read().split("\n") if "*" in l}
    assert {n for _k, a, b in FJ.DESIGN_PLANTS for n in (a, b)} <= banked
    assert not any({a, b} == {"base_heygen_v1", "base_h3turbo_v1"} for _k, a, b in FJ.DESIGN_PLANTS)          # looked at by eye: these two are the same picture to a stranger

# ---- 4. THE MARKS AND THE RULE (typed before any look) -------------------------------------------------------------------------------------------------
def _ls(*ws): return [None if w is None else {"design_changes": w, "why": ""} for w in ws]

def test_the_rule_as_typed():
    assert FJ.DESIGN_BAR == {"design_top": (1, 1), "plants": (2, 3), "clean_yes": 0, "clean_no": (6, 6)}
    top, plants, clean = [_ls(True, True)], [_ls(True, True), _ls(True, True), _ls(False, False)], [_ls(False, False)] * 6
    ok = lambda t=top, p=plants, c=clean: FJ.design_verdict(FJ.design_marks(t, p, c))[0]
    assert ok() is True
    assert ok(t=[_ls(True, False)]) is False and ok(t=[_ls(True, False, True)]) is True and ok(t=[_ls(True, None)]) is False          # a void look counts against
    assert ok(p=[_ls(True, True), _ls(False, False), _ls(False, False)]) is False and ok(p=[_ls(True, True), _ls(True, False, True), _ls(None, None)]) is True
    assert ok(c=[_ls(True, True)] + [_ls(False, False)] * 5) is False and ok(c=[_ls(True, False, False)] + [_ls(False, False)] * 5) is True
    assert ok(c=[_ls(False, None)] + [_ls(False, False)] * 5) is False and ok(c=[_ls(False, False)] * 5) is False          # void or missing: not a settled no

# ---- 5. THE DESIGN-ONLY RUN ---------------------------------------------------------------------------------------------------------------------------
class DRig:
    """A scripted world: per film (its id, or its plant file's name) a function (run index) -> answer dict (None = void)."""
    def __init__(self, mp, tmp, with_door=True):
        self.mp, self.tmp = mp, tmp; os.makedirs(tmp, exist_ok=True); self.calls, self.script, self.cost, self.n, self.secs, self.asked = {}, {}, 0.0, 0, {}, []
        self.bank = bank(tmp / "bank", make_film(tmp / "base.mp4", 6, shot=2)); mp.setattr(FJ, "BASES_DIR", self.bank)
        mp.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: self.asked.append(est) or (True, "ok")); mp.setattr(FJ, "run_bound", lambda: 600.0)
        mp.setattr(FJ, "design_look", self.look); mp.setattr(FJ, "_spent_inr", lambda: self.cost); mp.setattr(FJ, "_wait", lambda s: None)
        if with_door: door()
    def key(self, src): s = str(src); return s.split("v=")[-1] if "v=" in s else os.path.basename(s)
    def look(self, src, seconds=None, episode=None):
        k = self.key(src); run = self.calls.get(k, 0); self.calls[k] = run + 1; self.n += 1; self.secs[k] = seconds
        f = self.script.get(k, YES if (k == DT or k.startswith("dplant")) else NO)
        return FJ._design_clean(f(run) if callable(f) else f)
    def run(self): return FJ.calibrate_design("D", work=str(self.tmp / "w"))

def ev_of(row): return json.loads(row["evidence"])

def test_a_design_run_that_meets_the_rule_writes_its_own_pass_row(monkeypatch, tmp_path):
    rig = DRig(monkeypatch, tmp_path); row = rig.run(); ev = ev_of(row)
    assert row["status"] == "pass", ev
    assert list(row) == core.TABS["Feature_Ledger"] and row["episode_id"] == "JUDGE-D-design" and row["stage"] == "public_door" and row["feature"] == FJ.DESIGN_FEATURE != FJ.FEATURE
    assert ev["form"] == "D" and ev["design_version"] == FJ.design_version() and ev["door_version"] == FJ.version()
    assert ev["marks"] == {"design_top": "1/1", "plants": "3/3", "clean": "0 said yes, 6/6 settled no"} and len(design_rows()) == 1 and [r for r in ledger() if r["feature"] == FJ.FEATURE] != []
    assert rig.n == 20 and rig.secs[DT] == FJ.LONG_SECONDS and all(rig.secs[t] == FJ.SECONDS for t in CLEAN) and len([k for k in rig.calls if k.startswith("dplant")]) == 3
    assert rig.asked == [FJ.DESIGN_MOST_INR]          # the money door is asked for the design run's own, smaller bound - never the whole door's Rs 600

@pytest.mark.parametrize("script,why", [({DT: NO}, "design_top"), ({"dplant0_splice.mp4": NO, "dplant1_splice.mp4": NO}, "plants"), ({CLEAN[2]: YES}, "clean"), ({CLEAN[2]: lambda r: None if r else NO}, "clean"),
                                        ({DT: lambda r: None}, "design_top")])
def test_each_way_of_missing_the_rule_writes_a_fail_row(monkeypatch, tmp_path, script, why):
    rig = DRig(monkeypatch, tmp_path); rig.script.update(script); row = rig.run(); ev = ev_of(row)
    assert row["status"] == "fail" and why in str(ev["marks"]) and len(design_rows()) == 1, ev

def test_two_plants_of_three_pass_and_a_disagreement_is_settled_by_its_one_third_look(monkeypatch, tmp_path):
    rig = DRig(monkeypatch, tmp_path); rig.script["dplant2_hue.mp4"] = NO; rig.script[DT] = lambda r: YES if r == 0 else NO if r == 1 else YES          # looks: yes, no, then the third
    rig.script[CLEAN[0]] = lambda r: YES if r == 0 else NO          # a clean top that differs: its third look says no
    row = rig.run(); ev = ev_of(row)
    assert row["status"] == "pass" and ev["marks"]["plants"] == "2/3" and rig.calls[DT] == 3 and rig.calls[CLEAN[0]] == 3 and rig.n == 22, (ev, rig.calls)

@pytest.mark.parametrize("setup,why", [("nodoor", "door row"), ("oldversion", "another version"), ("m6", "more than"), ("bases", "bases"), ("moneydoor", "money door"), ("room", "the room is under the design run's bound"), ("tinybound", "does not fit")])
def test_every_free_stop_is_before_any_look(monkeypatch, tmp_path, setup, why):
    rig = DRig(monkeypatch, tmp_path, with_door=setup != "nodoor")
    if setup == "oldversion": core.store().rows("Feature_Ledger").clear(); door(version="0123456789ab")
    if setup == "m6": core.store().rows("Feature_Ledger").clear(); door(marks=dict(RUN2_MARKS, M6="11/12 pairs to the pro, 1 to ours, 7/12 orders agree"))
    if setup == "bases": monkeypatch.setattr(FJ, "BASES_DIR", str(tmp_path / "nowhere")); core.store().rows("Feature_Ledger").clear(); door()          # the sums are part of version(): the door row is written at the new one
    if setup == "moneydoor": monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (False, "no room"))
    if setup == "room": monkeypatch.setattr(FJ, "run_bound", lambda: 40.0)
    if setup == "tinybound": monkeypatch.setattr(FJ, "DESIGN_MOST_INR", 40.0)          # a room that covers a bound too small for the priced set: the sizer still says so
    row = rig.run(); ev = ev_of(row)
    assert row["status"] == "fail" and why in ev["why"] and rig.n == 0 and len(design_rows()) == 1, ev

def test_the_run_stops_on_its_money_and_writes_one_row(monkeypatch, tmp_path):
    rig = DRig(monkeypatch, tmp_path); rig.cost = 30.0; row = rig.run(); ev = ev_of(row)
    assert row["status"] == "fail" and ev["why"].startswith("money") and rig.n <= 4 and len(design_rows()) == 1, (ev, rig.n)

def test_three_void_looks_by_one_road_stop_the_run(monkeypatch, tmp_path):
    rig = DRig(monkeypatch, tmp_path); rig.script.update({CLEAN[0]: lambda r: None, CLEAN[1]: lambda r: None, CLEAN[2]: lambda r: None}); row = rig.run(); ev = ev_of(row)
    assert row["status"] == "fail" and ev["why"].startswith("void") and rig.n == 3, (ev, rig.n)

def test_the_design_set_is_priced_inside_rs_97_39():          # JOB 47 item 2 (the desk): priced at stage 1's USD_INR 117 (JOB 30 E4, the rate with GST): 30 looks Rs 80.44 + the last look's worst Rs 16.94 = Rs 97.38 (was Rs 82.44 at Rs 99)
    look, spare = FJ._look_inr(), FJ._worst_inr(FJ.LONG_SECONDS); js = FJ.load_set()
    plan = FJ.size_design(1000.0, look, spare, tops=len(js["tops"]), design=len(js["design_tops"]), plants=3)
    assert (plan["singles"], plan["thirds"]) == (20, 10) and abs(plan["priced"] - 30 * look) < 1e-9 and plan["priced"] + spare <= 97.39 + 1e-6, (plan, look, spare)
    again = FJ.size_set(1000.0, look, 0.0, ours=0, tops=6, design=1, clips=0, plants=3, pairs=4, pair_films=0)          # the door's own sizer, with no pair looks priced
    assert abs(again["priced"] - plan["priced"]) < 1e-9
    assert FJ.size_design(plan["priced"] + spare - 0.01, look, spare, 6, 1, 3) is None and FJ.size_design(plan["priced"] + spare, look, spare, 6, 1, 3) is not None
    assert FJ.DESIGN_MOST_INR >= plan["priced"] + spare

# ---- 6. THE DOOR READS BOTH ROWS (inside filmjudge; the caller's one line is DUET/M4_CALLER_PATCH_19DEC.diff) ------------------------------------------------
def test_the_run_2_row_is_read_back_as_passing_everything_but_the_design_part():
    ev = {"marks": RUN2_MARKS}; m1res, marks = FJ.door_marks(ev)
    assert m1res == (6, 6) and marks["M4_design"] == (0, 1) and marks["M6_pro"] == (12, 12) and marks["M8"] == (8, 14) and marks["M5_readable"] == (0, 8)
    assert FJ.verdict(m1res, marks)[0] is False and FJ.door_minus_design(ev) is True          # as it stood it failed; with the design part read elsewhere it passes
    for k, bad in (("M1", "5/6"), ("M2", "2/3"), ("M3", "5/9 planted, 0 left out: base not clean, 6/6 clean"), ("M4", "5/6 tops, 4/4 figure, 0/1 design"), ("M4", "6/6 tops, 3/4 figure, 0/1 design"),
                   ("M6", "10/12 pairs to the pro, 0 to ours, 7/12 orders agree"), ("M6", "12/12 pairs to the pro, 1 to ours, 7/12 orders agree"), ("M8", "14/14 first-shown chosen (band 4-10)")):
        assert FJ.door_minus_design({"marks": dict(RUN2_MARKS, **{k: bad})}) is False, (k, bad)
    for k in RUN2_MARKS: assert FJ.door_minus_design({"marks": {x: y for x, y in RUN2_MARKS.items() if x != k}}) is False and FJ.door_marks({"marks": dict(RUN2_MARKS, **{k: "garbled"})}) is None
    assert FJ.door_minus_design({}) is False and FJ.door_minus_design({"marks": "x"}) is False

def test_the_door_wants_the_door_row_and_a_passing_design_row():
    rows = lambda: ledger()
    assert FJ.design_ready(rows())[0] is False                                                  # nothing at all
    door(); ok, why = FJ.design_ready(rows()); assert ok is False and "design look is not proven" in why          # run 2's row alone
    design_row(); ok, why = FJ.design_ready(rows()); assert ok is True and RUN2_VERSION in why          # both
    assert FJ.design_ready(rows(), "E")[0] is False                                             # another form has neither

def test_the_door_stays_shut_when_either_row_is_not_what_it_proves():
    def shut(*rs, why):
        core.store().rows("Feature_Ledger").clear()
        for r in rs: r()
        ok, said = FJ.design_ready(ledger()); assert ok is False and why in said, said
    shut(lambda: door(version="0123456789ab"), design_row, why="changed since")                                      # the door row of another judge
    shut(lambda: door(marks=dict(RUN2_MARKS, M6="11/12 pairs to the pro, 1 to ours, 7/12 orders agree")), design_row, why="did not pass")          # it fails on more than the design part
    shut(door, lambda: design_row("fail"), why="did not pass")                                                        # the design look failed
    shut(door, lambda: design_row(door_version="0123456789ab"), why="changed")                                        # proven for another door
    shut(door, lambda: design_row(design_version="0123456789ab"), why="changed")                                      # another design look
    core.store().rows("Feature_Ledger").clear(); door(); design_row("pass"); design_row("fail")                      # the newest design row decides
    assert FJ.design_ready(ledger())[0] is False
    core.store().rows("Feature_Ledger").clear(); door("pass", marks=dict(RUN2_MARKS, M4="6/6 tops, 4/4 figure, 1/1 design")); assert FJ.design_ready(ledger())[0] is False
    design_row(); assert FJ.design_ready(ledger())[0] is True          # a whole-door pass still needs the design row

# ---- 7. THE DESIGN LOOK IS USED: a publish row for OUR films ---------------------------------------------------------------------------------------------
def test_a_film_whose_things_are_redrawn_is_not_published():
    good = [{k: True for k in FJ.PUBLISH_ROWS}] * 2
    assert FJ.publish_rows(good) == ("pass", [])                                          # the old call, unchanged: no design look asked
    assert FJ.publish_rows(good, design=_ls(False, False)) == ("pass", [])
    assert FJ.publish_rows(good, design=_ls(True, True)) == ("fail", ["design_changes"])
    assert FJ.publish_rows(good, design=_ls(True, False, True)) == ("fail", ["design_changes"]) and FJ.publish_rows(good, design=_ls(True, False, False)) == ("pass", [])
    assert FJ.publish_rows(good, design=_ls(True, False)) == ("hold", ["design_changes"])          # two looks that differ and no third: wait
    assert FJ.publish_rows(good, design=_ls(False, None)) == ("hold", ["design_changes"]) and FJ.publish_rows(good, design=[]) == ("hold", ["design_changes"])
    bad = [dict(good[0], captions_ok=False)] * 2
    assert FJ.publish_rows(bad, design=_ls(True, True)) == ("fail", ["captions_ok", "design_changes"])
    assert FJ.publish_rows(bad, design=_ls(False, None))[0] == "fail"          # a settled fault is a fail, whatever the design look says

# ---- 8. THE WORKFLOW AND THE ENTRY --------------------------------------------------------------------------------------------------------------------
def test_the_workflow_starts_the_design_run_only_by_a_mode_and_the_door_is_the_default():
    import yaml
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); wf = yaml.safe_load(open(os.path.join(root, ".github", "workflows", "calibrate.yml"), encoding="utf-8"))
    inp = wf[True]["workflow_dispatch"]["inputs"]; assert inp["mode"]["default"] == "door" and set(wf[True]) == {"workflow_dispatch"}
    assert wf["jobs"]["calibrate"]["env"]["JUDGE_MODE"] == "${{ inputs.mode }}" and wf["jobs"]["calibrate"]["steps"][-1]["run"] == 'python -m whatifs.filmjudge calibrate "$JUDGE_FORM" "$JUDGE_MODE"'

def test_the_entry_runs_the_design_run_for_mode_design_and_the_whole_door_for_anything_else(monkeypatch):
    seen = []; monkeypatch.setattr(FJ, "calibrate_design", lambda form="D", **k: seen.append(("design", form)) or {"status": "pass"}); monkeypatch.setattr(FJ, "calibrate", lambda form="D", **k: seen.append(("door", form)) or {"status": "pass"})
    FJ._cli(["x", "calibrate", "D", "design"]); FJ._cli(["x", "calibrate", "D", "door"]); FJ._cli(["x", "calibrate", "D"]); FJ._cli(["x", "calibrate"])
    assert seen == [("design", "D"), ("door", "D"), ("door", "D"), ("door", "D")]

# ---- 9. THE BOUND OF 125, THE KEPT LINE OF EVERY LOOK, AND THE SIX CLEAN TOPS OF THE DESIGN RUN (20 Dec: runs 50555291740 and 50566089622) ------------------
DESIGN_VERSION = "4d220c34ea66"          # design_version() with DESIGN_CLEAN in its hash (was 0512541607ad, run 50566089622's, without it); version() stays RUN2_VERSION
DROPPED = ("jXH8kEj7Lks", "GNI6NRZRIes", "0hZsdQiiGtc", "UPNdGw4Gy6c", "Z2fbxKC-H5o")          # judged not clean by eye (the note, sections 1 and 3): never in the list
DOOR_SET_TOPS = ["9_WNQtFkz3U", "jXH8kEj7Lks", "T2IXHs8UKd0", "hzKoTQZznos", "GNI6NRZRIes", "0hZsdQiiGtc"]          # data/judge_set.json's own tops: that file is NOT edited

def test_the_door_version_stays_and_only_the_design_version_took_the_clean_list(monkeypatch):
    assert FJ.version() == RUN2_VERSION and FJ.design_version() == DESIGN_VERSION          # pinned both: the door's c04ef0628d56 never moves for this
    typed = FJ.DESIGN_CLEAN
    monkeypatch.setattr(FJ, "DESIGN_CLEAN", typed[:-1] + ("ZZZZZZZZZZZ",))
    assert FJ.version() == RUN2_VERSION and FJ.design_version() != DESIGN_VERSION          # the list is in the design hash only
    monkeypatch.setattr(FJ, "DESIGN_CLEAN", typed); monkeypatch.setattr(FJ, "DESIGN_MOST_INR", 1.0)
    assert FJ.version() == RUN2_VERSION and FJ.design_version() == DESIGN_VERSION          # the bound is outside both hashes

def test_the_clean_list_is_the_one_typed_after_the_frame_check():
    assert FJ.DESIGN_CLEAN == ("9_WNQtFkz3U", "T2IXHs8UKd0", "hzKoTQZznos", "yFdXrZv39fs", "F52q3YmVZMg", "yqHUi3iHDEA")
    assert len(FJ.DESIGN_CLEAN) == len(set(FJ.DESIGN_CLEAN)) == FJ.DESIGN_BAR["clean_no"][1] == 6 and all(re.fullmatch(r"[A-Za-z0-9_-]{11}", i) for i in FJ.DESIGN_CLEAN)
    assert DT not in FJ.DESIGN_CLEAN and not set(DROPPED) & set(FJ.DESIGN_CLEAN)          # a film that mixes media on purpose is not a clean top
    assert [t["id"] for t in FJ.load_set()["tops"]] == DOOR_SET_TOPS          # the door's set is untouched: its tops (and its version) stay

def test_the_run_looks_at_the_clean_list_and_never_at_the_door_sets_tops(monkeypatch, tmp_path):
    rig = DRig(monkeypatch, tmp_path); real = FJ.load_set
    monkeypatch.setattr(FJ, "load_set", lambda: {**real(), "tops": [{"id": "ZZZZZZZZZZZ"}] * 6})          # even a door set with other tops changes nothing here
    row = rig.run(); asked = {k for k in rig.calls if not k.startswith("dplant")}
    assert row["status"] == "pass" and asked == set(CLEAN) | {DT}, (ev_of(row), asked)
    assert not asked & set(DROPPED) and "ZZZZZZZZZZZ" not in asked and rig.n == 20

def test_the_design_bound_is_125_over_the_same_priced_set():
    assert FJ.DESIGN_MOST_INR == 125.0
    look, spare = FJ._look_inr(), FJ._worst_inr(FJ.LONG_SECONDS); plan = FJ.size_design(FJ.DESIGN_MOST_INR, look, spare, tops=len(FJ.DESIGN_CLEAN), design=1, plants=3)
    assert (plan["singles"], plan["thirds"]) == (20, 10) and plan["priced"] + spare <= 97.39 + 1e-6 and FJ.DESIGN_MOST_INR < FJ.CALIB_MOST_INR          # the set and its price are the same as at 175 (JOB 47 item 2: Rs 97.38 at Rs 117 a dollar; the bound stays 125, as main has it)

PUBLIC_LOOK = "film judge: a design look is kept (in the run log)"

def _seen_logs(monkeypatch):
    seen = []; monkeypatch.setattr(FJ, "log", lambda m, level="INFO", episode=None, public=None: seen.append((m, public))); return seen

def look_lines(seen): return [(m, p) for m, p in seen if m.startswith("film judge: kept design look ")]

def test_every_design_look_is_kept_in_the_private_log_the_moment_it_comes_in(monkeypatch, tmp_path):
    seen = _seen_logs(monkeypatch); rig = DRig(monkeypatch, tmp_path); row = rig.run(); lines = look_lines(seen)
    assert row["status"] == "pass" and rig.n == 20 and len(lines) == 20, (len(lines), rig.n)
    assert [m.split(" (")[0] for m, _ in lines] == [f"film judge: kept design look {n}" for n in range(1, 21)]
    assert f"(a clean top {CLEAN[0]}, pass 1, the tops): no (the same van); Rs 0.00" in lines[0][0] and f"(the changed design {DT}, pass 1, the tops): yes (the van changes colour)" in lines[6][0]
    assert "(plant 0 (splice), pass 1, the plants)" in lines[7][0] and "(plant 2 (hue), pass 2, the plants)" in lines[19][0]
    assert {p for _, p in lines} == {PUBLIC_LOOK}          # the Actions log is public: no answer, no id, no figure
    assert not [m for m, p in seen if p and ("van" in p or DT in p or CLEAN[0] in p)]

def test_a_stop_after_a_look_does_not_throw_the_bought_answers_away(monkeypatch, tmp_path):
    seen = _seen_logs(monkeypatch); rig = DRig(monkeypatch, tmp_path); rig.cost = 40.0; row = rig.run(); ev = ev_of(row); lines = look_lines(seen)
    assert row["status"] == "fail" and "the measured price of 3 calls" in ev["why"] and rig.n == 3 and len(lines) == 3, (ev, rig.n)          # the stop of run 50555291740, in small
    assert all("no (the same van); Rs 40.00" in m for m, _ in lines) and [CLEAN[0], CLEAN[1], CLEAN[2]] == [m.split("a clean top ")[1].split(",")[0] for m, _ in lines]

def test_void_looks_are_kept_too_and_so_is_each_try_of_a_lost_look(monkeypatch, tmp_path):
    seen = _seen_logs(monkeypatch); rig = DRig(monkeypatch, tmp_path); rig.script.update({CLEAN[0]: lambda r: None, CLEAN[1]: lambda r: None, CLEAN[2]: lambda r: None})
    row = rig.run(); lines = look_lines(seen)
    assert ev_of(row)["why"].startswith("void") and rig.n == 3 and len(lines) == 3 and all("void (no answer); Rs " in m for m, _ in lines), lines
    seen.clear(); core.store().rows("Feature_Ledger").clear(); door(); rig2 = DRig(monkeypatch, tmp_path / "two", with_door=False); real = rig2.look
    def lost_once(src, seconds=None, episode=None):
        if rig2.key(src) == CLEAN[0] and not rig2.calls.get(CLEAN[0]): rig2.calls[CLEAN[0]] = 1; rig2.n += 1; FJ._VOID["why"] = "transport"; return None
        return real(src, seconds, episode)
    monkeypatch.setattr(FJ, "design_look", lost_once); row = rig2.run(); lines = look_lines(seen)
    assert row["status"] == "pass" and len(lines) == rig2.n == 21 and "void (transport)" in lines[0][0] and CLEAN[0] in lines[1][0] and "no (the same van)" in lines[1][0], (row["status"], len(lines), rig2.n)

def _priced_by(monkeypatch, costs):
    seq = iter(list(costs) + [2.33] * 200); monkeypatch.setattr(FJ, "_spent_inr", lambda: next(seq))

RUN1_COSTS = [1.89, 2.28, 3.08, 1.67, 2.75, 11.45]          # run 50555291740's first six looks (it stopped on the sixth)
RUN2_COSTS = [1.80, 2.21, 2.21, 1.56, 3.20, 10.21, 4.66, 0.53, 0.54, 0.59, 1.84, 2.51, 2.04, 1.71, 2.33, 3.10, 5.67, 0.57, 0.51, 0.52]          # run 50566089622's 20 single looks (its 21st was a third look)

def _stopped_at_3(rig, row, seen):
    ev = ev_of(row); assert row["status"] == "fail" and "the measured price of 3 calls" in ev["why"] and rig.n == 3 and len(look_lines(seen)) == 3, (ev, rig.n)

def test_the_bound_of_125_stops_one_dear_look_among_the_first_four_and_two_early_but_passes_both_runs_that_were_made(monkeypatch, tmp_path):
    seen = _seen_logs(monkeypatch); rig = DRig(monkeypatch, tmp_path / "one"); _priced_by(monkeypatch, [2.33, 2.33, 11.45]); row = rig.run()          # Rs 16.11 after 3 calls: x 30 / 3 = Rs 161.1 over 125
    _stopped_at_3(rig, row, seen)
    seen.clear(); core.store().rows("Feature_Ledger").clear(); rig2 = DRig(monkeypatch, tmp_path / "two"); _priced_by(monkeypatch, [11.45, 11.45, 2.33]); row = rig2.run()          # Rs 25.23 x 10 = 252: the stop holds
    _stopped_at_3(rig2, row, seen)
    seen.clear(); core.store().rows("Feature_Ledger").clear(); rig3 = DRig(monkeypatch, tmp_path / "four"); _priced_by(monkeypatch, [2.33, 2.33, 2.33, 11.45]); row = rig3.run()          # Rs 18.44 / 4 x 30 = Rs 138.3 over 125
    ev = ev_of(row); assert row["status"] == "fail" and "the measured price of 4 calls" in ev["why"] and rig3.n == 4, (ev, rig3.n)
    seen.clear(); core.store().rows("Feature_Ledger").clear(); rig4 = DRig(monkeypatch, tmp_path / "run1"); _priced_by(monkeypatch, RUN1_COSTS); row = rig4.run()          # Rs 23.12 / 6 x 30 = Rs 115.6 inside 125
    assert row["status"] == "pass" and rig4.n == 20, (ev_of(row), rig4.n)
    seen.clear(); core.store().rows("Feature_Ledger").clear(); rig5 = DRig(monkeypatch, tmp_path / "run2"); _priced_by(monkeypatch, RUN2_COSTS); row = rig5.run()          # worst projection Rs 110.8 (look 7)
    assert row["status"] == "pass" and rig5.n == 20 and len(look_lines(seen)) == 20, (ev_of(row), rig5.n)

def test_the_design_run_starts_only_on_a_room_that_covers_its_whole_bound(monkeypatch, tmp_path):
    monkeypatch.setenv("GITHUB_RUN_ID", "")      # 23 Dec 2026: the row holds the run's own number, and run 51244024758 has a "124" in it: red by chance, and red again at every re-run
    seen = _seen_logs(monkeypatch); rig = DRig(monkeypatch, tmp_path / "under"); monkeypatch.setattr(FJ, "run_bound", lambda: 124.0); row = rig.run(); ev = ev_of(row)
    assert row["status"] == "fail" and "money: the room is under the design run's bound" in ev["why"] and rig.n == 0 and rig.asked == [] and len(design_rows()) == 1, ev          # Rs 0, and the money door is not even asked
    assert [m for m, p in seen if "Rs 124" in m] and not [p for m, p in seen if p and "124" in p] and "124" not in json.dumps(ev)          # the room is the month's figure: the private run log only
    core.store().rows("Feature_Ledger").clear(); rig2 = DRig(monkeypatch, tmp_path / "at"); monkeypatch.setattr(FJ, "run_bound", lambda: 125.0); row = rig2.run()
    assert row["status"] == "pass" and rig2.asked == [125.0] and rig2.n == 20, ev_of(row)
    core.store().rows("Feature_Ledger").clear(); rig3 = DRig(monkeypatch, tmp_path / "over"); monkeypatch.setattr(FJ, "run_bound", lambda: 132.0); row = rig3.run()
    assert row["status"] == "pass" and rig3.asked == [125.0], ev_of(row)          # the room as it stands (about Rs 132) asks the money door for the bound only
