"""v12 B8 step 7 - the Librarian's week (its fold waits for a ruling: NOTES/TYPED_B8.md): the limits a playbook has no room
for are digested into one item on its own budget, the seeded tool facts fall due over six weeks, a silent Librarian fails palace_health, and L is
wired (its week is run by a production job when it is late)."""
import datetime as dt
import pytest
from whatifs import core
from whatifs.core import store, iso
from whatifs.org import librarian as LIB, palace as PAL, registry as REG

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)
LONG = "Open every video with the strongest question the viewer would ask, then answer it within ninety seconds of the start of the film."


@pytest.fixture(autouse=True)
def librarian_on():
    core.set_setting("LIBRARIAN_ON", "TRUE")


def _add(key, title, summary, t, status="accepted", owner=False, deps=("D4",), kind="technique", actor=None, derived=()):
    ev = [{"source": "test record of the Librarian's week", "date": "2026-11-20", "type": "owner decision" if owner else "own data"}]
    it = {"key": key, "kind": kind, "title": title, "summary": summary, "departments": list(deps), "stages": ["all"], "evidence": ev, "owner_input": owner}
    if derived: it["derived_from"] = list(derived)
    PAL.add_many([it], actor or ("owner" if owner else ("D10" if status == "testing" else "build")), status=status, now=t)
    return PAL.item_id(key)


def _status(iid): return PAL.get(iid)["status"]


def _left(dept): return PAL.playbook(dept, record=False, now=NOW)["limits_left_out"]


def test_item_80_reaches_d2_and_d9_after_the_week():
    PAL.ensure_seed(now=NOW); pid = next(r["id"] for r in PAL.rows() if r["title"].startswith("The platforms' new features"))      # item 80 = owner.platform_features
    assert pid in _left("D2"), "item 80 is not left out of D2's playbook at HEAD: nothing to prove"      # since 26 Dec 2026 D9 has room for it outright (two of its founding lines are retired)
    LIB.week(now=NOW)
    pb = PAL.playbook("D2", record=False, now=NOW); dig = PAL.item_id("librarian.limits.D2")
    assert dig in pb["items"] and pid in PAL.get(dig)["derived_from"] and PAL.get(pid)["title"] in pb["text"]
    assert _status(pid) == "accepted" and pid in PAL.playbook("D9", record=False, now=NOW)["items"]


def test_the_digest_pushes_no_limit_out_of_the_playbook():
    PAL.ensure_seed(now=NOW)
    before = {d: set(PAL.playbook(d, record=False, now=NOW)["items"]) for d in REG.DEPTS}
    assert LIB.week(now=NOW)["digests"] >= 1
    for d in REG.DEPTS:
        pb = PAL.playbook(d, record=False, now=NOW)
        assert before[d] <= set(pb["items"]), d
        assert not any(i.startswith("PI-") and PAL.get(i) and PAL.get(i)["title"].startswith("Limits ") for i in pb["limits_left_out"]), d


def test_the_digest_is_stable_the_second_week():
    PAL.ensure_seed(now=NOW); LIB.week(now=NOW)
    dig = PAL.item_id("librarian.limits.D2"); v1, d1 = PAL.get(dig)["version"], PAL.get(dig)["derived_from"]
    assert LIB.week(now=NOW + 7 * DAY)["digests"] == 0
    assert PAL.get(dig)["version"] == v1 and PAL.get(dig)["derived_from"] == d1


def test_the_digest_changes_only_when_its_list_does():
    PAL.ensure_seed(now=NOW); LIB.week(now=NOW)
    dig = PAL.item_id("librarian.limits.D2"); v1 = PAL.get(dig)["version"]
    LIB.week(now=NOW + 7 * DAY); assert PAL.get(dig)["version"] == v1
    gone = PAL.get(dig)["derived_from"][-1]
    PAL.transition(gone, "retired", "owner", "the owner withdrew this limit (test)", now=NOW + 8 * DAY)
    LIB.week(now=NOW + 14 * DAY)
    assert PAL.get(dig)["version"] == v1 + 1 and gone not in PAL.get(dig)["derived_from"]


def _facts(): return [r for r in PAL.rows() if r["kind"] == "tool_fact"]


def test_the_tool_facts_fall_due_over_six_weeks_none_later():
    PAL.ensure_seed(now=NOW); base = NOW + dt.timedelta(days=PAL.review_days("tool_fact"))
    early = [(base - core.parse_iso(r["review_by"])).days for r in _facts()]
    assert early and all(e in (0, 7, 14, 21, 28, 35) for e in early) and len(set(early)) >= 4, early


def test_the_spread_is_behind_the_switch():
    core.set_setting("LIBRARIAN_ON", "FALSE"); PAL.ensure_seed(now=NOW); base = NOW + dt.timedelta(days=PAL.review_days("tool_fact"))
    assert {(base - core.parse_iso(r["review_by"])).days for r in _facts()} == {0}


def _takeaway(dept, t):
    store().append("Takeaways", [{"id": f"TK-{dept}-{iso(t)}", "ts": iso(t), "dept": dept, "trigger": "x", "kind": "takeaway"}])


def test_a_librarian_silent_for_ten_days_fails_palace_health():
    PAL.ensure_seed(now=NOW); _takeaway("D4", NOW - 30 * DAY); _takeaway("L", NOW - 10 * DAY)
    assert "the Librarian has not run for 10 days" in PAL.health(now=NOW)["problems"]
    _takeaway("L", NOW - 2 * DAY)
    assert not any("the Librarian has not run" in p for p in PAL.health(now=NOW)["problems"])


def test_l_has_an_entry_and_is_not_pending():
    assert REG.ENTRY["L"] == (("whatifs/cli.py", "librarian"),) and "L" not in REG.PENDING and REG.entry_issues() == []


def test_a_late_week_is_run_by_the_production_job_before_the_gate():
    from whatifs import cli
    PAL.ensure_seed(now=core.now_utc())
    assert not [r for r in store().rows("Takeaways") if r.get("dept") == "L"]
    cli.learning_catch_up()
    assert [r for r in store().rows("Takeaways") if r.get("dept") == "L" and r.get("trigger") == "librarian"]
    n = len(store().rows("Takeaways")); cli.learning_catch_up(); assert len(store().rows("Takeaways")) == n


def test_two_near_copies_are_folded_the_older_goes():
    a = _add("t.copy.a", "Open with the strongest question", LONG, NOW - 3 * DAY)
    b = _add("t.copy.b", "Open with the strongest question first", LONG + " Always.", NOW - 2 * DAY)
    u = _add("t.unlike.a", "Colour grading for night scenes", "Night scenes are graded cold and dark so the lit faces carry each shot.", NOW - 3 * DAY)
    v = _add("t.unlike.b", "Lower the music under narration", "Music sits twelve decibels under the narrator's voice in every scene with words.", NOW - 2 * DAY)
    n, kept = len(PAL.rows()), PAL.get(b)
    assert LIB.fold(now=NOW) == 1
    assert _status(a) == "superseded" and _status(b) == "accepted" and _status(u) == "accepted" and _status(v) == "accepted"
    assert PAL.get(a)["superseded_by"] == b and len(PAL.rows()) == n                    # RUL-U2i 5: the pointer on the old row; no new row
    assert PAL.get(b)["version"] == kept["version"] and PAL.get(b)["content_hash"] == kept["content_hash"]     # the item that stays is untouched
    assert all(a not in PAL.playbook(d, record=False, now=NOW)["items"] for d in REG.DEPTS)                    # never served again


def test_his_own_item_is_never_folded():
    a = _add("t.copy.old", "Open with the strongest question", LONG, NOW - 3 * DAY)
    h = _add("t.copy.his", "Open with the strongest question first", LONG + " Always.", NOW - 2 * DAY, owner=True)
    assert LIB.fold(now=NOW) == 0 and _status(a) == "accepted" and _status(h) == "accepted"


def test_an_item_on_testing_is_never_folded():
    a = _add("t.copy.test", "Open with the strongest question", LONG, NOW - 3 * DAY, status="testing")
    b = _add("t.copy.acc", "Open with the strongest question first", LONG + " Always.", NOW - 2 * DAY)
    assert LIB.fold(now=NOW) == 0 and _status(a) == "testing" and _status(b) == "accepted"
    c = _add("t.copy.acc2", "Open with the strongest question now", LONG + " Now.", NOW - 1 * DAY)
    assert LIB.fold(now=NOW) == 1 and _status(b) == "superseded" and _status(c) == "accepted" and _status(a) == "testing"


def test_the_founding_items_are_not_folded():
    PAL.ensure_seed(now=NOW)
    assert LIB.fold(now=NOW) == 0



def test_fold_into_refuses_what_is_not_a_copy():
    a = _add("t.fi.old", "Open with the strongest question", LONG, NOW - 3 * DAY)
    h = _add("t.fi.his", "Open with the strongest question his way", LONG + " His.", NOW - 3 * DAY, owner=True)
    b = _add("t.fi.into", "Open with the strongest question first", LONG + " Always.", NOW - 2 * DAY)
    s = _add("t.fi.gone", "Open with the strongest question again", LONG + " Again.", NOW - 2 * DAY)
    k = _add("t.fi.kind", "Open with the strongest question as a plan", LONG + " Plan.", NOW - 2 * DAY, kind="strategy")
    d = _add("t.fi.kid", "Open with the strongest question from it", LONG + " Kid.", NOW - 2 * DAY, derived=(a,))
    assert PAL.fold_into(s, b, "librarian", "folded into the stayer", now=NOW)["superseded_by"] == b                 # the door opens for a copy
    for old, into in ((h, b), (a, "KP-no-such-item"), (a, s), (a, a), (a, k), (a, d)):
        before = _status(old)
        with pytest.raises(PAL.PalaceError): PAL.fold_into(old, into, "librarian", "folded for the test", now=NOW)
        assert _status(old) == before and PAL.get(old)["superseded_by"] == ""
    assert _status(h) == "accepted" and _status(a) == "accepted" and _status(b) == "accepted" and _status(k) == "accepted" and _status(d) == "accepted"


def test_an_item_and_what_came_from_it_are_not_folded():
    a = _add("t.der.src", "Open with the strongest question", LONG, NOW - 3 * DAY)
    b = _add("t.der.kid", "Open with the strongest question first", LONG + " Always.", NOW - 2 * DAY, derived=(a,))
    assert LIB.fold(now=NOW) == 0 and _status(a) == "accepted" and _status(b) == "accepted"
    c = _add("t.der.new", "Open with the strongest question", LONG, NOW - 1 * DAY, deps=("D5",))
    e = _add("t.der.old", "Open with the strongest question first", LONG + " Always.", NOW - 4 * DAY, deps=("D5",), derived=(c,))
    assert LIB.fold(now=NOW) == 0 and _status(c) == "accepted" and _status(e) == "accepted"      # the older one came from the newer: no copy either


def test_two_proven_near_copies_are_both_kept():
    """CR-MU2fix 7: a proven item always stays - with BOTH proven, neither is folded."""
    a = _add("t.pv.a", "Open with the strongest question", LONG, NOW - 3 * DAY, status="proven", actor="D10")
    b = _add("t.pv.b", "Open with the strongest question first", LONG + " Always.", NOW - 2 * DAY, status="proven", actor="D10")
    assert LIB.fold(now=NOW) == 0 and _status(a) == "proven" and _status(b) == "proven"


def test_the_weeks_run_folds_its_copies():
    a = _add("t.wk.a", "Open with the strongest question", LONG, NOW - 3 * DAY)
    b = _add("t.wk.b", "Open with the strongest question first", LONG + " Always.", NOW - 2 * DAY)
    assert LIB.week(now=NOW)["folded"] == 1 and _status(a) == "superseded" and PAL.get(a)["superseded_by"] == b
    assert LIB.week(now=NOW)["folded"] == 0 and _status(b) == "accepted"                     # a second week finds nothing left to fold
