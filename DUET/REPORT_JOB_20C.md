CREDIT: USD 256 of 500 used
CHECKS ON LINUX: RED 2

DUET REPORT - JOB 20, STEP 1 ON FINAL HEAD 4

Commit: d5c3d11e1a7d7fe0ba0b5841db0d201c63aee140 (branch week-10dec-third).
Python that ran: Python 3.11.18 (python -V), in a venv built with the exact pip line of .github/workflows/checks.yml
(unchanged between 7a5a1fa and d5c3d11). Nothing of the product was changed or mended.

THE SHORT ANSWER
One of the two reds is new and will very likely be red on GitHub too: tests/test_format_c.py::test_c3_... (new in
this diff) only passes when a folder fonts/ with Anton sits in the working folder. GitHub's unit-test step has no
fonts/ in any shard (the fonts step runs only in shard 1, after the unit tests), and its default font is DejaVu, as
here. The other red is the known Chrome-only skip of job 20 step 1.

WHAT RAN
Every step of checks.yml (job "checks", shards 1..6) as GitHub runs it: Python 3.11, the pip line, skia
(continue-on-error), the Word copies restore, node 22, the node test, the plan guard, the unit tests with RE_SHARD=i/6
and WI_NO_SKIPS=1, the L1 trial (continue-on-error), and in shard 1 the fonts step and the free rehearsal with the fonts
present. "ready_mail" was not run (it needs secrets). Each shard ran in its own clean worktree at d5c3d11.

| part | command | result | minutes |
|---|---|---|---|
| Word copies restore | (checks.yml restore step) | 0 files restored in each of 10 trees | 0 |
| node test | node --test mission_control/test_worker.mjs | 17 of 17 passed, rc 0 | 0 |
| plan guard | python tools/plan_guard.py | PLAN GUARD: GREEN, rc 0 | 0.3 |
| shard 1 | RE_SHARD=1/6 WI_NO_SKIPS=1 python -m pytest tests -q | RED: 951 passed, 1 skipped, rc 1 (no-skip rule) | 110 |
| shard 2 | RE_SHARD=2/6 ... | GREEN: 953 passed, rc 0 | 94 |
| shard 3 | RE_SHARD=3/6 ... | GREEN: 931 passed, rc 0 | 102 |
| shard 4 | RE_SHARD=4/6 ... | GREEN: 920 passed, rc 0 | 106 |
| shard 5 | RE_SHARD=5/6 ... | GREEN: 927 passed, rc 0 | 89 |
| shard 6 | RE_SHARD=6/6 ... | RED: 956 passed, 1 failed, rc 1 | 49 |
| L1 trial | python tools/l1_trial.py | rc 0, winner own (candidate not available: libEGL.so.1 missing here) | 0.3 |
| fonts | fonts step (Anton, Inter Bold) | both present; sha256 below | 0 |
| rehearsal (the checks' one) | WI_FAKE=1 WI_SMALL=1 WI_WORK=rh python -m whatifs.cli rehearsal | REHEARSAL: GREEN, ORG REHEARSAL 14 / 14 links GREEN, rc 0 | 18 |
| rehearsal, 3 more clock minutes | the same, in three more clean trees | all three REHEARSAL: GREEN, 14 / 14, rc 0 | 17, 11, 16 |

Totals: 5,638 passed, 1 failed, 1 skipped across the six shards.
Fonts (google/fonts main 97b86ff): Anton-Regular.ttf a4ba3a92350ebb031da0cb47630ac49eb265082ca1bc0450442f4a83ab947cab,
Inter-Bold.ttf 29160a80ff49ddcab2c97711247e08b1fab27a484a329ce8b813d820dc559031.

THE REDS

RED 1: shard 6, a real failure.
  Test id: tests/test_format_c.py::test_c3_a_whole_story_is_planned_one_picture_a_scene_with_today_s_clip_seconds_and_its_moments
  Assert line: tests/test_format_c.py:239
    assert txt.count(",Label,") == 6 and "NEW MOUNTAIN" in txt and "WRONG WAY" in txt and "RIGHT WAY" in txt
  It fails on "NEW MOUNTAIN" in txt.
  Run ALONE once, in shard 6's own tree (no fonts/): 1 failed, the same assert, rc 1.
  Run alone in a tree that has fonts/ (Anton): 1 passed. With RE_SHARD=6/6 and the 71 tests before it in order, in
  the tree with fonts/: 72 passed.
  Cause, traced: the plan is the same in both trees (34 scenes, last scene 157.36 s, loop at 161.08 s, verdict
  "New mountain"), and the verdict stamp IS drawn. shortab.fonts_dir() is fonts/ when that folder exists, else
  /usr/share/fonts. In Anton the stamp fits on one line ("NEW MOUNTAIN" at 155%); in the fallback (DejaVu, wider) it
  wraps into two Dialogue lines, "NEW" and "MOUNTAIN", so the test's search for "NEW MOUNTAIN" in the file fails.
  The test depends on the working folder's fonts/, which the unit-test step on GitHub never has (checks.yml: the fonts
  cache and fonts step are "if: matrix.shard == 1" and come after the unit tests). So this is very likely red on
  GitHub's shard 6 too. Nothing was changed: the fix (the test reading the stamp's lines, or the suite pointing at a
  font) is the desk's call.

RED 2: shard 1, the strict no-skip rule (known from job 20 step 1).
  Test id: tests/test_dash_panel.py::test_home_stays_within_its_height_at_390_and_no_view_scrolls_sideways_at_360
  It skipped ("no headless Chrome or Edge, or no node", tests/test_dash_panel.py:350) and WI_NO_SKIPS=1 makes the run
  rc 1. No assert line ran (its asserts are :370 and :372).
  Run ALONE once: 1 skipped, the same NO-SKIP RULE line, rc 1.
  Cause: no Chrome, Chromium or Edge on this machine. ubuntu-latest ships Google Chrome, so there it runs.

THE ONE MEASURE MORE: FRAME 1 OF EVERY REHEARSAL SHORT (short_first, as the gate measured it on the finished file)
Machine: ffmpeg 6.1.1-3ubuntu5 (GitHub's runner: 8.0.1). fonts/ with Anton present in every run, and Anton drawn: for
each Short I handed its captions.ass to ffmpeg's subtitles filter with fontsdir=fonts and libass chose
"Anton -> Anton-Regular" every time. The gate's floor: grey 70, spread 20.

| run started (UTC) | episode | format | frame 1 grey | frame 1 spread | gate |
|---|---|---|---|---|---|
| 01:46:50 | SH202612130147 | B | 118.2 | 50.5 | PASS |
| 01:46:50 | SHB202612130147 | A | 94.6 | 46.8 | PASS |
| 01:46:50 | SHC202612130147 | C | 99.8 | 48.3 | PASS |
| 02:04:28 | SH202612130204 | B | 104.1 | 33.0 | PASS |
| 02:04:28 | SHB202612130204 | A | 94.0 | 31.5 | PASS |
| 02:04:28 | SHC202612130204 | C | 145.2 | 62.4 | PASS |
| 02:37:04 | SH202612130237 | A | 88.4 | 27.0 | PASS |
| 02:37:04 | SHB202612130237 | B | 94.6 | 42.0 | PASS |
| 02:37:04 | SHC202612130237 | C | 111.7 | 55.7 | PASS |
| 03:21:18 | SH202612130321 | B | 124.1 | 29.0 | PASS |
| 03:21:18 | SHB202612130321 | A | 114.5 | 52.9 | PASS |
| 03:21:18 | SHC202612130321 | C | 113.1 | 42.2 | PASS |

Twelve pairs at four clock minutes (the job asked for nine at three; the fourth run came from the checks' own queue).
No value is within 3 of the floor: the lowest grey is 88.4 (SH202612130237, format A), the lowest spread 27.0 (the
same Short).
None of these Shorts went through the look bar's free regrade (the offline look bar passed them); report 20D, finding 1,
shows that the regrade takes about 14 grey levels off frame 1.

THE MACHINE AND ITS DIFFERENCES FROM ubuntu-latest
- Linux, Ubuntu 24.04.5, 4 cores, load 10 to 16 (five parts side by side). Python 3.11.18, node v22, ffmpeg 6.1.1.
- ffmpeg 6.1.1 here against 8.0.1 on the runner.
- No Chrome here (red 2); ubuntu-latest has it. I did not download a browser from outside to force it.
- No libEGL.so.1 here, so the L1 trial keeps "own" (continue-on-error on GitHub too).
- The fonts step's exact curl to github.com/google/fonts/raw is refused by this session's network (HTTP 403); the same
  two files came from a google/fonts clone at main 97b86ff. On GitHub the curl works.
- Fontconfig: DejaVu set as the default sans for every step, as on the runner (this matters for red 1).
- The rehearsals ran in their own clean trees beside the shards; on GitHub the rehearsal runs after shard 1's tests on
  the same machine.
- This session's network refused trends.google.com three times during the shards (known); no test went red from it.
- Times are slow because of the shared load.

END
