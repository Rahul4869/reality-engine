"""ROLES B2 (his item 636): runs nobody uses step aside. The pre-mortem, the auditor and the monthly "brief" e-mail ship OFF, and his live Sheet is
moved by the pipeline's own one-time move (the daily learning job's chain of moves, a DONE cell, only where the cell still holds the old default).
Each notice the organisation can send him needs his act, or it is the desk's log line (cell ORG_QUIET_KINDS). Proven with the old values too."""
import inspect
from whatifs import core, manage as MG, notify as NT
from whatifs.org import memos as MEM

def _kinds(): return [r.get("kind") for r in core.store().rows("Owner_Actions")]

def test_the_three_runs_ship_off():
    assert core.DEFAULTS["PREMORTEM_ON"][0] == "FALSE" and core.DEFAULTS["AUDITOR_ON"][0] == "FALSE" and core.DEFAULTS["MONTHLY_BRIEF_ON"][0] == "FALSE"

def test_his_live_sheet_is_moved_once_by_the_learning_jobs_own_move_where_the_cell_still_holds_the_old_default():
    core.set_setting("ROLES_B2_DONE", ""); core.set_setting("PREMORTEM_ON", "TRUE"); core.set_setting("AUDITOR_ON", "TRUE")
    assert MG.roles_b2_upgrade(core.store()) == ["PREMORTEM_ON", "AUDITOR_ON"]
    assert not core.S("PREMORTEM_ON", bool) and not core.S("AUDITOR_ON", bool) and core.S("ROLES_B2_DONE").strip()
    core.set_setting("PREMORTEM_ON", "TRUE")                                          # he turns it on again afterwards: never moved a second time
    assert MG.roles_b2_upgrade(core.store()) == [] and core.S("PREMORTEM_ON", bool)
    assert "roles_b2_upgrade(st)" in inspect.getsource(MG.learn)                      # the daily learning job runs it: the first run after the merge

def test_a_value_he_typed_is_never_moved():
    core.set_setting("ROLES_B2_DONE", ""); core.set_setting("PREMORTEM_ON", "FALSE"); core.set_setting("AUDITOR_ON", "yes")
    assert MG.roles_b2_upgrade(core.store()) == [] and core.S("AUDITOR_ON") == "yes"

def test_the_monthly_brief_is_not_written_or_mailed_while_off_and_is_as_before_when_on(monkeypatch):
    asked = []
    import whatifs.models as M
    monkeypatch.setattr(M, "ask_batch", lambda *a, **k: asked.append(a[0]) or "A brief.")
    monkeypatch.setattr(NT, "mail", lambda kind, *a, **k: asked.append(kind))
    core.set_setting("MONTHLY_BRIEF_ON", "FALSE"); MG.monthly_brief()
    assert asked == []
    core.set_setting("MONTHLY_BRIEF_ON", "TRUE"); MG.monthly_brief()
    assert asked == ["brief", "monthly_brief"]

def test_an_organisation_notice_that_needs_no_act_of_his_is_the_desks_log_line():
    core.set_setting("PHONE_SHAPE_ON", "FALSE")                                       # the rule stands with or without the phone shape
    core.set_setting("ORG_QUIET_KINDS", core.DEFAULTS["ORG_QUIET_KINDS"][0])
    for k in ("org_cap", "card_rule", "org_build_held", "audit_p0", "dept_line", "drift"):
        assert NT.send(k, f"a note of kind {k}", tier="week", dedupe_key=f"t|{k}") == ""
    assert _kinds() == []
    assert NT.send("org_lever", "A setting needs your OK", [("Approve", "APPROVE x"), ("Reject", "REJECT x")], tier="week", default="stays", expires_h=24)      # his act: still sent
    assert NT.send("org_watchdog", "The tick has not run", tier="now", urgent=True, dedupe_key="org_watchdog|t")              # the pipeline stopped: still sent
    core.set_setting("ORG_QUIET_KINDS", "")
    assert NT.send("org_build_held", "old bytes", tier="week", default="nothing is built", expires_h=72, dedupe_key="t|old") and "org_build_held" in _kinds()

def _memo(kind):
    return {"type": kind, "urgency": "P1", "episode_id": "", "id": "M-B2-" + kind, "reminders": 0, "subject": "a stuck item", "from_dept": "D2",
            "to_depts": ["D3"], "done_when": "it is done"}

def test_a_stuck_department_memo_never_reaches_him_and_his_own_instruction_still_does():
    core.set_setting("ORG_QUIET_KINDS", core.DEFAULTS["ORG_QUIET_KINDS"][0])
    st, now = core.store(), core.now_utc()
    assert MEM._tell_owner(_memo("problem_memo"), st, now) == "" and "org_stuck" not in _kinds()
    assert MEM._tell_owner(_memo("owner_memo"), st, now) and _kinds().count("org_stuck") == 1
    core.set_setting("ORG_QUIET_KINDS", "")
    assert MEM._tell_owner(dict(_memo("problem_memo"), id="M-B2-old"), st, now) and _kinds().count("org_stuck") == 2      # old bytes
