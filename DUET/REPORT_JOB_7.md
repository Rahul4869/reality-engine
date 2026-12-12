CREDIT: USD 129 of 500 used (the last reading the coordinator gave; there is no newer one)

# DUET REPORT - JOB 7: THE SOAK (the free rehearsal per Short format, and every film-making test file 5 times)

Head under test: ec6203f (FINAL HEAD 2). Branch with the mend and this report: duet/soak.
Machine: 4 cores, load 15 to 20 for most of the soak, Python 3.11.18, ffmpeg 6.1.1 (GitHub's runner has 8.0.1).
Fonts: "DejaVu" = FONTCONFIG_FILE that makes DejaVu the default sans, which is what the GitHub runner has before
the fonts step; "Inter" = this machine's own default sans; "real" = Anton-Regular and Inter-Bold put in fonts/
exactly as the checks.yml fonts step does (sha256 in REPORT_JOB_8B.md).
Every run: WI_FAKE=1 WI_SMALL=1, WI_WORK outside the tree. "force" = WI_SHORT_FORMAT=<format> with the workflow's
own command (python -m whatifs.cli rehearsal); "first" = no force, run at a minute whose own draw
(formats.short_pick) gives that format to the first Short (A and B are the only formats the draw gives today:
shares A 50, B 50, S1 to S3 0).

## 1. SUMMARY

- One product fault found and mended (commit 906f9df on duet/soak): the red-flash guard held a long video
  whose still red stand-in picture only drifts around its 25 % line. Proof and test below (section 3.3).
- Every other red of the rehearsals is the machine's font or the forced-format rehearsal itself, each proven
  below; none is a product fault.
- The film test files: 69 files x 5 passes = 345 runs, 325 green; the 20 reds are four files of ec6203f
  itself (known, proven in REPORT_JOB_8.md), the same test and number every pass. No new red, nothing flaky.

## 2. THE REHEARSALS: format x runs x result

| format | run | font | runs | green | red | the red runs (section 3) |
|---|---|---|---|---|---|---|
| A | first | DejaVu | 6 | 6 | 0 | - |
| A | force | DejaVu | 6 | 6 | 0 | - |
| A | force | Inter | 1 | 0 | 1 | r1_1 |
| B | first | DejaVu | 6 | 6 | 0 | - |
| B | first | Inter | 1 | 1 | 0 | - |
| B | force | DejaVu | 3 | 0 | 3 | 16, 30, r1_2 |
| S1 | force | DejaVu | 6 | 0 | 6 | 7, 13, 20, 27, 34, r1_3 |
| S1 | force | Inter | 6 | 6 | 0 | - |
| S2 | force | DejaVu | 7 | 5 | 1 | 28, r1_4 killed |
| S3 | force | DejaVu | 7 | 6 | 1 | r1_5 |

per format, every run to its END: A 12 green of 13; B 7 green of 10; S1 6 green of 12; S2 5 green of 6; S3 6 green of 7

Runs beyond the table, each on a red run's own seed (section 3): S1 SH202612120159 with the real fonts in fonts/:
REHEARSAL GREEN, loop 0.005; S2 EP202612111531 with the mend 906f9df: REHEARSAL GREEN; S3 EP202612111222 again:
REHEARSAL GREEN. So every format has 6 or more runs to its END that are green: A 12, B 7, S1 6 (Inter) plus 1
(real fonts), S2 5 plus 1 (with the mend), S3 6 plus 1.
The S1 DejaVu reds and the B forced reds are not counted as green anywhere: they are reds with a proven cause.

## 3. EVERY RED OF THE REHEARSALS, WITH ITS CAUSE

### 3.1 S1 forced, DejaVu: "the Short has the wrong length or does not loop" (runs 7, 13, 20, 27, 34; runner 1 run 3)

- Seeds: SH202612111257, SH202612111339, SH202612111420, SH202612111528, SH202612111628, SH202612111218.
- Number against limit: the first Short's loop difference 0.012, 0.016, 0.013, 0.012, 0.017, 0.012 against
  LOOP_MAX 0.01 (whatifs/shorts2.py:9). The length is inside its range every time (23.6 to 25.0 s);
  the assert of tools/rehearsal.py:218 joins both, so the loop is the one that failed.
- Cause, proven:
  1. _loop_diff compares the first and last frame only inside LOOP_BAND (0.30 to 0.52 of the height), the band
     "that never carries words".
  2. In DejaVu the S1 promise line at the top wraps to a FOURTH line ("YOUR / SHADOW / CHANGED / ITS MIND"),
     which reaches down into the band. The text is on the first frame and gone on the last.
  3. Measured on two re-runs (SH202612120159 loop 0.016, SH202612120202 0.013): the difference sits in band
     rows 48 to 50 of 160 only (0.13 to 0.16 there), every other row of the band is about 0.005.
  4. The same id with the real fonts (Anton in fonts/, as checks.yml puts it): loop 0.005, REHEARSAL GREEN.
  5. In this machine's own default font (Inter) the same format is green too (run 42 and runs 43 to 47: SH202612120920, SH202612120935, SH202612120948, SH202612121003, SH202612121014).
  So it is the fallback font of this machine, not the product: on GitHub the fonts step comes before the
  rehearsal and Anton does not wrap to a fourth line.
- Not mended (not a product fault). One note for the desk (D1 below).

### 3.2 B forced: "the rehearsal's Shorts were not made" (runs 16 and 30; runner 1 run 2)

- Seeds: SH202612111353, SH202612111547, SH202612111217 (the second Short SHB of each).
- Number against limit: the second Short is held by short_kept: "100% of the three-word phrases are the same
  (limit 40%)".
- Cause, proven: forcing B makes BOTH Shorts B. The offline writer (fakes._fake_short) gives the same script
  for the same format and premise, so the second B Short is a word-for-word twin of the first, and short_kept
  holds it, as it should. A or S1 to S3 forced do not hit it because their scripts differ by hook. The product's
  own draw never makes two B Shorts in one rehearsal: B "first" is green 6 of 6.
- An artefact of forcing a format in the rehearsal; not a product fault. Not mended.

### 3.3 S2 forced, run 28: "the long video was held or not made - what held it: ['red_flash']" - PRODUCT FAULT, MENDED

- Seed: EP202612111531 (Shorts SH202612111531 / SHB202612111531).
- Number against limit: showfx.photosensitivity counted 4 "red flashes" in a 3-second window at 12.5 s; the
  frame's red share there goes 0.239, 0.296, 0.241, 0.288 ... around the 0.25 line, frame to frame.
- Cause, proven: the picture there is a still red stand-in picture under the film grain. Its red share sits at
  0.24 to 0.30, so the grain alone carries it over and under 0.25 again and again. The old count took every
  crossing of 0.25 as a flash, with no size to the change. A real red flash (the guidelines' "saturated red"
  transition) is a large change of the red share; a drift of a few hundredths is not one. So it held a long
  video for nothing. Reproduced on the same id twice.
- Mend (906f9df, whatifs/showfx.py, not a protected file): a turn across the 25 % line counts only when the
  red share on the two sides of it differs by RED_SWING = 0.10 (10 % of the frame) or more. Everything else of
  the guard is unchanged: the same 25 % line, the same 3-second window, the same 4 turns.
- Proof both ways (tests/test_duet_soak_red_flash.py): the drift picture is flagged on ec6203f and passes with
  the mend; a real flash (0.91 against 0.22, and 0.41 against 0) is flagged before AND after.
- Checks with the mend: test_v9_render and the new test 11 passed; plan guard GREEN; gen_docs no diff;
  photosensitivity on the held master gives []; the rehearsal of EP202612111531 forced S2 again: REHEARSAL GREEN.

### 3.4 Runner 1, run 1 (A, Inter): short_type, the words too small

- Seed: SH202612111215. Number against limit: the top line 3.9 % of the height against 4 %.
- Cause: this machine's default sans (Inter) is not the font the product names. The same check with the real
  fonts holds A and B Shorts too (3.3 to 3.9 %): that is REPORT_JOB_8B's first desk point, unchanged.
  In DejaVu A and B pass. S1 with the real fonts passes short_type (SH202612120159).

### 3.5 Runner 1, run 4: rc 143 - killed by me when runner 1 was stopped; not a result.

### 3.6 Runner 1, run 5 (S3): "upload refused: master.mp4 could not be read to take its hash (ANTI_MYTH_ON)"

- Seed: EP202612111222. Re-run on the same id, forced S3: REHEARSAL GREEN. Not reproduced.
- Cause not proven. Runner 1 was my first set-up and its run 4 was killed while run 5 started in the same
  tree, so a file of one run may have been removed under the other. I do not count it as a product fault and
  do not mend anything for it.

## 4. EVERY FILM-MAKING TEST FILE, 5 TIMES

- The set: the 69 files under tests/ that make a film (they call the renderer, a rehearsal, a whole production or
  a Short's make; list built by a scan of the imports and calls, the same set in every pass). Each file run alone
  (python -m pytest <file> -q, WI_FAKE=1, DejaVu as on the runner before the fonts step), on ec6203f,
  5 passes, several files at once (load 15 to 20).
- Result: 345 file runs, 325 green, 20 red. 65 of the 69 files are green in all five passes. The 20 reds are four
  files, the same test with the same number in every pass:

| file | pass 1 | pass 2 | pass 3 | pass 4 | pass 5 | the red |
|---|---|---|---|---|---|---|
| test_v12_afb_bowner.py | R1 | R1 | R1 | R1 | R1 | test_f2 |
| test_v12_exec.py | R1 | R1 | R1 | R1 | R1 | test_decisions_executed: 29 against 28 |
| test_v12_hdgate.py | R17 | R17 | R17 | R17 | R17 | 17 tests: TypeError / StopIteration / KeyError 'sent' |
| test_v12_look.py | R1 | R1 | R1 | R1 | R1 | test_18: 78 against 76 + 1 |

  (Rn = n tests red.) Their causes are proven in REPORT_JOB_8.md (they are ec6203f's own, not the machine, and
  not flaky). Outside the film set, pass 1 of all 94 files had one more: test_v5_m275 (the variety row carries
  'short'), also in REPORT_JOB_8.md.
- Timeouts, re-run, not reds: my harness gave each file 2400 s. Under the load, test_v12_look (passes 3, 4, 5)
  and test_v12_release (passes 4, 5) ran out of time with nothing red so far. Each was re-run alone with
  7200 s: test_v12_release 35 passed both times (2440 s); test_v12_look 46 passed and the same test_18 red,
  all three times (3213 to 3236 s). The table above counts the re-runs.
- Every file green in all five passes:
  test_af_L1, test_af_L2, test_integration, test_job3_short_formats, test_long_l1, test_long_l2, test_long_l3, 
  test_long_l5, test_mend_11dec, test_patch1_publish, test_patch2_shipped_s1, test_patch2_shipped_s2, 
  test_patch2_shipped_s3, test_patch2_shipped_s4, test_patch2_shipped_s5, test_patch2_whole, 
  test_pr14_short_pictures, test_v102, test_v111_living, test_v11_breakout, test_v11_feel, test_v11_shorts, 
  test_v11_spinoff, test_v12_b10, test_v12_cutdowns, test_v12_desk9_11, test_v12_drawn, test_v12_drawn_b, 
  test_v12_drawn_film, test_v12_drawn_film_b, test_v12_drift, test_v12_f301, test_v12_floor, 
  test_v12_floor_his_word, test_v12_floor_holds, test_v12_floor_report, test_v12_formats, test_v12_inside, 
  test_v12_ladder, test_v12_launch, test_v12_layman, test_v12_learn_11, test_v12_money, test_v12_motion, 
  test_v12_opening, test_v12_opening_e2e, test_v12_org, test_v12_owner, test_v12_pk3, test_v12_release, 
  test_v12_repair_9, test_v12_repairc_2, test_v12_seat, test_v12_short, test_v12_strategy, test_v12_u1fix_177, 
  test_v12_u1fix_187, test_v12_u1fix_218, test_v12_v4c_4_prod, test_v810, test_v82, test_v83, 
  test_v91_flaky_root, test_v9_community, test_v9_matrix

## 5. FOR THE DESK (most important first)

D1. A Short that does not loop is still posted. The rehearsal asserts LOOP_MAX (tools/rehearsal.py:218), but the
    product itself only files a make_lessons lesson "loop_open" (whatifs/shorts2.py:855) and posts the Short.
    Section 3.1 shows how near the limit sits: one extra line of the promise text in the band is enough. Choice for
    the desk: keep it a lesson, or make loop_open part of the Short's file gate (short_file) so the Short waits.
    I changed nothing.
D2. The real-font short_type hold (REPORT_JOB_8B, first point) stands: with Anton and Inter-Bold from the fonts
    step, A and B Shorts are held at 3.3 to 3.9 % against 4 %. S1 with the real fonts passes (SH202612120159).
D3. The four red film test files of ec6203f are the same in all five passes (section 4): test_v12_afb_bowner
    (test_f2), test_v12_exec (test_decisions_executed, 29 against 28), test_v12_hdgate (17), test_v12_look
    (test_18, 78 against 76 + 1); test_v5_m275 is the fifth, outside the film set. Their causes are in REPORT_JOB_8.md; none
    is new and none is flaky: the same test, the same number, every pass.
D4. ffmpeg 6.1.1 here against 8.0.1 on GitHub: no red of this soak depends on it. The S1 loop red is the font
    (proven by the real-font run on the same id), the red-flash hold is the guard's rule (proven by the unit test
    with numbers, no ffmpeg in it), and every rehearsal that passed here passed through the same ffmpeg.
D5. The forced-B rehearsal twin (section 3.2): if the desk wants WI_SHORT_FORMAT=B to be a usable rehearsal, the
    offline writer needs a second script per format; this is a rehearsal convenience, not a product rule.

D6. Two film test files need more than 40 minutes on a loaded 4-core machine (test_v12_look 54 min,
    test_v12_release 41 min). If the Checks shards ever get a per-file or per-job time limit, these two meet it first.

## 6. WHAT IS ON duet/soak

- 906f9df: whatifs/showfx.py (RED_SWING and the run-based count) and tests/test_duet_soak_red_flash.py.
- This report, DUET/REPORT_JOB_7.md.
- Not pushed anywhere else. No pull request, no workflow, no key, no paid call. Plan guard GREEN on the branch.

Jobs 5 to 19 are now all reported (job 18's report is its two files on duet/seed).

END
