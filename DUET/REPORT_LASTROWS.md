# REPORT_LASTROWS (23 Dec 2026), branch desk/lastrows-23dec, cut from desk/onlywords-23dec 801aa0d1
C = CHECKED (test seen red, then green, offline), M = MEASURED, I = INFERRED, N = NOT CHECKED. No paid call, no workflow started, no PR. Nothing ran on the live Sheet, YouTube, Meta or a model.
Proof versions, before = after: filmjudge 6c6385c10ac3, stillsproof 08c469298573, topicgate fd6dc0647683.
ALL TEN ORDERS OF OPEN_ROWS_3 ARE BUILT, and row 12 of TINY_NUMBERS (its code is not on desk/g4online-23dec). (cell = its default; Rs = what it spends)

## THE ORDERS
1 A DEAD SHORT IS CLOSED, C: shorts2.py:99 `close_dead` <- manage.py:426 (every tick). The run's id stands in the new column Specials.run; GitHub is asked whether it is over. A live run is never touched; no run id = only after 24 hours. Topic free, one line in the weekly mail (digests.py:172), no card. Rs 0.
2 SENT ONLY ONCE: desk/onepost-23dec is joined (7ac4012c); its 32 tests are green here.
3 A LONG VIDEO AND THE UNPROVEN JUDGE, C: the door was shut already (filmjudge.film_verdict gives a long film no pass); tests/test_lr3_long_door.py now holds it. HIS APPROVE AS THE PASS is on desk/long-22dec (publicdoor.his_pass), NOT here: until that branch is joined even his Approve answers "held".
4a FLASHING, C: showfx.py:204 judges the AREA, no longer the mean of the frame; shorts2.py:2415 `_calm` <- :3010 cuts a flashing Short again, Rs 0; qc.py:232 for the other films. M: 42 offline films, 0 false alarms; the storm with lightning is a test. seizurecheck is on no package index and outside my GitHub scope: our own check stands in. N: real films.
4b A REAL BRAND OR FACE, C: one question more in the look at each picture that is paid already (shorts2.py:1835). A record on the Short's row, it holds nothing. No proof version moved.
4c A DAY OF DISASTER, C: newsday.py, read <- manage.py:429, asked by the one door of every upload release.py:819. NEWS_WAIT_H 72. It waits, not lost. M: read once on the real feed: 0 events.
5 THE STUDIO CARD, C: caretaker.py:275 <- manage.py:1080. At most one a week, only when due, never the same twice. N: the clicks to the Restrictions column (no help page names them).
6 TWO FOR A HIT, C: shorts2.py:422 `second_today` <- cadence :419, due :477, run :2869. HIT_SHORTS_A_DAY 1 = as today. The four marks: brain.py:299 <- digests.py:172, SHORT_AIMS 60,70,1; they hold nothing. YouTube gives no count of "watched to the end" and none of replays; the average share watched stands in.
7 FREED RUPEES, C: freed.py <- governor.py:426 and :919, makeup.py:138, shorthook.py:67, digests.py:172. FREED_WORK_ON TRUE, but 0 until the free machine is proven. M (January, 23 Shorts): Rs 50 freed = 3 tries at each first line; Rs 1,500 = 2 Shorts more and Rs 383 kept; Rs 3,000 = 5; Rs 6,000 = 8. Never above the month's cap.
8 OLD FINISHED SHORTS, C: release.py:1123 closes one past the window, with one line to him, and its place is made up (makeup.py:37). One finished before a Resume: ONE card, silence = it stays back (release.py:814, specials.py:530, :576). OLD_SHORTS_ASK TRUE. Rs 0.
9a SECRETS, C: tools/logscan.py <- .github/workflows/logscan.yml, on the 2nd of each month. It prints file, line and the pattern's NAME, never the match; a find = one card (caretaker.py:257 <- cli.py:284). His name is looked for only if you save the secret LOGSCAN_WORDS. Its own job: a month's runs (about 1,660) do not fit the daily one. M: 36 real runs, 23,736 lines: 0 finds, 0 false alarms. N: the scheduled job itself has never run.
9b HOLES, C: the step in checks.yml, zizmor 1.33.1, offline, severity high. M: 125 findings at the first run, all read. Mended: claude-build.yml and preview.yml gave a right to a whole file that one job needs. The rest is GitHub's own steps pinned by version, allowed in zizmor.yml with the reason. A planted bad workflow is caught. No fetch = a warning, no hold.
9c, C: sample.yml keeps files 14 days. Effect: a sample run older than that is counted by its Cost_Log rows, or refused if it has none.
10a GITHUB'S PRICE, C: machine_time.py:99 `read_price` <- :412, once a month from GitHub's own page. M: read once for real: 0.002 and 0.006 dollars a minute, what we hold. 10b THE FIRST BUILD, C: org/duties.py closes the duty by itself when that change has stood 7 days and main's newest jobs are green. Neither asks him any more.

ROW 12 OF TINY_NUMBERS, C: playbook.py:246 `judge_shorts`. A bet neither clearly better nor clearly worse stays on trial, 90 days at most. SHORT_TRIAL_UNSETTLED_ON TRUE. Effect: the next bet waits longer for the one slot.

## OTHER DATED DUTIES A PROGRAM COULD DO (I read all)
- "Re-read Google's price page and set both Flash text prices", due 1 January, his card from 25 December. THIS ONE COSTS: from 1 January the real price doubles (0.75 / 3.75 to 1.50 / 7.50 dollars). models.py changes over by date, but the ESTIMATES still read the old cells (costguard.py:128, shorts2.py:1849, :1852, :1967, :2153, stillsproof.py:177) and would show half the truth until he does it. A program can set both cells that day. Not ordered, not built.
- "Read how long the first weekly run took": the pipeline knows it.
- Only he can do: GitHub's two-factor sign-in, and the keys and plans that must be renewed.

## CHECKS
Free rehearsal: green (exit 0) at 712a1732, the last code but one card's name (296ae539).
Whole suite, M, all 621 files, each on its own: 617 files green (8,380 tests pass in all), 4 with one red test each, not mine (below). 545 files ran at 64689d1c, the 76 that touch these orders at 758c70ae; every file with a red of mine ran again after its mend.
Found by the older tests in my own work, and mended: release.settle broke as soon as a Short waited for YouTube (a name used twice, order 8); the name `run` made the hourly job look like one that makes films (order 1); zizmor.yml was missing in the package list. The log card's name had 33 characters, WhatsApp takes 24 (order 9a). In tests only: the book's count (row R3), three address-like strings in test_lr9_logscan.py.
Row 20's drawn moment (list 1) needed the house font, which GitHub's Checks fetch only after the tests: it falls back like the rest now (inserts.py `_letters`), on desk/onlywords-23dec too.
test_lr6_two, test_lr8_old and test_onepost asked for more than the proofs' serial runner gives (test_v12_floor.py): rewritten, nothing weaker.
Pins moved by design: 28 workflow files (test_safety, test_pr10_machine_time), logscan.yml holds no merge token (test_v11_audit), test_short_fixes, test_job_imports, test_finish_7dec_b, test_m0_workflow (14 days).
Red, not mine: one test each of test_onepr_g.py, test_job3_short_formats.py (now and then), test_v12_hdgate.py `test_his_window_card`, all red before me too, and test_integration.py (this machine's folder name).

## FOR THE JOINER
- On feltk's tree the line `- FM.freed_inr()` in governor.production_room_inr must go where `- FR.held_inr()` stands, or the freed money is taken off twice.
- g4online reads prices every 45 days (its price book) and allows no unwatched host: keep one reader of docs.github.com.
- drift.py's book has the new row R3 (docs.github.com).
- tests/test_onepost.py: `BOTH` is written out nine times here; on desk/onepost-23dec itself test_v12_floor.py is red for that name: take this copy.
