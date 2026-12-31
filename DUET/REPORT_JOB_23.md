JOB 23: RED on 7df709f: tests/test_dash_panel.py::test_home_stays_within_its_height_at_390_and_no_view_scrolls_sideways_at_360 - here only, because this session has no Chrome (it cannot start one: no DevToolsActivePort; the install was refused); it is the Chrome test that measures Part 4 and runs on the Checks workflow. Every other test, step and check is GREEN on 7df709f.

CREDIT at the start: USD 302 of 500 used (the last reading I was given).
CREDIT now: USD 302 of 500 used (the last reading I was given; no newer reading reached me).

Branch: duet/dash-needs-you, cut from main 955e2e5. No pull request, no workflow started.
mission_control/worker.js is NOT changed.

## Part 1 - the one "Needs you" list (DONE)

Switches (new Settings cells, safe default TRUE, notes in core.DEFAULTS):
- NEEDS_LIST_ON: Home shows the one list. FALSE gives the older Home and snapshot, unchanged.
- SETTLE_ON: the tick closes a card that was settled by any route. FALSE closes nothing.

Files:
- whatifs/plain.py (new, 140 lines): THE table. One row per kind: rank, title, "Your tap:", "It costs:",
  "If you leave it:" (placeholders {video} {default} {when} {labels} {name} {until} are filled from the row).
  words(row) gives the three lines; changes(row) says whether a tap changes something; BY_LINK names the
  kinds whose one act is a link he must open.
- whatifs/settle.py (new, 87 lines): each kind registers its "is it settled?" test; notify.tick asks
  them (step "settled", right after alarms). A settled card is closed with channel "self" and the reason.
  A test that raises leaves the card open (doubt keeps it).
- whatifs/builds.py (+53): the bug at line 368. builds.pr_settled(n) reads the PR's own state
  (pulls/{n}); merged or closed -> the card leaves. If that read is refused too, it looks for the PR in
  main's last 100 commit messages ("(#n)" or "Merge pull request #n"). sweep() falls back to it when the
  check-runs read raises (the 403 case). The older K12 test is unchanged and green.
- whatifs/dash.py (+109): asks_him(row) is the entry rule; _needs_list, _info_list, _settled_list;
  build_snapshot adds needs / info / settled; github_state() is the new GitHub word.
- whatifs/notify.py (+3): tick runs SETTLE.run.
- whatifs/core.py (+2): the two cells.
- mission_control/mission_control.html (+61): Home draws "Needs you" first (count = the list's length,
  "only what your tap changes"), each row a plain title, the three lines and its buttons on the row,
  then "For your information - no tap" (at most 5). Buttons are at least 44 px high.
- tests/test_job23_needs.py (new, 14 tests). Docs: ENFORCEMENT_MATRIX (3 rows), the ledger, SYSTEM.md.

The entry rule (all must hold): open; not settled; not STANDING or the pipeline's own (inform kinds);
it has a tap that changes something (a verb other than OK / Noted / Seen / Discuss, and the tap is not
gone) or it is a BY_LINK kind with its link. Everything else open and his goes to the information list:
alarms and holds always, the rest newest first, at most 5; older ones go under Settled marked
"for your information". Desk memos and decisions/inputs groups reach neither list.

The order: 1 stops videos now; 2 a made video to Approve; 3 money that will stop videos; 4 other
choices with a deadline; 5 choices with no deadline (a rank-4 kind with no deadline drops to 5).
Inside a rank: soonest deadline first, then oldest.

Settled by any route (each kind's test, asked by the tick):
- merge card: PR merged or closed on GitHub, or already in main when even the PR read is refused.
- answered on WhatsApp or e-mail: the card is ANSWERED already; Settled shows "you answered <label>".
- balance good again: recharge|<provider> closes when the provider reads OK.
- Sheet step: api_audit when API_AUDIT_STATUS says sent/approved; any card that names "the line CELL in
  your Sheet" once the cell holds a value.
- video cards (13 kinds): when the video is public, or gone (killed/dropped/failed).
- "newer version" cards (drift|...|role|new): when the setting holds the newer value.
- past deadline: notify already applies the default (DEFAULTED); Settled shows what ran.

The balance word: GitHub reads EMPTY when nothing is left or a build is waiting now (MACHINE_HELD_BUILDS),
LOW when what is left is under the clock's share (reserve), else OK. The once-a-month message is unchanged.

The table's kinds (84 rows), by rank:
- 1 stops videos (18): api_audit balance_empty contract_hold floor_hold google_signin_dead hd_blocked
  input_unread kids_flag look_hold model_dead money_stop org_watchdog pipeline_stop policy risk_gone
  risk_lock uploads_private yt_quota
- 2 a video to approve (6): creative_review floor_eye prepublic shorts_kept special_ready special_review
- 3 money (5): balance_low budget budget_guard recharge voice_budget
- 4 a choice with a deadline (51): advisor api_drift audit_p0 bakeoff breakout build_ready build_wait
  clip_family_new clip_price cold_start expiry feature_b google_testing ladder linkpack maker_line merge
  model_new model_plan model_preview_only model_rerouted model_switch model_upgrade occasion old_private
  org_lever owner_verdict pick pin_comment platform_change push replan scout_deprecated scout_price
  script_preview search_lost sheets sheets_review short_title split style_pick text_model_back
  text_model_new text_model_price text_model_switch title_pick token_undated voice_gone voice_trial
  watch_blind ypp_tier
- 5 a choice with no deadline (4): duty org_stuck visual_idea voice_pick

Kinds left without plain words, and why: only the 56 "inform" kinds. They are the pipeline's own notes
and never enter "Needs you"; a test fails if one of them is sent with a button that would make it ask him.
Every kind sent with buttons has a row (test_every_kind_that_can_ask_him_has_plain_words fails on a gap,
proven by cutting the table: it names merge and special_ready).

Older tests changed (own commit bbdff51, each proven):
- tests/test_v12_owner_face.py f3, f4, f5 and the "never reads nan" test pinned the old Home layout; they
  now run with NEEDS_LIST_ON FALSE (the old Home still exists behind the switch). The same promises on
  the new Home are in tests/test_job23_needs.py.
- tests/test_dash_panel.py line 179 pinned the GitHub word on the old "tag" rule; it now pins the job's
  rule (left/reserve/held), proven both ways in test_the_github_word_is_what_is_left_now.

## Part 2 - the sections (DONE)

- mission_control/mission_control.html: five named tabs - Home, Videos, Money, Growth, Settled - when the snapshot carries the one list
  (NEEDS_LIST_ON); with the switch off the older four tabs (More included) are drawn exactly as before.
  - Home: "Needs you", "For your information - no tap", then four tiles (Videos: the month's long videos and Shorts and the next one;
    Money: spent of the month's money and the balances' word; Growth: days left and the goal's three measures; Settled: how many in
    7 days and the newest two), then a "Write to the pipeline" row (one tap: it opens Settled at the box), then the status card.
  - Videos: as before plus "The plan" (moved from More). Goal and Channel moved to Growth.
  - Growth: the goal, the channel, "What was learnt" (lessons, research, the lab).
  - Settled: what was closed in the last 7 days with how (his tap and where, his silence, settled by itself), older information folded,
    Decided for you, Your inputs, the box, then Health, Controls and Runs and keys folded at its end.
  - An old link to #more opens Settled. No element is drawn twice (More is empty when the five tabs show).
- mission_control/render_check.mjs: also dumps growth and settled (the older four names stay first, as the tests pin).
- whatifs/dash.py: the snapshot always carries needs, info and settled (needs is null with the switch off). This MENDS Part 1:
  tests/test_v94b.py::test_every_field_the_page_reads_exists was RED on c8cf735 / 8e2e1a8 (the page reads S.info; the snapshot
  lacked it with two screens off). Found when Part 2's run started; fixed in 0400ed7.
- tests/test_job23_sections.py (new, 3 tests): the five tabs and Home's order; nothing reachable on the older page is lost (every fold,
  switch, tap, anchor of the older page is on the new one; cutting one part from the new page makes it red); an old #more link opens Settled.
- Older tests changed in their own commit (24ca140), each because its content moved, never loosened: the view list in
  test_dash_panel.py and test_v12_owner_face.py is six names; the health / inputs / decided / plan assertions read Settled or Videos as
  well as More (the older page) - test_v12_owner_face (4 tests), test_v12_u3fix_319 (1), test_finish_7dec_b test_14; test_finish_7dec_b
  test_13 pins the older Home's row layout and runs with NEEDS_LIST_ON off (the new rows are pinned in test_job23_needs.py).
- Docs: one ENFORCEMENT_MATRIX row, the ledger, SYSTEM.md regenerated.

## Part 3 - plain words (DONE)

- mission_control/mission_control.html: plainWords(t) and plainHTML(html). Every view's drawn text (between tags, never inside a tag
  and never inside his own typing in a textarea), every toast and the confirm sheet's title and body pass it:
  "(Settings: ...)" notes are dropped; "the cost model's credit lines" reads "your credit lines"; a code path or .py file reads
  "the pipeline's code"; a Sheet tab name (Cost_Log) reads "the pipeline's records"; a switch cell (X_ON) reads "its switch"; any other
  cell name reads "a setting"; a date in code form (2026-10-21) reads "21 Oct 2026" (a time stamp with T is left alone); "PR #412",
  "pull request 412" and "#41" read "the change" (never an &#39; entity). Repeats are folded into one.
- The snapshot, the mails and the data keep their sources exactly as before (tests pin them); only what the page draws changes.
- tests/test_job23_plain_words.py (new, 2 tests): the page's data built in fake mode with one row of EVERY kind of the table, sent
  through notify with its own sender's text (found by reading the send calls), plus the sample's held video, money and balances;
  it fails on any cell name, code date, PR number or source-line word in any view. Proven both ways: a row planted with
  MONTH_CAP_INR, 2026-10-21, PR #412 and "(Settings: ...)" is drawn as "See a setting, changed 21 Oct 2026 by the change."; the same
  page with the plain-words step taken out shows all four raw, and the test names them. Before the step the probe found "#41" on Home,
  "(Settings:", "Cost_Log" and "cost model's" on Money and "STRATEGY_ON" on Settled.
- Older tests changed in their own commit (fdb1237), each because it pinned a forbidden token the page now says plainly:
  test_v12_owner_face credit row reads "until 17 Dec 2026" (was 2026-12-17); test_finish_7dec wide lanes reads the line as before and
  its source as "your credit lines" (and still checks the data carries the Settings source).
- Docs: one ENFORCEMENT_MATRIX row, the ledger line.

## Part 5 - tree_seen (DONE)

- tools/tree_seen.py (+15): merged_after(). A green pull-request run whose head tree is this commit's tree also answers yes when the
  pull request is merged into main AS this very commit and this commit's first parent was committed before the run was created.
  Every doubt answers no: the PR lookup fails, the parent's date is missing or unreadable, the parent was committed at or after the run,
  merged as another commit, not merged, into another branch, another tree. A branch that held all of main is read as before (no extra call).
- tests/test_pr10_machine_time.py: test_t7_a_branch_behind_main_is_seen_when_merged_as_this_commit_on_a_parent_older_than_its_run (new,
  beside T7). It FAILS on the old script (checked by putting the old file back) and passes now. The older T7 tests are unchanged and green.
- Docs: one ENFORCEMENT_MATRIX row.

## Part 4 - his phone (DONE in code; the Chrome measurement runs only in CI)

- mission_control/mission_control.html:
  - every line at least 13 px (all 11 and 12 px sizes raised; small is 13 px), every title at least 15 px, every tap at least 44 px high;
  - the tab bar takes one column per SHOWN tab (five with the one list, four on the older page), a hidden tab takes no room;
  - rows, their lines and their buttons wrap and never push the page sideways (min-width 0, overflow-wrap, buttons wrap);
  - the status card (pill, Pause, health, next video) heads "Health and controls" in Settled, as in the picture; Home shows a short
    health card ONLY when health is not a green light (failed, missing, old, a run failed) or the pipeline is paused, with one tap to it;
  - DEMO (the page opened as a file) holds the picture's Home: a held video, a Short to approve, two information lines.
- whatifs/plain.py: contract_hold names its own buttons ("Fix or Rewrite uses a little of the month's money; the other answers cost
  nothing"); a made video: "Approve costs nothing; Remake makes a new one from the month's money"; a default with a time reads
  "at Mon 14 Dec, 9:07 pm: it goes out without an end screen"; a low balance says "it runs out about 20 Dec 2026; then new videos wait"
  (whatifs/dash.py passes the date when the balance has one).
- tests/test_job23_phone.py (new, 5 tests): sizes, taps, the tab bar, no sideways push, the DEMO Home in a real render. All 5 FAIL
  on the Part 3 page (1e08407) and pass now.
- tests/test_dash_panel.py (Chrome, CI only; its meaning kept): the 390 Home still at most 1700 px and no view scrolls sideways; it now
  measures, at 360 AND 390 on all five views, taps under 44 px, lines under 13 px, titles under 15 px, and that the first "Needs you"
  row ends above the tab bar.
- Older tests changed in their own commit (3ffe384), same promise: owner_face f5 (the tab bar is one column per shown tab, was
  repeat(4)); u3fix_260 (trend words are read under Growth, where Part 2 put the tiles - this was a Part 2 red the shards had not
  reached); job4_face (pins the older Home with the list's switch off, and checks the new Home's order).
  test_v12_owner_face's failed-health test is UNCHANGED: it found that moving the status card left Home silent on a failed read, and
  Home now says it.
- DUET/DASH_HOME_RENDERED.html: the new Home rendered with sample data, self-contained (title starts "RENDERED SAMPLE - not live"):
  a held video, a Short to approve, a video one step from public, a LOW balance (fal), the week's plan, a visual idea; four information
  lines; a merged change and a newer version under Settled.
- Docs: one ENFORCEMENT_MATRIX row, the ledger line.
- NOT measured here: a real browser. Installing Chromium (and a layout engine) was refused in this session, so the 360/390 pixel
  checks were not run here; they run in tests/test_dash_panel.py on the Checks workflow. The 1700 px Home height is also unmeasured:
  DEMO keeps the picture's two rows and the status card left Home to stay within it.

## For the desk (my calls, yours to change)
- A video card settles when the video is public or gone, NOT when it is uploaded private: a made video
  waits private for his Approve, so "private" would close the very card he must answer.
- GitHub LOW drops the old pace ("wall") condition; the job's rule names only what is left vs the share.
- When even the PR read is refused, main is matched by the commit message ("(#n)", "Merge pull request #n"),
  not by the head commit (unknown without the PR read). No match keeps the card: doubt keeps it.
- An alarm or hold with no tap shows under information (always, above the 5 newest), not in "Needs you".
- A recharge card is folded into its balance row so the same money is never asked twice.
- Cards whose only taps are OK / Noted / Seen / Discuss go to information: no tap of his changes anything.
- Part 4 REVERSES the Part 2 note: the status card left Home for the head of Settled, as in the picture; Home says health only when it
  is not a green light or the pipeline is paused. A stop of videos shows in the list or the information lines.
- Plain words: contract_hold's cost line names its own buttons; "Approve costs nothing"; a default reads "at <time>: <what happens>";
  a low balance with no date reads "when it runs out, new videos wait" (no date is guessed).
- A sender that forgets its default or deadline puts a row in information, never in "Needs you" (the entry rule); seen in the sample.
- The rendered sample shows "Fal runs low": the provider's name is capitalised as a title; the desk may prefer "fal".
- DEMO shows the picture's two rows; the Chrome checks were extended but could not be run here.
- Part 3: the words are changed where the page draws them, not in the senders: the senders' texts feed mails and records that other
  tests and the desk read; the page is what he reads. A cell named in a row reads "a setting" (not its meaning): a table of 300 cells'
  meanings would be a second truth that drifts.

## Proof
- Targeted: test_job23_needs, test_v12_owner_face, test_dash_panel, test_mend_11dec, test_partb_to,
  test_dash1_*: 146 passed (1 deselected: the Chrome height test, KNOWN - no headless Chrome here).
- test_v12_owner and test_v12_hdgate: 222 passed.
- node --test mission_control/test_worker.mjs: 17 pass, 0 fail.
- Plan Guard: GREEN. gen_docs: no diff left.
- ruff (no config in the repo, default rules): the new files are clean except BLE001 (a blind except
  on purpose: a settle test that fails keeps the card); dash.py and builds.py add only the repo's own
  style findings (BLE001, I001, TRY004), same kinds as before.
- Part 2 targeted: test_job23_sections, test_job23_needs, test_v94b, test_v12_u3fix_319, the changed owner_face and finish_7dec_b
  tests: 41 passed; the earlier run of the ten page-reading test files found the 8 reds named above, all mended.
- node --test mission_control/test_worker.mjs: 17 pass, 0 fail on 24ca140. Plan Guard GREEN; gen_docs no diff; enforce/docs 51 passed.
- Whole suite in six shards: the run on 8e2e1a8 was stopped (Part 2 found the v94b red first); RUNNING on 24ca140.
- Part 3: every test file that reads the page (22 files) plus test_job23_*: 385 passed, 1 deselected (the Chrome test, KNOWN).
- Part 5: test_pr10_machine_time T7 tests 4 passed; the new one fails on the old script. Enforce/docs 51 passed; Plan Guard GREEN; gen_docs no diff.

## Final proof on 7df709f (the last code commit; the commit after it changes only this report)
- Unit suite in six shards (RE_SHARD i/6, WI_NO_SKIPS=1, as checks.yml): 5904 passed, 1 failed - the Chrome test named on the first line.
  Shards: 1005+1 / 997 / 973 / 968 / 972 / 989; 2 h 21 min to 2 h 36 min each.
- node --test mission_control/test_worker.mjs: 17 pass, 0 fail.
- Plan Guard: GREEN. gen_docs: no diff left.
- L1 trial: rc 0 (winner skia, as before).
- Free rehearsal (WI_FAKE=1 WI_SMALL=1, work dir outside the repo): REHEARSAL: GREEN, ORG REHEARSAL 14 / 14 links GREEN, rc 0.
- ruff (no config in the repo, default rules): no finding that was not already there before JOB 23 in the files it changed; the new
  JOB 23 test files keep only the repo's own kinds (SIM115, PLW1510, BLE001).

## Not done
- A real-browser measurement at 360 and 390: this session has no Chrome and installing one was refused, so the pixel checks
  (taps 44, lines 13, titles 15, the first row above the tab bar, Home under 1700 px) run only in tests/test_dash_panel.py on the
  Checks workflow. Everything else of Parts 1 to 5 is done.
