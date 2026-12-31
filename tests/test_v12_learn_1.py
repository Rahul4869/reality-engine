"""v12 B8 step 1 - the docket: a claim is filed before its numbers exist, heard ONCE on its day by code; too few videos is one extension, then
"unanswered", never "failed"; one bad case never stops the pass, and a case that keeps failing is parked with one problem memo (REVIEW_B8 changes 1, 3)."""
import os, datetime as dt
import pytest
from whatifs import core
from whatifs.core import store, iso, parse_iso
from whatifs.org import learning as LRN, memos as MEM

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)
R = {}


def _fixed(case, st, now):
    R["calls"] += 1
    if R.get("raise"): raise RuntimeError("the reading broke")
    return {"n": R["n"], "value": R["value"], "base": R["base"], "why": "a test reading"}


def _bad(case, st, now):
    raise RuntimeError("this reading always breaks")


@pytest.fixture(autouse=True)
def loop_on(monkeypatch):
    core.set_setting("LEARN_LOOP_ON", "TRUE")
    R.clear(); R.update(calls=0, n=5, value=2.0, base=1.0)
    monkeypatch.setitem(LRN.READINGS, "fixed", _fixed)
    monkeypatch.setitem(LRN.READINGS, "bad", _bad)
    moved = []
    monkeypatch.setitem(LRN.MOVERS, "arm", lambda c, st, now: moved.append(c["id"]))
    return moved


def _file(ref="r1", direction="up", reading="fixed", min_n=3, due=NOW + DAY, kind="arm"):
    return LRN.file(kind, ref, f"claim of {ref}", "engaged_views", direction, reading, min_n, due, now=NOW)


def _row(cid):
    return next(r for r in store().rows("Docket") if r["id"] == cid)


def _parked_memos():
    return [m for m in MEM.rows() if m["type"] == "problem_memo" and str(m["dedupe_key"]).startswith("learn|parked|")]


def test_a_case_is_filed_before_its_day():
    for due in (NOW, NOW - DAY):
        with pytest.raises(LRN.LearnError, match="filed before its day"): _file(due=due)
    assert store().rows("Docket") == []
    cid = _file(due=NOW + 7 * DAY)
    assert cid.startswith("DK") and len(cid) == 10
    r = _row(cid); assert r["verdict"] == "" and r["filed"] == iso(NOW) and r["due"] == iso(NOW + 7 * DAY)


def test_a_filed_case_is_never_edited():
    cid = _file()
    again = LRN.file("arm", "r1", "ANOTHER claim", "subs", "down", "fixed", 9, NOW + 30 * DAY, now=NOW + DAY / 2)
    assert again == cid and len(store().rows("Docket")) == 1
    r = _row(cid); assert r["claim"] == "claim of r1" and r["metric"] == "engaged_views" and r["direction"] == "up" and int(r["min_n"]) == 3


def test_a_case_is_heard_once(loop_on):
    cid = _file()
    LRN.daily(now=NOW + 2 * DAY); assert R["calls"] == 1 and _row(cid)["verdict"] == "held" and loop_on == [cid]
    LRN.daily(now=NOW + 3 * DAY); assert R["calls"] == 1
    assert LRN.hear(_row(cid), now=NOW + 4 * DAY)["verdict"] == "held" and R["calls"] == 1       # a heard case is never read again


def test_too_few_videos_is_never_a_failed_verdict():
    R.update(n=1, value=0.5, base=1.0)               # n below min_n WITH a value and a base (a falling number: "failed" if it were judged)
    cid = _file(min_n=3)
    LRN.daily(now=NOW + 2 * DAY); r = _row(cid)
    assert r["verdict"] == "" and r["extended"] == iso(NOW + 2 * DAY)
    LRN.daily(now=parse_iso(r["due"]) + DAY)
    assert _row(cid)["verdict"] == "unanswered"


def test_one_extension_then_unanswered():
    R.update(n=0, value=None, base=None)
    cid = _file()
    LRN.daily(now=NOW + 2 * DAY); r = _row(cid)
    assert r["verdict"] == "" and parse_iso(r["due"]) == NOW + 2 * DAY + dt.timedelta(days=int(core.DEFAULTS["DOCKET_EXTEND_DAYS"][0]))
    LRN.daily(now=NOW + 10 * DAY); assert _row(cid)["verdict"] == "" and R["calls"] == 1             # not due again before the extension's day
    LRN.daily(now=parse_iso(r["due"])); r = _row(cid)
    assert r["verdict"] == "unanswered" and R["calls"] == 2 and r["extended"] == iso(NOW + 2 * DAY)


def test_a_reading_outside_the_table_is_refused():
    with pytest.raises(LRN.LearnError, match="no reading 'nope': a case needs a reading of the table"): _file(reading="nope")
    for kw in ({"kind": "rumour"}, {"direction": "flat"}, {"min_n": 0}):
        with pytest.raises(LRN.LearnError): _file(**kw)
    with pytest.raises(LRN.LearnError): LRN.file("arm", "r1", "c", "likes", "up", "fixed", 3, NOW + DAY, now=NOW)
    assert store().rows("Docket") == []


def test_a_tie_is_failed():
    R.update(value=1.0, base=1.0)
    down, up = _file(ref="d", direction="down"), _file(ref="u", direction="up")
    LRN.daily(now=NOW + 2 * DAY)
    assert _row(down)["verdict"] == "failed" and _row(up)["verdict"] == "failed"


def test_a_down_claim_is_held_when_the_number_falls():
    R.update(value=0.5, base=1.0); fell = _file(ref="fell", direction="down")
    LRN.daily(now=NOW + 2 * DAY); assert _row(fell)["verdict"] == "held"
    R.update(value=2.0, base=1.0); rose = _file(ref="rose", direction="down", due=NOW + 3 * DAY)
    LRN.daily(now=NOW + 4 * DAY); assert _row(rose)["verdict"] == "failed"


def test_switched_off_nothing_is_filed_or_heard(monkeypatch):
    cid = _file()
    core.set_setting("LEARN_LOOP_ON", "FALSE")
    assert LRN.daily(now=NOW + 2 * DAY) == {}
    assert R["calls"] == 0 and _row(cid)["verdict"] == "" and not core.S("LEARN_DAILY_AT")
    from whatifs import cli
    calls = []; monkeypatch.setattr(LRN, "daily", lambda *a, **k: calls.append(1))
    cli.learning_catch_up(); assert calls == []                                                    # the production job does not call it either


def test_a_reading_that_raises_does_not_stop_the_other_cases(monkeypatch):
    warns = []; monkeypatch.setattr(LRN, "log", lambda msg, level="INFO": warns.append((level, msg)))
    bad = _file(ref="b", reading="bad"); good = _file(ref="g", due=NOW + 2 * DAY)
    out = LRN.daily(now=NOW + 3 * DAY)
    assert _row(good)["verdict"] == "held" and _row(bad)["verdict"] == "" and int(_row(bad)["tries"]) == 1
    assert out["held"] == 1 and out["errors"] == 1 and any(l == "WARN" and bad in m for l, m in warns)


def test_a_mover_that_failed_is_tried_again_next_pass(monkeypatch):
    warns = []; monkeypatch.setattr(LRN, "log", lambda msg, level="INFO": warns.append((level, msg)))
    calls = []
    def mover(c, st, now):
        calls.append(c["id"])
        if len(calls) == 1: raise RuntimeError("the playbook could not be written")
    monkeypatch.setitem(LRN.MOVERS, "arm", mover)
    cid = _file()
    LRN.daily(now=NOW + 2 * DAY); r = _row(cid)
    assert r["verdict"] == "held" and r["moved"] == "" and int(r["tries"]) == 1                     # unmoved and logged, never swallowed
    assert any(l == "WARN" and cid in m and "playbook could not be written" in m for l, m in warns)
    LRN.daily(now=NOW + 3 * DAY)
    assert calls == [cid, cid] and _row(cid)["moved"] == iso(NOW + 3 * DAY) and R["calls"] == 1     # moved at the next pass; never heard twice


def test_a_case_that_fails_three_passes_is_parked_with_one_problem_memo(monkeypatch):
    def mover(c, st, now): raise RuntimeError("no rule to move")
    monkeypatch.setitem(LRN.MOVERS, "arm", mover)
    moving = _file(ref="m"); reading = _file(ref="r", reading="bad")
    for k in range(3):
        LRN.daily(now=NOW + (2 + k) * DAY)
        if k < 2: assert _row(moving)["moved"] == "" and not _parked_memos()
    m, r = _row(moving), _row(reading)
    assert m["verdict"] == "held" and m["moved"] == "parked " + iso(NOW + 4 * DAY) and int(m["tries"]) == 3       # the verdict is kept
    assert r["verdict"] == "unanswered" and r["moved"].startswith("parked") and "this reading always breaks" in r["why"]
    memos = _parked_memos(); assert len(memos) == 2 and all(x["to_depts"] == ["D1"] for x in memos)
    assert {x["dedupe_key"] for x in memos} == {f"learn|parked|{moving}", f"learn|parked|{reading}"}


def test_a_parked_case_is_not_tried_again_and_writes_no_second_memo(monkeypatch):
    calls = []
    def mover(c, st, now): calls.append(1); raise RuntimeError("no rule to move")
    monkeypatch.setitem(LRN.MOVERS, "arm", mover)
    cid = _file()
    for k in range(6): LRN.daily(now=NOW + (2 + k) * DAY)
    assert len(calls) == 3 and _row(cid)["moved"] == "parked " + iso(NOW + 4 * DAY) and len(_parked_memos()) == 1
    LRN.park(_row(cid), "again", now=NOW + 9 * DAY); assert len(_parked_memos()) == 1
    store().update("Docket", "id", cid, {"moved": "", "tries": ""})                                 # freed by hand: tried again
    LRN.daily(now=NOW + 10 * DAY); assert len(calls) == 4


def test_a_ref_that_cannot_be_filed_has_a_parked_case():
    try: LRN.file("arm", "rule-7", "a claim with no metric", "likes", "up", "fixed", 3, NOW + DAY, now=NOW); raise AssertionError("filed")
    except LRN.LearnError as e:
        LRN.park({"id": LRN.case_id("arm", "rule-7", "fixed"), "kind": "arm", "ref": "rule-7", "claim": "a claim with no metric"}, e, now=NOW)
    rows = store().rows("Docket"); assert len(rows) == 1; r = rows[0]
    assert (r["id"], r["kind"], r["ref"], r["filed"], r["claim"]) == (LRN.case_id("arm", "rule-7", "fixed"), "arm", "rule-7", iso(NOW), "a claim with no metric")
    assert r["metric"] == r["due"] == r["reading"] == "" and r["verdict"] == "unanswered" and r["moved"].startswith("parked") and "likes" in r["why"]
    LRN.park({"id": r["id"], "kind": "arm", "ref": "rule-7", "claim": "x"}, "again", now=NOW + DAY)
    assert len(store().rows("Docket")) == 1 and len(_parked_memos()) == 1                         # parked once
    LRN.daily(now=NOW + 5 * DAY); assert R["calls"] == 0                                           # in neither list of daily


def test_a_late_daily_pass_is_run_by_the_production_job_before_the_gate(monkeypatch):
    from whatifs import cli
    monkeypatch.setattr(core, "now_utc", lambda: NOW)
    calls = []; monkeypatch.setattr(LRN, "daily", lambda *a, **k: calls.append(1))
    core.set_setting("LEARN_DAILY_AT", iso(NOW - dt.timedelta(hours=27))); cli.learning_catch_up(); assert calls == [1]
    core.set_setting("LEARN_DAILY_AT", ""); cli.learning_catch_up(); assert calls == [1, 1]                       # never ran: late
    core.set_setting("LEARN_DAILY_AT", iso(NOW - dt.timedelta(hours=25))); cli.learning_catch_up(); assert calls == [1, 1]
    def boom(*a, **k): raise RuntimeError("the pass broke")
    warns = []; monkeypatch.setattr(LRN, "daily", boom); monkeypatch.setattr(cli, "log", lambda msg, level="INFO": warns.append((level, msg)))
    core.set_setting("LEARN_DAILY_AT", ""); cli.learning_catch_up()                                              # never stops the production
    assert any(l == "WARN" and "the pass broke" in m for l, m in warns)
    src = open(os.path.join(os.path.dirname(cli.__file__), "cli.py"), encoding="utf-8").read(); b = src.index('elif cmd == "produce":')
    assert b < src.index("strategy_catch_up()", b) < src.index("learning_catch_up()", b) < src.index("produce(slot)", b)    # before the script gate


def test_the_daily_pass_writes_its_time_last_and_a_pass_that_raises_writes_none(monkeypatch):
    _file(); LRN.daily(now=NOW + 2 * DAY); assert core.S("LEARN_DAILY_AT") == iso(NOW + 2 * DAY)
    monkeypatch.setattr(LRN, "windows", lambda st, now: (_ for _ in ()).throw(RuntimeError("windows broke")))
    with pytest.raises(RuntimeError): LRN.daily(now=NOW + 3 * DAY)
    assert core.S("LEARN_DAILY_AT") == iso(NOW + 2 * DAY)
    from whatifs import brain
    core.set_setting("BRAIN_ON", "TRUE"); monkeypatch.setattr(LRN, "daily", lambda now=None: "ran")
    for n in ("ingest_shorts", "update_library", "score_forecasts"): monkeypatch.setattr(brain, n, lambda *a, **k: None)
    assert brain.daily(now=NOW)["learning"] == "ran"                                               # the learning job's last named step


def test_one_bad_daily_step_never_stops_the_others(monkeypatch):
    """RUL-MU2fix 14: a council step that raises never stops the others: the due case is still heard, the first error is raised after them and the pass is not stamped (CR-MU2fix 2)."""
    def boom(st, now): raise RuntimeError("the council step broke")
    monkeypatch.setattr(LRN, "file_council", boom)
    ran = []; monkeypatch.setattr(LRN, "early", lambda st, now: ran.append(1) or 0)      # reader TG 1: a step AFTER the failing one still runs
    cid = _file()
    with pytest.raises(RuntimeError, match="the council step broke"): LRN.daily(now=NOW + 2 * DAY)      # CR-MU2fix 2: the first step error is raised after the cases are heard
    assert ran == [1]
    assert _row(cid)["verdict"] == "held" and core.S("LEARN_DAILY_AT") != iso(NOW + 2 * DAY)            # the pass is not stamped: the catch-up runs it again


def test_the_first_step_error_is_the_one_raised(monkeypatch):
    """CR-MU2fixc (reader TG 5): two steps raise (council, then windows) -> the FIRST error is raised, never the last."""
    monkeypatch.setattr(LRN, "file_council", lambda st, now: (_ for _ in ()).throw(RuntimeError("the council step broke")))
    monkeypatch.setattr(LRN, "windows", lambda st, now: (_ for _ in ()).throw(RuntimeError("windows broke")))
    with pytest.raises(RuntimeError, match="the council step broke"): LRN.daily(now=NOW + 2 * DAY)


def test_a_windows_step_that_raises_never_stops_the_hearing_and_is_not_stamped(monkeypatch):
    """CR-MU2fix 2 (reader TG 4): the windows step raises -> the due case is still heard, the error reaches the caller, LEARN_DAILY_AT stays."""
    monkeypatch.setattr(LRN, "windows", lambda st, now: (_ for _ in ()).throw(RuntimeError("windows broke")))
    cid = _file()
    with pytest.raises(RuntimeError, match="windows broke"): LRN.daily(now=NOW + 2 * DAY)
    assert _row(cid)["verdict"] == "held" and core.S("LEARN_DAILY_AT") != iso(NOW + 2 * DAY)
