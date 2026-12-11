CREDIT: USD 105 of 500 used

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

# PART B - ROLES B1 to B5 (week-10dec-roles-b, head 03c7784, base 0d1c6f3)

Checked on 11 Dec: `git ls-remote origin 'refs/heads/week-10dec-roles*'` shows -b at 03c7784 and -o at 0eda565 (no newer heads). Read in scratch worktrees /home/claude/roles_b and /home/claude/roles_o (detached). No product code changed. The one question for each item: does a VIEWER get a different, better video because of it, and is that proven by a test that fails without it?

4 failing tests, one per fault, in tests/test_duet_roles_b.py (commit 83495a4). They import whatifs.push, which exists only on the -b head: copy the file to that head to run it.

## FAULTS (most serious first)

FB1. B5: the push follows a winner whose follow-up HE STOPPED.
- His "Stop it" on a winner's follow-up writes status DECLINED (whatifs/breakout.py:211-213; with no ORDERED row it APPENDS a fresh DECLINED row dated now). push.order_due (whatifs/push.py:76-81) reads every Breakout_Queue row whatever its status, so that row becomes the winner of the push: a Short a day for 7 days on it, paid from the winner's part. LAPSED rows are taken the same way.
- Test: test_b5_a_winner_whose_follow_up_he_stopped_gets_no_daily_push_short (FAILS: order_due returns the DECLINED row).

FB2. B5: the push's winner Short passes the weekly safety cap.
- SHORTS_WEEKLY_CAP (10, "repetitive-content safety") is asked by ladder's own follow-up (whatifs/shorts2.py:92) and by the make-up (whatifs/makeup.py:56), never by push.order_due (whatifs/push.py:64-81). With 10 Shorts made in 7 days a push Short is still ordered: 5 a week of cadence + up to 10 with make-ups + one winner Short a day = up to 17 in 7 days. B5's own test "the weekly safety cap still bounds it" checks the cadence and the make-up only.
- Test: test_b5_the_push_winner_short_never_passes_the_weekly_safety_cap (FAILS).

FB3. B5: the winner's part spends past the month cap he set.
- governor.extras_allowed kind "push" (whatifs/governor.py:220-222) returns before the cap and the 90% guard, and the part comes from PUSH_MONEY alone (push.winner_part, whatifs/push.py:37-41), not from what MONTH_CAP_OVERRIDES holds. After his Start he lowers December to Rs 3,000 (push.stop keeps "a value he changed since" as his); with Rs 3,000 already spent a winner Short of Rs 200 is still allowed ("the push's winner part"). The same holds whenever production's real spend overran its estimate to the cap.
- Test: test_b5_the_winner_part_never_spends_past_the_month_cap_he_set (FAILS: (True, "the push's winner part")).

FB4. B1: the writers' second run before the voice is a paid call with no line in the one cost model.
- repairs.before_voice (whatifs/org/repairs.py:371, called at whatifs/episode.py:146) runs the whole writers' room again (ROOM.run_room through D4's door). costguard.lines('long') is the same with PRE_VOICE_CHECK_ON TRUE and FALSE (Rs 528.7 both): CLAUDE.md money rule 2 (every new paid call has its line) is broken, and each repaired video spends its writing twice outside the month's plan.
- Test: test_b1_the_writers_second_run_before_the_voice_has_its_line_in_the_cost_model (FAILS: 528.7 > 528.7 is false).

## THE ITEMS, ONE LINE EACH

- B1 no meeting can hold a video: YES, a viewer gets a video a record row used to hold (its tests prove it both ways); the pre-voice repair can change the script before the voice; its second writing has no cost line (FB4).
- B2 pre-mortem, auditor, monthly brief off: no video changes (by design: money and messages saved); the move of his Sheet is once and leaves a value he typed. No fault found.
- B3 the month made whole: a lost Short or long video is made up inside the month's money; no video is made twice in the paths tested. B3(a), "a Short ready 24 hours before its slot", is NOT built (the builder says so in commit 1abaa27 and tests/test_roles_b3.py:4). The carry line to him ends "Nothing to do." (makeup.py turn, kind carry, INFORM): a message that needs nothing from him.
- B4 the Partner Programme, both gates: no video changes - a line and one apply card. Shorts are counted as engaged views (ypp.progress), as YouTube counts them; the first tier's "3 public uploads in 90 days" is not counted (the card says so), though ypp.progress already reads uploads_90d (long videos only).
- B5 the push to 31 Jan: changes how many Shorts a viewer gets and adds a daily Short on a winner; ships OFF, only his Start turns it on, ends by itself after 31 Jan (India date) and its OFF is the old behaviour in every path read. Faults: FB1, FB2, FB3. Not proven either way: a winner's day-2 to day-7 Shorts are given the same premise and only the WINNER's lines ("never the same lines again", shorts2.py:380), not the earlier push Shorts' lines.

## FOR THE DESK (part B)

1. FB1-FB3 are one decision about push.order_due and extras_allowed: should a push Short obey the queue's status, the weekly cap and the month's cap like every other follow-up (the ladder's order asks all three)?
2. B3(a) is not built; PART O's SHORT_EYE_WAIT_H text counts on it ("when joined"). On join every Short waits 24 hours after it is made, with no ready-ahead.
3. A HOLD_QC long video gets a make-up AND keeps his Approve: if he approves it later, the month gets max_long_videos + 1 paid long videos. Is that his intent?
4. Should the B3 carry line ("Nothing to do.") reach him at all, or be a desk log line like B2's quiet kinds?

## TEST RUNS - PART B (Linux, CPython 3.11, CI pins; one pytest process at a time; WI_FAKE=1 WI_NO_SKIPS=1; in /home/claude/roles_b at 03c7784)

| Command | Exit | Last line |
|---|---|---|
| timeout 1800 python -m pytest tests/test_roles_b1.py -q -p no:cacheprovider | 0 | 11 passed in 2.21s |
| timeout 1800 python -m pytest tests/test_roles_b2.py -q -p no:cacheprovider | 0 | 6 passed in 0.39s |
| timeout 1800 python -m pytest tests/test_roles_b3.py -q -p no:cacheprovider | 0 | 10 passed in 1.20s |
| timeout 1800 python -m pytest tests/test_roles_b4.py -q -p no:cacheprovider | 0 | 8 passed in 0.99s |
| timeout 1800 python -m pytest tests/test_roles_b5.py -q -p no:cacheprovider | 0 | 9 passed in 1.41s |
| timeout 1800 python -m pytest tests/test_v12_v4c_13.py -q -p no:cacheprovider | 0 | 16 passed in 6.25s |
| timeout 1800 python -m pytest tests/test_v12_owner.py -q -p no:cacheprovider | 0 | 179 passed in 494.87s (0:08:14) |
| timeout 900 python -m pytest tests/test_duet_roles_b.py -q -p no:cacheprovider (copied in, removed after) | 1 | 4 failed in 0.57s |
| python tools/plan_guard.py (at 03c7784; the same with test_duet_roles_b.py added) | 1 | PLAN GUARD: RED / tests/test_k12_voice.py:147: K11: model name typed in code (must come from Models tab) - inherited from base 0d1c6f3, not from B1-B5; fixed on join by 71693d2 |

## NOT RUN (part B), AND WHY

- The whole suite on 03c7784, the rehearsal and tools/sweep.py: rules (one pytest process, never the whole suite; job 9 runs the join).
- The suite files that import makeup/push/governor/shorts2/manage beyond the touched ones (test_v12_money, test_v12_ladder, ...): left to job 9's pass on the join head.
- tests/conftest.py is touched (OLD_ROLES_B); it runs with every file above.

# PART O - his touches O1 to O4 (week-10dec-roles-o, head 0eda565, base 88b65b2)

1 failing test in tests/test_duet_roles_o.py (commit 83495a4). It imports whatifs.touches' behaviour of the -o head: copy it there to run it.

## FAULTS

FO1. O1: his topic takes the day a viewer was promised.
- A format-B Short ends on "what tomorrow brings" (formats.SHORTS['B'] ending next_day) and the next B Short is that series' next day (shorts2._series). pick_topic takes his topic first (whatifs/shorts2.py:281, before the series at :284): the viewer promised day 2 gets his topic instead, and because _series reads the newest made B Short, the open series is never told again. With OWNER_READBACK_ON FALSE the same call returns day 2 (checked in the test).
- Test: test_o1_his_topic_never_breaks_the_open_series_a_viewer_was_promised (FAILS: series None, his premise).

## THE ITEMS, ONE LINE EACH

- O1 read-back: a topic he sends becomes the next Short (a viewer gets a different video; its own tests prove it), but it breaks an open series (FO1). His wish is now used for ONE video unless he taps Always, and a recognised order now waits for his Do it; both read-back rows leave after 72 hours with no reminder (DESK_ASK_KEEP_H).
- O2 weekly pick: his tap adds 1.5 points to the judges' score of a premise (a different topic can be made; proven by test_roles_o); no tap = the old choice. No fault found.
- O3 his eye: a Short he stops stays off every platform (a viewer does not get it; proven); every checked Short now waits SHORT_EYE_WAIT_H (24 h) after it is made, winner follow-ups included (shorts2.py:1229 has no exemption), and each is an urgent message whose silence suffices. The retry of a Short whose silence fell while uploads were closed exists (specials.ready_sweep, every tick).
- O4 two measures: lines on his panel only; no video changes (by design).

## FOR THE DESK (part O)

1. FO1: his topic after the open series' next day, or a series closed with a last day before his topic takes the B slot?
2. O3 delays every Short 24 hours, including a winner's follow-up (and, on join, B5's daily winner Short) whose clock is the point: exempt follow-ups, or shorten the wait?
3. O3 is one urgent message per Short (5 a week, more under the push) where his silence posts it: a message that needs nothing from him for an owner with 1-2 minutes a day.
4. O1 makes a recognised order wait for a second tap that expires silently after 72 hours: he types an order and, if he misses the row, nothing happens and nothing says so.
5. Join conflict to settle: B's cadence counts a Short by shorts2._unmade, O's by _unmade or _kept (a Short he stopped is "kept"); makeup.short_lost (B3) counts only unmade ones, so a Short he stopped is neither made up by B3 nor counted - the join must pick one reading.

## TEST RUNS - PART O (Linux, CPython 3.11, CI pins; WI_FAKE=1 WI_NO_SKIPS=1; in /home/claude/roles_o at 0eda565)

| Command | Exit | Last line |
|---|---|---|
| timeout 1800 python -m pytest tests/test_roles_o.py -q -p no:cacheprovider | 0 | 23 passed in 4.59s |
| timeout 900 python -m pytest tests/test_duet_roles_o.py -q -p no:cacheprovider (copied in, removed after) | 1 | 1 failed in 0.25s |
| python tools/plan_guard.py (at 0eda565; the same with test_duet_roles_o.py added) | 0 | PLAN GUARD: GREEN |

tests/test_roles_o.py is the only test file the -o head adds; tests/conftest.py is changed (2 lines). On this branch (duet/roles-check, from roles-r) the guard stays RED from the inherited test_k12_voice.py:147 line only; the two new files add nothing to it.

## NOT RUN (part O), AND WHY

- The whole suite on 0eda565, the rehearsal and the sweep: rules (job 9 runs the join).
- The suite files of the modules O touches (desk, notify, specials, wa, dash): left to job 9; mission_control.html not opened in a browser.

## COMMITS (duet/roles-check, parts B and O)

- 83495a4 failing tests for ROLES PART B (B1, B5) and PART O (O1)
- this report (parts B and O)
