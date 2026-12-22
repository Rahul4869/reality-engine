"""v12 V4c step 14 - B-TREASURY I (owner's item 157): a saving is measured against full price; last month's unspent money is a reserve of two pockets under one cap;
a function that cost money and changed nothing is halved once, never a protected one. Switch: TREASURY_ON. No clock: every time is an offset from NOW."""
import datetime as dt, json
import pytest
from whatifs import core, governor as G
from whatifs.core import iso
from whatifs.org import finance as FIN, memos as MEM

NOW = dt.datetime(2026, 11, 3, 12, 0, tzinfo=dt.timezone.utc)      # a fixed past Tuesday
LAST = dt.datetime(2026, 10, 15, 12, 0, tzinfo=dt.timezone.utc)

@pytest.fixture(autouse=True)
def _on(monkeypatch):
    core.set_setting("TREASURY_ON", "TRUE"); core.set_setting("BREAKOUT_FUND_ON", "TRUE")
    monkeypatch.setattr(G, "now_utc", lambda: NOW)
    FIN.forget()

def drow(tab, **kw):
    r = {c: "" for c in core.TABS[tab]}; r.update(kw); return r

def cost(ts, inr, role="", item="x", basis="measured"):
    core.store().append("Cost_Log", [drow("Cost_Log", ts=iso(ts), item=item, role=role, inr=str(inr), basis=basis)])

def last_month(cap=3000, spent=1200, batch=600, reserve_cap="", fund_cap="5000"):
    core.set_setting("BREAKOUT_FUND_CAP_INR", fund_cap)
    core.set_setting("LAST_MONTH_CAP_INR", str(cap)); core.set_setting("LAST_MONTH_SPEND_INR", str(spent)); core.set_setting("RESERVE_CAP_INR", reserve_cap)
    if batch: cost(LAST, batch, item="batch", basis="measured_batch")

def test_each_saving_is_measured_against_full_price():
    cost(NOW, 50, item="batch", basis="measured_batch")
    core.store().append("Cost_Log", [drow("Cost_Log", ts=iso(NOW), item="ai_per_video_summary", basis="summary", est_inr="100", measured_inr="70")])
    core.store().append("Decisions", [drow("Decisions", id="DEC-s1", ts=iso(NOW), rule="SAVING", state="verified", numbers='{"saved_inr": 12}')])
    sv = FIN.savings(NOW)
    assert sv["batch"] == 50 and sv["under_estimate"] == 30 and sv["cheaper_model"] == 12 and "gate_stopped" not in sv
    assert "not measured" in FIN.savings_line(NOW) and "Rs 92" in FIN.savings_line(NOW)

def test_the_reserve_has_two_pockets_and_one_cap():
    last_month(reserve_cap="5000"); G.rollover_month(NOW)
    assert G.quality_fund_inr() == 600 and G.breakout_fund_inr() == 1200
    for k in ("BREAKOUT_FUND_MONTH", "QUALITY_FUND_MONTH"): core.set_setting(k, "")
    core.set_setting("RESERVE_CAP_INR", "1000"); G.rollover_month(NOW)
    assert G.quality_fund_inr() + G.breakout_fund_inr() == 1000
    for k in ("BREAKOUT_FUND_MONTH", "QUALITY_FUND_MONTH"): core.set_setting(k, "")
    core.set_setting("BREAKOUT_FUND_CAP_INR", "1000"); core.set_setting("TREASURY_ON", "FALSE"); G.rollover_month(NOW)
    assert G.breakout_fund_inr() == 1000 and G.quality_fund_inr() == 0

def test_the_months_pockets_are_told_in_public_without_a_figure(capsys):
    """Log audit of 23 Dec 2026: no figure of his in a public log - last month's cap and what was spent stood there, with the treasury and without it."""
    last_month(reserve_cap="5000")
    for treasury in ("TRUE", "FALSE"):
        for k in ("BREAKOUT_FUND_MONTH", "QUALITY_FUND_MONTH"): core.set_setting(k, "")
        core.set_setting("TREASURY_ON", treasury); capsys.readouterr(); G.rollover_month(NOW)
        said = [l for l in capsys.readouterr().out.splitlines() if ": breakout fund" in l or ": reserve" in l]; assert len(said) == 1 and "Rs" not in said[0], said
    core.flush_log(); assert "last month cap Rs" in " ".join(str(r.get("message")) for r in core.store().rows("Run_Log"))

def test_savings_are_never_counted_twice():
    last_month(reserve_cap="5000"); G.rollover_month(NOW)
    assert round(G.quality_fund_inr() + G.breakout_fund_inr(), 2) == 1800
    for k in ("BREAKOUT_FUND_MONTH", "QUALITY_FUND_MONTH"): core.set_setting(k, "")
    last_month(spent=2700, batch=600, reserve_cap="5000"); G.rollover_month(NOW)         # savings (1200 in all) exceed the carry (300)
    assert round(G.quality_fund_inr() + G.breakout_fund_inr(), 2) == 300

def test_the_quality_pocket_needs_a_won_experiment():
    core.set_setting("QUALITY_FUND_INR", "500"); core.set_setting("QUALITY_FUND_MONTH", NOW.strftime("%Y-%m"))
    st = core.store()
    st.append("Decisions", [drow("Decisions", id="DEC-f", ts=iso(NOW), state="flying", numbers='{"lever_class": "C"}'),
                            drow("Decisions", id="DEC-k", ts=iso(NOW), state="kept", numbers='{"lever_class": "C"}')])
    assert not G.extras_allowed(100, kind="quality", ref="DEC-f")[0]
    assert not G.extras_allowed(100, kind="quality", ref="DEC-none")[0]
    assert G.extras_allowed(100, kind="quality", ref="DEC-k")[0]
    assert not G.extras_allowed(900, kind="quality", ref="DEC-k")[0]

def test_production_never_spends_a_pocket():
    core.set_setting("QUALITY_FUND_MONTH", NOW.strftime("%Y-%m")); core.set_setting("QUALITY_FUND_INR", "0")
    room = G.production_room_inr()
    core.set_setting("QUALITY_FUND_INR", "400")
    assert round(room - G.production_room_inr(), 2) == 400

def _plant(role, inr=100):
    cost(NOW - dt.timedelta(days=5), inr, role=role)

def test_a_function_that_changed_nothing_is_halved_once_and_never_below_its_floor(monkeypatch):
    _plant("rnd_research"); _plant("auditor")
    core.set_setting("RESEARCH_PER_WEEK", "4"); core.set_setting("AUDIT_EVERY_M", "1")
    v = FIN.value(NOW)
    assert v["research"]["verdict"] == "halved" and v["research"]["new"] == 2
    assert v["the auditor"]["verdict"] == "halved" and v["the auditor"]["new"] == 2
    core.set_setting("RESEARCH_PER_WEEK", "1"); core.set_setting("AUDIT_EVERY_M", "2")
    v = FIN.value(NOW)
    assert v["research"]["verdict"] == "kept" and v["the auditor"]["verdict"] == "kept"
    core.set_setting("RESEARCH_PER_WEEK", "4"); core.set_setting("AUDIT_EVERY_M", "1")
    tk = FIN.halve(NOW)
    assert sorted(t["body"]["target"] for t in tk) == ["AUDIT_EVERY_M", "RESEARCH_PER_WEEK"]
    monkeypatch.setattr(MEM, "find", lambda st=None, **kw: [{"body": {"target": "RESEARCH_PER_WEEK"}}])
    assert [t["body"]["target"] for t in FIN.halve(NOW)] == ["AUDIT_EVERY_M"]

def test_a_protected_function_is_never_cut(monkeypatch):
    monkeypatch.setitem(FIN.FUNCTIONS, "the quality gates", (("gate",), "RESEARCH_PER_WEEK", "count", 1))
    cost(NOW - dt.timedelta(days=5), 100, role="gate"); core.set_setting("RESEARCH_PER_WEEK", "4")
    v = FIN.value(NOW)["the quality gates"]
    assert v["verdict"] == "protected" and "cell" not in v

def test_the_reserve_never_takes_more_than_v11s_fund_by_default():
    last_month(cap=3000, spent=0, batch=0, reserve_cap="", fund_cap="1000"); G.rollover_month(NOW)
    assert G.quality_fund_inr() + G.breakout_fund_inr() == 1000
    for k in ("BREAKOUT_FUND_MONTH", "QUALITY_FUND_MONTH"): core.set_setting(k, "")
    core.set_setting("RESERVE_CAP_INR", "abc"); G.rollover_month(NOW)          # an unreadable cell falls back to the month's cap: no raise
    assert core.S("BREAKOUT_FUND_MONTH") == NOW.strftime("%Y-%m")

def test_a_failed_savings_read_still_closes_the_month(monkeypatch):
    monkeypatch.setattr(FIN, "savings", lambda now=None: (_ for _ in ()).throw(RuntimeError("x")))
    last_month(reserve_cap="5000"); G.rollover_month(NOW)
    assert G.breakout_fund_inr() == 1800 and G.quality_fund_inr() == 0 and core.S("BREAKOUT_FUND_MONTH") == "2026-11"

def test_every_function_role_is_a_route():
    from whatifs import models as M
    assert all(r in M.ROUTES for n in ("research", "the Board", "the auditor", "the feature watch", "the pre-mortem", "the brief", "technique intake") for r in FIN.FUNCTIONS[n][0])

def test_a_verified_change_of_a_function_is_counted_and_keeps_it():
    _plant("rnd_research"); core.set_setting("RESEARCH_PER_WEEK", "4")
    core.store().append("Decisions", [drow("Decisions", id="DEC-r", ts=iso(NOW - dt.timedelta(days=3)), rule="RESEARCH", state="verified")])
    v = FIN.value(NOW)["research"]
    assert v["changes"] == 1 and v["verdict"] == "kept" and FIN.halve(NOW) == []

def test_the_halving_ticket_has_its_class_and_receiver_and_is_a_valid_memo():
    from whatifs.org import schemas as SC
    _plant("rnd_research"); _plant("auditor"); core.set_setting("RESEARCH_PER_WEEK", "4"); core.set_setting("AUDIT_EVERY_M", "1")
    t = {x["body"]["target"]: x for x in FIN.halve(NOW)}
    assert t["RESEARCH_PER_WEEK"]["body"]["lever_class"] == "A" and t["RESEARCH_PER_WEEK"]["to_depts"] == ["D2"]
    assert t["AUDIT_EVERY_M"]["body"]["lever_class"] == "B" and t["AUDIT_EVERY_M"]["to_depts"] == ["D11"] and all(SC.check_memo(x)[1] == [] for x in t.values())

def test_finances_daily_run_sends_the_halving_ticket_and_reports_its_lines(monkeypatch):
    import types
    monkeypatch.setattr(FIN, "now_utc", lambda: NOW)
    _plant("rnd_research"); core.set_setting("RESEARCH_PER_WEEK", "4")
    brief = types.SimpleNamespace(take=lambda: None, memos=[])
    out = FIN.watch(brief)
    assert any(m["body"]["target"] == "RESEARCH_PER_WEEK" for m in out.memos)
    assert out.output["savings"].startswith("Saved against full price") and "research: Rs 100, 0 change(s), halved" in out.output["value"]
    monkeypatch.setattr(FIN, "savings", lambda now=None: (_ for _ in ()).throw(RuntimeError("x")))
    out = FIN.watch(brief)          # CR-2C sf-11: a reporting line never costs Finance its whole output
    assert out.output["savings"] == "not measured" and any(m["body"]["target"] == "RESEARCH_PER_WEEK" for m in out.memos)

def test_quality_spend_draws_the_pocket_down():
    core.set_setting("QUALITY_FUND_INR", "500"); core.set_setting("QUALITY_FUND_MONTH", NOW.strftime("%Y-%m"))
    core.store().append("Decisions", [drow("Decisions", id="DEC-k", ts=iso(NOW), state="kept", numbers='{"lever_class": "C"}')])
    cost(NOW, 450, item="quality polish")
    assert G.quality_fund_left_inr() == 50 and not G.extras_allowed(100, kind="quality", ref="DEC-k")[0]

def test_the_exams_cost_is_found_by_their_lane_and_halved():
    ts = iso(NOW - dt.timedelta(days=5))
    core.store().append("Cost_Log", [drow("Cost_Log", ts=ts, item="claude_jury_claude", role="jury_claude", episode_id=FIN.wide_id("exam", NOW, "t.0"), inr="100", basis="measured"),
                                     drow("Cost_Log", ts=ts, item="claude_jury_claude", role="jury_claude", episode_id="EP-1", inr="70", basis="measured")])
    core.set_setting("EXAM_EVERY_D", "30"); v = FIN.value(NOW)["the exams"]
    assert v["cost_inr"] == 100 and v["verdict"] == "halved" and v["new"] == 60          # RR-2C F6: production's jury call (EP-1) is not the exams' cost


def test_a_savings_line_that_cannot_be_read_says_so_on_the_money_tab(monkeypatch):
    """RUL-MU2fix 10: a savings line that raises is told to him in words, never a silent blank."""
    from whatifs import dash as DSH
    def boom(*a, **k): raise RuntimeError("no sheet")
    monkeypatch.setattr(FIN, "savings_line", boom)
    assert DSH._owner_money(False, NOW)["savings"]["line"] == "the savings line could not be read"
