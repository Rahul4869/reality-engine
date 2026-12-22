"""FORM E "THE COUNTED EVENT" (22 Dec 2026), task 4: the film judge's OWN table for the second form - its gates, bar, named films, plant clips, version and money stop - beside form D's, of
which nothing moves; and the door that asks each form's own proof. Offline: every look is scripted, nothing is paid."""
import copy, json, os, re, shutil
import pytest
from whatifs import core, filmjudge as FJ, governor as G, publicdoor as PD, publish as P, release as REL
from tests.s1j_kit import GOOD, make_film
from tests.test_s1j_calibrate import Rig, _ans, bank, rows

TOPS_E = {"_r241oHIzMk": 30.5, "dBxxCIT2GsU": 50.9, "9KLW4rp-ou8": 64.9, "CTDUI1NuBIQ": 19.7, "bYnmt2etzsA": 64.8}      # SECOND_FORM.md section 1: the five measured model films and their lengths
D_VERSION = "6c6385c10ac3"                                                                                             # main at bf92bdd8, offline
ONE_TAKE = {"length_s": 44.0, "median_shot_s": 9.0, "longest_shot_s": 30.0, "third_rate_per_10s": [0.4, 0, 0], "first_change_s": 9.0, "last_shot_s": 9.0, "frame0_light": 96.0, "fade": False, "words_per_s": 2.4}


# ---------------------------------------------------------------- its own table, set and version; form D's version stands
def test_form_d_s_judge_is_byte_for_byte_the_one_that_was_proven():
    assert FJ.version() == FJ.version("D") == D_VERSION and FJ.version("E") not in ("", D_VERSION) and len(FJ.version("E")) == 12
    assert FJ.table("D")["gates"] is FJ.GATES and FJ.table("D")["bar"] is FJ.BAR and FJ.table("A")["gates"] is FJ.GATES                 # a form with no table of its own is judged as before

def test_the_second_form_s_version_moves_with_its_own_table_set_and_clips_and_never_moves_form_d_s(monkeypatch, tmp_path):
    seen = {FJ.version("E")}
    def moved():
        v = FJ.version("E"); assert v not in seen and FJ.version() == D_VERSION; seen.add(v)
    t = FJ.JUDGES["E"]; monkeypatch.setitem(t, "gates", dict(t["gates"], length_s=(19.0, 67.0))); moved()
    monkeypatch.setitem(t, "bar", dict(t["bar"], M1=(4, 5))); moved()
    monkeypatch.setitem(t, "door", ("M1", "M6")); moved()
    p = tmp_path / "set.json"; p.write_text(open(t["set"], encoding="utf-8").read() + " "); monkeypatch.setitem(t, "set", str(p)); moved()
    monkeypatch.setitem(t, "bases", bank(tmp_path / "b", make_film(tmp_path / "a.mp4", 6, shot=2))); moved()

def test_its_set_names_the_measured_model_films_and_holds_nothing_else_of_theirs():
    js = FJ.load_set("E"); assert {t["id"]: t["recorded"]["length_s"] for t in js["tops"]} == TOPS_E and list(TOPS_E) == [t["id"] for t in js["tops"]]
    assert len(js["tops"]) >= FJ.PUBLISH_TOPS and len(js["pairs"]) >= FJ.POSITION_LEAST and js.get("design_tops") == [] and all(p["hit"] in TOPS_E and p["hit_views"] > 3 * p["flop_views"] for p in js["pairs"])
    assert {p["flop"] for p in js["pairs"]} == {"nSdB0392LOw", "qQqLPJ0er9c", "n608-CvK9Co", "ivct0Bt0Zwo"} and {t["id"] for t in js["not_measured"]} == {"GEM6Mx0d8Zc", "Svv2-x4YDb0"}
    assert all(set(x) <= {"id", "channel", "views", "recorded", "pair", "hit", "hit_views", "flop", "flop_views", "why"} and all(len(str(v)) < 90 for v in x.values() if not isinstance(v, dict)) for k in ("tops", "pairs", "not_measured") for x in js[k])
    assert FJ.m1(js["tops"], "E") == (5, 5, list(TOPS_E)) and FJ.m1(js["tops"])[0] == 0                      # each inside every gate of its own table - and none inside form D's


# ---------------------------------------------------------------- the gates: only what all its tops pass
def test_a_one_take_film_passes_its_gates_and_a_fade_a_blank_first_frame_and_a_wrong_length_do_not():
    assert FJ.code_gates(ONE_TAKE, "E") == [] and {"longest_shot_s", "median_shot_s", "first_change_s"} <= set(FJ.code_gates(ONE_TAKE))
    for k, v in (("fade", True), ("fade", None), ("frame0_light", 6.0), ("frame0_light", None), ("length_s", 18.0), ("length_s", 67.0)): assert FJ.code_gates(dict(ONE_TAKE, **{k: v}), "E") == [k], (k, v)
    assert FJ.code_gates(GOOD) == [] == FJ.code_gates(GOOD, "D")


# ---------------------------------------------------------------- the run: its own set, its own stop, its own words on the row
class RigE(Rig):
    def __init__(self, monkeypatch, tmp_path, ours=3, clips=True):
        super().__init__(monkeypatch, tmp_path, ours=ours); self.js = json.load(open(FJ.JUDGES["E"]["set"], encoding="utf-8"))
        monkeypatch.setattr(FJ, "load_set", lambda form="D": copy.deepcopy(self.js)); monkeypatch.setitem(FJ.JUDGES["E"], "bases", self.bank if clips else str(tmp_path / "none"))
        monkeypatch.setattr(FJ, "measures", lambda path, script="": dict(ONE_TAKE, length_s=30.0, fade="fade" in os.path.basename(str(path))))
        monkeypatch.setattr(G, "month_spend_of", lambda *a, **k: 0.0); core.set_setting("GROWTH_ALLOWANCE_INR", "700"); self.asked = []
        monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: self.asked.append(est) or (True, "ok"))
    def default(self, k): return _ans(self.tops_score) if k in TOPS_E else super().default(k)
    def run(self): return FJ.calibrate("E", work=str(self.tmp / "w"))

def test_a_judge_that_ranks_its_tops_over_our_rejected_films_proves_the_second_form_alone(monkeypatch, tmp_path):
    rig = RigE(monkeypatch, tmp_path); row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and row["episode_id"] == "JUDGE-E" and ev["version"] == FJ.version("E") and ev["form"] == "E", ev
    assert rig.asked == [320.0] and ev["marks"]["M1"] == "5/5" and re.match(r"1[25]/1[25] pairs to the pro, 0 to ours", ev["marks"]["M6"]) and ev["marks"]["M8"].startswith("4/8")
    assert ev["marks"]["M2"].startswith("0/3") and "weaker than form D's proof" in ev["weaker"] and "M2" in ev["weaker"] and "M4" in ev["weaker"]                    # said on its row: our rejected films pass its loose gates
    assert not any(i in rig.calls for i in ("GEM6Mx0d8Zc", "Svv2-x4YDb0"))                                          # a film nobody measured is never looked at

@pytest.mark.parametrize("fault", ["ours chosen", "a plant missed", "position"])
def test_a_judge_that_fails_one_mark_of_its_door_is_not_proven(monkeypatch, tmp_path, fault):
    rig = RigE(monkeypatch, tmp_path); top = list(TOPS_E)[0]
    if fault == "ours chosen": rig.pscript[("SH202612150001.mp4", top)] = "first"; rig.pscript[(top, "SH202612150001.mp4")] = "second"
    if fault == "a plant missed": real = rig.default; rig.default = lambda k: _ans(3) if k.startswith("plant") else real(k)
    if fault == "position": real2 = rig.pdefault; rig.pdefault = lambda a, b: "first" if not (a.startswith("SH") or b.startswith("SH")) else real2(a, b)
    assert rig.run()["status"] == "fail"

def test_with_no_clip_of_its_own_banked_the_run_stops_before_it_asks_for_money(monkeypatch, tmp_path):
    rig = RigE(monkeypatch, tmp_path, clips=False); row = rig.run(); assert row["status"] == "fail" and "bases" in json.loads(row["evidence"])["why"] and rig.asked == [] and rig.n == rig.pn == 0
    monkeypatch.undo(); assert FJ.JUDGES["E"]["bases"].endswith("judge_bases_E") and os.path.isfile(os.path.join(FJ.JUDGES["E"]["bases"], "README.txt"))
    with pytest.raises(ValueError): FJ.bases(form="E")                                                             # as shipped: its own sample clips are not bought yet

def test_the_least_set_fits_its_bound_with_three_rejected_films(monkeypatch):
    p = FJ.size_set(320.0, FJ._look_inr(), FJ._pair_inr(), ours=3, tops=5, design=0, clips=3, plants=6, pairs=4, pair_films=4, spare=max(0.0, FJ._worst_inr(2 * FJ.SECONDS) - FJ._pair_inr()))
    assert p and p["tops"] >= FJ.VERSUS_LEAST and p["pairs"] == 4 and p["priced"] < 320 and FJ.table("E")["most_inr"] == 320.0 and FJ.run_bound("E") <= 320.0 < FJ.CALIB_MOST_INR

def test_the_design_look_is_never_bought_for_a_form_whose_door_does_not_read_it(monkeypatch):
    monkeypatch.setattr(FJ, "design_look", lambda *a, **k: pytest.fail("a paid look")); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: pytest.fail("money was asked for"))
    r = FJ.calibrate_design("E"); assert r["status"] == "fail" and "form E" in json.loads(r["evidence"])["why"]


# ---------------------------------------------------------------- the door: each form its own proof
def _row(form, status="pass", version=None): PD._put("JUDGE-" + form, PD.CALIBRATED, status, {"form": form, "version": version or FJ.version(form), "marks": {}})

def test_each_form_is_asked_for_its_own_proof_and_the_second_form_s_row_never_opens_or_shuts_form_d_s_door(monkeypatch):
    monkeypatch.setattr(PD, "stills_proven", lambda: (True, "the stills look is proven")); monkeypatch.setattr(PD, "LEGACY", False)
    _row("E"); assert PD.judge_ready("E")[0] and not PD.judge_ready("D")[0] and not PD.judge_ready(None)[0]          # E's proof is E's alone
    _row("D"); assert PD.judge_ready("D")[0] and PD.judge_ready(None)[0]
    _row("E", "fail"); assert PD.judge_ready("D")[0] and PD.judge_ready(None)[0] and not PD.judge_ready("E")[0]        # E's newest row failed: form D goes on
    _row("E", version=FJ.version()); assert not PD.judge_ready("E")[0]                                              # form D's version is no proof of E

def test_his_strongest_model_stays_while_either_proof_stands_on_it(monkeypatch):
    from whatifs import drift
    _row("E"); assert [p["version"] for p in drift.proofs_on("gem_pro")] == [FJ.version("E")]
    _row("D"); assert drift.proofs_on("gem_pro")[0]["version"] == FJ.version()
    _row("D", version="old"); _row("E", version="old"); assert drift.proofs_on("gem_pro") == []


# ---------------------------------------------------------------- the live judge and the free gate before it
@pytest.fixture
def made(monkeypatch, tmp_path):
    film = make_film(tmp_path / "m.mp4", 6, shot=2); core.store().append("Specials", [{"id": "SHEJ", "kind": "short", "format": "E", "script": "a b c", "status": "WAITS_FOR_VERDICT", "made": "yes"}])
    monkeypatch.setattr(PD, "judge_ready", lambda form=None: (form == "E", "test")); monkeypatch.setattr(PD, "stills_answer", lambda i: ("pass", {})); monkeypatch.setattr(REL, "master", lambda r, p=None: (film, "h1")); monkeypatch.setattr(G, "production_room_inr", lambda: 5000.0)
    beside = []; monkeypatch.setattr(FJ, "look", lambda *a, **k: FJ._clean(_ans(8))); monkeypatch.setattr(FJ, "pair_look", lambda a, b, episode="": beside.append(b if "watch?v=" in str(b) else a) or {"better": "first" if "watch?v=" in str(b) else "second", "why": ""})
    return beside

def test_a_made_short_is_judged_by_its_own_table_beside_its_own_tops(made, monkeypatch):
    monkeypatch.setattr(FJ, "measures", lambda p, s="": dict(ONE_TAKE)); st, ev = FJ.film_verdict("SHEJ", "short"); assert st == "pass" and ev["version"] == FJ.version("E"), ev
    assert made and all(FJ.address(list(TOPS_E)[0]) == x or x.split("v=")[1] in TOPS_E for x in made)
    monkeypatch.setattr(FJ, "measures", lambda p, s="": dict(ONE_TAKE, length_s=70.0)); st, ev = FJ.film_verdict("SHEJ", "short"); assert st == "fail" and ev["gates"] == ["length_s"]

def test_the_free_gates_are_asked_of_the_finished_file_before_a_look_is_paid(monkeypatch):
    from whatifs import shorts2 as SH
    monkeypatch.setattr(FJ, "measures", lambda p, s="": dict(ONE_TAKE)); assert SH._film_pace("x.mp4", "a", "E", "SHE1") == [] and SH._film_pace("x.mp4", "a", "A", "SHE1") == []
    monkeypatch.setattr(FJ, "measures", lambda p, s="": dict(ONE_TAKE, fade=True, length_s=70.0)); (c, why), = SH._film_pace("x.mp4", "a", "E", "SHE1"); assert c == "film_pace" and "19 to 66" in why and "fade" in why


def test_the_proof_of_the_second_form_never_runs_the_topic_gate_s_own_proof_again():
    """calibrate.yml proves the topic gate beside form D's judge. Run again for form E it would cost its Rs 66 once more, and a chance fail on its newest row would close the door for form D too."""
    import yaml
    steps = {s.get("name"): s for s in yaml.safe_load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows", "calibrate.yml"), encoding="utf-8"))["jobs"]["calibrate"]["steps"]}
    gate = next(s for n, s in steps.items() if str(n).startswith("Prove the topic gate")); assert gate["if"] == "inputs.mode != 'stills' && inputs.form != 'E'"
    assert "inputs.form" not in steps["Calibrate the film judge"]["if"]      # the judge's own step runs for every form
