"""v12 B8 step 4 - arms close with a verdict: every trial has its case from its birth; an early look needs twice the margin; judge's close writes
the case's verdict by the same numbers and tells D1 and D2; a trial without its plays is closed unanswered and frees its slot (REVIEW_B8 change 4)."""
import datetime as dt
import pytest
from whatifs import core, playbook as PB
from whatifs.core import store, iso
from whatifs.org import learning as LRN, execute as EX, memos as MEM

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)


@pytest.fixture(autouse=True)
def loop_on(monkeypatch):
    core.set_setting("LEARN_LOOP_ON", "TRUE"); core.set_setting("PLAYBOOK_EVAL_PLAYS", "4")
    monkeypatch.setattr(LRN, "now_utc", lambda: NOW)                                     # judge's calls into the loop read this time, not the clock


def _rule(rid, n=0, diff=0.0, status="trial", evidence="plausible", dept="writer"):
    store().append("Playbook", [{"rule_id": rid, "department": dept, "rule": f"rule {rid}", "metric": "hold", "source": "https://blog.youtube/x", "evidence": evidence,
                                 "status": status, "added": "", "plays_on": n, "sum_on": round(n * (0.5 + diff), 6), "plays_off": n, "sum_off": round(n * 0.5, 6), "note": ""}])


def _pb(rid): return next(r for r in store().rows("Playbook") if r["rule_id"] == rid)
def _case(rid): return next((r for r in store().rows("Docket") if r["id"] == LRN.case_id("arm", rid, "arm")), None)
def _told(rid): return [m for m in MEM.rows() if m["type"] == "performance_memo" and (m.get("links") or {}).get("key") == f"verdict|{LRN.case_id('arm', rid, 'arm')}"]
def _judge(): return {rid: new for rid, new, _ in PB.judge()}


def test_every_trial_gets_its_case():
    _rule("T1"); _rule("T2"); _rule("Q1", status="queued")
    assert LRN.file_arms(now=NOW) == 2 and LRN.file_arms(now=NOW) == 0
    c = _case("T1")
    assert (c["kind"], c["ref"], c["metric"], c["direction"], c["reading"], int(c["min_n"]), c["due"]) == ("arm", "T1", "score", "up", "arm", 4, iso(NOW + 42 * DAY))
    assert c["claim"] == "rule 'rule T1' raises hold" and _case("Q1") is None
    _rule("T3"); LRN.daily(now=NOW + DAY); assert _case("T3") is not None                         # daily files first: the net


def test_an_early_look_needs_twice_the_margin():
    _rule("T1", n=4, diff=0.045); _rule("T2", n=4, diff=0.07)
    ch = _judge()
    assert "T1" not in ch and _pb("T1")["status"] == "trial" and ch["T2"] == "active"


def test_at_three_times_the_plays_the_margin_decides():
    _rule("T1", n=12, diff=0.045); _rule("T2", n=11, diff=0.045)
    ch = _judge()
    assert ch.get("T1") == "active" and "T2" not in ch


def test_a_closed_trial_closes_its_case_with_the_same_numbers():
    _rule("UP", n=4, diff=0.07); _rule("DOWN", n=4, diff=-0.07); _rule("OFF", n=12, diff=0.01, evidence="official")
    LRN.file_arms(now=NOW - DAY)
    assert _judge() == {"UP": "active", "DOWN": "retired", "OFF": "active"}
    got = {rid: (_case(rid)["verdict"], int(_case(rid)["n"]), float(_case(rid)["value"]), float(_case(rid)["base"])) for rid in ("UP", "DOWN", "OFF")}
    assert (got["UP"][0], got["DOWN"][0], got["OFF"][0]) == ("held", "failed", "failed")             # an official rule kept with no measurable effect is no "held"
    assert got["UP"][1:] == (4, pytest.approx(0.07), 0.0) and got["DOWN"][2] == pytest.approx(-0.07) and got["OFF"][1] == 12


def test_a_trial_without_plays_is_closed_unanswered_and_frees_its_slot():
    for rid in ("T1", "T2", "T3"): _rule(rid)
    _rule("Q1", status="queued")
    assert LRN.file_arms(now=NOW) == 3
    LRN.daily(now=NOW + 43 * DAY)
    c = _case("T1"); assert c["verdict"] == "" and c["extended"] and _pb("T1")["status"] == "trial"            # the one extension
    LRN.daily(now=NOW + 72 * DAY)
    c = _case("T1"); assert c["verdict"] == "unanswered" and c["moved"] and c["why"] == "0 on / 0 off in 72 days"
    assert _pb("T1")["status"] == "retired" and _pb("T1")["note"] == "unanswered: 0 on / 0 off in 72 days" and len(_told("T1")) == 1
    assert _judge().get("Q1") == "trial"                                                                       # the slot is free at the next judge


def test_a_closed_arm_is_told_to_its_department():
    _rule("T1", n=4, diff=0.07, dept="packager"); LRN.file_arms(now=NOW - DAY)
    _judge(); m = _told("T1")
    assert len(m) == 1 and m[0]["to_depts"] == ["D1", "D2"] and m[0]["body"]["window"] == "verdict"
    assert m[0]["body"]["changes"][0].startswith("HELD (packager): rule 'rule T1' raises hold (helped: +0.070")


def test_switched_off_judge_is_heads():
    core.set_setting("LEARN_LOOP_ON", "FALSE")
    _rule("T1", n=4, diff=0.045); _rule("Q1", status="queued")
    assert _judge() == {"T1": "active", "Q1": "trial"} and store().rows("Docket") == []                     # HEAD's margin, no case filed


def test_a_trial_closed_by_judge_leaves_nothing_unmoved():
    _rule("T1", n=4, diff=0.07); LRN.file_arms(now=NOW - DAY); _judge()
    c = _case("T1"); assert c["heard"] == iso(NOW) and c["moved"] == iso(NOW)
    assert not [x for x in LRN.issues(now=NOW + 3 * DAY)[0] if "moved nothing" in x]
    assert LRN.close_arm("NO-CASE", "active", "helped", 0.1, 4, 4, 0.06) is None                             # a trial closed before its case existed


def test_a_trial_has_its_case_the_moment_it_is_born():
    _rule("Q1", status="queued")
    assert _judge() == {"Q1": "trial"} and _case("Q1") is not None                                           # judge's slot loop
    arm = {"rule_id": "X1", "department": "writer", "rule": "rule X1", "metric": "open", "source": "", "evidence": "plausible", "status": "trial", "added": "",
           "plays_on": 0, "sum_on": 0, "plays_off": 0, "sum_off": 0, "note": ""}
    EX._do_arm({"new": "X1"}, {"arm": arm}, store(), NOW)
    assert _case("X1") is not None and _case("X1")["due"] == iso(NOW + 42 * DAY)                              # execute's arm
