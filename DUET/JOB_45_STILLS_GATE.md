DUET JOB 45 - ONE FIGURE, ONE STYLE CHECKED ON THE STILLS, NOT THE FILM (M4 moved). Read DUET/QUEUE_RULES.md first.
MODEL: Opus. STOP: USD 70. START: only when PR #28 (stage 1) AND the stage 1b PR (desk/stage1b-19dec) are BOTH merged into main.
Else stop at once. BRANCH: duet/job45-stillsgate from origin/main.
FILES: whatifs/filmjudge.py (film_verdict ONLY), whatifs/publicdoor.py, whatifs/shorts2.py (stills look record only), a NEW whatifs/stillsproof.py, a new mode in
.github/workflows/calibrate.yml (no other change there), tests/test_job45_stills_gate.py, whatifs/core.py (one cell, see below).
In whatifs/filmjudge.py change ONLY film_verdict (items 2 and 4). version() and its constants (GATES, BAR, questions) stay
byte for byte: a test asserts version() returns the same string as on main before your change. (This overrides QUEUE_RULES'
filmjudge line for this job only; the paid calibration rests on version().)
WHY (desk decision, 20 Dec): the film-level design look (M4) is unstable on the one film it must flag: -zkLyHzl030 said yes in
design run 2 and settled no in run 3 (50584017508); a clean top (yFdXrZv39fs) said yes; three runs cost Rs 113.34. Uncalibrated =
NOT CHECKED. As merged by job 39, publicdoor.judge_ready needs a passing design row (filmjudge.design_ready), which no run has
given - so the pipeline would never publish. Stage 1b's stills look (shorts2._stills_eye / stills_verdict, J4/J5) already asks,
before any clip money, whether all of a Short's pictures show the same figure in one style.
DONE:
1. The stills look's same-figure / one-style answer for each Short, after its mends, is recorded with the Short (pass / fail /
   void). A fail after the mends remakes the named pictures as the stills pass already does, then holds the Short for a remake -
   never a plain discard and never posted.
2. publicdoor.judge_ready = the newest door row of the CURRENT version() passing on everything except design
   (filmjudge.door_minus_design) AND a passing stills proof row (item 3); film_verdict's design look is no longer asked for a
   Short; instead that Short's stills answer (item 1) must be pass, and a void one waits as a void look does.
3. whatifs/stillsproof.py + calibrate.yml mode "stills": one frame per shot of the known films, side by side, through the same
   _stills_eye question, two passes. THE RULE (desk, 20 Dec, from the dense re-view of the winning tops): the SAME FIGURE is drawn the same in
   every shot where it appears; DELIBERATE INSERTS (diagrams, thermal or camera views, graphics, a stand-in) are allowed - the
   look NAMES them, never fails them. Put this rule in _stills_eye's question (shorts2.py) and in stillsproof.py's question.
   POSITIVES = yFdXrZv39fs (the man's face and hair redrawn shot to shot) and the design plants whose figure changes.
   NEGATIVES (SETTLED 20 Dec by the dense Rs 0 re-check) = 9_WNQtFkz3U, hzKoTQZznos, F52q3YmVZMg, YM9hir6xUbQ (a list
   constant in stillsproof.py).
   SCORED BUT NOT REQUIRED = -zkLyHzl030 (small object models change), T2IXHs8UKd0 (same outfit, face sharper in close-ups),
   yqHUi3iHDEA (no figure, so it does not test the rule).
   PASS = every positive flagged on both passes AND 0 negatives flagged, with at least 3 negatives on the list (fewer: the run
   refuses to start and says why). Bound in code: cell
   STILLS_PROOF_MOST_INR ("25"), on the line right after SHORT_STILLS_LOOK_ON in core.py; the run starts only on a room that covers
   its whole bound (as the design run does). Writes one stills proof row. Do NOT start the run: the desk starts it after merge.
4. CHEAPER, SAME VERDICT (review 43 priced the live gate at WORST Rs 249.30 a try, 16 calls, Rs 747.91 a Short with 3 void
   tries: 10 of the 16 are the pair looks, 5 tops x both orders). Stop asking pair looks the moment the gate's verdict is decided
   under ITS OWN rule (enough chosen to pass, or too few left to reach the bar); never change the rule, the tops or the bar. A test
   runs every possible answer sequence and shows the early-stop verdict equals the full one in all of them. Item 2 already drops
   the 3 design looks.
5. In the report: the gate's cost per try and per Short after items 2 and 4 (worst and expected at a 50% choice rate), and the
   January fit re-run with that cost (tests/test_zz_desk_janfit.py style if present, else costguard's per-Short lines x 23 + 4
   long): do 23 Shorts still fit his month? Say plainly if not.
Tests (WI_FAKE=1): judge_ready false without a stills proof row, true with one and a passing door_minus_design row; a Short with
a stills fail cannot pass; a void stills answer waits; early stop == full verdict on every sequence; version() unchanged; the proof's pass rule on faked answers (all positives twice + 0 negatives, 3 negatives at least; scored films never fail it; an insert named, not failed).
PR TITLE: "M4 moved to the stills: one figure, one style checked before clips (Duet job 45)".
