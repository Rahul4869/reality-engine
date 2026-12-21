DUET JOB 45 - REPORT. M4 moved to the stills: one figure, one style checked before clips.
Branch duet/job45-stillsgate from origin/main 4402e767 (PR #28 merged 20 Dec 13:57 UTC, PR #37 merged 21 Dec 04:21 UTC: start condition met).
Model: Opus. Nothing paid, no workflow started, nothing merged. The stills proof run is NOT started: the desk starts it after merge.

1. WHAT CHANGED, ITEM BY ITEM
1.1 Item 1 - the stills answer is recorded with the Short (whatifs/shorts2.py, whatifs/publicdoor.py)
  - shorts2.stills_answer(v): the stills look's same-figure / one-style answer - "pass" (both yes), "fail" (either no), "void" (not read).
    The look bar's still points (light, colour, depth...) still mend pictures but never hold. A deliberate insert the look names is never a no.
  - _stills_mend keeps the answer on every exit (read, slow, unreadable, the job's clock, no picture read; one picture = pass, no set to differ).
    A fail still remakes the named pictures exactly as before (no new paid call), and the remade picture numbers go on the record.
  - make() writes the answer for every make that bought pictures (shorts2._stills_record -> publicdoor.record_stills: one Feature_Ledger row,
    stage public_door, feature stills_look, the newest is read). The look switched off, the picture eye not asked or its money door shut = void, with why.
    A file mend that bought no picture writes none (the earlier answer stands).
  - The hold: film_verdict reads the answer; a fail is a "fail" verdict ("the stills: the figure is not drawn the same (held for a remake)", evidence
    remake=True). The Short stays made and kept, is never posted and never discarded. NOTE: the remake itself is review 1B's item 5 (remaking a
    Short from the judge's reasons), still not built - the Short waits held until it is.
1.2 Item 2 - the door (whatifs/publicdoor.py, whatifs/filmjudge.py film_verdict ONLY)
  - publicdoor.judge_ready = the newest door row of the CURRENT version() that passes, or fails on M4's design part alone (filmjudge.door_minus_design),
    AND the newest stills proof row passed for the CURRENT stillsproof.version() (publicdoor.stills_proven). filmjudge.design_ready is no longer asked.
  - film_verdict: no design look is asked. After the free code gates it reads the Short's stills answer: fail -> "fail" (nothing bought); void or no row
    -> void, it waits (no look bought, no try counted, its judged hours grow and the door's own lost-and-owed end still comes); pass -> the rows and the choice.
    The money door no longer holds the 3 design looks.
  - filmjudge.version() and every constant it hashes are byte for byte as on main: the test pins c04ef0628d56 (main's value with run 2's model).
1.3 Item 3 - the rule and the stills proof (whatifs/shorts2.py, whatifs/stillsproof.py, calibrate.yml, whatifs/core.py)
  - THE RULE is shorts2.STILLS_RULE, inside the stills look's figure question and its JSON (a new "inserts" list): the SAME figure drawn the same in
    every picture where it appears; deliberate inserts (diagrams, thermal or camera views, graphics, a stand-in) are NAMED, never failed.
    stillsproof.question(n) is shorts2.stills_prompt(n), word for word.
  - whatifs/stillsproof.py: POSITIVES yFdXrZv39fs + the 3 design plants of filmjudge.DESIGN_PLANTS; NEGATIVES 9_WNQtFkz3U, hzKoTQZznos,
    F52q3YmVZMg, YM9hir6xUbQ; SCORED -zkLyHzl030, T2IXHs8UKd0, yqHUi3iHDEA (kept in the log, never in the verdict). One frame per shot (the shots as
    filmjudge._cuts reads them, each shot's middle frame), through shorts2._stills_eye itself, two passes (the whole first pass first).
  - PASS = every positive flagged on both passes AND no negative flagged, with at least 3 negatives (fewer: the run refuses to start and says why).
    Flagged = the stills answer would be "fail". My reading, written here for the desk: a void look counts against (a positive is flagged only when
    both passes read and flagged it; a negative is clean only when both passes read it and neither flagged it), as the design run counts voids.
  - Cell STILLS_PROOF_MOST_INR ("25") on the line right after SHORT_STILLS_LOOK_ON. The run starts only on a room (filmjudge.run_bound) that covers the
    whole bound, asks the money door for it, sizes the set (every film twice at the estimated look price + the worst one more look) and refuses before
    any look when it does not fit; before every look money so far + the worst one more look is held to the bound; after 3 looks the measured price
    too; no look after the judge's 100-minute clock. One row: Feature_Ledger, JUDGE-stills, stage public_door, feature stills_proof.
  - calibrate.yml: mode "stills" (a new option) runs ONE new step: pip install yt-dlp 2026.12.12, then python -m whatifs.stillsproof calibrate.
    The film judge's step and the topic gate's step got "if: inputs.mode != 'stills'": without it a stills run would have run the WHOLE door
    (filmjudge._cli runs the door for any mode but design, up to Rs 600) and the topic gate's paid looks. No other change.
1.4 Item 4 - the pair looks stop once the verdict is decided (publicdoor.choice_early, used by film_verdict)
  - Before each pair look every way the looks left could answer is tried on filmjudge.publish_choice itself (the rule, the tops and the bar untouched):
    one verdict over all of them = decided, no more looks; a look whose answer changes the verdict in no completion is not bought (a pair already lost
    by its first look). A void look ends the try at once, as before.
  - Test: all 1,024 answer sequences give the same verdict as the full 10 looks; on all 59,049 sequences with void looks, a hold is a void reached
    before the verdict was decided, and any other verdict holds for every answer the unasked looks could have given.

2. ITEM 5 - THE GATE'S COST AFTER ITEMS 2 AND 4 (Rs 117 a dollar; worst = every call bills its whole room, review 43's method)
  Per TRY, 75 s Short (the longest form D): 3 looks + at most 10 pair looks = 13 calls (was 16)
    worst ..................................... Rs 205.85 (was Rs 249.30; 60 s: 201.29; 45 s: 196.72)
    expected at a 50% choice rate ............. 3 looks + 4.58 pair looks on average = Rs 117.77 at worst prices
    at the measured / estimated price ......... Rs 52.41 with 10 pair looks, Rs 28.35 at 4.58 (costguard's line still says Rs 60.45, see 4)
  Per SHORT (3 tries at most): worst Rs 617.55 (was Rs 747.91); expected Rs 353.31 at worst prices.
  JANUARY FIT (no tests/test_zz_desk_janfit.py exists, so costguard's lines x 23 + 4 long, on his Sheet of 18 Dec after his one tap, as
  tests/test_s1z_fit.py sets it up: January cap Rs 10,710; a form-D Short Rs 310.78 with the judge at Rs 60.45, a long video Rs 1,108.10):
    23 Shorts + 4 long, judge as the code counts it now ........ Rs 11,580
    23 Shorts + 4 long, judge after items 2+4, 10 pair looks ... Rs 11,395 -> Rs 685 over the cap
    23 Shorts + 4 long, judge after items 2+4, 4.58 pair looks . Rs 10,842 -> Rs 132 over the cap
  PLAINLY: NO, 23 Shorts and 4 long videos still do not fit January's Rs 10,710, even with the cheaper gate. And the plan the code itself counts for
  January (the push makes it 27 Shorts, with the month's other lines) is Rs 17,660 (tests/test_s1z_fit.py, unchanged by this job), Rs 6,950 over.

3. TESTS, RED AND GREEN (WI_FAKE=1, from the repo root)
  tests/test_job45_stills_gate.py, 27 tests.
  RED on a git-archive copy of main 4402e767 with the new test file: 26 failed, 1 passed - the one that passes is the version() pin, which must
    pass on both sides (version() did not move). Every item's tests fail there: judge_ready (2), the proof's version (1), film_verdict's stills
    answer / no design look / money door (4), early stop (4), the recorded stills answer (5), the rule and the proof (9), the workflow (1).
  GREEN on this branch: 27 passed.
  Older tests moved (outside the job's FILES list, see 4): tests/test_s1d_look.py (the shared helper design_proven also writes a stills proof row),
  tests/test_job_imports.py, test_m9_public_door.py, test_m_t1b_scene_mend.py, test_qc_mend_15dec.py, test_v12_afb_bowner.py, test_v12_formats.py
  (each writes the same stills proof row beside its design row), tests/test_s1d_joins.py (a made Short carries a stills pass; the pair-look counts
  after the early stop; the money door's sum without the design looks), tests/test_s1d_dash.py (the line now names the stills look). Each line says
  MOVED BY JOB 45.
  After GitHub's first Checks run on 0be599e1 (parts 1, 2, 4, 5 and 6 red, 12 tests; part 3 green), moved too: tools/rehearsal.py (the offline
  stand-in judge that the rehearsal, the demo and the sweep use also writes a stills proof row - 9 of the 12 reds), tests/test_pr14_short_pictures.py
  (it read every ledger row of a Short as a gate check; the stills answer is the door's own row), tests/test_s1j_workflow.py (calibrate.yml had no
  'if:' at all; now its only conditions are the run's own mode), tests/test_job_imports.py (calibrate's yt-dlp line is named in NOT_RUN: run as a
  tool, never imported), and my own test of a Short with no stills answer (the shared helper now writes a pass). All 12 green locally.
  Plan Guard: GREEN. tools/gen_docs.py: SYSTEM.md regenerated and committed. Full suite: see section 6.

4. WHAT IS LEFT, AND WHY
  - costguard's film_judge line still counts 16 calls (3 design looks included, Rs 60.45 a Short): whatifs/costguard.py is not in this job's files.
    Rule 2 of CLAUDE.md says never keep an allowance for a call that no longer runs: a follow-up job should set it to 13 calls (Rs 52.41) or to
    the expected 7.58 (Rs 28.35). Until then the month's plan overstates the gate by Rs 8 to Rs 32 a Short (safe side).
  - Outside the FILES list, because the change could not be made without them: whatifs/dash.py, one line (the page named any door reason but the
    design look's as "the judge has changed"; it now also says the stills look's reason in its own words), tools/rehearsal.py (one line: its
    stand-in judge), and the 12 older test files above.
  - THE PROOF'S BOUND WILL MOST LIKELY STOP THE RUN BEFORE ANY LOOK. The tops have 30 to 45 shots each (median shot 1.5 to 1.75 s over 46 to 74 s), so
    one look at one top's frames is about 40 pictures. Priced at 1,120 tokens a picture (my estimate; the first run measures it), a top's look is
    Rs 4.33 and the set (5 required tops, 3 scored tops and 3 six-shot plants, twice each) Rs 75.12, plus the worst one more look at the Pro price
    (Rs 16.45): Rs 91.57 against Rs 25 (Rs 73.23 at 30 shots a top, Rs 100.75 at 45). The run then writes a fail row "money: the set is priced Rs N
    ... over the bound" and buys nothing. I did not change the desk's Rs 25. Without the 3 scored films it is still Rs 65.62 at 40 shots.
  - FRAMES OF OTHER CHANNELS' FILMS NEED A DOWNLOAD. Frames cannot come from a public address without the film itself, so the stills mode installs
    yt-dlp and fetches each film's first 75 s into the run's own temp folder (deleted at the end; nothing stored, nothing uploaded). Two risks for the
    desk to weigh before starting it: YouTube's terms do not allow downloading, and YouTube often refuses GitHub's machines ("confirm you're not a
    bot"). If a positive or negative cannot be fetched, the run stops at Rs 0 and says so.
  - models.ask_vision tries gem_flash, then gem_pro, then gem_flash on errors: the proof hashes the gem_flash model into its version, but a live look
    may be answered by Pro after a Flash error.
  - With SHORT_STILLS_LOOK_ON or SHORT_PICTURE_MEND_ON set FALSE, every new Short's stills answer is void and it waits at the door: switching the look
    off now means nothing is posted (as the desk ruled: uncalibrated = not checked).

5. COMMITS
  20c1c0e8 - items 1 to 4, the proof, the workflow mode, the cell, the tests (and the moved older tests, dash.py's line).
  68c918e6 - docs/CURRENT/SYSTEM.md regenerated.
  0be599e1 - this report.
  next commit - the fixes for the first Checks run's 12 reds (above).

6. FULL SUITE
  Local: the 6 parts ran too slowly in this workspace (a quarter done after 40 minutes) and were stopped; GitHub's Checks are the full run.
  Checks run 50733991520 on 0be599e1: part 3 green; parts 1, 2, 4, 5, 6 red with 12 failures between them, all from this job (section 3),
  all fixed and green locally.
  Checks run 50742973321 on 512555c5: parts 2, 4, 5, 6 green; part 3 one red - tests/test_v12_floor.py: my test used monkeypatch.context, which
  the proof's serial runner does not give; replaced by a plain save-and-restore, green locally (with the floor test). Part 1 had not finished
  when the fix was pushed; the run on the next commit decides all six.
