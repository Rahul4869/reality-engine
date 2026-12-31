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
    F52q3YmVZMg, YM9hir6xUbQ; SCORED -zkLyHzl030, T2IXHs8UKd0, yqHUi3iHDEA (kept in the log, never in the verdict). Two passes (the whole first pass first).
    MOVED 21 Dec (his ruling, before merge): NO DOWNLOAD. Their films are read by their PUBLIC ADDRESS, the road filmjudge.look already takes
    (models._gemini: fileData fileUri + videoMetadata 0 to 75 s, MEDIA_RESOLUTION_LOW), asked of gem_flash (the role the live look asks first) with
    the live look's system line, answer room and reading; the question is the stills question word for word from "Answer every question" on
    (questions, THE RULE, inserts, JSON), with only its opening changed from "the N pictures" to "one video, each shot one picture"
    (stillsproof.address_question). Our 3 plants are still cut one frame per shot and shown to shorts2._stills_eye itself.
  - PASS = every positive flagged on both passes AND no negative flagged, with at least 3 negatives (fewer: the run refuses to start and says why).
    Flagged = the stills answer would be "fail". My reading, written here for the desk: a void look counts against (a positive is flagged only when
    both passes read and flagged it; a negative is clean only when both passes read it and neither flagged it), as the design run counts voids.
  - Cell STILLS_PROOF_MOST_INR on the line right after SHORT_STILLS_LOOK_ON: "100" (was the desk's "25"; re-sized at the address price, section 4). The run starts only on a room (filmjudge.run_bound) that covers the
    whole bound, asks the money door for it, sizes the set (every film twice at the estimated look price + the worst one more look) and refuses before
    any look when it does not fit; before every look money so far + the worst one more look is held to the bound; after 3 looks the measured price
    too; no look after the judge's 100-minute clock. One row: Feature_Ledger, JUDGE-stills, stage public_door, feature stills_proof.
  - calibrate.yml: mode "stills" (a new option) runs ONE new step: python -m whatifs.stillsproof calibrate (nothing installed: the yt-dlp line is gone).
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
  'if:' at all; now its only conditions are the run's own mode), tests/test_job_imports.py (calibrate's yt-dlp line was named in NOT_RUN; with the
  download gone that line is gone and test_job_imports is back as on main but for its stills proof row), and my own test of a Short with no stills answer (the shared helper now writes a pass). All 12 green locally.
  Plan Guard: GREEN. tools/gen_docs.py: SYSTEM.md regenerated and committed. Full suite: see section 6.

4. WHAT IS LEFT, AND WHY
  - costguard's film_judge line still counts 16 calls (3 design looks included, Rs 60.45 a Short): whatifs/costguard.py is not in this job's files.
    Rule 2 of CLAUDE.md says never keep an allowance for a call that no longer runs: a follow-up job should set it to 13 calls (Rs 52.41) or to
    the expected 7.58 (Rs 28.35). Until then the month's plan overstates the gate by Rs 8 to Rs 32 a Short (safe side).
  - Outside the FILES list, because the change could not be made without them: whatifs/dash.py, one line (the page named any door reason but the
    design look's as "the judge has changed"; it now also says the stills look's reason in its own words), tools/rehearsal.py (one line: its
    stand-in judge), and the 12 older test files above.
  - DOES THE PROOF STILL PROVE THE SAME LOOK THE LIVE GATE USES ON OUR STILLS? PLAINLY: NOT FULLY, FOR THEIR FILMS.
    The same: the questions and THE RULE word for word, the system line, the role (gem_flash), the answer room, the reading of the answer
    (stills_verdict -> stills_answer: flagged = figure or style answered no; an insert named is never a flag).
    Not the same: the live gate shows the model each of our pictures as a still (up to 768 px, side by side in one request); the proof shows their films
    as VIDEO, the first 75 s at LOW resolution (about one frame a second at low detail), and asks the model to treat each shot as a picture. So the
    tops prove that the model applies the rule to a film's shots, not that it does so on stills laid side by side. Only the 3 design plants (our own
    clips, cut one frame per shot) go through the live look itself - those prove the live look exactly. LOW detail may also hide a redrawn face
    (yFdXrZv39fs): whether LOW still separates is unknown until the desk's run. If it does not, the run fails (positives not flagged) at about Rs 36
    and nothing opens; ADDRESS_ROAD "low" -> default is one constant (it moves version(), so a new proof is needed).
  - THE SET AT THE ADDRESS PRICE (Rs 117 a dollar, Flash cells USD 0.75 in / 3.75 out a million): an address look = 75 s x 100 tokens + 1,500 question
    tokens in, 2,000 out (answer and thinking) = Rs 1.67 (worst Rs 9.56: the whole 20,000-token answer room out, Flash alone); a plant look (6 frames at
    1,120 tokens) = Rs 1.60 (worst Rs 30.00 at the Pro price, as models.ask_vision may fall back to Pro). The set: 8 films by address and 3 plants, twice
    each = 22 looks, Rs 36.27, plus the worst one more look Rs 30.00 = Rs 66.27. STILLS_PROOF_MOST_INR = Rs 100 covers it and also lets the measured
    price run to about Rs 4.5 a look (2.7 times the estimate) before the run's own measured-price stop; it is inside a proving run's Rs 600 (item 853).
    The money-door room check stays: the run starts only when the growth allowance left (filmjudge.run_bound) covers the whole Rs 100.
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
  when the fix was pushed.
  Checks run on bd32eaf: 6 of 6 green, 1151 + 1177 + 1115 + 1128 + 1144 + 1136 = 6,851 passed, 0 failed; ABOUT TO MERGE was posted for bd32eaf.
  21 Dec, his ruling before merge (no download): tests/test_job45_stills_gate.py now 31 tests (4 new: the address road at LOW with nothing
  downloaded, the address question is the stills question but for its opening, the set priced inside the bound, no install in calibrate.yml);
  green locally with test_job_imports' pip-line test, test_s1j_workflow and test_v12_floor's runner rule. The Checks run on the next commit decides.
