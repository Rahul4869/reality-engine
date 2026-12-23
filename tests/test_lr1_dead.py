"""A DEAD SHORT IS CLOSED (the last rows, order 1, 23 Dec 2026). A Short whose machine died kept the word MAKING for ever and stood on his page. The first tick after it asks GitHub whether
that run is over, closes the row as failed and says it in one line of the weekly mail; a run that still goes on is never touched. Offline: GitHub is the test's own."""
import datetime as dt

import pytest

from whatifs import core, digests as DGS, manage as MG, shorts2 as SH

NOW = dt.datetime(2026, 12, 23, 6, 0, tzinfo=dt.timezone.utc)
P = "What if the Moon came home?"


def _row(sid="SH1", h=2.0, run="77", **k):
    core.store().append("Specials", [dict({"ts": core.iso(NOW - dt.timedelta(hours=h)), "id": sid, "kind": "short", "status": SH.MAKING, "premise": P, "title": "The Moon Came Home", "run": run}, **k)])


def _status(sid="SH1"): return next(r["status"] for r in core.store().rows("Specials") if r["id"] == sid)


@pytest.fixture
def hub(monkeypatch):
    """GitHub's answer for a run: {id: status}; an id it does not hold answers 404; hub["down"] = no answer."""
    box = {"asked": []}
    def gh(path):
        box["asked"].append(path)
        if box.get("down"): raise RuntimeError("GitHub answered 503 to /actions/runs")
        rid = path.rsplit("/", 1)[1]
        if rid not in box: raise RuntimeError("GitHub answered 404 to /actions/runs")
        return {"id": rid, "status": box[rid]}
    monkeypatch.setattr(MG, "_gh", gh); return box


def test_a_short_whose_run_is_over_is_closed_its_topic_is_free_and_the_mail_says_it(hub):
    _row(); hub["77"] = "completed"; assert SH.close_dead(NOW) == ["SH1"] and _status().startswith("FAILED (its machine died")
    made, dropped = SH._spent_premises(); assert P.lower() not in made | dropped and not [r for r in core.store().rows("Owner_Actions")]      # its topic is free, no card
    line, = SH.dead_line(NOW); assert "The Moon Came Home" in line and "closed" in line and SH.dead_line(NOW + dt.timedelta(days=8)) == []
    hub["asked"].clear(); assert SH.close_dead(NOW) == [] and hub["asked"] == []                     # closed once; nothing is asked when nothing is open


def test_a_run_that_still_goes_on_is_never_touched_however_old(hub):
    _row(h=5); hub["77"] = "in_progress"; assert SH.close_dead(NOW) == [] and _status() == SH.MAKING
    _row("SH2", h=0.5, run="78"); hub["78"] = "completed"; hub["asked"].clear(); assert SH.close_dead(NOW) == [] and _status("SH2") == SH.MAKING and not [a for a in hub["asked"] if "78" in a]      # inside a maker's hour nothing is asked


def test_a_run_github_does_not_know_any_more_is_over_and_no_answer_waits_a_day(hub):
    _row(); assert SH.close_dead(NOW) == ["SH1"]                                                      # 404: the run is gone
    _row("SH3", run="79"); hub["down"] = True; assert SH.close_dead(NOW) == [] and SH.close_dead(NOW + dt.timedelta(hours=23)) == ["SH3"]      # no answer: asked again at every tick; GitHub ends any job after 6 hours, so after a day the clock is enough
    _row("SH4", run=""); assert SH.close_dead(NOW) == [] and SH.close_dead(NOW + dt.timedelta(hours=23)) == ["SH4"]      # a row of before the column


def test_a_short_that_ended_is_never_reopened(hub):
    for i, s in enumerate(("POSTED", "HELD (short_open)", "FAILED (KeyError)", SH.VOICE_WAITING + " (voiced again in 1 h)")): _row(f"SHX{i}", h=50, status=s)
    assert SH.close_dead(NOW) == [] and hub["asked"] == []


def test_the_run_stands_on_the_row_and_the_live_callers(monkeypatch):
    import inspect
    assert core.TABS["Specials"][-1] == "run" and '"run": env("GITHUB_RUN_ID")' in inspect.getsource(SH.run)
    src = inspect.getsource(MG.tick); assert src.index("SH1.close_dead()") < src.index("if paused():")      # in a pause too: the trial Short is made in one
    assert "SH.dead_line" in inspect.getsource(DGS)
