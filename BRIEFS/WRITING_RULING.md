# WRITING RULING (Fable, 22 Dec 2026) - pull request 48, B3+/C4, the ten hooks, B2, form D's writing
Read: BEAT_SHEET, ALGORITHM_GAPS 1-2, Jobs 56/57, both designs, REJECTED_BY_HIM, BAR_FIRST_SECOND's table, PR 48 and its whatifs/ diff line by line (branch 2b7350d4, main 9236fe80).
LIMITS: no film watched, no voice heard, no test run, no paid call. One picture seen: b2_samples/CONTACT_SHEET.png. Line numbers = the branch.

## 1. PULL REQUEST 48: MERGE AS IT IS, once its six checks are green and main is merged in (when read: 1 of 6 passed, 5 pending; the branch is 2 commits behind main)
- It does what it says on the live path. CHECKED: run() -> write() -> SEAT.script_issues(sc, fmt, hist) -> short_kept_issues -> variety_issues (formats.py:953-956); the brief's STAKE line (formats.py:845); hook_for (shorts2.py:501); pick_topic (459); before_spend writes "turns" before its early returns.
- It cannot hold or fail a Short. CHECKED: variety_issues is read only by short_kept_issues; short_kept_report (the gate) gains only "not vary", which removes a hold; write() logs what is left and returns the script (shorts2.py:824-827). A Sheet without the column loses the cell, no crash (core.py append/update write TABS' or the header's columns only).
- The two proofs: unchanged. CHECKED: filmjudge.version() hashes filmjudge.py's own constants and its set; stillsproof.version() hashes shorts2.STILLS_*, look.RUBRIC and filmjudge constants; the diff touches none (shorts2.py only at 459 and 501). topicgate.version() likewise.
- Merge with main: no conflict (git merge-tree, CHECKED). docs/CURRENT/SYSTEM.md changed on both sides: run tools/gen_docs.py after merging main. NOT CHECKED: that the doc test is green after it.
- THREE FAULTS, none a reason to wait, each with its place below (all before his Resume):
  a) IT FIGHTS THE SLATE once rows exist. hook_for puts a drawn kind in the brief while the slate fixes the sentence; variety_issues names SAME OPENING / SAME COUNT / SAME THREE on words the code puts back, so up to 2 paid rounds (about Rs 24 a Short) repair nothing. INFERRED from the two texts; the slate ships empty, so nothing bites today. Mend in Job 57's pull request.
  b) ADVICE BECOMES A VETO in two places: shorthook.py:75-76 and shorts2.py:597-598 drop a better first line when it adds any new issue, and "SAME OPENING AGAIN" is now such an issue. The stronger first line must win over the rota (items 692, 1005). CHECKED by reading; how often: NOT MEASURED.
  c) shorts2.opt_gates (904) now reports NO STAKE / SAME ... as "gates" of a draft. What its caller does with them: NOT CHECKED.

## 2. B3+/C4 OPEN QUESTIONS
1. Hook 3.0 -> 3.6 s, aim 8 -> 10 words (limit 12 stays): YES. Today's gate refuses rank 1 (30.0M, 10 words, ends 3.1 s) and rank 3 (17.8M, 3.6 s). SOURCE: BAR_FIRST_SECOND table (SEEN), the design's count 6 -> 10 of 19 (its MEASURED). It loosens a gate: he is told in one line.
2. Titles: REPLACED by ALGORITHM_GAPS build 3 = Job 56: the plain "What if ...?" with its question mark. The design's f) and both title lints are dead. All ten titles in its table are void.
3. PR 1 before B2: done. B2 merges main first (both touch row D at formats.py:345-346 and the JSON replace at 850-854).
4. More turns for If? YES, by taking "this_here" out of form D's kinds (four stay, If = half). It rests on two Shorts of 0.5M (ranks 26, 27) and its one example is killed below; If has ranks 1, 3, 8, 12; a number opens ranks 2, 5, 6; When ranks 10, 13. SEEN in the table; that it costs views: INFERRED.
5. Loop-back last line: KEEP. BEAT_SHEET row 9 (F1, F2 cut back to frame one). No growth lever, no new rule.
6. Topic step c: stands as merged. The PR's own run: family 26 -> 8, scene 26 -> 14 on shuffled orders (its MEASURED, not re-run by me).

## 3. THE TEN HOOKS (read beside the first sentences of ranks 1, 3, 8, 12, 23 and R1-R3; nobody heard them; no blind rank was run)
1. MEND: "If the sea pulls back, don't walk out." A hit's command goes against instinct (do not swim for the beach); "get uphill" is what anyone guesses. Drawback = warning: SOURCE (the design's NOAA line, page not opened).
2. KEEP: "For one second Earth stops, and you don't." A what-if everybody knows, the answer in three words. Best with 7.
3. KEEP: "When the Sun goes out, you won't notice." True for 499 s (arithmetic); scene 2 must say the eight minutes.
4. MEND: "If Jupiter replaced the Moon, Earth would be its moon." "You'd be its moon" is word-play about the wrong body. Mass ratio from memory: NOT CHECKED.
5. KILL. A fact card, not a what-if; "This moon" names nothing a stranger knows; its source is a student paper.
6. KILL. A kitchen trick with nothing at stake; "minus 89" has no unit.
7. KEEP: "If the sky flashes, don't go to your window." True, useful, against instinct: the rip-current shape in our own premise. The strongest of the ten.
8. KILL as written: with gravity gone the air leaves first; the breath bubble is a spacecraft fact. As another premise it may live: "If you sleep in space, your own breath can smother you." (source to be opened first).
9. KILL. "Days last an hour" must be decoded before it can be pictured, and it is 2's subject again.
10. MEND: "If the night sky turns red, your power could be next." "Charge your phone" is a gag (R2's fault). Storm -> grid: NOT CHECKED; open a source before use.
The designer's own five (1, 3, 7, 8, 9) is not mine: 8 fails rule 3 of REJECTED_BY_HIM, 9 fails rule 1. To him go at most 7, 2, 1, 3, 4, and only after the creator-eye blind rank of that file (rule 6).

## 4. WHAT OF C4 IS STILL WORTH BUILDING (the least list; one pull request after Job 56 and Job 57 merge)
1. Hook cells 3.6 s / aim 10, moved once in his Sheet where the old default stands: core.py:1492-1493, manage.py (a step like v12v2c_upgrade, after Job 56's).
2. The row says the opening really SAID: shorthook.before_spend (rec["hook"] = opening_of(first line)), shorts2.py:2162. Without it neither the learning nor the alternated test (ALGORITHM_GAPS build 6) knows what ran.
3. Three scripts, three openings: formats.variant_line + its one call in shorts2.write. The jury then picks the best opening, not the rota's. Skipped for a slate Short.
4. A lint of TWO rules, advice only: the first beat's line is more than one sentence; no you/your in it. These two refuse R1, R2, R3 (INFERRED from the lines; the test proves it). Every other lint is dropped: on-screen, cheap words, two comparisons, "IF THIS", titles. No evidence, each can cost a Rs 12 round, and "never repeat the voice" fights BEAT_SHEET row 7.
5. Faults 1b and 1c, and "this_here" out (2.4). DROPPED from C4: e) and f) (Job 56 has them); fresh_scene (already in PR 48).

## 5. B2, THE PICTURE THAT EXPLAINS
- Kinds: MEASURE alone. SEEN: it reads at once and stays in the photo's style; flow reads as road paint; heat is another art style. Corners by Flash with the proof; any failure = the plain view.
- How many: ONE a Short, none where no sentence has a distance. Hits use 2-3 (SOURCE: BAR_WATCHED); a second kind comes only after ours is proven. BEAT_SHEET row 10 is met by the figure-free pictures form D already asks.
- Where never: the first 9 seconds (a drawn scene never gets a clip, and row 4 with item 1005 wants moving clips there); the first and last scene; a surprise scene. Home: a count step between 35% and 60% (hits: 37.7 of 70 s, 39.3 of 73 s, 25.7 of 63 s).
- Captions: SEEN in the sample: "TO REACH YOU" sits on the yellow line, touching "1 MILE"; the design's band 0.715-0.80 overlaps form D's captions (middle at 60-75%). Rule: on every insert frame the caption box and the painted words' box are 2% of the height apart or more, the paint is yellow, and the caption group shown with it does not repeat the painted words. A test, not an eye.
- Before the stills look is proven with such a picture? YES, no new stills proof. CHECKED: the look shows only pictures whose src is not "loop"/"same" (shorts2.py:1486), so it never sees the paint; the scene's own picture is an ordinary figure-free still; STILLS_RULE already allows a diagram or graphic. NOT CHECKED: whether the stills proof's sets held a figure-free picture.
- What is NOT proven: Flash's corners, and the FILM judge on painted frames (it does see them). So it merges OFF (a cell SHORT_INSERT_ON, default FALSE, read in inserts.asked); on only after the corner proof is 6 of 6 (1 January's money, at most Rs 12.7) and one trial Short with an insert has passed the film judge in its normal run.
- Wind line of card K12: "higher up, the wind is stronger". SOURCE: the design's reading of weather.gov, not opened by me.

## 6. WHAT HOLDS FORM D BACK MOST, NAMED BY NO PAPER: IT TELLS ITS ENDING IN SECOND 2
The brief orders the first sentence to say "what happens, and how it ends for you - so that a viewer who hears nothing else knows both" (formats.py:444-445), and short_brief adds "The first sentence says this ending" (844). After that a viewer has no reason to stay: the count walks to an end he was told. The hits' first sentence CORRECTS a belief and opens a why: "you won't get sucked under", "it isn't hunting you"; the rip-current film keeps its twist to 74% and its reveal to 84-95% (SOURCE: BAR_WATCHED:31). RULING: the first sentence = the condition + the one true thing he would not guess; the ending is said only by the last scene; surprise 2 stands in the last quarter. Strength: INFERRED from four first lines and one film's timeline; no curve of ours. It is a fair second arm for the alternated test.

## BUILDER'S LIST
1. PR 48: merge main, tools/gen_docs.py, six checks green, merge. No code change.
2. Job 57's PR, before it merges: formats.variety_issues leaves out opening, count and SAME THREE when the first beat carries the slate's mark (a field on the BEAT: a rewrite drops top-level fields); shorts2.run gives the brief opening_of(first_sentence) as the kind; tests/test_job57_slate.py: a slate Short after two of the same kind draws no SAME OPENING; the shipped rows, in order, never repeat opening kind or count unit with their neighbour.
3. C4 PR (section 4): core.py:1492-1493; manage.py; shorthook.py before_spend and 75-76; shorts2.py 597-598, 904, 2162, write(); formats.py row D, variant_line, hook_lint. tests/test_c4_hooks.py: test_hook_cells_move_once_and_never_his_own_value, test_brain_learns_the_opening_said, test_three_variants_three_openings, test_lint_refuses_his_three_rejected_lines, test_lint_passes_the_kept_hooks, test_a_better_first_line_is_never_refused_for_its_kind, test_d_has_four_openings. Pins that move: test_m2_hook_limit.py:21, test_update2_e2.py:9, test_short_fixes.py:271, test_b3_variety.py (five openings).
4. Same PR, section 6: formats.py:444-445 and 844 (keep the pinned words "says the condition AND its answer"); test_first_sentence_never_tells_the_ending (short_brief("D") holds no "how it ends for you"); test_surprise_2_in_the_last_quarter as advice in variety's place, never a gate.
5. B2 PR (the design's steps 1-5) plus: core.py cell SHORT_INSERT_ON; inserts.asked refuses a scene that starts before 9 s or carries "surprise"; tests: test_insert_off_by_default, test_no_insert_in_the_first_9_s, test_paint_clear_of_captions, and the design's test 9 (both versions unchanged).
