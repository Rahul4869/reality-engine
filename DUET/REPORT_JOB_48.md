# DUET JOB 48 REPORT - stage 1b catches up with main and opens its pull request

Branch: desk/stage1b-19dec. Pull request: #37 (desk/stage1b-19dec -> main). Not merged: the merge is the owner's tap.
Start condition: PR #36 (Duet job 38) merged into main at 2026-12-20 22:01 UTC (merge commit 7268fbc). Met.

## Main merged
- origin/main at 7268fbc1a599852689cf7ec3d7e569d9f5c43b0e (the branch was 12 ahead and 88 behind; the job file said 78).
- 66e5636 Merge origin/main (7268fbc) into desk/stage1b-19dec (Duet job 48)
- 2607bb2 Regenerate docs/CURRENT/SYSTEM.md after the merge with main (Duet job 48)
- (this report) DUET/REPORT_JOB_48.md

## Every conflict choice
1. whatifs/core.py, TABS["Specials"] (one hunk). Main appended job 38's "outcome" (G3); stage 1b appended "steps" (J8). Rule: what main has
   from job 38 is main's text, unless stage 1b changes the same lines for its own items - then keep both behaviours. Sheet tabs are
   append-only (CLAUDE.md rule 6), so main's order stays and "steps" goes AFTER "outcome": [..., "hook_tries", "outcome", "steps"].
   Both sides read the column by name. Both comments kept.
2. tests/test_v12_release.py, the Specials pin in test_the_release_is_wired_into_the_... (one hunk). Main pinned [-12:] ending "outcome";
   stage 1b pinned [-12:] ending "steps". Same rule: the pin is now [-13:] ending "hook_tries", "outcome", "steps" (pin moved BY DESIGN,
   comment says so). Both sides' behaviours are pinned.
3. docs/CURRENT/SYSTEM.md (one hunk). Never hand-merged: main's text taken, then python tools/gen_docs.py (2607bb2: 1475 settings,
   Specials 29 columns).

## Merged without a conflict (checked, not hand-edited)
- whatifs/filmjudge.py, .github/workflows/calibrate.yml and the judge's tests: stage 1b never changed them, so the merge took main's text.
- tests/conftest.py: main does NOT hold stage 1b's fix (the early `from whatifs import art` import, item 6), so stage 1b's lines stay,
  beside main's text; git merged it cleanly.
- docs/CURRENT/ENFORCEMENT_MATRIX.md: merged cleanly with both sides' rows. It is not written by tools/gen_docs.py (only checked by it),
  and the matrix gap check needs stage 1b's four rows (OBSERVATORY_ON / J4-J5 stills look / item 3 / item 2 relook), so they stay.
- whatifs/dash.py, whatifs/shorts2.py: auto-merged.

## Checks
Local (Python 3.13, WI_FAKE=1, the three test packages installed in the workspace with the owner's yes):
- python tools/plan_guard.py: PLAN GUARD: GREEN
- node --test mission_control/test_worker.mjs: 17 passed, 0 failed
- python -m pytest tests/test_v12_release.py tests/test_stage1b.py tests/test_v111_enforce.py -q: 89 passed (19 min 50 s)
- The whole suite does not fit the workspace (4 cores, 2-hour limit); it ran on the pull request's Checks, 6 parts, head 2607bb2.

GitHub Checks, run 50695319533, head 2607bb2:
| part | attempt | result | tests | time |
|---|---|---|---|---|
| 1 | 1 | success | 1148 passed; rehearsal GREEN, episode EP202612210042, contract script 11/11, final 28/28 | 1 h 07 min |
| 2 | 1 | success | 1173 passed | 45 min |
| 3 | 1 | success | 1113 passed | 48 min |
| 4 | 1 | failure | no test ran: Install ffmpeg stopped (GitHub's machine got 403 Forbidden from packages.microsoft.com's apt source) | - |
| 4 | 2 | success | 1123 passed | 42 min |
| 5 | 1 | success | 1137 passed | 1 h 00 min |
| 6 | 1 | failure | no test ran: the same ffmpeg / apt 403 | - |
| 6 | 2 | success | 1130 passed | 58 min |

Total: 6824 tests in 6 parts, none failed. Plan Guard and the page tests (node) ran green in every part. The two failures were the
machine's package source, not the code (the merge does not touch the workflow or .github/actions/ffmpeg); the owner asked for one
re-run of the failed parts (gh run rerun 50695319533 --failed), and both passed. ready_mail: success. Nothing red on main was found.

## Left, with its reason
- Nothing from the merge. No test fix was needed after it.
- The full suite was not run locally (4 cores, 2-hour workspace limit); GitHub's six parts ran it, above.
- This report's own push starts the pull request's Checks again on the new head; ABOUT TO MERGE is posted for that head once green.
- Pre-existing, not touched: whatifs/core.py line 1329 (EXHIBIT_PINS_ON's note) holds a non-ASCII middle dot on main too.
