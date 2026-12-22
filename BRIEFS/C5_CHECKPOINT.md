# C5: THE FAIR TEST, THE HIT, THE DAILY FOLLOWING (design, 22 Dec 2026; code read at main b0a4b98c; M1 = pull request 47, B3 = 48, slate = Job 57)
Scope: ALGORITHM_GAPS build 6, follow-ups after 20,000, daily following. The brief's first numbers (200 / 1,200 / 20,000 at Shorts 5 / 10 / 20-30) were killed by evidence (BEAT_SHEET C). Builds 1 and 4 are Job 56's.
Marks: CHECKED = file:line read; RUN = my prototype in a scratch copy (main + M1 + slate), offline; MEASURED; SOURCE; INFERRED; NOT CHECKED.

## 1. THE ANSWER
1. FAIR TEST: two kinds of FIRST PICTURE take turns, Short by Short: `sight` (the impossible thing alone) and `man` (the same thing, the man in it). The one more viewers stay for is kept; the other still gets every fifth Short, so a wrong pick turns back by itself.
2. THE HIT: at 20,000 public views (and 3x our usual, once that is more) five follow-ups are ordered at the next tick: same format, new subjects the judges had already passed, first within 24 hours, one a day.
3. The month's planned Shorts COUNT towards the five. Extra money fills only a day on which no Short was made, as far as the winner money goes (about two Shorts, not five).
4. DAILY FOLLOWING: a Short of 1,500+ is counted every day until a day adds under 1%. Rs 0. It also finds a hit that comes late.
5. THE TRAP: no proof is voided. The three version hashes were computed on main and on main + M1 + B3, and again with this test's words in: identical (RUN). Limit: see section 5, first row.
6. Honest limit: a verdict needs 20 to 24 Shorts, then about 6 days for YouTube's numbers. None comes before 10 January.

## 2. WHAT EXISTS (CHECKED unless marked)
- Form D has ONE opening: `hooks: ("you_pov",)` formats.py:345; SHORT_OPENING_OF names only A and B (:371). There is no second kind on main today.
- B3 gives D five kinds of first WORDS, drawn by lot by `brain.choose` (brain.py:151). That owner exists, so the test does not touch words. The first PICTURE has no owner (brain.FAMILIES:14).
- What was really drawn: `looks.shows_figure` (looks.py:99): no figure only if the scene says `"figure": false` AND its words name no person.
- M1's tab Lifetime has each day's views and engaged views, and `covered` = the days YouTube has processed. Ripe = covered 3 or more. "Stayed" = engaged views / views, never raw views.
- `breakout.monitor` (:169) judges only at 24 and 48 hours, then waits for Analytics up to 72 h (:136-167): too late for "first within 24 hours".
- `ladder.order_followup` (:404) orders ONE, due in 48 h. `pick_topic` (shorts2.py:432) hands the writer the WINNER'S premise and lets it invent the new subject (:759): that subject is never judged.
- The bench holds judged subjects before any hit: target 12, refill under 6 (premise.py:318). A refused order steps aside 6 h and never blocks a planned Short (shorts2.py:2039-2041).
- Overlaps, one owner each: words = brain; first picture = fairtest; hit = breakout.monitor; daily Short on a winner in the push = push.py:88 (an open order goes first, shorts2.run). `strategy.judge_arms` says nothing with one form. K3 (RULINGS) must use this same single test slot.

## 3. THE CHANGE (prototype written; 103 lines in, 19 out in seven files, one new file of 56, tests 92)
PULL REQUEST A, THE HIT AND THE DAILY COUNT (after M1 and P2; about 80 lines)
- lifetime.py +11: `climbing(row)` = a Short, newest count >= 1,500, growth since the count before >= 1% a day. `tick` uses every day instead of MARKS while climbing.
- breakout.py +20: `hits(views, now)`, called at the top of `monitor`, before `if not vids`:
    for each posted Short: v = this tick's count, or Lifetime's while climbing
        if v >= max(20000, 3 x median at 48 h): order_followup(n=5, within=24)      # no Analytics gate: 20,000 public views are the proof
- ladder.py +23: `order_followup(n, within)`; a hit raises an order of one to five; his Stop stands. `settle(now)`, first line of `watch`: left = 5 - Shorts of the winner's format made since; the clock restarts with each; done at 0.
- shorts2.py +24: `_new_subject` = the bench's best unused premise through `topicgate.sieve`, the winner's family first inside the top five; empty bench = today's road. `_followups_say_wait` = no extra on a day that has a Short; two held in a row since the order = given up. A follow-up keeps the winner's format while that format has a share.
- manage.py: the monitor block moves above the Shorts dispatch (:556 above :528): one tick saved.
- He is told once, on the card that exists: "5 follow-up Shorts, each on a new subject, are being made, one a day as far as the month carries them, the first within 24 hours."
- Still to write: bench READY < left -> PREMISE_REFILL_OWED "TRUE" (about 3 lines).
PULL REQUEST B, THE FAIR TEST (after B3, Job 56 and Job 57; about 80 lines)
- fairtest.py (new, 56, keeps no state): `turn()` = the kind the newest made Short did NOT have, read from the script, so a held Short loses no turn.
    `better()`: >= 10 Shorts AND >= 300 counted views a side, gap >= 10 points; a Short counts at most 50 views, so a hit weighs as one Short
- formats.py +18: `FIRSTS` (the two texts), `first_of(sc)`, `;first=` in the Specials cell `turns` (no new column), one line in `_turn_brief`, advice in `variety_issues` (never a hold).
- core.py +1: cell FAIR_TEST_ON (TRUE). manage.py +3: `tell()` beside `cold_tell` (:1009): one line, once, when a kind is kept.
- Still to write (about 4 lines): a slate Short is asked for no kind (its first picture is fixed), and its row says `figure` true or false; its film still counts as what it is.

## 4. TESTS
- RUN: 18 of 18 new tests green on main + M1 + slate; 16 red on the same copy without the change (the follow-up ones by behaviour, the fair-test ones because the module is not there); 2 describe today (section 6, question 4).
- Cases: turns follow what was drawn; 9 a side = too early; unripe days not read; a 90,000-view Short does not decide; 9 points = nothing; every fifth; 20,000 at hour 9 = five, 19,999 = none; a late hit; planned Short counts, other format and kept one do not; no alarm while Shorts are made; 1,499 / 1,500; 0.98% / 1.02% a day.
- Existing tests that change BY DESIGN: test_v12_ladder.py:231 (pins "under 24 hours nothing is judged" with a Short at 99,999); four of test_b3_variety.py (pin the exact `turns` text and an empty advice list): FAIR_TEST_ON FALSE in conftest for older tests, one text updated.
- NOT RUN: every test that renders a film, test_v11_shorts, test_review1_s, the whole suite. The builder runs them.
- FOR M1's MERGE: test_lifetime.py `test_his_dashboard_says_each_videos_verdict_in_plain_words` is RED on main + M1 + slate WITHOUT my change. On M1's branch alone: NOT CHECKED. Look before the merge.

## 5. WHAT IT COULD BREAK, AND WHAT HOLDS IT
| Risk | Held by |
|---|---|
| The stills proof never looked at a film without a figure in its run (its one such film is in SCORED, left out: SCORED_LOOKED False) | version unchanged; the rule fails only a figure drawn differently; D already asks figure-free scenes later in the film. Whether our plants hold such a picture: NOT CHECKED |
| A wrong pick | simulation, 400 runs a cell, my assumptions (44% stay): the worse one kept in at most 0.5%; two EQUAL kinds: a needless pick in 0-1%, up to 16% if films differ wildly at 30 views (costs nothing) |
| The test finds nothing | a true gap of 15 points is found in 97-100%, 10 points in 71-83%, 5 points in 0-33%. "No clear difference" is a normal end: the turns simply go on |
| Five follow-ups promise more than the money | planned Shorts count; the card says "as far as the month carries them" |
| P2 also edits push.py and is not on GitHub: its text NOT CHECKED | A is built after it; its builder is told "new subject" |
| Job 56 | M1 says "Pushed on day 1" from 100 views while Job 56's step says "not fully tested" under 900: the step's word goes first. Between 1,500 and 19,999 the old bars stay (60% stay, 70% watched); ours is 44% (61 of 140), so almost nothing there will be followed up |
Undo: FAIR_TEST_ON FALSE = the writer is free, as before. A hit's order: his Stop on the card.

## 6. COST
Running: Rs 0 (counts: 1 unit per 50 videos). Extra Shorts only from the winner money; a published Short is Rs 478-553 (SOURCE B1_REMAKE), the breakout fund at most Rs 1,000 a month. In January the plan already makes about one a day, so extras are few (INFERRED).
Building: one Opus builder, A then B, one Checks run each.

## 7. OPEN FOR FABLE
1. THE PAIR. A figure on frame one alone was noise in the twins (3-1; top ten 4, ranks 21-30 3). Is `sight` against `man` worth 20 Shorts? PICK: yes, it is the only free slot that breaks no proof; if you want a stronger pair, `sight` with the count running from frame 0.0, which needs about 12 lines at shortab.py:805 (labels wait 2.8 s today).
2. A hit skips the Analytics gate at 20,000. PICK: yes.
3. The month's planned Shorts count towards the five. PICK: yes; the other road needs about Rs 1,500 more in a hit's month.
4. BUILD 7, form D does not work. A second FORM may not go public: `judge_ready` wants a row JUDGE-<form> (publicdoor.py:328), only D is calibrated (RUN: D true, A false). Worse: with a share of 20 for A the pick stays on A until one is made (RUN), and the run ends at shorts2.py:2034 before any row, so NO Short at all is made. PICK: at the 10th public Short with a 48-hour median under 100, one line to him, and the test slot moves to a second STORY ORDER inside form D (same look, same judge); a true second form only after its own judge run (planned Rs 470-563, stop 600).
5. REMAKE of a strong idea with another first frame (n = 1: 73,428 then 1,755,729; three things changed at once). PICK: once an idea, within 7 days, inside the month's count, only an idea with a hit elsewhere, the OTHER kind of first picture, left out of the test. Today `_spent_premises` (shorts2.py:332) and the likeness gate (0.4 of the last ten) block it.
