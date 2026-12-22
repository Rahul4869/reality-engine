# REPORT LEARN - the Shorts learn from their own results (22 Dec 2026). Branch desk/learn-22dec, from batch2-now be5691f4
B, A, C, D, E are built, each red then green, a commit a part, pushed. F is not built. Rupees a month: B, A, D 0; C no new call, but the daily comment call that had nothing to read has work again: at most about Rs 6 (INFERRED: costguard.py:503, Rs 0.2 a day, already in the estimates); E one paid call a week less.
Version values, before = after (CHECKED): film judge 6c6385c10ac3, stills look 08c469298573, topic gate fd6dc0647683.

## What works now that did not (file:line; live caller; cell = default)
- B An opening is no longer dropped on noise, never for good. brain.py:91 `_pooled`, :98 `update_library`. Caller manage.learn:1147 -> brain.daily:350. BRAIN_RETIRE_P 0.05 (was 0.3; his cell moves once, manage.py:1455), BRAIN_VIEWS_CAP 300 counted views a Short, floor 2,000; a retired kind is tried again after 60 days. 16 tests, 12 red before.
- A Ten Shorts of one form in a row under 900 views at 48 hours: the code decides. coldstart.py:120 `form_fail`, :133 `form_turn`; shorts2.py:653 `_turned`, called in run:2412; one line to him per ten Shorts (:157 `form_tell`, manage.learn:1065). FORM_FAIL_N 10 (0 = off), FORM_ALT empty: he is told no second form is proven, nothing is switched, no Short is held. 18 tests, all red before.
- C Viewers' own "what if" comments under our Shorts become subjects. viewers.py:22 `_shorts`, :31 `collect`; weekly manage.py:1175, and daily for a Short past 1,500 views at 48 hours :1127, right before the miner :1129; insights.py:109 takes them once. VIEWER_QUESTIONS_ON TRUE (existing), COMMENT_MINING_DAILY_CAP 10 (existing). Name and words emptied at 21 days (smallwatch.py:281), never in a backup zip (caretaker.py:149). 17 tests, 10 red before.
- D One rule at a time on trial, every second Short told to follow it; ten a side, ten points more viewers staying = kept, less = "not shown at our size"; closed after 90 days. playbook.py:186 `short_arm`, :211 `credit_shorts`, :244 `judge_shorts`; shorts2.run:2434 and `_rules_and_brief` :846 (asked at :933); daily in brain.daily:350. SHORT_TRIAL_ON TRUE, SHORT_TRIAL_PLAYS 10, SHORT_TRIAL_MARGIN 0.10, SHORT_PLAYBOOK_RULES 2 (0 = no trial). The list data.py:160 SHORT_TRIALS ships EMPTY. 26 tests, all red before.
- D changes one thing at once, trial or not: the long videos' rules leave the Shorts' writing prompt (none was ever judged on a Short).
- E The weekly paid rule research rests while no long video was public in 60 days (manage.py:901, :930); the weekly scout watches eight what-if Shorts channels. TREND_CHANNELS moves once, only from the old list word for word (manage.py:1466, from learn:1036 and setup:2514). 6 tests, 4 red before.

## Decide before the restart
- THE DESK: two Observatory patterns for Shorts (aspects.py:104 "ends on loop", :105 "ends open") can take D's slot by themselves once the Board says "test", as the design's point 6 asks. They are counted over several owners' channels: the very rule of YouTube that F waits for. Read it first, or set OBSERVATORY_ON FALSE.
- Where the Observatory already counts over several channels (F): observatory.py:338 `count` (channels at :358), :369 `is_pattern` (10 differing pairs from 6 channels, :20-21), :404 `memo_for`. `pick` :182 compares inside one channel only.

## What the papers had wrong, or I decided
- B: "back to testing" alone would be dropped again the next morning, so the second look lasts 60 days. With the cap, "proven" or "retired" needs at least 7 Shorts of a kind: both will be rare.
- A: a later Resume starts the count again. It asks shorts2._judged_form when the hit path brings it, and works without (CHECKED with a stand-in only).
- D: one more column, `since` (the 60 and 90 days need it). Only the desk's list and the Observatory may take the slot; a judge's opinion stays parked. The verdict is on "was told to", not on "did it".
- D at 23 Shorts a month: twenty Shorts are about a month a rule, and only about ten points or more can be seen (INFERRED from the design's numbers).

## Tests (WI_FAKE=1, this container)
- Rehearsal (WI_FAKE=1 WI_SMALL=1): GREEN on 5db980bb. My five files: 83 cases green. Four breaks made on purpose in D and E were each caught.
- 51 nearest files on 5db980bb: 1109 passed, 2 red. One was mine and is mended (test_v91_matrix: E's move had to stand on its list; 30 of 30 now). The other, test_v12_owner row27, passes alone three times here and on be5691f4: red only beside other tests, no line of its road is changed here (INFERRED: not mine).
- 234 further files that name anything I touched: 4108 passed, 3 red, none mine (CHECKED). test_job3_short_formats (a made Short of format B) and test_onepr_g (s1, the name mark's height) fail the same way on be5691f4 here; test_integration (no model names) trips over my scratch folder's path and is green in the repo.
- Pins moved by design: test_v11_brain (6 -> 7 Shorts), test_b3_variety, test_job57_slate, test_v12_release (last columns of Specials), test_update_shorts (long rules in a Short), test_v87 (a public long video), test_v91_matrix. Plan guard GREEN, docs regenerated.

## NOT CHECKED
- The other test files (about 270) did not run here; the machine is too small for the whole suite.
- Everything against the real YouTube and the real Sheet: the author's channel id in a comment, the comment quota, the one-time moves on his live cells, the new columns. Whether the eight handles still exist.
- Comment_Queue (long videos' comments, asleep) still keeps names and words past 21 days: not touched. A subject made from a comment stays (the cleaned words and the comment's id).
- Others touch the same places: shorts2.run and the end of ENFORCEMENT_MATRIX.md (desk/hit-22dec), core.py, manage.py.
