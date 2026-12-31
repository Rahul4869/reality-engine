# Report, job 101: not built, its base is missing

Branch duet/job101-openings, from duet/job100-smallstops (the branch of the last finished job). Nothing built. Money: none.

JOB_101.md says: build it only when both job 88 and desk/part2-1jan stand in the base, else write that here and stop.
Neither stands in this base (checked 1 Jan 2027, about 00:40 UTC):
- job 88: its branch duet/job88-pieces exists on GitHub, but none of its commits is in this branch's history.
- desk/part2-1jan: the branch exists on GitHub, none of its commits is in this history, and no code here reads Instagram's skip rate
  (grep for reels_skip_rate in whatifs/ finds nothing). Without it no piece can be judged, so the learning would have nothing to learn from.

Stopped here, as the job says. No file outside this report is changed.

What is needed to build it: this branch (or the one the desk names) laid on desk/part2-1jan and on job 88's branch; then
whatifs/scenecut.py keeps the opening's kind on each piece's row and offers the kind with the lowest middle skip rate twice as often,
after five judged pieces of each of at least two kinds, as JOB_101.md says.
