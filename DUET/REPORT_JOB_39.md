DUET JOB 39 - REPORT (stage 1 catch-up: main's newest judge fixes into stage 1)
Written 20 Dec 2026 by the Duet chat that ran JOB_39.md. Branch desk/stage1-finish-19dec (PR #28 -> main). Nothing was merged; nothing was pushed to main;
no workflow was started by hand; nothing in proving/ or shim/ was touched.

MAIN MERGED
- origin/main 2daa849 (Merge pull request #30), 6 commits past stage 1's last merge 2f10394: PRs #29 (0cc7114) and #30 (f974e1f, fe5fe2d, 95a2469).
- PR #31 ("Design run: its own six frame-checked clean tops, bound Rs 125") was still OPEN when this job started (checked 20 Dec 02:25 UTC): NOT merged here.

STEP 1 - THE MERGE (commit be370ef)
- One textual conflict: whatifs/filmjudge.py, at the end of the file. Main appended the design-only run (write_design_row, _stop_design,
  _tell_design, calibrate_design, _design_look_line, _design_paid, _cli); stage 1 had appended the live judge (LIVE_* constants, film_verdict).
  Resolution: main's block taken AS IT IS, stage 1's live judge kept after it (main has no film_verdict; the caller patch needs it).
- Everything else in filmjudge.py merged without a conflict: stage 1's episode= plumbing in _asked/look/pair_look and the live-copy rule in
  _fake_pair stay. version() and design_version() read the same on the merged tree as on main: 6c6385c10ac3 and 1bcb91a99aba (checked on both
  trees). GATES, BAR and the questions are main's.
- .github/workflows/calibrate.yml merged without a conflict: main's text plus stage 1's own topic-gate step (continue-on-error) before the judge's step.
- tests/test_m4_design_look.py and DUET/M4_CALLER_PATCH_19DEC.diff came in from main unchanged.

STEP 2 - THE M4 CALLER PATCH (commit 62b99aa)
- publicdoor.judge_ready: the patch's hunk applied as written.
- filmjudge.film_verdict: the patch's hunk did not apply (stage 1's film_verdict was rebuilt round the publish gate by JOB 36). Re-anchored by
  hand, same rule: the design look (design_look) is asked only of a Short whose rows settled a yes AND whose pair choice passed (every other
  look passed), twice, and a third time where the two differ (settled). A settled yes fails the film ("the design changes between shots (a thing
  is redrawn)"); a void design look, or two that differ with no settling third, is a try that ended void (TRIED, counted toward LIVE_TRIES) - never
  a pass on a coin.
- LIVE_DESIGN = LIVE_LOOKS + 1 = 3 names the most design looks a film buys. The money door before any look (the "most" the month's production
  money must hold) now counts them too: it promised "the most all of them can cost", and without them it was short by 3 looks.
- Tests and the rehearsal that plant a calibrated door now also plant a passing design row (tests/test_s1d_look.design_proven, used by
  calibrated(); the fixtures in test_m9_public_door, test_m_t1b_scene_mend, test_v12_afb_bowner, test_qc_mend_15dec, test_v12_formats,
  test_m_judge_ready; tools/rehearsal.py's stand-in judge).

STEP 3 - THE DESIGN LOOKS' COST (commit 32afd57)
- Counted from the patched code: at most 3 design looks a Short (LIVE_LOOKS 2, plus 1 third look where the two differ).
- costguard "film_judge" line: 13 -> 16 looks (3 at the Short + 3 design looks, at filmjudge._look_inr, + 10 pair looks at _pair_inr), one line,
  key kept. At Rs 117 a dollar: Rs 52.41 -> Rs 60.45 a Short (+Rs 8.04 = 3 x Rs 2.68). The help desk's Rs 5-7 was inferred; the count from the
  code gives Rs 8.04 at most (the line counts the worst case: the third design look is bought only when the first two differ).
- tests/test_s1d_joins.py pins n == 16 and the new figure (Rs 60.0 to 60.9).

STEP 4 - WHAT THE MERGE AND STEPS 2-3 BROKE, AND THE MENDS (commits 488e563, 88b0bd4, 5b467b0)
- publicdoor.judge_ready() asked WITHOUT a form (the first question of every paid start, job 26) passed form D to design_ready (the patch's
  "form or 'D'"), so a judge calibrated only for another form said no to that first question (tests/test_s1d_joins.py
  test_a_short_asks_the_judge_of_its_own_form_before_any_paid_call). It now asks the design row of the form whose door row it read (the newest
  of any form, as job 26 typed it), form D only when that row names none.
- whatifs/dash.py, the film judge's line on his page: with the door needing the design row, a passing door row with no passing design row was
  said to him as "the judge has changed since its check" - untrue. The line now gives the design look's own reason in plain words ("the design
  look is not proven yet" / "...newest proof did not pass" / "...changed since its proof"), and a door row that failed on M4's design part alone
  counts as passed once its design row passed, as the door reads it. New test (proved both ways: red on the old dash.py, green on the new):
  tests/test_s1d_dash.py test_the_line_says_the_design_look_is_not_proven_in_its_own_words.
- Test plants: tests/test_s1d_dash.py and tests/test_job_imports.py plant the design row beside their door rows; tests/test_s1d_joins.py's two
  tests that monkeypatch publicdoor._judge_version also point filmjudge.version at it (design_ready asks filmjudge.version itself).
- Money pins MOVED BY JOB 39 (the 3 design looks a form-D Short): tests/test_s1d_joins.py the money door's worst case for a 60 s Short Rs 200-203
  -> Rs 242-245 (about Rs 244 at Rs 117 a dollar); tests/test_s1z_fit.py December need 11,280 -> 11,380, February 10,430 -> 10,520, January
  17,440 -> 17,660, and the gaps in his lines (Dec Rs 3,504/2,194 -> 3,601/2,290; Jan Rs 6,724/4,150 -> 6,941/4,367). All still fit where they fit.

TESTS AND CHECKS (run locally, WI_FAKE=1, from the repo root; Python 3.13 here, checks.yml uses 3.11)
Locally (this machine, Python 3.13.x, 4 cores; packages as checks.yml installs them, skia not installed):
- tests/test_m4_design_look.py: 45 passed, 2 FAILED (see LEFT 1).
- tests/test_s1d_joins.py, tests/test_m9_public_door.py, every tests/*judge* file (test_duet20_f3_judged_word.py, test_m_judge_ready.py):
  62 passed, 0 failed (after the mends).
- tests/test_s1d_dash.py 4 passed; tests/test_s1z_fit.py 10 passed; tests/test_job_imports.py 3 passed (after the mends).
- tools/plan_guard.py: PLAN GUARD: GREEN.
- tools/l1_trial.py: rc 0, "L1 TRIAL: winner own" (skia not available here, as the workflow allows).
- Rehearsal: WI_FAKE=1 WI_SMALL=1 WI_WORK=<outside the repo> python -m whatifs.cli rehearsal: rc 0, "REHEARSAL: GREEN", ORG REHEARSAL 14/14;
  tools/ci_report.py rehearsal: "REHEARSAL: GREEN, contract script 11/11 pass; contract final 28/28 pass". The Anton and Inter fonts could not be
  fetched here (this machine's network refuses github.com for other repositories and the CDN), so it ran in the fallback font.
- The whole suite in 6 parts (RE_SHARD i/6, WI_NO_SKIPS=1) was started locally but ran at about a quarter of GitHub's speed; it was stopped at
  about 50% after 2 hours and its summary was lost on the stop. The full run below is GitHub's Checks run of the same suite on the pushed head.
GitHub Checks (workflow Checks, run 50573339990, head 88b0bd4 - the merge and steps 2-3 with the dash and fit mends, before the job-imports mend):
- Plan Guard GREEN; the node dashboard tests passed; unit tests per part (6 machines, Python 3.11):
  part 1: 1127 passed, 1 FAILED (test_m4_design_look test_the_design_set_is_priced_inside_rs_82_44 - LEFT 1); the rehearsal step was then
          skipped by the workflow (it follows a red unit step), so the rehearsal result is the local one above.
  part 2: 1159 passed, 1 FAILED (test_job_imports test_every_job_imports_only_its_own_pip_line: its long video stayed idle without a design
          row) - MENDED in 5b467b0, green here (3 passed).
  part 3: 1100 passed. part 5: 1125 passed.
  part 4: 1109 passed, 1 FAILED (test_m4_design_look test_the_design_bound_is_175_over_the_same_priced_set - LEFT 1).
  part 6: 1118 passed, 1 FAILED (test_m4_pause_owed test_a_room_check_that_breaks_starts_no_long_video_and_writes_a_skipped_row - LEFT 2,
          fails the same on stage 1's head before this job).
  In all: 6738 passed, 4 failed; after the job-imports mend 3 remain, none of them caused by this job's code: 2 are LEFT 1, 1 is LEFT 2.
- The push of this report starts the Checks run again on the final head; expect the same 3 reds until LEFT 1 is decided.

LEFT, WITH ITS REASON
1. tests/test_m4_design_look.py: test_the_design_set_is_priced_inside_rs_82_44 and test_the_design_bound_is_175_over_the_same_priced_set FAIL
   on the merged tree. Main's design run was priced at USD_INR 99; stage 1 moved USD_INR to 117 (JOB 30 E4, GST on a foreign service). At 117
   the sized design set costs Rs 80.44 + Rs 16.94 (one dear look) = Rs 97.38, over the Rs 82.44 those tests pin (it is still inside the run's
   Rs 175 bound). This is the judge's own money and its own tests: the job says take main's text there, and moving a paid run's price pin is not
   a guess to make. NOT changed. The desk decides: re-price the design run at Rs 117 (pins and, if it wants, DESIGN_MOST_INR), or keep the pins
   and read them at the dollar they were written for. PR #31 (open) re-bounds the design run at Rs 125 and may settle this when it merges.
2. tests/test_m4_pause_owed.py test_a_room_check_that_breaks_starts_no_long_video_and_writes_a_skipped_row FAILS on GitHub part 6 and here -
   and it fails the same way on stage 1's head BEFORE this job (841a98c, checked here): long_lost counts 2 lost places where it wants 1 on
   today's date. Not broken by this merge; NOT changed.
3. The design look's order in film_verdict: asked after the rows AND the pair choice passed ("every other look passed", the patch's own words).
   Asking it before the 10 pair looks would save their cost on a film whose design fails, and spend 3 design looks on films the choice fails;
   the desk can move it if it prefers. The cost line counts the worst case either way.
4. PR #28 comment: the job asked for a comment ("ABOUT TO MERGE #28 <sha>"); this chat's GitHub tools do not post comments for it, so the
   job's fallback was used: the last commit's first line is exactly "ABOUT TO MERGE #28".
5. Nothing was merged. No paid run, no workflow started by hand, nothing in proving/ or shim/. tools/rehearsal.py holds one non-ASCII character
   (a rupee sign in a test string, line 811) from before this job; not touched.
