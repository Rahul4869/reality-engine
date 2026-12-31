"""v12 V4c step 17 - B-ORG II: build caps (owner's item 158 (5)): a build the organisation asks for carries a kind, a turn limit and a minute limit, none above its
kind's row of BUILD_CAPS, and no more builds of a kind than its row allows in an ISO week; the limits reach the runner; what a run used is kept in minutes and never as
a Cost_Log row; two builds of a kind stopped by a limit lower that kind by a quarter. ORG_BUILDS_ON stays FALSE and his. Switch: BUILD_CAPS_ON.
No clock: every time is a fixed past Wednesday."""
import datetime as dt, json, os
import pytest
from whatifs import core, builds as BLD
from whatifs.org import memos as MEM, execute as EXE, levers as LV

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOW = dt.datetime(2026, 11, 18, 12, 0, tzinfo=dt.timezone.utc)      # a fixed past Wednesday
BUILD = {"spec": "Add a check that measures the silence before each punchline and fails the final gate when it is under the bar.", "files": ["whatifs/contract.py"],
         "tests_to_add": ["a test that fails when the pause before a punchline is missing"], "acceptance": "the new check is in the matrix and green"}
PHRASE = "until you switch them on (ORG_BUILDS_ON); their caps exist now"

@pytest.fixture(autouse=True)
def _on(monkeypatch):
    for k in ("BUILDS_ON", "ORG_BUILDS_ON", "BUILD_CAPS_ON"): core.set_setting(k, "TRUE")
    sent = []; monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": sent.append((wf, dict(inputs))) or True)
    monkeypatch.setattr(BLD, "pr_state", lambda n: {"checks": "pending", "merged": False, "head": "h1", "state": "open", "merge_sha": ""})
    return sent

@pytest.fixture
def sent(_on): return _on

def st(): return core.store()
def trow(tid): return EXE._get(tid, st())

def ticket(subject, **value):
    m = {"type": "ticket", "from_dept": "C", "to_depts": ["D12"], "subject": subject,
         "body": {"lever_class": "E", "target": "code:pause-check", "value": dict(BUILD, **value), "acceptance_test": "the new check is in the matrix and green", "rollback": "revert the merge"},
         "done_when": "the change is verified by later evidence or rolled back"}
    return MEM.write(m)

def start(subject, **value):
    t = ticket(subject, **value); EXE.apply(MEM.get(t["id"]), now=NOW); return t

LIMITS = {"kind": "feature", "max_turns": 30, "max_minutes": 30}

def test_a_build_without_its_cap_is_refused(sent):
    for gone in ("kind", "max_turns", "max_minutes"):
        t = start(f"Add a pause check without its {gone}", **{k: v for k, v in LIMITS.items() if k != gone})
        assert trow(t["id"])["state"] == "refused" and gone in trow(t["id"])["note"], trow(t["id"])
    assert not sent and not [m for m in MEM.rows() if m["type"] == "build_request"]
    t = start("Add a pause check with all three", **LIMITS); assert trow(t["id"])["state"] == "dispatched" and len(sent) == 1

@pytest.mark.parametrize("over", [{"max_turns": 61}, {"max_minutes": 91}])
def test_a_build_above_its_kinds_cap_is_refused(sent, over):
    t = start("Add a pause check above its cap", **dict(LIMITS, **over)); n = trow(t["id"])
    assert n["state"] == "refused" and "above" in n["note"] and list(over)[0] in n["note"] and not sent, n
    t2 = start("Add a pause check on its cap", kind="feature", max_turns=60, max_minutes=90); assert trow(t2["id"])["state"] == "dispatched"

def test_a_build_past_its_kinds_weekly_count_is_refused(sent):
    a = start("Add a first pause check", **LIMITS); assert trow(a["id"])["state"] == "dispatched"          # feature: a_week 1
    b = start("Add a second pause check", **LIMITS); n = trow(b["id"])
    assert n["state"] == "refused" and "already started 1 feature build(s) this week" in n["note"] and len(sent) == 1, n
    c = start("Fix a pause check", kind="fix", max_turns=20, max_minutes=20); assert trow(c["id"])["state"] == "dispatched"      # another kind has its own count
    d = ticket("Add a pause check next week", **LIMITS); EXE.apply(MEM.get(d["id"]), now=NOW + dt.timedelta(days=7)); assert trow(d["id"])["state"] == "dispatched" and len(sent) == 3      # last week's build is not this week's

def test_the_workflow_is_sent_the_turn_and_minute_limits(sent):
    t = start("Add a pause check with limits", **LIMITS); wf, inputs = sent[0]
    assert wf == "claude-build.yml" and inputs["max_turns"] == "30" and inputs["max_minutes"] == "30" and inputs["request"] == trow(t["id"])["request_id"]
    sent.clear(); assert BLD.request_build("his own change", "tweak"); assert "max_turns" not in sent[0][1] and "max_minutes" not in sent[0][1]      # sent only when set

def test_the_workflow_file_takes_its_limits_from_inputs():
    text = open(os.path.join(ROOT, ".github", "workflows", "claude-build.yml"), encoding="utf-8").read()
    import yaml
    wf = yaml.safe_load(text); on = wf.get("on") or wf.get(True); inputs = on["workflow_dispatch"]["inputs"]; job = wf["jobs"]["build"]
    assert inputs["max_turns"]["default"] == "40" and inputs["max_minutes"]["default"] == "90" and inputs["max_turns"]["required"] is False      # today's values
    assert "inputs.max_minutes" in str(job["timeout-minutes"]) and "timeout-minutes: 90" not in text
    claude = next(s for s in job["steps"] if "claude-code-action" in str(s.get("uses", ""))); assert "inputs.max_turns" in claude["with"]["claude_args"] and "--max-turns 40" not in text
    rep = wf["jobs"]["report"]; last = rep["steps"][-1]; assert rep.get("if") == "always()" and "needs.build.outputs.outcome" in str(rep["env"]["BUILDER_OUTCOME"]) and "needs.build.outputs.t0" in str(rep["env"]["BUILD_T0"]) and '"$BUILD_REQUEST" "$MIN" "$STOPPED"' in last["run"] and 'cli build_used "$BUILD_REQUEST" "$MIN" "$STOPPED"' in last["run"]
    assert claude.get("id") == "builder" and "steps.clock.outputs.builder_minutes" in str(claude["timeout-minutes"]) and any("BUILD_T0=" in str(s.get("run", "")) for s in job["steps"]) and job["env"]["BUILD_MAX_MINUTES"] == "${{ inputs.max_minutes }}"

def test_two_overruns_tighten_the_kind(sent):
    t = start("Add a pause check that overruns", **LIMITS); rid = trow(t["id"])["request_id"]
    assert EXE.build_opened(rid, "50", minutes=29, stopped=True, now=NOW)
    row = trow(t["id"]); EXE._verify_build(row, st(), NOW)
    assert not [m for m in MEM.rows() if m["type"] == "ticket" and m["body"].get("target") == "BUILD_CAPS"]          # one stopped build is not two
    st().append("Lever_Changes", [{"ts": core.iso(NOW), "ticket_id": "EARLIER", "action": "build_used", "proof": json.dumps({"kind": "feature", "minutes": 90, "stopped": True})}])
    EXE._verify_build(trow(t["id"]), st(), NOW)
    tk = [m for m in MEM.rows() if m["type"] == "ticket" and m["body"].get("target") == "BUILD_CAPS"]; assert len(tk) == 1 and tk[0]["from_dept"] == "D11" and tk[0]["body"]["lever_class"] == "B"
    new = json.loads(tk[0]["body"]["value"]); assert (new["feature"]["max_turns"], new["feature"]["max_minutes"], new["feature"]["a_week"]) == (45, 67, 1) and new["fix"] == json.loads(core.DEFAULTS["BUILD_CAPS"][0])["fix"]
    ok = LV.check("D11", "BUILD_CAPS", tk[0]["body"]["value"]); assert ok["why"] == "" and ok["owner"] == "", ok      # the tightening goes through without him
    EXE._verify_build(trow(t["id"]), st(), NOW); assert len([m for m in MEM.rows() if m["type"] == "ticket" and m["body"].get("target") == "BUILD_CAPS"]) == 1      # the count restarts

def test_a_build_writes_no_cost_log_row(sent):
    before = len(st().rows("Cost_Log")); t = start("Add a pause check that costs no rupee", **LIMITS); rid = trow(t["id"])["request_id"]
    assert EXE.build_opened(rid, "51", minutes=12.5, stopped=False, now=NOW) and len(st().rows("Cost_Log")) == before
    used = [r for r in st().rows("Lever_Changes") if r["action"] == "build_used"]; assert len(used) == 1 and json.loads(used[0]["proof"]) == {"kind": "feature", "minutes": 12.5, "stopped": False}
    assert not [k for k in core.DEFAULTS if k.startswith("BUILD_CAPS") and "INR" in k] and "inr" not in json.dumps(MEM.get(rid)["body"]).lower()

def test_organisation_builds_stay_off_until_he_switches_them_on(sent):
    from whatifs.org import strategy as STR
    assert core.DEFAULTS["ORG_BUILDS_ON"][0] == "FALSE" and "ORG_BUILDS_ON" in STR.OWNER_ONLY and core.DEFAULTS["BUILD_CAPS_ON"][0] == "TRUE" and PHRASE in core.DEFAULTS["ORG_BUILDS_ON"][1]
    core.set_setting("ORG_BUILDS_ON", "FALSE"); t = start("Add a pause check while builds are off", **LIMITS); n = trow(t["id"])
    held = [a for a in st().rows("Owner_Actions") if a["kind"] == "org_build_held"]
    assert n["state"] == "dry" and "organisation builds are off (ORG_BUILDS_ON)" in n["note"] and not sent and len(held) == 1 and PHRASE in held[0]["text"], n      # v12 B10 K8b-5 (RUL-B10B)
    for path in ("whatifs/org/execute.py", "whatifs/org/strategy.py", "whatifs/core.py"):
        assert "B-ORG" not in open(os.path.join(ROOT, path), encoding="utf-8").read(), path
    assert LV.check("D11", "BUILD_CAPS", core.DEFAULTS["BUILD_CAPS"][0])["why"] == ""

def test_a_run_that_opened_no_pull_request_is_counted_too(sent, monkeypatch):
    t = start("Add a pause check that ran out of turns", **LIMITS); rid = trow(t["id"])["request_id"]
    assert EXE.build_used(rid, "30", "1", now=NOW) and trow(t["id"])["state"] == "dispatched"
    assert [json.loads(r["proof"]) for r in st().rows("Lever_Changes") if r["action"] == "build_used"] == [{"kind": "feature", "minutes": 30.0, "stopped": True}]
    st().append("Lever_Changes", [{"ts": core.iso(NOW), "ticket_id": "EARLIER", "action": "build_used", "proof": json.dumps({"kind": "feature", "minutes": 90, "stopped": True})}])
    EXE._verify_build(trow(t["id"]), st(), NOW)
    assert len([m for m in MEM.rows() if m["type"] == "ticket" and m["body"].get("target") == "BUILD_CAPS"]) == 1
    import sys; from whatifs import cli; t2 = start("Fix a pause check that ran out of time", kind="fix", max_turns=20, max_minutes=20); monkeypatch.setattr(sys, "argv", ["whatifs.cli", "build_used", trow(t2["id"])["request_id"], "20", "1"]); cli.main()
    used = [json.loads(r["proof"]) for r in st().rows("Lever_Changes") if r["action"] == "build_used"]      # the run's own row, the EARLIER row, and the one the command wrote
    assert len(used) == 3 and used[-1] == {"kind": "fix", "minutes": 20.0, "stopped": True}, used

def test_the_runs_minutes_reach_the_ledger_through_build_ready(sent):
    t = start("Add a pause check reported by its run", **LIMITS); rid = trow(t["id"])["request_id"]
    assert "the Execution Engine follows it" in BLD.build_ready("52", "feature", "", rid, minutes="29", stopped="1")
    assert [json.loads(r["proof"]) for r in st().rows("Lever_Changes") if r["action"] == "build_used"] == [{"kind": "feature", "minutes": 29.0, "stopped": True}]

def test_a_second_kind_waits_for_the_open_caps_ticket(sent):
    ts = []
    for kind, lim, pr in (("feature", LIMITS, "60"), ("fix", dict(kind="fix", max_turns=20, max_minutes=20), "61")):
        t = start(f"Add a {kind} pause check that overruns", **lim); rid = trow(t["id"])["request_id"]; ts.append(t)
        assert EXE.build_opened(rid, pr, minutes=lim["max_minutes"], stopped=True, now=NOW)
        st().append("Lever_Changes", [{"ts": core.iso(NOW), "ticket_id": "EARLIER", "action": "build_used", "proof": json.dumps({"kind": kind, "minutes": 90, "stopped": True})}])
    for t in ts: EXE._verify_build(trow(t["id"]), st(), NOW)
    tk = [m for m in MEM.rows() if m["type"] == "ticket" and m["body"].get("target") == "BUILD_CAPS"]      # the fix kind waits; its ticket comes from the cell once the feature ticket is resolved
    assert len(tk) == 1 and json.loads(tk[0]["body"]["value"])["feature"]["max_turns"] == 45 and json.loads(tk[0]["body"]["value"])["fix"] == json.loads(core.DEFAULTS["BUILD_CAPS"][0])["fix"]

def test_a_cap_moved_up_needs_him_and_down_does_not():
    import copy
    base = json.loads(core.DEFAULTS["BUILD_CAPS"][0])
    def moved(kind, f, v):
        j = copy.deepcopy(base); j[kind][f] = v; return LV.check("D11", "BUILD_CAPS", json.dumps(j))
    for f, v in (("max_turns", 61), ("max_minutes", 91), ("a_week", 2)): assert moved("feature", f, v)["owner"] != "", f
    r = moved("feature", "max_turns", 45); assert r["why"] == "" and r["owner"] == "", r
    assert LV.LEVERS["BUILD_CAPS"]["owner"] == "up" and LV.LEVERS["BUILD_CAPS"]["why"] == "a larger cap lets a build use more turns and minutes of the month's build money" and LV.ASK.get(LV.LEVERS["BUILD_CAPS"]["why"]) == "locked_words", LV.ASK.get(LV.LEVERS["BUILD_CAPS"]["why"])      # RUL-H17R: a raised cap is asked in locked words, never as a rupee cost (above_cap)
    bad = dict(base); bad.pop("test"); assert LV.check("D11", "BUILD_CAPS", json.dumps(bad))["why"]
    assert "from 1 to 600" in moved("fix", "max_minutes", 601)["why"] and moved("fix", "max_turns", "x")["why"] and moved("fix", "a_week", -1)["why"]

def test_a_retry_is_sent_inside_the_cap_as_it_is_now(sent):
    t = start("Add a pause check that times out", **LIMITS)
    caps = json.loads(core.DEFAULTS["BUILD_CAPS"][0]); caps["feature"].update(max_turns=20, max_minutes=20); core.set_setting("BUILD_CAPS", json.dumps(caps))
    EXE._verify_build(trow(t["id"]), st(), NOW + dt.timedelta(hours=7), MEM.get(t["id"]))
    assert len(sent) == 2 and sent[1][1]["kind"] == "repair" and sent[1][1]["max_turns"] == "20" and sent[1][1]["max_minutes"] == "20"
