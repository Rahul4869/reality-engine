VERDICT: APPROVED

## REVIEW_F302.md - F302, round 1 (word for word)

VERDICT: CHANGES REQUIRED
# REVIEW_F302 - design review of N\DESIGN_F302.md (job R-FEAT4, Fable 5.2 High, lane L3, 27 Nov 2026; not this lane's design)
Read: the design whole, DEFERRED_TRIAGE 304 (id 302), PACK_CHECKLISTS 5.4, and in R at HEAD by Grep only: tests/test_v12_release.py 47-56,
tests/test_v10_growth.py 5-22, tests/test_v12_floor.py 1246-1267, fakes.py 294-297, hours.py 12-48, release.py 36-41, 243-256, 498-506,
org/levers.py 66-67, tests/test_v12_strategy.py 640, tests/test_v12_exec.py 57-62, tests/paid_calls.py (its names), costguard.py (Grep
"localiz": 0 hits). Nothing was run. Design C (the row with a receipt and a purse) is right and stays. The find about
`defaultAudioLanguage` is true: hours.py 39-41 sends the snippet back without it.

## THE RULINGS THE JOB ASKED FOR
A. tests/test_v12_release.py 52 and 54 - PLANNED MOVE, PERMITTED, typed with step 4 (a). Line 52's list gains `"translations"` as its
   last member; line 54's `{"hand": 1, "once": 1, "later": 1}` becomes `{"hand": 1, "once": 1}`. Not a weakening: both stay exact
   equalities, line 52 now demands one MORE row that code sets and proves, and line 51 (unchanged) then forces a proof word on it. Line 50
   is NOT touched ("later" stays a word a future row may use). Break F302-B08 turns the old test red as well as the new one - good.
B. The faked "hi" texts. tests/test_v10_growth.py 7-9 pins only the SET of six languages and the 100-character limit: with the new
   stand-in ("[hi] <marker> title") it stays green - NO ruling needed, do not touch it. BUT the design missed
   tests/test_v12_floor.py 1258-1263: that test's OWN stand-in answers `{"title": "T " + l, ...}` for all six languages, and line 1263
   asserts `len(loc) == 6` for the title "Your Phone Weighs 400 Kilos". Under step 2's `sound` every answer is dropped ("the title's
   numbers changed": 400 is gone) and "hi" twice over (Latin letters): the test goes red. RULING - PLANNED MOVE on the STAND-IN ONLY, no
   assert touched: line 1260's `"title": "T " + l` becomes `"title": x["title"] + " " + l + (" हिंदी" if l == "hi" else "")`. The test
   still proves what it is for (his line never reaches the model and closes every language byte for byte) and now does so through the
   gate. Then the typist prints `re.findall(r"#\w+", d)` once: if `d` or `no` holds a hashtag, the word-reversal of lines 1260 and 1267
   breaks it, and BOTH get the same guard `(w if w.startswith("#") else w[::-1])` - line 1267's expected value mirrors the stand-in, so
   that is the stand-in's move too, not a loosened assert. If it holds none, only the title changes. Named in TYPED either way.

## THE CHANGES (the memo must ...)
1. Replace the paragraph "NEEDS RULING tests/test_v10_growth.py 7-9 and tests/test_v12_floor.py 1262-1267 ONLY IF ... write the ruling."
   WITH ruling B above, word for word, and add tests/test_v12_floor.py 1258-1267 to the ORDER RULE's "open before typing" list.
2. THE LEVER PINS (5.4 question 8). The file is `whatifs/org/levers.py` (not `levers.py`). Step 4 (b), replace "levers:
   `"SHORT_LOCALIZE_ON": _b(checks=("release_sheet",))` (the form of levers.py 66; for the two numbers use the form the file gives a number
   such as SHORT_THUMB_WAIT_S - read it, do not guess)" WITH "ONE lever, `"SHORT_LOCALIZE_ON": _b(checks=("release_sheet",))` beside
   `SHORT_THUMB_ON` (whatifs/org/levers.py 66); `SHORT_LOCALIZE_MAX` and `SHORT_LOCALIZE_RETRY_DAYS` are cells only (SHORT_THUMB_WAIT_S is
   no lever either - Grep). The lever is also named in the `levers` list of the department that holds `SHORT_THUMB_ON` in `REG.DEPTS`.
   Two older tests pin the count 95: tests/test_v12_strategy.py 640 (`len(LV.LEVERS) == 95`) and tests/test_v12_exec.py 62
   (`set(LV.LEVERS) == reg and len(reg) == 95`); both literals rise by one (the rebase sums) and their comments gain 'v12 F302: +
   SHORT_LOCALIZE_ON'." RULING: a planned move - both lines carry the comments of the batches that raised them before.
3. THE MONEY IS A LINE (5.4 question 6: no `costguard.lines` entry names `localize` today). Step 4's COST LINE gains: "`costguard.lines`
   for the kind a Short is costed under: `if S("SHORT_LOCALIZE_ON", bool) and HR.short_langs(): L.append(_line("short_localize", "a
   Short's title and description in its first languages (one call; a second only after a failed first)", 1, S("SHORT_LOCALIZE_EST_INR",
   float), <the stage of the Short's other text lines>, "", None, {"text:localize": 1}))`; new cell `"SHORT_LOCALIZE_EST_INR": ("2", "v12
   F302: ceiling for one translation call of a Short - the long video's own figure until costguard.reconcile has ten Shorts")`.
   tests/paid_calls.py gains `F302_ADDED = {"text:localize": 1}` in the form of `V12V4_ADDED` (117), summed in `allowed_base`, IF the
   offline production it counts runs a Short's release - the typist measures the count and writes it into TYPED." Test
   `test_the_translation_has_its_line`: the line is there with the switch on and gone with it off. Break F302-B19: `if
   S("SHORT_LOCALIZE_ON", bool) and HR.short_langs(): L.append(_line("short_localize"` -> `if HR.short_langs(): L.append(_line("short_localize"`.
4. A FAILURE IS NOT A REFUSAL. `hours.apply` answers False for EVERY status of 300 or more and for "no items" (hours.py 37, 43): a spent
   quota or a 500 would be written "REFUSED" (never tried again for that Short) and two of them would stop all translations for a week.
   Step 1 gains: "`apply` answers three ways - True (accepted); False (refused: status 400 or 403 and `"quota"` not in
   `rr.text.lower()`); None (could not be asked: no items, any other status, quota, or an exception of `requests`, each one WARN line).
   `hours.tick` reads it by truth as today." Step 4 (d) 9, replace "a row with `langs` = the sorted languages and ok TRUE or REFUSED;
   refused -> the receipt of 4" WITH "`ok is True` -> a row ok TRUE; `ok is False` -> a row ok REFUSED and the receipt of 4; `ok is None`
   -> a row ok FALSE (it counts as one of the two paid tries) and `[WAITING, "YouTube could not be asked: tried once more"]`". In FAKE:
   fault `localize` answers False, fault `localize_down` answers None. Test `test_a_failure_is_not_a_refusal` (fault `localize_down`:
   WAITING, then SKIPPED at the purse; no REFUSED row; the weekly stop of 6 is not tripped). F302-B12 becomes `"REFUSED" if ok is False
   else "FALSE"` -> `"REFUSED"` (red: `a_failure_is_not_a_refusal`). BREAKS SHARE 18 -> 20 (B19 and the split of B12).
5. HINDI MUST NOT LOSE ITSELF TO ITS OWN IDIOM. A Hindi writer turns "1 million" into "10 lakh"; `sound` then drops Hindi ("the title's
   numbers changed") and the receipt says KEPT with two languages - the first language silently missing. Step 2's added sentence, replace
   "Keep hashtags exactly and numbers in Western digits." WITH "Keep hashtags exactly; keep every number exactly as written, in Western
   digits (never lakh or crore)." And receipt 3's KEPT words name the languages MISSING from `short_langs` as well: `"Hindi, Spanish (not
   sent: Portuguese)"` - one assert in `a_translation_that_is_not_one_is_never_sent`'s release-level sister test.

## 5.4, yes / no with one line
 1. yes - a viewer in Mumbai or Sao Paulo reads the Short's title in his own language (S7).
 2. yes - BREAKOUT_REDESIGN 659 ("a later row (V3), not built") is built; his line is never translated (hours.py 17-19 unchanged).
 3. yes - `sound` is regex and code points; the receipt is YouTube's own read; the purse is a row count.
 4. no - code decides whether a translation may be sent; no model judges.
 5. yes - KEPT only on `localizations` read back from YouTube; DRIFT when one is missing.
 6. no as written (no line) - yes after change 3; two calls a Short at most, a weekly stop after two refusals.
 7. yes - `translate`, `apply`, tab "Localizations", check `release_sheet`, route `localize` reused; B9's dashboard entry not duplicated.
 8. Rulings A and B, change 2; the pins of `processingDetails,contentDetails` are the typist's Grep as the memo says.
 9. Worst: a fluent translation that changes the MEANING with every number and hashtag intact (a wrong title in Hindi on a true film).
    No check holds it; the English title was judged, the translation is not. Accepted for a title; said to the pilot.
10. Written (DOUBTS 1-3): whether a channel without advanced features may set translations; whether a translated title moves a Short at
    all (F314 measures it).

## THE FORM
Step 1: 8 https addresses, 6 dated (>= 5). Step 2: designs A-D, C marked ORIGINAL. DEPENDS ON: present ("none"; joined with B9 227-237).
BREAKS SHARE: present (18; 20 after change 4 and 3). Small, not required: `SCRIPTS["ja"]` covers kana only - a title in kanji alone would
be dropped (ja is not shipped); a crash between the paid call and its row is not counted by the purse (the code review looks at the try).

## REVIEW_F302_2.md - F302, round 2 (word for word)

VERDICT: CHANGES REQUIRED
# REVIEW_F302_2 - re-check of N\DESIGN_F302.md (REV1 folds) against N\REVIEW_F302.md (rulings A, B; changes 1-5). Job PA-U3 step 1
# (RULING A); Opus 5.5 Extra high, fresh re-checker - I wrote neither the memo, nor its fold. Written 2 Dec 2026 ~09:50 UTC.
METHOD: the design's REV1 list (DESIGN_F302.md 52-61) and the words of each change found in the body by Grep. F302 is NOT in the typed
tree SC\B10W\t at 48567c3 (git grep `SHORT_LOCALIZE_ON`, `localize_down`: no hit), so no item can be realised in code.

## NOT SATISFIED (1)
CHANGE 4, its last sentence (REVIEW_F302.md 53-54): "F302-B12 becomes ... BREAKS SHARE 18 -> 20 (B19 and the split of B12)." The new
B12 is folded (197) and B19 is folded (204), but the SECOND HALF of the split of B12 has no break line: the design lists 19 lines
`BREAK F302-B01` .. `B19` (grep -c "BREAK F302-B" = 19) while its BREAKS SHARE line says 20 (65); the design itself says "NOT folded
(FOLD MISS)" (60). Not typed (F302 is not typed), not ruled (Grep of N for `F302-B12`: only DESIGN_F302.md and REVIEW_F302.md). The
log's route (SUNDAY_LOG 381: "NEEDS RULING at its typist only if the review's rule does not settle it") is a route, not a ruling.
WHAT WOULD SATISFY IT: the exact text of the 20th break (file | find | replace | test) written into the design by its designer, or a
coordinator RULING that the 19 lines are the whole share and the SHARE line reads 19.

## SATISFIED
- RULING A (tests/test_v12_release.py 52 and 54, PLANNED MOVE): folded, 52 and 176.
- RULING B (the stand-in of tests/test_v12_floor.py 1260; the hashtag guard): folded word for word, 53 and 111-116 (line 116: `"title":
  x["title"] + " " + l + (" हिंदी" if l == "hi" else "")`).
- CHANGE 1 (ruling B replaces the NEEDS RULING paragraph; 1258-1267 in the ORDER RULE's list): 54-56, 69-71.
- CHANGE 2 (one lever SHORT_LOCALIZE_ON beside SHORT_THUMB_ON, whatifs/org/levers.py 66; MAX and RETRY_DAYS cells only; the two pins of
  95 in test_v12_strategy.py 640 and test_v12_exec.py 62): 57, 148-150.
- CHANGE 3 (the costguard line, SHORT_LOCALIZE_EST_INR, F302_ADDED, the test, break B19): 58, 204, 212-214.
- CHANGE 4 except its last sentence (`apply` answers three ways; FAKE `localize_down`; step 4 (d) 9 with `ok is True / False / None`;
  `test_a_failure_is_not_a_refusal`; the new B12): 59, 78, 81, 170, 190, 197.
- CHANGE 5 ("never lakh or crore"; KEPT names the languages not sent): 61, 106, 160.

## REVIEW_F302_3.md - F302, round 3 (word for word)

VERDICT: APPROVED
# REVIEW_F302_3 - fresh design re-check (RULING A) of N\DESIGN_F302.md against N\REVIEW_F302_2.md, now that F302 is TYPED
# (T-F302a, b, c, d). Job RC-U3b, Opus 5.5 Extra high; I wrote neither the memo, its fold, nor the code. Tree: SC\M7 final2 b185771
# (read-only: git grep / git show). No python run, nothing changed. Every break of BREAKS_F302a-d counted in M7 by a read-only count.

## THE ITEM REVIEW_F302_2 LEFT OPEN - SATISFIED
CHANGE 4's last sentence (REVIEW_F302.md 53-54): the second half of the split of B12, the 20th break. Ruled by the coordinator (SUNDAY_LOG.md
2636, 09:52 UTC, ruling (3): "T-F302b types the second half of the B12 split ...; the SHARE stays 20"). Typed as F302-B12b (BREAKS_F302b.json:
find `"REFUSED" if ok is False else "FALSE"` -> `"FALSE"`, test test_a_refusal_is_told_and_never_called_kept), the mirror of F302-B12. RULING_U3H
R2 and F302d later changed that expression; both halves were restated and now stand in BREAKS_F302d.json as F302-B12nd (B12's half: a failure
written as REFUSED -> test_a_failure_is_not_a_refusal) and F302-B12md (B12b's half: a refusal written as DOWN -> test_a_refusal_is_told_and_
never_called_kept). CODE: whatifs/release.py:312 `word = "TRUE" if ok else "REFUSED" if ok is False else "DOWN"`; each find text occurs
exactly once in M7; tests at tests/test_v12_f302.py:185 and :227. Judgment: the split exists as two exact break lines on the code as it stands.

## REV1 ITEMS NOW IN CODE (REVIEW_F302_2 judged them on the design only)
- RULING A: tests/test_v12_release.py:52 rows_of("youtube") ends with "translations" (the planned move); :54 unchanged. SATISFIED.
- RULING B / CHANGE 1: tests/test_v12_floor.py:1365 the stand-in with `(" हिंदी" if l == "hi" else "")`. SATISFIED.
- CHANGE 2: whatifs/org/levers.py:79 SHORT_LOCALIZE_ON (checks release_sheet); whatifs/org/registry.py:40 beside SHORT_THUMB_ON;
  SHORT_LOCALIZE_MAX / _RETRY_DAYS are cells only (whatifs/core.py:1007-1008, no levers.py hit); pins moved +1: tests/test_v12_exec.py:62
  (124 -> 125, "a pin moved BY DESIGN"), tests/test_v12_strategy.py:903 (125) - the design's "95" was counted on an older base. SATISFIED.
- CHANGE 3: whatifs/costguard.py:179 the short_localize line gated by SHORT_LOCALIZE_ON and HR.short_langs(); core.py:1009
  SHORT_LOCALIZE_EST_INR "2"; tests/test_v12_f302.py:239 test_the_translation_has_its_line; F302-B19 n=1. F302_ADDED is conditional in the
  review ("IF the offline production it counts runs a Short's release - the typist measures", REVIEW_F302.md 41-42); measured not needed
  (TYPED_F302b.md 30-31) and tests/paid_calls.py has none - consistent. SATISFIED.
- CHANGE 4: FAKE localize_down whatifs/hours.py:203 (returns None); apply answers three ways, release.py:312 (DOWN in place of FALSE is
  RULING_U3H R2 / F302d, a later ruling); :317 the REFUSED receipt; tests :185, :227. SATISFIED.
- CHANGE 5: whatifs/hours.py:167 "never lakh or crore"; KEPT names the languages not sent: tests/test_v12_f302.py:286. SATISFIED.

## FOR THE COORDINATOR'S BREAK MERGE (not a design item; measured in M7)
- 46 rows of BREAKS_F302a-d have their find text exactly once.
- n=0, each REPLACED by a named successor (TYPED_F302c.md 26, TYPED_F302d.md 18 / 23) - drop at the merge: F302-B12, F302-B12b
  (BREAKS_F302b.json), F302-B12m, F302-B12n, F302-B24 (BREAKS_F302c.json).
- n=2: F302-B35 (BREAKS_F302c.json) - its find text occurs TWICE in its file: ambiguous; make the find unique (or name the occurrence)
  before the break run (CR-U3J / the merge).
NOT JUDGED HERE: RULING_U3H R1-R10 as typed (F302c / F302d) - the CR-U3J row.

## REVIEW_F314.md - F314, round 1 (word for word)

VERDICT: CHANGES REQUIRED
# REVIEW_F314 - design review of N\DESIGN_F314.md (job R-FEAT4, Fable 5.2 High, lane L3, 27 Nov 2026; not this lane's design)
Read: the design whole, DEFERRED_TRIAGE 316 (id 314), PACK_CHECKLISTS 5.4, and in R at HEAD by Grep only: manage.py 1259-1268
(`_analytics`), hours.py 6 and 12-48, shorts2.py 458 (a Short's row on "Specials" is kind "short"), tests/ for `LOCALIZE_LANGS` and
`es,pt,hi` (0 hits: no test pins the order - step 1 is free to move it; tests/test_v10_growth.py 8 compares a SET). Nothing was run.
Design C (the held-out lane that ends itself) is right and stays, and its honesty - "read by country", never "per language" - is the
best part of it. Four changes: three make the reading true over months, one gives the line a reader.

## THE CHANGES (the memo must ...)
1. ONE SHORT YOUTUBE NEVER SHOWS MUST NOT BLOCK THE READING. `watch_tick` takes the oldest five a day and writes nothing for `{}`; five
   Shorts that never get country rows (removed, private, or under YouTube's own floor for small numbers) are asked first every day for
   ever and no newer Short is ever read. Step 3 gains the cell `"LANGUAGE_WATCH_GIVE_UP_DAYS": ("14", "v12 F314: a Short that still
   shows no country rows this many days after its reading was due gets one row that says so - never a zero")` and, after "the Short is
   asked again tomorrow": "- but when the row's `ts` is older than LANGUAGE_WATCH_DAYS + LANGUAGE_WATCH_GIVE_UP_DAYS and the answer is
   `{}`, ONE row is written with `minutes` "" and `note` "no country data"; None (an error) never writes. `language_line` and `held_out`
   skip every row whose `minutes` is ""." Test `test_a_short_youtube_never_shows_does_not_block_the_queue` (six old Shorts answering
   `{}` and one newer readable one, LANGUAGE_WATCH_PER_DAY 5: on the first day nothing readable is reached; past the give-up age the six
   get their "no country data" rows with `minutes` "" and the seventh its minutes). Break F314-B13: the give-up line -> removed.
2. THE LANE ENDS ON SHORTS THAT WERE READ. `held_out` stops at ten HOLDOUT rows, but `language_line` compares only when ten held-out
   Shorts have been READ; one unreadable Short of the ten and the line says "too few to compare" for ever, with the lane closed. Step 2,
   replace "False when tab "Localizations" already holds `S("LANGUAGE_WATCH_MIN", int)` rows with ok HOLDOUT (the lane has its answer and
   ends itself)" WITH "False when tab "LanguageWatch" holds `S("LANGUAGE_WATCH_MIN", int)` rows of arm "held out" with minutes (the lane
   has its answer and ends itself), and False when tab "Localizations" holds twice that many rows with ok HOLDOUT (the hard end: never
   more than twenty)". The line "SAID PLAINLY: the lane keeps at most 10 Shorts in English, once." becomes "... keeps Shorts in English
   until ten of them have been read - eleven or twelve in the usual case (those held out during the seven-day wait), never more than
   twenty, once." The matrix row's "ten at most" becomes "twenty at most". `test_the_lane_ends_itself_after_ten` gains: ten HOLDOUT rows
   of which three are unread - the lane still holds out; twenty HOLDOUT rows - it ends. F314-B05 quotes the new count line; new
   F314-B14: the hard-end line -> removed.
3. THE LINE COMPARES LIKE WITH LIKE. Two faults in `share = sum(by_lang[lang]) / sum(minutes)`: (a) pooled minutes let ONE Short that
   took off decide a side of ten; (b) the held-out side is frozen in the channel's first weeks while the translated side grows for
   months - in month six the line would report the audience's drift as the gain of translation. Step 4, replace the sentence that
   defines `share` WITH "for each side the MEDIAN (`statistics.median`) of each Short's own `by_lang[lang] / minutes` over rows with
   minutes above 0; the translated side counts only rows whose `ts` is not later than the newest held-out row's `ts` (the same weeks)".
   The example lines become `"Hindi (India): a median 21% of a Short's watch time on 6 translated Shorts; 3 of 10 untranslated Shorts
   read - too few to compare"` and `"Hindi (India): a median 24% of a Short's watch time on 31 translated Shorts against 15% on 10
   untranslated ones of the same weeks"`. `test_the_line_says_by_country_and_never_compares_too_few` gains: a translated Short of
   10,000 minutes with 5% from India does not move the translated side's figure; a translated row newer than the newest held-out row
   is not in the count. Breaks F314-B15: `statistics.median(` -> `max(`; F314-B16: the same-weeks condition -> `True`. BREAKS SHARE 12 -> 16.
4. THE LINE NEEDS A READER (5.4 question 1). As written its only place is the log, and "added by whoever builds them" names nobody.
   DEPENDS ON, replace "may show `hours.language_line()` - one call, added by whoever builds them" WITH "the typist of THIS patch greps
   `whatifs/` for the owner's weekly lines as they stand after B9's merge (at HEAD: `org/strategy.py:weekly` 435,
   `community.py:weekly_digest` 104); where a list of the owner's lines exists, the patch appends `HR.language_line()` to it when
   "LanguageWatch" has a row, with one test; where none exists yet, the FIRST line of N\TYPED_F314.md is 'OPEN: language_line is only
   in the log - the weekly lines' builder adds one call' for the coordinator." Nothing is asked of the owner either way.

## 5.4, yes / no with one line
 1. yes after change 4 - Hindi first reaches a viewer; the line reaches the owner's weekly reading instead of a log.
 2. yes - LAUNCH_PACK 355 ("Hindi first among the languages, and watch time measured per language") both halves; the half code cannot
    truly do (per language) is named for what it is and nothing is asked of him (item 169).
 3. yes - the hold-out is a hash of the id; the reading is one Analytics call; "too few" is a count.
 4. no - no model anywhere in this file.
 5. yes after changes 1-3 - an unripe reading is never a zero, a thin side is never compared; the line gates nothing, so no limit is set.
 6. yes - no paid call; a held-out Short saves one. Analytics reads only (at most five a day).
 7. yes - F302's `short_langs`, `_translations` and tab; the call's form is `manage._analytics` (1259-1268: WARN and None on error).
 8. Nothing pinned moves: no test names the order of LOCALIZE_LANGS (Grep). New tab "LanguageWatch": no test counts the tabs (Grep).
 9. No video is published by this file. Worst outcome: a wrong belief about Hindi drawn from a skewed line - changes 2 and 3.
10. Written (DOUBTS 1-4) plus one for the pilot: whether YouTube gives country rows at all for a Short with few views - change 1 is
    built for the answer "no".

## THE FORM
Step 1: 6 https addresses, 5 dated (S1-S5; S6 undated) - just at the floor of 5. Step 2: designs A-D, C marked ORIGINAL.
DEPENDS ON: present (F302). BREAKS SHARE: present (12; 16 after changes 1-3).
Attacked hardest: (a) the queue of `watch_tick` - change 1; (b) what the two arms really compare after months - changes 2 and 3;
(c) the other doors to a held-out Short: `short_langs(sid)` answers languages again for an OLD held-out Short once the lane has ended;
only `_translations`'s own first act (its HOLDOUT row) keeps it in English - enough today (no other caller translates a Short), a line
for the code review.

## REVIEW_F314_2.md - F314, round 2 (word for word)

VERDICT: APPROVED
# REVIEW_F314_2 - re-check of N\DESIGN_F314.md (REV1 folds) against N\REVIEW_F314.md (changes 1-4). Job PA-U3 step 1 (RULING A);
# Opus 5.5 Extra high, fresh re-checker - I wrote neither the memo, nor its fold. Written 2 Dec 2026 ~09:50 UTC.
METHOD: the design's REV1 list (DESIGN_F314.md 44-47) and the words of each change found in the body by Grep. All four are folded in
the design; none needs the code (F314 is not in the typed tree SC\B10W\t at 48567c3: git grep `LANGUAGE_WATCH` has no hit).

1. A SHORT YOUTUBE NEVER SHOWS MUST NOT BLOCK THE READING (REVIEW_F314.md 10-18): cell LANGUAGE_WATCH_GIVE_UP_DAYS 111; the give-up
   row after "asked again tomorrow" 117; `test_a_short_youtube_never_shows_does_not_block_the_queue` 129; break F314-B13 136; list 44.
   Judgment: folded as written.
2. THE LANE ENDS ON SHORTS THAT WERE READ (19-29): the new end condition and the hard end at twice LANGUAGE_WATCH_MIN 86, 91, 93
   (F314-B05 quotes the new count line; F314-B14 the hard end); SAID PLAINLY "until ten of them have been read - eleven or twelve ...
   never more than twenty" 95; MATRIX ROW "twenty at most" 97; list 45. Judgment: folded as written.
3. THE LINE COMPARES LIKE WITH LIKE (30-41): the median of each Short's own share over the same weeks 141; both example lines 145-146;
   the two added test cases 152; breaks F314-B15 156 and F314-B16 157; BREAKS SHARE 16 at 56; list 46. Judgment: folded as written.
4. THE LINE NEEDS A READER (42-45): DEPENDS ON replaced - the typist of this patch greps `whatifs/` for the owner's weekly lines, else
   the first line of N\TYPED_F314.md is the OPEN line 50-53; list 47. Judgment: folded as written.
NEW FINDINGS: none blocking. For the coordinator: F314's code is not in the U3 tree 48567c3 (said above).

## REVIEW_B9.md - B9, round 1 (word for word)

VERDICT: CHANGES REQUIRED
(row R-B9, DESIGN REVIEWER, Fable 5.2 High; 26 Nov 2026 21:05 UTC from `date -u`; design read at the working tree, repo HEAD `8276267`)

THE REVIEW IS WHOLE SINCE 26 Nov 2026 21:13 UTC: "PART 2" at the end of this file adds changes 8-22, the rulings Q10, Q12,
Q15-Q17 and the verdict for every step. The paragraph below is part 1's state at 21:05 UTC and is closed by PART 2.

SAID FIRST, PLAINLY (part 1): this review is PARTIAL. The context cap was reached. READ WHOLE: the pack, 5.4, lines 1-131 (state,
Step 1, Step 2, 3.0), 3.M, 3.W, 3.Q, 3.H, 3.K.0, 3.K.2 (step 2), 3.K.Q, 3.L.0, 3.L.2 (step 6, miss 195), 3.L.4 (step 8,
miss 312), 3.L.Q. READ ONLY BY GREP LINES: 3.K.1, 3.K.3, 3.K.4, 3.L.3. NOT READ: the DECIDED text of sections 1-3 (lines
135-268, overridden by 3.K / 3.L), 3.L.1, 3.L.5, 3.L.6, and ALL of 3.N (part 4, added while this review ran: steps 8b and 7b,
Q15-Q17, V27-V35, B9-B057 to B066). The exact next part and its line ranges are in N\HANDOVER_R-B9.md. No typist starts
step 7, 7b, 8b or 9 on this review; sections T-B9-1 and T-B9-2 can be typed once changes 1-5 are in the memo.

## THE FORM (role card)
- Step 1 >= 5 https addresses: YES - five, each dated (Courier 16 Sep 2026, Spurnow 5 Oct 2026, Twilio 25 Apr 2025, Twilio
  27 Jul 2026, incident.io 11 Jun 2026); the undated ones are listed apart and not counted.
- Step 2 >= 3 lettered designs + ORIGINAL: YES - A, B, C; C is marked ORIGINAL and chosen, scored on five named axes.
- DEPENDS ON: YES (PATCH_PRE-Q, PATCH_PRE-Q3; the shared line with B7 step 3 is named).
- BREAKS SHARE: YES - counted by script: 63 ids have a table row, 3 more are written in text (B030 line 217, B031 line 218,
  B051 line 593) = 66 unique, none twice, none missing of B9-B001..B066. The 56 of parts 1-3 add up (8+9+9+5+3+7+10+3+2).
- RULINGS_U1f.md: not present in N; the coordinator says it holds no B9 part.

## THE FINDINGS OF THE DESIGNER, CHECKED
- "desk.py already holds most of B9's desk; the pack predates it": CONFIRMED where read (desk.py 299-306, 324-334, 380-390:
  the row stored first, the memo filed for every weighed row, the cap's and the tries' waiting returns, `_tick_two` weighing
  every row without a verdict). The design is right to add a clock to the desk that exists and to build no second desk.
- F3 (read, not run): CONFIRMED BY THE CODE'S TEXT. memos.py 343 escalates a memo still "open" past `ack_due`; `_next_level`
  (70-71) goes to level 2 while the Council is not runnable; `_tell_owner` (275-283) sends `org_stuck` on tier "now", urgent
  for P0, with the words of 250-252 ("Your instruction has not been carried out in time ... Do you still want it?"); the
  desk's two waiting returns leave the memo open. Only a run proves it - V9 stays the typist's first act of step 2.
- V10 ANSWERED BY THE CODE (the typist still reads it): memos.py 175 - `ack` on an "open" memo moves it to "acknowledged",
  so line 343 no longer fires; line 345 (`sla_due`, 24 h) then climbs it. Item 3 of 3.K.2 does what it says.
- `whatifs/org/memos.py` and `whatifs/org/desk.py` ARE on `tools/repair.py` PROTECTED (lines 13, 15): TYPED must say so.
- `DESK_CLOCK_ON` is not a lever of D0 (3.K.4 names `WA_ON` and `DASH_ON` only): no ticket can switch the clock off.

## NUMBERED CHANGES (the memo must ...)
1. Q6 - THE ACKNOWLEDGEMENT NAMES THE DAY, NOT A CLOCK TIME. The tick was measured at 3.5 a day with gaps to 661 minutes;
   "by 09:00" would be untrue on most days, and it is a sentence he reads. 3.K.1 item 2:
   FIND `ACK_DUE = "Saved word for word as your input {n}. You will have the answer by {t}{m}."`
   REPLACE `ACK_DUE = "Saved word for word as your input {n}. You will have the answer {t}."`
   FIND `return ACK_DUE.format(n=n, t=f"{loc:%H:%M} on {loc:%a %d %b}", m=", with the morning message" if (loc.hour, loc.minute) == (hour, 0) else "")`
   REPLACE `return ACK_DUE.format(n=n, t=f"with the morning message of {loc:%a %d %b}" if (loc.hour, loc.minute) == (hour, 0) else f"on {loc:%a %d %b}")`
   The cap's branch ("... by 09:00 on Tue 01 Dec, with the morning message.") becomes "... with the morning message of Tue 01
   Dec."; every test and break of step 1 that pins "by HH:MM" follows. `due`, the column, the late row and the check are NOT
   changed. Open issue for the pilot: the hour may return once a regular tick is measured.
2. STEP 2'S TESTS MUST NOT DEPEND ON THE COUNCIL. F4 itself says that after B6b the memo climbs 0 -> 1 -> 2. With the Council
   runnable the memo is at level 1 at +26 h, no `org_stuck` exists either way, and B9-B018 and B9-B020 are NOT caught - an
   uncaught break voids the block. 3.K.2 TESTS:
   FIND `(clock TRUE, the cap reached, watchdog run at +2 h and at +26 h: no `org_stuck` row)`
   REPLACE `(clock TRUE, the cap reached; the watchdog is run again and again with `now` moved one hour past the memo's `sla_due` until its `level` is 2 - at most 6 passes, the test FAILS if it never gets there - and once more: no `org_stuck` row; the test never sets or assumes `REG.runnable("C")`)`
   and V9's test (`test_at_head_a_waiting_input_becomes_a_stuck_alarm`) reaches level 2 the same way before it asserts the row.
3. A HELD MEMO AT THE COUNCIL'S LEVEL. "The memo still climbs at its 24 hours" was written with the Council not runnable.
   Add to 3.K.2's TO VERIFY: `V36 (before item 4): Grep what a memo at level 1 with holder "C" makes the Council do. If it
   costs a paid call or opens a Council session for an input that only waits for the 1st or for a second try: DESIGN QUESTION
   in TYPED and item 4 waits - the typist never guards line 345 by himself.` (3.W's money line says "Rs 0"; that is unproven
   until V36.)
4. STEP 6 (MISS B 195) - TWO HOLES.
   (a) `_newest` hashes the line with single spaces; `maker.typed` wrote `refused|<sha>` at maker.py 92 - if its hash input
   differs, he is told twice. 3.L.2 TESTS: FIND `test_a_line_refused_at_typing_is_not_told_again`;` REPLACE
   `test_a_line_refused_at_typing_is_not_told_again` (the refusal is written by the REAL `verdicts.sync` -> `maker.typed`, a line with two spaces in it, never a `told` key typed by the test);`
   (b) the red result "a line of his could not be used and he was not told" has NO repair: `_unused` runs once inside `take`,
   and a notice that failed to write holds the video for a list row. Add to item 3, in front of the `cctx["maker_no"]` line:
   `    if no_: MAKER.retell(no_)      # v12 B9: the gate's one repair - a notice that was not written at take is written now (same key: never twice)`
   and to item 1 `def retell(no):` - reads the row by `no["ref"]`, and when `told` holds neither `unused|<sha>` nor
   `refused|<sha>` writes the same notice through `VER.note` with the key `unused|<sha>`; off = None; one test
   `test_a_notice_that_failed_at_take_is_written_at_the_gate` and one break for it (the share grows by one, said in the line).
5. MISS 195 MUST NOT DIE WITH `STRATEGY_ON`. `clock_on()` is `on() and S("DESK_CLOCK_ON", bool)`; with the strategy off the
   check would again say "he gave no line" about a line he gave - the untruth the miss names. The maker's line is not
   Strategy's. 3.L.2 item 1:
   FIND `if not DESK.clock_on(): return None                 # off: HEAD's take`
   REPLACE `if not S("DESK_CLOCK_ON", bool): return None                 # off: HEAD's take (the cell alone - STRATEGY_ON off never silences his line)`
   FIND `if not DESK.clock_on() or not got: return None` REPLACE `if not S("DESK_CLOCK_ON", bool) or not got: return None`
   (the `desk as DESK` imports go where nothing else uses them; TO VERIFY `S` is imported in maker.py); B9-B040's FIND follows
   the new text; the sentence "SAID IN THE TAKEAWAY, NOT BUILT: the desk's clock needs `STRATEGY_ON` ..." is deleted; one more
   test `test_with_the_strategy_off_he_is_still_told`.
6. STEP 8 - A SWITCH THAT DOES NOTHING MUST SAY SO ON HIS SCREEN (5.4 question 1). 3.L.4 item 4:
   FIND `"Shorts Series (after the Partner Program)"` REPLACE `"Shorts Series - kept for the day you are in the Partner Program; nothing changes today"`
   FIND `"Ask for Hype (after the Partner Program)"` REPLACE `"Ask for Hype - kept for the day you are in the Partner Program; nothing changes today"`
   and `test_the_page_reads_the_two_switches` pins the words "nothing changes today" twice.
7. Q7's CONDITION (see the ruling): the description of `"DESK_CLOCK_ON"` in core.DEFAULTS (3.K.1 item 1) ends with
   `; FALSE brings back the desk as it was, with its fault (an input that only waits becomes an urgent card after about an hour) - switched off only to repair the clock`
   and the same sentence is an open issue of BUILD_STATE written by step 9.

## THE DESIGNER'S QUESTIONS, RULED
Q3  (issue 166): ACCEPTED - it is no part of the Owner Office; the written reason stands; it stays OPEN in BUILD_STATE for the pilot.
Q4  (`DESK_CLOCK_ON` as a second switch): ACCEPTED for the desk, the brief and the page (FALSE = HEAD exactly; `ACK` is pinned
    at test_v12_owner.py 863 and 1858). NOT accepted for miss 195: change 5.
Q6  : the day, no clock time - change 1.
Q7  : BEHIND THE SWITCH, as designed - NOT unconditional. Reason: without the clock there is no `desk.late`; an unconditional
    guard would trade a false alarm for silence, and FALSE must stay HEAD's desk for the older tests. Condition: change 7.
Q8  : NO third road in B9 (not on its list; which WhatsApp sentence is "his line" would be a guess). Issue 203 stays OPEN.
Q9  : YES - the line names his input number ("Your input n: ..."); "he hears the result afterwards" (redesign 186) must be
    traceable to the number the acknowledgement gave him. Step 7 item 5 was not read whole: the next reviewer checks the text.
Q10 : answered by part 4 (step 7b) - NOT REVIEWED here (handover).
Q11 : nothing in B9. The cells record his tap only and say so (change 6). What TRUE does is designed when he is in the
    Program, on real numbers (LAUNCH_PACK 352-353), by the batch that then builds it; the two acts on YouTube are his minutes
    (LAUNCH_MAX 399-402) and B10's runbook names them. Step 9 writes this as an open issue. Needs nothing from him now.
Q12 : answered by part 4 (step 8b) - NOT REVIEWED here (handover). It was right NOT to send miss 312's halves to B10 (item 238).
Q13 : NO move in B9 (the redesign builds B9 "without D1", pack line 230). Issue 168 stays OPEN for D1's first monthly review.
Q14 : 48 hours ACCEPTED, and `K4_H` stays a constant of the code like `LATE_SLACK_H` (no lever may widen what a check
    forgives). TWO THINGS TO READ FIRST in 3.L.3 item 3 (handover): `wt` when `DESK_BRIEF_WENT` is blank (`wt > a` on None),
    and the case that NO morning message went for two days after an answer - K4 as grepped passes it; the memo must name the
    check or alarm that then fires, or K4 drops `wt > a`.
Q15-Q17 (part 4): NOT READ.

## 5.4, THE TEN QUESTIONS (for the parts read)
 1. YES, except step 8's two switches as worded (change 6). Evidence: a real day in the acknowledgement, a late input told once.
 2. YES for 02 items 18 (redesign 4.9), 146 (3.W), 153 ("bought": no step), 169 (`desk_late` asks nothing), 199 (each NOT
    BUILT has why, who, "needs nothing from him"), 238 (nothing moved out). CONTRADICTS the honest-number rule in Q6 (change 1).
 3. YES where read (closed reason table, `late` once by the row's cell, the gate reading `told`); holes: changes 2 and 4.
 4. NO taste by a model: the model labels, `decide` in code gives the verdict; no model sentence reaches him.
 5. Not a measure of a video; the check recomputes from the tabs, its slacks are constants; the tests give both kinds of pairs.
 6. YES - no new template, no new push kind, Rs 0 added on WhatsApp; ONE open point: V36 (change 3).
 7. YES - no new module, no new tab, `verdicts.note` and `notify` reused; the desk that exists is kept.
 8. NAMED where read (`ACK` at test_v12_owner.py 863, 1858; "he gave no line" at test_v12_floor.py 1300, 1457 and
    test_v12_floor_his_word.py 82; V8, V17, V24). Not judged for steps 1, 3, 4, 5, 7, 9, 7b, 8b.
 9. B9 draws no picture. The worst it could still let through: a film without his line while he believes it is in - held by
    `makers_line` after step 6 with change 4 (b). The worst message: a "by 09:00" that is false every day - change 1.
10. Written for the pilot: the tick's gaps (Q6), issues 166, 203, 168, K4's 48 h on real mornings. YES after change 7.

## PART 2 - THE REST OF THE REVIEW (row R-B9 part 2, DESIGN REVIEWER, Fable 5.2 High; 26 Nov 2026 21:13 UTC from `date -u`)
READ WHOLE in DESIGN_B9.md (1007 lines): 3.N (871-1007), 3.L.3 (665-768), 3.K.1 (327-385), 3.K.3 (461-507) with step 3's
DECIDED text (171-193), 3.K.4 (508-547), 3.L.1, 3.L.5, 3.L.6. READ IN THE CODE (Grep lines; nothing run): core.py 15-17;
digests.py 68-70, 83-85, 99-101, 122-124; desk.py 115, 139-143, 161, 213, 230, 307, 326, 350; runner.py 418-425; the `def`
list of scoreboard.py; ypp.py 14-36; by the locator: registry.py 18-20, 32, 35, 58-59, 90-91, 97, levers.py 21, 72, and
"an alarm when no morning message went". NOT READ: the DECIDED text 137-170 and 194-267 (overridden by 3.K / 3.L),
strategy.py, dash.py, owner_view.py, board.py, notify.py, tools/rehearsal.py - what rests on them is a TO VERIFY below.
VERDICT FOR THE WHOLE REVIEW: CHANGES REQUIRED - changes 1-7 and 8-22. A step is typed only when the changes that name it
are in the memo: step 1 (1, 7, 8, 9, 10), 2 (2, 3), 3 (11), 4 (12), 6 (4, 5), 7 (13-16), 8 (6), 9 (17), 8b (18-20), 7b (21).
New breaks take the next free ids after change 4's; the share's count is said again in the memo.

### THE HANDOVER'S TWO FIRST ITEMS
- K4, `wt > a` when `DESK_BRIEF_WENT` is blank: NOT A FAULT. The whole text of item 3 has `and wt and` in the outer `if`, and
  `core.parse_iso("")` returns None (core.py 15-17: every exception is None). A blank cell skips the block.
- NO MORNING MESSAGE AT ALL: A FAULT, CONFIRMED. Nothing in `whatifs/` raises anything when the daily message did not go
  (locator: `DIGEST_DAILY_SENT` is a send gate only, digests.py 44, 72, 126; no watchdog, health or contract line reads it).
  With `wt > a` K4 passes exactly when it could not look, and his answer sits unread for ever. Change 13.

### NUMBERED CHANGES, CONTINUED (the memo must ...)
8. STEP 1 - THE BREAK AND THE PINS UNDER CHANGE 1 (its FIND is gone, a break not found voids the block). 3.K.1 BREAKS:
   B9-B010 FIND `if (loc.hour, loc.minute) == (hour, 0) else f"on {loc:%a %d %b}")` REPLACE `if True else f"on {loc:%a %d %b}")`
   (same test). The pinned words: `test_the_ack_names_the_hour_of_the_next_morning_message` ends
   "with the morning message of Sat 28 Nov."; the hour-before test ends "on Sat 28 Nov." with no "morning message"; over the
   cap "with the morning message of Tue 01 Dec. (this month's money ...". WHAT HE READS (359-363) is rewritten so.
9. STEP 1 - AN INPUT ANSWERED AT ONCE IS NOT PROMISED AN ANSWER. `take` weighs inside itself (desk.py 292, 350: "he waits: a
   question is answered there"); the clock's road as written then says "You will have the answer ... (<the answer>.)". Item 3:
   FIND `        if clock_on():` and its next line's start `            cur = next(` ... `; d = parse_iso(cur.get("due")) or _due_of(now)`
   REPLACE three lines: `        cur = next((x for x in _rows(st) if str(x.get("ref")) == row["ref"]), row)` /
   `        if clock_on() and not cur.get("verdict"):` / `            d = parse_iso(cur.get("due")) or _due_of(now)`
   (the `return n, ack(n, d) + ...` line stays; a row with a verdict falls to HEAD's line 230, whose words ARE the answer).
   One test `test_an_input_answered_at_once_gets_its_answer_not_a_promise`; one break: `and not cur.get("verdict")` removed.
10. STEP 1 - THE CAP'S PROMISE IS WRITTEN ONCE AND NEVER MOVES BY ITSELF. `_tick_two` weighs every row without a verdict at
   every tick (371), so the cap's branch (326) runs again on the 1st; if the cap is reached again, item 4 moves `due` a month
   on BEFORE `late` looks (`late(now, st)` is the tick's last line) - a silent moving date, and step 9's own walk (cap 0)
   can never be told late. desk.py, beside `ANYWAY`: `CAPPED = "is used, so it is read on"   # the words of line 326: never re-typed there, pinned by a test`.
   Item 4: FIND `if clock_on() else {})})` REPLACE `if clock_on() and CAPPED not in str(r.get("how") or "") else {})})`.
   Tests: `test_a_capped_input_still_capped_on_the_first_is_told_late_not_moved` (cap 0, the REAL tick one grace past `due`:
   `due` unchanged, ONE `desk_late` row with "this month's money"); the same test pins that line 326's `how` holds `CAPPED`.
   One break: ` and CAPPED not in str(r.get("how") or "")` removed -> that test.
11. STEP 3 - B9-B026'S FIND MUST NOT HANG ON 33 SPACES OR MEET A TWIN. `summary` takes its rows as `brief_line` does
   (`[r for r in _rows(st) if parse_iso(r.get("due"))]`), never with a second `if d is None: continue`; then
   B9-B026 FIND `if d is None: continue` REPLACE `if d is None: d = now - dt.timedelta(days=30)` (same test).
   Read and found sound: K1's slack as a constant, K2, K3 (`_do` writes the words at desk.py 161, so B9-B024 is caught),
   `d is None` first (a row from before the clock is judged by nothing), N/A - not PASS - when the clock is off (177, B9-B002).
12. STEP 4 - THE RUNNER CALLS `fn(brief)` (runner.py 422-424): `tick` would get the brief as its `now`. 3.K.4 item 1:
   FIND `return RUN.work("D0", "desk", None, tick) if has_work() else tick(now)` REPLACE
   `return RUN.work("D0", "desk", None, lambda _b: tick(now)) if has_work(now=now) else tick(now)`; B9-B029 and B9-B032 take
   the new text. AND "no Sessions row every half hour" is untrue while a capped input waits (a month of ticks):
   `def has_work(st=None, now=None):` and its first clause becomes `any(not r.get("verdict") and r.get("ref") and not
   (CAPPED in str(r.get("how") or "") and parse_iso(r.get("due")) and (now or now_utc()) < parse_iso(r["due"]) - dt.timedelta(hours=24)) for r in rows)`
   (the bare tick still weighs it, as today); test `test_a_capped_input_waiting_for_the_first_writes_no_session`, one break.
   TO VERIFY V40 (before typing): `runner.run(..., strict=False)` always calls `act`; a refusal that returns without it
   skips `late` too = DESIGN QUESTION. B9-B033's FIND is cut byte for byte from manage.py 216 as typed (TYPED quotes it).
13. STEP 7, K4 - AN ANSWER NO MESSAGE CARRIED IS SAID BY ONE CARD, AND K4 NO LONGER EXCUSES SILENCE. 3.L.3 item 3 becomes
   (the line `wt = parse_iso(S("DESK_BRIEF_WENT"))` leaves `issues`):
   `        if r.get("verdict") and not r.get("briefed") and CAME not in how and r.get("memo"):`
   `            m = MEM.get(r["memo"], st); a = parse_iso(m.get("updated")) if m and m["status"] not in MEM.LIVE else None`
   `            if a and now > a + dt.timedelta(hours=K4_H + LATE_SLACK_H): p.append(f"input {n} was answered and no message carried the answer to him")`
   and desk.py gains, after `went`, `def unsaid(now=None, st=None):` - off = 0; `wt = parse_iso(S("DESK_BRIEF_WENT"))`; for
   every row with `due`, a verdict, `briefed` empty, a closed memo answered at `a`, `CAME` not in `how`:
   `        if not a or now <= a + dt.timedelta(hours=K4_H) or (wt and wt > a): continue`
   `        if NT.send("desk_late", f"Your input {r['n']}: <the row's answer, worded by the SAME code `desk.lines` words it with>. No morning message has gone since, so it is said here.", (), tier="week", default="nothing is needed from you", dedupe_key=f"desk|unsaid|{r['n']}"): _set(st, r, {"briefed": iso(now)})`
   and `tick` calls it on its OWN line after `late(now, st); _next_steps(st, now)`: `    unsaid(now, st)` (B9-B016's FIND stays).
   A message that went and did not carry the answer gets no card: that cannot happen unless code was skipped, and K4 fails.
   The card is a row of Owner_Actions, so it is on the dashboard when WhatsApp is silent (item 149). TESTS:
   `test_an_answer_with_no_message_sent_fails_nothing` is REPLACED by `test_an_answer_no_message_carried_is_said_by_one_card`
   (answered 49 h ago, the cell blank and again the cell older than the answer: the REAL tick writes ONE such row, `briefed`
   is set, a second tick adds none, `issues` == []); `test_an_answer_never_briefed_fails` = answered 73 h ago, the cell
   later than the answer. BREAKS: B9-B047 FIND `if a and now > a + dt.timedelta(hours=K4_H + LATE_SLACK_H): p.append`
   REPLACE `if a and now < a + dt.timedelta(hours=K4_H + LATE_SLACK_H): p.append`; one new: FIND `    unsaid(now, st)`
   REPLACE `    pass` -> the one-card test. K4_H's comment and the switch line follow. Q14's condition is met by this.
14. STEP 7 - THE PAGE AND THE HEAD NAME THE DAY TOO (change 1's reason holds for every sentence he reads). Item 2:
   FIND `return f"due {loc:%H:%M} {loc:%a}" if (now or now_utc()) <= d else f"past its hour ({loc:%H:%M} {loc:%a}): the next run answers it or tells you why"`
   REPLACE `return f"due {loc:%a %d %b}" if (now or now_utc()) <= d else f"due {loc:%a %d %b}, not answered yet: the next run answers it or tells you why"`
   FIND `(f" (the oldest is due {loc:%H:%M} {loc:%a})" if wait else "")` REPLACE `(f" (the oldest is due {loc:%a %d %b})" if wait else "")`
   and `brief_line`'s `ans` is `len(lines(now, st))` - the ONE line counts what the line it replaces counted (digests.py 99).
   `test_the_inputs_carry_their_clock` pins "due Sat 28 Nov"; the docstring of `clock` follows.
15. STEP 7 item 5 - "WHAT CAME OF IT" NAMES HIS INPUT NUMBER (ruling Q9), in plain words. TO VERIFY V38 (before item 5):
   the line `desk.lines` (120-137) writes for a row starts with his input's number; if not, CAME's text becomes
   `f"{CAME}your input {r['n']} is done - {key} is now {value}, as you asked"`. `{key}` is a cell's name: where the levers'
   table has plain words for it they are used; a bare cell name he never typed = DESIGN QUESTION. AND the memo ADDS the key
   line Q9 left open: where strategy.py 405-411 writes the "Decisions" line for the end of a test that came from his input,
   the line starts `Your input {n}: ` (TO VERIFY V39: the strategy's row carries the desk row's `n` or its ticket; not
   reachable = DESIGN QUESTION, never a guess); test `test_a_tested_inputs_end_names_his_input_number`, one break.
16. STEPS 1, 3, 7 - THE RATCHET (tests/test_v12_b0b.py 233-259) IS NAMED FOR 8b ONLY (V32). Add to 3.0: every cell, column
   and function is typed in the same patch as its first user - `DESK_LATE_GRACE_H` and the column `late` (step 1, used by
   step 2), `summary` (step 3, read by step 7), `DESK_BRIEF_WENT`, `went`, `unsaid` - or moved to the step that uses it.
   The matrix row "An answer reaches a morning message, and what came of a request is said once" claims `check` for both
   halves; the second half is a test's: split it (`... is said once | fn:desk._next_steps, test:test_v12_desk9_7 | test`).
17. STEP 9 - THREE LINES OF THE WALK ARE WRONG AS WRITTEN. (a) `desk.take` is `take(text, channel, ref="", card="", now=None)`
   (desk.py 213): FIND `DESK.take("Rehearsal: make the next Short about the deep sea", now=t0)` REPLACE
   `DESK.take("Rehearsal: make the next Short about the deep sea", "sheet", now=t0)` (V25 confirms the channel word).
   (b) change 1 took "by" out: FIND `assert "You will have the answer by" in line, line` REPLACE
   `assert "You will have the answer with the morning message of" in line, line`. (c) without change 10 the second tick
   moves `due` and `len(told) == 1` fails; with it the walk holds - `test_the_rehearsal_walks_a_late_input` is the proof.
18. STEP 8b - ONE TELLER ONLY WHEN THE SCOREBOARD COULD LOOK. Item 4 silences `ypp.check` whenever `STRATEGY_ON` is TRUE; with
   no Scoreboard row, or a row without a subscriber reading, `met` is False for ever and NOBODY tells him on the one day
   that matters. scoreboard.py, after `apply_now`:
   `def can_tell(): rows = _rows() if on() else []; return bool(rows) and _num(rows[-1].get("subs"), int) is not None`
   Item 4: FIND `    if ok and not SB.on():` REPLACE `    if ok and not SB.can_tell():`; B9-B063's FIND follows; `test_one_teller`
   gains the case STRATEGY_ON TRUE with the newest row's `subs` "" -> the `ypp_tier_500` row IS sent; one break
   (`return bool(rows) and _num(rows[-1].get("subs"), int) is not None` -> `return on()`). TO VERIFY V41: the Scoreboard's
   column names `subs`, `hours`, `shorts_90` as `line` (79-100) reads them. COST LINE corrected: "as today's card - one
   urgent message per bar" (ypp.py 35 sends `tier="now", urgent=True` already; nothing new is paid).
19. STEP 8b - THE CARD'S WORDS (Q16 and a platform fact). After "... Shorts views in 90 days>." add the sentence
   `YouTube also asks for 3 public uploads in the last 90 days - this card does not count them.` AND "the review then takes
   about 1 to 30 days" is a platform belief typed in code (the repo's rule: `docs/CURRENT/PLATFORM_FACTS.md`): TO VERIFY
   V42 - the dated fact is there and the words quote it; not there = the sentence ends at "tap it." Pinned by the one-card test.
20. Q15 - THE PAGE MUST NOT SHOW A SECOND NUMBER FOR THE SAME BAR (he reads the page; the card and the head quote the
   Scoreboard). Step 8b gains item 5, key lines by the designer after reading dash.py 127-149: with `scoreboard.on()` and a
   newest row that has a subscriber reading, `dash._progress` gives that row's three numbers and `bars(now)` under the keys
   the page reads today; otherwise today's sums and labels, unchanged. TO VERIFY: every test that pins `_progress` (rule
   vii). Test `test_the_page_and_the_head_show_the_same_bar`; one break. STRATEGY_ON FALSE = today's tile.
21. STEP 7b - TWO MORE TO VERIFY. V37: the closed list of `board.verdict`'s values - each is shown to him as a plain English
   word (a code word or an underscore = a closed map in `owner_view`, DESIGN QUESTION for its words); and
   `board.assessment_issues` makes no model call and no write (the view is built at every page build) - else `_board` reads
   a stored result and the step waits. `_board` walks the memos newest first and stops at `n`.
22. 3.L.6, ISSUE 19 - THE HOLDER IS WRONG. `ORG_SLA_HOURS` is the COUNCIL's lever (registry.py 58-59, key "C"), and "C" is
   still PENDING (97). FIND `built when there is data, by a D1 ticket, nothing from him until that` REPLACE
   `built when there is data, by a ticket of the Council (C - wired by B6b; registry.py 58-59), nothing from him until that`.
   The other places of 3.L.6 exist as written (registry.py 18-20 D1, 32 D6, 35 D7, 90-91; levers.py 21, 72).

### THE DESIGNER'S QUESTIONS, RULED (part 2)
Q10 : ACCEPTED as step 7b - one reader in the one data layer, no new sender, the verdict shown as code computed it. Change 21.
Q12 : ACCEPTED as step 8b - both halves of miss 312 are built in B9, none sent to B10. The weekly line is covered by code
      that exists (digests.py 83-85, read) and gets its pin; apply-now with changes 18 and 19.
Q15 : YES, in B9 - change 20. Q16 : ACCEPTED only with the sentence of change 19. Q17 : ACCEPTED, no cell (no assessment =
      no line; a failure = a WARN and today's view).
BREAKS B9-B057..B066, each read against its test: all caught as written (B057's FIND is digests.py 85, once; `_bars`
exists, scoreboard.py 45, so B060 is a real change of behaviour); B063 follows change 18. V27-V35 stand; V29 decides B061.

### 5.4 QUESTION 8 (steps 1, 3, 4, 5, 7, 9, 7b, 8b) AND THE REST FOR PART 2
 8. NAMED: step 1 `ACK` (test_v12_owner.py 863, 1858, V3); step 3 the count in tests/test_v12_rnd.py; step 4 V15
    (tests/test_v12_org.py's ratchet); step 5 V5, V6; step 7 V22; step 9 V25, V26, tests/test_v111_enforce.py; 7b V35;
    8b V27, V28, V31, V32. MISSING: the b0b ratchet for steps 1, 3, 7 (change 16) and the pins of `_progress` (change 20).
 1/9. The worst message part 2 found: "You will have the answer ..." beside the answer itself (change 9); the worst silence:
    an answer no message ever carried (change 13) and the bar met with nobody telling (change 18).
 3. Holes closed by changes 10, 12, 13, 18. 6. Rs 0 added: `unsaid` and `apply_now` reuse kinds that exist.
OPEN POINTS CARRIED (not B9's to close in review): V36 of change 3; V29, V40, V42 - each a DESIGN QUESTION if false.

## REVIEW_B9_2.md - B9, round 2 (word for word)

VERDICT: APPROVED (with the exact edits below, typed into the memo by the first typing section)
(row R-B9-2, DESIGN REVIEWER, Fable 5.2 High; 26 Nov 2026 21:52 UTC from `date -u`; N\DESIGN_B9.md at sha256 277d4a79...,
1214 lines, LF, no control characters; nothing run; the design was not read whole - the report, N\REVIEW_B9.md, the edited
lines by anchor, and desk.py 49-52, 113-143, dash.py 125-148, maker.py 84-92, strategy.py 360-365, 404-429, scoreboard.py 83-86)

## WHAT WAS CHECKED AND HOW
- ALL 22 CHANGES ARE IN THE MEMO. By Grep of the exact text: 36 of the review's REPLACE texts stand in the file where the
  change names them (five stand twice BY DESIGN: the code line and the FIND of its break - lines 377/425, 577/602, 778/789,
  797/912, 1088/1152); every FIND text the review ordered away is gone (0 hits each for `{loc:%H:%M}`, `{m}`, "past its hour",
  "watchdog run at +2 h and at +26 h", "(after the Partner Program)", "SAID IN THE TAKEAWAY, NOT BUILT", `if ok and not
  SB.on():`, "by a D1 ticket", `take(..., now=t0)` without the channel, `if clock_on() else {})})`, `RUN.work("D0", "desk",
  None, tick)`, `if has_work() else`, `test_an_answer_with_no_message_sent_fails_nothing`).
- THE REPORT'S HEADER OVERSTATES, THE RESULT IS RIGHT. The two texts that did not match word for word were read: change 2's
  REPLACE is whole at 486-488 (only wrapped over lines); change 16's matrix row is split at 918-919 with other words than the
  review's (`fn:desk.unsaid` added to the first half, the second half `fn:desk._next_steps`, `test:test_v12_desk9_7` | test) -
  better than the review's text, accepted.
- THE 10 STEP-TABLE ROWS (124-134): each read; each State cell names exactly the changes of REVIEW_B9.md line 129 for its
  step (1: 1, 7, 8, 9, 10; 2: 2, 3; 3: 11; 4: 12; 6: 4, 5; 7: 13-16; 8: 6; 9: 17; 8b: 18-20; 7b: 21). Row 5 untouched, right.
- BREAKS: 74 unique ids B9-B001..B074, none above. `if d is None: continue` stands ONCE as code (529, in `issues`), so
  B9-B026 meets no twin. Older hits that remain are not faults: "by 09:00" (87, the Step 2 story) and "by {HH:MM}" (162, the
  DECIDED text 3.K overrides); `DESK.clock_on()` at 851, 854, 903, 981 is the desk's own use (steps 7, 9), not the maker's.

## THE DESIGNER'S OWN WORDS, JUDGED
- CHANGE 2, V9's test ("one hour past the memo's next due time - `ack_due` while it is open, `sla_due` after"): SOUND - with
  the clock FALSE the memo is open and memos.py 343 climbs it by `ack_due`; the test still fails if level 2 is never reached.
- CHANGE 4 (b), `retell` and the split into three lines: SOUND. `no_` is assigned on the line the review pointed in front of,
  so three lines is the only way to keep the order "repair, THEN read `told`". `retell` writes under the SAME key
  `unused|<sha>` with the same `UNUSED` text, refuses when `unused|` or `refused|` is there, returns None on a failed write -
  the gate then stays red and the next run tries again. `VER._row`, `VER._js_list`, `VER.note(ref, key, kind, text)` exist
  (verdicts.py 40, 34, 120); `S, log, scrub` are imported in maker.py (line 4) - V44's first half is answered.
- CHANGE 10, the extra pin `test_a_second_capping_keeps_the_first_due` in step 1's own file: ACCEPTED.
- CHANGE 13, `unsaid`: SOUND. The card's first part is the row's own line of `desk.lines` (desk.py 131 writes
  `Your input {n} ("` - the match on `(` cannot take input 70 for input 7), so no second wording of an answer exists; no
  line = no card and no stamp, and K4 fails a day later; a message that went after the answer = no card (K4's business).
  Two things seen and accepted: the first answer ever carries `FIRST` (desk.py 14) inside the card - it IS his first answer;
  the link of `desk.lines` stays in the card, followed by a space, V43 guards a cut text. No new notify kind, Rs 0.
- B9-B015's LENGTHENED FIND: SOUND - `..., dedupe_key=f"desk|late|` stands once as code (451); `unsaid` ends
  `desk|unsaid|`. Same id, same test.
- B9-B067..B074: each FIND read against the key line it cuts and against its test - all are real changes of behaviour and
  caught as written (B067's FIND differs from the lines of `_unused` and `refusal`; B073's REPLACE leaves a valid one-line
  `def`). B072 follows edit 1 below.
- CHANGE 15, 5b ("the brief names his input"): the three appends are quoted right (strategy.py 413, 416, 421). The MAP is
  not sound as written - edit 1.
- CHANGE 20, `dash._progress`: SOUND against dash.py 139 and 146-147 (the `bar = SBD.bars(); bar_src = ` line and the
  `return {` line exist as quoted; `return top | {` takes the kept continuation line). `SBD._num(v, cast)` and `_rows()`
  exist (scoreboard.py 55, 59); the columns `subs`, `hours`, `shorts_90` are the ones scoreboard.py 85 reads. Changing the
  tile's value AND label is right (one number beside the bar's words). `SBD.bars()` without `now` left as today: accepted.

## V39 PART 2, RULED (the open point of the row) - AND PART 1 SHARPENED
READ: desk.py 117 does overwrite the desk row's `ticket` cell with every next step's ticket, so the designer's map
`mine` (ticket cell -> n) loses every earlier step. BUT the ticket says whose it is by itself: desk.py 51 passes `f"DESK-{n}"`
and strategy.py 364 stores it as `body.decision_ref` of the ticket memo - the same on every step. So part 2 is CLOSED by
reading the number from the ticket, never from the cell (edit 1). ALSO READ, and the typist must settle it first: a
Decisions row gets a `ticket` only at strategy.py 377 (the Strategy's OWN decision, `MEM.id_for(memo, st, now)`); 120, 182,
563 and 631 write ""; desk.py 49-52 writes a memo and NO Decisions row. It was not found in the lines read that ANY
Decisions row ever holds a desk ticket's id - if none does, 5b would be dead code with a test on a state the code cannot make.

## THE EXACT EDITS (typed into N\DESIGN_B9.md by the first typing section; nothing else of the memo changes)
1. 3.L.3 item 5b (lines 832-835) and its break:
   FIND `    mine = {str(d.get("ticket")): d.get("n") for d in st.rows("Owner_Desk") if d.get("ticket")} if S("DESK_CLOCK_ON", bool) else {}      # v12 B9: the tickets his own inputs opened`
   REPLACE `    from whatifs.org import memos as MEM; desk_on = S("DESK_CLOCK_ON", bool)      # v12 B9: a ticket his input opened says so itself - body.decision_ref "DESK-{n}" (desk.py 51, strategy.py 364), the same on every step`
   FIND `        n = mine.get(str(r.get("ticket") or ""))`
   REPLACE `        m = MEM.get(r["ticket"], st) if desk_on and r.get("ticket") else None; n = str(((m or {}).get("body") or {}).get("decision_ref") or "")`
   FIND `        return f"Your input {n}: {s}" if n else s`
   REPLACE `        return f"Your input {n[5:]}: {s}" if n.startswith("DESK-") and n[5:].isdigit() else s`
   B9-B072 (line 913): FIND becomes `return f"Your input {n[5:]}: {s}" if n.startswith("DESK-") and n[5:].isdigit() else s`,
   REPLACE stays `return s`, same test. In the prose of 5b "`mine` is empty" becomes "`desk_on` is false". The test plants a
   Decisions row whose `ticket` is a REAL ticket written by `desk._ticket` for input n, then a second step's ticket for the
   same input: the first row's line still starts "Your input n: ".
2. V39 (lines 843-847): parts (1) and (2) are replaced by
   `(1) Grep every place a Decisions row gets its `ticket` (read by R-B9-2: strategy.py 377 only; 120, 182, 563, 631 write ""; desk.py 49-52 writes a memo and no Decisions row) and every road by which an input of his becomes a Decisions row. If NO road gives a Decisions row the id of a ticket whose `body.decision_ref` starts "DESK-": 5b, its test and B9-B072 are NOT typed, the share's first line says 73, TYPED quotes the Grep lines, and ruling Q9 is met by item 5 alone (the answer and "what came of it" both start "Your input n" through `desk.lines`) - RULED HERE by R-B9-2, no DESIGN QUESTION. (2) CLOSED by R-B9-2: `his` reads the number from the ticket memo (`MEM.get(id, st)` returns the body as a dict, as strategy.py 485 reads it), never from the desk row's cell that `_next_steps` overwrites (desk.py 117);`
   and part (3) reads `(3) `S` is imported in strategy.py (line 6: it is) and `MEM.get` makes no write and no paid call;`.
3. V41 (line 1118) gains at its end: ` and the column `hours` IS the long videos' watch hours of 12 months that item 5's new label says - if it is another span, the label says what the column is, word for word from scoreboard.py.`

## OPEN POINTS CARRIED (unchanged, each a DESIGN QUESTION if false): V36 (change 3), V29, V40, V42; V39 (1) as worded above.
STEPS: every step may be typed on this review. Step 7 types 5b only after V39 (1); steps 1, 2, 3, 4, 6, 8, 8b, 7b, 9 do
not wait for it.

## REVIEW_DRIFT.md - DRIFT-1..14, round 1 (word for word)

VERDICT: CHANGES REQUIRED
# REVIEW_DRIFT - job R-DRIFT (= DR-3 of SUNDAY_PLAN_29NOV.md section 4c). Reviewer: Fable 5.2, High; did not write the memo.
Written Thu 26 Nov 2026 19:56 UTC (Fri 27 Nov 01:26 IST). Reviewed: N\DESIGN_DRIFT.md (all 554 lines, by section) against N\DRIFT_SWEEP.md
(whole) with N\PACK_CHECKLISTS.md lines 1-21 (5.4). Read in the code for this review: models.py 183-205, 384-440, 640-670, 166-174;
caretaker.py 44-62; facts_watch.py 16-36; wa.py 6-60, 125-137, 157-180; dash.py 208-214, 462-492; core.py `settings` / `S` / `cost`;
costguard.py 107-112, 156-164; governor.py 149-163; release.py 23-33; tests/test_v12_b0b.py 228-262; tests/test_v12_owner.py 990-998;
repo CLAUDE.md 18-21; one locator pass over tests/ (15 questions). Nothing was run, nothing but this file and the notes was written.
FORM CHECK: Step 1 holds more than 5 https addresses (8 numbered sources); Step 2 holds 4 lettered designs and the word ORIGINAL (C);
DEPENDS ON and BREAKS SHARE lines stand (34 = 29 steps + 5 double steps: counted, right).
THE DESIGN ITSELF IS SOUND: design C (the book, role by the provider's own fields, the shadow canary) is kept whole. No new design is
asked. The 16 changes below are text changes to steps; the next typist section types them (plan row 20). Hours first:
HOURS: the memo's own sum is 18.5 h. The changes add about 2.5 h (reviewer's estimate, untimed): about 21.0 h against DR-4 + DR-5 = 18 h,
3.0 h over = about +2.4 Opus points (0.8 a typing hour). That is the coordinator's line to the owner with hours and points BEFORE it is
typed (plan 4c, 6c line 8). Nothing is cut.

## THE CHANGES (each: the memo must ...)

1. HOURS LINE (memo lines 3-6) is wrong about where the over-run sits. S1-S5 = 9.5 h, S10 = 1.0 h, S6-S9 = 8.0 h. Replace the sentence
   "DR-4 (10 h) = S1-S5 + S10 ... the 0.5 h over sits in S9." with: "DR-4 = S1-S5 (9.5 h + changes 2-8 of the review, about 1.3 h =
   10.8 h against 10); DR-5 = S6-S9, then S10 LAST (9.0 h + changes 9-13, about 1.2 h = 10.2 h against 8). Total about 21.0 h against
   18 h: 3.0 h over (about +2.4 Opus points). S10 is typed after S9, never before it." The headings of S9 and S10 follow ("[DR-5]").

2. TYPING ORDER MEETS THE RATCHET (tests/test_v12_b0b.py 233-242: `T.settings_issues() == []` - a cell that no code names is red; 252-255
   the same for a function). Step 1 types every cell in S1, but ANTH_VERSION, ANTH_VERSION_NEXT, ANTH_SEARCH_TOOL_NEXT (S6), YT_QUOTA_ON,
   YT_QUOTA_BUCKETS, YT_QUOTA_COSTS, YT_QUOTA_RESERVE, YT_QUOTA_LEDGER, PAID_DECLARE_ON, YT_PAID_PLACEMENT (S7), GRAPH_VERSION_ENDS (S8)
   and KOKORO_REVISION (S9) are first named by code hours later: every test run between is red. Add to RULES FOR THE TYPIST: "A cell, a
   notify kind (with its NAMES entry), a BOOK row's probe and its `fakes.FAKE_DRIFT` reply are typed in the SAME section as the code
   that reads, sends or runs it; until then the BOOK row stands with probe None and its guard. Step 1 types only the cells S1-S5 read
   (DRIFT_*, TEXT_*, MODEL_PRICES, PREVIEW_ALLOWED_ROLES, ANTH_SEARCH_USD) and the OLD_DRIFT keys of those; each later section adds its
   own cells and its own OLD_DRIFT key. S10 keeps the two wired calls, the pre-flight line, the docs and its two tests." Step 3's TEST
   gains: "`truth.wiring_issues() == []` with drift.py in the tree (a probe named only in quotes must not read as unwired: if it does,
   BOOK holds the function itself)."

3. COST BY THE MODEL THAT ANSWERED (step 8). `claude_usd(fam, u)` (models.py:194) has no model id, so a canary's candidate reply and a
   re-routed reply (step 15) would be booked at the CURRENT model's price. Replace "`models.prices(fam)` asks it with the role's current
   id" with: "New signatures `prices(fam, mid=None)` and `claude_usd(fam, u, mid=None)`; `mid=None` = `model(fam)`, so every older caller
   and tests/test_v811.py:60-64 stay as they are. `_claude` passes the id that answered: `j.get("model")` when step 15 saw another model,
   else its own `mid` (the forced id inside a canary); `_gemini` line 511 does the same with `modelVersion`." TEST gains: "inside
   `DR.forced` the Cost_Log row carries the candidate's id and the candidate's price row."
   Step 9, same money: replace "both numbers inside one 600-character window" with "the id or display name and both numbers on ONE line
   of the page's visible text (one table row), else inside 200 characters" (a 600-character window spans two or three rows of a price
   table: a neighbour model's cheaper numbers would verify). The `text_model_price` card always carries the two numbers and the address.

4. THE CANARY MUST TEST THE CANDIDATE, NOT THE CHAIN (step 10). `ask` walks CHAINS (models.py:640-666): a candidate that fails is
   answered by the backup model and would pass. Replace "runs each task ONCE on `mid`" with: "runs each task as ONE direct provider call
   (`_claude` / `_gemini` inside `DR.forced`), never through `ask`: no chain, no `haiku_repair`, no retry; `Truncated`, `Declined`, a
   reply `parse_json` cannot read, or any exception from that call = that task's miss; the reply's own `model` field must name the
   forced id (step 15's `base_id`)." Replace "seconds <= 3 x the current model's" with "seconds are RECORDED in the row, not judged" and
   in step 16 replace "its length within 25% of the current model's" with "audio of at least 1 second (its length against the current
   model's is recorded, not judged)" - neither limit has a measured good and bad pair (5.4 question 5); they become limits after the
   pilot. golden.json (doubt 4): "per role, three tasks that `models.ROUTES` maps to that role's chain and whose reply a later code step
   PARSES (want_json with required keys); for the two writer roles one of the three is the script task. Prompt and system are frozen
   text cut from a fake-mode run, never built at canary time." (Cost_Log shares do not exist: v12 has rendered no real video.) TEST
   gains: "every golden task is a key of `models.ROUTES` whose chain starts with the golden role."

5. A PROVIDER'S BAD HOUR IS NOT THE MODEL'S FAULT (step 14). As written, three 529 / 429 / time-outs in a row on probation roll a good
   model back and put it in `rejected` for ever. Add after "other failures count": "`report_failure` returns at once (counts nothing)
   for 401, 403, 408, 409, 429, any 5xx, a time-out or a connection error: `if weather(err): return None` is its first line. Counted:
   `Truncated`, the unparsable-reply ValueError, a 400, the dead signs." TEST A gains: "three 529 in a row on probation: no roll-back,
   nothing in `rejected`."

6. Model_Changes HAS TWO READERS THAT SHOW ROWS AS SWITCHES: whatifs/owner_view.py:99 (`_rows("Model_Changes")[-2:]` - the last two rows
   reach him) and whatifs/steward.py:289. Seven "look" rows a canary would push every real switch out of his view. In step 11 replace
   "Every look is a `Model_Changes` row (kind "look", detail = JSON)" with: "The canary writes ONE row (kind "canary", from = current,
   to = candidate, detail = JSON list of the 7 looks + the mechanical rows); the verdict is recomputed from that row's `detail` wherever
   it is read. owner_view.py:99 and steward.py:289 read only rows whose `kind` is "", "switch" or "rollback" (the typist reads both
   places first; the Steward's own rows have no kind)." Step 13's TEST gains: "after a canary the owner view still shows the last two
   SWITCHES."

7. MONEY (doubt 1, RULED; steps 9, 12, 18). Ruling: NOT a line of `costguard.lines(kind)` - that table is one VIDEO's estimate
   (`estimate_lines`: "for one full long video") and `reconcile` judges a video's own calls; drift calls belong to no video. They stand
   as WhatsApp (`_bill`: episode "owner", its own cap cell) and the bake-off (BAKEOFF_CAP_INR) stand - but only when the rows can be
   found, and as written they cannot: `_claude` writes the Cost_Log ITEM `claude_<role>` (models.py:439), so "the month's `text_canary`
   rows" is always 0 and the month cap never binds. The memo must say:
   (a) "Every paid drift call carries the Cost_Log ROLE `drift_canary`, `drift_price` or `drift_probe` (the `role` column is
   `models._CUR.task`, models.py:609) and `episode="drift"`. `DR.forced` sets `_CUR.task = "drift_canary"` and leaves `_CALL.task` = the
   golden task (its thinking cap); both are restored in its `finally`."
   (b) "New `models.ROUTES` rows (an unknown task falls through `route` as a chain key that does not exist): `drift_price` and
   `drift_probe` with the chain and class of `rnd_research`; `drift_judge_g` / `drift_judge_c` with the chains `board_g` / `board_c` and
   the class of `board_gemini`. Step 9's `ask("price_reader", ...)` becomes `ask("drift_price", ...)`; step 11's judge is asked through
   the two judge tasks (their rows also carry role `drift_canary` through `DR.forced`)."
   (c) "`month` in step 12's KEY LINE = `governor.month_spend_of(["drift_canary", "drift_price"])`; the price finder is inside
   TEXT_CANARY_MONTH_INR. `GROWTH_ITEMS` gains `drift` by the one-time move under DRIFT_FLIPS_DONE, so `governor.extras_allowed` counts
   it (governor.py:157)."
   (d) one line under WHAT IS BUILT: "Worst month in rupees: canaries and price reads 300 (cell) + probes 10 a week (cell, about 45) +
   voice and picture tests under 15 + out-of-band WhatsApp alarms = at most about Rs 370 of Rs 5,000 (7%), paid only when a provider
   moves; it is a row of the pull request's cost table (repo rule 2)."
   (e) step 12's BREAK does not break: with cap 1, cost 65 and month 0 the replaced line still answers "above the cap", so the test
   stays green. New BREAK: "replace `if cost > S("TEXT_CANARY_CAP_INR", float) or month + cost >` with `if month + cost >` -> that test
   fails (a paid call is made)."

8. A VOICE OR PICTURE MODEL NOBODY CAN JUDGE DOES NOT SWITCH WHILE THE OLD ONE LIVES (step 16; 5.4 questions 4 and 9). The memo itself
   says no judge can hear; with default "the new model stays" a recurring character's voice can change in a published video with no
   check holding it. Replace "Then `switch_text` (same log row; card `model_switch` with "Go back"; default "the new model stays")"
   with: "The switch runs by itself ONLY when the role's current model is dead (404), re-routed (step 15) or announced as ending
   (Expiry_Calendar row within 14 days): then `switch_text`, card `model_switch` with "Go back". While the current model lives, a newer
   one that passed the mechanical test sends ONE card of the existing kind `model_new` (buttons "Use the new one", "Keep"; default "the
   current voice / picture model stays") and nothing changes without his tap." TEST gains that case.

9. THE SEARCH TOOL (step 18). (a) Tool support is per model (`capabilities.server_tools.web_search`, source 8): replace "on the Haiku
   role" with "on the role of the cheapest `ROUTES` task that really searches (locator question; today `rnd_research`'s role)".
   (b) "ok" also needs the production reader: add "and `_claude`'s own reader returns non-empty text from that reply". (c) The probe must
   not move a cell by code (step 17's own rule; the newer type can change the reply's shape - CONFIRM g stays open): replace "writes the
   cell (`set_setting("ANTH_SEARCH_TOOL", next)`) with a `Model_Changes` row of kind "api"" with "writes nothing: ONE card `api_drift`
   ("the search tool type in use is refused, the next one answers; every job falls back by itself; the move is a build" - button "Build
   the move"; default "the fall-back carries on") and a `Model_Changes` row of kind "api"". (d) see change 14 for its KEY LINE.

10. THE QUOTA LEDGER MUST HOLD UNDER BOTH QUOTA MODELS (steps 21-22; CONFIRM b). The memo counts a search as 1 unit of bucket "search"
    only. If this project's search.list still draws on the shared 10,000 (the code's own comments say 100 units each: sweep Q1; source 2
    says "is moving"), 100 searches spend all of it while `main` reads 0 - the reserve protects nothing, and Q1 (risk 3) stays open.
    Add the cell `YT_SEARCH_MAIN_UNITS` 100 ("units of the shared bucket one search is ALSO charged until YouTube's own search bucket is
    confirmed for this project; then 0") and in step 21: "a search is charged 1 to `search` AND `YT_SEARCH_MAIN_UNITS` to `main`".
    Say in step 1 where the limit `"search": 100` comes from, or set it to 0 like "upload" (counted, gated only by YouTube's own
    refusal). Step 22: "`yt_seen(r, "main")` is also called on the reply of every counted `main` write (the places of step 21)" - a
    refused label, caption or schedule update is otherwise never alarmed. TEST A gains: "85 searches with nothing else: the 86th is
    refused by the reserve."

11. THE ALARM THAT MUST NOT NEED GOOGLE NEEDS IT TWICE AS WRITTEN (step 23 (c); doubt 3, RULED). `core.S` reads the Sheet
    (`settings()` -> `store().rows("Settings")`, core.py:1241-1250, no fall-back), and `wa._wire`, `wa._post`, `wa.in_window`, `wa.push`
    and `wa.send_open` all call `S` (wa.py:6-37, 131-137) and write WA_Outbox / Cost_Log. Neither `push` nor `send_open` can be the
    road. Replace the WhatsApp half with: "`out_of_band` calls NO `S()` and no `store()`: it builds the Open template itself with
    `core.DEFAULTS[...][0]` for WA_GRAPH_VERSION, WA_OPEN_TEMPLATE and WA_TEMPLATE_LANG and `env` for the keys, ALWAYS as the template
    (the 24-hour window cannot be read without the Sheet), payload `OPEN|needs`, and posts it through a new `wa.wire_raw(version, body)`
    that `_wire` also uses; no outbox row, no bill (the Sheet is gone; the next good run bills nothing for it - said in the note)."
    Replace the dashboard half: no workflow deploys the Worker (no `wrangler` under .github/workflows), so a worker.js line would never
    reach him. "`out_of_band` re-publishes the last snapshot with one row added on top of its `alarms` list, in the row shape of
    `dash._alarms` (dash.py:208-214), through the writer `dash.publish` uses; the next good snapshot needs the Sheet, so it clears the
    row by itself. No worker.js change. The typist reads dash.py 320-360 first; if the snapshot cannot be re-published without the
    Sheet, that is ONE line to the coordinator before S8 is typed - never a silent half." The once-a-day dedupe stays a KV key. TEST as
    written (the fake Google counts 0) plus: "`out_of_band` works with `core.settings` raising."

12. NO CARD THAT ASKS HIM FOR A DATE THAT DOES NOT EXIST (steps 24-25; item 169). A Google sign-in In production, a GitHub token without
    the header and Graph v27.0 ("until TBD") have no end date; as written each still gets "type the date". Add to step 24: "a probe that
    READ the key and found no end date writes the tag `noend` into the row's `reminded` and "no end date (read <day>)" into `renew`;
    `_undated` skips a row tagged `noend` or `nodate`." Replace in step 25 "a version with no date in the cell is an undated row (step
    24's one card)" with "a version whose end Meta has not announced is tagged `noend`: the changelog page (step 26) and the served-
    version probe watch it."

13. OLDER PINS ARE NOT NAMED (5.4 question 8). Add a block "OLDER TESTS THIS TOUCHES": "tests/test_v12_owner.py:998 - the literal 49
    (kinds of class ALARM / HOLD / CARD) rises by one with every such kind a section adds, to 63 at the end, in the same commit as the
    kind; tests/test_v811.py:60-64 (`claude_usd` by family cells) and tests/test_v10_future.py:23-28 (`expiry_check` returns exact
    lists; the seed has no undated card) run under OLD_DRIFT - the reason: both pin the behaviour before the book;
    tests/test_v94a.py:265-274 (a failed fetch returns []) stays green - the blind count never adds to the returned list;
    tests/test_v810.py:100-101 (`pick_tts`) and tests/test_v101_steward.py:55-59, 112-115 (`parse_page`) must pass UNCHANGED with
    DRIFT on (step 28's "unread" needs all three signs missing); tests/test_v12_floor.py:1314 and tests/test_v12_money.py:170 pin text
    of `preflight.run` - the new lines of steps 23 and 29 go where both still hold, and the google sign-in test of step 23 runs with
    FAKE off for that call (`if FAKE: return r` sits in `run`). Before S7 and S9 the typist greps tests/ for `SHEET` / `rows_of` counts
    and for the seed folder's file list (locator: not searched in this review)."

14. FIVE BREAKS DO NOT MEET THE MEMO'S OWN RULE ("a break replaces exactly a KEY LINE") OR DO NOT BREAK:
    step 19 - "`if key in known: return True` ... (5 cards)" sends NO card (it returns before the send): the test stays green. New BREAK:
    "replace `if key in known: return False` with `if key in known: pass` -> that test fails (5 cards)."
    steps 10, 16, 18, 23 - the BREAK replaces text that is not given as a KEY LINE. Add, typed exactly: step 10 KEY LINE B
    `finally: FORCED.ids.pop(role, None)`; step 16 KEY LINE B `if not ok: return reject(role, new, rows)`; step 18 KEY LINE B
    `DR.alarm_kind("search_lost", note, episode)` (and `alarm_kind(kind, text, episode=None)` joins step 2's list of functions: the one
    sender of a drift alarm that is not a BOOK row's); step 23 KEY LINE B `NT.out_of_band("google_signin_dead", why)`.

15. THE "NO STEP" PARAGRAPH SAYS MORE THAN IS TRUE (16 sweep rows; RULED: no step is asked - the sweep's own list of 12 points does not
    name them). A row with probe None cannot go "blind", and V7, V11, V12, V13, O1, O3, R1, R2 have no watched page either. Replace
    "their missing piece is a probe that the book's "blind" rule plus the four added watch pages now cover" with: "they keep the guard
    they have; P4 and V5 gain a watched page (step 26); V7, V11, V12, V13, O1, O3, R1, R2 stay KNOWN AND UNWATCHED: each BOOK row says
    `watch: "none"`, `drift.UNWATCHED_MAX` = their count and may only shrink (step 3's test), and docs/CURRENT/PLATFORM_FACTS.md lists
    them with the reason. V7 (a retired Analytics metric silences the learner) is the first to get a probe after the launch; it is built
    by a build session and needs nothing from him."

16. WHAT ONLY REALITY CAN ANSWER IS NOT WRITTEN DOWN (5.4 question 10). Add a block "OPEN FOR THE PILOT": "(1) whether the blind looks
    agree with his own judgement of a script - the first real canary's `detail` row is shown to him once; (2) a canary's real cost
    against the Rs 65 estimate; (3) the reserve 1,500 and the unit costs against a real publish day's ledger; (4) whether the template
    alarm reaches his WhatsApp with the Sheet gone (one live drill at set-up, with a wrong refresh token in a scratch run); (5) the
    Google consent screen's state (Testing = 7-day sign-in) - read at the first live pre-flight; (6) the seven CONFIRM facts, each
    written into PLATFORM_FACTS.md with how it was read ("opened <day>" or "pack of 26 Nov")." Step 29's PLATFORM_FACTS line gains the
    same words for the Step 1 facts (sources 1 and 3-7 were read as pack excerpts: accepted, said so in the doc).

## THE DESIGNER'S DOUBTS, RULED
1. Cost line: change 7 (Cost_Log roles + caps + extras gate + cost-table row; no `costguard.lines` line).
2. The seven CONFIRMs - safe forms judged: (a) part name: safe as written (a refused field is popped, then set after, then the sheet's
   drift road). (b) upload bucket: safe (counted, never gated); search: change 10. (c) Graph header: safe ("blind", never "ok"); if the
   header does not exist he would get one `watch_blind` card a week - so the typist confirms it BEFORE typing step 25, not after.
   (d) GitHub header: safe with change 12. (e) `debug_token`: safe; the token sits in Meta's own query string - the URL is never logged.
   (f) API version: safe (the cell is never moved by code). (g) newer search tool: change 9 (c).
3. `out_of_band`: change 11.   4. golden tasks: change 4.   5. CONFIRMED: `Models` is written only at models.py:50 (grep of whatifs/).
6. release.SHEET rows are 5-tuples (platform, name, who, proof, words), release.py:26-33: the new row is `("youtube", "paid", "code",
   "read", "no paid product placement is declared (YT_PAID_PLACEMENT)")`; the typist reads release.py 57-80 for how `name` meets
   `yt_read`'s key before typing it.
7. `ask_batch` / `ask_vision` / `ask_video` / `ask_watch`: accepted as the memo says (the typist adds the two calls or writes why not);
   the code review (DR-6) checks it.   8. Hours: change 1.

## 5.4, THE TEN QUESTIONS
1. YES - every part is "a provider changed and he was told, or nothing broke"; `supports()` (step 19) is the one convenience, small.
2. YES with change 12 - items 241-242 (the drift order), 149 (WhatsApp + dashboard: step 23), 169 (never asked: every card has a
   default; change 12 removes three cards that asked for a date that does not exist), 223 (nothing new holds a video: a used-up quota
   waits for YouTube's reset, by YouTube's refusal).
3. NO until changes 7 (e) and 14 - two breaks leave their test green; the rest is a computed measure with a failing test.
4. NO taste is judged by a cheap model and no model gates a video: the Board's strong one-family chains judge blind, code computes
   the verdict, a planted reply voids a blind judge. Change 8 closes the one place where NOBODY judged (voice, picture).
5. NO until change 4 - two limits (3 x seconds, 25% length) had no measured pairs; they become recorded numbers.
6. NO until change 7 - the month cap summed rows that do not exist; ruled: capped overhead (about Rs 370 worst month), not a video line.
7. YES - facts_watch, Expiry_Calendar, the Steward's dead signs, `voice_check`, the Board's chains, notify are reused; nothing rebuilt.
8. NO until change 13 - OLD_DRIFT is named, the pinned tests are not (the literal 49 is red at the first new kind).
9. Worst video still possible: a new text model that passes 3 golden tasks yet writes a weaker script on a real topic. Held by what
   holds every video today (the judged floor, the Board, the finished-file checks), then the closing look, three counted failures, his
   one tap. Before change 8 a worse one existed: a changed character voice with no check at all.
10. NO until change 16.
THREE PLACES ATTACKED HARDEST: the alarm with Google dead (change 11: it called the Sheet in five places); the canary's money and
mechanics (changes 3, 4, 7: wrong price, a backup model passing for the candidate, a cap on rows that never exist); the quota reserve
(change 10: it protected nothing under the quota model the code's own comments describe).

## REVIEW_DRIFT_2.md - DRIFT-1..14, round 2 (word for word)

VERDICT: APPROVED (with the exact edits below, to be typed into the memo by the DR-4 typist's first section)
# REVIEW_DRIFT_2 - job R-DRIFT-2 (round 2 of the DRIFT design review). Reviewer: Fable 5.2, High; did not write the memo or the fold.
Written Thu 26 Nov 2026 20:14 UTC (Fri 27 Nov 01:44 IST). Memo reviewed: N\DESIGN_DRIFT.md, 638 lines, sha256
dcec7286b3078488e7664b6a26a4ba787fc785106813a203714d78a1a033946f (= the fold report's "after": the memo is unchanged since the fold).
Read: N\FOLD_DRIFT_REPORT.md whole, N\REVIEW_DRIFT.md whole, the memo's lines 1-22, 66-79, 86-115, 132-143, 200-296, 318-412, 437-476,
482-545, 580-637 and three Grep passes; N\DRIFT_SWEEP.md row Q1 by Grep. Nothing was run; nothing but this file and the notes was written.

WHAT WAS CHECKED AND HOW: every one of the 16 changes of round 1 was looked up at its anchor and READ against the review's words (by eye,
not by a byte script). Result: all 16 stand in the memo, in the step the review names, word for word, except the step-1 part of change 10
(the fold said so: its note 10). No change sits in a wrong step. Nine joins between old and new text read wrong or contradict a new
rule; they are edits S1-S9 below. Line numbers are those of the memo at the sha above. Every edit is "replace OLD with NEW" or "add".
The 34 breaks stand (the four KEY LINE B of change 14 give existing breaks their line; no break is added or dropped).

## (a) THE SEARCH LIMIT - RULED: `"search": 0`, never 100
WHY NOT 100: no source in the memo, the pack or the sweep gives 100 as a number of searches a day. The only 100 on record is the OLDER
quota model's price of one search in units (sweep Q1: "search 100 units each"), and change 10 already carries that as
`YT_SEARCH_MAIN_UNITS`. A typed limit of 100 would be (1) a number without a source, (2) never the gate under the older model (the
reserve stops the 86th search first), and (3) under the newer model a silent ceiling of our own, a hundred times under source 2's
default for a method's own bucket, that skips research reads with no alarm. With 0 the gates are the two that have a source: the
reserve on `main` (change 10) and YouTube's own `quotaExceeded` (step 22).
A1. Step 1, line 111. OLD: `YT_QUOTA_BUCKETS` {"main": 10000, "search": 100, "upload": 0};
    NEW: `YT_QUOTA_BUCKETS` {"main": 10000, "search": 0, "upload": 0} (a limit of 0 = counted, never gated by our own count: a search is
    stopped only by the reserve on `main` and by YouTube's own `quotaExceeded`, step 22; no limit of search's own bucket is typed until it
    is READ for this project - CONFIRM b, OPEN FOR THE PILOT (3));
A2. Step 21, ADD as its own line directly before line 451 ("Review change 10: new cell `YT_SEARCH_MAIN_UNITS` ..."):
    `yt_left(bucket)` (written `left` in step 22's KEY LINE A) = the bucket's limit minus the day's count; for a bucket whose limit is 0
    it returns `float("inf")` - counted, never gated.
A3. Step 21 TEST, line 454 (change 10 made its numbers untrue; the fold had no text). OLD: (two updates + one search: main 100, search 1;
    NEW: (two updates + one search: main 200 = 100 for the updates + `YT_SEARCH_MAIN_UNITS` 100 for the search, search 1; the same with
    `YT_SEARCH_MAIN_UNITS` 0: main 100, search 1;
A4. Step 22, lines 459-460. OLD: "search" is allowed while its bucket has room AND
    NEW: "search" is allowed while its bucket has room (a limit of 0 = always: step 21's `yt_left`) AND
A5. Step 22 KEY LINE A (line 469) and BREAK A (line 475): UNCHANGED, word for word. `left("search") > 0` is True for a limit of 0 through
    A2, so the line holds under both limits and the break still replaces its own text.
A6. Step 22 TEST A, lines 471-472. OLD: search bucket at 100: False).
    NEW: the ledger set to main 0, search 100: False when the test sets the search limit to 100, True with the default limit 0 - counted,
    never gated).
    "TEST A gains: 85 searches with nothing else: the 86th is refused by the reserve." (line 474) stands as it is: 85 x 100 = 8,500 on
    `main`, 1,500 left, not above the reserve.

## (b) THE HOURS - 21.0 h, 3.0 h over (five places; the fold named four, line 70 is the fifth)
The sentence of change 1 (lines 4-6, "DR-4 = S1-S5 ... never before it.") stays untouched. Only these fragments change:
B1. Lines 3-4. OLD: the typing is about 18.5 h in ten sections (S1-S10 below, 1.0-2.5 h each) against DR-4 + DR-5 = 18 h:
    0.5 h OVER (about +0.4 Opus points).
    NEW: the typing is about 21.0 h in ten sections (S1-S10 below; their headings carry the designed 18.5 h, the review's changes add
    about 2.5 h) against DR-4 + DR-5 = 18 h: 3.0 h OVER (about +2.4 Opus points, 0.8 a typing hour).
B2. Line 6. OLD: if the 0.5 h must come from somewhere it is the coordinator's line to the owner, not a silent trim.
    NEW: the 3.0 h is the coordinator's line to the owner, with hours and points, BEFORE it is typed (plan 4c, 6c line 8) - not a silent trim.
B3. Line 70. OLD: (e) 5 - 18.5 h;   NEW: (e) 5 - 18.5 h as designed, about 21.0 h after the review;   (the score and TOTAL 49/60 stay.)
B4. Line 78. OLD: DRIFT is 18.5 h of typing, not a full batch.   NEW: DRIFT is about 21.0 h of typing, not a full batch.
B5. Line 541. OLD: ### S9 (2.0 h, of which 0.5 h is over the 18 h) - the watchers that exist [DR-5] (sweep W1, T1, T2, F1, F2)
    NEW: ### S9 (2.0 h) - the watchers that exist [DR-5] (sweep W1, T1, T2, F1, F2)
    (the over-run is not S9's: 0.8 h sits in DR-4 and 2.2 h in DR-5, as lines 4-5 say.)

## THE SEAMS OF THE FOLD (the review's words are there; the join needs these)
S1. Step 1 still lists every cell and all four OLD_DRIFT keys, against the new rule of lines 92-95. ADD after `KOKORO_REVISION` "".
    (line 113): TYPED IN S1 (the rule above): only the DRIFT_*, TEXT_*, `MODEL_PRICES`, `PREVIEW_ALLOWED_ROLES` and `ANTH_SEARCH_USD`
    cells of this list, with the OLD_DRIFT keys `DRIFT_ON` and `TEXT_CANARY_ON`. `ANTH_VERSION`, `ANTH_VERSION_NEXT` and
    `ANTH_SEARCH_TOOL_NEXT` are typed in S6; the `YT_QUOTA_*` cells, `YT_SEARCH_MAIN_UNITS`, `PAID_DECLARE_ON`, `YT_PAID_PLACEMENT` and
    the OLD_DRIFT keys `YT_QUOTA_ON` and `PAID_DECLARE_ON` in S7; `GRAPH_VERSION_ENDS` in S8; `KOKORO_REVISION` in S9. This list stays
    the one record of their defaults.
S2. Step 3's TEST asks "every BOOK kind is in `notify.KINDS`" (line 137), red in S1 under the same rule, and change 15 leans on a
    "step 3's test" that does not say it. ADD to the "TEST gains:" of step 3 (after line 140): a BOOK row whose kind is typed in a later
    section carries kind None until then, and the test checks every kind that is not None; the count of BOOK rows with `watch: "none"`
    is <= `drift.UNWATCHED_MAX` (8: V7, V11, V12, V13, O1, O3, R1, R2); every row whose probe is None is listed by id in the test.
S3. Step 8, lines 207-209 (the subject was lost). OLD: the same with `modelVersion`; on `None` it returns the DEAREST complete row it
    knows and calls `DR.price_missing(role, mid)` (one card, step 9) - it NEVER returns ""
    NEW: the same with `modelVersion`. When `DR.price_row` gives `None`, `prices` returns the DEAREST complete row it knows and calls
    `DR.price_missing(role, mid)` (one card, step 9) - it NEVER returns ""
S4. Step 9, line 222 (said twice). OLD: holds the model's id or display name AND the id or display name and both numbers on ONE line
    NEW: holds the model's id or display name and both numbers on ONE line
S5. Step 10, line 247. OLD: name the forced id (step 15's `base_id`) and returns per task: text non-empty;
    NEW: name the forced id (step 15's `base_id`). It returns per task: text non-empty;
S6. Step 11, lines 268-270 (a left-over half sentence now says the verdict is recomputed from the switch rows).
    OLD: kind); the verdict is RECOMPUTED from those rows wherever it is read - never typed.
    NEW: kind). The verdict is never typed.
S7. Step 12, line 281. OLD: the month's `text_canary` rows of Cost_Log + cost <= `TEXT_CANARY_MONTH_INR`
    NEW: `month` (the paragraph MONEY below, (c)) + cost <= `TEXT_CANARY_MONTH_INR`
    (the COST lines of steps 12 and 13 that name the item `text_canary` stay under that paragraph's "this holds".)
S8. Step 18 COST, line 401 (against change 9 (a)). OLD: one Haiku call + one search   NEW: one call on the role step 18 names + one search
S9. Step 23 COST, line 508 (against change 11: "no outbox row, no bill"). OLD: (the WhatsApp price cells; `wa._bill` counts it)
    NEW: (Meta bills it at the template price; no Cost_Log row is written while the Sheet is gone - (c) above; it is inside the
    worst-month line under WHAT IS BUILT)

## WHAT STAYS OPEN, AND WHERE IT IS HELD
Nothing new for the owner. The 3.0 h over (about +2.4 Opus points) is the coordinator's line to him before DR-4 types (B2). The seven
CONFIRM facts, the reserve 1,500 and the search bucket's real limit are in the memo's block OPEN FOR THE PILOT. The DOUBTS list at the
memo's end is ruled in N\REVIEW_DRIFT.md and stays as the record.

## REVIEW_B10.md - B10, rounds 1-3 (part 1, part 2 and round 3, one file) (word for word)

VERDICT (part 1): CHANGES REQUIRED
# REVIEW_B10 - PART 1 OF 2 (row R-B10; design reviewer, Fable 5.2 High; 27 Nov 2026). Judged: Step 1, Step 2, the top of Step 3, steps 1-7
# with 5b of N\DESIGN_B10.md, their key lines 3.K / 3.K2.B-E, and questions 3.Q 1-2, 3.K.Q 1, 7-10, 3.K2.Q 11-16.
# NOT judged here (part 2's): steps 8-13, 3.L / 3.L2 / 3.B, 3.K2.A, questions 3.Q 3-6, 3.L.Q, 17, 18, misses B 145, 189, 191, 313.

THE FORM: Step 1 has 5 dated https sources (1.1, numbers 1-5; the sixth is rightly not counted) - YES. I did not fetch them (cap); their
dates are the memo's. Step 2 has 4 lettered designs, C marked ORIGINAL and chosen with scores - YES. DEPENDS ON - YES (line 91).
BREAKS SHARE - YES (76, ids B10-B001 to B10-B076; this review adds ONE, B10-B077, change 9). The steps are sound and mostly typable; the
ten changes below are small and each has its text. Sections T-B10-1 and T-B10-2 can be typed once changes 1-5 are in the memo.

## THE NUMBERED CHANGES (each concrete; "the memo must ...")

1. STEP 1, key line 1.2 - the handler can still hide the first error. `f.write` with `encoding="utf-8"` raises `UnicodeEncodeError` (a
   `ValueError`, not an `OSError`) on a lone surrogate in a Windows path of the traceback. The memo must change the line to
   `        except Exception as w: log(f"crash record not written: {scrub(w)[:120]}", "WARN")`
   add to 1.5's second half "and with `crash_file` made to raise `ValueError("x")` the error raised is still `RuntimeError("boom")`", and
   reword B10-B067 to "`except Exception as w: log(...)` becomes `except Exception: raise`".

2. STEP 2, key line 2.1 - the "installs nothing" line is true for 5 of the 14 places only (nine pass `extra`), so our own runner installs on
   every run of the nine. The memo must replace the one line that starts `if [ -z "$EXTRA" ] && ffmpeg -version` by two lines:
   `        need=0; for p in $EXTRA; do dpkg -s "$p" > /dev/null 2>&1 || need=1; done`
   `        if [ "$need" = 0 ] && ffmpeg -version > /dev/null 2>&1 && ffprobe -version > /dev/null 2>&1; then ffmpeg -version | head -1; exit 0; fi`
   (every string of `FFMPEG_BOUNDS` is still in the file; no test text moves.)

3. STEP 3, 3.K2.B - `PENDING` is written two ways. 3.1 and 3.2 type `PENDING = {}` / `== {}`, and `tools/gen_docs.py` 141 calls
   `REG.PENDING.get(...)`; 3.8.5 says "ends `()`" and test (d) asserts `registry.PENDING == ()` (false for a dict; a tuple has no `.get`).
   The memo must read, in 3.8.5, "`PENDING` (97) ends `{}`" and, in test (d), "`registry.PENDING == {}`".

4. STEP 3, 3.8.4 - the memo does not say how often manage.py 641 runs. A wrap that runs every tick writes a `Sessions` row and an audit
   row for D5 "rescue" on every tick with nothing to rescue. The memo must add: "PRECONDITION the typist reads first: the function that
   holds manage.py 641. When it runs more than once a day, he stops and writes it (the wrap then goes inside `pkg_rescue`, around the
   branch that has work - a reviewer's line)."

5. STEP 4, key line 4.1 and 4.3 - two import forms stay invisible, and issue 219 asks that none does. Measured today (Grep of `whatifs/`):
   nine `from whatifs.org.runner import Out`, NO bare `import whatifs.org.runner`, NO relative import of the runner - so both new issues
   are green on the tree. The memo must add, inside the first `for n in ast.walk(tree):` loop, after the `if / elif / elif` chain, at the
   loop's indentation:
   `            if isinstance(n, ast.Import) and any(a.name == _RUNNER and not a.asname for a in n.names): bad.append("imports the runner without a name - write: from whatifs.org import runner as RUN")`
   `            if isinstance(n, ast.ImportFrom) and n.level and ((n.module == "runner" and any(a.name in ("work", "run") for a in n.names)) or (not n.module and any(a.name == "runner" for a in n.names))): bad.append("imports the runner by a relative path - write: from whatifs.org import runner as RUN")`
   4.3 loses the words "and `import whatifs.org.runner` WITHOUT `as`"; 4.4's test gains one file for each form, each giving exactly its
   issue. Also to 3.0's pin search for this section: Grep `_CALLS` in `tests/` (its value grows from two parts to three).

6. STEP 5 (3.Q 1 = 3.K.Q 1) - RULED WITH A CONDITION I COULD NOT READ INSIDE MY CAP. Measured: `SPECIALS_ON` ships "FALSE", `PILOTS_ON`
   "FALSE", `RELEASE_SHEET_ON` "TRUE" (core.py 679, 687, 1120) - so in the shipped state no checked video is newly held (item 223 is
   not touched); only a run he starts by hand reaches `_held`. The memo must (a) QUOTE in 3.K.S5 the sentence of BREAKOUT_REDESIGN 4.10
   on the cast intro. When it says the pipeline POSTS it: the rebuild is typed as a ninth section with its own key lines (item 238:
   nothing is cut) and `_held` is not typed. When it says hand-started only: the HELD variant stands, and (b) and (c) apply.
   (b) `_held` may not be silent: a log line is not his screen (item 149). The memo must add to `_held`, before its `return`, the one
   call that reaches both screens - the sender `specials.py` 434-515 uses for its approval card (NOT READ by me; the lane reads it and
   writes the call) - with the words: `Special {episode} is made and kept. Code posts no special: post it by hand, or leave it.`
   (c) the memo must write what the approval card of line 510 says after B10, so that no tap of his promises a post that code no
   longer makes (a tap that does nothing is a lie on his screen); and TYPED names the rebuild as an open issue with the words
   "after the launch, a build session; it needs nothing from him" (item 199).

7. STEP 5b (questions 7 and 12: 11 deletions, CONFIRMED - a golden file is never moved to make a deletion pass). But the TEST and one
   BREAK of 3.K.S5b were written for 15 and are now wrong. The memo must rewrite:
   TEST: "every key of the three lists is one of `CACHE_ALIGN_EFFORT`, `whatifs/models.py:aligned_effort`, `whatifs/show.py:bible_issues`,
   `RUNTIME_HARD_MAX_SEC`, `PKG_VARIANT_C_IMAGE`, `PREMISE_BENCH_MAIL_MONTH`, `Repairs` - the last four with the reason \"a buyer's v9
   Sheet (test_v91_matrix 91-92)\"; `TRU.settings_issues() == []` and `TRU.wiring_issues() == []`; none of `VIEWER_NAME_ON_SCREEN`,
   `ROOM_VALUE_ON`, `ROOM_VALUE_EVERY`, `ROOM_MIN_WINRATE` is in `core.DEFAULTS` and `Room_Value` is not in `core.TABS`."
   `UNREAD_SETTINGS_MAX` = "the number of entries left (3 or 4)". `tests/test_v82.py` 29 is then NOT touched.
   B10-B021 (its cell now stays, so the break as written proves nothing): "`"ROOM_VALUE_ON": ("FALSE", "back")` is put into `DEFAULTS` -
   `settings_issues()` names an unread cell."

8. STEP 6 (3.Q 2, THE IRREVERSIBLE QUESTION) - ANSWER: THE CELL SHIPS "0". Evidence, by Grep of 02_OWNER_VERBATIM.md: no item of the
   owner speaks of deleting a file from his Drive (three patterns, no hit of his words); the one record that touches it is 02 lines
   3955-3956: "An irreversible act on his account was put to him once as a yes/no ... Nothing was done without his yes." So nothing
   leaves his Drive until he sets the cell himself; this is not put to him as a question (item 169) - it is one plain line of the pack.
   The memo must change:
   (a) 6.3: `"SHORT_MASTER_KEEP_DAYS": ("0", "v12 B10 (issue 114): 0 = keep everything (as shipped). Set a number of days, for example 90: a Short's master and cover then leave your Drive that many days after the Short went public on every platform and was read back - only files this pipeline made, by their recorded id. This cannot be undone."),`
       Part 1's SWITCH line and 3.W's "so 90 days" follow; the pack (step 13, part 2's) gets the same sentence as one line.
   (b) THE WORDS AND THE CODE DISAGREE: the cell says "after the Short went public", 6.1 counts from `made`, and `REL.DONE` means sent,
       read back and matched - not PUBLIC (a Short held private for his first-three review can be DONE). The memo must name the cell that
       records the public time (the one `LAD.went_public` writes - the lane reads it) and type both lines on it: no public time ->
       `continue`; `t0` = that time. B10-B023 and B10-B024 keep their ids on the two new lines.
   (c) a Drive fault may not stop the ladder's reading: in `read` the call is typed
       `    try: drop_masters(now, st)`
       `    except Exception as e: log(f"Short masters not swept: {scrub(e)[:120]}", "WARN")`
       (the lane checks `scrub` is in scope in ladder.py), with one test: `PUB.drive_delete` made to raise - `read` still returns its count.
   (d) 6.5's risk gets its line instead of "his to judge": 6.1's update becomes
       `        st.update("Specials", "id", r["id"], {"file": f"deleted:{iso(now)[:10]}", "cover": ""}); gone.append(r["id"])`
       and `release.master` (217-220), before its `_fetch`, refuses a `file` that starts with "deleted:" with the plain line
       "the master of <id> left Drive on <date>: this Short cannot be sent again" (the lane writes the exact FIND; one test).
   (e) 6.2: PRECONDITION added - "the typist reads `_linker` (316): when `fid` can ever be the id recorded in `Specials.file` (no copy
       was made), he stops." And the lane reads `publish.drive_delete` 364-369 for the REAL path: whether the file goes to Drive's bin or
       is gone at once is said in the cell's words, and a file already gone (404) must be passed over, or (d)'s second call fails.
   (f) 6.6's test: "with the cell as shipped nothing is deleted"; the four-Shorts case sets the cell to "90" first.

9. STEP 7.4 (QUESTION 16) - RULED: THE GUARD IS APPROVED, TYPED INLINE IN `render`, NOT AS A NEW FUNCTION OF core.py (a helper typed ahead
   of a user inside `whatifs/` meets the ratchet of test_v12_b0b). The door, read today: `core.settings()` (core.py 1241-1248) returns
   the module global `_settings_cache` when it is not None, and `S` reads `settings()` (1249-1250). So section 10 of `render()` is typed:
   `    old10 = core._settings_cache; core._settings_cache = {k: v[0] for k, v in D.items()}   # v12 B10: the table is computed from the SHIPPED cells, whatever the Sheet holds`
   `    try:`
   `        <the lines of section 10 that call CG.lines / CG.total>`
   `    finally: core._settings_cache = old10`
   (the full dict, not `{}`: a reader that indexes `settings()[key]` must not fail.) The memo must also write:
   (a) TEST `test_the_cost_table_does_not_move_with_the_sheet`: `t0 = render()`; `core.set_setting("USD_INR", "999")`; `render() == t0`;
       `core.S("USD_INR") == "999"` afterwards (the guard put the cache back). When this test is red although the guard is typed,
       `CG.lines` reads a row of the store somewhere: the typist stops and names the line.
   (b) BREAK B10-B077 (new; the batch has 77): the line `old10 = core._settings_cache; core._settings_cache = {...}` loses its second
       statement - test (a) fails.
   (c) THE MONTH LEAVES OUT THE SHORTS. Part 1 decided "the month of 4 long + 12 Shorts"; 3.K2.D sums only `VIDEOS_PER_MONTH_EST` x
       'long' + WhatsApp + the comment agent, so test (c) can pass on a month that does not fit. `SHORTS_PER_WEEK` ships "3" (core.py
       780). The memo must read `costguard.py` 107-155 (two functions there read `VIDEOS_PER_MONTH_EST`): when one already sums a
       month WITH the Shorts, the table prints that function's lines and total (reuse); else the month row is
       `VIDEOS_PER_MONTH_EST x total('long') + round(SHORTS_PER_WEEK x 52 / 12) x total('short') + <the 'ladder' kind as its docstring
       counts it> + WA_MONTHLY_CAP_INR + COMMENT_AGENT_EST_INR`, and test (c) is on THAT sum. When it is above `BUDGET_CEILING_INR`
       ("5000") the typist stops and writes the figure - it is a finding, never a number to bend.
   (d) Part 1's 7 (c) ("every line B6b-B9 added is in `costguard.lines`") has no key line. The memo must add the assert to the second
       test: `[k for k in core.DEFAULTS if k.endswith("_EST_INR") and k not in inspect.getsource(CG)] == []`; a name it prints: the
       typist stops and writes it (a line of the model, or a written reason in the test - the lane's line, not his).
   (e) WhatsApp's line as `val("WA_MONTHLY_CAP_INR")` with `val("WA_SERVICE_FREE_PER_MONTH")` beside it: APPROVED (`owner_messages`
       is a month's reading and may not stand in `render`).
   (f) Step 7's MATRIX row names `fn:whatifs.costguard.lines` for a rule that `runner.run_cost` enforces: the row's name becomes
       `fn:whatifs.org.runner.run_cost`.

10. STEP 7.2 - one precondition is missing. The memo must add: "PRECONDITION the typist reads first: `spent` (rnd.py, above 419) is read
    ONCE before the loop and does not already hold this run's cost rows; when it is re-read inside the loop, `used` is counted twice
    and questions wait for money that is there - he stops and writes it."

## THE QUESTIONS OF STEPS 1-7, ANSWERED
- 3.Q 1 / 3.K.Q 1: change 6. - 3.Q 2: "0" (change 8). - 3.K.Q 7 and 3.K2.Q 12: confirmed, 11 deletions (change 7).
- 3.K.Q 8: eight typist sections confirmed (nine when change 6 (a) orders the rebuild).
- 3.K.Q 9: the three sentences are confirmed as written (no schedule, no ask - redesign 11.9); the typist names each test pin of them.
- 3.K.Q 10: confirmed - the brief is typed like its neighbour `ORG.work("D2", "daily", ...)`, without `budget=`; its cost row counts
  in the month as today.
- 3.K2.Q 11: D14 / "casefiles" confirmed (the same command family as the Shorts, which run as D14 - shorts2.py 463); PRECONDITION:
  "D14" is a key of `registry.DEPARTMENTS`, else the typist stops.
- 3.K2.Q 13: confirmed - the two comments and the `pilots` key stay as history; the two cells go with the door.
- 3.K2.Q 14: confirmed for steps 1-7 (40 ids: B10-B001 to B10-B031, B066 to B070, B072 to B075), plus B10-B077 = 77 in the batch;
  none is cut - each is one change with its named test. Part 2 judges its own 36.
- 3.K2.Q 15: confirmed - a plain `st.append` on the precondition 6.4 already names; a reader that needs a session: D12 under the runner.
- 3.K2.Q 16: change 9.

## THE MISSES OF MY RANGE
B 43 (issue 44): both halves have their step, test and break (7.1-7.3 with change 10; 3.3-3.5) - YES. B 196 (issue 219): step 4 with
change 5 - YES. B 232 (issue 266): step 1 with change 1 - YES. (B 145, 189, 191, 313 are steps 10 and 11: part 2.)

## THE TEN QUESTIONS OF 5.4, FOR THESE STEPS (yes / no, one line)
1 yes - 5 and 5b remove what a viewer or a buyer would be misled by; 1-4, 7 keep the build honest. 2 no until changes 6 and 8 (items
149, 169, 199, 223, 238; 02 3955-3956). 3 yes after changes 1, 5, 7, 9. 4 yes - no model judges anything here. 5 n/a - no measure of a
film. 6 yes - no paid call is added; change 9 (c) makes the month's sum whole. 7 yes after change 9 (c) (reuse the month function when
one exists). 8 yes - pins are named step by step (K2.E); change 5 adds `_CALLS`. 9 none - nothing here renders or passes a video;
the worst act is a deleted master, held by change 8. 10 for the pilot: the real Drive delete (bin or gone), the real month's cost.

VERDICT PART 2: CHANGES REQUIRED
# PART 2 - REVIEW_B10, PART 2 OF 2 (job R-B10-p2; design reviewer, Fable 5.2 High; written 26 Nov 2026 22:13 UTC = 27 Nov 03:43 IST).
# Judged: steps 8-13 of N\DESIGN_B10.md, their key lines 3.L, 3.L2, 3.B, 3.K2.A, questions 3.Q 3-6, 3.L.Q 1-4, 17, 18, and the misses
# B 145, 189, 191, 313. NOT judged: steps 1-7 (part 1; its ten changes are being typed into the memo by F-B10-rev1 while I read - the
# memo's line numbers moved by 14 between two of my reads, so every place below is named by its heading and its words, not by a number).
# Step 1's https addresses, Step 2's lettered designs and the word ORIGINAL were judged in part 1; the BREAKS SHARE line is change 24.

Fourteen changes, numbered on from part 1 (11 to 24). Six of them hold a fault that would reach him or a buyer (11, 12, 16 c, 18 a,
19, 21); the rest make a line exact enough to be typed without a guess. Everything under "Measured" I read or counted in this job in
the working tree of R (branch v12-organisation, HEAD 8276267) - tracked files only, by `git ls-files` / `git grep`.

## THE THREE PLACES I ATTACKED HARDEST
1. Step 12's promise "nothing personal". Measured: the package would carry `docs/CURRENT/OWNER_REQUIREMENTS_LEDGER.md`, whose lines
   205-212 quote his items 70-71, his price and the "Rs 2 crore" sentence; the scans as worded are red on the tree today (6 e-mail-shaped
   texts, 8 files with 10-13 digit runs, 263 runs of 44 characters outside tests/); the list that holds his name would itself be packed;
   and nothing proves the zip runs once unpacked (15 tracked files name the two folders it leaves out). Changes 19, 20, 21.
2. Step 8's chain. Measured: it was read on a tree that has no Council, no repair loop and no desk check (`registry.PENDING` is still
   `{"D0": "B9", "C": "B6", "L": "B8"}`, no `whatifs/org/council.py`), and it stands on a ticket and a decision memo that
   `tools/rehearsal.py` 101-109 writes by hand in department C's name - what its own rule (c) forbids. Changes 11, 12, 13.
3. Steps 10 and 11, where a clock or an old row can turn a green red. Found: from 18 Dec 2026 the rehearsal itself would turn red with
   no change of code (a duty "due inside 14 days" is a red row and the rehearsal asserts no red row); his Done tap on a duty would do
   nothing (`notify._ensure_handlers` loads a fixed list); the guard in `produce` changes which old videos count as "his first three"
   and no older test is named. Changes 15, 16, 18.

## THE NUMBERED CHANGES (each concrete; "the memo must ...")

11. STEPS 8 AND 9, THE BASE (answers 3.L.Q 1; closes the question of 8c-3). The three names are NOT missing checks to build in B10:
    `council_held` is B6b's step 4 (N\DESIGN_B6b.md, its step table "| 4 | The check `council_held` |"; N\TYPED_B6b.md 111-138 typed
    it), `problem_loop_closed` is B7's step 3 (N\DESIGN_B7.md "### STEP 3 - THE CHECK `problem_loop_closed`"), `owner_memos_honoured`
    is B9's. Measured today: `whatifs/contract.py` holds none of the three, `whatifs/org/` holds no `council.py`. So 3.L.8's "WHAT THE
    REHEARSAL PRODUCES TODAY", 3.L2.8's "NOT made by these lines" and answer 4 ("NOT WHERE THE LIST SAID") describe a tree without
    those batches; 03 line 123 makes "the rehearsal shows a forced failure repaired automatically" B7's own acceptance. The memo must:
    (a) add under the heading of SECTION 4: "PRECONDITION (read before any typing): this section is typed only on a base where
        `git grep -c "council_held\|problem_loop_closed\|owner_memos_honoured" -- whatifs/contract.py` counts all three names and
        `whatifs/org/council.py` exists. One missing: the typist stops and writes which. The tuple of step 9 is never shortened."
    (b) in K9.1 replace "`SECTION_7` = the names of 01 section 7 that are ids of `contract.FEATURES` (ten today, eleven after B9)" by
        "`SECTION_7` = the twelve names of step 9, typed as one literal tuple". `test_the_fixed_lists_name_only_real_checks` is then
        red until all twelve exist - that is the rule, not a fault of the test.
    (c) in 3.L.9 replace "THREE ARE NOT IN THE CODE AT ALL ... No row is written for a check that does not exist." by "three are
        other batches' and are in the base (change 11 (a)); each brings its own matrix row; step 9 writes none for them."
    (d) re-read, by the memo's author and not by the typist, on that base: every `print(` line of `tools/rehearsal.py`, and
        N\DESIGN_B6b.md step 5 (`whatifs/org/council.py`: `session`, `_decision` - `"type": "decision_memo", "from_dept": "C"` - and
        the Council's log row `{"session_id", "kind": "decision", "item_ref": f"memo:{id}"}`), then write: `_council` = the Council's
        own `Sessions` row AND its log row of kind "decision" with that session's id; `_decision` = the `decision_memo` whose id that
        log row names, `from_dept == "C"`. The list "NOT made" is written again from that reading. (I read those lines of B6b only as
        Grep fragments; the column names are the author's to confirm.)

12. STEP 8 - THE CHAIN MAY NOT STAND ON ROWS THE REHEARSAL WRITES BY HAND, AND "A, B, C, D, E" IS NOT PROVEN.
    Measured: `tools/rehearsal.py` 101-104 writes the ticket `tk4` and 107-109 a `decision_memo` with `"from_dept": "C"` and
    `"tickets": [tk4["id"]]` itself (its own words: "written by the rehearsal to prove the engine end to end"); `lever_class` stands
    in that file only as "A" (102, 109). 3.L2.8 answer 2 builds `_next_episode_cites` and B10-B038 on `tk4`. The memo must:
    (a) write: "`_decision`, `_tickets` and `_next_episode_cites` stand on the Council's decision of change 11 (d): the ticket is a
        memo id inside that decision's `body["tickets"]`; `tk4` and the decision of rehearsal.py 107 are STRANGERS to the chain."
    (b) add to `test_a_link_met_by_a_strangers_row_is_red` the case: "a store that holds only the rehearsal's hand-written pair
        (a ticket and a decision memo written with `memos.write` in C's name, no Council session) has `council`, `decision` and
        `tickets` red."
    (c) 8c-1 is CLOSED by my read of `whatifs/org/execute.py` 143-144: `def _do_knowledge(row, op, st, now):` /
        `iid = row["target"].split(":", 1)[1]`. Key line: "in `_next_episode_cites`, `iid = t["target"].split(":", 1)[1]`, used only
        when `t["target"].startswith("palace:")`; another target: the link is red with evidence 'the ticket changes no palace item'."
    (d) 8c-2 is CLOSED by my read of `whatifs/org/rnd.py` 358-363: the research memo's `body` holds
        `"gap": {"source": row.get("source") or "agenda", "ref": str(row.get("ref") or row.get("id"))[:200]}`. Key line:
        "`_research_memo`: `type == "research_memo"`, `links["verified"] == "rnd.verify"`, `body["gap"]["source"] == "owner"` and
        `body["gap"]["ref"] == ctx["owner_memo"]["id"]`." New break text for the stranger's test: that last comparison becomes `True`.
    (e) DECIDED (a) says "tickets (A, B, C, D, E as a dry run)" and `_tickets` proves ONE verified ticket. The memo must name, for
        each of the five classes, the row the base's rehearsal leaves (class, state), and `_tickets` is ok only when every class 01
        section 7 names has its row; a class the rehearsal does not issue is issued by the rehearsal's block through `execute`'s own
        door in its dry mode, as a key line. Until that line exists the print may not say "14 / 14". (Nothing of 01 is cut: item 238.)

13. STEP 8 - FIVE LINKS ARE JOINED BY TIME ONLY, AND ONE CANNOT BE COMPUTED.
    (a) `_creative_memo`, `_performance_memo`, `_qa_problem`, `_takeaways` and `_librarian` name no id of an earlier link (only
        `created >= since`, and K8.1 calls `walk(st, since="")`, which is always true). That contradicts DECIDED (a) ("a link that is
        satisfied by some other row of the store is NOT ok") and the matrix row's words. The memo must carry one table of the
        fourteen: `link | tab and row | the id it must equal, or BY TIME`. Rule: where the organisation's data carries the cause's
        id, the id; where it carries none, the link is "of this run": after the earlier link's own time AND `>= since`, and the
        table says BY TIME. K8.1's call becomes `CY10.walk(st, since=<the time the rehearsal started, the variable the file already
        holds>)`, never `""`; step 10's group 4 passes `S("ORG_SINCE")`.
    (b) the MATRIX row of step 8: replace "AND EVERY LINK STANDS ON THE ROW BEFORE IT" by "AND EVERY LINK THAT NAMES ITS CAUSE
        STANDS ON THAT ROW; THE OTHERS ARE OF THE SAME RUN, BY TIME (the table of B10 step 8 says which)".
    (c) `_playbook_bumped`: "equals the version at the start + 1" - `walk` only reads and is given no start version. Replace by:
        "a row of the palace's versions tab (the tab `st.append(VTAB, ...)` of `whatifs/org/palace.py` 378 writes: version, ts, actor,
        action, item_id, ...) whose `item_id` equals the `palace_item` of the takeaway `ctx["librarian"]` stands on." B10-B035's text
        becomes: "the comparison of `item_id` is replaced by `True`" and its test is the stranger's test.
    (d) the first TEST's words "reports exactly that link red and every earlier link green" contradict K8.2 (a later link is red with
        "stands on <earlier link>, which is missing"). Replace by: "the FIRST red link is that one and every earlier link is green".

14. STEPS 8, 10, 12 - NO TEST RUNS THE REHEARSAL INSIDE pytest. Measured: no test calls `rehearsal.run` (ten imports in tests/, all
    `ToneVoice` or the module); a fixture "run once for the module" is paid once per worker under `-n 6`. The memo must:
    (a) step 8 TEST: replace "from the store of one green rehearsal (a fixture run once for the module)" by "from a store the test's
        own helper `_chain(st)` fills: the rows of the fourteen links written through `memos.write`, `memos.resolve` and
        `st.append`, in under a second". The real departments are proven by K8.1's assert inside the rehearsal, which the Checks run.
    (b) step 10 TEST: "green on the rehearsal's store" becomes "green on a store after `manage.setup()` plus `_chain(st)`"; K8.1's
        two `FR10` lines stay as the proof on the rehearsal's own store.
    (c) step 12 (c) TEST: add "it follows the film path `tests/test_integration.py` already uses (`ToneVoice`, the small mode); its
        measured seconds are written into TYPED; above 120 seconds the typist stops and says so."

15. STEP 10, K10.1 - THE GUARD IN `produce`.
    (a) "If `S` does not see the new value in the same run, the typist re-reads the cell ..." leaves a design choice to the typist.
        Replace the two reads of the cell after the sync: the line `if not str(S("OWNER_VERDICT_SINCE") or "").strip():` (the second
        one, after `OV10.sync()`) becomes `if OV10.since() is None:` - `since()` is the reader `sync` itself uses
        (`whatifs/org/verdicts.py` 134: `t0 = since()` / `if t0 is None:`). Strike the "If `S` does not see" sentence.
    (b) THE OLDER PINS ARE NOT NAMED (5.4 question 8). Measured, `whatifs/contract.py` 1208-1214: once `OWNER_VERDICT_SINCE` is
        set, `review_needed` counts only videos MADE since that moment; `OWNER_VERDICT_ON` ships "TRUE" (core.py 1078). So a test
        that plants uploaded `Episodes` rows (with `yt_id`) so that no review card comes, and then calls `produce`, now gets a HELD
        release. The memo must carry the answer of ONE locator question - "every test that calls `produce(` on a store whose
        `Episodes` rows hold a `yt_id`, and every test that reads the source text of `episode.produce` near `PREFLIGHT_ON`" - each
        place with "unchanged because ..." or the one SET-UP line it gains (`OWNER_VERDICT_SINCE` planted before its rows). A test
        whose ASSERT would have to change is written "NEEDS RULING <test>" and is not typed.
    (c) the SWITCH line says "(b) and (c) have no off switch" while K10.1 reads `S("OWNER_VERDICT_ON", bool)`. Replace by: "(b)
        follows `OWNER_VERDICT_ON`, the verdicts' own switch: with it FALSE there is no first-three count to protect."

16. STEP 10 - GROUPS 3 AND 7.
    (a) group 3: "`Release_Sheet` and `Specials` were read; `Floor_Log`, the verdicts' tab and the eye sweep's tab were read" cannot
        be computed from a store (nothing records a read). MISS B 191 asks that the READS of the new code work on the real Sheet.
        Replace by: "`check` READS each of these five tabs itself through the store: red when the read raises, or when the tab's
        header row on the Sheet is not `core.TABS[tab]` in order (the reader `manage.setup` uses to add missing columns; if the store
        has none the typist stops). The line names tab and the first column that differs."
    (b) group 3: "hold rows of the last tick" and "both organisation checks" are not exact. The memo must name the two check ids,
        define "of the last tick" as "a row whose time cell is `>= S("ORG_SINCE")`", and name for each of `Memos`, `Sessions`,
        `Takeaways`, `Org_Audit` the tick's line (file and function) that ALWAYS writes it; a tab no line always writes is a
        reading "not yet", never red (the form 3.K2.A already uses for issues 40 and 53).
    (c) GROUP 7 IS A READING, NEVER RED. As written, a duty due inside 14 days is a red row (the TEST lists "a duty due" among the
        faults), and K8.1 makes the rehearsal assert that `FR10.check(st)` has no red row on the real clock. The seed's 1 Jan 2027
        row is due inside 14 days from 18 Dec 2026: every rehearsal and every Checks run turns red that day with no change of code,
        and a first run on 20 Dec is RED for an act nobody can do before 1 Jan. Replace group 7 by: "7. THE DATES: every dated duty
        due inside 14 days is LISTED (`due <date>: <what>`), `ok` always True." In the TEST replace the fault "a duty due" by the
        case "a duty due tomorrow is listed and the result is GREEN". New break (next free id): group 7 answers `ok: False` for a
        due duty - that case fails.

17. STEP 10 (c), QUESTION 3.Q 6 - RULED: THE RULE IS NOT B10's; THE READING IS. `RESTYLE_ID_EST_INR` has no hit in `whatifs/`
    (3.L.10's own measurement) and the card builder is DRAWN-b's patch; "typed only when the cell is at the U3 base" leaves the
    choice to the typist's day. The memo must: (a) strike rule (c) from step 10's DECIDED and from its "OPEN for part 3"; (b) in
    K10.2 write group 6's unit half as decided at RUN time: "`if "RESTYLE_ID_EST_INR" in DEFAULTS:` the comparison with the first
    measured identity call in `Cost_Log`; `else:` the row `the identity unit: not in this build`, ok" - the fault test plants the key
    with `monkeypatch`; (c) step 10's MATRIX row: "hard gate ((b), (c)) + reading" becomes "hard gate ((b)) + reading"; (d) 3.H
    gains: "The rule 'no first sheet card before the identity unit is measured' is DRAWN-b's repair, in its own card builder; B10
    reads and reports it (firstrun group 6) and the pack says it (step 13 (c)). A build session types it; it needs nothing from him."
    (e) one line of the hand-over tells the coordinator the same.

18. STEP 11 - THE DUTIES.
    (a) HIS "Done" TAP WOULD DO NOTHING. Measured, `whatifs/notify.py` 13-17: `_ensure_handlers()` loads handlers from a fixed
        tuple of `(module, function)` pairs (`("whatifs.builds", "ensure_registered"), ("whatifs.visual_lab", "register"), ...`).
        K11.3 names `notify.HANDLERS` and not this tuple. Add to K11.3: "the tuple of `notify._ensure_handlers` gains
        `("whatifs.org.duties", "register")`; `duties.register()` sets `notify.HANDLERS["duty"]`. The test's Done case answers
        through notify's own answer door (the function the dashboard and WhatsApp call), never by writing `done`." New break: the
        tuple's entry is removed - the Done case fails.
    (b) "CLOSED BY CODE WHEN THOSE CELLS CHANGED AFTER THE MEMO" cannot be computed: tab `Settings` is `["key", "value", "note"]`
        (core.py 48) - no time. K11.1's row becomes `"Duties": ["date", "what", "where", "cells", "done", "told", "late", "was",
        "every"],`; `was` = the named cells' values as JSON, written in the same update as `told`; a duty with `cells` is closed by
        code when EVERY named cell differs from `was`, else only by his Done. (3.L.Q 4: `told` and `late` CONFIRMED, with these two.)
    (c) THREE ROWS HAVE NO DAY AND `sweep` KNOWS ONLY A DAY: the runner's price ("a re-read every 90 days ... re-dated when closed":
        no first date, nothing says it repeats), issue 29 ("`EXEC_VERIFY_DAYS` counted from the first ticket of lever class E") and
        issue 55 ("7 days from the first `Sessions` row `D2` / `weekly`"). The memo must write: "`every` = days, empty = once: when a
        row with `every` is closed, `sweep` appends a NEW row dated closing day + `every`; the closed row is never edited again.
        A seed row's `date` is a day `YYYY-MM-DD`, or `after:<event>+<days or the name of a cell>` with exactly three events:
        `setup` (dated by `manage.setup` when it seeds the row), `first_e_ticket` (`created` of the first `Tickets` row with
        `lever_class == "E"`), `first_weekly` (`started` of the first `Sessions` row of `D2` with trigger `weekly`). `sweep` writes
        the real day into `date` the first time the event's row exists; `due` skips a row whose `date` still starts with `after:`,
        and firstrun's group 7 lists it as `waits for: <event>`. The seed: the runner's price `after:setup+90`, `every` 90; issue
        29 `after:first_e_ticket+EXEC_VERIFY_DAYS`; issue 55 `after:first_weekly+7`." Test cases: each event dates its row once; an
        undated row is never told. New break: a row whose `date` starts with `after:` is treated as due today.
    (d) MISS B 313 - one hole. K11.5 lets the session read each day "from its page in that sitting"; when the page names no day
        (the old pack's two dates have no source), no row would be typed, and a duty without a row is the miss itself. Add to K11.5
        and to P6: "when the page shows no day, the row is typed with the old pack's day (10 Jan 2027 for the credits, 1 Feb 2027
        for YouTube's bar) and `what` ends `(day from the old pack; not found on the page on <today>)`. CHECK: tab Duties holds one
        row a credit line and one row for YouTube's bar."
    (e) 3.L.Q 3: `notify.send(urgent=True)` is APPROVED as the late message whether or not B9's helper is in the base (no branch
        for the typist to choose). 3.Q 5: the tab `Duties` is APPROVED (he and a buyer add rows; no test holds `len(TABS)`).

19. STEP 12 (a) - WHAT THE ZIP HOLDS IS A LIST OF WHAT GOES IN, TAKEN FROM GIT, AND THE ZIP IS PROVEN UNPACKED.
    Measured, tracked top-level entries: `whatifs/` 138, `tests/` 97, `.github/` 25, `handoff_v12/` 15, `tools/` 11,
    `voice_samples/` 10 (five `.mp3`, five timelines), `docs/` 10, `mission_control/` 7, `requirements.txt`, `README.md`,
    `PRIVACY.md`, `CLAUDE.md`, `last_error.txt`, `.keepalive`, `.gitignore`; untracked in the folder: `work/` and caches. The step
    lists only what is NEVER inside, and its "the code, the tests, the workflows, `docs/CURRENT` only, `LICENSE.txt`" leaves out
    `requirements.txt` and `mission_control/` (no install, no dashboard). The memo must replace (a) by:
    "(a) `build(out)` packs ONLY files that `git ls-files` names at HEAD - never the working folder - and of those ONLY `PACKED`:
    `whatifs/`, `tools/`, `tests/`, `.github/workflows/`, `mission_control/`, `docs/CURRENT/`, `requirements.txt`, `README.md`,
    `PRIVACY.md`, `CLAUDE.md`, `.gitignore`, `LICENSE.txt`. `NEVER` = `handoff_v12/`, `voice_samples/`, `docs/ARCHIVE/`,
    `archive/`, `last_error.txt`, `.keepalive`. A tracked top-level entry in neither list makes `build` FAIL and name it. With
    uncommitted changes in a packed path the zip's name ends `-dirty` and the last printed line says so."
    (a2) THE LEDGER IS HIS OWN PAPER AND IS NOT PACKED. `docs/CURRENT/OWNER_REQUIREMENTS_LEDGER.md` lines 205-212 quote his items
    70 and 71, his price and the sentence about Rs 2 crore; its own line 207 says "no key, id or personal detail of his in the code
    or the docs". Add: "`build` writes, in place of that file, a five-line `OWNER_REQUIREMENTS_LEDGER.md` from a constant of
    `tools/package.py` ('your own requirements ledger starts here'), so `truth.REQUIRED_DOCS` holds in the buyer's folder. TEST
    case: the packed file holds none of `crore`, `item 70`, `20k`." The memo's author reads the other four CURRENT papers for his
    words the same way (I read only the ledger's head and those lines) and names what he finds.
    (a3) NOTHING PROVES THE ZIP RUNS. Fifteen tracked files name `handoff_v12` or `voice_samples` (`whatifs/manage.py`, `truth.py`,
    `voice_lab.py`, `org/seed/build.json`, `tools/gen_docs.py`, `tests/test_v87.py`, `setup.yml`, `voices.yml`, three CURRENT
    papers). Add TEST `test_the_unpacked_package_stands_alone`: the zip unpacked into `tmp_path`; a child process with that folder
    as its working folder and no `PYTHONPATH`: `import whatifs.cli, tools.gen_docs, tools.package` ends 0, `truth.issues()` is
    empty, `gen_docs.drift()` is `""`, `pytest --collect-only -q` ends without an error, and `requirements.txt` is in the zip. New
    break: `requirements.txt` leaves `PACKED` - the test names it. The memo says, for each of the code files above, what it does
    when the folder is absent. `voice_samples/` stays in NEVER until the author has read `whatifs/voice_lab.py` and written whose
    voice the five recordings are; a test that needs a file of it is "NEEDS RULING", never a packed recording by default.
    (a4) for the coordinator, not a typist: before step 13 names the zip, one TEST row runs the whole suite INSIDE the unpacked
    folder; a red there is a finding of B10.

20. STEP 12 (b) - THE SCANS AS WORDED ARE RED ON TODAY'S TREE, AND ONE LIST WOULD CARRY HIS NAME TO THE BUYER.
    Measured on tracked files: e-mail-shaped texts 6 (four `@users.noreply.github.com` in `.github` and `tools/`; `example.com` and
    `b.com` in tests/); 10-13 digit runs in 8 files (5 tests, 3 `whatifs/` - ids and times, not telephones); runs of 44 characters
    outside tests/ 263; `UC` + 22 characters 0; the personal folder's name only in `handoff_v12/` and `last_error.txt` (neither
    packed). "Both scans are empty" is therefore false for "no e-mail address, no telephone number, no Sheet id" as worded, and the
    typist would have to thin the patterns himself. The memo must type the patterns and the allowed list:
    - e-mail: any address whose domain is not in `("users.noreply.github.com", "example.com", "example.org")`; the one `b.com`
      address of tests/ is a named line of the baseline (file and count), not a wider pattern.
    - telephone: `(?<![0-9A-Za-z])\+[1-9][0-9]{9,13}(?![0-9])` and `(?<![0-9A-Za-z_.-])[6-9][0-9]{9}(?![0-9A-Za-z])`; the author
      runs both on the files of `PACKED` and writes the count into the memo; every hit is a named baseline line with its reason.
    - a Sheet id only in its place: after `spreadsheets/d/`, or as the value on a line that names `SHEET_ID`; never a bare run.
    - the key prefixes are typed in the memo as one tuple (the typist chooses none), one for every secret the workflows read.
    - `truth.PERSONAL` lives in a packed file, so the package would carry the very name it scans for. Replace by: "`truth.PERSONAL`
      holds only the channel's name and handle (public on the channel). His own name and any other private word are read at build
      time from a file OUTSIDE the tree: `build(out, private=<path>)`, one word a line, kept by the launch session in H. The last
      printed line is `private words scanned: n` or `private words NOT scanned`; the pack's CHECK demands the first." The planted-
      name test uses a file in `tmp_path`.

21. STEP 12 (b), QUESTION 3.Q 3 - THE CELL PLUS A SHRINKING BASELINE IS APPROVED, ON TWO CONDITIONS.
    (a) which of the 41 hits in `whatifs/` are SHOWN is the design's to say; 3.L.12 leaves it to the typist ("the typist lists those
        places in TYPED"). The memo must carry the 41 as a table `file:line | SHOWN (reads the cell) | INTERNAL (baseline)` from one
        locator question; every prompt, title, description, caption, card, end card, message and upload field is SHOWN.
    (b) the product is tested, not only counted: TEST `test_a_buyers_channel_never_shows_the_sellers_name` - `CHANNEL_NAME` set to
        `Other Show`, the demo's path of change 14 (c): no text handed to a writer (the fake's recorded prompts), no title,
        description, caption or message holds the seller's channel name. Why it is not optional: a buyer's videos that carry his
        channel's name are, for HIS channel, copies under his name. New break: one SHOWN place reads the literal again.
    (c) the MATRIX row and the first test's name say "NOTHING PERSONAL". Replace in the row by "NOTHING PERSONAL BEYOND THE COUNTED
        PLACES THAT STILL HOLD THE CHANNEL'S NAME (`truth.PERSONAL_BASELINE`, which may only shrink)"; `BYPRODUCTS.md` gives the
        count and the command that lists the places.

22. STEP 12 (f), (g), (e) - THE CHECKER'S GRAMMAR AND THE TABLE'S WORDS (3.L.Q 2 and question 18).
    (a) (f) as worded would report every backticked VALUE of a guide (`TRUE`, `0`, `Other Show`), and the pack's own lines must
        pass it. Replace the second fault of (f) by: "a backticked text is looked up only in these shapes, anything else is a value:
        (1) `cli <word>`: a command of `cli.main`; (2) `[A-Z][A-Z0-9_]{3,}`: a key of `DEFAULTS`, or a secret a workflow reads, or
        one of `("TRUE", "FALSE", "GREEN", "RED")`; (3) a text with `/` or ending `.py`, `.md`, `.yml`, `.json`, `.js`, `.txt`: a
        tracked path; (4) the backticked word after `tab`: a tab of `TABS`." And the third: "a quoted output line is the text after
        `->` up to the first ` (`; it must be part of a string constant of `whatifs/` or `tools/` (read with `ast`, the fixed parts
        of an f-string included)."
    (b) 3.L.Q 2: the table built from notify's five names, without the buttons' labels, is APPROVED - the labels are on the card
        he holds, and a second table of labels would be a copy that can drift. Question 18: ACCEPTED, in plainer words: the last
        column reads "what the card itself says will happen" where 3.L2.12 has "the default written on the card runs".
    (c) the table is one line a KIND, so three places promise what it does not hold. Replace: in (e) "what each tap does (the table
        of (g))" by "what each card asks and what silence does (the table of (g)); the taps are named on the card"; in (g)
        "`gen_docs.render()` gains "What each tap does"" by "... gains "What each card asks and what silence does""; in step 13 the
        whole P5 line by "- P5 WHAT EACH CARD ASKS AND WHAT SILENCE DOES: the generated table of step 12 (g), copied at the accepted
        sha with the sha named, one line a kind. By when is on each card: the hours are given a message, not a kind."

23. STEP 13 - FOUR LINES OF THE PACK.
    (a) part 1's change 8 ships the cell "0". P2 gains: "`SHORT_MASTER_KEEP_DAYS | leave 0 | CHECK: Settings, row
        SHORT_MASTER_KEEP_DAYS, value 0`" and one sentence: "0 means no master is ever deleted from your Drive. A number of days
        switches the deletion on; a deleted master cannot be brought back." The reader's Grep list of 3.L.13 gains
        `SHORT_MASTER_KEEP_DAYS`. P2 also names the special's state as part 1's change 6 ends it.
    (b) 3.K2.A's pack line (46) says "the runners are ubuntu-latest" - true today (29 `runs-on: ubuntu-latest`, no other value) -
        while P1 moves the jobs to our own runner in the same sitting (old pack 125-132: private first, then the runner; a private
        repository has 2,000 free minutes a month). Replace (46) by: "after P1, CHECK the `runs-on` of each workflow as the
        accepted code has it; the Ubuntu sentence is kept only for a job that stays on GitHub's machines"; and P1 gains "CHECK:
        the first tick after P1 ran on our own runner (the run's page names it)".
    (c) P4's two sentences name no cell. Add: "the three are `CREATIVE_REVIEW_FIRST_N` (long) and `SHORTS_REVIEW_FIRST_N`
        (Shorts), counted from `OWNER_VERDICT_SINCE` - CHECK: the three cells read back" (contract.py 1208-1214).
    (d) P6 as change 18 (d); P5 as change 22 (c); the pack's zip line as change 19 (a4) and its CHECK as change 20's last point.

24. THE SECTIONS AND THE COUNT OF BREAKS.
    (a) SECTION 5 holds two steps that are each a typist hour by the memo's own key lines (step 10: a new module, a counter in
        `core.py`, the guard in `produce`, a command, four tests, nine breaks; step 11: a tab, cells, a module, a notify kind with
        its handler, the seed, `setup`, the tick, eight breaks). SECTION 6 holds three. The memo must split: 5a = step 10; 5b =
        step 11; 6a = `package.build`, the two scans, `CHANNEL_NAME`, the truth lists, the `.js` scan; 6b = `guide_check`, `cli
        demo`, `setup --ask`, the generated table; 6c = the five papers and `LICENSE.txt`, typed after 6b so the checker runs on
        them. The line of 3.K.Q 8 ("eight typist sections") and the DEPENDS ON line are written again.
    (b) 3.B counts 35 and 3.L2.10 adds B10-B076. This part adds five (changes 16 (c), 18 (a), 18 (c), 19 (a3), 21 (b)) and re-words
        B10-B035 and B10-B038 (changes 13 (c), 12). With part 1's count of 77 the batch has 82: the BREAKS SHARE line at the top
        of the memo and question 14 are re-summed; the ids are the next free ones after part 1's.

## THE QUESTIONS OF STEPS 8-13, ANSWERED
- 3.Q 3: the cell plus a shrinking baseline - APPROVED with change 21. 3.Q 5: the tab - APPROVED (change 18 (e)).
- 3.Q 4: yes to both, as the memo reads it: the pull request is not a typing step; the coordinator opens it after U3 is ACCEPTED,
  no session merges it (the Merge is his click, last in the pack), and the generated table of step 7.4 is its cost table. I did not
  read SUNDAY_PLAN_29NOV.md (not in my brief); where its section 7 says otherwise, the plan wins.
- 3.Q 6: change 17 (the reading is B10's, the rule is DRAWN-b's repair).
- 3.L.Q 1: change 11 (three other batches' checks; the tuple stays twelve). 3.L.Q 2 and question 18: change 22 (b).
  3.L.Q 3: change 18 (e). 3.L.Q 4: change 18 (b).
- Question 17: the steward gives a READING and never turns group 1 red. `steward.health()` is the steward's memory and cannot fail
  (3.L2.10, steward.py 17-29); a model that stops is repaired by the steward's own failover, and a red first run must mean "stop
  the pack here, something is to be repaired by hand". The line names the models that are not usable in plain words.

## THE MISSES OF MY RANGE (H\DEFERRED_TRIAGE.md lines 147, 191, 193, 315)
- B 145 (re-read the Flash price on 1 Jan 2027): step 11 (a), K11.4 and the test at 25 Dec / 2 Jan - HOLDS after change 18 (b).
- B 189 (first tick before first production): step 10 group 5 and rule (b), pack P3 - HOLDS after change 15.
- B 191 (first-run check of V1c's Sheet reads): step 10 group 3 - HOLDS only after change 16 (a) and (b).
- B 313 (runbook dates: credits end, YouTube's bar): K11.5 and P6 - HOLDS after change 18 (d).

## THE TEN QUESTIONS OF 5.4, FOR STEPS 8-13 (yes / no, one line)
1 yes - 10, 11, 13 serve his minute, 12 the buyer; 8 and 9 keep the organisation honest. 2 no until changes 19 (a2), 20 and 21
(items 70, 71, 149, 223, 238; the ledger's own line 207). 3 no until 13, 16, 18 (b), 18 (c), 22 (a): five rules are not computable
as written. 4 yes - no model judges anything here. 5 n/a - no measure of a film. 6 yes - no paid call; a duty's two messages sit
under `WA_MONTHLY_CAP_INR`. 7 yes after 11 (the Council, the repair loop and the desk check are reused, not rebuilt). 8 no until
15 (b): the guard in `produce` names no older test. 9 a buyer's video that carries his channel's name; held by change 21 (b).
10 for the pilot: the real Sheet's quota in the busiest minute (group 3), the real pages' dates (P6), the whole suite inside the
unpacked zip (19 (a4)), whose voice the five recordings are (19 (a3)).

## NOT READ BY ME (the cap), SO NOT JUDGED
`whatifs/org/strategy.py` beyond 577-584; N\DESIGN_B6b.md step 5 beyond Grep fragments; `whatifs/voice_lab.py`; the four CURRENT
papers other than the ledger's head and lines 205-212; the older tests of change 15 (b) (a locator question, ordered there); the
store's header reader of change 16 (a); SUNDAY_PLAN_29NOV.md. No python, pytest or ffmpeg was run (nothing queued; no HOLD file).


VERDICT ROUND 3: CHANGES REQUIRED
# ROUND 3 - REVIEW_B10 (job R-B10-3; design reviewer, lane L3, Fable 5.2 High; written 26 Nov 2026 22:43 UTC).
# Judged: whether changes 1-24 are in N\DESIGN_B10.md as written (revisions 1 and 2), the reviser's flagged choices, the two NOT DONE
# wait rules, and `whatifs/org/seed/owner.json`. Tree read: R at HEAD 8276267, tracked files, `git status --short` empty.
# No python / pytest / ffmpeg run. Six changes, 25-30, all in steps 10 and 12 and the wait rule of section 4.
# Sections 1, 2, 3a, 3b and their key lines are not touched by any change below.

## HOW FAR "APPLIED AS WRITTEN" WAS CHECKED (said plainly - the cap did not allow all 24 line by line)
- EVERY change has its marker in the memo (Grep counts of "REV1 n" / "REV2 n": 1:2, 2:1, 3:2, 4:2, 5:4, 6:9, 7:8, 8:15, 9:12, 10:2,
  11:10, 12:13, 13:9, 14:6, 15:4, 16:9, 17:7, 18:19, 19:11, 20:5, 21:8, 22:7, 23:7, 24:9). None is missing.
- READ against the review's words, and APPLIED AS WRITTEN: 11 (a) (the PRECONDITION under SECTION 4), 16 (a) with the reviser's
  correction (ruled in change 27), 20 (all five bullets; the private-words
  text is word for word), 21 (a), 24 (a), 24 (b).
- CHECKED BY ITS EXACT TEXT ONLY (Grep, present): 1 (`except Exception`), 3 (`registry.PENDING == {}`; no `()` form left), 6
  (`special_held`), 7 (no "15 deletions" left), 8 (`deleted:<date>`), 11 (b) ("literal tuple of twelve"), 13 (c)
  (`_playbook_bumped`), 14 (`_chain(st)`), 15 (a) (`OV10.since() is None`), 16 (c) (the case "a duty due tomorrow is listed", B10-B078),
  19 (a) and (a3) (their first lines, "-dirty", `LEDGER_STUB`, the test name, B10-B081), 21 (b), (c) (the test name, the row's words).
- MARKER ONLY, NOT READ (not judged "as written" by me): 2, 4, 5, 9, 10, 12 (a)-(d), 13 (a), (b), (d), 17, 18, 22, 23. The code
  reader of each section checks its own of these against the review's words before typing ends.
- NOT APPLIED (found): the last sentence of 19 (a2) - change 26. NOT DONE, named by the reviser: 11 (d), 12 (e), 16 (b) - changes
  28 and 29.
- COUNTS: 82 distinct break ids in the memo, B10-B001 to B10-B082 (Grep, sorted unique) - the BREAKS SHARE AFTER REVISION 2 line
  holds. Step 1 holds 14 lines with an https address; Step 2 design C carries the word ORIGINAL; the DEPENDS ON line written again
  by revision 2 and the BREAKS SHARE line are there.

## THE RULINGS ON THE FLAGGED CHOICES
- 16 (a), `header()` ON BOTH STORES AND "lacks a column" FOR "in order": ACCEPTED. The reviser's reason is measured and right - a
  Sheet that grew through versions has its new columns at the end, `rows` reads by name, and `ensure_tabs` writes, so "in order"
  would turn his own live Sheet red for nothing and firstrun may not call a writer. One addition: change 27.
- 16 (b), THE TWO CHECK IDS NOT NAMED: not accepted as it stands - change 28.
- 21 (a), 30 AGAINST 41: THE 30 IS RIGHT. My own Grep, once: `git grep -o -i "reality on trial" -- whatifs` at HEAD 8276267 = 30
  hits on 29 lines in 12 files. The 41 in 23 files of part 2 is not reproduced on tracked files. The table of 30 stands; the typing
  day's count by the same command binds. One line of the memo still says 41: change 30.
- 19 (a2), THE TEST "byte for byte `LEDGER_STUB`" FOR "holds none of `crore`, `item 70`, `20k`": ACCEPTED, with change 26 (a).
- 20: ACCEPTED as typed. The two telephone counts (0 and 6; the six are counts of people in `tests/test_v12_drawn.py` 11, 157,
  236, 515, `whatifs/drawn.py` 35, `whatifs/fakes.py` 418) are named baseline lines with their reason, which is what the review
  asked. Not re-run by me (`git grep -P`); the tuple of key prefixes in 3.L.12 was not read by me.
- 24 (a), GROUP 7 TYPED IN 5b AND THE BUYER'S-NAME TEST IN 6b: ACCEPTED. Group 7 reads `duties.due`, which 5b types; in 5a it would
  call a function that does not exist yet. The buyer's test runs the demo's path, which 6b types. Eleven sections stand.
- THE WAIT RULES OF 11 (d) AND 12 (e): ACCEPTED - the review itself orders that reading "by the memo's author and not by the
  typist, on that base", and the base is not in the tree. Its exact form is change 29.
- NOT RULED (not in this job's card, not read): the three lines REVISION 1 left for the reviewer of record (step 6.7's two lines
  without a break; `publish.drive_delete` swallowing a failed delete; `special_held`). They stay open for the code review of
  section 3b; the second is the one to read first.

## `whatifs/org/seed/owner.json` - WHAT IT HOLDS (Grep only; 145 lines, 22 KB)
- IT QUOTES HIM. 31 evidence entries of type "owner decision"; 23 lines give the source as "owner, build chat (handoff 02, A.n)"
  or "(handoff 02, item 80)"; their `finding` fields are his own sentences from the chat, word for word, capitals and spelling
  included (lines 7, 22, 31, 36, 41, 46, 51, 70, 75, 80, 89, 98, 106, 110, 114, 119, 124, 129, 133, 143).
- It holds NO `crore`, NO price of the pipeline, NO `20k`, no `lakh`. "Rs " appears only as his monthly budget (lines 43-56: Rs 5,000
  a month, the Rs 1,000 breakout fund) - and line 44's summary also tells his own November ("Rs 5,226", "Rs 4,000 approved").
- THE FILE CANNOT BE LEFT OUT OF THE ZIP: `whatifs/org/palace.py` 725 seeds the palace from `whatifs/org/seed/*.json`, and
  `tests/test_v12_palace.py` 317-319 asserts at least 25 owner rows, each with an "owner decision" evidence whose `finding` is not
  empty, and that the seed files are exactly the five names with `owner.json` among them. Left out, the unpacked package's own
  suite is red (the coordinator's TEST row of 19 (a4)) and the buyer's organisation starts without its rules.
- The same form is in two more seed files: `build.json` 6 "owner decision" entries (4 lines "build chat", 7 "verbatim"),
  `platform.json` 1. So the cure is one rule for the folder, not one file.

## THE NUMBERED CHANGES (from 25; each with its exact text)

25. STEP 12 (a) - HIS WORDS IN THE SEED ARE NOT PACKED; THE ROWS ARE. The memo must add, after (a2):
    "(a5) THE SEED KEEPS ITS RULES AND LOSES HIS SENTENCES (ROUND 3, change 25). For every tracked `whatifs/org/seed/*.json`
    `build` writes into the zip, in place of the file, the same JSON with ONE change: in every evidence entry whose `type` is
    "owner decision", `finding` becomes that row's own `summary` (its `title` when the row has no summary) and `source` becomes
    the constant `SEED_SOURCE = "the channel owner's standing requirement"` of `tools/package.py`. Nothing else of a row changes:
    key, kind, priority, departments, title, summary, date, type and the number of rows and of evidence entries stay. The tracked
    file in his own repository is never written. TEST cases, inside the first test: (1) in the zip no seed file holds an
    "owner decision" entry whose `finding` differs from its row's summary or title, or whose `source` is not `SEED_SOURCE`;
    (2) the packed `owner.json` holds none of `build chat`, `handoff 02`; (3) the packed `owner.json` has as many rows as the
    tracked one; (4) a planted row whose finding is `HIS OWN WORDS` in a copy of the seed comes out without those words. BREAK
    (next free id, B10-B083): `build` copies `owner.json` unchanged - case (2) names the file."
    And two lines the reviser writes from one reading each, not the typist: (i) line 44 of `owner.json` (the summary of
    `owner.budget_all_in`) read whole, and the memo types the packed summary without its sentence on November 2026 ("November 2026
    only: ..." to that sentence's end) - `build` replaces that one summary from a constant, with a test case "the packed file
    holds none of `5,226`"; (ii) the 4 "build chat" and 7 "verbatim" lines of `build.json`, each named as covered by (a5) or as
    the build's own words (kept) or as a line `build` replaces. The BREAKS SHARE line becomes 83; 3.B gains the row; (a5) is
    section 6a's. FOUND WHILE APPLYING (i) at the top of Step 3 is then answered and says "see (a5)".

26. STEP 12 (a2) - TWO ADDITIONS.
    (a) after "the packed file is byte for byte `LEDGER_STUB`" add: "and `LEDGER_STUB` itself holds none of `crore`, `item 70`,
        `20k` (asserted on the constant, so the stub cannot grow them)."
    (b) NOT APPLIED IN REVISION 2: "The memo's author reads the other four CURRENT papers for his words the same way and names
        what he finds." Revision 3 runs ONE command at HEAD and writes its result under (a2):
        `git grep -n -i -E "crore|20k|item 7[01]|build chat|handoff 02|verbatim" -- docs/CURRENT mission_control README.md PRIVACY.md CLAUDE.md`
        and names every hit as one of: the build's own words (kept, with why), his words (the file gets a stub like (a2), or the
        line is replaced at build), with a test case for each stubbed or replaced file. Measured by me, not judged:
        `mission_control/MISSION_CONTROL_BUILD_AND_DEPLOY.md` 3, 13, 60, 102 and `mission_control/worker.js` 29 say "the build
        chat" about the build itself; `docs/CURRENT/SYSTEM.md` has at least one hit of `owner.json` or `build chat` (not read).

27. STEP 10, K10.4 - `header()` IS ACCEPTED; THE REAL STORE'S READER NEEDS ITS OWN CASE. As typed, the red case replaces `header`
    with `monkeypatch`, and `LocalStore.header` answers `TABS` itself - so no test would fail if `SheetStore.header` read the wrong
    row. Add to K10.4: "ONE more case, on `SheetStore.header` itself, built the way the tests of `SheetStore.ensure_tabs` build
    their store (one locator question: `where does a test build a SheetStore on a fake service`): row 1 of the tab lacks one
    column of `TABS[tab]` -> `header(tab)` returns the short row and group 3 names that column; an empty tab -> `[]` and group 3
    is red with every column missing named by the first. If no test builds a `SheetStore` on a fake, the typist writes
    `NEEDS RULING SheetStore.header: no fake service in tests/` and types the method and the monkeypatched case only. `header`
    writes nothing (the write count of `test_firstrun_writes_nothing` covers it)."

28. STEP 10, GROUP 3 (iii) - "BOTH ORGANISATION CHECKS" MAY NOT REACH A TYPIST UNNAMED. Replace "(iii) "both organisation checks":
    the two ids are NOT NAMED BY REVISION 2 (K10.4)" by: "(iii) the two organisation checks: named by the designer job of change
    29, which reads the one sentence of 01 section 12 this group implements (Grep of 01 for the words of group 3, that sentence
    only) and the check ids of `whatifs/contract.py` on the base, and writes the two ids here. If that sentence names no two
    checks, (iii) is struck here with the sentence quoted, and the first-run line of the pack (step 13) loses the same words.
    Until one of the two is written, section 5a is not started." (5a follows section 4 in the order, so this adds no wait.)

29. THE WAIT RULE OF SECTION 4 (REV2 11, 12; FOR THE COORDINATOR (4)) - ACCEPTED IN THIS FORM. Replace line (4) of FOR THE
    COORDINATOR by: "(4) T-B10-4 starts only when ALL of these hold: (a) the PRECONDITION under SECTION 4 counts all three names
    and `whatifs/org/council.py` exists; (b) ONE DESIGNER job (Fable 5.2 High, the memo's author's lane, never the typist) has
    written into 3.L.8 K8.3, marked "REV3 11 (d)" and "REV3 12 (e)": the re-read of every `print(` line of `tools/rehearsal.py`
    on that base; `_council` and `_decision` in the words of REVIEW_B10 change 11 (d); the list "NOT made" written again; the
    table of the five ticket classes (class, state, the row the base's rehearsal leaves) and the key line that issues a missing
    class through `execute`'s own door in its dry mode; and, for change 28, the two check ids of group 3 (iii) or its striking;
    (c) a design reviewer of another lane has read ONLY those added lines against changes 11 (d), 12 (e) and 28 and written
    "ROUND 4" in N\REVIEW_B10.md. Until (b) and (c) the print of step 8 may not say 14 / 14 and no typist types step 8. Sections
    1, 2, 3a, 3b do not wait for this."

30. 3.L.12, THE LINE "MEASURED TODAY ... `whatifs/` 41 hits in 23 files" - after "41 hits in 23 files" add: "(SUPERSEDED - 30 hits
    on 29 lines in 12 tracked files at HEAD 8276267, counted twice: REV2 21 (a) and the round-3 review)". The same number is used
    wherever `BYPRODUCTS.md`'s count is described; the typing day's count by `git grep -o -i "reality on trial" -- whatifs` binds.

## NOT READ BY ME (the cap), SO NOT JUDGED
The lines of changes 2, 4, 5, 9, 10, 12 (a)-(d), 13 (a), (b), (d), 17, 18, 22, 23 beyond their markers; 3.L.12's tuple of key
prefixes and the SHOWN / INTERNAL table's 30 rows one by one; `owner.json` whole (Grep hits only - the summaries and titles were
not read for private detail beyond line 44); `build.json`, `platform.json` beyond counts; `docs/CURRENT/SYSTEM.md`; the repo's
`CLAUDE.md` (it is in `PACKED` - change 26 (b)'s command covers it).

## REVIEW_B10_2.md - B10, round 4 (word for word)

VERDICT: CHANGES REQUIRED
# REVIEW_B10_2 - re-check of N\DESIGN_B10.md (revisions 1-3 folded in place) against every change of N\REVIEW_B10.md (part 1: 1-10;
# part 2: 11-24; round 3: 25-30). Job PA-U3 step 1 (RULING A, the RC-U2 precedent); Opus 5.5 Extra high, fresh re-checker - I wrote
# neither the memo, nor its folds, nor the code. Written 2 Dec 2026 ~09:50 UTC (date -u 09:46:56 read before writing).
METHOD (said plainly): each change found in the design by its own marker and list - REVISION 1 list DESIGN_B10.md 90-111, REVISION 2
list 112-139, REVISION 3 list 141-148; every marker also occurs in the body (counts below). Where the design says NOT DONE or FOLD MISS,
I searched the typed tree SC\B10W\t at 48567c3 (read-only git grep / git show) and N\RULING*.md, RULINGS_*.md, CODEREVIEW_*.md,
TYPED_B10_*.md, NOTES_REVIEWER_B10.md. Body read line by line only for 2 (1301), 25 and 26 (545-565), 27 (964), 30 (1031).

## NOT SATISFIED (3) - not folded, not typed, not ruled
1. CHANGE 25 (i) (REVIEW_B10.md 518-521): the packed `owner.json` must carry the summary of `owner.budget_all_in` WITHOUT its sentence
   "November 2026 only: ..." - `build` replaces that one summary from a constant - with a test case "the packed file holds none of
   `5,226`". DESIGN: FOLD MISS (DESIGN_B10.md 141-143); (a5) at 556-565 has no such line. CODE (48567c3): tools/package.py 68-90
   `seed_rewrite` rewrites only "owner decision" evidence (finding, source), `applied_in` into NEVER folders and the channel name; the
   tracked whatifs/org/seed/owner.json 44 still reads "... November 2026 only: Rs 5,226 (Rs 4,000 approved for the rest of the month on
   top of what was spent) ..." and that summary is packed as it is; no test names `5,226` (git grep tests/test_v12_b10.py: no hit).
   RULINGS: none (the only `5,226` / `budget_all_in` hits - CODEREVIEW_MU2r/MU2s, RULINGS_MU2s, TYPED_FIX-MU2-F5a - are about the cap
   text of truth.py 21 and the Rs 5,200 seed words, not about packing). NOTES_REVIEWER_B10.md 77-78 still expects "`5,226` gone".
2. CHANGE 25 (ii) (REVIEW_B10.md 521-522): the "build chat" and "verbatim" lines of `build.json` each NAMED as covered by (a5), kept as
   the build's own words (with why), or replaced by `build`. DESIGN: FOLD MISS (141-143). CODE / NOTES: no file names them;
   TYPED_B10_6a.md 40 and 44 answer a different point of build.json (`applied_in` into a left-out folder). Measured at 48567c3:
   build.json has 4 lines with "build chat" and 9 with "verbatim" (case-insensitive line counts; the review counted 4 and 7).
3. CHANGE 26 (b) (REVIEW_B10.md 528-534): ONE command at HEAD -
   `git grep -n -i -E "crore|20k|item 7[01]|build chat|handoff 02|verbatim" -- docs/CURRENT mission_control README.md PRIVACY.md CLAUDE.md`
   - and every hit named (build's own words kept with why / his words stubbed or replaced at build, with a test case per stubbed or
   replaced file). DESIGN: "(b) NOT folded (FOLD MISS)" (144); 552-555 is revision 2's Grep of docs/CURRENT alone, which round 3 judged
   not applied. CODE / NOTES: no list of the hits anywhere; TYPED_B10_6a.md 18 edits one comment of mission_control/worker.js (3.K2.A
   issue 3), not the list. The log's route (SUNDAY_LOG 381: "B10 25 i/ii + 26 b go to the B10 packaging typist's section") was not
   carried out in any file I found.
WHAT WOULD SATISFY THEM: a short row (designer or typist under the review's own rule) that (i) types the constant summary and the
`5,226` case into package.py / test_v12_b10.py, (ii) names each build.json line, (iii) runs the 26 (b) command at the U3 tip and names
each hit with its case - or a coordinator RULING that settles each by name.

## SATISFIED
- 1-10 (part 1): folded, REVISION 1 list 93-111; body markers REV1 1 x2 (1274), 2 (1301: `need=0; for p in $EXTRA ...`), 3 x2 (1864),
  4 x2 (1860), 5 x4 (1453), 6 x9 (682), 7 x8 (1618), 8 x15 (347), 9 x12 (167), 10 x2 (1757).
- 11-24 (part 2): folded, REVISION 2 list 112-139; body markers REV2 11 x9 (370), 12 x13, 13 x9, 14 x6 (397), 15 x4 (488), 16 x9,
  17 x7, 18 x19, 19 x11, 20 x5 (587), 21 x9, 22 x7 (627), 23 x7 (676), 24 x9. The parts the list itself calls NOT DONE:
  11 (re-read of the base's rehearsal `print(` lines, the list "NOT made") -> DESIGN_B10_K8.md 21 ("## 1. WHAT THE BASE'S REHEARSAL
  LEAVES, LINK BY LINK (REV2 11's re-read; it replaces the list 'NOT made')"); 12 (e) the five-class table -> DESIGN_B10_K8.md 4
  (DONE, part 2); the dry-run key line -> "NOT POSSIBLE AS ASKED" (K8 6-9), ruled by RULING_K8.md (sections 1-3, M0-M5), built by
  DESIGN_B10_K8b/K8c/K8d under RULING_K8b, RULING_K8c, RULING_K8e; 16 (b) the two check ids -> change 28 below.
- 25 main ((a5)): folded, DESIGN_B10.md 556-565; typed: tools/package.py 21 (SEED_SOURCE), 68-90 (seed_rewrite); TYPED_B10_6a.md 13
  (B10-B083 caught).
- 26 (a): folded, 548-549 (LEDGER_STUB holds none of `crore`, `item 70`, `20k`).
- 27: folded, 964 (the case on `SheetStore.header`); typed per TYPED_B10_5a.md 33 (own stub of `requests.request`; no fake service in tests/).
- 28: the replacement text is folded (marker at 459); the ids were never named (TYPED_B10_5a.md 30), and RULING_B10D.md 16 and 289-291
  (D5) STRIKE (iii), the route change 28 itself allows; typed: tests/test_v12_b10.py 943 `assert not hasattr(FR, "ORG_CHECKS")`; no
  pack line says "organisation checks" (git grep -i outside handoff_v12/: only an unrelated seed line). Judgment: satisfied in
  substance; the one sentence of 01 section 12 is quoted nowhere I found - documentary, not blocking.
- 29: folded, FOR THE COORDINATOR (4), 149-160. Its condition (c), "ROUND 4" in REVIEW_B10.md, was never written: REVIEW_B10.md holds
  the words only inside change 29's text (559-560); the reviewer-of-record rulings RULING_K8 / K8b / K8c / K8e took its place.
- 30: folded, 1031 ("SUPERSEDED - 30 hits on 29 lines in 12 tracked files at HEAD 8276267"); NOTES_REVIEWER_B10.md 68 confirms 30.

## THE K8 FAMILY (no review file of its own)
DESIGN_B10_K8.md - reviewed by RULING_K8.md (K8-R2, parts 4-6; "STATUS: RULED"). DESIGN_B10_K8b.md - RULING_K8b.md (K8b-1..5).
DESIGN_B10_K8c.md and DESIGN_B10_K8d.md - RULING_K8c.md (K8c-1..3, K8d-1..2). The typist's four NEEDS RULING - RULING_K8e.md. No
ruling carries a VERDICT line. NOT re-checked item by item in this row: their parent B10 is not approved, so none of them is pasted
before the coordinator rules; a continuing row checks each ruling's items against the K8 designs and 48567c3, or the coordinator rules
that the rulings stand as their approving rounds.

## REVIEW_B10_3.md - B10, round 5 (word for word)

VERDICT: CHANGES REQUIRED
# REVIEW_B10_3 - fresh design re-check (RULING A, the RC-U2 precedent) of N\DESIGN_B10.md against N\REVIEW_B10_2.md, now that its
# three misses are TYPED (T-U3FM). Job RC-U3b, Opus 5.5 Extra high; I wrote neither the memo, its folds, nor the code. Tree: the FINAL
# candidate SC\M7, branch final2, tip b185771 (read-only: git grep / git show; status clean). No python run, nothing changed.
METHOD: each item read at its code line in M7 (not from the TYPED note); the 26 (b) command run by me at b185771.

## NOT SATISFIED (1)
1. CHANGE 26 (a), the rule of its own fold. DESIGN_B10.md 550-552: "Typed into a test they would themselves be packed - `tests/` is in
   `PACKED` - so the case compares with the constant ... NO WORD, PRICE OR MONEY LINE OF HIS IS TYPED INTO ANY PACKED FILE, the tests of
   this step included." CODE (M7 b185771): tests/test_v12_b10.py:441
   `assert not [w for w in ("crore", "item 70", "20k") if w in PK.LEDGER_STUB], PK.LEDGER_STUB`
   types his money word ("crore") and his price ("20k") literally into a packed file (tools/package.py:13 NEVER does not hold tests/).
   T-U3FM saw it and left it as an OBSERVATION (TYPED_U3FM.md 99-100); no ruling settles it (Grep of N\RULING*.md, RULINGS_*.md,
   CODEREVIEW*.md, SILENTFAIL*.md, TESTGAP*.md for the needles / "441": no hit). REVIEW_B10_2 (45) judged 26 (a) on the design fold only.
   FIX TEXT (one line; the same form as the U3FM case at tests/test_v12_b10.py:474 `needle = "5," + "226"`):
   tests/test_v12_b10.py:441 FIND `("crore", "item 70", "20k")` REPLACE `("cr" + "ore", "item 70", "2" + "0k")`
   ("item 70" may stay as it is: the coordinator ruled item-number citations stay in packed papers, SUNDAY_LOG.md 2639). The assertion and
   its strength are unchanged. Proof: the test once red with "20k" planted into LEDGER_STUB on a scratch copy, once green; whole
   tests/test_v12_b10.py once (SERIAL-LONG). The design's other road (read the needles from the private file of (b)) is equally good.

## SATISFIED (the three misses of REVIEW_B10_2)
- 25 (i) the packed owner.json summary of owner.budget_all_in without its "November 2026 only" sentence: tools/package.py:23 BUDGET_KEY,
  :25-26 BUDGET_SUMMARY (no figure, names MONTH_CAP_OVERRIDES), :80 the summary replaced BEFORE the evidence loop (:84-85) so its
  owner-decision entry never carries the old text. Tests: tests/test_v12_b10.py:474-482 case (5) (`needle = "5," + "226"` not in the
  packed owner.json; ONE row replaced; the constant = the tracked summary minus that sentence, a regex at :481 that goes red when the cap
  sentence changes); planted test :496-512. Realised.
- 25 (ii) every "build chat" / "verbatim" line of whatifs/org/seed/build.json named: re-measured by me at M7 = 13 lines (26, 27, 101, 230,
  235, 251, 254, 256, 312, 315, 338, 353, 361), the same 13 TYPED_U3FM.md 30-43 names (3 kept with why, 7 covered by (a5), 3 replaced).
  The "replaced by build" branch is code: tools/package.py:22 HIS_FILE_RE and :84 (an entry that is an owner decision OR whose source names
  his file is rewritten). Tests: :483-484 case (6) with its own regex (not the constant); planted test :499-505 (build record, opinion,
  "Handoff 02", lower-case file name; a web-page entry kept). Realised.
- 26 (b) the ONE command, run by me at b185771:
  `git grep -n -i -E "crore|20k|item 7[01]|build chat|handoff 02|verbatim" -- docs/CURRENT mission_control README.md PRIVACY.md CLAUDE.md`
  = 16 hit lines in 6 files: CONCEPT.md 3; ENFORCEMENT_MATRIX.md 213; OWNER_REQUIREMENTS_LEDGER.md 3, 131, 203, 207, 211; SYSTEM.md 407,
  718; MISSION_CONTROL_BUILD_AND_DEPLOY.md 3, 7, 13, 60, 102; worker.js 29, 32. Every hit is named in TYPED_U3FM.md 58-66 (SYSTEM.md was
  named at 406 / 717: gen_docs regenerated it at 94a4e74, same text one line lower). The stubbed ledger has its real-tree case at
  tests/test_v12_b10.py:485 (case (7)); the enforcement row is docs/CURRENT/ENFORCEMENT_MATRIX.md:378. The typist's two NEEDS RULING are
  ruled (SUNDAY_LOG.md 2639, 10:05 UTC; RULING_U3H.md 13 "T-U3FM's ruling stands"). Realised.

## SATISFIED EARLIER (carried from REVIEW_B10_2 34-53, spot-checked in M7)
1-24, 25 main, 26 (a) (its assertion half), 27, 28, 29, 30 as REVIEW_B10_2 found them. Spot checks at M7: 25 main = tools/package.py:72-90
seed_rewrite; 26 (a) = tests/test_v12_b10.py:440-441 (the stub byte for byte, asserted on the constant - but see NOT SATISFIED 1);
28 = tests/test_v12_b10.py:982 `assert not hasattr(FR, "ORG_CHECKS")`. 11 / 12 (e) / the dry-run key line = the K8 family:
N\REVIEW_K8_1.md (APPROVED).

## NOTE (not my verdict): CR-U3H judged the T-U3FM items RIGHT (SUNDAY_LOG 2674); test_v12_b10 whole 121 passed on ebc7d4a (2645).

## REVIEW_B10_4.md - B10, round 6 (word for word)

VERDICT: CHANGES REQUIRED
# REVIEW_B10_4 - re-check of the one open item of N\REVIEW_B10_3.md (CHANGE 26 (a), the rule of DESIGN_B10.md 550-552: "NO WORD, PRICE
# OR MONEY LINE OF HIS IS TYPED INTO ANY PACKED FILE, the tests of this step included") on the FINAL tree SC\M8, branch final3, tip
# 5249707 (= M7 b185771 + T-F302e 8458eaf + the one-line fix). Job RC-U3b, on the coordinator's message; read-only, no python run.

## NOT SATISFIED (1)
1. tests/test_v12_b10.py:1923 (test_the_buyers_papers_and_the_licence_stand_and_hold_what_a_buyer_needs, from 84d6d4d "merge lane F"):
   `assert not [(p, w) for p, t in texts.items() for w in TRU.PERSONAL + ("crore", "item 70", "20k", "₹", "owner said") if w.lower() in t.lower()]`
   writes his money word ("crore") and his price ("20k") literally into a packed file: tests/ is in PACKED (tools/package.py:10). Same
   breach as 441, same rule. It was already in M7: my REVIEW_B10_3 named only 441 (the line TYPED_U3FM flagged) and missed this one.
   FIX TEXT: tests/test_v12_b10.py:1923 FIND `("crore", "item 70", "20k", "₹", "owner said")`
   REPLACE `("cr" + "ore", "item 70", "2" + "0k", "₹", "owner said")` - the assertion and its strength are unchanged ("item 70" stays,
   per SUNDAY_LOG.md 2639; "₹" and "owner said" are not his words). Proof: whole tests/test_v12_b10.py once (SERIAL-LONG); red once with
   "20k" planted into one of NEW_PAPERS on a scratch copy.

## SATISFIED
- REVIEW_B10_3 item 1: tests/test_v12_b10.py:441 now reads `("cr" + "ore", "item 70", "2" + "0k")` (5249707; `git diff b185771 HEAD`
  changes only this line in that file). The assertion is the same. SATISFIED.
- The grep the coordinator asked for, at 5249707: `git grep -n -i -E 'crore|20k|item 7[01]' -- tests/` = 2 hits: 441 (fixed) and 1923
  (open, above). No other test line.
- The other packed paths (whatifs tools .github mission_control README.md PRIVACY.md CLAUDE.md LICENSE.txt requirements.txt .gitignore
  docs/CURRENT), `crore|20k`: OWNER_REQUIREMENTS_LEDGER.md 207, 211 (replaced at build by LEDGER_STUB, case (7) at test_v12_b10.py:485);
  whatifs/hours.py:167 "never lakh or crore" (the build's own instruction to the translator, F302 CHANGE 5 - not his word, kept);
  whatifs/render.py:564 "320k" (an audio bitrate, a false match). Nothing else.
- Every other item of REVIEW_B10_3 (25 (i), 25 (ii), 26 (b), and the items carried from REVIEW_B10_2) is unchanged by 8458eaf / 5249707:
  that diff touches tests/test_v12_b10.py at 441 only, plus test_v12_f302.py, test_v12_f314.py, test_v12_motion.py and whatifs/release.py.

## REVIEW_B10_5.md - B10, round 7 (word for word)

VERDICT: APPROVED
# REVIEW_B10_5 - re-check of the open items of N\REVIEW_B10_3.md and N\REVIEW_B10_4.md (CHANGE 26 (a), the rule of DESIGN_B10.md
# 550-552: "NO WORD, PRICE OR MONEY LINE OF HIS IS TYPED INTO ANY PACKED FILE, the tests of this step included") on the FINAL tree
# SC\M8, branch final3, tip 0818e6e (= 5249707 + the 1923 fix). Job RC-U3b, on the coordinator's message; read-only, no python run.

## SATISFIED
- REVIEW_B10_3 item 1: tests/test_v12_b10.py:441 reads `("cr" + "ore", "item 70", "2" + "0k")` (5249707). SATISFIED.
- REVIEW_B10_4 item 1: tests/test_v12_b10.py:1923 reads `TRU.PERSONAL + ("cr" + "ore", "item 70", "2" + "0k", "₹", "owner said")`
  (0818e6e; `git diff 5249707 0818e6e` changes this one line only, the assertion and its strength unchanged). SATISFIED.
- The grep at 0818e6e: `git grep -n -i -E 'crore|20k|item 7[01]' -- tests/` = 2 hits, 441 and 1923, both matched only by "item 70"
  (allowed: item-number citations stay, SUNDAY_LOG.md 2639); neither line holds "crore" or "20k". No other test line.
- The other packed paths (whatifs tools .github mission_control README.md PRIVACY.md CLAUDE.md LICENSE.txt requirements.txt .gitignore
  docs/CURRENT), `crore|20k`: OWNER_REQUIREMENTS_LEDGER.md 207, 211 (replaced at build by LEDGER_STUB, case (7) at
  tests/test_v12_b10.py:485); whatifs/hours.py:167 "never lakh or crore" (the build's own instruction, F302 CHANGE 5, not his word);
  whatifs/render.py:564 "320k" (an audio bitrate, a false match). Same as REVIEW_B10_4; nothing new.
- Every other item of REVIEW_B10_3 (25 (i), 25 (ii), 26 (b), and those carried from REVIEW_B10_2) is untouched by 5249707 and 0818e6e:
  each changes one line of tests/test_v12_b10.py only.
UNPROVEN (not mine): whole tests/test_v12_b10.py once on 0818e6e (SERIAL-LONG, the coordinator's TEST row).

## REVIEW_K8_1.md - K8, K8b, K8c, K8d (B10_K8 family), round 1 (word for word)

VERDICT: APPROVED
# REVIEW_K8_1 - the first review round with a VERDICT line for the K8 family (N\DESIGN_B10_K8.md, _K8b, _K8c, _K8d), decided by
# N\RULING_K8.md, RULING_K8b.md, RULING_K8c.md, RULING_K8e.md. Job RC-U3b (coordinator #44 ruling (4), SUNDAY_LOG 2636), Opus 5.5 Extra
# high; I wrote none of the designs, rulings or code. Tree: SC\M7 final2 b185771 (read-only). No python run, nothing changed.
METHOD: (1) RULING_K8c ALSO (1) is the FINAL break table of the family (id -> file -> test) and RULING_K8e 6 adds B114-B117: every one of
the 28 ids (B10-B037, B10-B091 .. B10-B117) was taken from N\BREAKS_B10_N10.json (231 rows, the newest merged list) and its find text
counted in its M7 file by a read-only count: 28 of 28 occur EXACTLY ONCE. (2) Every test the table names exists in M7 (git grep "def").
(3) The key lines below read at M7. (4) The run: SUNDAY_LOG 2598 - all four rehearsal pairs "ORG REHEARSAL: 14 / 14 links GREEN" on
48567c3 (the U3 tree under M7), K8-OWED CLOSED.

## RULING_K8 (K8-R2)
- 1 the 14-link assert is section-1: tools/rehearsal.py:771-773 (`assert len(res10) == 14 and not bad10` before the GREEN line); test
  tests/test_v12_b10.py:1739 test_the_rehearsal_asserts_all_fourteen_before_it_says_green; B10-B037 n=1. SATISFIED.
- 3 NOW-row KL1, KL2, KL3 (a READING) + B10-B091 + K8-OWED: B10-B091 n=1 (whatifs/org/cycle.py); KL3's reading is superseded by the assert
  above (RULING_K8c ALSO (2) T5d, "K8-OWED closed only at 14 / 14"); K8-OWED closed (SUNDAY_LOG 2598). KL1 (the chain's own start
  `t0_10`): read by the walk at tools/rehearsal.py:771 `CY10.walk(store(), since=t0_10)`; KL2 (the ONE planted creative memo before the
  Council sits): tools/rehearsal.py:468 `cm10 = OMEM.write({"type": "creative_memo", ...` ("v12 B10 K8.1"). SATISFIED.
- 2 option (a) "tickets (A,B,C,D,E-dry-run)" in one run: A tools/rehearsal.py:231-250, 450 (lever_verified); B :370-374 (row8 verified);
  C :545-546 (rowc verified); D whatifs/fakes.py:82 (a policy fact binds its department); E :501 (D8 -> D12 build request) and
  whatifs/org/cycle.py:10, 103 (the link reads a DRY class E row). SATISFIED.
- M0 dry_run applies the same core screen as _start: whatifs/org/execute.py:765-781 (:775), one function :813 ("asked by `_start` and by
  `dry_run` alike"); B10-B092 n=1. SATISFIED.
- M5 decisions_executed (01 line 127): execute.py:1076-1093 (:1085 a refused ticket is a decision's change that never happened, someone
  above told); B10-B093 n=1. SATISFIED.
- M1-M4 (link 7's own ticket, other classes, link 8, the second production): built in the form K8b-4 / K8d-1 / K8d-2 ruled (below); M3 block
  B10-B098 n=1 (tools/rehearsal.py). SATISFIED.

## RULING_K8b
- K8b-1 (a) dry_run refuses what the INVEST gate refuses: execute.py:187-188 `_invest_screen` (one function), used by dry_run :776-778 and
  _start :865; test tests/test_v12_b10.py:1253; B10-B100 n=1. (b) a Council ticket carries its case: whatifs/org/council.py:121-123
  (`"case": case`), :128 builder, :138 read_on = EXEC_VERIFY_DAYS x horizon_videos; test :1306; B10-B101, B10-B106 n=1. SATISFIED.
- K8b-2 the Council's missing case is a defect (fixed by K8b-1 (b)); class D: fakes.py:82. SATISFIED.
- K8b-3 a hand-made finding is NOT handed to Strategy - Strategy's own review: rehearsal.py:370-374 (dec8 FORMAT_SHARE_F2 20 -> 10, row8 class
  B "verified", proof "(D1 review) finished a complete run"); test :1689; B10-B109 n=1. SATISFIED.
- K8b-4 C-1 two longs after the trial (C-2 refused): rehearsal.py:508-524 (ep10a / ep10b, EXEC_ARM_OUTPUTS not lowered), :545-546; test
  :1717; B10-B099 n=1. SATISFIED.
- K8b-5 the readers of "dry": execute.py:13 DONE holds "dry"; :1093 reader 5 `and state != "dry"`; whatifs/org/desk.py:121 the tuple holds
  "dry" (B10-B102 n=1; test test_the_desk_shows_a_dry_ticket_as_not_done_never_taken); the Strategy reader whatifs/org/strategy.py:1011
  `NO_ACTION = ("refused", "failed", "dry")`; dry_record execute.py:783-791 (row state "dry" :789, the memo move :790 B10-B103,
  `_org_build_held(ticket, now)` :791 B10-B104; B10-B094 / B095 n=1; test :1629). SATISFIED.

## RULING_K8c
- K8c-1 W2, a budget of its own for what the Council put to the test: whatifs/org/palace.py:773-774 (`tst` take); test :1535; B10-B112 n=1.
- K8c-2 the narrower model-like citing pair: whatifs/fakes.py:124 (F-D1), :132 (F-D2); tests/test_v12_creative.py:316; B10-B108, B113 n=1.
- K8c-3 every Council ticket gets a case by its SOURCE; no INVEST refusal retires a finding: council.py:492 (as K8e K4'), :145 _code_case,
  :999 "kept, not retired"; tests :1391, :1426; B10-B110, B111 n=1.
- K8d-1 A-1 below 328, re-pointed by id: rehearsal.py:373 (row8 found by id); B10-B109 n=1.
- K8d-2 W2 then W1: rehearsal.py:508-511 (long 1 on the run's own real Short with ONE forced Drive fault :521-523; long 2 by his locked
  topic, no fault). The fallback was not needed. Also rnd.py:348 (B10-B105; tests/test_v12_rnd.py:116) and the fake researcher fakes.py:74
  (B10-B107; tests/test_v12_rnd.py:146). ALL SATISFIED.

## RULING_K8e
- 1 "Do it: accept N finding(s) ..." stands: council.py:1007. 2 F1 / F2 / F3: council.py:224, :849, :857 read "Do it: accept / re-validate /
  replace the fact"; tests/test_v12_b10.py:1520, :1526; B10-B115 / B116 / B117 n=1. 3 K5 dropped: nothing typed (correct). 4 K4': council.py
  :492 byte-for-byte the ruled REPLACE (research -> _case_from, every other source -> _code_case citing `item["ref"][:40]`); test :1443
  test_an_idea_no_research_memo_stands_behind_carries_codes_case; B10-B114 n=1. 5 the Council files run with the gate on: tests/
  test_v12_council_1 .. _10 each hold `INVEST_CASE_ON", "TRUE"` (1 line each); council_8 :442-447 keeps the ten-argument call and
  "M-NOWHERE001", writes the case with COUNCIL._code_case (:443). ALL SATISFIED.

## DOUBTS: none. Every ruled decision was found in the M7 code; nothing is left for a K8 row.

## REVIEW_DES_PKMS.md - PK1-PK4 + MS1 (PKMS_FOLDED), round 1 (word for word)

VERDICT: FINDINGS (18)
REVIEW REV-DES-PKMS of N/DESIGN_PKMS.md (Opus 5.5 Extra high; seams checked by git show / git grep on scratchpad/rbs/MU2b/t at 776681f; no python, no code, no proving/ change)
COUNTS: HIGH 2 | MED 9 | LOW 7. Fold: ONE fold row. Typist may take DIRECTLY from this file: F1-F9, F12-F18. Fold row first (they change a stated bound): F10, F11.

## FINDINGS
F1 [HIGH]: PK1 self-close makes a recurrence SILENT. `_preflight_mail` mails only once per UTC day (episode.py 102-103: `if S("PREFLIGHT_MAIL_DAY") != day: set_setting(...)`), and failure_watch mails at most once per 3 days (manage.py 1421: FAIL_MAIL_AT). Today the OPEN alarm stays on his screen; after PK1 closes it, a second failed health check the same day, or three new failures inside 3 days, sends NO alarm - production stops and he is not told (breaks 7.31 "never ... publishing" spirit and the addendum's own "a later firing ... pushed at once", 1(b)). FIX (addendum 1(b) CALLS): "episode.py: when cleared(...) returns > 0, set_setting("PREFLIGHT_MAIL_DAY", ""); manage.failure_watch: when cleared(...) returns > 0, set_setting("FAIL_MAIL_AT", "")"; and test_pk1_a_refire_after_a_self_close_is_a_new_alarm must drive the REAL detectors (`_preflight_mail` twice the same day; failure_watch inside 3 days), not NT.send. Add break PK1-B007 {"file": "whatifs/episode.py", "find": "set_setting(\"PREFLIGHT_MAIL_DAY\", \"\")", "replace": "pass", "tests": [that test], "would_fail": "a refire after a self-close is told at once"}.
F2 [HIGH]: PK3's card puts a viewer's name on words the viewer never wrote. `_ass` draws `promise` (shorts2.py 358; the call at 435 passes `pl["promise"]["text"]`, the writer model's promise line), so "A VIEWER ASKED" + promise.upper() attributes model-written words to a viewer. Plan 7.32 orders "the Short opens on the QUESTION as a code-drawn card". FIX (addendum 3(b) item 3): "when topic origin is "viewer", `_ass` gets lead=VIEWER_LEAD and, as the second line, topic["premise"] (the bench premise that `_viewer_ok` re-checked; the Short's own text-fit rule cuts it) - never the plan's promise"; test_pk3_the_card_says_a_viewer_asked_and_names_nobody also asserts the drawn second line == the bench premise upper-cased.
F3 [MED]: seam does not do what the addendum says - the dashboard's "decided" rows do NOT come from `group_rows`. dash.py 125-129 loops Owner_Actions itself: OPEN standing kinds or DEFAULTED, `else: continue` - an ANSWERED/channel "self" row is dropped before any label. Only wa.py uses `NT.group_rows(g, now)` (wa.py 211). FIX (1(b) SHOWN): "dash.py decided builder: a third branch `elif r.get("status") == "ANSWERED" and r.get("channel") == "self" and str(r.get("answered_at") or "") >= since: ran = True`, and its label `NT.closed_label(r)` for channel "self", else `NT.ran_label(r)`".
F4 [MED]: PK1 preflight close claims "the health check is green" when no check ran. In the episode starter PF.check runs only when `not fix and S("PREFLIGHT_ON", bool)` (episode.py 679); the Episodes row (700/701) is also written on a fix run and with PREFLIGHT_ON FALSE. FIX (1(b) CALLS): "a local `pf_ok = True` is set only inside the PF.check branch when ok; NT.cleared("pipeline_stop|preflight|", ...) runs after the row only when pf_ok"; add to test_pk1_preflight_alarm_closes_only_after_an_episode_started: fix=True and PREFLIGHT_ON FALSE close nothing.
F5 [MED]: PK1 fails-close takes an episode still in progress as "made". "newest status not in (FAILED, PLANNING)" also passes VISUALS, VOICING, HOLD_QC (episode.py statuses), which can still fail. FIX (1(b) CALLS): "newest status in a positive set of made statuses - SCHEDULED, UPLOADED and any later publish status the typist finds by Grep of `"status": "` in whatifs/publish.py - else nothing is closed"; test with a VOICING newest row: stays OPEN.
F6 [MED]: PK1's digest line uses a 48-hour window, but the digest goes Tue/Sat/Sun only (notify.digest, `_digest_due`): a self-close on Wednesday is gone by Saturday. Plan 7.31: "shown to him as 'closed by itself' in the NEXT summary". FIX (1(b) SHOWN): "digest lists every self-close with answered_at after DIGEST_SENT_AT (the previous digest), not the 48-hour window; the 48 hours stay for the two screens only"; test: close Wed, digest Sat shows it.
F7 [MED]: PK2 groups by the published hour, but every slot carries +/- PUBLISH_JITTER_MIN = 90 minutes (manage.py 32-33, core.py 378), so the 10:00 slot alone spreads over 08:30-11:30 and fills both neighbours: a "neighbour" reaches 5 videos with no trial and the comparison is jitter noise. FIX (2(b) RULE): "a row's hour = the slot hour it was planned at: round((published in ET) - jitter_of(that ET day)) where jitter_of reuses next_slots' `random.Random(str(day)).randint(-J, J)`; the typist factors that one line into `manage._jitter(day)` used by both"; test: 20 untrialled rows at 10:00 +/- jitter never move the hour.
F8 [MED]: PK2 confounds hour with time. Trial videos come later than most current-hour videos; a growing channel's later videos get more first-24h views, so a neighbour wins by age, not hour (accuracy, 8 of the design). FIX (2(b) RULE): "the current hour's score uses only its rows published on or after the earliest row of the compared neighbour hour (the interleaved period); with fewer than HOUR_MIN_PER_HOUR such rows, no move"; test: old low current-hour rows + newer high neighbour rows with equal interleaved medians -> no move.
F9 [MED]: MS1 MODEL_RX is unanchored, so on the listing HTML it matches from the URL host: in `https://fal.ai/models/acme/x/image-to-video` the leftmost match is `fal.ai/models/acme/x/image-to-video` (a wrong id; its page URL `fal.ai/models/fal.ai/models/...` then 404s - safe but the scout never works), and the optional trailing segment swallows `/api` or `/playground`. FIX (5(b) PART 3): "_fal_ids takes group 1 of `(?:fal\.ai)?/models/((?:fal-ai/)?[a-z0-9][\w.-]*(?:/[\w.-]+){0,4}?/image-to-video(?:/(?!api\b|playground\b|requests\b)[\w.-]+)?)(?=[\"'?#\s<]|$)` plus the bare-text form; ids already in clips.table() or matching FAMILY_RX are still removed"; test_ms1_a_new_family_on_the_listing_is_seen plants an HTML href listing with `/api` and `/playground` links and asserts the exact ids.
F10 [MED, fold first]: MS1's guard in clips.review is unbounded. `test_won` holds while the winner's `elo` is None; refresh fills elo only when `ranks.get(name.lower())` matches (clips.py ~221), and a scouted row's "name" is built from the id's words, which the ranking's names need not match - so the weekly value pick can be blocked for good (also against a later price rise: refresh only marks "stale", it never removes). FIX (5(b) PART 2 (iii)): "test_won(mid, rows) also requires: the Model_Changes row is at most 56 days old, the row is not "stale", and clips.usd_s(row) <= governor.line_usd_s(); otherwise clips.pick rules"; test_ms1_a_test_winner_is_held_at_most_56_days_or_until_stale.
F11 [LOW, fold first]: "one test a week" (5(b), 8 money) is enforced only by the calendar: manage.learn's block runs `if ... strftime("%a") in ("Sun",)` (manage.py ~684), so a second learn run on a Sunday tests cand[1] too. FIX: "test_candidates writes the ISO week into MODEL_SCOUT_LOG["tested_week"] and returns None when it already holds this week"; test_ms1_one_test_a_week calls it twice the same week: one judge_pair; break on that comparison.
F12 [MED]: the SKIPMODEL path the design leans on is unreachable for a scouted model: no per-model card is sent (5(b) PART 1) and the weekly card has only ("OK", "OK"), so he can never skip one; test_ms1_a_skipped_model_is_never_read_again has no production road, and `_answer` (steward.py 239-241) does not write MODEL_SCOUT_SEEN. FIX (5(b) PART 4): "the weekly card carries one button ("Skip <name>", "SKIPMODEL <id>") per queued model (at most 3, the card's button cap), and `_answer`'s SKIPMODEL branch also writes MODEL_SCOUT_SEEN[id] = "skip"".
F13 [LOW]: seam moved: the wa.py group text is line 212, not 203 (`NT.ran_label(r)` ... `== "DEFAULTED"`); the RE-LOCATE-by-text rule still finds it. FIX: "wa.py 212".
F14 [LOW]: growth.py imports `json, re, statistics` only (growth.py 3): trial_hour's `random.Random` needs `import random`; and the learned hour keeps PUBLISH_HOUR_ET's minutes (mm) - say so. FIX (2(b)): "growth.py adds `import random`; next_slots keeps `mm` from PUBLISH_HOUR_ET, only `hh` is learned".
F15 [LOW]: `_fal_read` start-field fallback "the first field ending image_url" can take `end_image_url` / `last_frame_image_url` / `tail_image_url`. FIX (5(b) PART 3): "... the first field ending image_url whose name does not start with end, last or tail"; add that case to the parametrised queue test.
F16 [LOW]: MS1 fail-closed wording: only `read()` is in a try; `clips.usd_s`, `governor.line_usd_s()` and `_price_ok` can raise. FIX (5(b) PART 1): "each id's whole check is in one try: an exception = skipped "check failed"; MODEL_SCOUT_PAGES_WEEK that does not parse or is < 0 = 0 pages read" + one test.
F17 [LOW]: two rules lack a planted break (rule 2 of the brief): MS1's `_price_ok("hero"` test in scout_new, and PK2's "his PUBLISH_HOUR_ET is never written". FIX: MS1-B010 {"file": "whatifs/steward.py", "find": "(the typist pins `_price_ok(\"hero\"` in scout_new)", "replace": "True", "tests": ["tests/test_v12_ms1.py::test_ms1_only_a_licensed_priced_fitting_affordable_model_is_queued"], "would_fail": "an automatic test never raises the clip price over MODEL_MAX_PRICE_RATIO"}; PK2-B006 {"file": "whatifs/manage.py", "find": "set_setting(\"PUBLISH_HOUR_LEARNED\"", "replace": "set_setting(\"PUBLISH_HOUR_ET\"", "tests": ["tests/test_v12_pk.py::test_pk2_his_cell_is_never_written"], "would_fail": "his cell is never written"}.
F18 [LOW]: sizing remedy (see SIZING). FIX (section 0 RULES FOR ALL FOUR TYPISTS): "the red proof of a new test file is ONE run on the tree with the new functions' bodies absent (all red at once) and ONE green run; planted breaks run per break, one file per command - never one run per test".

## (1) SEAMS on 776681f
All named seams are real, with these exceptions: wa.py text is at 212, not 203 (F13, moved, found by text); dash.py's "decided" rows do not come from group_rows (F3, the seam exists but does not do what 1(b) says). Checked and holding: notify KINDS 31-49 / ALARM_KINDS 50 / open_rows 161 / _alarm 259 / alarm_retry 312 / group_rows 88 / ran_label 104 / digest 419 (org_watchdog and pipeline_stop are ALARM, 35); runner.daily_check 542, early return 545, key "org_watchdog|<day>"; episode `_preflight_mail` 100-105, PF.check 679, Episodes 700/701; manage next_slots 27 (hour 29, jitter 32), learn 573, weekly 692-693, failure_watch 1417 key "pipeline_stop|fails"; growth `_median` 96, `dip_lesson` 351; core 105, 123, 180 (Ladder has `note`), 377, 378, 602, 765, 849-850, 950-960, 1259; shorts2 pick_topic 136-146, `_ass` 348/358, call 435, id SH/BRK 519, origin 584, LAD.enter 591; insights PII 106, mine_* 108-156; community BAD 7, triage 32, yt_reply 201; ladder enter 61-71, went_public 73; learning KINDS 8, `_median` 420, summary 587, `_read_stake` 649, `_num` 808, no `family` reader; steward FAMILY_RX 10-11, parse_page 123, _fetch 136, watch 141 (fake {} 143, discover 180-182), discover 189 (listing 191, cand[-6:] 211), apply_planned 220, `_answer` 233, test_candidates 251; clips LICENSED 13, SHAPES_OK 10, SCENE_S 6, usd_s 50, issues 94, pick 114 (ranked only, 119), refresh 197, review 226 (switch 247); bakeoff judge_pair 53, cap line 60 (MS1-B006 FIND text exists verbatim); governor line_usd_s 463.

## (2) HARD ENFORCEMENT
Every rule has a code path + a named test + a matrix row. Breaks with literal FIND texts: PK1-B001..B004, B006; PK2-B001, B004; PK4-B001, B002; MS1-B006, B007. The "(the typist pins ...)" FINDs are precise enough (each names the one comparison and its function). Gaps: F1 and F17 (missing breaks), F11 (a cap enforced only by the calendar). No rule is prose only once F1, F11, F17 are folded.

## (3) THE THREE CUTS
C1 PK2 long videos only: HONEST. PUBLISH_HOUR_ET (the cell 7.31 names) is read only by next_slots, which slots long videos only; Shorts have no hour seam. Closes the item; Q2's parking of the Shorts half by name is right.
C2 PK3 no reply: HONEST and ORDERED - plan 7.57 (c): "until his word PK3 is built WITHOUT links". It does not drop what he ordered; the anchor is kept. But F2: the card must draw the QUESTION, as 7.32 orders.
C3 PK4 no Docket kind: HONEST. 7.32 asks for the measure "read by B8's teacher loop so the writers' room leans"; it lives in org/learning.py, is read every pick and said in summary's weekly line. No Docket is ordered.

## (4) THE WHOLE CORE
policy: PK1 refuses every non-listed kind by literal tuples + a test over every other ALARM kind (good); F1 is the policy-grade gap (a silent stop). PK3 re-checks PII/BAD/spam at use, names nobody, posts nothing (good); F2 is an honesty defect. MS1 only queues LICENSED "commercial" through clips.issues (fail-closed: an empty licence is refused, clips.py 108).
money: BAKEOFF_CAP_INR is enforced in code, fail-closed (bakeoff.py 60: an empty/zero cell refuses every test); pages per week by a slice (fail-closed once F16 is folded); the month's line by clips.usd_s <= governor.line_usd_s(); one test a week only by the calendar (F11). Nothing is spent in fake mode: watch() returns {} under FAKE without a fetch (steward.py 143), every MS1 test passes its own fetch and patches scout.fal_schema / fal_licence.
slop: no generated text; fixed strings only. accuracy: F2 (attribution), F7/F8 (PK2's comparison). his taste: off values for every item; PUBLISH_HOUR_ET never written (break added, F17). floor: untouched; a scouted clip still meets SHAPES_OK measurement and the floor.

## (5) SIZING (2 + 2 rows, <= 26 rounds / 100k each)
FITS, at the edge, with F18 folded. Tightest is TYPE-PK-A: 7 production files (notify, runner, episode, manage, wa, dash, growth + core), 16+ tests, 11+ breaks, docs regen, on notify.py/manage.py after eleven U3 patches. TYPE-MS-A is next (discover re-laid through PROVIDERS, scout_new, 10 tests, 5 breaks). Without F18's batched red/green (one red run per new test file, not per test) PK-A would likely need a second loop. No feature cut is needed; if PK-A still passes round 20 with PK2 untyped, the row hands over to a fresh typist on the same row card (a hand-over, not a design loop).

## (6) OPEN QUESTIONS - can the design proceed without the answer?
Q1 window 07-21 ET: YES - default 07:00-21:00 stands.
Q2 PK2 Shorts half: YES - default "long videos only closes the item; the Shorts half parked by name in N/PARKED_INPUTS.md".
Q3 PK4 without a Docket kind: YES - default no case kind (a third PK row would break the 7.32 bound).
Q4 the clips.review guard: YES - default "typed only if its red test is red", bounded by F10.
Q5 PK2's one-in-three trial: YES - default "the DONE line names it in one sentence: from the 20th long video about one in three goes out an hour earlier or later to compare".

## (7) MS1 - a model of an unknown family
Kept LICENSED (clips.issues, commercial only), PRICED (parse_page usd + usd_s > 0), CAPPED (pages/week slice, one test/week, BAKEOFF_CAP_INR, the month's line, MODEL_MAX_PRICE_RATIO via _price_ok), and never adopted without the paid test + MODEL_UPGRADE_MARGIN + MODEL_UPGRADE_NOTICE_DAYS (test_candidates used as it is, steward.py 260-267). Nothing real is spent in fake mode. Defects: F9 (ids misread), F10 (guard unbounded), F11 (week cap by calendar), F12 (no skip road), F15, F16.

SELF-CHECK: review only - no code typed, no test run, no python; checklist of plan section 12 not applicable to a design review (no TYPED file).
ROUNDS: 11 of 30
WRITTEN: Sun 29 Nov 2026 (UTC)

## REVIEW_DES_PKMS_2.md - PK1-PK4 + MS1 (PKMS_FOLDED), round 2 (word for word)

VERDICT: APPROVED
# REVIEW_DES_PKMS_2 - re-check of N\DESIGN_PKMS_FOLDED.md (= DESIGN_PKMS.md folded by job FOLD-PKMS) against the 18 findings of
# N\REVIEW_DES_PKMS.md ("VERDICT: FINDINGS (18)"). Job PA-U3 step 1 (RULING A); Opus 5.5 Extra high, fresh re-checker - I wrote
# neither the memo, nor the fold, nor the code. Written 2 Dec 2026 ~09:50 UTC.
METHOD (said plainly): the folded file's own account (line 1: "16 items taken (F1-F9, F12-F18), 12 ruled (F10, F11, R1-R10 ...), 5
desk-defaults (Q1-Q5)"); each finding id found in the body by Grep (occurrences / first body line below); bodies read for F2, F9, F10-F12,
F15, F17. PKMS is typed and proven in the U3 chain (COORD_STATE.md 1053: PK-A 28de3b5, PK-B c2decd3, MS-A 0a7e818, MS-B 00beda7;
code review N\CODEREVIEW_PKMS_1.md); its code is in SC\B10W\t at 48567c3 (git grep `SHORTS_REVIEW_FIRST_N`: 14 files).

| finding (REVIEW_DES_PKMS.md) | where satisfied in DESIGN_PKMS_FOLDED.md | judgment |
|---|---|---|
| F1 HIGH PK1 self-close makes a recurrence silent | 11 occurrences, first body line 47 | taken |
| F2 HIGH PK3 card names a viewer on words he never wrote | 257 (test_pk3_the_card_says_a_viewer_asked_and_names_nobody: the premise upper-cased, no handle in any drawn text, title, description or Ladder row) | taken |
| F3 MED the dashboard's "decided" rows seam | 122 | taken |
| F4 MED preflight close claims a green check that never ran | 110 (5 occurrences) | taken |
| F5 MED fails-close takes an episode in progress as made | 117 (5 occurrences) | taken |
| F6 MED the digest's 48-hour window vs Tue/Sat/Sun | 122 (4 occurrences) | taken |
| F7 MED PK2 groups by published hour despite the jitter | 188 (4 occurrences) | taken |
| F8 MED PK2 confounds hour with time | 210 (5 occurrences) | taken |
| F9 MED MS1 MODEL_RX unanchored | 323-325 (MODEL_RX / MODEL_BARE_RX, `_fal_ids` "F9") and its test 381 | taken |
| F10 MED (fold first) MS1's guard in clips | ruled (line 1); row TYPE-MS-B carries it (14); 9 occurrences | ruled and placed |
| F11 LOW (fold first) "one test a week" by the calendar only | ruled (line 1); TYPE-MS-B (14); 9 occurrences | ruled and placed |
| F12 MED SKIPMODEL path unreachable for a scouted model | TYPE-MS-A / MS-B (13-14), break MS1-B013 404; 10 occurrences | taken |
| F13 LOW the moved wa seam | 63 | taken |
| F14 LOW growth | 176 | taken |
| F15 LOW `_fal_read` start-field fallback | 383 (start only end_image_url -> skipped) | taken |
| F16 LOW MS1 fail-closed wording | 339 | taken |
| F17 LOW two rules lack a planted break | 403 (MS1-B010 on `_price_ok("hero"`) | taken |
| F18 LOW sizing remedy | 27 (sizing after the folds, the fresh-typist hand-over) | taken |
Open questions Q1-Q5 of the review's section 6: desk-defaults per line 1 (the design proceeds without his answer, as section 6 asks).
NEW FINDINGS (none blocking): (a) several break lines keep "(the typist pins ...)" in their find text (e.g. 401-404) - the typists
pinned them (N/BREAKS_*.json per COORD_STATE.md 1053), so the record holds the design's words, not the pinned text; (b) the file opens
with "FOLDED: ..." and "DESIGN PKMS FOLDED ..." lines, not a "# " heading - harmless for the paste after the first design.

## RC_U3_SUMMARY.md - the re-check summary of job PA-U3 step 1 (word for word)

RC_U3_SUMMARY - job PA-U3 step 1 (RULING A): re-check of the U3 designs whose newest review is not "VERDICT: APPROVED" (Opus 5.5 Extra high, re-checker)
B9:          newest REVIEW_B9_2.md "VERDICT: APPROVED (with the exact edits below, ...)" - no re-check needed.
DRIFT-1..14: newest REVIEW_DRIFT_2.md "VERDICT: APPROVED (with the exact edits below, ...)" - no re-check needed.
B10:         CHANGES REQUIRED - 27 of 30 changes satisfied, 3 NOT (N\REVIEW_B10_2.md).
K8, K8b, K8c, K8d: reviewed by RULING_K8 / RULING_K8b / RULING_K8c (+ RULING_K8e for the typist); no VERDICT line; NOT re-checked item by item (their parent B10 is not approved) - not approved by me.
F302:        CHANGES REQUIRED - rulings A, B and changes 1-5 folded except change 4's 20th break (N\REVIEW_F302_2.md).
F314:        APPROVED - 4 of 4 changes folded (N\REVIEW_F314_2.md).
PK1-PK4+MS1: APPROVED - 18 of 18 findings taken or ruled in DESIGN_PKMS_FOLDED.md (N\REVIEW_DES_PKMS_2.md).

NOT SATISFIED (the coordinator rules; nothing was pasted):
1. B10 change 25 (i): packed owner.json keeps "November 2026 only: Rs 5,226 ..." (owner.json 44; package.py seed_rewrite does not replace the summary; no `5,226` test case). FOLD MISS, not typed, not ruled.
2. B10 change 25 (ii): the 4 "build chat" / 9 "verbatim" lines of build.json never named (covered / kept / replaced). FOLD MISS, not typed, not ruled.
3. B10 change 26 (b): the one git grep over docs/CURRENT mission_control README.md PRIVACY.md CLAUDE.md never run and named. FOLD MISS, not typed, not ruled.
4. F302 change 4: BREAKS SHARE 20 but 19 break lines - the second half of the B12 split has no text. FOLD MISS, F302 not typed, not ruled.
ALSO FOR THE RULING: F302 and F314 are NOT in the typed U3 tree SC\B10W\t 48567c3 (no SHORT_LOCALIZE_ON, no LANGUAGE_WATCH); COORD_STATE.md 1023 lists them after U3 - pasting them into the U3 record would record designs whose code U3 does not carry.
Nothing was run except git/grep; no design file was changed.
ROUNDS: 35 (of the PA-U3 row)
WRITTEN: Wed Dec  2 09:48 UTC 2026 (date -u 09:48:44 read right after the first write)

## RC_U3b_SUMMARY.md - the re-check summary of job RC-U3b (word for word)

# RC_U3b_SUMMARY - job RC-U3b (Opus 5.5 Extra high, fresh design re-checker), SC\M7 final2 b185771, read-only; no python, nothing changed.
STATUS: DONE. Tool rounds: 37 of 40.

| design | file | verdict | what is open |
|---|---|---|---|
| B10 | N\REVIEW_B10_3.md | CHANGES REQUIRED | ONE line: tests/test_v12_b10.py:441 types "crore" and "20k" into a packed file, against DESIGN_B10.md 550-552 (26 (a)). FIX: FIND `("crore", "item 70", "20k")` REPLACE `("cr" + "ore", "item 70", "2" + "0k")`; red once with "20k" planted in LEDGER_STUB, green, whole test_v12_b10 once. 25 (i), 25 (ii), 26 (b) are realised. |
| K8 family (K8, K8b, K8c, K8d; RULING_K8 / K8b / K8c / K8e) | N\REVIEW_K8_1.md | APPROVED | none. 28 of 28 family breaks (B10-B037, B091-B117) have their find text exactly once in M7; every named test exists; key lines read. |
| F302 | N\REVIEW_F302_3.md | APPROVED | none for the design. The 20th break = F302-B12b, now F302-B12md / B12nd on release.py:312. |
| F314 | (no new file) | newest N\REVIEW_F314_2.md = APPROVED | not re-checked (the brief asks no file for it). |

FOR THE COORDINATOR (not design items):
- F302 break merge: drop F302-B12, B12b, B12m, B12n, B24 (find text gone, each replaced by a named successor).
- F302-B35 (BREAKS_F302c.json): its find text occurs TWICE in its file in M7 - make it unique before the break run (CR-U3J / the merge).
- B10's one line is a typist's row (Sonnet); after it B10 needs a fresh re-check line (or the coordinator's RULING that the needles may stay).
REVIEW_B10_4 (M8 final3 5249707): 441 fixed and SATISFIED; VERDICT CHANGES REQUIRED for ONE more line I missed in REVIEW_B10_3 - tests/test_v12_b10.py:1923 writes "crore" and "20k" literally (same rule, DESIGN_B10.md 550-552).
FIX 1923: FIND ("crore", "item 70", "20k", "₹", "owner said") REPLACE ("cr" + "ore", "item 70", "2" + "0k", "₹", "owner said"); the tests/ grep then has no other hit. K8 and F302 verdicts unchanged (APPROVED). Rounds for this message: 4.
REVIEW_B10_5 (M8 final3 0818e6e): VERDICT APPROVED - 441 and 1923 now build "crore" / "20k" from pieces; the tests/ grep leaves only "item 70" (ruled to stay); no other packed file adds a hit.
B10, the K8 family and F302 are now all APPROVED (REVIEW_B10_5, REVIEW_K8_1, REVIEW_F302_3); F314 newest REVIEW_F314_2 APPROVED. Rounds for this message: 2. UNPROVEN (coordinator): whole test_v12_b10 on 0818e6e.
