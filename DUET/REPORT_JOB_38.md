DUET JOB 38 - STAGE 1C REPORT (20 Dec 2026, help desk 3; written by the Task that did the job)

MODEL: the job file names Sonnet; this Task ran on Opus (Claude Opus 5.5), as QUEUE_RULES' 20 Dec line says Tasks do.
START: PR #28 showed MERGED (13:57:58 UTC, merge commit 374d3bd). Branch desk/stage1c-20dec from origin/main 374d3bd.
Test packages: opencv-python-headless, soundfile and time-machine installed in this Task's own workspace on the owner's yes in the task.
Every new test is in tests/test_stage1c.py. RED = the new test run on a git-archive copy of the commit before the item (tests/test_stage1c.py
copied in); GREEN = the same file on the item's commit. All files of every commit: LF only, no new byte over 0x7F (whatifs/core.py and
whatifs/notify.py already held 10 and 2 such lines on main; no commit adds one).

ITEM 1 - SHORTS VIEWS READ AS ZERO (G1). Commit 11d3268.
- whatifs/ypp.py progress(): creatorContentType is compared lower-cased on both sides (str(x).lower() == "shorts").
- Tests: test_1_shorts_rows_in_upper_case_count_as_shorts (rows typed SHORTS), test_1_shorts_rows_in_lower_case_still_count_as_shorts.
  RED: 1 failed (SHORTS rows read 0 Shorts views and 6000 Shorts minutes counted as 100 long-form hours). GREEN: 2 passed.
- Left: live rows are still NOT CHECKED (the job says the uppercase value is INFERRED from Google's docs); either case now counts.

ITEM 2 - A WINNER BEFORE ITS NUMBERS EXIST (G2). Commit 45e66d7.
- breakout.retention_gate: Analytics not read -> (None, "waiting for Analytics ...") instead of (True, "retention not read").
- breakout.analytics_verdict (new): a Short whose PUBLIC views cleared the winner line is followed only when the retention gate passes
  (APV >= apv_min(fmt): WINNER_APV_MIN 70 for A/B, WINNER_APV_MIN_C 50 for C; engaged share >= WINNER_ENGAGED_MIN) AND its Analytics
  engagedViews (publish.yt_engaged, new: loops and replays left out) clear the same winner line (short_winner). Unread -> "wait".
- breakout.monitor: a waiting Short keeps its mark on Monitor48's new column `wait` (core.TABS, at the end; the Sheet store appends a
  missing column) and is read again on every run until ANALYTICS_WAIT_H = 72 hours after it went up; then "not followed: YouTube Analytics
  had not read it 72 hours after it went up". Its ladder row's note says "waiting for Analytics" while it waits.
- Tests: test_2_no_apv_yet_means_no_follow_up_and_a_waiting_state_then_one_order_once_analytics_reads_it,
  test_2_high_public_views_with_low_engaged_views_order_nothing, test_2_apv_under_the_bar_orders_nothing,
  test_2_analytics_still_unread_after_72_hours_ends_the_wait_with_no_follow_up.
  RED: 3 failed (the follow-up was ordered on public views with "retention not read"); the APV-under-the-bar test already passed on the old
  code (that gate existed) and is kept as a guard. GREEN: 4 passed.
- Tests moved BY DESIGN: tests/test_update_shorts.py - the offline gate now waits (was: passes with "retention not read"); the U8 monitor test
  plants Analytics for its winner SHW (APV 80, 4,000 engaged views) and reads "watched 80% on average" on its row.
- core.py: WINNER_ENGAGED_MIN's description says what unread now means (its value is unchanged).
- Left: with WINNER_APV_MIN and WINNER_ENGAGED_MIN both at 0 (the owner's switch-off of the gate) the old rule stands: views decide, no
  Analytics read - the older tests (conftest OLD_UPDATE1) run that way. shorts2.series_earned (a series' next day) still reads public v48
  only: it orders no paid follow-up, so it is outside this item's done line.

ITEM 3 - SAME SITUATION, SAME OUTCOME (G3). Commit a20f6b1.
- formats.py: OUTCOMES = (does not survive, survives, a twist, partly survives), outcome_words (his plain words), pick_outcome (least used
  among the last 8; ties in that order; never `avoid`). short_brief(..., outcome=) adds ONE line "OUTCOME (the code picked it; keep it): ...".
- shorts2.py: outcome_for(fmt, topic) - "" for any form but D; the least used outcome of the channel's last 8 made Shorts; a winner's
  follow-up (topic origin breakout) never takes its winner's outcome. run() writes it on the Short's record (Specials' new column `outcome`,
  at the end) BEFORE the first paid call; write(outcome=) puts it in the brief, and a follow-up's prompt says the winner's ending and "keeps
  the series frame (title frame, look, narrator) with a different ending". A Short resumed for its voice keeps its first outcome.
- Tests: test_3_four_form_d_briefs_in_a_row_carry_four_different_outcomes, test_3_a_follow_up_gets_a_different_outcome_from_its_winner,
  test_3_the_outcome_changes_only_its_own_line_the_hook_and_look_stay (the brief differs by that one line; the hook archetype line, the
  title frame text and the look cell are unchanged). RED: 3 failed. GREEN: 3 passed.
- Test moved BY DESIGN: tests/test_v12_release.py's Specials column pin (-11 -> -12, + outcome).
- Left: the outcome is told to the writer; no check reads the finished script for it (the film judge is not touched - filmjudge.py is closed).

ITEM 4 - IS IT REALLY A PUBLIC SHORT (G8). Commit 7dbde20.
- publish.yt_upload: for a Short, the file's width and height are read (ffprobe, _dims) BEFORE the upload; after the upload (after
  verify_upload) publish.short_readback reads contentDetails.duration (yt_duration_s, iso_seconds) and checks it is at most
  formats.PLATFORM_MAX_S (178 s) and that the file is vertical. A failure sends ONE card (kind short_shape, dedupe short_shape|<id>,
  tier now: dashboard and WhatsApp): "Short '<title>' may not show as a Short: <reason>. Nothing was deleted; it stays up as it is." No
  delete, change or upload is ever made by it. An unread length or shape is a WARN line, not a card.
- notify.py: the kind short_shape is registered (inform, group posted: it asks nothing).
- Tests: test_4_a_short_that_youtube_reads_too_long_or_a_file_not_vertical_sends_one_card (faked videos.list replies; delete/put/post
  forbidden), test_4_a_vertical_short_within_the_limit_or_an_unread_length_sends_no_card, test_4_the_upload_reads_the_files_shape_before_and_the_short_back_after.
  RED: 3 failed. GREEN: 3 passed.
- Left: the offline upload (WI_FAKE) returns before any read-back, as verify_upload does, so the call order is pinned by source text.

ITEM 5 - RULES ON UNCHANGED PAGES NEVER REACH R&D (G12a). Commit f7a0812.
- facts_watch.run: a page with no stored baseline sends its sentences (at most MAX_FRESH = 40) to the week's classification, the same road
  as a changed page; the page's hashes are stored once it is classed, so later reads send only new sentences (none when none is new).
- Test: test_5_a_pages_first_read_is_classified_once_and_its_second_read_is_not. RED: 1 failed. GREEN: 1 passed.
- Tests moved BY DESIGN: tests/test_v12_v4c_16.py (baseline() plants a page as read before; test_a_first_read_makes_no_call is now
  test_a_first_read_makes_one_call_with_the_pages_own_sentences), tests/test_af_L5.py (classed() plants the baseline), tests/test_v12_drift.py
  (the feature-watch blind test's first read is classed once).
- Left: on the first run after merge every watched page is classed in ONE call (inside R&D's cap, the week's one call); a page whose
  classification does not come back stays unseen and is read again next week, as a changed page is.

ITEM 6 - NO CARD SENDS HIM TO A CLAUDE CHAT (G12c, item 630). Commit ad75e63.
- facts_watch.py (the card sent only with FEATURE_WATCH_ON off): "Your feature watch is switched off, so nothing reads it now; switched on,
  R&D reads the page and files an action by itself."
- drift.py:130 (an outside check blind twice): "Nothing was changed; the pipeline looks again by itself on its next run."
- drift.py:1525 (the Sheet unreadable, the out-of-band alarm): "... until it answers; the pipeline reads it again by itself on its next run".
- grep tests/ first: no test pinned these texts.
- Tests: test_6_the_platform_page_card_says_what_the_pipeline_does_not_a_chat, test_6_the_drift_texts_say_what_the_pipeline_does_not_a_session.
  RED: 2 failed. GREEN: 2 passed.
- Left: neither drift text names "the repair job": tools/repair.py acts on crashed jobs, not on a blind check or a dead Sheet, so the words
  say what really happens (it looks again by itself). handoff_v12/BUILD_STATE.md still quotes the old card in its history; not changed.

GENERATED DOCS. Commit 37a4968: python tools/gen_docs.py (Monitor48 8 columns, Specials 28).
MAIN MERGED IN (the owner's ask, 20 Dec 17:00 UTC: #34, job 42, had merged): commit 9c37d67 merges origin/main 0f4cc5a, no conflict;
python tools/gen_docs.py after it changed nothing (git's merge of docs/CURRENT/SYSTEM.md already matched the code).

THE CHECKS, RUN LOCALLY (every step of .github/workflows/checks.yml's unit job)
- node --test mission_control/test_worker.mjs: 17 passed, 0 failed.
- python tools/plan_guard.py: GREEN.
- The unit suite, 6 parts (RE_SHARD i/6, WI_NO_SKIPS=1), Python 3.13 here (GitHub runs 3.11):
  on 37a4968 (before main was merged in): 6,767 passed, 4 failed, 2 skipped;
  on 9c37d67 (main with #34 merged in, the code of this pull request): 6,775 passed, 4 failed, 2 skipped.
  The 4 failures and 2 skips are this machine's, each seen the same on a git-archive copy of clean main 374d3bd or explained by the machine:
  test_v12_b0b::test_this_machine_runs_the_library_versions_production_pins and test_v91_core::test_the_v9_comparison_is_live_and_a_default_on_layer_fails_it
  (numpy 2.5.3 here; the pins say numpy below 2.1), test_job3_short_formats::test_a_made_short_of_format_b_counts_its_fifteen_scenes_fills_its_bar_and_passes_every_check_of_its_file
  and test_onepr_g::test_s1_the_name_mark_shows_at_its_moments_above_the_labels_and_nothing_else_moves (red on clean main here too: the fonts
  and ffmpeg of this machine); skipped: test_dash_panel's height check (no headless Chrome) and test_v12_b10's unpacked package (it needs a git
  checkout; the suite ran in git-archive copies). GitHub's Checks on the pull request are the run on the pinned machine.
- The free rehearsal (python -m whatifs.cli rehearsal, WI_FAKE=1 WI_SMALL=1): GREEN on 37a4968 and GREEN on 9c37d67 (the font step could not
  fetch its two fonts here; GitHub's part 1 fetches them).
- The L1 renderer trial is a measurement (continue-on-error) and was not run.

FOR THE DESK
- Seen red on clean main too (not this job's): tests/test_onepr_g.py::test_s1_the_name_mark_shows_at_its_moments_above_the_labels_and_nothing_else_moves
  (mark_band 80..135 px against a bound of 0.07 x 1920 = 134.4) when run locally; GitHub's Checks were green on main, so it is likely the
  fonts here.
- #34 (job 42) merged before this pull request; main is merged in (9c37d67). If main moves again before the merge, merge it in and run
  tools/gen_docs.py again (this job adds TABS columns, which SYSTEM.md counts).
- While the suite ran, a test reached for trends.google.com through this machine's proxy (refused, 403): the tests' network block catches
  connections to other hosts but not one through a local proxy. Not this job's; worth a look.
- No key, password, personal detail, e-mail or Sheet id in any commit. filmjudge.py, finance.py, costguard.py, proving/ and shim/ untouched.
