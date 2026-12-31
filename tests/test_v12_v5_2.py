"""v12 V5 step 2: evidence dates - a row of the aspect map whose newest evidence is old, or that has none, asks its own research question."""
import datetime as dt
import pytest
from whatifs import core, aspects as ASP
from whatifs.org import rnd as RND, levers as LV, registry as REG, palace as PAL

NOW = dt.datetime(2026, 11, 27, 12, 0, tzinfo=dt.timezone.utc)

@pytest.fixture(autouse=True)
def _map_on():
    core.set_setting("ASPECT_MAP_ON", "TRUE")

def _ago(days): return core.iso(NOW - dt.timedelta(days=days))
def _row(aid): return next(a for a in ASP.ASPECTS if a["id"] == aid)
def _judged(aid, days, status="PASS"):
    core.store().append("Feature_Ledger", [{"ts": _ago(days), "episode_id": "EP202611010000", "stage": "script", "feature": _row(aid)["checks"][0],
                                            "status": status, "evidence": "", "promise": ""}])
def _asked(aid, days, status="answered", asked=True, note=""):
    core.store().append("Research_Agenda", [{"id": f"RA-{aid}-{status}-{days}", "ts": _ago(days + 1), "updated": _ago(days), "source": "aspect", "ref": aid,
                                             "signature": RND._sig("aspect", aid), "question": "planted", "kind": "technique", "status": status,
                                             "asked_at": _ago(days) if asked else "", "note": note}])
def _all_fresh(but=()):
    for a in ASP.ASPECTS:
        if a["id"] in but: continue
        if a["checks"]: _judged(a["id"], 1)
        else: _asked(a["id"], 1)
def _stale(): return [(a["id"], age) for a, age in ASP.stale(now=NOW)]

def test_a_row_whose_newest_evidence_is_46_days_old_becomes_a_question():
    _all_fresh(but=("A05",)); _judged("A05", 46); _judged("A05", 50, "FAIL")
    assert ASP.evidence_date(_row("A05")) == NOW - dt.timedelta(days=46) and _stale() == [("A05", 46)]
    g = [x for x in RND.gaps(now=NOW) if x["source"] == "aspect"]
    assert [(x["ref"], x["kind"], x["target_depts"], x["urgency"], x["priority"]) for x in g] == [("A05", "technique", ["D13"], "P2", 3)]
    assert g[0]["question"].startswith("Our newest evidence on 'the first 30 seconds' is 46 days old (re-hooks and the judged first minute). ")

def test_a_row_with_no_evidence_counts_as_stale():
    assert ASP.evidence_date(_row("A01")) is None and _stale() == [("A01", None), ("A02", None)]          # nothing judged yet: the first two rows of the map
    _all_fresh(but=("A23",)); assert _stale() == [("A23", None)]

def test_a_not_applicable_ledger_row_is_no_evidence():
    _all_fresh(but=("A05",)); _judged("A05", 1, "N/A"); _judged("A05", 2, "WAIVED")
    assert ASP.evidence_date(_row("A05")) is None and _stale() == [("A05", None)]
    _judged("A05", 3, "FAIL"); assert ASP.evidence_date(_row("A05")) == NOW - dt.timedelta(days=3) and _stale() == []          # a FAIL is evidence

def test_an_answered_question_renews_the_rows_date_and_an_asked_one_does_not():
    _all_fresh(but=("A15",)); _asked("A15", 2, "asked")
    assert ASP.evidence_date(_row("A15")) is None and _stale() == [("A15", None)]
    _asked("A15", 3, "answered"); assert ASP.evidence_date(_row("A15")) == NOW - dt.timedelta(days=3) and _stale() == []
    _asked("A15", 1, "open", asked=False); assert ASP.evidence_date(_row("A15")) == NOW - dt.timedelta(days=3)          # a question never asked is no evidence
    _asked("A15", 2, "open", note="asked again: the gap is still there (planted)"); assert ASP.evidence_date(_row("A15")) == NOW - dt.timedelta(days=2)          # REVIEW CHANGE 11: answered, then opened again by rnd.refresh - its asked_at stays evidence

def test_at_most_two_rows_ask_at_once_the_one_without_evidence_first():
    _all_fresh(but=("A05", "A06", "A23")); _judged("A05", 100); _judged("A06", 60)
    assert ASP.GAPS_MAX == 2 and _stale() == [("A23", None), ("A05", 100)]
    assert [x["ref"] for x in RND.gaps(now=NOW) if x["source"] == "aspect"] == ["A23", "A05"]

def test_the_question_holds_only_our_own_words():
    for a in ASP.ASPECTS:
        for age in (None, 46):
            q = ASP.question(a, age)
            head = f"We hold no evidence yet on '{a['name']}'" if age is None else f"Our newest evidence on '{a['name']}' is 46 days old"
            assert q == head + f" ({a['measure']}). What do the channels that grew fastest in the last 90 days do on it, with measured results, and what one change should we try first?"
            assert not PAL.INJECT.search(q) and len(q) <= 300

def test_the_stale_days_are_a_lever_of_rnd():
    lv = LV.LEVERS["ASPECT_STALE_DAYS"]; assert (lv["kind"], lv["lo"], lv["hi"], lv["step"], lv["checks"]) == ("int", 14, 120, 15, ("aspect_map",))
    assert "ASPECT_STALE_DAYS" in REG.DEPTS["D2"]["levers"] and core.DEFAULTS["ASPECT_STALE_DAYS"][0] == "45" and LV.issues() == []
    _all_fresh(but=("A05",)); _judged("A05", 46); assert _stale() == [("A05", 46)]
    core.set_setting("ASPECT_STALE_DAYS", "46"); assert _stale() == []          # the lever moves the bar: 46 days is not older than 46

def test_the_map_off_asks_nothing():
    core.set_setting("ASPECT_MAP_ON", "FALSE")
    assert ASP.stale(now=NOW) == [] and not [x for x in RND.gaps(now=NOW) if x["source"] == "aspect"]

def test_a_failed_question_is_no_evidence():
    """FIX-V5a (CR 5): rnd.refresh opens a failed (or died) question again with its old asked_at - that is no evidence; only an answered one is."""
    import inspect
    _all_fresh(but=("A05",)); _judged("A05", 50); _asked("A05", 1, "failed")
    RND.refresh(now=NOW)
    r = next(x for x in core.store().rows("Research_Agenda") if x["id"] == "RA-A05-failed-1")
    assert r["status"] == "open" and r["asked_at"] == _ago(1) and r["note"].startswith("asked again after a failed call")
    assert ASP.evidence_date(_row("A05")) == NOW - dt.timedelta(days=50) and "A05" in [a for a, _ in _stale()]
    core.store().append("Research_Agenda", [dict(r, id="RA-A05-died", note="the run that asked it did not finish")])
    assert ASP.evidence_date(_row("A05")) == NOW - dt.timedelta(days=50)
    assert 'note=f"' + ASP.REOPENED + " (" in inspect.getsource(RND.refresh)          # the mark evidence_date reads is the one refresh leaves on an answered question

def test_a_reopened_unanswered_question_is_no_evidence():
    """RULINGS_U2j 4: rnd.refresh gives an "unanswered" row it reopens its own note; only a reopened "answered" row is evidence."""
    days = max(core.S("RESEARCH_REPEAT_DAYS", int), core.S("ASPECT_STALE_DAYS", int)) + 5          # read: both cells, so both gaps are in rnd.gaps
    _all_fresh(but=("A05", "A06")); _asked("A05", days, "answered"); _asked("A06", days, "unanswered")
    assert {a for a, _ in _stale()} == {"A05", "A06"}
    RND.refresh(now=NOW); ra = {r["id"]: r for r in core.store().rows("Research_Agenda")}
    a, u = ra[f"RA-A05-answered-{days}"], ra[f"RA-A06-unanswered-{days}"]
    assert a["status"] == u["status"] == "open" and a["note"].startswith(ASP.REOPENED) and not u["note"].startswith(ASP.REOPENED), (a["note"], u["note"])
    assert u["note"].startswith("asked again: it had no answer ("), u["note"]          # FIX-V5c (CODEREVIEW_V5_2 6 h): its own words, RULINGS_U2j 4
    assert ASP.evidence_date(_row("A05")) == NOW - dt.timedelta(days=days) and ASP.evidence_date(_row("A06")) is None and "A06" in [x for x, _ in _stale()]
