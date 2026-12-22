# REPORT_HIT - C5, the four points of the first public Short (branch desk/hit-22dec, 22 Dec 2026, from main 844a592f)
All cells below are on by default. No paid call, no workflow, no pull request. C = CHECKED by a test or read in the code, M = MEASURED offline, I = INFERRED, N = NOT CHECKED.
## What works now that did not
1. A HIT COUNTS BY PUBLIC VIEWS (C). `breakout.hits` (breakout.py:169), called at every tick by `breakout.monitor` (:198 <- manage.py:559). 20,000 views at hour 9 with 44% engaged is ordered at once, 19,999 is not. Cell HIT_VIEWS 20000 (0 = off). With 3+ Shorts of history it must also be 3 times our usual (SHORTS_BREAKOUT_X). The marks at 24 and 48 h stay under it.
2. THE SUBJECT IS A JUDGED ONE (C). `shorts2._new_subject` (shorts2.py:263), called by `pick_topic` (:463 <- `run`). A READY row of the bench, the winner's family first among the best five, through the topic gate; never the writer's own. Empty bench = today's road. Cell FOLLOWUP_BENCH_ON. The made Short marks its row USED; an order held twice is given up (`given_up` :275), counted in the order's own plan. A long video's follow-up keeps today's road.
4. NO SETTING STOPS ALL SHORTS (C). `shorts2._judged_form` (:2013, called in `run` :2063): a form with no JUDGE row is refused with a WARN line and the Short is made in D. With no judge at all the door stops the run, as before. No cell: it is the guard.
3. LAST CODE COMMIT BUT ONE, 4f8fdfdd (can be left out alone). Neither desk/slate-22dec (shortab.py:806) nor duet/job57-slate (:805) does it. The QUESTION stands from 0.0 on main already, as the top line (`shortab.ass`, `t = 0.0` :794) - in the writer's six words, not the title's sentence. So only the COUNT was built (:802-818 <- shorts2.py:1624): form D's first label from 0.0 under that line. Cell SHORT_COUNT_FIRST_ON. I drew the frames and looked: close under the line it read "TEN TIMES 1.8 METRES", so COUNT_GAP keeps clear space.
## One hit, push ON and the ladder's order
Before (main): 1 (BRK) + up to 5 (PSH) = 6, two pots; 7 seen over a month's turn (M, a test was red on it). His Stop after the first follow-up did not stop the push.
Now: one row, FIVE in all, one a day, so 5 days; both kinds count, also over the month's turn (push.py:97, :104); his Stop ends all of them (:100). (C)
Cost, simulated hour by hour with the real order and money functions at code defaults (M; his live cells N), a Short at Rs 515 (the papers say 478-553):
| Hit found | Push | Last month's leftover | Follow-ups made | Extra |
|---|---|---|---|---|
| 27 Dec | on | 0 | 3 (days 0, 1, 5) | Rs 1,545 |
| 5 Jan | on | 0 | 1 (day 0) | Rs 515 |
| 5 Jan | on | Rs 800 | 3 (days 0, 1, 5) | Rs 1,545 |
| 27 Dec | off | 0 | 1 (6 hours later) | Rs 515 |
| 5 Jan | off | 0 | NONE: the money kept for long videos refuses it | Rs 0 |
| 5 Jan | off | Rs 800 | 1 (at once) | Rs 515 |
So the money, not the count, decides. The refusals are the money stops doing their work; I loosened none. It needs a decision of the desk before January.
STILL OPEN until desk/threemends-22dec is in: a push order the money refuses is asked again every hour and no planned Short is made meanwhile (M: 6 days without one in the 5 Jan case with no leftover). It is on main too, but point 1 makes it likelier. Join both together.
## Joining with desk/threemends-22dec (it is in batch1 and batch2 already)
It clashes in push.py, ladder.py, shorts2.py, core.py, CONCEPT, MATRIX (M, dry run). It says SEVEN push Shorts (his item 640) beside the ladder's one = up to 8; the ruling says five; ONE_OWNER says seven while the push is on. I kept the smaller. To have seven IN ALL: keep its `most`, count with `SH._followup(r)` as here, keep my line :104 with `most`. Its `made` in `_tell_fit` counts by the winner's premise: with point 2 it would always say 0; count `_followup` rows since the order instead (I).
## Tests
Red first, then green (M): tests/test_hit_22dec.py, 28 tests (point 1: 5 red; one owner: 4; point 2: 9; point 4: 6; the others guard what already held), tests/test_hit_count_first.py, 6 tests (3 red, then the clear space).
All 166 files that name breakout, ladder or push: 3,484 passed, 2 failed; with 36 more: 202 files, 3,875 passed, the same 2 failed. Both fail alike on unchanged main: test_onepr_g (name mark 135 px against 134.4) and test_job3_short_formats (format B's sound at second 20). test_lifetime 24 passed. 48 files, every one that touches the push, ran on the last code commit, the others one commit earlier. Rehearsal GREEN, plan guard GREEN, gen_docs no diff.
Older tests changed BY DESIGN: test_v12_ladder (99,999 views became 19,999; one test runs with FOLLOWUP_BENCH_ON off), test_seed_s (the subject is a judged row, not the winner's own).
## Money stops, unchanged (governor.py is not in the diff)
governor.py:267 `extras_allowed` (push :276, breakout pocket :291, 90% guard :293, growth allowance :297), :301 `_production_kept`, :78 the pocket; push.py:51 `winner_left`; shorts2.py:331 `_budget_ok`, :143 `cadence`, :286 the ten a week, :2074 and :2141 the two doors in `run`. PUSH_WINNER_SHORTS_MONTH stays 5 and now counts more, never less.
version(), before = after: filmjudge 6c6385c10ac3, stillsproof 6531934f93dd, topicgate fd6dc0647683. Main moved during the work (2e11ff7e): there stillsproof is 08c469298573, by its own pull request #54, not by this branch. A dry run joins it with a clash in SYSTEM.md only (made again by tools/gen_docs.py).
## Wrong in the papers
"A test in test_lifetime is red": it is green before and after. The prototype's `order_tried` wiped the plan at the first try: mended here.
NOT done: everything under CAN WAIT A WEEK. N: a live run, his Sheet's cells, the real font on GitHub's machine. Files others also touch: core.py, shorts2.py, shortab.py (slate, beat), ladder.py, push.py (threemends), SYSTEM.md.
