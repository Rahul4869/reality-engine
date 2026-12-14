JOB 23: GREEN on c8cf735 (Part 1 only; the whole suite in six shards is running on it now - see Proof)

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

## For the desk (my calls, yours to change)
- A video card settles when the video is public or gone, NOT when it is uploaded private: a made video
  waits private for his Approve, so "private" would close the very card he must answer.
- GitHub LOW drops the old pace ("wall") condition; the job's rule names only what is left vs the share.
- When even the PR read is refused, main is matched by the commit message ("(#n)", "Merge pull request #n"),
  not by the head commit (unknown without the PR read). No match keeps the card: doubt keeps it.
- An alarm or hold with no tap shows under information (always, above the 5 newest), not in "Needs you".
- A recharge card is folded into its balance row so the same money is never asked twice.
- Cards whose only taps are OK / Noted / Seen / Discuss go to information: no tap of his changes anything.

## Proof
- Targeted: test_job23_needs, test_v12_owner_face, test_dash_panel, test_mend_11dec, test_partb_to,
  test_dash1_*: 146 passed (1 deselected: the Chrome height test, KNOWN - no headless Chrome here).
- test_v12_owner and test_v12_hdgate: 222 passed.
- node --test mission_control/test_worker.mjs: 17 pass, 0 fail.
- Plan Guard: GREEN. gen_docs: no diff left.
- ruff (no config in the repo, default rules): the new files are clean except BLE001 (a blind except
  on purpose: a settle test that fails keeps the card); dash.py and builds.py add only the repo's own
  style findings (BLE001, I001, TRY004), same kinds as before.
- Whole suite in six shards on c8cf735: RUNNING (result added here when done).

## Not done yet
Part 2 (tabs), Part 3 (plain-words token test), Part 4 (phone sizes), Part 5 (tree_seen),
the full proof and DUET/DASH_HOME_RENDERED.html.
