# REPORT - DUET JOB 54: Short mends (22 Dec 2026)

Branch duet/job54-shortmends, from origin/main ad9bcee1. Model Opus. No paid run, no workflow started by hand, no merge.
Files changed: whatifs/shorts2.py, whatifs/org/look.py (item 1 needs it), tests/test_job54_short_mends.py (new), five tests that pinned a
changed line (each with a comment), this report. Not touched: formats.py, publicdoor.py, cli.py, any workflow, filmjudge.py, proving/, shim/.
shorts2.py lines 315 and 1498-1569 of main (other writers) are not touched: every change sits outside them (make() itself is unchanged).
Every line the job names was read first and matched main ad9bcee1's text.

## Commits

- 440e2a10 JOB 54: the four items, their tests and four tests that pinned changed lines.
- 5a63a365 one more test that pinned the old 72 hours (tests/test_partb_to.py test_to6_the_first_three_shorts_wait_72_hours_for_his_eye:
  now 24 hours; its name is kept, its comment says why).
- the commit that adds this report.
- tools/sweep.py, one line (a test harness that pinned the old wait; outside the job's file list, so said here): PR 55's Checks part 1 was
  red on tests/test_patch2_shipped_s2.py - the sweep's child asked the first Shorts' eye card for CREATIVE_REVIEW_WAIT_H (72). It now asks the
  default, SHORT_EYE_WAIT_H. Red before the fix here too (the same failure), green after; the five tests that read tools/sweep.py's text pass.
- d42c474a origin/main (2e11ff7e, 11 commits newer than ad9bcee1) merged in. One conflict, tests/test_stage1b.py: main's stand-in of _budget_ok
  now takes the run's day (desk A3) and this job's stand-in of look.run takes `again` - both kept. `python tools/gen_docs.py` then changed nothing.

## 1. A look void twice is never asked again - MENDED

- look.run takes `again=False`. Only `again=True` passes over LOOK_MAX_VOID; shorts2.relook calls it so (`LOOK.run(..., again=True)`).
  The making calls it as before, so LOOK_MAX_VOID keeps its meaning while the Short is first made.
- relook still bounds the asks: RELOOK_TRIES tries, RELOOK_GAP_H apart, each through the money door (_budget_ok), and look.run's own month cap.
- Nothing passes without a look that ran: on main, a look bar switched off at the later tick wrote the row "not part of the run" and the Short was
  handed over unlooked (red on main, below). Now relook skips such a Short (no try counted, one log line) and it stays kept for his tap.
- Pinned test changed, with a comment: tests/test_stage1b.py test_item2_a_look_bar_that_could_not_look_is_asked_again_through_its_own_session
  (its stand-in look.run takes `again`, and the test now also checks relook asks with again=True).
- Tests (tests/test_job54_short_mends.py): two voids then a pass: released (RED on main: no session was asked, the Short stayed kept);
  then a fail: kept, and the fail stands from the log at the later ticks (no new session) (RED on main); three later voids: kept, no fourth ask
  (RED on main: no ask at all); no money: not asked, no try (green on main too: a guard); look bar off: not released (RED on main: released);
  LOOK_MAX_VOID still binds the making (green on main too: a guard).

## 2. The first Shorts wait 72 hours, later ones 24 - MENDED

- One line changed in shorts2._route: under his eye (RELEASE_SHEET_ON and SHORT_EYE_ON) the first SHORTS_REVIEW_FIRST_N wait SHORT_EYE_WAIT_H like
  the rest. A choice the job left open: with SHORT_EYE_ON FALSE the first ones still get his Approve / Remake card with its 72 hours, as before
  (the cell SHORT_EYE_WAIT_H is "hours a checked Short ... waits for his eye", and with the eye off there is no eye card). If he wants 24 there
  too, it is the same line without its second condition.
- Follow-ups (SHORT_EYE_FOLLOW_H, the smaller of it and the wait) and TWO_SCREENS_ON FALSE behave as before. With the cell's default 3 a
  follow-up among the first ones still waits 3 hours; if SHORT_EYE_FOLLOW_H were ever set above 24 it would now be capped at 24, not 72 (a
  follow-up never waits longer than a planned Short).
- Tests: the first card says SHORT_EYE_WAIT_H (24, and 30 when the cell says 30) (RED on main: 72); past the first ones 24, follow-ups 3, eye off
  72 with Approve, TWO_SCREENS_ON FALSE special_review "not posted" 72 (green on main too: guards).
- Pinned tests changed, with comments: tests/test_roles_o.py test_o3_the_first_shorts_keep_their_longer_wait (72 -> 24) and
  test_o3a_among_the_first_shorts_a_follow_up_takes_the_smaller_wait (its planned first Short: 72 -> 24); tests/test_partb_to.py
  test_to6_the_first_three_shorts_wait_72_hours_for_his_eye (72 -> 24, posted by his silence after 25 hours).

## 3. One faulty picture loses the whole Short - MENDED

- Where _picture_mend raised PictureHeld after PICTURE_FIX_TRIES re-makes and the last simpler try, it now calls _picture_road first. Each road is
  tried once:
  - (a) the director's words for that sentence written anew: one short_writer call (PICTURE_ANEW: a different, easier picture of the same
    meaning, positive words only; the eye's fault words are never passed), the new words cleaned by _show, put in the shot's own frame (its view;
    form D: looks.words), one picture bought (seed `<ep>|<i>|anew`), one look. Through the money door first: one writer call
    (SHORT_VARIANT_EST_INR, an upper bound) + one picture + one look; a push or breakout Short pays from its own part (governor.extras_allowed), as
    the picture door does; too little of the job's time left shuts it too.
  - (b) still a no, or (a) shut: the picture looked at just before it in this make, when it passed the eye, in another framing (seen closer,
    1.35x, upper middle; code, Rs 0). Never for the opening scene, never for the scene that is the Short's whole point (_the_point: its payoff
    sentence when the payoff can stand, else its last beat).
  - Neither open: held as today (PictureHeld). A picture that failed the eye never reaches the film: (a)'s failed picture is overwritten by (b)
    or the Short is held before any clip is bought on it.
- The place is owed, not lost: a held Short is written FAILED (picture ...) by shorts2.run's crash road, never made; makeup.short_lost counts every
  such unmade Short of the cadence as a lost place, which the month makes up (makeup.py, its money doors decide as for any lost place). A push
  (PSH) or breakout (BRK) follow-up is outside the cadence: its ladder order is marked tried (LAD.order_tried) and is tried again after
  ORDER_WAIT_H; push.py has no count of its own that a held Short could lose. Test below: the held Short is FAILED and short_lost is 1.
- Tests: the new picture passes: the Short is made, its clip bought on the new picture (RED on main: PictureHeld); it fails but the neighbour
  passed: the neighbour shown twice, its pixels exactly the reframed neighbour and not the neighbour itself (RED on main); the opening scene, and
  the point scene: written anew once, then held, no clip (RED on main: no road); every picture faulty in a whole run: tried anew once, held,
  FAILED (picture ...) and owed by makeup.short_lost (RED on main); no money: nothing written or bought - the neighbour (free) still stands in,
  the opening is held (RED on main for the neighbour case; the opening case is green on main too: a guard).
- Pinned tests changed, with comments: tests/test_m6_picture_stop.py test_a_picture_still_faulty_stops_before_its_clip and
  tests/test_picture_mend_15dec.py test_c_never_more_than_two_remakes_then_the_short_stops_before_that_pictures_clip now shut both new roads
  (stub of _picture_road), so they still prove the hold and its words.

## 4. A later look on a machine that cannot look burns its try - MENDED

- relook returns at once when shutil.which("ffmpeg") is None: no try counted, nothing asked, one log line.
- Test: no ffmpeg: no try counted, no look, one log line (RED on main: the try was counted and the look ran).
- Where relook should be called beside the judge: the branch desk/judge-here-22dec named by the job is not on the repository (checked
  `git ls-remote` on 22 Dec, 03:25 UTC), so I could not read it. On main, relook runs only from specials.ready_sweep (manage.py's tick). It should
  also be called once in the same job that runs the film judge on the machine with ffmpeg, right after that job's judge pass, so a Short kept for a
  void look is asked again where a look can read the film; the tick's call then logs its one line and spends nothing.

## Checks (local, this workspace)

Python 3.13 with the repo's test packages in the job's own workspace (CI uses 3.11), WI_FAKE=1, WI_NO_SKIPS=1, no keys, no network.

- Dashboard server and page: node --test mission_control/test_worker.mjs - 17 passed, 0 failed.
- Plan Guard: python tools/plan_guard.py - GREEN.
- Free rehearsal (WI_FAKE=1 WI_SMALL=1): REHEARSAL: GREEN.
- L1 renderer trial: not run (continue-on-error in Checks; skia is not installed here).
- New tests: tests/test_job54_short_mends.py 16 passed on the branch; on a git-archive copy of main ad9bcee1 12 failed and 4 passed (the 4 are
  the guards named above: no money, LOOK_MAX_VOID at the making, the unchanged waits, the opening held with no money).
- Unit tests: the WHOLE suite does not fit this workspace (4 cores; one part of six reached 6% in 15 minutes, so about 6 hours). Run instead,
  in 3 parts: the 81 test files that touch the changed code (relook, the look bar, the picture eye and its hold, the hand-over and its cards,
  the stills, Shorts) - 1,703 passed, 2 failed:
  - tests/test_partb_to.py test_to6_the_first_three_shorts_wait_72_hours_for_his_eye pinned the old 72 hours: updated (commit 5a63a365), green.
  - tests/test_onepr_g.py test_s1_the_name_mark_shows_at_its_moments_above_the_labels_and_nothing_else_moves fails the same way on main ad9bcee1
    in this workspace (the name mark's band 80..135 px, at most 134): this machine's font or caption library, not this change.
- After the merge of main 2e11ff7e, run again: every test file main changed (23) and this job's five changed or new test files, in 3 parts -
  493 passed, 0 failed. Dashboard 17 passed, Plan Guard GREEN.
- The pull request's own Checks run (six machines) is the whole suite; its result is the one to read before merging.

## What is left, and why

- Merging is the owner's. The PR's own Checks run is the six-machine whole suite.
- desk/judge-here-22dec does not exist yet: the call of relook beside the judge (item 4) is for whoever writes that branch.
