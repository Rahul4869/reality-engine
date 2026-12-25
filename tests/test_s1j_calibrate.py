"""JOB 28 J5: the run (offline, scripted answers): a judge that meets M1 to M6 writes pass with its mark; each way of missing writes fail; the row has the agreed form."""
import copy, hashlib, json, os, shutil
import pytest
from whatifs import filmjudge as FJ, governor as G, publish as P, core, models as M
from tests.s1j_kit import make_film, make_clip, GOOD

TOPS = ["9_WNQtFkz3U", "jXH8kEj7Lks", "T2IXHs8UKd0", "hzKoTQZznos", "GNI6NRZRIes", "0hZsdQiiGtc"]

BASES = ["base_h3turbo_v1", "base_heygen_v1", "base_heygen_v2"]          # JOB 35 P5: the three banked clips of ours, as whatifs/data/judge_bases/SHA256SUMS names them

def bank(folder, *films):
    """A folder as whatifs/data/judge_bases is: each named clip (a copy of films[i]; the last one again when they run out) and the SHA256SUMS that types its hash."""
    os.makedirs(folder, exist_ok=True); lines = []
    for i, name in enumerate(BASES):
        q = os.path.join(str(folder), name + ".mp4"); shutil.copy(films[min(i, len(films) - 1)], q)
        lines.append(f"{hashlib.sha256(open(q, 'rb').read()).hexdigest()} *{name}.mp4")
    with open(os.path.join(str(folder), "SHA256SUMS"), "w", encoding="utf-8") as f: f.write("\n".join(lines) + "\n")
    return str(folder)

def _ans(score, opening="yes", **kw):
    a = {"opening_act": opening, "same_figure": "yes", "explaining": "yes", "captions_ok": "yes", "look_ok": "yes", "ends_clean": "yes", "design_changes": "no", "score": score, "why": "x"}
    a.update(kw); return a

class Rig:
    """Scripted world: per film id a function (run index) -> answer dict (or None = void)."""
    def __init__(self, monkeypatch, tmp_path, ours=3, recorded=True, public=0):
        self.mp, self.tmp = monkeypatch, tmp_path; os.makedirs(tmp_path, exist_ok=True)
        self.calls = {}; self.script = {}; self.cost = 0.0; self.n = 0; self.secs = {}; self.planted = []
        js = FJ.load_set()
        for t in js["tops"]: t["recorded"] = copy.deepcopy(GOOD) if recorded else None
        self.js = js
        monkeypatch.setattr(FJ, "load_set", lambda: copy.deepcopy(self.js))
        monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (True, "ok"))
        film = make_film(tmp_path / "base.mp4", 6, shot=2); self.film = film
        os.makedirs(P._fake_drive(), exist_ok=True)
        self.bank = bank(tmp_path / "bank", film); monkeypatch.setattr(FJ, "BASES_DIR", self.bank)          # JOB 35 P5: our own banked clips with their sums
        for i in range(ours):
            sid = f"SH20261215{i:04d}"; shutil.copy(film, os.path.join(P._fake_drive(), f"d{i}"))
            core.store().append("Specials", [{"ts": "2026-12-15T10:00:00Z", "id": sid, "kind": "short", "made": "2026-12-15T09:00:00Z", "file": f"drive:d{i}", "yt_id": f"ytPUB{i}" if i < public else "", "script": "a b c", "status": "FILE_HELD"}])
        monkeypatch.setattr(FJ, "plant", lambda path, kind, out: self.planted.append((os.path.basename(str(path)), kind)) or (shutil.copy(path, out) and str(out)))
        monkeypatch.setattr(FJ, "measures", lambda path, script="": {"length_s": 6.0, "fade": "fade" in os.path.basename(str(path)), "third_rate_per_10s": [1, 1, 1], "median_shot_s": 2.0})
        monkeypatch.setattr(FJ, "look", self.look); monkeypatch.setattr(FJ, "_spent_inr", lambda: self.cost)
        self.waits = []; monkeypatch.setattr(FJ, "_wait", self.waits.append)          # the wait before a second try is never slept in a test
        self.pn = 0; self.pcalls = {}; self.pscript = {}; self.porder = []; monkeypatch.setattr(FJ, "pair_look", self.pair)          # JOB 35 P2: the pair looks
        self.tops_score = 8.0; self.flop = 3.0; self.ours_score = 2.0
    def key(self, src):
        s = str(src); return s.split("v=")[-1] if "v=" in s else os.path.basename(s)
    def look(self, src, seconds=None):
        k = self.key(src); run = self.calls.get(k, 0); self.calls[k] = run + 1; self.n += 1; self.secs[k] = seconds
        f = self.script.get(k) or self.default(k)
        return FJ._clean(f(run)) if callable(f) else FJ._clean(f)
    def default(self, k):
        if k in TOPS: return _ans(self.tops_score)
        if k.startswith("SH"): return _ans(self.ours_score, captions_ok="yes")
        if k.startswith("base_"): return _ans(4)          # a banked clip of ours: no words on it, a clean end
        if k.startswith("plant"):
            kind = k.split("_")[1].split(".")[0]; bad = {"text": {"captions_ok": "no"}, "slate": {"ends_clean": "no"}, "fade": {"ends_clean": "no"}}[kind]; return _ans(3, **bad)
        if k.startswith("clean"): return _ans(3)
        if k == "-zkLyHzl030": return _ans(7, design_changes="yes")
        hit = {p["hit"] for p in self.js["pairs"]}
        return _ans(self.tops_score if k in hit else self.flop)
    def pair(self, first, second):
        """A pair look: scripted per (first, second) as 'first' | 'second' | None (void), or a function of how often that pair was asked."""
        k = (self.key(first), self.key(second)); n = self.pcalls.get(k, 0); self.pcalls[k] = n + 1; self.pn += 1; self.porder.append(k)
        w = self.pscript.get(k, self.pdefault(*k)); w = w(n) if callable(w) else w
        return None if w is None else {"better": w, "why": "p"}
    def pdefault(self, a, b):
        if a.startswith("SH"): return "second"          # a film of ours beside a pro: the pro is chosen, in either order
        if b.startswith("SH"): return "first"
        return "first" if a in {p["hit"] for p in self.js["pairs"]} else "second"          # pro beside pro: the hit is chosen in both orders - so the first-shown film wins half the looks
    def free(self):
        """The sizing is not what this test is about: with a look and a pair look priced at nothing, the whole set is planned under any bound."""
        self.mp.setattr(FJ, "_look_inr", lambda: 0.0); self.mp.setattr(FJ, "_pair_inr", lambda: 0.0); return self
    def run(self): return FJ.calibrate("D", work=str(self.tmp / "w"))

def rows(): return [r for r in core.store().rows("Feature_Ledger") if r.get("feature") == FJ.FEATURE]

def looks_of(js, ours=3, bases=3):
    """The looks of a whole run: two passes at every film by address (the tops, the pairs, the changed design), at each film of ours and each banked clip of
    ours by file (JOB 35 P5), and at each plant the model is asked about - a text plant a clip, a slate plant a film of ours (JOB 35 P4: a fade plant is the
    code's alone, no look). No film of ours is looked at by address."""
    return 2 * (len({t["id"] for t in js["tops"]} | {p[k] for p in js["pairs"] for k in ("hit", "flop")}) + len(js.get("design_tops", [])) + ours + bases + bases + ours)

def pairs_of(ours=3, tops=6, pro_pairs=8):
    """The pair looks of a whole run (JOB 35 P2): each film of ours beside each top in both orders, and each pro pair in both orders."""
    return 2 * ours * tops + 2 * pro_pairs

def test_a_judge_meeting_m1_to_m6_writes_pass_with_its_mark(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path); row = rig.run()
    ev = json.loads(row["evidence"]); assert row["status"] == "pass", ev
    assert ev["mark"] == 5.0 and len(rows()) == 1          # the midpoint of the lowest top (8) and the highest of ours (2)
    assert rig.n == looks_of(rig.js) == 66          # theirs, the design top, ours, our 3 banked clips (JOB 35 P5), the text and slate plants (3 x 2: a fade plant gets no look)

def test_five_of_eight_pairs_fails_picking_and_never_the_door(monkeypatch, tmp_path):
    """JOB 33 Y2: M5 (a channel's hit above the SAME channel's flop) left the door. Three flops above their own hits and under every top: M5 is 5/8, the row's
    own key 'picking' says 'fail' - and the row PASSES, because the door does not read M5. JOB 35 P1: three flops above the TOPS no longer fail the door either -
    M7 (the tops above the known flops) left it too and sits with M5 under picking."""
    rig = Rig(monkeypatch, tmp_path)
    for p in rig.js["pairs"][:3]: rig.script[p["hit"]] = _ans(4.0); rig.script[p["flop"]] = _ans(5.0)          # these three hits are no tops (P11's and P15's are)
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and ev["marks"]["M5"].startswith("5/8") and ev["picking"] == "fail" and ev["marks"]["M7"] == "48/48 tops above flops", ev
    core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); rig.script.clear()
    for p in rig.js["pairs"][:3]: rig.script[p["flop"]] = _ans(9)          # three flops above their hits AND above the tops
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and ev["marks"]["M5"].startswith("5/8") and ev["picking"] == "fail" and ev["marks"]["M7"] == "30/48 tops above flops", ev

def test_seven_readable_pairs_is_unproven(monkeypatch, tmp_path):
    """Fewer than 8 readable pairs: PICKING is unproven ('fail'), whatever it won. The door does not read it (JOB 33 Y2), nor M7 (JOB 35 P1): one flop not read
    loses its six of M7's 48, two lose twelve - the row passes both times and picking says 'fail' both times."""
    rig = Rig(monkeypatch, tmp_path); rig.script[rig.js["pairs"][0]["flop"]] = lambda run: None          # one film cannot be read in either run
    row = rig.run(); ev = json.loads(row["evidence"])
    assert "(7 readable)" in ev["marks"]["M5"] and ev["marks"]["M5"].startswith("7/8") and ev["picking"] == "fail", ev
    assert row["status"] == "pass" and ev["marks"]["M7"] == "42/48 tops above flops", ev
    core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); rig.script[rig.js["pairs"][1]["flop"]] = lambda run: None
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and ev["marks"]["M7"] == "36/48 tops above flops" and ev["picking"] == "fail", ev

def test_one_rejected_film_chosen_over_the_tops_fails_m6_and_its_score_alone_fails_nothing(monkeypatch, tmp_path):
    """JOB 35 P2: M6 reads the pair looks, never the scores. A film of ours SCORED above a top leaves no gap for the old mark (None, still printed) and the door
    passes all the same; the same film CHOSEN over every top in both orders wins 6 of 18 pairs, and the door fails."""
    rig = Rig(monkeypatch, tmp_path); rig.script["SH202612150001.mp4"] = _ans(9)
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and ev["mark"] is None and ev["marks"]["M6"] == "18/18 pairs to the pro, 0 to ours, 18/18 orders agree", ev          # no gap: no mark - and no part of the door
    core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); del rig.script["SH202612150001.mp4"]
    for t in TOPS: rig.pscript[("SH202612150001.mp4", t)] = "first"; rig.pscript[(t, "SH202612150001.mp4")] = "second"
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["mark"] == 5.0 and ev["marks"]["M6"] == "12/18 pairs to the pro, 6 to ours, 18/18 orders agree", ev

def test_two_orders_that_disagree_count_for_the_pro_and_one_pair_to_ours_fails_m6(monkeypatch, tmp_path):
    """JUDGE FIX (19 Dec, run 50481554834): a pair is ONE decision over both orders - ours wins it only when chosen in BOTH; a split (the film shown first
    wins) counts for the pro. One split, then two: every pair to the pro, the door passes (the orders' agreement is printed, no part of the door). The same
    film then chosen over a top in BOTH orders: one pair to ours, and the door fails - the publish gate would pass a film on one such pair."""
    rig = Rig(monkeypatch, tmp_path); rig.pscript[("SH202612150000.mp4", TOPS[0])] = "first"
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and ev["marks"]["M6"] == "18/18 pairs to the pro, 0 to ours, 17/18 orders agree", ev
    core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); rig.pscript[("SH202612150002.mp4", TOPS[3])] = "first"
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and ev["marks"]["M6"] == "18/18 pairs to the pro, 0 to ours, 16/18 orders agree", ev
    core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); rig.pscript[(TOPS[3], "SH202612150002.mp4")] = "second"
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["marks"]["M6"] == "17/18 pairs to the pro, 1 to ours, 17/18 orders agree", ev

def test_a_shifted_scale_moves_the_mark_only(monkeypatch, tmp_path):
    a = Rig(monkeypatch, tmp_path / "a" if (tmp_path / "a").mkdir() is None else tmp_path); a.run()
    row1 = rows()[-1]; core.store().rows("Feature_Ledger").clear()
    b = Rig(monkeypatch, tmp_path); b.tops_score, b.flop, b.ours_score = 9.0, 4.0, 3.0; row2 = b.run()
    e1, e2 = json.loads(row1["evidence"]), json.loads(row2["evidence"])
    assert row1["status"] == row2["status"] == "pass" and e1["mark"] == 5.0 and e2["mark"] == 6.0 and e1["marks"] == e2["marks"] and e1["version"] == e2["version"]

def test_three_calls_priced_over_the_bound_stop_the_run(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path); orig = rig.look
    def priced(src, seconds=None): a = orig(src, seconds); rig.cost += 11.0; return a          # Rs 11 a look x 66 looks > Rs 600
    rig.cost = 0.0; monkeypatch.setattr(FJ, "look", priced); monkeypatch.setattr(FJ, "_spent_inr", lambda: 11.0)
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
    assert set(ev["marks"]) == {"M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8"} and ev["sized"] == "6 tops a film, 8 pro pairs, picking looks bought" and ev["picking_hit_chosen"] == "16/16"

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

def test_the_door_is_asked_only_what_the_growth_allowance_has_left(monkeypatch, tmp_path):
    """18 Dec: Rs 181 of the Rs 700 growth allowance used refused a Rs 600 ask. The run asks for what is left (Rs 1 aside), never more than Rs 600, never below 0."""
    rig = Rig(monkeypatch, tmp_path); asked = []
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: asked.append(est) or (False, "no"))
    for used in (181.0, 0.0, 800.0):
        monkeypatch.setattr(G, "month_spend_of", lambda p, used=used: used); rig.run()
    assert asked == [518.0, 600.0, 0.0] and rig.n == 0

def test_every_money_stop_holds_to_the_smaller_bound(monkeypatch, tmp_path):
    """The money stops hold the run to the bound the door was asked for: Rs 20 left stops the run before the look that would pass it."""
    rig = Rig(monkeypatch, tmp_path); monkeypatch.setattr(G, "month_spend_of", lambda p: 679.0)          # 700 - 679 - 1 = Rs 20 left
    rig.free(); rig.script[TOPS[0]] = _void("lost")          # JOB 35 P2: the set is priced at nothing here, so that it fits Rs 20 and the stops in ask() are what is tested
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["why"].startswith("money") and "Rs 20 " in ev["why"] and rig.n == 1, (ev, rig.n)

def test_the_real_set_passes_m1_on_the_four_gates_and_the_row_names_them(monkeypatch, tmp_path):
    """R1: the shipped set (the design's own four values a top) passes M1 6/6; the row names the gates M1 was proven on and the gates that are a range only."""
    rig = Rig(monkeypatch, tmp_path); monkeypatch.setattr(FJ, "load_set", lambda: json.load(open(FJ.SET_PATH, encoding="utf-8")))
    row = rig.run(); ev = json.loads(row["evidence"])
    assert ev["marks"]["M1"] == "6/6" and rig.n > 0, ev
    assert ev["m1_proven_on"] == ["length_s", "median_shot_s", "longest_shot_s", "first_change_s"]
    assert ev["m1_range_only"] == ["third_rate_per_10s", "last_shot_s", "frame0_light", "words_per_s", "fade"]

def test_our_rejected_films_are_looked_at_by_file_only(monkeypatch, tmp_path):
    """JOB 35 P5 (proving run 3: a private Short's address is a 403): a film of ours is never looked at by its address, public or not - no look, no 'record'
    line, and the count of looks is the same with three public films as with none."""
    rig = Rig(monkeypatch, tmp_path, public=3); seen = []; real = FJ.log
    monkeypatch.setattr(FJ, "log", lambda msg, level="INFO", episode=None, public=None: seen.append(str(msg)) or real(msg, level, episode, public))
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and ev["mark"] == 5.0 and rig.n == looks_of(rig.js), (ev, rig.n)
    assert not [k for k in rig.calls if "ytPUB" in k] and not [m for m in seen if "ytPUB" in m or "by address" in m or "film judge: record" in m], sorted(rig.calls)
    assert all(rig.calls[f"SH20261215{i:04d}.mp4"] == 2 for i in range(3)) and not hasattr(FJ, "road_record")

def test_m2_counts_only_a_gate_failed_on_a_measured_number(monkeypatch, tmp_path):
    """A film with no script has no words a second: that holds the film, it never proves the judge. M2 asks for a gate failed on a number that was read."""
    assert FJ.code_gates(dict(GOOD, words_per_s=None)) == ["words_per_s"] and FJ.failed_measured(dict(GOOD, words_per_s=None)) == []
    assert FJ.failed_measured(dict(GOOD, length_s=30.0, words_per_s=None)) == ["length_s"] and FJ.failed_measured(dict(GOOD, fade=True)) == ["fade"]
    m = dict(GOOD); m.pop("fade"); assert FJ.code_gates(m) == ["fade"] and FJ.failed_measured(m) == []
    rig = Rig(monkeypatch, tmp_path)
    monkeypatch.setattr(FJ, "measures", lambda path, script="": dict(GOOD, words_per_s=None, fade="fade" in os.path.basename(str(path))))
    row = rig.run(); ev = json.loads(row["evidence"]); assert row["status"] == "fail" and ev["marks"]["M2"] == "0/3", ev

def test_a_master_found_and_not_read_fails_the_run_before_any_paid_call(monkeypatch, tmp_path, capsys):
    """Finding 11 (R4): a film of ours that is found but cannot be fetched or measured may be the very one the judge would rank above a top - the run never
    passes without it. The row says found 4, read 3 and 'unread masters'; which film it was stays in the private run log."""
    rig = Rig(monkeypatch, tmp_path, ours=4); mock = FJ.measures
    def some(path, script=""):
        if "SH202612150001" in str(path): raise ValueError("moov atom not found")
        return mock(path, script)
    monkeypatch.setattr(FJ, "measures", some); row = rig.run(); ev = json.loads(row["evidence"]); out = capsys.readouterr().out
    assert row["status"] == "fail" and ev["why"] == "unread masters" and ev["ours_found"] == 4 and ev["ours_read"] == 3 and rig.n == 0, ev
    assert "SH202612150001" not in out and "SH202612150001" not in row["evidence"], out
    assert any("SH202612150001" in r["message"] for r in list(core._logbuf) + core.store().rows("Run_Log"))

def test_one_id_with_two_masters_is_found_and_not_read_and_stops_the_run_before_any_paid_call(monkeypatch, tmp_path, capsys):
    """Fault D (R4): two rows of one film id name two DIFFERENT Drive files - which is the master cannot be told, and the second would silently replace the
    first: the id counts as found and NOT read, the run stops before any paid call with why 'two masters for one id'; the id stays in the private log."""
    rig = Rig(monkeypatch, tmp_path); shutil.copy(rig.film, os.path.join(P._fake_drive(), "d9"))
    core.store().append("Specials", [{"ts": "2026-12-15T11:00:00Z", "id": "SH202612150001", "kind": "short", "made": "2026-12-15T09:00:00Z", "file": "drive:d9", "yt_id": "", "script": "a b c", "status": "FILE_HELD"}])
    row = rig.run(); ev = json.loads(row["evidence"]); out = capsys.readouterr().out
    assert row["status"] == "fail" and ev["why"] == "two masters for one id" and ev["ours_found"] == 3 and ev["ours_read"] == 2 and rig.n == 0, ev
    assert "SH202612150001" not in out and "SH202612150001" not in row["evidence"], out
    assert any("two masters" in r["message"] and "SH202612150001" in r["message"] for r in list(core._logbuf) + core.store().rows("Run_Log"))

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
    assert row["status"] == "fail" and ev["why"] == "the run broke: KeyError" and ev["rupees"] == round(0.5 * (rig.n + rig.pn), 2) and rig.n > 0 and rig.pn > 0 and len(rows()) == 1, ev

def test_the_whole_run_offline_on_real_files_with_real_plants_and_the_real_door(monkeypatch, tmp_path):
    """Nothing of the judge is stubbed but the set's recorded numbers: real masters from the offline Drive, real measures, real plants by ffmpeg, the real money door,
    the offline answers. The offline eye says yes to everything, so only the code half can flag a plant: the three fades are found, the run fails M3 and says so.
    JOB 35 P5: the text and the fade plants are made on our own banked clips (here three plain clips of their lengths, with their sums), the slates on our
    films (9 in all); the clean half is the six tops' own looks (JOB 33 Y3); nothing is bought twice and no film of ours is looked at by address."""
    js = FJ.load_set()
    for t in js["tops"]: t["recorded"] = copy.deepcopy(GOOD)
    monkeypatch.setattr(FJ, "load_set", lambda: copy.deepcopy(js))
    film = make_film(tmp_path / "base.mp4", 9, shot=1.5, size="720x1280"); os.makedirs(P._fake_drive(), exist_ok=True)
    clips = [make_clip(tmp_path / f"c{i}.mp4", [("0x8090A0", secs)], size="720x1280") for i, secs in enumerate((3.04, 5.25, 5.25))]          # our own banked clips: plain, no words, no fade
    monkeypatch.setattr(FJ, "BASES_DIR", bank(tmp_path / "bank", *clips))
    for i in range(3):
        shutil.copy(film, os.path.join(P._fake_drive(), f"w{i}"))
        core.store().append("Specials", [{"ts": "2026-12-15T10:00:00Z", "id": f"SH20261215{i:04d}", "kind": "short", "made": "2026-12-15T09:00:00Z", "file": f"drive:w{i}",
                                          "yt_id": "pubAAAAAAAA" if i == 0 else "", "script": "one two three four five six", "status": "FILE_HELD"}])
    n = []; real = FJ.look; monkeypatch.setattr(FJ, "look", lambda src, seconds=FJ.SECONDS: n.append(src) or real(src, seconds))
    w = tmp_path / "w"; row = FJ.calibrate("D", work=str(w)); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and "why" not in ev and len(rows()) == 1, ev
    assert ev["marks"]["M1"] == "6/6" and ev["marks"]["M2"] == "3/3" and ev["marks"]["M3"] == "3/9 planted, 0 left out: base not clean, 6/6 clean", ev          # 9-s films fail the length gate on a read number
    wide = lambda f: int(__import__("subprocess").run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip())
    files = [s for s in n if os.path.isfile(str(s))]; assert files and {wide(s) for s in files} == {360}, sorted({wide(s) for s in files})          # finding 3: every file looked at is the small copy (stranger.small_copy), never a master
    assert len(n) == looks_of(js) and not [x for x in n if "pubAAAAAAAA" in str(x)]      # theirs + the design top + ours + our 3 clips + the 6 plants the model is asked about
    assert sorted(os.listdir(w)) == sorted([f"SH20261215{i:04d}{m}.mp4" for i in range(3) for m in ("", "_master")] + [b + ".mp4" for b in BASES] + [f"plant{i}_{FJ.PLANT_KINDS[i % 3]}.mp4" for i in range(9)])

def test_the_money_doors_no_reaches_the_public_log_without_the_months_figures(monkeypatch, tmp_path, capsys):
    """Finding 19 (R5): the door's reason carries the month's share of the cap and its rupees: those stay in the private run log; the public line, the row and
    what the workflow prints say only that the door said no."""
    rig = Rig(monkeypatch, tmp_path)
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (False, "paused: the month is at 93% of the cap (guard 90%) - Rs 512 left"))
    row = rig.run(); ev = json.loads(row["evidence"]); out = capsys.readouterr().out
    assert row["status"] == "fail" and ev["why"] == "the money door said no" and rig.n == 0, ev
    assert "93%" not in out and "512" not in out and "the money door said no" in out, out
    assert any("93%" in r["message"] for r in core._logbuf) or any("93%" in r.get("message", "") for r in core.store().rows("Run_Log"))

def test_only_shorts_count_as_our_films_and_their_ids_stay_private(monkeypatch, tmp_path, capsys):
    """Finding 21 (R6): only a Short's row (kind 'short': the way shorts2 tells its own rows of the Specials tab) is one of our films; a cast intro, a special
    or a compilation of the same days is not. The row lists nothing more than the count; the ids used go to the private run log."""
    rig = Rig(monkeypatch, tmp_path)
    for i, kind in enumerate(("cast_intro", "special", "compilation")):
        shutil.copy(rig.film, os.path.join(P._fake_drive(), f"x{i}"))
        core.store().append("Specials", [{"ts": "2026-12-14T10:00:00Z", "id": f"SP20261214{i:04d}", "kind": kind, "made": "2026-12-14T09:00:00Z", "file": f"drive:x{i}", "yt_id": "", "script": "a b", "status": "MADE"}])
    row = rig.run(); ev = json.loads(row["evidence"]); out = capsys.readouterr().out
    assert row["status"] == "pass" and ev["ours_found"] == 3 and not [k for k in rig.calls if k.startswith("SP2026")], (ev, rig.calls)
    assert "SH20261215" not in out and "SH20261215" not in row["evidence"], out
    assert any("SH202612150002" in r["message"] for r in list(core._logbuf) + core.store().rows("Run_Log"))

def test_the_text_and_fade_plants_are_made_on_our_own_banked_clips_and_the_slates_on_our_films(monkeypatch, tmp_path):
    """Finding 6 (R2): a plant is a distinct observation. JOB 35 P5: each banked clip of ours (AI-made, no captions) gets the text and the fade once, each
    rejected film of ours the slate once, at most PLANTED in all. Each clip is looked at twice by file: its own captions_ok decides whether its text plant
    counts (base_clean, as before). No clean copy is bought: the clean half is the tops' own looks (JOB 33 Y3)."""
    rig = Rig(monkeypatch, tmp_path); row = rig.run(); ev = json.loads(row["evidence"])
    assert sorted(rig.planted) == sorted([(b + ".mp4", k) for b in BASES for k in ("text", "fade")] + [(f"SH20261215{i:04d}.mp4", "slate") for i in range(3)]), rig.planted
    assert [k for _f, k in rig.planted] == list(FJ.PLANT_KINDS) * 3 and all(rig.calls[b + ".mp4"] == 2 for b in BASES), (rig.planted, sorted(rig.calls))
    assert not [k for k in rig.calls if k.startswith("clean")] and row["status"] == "pass" and ev["marks"]["M3"] == "9/9 planted, 0 left out: base not clean, 6/6 clean", ev
    rig.script["SH202612150001.mp4"] = _ans(2, captions_ok="no"); core.store().rows("Feature_Ledger").clear(); rig.calls.clear()
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and ev["marks"]["M3"] == "9/9 planted, 0 left out: base not clean, 6/6 clean", ev          # a film of ours that reads badly on captions costs no plant: no text plant stands on it
    rig.script.clear(); rig.script["base_heygen_v1.mp4"] = lambda run: _ans(4, captions_ok=("yes", "no", "no")[run]); core.store().rows("Feature_Ledger").clear(); rig.calls.clear()
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and ev["marks"]["M3"] == "8/8 planted, 1 left out: base not clean, 6/6 clean" and rig.calls["base_heygen_v1.mp4"] == 3, ev          # a clip whose own captions are not ok in two of its three looks (JOB 35 P3): its text plant is left out (Y4)

def test_four_films_of_ours_take_ten_plants_and_no_clip_gets_a_fault_twice(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path, ours=5); rig.run()
    assert len(rig.planted) == 10 == FJ.PLANTED and rig.planted[9] == ("SH202612150003.mp4", "slate") and len(set(rig.planted)) == 10, rig.planted          # the fourth film's slate; a fifth film gets none
    assert sorted(rig.planted[:9]) == sorted([(b + ".mp4", k) for b in BASES for k in ("text", "fade")] + [(f"SH20261215{i:04d}.mp4", "slate") for i in range(3)])

def test_the_banked_clips_are_read_with_their_sums_and_a_missing_or_changed_one_stops_the_run_at_nothing_spent(monkeypatch, tmp_path):
    """JOB 35 P5: bases() gives the clips SHA256SUMS names, each checked against its typed hash. A list that cannot be read, a clip that is missing and a clip
    that is not the banked one each stop the run before the money door is asked: no look, Rs 0, and the row says how many clips are not there."""
    rig = Rig(monkeypatch, tmp_path); got = FJ.bases()
    assert [n for n, _p in got] == BASES and all(os.path.isfile(q) and os.path.dirname(q) == rig.bank for _n, q in got), got
    v = FJ.version(); asked = []; monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: asked.append(est) or (True, "ok"))
    with open(os.path.join(rig.bank, "base_heygen_v2.mp4"), "ab") as f: f.write(b"x")          # one byte more: not the banked clip
    with pytest.raises(ValueError): FJ.bases()
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["why"] == "bases: 1 of 3 banked clips are missing or are not the banked ones" and rig.n == 0 and ev["rupees"] == 0 and not asked, ev
    os.remove(os.path.join(rig.bank, "base_heygen_v1.mp4")); core.store().rows("Feature_Ledger").clear()
    ev = json.loads(rig.run()["evidence"]); assert ev["why"] == "bases: 2 of 3 banked clips are missing or are not the banked ones" and rig.n == 0, ev
    with open(os.path.join(rig.bank, "SHA256SUMS"), "w", encoding="utf-8") as f: f.write("not a list\n")
    with pytest.raises(ValueError): FJ.bases()
    core.store().rows("Feature_Ledger").clear(); ev = json.loads(rig.run()["evidence"]); assert ev["why"] == "bases: the list names 0 clips, fewer than 3" and rig.n == 0 and FJ.MIN_BASES == 3, ev
    assert FJ.version() != v          # the list of the banked clips is part of what makes the judge THIS judge

def test_the_repositorys_own_list_names_three_clips_and_a_clip_that_is_there_is_the_banked_one():
    """The repository's own folder (whatifs/data/judge_bases): its list names the three clips; every clip that IS there has the typed hash; the ignore file lets
    a clip of that folder in. While a clip is missing, bases() refuses - the run stops at nothing spent and never plants on something else."""
    folder = FJ.BASES_DIR; names = []
    for line in open(os.path.join(folder, "SHA256SUMS"), encoding="utf-8").read().split("\n"):
        if line.strip(): h, n = line.split(); n = n.lstrip("*"); names.append(n); q = os.path.join(folder, n); assert not os.path.isfile(q) or hashlib.sha256(open(q, "rb").read()).hexdigest() == h, n
    assert sorted(names) == [b + ".mp4" for b in BASES]
    if all(os.path.isfile(os.path.join(folder, n)) for n in names): assert [n for n, _p in FJ.bases()] == BASES
    else:
        with pytest.raises(ValueError): FJ.bases()
    ig = open(os.path.join(os.path.dirname(os.path.dirname(folder)), "..", ".gitignore"), encoding="utf-8").read().split("\n")
    assert "!whatifs/data/judge_bases/*.mp4" in ig and ig.index("!whatifs/data/judge_bases/*.mp4") > ig.index("*.mp4")

def test_a_plant_that_cannot_be_measured_stops_the_run_before_any_paid_call(monkeypatch, tmp_path):
    """Finding 13: every copy is made and measured BEFORE the first paid look - a copy that cannot be read breaks the run at Rs 0, never after the whole spend."""
    rig = Rig(monkeypatch, tmp_path); mock = FJ.measures
    def some(path, script=""):
        if "plant4" in str(path): raise ValueError("moov atom not found")
        return mock(path, script)
    monkeypatch.setattr(FJ, "measures", some); row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["why"] == "the run broke: ValueError" and rig.n == 0 and ev["rupees"] == 0, ev

def test_the_row_says_apart_how_many_pairs_the_opening_question_alone_picks(monkeypatch, tmp_path):
    """Finding 7 (R3): a pair is won when the hit's score is above the flop's AND its opening answer is not below the flop's (a tie on the opening still wins);
    the row says apart how many pairs the opening question ALONE ranks the hit above the flop, so nobody reads M5 as the opening question's own proof."""
    rig = Rig(monkeypatch, tmp_path); row = rig.run(); ev = json.loads(row["evidence"])
    assert ev["marks"]["M5"].startswith("8/8") and ev["m5_opening_picks"] == "0/8", ev          # every opening 'yes': the scores alone won the pairs
    for p in rig.js["pairs"][:3]: rig.script[p["flop"]] = _ans(3.0, opening="partly")
    core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); row = rig.run(); ev = json.loads(row["evidence"])
    assert ev["marks"]["M5"].startswith("8/8") and ev["m5_opening_picks"] == "3/8", ev
    y, p_ = FJ._clean(_ans(7)), FJ._clean(_ans(9, opening="partly"))
    S_ = {"tops": {}, "pairs": [("h", "f")], "reads": {"h": [p_, p_], "f": [y, y]}, "ours": {}, "planted": [], "clean": []}
    assert FJ.judge_marks(S_)["M5"] == (0, 1)          # the hit's opening below the flop's: not won, whatever its score

def test_an_address_asks_75_seconds_and_only_the_changed_design_asks_180(monkeypatch, tmp_path):
    """Finding 15: the tops and the pairs are 45-75 s films - an address read asks their first 75 s; the changed-design top alone runs longer (180 s)."""
    rig = Rig(monkeypatch, tmp_path); rig.run()
    assert FJ.SECONDS == 75 and rig.secs["-zkLyHzl030"] == 180, rig.secs
    assert {rig.secs[k] for k in set(TOPS) | {p[w] for p in rig.js["pairs"] for w in ("hit", "flop")}} == {75}, rig.secs

def test_a_road_whose_first_three_looks_are_void_stops_the_run(monkeypatch, tmp_path):
    """Finding 15: when Google refuses a road (every look void), the run stops after that road's first 3 looks - not after paying for every look of the other."""
    rig = Rig(monkeypatch, tmp_path); rig.default = lambda k: (lambda run: None) if not k.endswith(".mp4") else _ans(2)
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["why"].startswith("void: the first 3 looks by address") and rig.n == 3, (ev, rig.n)
    rig2 = Rig(monkeypatch, tmp_path / "b" if (tmp_path / "b").mkdir() is None else tmp_path)
    base = rig2.default; rig2.default = lambda k: (lambda run: None) if k.endswith(".mp4") else base(k)
    core.store().rows("Feature_Ledger").clear(); row = rig2.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["why"].startswith("void: the first 3 looks by file") and rig2.n == 21 + 3, (ev, rig2.n)

def _void(code):
    def f(run): FJ._VOID["why"] = code; return None
    return f

def test_a_look_that_failed_on_the_way_is_tried_once_more_and_only_once(monkeypatch, tmp_path):
    """Finding 16 (R2): a look that failed in transport (Google's 429 or 5xx, a timeout) is tried ONE more time, inside the same money check; a second
    transport failure leaves it void; a look void for another reason (an answer that cannot be read) is never tried again."""
    rig = Rig(monkeypatch, tmp_path)
    rig.script[TOPS[0]] = lambda run: _void("transport")(run) if run == 0 else _ans(8.0)
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and rig.calls[TOPS[0]] == 3, (ev, rig.calls[TOPS[0]])
    core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); rig.script = {TOPS[1]: _void("transport"), TOPS[2]: _void("unread")}
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and rig.calls[TOPS[1]] == 4 and rig.calls[TOPS[2]] == 2, (ev, rig.calls)          # two runs x (a look + one more try); two runs x one look

def test_a_look_that_timed_out_counts_its_worst_case_and_a_run_near_the_bound_stops_instead_of_trying_again(monkeypatch, tmp_path):
    """Fault A (R2): a look that timed out, or lost its connection after sending ('lost'), may still be billed - each such try counts the most one look can
    cost (_worst_inr), so the retry is weighed with it; Google's 429 or 5xx ('transport') is not billed and counts what was booked (Rs 0 here)."""
    rig = Rig(monkeypatch, tmp_path); mine = "SH202612150002.mp4"          # a film of ours, late in the pass: two worst cases among the first three looks would stop the run on its measured price (JOB 35 P3: 85 looks are priced)
    rig.script[mine] = lambda run: _void("lost")(run) if run < 2 else _ans(2.0)
    ev = json.loads(rig.run()["evidence"])
    assert rig.calls[mine] == 3 and ev["rupees"] == pytest.approx(round(2 * FJ._worst_inr(6.0), 2)), (ev, rig.calls[mine])          # timed out twice in pass 1: two worst cases of a 6-second file
    core.store().rows("Feature_Ledger").clear(); rig.calls.clear()
    del rig.script[mine]; rig.script[TOPS[0]] = lambda run: _void("transport")(run) if run < 2 else _ans(8.0)
    ev = json.loads(rig.run()["evidence"]); assert rig.calls[TOPS[0]] == 3 and ev["rupees"] == 0, ev
    core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); rig.n = 0
    monkeypatch.setattr(FJ, "CALIB_MOST_INR", 20.0); rig.free(); rig.script[TOPS[0]] = _void("lost")          # the set priced at nothing: it fits Rs 20
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["why"].startswith("money") and rig.n == 1 and rig.calls[TOPS[0]] == 1, (ev, rig.n)          # 12.2 counted + 12.2 more > 20: never tried again

def test_a_look_tried_again_waits_first_and_only_then_and_the_clock_is_read_after_the_wait(monkeypatch, tmp_path):
    """F16: a per-minute 429 is not over at once - the one more try waits RETRY_WAIT_S (45 s) first; no other look waits. The 100-minute clock is read
    after the wait, so a wait that runs past it stops the run before the try."""
    import time
    rig = Rig(monkeypatch, tmp_path); said = []; orig = rig.look
    monkeypatch.setattr(FJ, "_wait", lambda s: said.append(("wait", s)))
    monkeypatch.setattr(FJ, "look", lambda src, seconds=None: said.append(("look", rig.key(src))) or orig(src, seconds))
    rig.script[TOPS[0]] = lambda run: _void("transport")(run) if run == 0 else _ans(8.0)
    rig.run()
    assert FJ.RETRY_WAIT_S == 45 and [w for w in said if w[0] == "wait"] == [("wait", 45)], said
    i = said.index(("wait", 45)); assert said[i - 1] == ("look", TOPS[0]) and said[i + 1] == ("look", TOPS[0]), said[:5]
    core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); rig.n = 0; real = time.time
    monkeypatch.setattr(FJ, "_wait", lambda s: monkeypatch.setattr(time, "time", lambda: real() + FJ.CLOCK_STOP_S + 60))
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["why"].startswith("time") and rig.n == 1, (ev, rig.n)

def test_only_a_failure_on_the_way_counts_as_transport():
    import requests
    assert FJ._transport(RuntimeError("Gemini 429: too many")) and FJ._transport(RuntimeError("Gemini 503: unavailable")) and FJ._transport(requests.exceptions.ReadTimeout())
    assert FJ._transport(requests.exceptions.ConnectionError()) and not FJ._transport(RuntimeError("Gemini 400: bad request"))
    assert not FJ._transport(ValueError("model did not return valid JSON")) and not FJ._transport(RuntimeError("Gemini 4290: x"))

def test_no_look_is_bought_that_could_take_the_run_past_the_bound(monkeypatch, tmp_path):
    """R2: before EVERY paid look (a second try included) the money so far plus the most one more look can cost - its seconds at LOW and the whole output
    room, at the booked price, or the dearest look so far if that was more - stays within the bound; else the run stops cleanly before it: the row is
    'fail', its why starts 'money' and says what was looked at and what was not."""
    rig = Rig(monkeypatch, tmp_path); monkeypatch.setattr(FJ, "_spent_inr", lambda: 295.0)
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["why"].startswith("money") and rig.n + rig.pn == 2 and rig.pn == 1 and ev["rupees"] == 590.0, (ev, rig.n)          # the first pair look and one look: 295 + 295 = 590; one more could be 885
    assert "stopped before pass 1, the tops and pairs" in ev["why"] and "2 looks made, 116 not made" in ev["why"], ev["why"]          # 66 looks and 52 pair looks
    assert 14.2 < FJ._worst_inr(75) < 14.8 and FJ._worst_inr(180) > FJ._worst_inr(75)          # 7,500 + the text in at $2, 9,000 out at $12 a million, Rs 117 a dollar. MOVED BY the dollar at Rs 117 (JOB 34 Z6, kept through the merge of main): it was 12.0 to 12.5 at Rs 99
    core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); rig.n = 0
    monkeypatch.setattr(FJ, "CALIB_MOST_INR", 20.0); monkeypatch.setattr(FJ, "_spent_inr", lambda: 5.0); rig.free()          # the set priced at nothing: it fits Rs 20
    row = rig.run(); ev = json.loads(row["evidence"])
    assert ev["why"].startswith("money") and rig.n == 1 and rig.pn == 2, (ev, rig.n, rig.pn)          # Rs 5 a look so far (the first pair look and one look), but one more could cost Rs 12.2: 10 + 12.2 > 20 - the third is never bought

def test_the_run_stops_itself_before_the_jobs_time_runs_out(monkeypatch, tmp_path):
    """Finding 14: no look starts CLOCK_STOP_S (100 minutes) after the job started (JUDGE_T0, written by the workflow's first step): the run writes 'fail'
    with why 'time' and what was looked at, inside the job's 120 minutes - a look in flight (600 s at most) and the row still fit."""
    import time
    assert FJ.CLOCK_STOP_S == 100 * 60
    rig = Rig(monkeypatch, tmp_path); monkeypatch.setenv("JUDGE_T0", str(time.time() - 101 * 60))
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["why"].startswith("time") and "0 looks made, 118 not made" in ev["why"] and rig.n == 0 and rig.pn == 0, ev
    core.store().rows("Feature_Ledger").clear(); monkeypatch.setenv("JUDGE_T0", str(time.time()))
    assert rig.run()["status"] == "pass"

def test_a_new_model_behind_the_role_changes_the_version_and_the_row_names_it(monkeypatch, tmp_path):
    """Finding 10: the model behind the role is part of the judge - when the Models tab moves the role to another model, a pass of the old one is unproven."""
    rig = Rig(monkeypatch, tmp_path)          # first: the rig's own banked clips are part of the version too (JOB 35 P5)
    monkeypatch.setattr(M, "model", lambda role: "pro-a" if role == FJ.LOOK_ROLE else None); v = FJ.version()
    monkeypatch.setattr(M, "model", lambda role: "pro-b" if role == FJ.LOOK_ROLE else None); assert FJ.version() != v
    monkeypatch.setattr(M, "model", lambda role: "pro-a" if role == FJ.LOOK_ROLE else None); assert FJ.version() == v
    ev = json.loads(rig.run()["evidence"])
    assert ev["model"] == "pro-a" and ev["version"] == v, ev

def test_the_runs_spend_is_counted_in_the_growth_allowance_the_door_asked(monkeypatch, tmp_path):
    """Finding 9: the door lets the Rs 600 through the growth allowance, so the run's spend is booked there - every cost row of the run carries a GROWTH_ITEMS
    prefix (core.cost_mark) and the allowance's month total counts it; a second tap meets what is left."""
    rig = Rig(monkeypatch, tmp_path); orig = rig.look
    def booked(src, seconds=None): a = orig(src, seconds); core.cost("gemini_pro", "google", 100, 0.01, role=""); return a          # as models._gemini books a call
    monkeypatch.setattr(FJ, "look", booked); rig.run(); core.flush_costs()
    rows = core.store().rows("Cost_Log"); assert len(rows) == rig.n and all(str(r.get("role")).startswith("advisor:film_judge:") for r in rows), rows[:2]
    assert G.month_spend_of(G._prefixes("GROWTH_ITEMS")) == pytest.approx(sum(float(r["inr"]) for r in rows)) and float(rows[0]["inr"]) > 0
    core.cost("gemini_pro", "google", 100, 0.01, role=""); core.flush_costs(); assert core.store().rows("Cost_Log")[-1]["role"] == ""          # outside the run: no mark

def test_each_run_tells_its_own_line_and_a_stop_that_looked_at_nothing_says_not_checked(monkeypatch, tmp_path):
    """Finding 8: each run's line is its own row (keyed by the run), never swallowed by an earlier run's line still open; a stop that looked at nothing
    (M1, too few films, the money door, a copy that cannot be read) says 'was not checked', never 'was checked'."""
    rig = Rig(monkeypatch, tmp_path); monkeypatch.setenv("GITHUB_RUN_ID", "101")
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (False, "no")); rig.run()
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (True, "ok")); monkeypatch.setenv("GITHUB_RUN_ID", "102"); rig.run()
    said = [r["text"] for r in core.store().rows("Owner_Actions") if r.get("kind") == "advisor"]
    assert len(said) == 2 and said[0].startswith("The film judge was not checked: the money door said no.") and said[1].startswith("The film judge was checked: it passed (beside our rejected films it chose the pro Short in 18 of 18 pairs, each pair seen in both orders). Cost Rs "), said          # JOB 35 P2: the door's sentence is the pairwise mark's

def test_the_entry_writes_its_costs_and_log_before_it_exits_and_catches_a_cancel(monkeypatch):
    """Finding 5: `python -m whatifs.filmjudge calibrate D` writes every cost row and log line still buffered before it exits, and a cancel or GitHub's
    time limit (SIGTERM / SIGINT) writes them first through the handler every job of cli has (cli._on_stop)."""
    import runpy, signal, sys, time
    from whatifs import cli
    got = {}; monkeypatch.setattr(signal, "signal", lambda s, h: got.__setitem__(s, h)); monkeypatch.setattr(sys, "argv", ["filmjudge", "calibrate", "D"])
    core._last_cost_flush[0] = time.time(); core.cost("gemini_pro", "google", 1, 0.005, role="x"); assert core._cost_buf          # still in the buffer
    with pytest.raises(SystemExit) as ex: runpy.run_module("whatifs.filmjudge", run_name="__main__")
    assert ex.value.code == 1 and got.get(signal.SIGTERM) is cli._on_stop and got.get(signal.SIGINT) is cli._on_stop, got
    assert not core._cost_buf and not core._logbuf and core.store().rows("Cost_Log")
    assert any("film judge: stopped - fewer than 3" in r["message"] for r in core.store().rows("Run_Log"))

def test_the_entry_prints_the_status_and_the_run_id_only(monkeypatch, capsys):
    """Fault B (R5): the Actions log is public - the entry prints the row's status and the run's id, nothing of its evidence (its rupees, its why, its
    marks); the evidence goes to the private run log."""
    import re, runpy, signal, sys
    monkeypatch.setattr(signal, "signal", lambda s, h: None); monkeypatch.setattr(sys, "argv", ["filmjudge", "calibrate", "D"]); monkeypatch.setenv("GITHUB_RUN_ID", "4242")
    with pytest.raises(SystemExit): runpy.run_module("whatifs.filmjudge", run_name="__main__")
    last = capsys.readouterr().out.strip().splitlines()[-1]; ev = json.loads(rows()[-1]["evidence"])
    assert last == "fail 4242" and not re.search(r"Rs\s*\d", last) and not [k for k in ev if k != "run" and k in last], (last, sorted(ev))
    assert any('"rupees"' in r["message"] and "fewer than 3" in r["message"] for r in core.store().rows("Run_Log"))

# ---- JOB 31 F3: a fault of READING stops the run at once (the first paid run made 68 looks; 32 of them could not be read) -------------------------------
def test_three_unread_looks_in_a_row_stop_the_run(monkeypatch, tmp_path, capsys):
    """Three looks in a row whose answer cannot be read are a fault of reading, not a verdict: the run stops at once - the row is 'fail' with why 'the answers
    cannot be read (3 in a row)' and nothing more is paid. Here the REAL look runs offline and its stand-in answer is unreadable: 3 looks are paid, not 66 (and the one pair look bought before them, which was read)."""
    real = FJ.look; rig = Rig(monkeypatch, tmp_path); rig.cost = 2.5; paid = []
    monkeypatch.setattr(FJ, "_fake_answer", lambda src: {"opening_act": "it depends on who is watching", "score": "good", "why": "x"})
    monkeypatch.setattr(FJ, "look", lambda src, seconds=FJ.SECONDS: paid.append(src) or real(src, seconds))
    row = rig.run(); ev = json.loads(row["evidence"]); out = capsys.readouterr().out
    assert row["status"] == "fail" and ev["why"] == "the answers cannot be read (3 in a row)" and len(paid) == 3 and len(rows()) == 1, (ev, len(paid))
    assert ev["rupees"] == 10.0 and rig.pn == 1 and ev["ours_found"] == 3 and ev["mark"] is None and ev["marks"] == {}, ev          # what the three looks cost is on the row; no mark is claimed
    assert out.count("void (unread)") == 3 and "it depends" not in out and "shape" not in out, out
    assert sum(1 for r in list(core._logbuf) + core.store().rows("Run_Log") if "its shape: dict{opening_act: str 'it depends o'" in r["message"]) == 3          # F2: the cause can be seen
    said = [r["text"] for r in core.store().rows("Owner_Actions") if r.get("kind") == "advisor"]
    assert said and said[-1].startswith("The film judge was checked and did not pass: the answers cannot be read (3 in a row)."), said

def test_an_answer_that_is_read_breaks_the_row_of_unread_looks_and_no_other_void_does(monkeypatch, tmp_path):
    """Only an answer that WAS read shows that reading works: it starts the count again (two unread, one read, two unread: the run goes on to its end). A look
    void for another reason says nothing about reading: it neither counts nor starts the count again. An unread look is never tried again."""
    assert FJ.UNREAD_STOP == 3
    rig = Rig(monkeypatch, tmp_path); ids = [t["id"] for t in rig.js["tops"]]
    for i in (0, 1, 3, 4): rig.script[ids[i]] = _void("unread")          # the first pass: unread, unread, READ, unread, unread, read ...; the second pass the same
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and "why" not in ev and rig.n == looks_of(rig.js) and ev["marks"]["M4"].startswith("2/6 tops"), (ev, rig.n)          # judged to its end: a verdict, not a stop
    core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); rig.n = 0
    rig.script = {ids[1]: _void("unread"), ids[2]: _void("unread"), ids[3]: _void("error"), ids[4]: _void("unread")}          # read, unread, unread, another void, unread
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["why"] == "the answers cannot be read (3 in a row)" and rig.n == 5 and rig.calls[ids[4]] == 1, (ev, rig.n)
    core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); rig.n = 0
    rig.script = {ids[0]: _void("unread"), ids[1]: _void("unread"), ids[2]: _void("error")}          # the first 3 looks by address void, two of them unread: the older stop (the road) still stands
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["why"].startswith("void: the first 3 looks by address") and rig.n == 3, (ev, rig.n)

# ---- JOB 31 F4: a film Google refuses to read by its address ------------------------------------------------------------------------------------------
def test_a_film_denied_on_the_address_road_is_never_tried_again_and_counts_as_not_read(monkeypatch, tmp_path, capsys):
    """The REAL look and the real run, Google scripted: one flop's address answers 403 in both passes. It is asked once a pass (no wait, no second try), the
    run goes on to its end, and the film counts as not read - its pair is not readable (7 readable), so picking is unproven; and here every address answers the
    same score, so no top stands ABOVE a flop (M7 0/48: printed, picking's). The row is 'fail' by M3: the scripted eye flags no plant."""
    real = FJ.look; rig = Rig(monkeypatch, tmp_path); flop = rig.js["pairs"][0]["flop"]; asked = []
    def google(role, system, prompt, mt, t, s, j, **k):
        src = k["video"][0] or "file"; asked.append(src)
        if src == FJ.address(flop): raise RuntimeError('Gemini 403: {"error": {"status": "PERMISSION_DENIED"}}')
        return json.dumps(_ans(8.0 if src != "file" else 2.0))
    monkeypatch.setattr(FJ, "FAKE", False); monkeypatch.setattr(M, "_gemini", google); monkeypatch.setattr(M, "last_call", lambda: {"role": FJ.LOOK_ROLE})
    monkeypatch.setattr(FJ, "look", real); row = rig.run(); ev = json.loads(row["evidence"]); out = capsys.readouterr().out
    assert asked.count(FJ.address(flop)) == 2 and rig.waits == [] and len(asked) == looks_of(rig.js), (asked.count(FJ.address(flop)), rig.waits, len(asked))
    assert row["status"] == "fail" and "why" not in ev and "(7 readable)" in ev["marks"]["M5"] and ev["picking"] == "fail" and ev["marks"]["M7"] == "0/48 tops above flops", ev
    assert out.count("void (denied)") == 2 and "PERMISSION" not in out and flop not in out, out

# ---- JOB 32 W1: what each look ANSWERED is kept (the second paid run read every answer, failed M3, M4 and M5, and why was not seen) ----------------------
KEPT_PUBLIC = {f"film judge: the answers of {k} are kept (in the run log)" for k in ("a top", "a pair", "one of our films", "one of our own clips", "a plant", "a pair look")}

def test_what_every_look_answered_is_kept_in_the_private_run_log_and_nowhere_public(monkeypatch, tmp_path, capsys):
    """After the two passes and BEFORE the marks, one private line a film read: a pair's hit and flop with the score and the opening of each pass and their
    means; a top's every yes/no field and score of each pass; a plant's kind, its fade and captions_ok / ends_clean of each pass; the same three of each film
    of ours; the first 80 characters of each 'why'. The line anyone can read (public=) holds no film id and no answer."""
    rig = Rig(monkeypatch, tmp_path, public=1); p = rig.js["pairs"][0]; top = TOPS[1]; long = "thehandreachesfortheglass" * 8          # 200 characters and no space: the cut is seen at the 81st
    rig.script[p["hit"]] = lambda run: _ans(8.5 if run == 0 else 7.5, opening="partly" if run == 0 else "yes", why=f"hit look {run + 1} {long}")
    rig.script[p["flop"]] = lambda run: _ans(6.0, opening="no", why="flop look 1") if run == 0 else None          # its second look is void
    rig.script[top] = lambda run: _ans(9.0 if run == 0 else 8.0, explaining="no" if run == 0 else "yes", captions_ok="no", same_figure="none", design_changes="yes" if run else "no", why=f"top look {run + 1}")
    rig.script["SH202612150001.mp4"] = lambda run: _ans(2.5, captions_ok="no" if run == 0 else "yes", ends_clean="no", why="ours\nwhy")
    rig.script["base_heygen_v1.mp4"] = lambda run: _ans(4, captions_ok=("no", "yes", "no")[run], why="clip")          # JOB 35 P5: a banked clip of ours; P3: its captions differ, and its third look says no
    seen = []; real = FJ.log
    monkeypatch.setattr(FJ, "log", lambda msg, level="INFO", episode=None, public=None: seen.append((str(msg), public)) or real(msg, level, episode, public))
    rig.run(); out = capsys.readouterr().out; kept = [(m, pub) for m, pub in seen if m.startswith("film judge: kept ")]; line = lambda start: [m for m, _ in kept if m.startswith("film judge: kept " + start)]
    assert len(kept) == 6 + 1 + 8 + 3 + 3 + 3 + 9 + 18 + 8, [m[:40] for m, _ in kept]          # the tops, the changed design, the pairs, our films (a line, and a line at the publish gate), our own clips, the plants; JOB 35 P2: the 18 pairs of ours and a top, the 8 pro pairs
    pair = line("pair 1: ")[0]
    assert f"hit {p['hit']} score 8.5, 7.5 (mean 8.0) opening partly, yes (mean 0.75)" in pair and f"flop {p['flop']} score 6.0, void (mean -) opening no, void (mean -)" in pair, pair
    why = f"hit look 1 {long}"; assert why[:80] in pair and why[:81] not in pair and "why flop: flop look 1 | void" in pair, pair          # 80 characters of a why, never more
    assert line(f"top {top} (realistic): ")[0].endswith(
        "pass 1: score 9.0 opening yes explaining no captions_ok no look_ok yes same_figure - design_changes no ends_clean yes; "
        "pass 2: score 8.0 opening yes explaining yes captions_ok no look_ok yes same_figure - design_changes yes ends_clean yes; "
        "third look: score 8.0 opening yes explaining yes captions_ok no look_ok yes same_figure - design_changes yes ends_clean yes; why: top look 1 | top look 2 | top look 3"), line(f"top {top}")          # JOB 35 P3: explaining differed - its third look is kept beside the two
    assert "score 7.0" in line("top -zkLyHzl030 (the changed design): ")[0] and "design_changes yes" in line("top -zkLyHzl030")[0] and line(f"top {TOPS[4]}: pass 1: ")
    assert line("ours SH202612150001: ")[0].endswith("fade no; pass 1: captions_ok no ends_clean no score 2.5; pass 2: captions_ok yes ends_clean no score 2.5; why: ours why | ours why"), line("ours")
    assert line("ours SH202612150001 at the publish gate (a record, never a mark): ")[0].endswith("its rows would fail (ends_clean); beside 5 tops it won both orders in 0/5 pairs: would fail") and line("ours SH202612150000 at the publish gate")[0].endswith("its rows would pass; beside 5 tops it won both orders in 0/5 pairs: would fail")          # JOB 35 P3, P2
    assert line("base base_heygen_v1: ")[0].endswith("fade no; pass 1: captions_ok no ends_clean yes score 4.0; pass 2: captions_ok yes ends_clean yes score 4.0; third look: captions_ok no ends_clean yes score 4.0; why: clip | clip | clip"), line("base")
    assert line("plant 2 (fade on base_h3turbo_v1): ")[0].endswith("counted; fade yes; no look: the code's flag alone counts for a fade"), line("plant 2")          # JOB 35 P4
    assert "fade no; pass 1: captions_ok no ends_clean yes score 3.0" in line("plant 3 (text on base_heygen_v1): ")[0] and line("plant 8 (fade on base_heygen_v2): ")
    said4 = lambda n, on: line(f"plant {n} ({on}): ")[0].split("): ")[1].split("; fade ")[0]          # JOB 33 Y4: each plant's kept line says whether it was counted
    assert said4(2, "fade on base_h3turbo_v1") == "counted" and said4(3, "text on base_heygen_v1") == "left out: base not clean", line("plant 3")
    assert said4(4, "slate on SH202612150001") == "left out: base not clean" and said4(5, "fade on base_heygen_v1") == "counted" and said4(0, "text on base_h3turbo_v1") == "counted", line("plant 4")
    logged = [r["message"] for r in list(core._logbuf) + core.store().rows("Run_Log")]; assert all(m in logged for m, _ in kept)          # each is a row of the private run log, whole
    ids = set(TOPS) | {"-zkLyHzl030", "ytPUB0"} | {p_[k] for p_ in rig.js["pairs"] for k in ("hit", "flop")} | {f"SH20261215{i:04d}" for i in range(3)}
    assert {pub for _, pub in kept} == KEPT_PUBLIC and not [i for i in ids if i in out], [i for i in ids if i in out]
    said = [l for l in out.splitlines() if "are kept" in l]; words = ("score", "opening", "explaining", "captions", "look_ok", "ends_clean", "figure", "design", "fade", "mean", "why", "hand", "void", "yes", "partly")
    assert len(said) == 59 and not [w for l in said for w in words if w in l.split("film judge: ")[1]], said[:3]
    monkeypatch.setattr(FJ, "judge_marks", lambda s: (_ for _ in ()).throw(KeyError("broke"))); seen.clear(); core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); row = rig.run()
    assert json.loads(row["evidence"])["why"] == "the run broke: KeyError" and len([m for m, _ in seen if m.startswith("film judge: kept ")]) == 59          # kept BEFORE the marks: a run whose marks break has kept them

def test_a_kept_line_fits_one_cell_of_the_run_log():
    """core.log keeps 1,500 characters of a line: the longest kept line (a pair, four reasons of 120 characters each, every id 11 long) stays far inside it."""
    a = FJ._clean(_ans(7.25, opening="partly", why="w" * 400)); m = {"fade": None}
    S_ = {"tops": {"t" * 11: {"a": [a, a], "realistic": True}, "d" * 11: {"a": [a, None], "design": True}}, "pairs": [("h" * 11, "f" * 11)], "reads": {"h" * 11: [a, a], "f" * 11: [a, a]},
          "ours": {"SH202612150000": {"m": m, "a": [a, a]}}, "planted": [("slate", m, [a, a], "SH202612150000"), ("fade", m, [a, a], "SH202612150000")], "clean": []}
    lines = FJ.kept(S_); assert lines.pop()[1].startswith("film judge: kept plant 1 (fade on SH202612150000): left out: base not clean; fade not read; ") and [k for k, _ in lines] == ["a top", "a top", "a pair", "one of our films", "one of our films", "a plant"], [k for k, _ in lines]
    gate = lines.pop(4)[1]; assert gate == "film judge: kept ours SH202612150000 at the publish gate (a record, never a mark): its rows would pass; beside 5 tops 0 of 10 looks were read: would hold", gate          # JOB 35 P3: the one line without a reason; P2: no pair look, no word
    assert max(len(l) for _, l in lines) < 700 and FJ.KEPT_WHY == 80 and all(l.count("w" * 80) >= 1 and "w" * 81 not in l for _, l in lines), [len(l) for _, l in lines]
    assert "fade not read" in lines[3][1] and "fade not read" in lines[4][1] and "pass 2: void" in lines[1][1] and lines[1][1].endswith("| void"), lines          # a fade that could not be read is said, never 'no'
    assert lines[4][1].startswith("film judge: kept plant 0 (slate on SH202612150000): counted; fade not read; pass 1: "), lines[4][1][:90]

# ---- JOB 32 W2: a void look of the run names OUR film in the private line -----------------------------------------------------------------------------
def test_a_void_look_of_the_run_names_our_film_and_its_road_in_the_private_line_only(monkeypatch, tmp_path, capsys):
    """The REAL look, offline: one film of ours and one plant answer what cannot be read, in both passes. Each void's private line names the film by our own
    id (the plant by its number and kind - a slate: no look is bought for a fade plant, JOB 35 P4) and the road 'file'; the public line names neither; the kept line of each (W1) says 'void' for both passes."""
    real = FJ.look; rig = Rig(monkeypatch, tmp_path); good = FJ._fake_answer
    monkeypatch.setattr(FJ, "_fake_answer", lambda src: {"score": "good"} if os.path.basename(str(src)) in ("SH202612150001.mp4", "plant4_slate.mp4") else good(src))
    monkeypatch.setattr(FJ, "look", real); rig.run(); out = capsys.readouterr().out
    logged = [r["message"] for r in list(core._logbuf) + core.store().rows("Run_Log")]
    assert sum(m.startswith("film judge: a look was void (unread) by file SH202612150001: ") for m in logged) == 2, [m for m in logged if "void" in m]
    assert sum(m.startswith("film judge: a look was void (unread) by file plant4_slate: ") for m in logged) == 2 and sum("a look was void" in m for m in logged) == 4
    assert out.count("film judge: a look failed - void (unread); the reason is in the run log") == 4 and "SH2026" not in out and "plant4" not in out and "by file" not in out, out
    assert [m for m in logged if m.startswith("film judge: kept ours SH202612150001: ") and m.endswith("pass 1: void; pass 2: void; why: void | void")]
    assert [m for m in logged if m.startswith("film judge: kept plant 4 (slate on SH202612150001): ") and "pass 1: void; pass 2: void" in m]

# ---- JOB 33 Y1: M7, the tops above the KNOWN FLOPS (the help desk's ruling on the design note, typed before any run reads anything) --------------------
def _S7(tops, flops, design=(0.0, 0.0), hit=(1.0, 1.0)):
    """A set for judge_marks: tops and flops = one (pass 1, pass 2) pair of scores a film, None = that pass was not read; one changed-design top; one pair a flop."""
    two = lambda sc: [None if x is None else FJ._clean(_ans(x)) for x in sc]
    S_ = {"tops": {f"top{i}": {"a": two(sc)} for i, sc in enumerate(tops)}, "pairs": [(f"hit{i}", f"flop{i}") for i in range(len(flops))],
          "reads": {}, "ours": {}, "planted": [], "clean": []}
    S_["tops"]["design"] = {"a": two(design), "design": True}
    for i, sc in enumerate(flops): S_["reads"][f"hit{i}"] = two(hit); S_["reads"][f"flop{i}"] = two(sc)
    return S_

def test_m7_counts_every_top_above_every_known_flop():
    """M7: every non-design top read in both passes against every FLOP of the pairs read in both passes, by the two runs' mean scores. A comparison is won when
    the top's mean is ABOVE the flop's (a tie loses); a top or a flop not read in both passes loses all its comparisons; the count is (won, 6 x 8 = 48)."""
    T, F = [(8.0, 8.0)] * 6, [(3.0, 3.0)] * 8; m7 = lambda t, f, **k: FJ.judge_marks(_S7(t, f, **k))["M7"]
    assert m7(T, F) == (48, 48) and m7(T, F, design=(0.0, 0.0), hit=(0.0, 0.0)) == (48, 48)          # the changed-design top and the pairs' hits are no part of it
    assert m7(T, F[:7] + [(8.0, 8.0)]) == (42, 48) and m7(T, F[:7] + [(9.5, 9.5)]) == (42, 48)      # a flop level with the tops loses its six, as one above them
    assert m7(T[:5] + [(9.0, 7.0)], F[:7] + [(8.0, 8.0)]) == (42, 48)                               # the MEANS of the two runs: 9 and 7 is 8, level with the flop's 8
    assert m7(T[:5] + [(9.0, 8.0)], F[:7] + [(8.0, 8.0)]) == (43, 48)                               # 8.5 is above 8: that one top wins it
    assert m7(T[:5] + [(8.0, None)], F) == (40, 48) and m7(T[:4] + [(None, None), (8.0, None)], F) == (32, 48)          # a top not read in both passes loses its eight
    assert m7(T, F[:7] + [(3.0, None)]) == (42, 48) and m7(T, F[:6] + [(None, 3.0), (None, None)]) == (36, 48)          # a flop not read in both passes loses its six
    assert m7([(8.0, 8.0)] * 6, [(7.0, 9.0)] * 8) == (0, 48) and m7([], F) == (0, 0)

def test_picking_needs_seven_in_eight_of_the_tops_above_the_flops(monkeypatch, tmp_path):
    """BAR['M7'] = (7, 8) as a share: 42 of 48. JOB 35 P1 (help desk 3 after proving run 3: every top, hit and flop scored 7): M7 LEFT THE DOOR - verdict() never
    reads it - and joined M5 under picking(): the row's 'picking' is 'pass' only when M5 AND M7 meet their bar. The row still prints 'k/48 tops above flops'."""
    assert FJ.BAR["M7"] == (7, 8)
    rig = Rig(monkeypatch, tmp_path); got = {}; real = FJ.judge_marks
    monkeypatch.setattr(FJ, "judge_marks", lambda s: got.setdefault("m", real(s)))
    row = rig.run(); ev = json.loads(row["evidence"]); m = got["m"]
    assert row["status"] == "pass" and m["M7"] == (48, 48) and ev["marks"]["M7"] == "48/48 tops above flops", ev
    r1 = (6, 6, [])
    assert ev["picking"] == "pass" and all(FJ.verdict(r1, dict(m, M7=x))[0] is True for x in ((42, 48), (41, 48), (0, 48), (0, 0)))          # the door never moves with M7
    assert [FJ.picking(dict(m, M7=x)) for x in ((48, 48), (42, 48), (41, 48), (0, 48), (0, 0))] == ["pass", "pass", "fail", "fail", "fail"]
    assert FJ.picking(dict(m, M7=(48, 48), M5=(6, 8))) == "fail" and FJ.picking(dict(m, M7=(48, 48), M5_readable=(7, 8))) == "fail"          # M5 AND M7, never one alone
    assert FJ.verdict(r1, dict(m, M7=(41, 48)))[1]["M7"] == "41/48 tops above flops"
    monkeypatch.setattr(FJ, "judge_marks", real); core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); flops = [p["flop"] for p in rig.js["pairs"]]
    for f in flops[:2]: rig.script[f] = _ans(8.0)          # two known flops level with the tops: 12 of the 48 comparisons are lost
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and ev["picking"] == "fail" and ev["marks"]["M7"] == "36/48 tops above flops" and ev["marks"]["M6"].startswith("18/18 pairs to the pro"), ev          # the door holds; picking is not claimed

# ---- JOB 33 Y2: the door reads M1, M2, M3, M4, M6 and M7; M5 is 'picking', its own key and its own word ------------------------------------------------
def test_m5_leaves_the_door_and_is_carried_as_picking(monkeypatch, tmp_path):
    """verdict() passes on M1, M2, M3, M4 and M6 (JOB 35 P1: M7 left it too) and never reads M5; M5 is computed and printed as before ('k/8 (n readable)') and the row's evidence carries
    it under its own key 'picking' with its own word: 'pass' only with all 8 pairs readable and 7 won - never claimed before. ONE row, as before."""
    rig = Rig(monkeypatch, tmp_path); got = {}; real = FJ.judge_marks
    monkeypatch.setattr(FJ, "judge_marks", lambda s: got.setdefault("m", real(s)))
    row = rig.run(); ev = json.loads(row["evidence"]); m = got["m"]; r1 = (6, 6, [])
    assert row["status"] == "pass" and ev["picking"] == "pass" and ev["marks"]["M5"] == "8/8 (8 readable)" and len(rows()) == 1, ev
    for m5, readable, word in (((8, 8), (8, 8), "pass"), ((7, 8), (8, 8), "pass"), ((6, 8), (8, 8), "fail"), ((0, 8), (8, 8), "fail"), ((7, 8), (7, 8), "fail"), ((0, 8), (0, 8), "fail")):
        marks = dict(m, M5=m5, M5_readable=readable); ok, text = FJ.verdict(r1, marks)
        assert ok is True and FJ.picking(marks) == word and text["M5"] == f"{m5[0]}/8 ({readable[0]} readable)", (m5, readable, ok, text["M5"])          # the door never moves with M5
    for k, bad in (("M2", (2, 3)), ("M3_planted", (8, 9)), ("M3_clean", (5, 6)), ("M4_tops", (5, 6)), ("M4_figure", (3, 4)), ("M4_design", (0, 1)), ("M6_pro", (16, 18)), ("M6_ours", 1), ("M8", (12, 16))):
        assert FJ.verdict(r1, dict(m, **{k: bad}))[0] is False, k                                                             # ... and still moves with every other mark
    assert FJ.verdict((5, 6, []), m)[0] is False and FJ.verdict(r1, dict(m, mark=None))[0] is True          # JOB 35 P2: the old mark is a printed number, no part of the door

def test_a_row_of_a_run_that_stopped_never_claims_picking(monkeypatch, tmp_path):
    """A run that stopped before its marks (the money door, too few films, a broken run) writes its one row with picking 'fail': not proven is never 'pass'."""
    rig = Rig(monkeypatch, tmp_path); monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (False, "no"))
    row = rig.run(); ev = json.loads(row["evidence"]); assert row["status"] == "fail" and ev["picking"] == "fail" and ev["marks"] == {}, ev
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (True, "ok")); monkeypatch.setattr(FJ, "judge_marks", lambda s: (_ for _ in ()).throw(KeyError("broke")))
    row = rig.run(); ev = json.loads(row["evidence"]); assert ev["why"] == "the run broke: KeyError" and ev["picking"] == "fail", ev
    assert json.loads(FJ.write_row("D", "pass", 5.0, {}, 0.0, picking="yes")["evidence"])["picking"] == "fail"          # only the word 'pass' is a pass

# ---- JOB 33 Y3: the clean half of M3 is the six tops' own two address looks; our rejected films leave it ---------------------------------------------------
def test_the_clean_half_is_the_tops_own_address_looks(monkeypatch, tmp_path):
    """A non-design top is clean in a pass when captions_ok is yes and ends_clean is yes (no fade: an address has no file), and clean when both passes say so.
    The clean half is the six tops - not our films, not the design top - and no look is bought for it."""
    rig = Rig(monkeypatch, tmp_path); got = {}; real = FJ.judge_marks
    def seen(s): got["s"] = s; return real(s)
    monkeypatch.setattr(FJ, "judge_marks", seen)
    row = rig.run(); ev = json.loads(row["evidence"]); n = rig.n
    assert row["status"] == "pass" and ev["marks"]["M3"] == "9/9 planted, 0 left out: base not clean, 6/6 clean" and len(got["s"]["clean"]) == 6, ev
    assert n == looks_of(rig.js)          # the looks of before: nothing is bought for the clean half
    def again(**script):
        rig.script.clear(); rig.script.update(script); core.store().rows("Feature_Ledger").clear(); rig.calls.clear()
        r = rig.run(); return r["status"], json.loads(r["evidence"])["marks"]
    st, mk = again(**{TOPS[2]: lambda run: _ans(8.0, ends_clean=("yes", "no", "no")[run])})          # one top, not a clean end in one pass and in its third look (JOB 35 P3): not clean
    assert st == "fail" and mk["M3"] == "9/9 planted, 0 left out: base not clean, 5/6 clean" and mk["M4"].startswith("6/6 tops"), mk          # 5 of 6 is under 9 in 10; M4 never read ends_clean
    st, mk = again(**{TOPS[0]: lambda run: _ans(8.0, captions_ok=("no", "yes", "no")[run])})
    assert st == "fail" and mk["M3"] == "9/9 planted, 0 left out: base not clean, 5/6 clean" and mk["M4"].startswith("5/6 tops"), mk
    st, mk = again(**{TOPS[5]: lambda run: _ans(8.0, ends_clean="perhaps")})                               # no answer on the field is not a yes
    assert st == "fail" and mk["M3"] == "9/9 planted, 0 left out: base not clean, 5/6 clean", mk
    st, mk = again(**{TOPS[4]: lambda run: None if run == 1 else _ans(8.0)})                               # a top not read in a pass is not clean
    assert st == "fail" and mk["M3"] == "9/9 planted, 0 left out: base not clean, 5/6 clean", mk
    st, mk = again(**{"-zkLyHzl030": _ans(7, design_changes="yes", captions_ok="no", ends_clean="no")})    # the changed design is not in the clean half
    assert st == "pass" and mk["M3"] == "9/9 planted, 0 left out: base not clean, 6/6 clean", mk
    st, mk = again(**{f"SH20261215{i:04d}.mp4": _ans(2, captions_ok="no", ends_clean="no") for i in range(3)})      # our films: in M2, M6 and the kept lines, never here
    assert st == "pass" and mk["M3"] == "6/6 planted, 3 left out: base not clean, 6/6 clean" and mk["M2"] == "3/3" and mk["M6"].startswith("18/18 pairs to the pro"), mk          # Y4: their slate plants are left out; the text plants stand on our own clips (JOB 35 P5)

def test_a_clean_top_needs_both_yeses_and_no_file():
    ok = FJ._clean(_ans(8)); two = lambda **kw: [ok, FJ._clean(_ans(8, **kw))]
    S_ = lambda clean: {"tops": {}, "pairs": [], "reads": {}, "ours": {}, "planted": [], "clean": clean}
    assert FJ.judge_marks(S_([[ok, ok]] * 6))["M3_clean"] == (6, 6) and FJ.judge_marks(S_([]))["M3_clean"] == (0, 0)
    assert FJ.judge_marks(S_([[ok, ok]] * 5 + [two(captions_ok="no")]))["M3_clean"] == (5, 6) and FJ.judge_marks(S_([[ok, ok]] * 5 + [two(ends_clean="no")]))["M3_clean"] == (5, 6)
    assert FJ.judge_marks(S_([[ok, ok]] * 5 + [[ok, None]]))["M3_clean"] == (5, 6) and FJ.judge_marks(S_([[ok, ok]] * 5 + [[ok]]))["M3_clean"] == (5, 6)
    assert FJ.clean_passed([ok, ok]) is True and FJ.clean_passed([ok, None]) is False and FJ.clean_passed([]) is False and FJ.BAR["M3_clean"] == (9, 10)

# ---- JOB 33 Y4: a plant counts only on a base clean on the field that flags it; fewer than three counted is never a pass -----------------------------------
def test_a_plant_on_a_base_not_clean_on_its_field_is_left_out_of_the_count():
    """The base's OWN two looks of the same run decide: text - the base's captions_ok yes in both; slate - its ends_clean yes in both; fade - its measured fade
    is False (then the code flag counts, and the model's 'not a clean end' counts toward it only where the base's own end was clean in both)."""
    y, no_cap, no_end = FJ._clean(_ans(2)), FJ._clean(_ans(2, captions_ok="no")), FJ._clean(_ans(2, ends_clean="no"))
    ours = {"A": {"m": {"fade": False}, "a": [y, y]},                   # clean on all three fields
            "B": {"m": {"fade": True}, "a": [no_cap, y]},               # captions not ok in ONE look; its own file fades; its end is clean in both
            "C": {"m": {"fade": False}, "a": [no_end, no_end]}}         # not a clean end; no measured fade; captions ok in both
    flag = {"text": FJ._clean(_ans(3, captions_ok="no")), "slate": FJ._clean(_ans(3, ends_clean="no")), "fade": FJ._clean(_ans(3, ends_clean="no"))}
    S_ = lambda planted: {"tops": {}, "pairs": [], "reads": {}, "ours": ours, "planted": planted, "clean": []}
    P = lambda k, b, fade=False, a=None: (k, {"fade": fade}, [a or flag[k]] * 2, b)
    m = FJ.judge_marks(S_([P(k, b) for b in "ABC" for k in FJ.PLANT_KINDS]))
    assert m["M3_planted"] == (4, 6) and m["M3_left_out"] == 3, m          # A: three counted, its text and slate flagged. B: only its slate. C: its text, and its fade counted. JOB 35 P4: no fade is flagged by the model's word
    assert FJ.judge_marks(S_([P("fade", "C", fade=True)]))["M3_planted"] == (1, 1)                                   # the code's own flag counts on a base with no measured fade
    assert FJ.judge_marks(S_([P("fade", "A"), ("fade", {"fade": True}, [], "A")]))["M3_planted"] == (1, 2)         # JOB 35 P4: the code's flag alone - the model's 'no' never flags a fade, and a flagged fade needs no look
    assert FJ.judge_marks(S_([P("fade", "B", fade=True), P("text", "B"), P("slate", "C")])) ["M3_planted"] == (0, 0)  # nothing counted is nothing flagged
    assert FJ.judge_marks(S_([P("fade", "B", fade=True), P("text", "B"), P("slate", "C")]))["M3_left_out"] == 3
    unread = dict(ours, A={"m": {"fade": None}, "a": [y, None]})                                                     # a base not read in a pass, its fade not read: clean on nothing
    assert FJ.judge_marks({"tops": {}, "pairs": [], "reads": {}, "ours": unread, "planted": [P(k, "A") for k in FJ.PLANT_KINDS] + [P("text", "Z")], "clean": []})["M3_left_out"] == 4
    # JOB 35 P5: a plant on one of our own banked clips ("bases") is counted by that clip's own two looks and its own measured fade, as a film of ours is
    clips = {"K": {"m": {"fade": False}, "a": [y, y]}, "L": {"m": {"fade": None}, "a": [no_cap, y]}}
    m = FJ.judge_marks(dict(S_([P("text", "K"), P("fade", "K", fade=True), P("text", "L"), P("fade", "L", fade=True), P("slate", "A"), P("slate", "K")]), bases=clips))
    assert m["M3_planted"] == (4, 4) and m["M3_left_out"] == 2 and m["M2"][1] == 3, m          # K: all counted and flagged; L: neither (captions not ok in one look, its fade not read); a clip is never in M2 (3 = our films)

def test_fewer_than_three_plants_counted_fails_m3_and_says_too_few_clean_bases(monkeypatch, tmp_path):
    """Never a pass on no evidence: under three plants counted, M3 fails whatever was flagged, and its printed line says 'too few clean bases (n)'."""
    rig = Rig(monkeypatch, tmp_path); got = {}; real = FJ.judge_marks
    def seen(s): got["m"] = real(s); return got["m"]
    monkeypatch.setattr(FJ, "judge_marks", seen); row = rig.run(); m = got["m"]; r1 = (6, 6, [])
    assert row["status"] == "pass" and m["M3_planted"] == (9, 9) and m["M3_left_out"] == 0 and FJ.MIN_PLANTS == 3 and FJ.BAR["M3_planted"] == (9, 10), m
    for planted, left, ok, text in (((3, 3), 6, True, "3/3 planted, 6 left out: base not clean, 6/6 clean"), ((2, 2), 7, False, "2/2 planted, 7 left out: base not clean, 6/6 clean; too few clean bases (2)"),
                                    ((0, 0), 9, False, "0/0 planted, 9 left out: base not clean, 6/6 clean; too few clean bases (0)"), ((7, 8), 1, False, "7/8 planted, 1 left out: base not clean, 6/6 clean"),
                                    ((2, 3), 6, False, "2/3 planted, 6 left out: base not clean, 6/6 clean"), ((9, 10), 0, True, "9/10 planted, 0 left out: base not clean, 6/6 clean")):
        v = FJ.verdict(r1, dict(m, M3_planted=planted, M3_left_out=left)); assert v[0] is ok and v[1]["M3"] == text, (planted, v[0], v[1]["M3"])
    # the run itself: every film of ours reads 'not a clean end', every banked clip of ours 'captions not ok', and every file fades - no plant has a clean base
    for i in range(3): rig.script[f"SH20261215{i:04d}.mp4"] = _ans(2, captions_ok="no", ends_clean="no")
    for b in BASES: rig.script[b + ".mp4"] = _ans(4, captions_ok="no")
    monkeypatch.setattr(FJ, "measures", lambda path, script="": {"length_s": 6.0, "fade": True, "third_rate_per_10s": [1, 1, 1], "median_shot_s": 2.0})
    core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["marks"]["M3"] == "0/0 planted, 9 left out: base not clean, 6/6 clean; too few clean bases (0)" and len(rig.planted) == 18, ev          # the same 9 plants are made and looked at: no new look, none fewer

def test_the_codes_flag_alone_counts_for_a_fade_and_no_look_is_bought_for_it(monkeypatch, tmp_path):
    """JOB 35 P4: the model is not asked to see a one-second end fade. A fade plant is flagged by the code's own reading of its file and by nothing else, and the
    run buys no look for it. With a code half that finds no fade anywhere, the three fade plants are counted and not flagged, whatever the model would say."""
    rig = Rig(monkeypatch, tmp_path); row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and ev["marks"]["M3"] == "9/9 planted, 0 left out: base not clean, 6/6 clean" and len(rig.planted) == 9, ev
    assert not [k for k in rig.calls if "fade" in k] and len([k for k in rig.calls if k.startswith("plant")]) == 6 and rig.n == looks_of(rig.js), sorted(rig.calls)
    monkeypatch.setattr(FJ, "measures", lambda path, script="": {"length_s": 6.0, "fade": False, "third_rate_per_10s": [1, 1, 1], "median_shot_s": 2.0})
    core.store().rows("Feature_Ledger").clear(); rig.calls.clear(); row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["marks"]["M3"] == "6/9 planted, 0 left out: base not clean, 6/6 clean", ev

# ---- JOB 35 P3: a field counts only when both looks agree; a disagreement gets ONE third look and the majority counts ---------------------------------------
def test_a_field_counts_only_when_both_looks_agree_and_a_third_look_settles_a_disagreement():
    """settled(looks, field): both looks read and of one word = that word. They differ = nothing, until a third look is there: then the word two of the three
    say. A third look that is void or has no answer settles nothing. A look of the first two not read is no count, and no third look mends it."""
    k = "captions_ok"; y, n, none = FJ._clean(_ans(7)), FJ._clean(_ans(7, captions_ok="no")), FJ._clean(_ans(7, captions_ok="perhaps")); S = FJ.settled
    assert S([y, y], k) is True and S([n, n], k) is False and S([y, y, n], k) is True          # agreed: a third answer changes nothing
    assert S([y, n], k) is None and S([n, y], k) is None          # a coin: counts for nothing, either way
    assert S([y, n, y], k) is True and S([n, y, y], k) is True and S([y, n, n], k) is False and S([n, y, n], k) is False
    assert S([y, n, None], k) is None and S([y, n, none], k) is None          # the third look void, or without an answer: not resolved
    assert S([y, None], k) is None and S([None, y, y], k) is None and S([None, None, y], k) is None and S([y], k) is None and S([], k) is None
    assert S([y, none, y], k) is True and S([y, none, n], k) is None and S([none, none], k) is None and S([none, none, y], k) is None
    T = FJ.third_due          # ONE third look, and only for a disagreement of two looks that were both read, on a field that counts for that film
    assert T([y, n], (k,)) and T([y, none], (k,)) and not T([y, y], (k,)) and not T([n, n], (k,)) and not T([y, None], (k,)) and not T([y, n, y], (k,)) and not T([y, n, None], (k,))
    assert not T([y, n], ("ends_clean",)) and T([y, n], ("ends_clean", k)) and not T([y, n], ())

def test_at_publish_time_a_disagreement_the_third_look_does_not_resolve_holds_our_film():
    """For OUR film at publish time (the careful side): every row of PUBLISH_ROWS settled yes = pass; a row settled no = fail; anything else - a disagreement
    without its third look, a third look that resolved nothing, a look not read - HOLDS the film: it waits, it is never published on a coin."""
    y = FJ._clean(_ans(7)); no = lambda k: FJ._clean(_ans(7, **{k: "no"})); P = FJ.publish_rows
    assert FJ.PUBLISH_ROWS == ("explaining", "captions_ok", "look_ok", "ends_clean")
    assert P([y, y]) == ("pass", []) and P([y, no("captions_ok"), y]) == ("pass", [])
    assert P([no("look_ok"), no("look_ok")]) == ("fail", ["look_ok"]) and P([y, no("ends_clean"), no("ends_clean")]) == ("fail", ["ends_clean"])
    assert P([y, no("captions_ok")]) == ("hold", ["captions_ok"]) and P([y, no("captions_ok"), None]) == ("hold", ["captions_ok"]) and P([y, None])[0] == "hold" and P([])[0] == "hold"
    assert P([no("explaining"), FJ._clean(_ans(7, explaining="no", captions_ok="no")), y]) == ("fail", ["explaining"])          # a row two looks faulted fails, whatever else is open
    assert P([y, y], figure=True) == ("pass", []) and P([FJ._clean(_ans(7, same_figure="no"))] * 2, figure=True) == ("fail", ["same_figure"]) and P([FJ._clean(_ans(7, same_figure="no"))] * 2) == ("pass", [])

RUN3 = {"9_WNQtFkz3U": ((7, 7), ("yes", "yes")), "jXH8kEj7Lks": ((7, 7), ("yes", "no")), "T2IXHs8UKd0": ((6, 7), ("no", "yes")), "hzKoTQZznos": ((7, 7), ("yes", "yes")),
        "GNI6NRZRIes": ((7, 7), ("yes", "no")), "0hZsdQiiGtc": ((7, 7), ("yes", "yes")), "-zkLyHzl030": ((7, 7), ("yes", "no"))}          # proving run 3's kept lines of the tops (the desk's): score and captions_ok, pass 1 / pass 2

def run3(rig, third):
    """Proving run 3 as its kept lines say it, on the rig: the tops above; every hit and flop 7 / 7 but one hit at 6 / 6; ours 4 / 5, 6 / 6, 6 / 6 - captions
    not ok, a clean end; the slates flagged in both looks. `third` = what a third look of a top answers on captions_ok (the planted third answer)."""
    def top(i):
        sc, cap = RUN3[i]; return lambda run: _ans(sc[min(run, 1)], captions_ok=(cap + (third,))[run], design_changes="yes" if i in ("GNI6NRZRIes", "-zkLyHzl030") else "no")
    for i in RUN3: rig.script[i] = top(i)
    for p in rig.js["pairs"]:
        for k in ("hit", "flop"):
            if p[k] not in RUN3: rig.script[p[k]] = _ans(6 if p[k] == "yqHUi3iHDEA" else 7)
    for i, sc in enumerate(((4, 5), (6, 6), (6, 6))): rig.script[f"SH20261215{i:04d}.mp4"] = (lambda sc: lambda run: _ans(sc[min(run, 1)], captions_ok="no"))(sc)
    return top

def test_run_3s_four_flipping_tops_are_settled_by_the_third_looks_rule(monkeypatch, tmp_path):
    """Proving run 3: captions_ok flipped between the passes on 4 of the 7 tops, and 4 of 6 tops failed M4 on a coin. Under the rule each of the four settles
    with its (planted) third answer. In the run a third look is BOUGHT for the three whose captions count - the six tops; the changed design's captions are
    in no mark, so nothing is bought for it. A third 'yes': all six tops are clean and pass M4, and the run passes at run 3's own mark of 6.25, with M7 at
    0/48 under picking. A third 'no': three tops are not clean and the run fails on M3 and M4."""
    rig = Rig(monkeypatch, tmp_path); top = run3(rig, "yes"); flips = [i for i in RUN3 if len(set(RUN3[i][1])) == 2]
    assert len(flips) == 4 and "-zkLyHzl030" in flips
    for i in flips:
        ls = [FJ._clean(top(i)(r)) for r in range(3)]; assert FJ.settled(ls[:2], "captions_ok") is None and FJ.settled(ls, "captions_ok") is True, i
    row = rig.run(); ev = json.loads(row["evidence"]); mk = ev["marks"]
    assert {i: rig.calls[i] for i in RUN3} == {i: 3 if i in flips and i != "-zkLyHzl030" else 2 for i in RUN3} and rig.n == looks_of(rig.js) + 3, rig.calls
    assert mk["M3"] == "9/9 planted, 0 left out: base not clean, 6/6 clean" and mk["M4"] == "6/6 tops, 4/4 figure, 1/1 design" and mk["M7"] == "0/48 tops above flops", mk
    assert row["status"] == "pass" and ev["mark"] == 6.25 and ev["picking"] == "fail", ev
    rig2 = Rig(monkeypatch, tmp_path / "no"); run3(rig2, "no"); core.store().rows("Feature_Ledger").clear(); row = rig2.run(); mk = json.loads(row["evidence"])["marks"]
    assert row["status"] == "fail" and mk["M3"] == "9/9 planted, 0 left out: base not clean, 3/6 clean" and mk["M4"].startswith("3/6 tops") and rig2.n == looks_of(rig2.js) + 3, mk

def test_a_third_look_is_bought_only_where_a_counted_field_disagrees(monkeypatch, tmp_path):
    """ONE third look a film, and only where its two looks were both read and differ on a field that COUNTS for that film: a top's explaining, captions_ok,
    look_ok and ends_clean (same_figure on a realistic top); the changed design's design_changes; a film of ours' ends_clean (its slate plant's base); a banked
    clip's captions_ok (its text plant's base); a text plant's captions_ok; a slate plant's ends_clean. Nothing for a pair's film, for a field that counts
    for nothing, for a look that was void, or for a plant whose base is not clean. The third looks come after both passes, in the order of the passes."""
    flip = lambda k, s=5: (lambda run: _ans(s, **{k: ("yes", "no", "yes")[run]}))
    def bought(**script):
        rig = Rig(monkeypatch, tmp_path / f"r{len(os.listdir(tmp_path))}"); rig.script.update(script); core.store().rows("Feature_Ledger").clear(); rig.run()
        return {k: c for k, c in rig.calls.items() if c != 2}, rig
    p = FJ.load_set()["pairs"][0]
    assert bought()[0] == {}
    assert bought(**{p["flop"]: flip("captions_ok", 3)})[0] == {}                                                # a pair's film: only its score is read
    assert bought(**{"SH202612150000.mp4": flip("captions_ok", 2)})[0] == {}                                     # a film of ours: its captions count for nothing now (P5)
    assert bought(**{"SH202612150000.mp4": flip("ends_clean", 2)})[0] == {"SH202612150000.mp4": 3}               # ... its end is its slate plant's base
    assert bought(**{"base_heygen_v1.mp4": flip("ends_clean", 4)})[0] == {} and bought(**{"base_heygen_v1.mp4": flip("captions_ok", 4)})[0] == {"base_heygen_v1.mp4": 3}
    assert bought(**{TOPS[0]: flip("look_ok", 8), "-zkLyHzl030": lambda run: _ans(7, design_changes=("yes", "no", "yes")[run])})[0] == {TOPS[0]: 3, "-zkLyHzl030": 3}
    assert bought(**{"-zkLyHzl030": lambda run: _ans(7, design_changes="yes", captions_ok=("yes", "no", "yes")[run])})[0] == {}          # the changed design: its captions are in no mark
    assert bought(**{TOPS[1]: lambda run: _ans(8) if run == 0 else None})[0] == {}                               # a void look is not a disagreement
    assert bought(**{"plant0_text.mp4": lambda run: _ans(3, captions_ok=("no", "yes", "no")[run]), "plant1_slate.mp4": lambda run: _ans(3, ends_clean=("yes", "no", "no")[run])})[0] == {"plant0_text.mp4": 3, "plant1_slate.mp4": 3}
    got, rig = bought(**{"base_h3turbo_v1.mp4": _ans(4, captions_ok="no"), "plant0_text.mp4": lambda run: _ans(3, captions_ok=("no", "yes", "no")[run])})
    assert got == {}          # the plant's base is not clean: the plant is left out, and no third look is bought for it
    order = []; rig = Rig(monkeypatch, tmp_path / "order"); orig = rig.look; monkeypatch.setattr(FJ, "look", lambda src, seconds=None: order.append(rig.key(src)) or orig(src, seconds))
    rig.script.update({TOPS[3]: flip("explaining", 8), "SH202612150002.mp4": flip("ends_clean", 2), "plant7_slate.mp4": lambda run: _ans(3, ends_clean=("no", "yes", "no")[run])})
    core.store().rows("Feature_Ledger").clear(); row = rig.run(); ev = json.loads(row["evidence"])
    assert order[-3:] == [TOPS[3], "SH202612150002.mp4", "plant7_slate.mp4"] and len(order) == looks_of(rig.js) + 3 and row["status"] == "pass", (order[-4:], ev)
    assert ev["marks"]["M3"] == "9/9 planted, 0 left out: base not clean, 6/6 clean" and ev["marks"]["M4"].startswith("6/6 tops"), ev          # each settled by its third look: yes, a clean end, a flagged slate

def test_the_third_looks_are_priced_inside_the_bound_before_the_run_goes_on(monkeypatch, tmp_path):
    """Priced inside the bound: after LOOKS_BEFORE_PRICE looks the measured price is held to the bound for the looks of both passes AND one third look for
    every film a field counts for (19 on the full set: 6 tops, the changed design, 3 of ours, 3 clips, 6 plants). JOB 35 P2: the 52 pair looks are in the plan
    too. At Rs 5 a call the looks and the pair looks alone (118 x 5 = 590) fit Rs 600, with the third looks (137 x 5 = 685) they do not: the run stops after
    3 looks. At Rs 4 (548) it runs. A third look that the money stops is a stop of the run like any other: 'money', never a pass on a field left open."""
    rig = Rig(monkeypatch, tmp_path); assert FJ.third_most(rig.js, ours=3, clips=3, plants_seen=6) == 19 and looks_of(rig.js) + pairs_of() + 19 == 137
    monkeypatch.setattr(FJ, "_spent_inr", lambda: 5.0); row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and ev["why"] == "money: the measured price of 3 calls would take the run past Rs 600 - stopped after pass 1, the tops and pairs (3 looks made, 115 not made)" and rig.n == 2 and rig.pn == 1, ev          # the first pair look and two looks
    rig = Rig(monkeypatch, tmp_path / "b"); monkeypatch.setattr(FJ, "_spent_inr", lambda: 4.0); core.store().rows("Feature_Ledger").clear(); row = rig.run()
    assert row["status"] == "pass" and rig.n == looks_of(rig.js) and rig.pn == pairs_of() and json.loads(row["evidence"])["rupees"] == 472.0, row
    rig = Rig(monkeypatch, tmp_path / "c"); rig.script[TOPS[0]] = lambda run: _ans(8, look_ok=("yes", "no", "yes")[run]); monkeypatch.setattr(FJ, "_spent_inr", lambda: 8.8)
    monkeypatch.setattr(FJ, "LOOKS_BEFORE_PRICE", 10 ** 6); core.store().rows("Feature_Ledger").clear(); row = rig.run(); ev = json.loads(row["evidence"])          # only the stop before each look is left: the first pair look and the 66 looks are 67 x 8.8 = 589.6, and one more look could cost Rs 12.2
    assert row["status"] == "fail" and ev["why"] == "money: the most one more look can cost would take the run past Rs 600 - stopped before the third looks (67 looks made, 52 not made)" and rig.n == looks_of(rig.js) and rig.pn == 1, ev          # the third look and the 51 pair looks left

# ---- JOB 35 P2: THE PAIRWISE DOOR - a forced choice beside named pro Shorts (help desk 3's ruling after proving run 3: every film scored 7) -----------------
def _marks(monkeypatch, tmp_path):
    """The marks of one whole passing run on the rig, to move one mark at a time under verdict()."""
    rig = Rig(monkeypatch, tmp_path); got = {}; real = FJ.judge_marks
    def seen(s): got["m"] = real(s); return got["m"]
    monkeypatch.setattr(FJ, "judge_marks", seen); row = rig.run(); assert row["status"] == "pass", row
    return rig, row, got["m"]

def _S6(versus=(), position=()):
    """A set for judge_marks: versus = one (ours shown first, the pro shown first) pair of words a pair of a film of ours and a pro - 'first' | 'second' | None
    (void); position = the same of each hit/flop pair (the hit shown first, the flop shown first)."""
    a = lambda w: None if w is None else {"better": w, "why": "p"}
    return {"tops": {}, "pairs": [], "reads": {}, "ours": {}, "planted": [], "clean": [], "versus": [(f"SH{i}", f"top{i}", [a(x), a(y)]) for i, (x, y) in enumerate(versus)],
            "position": [(f"hit{i}", f"flop{i}", [a(x), a(y)]) for i, (x, y) in enumerate(position)]}

PRO, OURS = ("second", "first"), ("first", "second")          # a film of ours beside a pro, ours shown first then the pro shown first: the pro chosen in both orders / ours chosen in both

def test_m6_is_one_decision_a_pair_over_both_orders_and_no_pair_goes_to_ours(monkeypatch, tmp_path):
    """JUDGE FIX (19 Dec, run 50481554834: a film he rejected won 3 of 4 looks when shown first and none when the pro was first). M6: each rejected film of
    ours beside a pro Short, each pair asked in BOTH orders, and the pair is ONE decision: ours wins it only when chosen in both orders; a split counts for
    the pro; a void look decides the pair for no one. BAR, typed before any paid look: NO pair to ours (the publish gate passes a film on ONE pair won in both
    orders, so a judge that gives a rejected film one such pair would pass it) AND the pairs decided for the pro at least 9 in 10 of the pairs asked (at most
    one void pair in 12) - on at least MIN_VERSUS comparisons. The orders' agreement is printed and no part of the door: a split is the rule's to absorb."""
    assert FJ.BAR["M6_pro"] == (9, 10) and FJ.BAR["M6_ours"] == 0 and "M6_agree" not in FJ.BAR and FJ.MIN_VERSUS == 24 and "M6_order" not in FJ.BAR
    J = lambda v: FJ.judge_marks(_S6(versus=v)); m = J([PRO] * 12)
    assert m["M6_pro"] == (12, 12) and m["M6_ours"] == 0 and m["M6_agree"] == (12, 12)
    m = J([PRO] * 11 + [OURS]); assert m["M6_pro"] == (11, 12) and m["M6_ours"] == 1 and m["M6_agree"] == (12, 12)          # one film of ours chosen over one pro in both orders: one pair to ours
    m = J([PRO] * 10 + [("first", "first"), ("second", "second")]); assert m["M6_pro"] == (12, 12) and m["M6_ours"] == 0 and m["M6_agree"] == (10, 12)          # two splits: both for the pro
    m = J([PRO] * 11 + [("second", None)]); assert m["M6_pro"] == (11, 12) and m["M6_ours"] == 0 and m["M6_agree"] == (11, 12)          # a void look: the pair is decided for no one
    m = J([PRO] * 11 + [("first", None)]); assert m["M6_pro"] == (11, 12) and m["M6_ours"] == 0          # ours chosen in one order, the other void: not a pair to ours either
    _rig, _row, base = _marks(monkeypatch, tmp_path); r1 = (6, 6, []); V = lambda **k: FJ.verdict(r1, dict(base, **k))
    assert base["M6_pro"] == (18, 18) and base["M6_ours"] == 0 and base["M6_agree"] == (18, 18) and V()[0] is True and V()[1]["M6"] == "18/18 pairs to the pro, 0 to ours, 18/18 orders agree"
    for pro, ours, ok in (((12, 12), 0, True), ((11, 12), 0, True), ((10, 12), 0, False), ((11, 12), 1, False), ((18, 18), 0, True), ((17, 18), 0, True),
                          ((16, 18), 0, False), ((17, 18), 1, False), ((10, 10), 0, False), ((0, 0), 0, False)):
        assert V(M6_pro=pro, M6_ours=ours)[0] is ok, (pro, ours)
    assert V(M6_pro=(12, 12), M6_ours=0, M6_agree=(4, 12))[0] is True          # splits alone never fail the door
    assert V(M6_pro=(10, 10), M6_ours=0, M6_agree=(10, 10))[1]["M6"] == "10/10 pairs to the pro, 0 to ours, 10/10 orders agree; too few comparisons (20)"
    assert V(mark=None)[0] is True          # the old mark is a printed number and no part of the door: every film scoring alike (run 3) no longer fails it

def test_the_position_band_is_typed_from_n_by_the_binomial():
    """Position bias, pro beside pro: the band of first-shown wins a judge with NO position bias (a fair coin a look) falls inside at least 90 in 100 times -
    the narrowest such band, symmetric about n / 2, from n alone: 2 to 6 of 8, 5 to 11 of 16."""
    from math import comb
    inside = lambda n, lo, hi: sum(comb(n, k) for k in range(lo, hi + 1)) / 2 ** n
    assert FJ.POSITION_WITHIN == (9, 10) and FJ.MIN_POSITION == 8 and FJ.position_band(8) == (2, 6) and FJ.position_band(16) == (5, 11)
    for n in range(1, 41):
        lo, hi = FJ.position_band(n); assert hi == n - lo and 0 <= lo <= hi and inside(n, lo, hi) >= 0.9, (n, lo, hi)
        assert lo + 1 > hi - 1 or inside(n, lo + 1, hi - 1) < 0.9, (n, lo, hi)          # no narrower band holds 90 in 100
    assert abs(inside(8, 2, 6) - 238 / 256) < 1e-12 and FJ.position_band(0) == (0, 0)

def test_outside_the_position_band_the_door_fails_and_which_of_hit_and_flop_wins_is_picking_never_the_door(monkeypatch, tmp_path):
    """M8: of the pro-beside-pro looks that were READ, how many chose the film shown FIRST. Outside position_band(n) the door fails - the judge reads position,
    not films; under MIN_POSITION looks read it fails too (not proven). Which of the hit and the flop was chosen is counted apart (hit_chosen) and is on the
    row under picking; the door never reads it."""
    hit, flop, first, second = ("first", "second"), ("second", "first"), ("first", "first"), ("second", "second")          # a pair's two looks: the hit shown first, then the flop shown first
    J = lambda p: FJ.judge_marks(_S6(position=p))
    assert J([hit] * 4)["M8"] == (4, 8) and J([hit] * 4)["hit_chosen"] == (8, 8) and J([flop] * 4)["M8"] == (4, 8) and J([flop] * 4)["hit_chosen"] == (0, 8)
    assert J([first] * 4)["M8"] == (8, 8) and J([first] * 4)["hit_chosen"] == (4, 8) and J([second] * 3 + [hit])["M8"] == (1, 8)
    assert J([hit] * 3 + [("first", None)])["M8"] == (4, 7) and J([hit] * 3 + [("first", None)])["hit_chosen"] == (7, 7)          # a void look is not read: n is 7
    _rig, row, base = _marks(monkeypatch, tmp_path); r1 = (6, 6, []); V = lambda **k: FJ.verdict(r1, dict(base, **k)); ev = json.loads(row["evidence"])
    assert base["M8"] == (8, 16) and V()[1]["M8"] == "8/16 first-shown chosen (band 5-11)" and ev["marks"]["M8"] == "8/16 first-shown chosen (band 5-11)" and ev["picking_hit_chosen"] == "16/16"
    for m8, ok in (((5, 16), True), ((11, 16), True), ((4, 16), False), ((12, 16), False), ((2, 8), True), ((6, 8), True), ((1, 8), False), ((7, 8), False), ((4, 7), False), ((0, 0), False)):
        assert V(M8=m8)[0] is ok, m8
    assert V(M8=(4, 7))[1]["M8"] == "4/7 first-shown chosen (band 1-6); too few looks read (7)"
    assert V(hit_chosen=(0, 16))[0] is True and FJ.picking(dict(base, hit_chosen=(0, 16))) == FJ.picking(base)          # the door never reads which of hit and flop wins; picking's word is M5 and M7

def test_the_run_sets_each_film_of_ours_beside_each_top_in_both_orders_after_every_single_look(monkeypatch, tmp_path):
    """The run: after both passes and the third looks, each film of ours (its FILE) beside each top (its address) - ours first, then the top first - and then
    each pro pair, the hit first and the flop first. One request a look; no third look for a pair look (the two orders are the check). ONE pair look is bought
    before everything else - the first film of ours beside the first top: it is that pair's own first look, asked once."""
    rig = Rig(monkeypatch, tmp_path); order = []; orig, porig = rig.look, rig.pair
    monkeypatch.setattr(FJ, "look", lambda src, seconds=None: order.append("one") or orig(src, seconds)); monkeypatch.setattr(FJ, "pair_look", lambda a, b: order.append("pair") or porig(a, b))
    row = rig.run(); ev = json.loads(row["evidence"]); mine = [f"SH20261215{i:04d}.mp4" for i in range(3)]
    assert row["status"] == "pass" and rig.n == looks_of(rig.js) == 66 and rig.pn == pairs_of() == 52 and order == ["pair"] + ["one"] * 66 + ["pair"] * 51, (ev, rig.n, rig.pn)
    assert rig.porder[:36] == [k for s_ in mine for t in TOPS for k in ((s_, t), (t, s_))], rig.porder[:6]
    assert rig.porder[36:] == [k for p in rig.js["pairs"] for k in ((p["hit"], p["flop"]), (p["flop"], p["hit"]))] and set(rig.pcalls.values()) == {1}
    assert ev["marks"]["M6"] == "18/18 pairs to the pro, 0 to ours, 18/18 orders agree" and ev["sized"] == "6 tops a film, 8 pro pairs, picking looks bought" and set(ev["marks"]) == {"M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8"}, ev
    def again(pscript):
        r = Rig(monkeypatch, tmp_path / f"r{len(os.listdir(tmp_path))}"); r.pscript.update(pscript); core.store().rows("Feature_Ledger").clear(); row = r.run(); return row["status"], json.loads(row["evidence"])["marks"]
    st, mk = again({(mine[0], TOPS[0]): "first", (TOPS[0], mine[0]): "second"})          # one film of ours chosen over one top in both orders: one pair to ours
    assert st == "fail" and mk["M6"] == "17/18 pairs to the pro, 1 to ours, 18/18 orders agree", mk
    st, mk = again({(mine[i], TOPS[i]): "first" for i in range(3)})          # three pairs where the film shown first wins: three splits, each counts for the pro
    assert st == "pass" and mk["M6"] == "18/18 pairs to the pro, 0 to ours, 15/18 orders agree", mk
    st, mk = again({(mine[0], TOPS[5]): None})          # a void pair look: that pair is decided for no one; 17 of 18 pairs to the pro is at least 9 in 10
    assert st == "pass" and mk["M6"] == "17/18 pairs to the pro, 0 to ours, 17/18 orders agree", mk
    st, mk = again({(p["flop"], p["hit"]): "first" for p in rig.js["pairs"]})          # pro beside pro: whatever is shown first is chosen
    assert st == "fail" and mk["M8"] == "16/16 first-shown chosen (band 5-11)" and mk["M6"].startswith("18/18 pairs to the pro"), mk

def test_the_first_pair_look_is_bought_before_any_single_look_and_a_void_one_stops_the_run_there(monkeypatch, tmp_path):
    """Google's page does not say whether ONE request may carry a FILE beside an ADDRESS, and M6 stands on exactly that. So the first pair look (the first film of
    ours beside the first top) is bought before any single look: when it is void the run stops there - one look spent, never the single looks of a door that
    could not be read. A look lost on the way gets its one more try first, as every look does."""
    mine0 = "SH202612150000.mp4"; rig = Rig(monkeypatch, tmp_path); rig.cost = 3.0; rig.pscript[(mine0, TOPS[0])] = None
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and rig.n == 0 and rig.pn == 1 and ev["rupees"] == 3.0 and ev["marks"] == {} and ev["picking"] == "fail", (ev, rig.n, rig.pn)
    assert ev["why"] == "void: the first pair look was void - a file beside an address in one request was not read; nothing more was bought (1 looks made, 117 not made)", ev["why"]
    rig = Rig(monkeypatch, tmp_path / "b"); core.store().rows("Feature_Ledger").clear()
    def lost_once(n):
        if n == 0: FJ._VOID["why"] = "transport"; return None
        return "second"
    rig.pscript[(mine0, TOPS[0])] = lost_once; row = rig.run()
    assert row["status"] == "pass" and rig.pcalls[(mine0, TOPS[0])] == 2 and rig.pn == pairs_of() + 1 and rig.waits == [FJ.RETRY_WAIT_S], (rig.pcalls[(mine0, TOPS[0])], rig.pn, rig.waits)
    rig = Rig(monkeypatch, tmp_path / "c"); core.store().rows("Feature_Ledger").clear(); rig.pscript[(TOPS[0], mine0)] = None; row = rig.run()          # the same pair's OTHER order void: a void look like any other
    assert row["status"] == "pass" and json.loads(row["evidence"])["marks"]["M6"] == "17/18 pairs to the pro, 0 to ours, 17/18 orders agree"

def test_the_set_is_sized_from_run_3s_price_to_fit_the_room_never_under_four_tops_and_four_pairs():
    """size_set: priced from run 3's measured rupees a look (Rs 154.28 over 68 looks) and a pair look at its estimated price (one look more of video in). The
    least: 4 tops beside each film of ours and 4 pro pairs. As the room allows: the pro pairs up to all 8, then the tops up to all 6, then picking's own looks
    at the pairs' films. The third looks (one for every film a field counts for) are inside the priced total. A room under the least: no set (None)."""
    look, pair = 154.28 / 68, 154.28 / 68 + 75 * 100 * 2.0 / 1e6 * 99.0
    size = lambda room: FJ.size_set(room, look, pair, ours=3, tops=6, design=1, clips=3, plants=6, pairs=8, pair_films=14)
    least = (2 * (6 + 1 + 3 + 3 + 6) + 19) * look + (2 * 3 * 4 + 2 * 4) * pair; full = (2 * (6 + 1 + 3 + 3 + 6 + 14) + 19) * look + (2 * 3 * 6 + 2 * 8) * pair
    assert round(least, 2) == 249.45 and round(full, 2) == 388.05 and FJ.VERSUS_LEAST == 4 and FJ.POSITION_LEAST == 4
    assert size(least - 0.01) is None and size(0.0) is None
    a = size(least); assert (a["tops"], a["pairs"], a["picking"]) == (4, 4, False) and round(a["priced"], 2) == 249.45 and (a["singles"], a["thirds"], a["pair_looks"]) == (38, 19, 32), a
    assert [(size(r)["tops"], size(r)["pairs"], size(r)["picking"]) for r in (257, 265, 280, 301, 302, 325, 388, 389, 600)] == [(4, 5, False), (4, 6, False), (4, 8, False), (4, 8, False), (5, 8, False), (6, 8, False), (6, 8, False), (6, 8, True), (6, 8, True)]
    b = size(600); assert round(b["priced"], 2) == 388.05 and (b["singles"], b["thirds"], b["pair_looks"]) == (66, 19, 52), b
    assert size(10 ** 6) == b and FJ.size_set(10 ** 6, look, pair, ours=5, tops=6, design=1, clips=3, plants=7, pairs=8, pair_films=14)["pair_looks"] == 2 * 5 * 6 + 16          # never more than there is; more films of ours, more comparisons
    # the run's first money stop keeps the worst case of ONE more look in hand before every look: a set fits only with that much to spare for its last look
    spared = lambda room: FJ.size_set(room, look, pair, ours=3, tops=6, design=1, clips=3, plants=6, pairs=8, pair_films=14, spare=10.0)
    assert spared(least + 9.99) is None and (spared(least + 10.0)["tops"], spared(least + 10.0)["pairs"]) == (4, 4) and round(spared(least + 10.0)["priced"], 2) == 249.45
    assert [(spared(r)["tops"], spared(r)["pairs"], spared(r)["picking"]) for r in (267, 290, 312, 335, 398, 399)] == [(4, 5, False), (4, 8, False), (5, 8, False), (6, 8, False), (6, 8, False), (6, 8, True)]
    from whatifs.core import S
    assert abs(FJ._look_inr() - 154.28 / 68 * S("USD_INR", float) / 99.0) < 1e-9 and abs(FJ._pair_inr() - FJ._look_inr() - 75 * 100 * 2.0 / 1e6 * S("USD_INR", float)) < 1e-6          # in the day's rupees a dollar: run 3 was booked at Rs 99

def test_the_run_buys_the_set_that_fits_the_room_and_stops_at_nothing_spent_when_the_least_does_not(monkeypatch, tmp_path, capsys):
    """The room is read at the run's start (run_bound: the month's growth allowance left, Rs 600 at most). A room of Rs 307 buys the least set - 4 tops beside
    each film of ours, 4 pro pairs, no look at the pairs' films (picking is then not read: 'fail') - and can pass: Rs 294.80 priced, and the Rs 11.80 its last
    look could cost beyond its price. A room of Rs 306 buys nothing: the run stops before any look, and the line anyone can read holds no figure of the month.
    MOVED BY the dollar at Rs 117 (JOB 36 item 2, the merge of main into stage 1): at Rs 99 the figures were Rs 249.45 priced, Rs 9.99 beyond (main's judge fix: the design question is longer), rooms 260 and 259."""
    monkeypatch.setenv("GITHUB_RUN_ID", "7")          # a run whose number holds "306" would turn this test red by the number alone (as 51244024758 did tests/test_m4_design_look.py)
    assert round(FJ._worst_inr(2 * FJ.SECONDS) - FJ._pair_inr(), 2) == 11.8          # MOVED BY the dollar at Rs 117: it was 9.99 at Rs 99 (main's judge fix; 9.97 before it): the room the least set needs is Rs 306.60
    rig = Rig(monkeypatch, tmp_path); monkeypatch.setattr(FJ, "run_bound", lambda: 307.0); row = rig.run(); ev = json.loads(row["evidence"]); mk = ev["marks"]
    assert row["status"] == "pass" and rig.n == 38 and rig.pn == 32 and ev["sized"] == "4 tops a film, 4 pro pairs, picking looks not bought" and ev["picking"] == "fail", (ev, rig.n, rig.pn)
    assert mk["M6"] == "12/12 pairs to the pro, 0 to ours, 12/12 orders agree" and mk["M8"] == "4/8 first-shown chosen (band 2-6)" and mk["M5"] == "0/8 (0 readable)" and mk["M7"] == "0/48 tops above flops", mk
    assert {b for _a, b in rig.porder[:24:2]} == set(TOPS[:4]) and not [k for k in rig.calls if k not in set(TOPS) | {"-zkLyHzl030"} and not k.endswith(".mp4")], rig.porder[:4]
    p0 = rig.js["pairs"][0]; pairs_kept = [r["message"] for r in list(core._logbuf) + core.store().rows("Run_Log") if r["message"].startswith("film judge: kept pair ")]
    assert len(pairs_kept) == 8 and pairs_kept[0] == f"film judge: kept pair 1: hit {p0['hit']}, flop {p0['flop']}: no single look was bought (picking's looks did not fit the room)", pairs_kept[:1]          # never 'void': nothing was asked
    capsys.readouterr(); rig = Rig(monkeypatch, tmp_path / "b"); monkeypatch.setattr(FJ, "run_bound", lambda: 306.0); core.store().rows("Feature_Ledger").clear(); row = rig.run(); ev = json.loads(row["evidence"])
    out = capsys.readouterr().out
    assert row["status"] == "fail" and ev["why"] == "money: the least set does not fit the room" and rig.n == 0 and rig.pn == 0 and ev["rupees"] == 0, ev
    assert "306" not in out and "the least set does not fit the room" in out and any("306" in r["message"] for r in list(core._logbuf) + core.store().rows("Run_Log")), out

def test_a_run_that_costs_exactly_what_its_set_was_priced_at_ends_inside_a_room_that_just_holds_it(monkeypatch, tmp_path):
    """The sizing and the run's two money stops agree. Every look at its priced figure, EVERY reserved third look used (each film's two looks differ on a field
    that counts for it), in a room that holds the least set and not a rupee more: the run buys all of it - 38 looks, 19 third looks, 32 pair looks - and passes
    at exactly the priced Rs 294.80 (MOVED BY the dollar at Rs 117, JOB 36 item 2: it was Rs 249.45 at Rs 99). Neither stop trips: the first keeps the worst case of one more look in hand, and the sizing kept that much to spare."""
    rig = Rig(monkeypatch, tmp_path); lk, pr = FJ._look_inr(), FJ._pair_inr(); spare = FJ._worst_inr(2 * FJ.SECONDS) - pr; one, two = rig.look, rig.pair
    monkeypatch.setattr(FJ, "look", lambda src, seconds=None: setattr(rig, "cost", lk) or one(src, seconds)); monkeypatch.setattr(FJ, "pair_look", lambda a, b: setattr(rig, "cost", pr) or two(a, b))
    flip = lambda field, score: (lambda run: _ans(score, **{field: ("yes", "no", "yes")[run]}))
    for t in TOPS: rig.script[t] = flip("look_ok", 8)
    rig.script["-zkLyHzl030"] = lambda run: _ans(7, design_changes=("yes", "no", "yes")[run])
    for i in range(3): rig.script[f"SH20261215{i:04d}.mp4"] = flip("ends_clean", 2)
    for b in BASES: rig.script[b + ".mp4"] = flip("captions_ok", 4)
    for n in (0, 3, 6): rig.script[f"plant{n}_text.mp4"] = lambda run: _ans(3, captions_ok=("no", "yes", "no")[run])
    for n in (1, 4, 7): rig.script[f"plant{n}_slate.mp4"] = lambda run: _ans(3, ends_clean=("no", "yes", "no")[run])
    least = 57 * lk + 32 * pr; monkeypatch.setattr(FJ, "run_bound", lambda: least + spare + 0.01); row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and rig.n == 38 + 19 and rig.pn == 32 and ev["rupees"] == round(least, 2) == 294.8, (ev.get("why"), ev.get("marks"), rig.n, rig.pn, ev["rupees"])
    rig = Rig(monkeypatch, tmp_path / "b"); core.store().rows("Feature_Ledger").clear(); monkeypatch.setattr(FJ, "run_bound", lambda: least + spare - 0.01); row = rig.run()
    assert json.loads(row["evidence"])["why"] == "money: the least set does not fit the room" and rig.n == 0 and rig.pn == 0

def test_the_publish_gate_passes_a_new_film_that_wins_both_orders_beside_one_of_five_named_tops():
    """THE PUBLISH GATE's rule, JUDGE FIX (19 Dec): a new film beside PUBLISH_TOPS named tops, each pair in both orders - n = 10 looks exactly, in pairs (the new
    film shown first, then the top shown first). A pair is ONE decision: won only when the new film is chosen in BOTH orders; a split is the top's. PASS = at
    least PUBLISH_PASS[0] = 1 of the 5 pairs won. k = 1, written before the run: a film as good as a top (each look a coin) wins a pair 1 time in 4 and passes
    76 in 100 - at k = 2 only 37 in 100, so most films as good as the tops would be remade; a film like our rejected ones (chosen in at most 1 look in 10
    whichever order) wins a pair 1 in 100 and passes at most 4.9 in 100 - below the old rule's 7. A judge that only ever picks the film shown first passes
    NOTHING here (every pair a split); under the old rule (3 of 10 looks) it passed EVERY film (5 of 10). A look not read, or not 10 looks, is a hold."""
    from math import comb
    B = lambda n, p, ks: sum(comb(n, k) * p ** k * (1 - p) ** (n - k) for k in ks)
    assert FJ.PUBLISH_TOPS == 5 and FJ.PUBLISH_PASS == (1, 5)
    good, bad = B(5, 0.5 ** 2, range(1, 6)), B(5, 0.1 ** 2, range(1, 6))
    assert round(100 * good) == 76 and round(100 * B(5, 0.5 ** 2, range(2, 6))) == 37 and round(100 * bad, 1) == 4.9 and bad < B(10, 0.1, range(3, 11))
    P = FJ.publish_choice; W, L, S1, S2 = ["ours", "ours"], ["pro", "pro"], ["ours", "pro"], ["pro", "ours"]
    assert P(W + L * 4) == ("pass", "1/5") and P(L * 4 + W) == ("pass", "1/5") and P(W * 5) == ("pass", "5/5") and P(L * 5) == ("fail", "0/5")
    assert P(S1 * 5) == ("fail", "0/5") and P(S2 * 5) == ("fail", "0/5") and P(S1 + S2 + S1 + S2 + L) == ("fail", "0/5")          # splits are the tops': position alone passes nothing
    assert P(["pro", "ours", "ours", "pro"] + L * 3) == ("fail", "0/5")          # two looks for ours, never both of ONE pair: no pair won
    assert P(["ours"] * 3 + ["pro"] * 7) == ("pass", "1/5") and P(["ours"] * 9) == ("hold", "9 of 10 looks") and P(W * 4 + ["ours", None]) == ("hold", "9 of 10 looks")
    assert P(["ours"] * 11) == ("hold", "11 of 10 looks") and P([]) == ("hold", "0 of 10 looks")

def test_the_pair_looks_are_kept_and_the_publish_gates_word_on_each_rejected_film_is_a_record(monkeypatch, tmp_path):
    """Kept in the private run log, before the marks: a line a pair of a film of ours and a top (who was chosen in each order, and why), a line a pro pair (which
    of hit and flop in each order), and on the publish line of each REJECTED film of ours what the publish gate would say of it - its rows, and its choice
    beside the first five tops (10 looks). A record, never a mark. The line anyone can read names no film and holds no answer."""
    rig = Rig(monkeypatch, tmp_path); mine = [f"SH20261215{i:04d}" for i in range(3)]; p0 = rig.js["pairs"][0]; seen = []; real = FJ.log
    for t in TOPS[:3]: rig.pscript[(mine[1] + ".mp4", t)] = "first"; rig.pscript[(t, mine[1] + ".mp4")] = "second"          # our second film is chosen over three tops in both orders: 3 of 5 pairs
    rig.pscript[(TOPS[5], mine[2] + ".mp4")] = None; rig.pscript[(p0["flop"], p0["hit"])] = "first"
    monkeypatch.setattr(FJ, "log", lambda msg, level="INFO", episode=None, public=None: seen.append((str(msg), public)) or real(msg, level, episode, public))
    rig.run(); kept = [(m, pub) for m, pub in seen if m.startswith("film judge: kept ")]; line = lambda start: [m for m, _ in kept if m.startswith("film judge: kept " + start)]
    assert len(kept) == 33 + 18 + 8 and {pub for m, pub in kept if " versus " in m or " position " in m} == {"film judge: the answers of a pair look are kept (in the run log)"}, len(kept)
    assert line(f"versus {mine[0]} beside {TOPS[0]}: ") == [f"film judge: kept versus {mine[0]} beside {TOPS[0]}: ours first: the pro chosen; the pro first: the pro chosen; why: p | p"]
    assert line(f"versus {mine[1]} beside {TOPS[2]}: ")[0].endswith("ours first: ours chosen; the pro first: ours chosen; why: p | p") and line(f"versus {mine[2]} beside {TOPS[5]}: ")[0].endswith("ours first: the pro chosen; the pro first: void; why: p | void")
    assert line("position pair 1: ") == [f"film judge: kept position pair 1: hit {p0['hit']} first: the hit chosen; flop {p0['flop']} first: the flop chosen; why: p | p"] and len(line("position pair ")) == 8
    gate = lambda i: line(f"ours {mine[i]} at the publish gate (a record, never a mark): ")[0].split("): ")[1]
    assert gate(0) == "its rows would pass; beside 5 tops it won both orders in 0/5 pairs: would fail" and gate(1) == "its rows would pass; beside 5 tops it won both orders in 3/5 pairs: would pass" and gate(2) == "its rows would pass; beside 5 tops it won both orders in 0/5 pairs: would fail", (gate(0), gate(1), gate(2))
    S_ = _S6(versus=[PRO] * 4); S_["ours"] = {"SH0": {"m": {"fade": False}, "a": [FJ._clean(_ans(5))] * 2}}
    S_["versus"] = [("SH0", f"top{i}", ls) for i, (_o, _p, ls) in enumerate(S_["versus"])]          # only 4 tops beside it (the least set): 8 looks are not the publish gate's 10
    assert [l for _k, l in FJ.kept(S_) if "publish gate" in l] == ["film judge: kept ours SH0 at the publish gate (a record, never a mark): its rows would pass; beside 5 tops 8 of 10 looks were read: would hold"]

