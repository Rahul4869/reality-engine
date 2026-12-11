CREDIT: USD 42 of 500 used (the coordinator's last reading, 11 Dec 08:28 UTC)

# REPORT JOB 16 - THE SETTLED SWEEP

Branch duet/settled, head 8bb240d, cut from week-10dec-join b570d4f (confirmed with ls-remote). No product code changed: five
test files under tests/. Result: 26 gaps, each with a test that fails today (every failure an AssertionError with the gap's own
message, checked with --tb=line), and 9 passing tests for the kinds that work.

## His case: Merge cards that never leave

Every pull request gets a Merge card from manage.pr_ready (checks.yml ready_mail job), key build|n - also those opened from
Claude Code. Every tick builds.sweep (manage.py:352, :406) asks GitHub through builds.pr_state and should close the card once the
pull request is merged or closed. Two faults stop it:
- The tick job's token has no pull-requests permission (pipeline.yml:13-15). The read works only while the optional
  GH_MERGE_TOKEN is set and valid.
- A refusal (403) is read as {"merged": False, "state": ""} (builds.py:61): an open pull request. Nothing is logged or told.
So the card stays on the dashboard, on WhatsApp's needs list and in the morning message, day after day.

The faces themselves are sound: dashboard, WhatsApp, e-mail and the counts all read the one table Owner_Actions, and a closed
row leaves every face at once (passing tests). Every gap below is a source that never closes the row, or a reply or count that
disagrees.

## 1. Gaps (failing test; file:line that must change)

### Merge cards (tests/test_duet_settled_merge.py)
- M1 test_gap_m1_a_github_read_the_token_may_not_make_is_never_taken_for_an_open_pull_request: a 403 becomes
  {'merged': False, 'state': '', 'cross': True}; the card stays for ever and a Merge tap would say "a fork". Change builds.py:61
  (a reply >= 300 is "not read": raise, so the sweep's "GitHub not read" branch logs it) and builds.py:130-133 (tell him once).
- M2 test_gap_m2_the_tick_that_sweeps_merge_cards_holds_a_token_that_may_read_pull_requests: permissions are
  {contents: read, actions: write, issues: read}. Change .github/workflows/pipeline.yml:13-15 (add pull-requests: read).
- M3 test_gap_m3_merge_on_a_pull_request_already_closed_on_github_answers_already_closed_and_merges_nothing: merge_pr never reads
  state; fake mode answers "merged #52 (fake)". Change builds.py:67-70 and builds.tap builds.py:112-120.
- M3b test_gap_m3b_the_same_tap_in_real_mode_says_the_card_stays_open_when_no_card_is_open: with GitHub's 405 it says "the card
  stays open" though none is open. Change builds.tap builds.py:112-120.
- M4 test_gap_m4_reject_on_a_pull_request_already_merged_on_github_answers_already_merged: answers "closed #54" (close_pr
  builds.py:79-83). Change builds.tap to read pr_state first.
- M5 test_gap_m5_a_tweak_that_may_not_merge_by_itself_is_one_card_and_never_reads_ran_by_default_auto_merge: _on_default
  (builds.py:160-181; held send at :169) leaves a DEFAULTED row "ran by default: auto-merge after 24 h green" for a change NOT
  merged, beside a second open card build|n|held. Change builds.py:167-172.
- M6 test_gap_m6_a_rerun_of_the_checks_on_a_closed_pull_request_never_brings_its_card_back: send dedupes only against OPEN rows
  (notify.py:182-183); also builds.build_ready from claude-build.yml. Change manage.py:633-636 and builds.py:192-196 (read
  pr_state first).
- M7 test_gap_m7_the_offline_github_remembers_a_close_and_a_merge: the offline GitHub always says "open", so no rehearsal or
  sweep can show a card leaving by the sweep. Change builds.py:59, :73, :80 (a stand-in that remembers, like publish.FAKE_FAULTS).
- M8 test_gap_m8_a_merge_card_never_promises_a_close_it_does_not_make: after 8 days the card still says "it closes after 7 days".
  Change manage.py:636, builds.py:194, or builds.py:181.

### Old buttons and links on a settled matter (tests/test_duet_settled_stale_taps.py)
A passing test proves an old tap changes nothing and starts no card on every road; only the words are wrong.
- T1 test_gap_t1_an_old_whatsapp_button_answers_plainly_already_done_what_and_when: his phone reads "Done: A2026121108411849644002
  already ANSWERED" (an id and a status word). Change notify.py:473 and wa.py:418.
- T2 test_gap_t2_an_old_dashboard_card_answers_plainly_already_done_what_and_when: ok=True with "A2026... already ANSWERED".
  Change notify.py:473 and dash.py:502.
- T3 test_gap_t3_an_old_email_link_answers_plainly_already_done_what_and_when: "Not recorded again ... (answered)" without what or
  when. Change preview.py:154-155.
- T4 test_gap_t4_an_old_whatsapp_list_row_on_a_settled_card_says_what_was_done: wa.send_card resends the question with
  "(answered)" and "If you do nothing: waits; expires after 7 days". Change wa.py:270-276.

### Alarms (tests/test_duet_settled_alarms.py)
- A1 test_gap_a1_the_budget_alarm_leaves_when_production_may_start_again: money_stop stays on the dashboard and in the morning
  message after can_start_episode is ok again. Change manage.py:543-550 and notify.py:513-514. See FOR THE DESK.
- A2 test_gap_a2_switching_the_upload_lock_off_on_the_dashboard_closes_the_lock_alarms: after SET upload_lock off the
  uploads_private and risk_lock alarms stay. Change dash.py:546 and launch.py:64.
- A3 test_gap_a3_resume_on_the_dashboard_ends_the_policy_pause_and_closes_its_alarm: RESUME (dash.py:534-535; WhatsApp resume
  wa.py:427-428) clears only PAUSED; PAUSED_UNTIL keeps manage.paused() True (manage.py:23-27). The dashboard says resumed, the
  channel is still paused. Change dash.py:535 (as caretaker.py:38) and close the policy rows.
- A4 test_gap_a4_the_alarm_of_a_failed_default_closes_when_the_default_runs_at_the_next_tick: expire_defaults
  (notify.py:486-509) raises pipeline_stop|default|<id>; the default runs next tick and the alarm stays. Change notify.py:498-508, :514.

### Cards (tests/test_duet_settled_rows.py)
- C1 test_gap_c1_the_top_up_reminder_is_one_row_for_one_matter: one low balance is 3 open rows over 3 days (key carries the
  India date, notify.py:55, :233-235); the morning message (digests.py:100) repeats old numbers. Change manage.py:1813, :1819.
- C1b test_gap_c1b_his_i_have_recharged_tap_settles_the_top_up_reminder_on_every_face: FUNDED (dash.funded, dash.py:941-953)
  closes no topup row. Change dash.py:952.
- C2 test_gap_c2_portraits_locked_on_the_dashboard_leave_the_whatsapp_list_and_the_count: after LOCKSHEETS (dash.py:520-525) the
  sheets_review row stays; docket 0 against needs 1. Change dash.py:524-525.
- C2b test_gap_c2b_portraits_approved_by_the_email_link_leave_every_face: sheets.decide (sheets.py:201-207). Change sheets.py:206.
- C2c test_gap_c2c_the_dashboard_and_whatsapp_count_the_same_portrait_card_the_same: two characters count 2 on the docket, 1 on
  needs, morning and menu (dash.py:92, :122-128); WhatsApp "status" (wa.py:426) counts the docket. Change dash.py:122-128 or
  notify.needs.
- C3 test_gap_c3_an_expiry_he_marked_done_never_comes_back: "Done" on an expiry card has no handler (caretaker.register,
  caretaker.py:171-173, registers only policy); it comes back urgent 3 days before the old date (caretaker.py:82-96). Change
  caretaker.py:171-173 and :90-91.
- C4 test_gap_c4_the_lost_fix_request_card_closes_when_the_video_is_no_longer_held: contract_hold fix_lost|n is sent with no
  episode (manage.py:299); hold_sweep admits only contract| keys (contract.py:1563); HOLD rows have no clock (notify.py:231): it
  asks for ever. Change manage.py:299 and contract.py:1563.
- C5 test_gap_c5_a_cover_pick_the_dashboard_counts_is_counted_on_every_face: "Pick the cover" built from Packaging_Tests
  (dash.py:107-120) where no title_pick row stands (packaging.py:112). Docket 1, needs 0. Change dash.py:107-120 or packaging.py:112.
- C6 test_gap_c6_a_duty_past_its_day_is_one_card_not_two: duties.sweep (org/duties.py:105-126) adds duty_late beside the open
  duty card. Change org/duties.py:120-122.

## 2. Kind x how it is settled x what leaves and what stays
"(tested)" = a passing test proves it; "(read)" = read in the code, not tested.

| Kind (key) | Real source that settles it | What leaves / stays |
|---|---|---|
| build_ready (build\|n) | PR merged or closed (builds.sweep); his Merge/Reject on any face | Leaves every face, no reminder after (tested); one face settles all (tested); never back after re-runs or the month's turn (tested). STAYS when the token may not read (M1, M2), after a held tweak (M5); back on a checks re-run (M6) |
| build_ready held (build\|n\|held) | same PR | second item for one matter (M5) |
| contract_hold (contract\|ep) | video no longer HOLD_QC (hold_sweep) | leaves every face (tested) |
| contract_hold (fix_lost\|n) | video no longer held | STAYS for ever (C4) |
| floor_hold, look_hold | his tap | (read) only his tap closes; no sweep (same shape as C4) |
| org_stuck | memo resolved (memos.owner_sweep) | leaves every face (tested) |
| title_pick | any pick road (packaging.py:200-201) | leaves (read); extra dashboard cover cards stay (C5) |
| sheets_review | portraits locked | STAYS (C2, C2b); counts differ (C2c) |
| topup | balance above its line; his FUNDED | new row each day (C1); FUNDED closes nothing (C1b); INFORM rows auto-close after 336 h |
| expiry (caretaker) | key renewed | Done has no handler; comes back (C3) |
| duty / duty_late | his Done | two cards for one duty (C6) |
| linkpack | route LINKED | leaves (read) |
| special_ready / special_review | his Approve or silence | (read) tap or default |
| org_lever | Approve, Reject, default | (read) the only HOLD kind with a clock (notify.py:231) |
| input_unread, kids_flag, policy, risk_gone, hd_blocked, ypp_tier, breakout, shorts_kept | his tap or expiry | (read) |
| uploads_private\|ep | he publishes in Studio | (read) only his tap; no read-back of YouTube |
| uploads_private / risk_lock (lock alarms) | lock off | STAYS after a dashboard SET (A2) |
| unscheduled\|, uploads_private\|kill\|, \|pause\|, \|hold\|, \|takedown\| | their own roads | closed at manage.py:107, :139, contract.py:1597, :1821 (read) |
| silence\| | its road | contract.py:1517 (read) |
| pipeline_stop\|preflight\| | preflight passes | leaves every face (tested) |
| pipeline_stop\|default\|id | the default runs | STAYS (A4) |
| money_stop | can_start_episode ok | STAYS (A1, by PK1 design) |
| policy alarm | RESUME | dashboard RESUME leaves PAUSED_UNTIL (A3) |
| out_of_band | next good snapshot | leaves (read) |
| INFORM rows | 336 h | auto-close (read) |
| CARD rows with a default | expiry | close with the default (read) |
| api_audit (mail) | audit approved | (read) deduped by key |

Counts and badges (needs, morning, menu, docket) fall together when a row closes (tested with the Merge card); they disagree in
C2, C2c and C5.

## 3. Other small gaps met on the way
- money_stop says "Nothing else is needed", yet only his hand closes it.
- M1's 403 also sets cross=True, so a Merge tap would call the branch a fork (covered by M1's test).
- floor_hold / look_hold have no sweep like hold_sweep (not proven by a test).
- uploads_private|ep closes only on his tap; nothing reads YouTube's privacy back after he publishes in Studio.
- WhatsApp's "status" reply counts the docket (wa.py:426), not notify.needs (part of C2c, C5).

## FOR THE DESK
1. A1: notify.py:513 says money alarms are deliberately never closed by themselves (PK1). Keep that, or let a tick close
   money_stop once can_start_episode is ok again.
2. M2: the tick job needs pull-requests: read (a workflow permission), or the sweep stays dependent on GH_MERGE_TOKEN.

## 4. Test runs (each file alone, one pytest process, WI_FAKE=1)
Command: cd /home/claude/settled && WI_FAKE=1 timeout 600 python -m pytest tests/test_duet_settled_<name>.py -q -p no:cacheprovider

| File | Exit | Last line |
|---|---|---|
| faces | 0 | 6 passed in 1.12s |
| merge | 1 | 9 failed in 1.42s |
| stale_taps | 1 | 4 failed, 1 passed in 0.86s |
| alarms | 1 | 4 failed, 1 passed in 1.14s |
| rows (was cards) | 1 | 9 failed in 1.17s |

Totals: 26 failing (gaps), 9 passing (kinds that work).

## 5. Not run, and why
- Real GitHub: M1 and M2 are proven with a stubbed 403 and by reading pipeline.yml; whether GH_MERGE_TOKEN is set or expired
  was not checked (no secrets, no GitHub API).
- Real WhatsApp, e-mail, the dashboard's store and Worker: the faces are tested through the code that builds them
  (dash.build_snapshot, wa._decisions, digests.head, digests.needs_tick). No dashboard or Worker address was opened.
- The whole suite, the rehearsal and tools/sweep.py: no product code changed; job 9 runs the suite on this head.
- Kinds marked "(read)": checked by reading, not each by its own test.

## 6. Commits (duet/settled, on b570d4f)
- d9ceae8 the faces helpers and the Merge card's settling (his own case)
- 43825a9 an old button, card or e-mail link on a settled matter
- 52af94c alarms whose real source settles them but nothing reads it
- 03ef691 cards settled by a source they never read; one matter as many rows; counts that disagree
- 62378c8 a duty past its day as two cards; the settled Merge card stays settled across ticks and a month (passing)
- 8bb240d C6's line reference
- this report
