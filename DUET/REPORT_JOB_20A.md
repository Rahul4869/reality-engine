CREDIT: USD 256 of 500 used
CHECKS ON LINUX: RED 1

DUET REPORT - JOB 20, STEP 1 (FINAL HEAD 3B)

Commit: 7a5a1fa402734b06f164d6536d024e2b3e06354c (branch week-10dec-tools-join).
Python that ran: Python 3.11.18 (python -V), in a new venv built with the exact
pip line of .github/workflows/checks.yml at 7a5a1fa.
Nothing ran on 988d2db: I started directly on 7a5a1fa when job 20 arrived.
Nothing was mended; no file of the product was changed.

WHAT RAN
Every step of checks.yml (job "checks", matrix shard 1..6), as GitHub runs it:
checkout, Python 3.11, ffmpeg, the pip line, skia (continue-on-error), the Word
copies restore, node 22, the node test, the plan guard, the unit tests with
RE_SHARD=i/6 and WI_NO_SKIPS=1, the L1 trial (continue-on-error), and in shard 1
the fonts step and the free rehearsal (WI_FAKE=1 WI_SMALL=1 WI_WORK=rh) with the
fonts present. The job "ready_mail" was not run: it needs secrets.
Each shard ran in its own clean worktree at 7a5a1fa, like its own machine.

| part | command | result | minutes |
|---|---|---|---|
| Word copies restore | (checks.yml restore step) | 0 files restored in each of 7 trees | 0 |
| node test | node --test mission_control/test_worker.mjs | 17 of 17 passed, rc 0 | 0 |
| plan guard | python tools/plan_guard.py | PLAN GUARD: GREEN, rc 0 | 0.4 |
| shard 1 | RE_SHARD=1/6 WI_NO_SKIPS=1 python -m pytest tests -q | RED: 932 passed, 1 skipped, rc 1 (no-skip rule) | 162 |
| shard 2 | RE_SHARD=2/6 ... | GREEN: 931 passed, rc 0 | 139 |
| shard 3 | RE_SHARD=3/6 ... | GREEN: 910 passed, rc 0 | 148 |
| shard 4 | RE_SHARD=4/6 ... | GREEN: 901 passed, rc 0 | 155 |
| shard 5 | RE_SHARD=5/6 ... | GREEN: 904 passed, rc 0 | 144 |
| shard 6 | RE_SHARD=6/6 ... | GREEN: 924 passed, rc 0 | 78 |
| L1 trial | python tools/l1_trial.py | rc 0, winner own (candidate not available: libEGL.so.1 missing here) | 0.3 |
| fonts | fonts step (Anton, Inter Bold) | both present; sha256 below | 0 |
| rehearsal | WI_FAKE=1 WI_SMALL=1 WI_WORK=rh python -m whatifs.cli rehearsal | REHEARSAL: GREEN, ORG REHEARSAL 14 / 14 links GREEN, rc 0 | 22 |

Fonts used (google/fonts main 97b86ff):
  Anton-Regular.ttf  a4ba3a92350ebb031da0cb47630ac49eb265082ca1bc0450442f4a83ab947cab
  Inter-Bold.ttf     29160a80ff49ddcab2c97711247e08b1fab27a484a329ce8b813d820dc559031
The rehearsal made two Shorts: SH202612121429 (format B, 56 s, loop 0.004) and
SHB202612121429 (format A, 31 s, loop 0.005). With the real fonts it is GREEN;
on 988d2db's line (job 8B) it was red on short_type with the real fonts.

THE REDS
RED 1 of 1: shard 1, the strict no-skip rule.
  Test id: tests/test_dash_panel.py::test_home_stays_within_its_height_at_390_and_no_view_scrolls_sideways_at_360
  What failed: the test skipped ("Skipped: no headless Chrome or Edge, or no
  node", tests/test_dash_panel.py:350), and with WI_NO_SKIPS=1 the run prints
  "NO-SKIP RULE: 1 test(s) skipped on a strict run" and ends rc 1.
  No assert line ran: the asserts it would judge are tests/test_dash_panel.py:370
  (Home at 390 px under 1,700 px) and :372 (no sideways scroll at 360 px).
  Run ALONE once (same tree, same venv, WI_NO_SKIPS=1, RE_SHARD unset):
  "1 skipped in 0.88s", the same NO-SKIP RULE line, rc 1.
  Cause: this machine has no Chrome, Chromium or Edge (see below). On
  ubuntu-latest Google Chrome is installed, so there the test runs; its
  result on GitHub is not known from here.
Every other test in the six shards passed: 5,502 passed, 0 failed, 0 errors.

THE MACHINE AND ITS DIFFERENCES FROM ubuntu-latest
- Machine: Linux, Ubuntu 24.04.5, 4 cores, load 11 to 16 during the run (all
  six shards, the rehearsal and the L1 trial ran side by side, 5 at a time).
  Python 3.11.18, node v22, ffmpeg 6.1.1-3ubuntu5.
- ffmpeg 6.1.1 here against 8.0.1 on the GitHub runner (the ffmpeg action).
- No Chrome, Chromium or Edge here, and none from the system's package lists.
  ubuntu-latest ships Google Chrome. This is the one red above: the test skips
  here and the no-skip rule makes the shard red. On ubuntu-latest it runs.
  I did not download a browser from outside to force it.
- No libEGL.so.1 here, so skia cannot load and the L1 trial keeps "own".
  The L1 step is continue-on-error on GitHub too.
- Fonts: this session's network refused the fonts step's exact curl to
  github.com/google/fonts/raw (HTTP 403 from the proxy here). I took the same
  two files from a clone of google/fonts at main 97b86ff (shas above). On
  GitHub the curl works.
- Fontconfig: DejaVu set as the default sans for every step, as on the runner.
- The rehearsal ran in its own clean tree beside the shards. On GitHub it runs
  after shard 1's tests on the same machine.
- This session's network refused trends.google.com three times during the
  shards (manage.py:761 and research.py:88 make a request there; the tests list
  it among allowed hosts). No test went red from it. On GitHub the network is open.
- Times are slow because of the shared load; on GitHub each shard has its own
  machine.

SIDE NOTE (not a red)
The unit tests rewrite mission_control/_interop_payload.json, a tracked file
(new random bytes each run; tests/test_v12_u1fix_238.py and
mission_control/test_worker.mjs read it). Shard 1's tree shows it changed after
the run. Harmless on GitHub; on a desk machine it leaves a changed file.

END
