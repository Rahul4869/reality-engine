DUET JOB 39 - STAGE 1 CATCH-UP: main's newest judge fixes into stage 1 (self-contained; written 20 Dec 2026 by the owner desk)
MODEL: Sonnet. STOP at USD 120 by this chat's own counter: if reached, push what is done, write the report, stop.
WHY: the owner said "yes" (his item 933, 20 Dec 02:16 UTC) to a Duet chat doing this merge; the owner desk's own session was
blocked from it by its permission layer. PR #28 (stage 1) is CONFLICTING with main; until it takes main in, it cannot merge,
and the pipeline stays paused.

REPO, BRANCH
- github.com/Rahul4869/reality-engine (PUBLIC). Work ON branch desk/stage1-finish-19dec (PR #28 -> main), head 324c43a (CHECKED 20 Dec).
- main is 6 commits ahead (PRs #29 and #30; CHECKED 20 Dec). PR #31 was OPEN at writing; if it has merged by the time you start,
  main carries it too - merge whatever origin/main is when you start, and name its SHA in the report.
- Python 3 + ffmpeg; tests with WI_FAKE=1 (no keys, no network), from the repo root.

RULES
- Files LF only and ASCII only (tr -cd '\r' < file | wc -c is 0; no byte over 0x7F).
- No key, password, personal detail, e-mail or Google Sheet id in any commit, log or test (the repo is public).
- NEVER change filmjudge.py's version() constants (GATES, BAR, questions) beyond what main already has: that voids the judge's
  paid calibration. Take main's filmjudge.py as it is.
- No paid run: never start calibrate.yml or any workflow by hand. No merge of PR #28 or of anything into main. No push to main.
- Nothing in proving/ or shim/. The least change that meets each step; nothing beside it touched.
- Tests pin the exact source text of some calls: grep tests/ for a line before changing it.

STEPS
1. git fetch origin; git checkout desk/stage1-finish-19dec; git merge origin/main.
   Conflicts: wherever the film judge is concerned (whatifs/filmjudge.py, .github/workflows/calibrate.yml, the judge's tests,
   tests/test_m4_design_look.py), take MAIN's text. Elsewhere keep stage 1's behaviour and main's both; if a conflict is neither
   and you cannot tell, stop and write it in the report rather than guess. Commit the merge.
2. Apply the caller patch that came in from main: git apply DUET/M4_CALLER_PATCH_19DEC.diff (read its header first: it says
   publicdoor.judge_ready must read the design gate (filmjudge.design_ready / door_minus_design), film_verdict asks the design look
   of a Short, and the film_verdict hunk may need re-anchoring; tests/test_s1d_joins.py needs its judge_ready rows to carry the
   design row). Commit.
3. The design looks' cost into the per-Short cost line: whatifs/costguard.py, the "film_judge" _line (~385 at 324c43a) prices the
   publish gate's looks. Add the design looks the patched film_verdict buys at most per Short (count them from the patched code;
   priced as that line prices one look), so the per-Short cost is honest (the help desk's estimate: about Rs 5-7 a passed Short,
   INFERRED - your count from the code wins). A test pins the new total. Commit.
4. Run, locally, from the repo root: tests/test_m4_design_look.py, tests/test_s1d_joins.py, every tests/*judge* file, then the whole
   suite as .github/workflows/checks.yml runs it, plus its steps outside pytest (tools/plan_guard.py, tools/l1_trial.py, the
   rehearsal step with tools/ci_report.py). Fix only what the merge or steps 2-3 broke; 3 tries a fault, then report it.
   Push to desk/stage1-finish-19dec.
5. Leave a comment on PR #28: "ABOUT TO MERGE #28 <the pushed head SHA>" (gh pr comment 28 ...). If you cannot comment, make the
   last commit's first line exactly "ABOUT TO MERGE #28" instead. Help desk 3 reads PR #28 from there (Duet cannot message it).

REPORT
DUET/REPORT_JOB_39.md on the branch, pushed before the comment: main's SHA merged, each conflict and how it was resolved, the design
looks counted and the new per-Short film_judge figure, every test and check run with its result (red ones with their output),
anything left with its reason. Do not merge.
