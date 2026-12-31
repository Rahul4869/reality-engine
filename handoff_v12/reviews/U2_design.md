VERDICT: APPROVED

## REVIEW_F301.md - F301, round 1 (word for word)

VERDICT: CHANGES REQUIRED
# REVIEW_F301 - design review of N\DESIGN_F301.md (job R-FEAT4, Fable 5.2 High, lane L3, 27 Nov 2026; not this lane's design)
Read: the design whole, DEFERRED_TRIAGE 303 (id 301), PACK_CHECKLISTS 5.4, and in R at HEAD by Grep only: spinoff.py (names, 86-91, 135-141),
publish.py 49, hdgate.py 229-234, core.py 359, org/levers.py 67, rnd.py 23 and its pins, .github/workflows/special.yml 9-13, BUILD_STATE 7062-7064.
Nothing was run. Design C (one question, the guide beside you) is the right one and stays; the six changes below are about money, the door and pins.

## THE CHANGES (the memo must ...)
1. R2 IS RULED: THE SHIPPED DEFAULT IS FALSE. Why (measured, not taste): `_publish_long` (spinoff.py 137-141) calls `PUB.yt_upload(...,
   publish_at=None)` with no privacy argument, and publish.py 49 reads `privacy or ("private" if publish_at else "public")` - the film is
   PUBLIC at upload. `hdgate.long_tick` (229-234) moves only a SCHEDULED episode's time, so his window never covers this film. The lever
   text V4 wrote for this very door is "it publishes a long video no gate has judged" (org/levers.py 67), and BUILD_STATE 7062-7064 paused
   the compilation for being "published round every gate". The design's two checks judge seconds and order; the 12 minutes of NEW words are
   judged only for their numbers. One bad film counts against the whole channel (the design's own R-d). So:
   - step 1, replace `COMPILATION_ON` TRUE "v12 F301: the month's compilation - last month's cases with a new commentary, judged before
     upload; FALSE = none is made" WITH `COMPILATION_ON` FALSE "v12 F301: the month's compilation - last month's cases with a new commentary,
     checked by code before upload. FALSE (shipped) = none is made: no judge reads its new words yet (F301-b). TRUE = one a month".
   - the line "SWITCH OF THE WHOLE FEATURE: `COMPILATION_ON` (TRUE)." becomes "... `COMPILATION_ON` (FALSE as shipped; every test of this
     file sets it TRUE with the `setting` fixture)". T10 gains: with shipped Settings and everything else due, `due()` is False and the
     tick dispatches nothing.
   - step 8 (i), replace "(137-141, unchanged door: private until `hdgate.tick`)" WITH "(137-141, unchanged door: PUBLIC at upload -
     publish.py 49; this is why the switch ships FALSE)".
   - WRITTEN REASONS gains: "F301-b (a row for the coordinator, needs nothing from the owner): the film's new words through the judged
     floor (`floor.session`) OR a private upload with a window of its own; the default becomes TRUE in that row. Nothing is lost by the
     wait: `due()` needs last month's public, watched cases, so no film can exist before the second month after launch."
   - No lever is added (the design's own line stands: count 95). R2's "one card" is NOT written: nothing is asked of him (02 item 169).
2. NO PAID CALL FOR A FILM THAT CANNOT BE MADE. A film is never longer than its cases together, and `lengths` are known (step 8 (c), free)
   before the writer is paid (d). Step 8 (c) gains as its last act: `if sum(lengths) < S("COMPILATION_MIN_S", float) + 30: return {"ok":
   False, "why": "the cases together are shorter than the film"}`. T15 gains this case (no paid call - `paid_calls.watch`). New break
   F301-15: that line -> `if False: return ...` (T15). BREAKS SHARE 14 -> 16 with change 3.
3. THE WORD FLOOR BEFORE THE VOICE. `script_issues` lets a comment through at 0.6 of its words: 5 cases x 2 x 93 words + 200 = 1,130 words
   = 470 s at 2.4 words a second, but `layout` needs 0.37 x 1800 = 666 s of new speech - the voice (the dear part) would be paid and (f)
   would then answer "the cases cannot fill the film". `script_issues` gains before `return probs`:
       tot = sum(len(str(plan.get(k, "")).split()) for k in ("open", "end")) + sum(len(t.split()) for t in bef + aft)
       if tot < S("COMPILATION_MIN_S", float) * (S("COMPILATION_NEW_MIN", float) + 0.02) * S("COMPILATION_WPS", float): probs.append(f"the commentary is too short to fill the film ({tot} words)")
   T4 gains one planted plan (every comment at 0.65 of its words: this rule alone fires). New break F301-16: `if tot < S(` -> `if False and tot < S(` (T4).
4. THE WRITER READS EACH CASE TO ITS END. Step 6, replace "`srt_text` of its captions cut to 2,500 characters" WITH "`srt_text` of its
   captions cut to 9,000 characters (a long video runs 490-540 s, core.py 359 - about 7,500 characters: the 'after' comment is written
   from the case's ending, not from its first three minutes)"; and step 8 (d) says: "`texts` handed to `script_issues` are the UNCUT
   `srt_text` (the number rule reads the whole case)".
5. THE PINS OF `SHOW_CHECKS` ARE NAMED (5.4 question 8). Step 10, replace "`rnd.py` 23: `SHOW_CHECKS` + 2 and the count in
   `tests/test_v12_rnd.py`" WITH "`rnd.py` 23: `SHOW_CHECKS` + 2. Three older tests pin the literal `RND.SHOW_CHECKS == 62`:
   tests/test_v12_inside.py 649, tests/test_v12_motion.py 636, tests/test_v12_release.py 436 (tests/test_v12_rnd.py 428 computes it and
   needs no edit). Each literal is raised to the rebase's sum and its comment gains 'v12 F301: + compilation_new, compilation_shape'."
   RULING (so the typist does not stop): this is a PLANNED MOVE, not a weakening - each of the three lines carries the comment of the
   batch that last raised it; the assert stays an exact equality.
6. THREE BREAKS ARE NOT TEXT YET. The table's header says "exact text"; F301-12, F301-13 and F301-14 describe a behaviour. The memo adds
   under the table: "F301-12 to F301-16 are written into N\BREAKS_F301.json by the typist as ONE typed line and its broken form, word for
   word, and TYPED_F301.md lists them; a break that cannot be said as one line's text is replaced by one that can, with the same red test."

## THE OPEN POINTS, RULED
R1: accepted as written, carried by change 1 (F301-b). `_views(e) > 0` as the only guard against a held case's footage: accepted for a
    switched-off feature; F301-b reads hdgate's waiting rows.
R2: change 1. R3: `COMPILATION_MIN_S` stays 1800 - core.py 359 holds RUNTIME_MIN_SEC 490 / MAX 540, so four cases give 1,960 s; change 2
    covers a month of short ones. R4: for the pilot (below). R5: agreed, not touched.

## 5.4, yes / no with one line
 1. yes - a half-hour film per month from footage already paid for; no part only grows the machine.
 2. yes after change 1 - BREAKOUT_REDESIGN 170-171 and 197 (built), 02 item 169 (nothing asked), item 238 (nothing cut: built, proven, off).
 3. yes - share and shape are arithmetic on the cut files; `script_issues` is regex and counts.
 4. no - no model judges anything; that is also why change 1 exists.
 5. yes - `parts` hold `_dur` of each cut file and `file_s` the finished file; the 2% record-against-file rule ties them. The 35% limit is
    the owner's own number (BREAKOUT 171), not a new measure's.
 6. yes after changes 2 and 3 - two `costguard.lines`, `extras_allowed` before any paid call (break F301-14), about Rs 50-60 a month.
 7. yes - `eligible`, `_segment`, `_say`, `_publish_long`, `drive_download`, `contract.run`, `builds.dispatch` reused; the countdown untouched.
 8. change 5 names what the memo forgot; `tests/test_v11_spinoff.py` and the lever count 95 stand.
 9. Worst film: 12 minutes of commentary that says something untrue WITHOUT a number, over real cases, public at upload. No check holds
    it - hence FALSE as shipped.
10. Written for the pilot: the duck level (-22 dB puts the case's own narrator under the guide - two voices at once; judge on the first
    real file, the cell `COMPILATION_DUCK_DB` moves it); the guide's true words a second against `COMPILATION_WPS` 2.4; whether a real
    writer keeps the number rule without losing the month's one try.

## THE FORM
Step 1: 6 dated https addresses (>= 5). Step 2: designs A-D, C marked ORIGINAL. DEPENDS ON: present ("none", S0 names listed).
BREAKS SHARE: present (14; 16 after changes 2 and 3). Checked and sound: `FWD` exists (spinoff.py 42); `special.yml` takes any string as
`kind` (lines 9-13); `costguard.lines(kind=...)` and `_line(..., calls=None)` exist as step 9 needs.

## REVIEW_F301_2.md - F301, round 2 (word for word)

VERDICT: APPROVED
RE-CHECK of N\DESIGN_F301.md against N\REVIEW_F301.md
Job RC-U2 (re-reviewer, Opus 5.5 Extra high; not this memo's designer or its reviewer), the R-FOLD-U1 job of the U1 precedent.
The fold of record: FOLD-FEAT4-B10r3 (SUNDAY_LOG 22:51 UTC 27 Nov); the memo's own fold list is at DESIGN_F301.md 65-70.
READ: REVIEW_F301.md whole. DESIGN_F301.md by Grep and these line ranges only: 63-81, 124-133, 159-162, 205-277.
Nothing was run (no python, pytest or ffmpeg); no file was changed except this one and N\RC_U2_SUMMARY.md.
RESULT: all 6 required changes are FOLDED word for word; the gate shape holds.

## CHANGE -> FILE:LINE QUOTE
| change | part | DESIGN_F301.md line | quote (1-2 lines) | folded |
|---|---|---|---|---|
| 1 | step 1's cell | 160-162 | `COMPILATION_ON FALSE "v12 F301: the month's compilation - last month's cases with a new commentary, checked by code before upload. FALSE (shipped) = none is made: no judge reads its new words yet (F301-b). TRUE = one a month"` | yes |
| 1 | the SWITCH line | 78 | `SWITCH OF THE WHOLE FEATURE: COMPILATION_ON (FALSE as shipped; every test of this file sets it TRUE with the setting fixture).` | yes |
| 1 | T10 gains | 79-80 | `T10 gains: with shipped Settings and everything else due, due() is False and the tick dispatches nothing.` | yes |
| 1 | step 8 (i) | 202 | `_publish_long (137-141, unchanged door: PUBLIC at upload - publish.py 49; this is why the switch ships FALSE)` | yes |
| 1 | WRITTEN REASONS gains F301-b | 263-265 | `- F301-b (a row for the coordinator, needs nothing from the owner): the film's new words through the judged floor (floor.session) OR a private upload with a window of its own; the default becomes TRUE in that row. Nothing is lost by the wait:` ... `so no film can exist before the second month after launch.` | yes |
| 1 | no lever, no card | 65 | `REV1 1: folded at step 1 (COMPILATION_ON FALSE), the SWITCH line and T10, step 8 (i), WRITTEN REASONS (F301-b); no lever, no card.` | yes |
| 2 | step 8 (c) last act | 192-193 | `as its last act: if sum(lengths) < S("COMPILATION_MIN_S", float) + 30: return {"ok": False, "why": "the cases together are shorter than the film"}` | yes |
| 2 | T15 gains | 207-208 | `the cases together shorter than the film: no paid call - paid_calls.watch) \| F301-13, F301-15` | yes |
| 2 | break F301-15 | 251 | `\| F301-15 \| compile_month (c) \| if sum(lengths) < S("COMPILATION_MIN_S", float) + 30: return \| if False: return \| T15 \|` | yes |
| 2+3 | BREAKS SHARE 16 | 76 | `BREAKS SHARE: 16 (14, + F301-15 and F301-16 of REV1 2 and 3; ...` | yes |
| 3 | `script_issues`, before `return probs` | 130-132 | `tot = sum(len(str(plan.get(k, "")).split()) for k in ("open", "end")) + sum(len(t.split()) for t in bef + aft)` / `if tot < S("COMPILATION_MIN_S", float) * (S("COMPILATION_NEW_MIN", float) + 0.02) * S("COMPILATION_WPS", float): probs.append(f"the commentary is too short to fill the film ({tot} words)")` then 132 `return probs` | yes |
| 3 | T4 gains | 171-172 | `one planted plan with every comment at 0.65 of its words: the word-floor rule alone fires) \| F301-5, F301-6, F301-7, F301-16` | yes |
| 3 | break F301-16 | 252 | `\| F301-16 \| script_issues \| if tot < S( \| if False and tot < S( \| T4 \|` | yes |
| 4 | step 6: 9,000 characters | 183-184 | `9,000 characters (a long video runs 490-540 s, core.py 359 - about 7,500 characters: the 'after' comment is written from the case's ending, not from its first three minutes).` ("2,500": 0 hits) | yes |
| 4 | step 8 (d) | 194 | `texts handed to script_issues are the UNCUT srt_text (the number rule reads` | yes |
| 5 | step 10, the pins | 219-221 | `rnd.py 23: SHOW_CHECKS + 2. Three older tests pin the literal RND.SHOW_CHECKS == 62: tests/test_v12_inside.py 649, tests/test_v12_motion.py 636, tests/test_v12_release.py 436 (tests/test_v12_rnd.py 428 computes it and needs no edit).` | yes |
| 5 | the comment and the RULING | 221-223 | `Each literal is raised to the rebase's sum and its comment gains 'v12 F301: + compilation_new, compilation_shape'. RULING (so the typist does not stop): this is a PLANNED MOVE, not a weakening` ... `the assert stays an exact equality.` | yes |
| 6 | under the BREAKS table | 253-254 | `F301-12 to F301-16 are written into N\BREAKS_F301.json by the typist as ONE typed line and its broken form, word for word, and TYPED_F301.md lists them; a break that cannot be said as one line's text is replaced by one that can, with the same red test.` | yes |

## THE GATE SHAPE (Grep counts)
Headings: `## Step 1 RESEARCH` 12, `## Step 2 CREATIVITY` 43, `## Step 3 DESIGN MEMO` 63 - once each, in order.
Step 1: 6 https addresses (lines 16, 19, 21, 24, 26, 28) before Step 2 (>= 5).
Step 2: 4 lettered designs A-D (46, 49, 51, 58) (>= 3); ORIGINAL on C (51).
DEPENDS ON (72) and BREAKS SHARE (76) present. Placeholder / "TODO" / "(the typist pins": 0 hits.

## NEW FINDINGS (not required changes; none makes F301 unbuildable)
1. Open point R2 (270-271) still reads "`COMPILATION_ON` is TRUE by default: ..." - the designer's question, answered by
   REVIEW_F301 change 1 and contradicted by the folded step 1 (160) and SWITCH line (78). The review did not order R2's text changed.
   The typed cell is step 1's: FALSE. (The flip to TRUE is DESIGN_F301b step 9's, approved in N\REVIEW_F301b_2.md.)
2. The title (line 1) still says "judged before it is uploaded"; the shipped cell says "checked by code before upload". Words only.

NOT CHECKED BY ME: the tree facts the design quotes (spinoff.py, publish.py, rnd.py pins) - REVIEW_F301 read them.
WRITTEN: Tue Dec  1 07:47:01 UTC 2026

## REVIEW_F301b.md - F301b, round 1 (word for word)

VERDICT: CHANGES REQUIRED
# REVIEW_F301b - design review of N\DESIGN_F301b.md, round 1 (job R-RND2, Fable 5.2 High, lane L1; 26 Nov 2026 22:56 UTC by `date -u`; not this lane's design)
Reviewer did not write the memo. Nothing was run (no python, pytest or ffmpeg), nothing is queued under HOLD. Read: the memo whole;
N\REVIEW_F301.md 10-25; N\NOTES_REVIEWER_FEAT.md 1-11; DEFERRED_TRIAGE line 303 ("301 | J-M | ... cheap long videos, spin-offs,
compilation"); PACK_CHECKLISTS 5.4; N\DESIGN_F301.md 100-113 (`due`, `word_plan`); and the code the memo names: whatifs/room2.py 1-58,
fakes.py 318-327 and 455, models.py 88-104, 153-154, 520-530, 606-620, org/board.py 6-10 and 170-178, org/floor.py 282-289, room.py
528-557, similarity.py 8-20, core.py 106, 116, 858, costguard.py 10-12, publish.py 45-51, spinoff.py 130-141, org/levers.py 67 and
184-200, org/rnd.py 21-23, tests/test_v12_b0b.py 233-259, tests/paid_calls.py 1-30, 01 N6.
FORM: Step 1 holds 5 https addresses, each dated - yes. Step 2 holds 4 lettered designs and the word ORIGINAL (C) - yes. DEPENDS ON
and BREAKS SHARE (14, counted: 14 rows) - yes. The row is REVIEW_F301 change 1's own follow-up ("F-301b ... the default becomes TRUE
in that row"), under TRIAGE 301's "compilation".
RIGHT AS WRITTEN, CHECKED IN THE CODE: `_jury_ask`'s line 28 holds `fake_key="jury"` and `jury` calls it with five positional
arguments, as do the two planted judges of tests/test_v11_room2.py 9 and 17 - a last keyword moves none of them. The stock offline
jury is a pure position judge (fakes.py 324-327). `_line(key, what, n, unit_inr, stage, unit, item, calls)` and the stage word
"ai_writing" (costguard 10, 72). `Specials` holds `script`; `Jury_Log` has no reader in whatifs/ but its writer. `due()` (DESIGN_F301
105) is False for a month that holds a compilation row of any status, so the HELD row ends the month as R3 says. `word_plan` gives
the four int keys `recap_plan` reads. The design chosen (C) is the right one of the four: A goes on without its judge, B never
reads the new words.

## THE CHANGES (the memo must change each; exact text given)
1. TWO TESTS ARE RED OR GREEN BY THE ORDER OF THE SUITE, NOT BY THE CODE. `_counted` reads `M.last_call()`, which is the thread's
   last REAL call (models.py 94-98; `ask` clears it at 611 and the offline branch writes it at 616-617). A test that plants `M.ask`
   or `R2._jury_ask` whole never reaches those lines, so `_counted` reads whatever call some earlier test left: with an empty one
   B3's "wrong" case answers "the fact check was answered by None:None - not counted" and B5 answers four "not counted" and no
   "read better than the new words"; after a strong call both pass by accident. The breaks F301b-3 and F301b-7 hang on those asserts.
   (a) Step 5, B3: replace "`M.ask` planted to answer one "wrong" issue: one reason carrying its claim" by "`fakes.fake_reply`
   planted to answer one "wrong" issue (models.ask imports it at call time, models.py 613, so the call is real and `M.last_call()`
   is the offline one - gemini:gem_pro for role "research", CHAINS 530): one reason carrying its claim".
   (b) Step 6, B5: replace "`R2._jury_ask` planted as the position judge - always the last letter first" by "the position judge is
   the STOCK offline jury (fakes.py 324-327 ranks the reverse of the order shown, so the last letter is always first):
   `R2._jury_ask` wrapped to drop the keyword - `real = R2._jury_ask; monkeypatch.setattr(R2, "_jury_ask", lambda *a, **k:
   real(*a))` - every look still a real offline call, so `M.last_call()` is gemini:gem_pro on the "jury" seat and claude:sonnet
   on the "jury_claude" seat (ROUTES 153; CHAINS 528 "critic" and 525 "sonnet", first entry each)".
   (c) After the TYPING ORDER paragraph add: "THE RULE OF EVERY PLANT IN tests/test_v12_f301b.py: `_counted` reads the thread's last
   real call. A test plants the REPLY (`fakes.fake_reply`) or wraps the real function; a test that must plant `M.ask` or
   `R2._jury_ask` whole plants `M.last_call` with it (the seat's provider and a role of `board.STRONG`). B6's 'one look planted to
   raise' wraps the real `_jury_ask` and raises on one call only."
2. THE RATCHET IS NOT NAMED (5.4 question 8). tests/test_v12_b0b.py 250-259 (`truth.unused()`, truth.py 345) is red on a function
   no code calls. At the end of SECTION 1 `words_repeat`, `words_facts` and `words_floor` have no caller: their one caller is step
   7's block, in section 2. Add to the TYPING ORDER paragraph: "THE RATCHET (tests/test_v12_b0b.py 250-259): between the sections
   `words_repeat`, `words_facts` and `words_floor` wait for step 7's block, so that test is red there BY THE ORDER. The two sections
   are ONE proving unit: section 1's typist runs tests/test_v12_f301b.py B1-B6 only and writes 'test_v12_b0b unused(): red until
   step 7, by the typing order' in TYPED; nothing is merged, pushed or run against the whole suite between the sections; section
   2's typist runs that one test after step 7 and names any function of this row it still lists (NOT READ: whether `unused()`
   counts `_counted`, called only inside spinoff.py)."
3. WHAT ONLY REALITY ANSWERS IS IN AN OPEN POINT FOR ME, NOT IN THE MEMO (5.4 questions 5, 9, 10). WRITTEN REASONS gains:
   "- ONLY REALITY ANSWERS - OPEN ISSUE FOR THE PILOT (needs nothing from the owner): the words floor carries its two known-bad
   stand-ins (the recap, the frame) and NO known-good one, and no real model has ranked the three texts. The worst film it can
   still pass is a fluent commentary that names the cases and says nothing: it beats a cut-up recap and a template, the fact check
   finds no wrong claim, and no check holds it. After the first real film the pilot's reader opens `Jury_Log`, stage
   "compilation": four looks that put the new words first on a film that is no commentary = the floor is too easy, and a third,
   stronger stand-in joins `items` (R2 a); looks that prefer the recap month after month = too hard, no film is made and nothing
   public is lost (R2 b). No film can exist before the second month after launch (`due()`)."
4. R1 IS RULED, AND THE RULING GOES INTO STEP 9 SO THE TYPIST DOES NOT STOP AT "NEVER MOVE AN ASSERT". Step 9, after "the FALSE
   case stays tested there with the `setting` fixture.", add: "RULED (REVIEW_F301 line 23 and REVIEW_F301b R1): this is a change
   of the shipped default ordered by the review of record, not a loosened test - the assert follows the cell, and both values stay
   asserted (TRUE as shipped here and in B10, FALSE with the fixture). TYPED carries this sentence and the one line moved."

## THE SEVEN OPEN POINTS (the memo lists R1-R7)
R1. The flip stays in this row - change 4. `LV.issues()` (levers.py 184-200) walks `LEVERS` only, so a TRUE `COMPILATION_ON` with
    no lever raises nothing THERE; the memo's fall-back (red = undo step 9 only, "NEEDS RULING step 9") is kept for anything else.
R2. Accepted as the honest state of a fake-mode build, on change 3. Neither wrong way can publish a film the judges refused.
R3. Agreed, no retry: one missing film against a public one nobody read. Known and accepted: role "jury" walks the chain
    gem_pro, gem_flash, sonnet (CHAINS 528) - when Gemini Pro is down the look is answered by Flash, paid, and refused by
    `_counted`; when Claude is not allowed the "jury_claude" seat is answered by Gemini and refused. Both end in no film. Right.
R4. Agreed: every look of BOTH seats must put the new words first, so Sonnet alone passes nothing.
R5. Agreed, no third look. A text in the middle keeps the middle, but the rule is "first in all four", and a place in the middle
    is the one no known position bias favours; at an end the new words must win from the first AND the last place.
R6. ANSWERED BY ME: an OFFLINE `search=True` call writes `_note_call("gemini", "gem_pro", ...)` for role "research" (models.py
    612-617, CHAINS 530 first entry) - strong, so B3's first assert is green. `LV.issues()`: see R1. Still NOT READ, for the code
    reader: F301's typed code; the price cells; the readers of `Specials` with no `kind` filter (brain.py 209, caretaker.py 104,
    ladder.py 96, manage.py 891, shortslab.py 15, specials.py 239) meeting a HELD row of kind "compilation" with a long `script`.
R7. Agreed: data only. The cell starts "words refused: ", so the model's text never opens a cell.

## 5.4, THE TEN QUESTIONS
1. yes - a viewer gets a monthly film whose new words were read before it is public; nothing only makes the machine bigger.
2. yes - items 169 (he is asked nothing: no card, no message on a refusal) and 223 (no private window that waits on him) are kept;
   REVIEW_F301 change 1 is built as ordered. None forgotten that I know of.
3. yes after change 1 - every refusal is a line a test plants; as written two of the tests judge the suite's order.
4. no - the judges are strong and of two families, a cheap model's answer is refused by `_counted` (01 N6; board.py 10), and they
   rank blind against stand-ins; no cheap model and no single opinion gates the film.
5. The words are judged BEFORE the voice on purpose (money), and the finished file's gate refuses a film with no judged record.
   No number gets a limit; the stand-ins are the known-bad pair, no known-good one exists - said by change 3.
6. yes - the line "compilation_judge" of `costguard.lines("compilation")` with its `calls`, summed into the estimate asked of
   `extras_allowed` before any paid call; about Rs 20 a month, an estimate and said so; the free refusal (`words_repeat`) stands
   before both paid ones.
7. yes - `_jury_ask`, `P.FACTCHECK`, `similarity`, `board.STRONG`, `last_call`, F301's cost kind and HELD row are reused.
8. Named: the three `SHOW_CHECKS` pins and the count in test_v12_rnd, T10's assert. NOT named: the ratchet - change 2.
9. A fluent, empty commentary (change 3 writes it down). A film whose words were refused is never voiced and never uploaded.
10. yes after change 3.
ATTACKED HARDEST: (1) `_counted` against the real `last_call` in fake mode and under planted calls (change 1; R6 answered);
(2) the section boundary against the ratchet (change 2); (3) each of the 14 breaks against its test - all 14 turn their test red
once B3 and B5 stand on real calls (F301b-8 is red for every place of the new words: the plain letter index is 0 in at most one
of the two looks).

## REVIEW_F301b_2.md - F301b, round 2 (word for word)

VERDICT: APPROVED
RE-CHECK of N\DESIGN_F301b.md against N\REVIEW_F301b.md
Job RC-U2 (re-reviewer, Opus 5.5 Extra high; not this memo's designer or its reviewer), the R-FOLD-U1 job of the U1 precedent.
The fold of record: FOLD-F301b (SUNDAY_LOG 00:40 UTC 28 Nov); the memo's own fold list is at DESIGN_F301b.md 87-90.
READ: REVIEW_F301b.md whole. DESIGN_F301b.md by Grep and these line ranges only: 100-115, 236-281, 306-327.
Nothing was run (no python, pytest or ffmpeg); no file was changed except this one and N\RC_U2_SUMMARY.md.
RESULT: all 4 required changes (6 texts) are FOLDED word for word; the replaced texts are gone; the gate shape holds.

## CHANGE -> FILE:LINE QUOTE
| change | part | DESIGN_F301b.md line | quote (1-2 lines) | folded |
|---|---|---|---|---|
| 1 (a) | step 5, B3 | 238-240 | `fakes.fake_reply planted to answer one "wrong" issue (models.ask imports it at call time, models.py 613, so the call is real and M.last_call() is the offline one - gemini:gem_pro for role "research", CHAINS 530): one reason carrying its claim` | yes |
| 1 (a) | old text gone | - | "`M.ask` planted to answer one": 0 hits (the one "planted to answer one" hit is 238, the new text) | yes |
| 1 (b) | step 6, B5 | 244-248 | `B5 (the position judge is the STOCK offline jury (fakes.py 324-327 ranks the reverse of the order shown, so the last letter is always first): R2._jury_ask wrapped to drop the keyword - real = R2._jury_ask; monkeypatch.setattr(R2, "_jury_ask", lambda *a, **k: real(*a)) - every look still a real offline call, so M.last_call() is gemini:gem_pro on the "jury" seat and claude:sonnet on the "jury_claude" seat (ROUTES 153; CHAINS 528 "critic" and 525 "sonnet", first entry each)` | yes |
| 1 (b) | old text gone | - | "planted as the position judge": 0 hits | yes |
| 1 (c) | after the TYPING ORDER paragraph | 111-113 | `THE RULE OF EVERY PLANT IN tests/test_v12_f301b.py: _counted reads the thread's last real call. A test plants the REPLY (fakes.fake_reply) or wraps the real function;` ... `B6's 'one look planted to raise' wraps the real _jury_ask and raises on one call only.` | yes |
| 2 | TYPING ORDER: the ratchet | 105-109 | `THE RATCHET (tests/test_v12_b0b.py 250-259): between the sections words_repeat, words_facts and words_floor wait for step 7's block, so that test is red there BY THE ORDER. The two sections are ONE proving unit:` ... `(NOT READ: whether unused() counts _counted, called only inside spinoff.py).` | yes |
| 3 | WRITTEN REASONS gains | 315-321 | `- ONLY REALITY ANSWERS - OPEN ISSUE FOR THE PILOT (needs nothing from the owner): the words floor carries its two known-bad stand-ins (the recap, the frame) and NO known-good one,` ... `public is lost (R2 b). No film can exist before the second month after launch (due()).` | yes |
| 4 | step 9, after "the FALSE case stays tested there with the `setting` fixture." | 276-279 | `stays tested there with the setting fixture. RULED (REVIEW_F301 line 23 and REVIEW_F301b R1): this is a change of the shipped default ordered by the review of record, not a loosened test - the assert follows the cell, and both values stay asserted (TRUE as shipped here and in B10, FALSE with the fixture). TYPED carries this sentence and the one line moved.` | yes |

## THE GATE SHAPE (Grep counts)
Headings: `## Step 1 RESEARCH` 26, `## Step 2 CREATIVITY` 60, `## Step 3 DESIGN MEMO` 86 - once each, in order.
Step 1: 5 https addresses (lines 30, 33, 35, 38, 42) before Step 2 (>= 5; exactly the floor).
Step 2: 4 lettered designs A-D (63, 67, 72, 80) (>= 3); ORIGINAL on C (72).
DEPENDS ON and BREAKS SHARE (96: 14) present; the `SHOW_CHECKS` pins are named at 99. Placeholder / "TODO" / "(the typist pins": 0 hits.

## NEW FINDINGS (not required changes; none makes F301b unbuildable)
1. Open point R1 (324-326) still offers "If the reviewer rules that the flip waits: drop step 9 and B10 whole" - ruled by
   REVIEW_F301b R1 and change 4 (the flip stays, in this row); the ruling stands in step 9 (277). History, not an instruction.
2. Open point R6 (338) still says "NOT READ" for what `M.last_call()` holds after an offline `search=True` call; REVIEW_F301b R6
   answered it (gemini:gem_pro, strong) and the folded B3 (239-240) carries the answer. History.
3. Step 9 moves the T10 assert of DESIGN_F301 (approved FALSE as shipped in N\REVIEW_F301_2.md); this row must therefore be typed
   after F301's - which its DEPENDS ON and the TYPING ORDER already say; no change.

NOT CHECKED BY ME: the tree facts the design quotes (models.py, fakes.py, room2.py, costguard.py lines) - REVIEW_F301b read them.
WRITTEN: Tue Dec  1 07:47:01 UTC 2026

## REVIEW_V4c.md - V4c, round 1 (word for word)

VERDICT: CHANGES REQUIRED (22)
REVIEW OF NOTES\DESIGN_V4c.md (172,379 bytes, 1,519 lines; row R-V4c, DESIGN REVIEWER, Fable 5.2 High; I did not write this design). Round 1 of the design made again.
WHAT I READ: the design's lines 1-1519 in ranges, once (Step 1, Step 2, 3.0, every step by its heading, 3.B to 3.D); NOTES\REVIEW_ROUND1_V4c.md; NOTES\V4c_REVIEW_ROUND4_fragments.md; NOTES\PACK_V4c.md; NOTES\PACK_CHECKLISTS.md 1-21; the "RULED" lines of NOTES\V4c_DOUBTS_RULED_FABLE.md; NOTES\DESIGN_V4b.md line 1226 (V4b's door); 02_OWNER_VERBATIM.md 1774-1832 (items 146, 147); BUILD_STATE.md 14699-14700 (open issue 238); DEFERRED_TRIAGE.md 211.
THE CODE I READ at reality-engine HEAD 8edef01 (nothing run, no test, no python): `whatifs/models.py` 92-102 (`last_call`, `_note_call`), 185-186 (`_family`), 586-590 (`_preprod_batch`), 606-650 (`ask`); `whatifs/org/finance.py` 28-60 (`credit`, `cover`); `whatifs/org/risk.py` 144-175 (`run`); `whatifs/org/palace.py` 257, 435, 512, 670 (priority 3); `whatifs/core.py` 436, 644; `whatifs/preprod.py` 23-38.
Every old text below was counted by `grep -c -F` in the design: once, at the line named (two texts stand twice; both lines are named).

THE FORM (role card): Step 1 holds 5 dated https addresses read by the designer plus 7 more undated or pack ones - YES. Step 2 holds four lettered designs (A to D), the word ORIGINAL at C and D - YES. Line 166 `DEPENDS ON: V4b, DRAWN-b` - YES. Line 167 `BREAKS SHARE: 63` - YES, and 3.B sums to 63 (19 + 20 + 20 + 4; added by me).
ROUND 1'S NINE CHANGES - ALL NINE ARE IN: c1 lines 522-525, K4, its test and break B019; c2 all five edits (303-309, 352-355, B004 at 364, the MONEY row of 3.W at 1441); c3 line 433; c4 lines 474-476, K4, test, B013; c5 lines 462-464 and 486; c6 lines 409, 425 and 1139-1144 with B052; c7 line 1390; c8 line 1375 (eight lines: counted by me); c9 lines 274-276 (0.25^4 = 0.4% and 26.2% for two or more: computed by me).
ROUND 4'S SURVIVORS: DOUBT 1 (B) is in step 16 item 2 and B054; DOUBT 2 (A) is in step 17 (no rupee field, no `Cost_Log` row, its test). CHOICES 30-35, 38-42 land where "LOST REVIEW LINES" says. 36, 37, 40 and 43 are the designer's reading (below).

THE DESIGNER'S DOUBTS (3.D), RULED
1. PRE-MORTEM AND AUDITOR IN `UNCAPPED`: STANDS. V4b's own words (DESIGN_V4b.md 1226) define `UNCAPPED` as "the overhead roles with no cap of their own", stopped at `BUDGET_MAINT_RESERVE_INR`: both new roles are that. But the constant keep does not keep the promise of its matrix row: CHANGE 13.
2. BOTH GUARDS OF THE DESIGNER'S OWN STAND. The Claude-only chain is needed: `models.ask` walks `_gemini` for any non-"c" entry and puts Gemini first when `claude_allowed()` is False (read by me). The held wide cover has the shape of V4's `_held()` (finance.py 28-30). A THIRD road was not seen: the pre-production batch reroute - CHANGE 1.
3. THE DRIFT WATCH SPEAKS FIRST: STANDS (item 146 (4) says "one at a time" and "one line to him"; the platform flag's own act still acts at once). Its count of readings and its "one a week" do not hold as typed: CHANGES 9 and 10.
4. STEP 18 COVERS ALL THREE CLAUSES: STANDS. Open issue 238 itself has the three clauses (BUILD_STATE 14699-14700) and the triage line names "#238", not a clause. CHANGES 19 to 21 complete it.
5. OPEN POINTS 1 to 3: stand as typed; nothing to rule.

THE CHANGES (each: the fault, then the exact text)

CHANGE 1 (step 2 item 8; money and the doctor - the doctor can never run on the main road). Read in the code: `ask` holds `if not _direct and _preprod_batch(chain_key, search): return ask_batch(..., force=True, ...)` (models.py 630); `preprod.run` sets `M.PREPROD["on"] = True` (preprod.py 30); `ROOM_BATCH_ON` is "TRUE" (core.py 644). The doctor's call site is `preprod.py`'s run: its direct `CRD` call is sent to `ask_batch`, whose door (`batch=True`) raises "always direct", and K4 swallows it - the doctor fails open on every script, silently. Three edits:
REPLACE in line 316: each BEFORE the fake branch and before V4b's own door, so a test in fake mode can read it.
WITH: each BEFORE the fake branch and before V4b's own door, so a test in fake mode can read it. `ask` keeps the door's answer (`wide = _wide_door(episode)`) and its pre-production reroute becomes K7: a credit-only call made while pre-production runs (`PREPROD["on"]` with `ROOM_BATCH_ON` TRUE - the doctor's own case) is never sent to `ask_batch`, where the door would refuse it and the doctor would fail open on every script.
AFTER line 342 (K6):
K7 (`models.ask`) `if not _direct and not wide and _preprod_batch(chain_key, search):`
AFTER line 348:
- `test_a_credit_only_call_is_never_rerouted_to_a_batch`: the source of `ask` holds `not wide and _preprod_batch(`; with the lanes open, `PREPROD["on"]` True and `ROOM_BATCH_ON` TRUE, `M.ask("writer", ..., episode="CRD-doctor-20261212-0")` answers (fake) and raises no `LaneClosed`.
AND a break after B008: - V4c-B060 `models.py:ask` FIND `and not wide and _preprod_batch(` REPLACE `and _preprod_batch(` - must fail `test_a_credit_only_call_is_never_rerouted_to_a_batch`.

CHANGE 2 (step 2 item 10 and step 5; the quota is read before a job, not a call: one card's exam is 2 x pairs = 60 calls at the start and 200 at the top against a quota of 80, so "at most the quota" cannot pass). Two edits:
REPLACE in line 324: wide calls have reached `CREDIT_WIDE_CALLS_DAY`; else calls
WITH: wide calls have reached `CREDIT_WIDE_CALLS_DAY` (the quota is read BEFORE a job starts: one job may pass it by its own calls - at most one card's exam, 2 x `GOLD_PAIRS_PER_CARD` - and no further job starts that day; the rupees are bound by the day's share, which `est_inr` is checked against); else calls
REPLACE in line 554: at most the quota)
WITH: and no job starts once the day's wide calls have reached the quota)

CHANGE 3 (step 2 item 11; "the calls of the line's runs" leaves the typist a choice): REPLACE in line 328: exam: the calls of the line's runs;
WITH: exam: 2 x (the live pairs + the pairs still to seed) x (1 + the open line's days left // `EXAM_EVERY_D`);

CHANGE 4 (step 3 item 5 against step 14: `finance.value` may double `EXAM_EVERY_D` to 60, and then every exam is older than `EXAM_MAX_AGE_D` 35 for half of each cycle - the doctor and exploration shut by age alone). Two edits:
REPLACE in line 411: the row is younger than `EXAM_MAX_AGE_D` days.
WITH: the row is younger than `max(EXAM_MAX_AGE_D, EXAM_EVERY_D + 5)` days (a slower cadence, step 14's lever, never shuts a lane by age alone).
REPLACE in line 432: `test_a_stale_exam_does_not_pass` (36 days old -> False)
WITH: `test_a_stale_exam_does_not_pass` (36 days old -> False; with `EXAM_EVERY_D` 60 a row 36 days old passes and one 66 days old does not)

CHANGE 5 (step 4 item 1; two call sites and no id: step 1 item 4 says "a draft has no id", so the share has nothing to hash and one script can be read twice): REPLACE in line 457: the share (as `scenes.arm` hashes an id), and `open_gate(now)`.
WITH: the share (as `scenes.arm` hashes an id), and `open_gate(now)`. THE ID, ONE FOR ALL THREE USES (the share's hash, the `Doctor` row's `episode`, the read-once rule): the episode id where the script carries one, else "S" + the first 12 hex characters of the sha1 of the script's text. READ ONCE: `due` is False when tab `Doctor` holds a row with that id, and `run` writes the row whenever `read` was called (with `won` FALSE when no edit was taken or judged) - whichever call site reaches a script first, the other finds the row. Test `test_a_script_is_read_by_the_doctor_once` joins this step's list (`run` twice on one script makes the calls of one).

CHANGE 6 (step 4 item 4; money, 5.4 question 6: "the SAME function the room uses" may ask a model - a paid call on the video's own id with no line - and no test shows every doctor call is credit-only). Two edits:
REPLACE in line 468: uses (imported; the typist names it in TYPED); then
WITH: uses (imported; the typist names it in TYPED) - its CODE checks only: a check that asks a model is not run again here (it would be a paid call on the video's id with no line of the cost model; the script meets it later in production, as every script does), and if the function cannot be called without a model call the step waits as a DESIGN QUESTION; then
AFTER line 492:
`test_every_doctor_call_is_credit_only` (the lane open: every call counted during `doctor.run` - the read, the two judge calls, a repair - carries an id that starts "CRD", and the checks' function, planted to count, asked no model).

CHANGE 7 (step 5 item 7; Step 2's own answer "what lapses is said every week per lane with its reason" has no code for a lane shut by its OWN gate): AFTER line 541:
   A lane shut by its OWN gate says that gate's reason in `bought`: "the doctor is shut: 2 of 8 won" or "the doctor is shut: the long-script judge has no passing exam"; "exploration is shut: <the words of K1 or of `explore_gate`>"; "<card>: left out of the exam (its prompt cannot take two texts)". Test `test_a_lane_shut_by_its_own_gate_says_why` joins this step's list.

CHANGE 8 (step 7 item 4; his item 147, 02 line 1830: "Every decision (D1, the Council, any department) lists the pinned rows it touches" - no step types it): AFTER line 674:
   EVERY DECISION LISTS THE PINNED ROWS IT TOUCHES (item 147's own words): for a ticket of ANY class `_start` stores `core_rows` = the sorted ids `ENF.core_row_of` gives for the target's checks ([] when none) on the ticket's row, and `strategy.changes` (step 10) carries the field. `test_a_change_on_a_pinned_measure_must_be_an_experiment` gains the clause: the same change sent as class C starts, and its row lists the pinned row.

CHANGE 9 (step 8 items 3 and 5; K4 does not count "the next weekly reading". Read in `risk.run`: the clear is ONE "judged" row for the whole watch id, so "the last judged row of that kind" never exists for a measure, and a measure that fired once in March would be undone at its first firing in June; and `run`'s `seen` reads the point alone for these rows). Three edits:
REPLACE in lines 738-739: `seen_before` = the `watch` rows of key "drift" and this `kind` written since the last "judged" row of that kind.
WITH: `seen_before` = the number of ISO weeks immediately before this one, with no gap, that each hold a `watch` row of key "drift" and this `kind` (0 when last week holds none): the confirming reading is the NEXT weekly reading, never an old one.
REPLACE in line 733: fires); one firing finding a measure, `kind` "drift_<id>".
WITH: fires); one firing finding a measure, `kind` "drift_<id>", point `<id>|<ISO week>` (with the week alone as the point a measure that starts to fire on a later day of a week in which another already has its row would be skipped: `run`'s `seen` reads the point). The all-clear finding's point is the ISO week.
REPLACE in line 757: `test_the_first_firing_reading_only_speaks` (week 1 firing: one line, no undo)
WITH: `test_the_first_firing_reading_only_speaks` (week 1 firing: one line, no undo; LAST CLAUSE: firing in week 1, quiet in week 2, firing again in week 5: week 5 only speaks)

CHANGE 10 (step 8; "one a week" in WHAT and in the matrix row, his "one at a time" in item 146 (4): `run` calls the act once for EACH firing finding, so slop and likeness - which move together - undo two changes in one week and nobody can tell which undo helped). Four edits:
AFTER line 747:
   ONE UNDO A WEEK ACROSS ALL MEASURES (his words: "one at a time"): K5 - `undone_this_week` = the engine holds an undo whose reason starts "drift:" made inside this ISO week; then the act undoes nothing more and its line ends "One change a week: the next reading decides the next."
AFTER line 756 (K4):
K5 (`_act_drift`) `if undone_this_week: return _say_drift(f, None, now)`
In the TESTS of step 8, after `test_inside_the_band_nothing_is_undone`;: `test_two_measures_firing_undo_one_change_a_week` (slop and likeness both at their second firing week, three verified changes: exactly ONE undo, two lines);
AND a break after B030: - V4c-B061 `org/risk.py:_act_drift` FIND `if undone_this_week: return _say_drift(f, None, now)` REPLACE `if False: return _say_drift(f, None, now)` - must fail `test_two_measures_firing_undo_one_change_a_week`.

CHANGE 11 (step 12 item 4; read in `risk.run`: a memo's `dedupe_key` is `f"risk|{w['id']}"` and a non-firing finding resolves EVERY live memo of that key. One watch row "register" carries up to 30 risks: the second firing risk's memo is deduped against the first's - its department never hears - and any quiet risk closes the firing risk's memo): REPLACE in line 955: A firing warning opens its
WITH: ONE MEMO A RISK: every finding of `register_watch`, firing or not, carries `"sub"` = the risk's id, and in `risk.run` the memo's `dedupe_key` and the clear's search both become `f"risk|{w['id']}" + (f"|{f['sub']}" if f.get("sub") else "")` - the rows of today carry no `sub` and run as they do (step 8's `test_the_four_older_watch_rows_run_as_before`). Test `test_two_risks_get_two_memos_and_one_clears_alone` joins this step's list (two risks of two departments firing: one memo to each; the first quiet again: its memo alone is closed). A firing warning opens its

CHANGE 12 (step 12 item 3; `again` has no end - K2 passes on every day an event holds - and the cost line counts one call). Four edits:
REPLACE in line 945: and once more (`again`) after a
WITH: and once more, never a third (`again` = one of the three events named here happened in this month AND the dated cell `PREMORTEM_AGAIN_MONTH` is not `mk`; that cell is written when the second reading runs), after a
REPLACE in line 965: `PREMORTEM_MONTH` (auto);
WITH: `PREMORTEM_MONTH`, `PREMORTEM_AGAIN_MONTH` (auto);
REPLACE in lines 989 and 1372 (the same text, twice): 1 a month x `PREMORTEM_EST_INR` 20
WITH: at most 2 a month (1 without one of its three events) x `PREMORTEM_EST_INR` 20
In line 974 the test `test_one_premortem_a_month_and_one_after_a_failed_month` gains: (and a third call in the month is never made).

CHANGE 13 (DOUBT 1's ruling; step 12 item 5 and K4. V4b's door refuses the four daily roles at `BUDGET_MAINT_RESERVE_INR`; a constant keep of Rs 40 is read once, at the moment of the reading: a pre-mortem and an audit on day 1 leave Rs 55 for a month of daily roles, and whatever they need above it the daily brief is refused before the month ends - the monthly reading took it. The matrix row promises the opposite). Five edits:
REPLACE in line 960: still holds `ORG_KEEP_FOR_DAILY_INR` (40) for the four daily roles.
WITH: still holds what the four daily roles need for the days left: `used` = `CG.uncapped_month(now)`; `daily` = (`used` less this month's `Cost_Log` rows of roles "premortem" and "auditor") / the day of the month; `days_left` = the days of the month after today; the keep is the LARGER of `ORG_KEEP_FOR_DAILY_INR` (40) and `daily * days_left`.
REPLACE line 971 whole: K4 (`monthly_room`) `return CG.uncapped_month(now) + est + S("ORG_KEEP_FOR_DAILY_INR", float) <= S("BUDGET_MAINT_RESERVE_INR", float)`
WITH: K4 (`monthly_room`) `return used + est + max(S("ORG_KEEP_FOR_DAILY_INR", float), daily * days_left) <= S("BUDGET_MAINT_RESERVE_INR", float)`
REPLACE in lines 976-977: (Rs 50 used of the reserve's 100, estimate 20, keep 40: not run and said; Rs 30 used: run)
WITH: (on day 20 of a 30-day month: Rs 50 used of the reserve's 100, estimate 20, keep 40: not run and said; Rs 30 used: run; LAST CLAUSE: on day 10, Rs 30 used - Rs 3 a day, Rs 60 for the 20 days left: not run, though the constant keep alone would allow it)
REPLACE in line 985 (B043): FIND ` + S("ORG_KEEP_FOR_DAILY_INR", float) <= ` REPLACE ` <= `
WITH: FIND `max(S("ORG_KEEP_FOR_DAILY_INR", float), daily * days_left)` REPLACE `S("ORG_KEEP_FOR_DAILY_INR", float)`  (it must fail the same test, on its last clause)
REPLACE in line 1388: only while Rs 40 of it stays for the daily roles
WITH: only while what the daily roles need for the days left (never under Rs 40) stays

CHANGE 14 (step 12, break B042: `st.rows(...)` is a name neither this file nor `risk.py` gives; a break that fails by `AttributeError` proves nothing): REPLACE in line 984: for r in st.rows("Decisions")])
WITH: for r in _rows(st)])

CHANGE 15 (step 13 item 2 and K2; read in the code: `models._family(x)` returns `x` only when it is one of ("opus", "sonnet", "haiku", "fable"), else "sonnet"; `last_call()` holds `role` - the chain role that answered - and `model`, the id ("claude-opus-...", "fake-opus"). With "the model" both sides of K2 are "sonnet": EVERY audit is void and two paid calls a month buy nothing, for good. And the opus chain loses its opus entry while `governor.opus_allowed()` is False, so a void can be known before it is bought). Two edits:
REPLACE in line 1009: the call `used` = the model of `models.last_call()` and `ceo` = the first model of the chain of `route("strategy")`;
WITH: the call `used` = `models.last_call().get("role")` (the chain role that answered: "opus", "sonnet" - NEVER its `model` id: `_family` of an id is always "sonnet") and `ceo` = the chain role of the first entry of the chain of `route("strategy")`;
AFTER line 1012:
   NO VOID IS BOUGHT KNOWINGLY: before the call, when `governor.opus_allowed()` is False, no call is made, the brief says "the audit waits: only the CEO's own model family may be used now", and it is tried on a later day. `test_an_audit_answered_by_the_ceos_own_model_is_void` gains two clauses: an answer whose `last_call` role is "opus" is NOT void; with `opus_allowed` planted False no call is counted.

CHANGE 16 (step 15 item 4 (c); "at 100 pairs" while a card holds 30 at the start, and which score is not said): REPLACE in line 1142: at 100 pairs within `EXAM_SWAP_MARGIN` (3) points of the present chain
WITH: - only for a card that holds 100 live pairs (with fewer no call is made and the hunt's line says "the <card> set is too small to compare chains: N of 100") - whose `score_code_pct` is within `EXAM_SWAP_MARGIN` (3) points of the present chain's on the same pairs
In line 1155 the test `test_a_cheaper_judge_needs_the_exam_and_an_arm` gains: (a card of 30 pairs: no call, and the line says so).

CHANGE 17 (step 16 items 2 and 3; (a) K3 trusts a `source_url` the MODEL names: a claim read on a drop or an outlier note can borrow an official host, so "a dated official source" is not enforced; (b) a page longer than 2,000 sentences has every sentence past the kept hashes "new" again each week and buys a call each week). Three edits:
REPLACE in line 1190: with `what`, `source_url`, `source_date`, `claim`.
WITH: with `what`, `source_date`, `claim`; `source_url` is SET BY CODE to the address the change's sentences came from (the model's own value is overwritten), and a `source_date` that `datetime.date.fromisoformat` does not parse is emptied by code.
REPLACE in line 1186: at most 40, which are what the model reads.
WITH: at most 40, which are what the model reads. A page of more than 2,000 sentences is read on its first 2,000 only (`sents = sents[:2000]` before K2).
In line 1212 the test `test_more_reach_needs_a_dated_official_source_or_our_own_result` gains: (a change read on an address outside `FEATURE_OFFICIAL_HOSTS` whose answer names youtube.com as its source: unconfirmed).

CHANGE 18 (step 11 item 6; the file named is not in the handoff folder's root - found by me at NOTES\LAUNCH_MAX_16NOV.md - and which words go to which mission is left to the typist): REPLACE in line 906: `LAUNCH_MAX_16NOV.md`, section B-ORG, only)
WITH: `NOTES\LAUNCH_MAX_16NOV.md`, the lines `grep -n "B-ORG"` finds, only; a line of it that names no department is added to no mission and is listed in TYPED)

CHANGE 19 (step 18 item 2; the grep it orders cannot find V4c's own readers of a line's days: they read `finance.lines` and name none of the three cells): REPLACE in line 1298: same way (at HEAD: `governor.py` 141).
WITH: same way (at HEAD: `governor.py` 141) - AND V4c's own readers of a line's days, typed before this step: `finance.wide_rows` and `finance.wide_room` (step 2), `finance.expiring` (step 15) and `doctor._in_line` (step 4: the row's `line` and the open line's `until` are compared as `_day(...)`). `test_a_day_typed_without_its_zero_is_the_same_day` gains the clause: a line typed "2026-12-1" and a `CRD` row on 5 December - the row is in `wide_rows` and in `wide_cover`.

CHANGE 20 (step 18 item 3; for a window that is too LONG the line tells him to retype a day that is typed right): REPLACE in line 1305: is typed as YYYY-MM-DD."
WITH: is typed as YYYY-MM-DD." - for K3's issue the second sentence is instead "The credit's lane is closed. If this credit really runs longer, raise CREDIT_WINDOW_MAX_D."
In line 1323 the test `test_a_window_longer_than_a_cycle_is_closed_and_said` gains: (its line names CREDIT_WINDOW_MAX_D and asks for no day).

CHANGE 21 (3.P; the part of issue 238's clause 2 that code cannot see is left open silently): AFTER line 1475:
7. A credit window typed as two VALID but wrong days inside 35 days cannot be seen by code: the cover `watch` held from it stays for that month (it is never lowered), bound by V4's breaker `CREDIT_COVER_MONTH_MAX_INR` (Rs 3,300). Step 18 closes only what code can see (no day, the ends crossed, longer than a cycle).

CHANGE 22 (the count, after CHANGES 1 and 10 add V4c-B060 and V4c-B061): REPLACE in lines 167 and 1345: BREAKS SHARE: 63
WITH: BREAKS SHARE: 65
and in lines 172-173 "59 breaks with ids V4c-B001 to V4c-B059" becomes "61 breaks with ids V4c-B001 to V4c-B061 (B060 stands in step 2, B061 in step 8)" and "all 63" becomes "all 65"; in 3.B the row of step 2 reads "V4c-B004 to B008, B060 | 6", the row of step 8 "V4c-B027 to B030, B061 | 5", line 1357 "Section 1: 20. Section 2: 21. Section 3: 20. The miss: 4. In all 65."; the END line's "63 breaks" becomes "65 breaks".

THE TEN QUESTIONS OF 5.4
1. Does every part serve a viewer or the scoreboard? YES - the doctor, the exams and exploration act on the script and the premise; the core, the drift watch and the feature watch protect payability; the treasury and the advice are his money said plainly. The register's seed rows (step 12 item 1) are the nearest to bookkeeping; they cost no call.
2. Does it honour his words? Items 146 and 147 read by me in 02: the twelve rows are his list in his order, the seven drift measures are his seven, the screen is his two screens. FORGOTTEN: "Every decision ... lists the pinned rows it touches" (CHANGE 8). NOT CHECKED BY ME against 02: items 117, 121, 122, 138, 139, 151, 154, 157, 158, 160 - they stand on the designer's quotes from the fragments.
3. Is every rule enforceable as written? NO in six places: CHANGES 2, 3, 5, 9, 12, 16 (a count or a name the typist would have to choose).
4. Does a cheap model judge taste, or a model's opinion gate a video? NO - an exam gates a lane, the blind pair only picks between two scripts that passed the same code checks, the Board's one question gates a knowledge item, never a video.
5. Finished file; both kinds of measured pairs before a limit? NO measured pair stands behind `EXAM_PASS_PCT` 80, the five drift bands, `DOCTOR_MIN_WINS`, `EXPLORE_MIN_USED`, `DEPT_LINE_BAND_PCT` - each is said as a starting value (3.H, 3.P lines 1-3). Accepted as said; none of them gates a video.
6. Is every paid call a line inside Rs 5,000? NOT YET: CHANGES 1, 6, 12, 13, 15 (a call that is never made, a call with no line, a line that counts one of two, a keep that does not keep, a void bought for good).
7. Does it reuse what exists? YES - the watch book, the engine's rollback, the Palace's priority 3, `Cost_Log`; the one new carrier is the `CRD` door.
8. Older pins named? YES in 3.N (lever count 95 twice, 17 departments, the reminder mails, the card of test_v94a, V4's `ORG_BUILDS_ON` test). NOT KNOWN to the designer or to me: the pins V4b's and DRAWN-b's patches add.
9. The worst video still possible: a doctored line with a vivid unsourced claim in plain words that wins the blind pair. Held only if the call site stands before the fact gates: the typist must SHOW that order in TYPED, and the code reviewer must look for it first.
10. What only reality answers: 3.P's six lines, and the seventh of CHANGE 21.

SAID, NOT REQUIRED
- Step 6: the Council may set priority 3 too (`palace.py` 435, 512), so its items are pinned, uncounted and never expire; `CORE_PIN_EST_INR` 7 knows 1,200 tokens only and `playbook_issues` only says so.
- Step 2: `ask` raises "monthly budget cap reached" before a `CRD` call when HIS cap is reached - the credit then lapses though no rupee of his is at stake; and with `opus_allowed()` False the doctor is read by a backup model: the `Doctor` and `Exams` rows should hold `last_call()["role"]`.
- Step 3's WHY line: the gate reads the code-planted pairs only - 20 of 30 at the start (four of six flaws), a standard error of 8.9 points, not 7.3.
- Step 14: `finance.value` counts the exams' cost though the credit paid it; an exam "changes" nothing by its nature and will be slowed after 28 days (harmless after CHANGE 4).
- Step 18 item 4: a memo the store can never write moves the mark back every day for good, with no word; a count in `FINANCE_PENDING` and one log line after three tries would say it.
- Step 7 item 4 with 4 or 5 long videos a month: nearly every change of D4, D14, D2 and D8 becomes an arm with a holdout and may take months to read. It is his order (item 147); it deserves a hypothesis line in 3.H.
- Rule (v) says a matrix row is "appended"; R4-30 left the row's place to the record. One of the two words should go.

LOST REVIEW CHANGES 10 TO 43 - WHAT RESTS ONLY ON THE DESIGNER'S READING
- Rounds 2 and 3 (CHANGES 10-23, 26-29): nothing survives; I could check none. Round 1 itself did not check the code behind steps 6-17. So steps 6, 8, 10, 11 and 13 carry no surviving review line at all, and steps 9, 14, 15 only the ones named in the design (R4-32, 33; R1-c7; R1-c6, R4-34, 35). What I checked of them in the code today is listed at the top; the rest of their code facts (`levers.check`, `execute._start` / `_judge` / `_verify_build`, `schemas`, `governor.rollover_month`, `contract.FEATURES` ids of the CORE map) is the designer's reading of 1.3 and each step's TO VERIFY.
- R4-36 (step 12 item 5, the money of the pre-mortem and the auditor): text and R1's revision lost; the designer's reading, ruled above with CHANGE 13.
- R4-37 (step 17 item 4, the words "until B-ORG"): R1's ruling lost; read together with R4-24.
- R4-39 (step 6: "the cut moves into step 6") and R4-40 (step 7 item 5, "a file of the core"): the designer's reading; round 4's own fragment calls 40 "my definition".
- R4-43 ("the marks sit on item 157's own words": steps 14 and 15): NOT RECOVERABLE; nothing is typed for it, and I could not check item 157.
- The rest of CHANGE 25 beyond (c) and (d) (steps 16 and 17): lost.

WHERE I ATTACKED HARDEST: (1) every road by which a `CRD` rupee could become his or a credit lane could silently never run - `models.ask` read line by line (CHANGE 1; the Claude-only cut confirmed); (2) the watch book's pass as built against the three rows V4c adds to it (CHANGES 9, 10, 11); (3) the monthly readings' money against V4b's door (CHANGES 12, 13, 15).
NOT DONE: nothing run; V4b's and DRAWN-b's patches not read; NOTES\LAUNCH_MAX_16NOV.md's B-ORG lines not read; NOTES\V4c_FRAGMENTS_34edits.md not read; the owner's items other than 146 and 147 not read.

END R-V4c - DONE: the form checked, round 1's nine changes and round 4's survivors found in place, the five doubts ruled, 22 changes each with exact text (every old text counted by grep), the ten questions answered; NOT DONE: as listed in the line above.

## REVIEW_V4c_2.md - V4c, round 2 (word for word)

VERDICT: APPROVED
REVIEW OF NOTES\DESIGN_V4c.md, ROUND 2 (row R-V4c-2 of SUNDAY_PLAN_29NOV.md 6c line 3; DESIGN REVIEWER, Fable 5.2 High; I did not write this design). Written 2026-11-26 19:50 UTC (`date -u`, read in the same step).
THE QUESTION OF THE ROW: is every numbered change of NOTES\REVIEW_V4c.md (22 changes = 51 edits) now in the design word for word and in a sound place. ANSWER: YES, all 51. No change is required; two tidies are offered below and are NOT required.
WHAT I READ: NOTES\FOLD_2_REPORT.md whole (106 lines); NOTES\REVIEW_V4c.md whole (168 lines); NOTES\NOTES_REVIEWER_V4c.md; of the design ONLY the landing lines of the 51 edits and a few lines round each (never whole); the head of `proving/breaks.py` (lines 1-14 and its `def` lines) for doubt 1. Nothing run: no test, no python, no code of the repo read.
THE FILE REVIEWED: 1,528 lines, 180,634 bytes, sha256 470ecd44e78c44545da9dd71d1bdb64867787e9e21e0bde6f7bf64d81f61f7a0 - computed by me on disk; it is the report's last V4c hash. No CR in the file (counted).

HOW "WORD FOR WORD" WAS CHECKED (by script, grep -c -F of the review's own line against the design; the text was cut from REVIEW_V4c.md by line number, never retyped)
- The 29 WITH texts (review lines 22, 31, 33, 36, 40, 42, 45, 49, 61, 63, 65, 76, 80, 82, 84, 89, 91, 93, 95, 97, 100, 104, 109, 114, 116, 120, 123, 126, 133): each stands in the design exactly once; the two the review orders twice (line 84: design 996 and 1380; line 133: design 167 and 1353) stand twice.
- The 9 whole-line inserts (review lines 24, 26, 51, 54, 57, 69, 71, 106, 130): each once, at design 343, 350, 496, 546, 680, 753, 763, 1020, 1484.
- The two new breaks (review 27, 73): once each, design 375 (V4c-B060) and 779 (V4c-B061). The new test of 10.3 (review 72): once, design 766.
- The four "gains" clauses (review 85, 110, 117, 127): once each, design 982, 1164, 1220, 1332.
- Change 22's seven short texts: each new text is in (167, 172, 173, 1353, 1357, 1363, 1365, 1528); "BREAKS SHARE: 63", "59 breaks with ids", "all 63", "63 breaks": 0 left.
- The 29 OLD texts: 24 are gone (count 0). Five still count 1 only because the new text begins with the old one (changes 1.1, 5.1, 11.1, 17.2, 20.1) - as the review wrote them.
- Break lines in the design: 65, 65 distinct ids. 3.B added by me: 3+6+3+4+4 = 20; 3+4+5+3+3+3 = 21; 4+3+4+3+3+3 = 20; 4; in all 65.

HOW "A SOUND PLACE" WAS CHECKED (read by eye at each landing line)
- Change 1: the sentence closes item 8 (316); K7 follows K6 (343); the test follows `test_a_credit_only_call_never_falls_back_off_claude` (350); B060 follows B008's two lines and stands before SWITCH (375). The break's FIND is part of K7's own line and the test's source scan loses its text when the break is planted.
- Changes 2 to 8: each inside the sentence or item the review names (324, 559, 328, 414, 435, 460, 471, 496 before BREAKS, 546 before KEY LINES, 680 before item 5).
- Changes 9 and 10: 739 and 744 read as one rule with K4 (762); the K5 paragraph ends item 5 (753), K5 follows K4 (763), the new test follows `test_inside_the_band_nothing_is_undone`; (766), B061 follows B030's two lines (779).
- Changes 11 to 14: 963, 953, 973, 996 and 1380, 982, 968, 979 (K4 agrees with item 5's words and with the test's last clause: 30 + 20 + 60 = 110 over 100, while 30 + 20 + 40 = 90 would pass - so B043 is caught by that clause), 984, 992, 1396, 991.
- Changes 15 to 21: 1016, 1020 (ends item 2, before item 3), 1150, 1164, 1198, 1194, 1220, 914, 1306, 1313, 1332, 1484 (3.P's line 7, after line 6).

THE FOLDER'S DOUBTS, RULED
1. CHANGE 13.4, break B043 (design 992-993): NO TOOL TAKES THE WORDS IN. `proving/breaks.py` does not read the design: its list is `proving/breaks/<batch>.json`, typed by the builder, with the fields "find" and "replace" (its lines 4-6). In the design the two texts are bounded by their backticks, and the bracketed words stand outside them. STANDS AS FOLDED. For the typist's json: "replace" is `S("ORG_KEEP_FOR_DAILY_INR", float)` and nothing more. NOT REQUIRED tidy, exact: REPLACE in line 992 the text "`  (it must fail the same test, on its last clause) - must fail" WITH "` - must fail, on its last clause," (the test's name on line 993 stays).
2. CHANGE 20.1 (design 1313): the sentence stands inside the sketched call, between the message's closing quote and `, ..., dedupe_key=`. STANDS AS FOLDED: the call is a sketch (it holds `...` itself), the sentence can be read one way only - for K3's issue the message is "<the words> The credit's lane is closed. If this credit really runs longer, raise CREDIT_WINDOW_MAX_D." - and a wrong typing is red on change 20.2's clause ("names CREDIT_WINDOW_MAX_D and asks for no day"). NOT REQUIRED tidy: none given; moving it would need a second sentence of new text.
3. THE FOUR "GAINS" CLAUSES (12.4 at 982, 16.2 at 1164, 17.3 at 1220, 20.2 at 1332): each stands after its test's name or after the end of that test's own bracket, in front of the test's `;`, without the review sentence's full stop. That is the place meant. STANDS.
4. CHANGE 17.3's ANCHOR IN THE 3.W ROW (design 1447): LEFT ALONE IS RIGHT. That row lists test names only, with no clause for any test; the review named line 1212 alone.
5. Changes 1.4, 10.3, 10.4, 9.1 and 13.3 (the report's points 3 to 5): the places are the ones meant; the two joined lines lost no word (both new texts count once).

RULINGS_U1b PART 3 (a line, from the report, not a review): the report shows its six edits as nine rows (1a, 1b, 2, 3, 4, 5a, 5b, 5c, 6), all APPLIED, text outside PART 3 unchanged; the file on disk has the report's last hash d8f0016e7643604a60786f256467b380e39334a47fb34d0befa0a6812c31e88f and 269 lines (both read by me). I did not read the edits' text.

SAID, NOT REQUIRED
- Three tests "join this step's list" inside an item's text and are not in their step's TESTS line: `test_a_script_is_read_by_the_doctor_once` (460), `test_a_lane_shut_by_its_own_gate_says_why` (546), `test_two_risks_get_two_memos_and_one_clears_alone` (963); `test_every_doctor_call_is_credit_only` stands as a line of its own after the TESTS paragraph (496). The review ordered it so; the typist must not miss them, and the code reviewer should count them.
- Item 3 of step 8 still opens "fixed point = the ISO week"; the firing finding's point is `<id>|<ISO week>` four lines on (739). The later words rule.

NOT DONE: the design was not read again outside the landing lines, so round 1's review stands for everything else; the "SAID, NOT REQUIRED" lines of REVIEW_V4c.md were not ordered and are not in; NOTES\DESIGN_DRAWN-b.md line 194 is not this row's (its hash on disk is the report's); nothing was run.

END R-V4c-2 - DONE: 51 of 51 edits found word for word and in a sound place, the five doubts ruled, the rulings file's hash confirmed; NOT DONE: as listed in the line above.

## REVIEW_V5.md - V5, round 1 (word for word)

VERDICT: CHANGES REQUIRED
REVIEW_V5 - row R-V5, design reviewer (Fable 5.2, High), 27 Nov 2026. Reviewed: N\DESIGN_V5.md against N\PACK_V5.md (lines 1-55) and N\PACK_CHECKLISTS.md 5.4.
THE REVIEW IS WHOLE NOW (27 Nov 2026): a second job read the rest - see "ROUND 1, PART 2" at the end; fifteen changes in all (1-6 here,
7-15 there); the verdict in line 1 is the verdict of the whole review. What follows in this paragraph is part 1's own record, kept as written.
PART 1 WAS PARTIAL: the context cap (120k) was reached. READ AND JUDGED line by line: the head (1-33), 1.5 (171-200), Step 2
(202-232), 3.0 and its table (233-293), step 7's key lines (856-863), STEP 8 (900-968), STEPS 10, 11, 12 (1018-1157), 3.H, 3.P, CHOICES
(1265-1314). NOT READ: 1.1-1.4 (34-170, only the addresses counted), 3.A (294-405), steps 1-6 (406-793), step 7's body (794-855, 864-899),
step 9 (970-1017), step 13 (1159-1186), 3.B, 3.M, 3.N, 3.W (1187-1264). N\HANDOVER_R-V5.md names the next part. The six changes below stand by
themselves; the unread parts may add more. Code read to check them: similarity.py 21-34, room.py 346-351, contract.py 110, strategy.py 614-639,
show.py 203-207 and 244-275, fakes.py 9-15, reviews/V4_audit.md line 14.

THE FORM (role card): Step 1 holds 9 https addresses (lines 39-82) - yes. Step 2 holds 4 lettered designs (A-D) and the word ORIGINAL (line
214) - yes. `DEPENDS ON: V4b, V4c` (234) and `BREAKS SHARE: 66` (235) - yes; 54 + 12 = 66 as the memo counts (table 3.B not read).

NUMBERED CHANGES (each with the exact text)

1. STEP 11 (miss 275) GIVES A NEW MEASURE A HOLDING LIMIT WITH NO MEASURED PAIR (5.4 question 5; the repo's own rule "set from BOTH kinds of
   measured pairs"). `LOOK_SIMILAR_MAX` 0.6 and `NEAR` 6 were never measured on a real film; the check is N/A in fake mode, so no test, rehearsal
   or sweep ever sees real pictures; it acts "from the first video" at the FINAL gate, after the film's money is spent; and this show has a fixed
   cast, kit templates and a recurring set, on an 8 x 8 mean hash. It could hold every film after the first. The memo must:
   a. Step 11 typing point 7, add: "`LOOK_HOLD_ON` "FALSE" - "v12 V5: a film over LOOK_SIMILAR_MAX is HELD [FALSE = the share is measured,
      stored and said in the check's words and nothing is held; set TRUE at the pilot once both kinds of pairs are measured on real films
      (3.P, P3)]"."
   b. K4 becomes: `if best > S("LOOK_SIMILAR_MAX", float) and S("LOOK_HOLD_ON", bool): return FAIL, f"{best:.0%} of its pictures are near-copies of {who}'s (limit {S('LOOK_SIMILAR_MAX', float):.0%})"`
      and a new K5 directly after it: `if best > S("LOOK_SIMILAR_MAX", float): return PASS, f"MEASURED, NOT HELD: {best:.0%} of its pictures are near-copies of {who}'s (the limit is set from real films first)"`.
   c. TESTS: `test_a_film_whose_pictures_are_mostly_an_earlier_films_is_held` sets `LOOK_HOLD_ON` TRUE; add
      `test_before_the_pairs_are_measured_the_share_is_said_and_nothing_is_held`. K3 (a guard that could not look) stays a FAIL.
   d. V5M-B007 FIND becomes `if best > S("LOOK_SIMILAR_MAX", float) and S("LOOK_HOLD_ON", bool): return FAIL,` REPLACE `if False: return FAIL,`.
   e. The 3.0 table, row 11, switch cell: "`LOOK_GUARD_ON` (TRUE), `LOOK_HOLD_ON` (FALSE)". The MATRIX ROW: after "is held" insert "once
      LOOK_HOLD_ON is TRUE (before the pairs are measured the share is measured, stored and said)".
   f. 3.P, P3, add: "`LOOK_HOLD_ON` is set TRUE at the pilot when the stored shares of the first ten real films are read, with a known-bad
      pair (one film against its own second render under another id) and the known-good pairs (ten different films) on the two sides of the bar."
   g. ACTS AT THE LAUNCH (291): "step 11 MEASURES from the first video and HOLDS from the pilot's line P3."
   Nothing is cut by this: the comparison, the fingerprint and the check are built whole; only the hold waits for its measurement.

2. STEP 12 (miss 307), K2 CAN NEVER FAIL ON A PLAN THAT CAME THROUGH `show.validate` (5.4 question 3). show.py 264-269 as built already makes
   the meter agree with the verdict by ADDING a closing swing `{"after": "verdict", ...}` that stands on no exhibit. So a verdict against the
   exhibits' own swings passes K2, K1 and K3. The pack's words are "Rosa's verdict follows the evidence ledger, a code check". The memo must:
   a. K2 becomes: `if _winner_of(meter_total(on)) != win: p.append(f"the verdict says {win} and the exhibits' swings say {_winner_of(meter_total(on))}")`
      (`on` = the swings whose `after` is an exhibit's id, as typing point 2 already defines it).
   b. V5M-B009 FIND becomes `if _winner_of(meter_total(on)) != win:` REPLACE `if False:`.
   c. Add the test `test_a_verdict_mended_by_a_closing_swing_on_no_exhibit_fails` (a plan put through `show.validate` first).
   d. TO VERIFY of step 12: delete "(what it already repairs between the meter and the verdict - if it already forces the winner to follow
      the meter, K2 stays as the check of that repair)" and write: "show.py 264-269 adds a closing swing after "verdict"; K2 counts exhibits'
      swings only, so that swing cannot carry a verdict."
   e. 3.P gains: "P6 How often a real writer's trial plan fails `evidence_first` at the script gate (before any picture money)."

3. STEP 12, typing point 4, CHANGES THE FAKE TRIAL PLAN FOR EVERY TEST, SWITCH ON OR OFF, while the TO VERIFY says the older tests "run with the
   switch off" - the switch does not reach the fake. Write, as step 8 does for `POLICY`: "the second exhibit, the two `meter_swings` and the
   new `verdict` are given only when `S("EVIDENCE_FIRST_ON", bool)`; with it FALSE the fake plan is as built, byte for byte." Add the test
   `test_the_fake_plan_is_as_built_with_the_switch_off`.

4. STEP 8 (miss 257): A PATTERN IS LOST FOR GOOD ON A DAY THE PALACE HAS NO READING. `strategy.file` 617-618 returns the old row for a known id
   before it looks at anything, so a candidate once "refused: no policy reading" is never filed later. A pattern costs five to eight weeks and
   there are 13 trial slots a year. The memo must:
   a. Step 8 typing point 1, add: "`pr = policy_reading(st, now)`; when `pr` is {} `tested` files NOTHING for that memo and logs
      `"observatory: no policy reading in the Palace - the pattern waits"` (WARN); the candidate is filed on the first run a reading
      exists. `file` never looks again at an id it once refused (617-618), so a refusal here would lose the pattern."
   b. New key line K8 (`tested`) `if not pr: log("observatory: no policy reading in the Palace - the pattern waits", "WARN"); continue`
   c. The test `test_with_no_reading_in_the_palace_the_observatorys_candidate_is_refused_not_filed` is renamed
      `test_with_no_reading_in_the_palace_the_pattern_waits_and_is_filed_when_one_exists` (two runs: nothing, then one filed row).
   d. One break more: "V5-B055 `observatory.py:tested` FIND `if not pr: log(` REPLACE `if False: log(` - must fail that test"; BREAKS SHARE
      becomes 67 in lines 235, 239-240 and the head of 3.B (or the designer drops another break and says which; never an uncounted one).

5. STEP 10 (miss 194) RESTS ON A FACT NOBODY READ: that `store().rows` RAISES when a tab cannot be read. If the store answers [] itself, K1
   changes nothing in production and only the planted test is green. TO VERIFY of step 10, add: "that `store().rows("Script_Fingerprints")`
   RAISES on a failed read in the real store and answers [] only for a tab that is read and empty (the first film must pass); if it
   swallows the failure, write a DESIGN QUESTION in TYPED and the step waits." The same line goes into step 11's TO VERIFY for
   `Look_Fingerprints`.

6. THE GAP BETWEEN THE LAUNCH AND THE PILOT IS NOT SAID. `OBS_LAB_ENDS_ON` is TRUE and `OBSERVATORY_ON` is FALSE by default: from the first
   video until line P1 is read, NOTHING watches an outside hit. ACTS AT THE LAUNCH (291-292), add: "From the launch until P1 the Outlier Lab
   has ended and the Observatory is off: nothing watches outside hits; technique knowledge comes from D2's weekly web research only. This is
   the stricter policy reading (O5) and costs Rs 0; `OBS_LAB_ENDS_ON` FALSE brings the lab back." (CHOICE 5 is accepted; the silence is not.)

THE DESIGNER'S DOUBTS, RULED
- Sources 1-7 read from the research pack's record, one opened: ACCEPTED. The finding job is the plan's own road (10.3) and no threshold
  rests on a web page alone - every one is a starting value in P3. Not checked by me: the dates in lines 36-84.
- The lost "ONE LINE" for F11, written again: ACCEPTED. V4_audit.md line 14 asks "`policy` = {url, date, the sentence relied on}, checked as
  `sources` is"; K5 and K6 do exactly that (strategy.py 619 checks `sources` the same way). Known limit, to say in 3.H: the reading is the
  Palace's newest official policy rule, the same for every candidate - it proves a page was read, not that the sentence fits the pattern;
  a model judging the fit would be an opinion gating (5.4 question 4), so it is right not to build it.
- The sheet (22 / 42), the aspect table (62), the ceiling (6, 7 wide), the thresholds, all re-made: ACCEPTED AS STARTING VALUES. The bar's
  arithmetic holds as typed: K3 is one-sided, 0.5 ** 10 * 42 = 0.041 <= 0.05 and the stop at 51 is right (52 gives 0.0508). 3.A itself not read.
- TO VERIFY places (tools/rehearsal.py, tools/sweep.py, V4b's and V4c's patches): ACCEPTED as lookups under rule (xi). `show.validate` after
  262 was NOT a lookup - it decided K2 (change 2). Steps 9 and 13 not read: their TO VERIFY lines are not ruled here.
- The Palace list of adopted features handed to B8 (O1): ACCEPTED - `palace.START` bars D2 at this stack; the rule handed over is exact. It
  must reach B8's brief (F-B8 reads 3.H O1); the coordinator's row, not this memo.
- `OBSERVATORY_ON` FALSE until P1: ACCEPTED, with change 6.

5.4, THE TEN QUESTIONS (for the parts read; "not judged" where the part was not read)
1. Viewer or scoreboard: yes for steps 8, 10, 11, 12 (never the same video twice; a verdict that follows evidence; a trial he is told of).
2. Owner's words: items 49, 146, 19, 65, 238 honoured in the parts read; nothing cut. Steps 1-7, 9 not judged.
3. Enforceable: NO at two places - K2 of step 12 (change 2) and step 10's unread fact (change 5).
4. Taste by a cheap model: no - every verdict read is arithmetic or a shape check.
5. Finished file, measured pairs: NO - step 11's limit has no pair (change 1). The Observatory's thresholds are levers named in P3.
6. Money: steps 8, 10, 11, 12 add no paid call (said in each COST LINE). 3.M not judged.
7. Reuse: yes - `strategy.file`, `rnd.source_type`, `breakout._frames`, `show.validate`'s plan, `contract.p_similarity` as built.
8. Older pins: steps 8, 11, 12 name theirs; change 3 is one that was missed. 3.N not judged.
9. Worst video still let through: a film whose verdict contradicts its own exhibits (until change 2); a film that looks like the last
   one (until P3 turns the hold on - measured and said meanwhile).
10. Reality: P1-P5 are written; P6 is added by change 2.

ROUND 1, PART 2 - the rest of the memo (row R-V5 continued; a fresh design reviewer, Fable 5.2, High; 27 Nov 2026)
READ AND JUDGED line by line: N\DESIGN_V5.md 294-405 (3.A), 406-588 (steps 1-4), 589-899 (steps 5, 6, 7 whole), 970-1017 (step 9), 1159-1186
(step 13), 1187-1264 (3.B, 3.M, 3.N, 3.W); PACK_V5.md 1-55; 5.4. The dates of 1.1 by search only: lines 40-73 carry eleven dated lines (15 Jul
2025 to 16 Nov 2026) - at least five dated sources, yes; the pages themselves were not opened by me. Code read: rnd.py 278-291 (`refresh`),
strategy.py 680-684 (`_follow`'s state words). NOT re-read: anything part 1 judged. Not run: nothing was run (no python in this job).
COUNTED AND FOUND RIGHT: TABLE A 24 rows, the 24 names of redesign 10.8 in its order, 62 checks (the row counts add to 62), five rows without
a check and each with a reason of 20+ characters; TABLE Q 22; TABLE T 42, every `aspect` and `q` exists; 3.B 21 + 33 + 12 = 66, every id of
steps 1-7, 9, 13 is in its step; the bar of step 7 by hand (10 of 10, 11 of 11, 12 of 12, 13 of 13, 13 of 14, 14 of 15 at T 42, margin 0.05);
39 watches x 2.3 = Rs 89.70; (150 - 34) / 2.3 = 50 watches; the fake week gives exactly t29 (10 of 10, 6 channels) and t18 refused (7 pairs).
`count`'s `a` is ONE direction only (hit has it, sibling has not) - part 1's note 11 is answered: the bar is right as typed.
`weak`: "running since" is V4's word for a VERIFIED ticket (strategy.py 684), so `kept` counts kept trials, not running ones - right.

NUMBERED CHANGES (each with the exact text)

7. STEP 6: THE 30 DAYS STOP BEING KEPT WHEN THE OBSERVATORY IS SWITCHED OFF, AND ARE PASSED BY UP TO SIX DAYS WHEN IT IS ON (5.4 question 3;
   3.W's first row). `purge` runs only inside `run`; `run` only when `due()`; `due()` needs `on()`. K14 asks `purge_issues` only `if OBS.on()`.
   So the one tap that stops the Observatory - what anyone does when in doubt about policy - leaves channel ids, video ids and dates on the
   tab for ever and no check fails. And with it on, a weekly purge of rows "30 or more days old" leaves a row of 29 days until day 36, while
   `purge_issues` fails `research_cadence` from day 30: either the limit is passed or a check is red for nothing. The memo must:
   a. Step 6 typing point 1, add: "`PURGE_AT = 21` with the comment "three weeks: with a weekly round and one missed week no row reaches the
      platform's 30 days"; `PURGE_DAYS` stays the limit `purge_issues` judges."
   b. Typing point 8: "whose `collected` is `PURGE_DAYS` or more old" becomes "whose `collected` is `PURGE_AT` or more old".
   c. Typing point 11, add: "BEFORE `if OBS.due()`, on EVERY research round and whatever `OBSERVATORY_ON` says: `try: OBS.purge(store(),
      now_utc())` / `except Exception as e: log(f"the Observatory's purge failed: {e}", "WARN")` - the 30 days do not stop when the
      Observatory does."
   d. K14 becomes: `p += OBS.purge_issues(st, now) + (OBS.schedule_issues(st, now) if OBS.on() else [])`
   e. TESTS, add: `test_the_purge_runs_and_is_judged_with_the_observatory_switched_off`;
      `test_a_row_is_purged_at_three_weeks_and_fails_the_check_only_at_thirty_days`.
   f. One break more: "V5-B056 `rnd.py:cadence_issues` FIND `p += OBS.purge_issues(st, now) + (` REPLACE `p += (` - must fail
      `test_an_old_row_that_still_holds_an_id_fails_the_cadence_check`". BREAKS SHARE becomes 68 with change 4's (lines 235, 239-240, 3.B).
   g. The MATRIX ROW of step 6 and 3.W's first row: "after 30 days" becomes "after 21 days (the platform's limit is 30)", and after "fails
      research_cadence" add "- purged and judged also while the Observatory is switched off".

8. WHAT OUTLIVES THE PURGE IS NOT ALL SAID, AND ONE PART OF IT LEAVES THE TAB (step 6 typing 8, step 7 typing 7; 3.W row 1). The memo's own
   standard is "a row that old which still holds a channel id, a video id or a date is a problem". But (i) step 7 writes up to six hits'
   addresses into the pattern memo's `evidence` and one into `how.value.source_url`; from there they go to tab `Memos`, to the candidate and,
   if the trial is kept, to the rule's source link - never purged, and `purge_issues` looks only at `Obs_Pairs`; (ii) kept on the row for ever:
   which sheet is the hit's (made from view counts), `small` (made from the subscriber count), `kind` (from the duration), `chan_h` and the
   row id (cut hashes of the channel id and of the hit's id). Whether the platform's 30-day rule and its rule on derived data allow each is
   exactly what P1 reads - so P1 must name each. I do not rule the policy; I rule that it is not written down. The memo must:
   a. 3.P, P1, add: "The policy line is read against EACH thing that outlives the purge: the two sheets (our watcher's answers); which sheet
      is the hit's; `small`; `kind`; `chan_h`; the row id (a cut hash of the hit's id); and, outside the tab and never purged, the hits'
      public addresses cited in a pattern memo's `evidence` and `source_url`, in its candidate and in an adopted rule's source link.
      `OBSERVATORY_ON` stays FALSE unless the reading allows each; one it does not allow is a DESIGN QUESTION before the switch moves."
   b. Step 6 WHAT, "after 30 days a pair keeps only what is ours" add: "(named one by one in 3.P, P1; a pattern memo cites up to six hits'
      public addresses and those stay in the memo)".
   c. Step 6 MATRIX ROW: "keeps only its two sheets, its label, ring and kind" becomes "keeps only its two sheets, its label, ring, kind,
      the small-channel mark and two cut hashes".

9. STEP 7, K8: `recount_ok` TRUSTS THE MARGIN THE MEMO ITSELF CARRIES. A memo with `count` = {a 6, n 10, channels 6, T 42, alpha 100, p
   0.377} recounts (0.377 x 42 <= 100): "nobody can type one" is not true as written. The memo must:
   a. Step 7 typing point 1, add: "`ALPHA_MAX = 0.2` (the top of the lever `OBS_ALPHA`'s range: a stored count is never judged by a wider margin)".
   b. K8's last term becomes: `float(c.get("p", 1)) * c.get("T", 0) <= min(float(c.get("alpha", 0)), ALPHA_MAX)`
   c. TESTS, add: `test_a_typed_count_with_a_margin_of_its_own_does_not_recount`.

10. STEP 7: THE BAR IS RIGHT FOR ONE LOOK AND THE COUNT IS LOOKED AT EVERY WEEK - NOT SAID (5.4 questions 3 and 10). Each week's run asks
    again with one or two pairs more; a trait that is pure luck gets a new chance at 10, 14, 17, ... pairs. By my hand count (not run): 0.00098
    at 10 pairs, + 0.00061 at 14, + about 0.0008 at 17 - about 0.0024 a trait by 17 pairs, times 42 about 0.10, not 0.05, and it grows with the
    months. The guards that hold are the trial itself and `weak`; the cost of a fluke is one of 13 trial slots a year. The arithmetic of K3 and
    K4 stays (the redesign asks "a clear margin (a lever)"). The memo must:
    a. 3.H, add: "The bar of step 7 is the chance of luck at ONE look. The count is read every week, so over months the chance that some
       trait passes by luck is higher than `OBS_ALPHA` (about twice by 17 pairs, by hand). A pattern is therefore a TRIAL and never a rule;
       `weak` marks the source down when its trials are dropped."
    b. 3.P, P3, add: "After the first three trials filed by the Observatory: how many were kept. If none, `OBS_ALPHA` goes down one step
       (0.05 to 0.01 would need 13 of 13) - D2's lever, the tightening direction needs nobody."
    c. Step 7 typing point 4, after "(my arithmetic; the tests pin 10, 11 and 14)" add: "This is the bar of one look - 3.H says what
       weekly looking does to it."

11. STEP 2: FOR 19 OF THE 24 ROWS THE 45-DAY LEVER MOVES NOTHING WHILE WE PUBLISH - NOT SAID (5.4 question 1; pack line 352-353). K1 counts
    any PASS or FAIL of a row's check on any film of ours as evidence, so every released film renews every row that has a check; only the five
    rows without one (A15, A18, A20, A22, A23), and a row whose checks were all "not applicable", ever ask. A PASS says our film met our bar; it
    is not news about the aspect. The design is allowed by the redesign's words ("its check ... the date of its newest evidence") and keeps D2's
    four questions a week free, so I do not order another; but a layman reading "a stale row asks for itself" would believe all 24 do. The memo must:
    a. 3.H, add: "A row with a check is renewed by every film of ours: while we publish, only the five rows without a check (and a row whose
       checks did not apply) ask their own question. What keeps the other 19 honest is step 3 (the weakest aspect against our last ten) and
       the Observatory's sheet, not the 45 days."
    b. The MATRIX ROW of step 2, after "or an answered research question about it" add "(so a row with a check stays fresh while films are made)".
    c. 3.P, add: "P7 After 45 days of publishing: which rows asked. If a row that is plainly weak on the channel never asked, the meaning of
       'evidence' in step 2, K1 is a design question for D2."
    Also for the typist (step 2, TO VERIFY, add): "`rnd.refresh` 279-291 opens an ANSWERED question again after `RESEARCH_REPEAT_DAYS`; its
    status is then "open", K2 no longer finds it, and `question` would say "We hold no evidence yet" of a row that was answered once - K2
    reads status in ("answered", "open") WHEN `asked_at` is filled, or TYPED says why not."

12. STEP 13: AT `OBS_CAP_INR` 0 THE FEATURES READING STOPS FOR EVER AND ONLY A LOG LINE SAYS SO. The cell's note says "0 = it watches
    nothing"; K2 of step 13 also empties V4c's weekly call (the owner's item 80) every week while the room is under Rs 8. The lever lets D2
    go to 0 by itself. The memo must:
    a. Step 5 typing point 10, the note of `OBS_CAP_INR`: "(0-150; 0 = it watches nothing)" becomes "(0-150; 0 = it watches nothing AND the
       weekly reading of new platform features waits - V4c)".
    b. Step 13, THE TYPING: "one log line says" becomes "one log line at WARN says"; and add: "`observatory.schedule_issues` gains, asked
       whatever `OBSERVATORY_ON` says: a problem "the features reading has waited 3 weeks or more for room under OBS_CAP_INR" when
       `room_inr()` < `S("FEATURES_EST_INR", float)` and the newest "features" row of `Cost_Log` is older than 21 days or missing while
       `FEATURE_WATCH_ON` is TRUE" - and change 7's K14 then reads `p += OBS.purge_issues(st, now) + OBS.schedule_issues(st, now)`, with
       the weekly-run problem inside `schedule_issues` under `if on():`.
    c. TESTS of step 13, add: `test_three_weeks_without_room_for_the_features_reading_fail_the_cadence_check`.
    (If V4c already fails a check when its reading has not run for three weeks, TYPED names that check and b's second half is dropped.)

13. 3.N NAMES NO PIN FOR SIX PLACES STEPS 5-9 CHANGE (5.4 question 8; this repo's older tests pin the TEXT of lines). 3.N, add:
    "- Before typing, search `tests/` for the text of each and name every pin in TYPED: the stamp's line of `rnd.cadence_issues` (K10
    replaces `"rnd.verify"` alone by a pair); `rnd.ceiling_of`'s first line (K9); `cli.research_round`'s weekly block (step 6, point 11);
    the research memo's body in `schemas.py` (two fields more); `costguard.lines`' docstring and its list of kinds (step 9: a test that
    walks every kind must not put "observatory" into a film's estimate); the scenes of `tools/rehearsal.py:run` and the keys of
    `tools/sweep.py:summary` (a test that compares the whole list). A pin that must move is moved with its reason; none is deleted."

14. STEP 3 GIVES LESS THAN THE REDESIGN'S WORDS AND DOES NOT SAY SO (pack line 354: "names its WEAKEST aspect ... and the ticket opened for
    it"). The line names a question only if one happens to be open; else "Nothing is open for it yet". I accept the reason (one question a
    film would take D2's whole week; `rnd.gaps` asks about the part that is weakest most often) - but under item 238 a narrower reading is
    written down, never silent. CHOICES, add (if no choice says it already): "CHOICE: the redesign says every film's line names 'the ticket
    opened for it'. V5 names the research question open for that aspect and says plainly when none is; it opens none per film - `rnd.gaps`
    opens one for the part that is weakest most often. Nothing is cut: every weakest aspect is named, every question that exists is named."

15. STEP 3, K4: "THE LAST 24 HOURS" ASSUMES THE BRIEF IS BUILT EXACTLY ONCE A DAY - nobody read that. If it is built later than 24 hours
    after a score, that film's line is never written; if twice in a day, the line is written twice. TO VERIFY of step 3, add: "who calls
    `strategy.brief` and how often. If it is not exactly once a day, K4 becomes 'scored since the last brief that was sent' (the time of
    the newest sent brief as the code already keeps it) - written as a DESIGN QUESTION in TYPED, never guessed."

ACCEPTED AFTER ATTACK (said, so nobody attacks them twice)
- CHOICE 3 (a show check on no row fails nothing): accepted. The redesign's ENFORCED line is about rows; the check is named in the PASS
  words; the build's own test of the 62 fails first when a check is renamed. Line 1060 already moves that test for steps 11 and 12.
- "Small and new channels count double" read as "watched first" (K8), not as two pairs in the count: accepted - a pair counted twice would
  break the arithmetic of K3.
- "At the same age" read as "settled" (10 / 30 to 120 days): accepted as a starting value; the platform gives no views-at-an-age.
- The cap inside D2's Rs 300: accepted and it is said in 3.M that web research falls from 17 to 15 questions a month (12 from January).
- The rehearsal week on a Sheet of its own: accepted - every clause of the pack's "Done when" (lines 46-47) is asserted in step 9, point 3.
- TO VERIFY of steps 1-7, 9, 13: all are lookups under rule (xi) except the two I turned into changes (11's last paragraph, 15).

5.4, THE TEN QUESTIONS, FOR THE PARTS OF PART 2 (those of part 1 stand above)
1. Viewer or scoreboard: yes for steps 3, 5-7, 9. Step 2 serves 5 rows, not 24, while we publish (change 11). Step 1 and 4 are the
   organisation's own check: they make no film better by themselves and the memo says so ("judges our machinery").
2. Owner's words: item 19 (every single aspect) and redesign 10.5 / 10.8 honoured; narrowed and unsaid at one place (change 14).
3. Enforceable: NO at three places - the purge (change 7), `recount_ok` (change 9), the bar under weekly looks (change 10).
4. Taste by a cheap model: no. The watcher answers closed, countable questions; code counts; no answer of it gates a film.
5. Finished file, measured pairs: the Observatory judges no film of ours. Its thresholds are levers and starting values (P3).
6. MONEY (3.M): yes. The one new paid call (`obs_watch`) is a line of `costguard.lines` (kind "observatory", Rs 89.70 a month), counted
   from measured rupees under `OBS_CAP_INR` 150, inside D2's Rs 300, inside the month's hard cap (`monthly_cap_reached`); the features
   call shares the cap; Rs 5,000 untouched. Every figure of 3.M is an estimate from the provider's pages, and the memo says so; the
   January price is inferred. One hole in what the cap stops (change 12).
7. Reuse: yes - `craft._yt`, the runner and its budget "org", `memos`, `board`, `rnd.refresh`, `playbook.vet`, V4b's `OVERHEAD`.
8. PINS (3.N): the counts are consistent with the steps (FEATURES +1, levers +1 +1 +2 +1 for steps 2, 5, 6, 7; SHOW_CHECKS unmoved by
   step 1). Six changed places have no pin named (change 13).
9. Worst thing still let through: no film - but others' ids kept past 30 days with the switch off (change 7), and a trial slot spent on a
   fluke (change 10; held by the trial itself).
10. Reality: P1 gains its list (change 8), P3 a line (change 10), P7 is new (change 11).

## REVIEW_V5_2.md - V5, round 2 (word for word)

VERDICT: APPROVED (with the exact edits below, typed into the memo by the first typing section)
REVIEW_V5_2 - row R-V5-2, round 2 of V5, design reviewer (Fable 5.2, High), 27 Nov 2026. Reviewed: N\DESIGN_V5.md (sha256 4dc7b2ea...,
1508 lines, no CR, no control character) against the 15 changes of N\REVIEW_V5.md, by the anchors of N\FOLD_U2a_REPORT.md and
N\FIX_U2b_REPORT.md. Read: the two reports' V5 parts, REVIEW_V5.md whole, the edited lines of the memo by anchor. Nothing was run but
grep / sed / diff; no code read; the memo was NOT changed by me.

WHAT WAS CHECKED AND FOUND RIGHT
- WORD FOR WORD: each of the 15 blocks `REVIEW CHANGE n` stands once in the memo and is the same text as its lines of REVIEW_V5.md
  (compared by diff, line for line: 1 at 1220, 2 at 1289, 3 at 1302, 4 at 1059, 5 at 1153, 6 at 296, 7 at 824, 8 at 844, 9 at 967, 10 at
  974, 11 at 515, 12 at 1336, 13 at 1416, 14 at 1501, 15 at 576). Each block's head says it overrides the text above where they differ.
- IN PLACE, read and right: BREAKS SHARE 68 (235, 240, the head of 3.B); 3.B rows of step 6 (B028-B038, B056 = 12) and step 8 (B047-B053,
  B055 = 8), 21 + 35 + 12 = 68; the 3.0 table row 11; ACTS AT THE LAUNCH (294: changes 1 g and 6); `PURGE_AT` in typing point 8 (732); the
  MATRIX ROW of step 6 (21 days, the small-channel mark and two cut hashes); 3.W row 1 (1427); K8 of step 7 with `ALPHA_MAX` (932); the
  renamed test of step 8 (1034); V5-B055 and V5-B056 inside their steps' BREAKS (1050, 814); K4 and V5M-B007 of step 11 (1197, 1210); the
  TO VERIFY lines of changes 2 d and 5 (1286, 1218; block 5 for step 10); the note of `OBS_CAP_INR` (664); "one log line at WARN" (1316);
  3.H (1457, 1459); 3.P: P1, P3 twice, P6, P7 (1474-1482).
- SOUND: change 4 - `tested` only RETURNS candidates to `_filed` (K4 of step 8), so K8's `continue` leaves no row behind and the pattern
  is filed on the first run a reading exists. Change 7 - a row is purged at 21 days, judged at 30; the purge call stands before
  `if OBS.due()`. Change 9 - the cap is in the key line itself. Change 1 - K3 (a guard that could not look) still FAILS.

THE EXACT EDITS (seven; line numbers are the memo's at sha 4dc7b2ea; none changes a decision of round 1)
1. Line 239, a count left behind by the fold. FIND `54 breaks with ids V5-B001 to V5-B056` WRITE `56 breaks with ids V5-B001 to V5-B056`
   (56 + 12 = 68, as 3.B counts).
2. Line 814, V5-B056 - THE ONE REAL FAULT. Change 12 b turns K14 into `p += OBS.purge_issues(st, now) + OBS.schedule_issues(st, now)`
   when step 13 is typed (by a later typist than step 6): the break's FIND ends in `+ (`, which that line no longer holds, so the break
   would not be found. FIND (in line 814) `FIND `p += OBS.purge_issues(st, now) + (` REPLACE `p += (`` WRITE
   `FIND `p += OBS.purge_issues(st, now) + ` REPLACE `p += `` - the FIND ends after the `+` and ONE space; the REPLACE is `p +=` and ONE
   space. It is found once in both forms of K14 and leaves valid code in both; the test it must fail is unchanged. This line overrides
   point f of the block REVIEW CHANGE 7.
3. Line 782, K14 still shows the line change 7 d replaced; a typist copies key lines. FIND
   `if OBS.on(): p += OBS.schedule_issues(st, now) + OBS.purge_issues(st, now)` WRITE
   `p += OBS.purge_issues(st, now) + (OBS.schedule_issues(st, now) if OBS.on() else [])` and add one line under it: "(Step 13, when it is
   typed, makes this `p += OBS.purge_issues(st, now) + OBS.schedule_issues(st, now)` with the weekly-run problem under `if on():` inside
   `schedule_issues` - REVIEW CHANGE 12 b. V5-B056 is found in both forms.)"
4. Line 1050, V5-B055 names no test. FIND `must fail that test` WRITE
   `must fail `test_with_no_reading_in_the_palace_the_pattern_waits_and_is_filed_when_one_exists``.
5. Step 12, the key line and its break still show the text change 2 replaced.
   Line 1271 FIND `if _winner_of(meter_total(sw)) != win: p.append(f"the verdict says {win} and the evidence meter says {_winner_of(meter_total(sw))}")`
   WRITE `if _winner_of(meter_total(on)) != win: p.append(f"the verdict says {win} and the exhibits' swings say {_winner_of(meter_total(on))}")`.
   Line 1281 FIND `FIND `if _winner_of(meter_total(sw)) != win:`` WRITE `FIND `if _winner_of(meter_total(on)) != win:``.
6. Step 11, three places the block of change 1 orders and the step's own lines do not yet show.
   a. Directly under K4 (line 1197) add the line: K5 (`_look`) `if best > S("LOOK_SIMILAR_MAX", float): return PASS, f"MEASURED, NOT HELD: {best:.0%} of its pictures are near-copies of {who}'s (the limit is set from real films first)"`
   b. Line 1213, the MATRIX ROW: FIND `of its kind is held,` WRITE
      `of its kind is held once LOOK_HOLD_ON is TRUE (before the pairs are measured the share is measured, stored and said),`.
   c. Line 1212: FIND `SWITCH: `LOOK_GUARD_ON` (TRUE; FALSE = not compared).` WRITE
      `SWITCH: `LOOK_GUARD_ON` (TRUE; FALSE = not compared); `LOOK_HOLD_ON` (FALSE = measured, stored and said, nothing held; TRUE at the pilot, 3.P P3).`
7. Two joins the script left rough (meaning unchanged). Line 1286: FIND `` `show.validate` after its line 262 show.py 264-269 adds ``
   WRITE `` `show.validate` after its line 262: show.py 264-269 adds `` and FIND `cannot carry a verdict.; the spine key` WRITE
   `cannot carry a verdict; the spine key`. Line 879: FIND `pin 10, 11 and 14) This is the bar of one look - 3.H says what weekly looking does to it..`
   WRITE `pin 10, 11 and 14). This is the bar of one look - 3.H says what weekly looking does to it.`

ACCEPTED AS THEY STAND (said, so nobody attacks them twice)
- What a change ADDS to a step (the cell `LOOK_HOLD_ON`; `PURGE_AT = 21`; the purge before `if OBS.due()`; `ALPHA_MAX = 0.2`; K8 of
  `tested`; the gated fake plan of change 3; the new tests of changes 1 c, 2 c, 3, 7 e, 9 c, 12 c; the TO VERIFY lines of changes 11 and
  15; 12 b's second half; 13; 14) stands in the block at the end of its step or part only. Each block is word for word and overrides: the
  typist of a step reads the step WITH its block and types the block's words. No edit ordered.
- The line `END F-V5` (1499) still says "66 breaks": it is the designer's record of 26 Nov and stays. Block 14 stands after that line: it
  is a choice in words, nothing is typed from it.
- P1's line for the owner (1463) says "after 30 days it keeps only": still true with the purge at 21 days, and the line added to P1
  (1478) names every thing that stays.

FOR THE FINISHER, NOT A CHANGE (round 1 judged step 8; nobody read this place)
- With `POLICY_READING_ON` FALSE, `tested` still hands `file` a reading that is a dict, and K5 then asks for the word "ok": the
  Observatory's candidate would be "refused: no policy reading" - and line 617-618 never looks at that id again. The switch is only the
  way back for V4's older tests and `OBSERVATORY_ON` is FALSE in them; the finisher reads `test_the_switch_off_takes_the_word_as_built`
  against it and says in TYPED which of the two holds.

END R-V5-2 - 27 Nov 2026 - DONE: the 15 changes checked word for word (diff) and their in-place edits read by anchor; seven exact edits,
one of them a real fault (V5-B056's FIND against change 12 b). NOT DONE: no code read, nothing run; the unedited body of the memo was not
read again (round 1 judged it).

## REVIEW_B6b.md - B6b, round 1 (word for word)

VERDICT: CHANGES REQUIRED
(row R-B6b; design reviewer, Fable 5.2 High; `date -u` read 26 Nov 2026 19:57 UTC one step before this file was written)

THE VERDICT IS FOR THE WHOLE REVIEW: FIFTEEN CHANGES (1-4 by the first job, 5-10 by R-B6b-2, 11-15 by R-B6b-3, `date -u` read
26 Nov 2026 20:14 UTC one step before its part was written). The memo was NOT changed between the three jobs (line 1165 still
holds `"op": "retire"`, `BREAKS SHARE: 71`; none of the ten markers of changes 1-10 is in it), so every line number is the memo's
as it stands.
THE WHOLE MEMO IS NOW READ LINE BY LINE: DESIGN_B6b.md 1-210, 211-504 (steps 1, 2), 505-661 (steps 3, 4), 664-872 (steps 5, 6),
873-1142 (steps 7, 8), 1143-1261 (step 9), 1264-1401 (steps 10-13, by R-B6b-3), 1402-1532; and PACK_B6b.md 36-283 (the PLACES cuts
C1, C2, C4, C5, C12). What stays NOT VERIFIED is listed at the end of R-B6b-3's part ("NOT VERIFIED, SAID PLAINLY").
(The first job's note on its own partial reading: steps 1, 2, 5-8, 10-13 only by search; its four changes stand on what it read.)

## THE CHANGES (the memo must ...)

1. STEP 9 - A ROLLBACK MUST NEVER RETIRE A FACT THAT WAS CONFIRMED TRUE.
   Why: typing 2 (a) gives an expired fact the undo `{"op": "retire"}`. A fact research confirmed, the Board accepted and both jury
   families read as true is then RETIRED when no complete run served it inside `EXEC_VERIFY_DAYS` (14) - 3.P itself names D12 / D9
   and the 24 tool facts that will expire first and come back through exactly this path. Retired is not re-validatable
   (`palace.revalidate` 547 raises; `MOVES` has no retired -> accepted) and `transition` 500 runs `_cascade` on everything derived
   from it. The step's own ticket says the rollback is "the review date returns to what it was"; the matrix row says the same.
   Change, exact:
   - typing 2 (a): replace
     `undo = [{"op": "review_by", "value": old["review_by"]}] + ([{"op": "retire", "id": iid}] if old["status"] not in PAL.SERVABLE else [])`
     by `undo = [{"op": "review_by", "value": old["review_by"]}]`.
   - test `test_a_rollback_gives_the_old_date_back`: replace the last clause `the fact that was expired before its confirmation is
     "retired".` by `the fact that was expired before its confirmation has its old (past) review_by again, is "expired" again after
     P.expire(now=...), has NO move to "retired" in tab Palace_Versions, an item derived_from it is untouched, and a second
     P.revalidate(iid, "council", ...) serves it once more.`
   - TO VERIFY gains one line: an item the size caps expired (`enforce_caps`) has an old date in the FUTURE; after a rollback it stays
     accepted and the caps displace it again at their next pass (the reading this review rules; say it, do not build for it).

2. STEP 4 - THE COUNCIL'S OWN CAP MUST NEVER HOLD A VIDEO.
   Why: 3.M says "at the cap the runner refuses the next P1 session (`CapReached`), memos wait for the month to turn";
   `cli.council_round` only logs it; `_last(st)` counts "ok" sessions only. So from 8 days after the last session to the month's end
   K1 of `schedule_issues` is true for every waiting memo, `council_held` is FAIL at the script gate ("hard gate before picture
   money") and the catch-up meets the same refusal: every video is held by the Council's budget. The rupee figure is an estimate
   (3.M's own heading) and P0 sessions also count in `REG.spent`. 3.W's row "PRODUCTION HELD by the Council's own trouble" does not
   cover it. The memo's own rule is "no video is ever held for a missed cron" and "a void jury never holds a video"; the memory
   index's line on 02 item 223 is "never add such a hold".
   Change, exact:
   - typing 1, `schedule_issues`, before the loop: `capped` = the SAME comparison `runner.run` makes before it raises `CapReached`
     for a P1 run of C (the designer reads that line at HEAD and writes the expression into the memo; never a second rule).
   - K1 becomes: `if now - t > lim and (last is None or now - last > lim) and (m["urgency"] == "P0" or not capped): p.append(`
     (B6b-B024's FIND becomes this line).
   - `held_issues`: `s["capped"]` = the number of waiting memos passed over for the cap; the PASS line of `p_council_held` gains
     `; {s.get('capped', 0)} wait for the month to turn (the Council's cap is spent)`. The ladder still carries those memos to his
     weekly list after `memos.ESCALATE_H[1]` hours, so nothing waits unseen.
   - new test in `tests/test_v12_council_4.py`, `test_a_spent_cap_never_holds_a_video`: an Org_Audit row that spends C's cap this
     month, an assessment 9 days old, no session for 9 days: `held_issues()` holds no "has not met", `CON.p_council_held({})[0]` is
     not "FAIL" and its line names 1 waiting for the month to turn, `COUNCIL.overdue()` is False; the same memo at P0: FAIL; `now`
     moved into the next month: FAIL until the round runs.
   - new break B6b-B072 (out of step order so no other id moves) `whatifs/org/council.py:schedule_issues` FIND
     ` and (m["urgency"] == "P0" or not capped): p.append(` REPLACE `: p.append(` - must fail `test_a_spent_cap_never_holds_a_video`.
   - `BREAKS SHARE: 71` becomes `BREAKS SHARE: 72`; 3.B step 4 becomes 9 (B023-B030, B072); 3.W's row "PRODUCTION HELD" names the new
     test beside the old one; 3.M's sentence gains "and no check fails for it (step 4)".

3. THE SIZE - RE-CUT INTO FOUR SECTIONS, NO STEP DROPPED (doubt 7, ruled).
   Why: by the memo's own table section 2 (steps 5-9) is 680 lines of code + 920 of tests + 36 breaks - 48% of the batch in one
   2.3-hour job - and doubt 7 lets a typist decide a slip ("an Opus typist decides nothing", 3.0). Steps 5, 6 and 7 are "called from
   step 8" (lines 673, 773, 883), so 5-8 must stay one section; step 9 calls only what 7 and 8 built.
   Change, exact:
   - the table's Section column: steps 1-4 = 1 (510 + 690); steps 5-8 = 2 (570 + 740); steps 9-10 = 3 (190 + 310); steps 11-13 = 4
     (70 + 140).
   - a new heading before STEP 9: `## SECTION 3 (typist T-B6b-3): THE FACTS RE-VALIDATED (miss B 15); WHO ELSE IS HEARD`; the heading
     before STEP 11 becomes `## SECTION 4 (typist T-B6b-4): THE RECORDS, TWO SMALL REPAIRS`.
   - lines 193-196: "Sections are typed in order (T-B6b-1, -2, -3, -4) ... after section 2 it decides ideas; after section 3 it
     re-validates facts and hears him and Strategy; section 4 adds the records and two small repairs."
   - 3.B: "Section 1: 31. Section 2: 29. Section 3: 10. Section 4: 2. Total 72." 3.I: `palace.unvalidate` (S2) becomes (S3).
   - 3.D doubt 7 is replaced by: "A section that runs over stops at its last green step with a hand-over; the coordinator starts a
     job for the rest. No step slips by a typist's choice and `COUNCIL_DIVERGE_ON` is never typed FALSE."
   The coordinator needs one more typist row (T-B6b-4); that is the plan's, not this memo's.

4. THE 24 FOUNDING TOOL FACTS (3.P) - HANDING THEM TO B8 IS ACCEPTED, ON ONE LINE THE MEMO LACKS.
   Why: 3.P names B8 but 3.I's list "NOT BUILT HERE, B8's" - the place B8's designer reads - does not.
   Change, exact: line 1428 gains `; the staggered first review date of the 24 founding tool facts that fall due on one day (3.P):
   B8's Librarian owns PALACE_REVIEW_DAYS and it must land before day 60 of a seeded Sheet`. And step 11 (the records) or, if it
   files no open issue, the builder's TYPED carries the same sentence as an OPEN ISSUE for B8.

## THE CHANGES OF THE CONTINUING JOB (steps 1, 2, 5, 6, 7, 8 read line by line; code read at HEAD where named)

5. STEP 7 - A FACT'S LABEL COLLIDES WITH THE SIXTH ITEM'S LABEL (a plain fault, at the default cells).
   Why: typing 4 letters the items "ABCDEFGH" and adds the canary as "one more lettered item"; `COUNCIL_MAX_ITEMS` 5 (step 8's test)
   + the canary = six items, so the sixth item's options are `F1`, `F2`. The facts are also `F1`, `F2`, and typing 5 knows a fact by
   "it starts with F". With five ideas the sixth item (an idea or the CANARY) is parsed as a fact (C1 / C2, no B or R answer), and
   with a fact on the ballot `by["F1"]` is written twice. `void_of` then reads a canary that has no seven answers.
   Change, exact:
   - typing 4: `facts are F1, F2, ...` becomes `facts are Z1, Z2, ... (never a letter an item can get)`.
   - typing 5: `a fact's label (it starts with "F")` becomes `a fact's label (it starts with "Z")`.
   - step 9's `_fact_block` and its tests use the same labels (the designer greps step 9 for `F1`).
   - new test in `tests/test_v12_council_7.py`, `test_five_ideas_the_canary_and_a_fact_keep_their_own_labels`: five ideas, the canary,
     one fact: every label of `labels` is distinct and a key of `by`; for every seed of 0-5 the canary's label gets seven answers
     from `_parse`; the fact's label gets C1 and C2 only; `void_of` returns "" with the fake juror.
   - one new break B6b-B073 on the line that makes the fact label (FIND `f"Z{` REPLACE `f"F{`) - must fail that test.

6. STEP 1 - A CREATIVE MEMO REACHES HIM BEFORE THE COUNCIL MEETS, AND THEN THE COUNCIL NEVER DECIDES IT.
   Why (code at HEAD): `schemas.TYPES` gives a creative memo 84 hours to be acknowledged and resolved (assessment 168, research 24 /
   48); the Council acknowledges only inside a session (step 1's own test) and meets when its last session is 7 days old.
   `memos.watchdog` 343-346 escalates on a late `ack_due` or `sla_due`; `memos.escalate` 243 gives level 1 an acknowledge clock of
   `ESCALATE_ACK_H` = 24 hours. So a P1 creative memo written in the first two and a half days after a session is at level 1 after
   84 hours, at level 2 after 108, the owner pass tells him (`owner_notified`), K9 drops it from `waiting()` and K5 keeps it with him
   for good. About a third of all ideas would land on his list exactly as before B6b - against item 17 (decides alone, informs) and
   the step's own WHAT. An assessment written right after a session meets the same race one day later (168 + 24 hours against a
   session asked once a day from day 7). I did not find a line of the memo that holds this (searched: `ESCALATE_H`, "72 hours").
   Change, exact (no extra session, no extra rupee - the memo waits where it can be decided):
   - step 1, typing 5, `memos.py`, NEW above `_first_level`:
     `def _council_hold_h(mtype, urgency):` docstring "v12 B6b: hours a memo the Council can decide may sit at the Council's level
     before it climbs to him: the Council's week and two days (0 = the clocks as before; a P0 memo never waits, a session is due at
     once)"; body K15: `return (max(3.0, min(14.0, S("COUNCIL_EVERY_DAYS", float) or 7.0)) + 2) * 24 if urgency != "P0" and _council_can(mtype) else 0.0`
   - wherever a memo ENTERS level 1 (`write` line 103, `escalate` 243-244, `reclaim` for `lvl == 1`): `h = _council_hold_h(type,
     urgency)`; `ack_due` = now + `max(ESCALATE_ACK_H, h)` hours; `sla_due` = now + `max(_esc_hours(lvl, urgency), h)` hours.
   - new test in `tests/test_v12_council_1.py`, `test_an_idea_waits_for_the_council_and_not_for_him`: a P1 creative memo for the
     Council written one hour after an "ok" session of C; `MEM.watchdog(now=...)` at +85 h, +110 h and +7 days: level 1, holder "C",
     `owner_notified` empty, it is in `COUNCIL.waiting()`; `COUNCIL.due(now=+7 days)` is True; at +12 days with no session it is at
     level 2 (nothing waits unseen); the same memo at P0 keeps `ESCALATE_ACK_H`; with `COUNCIL_ON` FALSE the clocks are HEAD's.
   - new break B6b-B074 `whatifs/org/memos.py:_council_hold_h` FIND ` if urgency != "P0" and _council_can(mtype) else 0.0` REPLACE
     ` if False else 0.0` - must fail that test.
   - 3.I line 1416 and change 2's sentence "after `memos.ESCALATE_H[1]` hours" name `memos._council_hold_h` instead.
   - TO VERIFY gains: that `S` is importable in `memos.py`; that a creative memo's `to_depts` is ["C"] at its writers (if it is
     addressed elsewhere, the memo says where it waits and the test follows that place).

7. STEP 8 - A TRIAL STRATEGY DOES NOT TAKE MAKES A DECISION THAT FAILS ITS OWN CHECK, AND THAT CHECK IS A HARD GATE.
   Why: typing 3 (f): for "any other state" of `STR.file` the pick is "set back to ''" and stored in `links.pick`; the ballot and the
   checklist are stored unchanged. K7 of `decision_issues` re-computes `converge(...)[0]` = the label that stood, compares it with
   "" and appends "is not the code's pick" - on a decision the code itself wrote. The matrix row puts `decision_issues` under
   `contract:council_held`, "hard gate before picture money". No test walks this path.
   Change, exact:
   - typing 3 (f): replace `and pick set back to "".` by `class "none", no ticket; links gain "unfiled": str(row.get("state") or
     "not filed")[:80]; links.pick STAYS the code's pick (the check re-computes it).`
   - typing 4: after `(else "says it was filed with Strategy but the arm book has no such candidate")` add `OR class "none", no
     ticket and ln.get("unfiled") set (K9, a new key line the designer writes)`.
   - new test in `tests/test_v12_council_8.py`, `test_a_trial_strategy_does_not_take_is_a_no_change_the_check_accepts`: `STR.file`
     patched to return a row in another state: the decision says "Strategy's arm book did not take it", class "none", no ticket,
     `links["unfiled"]` set, `COUNCIL.decision_issues` gives no issue for it and `CON.p_council_held({})[0]` is not "FAIL";
     `links.unfiled` emptied by `st.update` -> an issue.
   - new break B6b-B075 on K9 (the `unfiled` clause removed) - must fail that test.

8. STEP 7 - AN EMPTY OR CUT REPLY IS COUNTED AS SEVEN ANSWERS AGAINST EVERY OPTION, IN A SESSION THAT IS VALID.
   Why: K2 turns every unanswered question against the option. A reply `{"answers": {}}`, or one cut at 3,000 tokens, therefore
   rejects every option AND the canary ("rejected", so `void_of` is ""): the session is valid, every idea is decided "No change"
   and its memo is resolved, "reopened only by new evidence". `_parse` returns `missing`, `jury` drops it. One unanswered question
   against an option is the Board's rule and stays; a whole option unanswered is no judgement.
   Change, exact:
   - typing 6, after the parse and BEFORE `used[fam] = ...`: K8 `if any(miss >= len(QUESTIONS) for l, (_a, _w, miss) in got.items() if l[0] != "Z"):`
     a note `f"{role} order {o}: left a whole option unanswered - not counted"`, `continue` (`got` = the parsed reply).
   - new test in `tests/test_v12_council_7.py`, `test_a_reply_that_leaves_an_option_unanswered_is_no_juror`: the claude juror patched
     to return `{"answers": {}}`: claude is not in `fam_ans`, `void_of` says "only 1 model family answered", a note says "not
     counted"; a reply that misses ONE question of one option is still counted (the older test stands).
   - new break B6b-B076 `whatifs/org/council.py:jury` FIND `if any(miss >= len(QUESTIONS)` REPLACE `if any(miss > 99` - must fail it.

9. STEPS 7 AND 8 - THE TWO BARS HAVE A KNOWN-BAD PAIR ONLY (5.4 question 5; the hand-over's open question).
   Why: `COUNCIL_MIN_BENEFIT` 6.5 and `COUNCIL_MAX_RISK` 2.5 are limits; the canary proves a jury does not inflate; nothing proves it
   lets a good option through. At 2.5 ONE yes on ONE of four risk questions by ONE family rejects, the system prompt says "be
   strict", and all four risk questions ask "Could it ..." - which an honest strict reader answers yes for almost any change. The
   offline juror passes everything that is not the canary, so no test can see it. This is my judgement, not a measurement.
   Change, exact:
   - `QUESTIONS` R1-R4: `Could it` becomes `Would it, as written,` (four places; the canaries stay a yes on R1).
   - `session`'s `meas` gains `stood` (options that stood) beside `options`; the builder's TYPED carries both from the rehearsal.
   - 3.P gains: `the Council's two bars rest on a known-bad pair only (the canary). Whether a good option passes is read from the
     first ten real decisions: options judged, options that stood. Ten judged and none stood = the bars or the questions are wrong;
     B8's Learning reads Council_Log for it. Nothing is asked of him.`

10. TWO SMALL ONES (steps 1 and 5).
   (a) STEP 1, `memos.reclaim`: K9 keeps a memo out of `waiting()` when it is `owner_notified` OR `owner_visible`; K5, the function
   that MOVES, tests only the first. K5 becomes `if m["owner_notified"] or m["owner_visible"]: raise MemoError(f"{mid}: the owner
   was already told about it: it stays with him")`; B6b-B005's FIND becomes `if m["owner_notified"] or m["owner_visible"]: raise` and
   the test gains one `owner_visible` memo for which `MEM.reclaim` raises.
   (b) STEP 5, `compile_`, form "trial": with Strategy ON and `opt["owner"]` set (an idea above `COUNCIL_OWNER_COST_INR`) the option
   becomes the Council's OWN class C ticket - a second trial beside Strategy's after his tap, against the step's own matrix row
   ("filed in Strategy's arm book and never started beside it"). The memo must say which it is and test it: either the costly trial
   is filed like any other (the condition becomes `when STR.on():`, the candidate's `how` carries `"owner": opt.get("owner") or ""`)
   or TO VERIFY names the planner line that refuses a second running trial, with a test
   `test_a_costly_trial_is_never_started_beside_strategys`.

THE COUNTS AFTER CHANGES 2 AND 5-8: `BREAKS SHARE: 76` (B072-B076); 3.B: Section 1: 32 (B074 added). Section 2: 32 (B073, B075, B076
added). Section 3: 10. Section 4: 2. Total 76.

THE HAND-OVER'S FOUR QUESTIONS, ANSWERED
- a jury threshold without measured pairs: YES, both bars - change 9.
- step 8's card to him: asks nothing the rules forbid. It is 03's "owner cards only above thresholds", sent by the engine's own
  one-tap `_ask_owner` (execute.py 450-454); item 169 is about build sessions. Not verified by me: whether check
  `decisions_executed` fails on a ticket that waits long in "awaiting_owner" (B6a's behaviour for every lever card; code review).
- `take_up` / `reclaim` moving a memo he saw: `take_up` never (K9); `reclaim` called directly could - change 10 (a).
- step 12's pin on a call in `episode.py`: NOT ANSWERED - step 12 was not read (hand-over).

THE THREE PLACES ATTACKED HARDEST BY THIS JOB: the ballot's labels and the parse (change 5, 8); the stored decision against its own
check (change 7); the ladder's clocks against the weekly session, in the code (change 6).
Steps 2, 5 and 6 otherwise: no change required. Step 2's planner words (`as: test`, the aired rule on `PAL.aired`, palace.py 132)
and step 6's menu (keys through `LV.check`, never Strategy's, never a direction that needs his tap, the idea's own source) hold as
written.

## THE DESIGNER'S DOUBTS, RULED
- SIZE: change 3.
- STEP 3's ASSUMPTION: CONFIRMED BY READING, no change. `runner._propose` 188-191: the key is `run|dept|trigger|sig`,
  `derived_from` is `[sid]` and the evidence source names the sid; `palace._hash` 214-217 covers `derived_from` and the evidence
  source; `palace` 449-453: another hash -> `_write_update`, version + 1, status untouched. The first test still asserts it (keep).
  One thing it does NOT prove, for the code review: `version` counts WRITES - a retry of one run is a new sid (runner 243), so two
  attempts of one failed run read as "2 runs". Bounded (by ticket, served or rolled back, caps per kind); 3.I already tells B7 to
  take failure classes first. Not a required change.
- MONEY: the estimate (about Rs 30 a full session) is ACCEPTED AS AN ESTIMATE, not as a number: no price was re-read by the
  designer or by me. What holds the money is code - a fixed 6 calls a session, output limits, the runner's cap of Rs 150 - and with
  change 2 a wrong estimate can no longer reach a video. Rs 150 a month out of the production room (4,280 -> 4,130, measured in
  fake mode) is accepted: 420 + 150 = 570, inside the "610 later" the memo quotes from the redesign's 4.7 (4.7 is not in the pack;
  I did not re-read it). The first real figure is the rehearsal's cost rows, then the first live month (3.P).
- THE 24 TOOL FACTS: change 4 (and change 1 is what keeps them alive when they come back one by one).

## THE FORM (role card)
- Step 1: 8 https addresses with dates (5 needed): yes (lines 22-52; 1-7 read from the research pack, 8 opened by the designer).
- Step 2: 4 lettered designs A-D (3 needed), the word ORIGINAL on C, scores and the reason for the choice: yes (lines 103-127).
- `DEPENDS ON: none` and `BREAKS SHARE: 71`: present (lines 130-131); the share becomes 72 with change 2.

## 5.4, THE TEN QUESTIONS (on what was read)
1. Serves a viewer or the scoreboard: YES - findings, ideas and re-validated facts stop waiting; no part only enlarges the machine.
2. The owner's words: YES with change 2 - item 17 (decides alone, informs, implements: his card only above
   `COUNCIL_OWNER_COST_INR`), item 146 (3.W, nine rows with a test each); the cap-hold of change 2 is the one contradiction found.
3. Enforceable: YES - `reading`, `findings`, `decision_issues` are pure functions the check re-computes; every rule has a break.
4. Taste by a cheap model / a model gating a video: NO - the jury runs the Board's strong chains (`board_g`, `board_c`), judges a
   trial, never a video; `council_held` is computed by code.
5. Finished file / measured pairs: NOT APPLICABLE to a video; the jury's only planted pair is the known-bad canary - whether a
   passed option predicts anything is written in 3.P for B8.
6. Money: YES AS BUILT FOR THE ORGANISATION - not a line of `costguard.lines` (that table prices one video, memo 357-358) but a cap
   in `registry.caps` held by the runner and taken out of the month's room by `governor._org_caps_inr`; inside Rs 5,000.
7. Reuse: YES - the Board's judge method, `execute` planners and `dry_run`, `palace.revalidate` / `supersede`, Strategy's one trial.
8. Older pins: YES - 3.N names P-1 to P-5 and the list NOT MOVED behind `OLD_COUNCIL`.
9. The worst video: one made under a replaced fact whose new text is the research memo's FIRST finding (step 9, CHANGED) and reads
   badly in a playbook - held only by the video's own unchanged gates; no gate is loosened by this batch. For the code review.
10. What only reality answers: YES - 3.P (five lines); change 4 puts the first of them where B8 reads it.

## THE CHANGES OF THE THIRD JOB R-B6b-3 (steps 10-13 and the pack's PLACES cuts read line by line; code read at HEAD where named)

11. STEP 12 - THE LOOP IS IN `_stage_plan`, NOT IN `produce` (a plain fault of address, four places).
   Why (code at HEAD): `whatifs/episode.py` line 110 `def _stage_plan(ep, out, eps_left, slot_iso):` is the last `def` before line
   172; lines 159-168 (the first `ORG.work("D7", "voice"`, `for attempt in range(2):`, `longer = ROOM.extend(`, the bare
   `vo = narrate(`) are its body. `tests/test_v12_inside.py` 1120 reads `inspect.getsource(EP._stage_plan)` for these very lines.
   The memo names `produce` in FILES, K1, break B6b-B070 and the matrix row: a break addressed to a function that does not hold its
   FIND is void, and the matrix row would name a function without the code path.
   Change, exact (step 12 holds the word on four lines: 1354, 1359, 1366, 1371):
   - FILES: `whatifs/episode.py:produce` becomes `whatifs/episode.py:_stage_plan`.
   - K1's label `(`episode.produce`)` becomes `(`episode._stage_plan`)`.
   - B6b-B070: `whatifs/episode.py:produce` becomes `whatifs/episode.py:_stage_plan`.
   - MATRIX ROW: `fn:whatifs.episode.produce` becomes `fn:whatifs.episode._stage_plan`.

12. STEP 12 - THE REPAIR IS PROVEN BY SOURCE TEXT ONLY, AND ONE PIN ON ITS LINES IS NOT NAMED.
   Why: (i) no older test drives the extend loop (searched tests/ for `ROOM.extend`, `is under`, `still under`, `for attempt in
   range(2)`: test_tableread.py 122 and test_v12_inside.py 1110 call `ROOM.extend` directly, 1120 reads source text), so the second
   half of the step's test ("where an older test already drives the extend loop") is empty and "the typist greps tests/" decides
   nothing. What makes the repair work is in the runner, read at HEAD: `runner.work` 418-425 passes no `key`, so `run` 234-235 never
   answers "duplicate" (`if key and ...`), the second run is attempt `len(prior) + 1` (244) and `_latest` (469) takes the highest
   attempt. If `work` is ever given a key, the second narration comes back as `None` in exactly the case of a short voice; a text
   test cannot see it. (ii) `tests/test_v12_inside.py` 1120-1121 pins `_stage_plan`'s text after `longer = ROOM.extend(`.
   Change, exact:
   - TESTS: replace `and, where an older test already drives the extend loop (the typist greps tests/ for `ROOM.extend` and "is
     under"), that test also asserts two Sessions rows (D7, voice, ok) for its episode.` by a second test
     `test_a_second_voice_run_of_one_episode_is_run_and_returned`: `ORG.work("D7", "voice", "EPX12", fn, measure=WR.m_voice)` twice,
     `fn` returning a different stand-in voice each time (the designer names the fixture and the fields `WR.m_voice` reads): the
     second call returns the SECOND object (never None); tab Sessions holds two rows (D7, voice, EPX12), attempts 1 and 2, both
     "ok"; `ORG.last_session("D7", "voice", "EPX12")` is the second row's id.
   - TO VERIFY gains: `tests/test_v12_inside.py 1120-1121 (on _stage_plan: "line_beats=vbeats" counted 2 and found after
     "longer = ROOM.extend(") is NOT MOVED - K1 keeps both.` (Read by me: it holds; `tests/test_v12_org.py` 489-492 also holds, the
     first line with `ORG.work("D7", "voice"` is line 159.)
   - No new break (B6b-B070 stands).

13. STEP 13 - WHERE THE LINE GOES, WHAT UN-HOLDS A VIDEO, AND THE ROWS NO TEST CAN READ.
   Why (code at HEAD): (i) "where its problem list `p` exists and before the cast lines" spans canon.py 150-158 with three returns
   between (151 no D4 run, 153-154 the legacy draft's N/A, 158 playbook not stored): the typist would choose. (ii) tab Characters
   is written in production only by `show.py` 73 (gvoice) and 83 (a MISSING seed row is appended; an existing row is never
   rewritten), so the rows on his live Sheet are the seed text of the day each was appended; `tests/test_v9_show.py` 65 proves
   today's seed only. `show.bible_issues` 95 is word-level (`\b(child|kid|toddler|...)\b` over the name and every bible field). One
   such word in an old row and, with SWITCH none, every long video fails the script gate from the first run - and a rewrite cannot
   change a tab. The hold itself is right (a child character, a real person: policy before money); the memo does not say what ends it.
   Change, exact:
   - THE TYPING: `on the path that is NOT N/A, where its problem list `p` exists and before the cast lines:` becomes `directly after
     line 150 (`p = res["problems"]`) and before line 151:`.
   - test `test_a_hand_edit_of_the_bible_holds_the_script` gains: `with the unsafe row and NO recorded D4 run (line 151's return)
     the problems still hold the bible line.`
   - TO VERIFY gains: `what the script gate does when canon_in_brief fails for the bible line: the memo names the line that chooses
     between a paid rewrite and a hold; the bible line must never buy a rewrite (a rewrite cannot change tab Characters). If it buys
     one today, COST LINE says so instead of "none" and the memo holds it.`
   - 3.W's table of PRODUCTION HELD gains a row: `an unsafe row of tab Characters (step 13): un-held by correcting that row - the
     message names the row id and the reason; test test_a_hand_edit_of_the_bible_holds_the_script`.
   - 3.P gains: `the rows of tab Characters on his live Sheet are older seeds no test reads. The launch's setup reads
     show.bible_issues(st.rows("Characters")) once before the first run and prints the result (a reading, nothing written); needs
     nothing from him unless a row fails, then one plain line naming the row.` Step 11 files it as an OPEN ISSUE (change 15 a).

14. STEP 10 - FOUR SMALL ONES ON THE TWO NEW SOURCES.
   (a) `_parked` puts a candidate's `title` into the item raw; `_his_verdicts` cleans his words but not the video's `title`. Rule
   (x) of 3.0: every text from a candidate passes `board._clean` before a prompt. Change: in `_parked`, `t = BRD._clean(r.get("title"))`
   and the item is `_idea(f"cand:{r.get('id')}", "arm_book", t[:120], t, ...`; in `_his_verdicts`, `str(r.get('title') or '')[:60]`
   becomes `BRD._clean(r.get("title"))[:60]`. (If `_idea` itself cleans `title` and `text`, step 10 says so in one line instead.)
   (b) The item's title `His verdict on '...': not good` tells a blind jury whose verdict it is, against the test's own clause "no
   block holds his name or 'owner'". Change: the title becomes `f"Not good: '{BRD._clean(r.get('title'))[:60]}'"`; the test's
   clause becomes `no block holds his name, "owner", "His " or "verdict"`.
   (c) `PARKED` is a second copy of strategy.py 625's literal (equal today, read at HEAD). If Strategy rewords it the source goes
   silent and a test that writes `COUNCIL.PARKED` into the tab stays green. Change, in
   `test_a_parked_candidate_is_heard_once_and_a_filed_one_never`: `a candidate with the PARKED state and one with "filed"` becomes
   `two candidates stored by STR.file itself - one whose kind is not "machine" (strategy.py 625 parks it) and one machine candidate
   it files - and the parked row's state == COUNCIL.PARKED`.
   (d) A decision on an item with no memo cites a ref that is no memo id (`[i["ref"][:40]]`; it fits `memos_cited`, schemas.py 112:
   3 to 40 characters) and has no act. No test asks the decision's own check about it, and that check is a hard gate (the family of
   change 7). Change: both tests of the sources gain `COUNCIL.decision_issues(d, by, st) == []` for the source item's decision
   (stood and "no change") and `CON.p_council_held({})[0]` is not "FAIL" after the round.
   Answered, no change: both items reach the jury through `_idea` (13 arguments, line 680's order) with `urgency` "P1" / "P2" typed
   as literals and `cost` 0; `VER.read` returns "up" / "down" / "" (verdicts.py 16-19) and tab Owner_Verdicts has `ref`, `title`,
   `text`, `seen`, `asked`, `verdict` (core.py 179). K1 of `schedule_issues` reads memos only: a source item never holds a video.

15. STEP 11 - THE RECORDS (four small ones).
   (a) Step 11 files no open issue, so change 4's "or" is decided here. THE TYPING gains item 5: `5. The builder's TYPED carries,
   as OPEN ISSUES in these words: (i) for B8 - "the staggered first review date of the 24 founding tool facts that fall due on one
   day (3.P): B8's Librarian owns PALACE_REVIEW_DAYS and it must land before day 60 of a seeded Sheet"; (ii) for the launch's setup
   - the one reading of his live tab Characters (step 13, 3.P). And as CLOSED: open issues 8, 39 (step 9), 17 (step 3), 14 (step
   12), 24 (step 13).`
   (b) The Rs 30 a session is an estimate nobody measured (this review's MONEY ruling; change 9 asks for `stood`). The printed line
   gains both: after the canary part, `"| options", o, "stood", s, "| Rs", round(<the sum of this session's cost rows of budget
   "org">, 2)`; TYPED carries the line as printed.
   (c) `a pin on the number of founding items is moved by 2 and named in TYPED` leaves the typist to find it (3.0: a typist decides
   nothing). Step 11's TESTS and 3.N's P-5 name the file and line and the number before and after.
   (d) `The hand-written decision memo and ticket of lines 98-109 stay`: the pack's cut C5 has the rehearsal's hand-written ticket
   at `tools/rehearsal.py` 76 (`tk4 = OMEM4.write({"type": "ticket", "from_dept": "C", ...`), `execute` imported at 75. The
   designer writes the right line numbers, or says 98-109 is a second place.

THE COUNTS AFTER CHANGES 11-15: no new break. `BREAKS SHARE: 76` and 3.B as written under change 10 stand (step 10 in section 3,
steps 11-13 in section 4 by change 3).

CHANGE 6, RE-CHECKED (the hand-over's one question; the `locator` agent, then read by me)
- Who writes a creative memo, and to whom: ONE place in production - `whatifs/org/cite.py` 102 (`proposals_to_memos`), called
  only by `runner.py` 315 and written at 324 - `"to_depts": ["C"], "urgency": "P2", "owner_visible": False`; `schemas.py` 76 allows
  no other addressee (`"to": ("C",)`). The premise "addressed to C" HOLDS; change 6's TO VERIFY line on `to_depts` is settled.
- One figure of change 6's Why does not hold as written: the writer types P2, and `schemas.hours` 202-209 doubles a P2 clock
  (84 x 2.0 = 168 hours; `tests/test_v12_org.py` 123 pins it). "84 hours ... 108" is a P1 creative memo, which no production code
  writes; "about a third of all ideas" is not shown. At P2 the race is the assessment's.
- The remedy STANDS and is needed either way: step 1's K3 (`_first_level` returns 1 for a memo the Council can decide) starts the
  memo at level 1, where `memos.write` 103 gives `ESCALATE_ACK_H` = 24 hours; with change 6 that is max(24, 216) = 9 days from the
  write, so the test's marks (+85 h, +110 h, +7 days at level 1; +12 days at level 2) hold. Change, exact, inside change 6's new
  test: `a P1 creative memo` becomes `a P2 creative memo, as cite.py 102 types it`. The designer states the Why's figure from step
  1's own clocks (not re-read by me: which clock step 1's typing 5 gives a memo that STARTS at level 1).

THE HAND-OVER'S OPEN QUESTIONS, ANSWERED
- step 12's pin on a call in `episode.py`: two pins read, NEITHER MOVES (change 12); the fault found is the function's name (11).
- step 10's input through `_idea` with `cost_inr` and a closed `urgency`: YES (change 14, "answered").
- step 11 filing change 4's open issue for B8: it did NOT; change 15 (a) makes it.

THE PACK'S PLACES CUTS (PACK_B6b.md 36-283) AGAINST THE STEPS
- C1 registry: `PENDING` holds "C": "B6", `ENTRY` has no "C" row, `DEPTS["C"]` cap 150, takes assessment and creative memos, check
  owners line 113 (`decisions_executed`: C, `canon_in_brief`: D4) - as steps 1, 4, 13 and the MONEY ruling use them.
- C2 schemas: creative memo 84 / 84 at P1 to ("C",), assessment 168 / 168, `URGENCY_FACTOR` P2 = 2.0, the decision memo's
  `lever_class` enum holds "none" (change 7) and `memos_cited` is 3-40 characters (step 10), `LADDER` - as cited.
- C4 board: `canary` 112, `_parse` 131, `verdict` 76, the callers; line 211's comment "until the Council exists (B6) it waits
  silently at the owner's level" is HEAD's behaviour step 1 replaces. The cut gives NAMES only for `_clean`; `_known` and `_yes`
  are not in it.
- C5 execute: `_plan_knowledge` 110 (step 9, the seed's `applied_in`), `decision_issues` 565, line 114 (knowledge only from C).
  One line number of this review's own text is off by the cut: `_ask_owner` is at 427 and `_on_answer` at 440; 451-454 is
  `register` (the answer handler). The ruling on step 8's card does not change.
- C12 contract: `dept_contract` 850 and the FEATURES list's end (918) - as steps 4 and 12 use them.

NOT VERIFIED, SAID PLAINLY (R-B6b-3)
- The pack's lines 36-283 hold NO cut of `strategy.file`, of `levers.check` or of `board._known` / `_yes` / `_clean` (searched;
  the cuts are C1, C2, C4, C5, C12 only). Of `strategy.file` I read three lines at HEAD (611 `def file(c, now=None, st=None)`, 625
  the parked state, 629 `state = "filed"`); its return and the states of 626-628 I did not read. Change 7 and step 8's own TO
  VERIFY (line 1140, "that `STR.file` returns the stored row") still rest on the designer's reading. `levers.check`'s `why`,
  `owner`, `old`, `new` (step 6 K6): not checked.
- `_idea`'s body (680-694) and what the ballot prints of an item were not re-read by me; change 14 (a) and (b) say what to do in
  either case.
- What the script gate does on a failed `canon_in_brief` (rewrite or hold): not read; change 13 makes the designer write it.

5.4 FOR STEPS 10-13: 1 viewer - yes (his "not good" words and Strategy's parked ideas stop waiting; the voice Sound measures is
the film's; an unsafe character never reaches a paid script). 2 his words - yes; item 17 holds (cost 0, only the closed menu, his
tap only by `LV.check`'s owner direction). 3 enforceable - yes with changes 12 and 14 (d). 4 no cheap model gates anything. 6 money
- no paid call added by 10, 12, 13; step 13's rewrite question is change 13. 8 pins - change 12. 9 the worst video: none made
worse; the worst DAY is change 13 (ii), every video held by an old row.

## REVIEW_B6b_2.md - B6b, round 2 (word for word)

VERDICT: APPROVED (with the exact edits below, typed into the memo by the first typing section)
# REVIEW_B6b_2 - round 2 of N\DESIGN_B6b.md (row R-FOLD-U2; Fable 5.2, High; 27 Nov 2026)

Judged: DESIGN_B6b.md at sha256 e89c03b4...a879e8 (the "after" of FIX_U2b_REPORT; checked, the same file).
Read: FOLD_U2a_REPORT and FIX_U2b_REPORT whole; REVIEW_B6b 262-282, 323-334, 167-172, 45-47; of the design only the edited lines
by anchor: step 13 whole (1641-1666), the DESIGNER lines 868, 1235, 1290, 1689, table 3.B (1726-1740), the two lines the word
check named (399, 749). Code read in the working tree, nothing run: whatifs/contract.py 1128-1152 and 1180-1185, whatifs/org/canon.py
139-152. NOT read (caps of this job, said plainly): the other in-place rows of the fold's table, and the designer's decisions of
change 12 (the fixture) and 15 (c) / (d) (the line numbers) - they are facts the typist reads before typing; point 4 binds them.

## WHAT WAS CHECKED AND HOW
1. WORD FOR WORD: every non-blank line of the 15 changes (REVIEW_B6b 15-175 and 230-334, 249 lines) was looked up in the design by
   a script (whole line, trimmed). 246 are there to the letter. The 3 that are not are right: line 79 is a heading of the review,
   not a change; line 47 reads `memos._council_hold_h` where the review wrote `memos.ESCALATE_H[1]` - REVIEW_B6b line 117 orders
   exactly that; line 111 reads "a P2 creative memo, as cite.py 102 types it" - CHANGE 6 RE-CHECKED (line 332) orders exactly that.
2. SOUND, of what I read: step 13's typing holds change 13's exact place ("directly after line 150 ... before line 151"; canon.py
   150 is `p = res["problems"]`, 151 the no-D4-run return - read, right). 3.B adds up: 11+8+4+9 = 32, 6+7+9+10 = 32, 7+3 = 10,
   1+1 = 2, total 76. K9 of step 8 and B6b-B075 agree (the FIND `if not unfiled:` is K9's own words). Change 10 (b): the designer
   took the review's FIRST offered reading word for word (`when STR.on():`, `how["owner"]`), with the test and a TO VERIFY on what
   Strategy's start does with `how["owner"]` - ACCEPTED. Change 6 re-checked, the figure (24 h at level 1, 168 h for P2) agrees
   with the review's own reading (lines 327-331) - ACCEPTED. Change 13, "HOLD, NEVER A REWRITE": read in the code and right - the
   only caller of `_drop_for_rewrite` is `_answer`'s `CONTRACT FIX <ep> script` line (contract.py 1149, file `whatifs/contract.py`).
3. LEFT BY THE REPORTS, RULED: change 15 (c) - no number of founding items is written, the typist prints it, the floor `>= 85`
   stands: ACCEPTED. The tests and TO VERIFY lines that stand only in the blocks of changes 10 b and 12: ACCEPTED with edit E1.

## DQ-13a, RULED: REQUIRED
Why: REVIEW_B6b line 276 says "the bible line must never buy a rewrite (a rewrite cannot change tab Characters)". His tap of
Rewrite on that card buys one all the same (contract.py 1149): one more paid writing that cannot pass, and the same card back to
him. Money spent on a result known in advance, and his tap wasted - item 146 (money, his time). The guard is two lines and costs
nothing when the bible is sound (the seed bible passes). It asks the bible itself, not the card's text (the card cuts each failure
at 90 characters): while any row of tab Characters is unsafe, no new script is bought for a script hold. BREAKS SHARE becomes 77.

## THE EXACT EDITS (typed into DESIGN_B6b.md by T-B6b-1 before any code, each named in TYPED)
E1. 3.0 gains, as its last point: `Every test, break, key line and TO VERIFY line that stands in a block REVIEW CHANGE n or in a
    line DESIGNER (F-FIX-U2b) of a step is part of that step's own TESTS, BREAKS, KEY LINES and TO VERIFY; where a block and the
    text above it differ, the block is typed. The section's typist lists each such line in TYPED.`
E2. Line 131: `BREAKS SHARE: 76` becomes `BREAKS SHARE: 77`. Line 134: `B6b-B001 to B6b-B076` becomes `B6b-B001 to B6b-B077`.
E3. STEP 13, FILES: `whatifs/org/canon.py:episode_issues;` becomes `whatifs/org/canon.py:episode_issues; whatifs/contract.py:
    _answer, _bible_bad;`.
E4. STEP 13, THE TYPING gains, after its last sentence: `In whatifs/contract.py, directly above def _answer(row, choice):`
    `def _bible_bad():` / `    from whatifs import show as SHOW` / `    return [str(x) for x in SHOW.bible_issues(store().rows("Characters"))]`.
    `In _answer, as the FIRST lines inside if len(parts) >= 3 and parts[0].upper() == "CONTRACT" and parts[1].upper() == "FIX":
    (before the line that calls _drop_for_rewrite(parts[2]), which is NOT retyped):` K2, then
    `if bad:` / `    if row and row.get("id"): store().update("Owner_Actions", "id", row["id"], {"status": "OPEN", "answered_at": "", "answer": ""})`
    / `    return f"{parts[2]}: NOT rewritten - the character bible is unsafe ({bad[0][:120]}). A new script cannot pass while that row of tab Characters stands: nothing was dropped, nothing was paid. Correct the row, then tap Rewrite again (the card is open again)"`.
E5. STEP 13, KEY LINES gains: `K2 (contract._answer): bad = _bible_bad() if len(parts) > 3 and parts[3] == "script" else []`
E6. STEP 13, TESTS gains: `test_his_rewrite_tap_buys_nothing_while_the_bible_is_unsafe: an Episodes row and an ANSWERED
    Owner_Actions row with dedupe_key contract|<ep>|script; a character's philosophy set to "a kid detective":
    CON._answer(row, f"CONTRACT FIX {ep} script") returns words that hold "character bible is unsafe" and "tab Characters", the
    episode's status is NOT "DROPPED", the Owner_Actions row is OPEN again; with the seed text put back the same call returns
    "dropped: a fresh episode is written for its slot" and the status is "DROPPED"; with stage "quality" _bible_bad is not asked
    (patched to raise; CON._ran patched).`
E7. STEP 13, BREAKS gains: `- B6b-B077 whatifs/contract.py:_answer FIND bad = _bible_bad() if len(parts) > 3 and parts[3] ==
    "script" else [] REPLACE bad = [] - must fail test_his_rewrite_tap_buys_nothing_while_the_bible_is_unsafe. (ONE line as typed.)`
E8. STEP 13, MATRIX ROW: after `fails check canon_in_brief at the script gate` add `; his Rewrite tap on a script hold drops
    nothing and buys nothing while a row is unsafe`; after `fn:whatifs.org.canon.episode_issues` add ` fn:whatifs.contract._bible_bad`.
E9. STEP 13, TO VERIFY gains: `every pin in tests/ on the source text of _answer's FIX branch and on "CONTRACT FIX" /
    _drop_for_rewrite (search tests/, name each in TYPED): K2 sits BEFORE the old line, which keeps its text; _answer's callers
    pass a row with "id" (else the card is simply not re-opened); B7 step 4 later gives _drop_for_rewrite a why= - no clash.`
E10. Line 1689, after its last sentence add: `RULED by REVIEW_B6b_2 (27 Nov 2026): DQ-13a is REQUIRED - K2, its test and
    B6b-B077 of this step. Point (2) is ruled in REVIEW_B7_2 (K1 of B7's step 4 already refuses it; one test pins it).`
E11. 3.B: the heading's `BREAKS SHARE: 76; ids B6b-B001 to B6b-B076` becomes `BREAKS SHARE: 77; ids B6b-B001 to B6b-B077`; the
    cell row `| 13 | B071 | 1 |` becomes `| 13 | B071, B077 | 2 |`; `Section 4: 2. Total 76` becomes `Section 4: 3. Total 77`.
    The two count blocks (lines 1579 and 1738, "76") are overridden by this edit.
E12. 3.W, the row of change 13 (`an unsafe row of tab Characters (step 13): un-held by correcting that row ...`) gains before
    `; test`: ` - his Rewrite tap drops nothing until then and says so (K2)`.

## 5.4, ONLY WHAT ROUND 2 MOVED
Money: one known-wasted paid rewrite is now refused (E4). His words: the card answers him with what helps, in one message.
Enforceable: K2 has its test and its break. Older pins: E9. Nothing else of round 1's ten answers moved.

## REVIEW_B7.md - B7, round 1 (word for word)

VERDICT: CHANGES REQUIRED
# REVIEW_B7 - design review of N\DESIGN_B7.md (row R-B7; Fable 5.2, High; 27 Nov 2026; round 1)

Read: DESIGN_B7 whole (two halves), PACK_B7 whole, PACK_CHECKLISTS 5.4, PLACES_B7 R12 (459-492), DESIGN_B6b 505-520 + its K lines
and 3.I (1414-1429). Code read at HEAD 8276267 to test the memo's riskiest lines (nothing run): governor.py 149-154, memos.py 14-15 /
137-143 / 188-200 / 313-324, contract.py 1128-1137 / 1180-1185 / 972, episode.py 624-634 / 658 / the script gate, runner.py 47-49 /
320-330, schemas.py 99-101, opening.py 142, shorts2.py 99 / 447. NOT read: 02 (pack only, 7.11 point 5), BUILD_STATE's issue texts
beyond the first line PLACES R12 shows, the rest of `_proof_problem`, costguard.py, palace.py, floor.py.
FORM: Step 1 holds 9 https addresses (7 dated) - yes. Step 2 holds A-D and the word ORIGINAL (C) - yes. DEPENDS ON and BREAKS SHARE
lines - yes; 8+8+7+8+7+7+6+2 = 53 - counted, right. Misses 188 (step 6 K1-K5), 190 (step 2), 193 (step 6 K6-K7) - each has its step.

## THE CHANGES (the memo must ...)

1. STEP 4 K3 CANNOT RUN AS WRITTEN (a fault, read in the code). `governor.extras_allowed(est_inr, kind="extra")` (governor.py 149)
   needs a rupee figure and returns the pair `(ok, reason)`. `G.extras_allowed()` raises TypeError; and a pair is always true, so
   `not G.extras_allowed(x)` would never refuse. The memo must:
   - typing 3: `rewrite(ep, slot, failed, est=0.0)`;
   - K3 becomes `if not G.extras_allowed(float(est or 0))[0]: return False`;
   - K4 becomes `if not fix and stage not in ("assets", "hold") and RP.rewrite(ep, slot_iso, g["failed"], _ep_cost(ep)):`
     (`episode._ep_cost` exists at line 1135: the dropped episode's own Cost_Log sum is the measured price of writing the slot again);
   - B7-B027 FIND becomes `if not G.extras_allowed(float(est or 0))[0]: return False` (REPLACE unchanged);
   - `test_no_rewrite_when_the_month_allows_no_extra` patches `G.extras_allowed` to return `(False, "the month is full")` and asserts
     it was asked with the episode's Cost_Log sum;
   - COST LINE gains: "the governor is asked with the dropped episode's own measured sum (`_ep_cost`)". This also answers DQ-2 (below).

2. STEP 3 PASSES BEFORE THE LOOP IS CLOSED AND, ONCE RED, IS RED FOR EVERY LATER VIDEO FOR EVER. `issues()` reads every row of
   Memos and Sessions of all time, at the SCRIPT gate. (a) For the episode at the gate nothing is settled yet (the proofs are written
   by the settle of that very gate run): in the rehearsal the row would read "1 repairs on record: 0 proven, 1 waiting" - a PASS
   that proves nothing about this film. (b) One fault on the record (an invalid repair memo: runner.py 320-321 then sends none and
   the session is "ok"; or `REPAIR_MAX` set to 0 after a lawful repair, since K2 reads today's cell) holds EVERY later video at the
   script gate with a card he can only wave through, each time; the recipe forbids closing by hand: no way back to green. The
   sibling `takeaways_written` is `_org_gate(ctx, "final")`, judged for the episode. The memo must:
   - WHAT, first sentence: "the loop's record OF THIS VIDEO is recomputed from the tabs at the FINAL gate, when every repair of its
     script stage has met its gate.";
   - typing 1: `issues(ep, st=None, now=None)`; after `rs = MEM.rows(st)` the line `rs = [m for m in rs if m["episode_id"] == ep]`;
     (C) reads only Sessions rows of `ep` (the column's name is added to V9);
   - K2 becomes `p += [f"{c} of {e} was repaired {v} times (the book allows {int(row(c).get('tries') or 0)})" for (e, c), v in sorted(n.items()) if v > int(row(c).get("tries") or 0)]`
     (the book's row, never today's cell); B7-B019 FIND becomes `if v > int(row(c).get("tries") or 0)]`, REPLACE the same `+ 9`;
   - K3: `m["session_id"]` becomes `m.get("session_id")` in typing 1 (C);
   - typing 2: `summary(ep, st=None)`, the same filter; typing 3: `p = RP.issues(ctx.get("ep"))`, `RP.summary(ctx.get("ep"))`, the
     FEATURES row's stage is `"final"` (TO VERIFY V12: the final gate's `cctx` carries "ep"; if not, the key it does carry);
   - one more test `test_a_fault_on_another_videos_record_holds_nothing_here`; `test_a_third_repair_of_one_class_fails` becomes
     `test_a_second_repair_of_a_one_try_class_fails`; step 8's assert on the `problem_loop_closed` row stays (it is the final gate's);
   - 3.W row "PRODUCTION HELD": guard gains "judged for one video, at its final gate: a fault of the record holds that video once".

3. WITH THE ORGANISATION OFF THE LOOP WRITES MEMOS NOBODY CLOSES. `problem()` calls `MEM.write` directly; with `ORG_ON` FALSE no
   gate run settles it and `tried()` is always 0. 3.0 (ii) covers only `REPAIR_LOOP_ON`. The memo must: step 1 typing 2,
   `def on(): return S("REPAIR_LOOP_ON", bool) and S("ORG_ON", bool) and S("PALACE_ON", bool)` (runner.on's own two cells, runner.py
   49); one test `test_with_the_organisation_off_nothing_is_tried_and_no_memo_is_written`; V5 is struck (nothing rests on it).

4. A REPAIR RUN THAT CRASHES MUST NOT LEAVE THE VIDEO WORSE OFF THAN NO REPAIR. `RUN.work("D6" / "D13", "repair", ...)` can raise
   (LOAD: "no servable knowledge", runner.py 251; EMIT; LEARN, 357). In `refetch` that turns a film that would be held with a card
   (or pass) into a crashed episode; in `rewrite`, after the drop, `produce`'s own handler writes FAILED over DROPPED. The runner
   has already written its crash memo, so nothing is hidden. The memo must:
   - step 2 typing 1, last line: `try: return _plain(RUN.work(...))["man"]` / `except Exception as e: log(f"repair loop: the
     re-fetch run stopped ({type(e).__name__}: {e}) - the first fetch stands", "WARN", ep); return man`;
   - step 4 typing 3: `try: RUN.work("D13", "repair", ep, act, measure=m_repair, key="rewrite")` / `except Exception as e:
     log(f"repair loop: the rewrite run stopped ({type(e).__name__}: {e})", "WARN", ep); return any(r.get("episode_id") == ep and
     r.get("status") == "DROPPED" for r in store().rows("Episodes"))` / `return True`;
   - tests `test_a_repair_run_that_stops_leaves_the_first_fetch_and_no_crash`, `test_a_rewrite_run_that_stops_before_the_drop_is_the_hold_of_today`;
     one break each (the `return man` of the except -> `raise`; the `any(...)` -> `True`). BREAKS SHARE and 3.B are counted again.

5. STEP 5 K3: TWO CLASSES CAN GET ONE REF. `f"repair:{month}:{fid}:{stage}"[:40]` cuts after 24 characters of `fid:stage`: one
   check at "short" and at "short_file" with a name of 19+ characters, or two names alike in their first 24, are ONE item - the
   second class is never heard. The memo must: K3 becomes
   `f"repair:{iso(now)[2:7]}:{hashlib.sha1(f'{fid}|{stage}'.encode()).hexdigest()[:8]}:{fid}"[:40]`; `hashlib` joins the module
   imports of 3.0 (iii); B7-B034 becomes FIND `f"repair:{iso(now)[2:7]}:` REPLACE `f"repair::`; one test
   `test_two_classes_whose_names_start_alike_are_two_items`. In the same typing the title becomes `f"Check {fid} failed on {c['n']}
   videos in ..."` (a class the loop repaired did not "hold" a video; step 7's "held" in title and summary likewise: "failed").

6. STEP 7 K4 DROPS A REFUSED LESSON WITHOUT A WORD (`skip_invalid=True`); the kind is "never dropped silently". The memo must: K4
   becomes `done = PAL.add_many(items, "council", "accepted", st, now, inline=True, skip_invalid=True) if items else []` / `if
   len(done) < len(items): log(f"repair loop: the Palace refused {len(items) - len(done)} failure lesson(s) of " + ", ".join(i["key"]
   for i in items)[:200], "WARN")` / `return done`; V10 gains "what `add_many` returns (a list, one entry per item taken)".

7. THE ORDER AND THE FALL-BACK. Step 8 asserts the `problem_loop_closed` row, so "THE ORDER BINDS" must read: "1 before all; 2 and
   3 before 8; 5 before 7". The fall-back is ACCEPTED with one sentence added: "T-B7-2 then types 3 FIRST, then 4, then 5: step 5
   alone needs B6b (`whatifs/org/council.py` is not on HEAD 8276267 today) and must not keep the check waiting." With change 2
   step 3 still needs only step 1.

8. TO VERIFY, widened (each read by the typist before its step; false = DESIGN QUESTION, as 3.0 (vi)):
   - V2 gains: "K6's pair (`repair_refused`, `Episodes:<id>:DROPPED`) and K5's are taken by `memos.resolve` for a repair memo; the
     runner settles with no try (runner.py 327-328: `MEM.resolve(mid, dept, kind, ref, ...)`), so a refused pair STOPS the gate run -
     every pair of `proofs` is resolved once by hand in the step's first test before anything else is typed."
   - V7 gains: "the fresh episode of a dropped slot gets a NEW `episode_id` (K5 skips `m["episode_id"] == ep`); if the id is made
     from the slot: DESIGN QUESTION." (`stage` is `CK.restore(ep, out) if prev else None`, episode.py 658: read, holds.)
   - V9 gains: "a memo sent through a run's Out carries `session_id` on its Memos row; the Sessions column that names the episode."
   - V6 gains: "`floor.run` and its brief do not read `cctx["critique"]` (it is now the real one, not the pre-check's)."
   - new V11 (DQ-1): see the ruling. New V13 (step 5): "`shorts2.cadence` is asked at lines 99 and 447 (twice in that line);
     no caller is a page or a digest that must write nothing; `short_stop` three times in one tick writes one memo."
   - step 2 TO VERIFY gains the pin `"dropped for a rewrite (contract)"` (contract.py 1185: the default `why` keeps these words).

9. 5.4 QUESTION 10 HAS NO ANSWER IN THE MEMO. The memo must add "## 3.P WHAT ONLY REALITY ANSWERS (written as open issues by
   T-B7-3 in the record)": (a) how often a rewritten slot passes its gate (`summary`'s proven against refused - DQ-4); (b) whether 3
   failures in 30 days and 3 Shorts / 72 hours are the right counts (set without measured pairs: they are policy counts, said so);
   (c) what a real Drive failure reports - "broken" or "missing" (only "broken" is fetched again); (d) the thumbnail of a film he
   approves without its footage (DQ-3); (e) the rupees of one rewrite on a real bill (DQ-2).

10. 3.M AND 3.H MUST SAY WHAT 03 LINE 121's "production error" RESTS ON. `classes` counts only memos with `body["check"]`: a
    step that keeps crashing is never a class, never a lesson, never the Council's. 3.M's first row gains: "a production error
    (a crash) keeps B3's crash memo and today's two tries from the checkpoint; its class is NOT counted here - row F-B7b (3.H 1)".
    3.H point 1's last sentence becomes: "Issues 15 and 31 and the counting of crash classes in `classes` are ONE follow-up design
    row F-B7b (this role card, PLACES R12 + `runner._crash_memo` + `execute.py` as its pack), typed after T-B7-3; the other thirteen
    go to the deferred sweep's jobs. None needs anything from him."

## THE RULINGS ASKED FOR
- DQ-1: NO line in B6b, no supersede. B6b step 3 (`council.findings` K1) accepts PROPOSED takeaways of a run's own department; the
  gate's takeaway is D8's knowledge, the lesson is the check owner's and the writers' - two readers, one fact each. Step 7's "NOT
  DESIGNED TO THE LINE" note becomes V11: "an accepted `wraps.gate_lessons` takeaway is served to D8 only (read `runner._propose`'s
  departments); if it reaches the check's owner or D4 too: DESIGN QUESTION, step 7 waits." K5's place (before the findings) stays.
- DQ-2: no new line of `costguard.lines`, no allowance cell. The rewrite repeats lines that exist, at most 2 a month, and after
  change 1 the governor is asked with the measured sum, so it is spent only where the remaining slots still fit. T-B7-2 writes the
  measured sum in TYPED; if 2 x that sum is above Rs 150 (3% of Rs 5,000 - my limit, said plainly) it is a DESIGN QUESTION before
  step 4 is committed. Open issue 178 (a held or dropped video has no cost summary row) stays open and is named in TYPED.
- DQ-3: not designed here. An open issue for the pilot (3.P (d)); the card's words do not change (the thumbnail claim is unverified).
- DQ-4: NO second forced failure. 03 line 123 asks for one; the rewrite's proof road is the unit test with a patched writer
  (`the_fresh_episodes_gate_proves_or_refuses_the_rewrite`); its real rate is 3.P (a).
- V1-V10: V1, V3, V4, V8, V10 ACCEPTED as written. V2, V6, V7, V9 ACCEPTED with change 8's words. V5 STRUCK (change 3).
  Confirmed by my reading, the typist need not repeat: `memos.find` looks `check`, `stage`, `error_class` up in the body and takes
  `live=`; `_proof_problem` asks of kind "repair_memo" only that the ref IS a repair memo (so K4's order is right); `owner_card`'s
  buttons are (label, command) pairs (K5 right); `opening.marked` exists; `contract.run` has `write=`; `CLOSED` = KILLED, SKIPPED.
- THE 15 OPEN ISSUES: NONE becomes a step of this memo. Read by first line only (PLACES R12; the cut text was not opened): 15 and
  31 are the loop's family and need code this pack does not hold - row F-B7b (change 10), with the crash classes. 16, 23, 25, 36,
  52, 115, 157, 178, 204, 206, 207, 208 and 1 are not the loop's acts (a gate's stage, cache cost, unwired cells, pricing, release
  rows, pictures) - the deferred sweep. 207 and 208 are marked "-> B7, the repair loop" in the record: F-B7b's designer reads both
  whole first and takes them if they are repairs. This is said so that nothing is silently dropped; it needs nothing from him.
- THE SECTION-1 FALL-BACK: ACCEPTED with change 7.

## 5.4, ONE LINE EACH
1. Viewer / scoreboard: YES for steps 2, 4, 5, 6, 7; step 3 as written only grows the machine (it passes before the proof) - change 2.
2. His words: 146 (3.W) and "ONE automatic repair before a hold" (row 228) honoured; fewer cards, no new kind. 02 itself not read.
3. Enforceable: YES, except K3 of step 4 (change 1) and the check's scope (change 2).
4. Taste by a model: NO model call anywhere in the batch.
5. Finished file / pairs: no new measure of a film; the three counts are policy, without pairs - written into 3.P (change 9).
6. Money: one paid act, bounded 2 a month; the governor's gate was not callable - change 1; the floor's jury is saved, not added.
7. Reuse: YES (the gate's memo, the runner, `_drop_for_rewrite`, the card, `council.SOURCES`, the Palace's limit kind).
8. Older pins: 3.N names them; one more in change 8 (the dropped note's words).
9. Worst video still let through: a film he approves without its Short's footage under a thumbnail drawn for that footage -
   nothing holds it (DQ-3, 3.P (d)). A rewritten slot is a new script through every gate: no worse than any other video.
10. Reality: not written down - change 9.
THE THREE PLACES ATTACKED HARDEST: the paid act's money gate (found: change 1); what the new check judges and when (change 2);
what a proof tuple or a repair run does when the runner refuses it (changes 4, 8).

## REVIEW_B7_2.md - B7, round 2 (word for word)

VERDICT: APPROVED (with the exact edits below, typed into the memo by the first typing section)
# REVIEW_B7_2 - round 2 of N\DESIGN_B7.md (row R-FOLD-U2; Fable 5.2, High; 27 Nov 2026)

Judged: DESIGN_B7.md at sha256 f944fc46...eef613 (the "after" of FIX_U2b_REPORT; checked, the same file).
Read: FIX_U2b_REPORT whole, REVIEW_B7 whole; of the design only the edited lines by anchor: step 4 whole (342-403), the lines 148,
150, 171, 295, 296, 308, 569, table 3.B (632-640), the block headings. Code read, nothing run: whatifs/contract.py 1128-1152,
1180-1185. NOT read (caps of this job): the in-place text of steps 2, 3 (typing 1-3), 5, 6, 8, 3.M, 3.H, 3.W, 3.Q - edit E2 binds them.

## WHAT WAS CHECKED AND HOW
1. WORD FOR WORD: every non-blank line of the 10 changes and of the rulings (REVIEW_B7 14-127, 104 lines) was looked up in the
   design by a script (whole line, trimmed). 103 are there to the letter; the one that is not is the review's own heading
   "## THE RULINGS ASKED FOR", not a change. Each block stands at the end of its step under "it overrides the text above".
2. THE COUNT: 53 + 2 = 55 is right (B7-B054 step 2, B7-B055 step 4); line 78 and 3.0 (v) say 55. Table 3.B's cells and its
   sums line still say 53 - edit E10.
3. A FAULT OF THE FOLD, found: the renamed test was changed where its full name stood, but the breaks table of step 3 (line 308)
   still names `a_third_repair_of_one_class_fails` - a test that no longer exists. Edit E4.

## THE THREE OPEN ITEMS, RULED
A. STEP 4, "the automatic rewrite must not be bought by the bible line": K1 ALREADY REFUSES IT, and that must be pinned, not left
   to luck. K1 returns False when any failed check has no `BOOK` row with act "rewrite"; `row(fid)` is `BOOK.get(str(fid)) or {}`
   (line 150), and `canon_in_brief` - the check the bible line fails under (DESIGN_B6b step 13 K1) - is no row of `BOOK` and no
   member of `REWRITE` anywhere in this memo (searched: the name does not occur). So no new key line and no new break: one
   sentence and one test (edit E9). B7-B024 (`any` -> `all`) fails the new test too. BREAKS SHARE stays 55. The test builds
   its `failed` list by hand, so step 4 still needs nothing of B6b (the fall-back of change 7 stands).
B. THE IN-PLACE WORDINGS LEFT UN-RETYPED - are the override blocks enough for a typist? YES for prose (WHAT sentences, the V
   lines, 3.M's row, 3.H point 1, 3.W, the title's word "failed"): the block at the end of the step gives old and new exactly.
   NO for what a typist copies letter by letter: KEY LINES, signatures and the FIND cells of the breaks tables (BREAKS_B7.json is
   typed from the tables; a FIND that is not in the code voids its break). Those are retyped in place: edits E3 to E10.
C. The rulings on DQ-1 to DQ-4, V1-V10, the 15 open issues and the fall-back stand at the end of 3.Q word for word: nothing to add.

## THE EXACT EDITS (typed into DESIGN_B7.md by T-B7-1 before any code, each named in TYPED)
E1. 3.0 gains (vii): `Every test, break, key line and TO VERIFY line that stands in a block REVIEW CHANGE n or in a line DESIGNER
    (F-FIX-U2b) is part of its step's own TESTS, BREAKS, KEY LINES and TO VERIFY; where a block and the text above it differ, the
    block is typed. The section's typist lists each such line in TYPED.`
E2. Before typing a step, its typist retypes in the memo every line of that step's THE TYPING that its block changes and that is
    not named below (step 2 typing 1's last line: change 4, first dash; step 3 typing 1, 2, 3 and the first sentence of WHAT:
    change 2 - `issues(ep, st=None, now=None)`, the filter line, `m.get("session_id")`, `summary(ep, st=None)`,
    `RP.issues(ctx.get("ep"))`, stage `"final"`; step 5's title words: change 5; the V lines: change 8). Anchors not read by me;
    the blocks' text is exact. A block whose old words are not found = DESIGN QUESTION, as 3.0 (vi).
E3. Step 1 typing 2 (line 148): `def on(): return S("REPAIR_LOOP_ON", bool)` becomes
    `def on(): return S("REPAIR_LOOP_ON", bool) and S("ORG_ON", bool) and S("PALACE_ON", bool)`.
E4. Step 3: the line `K2 ...` (295) becomes
    K2 `p += [f"{c} of {e} was repaired {v} times (the book allows {int(row(c).get('tries') or 0)})" for (e, c), v in sorted(n.items()) if v > int(row(c).get("tries") or 0)]`
    The row B7-B019 (308): FIND `if v > tries(c)]` becomes `if v > int(row(c).get("tries") or 0)]`; REPLACE `if v > tries(c) + 9]`
    becomes `if v > int(row(c).get("tries") or 0) + 9]`; its test cell `a_third_repair_of_one_class_fails` becomes
    `a_second_repair_of_a_one_try_class_fails`.
E5. Step 4 typing 3: `rewrite(ep, slot, failed)` becomes `rewrite(ep, slot, failed, est=0.0)`; and
    `RUN.work("D13", "repair", ep, act, measure=m_repair, key="rewrite"); return True` becomes the three lines of change 4's
    second dash (`try: RUN.work(...)` / `except Exception as e: log(...); return any(...)` / `return True`), as the block has them.
E6. Step 4: K3 `if not G.extras_allowed(): return False` becomes K3 `if not G.extras_allowed(float(est or 0))[0]: return False`.
    K4 becomes K4 (episode.produce) `if not fix and stage not in ("assets", "hold") and RP.rewrite(ep, slot_iso, g["failed"], _ep_cost(ep)):`
E7. Step 4, row B7-B027: FIND `if not G.extras_allowed(): return False` becomes
    `if not G.extras_allowed(float(est or 0))[0]: return False` (REPLACE unchanged). B7-B028's FIND still matches the new K4.
E8. Step 4 COST LINE: the words "only when `governor.extras_allowed()`" become "only when `governor.extras_allowed(est)[0]` -
    the governor is asked with the dropped episode's own measured sum (`_ep_cost`)".
E9. THE BIBLE LINE (item A). Step 4 typing 2 gains, as its last sentence: `canon_in_brief is NEVER a member of REWRITE and
    never a row of BOOK with act "rewrite": a rewrite cannot change tab Characters (DESIGN_B6b step 13: "the character bible is
    unsafe: ..."), so K1 refuses every failed list that holds it and the hold of today stands.`
    Step 4 TESTS gains: `test_the_bible_line_never_buys_a_rewrite: failed = [("viewer_promise", "x"), ("canon_in_brief", "the
    character bible is unsafe: child characters are not allowed")] - RP.rewrite returns False, no Episodes row is DROPPED, no D13
    repair session; the same with canon_in_brief alone; and "canon_in_brief" not in RP.REWRITE and
    RP.row("canon_in_brief").get("act") != "rewrite". (B7-B024 fails this test as well; no new break.)`
E10. Step 7: K4 (569) becomes the three lines of change 6: K4 `done = PAL.add_many(items, "council", "accepted", st, now,
    inline=True, skip_invalid=True) if items else []` / `if len(done) < len(items): log(f"repair loop: the Palace refused
    {len(items) - len(done)} failure lesson(s) of " + ", ".join(i["key"] for i in items)[:200], "WARN")` / `return done`.
    3.B: the heading stays 55; `| 2 | B009-B016 | 8 |` becomes `| 2 | B009-B016, B054 | 9 |`; `| 4 | B024-B031 | 8 |` becomes
    `| 4 | B024-B031, B055 | 9 |`; `Section 1: 23. Section 2: 15. Section 3: 15. Total 53.` becomes
    `Section 1: 24. Section 2: 16. Section 3: 15. Total 55.`

## 5.4, ONLY WHAT ROUND 2 MOVED
Money: the paid rewrite's gate is now callable where the typist copies it (E6, E7) and cannot be bought by a failure it cannot
mend (E9). Enforceable: a break table that names a dead test or a FIND not in the code would have voided two breaks (E4, E7).
Older pins, his words, reality (3.P): as round 1 ruled; nothing moved.

## REVIEW_B7b.md - B7b, round 1 (word for word)

VERDICT: CHANGES REQUIRED
# REVIEW_B7b - design review of N\DESIGN_B7b.md (row R-B7b; Fable 5.2, High; 27 Nov 2026; not the memo's writer)
Read: DESIGN_B7b.md whole (two halves), REVIEW_B7.md 93-132, PACK_CHECKLISTS 5.4. Code read at HEAD 8276267 (nothing run):
memos.py 84-127, 137-215, 238-247, 275-283, 313-322, 341-360; schemas.py 16-22, 91-95, 220-222, 284-286; runner.py 199-204, 318-330,
400-406, 505-513; execute.py 5, 485-512; manage.py 7, 1335-1344; strategy.py 490-500; finance.py 76-83; contract.py 656-658, 896, 939;
episode.py 360-402; atmosphere.py 213-219; media.py 98-113; anim.py 147, 155-161; fixes.py 18-36; qc.py 150-174.
The form: Step 1 has 7 dated https addresses (>= 5); Step 2 has A, B, C with C marked ORIGINAL; DEPENDS ON and BREAKS SHARE stand.
The design is sound in its idea (one book of stops, one road, a rollback on the record, two repairs of faults). Five places are
wrong against the code as it stands today; each change below gives the exact text. No change needs anything from the owner.

## THE CHANGES (the memo must ...)

1. STEP 1 AND STEP 2 - A STOP IS NAMED BY WHAT IT IS, NOT BY "HAS error_class" (V11 IS FALSE).
   Fact: `error_class` is also written by strategy.py 496 (`strategy_stuck`), finance.py 81 (`cost_overrun`), risk.py 166 (the risk's
   kind) and ladder.py 414 (`followup_overdue`). K1 as written counts each of them as "a run that stopped", sends it to the Council as
   "... stopped N times", and step 2's K1 would mark a cost or risk memo of a failed video as told. Exact text:
   (a) Step 1 typing 1 becomes: `SKIP = ("ContractBreach", "ShortStop")` and
       `def _stop(m): b = m["body"] or {}; return m["type"] == "problem_memo" and bool(b.get("error_class")) and not b.get("check") and b["error_class"] not in SKIP and str(m.get("dedupe_key") or "").startswith(("crash|", "rollback|"))`
   (b) Step 1 K1 becomes: `if not _stop(m) or str(m.get("updated") or "") < since: continue`
   (c) Step 2 K1 becomes: `live = [m for m in MEM.find(st, type="problem_memo") if m["episode_id"] in ids and _stop(m)]`
   (d) Step 1 WHAT, first sentences become: "`stops` counts the memos `_stop` takes: a crash and a run never finished (their key
       starts `crash|`, runner.py 204 and 513) and a rollback (step 3, key `rollback|`). NOT counted: `ContractBreach`, `ShortStop`, and
       every other memo that carries `error_class` for another reason (Strategy's `strategy_stuck`, Finance's `cost_overrun`, Risk's
       kinds, the ladder's `followup_overdue`)."
   (e) Step 3, the PINS line: "its body has no `error_class` (V11)" becomes "its key is `strategy_stuck|...`: `_stop` does not take
       it"; V11 is struck.
   (f) Tests: `a_gates_memo_is_never_a_stop_class` types its memo with a `crash|` key; NEW
       `test_a_memo_of_finance_risk_strategy_or_the_ladder_is_never_a_stop_class`.
   (g) Breaks: B7b-B001 FIND `and not b.get("check") and b["error_class"]` REPLACE `and b["error_class"]`; B7b-B002 FIND
       `and b["error_class"] not in SKIP and` REPLACE `and`; B7b-B011 FIND `if m["episode_id"] in ids and _stop(m)]` REPLACE
       `if m["episode_id"] in ids and m["body"].get("error_class")]`; NEW B7b-B030 repairs.py FIND
       ` and str(m.get("dedupe_key") or "").startswith(("crash|", "rollback|"))` REPLACE (nothing) -> the new test.

2. STEP 2 - THE RULING ON DQ-2 / V4: `note_owner_told` STOPS ONLY THE FIRST CARD. THE ALARM MUST TAKE ITS MEMOS OFF THE CARD ROAD,
   AND ONLY AFTER THE MAIL WENT.
   Fact (memos.py 127, 353-355): `note_owner_told` writes `owner_notified` alone - `reminders` is untouched (K3 stands, the written
   fall-back is struck). But a told memo at his level is sent again as a REMINDER once its `sla_due` is late and `reminders <=
   ORG_OWNER_REMINDS_MAX` (2): up to three cards a memo, three memos a class. "No card follows" is true for one window (72 h) only.
   Second fact: K4 marks the memos BEFORE `NT.mail` is called; a mail that raises leaves memos marked as told that he was never told.
   The ruling: the filter that already exists (memos.py 352, `owner_visible` - the one step 3's K3 rests on) is the road. Exact text:
   (a) Typing 1 becomes: `alarm(eps, st=None, now=None)` -> `(send, lines, mids)`: K2a; `st = st or store(); now = now or now_utc()`;
       `ids = ...` as written; K1 (change 1c); K2b; K3; `return True, sorted({...as written...}), [m["id"] for m in live]`. NO K4 in it.
       K2a `if not on(): return True, [], []` (FIRST line: with the loop off no tab is read)
       K2b `if not live: return True, [], []`
       K3  `if all(int(m.get("reminders") or 0) > 0 for m in live): return False, [], []`
   (b) NEW `told(mids, st=None, now=None)`: `st = st or store(); now = now or now_utc()`; K4:
       K4 `for i in mids: MEM.note_owner_told(i, "the pipeline's alarm (3 failed tries)", st, now); st.update(MEM.TAB, "id", i, {"owner_visible": ""})`
   (c) Typing 2: K5 becomes `try: send, why, mids = RP.alarm(eps)` / `except Exception as x: log(...as written...); send, why, mids = True, [], []`;
       NEW K8, directly after the `NT.mail(...)` statement and before `set_setting("FAIL_MAIL_AT", iso())`:
       K8 `try: RP.told(mids)` / `except Exception as x: log(f"repair loop: the alarm's memos were not marked ({type(x).__name__}: {scrub(x)[:120]}) - their cards go as before", "WARN")`
   (d) WHAT: "is marked as told (`memos.note_owner_told`), so the watchdog sends no card for it" becomes "is marked as told and taken
       off the card road (`owner_visible` empty: memos.py 352 - `note_owner_told` alone stops only the first card, line 355 would
       remind), AFTER the mail call returned". MATRIX ROW becomes: "| A run that keeps stopping reaches him by ONE road: the alarm and
       its 3-day clock while production stands - its memos never become cards; else the card | `fn:repairs.alarm`,
       `fn:repairs.told`, `fn:manage.failure_watch` | test |".
   (e) 3.W KNOWN EDGE becomes: "a crash memo the alarm marked never becomes a card. It is closed by a later finished run (runner.py
       329-330) or by its episode's own state (`memos.sweep_episodes`), and its class is still counted by `stops`. If production
       comes back while that one video stays FAILED, its memo rests off his list (3.P (e)). A card he already held for one of the
       three stays until he answers it. Other videos of the class have their own memos and their own road."
   (f) Tests: `..._and_no_card_follows` ages the memos PAST `sla_due` and runs `MEM.watchdog` four times: no `org_stuck`; NEW
       `test_a_mail_that_fails_marks_no_memo` (`NT.mail` raises: `owner_notified` empty, `owner_visible` True on each).
   (g) Breaks: B7b-B008 FIND `if not on(): return True, [], []` REPLACE `if False: return True, [], []`; B7b-B010 FIND
       `; st.update(MEM.TAB, "id", i, {"owner_visible": ""})` REPLACE (nothing) -> and_no_card_follows; B7b-B014 FIND
       `"WARN"); send, why, mids = True, [], []` REPLACE `"WARN"); raise`; NEW B7b-B031 manage.py FIND `try: RP.told(mids)` REPLACE
       `try: pass` -> and_no_card_follows; NEW B7b-B036 manage.py FIND `send, why, mids = RP.alarm(eps)` REPLACE
       `send, why, mids = RP.alarm(eps); RP.told(mids)` -> a_mail_that_fails_marks_no_memo.
   (h) TO VERIFY: V4 becomes "CONFIRMED by the review: `note_owner_told` leaves `reminders`; `MEM.TAB` is memos.py's tab name; an
       empty `owner_visible` is read as False (memos.py 34) and a recurrence does not write it back (memos.py 96-98)". V5, V6, V7 are
       CONFIRMED (core.py 54; manage.py 7; memos.py 352-355 and runner.py 329-330).

3. STEP 3 - FOUR LINES AGAINST THE CODE.
   (a) V10 IS TRUE ONLY FOR A CHANGED BODY. memos.py 93-94: a second write with the same `body_hash` (schemas.py 220: subject, body,
       done_when, constraints, urgency) and the same `session_id` (empty here) returns "unchanged" - a second rollback of the same
       target to the same value for the same reason would NOT be counted. Typing 2: `"where": f"execute {t}"[:200]` becomes
       `"where": f"execute {t} change {row['change_id'] or row['id']}"[:200]`. The test `a_second_rollback_..._one_attempt_more` uses
       the SAME new value and the SAME `why`. NEW B7b-B032 repairs.py FIND ` change {row['change_id'] or row['id']}"[:200]` REPLACE
       `"[:200]` -> that test.
   (b) A TARGET THAT IS GONE IS NOT A CHANGE TAKEN BACK (`_rollback(..., gone=True)`: execute.py 486, 512; 166-167 "withdrawn or
       replaced"). K7's first line becomes
       `try: from whatifs.org import repairs as RP; (None if gone else RP.rollback_memo(row, why, note, st, now))`.
       NEW test `test_a_target_that_is_gone_leaves_no_rollback_memo`. B7b-B021 FIND
       `(None if gone else RP.rollback_memo(row, why, note, st, now))` REPLACE `None`; NEW B7b-B033 execute.py, the same FIND, REPLACE
       `RP.rollback_memo(row, why, note, st, now)` -> the new test.
   (c) THE MEMO IS CLOSED AS ITS SENDER (schemas.py 20: holder, owner or verifier; a problem memo's verifier is its sender, memos.py
       151; `sweep_episodes` does the same, memos.py 322). Typing 3: `MEM.resolve(m["id"], row["dept"], ...` becomes
       `MEM.resolve(m["id"], m["from_dept"], ...`. NEW test `test_a_verified_change_by_another_department_closes_it_too`; NEW
       B7b-B035 repairs.py FIND `MEM.resolve(m["id"], m["from_dept"],` REPLACE `MEM.resolve(m["id"], row["dept"],` -> the new test.
       With this V9 is CONFIRMED (`_proof_problem` asks of "repair_verified" only a ref of 3 characters: memos.py 186-200, line 9).
   (d) THE LESSON'S WORDS MUST BE TRUE. `n` is the attempts of memos UPDATED inside the window (not attempts inside it), and a
       verified change may stand between two rollbacks. Typing 4: the title becomes
       `f"Own data: {target} was taken back {c['n']} times, the last inside {days} days"[:120]`; the summary's first sentence becomes
       `f"The engine changed {target} and took the change back {c['n']} times, the last inside {days} days. "`. Step 1 typing 3: the
       title becomes `f"{k[0]} {k[1]}: {k[2]} {c['n']} times, the last inside {S('FAILURE_LESSON_DAYS', int)} days"[:120]` (true for a
       crash, a run never finished and a rollback alike). `ROLLBACK_LESSON_MIN`'s description: "inside FAILURE_LESSON_DAYS" becomes
       "with the last inside FAILURE_LESSON_DAYS".
   V8 CONFIRMED (schemas.py 284 keeps False; risk.py 165 writes such a problem memo today; memos.py 352 filters). V12 CONFIRMED
   (execute.py 5). V13 CONFIRMED (runner.py 203). V14 stays with the typist.

4. STEP 4 - THREE LINES.
   (a) THE `redo` LINE IS NOT MOVED. K1 does not read `redo`; moving a line of a PROTECTED file for nothing is a pin risk. Typing 1
       becomes: "directly before `for i in sorted(targets):` stands K1. Nothing else of the function changes." V15 becomes "`foot`
       stands above K1 (CONFIRMED: episode.py 372)".
   (b) A SCENE THAT BORROWS A HERO SCENE'S PICTURE IS REPAIRED AS TODAY. `anchor_of` (episode.py 365-366) sends a flagged scene with
       no picture of its own to the nearest earlier picture; when that is a hero scene's, K1 as written drops the repair of a scene
       that is not under the clip. K1 becomes
       `kept = {i for i in targets if i < len(shots) and shots[i]["type"] == "kling" and i in f["clips"] and i in f["img"]} - {anchor_of(i) for i in (idx or []) if i not in f["img"]}; targets -= kept      # v12 B7b (issue 207): a picture under a clip that exists is bought only with that clip, once`
       NEW test `test_a_scene_that_borrows_a_clips_picture_is_repaired_as_before`; NEW B7b-B034 episode.py FIND
       ` - {anchor_of(i) for i in (idx or []) if i not in f["img"]}` REPLACE (nothing) -> the new test.
   (c) THE NEW IMPORT IN `media.still` IS GUARDED AS ITS NEIGHBOUR IS (media.py 100-101): typing 3's import becomes
       `try: from whatifs.anim import NOBODY as _nb` / `except Exception: _nb = ""`. The test `media_still_sends_...` builds its
       request with anim's own function (anim.py 155-161), never a typed string, and asserts the sentence is held ONCE (after the
       cut `media.still` 109-113 puts the lock and the look words back BEHIND it; the length stays inside the budget).
   V17 CONFIRMED for the join (anim.py 161); who calls `media.still` with that text is not read - the test above carries it.

5. 5.4 QUESTION 10 HAS NO ANSWER, AND THE COUNTS MOVE. The memo must add "## 3.P WHAT ONLY REALITY ANSWERS (written as open issues by
   T-B7b-2 in the record)": (a) how often a hero clip is flagged `vision_mismatch` alone and stays as it is (DQ-1) - then a paid
   re-make of picture and clip is designed together with the paid repair's own cost line; (b) `ROLLBACK_LESSON_MIN` 2 and the stop
   class's number are policy counts without measured pairs, said so; (c) whether a real three-failure stop has live crash memos at
   all or goes the "as before" road; (d) whether a second alarm three days later reaches him while the first is unanswered (the key
   `pipeline_stop|fails`; HEAD's behaviour, not read); (e) how often a memo the alarm marked rests off his list after production came
   back; (f) a rollback memo whose target is never changed again rests at his level off his list (as board.py 211's does).
   BREAKS SHARE becomes 36 (ids to B7b-B036): step 1 eight, step 2 nine, step 3 thirteen, step 4 six; section 1 17, section 2 19;
   3.B is counted again. The table's sizes are estimated again by the designer. After "THE ORDER BINDS" add: "T-B7b-2 types step 4
   first and step 3 only on a base that holds step 1's commit."

## THE RULINGS ASKED FOR
- DQ-1: ACCEPTED AS DESIGNED - a hero scene flagged `vision_mismatch` alone buys nothing. Read: `qc` judges frames cut from the
  MASTER (qc.py 152-155; a hero scene 2 s into its clip), so HEAD's new picture changes no judged frame; `fixes.auto_fix` then counts
  the purchase as a change, checks again, and round 2 buys it again (fixes.py 29-34). With K1 `repair_assets` returns 0, the loop
  ends, the same `chk` stands: the video's road is the same as at HEAD, without the rupees. The other road (picture AND clip for a
  mismatch) is a new paid act and the paid repair has no line (5.4 question 6): NOT in this row - 3.P (a).
- DQ-2: change 2. K3 stands; the fall-back is struck.
- DQ-3: step 3 does NOT wait. `"owner_visible": False` is taken on a problem memo (V8 confirmed).
- DQ-4: ACCEPTED - `Abandoned` is counted. It is its own class by K2 (the error is in the key), never mixed with a code crash, and
  "a run that never finished three times" is a production error of 03 line 121. Not a word of `SKIP`.
- ISSUE 16: "covered elsewhere" CONFIRMED. The issue: `promise_paid` is judged at the final gate, a failure costs picture money
  first. contract.py 896 holds the row `("viewer_promise", "script", p_viewer_promise, ...)` - the thumbnail's promise on screen by
  `PROMISE_BY_SEC`, judged at the SCRIPT gate "before any picture is paid" (656-658); `promise_paid` stays at "final" (939) for the
  finished file. The record line gains "covered by V1 (`viewer_promise`, script gate); confirmed by the B7b review".
- ISSUE 157: "covered elsewhere" CONFIRMED. The issue: nothing escalates an overrun (no memo). finance.py 76-83 `_overrun_memo`
  builds a problem memo from D11 ("A video cost more than its estimate"), called at line 100; BUILD_STATE 6596 names it "(c) THE
  OVERRUN BECOMES A MEMO (issue 157". The record line gains "covered by V4 (`finance._overrun_memo`); confirmed by the B7b review".
  (Its key is `overrun|...`: after change 1 it is never a stop class.) AFTER STEP 4's record line gains both.
- THE SEVEN SOURCES REUSED BY TITLE: ACCEPTED as the form of Step 1 for a follow-up row. They are B7's own reading, the memo says
  plainly that nothing was opened again and that no number rests on them; opening them again would be waste (his item 107). I did
  not open them either.
- 52 and 115 (3.H): the designer's finding that both ARE loop acts and need their own row (cite.py, release.py) is taken as
  written; the coordinator holds that row. Nothing is dropped.
- V1-V17: V1 the store's row has `updated`, `attempt`, `to_depts`, `links`, `dedupe_key`, `reminders` (memos.py 104-109) - "as
  `classes` reads it" stays with the typist. V2, V3, V14, V16 stay with the typist as written. V4 change 2. V5, V6, V7, V8, V12, V13
  CONFIRMED. V9 CONFIRMED with change 3c. V10 change 3a. V11 FALSE (change 1). V15 change 4a. V17 change 4c.

## 5.4, ONE LINE EACH
1. Viewer / scoreboard: YES for 2 and 4 (his time; money only on pictures that are seen; no face in a place scene); 1 and 3 serve
   03 line 121 through the Council - only after change 1 (as written they count Finance's and Risk's memos as stops).
2. His words: item 146 (3.W) honoured; fewer messages, no new kind, nothing asked of him. 02 itself not read.
3. Enforceable: NO in three places as written (changes 1, 2, 3a); YES after them.
4. Taste by a cheap model: none - no model call in the memo.
5. Finished file: YES - 207's rule rests on `qc` judging the master's frames (read). No new measure with a limit; the counts are
   policy counts (3.P (b)).
6. Money: no new paid act; 207 saves a picture a round; DQ-1's other road refused for want of a line.
7. Reuse: YES - B7's `classes` / `source` / `lessons`, `memos.find`'s `error_class`, `note_owner_told`, the filter of line 352.
8. Older pins: named per step; `OLD_REPAIR`; change 2 K2a keeps the loop-off road free of any new read; `with_directive` gains a
   keyword with a default.
9. The worst video still let through: a hero clip that does not fit its line (as at HEAD); `vision_mismatch` stays red in `chk`.
10. Reality: missing - change 5.

## REVIEW_B7b_2.md - B7b, round 2 (word for word)

VERDICT: APPROVED (with the exact edits below, typed into the memo by the first typing section)
# REVIEW_B7b_2 - round 2 of the design review of N\DESIGN_B7b.md (row R-B7bc-2 (a); Fable 5.2, High; 27 Nov 2026; not the memo's writer)
Read: N\FOLD_B7b_REPORT.md whole, N\REVIEW_B7b.md whole, DESIGN_B7b.md lines 75-96, 150-200, 213-219, 226-232, 282-286, 336-341,
356-375, 383-398 (the file's sha256 is 6376aaff...de81f918 = the fold report's FINAL: it is as the fold left it). Nothing run.
Code: not read again for this memo (round 1 read it; HEAD is still 8276267).

## WHAT STANDS
The five changes are in. Checked by me by exact search, each found once where the report says: change 1 (a) (b) (c) (d) (e) (f) and
B7b-B030; change 2 K2a, K2b, K3, K4, K5, K8, the WHAT, the MATRIX ROW, the KNOWN EDGE, both tests, B008, B010, B014, B031, B036 and
V4 to V7; change 3 (a) `change {row['change_id'] or row['id']}`, (b) K7's `None if gone else`, (c) `m["from_dept"]`, (d) both
titles, the summary and the setting's words (lines 215-216, wrapped), the three new tests, B032, B033, B035, V11 struck; change 4
(a) (b) (c), the new test, B034; change 5 the section 3.P with (a) to (f), BREAKS SHARE 36, 3.B 8 / 9 / 13 / 6 = 17 + 19, ids to
B7b-B036, the sentence after THE ORDER BINDS. B7b-B009's FIND is a prefix of the new K3: it still matches once (the report's note).
Taken from the report's APPLIED lines and its sha chain, not read again line by line: 1g-B001, 1g-B002, 1f, 3a-test, 3c-V9, 3-V8,
4a-V15, 4c-V17.

## THE EDITS (exact; none changes a key line, a test or a break; BREAKS SHARE stays 36)
1. THE SIZES (the fold's one NOT APPLIED item). No check, script or cap reads this column - it is an estimate for the reader. So
   the memo is NOT wrong without it; the text is given so the table agrees with the five changes. Counted from the fold: step 1
   +2 code lines (`_stop`), +1 test; step 2 +5 code lines (`told`, K2a, K8's two lines, the third value), +1 test and the watchdog
   part; step 3 +1 code line, +2 tests and the same-value clause; step 4 +1 code line (the guarded import), +1 test and "held ONCE".
   In the table: `25 + 90` becomes `27 + 105`; `20 + 110` becomes `25 + 135`; `45 + 130` becomes `46 + 160`; `8 + 110` becomes
   `9 + 130`. In the SECTIONS line: `T-B7b-1 = steps 1-2 (45 + 200). T-B7b-2 = steps 3-4 (53 + 240).` becomes
   `T-B7b-1 = steps 1-2 (52 + 240). T-B7b-2 = steps 3-4 (55 + 290).` The column's head `Size, my estimate (code + tests)` becomes
   `Size, an estimate (code + tests; counted again in review round 2)`.
2. 3.Q, DQ-2 (line 372). The whole line
   `- DQ-2 (step 2): K3 rests on V4 (`note_owner_told`'s body, not read). The fall-back is written in the step.`
   becomes
   `- DQ-2 (step 2): RULED by the review (change 2). K3 stands: `note_owner_told` leaves `reminders` (V4 CONFIRMED). No fall-back is written in the step - it is struck. The alarm's memos leave the card road through `told` (K4), called after the mail (K8).`
3. 3.Q gains ONE last line (the fold left the rulings out; DQ-3's "the step waits" would stop a typist for nothing):
   `- RULED IN N\REVIEW_B7b.md (round 1): DQ-1 accepted as designed (the other road is 3.P (a)); DQ-2 as its line says; DQ-3 the step does NOT wait (V8 CONFIRMED); DQ-4 accepted - `Abandoned` is counted, not a word of `SKIP`.`
4. STEP 2, the FILES line (line 157): `` `repairs.py`: `alarm` (new) `` becomes `` `repairs.py`: `alarm`, `told` (both new) ``.
5. 3.H, issues 16 and 157, and the record (round 1 confirmed both; as folded the record never gets their lines).
   Line 386 (issue 16): its last sentence `I read the located line only.` becomes
   `CONFIRMED by the review: contract.py 896 holds the row at the SCRIPT gate (656-658), `promise_paid` stays at "final" (939).`
   Line 389 (issue 157): `Not read. If no overrun memo exists there: the deferred sweep.` becomes
   `CONFIRMED by the review: `finance._overrun_memo` (finance.py 76-83, called at line 100); its key `overrun|...` is never a stop class.`
   AFTER STEP 4: after the words `(N\DESIGN_B7b.md 3.H)";` add
   `issue 16 gets "covered by V1 (`viewer_promise`, script gate); confirmed by the B7b review" and issue 157 gets "covered by V4 (`finance._overrun_memo`); confirmed by the B7b review";`
6. (typed AFTER edit 5 - edit 5's anchor is inside the words this one replaces) AFTER STEP 4, issues 52 and 115 (they are designed now: N\DESIGN_B7c.md, whose own record line writes "CLOSED in B7c").
   `and 52 and 115 get "-> the loop's follow-up row (N\DESIGN_B7b.md 3.H)"` becomes
   `and 52 and 115 get "-> B7c (N\DESIGN_B7c.md)" - only where the line does not already say "CLOSED in B7c"`.

## NOT AN EDIT
- 3.0 (v) "except where this memo WRITES the fall-back": no fall-back is written in this memo any more; the clause is empty and
  stays as it is (DESIGN_B7 3.0 binds word for word).
- 5.4: nothing new. Question 10 is answered by 3.P; question 3 is YES after the fold.

HANDOVER: none open for this memo. A typing section types edits 1-6 into the memo first (text only), then types its steps.

## REVIEW_B7c.md - B7c, round 1 (word for word)

VERDICT: CHANGES REQUIRED
# REVIEW_B7c - design review of N\DESIGN_B7c.md (352 lines, read whole in two halves), row R-B7c; Fable 5.2, High; 27 Nov 2026.
I did not write the memo and typed no code. Round 1. Five changes; step 1 is sound as written, step 2 has two holes (changes 1, 2).

THE FORM: Step 1 has 7 dated https addresses (5 needed; reused from DESIGN_B7, none opened again - said plainly by the designer).
Step 2 has designs A, B, C, with C marked ORIGINAL and chosen. DEPENDS ON is there (B7 BUILT, `repairs.on()`; both steps STOP without
it). BREAKS SHARE: 24 = 12 + 12, counted by me from the two tables. Against DESIGN_B7b 3.H: issue 52 asks ONE automatic re-ask before
a citation miss holds a video, the `BOOK` "rewrite" row refused - step 1 is exactly that; issue 115 has two halves (the next clean
Short "closes" it; he is never told which Short is missing where) - step 2 answers both.

## THE CHANGES (each exact)
1. DQ-3 / V7 - A SECOND RISK THE MEMO DOES NOT NAME, THE CHECK MADE FIRST, AND A WRITTEN FALL-BACK.
   Why: K6 lifts the memo to level 2 in the SAME pass that writes it, and `memos.holders` (memos.py 55) gives a level-2 memo to
   ["owner"] only. So the settle (K5) ALWAYS runs on a memo held by the owner. V7 asks only about the proof form; whether
   `memos.resolve` lets `by` = "D9" close a memo at level 2 is not asked anywhere. HEAD's own precedent for the form: `memos.
   sweep_episodes` 320-322 - `resolve(m["id"], m["from_dept"], "repair_verified", f"Episodes:{id}:{s}", ...)` over every live problem
   memo, no level filter. NOT READ BY ME (cap): `memos.resolve` and `_proof_problem` past line 204 - so this is not settled here.
   The memo must replace V7 by:
   "V7 - FIRST ACT OF STEP 2, before a line is typed: read `memos.resolve` whole and `memos._proof_problem` to its end, and write
   `test_his_keep_sends_it_once_more_and_the_memo_closes_when_it_is_up` first. Two answers go into TYPED: (a) kind `repair_verified`
   with a ref `Release_Sheet:<sid>:<platforms>` is accepted for a problem memo WITHOUT `check`; (b) it is accepted from `by` = "D9"
   while the memo is at LEVEL 2 (K6 puts it there in the pass that writes it; `memos.holders` gives level 2 to the owner; HEAD's
   precedent is `memos.sweep_episodes` 320-322). FALL-BACK, WRITTEN: (a) false because the ref wants another SHAPE that a row of tab
   `Release_Sheet` can give - K5's ref and the test's `starts "Release_Sheet:"` line take that shape, said in TYPED, nothing else
   moves. (a) false for any other reason, or (b) false - STEP 2 WAITS (a memo only his Drop can close is issue 115 again); step 1 is
   typed and handed over alone; TYPED quotes the refusing line word for word."
   and DQ-3's line becomes: "DQ-3 (step 2): V7, both halves; the fall-back is written there."
2. STEP 2 - PAST THE WINDOW THE MEMO CAN NEVER CLOSE AND HIS LIST KEEPS A LINE NOBODY CAN ACT ON.
   Why: past `LADDER_WINDOW_DAYS` `again` sends nothing (K7) and `settle` skips the Short, so the sheet can never say "up". If he
   never answers, the memo stays live at his level for good (reminded up to `ORG_OWNER_REMINDS_MAX` times, then resting on his
   list); if he taps Keep he is told to tap Drop. A line that asks him for a tap that changes nothing is manual work (repo rule 4).
   The memo must add to STEP 2 (WHAT, the typing of `_missing_settle`, one test, one break):
   "PAST THE WINDOW the memo closes itself: `_missing_settle` also returns the close when the Short is older than
   `LADDER_WINDOW_DAYS` and still missing - nothing can be sent any more, the sheet keeps FAILED, and `memos.owner_sweep` clears his
   card at the next watchdog pass (memos.py 266-273). Kind and ref: NAMED BY THE DESIGNER from `_proof_problem` (candidate read at
   memos.py 320: `episode_closed`; its proof rule is V7's reading). Test `test_past_the_window_the_memo_closes_itself_and_his_card_is_cleared`;
   break B7c-B025 on that clause; BREAKS SHARE: 25; 3.B's count follows."
   and K7's sentence ends "... older than {n} days." (the words "Drop it clears it from your list." go: the memo closes by itself).
3. STEP 2, typing 5 - HIS KEEP'S ANSWER SAYS WHAT COMES NEXT. `again`'s last `return` becomes:
   `return f"kept: {sid} is sent once more to {', '.join(NAMES[p] for p in ps)} at the next pass; you are told again if it still does not go up"`
   Why: true by HEAD - his Keep re-arms one reminder and a new clock (memos.py 291-292) and the memo stays live while the sheet
   says FAILED; without the words he cannot know a failed extra try comes back to him. The test's "sent once more to Instagram
   Reels" still matches.
4. STEP 2, typing 2 and 5 - NAME THE IMPORT. `_missing_emit` (K3) and `again` call `RP.on()`; the memo's one sentence on imports
   names `from whatifs.org import ...` only in general. Add to typing 1: "`_missing_emit`'s inner function and `again` each start with
   `from whatifs.org import repairs as RP` (as step 1's K1)."
5. TO VERIFY GAINS THREE LINES (each with its written road):
   "V14 (DQ-2) `canon.episode_issues`: can `canon_in_brief` fail ONLY because the must id's citation is unverified while the call-back
   line IS in the script? Yes or no goes into TYPED. Either way NO clause is added to `again_due` in this section (it has no test and
   no break here): a yes is an open issue for the loop's next row.
   V15 (DQ-5) is the class memo `gate|release|release_sheet` `owner_visible`? If yes he could get two lines for one Short (the class
   and the Short's own): said in TYPED and written as an open issue; the step is still typed.
   V16 `python tools/plan_guard.py` before the tests: the new top-level names (`again`, `missing`, `judged`, `MARK`, `AGAIN`,
   `AGAIN_SYS`, `MISSING`, `TOLD`) against its no-duplicate rule; and V1 gains: the ask tap takes a plain-string system
   (`CITE.AGAIN_SYS`) as it takes a `prompts.Packed`. A clash = the name gets the prefix `cite_` / `short_`, said in TYPED."

## THE SIX DESIGN QUESTIONS
- DQ-1 (money): ANSWERED, no change. The second ask is production's own retry of a step whose miss HOLDS the video, not a growth
  extra: repo rule 2 asks `governor.extras_allowed()` only "if it is an extra", and counts retries inside the Rs 5,000 through the
  line - which the memo has (`cite_again`, long and ladder, own switch, fake reply). Planned Rs 6, hard bound Rs 18 a long video:
  both figures go into the pull request's cost table as the memo's COST LINE already words them. Rs 6 and the count 1 are unmeasured
  and are 3.P 1's open issue. V2 false = step 1 waits (3.0 (iv)); the typist never picks a route or a model.
- DQ-2: ANSWERED by change 5 (V14): `canon_in_brief` stays out of this section either way.
- DQ-3: NOT SETTLED BY ME (lines not read, cap) - change 1 makes it the first act and writes the fall-back.
- DQ-4 (skip the Council): YES. The Council cannot upload or reconnect a platform. K6's `range(2)` is right on every base I read:
  HEAD's `_next_level` (memos.py 70-71) goes 0 -> 2 while C is not wired and 0 -> 1 -> 2 once it is; B6b's typed one (PATCH_B6b
  440-441, 538) sends a problem memo 0 -> 2; a second `escalate` at level 2 returns the memo unchanged (memos.py 241).
- DQ-5 (the class memo's closing rule stays): YES, with V15. Changing `_gate_settle` is wider than issue 115 needs.
- DQ-6 (one more try per tap, no automatic fourth try): YES. An automatic try multiplies the one risk that stays (3.P 3: a platform
  that took the file but answered with an error is posted twice); behind his tap it is at most one a tap, inside the window.

## THE THIRTEEN TO VERIFY LINES
Settled by what I read: none in full. Partly: V7 (change 1; the form is HEAD's at 320-322); V9 (`memos.write` 91-99: a live recurring
memo written by another run is "recurred" - attempt + 1, subject / body / evidence replaced, level and `owner_notified` not touched;
so each later failed pass raises `attempt` and tells him nothing new - right for this design); V11 (`_parse` gives `id`, `body` as
a dict; `dedupe_key` is a column of the row, memos.py 108, but is NOT in `_parse`'s string list at line 35 - the typist confirms
K2's `m.get("dedupe_key")` returns the stored string). V1-V6, V8, V10, V12, V13: the typist's, each already with its road in 3.0 (iv)
or in its own line (V4, V5); V8 false = step 2 waits, as 3.0 (iv) says.

## 5.4, THE TEN QUESTIONS
1. Viewer or scoreboard: YES - a video is not held for citation mechanics; a Short is not silently missing on a platform.
2. His words: YES with change 2 - item 146 (3.W checks the whole core), rule 4 (one tap, existing card, no new kind); the line past
   the window was the one place that asked him for a tap that changes nothing.
3. Enforceable: YES - `again_due`, `judged`, `_gone`, `missing` are pure; 24 breaks, each one line, each with its test.
4. Taste by a cheap model: NO - the second ask returns quotes only; code finds them or they do not count.
5. Finished file / the record: YES - `cite.verify` reads the final output; `missing` reads tab `Release_Sheet`. No new measure.
6. Money: YES - one line, own switch, bounded (DQ-1). Step 2 pays nothing.
7. Reuse: YES - both taps, `cite.verify`, card `org_stuck`, `_on_answer`, `settle`, `_save`; no new tab, kind, lever or check.
8. Older pins: NAMED as a first act (3.0 (vi)), not yet as places - acceptable only because the loop is off under `OLD_REPAIR`;
   `kept: it stays on the list` stays in the source (K11). The ratchet (tests/test_v12_b0b.py 233-259): both new cells and every new
   function have a reader in the same section.
9. Worst video still through: a Reel posted twice after his Keep on a platform that took the file but answered with an error
   (3.P 3) - no check holds it; it is an open issue, behind his tap.
10. Only reality: YES - 3.P's three lines become open issues in the record.

HANDOVER: not read (cap reached at the end of the memo's second half): `memos.resolve`, `_proof_problem` past 204, `schemas.py`,
`canon.episode_issues`, `release.py`, `runner.py`, every test. After the designer's round: a fresh look at changes 1 and 2 only.

## REVIEW_B7c_2.md - B7c, round 2 (word for word)

VERDICT: APPROVED (with the exact edits below, typed into the memo by the first typing section)
# REVIEW_B7c_2 - round 2 of the design review of N\DESIGN_B7c.md (row R-B7bc-2 (b); Fable 5.2, High; 27 Nov 2026; not the memo's writer)
Read: N\REVIEW_B7c.md whole; DESIGN_B7c.md lines 196-285 and 340-439 (step 2's WHAT, typing, key lines; V7 to V18; 3.B; 3.Q;
"REVISION 1 (coordinator)"). Code at HEAD 8276267, nothing run: memos.py 9, 28-36, 53-55, 70-71, 137-143, 146-161, 188-216,
238-247, 266-273, 313-323; schemas.py 12-22, 91-97; runner.py 324-332; release.py 192-199, 386-416, 522-546.
NOTE FOR THE COORDINATOR: edits 1 and 2 correct KEY LINES (not wording). Each is exact, read against the code, and leaves no
decision to a designer - so the verdict is the row's third form. If a key-line edit must go through a fold row, it is these two.

## WHAT STANDS
- CHANGE 1 (V7, DQ-3): in word for word (lines 341-348, 399). The designer's reading is RIGHT by my own reading: (a)
  `repair_verified` is a problem memo's kind (schemas.py 93), is not in `LEDGER_PROOF` (memos.py 9), so `_proof_problem` asks only
  a ref of 3 characters; `check` is not read. (b) `resolve` ends in `_move(m, "resolved", by, ...)`; `MOVES["resolved"]` takes
  holder / owner / verifier from every live status (schemas.py 20); `_roles` 151 makes the sender of a problem memo its verifier
  whoever holds it; no line on the road reads `level`. DQ-3 IS SETTLED. The fall-back stays for a base that differs.
- CHANGE 2 AS REVISED: the designer was right to leave my round-1 wording. release.py 534 and 536 pass a Short by once every
  record is `checked` or it is past the window, so run `short_publish` never runs for it and `_missing_settle` could never return
  the close. `_missing_past` inside `release.settle` (between line 531 and the loop at 532; `made` and `now` exist there) is the
  right place. `episode_closed` is a kind of the type (schemas.py 93), not in `LEDGER_PROOF`; "D9" is the sender, so the verifier;
  `resolve`'s signature takes K13 as typed; `MEM.find(..., error_class=MISSING)` reads the body's key (memos.py 142);
  `owner_sweep` 266-273 clears the card of a memo that is no longer live. K7's Drop sentence is gone. B7c-B025's FIND (`<=`) is
  single: line 536 and K7 have `>`. Two faults stay in it: edits 1 and 2.
- FIND (i), K6 `by`: RIGHT. `escalate(mid, why, by="clock", ...)` (memos.py 238); `MOVES["escalated"]` takes clock / holder only
  (schemas.py 19); once the Council runs, the first step puts the memo at level 1 where `holders` is ["C"] (memos.py 55), and "D9"
  is then only the verifier: `_move` 159 raises. With the default it passes on both steps; a call at level 2 returns the memo.
- FIND (ii), K5 / K12 share `_unsent`: the FINDING is right (`_one` 391 writes OFF without an id; `missing` is then empty).
  K14 as typed has one fault of its own: edit 1.
- Changes 3, 4, 5: in (line 243; lines 226-227; V14 to V16, lines 361-368, word for word).

## THE EDITS (exact)
1. K14 - A FAILED READ MUST NEVER CLOSE THE MEMO. Fact: `release.records` returns `[]` when the tab cannot be read (release.py
   192-194: `except Exception: return []`). K14 as typed filters the ROWS, so a failed read gives `[]`, K5 reads that as "every
   named platform has an id" and closes the memo as `repair_verified` with nothing up. K14 becomes:
   K14 `def _unsent(sid, m): have = {r["platform"] for r in records(sid) if str(r.get("native_id") or "").strip()}; return [p for p in (((m or {}).get("body") or {}).get("platforms") or []) if p not in have]`
   WHY K14 gains, last: "It counts from the platforms the MEMO names, never from the rows: a named platform with no row, or a tab
   that could not be read (`records` then returns an empty list, release.py 192-194), is NOT up."
   The test `the_memo_stays_open_while_its_own_sheet_says_failed` gains one clause: "`release.records` patched to return `[]`
   for the settle: the memo stays live". No break of its own (BREAKS SHARE stays 25): B7c-B023's FIND is unchanged.
2. K12 / K13 - A MEMO WHOSE SHORT IS UP MUST NOT REST ON HIS LIST FOR GOOD. Fact: K5 runs only as the settle of a `short_publish`
   run that FINISHED (runner.py 326-328). A run that stopped after `_one` saved the platform's id never settles; the next tick
   sees every record final and calls `gate` only (release.py 544), never `short`; and K12 as typed passes such a memo by
   (`not ps`) - it stays live at his level, saying "never went up" of a Short that is up, and only his Drop ends it. They become:
   K12 `if not t0 or (now - t0).days <= max(1, S("LADDER_WINDOW_DAYS", int)): continue`
   K13 `MEM.resolve(m["id"], "D9", "episode_closed" if ps else "repair_verified", f"Release_Sheet:{sid}:{','.join(ps or (m['body'] or {}).get('platforms') or [])}:past the window", "past the sending window: nothing more can be sent" if ps else "its own sheet says it is up; the run that sent it never settled", now=now)`
   `_missing_past`'s docstring: after "a Short's own memo closes itself;" add "one whose named platforms all have an id by then
   is closed as repaired;". B7c-B025's FIND still matches K12 once. The test
   `test_past_the_window_the_memo_closes_itself_and_his_card_is_cleared` gains one clause: "a second Short whose named platform
   HAS an id while its memo is still live is closed past the window with kind `repair_verified`; inside the window
   `_missing_past` leaves both alone". No break of its own. 3.P gains line 4: "4. How often a `short_publish` run stops after a
   platform took the file: until the window ends such a Short's line stays on his list though it is up (edit of review round 2);
   seen only live. If it happens, `_missing_past` closes a memo with no unsent platform inside the window too."
3. REVISION 1, item 4 (ii): after "(every platform named in the memo has an id)" add ", counted from the memo's own list (review
   round 2, edit 1)". Wording only.

## NOT READ (cap)
`schemas.check_memo` (V8), `canon.episode_issues` (V14), `release.gate` and `short` in full, every test, step 1. V17 and V18 stay
with the typist as written; a `repair_verified` close by `_missing_past` is the same kind K5 writes, so V17 asks nothing more.

HANDOVER: none open. A typing section types edits 1-3 into the memo first, then its steps; step 2's first act is still V7 on its base.

## REVIEW_B8.md - B8, round 1, part 1 (word for word)

VERDICT: CHANGES REQUIRED
# REVIEW_B8 - ROUND 1 PART 1 - steps 1-8 (Step 1, Step 2, the top of Step 3, sections 1-3 up to step 8)

Reviewer: Fable 5.2, High, row R-B8 part 1 of 2, 27 Nov 2026. Not the design's lane. Part 2 (another job) judges steps 9-16,
3.V, 3.H, 3.Q and writes its own verdict line below this part. Read: N\DESIGN_B8.md 1-549, 591-624, 1011-1105;
N\PACK_CHECKLISTS.md 1-21; in the tree (R at the checkout on disk, read only): contract.py 464-471, 885-894, 972-1011;
playbook.py 1-140; ypp.py whole; brain.py 196-257; org/palace.py 632-690; org/memos.py 299-362; org/registry.py 14-55;
org/schemas.py 83-89; core.py tab headers 65-68, 104-107, 149-156, 182; breakout.py 136-166 (grep lines).
NOT READ (said plainly): execute.py 251, cli.py (`research_catch_up`), runner.py beyond line 246, strategy.py, 02 itself.

## THE ROLE CARD'S FOUR COUNTS
- Step 1: 5 dated https sources (lines 18, 26, 30, 34, 37) plus 2 undated: PASS. The 2026 dates of sources 1 and 5 stand in
  N\RESEARCH_B8.md (4 hits); I did not open the pages.
- Step 2: four lettered designs A-D, C marked ORIGINAL, the sums are right (27, 21, 27, 14): PASS.
- DEPENDS ON: present, each batch with its call (B6b `links.prediction` / `links.candidate` / tag "council-test"; V4c tab
  `Features`; V4b the psyche column; B7 conftest). ONE STALE CALL: change 11.
- BREAKS SHARE: 86 present; steps 1-8 carry B8-B001 to B8-B051, counted. FOUR BREAKS ARE INERT AS WRITTEN: changes 7, 8, 10.

## THE CHANGES (each is "the memo must ..."; evidence is file:line in the tree)

1. THE MEMO SAYS IT CAN HOLD NO VIDEO. IT CAN HOLD EVERY VIDEO. Line 169 "It can hold NO video: no step adds a gate to a
   video's path." is false: step 3 registers `("learning_due", "script", ...)`, and `contract.run` judges every row of
   its stage and holds the video on any FAIL (contract.py 977-991; `failed` 996-999 is "the ONE expression that holds a
   video"). `strategy_live` and `palace_health` are rows of the same stage (890, 894), so step 3's MISS 205 line and step
   7's "the Librarian has not run" line hold every video too. That is this code's convention and miss 205 orders it; the
   defect is that the memo denies it and so guards nothing.
   REPLACE line 169's sentence with: "IT CAN HOLD EVERY VIDEO: `learning_due`, and the new lines of `strategy_live` and
   `palace_health`, are checks of the script gate (contract.py 977-991). Each can therefore fail only when the loop
   itself is broken, never because a pass was late or a number was missing: the guards are changes 3, 4 and 9 of
   REVIEW_B8 round 1." REPLACE 3.W's row PRODUCTION HELD by the same words (step 8 is NOT the one real risk).
   ADD to step 1 and step 7 (TO VERIFY the place: the level trigger of the research round, `cli.research_catch_up`): "a
   production job runs `LRN.daily()` first when the cell `LEARN_DAILY_AT` is older than 26 h, and `LIB.week()` when L's
   last run is older than 8 days; `daily` writes `LEARN_DAILY_AT` as its last act." Tests:
   `test_a_late_daily_pass_is_run_by_the_production_job_before_the_gate`, the same for the week.

2. STEPS 2 AND 4 WILL RAISE A DAILY STREAM OF PROBLEM MEMOS. A `performance_memo` is mode "inform", 24 h (schemas.py 84).
   The watchdog turns one that an addressed department did not LOAD in 24 h into a PROBLEM memo for that department
   (memos.py 338-339, 299-311), and a problem memo climbs. A department loads its inbox when it runs (runner.py 246).
   D4, D5, D9, D14 have cadence "episode" and D3 "weekly" (registry.py 23-54). The memo addresses 48h to D5, D9, D14;
   7d to D4, D14, D5; 28d to D1, D4, D2; verdicts to "the rule's department". On every day without a video each of these
   becomes "D4 did not load performance memo ... in time". HEAD writes one such memo per promotion; this writes up to nine a day.
   REPLACE step 2 point 4's addressee sentence and 3.V STEP 2 (f) with: "ADDRESSEES: `to = [d for d in want if
   REG.DEPTS[d]["cadence"] in ("daily", "tick")] or ["D1"]` with want = 48h ["D10", "D1"], 7d ["D1", "D2"], 28d ["D1",
   "D2"], a digest ["D1"]. A department that runs only with an episode is NEVER addressed: it hears a verdict through
   what the verdict moved (its Playbook rule, its Palace item - served at its next run) and through `digests.learned`."
   The same line in step 4 point 1 (`tell`). Tests: `test_no_memo_of_the_loop_addresses_an_episode_department`;
   `test_a_week_without_a_video_raises_no_unread_problem_memo` (`windows`, then `MEM.watchdog(now=+25 h)`: 0 problem
   memos). If the designer keeps a creative addressee, the second test must still be green - that is the proof asked.

3. STEP 1, `daily` (point 6): ONE BAD ROW STOPS THE LOOP, AND A FAILED MOVER IS NEVER TRIED AGAIN. (a) `hear` runs
   outside any `try`: a reading that raises ends the loop for every later case, every day. (b) `due()` lists only rows
   with `verdict == ""`, so a case whose mover raised is never seen again: `learning_due` (ii) then fails for ever, which
   by change 1 holds every video with no repair in code (5.4 question 3). (c) `file_council` / `file_arms` / `file_seed`
   let one `LearnError` (a Council memo with direction "flat") abort the pass.
   REPLACE point 6's loop with: "for each case of `due(st, now) + [c for c in rows if c["verdict"] and not c["moved"]]`:
   inside ONE `try` per case: `row = hear(case, st, now)`; `if row.get("verdict") and not row.get("moved"):
   MOVERS[row["kind"]](row, st, now)`, then `moved` = iso(now). `except Exception as e:` log WARN with `scrub`,
   `continue` - the case stays due or unmoved, is tried again at the next pass, and `issues` names it after 2 days."
   ADD to steps 4, 5, 6: "each filer wraps each `file(...)` in `try / except LearnError` (WARN, continue)."
   Tests: `test_a_reading_that_raises_does_not_stop_the_other_cases`; `test_a_mover_that_failed_is_tried_again_next_pass`
   (replaces `test_a_mover_that_raises_leaves_the_case_unmoved_and_logged`, whose first half it keeps).

4. STEP 4 CANNOT BE TYPED AS WRITTEN (five places).
   (a) `close_arm` writes a verdict but no `moved`; `daily` never sees that row again; two days after EVERY trial `judge`
   closes, (ii) fails. ADD to point 4: "`close_arm` writes `heard` and, after `tell` returned, `moved` = iso(now) in the
   same case row; its first lines are `if not on(): return` and `if case is None: return` (a trial closed before its
   case existed)." Test: `test_a_trial_closed_by_judge_leaves_nothing_unmoved`.
   (b) The verdict line reads `bar`, which is a local of `judge`, not an argument (signature `(rule_id, new, why, diff,
   pn, pf)`). It is not redundant: playbook.py 132 keeps an OFFICIAL rule "active" with no measurable effect. REPLACE the
   call with `LRN.close_arm(r["rule_id"], new, why, diff, pn, pf, bar)`.
   (c) "the rule's department" does not exist as a department id: tab Playbook's `department` is one of ("showrunner",
   "writer", "packager", "director") (playbook.py 7). By change 2 the addressee is ["D1", "D2"] and the word goes into
   the memo's `changes` line; delete "to the rule's department".
   (d) (iii) of step 3 fails between a trial's birth (playbook.py 138-139, execute.py 251) and the next daily pass - a
   held video for an innocent gap. ADD to point 2: "`file_arms` is ALSO called at both births - `judge`, after its slot
   loop and before `return out`, and the function of execute.py 251 after its update - each as `if LRN.on():` in its own
   `try`; `daily`'s call stays as the net." In `file_arms`, `need = max(1, S("PLAYBOOK_EVAL_PLAYS", int))` (it is not
   defined there). Test: `test_a_trial_has_its_case_the_moment_it_is_born`.
   (e) The table's row 4 names `ARM_MIN_PLAYS` (4): no step defines or reads it (red on the ratchet of
   tests/test_v12_b0b.py 254 if typed) and it omits the cell the step does add. REPLACE the row's switch cell with
   "`ARM_MAX_DAYS` (42); `ARM_EARLY_BAR_X` (2.0)". `MARGIN` and `MAX_TRIALS` are playbook.py 10 (3.V STEP 4 (a) asks).

5. STEP 2: THE OUTLIER MEMO OF A SHORT CAN NEVER BE WRITTEN, AND A DIGESTED SHORT IS OWED AGAIN EVERY DAY.
   (a) `_usual` reads "the channel's own earlier memos of that kind and window" and needs 5. A Short gets an own memo
   only when `usual is not None`. No Short memo ever exists, so `usual` stays None for ever: the per-Short outlier memo
   is dead in production and green only on seeded tests. A memo also stores no kind (48h says "public views" for both).
   (b) A Short in a digest gets no key `perf|<yt_id>|<window>`, so it is owed for ten days, joins ten digests, and after
   3 days (v) of step 3 fails for it - by change 1, a held video.
   (c) Over the cap a LONG video joins a digest whose one median mixes "views" with "engaged views" (against 3.0 (x)).
   (d) A long video's "7d" is not seven days: tab Analytics is ONE row a video, totals to the day of `pulled`
   (manage.py 1266), and `got` has no source for a long video. "Never a part of a window" is kept; "never more" is not.
   (e) `got` must count processed days as brain.py 256 does (a day with no row is processed), or a quiet Short never has
   its window. (f) `BR.LATENCY_DAYS` is `brain.LATENCY_DAYS` (brain.py 215): 3.V's open question is closed.
   REPLACE point 2's processed part with: "BOTH kinds: `rows = BR._short_days(yt_id, t, now)` (None -> return None);
   `got = max(max((int(d["i"]) for d in rows), default=-1) + 1, int((now - t).total_seconds() // 86400) -
   BR.LATENCY_DAYS)`; `if got < days: return None`; `f = BR.first_days(rows, days)`; metrics = {"metric": "engaged views"
   if short else "views", "kind": .., "views": f["engaged"] if short else f["views"], "watched": f["watched"], "subs":
   f["subs"], "days": days}. A long video's `ret30` / `avg_view_pct` of tab Analytics go under the key "to_date" with
   its `pulled` day, never under the window's name." 3.0 (iv) then reads "no new API METHOD; one `reports.query` per
   owed video per pass".
   REPLACE point 3 with: "`_usual(kind, name, st)`: the median of `metrics["views"]` over own memos with that
   `metrics["kind"]` and window AND every value of `metrics["each"]` of that kind's digests; fewer than 5 -> (None, n)."
   REPLACE the digest's shape with: "ONE digest a window a KIND a day; `metrics` = {"metric", "kind", "n", "median",
   "each": {yt_id: views}}; `links` = {"key": f"perf|digest|{kind}|{day}|{name}", "keys": [f"perf|{yt_id}|{name}", ..]};
   `have` takes every `links["key"]` AND every member of `links["keys"]`." `own = v["kind"] != "short" or (...)` (the
   word Monitor48 gives a long video is TO VERIFY at breakout.py 140-144; B8-B013 follows the new text).
   Tests added: `test_the_usual_number_grows_from_digests_so_an_outlier_can_be_found` (no seeded memo: six ordinary
   Shorts through `windows`, then one at 3 times); `test_a_digested_short_is_not_owed_again`;
   `test_a_long_videos_7d_counts_seven_days_not_the_days_to_the_pull`; `test_a_digest_never_mixes_kinds`.

6. STEP 5: A PREDICTION CAN BE JUDGED ON ONE VIDEO, ACROSS KINDS. `min_n = int(p["horizon"])` may be 1; `_read_after`
   takes "the videos" of both kinds (a Short's share watched against a long video's decides the verdict), and the
   verdict retires or accepts a Palace item. REPLACE in point 1 `int(p["horizon"])` (the min_n argument) with
   `max(int(p["horizon"]), S("PREDICTION_MIN_N", int))` and ADD the cell `"PREDICTION_MIN_N": ("4", "v12 B8: a Council
   prediction is never judged on fewer videos than this (a starting value ...)")`. ADD to point 2: "`after` and
   `before` are cut to ONE kind - the kind of most of `after`; the name of a contract check for metric "score" is read
   from the memo's `links.prediction["metric"]` (the case's `ref` is the memo id)." Tests:
   `test_a_prediction_is_never_judged_on_fewer_than_four_videos`; `test_before_and_after_are_one_kind`.
   ADD to 3.H as an open issue for the pilot (5.4 question 10): "before / after has no control: on a growing channel
   every 'up' claim on views is HELD. Only real weeks can say how often; until then a held prediction makes an item
   'accepted', never 'proven' (step 5 point 3 keeps that)." The same line for `ARM_EARLY_BAR_X` (a fixed bar looked at
   after every video is stricter than HEAD, not anytime-valid) and for `LIBRARIAN_DUP_SHARE`.

7. STEP 6: TWO BREAKS CANNOT GO RED, AND A SPLIT MIXES KINDS.
   B8-B036 (`if cid_of(row) in have: continue` -> `if False: continue`): `file` itself returns the id of a filed case
   (step 1 point 3, B8-B008), so one row is still written and `test_a_seed_row_is_filed_once` stays green. REPLACE it:
   "B8-B036 in `file_seed` `"question" if row["id"].startswith("Q-") else "hypothesis"` -> `"hypothesis"`
   (`test_a_question_is_filed_as_a_question`, new)", and delete the guard line from `file_seed` (`file` is the guard).
   B8-B037 changes `value` and `n` but leaves `"base": None`: `short` stays true, the verdict stays "unanswered", the test
   stays green. REPLACE: "B8-B037 the whole literal `{"n": 0, "value": None, "base": None,` -> `{"n": 99, "value": 1.0,
   "base": 0.0,`".
   ADD to point 3: "every reading takes ONE kind: a seed row carries `"kind": "long"` or `"short"` and "split", "pairs"
   read only those videos (H5 on share watched across kinds would measure the kind, not the format)." Test:
   `test_a_split_never_sets_a_short_against_a_long_video`. 3.B: B8-B028 now belongs to step 6 (step 4: 5, step 6: 6).

8. STEP 1: TWO BREAKS NEED THEIR TEST SPELLED. B8-B005 deletes `r["value"] != r["base"] and `: with direction "up" a tie
   is still "failed" ((False) == (True)); it turns "held" only for a "down" claim. WRITE in TESTS: "`test_a_tie_is_failed`
   uses a DOWN claim AND an UP claim". B8-B003 becomes `(False and n < min_n) or value is None or base is None`: WRITE:
   "`test_too_few_videos_is_never_a_failed_verdict`: the reading returns n below `min_n` WITH a value and a base".

9. STEP 7 (the Librarian).
   (a) A LIMIT MUST NEVER BE FOLDED BY WORD OVERLAP. Two limits that differ in one number or one "never" share over 0.8
   of their 7-letter stems (`_terms`, palace.py 632-633); the older one would leave every playbook. REPLACE B8-B041's
   line (3.V STEP 7 (f)) with `if PAL.is_limit(a) or PAL.is_limit(b) or a["kind"] != b["kind"]: continue` (`is_limit`
   covers `owner_input`). ADD the test `test_the_founding_items_are_not_folded` (HEAD's seed, the real share: 0 folds) -
   the known-good half of the measured pairs 5.4 question 5 asks before a limit acts; point 1 says "SERVED" and then
   "accepted findings": name the statuses once.
   (b) TO VERIFY (b) IS NOW READ, AND "SERVED FIRST" PUSHES A LIMIT OUT. Limits are taken in the order priority, aired,
   owner first, relevance, under `base + cap * limits_share()` (palace.py 670, 677-678). A digest ranked first takes the
   room of the last limit that fitted - possibly one of his own, whole, traded for a first clause - and then the left-out
   list changes, so the digest is rewritten every week. REPLACE point 2's "served first" with: "the digest rides on ITS
   OWN budget, as the canon does at palace.py 679: `dig` = the item keyed `librarian.limits.{dept}`, left out of `lim`;
   after `take(lim, ...)`: `u1 = used[0]; take(dig, u1 + S("LIBRARIAN_DIGEST_TOKENS", int)); cap += used[0] - u1`. It
   pushes nothing out; `left` never holds an id whose key starts `librarian.limits.`." Cell "LIBRARIAN_DIGEST_TOKENS"
   ("120"). Tests: `test_the_digest_pushes_no_limit_out_of_the_playbook` (the items before are a subset of the items
   after); `test_the_digest_is_stable_the_second_week`. Say in the step whether `health`'s reading of `limits_left_out`
   (943) still names the digested originals - if it fails on them today, the digest must clear it or 198 is not closed.
   (c) THE SPREAD IS NOT BEHIND THE SWITCH: 3.0 (ii) promises the older suite sees HEAD, but point 4 changes
   `ensure_seed` for every store. REPLACE "gets `review_by` EARLIER by" with "gets, `if S("LIBRARIAN_ON", bool)`,
   `review_by` EARLIER by".
   (d) Point 5: `days_since_last_L_run` and `store_age_days` have no source. WRITE them: "the newest and the oldest `ts`
   of tab Takeaways (the newest with `dept == "L"`)". With change 1's level trigger this line fails only when the week
   itself fails. (e) B8-B043 has no quoted text: "`"derived_from": [r["id"] for r in left]` -> `"derived_from": []`".

10. STEP 8.
   (a) 3.W says a run can break "only if a declaration is deleted". Point 3 lets ANY string of `measures["scoreboard"]`
   through, and a wrong one is a ContractBreach - a broken department run. REPLACE point 3's expression with: `sb =
   str((measures or {}).get("scoreboard") or ""); "scoreboard": sb if sb in LRN.SCOREBOARD else
   str(REG.DEPTS[dept].get("scoreboard") or "")`. Test: `test_a_run_naming_a_fifth_number_falls_back_to_its_department`.
   (b) MISS 204, `ypp.check`: the line must stand BEFORE `set_setting("YPP_PROGRESS", ...)` (ypp.py 30), or "null" is
   stored and line 31 raises outside the `try`. WRITE: "`ypp.check`: straight after its `try` (29): `if p is None:
   log(..., "WARN"); return None`."
   (c) `_query` answers `{"rows": []}` at its first line in fake mode (ypp.py 7), so B8-B049 is inert unless the test
   reaches line 12. WRITE in TESTS: "`test_a_refused_request_stores_no_scoreboard_row` sets `ypp.FAKE` False and
   stands a 403 in for `requests.get` and `publish.gheaders`; no network".

11. THE TOP OF STEP 3. DEPENDS ON still says "DRAWN-b (step 4 reads `d["drawn"]["scenes"]`, step 6 its look verdict)";
   3.V moved P30 to step 6 on a key that is in the tree. REPLACE with "DRAWN-b (step 6: the column of its look verdict,
   for D13-LOOK; H39 reads `Video_Features.arm["drawn"]`, in the tree at HEAD)". 3.0 (iii): `registry as REG` stays (it
   is read for `DEPTS`), `REG.on()` does not exist (3.V says so; delete it from point 2 of step 1 instead of overriding).

## 5.4, THE TEN QUESTIONS (steps 1-8 only)
1. Serves a viewer or the scoreboard? YES, with one thin part: step 8's number is the same word in every takeaway of a
   department and nothing reads it but its own rule; it stays because the redesign's Mindset row orders it.
2. Honours his words? NO until changes 1 and 2: item 146 (check against the whole core) - 3.W missed that three checks
   hold videos and that the memos become problem memos on his list. Misses 198, 204, 205 each have a step. 02 not opened.
3. Enforceable as written? NO: changes 3, 4, 5 (a FAIL with no repair; a memo that can never be written; undefined names).
4. Taste by a cheap model? NO model is called in steps 1-8.
5. Finished file, both kinds of pairs? Platform numbers only. `LIBRARIAN_DUP_SHARE` acts with no measured pair: change 9 (a).
6. Money? Rs 0. Step 2 adds free Analytics requests (change 5 says so in 3.0 (iv)).
7. Reuses what exists? YES: `playbook.judge`, `brain._short_days` / `first_days`, `palace.transition`, `MEM.write`.
8. Older pins? Named in 3.N; one missed: the spread in `ensure_seed` is not behind `OLD_LEARN` (change 9 (c)).
9. The worst video it lets through? None - no gate is loosened. The worst it DOES is the reverse: every video held at
   the script gate by a housekeeping line (change 1), and a limit folded away (change 9 (a)).
10. What only reality answers? Three starting values and the before / after reading: change 6 writes them into 3.H.

## HARDEST ATTACKS THAT FOUND NOTHING
`hear`'s one-look logic (extension once, then unanswered; a tie failed) is sound; the early bar is stricter than HEAD in
every case (playbook.py 130-133); `_move_prediction` can never write "proven" (`palace.MOVES` and B8-B032);
the "none: " reasons of D0, D11, D12, L are all 20 characters or more.

HANDOVER: part 1 is complete for steps 1-8. For part 2: 3.W's PRODUCTION HELD row and 3.H's three open issues are changed
by 1 and 6 above; H3 and H4 ("none" readings) and the Snapshots tab are yours.

## REVIEW_B8_part2.md - B8, round 1, part 2 (word for word)

VERDICT (part 2): CHANGES REQUIRED
REVIEW_B8 part 2 of 2 - steps 9-16, 3.V, 3.H, 3.Q, 3.M of N\DESIGN_B8.md (row R-B8; design reviewer, Fable 5.2; 27 Nov 2026).
Part 1 judges Step 1, Step 2 and steps 1-8; nothing of them is judged here. Changes are numbered from 101.
Read for this: DESIGN_B8.md 110-177, 550-1106; PACK_CHECKLISTS 5.4; LAUNCH_SPRINT_16NOV.md 66-80, 92; in the tree:
models.py 141-158, 528-531; scenes.py 270-290; community.py 83-114; costguard.py 101-103 (grep lines only).
NOT READ (context cap): manage.py, drawn.py, palace.py, insights.py, shorts2.py. What rests on them is marked "typist verifies".

## THE CHANGES (each: the fault, then the exact text the memo must carry)

101. STEP 16, WHERE and TO VERIFY (a) - the judge's chain. RULED, not a design question any more. models.py 528: the chain
     "critic" is gem_pro, then gem_flash (a cheap model), then sonnet (the family of the role "scene", 146). A judge that falls
     back is cheap or of the writer's own family (repo hard rule 9). models.py 531: "board_g" is gem_pro alone, "never a cheap
     fallback"; the judged floor uses it for pictures (157).
     TEXT: `"scene_judge": ("critic", "judge")` -> `"scene_judge": ("board_g", "judge")`. In TO VERIFY (a) the words from
     "and that the critic ladder" to "not the typist's pick" are replaced by "the keyword for pictures is copied from the
     floor's call of `floor_gemini`". `test_the_judge_is_of_another_family_than_the_writer` asserts on `models.CHAINS`: no
     rung of the judge's chain has the provider letter of any rung of the scene chain, and the chain has one family.

102. STEP 16, points 1, 2, 4 - a free scene can pass with NO look, and the check cannot see it. (i) With `DRAWN_JUDGE_ON`
     FALSE `judge` returns `0, ""`; index 0 is the free candidate (step 15 inserts it at 0), so the free scene is used
     unjudged. (ii) The record's `pick` is written from `by`, so `x["by"] == "free" and pick != "free"` can never be true:
     the problem of point 4 never fires, also under B8-B081.
     TEXT: `judge` returns three values `(k or None, why, looked)`; switched off: `return 0, "", False`; a model's answer:
     `looked` True. In `_one`, BEFORE the judge is asked, this one line (it replaces the sentence "Over the cap the same
     line drops the free candidates"): `if not (look and S("DRAWN_JUDGE_ON", bool)): laid = [c for c in laid if c[1] !=
     "free"]`. The `except` branch sets `looked = False`. The record: `"judge": {"n": len(laid), "looked": looked, "pick":
     by or "none", "why": jwhy}`. Point 4's line: `if x.get("by") == "free" and not (x.get("judge") or {}).get("looked"):`.
     B8-B086 NOW READS: `and not (x.get("judge") or {}).get("looked"):` -> `and False:`. New test
     `test_judge_switched_off_no_free_scene_is_used`.

103. STEP 15, point 2 - THE WORST PICTURE THIS DESIGN LETS THROUGH. `clean_free` asks that a text is in the SET of texts and
     a number in the SET of numbers, each alone. An item {"text": "survivors", "value": 90} passes when the verified scene
     shows "deaths" 90 and "survivors" 10. The pair on screen was never passed by `verify` (repo rule: "never draw a word,
     number, pair or arrow scenes.verify has not passed"); the judge is asked about the sentence, not about facts.
     TEXT: the two lines `if it["text"] and it["text"] not in texts: ...` and `if not any(_same(x, n) for n in nums): ...`
     are replaced by: `content = [(b["text"], b["value"], b["of"]) for b in base["items"]]`;
     `if not any(it["text"] == t and _same(it["value"], v) and _same(it["of"], o) for t, v, o in content): return None,
     "an item the verified scene does not show"` (`_same(None, None)` is True); after the loop:
     `if any(c not in shown for c in content if c[1] is not None): return None, "a number of the verified scene is left
     out"`. ONE SENTENCE MORE: "A free item may differ from its item of the verified scene ONLY in `id`, `at`, `span`,
     `colour`; every other key of FREE_KEYS (the typist lists them from `_it`: an arrow's two ends are among them) must be
     equal - TO VERIFY (a) names them in TYPED." B8-B075 NOW READS the item line -> `if False: return None,`
     (`test_a_free_scene_cannot_pair_a_number_with_another_text`); B8-B076 the left-out line -> `if False: return None,`
     (`test_a_free_scene_cannot_drop_a_number`). The count of breaks does not change.

104. STEP 15, point 6 and COST - the reply's size. The paragraph asks EVERY moment for a free form; three in four are thrown
     away (`free_arm`), and a form of ten items and their steps is nearer 400 output tokens than 150. The call is ONE a
     video with `max_tokens=2000`: a cut reply loses every moment's scene, and the repo forbids a retry with more tokens.
     "A refused free form costs nothing" is then false.
     TEXT: `ask`'s user text gains, only with the switch on and a non-empty list: `"FREE: " + json.dumps([i for i in
     <the moments asked> if free_arm(ep, i)][:2])`. The paragraph's last sentence "It is optional." -> "Add it only for the
     moments listed in FREE; never for another." In `_one` the condition gains nothing (it already asks `free_arm`). COST
     NOW READS: "about 400 output tokens a free moment, at most two a call". New test
     `test_a_cut_scene_reply_still_leaves_the_code_scenes`; the TO VERIFY on `max_tokens` stays and is answered in TYPED
     with the fake's largest reply.

105. STEP 13, point 1 - the off-subject drop kills the comments rule 6 is built on. LAUNCH_SPRINT 78's own example, "the
     intro is slow", has no word in common with any video's subject, so `sift` drops it before `points` reads `kept`.
     TEXT: `if not (stems(t) & subject): drop(c, "off the subject"); continue` -> `if not (stems(t) & subject) and not
     _is_point(t): drop(c, "off the subject"); continue` (`_is_point(t)` = any pattern of POINTS matches). B8-B067 NOW
     READS: `if not (stems(t) & subject) and not _is_point(t):` -> `if False:`. New test
     `test_a_comment_about_the_craft_is_never_off_the_subject` with those four words.

106. STEP 13, point 3 - the filter must not silence the channel or his digest. At HEAD every new comment keeps its kind,
     its text and its thank-you draft (community.py 95-97) and his weekly digest shows questions and feedback (108). Point
     3 as written stores a three-word prediction or a short question as "dropped", "[hidden]", no draft, "never answered".
     His order is about LEARNING (LAUNCH_SPRINT 66); replies and his digest are not learning.
     TEXT, point 3 NOW READS: "The row is HEAD's row, unchanged. Tab Comment_Queue gains ONE column, the last: `sift` (""
     = kept, else the drop's reason). `mine_candidates`, `points` and every reader of change 107 skip a row or comment
     with a reason. The drafts, the replies, the digest and `tally` are HEAD's; a text is "[hidden]" only for
     `spam_risk`, as at HEAD." Tests: `test_a_dropped_comment_keeps_heads_reply_and_digest`; 3.N gains the pin on the
     header of Comment_Queue (the typist greps tests/).

107. STEP 13 - 3.Q 8 RULED: rule 3 is NOT a new model call, and it is not a cut. Reason: the only door from a comment into
     learning that B8 opens is `points`; its four coded patterns ARE the label "substantive", by code; the premise door
     keeps its own classifier (`insights.mine_comments`, LAUNCH_SPRINT 68). WHAT IS MISSING INSTEAD: rule 2 says code drops
     "before any model sees them" and line 69 "wherever comments are read"; the memo sifts only `process_comments`.
     TEXT: the line "RULE 3 ... IS NOT TYPED: 3.Q 8" -> "RULE 3 is met by code: POINTS' patterns label what goes on;
     `summary` prints 'comments kept n, raised a point m' (the pilot's number for whether a classifier would add
     anything: an open issue, not a call)." NEW POINT 7: "With `COMMENT_FILTER_ON`, every caller that hands comment text
     to a model passes it through `sift` first; the typist greps `fetch_comments(` and `Comment_Queue` in whatifs/ and
     names each caller in TYPED (`insights.mine_comments`, `viewers.py` are expected)." Test
     `test_no_model_is_handed_a_dropped_comment`. ALSO rule 2's "links and self-promotion" has no line in `sift`: add
     `if LINK.search(t): drop(c, "a link or self-promotion"); continue`, or the sentence that `triage`'s `BAD` already
     answers `spam_risk` for an address - proven either way by `test_a_comment_with_a_link_is_dropped`.

108. STEP 13, point 4 - the case's day. `file` raises when `due <= now` (step 1). A point that reaches five authors after
     the video's seventh day raises inside `process_comments`.
     TEXT: `<the video's 7 d window day>` -> `max(<the video's 7 d window day>, now + dt.timedelta(days=3))` (Analytics
     is 48 to 72 hours late); the `LRN.file` call stands in its own `try` that logs WARN - the tally is never lost. Test
     `test_a_late_point_is_filed_with_a_day_ahead`.

109. STEP 13, points 4-5 - `sound`. The memo gives it "the reading none" but the one `file(...)` line passes "point" for
     every POINT, and nothing says what five viewers who cannot hear the voice become.
     TEXT: POINTS gains the field `reading` ("point", or "none" for `sound`) and the call passes it. One sentence, worded
     with step 1's own rule for "none": "a `sound` case ends at its day without a number; `_move_point` then tells D7
     ONCE, as a question ('n viewers say the sound is off; no number of ours answers it'), never a rule". `_move_point`'s
     first line: `if case["verdict"] != "held" and case["reading"] != "none": return`; B8-B069 follows that text. Test
     `test_a_sound_point_reaches_d7_once_as_a_question`.

110. STEP 13, point 6 (rule 7). One comment-born item of one accepted item is 100%: a red `palace_health` on nothing; and
     the rule has no switch, so the older suite does not see HEAD.
     TEXT: "only with `COMMENT_FILTER_ON`; `if len(recent) < S("COMMENT_ITEMS_MIN_N", int): <no problem>`" - cell
     `COMMENT_ITEMS_MIN_N` ("10", a starting value). Tests for both sides of the count. TO VERIFY (d) false = a DESIGN
     QUESTION, as 3.0 (vi) says.

111. STEP 11, the paragraph SHORTS - the teacher loop teaches nothing where the channel lives. Every topic starts as a
     Short (the repo's ladder; the redesign's section 11), but `line_map` is typed only in episode.py, the bar `start <
     30.0` removes almost every second of a Short, and the paragraph pulls a Short's curve it has no lines for.
     TEXT, the paragraph NOW READS: "(i) `shorts2` writes the same `line_map` where its voice timeline is known (TO
     VERIFY (d): the place; a Short's voice job is the long video's). (ii) In `teach`: `lead = 30.0 if dur >= 120 else
     S("TEACH_SHORT_LEAD_S", float)` and the line is `if start < lead or end > dur * 0.95: continue`. (iii) `_read_marks`
     reads one kind a case, never both. (iv) A Short's curve is pulled only for a Short with its own 7 d memo, as now."
     Cell `TEACH_SHORT_LEAD_S` ("3", a starting value). B8-B057 NOW READS that line -> `if False: continue`. New test
     `test_a_shorts_curve_marks_its_lines`. WHERE gains `whatifs/shorts2.py`.

112. STEP 11, point 3 - "EVERY span is one row" stands after a `continue` that skips spans. TEXT: add "a span skipped by
     the lead or the end rule writes no row and is in no median".

113. STEP 12 - the same gap, and one unread fact. (i) `ledger` is called only in `learn` (long videos). TEXT: "`ledger` is
     also called where step 2 writes a Short's own 7 d or 28 d memo, with the `sources` of the pull step 11 makes there;
     a Short without its own memo has no row (no request is added) - whether that is enough is an open issue for the
     pilot." (ii) TO VERIFY gains "(c) how often `learn` reads one video and which dates `_analytics` asks for: a row's
     `window` must name what was asked; if `learn` reads a video once only, the promise 'at 7 d and 28 d' of the matrix
     row is a DESIGN QUESTION."

114. STEP 14, point 4 - `MOVERS["technique"] = _move_gold` is the ONLY mover of the kind "technique" in the memo, while
     KINDS (step 1) holds "technique" for every item on test. A technique that is no gold example would be accepted or
     retired by a gap reading it never had.
     TEXT: the mover is named `_move_technique`; "a case whose reading is `gap` is moved as written here; every other
     technique case keeps the move steps 5 and 7 give it" - the designer writes the ONE function with part 1's steps and
     names it in both places.

115. STEP 14, point 3 - a gold example reaches nobody. The memo never says how the weaker maker sees it; if no prompt serves
     an item on test with the tag "gold", the case measures a gap the example cannot move and the step only makes the
     machine bigger (5.4 question 1).
     TEXT, added to point 3: "A gold example reaches the card's writer only through `palace.playbook` and the runner's ask
     tap. TO VERIFY (d): `palace.playbook(<the card's department>)` serves an item of status 'testing' with the card's
     tag, and how many characters `PAL._fit` leaves of the winner's text - both written into TYPED. If it serves none,
     the serving belongs to the challenger's row (3.H 4) and point 3's case is filed only once that row is typed." Test
     `test_a_gold_example_is_in_its_writers_playbook` (or named as waiting in TYPED).

116. STEP 14, points 1, 2, 5 - two unsaid things. (i) `file` needs `due > now`; a typed "27 Dec 2026" is past after that
     day and the memo does not say WHEN the graduation case is filed. TEXT: "filed by `contest` at a card's FIRST
     two-maker contest: `due = max(parse_iso(S("GAP_GRAD_DAY")), now + dt.timedelta(days=14))`"; cell `GAP_GRAD_DAY`
     ("2026-12-27", LAUNCH_SPRINT 61). Test `test_the_graduation_case_is_filed_at_the_first_two_maker_contest`. (ii)
     "`maker_win`, `maker_lose` and `GAP_STRONG_MAKER` are CHAIN KEYS of `models.ROUTES`, never a model's name (Plan
     Guard)".

117. STEP 16, COST - THE JUDGE'S PRICE CELL, RULED. There is no "critic model's own cell" to read: a line of the one cost
     model is a count times an ESTIMATE CELL in rupees with its watched calls (costguard.py 101: the floor's line with
     `VIEW_FLOOR_EST_INR` and `{"watch:floor_gemini": 2, "watch:floor_claude": 2}`; 103: `drawn_scenes`).
     TEXT, COST NOW READS: "beside `drawn_scenes` (costguard.py 103), under the same `if` and `S("DRAWN_JUDGE_ON",
     bool)`: `_line("drawn_judge", "the blind judge of the drawn scenes: one look a judged moment", S("DRAWN_JUDGE_MAX",
     int), S("DRAWN_JUDGE_EST_INR", float), "ai_writing", "", None, {"watch:scene_judge": S("DRAWN_JUDGE_MAX", int)})`
     (the typist copies the argument order of 101-103). Cell `DRAWN_JUDGE_EST_INR`: its default is the NUMBER
     `VIEW_FLOOR_EST_INR` / 4 - the floor's line stands for four looks of the same chain with more pictures, so it is a
     ceiling; its note ends '(a ceiling until `costguard.reconcile` has one paid call)'. `tests/paid_calls.py` watches
     the role. Test `test_the_judge_has_its_line_and_the_month_still_fits` (`governor.split()` with the line on)." The
     sentence "MY ESTIMATE, NOT A BILL: a few rupees ..." is removed; TO VERIFY (d) is removed.

118. 3.V - it answers steps 1-10 only; steps 11-16 carry 21 TO VERIFY lines no one checked in the tree. I checked these;
     the memo adds them to 3.V under "STEPS 11-16", the rest stay with the typist under 3.0 (vi):
     STEP 15 point 5 TRUE: `_one(shots, units, ep, i, total, reply, last, used)`; `reply` is ONE moment's dict and `sc` is
     built from its named keys `template`, `slots`, `cues` (scenes.py 270-274), so `reply.get("free")` is never inside
     `sc`. STEP 16 point 2 IS INCOMPLETE: HEAD's loop returns at the first candidate that lays and has two early returns
     (282: `_variant` is None; 288: the code's scene refused). TEXT to add: "a candidate whose `_variant` is None or
     whose layout is refused is left out of `laid`; when `laid` is empty the return is HEAD's own return for the last
     candidate tried; `_variant` is asked for every candidate and only the picked scene's composition counts as used
     (the typist reads where `used` is marked)". STEP 16 (a): answered by change 101. STEP 16 (d): answered by 117.

119. STEP 9, point 2 (miss 215) - `_read_stake` calls `hooks.stake(line)` but the memo does not say where a published
     Short's first spoken LINE is stored. Video_Features has `hook` and `title_text` (3.V, core.py 107); whether `hook` is
     the line or its shape is unread. TEXT: TO VERIFY gains "(d) the stored text `hooks.stake` reads for a Short already
     published; if only the shape is stored, the line is written where `shorts2` writes the Short's features and the case
     counts only Shorts made after that - said in the case's claim".

## THE DESIGNER'S OPEN ITEMS, RULED
3.H 4 (the challenger): IT IS IN NO ROW. Grep, any case, of "challenger" and "craft grid" in SUNDAY_PLAN_29NOV.md,
   JOB_CARDS_29NOV.md and DEFERRED_TRIAGE.md: no line. FOR THE COORDINATOR: it needs a row of its own (02 items 112-113
   decided the grid; item 238: nothing is cut). Step 14 is typed as designed, proven by fake contests, and says "no
   contest between two makers yet" until then - with changes 114-116. It needs nothing from the owner.
3.H 5 (LAUNCH_SPRINT 92, "doctor notes -> rules and checks"): A MISS OF ITS OWN, not covered. Miss 311's steps name wins,
   the gap meter and the comment filter only; "doctor" in whatifs/ is 9 words in prompts, show, voice, stock, specials
   and the everyday list - no notes mechanism; the three plan files hold no "doctor notes". FOR THE COORDINATOR: one new
   entry of DEFERRED_TRIAGE (class B) and a row; B8's typing does not wait for it.
3.Q 6 (free in the picture, bound in the content): AGREED, on condition of change 103 - without it the content is not bound.
3.Q 7 (no gate on the Director's card): AGREED. It is written down for the pilot: `off_script` is counted on the first
   real films before any rule (open issue 259 (iii)).
3.Q 8 (rule 3): RULED in change 107 - no call; every model reader is sifted instead.
3.Q 9 (fake contests only): AGREED, with change 115.
3.M: right for steps 9-16; after 111 and 113 its line for 311 names `shorts2.py` too.

## 5.4, THE TEN QUESTIONS (for steps 9-16 only)
 1. NO until 115: a gold example no prompt serves only makes the machine bigger. The rest names a viewer or the scoreboard.
 2. NO until 105-107 (LAUNCH_SPRINT 66-80: the filter guards learning, drops before any model) and 111, 113 (Shorts first).
 3. NO until 102 (a problem that cannot fire), 108 (a filing that raises), 116 (a day that passes).
 4. YES after 101: the judge is strong, one family, not the writer's; it picks a picture or the still, it holds no video.
 5. YES: the curve, the sources and the frames are what YouTube and the render recorded. The new bars (`TEACH_DROP_X`, the
    gap's tie line) are starting values with no measured pairs - said in their notes; open for the pilot.
 6. NO until 117: the one paid call has no line of `costguard.lines` as written.
 7. YES: `_analytics`' own two requests, `triage`, `verify`, `expand`, the Palace's doors, the board's chain.
 8. Named in the memo: SCENE_SYSTEM, the "scene" call. Added here: the header of Comment_Queue (106).
 9. A free scene pairing a true number with another label (103); after 103, `clean` at every stored read and `drawn_plan`.
10. Written for the pilot: how often the judge says NONE; `off_script`'s share; whether outliers' ledgers are enough for
    Shorts; comments kept against points raised; every starting value.

HARDEST ATTACKED: step 15's `clean_free` (103), step 16's fail paths (102), step 13's order of drops (105, 106).

## REVIEW_B8_2.md - B8, round 2 (word for word)

VERDICT: APPROVED (with the exact edits below, typed into the memo by the first typing section)
# REVIEW_B8_2 - ROUND 2 after revision 1 (row R-B8-2; design reviewer, Fable 5.2 High; 27 Nov 2026)
Judged: N\DESIGN_B8.md after revision 1 (1565 lines) against N\REVIEW_B8.md (1-11), N\REVIEW_B8_part2.md (101-119) and
N\REVISION_B8_REPORT.md. Nothing was run but grep / awk / sed; nothing was changed but this file and the notes.

SAID PLAINLY FIRST: edit 1 is more than wording. The designer's own sentence "(i) fails only when no pass could run
for 2 days" is false by arithmetic, and as written ONE reading that raises holds every video for about a day. The fix
is one rule line and one test, given whole below, so no second revision round is asked. If the coordinator reads edit 1
as design work, it is the only item that would make this "CHANGES REQUIRED"; every other edit is wording or a place.

## WHAT WAS CHECKED, AND HOW
- THE 30 CHANGES, WORD FOR WORD (computed, awk over text with white space folded): the change lists hold 299 lines
  (150 in part 1, 149 in part 2); 293 stand in the memo word for word. The 6 that do not: change 6's three lines for
  3.H (they stand re-worded as issues 6, 7, 8 of 3.H's R1, lines 878-883 - read, same content) and change 118's lead-in
  and last line (re-worded at 1529-1537 - read, same content). So the report's APPLIED lines are true for all 30.
- THE DESIGNER'S OWN WORDS: read whole at 181-189, 246-291, 343-387, 435-456, 527-530, 572-585, 637-638, 688-721,
  825-828, 877-887, 1105-1108, 1120-1124, 1186-1190, 1407-1412, 1419-1422, 1523-1537, 1559-1565.
- IN THE TREE (R): whatifs/cli.py 46-60 and 80-95; whatifs/org/execute.py 247-262; whatifs/org/registry.py 18, 21, 34,
  41; whatifs/org/palace.py 941-946; whatifs/core.py 1073; grep for `run("script"` and for `"flat"` in whatifs/.

## THE EXACT EDITS (each typed into the memo before the first line of code; the line numbers are N\DESIGN_B8.md's)

1. A ROW THAT IS BEING TRIED MUST NOT FAIL `learning_due` (step 3's R1, 446-450; step 1's R1, 268-277). The fault:
   (i) and (ii) of `issues` fail 2 days after a case's day (398-400). `LEARN_MOVE_TRIES` is 3 and the passes are a day
   apart (the trigger waits 26 h), so the third failing pass comes 50 to 78 h after the day: between hour 48 and that
   pass a production job finds `LEARN_DAILY_AT` younger than 26 h, runs no pass, and the gate HOLDS THE VIDEO for one
   raising reading - the thing the parking was designed to prevent.
   IN step 3's R1 REPLACE "- so (i) fails only when no pass could run for 2 days." WITH: "- so (i) fails only for a
   row no pass has touched, or when no pass ran for 2 days."
   ADD to step 3's R1, after "(v) ... (step 2's R1, change 5 (b)).": "A ROW THAT IS BEING TRIED: (i) and (ii) leave
   out a row with `0 < int(row["tries"] or 0) < S("LEARN_MOVE_TRIES", int)` while the cell `LEARN_DAILY_AT` is younger
   than 2 days; such a row is counted in `stats["trying"]` and named in the check's detail. When `LEARN_DAILY_AT` is
   empty or older than 2 days the row is named as before (no pass ran: the loop is broken). Tests:
   `test_a_case_in_its_second_try_does_not_fail_learning_due` (a case 3 days past its day, `tries` 1, a pass 1 h ago:
   no problem; the same row with `LEARN_DAILY_AT` 3 days old: a problem)."
   ADD to step 1's R1, at the end of CHANGE 3's designer block: "The row a filer parks for a `ref` it cannot file
   carries `id`, `kind`, `ref`, `filed` and the claim as far as it was read; every other cell is empty; the filer's
   first-pass guard sees its `id`, so it is parked once."

2. THE LEVEL TRIGGER'S PLACE, READ (step 1's R1, 253-255; step 7's R1, 689-690). TO VERIFY (e) NOW READS: "TRUE:
   whatifs/cli.py, the branch `cmd == "produce"` (85-89 at HEAD): `research_catch_up()` (87) and `strategy_catch_up()`
   (88) stand before `produce(slot)` (89). A new `learning_catch_up()` is typed beside `research_catch_up` (55) in its
   form (its own `try`, never stops the production) and called on the line after 88; it holds both halves (`LRN.daily()`
   and `LIB.week()`, each in its own `try`). `CON.run("script", ...)` is called in one place only (episode.py 706), so
   this one call stands before every script gate."

3. CHANGE 4 (d) POINTS AT THE WRONG FUNCTION (step 4's R1, 519-521). At HEAD execute.py 251 is the last line of the
   reader `_arm(rid)` (249-251), which makes nothing. After "the function of execute.py 251 after its update" ADD:
   "(NOW READS: `execute._do_arm`, 253-255 at HEAD - `file_arms` is called after its `st.append(PB.TAB, [op["arm"]])`,
   also when the arm was already there)".

4. CHANGE 6, THE TWO `int(p["horizon"])` OF STEP 5 (541-543; one of the report's two NOT IN PLACE items). JUDGED: the
   R1 block's words "(the min_n argument)" are right and enough, and the second one must stay. So that no typist
   chooses, the call in point 1 NOW READS, in place: `file("prediction", memo_id, subject[:200], metric,
   p["direction"], "after", max(int(p["horizon"]), S("PREDICTION_MIN_N", int)), now + dt.timedelta(days=7 *
   int(p["horizon"]) + BR.LATENCY_DAYS))` - the seventh argument changes; the `int(p["horizon"])` inside
   `dt.timedelta` (the case's day) does NOT.

5. CHANGE 101, TO VERIFY (a) OF STEP 16 (1311-1314; the other NOT IN PLACE item). The old words still stand because
   the memo writes `"critic"` with quotes. JUDGED: the R1 block (1377-1384) carries the review's text whole and
   overrides. Typed in place, (a) NOW READS: "(a) how a call hands pictures to a model (the floor's or the look bar's
   call: the keyword of `MDL.ask` for image paths): the keyword for pictures is copied from the floor's call of
   `floor_gemini`;" - the words from `and that the "critic" ladder` to `not the typist's pick` go.

6. THE LIBRARIAN'S FOLD RULE HAS NO LINE OF CODE AND NO TEST (step 7's R1, 714-716). The designer's rule is right
   (only "accepted" or "proven"; never "testing", never a limit, never his own) but B8-B041's line carries no status.
   ADD to the designer's words for 9 (a): "The statuses are a line of `fold` of their own, typed BEFORE B8-B041's line
   (which stays as 3.V gives it): `if a["status"] not in ("accepted", "proven") or b["status"] not in ("accepted",
   "proven"): continue`. When exactly one of the two is "proven", that one stays and the other is superseded into it,
   whatever their ages. Test: `test_an_item_on_testing_is_never_folded` (two near copies, one on "testing": 0 folds
   and both still served; the same pair both "accepted": 1 fold)."

7. THE LINK DROP LINE DROPS HONEST COMMENTS (step 13's R1, 1105-1108). "a bare name ending .in .me .co" matches a
   sentence typed without a space ("great video.in my view the hook is slow", "thanks.me too"), and "sub to" alone
   matches a viewer speaking of THIS channel ("I would sub to you if the music were lower" - a point about sound).
   The second sentence of the designer's words NOW READS: "`LINK` is one compiled pattern, any case, of four parts:
   (1) `https?://` or `www\.`; (2) `\b[a-z0-9-]{2,}\.(?:com|net|org|io|ly|tv|co\.in|co\.uk)\b`; (3) a bare name
   ending .in .co .me .gg ONLY when a slash follows it: `\b[a-z0-9-]{2,}\.(?:in|co|me|gg)/`; (4) a call to another
   channel: "my channel", "my video", "sub to my", "subscribe to my", "check out my"." The place of the line (after
   the `spam_risk` drop, before the off-the-subject drop) stands. Test:
   `test_a_sentence_typed_without_a_space_is_not_a_link` (kept: the three sentences above; dropped: "coolsite.com",
   "visit coolsite.in/abc", "www.x.in", "sub to my channel").

8. THE 'SOUND' QUESTION'S ADDRESSEE (step 13's R1, 1122-1124). The designer's settlement of changes 2 and 109 is
   right and is now a fact: D7's cadence is "episode" (registry.py 34), D1's is "daily" (18). REPLACE "if D7 runs only
   with an episode the memo goes to ["D1"] and names D7 in its text" WITH: "D7 runs only with an episode (registry.py
   34, read in round 2), so the memo ALWAYS goes to ["D1"]; its text begins "FOR D7 (voice and sound):".
   `test_a_sound_point_reaches_d7_once_as_a_question` keeps its name and asserts: `to == ["D1"]`, the text names D7,
   one memo after two passes."

9. 3.H's R1 (886-887) gains two open issues for the pilot (none holds a video; none needs anything from him):
   "13. (change 6) how many predictions close "unanswered" for want of `PREDICTION_MIN_N` videos of one kind and so
   retire their item unjudged (step 5 point 3: every verdict but "held" retires) - counted in the first month before
   the value is kept. 14. (109) a sound question reaches D7 only through D1; whether D1 acts on it is read in the
   pilot."

## JUDGED SOUND AS WRITTEN (the designer's own words)
- THE PARKED CASE (268-280): `tries`, `LEARN_MOVE_TRIES` 3, `park`, the verdict kept, `moved` "parked ...", one problem
  memo keyed per case to D1. A parked row is in neither list of `daily` (no empty verdict; `moved` not empty) - checked
  against the loop of change 3. Sound with edit 1.
- THE LEVEL TRIGGER AND `learning_due` (247-255, 446-455, 689-691): sound with edits 1 and 2. A pass that raises writes
  no `LEARN_DAILY_AT`, so the next production job tries it again; with `LEARN_LOOP_ON` false neither runs.
- `_move_technique` (582-584, 1186-1190): one function, the gap branch or `_move_item`; `_move_item`'s words match
  step 5 point 3 (550-551, read). Sound.
- `DRAWN_JUDGE_EST_INR` "10" (1407-1409): `VIEW_FLOOR_EST_INR` is "40" at core.py 1073 (read); a quarter is 10. Sound.
- `limits_left_out` IS A NOTE (717-720): palace.py 943-945 appends to `notes`, not to `problems` (read). Sound.
- THE ADDRESSEES LINE taken as written, no creative addressee (384); 3.H 4 and 3.H 5 left to F-B8b (1559-1562);
  the breaks stay 86 with 14 re-worded (825-828, 1419-1422). Sound.
- "A Council memo with direction "flat"" is the review's example only: no `"flat"` direction is in whatifs/ at HEAD
  (B6b is not merged), so the parked-case memo is not a daily stream today; the typist of step 5 reads B6b's schema
  and names in TYPED what a legal "flat" prediction becomes if the schema allows one (not a parked problem).

## NOT READ, SO NOT JUDGED
The bodies of the review-copied bullets were matched by script, not read again for sense (they are round 1's own
text). The R1 blocks of 3.M, 3.N and 3.S; N\BREAKS_B8.json; the old step bodies beyond the lines named above;
READINGS' own word for "none" (stays with the typist, in TYPED).

## REVIEW_B8b.md - B8b, round 1 (word for word)

VERDICT: CHANGES REQUIRED
REVIEW_B8b - N\DESIGN_B8b.md (row R-B8b; design reviewer, Fable 5.2, High; 27 Nov 2026; not this memo's lane).
The two ideas are right and stay: the duel of one candidate a maker (C) and the doctor's notes as the exam of their own
rule (F). No second challenger: agreed (F-A is true: N\DESIGN_V4b.md 1182-1203). Nine changes, each found in the tree or
in the memo's own lines. I ran nothing; every tree fact below is a line I read today.

THE CARD'S FOUR COUNTS: Step 1 = 6 https addresses (>= 5: met by count; the memo itself says 1, 3 and 4 carry no weight
and that it opened no page - true and said, no change). Step 2 = 7 lettered designs, C and F marked ORIGINAL: met.
DEPENDS ON: present. BREAKS SHARE 15: counted, 6 + 9 = 15, right today; recounted after changes 2, 3, 5, 6.

## CHANGES (the memo must ...)

1. STEP 5 - THE CANDIDATE IS REFUSED BY ITS OWN DOOR, THREE WAYS. `strategy.file` (org/strategy.py 611-624) is the one
   writer of tab Candidates and: 621 `if kind not in ("machine", "hand", "subject", "name"): state = "refused: unknown
   kind"` (the memo files kind "rule"); 619 + 622 a source is a DICT with `url` and `date`, else "refused: no dated
   source" (the memo files episode ids); 623 `policy` must be "ok", else "refused: no policy reading"; 620 `how` must be
   a dict (the memo files a string). Tab Candidates (core.py 189) has no column `source`. `filed(f"note:{t}")` is not a
   function of the tree and is not needed: 615-617 the id is sha1 of kind|title and "the same id twice is a no-op".
   So no doctor type could ever graduate, and steps 6 and 7 would never run. TO VERIFY (f) named the check and wrote
   no outcome. THE MEMO MUST choose the door after reading it, and write the call word for word, one of:
   (i) the Palace: one item a type through `palace.add`, started "proposed" by "D10" (palace.py 23: `"proposed": ANY`),
       key f"note.{t}", its dated evidence = the counted rows (episode id + ts); the Council moves it (palace.py 23,
       30-35); `graduated(t, st)` = that item's status is in ("accepted", "proven"); it then reaches the writer through
       `palace.playbook` (palace.py 18 SERVABLE) - which is what step 6 already says of a card rule; or
   (ii) Candidates: the kind of the four that fits, `how` as a dict, a dated source the door accepts, the policy
       reading, and the exact `state` word that means accepted - each read from strategy.py 611-660, none guessed.
   I did not read `palace.add` nor strategy.py after 624 (cap): the designer does. THE SAME DEFECT sits in B8 step 14
   point 6 (source "contest", its TO VERIFY (c)): one line for R-B8's lane, below.

2. STEPS 4 AND 7 - A SCRIPT THE DOCTOR FOUND CLEAN LEAVES NO ROW, SO THE RATE CANNOT COUNT IT. `notes` writes one row a
   NOTE; step 7's "n = doctored scripts since" is read from those rows. A script with no note is invisible: the share
   is too high, and when the rule works fully n is 0 and the best outcome reads "not measured".
   TEXT, step 4 point 2 gains: "`if not items: items = [{"type": "none", "note": ""}]` - a doctored script with no note
   is ONE row of type 'none'; `NOTE_TYPES` is not changed; `typ = "none"` passes only from this line." Step 5:
   `if t in ("other", "none"): continue`. Step 7: "doctored scripts = the distinct `episode_id` of ALL rows since".
   Test `test_a_script_with_no_note_is_counted_as_doctored`; one break on the new line.

3. STEP 2 POINT 3 - `sides = [wk] * n_w + [ck] * n_c` NAMES THE WRONG MAKER ONCE A LINE IS DROPPED, AND CARD HOOK HAS NO
   `info["scores"]`. The hook lab drops lines before it judges (hooks.py 91-93 empty lines; 128-130 `kept`, "passed the
   word-limit / greeting / hype checks") and it is judged by ONE critic call (hooks.py 96-100 `ask_fn("critic", ...)`,
   payload id + line only - blind), each candidate getting `c["total"] = combine(sc)`; with the judge down the scores
   are a heuristic (136) and a skipped candidate gets a guessed score (139-140, issue "not_scored").
   TEXT, point 3 now reads: "each candidate carries its maker from where it is MADE (`"maker": wk` / `ck` on the dict,
   never shown to a judge); `sides` is read off the candidates in the order they are judged, never built from counts.
   CARD HOOK: `if scored_by == "judge":` then `js = [c for c in kept if "not_scored" not in c["issues"]]`,
   `LRN.duel("hook", episode, [c["maker"] for c in js], {"scores": [c["total"] for c in js]}, [c["line"] for c in js],
   win=<index in js of the applied line, or None>, judge="critic", extra=...)`; a heuristic run files the no-duel row.
   CARD SHORT: `R2.jury` of two (room2.py 33-57: Borda `scores`, `notes` by index), judge "jury"."
   `duel` gains `judge="jury"` and `win=None` and passes `judge` on. `summary` names the two CHAIN KEYS: the writer of
   HOOK and TITLE is chain "sonnet" (models.py 148-149), never "Opus" in a line to him.
   Test `test_a_dropped_line_never_shifts_a_maker` (the writer's second line fails validation: the row still names
   the right chains); break `[c["maker"] for c in js]` -> `[wk] * n_w + [ck] * n_c`.

4. STEP 2, TO VERIFY (a) - CARD TITLE HAS NO JURY, AND DESIGN D IS A PAID CALL NO TYPIST MAY ADD. packaging.py holds no
   `.jury(` call; the titles are ordered by code (`rank_titles`, packaging.py 253; `shock_score` 236). "Takes design D
   ... with its paid line" lets a typist add a jury a long video while the memo says "NO paid call ... every COST line
   none" (repo hard rule 2: a line, a cell, `tests/paid_calls.py`, a fake).
   TEXT: "(a) CARD TITLE: the judge is code. `scores[i]` = the number `rank_titles` gives title i, or `n - 1 - place`
   when it gives an order only; `judge="rank_titles"`; `summary` says for this card 'judged by code, not by a jury'.
   Design D is NEVER typed from this memo: a second jury is a new line of `costguard.lines` and goes back to design."
   The designer reads packaging.py 253-270 and keeps the one outcome that is true.

5. STEP 1 (3.Q 1, RULED) - THE SEAT IS DRAWN, NOT SEAT ONE. In this tree a list's order carries meaning: one call
   writes all n hook lines with a `type` each (hooks.py 88-93) and `room2._archetypes` puts the favoured arm FIRST
   (room2.py 63-64). Seat one would measure "the shape a maker lists first", and differently for a list of 10 and of 3.
   TEXT, point 1: "`pair(sides, scores, key="")`: `makers = list(dict.fromkeys(sides))`; `if len(makers) != 2 or
   len(scores) != len(sides): return None`; `a, b = (_seat(sides, m, key) for m in makers)`; the tie and the return
   as written. `_seat(sides, m, key)`: `ix = [i for i, s in enumerate(sides) if s == m]`; `return
   ix[int(hashlib.sha1(f"{key}|{m}".encode("utf-8")).hexdigest(), 16) % len(ix)]`. `duel` passes `key=f"{ep}|{card}"`."
   B8b-B01 becomes `a, b = (_seat(sides, m, key) for m in makers)` -> `a, b = (max((i for i, s in enumerate(sides) if
   s == m), key=lambda k: scores[k]) for m in makers)`. Test 1 is renamed `test_the_duel_is_one_drawn_seat_a_maker_
   never_the_best_of_many`; new `test_the_seat_is_the_same_on_a_second_run`. Title of step 1 and design C follow.

6. STEP 1 POINT 2 - A DUEL'S WINNER IS NOT A GOLD EXAMPLE UNLESS IT IS THE LINE THE CONTEST CHOSE. `text=texts[p[0]]`
   hands B8's `_gold` (step 14 point 3) the strong maker's SEAT, which may have ranked ninth of thirteen; the writer
   would be taught from lines the judge did not pick.
   TEXT: "`text=texts[p[0]] if win is not None and p[0] == win else ""`"; TO VERIFY (k): "B8's `contest` calls `_gold`
   only with a non-empty text; if it does not, its gold line gains `and text` (B8's file, said in TYPED)". Test
   `test_a_duel_won_by_a_line_the_contest_did_not_choose_is_no_gold`; one break (`p[0] == win` -> `True`).

7. STEP 6 - THE CHECK IS THE ORGANISATION'S, IT CAN HOLD A VIDEO, AND IT FAILS WHERE THE ROOM NEVER RAN.
   (i) `doctor_learned` asks "did our measure run", not what a viewer gets: repo recipe - it goes into
   `rnd.ORG_CHECKS`; "`rnd.SHOW_CHECKS` is raised by one" is removed. (ii) only `room2.write` records
   `d["doctor_learned"]`; a script written any other way would FAIL for ever once a type graduates. TEXT: "NA also
   when `"room_v2" not in d` (room2.py 82 writes it: the room did not write this script, so nothing could run)".
   (iii) line 84 "No step holds a video" and 3.W "no hold is added" are untrue of a script-stage FAIL: the memo says
   in one sentence what a FAIL of this check does to the video, as `contract.run` does it, and corrects both lines.
   (iv) TO VERIFY (i) gets both outcomes: "IF the room's revision is a line of `costguard.lines`: as written. IF NOT:
   `if fixes: fixes += ...` - a learned finding never CAUSES a revision that would not have run - and the missing
   line is reported in TYPED as a finding against the cost model."

8. STEP 7 - NO MARGIN, NO FLOOR FOR THE 'BEFORE', AND "RETURNS THE RULE" IS NOT WHAT B8 DOES. (i) "base = the same
   share before" calls 3 of 6 against 5 of 9 a fall. TEXT: "`"base": before - S("DOCTOR_NOTE_DROP", float)`; cell
   `DOCTOR_NOTE_DROP` 0.15 '(a starting value ...)'; with fewer than `DOCTOR_NOTE_MIN_N` doctored scripts in the
   before window the case is 'not measured'". Test `test_a_fall_inside_the_margin_is_not_held`. (ii) TO VERIFY (j)
   ANSWERED: N\DESIGN_B8.md 626 `MOVERS["hypothesis"] = MOVERS["question"] = _move_hypothesis` - it only TELLS
   Strategy and the case's `tell` department; nothing is moved. So design F's "keeps or returns the rule" and step
   7's "Failed = B8's own move" become: "a failed case is TOLD to D1 and D10 with the two counts; the rule is
   returned only by the Council (item 124)".

9. THE MEMO'S OWN CLAIMS. (i) Lines 7-8 say every TO VERIFY has both outcomes; (c), (f), (j) had none. (c) ANSWERED:
   "hooks" (models.py 149), "packager" (148) and "short_writer" (155) are keys of `ROUTES`; `route` turns chain
   "script" into "fable" or "opus" (174); the hook lab asks task "hooks" (hooks.py 88). Left to the typist, with the
   outcome "a different task name is written into `WRITER_OF` and TYPED": the task of the packager's title call and
   of the Short's first line. (f) = change 1. (j) = change 8. (ii) Step 2 point 2's reason ("the Short's writer IS
   the challenger's chain") holds for card SHORT only; say so. (iii) A new part "3.P FOR THE PILOT" holds what only
   reality answers (5.4 question 10): whether a listed-first effect exists; how often a two-line jury ties (a 2-2
   split is a tie by design, so card SHORT may fill its count slowly - `summary` prints the tied duels beside the
   counted ones); `DOCTOR_NOTE_MIN` 3 in 28 days will be met by volume alone for most of four types.

## THE DESIGNER'S QUESTIONS, RULED
3.Q 1: the drawn seat - change 5.
3.Q 2: THE ARITHMETIC IS RIGHT (redone by hand: 163 of 256 at a tie; 7459 of 65536 = 11.4% at 3 of 4). `GAP_MIN_N` 8
   stays for the weekly line and the gold cases - they print the count and move nothing of his. It is too few for the
   GRADUATION case (B8 step 14 point 5), the one reading D1 and D11 step a share down on. FOR R-B8's LANE, not this
   memo: a cell `GAP_GRAD_MIN_N` 20 for that case only (binomial table, n 20, p 0.75: 11 wins or fewer = 4.1%); the
   typist's test computes the sum exactly. A card that has not 20 duels by its due day is "unanswered" and is TOLD -
   nothing is called learned without the count. B8b's 1.3 stands as written.
3.Q 3: ALIVE. JOB_CARDS_29NOV.md 218 names T-V4b-3 (L1 07:30-09:00) as the job after the V4b code review, and
   N\TYPED_BM-V4b.md 55 puts step 10 in its stack. No row of JOB_CARDS begins with T-V4b-3 and I found no line that
   names step 8b in its brief. FOR THE COORDINATOR: T-V4b-3's brief names V4b 8b AND B8b step 2 with its breaks; the
   memo's own rule (lines 127-129) covers the order.

## 3.H, THE THREE NAMED-NOT-DESIGNED ITEMS (by Grep, any case, of SUNDAY_PLAN_29NOV.md, JOB_CARDS_29NOV.md,
## DEFERRED_TRIAGE.md, DEFERRED_SWEEP.md for challenger, craft grid, exam, optimizer, pacing map, first 30 s: NO line)
1. A challenger on the BASE budget after 10 Jan: A MISS OF THIS BUILD, IN NO ROW. Ordered by LAUNCH_SPRINT 62-64
   ("decided by V4 on measured gain against cost"). V4b does not cover it: DESIGN_V4b 647 "with the lane closed every
   key of rule CREDIT has the target 0" and 1182 the switch is True only while "the lane is open". It can ACT only on
   a real gap reading, but its lever and its cost line are build work (item 238). One new entry, V4b's lane.
2. Cards "first 30 s" and "pacing map": A MISS OF THIS BUILD, IN NO ROW. His record names both as cards (02 line 904)
   and as the challenger's words (02 lines 940-941); DESIGN_V4b 1187 narrows HOOK to the opening line in its own
   words and no file rules that narrowing. One new entry, V4b's lane; each is a paid call, so each needs its line.
3. THE EXAM: NOT A MISS - designed in N\DESIGN_V4c.md (417 "run the exam of a card ... `EXAM_EVERY_D`", 546, 1084);
   it is V4c's typing. THE OPTIMIZER: A MISS, IN NO ROW AND IN NO MEMO. 02 lines 926-927 give it to B8 ("B8 - ...
   gold items promoted and retired, the optimizer"); the word is in none of DESIGN_B8, V4b, V4c, B6b, B10 (the one
   hit in DESIGN_B8, 1225, is "the example"); entry 311 of DEFERRED_TRIAGE (313: "teacher loop, gap meter, traffic
   ledger, trials") does not name it. One new entry, class B, B8's lane.
None of the three needs anything from the owner.

## FOR R-B8's LANE (one line each): B8 step 14 point 6 files through the same door as change 1 and is refused the
## same three ways; the graduation count of 3.Q 2.

## THE TEN QUESTIONS OF 5.4 (N\PACK_CHECKLISTS.md 5-16)
1 yes - one true line a card a week, and scripts that stop repeating a named fault; step 3 types nothing. 2 in part -
items 112-114 and 124 are kept; the first 30 s and the pacing map are named, not built (3.H 2). 3 NO as written -
changes 1 and 2. 4 no - notes and reasons are DATA in no prompt; nothing gates on a count. 5 not touched - no measure
of a film, and no limit without pairs (step 6). 6 yes only with change 4 and 7 (iv). 7 yes - V4b's challenger, B8's
docket, V4c's doctor. 8 named in 3.N; the checks' count test moves with change 7 (i). 9 a script made worse by four
learned findings in the one fix; the script gate that stands today holds it, `DOCTOR_SELF_MAX` bounds it. 10 not
written down - change 9 (iii).

HANDOVER (the cap ended the reading here): NOT read by me and still open for the designer or the typist -
`palace.add` and strategy.py after 624 (change 1), the body of `rank_titles` (change 4), the room revision's line in
`costguard.lines` (change 7 iv), V4c step 4's reply shape (TO VERIFY (e)), `palace.playbook` for the three writer
tasks (TO VERIFY (d); palace.py 18 says an item on test MAY be served), T-V4b-3's own brief.

## REVIEW_B8b_2.md - B8b, round 2 (word for word)

VERDICT: CHANGES REQUIRED
REVIEW_B8b_2 - round 2 of N\DESIGN_B8b.md, REVISION 1 (row R-B8b-2; design reviewer, Fable 5.2, High, lane L4; 27 Nov 2026; not this
memo's lane). Four changes, each a literal text. ONE blocks (change 1): the candidate now passes `strategy.file` and is then refused by
the next gate behind it, so no doctor type can ever graduate - the same class of fault as round 1's change 1, one gate further.
NO THIRD REVIEW IS NEEDED: each change is a replacement the designer's lane pastes; the code reviewer checks them from
N\NOTES_REVIEWER_B8b.md. I ran no python and no test. Every tree fact below is a line I read today.

## HOW I CHECKED THE NINE CHANGES OF REVIEW_B8b
READ LINE BY LINE: the head (1-25), REVISION 1 (83-126), step 5 (281-343), step 7 (387-415), step 8 (416-441), FOR B8 STEP 14
(442-470), 3.M (489-532), 3.P (533-545), 3.Q (546-555). BY LITERAL SEARCH of the texts REVIEW_B8b ordered (not read line by line - the
cap): steps 1, 2, 4 and 6. Every ordered text is in the memo once or more; three are wrapped over a line end (141-142, 162, 212).
1 APPLIED as written (door (ii), the call word for word, the state word read, `graduated`) - but see change 1 below.
2 APPLIED (`if not items: items = [{"type": "none", "note": ""}]`; `("other", "none")`; all rows' distinct episodes; the test; B18).
3 APPLIED (`[c["maker"] for c in js]`; the `not_scored` filter; `judge="critic"`; the test; "sonnet" named).
4 APPLIED (`judge="rank_titles"`; "judged by code"; design D "goes back to design").
5 APPLIED (`_seat`, the sha1 draw, `key=f"{ep}|{card}"`, both tests, B01).
6 APPLIED (`text=texts[p[0]] if win is not None and p[0] == win else ""`; the test; TO VERIFY (k)).
7 APPLIED (`rnd.ORG_CHECKS`, `SHOW_CHECKS` stays 62; NA when `"room_v2" not in d`; the WHAT CAN HOLD A VIDEO paragraph is true to
  what it cites; `if fixes: fixes +=` as the second outcome).
8 APPLIED ((i) margin and floor - corrected by change 3 below; (ii) told, never moved).
9 APPLIED ((i) the head; (ii) "card SHORT only"; (iii) part 3.P).
THE CARD'S FOUR COUNTS: Step 1 holds 6 https addresses (>= 5); Step 2 holds designs A to G with the word ORIGINAL; DEPENDS ON is
present; BREAKS SHARE 24 = 9 + 15, counted (B01-B06, B16, B17, B23; B07-B15, B18-B22, B24) - it becomes 27 = 9 + 18 with the changes below.
THE NEW STEP 8: RIGHT. Its three prefixes are RULINGS_U2d RULING 1 point 1's three, letter for letter; the line sits in the door itself
(`policy_read`), so B6b, V5 and B8b are narrowed in one place; RULINGS_U2e item 7's two conditions hold ((a) `/answer/1311392` and
`/answer/72431` are under `https://support.google.com/youtube/`; (b) the test's watch-page leg is at `policy_read`). No change.
THE "FOR B8 STEP 14" EDIT: its door half is right (kind, dict source, `policy_of`, nothing written while waiting, card SHORT parked by
strategy.py 626 as it says). It carries change 1's fault and cannot take change 1's cure: see FOR R-B8's LANE.
3.M: RIGHT AS PLACED. (a) and (b) to V4b step 8b / step 10, (b) also one line to V4c step 3, (c) a new B8 step after step 14 and after
V4c step 3 - this is REVIEW_B8b 3.H word for word in its effect; what is typed HERE for them (B8b-B23, the unknown-card test) is real
and enough. Not checked by me: that `GAP_TIE_MARGIN` in (a) is a cell B8 really types (V4b's designer reads it).

## CHANGES (the memo must ...)

1. STEP 5 POINT 3 (BLOCKING) - THE RULEBOOK REFUSES THE ARM, TWICE, AND A DROPPED ROW BARS THE TYPE FOR EVER.
   THE TREE: a class C ticket is executed by `execute._plan_arm` (whatifs/org/execute.py 235-246), which hands the candidate's
   `value` to `playbook.vet` (whatifs/playbook.py, `def vet`): `"no source link" if not re.match(r"^https?://[^\s/]+\.[^\s/]+", url)`
   - the memo files `"source_url": ""`; `"unknown metric" if metric not in METRICS` with playbook.py 8 `METRICS = ("pack", "open",
   "hold", "shorts")` - the memo files `"metric": "script"`. `_plan_arm` then raises `Refused("the rulebook refuses the arm: ...")`.
   So the row never reads "running since", `graduated` is never True, steps 6 and 7 never run; and `file` never looks again at an id
   it once wrote (strategy.py 617-618). `decide_trial` itself (653-671, read) asks for neither key - the refusal is one call later.
   TO VERIFY (l) named this and left it to a typist; it is ruled here (DOUBT 2 below).
   TEXT (a), in the `STR.file` call of point 3: `"metric": "script", "source_url": ""` becomes
   `"metric": "hold", "source_url": f"sheet:Doctor_Notes/{sorted(e)[0]}"` - "hold" because the four rules are about the body of a
   long video and the rulebook's other three members are the packaging, the first seconds and Shorts.
   TEXT (b), new point 5 of step 5, WHERE gains `whatifs/playbook.py:vet` and `whatifs/org/execute.py:_plan_arm`:
   "5. THE RULEBOOK TAKES OUR OWN COUNTED EVIDENCE ONLY FOR A RULE TYPED IN CODE. `vet(cands, existing=(), now=None, own=())`; its
   first test becomes `"no source link" if not (re.match(r"^https?://[^\s/]+\.[^\s/]+", url) or (rule in own and
   url.startswith("sheet:")))`. In `_plan_arm` the one `PB.vet(` call gains `own=tuple(LRN.NOTE_RULES.values())` (`LRN` = the module
   step 4 types `NOTE_RULES` in, imported inside the function). A model's rule can never claim it: `own` is a closed list typed in
   this memo, and the research job's call of `vet` passes none. `evidence_label` gives such a row 'plausible', never 'official'."
   TO VERIFY (o): Grep tests/ for `PB.vet(` and `def vet(` pins and for the source text of `_plan_arm`'s call (memory "tests pin the
   source text of calls"). IF none pins the changed text: as written. IF one does: "NEEDS RULING <test>" in TYPED, the test is not
   touched, step 5 WAITS.
   TO VERIFY (p): `strategy._follow` (679-684, not read by me) and `_plan_arm`'s slot line (execute.py 244: `Refused("all 3 trial
   slots are in use ...")`, playbook.py 10 `MAX_TRIALS` 3). IF a ticket refused for full slots leaves the candidate "trial" or
   "filed" (it is tried again): as written. IF it writes "dropped: ...": "NEEDS RULING strategy._follow: a full rulebook drops a
   doctor rule for good" in TYPED - a typist adds no retry.
   TESTS: test 4 is driven to the END, the way tests/test_v12_strategy.py 770-790 drives its packager candidate:
   `test_a_doctor_rule_passes_the_rulebooks_own_gate_and_runs` (filed -> `trial_move` -> `decide_trial` -> the ticket executed in
   fake mode -> the row's state starts with "running since" and `graduated(t, st)` is True); new
   `test_a_models_rule_with_a_sheet_address_is_still_refused` (`PB.vet` of a 40-character rule not in `own`, `source_url`
   "sheet:Doctor_Notes/x": rejected, "no source link"; the same call with `own=(that rule,)`: accepted).
   BREAKS: B8b-B25 `"metric": "hold", "source_url": f"sheet:Doctor_Notes/` -> `"metric": "script", "source_url": f"sheet:Doctor_Notes/`
   (the first test: "dropped", never "running since"). B8b-B26 `(rule in own and url.startswith("sheet:"))` ->
   `(url.startswith("sheet:"))` (the second test). 3.N gains the pins of (o); 3.W gains "the rulebook's source gate: opened only for
   a closed list of code-typed rules".

2. STEP 5 TEST 6 AND DEPENDS ON - THE THREE BATCHES DO NOT YET FILE ONE WAY (the cross-check the brief ordered).
   B8b files through `council.policy_of` (B6b's function) and `policy_of` ends in `strategy.policy_read` (the one door): B8b = B6b by
   construction, and V5 ends in the same door - right. TWO differences remain, both in `policy_of` part (b), which is the ONLY part
   B8b and B8 ever reach (they pass `{"evidence": []}`): RULINGS_U2d 1 part 2 (b) takes a `finding` raw, so (i) the words "no quoted
   text returned by the search tool" are filed as a "sentence" where V5's K5 (RULINGS_U2e 1 point 3) refuses them, and (ii) a finding
   "quote: X" is filed as "quote: X" where V5's K6 files "X". RULINGS_U2e SEEN (i) named (i) and ordered nothing.
   TEXT, DEPENDS ON, after "(`council.policy_of`, `POLICY_PAGES`;": "with part (b) reading a finding as V5's K5 and K6 do - `f =
   str(e.get("finding") or "").strip()`; `if f.startswith("no quoted text"): continue`; the sentence `(f[7:] if f.startswith(
   "quote: ") else f)[:400].strip()` - a line of B6b's lane (REVIEW_B8b_2 change 2), never typed here;".
   TEXT, test 6 gains a leg: "the only `policy_rule`'s only finding is 'no quoted text returned by the search tool': tab Candidates
   stays EMPTY; the finding `"quote: " + Q`: filed, and the row's sentence is `Q`. IF this leg is red on B6b's typed `policy_of`:
   'NEEDS RULING council.policy_of part (b)' in TYPED - no guard is typed in `learning`."
   Why not in the door: a line in `policy_read` would make V5's break V5-B052 pass unseen. Why not here: a third copy of one rule.

3. STEP 7 - A SMALL SHARE CAN NEVER HOLD (DOUBT 3, ruled now; it is arithmetic, not a pilot question). With `base = share(before) -
   0.15` a type that stood on 3 of 20 scripts has base 0.0 and reads "failed" even at 0 of 20 - a false line to D1 and D10.
   TEXT: `"base": share(before) - S("DOCTOR_NOTE_DROP", float)}` becomes `"base": share(before) - min(S("DOCTOR_NOTE_DROP", float),
   share(before) / 2)}` - "the share must fall by the margin, or by half where it started under twice the margin". 5 of 9 against
   3 of 6 is still no fall (base 0.406). New test `test_a_small_share_can_still_hold` (3 of 20 before: 1 of 20 since is held, 2 of 20
   is not). B8b-B21's FIND follows the new line (REPLACE `"base": share(before)}` and its test stand); B8b-B27 `min(S(
   "DOCTOR_NOTE_DROP", float), share(before) / 2)` -> `S("DOCTOR_NOTE_DROP", float)` (the new test). 3.P 5 is REPLACED by: "Whether
   0.15 and the half are the right sizes; the pilot's first counts say."

4. 3.P AND BREAKS SHARE. (i) 3.P 4 is REPLACED by: "THE QUEUE: one trial at a time, `TRIAL_GAP_DAYS` apart, the OLDEST filed machine
   candidate first - and the queue is shared with B6b's Council trials and V5's Observatory patterns, so four doctor types are tried
   over four months AT THE EARLIEST. Until its trial runs a type has no code measure and no rule; the doctor still reads every script
   and the room still repairs from its notes (V4c step 4), so no video is worse for the wait - the wait costs doctor calls, not
   quality. `summary` prints for each waiting type its place in the queue." (ii) 3.P gains: "7. A rulebook trial is a coin flip a
   video (playbook.py `coin`): while a rule is on trial about half the scripts carry it, and step 7's 'since' share mixes both
   halves; the code measure of step 6 runs on all. The exam reads the measure and the rule together and reads the rule alone at
   half strength. If the pilot's counts cannot separate them, a later row splits 'since' by the coin - not typed here."
   (iii) BREAKS SHARE becomes "27 (B8b-B01 to B8b-B27)": section 1 holds 9, section 2 holds 18 (B25, B26, B27 added).

## THE DESIGNER'S DOUBTS, RULED
DOUBT 1 (one trial at a time, about four months for four types): THE ONE DOOR AND ITS QUEUE STAND. No second TRIAL lane and no Palace
   door. Why: (a) the three batches file one way only if there is one door; (b) one trial at a time is what lets Strategy say which
   change moved the number - two doctor rules started together could not be told apart; (c) nothing a viewer sees waits on it (change
   4 (i)): graduation moves the catch earlier and makes it free, it does not add the catch. The memo's "about four months" was the
   floor, not the estimate, and the wait must be visible to D10: change 4 (i). If real readings show the queue starving the sprint,
   the cell `TRIAL_GAP_DAYS` is D1's lever; that is a decision on measured numbers, not a build change.
DOUBT 2 (`value.source_url` empty, `sheet:` sources): AT THE DOOR, FINE - `strategy.file` (619, 622) asks only a non-empty `url` and
   `date`, and `decide_trial` (653-671) reads `how.target`, `how.metric`, `value.rule`, `value.metric` only. AT THE EXECUTOR, REFUSED
   - change 1. Never the policy page as the rule's source (the designer is right: it says nothing about the rule, and
   `evidence_label` would call the rule "official"). `how.metric` "long_hours_per_video_28d" is a key of `strategy.METRICS` (53): right.
DOUBT 3 (the 0.15 margin as a difference of shares): change 3.
ALSO ASKED IN 3.Q: `blog.youtube` STAYS - RULINGS_U2d 1 names it and one list is the point; dropping it is a ruling on U2d, not a
   line of this memo. The optimizer (3.M (c)) has no design: true, placed right, nothing to type here.

## FOR R-B8's LANE AND THE COORDINATOR (one line each)
1. "FOR B8 STEP 14" point 6 AS EDITED is filed and then DROPPED FOR GOOD by `playbook.vet`: `"source_url": ""` (no source link),
   `"metric": "script"` (unknown metric; card hook = "open", card title = "pack"), and `"rule": same[0]["reason"]` is unbounded where
   `vet` asks 20-240 characters (and `file` cuts `how` at 2000 characters of JSON: a long reason leaves a row `decide_trial` cannot
   parse). Change 1's cure does NOT fit it: a judge's reason is a model's words, not a closed list typed in code. It needs its own
   ruling in B8's lane BEFORE point 6 is typed; until then point 6 is not typed (the rest of the edit - (1), (5), (6) - stands).
2. B6b's lane: `council.policy_of` part (b) takes the two lines of change 2 (RULINGS_U2e SEEN (i)), before B8b step 5 is typed.
3. B6b's lane, as the memo's step 8 point 3 already says: `council.POLICY_PAGES = STR.POLICY_PAGES`, never two lists.
4. Step 5 now touches `playbook.py` and `execute.py`: T-B8b-2's brief names both files and the pins of TO VERIFY (o).

## THE TEN QUESTIONS OF 5.4, ONLY WHERE ROUND 2 MOVES AN ANSWER
3 (can it be built and run as written): NO until change 1 - then yes. 6 (money): unchanged, no paid call; change 1 adds none.
9 (what could go wrong): a model's rule entering the rulebook with no web source - closed by `own` being a code-typed list and
B8b-B26. 10 (the pilot): changes 3 and 4.

HANDOVER (not read by me, the cap): steps 1, 2, 4, 6 line by line (searched, not read); `strategy._follow` 679-684; `PB._dup`, `BAD`
and `is_official`'s body; how the fake executor runs a ticket in tests/test_v12_strategy.py 770-790 (the designer read it); the real
value of cell `TRIAL_GAP_DAYS`; `palace.add`. 10 tool rounds.

## REVIEW_B8b_3.md - B8b, round 3 (word for word)

VERDICT: APPROVED
RE-CHECK of N\DESIGN_B8b.md against N\REVIEW_B8b_2.md
Job RC-U2 (re-reviewer, Opus 5.5 Extra high; not this memo's designer or its earlier reviewers), the R-FOLD-U1 job of the U1 precedent.
The fold of record: FOLD-B8b-rev2 (SUNDAY_LOG 22:29 UTC 27 Nov); the memo's own fold list is at DESIGN_B8b.md 98-104.
READ: REVIEW_B8b_2.md whole. DESIGN_B8b.md by Grep and these line ranges only: 96-121, 288-384, 440-447, 488-535, 580-619.
Nothing was run (no python, pytest or ffmpeg); no file was changed except this one and N\RC_U2_SUMMARY.md.
RESULT: all 4 required changes are FOLDED word for word (wrapped over line ends where the memo wraps); the gate shape holds.

## CHANGE -> FILE:LINE QUOTE
| change | part | DESIGN_B8b.md line | quote (1-2 lines) | folded |
|---|---|---|---|---|
| 1 (a) | point 3's `STR.file` value | 346 | `"long_hours_per_video_28d", "value": {"rule": NOTE_RULES[t], "metric": "hold", "source_url": f"sheet:Doctor_Notes/{sorted(e)[0]}",` | yes |
| 1 (a) | why "hold" | 352-353 | `(REV2 1 (a)) "metric": "hold" - "hold" because the four rules are about the body of a long video and the rulebook's other three members are the packaging, the first seconds and Shorts.` | yes |
| 1 (a) | old text gone from step 5 | - | `"metric": "script"` hits only 381 (B8b-B25's broken form) and 501 (FOR B8 STEP 14, see NEW FINDING 1); `"source_url": ""` hits only 501 | yes |
| 1 (b) | WHERE gains | 292 | `` `whatifs/playbook.py:vet` and `whatifs/org/execute.py:_plan_arm` (REV2 1, point 5). `` | yes |
| 1 (b) | new point 5 | 356-358 | `5. THE RULEBOOK TAKES OUR OWN COUNTED EVIDENCE ONLY FOR A RULE TYPED IN CODE. vet(cands, existing=(), now=None, own=())` ... `or (rule in own and url.startswith("sheet:")))`. In _plan_arm the one PB.vet( call gains own=tuple(LRN.NOTE_RULES.values())` | yes |
| 1 (b) | point 5's end | 359-360 | `own is a closed list typed in this memo, and the research job's call of vet passes none. evidence_label gives such a row 'plausible', never 'official'.` | yes |
| 1 | TO VERIFY (l) ruled (DOUBT 2) | 315-316 | `(l) IS RULED (REVIEW_B8b_2 change 1, DOUBT 2): AT THE DOOR, FINE - strategy.file (619, 622) asks only a non-empty url and date,` | yes |
| 1 | TO VERIFY (o) | 322-324 | `TO VERIFY (o): Grep tests/ for PB.vet( and def vet( pins and for the source text of _plan_arm's call` ... `IF one does: "NEEDS RULING <test>" in TYPED, the test is not touched, step 5 WAITS.` | yes |
| 1 | TO VERIFY (p) | 325-328 | `TO VERIFY (p): strategy._follow (679-684) and _plan_arm's slot line` ... `"NEEDS RULING strategy._follow: a full rulebook drops a doctor rule for good" in TYPED - a typist adds no retry.` | yes |
| 1 | test 4 driven to the END | 363, 366 | `(4) test_a_doctor_rule_passes_the_rulebooks_own_gate_and_runs (REV2 1: driven to the END, the way tests/test_v12_strategy.py 770-790 drives its packager candidate;` ... `decide_trial -> the ticket executed in fake mode -> the row's state starts with "running since" and graduated(t, st) is True)` | yes |
| 1 | new test | 373-374 | `(8) test_a_models_rule_with_a_sheet_address_is_still_refused (REV2 1: PB.vet of a 40-character rule not in own, source_url "sheet:Doctor_Notes/x": rejected, "no source link"; the same call with own=(that rule,): accepted).` | yes |
| 1 | B8b-B25 | 380-381 | `B8b-B25 (NEW, REV2 1) "metric": "hold", "source_url": f"sheet:Doctor_Notes/ -> "metric": "script", "source_url": f"sheet:Doctor_Notes/ (test 4: "dropped", never "running since").` | yes |
| 1 | B8b-B26 | 382 | `B8b-B26 (NEW, REV2 1) (rule in own and url.startswith("sheet:")) -> (url.startswith("sheet:")) (test 8).` | yes |
| 1 | 3.N gains (o)'s pins | 524 | `(REV2 1, TO VERIFY (o)) for PB.vet(, def vet( and the source text of _plan_arm's PB.vet( call before step 5.` | yes |
| 1 | 3.W gains | 534 | `(REV2 1) The rulebook's source gate: opened only for a closed list of code-typed rules.` | yes |
| 2 | DEPENDS ON | 110-112 | `(council.policy_of, POLICY_PAGES; with part (b) reading a finding as V5's K5 and K6 do - f = str(e.get("finding") or "").strip(); if f.startswith("no quoted text"): continue; the sentence (f[7:] if f.startswith("quote: ") else f)[:400].strip() - a line of B6b's lane (REVIEW_B8b_2 change 2), never typed here;` | yes |
| 2 | test 6's new leg | 368-371 | `REV2 2's leg: the only policy_rule's only finding is 'no quoted text returned by the search tool': tab Candidates stays EMPTY; the finding "quote: " + Q: filed, and the row's sentence is Q. IF this leg is red on B6b's typed policy_of: 'NEEDS RULING council.policy_of part (b)' in TYPED - no guard is typed in learning` | yes |
| 3 | step 7's line | 443-444 | `return {"n": len(doctored(since)), "value": share(since), "base": share(before) - min(S("DOCTOR_NOTE_DROP", float), share(before) / 2)} - "the share must fall by the margin, or by half where it started under twice the margin" (REV2 3). 5 of 9 against 3 of 6 is still no fall (base 0.406).` | yes |
| 3 | old line gone | - | `"base": share(before)` hits only 443 (new) and 456 (B8b-B21's find) | yes |
| 3 | new test | 453-454 | `(REV2 3) test_a_small_share_can_still_hold (3 of 20 before: 1 of 20 since is held, 2 of 20 is not).` | yes |
| 3 | B8b-B21's FIND follows | 456-457 | `B8b-B21 (NEW; its FIND follows the new line, REV2 3) "base": share(before) - min(S("DOCTOR_NOTE_DROP", float), share(before) / 2)} -> "base": share(before)} (test_a_fall_inside_the_margin_is_not_held).` | yes |
| 3 | B8b-B27 | 458-459 | `B8b-B27 (NEW, REV2 3) min(S("DOCTOR_NOTE_DROP", float), share(before) / 2) -> S("DOCTOR_NOTE_DROP", float) (test_a_small_share_can_still_hold).` | yes |
| 3 | 3.P 5 replaced | 592 | `5. Whether 0.15 and the half are the right sizes; the pilot's first counts say.` | yes |
| 4 (i) | 3.P 4 replaced | 587-591 | `4. THE QUEUE: one trial at a time, TRIAL_GAP_DAYS apart, the OLDEST filed machine candidate first - and the queue is shared with B6b's Council trials and V5's Observatory patterns, so four doctor types are tried over four months AT THE EARLIEST.` ... `summary prints for each waiting type its place in the queue.` | yes |
| 4 (ii) | 3.P 7 new | 594-597 | `7. A rulebook trial is a coin flip a video (playbook.py coin): while a rule is on trial about half the scripts carry it` ... `a later row splits 'since' by the coin - not typed here.` | yes |
| 4 (iii) | BREAKS SHARE 27 | 119-120 | `BREAKS SHARE: 27 (B8b-B01 to B8b-B27; the first 15 keep their numbers, B06 and B12 are rewritten, B01 and B10 changed): section 1 holds 9 (B01-B06, B16, B17, B23), section 2 holds 18 (B07-B15, B18-B22, B24; B25, B26, B27 added by REV2).` | yes (*) |
(*) The review's text is `27 (B8b-B01 to B8b-B27)`; the memo keeps REVISION 1's note inside the same brackets. Every number the review
ordered is there and the count is true: section 1 = 6 + 2 + 1 = 9; section 2 = 9 (B07-B15) + 5 (B18-B22) + B24 + B25 + B26 + B27 = 18; 27 in all.
The review's DOUBTS 1-3 are carried word for word under 3.Q (608-619). Its "FOR R-B8's LANE AND THE COORDINATOR" lines are not memo
changes; line 4 of them stands at 104 ("T-B8b briefs name playbook.py and execute.py").

## THE GATE SHAPE (Grep counts)
Headings: `## Step 1 RESEARCH` 26, `## Step 2 CREATIVITY` 57, `## Step 3 DESIGN MEMO` 83 - once each, in order.
Step 1: 6 https addresses (lines 30-35) before Step 2 (>= 5).
Step 2: 7 lettered designs A-G (lines 61, 64, 66, 71, 73, 74, 80) (>= 3); ORIGINAL on C (66) and F (74).
DEPENDS ON (106) and BREAKS SHARE (119) present. Placeholder / "TODO" / "(the typist pins": 0 hits.

## NEW FINDINGS (not required changes; none makes B8b unbuildable)
1. "FOR B8 STEP 14" point 6 (492-506), the edit text this memo hands R-B8's lane, still files `"rule": same[0]["reason"]` (500),
   `"metric": "script"` and `"source_url": ""` (501) - the very text REVIEW_B8b_2 "FOR R-B8's LANE" 1 found DROPPED FOR GOOD by
   `playbook.vet`, with "until then point 6 is not typed". The memo carries no such hold beside it (487-514). B8b's own steps do not
   use it. COORDINATOR LINE: R-B8's brief must carry REVIEW_B8b_2 "FOR R-B8's LANE" 1, so point 6 as printed at 492-506 is not typed
   before B8's own ruling.
2. 3.Q doubt 2 (604-605) still reads "`value.source_url` is """ - the designer's doubt before the fold, ruled right below (615-618)
   and cured at 346. History, not an instruction.
3. 346-348: the f-string `f"the script doctor` / `named it on {len(e)} scripts ...` is wrapped inside the string literal; the typist
   joins it with one space. B8b-B25's find (380-381) is wrapped the same way and is one line in code. Cosmetic.

NOT CHECKED BY ME: the tree facts the design quotes (playbook.py, execute.py, strategy.py lines) - REVIEW_B8b_2 read them; this job
reads the design against its review only.
WRITTEN: Tue Dec  1 07:47:01 UTC 2026

## REVIEW_F305.md - F305, round 1 (word for word)

VERDICT: CHANGES REQUIRED
# REVIEW_F305 - design review of N\DESIGN_F305.md (job R-FEAT4, Fable 5.2 High, lane L3, 27 Nov 2026; not this lane's design)
Read: the design whole, DEFERRED_TRIAGE 307 (id 305), PACK_CHECKLISTS 5.4, N\DESIGN_B8.md 1349-1357 and 1387 by Grep (the judge's order
line, its "NONE" rule, its breaks B8-B080 and B8-B081). B8 is not in R (the design says so); nothing was run.
The written reason at the top is ACCEPTED: triage 305's core is B8 steps 15-16; a second judge would be two truths. Design C (the turned
look with a planted picture) is sound - every slot-led judge I tried falls: first-slot (the planted picture takes slot A), last-slot (the
other scene stands last), middle-slot (the planted picture is B). Two small changes, both in what happens AFTER a lost look.

## THE CHANGES (the memo must ...)
1. "NONE" IN THE TURNED LOOK IS THE STILL, AS IN B8. B8's judge returns `None` for "NONE" and its own test is `test_none_means_the_still`
   (DESIGN_B8 1357, 1387). In the turned look the judge sees the free scene, the planted picture AND the scene that would stand; "NONE"
   says none of them shows the sentence - yet step 6 then shows that very scene. This is DESIGN QUESTION 1, answered: B8's fall-back rule
   is enough when the judge was VOID (it picked the planted picture: its word counts for nothing, the scene stands on `scenes.verify` as
   at HEAD) and when it picked the other scene; it is NOT enough when it said "NONE".
   - THE TYPED SHAPE, `turned`: after the line `if not looked: return False, "the turned look could not look", {...}` add
         if k2 is None: return False, "the turned look found no picture that shows the sentence", {"asked": True, "canary": False, "none": True}
   - step 6, the drop line: replace
         if not kept: laid = [c for c in laid if c is not laid[k]]; k = (0 if laid else None); jwhy = twhy
     WITH
         if not kept: laid = [c for c in laid if c is not laid[k] and c[1] != "free"]; k = (None if trec.get("none") or not laid else 0); jwhy = twhy
     (B8-B081's text `laid = [c for c in laid if c[1] != "free"]` is still not a part of this line: after `if ` comes `c is not`.)
   - T6's third test is split: `test_a_pick_of_the_other_scene_loses_the_free_scene` and `test_none_in_the_turned_look_is_the_still`
     (a whole `_one`: `by` is "" - the still - although a template scene was laid out). T7 keeps the planted-picture road.
   - F305-B07 becomes: `k = (None if trec.get("none") or not laid else 0)` -> `k = (0 if laid else None)` (red: `test_none_in_the_turned_look_is_the_still`).
     New F305-B13: `and c[1] != "free"]; k = (None` -> `]; k = (None` (red: change 2's test). BREAKS SHARE 12 -> 13.
2. A LOST LOOK DROPS EVERY FREE CANDIDATE (the second half of the line above). With `c is not laid[k]` alone, a second free candidate of
   the same moment would move to index 0 and reach the plan unpicked; step 7's check would then FAIL the video - a hold where the repo's
   rule is the still. One test: `test_a_lost_look_leaves_no_other_free_scene` (two free candidates and a template scene, the stand-in
   picks the planted picture: `by` is "writer"; with no template scene: `by` is ""). If B8's typed `free_arm` can never give a moment two
   free candidates, the typist says so in TYPED and the test stays (it then guards the day that changes).

## THE DESIGN QUESTIONS, RULED
1. Change 1. 2. NO extras gate: the second look is part of B8's judge and follows R1-117 (a line, the cap `DRAWN_TURN_MAX`, no gate) -
   one rule for one judge; the line `drawn_turn` and T12 carry the money. 3. Accepted: the easy planted picture now, design E next if the
   pilot shows wrong free scenes and no voids. It is a pilot line (question 10).

## 5.4, yes / no with one line
 1. yes - a viewer never sees a hand-drawn scene the judge picked by its place; D6 gets two counts.
 2. yes - BREAKOUT_REDESIGN 932 (the judge for the free-written scene) is B8's; nothing of the owner's is contradicted.
 3. yes - `kept` is one comparison; `plan_report` fails a free scene without `turn.kept`; `_put_back` repairs a plan from before the switch.
 4. no - the judge is B8's strong blind chain (`board_g`), it decides FIT of one scene, a loss is the template scene or the still, never a
    hold; no cheap model, no taste, no video gated by an opinion.
 5. not a measure with a limit - a pick; the planted picture IS the known-bad pair, on every look.
 6. yes - one line `drawn_turn`, count `DRAWN_TURN_MAX` x `DRAWN_JUDGE_EST_INR` (Rs 20 ceiling a drawn video), gone with any of three switches (T12).
 7. yes - `judge` gains two keywords and one line; `_lays`, `_anchors`, `_nums`, `_eq`, `_walk`, the kit's gold scenes reused.
 8. Named: B8's two test files are not edited (step 10 (a), `OLD_TURN` the only remedy); pins on `"scene_judge"` and on the PASS text are
    TO VERIFY (c) and (e) - right place, since B8 is not merged.
 9. Worst: a free scene that fits its sentence but is ugly, picked twice by a judge with no taste. No check holds it; the design says so.
10. Written: agreement of the judge with HIS eye; how often "no planted picture fits this line" starves the free arm (it is on the record
    but in no count - the code review asks for it in the PASS text if cheap).

## THE FORM
Step 1: 7 dated https addresses (>= 5), source 1's limit said honestly. Step 2: designs A-E, C marked ORIGINAL. DEPENDS ON: present (B8
steps 15-16 with R1-101, 102, 104, 117, 118, merged). BREAKS SHARE: present (12; 13 after change 1).
Attacked hardest: (a) the slot logic of `turned` against first-, last- and middle-slot judges - holds; (b) the offline road (fake judge
"A", fake turn "B") - walks the kept road as T15 says; (c) what stands after a lost look - changes 1 and 2.

## REVIEW_F305_2.md - F305, round 2 (word for word)

VERDICT: APPROVED
RE-CHECK of N\DESIGN_F305.md against N\REVIEW_F305.md
Job RC-U2 (re-reviewer, Opus 5.5 Extra high; not this memo's designer or its reviewer), the R-FOLD-U1 job of the U1 precedent.
The fold of record: FOLD-FEAT4-B10r3 (SUNDAY_LOG 22:51 UTC 27 Nov); the memo's own fold list is at DESIGN_F305.md 82-84.
READ: REVIEW_F305.md whole. DESIGN_F305.md by Grep and these line ranges only: 76-91, 196-237.
Nothing was run (no python, pytest or ffmpeg); no file was changed except this one and N\RC_U2_SUMMARY.md.
RESULT: both required changes are FOLDED word for word; the gate shape holds.

## CHANGE -> FILE:LINE QUOTE
| change | part | DESIGN_F305.md line | quote (1-2 lines) | folded |
|---|---|---|---|---|
| 1 | `turned`: after the `if not looked` line | 134-135 | `if not looked: return False, "the turned look could not look", {"asked": True, "canary": False}` / `if k2 is None: return False, "the turned look found no picture that shows the sentence", {"asked": True, "canary": False, "none": True}` | yes |
| 1+2 | step 6, the drop line | 215 | `if not kept: laid = [c for c in laid if c is not laid[k] and c[1] != "free"]; k = (None if trec.get("none") or not laid else 0); jwhy = twhy` | yes |
| 1 | old drop line gone | - | `k = (0 if laid else None)` hits only F305-B07's broken form (235, 337) | yes |
| 1 | the B8-B081 note | 220-221 | `(B8-B081's text laid = [c for c in laid if c[1] != "free"] is still not a part of this line: after if comes c is not.)` | yes |
| 1 | T6's third test split | 198-200 | `(REV1 1: the third test is split) test_a_pick_of_the_other_scene_loses_the_free_scene (kept False, "canary": False) and test_none_in_the_turned_look_is_the_still (a whole _one: by is "" - the still - although a template scene was laid out). T7 keeps the planted-picture road.` | yes |
| 1 | F305-B07 | 235-236; table 337 | `BREAKS F305-B07: k = (None if trec.get("none") or not laid else 0) -> k = (0 if laid else None) (red: test_none_in_the_turned_look_is_the_still).` | yes |
| 1 | F305-B13 | 237; table 343 | `F305-B13: and c[1] != "free"]; k = (None -> ]; k = (None (red: test_a_lost_look_leaves_no_other_free_scene).` | yes |
| 1 | BREAKS SHARE 12 -> 13 | 91; 329 | `BREAKS SHARE: 13 (F305-B01 to F305-B13, REV1 1; ...` / `THE BREAKS (BREAKS SHARE: 13):` | yes |
| 2 | the test | 232-234 | `test_a_lost_look_leaves_no_other_free_scene (REV1 2: two free candidates and a template scene, the stand-in picks the planted picture: by is "writer"; with no template scene: by is ""). If B8's typed free_arm can never give a moment two free candidates, the typist says so in TYPED and the test stays (it then guards the day that changes).` | yes |

Checked as well: F305-B13's find `and c[1] != "free"]; k = (None` stands once (215); line 128's `and c[1] != "free"][:1]` does not
match it, so the break is unambiguous. T6 now names four tests (196-200), as its line says.

## THE GATE SHAPE (Grep counts)
Headings: `## Step 1 RESEARCH` 19, `## Step 2 CREATIVITY` 53, `## Step 3 DESIGN MEMO` 80 - once each, in order.
Step 1: 10 https addresses before Step 2 - 7 dated (21, 26, 29, 34, 37, 39, 41) and 3 undated practice pages (43-44) (>= 5).
Step 2: 5 lettered designs A-E (56, 59, 62, 70, 72) (>= 3); ORIGINAL on C (62).
DEPENDS ON (86) and BREAKS SHARE (91) present. Placeholder / "TODO" / "(the typist pins": 0 hits.

## NEW FINDINGS
None.

NOT CHECKED BY ME: B8's quoted lines (DESIGN_B8.md; B8 is not in R) - REVIEW_F305 read them; the typist re-reads them after B8's merge
as the memo's DEPENDS ON (86-90) orders.
WRITTEN: Tue Dec  1 07:47:01 UTC 2026

## REVIEW_F309.md - F309, round 1 (word for word)

VERDICT: CHANGES REQUIRED
# REVIEW_F309 - design review of N\DESIGN_F309.md (job R-F309-MISS3, Fable 5.2 High, lane L1; 26 Nov 2026 22:39 UTC by `date -u`)
Reviewer did not write the memo. Nothing was run (no python, pytest or ffmpeg), so nothing is queued under HOLD. Read: the memo whole,
N\RESEARCH_F309.md, DEFERRED_TRIAGE line 311 ("309 | J-M | LAUNCH_PACK:359 built when there is data; no design"), PACK_CHECKLISTS 5.4,
N\PATCH_B8.patch 852-857, 874-912, 952 (B8's learning.py as cut), whatifs/room2.py 33-57, whatifs/governor.py 149, tests/paid_calls.py heads.
FORM: Step 1 holds 7 https addresses (5 dated) - yes. Step 2 holds 5 lettered designs and the word ORIGINAL (D) - yes. DEPENDS ON and
BREAKS SHARE (12 = 5 + 7, counted) - yes. Arithmetic of 1.3 recomputed by hand: 9/256, 79/4096, 299/4096, 21,700/1,048,576, 60,460/1,048,576
(0.058), 0.207 + 0.102 + 0.023 = 0.33 - all right; `coin_line` gives 0.75, 0.75, 0.7 as the memo says, and `hear` (PATCH_B8 908) calls
a value equal to the base "failed", so 9 of 12 fails and 10 of 12 holds.

## THE CHANGES (the memo must change each; exact text given)
1. `ctr` IS NOT A KEY OF B8's `METRICS` (a hard fault). PATCH_B8 853-855 holds: engaged_views, public_views, avg_view_pct, ret30, stayed,
   subs, watch_hours, agree, score. 3.D's last line ("Every `metric` is a key of B8's `learning.METRICS`") is wrong for the title row:
   as written `issues` says "its outside judge names no number of the table" for the SEED's own title card, the script-gate check
   `card_fields` FAILS on the first title contest, and `RUBRIC.format(... LRN.METRICS[row["metric"]])` raises KeyError.
   CHANGE (a) step 1 WHERE gains: "at the module's end (section 1): `LRN.METRICS.setdefault("ctr", "click-through rate on real
   impressions")` - its users are `issues` and the seed's title row; `setdefault`, so a row of that name typed by B8 later wins."
   (b) 3.D's last line becomes: "Every `metric` but `ctr` is a key of B8's `learning.METRICS` (PATCH_B8 853-855); `ctr` is added by
   this module. The typist does not reword a field; a reviewer may."
   (c) step 1 TESTS gain `test_every_seed_metric_is_a_number_of_the_table` (each SEED row's `metric` in `LRN.METRICS` after import).
   (d) 3.N's fourth pin gains: "a test that holds `METRICS` as an exact set is named in TYPED before the `setdefault` line is typed".
2. THE NEWEST HEARD CASE DECIDES THE MARK. As written a card whose case held on day 0 and whose NEXT case failed on day 91 stays
   CALIBRATED to day 120: `fresh` never looks at a newer "failed". That is the opposite of "the rule must err toward leaving the mark
   on" (1.2). Step 2 point 1, replace the two lines `held = [...]` and `fresh = [...]` and "with one, the newest -> CALIBRATED" by:
   `heard = sorted((r for r in st.rows("Docket") if str(r.get("ref", "")).startswith(f"calib:{card}:") and r.get("verdict") in ("held",
   "failed")), key=lambda r: str(r.get("heard") or ""))`; `last = heard[-1] if heard else None`;
   `if last and last["verdict"] == "held" and (now - parse_iso(last["heard"])).days <= S("CARD_CALIB_VALID_DAYS", int):` ->
   ("CALIBRATED", f"heard {date}: {last['why']}"). An "unanswered" case (too few pairs) says nothing and revokes nothing.
   The PROXY reasons, first true: "no aired text on record" / `last` failed -> its own `why` / `last` held but old -> "its last
   calibration is older than N days" / "judged only by the blind jury; no case heard yet".
   TESTS gain `test_a_failed_case_after_a_held_one_is_proxy_again`. F309-B04 becomes `last["verdict"] == "held" and` -> `last["verdict"]
   and` (same test; the new test fails with it too). F309-B05 keeps its text (the `<= S("CARD_CALIB_VALID_DAYS", int)` of the new line).
3. THE DAY'S CAP IS COUNTED FROM THE TAB, AND IS DECREMENTED. Step 3 point 5 never lowers `left`, and a second pass of `learning.daily`
   on one day (B8's "late daily pass" in the production job) would start again at 2. Replace `left = S("CARD_CALIB_DAY", int)` by
   `left = S("CARD_CALIB_DAY", int) - sum(1 for r in st.rows("Replays") if str(r.get("ts") or "")[:10] == iso(now)[:10])` and add after
   the row is written: `left -= 1` (a failed jury's row counts, as the memo says). Safe whether the pass runs once or twice a day.
   Same point, step 4 point 4: the `LRN.file(...)` call ends `..., now + dt.timedelta(days=S("CARD_CALIB_DAYS", int)), st=st, now=now)`
   (PATCH_B8 874: `file(kind, ref, claim, metric, direction, reading, min_n, due, st=None, now=None)`; without them a test's clock and
   store are not the pass's).
4. "BOTH ORDERS" MUST BE TRUE OF EVERY JUDGE. room2.py 39-44: `for role, name in judges: for o in range(orders):` and a failed reading
   is `continue` - so a judge whose ONE order failed votes once, with its position bias uncancelled, and `info.get("failed")` is set
   only when ALL readings failed (55). With two texts every reading adds exactly one point (47). Step 3 point 5, the `pick` line becomes:
   `pick = "" if info.get("failed") or len(sc) != 2 or sum(sc) != 2 * len(R2.JURY) or sc[0] == sc[1] else ("a" if sc[0] > sc[1] else "b")`.
   TESTS gain `test_a_judge_that_failed_one_order_makes_no_pick` (a fake judge raising in its second order: `pick` "" and `agree` "").
   No new break (F309-B09 already guards `orders=2`).
5. NO CARD MAY REACH THE HARD GATE WITHOUT A SEED ROW - PROVEN BY A TEST, NOT FOUND IN PRODUCTION. N\DESIGN_MISS3.md (same review row)
   adds the cards "first30" and "pacing" to tab `Contests`; with F309 merged, their first contest would fail `card_fields` and stop
   scripts. (a) 3.D gains two rows (a row is data; unused until the card contests):
   | first30 | long | audience | ret30 | A documentary editor spends the first half minute paying the opening line's promise with one concrete stake, and holds back every explanation that can wait. | Our aired first half minutes as timed lines beside each video's kept-at-30-seconds number and its retention curve over those lines. | One challenger passage of the writer's length, passed by the script's own gates, then ranked blind against the writer's passage. | Kept at 30 seconds on the videos that aired the passage, read from Analytics after the processed days. |
   | pacing | long | audience | avg_view_pct | A story editor orders the beats so that each one opens a question the next one pays, and places the turn before attention sags. | The timed outlines of our aired videos beside each video's retention curve, dip by dip. | One challenger map in the outline's own shape, passed by the outline's validator, ranked blind before the script is written. | Share watched on the videos written from the map, read from Analytics after the processed days. |
   "five" becomes "seven" in step 1 point 2 and in the first test's name. Neither card gets a row in `TEXT_OF` (a passage and an
   outline are not one short text): both say "no aired text on record".
   (b) step 1 TESTS gain `test_every_card_that_can_contest_has_a_seed_row`: `for c in getattr(LRN, "WRITER_OF", {}): assert family(c) in
   {r["card"] for r in SEED}` - with B8b absent it passes on nothing, with it present a card typed later without its four fields is
   red in the suite, never at the gate.
   (c) WHO OWNS WHAT gains: "Tab `Cards` is this memo's. DESIGN_MISS3 14b's card-text store is tab `Card_Text` (REVIEW_MISS3 change 1);
   no other writer appends to `Cards`."
6. THE PAID REPLAY NEEDS ITS PLACE IN THE COST MODEL (5.4 question 6). TO VERIFY (e) gains a second sentence with both outcomes:
   "IF `costguard` holds a month line when section 2 is typed (Grep `GOLD_PAIR_EST_INR` and `"optimizer"` in whatifs/costguard.py -
   V4c step 3's or MISS3 14b's): the replay is one more month line "card_replay" = `len(TEXT_OF)` x `CARD_CALIB_PAIRS` x
   `CARD_CALIB_EST_INR` x 30 / `CARD_CALIB_DAYS` (3 x 20 x 3 x 30 / 90 = Rs 60) in that same form, with
   `test_the_replay_is_a_line_of_the_month`. IF no month line is in the tree: nothing is typed for it, and TYPED carries 'OPEN:
   card_replay has no line of the cost model - Rs 60 a month at the cap, each call behind governor.extras_allowed' for the code reader."
   (HEAD's costguard.lines at 51 is a per-video function; I found no month line at HEAD.)
7. TO VERIFY (f) HAS THREE OUTCOMES, NOT TWO. Read by me: `KINDS` holds "question" (PATCH_B8 852); the mover is called as
   `MOVERS[row["kind"]](row, st, now)` (952); the cut patch holds only `MOVERS["arm"]` (step 6 is not in it). Replace (f)'s last two
   sentences by: "IF it returns having changed nothing for a ref that starts `calib:`: as written. IF it raises (or no
   `MOVERS["question"]` exists - a KeyError): B8 keeps the verdict and parks the move with one problem memo (PATCH_B8 242, 256), `mark`
   still reads the verdict; as written, and the finding goes to R-B8 in one line. IF it CHANGES anything on such a ref (a cell, a
   candidate, a hypothesis row): step 4 is NOT typed, TYPED says 'NEEDS RULING MOVERS[question]: calib refs', and section 1 stands
   alone (every card PROXY)."
8. ONE OPEN ISSUE FOR THE PILOT IS WRITTEN DOWN (5.4 question 10). 3.H gains point 7: "ONLY REALITY ANSWERS: twelve counted pairs need
   at least 24 public videos of the card's kind inside a case's `CARD_CALIB_DAYS` plus B8's one extension. At fewer long videos than
   that, `hook` and `title` end 'unanswered' and stay PROXY; the weekly line says so with the count. Open issue for the pilot: the
   real number of counted pairs a case, a card."

## ANSWERS TO 3.Q
Q1. HARD, as designed - on condition of changes 1 and 5 (the seed must pass its own gate; a new card is caught by a test). The house
    form is a check that can fail (`learning_due` is one), and the fault is one row to correct.
Q2. Agreed. No prompt is touched in this step; B8b's TO VERIFY (d) is unanswered and an item typed through it would be typed blind.
Q3. TRUE, agreed: capped a day and a case, behind `governor.extras_allowed` (governor.py 149 `extras_allowed(est_inr, kind="extra")`),
    one switch; change 6 gives it its place in the cost model.
Q4. Acceptable, when TYPED names each card without a reader and which of (c) / (d) is missing; the tests plant their rows either way.
Q5. Keep alpha 0.05, `CARD_CALIB_MIN_N` 12, cap 20. A case is heard once on its day (`hear` returns at once for a case with a
    verdict, PATCH_B8 900), so there is no peeking, and the line is exact for whatever n it holds. Do NOT raise `min_n` to 20: ties
    and failed juries count in the cap of 20 but not in n, so one tie would make every case "unanswered".
Q6. Answered in change 7.
Q7. Wording accepted as written, every field is over six words; the one fault is the title row's metric (change 1). Two rows added (change 5).

## 5.4, THE TEN QUESTIONS
1. yes - the owner reads one honest line a card; nothing only makes the machine bigger (the replay is what lets PROXY fall).
2. yes - 02 item 128 ("Each craft card carries the four fields ... marked PROXY until the audience calibrates it") is built in both
   halves; item 113's "judges about 73% right" is used in 1.3; nothing is asked of him.
3. yes after changes 1-4 - each rule is a count code computes and a check or test that can fail.
4. no - `card_fields` judges data, not taste; the jury's replay gates no video.
5. not applicable - no measure of a finished file is added; the replay reads aired texts and Analytics, never a plan.
6. NO as written - a new paid call with no line of the cost model (change 6); the amount (Rs 60 a month at the cap) fits.
7. yes - B8's docket, `hear`, HEAD's `room2.jury` and `governor.extras_allowed` are called as they stand; nothing is rebuilt.
8. yes - 3.N names the ratchet (test_v12_b0b 233-259), the matrix wiring and B8's daily-pass tests; change 1 (d) adds one.
9. No video text is made here. The worst case is a mark lifted wrongly (a coin: about 2 cases in 100, expiring; changes 2 and 4
   close the two ways it could stay or slip in). No check need hold a video for it.
10. yes after change 8.
ATTACKED HARDEST: (1) the seed against B8's real tables (found change 1); (2) the mark's life over several cases (change 2);
(3) what a second card-making design in the same row does to the hard gate and the tab name (change 5).

## REVIEW_F309_2.md - F309, round 2 (word for word)

VERDICT: APPROVED
# REVIEW_F309_2 - round 2 of the design review of N\DESIGN_F309.md (job R-RND2, Fable 5.2 High, lane L1; 26 Nov 2026 22:56 UTC by `date -u`)
Reviewer did not write the memo or its revision. Nothing was run (no python, pytest or ffmpeg), nothing is queued under HOLD. Read: my
notes, N\REVIEW_F309.md whole, the memo's REVISION 1 list (129-141) and only the places it points to (120-127, 143-155, 165-171,
196-270, 276-410, 416-433, 446-459, 490-494), whatifs/room2.py 30-58 again for the both-orders sum.

## EACH CHANGE OF ROUND 1, APPLIED?
1. yes - `LRN.METRICS.setdefault("ctr", ...)` at step 1 WHERE (169-171); 3.D's last line (265-266); the test (203); 3.N's fourth pin (457-459).
2. yes - step 2 point 1 holds the review's `heard` / `last` lines word for word (225-233), the four PROXY reasons in order, the
   test (246-247), F309-B04 and B05 re-worded (248-250). The added sentence on the string sort key (230-231) is right and safe.
3. yes - the day's cap is counted from tab `Replays` (309-311) and `left -= 1` follows the row (318); `st=st, now=now` (396-399).
4. yes - the `pick` line (316-317) is the review's; the reason is said at 319-322; the test at 339-340.
5. yes - seven rows, both new rows word for word (263-264); "seven" at step 1 point 2 and in the test's name; the `WRITER_OF` test
   (204-206); WHO OWNS WHAT (154-155).
6. yes - both outcomes word for word at TO VERIFY (e) (286-294) and the COST's last line (366-367).
7. yes - three outcomes (375-383). The reviser's added sentence (in the third outcome step 3 is not typed either; BREAKS SHARE is
   then section 1's 6) is RIGHT: a replay has no case to count in, and tab `Replays` with nine cells would stand ahead of its user.
8. yes - 3.H point 7 (492-494), word for word.

## THE REVISER'S THREE NEW BREAKS AND ITS NEW TEST
B13 CONFIRMED. `setdefault("ctr", ...)` -> `setdefault("ctr_off", ...)`: the title row's `metric` is then no key of `LRN.METRICS`,
   so `test_every_seed_metric_is_a_number_of_the_table` is red (and the seven-rows test). The rule "IF B8's table holds `ctr` at the
   merge, the line and this break both leave, BREAKS SHARE 14" is right: with `ctr` in B8's table the mutant changes nothing and the
   break could never turn its test red; the test itself stays and guards the row.
B14 CONFIRMED. room2.py 46-47: with two texts every reading adds exactly one point (`n - 1 - place`), and line 30 fills a skipped
   letter, so a complete jury sums to `2 * len(R2.JURY)`. The mutant `or sc[0] == sc[1]` alone lets a jury with one reading missing
   pick (5 points of 6, split 5-0): `test_a_judge_that_failed_one_order_makes_no_pick` is red. One line, one test, not a double of B09.
B15 CONFIRMED. `- sum(...)` -> `- 0`: the second pass of one day starts at `CARD_CALIB_DAY` again and buys two more;
   `test_a_second_pass_on_one_day_buys_nothing_over_the_days_cap` is red. THE NEW TEST IS CONFIRMED as the right guard of change 3.
COUNT: section 1 holds B01, B02, B03, B13, B04, B05 = 6; section 2 holds B06-B12, B14, B15 = 9; 15, and 3.B lists 15 rows. Right.

## TWO NOTES FOR THE TYPIST (not conditions of the approval; exact text a fold may add, nothing else of the memo moves)
N1. Step 3 point 5, after "ONE row: the two ids, the two numbers, `pick`, and `agree`", add: "the row's `ts` is `iso(now)` - the
    pass's clock, never `iso()`: the day's count compares `ts[:10]` with `iso(now)[:10]`, and step 4's test compares `ts` with the
    case's `filed`."
N2. Step 3 TESTS, in the bracket of `test_a_second_pass_on_one_day_buys_nothing_over_the_days_cap`, add: "the test plants at least
    2 x `CARD_CALIB_DAY` unused pairs and a governor that allows, else the mutant F309-B15 stays green for want of pairs."

## 5.4, WHAT ROUND 1 LEFT OPEN
Question 3 (enforceable): yes now - changes 1-4 are in the code lines and each has its test. Question 6 (money): yes now - the
month line "card_replay" or the OPEN line in TYPED, both outcomes written. Question 10: yes now - 3.H point 7. The other seven
answers of N\REVIEW_F309.md stand unchanged.
ATTACKED HARDEST THIS ROUND: (1) the both-orders sum against room2.py's real scoring (right for any `judges=` list of length
`len(R2.JURY)`; the memo says the count follows another list); (2) whether B13 can ever be a dead break (only if B8 holds `ctr`,
and the memo removes it then); (3) the section counts after the third outcome of TO VERIFY (f) (6, as the memo says).
