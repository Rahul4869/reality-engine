# LEARN DESIGN - how the pipeline learns for its Shorts by itself (designer, Fable, 22 Dec 2026, 11:10 UTC; read-only, builds nothing)
Code = commit be5691f4, read with git show. Labels: CHECKED = line read by me and its value followed | SOURCE = a note or report of ours, not re-run |
MEASURED = a count in ALGORITHM_GAPS_22DEC.md, not re-counted | INFERRED = my arithmetic or reasoning, not run. NOT CHECKED: his live Sheet (every cell value below is the code's default), any film, any real answer
of YouTube, YouTube's policy pages, the tests (none run by me), items 671-769 in his own words.
## 0. THE SHORT ANSWER
- With 23 Shorts a month our own numbers can prove only LARGE effects: one verdict a month at best, none before 31 January (INFERRED, section 1). So what the niche shows strongly goes on EVERY Short without a test
  (done by C4, the slate, B3+: C5_RULING Q1), and the one trial slot is for questions where neither side is believed worse. No new machine: four existing ones are opened to Shorts and one that learns wrongly is
  mended.
- Before 31 January the views can gain from three parts only: A (form D is not tested by YouTube: what then), B (the opening learner stops throwing good openings away on noise), C (viewers' own what-ifs as subjects
  once a Short passes 1,500). D, E, F give NOTHING before then; they are what keeps the learning going for years with nobody at the code. No part promises views: the film itself (motion, first second, voice) stays
  the lever.
- New money a month: Rs 0. Learning that already spends: the Observatory, at most Rs 150 a month (OBS_CAP_INR, core.py:1866, CHECKED default).
## 1. WHAT OUR OWN SHORTS CAN AND CANNOT TELL (decision 1)
VIEWS. The spread of ln(views) inside a channel is 1.52, and 1.21 when two versions alternate upload by upload (MEASURED, 40 channels). Smallest gap seen 4 times in 5 = exp(2.8 x spread x sqrt(2 / Shorts a side))
(INFERRED; it gives back ALGORITHM_GAPS' own "3x needs 30 a side, 19 alternated"):
10 Shorts (5 a side) = 8.5 times alternated, 15 times not | 25 (12 a side) = 4.0 and 5.7 times | 60 (30 a side) = 2.4 and 3.0 times.
A gain of 1.3 times (the size of the title finding) needs about 330 Shorts a side = 29 months; 1.2 times needs 690 a side. NEVER learnable by views.
THE SHARE WHO STAY (engaged views / views). One Short at 30 views is known to 9 points either way, at 1,000 views to 1.6; Shorts also differ among themselves (I assume 8 points: NOT MEASURED, we have 5 Shorts).
Smallest gap seen 4 times in 5 (INFERRED): 10 Shorts = 21 points; 25 = 14; 60 = 9 (6 once Shorts get 1,000 views). Our usual is 44% (61 of 140, MEASURED, tiny). So a trial of 10 a side honestly answers only "is it
10+ points better".
REACHING 900 AT 48 HOURS. 0 of 10 says the true rate is under 26% (0.74^10 = 5%); a channel YouTube tests reaches 900 about every second time (41-47% stop at 900-1,499, more pass; MEASURED), so 0 of 10 is 1 chance
in 1,000 for such a channel. The one number that is sharp at 10 Shorts.
NEVER from our own numbers: title words, posting hour, hashtags, a few seconds of length, any gain under about 2 times in views or 10 points in stay share, anything from ONE Short (MEASURED rule 4), and whether a
higher stay share brings pushes (T1: 20-40 Shorts; an answer, not a lever).
THE SIGNAL PER SHORT, in this order:
1. Step at 48 hours by PUBLIC views: under 900 / 900-1,499 / 1,500+ (lifetime.py:16, :79-92, CHECKED). Says whether YouTube tested it at all.
2. Stay share = engagedViews / views of its first 3 processed days (brain.py:245-287, tab Analytics first_json, CHECKED). The API gives it, 48-72 hours late. Counted only from 30 views. The nearest thing to "viewed
   against swiped" the API has; that it moves with it is INFERRED, never said as fact.
3. Drop in the first 3 seconds = the curve point at 3 s / length. Only on branch desk/curve-22dec (one request at day 4 and 10; SOURCE its report), not on be5691f4; YouTube leaves small Shorts out and no real answer
   was seen. A reading for Shorts of step 2 or 3; no judge until it is seen to arrive.
4. NOT GIVEN by the API: "shown in feed" and "viewed against swiped away" (lifetime.py:43-44, CHECKED as the code's own reading of YouTube's pages). Not used, never asked of him. Average share watched: loops lift
   it; a note, no judge.
## 2. THE PARTS, in order of gain for the views before 31 January
### PART A - FORM D IS NOT TESTED: WHO DECIDES, BY WHICH NUMBER, WHAT NEXT (decision 6) - before 31 Jan: the only change of course there is
Today: the 3 newest under 900 = cold start changes the opening, pace or subject (coldstart.py:17-44, COLD_VIEWS_48H 900 core.py:1892, CHECKED). Nothing looks further: the format judge is silent with one form (SOURCE
ALGORITHM_GAPS build 7). C5_RULING Q4 gave the number and left "what next" to a session on 8-10 January. After 10 January there is no session, so:
- THE NUMBER (code decides, not him): of the 10 newest public Shorts of the running form that have a step, NONE is step 2 or 3. Read again at every Short. Shorts public before his Resume never count (December's
  counting fault, SOURCE).
- WHAT NEXT: a second form named in the new cell FORM_ALT (default blank) whose judge is proven (publicdoor.judge_ready, publicdoor.py:349, CHECKED that it exists) gets every second Short. After 10 of each: the form
  with more Shorts at step 2+ keeps 4 of 5, the other every fifth; a tie goes to the higher mean stay share, then to D. The same count runs on each form's newest 10, so the choice can turn back.
- NO PROVEN SECOND FORM: D and cold start go on and he gets ONE line per ten ("10 Shorts in a row were not tested by YouTube. No second form is proven, so form D goes on with a changed opening each time. Nothing to
  do."). The pipeline cannot invent a form or a look. A second form needs a design and a judge run of Rs 470-563 (SOURCE C5_RULING): the desk's job before 10 January, or K1's self-started proof afterwards if K1 is
  built (NOT CHECKED).
- Change: coldstart.py, new form_fail(st) and form_turn(st) beside cold_start (:17); called in shorts2.run before the opening is chosen (:2398); never for a slate row (topic slate_id, :2398) or a follow-up order
  (brk). Cells: FORM_FAIL_N 10 (0 = off), FORM_ALT "". Rs 0 (the same Shorts).
- Test red today (no such function): 10 Shorts at 400 views -> fail; 9 at 400 and one at 950 -> none; FORM_ALT judged -> D, X, D, X; blank -> all D and exactly one line; a follow-up keeps its winner's form.
- Could break: a hit's follow-ups (held: never turned); a form with no judge making no Short at all (held by the guard _judged_form of desk/hit-22dec, which is not on be5691f4: merge that first); the line sent twice
  (key = the tenth Short's id).
### PART B - THE OPENING LEARNER STOPS RETIRING ON NOISE (decisions 1, 5) - before 31 Jan: small, real from about the 15th Short
What learns from Shorts today is brain.update_library (brain.py:91-132; daily, manage.py:1129 -> brain.py:328, CHECKED): each kind of opening is scored by pooled engaged views against the channel, and hook_for draws
among those not retired (shorts2.py:636-651, brain.py:162-164, CHECKED). Three faults:
1. RETIRED at "chance to beat the channel 0.3 or less" with 5 Shorts and NO floor of views (brain.py:115; BRAIN_RETIRE_P 0.3, core.py:1102). 0.3 is half a standard error: five Shorts of 30 views at 40% against a
   usual of 44% are retired (INFERRED: chance 0.21 by my arithmetic, not run).
2. Retired is for good: a retired kind is never drawn (brain.py:164), so it gets no new numbers; only proven rules expire (brain.py:119-120).
3. Views are pooled raw (brain.py:95, :107): one Short with 20,000 views decides its kind alone, either way.
- Change: brain.py:115 retired also needs n >= BRAIN_MIN_TRIALS (2,000 views, as "proven" at :113); BRAIN_RETIRE_P 0.3 -> 0.05, moved once in his cell where it still holds 0.3 (as JOB56_FLIPS_DONE does,
  core.py:1844); each Short counts at most BRAIN_VIEWS_CAP 300 views, scaled (:95, :107, and _subs_lift :141, :147); a retired row older than BRAIN_RULE_DAYS returns to "testing" (:120). Rs 0.
- Test red today: 5 fake Shorts of 30 views at 40%, channel at 44% -> not "retired"; one Short of 20,000 views moves its kind no more than 300 would; a row retired 61 days ago is "testing". The title form
  (_title_lead, shorts2.py:655-662) reads the same rows and is mended with it.
- Could break: tests that pin a retirement at small counts (grep "retired" and BRAIN_RETIRE_P in tests/ first); enforce.py:26-39 reads the retired set (fewer rows there, nothing else). Old retired rows in his Sheet:
  NOT CHECKED; the 60-day rule frees them.
### PART C - VIEWERS' COMMENTS ON SHORTS (decision 4) - before 31 Jan: nothing until a Short passes 1,500 views; then subjects for its follow-ups
Good for: the next subjects in the viewers' own words, at the moment five follow-ups are owed. A Short at 30 views has no comments; one at 20,000 has tens (INFERRED). FAULTS: NOT built. A wrong fact is the fact
check's work before the Short is public, and no step of a Short's road was found reading tab Lessons (not searched in full): a counter nobody acts on would be machinery.
- Today: viewers.collect loops over tab Episodes only (viewers.py:23, CHECKED), weekly (manage.py:1157, the Sunday block). The daily miner takes its candidates from Comment_Queue (insights.py:108-120), which only
  long videos with a show plan fill (manage.py:1093-1100, CHECKED). Shorts: nowhere.
- Change: viewers.py:23 also takes the 8 newest public Shorts (tab Specials, kind short, a yt_id, at most 21 days old); a comment whose author is our own channel is skipped (SHORT_OWN_COMMENT_ON posts one,
  core.py:1914). For Shorts of step 3 the call also runs daily beside the miner (manage.py:1110). insights.mine_candidates (:114) also takes unused Viewer_Questions rows and marks them used. Then the existing road:
  one classifier call a day (insights.py:141), both judges, the topic gate, the bench. Cell: VIEWER_QUESTIONS_ON (TRUE, core.py:1166); no new cell.
- Rs: YouTube quota 1 unit a Short read; the classifier call exists and is capped (COMMENT_MINING_DAILY_CAP); its price NOT MEASURED, small.
- Test red today: a public Short with the comment "What if the Moon had rings like Saturn?" -> one Viewer_Questions row (red: Episodes only) -> one bench candidate src=comment; our own comment -> none; a comment
  with a link or an order in it -> none (filters insights.py:117-119, :149).
- Could break: a viewer's text reaching a model as an order (held: data in the classifier's prompt, filtered before and after, CHECKED :138-149).
### PART D - A NICHE PATTERN BECOMES A TRIAL IN THE NEXT SHORTS (decision 2) - before 31 Jan: NONE; first verdict about 30-35 days after Resume (INFERRED)
The fair test of C5_RULING Q1 and the rule road of K3, built as ONE thing on the rulebook that exists (playbook.py), not as a new module.
- ONE trial at a time. Shorts alternate ON, OFF, ON, OFF (no coin: alternating cuts the spread from 1.52 to 1.21, MEASURED): 1 Short in 2 carries the change, from the sixth Short on. Never a slate row, a follow-up
  of a hit, or a Short of part A's second form.
- What may take the slot: (1) a line of the desk's list SHORT_TRIALS (data.py, new, may be empty); (2) a pattern the Observatory counted (part F). NEVER the weekly web research's rules (playbook.research,
  playbook.py:162-176): unranked advice does not earn a month of Shorts.
- Judged against its neighbours: each Short's stay share (signal 2), 30+ views or it does not count. At 10 ON and 10 OFF: mean ON - mean OFF >= 0.10 -> KEPT ("active"); anything else -> DROPPED with the words "not
  shown at our size", never "does not work". With the verdict, as a note only: how many of each side reached 900 at 48 hours. A wrong keep by luck: about 1 in 30 (INFERRED, on the assumed 8 points).
- A kept rule reaches every Short (at most 2: SHORT_PLAYBOOK_RULES, core.py:1902; the two with the largest measured gap). It LOSES ITS PLACE two ways: a larger gap pushes it out; and when no new candidate waits, the
  oldest kept rule (60+ days) goes back on trial and must win again or is retired.
- From February at 12 Shorts a month a verdict takes about 7 weeks: seven a year. That is the honest speed of this loop.
- Change, file by file:
  1. core.py:74 tab Playbook gets columns `for` and `gap`; core.py:127 tab Specials gets column `trial` ("PBxxxxxx:on" / ":off", later ":read").
  2. playbook.py:143-145: a queued row with for = short takes the ONE Short slot; other rows keep MAX_TRIALS 3 and never take it. New short_arm(hist): the running Short trial and the arm opposite to the last Short
     that carried it.
  3. shorts2.run beside :2399: rec["trial"] set once (the same on every retry of that id); :916 passes it on; _rules_and_brief (:828-840) gives only rules with for = short and status active, plus the trial rule when
     the arm is ON. The long videos' seed rules (data.py:138 on) leave the Short's prompt: none was ever judged on a Short, though the prompt calls them "kept by the weekly sourced research" (shorts2.py:839).
  4. brain.py:317-319 (ingest_shorts): when a Short's reading is first complete and has 30+ views, playbook.credit (:109-120) gets engaged / views of first_json for its arm; the Specials cell gets ":read", so it is
     credited once.
  5. playbook.judge (:128-140): rows with for = short decide at SHORT_TRIAL_PLAYS (10) a side on SHORT_TRIAL_MARGIN (0.10). They are not closed "unanswered" at ARM_MAX_DAYS 42 (core.py:1094; org/learning.py:360): at
     12 a month 20 Shorts take 50 days. Closed after 90 days instead.
  6. org/strategy.py:934: a pattern "for short" is FILED, not parked, while SHORT_TRIAL_ON is TRUE; :989 says "the next Shorts"; org/execute.py:428-430 copies value.for into the row and counts the Short slot apart.
- Cells: SHORT_TRIAL_ON TRUE (an empty queue runs nothing), SHORT_TRIAL_PLAYS 10, SHORT_TRIAL_MARGIN 0.10. Rs 0: the same Shorts.
- Tests red today: 20 fake Shorts alternate and only the ON prompt holds the rule; 9 and 9 -> no verdict; 10 at 0.58 against 10 at 0.44 -> active; 0.50 against 0.44 -> retired, "not shown"; a Short of 29 views is
  not credited; strategy.file with for = short -> "filed" (today "parked", :934); a slate row and a follow-up carry no arm; with nothing queued the oldest kept rule of 60+ days is on trial again.
- Could break: B3+'s turning of the opening (four pinned tests of test_b3_variety.py, SOURCE C5_RULING): a trial here is a sentence for the writer or the packager, never a kind of opening (that stays part B's). The
  stills judge never saw a first picture with no figure: before the desk queues the pair "sight / man" one such still passes it (C5_RULING). tests/test_update_shorts.py and conftest.py name _rules_and_brief or
  SHORT_PLAYBOOK_RULES: their pinned words change by design. Long videos: untouched (manage.py:1213, :1227). The writer may not follow the sentence: the verdict is on "was told to", and says so. Cold start changes
  openings during a trial: it hits both arms alike (INFERRED).
### PART E - SWITCHED OFF OR MOVED BECAUSE IT CANNOT WORK FOR SHORTS (decision 5) - before 31 Jan: none in views; one paid call a week saved
1. The weekly rule research (manage.py:900, a search call on role "research") is not called while no long video was public in the last 60 days: its rules can only be judged on long videos (playbook.py:122-131,
   PLAYBOOK_EVAL_PLAYS 5 core.py:638, CHECKED) and none can be made. Price NOT MEASURED.
2. The seed rules leave the Short's prompt (part D point 3).
3. TREND_CHANNELS (core.py:1389: eight big general channels) moves once, where his cell still holds that list, to eight what-if Shorts channels of smallwatch.json (NOT READ by me; the builder takes its first eight).
   It feeds the weekly trend call (manage.py:882, :936) and through it the line "rising this week" of a Short's prompt (shorts2.py:816-822, CHECKED).
4. LEFT AS IT IS: the format judge (silent with one form, harmless; part A acts in its place), the comment steps of long videos (asleep, Rs 0), the small-channel watch, the Observatory. Removed: nothing; every
   change is a cell or a guard and can be undone.
- Test red today: with no public long video research() is not called; a list he typed himself is left alone.
### PART F - NEW PATTERNS AFTER JANUARY, INSIDE YOUTUBE'S RULES (decision 3) - before 31 Jan: NONE; a first pattern in two to three months at best
REUSE: the Breakout Observatory is already this, and is on (OBSERVATORY_ON TRUE, core.py:1865). Weekly it pairs a hit (5 times its channel's median) with the same channel's normal video nearest in date
(observatory.py:182-196), has both watched blind on a closed sheet of 42 traits, and calls something a pattern only by arithmetic: 10+ differing pairs from 6+ channels and luck times 42 at or under 0.05 (:369-372),
that is 10 of 10, 13 of 14 or 15 of 17 (INFERRED from :364-372). That is "hits against the same channels' flops, in everything", with a bar that does not write a guess as a fact (CHECKED).
- The data rules: at 21 days a row keeps only our own counted sheets; ids, channel and dates go (:250-257, CHECKED). Whether counts added up over several owners' channels are allowed at all is NOT CHECKED (the
  tracker's builder reads policy III.E.2.a as limiting them): the desk reads that page before 10 January; if it forbids them, OBSERVATORY_ON goes FALSE and the loop lives on the desk's list and our own trials only.
- Cost: 4 pairs a week x 2 watches x Rs 2.3 = about Rs 80 a month, capped at Rs 150 (core.py:1866-1871 defaults; INFERRED sum; live cells NOT CHECKED).
- Change, one line: observatory.py:408 - a pattern is "for short" also when most of its counted pairs are Shorts (c["shorts"] * 2 > c["n"]). Today only traits t41 and t42 are (aspects.py:104-105), so any other
  pattern counted on Shorts is filed as a long-video rule (CHECKED :408-420). The sheet already asks what the niche study found: text at 0 (t07), moving at 0 (t08), promise in picture (t20), fast cuts (t26), number
  on screen (t39). No new trait now: it would raise the 42, and every stored sheet would lack it.
- WHEN IT FINDS NOTHING: nothing is tried and nothing is invented. The slot re-tests a kept rule (part D) or stays empty and every Short is the plain form. An empty slot costs nothing; a padded one costs half a
  month's Shorts.
- The niche tracker (desk/tracker-22dec) keeps the 900 / 1,500 ladder inside a rolling 21 days; nobody acts on its numbers yet (SOURCE its report). Left so: part A uses the fixed steps of lifetime.py:16 until the
  tracker has shown a month of real numbers.
- Test red today: a counted pattern of trait t26 whose pairs are all Shorts -> value.for = "short", and strategy.file answers "filed".
## 3. WHAT I AM LEAST SURE OF
1. Part A has nothing to switch TO: no second form or look with a proven judge exists (SOURCE C5_RULING Q4). The rule is sound; its remedy is empty until the desk designs and proves one before 10 January. This is
   the weakest point of the whole loop.
2. The 8 points of spread between Shorts in stay share are assumed. After our first 20 public Shorts the real spread is read from tab Analytics and SHORT_TRIAL_MARGIN becomes twice the standard error it gives, never
   under 0.10 (one line in playbook.judge; the builder may leave it for a second PR).
3. Whether the stay share of Shorts YouTube did not test (under 900 views) carries over to the feed (C5_RULING: INFERRED no). If T1 shows no link between stay share and views after 30 Shorts, trials are judged on
   the count reaching 900 instead; at 10 a side that sees only 0 against 5 or more.
4. YouTube's policy on counts over several channels (part F); every real answer of the Analytics API for small Shorts; OBS_WATCHLIST's channels.
## 4. BUILDER'S LIST (one pull request a part, in this order; each: side branch from main, test seen red then green, LF and ASCII, no key or Sheet id)
Before each part: git show <main>:<file> at the lines named (they are be5691f4's); grep tests/ for every word and number you change (tests pin them).
1. PART A, after desk/hit-22dec is merged (its guard _judged_form). coldstart.py: form_fail(st), form_turn(st); shorts2.run calls form_turn before the opening is chosen (:2398), not for slate rows or follow-ups.
   core.py: FORM_FAIL_N "10", FORM_ALT "". One line to him per ten, keyed by the tenth Short's id, through the sender cold_tell uses (coldstart.py:85). tests/test_learn_form.py: the five cases of part A.
2. PART B. brain.py:95, :107, :115, :120, :141, :147; core.py: BRAIN_RETIRE_P "0.05", new BRAIN_VIEWS_CAP "300", a flips-done cell and its one-time move in manage.py beside job56_upgrade (only where the cell still
   holds 0.3). tests/test_learn_brain.py: the three cases of part B.
3. PART C. viewers.py:20-37 (Shorts added, our own comments skipped); insights.py:108-120 (Viewer_Questions rows taken and marked used); manage.py: a daily call beside :1110 for step-3 Shorts, the weekly one at
   :1157 stays. tests/test_learn_comments.py: the three cases of part C.
4. PART D. Its six points in that order; cells SHORT_TRIAL_ON "TRUE", SHORT_TRIAL_PLAYS "10", SHORT_TRIAL_MARGIN "0.10"; data.py SHORT_TRIALS = [] (the desk queues the first pair after its still has passed the
   stills judge). tests/test_learn_trial.py: the eight cases of part D. Run tools/gen_docs.py and tools/plan_guard.py; the three judges' version() values must not change (no judge prompt is touched).
5. PART E. manage.py:900 guard; the one-time move of TREND_CHANNELS with its flips-done cell. tests/test_learn_off.py: the two cases of part E.
6. PART F. observatory.py:408, one line; tests/test_learn_obs.py: its case. In the report: the channels of OBS_WATCHLIST by ring, read from the code's default, and whether they post what-if Shorts.
Every report says for each part: file:line on the branch, the live caller, the cell and its default, the test red then green, and NOT CHECKED: a real run.
Nothing here is DONE until its row in IMPLEMENTED_22DEC shows it in origin/main, called, switched on and tested (items 997, 998).
