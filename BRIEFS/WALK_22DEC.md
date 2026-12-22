# WALK 22 DEC - one Short followed through the code (fresh reader, read-only)
Read: commit be5691f4 by git show / git grep only (22 Dec, to 10:55 UTC). Nothing run, nothing paid, no code changed. Paths are whatifs/.
CHECKED = I followed the value to its use at the lines given. INFERRED = said so. Sheet values = read by a read-only helper of mine on his
live Sheet (tab Settings, Owner_Actions) at about 10:45 UTC, relayed, not seen by me. No test was run: every finding is from reading.
Fact for the desk: be5691f4 IS pushed (origin/desk/batch2-now-22dec stands on it); origin/main (8112bda6, PR 56 merged) does not hold it.

## A. BEFORE HIS RESUME
A1. THE FIVE MENDS "IN BATCH 2" ARE NOT IN be5691f4 (PRIORITY_22DEC: "FIVE MENDS BEFORE THE RESUME, in batch 2"). CHECKED each:
 - double upload: no SENDING state anywhere (git grep SENDING = 0 hits, also on the pushed branch); release.py:613-641, settle :940-941 unchanged.
 - a void all-pictures look still goes on to the paid clips: shorts2.py:1914 "(a void answer goes on, as before)", :1796-1801.
 - paid build in a pause: machine_time.py:398-401 has no pause test.
 - ffmpeg failure = red job: core.py:2060-2061 excuses only requests/urllib3 and our own raise.
 The last four commits of the branch are other work (trial Short, pause card, machine count, tax word). COST: as READ_PR56 gave it.
 Mend: build the five before batch 2 is called final; a row each in IMPLEMENTED_22DEC, re-read at file:line.
A2. A LAUNCH-SLATE OPENING IS GIVEN UP AFTER 2 TRIES OF ANY KIND. shorts2.py:605-608 collects EVERY Specials row that carries the slate id;
 :617 "if len(had) >= SLATE_TRIES" (2) gives the row up. A crash, a job cut by the 60-minute clock, a voice or text hold count the same as
 a judged failure; the code's own rule elsewhere is "a crash says nothing about the topic" (:368, _spent_premises skips _failed rows).
 No filter for rows from before his Resume or for the trial Short's row. WHEN: the first days after Resume, when the slate (his five best
 openings) is used and outside services fail most. COST: one of five openings lost per two technical failures, nothing remade. He is told
 (_slate_alarm :619, "tried 2 times and is given up"), so (e) is met; the loss is not. CHECKED :600-625; which stops write a row with the
 slate id was read earlier in run() (:2347-2586), not re-read line by line: the crash and gate-hold rows do, a pre-pick money stop INFERRED not.
 Mend: count only gate-held rows toward SLATE_TRIES (skip _failed and MAKING rows); test: 2 crash rows + the row is still offered.

## B. BEFORE 1 JANUARY (B1: before 3 January 15:39 UTC)
B1. HIS ONE TAP "Set Rs 20,000/month" LEAVES HIS SCREENS ON 3 JANUARY AND IS NEVER SENT AGAIN. notify.py:160 AGE_KINDS holds "budget_all"
 -> aged() :162-167 after CARD_OLD_DAYS = 14 days (core.py:1799; the cell is absent on his Sheet, so the default rules). An aged card is
 hidden from his list and dashboard (notify.py:147, :158; dash.py:420, :461; in a pause too) and closed LAPSED at the first unpaused tick
 (notify.py:834, :860, tick :1013). allin.card() never sends a second (allin.py:215: BUDGET_ALL_CARD_AT is set). notify.py:66 says the
 opposite (WAITS: no clock). Sheet: BUDGET_ALL_CARD_AT = 2026-12-20T15:39:21Z, the card row is OPEN, no expiry -> gone 3 Jan 15:39 UTC.
 COST: January stays at Rs 9,260 (his MONTH_CAP_OVERRIDES cell) and no later month gets Rs 20,000; governor.py:961-964 goes on telling
 him "Your Rs 20,000 for the month is not set yet" with no button anywhere. CHECKED (chain), Sheet date relayed.
 Mend: take "budget_all" out of AGE_KINDS (one word); test: a 15-day-old open card is listed and its tap writes the cells.
B2. ON 1 JANUARY HE CAN BE TOLD LONG VIDEOS "ARE MADE THIS MONTH" WHILE NO LONG VIDEO CAN START. makeup.turn :372 takes
 long_left_over(December) (:355-360) = the Saturdays from 14 Dec that passed with no row (long_missed :264-277; LONG_OWED_FROM default
 core.py:1938; 19 and 26 Dec passed in the pause = 2). If January's money holds them (:378 fits) it writes MAKEUP_CARRY ...:2 (:382) and
 sends (:398) "Last month made 2 long videos fewer than its count. This month's money holds them, so they are made this month ... Nothing
 to do." But publicdoor.py:338 JUDGED_KINDS = ("short",) and manage.py:727 returns before any slot: none is made. Nothing in makeup.py
 asks _long_shut (grep: governor only). Each later month carries them again plus its own missed Saturdays (:360), so the line can repeat
 and the count grows (2, 6, 10 ...) until a long judge exists; then can_start_episode (governor.py:1201) allows max + carry in one month
 (the money door still asks). COST: a false "done by itself" line to him; no rupee. CHECKED chain; whether :378 fits on Rs 9,260 INFERRED
 (not computed: with it false nothing is sent and nothing carried). Mend: in turn(), while governor._long_shut(), carry 0 long videos and
 say nothing (or say "long videos wait for their judge", once).
B3. THE PUBLIC DOOR COUNTS A HIT'S FOLLOW-UPS AGAINST THE PLANNED COUNT. publicdoor.py:200-220 _shorts_public counts every Short id public
 in the month (it skips only samples and last month's; no BRK/PSH test); :245 compares with makeup.month_count (makeup.py:204-211), which
 is the cadence count alone (makeup.py:30-32 and shorts2.py:163 leave follow-ups out). In a month with a hit AND the plan made in full,
 the last planned Shorts (as many as follow-ups went public, up to 7) are made, paid, pass the judge and are refused at release.py:655-666
 ("the month's shorts are all out") -> _refuse -> kept (release.py:880-893); a kept Short is not counted as made (makeup.py:49), so the
 cadence buys another, which is refused too, until the breaker (3 in a row, 72 h). WHEN: January with the Rs 20,000 tap and one hit
 (push is ON on his Sheet). COST: up to 7 Shorts (about Rs 280 each by the code's estimate) plus the stop. CHECKED both counts; that the
 month reaches its full count on his money INFERRED. Mend: _shorts_public skips shorts2._followup ids (or `most` adds them); the hit-join
 build (plan + winner's part above the plan) needs the same line, else it meets this door.

## C. BEFORE 10 JANUARY
C1. SHORTS NOT MADE ARE CARRIED FOR EVER AND NEVER WRITTEN OFF. makeup.turn :372, :381-382 carries ALL of last month's left-over
 (short_left_over :192-196 = count + its own carry - made); with the moving opening on (governor.py:865) no card asks, he gets the line
 :389 each month. _carry_m :198-202 adds it to the month's count; short_terms :89-93 then reads the month as behind and makes Shorts at
 the owed pace (one or more a day, owed_gap :105-112) from the 1st until the money door shuts, then silence to the month's end.
 December owes 18 (push on), Resume is 26 Dec: most of 18 go into January (23 + carry), and what Rs 9,260 does not pay goes into February
 (12 + carry, on February's lower money) and so on. COST: no rupee lost; each month's Shorts bunch into its first part, and the line
 "carried to <next month>" (governor.py:955-957) repeats for ever about Shorts that will never be paid. CHECKED chain; the pace numbers
 INFERRED (not run). Mend: at the turn carry at most what the new month's money pays beside its own count; write the rest off in one line.

## WALKED AND FOUND SOUND (by reading; one line a step)
- Tick order manage.py:415-657: pause branch does no paid start except the known held build; Resume -> resume_held -> Shorts dispatch.
- Shorts cadence, first three one a day, 50-minute gap, breaker 3 -> 72 h, HELD_WAIT_H 24 (shorts2.py:156-210, :314-349): sound.
- Topic pick and spent premises (shorts2.py:463-504): sound apart from A2.
- Code gates before paid looks (_film_pace runs filmjudge GATES 40-41 first): sound.
- Judge job (judgejob.py whole): tries, STARTS 8, void stills answer keeps a film out of the judge: sound; the known "try written at end" stands.
- Public door (publicdoor.py whole): pass/fail/void, sweep, NO_VERDICT wait, _lose after 14 days: sound apart from B3 and the known list.
- His card and silence: eye card, 24 h silence -> approve -> _release -> _door; a judge fail closes his card (_not_passed): sound.
- Remake button = a NEW Short (specials._answer): its words say so: sound.
- Release rule and settle (release.py:605-666, :844-948): sound apart from the known double upload (A1).
- breakout.py whole: marks, analytics wait, winner rules: sound apart from the known 44% gate.
- Follow-up order, watch, lapse (ladder.py:404-496); push order_due, panel, daily, stop (push.py whole): sound apart from the known
  "paid as extras". On his Sheet he changed the month caps after Start, so the push's end on 31 Jan puts nothing back (push.py:311-315): right.
- January's count 23/27 (push.py:121-168): decided once, told once, falls back to 23 on any failure: sound.
- Month's turn, rollover, close (governor.py:41-210; makeup.py:363-401): order sound; B2 and C1 are its words and its carry.
- Owed money card (makeup.py:124-181): one figure, only in its month, only from the dashboard: sound.
- Long-video slot (manage.py:693-766) and ladder gate (ladder.py:290-322): shut by the known missing long judge before anything is paid.
- allin.py whole: the tap writes the cells; sound apart from B1.

## NOT SETTLED (not followed to the end: no finding)
- Whether a kept Short of B3 is ever posted in a later month by itself (release.py rule read; the next-month path not followed).
- Whether SPECIALS_ON FALSE (core.py:897) touches any Shorts path (default list read only).
- HD gate (hdgate.py): HD_GATE_ON ships FALSE (core.py:1816); his Sheet cell and the module not read.
- February's cap: his MONTH_CAP_OVERRIDES names December and January only; what February gets was left to the known list (STALE A/B).

## NOT READ
- voice (ElevenLabs), clip buying, the edit and captions, the script writer and jury (contract.run), premise bench refill, topicgate.
- publish.py (the YouTube upload itself), hdgate.py, lifetime, digests and dash.py beyond the lines cited, costguard.py, machine_time.room,
  governor split / extras_allowed / production_room beyond the lines cited, org/ (memos, runner, salvo), packaging, the workflows' YAML
  beyond what earlier notes cite, every test, proving/.
- No film was watched and no audio heard; no real service was called; his Sheet only through the helper, the cells named above.
