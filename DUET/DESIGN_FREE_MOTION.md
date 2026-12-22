# DESIGN: FREE MOTION ON MODAL (22 Dec 2026, builder; branch desk/freemotion-22dec, cut from desk/motion-22dec 64a14129)
Words: CHECKED = file:line read here | SOURCE = the maker's own page or client read today | COMPUTED = from FREE_MOTION_RESULT.md's measured figures | NOT PROVEN = only the real proof shows it.

## In one line
All clips of a form-D Short are asked for in ONE call, on ONE machine, just before today's maker would buy the first; a clip that comes home whole is taken, every other shot is bought from today's maker by today's own line of code.

## The places (CHECKED on this branch)
| What | Where |
|---|---|
| The clips pass; the new call stands before its loop | whatifs/shorts2.py:1577 |
| The one line where a clip is bought (the choice of maker) | whatifs/shorts2.py:1595 -> whatifs/looks.py:283 `clip` (it gets `free=`: that file goes through the same shape check, else `sellers.buy` as today) |
| Today's money stops, untouched | whatifs/sellers.py:27 `door`, governor.py:569, shorts2.py:317 `_budget_ok` |
| The pipeline's side (new): switch, USD count, child process, checks, his one line, the proof | whatifs/freemotion.py |
| The Modal side (new, stands alone: it imports nothing of ours) | whatifs/cloud_motion.py |
| The month's count (new tab, one row a run) | core.TABS `Free_Motion` |
| The freed rupees kept out of the plan | governor.py:422 `production_room_inr` |
| His one line | whatifs/dash.py:1193 (the Videos card) |
| The job that makes Shorts: keys, client in its own folder | .github/workflows/special.yml |
| The proof, started by hand | .github/workflows/free_motion.yml |

## The money stop, three walls
1. BEFORE: what is left of FREE_MOTION_USD_MONTH (18) must hold the run (else not started). The run's most (1.6 times its measured need, at most USD 1.50, never more than what is left) is written as spent on tab Free_Motion and read back. Not written = not started. The row is set to the count only after the run was closed; a crash leaves it at its most: high, never low.
2. INSIDE: the machine counts itself (60 s for the start nobody sees) and ends itself at the run's most; Modal's own time-out is the same figure. No retries, one machine.
3. OUR SIDE: a clock closes the run at its most, at a second start (Modal may restart a run by itself), or at the time limit. The outer wall is his: Modal's own spend limit at 0 (report).
The month is the calendar month in UTC: Modal's billing cycle (SOURCE: client 1.7.1, `billing.summary`). Weights: 1 TiB of storage and 1 TiB of traffic a month are free (SOURCE: modal.com/pricing, 22 Dec).

## The time
Limit = the smaller of 20 minutes and what the Short's 60-minute job has left above MAKE_MIN (20, shorts2.py:87), so today's maker always still fits. No machine after 5 minutes = busy = today's maker.

## The sum (COMPUTED: USD 0.00261 a machine second, 212 s a start, 1.88 s a clip second at 832x480, 4.09 at 1280x720)
| | 832x480 | first 3 clips at 1280x720 |
|---|---|---|
| December, 12 Shorts of 49 s | 9.5 | 10.6 |
| January, 23 Shorts as the share plans them (about 6 clips) | 16.3 | 18.4 |
| January, 23 Shorts, 1,170 s | 18.5 | 20.6 |
The sharp opening passes the brief's line (under 22) but not the stop of 18: the last Shorts of January would be bought. It is built behind its own cell and ships OFF.

## The freed money
Every free clip leaves Rs 20.48 (USD 0.175 x 117) unspent. The clips' share (governor.py:875 `motion_share`) would turn that into more clips by itself, so `production_room_inr` takes it out: plans, words and order stay as they are. `freemotion.freed_inr` is the one number to read.

## What could break
- The client's words: it knows the workspace name. It runs as a child process whose output goes nowhere, with only the two keys; it hands back codes, never text.
- A word the client changes, a model that disappears, a refused card: every one ends as "today's maker".
- Modal keeps a run's pictures and clips for a while in its own store (NOT PROVEN how long); we leave no file there.
- NOT PROVEN until the hand-started run: clips streamed home one by one (the test used files on a disk), the client on GitHub's machine, the 5-minute wait.
- There is no "eye on the clip" on this branch for ANY maker (P1's pull request D is not built). When it comes it stands after looks.clip and sees free clips too.
