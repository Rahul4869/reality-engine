DUET JOB 47 - PR #28 (STAGE 1) CATCHES UP AGAIN, WITH THE DESK'S CALLS ON ITS 3 REDS. Read DUET/QUEUE_RULES.md first.
MODEL: Opus. STOP: USD 60. START: only when job 46's pull request is MERGED (main green). Else stop at once.
BRANCH: work ON desk/stage1-finish-19dec (PR #28). No merge of the PR. No paid run.
FILES: the merge's conflict files (take MAIN's text wherever the film judge is concerned: whatifs/filmjudge.py, calibrate.yml,
the judge's tests), tests/test_m4_design_look.py (pins only, item 2), tests/test_m4_pause_owed.py or the code it tests (item 3).
1. Merge origin/main (it now has #31, #32 and job 46). Resolve as above; commit.
2. DESK CALL on REPORT_JOB_39 LEFT 1: the design set's price pins in tests/test_m4_design_look.py follow stage 1's USD_INR 117
   (the honest rate with GST, JOB 30 E4): re-pin the priced figures to what the code computes at 117; keep the run's bound as main
   has it (after #31). Do NOT change filmjudge.py. (The paid film-level design run is stopped by the desk; job 45 moves M4 to the
   stills - these pins only keep the tests true.)
3. DESK CALL on LEFT 2: test_m4_pause_owed::test_a_room_check_that_breaks_starts_no_long_video_and_writes_a_skipped_row counts 2
   lost places where it wants 1 on today's date, and failed the same before job 39. Find whether the test's clock or the code is
   wrong: if the test reads the real date, pin its clock (least change); if the code double-counts, fix the code with a test red
   before and green after. Say which in the report.
4. DESK CALL on LEFT 3: the design look stays where job 39 put it (after the rows and the pair choice passed). No change.
5. The whole suite as checks.yml runs it (all shards + the steps outside pytest): all green. Push, then comment
   "ABOUT TO MERGE #28 <head sha>" on PR #28.
REPORT: DUET/REPORT_JOB_47.md on the branch: main's SHA merged, conflicts, the three calls as done, every shard's result.
