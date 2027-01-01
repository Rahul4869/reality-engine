"""v12 V4c step 13 - the independent auditor, department A (owner's item 151 (5)): once a month a model that is not the CEO's reads FACTS only and points out at
most five things, each with evidence that resolves; it changes nothing; the CEO must fix or reject each in writing; only a P0 reaches the owner. Switch: AUDITOR_ON.
No clock: every time is an offset from NOW."""
import ast, datetime as dt, json, os
import pytest
from whatifs import core, models as M, governor as G, notify as NT, costguard as CG
from whatifs.core import iso
from whatifs.org import DEPARTMENTS, audit as AUD, registry as REG, risk as RISK, schemas as SC, strategy as STR, levers as LV, palace as PAL

NOW = dt.datetime(2026, 11, 3, 12, 0, tzinfo=dt.timezone.utc)      # a fixed past Tuesday

@pytest.fixture(autouse=True)
def _on(monkeypatch):
    for k in ("AUDITOR_ON", "STRATEGY_ON", "ACT_OR_EXPLAIN_ON"): core.set_setting(k, "TRUE")
    monkeypatch.setattr(G, "opus_allowed", lambda: True)
    monkeypatch.setattr(RISK, "monthly_room", lambda est, now=None: True)

def drow(tab, **kw):
    r = {c: "" for c in core.TABS[tab]}; r.update(kw); return r

def good(n=1, **kw):
    f = {"title": f"finding number {n}", "evidence": ["tab:Cost_Log"], "impact": "money", "size": "small", "severity": "P2", "suggested": "look at it"}
    f.update(kw); return f

def reply(monkeypatch, *findings, role="opus", seen=None):
    def ask(r, system, prompt, **k):
        if seen is not None: seen.append((r, prompt))
        M._note_call("claude", role, f"fake-{role}")
        return {"findings": list(findings)}
    monkeypatch.setattr(M, "ask", ask)

def audits(st): return [r for r in st.rows("Decisions") if r.get("rule") == "AUDIT"]

def test_the_auditor_reads_facts_only(monkeypatch):
    st = core.store(); seen = []; reply(monkeypatch, good(), seen=seen)
    st.append("Decisions", [drow("Decisions", id="DEC-w1", ts=iso(NOW), rule="WATCH", key="repetition", new="p1", why="PLANTED-WHY-TEXT", numbers='{"x": "PLANTED-NUMBERS"}', state="watch")])
    st.append("Cost_Log", [drow("Cost_Log", ts=iso(NOW), item="writer", inr="12", role="writer", basis="measured")])
    f = AUD.facts(NOW, st)
    assert "why" not in AUD.DECISION_COLS and set(AUD.DECISION_COLS) <= set(core.TABS["Decisions"])
    for tab in ("Decisions", "last_audit"): assert all(set(r) == set(AUD.DECISION_COLS) for r in f[tab])
    for tab, cols in AUD.FACT_TABS.items(): assert all(set(r) <= set(cols) | {"n", "month", "inr", "item"} for r in f[tab]), tab
    assert AUD.run(NOW, st)["ran"]
    role, prompt = seen[0]
    assert role == "auditor" and "PLANTED-WHY-TEXT" not in prompt and "PLANTED-NUMBERS" not in prompt and "repetition" in prompt and "writer" in prompt

def test_at_most_five_findings_each_with_evidence_that_resolves(monkeypatch):
    st = core.store(); reply(monkeypatch, *[good(i) for i in range(1, 8)])
    assert AUD.run(NOW, st)["kept"] == 5 and len(audits(st)) == 5          # seven named, the first five kept in the model's own order
    assert [r["new"] for r in audits(st)] == [f"finding number {i}" for i in range(1, 6)]
    core.set_setting("AUDIT_MONTH", "")
    st2 = core.store()
    reply(monkeypatch, good(11), good(12, evidence=[]), good(13, evidence=["tab:No_Such_Tab"]), good(14, evidence=["tab:Cost_Log", "setting:NO_SUCH_CELL"]), good(15), good(16))
    assert AUD.run(NOW + dt.timedelta(days=1), st2)["kept"] == 2 and [r["new"] for r in audits(st2)[5:]] == ["finding number 11", "finding number 15"]      # no evidence, or a reference that does not resolve: dropped; the sixth is never read

def test_an_audit_answered_by_the_ceos_own_model_is_void(monkeypatch):
    st = core.store(); seen = []; reply(monkeypatch, good(), role="sonnet", seen=seen)          # the CEO's strategy is on the sonnet chain
    out = AUD.run(NOW, st); assert out["void"] and not out["ran"] and audits(st) == [] and len(seen) == 1
    assert "void" in out["line"] and core.S("AUDIT_MONTH") == "2026-11:1"
    assert AUD.run(NOW + dt.timedelta(days=1), st)["void"] and len(seen) == 2 and core.S("AUDIT_MONTH") == "2026-11:2"
    assert AUD.run(NOW + dt.timedelta(days=2), st) is None and len(seen) == 2          # a third call in the month is not made
    assert AUD.run(NOW + dt.timedelta(days=30), st)["void"] and len(seen) == 3          # the next month is its own
    core.set_setting("AUDIT_MONTH", ""); seen.clear(); reply(monkeypatch, good(), role="opus", seen=seen)
    assert AUD.run(NOW, st)["ran"] and len(audits(st)) == 1          # NOT void: an answer whose last_call role is opus
    core.set_setting("AUDIT_MONTH", ""); seen.clear(); before = len(audits(st))
    monkeypatch.setattr(G, "opus_allowed", lambda: False); reply(monkeypatch, good(), seen=seen)
    out = AUD.run(NOW, st)
    assert out["ran"] is False and not seen and len(audits(st)) == before and core.S("AUDIT_MONTH") == "" and "only the CEO's own model family may be used now" in out["line"]          # no call, none counted

def test_the_auditor_changes_nothing(monkeypatch):
    assert REG.DEPTS["A"]["levers"] == () and REG.DEPTS["A"]["cap_inr"] is None and not any(REG.may_change("A", k) for k in set(core.DEFAULTS) | set(LV.LEVERS))
    m = {"type": "ticket", "from_dept": "A", "to_depts": ["D4"], "subject": "Lower the gap between punchlines to 40 seconds",
         "body": {"lever_class": "B", "target": "JOKE_EVERY_SEC_LONG", "value": 40, "acceptance_test": "the next script passes joke_density at 40 seconds", "rollback": "set it back to the old value"},
         "done_when": "the setting reads 40 and the next script passes the check"}
    assert any("not by A" in p for p in SC.check_memo(m)[1]) and "A" not in SC.TYPES["ticket"]["from"] and "C" in SC.TYPES["ticket"]["from"]
    tree = ast.parse(open(AUD.__file__, encoding="utf-8").read()); names = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import): names |= {a.name.split(".")[-1] for a in n.names}
        if isinstance(n, ast.ImportFrom): names |= {n.module.split(".")[-1]} | {a.name for a in n.names}
    assert "execute" not in names and "set_setting" not in names
    wrote = []; real = core.set_setting
    monkeypatch.setattr(core, "set_setting", lambda k, v, *a, **kw: (wrote.append(k), real(k, v, *a, **kw))[1])
    reply(monkeypatch, good()); AUD.run(NOW, core.store()); assert set(wrote) == {"AUDIT_MONTH"}          # its one cell is bookkeeping, never a lever

def test_only_a_p0_reaches_needs_you(monkeypatch):
    st = core.store(); sent = []
    monkeypatch.setattr(NT, "send", lambda kind, text, **kw: sent.append((kind, text, kw)))
    reply(monkeypatch, good(1), good(2, severity="P1"), good(3, severity="P0", title="the money lane is open"))
    assert AUD.run(NOW, st)["kept"] == 3
    assert [s[0] for s in sent] == ["audit_p0"] and "the money lane is open" in sent[0][1] and sent[0][2]["default"] == "the pipeline goes on as it is" and sent[0][2]["tier"] == "now" and sent[0][2]["expires_h"] == 72
    assert NT.klass("audit_p0") == NT.CARD and NT.group("audit_p0") == "needs"

def test_the_p0_card_speaks_in_the_owners_words(monkeypatch):
    """OPEN_ISSUES_PENDING 213 / REREVIEW_H15d 22 (PLAN-M3): the card he reads says "a serious problem", never the code's word "P0"."""
    sent = []; monkeypatch.setattr(NT, "send", lambda kind, text, **kw: sent.append((kind, text, kw)))
    reply(monkeypatch, good(3, severity="P0", title="the money lane is open")); AUD.run(NOW, core.store())
    assert [s[0] for s in sent] == ["audit_p0"] and "P0" not in sent[0][1] and "serious problem" in sent[0][1] and "the money lane is open" in sent[0][1]

def test_an_unanswered_finding_fails_act_or_explain_after_7_days(monkeypatch):
    st = core.store(); reply(monkeypatch, good()); AUD.run(NOW, st); fid = audits(st)[0]["id"]
    def mine(now): return [f for f in STR.findings(now, st) if f["source"] == "auditor"]
    assert [f["id"] for f in mine(NOW)] == [fid] and STR.scorecard(NOW + dt.timedelta(days=6), st)["late"] == 0
    late = NOW + dt.timedelta(days=8); assert mine(late)[0]["due"] < iso(late) and STR.scorecard(late, st)["late"] == 1          # no ticket, no reason: late
    st.append("Tickets", [drow("Tickets", id="TKT-a1", created=iso(NOW), updated=iso(NOW), from_dept="C", dept="D1", target="SHORTS_PER_MONTH", state="verified", decision_ref=fid)])
    assert STR.scorecard(late, st)["late"] == 0 and mine(late)[0]["action"] == "TKT-a1"

def test_the_next_audit_is_given_the_answers(monkeypatch):
    st = core.store(); seen = []; reply(monkeypatch, good(1, title="the writer lane is dear"), seen=seen); AUD.run(NOW, st); fid = audits(st)[0]["id"]
    st.append("Tickets", [drow("Tickets", id="TKT-a1", created=iso(NOW), updated=iso(NOW), from_dept="C", dept="D1", target="SHORTS_PER_MONTH", state="verified", decision_ref=fid)])
    assert AUD.close(NOW + dt.timedelta(days=2), st) == 1 and audits(st)[0]["state"] == "judged" and audits(st)[0]["observed"] == "FIXED:TKT-a1"
    assert AUD.grade(NOW, st) is None
    st.append("Decisions", [drow("Decisions", id="PRM-x", rule="PROMISE", state="kept", ticket="TKT-a1", numbers='{"dept": "D1"}')]); assert AUD.grade(NOW, st) == 100.0
    AUD.run(NOW + dt.timedelta(days=30), st)
    prompt = seen[-1][1]; assert len(seen) == 2 and "the writer lane is dear" in prompt and "FIXED:TKT-a1" in prompt and "judged" in prompt

def test_there_are_eighteen_departments_and_the_auditor_is_wired():
    assert len(DEPARTMENTS) == 18 and "A" in DEPARTMENTS and "A" in REG.ENTRY and "A" in REG.DEPTS and "A" in PAL.ACTORS
    assert REG.entry_issues() == [] and REG.data_issues() == [] and "A" not in REG.PENDING
    assert M.ROUTES["auditor"] == ("opus", "judge") and "auditor" in CG.OVERHEAD and "auditor" in CG.UNCAPPED and "auditor" not in CG.PRODUCTION
    assert core.DEFAULTS["AUDITOR_ON"][0] == "FALSE" and core.DEFAULTS["AUDIT_EST_INR"][0] == "25" and core.DEFAULTS["AUDIT_TRIES_MONTH"][0] == "2" and core.DEFAULTS["AUDIT_MONTH"][0] == ""      # ROLES B2 (item 636): the auditor ships OFF (nobody acts on it); this file turns it on for its own tests
    line = [l for l in CG._org_lines() if l["key"] == "auditor"][0]; assert line["n"] == 2 and line["unit_inr"] == 25.0 and line["inr"] == 50.0
    core.set_setting("AUDITOR_ON", "FALSE"); assert AUD.run(NOW, core.store()) is None and not [l for l in CG._org_lines() if l["key"] == "auditor"]

def test_a_batch_answer_names_its_model(monkeypatch):
    import types
    core.set_setting("BATCH_ON", "TRUE"); monkeypatch.setattr(M, "FAKE", False)
    for n in ("claude_allowed", "opus_allowed"): monkeypatch.setattr(G, n, lambda: True)
    monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False)
    monkeypatch.setattr(M, "_claude_body", lambda *a, **k: ({}, {}, {}, 0, "model-under-test", None))
    monkeypatch.setattr(M.requests, "post", lambda *a, **k: types.SimpleNamespace(status_code=200, json=lambda: {"id": "b1"}))
    ended = types.SimpleNamespace(json=lambda: {"processing_status": "ended", "results_url": "u"})
    result = types.SimpleNamespace(text=json.dumps({"result": {"type": "succeeded", "message": {"content": [{"type": "text", "text": json.dumps({"findings": []})}], "usage": {}, "stop_reason": "end_turn"}}}))
    gets = [ended, result]; monkeypatch.setattr(M.requests, "get", lambda *a, **k: gets.pop(0))
    monkeypatch.setattr(M, "claude_usd", lambda fam, u, *a: (0.0, 0.0, {"in": 0, "read": 0, "w5": 0, "w1h": 0, "out": 0}))
    monkeypatch.setattr(M, "cost", lambda *a, **k: None); monkeypatch.setattr(M.CACHE, "record", lambda *a, **k: None); monkeypatch.setattr(M.time, "sleep", lambda s: None)
    M.ask_batch("auditor", "s", "p"); assert M.last_call()["role"] == "opus"          # CR-2C F3: the K2 void check reads this

def test_a_rejected_finding_is_judged(monkeypatch):
    from whatifs.org import memos as MEM
    st = core.store(); reply(monkeypatch, good()); AUD.run(NOW, st); fid = audits(st)[0]["id"]
    real = MEM.find; later = []
    def find(st=None, rs=None, live=True, **match): return real(st, rs, live, **match) + [m for m in later if all(m.get(k) == v for k, v in match.items())]
    monkeypatch.setattr(MEM, "find", find)
    def defer(why): later[:] = [{"id": "DM-" + fid, "type": "decision_memo", "from_dept": "C", "to_depts": ["D1"], "subject": "Later", "status": "open",
                                 "body": {"decision": "LATER: no change is made for this finding now", "why": why, "memos_cited": [fid], "lever_class": "none", "tickets": [], "owner_approval": False}}]
    defer("x" * (STR.REASON_MIN - 1))
    assert AUD.close(NOW + dt.timedelta(days=2), st) == 0 and audits(st)[0]["state"] == "watch"
    defer("x" * STR.REASON_MIN)
    assert AUD.close(NOW + dt.timedelta(days=2), st) == 1 and audits(st)[0]["observed"] == "REJECTED" and audits(st)[0]["state"] == "judged"

def test_no_monthly_room_makes_no_call(monkeypatch):
    st = core.store(); seen = []
    monkeypatch.setattr(RISK, "monthly_room", lambda est, now=None: False); reply(monkeypatch, good(), seen=seen)
    out = AUD.run(NOW, st)
    assert out["ran"] is False and seen == [] and core.S("AUDIT_MONTH") == "" and "kept for the daily brief" in out["line"]

def test_a_failed_call_counts_one_try_and_envelope_full_none(monkeypatch):
    st = core.store()
    def boom(*a, **k): raise RuntimeError("x")
    monkeypatch.setattr(M, "ask", boom)
    out = AUD.run(NOW, st)
    assert out["failed"] and core.S("AUDIT_MONTH") == "2026-11:1" and audits(st) == []
    reply(monkeypatch, good()); assert AUD.run(NOW + dt.timedelta(days=1), st)["ran"]
    core.set_setting("AUDIT_MONTH", "")
    def full(*a, **k): raise M.EnvelopeFull("x")
    monkeypatch.setattr(M, "ask", full)
    out = AUD.run(NOW, st)
    assert core.S("AUDIT_MONTH") == "" and "door kept" in out["line"]

def test_the_audit_cadence_cell_spaces_the_audits(monkeypatch):
    st = core.store(); core.set_setting("AUDIT_EVERY_M", "2"); reply(monkeypatch, good())
    assert AUD.run(NOW, st)["ran"]
    assert AUD.run(NOW + dt.timedelta(days=30), st) is None
    assert AUD.run(NOW + dt.timedelta(days=61), st)["ran"]

def test_the_facts_survive_a_failed_savings_read_and_carry_the_features(monkeypatch):
    from whatifs.org import finance as FIN
    st = core.store(); r1 = drow("Features", id="FT-1", week="2026-W45", source_date="2026-11-01", action="make a test"); r1["class"] = "C"
    st.append("Features", [r1, drow("Features", id="FT-2", week="2026-W45", what="NO-DATE")])
    monkeypatch.setattr(FIN, "savings", lambda now=None: (_ for _ in ()).throw(RuntimeError("x")))
    f = AUD.facts(NOW, st)
    assert f["savings"] == {} and [r["source_date"] for r in f["Features"]] == ["2026-11-01"] and set(f["Features"][0]) == set(AUD.FACT_TABS["Features"])

def test_a_dropped_finding_is_said_in_the_line(monkeypatch):
    st = core.store(); reply(monkeypatch, good(1), good(2, evidence=["tab:No_Such_Tab"]))
    out = AUD.run(NOW, st); assert out["kept"] == 1 and "1 dropped" in out["line"]
