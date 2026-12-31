"""v12 B8 step 3 - the check learning_due: a claim past its day, a test without a judge, a window not written fail it - each only when the loop
itself is broken; a window YouTube has not processed is a note; MISS 205: a rule or a watch of Strategy that cannot be read fails strategy_live."""
import datetime as dt
import pytest
from whatifs import core, contract as CON
from whatifs.core import store, iso
from whatifs.org import learning as LRN, strategy as STR, risk as RK

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)


def _fixed(case, st, now): return {"n": 5, "value": 2.0, "base": 1.0, "why": "a test reading"}


@pytest.fixture(autouse=True)
def loop_on(monkeypatch):
    core.set_setting("LEARN_LOOP_ON", "TRUE"); core.set_setting("STRATEGY_UNREAD_FAILS", "TRUE")
    core.set_setting("LEARN_DAILY_AT", iso(NOW - dt.timedelta(hours=1)))                 # a pass ran an hour ago
    monkeypatch.setitem(LRN.READINGS, "fixed", _fixed)
    monkeypatch.setattr(LRN, "now_utc", lambda: NOW)                                     # the check reads no clock of its own in these tests


def _case(ref="r1", due=-3, **ch):
    cid = LRN.file("hypothesis", ref, f"claim of {ref}", "engaged_views", "up", "fixed", 3, NOW + due * DAY, now=NOW - 30 * DAY)
    if ch: store().update("Docket", "id", cid, ch)
    return cid


def _vid(y, v48=500, age=5.5):
    store().append("Monitor48", [{"yt_id": y, "video_key": f"ep-{y}", "kind": "long", "published": iso(NOW - dt.timedelta(days=age)), "v24": "", "v48": v48, "updated": ""}])


def _p(): return LRN.issues(now=NOW)[0]


def test_a_case_past_its_day_fails_the_check():
    late, soon = _case("r1", due=-3), _case("r2", due=-1)
    p = _p()
    assert f"case {late} (claim of r1) is 3 day(s) past its day unheard" in p and not [x for x in p if soon in x]     # 2 days of grace


def test_a_trial_without_a_case_fails():
    store().append("Playbook", [{"rule_id": "PB-T1", "department": "writer", "rule": "open on the stake", "metric": "hold", "status": "trial"},
                                {"rule_id": "PB-Q1", "department": "writer", "rule": "a queued rule", "metric": "hold", "status": "queued"}])
    assert [x for x in _p() if "has no case" in x] == ["trial PB-T1 has no case: nobody will judge it"]
    _case("PB-T1", due=5)
    assert not [x for x in _p() if "has no case" in x]


def test_a_council_test_without_a_case_fails_after_a_week():
    def item(iid, days, tags='["council-test"]', status="testing"):
        store().append("Palace_Items", [{"id": iid, "kind": "technique", "title": f"item {iid}", "status": status, "topic_tags": tags, "updated": iso(NOW - days * DAY)}])
    item("PI-OLD", 8); item("PI-NEW", 6); item("PI-PLAIN", 8, tags='["hooks"]'); item("PI-DONE", 8, status="proven")
    assert [x for x in _p() if "has no case" in x] == ["Palace test PI-OLD has no case: nobody will judge it"]
    _case("PI-OLD", due=5)
    assert not [x for x in _p() if "has no case" in x]


def test_a_window_owed_with_numbers_fails():
    _vid("yW"); _vid("yN", age=4.5)
    p = _p()
    assert "the 48h memo of ep-yW was not written" in p and not [x for x in p if "ep-yN" in x]                       # 3 days past its day, not 2.5
    LRN.windows(now=NOW)
    assert not [x for x in _p() if "memo of" in x]


def test_a_window_youtube_has_not_processed_is_only_a_note():
    _vid("yU", v48="")
    p, s = LRN.issues(now=NOW)
    assert not [x for x in p if "ep-yU" in x] and s["notes"] == ["the 48h numbers of ep-yU cannot be read yet (YouTube's delay: a note, not a problem)"]


def test_a_verdict_that_moved_nothing_fails():
    stuck = _case("r1", due=-5, verdict="held", heard=iso(NOW - 3 * DAY)); fresh = _case("r2", due=-2, verdict="held", heard=iso(NOW - DAY))
    res, why = CON.p_learning_due({})
    assert res == CON.FAIL and f"the verdict of {stuck} moved nothing" in why and fresh not in why


def test_switched_off_the_check_is_not_judged():
    _case("r1", due=-5); core.set_setting("LEARN_LOOP_ON", "FALSE")
    assert CON.p_learning_due({})[0] == CON.NA
    core.set_setting("LEARN_LOOP_ON", "TRUE"); assert CON.p_learning_due({})[0] == CON.FAIL


def test_a_parked_case_never_fails_learning_due():
    cid = _case("r1", due=-5, verdict="failed", heard=iso(NOW - 4 * DAY), tries=3)                  # its move failed three passes
    LRN.park(next(r for r in store().rows("Docket") if r["id"] == cid), "RuntimeError: the move broke", now=NOW - 3 * DAY)
    p, s = LRN.issues(now=NOW)
    assert p == [] and s["parked"] == 1
    res, why = CON.p_learning_due({})
    assert res == CON.PASS and f"parked: {cid}" in why


def test_learning_due_fails_when_no_pass_ran_for_two_days():
    cid = _case("r1", due=-3, tries=1); core.set_setting("LEARN_DAILY_AT", "")                       # the trigger is off: no pass ever ran
    res, why = CON.p_learning_due({})
    assert res == CON.FAIL and f"case {cid} (claim of r1) is 3 day(s) past its day unheard" in why


def test_a_case_in_its_second_try_does_not_fail_learning_due():
    cid = _case("r1", due=-3, tries=1)
    p, s = LRN.issues(now=NOW)
    res, why = CON.p_learning_due({})
    assert not [x for x in p if cid in x] and s["trying"] == 1 and res == CON.PASS and f"being tried: {cid}" in why
    core.set_setting("LEARN_DAILY_AT", iso(NOW - 3 * DAY))                                           # no pass for 3 days: the loop is broken
    assert f"case {cid} (claim of r1) is 3 day(s) past its day unheard" in LRN.issues(now=NOW)[0]


def _rules(monkeypatch):
    def broken(now): raise ValueError("the row's numbers are text")
    def broken_w(now, st): raise KeyError("point")
    monkeypatch.setattr(STR, "RULES", ({"id": "OK_RULE", "target": lambda now: {}}, {"id": "BROKEN_RULE", "target": broken}))
    monkeypatch.setattr(RK, "WATCH", ({"id": "ok_watch", "measure": lambda now, st: []}, {"id": "broken_watch", "measure": broken_w}))
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("ORG_SINCE", iso(NOW - 3 * DAY))


def test_an_unreadable_rule_fails_strategy_live(monkeypatch):
    _rules(monkeypatch)
    assert STR.unread(now=NOW) == ["BROKEN_RULE", "broken_watch"]
    assert "2 rule(s) or watch(es) cannot be read: BROKEN_RULE, broken_watch" in STR.live_issues(now=NOW)[0]


def test_an_unreadable_rule_is_a_warning_when_switched_off(monkeypatch):
    _rules(monkeypatch); core.set_setting("STRATEGY_UNREAD_FAILS", "FALSE")
    assert not [x for x in STR.live_issues(now=NOW)[0] if "cannot be read" in x]
    assert STR.targets(NOW) == {}                                                                     # HEAD's warning: the rule is left out, logged


def test_a_window_never_readable_by_its_last_owed_day_is_a_problem_not_a_note():
    """RUL-MU2fix 15: day 2 + OWED_DAYS - 0.5 -> a problem; a video still inside the wait stays the note."""
    _vid("yL", v48="", age=2 + LRN.OWED_DAYS - 0.5); _vid("yU", v48="")
    p, s = LRN.issues(now=NOW)
    assert f"the 48h memo of ep-yL was never written: its numbers were not readable in {LRN.OWED_DAYS} days" in p
    assert not [x for x in p if "ep-yU" in x] and s["notes"] == ["the 48h numbers of ep-yU cannot be read yet (YouTube's delay: a note, not a problem)"], s


def test_an_unreadable_window_stays_a_problem_for_three_days_past_its_owed_days():
    """CR-MU2fix 5: the check keeps an unreadable window 3 more days than the writer; a processed window (7d) past its last day is a problem too (reader TG 7)."""
    from whatifs import brain as BR
    _vid("yM", v48="", age=2 + LRN.OWED_DAYS + 1); _vid("yP", age=7 + BR.LATENCY_DAYS + LRN.OWED_DAYS + 1)      # yP: past the last owed day of the writer (reached only with extra=3)
    _vid("yQ", age=7 + BR.LATENCY_DAYS + 2); store().append("Analytics", [{"yt_id": "yQ", "pulled": iso(NOW)}])      # yQ: pulled, inside the LATENCY term of the skip line
    p = _p()
    assert f"the 48h memo of ep-yM was never written: its numbers were not readable in {LRN.OWED_DAYS} days" in p, p
    assert "the 7d memo of ep-yP was not written" in p, p
    assert not [x for x in p if "7d memo of ep-yQ" in x], p                                                      # reader TG 2: the LATENCY term of the skip line keeps a window not yet processed out
    assert not [x for x in LRN._owed(store(), NOW) if x[0]["yt_id"] == "yM" and x[1] == "48h"] and [x for x in LRN._owed(store(), NOW, extra=3) if x[0]["yt_id"] == "yM" and x[1] == "48h"]
