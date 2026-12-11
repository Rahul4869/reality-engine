CREDIT: USD 129 of 500 used

# REPORT JOB 19 - MEND WHAT JOBS 14, 15 AND 16 FOUND (branch duet/resilience, cut from FINAL HEAD ec6203f)

Two sessions did this job: the first (cut off at 18:30 UTC 11 Dec) made the commits up to 4bb2f7a; the second finished it
(C2, C2b, C5, C6, item 11, and five small mends of the first session's commits that broke an existing test or put an id or a
file path in his words). Every item's own test file was run once more on the final head (section 6).

## 1. The commits, in pick order (oldest first; each is product code and its test only, no file under DUET/)
| # | Commit | Item |
|---|---|---|
| 1 | 847c53e | (1) job 15 F5+F7: an empty balance or a refused key is the account's fault, never the model's |
| 2 | 583c9b3 | (2) job 15 F4: a one-hour outage never loses a long video |
| 3 | ea4d692 | (3) job 15 F1: no duplicate upload - "done, id unknown" |
| 4 | 86e5641 | (4) job 15 F2: a fal job already taken is asked again before anything is bought anew |
| 5 | bab5920 | (5) job 15 F3: the cover art is not bought again on a resume |
| 6 | 6979cd1 | (6) job 15 F9: a cost row is never written twice |
| 7 | d6379db | (7) job 14 F2: the slot on the 1st counts in the slot's month |
| 8 | f53ca10 | (8) job 15 F13: the failed-tries mail and card say the cause in plain words |
| 9 | 2f2e430 | (9) job 15 F12: the dashboard's store being down is told once |
| 10 | 54a8bbe | (10) job 9 #1: a Short drawn without its caption font fails its type check |
| 11 | 6e575b2 | (12) job 15 F6: a provider out of balance or quota is not asked again by every call |
| 12 | 9cdaa19 | (12) job 15 F8: a fal submit answer that names no job is never polled |
| 13 | 11ad936 | (12) job 15 F10: a Drive file stored without its id is not stored again |
| 14 | 0f7eff0 | (12) desk 8 + job 6: an unreadable YouTube answer never stops the release; PREPROD_JOB_MAX_HOURS bounded |
| 15 | e8c6172 | (12) job 16 M3, M3b, M4, M8: Merge or Reject on a change GitHub already settled |
| 16 | 4bb2f7a | (12) job 16 T1-T4: an old button or link on a settled matter answers plainly |
| 17 | b4d188d | (6, test only) mends commit 6: its test's made-up address broke test_v12_b10's package scan |
| 18 | 4f21b41 | (12 T1, test only) mends commit 16: one more pin of the old "<id> already ANSWERED" words (test_v12_b10:1140) |
| 19 | 1dd9985 | (12) job 16 C2, C2b: portraits locked on any road take their card off every face |
| 20 | 4baf4fc | (12) job 16 C6: a duty past its day is one card, not two |
| 21 | 120c79d | (12) job 16 C5: the dashboard shows a cover pick only where he was asked for one |
| 22 | 2139f70 | (11) job 14 F5: torch, kokoro, transformers capped at the release of 11 Dec |
| 23 | 5ec0429 | (3, test only) mends commit 3: test_v83's stand-in for retry takes the new `stop` keyword |
| 24 | 7cd5493 | (3) mends commit 3: the "done, id unknown" alarm names the video by its title, never an id |
| 25 | ab80ffa | (10) mends commit 10: the held Short's reason has no file path |
PICK NOTE: 17 belongs with 6, 18 with 16, 23 and 24 with 3, 25 with 10 - picked without them, test_v12_b10 (2 cases) and
test_v83 (1 case) go red, and his words carry an episode id or a file path.

## 2. Per item: DONE / NOT DONE, with its tests (red on ec6203f, green on the final head unless said)
1. DONE (847c53e). tests/test_duet_resil_account.py; job 15's test_duet_outage_fal.py, test_duet_outage_text.py (F5, F7). Switch ACCOUNT_FAULT_ON.
2. DONE (583c9b3). tests/test_duet_resil_slot.py (12 cases); test_duet_outage_production.py (F4). Switch OUTAGE_FREE_TRIES_ON.
3. DONE (ea4d692, 5ec0429, 7cd5493). tests/test_duet_resil_upload.py (incl. test_the_alarm_names_the_video_by_its_title_never_by_an_id);
   test_duet_outage_youtube.py (F1).
4. DONE (86e5641). tests/test_duet_resil_fal_taken.py; test_duet_outage_fal.py (F2).
5. DONE (bab5920). tests/test_duet_resil_art.py; test_duet_outage_production.py (F3). Switch ART_RESUME_ON.
6. DONE (6979cd1, b4d188d). tests/test_duet_resil_cost.py; test_duet_outage_messages.py (F9). Sheet: column "cid" appended to Cost_Log.
7. DONE (d6379db). tests/test_duet_resil_slot_month.py; job 14's test_duet_year_clock.py (F2). Switch SLOT_MONTH_ON.
8. DONE (f53ca10). tests/test_duet_resil_cause.py; test_duet_outage_production.py (F13). Switch FAIL_CAUSE_ON.
9. DONE (2f2e430). tests/test_duet_resil_dash.py; test_duet_outage_messages.py (F12). Cells DASH_DOWN_TELL_AFTER (3), DASH_DOWN_COUNT.
10. DONE (54a8bbe, ab80ffa). tests/test_duet_resil_font.py. Switch SHORT_FONT_NEEDED_ON; ENFORCEMENT_MATRIX row added.
11. DONE IN PART (2139f70). tests/test_duet_resil_pins.py: torch>=2.2,<=2.15.0 on all 12 torch lines of 11 workflows,
    kokoro>=0.9.4,<=0.9.4 and transformers>=4.44,<=4.57.6 in requirements.txt (the newest release inside the old ranges on
    11 Dec, read from PyPI's JSON pages). A cap, not "==": the CPU index of PyTorch could not be read from this machine, and
    tests/test_v83.py requires a "<" in every requirement. NOT done (a desk call, FOR THE DESK 2): job 14's
    test_the_tests_install_what_the_paid_jobs_run stays red - the Checks test job installs none of the three.
12. job 15 F6 DONE (6e575b2, test_duet_outage_text.py, cell REFUSAL_HOLD_MIN); F8 DONE (9cdaa19, test_duet_outage_fal.py);
    F10 DONE (11ad936, test_duet_outage_messages.py); desk 8 and job 6 PREPROD bound DONE (0f7eff0, test_duet_resil_guards.py);
    job 16 M3, M3b, M4, M8 DONE (e8c6172, test_duet_settled_merge.py); T1-T4 DONE (4bb2f7a, 4f21b41, test_duet_settled_stale_taps.py);
    C2 and C2b DONE (1dd9985: test_gap_c2_..., test_gap_c2b_..., test_c2_the_clock_lock_closes_the_card_and_a_card_with_a_portrait_still_a_draft_stays);
    C6 DONE (4baf4fc: test_gap_c6_a_duty_past_its_day_is_one_card_not_two, test_c6_his_done_on_the_first_card_still_closes_the_duty);
    C5 DONE (120c79d: test_gap_c5_..., test_c5_a_cover_pick_he_was_asked_is_one_card_on_every_face_and_leaves_with_his_pick);
    C2c NOT DONE - a ruling stands in the way (FOR THE DESK 1); its red test stays on duet/settled only.
    All in tests/test_duet_settled_rows.py (C1, C1b, C3, C4 are not this job's: their tests stay on duet/settled).

## 3. Moved pins, each with its cause
- tests/test_v12_owner.py len(asked) 72 -> 73 (847c53e): the new kind "recharge" has its plain name.
- tests/test_v12_owner.py row 20 default "it waits; it closes after 7 days" -> "it waits while the change is open" (e8c6172): M8,
  the promise the card did not keep.
- "<id> already ANSWERED" -> the plain line (4bb2f7a, 4f21b41): tests/test_pr11_growth.py:84, tests/test_v12_owner.py:1694-1695
  and :2002, tests/test_v12_strategy.py:581, tests/test_v94a.py:157, tests/test_v12_b10.py:1140 - cause T1 (an id and a status
  word in his words).
- tests/test_v12_b10.py::test_a_duty_card_has_no_clock_and_is_still_open_after_the_inform_keep_time (4baf4fc): asserted both duty
  cards OPEN after the late sweep - the two cards of one duty C6 names. Now [ANSWERED, OPEN], neither with a clock; ruling B18 stands.
- tests/test_v83.py:161 (5ec0429): a stand-in of publish.retry with the old signature; it now takes stop=() and ignores it, as the
  other three stand-ins (lambda fn, **k) do. Cause: item 3's new keyword.
- tests/test_duet_outage_messages.py (b4d188d): owner@example.invalid -> owner@example.com (the package scan allows only
  example.com/.org); no baseline raised.

## 4. What the owner sees change (exact words; <...> is filled in)
- Item 1, a provider's money ran out - ONE card a provider, button Seen: "Recharge fal: fal's balance ran out. New pictures and
  clips cannot be bought until it is topped up. Recharge fal: https://fal.ai/dashboard/billing" (Claude: "The writing and
  checking move to Google's models until it is topped up."; Google: "The narration uses the free stand-in voice until it is
  topped up."). If he does nothing: "nothing changes: every run tries fal again by itself and goes on once it answers". No more
  "please choose a model" for an empty balance.
- Item 2, item 4, item 5, item 6, item 7, item 11: no new words - fewer lost slots, nothing bought twice, the books not
  overstated, the slot on the 1st made on time, no new release met first by a paid job.
- Item 3: one alarm, never a second upload: 'The upload of "<the video's title>" reached YouTube, but YouTube did not say which
  video it is, so it is not uploaded again.' + " Nothing is uploaded again until YouTube has been looked at - the next run checks
  there first." (a scheduled video also gets the older sentence on when it goes public by itself - FOR THE DESK 4).
- Item 8, the failed-tries mail and card: each line "<title>: stopped before it was finished (<India time>)." now ends with the cause
  when an outside service stopped it: "<title>: stopped before it was finished (<India time>): fal's balance ran out." (or "Claude
  refused the pipeline's key", "YouTube did not answer"); nothing is added when the cause is our own.
- Item 9, ONE note after 3 refused dashboard updates in a row: "Your dashboard is not updating: its store refused the last 3
  updates, so it still shows the last numbers it got. Videos and messages go on as before. If you do nothing, the dashboard
  stays as it is and updates again by itself once its store takes them."
- Item 10, a Short drawn without its caption font is held, never posted: "Your new Short is made and kept; it is not posted. it
  did not pass these checks: words big enough to read on a phone. What they found: its caption font was missing when it was
  drawn, so its words are in a stand-in font. Nothing for you to do." (and the link to watch it).
- Item 12, F6, F8, F10, desk 8, job 6: no new words (fewer refused requests and waits; no 15-minute poll of nothing; one copy in
  Drive; the release waits a tick instead of stopping).
- M3, M3b, M4: an old Merge or Reject on a change GitHub already settled answers "Change #<n> was already closed on GitHub, so
  nothing was merged." or "Change #<n> was already merged on GitHub, so nothing was closed."; nothing is merged or closed.
  M8: the Merge card's "if you do nothing" now reads "it waits while the change is open" (it said "closes after 7 days").
- T1-T4: a tap on a settled card (WhatsApp, dashboard, an old list row) answers "This was already settled on <day> <Mon>:
  <what was done, e.g. closed on GitHub>. Nothing was changed." - no id, no status word, no "Done:"; the e-mail link's page says
  "Not recorded again: this question was already answered on <day> <Mon>: <what was done>."
- C2, C2b: locking portraits on the dashboard, by the e-mail link or by the clock takes the "Character pictures" card off
  WhatsApp's list, the morning count and the dashboard at once; an old tap on it: "This was already settled on <day> <Mon>:
  portraits locked. Nothing was changed."
- C6: a duty past its day is ONE card - the late one ("LATE - a duty of yours was due on <date> and is not done: <what>. ...
  Tap Done when it is done.") replaces the first; his Done on the first (an older message) still closes the duty.
- C5: with the two screens on, the dashboard shows "Pick the cover for <title>" only where the pick card was sent to him: the
  dashboard, WhatsApp, the morning message and the evening mail count the same.

## 5. FOR THE DESK (most important first)
1. C2c, NOT DONE - one portrait card counts 2 on the dashboard and 1 everywhere else. The dashboard draws ONE card per character
   (Lock / Redo each), WhatsApp ONE card for all characters of a round (Approve A, Approve B, Remake ...). Ruling RUL-U1h 1 pins
   both shapes (tests/test_v12_f318.py:321 "the dashboard holds a card per character with its own Lock and Redo"; :250 and
   tests/test_v12_owner.py:1611 pin per-character cards even with no card row at all). One count needs one of: (a) the dashboard
   draws one card per open portrait card row, with a Lock and a Redo per character on it, and none where no row stands (moves
   those three pins); or (b) "Needs you" counts each character of a portrait card as a matter of its own (notify.needs returns
   rows: WhatsApp's list would show the same card twice). The red test is on duet/settled (test_gap_c2c_...). Your call.
2. Item 11, the rest of job 14 F5: the caps freeze what paid jobs install today, but (a) the Checks test job still installs none of
   torch, kokoro, transformers (job 14's test_the_tests_install_what_the_paid_jobs_run stays red): installing them there makes
   Checks slower (torch CPU is about 200 MB); (b) what they pull in still floats (misaki, huggingface-hub, tokenizers, spacy and the
   rest): a lock file or a constraints file (DUET/year_constraints.txt on duet/year is a base) would hold them; (c) Checks runs only
   on a pull request or by hand; (d) who raises a cap, and how the new version is proven first (a dry run of the voice and the
   depth model on a free machine before the cap moves).
3. JOB 14 F4, Drive filling up - a design in words, no code:
   - The reading: once a day, the tick reads Drive's own quota (limit and usage, one free call) and the size of what the pipeline
     keeps there by kind (long masters, Short masters, promoted Shorts' footage, checkpoints, backups), into one row of a tab.
   - The alarm: ONE card when usage passes a line (80 percent), replaced (same key) at 90 and 95 percent, never one a day. Its words:
     "Your Google Drive is 80% full (12 of 15 GB). Nothing of yours is deleted. If you do nothing, videos go on being made; at 95%
     new copies that only help a retry are no longer kept." Buttons: "Free 4.2 GB" and "Not now".
   - Old masters, when nothing of his may be deleted without his tap: the code only PROPOSES. The card lists exactly which files
     would go and their total: masters of long videos public for more than 90 days whose YouTube copy the platform read back,
     masters of Shorts the ladder passed over, backups beyond the newest few. His one tap moves exactly those files to Drive's
     trash (30 days to take them back; nothing is erased for good by the pipeline), each move read back; the list is frozen when the
     card is sent and a file added later is never in it. "Not now" or silence deletes nothing.
   - Protecting the money: before any paid step, preflight asks for the room the job needs (the checkpoint and the master, about
     2 GB); without it the slot waits before anything is paid, and the card says why. At 95 percent the pipeline stops writing
     what only helps a retry (old checkpoints of finished videos, second backups) but never what a video in production needs.
   - Cells (desk-set, levers of no department): the two lines in percent, the age of masters proposed, the room preflight asks for.
     SHORT_MASTER_KEEP_DAYS 0 (keep for ever) stays his.
4. The older "upload may or may not have reached YouTube" alarm (PATCH2 P1, publish._upload_unknown) still names the episode by
   its id and says a time in UTC ("... goes public by itself at <date> <time> UTC ..."); tests/test_patch2_publish.py:42 pins it.
   Only item 3's own new line was changed to the title here.
5. Red on ec6203f too, not touched (each failed with the same assertion on ec6203f, run in a clean worktree of it):
   test_v12_afb_bowner::test_f2_a_tick_in_the_gap_never_closes_the_final_gates_card (the card now says the check in plain words,
   "no stretch of the video looks like a still photo"; the test looks for the code name "aliveness"); test_job2b_tick's idle-tick
   read count (17 reads, limit 12) and its [release] case; test_v12_exec::test_decisions_executed_passes_on_real_tickets... (29 vs
   28); test_v89's two cost-sum cases; test_v12_hdgate: the same 17 of 43 fail on ec6203f and on the final head (identical list);
   test_v12_motion::test_a_whole_long_video_moves_as_it_paid_... (the ladder gate starts no long video: "1 Short(s) have no
   numbers yet"); test_job3_short_formats::test_a_made_short_of_format_a_has_big_words_... (top line 3.9% in the stand-in font on
   a machine without fonts/Anton-Regular.ttf - the fault item 10 now holds in a real run); test_v12_look::test_18_a_void_look_...
   (expects look_bar right after viewer_floor; film_stranger stands between them on ec6203f as on the head - read from
   contract.FEATURES on both, the test itself not re-run on ec6203f).
6. Seen: during two of the runs in section 6 the machine's proxy refused three connections to trends.google.com - a code path
   (manage.py:725 or research.py:88, both behind `if not FAKE`) was reached by a test that sets FAKE off. Nothing went out (the
   proxy refused it); which test it is was not traced.
7. M3b: a Merge tapped on a change already MERGED answers "Change #<n> was already merged on GitHub, so nothing was closed." -
   true, but "nothing was merged again" would read better. Not changed here (words of commit 15, as the desk read them).
8. C2, C2b, C5 and C6 (as M3-M8 and T1-T4 before them) have no Settings switch of their own: each closes or stops drawing a card
   whose matter is settled, and the old behaviour is the fault itself. Say if a switch is wanted; items 1, 2, 5, 7, 8, 9, 10 and
   F6 have theirs.

## 6. The test runs (on the final head ab80ffa unless said; one pytest at a time, no xdist; WI_FAKE=1 WI_NO_SKIPS=1 always)
Command form: `cd /home/claude/resil && WI_FAKE=1 WI_NO_SKIPS=1 timeout 1800 python -m pytest <files> -q -p no:cacheprovider`

A. Every job 19 test file and the job 14/15/16 test files it turns green, in ONE run
   (`tests/test_duet_outage_fal.py ... tests/test_duet_year_clock.py`, all 22 files `tests/test_duet_*.py`) - exit code 0:
```
........................................................................ [ 43%]
........................................................................ [ 87%]
.....................                                                    [100%]
165 passed in 243.97s (0:04:03)
rc=0
```
B. The files that pin the changed words or import the changed modules, after the last commit:
- tests/test_v12_b10.py - exit 0: `126 passed in 462.69s (0:07:42)` (last 5 lines: dots to [100%], this line, rc=0)
- tests/test_v12_owner.py - exit 0: `179 passed in 405.72s (0:06:45)`
- tests/test_v12_f318.py - exit 0: `34 passed in 2.78s`
- tests/test_v12_release.py - exit 0: `35 passed in 1061.14s (0:17:41)`
- tests/test_v12_cutdowns.py - exit 0: `50 passed in 218.76s (0:03:38)`
- tests/test_v12_drift.py - exit 0: `62 passed in 71.99s (0:01:11)`
- tests/test_patch2_whole.py - exit 0: `5 passed in 220.73s (0:03:40)`
- tests/test_job3_short_formats.py - exit 1 (red on ec6203f too, section 5 item 5):
```
[INFO] job : viewer's seat: 1 breathing pause(s) of 0.7 s placed in the voice (one at least every 30 s)
=========================== short test summary info ============================
FAILED tests/test_job3_short_formats.py::test_a_made_short_of_format_a_has_big_words_moves_at_once_shows_its_scenes_and_a_bed_under_the_voice
1 failed, 12 passed in 115.18s (0:01:55)
rc=1
```
- tests/test_v12_look.py - exit 1 (the same FEATURES order on ec6203f, section 5 item 5):
```
tests/test_v12_look.py:647: AssertionError
=========================== short test summary info ============================
FAILED tests/test_v12_look.py::test_18_a_void_look_of_a_long_video_holds_nothing_and_the_check_is_wired
1 failed, 46 passed in 1160.96s (0:19:20)
rc=1
```
- tests/test_v12_motion.py - exit 1 (the one case fails the same on ec6203f: `1 failed in 44.34s`):
```
[WARN] setup : no long video is started: 1 Short(s) have no numbers yet (public views come after 48 hours, the true numbers ...
=========================== short test summary info ============================
FAILED tests/test_v12_motion.py::test_a_whole_long_video_moves_as_it_paid_shows_its_stock_under_the_rules_and_draws_its_cast
1 failed, 61 passed in 478.98s (0:07:58)
rc=1
```
- tests/test_v12_hdgate.py - exit 1 on the head (`17 failed, 26 passed in 438.15s`) and exit 1 on ec6203f (`17 failed, 26 passed
  in 504.23s`); the two FAILED lists are identical (diff empty).
C. Earlier on this session's heads (before commits 23-25 unless the file pins their words; each exit 0, summary line):
   test_v83 41, test_patch1_publish 9, test_patch2_publish 7, test_af_L6 3, test_af_L1 2, test_v82 32, test_v101_steward 14,
   test_v12_money 34, test_patch1_money 9, test_af_L3 5, test_af_L4 3, test_v101 14, test_v102 18, test_v9_cost 8,
   test_v91_matrix 30, test_hardening 21, test_patch2_minor 3, test_v94a 30, test_split_suite 8, test_docs_current 37,
   test_v111_enforce 14, test_pr11_growth 34, test_v12_pk 38, test_v12_ms1 40, test_v891 29, test_v11_stage_e 8,
   test_v12_repair_9 21, test_v12_repairb_4 11, test_v12_u1fix_239 25, test_v12_u1c_fix 18, test_v12_repairc_2 21,
   test_patch1_selfgrow 12, test_patch2_selfgrow 4, test_patch2_runs 5, test_finish_7dec 23, test_finish_7dec_b 17,
   test_v12_b0b 20, test_long_l7 2, test_patch1_wf 6, test_pr10_machine_time 37, test_safety 38, test_job_imports 3,
   test_v94b 14, test_v931 19, test_v9_matrix 23, test_face2 17, test_job4b_face 4, test_patch2_owner 7,
   test_v12_floor_report 15, test_v12_org 103, test_mend_11dec 31, test_job4_face 11, test_owner_face 20, test_v93 17,
   test_v12_launch 122, test_v12_strategy 153. Red, the same on ec6203f: test_v12_afb_bowner (1), test_job2b_tick (2),
   test_v12_exec (1 of 90), test_v89 (2 of 44).
D. Red first, on ec6203f (clean detached worktree): test_duet_settled_rows.py's C2, C2b, C2-clock, C5 and C6 cases fail there
   (the C5 positive and C6 tap cases are guards and pass there; the C6 tap case fails without its notify mend); test_duet_resil_pins.py
   2 of 3 fail there. Job 14's tests/test_duet_year_float.py (duet/year), run on a copy: its upper-bound case passes now; its
   install case stays red (FOR THE DESK 2); its record case needs DUET/year_constraints.txt, which is not in this branch.
E. `python tools/plan_guard.py` - exit 0, last line `PLAN GUARD: GREEN`. `python tools/gen_docs.py` - exit 0, `wrote
   docs/CURRENT/SYSTEM.md`, no diff left. The whole suite and the rehearsal were not run (the rules forbid the whole suite here;
   the Checks workflow runs both).
