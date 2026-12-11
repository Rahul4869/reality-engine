CREDIT: USD 74 of 500 used

# JOB 17 - the roles list: a stranger's review and a Linux pass (part R)

Branch duet/roles-check, from week-10dec-roles-r head e64a43f (base 0d1c6f3). On 11 Dec 10:40 UTC only week-10dec-roles-r exists; week-10dec-roles-b and -o do not (git ls-remote origin 'refs/heads/week-10dec-roles*'), so B1 to B5 wait for their branch. No product code changed. The one question for each item: does a VIEWER get a different, better video because of it, and is that proven by a test that fails without it?

8 failing tests, one per fault, in tests/test_duet_roles_r.py (commit 35a9974).

## FAULTS (most serious first)

F1. R1 and R5: the digest ranks Shorts on engaged views divided by views - the measure ladder.rank and CLAUDE.md forbid ("a looping Short's replays are views").
- A Short with 200,000 views and 80,000 engaged views is named the WORST beside one with 60 views (40% < 90%). R5 then spends the week's research asking why viewers LEFT the Short that broke out, and every writer reads that verdict.
- Tests: test_r1_the_digest_never_calls_the_breakout_short_the_worst, test_r5_research_never_asks_why_viewers_left_the_breakout (both FAIL).
- Must change: whatifs/org/learning.py:1617 (best/worst = max/min of m["engaged"], the share), read by whatifs/org/rnd.py:208-230 (results_questions).

F2. R6: the viewers' verdict drops the better rule on the same share.
- learning._short_shares (whatifs/org/learning.py:1434-1439) judges a rule by engaged / views. A rule whose Shorts earned 4x the engaged views (5,000 views, 2,400 engaged against 1,000 and 600) loses 48% < 60% and is thrown out by the one writer of the rule text.
- Test: test_r6_a_rule_whose_shorts_earned_four_times_the_engaged_views_is_not_dropped (FAILS).

F3. R6: with OPTIMIZER_ON FALSE the viewers still rewrite the rule text - OFF is not the old behaviour.
- card_prompt gives the writers no rule text when the optimizer is off (whatifs/org/learning.py:1314), yet opt_viewers (whatifs/org/learning.py:1447-1452) asks only OPT_JUDGED_BY_VIEWERS, judges Shorts that never read either rule, and rewrites tab Card_Text.
- Test: test_r6_with_the_optimizer_off_the_viewers_never_rewrite_the_rule_text (FAILS).

F4. R4: subscribers per VIEW mark the looping Short down.
- ladder.rank weighs subscribers per ENGAGED view; R4 (whatifs/org/strategy.py:84-98, short_arm_items, SUBS_EVIDENCE_WEIGHT) weighs subscribers per view. Two formats with the same engaged views and the same subscribers per engaged view: the one that loops (5x views) is marked down - R4 pushes the channel away from the loop that makes a Short break out.
- Test: test_r4_a_looping_short_is_not_marked_down_for_its_replays (FAILS).

F5. R3: what the learning core learns about a Short's drive never reaches a Short.
- brain.update_library writes short:psyche:<drive>; palace.sync_brain mirrors it with _FAMILY's default (["D4"], ["writing"]) (whatifs/org/palace.py:914 and :928) - the LONG video's writers. The Shorts Studio (D14) never gets it: R3 pays to learn and changes no Short.
- Test: test_r3_what_the_learning_core_learns_about_a_shorts_drive_reaches_the_shorts_writer (FAILS).

F6. R5: "asked less" does nothing for the channel's own questions.
- rnd._less (whatifs/org/rnd.py:263) halves a kind's priority per no-use mark; rnd._pick (whatifs/org/rnd.py:505-511) then puts EVERY source=results question first whatever its priority. A results question at 1.1 still takes the week's slot ahead of a gap at 9.
- Test: test_r5_a_kind_marked_no_use_three_times_is_not_still_asked_first (FAILS).

F7. R7: the losers' first lines are a column nothing reads.
- shorts2._lost_lines (whatifs/shorts2.py:362-373, written at :431) fills Card_Contests.lost_lines; no code under whatifs/ reads it (no learner, prompt or judge). A row that changes no video.
- Test: test_r7_the_lost_first_lines_have_a_reader (FAILS).

## THE ITEMS, ONE LINE EACH

- R1 one results digest read by every writer: the viewer's video changes (the writers read it), but for the worse where a looping Short is called the worst (F1). Its own tests pass.
- R2 trends and occasions reach the Shorts: no fault found; tests/test_roles_r.py covers it and passes.
- R3 a Short's paid tags reach the learner: they reach the learner, not the Shorts writer (F5): no Short changes.
- R4 subscribers per 1,000 views as a second evidence line: changes which format is made, in the wrong direction for looping Shorts (F4).
- R5 research asks the channel's own questions: it asks the wrong question of the breakout (F1) and ignores its own "asked less" mark (F6).
- R6 the optimizer judged by viewers: can drop the better rule (F2) and acts with the optimizer off (F3).
- R7 three scripts, one winner: the winner changes the video (proven by its tests); the kept losing lines change nothing (F7). No money paid twice was found in the three-script path.
- B1 to B5: not reached; week-10dec-roles-b does not exist yet.

## FOR THE DESK

1. Which measure ranks a Short across the company: ladder.rank's (engaged views and subscribers per engaged view) or R1/R4/R6's shares. F1, F2 and F4 are one decision; the fix should be one shared measure.
2. Whether OPT_JUDGED_BY_VIEWERS should require OPTIMIZER_ON (F3), or the rule texts be judged only when the writers read them.
3. Where a Short's lesson belongs: give _FAMILY a "short:" family that goes to D14 (F5), or stop paying to learn it.
4. Keep or drop Card_Contests.lost_lines (F7): give it a reader (the next writer's "do not repeat" list) or stop writing it.

## TEST RUNS (Linux, CPython 3.11.18, CI pins; one pytest process at a time)

| Command | Exit | Last lines |
|---|---|---|
| cd /home/claude/roles && WI_FAKE=1 WI_NO_SKIPS=1 timeout 1800 python -m pytest tests/test_roles_r.py -q -p no:cacheprovider | 0 | "27 passed in 82.81s (0:01:22)" |
| cd /home/claude/roles && WI_FAKE=1 timeout 900 python -m pytest tests/test_duet_roles_r.py -q -p no:cacheprovider | 1 | FAILED test_r6_with_the_optimizer_off...; FAILED test_r3_...; FAILED test_r7_...; FAILED test_r5_a_kind_marked...; FAILED test_r4_...; "8 failed in 1.64s" |
| python tools/plan_guard.py (on e64a43f and on this branch alike) | 1 | "PLAN GUARD: RED" / "tests/test_k12_voice.py:147: K11: model name typed in code (must come from Models tab)" - inherited from base 0d1c6f3, not from R1-R7; the join head fixed it in 71693d2. The roles branch needs that fix before its Checks can pass. |

tests/test_roles_r.py is the only test file week-10dec-roles-r adds; tests/conftest.py is changed (2 lines). The other suite files that import the touched modules (learning, rnd, strategy, shorts2, brain, core, manage, occasions, runner, room) are run in job 9's full pass on the join head, not here.

## NOT RUN, AND WHY

- B1 to B5: their branch does not exist yet; this report gets a part B when it appears.
- The whole suite on the roles head: rules (loaded machine; job 9's shards run beside it).
- The month's turn and 31 Jan for the roles items: they belong to B3/B5.

## COMMITS (duet/roles-check)

- 35a9974 failing tests for ROLES PART R (R1, R3, R4, R5, R6, R7)
- this report
