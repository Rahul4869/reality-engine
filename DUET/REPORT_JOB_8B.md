CREDIT: USD 129 of 500 used (the last reading the coordinator gave; no newer one)
REHEARSAL WITH THE REAL FONTS: RED. With fonts/Anton-Regular.ttf and fonts/Inter-Bold.ttf present, both Shorts are FILE_HELD by short_type (top line 3.3% and 3.4%, captions 3.9%, B's bar label 3.3%; at least 4%), and the rehearsal stops at tools/rehearsal.py:195. Twice on bed808b, and the same on ec6203f.

| part (checks.yml) | on bed808b, this machine | result |
|---|---|---|
| node --test mission_control/test_worker.mjs | rc 0 | GREEN |
| Plan Guard | rc 0, "PLAN GUARD: GREEN" | GREEN |
| unit tests, RE_SHARD 1..6 of 6 (WI_NO_SKIPS=1) | 1: 3 failed 846 passed 1 skipped; 2: 3 failed 838 passed; 3: 843 passed; 4: 4 failed 815 passed; 5: 1 failed 819 passed; 6: 3 failed 850 passed | 14 reds: 13 are this machine's default font (green alone in DejaVu, GitHub's), 1 is a test fault - see 1.3 |
| fonts step | Anton-Regular.ttf sha256 a4ba3a92350ebb031da0cb47630ac49eb265082ca1bc0450442f4a83ab947cab; Inter-Bold.ttf sha256 29160a80ff49ddcab2c97711247e08b1fab27a484a329ce8b813d820dc559031 | fetched (see 1.1) |
| free rehearsal with the fonts present (WI_FAKE=1 WI_SMALL=1) | rc 1 at 307 s and rc 1 at 205 s | RED |
| L1 renderer trial | rc 0: "winner own (the candidate is not available: libEGL.so.1)" | GREEN |

# DUET JOB 8B - FINAL HEAD 2 bed808b (branch week-10dec-join): step 1 on exactly this commit, step 2 on git diff ec6203f...bed808b

Nothing was mended. This branch (duet/final-check) is cut at ec6203f; this report and the probes in DUET/probes_8b are all it adds.

## FOR THE DESK (most important first)

1. Every Short of format A or B is held in its real font. short_type (shortab.py:482-498, cell SHORT_TYPE_MIN_PCT 4.0) measures the
   burned-in words on the made file; drawn in Anton and Inter they measure 3.3-3.4% (top line), 3.9% (captions), 3.3% (bar label).
   The render job fetches the same two files, so the live pipeline holds every A and B Short as FILE_HELD, and checks.yml part 1 is
   red. The unit tests stay green on GitHub only because they run before the fonts step, in the runner's DejaVu: this machine's
   default sans is Inter (fc-match sans -> Inter-Regular.otf), and here 13 film tests go red for the same reason (1.3). Choice for
   the desk: draw the words larger for the real fonts, or measure differently - not the limit (a quality check is never lowered).
2. N1 and N2 (step 2): "Post it" on a FILE_HELD Short ignores a check that could not look; a checked Short whose hand-over failed is
   stuck for ever with no record and no message. N4: the kept-Shorts message is sent again after it expires.
3. M1 and M2: the stranger's look is priced at Rs 4.93 a call against Rs 12.65 it can be billed, and its two new retries are paid
   outside the cost model (3 paid looks, the line counts 1): up to Rs 37.95 a look.
4. e828edc: the shipped default 5350 is no longer tested to pay January's hero clip; the 12-Short January gap stays.
5. test_review1_b.py::test_b2_ii patches time.sleep for the whole process (1.3): red on a loaded machine; it can go red on GitHub.

## 1. STEP 1 - every part of checks.yml on bed808b

Worktrees at bed808b: one for the shards, one for the rehearsal (with fonts/). Python 3.11.18, ffmpeg 6.1.1 (GitHub: 8.0.1), 4 cores,
heavily loaded. Docx restore: 0 files (none in the tree).

### 1.1 The fonts, fetched as the step fetches them

The step's curl from github.com/google/fonts/raw/main/... was refused here by this machine's network proxy (403: GitHub access to that
repository is not enabled). The same files were taken from the same repository (google/fonts, read-only, HEAD 97b86ff) by a sparse
git clone: ofl/anton/Anton-Regular.ttf, and ofl/inter/Inter[opsz,wght].ttf saved as Inter-Bold.ttf, the file the step's second URL
names. SHA-256 as in the table. shorts2.py:874 uses fonts/ when the working directory has it, so the rehearsal drew in these files.

### 1.2 The rehearsal with the real fonts (fails at tools/rehearsal.py:195)

- reh.log, rc 1, 307 s: SH202612112211 (format B, 'Your first day', 54 s, loop 0.005) -> FILE_HELD (short_type): "the top line is 3.3%
  of the frame height (at least 4%); the captions are 3.9% (at least 4%); the label over its bar is 3.3% (at least 4%)".
  SHB202612112211 (format A) -> FILE_HELD (short_type): top line 3.4%, captions 3.9%.
- reh2.log, rc 1, 205 s: the same holds, the same numbers.
- On ec6203f with the same fonts present: rc 1 at 158 s, the same numbers. Job 8's green rehearsal on ec6203f had no fonts/ (default
  font).

### 1.3 The 14 reds of the six test parts, each run again alone

Each red was run alone, one at a time, with fontconfig pointed at DejaVu (the GitHub runner's default sans).

| test | part | alone in DejaVu | cause |
|---|---|---|---|
| test_patch2_shipped_s1 (one long video, shipped switches) | 4 | green, 252 s | font: the Short is FILE_HELD by short_type, so the ladder has no public Short and the long video is skipped ("1 Short(s) have no numbers yet") |
| test_patch2_shipped_s2 (two Shorts made and released) | 1 | green, 126 s | font: the Short is FILE_HELD (short_type), status MADE not POSTED |
| test_patch2_shipped_s3 (organisation off) | 1 | green, 253 s | font: ladder skipped, as s1 |
| test_patch2_shipped_s4 (drawn arm) | 2 | green, 248 s | font: ladder skipped, as s1 |
| test_patch2_shipped_s5 (the launch pair) | 6 | green, 188 s | font: viewer_probe FAIL; red again alone in the default font (Inter), green in DejaVu |
| test_v12_desk9_11 (his refusal reaches the retell) | 4 | green, 173 s | font: ladder skipped |
| test_v12_floor_his_word | 1 | green, 347 s | font: ladder skipped |
| test_v12_ladder (end to end) | 4 | green, 241 s | font: ladder skipped |
| test_v12_opening_e2e (2 tests) | 2 | green, 371 s and 204 s | font: ladder skipped |
| test_job3_short_formats (format A has big words) | 6 | green, 67 s | font: {'top_pct': 3.9, 'cap_pct': 4.5} - top line 3.9% < 4% |
| test_v12_motion (a whole long video moves) | 6 | green, 157 s | font: ladder skipped |
| test_v12_inside (an offline Short keeps its first line) | 5 | green, 37 s | font: "DID NOT RAISE RuntimeError"; red again alone in the default font (Inter), green in DejaVu |
| test_review1_b::test_b2_ii (the eye looks again at most twice) | 4 | RED, 1 s | test fault, proven below |

test_b2_ii (new in ec6203f..bed808b): _looks (tests/test_review1_b.py:131) sets STRG.time.sleep - the time module itself, so every
sleep in the process. stranger._door (stranger.py:152) runs ffprobe through subprocess.run(timeout=60); Python 3.11's Popen._wait
polls with time.sleep(delay), delay doubling from 0.0005 (subprocess.py:2046-2047) whenever ffprobe has not been reaped at the first
look. Traced: every recorded 0.001, 0.002, 0.004 ... comes from subprocess.py:2047 under stranger.py:152. Recorded [30, 0.001, 0.002,
0.004, 0.008, 0.016, ...] against the expected [30, 90]. The product waits as it should. On an idle runner ffprobe is usually reaped at
the first look and the test passes; on a busy one it fails. A mend would record only the stranger's own waits (patch the name the
module calls, or filter by caller) - the desk's to decide; nothing mended.

All 13 font reds share the cause in FOR THE DESK no. 1: drawn in Inter (this machine's default sans, and the real caption font) the
words measure under 4%, the Short is held, and everything after it waits.

## 2. THE REVIEW OF git diff ec6203f...bed808b (faults only; file:line on bed808b; nothing mended)

Probes (each fails while its fault stands; run on bed808b): DUET/probes_8b/test_rev8b_ace.py (N1-N4: 4 failed in 1.13s) and
DUET/probes_8b/test_rev8b_money.py (M1-M4: 4 failed). They are kept under DUET/ because this branch is cut at ec6203f; copy
them into tests/ of a bed808b checkout to run them.

### New faults the change adds

| # | kind | sure | finding | proof |
|---|------|------|---------|-------|
| N1 | (a) | sure | A Short kept as FILE_HELD is offered "Post it" when the only NAMED failure is a judgement, even if another check could not look: _file_hold (shorts2.py:1201-1202) names only FAILED checks, judged_only (shorts2.py:117-127) reads only the named ones, and his tap posts through release.approved(kept_ok=True) (specials.py:559-566), which skips the release rule. | test_rev8b_file_held_post_it_ignores_a_check_that_could_not_look: posted on his tap |
| M2 | (b) | sure | The money door prices the stranger's look below what the call can be billed: the request allows 9,000 output tokens (stranger.py:16-18, models.py:691), inr() prices 1,000 + 1,500 = 2,500 (stranger.py:52-54, 1cd233d), and _door (stranger.py:146) uses inr() as "the most it can cost": Rs 4.93 priced against Rs 12.65 possible a call. | test_rev8b_inr_is_the_most_one_call_can_be_billed: inr 4.93 < 12.65 |
| M1 | (b) | sure | The eye's two new retries (after 30 s and 90 s, f5ae00f; stranger.py:135-143) are paid outside the cost model: costguard.lines still counts 1 call for "stranger" (costguard.py:222, :274). With M2: up to Rs 37.95 a look. | test_rev8b_eye_retries_fit_the_line: paid looks 3, the line counts 1 |
| N2 | (e) | sure | A fully checked Short in the review window whose hand-over raises is written "UPLOAD_WAITING (the hand-over failed)" with no Release_Sheet record and no message (shorts2.py:1254-1270); release.settle and ready_sweep never see it: stuck for ever, he is never told. S4 (1d94f11) mended only the kept side. | test_rev8b_a_checked_short_whose_hand_over_failed_is_never_taken_up |
| N4 | (e) | sure | The kept-Shorts message now has a clock (85d43b2), but when it ends unanswered the next tick sends the same message again (cadence calls _breaker every tick, shorts2.py:97-99, :144-145; notify.send dedupes only open rows, notify.py:207-208, :257) - again every SHORT_STOP_WAIT_H, each renewing "Post it" for an ever older kept Short. | test_rev8b_kept_shorts_card_is_sent_again_after_it_expires: DEFAULTED + QUEUED |
| N3 | (c) | sure | The new self-review (141e4a2) is kept when any ONE of its six scores is a number (contract.py:1797-1800); the rest stay strings ("8/10", "n/a") that p_critique never compares with CRITIQUE_MIN (contract.py:454-460): self_review PASSES after looking at one point of six. | test_rev8b_self_review_with_one_score_of_six_passes: PASS |
| M3 | (b) | fairly sure, rare | The new self-review call is paid again on every _finish of the same film (contract.py:1777, :1787 from episode.py:1123; its answer is never kept); it has no line of its own. | test_rev8b_self_review_is_paid_once_a_film: ['critic', 'critic'] |
| M4 | (b) | sure, small | The eye's retries ignore a pause: _door (stranger.py:146) asks production_room_inr, never manage.paused(); a pause set during the waits still pays 2 more looks. | test_rev8b_no_retry_look_during_a_pause: 3 paid looks |
| N5 | (a)(c) | possible | judged_only (shorts2.py:115) takes any FAIL of short_look as taste - also the integrity FAIL "the stored verdict is not the code's verdict on its own answers" (contract.py:1097): a look that cannot be trusted can still be posted on "Post it". | read, not run |

Not faults by the three tests, noted: cdbbbfb (governor.py:566-574) no longer stops fal or Claude calls on a balance built from
the shipped funded-USD defaults when the cell is not on his Sheet (the month's cap still holds). For a breakout Short the
retry door never asks extras_allowed(kind="breakout") as the Short's own door does (shorts2.py:1118).

### The findings of REPORT_JOB_8 (on ec6203f), on bed808b

| job 8 | now | why |
|---|---|---|
| F2 kept-Shorts message with no clock; a late "Post it" posts a stale Short | PARTLY | 85d43b2 (S11) gives it a clock, a late tap gets "already settled"; cd3f3aa (S3) limits Post it to judgements. N4 and N1 stay. |
| F1 ready_sweep posts an old pass row whose short_look was N/A | OPEN | ready_sweep, _ready_silence and release.approved not in the diff |
| F1b release.settle / _release send queued Shorts without the release rule | OPEN | release.py not in the diff |
| F3 near-copy pictures read PASS with LOOK_HOLD_ON FALSE | OPEN | contract.py:231-233 unchanged |
| F4 p_critique N/A when the critic is missing | CLOSED | 141e4a2 (B3): one self-review; if it cannot run, FAIL. N3 is a new partial hole. |
| F5 CONTRACT_OFF drops a row | OPEN | contract.enabled / run unchanged |
| F6 a failed hand-over stuck | PARTLY | 1d94f11 (S4) the kept side; the checked side is N2 |
| F7 a long video private with no message | PARTLY | f5ae00f (B2): the stranger's message has a clock and drops the film on silence. Left (older): when await_approval raises, episode._kept_private sends a hold with no clock, and Approve there posts a film the stranger did not pass. |
| B1 the stranger's look paid again on a retry | CLOSED | 0054c39: kept by the master's SHA-256 (episode.py:914-932). Low-sure caveat: the write after the upload (episode.py:1242) keeps only "_ckpt*" keys, so a _finish after it would pay again; an unread look is never kept. |
| B2 a kept follow-up re-ordered every 6 h | CLOSED | 12f2285 (S1, shorts2.py:172): a kept try counts as a held try |
| B3 stranger lines have no item or calls; ask_video not watched | OPEN | costguard.py:222, :274-276; tests/paid_calls.py not in the diff |
| B4 ear rewrite and opening retries outside the model; Pro voice at the flash rate | PARTLY | e7f06d5 prices the voice right (stranger.py:185); the ear rewrite has no line (shorts2.py:1015); the opening retries unchanged |
| B5 shortab slows a clip | OPEN | shortab.py:204, :210 unchanged |
| B6 the ear paid again in a new process | OPEN | _EAR_HEARD still process memory (episode.py:934, shorts2.py:994) |

### The ten commits 29e8dc1..bed808b that move test pins on purpose: does each cause hold?

| commit | the move | holds? | evidence |
|---|---|---|---|
| 29e8dc1 | the sweep counts only the "Strategy decided:" row | HOLDS | a3ed60c (A6) sends a "strategy" inform row; tools/sweep.py:693 |
| 8cf000e | final gate feature count 28 -> 29 | HOLDS | 8bec652 added film_stranger; 29 counted on bed808b; exact pin |
| 5d47c75 | the rehearsal and u1fix_256 pin A8's words | HOLDS | org/strategy.py:530 (9b27756); still an independent source |
| ce84ab5 | the market fixture as an argument | HOLDS | same fixture and cells; no assertion touched |
| 279e20c | look_bar at viewer_floor + 2 | HOLDS | 8bec652 placed film_stranger after viewer_floor; indexes 76/77/78; exact |
| e828edc | the January money test sets the cap cells to Rs 5,800 | PARTLY | the cause is real (core.py:481: the live Sheet holds 5800), but the file promises "the month's plan AS SHIPPED pays the hero clip" and the shipped default is still 5350 with no move in manage.py: January at the shipped defaults no longer paying the hero is now caught by no test. The commit also leaves the 12-Short January gap (Rs 5,920 needed). |
| ac9fd44 | second tap -> "That was already settled: " | HOLDS | notify.py:491 (87c6d0e) |
| 4982798 | two signature pins widened | HOLDS | 8bec652 ask_video and bfe2d2d contract._look match exactly |
| e3f4d7e | v89's golden takes out the stranger's eye and ear lines | HOLDS as a cause | 4.93 + 3.72 = the 8.65 gap; note: taken out by name, the golden is now blind to growth in those two lines (only test_mend_11dec.py:216 pins their inr) |
| bed808b | the HD gate tests run with the motion ladder on | HOLDS | shorts2.py:1136 runs the file gate only under motion.on(); stricter; conftest untouched |

Scan of the whole diff's tests/ and tools/: no skip, skipif, xfail, importorskip or deleted test. Every removed assert has a
replacement naming a product commit. Two pins read wider, each with a real cause: test_long_l1.py:72 NA -> PASS (141e4a2) and
test_v12_launch.py:1569 (MEND2 M2 ruling 4). Several got stricter (face2 F4, job2b_tick, v12_short, mend_11dec K9).

END OF JOB 8B. The open jobs go on: job 7's soak report comes next.
