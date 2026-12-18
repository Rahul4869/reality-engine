"""STAGE 1 D12 - THE JOINS with job 26's door (whatifs/publicdoor.py, T12): the film judge's check proves the judge for ONE form and for the judge
as it is NOW, so the question a Short asks before any paid call reads the row of its OWN form (Feature_Ledger: stage public_door, feature
judge_calibrated, episode_id JUDGE-<form>) and takes a pass only for the judge's current version. Fake mode, no keys, no network."""
import pytest
from whatifs import core, publicdoor as PD, shorts2 as SH
from tests.test_s1d_clips import _d_run
from tests.test_s1d_look import _rows, calibrated


class Reached(BaseException):
    """Raised by the first step after the questions (never swallowed by an `except Exception`): reaching it = the Short was started."""


def _told(key): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == key]


def test_judge_ready_needs_the_current_version(monkeypatch):
    monkeypatch.setattr(PD, "_judge_version", lambda: "v2")                          # the judge as it is now
    assert PD.judge_ready("D") == (False, "the film judge is not calibrated for form D yet")      # never checked
    calibrated("A"); ok, why = PD.judge_ready("D")
    assert not ok and "form D" in why and PD.judge_ready("A")[0]                     # another form's pass is not form D's
    calibrated("D", version="v1"); assert PD.judge_ready("D") == (False, "the film judge changed since its last calibration")      # a pass of the judge as it WAS
    calibrated("D"); assert PD.judge_ready("D")[0] is True
    calibrated("A", status="fail"); assert PD.judge_ready("D")[0] and not PD.judge_ready("A")[0]      # a later fail of another form does not take D's pass
    calibrated("D", status="fail"); assert PD.judge_ready("D")[0] is False           # the newest row of its OWN form decides
    calibrated("D"); assert PD.judge_ready("D")[0]
    monkeypatch.setattr(PD, "_judge_version", lambda: "v3"); assert PD.judge_ready("D")[0] is False   # the judge changed after its check: unproven again
    assert PD.judge_ready()[0] is False                                              # asked without a form: the newest row of any form, as job 26 typed it


def test_a_short_asks_the_judge_of_its_own_form_before_any_paid_call(monkeypatch, tmp_path, setting):
    _d_run(monkeypatch, tmp_path, setting, judge=None)                               # form D can be made (its sheet filed); no judge is planted
    calibrated("A")                                                                  # a judge is calibrated - for another form: the first question says yes
    for _ in range(3): r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHD12J")
    assert r == {"ok": False, "skipped": "judge_void", "why": "the film judge is not calibrated for form D yet"}, r
    assert not [x for x in core.store().rows("Specials") if x.get("id") == "SHD12J"] and not _rows("SHD12J")      # not started: no record, nothing spent
    told = _told(PD.VOID_KEY + "|D"); assert len(told) == 1 and told[0]["status"] != "ANSWERED" and not _told(PD.VOID_KEY)      # told once, in words true of a Short
    assert "No Short" in str(told[0]) and "or video" not in str(told[0])
    calibrated("D"); monkeypatch.setattr(SH, "est_inr", lambda fmt: (_ for _ in ()).throw(Reached(fmt)))
    with pytest.raises(Reached): SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHD12J")      # the judge of form D is ready: the Short is started
    assert _told(PD.VOID_KEY + "|D")[0]["status"] == "ANSWERED"                      # and the line he was sent is closed by the point that saw it
    setting("SHORT_SHEET_FILE", ""); calibrated("D", status="fail"); calibrated("A")  # form D cannot be made AND its judge is not ready: the cells are said first,
    r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHD12K"); assert r["skipped"] == "form_d", r      # he is told nothing about the judge for a Short that could not be made anyway
    assert len(_told(PD.VOID_KEY + "|D")) == 1


def test_row_ds_pace_is_read_from_the_judges_table(monkeypatch):
    """JOB 30 E2: the pace a form-D plan is held to is the film judge's own table (filmjudge.GATES), read when asked - the row keeps no copy of it."""
    from whatifs import filmjudge as FJ, formats as FMT, shortab as AB
    G, p = FJ.GATES, FMT.pace("D")
    assert (p["median_s"], p["longest_s"], p["first_s"], p["last_s"], p["third_per_10s"]) == (G["median_shot_s"], G["longest_shot_s"][1], G["first_change_s"][1], G["last_shot_s"][1], G["third_rate_per_10s"][0])
    assert set(FMT.SHORTS["D"]["pace"]) == {"explain"} and p["explain"] == FMT.SHORTS["D"]["pace"]["explain"]      # the row's own number is the one the judge's table does not hold
    assert FMT.pace("A") == {} and FMT.pace("nope") == {}                                                        # a form without a pace of its own
    pl = {"seconds": 60.0, "shots": [{"start": 1.5 * i, "end": 1.5 * (i + 1), "figure": False} for i in range(40)]}
    assert AB.pace_report(pl, "D")["problems"] == [] and len(AB.paced([{"start": 0.0, "end": 60.0, "figure": False}], "D", 60.0)) >= 1
    monkeypatch.setitem(FJ.GATES, "median_shot_s", (1.0, 1.4))                                                   # the judge's table moves: the plan's measure moves with it, with no edit here
    assert FMT.pace("D")["median_s"] == (1.0, 1.4) and any("the median shot is 1.5 s (1 to 1.4 s)" in x for x in AB.pace_report(pl, "D")["problems"])
    monkeypatch.setitem(FJ.GATES, "longest_shot_s", (None, 1.2)); assert any("one shot stays 1.5 s (at most 1.2 s)" in x for x in AB.pace_report(pl, "D")["problems"])
