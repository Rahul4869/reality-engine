JOB 25: PARTS A (1-7), B, C AND D pushed: 62 red tests (54, and 8 of part C). PART C was typed on 18 Dec in another chat by Claude Fable 5.2 (NOT an Opus model), effort setting 80; that chat cannot read the shared credit meter. A (8), the whole suite under 11 faked dates, is still running; its results are added to section (8) as each date finishes.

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

RUNNING (baseline at about 14% at 18 Dec 02:00 UTC). Method: every step of checks.yml's six shards (RE_SHARD 1/6 to 6/6, WI_NO_SKIPS=1) on 6ea856a, first at the real date (the baseline), then with the whole process clock set by a pytest plugin (time_machine.travel(<date>, tick=True) at session start, from DUET_NOW) at: 22 Dec, 31 Dec 23:50 IST, 1 Jan 00:10 IST, 24 Dec, 26 Dec, 10 Jan, 11 Jan, 31 Jan, 1 Feb, 28 Feb, 1 Mar (06:00 UTC where no hour is given). A test red under a date and green at the baseline is listed with its cause. Results come in this section as each date finishes (about 2.5 hours a date).

## PART B - EVERY ROAD TO PUBLIC

RAN: `WI_FAKE=1 python -m pytest -q tests/test_duet25_public_shorts.py tests/test_duet25_public_long.py tests/test_duet25_public_posts.py` -> `13 failed`, each on its own assert (the first combined run with two duplicate tests was `15 failed in 160.51s`; the two duplicates, the same faults as B9 and B7, were taken out so each fault has ONE test). Plan Guard GREEN. All on the offline stand-ins; "public" means the stand-in YouTube, Instagram or Facebook recorded an upload, a publish time, a title or a comment.

### The roads (path | file:line | trigger | gate before it | test that proves the gate | verdict)

Shorts:
- Hand-over to Publishing | shorts2.py:1689-1690 -> _hand_over 1763 -> _route 1804 -> release.short -> _release 586 (rule() 591-593, upload 456; public at once because HD_GATE_ON ships FALSE, core.py:1761) | Short job | short gate + finished-file gate, then release.rule | test_partb_d_release d2, test_mend_11dec K1/K13 | RED B1 (the title) (RAN)
- His Good on the eye card | touches.py:294 -> specials.approve 599/607 -> release.approved 833 -> rule -> _release | his tap | release.rule | test_partb_d_release d2 | RED B3 (RAN)
- His silence (special_ready default) | notify.expire_defaults 810 -> specials._ready_silence 515-528 | card expires | AWAITING_APPROVAL, checks pass, uploads open, not paused, rule | test_partb_d_release d2 | covered (READ)
- ready_sweep re-ask | specials.py:546-570 (old_hold 566) | tick | as above | test_mend3_old_default | covered (READ)
- release.settle sends a QUEUED or RETRY record | release.py:852-879 (:873) | tick (manage.py:547) | ladder window (30 days) only, then rule | test_partb_d_release settle test | RED B2 (the age) (RAN)
- A failed or quota-held platform retried; "Keep pushing" (release.again 681-692); hand_again (shorts2.py:1810-1838) | tick / his tap | rule on the first send, too_old, pass on record | test_v12_release, test_onepr_g, test_mend_11dec | covered (READ)
- "Post it" on the kept-Shorts card | specials._kept_answer 585 -> approve(kept=True) -> rule(word=True) | his tap | judged_only | test_partb_d_release d1 | covered (READ)
- Upload resumed after a timeout or a cut job | release._youtube 453 -> publish.orphan 129-152 (ORPHAN_H 72, :126/:147) | settle | the ledger adopts the earlier copy, inside 72 h only | test_patch2_owner, test_duet_resil_upload (inside 72 h) | RED B4 (RAN)
- HD gate makes a private Short public | hdgate.tick 165 -> finish 141 -> go_public 94 (old_hold 173) | tick | YouTube's kids / AI-label read; rule was asked before the private upload | test_v12_hdgate, test_mend3_sweeps | covered (READ)
- Instagram and Facebook Reels | release.py:502, 508, 537 | same _release | same rule | test_v12_release | covered (READ). Note: the temporary public Drive link is closed in a finally (514-521, 541-548); if closing fails only an ERROR log line is written (READ; no red test)
- Special reels, pilot Shorts, hero-still Short, audio-drop reel | truth.OLD_DOORS = {} and OLD_DOORS_MAX = 0 (truth.py:497-498); specials._held 415-424 posts nothing | - | - | test_v12_cutdowns:144 | covered (READ)
- Title changed on a public Short | packaging.apply_short_title 389-403 | his tap; SHORT_TITLE_PICK_ON ships FALSE (core.py:1637) | natural_issues only | test_job4b_face | switch off, no red test (READ)
- Translated title / description; thumbnail on a public Short | release._translations (HR.apply 376); release.py:401 | after processing | translate's own checks; drawn by code | test_v12_f302/f314 | covered (READ)
- The channel's own comment under a Short | ladder.own_comment 586 (text 570-578) | tick, never while paused | Short public under 48 h; text from premise/title | test_update_comment | covered; shares B1's gap through the title (INFERRED)

Long videos:
- Normal publish | episode.py ~1200-1410 (_finish) | production | final gate CON.run("final"); a failure is held, "Nothing was uploaded."; a video under review goes up private; _channel_lock fails closed | test_v12_afb_bowner F2, test_v12_owner | covered (READ)
- Upload privacy and the ledger | publish.py:43-55 (yt_body), 264-355 (yt_upload) | any upload | private unless publish_at; Upload_Hashes read first (ANTI_MYTH_ON) | test_v12_hdgate, test_v12_launch | covered (READ)
- hdgate.go_public, "the one door" | hdgate.py:94-140 | callers | reads only the HD_Wait row, made-for-kids, AI label; never the pause, the uploads lock, KILL or the final gate - each caller must | - | see B5 (READ)
- Appetite act a (Part 2 early) | appetite.py _act_a | 48-hour rule | clear_to_post(scheduled=True) | test_v12_launch | covered (READ)
- "Bring it back" tap, and any Approve of an undone Part 2 | salvo.py:547-563 (go_public :557); appetite.py:287-297; contract.approve 1912-1915 | his tap / any Approve | NONE | - | RED B5 (RAN)
- His Approve on the review card | contract.py:1778-1784 | his tap | _channel_lock | RUL-U1h tests | covered (READ)
- creative_review silence | contract.py:1557 approve_by_silence -> clear_to_post 1512 | card default | clear_to_post | test_v12_afb_bowner U1d, test_v12_owner:2184 | covered (READ)
- floor_eye silence | floor.py:606-618 (:611), eye_sweep 624-632 | card default | clear_to_post ONLY while TWO_SCREENS_ON is TRUE; else CON.approve with no check | - | RED B6 (RAN)
- Other long-video cards (contract_hold, floor_hold, title_pick, prepublic, decided_post, appetite, risk_lock) | notify DEFAULTS; contract.py:1821-1827, floor.py:634-637 | expiry | no default handler: EXPIRED, nothing goes public | - | no fault (READ)
- Launch pair, his kept taps | salvo.py:540-544 | tick | pair_clear + _channel_lock | test_v12_launch | covered (READ)
- End of the pause re-schedules HELD videos | manage.py:170-190 (yt_schedule :184) | first tick after Resume | _held_young (age only) | - | RED B7 (RAN)
- Uploads close (risk.lock) while a long video is on YouTube's schedule | risk.py:66-73 (:69) | rejected or vanished video | sets UPLOAD_LOCK only | - | RED B8 (RAN)
- The pause takes scheduled videos private | manage.py:112-140 (loop :119, Episodes rows only) | paused tick | - | - | RED B9 (RAN)
- Packaging rescue: title swap on a live video | manage.py:1771 -> 1846 _runner_up -> 1853-1876 _swap (yt_set_title :1862/:1866); title_b from episode.py:1307/1436 | daily learn job (runs even while paused) | PK.may_edit (clock) only | test_v85 (timing only) | RED B10 (RAN)
- Rescue's second move (thumbnail); title rotation (PKG_ROTATE_ON FALSE, filtered at packaging.py:71); his title pick | manage.py ~1832-1838; packaging.py:218, 209 | daily / tick / tap | may_edit / switch / his tap | test_v85 | covered (READ). The B thumbnail words (thumb_text_b) are not checked either (INFERRED, no test)
- First uploaded title | growth.py:63-77 choose_titles; contract.p_titles:449 | production | when every title is flawed it only logs WARN (growth.py:76) and uploads the least flawed; p_titles counts titles only | - | same gap as B10 (INFERRED, no separate test)
- Translated titles and descriptions | hours.py:215-245 | tick, LOCALIZATIONS_ON TRUE | "is it a translation" check; the status filter leaves out only KILLED/FAILED | test_v12_f302:63 | covered (READ). A DROPPED video still gets a paid translation (INFERRED)
- Appetite acts b (comment) and c (description link) | appetite.py:305-360 (:337, :351) | Part 2 public | salvo.line_ok; may_edit(clock=False) | test_v12_launch, test_v12_v4c_4 | covered (READ)
- Make-up slots (makeup.py), Breakout orders, tools/repair.py | - | cadence / tick / CI | normal production and its gates; repair publishes nothing | test_v12_ladder | no own road (READ)
- Compilation | spinoff.py compile_month 284+ | monthly | CON.run("compilation") + _channel_lock | test_v12_f301* | covered (READ)
- Case Files | spinoff.py:182-186 _publish_long (public) | CASEFILES_ON FALSE; the cli --force skips the switch and has no final gate | - | manual only (INFERRED, no test)

Posts, comments, other public text:
- The long video's channel ("pinned") comment | manage.py:729-730 -> publish.py:527-541; text from episode.py:1306 (model-written, prompts.py:188) | release(), once public | the video must be public; nothing reads the text | - | RED B11 (RAN)
- Jury comment and its "pin this" card | manage.py:996-1006 -> community.py:69-81 (insert :75, pin card :79) | daily learn() | yt_id set, slot passed, at most 28 days, show_plan; NO status check | test_v9_community:72 (posted once only) | RED B12 (RAN)
- Comment replies | community.py:181-203 (auto, COMMENT_REPLY_MODE ships "draft"), 277-301 (his tap; COMMENT_REPLY_ASK_ON ships FALSE) | - | template text / his tap | - | covered by design (READ)
- First-comment ask | ladder.py:525-558 | FIRST_COMMENT_ON ships FALSE | Shorts that were public | - | covered (READ)
- Playlists | publish.py:510-525 | at upload | names from code | - | covered (READ)
- Instagram carousel | manage.py:732 -> carousel.py | after the long video is public | slide and caption text are not checked | - | note only (INFERRED, no test)
- Community post | digests.py:83-100 | text in his digest, he pastes it | his hand; no API call | - | covered (READ)
- Channel description, branding, end screens, hearts | - | - | - | grep finds no writer | no road exists (READ)

### The cards at the first tick after a Resume (RAN)
Played with a scratch test (run and then deleted): cards made on 9, 11, 13, 15 and 16 Dec at 10:00, paused from 16 Dec, shipped values (TWO_SCREENS_ON TRUE, CARD_LAPSE_H 48, CARD_OLD_DAYS 14), Resume 24 Dec. The paused tick runs no default at all (manage.py:429-452, READ). At the first tick: the 9 Dec cards lapse (notify.py:826), every other card is renewed (notify.py:217-232, 821-823: only expires_at changes), and NOTHING fires. One wait later: the Shorts of 13-16 Dec default through specials.approve -> release.rule (25 Dec), the reviews of 15-16 Dec through approve_by_silence -> clear_to_post (27 Dec), and every one of them passes its gate. Rule (INFERRED from the code): for a Resume on day R, a card with wait w defaults at R+w only if it was made at or after R+w-14 days; the same holds for Resume on 22 or 26 Dec. Only special_ready (Shorts) and creative_review / floor_eye (long videos) publish by silence; org_lever refuses, build_ready merges code only after 24 h green and never on a stale card, build_wait spends only through its own month's card, risk_gone closes uploads. Faults found here: B6 (floor_eye with the switch off) and B13 (the renewed review card's text).

### Findings

B1. A Short's title is never checked before it goes public.
- Read: release.py:456 (public at once with HD_GATE_ON FALSE, core.py:1761); release.texts 180-194 (the title is YouTube's title, Instagram's caption, Facebook's description); release.compare 220-227 (text_issues on the title only after the upload); release.gate 724-731 ("The Short is public by then, so nothing is held"); shortseat.shape_report 211 (script lines only); shorts2.valid 514-519 (a title exists). No caller of ASK_RX / text_issues reads the title before the upload (READ, grep).
- What happens: a checked Short titled "... Subscribe for part 2" is uploaded PUBLIC on his Good; only afterwards its receipt says DRIFT and the release gate logs FAILED; it stays up (RAN).
- His order: job 25 "a video that fails its gate is remade or held, NEVER posted"; release.py:185 "No ask anywhere: a Short asks for nothing".
- Red test: tests/test_duet25_public_shorts.py::test_a_short_whose_title_carries_an_ask_goes_up_public_and_is_only_judged_after -> `AssertionError: uploaded PUBLIC with a title the release sheet itself calls wrong (["an ask ('Subscribe')"])`.
- Worst cost: a Short with an ask, a courtroom word or a link in its title, on three platforms; he hears of it as a memo and takes it down by hand in each app.
- Mend: in release._release, before any upload, refuse the Short through _refuse when text_issues finds anything in any platform's text from texts(row).

B2. release.settle posts a Short older than CARD_OLD_DAYS at the first tick after a long pause.
- Read: release.settle 862-873 (only LADDER_WINDOW_DAYS 30); notify.too_old 174-179 ("What is that old is never re-asked, posted, approved or merged by a sweep or a default"); the other sweeps honour it (specials.py:566, shorts2.py:1822, hdgate.py:173).
- What happens: a checked Short queued while uploads were closed is posted by settle 20 days after it was made, with no word from him and no old_private card (RAN).
- His order: the desk's ruling written at notify.py:175-176; job 25 "his silence after a wait ... a make-up".
- Red test: tests/test_duet25_public_shorts.py::test_a_short_made_more_than_card_old_days_ago_is_posted_by_settle_at_the_first_tick_after_a_long_pause -> `AssertionError: settle posted a Short made 20 days ago, past CARD_OLD_DAYS (14)`.
- Worst cost: a 2-4 week old Short goes public by itself the moment he resumes and takes one of the month's slots.
- Mend: in settle, pass over a Short whose made is NT.too_old unless NT.old_waived(sid), and ask him once with NT.old_hold(...) as ready_sweep does.

B3. The release rule trusts the record's "pass" over a failed measured check on the Short's own ledger.
- Read: release.rule 797-815 (reads checks == "pass", then looked_not); looked_not 787-795 re-reads only LOOKS = ("short_look", "short_stranger") (:768); the rule's docstring says a record's pass "is never trusted over its own ledger".
- What happens: the newest short_file row for short_moving says FAIL; rule() returns '' and his Good posts the Short (RAN). Reachable when a row came from older code or a check's row is written after the hand-over (INFERRED).
- His order: job 25 "a video that fails its gate is remade or held, NEVER posted".
- Red test: tests/test_duet25_public_shorts.py::test_his_good_posts_a_short_whose_own_ledger_shows_a_failed_measured_check -> `AssertionError: the release rule said '' (nothing wrong) and the Short went up`.
- Worst cost: a Short with frozen seconds or a silent first second goes public on his tap or his silence.
- Mend: looked_not (or rule) reads the newest Feature_Ledger row of every check of stages short and short_file and refuses any that is not PASS or NOT_PART (on his word, a judged FAIL may still pass).

B4. An upload that went through just before a pause is uploaded a second time after the Resume.
- Read: release._youtube 450-462 (orphan, then yt_upload, then _save); publish.orphan 129-152 (ORPHAN_H = 72 at :126, older rows skipped at :147); publish._upload_unknown 184-205 ("Nothing is uploaded again until YouTube has been looked at"); publish._published 109-115 blocks only rows with public_at, which an orphan never gets.
- What happens: the Short is uploaded, the job is cut before its record is written, the pause lasts 8 days; settle finds the ledger row older than 72 h, adopts nothing and uploads again: youtube 2, instagram 1, facebook 1 (RAN). The same 72 h limit applies to long videos through episode._finish (INFERRED).
- His order: OWNER_REQUIREMENTS_LEDGER.md:148 "NEVER THE SAME VIDEO TWICE"; :255 "nothing public is uploaded again"; CLAUDE.md The doors.
- Red test: tests/test_duet25_public_shorts.py::test_a_short_whose_upload_went_through_just_before_the_pause_is_uploaded_a_second_time_after_the_resume -> `AssertionError: the Short went up a second time 8 days after its first upload ... {'youtube': 2, 'instagram': 1, 'facebook': 1}`.
- Worst cost: the same Short public twice on YouTube: split views and a reused-content risk for the channel.
- Mend: publish.orphan drops the ORPHAN_H age limit for a short (or upload_unknown) ledger row that no record holds: adopt it, or raise so nothing is uploaded.

B5. "Bring it back" makes Part 2 public during the pause or with the uploads closed.
- Read: salvo.py:547-563 (go_public :557) with no _channel_lock, KILL or clear_to_post; appetite.py:287-297; contract.approve 1912-1915 sends any Approve of an undone Part 2 here too.
- What happens: while paused, the tap (or an Approve) makes Part 2 public at once (RAN).
- His order: ENFORCEMENT_MATRIX.md:228 "A DEFAULT NEVER SKIPS A CHECK ... uploads open and not paused"; job 25 "NEVER posted".
- Red test: tests/test_duet25_public_long.py::test_bring_it_back_makes_part_two_public_while_the_pipeline_is_paused -> `AssertionError: Part 2 went public during the pause: Part 2 is public again`.
- Worst cost: Part 2 public while he has paused everything, or right after YouTube rejected a video (strike risk); the card has no expiry, so an old tap can do it at any time.
- Mend: salvo.back returns "held: <why>" when CON._channel_lock() (and KILL) says no, before go_public.

B6. With TWO_SCREENS_ON FALSE, floor_eye silence schedules a video past his KILL and past the uploads lock.
- Read: floor.py:611 `CON.approve_by_silence(ep, msg) if S("TWO_SCREENS_ON", bool) else CON.approve(ep)`; contract.approve 1912-1925 checks nothing; the card says "goes public by itself" whatever the switch (episode.py:1399, 1402); manage.kill_check 92-110 never reads AWAITING_APPROVAL.
- What happens: his silence sets SCHEDULED and a YouTube publish time on a video he typed KILL for (RAN); a second test, removed as a duplicate, showed the same with UPLOAD_LOCK on (RAN).
- His order: contract.clear_to_post docstring "A DEFAULT NEVER SKIPS A CHECK"; ENFORCEMENT_MATRIX.md:228 "not marked KILL by him in its row, uploads open and not paused"; CLAUDE.md judged floor "never a pass".
- Red test: tests/test_duet25_public_long.py::test_floor_eye_silence_schedules_a_video_he_typed_kill_for -> `AssertionError: his KILL was passed over: SCHEDULED, YouTube time ...`.
- Worst cost: a video he killed, or one made right after a rejection, goes public. The shipped TRUE avoids it; the switch off, which is his to set, opens it. creative_review has a switch-off test (test_v12_owner.py:2184); floor_eye has none.
- Mend: floor.py:611 always calls CON.approve_by_silence(ep, msg), whatever the switch.

B7. The end of the pause re-schedules HELD videos while the uploads are closed.
- Read: manage.py:170-190 (resume_held; yt_schedule at :184 after _held_young only; no lock read).
- What happens: at the first tick after Resume with UPLOAD_LOCK on, a HELD video becomes SCHEDULED on YouTube (RAN).
- His order: OWNER_REQUIREMENTS_LEDGER.md:195 "a rejected or vanished video closes the uploads the same day (risk.lock)"; the risk card's "the next violation inside 90 days is a strike".
- Red test: tests/test_duet25_public_long.py::test_end_of_pause_reschedules_held_videos_while_the_uploads_are_closed -> `AssertionError: uploads closed, yet the end of the pause made it SCHEDULED for ...`.
- Worst cost: the next video goes public right after a rejection, while the dashboard says uploads are closed.
- Mend: resume_held returns at once when CON._channel_lock() is not empty.

B8. Closing the uploads (risk.lock) leaves a long video on YouTube's schedule.
- Read: risk.py:66-73 (:69 sets UPLOAD_LOCK only); hold_scheduled runs only while paused (manage.py ~452); hdgate.long_tick moves times only with HD_GATE_ON.
- What happens: a SCHEDULED long video stays on YouTube's schedule after the lock and goes public at its slot (RAN).
- His order: as B7.
- Red test: tests/test_duet25_public_long.py::test_closing_the_uploads_leaves_a_scheduled_long_video_on_youtubes_schedule -> `AssertionError: uploads closed, yet FAKE_EPDB5.mp4 stays on YouTube's schedule ...`.
- Worst cost: as B7: a strike risk while the lock says closed.
- Mend: the tick runs hold_scheduled("uploads closed") whenever launch.lock_state() == "on".

B9. The pause misses a long-video upload that has no Episodes row.
- Read: manage.py:112-140 (hold_scheduled loops over Episodes rows only, :119); the upload is on Upload_Hashes (kind long, public_at empty) and on YouTube's schedule.
- What happens: a run cut after the upload and before its row write leaves the video scheduled; production does not run while paused, so PUB.orphan never adopts it, and it goes public at its slot during the pause (RAN).
- His order: the hold_scheduled docstring "videos already on YouTube's schedule are switched to private so they do NOT publish on their own"; job 25 "an upload resumed after a timeout".
- Red test: tests/test_duet25_public_long.py::test_pause_leaves_an_upload_without_its_episodes_row_on_youtubes_schedule -> `AssertionError: the pause never asked YouTube to hold FAKE_EPDB6.mp4; it goes public by itself ...`.
- Worst cost: an unreviewed long video public in the middle of his pause. Narrow trigger: a crash or timeout between upload and row write.
- Mend: hold_scheduled also takes private every Upload_Hashes kind-long row with empty public_at whose yt_id has no Episodes row (the set PUB.orphan adopts).

B10. The packaging rescue puts an unchecked runner-up title on a public video.
- Read: episode.py:1307, 1436 (_title_b keeps the runner-up unchecked); growth.py:63-77 (choose_titles keeps a flawed runner-up); manage.py:1853-1876 (_swap, yt_set_title :1862/:1866); PK.may_edit checks the clock only.
- What happens: 72 h after a slow start, the daily job (it runs even while paused) renames the live video to a title carrying "bloody" (RAN; a duplicate test, removed, showed the same with "Bloodbath").
- His order: CLAUDE.md Opening "anything a viewer reads or hears first passes packaging.ad_risk"; core.py:777 AD_SAFE_ON; job 25 "a title ... change in public".
- Red test: tests/test_duet25_public_long.py::test_packaging_rescue_swaps_in_a_runner_up_title_no_check_has_read -> `AssertionError: swapped title: the public title became 'Bloody Gravity: What You Feel If Earth Stops' (['bloody'])`.
- Worst cost: a limited-ads title on a public video at the moment it is being rescued, with nobody looking.
- Mend: _swap (or _title_b) drops a title_b for which growth.title_issues / packaging.ad_risk returns anything.

B11. The long video's channel comment goes public with no check of its words.
- Read: episode.py:1306 (pinned_comment from the model, prompts.py:188); manage.py:729-730; publish.py:527-541.
- What happens: release() posts release.json "pinned" word for word under the public video (RAN).
- His order: core.py:777 AD_SAFE_ON (gore, injury detail, profanity rejected by code); job 25 (a comment is a road to public).
- Red test: tests/test_duet25_public_posts.py::test_the_long_videos_channel_comment_goes_public_with_a_gore_word -> `AssertionError: channel comments posted under the public video that the advertiser-safety rule rejects: ['Guilty or not guilty? Tell us who survives the bloodbath.']`.
- Worst cost: the channel's own violent or rude comment under a new long video: ad money and reports.
- Mend: release posts the comment only if packaging.ad_risk returns nothing for it; otherwise it skips it and logs why.

B12. The jury comment is posted under a dropped film, and he is asked to pin it.
- Read: manage.py:1000-1006 (looks at yt_id, slot passed, 28 days, show_plan; never status); community.py:69-81.
- What happens: the daily learn() inserts the jury comment under a DROPPED, never-published film and sends him a "pin this comment" card (RAN).
- His order: job 25 "a video that fails its gate is remade or held, NEVER posted ... a comment".
- Red test: tests/test_duet25_public_posts.py::test_the_daily_job_posts_the_jury_comment_under_a_dropped_film_and_asks_him_to_pin_it -> `AssertionError: under the dropped film: comments [...]; pin ...`.
- Worst cost: a wrong card about a film he dropped and 50 quota units; if YouTube refuses the comment on a private video, the row is marked FAILED and the jury comment never posts if the film is approved later (INFERRED).
- Mend: post only when the status is in dash.PUBLIC_LONG (LIVE / LIVE1).

B13. The review card renewed after a Resume still names the slot that passed.
- Read: notify.py:217-231 (renew changes only expires_at, :230); contract.await_approval 1876-1910 (the tail names the silence time and the slot).
- What happens: card made 15 Dec, slot 19 Dec, paused across it; renewed on 24 Dec for 72 h, it still says "approved by your silence from Fri 18 Dec, 3:30 pm ... goes public on its slot, Sat 19 Dec, 8:30 pm"; approve will in fact pick the next free slot, which no card names before it happens (RAN). The default itself still goes through clear_to_post (READ): no gate is skipped.
- His order: job 25 "a card's default when it expires (above all the cards that all expire at the first tick after a Resume)"; CLAUDE.md "never make him repeat anything".
- Red test: tests/test_duet25_public_long.py::test_review_card_renewed_after_the_pause_still_names_the_slot_that_passed -> `AssertionError: renewed card still says: ...goes public on its slot, Sat 19 Dec, 8:30 pm.`
- Worst cost: he reads that it already went out and does nothing; his silence then posts it at a slot he was never shown.
- Mend: renew rewrites the creative_review / floor_eye tail through one helper that recomputes the silence time and the slot approve would pick.

## PART D - THE MENDS, A SECOND READING (branch mends-18dec, 8054dba)

The branch was on GitHub at 18 Dec ~02:45 UTC. Above main it holds job 24's commits (proven in DUET/REPORT_JOB_24.md, not read again here) and the six typed mends: b126fa1 T6, b68e7d1 T8, 2fba723 T9, 76befa4 T21, d0dec05 T14, 8054dba T9b. The red tests of this part are tests/test_duet25_mends_t6t8.py, test_duet25_mends_t9.py and test_duet25_mends_t21t14.py; they RUN AGAINST mends-18dec (8054dba) - on main the code they test does not exist yet. RAN on a scratch copy at 8054dba: `WI_FAKE=1 python -m pytest -q tests/test_duet25_mends_t6t8.py tests/test_duet25_mends_t9.py tests/test_duet25_mends_t21t14.py` -> `14 failed in 132.06s`, each on its own assert; Plan Guard GREEN.

### Undo proofs (each mend's product change undone in a scratch copy, its own tests kept; RAN)
- T6 b126fa1: `git revert --no-commit b126fa1; git checkout HEAD -- tests/` -> tests/test_m5_voice_roads.py `3 failed in 11.52s`. Undoing only run()'s `getattr(e, "script", None) or sc` (shorts2.py:1775) also gives `3 failed`: every hunk is guarded.
- T8 b68e7d1: -> tests/test_audit_15dec.py `1 failed, 15 passed in 301.02s`; the one red is the commit's own test_a_make_broken_by_a_refusal_is_not_made_again.
- T9 2fba723: reverting it on top of T9b conflicts (specials.py; test_m7_dead_ends.py), so T9b then T9 were reverted --no-commit -> test_m7_dead_ends.py + test_partb_d_handover.py `10 failed in 4.86s`.
- T9b 8054dba: -> the same two files `4 failed, 6 passed in 4.44s` (its four tests red; its fifth, test_old_words_are_kept_when_the_age_cell_was_raised, guards T9's clause and goes red when T9 is undone).
- T21 76befa4: -> tests/test_m_keep_after_make.py `5 failed in 250.13s` (all five cases).
- T14 d0dec05: -> tests/test_m12_machine_mails.py `3 failed in 0.79s`.
No mend's own test stays green when its change is undone. No mend adds a paid call or a retry without a bound (READ, all six diffs).

### T6 - a failed voice road carries its own script out
D1. A Short is heard, and ear-rewritten, a second time after the rewrite's voice failed once.
- Read: shorts2.py:1550 (`_EAR_HEARD = set()`, "at most ONE hearing and ONE ear rewrite a Short"), 1561-1563, 1595, 1626, 1659, 1775. The per-job sets that bound the repairs (_EAR_HEARD, _OPEN_RETRIED, _GATE_MENDED) start empty in the next job, which T6 now resumes into.
- What happens: run 1: the ear misses, the rewrite's voice fails, the Short waits VOICE_WAITING; run 2: the rewrite is voiced, heard again, missed again, and a second paid rewrite runs (RAN). The same lets the opening retry reach 4 tries against OPEN_RETRY_TRIES 3 (:1422) and the gate mend 3 against GATE_MEND_TRIES 2 (:1491) (INFERRED, not tested).
- His order: ENFORCEMENT_MATRIX.md:386 "A MISS SENDS THE STRANGER'S OWN WORDS TO THE WRITER FOR ONE REWRITE"; shorts2.py:1550.
- Red test: test_duet25_mends_t6t8.py::test_a_short_whose_ear_rewrite_lost_its_voice_is_heard_and_rewritten_a_second_time -> `AssertionError: hearings 2, paid ear rewrites 2 for one Short (at most one of each)`.
- Worst cost: an extra hearing and rewrite, about Rs 15 (formats A, S1) to Rs 35 (C) a Short at the offline prices (RAN, stranger.miss_inr); a bound broken in silence.
- Mend: keep the road's spent tries in the kept draft and seed the three sets from it when a waiting Short is resumed.

D2. A Short whose first version passed every check is lost when the rewrite's voice fails and the gate later holds the rewrite.
- Read: shorts2.py:1558 ("a rewrite the gate holds = the passing first version is kept and made"), 1595, 1597-1601, 1659, 1680-1685.
- What happens: T6 keeps only the unchecked rewrite in the draft; in run 2 the gate holds it (short_story), the mend cannot repair it, and the Short ends HELD with no picture paid; with a working voice the same scripts make the passing first version (RAN).
- His order: shorts2.py:1558; ENFORCEMENT_MATRIX.md:386.
- Red test: test_duet25_mends_t6t8.py::test_a_short_whose_ear_rewrite_lost_its_voice_is_lost_when_the_gate_holds_the_rewrite -> `AssertionError: no picture paid; the Short ended 'HELD (short_story)'`.
- Worst cost: a lost Short whose writing and voice were paid; the slot waits HELD_WAIT_H.
- Mend: in the ear's `except NewVoiceOnce`, keep the passing first version in the draft as the fallback the resumed gate hold makes.

### T8 - bc864ef never re-buys a refused request
No fault proven. Read: shorts2.py:1844 (FAL_REFUSED), 1846-1880 (_make_again), 1264-1310 (make); media.py:15-48, 268-318; steward.py:8, 42-48, 132-138, 179-204; clips.py:103-120. The pattern matches exactly fal_run's two raw 4xx texts, leaves out 401-403, 408, 429 and every FalUnsettled text; it is read inside the existing try before the money door; nothing is swallowed (READ). Not claimed (INFERRED, no red test): a "fal result 4xx" after a COMPLETED job may not repeat on the same request, so a make-again that could have worked is dropped; and steward.report_failure counts refusals as the model's failures (not T8's).

### T9 and T9b - no dead end in silence; a Remake in a pause
D3. The one line about Shorts kept after a failed hand-over is lost for good if sending it fails once.
- Read: shorts2.py:1997 (rows marked first), 2013-2018 (`try: NT.send(...) except: log WARN`); notify.py:419.
- What happens: the send raises once; later ticks never pick the rows up again; he is never told (RAN).
- His order: plan T9 "no dead end in silence: old hand-overs become 'kept' with one line"; job 25 D "an error swallowed".
- Red test: test_duet25_mends_t9.py::test_the_line_about_kept_shorts_is_never_lost_when_it_fails_to_send -> `AssertionError: []`.
- Worst cost: made Shorts kept with no word to him, ever.
- Mend: mark the rows only after the line is sent, or keep the unsent ids for the next tick.

D4. The kept line says the Short is older than it is.
- Read: shorts2.py:1995 (a row with the old words is kept whatever its age), 2015-2016 ("made more than {CARD_OLD_DAYS} days ago" always).
- What happens: with CARD_OLD_DAYS 30 a 20-day-old row reads "made more than 30 days ago" (RAN).
- His order: job 25 D (untrue words on his screen); START.md words for his eyes.
- Red test: test_duet25_mends_t9.py::test_the_kept_line_never_says_the_short_is_older_than_it_is -> `AssertionError: 1 Short is kept, not posted: its hand-over failed and it was made more than 30 days ago.`
- Worst cost: an untrue line on his phone.
- Mend: name the age only for rows kept by age; say "its hand-over failed" for the others.

D5. A Short handed over late on T9's daily retry is posted by his silence after it is older than CARD_OLD_DAYS.
- Read: shorts2.py:1995, 2002 (daily retries to day 14 from making); specials.py:566 (ready_sweep's guard reads the card's age only); release.rule (no age); notify.py:175-177 (M6: "What is that old is never re-asked, posted, approved or merged by a sweep or a default").
- What happens: a Short made 13.5 days ago is handed over, gets a special_ready card, and 100 hours later the default and ready_sweep post it at 17.7 days old (RAN).
- His order: notify.py:175-177.
- Red test: test_duet25_mends_t9.py::test_a_short_handed_over_late_is_never_posted_by_silence_past_the_age_limit -> `AssertionError: ['SH209912040910', 'SH209912040910', 'SH209912040910']` (posted).
- Worst cost: a stale Short public by default, with no tap from him.
- Mend: ready_sweep / _ready_silence also skip a Short whose made or ts is NT.too_old. (Same rule as B2 on main's settle.)

D6. A Remade Short, or one kept after a failed hand-over, is counted as made by the month's make-up.
- Read: specials.py:586, 593 (REMADE starts "HELD ("); makeup.py:34-44 (short_lost counts only unmade and FILE_HELD); shorts2.py:210 (made_this_month leaves kept rows out).
- What happens: after a Remake, made_this_month is 0 but short_lost and short_left_over are 0 too, so the place is never made up (RAN). The same holds for HANDOVER_OLD rows (READ). The typist named it R-c and left it.
- His order: the desk rulings of 18 Dec "no count reduced, nothing dropped in silence" (PLAN_MENDS_18DEC.md:274).
- Red test: test_duet25_mends_t9.py::test_a_remade_short_leaves_its_place_to_be_made_up -> `AssertionError: (0, 1)`.
- Worst cost: one Short short each month for every Remake or kept hand-over.
- Mend: makeup.short_lost/short_made treat a REMADE or HANDOVER_OLD row like FILE_HELD.

D7. A Remake whose Sheet write fails leaves the old Short waiting for ever with no card.
- Read: notify.py:797 (the card is ANSWERED before the handler runs); specials.py:586, 590 (`except Exception: return "remake could not start: ..."`); ready_sweep acts only on DEFAULTED cards.
- What happens: the write raises once; he reads "remake could not start"; the Short stays AWAITING_APPROVAL with no open card and still counts as made (RAN).
- His order: plan T9 "no dead end in silence"; job 25 D "an error swallowed".
- Red test: test_duet25_mends_t9.py::test_a_remake_whose_write_fails_leaves_no_short_waiting_without_a_card -> `AssertionError: (['SH209912180911'], 'AWAITING_APPROVAL', 1)`.
- Worst cost: a paid Short neither posted nor kept, holding a place of the month.
- Mend: on any exception before REMADE is written, reopen the card.

D8. A Remake of the cast intro in a pause promises a new one that nothing will make.
- Read: specials.py:587 (one reply for every kind); .github/workflows/special.yml:2-3 (the cast intro "is started by hand"; the schedule runs only --kind special); cli.py:304.
- What happens: the reply says "a new one is made after your Resume, at the next start its schedule allows"; no schedule makes a cast intro (RAN).
- His order: job 25 D (untrue words); plan T9.
- Red test: test_duet25_mends_t9.py::test_a_remake_of_the_cast_intro_in_a_pause_never_promises_a_new_one -> `AssertionError: nothing was started: the pipeline is paused. The old cast_intro is kept ... a new one is made after your Resume ...`.
- Worst cost: he waits for a cast intro that never comes (the reel doors are off by default, so it is rare: INFERRED).
- Mend: for a kind with no schedule, start it at Resume or say plainly it must be started again.

D9. Shorts kept by the older "HELD (the hand-over failed twice)" still ring the kept-Shorts alarm.
- Read: shorts2.py:145 (the breaker leaves out only HANDOVER_OLD); the code before T9 wrote "HELD (the hand-over failed twice)" for the same cause (2fba723's diff).
- What happens: three such rows after a posted Short send a shorts_kept card (RAN). Whether such rows are on his Sheet now was not read (INFERRED).
- His order: T9b's own subject "kept old hand-overs never ring the kept-Shorts alarm".
- Red test: test_duet25_mends_t9.py::test_shorts_kept_by_the_older_twice_failed_hand_over_never_ring_the_kept_shorts_alarm -> `AssertionError: (True, '')`.
- Worst cost: a false alarm card.
- Mend: leave the older status out of the breaker's run too (or convert it once to HANDOVER_OLD).

### T21 - a bookkeeping raise never loses a paid Short
D10. One Sheet read T21 left bare still writes a paid Short FAILED.
- Read: shorts2.py:1757 (`reviewed = sum(... _rows() ...)` after make, before _keep_master), 1777-1780 (the except writes FAILED while `made` is empty). INFERRED, same class: CG.lines(...) at :1711.
- What happens: one read error after the forecast leaves `FAILED (the Sheet hiccuped)`, made empty, run returns ok False; the paid Short is never handed over (RAN).
- His order: T21's own title; OWNER_REQUIREMENTS_LEDGER.md:17 (item 7) "no silly faults".
- Red test: test_duet25_mends_t21t14.py::test_a_sheet_hiccup_on_the_count_after_the_forecast_still_writes_the_paid_short_failed -> `AssertionError: ({'ok': False, 'why': 'the Sheet hiccuped'}, 'FAILED (the Sheet hiccuped)', '')`.
- Worst cost: a fully paid Short thrown away, and another one paid for.
- Mend: put the `reviewed` count (and the CG.lines argument) inside a try with a safe fallback, as T21 did for its five calls.

D11. A Short whose ladder step failed once is never on the ladder, and nobody is told.
- Read: shorts2.py:1763-1764 (WARN log only); ladder.py:61-73 (enter, called only from shorts2.py:1763), 78-79 (went_public returns False with no row).
- What happens: LAD.enter raises once; the Short is made, handed over and public, and LAD.row stays None after went_public and read (RAN).
- His order: OWNER_REQUIREMENTS_LEDGER.md:54 and :123 "Every topic starts as a Short ... A long video is made only about the topic of a Short that real numbers picked".
- Red test: test_duet25_mends_t21t14.py::test_a_short_whose_ladder_step_failed_once_is_never_on_the_ladder -> `AssertionError: []`.
- Worst cost: a Short that may be a breakout can never be ranked or promoted.
- Mend: went_public (or ladder.read) enters a made Short with no Ladder row, and writes a memo when it cannot.

D12. A brain tag that failed once is rewritten later with the wrong format and hook.
- Read: shorts2.py:1747-1749 (WARN only); brain.py:237 (_short_ids passes the Specials format as the premise), 304 (tag with no lead, hook, arm, holdout).
- What happens: ingest_shorts tags the Short ENSEMBLE / unknown where its row says S1 / countdown; arm {} and holdout empty (RAN, READ).
- His order: OWNER_REQUIREMENTS_LEDGER.md:80 "brain Thompson sampling (20% holdout)".
- Red test: test_duet25_mends_t21t14.py::test_a_brain_tag_that_failed_once_is_rewritten_with_the_wrong_format_and_hook -> `AssertionError: ('ENSEMBLE', 'unknown', 'S1', 'countdown')`.
- Worst cost: the learning core's format and hook comparisons and its holdout quietly wrong.
- Mend: keep the full tag on the Specials row when BR.tag fails, and have ingest_shorts tag from it.

### T14 - the machine-time messages and a told raise
D13. A told raise that hits a Sheet error says "not done, tap it again" though it was counted, so the second tap counts it twice.
- Read: dash.py:1227 (MACHINE_LIMIT_USD written first), 1229, 1232-1240 (_machine_raise_told with no try; its set_setting at :1238), 812-813 (any raise -> "not done ... Tap it again").
- What happens: limit 33, he taps FUNDED|github|8, the MACHINE_WARN_SENT write fails once, the limit is already 41, the ack says tap again; he does, and it is 49.00 (RAN).
- His order: OWNER_REQUIREMENTS_LEDGER.md:17 (item 7) "nothing that makes him come back to repair".
- Red test: test_duet25_mends_t21t14.py::test_a_told_raise_that_hits_a_sheet_hiccup_is_counted_twice_when_he_taps_again -> `AssertionError: ('49.00', [('FUNDED|github|8', 'FALSE', 'not done: it stopped on an error. Tap it again in a few minutes')])`.
- Worst cost: the pipeline counts USD 8 that GitHub does not allow; the "nearly used" alarm stays silent until GitHub stops every job to the 1st.
- Mend: wrap the _machine_raise_told call in its own try with a WARN, so the told raise still answers ok.

D14. A told raise withdraws only "nearly used" and "over"; the held alarm, the held Short's card and "runs out on <day>" stay open, and the page still reads Held.
- Read: dash.py:1232-1240 (only {m}:base and {m}:over dropped); machine_time.py:193-212 (held's keys and tag), 177, 238 (pace); nothing else closes them (READ, grep).
- What happens: 20 Dec, 7.00 left at 1.00 a day, "runs out on 27 Dec", a Short held; funded github 8 sets the limit to 20 and room opens, but all three rows stay OPEN and the tag is "Held" (RAN).
- His order: OWNER_REQUIREMENTS_LEDGER.md:259-263 (JOB 23) "a card settled by any route closes by itself with its reason"; T14's own subject.
- Red test: test_duet25_mends_t21t14.py::test_a_told_raise_leaves_the_held_alarm_and_the_pace_card_open -> `AssertionError: ({'pipeline_stop|machine|2026-12': 'OPEN', 'machine_time|2026-12|held|short': 'OPEN', 'machine_time|2026-12|pace': 'OPEN'}, 'Held')`.
- Worst cost: an untrue "Held" and "runs out on 27 Dec" on his phone for the rest of the month; he may raise GitHub's budget again for nothing.
- Mend: _machine_raise_told also drops the month's pace and held tags and closes the three keys, so watch and held tell again only what is still true.

## PART C - THE SAMPLE-MAKER'S MONEY SAFETY (branch m0-sample-workflow, 3643c8d; pull request 20)

Typed on 18 Dec ~07:00 UTC in ANOTHER CHAT than parts A, B and D, by Claude Fable 5.2 (NOT an Opus model), effort setting 80. That chat has no meter tool: the shared credit could not be read. No key, no network to a seller, nothing mended.
READ whole: whatifs/samples.py (443 lines), whatifs/samplekinds.py (285), .github/workflows/sample.yml (242), the branch's changes to cli.py and publish.py; of the tests: the helpers and the tests named below, every other test by its name and docstring.
RAN on a scratch copy at 3643c8d: `WI_FAKE=1 python -m pytest tests/test_m0_samples.py tests/test_m0_kinds.py tests/test_m0_workflow.py -q` -> `211 passed in 35.10s`. With tests/test_duet25_samples.py beside them -> `8 failed, 211 passed in 33.98s`, each red on its own assert (quoted below). Plan Guard GREEN with the file in. On this branch (main's code) the eight fail at their import, as part D's do: the code they test is not on main yet.

### The four questions
1. CAN A CARD MAKE ONE RUN SPEND MORE THAN ITS CEILING, OR BOTH RUNS MORE THAN Rs 500? - YES, in one way: a seller's bill above main's bound (C1; the desk's ruling R15 S4 chose how it is counted, the stop is passed all the same). Every other way I tried is shut: the gate refuses a card whose purchases at their bounds pass the ceiling (samples.py:285-286) and BUY asks again before every call (345; RAN their test_buy_asks_nothing_past_the_ceiling); a card cannot name a size, a length or a count - the request body of each kind is main's (samplekinds.py:75-93; READ); the words are held to 900 and 500 characters, which keeps the two voices sold by the character at their bounds (500 x 0.08 / 1000 = 0.04; READ); one request a purchase, never a loop (samplekinds.py:119-166: one post each; RAN their test_one_try_an_item_never_a_loop); the same card tapped again asks only keys never asked (samples.py:218-221; RAN their two tests of held keys); changed words under the same card and step are refused (266-267; RAN); a run that cannot be counted stops every tap (195; RAN).
2. IS EVERY PAID CALL BOOKED AT ITS UPPER BOUND BEFORE IT IS SENT? - In the run's LEDGER, yes, on every path I could play: the row stands "asked" at its bound on disk before the call (samples.py:348; RAN their test_the_ledger_is_written_before_and_after_every_call: a job killed inside the third call leaves paid, paid, asked); a timeout, a 5xx or an unreadable answer is "unsettled" at the bound and never asked again (samplekinds.py:125-151, 159-166; RAN their test_r2_classes_fal and _google); a 4xx and "no connection" count 0 (124-126, 158-160; ruling R2 - whether a seller bills a request it refused is NOT CHECKED: no live call); a second attempt of a run never buys (sample.yml:98; RAN their test_buy_runs_mains_code_on_attempt_1_only). In HIS BOOKS (Cost_Log), no: job book writes the rows after job buy, from the ledger GitHub kept (sample.yml:119-149). That leaves C2 (a ledger that never comes up is never booked) and C6 (one kind of re-run cannot book).
3. DO ONLY THE MAKING JOB'S STEPS HOLD THE TWO SERVICE KEYS? - In main's file, yes: FAL_KEY and GEMINI_KEY stand only at sample.yml:100-101, on step buy of job buy, which checks out main alone (78-81) and runs on the first attempt alone (98); no job has an env of its own; assemble, the one job that runs the branch's code, has no secret (RAN their test_the_keys_sit_on_one_step_each and test_buy_runs_mains_code_on_attempt_1_only; READ). samplekinds reads these two keys and no other (samplekinds.py:37-39) and sends them to the two sellers' own hosts (65, 122-146, 156-157, 204-205; the guard samples.py:403-414) - with ONE way out for the Google key: a redirect (C4). What no test here can show is FOR THE DESK, point 1.
4. CAN ANY STRING OF THE CARD REACH A SHELL OR A FILE PATH? - A shell: no. No run line of sample.yml holds a card string; the only word that leaves the gate is `step`, one of three fixed words (samples.py:78, 293), read in `if:` lines alone (sample.yml:172-183, 218) (READ). A file path: only an item's key, held to letters, digits and . _ # - (samples.py:40), so never a slash and never out of its folder (354; RAN: the keys "..", "." and "-rf" pass the check and stay inside bought/); a start or a reference must be a key of the card or of an earlier run's ledger and is opened only under bought/ or prev/ (59-62, 306-312; RAN their test_a_known_path_that_leaves_the_prev_folder_is_held). RAN: 20,000 cards with odd values in every field, each against three kinds of `known` -> check_card never raised. Two faults beside this question: C5 (a key that makes a hidden file) and C8 (a card that ends the check in a crash).

### Findings (most costly first)

C1. A seller's bill above main's bound takes a run past its ceiling and both runs past Rs 500.
- Read: samples.py:345 (before a call the item is counted at its bound), 356-360 (a bill above the bound is counted after it: "over" at its figure up to 3 x the bound, at 3 x beyond that), 343 (the kind is then asked no more in this run); samplekinds.py:240-252 (three kinds are billed by what the answer says: clip_h3max_768_3s by reference tokens, voice_google and pic_google by tokens).
- What happens: counted so far Rs 494.06, GATE hands run 2 a ceiling of Rs 5.94, the card's one picture is billed USD 0.17 (under 3 x 0.06): the run counts Rs 16.83 and both runs Rs 510.89 (RAN). One such bill a kind a run: counted, at most 2 x the bound above each = USD 0.92 = Rs 91 a run past its ceiling, and the same past Rs 300 and Rs 500. A bill past 3 x is counted at 3 x alone (its real figure is kept in usd_measured), so in truth there is no upper figure.
- His order: run 1 at most Rs 300, both runs at most Rs 500 (samples.py:10-11); this part's first question.
- Red test: test_duet25_samples.py::test_a_bill_above_its_bound_never_takes_the_runs_past_their_stops -> `AssertionError: (16.83, 5.94, 510.89)`.
- Worst cost: about Rs 91 above a stop in the counted case; more when a bill passes 3 x its bound (then the books hold 3 x and the seller's bill holds the truth).
- Mend: GATE and BUY count a kind whose bill is read from the answer at 3 x its bound until its answer is in, so no bill up to 3 x passes a stop. (The price: such a picture needs Rs 17.82 of room, not Rs 5.94. The desk's call.)

C2. A run whose ledger never reaches GitHub is counted by every later gate and never written to his books.
- Read: samples.py:193 (a run with a started buy step and no ledger counts at its gate's whole ceiling), 282 (and is taken off the month's room at every later gate), 437-438 (BOOK books only runs that have a ledger); sample.yml:103-110 (the ledger leaves the buying machine only by a last step of that job).
- What happens: run 1000 has a gate figure of Rs 250, its buy step started, no ledger came up (the machine was lost, or that upload failed). Every later GATE counts Rs 250 for it; the next run's BOOK writes no row for it, and no later one does (RAN).
- His order: every paid call is logged, and the month's all-in figure holds everything (CLAUDE.md, hard rule 2).
- Red test: test_duet25_samples.py::test_a_run_whose_ledger_never_came_up_is_booked_at_what_the_gate_counts -> `AssertionError: 0` (wanted 250).
- Worst cost: up to that run's ceiling (Rs 300 for a run 1, Rs 500 in all) spent at the sellers and missing from his month's spend for good, so a month can end that much above his all-in figure unseen; and the sample gates take the amount off the month's room in every later month too.
- Mend: BOOK also writes one row at the gate's ceiling (basis "bound") for an earlier run that has a gate figure, a started buy step and no ledger.

C3. In a tight month a sample run is let in with money the month's videos still need.
- Read: samples.py:282-283 (the room is governor.remaining_inr(): all that is left under his cap); governor.py:324-340 (a build may take only what is free AFTER the videos still to make are set aside).
- What happens: Rs 400 left under the cap, the videos still to make short by Rs 1,638 (governor.split: free_inr -1638): GATE lets a stage-1 card in with Rs 98.04 (RAN, the pipeline's own money functions).
- His order: the month's count is never reduced, a short month is bridged and said to him (CLAUDE.md:78); breakout first (hard rule 3). THIS IS A CHOICE, NOT A BROKEN STOP: his cap holds either way, and the plan's rulings are not in the repository, so I cannot see whether the desk ruled it.
- Red test: test_duet25_samples.py::test_a_sample_run_never_takes_money_the_months_videos_still_need -> `AssertionError: (98.04, -1638.0)`.
- Worst cost: up to Rs 500 of a tight month's video money; the Shorts still to make get fewer clip seconds for it.
- Mend: GATE's room is the smaller of governor.remaining_inr() and the free money a build reads (governor.build_free_inr), less the unbooked sample spend.

C4. The Google key follows a redirect to another host.
- Read: samplekinds.py:65 (the list of voice models) and 157 (the one paid request to Google) follow redirects; 205 (the clip link) forbids them; 156 (the key travels in the header x-goog-api-key).
- What happens: Google's host answers 307 to another host: the requests library sends the request again there WITH the key header (RAN without a socket; RAN also on two loopback servers: it drops fal's Authorization header on such a redirect, never x-goog-api-key). The guard does not see it: it wraps the first request only (samples.py:403-414; READ).
- His order: no secret in code, logs, the Sheet or mail (CLAUDE.md, hard rule 5) - a key in another host's log is the same harm; this part's third question.
- Red test: test_duet25_samples.py::test_the_google_key_never_follows_a_redirect_to_another_host -> `AssertionError: [('POST', 'generativelanguage.googleapis.com', 'gemkeyTESTONLY456'), ('POST', 'elsewhere.example.com', 'gemkeyTESTONLY456')]` (a stand-in key).
- Worst cost: the Google key in a stranger's log, and with it the words and pictures of the request - only if Google's own address ever redirects, which I have never seen it do (INFERRED: unlikely).
- Mend: `allow_redirects=False` on both requests, as line 205 already has.

C5. A purchase whose key begins with a dot is paid for and its file is left on the buying machine.
- Read: samples.py:40 (a key may begin with a dot), 354 (the file is bought/<key>.<ext>); sample.yml:111-118 (the upload of bought/ does not switch hidden files on); actions/upload-artifact v6, README and action.yml: "hidden files are excluded by default ... any file beginning with ." (READ on GitHub).
- What happens: the card check passes the key ".fig1"; BUY pays, writes bought/.fig1.png and the ledger says paid (RAN). The upload leaves the file out (INFERRED from the action's own page), so ASSEMBLE and SEND never see it and a later card that names it is held "source not bought".
- His order: money only for what reaches him.
- Red test: test_duet25_samples.py::test_a_key_that_begins_with_a_dot_never_buys_a_file_that_is_left_behind -> `AssertionError: the card check lets the key in and the upload leaves hidden files out`.
- Worst cost: the price of each such item (at most USD 0.6, Rs 59, for the music bed) for a file nobody gets.
- Mend: check_card refuses a key that begins with a dot.

C6. "Re-run all jobs" on a stage-2 or run-2 tap ends red at the gate and books nothing.
- Read: sample.yml:50-56 (the upload named sample-prev has no attempt in its name; the two beside it have: 61, 107), 121 (book runs only after a good gate), 132 (the promise: a re-run books it); the action's README: "it is no longer possible to upload to the same named Artifact multiple times" (READ).
- What happens: in a second attempt the gate runs again, uploads the name sample-prev again and is refused; `ok` is never set, so book is skipped (INFERRED: GitHub's side cannot be run here). "Re-run failed jobs" does not run the gate again and books as promised.
- His order: every paid call is logged (hard rule 2).
- Red test: test_duet25_samples.py::test_a_second_attempt_never_uploads_a_name_the_first_attempt_took -> `AssertionError: ['sample-prev']`.
- Worst cost: a run whose BOOK failed stays out of Cost_Log until the next tap or the other button; no money lost, a red run nobody can read.
- Mend: that upload gets `overwrite: true`.

C7. Ninety days after a run that bought nothing, every sample run is refused for good.
- Read: samples.py:167 (expired files are not read), 191-195 (a run is counted by its ledger, else as never started, else by its gate figure, else by its rows - else Refused); sample.yml:65, 109 (both files are kept 90 days).
- What happens: a run whose buy step ran and whose every purchase failed, was held or was refused books no row. While its two files are kept it counts 0 and the next tap goes; with both expired GATE answers "run 101 cannot be counted - nothing is made" on every tap (RAN).
- His order: no stop of his is broken; it is a dead end whose only way out is deleting that run on GitHub by hand.
- Red test: test_duet25_samples.py::test_a_run_that_bought_nothing_never_stops_every_tap_once_its_files_expire -> `AssertionError: {'go': False, 'why': 'run 101 cannot be counted'}`.
- Worst cost: no sample can be made from about 18 Mar 2027 on (90 days after the first such run); no money.
- Mend: BOOK writes one Cost_Log row of 0 for a ledger that counts nothing, so the run is counted by its rows once its files are gone.

C8. A card of nested brackets ends the gate with a page of code, not with its one plain line.
- Read: samples.py:74-75 (only ValueError is caught around json.loads), 260 (the check runs outside gate's own try).
- What happens: 11,999 opening brackets (23,998 bytes, inside the card's limit) -> RecursionError (RAN, Python 3.13); on the workflow's Python 3.11 a depth of 1,000 is enough (RAN: json.loads alone). The step fails, no output is set, nothing is bought.
- His order: a refused tap says why (the gate's own rule S6, samples.py:253-255).
- Red test: test_duet25_samples.py::test_a_card_of_nested_brackets_is_refused_with_a_reason_never_a_crash -> `RecursionError`.
- Worst cost: none in money; a red run with no reason on its page.
- Mend: catch RecursionError beside ValueError at samples.py:75.

### FOR THE DESK (no red test can show these; most important first)
1. THE CHECK "THIS BRANCH'S sample.yml IS MAIN'S" RUNS INSIDE THE FILE IT CHECKS (INFERRED from GitHub's rule; not runnable here). A run started by hand on a branch runs THAT BRANCH'S copy of sample.yml (sample.yml:5-6). The gate's comparison (samples.py:258-259; sample.yml:27-36) is a step of that copy: a branch whose sample.yml was changed runs as changed, and the comparison is never asked. It does stop the honest slip (an old branch whose old sample.yml still has the gate). So "BUY alone holds the keys" (sample.yml:3) holds against a mistake, not against whoever may push a branch and start the workflow - which is true of every workflow here that reads a secret. If the desk wants it shut: start Sample on main with the branch's name as its one input (GitHub then runs main's file by construction) and keep the two keys as secrets of an environment only main may use.
2. A KIND RENAMED OR TAKEN OUT OF MAIN'S TABLE STOPS EVERYTHING (RAN; the ruling S3/M18 at samples.py:112). With one earlier ledger that holds a kind the table no longer has: GATE answers every tap "ledger row 'x': kind 'pic_old' has no bound on main - nothing is made", and BOOK raises the same before it writes a row - so the run that just bought is not booked either (0 rows) - until that old run's files expire. A retired kind should stay in the table.
3. NOT CHECKED: any live seller (so: whether a refused request is ever billed; what the three token-billed kinds really bill); GitHub's own behaviour (the last steps after a lost machine or a timeout, the refusal of a second upload of one name, hidden files) is READ from GitHub's pages or INFERRED, never run; the tests ran on Python 3.13, the workflow names 3.11.
4. The eight red tests take the helpers of tests/test_m0_samples.py when they run; a typist runs them on m0-sample-workflow, not on main.
5. ABOUT THIS BRANCH'S OTHER RED TESTS (parts A, B, D; RAN): six of their files need the module time_machine when they are loaded, and nothing in the repository installs it (not requirements.txt, not checks.yml; main's own tests never use it). Without `pip install time-machine` the whole suite stops before its first test on any branch that carries them: `python -m pytest tests/test_v12_b10.py -q` here -> `1 failed, 125 passed in 644.69s` (test_the_unpacked_package_stands_alone: "6 errors during collection", ModuleNotFoundError: time_machine); with it installed that test -> `1 passed, 125 deselected in 52.45s`. A typist who copies those files needs the same install.

## NOT REACHED YET
- Part A (8): still running in the background (the baseline's six shards stood at 42%, 57%, 44%, 36%, 44%, 43% at 18 Dec 03:02 UTC). Every other part of job 25 is done or written as not reached. By the desk's note ("THEN JOB 26 AT ONCE"), job 26 starts now; each date's result is added to section (8) here as it finishes, without holding job 26 up.
- Part C: done on 18 Dec (above), on m0-sample-workflow 3643c8d as it stood at 07:00 UTC; a later push of that branch is not read.
