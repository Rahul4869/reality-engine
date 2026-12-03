"""v12 V4c step 8 - the drift watch (owner's item 146 (4)): the pinned measures of the last 28 days against a launch baseline written once; the first firing
reading only speaks, the next one undoes the newest verified change through the engine's own rollback, one a week. Switch: DRIFT_WATCH_ON. No clock: every time is an offset from NOW."""
import datetime as dt, json
import pytest
from whatifs import core, notify as NT
from whatifs.core import iso
from whatifs.org import risk as RISK, execute as EX, memos as MEM

NOW = dt.datetime(2026, 11, 18, 12, 0, tzinfo=dt.timezone.utc)      # a fixed past Wednesday: a memo's evidence may not be dated in the future

def week(k): return NOW + dt.timedelta(days=7 * k)

@pytest.fixture(autouse=True)
def _on(monkeypatch):
    core.set_setting("DRIFT_WATCH_ON", "TRUE"); core.set_setting("STRATEGY_ON", "TRUE")
    sent, calls = [], []
    monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: sent.append((kind, text)) or "x")
    def fake_rb(row, t, why, st, now, gone=False):
        calls.append(row["id"]); EX._save(st, row, now, state="rolled_back", note=str(why)[:400]); return "rolled_back"
    monkeypatch.setattr(EX, "_rollback", fake_rb)
    return sent, calls

def base(slop=20.0, flags=None):
    b = {"slop": slop, "n": 6, "set": "x"}
    if flags is not None: b["policy_flags"] = flags
    core.set_setting("DRIFT_BASELINE", json.dumps(b))

def slops(st, vals, first=1):
    for i, v in enumerate(vals): st.append("Slop_Scores", [{"ts": iso(NOW - dt.timedelta(days=first + i)), "episode_id": f"ep{i}", "slop": v}])

def ver(st, tid, cls, days_ago, dept="D4", target="JOKE_EVERY_SEC_LONG"):
    row = {c: "" for c in core.TABS[EX.TAB]}
    row.update(id=tid, change_id="LC-" + tid, lever_class=cls, dept=dept, target=target, state="verified", applied_at=iso(NOW - dt.timedelta(days=days_ago)),
               created=iso(NOW - dt.timedelta(days=days_ago)), updated=iso(NOW - dt.timedelta(days=days_ago)), undo="[]", attempts="1")
    st.append(EX.TAB, [row])

def drift_rows(st): return [r for r in RISK._rows(st) if r["key"] == "drift"]

def test_the_first_firing_reading_only_speaks(_on):
    sent, calls = _on; st = core.store(); slops(st, [32, 32, 32]); base(20.0)
    ver(st, "t1", "B", 5)
    RISK.run(week(0), st)
    assert calls == [] and len(sent) == 1 and sent[0][0] == "drift" and "Nothing is undone yet" in sent[0][1]
    base(40.0); RISK.run(week(1), st)                                                   # week 2: quiet (32 against 40)
    base(20.0); RISK.run(week(2), st)                                                   # firing again after a gap: the first reading again, it only speaks
    assert calls == [] and "Nothing is undone yet" in sent[-1][1]

def test_drift_beyond_the_band_undoes_the_newest_change_only(_on):
    sent, calls = _on; st = core.store(); slops(st, [32, 32, 32]); base(20.0)
    ver(st, "a", "B", 20); ver(st, "b", "B", 10); ver(st, "c", "A", 3)
    RISK.run(week(0), st); assert calls == [] and len(sent) == 1
    RISK.run(week(1), st)
    assert calls == ["c"] and len(sent) == 2 and "was undone" in sent[1][1]               # exactly ONE undo, the newest
    RISK.run(week(2), st)
    assert calls == ["c", "b"] and len(sent) == 3                                       # the third week still firing: the second

def test_inside_the_band_nothing_is_undone(_on):
    sent, calls = _on; st = core.store(); slops(st, [32, 32, 32]); base(25.0); ver(st, "a", "B", 3)
    for k in range(3): RISK.run(week(k), st)
    assert calls == [] and sent == [] and drift_rows(st) == []

def test_two_measures_firing_undo_one_change_a_week(_on):
    sent, calls = _on; st = core.store(); slops(st, [32, 32, 32]); base(20.0, flags=0.0)
    ver(st, "a", "B", 20); ver(st, "b", "B", 10); ver(st, "c", "B", 3)
    st.append("Decisions", [RISK._row({"id": "platform_flag"}, {"point": "v1", "kind": "rejected", "numbers": {}}, "watch", "YouTube rejected it", NOW - dt.timedelta(days=1))])
    RISK.run(week(0), st); assert calls == [] and len(sent) == 2
    RISK.run(week(1), st)
    assert calls == ["c"] and len(sent) == 4 and "One change a week" in sent[-1][1]      # two lines, ONE undo

def test_an_unknown_measure_is_silent(_on):
    sent, calls = _on; st = core.store(); slops(st, [32, 32]); base(20.0)                 # two videos in the window: below DRIFT_MIN_N
    assert RISK.drift(week(0), st) == []
    RISK.run(week(0), st); assert drift_rows(st) == [] and sent == [] and calls == []

def test_the_baseline_is_written_once(_on):
    st = core.store(); core.set_setting("DRIFT_BASELINE", ""); core.set_setting("ORG_SINCE", "")
    slops(st, [30, 31, 32, 33, 34, 35], first=10)
    b = RISK.set_baseline(NOW, st); cell = str(core.S("DRIFT_BASELINE"))
    assert b and b["slop"] == 32.5 and b["n"] == 6 and json.loads(cell)["slop"] == 32.5
    st.append("Slop_Scores", [{"ts": iso(NOW), "episode_id": "ep9", "slop": 90}])           # a seventh video does not move it
    assert RISK.set_baseline(week(1), st) is None and str(core.S("DRIFT_BASELINE")) == cell

def test_a_protected_change_and_a_code_change_are_never_undone_by_drift(_on):
    sent, calls = _on; st = core.store(); slops(st, [32, 32, 32]); base(20.0)
    pm = MEM.write({"type": "problem_memo", "from_dept": "D1", "to_depts": ["D4"], "owner_visible": False, "subject": "Risk: the last scripts are converging",
                    "body": {"what_failed": "converging", "where": "Decisions:x", "attempt": 1, "error_class": "repetition_trend"},
                    "evidence": [{"source": "Decisions:x", "date": "2026-11-20", "type": "own data", "finding": "converging"}], "dedupe_key": "risk|repetition", "done_when": "no longer fires"})
    tk = MEM.write({"type": "ticket", "from_dept": "C", "to_depts": ["D4"], "subject": "Change JOKE_EVERY_SEC_LONG", "links": {"problem_memo": pm["id"]},
                    "body": {"lever_class": "B", "target": "JOKE_EVERY_SEC_LONG", "value": 12, "acceptance_test": "the next video passes", "rollback": "put the earlier value back"}, "done_when": "verified or rolled back"})
    ver(st, "plain", "B", 12); ver(st, tk["id"], "B", 2); ver(st, "code", "E", 1)         # newest first: code, the protected repair, the plain change
    RISK.run(week(0), st); RISK.run(week(1), st)
    assert calls == ["plain"] and "code change (JOKE_EVERY_SEC_LONG) is never undone" in sent[-1][1]

def test_a_quiet_measure_never_clears_anothers_memo(_on):
    sent, calls = _on; st = core.store(); slops(st, [32, 32, 32]); base(20.0, flags=0.0)
    st.append("Decisions", [RISK._row({"id": "platform_flag"}, {"point": "v1", "kind": "rejected", "numbers": {}}, "watch", "YouTube rejected it", NOW - dt.timedelta(days=1))])
    n, memos = RISK.run(week(0), st)
    for m in [m for m in memos if m["dedupe_key"] == "risk|drift"]: MEM.write(m)
    assert [m for m in MEM.find(st, type="problem_memo", from_dept="D1") if m.get("dedupe_key") == "risk|drift"]
    base(40.0, flags=0.0)                                                               # slop is quiet now; the flag still fires
    RISK.run(week(1), st)
    assert [m for m in MEM.find(st, type="problem_memo", from_dept="D1") if m.get("dedupe_key") == "risk|drift"]      # the memo stays open
    core.set_setting("DRIFT_BASELINE", json.dumps({"slop": 40.0, "policy_flags": 5.0, "n": 6, "set": "x"}))                # nothing fires: the pass clears it
    RISK.run(week(2), st)
    assert not [m for m in MEM.find(st, type="problem_memo", from_dept="D1") if m.get("dedupe_key") == "risk|drift"]

def test_the_four_older_watch_rows_run_as_before():
    assert [w["id"] for w in RISK.WATCH][:4] == ["platform_flag", "repetition", "upload_mix", "pace_slip"] and not any("act" in w for w in RISK.WATCH[:4])
    st = core.store(); slops(st, [32, 32, 32]); base(20.0)
    assert RISK.drift(week(0), st)
    core.set_setting("DRIFT_WATCH_ON", "FALSE"); assert RISK.drift(week(0), st) == []
    a = RISK.run(week(0), st); assert not [r for r in RISK._rows(st) if r["key"] == "drift"] and all(w["id"] != "drift" or True for w in RISK.WATCH) and a[0] >= 0


# ------------------------------------------------------------------ step 8 finish: the measures of variety, label and floor, the five band levers, class C
def test_the_measures_variety_label_and_floor_are_read_from_their_tabs(monkeypatch):
    from whatifs.org import verdicts as VD
    st = core.store(); ids = ["ep0", "ep1"]
    assert RISK._read_variety(ids, st, NOW) is None and RISK._read_label(ids, st, NOW) is None and RISK._read_floor(ids, st, NOW) is None      # no row: unknown, never a 0
    for e, iss in (("ep0", "variety: a; variety: b; variety: c"), ("ep0", "variety: the opening repeats; variety: the same verdict twice"), ("ep1", "")):
        st.append("Show_Log", [{"ts": iso(NOW - dt.timedelta(days=2)), "episode_id": e, "issues": iss}])
    assert RISK._read_variety(ids, st, NOW) == 1.0                                       # the NEWEST row of ep0 (2 notes) and ep1 (0): 1.0 a video
    def sheet(ts, plat, ai): st.append("Release_Sheet", [{"ts": iso(ts), "id": "s", "platform": plat, "got": json.dumps({"ai": ai})}])
    for ai in (True, True, True, False): sheet(NOW - dt.timedelta(days=3), "youtube", ai)
    sheet(NOW - dt.timedelta(days=3), "instagram", True); sheet(NOW - dt.timedelta(days=40), "youtube", False)      # another platform, and an upload older than 28 days: not counted
    assert RISK._read_label(ids, st, NOW) == 75.0
    said = {"ep0": ("pass", "v"), "ep1": ("fail", "v"), "ep2": ("", "")}
    monkeypatch.setattr(VD, "_judged", lambda e: said[e])
    assert RISK._read_floor(["ep0", "ep1", "ep2"], st, NOW) == 50.0 and RISK._read_floor(["ep2"], st, NOW) is None      # a video without a judged session is not counted

def test_a_fall_in_the_label_or_the_floor_fires_and_a_rise_does_not(monkeypatch):
    from whatifs.org import verdicts as VD
    st = core.store(); slops(st, [20.0] * 6); monkeypatch.setattr(VD, "_judged", lambda e: ("fail", "v"))
    for ai in [True] * 9 + [False]: st.append("Release_Sheet", [{"ts": iso(NOW - dt.timedelta(days=3)), "id": "s", "platform": "youtube", "got": json.dumps({"ai": ai})}])
    core.set_setting("DRIFT_BASELINE", json.dumps({"slop": 20.0, "label": 100.0, "floor": 80.0, "variety": 5.0, "n": 6, "set": "x"}))
    fired = {f["kind"] for f in RISK.drift(NOW, st) if f["fires"]}
    assert fired == {"drift_label", "drift_floor"}                                      # label 90 against 100 (no band: any step down) and floor 0 against 80 (band 20); slop level; variety unknown
    core.set_setting("DRIFT_BASELINE", json.dumps({"slop": 20.0, "label": 50.0, "floor": 80.0, "n": 6, "set": "x"}))
    assert {f["kind"] for f in RISK.drift(NOW, st) if f["fires"]} == {"drift_floor"}     # the label ROSE (90 against 50): the worse direction is down, so it is quiet

def test_every_drift_band_is_a_lever_of_d8_that_only_he_loosens():
    from whatifs.org import levers as LV, registry as REG
    cells = ("DRIFT_BAND_SLOP", "DRIFT_BAND_SIMILAR", "DRIFT_BAND_SOURCED_PCT", "DRIFT_BAND_FLOOR_PCT", "DRIFT_BAND_VARIETY")
    for k in cells: assert k in REG.DEPTS["D8"]["levers"] and LV.LEVERS[k]["owner"] == "up" and LV.LEVERS[k]["why"] == LV.GATE      # a wider band is a looser gate: it needs him
    assert LV.issues() == [] and {m["band"] for m in RISK.DRIFT if m["band"]} <= set(cells)

def test_a_knowledge_item_cannot_ride_lever_class_c():
    t = MEM.write({"type": "ticket", "from_dept": "C", "to_depts": ["D4"], "subject": "Try a knowledge item as an experiment",
                   "body": {"lever_class": "C", "target": "palace:coretest", "value": {}, "acceptance_test": "the next video passes its check", "rollback": "retire it"},
                   "done_when": "the change is verified by later evidence or rolled back"})
    assert EX.apply(MEM.get(t["id"])) == "refused"
    assert "the target of an experiment lever is 'playbook:" in EX._get(t["id"], core.store())["note"]      # class C takes a playbook target only: a Palace item is class A, through a problem memo

def test_the_sourced_measure_reads_the_newest_judged_exhibits_row_of_each_video():
    from whatifs import contract as CON
    core.set_setting("TRIAL_GRAMMAR_ON", "TRUE")
    ctx = {"room": {"script": {"script": "\n".join(["ARCHIVIST: Exhibit A: NOAA tide records, 1998.", "ARCHIVIST: Exhibit B: a tide chart.", "ARCHIVIST: Exhibit C: a harbour log."])}}}
    assert CON._pre_grammar(ctx) is False
    v, ev = CON.p_exhibits(ctx)
    assert v == CON.FAIL and "3 exhibits, 1 with a source year" in ev                    # both counts on a FAIL branch too
    st = core.store(); ids = ["E1", "E2", "E3", "E4"]
    def row(e, status, ev, feature="exhibits"): st.append("Feature_Ledger", [{"ts": iso(NOW), "episode_id": e, "stage": "script", "feature": feature, "status": status, "evidence": ev}])
    row("E1", "FAIL", "only 1 exhibit(s) name a source year (4 exhibits, 1 with a source year)")
    row("E1", "PASS", "4 exhibits, 3 with a source year")
    row("E2", "PASS", "3 exhibits, 3 with a source year")
    row("E3", "N/A", "optional in format X, not held: 3 exhibits, 0 with a source year")
    row("E2", "FAIL", "5 exhibits, 0 with a source year", feature="other")
    assert RISK._read_sourced(ids, st, NOW) == 87.5
    assert RISK._read_sourced(["E4"], st, NOW) is None
    m = [d for d in RISK.DRIFT if d["id"] == "sourced"][0]
    assert m["worse"] == "down" and m["band"] == "DRIFT_BAND_SOURCED_PCT"

# ------------------------------------------------------------------ CR-V4c2 F5, F7, RULINGS_U3ae R2 (V4c FIX2)
def test_an_unreadable_baseline_is_said_by_the_daily_check():
    from whatifs import enforce as ENF
    core.set_setting("CORE_PIN_ON", "TRUE")
    def lines(): return [x for x in ENF.core_issues() if "DRIFT_BASELINE" in x]
    core.set_setting("DRIFT_BASELINE", "{garbled"); assert len(lines()) == 1
    core.set_setting("DRIFT_BASELINE", ""); assert lines() == []
    core.set_setting("DRIFT_BASELINE", '{"slop": 20, "n": 6}'); assert lines() == []

def test_the_likeness_measure_reads_each_videos_highest_likeness_to_the_ten_before():
    import statistics
    from whatifs import similarity as SIM
    st = core.store(); sg = {"E1": "1,2,3,4", "E2": "5,6,7,8", "E3": "1,2,3,4"}
    for e, s_ in sg.items(): st.append("Script_Fingerprints", [{"episode_id": e, "sig": s_}])
    p = lambda e: [int(x) for x in sg[e].split(",")]
    expected = statistics.median([max(0.0, SIM.similarity(p("E2"), p("E1"))), max(0.0, SIM.similarity(p("E3"), p("E1")), SIM.similarity(p("E3"), p("E2")))])
    assert expected > 0 and RISK._read_similar(["E2", "E3"], st, NOW) == round(expected, 3)
    assert RISK._read_similar(["E9"], st, NOW) is None
    m = [d for d in RISK.DRIFT if d["id"] == "similar"][0]
    assert m["worse"] == "up" and m["band"] == "DRIFT_BAND_SIMILAR"

def test_a_measure_missing_on_the_baseline_day_takes_its_baseline_once_later():
    st = core.store(); core.set_setting("DRIFT_BASELINE", json.dumps({"slop": 20, "n": 6, "set": iso(NOW - dt.timedelta(days=60))}))
    slops(st, [20.0] * int(core.S("DRIFT_MIN_N", int)))
    def cell(): return json.loads(str(core.S("DRIFT_BASELINE")))
    RISK.drift(NOW, st); assert "label" not in cell()                                         # no Release_Sheet row: no value, nothing taken
    for _i in range(3): st.append("Release_Sheet", [{"ts": iso(NOW - dt.timedelta(days=2)), "id": "s", "platform": "youtube", "got": json.dumps({"ai": True})}])
    out = RISK.drift(NOW, st)
    assert cell()["label"] == 100.0 and cell()["slop"] == 20 and "label" in cell()["gained"] and not [f for f in out if f["kind"] == "drift_label"]
    st.append("Release_Sheet", [{"ts": iso(week(1)), "id": "s", "platform": "youtube", "got": json.dumps({"ai": False})}])
    out2 = RISK.drift(week(1), st)
    assert cell()["label"] == 100.0 and [f for f in out2 if f["kind"] == "drift_label" and f["fires"]]      # never moved; the later fall is now watched
