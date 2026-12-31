"""v12 V4c step 12 - the pre-mortem and the risk register (owner's item 151 (4)): a risk enters the register only when code can WATCH it (an owner department, a
likelihood and damage of 1 to 5, a warning code reads daily, a mitigation that is a lever, a check or an experiment); the monthly pre-mortem is one call given
FACTS only; a firing warning opens a memo to its department; the monthly reading never takes the money the daily brief needs. Switch: PREMORTEM_ON.
No clock: every time is an offset from NOW."""
import datetime as dt, json
import pytest
from whatifs import core, models as M
from whatifs.core import iso
from whatifs.org import risk as RISK, strategy as STR, memos as MEM

NOW = dt.datetime(2026, 11, 18, 12, 0, tzinfo=dt.timezone.utc)      # a fixed past Wednesday

@pytest.fixture(autouse=True)
def _on():
    for k in ("PREMORTEM_ON", "STRATEGY_ON"): core.set_setting(k, "TRUE")

def good(**kw):
    r = {"risk": "the Shorts views fall under the line", "dept": "D1", "likelihood": 3, "damage": 4, "warning": "shorts_engaged_90d", "threshold": 1000, "kind": "lever", "mitigation": "SHORTS_PER_WEEK"}
    r.update(kw); return r

def reply(monkeypatch, *risks, seen=None):
    def ask(role, system, prompt, **k):
        if seen is not None: seen.append((role, prompt))
        return {"risks": list(risks)}
    monkeypatch.setattr(M, "ask", ask)

def cost(st, role, inr, day=1):
    row = {c: "" for c in core.TABS["Cost_Log"]}; row.update(ts=iso(NOW.replace(day=day)), role=role, inr=inr, basis="measured"); st.append("Cost_Log", [row])

def live(st): return [r for r in st.rows("Risks") if r["state"] == "live"]

def test_a_risk_enters_only_when_code_can_watch_it(monkeypatch):
    assert RISK.register_issues(good()) == []
    assert any("watch" in p for p in RISK.register_issues(good(warning="vibes")))
    assert any("mitigation" in p for p in RISK.register_issues(good(kind="experiment", mitigation="be careful")))
    assert any("mitigation" in p for p in RISK.register_issues(good(mitigation="NO_SUCH_LEVER")))
    assert any("department" in p for p in RISK.register_issues(good(dept="D99")))
    assert any("1 to 5" in p for p in RISK.register_issues(good(likelihood=6)))
    st = core.store(); reply(monkeypatch, good(), good(risk="vibes", warning="vibes"), good(risk="no plan", kind="experiment", mitigation="try"))
    out = RISK.premortem(NOW, st)
    assert out["ran"] and out["added"] == 1 and out["dropped"] == 2 and "2 dropped" in out["line"]
    assert [r["risk"] for r in live(st) if r["source"] == "premortem"] == ["the Shorts views fall under the line"]

def test_the_existing_guards_are_in_the_register():
    assert {w["id"] for w in RISK.WATCH} <= {s["warning"] for s in RISK.REGISTER_SEED}
    st = core.store(); RISK.ensure_register(st, NOW)
    assert RISK.ensure_register(st, NOW) == 0 and len(live(st)) == len(RISK.REGISTER_SEED)
    assert any(s["dept"] == "D11" for s in RISK.REGISTER_SEED)      # the money guard

def test_a_firing_warning_opens_a_memo_to_its_department(monkeypatch):
    st = core.store(); RISK.ensure_register(st, NOW)
    st.append("Risks", [{**{c: "" for c in core.TABS["Risks"]}, **good(id="RSK-t1"), "source": "premortem", "state": "live", "created": iso(NOW)}])
    monkeypatch.setitem(STR.METRICS, "shorts_engaged_90d", lambda now=None: 500.0)
    n, memos = RISK.run(NOW, st)
    mine = [m for m in memos if m["dedupe_key"] == "risk|register|RSK-t1"]
    assert len(mine) == 1 and mine[0]["to_depts"] == ["D1"] and "500" in mine[0]["body"]["what_failed"]

def test_two_risks_get_two_memos_and_one_clears_alone(monkeypatch):
    st = core.store(); vals = {"a": 500.0, "b": 500.0}
    for k, d in (("a", "D1"), ("b", "D4")):
        st.append("Risks", [{**{c: "" for c in core.TABS["Risks"]}, **good(id="RSK-" + k, dept=d, warning="m_" + k), "source": "premortem", "state": "live", "created": iso(NOW)}])
        monkeypatch.setitem(STR.METRICS, "m_" + k, lambda now=None, k=k: vals[k])
    n, memos = RISK.run(NOW, st)
    got = {m["dedupe_key"]: m["to_depts"] for m in memos if m["dedupe_key"].startswith("risk|register|")}
    assert got == {"risk|register|RSK-a": ["D1"], "risk|register|RSK-b": ["D4"]}
    for m in memos:
        if m["dedupe_key"].startswith("risk|register|"): MEM.write(m, st, NOW)
    vals["a"] = 5000.0; later = NOW + dt.timedelta(days=7); RISK.run(later, st)
    left = {m["dedupe_key"] for m in MEM.find(st, type="problem_memo", from_dept="D1") if m["dedupe_key"].startswith("risk|register|")}
    assert left == {"risk|register|RSK-b"}

def test_one_premortem_a_month_and_one_after_a_failed_month(monkeypatch):
    st = core.store(); seen = []; reply(monkeypatch, good(), seen=seen)
    assert RISK.premortem(NOW, st)["ran"] and len(seen) == 1
    assert RISK.premortem(NOW + dt.timedelta(days=1), st) is None and len(seen) == 1          # no event: not again
    monkeypatch.setattr(RISK, "_event_this_month", lambda now, st: True)
    assert RISK.premortem(NOW + dt.timedelta(days=2), st)["ran"] and len(seen) == 2           # one more after an event
    assert RISK.premortem(NOW + dt.timedelta(days=3), st) is None and len(seen) == 2          # never a third
    assert RISK.premortem(NOW + dt.timedelta(days=20), st) is not None and len(seen) == 3     # the next month, once

def test_the_premortem_is_given_facts_only(monkeypatch):
    st = core.store(); seen = []; reply(monkeypatch, good(), seen=seen)
    st.append("Decisions", [{**{c: "" for c in core.TABS["Decisions"]}, "id": "DEC-w1", "ts": iso(NOW), "rule": "WATCH", "key": "repetition", "new": "p1",
                             "why": "PLANTED-WHY-TEXT", "state": "watch"}])
    st.append("Risks", [{**{c: "" for c in core.TABS["Risks"]}, **good(id="RSK-t1"), "source": "premortem", "state": "live", "created": iso(NOW)}])
    monkeypatch.setitem(STR.METRICS, "shorts_engaged_90d", lambda now=None: 500.0)
    mem = RISK.run(NOW, st)[1][0]; mem["body"]["what_failed"] = "PLANTED-MEMO-BODY"; MEM.write(mem, st, NOW)
    RISK.premortem(NOW, st)
    role, prompt = seen[0]
    assert role == "premortem" and "PLANTED-WHY-TEXT" not in prompt and "PLANTED-MEMO-BODY" not in prompt
    assert "It is six months from now and the channel has failed. Why?" in prompt and "repetition" in prompt

def test_the_monthly_readings_never_take_the_daily_briefs_money():
    st = core.store(); core.set_setting("BUDGET_MAINT_RESERVE_INR", "100"); d20, d10 = NOW.replace(day=20), NOW.replace(day=10)
    cost(st, "strategy", 50)
    assert RISK.monthly_room(20, d20) is False                      # day 20 of 30: 50 + 20 + keep 40 > 100
    st.update("Cost_Log", "role", "strategy", {"inr": 30})
    assert RISK.monthly_room(20, d20) is True                       # 30 + 20 + 40 <= 100
    cost(st, "premortem", 0)
    assert RISK.monthly_room(20, d10) is False                      # LAST CLAUSE: day 10, Rs 3 a day, Rs 60 for the 20 days left: 30 + 20 + 60 > 100, the constant keep alone would allow it
    assert 30 + 20 + core.S("ORG_KEEP_FOR_DAILY_INR", float) <= 100
    core.set_setting("BUDGET_MAINT_RESERVE_INR", "150"); st.replace("Cost_Log", []); cost(st, "strategy", 30); cost(st, "premortem", 20)      # CR-D12 F3: Rs 20 of the reading's own money is not the daily brief's rate
    assert RISK.monthly_room(20, d10) is True                       # used 50, the daily rate 30/10 = 3, keep max(40, 60) = 60: 50 + 20 + 60 <= 150 (with the Rs 20 counted: 5 a day, 100: 170 > 150)
    st.replace("Cost_Log", []); cost(st, "strategy", 60); cost(st, "auditor", 40)
    assert RISK.monthly_room(20, d10) is False                      # an auditor row is not UNCAPPED: it is neither used nor taken off the rate (60 + 20 + max(40, 120) > 150)

def test_a_refused_premortem_is_said(monkeypatch):
    st = core.store(); core.set_setting("BUDGET_MAINT_RESERVE_INR", "100"); cost(st, "strategy", 90)
    reply(monkeypatch, good()); out = RISK.premortem(NOW, st)
    assert out["ran"] is False and "the pre-mortem did not run: the organisation's own money for this month is kept for the daily brief (Rs 90 of Rs 100 used)" in out["line"]
    assert any(r["key"] == "premortem" and r["state"] == "watch" for r in RISK._rows(st)) and core.S("PREMORTEM_MONTH") == ""      # tried again on a later day
    def full(*a, **k): raise M.EnvelopeFull("used")
    monkeypatch.setattr(M, "ask", full); core.set_setting("BUDGET_MAINT_RESERVE_INR", "1000")
    out = RISK.premortem(NOW + dt.timedelta(days=1), st); assert out["ran"] is False and out["line"].startswith("the pre-mortem did not run: the organisation's own money")      # CR-D12 R5 + F8
    held = [r for r in RISK._rows(st) if r["key"] == "premortem" and r["state"] == "watch" and str(r["ts"])[:7] == iso(NOW)[:7]]
    assert len(held) == 1 and any(c[0] == "watch" and c[1] == "premortem" for c in STR._candidates(NOW + dt.timedelta(days=1), st))      # one row (the dedupe), and a finding for step 10
    reply(monkeypatch, good()); assert RISK.premortem(NOW + dt.timedelta(days=2), st)["ran"] is True
    cleared = next(r for r in RISK._rows(st) if r["id"] == held[0]["id"])
    assert cleared["state"] == "judged" and cleared["why"].endswith("- cleared: it ran later") and not any(c[0] == "watch" and c[1] == "premortem" for c in STR._candidates(NOW + dt.timedelta(days=3), st))
    st.append("Risks", [{**{c: "" for c in core.TABS["Risks"]}, **good(id="RSK-t1"), "source": "premortem", "state": "live", "created": iso(NOW)}])
    monkeypatch.setitem(STR.METRICS, "shorts_engaged_90d", lambda now=None: 500.0)
    core.set_setting("PREMORTEM_ON", "FALSE"); assert RISK.premortem(NOW, st) is None
    assert any(f.get("sub") == "RSK-t1" for f in RISK.register_watch(NOW, st))      # the register's watch stays with the switch off
    st.replace("Risks", []); assert RISK.ensure_register(st, NOW) == len(RISK.REGISTER_SEED)      # and so do its seed rows


def test_the_money_guard_is_read_daily():                       # CR-D12 R1
    for s in RISK.REGISTER_SEED: assert RISK.register_issues(s) == [], s["id"]
    core.set_setting("RING_FENCE_ON", "TRUE"); core.set_setting("BUDGET_MAINT_RESERVE_INR", "100")
    st = core.store(); cost(st, "strategy", 90); d20 = NOW.replace(day=20)
    assert RISK.money_guard(d20, st)[0]["fires"] is True
    got = [m for m in RISK.run(d20, st)[1] if m["dedupe_key"] == "risk|money_guard"]
    assert len(got) == 1 and got[0]["to_depts"] == ["D11"]
    st.update("Cost_Log", "role", "strategy", {"inr": 10})
    assert RISK.money_guard(d20, st)[0]["fires"] is False


def test_a_metric_warning_fires_below_its_line_and_every_metric_is_classed(monkeypatch):      # CR-D12 R4
    assert set(RISK.METRIC_FIRES_BELOW) == set(STR.METRICS)
    for t in ("nan", "inf", True): assert RISK.register_issues(good(threshold=t)) != [], t
    monkeypatch.setitem(STR.METRICS, "m_new", lambda now=None: 1.0)
    assert RISK.register_issues(good(warning="m_new")) != []
    st = core.store()
    st.append("Risks", [{**{c: "" for c in core.TABS["Risks"]}, **good(id="RSK-t1", threshold=1000), "source": "premortem", "state": "live", "created": iso(NOW)}])
    for val, fires in ((500.0, True), (5000.0, False)):
        monkeypatch.setitem(STR.METRICS, "shorts_engaged_90d", lambda now=None, v=val: v)
        f = [x for x in RISK.register_watch(NOW, st) if x.get("sub") == "RSK-t1"]
        assert len(f) == 1 and f[0]["fires"] is fires


def test_at_most_one_risk_a_department_and_three_in_all(monkeypatch):      # CR-D12 R3
    st = core.store()
    reply(monkeypatch, good(risk="a", dept="D1"), good(risk="b", dept="D1"), good(risk="c", dept="D4"), good(risk="d", dept="D8"),
          good(risk="e", dept="D9"), good(risk="f", dept="D4", warning="register"), "x")
    out = RISK.premortem(NOW, st)
    assert out["added"] == 3 and out["dropped"] == 4
    assert {r["risk"] for r in live(st) if r["source"] == "premortem"} == {"a", "c", "d"}
    monkeypatch.setattr(RISK, "_event_this_month", lambda now, st: True)
    reply(monkeypatch, good(risk="a", dept="D1"))
    out = RISK.premortem(NOW + dt.timedelta(days=1), st)
    assert out["dropped"] == 1 and out["added"] == 0


def test_a_failed_premortem_call_is_said(monkeypatch):      # CR-D12 F1
    st = core.store()
    def boom(*a, **k): raise RuntimeError("down")
    monkeypatch.setattr(M, "ask", boom)
    out = RISK.premortem(NOW, st)
    assert out["ran"] is False and out["failed"] is True
    assert len([r for r in RISK._rows(st) if r["key"] == "premortem" and r["state"] == "watch"]) == 1
    assert core.S("PREMORTEM_MONTH") == ""


def test_an_unreadable_premortem_reply_is_said(monkeypatch):      # CR-D12 F2
    st = core.store(); mk = iso(NOW)[:7]
    monkeypatch.setattr(M, "ask", lambda *a, **k: [])
    out = RISK.premortem(NOW, st)
    assert out["unread"] is True and any(r["key"] == "premortem" and r["state"] == "watch" for r in RISK._rows(st)) and core.S("PREMORTEM_MONTH") == mk
    monkeypatch.setattr(RISK, "_event_this_month", lambda now, st: True)
    monkeypatch.setattr(M, "ask", lambda *a, **k: {"items": [good()]})
    out = RISK.premortem(NOW + dt.timedelta(days=1), st)
    assert out["unread"] is True and any(r["key"] == "premortem" for r in RISK._rows(st)) and core.S("PREMORTEM_MONTH") == mk
    reply(monkeypatch)
    out = RISK.premortem(NOW + dt.timedelta(days=20), st)
    assert out["ran"] is True and out["added"] == 0


def test_the_daily_learning_job_runs_the_premortem(monkeypatch):      # CR-D12 R7
    from whatifs import manage as MG
    seen = []
    monkeypatch.setattr(RISK, "premortem", lambda now=None, st=None: seen.append(M.JOB.get("name")))
    MG.learn()
    assert seen == ["learn"]


def test_the_register_retires_the_lowest_premortem_row_never_a_seed(monkeypatch):      # CR-D12 F4
    st = core.store(); RISK.ensure_register(st, NOW)
    st.append("Risks", [{**{c: "" for c in core.TABS["Risks"]}, **good(id="RSK-low", likelihood=1, damage=1, threshold=1000), "source": "premortem", "state": "live", "created": iso(NOW)}])
    monkeypatch.setitem(STR.METRICS, "shorts_engaged_90d", lambda now=None: 500.0)
    n, memos = RISK.run(NOW, st)
    for m in memos:
        if m["dedupe_key"] == "risk|register|RSK-low": MEM.write(m, st, NOW)
    assert any(m["dedupe_key"] == "risk|register|RSK-low" for m in MEM.find(st, type="problem_memo", from_dept="D1"))
    core.set_setting("REGISTER_MAX", str(len(RISK.REGISTER_SEED) + 1)); reply(monkeypatch, good(risk="the long videos lose their watch hours"))
    assert RISK.premortem(NOW, st)["added"] == 1
    state = {r["id"]: r["state"] for r in st.rows("Risks")}
    assert state["RSK-low"] == "retired" and all(state[s["id"]] == "live" for s in RISK.REGISTER_SEED) and sum(1 for v in state.values() if v == "live") == len(RISK.REGISTER_SEED) + 1
    assert not any(m["dedupe_key"] == "risk|register|RSK-low" for m in MEM.find(st, type="problem_memo", from_dept="D1"))


def test_the_two_built_events_allow_a_second_reading(monkeypatch):      # CR-D12 F5
    st = core.store(); mk_row = lambda ts: {**{c: "" for c in core.TABS["Breakout_Queue"]}, "ts": ts, "video_key": "v1", "status": "open"}
    st.append("Breakout_Queue", [mk_row(iso(NOW))]); assert RISK._event_this_month(NOW, st) is True
    st.replace("Breakout_Queue", [mk_row(iso(NOW - dt.timedelta(days=31)))])
    monkeypatch.setattr(STR, "risk_line", lambda now=None, st=None: ("worse", "the month reads worse")); assert RISK._event_this_month(NOW, st) is True
    monkeypatch.setattr(STR, "risk_line", lambda now=None, st=None: ("same", "no change")); assert RISK._event_this_month(NOW, st) is False


def test_the_premortem_costs_one_or_two_and_runs_in_fake_mode(monkeypatch):      # CR-D12 F6
    from whatifs import costguard as CG
    st = core.store(); mk = iso(NOW)[:7]
    assert RISK.readings_this_month(NOW) == 1
    core.set_setting("PREMORTEM_AGAIN_MONTH", mk); assert RISK.readings_this_month(NOW) == 2
    core.set_setting("PREMORTEM_AGAIN_MONTH", "")
    assert len([l for l in CG.lines("org") if l["key"] == "premortem"]) == 1
    assert M.ROUTES["premortem"] == ("opus", "judge") and "premortem" in CG.OVERHEAD and "premortem" in CG.UNCAPPED
    out = RISK.premortem(NOW, st); assert out["ran"] is True and out["added"] == 1      # M.ask is NOT patched: ROUTES, fakes.premortem and the door
    monkeypatch.setattr(core, "now_utc", lambda: NOW); core.set_setting("RING_FENCE_ON", "TRUE"); core.set_setting("BUDGET_MAINT_RESERVE_INR", "100"); cost(st, "strategy", 100)
    with pytest.raises(M.EnvelopeFull): M.ask("premortem", "s", "p", want_json=False, fake_key="premortem")
