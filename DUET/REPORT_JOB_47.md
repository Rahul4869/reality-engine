DUET JOB 47 REPORT - PR #28 (STAGE 1) CATCHES UP AGAIN, WITH THE DESK'S CALLS ON ITS 3 REDS (20 Dec 2026)

RESULT: all green. Main c8bf56e is merged into desk/stage1-finish-19dec; the three desk calls are done; the whole suite as
checks.yml runs it passed on GitHub on c375bdd (6 of 6 parts, 6,750 tests, 0 failed; Plan Guard, the dashboard tests and the
rehearsal green). No merge of the PR, no paid run, no workflow started by hand. whatifs/filmjudge.py is main's text plus stage 1's
live judge, with no line of this job's in it.

START CONDITION
Job 46's pull request (#35) is MERGED (c8bf56e, 20 Dec). Main's own Checks run on c8bf56e: already_green success (the tree was
tested green on #35's last run). Met.
DUET/START.md is not on duet/queue-20dec; main's DUET/START.md is the build lane of 10 to 17 Dec. DUET/QUEUE_RULES.md (20 Dec)
and this job file were followed.

1. MERGE OF origin/main - commit 88d676b
Main's SHA merged: c8bf56e (it holds #31 cfe8803, #32 03ff925 and job 46's #35). Merge base 2daa849.
Conflicts (2):
- docs/CURRENT/SYSTEM.md: generated. Main's copy taken, then `python tools/gen_docs.py` (1470 settings, 193 modules) and
  committed in the merge. A second gen_docs run leaves no diff.
- tests/test_v12_money.py (test_a_short_whose_real_plan_the_month_cannot_pay_...): MAIN's three lines of job 46 taken as they
  are; stage 1's one line above them (`from whatifs import publicdoor as DOOR`) kept - it is unused in that test and harmless.
Merged with no conflict, checked against main:
- whatifs/filmjudge.py: `git diff origin/main -- whatifs/filmjudge.py` shows only stage 1's additions (the episode= argument of
  the looks, _fake_pair's live-work rule, the LIVE judge at the end). Every line of #31 (DESIGN_CLEAN, DESIGN_MOST_INR 125,
  design_version, calibrate_design's clean half) is in, word for word.
- tests/test_m4_design_look.py: identical to main's after the merge (then item 2's pins only).
- .github/workflows/calibrate.yml: main did not change it since the base; stage 1's 4 lines stay.

2. DESK CALL ON LEFT 1 (design set price pins at Rs 117) - commit 3e8b85a
RED (merge commit 88d676b, WI_FAKE=1, python 3.11, Checks' pinned packages):
  python -m pytest tests/test_m4_design_look.py -q -> 2 failed, 47 passed
  test_the_design_set_is_priced_inside_rs_82_44: ({'singles': 20, 'thirds': 10, 'priced': 80.44010695187166}, 2.6813368983957218, 16.9416)
  test_the_design_bound_is_125_over_the_same_priced_set: same sum over 82.44
What the code computes at USD_INR 117: one look Rs 2.6813 (LOOK_USD x 117), 30 looks (20 singles + 10 thirds) Rs 80.44, the
last look's worst (LONG_SECONDS) Rs 16.94: Rs 97.38 in all.
Change: both pins `<= 82.44 + 1e-6` -> `<= 97.39 + 1e-6`; the first test is renamed ..._inside_rs_97_39 (no other file names
it); comments say why. `FJ.DESIGN_MOST_INR == 125.0` and `DESIGN_MOST_INR < CALIB_MOST_INR` are kept as main has them (97.38
still fits inside 125). filmjudge.py not changed.
GREEN: python -m pytest tests/test_m4_design_look.py -q -> 49 passed in 58.81s

3. DESK CALL ON LEFT 2 (2 lost places where the test wants 1) - commit c375bdd
WHICH: THE TEST'S CLOCK. The code does not double-count.
Proof (a print added for one run, then removed; 20 Dec 12:42 UTC):
  PROBE now 2026-12-20 13:43:00+00:00 long_lost 2 long_missed 1 publish_days {5} owed_from 2026-12-14
long_lost = the SKIPPED slot (1) + long_missed (1). long_missed counts Saturday 19 Dec: a publishing day after LONG_OWED_FROM
(2026-12-14) whose slot passed with no Episodes row - which is what makeup.long_missed is for (P2 of job 26). The test takes
`now = core.now_utc()`, the real date, so it was green from 14 Dec until Saturday 19 Dec's slot passed and red after it (job 39
ran on 20 Dec, so it failed there too, before job 39's own changes).
Change (least): tests/test_m4_pause_owed.py, that one test runs under
  @time_machine.travel(dt.datetime(2026, 12, 16, 12, 0, tzinfo=dt.timezone.utc), tick=False)
(a Wednesday after 14 Dec and before any Saturday has passed). time-machine is already in checks.yml's pip line and in
tests/test_job_imports.py's map. No code changed.
RED: python -m pytest "tests/test_m4_pause_owed.py::test_a_room_check_that_breaks_starts_no_long_video_and_writes_a_skipped_row" -q
  -> AssertionError: assert 2 == 1 (tests/test_m4_pause_owed.py:61)
GREEN: python -m pytest tests/test_m4_pause_owed.py -q -> 4 passed; tests/test_job_imports.py tests/test_s1e_checks.py -> 6 passed

4. DESK CALL ON LEFT 3: no change. The design look stays where job 39 put it.

5. THE WHOLE SUITE AS checks.yml RUNS IT - GitHub Checks run 50615003794 on c375bdd (pull_request, PR #28)
| part | result | unit tests (ci_report annotation) |
| guard_and_rehearsal (1) | success | 1131 passed in 0:55:56; REHEARSAL: GREEN, EP202612201142, contract script 11/11, final 28/28 |
| guard_and_rehearsal (2) | success | 1162 passed in 0:42:34 |
| guard_and_rehearsal (3) | success | 1102 passed in 0:58:02 |
| guard_and_rehearsal (4) | success | 1108 passed in 0:52:41 |
| guard_and_rehearsal (5) | success | 1127 passed in 0:36:01 |
| guard_and_rehearsal (6) | success | 1120 passed in 0:41:49 |
| already_green / ready_mail | success / success | |
Total 6,750 passed, 0 failed, none skipped (WI_NO_SKIPS=1). Each part also ran Plan Guard, the dashboard tests
(node --test) and the Word-copy restore as checks.yml has them.
Run here too (python 3.11, the Checks' pip line): python tools/plan_guard.py -> PLAN GUARD: GREEN; node --test
mission_control/test_worker.mjs -> 17 pass, 0 fail; python tools/gen_docs.py -> no diff.

FILES CHECKED: LF only and ASCII only for every file this job changed. whatifs/core.py holds 10 bytes over 0x7F on main and on
stage 1 alike (not this job's; not changed).

LEFT / SEEN, NOT MENDED
- PR #28's earlier head commit ce88163 was titled "ABOUT TO MERGE #28" while 3 tests were red. This job's comment on the PR
  names the new head.
- Merging #33 (job 41) or #34 (job 42) after #28 will need gen_docs again (all regenerate docs/CURRENT/SYSTEM.md).

SECOND ROUND (20 Dec, 12:25 UTC, the owner's ask: QUEUE_RULES "ADDED 20 Dec" before ABOUT TO MERGE)
- Main had moved to 8aa823e (#33, job 41). Merged again: one conflict, docs/CURRENT/SYSTEM.md (generated) - main's copy, then
  `python tools/gen_docs.py` (1471 settings), committed in the merge. Plan Guard GREEN.
- Run here on the merge: tests/test_job41_long_hook.py, test_docs_current.py, test_v111_enforce.py, test_m4_design_look.py,
  test_m4_pause_owed.py, test_v12_money.py -> 1 failed, 145 passed. The failure: test_m4_pause_owed.py::
  test_a_timed_out_upload_is_told_and_made_up, assert 2 == 1 at :45. SAME CAUSE AS ITEM 3: its slot is now - 7 h on the real
  clock; from 12:00 UTC 20 Dec that is 20 Dec in New York, so Saturday 19 Dec holds no row and makeup.long_missed counts it
  (it passed at 10:44 UTC, when the slot fell on 19 Dec). Code right; the test pinned to the same Wed 16 Dec 12:00 UTC.
  GREEN: tests/test_m4_pause_owed.py -> 4 passed.
- The Checks run on 107dd6b (started 11:53 UTC) was overtaken by this push; the whole suite's result on the new head is in the
  ABOUT TO MERGE comment on PR #28, posted only when every part is green.
