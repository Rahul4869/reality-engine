JOB 25: PART A pushed (questions 1-7 done; question 8, the whole suite under 11 faked dates, is running). Parts B, C, D not reached yet.

CREDIT at start: this session has no meter tool, so I cannot read a live figure. The coordinator read less than USD 1 of this week's 500 used on 18 Dec 01:32 UTC (the week reset). The stop at USD 490 is kept on the coordinator's readings.

Branch duet/audit-18dec, cut from main 6ea856a. This is a report job: nothing is mended. Every fault below has ONE red test in tests/test_duet25_*.py that fails on 6ea856a as it is (RAN: `WI_FAKE=1 python -m pytest -q tests/test_duet25_calendar.py tests/test_duet25_money.py tests/test_duet25_stale.py tests/test_duet25_prices.py` -> `27 failed in 12.79s`, each on its own assert; Plan Guard GREEN with the files in). The faked clock inside the tests is `time_machine` (a test library installed in the local venv only; not added to the repo's requirements) or a monkeypatched `core.now_utc`.

RAN = played with the real functions under a faked clock; READ = read in the code; INFERRED = concluded from what was read or run.

## PART A - THE CALENDAR UNDER A FAKED CLOCK

### (1) THE MONTH'S SHORTS

What the code does (RAN, `shorts2.due()` asked every 30 minutes as `manage.py:516` asks it, under time_machine, with PAUSED as he set it; a POSTED row stands in for the paid making; machine time taken as free; cells as they ship in core.DEFAULTS):
- The cells ship at SHORTS_PER_WEEK 3, SHORTS_PER_MONTH 12 (core.py:996-997). December runs on 12, a Short every 48 h (shorts2.py:111). January runs on 3 a week, 12 a month. February on 12 (his order).
- With the push started (push.terms, push.py:57-63): 5 a week, a month count of ceil(5 x days / 7) = 23 for December and for January; back to 3 a week on the India date 1 Feb.
- No cell or rule gives his 18 for December or his 6 a week for January. Setting the cells to 18 and 6 does not work either: January stops at "18 of 18" by 24 Jan (made 6, 6, 6, 0, 0) and February runs on 18 and 6, not 12 (RAN).
- "A week" is a rolling 7 days that counts only this calendar month's Shorts in UTC (shorts2.py:129, READ); the gap is 24 x floor(7 / weekly count) hours.
- After a pause the code makes one Short a day ONLY when the weekly count is 5 or more (the push, or the cells at 6). As shipped it keeps one Short every 48 h. makeup.short_lost (makeup.py:34) counts only Shorts that were held or crashed; a day lost to the pause has no row, so nothing is owed (READ makeup.py:63, RAN).

Pause from 16 Dec (nothing made before it), cells as shipped (RAN). Every Short starts 01:37 UTC (07:07 IST, the first tick after SHORTS_START_HOUR_IST 7):

| Resume | Made by 31 Dec | Days | Of the code's 12 | Of his 18 |
|---|---|---|---|---|
| 22 Dec | 5 | 22, 24, 26, 29, 31 | 7 never made | 13 never made |
| 24 Dec | 4 | 24, 26, 28, 31 | 8 never made | 14 never made |
| 26 Dec | 3 | 26, 28, 30 | 9 never made | 15 never made |

- With the push on: 8 / 6 / 5. With the cells at 18 and 6: 9 / 7 / 6. With a cadence history from 1 Dec (7 made by 15 Dec): 12 / 11 / 10 (RAN).
- Made vs public: a made Short goes public at upload; HD_GATE_ON ships FALSE, and with it on the HD gate makes it public within HD_SHORT_CAP_MIN 60 minutes (INFERRED; the release was not played here - Part B covers it).
- The month's first look (makeup.turn, makeup.py:156-179): short_left_over(Dec) = min(short_lost, 12 - made) = 0, because the pause left no row. MAKEUP_CARRY becomes "2027-01:0:0"; nothing is carried; no line is sent (RAN, all three Resume days).
- 31 Dec 23:50 IST and 1 Jan 00:10 IST are both 31 Dec in UTC (18:20, 18:40): the code still counts December; the turn runs at the first look after 1 Jan 00:00 UTC (05:30 IST); no Short starts before 07:00 IST, so the UTC line moves no Short (RAN). Paused: due() returns before the cadence (shorts2.py:245) and the tick returns before _produce_slot (manage.py:429-452), so turn() waits for the first unpaused look (READ).
- 28 Feb / 1 Mar: February made 12; the turn on 1 Mar wrote "2027-03:0:0" (RAN). The push's end 31 Jan / 1 Feb: January made 23; 2 Feb back at 3 a week (RAN).
- Is anything dropped in silence? YES, three ways (findings A1.2, A1.3, A1.4).

FINDING A1.1 - The code has no count of 18 for December or 6 a week for January
- Read: core.py:996-997; core.py:1879 (push 5 a week); push.py:57-63; shorts2.py:119, 133-134.
- What happens (RAN): as shipped December stops at "12 of 12 Shorts were made this month", January at "3 of 3 Shorts were made in the last 7 days". One month cell cannot hold 18 in December and 12 from February.
- His order: job 25 A(1) "his counts are 18 for December 2026, 6 a week in January 2027, 12 a month from February, and no count is ever reduced". NOTE: docs/CURRENT/OWNER_REQUIREMENTS_LEDGER.md:41 and :54 still say "12 Shorts a month (3 a week)" - the ledger does not hold his new counts.
- Red tests: test_duet25_calendar.py::test_december_runs_on_twelve_shorts_not_his_eighteen; ::test_january_is_held_to_three_shorts_a_week_not_his_six; ::test_one_month_cell_cannot_hold_eighteen_for_december_and_six_a_week_for_january.
- Worst cost: 6 Shorts short in December and about 14 short in January as shipped; set for December, January loses its last ~8 and February pays for about 6 Shorts too many (about Rs 600).
- Smallest sure mend: a dated count cell (month -> a month count or a week count) that shorts2.cadence and governor.split read before SHORTS_PER_MONTH / SHORTS_PER_WEEK, seeded 2026-12: 18 a month, 2027-01: 6 a week, then 12 a month.

FINDING A1.2 - The Shorts the pause kept from December are never made up, and he is never told
- Read: makeup.py:34-38, 63, 67-69, 156-179; shorts2.py:245.
- What happens (RAN): Resume 22 / 24 / 26 Dec gives 5 / 4 / 3 December Shorts against the code's own 12; the turn writes "2027-01:0:0" and no line reaches him.
- His order: job 25 A(1) "no count is ever reduced ... Is anything dropped in silence?"
- Red tests: test_duet25_calendar.py::test_shorts_the_pause_kept_from_december_are_never_made_up_nor_told[22], [24], [26].
- Worst cost: 7 to 9 Shorts lost from the code's 12 (13 to 15 from his 18), and his screen never says so.
- Smallest sure mend: count the cadence places a pause passed (days paused x the weekly rate) as owed in short_lost / short_left_over, and say any remainder in one line at the turn.

FINDING A1.3 - A lost Short that the new month's money cannot hold is dropped without a word
- Read: makeup.py:163-173 (the line is sent only `if any(took)`; otherwise a log line).
- What happens (RAN): 10 made and 2 held in December, January's money not fitting: turn (0, 0), MAKEUP_CARRY "2027-01:0:0", no Owner_Actions row.
- His order: job 25 A(1) "Is anything dropped in silence?"
- Red test: test_duet25_calendar.py::test_a_lost_short_the_new_months_money_cannot_hold_is_dropped_without_a_word.
- Worst cost: the held Shorts of a month gone in silence.
- Smallest sure mend: in turn(), when the lost count is above what was taken, send one line naming how many were dropped and why. NOTE: tests/test_roles_b3.py (the carry-waits-for-nothing test) pins this silence on purpose and would change with the mend.

FINDING A1.4 - A carry found after the first week promises a first week that has passed
- Read: makeup.py:156-179 (no check of the day); makeup.py:59-61 (after day 7 the carry counts only what was made in days 1-7).
- What happens (RAN): first look on 10 Jan after a pause carried (2, 0) and sent "Last month lost 2 Shorts ... so they are made in this month's first week ... Nothing to do."; January then ran on (3, 12): the 2 are never made.
- His order: job 25 A(1) "Is anything dropped in silence?" and A(6) "is any line shown whose date has passed".
- Red test: test_duet25_calendar.py::test_a_carry_found_after_the_first_week_promises_a_first_week_that_has_passed.
- Worst cost: a false "Nothing to do" line and 2 Shorts lost.
- Smallest sure mend: in turn(), past day 7, carry into the days left of the month (worded so) or tell him the count is dropped.

### (2) THE LONG VIDEOS

- A Saturday that passed in a pause is never made up nor carried: the paused tick returns before _produce_slot (manage.py:429-452), so no Episodes row exists, and makeup._lost / long_lost (makeup.py:83-91) count only slots with FAILED, HOLD_QC or KILLED rows (READ; RAN: paused ticks on 18 and 19 Dec left no 19 Dec row; on 22 Dec long_lost 0 and long_slots []; the 1 Jan turn carried (0, 0)).
- A Saturday held for machine time is the same: MT.held at manage.py:678 writes no row (READ).
- Only a slot with a failed or held row and no upload is made up (makeup.py:119-147, READ): on the first non-Saturday at least 12 h away inside the month, at the publish hour, if the month's money fits; if the month ends first, it is carried into the next month's first week if that month's money fits (a line is sent); if not made in days 1-7 it is dropped with no line (RAN: on 10 Jan long_slots [] and long_room 0).

FINDING A2.1 - A Saturday that passed in the pause (or was held for machine time) is never made up
- Read: manage.py:429-452, :678; makeup.py:83-91, 119-147, 156-170.
- What happens (RAN): "19 Dec passed in the pause: long_lost 0, make-up slots [], carried into January (0, 0)". December ends with 3 long videos.
- His order: job 25 A(2) "4 a month, Saturdays ... is it ever made up"; ledger :41 "4 long videos and 12 Shorts a month".
- Red test: test_duet25_calendar.py::test_a_saturday_passed_in_the_pause_is_never_made_up.
- Worst cost: one long video lost for every paused or machine-held Saturday.
- Smallest sure mend: in long_lost, count as lost every past publishing slot of the month with no non-failed row (not only slots with a failed row), capped by the month's count minus what went up.

FINDING A2.2 - A carried long video not made in the first week is dropped without a word
- Read: makeup.py:142 (`own or day.day <= 7`); makeup.py:105-111.
- What happens (RAN): 26 Dec FAILED; the 1 Jan turn carried (0, 1) and told him it is made in the first week; with no make-up by 10 Jan: no slot, no room, no new line.
- His order: job 25 A(2) "what if the month ends first?"; A(1) "Is anything dropped in silence?"
- Red test: test_duet25_calendar.py::test_a_carried_long_video_not_made_in_the_first_week_is_dropped_without_a_word.
- Worst cost: a long video lost while his screen says it is being made.
- Smallest sure mend: on day 8 with a carried place not made, send one line that it is dropped, or keep its slot in the days left of the month.

Side note (READ, no test): turn() measures what is left over against SHORTS_PER_MONTH (12), not the push's 23, so a push month that missed its rate carries nothing beyond 12.

### (3) NO MONTH ABOVE HIS ALL-IN FIGURE

What the code does (READ governor.py:130-137 cap_inr, :140-148 _push_clamp): cap = min(ceiling, max(floor, revenue x 0.10)); a MONTH_CAP_OVERRIDES entry replaces it; Runway: min(that, Rs 2,400); Growth: that + revenue x 0.25 + the breakout fund; Standard: that + the breakout fund. Only Growth and Standard pass _push_clamp, which clamps to (push limit - 125) only in a month where the push wrote a limit (January). No path clamps to BUDGET_ALL_IN_INR; cells_most_inr (governor.py:774) bounds only the budget card's offer.

Played (RAN): 26 Dec, 10 Jan, 1 Feb; three modes; breakout fund 0 / 1,000; quality fund 0 / 1,000; push off / on; override none / 6,000 / 9,000. Assumed his live cap cells at Rs 5,800 (ledger C, 6 Dec), all-in Rs 6,500, GitHub part Rs 125 (as shipped).

| Case | cap | cap + GitHub 125 | Over Rs 6,500? |
|---|---|---|---|
| Standard, no fund, push off | 5,800 | 5,925 | no |
| Runway (any combination) | 2,400 | 2,525 | no |
| Quality fund (sits inside the cap) | unchanged | unchanged | no |
| Standard + carried breakout fund 1,000 | 6,800 | 6,925 | YES (A3.1) |
| Growth, Rs 4,000 revenue | 6,800 | 6,925 | YES (A3.2) |
| Growth + fund | 7,800 | 7,925 | YES |
| His own override 9,000 (+ fund) | 9,000 (10,000) | 9,125 | his own one-month cap (ledger C allows it); the fund on top is A3.1 |
| Push, January (limit 9,000) | 8,875 | 9,000 | holds exactly |
| Push, December ("add" 1,400) | 7,200 (8,200 with a fund) | 7,325 | no all-in bound at all (A3.4) |

- New Year (RAN, push from 26 Dec): 31 Dec 23:50 IST and 1 Jan 00:10 IST still give December's 7,200 (the money month is UTC); from 1 Jan 05:30 IST 8,875; 1 Feb back to 5,800.
- Paused across a month end (READ manage.py:556): rollover and record_month_close run only in a running tick, so the fund stays 0 (the safe side). INFERRED: spend of jobs that run in a pause is missing from LAST_MONTH_SPEND, so the next carry can be a little too high (still capped at Rs 1,000).

FINDING A3.1 - A carried breakout fund lifts a month above his all-in
- Read: governor.py:60-64, 99-123, 130-137; core.py:729-730; dash.py:262-270.
- What happens (RAN): rollover on 1 Feb sets a fund of Rs 1,000: cap 6,800, with GitHub 6,925; the tile reads "of Rs 6,800" while the line under it says "Rs 6,375 + GitHub = your Rs 6,500, everything included".
- His order: ledger :41 "Rs 6,500 all-in allowed as a ceiling"; core.py:729 "his ceiling for EVERYTHING a month". The ledger (:45) also approves the Rs 1,000 breakout fund - the desk must rule whether the fund sits inside the all-in (_push_clamp's own docstring already treats it as inside).
- Red test: test_duet25_money.py::test_a_carried_breakout_fund_lifts_a_month_above_his_all_in.
- Worst cost: Rs 425 a month over his all-in, and a money tile that contradicts itself.
- Smallest sure mend: in cap_inr outside push-limit months, clamp the result to cells_most_inr(), as _push_clamp does.

FINDING A3.2 - Growth mode lifts a month above his all-in by itself
- Read: governor.py:41-47, 136; core.py GROWTH_AUTO_ON TRUE, GROWTH_REVENUE_SHARE 0.25.
- What happens (RAN): Rs 4,000 of December revenue switches January to Growth with no tap: cap 6,800 (6,925 with GitHub; 7,925 with a fund).
- His order: as A3.1.
- Red test: test_duet25_money.py::test_growth_mode_lifts_a_month_above_his_all_in_by_itself.
- Worst cost: a quarter of every rupee of revenue over his ceiling, without limit.
- Smallest sure mend: clamp Growth's cap to cells_most_inr(), as in A3.1.

FINDING A3.3 - His GitHub budget taps never lower the cap
- Read: core.py:730 (fixed Rs 125), core.py:1289 (MACHINE_LIMIT_USD = the included 12 + his own GitHub budget), machine_time.py:244, 249-254 (Budget +5 USD); governor.py:774-776 (nothing in governor reads MACHINE_LIMIT_USD).
- What happens (RAN): two taps take the limit to USD 22: GitHub may cost Rs 990 while the cap keeps Rs 125 for it: 5,800 + 990 = 6,790. His 17 Dec brief showed a USD 24 limit (about Rs 1,188).
- His order: core.py:729 "AI, services, retries and GitHub's machines" in one ceiling.
- Red test: test_duet25_money.py::test_his_budget_taps_for_github_never_lower_the_cap_so_the_month_passes_his_all_in.
- Worst cost: about Rs 495 a month over his all-in for each Budget +5 tap.
- Smallest sure mend: take GitHub's part as max(GITHUB_MONTH_MOST_INR, (MACHINE_LIMIT_USD - 12) x USD_INR) wherever the cap is bounded.

FINDING A3.4 - A pushed December has no all-in, and his screen shows a false one
- Read: core.py:1882 (PUSH_MONEY December "add" 1400); push.py:27-35, 96-103; governor.py:140-148; dash.py:262-270.
- What happens (RAN): after a Start on 26 Dec the December override is 7,200 and limit_all_in is None; the tile reads Rs 7,200 and the line under it "Rs 6,375 + GitHub's machines (at most Rs 125) = your Rs 6,500, everything included". The month may cost 7,325 (8,325 with a fund).
- His order: core.py:729 "the push's months have their own all-in limit (PUSH_MONEY)" - December has none.
- Red test: test_duet25_money.py::test_a_pushed_december_shows_an_all_in_below_what_the_month_may_spend.
- Worst cost: a wrong money line all December, and Rs 125 above the push figure he approved.
- Smallest sure mend: give a push "add" month an all-in (its override + GitHub's part) that limit_all_in returns and the dashboard line reads.

### (4) THE CLAUDE CREDIT LINE (whatifs/org/finance.py)

Assumed the USD 200 line that tests/test_pr11_growth.py plants: 2026-12-10 to 2027-01-10, pending.
- The ask (READ finance.py:283-349, RAN): finance.arrivals runs in the paused tick too (manage.py:443) and asks on days 0, 3, 7 of the line (10, 13, 17 Dec). His tap reaches _arrived through notify.answer with no pause check; a tap on 18 Dec while paused opens the line from 18 Dec. Each ask is an INFORM row that closes 14 days after it is sent (notify.py:465); expiry runs only in a running tick (manage.py:478): the 17 Dec ask closes 31 Dec. After that a tap opens nothing and nothing asks again (A4.1).
- Covered: at most CREDIT_COVER_MONTH_MAX_INR Rs 3,300 a month (finance.cover, :239); the line is Rs 19,800, of which 16,830 is usable above the floor of Rs 2,970; at most Rs 6,600 counted as cover over December and January. Claude rows past Rs 3,300 in a month count against his cap (by design) (READ, RAN).
- Last day, 10 Jan (RAN): lane open, boost 0; the challenger tapers (full to 27 Dec, half from 28 Dec, 0 from 4 Jan; models.py:212-220); the sweep runs in the line's last 72 h in the 09:41 UTC learn job on 8, 9, 10 Jan (refill_bench(force), preprod.run; _SWEPT lives in the process only, so it reruns each day - INFERRED harmless).
- Day after, 11 Jan (RAN): lane() None, "no credit line is open", boost and challenger 0, every Claude call at list price; cover falls back to the figure the watch held at 09:41 on 10 Jan (A4.2).
- Lanes that spend it (READ, RAN): every anthropic row in the window; the challenger (CHALLENGER_ON TRUE, with the taper); the V4b sweep (CREDIT_BURN_ON TRUE, CREDIT_SWEEP_H 72). THINK_BOOST_VARIANTS 0 (the CREDIT rule may raise it to 4 only once cover already paid covers it). The wide lanes (doctor, gold, exam, explore) are shut by CREDIT_TRUE_ZERO_OK FALSE; CREDIT_AHEAD_ON FALSE; the strategy round and the watch do not run while paused (cli.py:60).
- Used of USD 200 by 10 Jan (unit prices RAN from the cost model; counts INFERRED: one Short every 48 h from Resume and the Saturday long videos): Resume 22 Dec about Rs 1,393 (USD 14); 24 Dec about Rs 1,295 (USD 13); 26 Dec about Rs 1,000-1,197 (USD 10-12); the sweep adds up to about Rs 384. So roughly USD 14-18 of 200 is used and about USD 180 lapses on 10 Jan.

FINDING A4.1 - "It has arrived" tapped after the last ask closed opens nothing, and he is never asked again
- Read: finance.py:283-302, 304-349; notify.py:55, 465-466, 793; manage.py:443, 478.
- What happens (RAN): asks on 10, 13, 17 Dec (the last in his pause); after Resume the ticks close each ask 14 days after it was sent. His tap on 2 Jan is told "That was already settled: it closed by itself; nothing was needed."; the line stays pending; no ask follows; the USD 200 never counts. He has until 31 Dec 09:00 UTC to tap.
- His order: core.py:1297 "only his tap 'It has arrived' moves it into CLAUDE_CREDIT_LINES"; ledger item 7 (:170-175).
- Red test: test_duet25_money.py::test_it_has_arrived_tapped_after_the_last_ask_closed_opens_nothing_and_he_is_never_asked_again.
- Worst cost: every Claude call to 10 Jan counted against his cap (about Rs 1,000-1,800), and a false "nothing was needed".
- Smallest sure mend: a credit_line ask never closes by time while its line is pending and inside its window (or _arrived runs on a closed ask whose line is still pending).

FINDING A4.2 - The last day's Claude rows lose their cover the day after the line ends
- Read: finance.py:105-118 (_credit_of_lines sums only lines open today), :239-244, :418-420; learn.yml:4 (cron 41 9 * * *).
- What happens (RAN): the watch holds Rs 1,000 at 09:41 on 10 Jan; a Rs 250 row at 15:00 that day raises cover to 1,250 that evening; on 11 Jan cover is Rs 750.
- His order: finance.py:239 "What the Claude credit paid of THIS month's list-price spend"; ledger :199 "his own money".
- Red test: test_duet25_money.py::test_the_last_days_claude_rows_lose_their_cover_the_day_after_the_line_ends.
- Worst cost: the last day's Claude spend after 09:41 UTC (Rs 100-400) counted against his January cap, and "Your money this month" too high.
- Smallest sure mend: in _credit_of_lines, sum covered_month over every line whose window holds this month's rows, as the three-cell credit() already does.

### (5) MACHINE TIME (whatifs/machine_time.py)

- Every month key is the UTC month (machine_time.py:78, 196, 219; READ). At 31 Dec 23:50 IST and 1 Jan 00:10 IST both the count and the limit still count December; January starts at 1 Jan 05:30 IST. Whether GitHub's billing month is UTC is not in PLATFORM_FACTS (INFERRED).
- At the 1st, _state (:83-92) starts again with "at" empty, so room() is open until the first January count: December's count cannot hold a January job (READ; the repo's test_pr10_machine_time t2 pins it).
- A stale count cannot hold a video: room() opens when the count is older than FRESH_H 3 h, is catching up, or is above the limit + 0.5 (:184-186; READ). A stale count lets a job start, and GitHub's own budget then stops jobs (by design; INFERRED). The count runs in a pause too (manage.py:440).
- Faults: A5.1 and A6.1 below.

FINDING A5.1 - The Money tab keeps a red "Held" tag after room is back
- Read: machine_time.py:176 (the tag is "Held" if any `<month>:held:` tag is in MACHINE_WARN_SENT, all month); dash.py:566; mission_control.html:1178; dash.py:1120-1127 (github_state already dropped this rule; reading() did not).
- What happens (RAN): one hold on 10 Dec; on 20 Dec a fresh count shows USD 38 left, room open, nothing waits - the tag still reads "Held".
- His order: job 25 A(5) and A(6).
- Red test: test_duet25_stale.py::test_money_tab_keeps_the_red_held_tag_after_room_is_back.
- Worst cost: a wrong red "Held" on the Money tab for up to a month.
- Smallest sure mend: say "Held" only while MACHINE_HELD_BUILDS is not empty or room("produce") is shut, as github_state does.

### (6) NOTHING STALE ON HIS SCREEN

The root (READ): the paused tick (manage.py:429-452) runs the morning message, the alarm retry, machine time, the credit asks, the merge sweep and the dashboard - but not NT.tick (settle.run, expire_defaults), governor.split_tell / yield_tell, or the duties sweep, so in a pause nothing closes by itself. The only thing that hides an old row is stale() (notify.py:150): 48 h after the row's own expiry. Alarms and duties have no expiry, so they never go stale. INFORM rows are kept 336 h (notify.py:464-467) whatever the month.

His six lines of 17 Dec, each traced:

| His line | Code behind it | Finding |
|---|---|---|
| machine-time alarm of a USD 24 limit "reached on 9 Dec" | machine_time.py:209, 240-242 (sent with no expiry); notify.py:540-580, 868-869; digests.py:118-119 | A6.1 |
| "This week: spend Rs 644 of Rs 5800" | caretaker.py:171 (month_spend), :189 ("This week"); manage.py:1063 | A6.2 |
| "Your all-in Rs 6,500 is the most" | governor.py:841, 845; :774-776 | A6.3 |
| a credit line that ended 13 Dec as a late duty | duties.py:120-124; notify.py:63, 157-164, 463 | A6.5 |
| "credit line ends 2026-12-09" | finance.py:715, 723, 738-748, 763, 771; notify.py:466 | A6.4 |
| 15 old decisions | notify.py:140 needs() keeps HOLD and duty rows for ever (notify.py:63, 462-463); at the first tick after a Resume every card younger than 14 days whose time ended in the pause is renewed for a full window (notify.py:217-224, 821-823) | INFERRED, no red test: the renewal is the desk's own ruling of 13 Dec (DASH1 L); his live rows cannot be read offline |

FINDING A6.1 - The machine-time alarm never closes ("reached on 9 Dec")
- Read: machine_time.py:209, 240-242; notify.py:150-155, 540-580, 868-869 (no machine key in SELF_CLOSE_KEYS; no close_key anywhere for it); digests.py:118-119.
- What happens (RAN): the alarm sent 5 Dec ("every job stops on about 9 Dec") still opens the morning message on 17 Dec, after he raised the limit to USD 40 and room() is open; still there on 5 Jan.
- His order: job 25 A(6); ledger line 17 "no stale references".
- Red test: test_duet25_stale.py::test_machine_time_alarm_of_9_dec_still_in_his_morning_message_on_17_dec_and_in_january.
- Worst cost: a false red alarm on top of every morning message, for ever (WhatsApp, mail, dashboard).
- Smallest sure mend: in machine_time.watch, close the month's pipeline_stop|machine keys (NT.close_key) when a fresh reading has left >= reserve, and at a new month.

FINDING A6.2 - "This week: spend Rs 644" is the month's spend
- Read: caretaker.py:171 (`G.own_spend_inr()` = month_spend, governor.py:284-289), :189; manage.py:1063 (Sundays).
- What happens (RAN): Rs 644 spent on 1 Dec; the card of Sunday 20 Dec says "This week: spend Rs 644 of Rs 6370".
- His order: job 25 A(6).
- Red test: test_duet25_stale.py::test_advisor_card_calls_the_whole_months_spend_this_week.
- Worst cost: a wrong money line every week.
- Smallest sure mend: word it "This month: spend Rs X of Rs cap" (or sum only this ISO week's Cost_Log rows).

FINDING A6.3 - "Your all-in Rs 6,500 is the most" beside a month limit above it
- Read: governor.py:841, 845, 774-776, 49-58, 130-138; push.py:27-35; core.py PUSH_MONEY.
- What happens (RAN): with MONTH_CAP_OVERRIDES 2026-12=7200 his line reads "Rs 7,200 this month does not pay every new tool ... Your all-in Rs 6,500 is the most; ...". (G.yields and G.budget_figure stubbed to their upper bound to isolate the words.)
- His order: job 25 A(6).
- Red test: test_duet25_stale.py::test_budget_line_says_6500_is_the_most_while_the_month_has_rs_7200.
- Worst cost: a self-contradicting money line all month in every push or override month.
- Smallest sure mend: when limit_inr() + GITHUB_MONTH_MOST_INR > BUDGET_ALL_IN_INR, name that month's own all-in instead of the cell.

FINDING A6.4 - "credit line ends 2026-12-09" still listed after it ended
- Read: finance.py:715, 723, 738-748, 763, 771; notify.py:112-122, 466.
- What happens (RAN): rows written 2 Dec are both still in his Money list on 11 Dec: the advice "... the credit line ends 2026-12-09" and "Claude credit of Rs 9,900 ends on 09 Dec 2026: Rs 6,930 of it has no planned use."
- His order: job 25 A(6).
- Red test: test_duet25_stale.py::test_money_group_still_says_the_credit_line_ends_9_dec_after_it_ended.
- Worst cost: a dead credit line on his Money list for up to 16 days after its end.
- Smallest sure mend: close the advice|, expiry|<from>|<until>| and credit_line|...|<until>| rows at the first tick after `until` (or give them an expiry at `until`).

FINDING A6.5 - A late duty about the 13 Dec credit end stands for ever
- Read: duties.py:120-124 (a LATE card with no clock); notify.py:63, 140-145, 157-164 ("duty" not in AGE_KINDS), 463.
- What happens (RAN): a Duties row dated 2026-12-13 is told LATE on 14 Dec and is still in needs() on 20 Jan 2027.
- His order: job 25 A(6). (The B10 design says a duty waits for his Done; his 17 Dec words call this one stale - a desk ruling.)
- Red test: test_duet25_stale.py::test_late_duty_of_13_dec_still_needs_him_in_late_january.
- Worst cost: a dead item in "Needs you" (count and list) for ever.
- Smallest sure mend: a duty row may carry an end that closes it by code the day after its date, and every LATE duty ages out after CARD_OLD_DAYS.

FINDING A6.6 - December's "this month" lines are shown in January
- Read: machine_time.py:229-231; notify.py:119, 464-467. The same root reaches budget_pct (costguard.py:489), voice_month (eleven.py:351) and wa_cap (wa.py:235) (READ, no separate test).
- What happens (RAN): rows of 28 Dec ("50% / 75% / 90% of this month's USD 24 used ... until 1 Jan") are in his Money group on 3 Jan, pipeline running.
- His order: job 25 A(6) "after a month's end"; his 18 Dec words "I don't think you are working on real time data".
- Red test: test_duet25_stale.py::test_decembers_machine_time_percent_line_is_listed_in_january.
- Worst cost: wrong money lines for up to 16 days of every new month.
- Smallest sure mend: in notify._shape, end an INFORM row of the money group at the end of its UTC month (or close <kind>|<old month> keys at the month's first tick).

FINDING A6.7 - December's budget line is shown on 1 Jan in a pause
- Read: governor.py:820-824, 850-854, 905; manage.py:429-452; notify.py:150-155.
- What happens (RAN): paused, at 1 Jan 11:30 IST his Money list still shows "Rs 6,370 this month does not pay every new tool ... Tap Set Rs 6,375 ...".
- His order: job 25 A(6).
- Red test: test_duet25_stale.py::test_decembers_budget_line_is_listed_on_1_january_in_a_pause.
- Worst cost: about 2 days of last month's money line, with a live Set tap, at every paused month change.
- Smallest sure mend: in group_rows (or the paused tick), drop or close budget|<month>| rows whose month is not the current UTC month.

No fault (READ): caretaker.expiring and dash._keys filter by today (dash.py:1170); finance.lapse_lines lists only open lines.

### (7) PRICES WITH A DATE

One dated step exists in the code: Google's Gemini Flash prices (text and voice) double on 1 Jan 2027 (PRICE_GEM_FLASH_IN/_OUT_2027 core.py:573-574; PRICE_GEM_TTS_OUT/_IN_2027 core.py:652-653; the MODEL_PRICES "then" row written by manage.py:1355). models._flash_cells (models.py:673-681), tts_gemini.price_out/price_in (tts_gemini.py:42-49) and drift._mrows (drift.py:653-655) all switch at 00:00 UTC on 1 Jan (= 05:30 IST) (RAN: at 31 Dec 23:50 IST and 1 Jan 00:10 IST still 0.75/3.75 and 9/0.5; at 1 Jan 00:00 UTC 1.5/7.5 and 18/1). Google's page names no time zone, so the UTC switch is not called a fault. Real charges use the stepped price (READ). Three readers ignore it (A7.1-A7.3). No row of CLIP_MODELS or RESTYLE_MODELS holds a dated field; PLATFORM_FACTS.md:27's h3-max step of 16 Nov is already in the row.

Public pages read (no sign-in; only public product names searched):

| Cell or row | Price in the repo | Dated step held | Page (what it shows) |
|---|---|---|---|
| PRICE_GEM_FLASH_IN/_OUT | 0.75 / 3.75 | Y: 1.5 / 7.5 from 2027-01-01 | https://ai.google.dev/gemini-api/docs/pricing (copy of 28 Oct 2026): "$0.75 through December 31, 2026 / $1.50 starting January 1, 2027"; output 3.75 -> 7.50 |
| PRICE_GEM_TTS_OUT/_IN | 9 / 0.5 | Y: 18 / 1 from 2027-01-01 | same page: 9 -> 18, 0.50 -> 1.00 |
| PRICE_GEM_PRO_IN/_OUT | 2 / 12 | N | same page: no step |
| PRICE_GEM_IMAGE_USD | 0.067 | N | same page: no step |
| Claude cells (Opus/Sonnet/Haiku/Fable, cache, search, batch) | as the page | N | https://platform.claude.com/docs/en/about-claude/pricing: matches, no step |
| CLIP_MODELS minimax h3 / h3-max / kling o3 | as the pages | N | fal model pages (16-17 Dec): match |
| CLIP_MODELS heygen | 0.02 (480p, 768p), 0.06 (1080p, 2k) | N | https://fal.ai/models/heygen/heygen-video/image-to-video/llms.txt (read 18 Dec, no date on the page): 0.02 / 0.035 / 0.075 - A MOVED PRICE, not a dated step |
| PRICE_STILL_PER_MP, PRICE_ELEVEN_V4/TURBO | 0.003; 0.08 / 0.04 | N | fal pages: match |
| MACHINE_RATES | 0.006 / 0.002 a minute | N | https://docs.github.com/en/billing/reference/actions-runner-pricing (copy 9 Nov 2026): matches |
| PRICE_WA_* | Rs 1.0 ceilings | N | https://developers.secure.facebook.com/docs/whatsapp/pricing/updates-to-pricing: India INR rates unchanged on 1 Jan 2027; "As of January 1, 2027, Meta stops delivering messages from non-INR accounts of eligible customers" - NOT held in the repo |

Not read: PixVerse v6, Lucy Restyle, the clip-sound model, Eleven SFX v3, Eleven Music v2.5, the thumbnail model, BAKEOFF_CLIP_PRICES.

FINDING A7.1 - A Short's first-line judge is budgeted at the December Flash price after 1 Jan 2027
- Read: costguard.py:116-126, 342-344; models.py:673-681; core.py:572-574; PLATFORM_FACTS.md:30.
- What happens (RAN): on 2 Jan 2027 hook_call_inr("judge") = Rs 0.4529; at the Flash price of the day it is Rs 0.9059.
- His order: CLAUDE.md hard rule 2 "every estimate reads that table"; PLATFORM_FACTS.md:30 "the Flash text models double on 1 Jan 2027 too"; core.py:573 "the code switches by itself on that date".
- Red test: test_duet25_prices.py::test_short_first_line_judge_is_budgeted_at_half_its_january_price.
- Worst cost: about Rs 0.45 too little planned per Short (about Rs 12 a month); the real bill is booked at the right price.
- Smallest sure mend: read models._flash_cells() in place of the two 2026 cells at costguard.py:123.

FINDING A7.2 - The money door for a Short's picture looks asks for half the January price
- Read: shorts2.py:1137, 1177-1189 (line 1185).
- What happens (RAN): on 2 Jan 2027 one picture's looks ask the door for Rs 5.35; at the price of the day they cost Rs 10.69.
- His order: as A7.1.
- Red test: test_duet25_prices.py::test_short_picture_look_door_asks_for_half_the_january_money.
- Worst cost: about Rs 27 under-asked for a 5-picture Short; the door can let looks through when the room is smaller than they cost (the month cap still bounds the total).
- Smallest sure mend: price `look` at shorts2.py:1185 with models._flash_cells().

FINDING A7.3 - The weekly scout calls a cheaper voice model dearer after 1 Jan 2027
- Read: scout.py:72-92 (line 75); tts_gemini.py:42-44; core.py:1303.
- What happens (RAN; only when SCOUT_CATEGORIES includes text-to-speech - it ships at image-to-video only): on 2 Jan 2027 a voice at USD 0.00036 a second (20% under the USD 0.00045 in use) is noted "60% over the price in use (PRICE_GEM_TTS_OUT: USD 0.000225 per second)".
- His order: PLATFORM_FACTS.md:30 "the voice is estimated by the second at the price of the day".
- Red test: test_duet25_prices.py::test_scout_calls_a_cheaper_voice_dearer_after_the_january_step.
- Worst cost: a wrong line on the Tool_Scout note; a cheaper voice passed over.
- Smallest sure mend: compare with tts_gemini.price_out() in place of the cell for text-to-speech.

Findings with no red test (the repo does not record them, so no test can prove them):
- HeyGen's own fal page shows USD 0.035 a second at 768p (the row holds 0.02) and 0.075 at 1080p/2k (the row 0.06), no date on the page. If the page is right, every HeyGen hero second is planned at 57% of its price. The row should be re-read on the page before Resume (READ).
- WhatsApp: from 1 Jan 2027 Meta stops delivering messages from non-INR accounts of eligible customers. Whether his account bills in INR cannot be read offline; if it does not, every WhatsApp line to him could stop on 1 Jan 2027 (INFERRED).
- Gemini 4 Argon's step (1 Dec 2026, PLATFORM_FACTS.md:39) has no MODEL_PRICES row; it matters only if gem_pro ever ran on it (READ, drift.py:533-541).
- NOTE for the mend of A7.1: tests/test_update2_h2.py:58 pins 0.3 < inr < 0.6 for the judge and would go red under any January date once A7.1 is mended (READ).

### (8) THE WHOLE TEST SUITE UNDER EACH FAKED DATE

RUNNING. Method: every step of checks.yml's six shards (RE_SHARD 1/6 to 6/6, WI_NO_SKIPS=1) on 6ea856a, first at the real date (the baseline), then with the whole process clock set by a pytest plugin (time_machine.travel(<date>, tick=True) at session start, from DUET_NOW) at: 22 Dec, 31 Dec 23:50 IST, 1 Jan 00:10 IST, 24 Dec, 26 Dec, 10 Jan, 11 Jan, 31 Jan, 1 Feb, 28 Feb, 1 Mar (06:00 UTC where no hour is given). A test red under a date and green at the baseline is listed with its cause. Results come in this section as each date finishes (about 2.5 hours a date).

## NOT REACHED YET
- Part A (8): running.
- Part B: every road to public.
- Part C: branch m0-sample-workflow did not exist on GitHub at 18 Dec ~02:10 UTC; checked again when Part C is reached.
- Part D: branch mends-18dec did not exist on GitHub at 18 Dec ~02:10 UTC; checked again when Part D is reached.
