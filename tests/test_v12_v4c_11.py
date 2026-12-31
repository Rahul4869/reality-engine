"""v12 V4c step 11 - the investment case, the decision rights, promise accuracy (owner's item 158 (1)-(4)): the size of a change is decided by code, never by the
ticket's own word; a medium change carries its case and starts only on a decision of C (DO or TEST FIRST); on its reading date the engine reads the number again and
undoes a missed promise; a department whose kept promises are under half may only test first. Switch: INVEST_CASE_ON. No clock: every time is an offset from NOW.
Tickets, decision memos and the problem memo are real memos written through memos.write; where a test needs a field the schema does not allow (the ticket's own
`size`) it wraps memos.get - said at the test."""
import datetime as dt
import json
import pytest
from whatifs import core, governor as G
from whatifs.core import iso
from whatifs.org import strategy as STR, execute as EX, memos as MEM, registry as REG, levers as LV
from whatifs.org.schemas import MemoError

NOW = dt.datetime(2026, 11, 18, 12, 0, tzinfo=dt.timezone.utc)      # a fixed past Wednesday
CASE = {"number": "shorts_engaged_90d", "by": "ten percent more Shorts views that count", "evidence": ["Decisions:DEC-x1"], "cost_inr": 250,
        "test": "one month with eight Shorts", "kill": "undo it when the number does not rise", "read_on": "2026-11-25"}

@pytest.fixture(autouse=True)
def _on(monkeypatch):
    for k in ("INVEST_CASE_ON", "ACT_OR_EXPLAIN_ON", "STRATEGY_ON", "ORG_ON", "PALACE_ON", "EXEC_ON"): core.set_setting(k, "TRUE")
    core.set_setting("ORG_SINCE", iso(NOW - dt.timedelta(days=30)))
    core.set_setting("SHORTS_PER_MONTH", "12")          # RUL-MU2r1 G3: the value these numbers (12 -> 14: 2000 -> 2100) were written for; core.py's default is 8 on this stack
    monkeypatch.setitem(STR.METRICS, "shorts_engaged_90d", lambda now=None: 100.0)
    monkeypatch.setattr(G, "month_fit", lambda nl, ns, extra_inr=0.0, now=None: {"need_inr": 1000.0 + 100.0 * nl + 50.0 * ns})

def drow(tab, **kw):
    r = {c: "" for c in core.TABS[tab]}; r.update(kw); return r

def ticket(cls="B", target="SHORTS_PER_MONTH", value=14, frm="D1", to="D1", case=None, subject=None, **k):
    m = {"type": "ticket", "from_dept": frm, "to_depts": [to], "subject": subject or f"Change {target} to {value} ({cls}, no {len(MEM.rows())})",
         "body": {"lever_class": cls, "target": target, "value": value, "acceptance_test": "the next review finds it so", "rollback": "put the earlier value back"},
         "done_when": "the change is verified by later evidence or rolled back"}
    if case is not None: m["body"]["case"] = case
    m.update(k); return MEM.write(m)

def decide(t, word, cite=(), why="the reason for this decision is written in full words here"):
    return MEM.write({"type": "decision_memo", "from_dept": "C", "to_depts": ["D1"], "subject": f"{word}: {t['subject']}"[:120],
                      "body": {"decision": f"{word}: {why}", "why": why, "memos_cited": [t["id"], *cite], "lever_class": "none", "tickets": [], "owner_approval": False},
                      "done_when": "every addressed department has loaded it"})

def wrap_get(monkeypatch, tid, **ch):
    """memos.get with `ch` merged into the ticket's memo: top-level keys, or body keys when the value is a dict under 'body'."""
    real = MEM.get
    def get(mid, st=None, rs=None):
        m = real(mid, st, rs)
        if m is None or mid != tid: return m
        m = dict(m); body = dict(m.get("body") or {}); body.update(ch.pop("body", {}) if False else ch.get("body", {})); m.update({k: v for k, v in ch.items() if k != "body"}); m["body"] = body; return m
    monkeypatch.setattr(MEM, "get", get)

def row_of(t, st=None): return EX._get(t["id"], st or core.store())

def test_every_ticket_of_today_still_validates():
    t = ticket(subject="a ticket with no case, as every ticket of today"); assert "case" not in t["body"]
    t2 = ticket(case=CASE, subject="a ticket with its case"); assert t2["body"]["case"] == CASE
    with pytest.raises(MemoError): ticket(case=dict(CASE, size="small"), subject="the case has no key outside its seven")
    with pytest.raises(MemoError): ticket(case=dict(CASE, evidence=["abc"] * 6), subject="the case holds at most five references")

def test_a_medium_change_without_its_case_is_refused():
    st = core.store(); t = ticket(cls="E", target="whatifs/hooks.py", value="one more hook line", to="D12")
    assert EX.apply(t, None, st, NOW) == "refused"
    note = row_of(t)["note"]; assert note.startswith("a medium change needs its case: number") and "kill" in note and "read_on" in note
    part = ticket(cls="E", target="whatifs/hooks.py", value="one more hook line", to="D12", case={"number": "shorts_engaged_90d", "by": "more views"}, subject="a part of a case")
    assert EX.apply(part, None, st, NOW) == "refused"; note = row_of(part)["note"]; assert note == "a medium change needs its case: evidence, cost_inr, test, kill, read_on"
    full = ticket(cls="E", target="whatifs/hooks.py", value="one more hook line", to="D12", case=CASE, subject="a whole case and no decision yet")
    assert EX.apply(full, None, st, NOW) == "queued" and row_of(full)["note"].startswith("a medium change starts only when a decision of C that says DO or TEST FIRST")

def test_a_small_lever_of_ones_own_needs_no_case():
    st = core.store(); t = ticket(cls="B", target="THINK_BOOST_VARIANTS", value=2)           # D1's own lever, one step, no cost
    assert EX.apply(t, None, st, NOW) == "applied" and EX.size_of(row_of(t)) == "SMALL"
    costly = ticket(cls="B", target="THINK_BOOST_VARIANTS", value=4, case=CASE, subject="the same lever with a cost line")
    EX.apply(costly, None, st, NOW); assert EX.size_of(row_of(costly)) == "MEDIUM"            # anything with a cost is medium
    other = ticket(cls="B", target="DOCTOR_SHARE_PCT", value=10, frm="D1", to="D4", subject="another department's lever")
    EX.apply(other, None, st, NOW); assert EX.size_of(row_of(other)) == "MEDIUM"

def test_a_protected_repair_is_never_gated_and_its_cost_is_logged(monkeypatch):
    st = core.store()
    pm = MEM.write({"type": "problem_memo", "from_dept": "D8", "to_depts": ["D1"], "subject": "joke density failed at the script gate", "body": {"what_failed": "a gap of 74 seconds", "where": "EP1 script gate", "attempt": 1},
                    "done_when": "the check passes for EP1", "evidence": [{"source": "Feature_Ledger row", "date": iso(NOW)[:10], "type": "own data"}]})
    t = ticket(cls="B", target="THINK_BOOST_VARIANTS", value=2, case=dict(CASE, cost_inr=40), links={"problem_memo": pm["id"]})      # a real problem memo, a real link (RUL-V4c2J ADDENDUM 4b)
    assert EX.apply(t, None, st, NOW) == "applied"                                              # no decision of C, a cost: still starts
    assert EX.size_of(row_of(t)) == "PROTECTED"
    logged = [r for r in st.rows("Lever_Changes") if r["ticket_id"] == t["id"] and r["action"] == "protected"]
    assert len(logged) == 1 and "Rs 40" in logged[0]["note"]
    assert not [r for r in st.rows("Decisions") if r["id"] == "PRM-" + t["id"]]                  # a protected repair makes no promise to judge

def test_the_size_is_not_the_tickets_word(monkeypatch):
    st = core.store(); t = ticket(cls="E", target="whatifs/hooks.py", value="one more hook line", to="D12")
    EX.apply(t, None, st, NOW); row = row_of(t)
    wrap_get(monkeypatch, t["id"], body={"size": "small"})                                        # the schema refuses a `size`, so the memo is wrapped
    assert EX.size_of(row) == "MEDIUM" and EX.size_of(dict(row, size="small")) == "MEDIUM"
    monkeypatch.undo()
    own = ticket(cls="B", target="THINK_BOOST_VARIANTS", value=2, subject="a small one"); EX.apply(own, None, st, NOW)
    assert EX.size_of(dict(row_of(own), size="large")) == "SMALL"                                  # his own word the other way round changes nothing either

def test_d11_prices_a_lever_that_moves_an_estimate():
    st = core.store(); cheap = ticket(case=dict(CASE, cost_inr=10), subject="two more Shorts, a cost of 10"); decide(cheap, "DO")      # 12 -> 14: 2000 -> 2100
    assert EX.apply(cheap, None, st, NOW) == "refused"
    note = row_of(cheap)["note"]; assert "Rs 2,000" in note and "Rs 2,100" in note and "Rs 100" in note and "cost of Rs 10:" in note
    paid = ticket(case=dict(CASE, cost_inr=100), subject="two more Shorts, a cost of 100"); decide(paid, "DO")
    assert EX.apply(paid, None, st, NOW) == "applied"

def test_a_missed_promise_is_undone_on_its_date(monkeypatch):
    st = core.store(); t = ticket(case=CASE); decide(t, "DO")
    assert EX.apply(t, None, st, NOW) == "applied" and str(core.settings(refresh=True)["SHORTS_PER_MONTH"]) == "14"
    pr = next(r for r in st.rows("Decisions") if r["id"] == "PRM-" + t["id"])
    assert pr["rule"] == "PROMISE" and pr["state"] == "open" and json.loads(pr["effect_before"]) == 100.0 and json.loads(pr["numbers"])["dept"] == "D1"
    monkeypatch.setitem(STR.METRICS, "shorts_engaged_90d", lambda now=None: 90.0)
    EX.reconcile(st, NOW + dt.timedelta(days=1)); assert row_of(t)["state"] == "applied"           # not its date yet: nothing is read
    assert next(r for r in st.rows("Decisions") if r["id"] == pr["id"])["state"] == "open"
    rep = EX.reconcile(st, dt.datetime(2026, 11, 26, 12, 0, tzinfo=dt.timezone.utc))                 # past 2026-11-25
    assert rep["moved"][t["id"]] == "applied -> rolled_back" and str(core.settings(refresh=True)["SHORTS_PER_MONTH"]) == "12"
    pr = next(r for r in st.rows("Decisions") if r["id"] == pr["id"]); assert pr["state"] == "missed" and json.loads(pr["effect_after"]) == 90.0
    t2 = ticket(case=CASE, subject="the same move again, this time it works"); decide(t2, "DO")
    monkeypatch.setitem(STR.METRICS, "shorts_engaged_90d", lambda now=None: 100.0); assert EX.apply(t2, None, st, NOW) == "applied"
    monkeypatch.setitem(STR.METRICS, "shorts_engaged_90d", lambda now=None: 120.0); EX.reconcile(st, dt.datetime(2026, 11, 26, 12, 0, tzinfo=dt.timezone.utc))
    assert next(r for r in st.rows("Decisions") if r["id"] == "PRM-" + t2["id"])["state"] == "kept"

def test_a_department_under_half_must_test_first(monkeypatch):
    st = core.store()
    for i, s in enumerate(("kept", "missed", "missed", "missed")):
        st.append("Decisions", [drow("Decisions", id=f"PRM-p{i}", ts=iso(NOW - dt.timedelta(days=20 - i)), scored=iso(NOW - dt.timedelta(days=10 - i)), rule="PROMISE", key="shorts_engaged_90d",
                                     numbers=json.dumps({"dept": "D1"}), state=s)])
    assert STR.promise("D1", NOW, st) == 25.0
    t = ticket(case=CASE); decide(t, "DO")
    assert EX.apply(t, None, st, NOW) == "refused"; note = row_of(t)["note"]; assert note.startswith("D1 kept 25% of its newest read promises, under 50%") and "TEST FIRST" in note
    b = ticket(case=CASE, subject="a setting that tests first"); decide(b, "TEST FIRST")
    assert EX.apply(b, None, st, NOW) == "refused" and row_of(b)["note"].startswith("TEST FIRST is a test")         # the promise gate lets it by; a setting is no experiment
    def boom(t, row, st, now): raise EX.Refused("the arm is not planned in this test")
    monkeypatch.setitem(EX._CLASS, "C", (boom,) + EX._CLASS["C"][1:])
    c = ticket(cls="C", target="a_style_trial", value="x", case=CASE, subject="an experiment that tests first"); decide(c, "TEST FIRST")
    assert EX.apply(c, None, st, NOW) == "refused" and row_of(c)["note"] == "the arm is not planned in this test"      # it reached the class's own plan: the gate let it by

def test_promise_is_kept_over_kept_and_missed_of_the_newest_ten():
    st = core.store()
    def pr(i, d, s, at): st.append("Decisions", [drow("Decisions", id=f"PRM-{d}{i}", ts=iso(NOW), scored=iso(NOW + dt.timedelta(days=at)), rule="PROMISE", key="shorts_engaged_90d", numbers=json.dumps({"dept": d}), state=s)])
    for i in range(2): pr(i, "D2", "kept", i)                                                      # the two oldest are not counted
    for i in range(10): pr(10 + i, "D2", "kept" if i < 7 else "missed", 10 + i)
    for i in range(3): pr(i, "D3", "kept", i); pr(20 + i, "D3", "open", 30 + i)                      # 3 read: under 4, and an open one is no reading
    assert STR.promise("D2", NOW, st) == 70.0 and STR.promise("D3", NOW, st) is None and STR.promise("D5", NOW, st) is None
    assert LV.LEVERS["PROMISE_MIN_PCT"]["owner"] == "down" and REG.may_change("C", "PROMISE_MIN_PCT") and not REG.may_change("D1", "PROMISE_MIN_PCT")

def test_step_10_reads_step_11s_size_and_case(monkeypatch):
    st = core.store(); t = ticket(cls="E", target="whatifs/hooks.py", value="one more hook line", to="D12")
    st.append("Tickets", [drow("Tickets", id=t["id"], created=iso(NOW - dt.timedelta(days=1)), updated=iso(NOW - dt.timedelta(days=1)), dept="D12", from_dept="D1",
                               target="whatifs/hooks.py", lever_class="E", state="applied")])
    ch = STR.changes(NOW, st)
    assert len(ch) == 1 and ch[0]["size"] == "MEDIUM" and ch[0]["est_inr"] is None
    p = [x for x in STR.live_issues(st, NOW)[0] if x.startswith("a change without a cost line")]; assert len(p) == 1 and t["id"] in p[0]
    wrap_get(monkeypatch, t["id"], body={"case": {"cost_inr": 300}})
    ch = STR.changes(NOW, st); assert ch[0]["est_inr"] == 300.0 and ch[0]["size"] == "MEDIUM"
    assert not [x for x in STR.live_issues(st, NOW)[0] if x.startswith("a change without a cost line")]

def test_a_later_verdict_explains_its_finding_and_the_ticket_does_not_start():
    st = core.store()
    st.append("Decisions", [drow("Decisions", id="WF1", ts=iso(NOW - dt.timedelta(days=8)), rule="WATCH", key="repetition", new="WF1", why="a finding", state="watch")])
    t = ticket(case=CASE); why = "wait for the next five videos before any change is made to this"
    decide(t, "LATER", cite=("WF1",), why=why)
    f = next(f for f in STR.findings(NOW, st) if f["id"] == "WF1"); assert f["reason"] == why and not f["action"]
    assert not [p for p in STR.live_issues(st, NOW)[0] if p.startswith("act or explain") and "WF1" in p]
    assert EX.apply(t, None, st, NOW) == "refused" and "the decision says LATER" in row_of(t)["note"]

def test_the_engines_own_ticket_needs_no_case_and_a_department_naming_its_row_does():
    st = core.store(); core.set_setting("SHORT_SHARE_S2", "40")
    m = MEM.write(STR._ticket("SHORT_SHARE_S2", 20, 40, "DEC-r1", "strategy|DEC-r1", NOW))
    st.append("Decisions", [drow("Decisions", id="DEC-r1", ts=iso(NOW), rule="SHORT_ARMS", key="SHORT_SHARE_S2", old="40", new="20", ticket=m["id"], state="decided")])
    assert EX.size_of(dict(id=m["id"], lever_class="B", target="SHORT_SHARE_S2", new="20", old="40", dept="D14", from_dept="D1", decision_ref="DEC-r1"), st) == "SMALL"
    assert EX.apply(m, None, st, NOW) == "applied"
    f = MEM.write(STR._ticket("SHORT_SHARE_S2", 20, 40, "DEC-r1", "forged|DEC-r1", NOW, words="a department's request naming the engine's row"))
    assert EX.apply(f, None, st, NOW) == "refused" and row_of(f)["note"].startswith("a medium change needs its case: number")

def test_the_weekly_line_counts_no_promise_as_a_decision(monkeypatch):
    st = core.store(); core.set_setting("STRATEGY_WEEKLY_AT", "")
    monkeypatch.setattr(G, "month_fit", lambda nl, ns, extra_inr=0.0, now=None: {"need_inr": 0.0, "fits": True, "free_inr": 0.0, "room_inr": 0.0})
    st.append("Decisions", [drow("Decisions", id="DEC-w1", ts=iso(NOW - dt.timedelta(days=1)), rule="SHORT_ARMS", key="SHORT_SHARE_S2", old="40", new="20", state="decided"),
                            drow("Decisions", id="PRM-w1", ts=iso(NOW - dt.timedelta(days=1)), rule="PROMISE", key="shorts_engaged_90d", numbers=json.dumps({"dept": "D1"}), state="open")])
    assert "1 decision(s) this week: 0 took effect, 1 not seen yet, 0 taken back." in STR.weekly(NOW, st)

def test_the_weekly_line_counts_no_saving_row_as_a_decision(monkeypatch):      # CR-U2REH F2: a SAVING row is Finance's ledger of a department's ladder ticket (execute._route_saving), not a move of Strategy
    st = core.store(); core.set_setting("STRATEGY_WEEKLY_AT", "")
    monkeypatch.setattr(G, "month_fit", lambda nl, ns, extra_inr=0.0, now=None: {"need_inr": 0.0, "fits": True, "free_inr": 0.0, "room_inr": 0.0})
    st.append("Decisions", [drow("Decisions", id="DEC-w1", ts=iso(NOW - dt.timedelta(days=1)), rule="SHORT_ARMS", key="SHORT_SHARE_S2", old="40", new="20", state="decided"),
                            drow("Decisions", id="SAV-w1", ts=iso(NOW - dt.timedelta(days=1)), rule="SAVING", key="writer", old="claude-" + "opus", new="claude-" + "sonnet", numbers=json.dumps({"source": "finance"}), state="verified")])
    assert "1 decision(s) this week: 0 took effect, 1 not seen yet, 0 taken back." in STR.weekly(NOW, st)

def test_an_undecided_ticket_of_a_department_under_half_waits_for_c():      # CODEREVIEW_V4c2b_1 CR1 (RUL-V4c2J R4: no decision of C yet = wait, never refused)
    st = core.store()
    for i, s in enumerate(("kept", "missed", "missed", "missed")):
        st.append("Decisions", [drow("Decisions", id=f"PRM-q{i}", ts=iso(NOW - dt.timedelta(days=20 - i)), scored=iso(NOW - dt.timedelta(days=10 - i)), rule="PROMISE", key="shorts_engaged_90d",
                                     numbers=json.dumps({"dept": "D1"}), state=s)])
    t = ticket(case=CASE, subject="a department under half, no decision of C yet")
    assert EX.apply(t, None, st, NOW) == "queued" and row_of(t)["note"].startswith("a medium change starts only when a decision of C")
    decide(t, "DO"); assert EX.apply(t, None, st, NOW) == "refused" and row_of(t)["note"].startswith("D1 kept 25% of its newest read promises")

def test_a_waiting_medium_change_starts_once_c_says_do():      # CODEREVIEW_V4c2b_1 T2 (reader TG 2)
    st = core.store(); t = ticket(case=CASE, subject="waits for C, then C says DO")
    assert EX.apply(t, None, st, NOW) == "queued"
    decide(t, "DO"); assert EX.apply(t, None, st, NOW) == "applied" and str(core.settings(refresh=True)["SHORTS_PER_MONTH"]) == "14"

def test_a_verified_change_is_still_read_and_undone_on_its_date(monkeypatch):      # CODEREVIEW_V4c2b_1 T1 (reader TG 1)
    st = core.store(); t = ticket(case=CASE, subject="verified before its reading date"); decide(t, "DO")
    assert EX.apply(t, None, st, NOW) == "applied"
    EX._save(st, row_of(t), NOW, state="verified")
    monkeypatch.setitem(STR.METRICS, "shorts_engaged_90d", lambda now=None: 90.0)
    rep = EX.reconcile(st, dt.datetime(2026, 11, 26, 12, 0, tzinfo=dt.timezone.utc))
    assert rep["moved"][t["id"]] == "verified -> rolled_back" and next(r for r in st.rows("Decisions") if r["id"] == "PRM-" + t["id"])["state"] == "missed"
    assert str(core.settings(refresh=True)["SHORTS_PER_MONTH"]) == "12"

def test_an_alarm_the_watch_and_a_restored_core_check_are_protected():      # CODEREVIEW_V4c2b_1 T3 (reader TG 3)
    from whatifs import enforce as ENF
    st = core.store()
    alarm = ticket(cls="B", target="DOCTOR_SHARE_PCT", value=50, frm="D8", to="D4", urgency="P0", case=dict(CASE, cost_inr=40), subject="an alarm of Quality (D8) on D4's lever, with a cost")
    assert EX.apply(alarm, None, st, NOW) == "applied" and EX.size_of(row_of(alarm), st) == "PROTECTED", row_of(alarm)["note"]
    st.append("Decisions", [drow("Decisions", id="WR1", ts=iso(NOW), rule="WATCH", key="repetition", state="watch")])
    o = ticket(cls="B", target="DOCTOR_SHARE_PCT", value=10, frm="D1", to="D4", subject="another department's lever, no case"); EX.apply(o, None, st, NOW)
    assert EX.size_of(dict(row_of(o), decision_ref="WR1"), st) == "PROTECTED" and EX.size_of(row_of(o), st) == "MEDIUM"
    core_check = sorted(ENF.core_checks())[0]
    assert EX.size_of(dict(row_of(o), target="CONTRACT_OFF", old="x_check," + core_check, new="x_check"), st) == "PROTECTED"
    assert EX.size_of(dict(row_of(o), target="CONTRACT_OFF", old="x_check", new="x_check," + core_check), st) != "PROTECTED"

def test_a_case_names_a_readable_number_and_a_date():      # CODEREVIEW_V4c2b_1 T4 (reader TG 5)
    st = core.store()
    a = ticket(cls="E", target="whatifs/hooks.py", value="one more hook line", to="D12", case=dict(CASE, number="views"), subject="a number no code reads")
    assert EX.apply(a, None, st, NOW) == "refused" and row_of(a)["note"].startswith("a medium change needs its case: number (a key of strategy.METRICS")
    b = ticket(cls="E", target="whatifs/hooks.py", value="one more hook line", to="D12", case=dict(CASE, read_on="next week"), subject="a reading date that is no date")
    assert EX.apply(b, None, st, NOW) == "refused" and "read_on (a date)" in row_of(b)["note"]

def test_a_do_decision_of_c_is_the_action_of_the_finding_it_cites():      # CODEREVIEW_V4c2b_1 T5 (reader TG 6)
    st = core.store()
    st.append("Decisions", [drow("Decisions", id="WF2", ts=iso(NOW - dt.timedelta(days=8)), rule="WATCH", key="repetition", new="WF2", why="a finding", state="watch")])
    t = ticket(case=CASE, subject="the ticket of a DO decision"); d = decide(t, "DO", cite=("WF2",))
    f = next(f for f in STR.findings(NOW, st) if f["id"] == "WF2"); assert f["action"] == d["id"] and not f["reason"]
    assert not [p for p in STR.live_issues(st, NOW)[0] if p.startswith("act or explain") and "WF2" in p]

def test_a_price_d11_cannot_read_refuses_the_change(monkeypatch):      # CODEREVIEW_V4c2b_1 CR3 (reader SF 1)
    st = core.store(); t = ticket(case=CASE, subject="the governor cannot price it"); decide(t, "DO")
    def boom(*a, **k): raise RuntimeError("no month figure")
    monkeypatch.setattr(G, "month_fit", boom)
    assert EX.apply(t, None, st, NOW) == "refused" and "D11 could not price" in row_of(t)["note"]

def test_a_promise_that_cannot_be_written_is_said_on_the_ticket(monkeypatch):      # CODEREVIEW_V4c2b_1 CR4 (reader SF 3)
    st = core.store(); t = ticket(case=CASE, subject="the promise row cannot be written"); decide(t, "DO")
    real = st.append
    def append(tab, rows, *a, **k):
        if tab == "Decisions" and any(str(r.get("id") or "").startswith("PRM-") for r in rows): raise RuntimeError("the sheet refused the row")
        return real(tab, rows, *a, **k)
    monkeypatch.setattr(st, "append", append)
    assert EX.apply(t, None, st, NOW) == "applied" and "its promise was NOT written" in row_of(t, st)["note"]

def test_a_change_above_its_departments_cap_passes_the_gate_and_then_asks_him():      # RUL-V4c2K R2 (CODEREVIEW_V4c2b_1 NEEDS RULING 2)
    st = core.store(); core.set_setting("BOARD_MIN_EVIDENCE", "5"); assert REG.DEPTS["D3"]["cap_inr"] == 120
    part = ticket(cls="B", target="BOARD_MIN_EVIDENCE", value=6, frm="D3", to="D3", case={"cost_inr": 500}, subject="a cost above the cap of D3 and nothing else")
    assert EX.apply(part, None, st, NOW) == "refused" and row_of(part)["note"].startswith("a change above its department's cap needs its whole case: number")
    t = ticket(cls="B", target="BOARD_MIN_EVIDENCE", value=6, frm="D3", to="D3", case=dict(CASE, cost_inr=500), subject="a whole case above the cap of D3, no decision of C yet")
    assert EX.apply(t, None, st, NOW) == "queued" and EX.size_of(row_of(t), st) == "LARGE"
    decide(t, "DO"); assert EX.apply(t, None, st, NOW) == "awaiting_owner" and "a cost of Rs 500, above the cap of Rs 120 of D3" in row_of(t)["note"]
    assert str(core.settings(refresh=True)["BOARD_MIN_EVIDENCE"]) == "5"                         # nothing changes before his tap
    assert EX._on_answer(None, "APPROVE " + t["id"]).startswith("approved and changed") and row_of(t)["state"] == "applied"      # his tap starts it
    assert row_of(t)["state"] == "applied" and next(r for r in st.rows("Decisions") if r["id"] == "PRM-" + t["id"])["state"] == "open"

def test_c_saying_do_not_is_c_saying_no():      # RUL-V4c2K R3 (CODEREVIEW_V4c2b_1 NEEDS RULING 3)
    for d in ("DO NOT raise it", "Don't raise it", "Don\u2019t raise it", "DONT raise it", "do nothing about it", "DO NOT"):
        assert STR.verdict({"decision": d}) == "NO", d
    assert STR.verdict({"decision": "DO: raise it"}) == "DO" and STR.verdict({"decision": "DONE"}) == "" and STR.verdict({"decision": "DOUBLE it"}) == ""
    st = core.store(); t = ticket(case=CASE, subject="C says do not"); decide(t, "DO NOT")
    assert EX.apply(t, None, st, NOW) == "refused" and row_of(t)["note"].endswith("(the decision says NO)")
    assert str(core.settings(refresh=True)["SHORTS_PER_MONTH"]) == "12"

def test_a_refused_or_failed_ticket_is_no_action_on_its_finding():      # RUL-V4c2K R4 (CODEREVIEW_V4c2b_1 NEEDS RULING 4; item 151 (6))
    st = core.store()
    st.append("Tickets", [drow("Tickets", id="TK-n1", decision_ref="W9", state="refused"), drow("Tickets", id="TK-n2", decision_ref="W9", state="failed")])
    assert STR._closure("W9", st) == ("", "")
    st.append("Tickets", [drow("Tickets", id="TK-n3", decision_ref="W9", state="queued"), drow("Tickets", id="TK-n4", decision_ref="W8", state="rolled_back")])
    assert STR._closure("W9", st) == ("TK-n3", "") and STR._closure("W8", st) == ("TK-n4", "")

def test_class_a_to_ones_own_department_is_medium():      # RUL-V4c2K R5 (CODEREVIEW_V4c2b_1 NEEDS RULING 5): K1 is the SMALL line; class A is never SMALL
    st = core.store(); t = ticket(cls="B", target="THINK_BOOST_VARIANTS", value=2, subject="the memo the rows below are read with")
    own = dict(id=t["id"], lever_class="A", target="a knowledge item of its own", new="x", old="", dept="D1", from_dept="D1", decision_ref="")
    assert EX.size_of(own, st) == "MEDIUM" and EX.size_of(dict(own, dept="D6"), st) == "MEDIUM"
    assert EX.size_of(dict(own, lever_class="B", target="THINK_BOOST_VARIANTS", new="2"), st) == "SMALL"      # the same sender's own class B lever, one step, no cost

def test_an_alarm_is_raised_by_quality_the_platform_or_reliability_never_by_the_senders_own_word():      # RUL-V4c2K R6 (CODEREVIEW_V4c2b_1 NEEDS RULING 6)
    st = core.store(); assert EX.ALARM_FROM == ("D8", "D9", "D12")
    own = ticket(cls="B", target="DOCTOR_SHARE_PCT", value=50, frm="D4", to="D4", urgency="P0", case=dict(CASE, cost_inr=40), subject="D4 calls its own change an alarm")
    assert EX.apply(own, None, st, NOW) == "queued" and EX.size_of(row_of(own), st) == "MEDIUM"
    for d in EX.ALARM_FROM: assert EX.size_of(dict(row_of(own), from_dept=d), st) == "PROTECTED", d
