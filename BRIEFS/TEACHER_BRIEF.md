# TEACHER BRIEF: every Short is written from breakouts watched whole (22 Dec 2026)
Ruling: TEACHER_RULING.md. Base: the newest joined head holding origin/desk/g2online-22dec; branch desk/teacher. Line numbers are "about" (g2online 8b92cf44). No paid call, workflow start, cell or merge. LF, ASCII. Tests pin source text and numbers: grep tests/ before touching a line. Every test is seen RED first.

## THE GOAL
Second 0 to 10 of our next Short is built like the newest breakouts near its subject. Technique only: never their words, pictures, subject or music. It never stops a Short.

## T1. THE WATCHER ANSWERS (merges even if all else stays off)
Learn log, 22 Dec: "sheet watch failed: Gemini gem_flash reply was cut at 3500 tokens", 2 of 9 watches. models.ask_sheet (1126) gives 1,500 + 2,000 tokens; models._gemini (696) sends no thinking setting: default thinking eats the room.
- READ Google's pages "thinking" and "video understanding" first.
- _gemini gains level=None: when given, generationConfig.thinkingConfig = {"thinkingLevel": level}, never with a thinkingBudget. A 400 naming the field: once more without it, kept for the job (as _NO_EFFORT, 154).
- ask_sheet: level "low", room 1,500 + 6,000; ONE retry of a Truncated reply at 12,000; both charged.
- observatory.run (526): the state names the cause: "unwatched: no answer (cut)" / "unwatched: no room under the cap" / "unwatched: no answer".
- Tests: a fake MAX_TOKENS reply, then a good one = a sheet, two charges; the request holds thinkingLevel "low"; a fake 400 = a second request without it.

## T2. whatifs/teacher.py: the sheet and the watch
SHEET: 24 closed questions shaped as aspects.QUESTIONS, cleaned as observatory.clean (48):
FRAME ONE. p1 the video's promise is: happening | before | after | absent (beat.FIRST_LOOK's words, 167). p2 it fills of the height: under a quarter | a quarter to a half | over a half. p3 moving in second 1 (yn). p4 people: none | one | several. p5 camera: eye_level | from_below | from_above | very_close | far. p6 words on it: none | the_what_if | teaser | label_or_number.
SENTENCE ONE. w1 second of the first spoken word 0-10. w2 its words 1-40. w3 second it ends 0-20. w4 it is: condition_and_answer | condition_only | question | command | number_fact | other. w5 says you or your (yn). s1 first sound: voice | hit_then_voice | music | silence.
PICTURES. c1 second of the first change 0-30. c2 different pictures begun by second 3, 1-10. c3 by second 9, 1-25. c4 longest shot 1-60 s.
COUNT, SURPRISE, END. k1 count: none | time_passed | countdown | steps | ranks | sizes. k2 its steps 0-30. k3 second of the biggest surprise 0-180 (0 none). k4 its kind: expected_is_wrong | scale_jump | new_danger | none. e1 ending: loop_to_first | last_consequence | verdict_line | question | call_to_action | cut_off. e2 last shot 0-20 s. e3 length 1-180 s. f1 family: data.FAMILIES' keys | other.
- watch(video) -> (sheet or None, rupees): a public address, or a made file inline (models.ask_video's inline road, 1100). System words as observatory.SYSTEM (8). videoMetadata endOffset TEACH_SECONDS, fps TEACH_FPS; level "low"; Cost_Log role "teacher". No watch without room (T5).
- Tab "Teach": id (TCH + 10 of the video id's sha1), ts, ring, kind (hit | sib), of, family, sheet, inr, state, video_id, purged. A rule in smallwatch.PURGE (275): at 21 days video_id goes, the rest stays. Small_Watch gains a LAST column sib_id, filled in smallwatch.run (159) from the uploads in memory by observatory.pick's rule (182); _watch_row (230) empties it.
- TRUSTED: a tuple of question ids, empty on the branch, pasted from the exam (T6); only these speak.
- Tests: only listed values are kept; the request holds nothing of a video but its address; a 21-day row loses video_id, keeps sheet; sib_id filled and purged.

## T3. The pick and the recipe (code only, no model)
- pick(topic, now): Small_Watch rows not purged, ring not reference, multiple >= TEACH_MIN_X, views >= TEACH_MIN_VIEWS. NEAR first: the title shares a content word (shortab._content, 88) with the premise, or a Teach sheet under TEACH_FRESH_D days has the premise's family (Premise_Bench). Then FORM ONLY: the newest of the rest. Too few: views >= 1,500, marked weak. The first hit's sibling when TEACH_SIB is 1.
- recipe(topic, ep, now) -> {text, line_one, record, why}: watches what has no Teach row (threads; one later than TEACH_WAIT_S is left out, still filed), then writes from trusted answers, at most TEACH_CHARS:
  RECIPE FROM n BREAKOUTS WATCHED WHOLE (single films: examples, never laws; never their subject or words).
  A (near your subject): FRAME ONE ... SENTENCE ONE ... PICTURES ... COUNT ... SURPRISE ... END ...
  Its channel's ordinary Short differed here: ... (at most 3; one pair, never a law)
  B (another subject; form only): ...
  One fixed phrase a value, from a table. PICTURES ends: "scenes 1 to 3 short enough that picture 2 comes by second <c1>". FORM ONLY: no FRAME ONE, no COUNT. A slate topic (shorts2.slate_fixed): PICTURES, COUNT, SURPRISE, END only.
- why (closed list): off | no hit on file | no room (month) | no room (Short) | no answer | AI cap | watcher failed its exam. Before "none": Teach sheets under TEACH_FRESH_D days.
- Tests: same rows = same text; an untrusted answer is in no text; a sibling equal to its hit adds no line; each why from its fake; no video id, title or channel in a text.

## T4. Where it enters (each proven on the BUILT text)
1. shorts2.run after the topic (2628): rec = teacher.recipe(...), kept for the episode.
2. shorts2.write before `base += _company(topic, ep)` (1031): base += rec["text"]; with a text, _company leaves out its technique line (898-899).
3. shorthook.rewrite (50-52) and shorts2._first_line_contest (846-847): + teacher.line_one(ep) beside SEAT.hook_ask(fmt) (SENTENCE ONE; "" for a slate topic).
4. No recipe word enters a picture's order (looks.words, 171), and no number of one film moves shortab.plan or beat.TABLE. beat.record (308) gains a row "teacher": the first hit's p1, p2, c1, c3 beside ours (the first look; beat.numbers). Never a hold.
5. Never silent: Specials gains a LAST column teach ("2 hits, 1 near, sibling" | "none: <why>"); one WARN line, no id or title; the beat card (326); core.status("teacher", False, why) after three Shorts in a row with none.
6. While TEACH_ON: outlier_lab.run returns [] with one log line; observatory.run purges and does nothing else. Code, tabs, tests stay.
- Tests: write()'s prompt holds the recipe before the company block, no technique line; both rewrite prompts hold line_one; TEACH_ON FALSE = every prompt byte for byte; a recipe that raises = the Short goes on, "none: no answer".

## T5. Cells (core.py defaults) and stops
TEACH_ON FALSE (the proofs decide). TEACH_HITS 2. TEACH_SIB 1. TEACH_SECONDS 75. TEACH_FPS 2. TEACH_MIN_X 5. TEACH_MIN_VIEWS 20000. TEACH_FRESH_D 60. TEACH_WAIT_S 150. TEACH_CHARS 900. TEACH_WATCH_EST_INR 4. TEACH_SHORT_INR 12. TEACH_CAP_INR 250. TEACH_EXAM_DAYS 30.
- A watch starts only when the month's measured rupees of role "teacher" + this run's + the estimate <= TEACH_CAP_INR, this Short's + the estimate <= TEACH_SHORT_INR, and governor.monthly_cap_reached is false. Test: at Rs 247 of 250 none starts, nor a Short's fourth; the month is read from Cost_Log.

## T6. The proofs (built on fakes; the desk runs them)
Two modes of calibrate.yml (input mode, 18); each resumes where it stopped; no premise, title or id printed.
- teacher_exam: 8 of our own made films, inline, each watched twice. Truth from what is kept of the Short: beat rows (first word, first change, shots by 9 s, last shot), the script (sentence one, count, ending, family), the first look (p1, p2); none kept = the two watches alone. TRUSTED = right on 7 of 8 (seconds, counts within 1) and equal twice on 7 of 8. Pass: 12 or more, with p1, w3, c3. Stop Rs 80.
- teacher_help: the next 20 bench premises; shorts2.write twice each, recipe off and on. Shown blind, both orders, to room2.JURY's two families: sentence one, scene 1's picture words, the scenes to second 10; 3 of 4 looks decide a pair. Pass: the recipe wins 15 of 20 (fewer decided: one-sided binomial p <= 0.05 on at least 16, else VOID) AND its scripts' SEAT.script_issues sum <= the others' + 3. Stops: USD 25, credit only (no credit door on your base = say so), watches Rs 180. The report names the judge and whether it passed an exam of its own.
- Learn job, every TEACH_EXAM_DAYS days: 2 kept films again; under 80 % of trusted answers right = "watcher failed its exam" until a pass.
- Tests: planted wrong answers fail a question; 14 of 20 fail, 15 pass, 11 of 15 void; a stop ends it.

## DONE WHEN
Checks green; every test red, then green; TEACH_ON FALSE leaves every built prompt and plan byte for byte; a fake run shows the recipe in a Short's writer prompt and on its row; no key, name or Sheet id in a commit or log line. PR REPORT: what Google's pages said, what was not built and why, each proof's command.

## FROM THE DESK (22 Dec, 18:3x UTC; it wins over the text above where they differ)
1. Cut desk/teacher-22dec from origin/desk/g2online-22dec as it stands when you start; take its newest head in again before your report. T1 goes in as its OWN first commits, so that it can be taken alone.
2. The maker of prepared openings on desk/battle-22dec is being built by someone else: do not touch that branch. Give teacher.recipe a plain call it can use before a script exists (premise in, record out) and say in your report how it is called.
3. Two studies are still running (what makes people subscribe; the first push tested again on new channels). If one changes a question or a line of the recipe, it comes to you as BRIEFS/TEACHER_CHANGE.md on this branch: look for it once before your report.
4. Report: DUET/REPORT_TEACHER.md on your branch, at most 9,000 bytes: each part with file:line and its LIVE caller, the built writer prompt of one fake Short with the recipe in it, what is not checked. No workflow file is started by you.
