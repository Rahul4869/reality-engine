# JOB 26 - THE FIGURES OF THE TAP (T27) AND TWO RULINGS (the desk, 18 Dec 2026)
This file is what JOB 26 was waiting for: with it, T27 and D-P1 are typed. Source: the plan in force, NOTES/PLAN_20K_18DEC.md sections 2.1 and 2.12 (his items 826-830: Rs 20,000 a month for everything, his Gemini Ultra's Rs 6,500 inside it from January).

## 1. The tap: "Set Rs 20,000 a month" (one tap of his on the dashboard; nothing is written before it)
It replaces every "Rs 15,000", "Rs 14,875", "Rs 10,000" and "Rs 9,875" figure of the mends plan. It writes exactly these cells, and no other:
| cell | value | why |
|---|---|---|
| BUDGET_ALL_IN_INR | 13500 | Rs 20,000 less his Ultra's Rs 6,500, which he pays to Google himself, outside the pipeline's cells |
| GITHUB_MONTH_MOST_INR | 2360 | the highest month's gross machine-time line in the plan's bad case (January 2,348, February 2,289, March 2,357); the old 125 is ended |
| BUDGET_FLOOR_INR and BUDGET_CEILING_INR | 11140 | = 13500 - 2360, what governor.cells_most_inr() returns |
| MONTH_CAP_OVERRIDES, entry 2026-12 | 13140 | December has no Ultra: Rs 20,000 less GitHub's most in December (his USD 41 = Rs 4,059) less the Claude lane's cover (Rs 2,800) |
| MONTH_CAP_OVERRIDES, entry 2027-01 | 8340 | January's Claude lane is open to 10 Jan: the lane's cover (Rs 2,800) is held back until the credit is known to pay, as December's figure already does. The wall: 8,340 + 2,360 + 6,500 + 2,800 = Rs 20,000. The push's own January figure is replaced by this entry |
| ELEVEN_MONTH_USD | 20 | the voice and sound stop (the code's default is 10) |
NOT touched by the tap, and each with a test that it is unchanged after the tap: CREDIT_FLOOR_INR, CREDIT_COVER_MONTH_MAX_INR, PUSH_WINNER_SHORTS_MONTH, PUSH_MONEY's winner parts, every key, the Pause.
Tests the tap must have (each RED first):
1. `test_the_tap_writes_exactly_these_cells`: the six rows above, nothing else changed in Settings (compare the whole Settings map before and after).
2. `test_december_reads_13140_after_the_tap`: the month limit for 2026-12 is 13,140 although the cap cells read 11,140 - the override is NOT clipped by cells_most_inr() (read governor.py limit_inr and the override's reader first; if the code clips it today, the fix is the least change that lets a month's override stand above the cells ONLY for a month named in the tap).
3. `test_january_reads_8340_and_february_11140_after_the_tap`: 2027-01 reads 8,340 (its override); 2027-02 has no override and reads 11,140.
4. `test_the_tap_twice_changes_nothing_more` and `test_a_session_cannot_write_these_cells`: the cells move only through the tap's own road (his dashboard button), never from a job.
5. `test_the_machine_time_clock_takes_githubs_most`: after the tap the pipeline's own machine-time limit for a month is GITHUB_MONTH_MOST_INR at USD_INR (read machine_time.py first: say in the report what the clock's month limit is today and where it comes from; if this needs more than a small change, STOP that test and report - do not redesign the clock).
6. The card's words to him, one line: "Rs 20,000 a month for everything is set: the pipeline has Rs 11,140 a month for AI and services (Rs 13,140 this December and Rs 8,340 in January until you tap My Claude credit pays); GitHub's machines and your Gemini Ultra are counted inside the Rs 20,000." No other number on the card.

## 1b. The second tap: "My Claude credit pays" (T27b - typed only after T27 is green)
Offered on the dashboard only after the first tap and only while the Claude lane is open (to 2027-01-10). Its card says: "Tap this only if your Anthropic page shows the USD 200 credit's balance going down." It writes: MONTH_CAP_OVERRIDES 2026-12 = 15940 (only when tapped in December); the 2027-01 entry removed (January then reads 11,140); the lane's month cover raised for the lane's open months to the credit's usable rest. It also writes CREDIT_FLOOR_INR = 990 (USD 10; it was 2,970): he reported on 18 Dec that the credit is paying (his item 837), and what the floor holds back lapses on 2027-01-10. READ finance.py:221-298 and governor.py:284-289 first: the cover must never pass the credit line's amount less CREDIT_FLOOR_INR. If the cover's logic cannot take this by its cell, STOP and report - do not redesign the lane. Tests (each RED first): after the tap December reads 15,940 and January 11,140; the tap after 2027-01-10 is not offered and writes nothing; the tap twice changes nothing more; a job cannot write these cells; without the tap nothing of this moves.

## 2. RULING G24 ON P1 (the make-up rule) - replaces P1's "two a day" and "ten hours"
The day rule is AT MOST 3 Shorts an India day, each at least 4 hours after the last (the desk's ruling G24b, 18 Dec: no evidence was found for a longer gap; it was 7), and only while owed / days left needs it: gap = max(7.0, 24 x days left / owed). Tests: `test_never_three_a_day_and_ten_hours_apart` becomes `test_never_four_a_day_and_seven_hours_apart` (a clock walked 72 h: at most 3 made per India day, each >= 7 h after the last); `test_after_a_pause_the_month_owes_its_count_less_made` keeps its case (Resume 24 Dec 07:00 IST: 2 a day reaches 18 on 31 Dec) and gains a second: Resume 26 Dec 07:00 IST, owed 16: 3 a day reaches 18 on 31 Dec. Carried-until-made, the one figure card, HELD_WAIT_H and every guard of P1 stay as written.

## 3. A picture check looks at four pictures in one call (ruling G22) - NOT typed in job 26
It belongs to the build of quality at each step (the next job). Nothing of it is typed here; it is named so no test of job 26 pins "one picture a look".

THE JUDGE'S ROW (the desk, 18 Dec; job 28 writes it, your publicdoor.judge_ready reads it): Feature_Ledger row with episode_id "JUDGE-D", stage "public_door", feature "judge_calibrated", status "pass" or "fail" (lower case), evidence = JSON {"form", "version", "mark", "marks", "rupees", "run"}, promise "". Read the newest row with that stage and feature and ask status "pass"; job 29 later narrows it to the form and the judge's version. Full form: DUET/STAGE1/PLAN.md, section THE ROW BOTH SIDES AGREE ON.
