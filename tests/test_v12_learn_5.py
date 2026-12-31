"""v12 B8 step 5 - the Council's predictions and tests are scored: each prediction of a Council decision is filed once, read on the videos made
wholly after it (one kind, never fewer than PREDICTION_MIN_N), and its verdict accepts or retires the Palace item it put to the test - never
"proven" by one case; the jury's own hit rate counts only closed predictions."""
import json, datetime as dt
import pytest
from whatifs import core
from whatifs.core import store, iso
from whatifs.org import learning as LRN, memos as MEM, palace as PAL, runner as RUN

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)
T0 = NOW - 40 * DAY


@pytest.fixture(autouse=True)
def loop_on():
    core.set_setting("LEARN_LOOP_ON", "TRUE")


def _decision(mid="CDM1", metric="ret30", h=2, candidate=None, t=T0):
    links = {"prediction": {"action": 0, "metric": metric, "direction": "up", "horizon_videos": h}}
    if candidate: links["candidate"] = candidate
    store().append(MEM.TAB, [{"id": mid, "type": "decision_memo", "from_dept": "C", "to_depts": json.dumps(["D10"]), "status": "open", "created": iso(t),
                              "updated": iso(t), "subject": f"Council: {mid}", "body": "{}", "links": json.dumps(links), "evidence": "[]", "level": "0",
                              "attempt": "1", "reminders": "0"}])
    return mid


def _video(i, t, ret, kind="long"):
    y, e = f"y{i}", f"E{i}"
    store().append("Analytics", [{"episode_id": e, "yt_id": y, "pulled": iso(t + 10 * DAY), "ret30": ret}])
    store().append("Monitor48", [{"yt_id": y, "video_key": e, "kind": kind, "published": iso(t)}])
    store().append(RUN.STAB, [{"episode_id": e, "started": iso(t - DAY / 2)}])


def _cases(ref): return [r for r in store().rows("Docket") if r["ref"] == ref]


def _item(mid="CDM1"):
    it = {"key": f"council|{mid}|x", "kind": "technique", "title": "A council test title", "summary": "A technique the Council put to the test.",
          "departments": ["D4"], "stages": ["all"], "topic_tags": ["council-test", "research"],
          "evidence": [{"source": "research memo", "date": iso(T0)[:10], "type": "opinion"}], "derived_from": [mid], "priority": 2}
    return PAL.add(it, "D10", status="testing", now=T0)["id"]


def _status(iid): return next(r for r in store().rows(PAL.TAB) if r["id"] == iid)


def _moved(verdict, why="the reading"):
    LRN.file_council(now=NOW); c = _cases("CDM1")[0]
    LRN.MOVERS["prediction"](dict(c, verdict=verdict, why=why), store(), NOW)


def test_a_council_prediction_is_filed_once():
    _decision(); LRN.file_council(now=NOW); LRN.file_council(now=NOW + DAY)
    cs = _cases("CDM1"); assert len(cs) == 1
    c = cs[0]; assert (c["kind"], c["metric"], c["reading"], int(c["min_n"])) == ("prediction", "ret30", "after", 4)
    assert c["due"] == iso(NOW + dt.timedelta(days=7 * 2 + 3))                                  # the case's day keeps the horizon (R2 edit 4)


def test_a_candidate_on_trial_is_judged_by_its_arm_only():
    store().append("Playbook", [{"rule_id": "R-77", "department": "writer", "rule": "rule R-77", "metric": "hold", "status": "trial", "plays_on": 0, "plays_off": 0}])
    _decision(candidate="R-77"); LRN.file_council(now=NOW)
    assert _cases("CDM1") == []


def test_no_videos_before_is_void_never_held():
    _decision()
    for i in range(4): _video(i, T0 + (i + 1) * DAY, 0.6)
    for i in range(4, 6): _video(i, T0 - (i + 1) * DAY, 0.4)
    LRN.file_council(now=NOW); c = _cases("CDM1")[0]
    r = LRN.READINGS["after"](c, store(), NOW); assert (r["n"], r["value"], r["base"]) == (4, 0.6, None)
    c = LRN.hear(c, now=NOW); assert c["verdict"] == "" and c["extended"]
    c = LRN.hear(c, now=NOW + 30 * DAY); assert c["verdict"] == "unanswered"


def test_a_held_test_is_accepted_by_d10():
    _decision(); iid = _item(); _moved("held")
    r = _status(iid); assert (r["status"], r["actor"]) == ("accepted", "D10")


def test_a_failed_test_is_retired_by_d10():
    _decision(); iid = _item(); _moved("failed")
    r = _status(iid); assert (r["status"], r["actor"]) == ("retired", "D10")


def test_an_unanswered_test_is_retired_with_its_reason():
    _decision(); iid = _item(); _moved("unanswered", "3 long video(s) since the day")
    r = _status(iid); assert r["status"] == "retired" and r["status_note"] == "unanswered: 3 long video(s) since the day"


def test_one_case_never_makes_an_item_proven():
    _decision(); iid = _item(); _moved("held")
    assert _status(iid)["status"] == "accepted"


def test_the_jurys_score_counts_only_closed_predictions():
    _decision("CDM1"); _decision("CDM2"); LRN.file_council(now=NOW)
    store().update("Docket", "id", _cases("CDM1")[0]["id"], {"verdict": "held"})
    assert LRN.jury_score() == {"heard": 1, "held": 1}


def test_a_prediction_is_never_judged_on_fewer_than_four_videos():
    _decision(h=1)
    for i in range(3): _video(i, T0 + (i + 1) * DAY, 0.9)
    for i in range(3, 6): _video(i, T0 - (i + 1) * DAY, 0.1)
    LRN.file_council(now=NOW); c = _cases("CDM1")[0]; assert int(c["min_n"]) == 4
    c = LRN.hear(c, now=NOW); assert c["verdict"] == "" and c["extended"]                           # 3 of 4: the one extension, never "held"


def test_before_and_after_are_one_kind():
    _decision()
    for i in range(3): _video(i, T0 + (i + 1) * DAY, 0.6)
    _video(3, T0 + 5 * DAY, 0.9, kind="short")
    for i in range(4, 7): _video(i, T0 - (i + 1) * DAY, 0.5)
    for i in range(7, 10): _video(i, T0 - DAY / 4 - i * dt.timedelta(minutes=1), 0.1, kind="short")
    LRN.file_council(now=NOW); c = _cases("CDM1")[0]
    r = LRN.READINGS["after"](c, store(), NOW); assert (r["n"], r["value"], r["base"]) == (3, 0.6, 0.5)



# ------------------------------------------------------------------ RULINGS_U2h 1 and 2 (T-B8-5): a contract check is read from tab Feature_Ledger
def _checks():
    from whatifs.org import rnd as RND
    return [m for m in RND.metrics() if m not in RND.ANALYTICS_METRICS and m not in core.TABS["Analytics"]]


def _gate(e, feature, status, t):
    store().append("Feature_Ledger", [{"ts": iso(t), "episode_id": e, "stage": "script", "feature": feature, "status": status, "evidence": "", "promise": ""}])


def _ledger_case(mid, name, before, after, repaired=None):
    """`before` / `after`: the FIRST status of each episode; `repaired` = the index of a before-episode that gets a LATER PASS row (the repair)."""
    from whatifs import contract as CON
    _decision(mid, metric=name, h=4); iid = _item(mid)
    for i, s in enumerate(before):
        _gate(f"{mid}B{i}", name, s, T0 - (10 - i) * DAY)
        if i == repaired: _gate(f"{mid}B{i}", name, CON.PASS, T0 - 2 * DAY)
    for i, s in enumerate(after):
        e = f"{mid}A{i}"; store().append(RUN.STAB, [{"episode_id": e, "started": iso(T0 + (i + 1) * DAY)}]); _gate(e, name, s, T0 + (i + 1) * DAY + dt.timedelta(hours=2))
    LRN.file_council(now=NOW); return _cases(mid)[0], iid


def _heard(c):
    """Heard on its day, then moved: the daily pass's order (hear() gives the verdict; MOVERS act on it)."""
    c = LRN.hear(c, now=NOW)
    if c.get("verdict"): LRN.MOVERS[c["kind"]](c, store(), NOW)
    return c


def test_a_prediction_about_a_contract_check_is_judged_from_the_feature_ledger():
    from whatifs import contract as CON
    P, F, NA = CON.PASS, CON.FAIL, CON.NA
    a, b, c3 = _checks()[:3]
    c, iid = _ledger_case("CDM1", a, [P, F, F, F], [P, P, P, F, NA], repaired=1)                  # one FAIL repaired later: its FIRST row counts
    r = LRN.READINGS["after"](c, store(), NOW); assert (r["n"], r["value"], r["base"]) == (4, 0.75, 0.25)
    c = _heard(c); assert c["verdict"] == "held"
    assert (_status(iid)["status"], _status(iid)["actor"]) == ("accepted", "D10")
    c, iid = _ledger_case("CDM2", b, [P, P, P, F], [P, F, F, F, NA])                                # the two sides swapped
    c = _heard(c); assert c["verdict"] == "failed" and b in str(c["why"]) and _status(iid)["status"] == "retired"
    c, iid = _ledger_case("CDM3", c3, [], [P, P, P, P])                                             # no row before the day: void, never "held"
    r = LRN.READINGS["after"](c, store(), NOW); assert (r["n"], r["base"]) == (4, None)
    c = _heard(c); assert c["verdict"] != "held"
    _decision("CDM4", metric="nonsense"); LRN.file_council(now=NOW); c = _cases("CDM4")[0]
    r = LRN.READINGS["after"](c, store(), NOW)
    assert r["why"] == "'nonsense' is stored per video in no tab this reading knows (tab Analytics' columns): not judged" and r["value"] is None


def _verdict_memos(c):
    key = "verdict|" + c["id"]
    return [m for m in store().rows(MEM.TAB) if m.get("type") == "performance_memo" and key in str(m.get("dedupe_key") or "") + str(m.get("links") or "")]


def test_a_prediction_verdict_is_told_to_strategy_alone(monkeypatch):
    from whatifs import contract as CON
    from whatifs.org import registry as REG
    P, F = CON.PASS, CON.FAIL
    a, b = _checks()[:2]
    c, iid = _ledger_case("CDM1", a, [P, F, F, F], [P, P, P, F])
    c = _heard(c); assert c["verdict"] == "held"
    ms = _verdict_memos(c); assert len(ms) == 1 and json.loads(ms[0]["to_depts"]) == ["D1"]
    log = [v for v in store().rows(PAL.VTAB) if v.get("item_id") == iid]
    assert log[-1]["actor"] == "D10" and str(log[-1]["note"]).startswith("held: ")
    monkeypatch.setitem(REG.DEPTS["C"], "cadence", "daily")                                        # a Council that runs daily is STILL no addressee
    c, iid = _ledger_case("CDM2", b, [P, F, F, F], [P, P, P, F])
    c = _heard(c); assert c["verdict"] == "held"
    ms = _verdict_memos(c); assert len(ms) == 1 and json.loads(ms[0]["to_depts"]) == ["D1"]
