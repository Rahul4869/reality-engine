"""STAGE 1 D11 - THE FILM JUDGE'S LINE on the dashboard (whatifs/dash.py: _judge_line, on the Videos card): what the judge's last check found, read
from THE ROW the check writes on Feature_Ledger (stage public_door, feature judge_calibrated, episode_id JUDGE-<form>) - never a number that is not on
the row, never "posted only if it passes". Fake mode, no keys, no network."""
import html, json, pathlib, shutil, subprocess, pytest
from whatifs import core, dash as DS

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHECKED = "Film judge: checked on {date}: it ranked {k} of {n} top Shorts above the weaker Shorts of their own channels and failed every film of ours you turned down."
NOT_YET = "Film judge: not yet trusted ({why}). Nothing new is made or posted until it is; Shorts not made are made up within the month."
MARKS = {"M1": "6/6", "M2": "3/3", "M3": "9/10 planted, 10/10 clean", "M4": "6/6 tops, 4/4 figure, 1/1 design", "M5": "7/8 (8 readable)", "M6": "18/18 order, 10/10 agree"}


def _row(ts, status, marks=MARKS, form="D", feature="judge_calibrated", stage="public_door", **ev):
    """THE ROW as the judge's check writes it (DUET/STAGE1/PLAN.md, THE ROW): its version is the judge's own (filmjudge.version())."""
    from whatifs import filmjudge as FJ
    core.store().append("Feature_Ledger", [{"ts": ts, "episode_id": f"JUDGE-{form}", "stage": stage, "feature": feature, "status": status, "promise": "",
                                            "evidence": json.dumps(dict({"form": form, "version": FJ.version(), "mark": 6.5, "marks": marks, "rupees": 412.0, "run": "1"}, **ev), sort_keys=True)}])


def test_the_line_says_checked_with_its_numbers(setting, tmp_path):
    setting("STAGE1_FORM_D_ON", "TRUE"); _row("2026-12-19T10:30:00Z", "pass")
    want = CHECKED.format(date="19 Dec", k=7, n=8)
    assert DS._judge_line() == want and DS._videos()["judge"] == want
    snap = json.loads(json.dumps(DS.build_snapshot())); assert snap["videos"]["judge"] == want and DS.unsourced(snap) == []
    _row("2026-12-20T20:00:00Z", "pass", marks=dict(MARKS, M5="8/8 (8 readable)"))                       # the NEWEST row speaks; its day is his day (20:00 UTC is the 21st in India)
    assert DS._judge_line() == CHECKED.format(date="21 Dec", k=8, n=8)
    setting("STAGE1_FORM_D_ON", "FALSE"); assert DS._judge_line() == "" and DS._videos()["judge"] == ""      # stage 1 off: no line, the page as before
    src = (ROOT / "whatifs" / "dash.py").read_text(encoding="utf-8"); assert "only if it passes" not in src and "only if it passes" not in want
    if not shutil.which("node"): pytest.skip("node not installed")
    p = tmp_path / "s.json"; p.write_text(json.dumps(snap), encoding="utf-8")                              # HIS PAGE draws the line on the Videos card, under the month's two counts
    run = subprocess.run(["node", "mission_control/render_check.mjs", "mission_control/mission_control.html", str(p), "--dump"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60)
    lines = run.stdout.strip().splitlines(); assert lines and lines[0] == "ALL TABS RENDERED", run.stdout[-600:]
    assert html.escape(want).replace("&#x27;", "&#39;") in json.loads(lines[-1])["videos"]
    snap["videos"]["judge"] = ""; p.write_text(json.dumps(snap), encoding="utf-8")
    run = subprocess.run(["node", "mission_control/render_check.mjs", "mission_control/mission_control.html", str(p), "--dump"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert "Film judge" not in json.loads(run.stdout.strip().splitlines()[-1])["videos"]                  # no line, nothing drawn


def test_the_line_says_not_yet_and_why(setting, monkeypatch):
    setting("STAGE1_FORM_D_ON", "TRUE")
    assert DS._judge_line() == NOT_YET.format(why="it has not been checked yet")                        # no row at all
    _row("2026-12-19T10:30:00Z", "pass", form="A"); _row("2026-12-19T10:31:00Z", "pass", feature="judged"); _row("2026-12-19T10:32:00Z", "pass", stage="short_file")
    assert DS._judge_line() == NOT_YET.format(why="it has not been checked yet")                        # another form's row, another feature's, another stage's: not this judge's check
    _row("2026-12-19T10:40:00Z", "fail", why="M5: 6/8"); failed = NOT_YET.format(why="its check on 19 Dec did not pass")
    assert DS._judge_line() == failed and DS._videos()["judge"] == failed and "M5" not in failed       # plain words: the row's own code never reaches his page
    _row("2026-12-19T11:00:00Z", "pass"); assert DS._judge_line().startswith("Film judge: checked on 19 Dec: it ranked 7 of 8 ")
    _row("2026-12-19T12:00:00Z", "fail"); assert DS._judge_line() == failed                              # a later check that failed: the earlier pass no longer stands
    _row("2026-12-19T13:00:00Z", "pass", marks={"M1": "6/6"})                                            # a pass whose numbers are not on the row: no number is made up
    assert DS._judge_line() == NOT_YET.format(why="its check on 19 Dec left no numbers to read")
    _row("2026-12-19T14:00:00Z", "PASS "); assert DS._judge_line().startswith("Film judge: checked on 19 Dec: it ranked 7 of 8 ")      # D12: a status is read as the DOOR reads it (case and spaces aside) - the page and the door never disagree
    from whatifs import publicdoor as PD                                                                # D12: the page asks the door's own question - a pass counts for the judge as it is NOW
    assert PD.judge_ready("D")[0] is True
    monkeypatch.setattr(PD, "_judge_version", lambda: "a-newer-judge"); assert PD.judge_ready("D")[0] is False
    changed = NOT_YET.format(why="the judge has changed since its check on 19 Dec"); assert DS._judge_line() == changed and DS._videos()["judge"] == changed
    _row("2026-12-21T05:00:00Z", "pass", version="a-newer-judge"); assert DS._judge_line().startswith("Film judge: checked on 21 Dec: it ranked 7 of 8 ")
    def boom(tab): raise RuntimeError("the Sheet did not answer")
    monkeypatch.setattr(core.store(), "rows", boom)
    assert DS._judge_line() == ""                                                                        # the record could not be read: no claim either way, and the page still draws
