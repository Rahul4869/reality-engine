"""STAGE 1 D11 - THE FILM JUDGE'S LINE on the dashboard (whatifs/dash.py: _judge_line, on the Videos card): what the judge's last check found, read
from THE ROW the check writes on Feature_Ledger (stage public_door, feature judge_calibrated, episode_id JUDGE-<form>) - never a number that is not on
the row, never "posted only if it passes". Fake mode, no keys, no network.
JOB 34 Z5 (the desk on 19 Dec 2026, after job 33): the door is M1, M2, M3, M4, M6 and M7. On a pass the line says THE DOOR's sentence, from M7 (the tops
above the known flops, k of n comparisons). It claims PICKING (M5: a channel's hit above the same channel's flop) only when the row's own evidence key
"picking" is "pass" - never from M5's numbers alone.
JOB 36 item 3 (c), MOVED BY JOB 35's mend 1 (job 35 took M7 from the door to picking; a set sized without picking's looks writes M7 "0/48"): the door's
sentence is read from M6 - the pro chosen beside our rejected films, k of n comparisons. It was M7: "it placed the top Shorts above the known flops in
44 of 48 comparisons".
MOVED BY main's judge fix (PR #27, merged into stage 1 by JOB 36): a pair of a rejected film and a pro Short, seen in both orders, is ONE decision, and M6
now reads "k/n pairs to the pro, x to ours, a/b orders agree". The line says k of n pairs; it said "the pro was chosen ... in k of n comparisons" from
M6 "k/n pro chosen"."""
import html, json, pathlib, shutil, subprocess, pytest
from whatifs import core, dash as DS

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHECKED = "Film judge: checked on {date}: beside our rejected films it chose the pro Short in {k} of {n} pairs, each pair seen in both orders, and it failed every film of ours you turned down."
PICKING = " It also ranked {k} of {n} top Shorts above the weaker Shorts of their own channels."
NOT_YET = "Film judge: not yet trusted ({why}). No new Short is made or posted until it is; Shorts not made are made up within the month."
MARKS = {"M1": "6/6", "M2": "3/3", "M3": "9/10 planted, 10/10 clean", "M4": "6/6 tops, 4/4 figure, 1/1 design", "M5": "7/8 (8 readable)", "M6": "11/12 pairs to the pro, 0 to ours, 10/12 orders agree", "M7": "0/48 tops above flops"}


def _row(ts, status, marks=MARKS, form="D", feature="judge_calibrated", stage="public_door", **ev):
    """THE ROW as the judge's check writes it (DUET/STAGE1/PLAN.md, THE ROW): its version is the judge's own (filmjudge.version())."""
    from whatifs import filmjudge as FJ
    core.store().append("Feature_Ledger", [{"ts": ts, "episode_id": f"JUDGE-{form}", "stage": stage, "feature": feature, "status": status, "promise": "",
                                            "evidence": json.dumps(dict({"form": form, "version": FJ.version(), "mark": 6.5, "marks": marks, "rupees": 412.0, "run": "1"}, **ev), sort_keys=True)}])
    if (stage, feature) == ("public_door", "judge_calibrated"):          # JOB 39 (the M4 caller patch): the door also needs a passing design row beside this door version (filmjudge.design_ready)
        from tests.test_s1d_look import design_proven; design_proven(form, ev.get("version") or FJ.version())


def test_the_line_says_checked_with_its_numbers(setting, tmp_path):
    setting("STAGE1_FORM_D_ON", "TRUE"); _row("2026-12-19T10:30:00Z", "pass")
    want = CHECKED.format(date="19 Dec", k=11, n=12)
    assert DS._judge_line() == want and DS._videos()["judge"] == want and "0 of 48" not in want          # M7's numbers (0/48 when picking's looks were not bought) never reach the page as the door's
    snap = json.loads(json.dumps(DS.build_snapshot())); assert snap["videos"]["judge"] == want and DS.unsourced(snap) == []
    _row("2026-12-20T20:00:00Z", "pass", marks=dict(MARKS, M6="23/24 pairs to the pro, 0 to ours, 22/24 orders agree"))                # the NEWEST row speaks; its day is his day (20:00 UTC is the 21st in India)
    assert DS._judge_line() == CHECKED.format(date="21 Dec", k=23, n=24)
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
    _row("2026-12-19T11:00:00Z", "pass"); assert DS._judge_line() == CHECKED.format(date="19 Dec", k=11, n=12)
    _row("2026-12-19T12:00:00Z", "fail"); assert DS._judge_line() == failed                              # a later check that failed: the earlier pass no longer stands
    _row("2026-12-19T13:00:00Z", "pass", marks={"M1": "6/6"})                                            # a pass whose numbers are not on the row: no number is made up
    assert DS._judge_line() == NOT_YET.format(why="its check on 19 Dec left no numbers to read")
    _row("2026-12-19T13:30:00Z", "pass", marks={k: v for k, v in MARKS.items() if k != "M6"}, picking="pass")      # the door's own number (M6) is not on the row - M5's and M7's are never said in its place
    assert DS._judge_line() == NOT_YET.format(why="its check on 19 Dec left no numbers to read")
    _row("2026-12-19T13:40:00Z", "pass", marks=dict(MARKS, M6="18/18 order, 10/10 agree", M7="44/48 tops above flops"))      # an M6 that is not the pairwise mark's own words (as rows before job 35 wrote it) is not read as one
    assert DS._judge_line() == NOT_YET.format(why="its check on 19 Dec left no numbers to read")
    _row("2026-12-19T14:00:00Z", "PASS "); assert DS._judge_line() == CHECKED.format(date="19 Dec", k=11, n=12)      # D12: a status is read as the DOOR reads it (case and spaces aside) - the page and the door never disagree
    from whatifs import publicdoor as PD                                                                # D12: the page asks the door's own question - a pass counts for the judge as it is NOW
    assert PD.judge_ready("D")[0] is True
    monkeypatch.setattr(PD, "_judge_version", lambda: "a-newer-judge"); assert PD.judge_ready("D")[0] is False
    from whatifs import filmjudge as FJ; monkeypatch.setattr(FJ, "version", lambda: PD._judge_version())      # JOB 39: the design row's reader (filmjudge.design_ready) asks the same judge
    changed = NOT_YET.format(why="the judge has changed since its check on 19 Dec"); assert DS._judge_line() == changed and DS._videos()["judge"] == changed
    _row("2026-12-21T05:00:00Z", "pass", version="a-newer-judge"); assert DS._judge_line() == CHECKED.format(date="21 Dec", k=11, n=12)
    def boom(tab): raise RuntimeError("the Sheet did not answer")
    monkeypatch.setattr(core.store(), "rows", boom)
    assert DS._judge_line() == ""                                                                        # the record could not be read: no claim either way, and the page still draws


def test_picking_is_claimed_only_when_the_row_itself_says_pass(setting):
    """JOB 34 Z5: 'ranked k of n ... their own channels' is PICKING (M5). The door does not read it (job 33), so the line says it only when the row's
    evidence key "picking" is "pass" - not when the key is absent, "fail" or any other word, whatever M5's own numbers read; and never a number that
    is not on the row."""
    setting("STAGE1_FORM_D_ON", "TRUE"); door = CHECKED.format(date="19 Dec", k=11, n=12)
    _row("2026-12-19T10:00:00Z", "pass", marks=dict(MARKS, M5="8/8 (8 readable)")); assert DS._judge_line() == door          # no key on the row: no claim, although M5 reads 8 of 8
    for i, word in enumerate(("fail", "", "PASS", "yes", None, True)):
        _row(f"2026-12-19T10:{10 + i}:00Z", "pass", marks=dict(MARKS, M5="8/8 (8 readable)"), picking=word)
        line = DS._judge_line(); assert line == door and "their own channels" not in line and "ranked" not in line, (word, line)
    _row("2026-12-19T11:00:00Z", "pass", picking="pass"); both = door + PICKING.format(k=7, n=8)
    assert DS._judge_line() == both and DS._videos()["judge"] == both                                     # the row says pass: the door's sentence, then picking with the row's own two numbers
    _row("2026-12-19T11:10:00Z", "pass", marks={k: v for k, v in MARKS.items() if k != "M5"}, picking="pass"); assert DS._judge_line() == door      # pass, but no numbers of it on the row: none is made up
    _row("2026-12-19T11:20:00Z", "fail", picking="pass"); assert "their own channels" not in DS._judge_line() and "not yet trusted" in DS._judge_line()      # the door failed: nothing is claimed


def test_the_line_says_the_design_look_is_not_proven_in_its_own_words(setting):
    """JOB 39 (the M4 caller patch): the door is the door row AND a passing design row. A passing door row with no design row is not trusted, and the line
    says why in the design look's own words - never that the judge has changed; a door row that failed on M4's design part alone is the door once its
    design row passes."""
    from whatifs import filmjudge as FJ
    setting("STAGE1_FORM_D_ON", "TRUE")
    core.store().append("Feature_Ledger", [{"ts": "2026-12-19T10:30:00Z", "episode_id": "JUDGE-D", "stage": "public_door", "feature": "judge_calibrated", "status": "pass", "promise": "",
                                            "evidence": json.dumps({"form": "D", "version": FJ.version(), "mark": 6.5, "marks": MARKS, "rupees": 412.0, "run": "1"}, sort_keys=True)}])
    assert DS._judge_line() == NOT_YET.format(why="the stills look is not proven yet")          # MOVED BY JOB 45 (M4 moved to the stills): the door wants a stills proof row; it said "the design look is not proven yet"
    from tests.test_s1d_look import design_proven; design_proven("D")
    assert DS._judge_line() == CHECKED.format(date="19 Dec", k=11, n=12)
