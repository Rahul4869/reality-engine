# REPORT TEACHER - the breakouts teach every Short (22 Dec 2026)
Branch `desk/teacher-22dec`, cut from `desk/g2online-22dec` (8b92cf44); its newest head 56f3f4f1 (13 commits; the last one is a report's text alone) is in by cherry-pick, because the rules forbid a merge. Paths are whatifs/ unless said. Marks: CHECKED, MEASURED, INFERRED, NOT CHECKED.
## SAY THIS FIRST
- It is built and OFF. Nothing is taught until the desk (1) starts mode teacher_exam, (2) pastes the line its log prints into teacher.py:16 `TRUSTED`, (3) starts mode teacher_help and it passes, (4) sets TEACH_ON TRUE. If the exam comes back failed or the monthly one fails, the Shorts are made as today and their rows say so.
- STEP 3 CANNOT RUN WHILE THE PIPELINE IS PAUSED: the credit's own door exists (finance.wide_run) but is shut in a pause, without an open credit line, and until his true zero is confirmed. So the first Shorts after the Resume are written without a recipe, unless the desk turns it on with the exam alone. Step 1 runs in a pause. CHECKED.
- THE FIRST EXAM IS WEAKER THAN THE BRIEF THINKS: the beat sheet is of 22 Dec, so films made before it have no first look. For them p1, p2 and ten more questions (p3 to p6, s1, k1 to k4, e1) rest on two equal watches: that proves the watcher is steady, not that it is right. The row lists them ("alone"). Cuts, first word, sentence one, length are proven against the file and the script. Hold it again once 8 Shorts have a beat sheet. INFERRED from the dates.
- The most it can spend: Rs 250 a month (TEACH_CAP_INR), Rs 12 a Short; 12 Shorts = Rs 144 planned, the monthly exam Rs 8 inside the same 250. Once: exam Rs 80, blind test Rs 180 + USD 25 of the credit. It takes no clip from any Short at 12, 23 or 27 a month. MEASURED on the cost model.
## THE THREE VERSIONS, before and after: filmjudge 6c6385c10ac3, stillsproof 08c469298573, topicgate fd6dc0647683. CHECKED
## THE PARTS (each: tests red first, then green)
- T1 the cut watches (4ac0ff1a, 67c94fcb: can be taken alone): models.py:690 `_gemini(level=)`, :1132 `ask_sheet` (low level; 7,500 tokens, then once 13,500; both charged), observatory.py:535 names the cause. Live: observatory.run in the learn job. 14 tests.
- T2 the sheet and the watch: teacher.py:24 `QUESTIONS` (24), :70 `clean`, :97 `room`, :110 `_watch`; tab Teach core.py:115; the 21-day purge smallwatch.py:292; sibling id smallwatch.py:194 (rows filed before this code have none).
- T3 the pick and the recipe: teacher.py:242 `pick`, :299 `recipe`, :386 `_write`. Live: `for_short` (:330), called by shorts2.py:2667 in `run`. 33 tests with T2.
- T4 where it enters: all on the live road of shorts2.run: :2667 asks before D14 writes; :1035 in `write` puts the text before the company block; :901 `_company` drops its technique line; both writers of a first sentence get `line_one` (:849 and shorthook.py:49); the row (Specials, last column teach); the beat sheet (beat.py:318); red after three Shorts without one (teacher.py:339). Outlier Lab and Observatory watch nothing while it is on.
- T5 the money: costguard.py:398 line `teacher` of a Short, lines("teacher_exam"); every watch asks the month, the Short and the AI cap first. 14 tests with T4.
- T6 the proofs: teacherproof.py:129 `exam`, :251 `help_run`, :286 `reexam` (live: manage.py:1052, the learn job, daily, asks itself if due). calibrate.yml has a job `teacher` of its own, so the film judge's job still holds no writer's key. 35 tests.
- 11 lines broken on purpose in T6: each turned a test red (three did not at first; those tests were sharpened). MEASURED
## OFF CHANGES NOTHING
Whole fake Shorts of forms A, B and S1 on the base and on this branch: every prompt, every model call and every cost line byte for byte the same. MEASURED
## THE PROMPT THE WRITER WAS REALLY GIVEN (one fake Short through shorts2.run, invented films; its row says "2 hits, 1 near, sibling")
PREMISE: What if the Moon ...
RECIPE FROM 2 BREAKOUTS WATCHED WHOLE (single films: examples, never laws; never their subject or words).
A (near your subject): FRAME ONE: the impossible thing already happening, over half the height, moving in second 1, one person, very close, no words. SENTENCE ONE: over by second 3, 9 words, an if and its answer, says you, voice first. PICTURES: 3 begun by second 3, 7 begun by second 9, longest 3 s, scenes 1 to 3 short enough that picture 2 comes by second 1. COUNT: it counts the time passed, 6 steps. SURPRISE: at second 31, what one expects is wrong. END: loops to its start, last picture 2 s, 48 s long.
Its channel's ordinary Short differed here: the impossible thing not shown; first sentence over by second 7; picture 2 at second 6 (one pair, never a law).
B (another subject; form only): PICTURES: picture 2 at second 1, 3 begun by second 3, 7 begun by second 9, longest 3 s.
THE OWNER'S CRAFT NOTEBOOK (follow it): ... Variant 1 of 3: ...
## A MAKER WITHOUT A SCRIPT
`from whatifs import teacher; r = teacher.recipe("What if the Moon ...")` -> r["text"] (for a prompt), r["line_one"] (for a maker of the first sentence alone), r["record"] (counts, no id or title), r["why"] ("" or one of the closed list). It never raises. While TEACH_ON is FALSE it answers why "off"; a proof opens it with `teacher.till("<its role>", <its rupees>, on=True)`.
## THE PROOFS' COMMANDS (not started by me)
`gh workflow run calibrate.yml --ref <branch> -f mode=teacher_exam`, then `-f mode=teacher_help`. Start again after "stopped" or "void": what is paid is on file. Verdicts: Feature_Ledger, features teacher_exam and teacher_help.
- The judges of the blind test: Gemini Pro and Claude Sonnet (room2.JURY). The Claude judge has an exam card of its own (short_script; its result is copied onto the row); THE GEMINI JUDGE HAS NONE. Inside the writer, on the credit's door, Claude answers for the Gemini juror - on both sides alike.
- It may need two or three starts: 100 minutes a job, 80 credit calls a day, the day's share of the credit. INFERRED
## WHAT GOOGLE'S PAGES SAID (read 22 Dec)
thinkingLevel low exists; level and budget together = error 400; answers' tokens include thinking; fps above 0 to 24, default 1; public videos only; a request holds 20 MB. NOT on the pages: fps or a cut with a YouTube address - so a refusal falls back to Google's own rate.
## NOT BUILT, OR OTHERWISE THAN WRITTEN, AND WHY
- "Retry at 12,000" is read as thinking room, plus 1,500 for the answer. A question about an ending that asks for a tap or is cut off stays silent: it is no technique for us.
- The monthly exam failed = tried again after 7 days, not 30; no answer after paying = 7 days, not daily.
- k2, k3, k4, s1, p3 to p6 have no truth of ours on file, in any Short: two watches alone.
- BRIEFS/TEACHER_CHANGE.md: looked for once, not there. CHECKED
## CHECKS
- All 580 test files: 8,056 passed, 9 failed. MEASURED. About 440 of them ran on 8336d2d8; what came after is tests, one log line of the exam and the base's tests, and what those touch was run again. Red on the untouched base too, on this machine: test_onepr_g (name mark, 1 pixel), test_job3_short_formats (form B's moving seconds), test_v12_hdgate (his window card). Mended by the base's own newest commits, green here now: test_job_imports, test_rehearse_22dec, test_v12_b10, test_v12_floor_his_word. My scratch folder's name alone: test_integration (green in the repo). MINE: test_v12_floor - a test of mine used a pytest feature the proofs' runner lacks; mended, green.
- Rehearsal GREEN. Plan Guard GREEN. SYSTEM.md made again, no difference left. One commit (f303231d) had one red test of mine; the next (b44d5151) mends it: take both.
- One exam end to end with nothing stubbed but the watcher: 8 small real films fetched, measured, shrunk, watched twice; it failed a watcher that counted wrong. MEASURED
## NOT CHECKED
- No real watch, no real script, no Sheet read: how many of our Shorts still have their file (the exam needs 8, else it says so and pays nothing); the real price of a watch (Rs 4 counted, about 3 by arithmetic); whether Google honours 2 pictures a second on a YouTube address; whether a recipe makes better Shorts - that is what teacher_help is for.
- Protected files changed: core, models, costguard, manage, shorthook, drift, tools/repair.py (the Repair Bot may not edit the teacher); also calibrate.yml.
