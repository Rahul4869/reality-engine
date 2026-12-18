"""JOB 28 J5: the run (offline, scripted answers): a judge that meets M1 to M6 writes pass with its mark; each way of missing writes fail; the row has the agreed form."""
import copy, json, os, shutil
import pytest
from whatifs import filmjudge as FJ, governor as G, publish as P, core, models as M
from tests.s1j_kit import make_film, GOOD

TOPS = ["9_WNQtFkz3U", "jXH8kEj7Lks", "T2IXHs8UKd0", "hzKoTQZznos", "GNI6NRZRIes", "0hZsdQiiGtc"]

def _ans(score, opening="yes", **kw):
    a = {"opening_act": opening, "same_figure": "yes", "explaining": "yes", "captions_ok": "yes", "look_ok": "yes", "ends_clean": "yes", "design_changes": "no", "score": score, "why": "x"}
    a.update(kw); return a

class Rig:
    """Scripted world: per film id a function (run index) -> answer dict (or None = void)."""
    def __init__(self, monkeypatch, tmp_path, ours=3, recorded=True, public=0):
        self.mp, self.tmp = monkeypatch, tmp_path
        self.calls = {}; self.script = {}; self.cost = 0.0; self.n = 0
        js = FJ.load_set()
        for t in js["tops"]: t["recorded"] = copy.deepcopy(GOOD) if recorded else None
        self.js = js
        monkeypatch.setattr(FJ, "load_set", lambda: copy.deepcopy(self.js))
        monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (True, "ok"))
        film = make_film(tmp_path / "base.mp4", 6, shot=2); self.film = film
        os.makedirs(P._fake_drive(), exist_ok=True)
        for i in range(ours):
            sid = f"SH20261215{i:04d}"; shutil.copy(film, os.path.join(P._fake_drive(), f"d{i}"))
            core.store().append("Specials", [{"ts": "2026-12-15T10:00:00Z", "id": sid, "kind": "short", "made": "2026-12-15T09:00:00Z", "file": f"drive:d{i}", "yt_id": f"ytPUB{i}" if i < public else "", "script": "a b c", "status": "FILE_HELD"}])
        monkeypatch.setattr(FJ, "plant", lambda path, kind, out: shutil.copy(path, out) and str(out))
        monkeypatch.setattr(FJ, "measures", lambda path, script="": {"length_s": 6.0, "fade": "fade" in os.path.basename(str(path)), "third_rate_per_10s": [1, 1, 1], "median_shot_s": 2.0})
        monkeypatch.setattr(FJ, "look", self.look); monkeypatch.setattr(FJ, "_spent_inr", lambda: self.cost)
        self.tops_score = 8.0; self.flop = 3.0; self.ours_score = 2.0
    def key(self, src):
        s = str(src); return s.split("v=")[-1] if "v=" in s else os.path.basename(s)
    def look(self, src):
        k = self.key(src); run = self.calls.get(k, 0); self.calls[k] = run + 1; self.n += 1
        f = self.script.get(k) or self.default(k)
        return FJ._clean(f(run)) if callable(f) else FJ._clean(f)
    def default(self, k):
        if k in TOPS: return _ans(self.tops_score)
        if k.startswith("SH"): return _ans(self.ours_score, captions_ok="yes")
        if k.startswith("plant"):
            kind = k.split("_")[1].split(".")[0]; bad = {"text": {"captions_ok": "no"}, "slate": {"ends_clean": "no"}, "fade": {"ends_clean": "no"}}[kind]; return _ans(3, **bad)
        if k.startswith("clean"): return _ans(3)
        if k == "-zkLyHzl030": return _ans(7, design_changes="yes")
        hit = {p["hit"] for p in self.js["pairs"]}
        return _ans(self.tops_score if k in hit else self.flop)
    def run(self): return FJ.calibrate("D", work=str(self.tmp / "w"))

def rows(): return [r for r in core.store().rows("Feature_Ledger") if r.get("feature") == FJ.FEATURE]

def test_a_judge_meeting_m1_to_m6_writes_pass_with_its_mark(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path); row = rig.run()
    ev = json.loads(row["evidence"]); assert row["status"] == "pass", ev
    assert ev["mark"] == 5.0 and len(rows()) == 1          # the midpoint of the lowest top (8) and the highest of ours (2)
    assert rig.n == 2 * (len(set(TOPS) | {p["hit"] for p in rig.js["pairs"]} | {p["flop"] for p in rig.js["pairs"]}) + 1 + 3 + 20)

def test_six_of_eight_pairs_fails_m5(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path)
    for p in rig.js["pairs"][:3]: rig.script[p["flop"]] = _ans(9)          # three flops above their hits (a flop that is a top elsewhere keeps its pair's hit: P11/P15 hits are tops)
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["marks"]["M5"].startswith("5/8"), ev

def test_seven_readable_pairs_is_unproven(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path); rig.script[rig.js["pairs"][0]["flop"]] = lambda run: None          # one film cannot be read in either run
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and "(7 readable)" in ev["marks"]["M5"], ev

def test_one_rejected_film_above_a_top_fails_m6(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path); rig.script["SH202612150001.mp4"] = _ans(9)
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["mark"] is None, ev          # no gap: no mark

def test_two_runs_that_disagree_fail_m6(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path)
    for t in TOPS[:3]: rig.script[t] = lambda run: _ans(9 if run == 0 else 3)          # mean 6: above ours (2), but the runs split on the mark (4): 3 of the 10 films disagree
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["marks"]["M6"].split(" order, ")[1].startswith("7/10"), ev

def test_a_shifted_scale_moves_the_mark_only(monkeypatch, tmp_path):
    a = Rig(monkeypatch, tmp_path / "a" if (tmp_path / "a").mkdir() is None else tmp_path); a.run()
    row1 = rows()[-1]; core.store().rows("Feature_Ledger").clear()
    b = Rig(monkeypatch, tmp_path); b.tops_score, b.flop, b.ours_score = 9.0, 4.0, 3.0; row2 = b.run()
    e1, e2 = json.loads(row1["evidence"]), json.loads(row2["evidence"])
    assert row1["status"] == row2["status"] == "pass" and e1["mark"] == 5.0 and e2["mark"] == 6.0 and e1["marks"] == e2["marks"] and e1["version"] == e2["version"]

def test_three_calls_priced_over_the_bound_stop_the_run(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path); orig = rig.look
    def priced(src): a = orig(src); rig.cost += 7.0; return a          # Rs 7 a look x about 270 looks > Rs 600
    rig.cost = 0.0; monkeypatch.setattr(FJ, "look", priced); monkeypatch.setattr(FJ, "_spent_inr", lambda: 7.0)
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["why"].startswith("money") and rig.n <= 4, (ev, rig.n)          # stopped at the third call

def test_a_new_question_text_changes_the_version(monkeypatch):
    v = FJ.version(); monkeypatch.setattr(FJ, "QUESTION", FJ.QUESTION + " Be strict."); assert FJ.version() != v
    monkeypatch.setattr(FJ, "QUESTION", FJ.QUESTION.replace(" Be strict.", "")); assert FJ.version() == v
    monkeypatch.setattr(FJ, "GATES", dict(FJ.GATES, median_shot_s=(1.3, 2.0))); assert FJ.version() != v

def test_the_row_has_exactly_the_agreed_form(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path); row = rig.run()
    assert list(row) == ["ts", "episode_id", "stage", "feature", "status", "evidence", "promise"] == core.TABS["Feature_Ledger"]
    assert row["episode_id"] == "JUDGE-D" and row["stage"] == "public_door" and row["feature"] == "judge_calibrated" and row["status"] in ("pass", "fail") and row["promise"] == ""
    ev = json.loads(row["evidence"]); assert set(ev) >= {"form", "version", "mark", "marks", "rupees", "run"} and ev["form"] == "D" and ev["version"] == FJ.version()
    assert set(ev["marks"]) == {"M1", "M2", "M3", "M4", "M5", "M6"}

def test_no_start_while_a_top_has_no_recorded_numbers(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path, recorded=False); row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["why"].startswith("M1") and rig.n == 0          # not one paid call

def test_fewer_than_three_of_our_films_stops_before_any_paid_call(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path, ours=2); row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and "fewer than 3" in ev["why"] and rig.n == 0

def test_the_money_door_is_asked_once_before_the_first_call(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path); asked = []
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: asked.append((est, rig.n)) or (False, "the month is full"))
    row = rig.run(); assert asked == [(600.0, 0)] and row["status"] == "fail" and rig.n == 0

def test_the_real_set_passes_m1_on_the_four_gates_and_the_row_names_them(monkeypatch, tmp_path):
    """R1: the shipped set (the design's own four values a top) passes M1 6/6; the row names the gates M1 was proven on and the gates that are a range only."""
    rig = Rig(monkeypatch, tmp_path); monkeypatch.setattr(FJ, "load_set", lambda: json.load(open(FJ.SET_PATH, encoding="utf-8")))
    row = rig.run(); ev = json.loads(row["evidence"])
    assert ev["marks"]["M1"] == "6/6" and rig.n > 0, ev
    assert ev["m1_proven_on"] == ["length_s", "median_shot_s", "longest_shot_s", "first_change_s"]
    assert ev["m1_range_only"] == ["third_rate_per_10s", "last_shot_s", "frame0_light", "words_per_s", "fade"]

def test_a_public_film_of_ours_is_read_by_both_roads_and_the_two_scores_are_a_record_never_a_mark(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path, public=1); rig.script["ytPUB0"] = lambda run: _ans(7) if run == 0 else None; seen = []
    monkeypatch.setattr(FJ, "log", lambda msg, level="INFO", episode=None, public=None: seen.append((msg, public)))
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and ev["mark"] == 5.0 and rig.calls["ytPUB0"] == 2          # read twice by address; the mark has not moved (by file 2, by address 7)
    rec = [(m, pub) for m, pub in seen if "record" in m]; assert len(rec) == 1, seen           # one line for the one public film; the two that are not public have none
    msg, pub = rec[0]
    assert "SH202612150000" in msg and "by file 2.0, 2.0" in msg and "by address 7.0, void" in msg and "never a mark" in msg, msg
    assert pub and "SH2026" not in pub and "ytPUB" not in pub and "ytPUB" not in msg           # the log anyone can read names no film; no line names its address

def test_m2_counts_only_a_gate_failed_on_a_measured_number(monkeypatch, tmp_path):
    """A film with no script has no words a second: that holds the film, it never proves the judge. M2 asks for a gate failed on a number that was read."""
    assert FJ.code_gates(dict(GOOD, words_per_s=None)) == ["words_per_s"] and FJ.failed_measured(dict(GOOD, words_per_s=None)) == []
    assert FJ.failed_measured(dict(GOOD, length_s=30.0, words_per_s=None)) == ["length_s"] and FJ.failed_measured(dict(GOOD, fade=True)) == ["fade"]
    m = dict(GOOD); m.pop("fade"); assert FJ.code_gates(m) == ["fade"] and FJ.failed_measured(m) == []
    rig = Rig(monkeypatch, tmp_path)
    monkeypatch.setattr(FJ, "measures", lambda path, script="": dict(GOOD, words_per_s=None, fade="fade" in os.path.basename(str(path))))
    row = rig.run(); ev = json.loads(row["evidence"]); assert row["status"] == "fail" and ev["marks"]["M2"] == "0/3", ev

def test_a_master_that_cannot_be_read_is_left_out_and_never_breaks_the_run(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path, ours=4); mock = FJ.measures
    def some(path, script=""):
        if "SH202612150001" in str(path): raise ValueError("moov atom not found")
        return mock(path, script)
    monkeypatch.setattr(FJ, "measures", some); row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and ev["marks"]["M2"] == "3/3" and "SH202612150001.mp4" not in rig.calls, ev          # three are left: the run goes on without the fourth

def test_fewer_than_three_readable_masters_stop_before_any_paid_call(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path); mock = FJ.measures
    def some(path, script=""):
        if "SH202612150001" in str(path): raise ValueError("moov atom not found")
        return mock(path, script)
    monkeypatch.setattr(FJ, "measures", some); row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and "fewer than 3" in ev["why"] and rig.n == 0 and len(rows()) == 1, ev

def test_a_run_that_breaks_after_the_door_writes_fail_with_what_it_spent(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path); rig.cost = 0.5
    def broke(s): raise KeyError("a secret-looking text from https://files.example.com/d/abc123")
    monkeypatch.setattr(FJ, "judge_marks", broke); row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["why"] == "the run broke: KeyError" and ev["rupees"] == round(0.5 * rig.n, 2) and rig.n > 0 and len(rows()) == 1, ev

def test_the_whole_run_offline_on_real_files_with_real_plants_and_the_real_door(monkeypatch, tmp_path):
    """Nothing of the judge is stubbed but the set's recorded numbers: real masters from the offline Drive, real measures, real plants by ffmpeg, the real money door,
    the offline answers. The offline eye says yes to everything, so only the code half can flag a plant: the three fades are found, the run fails M3 and says so."""
    js = FJ.load_set()
    for t in js["tops"]: t["recorded"] = copy.deepcopy(GOOD)
    monkeypatch.setattr(FJ, "load_set", lambda: copy.deepcopy(js))
    film = make_film(tmp_path / "base.mp4", 9, shot=1.5); os.makedirs(P._fake_drive(), exist_ok=True)
    for i in range(3):
        shutil.copy(film, os.path.join(P._fake_drive(), f"w{i}"))
        core.store().append("Specials", [{"ts": "2026-12-15T10:00:00Z", "id": f"SH20261215{i:04d}", "kind": "short", "made": "2026-12-15T09:00:00Z", "file": f"drive:w{i}",
                                          "yt_id": "pubAAAAAAAA" if i == 0 else "", "script": "one two three four five six", "status": "FILE_HELD"}])
    n = []; real = FJ.look; monkeypatch.setattr(FJ, "look", lambda src, seconds=FJ.SECONDS: n.append(src) or real(src, seconds))
    w = tmp_path / "w"; row = FJ.calibrate("D", work=str(w)); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and "why" not in ev and len(rows()) == 1, ev
    assert ev["marks"]["M1"] == "6/6" and ev["marks"]["M2"] == "3/3" and ev["marks"]["M3"] == "3/10 planted, 10/10 clean", ev          # 9-s films fail the length gate on a read number
    assert len(n) == 2 * (len({t["id"] for t in js["tops"]} | {p[k] for p in js["pairs"] for k in ("hit", "flop")}) + 1 + 3 + 1 + 20)      # theirs + the design top + ours + one of ours by address + 20 copies
    assert sorted(os.listdir(w)) == sorted([f"SH20261215{i:04d}.mp4" for i in range(3)] + [f"plant{i}_{FJ.PLANT_KINDS[i % 3]}.mp4" for i in range(10)] + [f"clean{i}.mp4" for i in range(10)])

def test_the_money_doors_no_reaches_the_public_log_without_the_months_figures(monkeypatch, tmp_path, capsys):
    """Finding 19 (R5): the door's reason carries the month's share of the cap and its rupees: those stay in the private run log; the public line, the row and
    what the workflow prints say only that the door said no."""
    rig = Rig(monkeypatch, tmp_path)
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (False, "paused: the month is at 93% of the cap (guard 90%) - Rs 512 left"))
    row = rig.run(); ev = json.loads(row["evidence"]); out = capsys.readouterr().out
    assert row["status"] == "fail" and ev["why"] == "the money door said no" and rig.n == 0, ev
    assert "93%" not in out and "512" not in out and "the money door said no" in out, out
    assert any("93%" in r["message"] for r in core._logbuf) or any("93%" in r.get("message", "") for r in core.store().rows("Run_Log"))
