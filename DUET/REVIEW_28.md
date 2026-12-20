VERDICT: READY - PR #28 at cc25e3d, no blocking items. Check 2's "filmjudge.py diff empty" fails as worded (+119/-9: the live
judge film_verdict and the M4 patch, which the merge needs); the judge's version is unchanged and its money door holds
(at most Rs 747.91 a Short with 3 void tries at worst, always inside the month's cap). 8 desk notes, none blocks the merge.

DUET JOB 43 - INDEPENDENT REVIEW OF PR #28 (stage 1). Read only: no code changed. Run on Opus (the job file names Opus).
Start condition: met - PR #28 comment "ABOUT TO MERGE #28 cc25e3dbc55e5a3f0554348a2fcd0e3d2ba71c37" (13:38 UTC 20 Dec, Duet job 47).
Reviewed: head cc25e3d of desk/stage1-finish-19dec against origin/main 8aa823e. main is an ancestor of the head; GitHub reads the PR
as mergeable, state clean. 202 files, +12,664 / -682.

1. CHECKS GREEN - CHECKED
   check-runs on cc25e3d: 8 of 8 completed / success (already_green, guard_and_rehearsal (1)-(6), ready_mail); workflow run
   50625916649 "Checks" success. The six suite parts' logs: 1103 + 1110 + 1121 + 1163 + 1132 + 1129 = 6,758 passed, 0 failed
   (each part deselects the rest, so the six cover the whole suite once).

2. MERGE CONFLICT CHOICES - CHECKED (corrected 20 Dec after the owner's note: whatifs/filmjudge.py is NOT unchanged)
   - git diff origin/main(8aa823e) origin/desk/stage1-finish-19dec -- whatifs/filmjudge.py: +119 / -9. The job's check 2 ("the
     diff is empty") FAILS as worded. It cannot pass: the M4 caller patch itself edits film_verdict, which exists only on stage 1.
     What the diff holds:
     (a) -9/+9: an optional episode= argument threaded through _asked, look and pair_look (the live judge books each look's cost
         row on its Short); _fake_pair's offline-only rank (WI_FAKE) picks the live judge's own copy.
     (b) +101: the LIVE JUDGE block - LIVE_LOOKS 2, LIVE_THIRD 1, LIVE_PAIRS 10 (2 x PUBLISH_TOPS 5), LIVE_DESIGN 3, LIVE_TRIES 3,
         TRIED, LIVE_MARK, LIVE_WORK and film_verdict (filmjudge.py:1129-1224, film_verdict from 1138): code gates (free), then 2 looks + 1 third look,
         10 pair looks beside the 5 tops in both orders, then 2 design looks + 1 third, behind a money door.
     No other line of main's filmjudge.py changes; the proving run, the design run and the door's calibration code are main's.
   - version() unchanged: both trees compute version() = 6c6385c10ac3 and design_version() = fdc8483be193 (WI_FAKE=1); none of the
     constants version() hashes is in the diff, so main's proving-run pass still counts. CALIB_MOST_INR 600.0, DESIGN_MOST_INR 125.0.
   - DUET/M4_CALLER_PATCH_19DEC.diff applied as its header says: publicdoor.judge_ready reads door_minus_design and needs
     design_ready; film_verdict asks design_look only after the publish choice passes, twice, a third where the two differ;
     settled yes = fail, unsettled or void = a counted try. The hunk was re-anchored on JOB 36's publish_rows/publish_choice
     loop as the header foresaw. One deviation, documented as JOB 39: judge_ready without a form uses the newest row's form.

3. MONEY STOPS - CHECKED (with desk notes B, C, D, G, H)
   3a. THE LIVE JUDGE (film_verdict) - what one Short and one month can cost
     Prices used: _worst_inr(s) = s x 100 video tokens/s + the text in, plus the whole output room ANSWER_TOK 1000 + THINK_TOK 8000
     out, at Rs 117 a dollar and USD 2 in / USD 12 out a million tokens (the highest Pro price the code knows; the live model's
     own row is used when it has one). models._gemini makes ONE request a look (no retry inside), maxOutputTokens = 9000, so no
     look can bill more than _worst_inr. A pair look carries our film (s) + the top's first SECONDS = 75 s: _worst_inr(s + 75).
     The longest form-D Short is SHORT_MAX_S_D = 75 s.
       one look, 75 s Short ........................... Rs 14.48 at worst
       one pair look .................................. Rs 16.24 at worst
       ONE TRY = 3 looks + 10 pair looks + 3 design looks = 16 calls:
         at worst (every call bills its whole thinking room) .... Rs 249.30  (45 s: 238.07; 60 s: 243.69)
         at the measured / estimated price (costguard) ........... Rs 60.45
     Void retries: a try that ends void (a look, pair look or design look not read; rows or design looks not settled) writes one
     TRIED row; film_verdict returns at once, with no look bought, once LIVE_TRIES = 3 such rows exist (filmjudge.py:1172). A
     pass or fail is recorded by publicdoor.sweep and the film leaves the waiting list. So one Short buys at most 3 tries:
       MOST ONE SHORT'S JUDGING CAN COST: 3 x Rs 249.30 = Rs 747.91 at worst; Rs 181.35 at the measured price (Rs 60.45 if the
       first try settles it). A void try usually costs less than a full try: a look not read stops the buying in that try.
       MOST PER MONTH AT 23 SHORTS (arithmetic, before any door): 23 x 747.91 = Rs 17,201.93 at worst; 23 x 181.35 = Rs 4,171.05
       at the measured price with every Short void twice; 23 x 60.45 = Rs 1,390.35 when each first try settles.
     The Rs 17,201.93 is never reached: it is above the month's cap (Rs 6,370 by default; Rs 10,710 private / 13,250 public after
     his one tap), and the doors below stop the judge first.
   3b. THE MONEY DOOR CANNOT BE PASSED (filmjudge.py film_verdict, in order)
     1. kind not "short", no Short record, no proven judge for its form (publicdoor.judge_ready), no master, no measures: void,
        nothing bought. Code gates fail: "fail", nothing bought.
     2. tries >= LIVE_TRIES: void, nothing bought (before the money is read).
     3. Fewer than 5 tops in the set: void, nothing bought.
     4. most = (LIVE_LOOKS + LIVE_THIRD) x _worst_inr(s) + LIVE_PAIRS x _worst_inr(s + 75) + LIVE_DESIGN x _worst_inr(s), the
        whole try at its worst, against governor.production_room_inr() (the month's cap less the maintenance reserve, earmarks,
        specials, breakout, quality, org, push and pilot pockets). room < most: void, nothing bought. A raise while reading the
        money: void, nothing bought (filmjudge.py:1176-1180).
     5. Every single call then asks governor.monthly_cap_reached(maintenance=False) again before it is sent (_asked,
        filmjudge.py:308): a cap reached mid-try voids that look and stops the buying.
     6. Each look's real cost is written to Cost_Log from Google's own usage numbers (models._gemini), so the next try's
        production_room_inr already counts it. WI_FAKE: _asked returns the offline answer before any call.
     tests/test_s1d_joins.py pins the door's sum (line 177), the costguard line (n = 16, line 204) and the bounded tries (line
     157, test_a_try_that_ends_void_is_never_a_verdict_and_is_paid_a_bounded_number_of_times); all green in Checks.
   3c. THE REST OF THE MONEY STOPS
   - No default cap raised vs main: core.py defaults equal for BUDGET_FLOOR_INR 6370, BUDGET_CEILING_INR 6370, BUDGET_ALL_IN_INR 6500,
     GITHUB_MONTH_MOST_INR 125, CREDIT_FLOOR_INR 2970, CREDIT_COVER_MONTH_MAX_INR 3300, ELEVEN_MONTH_USD 10, MONTH_CAP_OVERRIDES "".
     Changed money cells only make estimates dearer: USD_INR 99 -> 117, PRICE_LIVING_USD / PRICE_KLING_USD 0.10 -> 0.175. New
     GOOGLE_CREDIT_MONTH_INR defaults to 0 (set only by his claim tap).
   - Proving run Rs 600 (CALIB_MOST_INR) and DESIGN_MOST_INR Rs 125 unchanged.
   - allin.py is new in this PR. Its cells (cap 10,710 private / 13,250 public, all-in 13,500, GitHub 2,790 / 250, December 15,203)
     are written ONLY by his own one tap (Set Rs 20,000/month); before the tap allin.limit returns his override and the defaults
     above stand. governor._allin_clamp only lowers (min), never raises.
   - costguard.py film_judge line: n = LIVE_LOOKS + LIVE_THIRD + LIVE_DESIGN + LIVE_PAIRS = 16; the 3 design looks are counted.
   - January fit test (tests/test_s1z_fit.py): passed in the PR's Checks (0 failed of 6,758). Not run locally: this workspace
     lacks cv2 (the repo's test packages were not installed for this review).

4. PRIVACY - CHECKED
   Scanned all 12,661 added lines: no API key pattern (Google, OpenAI, GitHub, Slack, AWS, private key), no e-mail address, no
   44-character Google Sheet id, no Windows user path (only the placeholder C:\Users\x and %USERPROFILE%), no phone number
   (10-digit hits are float digits and test Short ids such as SH209911250900). One report line names a sandbox path
   /home/claude/scratch (a cloud workspace, not personal).

5. PUBLISH WITHOUT THE JUDGE / SPEND WITHOUT THE DOOR - CHECKED
   - Every road to public asks publicdoor.may_go_public / ask first: R1 (release.py yt_upload Short), R2/R3 (Reels), R4
     (hdgate.py before yt_set_privacy public), R5 (episode.py), R6 (contract.py Approve), R7 (manage.py), R8 (hdgate.py
     re-schedule), R9 (spinoff.py), R11 (carousel.py). launch.py's upload check is unlisted, ungated by design and deleted.
   - may_go_public needs the newest verdict "pass" for that exact cut's digest, not his refusal, inside the month's count; no row
     = void. Verdicts are written only by publicdoor.sweep from film_verdict.
   - Paid looks: film_verdict asks production_room_inr before any look; every look passes models' monthly_cap_reached; the topic
     gate's proving run asks extras_allowed for run_bound.

DESK NOTES (not blocking)
 A. Job 43's check 2 ("filmjudge.py equals main's") cannot hold with the M4 caller patch; the real tests (version and
    design_version identical, main's lines kept) pass. Reword for future reviews.
 B. calibrate.yml gains a topic-gate proving step before the film judge's step. Each step asks for run_bound (Rs 600 or the growth
    allowance left), so one calibrate dispatch can spend up to Rs 600 per step, both inside GROWTH_ALLOWANCE_INR. Decide whether the
    Rs 600 is meant per run or per step.
 C. governor.py: a push Short may now spend past its winner part from the month's free room after its plan and the breakout
    pocket (ruling 7.3), still behind _production_kept. No cap raised, but more of an existing pocket is reachable.
 D. costguard prices each design look at the proving run's single-look price (_look_inr); the design look's own price is not
    measured separately.
 E. may_go_public accepts a pass for its cut whatever judge version gave it; a later judge change does not re-open a passed cut.
 F. Merge order after #28: PR #34 (Job 42) needs origin/main merged in and python tools/gen_docs.py run before its own merge.
 G. costguard's film_judge line plans ONE try at the measured price (Rs 60.45); up to 3 void tries and the worst case (Rs 249.30
    a try) are not in the month's plan. The door and the cap stop them, but a month of many void tries spends production money
    the plan does not show, and later Shorts may then wait at the door.
 H. film_verdict's "the looks could not be made" branch (filmjudge.py:1199) returns void WITHOUT writing a TRIED row. Today no
    known raise reaches it after a paid look (the three look functions catch their own failures), but if one ever did, that
    film would buy a new try on every tick, each behind the money door, until the month's cap stops it. Suggest: count a try
    there when any look was bought.
