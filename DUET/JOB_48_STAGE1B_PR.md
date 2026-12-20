DUET JOB 48 - STAGE 1B CATCHES UP WITH MAIN AND OPENS ITS PULL REQUEST. Read DUET/QUEUE_RULES.md first.
MODEL: Opus. STOP: USD 60. START: only when PR #36 (Duet job 38) is MERGED into main. Else stop at once.
BRANCH: work ON desk/stage1b-19dec (12 commits ahead of main, 78 behind; CHECKED by help desk 3, 21 Dec). No merge into main.
No paid run.
WHAT STAGE 1B CARRIES (see DUET/REPORT_JOB_37.md on the branch): the frame-1 floor 78 before clips (J3), the pass rate per step
(J8), frozen-shot re-buy and code mends with every paid clip kept (J7), the stills look before clip money (J4/J5,
shorts2._stills_eye / _stills_mend), the test-order fix in tests/conftest.py.
1. git merge origin/main. Conflict choices, least first, EACH written in the report (file, hunk, which side, why):
   - the film judge (whatifs/filmjudge.py, .github/workflows/calibrate.yml, the judge's tests): MAIN's text.
   - what main already has from stage 1 (#28), jobs 38 (#36), 40 (#32), 41, 42, 46 and the M4 PRs: MAIN's text, unless stage 1b
     changes the same lines for its own items above - then keep both behaviours so both sides' tests pass.
   - stage 1b's own items above: keep them.
   - tests/conftest.py: main's text if it already holds the same fix (job 46); else stage 1b's line.
   - docs/CURRENT/: never hand-merge - take main's, then regenerate (step 2).
   If a hunk fits none of these and you cannot tell, stop and write it in the report rather than guess. Commit the merge.
2. python tools/gen_docs.py; commit what it changes.
3. The whole suite as .github/workflows/checks.yml runs it (all shards + its steps outside pytest). Reds: fix only what the merge
   broke (3 tries a fault); a red that is also red on main is named in the report, not fixed here. Push.
4. Open ONE pull request desk/stage1b-19dec -> main titled "Stage 1b: remakes instead of discards - frame 1 before clips, stills
   look, code mends, pass rate per step (Duet job 48)", then comment "ABOUT TO MERGE <head sha>" on it. Do not merge.
REPORT: DUET/REPORT_JOB_48.md on the branch, pushed before the comment: main's SHA merged, every conflict choice, every shard's
result, anything left with its reason.
