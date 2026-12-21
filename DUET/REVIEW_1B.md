VERDICT: READY - PR #37 (stage 1b) at 21d98bf, no blocking items. Checks 8 of 8 green (6,824 passed, 0 failed); whatifs/filmjudge.py equals
main's; no money cap raised; no key or personal detail added; every upload still asks the film judge's door first; each item REPORT_JOB_37.md
claims done was proved red before and green after here with WI_FAKE=1. 6 desk notes, none blocks the merge.

DUET JOB 44 - INDEPENDENT REVIEW OF THE STAGE 1B PULL REQUEST. Read only: no code changed. Run on Opus (the job file names Opus).
Start condition: met - PR #37 (desk/stage1b-19dec -> main) is open, its Checks run 50711627180 on the head finished (success), and it carries
"ABOUT TO MERGE 21d98bffd994d4d7215069f14d2f53ab8071717e" (03:07 UTC 21 Dec, Duet job 48).
Reviewed: head 21d98bf of desk/stage1b-19dec against origin/main 7268fbc. main is an ancestor of the head; GitHub reads the PR as mergeable,
state clean. 24 files, +1,324 / -82.

1. CHECKS GREEN - CHECKED
   check-runs on 21d98bf: 8 of 8 completed / success (already_green, guard_and_rehearsal (1)-(6), ready_mail); workflow run 50711627180
   "Checks", attempt 1, success. The six suite parts' logs: 1148 + 1173 + 1113 + 1123 + 1137 + 1130 = 6,824 passed, 0 failed (each part
   deselects the rest). PLAN GUARD: GREEN in all six; rehearsal GREEN (EP202612210253, contract script 11/11, final 28/28).
   Note: the head's own run was a first attempt with no ffmpeg/apt failure (the 403 of job 48's run was on 2607bb2, not on this head).

2. whatifs/filmjudge.py EQUAL TO MAIN'S - CHECKED
   git diff origin/main(7268fbc) 21d98bf -- whatifs/filmjudge.py: empty. Nothing under proving/ or shim/ changed (diff empty).
   So version()'s constants (GATES, BAR, the questions) are main's; the judge's calibration is untouched.

3. NO MONEY CAP RAISED - CHECKED
   - Settings changed by the PR (whatifs/core.py DEFAULTS): SHORT_STILLS_LOOK_ON (new, TRUE), SHORT_RELOOK_ON (new, TRUE), OBSERVATORY_ON
     FALSE -> TRUE (core.py:1837), OBS_WATCHLIST "" -> 16 public channel ids (core.py:1841), OBS_ON_DONE (new, auto). No cap, *_MOST_INR,
     month cap or price cell is changed; OBS_CAP_INR stays 150 (core.py:1838). costguard.py, allin.py, finance.py, proving/ untouched.
   - New paid calls and their door:
     a. Item 1 set look + up to 3 re-makes and item 3 last simpler try: counted in the picture money door's worst case
        (shorts2._picture_door, shorts2.py:1292: (1+2+1) looks and (2+1) pictures a picture, + the set look and min(n,3) x (picture + look)).
     b. Item 2 re-look: shorts2.relook (shorts2.py:2437) asks _budget_ok with _relook_inr (shorts2.py:2431: stranger + LOOK_EST_INR) BEFORE
        each try; a shut door spends no try; at most 3 tries, 6 h apart.
     c. J7 code mend: pays only its second look (shorts2.py, est = stranger.inr when not a redo).
     d. Item 4: the Observatory now spends, up to OBS_CAP_INR Rs 150 a month (inside R&D's cap) - a new spend switched on, not a raised cap.
   - The January fit test (tests/test_s1z_fit.py) ran green in the Checks run on this head.

4. PRIVACY - CHECKED
   Scan of the 1,324 added lines: no e-mail address (3 hits are "@pytest.mark"), no key shape (AIza, sk-, ghp_, xox, BEGIN), no Windows or
   home path, no 44-character Sheet id (1 hit is a test name). Phone-like hits are fake Short ids in tests (e.g. SH209912190901). The 16
   channel ids are other channels' public YouTube ids, named in truth.SCAN_BASELINE with their reason. Added lines: 0 non-ASCII bytes, 0 CR.

5. NOTHING PUBLISHES WITHOUT THE JUDGE'S PASS OR SPENDS WITHOUT THE MONEY DOOR - CHECKED
   - The one new road to the public is item 2: a re-looked Short whose every check now passes goes through shorts2._route, the road of every
     checked Short (owner card / his eye, or release.queue + release.short). release.py:620 asks _door (publicdoor.may_go_public, the film
     judge's pass for this cut) before ANY platform is sent; a fail sets FILE_HELD (film_verdict). Unchanged by the PR.
   - A re-look never touches a Short with a FAIL, WAIVED or script-gate row, or a file-held Short (_to_relook; tests item2 3 and 4).
   - Every new paid call is behind a door (point 3). Item 1 never holds a Short; item 3's hold (PictureHeld) is before any clip is bought.

6. EVERY ITEM REPORT_JOB_37.md CLAIMS DONE: ITS TEST RED BEFORE, GREEN AFTER (WI_FAKE=1) - CHECKED
   Method: the item's test file(s) from its commit put on a git-archive copy of the commit before (red), then the item's own commit (green).
   Python 3.13, opencv-python-headless, soundfile, time-machine installed in this workspace on the owner's yes (21 Dec, 03:19 UTC).
   | item | commit (before) | tests | red | green |
   | 1 J4/J5 stills look | 4e920c0 (470e747) | test_stage1b -k test_j4 | 11 failed | 11 passed |
   | 2 re-looks | 8bd1f51 (4e920c0) | test_stage1b -k item2 | 9 failed | 9 passed |
   | 3 eye's show, last try | ae25788 (8bd1f51) | picture_mend a, b, c, c2, c3 + the door test (3 cases) | 8 failed | 8 passed |
   | 4 Observatory on | c7e4dd7 (ae25788) | test_stage1b -k item4 | 4 failed | 4 passed |
   | 6a order leak | db5faa7 (c7e4dd7) | test_stage1b -k item6 | 1 failed | 1 passed |
   | 6b onepr_d d1/d4 | c40184e (c7e4dd7) | old test_onepr_d d1, d4 on c40184e's code | 2 failed | new file 7 passed |
   | 6c release pin | c40184e (c7e4dd7) | old pin test on c40184e's code | 1 failed | new pin 1 passed |
   6b is a tests-only change, as the report says: the new test_onepr_d also passes on the code before (7 passed); its red is the old tests
   failing on the current code.
   On the PR head 21d98bf: test_stage1b + test_picture_mend_15dec + test_onepr_d 64 passed; the one-process leak run (test_qc_mend_15dec,
   test_long_l5, test_v12_look 15/16/21/25/26) 19 passed; test_v12_release's wired test 1 passed.
   Not claimed by REPORT_JOB_37 and not red-proved here: J3, J8, J7 (94f2461, 49fc556, 20c4fe9, done before job 37); their tests are in
   test_stage1b and passed on the head.

DESK NOTES (none blocks the merge)
A. ITEM 5 (J1/J2) IS NOT IN THIS PR. A film-judge fail is still not remade from its own reasons. Its blocker (stage 1's per-film judge not in
   main) is gone: PR #28 is merged. It needs its own job after this merge.
B. NO COSTGUARD LINES for the set look, the last simpler try or the re-look (REPORT_JOB_37 fault 1). Each is behind its door, but the month's
   estimate does not count them. Worst a Short (report's table): set look Rs 5.97-8.78, its re-makes Rs 9.48, last try Rs 3.16 a picture,
   re-looks Rs 53.31-55.44.
C. THE OBSERVATORY SWITCHES ON LIVE through manage.observatory_on_move (manage.py:1471, once) at the next learn() or setup(): a new spend of up
   to Rs 150 a month. The runbook's policy line that its old note asked for was not found (report fault 7).
D. A LOOK BAR VOID TWICE (LOOK_MAX_VOID 2) is never cleared by the re-look (report fault 2).
E. OTHER IMPORT-TIME COPIES (render.py, room.py, drawn/overlay/showfx) can keep a test's fake the way art.py did; conftest guards art only
   (report fault 8).
F. RELOOK_GAP_H = 6 h and the 16-channel rings are job 37's own choices (report: choices the desk may overrule).

Credit: the Duet credit meter is not readable from this chat.
