# REPORT CARDS (22 Dec 2026) - branch desk/cards-22dec, on desk/batch2b-22dec
WHAT WORKS NOW (switch `CARDS_RULE_ON`, default TRUE; FALSE = the screens as before). CHECKED = a test ran.
1. ONE RULE: `notify.asks_him` notify.py:282, list `notify.waiting` :287. Live callers: dashboard dash.py:425 and :488; WhatsApp wa.py:227; 18:00 list and mail digests.py:211; morning head digests.py:20, :120. CHECKED for every kind.
2. REASON AS DATA: `REASONS` notify.py:152, `ROW_REASONS` :192 (one kind, two matters), read by `reason` :203. A kind without one fails the test; at run time it asks (never lost). Every kind on every other desk branch of today has its line. CHECKED.
3. `own` HAS A DOER: `OWN_BY` :160, `NOBODY` :186; the test imports each doer. An own message is never pushed or mailed (`mail` :707). CHECKED that each doer exists; that it does the whole job: INFERRED from reading.
4. WEEKLY LINE: `done_by_itself` :215, called digests.py:133 (head) and :171 (weekly mail), at most five lines. CHECKED.
5. NO REPEATS: `_said_row` :249 from `send` :593 and `mail` :709 (one matter = one row across weeks); `digests._due_again` :192 from `needs_tick` :213 (new, or a deadline in 24 h; a stop again after 3 days). CHECKED.
6. OPTIONAL TAPS: `optional` :229 -> dash.py:459, :762 -> the page's Videos tab (mission_control.html:1088-1122); WhatsApp shows them under "Posted and next". Never counted. CHECKED on the drawn page.
7. GUARD: `joined` :303 from `waiting` :292; the page draws it at mission_control.html:925, WhatsApp opens it at wa.py:351. CHECKED.
8. OLD ROWS: `close_old` :1184 from `notify.tick` :1210, from manage.py:498 (not in a pause). Not closed: rows whose silence runs something, his ideas, an Undo. CHECKED.
CELLS: CARDS_RULE_ON TRUE; NEEDS_WEEK_AIM 5 (0 = off); NEEDS_SAID and CARDS_OLD_CLOSED empty, written by the code.
REPLAY (MEASURED, a test): only 108 of his 185 rows have a known kind (the brief's five kinds and his five answers); the other 77 are NOT in it. Over 45 days:
  asked him: 107 before (16.6 a week; the older dashboard rule 44) -> 3 now (0.5 a week; the most in one week 1). 18:00 lists: 45 -> 5. Lines in them: 442 (69 a week) -> 5 (0.8 a week).
  It takes all 40 changes as ones that merge by themselves. A change that may not still asks: if all 40 were such, 43 asks, 6.7 a week - over the aim. His log would tell; NOT CHECKED.
NOBODY DOES THIS - his tap stays (optional, not counted): linkpack, pin_comment, prepublic (YouTube lets no program do it); feature_b (a switch in an app); visual_idea (no code builds it: parked); old_private (stays private).
NOBODY DOES THIS - no tap: org_build_held (ORG_BUILDS_ON is FALSE: the request stays on its ticket).
NOBODY DOES THIS - still ASKS him: model_dead / model_plan with no replacement found ("please choose a model"); model_new for a newer voice or picture model (only his tap switches); api_drift "Build the move" and the AI label or paid promotion to set in Studio; org_stuck for his own instruction; a change that may not merge by itself.
BUILT ELSEWHERE, not joined: models-22dec drift.py:440 `_offer`, :1366 `decide`, reproof.py:168 `tick`; tools-22dec makers.py:63 `next_kind`, :105 `gone`, bettertools.py:270 `weekly`, pricebook.py:183 `probe`; safechange-22dec changes.py:301 `watch`, builds.py:536 `went_bad`. judgetops-22dec adds no kind. After the join look again at the "still asks" line.
PROOF version() before = after: filmjudge 6c6385c10ac3, stillsproof 08c469298573, topicgate fd6dc0647683. CHECKED.
TESTS: tests/test_asks_22dec.py, 62 passed, each point red first. The 45 older files (the six named among them), rule OFF as the older tests run: 876 passed, 0 failed, as before the work.
  The named files and test_v12_owner with the rule ON: 37 failed, 212 passed. Read one by one: they plant kinds that are `own` now, want a mail of an own kind, or pin a hold with no address off the list. That run found three real faults, mended with tests: steps only he can do (made for kids, apply for monetisation, the audit form) had left the list; "your dashboard is not updating" was shown only on that dashboard; the sweep planted a kind that no longer asks.
  With an asking card planted in their setup (a side copy), the page tests pass with the rule ON: 84 passed, 3 of the same kinds of misses. Free rehearsal (fake replies, rule ON): GREEN. gen_docs: no diff. plan_guard: the code is GREEN, but it is RED on this branch for ONE reason: this report's own file name, asked for by the task, holds a flagged word. At the join: git mv DUET/REPORT_CARDS.md DUET/REPORT_ASKS.md. The guard was not touched.
WHAT CHANGES FOR HIM: own messages send no e-mail any more - also "published", the monthly brief and the cost check; they stand on the dashboard. A Short that passed is no longer a decision: his silence posts it exactly as before.
WRONG IN THE PAPERS: the dashboard's older rule was not quite right: it hid a step only he can do when the message held no address.
SMALLER CHOICES: a stop with nothing to tap is pushed at once and stands in the alarms, not in "Needs you". A weekly digest of one kind updates its row, so last week's words go.
NOT DONE / NOT CHECKED: the whole suite (GitHub runs it at a pull request; none was opened); a real WhatsApp or phone; his real log; the join with the other branches; the sweep.
PROTECTED FILE TOUCHED: whatifs/core.py (four cells). FILES OTHERS TOUCH: notify.py, dash.py, digests.py, wa.py, plain.py, core.py, mission_control.html, tests/conftest.py, tests/test_v12_owner.py, tools/sweep.py, ENFORCEMENT_MATRIX.md, the ledger.

## Every kind: its reason, and who does it when it is `own` (made from the code; paths under whatifs/)
| kind | reason | who does it |
|---|---|---|
| ab_ready | own | packaging.py:218 rotate_tick |
| advice | only_he |  |
| advisor | own | org/strategy.py:524 next_move |
| api_audit | only_he |  |
| api_audit_wait | own | manage.py:261 audit_nudge |
| api_drift | own | drift.py:1352 fell_back; some rows: only_he |
| appetite | own | org/appetite.py:125 fire |
| audio_drop | own | manage.py:768 release |
| audit_p0 | own | org/execute.py:1074 engine_tick |
| bakeoff | own | clips.py:256 review |
| balance_empty | only_he |  |
| balance_low | only_he |  |
| below_bar | own | premise.py:13 below_bar_mail |
| breakout | own | ladder.py:406 order_followup |
| budget | his_money |  |
| budget_all | his_money |  |
| budget_guard | own | governor.py:267 extras_allowed |
| budget_pct | his_money |  |
| build_ready | own | builds.py:307 merge_pr; some rows: only_he |
| build_wait | own | builds.py:230 start_waiting; some rows: his_money |
| card_rule | own | notify.py:572 send |
| carry | own | makeup.py:363 turn |
| clip_family_new | own | steward.py:431 scout_new |
| clip_price | own | clips.py:256 review |
| cold_start | own | coldstart.py:46 mode |
| comment_reply | own | community.py:179 process_comments |
| comments_digest | own | community.py:179 process_comments |
| contract_hold | his_eye |  |
| cost_check | own | costguard.py:606 weekly_deviation_mail |
| cost_overrun | own | costguard.py:572 ladder_mail |
| creative_review | his_eye |  |
| credit_expiry | only_he |  |
| credit_line | only_he |  |
| credit_window | own | org/finance.py:378 boost |
| dash_down | stopped |  |
| decided_post | own | contract.py:1559 approve_by_silence |
| dept_line | own | org/runner.py:461 work |
| desk | own | org/desk.py:386 weigh |
| desk_late | own | org/desk.py:386 weigh |
| door_private | only_he |  |
| drift | own | drift.py:134 run |
| duty | only_he |  |
| expiry | only_he |  |
| feature_b | own | NOBODY (its tap stays, optional) |
| floor_eye | his_eye |  |
| floor_hold | his_eye |  |
| floor_kit | own | org/floor.py:326 session |
| go_back | only_he |  |
| google_cap | only_he |  |
| google_credit | only_he |  |
| google_proof | only_he |  |
| google_signin_dead | only_he |  |
| google_testing | only_he |  |
| hd_blocked | only_he |  |
| hd_late | own | hdgate.py:244 long_tick |
| headroom | own | governor.py:1166 kling4_proposal |
| idea | own | org/desk.py:386 weigh |
| input_unread | only_he |  |
| judge_void | stopped |  |
| kids_flag | only_he |  |
| ladder | own | ladder.py:252 promote |
| lapsed | own | notify.py:1005 expire_defaults |
| ledger_miss | own | publicdoor.py:139 record_adopted |
| linkpack | own | NOBODY (its tap stays, optional) |
| live | own | manage.py:768 release |
| long_rule | own | built on another branch |
| look_hold | his_eye |  |
| look_run | own | org/look.py:321 run |
| machine_time | own | machine_time.py:271 held |
| maker_line | own | maker.py:210 attach |
| mode_ack | own | preview.py:125 decide |
| model_dead | own | steward.py:106 next_candidate; some rows: stopped |
| model_new | own | steward.py:340 discover; some rows: only_he |
| model_plan | own | steward.py:106 next_candidate; some rows: stopped |
| model_preview_only | own | drift.py:649 mechanical_only |
| model_rerouted | own | drift.py:1219 rerouted |
| model_switch | own | steward.py:125 switch |
| model_upgrade | own | steward.py:554 test_candidates |
| money_stop | his_money |  |
| monthly_brief | own | manage.py:2386 monthly_brief |
| monthly_fault | only_he |  |
| occasion | own | occasions.py:102 slot_for |
| occasion_dates | own | occasions.py:61 refresh_lunar_dates |
| old_private | own | NOBODY (its tap stays, optional) |
| org_build_held | own | NOBODY (its tap stays, optional) |
| org_cap | own | org/runner.py:461 work |
| org_lever | his_money |  |
| org_stuck | own | org/memos.py:461 watchdog; some rows: only_he |
| org_watchdog | stopped |  |
| owed_money | his_money |  |
| owner_verdict | own | org/verdicts.py:142 sync |
| part_quiet | own | org/earn.py:147 month_round |
| pick_ack | own | packaging.py:180 apply_pick |
| pin_comment | own | NOBODY (its tap stays, optional) |
| pipeline_stop | stopped |  |
| platform_change | own | facts_watch.py:61 classify |
| policy | only_he |  |
| prepublic | own | NOBODY (its tap stays, optional) |
| preview_none | own | preview.py:33 run |
| push | his_money |  |
| push_on | own | push.py:336 daily |
| readback | own | touches.py:144 tap |
| recharge | only_he |  |
| region | own | community.py:234 experiment_results |
| repair_waiting | own | builds.py:230 start_waiting |
| replan | own | org/strategy.py:524 next_move |
| risk_gone | only_he |  |
| risk_lock | only_he |  |
| scheduled | own | manage.py:768 release |
| scout_deprecated | own | steward.py:106 next_candidate |
| scout_price | own | scout.py:112 weekly |
| script_preview | own | preprod.py:27 run |
| search_lost | own | drift.py:1438 probe_search_tool |
| sheets_locked | own | sheets.py:174 auto_lock |
| sheets_review | own | sheets.py:174 auto_lock |
| short_shape | own | publish.py:426 short_readback |
| short_title | own | packaging.py:356 short_titles |
| short_why | own | touches.py:425 weigh_picks |
| shorts_kept | stopped |  |
| similar_script | own | similarity.py:36 check |
| slop | own | slop.py:47 record |
| slot_skipped | own | manage.py:693 _produce_slot |
| special_held | own | shorts2.py:2868 _file_hold |
| special_ready | his_eye | some rows: own |
| special_review | his_eye |  |
| split | own | shorts2.py:156 cadence |
| strategy | own | org/strategy.py:567 decide |
| style_pick | own | sheets.py:174 auto_lock |
| text_model_back | own | drift.py:1153 roll_back |
| text_model_new | own | drift.py:1272 advance |
| text_model_price | own | drift.py:860 find_price |
| text_model_switch | own | drift.py:1135 switch_text |
| title_pick | own | packaging.py:218 rotate_tick |
| token_undated | only_he |  |
| topup | only_he |  |
| uploads_private | only_he |  |
| visual_idea | own | NOBODY (its tap stays, optional) |
| voice_budget | his_money |  |
| voice_gone | own | voice.py:328 narrate |
| voice_month | own | eleven.py:419 door |
| voice_pick | own | manage.py:415 tick |
| voice_trial | own | eleven.py:56 picked |
| wa_cap | own | wa.py:198 send_open |
| watch_blind | own | drift.py:134 run |
| week_pick | own | touches.py:373 picks |
| ypp_tier | only_he |  |
| yt_quota | own | drift.py:1531 yt_allowed |
