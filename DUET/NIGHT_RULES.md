# Rules of the night of 31 December (they stand above QUEUE_RULES.md where the two differ)

- Read DUET/QUEUE_RULES.md first: public repo (no key, no name, no address, no Sheet id, no text of any story of ours anywhere: examples are invented and neutral), LF and ASCII files, nothing in proving/ or shim/, no push to main or v12-organisation, no merge, no paid run, no workflow started by hand.
- You work alone. Ask nobody anything. Where the text is silent take the simplest way that serves a viewer, and write it in your report. MODEL Opus.
- Start from origin/main on your own branch (named in the job). Push after every finished part, so that a stop loses nothing.
- Every change has a test that is red before and green after. Whole suite with WI_FAKE=1 in your own workspace, then the pull request's own checks. checks.yml has steps outside pytest (free rehearsal, plan guard, docs): run them too.
- Money: every paid call stays under the film's own stop, is counted in the ledger like its neighbours, and is named in the pull request with its price. No money cell and no limit is raised.
- Done is: a DRAFT pull request to main, all checks green, DUET/REPORT_JOB_NN.md on your branch in at most 60 lines: what changed (file:line), red and green, what it costs a film, which Settings cells must be set and to what, what is NOT proven without a real film. Never write "works" for a thing you only read.
- LAST HOUR: 23:30 UTC. What is not whole by then is taken out of the pull request, not left half built.
- When your job is done, look at your list again (DUET/NIGHT_A.md or DUET/NIGHT_B.md on branch duet/queue-20dec, git fetch first) and do its next job. If nothing new stands there, wait ten minutes and look again, until 23:30 UTC.
- ADDED 1 Jan 00:30 IST: branches are not joined with one another. Each job is an update of its own with its own pull request to main. A job that needs an earlier one of the same list starts from that job's branch and says so in the first line of its pull request; every other job starts from origin/main. Touch as few shared lines as you can.
