# REPORT JOB 98 - three small stops (branch duet/job98-small-stops)

Built whole. BRANCH: starts from duet/job96-question (the last finished job of list A), so it holds Jobs 88 and 96 too. No pull request
(the desk opens it). Nothing merged, no paid run, no workflow started by hand, no money cell touched. Items 1, 2 and 4 are one commit
(565449c5, they share room() and _no_paper's lines), item 3 its own (c3422a4f); both red first; one commit mends two older tests.

## What changed (file:line)
- ITEM 1 comicfilm.py:2331 `_first_over_full`, used in _no_paper: a full stock lets ONE paper through when the first idea waiting carries
  longlearn's 'first' mark and no ready or ordered paper carries it. Every other question of _no_paper and the money doors stay.
- ITEM 2 comicfilm.py:909-955: `where_broke` (deepest function of ours in the error), `_commit` (GITHUB_SHA), `_ours` keeps broke_at {where,
  commit, since, at} on the paper; a film whose voice is paid that breaks at the same place for 24 h (OURS_LAY_H) is laid aside by
  _lay_aside() with all it has. If the film before it was laid aside at the same place under the same commit, `ours_stop` is set and one
  card 'pipeline_stop' goes (once per place and commit); `_our_stop` closes room() until another commit or a new month.
  Looked first: _refused_row() stops only the writing of papers after 3 refusals of one step, and OURS_MOST rests a film one day; neither
  lays a paid film aside or stops a third film. They stay as they are.
- ITEM 4 comicfilm.py:4561-4583, 4639: until the 25th (LAST_PLACE_DAY) the month's last place goes only to a 'first' idea; a full month
  begins ONE 'first' film above the number when no film above it ran this month and the money doors say yes (week, facts.held, by-hand
  stop, voice rest, paintalive.affordable, films left). governor.films_now does not exist on this branch: governor.long_kept is asked in
  its place. The last line of room() only gains `and not _our_stop(now)`.
- ITEM 3 .github/workflows/checks.yml:14-16, 53: one group per pull request, cancel only for pull_request runs (main and starts by hand have
  groups of their own); 'bitten' 120 minutes. tests/test_private_minutes_29dec.py: the one line follows.

## Red and green
- tests/test_job98_stops.py, 7 tests: all 7 RED on a git-archive copy of duet/job96-question, all 7 GREEN here.
- Older tests: 101 film files on the base and here (WI_FAKE). Two turned red and are mended: test_alarms_24dec (the new stop needed its own
  name: notify.py STAND "New long films wait", never "Production stopped") and test_k30_waits G7 (a paid film our code breaks is now laid
  aside after a day, not given up after 3 days: its last line says so). test_v12_b10's unpacked package fails here only for want of opencv.
- Plan guard GREEN; docs generator: no change. Workspace: no opencv or time-machine (their tests cannot run here).

## What it costs a film
- Nothing new. Item 2 saves the days and the second voice a repeated crash of ours would cost.

## Settings cells
- None new.

## NOT proven without a real run
- That GITHUB_SHA is set where films run: if it is empty, every commit counts as the same one and only a new month opens the stop.
- That the concurrency group cancels on GitHub as written (read, and tested on the file, not seen on a run).
- That longlearn's 'first' mark is set on a real hit's next part (PR 92 is not in this branch).
