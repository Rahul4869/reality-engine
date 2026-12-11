CREDIT: USD 129 of 500 used

# REPORT JOB 9 - THE LINE PASS

## PASS 1 - week-10dec-join b570d4f (read 11 Dec 06:46 UTC). Superseded: the head moved to 88b65b2 (14:44 IST) mid-pass.

Machine: Ubuntu 24.04, 4 cores, 15 GB, Python 3.11.18 with the CI pins, ffmpeg 6.1.1 (GitHub: 8.0.1), no headless Chrome.
Script: every checks.yml step (restore, node test, plan guard, shards 1-6 with RE_SHARD=i/6 WI_NO_SKIPS=1, the free rehearsal
WI_FAKE=1 WI_SMALL=1 WI_WORK=rh, the L1 trial), four at a time. The machine was restarted at 09:25 UTC with shards 5 and 6 at
90% and 69%: those two never finished on this head.

| Step | Command | Exit | Last lines |
|---|---|---|---|
| restore | (the docx restore of checks.yml) | 0 | restored 0 files |
| node | node --test mission_control/test_worker.mjs | 0 | tests 17, pass 17 |
| plan guard | python tools/plan_guard.py | 0 | PLAN GUARD: GREEN |
| shard 1 | RE_SHARD=1/6 WI_NO_SKIPS=1 python -m pytest tests -q | 1 | 10 failed, 816 passed, 1 skipped in 6673.18s (skip: test_dash_panel, no headless Chrome) |
| shard 2 | RE_SHARD=2/6 ... | 1 | 11 failed, 813 passed in 5080.50s |
| shard 3 | RE_SHARD=3/6 ... | 1 | 8 failed, 811 passed in 6301.87s |
| shard 4 | RE_SHARD=4/6 ... | 1 | 9 failed, 787 passed in 5458.15s |
| shard 5 | RE_SHARD=5/6 ... | - | not finished (machine restart at 90%) |
| shard 6 | RE_SHARD=6/6 ... | - | not finished (machine restart at 69%) |
| rehearsal | WI_FAKE=1 WI_SMALL=1 WI_WORK=rh python -m whatifs.cli rehearsal | 1 | AssertionError at tools/rehearsal.py:195: short_type FAIL (Short SH202612110646 FILE_HELD) |
| rehearsal, DejaVu as Anton's fallback | FONTCONFIG_FILE=<dejavu only> same command | 0 | ORG REHEARSAL: 14 / 14 links GREEN; REHEARSAL: GREEN (683 s) |
| L1 trial | python tools/l1_trial.py | 0 | winner own (the candidate is not available: libEGL.so.1 missing) |

### Pass 1 reds, most serious first (classed only as far as pass 1 got; pass 2 re-runs every one on the new head)

1. short_type, "the top line is 3.9% of the frame height (at least 4%)": YOUR MACHINE, with a product note. checks.yml does not
   fetch fonts/Anton-Regular.ttf (only the pipeline workflows do), so libass draws the ASS font "Anton" with the runner's
   fallback. Proof: captions.ass rendered over grey with fontconfig held to one family, measured by shortab.text_height at
   360x640: Inter 25 px = 3.9%, Liberation 25 px = 3.9%, DejaVu 26 px = 4.1%, the made file 25 px = 3.9%. This machine's
   fallback is Inter; the rehearsal is GREEN with DejaVu. A one-pixel edge decided by whichever font the runner has.
   Product note (FOR THE DESK): the check depends on the runner's fallback font; checks.yml should fetch Anton as the pipeline does.
2. The cascade of 1: a Short FILE_HELD on short_type never goes public, so the ladder skips the long video ("none is public yet
   (waiting for your Approve)"). The 20 reds of shards 2 and 4 re-run alone with DejaVu: 3 passed (font), 17 still red
   (`FONTCONFIG_FILE=... WI_FAKE=1 WI_NO_SKIPS=1 python -m pytest -q <the 20>` -> "17 failed, 3 passed in 1206.85s").
3. PRODUCT FAULT (stale generated doc): docs/CURRENT/SYSTEM.md differed from the code (test_docs_current, 2 tests:
   "code says '- Quality: 103 HARD contract checks...'"), and ENFORCEMENT_MATRIX.md had no row for film_stranger, short_stranger
   (test_v12_b10::test_drift_is_red_on_a_gap). The new head b97425a regenerates SYSTEM.md.
4. Not classed on b570d4f (re-run on 88b65b2 in pass 2): the hdgate group (TypeError 'NoneType' not subscriptable,
   StopIteration, 8 tests), test_v12_money (0.047 < 0.0461; cost lines list), test_v89 camera cost 335.15 vs 330.22,
   test_v12_exec (29 == 28 checks at the final stage), test_v12_owner (every kind sent is registered: contract.py, drift.py,
   org/verdicts.py, shorts2.py), test_v12_opening_e2e retry DID NOT RAISE, test_v12_v5_5 the older video call, test_v12_look 18,
   test_v12_motion (two), test_v12_strategy boost, test_v12_short every format, test_pr14_short_pictures, test_v12_ladder end to end,
   test_v12_desk9_11, test_patch2_shipped s1/s2/s3/s4, test_v12_floor_his_word.

Pass 2 (88b65b2) started 11 Dec 09:40 UTC: every step again, then each red alone and classed.

## PASS 2 - week-10dec-join 88b65b2 (every step, same script, 4 at a time; logs /home/claude/logs/line2)

| Step | Exit | Last lines |
|---|---|---|
| node | 0 | rc=0 |
| plan guard | 0 | PLAN GUARD: GREEN |
| shard 1 | 1 | 7 failed, 828 passed, 1 skipped in 6035.35s |
| shard 2 | 1 | 8 failed, 826 passed in 4804.81s |
| shard 3 | 1 | 7 failed, 824 passed in 6203.85s |
| shard 4 | 1 | 9 failed, 797 passed in 5264.11s |
| shard 5 | 1 | 12 failed, 799 passed in 4065.80s |
| shard 6 | 1 | 8 failed, 832 passed in 3553.51s |
| rehearsal (default font) | 1 | short_type 3.9% held, then KeyError 'youtube' at tools/rehearsal.py:208 |
| L1 trial | 0 | winner own (libEGL.so.1 missing) |

51 reds in all. Pass 3 re-ran each one alone.

## PASS 3 - the 51 reds alone, on the FINAL HEAD ec6203f, DejaVu as the fallback font (logs /home/claude/logs/line3/summary.txt)

Plan guard GREEN, node rc 0. Rehearsal with DejaVu: REHEARSAL: GREEN (545 s). Rehearsal with the machine's default font: RED,
short_type FAIL (3.9% held) - it draws its format at random, so it is green on some runs (job 8's run on ec6203f was GREEN).

GREEN alone (the font cascade, or mended by the new head) - 25: docs_current (2); patch2_shipped s1-s5; motion whole Short, cast art
gone, whole long video; opening_e2e (2); v12_short every format and clean script; pr14; desk9_11; ladder end to end; money Short lines;
b10 (4); job3_short_formats; floor_his_word; inside.

STILL RED alone - 26: v12_hdgate 17 cases (TypeError / StopIteration / KeyError 'sent'); v12_look test_18; v89 (2: the estimate
+8.65, the stranger's lines); v12_exec 29 against 28; v12_v5_5 the older video call; v12_afb_bowner f2; v12_mru1e [force] and [25]
(the month's plan cannot pay a USD 0.02 hero second at double the voice price); v12_v5_m275. The causes and the desk's choices are in
DUET/REPORT_JOB_8.md (branch duet/final-check), which ran every step on ec6203f. FINAL HEAD 2 (bed808b) moves several of these pins
on purpose: see DUET/REPORT_JOB_8B.md.
