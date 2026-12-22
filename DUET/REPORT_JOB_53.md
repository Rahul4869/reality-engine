DUET JOB 53 REPORT - JANUARY FIT: THE PUBLISH GATE PRICED AT ITS REAL 13 LOOKS, JANUARY 23 SHORTS UNLESS DECEMBER EARNS 27 (22 Dec 2026)

BRANCH duet/job53-janfit from origin/main ad9bcee1. Cost: Rs 0 (no paid run, no workflow started by hand; a push's own Checks only).
Model: Opus. Test packages (opencv-python-headless, soundfile, time-machine) installed in this job's own workspace on his yes in the task.

ITEM 1 - THE PUBLISH GATE AT 13 LOOKS (whatifs/costguard.py, the film_judge line only)
- The line counted FJ.LIVE_LOOKS + FJ.LIVE_THIRD + FJ.LIVE_DESIGN + FJ.LIVE_PAIRS = 16 looks (JOB 39). JOB 45 (#38) took the 3 design looks out of
  film_verdict (M4 moved to the stills), so the gate buys at most LIVE_LOOKS + LIVE_THIRD + LIVE_PAIRS = 13. The line now counts 13, prices
  3 looks at filmjudge._look_inr and 10 pair looks at filmjudge._pair_inr, and its text names no design look. Its key is kept.
- Price a form-D Short: Rs 60.45 -> Rs 52.41 (at Rs 117 a dollar). whatifs/filmjudge.py is not touched (LIVE_DESIGN stays defined there).

ITEM 2 - JANUARY 23 SHORTS UNLESS DECEMBER EARNS 27, DECIDED BY THE PIPELINE (whatifs/push.py)
- push.terms: for 2027-01, while the push runs and his PUSH_MONTH_SHORTS has no 2027-01 entry, the month's count is push.jan_count(): the
  decision's count, and 23 until the decision exists (never 27 by default). Still never below SHORTS_PER_MONTH (the max with per_m is kept).
- push.jan_decide: ONCE, at the first call on or after 2026-12-31 18:30 UTC (1 Jan 00:00 IST) by the tick's own clock (push.now_utc, never the
  planned month's date a forecast passes in). push.terms runs in every tick (shorts2.cadence, dash, governor.push_shorts), so the first tick on
  or after that minute decides. No Claude session is needed (item 630).
- The measure: December's own first-try rates from the stage 1b step marks (shorts2.step, stored as JSON in column `steps` of each Short's
  Specials row: '1' first try, 'm' after a mend, 'h' held or lost), counted the way dash._pass_line counts them (kind short, ts in 2026-12; a
  rate = first tries / Shorts with that step on record).
  * pictures = step "stills".
  * clips = step "file". THIS IS MY READING, PLEASE CHECK IT: shorts2 records no step named "clips". The finished-file gate ("file") is the step
    after the clips are bought, and its mend (_file_mend) is what makes clips again, so a first-try "file" means no clip was made twice.
- The rule: 27 when BOTH rates are at or above the desk's line (pictures 0.67, clips 0.75; the money plan of 18 Dec) AND each step has at least
  4 measured Shorts; otherwise 23 (fewer measured, or either rate under its line).
- The decision is ONE row on Feature_Ledger (stage "push", feature "jan_count", episode_id "PUSH-2027-01", status the count, evidence JSON: for
  pictures and clips the step, first tries, Shorts measured, rate and line; the minimum 4; the count; the reason). Once a row exists it is never
  re-made (the first row written is the one read). He is told ONE plain line, the way other one-line notices go (notify.send kind "strategy",
  tier week, INFORM_KEEP_H, key push|jan_count): e.g. "January: 27 Shorts, not 23, because December's Shorts passed at the first try often
  enough (pictures 70% and clips 80%, over at least 4 Shorts)." or "January: 23 Shorts, not 27, because too few of December's Shorts were
  measured to judge (...)".
- His cells win: an entry for 2027-01 in PUSH_MONTH_SHORTS sets January and nothing is decided or told. JUDGEMENT CALL (not in the job's text):
  a weekly rate he typed in PUSH_SHORTS_PER_WEEK also keeps setting January as before (tests/test_m_p4_january.py "a rate he typed still
  wins"); the decision replaces only the desk's dated rate (PUSH_WEEK_SHORTS), and nothing is decided or told while his rate stands.
- If the store cannot be read, January counts 23 (WARN in the log) and the next tick tries again. No money cell, cap or bound changes; no new
  core.py cell was needed.

COMMITS
- 70258ce1 item 1: costguard film_judge line 13 looks; tests/test_s1d_joins.py 16 -> 13.
- e6f42196 item 2: push.jan_count / jan_decide / first_tries; tests/test_job53_janfit.py.
- d678943e item 2: a weekly rate he typed keeps setting January; tests/test_m_p4_january.py's pinned 27 -> 23.
- 60fd6cbc tests/test_s1z_fit.py: the pinned figures follow 13 looks and 23 Shorts.
- this report (and the docs/CURRENT regeneration and the merge of origin/main, see below).

FOUR TEST FILES OUTSIDE THE JOB'S LIST, only the lines that pin January at 27 Shorts with nothing measured - exactly what his order changes, so
none of them can stay green with item 2 done. Each now says 23 (or the figure that follows from 23) with a MOVED BY JOB 53 comment:
- tests/test_m_p4_january.py: terms (6, 27, 24.0) -> (6, 23, 24.0).
- tests/test_m_p1_owed.py: January's count with December's 5 carried: 27 + 5 -> 23 + 5 (twice), 32 -> 28; its docstring.
- tests/test_partb_to.py (the year walk): January makes ceil(6 x 31 / 7) = 27 -> 23 (push.JAN_LOW), the rate still 6.
- tests/test_tools_partb_money.py h8 (A/B Shorts, the push's Rs 9,000 January): 27 Shorts -> 23, need Rs 12,030 -> Rs 11,270, uncovered
  Rs 576.33 -> Rs 149.65; its docstring.
GitHub's Checks on 713d7e13 found the last three (parts 2 and 6: 4 failures, all these pins); no other test failed there.

TESTS (WI_FAKE=1, from the repo root)
tests/test_job53_janfit.py - RED on a git-archive copy of ad9bcee1 (9 failed, 4 passed), GREEN after (13 passed):
- RED->GREEN the film_judge line: n 16 -> 13, calls {"video:gem_pro": 13}, no "design" in its text.
- RED->GREEN nothing measured: January 27 -> 23 (and one decision row, count 23).
- RED->GREEN pictures 0.70 and clips 0.80 over 10 Shorts -> 27, its evidence row and one line to him.
- GREEN exactly 4 measured at the line (0.75 / 1.00) -> 27 (27 on the old code too, for the old reason).
- RED->GREEN 0.70 / 0.70 -> 23 (clips under 0.75); pictures 0.60 -> 23; 3 measured Shorts (all first try) -> 23.
- GREEN his cell {"2027-01": 25} -> 25, nothing decided (25 on the old code too).
- GREEN a weekly rate he typed (7) -> 31, nothing decided.
- RED->GREEN the decision is made once: a later tick with better rows keeps 23, one row, one line.
- RED->GREEN before 1 Jan IST (31 Dec 18:00 UTC) a January plan counts 23 and nothing is decided.
- GREEN never below the plan's own count (30 -> 30); RED->GREEN a store that cannot be read -> 23; GREEN no money cell moves.
tests/test_s1d_joins.py publish-gate test: 16 -> 13, Rs 60.45 -> Rs 52.41 (comment names JOB 45). RED before the change (16), GREEN after.
tests/test_s1z_fit.py: every pin that moved, with a MOVED BY JOB 53 comment (all back to their pre-JOB-39 values where only item 1 moves them):
December need 11,380 -> 11,280; uncovered 2,290.06 -> 2,193.58; his line 3,601 / 2,290 -> 3,504 / 2,194; after the tap Dec 11,280, Feb 10,430;
January 27 Shorts Rs 17,660 -> 23 Shorts Rs 15,890; uncovered 4,366.83 -> 2,938.77; his line 6,941 / 4,367 -> 5,176 / 2,939.

ITEM 3 - THE JANUARY FIT, OFFLINE HARNESS, NOT HIS LIVE SHEET
Built as tests/test_s1z_fit.py builds it (his Sheet as the desk saw it on 18 Dec, stage 1's form D Short, his Rs 20,000 tap made in December,
clock 1 Jan 2027 12:00 UTC), after items 1 and 2. 4 long videos in every row; the January count forced by a PUSH_MONTH_SHORTS entry.
January's cap in the harness: Rs 10,710 (the tap's cells). "Room" = cap minus the month's need; a negative room is a shortfall.
| January | Ultra credit | need | room inside the cap | what the plan does |
| 23 Shorts | 0 (the code's default) | Rs 15,890 | Rs -5,180 | does not fit: reserve Rs 300, clips cut to 5 s, Rs 2,939 uncovered (offline harness, NOT his live Sheet) |
| 27 Shorts | 0 (the code's default) | Rs 17,440 | Rs -6,730 | does not fit: reserve Rs 300, clips cut to 5 s, Rs 4,150 uncovered (offline harness, NOT his live Sheet) |
| 23 Shorts | Rs 4,680 | Rs 11,370 | Rs -660 | fits by the bridge: reserve Rs 171, clips 20 s (5 s cut), Rs 0 uncovered (offline harness, NOT his live Sheet) |
| 27 Shorts | Rs 4,680 | Rs 12,760 | Rs -2,050 | fits by the bridge: reserve Rs 0, clips cut to 5 s, Rs 0 uncovered (offline harness, NOT his live Sheet) |
In plain words: without the Ultra credit neither 23 nor 27 fits January's Rs 10,710 (offline harness, NOT his live Sheet); with the credit at
Rs 4,680, 23 Shorts need only a 5-second clip cut and part of the reserve, while 27 Shorts need every Short's clips cut to the 5-second floor and
the whole reserve (offline harness, NOT his live Sheet).

CHECKS.YML STEPS, LOCALLY (Python 3.13, numpy 2.5 / pillow 13 from the workspace; CI pins Python 3.11, numpy < 2.1, pillow < 13)
- Plan Guard (tools/plan_guard.py): GREEN.
- Dashboard server and page (node --test mission_control/test_worker.mjs): 17 passed.
- python tools/gen_docs.py: no change to docs/CURRENT/ (origin/main is still ad9bcee1, nothing to merge in).
- The job's own and nearby tests, with the real packages: tests/test_job53_janfit.py, test_s1d_joins.py, test_s1z_fit.py, test_m_p4_january.py:
  36 passed; test_m3_thirteenth.py, test_roles_b5.py, test_m_t5d_december.py: green.
- The whole unit suite (6,895 tests, WI_NO_SKIPS=1) locally in 8 parts: the workspace ran about 200 tests a 10 minutes and restarted after
  1 h 40 min, which ended the run. Part 3 of 8 finished green (856 passed); parts 1, 2 and 4 had one failure each when they were cut (their
  names were not printed yet); 5 to 8 never started. So the whole suite's verdict is GitHub's (below), as in earlier jobs.
- GitHub's Checks on 713d7e13 (the PR's first head): parts 1, 3, 4, 5 green; parts 2 and 6 red with 4 failures, all the January-27 pins listed
  above. Free rehearsal (part 1): REHEARSAL: GREEN. Locally, after the fix: those 4 files and every other test file that turns the push on or
  reads his 18 Dec Sheet (test_m3_thirteenth, test_m_allin_tap, test_m_t5d_december, test_roles_b5, test_s1z_fit, test_job53_janfit,
  test_m_p4_january, test_dash1_figures, test_job23_needs, test_third_t14, test_v12_repair_4, test_v12_v4c_2, test_v12_v4c_7): all green.
- Local rehearsal: 11 stages ok (setup to trends) before my 9-minute limit; the font step cannot fetch Anton here (the workspace's network
  does not reach that repository), so GitHub's rehearsal is the verdict.

WHAT IS LEFT
- The clips mapping (step "file") is my reading of how stage 1b stores the steps; if the desk means another measure, it is one line in
  push.JAN_LINE.
- The decision fires only while the push runs; if the push is off on 1 Jan, January follows the plan as before and nothing is told.
