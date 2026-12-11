CREDIT: USD 74 of 500 used

# JOB 14 - a year in practice: what breaks with time, what grows, what floats

Branch duet/year, from week-10dec-join head 76c98aa. Everything ran offline (WI_FAKE=1, the clock moved by the tests). Tests: tests/test_duet_year_clock.py, tests/test_duet_year_growth.py, tests/test_duet_year_float.py; record: DUET/year_constraints.txt. One mend, in a protected money file (core.py), as its own commit where the fault was proven.

## FAULTS (most serious first)

F1. A job running across the month's turn counted last month's whole spend as this month's. MENDED (062aeb9, whatifs/core.py, a PROTECTED money file).
- core._spend_base read the month's spend once per process; a Short started at 23:37 on 31 Jan or a production still running after midnight UTC kept January's Rs 4,600 as February's: production room Rs 30 instead of Rs 4,630, and every paid call's monthly cap saw February as spent.
- Mend: the base remembers its month (whatifs/core.py:1846); when the clock's month differs, refresh_spend flushes the job's rows and reads Cost_Log again (the line added above it). Same job, same tick, nothing else changes.
- Test: test_duet_year_clock.py::test_a_job_that_runs_across_the_months_turn_counts_only_the_new_months_money - FAILED on 76c98aa, passes with the mend. test_v82's two reds are red on 76c98aa without the mend too.

F2. A long video's slot on the 1st of a month is started 14 hours ahead instead of 30.
- Saturday 1 May 2027 (and 1 Jan 2028): production should start PRODUCE_AHEAD_HOURS (30) early, on Friday 30 April, but governor.can_start_episode (whatifs/governor.py:550) counts the long videos of the CLOCK's month (April 4 of 4), not the slot's (May 0), and refuses "this month's are done". It starts only at the 00:07 UTC tick on the 1st: the retry and his review the 30 hours are there for no longer fit.
- Test: test_duet_year_clock.py::test_the_saturday_slot_on_the_1st_is_started_as_far_ahead_as_every_other_slot (FAILS). Not mended: the month rule is the governor's design.

F3. February makes 11 of the 12 planned Shorts.
- The cadence (whatifs/shorts2.py:44, shorts2.cadence) also caps SHORTS_PER_WEEK (3) in ANY 7 days; January's last Shorts fill February's first week, so a 28-day month cannot hold 12. Walked every 30 minutes: January 12, February 11.
- Test: test_duet_year_clock.py::test_february_makes_the_months_count_of_shorts (FAILS).

F4. Drive running out of room never reaches him.
- Drive keeps every Short's master and cover for ever (SHORT_MASTER_KEEP_DAYS 0), every promoted Short's footage for ever, the last DRIVE_ARCHIVE_KEEP long masters, weekly Sheet backups and checkpoints. The one look at free space is preflight's "drive space" line (under 3 GB) with critical=False: with 0.8 GB left, preflight.check only logs a WARN and production goes on - no message, no WhatsApp, no e-mail, no dashboard alarm before uploads start failing.
- Test: test_duet_year_growth.py::test_drive_running_out_of_room_reaches_him_before_it_is_full (FAILS). Must change: whatifs/preflight.py:59-63 and check() at :121-126.

F5. torch, kokoro and transformers are met first by a paid job.
- Every production job installs them fresh (requirements.txt:1,7; the torch line of pipeline.yml:167 and ten more workflows); the Checks test job (checks.yml:62) never does. A release inside their ranges is first run by a job that has already paid for the writing. And Checks runs only on a pull request or by hand: a release between two pull requests is met by nothing.
- Test: test_duet_year_float.py::test_the_tests_install_what_the_paid_jobs_run (FAILS).

## (a) THE CLOCK THROUGH A YEAR

- A year of ticks (older setup and as shipped), each a fresh process at the last minutes of every month and the first of the next: never raises, no unexpected WARN or ERROR, last month carried by governor.rollover_month, once-a-month cells stamped, only the month's own Cost_Log rows counted: HOLDS (test_a_year_of_ticks_turns_every_month_cleanly).
- Google's voice price steps once on 1 Jan 2027 UTC and never back: HOLDS.
- ISO week 53 (28 Dec 2026 to 3 Jan 2027) and 29 Feb 2028: week and month keys hold.
- Faults: F1 (mended), F2, F3.

## (b) WHAT GROWS

| Store | What grows | After one year | Limit it meets, and when |
|---|---|---|---|
| Sheet, Run_Log | at least one row per tick ("sheet calls"), never removed | about 17,500 rows (48 ticks a day) | counted in the Sheet grid below |
| Sheet, Snapshots and Appetite | a published long video and Short add 192 Snapshots and 48 Appetite rows in their first 76 hours (measured) | grows with every film | counted below |
| Sheet as a whole (4 long videos, 12 Shorts a month) | rows and every tab's 1000-row grid (core.grid_columns) | about 5.0 million cells | Google's 10 million cells: full near month 44, nothing trims it |
| Drive | all 144 Short masters a year, every promoted Short's footage, long masters up to DRIVE_ARCHIVE_KEEP, backups | grows without end at the shipped defaults; ladder.read deletes only passed-over Shorts' footage | his Drive quota; no alarm reaches him (F4) |
| GitHub artifacts, the dashboard store, logs | not measured here | not reached | not reached |

## (c) WHAT FLOATS

- Record of exact versions: DUET/year_constraints.txt (the Checks test job's packages as installed on Linux, CPython 3.11.18, each the newest inside the workflows' ranges on 11 Dec 2026, plus what the production-only ranges resolve to: torch 2.15.0, kokoro 0.9.4, misaki 0.9.4, transformers 4.57.6). APPLIED NOWHERE: no workflow, action or requirements file reads it (a test proves it).
- Every range a paid job installs has an upper bound; the bounds already keep out majors out today: opencv-python-headless 5.1, pillow 13, soundfile 0.14, cryptography 51, transformers 5.27.
- Also floating, named in test_what_else_floats_is_named: runner images by label, actions by major tag, Python by minor, node by major, ffmpeg and fallback fonts from the image's apt, house fonts from google/fonts main, three Hugging Face models at their main revision.

## FOR THE DESK

1. F1 mend is in core.py, a protected money file (062aeb9): keep it, or take it out and mend another way.
2. F2: should can_start_episode count the slot's month instead of the clock's? A governor rule.
3. F3: in a 28-day month, should the 7-day cap give way to the monthly count, or the plan be 12 "where the month allows"?
4. F4: should a low Drive turn into one alarm to him, and should old masters be trimmed (SHORT_MASTER_KEEP_DAYS 0 keeps them for ever)?
5. F5 and (c): install torch, kokoro and transformers in the Checks job (slower checks), run Checks on a schedule, or pin with DUET/year_constraints.txt.
6. The Sheet fills near month 44: a trim or archive rule for Run_Log, Snapshots and Appetite is a design call.
7. The plan guard is RED on 76c98aa itself (and so on this branch): docs/CURRENT/ENFORCEMENT_MATRIX.md:382-384, the three new stranger rows, match the retired 'kernel_rule_number' pattern. From JOIN3 F2, not from job 14.

## TEST RUNS (Linux, CPython 3.11.18, CI pins; one pytest process at a time)

| Command (cd /home/claude/year; WI_FAKE=1 WI_SMALL=1 timeout 1500 python -m pytest tests/<file> -q -p no:cacheprovider) | Exit | Last lines |
|---|---|---|
| test_duet_year_clock.py | 1 | FAILED test_the_saturday_slot_on_the_1st_...; FAILED test_february_makes_the_months_count_of_shorts; "2 failed, 5 passed in 12.25s" |
| test_duet_year_growth.py | 1 | FAILED test_drive_running_out_of_room_reaches_him_before_it_is_full; "1 failed, 4 passed in 20.02s" |
| test_duet_year_float.py | 1 | FAILED test_the_tests_install_what_the_paid_jobs_run; "1 failed, 3 passed in 0.62s" |
| python tools/plan_guard.py | 1 | "PLAN GUARD: RED"; ENFORCEMENT_MATRIX.md:382, :383, :384 retired 'kernel_rule_number' - the same on 76c98aa |

## NOT RUN, AND WHY

- GitHub artifacts, the dashboard store and log sizes over a year: not measured (they need the live services or the workflow's own storage).
- Drive in GB: the test proves what is kept, not its size; real file sizes are not known offline.
- The whole suite: rules (loaded machine; job 9's shards run beside it).

## COMMITS (duet/year)

- d45e401 (a) the clock through a year - three failing tests, four that hold
- 062aeb9 mend (core.py, protected): a job across the month's turn reads the new month's spend again
- 6a900ec (b) what grows in a year
- ebffe64 (c) what floats - the record of exact versions (applied nowhere)
- this report
