"""v12 V4c step 10 - act or explain, the scorecard, the company line (owner's item 151 (6), (7)): a finding older than its cycle with neither an action nor a
written reason of 20 characters fails the daily check; every change carries its cost; the company line says unknown, never 0. Switch: ACT_OR_EXPLAIN_ON.
No clock: every time is an offset from NOW."""
import datetime as dt
import pytest
from whatifs import core
from whatifs.core import iso
from whatifs.org import strategy as STR, execute as EX, memos as MEM, registry as REG

NOW = dt.datetime(2026, 11, 18, 12, 0, tzinfo=dt.timezone.utc)      # a fixed past Wednesday

@pytest.fixture(autouse=True)
def _on():
    for k in ("ACT_OR_EXPLAIN_ON", "STRATEGY_ON", "ORG_ON", "PALACE_ON", "EXEC_ON"): core.set_setting(k, "TRUE")
    core.set_setting("ORG_SINCE", iso(NOW - dt.timedelta(days=30)))

def drow(tab, **kw):
    r = {c: "" for c in core.TABS[tab]}; r.update(kw); return r

def watch(st, fid, key="repetition", age_d=8, state="watch", why="a finding", ticket=""):
    st.append("Decisions", [drow("Decisions", id=fid, ts=iso(NOW - dt.timedelta(days=age_d)), rule="WATCH", key=key, new=fid, why=why, state=state, ticket=ticket)])

def ticket(st, tid, state="verified", ref="", age_d=1, target="SHORTS_PER_MONTH", old="20", new="24", dept="D1"):
    st.append("Tickets", [drow("Tickets", id=tid, created=iso(NOW - dt.timedelta(days=age_d)), updated=iso(NOW - dt.timedelta(days=age_d)), dept=dept, from_dept="C",
                               target=target, old=old, new=new, state=state, decision_ref=ref)])

LATER = []      # NEEDS RULING F3: memos.write refuses these memos (a cited id under 3 characters; a why of 20 raw but under 20 stripped characters), so they are planted through MEM.find

@pytest.fixture(autouse=True)
def _later(monkeypatch):
    LATER.clear(); real = MEM.find
    def find(st=None, rs=None, live=True, **match):
        return real(st, rs, live, **match) + [m for m in LATER if all(m.get(k) == v for k, v in match.items())]
    monkeypatch.setattr(MEM, "find", find)

def defer(st, fid, why):
    LATER.append({"id": "DM-" + fid, "type": "decision_memo", "from_dept": "C", "to_depts": ["D1"], "subject": f"Later: {fid}", "status": "open",
                  "body": {"decision": "LATER: no change is made for this finding now", "why": why, "memos_cited": [fid], "lever_class": "none",
                           "tickets": [], "owner_approval": False}})

def issues(st):
    return [p for p in STR.live_issues(st, NOW)[0] if p.startswith("act or explain")]

def test_the_finding_sources_are_closed_data():
    assert STR.FINDING_SOURCES == {"watch": 7, "auditor": 7, "memo": None, "desk": 7, "exam": 30, "screen": 30}

def test_a_finding_with_neither_action_nor_reason_fails_its_check():
    st = core.store(); watch(st, "W1")                                                       # a watch row 8 days old, its cycle is 7
    p = issues(st); assert len(p) == 1 and "W1" in p[0] and "1 finding(s)" in p[0]
    ticket(st, "T1", ref="W1")                                                                # a ticket that cites it: acted
    assert issues(st) == []
    watch(st, "W2"); defer(st, "W2", "wait for the next five videos before any change")      # a deferral of 25+ characters: explained
    assert issues(st) == []
    watch(st, "W3"); defer(st, "W3", "not now ok" + " " * 15)      # LAST CLAUSE: 10 characters
    p = issues(st); assert len(p) == 1 and "W3" in p[0] and "W1" not in p[0] and "W2" not in p[0]
    core.set_setting("ACT_OR_EXPLAIN_ON", "FALSE"); assert issues(st) == []                  # the switch

def test_a_finding_whose_only_ticket_is_dry_still_gives_act_or_explain():      # RULING_B10D A8 (A-TG 1): a dry run wrote the change down and started nothing
    st = core.store(); watch(st, "W1"); ticket(st, "T1", state="dry", ref="W1")
    p = issues(st); assert len(p) == 1 and "W1" in p[0], p
    ticket(st, "T2", state="queued", ref="W1")                                                 # a real ticket after the dry one closes it
    assert issues(st) == [], issues(st)

def test_a_finding_not_yet_past_its_cycle_is_no_issue():
    st = core.store(); watch(st, "W1", age_d=3)
    assert issues(st) == [] and [f["id"] for f in STR.findings(NOW, st)] == ["W1"]

def test_a_cleared_watch_row_is_closed():
    st = core.store(); watch(st, "W1", key="repetition", age_d=8)
    assert len(issues(st)) == 1
    watch(st, "J1", key="repetition", age_d=2, state="judged", why="repetition cleared: the watch no longer fires")
    assert issues(st) == [] and STR.findings(NOW, st) == []
    watch(st, "W9", key="upload_mix", age_d=8); watch(st, "J0", key="upload_mix", age_d=12, state="judged", why="upload_mix cleared: old")      # a clearing OLDER than the finding closes nothing
    assert [f["id"] for f in STR.findings(NOW, st)] == ["W9"]

def test_a_change_without_a_cost_line_is_an_issue(monkeypatch):
    st = core.store(); ticket(st, "T1", state="applied"); monkeypatch.delattr(EX, "size_of", raising=False)      # step 11 typed size_of: this first assert is the world before it
    assert not [p for p in STR.live_issues(st, NOW)[0] if "cost line" in p]                  # before step 11 no change is sized
    monkeypatch.setattr(EX, "size_of", lambda t, st=None: "MEDIUM", raising=False)
    p = [p for p in STR.live_issues(st, NOW)[0] if "a change without a cost line" in p]; assert len(p) == 1 and "T1" in p[0]
    monkeypatch.setattr(MEM, "get", lambda tid, st=None: {"body": {"case": {"cost_inr": 40}}})
    assert not [p for p in STR.live_issues(st, NOW)[0] if "cost line" in p]
    ch = STR.changes(NOW, st); assert len(ch) == 1 and ch[0]["est_inr"] == 40.0 and ch[0]["before"] == "20" and ch[0]["after"] == "24" and ch[0]["number"] == "T1"
    monkeypatch.setattr(EX, "size_of", lambda t, st=None: "SMALL")
    monkeypatch.setattr(MEM, "get", lambda tid, st=None: None)
    assert not [p for p in STR.live_issues(st, NOW)[0] if "cost line" in p]

def test_changes_carry_their_measured_cost():
    st = core.store(); ticket(st, "T1", state="verified"); ticket(st, "T2", state="queued"); ticket(st, "T3", state="verified", age_d=40)
    st.append("Cost_Log", [drow("Cost_Log", ts=iso(NOW), episode_id="T1", item="x", inr=3.5, measured_inr=3.5)])
    ch = STR.changes(NOW, st); assert [c["number"] for c in ch] == ["T1"] and ch[0]["measured_inr"] == 3.5 and ch[0]["dept"] == "D1" and ch[0]["est_inr"] is None

def test_every_source_makes_findings():
    st = core.store()
    st.append("Owner_Desk", [drow("Owner_Desk", n="7", ts=iso(NOW - dt.timedelta(days=2)), verdict="TAKEN")])
    st.append("Exams", [drow("Exams", id="X1", card="c1", score_code_pct=50, ts=iso(NOW - dt.timedelta(days=2)))])
    st.append("Core_Screens", [drow("Core_Screens", item="i1", hash="h1", verdict="refused", ts=iso(NOW - dt.timedelta(days=2)))])
    fs = {f["id"]: f for f in STR.findings(NOW, st)}
    assert set(fs) == {"DESK-7", "X1", "SCREEN-h1"} and [fs[k]["source"] for k in ("DESK-7", "X1", "SCREEN-h1")] == ["desk", "exam", "screen"]
    assert fs["X1"]["due"] == iso(NOW - dt.timedelta(days=2) + dt.timedelta(days=30)) and fs["DESK-7"]["due"] == iso(NOW - dt.timedelta(days=2) + dt.timedelta(days=7))

def test_the_scorecard_counts_from_planted_rows():
    st = core.store()
    watch(st, "WA", age_d=10); ticket(st, "T1", ref="WA")                                    # acted
    watch(st, "WE", age_d=10); defer(st, "WE", "the sample is too small to move anything yet")      # explained
    watch(st, "WL", age_d=9)                                                                  # late
    watch(st, "WN", age_d=2)                                                                  # open, not yet due
    ticket(st, "T2", state="verified"); ticket(st, "T3", state="rolled_back")
    sc = STR.scorecard(NOW, st)
    assert (sc["findings"], sc["acted"], sc["explained"], sc["late"]) == (4, 1, 1, 1)
    assert (sc["changes_kept"], sc["changes_undone"]) == (2, 1) and sc["promise_accuracy"] == {d: None for d in REG.DEPTS} and sc["month"] == "2026-11"

def test_the_company_line_says_unknown_never_zero():
    st = core.store(); line = STR.company_line(NOW)
    assert "last month's revenue unknown" in line and "profit unknown" in line and "revenue per video unknown" in line and "cost per 1,000 engaged views unknown" in line
    assert "revenue Rs 0" not in line and "profit Rs" not in line and line.endswith("The aim is recorded; nothing here is a promise.")
    assert "Road to the Partner Programme: subscribers unknown of" in line
    st.append("Revenue_Log", [drow("Revenue_Log", month="2026-10", inr_received="5,000")])
    assert "last month's revenue Rs 5,000" in STR.company_line(NOW) and "profit unknown (revenue is last month's" in STR.company_line(NOW) and "profit Rs" not in STR.company_line(NOW)
    assert "(this month's spend over the last 90 days' engaged Shorts views)" in STR.company_line(NOW) and "(last month's revenue over the last 28 days' uploads)" in STR.company_line(NOW)

def test_the_verdict_word_is_parsed_once():
    assert [STR.verdict({"decision": d}) for d in ("TEST FIRST: one week on 10% of uploads", "LATER, after five more videos", "no - the sample is small",
            "DO: raise it", "NOTED, nothing changes", "DONE already", "Testing first")] == ["TEST FIRST", "LATER", "NO", "DO", "", "", ""]

def test_act_or_explain_alone_does_not_run_the_round(monkeypatch):
    from whatifs import cli
    ran = []; monkeypatch.setattr(cli, "strategy_round", lambda: ran.append(1))
    monkeypatch.setattr(STR, "live_issues", lambda *a, **k: (["act or explain: 1 finding(s) past their cycle with neither an action nor a reason of 20 characters: W1",
                                                             "a change without a cost line: 1 medium change(s) of the month have no estimated cost: T1"], {}, ""))
    cli.strategy_catch_up(); assert ran == []
    monkeypatch.setattr(STR, "live_issues", lambda *a, **k: (["Strategy's review is missing (limit 36 h)"], {}, ""))
    cli.strategy_catch_up(); assert ran == [1]

def test_a_taken_desk_row_without_ticket_or_memo_is_late():
    st = core.store(); st.append("Owner_Desk", [drow("Owner_Desk", n="7", ts=iso(NOW - dt.timedelta(days=8)), verdict="TAKEN")])
    p = issues(st); assert len(p) == 1 and "DESK-7" in p[0]
    st.update("Owner_Desk", "n", "7", {"ticket": "T9"}); assert issues(st) == []

def test_a_memo_for_a_pending_department_is_no_finding_yet(monkeypatch):
    from whatifs.org import registry as REG
    st = core.store(); old = iso(NOW - dt.timedelta(days=9)); due = iso(NOW - dt.timedelta(days=2))
    # RUL-MU2r1 G4: no typed claim about what the registry holds today. strategy.py counts a memo only for C ("C" not in REG.PENDING), so the test puts C into PENDING itself
    # (a ruling's "D0" would never be counted either way) and then takes it out: the same two asserts as typed.
    was = dict(REG.PENDING); monkeypatch.setattr(REG, "PENDING", {**was, "C": "B6"})
    monkeypatch.setattr(MEM, "rows", lambda st=None: [{"id": "AM-1", "type": "assessment_memo", "to_depts": ["C"], "status": "open", "created": old, "sla_due": due}])
    assert STR.findings(NOW, st) == []                                   # C is PENDING (set above)
    monkeypatch.setattr(REG, "PENDING", {k: v for k, v in was.items() if k != "C"})
    assert [f["id"] for f in STR.findings(NOW, st)] == ["AM-1"] and len(issues(st)) == 1

def test_a_finding_is_closed_only_by_a_row_that_names_it_whole():      # CODEREVIEW_V4c2b_1 CR5 (readers TG 7, SF 6)
    st = core.store(); st.append("Owner_Desk", [drow("Owner_Desk", n="7", ts=iso(NOW - dt.timedelta(days=8)), verdict="TAKEN")])
    st.append("Decisions", [drow("Decisions", id="DEC-a", ts=iso(NOW), rule="SLOTS", key="PUBLISH_DAYS", why="answers DESK-71", state="decided")])
    p = issues(st); assert len(p) == 1 and "DESK-7" in p[0]
    st.append("Decisions", [drow("Decisions", id="DEC-b", ts=iso(NOW), rule="SLOTS", key="PUBLISH_DAYS", why="answers DESK-7 in full", state="decided")])
    assert issues(st) == []

def test_changes_size_each_change_from_the_store_it_was_given(monkeypatch):      # CODEREVIEW_V4c2b_1 CR6 (readers SF 10, TG 17)
    st = core.store(); ticket(st, "T1", state="applied")
    monkeypatch.setattr(EX, "size_of", lambda t, st=None: "MEDIUM" if st is not None else "SMALL")
    assert [c["size"] for c in STR.changes(NOW, st)] == ["MEDIUM"]

def test_the_company_line_reads_only_last_months_filled_revenue():      # CODEREVIEW_V4c2b_1 T6 (reader TG 8)
    st = core.store(); st.append("Revenue_Log", [drow("Revenue_Log", month="2026-11", inr_received="9,999"), drow("Revenue_Log", month="2026-10", inr_received="")])
    line = STR.company_line(NOW); assert "last month's revenue unknown" in line and "last month's revenue Rs" not in line and "9,999" not in line

def test_only_a_cards_newest_exam_counts_and_a_pass_is_no_finding():      # CODEREVIEW_V4c2b_1 T7 (reader TG 9)
    st = core.store()
    st.append("Exams", [drow("Exams", id="X1", card="c1", score_code_pct=50, ts=iso(NOW - dt.timedelta(days=40))), drow("Exams", id="X2", card="c1", score_code_pct=100, ts=iso(NOW - dt.timedelta(days=2))),
                        drow("Exams", id="X3", card="c2", score_code_pct=100, ts=iso(NOW - dt.timedelta(days=2)))])
    assert not [f for f in STR.findings(NOW, st) if f["source"] == "exam"]

def test_the_plan_tab_carries_the_changes_and_the_scorecard():      # CODEREVIEW_V4c2b_1 T8 (reader TG 10)
    from whatifs import dash as DASH
    pl = DASH._plan(True, NOW)
    assert pl["changes"].get("src") == "Tickets, Cost_Log" and "empty" not in pl["changes"] and pl["scorecard"].get("month") == "2026-11" and str(pl["scorecard"].get("company")).endswith(STR.ENDING)
    assert DASH._plan(False)["changes"] == {} and DASH._plan(False)["scorecard"] == {}
