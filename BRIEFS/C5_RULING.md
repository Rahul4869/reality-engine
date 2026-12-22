# C5 RULING - Fable, 22 Dec 2026 (judge of C5_CHECKPOINT.md; rules, builds nothing)
CHECKED = read by me on origin/main 844a592f (no fetch made; the design read b0a4b98c) | MEASURED / RUN = the design's or the research's count, not re-run | SOURCE = our notes | INFERRED | NOT CHECKED.
NOT CHECKED by me: his live Sheet (rupees below are code defaults), pull requests 47, 48, P2, Jobs 56, 57, the prototype, any film.

## VERDICT
BUILD IT, SMALLER, IN ANOTHER ORDER. The hit path goes first; one part of it must be live on the day of the first public Short. The pair sight / man keeps the test slot as the LAST piece: it cannot answer before about 26 January (INFERRED), too late for the 31 January bar; kept because the pipeline must learn alone after 10 January. The two stronger findings (5 new pictures in 18 s; question and counter from 0.0) get NO test slot: each goes on EVERY Short.
Three corrections: (a) the winner money pays ONE extra Short, not "about two"; (b) main today would REFUSE a follow-up to a 20,000 Short of ours: the day-one fault; (c) two owners would follow one hit (ladder and push).

## Q1 THE PAIR - ACCEPTED, DEMOTED
- Number, as designed: 10+ Shorts AND 300+ counted views a side, gap 10+ points of the share who stay, at most 50 views a Short, the loser keeps every fifth.
- Attack 1, the 18-second finding. Strong between channels (10 against 7, p 0.001, MEASURED, ALGORITHM_GAPS 0.3), 12-12 inside channels, and its arm B is the slow dark film he rejected: a test would spend half of 23 Shorts on the known-bad arm. NOT a test: a rule for all, already built (SOURCE ALGORITHM_GAPS build 8; filmjudge.py:40-41 not re-read), read for free by how many Shorts reach 900 at 48 h.
- Attack 2, the counter from 0.0. Silent promise by 3 s in 11 of 11 hits, ours 0 of 5 (MEASURED, LAUNCH_SLATE 1); the twin 73,428 -> 1,755,729 is n = 1, three changes. Holding it back from half the Shorts costs expected views, and only some stories have a count. NOT a test: the question on screen from 0.0 on every Short, the counter where the story has one. Label start: `a = max(start, top_s if pr else 0.0)` (shortab.py:805, CHECKED); that top_s is 2.8 s: NOT CHECKED. Whether Job 57 already does it: NOT CHECKED; the builder reads it first.
- Why sight / man keeps the slot: neither arm is believed worse (a figure on frame one was noise, 3-1, SOURCE design 7.1), so alternating costs nothing.
- Weight of its answer: LOW. (1) 20-24 Shorts plus about 6 days, starting at Short 6 (the slate's five are fixed). (2) Under 900 views a Short did not get the first test: a stay share on 14-53 views may not carry over to the feed (INFERRED). (3) That a higher stay share brings pushes is not shown.
- Breaks: four pinned tests of test_b3_variety.py; the stills proof never saw a first picture with no figure (design 5): before FAIR_TEST_ON is TRUE one `sight` still goes through the stills judge. Fails -> the cell stays FALSE, he is told in one line.

## Q2 A HIT SKIPS THE ANALYTICS GATE - YES, AND IT IS THE DAY-ONE PIECE
- Number: 20,000 public views AND 3 x the 48-hour median once history exists.
- Evidence: after a 20,000+ outlier the next ten uploads did x2.2 (chance x1.2), 39 channels (MEASURED, ALGORITHM_GAPS build 4). Medium; nothing on speed: "within 24 hours" is our choice.
- The fault today: a paid follow-up needs engaged share 0.60 and 70% watched (core.py WINNER_ENGAGED_MIN, WINNER_APV_MIN; breakout.py retention_gate, analytics_verdict, CHECKED). Ours: 44% (61 of 140, MEASURED, tiny). A 20,000 Short at 44% is answered "not followed", or waits up to 72 h. At risk if the views were loops: about Rs 500.
- 1,500-19,999: the old bars stay, nothing paid there: small spikes led nowhere (3 of 3, MEASURED).
- Breaks: test_v12_ladder.py:231.

## Q3 PLANNED SHORTS COUNT TOWARDS THE FIVE - YES. REAL NUMBERS:
- Money: winner money January Rs 900, December Rs 550 (core.py PUSH_MONEY default, CHECKED; his Sheet NOT CHECKED). A Short is Rs 478-553 (SOURCE B1_REMAKE): ONE extra in January (two need Rs 956-1,106), one in December only at 550 or less.
- Cadence, January: 6 a week (PUSH_WEEK_SHORTS, CHECKED) to 23 in 31 days = 0.74-0.86 a day. Hit found on day 0:
  day 1 planned (or the one extra on a gap day) = first within 24 h | day 2 planned | day 3 planned | day 4 gap -> the extra if unused | day 5 planned | day 6 planned.
  Result: five in 5 days with one gap day, else 6; Rs 478-553 of 900. HOLDS (INFERRED from the rates; hours to make a Short and the tick NOT CHECKED).
- Does NOT hold: (1) the month's count or money used up (last days): one follow-up, the rest on the 1st; (2) February at 12 a month = 0.43 a day: 3 in 5 days, five take 9-10 days; (3) a held follow-up: its remake eats the same money; (4) December: 0 or 1 extra.
- One addition, Rs 0: while an order of five is open, the month's OWN remaining Shorts are made one a day (pulled forward; count and money unchanged, later days thinner). Evidence: none, a choice. Where the pace is set: NOT CHECKED; over about 10 lines it waits.
- TWO OWNERS: push.order_due already makes one Short a day on a winner for PUSH_WINNER_DAYS 7, at most 5 a month, until 31 Jan (push.py:88-91, core.py, CHECKED). Two clocks on one hit. ONE owner: the ladder's order; push must count the same Shorts. P2's push.py: read first.
- Card: "5 follow-ups: the next planned Shorts on new judged subjects, plus 1 extra (about Rs 500). First within 24 hours."

## Q4 FORM D DOES NOT WORK (build 7) - THE READ AND ONE LINE NOW; NO SECOND STORY ORDER, NO SECOND FORM NOW
- Number: 0 of the first 10 public Shorts at 900 views at 48 h -> one line to him. Not "median under 100": 900 is the measured step (41% of 1,079 small-channel Shorts stop at 900-1,499, MEASURED); 100 is the old cold-start cell (core.py COLD_VIEWS_48H, CHECKED). At 0 of 5 cold start at 900 (Job 56) is the reaction. Weight: WEAK (n 6 channels).
- Struck: "the slot moves to a second story order inside D": none exists or is designed.
- Short 10 at 48 h falls about 8-10 January (INFERRED from 6 + 23), the last days a session exists: then the desk decides on a second form with its own judge run (Rs 470-563, stop 600, SOURCE design 7.4). After 10 January the pipeline's own reactions to a failing form are cold start and the fair test only: he is told once.
- Guard now: a share for a form with no JUDGE row makes NO Short at all (design 7.4, RUN by it; not re-read).

## Q5 REMAKE - STRUCK
- Evidence n = 1, three changes at once. What that remake changed (event, question and counter at 0.0, 11 s cut off the front) the slate already does on the FIRST version of every Short (LAUNCH_SLATE 1). A remake of ours has nothing proven left to change, costs one of 23 tries and opens two gates (`_spent_premises`, likeness).

## THE BUILDER'S LIST (before 10 January, in this order)
LIVE ON THE DAY OF THE FIRST PUBLIC SHORT:
1. HIT WITHOUT THE GATE (breakout.py, about 20 lines): `hits()` at the top of `monitor`, no Analytics wait. Tests: 20,000 at hour 9 with engaged 44% -> ordered (red today); 19,999 -> none; his Stop -> none.
2. THE FOLLOW-UP'S SUBJECT IS A JUDGED ONE (shorts2.py `_new_subject`): the bench's best unused premise through the sieve, the winner's family first. Test: the subject is a bench row, never the writer's own; empty bench = today's road.
3. QUESTION ON SCREEN FROM 0.0, counter where the story has one (shortab.py:805, about 12 lines), ONLY if Job 57 has not done it. Test: the first label event starts at 0.00; a Short with no count is unchanged.
4. GUARD (Q4). Test: a share for a form with no JUDGE row is refused and D goes on.
CAN WAIT A WEEK (by about 5 January)
5. ORDER OF FIVE, ONE OWNER (ladder `order_followup(n, within)`, `settle`; push counts the same Shorts; Q3's card). Tests: a planned Short counts, another format does not; hit with the push on -> five in all, at most Rs 900 of winner money; two held in a row -> given up; bench READY < left -> PREMISE_REFILL_OWED.
6. DAILY COUNT of a Short at 1,500+ until a day adds under 1% (lifetime.py +11). Tests: 1,499 / 1,500; 0.98% / 1.02%; a late hit orders. Waits: 0 of 737 Shorts under 1,500 after day one came back (MEASURED).
7. PULL FORWARD while an order is open (Q3), only if about 10 lines. Test: 12 a month, order open -> one a day for 5 days, count still 12.
8. THE READ "0 of 10 at 900" and its one line (Q4), on Job 56's step field. Test: ten marks under 900 -> one line, once; one at 950 -> none.
9. THE FAIR TEST (pull request B as designed), FAIR_TEST_ON FALSE until Q1's stills check passes. Tests: the design's, plus: a slate Short takes no turn.
STRUCK AS OVERBUILT: the remake; a second story order; a second form before Short 10 is read; a test of pictures-in-18-s or of the counter; a new bar between 1,500 and 19,999; moving the monitor block in manage.py.
BEFORE ANY MERGE: test_lifetime.py `test_his_dashboard_says_each_videos_verdict_in_plain_words` is red without this change (design 4, RUN by it): look at M1 first. Whole suite: NOT RUN.
