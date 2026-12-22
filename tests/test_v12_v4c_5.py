"""v12 V4c step 5: EXPLORATION (the elastic lane on the credit), THE RULE (one key a step), THE SWEEP and THE REPORT (each lane's share and what it bought).
Fake models, planted tabs, a fixed clock passed in (no wall clock, no unseeded randomness), no keys, no network."""
import datetime as dt
import json, os
import pytest
from whatifs import core, models as M, premise as PRM
from whatifs.org import exam as EX, finance as FIN, strategy as SG
from tests.test_v12_v4c_3 import _open, _exam_row, NOW, LINE
from tests.test_v12_v4c_2 import _Brief

UTC = dt.timezone.utc
TS = "2026-12-10T05:00:00Z"
RECORDED = {"calls": ["bench", "premise_judge", "flash"], "n": 3, "rows": [["What if Saturn's rings were for sale on your street?", "READY", "8.45", "bench-", "original"], ["What if a volcano opened inside your city park?", "READY", "8.45", "bench-", "original"], ["What if you could hear every Wi-Fi signal?", "READY", "8.45", "bench-", "original"]]}                          # filled below (the run of today's refill_bench, recorded on the stack before step 5)


def _bench(premise, combined, status="READY"):
    r = PRM._bench_row({"premise": premise, "headline": premise[:40], "family": "", "ptype": "collective", "combined": combined}, "bench-2026-12")
    r["status"] = status; core.store().append("Premise_Bench", [r]); return r["bench_id"]


def _cands(*scored):
    cs = [{"premise": p, "headline": p[:40], "family": "", "ptype": "collective", "combined": c, "judges": "one"} for p, c in scored]
    return lambda want, ep, asker=None, comments=True, claude_only=False: (cs, cs)


def _spent(inr, ep, day="2026-12-10"):
    core.store().append("Cost_Log", [{"ts": f"{day}T05:00:00Z", "provider": "anthropic", "basis": "measured", "inr": inr, "episode_id": ep}]); FIN.forget()


def test_exploration_needs_a_judge_that_sees(setting, monkeypatch):
    _open(setting, monkeypatch); _exam_row("premise", 79, TS)
    assert PRM.explore_bench(NOW) == {"closed": "the premise judge has no passing exam"}
    _exam_row("premise", 80, "2026-12-10T06:00:00Z"); r = PRM.explore_bench(NOW)
    assert "closed" not in r and set(r) == {"made", "entered", "displaced"}, r


def test_the_bench_never_grows_past_its_target(setting, monkeypatch):
    _open(setting, monkeypatch); _exam_row("premise", 90, TS); setting("PREMISE_BENCH_TARGET", "2")
    monkeypatch.setattr(PRM, "now_utc", lambda: NOW)      # 21E (Duet E2-4): holds its own clock - the bench rows stamped at NOW are judged for age at NOW, never by the machine's date
    lo = _bench("A low premise about tides", 6.0); _bench("A high premise about moons", 7.0)
    monkeypatch.setattr(PRM, "_bench_make", _cands(("A better premise about dust", 9.0)))
    r = PRM.explore_bench(NOW); assert r == {"made": 1, "entered": 1, "displaced": 1}, r
    rows = core.store().rows("Premise_Bench"); by = {x["bench_id"]: x for x in rows}
    assert by[lo]["status"] == "DISPLACED" and sum(1 for x in rows if x["status"] == "READY") == 2
    FIN._SWEPT.clear(); setting("CREDIT_WIDE_FAILED", "{}")
    monkeypatch.setattr(PRM, "_bench_make", _cands(("A worse premise about salt", 5.0)))
    r = PRM.explore_bench(NOW); assert r == {"made": 1, "entered": 0, "displaced": 0}, r
    assert not any(x["premise"] == "A worse premise about salt" for x in core.store().rows("Premise_Bench"))


def test_exploration_asks_no_judge_he_pays(setting, monkeypatch):
    _open(setting, monkeypatch); _exam_row("premise", 90, TS); calls = []; real = M.ask
    def spy(role, *a, **k): calls.append((role, k.get("episode"))); return real(role, *a, **k)
    monkeypatch.setattr(M, "ask", spy)
    def no_batch(*a, **k): raise AssertionError("exploration went through ask_batch")
    monkeypatch.setattr(M, "ask_batch", no_batch)
    r = PRM.explore_bench(NOW); assert "closed" not in r, r
    assert len(calls) >= 2 and {c[0] for c in calls} >= {"bench", "premise_judge"}
    assert all(str(ep).startswith("CRD") and M.starts_on_claude(M.route(role)[0]) for role, ep in calls), calls
    assert "flash" not in {c[0] for c in calls}


def test_exploration_can_start_before_eight_videos(setting, monkeypatch):
    """[R1-c1] the second gate counts only the videos made after the first exploration premise entered."""
    _open(setting, monkeypatch); st = core.store()
    def vid(k, premise): st.append("Episodes", [{"episode_id": f"EP{k:04d}", "premise": premise, "slot_et": f"2026-11-{k + 1:02d}T00:00:00Z", "status": "PUBLISHED"}])
    for k in range(8): vid(k, f"older premise {k}")
    assert PRM.explore_gate(NOW, st) == ""                                      # no exploration premise yet: open
    _bench("Exploration made this one", 8.0); first = [r for r in st.rows("Premise_Bench")][-1]
    st.update("Premise_Bench", "bench_id", first["bench_id"], {"source": "explore-2026-11", "added": "2026-11-09T00:00:00Z"})
    for k in range(10, 17): vid(k, f"newer premise {k}")                       # seven since: still open
    assert PRM.explore_gate(NOW, st) == ""
    vid(17, "Exploration made this one".upper()); vid(18, "newer premise 18")   # eight-plus since, one used in the newest 8: closed
    assert PRM.explore_gate(NOW, st) == "production did not choose the premises exploration made"
    vid(19, "Exploration made this one")                                       # two used in the newest 8: open
    assert PRM.explore_gate(NOW, st) == ""


def _behind(setting, monkeypatch):
    _open(setting, monkeypatch); FIN.forget()


def test_the_rule_raises_the_first_open_key_one_step(setting, monkeypatch):
    _behind(setting, monkeypatch)
    setting("DOCTOR_SHARE_PCT", "100"); setting("GOLD_PAIRS_PER_CARD", "30"); setting("EXPLORE_ROUNDS_WEEK", "0")
    _exam_row("long_script", 90, TS); _exam_row("premise", 90, TS)
    t = SG._credit_target(NOW); assert t["GOLD_PAIRS_PER_CARD"]["target"] == "40" and t["DOCTOR_SHARE_PCT"]["target"] == "100" and t["EXPLORE_ROUNDS_WEEK"]["target"] == "0"
    for c in EX.CARDS: _exam_row(c, 96, "2026-12-10T08:00:00Z"); _exam_row(c, 96, "2026-12-10T09:00:00Z")          # every gold card at its own gate
    t = SG._credit_target(NOW); assert t["GOLD_PAIRS_PER_CARD"]["target"] == "30" and t["EXPLORE_ROUNDS_WEEK"]["target"] == "2"
    setting("EXPLORE_ROUNDS_WEEK", "2"); _spent(9000, "EP1")                                    # AHEAD of the curve: exploration falls first, gold never
    t = SG._credit_target(NOW)
    assert t["EXPLORE_ROUNDS_WEEK"]["target"] == "0" and t["GOLD_PAIRS_PER_CARD"]["target"] == "30" and t["DOCTOR_SHARE_PCT"]["target"] == "100"
    setting("EXPLORE_ROUNDS_WEEK", "0"); t = SG._credit_target(NOW)
    assert t["DOCTOR_SHARE_PCT"]["target"] == "50" and t["GOLD_PAIRS_PER_CARD"]["target"] == "30"
    assert SG.effect("EXPLORE_ROUNDS_WEEK", "2", NOW) == "2" and SG.effect("GOLD_PAIRS_PER_CARD", "40", NOW) == "40"


def test_the_sweep_adds_no_job(setting, monkeypatch):
    setting("CREDIT_BURN_ON", "TRUE")      # v12 V4b step 10: conftest's OLD_V4B runs the older tests with the burn-down FALSE; this test reads its sweep, its report or its curve
    late = dt.datetime(2026, 12, 31, 10, 0, tzinfo=UTC)
    _open(setting, monkeypatch, now=late); setting("CREDIT_SWEEP_H", "72"); setting("EXPLORE_ROUNDS_WEEK", "7"); _exam_row("premise", 90, "2026-12-30T05:00:00Z")
    from whatifs import preprod as PRE
    seen = []
    monkeypatch.setattr(PRM, "refill_bench", lambda *a, **k: seen.append("refill")); monkeypatch.setattr(PRE, "run", lambda *a, **k: seen.append("preprod"))
    monkeypatch.setattr(EX, "seed", lambda *a, **k: seen.append("seed")); monkeypatch.setattr(EX, "run", lambda *a, **k: seen.append("exam"))
    monkeypatch.setattr(PRM, "_bench_make", lambda *a, **k: seen.append("explore"))
    setting("CREDIT_WIDE_CALLS_DAY", "0"); FIN._SWEPT.clear(); FIN.forget()
    assert FIN.sweep(late) == ["2026-12-31:refill_bench", "2026-12-31:preprod"] and seen == ["refill", "preprod"], seen
    setting("CREDIT_WIDE_CALLS_DAY", "80"); setting("EXPLORE_CARRY", ""); FIN._SWEPT.clear(); seen.clear(); FIN.forget(); FIN.sweep(late)
    assert set(seen) <= {"refill", "preprod", "seed", "exam", "explore"} and "explore" in seen, seen

def test_a_sweep_day_runs_the_wide_round_once(setting, monkeypatch):
    """RULINGS_U3ab NR3: the sweep's wide round is the watch call's round - one round a call, never a second with the same clock."""
    late = dt.datetime(2026, 12, 31, 10, 0, tzinfo=UTC)
    _open(setting, monkeypatch, now=late); setting("CREDIT_SWEEP_H", "72")
    from whatifs import preprod as PRE
    monkeypatch.setattr(PRM, "refill_bench", lambda *a, **k: None); monkeypatch.setattr(PRE, "run", lambda *a, **k: None)
    FIN._SWEPT.clear(); FIN.forget(); monkeypatch.setattr(FIN, "now_utc", lambda: late)
    count = []
    monkeypatch.setattr(FIN, "daily_wide", lambda now=None: count.append(1) or {"exam": {"k": "ran"}, "explore": "off"})
    out = FIN.watch(_Brief())
    assert count == [1] and out.output["exams"] == {"k": "ran"}, (count, out)
    monkeypatch.setattr(FIN, "now_utc", lambda: late - dt.timedelta(days=10)); FIN._SWEPT.clear()
    FIN.watch(_Brief())
    assert count == [1, 1]


def test_the_sweeps_rupees_are_v4bs_lane(setting, monkeypatch):
    """RULINGS_U3m C2: what V4b's two sweep jobs spent is ONE summary row each; by_lane reads it (no constant 0.0), base keeps the rest; a second sweep adds no row."""
    setting("CREDIT_BURN_ON", "TRUE")      # v12 V4b step 10: conftest's OLD_V4B runs the older tests with the burn-down FALSE; this test reads its sweep, its report or its curve
    late = dt.datetime(2026, 12, 31, 10, 0, tzinfo=UTC)
    _open(setting, monkeypatch, now=late); setting("CREDIT_SWEEP_H", "72"); setting("CREDIT_WIDE_CALLS_DAY", "0"); _spent(30, "EP1", day="2026-12-30")
    from whatifs import preprod as PRE
    monkeypatch.setattr(PRM, "refill_bench", lambda *a, **k: _spent(40, "EPX1", day="2026-12-31")); monkeypatch.setattr(PRE, "run", lambda *a, **k: _spent(25, "EPX2", day="2026-12-31"))
    FIN._SWEPT.clear(); FIN.forget()
    def marks(): return sorted(float(r.get("measured_inr")) for r in core.store().rows("Cost_Log") if r.get("item") == "v4b_lane_summary")
    assert FIN.sweep(late) == ["2026-12-31:refill_bench", "2026-12-31:preprod"] and marks() == [25.0, 40.0]
    FIN.forget(); ls = [x for x in FIN.line_state(late) if x["open"]][0]; bl = ls["by_lane"]
    assert bl["lanes_v4b"] == 65.0 and bl["base"] == round(ls["spent_inr"] - sum(bl[k] for k in ("doctor", "gold", "exam", "explore")) - 65.0, 2) and bl["base"] == 30.0, bl
    FIN.sweep(late); assert marks() == [25.0, 40.0]                 # the _SWEPT tag: a second sweep in the same line adds no row


def _plant_lanes():
    for ep, v in (("CRD-doctor-20261210-0", 100), ("CRD-gold-20261210-0", 50), ("CRD-exam-20261210-0", 20), ("CRD-explore-20261210-0", 30), ("EP1", 500)): _spent(v, ep)


def test_the_weekly_line_says_each_lanes_share(setting, monkeypatch):
    setting("CREDIT_BURN_ON", "TRUE")      # v12 V4b step 10: conftest's OLD_V4B runs the older tests with the burn-down FALSE; this test reads its sweep, its report or its curve
    _open(setting, monkeypatch); _plant_lanes(); setting("EXPLORE_ROUNDS_WEEK", "2")
    ls = [x for x in FIN.line_state(NOW) if x["open"]][0]
    assert ls["by_lane"] == {"base": 500.0, "lanes_v4b": 0.0, "doctor": 100.0, "gold": 50.0, "exam": 20.0, "explore": 30.0, "win": 0.0}      # BATTLE B0: + the credit's work before 10 January (win.py), a pin moved BY DESIGN
    assert isinstance(ls["bought"], str)
    st = core.store(); st.append("Premise_Bench", [])  # no-op: the tab exists
    w = SG.weekly(NOW, st)
    assert "doctor Rs 100" in w and "gold Rs 50" in w and "exam Rs 20" in w and "explore Rs 30" in w and "base Rs 500" in w and "will lapse" in w, w


def test_a_closed_wide_lane_is_said_with_its_reason(setting, monkeypatch):
    _open(setting, monkeypatch); setting("CREDIT_TRUE_ZERO_OK", "FALSE"); FIN.forget()
    w = SG.weekly(NOW, core.store())
    assert "The wide lanes are closed (your true zero is not confirmed (CREDIT_TRUE_ZERO_OK)): about Rs " in w and "of this line will lapse." in w, w
    t = SG._credit_target(NOW)
    assert all(t[k]["target"] == "0" and t[k]["why"].startswith("the wide lanes are closed: ") for k in SG.WIDE_KEYS)
    assert SG.effect("DOCTOR_SHARE_PCT", "100", NOW) == "0"


def test_a_lane_shut_by_its_own_gate_says_why(setting, monkeypatch):
    _open(setting, monkeypatch); setting("EXPLORE_ROUNDS_WEEK", "2"); _exam_row("premise", 79, TS)
    for k in range(8): core.store().append("Doctor", [{"id": f"d{k}", "won": "FALSE", "ts": f"2026-12-0{k + 1}T05:00:00Z"}])
    ls = [x for x in FIN.line_state(NOW) if x["open"]][0]
    assert "the doctor is shut: 0 of 8 won" in ls["bought"] and "exploration is shut: the premise judge has no passing exam" in ls["bought"], ls["bought"]
    assert "hook_line: left out of the exam (its judge" in ls["bought"], ls["bought"]          # RULINGS_U3m C3
    assert not set(EX.LEFT_OUT) & set(EX.CARDS)


def test_refill_bench_is_unchanged(setting, monkeypatch):
    """its calls and its rows with the shared generator equal a recorded run of today's (recorded on the stack before step 5)."""
    from whatifs import governor as G
    setting("PREMISE_BENCH_ON", "TRUE"); setting("PREMISE_BENCH_TARGET", "3"); setting("PREMISE_BENCH_MIN", "3"); calls = []; real = M.ask
    def spy(role, *a, **k): calls.append(role); return real(role, *a, **k)
    monkeypatch.setattr(M, "ask", spy)
    n = PRM.refill_bench(force=True)
    obs = {"n": n, "calls": calls, "rows": sorted([(r["premise"], r["status"], r["combined"], r["source"][:6], r["src"]) for r in core.store().rows("Premise_Bench")])}
    if os.environ.get("V4C5_RECORD"): print("RECORDED=" + json.dumps(obs, sort_keys=True))
    else: assert json.loads(json.dumps(obs, sort_keys=True)) == RECORDED


def test_two_a_week_is_two_a_week(setting, monkeypatch):
    """F9: EXPLORE_ROUNDS_WEEK 2 runs two rounds in seven days (the fraction is carried); a second call on one day does nothing."""
    _open(setting, monkeypatch); setting("EXPLORE_ROUNDS_WEEK", "2"); setting("EXPLORE_CARRY", ""); count = []
    monkeypatch.setattr(PRM, "explore_bench", lambda now=None: count.append(1) or {"made": 1, "entered": 1, "displaced": 0})
    monkeypatch.setattr(EX, "daily", lambda now=None: {})
    for k in range(7): FIN.daily_wide(NOW + dt.timedelta(days=k))
    assert len(count) == 2, count
    n = len(count); assert FIN.daily_wide(NOW + dt.timedelta(days=6))["explore"] == "done today" and len(count) == n


def test_a_failed_bench_call_shuts_the_explore_lane(setting, monkeypatch):
    """F13: _bench_make returning None is a failed call, not a round that ran."""
    _open(setting, monkeypatch); _exam_row("premise", 90, TS)
    monkeypatch.setattr(PRM, "_bench_make", lambda *a, **k: None)
    assert "closed" in PRM.explore_bench(NOW) and json.loads(core.S("CREDIT_WIDE_FAILED"))["explore"] == "2026-12-11"


def test_the_report_says_what_it_could_not_read(setting, monkeypatch):
    """F14: a lane reader that fails is said in the report words, and a planted exam is said with its content."""
    _open(setting, monkeypatch); _exam_row("premise", 90, TS); FIN.forget()
    ls = [x for x in FIN.line_state(NOW) if x["open"]][0]; assert "judges:" in ls["bought"], ls["bought"]
    def boom(*a, **k): raise RuntimeError("planted")
    monkeypatch.setattr(EX, "passes", boom)
    ls = [x for x in FIN.line_state(NOW) if x["open"]][0]; assert "could not be read" in ls["bought"], ls["bought"]


def test_the_open_lane_paces_the_challengers_and_the_wide_keys_in_one_call(setting, monkeypatch):
    """RUL-MU2fix 8: ONE _credit_target(T) gives the challenger keys their curve targets AND the first open wide key one step more; the lane closed -> all 7 keys 0."""
    _behind(setting, monkeypatch)
    setting("CHALLENGER_ON", "TRUE"); setting("DOCTOR_SHARE_PCT", "100"); setting("GOLD_PAIRS_PER_CARD", "30"); setting("EXPLORE_ROUNDS_WEEK", "0")
    _exam_row("long_script", 90, TS); _exam_row("premise", 90, TS)
    t = SG._credit_target(NOW); ch = SG._challenger_targets(NOW)
    assert all(t[k]["target"] == ch[k]["target"] for k in SG.CHALLENGER_KEYS) and t["GOLD_PAIRS_PER_CARD"]["target"] == "40", t
    monkeypatch.setattr(FIN, "lane", lambda now=None: None)
    t = SG._credit_target(NOW)
    assert all(t[k]["target"] == "0" for k in ("THINK_BOOST_VARIANTS",) + SG.CHALLENGER_KEYS + SG.WIDE_KEYS), t


def test_a_credit_line_or_a_gate_that_cannot_be_read_shuts_the_wide_keys(setting, monkeypatch):
    """CR-MU2fix 6 (money fails closed): a gate that raises is shut (the key stays); a credit line that cannot be read in the wide step shuts every wide key, the challenger keys stay."""
    _behind(setting, monkeypatch); setting("GOLD_PAIRS_PER_CARD", "30"); setting("DOCTOR_SHARE_PCT", "100")
    monkeypatch.setattr(SG, "_wide_gate", lambda k, now: (_ for _ in ()).throw(RuntimeError("x")))
    assert SG._credit_target(NOW)["GOLD_PAIRS_PER_CARD"]["target"] == "30"
    real = FIN.line_state
    def pick(now=None):                      # raises only for the wide step of _credit_target (the challenger step and the wide report read the same line)
        import sys
        if sys._getframe(1).f_code.co_name == "_credit_target": raise RuntimeError("y")
        return real(now)
    monkeypatch.setattr(FIN, "line_state", pick)
    warns = []; monkeypatch.setattr(SG, "log", lambda m, lvl="INFO", *a, **k: warns.append((lvl, m))); t = SG._credit_target(NOW)
    assert all(t[k]["target"] == "0" for k in SG.WIDE_KEYS) and "THINK_BOOST_VARIANTS" in t and all(k in t for k in SG.CHALLENGER_KEYS), t
    assert all(t[k]["why"].startswith("the credit line could not be read (RuntimeError: y") for k in SG.WIDE_KEYS), t          # RUL-MU2s 7: the cause, not "the Claude credit lane is closed"
    assert [m for lvl, m in warns if lvl == "WARN" and m.startswith("strategy CREDIT")] == ["strategy CREDIT: " + t["GOLD_PAIRS_PER_CARD"]["why"]], warns      # one fault, one line, with its cause


def test_a_credit_line_that_cannot_be_read_shuts_the_challenger_shares_too(setting, monkeypatch):
    """CR-MU2fixc 2 (money fails closed): FIN.line_state raising for EVERY caller -> rule CREDIT is still read: the three challenger shares and the three wide keys are 0, none keeps its cell."""
    _behind(setting, monkeypatch); setting("CHALLENGER_ON", "TRUE"); setting("CHALLENGER_SHARE_HOOK", "20"); setting("GOLD_PAIRS_PER_CARD", "30")
    monkeypatch.setattr(FIN, "line_state", lambda now=None: (_ for _ in ()).throw(RuntimeError("z")))
    t = SG.targets(NOW)
    assert all(k in t and t[k]["target"] == "0" and t[k]["rule"] == "CREDIT" for k in SG.CHALLENGER_KEYS + SG.WIDE_KEYS), t
    assert t["THINK_BOOST_VARIANTS"]["target"] == "0" and t["THINK_BOOST_VARIANTS"]["rule"] == "CREDIT", t          # RUL-MU2r1 G14 (C2): the boost stays under CREDIT, shut, not left at its cell


def test_the_boosts_cost_read_raising_shuts_the_boost_the_shares_and_the_wide_keys_with_the_cause_in_the_why(setting, monkeypatch):
    """CR-MU2r SF F2 + F3 (RUL-MU2r1 G14 C1; money fails closed): FIN.cover raising inside _boost_target while FIN.line_state works -> the boost, the three shares and the three wide keys read "0";
    every why carries the cause (the exception class and its text: a code bug never looks like a credit outage); ONE WARN line is written for the one fault."""
    _behind(setting, monkeypatch); setting("CHALLENGER_ON", "TRUE"); setting("CHALLENGER_SHARE_HOOK", "20"); setting("GOLD_PAIRS_PER_CARD", "30")
    monkeypatch.setattr(FIN, "cover", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("cover broke")))
    warns = []; monkeypatch.setattr(SG, "log", lambda m, lvl="INFO", *a, **k: warns.append((lvl, m)))
    t = SG._credit_target(NOW); keys = ("THINK_BOOST_VARIANTS",) + SG.CHALLENGER_KEYS + SG.WIDE_KEYS
    assert all(t[k]["target"] == "0" and t[k]["why"].startswith("the credit line could not be read (RuntimeError: cover broke") for k in keys), t
    assert len([m for lvl, m in warns if lvl == "WARN" and "the credit line could not be read" in m]) == 1, warns


def test_a_key_inside_the_credit_raise_never_reaches_the_why_or_the_log(setting, monkeypatch):
    """RUL-MU2s 5 (RD-MU2s TG F2): the cause in the why reaches the Decisions row and the log - scrub() takes out a key the pipeline holds (its env value) and a
    key=... token; the [:60] cut only bounds the length."""
    _behind(setting, monkeypatch); setting("CHALLENGER_ON", "TRUE"); setting("CHALLENGER_SHARE_HOOK", "20"); setting("GOLD_PAIRS_PER_CARD", "30")
    monkeypatch.setenv("PEXELS_KEY", "pexels0123456789secret")
    monkeypatch.setattr(FIN, "cover", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("cover broke pexels0123456789secret key=AKIAabcdefghijklmnop")))
    warns = []; monkeypatch.setattr(SG, "log", lambda m, lvl="INFO", *a, **k: warns.append((lvl, m)))
    t = SG._credit_target(NOW); keys = ("THINK_BOOST_VARIANTS",) + SG.CHALLENGER_KEYS + SG.WIDE_KEYS
    assert all(t[k]["why"] == "the credit line could not be read (RuntimeError: cover broke *** key=***)" for k in keys), t
    assert [m for lvl, m in warns if lvl == "WARN" and "the credit line could not be read" in m] == ["strategy CREDIT: " + t["THINK_BOOST_VARIANTS"]["why"]], warns
    assert not [m for _, m in warns if "pexels0123456789secret" in m or "AKIAabcdefghijklmnop" in m], warns


def test_a_raise_in_the_challenger_read_alone_shuts_the_three_shares_and_leaves_the_boost(setting, monkeypatch):
    """CR-MU2r TG F3 (G14): only the challenger read raising (FIN.cover, the month's estimate or a card's dryness inside it) -> the three shares read "0" with the cause in the why,
    while THINK_BOOST_VARIANTS keeps its own computed target and why: the inner catch of `_challenger_targets` answers, not the outer one of `_credit_target`."""
    setting("CREDIT_BURN_ON", "TRUE")      # v12 V4b step 10: conftest's OLD_V4B runs the older tests with the burn-down FALSE; this test reads its sweep, its report or its curve
    _behind(setting, monkeypatch); setting("CHALLENGER_ON", "TRUE"); setting("CHALLENGER_SHARE_HOOK", "20")
    ok = SG._credit_target(NOW)
    monkeypatch.setattr(SG, "_challenger_targets_read", lambda now: (_ for _ in ()).throw(RuntimeError("read broke")))
    t = SG._credit_target(NOW)
    assert all(t[k]["target"] == "0" and t[k]["why"].startswith("the credit line could not be read (RuntimeError: read broke") for k in SG.CHALLENGER_KEYS), t
    assert t["THINK_BOOST_VARIANTS"] == ok["THINK_BOOST_VARIANTS"] and not t["THINK_BOOST_VARIANTS"]["why"].startswith("the credit line could not be read"), t


def test_a_share_cell_that_is_no_number_shuts_the_three_shares_alone_with_the_burn_down_off_as_with_it_on(setting, monkeypatch):
    """CR_MG_A F3 + TESTGAP_MG_A F3 (G14 holds on both values of the switch): CREDIT_BURN_ON FALSE reads the three cells inside the same inner catch as TRUE - a typed "20%" shuts the three
    shares (each "0", the ValueError in the why, ONE log line) and the boost and the wide keys keep exactly the target and why they have with a clean cell."""
    setting("CREDIT_BURN_ON", "FALSE"); _behind(setting, monkeypatch); setting("CHALLENGER_ON", "TRUE"); setting("CHALLENGER_SHARE_HOOK", "20")
    ok = SG._credit_target(NOW); assert ok["CHALLENGER_SHARE_HOOK"]["target"] == "20" and ok["CHALLENGER_SHARE_HOOK"]["why"].startswith("the burn-down is off"), ok
    setting("CHALLENGER_SHARE_HOOK", "20%"); warns = []
    monkeypatch.setattr(SG, "log", lambda m, lvl="INFO", *a, **k: warns.append((lvl, m)))
    t = SG._credit_target(NOW)
    assert all(t[k]["target"] == "0" and t[k]["why"].startswith("the credit line could not be read (ValueError") for k in SG.CHALLENGER_KEYS), t
    assert all(t[k] == ok[k] for k in ("THINK_BOOST_VARIANTS",) + SG.WIDE_KEYS) and not t["THINK_BOOST_VARIANTS"]["why"].startswith("the credit line could not be read"), t
    assert len([m for l, m in warns if l == "WARN" and "the credit line could not be read" in m]) == 1, warns
