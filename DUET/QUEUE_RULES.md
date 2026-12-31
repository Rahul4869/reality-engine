RULES FOR EVERY DUET QUEUE JOB (20 Dec 2026, owner desk). Each job file says: its MODEL, its STOP (USD, by the task's own counter),

**1 JANUARY 2027, IN FORCE UNTIL THIS LINE IS GONE: EVERY PUSH TO A BRANCH WITH AN OPEN PULL REQUEST TAKES 18 MACHINES FOR AN HOUR FROM THE MAIN UPDATE. Commit locally as often as you like, test on your own machine, and push ONCE, when the whole job is finished. Open the pull request with that push, not before. A check run of yours that is stopped is no fault of yours and is started again by the desk; do not push again because of it.**

its START CONDITION, its BRANCH and its FILES. If the start condition is not met, stop at once and say so (cost ~0).
- Repo github.com/Rahul4869/reality-engine is PUBLIC: no key, password, personal detail, e-mail or Google Sheet id in any commit,
  log, test or report.
- Files LF only and ASCII only (tr -cd '\r' < file | wc -c is 0; no byte over 0x7F).
- Touch ONLY the files your job lists (other jobs run in parallel on other files). A core.py cell goes exactly where your job says.
- NEVER change whatifs/filmjudge.py. Nothing in proving/ or shim/. No push to main, no merge, no paid run (never start a workflow
  by hand; a push's own Checks run is fine).
- Each item: a test RED before the change and GREEN after (prove red on a git-archive copy of the previous commit). Tests run with
  WI_FAKE=1 from the repo root (no keys, no network). grep tests/ before changing a line: some tests pin source text.
- The least change that meets the done line; 3 tries a fault, then write it in the report and stop.
- End: DUET/REPORT_JOB_NN.md on your branch (each commit, each test red/green, what is left and why), push, then open ONE pull
  request to main titled as your job says. Do not merge.
- ADDED 20 Dec: Tasks run on Opus (Job 40's report); each job's USD stop is for Opus. docs/CURRENT/ is GENERATED: never hand-edit
  it. Before your "ABOUT TO MERGE": merge origin/main into your branch, run python tools/gen_docs.py, commit what it changes, run
  the whole suite again, push. Merge order of the stage 2 PRs: #32 (job 40), then job 41's, then job 42's.
- His standing yes (item 936): a Task may install the repo's test packages inside its own workspace and run the full suite.
  Unchanged: no keys, no money spent, no merge, nothing on the live channel.
- ADDED 20 Dec (his plan near its weekly limit, item 941): every Task finishes on its own - report pushed, "ABOUT TO MERGE <sha>"
  commented on its PR - with no Claude Code session needed. A review Task (43/44 style) also posts its verdict line (READY /
  NOT READY + blocking items, the item-853 points: checks, money stops, no key or personal detail) as a comment on the PR it
  reviewed, for the owner's tap.
