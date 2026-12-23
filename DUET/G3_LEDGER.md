# G3_LEDGER - every joined thing, looked up again in the joined code (23 Dec 2026)
Made by code from the branches' own diffs, on `desk/g3online-23dec` at a91e8c5a. One row for each function, constant, cell, table row or file a branch brought or changed.
Not in the rows: tests, papers and docs/CURRENT.
**GROUP 4 stands below group 3** (forever, tools, outside, the small numbers, group 2 finished, on `desk/g4online-23dec`). On that branch EVERY row of both groups, group 3's too,
was followed once more into the last tree by code: its line, its caller's line and that its name still stands there (1,163 rows). Nothing is gone but the three things of group 3's
finding 1; one body moved (shorts2._face to render.face). On `desk/g3online-23dec` the same paper holds group 3's own line numbers (CHECKED).

How to read a row
- **file:line**: where it stands in the joined code. Paths are under whatifs/ unless they say more.
- **live caller**: the line that calls it, on a road that begins at a job's start (cli, a workflow, or a door a job registers). "(+3)" = three more. A constant or a table row names its reader.
- **on or off**: a cell's default, or the switches the function (or its caller) reads with their defaults (a caller's switch may guard another part of it).
- **test**: a test that REALLY RAN the function - recorded while the tests ran, not guessed from names. "through x" = the test of x runs it.
- **text**: "same" = word for word as on its branch. "both sides" = other words than on its branch: joined by hand with
  the other side, or changed once more by a later step of this join.

## What the ledger found (a row that could not be filled is a finding)
1. **NOT TAKEN, on purpose**: STILLSCAP110_DONE, BOUND_55 and bound110_upgrade() of desk/models-22dec (the stills proof's limit Rs 55 to 110). The papers say Rs 100 is the owner's word
   (SAFECHANGE_BRIEF, MONEY); judgetops' bounds_up() and STILLSCAP100_DONE stand instead. DUET/REPORT_MODELS.md still says 110: history.
2. **No test names the cell PRICE_FABLE_CACHE_READ.** It is read (models.py:306, the name is built there); its two neighbours are tested.
3. **UNWATCHED_MAX is no part of the live road**: a ratchet only the tests read. 6 rows of the outside-things book have no look here; group 4 brings it to 0.
4. Every other row has a line, a live caller or reader, and a test. No function, cell or table row of any side is gone (inventory of base, theirs, ours and joined after each join: CHECKED).

## cuts (desk/cuts-22dec) (25 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| LOOK_GIVES | new | looks.py:179 | looks.py:186 _fit | data | test_s1d_look::test_the_look_cell_picks_the_style_text | same |
| _fit() | changed | looks.py:181 | looks.py:359 buyer (+1) | on | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| buyer() | changed | looks.py:349 | shorts2.py:2126 make | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| parallax_segment() | changed | render.py:254 | episode.py:504 Job.rerender_times (+2) | reads LIFE_LAYER_ON FALSE, PARTICLES_ON TRUE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| VIEW_ZOOM | new | shortab.py:370 | shortab.py:396 views | data | test_cuts_22dec::test_a_plan_counts_only_the_cuts_its_file_will_show | same |
| VIEW_SEEN | new | shortab.py:371 | shortab.py:411 cut_seen | data | through cut_seen: test_beat_22dec::test_the_rulings_own_plan_passes_every_row_a_plan_can_answer | same |
| views() | changed | shortab.py:373 | beat.py:109 _first_cut (+3) | on; its caller reads SHORT_MOTION_ON TRUE | test_beat_22dec::test_paced_keeps_the_plan_nearest_1_6_not_the_first_in_pace | same |
| as_still() | new | shortab.py:400 | shorts2.py:2255 _trial_clips (+1) | on; its caller reads SHORT_GRADE_ON FALSE | test_cuts_22dec::test_a_whole_short_is_cut_as_its_plan_says_and_never_stands_still | same |
| cut_seen() | new | shortab.py:408 | shortab.py:443 pace_report | on | test_beat_22dec::test_the_rulings_own_plan_passes_every_row_a_plan_can_answer | same |
| pace_report() | changed | shortab.py:433 | beat.py:38 numbers (+3) | on | test_beat_22dec::test_the_rulings_own_plan_passes_every_row_a_plan_can_answer | same |
| (HEAD_AT, HEAD_TOP) | new | shorts2.py:1489 | shorts2.py:1499 _aim | data | through _aim: test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _FACES | new, moved by group 2 | render.py:79 | render.py:85 face | data | through _face: test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _face() | new; its body moved to render.face by group 2 | shorts2.py:1490 | shorts2.py:1497 _aim (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _aim() | new | shorts2.py:1494 | shorts2.py:1537 _closer (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _sight_still() | changed | shorts2.py:1501 | tools/livesim_ready.py:43 install (+1) | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| CLOSER_STEPS | new | shorts2.py:1509 | shorts2.py:1527 _later_view | data | through _later_view: test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| CLOSER_MARGIN | new | shorts2.py:1510 | shorts2.py:1529 _later_view | data | through _later_view: test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _joint() | new | shorts2.py:1512 | shorts2.py:1528 _later_view | on | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _later_view() | new | shorts2.py:1522 | shorts2.py:2183 make | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _closer() | changed | shorts2.py:1532 | tools/livesim_ready.py:43 install (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _mend_words() | new | shorts2.py:1742 | shorts2.py:1788 _picture_mend (+1) | on; its caller reads SHORT_SIGHTS_ON TRUE | test_beat_22dec::test_the_eyes_own_remakes_are_counted_in_the_same_two_tries | same |
| _picture_mend() | changed | shorts2.py:1748 | shorts2.py:2142 make | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _stills_mend() | changed | shorts2.py:2042 | shorts2.py:2153 make | reads SHORT_SIGHTS_ON TRUE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| make() | changed | shorts2.py:2099 | shorts2.py:3130 _file_mend (+2) | reads SHORT_GRADE_ON FALSE, SHORT_PICTURE_MEND_ON TRUE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | both sides |
| _trial_clips() | changed | shorts2.py:2243 | shorts2.py:2176 make | on; its caller reads SHORT_GRADE_ON FALSE | test_cuts_22dec::test_a_whole_short_is_cut_as_its_plan_says_and_never_stands_still | same |

## step a: the life's stand-ins (3 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| fits() | new | tools/livesim_film.py:61 | tools/livesim_film.py:84 install | on | test_livesim::test_every_stand_in_takes_what_its_real_function_takes | same |
| install() | changed | tools/livesim_film.py:69 | tools/livesim.py:150 child | on | test_livesim::test_every_stand_in_takes_what_its_real_function_takes | same |
| install() | changed | tools/livesim_ready.py:18 | tools/livesim_film.py:105 install | on | test_livesim::test_every_stand_in_takes_what_its_real_function_takes | same |

## step a: a few views decide nothing (31 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| mission_control/mission_control.html (2 lines) | file | mission_control/mission_control.html:942 | his dashboard page | as its own switches | test_tiny_numbers::test_the_page_colours_the_new_words | same |
| _strategy_of() | changed | tools/sweep.py:680 | tools/sweep.py:676 strategy_of | reads ARM_STAND_IN_ON FALSE, PLAYBOOK_ON TRUE | through strategy_of: test_v12_strategy::test_the_ceos_month_holds_when_a_rehearsal_pair_forces_a_short_format | same |
| cold_start() | changed | coldstart.py:17 | premise.py:205 _cold_fresh (+3) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| cold_why() | changed | coldstart.py:33 | coldstart.py:112 cold_tell | on | test_tiny_numbers::test_with_the_running_form_the_opening_reading_changes_the_topic_and_says_so | same |
| mode() | changed | coldstart.py:50 | org/shortseat.py:127 _wps (+3) | on | test_beat_22dec::test_the_hook_cells_carry_the_new_number_and_the_writer_is_told_ten_words | same |
| works() | new | coldstart.py:57 | coldstart.py:88 cold_text (+1) | on | test_tiny_numbers::test_with_the_running_form_the_opening_reading_changes_the_topic_and_says_so | same |
| _opening_words() | changed | coldstart.py:64 | coldstart.py:87 cold_text (+1) | on | test_tiny_numbers::test_with_the_running_form_the_opening_reading_changes_the_topic_and_says_so | same |
| cold_text() | changed | coldstart.py:83 | coldstart.py:118 cold_tell | on | test_tiny_numbers::test_with_the_running_form_the_opening_reading_changes_the_topic_and_says_so | same |
| cold_text_of() | new | coldstart.py:99 | coldstart.py:97 cold_text | on | test_tiny_numbers::test_with_the_running_form_the_opening_reading_changes_the_topic_and_says_so | same |
| cell JUDGED_ON | new | core.py:1045 | dash.py:1173 _verdict (+5) | default "TRUE" | test_tiny_numbers::test_a_film_public_before_the_first_resume_is_old_whatever_it_counts | same |
| cell JUDGE_FROM | new | core.py:1046 | lifetime.py:101 judged (+3) | default "" | test_tiny_numbers::test_a_film_public_before_the_first_resume_is_old_whatever_it_counts | same |
| _verdict() | changed | dash.py:1168 | dash.py:1263 _videos | reads JUDGED_ON TRUE | test_tiny_numbers::test_six_views_beside_four_and_one_is_not_strong | both sides |
| _videos() | changed | dash.py:1250 | dash.py:633 _plain_plan (+1) | on; its caller reads MEASURES_ON TRUE | test_pr10_machine_time::test_t11_the_money_tab_carries_the_machine_line | both sides |
| known() | new | ladder.py:212 | ladder.py:225 _open (+1) | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| judged() | new | ladder.py:216 | org/learning.py:580 _read_pairs (+5) | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| _open() | new | ladder.py:221 | ladder.py:229 candidates (+1) | on | test_tiny_numbers::test_the_old_cave_short_is_not_the_next_long_video_and_one_is_still_made | both sides |
| candidates() | changed | ladder.py:227 | tools/rehearsal.py:422 run (+3) | on | test_tiny_numbers::test_the_old_cave_short_is_not_the_next_long_video_and_one_is_still_made | same |
| gate() | changed | ladder.py:304 | tools/rehearsal.py:303 run (+3) | on | test_v94a::test_preprod_run_saves_an_approved_draft_without_email_and_production_takes_it | same |
| judged() | new | lifetime.py:95 | coldstart.py:27 cold_start (+5) | reads JUDGED_ON TRUE | test_tiny_numbers::test_the_line_is_the_outside_one_and_never_our_own_average | both sides |
| COUNTS | new | lifetime.py:106 | ladder.py:219 judged (+3) | data | through judged: test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| share_ok() | new | lifetime.py:138 | coldstart.py:40 cold_why | reads JUDGED_ON TRUE | test_tiny_numbers::test_the_line_is_the_outside_one_and_never_our_own_average | same |
| keep_from() | new | lifetime.py:142 | manage.py:658 tick | on; its caller reads CASEFILES_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | both sides |
| tick() | changed | manage.py:420 | tools/rehearsal.py:682 run (+2) | reads CASEFILES_ON FALSE, FIRST_COMMENT_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | both sides |
| learn() | changed | manage.py:1031 | tools/rehearsal.py:701 run (+1) | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | both sides |
| _read_pairs() | changed | org/learning.py:573 | org/learning.py:636 <module> | on | test_tiny_numbers::test_no_reader_of_the_ladder_leans_on_untested_shorts | same |
| _read_stake() | changed | org/learning.py:680 | org/learning.py:696 READINGS | on | test_tiny_numbers::test_no_reader_of_the_ladder_leans_on_untested_shorts | same |
| family_growth() | changed | org/learning.py:704 | org/learning.py:730 family_lean | on; its caller reads PREMISE_FAMILY_LEAN_ON TRUE | test_m6_picture_stop::test_the_held_short_is_a_lost_place_and_not_made_again | same |
| results() | changed | org/learning.py:1599 | org/learning.py:1657 results_refresh | on | test_tiny_numbers::test_one_view_is_no_best_and_five_of_fourteen_no_worst | both sides |
| short_items() | changed | org/strategy.py:75 | org/risk.py:124 pace_slip (+2) | on | test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| short_arm_items() | changed | org/strategy.py:88 | org/strategy.py:201 _short_arms_target (+1) | on | test_safechange_watch::test_the_daily_job_really_asks_it | same |
| own_results() | changed | seedbook.py:148 | seedbook.py:173 priors | on; its caller reads SEED_ON TRUE | test_tiny_numbers::test_no_reader_of_the_ladder_leans_on_untested_shorts | same |

## models (desk/models-22dec) (117 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| .github/workflows/calibrate.yml (7 lines) | file | .github/workflows/calibrate.yml:4 | GitHub runs it | as its own switches | test_job45_stills_gate::test_the_workflow_runs_the_stills_proof_only_in_its_own_mode_and_never_the_door | same |
| PROTECTED | changed | tools/repair.py:12 | builds.py:469 _guarded (+1) | data | test_reproof::test_the_automatic_repair_never_merges_a_change_to_what_starts_a_paid_proof | both sides |
| REFUSED_WHAT: special.yml | new | builds.py:40 | builds.py:49 _refused | data | test_c2_long_stop::test_a_short_still_starts | same |
| REFUSED_WHAT: claude-build.yml | new | builds.py:40 | builds.py:49 _refused | data | test_af_L7a::test_h1_the_secrets_live_only_in_a_fresh_job_that_checks_out_main | same |
| REFUSED_WHAT: fix.yml | new | builds.py:41 | builds.py:49 _refused | data | test_long_l6::test_the_long_videos_font_step_retries_and_its_fonts_are_cached | both sides |
| REFUSED_WHAT: sheets.yml | new | builds.py:41 | builds.py:49 _refused | data | test_review1_b::test_b10_the_sheets_job_carries_the_google_key_its_pictures_are_drawn_with | both sides |
| REFUSED_WHAT: preview.yml | new | builds.py:41 | builds.py:49 _refused | data | test_duet_settled_rows::test_gap_c2b_portraits_approved_by_the_email_link_leave_every_face | both sides |
| REFUSED_WHAT: checks.yml | new | builds.py:41 | builds.py:49 _refused | data | test_long_l6::test_the_long_videos_font_step_retries_and_its_fonts_are_cached | both sides |
| REFUSED_WHAT: calibrate.yml | new | builds.py:41 | builds.py:49 _refused | data | test_job45_stills_gate::test_the_workflow_runs_the_stills_proof_only_in_its_own_mode_and_never_the_door | both sides |
| REFUSED_WHAT | changed | builds.py:40 | builds.py:49 _refused | data | through _refused: test_partb_to::test_to2_a_start_github_refuses_is_one_alarm_that_leaves_when_github_accepts | both sides |
| cell FABLE_PRICE_DONE | new | core.py:1061 | manage.py:1779 fable_price | default "" | through fable_price: test_models_22dec::test_fables_price_is_the_makers_own | same |
| cell GEM_TIER_ALIASES | changed | core.py:1348 | drift.py:301 tier_alias | default "" | test_pr11_growth::test_g3b_at_the_defaults_the_scout_and_the_model_roles_are_byte_for_byte_the_old_ones | same |
| cell PRICE_FABLE_IN | changed | core.py:1400 | manage.py:1771 FABLE_PRICES | default "8" | test_models_22dec::test_fables_price_is_the_makers_own | same |
| cell PRICE_FABLE_OUT | changed | core.py:1400 | models.py:307 _family_prices (the cell's name is built from the family there), models.py:310 prices | default "40" | test_models_22dec::test_fables_price_is_the_makers_own | same |
| cell PRICE_FABLE_CACHE_READ | changed | core.py:1407 | models.py:307 _family_prices (name built there), models.py:310 prices | default "0.025" | no test names this cell; test_models_22dec::test_fables_price_is_the_makers_own reads its two neighbours | same |
| cell STILLS_PROOF_MOST_INR | changed | core.py:1561 | manage.py:1577 stillscap_upgrade (+5) | default "100" | test_job45_stills_gate::test_the_proof_set_is_the_desks | both sides |
| cell PROOF_SELF_ON | new | core.py:1875 | reproof.py:22 on | default "TRUE" | test_reproof::test_switched_off_the_pipeline_starts_no_proof | same |
| cell PROOF_AFTER_SHORTS | new | core.py:1876 | reproof.py:167 may_upgrade | default "5" | through may_upgrade: tests/test_reproof.py | same |
| cell TEXT_MAX_PRICE_RATIO | changed | core.py:1877 | drift.py:435 dearer | default "1.0" | test_v12_drift::test_drift_cells_exist_with_safe_defaults | same |
| cell TEXT_CANARY_CAP_INR | changed | core.py:1878 | drift.py:908 _price_card (+4) | default "150" | test_models_22dec::test_a_test_that_fits_its_cap_is_made_whole_as_before | same |
| DEFAULTS['STILLSCAP110_DONE'] | new | NOT TAKEN, on purpose | stands instead: STILLSCAP100_DONE core.py:1873, read by stillsproof.py:255 bounds_up | the papers: Rs 100, not 110 | test_judgetops_22dec / test_reproof (bounds_up) | FINDING 1 |
| discover() | changed | drift.py:367 | models.py:29 discover_models (+1) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | both sides |
| NEW_LINE | changed | drift.py:399 | drift.py:429 _first_seen (+1) | data | test_names_22dec::test_a_newer_picture_or_voice_with_its_kind_in_the_name_and_no_known_tier_is_seen_too | same |
| _new_line() | changed | drift.py:401 | drift.py:388 discover | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | both sides |
| TIER_ORDER | new | drift.py:414 | drift.py:461 _offer | data | through _offer: test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| NOT_TEXT | new | drift.py:415 | drift.py:466 _offer | data | through _offer: test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| price_roles() | new | drift.py:417 | drift.py:474 _offer | on | test_models_22dec::test_the_role_follows_the_price_beside_the_models_in_use | same |
| _first_seen() | new | drift.py:427 | drift.py:448 candidates | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _day_of() | new | drift.py:431 | drift.py:448 candidates | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| dearer() | new | drift.py:433 | drift.py:907 _price_card (+2) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| candidates() | new | drift.py:437 | drift.py:475 _offer | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _offer() | new | drift.py:457 | reproof.py:250 _others (+1) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | both sides |
| hold() | changed | drift.py:551 | models.py:62 discover_models (+3) | on; its caller reads DRIFT_ON TRUE | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _fell() | changed | drift.py:574 | drift.py:1488 roll_back (+1) | on | test_models_22dec::test_a_model_the_role_has_left_never_comes_back_as_newer | same |
| propose() | changed | drift.py:585 | models.py:69 discover_models | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _price_card() | changed | drift.py:901 | drift.py:1094 find_price | on | test_models_22dec::test_the_price_message_says_the_rule_and_offers_no_button_nobody_reads | same |
| PRICE_PAGES | new | drift.py:937 | drift.py:945 _page (+1) | data | through _page: test_v12_drift::test_a_preview_is_never_switched_to_without_his_word | same |
| _PAGES | new | drift.py:938 | drift.py:947 _page | data | through _page: test_v12_drift::test_a_preview_is_never_switched_to_without_his_word | same |
| _page() | new | drift.py:940 | drift.py:468 _offer (+2) | on | test_v12_drift::test_a_preview_is_never_switched_to_without_his_word | same |
| _dated() | new | drift.py:949 | drift.py:988 _google_price | on | test_models_22dec::test_the_makers_own_page_prices_a_model_for_free | same |
| _google_price() | new | drift.py:983 | drift.py:1009 page_price | on | test_models_22dec::test_the_makers_own_page_prices_a_model_for_free | both sides |
| _claude_price() | new | drift.py:996 | drift.py:1009 page_price | on | test_models_22dec::test_claudes_own_page_prices_a_model_with_its_cache_shares | same |
| page_price() | new | drift.py:1006 | drift.py:1014 free_price | on | test_models_22dec::test_the_makers_own_page_prices_a_model_for_free | same |
| free_price() | new | drift.py:1011 | reproof.py:201 _topic (+5) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | both sides |
| find_price() | changed | drift.py:1069 | drift.py:1620 advance | on; its caller reads DRIFT_ON TRUE | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| canary_verdict() | changed | drift.py:1220 | drift.py:1629 advance (+5) | on | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| _bar() | new | drift.py:1235 | drift.py:1243 better (+1) | on | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| better() | new | drift.py:1240 | drift.py:1452 _too_dear (+1) | on | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| _tests_of() | new | drift.py:1246 | drift.py:1629 advance (+1) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _line_role() | new | drift.py:1273 | drift.py:1288 extra_month_inr | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| extra_month_inr() | new | drift.py:1280 | changes.py:123 text_inr (+2) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| plan_holds() | new | drift.py:1297 | drift.py:1453 _too_dear (+1) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _call_inr() | new | drift.py:1304 | drift.py:1344 _short_test (+1) | on | test_models_22dec::test_the_newer_opus_and_sonnet_are_offered_and_priced_by_the_next_weekly_look | same |
| canary_tasks() | new | drift.py:1312 | drift.py:1405 canary (+1) | on; its caller reads TEXT_CANARY_ON TRUE | test_models_22dec::test_the_newer_opus_and_sonnet_are_offered_and_priced_by_the_next_weekly_look | same |
| _purse() | new | drift.py:1323 | drift.py:1337 _short_test | on | test_models_22dec::test_a_test_too_dear_for_its_cap_is_made_on_the_two_shortest_tasks_and_every_look_must_be_won | same |
| _short_test() | new | drift.py:1333 | drift.py:1405 canary | on | test_models_22dec::test_a_test_too_dear_for_its_cap_is_made_on_the_two_shortest_tasks_and_every_look_must_be_won | same |
| canary_allowed() | changed | drift.py:1372 | drift.py:1402 canary (+1) | reads TEXT_CANARY_ON TRUE | test_models_22dec::test_the_newer_opus_and_sonnet_are_offered_and_priced_by_the_next_weekly_look | same |
| canary() | changed | drift.py:1394 | drift.py:1630 advance | on; its caller reads DRIFT_ON TRUE | test_models_22dec::test_a_test_too_dear_for_its_cap_is_made_on_the_two_shortest_tasks_and_every_look_must_be_won | same |
| decide() | changed | drift.py:1438 | drift.py:1631 advance | on; its caller reads DRIFT_ON TRUE | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| _too_dear() | new | drift.py:1448 | drift.py:1441 decide | on | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| switch_text() | changed | drift.py:1456 | reproof.py:240 _gone (+6) | on | test_models_22dec::test_a_model_the_role_has_left_never_comes_back_as_newer | both sides |
| roll_back() | changed | drift.py:1477 | changes.py:287 take_back (+3) | on; its caller reads DRIFT_ON TRUE | test_reproof::test_his_go_back_brings_the_older_model_and_its_own_proof_back | both sides |
| advance() | changed | drift.py:1600 | drift.py:152 run | reads DRIFT_ON TRUE | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | both sides |
| LOOK_AT | new | filmjudge.py:60 | filmjudge.py:392 _look_inr | data | through _look_inr: test_beat_22dec::test_the_first_looks_are_a_line_of_the_one_cost_model_and_the_money_door_counts_them | same |
| _look_inr() | changed | filmjudge.py:388 | costguard.py:397 lines (+4) | on | test_beat_22dec::test_the_first_looks_are_a_line_of_the_one_cost_model_and_the_money_door_counts_them | same |
| write_row() | changed | filmjudge.py:735 | filmjudge.py:996 _paid_run (+1) | on | test_judgetops_22dec::test_the_proof_leaves_a_gone_pair_out_says_so_and_still_passes | same |
| _tell() | changed | filmjudge.py:809 | filmjudge.py:1000 _tell_ret | on | test_judgetops_22dec::test_the_proof_leaves_a_gone_pair_out_says_so_and_still_passes | same |
| tick() | changed | manage.py:420 | tools/rehearsal.py:682 run (+2) | reads CASEFILES_ON FALSE, FIRST_COMMENT_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | both sides |
| learn() | changed | manage.py:1031 | tools/rehearsal.py:701 run (+1) | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | both sides |
| FABLE_PRICES | new | manage.py:1771 | manage.py:1777 fable_price | data | through fable_price: test_models_22dec::test_fables_price_is_the_makers_own | same |
| fable_price() | new | manage.py:1773 | manage.py:1111 learn (+1) | on; its caller reads META_ON TRUE | test_models_22dec::test_fables_price_is_the_makers_own | same |
| setup() | changed | manage.py:2557 | tools/demo.py:31 own_sheet (+4) | reads META_ON TRUE, PREMISE_BENCH_ON TRUE | test_v12_owner::test_every_row_of_the_table | both sides |
| discover_models() | changed | models.py:18 | cli.py:307 main (+6) | on | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
| PROVING | new | models.py:83 | reproof.py:50 _as (+4) | data | test_reproof::test_his_own_start_runs_in_a_pause_as_ever | same |
| proving() | new | models.py:85 | filmjudge.py:813 _tell (+5) | on | test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | same |
| model() | changed | models.py:86 | anim.py:134 gemini_image (+25) | on | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | both sides |
| _suspect() | new | models.py:696 | models.py:760 _gemini | on | test_reproof::test_a_look_that_meets_not_found_sets_the_replacement_going | same |
| _gemini() | changed | models.py:732 | drift.py:641 _answers (+9) | on | test_job51_high_detail::test_a_video_call_asks_high_resolution_on_the_high_road_and_low_on_the_low_road | both sides |
| CAND | new | reproof.py:13 | topicgate.py:211 rows_of (+2) | data | through rows_of: test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
| WF | new | reproof.py:14 | reproof.py:265 _start | data | through _start: test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| LOST_H | new | reproof.py:15 | reproof.py:103 asked | data | through asked: test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| ASK_AGAIN_H | new | reproof.py:16 | reproof.py:230 _gone (+1) | data | through _gone: test_reproof::test_a_judge_its_maker_retires_is_replaced_and_its_proof_started_once | same |
| JUST_SENT_MIN | new | reproof.py:17 | reproof.py:261 _start | data | through _start: test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| TRIES | new | reproof.py:18 | reproof.py:234 _gone | data | through _gone: test_reproof::test_a_judge_its_maker_retires_is_replaced_and_its_proof_started_once | same |
| AGAIN_DAYS | new | reproof.py:19 | reproof.py:241 _gone (+1) | data | through _gone: test_reproof::test_a_judge_its_maker_retires_is_replaced_and_its_proof_started_once | same |
| on() | new | reproof.py:22 | drift.py:582 _fell (+2) | reads DRIFT_ON TRUE, PROOF_SELF_ON TRUE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| begin() | new | reproof.py:26 | filmjudge.py:1264 <module> (+2) | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | both sides |
| _as() | new | reproof.py:47 | reproof.py:102 asked (+1) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| _rows_for() | new | reproof.py:56 | reproof.py:102 asked (+1) | on | test_models_22dec::test_a_model_the_role_has_left_never_comes_back_as_newer | same |
| _version() | new | reproof.py:63 | reproof.py:102 asked (+1) | on | test_models_22dec::test_a_model_the_role_has_left_never_comes_back_as_newer | same |
| _good() | new | reproof.py:68 | reproof.py:106 asked (+1) | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| _topic_ok() | new | reproof.py:74 | reproof.py:106 asked | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | both sides |
| _starts() | new | reproof.py:83 | reproof.py:231 _gone (+4) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| _open_start() | new | reproof.py:95 | reproof.py:101 asked (+1) | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| asked() | new | reproof.py:98 | reproof.py:227 _gone (+1) | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| carry() | new | reproof.py:111 | drift.py:1488 roll_back (+2) | on | test_models_22dec::test_a_model_the_role_has_left_never_comes_back_as_newer | same |
| fits() | new | reproof.py:127 | reproof.py:231 _gone (+1) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | both sides |
| bound() | new | reproof.py:144 | reproof.py:279 _card (+3) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| money_says() | new | reproof.py:150 | reproof.py:259 _start (+1) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| may_upgrade() | new | reproof.py:159 | drift.py:558 hold (+1) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| tick() | new | reproof.py:173 | manage.py:594 tick | on; its caller reads CASEFILES_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | both sides |
| _newer() | new | reproof.py:205 | reproof.py:186 tick | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | both sides |
| _gone() | new | reproof.py:224 | reproof.py:186 tick | on | test_reproof::test_a_judge_its_maker_retires_is_replaced_and_its_proof_started_once | same |
| _others() | new | reproof.py:245 | reproof.py:235 _gone | on | test_reproof::test_a_failed_proof_tries_the_next_candidate_once_and_then_he_gets_one_card | same |
| _start() | new | reproof.py:255 | reproof.py:242 _gone (+2) | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| _card() | new | reproof.py:273 | reproof.py:234 _gone | on | test_reproof::test_a_failed_proof_tries_the_next_candidate_once_and_then_he_gets_one_card | same |
| write_row() | changed | stillsproof.py:205 | stillsproof.py:356 _paid (+1) | on | test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | same |
| _stop() | changed | stillsproof.py:216 | stillsproof.py:336 _paid (+1) | on | test_job45_stills_gate::test_the_run_refuses_to_start_with_fewer_than_three_negatives_and_on_a_short_room | same |
| _tell() | changed | stillsproof.py:220 | stillsproof.py:280 calibrate | on | test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | same |
| (BOUND_OLD, BOUND_55) | new | BOUND_OLD stillsproof.py:235; BOUND_55 NOT TAKEN | stillsproof.py:240 bound_upgrade | data | through bounds_up | FINDING 1 |
| _bound_move() | new | stillsproof.py:243 | stillsproof.py:240 bound_upgrade (+1) | on | test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | both sides |
| bound_upgrade() | changed | stillsproof.py:237 | stillsproof.py:256 bounds_up | on | test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | both sides |
| bound110_upgrade() | new | NOT TAKEN, on purpose | stands instead: bounds_up() stillsproof.py:252, called at manage.py:1038 (daily), :2530 (setup), stillsproof.py:275 (the run), reproof.tick | on | through bounds_up | FINDING 1 |
| stand_ins() | new | stillsproof.py:259 | reproof.py:136 fits (+1) | on | test_job45_stills_gate::test_the_run_refuses_to_start_with_fewer_than_three_negatives_and_on_a_short_room | same |
| calibrate() | changed | stillsproof.py:265 | stillsproof.py:369 row | on | test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | both sides |
| _write() | changed | topicgate.py:394 | topicgate.py:462 calibrate | on | test_reproof::test_the_topic_gate_of_a_candidate_is_kept_apart_and_counts_where_the_gate_is_in_force | both sides |
| _tell() | changed | topicgate.py:402 | topicgate.py:462 calibrate | on | test_reproof::test_the_topic_gate_of_a_candidate_is_kept_apart_and_counts_where_the_gate_is_in_force | both sides |

## step a, mended: films of before his Resume (3 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| run() | changed | tools/rehearsal.py:198 | tools/sweep.py:509 one (+1) | reads ATMOSPHERE_ON TRUE, DUTIES_ON TRUE | test_v12_owner::test_the_ladder_skip_lets_the_morning_message_pass | same |
| climb() | changed | tools/sweep.py:36 | tools/sweep.py:553 one | on; its caller reads HD_GATE_ON FALSE | test_v12_desk9_11::test_his_refusal_reaches_the_retell_of_a_whole_production | same |
| _open() | changed | ladder.py:221 | ladder.py:229 candidates (+1) | on | test_tiny_numbers::test_the_old_cave_short_is_not_the_next_long_video_and_one_is_still_made | same |

## judgetops (desk/judgetops-22dec) (75 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| .github/workflows/calibrate.yml (3 lines) | file | .github/workflows/calibrate.yml:14 | GitHub runs it | as its own switches | test_job45_stills_gate::test_the_workflow_runs_the_stills_proof_only_in_its_own_mode_and_never_the_door | same |
| PROTECTED | changed | tools/repair.py:12 | builds.py:469 _guarded (+1) | data | test_reproof::test_the_automatic_repair_never_merges_a_change_to_what_starts_a_paid_proof | both sides |
| cell STILLS_PROOF_MOST_INR | changed | core.py:1561 | manage.py:1577 stillscap_upgrade (+5) | default "100" | test_job45_stills_gate::test_the_proof_set_is_the_desks | same |
| cell JUDGE_TOPS_ON | new | core.py:1873 | judgetops.py:14 on | default "TRUE" | test_judgetops_22dec::test_the_cell_switches_it_off | same |
| cell JUDGE_TOPS_STATE | new | core.py:1874 | judgetops.py:24 _state (+1) | default "{}" | test_judgetops_22dec::test_a_read_that_failed_changes_nothing | same |
| cell STILLSCAP100_DONE | new | core.py:1894 | stillsproof.py:256 bounds_up | default "" | test_stillsbound_22dec::test_the_bound_is_100_and_nothing_else_was_raised | same |
| lines() | changed | costguard.py:349 | tools/gen_docs.py:377 _render (+28) | reads CAMERA_PATH_ON TRUE, DRAWN_EST_BY_ARM_ON TRUE | test_beat_22dec::test_the_first_caption_is_on_the_first_frame_and_no_other_caption_moves | both sides |
| whatifs/data/judge_spares.json (12 lines) | file | whatifs/data/judge_spares.json:1 | judgetops.py:18 spares | as its own switches | tests/test_judgetops_22dec.py (reads the file itself) | same |
| AV_KNOWN | new | drift.py:203 | drift.py:323 gemini_roles | data | through gemini_roles: test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| gemini_roles() | changed | drift.py:306 | drift.py:380 discover | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| discover() | changed | drift.py:367 | models.py:29 discover_models (+1) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _new_line() | changed | drift.py:401 | drift.py:388 discover | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _offer() | changed | drift.py:457 | reproof.py:250 _others (+1) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| AV_KINDS | new | drift.py:480 | drift.py:489 _offer_av | data | through _offer_av: test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _offer_av() | new | drift.py:482 | drift.py:394 discover | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| PROOFS | changed | drift.py:529 | changes.py:261 can_go_back (+12) | data | test_topicgate_advice_22dec::test_it_is_one_of_the_proofs_and_holds_no_model_by_itself | same |
| proofs_on() | changed | drift.py:532 | models.py:61 discover_models (+8) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _proof_inr() | changed | drift.py:547 | reproof.py:147 bound (+2) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| mechanical_only() | changed | drift.py:771 | drift.py:592 propose | on | test_names_22dec::test_a_picture_model_of_an_unknown_family_gets_one_card_and_no_text_test | same |
| _av_price() | new | drift.py:800 | drift.py:795 mechanical_only | on | test_names_22dec::test_a_picture_model_of_an_unknown_family_gets_one_card_and_no_text_test | same |
| answer_new() | changed | drift.py:804 | steward.py:585 _answer | on | test_names_22dec::test_a_picture_model_of_an_unknown_family_gets_one_card_and_no_text_test | both sides |
| _google_cells() | new | drift.py:960 | drift.py:984 _google_price (+1) | on | test_models_22dec::test_the_makers_own_page_prices_a_model_for_free | same |
| kind_of() | new | drift.py:972 | drift.py:984 _google_price (+2) | on | test_models_22dec::test_the_makers_own_page_prices_a_model_for_free | same |
| _google_price() | changed | drift.py:983 | drift.py:1009 page_price | on | test_models_22dec::test_the_makers_own_page_prices_a_model_for_free | same |
| free_price() | changed | drift.py:1011 | reproof.py:201 _topic (+5) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| calibrate() | changed | filmjudge.py:831 | filmjudge.py:1138 _cli | on | test_judgetops_22dec::test_the_proof_leaves_a_gone_pair_out_says_so_and_still_passes | same |
| _paid_run() | changed | filmjudge.py:862 | filmjudge.py:857 calibrate | on | test_judgetops_22dec::test_the_proof_leaves_a_gone_pair_out_says_so_and_still_passes | same |
| film_verdict() | changed | filmjudge.py:1150 | publicdoor.py:543 _judge | on | test_job45_stills_gate::test_a_short_whose_stills_answer_failed_cannot_pass_and_buys_no_look | same |
| open_films() | changed | judgejob.py:25 | judgejob.py:59 start (+1) | on | test_judgetops_22dec::test_with_fewer_than_five_left_no_short_is_started_and_he_gets_one_card | same |
| SPARES_PATH | new | judgetops.py:8 | judgetops.py:19 spares | data | test_judgetops_22dec::test_the_spares_are_of_other_channels_and_never_move_the_judges_version | same |
| LOOK_DAYS | new | judgetops.py:10 | judgetops.py:69 weekly | data | through weekly: test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| AGAIN_H | new | judgetops.py:11 | judgetops.py:69 weekly | data | through weekly: test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| on() | new | judgetops.py:14 | judgetops.py:108 for_proof (+4) | reads JUDGE_TOPS_ON TRUE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| spares() | new | judgetops.py:17 | judgetops.py:78 _tell (+2) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _state() | new | judgetops.py:23 | judgetops.py:31 gone (+2) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| gone() | new | judgetops.py:29 | judgetops.py:109 for_proof (+2) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _watched() | new | judgetops.py:34 | judgetops.py:57 look | on | test_job45_stills_gate::test_film_verdict_stops_the_pair_looks_and_a_void_one_is_still_a_try | same |
| _public() | new | judgetops.py:43 | judgetops.py:57 look | on | test_job45_stills_gate::test_film_verdict_stops_the_pair_looks_and_a_void_one_is_still_a_try | same |
| look() | new | judgetops.py:55 | judgetops.py:109 for_proof (+2) | on | test_job45_stills_gate::test_film_verdict_stops_the_pair_looks_and_a_void_one_is_still_a_try | same |
| weekly() | new | judgetops.py:64 | manage.py:554 tick | on; its caller reads CASEFILES_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| _tell() | new | judgetops.py:73 | judgetops.py:61 look | on | test_job45_stills_gate::test_film_verdict_stops_the_pair_looks_and_a_void_one_is_still_a_try | same |
| usable() | new | judgetops.py:87 | filmjudge.py:1196 film_verdict (+3) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| instead() | new | judgetops.py:98 | filmjudge.py:1217 film_verdict | on | test_job45_stills_gate::test_film_verdict_stops_the_pair_looks_and_a_void_one_is_still_a_try | same |
| for_proof() | new | judgetops.py:105 | filmjudge.py:840 calibrate | on | test_judgetops_22dec::test_the_proof_leaves_a_gone_pair_out_says_so_and_still_passes | same |
| tick() | changed | manage.py:420 | tools/rehearsal.py:682 run (+2) | reads CASEFILES_ON FALSE, FIRST_COMMENT_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | both sides |
| learn() | changed | manage.py:1031 | tools/rehearsal.py:701 run (+1) | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | both sides |
| setup() | changed | manage.py:2557 | tools/demo.py:31 own_sheet (+4) | reads META_ON TRUE, PREMISE_BENCH_ON TRUE | test_v12_owner::test_every_row_of_the_table | both sides |
| tops_ready() | new | publicdoor.py:377 | judgejob.py:28 open_films (+2) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| may_start() | changed | publicdoor.py:447 | tools/livesim_checks.py:19 probe (+8) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | both sides |
| sweep() | changed | publicdoor.py:587 | judgejob.py:40 here (+1) | on | test_job45_stills_gate::test_a_short_whose_stills_answer_failed_cannot_pass_and_buys_no_look | both sides |
| begin() | changed | reproof.py:26 | filmjudge.py:1264 <module> (+2) | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| _topic_ok() | changed | reproof.py:74 | reproof.py:106 asked | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| fits() | changed | reproof.py:127 | reproof.py:231 _gone (+1) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | both sides |
| tick() | changed | reproof.py:173 | manage.py:594 tick | on; its caller reads CASEFILES_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| _topic() | new | reproof.py:191 | reproof.py:188 tick | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| pick_topic() | changed | shorts2.py:551 | shorts2.py:2719 run | on; its caller reads SHORT_GRADE_ON FALSE | test_m6_picture_stop::test_the_held_short_is_a_lost_place_and_not_made_again | both sides |
| BOUND_OLD | changed | stillsproof.py:235 | stillsproof.py:240 bound_upgrade | data | through bound_upgrade: test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | same |
| bound_upgrade() | changed | stillsproof.py:237 | stillsproof.py:256 bounds_up | on | test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | same |
| _bound_move() | new | stillsproof.py:243 | stillsproof.py:240 bound_upgrade (+1) | on | test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | same |
| bounds_up() | new | stillsproof.py:252 | manage.py:1080 learn (+3) | on | test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | same |
| calibrate() | changed | stillsproof.py:265 | stillsproof.py:369 row | on | test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | both sides |
| (NO_MONEY, NO_TITLES) | new | topicgate.py:37 | topicgate.py:428 calibrate (+1) | data | through calibrate: test_s1e_topic_gate::test_his_rejected_lines_fail | same |
| proven() | changed | topicgate.py:195 | topicgate.py:423 calibrate (its _topic asks in_force() since H5) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| asked_model() | new | topicgate.py:199 | reproof.py:197 _topic (+2) | on | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
| rows_of() | new | topicgate.py:206 | reproof.py:197 _topic (+1) | on | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
| judged() | new | topicgate.py:213 | topicgate.py:219 ready | on | test_reproof::test_the_topic_gate_of_a_candidate_is_kept_apart_and_counts_where_the_gate_is_in_force | same |
| ready() | changed | topicgate.py:217 | topicgate.py:229 in_force | on | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
| in_force() | new | topicgate.py:226 | costguard.py:402 lines (+8) | on | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
| judge() | changed | topicgate.py:297 | shorthook.py:125 topic_held (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| bank() | changed | topicgate.py:350 | shorts2.py:594 pick_topic | on | test_s1e_topic_gate::test_before_it_is_proven_it_holds_nothing_passes_nothing_and_only_writes_its_word | same |
| sieve() | changed | topicgate.py:356 | shorts2.py:313 _new_subject (+1) | on | test_m6_picture_stop::test_the_held_short_is_a_lost_place_and_not_made_again | same |
| voice_guard() | changed | topicgate.py:371 | shorts2.py:1300 voice | on; its caller reads SHORT_BEAT_ON TRUE | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
| _write() | changed | topicgate.py:394 | topicgate.py:462 calibrate | on | test_reproof::test_the_topic_gate_of_a_candidate_is_kept_apart_and_counts_where_the_gate_is_in_force | same |
| _tell() | changed | topicgate.py:402 | topicgate.py:462 calibrate | on | test_reproof::test_the_topic_gate_of_a_candidate_is_kept_apart_and_counts_where_the_gate_is_in_force | same |
| calibrate() | changed | topicgate.py:417 | topicgate.py:474 row | on | test_s1e_topic_gate::test_his_rejected_lines_fail | same |

## safechange (desk/safechange-22dec) (211 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| .github/workflows/bakeoff.yml (2 lines) | file | .github/workflows/bakeoff.yml:10 | GitHub runs it | as its own switches | test_safety::test_there_are_fifteen_workflows_and_all_parse | same |
| .github/workflows/brief.yml (3 lines) | file | .github/workflows/brief.yml:10 | GitHub runs it | as its own switches | test_review1_b::test_b10_the_brief_job_outlives_its_own_batch_wait | same |
| .github/workflows/calibrate.yml (2 lines) | file | .github/workflows/calibrate.yml:28 | GitHub runs it | as its own switches | test_pr10_machine_time::test_t6_the_workflows | same |
| .github/workflows/checks.yml (5 lines) | file | .github/workflows/checks.yml:44 | GitHub runs it | as its own switches | test_pr10_machine_time::test_t6_the_workflows | same |
| .github/workflows/claude-build.yml (6 lines) | file | .github/workflows/claude-build.yml:51 | GitHub runs it | as its own switches | test_pr10_machine_time::test_t4_an_order_of_his_waits_and_starts_when_room_is_back | same |
| .github/workflows/dash.yml (2 lines) | file | .github/workflows/dash.yml:13 | GitHub runs it | as its own switches | test_mend2_11dec::test_m1_an_approve_tap_releases_with_the_meta_page_key_in_all_three_jobs_that_take_it | same |
| .github/workflows/fix.yml (3 lines) | file | .github/workflows/fix.yml:23 | GitHub runs it | as its own switches | test_long_l6::test_the_long_videos_font_step_retries_and_its_fonts_are_cached | same |
| .github/workflows/floorkit.yml (6 lines) | file | .github/workflows/floorkit.yml:43 | GitHub runs it | as its own switches | test_safety::test_there_are_fifteen_workflows_and_all_parse | same |
| .github/workflows/google_signin.yml (2 lines) | file | .github/workflows/google_signin.yml:12 | GitHub runs it | as its own switches | test_safechange_machine (the image and the lock of every job) | same |
| .github/workflows/keepalive.yml (1 lines) | file | .github/workflows/keepalive.yml:12 | GitHub runs it | as its own switches | test_repair_hears_shorts::test_the_drill_runs_only_by_hand_with_a_typed_word_and_reaches_nothing_of_his | same |
| .github/workflows/learn.yml (3 lines) | file | .github/workflows/learn.yml:10 | GitHub runs it | as its own switches | test_v12_drift::test_a_monday_the_weekly_job_missed_is_looked_at_by_the_daily_job | same |
| .github/workflows/merge.yml (1 lines) | file | .github/workflows/merge.yml:15 | GitHub runs it | as its own switches | test_pr10_machine_time::test_t6_the_workflows | same |
| .github/workflows/newest.yml (96 lines) | file | .github/workflows/newest.yml:1 | GitHub runs it | as its own switches | test_job_imports::test_every_job_imports_only_its_own_pip_line | same |
| .github/workflows/pipeline.yml (7 lines) | file | .github/workflows/pipeline.yml:63 | GitHub runs it | as its own switches | test_job_imports::test_every_job_imports_only_its_own_pip_line | same |
| .github/workflows/preprod.yml (5 lines) | file | .github/workflows/preprod.yml:43 | GitHub runs it | as its own switches | test_job_imports::test_every_job_imports_only_its_own_pip_line | same |
| .github/workflows/preview.yml (5 lines) | file | .github/workflows/preview.yml:16 | GitHub runs it | as its own switches | test_safety::test_there_are_fifteen_workflows_and_all_parse | same |
| .github/workflows/repair.yml (3 lines) | file | .github/workflows/repair.yml:17 | GitHub runs it | as its own switches | test_pr10_machine_time::test_t6_the_workflows | same |
| .github/workflows/research.yml (2 lines) | file | .github/workflows/research.yml:10 | GitHub runs it | as its own switches | test_job_imports::test_every_job_imports_only_its_own_pip_line | same |
| .github/workflows/restore.yml (2 lines) | file | .github/workflows/restore.yml:13 | GitHub runs it | as its own switches | test_safety::test_restore_workflow_triggers_on_plain_docx_in_the_code_folders_only | same |
| .github/workflows/sample.yml (7 lines) | file | .github/workflows/sample.yml:40 | GitHub runs it | as its own switches | test_job_imports::test_every_job_imports_only_its_own_pip_line | same |
| .github/workflows/setup.yml (3 lines) | file | .github/workflows/setup.yml:8 | GitHub runs it | as its own switches | test_safechange_machine (the image and the lock of every job) | same |
| .github/workflows/sheets.yml (2 lines) | file | .github/workflows/sheets.yml:9 | GitHub runs it | as its own switches | test_safety::test_there_are_fifteen_workflows_and_all_parse | same |
| .github/workflows/special.yml (4 lines) | file | .github/workflows/special.yml:65 | GitHub runs it | as its own switches | test_pr10_machine_time::test_t4_no_short_is_started_while_the_month_is_shut | same |
| .github/workflows/trends.yml (3 lines) | file | .github/workflows/trends.yml:10 | GitHub runs it | as its own switches | test_v12_drift::test_a_monday_the_weekly_job_missed_is_looked_at_by_the_daily_job | same |
| .github/workflows/upload_check.yml (2 lines) | file | .github/workflows/upload_check.yml:11 | GitHub runs it | as its own switches | test_safety::test_there_are_fifteen_workflows_and_all_parse | same |
| .github/workflows/voices.yml (3 lines) | file | .github/workflows/voices.yml:8 | GitHub runs it | as its own switches | test_safechange_machine (the image and the lock of every job) | same |
| .github/workflows/wa_setup.yml (2 lines) | file | .github/workflows/wa_setup.yml:9 | GitHub runs it | as its own switches | test_safety::test_there_are_fifteen_workflows_and_all_parse | same |
| .github/workflows/whatsapp.yml (2 lines) | file | .github/workflows/whatsapp.yml:13 | GitHub runs it | as its own switches | test_safety::test_there_are_fifteen_workflows_and_all_parse | same |
| mission_control/mission_control.html (6 lines) | file | mission_control/mission_control.html:1159 | his dashboard page | as its own switches | test_pr10_machine_time::test_t11_the_money_tab_carries_the_machine_line | same |
| packages.lock (103 lines) | file | packages.lock:1 | every job's pip line (--constraint=packages.lock) | as its own switches | test_safechange_book::test_a_repair_of_the_code_never_touches_the_watch_the_book_or_the_lock | same |
| ROOT | new | tools/newest.py:6 | tools/newest.py:17 _workflows (+7) | data | test_pr10_machine_time::test_t6_the_workflows | same |
| (LOCK, WF, TRIAL) | new | tools/newest.py:7 | tools/newest.py:112 _checked (+5) | data | test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| LISTS | new | tools/newest.py:8 | tools/newest.py:44 needs | data | through needs: test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| SOON_DAYS | new | tools/newest.py:9 | drift.py:1999 probe_machine (+1) | data | through probe_machine: test_safechange_machine::test_an_end_that_is_far_changes_nothing_and_a_near_one_starts_the_trial_early | same |
| TORCH | new | tools/newest.py:10 | tools/newest.py:63 lock_for | data | through lock_for: test_safechange_machine::test_the_newest_python_is_the_newest_every_package_has_a_wheel_for | same |
| _LINE | new | tools/newest.py:11 | tools/newest.py:32 read_lock | data | through read_lock: test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| _SPEC | new | tools/newest.py:12 | tools/newest.py:52 needs | data | through needs: test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| _read() | new | tools/newest.py:14 | tools/newest.py:112 _checked (+7) | on | test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| _workflows() | new | tools/newest.py:17 | tools/newest.py:22 current (+2) | on | test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| current() | new | tools/newest.py:19 | drift.py:1984 machine_ends (+3) | on | test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| read_lock() | new | tools/newest.py:26 | tools/newest.py:112 _checked (+3) | on; its caller reads NEWEST_ON TRUE | test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| made() | new | tools/newest.py:37 | drift.py:2013 probe_packages | on; its caller reads NEWEST_ON TRUE | test_safechange_machine::test_a_red_trial_is_noted_and_a_trial_that_stopped_running_is_seen | same |
| needs() | new | tools/newest.py:41 | tools/newest.py:112 _checked (+1) | on | test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| _uv() | new | tools/newest.py:57 | tools/newest.py:63 lock_for | on | test_safechange_machine::test_the_newest_python_is_the_newest_every_package_has_a_wheel_for | same |
| lock_for() | new | tools/newest.py:61 | tools/newest.py:178 main (+1) | on | test_safechange_machine::test_the_newest_python_is_the_newest_every_package_has_a_wheel_for | same |
| _newest_actions() | new | tools/newest.py:68 | tools/newest.py:85 resolve | on | test_safechange_machine::test_the_newest_python_is_the_newest_every_package_has_a_wheel_for | same |
| resolve() | new | tools/newest.py:78 | tools/newest.py:173 main | on | test_safechange_machine::test_the_newest_python_is_the_newest_every_package_has_a_wheel_for | same |
| _api() | new | tools/newest.py:92 | builds.py:539 _merges (+5) | on | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| _runs() | new | tools/newest.py:100 | tools/newest.py:108 _green_last_month (+1) | on | test_safechange_machine::test_green_once_is_noted_and_nothing_moves | same |
| last_run() | new | tools/newest.py:102 | drift.py:2000 probe_machine (+1) | on; its caller reads NEWEST_ON TRUE | test_v12_drift::test_the_drift_book_runs_daily_and_weekly_from_the_real_jobs | same |
| _green_last_month() | new | tools/newest.py:106 | tools/newest.py:155 offer | on; its caller reads NEWEST_ON TRUE | test_safechange_machine::test_green_once_is_noted_and_nothing_moves | same |
| _checked() | new | tools/newest.py:110 | tools/newest.py:147 offer | on; its caller reads NEWEST_ON TRUE | test_safechange_machine::test_green_once_is_noted_and_nothing_moves | same |
| moved() | new | tools/newest.py:120 | tools/newest.py:152 offer | on; its caller reads NEWEST_ON TRUE | test_safechange_machine::test_green_once_is_noted_and_nothing_moves | same |
| propose() | new | tools/newest.py:132 | builds.py:592 go_back (+1) | on; its caller reads NEWEST_ON TRUE | test_safechange_back::test_the_tap_makes_the_pull_request_that_takes_the_change_out_and_waits_for_his_merge | same |
| offer() | new | tools/newest.py:140 | tools/newest.py:176 main | reads NEWEST_ON TRUE | test_safechange_machine::test_green_once_is_noted_and_nothing_moves | same |
| main() | new | tools/newest.py:171 | tools/newest.py:135 propose (+1) | on | test_m0_workflow::test_every_job_token_is_cut | same |
| PACKED | changed | tools/package.py:10 | tools/package.py:184 _dirty (+2) | data | test_v12_b10::test_a_buyers_channel_never_shows_the_sellers_name | same |
| PROTECTED | changed | tools/repair.py:12 | builds.py:469 _guarded (+1) | data | test_reproof::test_the_automatic_repair_never_merges_a_change_to_what_starts_a_paid_proof | same |
| _went_bad() | new | tools/repair.py:130 | tools/repair.py:152 main | on | test_pr10_machine_time::test_r8_the_api_route_never_repairs_a_file_the_job_itself_runs | same |
| main() | changed | tools/repair.py:151 | tools/repair.py:257 <module> | on | test_pr10_machine_time::test_r8_the_api_route_never_repairs_a_file_the_job_itself_runs | both sides |
| update_library() | changed | brain.py:105 | brain.py:349 daily | on; its caller reads BRAIN_ON TRUE | test_safechange_book::test_the_weight_of_an_opening_holds_still_and_moves_when_its_turn_comes | same |
| REFUSED_WHAT: fix.yml | changed | builds.py:41 | builds.py:49 _refused | data | test_long_l6::test_the_long_videos_font_step_retries_and_its_fonts_are_cached | same |
| REFUSED_WHAT: sheets.yml | changed | builds.py:41 | builds.py:49 _refused | data | test_safety::test_there_are_fifteen_workflows_and_all_parse | same |
| REFUSED_WHAT: preview.yml | changed | builds.py:41 | builds.py:49 _refused | data | test_safety::test_there_are_fifteen_workflows_and_all_parse | same |
| REFUSED_WHAT: checks.yml | changed | builds.py:41 | builds.py:49 _refused | data | test_pr10_machine_time::test_t6_the_workflows | same |
| REFUSED_WHAT: calibrate.yml | changed | builds.py:41 | builds.py:49 _refused | data | test_pr10_machine_time::test_t6_the_workflows | same |
| REFUSED_WHAT: newest.yml | new | builds.py:41 | builds.py:49 _refused | data | test_job_imports::test_every_job_imports_only_its_own_pip_line | same |
| REFUSED_WHAT | changed | builds.py:40 | builds.py:49 _refused | data | through _refused: test_partb_to::test_to2_a_start_github_refuses_is_one_alarm_that_leaves_when_github_accepts | same |
| NOT_CODE | new | builds.py:533 | builds.py:582 short_lost | data | test_safechange_back::test_the_words_of_a_provider_that_is_down_are_the_repair_jobs_own | same |
| _merges() | new | builds.py:535 | builds.py:548 _way_back (+1) | on; its caller reads GO_BACK_ON TRUE | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| _way_back() | new | builds.py:545 | builds.py:590 go_back (+1) | on; its caller reads GO_BACK_ON TRUE | test_safechange_back::test_a_green_job_that_fails_twice_after_a_merge_is_one_card_with_one_tap | same |
| went_bad() | new | builds.py:564 | tools/repair.py:138 _went_bad (+1) | reads GO_BACK_ON TRUE | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| short_lost() | new | builds.py:579 | shorts2.py:2942 run | on; its caller reads SHORT_GRADE_ON FALSE | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| go_back() | new | builds.py:585 | builds.py:597 _on_back | on | test_safechange_back::test_the_tap_makes_the_pull_request_that_takes_the_change_out_and_waits_for_his_merge | same |
| _on_back() | new | builds.py:595 | builds.py:606 ensure_registered | on | test_safechange_back::test_the_tap_makes_the_pull_request_that_takes_the_change_out_and_waits_for_his_merge | same |
| ensure_registered() | changed | builds.py:602 | dash.py:848 route (+3) | on; its caller reads GO_BACK_ON TRUE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| TAB | new | changes.py:16 | changes.py:187 _spans (+8) | data | test_af_L5::test_an_unconfirmed_claim_and_an_answered_change_open_nothing | same |
| (LOOK_MIN, LOOK_MAX, BEFORE_MIN, BEFORE_MAX, TRIAL_DAYS) | new | changes.py:17 | changes.py:201 read | data | test_safechange_watch::test_chance_alone_undoes_a_good_change_about_one_time_in_twenty | same |
| FALL_P | new | changes.py:18 | changes.py:202 read | data | test_safechange_watch::test_chance_alone_undoes_a_good_change_about_one_time_in_twenty | same |
| STILL_MIN | new | changes.py:20 | changes.py:201 read | data | through read: test_safechange_again::test_the_second_one_is_not_made_a_third_time_and_says_nothing_about_the_new_model | same |
| FALL_ALONE_P | new | changes.py:21 | changes.py:297 fall_alone | data | through fall_alone: test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| MOVES | new | changes.py:22 | changes.py:145 lines (+3) | data | test_beat_22dec::test_the_row_is_on_the_ledger_with_what_was_mended_and_a_broken_reader_never_stops_the_short | same |
| (KEPT, BACK, GONE) | new | changes.py:23 | changes.py:149 lines (+1) | data | test_v12_drift::test_every_upload_declares_no_paid_placement_and_reads_it_back | same |
| on() | new | changes.py:26 | org/risk.py:288 short_results (+1) | reads SHORT_WATCH_ON TRUE | test_safechange_book::test_a_setting_of_a_short_waits_and_how_many_shorts_does_not | same |
| _at() | new | changes.py:28 | changes.py:187 _spans (+6) | on | test_models_22dec::test_a_model_that_costs_no_more_is_taken_when_it_is_as_good | same |
| _js() | new | changes.py:30 | changes.py:77 may_start (+2) | on | test_models_22dec::test_a_model_that_costs_no_more_is_taken_when_it_is_as_good | same |
| reaches_a_short() | new | changes.py:37 | org/execute.py:906 _start (+1) | on; its caller reads ONE_CHANGE_ON TRUE | test_safechange_book::test_a_setting_of_a_short_waits_and_how_many_shorts_does_not | same |
| note() | new | changes.py:41 | eleven.py:119 take (+1) | on; its caller reads ONE_CHANGE_ON TRUE | test_safechange_book::test_a_setting_of_a_short_waits_and_how_many_shorts_does_not | same |
| note_lever() | new | changes.py:45 | org/execute.py:930 _applied | reads ONE_CHANGE_ON TRUE | test_safechange_book::test_a_setting_of_a_short_waits_and_how_many_shorts_does_not | same |
| close() | new | changes.py:49 | changes.py:288 take_back (+2) | on | test_reproof::test_his_go_back_brings_the_older_model_and_its_own_proof_back | same |
| went_back() | new | changes.py:54 | drift.py:1488 roll_back (+1) | on | test_reproof::test_his_go_back_brings_the_older_model_and_its_own_proof_back | same |
| _days() | new | changes.py:60 | changes.py:149 lines (+2) | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| on_trial() | new | changes.py:64 | changes.py:79 may_start (+2) | on | test_models_22dec::test_a_model_that_costs_no_more_is_taken_when_it_is_as_good | same |
| ASKS_DAYS | new | changes.py:72 | changes.py:78 may_start | data | through may_start: test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| may_start() | new | changes.py:74 | brain.py:112 update_library (+6) | reads ONE_CHANGE_ON TRUE | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| VOICES | new | changes.py:88 | changes.py:265 can_go_back (+3) | data | test_s1e_picks::test_his_picks_are_what_ships | same |
| _eleven() | new | changes.py:89 | changes.py:265 can_go_back (+2) | on | test_safechange_upgrades::test_his_tap_takes_it_and_it_goes_back_when_its_shorts_are_refused | same |
| in_use() | new | changes.py:93 | changes.py:257 can_go_back (+1) | on | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| _month_inr() | new | changes.py:106 | changes.py:117 cells_inr | on | test_safechange_again::test_a_new_clip_makers_refused_short_is_made_by_the_old_maker | same |
| cells_inr() | new | changes.py:115 | steward.py:167 switch (+1) | on | test_safechange_again::test_a_new_clip_makers_refused_short_is_made_by_the_old_maker | same |
| text_inr() | new | changes.py:120 | drift.py:1467 switch_text | on | test_models_22dec::test_a_model_the_role_has_left_never_comes_back_as_newer | same |
| NAMES: opus | new | changes.py:126 | changes.py:138 name | data | test_models_22dec::test_the_role_follows_the_price_beside_the_models_in_use | same |
| NAMES: fable | new | changes.py:126 | changes.py:138 name | data | test_models_22dec::test_the_role_follows_the_price_beside_the_models_in_use | same |
| NAMES: sonnet | new | changes.py:126 | changes.py:138 name | data | test_models_22dec::test_the_role_follows_the_price_beside_the_models_in_use | same |
| NAMES: haiku | new | changes.py:126 | changes.py:138 name | data | test_models_22dec::test_the_role_follows_the_price_beside_the_models_in_use | same |
| NAMES: gem_pro | new | changes.py:126 | changes.py:138 name | data | test_models_22dec::test_the_role_follows_the_price_beside_the_models_in_use | same |
| NAMES: gem_flash | new | changes.py:126 | changes.py:138 name | data | test_models_22dec::test_the_role_follows_the_price_beside_the_models_in_use | same |
| NAMES: gem_image | new | changes.py:126 | changes.py:138 name | data | test_job_imports::test_every_job_imports_only_its_own_pip_line | same |
| NAMES: gem_tts | new | changes.py:126 | changes.py:138 name | data | test_safechange_log::test_every_setting_of_a_short_and_every_role_has_a_plain_name | same |
| NAMES: eleven_v4 | new | changes.py:126 | changes.py:138 name | data | test_safechange_upgrades::test_his_tap_takes_it_and_it_goes_back_when_its_shorts_are_refused | same |
| NAMES: eleven_turbo | new | changes.py:126 | changes.py:138 name | data | through name: test_safechange_upgrades | same |
| NAMES: hero | new | changes.py:128 | changes.py:138 name | data | test_safechange_again::test_a_new_clip_makers_refused_short_is_made_by_the_old_maker | same |
| NAMES: living | new | changes.py:128 | changes.py:138 name | data | test_safechange_book::test_the_living_clip_maker_of_the_long_videos_holds_the_book_for_a_week_only | same |
| NAMES: still | new | changes.py:128 | changes.py:138 name | data | test_af_L3::test_at_the_cap_a_paid_text_call_and_a_paid_picture_send_nothing | same |
| NAMES: premium | new | changes.py:128 | changes.py:138 name | data | test_v101_steward::test_price_rule_blocks_an_expensive_jump | same |
| NAMES: SHORT_GRADE_ON | new | changes.py:129 | changes.py:138 name | data | test_onepr_d::test_d1_with_the_house_grade_on_the_margin_is_measured_on_the_graded_picture | same |
| NAMES: SHORT_MIN_S | new | changes.py:129 | changes.py:138 name | data | test_v12_short::test_the_shorts_studio_is_wired_and_its_levers_are_ruled | same |
| NAMES: SHORT_HOOK_WORDS_MAX | new | changes.py:129 | changes.py:138 name | data | test_safechange_watch::test_a_change_of_the_organisation_on_a_short_goes_back_through_the_engine | same |
| NAMES: SHORT_HOOK_BY_S | new | changes.py:129 | changes.py:138 name | data | test_batch2_join_22dec::test_a_short_that_starts_before_the_daily_pass_already_has_the_new_limit | same |
| NAMES: SHORT_NUMBERS_MAX | new | changes.py:130 | changes.py:138 name | data | test_v12_short::test_a_short_has_one_number_at_most_and_no_expert_word | same |
| NAMES: SHORT_EXPERT_MAX | new | changes.py:130 | changes.py:138 name | data | test_v12_short::test_a_short_has_one_number_at_most_and_no_expert_word | same |
| NAMES: SHORT_TELLS_MAX | new | changes.py:130 | changes.py:138 name | data | test_v12_exec::test_tabs_settings_and_the_lever_table_are_honest | same |
| NAMES: SHORT_PROMISE_WORDS_MAX | new | changes.py:130 | changes.py:138 name | data | test_v12_short::test_the_shorts_studio_is_wired_and_its_levers_are_ruled | same |
| NAMES: SHORT_SOUND_BY_S | new | changes.py:131 | changes.py:138 name | data | test_v12_motion::test_the_batch_is_wired_protected_and_documented | same |
| NAMES: SHORT_LOCALIZE_ON | new | changes.py:131 | changes.py:138 name | data | test_v12_exec::test_tabs_settings_and_the_lever_table_are_honest | same |
| NAMES: SHORT_THUMB_ON | new | changes.py:131 | changes.py:138 name | data | test_v12_release::test_the_cover_is_the_shorts_own_first_picture_upright_and_a_jpeg | same |
| name() | new | changes.py:133 | changes.py:148 lines | on | test_safechange_log::test_one_line_a_change_newest_first_in_plain_words | same |
| lines() | new | changes.py:140 | dash.py:771 build_snapshot | on; its caller reads FACTS_WATCH_ON TRUE | test_pr10_machine_time::test_t11_the_money_tab_carries_the_machine_line | same |
| STILL | new | changes.py:154 | changes.py:245 second_try (+1) | data | test_v12_owner::test_one_failing_video_never_stops_the_others_and_every_no_is_told | same |
| shorts() | new | changes.py:155 | changes.py:315 watch | on | test_safechange_again::test_the_second_one_is_not_made_a_third_time_and_says_nothing_about_the_new_model | same |
| chance() | new | changes.py:174 | changes.py:201 read | on | test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| _spans() | new | changes.py:185 | changes.py:293 fall_alone (+1) | on | test_safechange_again::test_the_second_one_is_not_made_a_third_time_and_says_nothing_about_the_new_model | same |
| read() | new | changes.py:189 | changes.py:295 fall_alone (+1) | on | test_safechange_again::test_the_second_one_is_not_made_a_third_time_and_says_nothing_about_the_new_model | same |
| words() | new | changes.py:207 | changes.py:137 name (+1) | on | test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| use_old() | new | changes.py:216 | shorts2.py:2951 run (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| old_failed() | new | changes.py:225 | drift.py:1514 report_failure (+1) | on; its caller reads TWO_SCREENS_ON TRUE | test_safechange_again::test_an_old_model_that_no_longer_answers_never_costs_the_new_one_its_place | same |
| AGAIN_DAYS | new | changes.py:231 | changes.py:246 second_try | data | through second_try: test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| second_try() | new | changes.py:233 | shorts2.py:2708 run | reads OLD_MODEL_RETRY_ON TRUE | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| can_go_back() | new | changes.py:253 | changes.py:237 second_try (+1) | on | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| take_back() | new | changes.py:269 | org/risk.py:292 _act_short | on | test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| fall_alone() | new | changes.py:290 | changes.py:316 watch | on | test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| tell_fall() | new | changes.py:301 | org/risk.py:293 _act_short | on | test_safechange_upgrades::test_a_fall_with_no_change_of_ours_is_told_once | same |
| watch() | new | changes.py:308 | org/risk.py:288 short_results | on | test_safechange_book::test_a_trial_of_the_learning_part_holds_the_book_like_any_other | same |
| review() | changed | clips.py:256 | scout.py:148 weekly | on; its caller reads SCOUT_ON TRUE | test_safechange_book::test_the_weekly_value_pick_waits_and_a_dead_clip_maker_does_not | same |
| TABS: Model_Changes | changed | core.py:124 | tools/gen_docs.py:359 _render (+26) | data | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| cell ELEVEN_MODEL | changed | core.py:729 | eleven.py:175 model_id (+2) | default "v4" | test_tools_v_eleven::test_v1_the_cache_never_pays_twice_and_is_keyed_by_engine_model_voice_text_and_direction | same |
| cell ELEVEN_IDS | new | core.py:1667 | eleven.py:101 in_use (+1) | default "{}" | through in_use: test_safechange_upgrades | same |
| cell SHORT_WATCH_ON | new | core.py:1668 | changes.py:26 on | default "TRUE" | test_safechange_watch::test_the_daily_job_really_asks_it | same |
| cell ONE_CHANGE_ON | new | core.py:1669 | changes.py:47 note_lever (+1) | default "TRUE" | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| cell CHANGE_QUEUE | new | core.py:1670 | changes.py:77 may_start | default "{}" | test_safechange_book::test_the_oldest_asker_goes_first | same |
| cell NEWEST_ON | new | core.py:1671 | drift.py:1996 probe_machine (+2) | default "TRUE" | test_safechange_machine::test_nothing_newer_an_open_offer_an_odd_answer_or_the_switch_off_moves_nothing | same |
| cell GO_BACK_ON | new | core.py:1672 | builds.py:567 went_bad | default "TRUE" | test_safechange_back::test_the_cell_switches_it_off | same |
| cell OLD_MODEL_RETRY_ON | new | core.py:1673 | changes.py:236 second_try | default "TRUE" | test_safechange_again::test_switched_off_a_refused_topic_is_given_up_as_before | same |
| FOR_RUN | new | core.py:2080 | changes.py:109 _month_inr (+3) | data | test_safechange_log::test_the_switches_themselves_write_what_they_cost | same |
| S() | changed | core.py:2081 | tools/livesim_checks.py:19 probe (+1538) | on; its caller reads ATMOSPHERE_ON TRUE | test_beat_22dec::test_the_rulings_own_plan_passes_every_row_a_plan_can_answer | same |
| build_snapshot() | changed | dash.py:736 | cli.py:364 main (+3) | reads FACTS_WATCH_ON TRUE, LOCALIZATIONS_ON TRUE | test_pr10_machine_time::test_t11_the_money_tab_carries_the_machine_line | both sides |
| _B | changed | drift.py:15 | drift.py:81 BOOK | data | test_v12_drift::test_every_outside_host_in_code_has_a_book_row | same |
| PROBES: R1 | new | drift.py:73 | drift.py:81 BOOK | data | test_pr10_machine_time::test_t5_each_message_once_a_month_and_his_two_taps | same |
| PROBES: R2 | new | drift.py:73 | drift.py:81 BOOK | data | test_safechange_machine::test_the_two_rows_have_a_look_of_their_own | same |
| PROBES | changed | drift.py:71 | drift.py:81 BOOK | data | test_v12_drift::test_every_outside_host_in_code_has_a_book_row | same |
| UNWATCHED_MAX | changed | drift.py:82 | none on the live path: a ratchet the tests read (6 rows of the book without a look; 0 in group 4) | data | test_safechange_machine::test_the_two_rows_have_a_look_of_their_own | same |
| log_change() | changed | drift.py:522 | reproof.py:216 _newer (+16) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| answer_new() | changed | drift.py:804 | steward.py:585 _answer | on | test_names_22dec::test_a_picture_model_of_an_unknown_family_gets_one_card_and_no_text_test | same |
| switch_text() | changed | drift.py:1456 | reproof.py:240 _gone (+6) | on | test_models_22dec::test_a_model_the_role_has_left_never_comes_back_as_newer | same |
| roll_back() | changed | drift.py:1477 | changes.py:287 take_back (+3) | on; its caller reads DRIFT_ON TRUE | test_reproof::test_his_go_back_brings_the_older_model_and_its_own_proof_back | same |
| report_failure() | changed | drift.py:1506 | models.py:950 _drift_report | reads DRIFT_ON TRUE | test_safechange_again::test_an_old_model_that_no_longer_answers_never_costs_the_new_one_its_place | same |
| closing_look() | changed | drift.py:1572 | drift.py:1636 advance | on; its caller reads DRIFT_ON TRUE | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| advance() | changed | drift.py:1600 | drift.py:152 run | reads DRIFT_ON TRUE | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| _free_page() | new | drift.py:1974 | drift.py:1984 machine_ends | on | test_v12_drift::test_the_drift_book_runs_daily_and_weekly_from_the_real_jobs | same |
| machine_ends() | new | drift.py:1981 | tools/newest.py:149 offer (+1) | on; its caller reads NEWEST_ON TRUE | test_safechange_machine::test_the_end_dates_are_read_from_free_pages | same |
| probe_machine() | new | drift.py:1990 | drift.py:73 PROBES | reads NEWEST_ON TRUE | test_safechange_machine::test_an_end_that_is_far_changes_nothing_and_a_near_one_starts_the_trial_early | same |
| probe_packages() | new | drift.py:2006 | drift.py:73 PROBES | reads NEWEST_ON TRUE | test_safechange_machine::test_a_red_trial_is_noted_and_a_trial_that_stopped_running_is_seen | same |
| TTS | changed | eleven.py:21 | eleven.py:103 in_use (+1) | data | test_safechange_upgrades::test_a_newer_voice_never_speaks_by_itself_while_the_one_in_use_is_there | same |
| in_use() | new | eleven.py:99 | eleven.py:142 _newer (+3) | on | test_safechange_upgrades::test_a_newer_voice_never_speaks_by_itself_while_the_one_in_use_is_there | same |
| listed() | new | eleven.py:105 | drift.py:810 answer_new (+2) | on | test_safechange_upgrades::test_his_tap_takes_it_and_it_goes_back_when_its_shorts_are_refused | same |
| use() | new | eleven.py:110 | eleven.py:119 take | on | test_safechange_upgrades::test_his_tap_takes_it_and_it_goes_back_when_its_shorts_are_refused | same |
| take() | new | eleven.py:114 | drift.py:811 answer_new (+1) | on | test_safechange_upgrades::test_his_tap_takes_it_and_it_goes_back_when_its_shorts_are_refused | same |
| _newer() | new | eleven.py:137 | eleven.py:179 model_id | on | test_safechange_upgrades::test_a_newer_voice_never_speaks_by_itself_while_the_one_in_use_is_there | same |
| model_id() | changed | eleven.py:172 | voice_trial.py:209 _blind (+7) | on | test_safechange_upgrades::test_a_newer_voice_never_speaks_by_itself_while_the_one_in_use_is_there | same |
| FAKE_DRIFT: V1 | new | fakes.py:1018 | fakes.py:1032 drift_answer | data | test_m0_workflow::test_without_an_assembler_the_bought_files_go_as_they_are | same |
| FAKE_DRIFT: V3 | new | fakes.py:1018 | fakes.py:1032 drift_answer | data | test_v12_drift::test_the_drift_book_runs_daily_and_weekly_from_the_real_jobs | same |
| FAKE_DRIFT: V8 | new | fakes.py:1018 | fakes.py:1032 drift_answer | data | test_v12_drift::test_a_graph_version_meta_no_longer_serves_is_seen | same |
| FAKE_DRIFT: V9 | new | fakes.py:1019 | fakes.py:1032 drift_answer | data | test_v12_drift::test_a_graph_version_meta_no_longer_serves_is_seen | same |
| FAKE_DRIFT: K2 | new | fakes.py:1019 | fakes.py:1032 drift_answer | data | test_v12_drift::test_an_undated_key_alarms_once_and_a_readable_one_gets_its_date | same |
| FAKE_DRIFT: K3 | new | fakes.py:1019 | fakes.py:1032 drift_answer | data | test_v12_drift::test_an_undated_key_alarms_once_and_a_readable_one_gets_its_date | same |
| FAKE_DRIFT: R1 | new | fakes.py:1020 | fakes.py:1032 drift_answer | data | test_pr10_machine_time::test_t5_each_message_once_a_month_and_his_two_taps | same |
| FAKE_DRIFT: R2 | new | fakes.py:1020 | fakes.py:1032 drift_answer | data | test_safechange_machine::test_the_two_rows_have_a_look_of_their_own | same |
| FAKE_DRIFT | changed | fakes.py:1017 | fakes.py:1032 drift_answer | data | test_v12_drift::test_the_drift_book_runs_daily_and_weekly_from_the_real_jobs | same |
| OLDER | new | models.py:84 | changes.py:228 old_failed (+3) | data | test_v12_owner::test_the_newest_row_is_the_last_written_even_inside_one_clock_tick | same |
| model() | changed | models.py:86 | anim.py:134 gemini_image (+25) | on | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
| ask() | changed | models.py:973 | tools/rehearsal.py:526 run (+86) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| NAMES: go_back | new | notify.py:97 | tools/gen_docs.py:257 _cards (+1) | data | test_safechange_back (offers) | same |
| NAMES: build_wait | changed | notify.py:97 | tools/gen_docs.py:257 _cards (+1) | data | test_v12_owner::test_every_decision_has_a_plain_name | same |
| told() | new | notify.py:581 | tools/newest.py:165 offer (+2) | on | test_safechange_machine::test_an_offer_github_refuses_is_told_once_a_year | same |
| _start() | changed | org/execute.py:865 | org/execute.py:960 _on_answer (+3) | reads CORE_SCREEN_ON TRUE, INVEST_CASE_ON TRUE | test_safechange_book::test_a_setting_of_a_short_waits_and_how_many_shorts_does_not | same |
| _applied() | changed | org/execute.py:926 | org/execute.py:1038 _recover (+1) | reads INVEST_CASE_ON TRUE | test_safechange_book::test_a_setting_of_a_short_waits_and_how_many_shorts_does_not | same |
| undo_for() | changed | org/execute.py:1006 | changes.py:276 take_back (+1) | on | test_safechange_watch::test_a_change_of_the_organisation_on_a_short_goes_back_through_the_engine | same |
| await_turn() | new | org/memos.py:238 | org/execute.py:909 _start | on; its caller reads CORE_SCREEN_ON TRUE | test_safechange_book::test_a_setting_of_a_short_waits_and_how_many_shorts_does_not | same |
| short_results() | new | org/risk.py:285 | org/risk.py:594 WATCH | on | test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| _act_short() | new | org/risk.py:290 | org/risk.py:594 WATCH | on | test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| REGISTER_SEED | changed | org/risk.py:422 | org/risk.py:443 ensure_register | data | test_v12_v4c_12::test_the_existing_guards_are_in_the_register | same |
| WATCH | changed | org/risk.py:588 | org/rnd.py:318 gaps (+3) | data | test_safechange_watch::test_the_daily_job_really_asks_it | same |
| TABLE: go_back | new | plain.py:55 | plain.py:137 words | data | test_safechange_back (offers) | same |
| TABLE | changed | plain.py:14 | plain.py:137 words | data | test_beat_22dec::test_the_table_holds_the_rulings_numbers_and_says_which_rows_mend | both sides |
| _newer() | changed | reproof.py:205 | reproof.py:186 tick | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| run() | changed | shorts2.py:2670 | tools/demo.py:48 run (+4) | reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | both sides |
| _log() | changed | steward.py:24 | steward.py:680 sanitize (+1) | on | test_safechange_again::test_a_new_clip_makers_refused_short_is_made_by_the_old_maker | same |
| switch() | changed | steward.py:163 | changes.py:284 take_back (+8) | on | test_safechange_again::test_a_new_clip_makers_refused_short_is_made_by_the_old_maker | same |
| report_failure() | changed | steward.py:229 | media.py:313 animate (+1) | reads TWO_SCREENS_ON TRUE | test_v12_ms1::test_ms1_a_dead_winner_is_still_replaced | same |
| apply_planned() | changed | steward.py:566 | manage.py:626 tick | on; its caller reads CASEFILES_ON FALSE | test_safechange_book::test_a_retired_model_never_waits | same |
| test_candidates() | changed | steward.py:614 | manage.py:1229 learn | reads MODEL_AUTO_UPGRADE_ON TRUE | test_safechange_book::test_no_clip_test_is_paid_for_while_its_winner_could_not_go | same |

## c and d: half-price looks, a picture's thinking (16 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| look() | changed | beat.py:184 | shorts2.py:2158 make (+1) | on | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| cell HALF_LOOKS_ON | new | core.py:1562 | models.py:708 half | default "FALSE" | test_half_price_looks::test_the_switch_is_off_and_then_nothing_is_asked_otherwise | same |
| _asked() | changed | filmjudge.py:293 | tools/livesim_film.py:89 install (+3) | on | test_half_price_looks::test_the_switch_is_off_and_then_nothing_is_asked_otherwise | same |
| (HALF_WAIT_S, HALF_NOES, HALF_LEAST_S, HALF_GAP_S) | new | models.py:703 | models.py:711 half | data | through half: test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| half() | new | models.py:704 | beat.py:193 look (+7) | reads HALF_LOOKS_ON FALSE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _half_post() | new | models.py:714 | models.py:751 _gemini | on | test_half_price_looks::test_a_look_is_asked_at_half_price_and_booked_as_the_reply_says | same |
| _gemini() | changed | models.py:732 | drift.py:641 _answers (+9) | on | test_job51_high_detail::test_a_video_call_asks_high_resolution_on_the_high_road_and_low_on_the_low_road | both sides |
| ask_vision() | changed | models.py:1152 | bakeoff.py:79 judge_pair (+6) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| ask_video() | changed | models.py:1169 | outlier_lab.py:62 run (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _usage() | changed | samplekinds.py:264 | samplekinds.py:282 _usd | on | test_half_price_looks::test_a_pictures_thinking_is_booked_at_its_own_price | same |
| _usd() | changed | samplekinds.py:274 | samplekinds.py:317 call | on | test_half_price_looks::test_a_pictures_thinking_is_booked_at_its_own_price | same |
| PICTURE_HALF_KEEP | new | shorts2.py:1673 | beat.py:193 look (+2) | data | through look: test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _picture_eye() | changed | shorts2.py:1694 | beat.py:233 first_picture (+3) | on; its caller reads SHORT_SIGHTS_ON TRUE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _stills_eye() | changed | shorts2.py:1978 | stillsproof.py:123 look_of (+1) | on | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| HALF_KEEP | new | stranger.py:114 | stranger.py:121 _ask | data | through _ask: test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _ask() | changed | stranger.py:116 | tools/livesim_film.py:97 install (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |

## teacher T1 (desk/teacher-22dec) (17 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| FELL: per_msg_effort | new | drift.py:1642 | drift.py:1690 fell_back | data | through fell_back: tests/test_v12_drift.py | same |
| FELL: cache | new | drift.py:1642 | drift.py:1690 fell_back | data | test_long_l7::test_the_models_cache_is_keyed_on_the_list_of_models_the_code_loads | same |
| FELL: effort | new | drift.py:1642 | drift.py:1690 fell_back | data | test_v12_drift::test_a_new_family_is_a_candidate_never_a_role | same |
| FELL: sampling | new | drift.py:1643 | drift.py:1690 fell_back | data | test_v12_drift::test_a_request_fallback_cards_once_per_model_then_stays_quiet | same |
| FELL: max_tokens | new | drift.py:1643 | drift.py:1690 fell_back | data | test_v12_v5_5::test_the_older_video_call_is_not_changed | same |
| FELL: search_tool | new | drift.py:1643 | drift.py:1690 fell_back | data | test_v12_drift::test_a_refused_search_tool_tries_the_next_type_then_alarms_never_silently | same |
| FELL: thinking_level | new | drift.py:1644 | drift.py:1690 fell_back | data | through fell_back: tests/test_v12_drift.py | same |
| FELL | changed | drift.py:1642 | drift.py:1690 fell_back | data | test_v12_inside::test_a_fall_back_state_is_re_drawn_in_its_acts_direction_and_the_record_then_passes_camera_shown | same |
| _NO_THINK_LEVEL | new | models.py:161 | models.py:745 _gemini | data | test_teacher_watch_22dec (google) | same |
| _gemini() | changed | models.py:732 | drift.py:641 _answers (+9) | on | test_job51_high_detail::test_a_video_call_asks_high_resolution_on_the_high_road_and_low_on_the_low_road | both sides |
| (SHEET_ROOM, SHEET_THINK, SHEET_THINK_AGAIN) | new | models.py:1192 | models.py:1211 ask_sheet | data | through ask_sheet: test_teacher_watch_22dec::test_a_sheet_watch_asks_for_low_thinking_and_has_room_for_its_answer | same |
| ask_sheet() | changed | models.py:1194 | observatory.py:106 watch | on | test_teacher_watch_22dec::test_a_sheet_watch_asks_for_low_thinking_and_has_room_for_its_answer | same |
| (NO_ANSWER, CUT, NO_ROOM) | new | observatory.py:17 | observatory.py:19 TWICE (+2) | data | test_v12_v5_6::test_an_unwatched_pair_is_watched_in_the_next_run | same |
| OLD_CAUSE | new | observatory.py:18 | observatory.py:528 run (+1) | data | through run: test_teacher_watch_22dec::test_a_pair_whose_watch_was_cut_says_so | same |
| waiting() | changed | observatory.py:215 | observatory.py:515 run (+1) | on | test_teacher_watch_22dec::test_a_pair_whose_watch_was_cut_says_so | same |
| schedule_issues() | changed | observatory.py:297 | org/rnd.py:650 cadence_issues | on; its caller reads RESEARCH_ON TRUE | test_teacher_watch_22dec::test_a_pair_ended_under_the_older_words_stays_ended_and_is_no_voided_week | same |
| run() | changed | observatory.py:509 | tools/rehearsal.py:157 observatory_week (+1) | reads FIRST_COMMENT_ON FALSE | test_teacher_watch_22dec::test_a_pair_whose_watch_was_cut_says_so | same |

## newer orders 1: his Resume, old films and too early (desk/g2small-22dec) (10 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| mission_control/mission_control.html (2 lines) | file | mission_control/mission_control.html:269 | his dashboard page | as its own switches | test_tiny_numbers::test_the_page_colours_the_new_words | same |
| mission_control/sample.js (2 lines) | file | mission_control/sample.js:83 | his dashboard page | as its own switches | test_dash_panel::test_the_sample_snapshot_carries_its_28_day_views | same |
| _verdict() | changed | dash.py:1168 | dash.py:1263 _videos | reads JUDGED_ON TRUE | test_tiny_numbers::test_six_views_beside_four_and_one_is_not_strong | same |
| _seen() | new | dash.py:1241 | dash.py:1262 _videos | reads JUDGED_ON TRUE | test_tiny_numbers::test_the_dashboard_uses_the_same_words | same |
| _videos() | changed | dash.py:1250 | dash.py:633 _plain_plan (+1) | on; its caller reads MEASURES_ON TRUE | test_pr10_machine_time::test_t11_the_money_tab_carries_the_machine_line | same |
| judged() | changed | lifetime.py:95 | coldstart.py:27 cold_start (+5) | reads JUDGED_ON TRUE | test_tiny_numbers::test_the_line_is_the_outside_one_and_never_our_own_average | same |
| early() | new | lifetime.py:108 | dash.py:1176 _verdict (+1) | reads JUDGED_ON TRUE | test_tiny_numbers::test_the_paid_questions_follow_the_rule_and_an_older_digest_asks_nothing | same |
| keep_from() | changed | lifetime.py:142 | manage.py:658 tick | on; its caller reads CASEFILES_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| results() | changed | org/learning.py:1599 | org/learning.py:1657 results_refresh | on | test_tiny_numbers::test_one_view_is_no_best_and_five_of_fourteen_no_worst | same |
| results_questions() | changed | org/rnd.py:210 | org/rnd.py:285 gaps | reads JUDGED_ON TRUE | test_v12_v5_6::test_the_purge_runs_and_is_judged_with_the_observatory_switched_off | same |

## newer orders 2: the Claude credit is counted (desk/mends-22dec) (10 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| cell CREDIT_AHEAD_ON | changed | core.py:1352 | manage.py:1510 creditahead_upgrade (+4) | default "TRUE" | test_mends_22dec_credit::test_it_ships_true_and_his_sheet_moves_once | same |
| cell CREDIT_AHEAD_MOVED | new | core.py:1353 | manage.py:1512 creditahead_upgrade | default "" | test_mends_22dec_credit::test_it_ships_true_and_his_sheet_moves_once | same |
| month_fit() | changed | governor.py:482 | makeup.py:343 long_slots (+10) | reads CREDIT_AHEAD_ON TRUE | test_safechange_watch::test_the_daily_job_really_asks_it | same |
| motion_share() | changed | governor.py:921 | push.py:150 jan_decide (+2) | reads CREDIT_AHEAD_ON TRUE | test_mends_22dec_credit::test_no_cap_no_reserve_and_no_stop_moves_and_no_short_leaves_the_plan | same |
| split() | changed | governor.py:1152 | tools/rehearsal.py:347 run (+10) | reads CREDIT_AHEAD_ON TRUE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| learn() | changed | manage.py:1031 | tools/rehearsal.py:701 run (+1) | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| creditahead_upgrade() | new | manage.py:1506 | manage.py:1076 learn (+1) | reads CREDIT_AHEAD_ON TRUE | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| setup() | changed | manage.py:2557 | tools/demo.py:31 own_sheet (+4) | reads META_ON TRUE, PREMISE_BENCH_ON TRUE | test_v12_owner::test_every_row_of_the_table | same |
| CREDIT_KEPT_USD | new | org/finance.py:473 | org/finance.py:491 ahead | data | through ahead: test_tiny_numbers::test_judge_from_is_written_once_at_the_first_resume_and_a_later_pause_never_moves_it | same |
| ahead() | changed | org/finance.py:476 | governor.py:494 month_fit (+2) | reads CREDIT_AHEAD_ON TRUE | test_tiny_numbers::test_judge_from_is_written_once_at_the_first_resume_and_a_later_pause_never_moves_it | same |

# GROUP 4 - what the ledger found
1. No row is empty and nothing of any side is gone.
2. **Not on the live road, by their nature** (lists that only the tests hold the code against): UNWATCHED_MAX, NOT_A_DEPENDENCY, NOT_A_DEPENDENCY_MAX (drift.py), SAME, WATCHED, OURS (pricebook.py).
3. **On a road that is not open yet**: mission_control/worker.js. Cloudflare runs the OLD Worker until his hand has put the new file and the key there.
4. **Never reached now**: the second half of bettertools.may_start (its own 14-day rule). The one book of changes (changes.may_start) answers first.
5. **Never called, on main neither** (found by the small-numbers half): owner_brief.learn. Nothing writes OWNER_TASTE_PROVEN, so "his proven picks" never reach a writer. Left as it is: no join lost it.
6. Rows marked "both sides" were read by hand. The ones most sides changed: manage.tick, learn and setup, shorts2.run and make, looks.buyer, makers.gone, silence._doors, steward.switch and _log, costguard._org_lines.

## forever (desk/forever-22dec) (150 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| _h() | changed | builds.py:9 | tools/newest.py:96 _api (+10) | on | test_partb_to::test_to2_a_refused_read_of_a_pull_request_is_never_an_open_one_or_a_fork | same |
| dispatch() | changed | builds.py:13 | tools/newest.py:138 propose (+13) | reads GH_SECOND_KEY_ON TRUE | test_partb_to::test_to2_a_start_github_refuses_is_one_alarm_that_leaves_when_github_accepts | same |
| KEY_ITEM | new | builds.py:55 | builds.py:62 _key_ended (+1) | data | through _key_ended: test_forever_github_key::test_the_ticks_own_token_starts_the_short_and_he_is_told_once | same |
| _key_ended() | new | builds.py:57 | builds.py:33 dispatch | on; its caller reads GH_SECOND_KEY_ON TRUE | test_forever_github_key::test_the_ticks_own_token_starts_the_short_and_he_is_told_once | same |
| _key_works() | new | builds.py:69 | builds.py:28 dispatch | on; its caller reads GH_SECOND_KEY_ON TRUE | test_forever_github_key::test_a_new_key_closes_the_card_and_the_next_end_is_told_again | same |
| _trim_log() | new | caretaker.py:191 | caretaker.py:238 backup | on; its caller reads SHEET_BACKUP_ON TRUE | test_forever_log::test_old_log_rows_leave_the_sheet_after_they_are_in_the_zip | same |
| backup() | changed | caretaker.py:207 | manage.py:1224 learn | reads SHEET_BACKUP_ON TRUE | test_forever_log::test_old_log_rows_leave_the_sheet_after_they_are_in_the_zip | same |
| main() | changed | cli.py:153 | cli.py:399 <module> | on | test_pr10_machine_time::test_t9_the_tick_writes_how_many_inputs_are_kept | both sides |
| LocalStore.drop_first() | new | core.py:266 | caretaker.py:202 _trim_log | on | test_forever_log::test_old_log_rows_leave_the_sheet_after_they_are_in_the_zip | same |
| SheetStore.drop_first() | new | core.py:424 | caretaker.py:202 _trim_log | on | test_forever_log::test_the_live_sheet_deletes_the_top_rows_in_one_step | same |
| cell RUN_LOG_KEEP_D | new | core.py:935 | caretaker.py:194 _trim_log | default "90" | test_forever_log::test_the_cell_says_how_long | same |
| cell SCOUT_WEEKDAY | changed | core.py:990 | scout.py:134 weekly | default "2" | test_v11_stage_e::test_scout_logs_new_models_and_raises_deprecation | same |
| cell SCOUT_LAST | changed | core.py:990 | scout.py:132 weekly | default "" | test_forever_pages::test_a_scout_that_failed_is_not_stamped_and_is_tried_again | same |
| cell SHORT_PLAIN_BY_MONTH | changed | core.py:1509 | looks.py:76 _plain_pick | default '{"2027-01": "pic_plain"}' | test_forever_prices::test_the_entry_of_january_stands_until_another_one | same |
| cell SMALL_WATCH_GROW_ON | new | core.py:1935 | smallwatch.py:168 _growing | default "TRUE" | test_forever_growers::test_switched_off_nothing_joins_and_nothing_leaves | same |
| cell SMALL_WATCH_ADDED | new | core.py:1936 | smallwatch.py:206 grow (+2) | default "" | test_forever_growers::test_the_growing_channel_behind_a_find_joins_and_is_read_daily | same |
| cell SMALL_WATCH_DEAD | new | core.py:1937 | smallwatch.py:259 run | default "" | test_forever_growers::test_a_refused_read_is_not_a_dead_channel | same |
| cell SMALL_WATCH_GREW | new | core.py:1938 | smallwatch.py:217 grow | default "" | test_forever_growers::test_once_a_month_and_not_done_when_it_could_not_look | same |
| cell SILENCE_DAYS | new | core.py:2035 | checkup.py:48 _silent (+2) | default "4" | test_forever_silence::test_quiet_while_paused_while_the_month_is_all_out_and_with_the_cell_at_nought | same |
| cell SILENCE_SINCE | new | core.py:2036 | silence.py:150 tick | default "" | test_forever_silence::test_a_pause_closes_the_open_card | same |
| cell SILENCE_TOLD_AT | new | core.py:2037 | silence.py:164 tick | default "" | through tick: test_forever_silence::test_four_quiet_days_after_his_resume_are_one_urgent_card | same |
| cell MAKER_NEXT_ON | new | core.py:2038 | makers.py:18 on | default "TRUE" | test_forever_makers::test_the_switch_off_is_as_before | same |
| cell MAKERS_GONE | new | core.py:2039 | makers.py:45 marks (+3) | default "" | test_forever_makers::test_a_maker_the_pipeline_took_can_go_back_but_never_to_one_that_is_gone | same |
| cell PLATFORM_CARD_ON | new | core.py:2040 | facts_watch.py:153 classify | default "TRUE" | test_forever_pages::test_no_card_for_what_does_not_touch_him | same |
| cell SCOUT_TRIED_AT | new | core.py:2041 | scout.py:136 weekly | default "" | through weekly: test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| cell MODEL_TEST_SHORTS_ONLY | new | core.py:2042 | steward.py:612 tests_on | default "TRUE" | test_forever_prices::test_the_test_switch_off_is_as_before | same |
| cell MAKER_PRICES_ON | new | core.py:2043 | makers.py:220 times (+1) | default "TRUE" | test_forever_prices::test_an_unread_list_never_stops_the_week_and_the_switch_off_reads_nothing | same |
| cell MAKER_PRICES | new | core.py:2055 | makers.py:214 _list (+3) | default "" | test_forever_prices::test_a_moved_price_is_read_again_by_the_months_share | same |
| cell BENCH_EMPTY_REFILL_ON | new | core.py:2056 | shorts2.py:2643 refill_once | default "TRUE" | test_forever_topics::test_no_refill_is_paid_when_it_may_not_or_cannot_help | same |
| cell BENCH_EMPTY_REFILL_AT | new | core.py:2057 | shorts2.py:2653 refill_once | default "" | test_forever_topics::test_no_refill_is_paid_when_it_may_not_or_cannot_help | same |
| cell GH_SECOND_KEY_ON | new | core.py:2058 | builds.py:29 dispatch | default "TRUE" | test_forever_github_key::test_the_switch_off_is_as_before | same |
| cell GH_KEY_ENDED_AT | new | core.py:2059 | builds.py:66 _key_ended (+1) | default "" | test_forever_github_key::test_a_new_key_closes_the_card_and_the_next_end_is_told_again | same |
| cell VOICE_NEW_TEST_ON | new | core.py:2060 | eleven.py:135 _tested (+2) | default "TRUE" | test_forever_voice::test_the_switch_off_leaves_the_card_alone | both sides |
| cell ELEVEN_PROVEN | new | core.py:2061 | eleven.py:125 _proven (+1) | default "" | test_safechange_upgrades::test_a_voice_without_its_test_line_is_no_card_and_never_speaks | same |
| cell SILENCE_STOP | new | core.py:2066 | silence.py:69 note_stop (+1) | default "" | test_forever_silence::test_the_makers_job_leaves_its_last_stop_and_the_card_says_it | same |
| _picture_lines() | changed | costguard.py:158 | costguard.py:382 lines | on; its caller reads CAMERA_PATH_ON TRUE | test_beat_22dec::test_the_first_caption_is_on_the_first_frame_and_no_other_caption_moves | same |
| _org_lines() | changed | costguard.py:281 | costguard.py:357 lines | reads AUDITOR_ON FALSE, BETTER_ON TRUE | test_forever_voice::test_its_line_in_the_one_cost_model | both sides |
| model_id() | changed | eleven.py:172 | bettertools.py:259 voice (+12) | on | test_safechange_upgrades::test_a_newer_voice_never_speaks_by_itself_while_the_one_in_use_is_there | both sides |
| _version() | new | eleven.py:121 | eleven.py:167 _listed (+2) | on; its caller reads VOICE_NEW_TEST_ON TRUE | test_forever_voice::test_a_listed_newer_version_is_not_used_before_its_test_line | same |
| _proven() | new | eleven.py:123 | toolwatch.py:138 voice_lost (+4) | on | test_forever_voice::test_a_listed_newer_version_is_not_used_before_its_test_line | both sides |
| _listed() | new | eleven.py:158 | eleven.py:179 model_id (+1) | on; its caller reads VOICE_NEW_TEST_ON TRUE | test_forever_voice::test_a_listed_newer_version_is_not_used_before_its_test_line | both sides |
| PROOF_LINES | new | eleven.py:184 | eleven.py:194 _proof (+1) | data | through _proof: test_forever_voice::test_one_line_in_his_own_voice_opens_the_new_version_and_he_is_asked_once | same |
| PROOF_AGAIN_D | new | eleven.py:185 | eleven.py:222 prove_new | data | through prove_new: test_forever_makers::test_the_makers_are_asked_before_the_script_is_written | same |
| PROOF_NEEDS | new | eleven.py:186 | eleven.py:223 prove_new | data | through prove_new: test_forever_makers::test_the_makers_are_asked_before_the_script_is_written | same |
| proof_usd() | new | eleven.py:188 | costguard.py:302 _org_lines (+1) | on; its caller reads VOICE_NEW_TEST_ON TRUE | test_forever_voice::test_one_line_in_his_own_voice_opens_the_new_version_and_he_is_asked_once | same |
| _proof() | new | eleven.py:190 | eleven.py:233 prove_new | on; its caller reads VOICE_NEW_TEST_ON TRUE | test_forever_voice::test_one_line_in_his_own_voice_opens_the_new_version_and_he_is_asked_once | same |
| prove_new() | new | eleven.py:202 | manage.py:1227 learn (+1) | reads VOICE_NEW_TEST_ON TRUE | test_forever_makers::test_the_makers_are_asked_before_the_script_is_written | both sides |
| SYSTEM | changed | facts_watch.py:52 | facts_watch.py:135 classify | data | test_v12_drift::test_a_watching_golden_task_is_sent_its_pictures_and_judged_by_what_it_saw | same |
| TOUCHES | new | facts_watch.py:60 | facts_watch.py:121 _tell (+1) | data | through _tell: test_forever_pages::test_a_change_that_touches_him_is_one_plain_card | same |
| _EARN | new | facts_watch.py:61 | facts_watch.py:94 _near (+3) | data | through _near: test_forever_pages::test_a_change_that_touches_him_is_one_plain_card | same |
| _AI | new | facts_watch.py:62 | facts_watch.py:94 _near (+3) | data | through _near: test_forever_pages::test_a_change_that_touches_him_is_one_plain_card | same |
| _END | new | facts_watch.py:66 | facts_watch.py:86 _touches | data | through _touches: test_forever_pages::test_the_watch_is_told_what_this_channel_makes | same |
| _in_use() | new | facts_watch.py:68 | facts_watch.py:86 _touches (+1) | on; its caller reads PLATFORM_CARD_ON TRUE | test_forever_pages::test_the_watch_is_told_what_this_channel_makes | same |
| _touches() | new | facts_watch.py:79 | facts_watch.py:150 classify | on; its caller reads PLATFORM_CARD_ON TRUE | test_forever_pages::test_the_watch_is_told_what_this_channel_makes | same |
| _tell() | new | facts_watch.py:118 | facts_watch.py:212 _features | on | test_forever_pages::test_a_change_that_touches_him_is_one_plain_card | same |
| classify() | changed | facts_watch.py:130 | facts_watch.py:197 _features | reads PLATFORM_CARD_ON TRUE | test_v12_drift::test_a_page_unread_twice_is_carded_also_when_the_feature_watch_is_on | both sides |
| _features() | changed | facts_watch.py:193 | facts_watch.py:253 run | on; its caller reads FACTS_WATCH_ON TRUE | test_v12_drift::test_a_page_unread_twice_is_carded_also_when_the_feature_watch_is_on | both sides |
| run() | changed | facts_watch.py:219 | drift.py:2059 probe_watch | reads FACTS_WATCH_ON TRUE, FEATURE_WATCH_ON TRUE | test_v12_owner::test_a_policy_pause_the_weekly_check_could_not_report_is_told_by_a_paused_tick | same |
| SHARE_CELLS | changed | governor.py:900 | governor.py:954 share_now | data | test_forever_prices::test_a_moved_price_is_read_again_by_the_months_share | same |
| figure_kind() | new | looks.py:54 | costguard.py:168 _picture_lines (+6) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | both sides |
| plain_kind() | changed | looks.py:62 | costguard.py:170 _picture_lines (+6) | on | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _plain_pick() | new | looks.py:66 | looks.py:64 plain_kind | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| clip_kind() | changed | looks.py:101 | bettertools.py:74 _request (+4) | on | test_beat_22dec::test_the_first_caption_is_on_the_first_frame_and_no_other_caption_moves | same |
| ready() | changed | looks.py:126 | manage.py:1678 stage1_form_d (+2) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | both sides |
| plan_usd() | changed | looks.py:202 | bettertools.py:117 usd_now (+1) | on | test_beat_22dec::test_the_first_looks_are_a_line_of_the_one_cost_model_and_the_money_door_counts_them | both sides |
| usd() | changed | looks.py:208 | bettertools.py:155 worst_inr (+2) | on | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | both sides |
| pic_item() | new | looks.py:214 | costguard.py:168 _picture_lines | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| clip_usd() | changed | looks.py:222 | bettertools.py:117 usd_now (+1) | on | test_beat_22dec::test_the_first_looks_are_a_line_of_the_one_cost_model_and_the_money_door_counts_them | same |
| buyer() | changed | looks.py:349 | shorts2.py:2126 make | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | both sides |
| clip() | changed | looks.py:393 | shorts2.py:2194 make | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | both sides |
| ROLE | new | makers.py:7 | bettertools.py:160 _piece (+11) | data | test_forever_makers::test_the_figures_picture_goes_to_googles_other_picture_model_with_the_sheet | same |
| JOBS | new | makers.py:8 | bettertools.py:240 card (+7) | data | test_tools_better::test_the_whole_test_stays_inside_the_scouts_money_at_the_dearest_prices | same |
| ORDER | new | makers.py:10 | makers.py:70 next_kind | data | through next_kind: test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| CLIP_LEAST_S | new | makers.py:11 | makers.py:69 next_kind | data | through next_kind: test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| TIMES | new | makers.py:12 | makers.py:200 weekly | data | through weekly: test_forever_makers::test_the_steward_reads_the_makers_pages_every_week_and_moves_before_the_last_day | same |
| on() | new | makers.py:18 | makers.py:299 buy (+6) | reads MAKER_NEXT_ON TRUE | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| marks() | new | makers.py:43 | changes.py:264 can_go_back (+4) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| model_of() | new | makers.py:49 | changes.py:264 can_go_back (+9) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| bound() | new | makers.py:56 | bettertools.py:239 card (+5) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| is_gone() | new | makers.py:60 | makers.py:130 _tell (+4) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| next_kind() | new | makers.py:64 | toolwatch.py:171 probe_makers (+2) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | both sides |
| use() | new | makers.py:73 | looks.py:103 clip_kind (+4) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | both sides |
| used() | new | makers.py:80 | bettertools.py:128 find (+10) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| none_left() | new | makers.py:85 | looks.py:135 ready (+1) | on | test_forever_makers::test_with_no_maker_left_the_short_is_not_started_and_he_is_told_what_to_do | same |
| gone() | new | makers.py:106 | toolwatch.py:170 probe_makers (+4) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | both sides |
| _tell() | new | makers.py:128 | makers.py:119 gone | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | both sides |
| _google() | new | makers.py:142 | makers.py:163 there | on | test_forever_makers::test_the_makers_are_asked_before_the_script_is_written | same |
| _page() | new | makers.py:150 | makers.py:166 there | on | test_forever_makers::test_the_makers_are_asked_before_the_script_is_written | same |
| there() | new | makers.py:157 | makers.py:175 look (+1) | on | test_forever_makers::test_the_makers_are_asked_before_the_script_is_written | same |
| look() | new | makers.py:169 | shorts2.py:2745 run (+1) | on | test_forever_makers::test_the_makers_are_asked_before_the_script_is_written | same |
| watch_ids() | new | makers.py:182 | facts_watch.py:73 _in_use (+1) | on; its caller reads MODEL_STEWARD_ON TRUE | test_forever_makers::test_the_steward_reads_the_makers_pages_every_week_and_moves_before_the_last_day | both sides |
| weekly() | new | makers.py:188 | steward.py:330 watch | on; its caller reads MODEL_STEWARD_ON TRUE | test_forever_makers::test_the_steward_reads_the_makers_pages_every_week_and_moves_before_the_last_day | both sides |
| MOVE | new | makers.py:209 | makers.py:255 prices | data | through prices: test_forever_makers::test_the_steward_reads_the_makers_pages_every_week_and_moves_before_the_last_day | same |
| ODD | new | makers.py:210 | pricebook.py:155 _row (+2) | data | through _row: test_tools_prices::test_an_old_price_is_read_again_free_and_only_its_day_moves_when_the_page_says_the_same | same |
| _list() | new | makers.py:212 | makers.py:228 page_price (+2) | on; its caller reads MAKER_PRICES_ON TRUE | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| times() | new | makers.py:218 | looks.py:222 clip_usd (+5) | reads MAKER_PRICES_ON TRUE | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| prices() | new | makers.py:231 | makers.py:205 weekly | reads MAKER_PRICES_ON TRUE | test_forever_makers::test_the_steward_reads_the_makers_pages_every_week_and_moves_before_the_last_day | both sides |
| _tell_price() | new | makers.py:266 | makers.py:261 prices | on; its caller reads MAKER_PRICES_ON TRUE | test_forever_prices::test_a_dearer_clip_goes_into_the_plan_the_door_and_the_books_and_he_is_told_once | same |
| _tell_odd() | new | makers.py:272 | makers.py:253 prices | on; its caller reads MAKER_PRICES_ON TRUE | test_forever_prices::test_a_figure_that_cannot_be_compared_is_never_followed_and_said_once | same |
| _money() | new | makers.py:280 | makers.py:302 buy | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| buy() | new | makers.py:286 | looks.py:364 buyer (+1) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | both sides |
| tick() | changed | manage.py:420 | tools/rehearsal.py:682 run (+2) | reads CASEFILES_ON FALSE, FIRST_COMMENT_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | both sides |
| trend_scout() | changed | manage.py:874 | tools/rehearsal.py:698 run (+1) | reads SMALL_WATCH_ON TRUE | test_v12_owner::test_a_policy_pause_the_weekly_check_could_not_report_is_told_by_a_paused_tick | both sides |
| learn() | changed | manage.py:1031 | tools/rehearsal.py:701 run (+1) | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | both sides |
| refill_bench() | changed | premise.py:308 | tools/rehearsal.py:791 run (+5) | reads PREMISE_BENCH_ON TRUE | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| GONE | new | samplekinds.py:37 | makers.py:306 buy (+3) | data | test_forever_makers::test_a_missing_or_retired_model_is_told_apart_from_any_other_refusal | same |
| _GONE_WORDS | new | samplekinds.py:38 | samplekinds.py:43 _says_gone | data | through _says_gone: test_forever_makers::test_a_missing_or_retired_model_is_told_apart_from_any_other_refusal | same |
| _says_gone() | new | samplekinds.py:40 | samplekinds.py:52 _gone | on | test_forever_makers::test_a_missing_or_retired_model_is_told_apart_from_any_other_refusal | same |
| _gone() | new | samplekinds.py:50 | samplekinds.py:160 _fal (+1) | on | test_forever_makers::test_a_missing_or_retired_model_is_told_apart_from_any_other_refusal | same |
| _fal() | changed | samplekinds.py:153 | samplekinds.py:306 call | on | test_forever_makers::test_a_missing_or_retired_model_is_told_apart_from_any_other_refusal | both sides |
| _gem() | changed | samplekinds.py:188 | samplekinds.py:306 call | on | test_forever_makers::test_a_missing_or_retired_model_is_told_apart_from_any_other_refusal | same |
| SCOUT_AGAIN_H | new | scout.py:127 | scout.py:135 weekly | data | through weekly: test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| weekly() | changed | scout.py:129 | manage.py:609 tick | reads SCOUT_ON TRUE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | both sides |
| buy() | changed | sellers.py:77 | bettertools.py:163 _piece (+1) | on | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | both sides |
| make() | changed | shorts2.py:2099 | shorts2.py:3130 _file_mend (+2) | reads SHORT_GRADE_ON FALSE, SHORT_PICTURE_MEND_ON TRUE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | both sides |
| REFILL_EVERY_D | new | shorts2.py:2637 | shorts2.py:2650 refill_once | data | through refill_once: test_company_short::test_run_draws_the_format_first_and_hands_it_to_the_topic_pick | same |
| refill_once() | new | shorts2.py:2639 | shorts2.py:2730 run | reads BENCH_EMPTY_REFILL_ON TRUE, PREMISE_BENCH_ON TRUE | test_company_short::test_run_draws_the_format_first_and_hands_it_to_the_topic_pick | same |
| run() | changed | shorts2.py:2670 | tools/demo.py:48 run (+4) | reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | both sides |
| KEY | new | silence.py:5 | silence.py:158 tick | data | test_v12_drift::test_a_voice_or_picture_model_switch_is_tested_logged_and_carded | same |
| CLAUDE | new | silence.py:6 | silence.py:11 STOPS (+2) | data | test_v12_b10::test_the_package_holds_current_truth_only_and_nothing_personal | same |
| ITSELF | new | silence.py:7 | silence.py:15 STOPS (+1) | data | test_mend_11dec::test_k3_a_breaker_card_closed_by_itself_is_no_answer_of_his_and_never_clears_the_stop | same |
| STOPS | new | silence.py:8 | silence.py:100 _doors (+1) | data | test_forever_topics::test_nothing_comes_is_no_topic_and_not_asked_again_for_a_week | both sides |
| QUIET_STOPS | new | silence.py:17 | silence.py:70 note_stop | data | through note_stop: test_forever_silence::test_the_makers_job_leaves_its_last_stop_and_the_card_says_it | same |
| _day() | new | silence.py:20 | silence.py:138 text (+1) | on | test_forever_silence::test_four_quiet_days_after_his_resume_are_one_urgent_card | same |
| last_public() | new | silence.py:42 | silence.py:154 tick | on | test_forever_silence::test_four_quiet_days_after_his_resume_are_one_urgent_card | both sides |
| open_slot() | new | silence.py:47 | silence.py:149 tick | reads SHORTS_TRACK_ON TRUE | test_forever_silence::test_four_quiet_days_after_his_resume_are_one_urgent_card | same |
| limit_days() | new | silence.py:53 | silence.py:157 tick | reads SPLIT_ON TRUE | test_forever_silence::test_four_quiet_days_after_his_resume_are_one_urgent_card | same |
| note_stop() | new | silence.py:64 | cli.py:335 main (+1) | on; its caller reads CASEFILES_ON FALSE | test_forever_silence::test_the_makers_job_leaves_its_last_stop_and_the_card_says_it | same |
| _doors() | new | silence.py:74 | silence.py:109 reason | on | test_forever_makers::test_the_card_of_the_silence_names_it | both sides |
| reason() | new | silence.py:103 | silence.py:137 text | on | test_forever_makers::test_the_card_of_the_silence_names_it | both sides |
| text() | new | silence.py:136 | silence.py:160 tick | on | test_forever_silence::test_four_quiet_days_after_his_resume_are_one_urgent_card | same |
| tick() | new | silence.py:143 | manage.py:491 tick | on; its caller reads CASEFILES_ON FALSE | test_forever_silence::test_four_quiet_days_after_his_resume_are_one_urgent_card | same |
| GROW_LOOKS | new | smallwatch.py:161 | smallwatch.py:210 grow | data | test_forever_growers::test_at_most_a_few_a_month_and_never_his_own_channel | same |
| GROW_MAX | new | smallwatch.py:162 | smallwatch.py:210 grow | data | test_forever_growers::test_at_most_a_few_a_month_and_never_his_own_channel | same |
| ADDED_MAX | new | smallwatch.py:163 | smallwatch.py:210 grow | data | through grow: test_af_L7c::test_a_reported_rule_change_asks_him_and_pauses_nothing_until_his_tap | same |
| GROWN_D | new | smallwatch.py:164 | smallwatch.py:250 run | data | through run: test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| DEAD_D | new | smallwatch.py:165 | smallwatch.py:247 run | data | through run: test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| _growing() | new | smallwatch.py:168 | smallwatch.py:199 grow (+1) | reads SMALL_WATCH_GROW_ON TRUE | test_forever_growers::test_the_growing_channel_behind_a_find_joins_and_is_read_daily | same |
| _pairs() | new | smallwatch.py:171 | smallwatch.py:206 grow (+2) | on; its caller reads SMALL_WATCH_ON TRUE | test_forever_growers::test_the_growing_channel_behind_a_find_joins_and_is_read_daily | same |
| _put() | new | smallwatch.py:179 | smallwatch.py:217 grow (+2) | on; its caller reads SMALL_WATCH_ON TRUE | test_forever_growers::test_the_growing_channel_behind_a_find_joins_and_is_read_daily | same |
| _past() | new | smallwatch.py:184 | smallwatch.py:387 purge (+1) | on; its caller reads SMALL_WATCH_ON TRUE | test_forever_growers::test_the_growing_channel_behind_a_find_joins_and_is_read_daily | same |
| _own() | new | smallwatch.py:189 | smallwatch.py:202 grow | on; its caller reads SMALL_WATCH_ON TRUE | test_forever_growers::test_the_growing_channel_behind_a_find_joins_and_is_read_daily | same |
| grow() | new | smallwatch.py:194 | manage.py:923 trend_scout | reads SMALL_WATCH_ON TRUE | test_af_L7c::test_a_reported_rule_change_asks_him_and_pauses_nothing_until_his_tap | same |
| run() | changed | smallwatch.py:221 | manage.py:1104 learn | reads SMALL_WATCH_ON TRUE | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| purge() | changed | smallwatch.py:370 | cli.py:26 research_round (+1) | on; its caller reads SMALL_WATCH_ON TRUE | test_v12_v5_6::test_the_purge_runs_and_is_judged_with_the_observatory_switched_off | both sides |
| watch() | changed | steward.py:303 | manage.py:1226 learn | reads MODEL_STEWARD_ON TRUE, MODEL_UPGRADE_SCOUT_ON TRUE | test_v12_drift::test_a_fal_page_the_steward_cannot_read_is_said_not_passed | both sides |
| discover() | changed | steward.py:387 | steward.py:366 watch | reads MODEL_AUTO_UPGRADE_ON TRUE, MODEL_SCOUT_ON TRUE | test_v12_drift::test_a_fal_page_the_steward_cannot_read_is_said_not_passed | same |
| scout_new() | changed | steward.py:479 | steward.py:426 discover | reads MODEL_AUTO_UPGRADE_ON TRUE | test_v12_drift::test_a_fal_page_the_steward_cannot_read_is_said_not_passed | same |
| tests_on() | new | steward.py:607 | steward.py:414 discover (+2) | reads MODEL_AUTO_UPGRADE_ON TRUE, SHORTS_TRACK_ON TRUE | test_forever_prices::test_no_paid_test_while_every_short_buys_its_clips_from_its_own_cell | same |
| test_candidates() | changed | steward.py:614 | manage.py:1229 learn | on | test_safechange_book::test_no_clip_test_is_paid_for_while_its_winner_could_not_go | both sides |

## tools (desk/tools-22dec) (243 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| PROTECTED | changed | tools/repair.py:12 | builds.py:469 _guarded (+1) | data | test_af_L7b::test_a_detour_to_a_protected_file_and_the_default_never_merge | both sides |
| JOBS | new | bettertools.py:7 | bettertools.py:132 find | data | test_tools_better::test_the_whole_test_stays_inside_the_scouts_money_at_the_dearest_prices | same |
| (NEW_D, AGAIN_D) | new | bettertools.py:8 | bettertools.py:138 find (+1) | data | through find: test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| PAGES_MOST | new | bettertools.py:9 | bettertools.py:128 find | data | through find: test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| MONTH_MOST | new | bettertools.py:10 | costguard.py:305 _org_lines (+1) | data | test_tools_better::test_the_whole_test_stays_inside_the_scouts_money_at_the_dearest_prices | same |
| YOUNG_D | new | bettertools.py:11 | bettertools.py:39 may_start | data | through may_start: test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| LEAST_SIDE | new | bettertools.py:12 | bettertools.py:204 _judged | data | through _judged: test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| MARK | new | bettertools.py:13 | bettertools.py:290 weekly | data | through weekly: test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| SIZES | new | bettertools.py:14 | bettertools.py:82 _request | data | through _request: test_tools_better::test_a_candidates_request_is_built_from_its_own_inputs | same |
| SHOTS | new | bettertools.py:16 | bettertools.py:192 _judged (+2) | data | through _judged: test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| MOVES | new | bettertools.py:19 | bettertools.py:192 _judged (+2) | data | through _judged: test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| on() | new | bettertools.py:22 | bettertools.py:273 weekly | reads BETTER_ON TRUE | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| _book() | new | bettertools.py:24 | bettertools.py:252 put_back (+1) | on | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| _keep() | new | bettertools.py:31 | bettertools.py:252 put_back (+1) | on | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| may_start() | new | bettertools.py:33 | bettertools.py:283 weekly | on | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| page_usd() | new | bettertools.py:44 | pricebook.py:128 figure (+1) | on | test_tools_better::test_a_makers_price_is_the_dearest_word_of_its_own_page_at_our_size | same |
| _words() | new | bettertools.py:57 | bettertools.py:70 _request | on | test_tools_better::test_a_candidates_request_is_built_from_its_own_inputs | same |
| _inputs() | new | bettertools.py:61 | bettertools.py:107 read | on | test_tools_better::test_a_candidates_request_is_built_from_its_own_inputs | same |
| _request() | new | bettertools.py:67 | bettertools.py:107 read | on | test_tools_better::test_a_candidates_request_is_built_from_its_own_inputs | same |
| read() | new | bettertools.py:103 | bettertools.py:142 find | on | test_tools_better::test_a_candidates_request_is_built_from_its_own_inputs | same |
| usd_now() | new | bettertools.py:117 | bettertools.py:133 find (+1) | on | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| _fits() | new | bettertools.py:119 | bettertools.py:144 find | on | test_tools_better::test_a_dearer_maker_must_win_outright_and_fit_the_months_plan | same |
| find() | new | bettertools.py:125 | bettertools.py:281 weekly | on | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| worst_inr() | new | bettertools.py:152 | bettertools.py:145 find (+1) | on | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| _piece() | new | bettertools.py:158 | bettertools.py:195 _judged (+1) | on | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| _eye() | new | bettertools.py:168 | bettertools.py:205 _judged | on | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| _set() | new | bettertools.py:173 | bettertools.py:225 test | on | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| _clip_faults() | new | bettertools.py:178 | bettertools.py:195 _judged | on | test_tools_better::test_an_as_good_clip_maker_is_taken_after_the_clip_checks | same |
| _judged() | new | bettertools.py:189 | bettertools.py:225 test | on | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| test() | new | bettertools.py:208 | bettertools.py:290 weekly | on | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| card() | new | bettertools.py:237 | steward.py:175 switch | on | test_forever_makers::test_a_maker_the_pipeline_took_can_go_back_but_never_to_one_that_is_gone | same |
| take() | new | bettertools.py:243 | bettertools.py:296 weekly | on | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| put_back() | new | bettertools.py:248 | steward.py:592 _answer | on | test_tools_better::test_his_tap_puts_the_old_maker_back_and_the_new_one_is_not_offered_again | same |
| voice() | new | bettertools.py:255 | bettertools.py:277 weekly | on | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | both sides |
| weekly() | new | bettertools.py:270 | manage.py:1229 learn | on | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| SHORT_METRICS | new | brain.py:262 | toolwatch.py:215 probe_yt_numbers (+1) | data | test_tools_watch::test_youtubes_numbers_are_asked_as_the_learner_asks_them | same |
| _short_days() | changed | brain.py:274 | lifetime.py:165 _read (+3) | on | test_v12_owner::test_the_sparse_clock_loses_nothing | same |
| TABS: Tool_Scout | changed | core.py:110 | tools/gen_docs.py:359 _render (+27) | data | test_pr11_growth::test_g3b_at_the_defaults_the_scout_and_the_model_roles_are_byte_for_byte_the_old_ones | same |
| cell SCOUT_CATEGORIES | changed | core.py:1347 | manage.py:1947 tools4_upgrade (+1) | default "image-to-video,text-to-image,image-to-image,text-to-speech" | test_pr11_growth::test_g3b_at_the_defaults_the_scout_and_the_model_roles_are_byte_for_byte_the_old_ones | same |
| cell SHORT_FIGURE_KIND | new | core.py:1506 | steward.py:8 ROLE_SETTINGS (+1) | default "pic_google" | test_tools_better::test_a_taken_maker_whose_row_is_lost_never_stops_a_short | same |
| cell PRICE_READ_ON | new | core.py:2044 | pricebook.py:33 on | default "TRUE" | test_tools_prices::test_every_price_the_money_door_counts_with_has_a_source_and_a_day | same |
| cell PRICE_AGE_D | new | core.py:2045 | pricebook.py:189 probe | default "45" | test_tools_prices::test_every_price_the_money_door_counts_with_has_a_source_and_a_day | same |
| cell PRICE_READ | new | core.py:2046 | pricebook.py:37 _kept (+1) | default "" | test_tools_prices::test_every_price_the_money_door_counts_with_has_a_source_and_a_day | same |
| cell BETTER_ON | new | core.py:2047 | costguard.py:303 _org_lines (+1) | default "TRUE" | test_tools_better::test_nothing_is_paid_when_the_test_is_too_dear_the_door_is_shut_or_the_month_had_its_two | same |
| cell BETTER_TEST_MOST_INR | new | core.py:2048 | costguard.py:305 _org_lines (+1) | default "120" | test_tools_better::test_nothing_is_paid_when_the_test_is_too_dear_the_door_is_shut_or_the_month_had_its_two | same |
| cell BETTER_SEEN | new | core.py:2049 | bettertools.py:26 _book (+1) | default "" | test_tools_better::test_a_dearer_maker_must_win_outright_and_fit_the_months_plan | same |
| cell MAKERS_FOUND | new | core.py:2050 | makers.py:22 found_rows (+1) | default "" | test_tools_better::test_a_taken_maker_whose_row_is_lost_never_stops_a_short | same |
| cell TOOLS4_DONE | new | core.py:2051 | manage.py:1949 tools4_upgrade | default "" | test_tools_better::test_the_scout_reads_pictures_and_voices_and_his_live_cell_follows_once | same |
| cell MAKER_STRIKES | new | core.py:2052 | makers.py:103 _answered | default "" | through _answered: test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| cell FAL_STOP_AT | new | core.py:2053 | steward.py:60 tell_account (+3) | default "" | test_tools_gone::test_an_empty_fal_account_is_one_card_and_the_next_short_is_not_started | same |
| cell FAL_STOP_MIN | new | core.py:2054 | steward.py:109 fal_stopped (+1) | default "60" | through fal_stopped: test_forever_makers::test_the_makers_are_asked_before_the_script_is_written | same |
| _org_lines() | changed | costguard.py:281 | costguard.py:357 lines | reads AUDITOR_ON FALSE, BETTER_ON TRUE | test_forever_voice::test_its_line_in_the_one_cost_model | both sides |
| _B | changed | drift.py:15 | drift.py:81 BOOK | data | test_v12_drift::test_every_outside_host_in_code_has_a_book_row | both sides |
| PROBES: K2 | changed | drift.py:74 | drift.py:81 BOOK | data | test_v12_drift::test_an_undated_key_alarms_once_and_a_readable_one_gets_its_date | same |
| PROBES: K3 | changed | drift.py:74 | drift.py:81 BOOK | data | test_v12_drift::test_an_undated_key_alarms_once_and_a_readable_one_gets_its_date | same |
| PROBES: E1 | new | drift.py:76 | drift.py:81 BOOK | data | test_tools_watch::test_no_row_is_watched_by_nobody | same |
| PROBES | changed | drift.py:71 | drift.py:81 BOOK | data | test_v12_drift::test_every_outside_host_in_code_has_a_book_row | both sides |
| TIERS: K2 | new | drift.py:78 | drift.py:142 alarm (+1) | data | test_v12_drift::test_an_undated_key_alarms_once_and_a_readable_one_gets_its_date | same |
| TIERS: K3 | new | drift.py:78 | drift.py:142 alarm (+1) | data | test_v12_drift::test_an_undated_key_alarms_once_and_a_readable_one_gets_its_date | same |
| TIERS: V8 | new | drift.py:78 | drift.py:142 alarm (+1) | data | test_v12_drift::test_a_graph_version_meta_no_longer_serves_is_seen | same |
| TIERS: V9 | new | drift.py:78 | drift.py:142 alarm (+1) | data | test_v12_drift::test_a_graph_version_meta_no_longer_serves_is_seen | same |
| TIERS: T1 | new | drift.py:78 | drift.py:142 alarm (+1) | data | test_v12_drift::test_a_drift_card_that_cannot_be_written_keeps_its_row_due | same |
| TIERS: E1 | new | drift.py:78 | drift.py:142 alarm (+1) | data | test_tools_watch::test_no_row_is_watched_by_nobody | same |
| TIERS: M2 | new | drift.py:78 | drift.py:142 alarm (+1) | data | test_pr11_growth::test_m2_an_alias_id_revived_after_a_not_found_is_costed_at_the_higher_pro_price_never_less | same |
| TIERS | changed | drift.py:78 | drift.py:142 alarm (+1) | data | through alarm: test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| ALARM_DEFAULTS | changed | drift.py:79 | drift.py:143 alarm | data | through alarm: test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| UNWATCHED_MAX | changed | drift.py:82 | none on the live path: a ratchet the tests read (0 here: every row of the book has a look) | data | test_tools_watch::test_no_row_is_watched_by_nobody | both sides |
| NOT_A_DEPENDENCY | changed | drift.py:85 | none on the live path: the list the tests hold the hosts in the code against | data | test_tools_watch::test_an_address_outside_the_code_folder_needs_a_row_too | same |
| NOT_A_DEPENDENCY_MAX | changed | drift.py:89 | none on the live path: a ratchet the tests read | data | test_v12_drift::test_every_outside_host_in_code_has_a_book_row | same |
| FAKE_DRIFT: V1 | new | fakes.py:1018 | fakes.py:1032 drift_answer | data | test_v12_drift::test_a_refused_api_version_falls_back_once_and_alarms | same |
| FAKE_DRIFT: V3 | new | fakes.py:1018 | fakes.py:1032 drift_answer | data | test_v12_drift::test_the_drift_book_runs_daily_and_weekly_from_the_real_jobs | same |
| FAKE_DRIFT: V8 | new | fakes.py:1018 | fakes.py:1032 drift_answer | data | test_v12_drift::test_a_graph_version_meta_no_longer_serves_is_seen | same |
| FAKE_DRIFT: V9 | new | fakes.py:1019 | fakes.py:1032 drift_answer | data | test_v12_drift::test_a_graph_version_meta_no_longer_serves_is_seen | same |
| FAKE_DRIFT: K2 | new | fakes.py:1019 | fakes.py:1032 drift_answer | data | test_v12_drift::test_an_undated_key_alarms_once_and_a_readable_one_gets_its_date | same |
| FAKE_DRIFT: K3 | new | fakes.py:1019 | fakes.py:1032 drift_answer | data | test_v12_drift::test_an_undated_key_alarms_once_and_a_readable_one_gets_its_date | same |
| FAKE_DRIFT | changed | fakes.py:1017 | fakes.py:1032 drift_answer | data | test_v12_drift::test_the_drift_book_runs_daily_and_weekly_from_the_real_jobs | both sides |
| figure_kind() | changed | looks.py:54 | costguard.py:168 _picture_lines (+6) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| may() | new | looks.py:58 | looks.py:220 _clip_row (+4) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| ready() | changed | looks.py:126 | manage.py:1678 stage1_form_d (+2) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| plan_usd() | changed | looks.py:202 | bettertools.py:117 usd_now (+1) | on | test_beat_22dec::test_the_first_looks_are_a_line_of_the_one_cost_model_and_the_money_door_counts_them | same |
| usd() | changed | looks.py:208 | bettertools.py:155 worst_inr (+2) | on | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _clip_row() | changed | looks.py:218 | costguard.py:189 _hero_line (+2) | on | test_beat_22dec::test_the_first_caption_is_on_the_first_frame_and_no_other_caption_moves | same |
| buyer() | changed | looks.py:349 | shorts2.py:2126 make | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | both sides |
| clip() | changed | looks.py:393 | shorts2.py:2194 make | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| FOUND | new | makers.py:15 | looks.py:60 may (+4) | data | test_tools_better::test_the_taken_maker_is_asked_with_his_sheet_and_booked_at_its_price | same |
| TYPED | new | makers.py:16 | makers.py:76 use | data | through use: test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| found_rows() | new | makers.py:20 | bettertools.py:245 take (+4) | on | test_forever_makers::test_a_maker_the_pipeline_took_can_go_back_but_never_to_one_that_is_gone | same |
| learn() | new | makers.py:26 | bettertools.py:288 weekly (+2) | on | test_forever_makers::test_a_maker_the_pipeline_took_can_go_back_but_never_to_one_that_is_gone | same |
| forget() | new | makers.py:37 | bettertools.py:297 weekly | on | test_forever_makers::test_a_maker_the_pipeline_took_can_go_back_but_never_to_one_that_is_gone | same |
| next_kind() | changed | makers.py:64 | toolwatch.py:171 probe_makers (+2) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| use() | changed | makers.py:73 | looks.py:103 clip_kind (+4) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| SHAPE | new | makers.py:91 | makers.py:307 buy | data | through buy: test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| STRIKES | new | makers.py:92 | makers.py:102 _answered (+1) | data | through _answered: test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| _answered() | new | makers.py:94 | makers.py:297 buy | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| gone() | changed | makers.py:106 | toolwatch.py:170 probe_makers (+4) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | both sides |
| _tell() | changed | makers.py:128 | makers.py:119 gone | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| watch_ids() | changed | makers.py:182 | facts_watch.py:73 _in_use (+1) | on; its caller reads MODEL_STEWARD_ON TRUE | test_forever_makers::test_the_steward_reads_the_makers_pages_every_week_and_moves_before_the_last_day | same |
| page_price() | new | makers.py:225 | pricebook.py:143 put | on | test_tools_prices::test_a_doubled_clip_price_reaches_the_plan_the_door_and_the_books_and_is_not_forgotten_by_the_weekly_list | same |
| prices() | changed | makers.py:231 | makers.py:205 weekly | reads MAKER_PRICES_ON TRUE | test_forever_makers::test_the_steward_reads_the_makers_pages_every_week_and_moves_before_the_last_day | same |
| buy() | changed | makers.py:286 | looks.py:364 buyer (+1) | on | test_forever_makers::test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once | same |
| tick() | changed | manage.py:420 | tools/rehearsal.py:682 run (+2) | reads CASEFILES_ON FALSE, FIRST_COMMENT_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | both sides |
| learn() | changed | manage.py:1031 | tools/rehearsal.py:701 run (+1) | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | both sides |
| tools4_upgrade() | new | manage.py:1943 | manage.py:1140 learn (+1) | on; its caller reads META_ON TRUE | test_v12_owner::test_the_ladder_skip_lets_the_morning_message_pass | same |
| setup() | changed | manage.py:2557 | tools/demo.py:31 own_sheet (+4) | reads META_ON TRUE, PREMISE_BENCH_ON TRUE | test_v12_owner::test_every_row_of_the_table | both sides |
| READ | new | pricebook.py:7 | pricebook.py:60 day_of | data | test_pr11_growth::test_g5_a_live_ladder_tab_without_votes_works_unshifted_and_the_daily_learn_job_adds_the_column_once | same |
| (ANTH, GOOGLE, HUB, FAL) | new | pricebook.py:8 | pricebook.py:16 BOOK (+2) | data | test_tools_prices::test_a_price_row_of_one_model_is_read_again_too | same |
| MAKERS | new | pricebook.py:9 | pricebook.py:170 _tell | data | through _tell: test_tools_prices::test_an_old_price_is_read_again_free_and_only_its_day_moves_when_the_page_says_the_same | same |
| MORE_D | new | pricebook.py:10 | pricebook.py:208 probe | data | through probe: test_tools_prices::test_a_young_price_is_not_read_again | same |
| _U | new | pricebook.py:11 | pricebook.py:16 BOOK (+4) | data | through BOOK: test_tools_prices::test_every_price_the_money_door_counts_with_has_a_source_and_a_day | same |
| STEP | new | pricebook.py:12 | pricebook.py:124 figure (+1) | data | through figure: test_tools_prices::test_an_old_price_is_read_again_free_and_only_its_day_moves_when_the_page_says_the_same | same |
| BOOK: ANTH_SEARCH_USD | new | pricebook.py:16 | pricebook.py:65 book (+1) | data | test_tools_prices::test_every_price_the_money_door_counts_with_has_a_source_and_a_day | same |
| BOOK: PRICE_BATCH_DISCOUNT | new | pricebook.py:16 | pricebook.py:65 book (+1) | data | test_af_L3::test_a_batch_that_never_ends_goes_direct_and_books_the_worst_case_once | same |
| BOOK: PRICE_STILL_PER_MP | new | pricebook.py:19 | pricebook.py:65 book (+1) | data | test_pr11_growth::test_g3b_wider_the_scout_writes_each_lines_price_against_the_price_in_use_and_switches_nothing | same |
| BOOK: PRICE_THUMB_USD | new | pricebook.py:19 | pricebook.py:65 book (+1) | data | test_v85::test_the_b_thumbnail_is_counted_in_every_estimate | same |
| BOOK: PRICE_CLIP_SOUND_USD_S | new | pricebook.py:19 | pricebook.py:65 book (+1) | data | through book: test_tools_prices::test_a_young_price_is_not_read_again | same |
| BOOK: PRICE_KLING_USD | new | pricebook.py:20 | pricebook.py:65 book (+1) | data | test_tools_prices::test_a_doubled_clip_price_reaches_the_plan_the_door_and_the_books_and_is_not_forgotten_by_the_weekly_list | same |
| BOOK: PRICE_LIVING_USD | new | pricebook.py:20 | pricebook.py:65 book (+1) | data | test_tools_prices::test_a_doubled_clip_price_reaches_the_plan_the_door_and_the_books_and_is_not_forgotten_by_the_weekly_list | same |
| BOOK: PRICE_ELEVEN_V4_USD_1K | new | pricebook.py:21 | pricebook.py:65 book (+1) | data | test_tools_prices::test_a_cheaper_page_never_lowers_the_count | same |
| BOOK: PRICE_ELEVEN_TURBO_USD_1K | new | pricebook.py:21 | pricebook.py:65 book (+1) | data | test_m0_kinds::test_bounds_are_never_below_mains_price_cells | same |
| BOOK: PRICE_ELEVEN_SFX_USD_S | new | pricebook.py:22 | pricebook.py:65 book (+1) | data | through book: test_tools_prices::test_a_young_price_is_not_read_again | same |
| BOOK: PRICE_ELEVEN_MUSIC_USD_MIN | new | pricebook.py:22 | pricebook.py:65 book (+1) | data | test_m0_kinds::test_bounds_are_never_below_mains_price_cells | same |
| BOOK: MACHINE_RATES:slim | new | pricebook.py:23 | pricebook.py:65 book (+1) | data | through book: test_tools_prices::test_a_young_price_is_not_read_again | same |
| BOOK: MACHINE_RATES:std | new | pricebook.py:23 | pricebook.py:65 book (+1) | data | through book: test_tools_prices::test_a_young_price_is_not_read_again | same |
| BOOK: pic_plain | new | pricebook.py:24 | pricebook.py:65 book (+1) | data | test_tools_better::test_a_taken_maker_whose_row_is_lost_never_stops_a_short | same |
| BOOK: pic_google | new | pricebook.py:24 | pricebook.py:65 book (+1) | data | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| BOOK: clip_omni_720_3s | new | pricebook.py:24 | pricebook.py:65 book (+1) | data | test_m0_kinds::test_the_table_has_exactly_the_kinds_and_fields_of_r14 | same |
| BOOK | new | pricebook.py:15 | pricebook.py:65 book (+1) | data | test_tools_prices::test_every_price_the_money_door_counts_with_has_a_source_and_a_day | same |
| ASKED: pic_plain | new | pricebook.py:27 | pricebook.py:72 count | data | test_tools_better::test_a_taken_maker_whose_row_is_lost_never_stops_a_short | same |
| ASKED: pic_google | new | pricebook.py:27 | pricebook.py:72 count | data | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| ASKED: clip_omni_720_3s | new | pricebook.py:27 | pricebook.py:72 count | data | test_m0_kinds::test_the_table_has_exactly_the_kinds_and_fields_of_r14 | same |
| ASKED: clip_heygen_768_5s | new | pricebook.py:27 | pricebook.py:72 count | data | test_tools_better::test_an_as_good_clip_maker_is_taken_after_the_clip_checks | same |
| ASKED: clip_h3max_768_3s | new | pricebook.py:27 | pricebook.py:72 count | data | test_tools_watch::test_a_stand_in_that_died_is_known_before_it_is_needed | same |
| ASKED: clip_h3turbo_768_3s | new | pricebook.py:27 | pricebook.py:72 count | data | test_tools_watch::test_a_stand_in_that_died_is_known_before_it_is_needed | same |
| ASKED: clip_h3turbo_768_2s | new | pricebook.py:27 | pricebook.py:72 count | data | test_m0_kinds::test_the_table_has_exactly_the_kinds_and_fields_of_r14 | same |
| ASKED | new | pricebook.py:27 | pricebook.py:72 count | data | test_pr11_growth::test_g5_switch_on_the_second_short_of_the_month_gets_one_fair_ask_and_never_twice | same |
| SAME | new | pricebook.py:28 | none on the live path: names prices that follow another price of the book | data | test_tools_prices::test_every_price_the_money_door_counts_with_has_a_source_and_a_day | same |
| WATCHED | new | pricebook.py:29 | none on the live path: names prices another look reads (O3) | data | test_tools_prices::test_every_price_the_money_door_counts_with_has_a_source_and_a_day | same |
| OURS | new | pricebook.py:30 | none on the live path: names our own estimate, no seller has it | data | test_tools_prices::test_every_price_the_money_door_counts_with_has_a_source_and_a_day | same |
| on() | new | pricebook.py:33 | pricebook.py:187 probe | reads PRICE_READ_ON TRUE | test_tools_prices::test_a_young_price_is_not_read_again | same |
| _kept() | new | pricebook.py:35 | pricebook.py:60 day_of (+1) | on | test_tools_prices::test_every_price_the_money_door_counts_with_has_a_source_and_a_day | same |
| _clips() | new | pricebook.py:41 | pricebook.py:148 _row (+3) | on | test_tools_prices::test_a_young_price_is_not_read_again | same |
| _texts() | new | pricebook.py:46 | pricebook.py:148 _row (+2) | on | test_tools_prices::test_a_young_price_is_not_read_again | same |
| _day() | new | pricebook.py:51 | pricebook.py:57 day_of | on | test_tools_prices::test_a_young_price_is_not_read_again | same |
| day_of() | new | pricebook.py:55 | pricebook.py:198 probe | on | test_tools_prices::test_every_price_the_money_door_counts_with_has_a_source_and_a_day | same |
| book() | new | pricebook.py:62 | pricebook.py:123 figure (+1) | on | test_tools_prices::test_a_young_price_is_not_read_again | same |
| count() | new | pricebook.py:68 | pricebook.py:203 probe (+1) | on | test_tools_prices::test_an_old_price_is_read_again_free_and_only_its_day_moves_when_the_page_says_the_same | same |
| _claude() | new | pricebook.py:76 | pricebook.py:152 _row (+1) | on | test_tools_prices::test_an_old_price_is_read_again_free_and_only_its_day_moves_when_the_page_says_the_same | same |
| _on() | new | pricebook.py:92 | pricebook.py:108 _google | on | test_tools_prices::test_an_old_price_is_read_again_free_and_only_its_day_moves_when_the_page_says_the_same | same |
| _section() | new | pricebook.py:99 | pricebook.py:107 _google (+1) | on | test_tools_prices::test_an_old_price_is_read_again_free_and_only_its_day_moves_when_the_page_says_the_same | same |
| _google() | new | pricebook.py:106 | pricebook.py:152 _row (+1) | on | test_tools_prices::test_an_old_price_is_read_again_free_and_only_its_day_moves_when_the_page_says_the_same | same |
| _second() | new | pricebook.py:110 | pricebook.py:149 _row (+1) | on | test_tools_prices::test_an_old_price_is_read_again_free_and_only_its_day_moves_when_the_page_says_the_same | same |
| _ids() | new | pricebook.py:115 | pricebook.py:133 figure | on | test_tools_prices::test_an_old_price_is_read_again_free_and_only_its_day_moves_when_the_page_says_the_same | same |
| figure() | new | pricebook.py:121 | pricebook.py:203 probe | on | test_tools_prices::test_an_old_price_is_read_again_free_and_only_its_day_moves_when_the_page_says_the_same | same |
| put() | new | pricebook.py:138 | pricebook.py:205 probe | on | test_tools_prices::test_a_dearer_text_model_is_counted_from_that_day_and_he_is_told_once | same |
| _row() | new | pricebook.py:146 | pricebook.py:200 probe | on | test_tools_prices::test_an_old_price_is_read_again_free_and_only_its_day_moves_when_the_page_says_the_same | same |
| _name() | new | pricebook.py:162 | pricebook.py:173 _tell | on | test_tools_prices::test_a_dearer_text_model_is_counted_from_that_day_and_he_is_told_once | same |
| _tell() | new | pricebook.py:167 | pricebook.py:210 probe | on | test_tools_prices::test_an_old_price_is_read_again_free_and_only_its_day_moves_when_the_page_says_the_same | same |
| probe() | new | pricebook.py:183 | drift.py:76 PROBES | on | test_tools_prices::test_a_young_price_is_not_read_again | same |
| add() | new | samplekinds.py:116 | makers.py:30 learn | on | test_forever_makers::test_a_maker_the_pipeline_took_can_go_back_but_never_to_one_that_is_gone | same |
| _purse() | new | samplekinds.py:147 | samplekinds.py:160 _fal | on | test_forever_makers::test_a_missing_or_retired_model_is_told_apart_from_any_other_refusal | same |
| _fal() | changed | samplekinds.py:153 | samplekinds.py:306 call | on | test_forever_makers::test_a_missing_or_retired_model_is_told_apart_from_any_other_refusal | same |
| fal_key() | new | scout.py:27 | toolwatch.py:182 fal_left (+3) | on | test_tools_watch::test_every_maker_and_every_download_is_read_from_the_code_itself | same |
| fal_each() | new | scout.py:29 | scout.py:45 fal_listed (+1) | on | test_tools_watch::test_every_maker_and_every_download_is_read_from_the_code_itself | same |
| fal_listed() | new | scout.py:43 | toolwatch.py:62 _listed (+2) | on | test_tools_watch::test_every_maker_and_every_download_is_read_from_the_code_itself | same |
| fal_status() | changed | scout.py:48 | clips.py:302 preflight (+4) | on; its caller reads SCOUT_ON TRUE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| fal_licence() | changed | scout.py:52 | clips.py:236 refresh (+1) | on | test_safechange_book::test_the_weekly_value_pick_waits_and_a_dead_clip_maker_does_not | same |
| fal_prices() | changed | scout.py:60 | clips.py:236 refresh (+3) | on; its caller reads SCOUT_ON TRUE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| weekly() | changed | scout.py:129 | manage.py:609 tick | reads SCOUT_ON TRUE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| BUSY_WAITS | new | sellers.py:24 | sellers.py:30 _ask | data | test_tools_gone::test_a_busy_seller_is_asked_again_and_the_picture_is_paid_once | same |
| _sleep() | new | sellers.py:25 | sellers.py:35 _ask | on | test_tools_gone (_seller) | same |
| _ask() | new | sellers.py:27 | sellers.py:91 paid | on | test_forever_makers::test_the_sellers_door_says_gone_and_books_nothing | same |
| buy() | changed | sellers.py:77 | bettertools.py:163 _piece (+1) | on | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| paid() | new | sellers.py:87 | steward.py:123 fal_ready (+1) | on | test_forever_makers::test_the_sellers_door_says_gone_and_books_nothing | same |
| BUSY_WHAT | new | shorts2.py:70 | silence.py:115 reason (+1) | data | through reason: test_forever_makers::test_the_card_of_the_silence_names_it | same |
| _voice_wait() | changed | shorts2.py:72 | shorts2.py:2931 run | on; its caller reads SHORT_GRADE_ON FALSE | test_tools_gone::test_a_short_whose_seller_stays_busy_keeps_its_script_and_waits | both sides |
| run() | changed | shorts2.py:2670 | tools/demo.py:48 run (+4) | reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | both sides |
| STOPS: upload_check_unread | new | silence.py:9 | silence.py:100 _doors (+1) | data | test_forever_silence::test_the_makers_job_leaves_its_last_stop_and_the_card_says_it | same |
| STOPS: record | new | silence.py:10 | silence.py:100 _doors (+1) | data | test_beat_22dec::test_the_row_is_on_the_ledger_with_what_was_mended_and_a_broken_reader_never_stops_the_short | same |
| STOPS: time | new | silence.py:11 | silence.py:100 _doors (+1) | data | test_v12_drift::test_three_failures_in_a_row_on_probation_roll_the_model_back | same |
| STOPS: no topic | new | silence.py:12 | silence.py:100 _doors (+1) | data | test_company_short::test_run_draws_the_format_first_and_hands_it_to_the_topic_pick | same |
| STOPS: fal_money | new | silence.py:13 | silence.py:100 _doors (+1) | data | test_tools_gone::test_an_empty_fal_account_is_one_card_and_the_next_short_is_not_started | same |
| STOPS: voice_gone | new | silence.py:14 | silence.py:100 _doors (+1) | data | test_tools_gone::test_a_lost_voice_stops_the_short_before_its_script_with_one_card | same |
| STOPS: busy | new | silence.py:15 | silence.py:100 _doors (+1) | data | test_tools_gone::test_a_short_whose_seller_stays_busy_keeps_its_script_and_waits | same |
| STOPS: voice | new | silence.py:16 | silence.py:100 _doors (+1) | data | test_tools_gone::test_a_lost_voice_stops_the_short_before_its_script_with_one_card | same |
| STOPS | changed | silence.py:8 | silence.py:100 _doors (+1) | data | test_forever_topics::test_nothing_comes_is_no_topic_and_not_asked_again_for_a_week | same |
| _doors() | changed | silence.py:74 | silence.py:109 reason | on | test_forever_makers::test_the_card_of_the_silence_names_it | both sides |
| reason() | changed | silence.py:103 | silence.py:137 text | on | test_forever_makers::test_the_card_of_the_silence_names_it | same |
| ROLE_SETTINGS: hero | new | steward.py:6 | changes.py:262 can_go_back (+11) | data | test_af_L4::test_a_family_version_that_won_its_paid_test_keeps_its_seat_at_the_weekly_pick | same |
| ROLE_SETTINGS: living | new | steward.py:6 | changes.py:262 can_go_back (+11) | data | test_s1e_picks::test_the_living_heygen_rung_is_fals_true_price_never_lower | same |
| ROLE_SETTINGS: still | new | steward.py:7 | changes.py:262 can_go_back (+11) | data | test_af_L3::test_at_the_cap_a_paid_text_call_and_a_paid_picture_send_nothing | same |
| ROLE_SETTINGS: premium | new | steward.py:7 | changes.py:262 can_go_back (+11) | data | test_v101_steward::test_price_rule_blocks_an_expensive_jump | same |
| ROLE_SETTINGS: short_figure | new | steward.py:8 | changes.py:262 can_go_back (+11) | data | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| ROLE_SETTINGS: short_plain | new | steward.py:8 | changes.py:262 can_go_back (+11) | data | test_forever_silence::test_it_is_said_again_weekly_with_the_reason_of_that_day_and_closes_when_a_video_goes_out | same |
| ROLE_SETTINGS: short_clip | new | steward.py:8 | changes.py:262 can_go_back (+11) | data | test_tools_better::test_an_as_good_clip_maker_is_taken_after_the_clip_checks | same |
| ROLE_SETTINGS | changed | steward.py:6 | changes.py:262 can_go_back (+11) | data | test_safechange_log::test_every_setting_of_a_short_and_every_role_has_a_plain_name | same |
| _log() | changed | steward.py:24 | steward.py:680 sanitize (+1) | on | test_safechange_again::test_a_new_clip_makers_refused_short_is_made_by_the_old_maker | both sides |
| tell_account() | changed | steward.py:53 | media.py:20 fal_run (+3) | on | test_safechange_again::test_a_404_of_the_old_model_is_answered_by_the_one_in_use | same |
| account_ok() | changed | steward.py:76 | models.py:1025 ask (+4) | on | test_safechange_again::test_a_404_of_the_old_model_is_answered_by_the_one_in_use | both sides |
| _FAL | new | steward.py:103 | steward.py:109 fal_stopped | data | through fal_stopped: test_forever_makers::test_the_makers_are_asked_before_the_script_is_written | same |
| fal_stopped() | new | steward.py:105 | silence.py:92 _doors (+1) | reads AUTO_RELOAD_ON FALSE | test_forever_makers::test_the_makers_are_asked_before_the_script_is_written | same |
| fal_ready() | new | steward.py:111 | shorts2.py:2740 run (+1) | on | test_forever_makers::test_the_makers_are_asked_before_the_script_is_written | same |
| switch() | changed | steward.py:163 | bettertools.py:252 put_back (+10) | on | test_safechange_again::test_a_new_clip_makers_refused_short_is_made_by_the_old_maker | both sides |
| watch() | changed | steward.py:303 | manage.py:1226 learn | reads MODEL_STEWARD_ON TRUE, MODEL_UPGRADE_SCOUT_ON TRUE | test_v12_drift::test_a_fal_page_the_steward_cannot_read_is_said_not_passed | same |
| _answer() | changed | steward.py:581 | steward.py:605 register | on | test_safechange_upgrades::test_a_newer_voice_never_speaks_by_itself_while_the_one_in_use_is_there | same |
| ROOT | new | toolwatch.py:9 | toolwatch.py:73 actions | data | test_pr11_growth::test_t6_fix_workflow_can_be_started_by_the_tick_and_keeps_its_owner_clause | same |
| GONE | new | toolwatch.py:10 | toolwatch.py:52 _good (+1) | data | test_pr11_growth::test_m2_an_alias_id_revived_after_a_not_found_is_costed_at_the_higher_pro_price_never_less | same |
| TO_DO | new | toolwatch.py:11 | toolwatch.py:176 DEAD_KEY (+6) | data | test_tools_watch::test_a_tool_the_code_replaces_by_itself_asks_him_nothing | same |
| FAL_BILL | new | toolwatch.py:12 | toolwatch.py:182 fal_left | data | through fal_left: test_tools_watch::test_fals_own_balance_sets_the_count_straight_and_an_empty_one_is_one_card | same |
| DOWNLOADS | new | toolwatch.py:13 | toolwatch.py:288 probe_downloads | data | test_tools_watch::test_every_maker_and_every_download_is_read_from_the_code_itself | same |
| Refused.__init__() | new | toolwatch.py:22 | toolwatch.py:60 _listed (raise Refused) | on | test_tools_watch::test_a_lasting_voice_is_never_called_lost_because_the_list_does_not_name_it | same |
| _look() | new | toolwatch.py:24 | toolwatch.py:284 probe_downloads (+10) | on | test_tools_watch::test_every_maker_and_every_download_is_read_from_the_code_itself | same |
| _live() | new | toolwatch.py:31 | toolwatch.py:38 _ask (+1) | on | test_tools_watch::test_the_looks_never_ask_live_in_a_rehearsal_and_carry_no_name | same |
| _ask() | new | toolwatch.py:37 | toolwatch.py:182 fal_left (+9) | on | test_tools_watch::test_the_looks_never_ask_live_in_a_rehearsal_and_carry_no_name | same |
| _head() | new | toolwatch.py:42 | toolwatch.py:288 probe_downloads | on | test_tools_watch::test_the_looks_never_ask_live_in_a_rehearsal_and_carry_no_name | same |
| _sign() | new | toolwatch.py:44 | toolwatch.py:232 probe_drive (+1) | on | test_tools_watch::test_youtubes_numbers_are_asked_as_the_learner_asks_them | same |
| _good() | new | toolwatch.py:49 | toolwatch.py:233 probe_drive (+5) | on | test_tools_watch::test_every_maker_and_every_download_is_read_from_the_code_itself | same |
| _listed() | new | toolwatch.py:55 | toolwatch.py:89 george (+2) | on | test_tools_watch::test_every_maker_and_every_download_is_read_from_the_code_itself | same |
| _alive() | new | toolwatch.py:66 | toolwatch.py:91 george (+2) | on | test_tools_watch::test_every_maker_and_every_download_is_read_from_the_code_itself | same |
| actions() | new | toolwatch.py:70 | toolwatch.py:262 probe_github | on | test_tools_watch::test_every_maker_and_every_download_is_read_from_the_code_itself | same |
| george() | new | toolwatch.py:81 | toolwatch.py:115 probe_george (+1) | on | test_tools_watch::test_a_lasting_voice_is_never_called_lost_because_the_list_does_not_name_it | both sides |
| _lost_words() | new | toolwatch.py:107 | toolwatch.py:117 probe_george (+1) | on | test_tools_gone::test_a_lost_voice_stops_the_short_before_its_script_with_one_card | same |
| probe_george() | new | toolwatch.py:112 | drift.py:76 PROBES | on | test_tools_watch::test_a_lasting_voice_is_never_called_lost_because_the_list_does_not_name_it | same |
| looks_live() | new | toolwatch.py:121 | toolwatch.py:133 voice_lost | on | test_forever_makers::test_the_makers_are_asked_before_the_script_is_written | same |
| tell() | new | toolwatch.py:125 | steward.py:119 fal_ready (+1) | on | test_tools_gone::test_after_the_hold_a_free_look_decides_and_nothing_waits_for_his_tap | same |
| voice_lost() | new | toolwatch.py:130 | shorts2.py:2743 run (+1) | on | test_forever_makers::test_the_makers_are_asked_before_the_script_is_written | same |
| short_waits() | new | toolwatch.py:145 | manage.py:564 tick | on; its caller reads CASEFILES_ON FALSE | test_tools_gone::test_short_waits_asks_the_money_first_then_the_voice | same |
| probe_sounds() | new | toolwatch.py:154 | drift.py:75 PROBES | on | test_tools_watch::test_a_lost_sound_model_is_said_and_costs_no_film | same |
| probe_makers() | new | toolwatch.py:162 | drift.py:76 PROBES | on | test_tools_watch::test_every_maker_and_every_download_is_read_from_the_code_itself | same |
| DEAD_KEY | new | toolwatch.py:176 | steward.py:119 fal_ready (+1) | data | through fal_ready: test_forever_makers::test_the_makers_are_asked_before_the_script_is_written | same |
| fal_left() | new | toolwatch.py:178 | steward.py:118 fal_ready (+1) | on | test_tools_watch::test_fals_own_balance_sets_the_count_straight_and_an_empty_one_is_one_card | same |
| probe_fal_money() | new | toolwatch.py:191 | drift.py:76 PROBES | on | test_tools_watch::test_fals_own_balance_sets_the_count_straight_and_an_empty_one_is_one_card | same |
| probe_yt_numbers() | new | toolwatch.py:209 | drift.py:75 PROBES | on | test_tools_watch::test_youtubes_numbers_are_asked_as_the_learner_asks_them | same |
| probe_drive() | new | toolwatch.py:229 | drift.py:75 PROBES | on | test_tools_watch::test_drive_gmail_and_trends | same |
| probe_gmail() | new | toolwatch.py:241 | drift.py:75 PROBES | on | test_tools_watch::test_drive_gmail_and_trends | same |
| BEHIND | new | toolwatch.py:250 | toolwatch.py:267 probe_github | data | through probe_github: test_tools_watch::test_github_version_and_its_actions | same |
| probe_github() | new | toolwatch.py:253 | drift.py:75 PROBES | on | test_tools_watch::test_github_version_and_its_actions | same |
| probe_trends() | new | toolwatch.py:277 | drift.py:75 PROBES | on | test_tools_watch::test_drive_gmail_and_trends | same |
| probe_downloads() | new | toolwatch.py:285 | drift.py:76 PROBES | on | test_tools_watch::test_the_downloads_of_every_start | same |
| (CARD_PCT, GST) | new | toolwatch.py:296 | toolwatch.py:332 probe_rate | data | through probe_rate: test_tools_watch::test_a_dearer_dollar_is_counted_from_that_day_and_never_a_cheaper_one | same |
| RATES | new | toolwatch.py:297 | toolwatch.py:326 probe_rate | data | through probe_rate: test_tools_watch::test_a_dearer_dollar_is_counted_from_that_day_and_never_a_cheaper_one | same |
| _price_up() | new | toolwatch.py:299 | toolwatch.py:317 _wa_price (+1) | on | test_tools_watch::test_a_dearer_dollar_is_counted_from_that_day_and_never_a_cheaper_one | same |
| _wa_price() | new | toolwatch.py:306 | toolwatch.py:336 probe_rate | on | test_tools_watch::test_a_dearer_dollar_is_counted_from_that_day_and_never_a_cheaper_one | same |
| probe_rate() | new | toolwatch.py:322 | drift.py:75 PROBES | on | test_tools_watch::test_a_dearer_dollar_is_counted_from_that_day_and_never_a_cheaper_one | same |

## outside (desk/outside-22dec) (76 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| .github/workflows/checkup.yml (70 lines) | file | .github/workflows/checkup.yml:1 | GitHub runs it | as its own switches | test_job_imports::test_every_job_imports_only_its_own_pip_line | 4 lines read by hand |
| .github/workflows/repair.yml (1 lines) | file | .github/workflows/repair.yml:7 | GitHub runs it | as its own switches | test_outside_doctor::test_a_doctor_that_crashes_is_heard_by_the_repair_bot | same |
| mission_control/MISSION_CONTROL_BUILD_AND_DEPLOY.md (16 lines) | file | mission_control/MISSION_CONTROL_BUILD_AND_DEPLOY.md:122 | his dashboard page | as its own switches | test_outside_alarm::test_every_key_the_worker_reads_is_in_the_owners_steps | same |
| mission_control/mission_control.html (1 lines) | file | mission_control/mission_control.html:999 | his dashboard page | as its own switches | test_finish_7dec_b::test_14_machine_times_budget_taps_and_the_plan_groups_rows_are_on_the_page | same |
| mission_control/test_worker.mjs (138 lines) | file | mission_control/test_worker.mjs:274 | his dashboard page | as its own switches | test_finish_7dec_b::test_19_the_worker_serves_the_ids_the_jobs_store_a_shorts_too | same |
| mission_control/worker.js (103 lines) | file | mission_control/worker.js:28 | his dashboard page | as its own switches | test_finish_7dec_b::test_19_the_worker_serves_the_ids_the_jobs_store_a_shorts_too | same |
| POLICY_ORDER_HEAD | new | caretaker.py:34 | caretaker.py:53 policy_order | data | through policy_order: test_af_L7c::test_a_reported_rule_change_asks_him_and_pauses_nothing_until_his_tap | same |
| policy_order() | new | caretaker.py:39 | caretaker.py:62 keep_policy_order | on | test_af_L7c::test_a_reported_rule_change_asks_him_and_pauses_nothing_until_his_tap | same |
| _policy_orders() | new | caretaker.py:55 | caretaker.py:77 _policy_answer (+2) | on | test_af_L7c::test_a_reported_rule_change_asks_him_and_pauses_nothing_until_his_tap | same |
| keep_policy_order() | new | caretaker.py:60 | manage.py:953 trend_scout | on; its caller reads SMALL_WATCH_ON TRUE | test_af_L7c::test_a_reported_rule_change_asks_him_and_pauses_nothing_until_his_tap | same |
| policy_order_kept() | new | caretaker.py:64 | manage.py:435 tick | on; its caller reads CASEFILES_ON FALSE | test_outside_rule::test_the_late_card_of_a_check_that_was_cut_offers_it_too_with_the_same_order | same |
| _policy_answer() | changed | caretaker.py:66 | tools/livesim.py:483 resume (+2) | on | test_v12_owner::test_a_policy_pause_the_weekly_check_could_not_report_is_told_by_a_paused_tick | same |
| ROLE | new | checkup.py:7 | costguard.py:308 _org_lines (+3) | data | test_outside_doctor::test_the_look_is_a_growth_extra_and_waits_when_that_money_is_used | same |
| KIND | new | checkup.py:8 | checkup.py:124 _key (+2) | data | through _key: test_outside_doctor::test_the_look_sees_a_fault_that_is_none_and_no_card_is_sent | same |
| (MAX_FAULTS, MAX_GROUPS, MAX_CHARS, MAX_OUT, LIFE_CHARS) | new | checkup.py:9 | checkup.py:179 run | data | through run: test_outside_doctor::test_nothing_came_back_no_call_no_card_one_line_on_his_page | same |
| ROOT | new | checkup.py:10 | checkup.py:82 simulate | data | test_finish_7dec_b::test_11_every_job_that_can_write_a_card_that_asks_carries_the_dashboards_three_lines | same |
| TOOL | new | checkup.py:11 | checkup.py:84 simulate | data | through simulate: test_outside_doctor::test_the_simulated_life_runs_without_a_key_and_its_report_is_read | same |
| ROADS | new | checkup.py:12 | checkup.py:88 simulate | data | through simulate: test_outside_doctor::test_the_simulated_life_runs_without_a_key_and_its_report_is_read | same |
| RANK | new | checkup.py:13 | checkup.py:77 groups | data | through groups: test_outside_doctor::test_a_fault_is_one_group_whatever_its_numbers_and_only_one_that_came_back_is_asked_about | same |
| SYSTEM | new | checkup.py:14 | checkup.py:173 run | data | test_outside_doctor::test_the_prompt_never_grows_past_what_was_priced | same |
| mask() | new | checkup.py:22 | checkup.py:196 _answer (+2) | on; its caller reads CHECKUP_ON TRUE | test_outside_doctor::test_a_fault_is_one_group_whatever_its_numbers_and_only_one_that_came_back_is_asked_about | same |
| _where() | new | checkup.py:33 | checkup.py:66 groups | on | test_outside_doctor::test_a_fault_is_one_group_whatever_its_numbers_and_only_one_that_came_back_is_asked_about | same |
| _span() | new | checkup.py:39 | checkup.py:58 groups (+1) | on; its caller reads CHECKUP_ON TRUE | test_outside_doctor::test_a_fault_is_one_group_whatever_its_numbers_and_only_one_that_came_back_is_asked_about | same |
| _silent() | new | checkup.py:45 | checkup.py:76 groups | on | test_outside_doctor::test_a_fault_is_one_group_whatever_its_numbers_and_only_one_that_came_back_is_asked_about | same |
| groups() | new | checkup.py:55 | checkup.py:160 run | on; its caller reads CHECKUP_ON TRUE | test_outside_doctor::test_a_fault_is_one_group_whatever_its_numbers_and_only_one_that_came_back_is_asked_about | same |
| simulate() | new | checkup.py:82 | cli.py:235 main | on | test_outside_doctor::test_the_simulated_life_runs_without_a_key_and_its_report_is_read | both sides |
| price_inr() | new | checkup.py:100 | costguard.py:308 _org_lines (+1) | on | test_forever_voice::test_its_line_in_the_one_cost_model | same |
| _may_pay() | new | checkup.py:110 | checkup.py:165 run | on; its caller reads CHECKUP_ON TRUE | test_outside_doctor::test_the_look_sees_a_fault_that_is_none_and_no_card_is_sent | same |
| _state() | new | checkup.py:118 | checkup.py:196 _answer (+2) | on; its caller reads CHECKUP_ON TRUE | test_finish_7dec_b::test_13_a_needs_you_row_shows_one_or_two_answers_on_the_row | same |
| _key() | new | checkup.py:124 | checkup.py:142 _card (+1) | on; its caller reads CHECKUP_ON TRUE | test_outside_doctor::test_the_look_sees_a_fault_that_is_none_and_no_card_is_sent | same |
| _day() | new | checkup.py:125 | checkup.py:140 _card (+2) | on; its caller reads CHECKUP_ON TRUE | test_outside_doctor::test_nothing_came_back_no_call_no_card_one_line_on_his_page | same |
| _seen() | new | checkup.py:126 | checkup.py:140 _card (+2) | on; its caller reads CHECKUP_ON TRUE | test_outside_doctor::test_the_look_sees_a_fault_that_is_none_and_no_card_is_sent | same |
| _order() | new | checkup.py:129 | checkup.py:181 run | on; its caller reads CHECKUP_ON TRUE | test_outside_doctor::test_at_most_three_faults_are_named_each_is_one_card_with_build_fix | same |
| _card() | new | checkup.py:137 | checkup.py:181 run | on; its caller reads CHECKUP_ON TRUE | test_outside_doctor::test_at_most_three_faults_are_named_each_is_one_card_with_build_fix | same |
| run() | new | checkup.py:145 | cli.py:240 main | reads CHECKUP_ON TRUE | test_outside_doctor::test_nothing_came_back_no_call_no_card_one_line_on_his_page | same |
| line() | new | checkup.py:188 | dash.py:1275 _videos (+1) | reads CHECKUP_ON TRUE | test_finish_7dec_b::test_13_a_needs_you_row_shows_one_or_two_answers_on_the_row | same |
| _answer() | new | checkup.py:193 | checkup.py:203 register | on | test_outside_doctor::test_build_fix_goes_to_the_repair_bot_with_a_masked_order_and_nothing_is_built_without_it | same |
| register() | new | checkup.py:201 | notify.py:15 _ensure_handlers | on | test_af_L7c::test_a_reported_rule_change_asks_him_and_pauses_nothing_until_his_tap | same |
| main() | changed | cli.py:153 | cli.py:399 <module> | on | test_pr10_machine_time::test_t9_the_tick_writes_how_many_inputs_are_kept | both sides |
| TABS: Features | changed | core.py:178 | tools/gen_docs.py:359 _render (+27) | data | test_stage1c::test_5_a_pages_first_read_is_classified_once_and_its_second_read_is_not | same |
| cell CHECKUP_ON | new | core.py:2062 | checkup.py:151 run (+2) | default "TRUE" | test_outside_doctor::test_off_or_paused_it_reads_and_pays_nothing | same |
| cell CHECKUP_MAX_INR | new | core.py:2063 | checkup.py:113 _may_pay | default "25" | test_outside_doctor::test_one_look_is_at_most_rs_25_whichever_model_of_its_chain_answers | same |
| cell POLICY_ORDER | new | core.py:2064 | caretaker.py:56 _policy_orders (+1) | default "" | test_outside_rule::test_the_order_cell_is_one_of_ours_and_starts_empty | same |
| cell CHECKUP_STATE | new | core.py:2065 | checkup.py:119 _state (+1) | default "" | test_outside_doctor::test_a_break_of_the_simulated_life_may_be_named_as_a_fault | same |
| OVERHEAD | changed | costguard.py:12 | models.py:910 _note_batch (+1) | data | test_outside_doctor::test_the_cost_model_has_its_line | same |
| _org_lines() | changed | costguard.py:281 | costguard.py:357 lines | reads AUDITOR_ON FALSE, BETTER_ON TRUE | test_forever_voice::test_its_line_in_the_one_cost_model | both sides |
| build_snapshot() | changed | dash.py:736 | cli.py:364 main (+3) | reads FACTS_WATCH_ON TRUE, LOCALIZATIONS_ON TRUE | test_pr10_machine_time::test_t11_the_money_tab_carries_the_machine_line | both sides |
| _videos() | changed | dash.py:1250 | dash.py:633 _plain_plan (+1) | on; its caller reads MEASURES_ON TRUE | test_pr10_machine_time::test_t11_the_money_tab_carries_the_machine_line | both sides |
| WORKER_COPY | new | drift.py:1913 | drift.py:1947 probe_tokens | data | through probe_tokens: test_safechange_machine::test_the_weekly_job_really_looks | same |
| probe_tokens() | changed | drift.py:1947 | drift.py:163 (the look of book row K2, called by its name from PROBES, drift.py:74); drift.py:1971 probe_page_key | on | test_safechange_machine::test_the_weekly_job_really_looks | same |
| _h8() | changed | facts_watch.py:24 | facts_watch.py:189 _store_page (+2) | on; its caller reads FACTS_WATCH_ON TRUE | test_v12_drift::test_a_page_unread_twice_is_carded_also_when_the_feature_watch_is_on | same |
| _DISC | new | facts_watch.py:63 | facts_watch.py:94 _near (+2) | data | through _near: test_forever_pages::test_a_change_that_touches_him_is_one_plain_card | same |
| HIS | new | facts_watch.py:64 | org/rnd.py:347 gaps (+1) | data | test_outside_rule::test_the_organisation_never_takes_up_a_rule_on_ai_film_disclosure_or_income_by_itself | same |
| (KEEP_D, KEEP_N) | new | facts_watch.py:65 | facts_watch.py:103 changed_sentences | data | through changed_sentences: test_af_L7c::test_a_reported_rule_change_asks_him_and_pauses_nothing_until_his_tap | same |
| is_rule() | new | facts_watch.py:88 | org/rnd.py:347 gaps (+1) | on; its caller reads PLATFORM_CARD_ON TRUE | test_forever_pages::test_the_watch_is_told_what_this_channel_makes | same |
| _near() | new | facts_watch.py:92 | facts_watch.py:114 changed_sentences (+1) | on; its caller reads PLATFORM_CARD_ON TRUE | test_forever_pages::test_a_change_that_touches_him_is_one_plain_card | same |
| _same() | new | facts_watch.py:96 | facts_watch.py:105 changed_sentences | on | test_outside_rule::test_the_rule_card_offers_build_fix_and_the_order_is_the_pages_changed_sentences | same |
| changed_sentences() | new | facts_watch.py:100 | caretaker.py:47 policy_order | on | test_af_L7c::test_a_reported_rule_change_asks_him_and_pauses_nothing_until_his_tap | same |
| classify() | changed | facts_watch.py:130 | facts_watch.py:197 _features | reads PLATFORM_CARD_ON TRUE | test_v12_drift::test_a_page_unread_twice_is_carded_also_when_the_feature_watch_is_on | same |
| _action() | changed | facts_watch.py:158 | facts_watch.py:205 _features | on | test_v12_drift::test_a_page_unread_twice_is_carded_also_when_the_feature_watch_is_on | same |
| _features() | changed | facts_watch.py:193 | facts_watch.py:253 run | on; its caller reads FACTS_WATCH_ON TRUE | test_v12_drift::test_a_page_unread_twice_is_carded_also_when_the_feature_watch_is_on | same |
| fake_reply() | changed | fakes.py:610 | tools/livesim_film.py:19 words (+6) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| tick() | changed | manage.py:420 | tools/rehearsal.py:682 run (+2) | reads CASEFILES_ON FALSE, FIRST_COMMENT_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | both sides |
| trend_scout() | changed | manage.py:874 | tools/rehearsal.py:698 run (+1) | reads SMALL_WATCH_ON TRUE | test_v12_owner::test_a_policy_pause_the_weekly_check_could_not_report_is_told_by_a_paused_tick | same |
| FIX_BUTTON | new | manage.py:1000 | manage.py:1009 _ask_pause (+1) | data | through _ask_pause: test_af_L7c::test_a_reported_rule_change_asks_him_and_pauses_nothing_until_his_tap | same |
| FIX_WORDS | new | manage.py:1001 | manage.py:1009 _ask_pause (+1) | data | through _ask_pause: test_af_L7c::test_a_reported_rule_change_asks_him_and_pauses_nothing_until_his_tap | same |
| _ask_pause() | changed | manage.py:1003 | manage.py:955 trend_scout | on; its caller reads SMALL_WATCH_ON TRUE | test_af_L7c::test_a_reported_rule_change_asks_him_and_pauses_nothing_until_his_tap | same |
| ROUTES: advisor_checkup | new | models.py:208 | checkup.py:104 price_inr (+2) | data | through run: test_outside_doctor::test_nothing_came_back_no_call_no_card_one_line_on_his_page | same |
| ROUTES | changed | models.py:175 | checkup.py:104 price_inr (+2) | data | test_outside_doctor::test_the_cost_model_has_its_line | both sides |
| _ensure_handlers() | changed | notify.py:13 | tools/gen_docs.py:252 _cards (+6) | on | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| NAMES: monthly_fault | new | notify.py:101 | tools/gen_docs.py:257 _cards (+1) | data | test_v12_owner::test_every_decision_has_a_plain_name | same |
| gaps() | changed | org/rnd.py:273 | org/rnd.py:410 refresh | on | test_v12_v5_6::test_the_purge_runs_and_is_judged_with_the_observatory_switched_off | same |
| TABLE: monthly_fault | new | plain.py:105 | plain.py:137 words | data | test_v12_owner::test_every_decision_has_a_plain_name | same |
| TABLE | changed | plain.py:14 | plain.py:137 words | data | test_beat_22dec::test_the_table_holds_the_rulings_numbers_and_says_which_rows_mend | both sides |
| publics() | new | silence.py:25 | checkup.py:48 _silent (+1) | on | test_forever_silence::test_four_quiet_days_after_his_resume_are_one_urgent_card | same |
| last_public() | changed | silence.py:42 | silence.py:154 tick | on | test_forever_silence::test_four_quiet_days_after_his_resume_are_one_urgent_card | same |

## my own mends of the joins: tools (6 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| voice() | changed | bettertools.py:255 | bettertools.py:277 weekly | on | test_tools_better::test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use | same |
| CLIP_MAKERS | new | changes.py:19 | changes.py:197 read (+1) | data | through read: test_safechange_again::test_the_second_one_is_not_made_a_third_time_and_says_nothing_about_the_new_model | same |
| read() | changed | changes.py:189 | changes.py:295 fall_alone (+1) | on | test_safechange_again::test_the_second_one_is_not_made_a_third_time_and_says_nothing_about_the_new_model | same |
| second_try() | changed | changes.py:233 | shorts2.py:2708 run | reads OLD_MODEL_RETRY_ON TRUE | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| can_go_back() | changed | changes.py:253 | changes.py:237 second_try (+1) | on | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| george() | changed | toolwatch.py:81 | toolwatch.py:115 probe_george (+1) | on | test_tools_watch::test_a_lasting_voice_is_never_called_lost_because_the_list_does_not_name_it | same |

## my own mends: tools' cards (3 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| ROW_REASONS: api_drift | changed | notify.py:203 | notify.py:215 reason | data | test_tools_watch::test_a_tool_whose_loss_stops_the_shorts_really_asks_him | same |
| ROW_REASONS: voice_gone | new | notify.py:205 | notify.py:215 reason | data | test_tools_watch::test_the_card_of_a_lost_voice_says_the_cause_and_the_one_thing_to_do | same |
| ROW_REASONS | changed | notify.py:199 | notify.py:215 reason | data | test_asks_22dec::test_one_kind_two_reasons_is_told_by_the_row | same |

## my own mends: outside's simulated life (2 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| UNTAPPED | new | checkup.py:81 | checkup.py:90 simulate | data | through simulate: test_outside_doctor::test_the_simulated_life_runs_without_a_key_and_its_report_is_read | same |
| simulate() | changed | checkup.py:82 | cli.py:235 main | on | test_outside_doctor::test_the_simulated_life_runs_without_a_key_and_its_report_is_read | same |

## small numbers, second half (G3_NEXT of 23 Dec, point 2; my own code) (26 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| films() | new | lifetime.py:113 | brain.py:108 update_library; breakout.py:130 tested_marks | on | test_tiny_numbers_2::test_the_usual_of_a_winner_is_made_of_tested_shorts_alone | own |
| counts() | new | lifetime.py:127 | brain.py:108 update_library; learning.py:242 windows | reads JUDGED_ON TRUE | test_tiny_numbers_2::test_an_untested_short_is_never_a_flop_of_its_own | own |
| tested_words() | new | lifetime.py:132 | lifetime.py:173 _read | reads JUDGED_ON TRUE | test_tiny_numbers_2::test_a_hundred_views_a_day_are_not_called_a_push_before_youtube_tested_it | own |
| tested_marks() | new | breakout.py:126 | breakout.py:191 hits; breakout.py:235 monitor; breakout.py:252 monitor; shorts2.py:523 _earned | on | test_tiny_numbers_2::test_a_hits_line_is_measured_on_tested_shorts_alone | own |
| monitor() long floor | changed | breakout.py:255 | manage.py:597 tick | BREAKOUT_MIN_VIEWS 2000 | test_tiny_numbers_2::test_a_long_video_takes_off_only_over_the_floor | own |
| HIT_DAYS, _recent_videos(hours) | new | breakout.py:114 | breakout.py:205 monitor | with HIT_VIEWS 20000 | test_tiny_numbers_2::test_a_slow_hit_gets_its_follow_up_up_to_its_fourteenth_day | own |
| line() floor | changed | appetite.py:119 | appetite.py:49 read | reads JUDGED_ON TRUE | test_tiny_numbers_2::test_the_hourly_line_never_falls_under_the_floor | own |
| _untaught() | new | brain.py:91 | brain.py:109 update_library | reads JUDGED_ON TRUE | test_tiny_numbers_2::test_what_the_rejected_films_taught_is_taken_back | own |
| update_library() 60 % | changed | brain.py:136 | brain.py:349 daily | WINNER_ENGAGED_MIN 0.60 | test_tiny_numbers_2::test_proven_needs_the_outside_line_and_not_only_our_own_average | own |
| early() base | changed | learning.py:663 | breakout.py:215 monitor | on | test_tiny_numbers_2::test_twelve_views_beside_four_are_no_early_breakout | own |
| _usual() base | changed | learning.py:192 | learning.py:241 windows | on | test_tiny_numbers_2::test_the_usual_of_a_window_leaves_out_untested_and_rejected_films | own |
| _short_teach() 300 views | changed | learning.py:772 | learning.py:248 windows | RETENTION_MIN_VIEWS 300 | test_tiny_numbers_2::test_a_shorts_lines_are_marked_from_three_hundred_views_on | own |
| served() | new | growth.py:19 | growth.py:29 lessons_for; dash.py:747 panel; manage.py:2541 monthly_brief | reads JUDGE_FROM | test_tiny_numbers_2::test_the_four_lessons_of_november_are_not_served | own |
| long_history() | new | manage.py:2104 | manage.py:1243 learn | on | test_tiny_numbers_2::test_the_usual_of_a_long_video_is_made_of_tested_films | own |
| long_reading() | new | manage.py:2109 | manage.py:1263 learn | on | test_tiny_numbers_2::test_the_learning_job_writes_no_lesson_and_no_credit_from_thirteen_views | own |
| pkg_rescue() history | changed | manage.py:2215 | manage.py:1188 learn | PKG_RESCUE_ON | test_tiny_numbers_2::test_a_long_videos_pace_is_compared_with_tested_films_alone | own |
| _hour_rows() median | changed | manage.py:53 | manage.py:64 _learn_hour | on | test_tiny_numbers_2::test_the_posting_hour_is_not_learned_from_a_handful | own |
| taste_block() | changed | owner_brief.py:140 | room.py:270 run_room | on | test_tiny_numbers_2::test_his_topic_is_proven_by_a_tested_film_alone | own |
| owner_brief.learn() | changed | owner_brief.py:120 | none | FINDING: NO LIVE CALLER, on main neither - nothing ever writes OWNER_TASTE_PROVEN, so taste_block says nothing | test_tiny_numbers_2::test_his_topic_is_proven_by_a_tested_film_alone | own |
| experiment_results() 300 views | changed | community.py:246 | manage.py:1171 learn | on | test_tiny_numbers_2::test_a_country_is_not_said_to_dominate_a_handful_of_views | own |
| winners() | new | shortslab.py:70 | shortslab.py:87 link_pack | off: LINK_PACK_ALL TRUE takes the other road | test_tiny_numbers_2::test_the_resting_readers_ask_it_too | own |
| bonus_of() | new | pilots.py:5 | pilots.py:27 measure | on, asked daily; no pilot is made today | test_tiny_numbers_2::test_the_resting_readers_ask_it_too | own |
| _format_scores() | changed | specials.py:252 | specials.py:262 pick_format | off: old special reels | test_tiny_numbers_2::test_the_resting_readers_ask_it_too | own |
| caretaker tips, craftbook._aired() | changed | caretaker.py:252 | caretaker.py:241 advisor itself, weekly; craftbook.py:199 replay | on (CARD_CALIB_ON TRUE) | through judged and counts; no test of their own names the change | own |
| _topic() first proof (H5) | changed | reproof.py:191 | reproof.py:188 tick | PROOF_SELF_ON | test_topicgate_advice_22dec::test_its_very_first_proof_starts_by_itself | own |
| _th(), nth winner (H11) | new | ladder.py:422 | ladder.py:456 order_followup | on | test_tiny_numbers_2::test_a_second_winner_of_the_month_adds_its_figure | own |

## newer orders 3: group 2 finished (desk/g2join-23dec) (131 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| .github/actions/clock/action.yml (53 lines) | file | .github/actions/clock/action.yml:1 | GitHub runs it | as its own switches | test_look_ahead::test_the_look_holds_no_key_and_asks_what_checks_ask | same |
| .github/workflows/lookahead.yml (90 lines) | file | .github/workflows/lookahead.yml:1 | GitHub runs it | as its own switches | test_look_ahead::test_the_bot_hears_the_look_and_no_word_in_a_tests_name_silences_it | 2 lines read by hand |
| .github/workflows/repair.yml (3 lines) | file | .github/workflows/repair.yml:7 | GitHub runs it | as its own switches | test_look_ahead::test_the_bot_hears_the_look_and_no_word_in_a_tests_name_silences_it | 1 lines read by hand |
| own_sheet() | changed | tools/demo.py:24 | tools/demo.py:44 run | reads LADDER_ON TRUE | test_third_demo::test_the_demos_own_sheet_never_draws_a_whole_story_short | same |
| KEY_SETTINGS | changed | tools/gen_docs.py:11 | tools/gen_docs.py:344 _render | data | through _render: test_asks_22dec::test_the_page_draws_each_optional_tap_on_its_videos_row | same |
| seed_sheet() | changed | tools/livesim.py:461 | tools/livesim.py:489 begin | on | through the life itself: test_livesim::test_the_life_runs_to_its_last_day_and_makes_shorts | same |
| resume() | changed | tools/livesim.py:479 | tools/livesim.py:489 begin | on | through the life itself: test_livesim::test_the_life_runs_to_its_last_day_and_makes_shorts | same |
| install() | changed | tools/livesim_ready.py:18 | tools/livesim_film.py:105 install | on | test_livesim::test_every_stand_in_takes_what_its_real_function_takes | same |
| run() | changed | tools/rehearsal.py:198 | tools/sweep.py:509 one (+1) | reads ATMOSPHERE_ON TRUE, DUTIES_ON TRUE | test_v12_owner::test_the_ladder_skip_lets_the_morning_message_pass | both sides |
| _ahead() | new | tools/repair.py:141 | tools/repair.py:156 main | on | test_pr11_growth::test_t0b_switch_off_the_months_plan_is_byte_for_byte_the_old_one | same |
| main() | changed | tools/repair.py:151 | tools/repair.py:257 <module> | on | test_pr10_machine_time::test_r8_the_api_route_never_repairs_a_file_the_job_itself_runs | both sides |
| TEST_SETTINGS | changed | tools/sweep.py:8 | tools/sweep.py:446 one | data | test_mend_11dec::test_k9_a_short_is_made_told_and_its_memo_waits_with_the_three_cells_as_shipped | same |
| _answer() | changed | allin.py:221 | allin.py:306 register | on | test_v12_owner::test_the_ladder_skip_lets_the_morning_message_pass | same |
| follow() | changed | allin.py:275 | allin.py:214 card | on | test_s1f_visibility::test_after_the_tap_the_cells_follow_a_flip_by_themselves_never_a_typed_figure | same |
| research_round() | changed | cli.py:20 | tools/rehearsal.py:535 run (+2) | on | test_v12_v5_6::test_the_purge_runs_and_is_judged_with_the_observatory_switched_off | same |
| main() | changed | cli.py:153 | cli.py:399 <module> | on | test_pr10_machine_time::test_t9_the_tick_writes_how_many_inputs_are_kept | both sides |
| cell SCENE_FELT_OK | new | core.py:492 | publicdoor.py:398 felt_lock (+7) | default "FALSE" | test_rehearse_22dec::test_no_trial_is_bought_before_he_felt_the_ten_second_scene | same |
| cell TRENDS_OWED | new | core.py:1381 | manage.py:547 tick (+1) | default "" | test_paused_learn_22dec::test_the_trend_scout_a_pause_held_is_started_once_by_the_first_tick_after_his_resume | same |
| cell PRICE_WA_UTILITY_INR | changed | core.py:1850 | toolwatch.py:314 _wa_price (+3) | default "0.14" | test_v12_owner::test_whatsapp_is_counted_and_capped | same |
| cell PRICE_WA_SERVICE_INR | changed | core.py:1851 | toolwatch.py:314 _wa_price (+3) | default "0.14" | test_v12_owner::test_whatsapp_is_counted_and_capped | same |
| cell WAPRICE_FLIPS_DONE | new | core.py:1852 | manage.py:1562 waprice_upgrade | default "" | test_wa_price::test_a_cell_that_holds_one_moves_once | same |
| cell WA_CURRENCY_SEEN | new | core.py:1853 | settle.py:109 currency_settled (+1) | default "" | test_wa_price::test_dollars_are_one_card_by_mail_and_dashboard_and_never_said_twice | same |
| cell WA_MONTHLY_CAP_INR | changed | core.py:1855 | costguard.py:67 owner_messages (+3) | default "100" | test_v12_owner::test_whatsapp_is_counted_and_capped | same |
| owner_messages() | changed | costguard.py:59 | dash.py:694 _owner_money (+2) | on | test_v12_owner::test_a_question_is_marked_answered_only_by_the_road_that_answered_it | same |
| _felt_line() | new | dash.py:231 | dash.py:1276 _videos | on | through _videos: test_pr10_machine_time::test_t11_the_money_tab_carries_the_machine_line | same |
| _videos() | changed | dash.py:1250 | dash.py:633 _plain_plan (+1) | on; its caller reads MEASURES_ON TRUE | test_pr10_machine_time::test_t11_the_money_tab_carries_the_machine_line | both sides |
| probe_search_tool() | changed | drift.py:1768 | drift.py:163 run (called by its name from PROBES, drift.py:71) | on | test_paused_learn_22dec::test_the_weekly_look_at_the_search_tool_waits_for_his_resume_and_is_never_called_blind | same |
| rollover_month() | changed | governor.py:112 | manage.py:612 tick | reads BREAKOUT_FUND_ON TRUE, TREASURY_ON TRUE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| mine_comments() | changed | insights.py:125 | manage.py:1173 learn | reads COMMENT_MINING_ON TRUE | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| ai_drafts() | changed | insights.py:164 | manage.py:1173 learn | reads COMMENT_AI_DRAFTS_ON FALSE | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| order_followup() | changed | ladder.py:424 | breakout.py:194 hits (+2) | on | test_hit_22dec::test_seven_in_all_also_over_the_turn_of_the_month | both sides |
| LOOK_GIVES | new | looks.py:179 | looks.py:186 _fit | data | test_s1d_look::test_the_look_cell_picks_the_style_text | same |
| _fit() | changed | looks.py:181 | looks.py:359 buyer (+1) | on | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| buyer() | changed | looks.py:349 | shorts2.py:2126 make | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | both sides |
| tick() | changed | manage.py:420 | tools/rehearsal.py:682 run (+2) | reads CASEFILES_ON FALSE, FIRST_COMMENT_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | both sides |
| trend_scout() | changed | manage.py:874 | tools/rehearsal.py:698 run (+1) | reads SMALL_WATCH_ON TRUE | test_v12_owner::test_a_policy_pause_the_weekly_check_could_not_report_is_told_by_a_paused_tick | both sides |
| learn() | changed | manage.py:1031 | tools/rehearsal.py:701 run (+1) | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | both sides |
| WAPRICE_CELLS | new | manage.py:1547 | manage.py:1556 waprice_upgrade | data | through waprice_upgrade: test_wa_price::test_a_cell_that_holds_one_moves_once | same |
| (WAPRICE_OLD, WAPRICE_NEW) | new | manage.py:1548 | manage.py:1560 waprice_upgrade | data | through waprice_upgrade: test_wa_price::test_a_cell_that_holds_one_moves_once | same |
| waprice_upgrade() | new | manage.py:1550 | manage.py:1068 learn (+1) | on; its caller reads META_ON TRUE | test_wa_price::test_a_cell_that_holds_one_moves_once | same |
| _top_up() | changed | manage.py:2147 | manage.py:1035 learn | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| _evolve() | changed | manage.py:2378 | manage.py:1295 learn | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| monthly_brief() | changed | manage.py:2533 | tools/rehearsal.py:820 run (+1) | reads MONTHLY_BRIEF_ON FALSE | test_v12_owner::test_a_second_brief_on_one_day_is_its_own_row | both sides |
| setup() | changed | manage.py:2557 | tools/demo.py:31 own_sheet (+4) | reads META_ON TRUE, PREMISE_BENCH_ON TRUE | test_v12_owner::test_every_row_of_the_table | both sides |
| _post() | changed | models.py:548 | models.py:577 _claude (+2) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _gemini() | changed | models.py:732 | drift.py:641 _answers (+9) | on | test_job51_high_detail::test_a_video_call_asks_high_resolution_on_the_high_road_and_low_on_the_low_road | both sides |
| _LEARN_SAID | new | models.py:867 | models.py:877 learn_paused | data | test_paused_learn_22dec (_learn) | same |
| PAUSE_JOBS | new | models.py:868 | models.py:874 learn_paused | data | through learn_paused: test_paused_learn_22dec::test_no_job_that_starts_by_its_own_clock_pays_in_a_pause | same |
| learn_paused() | new | models.py:870 | cli.py:219 main (+17) | on; its caller reads MONTHLY_BRIEF_ON FALSE | through main: test_pr10_machine_time::test_t9_the_tick_writes_how_many_inputs_are_kept | same |
| _learn_door() | new | models.py:880 | models.py:733 _gemini (+4) | on | through _gemini: test_job51_high_detail::test_a_video_call_asks_high_resolution_on_the_high_road_and_low_on_the_low_road | same |
| ask() | changed | models.py:973 | tools/rehearsal.py:526 run (+87) | on; its caller reads TECHNIQUE_INTAKE_ON TRUE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | both sides |
| ask_batch() | changed | models.py:1053 | insights.py:180 ai_drafts (+3) | reads BATCH_ON TRUE | test_v94a::test_batch_failure_falls_back_once_without_recursion | same |
| ask_vision() | changed | models.py:1152 | bakeoff.py:79 judge_pair (+6) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | both sides |
| ask_video() | changed | models.py:1169 | outlier_lab.py:62 run (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | both sides |
| ask_sheet() | changed | models.py:1194 | observatory.py:106 watch | on | test_teacher_watch_22dec::test_a_sheet_watch_asks_for_low_thinking_and_has_room_for_its_answer | both sides |
| ask_watch() | changed | models.py:1244 | org/floor.py:353 session (+2) | on; its caller reads DRAWN_JUDGE_ON TRUE | test_v12_f305::test_the_turned_look_is_of_the_judges_own_chain | same |
| WAITS | changed | notify.py:70 | tools/gen_docs.py:258 _cards (+2) | data | test_face2::test_f8_a_card_with_no_button_closes_after_336_hours | same |
| NAMES: contract_hold | changed | notify.py:85 | tools/gen_docs.py:257 _cards (+1) | data | test_asks_22dec::test_the_reasons_are_the_briefs | same |
| NAMES: floor_hold | changed | notify.py:85 | tools/gen_docs.py:257 _cards (+1) | data | test_asks_22dec::test_the_reasons_are_the_briefs | same |
| NAMES: look_hold | changed | notify.py:85 | tools/gen_docs.py:257 _cards (+1) | data | test_asks_22dec::test_the_reasons_are_the_briefs | same |
| NAMES: special_review | changed | notify.py:85 | tools/gen_docs.py:257 _cards (+1) | data | test_asks_22dec::test_the_reasons_are_the_briefs | same |
| NAMES: hd_blocked | changed | notify.py:85 | tools/gen_docs.py:257 _cards (+1) | data | test_v12_hdgate::test_an_empty_read_makes_nothing_public | same |
| NAMES: door_private | changed | notify.py:85 | tools/gen_docs.py:257 _cards (+1) | data | test_m9_public_door::test_a_film_that_could_not_be_taken_private_is_asked_every_tick_and_told_once | same |
| NAMES: judge_void | changed | notify.py:85 | tools/gen_docs.py:257 _cards (+1) | data | test_asks_22dec::test_the_reasons_are_the_briefs | same |
| NAMES: scene_wait | new | notify.py:85 | tools/gen_docs.py:257 _cards (+1) | data | test_asks_22dec::test_the_reasons_are_the_briefs | same |
| NAMES: wa_currency | new | notify.py:102 | tools/gen_docs.py:257 _cards (+1) | data | test_v12_owner::test_every_decision_has_a_plain_name | same |
| refresh_lunar_dates() | changed | occasions.py:61 | manage.py:1222 learn | on | through learn: test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| run() | changed | org/audit.py:115 | org/audit.py:185 work | reads AUDITOR_ON FALSE | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| _flash_step() | new | org/duties.py:105 | org/duties.py:128 BY_CODE | on | through BY_CODE: test_duties_by_code_23dec::test_the_code_knows_only_duties_that_are_on_the_list | same |
| _weekly_minutes() | new | org/duties.py:116 | org/duties.py:129 BY_CODE | on | through BY_CODE: test_duties_by_code_23dec::test_the_code_knows_only_duties_that_are_on_the_list | same |
| WEEKLY_MOST_MIN | new | org/duties.py:126 | org/duties.py:123 _weekly_minutes | data | test_duties_by_code_23dec::test_the_length_of_the_first_weekly_run_is_read_by_the_code | same |
| BY_CODE | new | org/duties.py:127 | org/duties.py:140 sweep | data | test_duties_by_code_23dec::test_the_code_knows_only_duties_that_are_on_the_list | same |
| sweep() | changed | org/duties.py:131 | manage.py:518 tick | on; its caller reads CASEFILES_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| _google_claimed() | changed | org/finance.py:322 | org/finance.py:469 register | on | through register: test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| optimize() | changed | org/learning.py:1410 | org/learning.py:115 daily | reads OPTIMIZER_ON TRUE | test_paused_learn_22dec::test_the_steps_that_stamp_their_day_or_month_do_not_stamp_it_while_paused | same |
| premortem() | changed | org/risk.py:534 | manage.py:1209 learn | reads PREMORTEM_ON FALSE | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| daily() | changed | org/rnd.py:528 | cli.py:28 research_round | reads RESEARCH_ON TRUE | test_v12_v5_6::test_the_purge_runs_and_is_judged_with_the_observatory_switched_off | same |
| OWNER_ONLY | changed | org/strategy.py:12 | org/council.py:458 _strategy_says (+2) | data | test_m_allin_tap::test_a_session_cannot_write_these_cells | same |
| run() | changed | outlier_lab.py:44 | org/rnd.py:539 daily | reads OBS_LAB_ENDS_ON TRUE, OUTLIER_LAB_ON TRUE | test_v12_v5_6::test_the_labs_daily_call_has_ended_and_the_switch_brings_it_back | same |
| TABLE: wa_currency | new | plain.py:75 | plain.py:137 words | data | test_v12_owner::test_every_decision_has_a_plain_name | same |
| TABLE | changed | plain.py:14 | plain.py:137 words | data | test_beat_22dec::test_the_table_holds_the_rulings_numbers_and_says_which_rows_mend | both sides |
| regenerate_bank() | changed | premise.py:42 | manage.py:1302 learn (+1) | on; its caller reads PREMISE_BANK_ON TRUE | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| FELT_KEY | new | publicdoor.py:348 | publicdoor.py:464 may_start | data | through may_start: test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| FELT_LINE | new | publicdoor.py:349 | dash.py:234 _felt_line (+1) | data | test_rehearse_22dec (his line once, and on the Videos card) | same |
| felt_lock() | new | publicdoor.py:396 | tools/rehearsal.py:213 run (+8) | on | through run: test_v12_owner::test_the_ladder_skip_lets_the_morning_message_pass | same |
| skipped() | changed | publicdoor.py:441 | shorts2.py:2683 run | on; its caller reads SHORT_GRADE_ON FALSE | test_judgetops_22dec::test_with_fewer_than_five_left_no_short_is_started_and_he_gets_one_card | same |
| may_start() | changed | publicdoor.py:447 | tools/livesim_checks.py:19 probe (+8) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | both sides |
| _FACES | new | render.py:79 | render.py:85 face | data | through face: test_rft1_22dec::test_form_ds_writer_is_told_what_his_body_does_and_what_his_face_shows | same |
| face() | new | render.py:81 | shorts2.py:1492 _face (+1) | on; its caller reads LIFE_LAYER_ON FALSE | test_rft1_22dec::test_form_ds_writer_is_told_what_his_body_does_and_what_his_face_shows | same |
| _parallax_v87() | changed | render.py:91 | render.py:264 parallax_segment | on; its caller reads LIFE_LAYER_ON FALSE | through parallax_segment: test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| parallax_segment() | changed | render.py:254 | episode.py:504 Job.rerender_times (+2) | reads LIFE_LAYER_ON FALSE, PARTICLES_ON TRUE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| currency_settled() | new | settle.py:107 | settle.py:114 TESTS | on | through TESTS: test_desk_q1_quiet::test_a_settle_test_that_cannot_look_never_holds_an_alarm_back | same |
| TESTS: wa_currency | new | settle.py:114 | settle.py:133 run (+1) | data | test_v12_owner::test_every_decision_has_a_plain_name | same |
| TESTS: org_watchdog | changed | settle.py:114 | settle.py:133 run (+1) | data | test_desk_q1_quiet::test_the_twelve_alarms_of_21_december_are_not_sent | same |
| TESTS | changed | settle.py:111 | settle.py:133 run (+1) | data | test_desk_q1_quiet::test_a_settle_test_that_cannot_look_never_holds_an_alarm_back | same |
| VIEW_ZOOM | new | shortab.py:370 | shortab.py:396 views | data | test_cuts_22dec::test_a_plan_counts_only_the_cuts_its_file_will_show | same |
| VIEW_SEEN | new | shortab.py:371 | shortab.py:411 cut_seen | data | through cut_seen: test_beat_22dec::test_the_rulings_own_plan_passes_every_row_a_plan_can_answer | same |
| views() | changed | shortab.py:373 | beat.py:109 _first_cut (+3) | on; its caller reads SHORT_MOTION_ON TRUE | test_beat_22dec::test_paced_keeps_the_plan_nearest_1_6_not_the_first_in_pace | same |
| as_still() | new | shortab.py:400 | shorts2.py:2255 _trial_clips (+1) | on; its caller reads SHORT_GRADE_ON FALSE | test_cuts_22dec::test_a_whole_short_is_cut_as_its_plan_says_and_never_stands_still | same |
| cut_seen() | new | shortab.py:408 | shortab.py:443 pace_report | on | test_beat_22dec::test_the_rulings_own_plan_passes_every_row_a_plan_can_answer | same |
| pace_report() | changed | shortab.py:433 | beat.py:38 numbers (+3) | on | test_beat_22dec::test_the_rulings_own_plan_passes_every_row_a_plan_can_answer | same |
| SLATE_TRIES | changed | shorts2.py:619 | shorts2.py:756 _slate_topic | data | test_slate_back_22dec::test_in_no_order_of_ends_is_one_row_started_more_than_five_times | same |
| REFUSED_CHARS | changed | shorts2.py:621 | shorts2.py:730 _refusal | data | test_slate_back_22dec::test_the_newest_verdict_counts_and_the_reason_is_short_plain_and_never_empty | same |
| _slate_alarm() | changed | shorts2.py:653 | shorts2.py:752 _slate_topic (+1) | on | test_slate_back_22dec::test_in_no_order_of_ends_is_one_row_started_more_than_five_times | same |
| NO_FILE_GATE | new | shorts2.py:701 | shorts2.py:706 _file_no | data | test_slate_back_22dec (a film lost for want of a verdict is no no) | same |
| _file_no() | new | shorts2.py:702 | shorts2.py:726 _refusal (+1) | on | through _refusal: test_slate_back_22dec::test_the_words_the_make_stops_with_are_the_words_the_row_is_read_by | same |
| _row_no() | new | shorts2.py:708 | shorts2.py:719 _refused_films (+1) | on | through _refused_films: test_safechange_again::test_a_refused_launch_topic_comes_back_by_its_own_road_and_only_the_model_is_the_old_one | same |
| STILLS_NO | new | shorts2.py:710 | shorts2.py:714 _stills_no (+1) | data | through _stills_no: test_slate_back_22dec::test_the_words_the_make_stops_with_are_the_words_the_row_is_read_by | same |
| _stills_no() | new | shorts2.py:711 | shorts2.py:724 _refusal (+1) | on | test_slate_back_22dec::test_the_words_the_make_stops_with_are_the_words_the_row_is_read_by | same |
| _refused_films() | changed | shorts2.py:716 | contract.py:232 _pictures_alike (+2) | on; its caller reads SHORT_GRADE_ON FALSE | test_safechange_again::test_a_refused_launch_topic_comes_back_by_its_own_road_and_only_the_model_is_the_old_one | same |
| _refusal() | changed | shorts2.py:721 | shorts2.py:764 _slate_topic | on | test_slate_back_22dec::test_the_words_the_make_stops_with_are_the_words_the_row_is_read_by | same |
| _slate_topic() | changed | shorts2.py:732 | shorts2.py:566 pick_topic (+1) | on; its caller reads SHORT_GRADE_ON FALSE | test_m6_picture_stop::test_the_held_short_is_a_lost_place_and_not_made_again | same |
| (HEAD_AT, HEAD_TOP) | new | shorts2.py:1489 | shorts2.py:1499 _aim | data | through _aim: test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _face() | new | shorts2.py:1490 | shorts2.py:1497 _aim (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _aim() | new | shorts2.py:1494 | shorts2.py:1537 _closer (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _sight_still() | changed | shorts2.py:1501 | tools/livesim_ready.py:43 install (+1) | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| CLOSER_STEPS | new | shorts2.py:1509 | shorts2.py:1527 _later_view | data | through _later_view: test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| CLOSER_MARGIN | new | shorts2.py:1510 | shorts2.py:1529 _later_view | data | through _later_view: test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _joint() | new | shorts2.py:1512 | shorts2.py:1528 _later_view | on | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _later_view() | new | shorts2.py:1522 | shorts2.py:2183 make | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _closer() | changed | shorts2.py:1532 | tools/livesim_ready.py:43 install (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _mend_words() | new | shorts2.py:1742 | shorts2.py:1788 _picture_mend (+1) | on; its caller reads SHORT_SIGHTS_ON TRUE | test_beat_22dec::test_the_eyes_own_remakes_are_counted_in_the_same_two_tries | same |
| _picture_mend() | changed | shorts2.py:1748 | shorts2.py:2142 make | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _stills_mend() | changed | shorts2.py:2042 | shorts2.py:2153 make | reads SHORT_SIGHTS_ON TRUE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| make() | changed | shorts2.py:2099 | shorts2.py:3130 _file_mend (+2) | reads SHORT_GRADE_ON FALSE, SHORT_PICTURE_MEND_ON TRUE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | both sides |
| _trial_clips() | changed | shorts2.py:2243 | shorts2.py:2176 make | on; its caller reads SHORT_GRADE_ON FALSE | test_cuts_22dec::test_a_whole_short_is_cut_as_its_plan_says_and_never_stands_still | same |
| _open_retry() | changed | shorts2.py:2344 | shorts2.py:2800 run | reads SHORT_OPEN_RETRY_ON TRUE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| run() | changed | specials.py:347 | cli.py:349 main | reads SPECIALS_ON FALSE, SPECIALS_TOPICAL_ON TRUE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _answer() | changed | specials.py:581 | specials.py:645 register | on | test_partb_to::test_to6_dont_publish_posts_nothing_anywhere_and_the_month_makes_its_count_without_it | same |
| _bill() | changed | wa.py:86 | wa.py:23 _post | on | test_v12_owner::test_a_question_is_marked_answered_only_by_the_road_that_answered_it | same |
| currency_watch() | new | wa.py:610 | manage.py:1203 learn | on | test_wa_price::test_the_daily_job_reads_it_in_a_pause_too | same |

## my own mends of the join: group 2 (5 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| _doors(): his own lock is the first reason | changed | silence.py:77 | silence.py:109 reason | SILENCE alarm on | test_forever_silence::test_his_own_lock_is_the_reason_and_he_is_told_the_cell | own |
| main(): no Go back for Look Ahead | changed | repair.py:152 | repair.yml runs it | on | test_look_ahead::test_a_day_still_to_come_never_offers_to_take_a_change_out_again | own |
| _wa_price(): with the tax, as the cells count | changed | toolwatch.py:312 | toolwatch.py:336 probe_rate | on | test_tools_watch::test_whatsapps_real_price_is_read_from_his_own_account | own |
| lookahead.yml on the named machine and packages | changed | .github/workflows/lookahead.yml | GitHub runs it, the 3rd of each month | on | test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | own |
| seed_items(): the remembered answer belongs to its day | changed | org/palace.py:846 | org/palace.py:1099 health | on | test_v12_palace::test_a_seed_file_read_on_an_earlier_day_is_read_again_on_the_next | own |

## my own mends: what the whole suite found (2 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| TICK_TABS: + "Models" | changed | manage.py:417 | manage.py:423 tick | on | test_job2b_tick::test_an_idle_tick_reads_its_tabs_in_one_request_and_never_reads_a_tab_again_it_did_not_write | own |
| line(): an earlier film by its reading's own id | changed | org/appetite.py:117 | org/appetite.py:49 read | cell APPETITE_ON | test_v12_launch::test_the_appetite_line_fires_once_on_the_plan_s_numbers_and_hour_48_is_the_monitor_s | own |
