# G3_LEDGER - every joined thing, looked up again in the joined code (23 Dec 2026)
Made by code from the branches' own diffs, on `desk/g3online-23dec` at a91e8c5a. One row for each function, constant, cell, table row or file a branch brought or changed.
Not in the rows: tests, papers and docs/CURRENT.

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
| LOOK_GIVES | new | looks.py:164 | looks.py:171 _fit | data | test_s1d_look::test_the_look_cell_picks_the_style_text | same |
| _fit() | changed | looks.py:166 | looks.py:340 buyer (+1) | on | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| buyer() | changed | looks.py:330 | shorts2.py:2111 make | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| parallax_segment() | changed | render.py:242 | episode.py:504 Job.rerender_times (+2) | reads LIFE_LAYER_ON FALSE, PARTICLES_ON TRUE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| VIEW_ZOOM | new | shortab.py:370 | shortab.py:396 views | data | test_cuts_22dec::test_a_plan_counts_only_the_cuts_its_file_will_show | same |
| VIEW_SEEN | new | shortab.py:371 | shortab.py:411 cut_seen | data | through cut_seen: test_beat_22dec::test_the_rulings_own_plan_passes_every_row_a_plan_can_answer | same |
| views() | changed | shortab.py:373 | beat.py:109 _first_cut (+3) | on; its caller reads SHORT_MOTION_ON TRUE | test_beat_22dec::test_paced_keeps_the_plan_nearest_1_6_not_the_first_in_pace | same |
| as_still() | new | shortab.py:400 | shorts2.py:2240 _trial_clips (+1) | on; its caller reads SHORT_GRADE_ON FALSE | test_cuts_22dec::test_a_whole_short_is_cut_as_its_plan_says_and_never_stands_still | same |
| cut_seen() | new | shortab.py:408 | shortab.py:443 pace_report | on | test_beat_22dec::test_the_rulings_own_plan_passes_every_row_a_plan_can_answer | same |
| pace_report() | changed | shortab.py:433 | beat.py:38 numbers (+3) | on | test_beat_22dec::test_the_rulings_own_plan_passes_every_row_a_plan_can_answer | same |
| (HEAD_AT, HEAD_TOP) | new | shorts2.py:1465 | shorts2.py:1484 _aim | data | through _aim: test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _FACES | new | shorts2.py:1466 | shorts2.py:1473 _face | data | through _face: test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _face() | new | shorts2.py:1468 | shorts2.py:1482 _aim (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _aim() | new | shorts2.py:1479 | shorts2.py:1522 _closer (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _sight_still() | changed | shorts2.py:1486 | tools/livesim_ready.py:43 install (+1) | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| CLOSER_STEPS | new | shorts2.py:1494 | shorts2.py:1512 _later_view | data | through _later_view: test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| CLOSER_MARGIN | new | shorts2.py:1495 | shorts2.py:1514 _later_view | data | through _later_view: test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _joint() | new | shorts2.py:1497 | shorts2.py:1513 _later_view | on | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _later_view() | new | shorts2.py:1507 | shorts2.py:2168 make | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _closer() | changed | shorts2.py:1517 | tools/livesim_ready.py:43 install (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _mend_words() | new | shorts2.py:1727 | shorts2.py:1773 _picture_mend (+1) | on; its caller reads SHORT_SIGHTS_ON TRUE | test_beat_22dec::test_the_eyes_own_remakes_are_counted_in_the_same_two_tries | same |
| _picture_mend() | changed | shorts2.py:1733 | shorts2.py:2127 make | on; its caller reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _stills_mend() | changed | shorts2.py:2027 | shorts2.py:2138 make | reads SHORT_SIGHTS_ON TRUE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| make() | changed | shorts2.py:2084 | shorts2.py:3079 _file_mend (+2) | reads SHORT_GRADE_ON FALSE, SHORT_PICTURE_MEND_ON TRUE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | both sides |
| _trial_clips() | changed | shorts2.py:2228 | shorts2.py:2161 make | on; its caller reads SHORT_GRADE_ON FALSE | test_cuts_22dec::test_a_whole_short_is_cut_as_its_plan_says_and_never_stands_still | same |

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
| cold_start() | changed | coldstart.py:17 | premise.py:203 _cold_fresh (+3) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| cold_why() | changed | coldstart.py:33 | coldstart.py:112 cold_tell | on | test_tiny_numbers::test_with_the_running_form_the_opening_reading_changes_the_topic_and_says_so | same |
| mode() | changed | coldstart.py:50 | org/shortseat.py:127 _wps (+3) | on | test_beat_22dec::test_the_hook_cells_carry_the_new_number_and_the_writer_is_told_ten_words | same |
| works() | new | coldstart.py:57 | coldstart.py:88 cold_text (+1) | on | test_tiny_numbers::test_with_the_running_form_the_opening_reading_changes_the_topic_and_says_so | same |
| _opening_words() | changed | coldstart.py:64 | coldstart.py:87 cold_text (+1) | on | test_tiny_numbers::test_with_the_running_form_the_opening_reading_changes_the_topic_and_says_so | same |
| cold_text() | changed | coldstart.py:83 | coldstart.py:118 cold_tell | on | test_tiny_numbers::test_with_the_running_form_the_opening_reading_changes_the_topic_and_says_so | same |
| cold_text_of() | new | coldstart.py:99 | coldstart.py:97 cold_text | on | test_tiny_numbers::test_with_the_running_form_the_opening_reading_changes_the_topic_and_says_so | same |
| cell JUDGED_ON | new | core.py:1028 | dash.py:1166 _verdict (+5) | default "TRUE" | test_tiny_numbers::test_a_film_public_before_the_first_resume_is_old_whatever_it_counts | same |
| cell JUDGE_FROM | new | core.py:1029 | lifetime.py:101 judged (+3) | default "" | test_tiny_numbers::test_a_film_public_before_the_first_resume_is_old_whatever_it_counts | same |
| _verdict() | changed | dash.py:1161 | dash.py:1256 _videos | reads JUDGED_ON TRUE | test_tiny_numbers::test_six_views_beside_four_and_one_is_not_strong | both sides |
| _videos() | changed | dash.py:1243 | dash.py:628 _plain_plan (+1) | on; its caller reads MEASURES_ON TRUE | test_pr10_machine_time::test_t11_the_money_tab_carries_the_machine_line | both sides |
| known() | new | ladder.py:212 | ladder.py:225 _open (+1) | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| judged() | new | ladder.py:216 | org/learning.py:577 _read_pairs (+5) | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| _open() | new | ladder.py:221 | ladder.py:229 candidates (+1) | on | test_tiny_numbers::test_the_old_cave_short_is_not_the_next_long_video_and_one_is_still_made | both sides |
| candidates() | changed | ladder.py:227 | tools/rehearsal.py:420 run (+3) | on | test_tiny_numbers::test_the_old_cave_short_is_not_the_next_long_video_and_one_is_still_made | same |
| gate() | changed | ladder.py:304 | tools/rehearsal.py:301 run (+3) | on | test_v94a::test_preprod_run_saves_an_approved_draft_without_email_and_production_takes_it | same |
| judged() | new | lifetime.py:95 | coldstart.py:27 cold_start (+5) | reads JUDGED_ON TRUE | test_tiny_numbers::test_the_line_is_the_outside_one_and_never_our_own_average | both sides |
| COUNTS | new | lifetime.py:106 | ladder.py:219 judged (+3) | data | through judged: test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| share_ok() | new | lifetime.py:113 | coldstart.py:40 cold_why | reads JUDGED_ON TRUE | test_tiny_numbers::test_the_line_is_the_outside_one_and_never_our_own_average | same |
| keep_from() | new | lifetime.py:117 | manage.py:635 tick | on; its caller reads CASEFILES_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | both sides |
| tick() | changed | manage.py:415 | tools/rehearsal.py:680 run (+2) | reads CASEFILES_ON FALSE, FIRST_COMMENT_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | both sides |
| learn() | changed | manage.py:991 | tools/rehearsal.py:699 run (+1) | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | both sides |
| _read_pairs() | changed | org/learning.py:570 | org/learning.py:633 <module> | on | test_tiny_numbers::test_no_reader_of_the_ladder_leans_on_untested_shorts | same |
| _read_stake() | changed | org/learning.py:674 | org/learning.py:690 READINGS | on | test_tiny_numbers::test_no_reader_of_the_ladder_leans_on_untested_shorts | same |
| family_growth() | changed | org/learning.py:698 | org/learning.py:724 family_lean | on; its caller reads PREMISE_FAMILY_LEAN_ON TRUE | test_m6_picture_stop::test_the_held_short_is_a_lost_place_and_not_made_again | same |
| results() | changed | org/learning.py:1591 | org/learning.py:1649 results_refresh | on | test_tiny_numbers::test_one_view_is_no_best_and_five_of_fourteen_no_worst | both sides |
| short_items() | changed | org/strategy.py:75 | org/risk.py:124 pace_slip (+2) | on | test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| short_arm_items() | changed | org/strategy.py:88 | org/strategy.py:201 _short_arms_target (+1) | on | test_safechange_watch::test_the_daily_job_really_asks_it | same |
| own_results() | changed | seedbook.py:148 | seedbook.py:173 priors | on; its caller reads SEED_ON TRUE | test_tiny_numbers::test_no_reader_of_the_ladder_leans_on_untested_shorts | same |

## models (desk/models-22dec) (117 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| .github/workflows/calibrate.yml (7 lines) | file | .github/workflows/calibrate.yml:4 | GitHub runs it | as its own switches | test_job45_stills_gate::test_the_workflow_runs_the_stills_proof_only_in_its_own_mode_and_never_the_door | same |
| PROTECTED | changed | tools/repair.py:12 | builds.py:441 _guarded (+1) | data | test_reproof::test_the_automatic_repair_never_merges_a_change_to_what_starts_a_paid_proof | both sides |
| REFUSED_WHAT: special.yml | new | builds.py:34 | builds.py:43 _refused | data | test_c2_long_stop::test_a_short_still_starts | same |
| REFUSED_WHAT: claude-build.yml | new | builds.py:34 | builds.py:43 _refused | data | test_af_L7a::test_h1_the_secrets_live_only_in_a_fresh_job_that_checks_out_main | same |
| REFUSED_WHAT: fix.yml | new | builds.py:35 | builds.py:43 _refused | data | test_long_l6::test_the_long_videos_font_step_retries_and_its_fonts_are_cached | both sides |
| REFUSED_WHAT: sheets.yml | new | builds.py:35 | builds.py:43 _refused | data | test_review1_b::test_b10_the_sheets_job_carries_the_google_key_its_pictures_are_drawn_with | both sides |
| REFUSED_WHAT: preview.yml | new | builds.py:35 | builds.py:43 _refused | data | test_duet_settled_rows::test_gap_c2b_portraits_approved_by_the_email_link_leave_every_face | both sides |
| REFUSED_WHAT: checks.yml | new | builds.py:35 | builds.py:43 _refused | data | test_long_l6::test_the_long_videos_font_step_retries_and_its_fonts_are_cached | both sides |
| REFUSED_WHAT: calibrate.yml | new | builds.py:35 | builds.py:43 _refused | data | test_job45_stills_gate::test_the_workflow_runs_the_stills_proof_only_in_its_own_mode_and_never_the_door | both sides |
| REFUSED_WHAT | changed | builds.py:34 | builds.py:43 _refused | data | through _refused: test_partb_to::test_to2_a_start_github_refuses_is_one_alarm_that_leaves_when_github_accepts | both sides |
| cell FABLE_PRICE_DONE | new | core.py:1044 | manage.py:1711 fable_price | default "" | through fable_price: test_models_22dec::test_fables_price_is_the_makers_own | same |
| cell GEM_TIER_ALIASES | changed | core.py:1331 | drift.py:291 tier_alias | default "" | test_pr11_growth::test_g3b_at_the_defaults_the_scout_and_the_model_roles_are_byte_for_byte_the_old_ones | same |
| cell PRICE_FABLE_IN | changed | core.py:1382 | manage.py:1703 FABLE_PRICES | default "8" | test_models_22dec::test_fables_price_is_the_makers_own | same |
| cell PRICE_FABLE_OUT | changed | core.py:1382 | models.py:306 _family_prices (the cell's name is built from the family there), models.py:309 prices | default "40" | test_models_22dec::test_fables_price_is_the_makers_own | same |
| cell PRICE_FABLE_CACHE_READ | changed | core.py:1389 | models.py:306 _family_prices (name built there), models.py:309 prices | default "0.025" | no test names this cell; test_models_22dec::test_fables_price_is_the_makers_own reads its two neighbours | same |
| cell STILLS_PROOF_MOST_INR | changed | core.py:1542 | manage.py:1509 stillscap_upgrade (+5) | default "100" | test_job45_stills_gate::test_the_proof_set_is_the_desks | both sides |
| cell PROOF_SELF_ON | new | core.py:1854 | reproof.py:22 on | default "TRUE" | test_reproof::test_switched_off_the_pipeline_starts_no_proof | same |
| cell PROOF_AFTER_SHORTS | new | core.py:1855 | reproof.py:167 may_upgrade | default "5" | through may_upgrade: tests/test_reproof.py | same |
| cell TEXT_MAX_PRICE_RATIO | changed | core.py:1856 | drift.py:425 dearer | default "1.0" | test_v12_drift::test_drift_cells_exist_with_safe_defaults | same |
| cell TEXT_CANARY_CAP_INR | changed | core.py:1857 | drift.py:898 _price_card (+4) | default "150" | test_models_22dec::test_a_test_that_fits_its_cap_is_made_whole_as_before | same |
| DEFAULTS['STILLSCAP110_DONE'] | new | NOT TAKEN, on purpose | stands instead: STILLSCAP100_DONE core.py:1873, read by stillsproof.py:255 bounds_up | the papers: Rs 100, not 110 | test_judgetops_22dec / test_reproof (bounds_up) | FINDING 1 |
| discover() | changed | drift.py:357 | models.py:29 discover_models (+1) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | both sides |
| NEW_LINE | changed | drift.py:389 | drift.py:419 _first_seen (+1) | data | test_names_22dec::test_a_newer_picture_or_voice_with_its_kind_in_the_name_and_no_known_tier_is_seen_too | same |
| _new_line() | changed | drift.py:391 | drift.py:378 discover | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | both sides |
| TIER_ORDER | new | drift.py:404 | drift.py:451 _offer | data | through _offer: test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| NOT_TEXT | new | drift.py:405 | drift.py:456 _offer | data | through _offer: test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| price_roles() | new | drift.py:407 | drift.py:464 _offer | on | test_models_22dec::test_the_role_follows_the_price_beside_the_models_in_use | same |
| _first_seen() | new | drift.py:417 | drift.py:438 candidates | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _day_of() | new | drift.py:421 | drift.py:438 candidates | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| dearer() | new | drift.py:423 | drift.py:897 _price_card (+2) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| candidates() | new | drift.py:427 | drift.py:465 _offer | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _offer() | new | drift.py:447 | reproof.py:250 _others (+1) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | both sides |
| hold() | changed | drift.py:541 | models.py:62 discover_models (+3) | on; its caller reads DRIFT_ON TRUE | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _fell() | changed | drift.py:564 | drift.py:1478 roll_back (+1) | on | test_models_22dec::test_a_model_the_role_has_left_never_comes_back_as_newer | same |
| propose() | changed | drift.py:575 | models.py:69 discover_models | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _price_card() | changed | drift.py:891 | drift.py:1084 find_price | on | test_models_22dec::test_the_price_message_says_the_rule_and_offers_no_button_nobody_reads | same |
| PRICE_PAGES | new | drift.py:927 | drift.py:935 _page (+1) | data | through _page: test_v12_drift::test_a_preview_is_never_switched_to_without_his_word | same |
| _PAGES | new | drift.py:928 | drift.py:937 _page | data | through _page: test_v12_drift::test_a_preview_is_never_switched_to_without_his_word | same |
| _page() | new | drift.py:930 | drift.py:458 _offer (+2) | on | test_v12_drift::test_a_preview_is_never_switched_to_without_his_word | same |
| _dated() | new | drift.py:939 | drift.py:978 _google_price | on | test_models_22dec::test_the_makers_own_page_prices_a_model_for_free | same |
| _google_price() | new | drift.py:973 | drift.py:999 page_price | on | test_models_22dec::test_the_makers_own_page_prices_a_model_for_free | both sides |
| _claude_price() | new | drift.py:986 | drift.py:999 page_price | on | test_models_22dec::test_claudes_own_page_prices_a_model_with_its_cache_shares | same |
| page_price() | new | drift.py:996 | drift.py:1004 free_price | on | test_models_22dec::test_the_makers_own_page_prices_a_model_for_free | same |
| free_price() | new | drift.py:1001 | reproof.py:201 _topic (+5) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | both sides |
| find_price() | changed | drift.py:1059 | drift.py:1610 advance | on; its caller reads DRIFT_ON TRUE | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| canary_verdict() | changed | drift.py:1210 | drift.py:1619 advance (+5) | on | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| _bar() | new | drift.py:1225 | drift.py:1233 better (+1) | on | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| better() | new | drift.py:1230 | drift.py:1442 _too_dear (+1) | on | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| _tests_of() | new | drift.py:1236 | drift.py:1619 advance (+1) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _line_role() | new | drift.py:1263 | drift.py:1278 extra_month_inr | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| extra_month_inr() | new | drift.py:1270 | changes.py:119 text_inr (+2) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| plan_holds() | new | drift.py:1287 | drift.py:1443 _too_dear (+1) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _call_inr() | new | drift.py:1294 | drift.py:1334 _short_test (+1) | on | test_models_22dec::test_the_newer_opus_and_sonnet_are_offered_and_priced_by_the_next_weekly_look | same |
| canary_tasks() | new | drift.py:1302 | drift.py:1395 canary (+1) | on; its caller reads TEXT_CANARY_ON TRUE | test_models_22dec::test_the_newer_opus_and_sonnet_are_offered_and_priced_by_the_next_weekly_look | same |
| _purse() | new | drift.py:1313 | drift.py:1327 _short_test | on | test_models_22dec::test_a_test_too_dear_for_its_cap_is_made_on_the_two_shortest_tasks_and_every_look_must_be_won | same |
| _short_test() | new | drift.py:1323 | drift.py:1395 canary | on | test_models_22dec::test_a_test_too_dear_for_its_cap_is_made_on_the_two_shortest_tasks_and_every_look_must_be_won | same |
| canary_allowed() | changed | drift.py:1362 | drift.py:1392 canary (+1) | reads TEXT_CANARY_ON TRUE | test_models_22dec::test_the_newer_opus_and_sonnet_are_offered_and_priced_by_the_next_weekly_look | same |
| canary() | changed | drift.py:1384 | drift.py:1620 advance | on; its caller reads DRIFT_ON TRUE | test_models_22dec::test_a_test_too_dear_for_its_cap_is_made_on_the_two_shortest_tasks_and_every_look_must_be_won | same |
| decide() | changed | drift.py:1428 | drift.py:1621 advance | on; its caller reads DRIFT_ON TRUE | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| _too_dear() | new | drift.py:1438 | drift.py:1431 decide | on | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| switch_text() | changed | drift.py:1446 | reproof.py:240 _gone (+6) | on | test_models_22dec::test_a_model_the_role_has_left_never_comes_back_as_newer | both sides |
| roll_back() | changed | drift.py:1467 | changes.py:280 take_back (+3) | on; its caller reads DRIFT_ON TRUE | test_reproof::test_his_go_back_brings_the_older_model_and_its_own_proof_back | both sides |
| advance() | changed | drift.py:1590 | drift.py:142 run | reads DRIFT_ON TRUE | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | both sides |
| LOOK_AT | new | filmjudge.py:60 | filmjudge.py:392 _look_inr | data | through _look_inr: test_beat_22dec::test_the_first_looks_are_a_line_of_the_one_cost_model_and_the_money_door_counts_them | same |
| _look_inr() | changed | filmjudge.py:388 | costguard.py:388 lines (+4) | on | test_beat_22dec::test_the_first_looks_are_a_line_of_the_one_cost_model_and_the_money_door_counts_them | same |
| write_row() | changed | filmjudge.py:735 | filmjudge.py:996 _paid_run (+1) | on | test_judgetops_22dec::test_the_proof_leaves_a_gone_pair_out_says_so_and_still_passes | same |
| _tell() | changed | filmjudge.py:809 | filmjudge.py:1000 _tell_ret | on | test_judgetops_22dec::test_the_proof_leaves_a_gone_pair_out_says_so_and_still_passes | same |
| tick() | changed | manage.py:415 | tools/rehearsal.py:680 run (+2) | reads CASEFILES_ON FALSE, FIRST_COMMENT_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | both sides |
| learn() | changed | manage.py:991 | tools/rehearsal.py:699 run (+1) | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | both sides |
| FABLE_PRICES | new | manage.py:1703 | manage.py:1709 fable_price | data | through fable_price: test_models_22dec::test_fables_price_is_the_makers_own | same |
| fable_price() | new | manage.py:1705 | manage.py:1069 learn (+1) | on; its caller reads META_ON TRUE | test_models_22dec::test_fables_price_is_the_makers_own | same |
| setup() | changed | manage.py:2461 | tools/demo.py:31 own_sheet (+4) | reads META_ON TRUE, PREMISE_BENCH_ON TRUE | test_v12_owner::test_every_row_of_the_table | both sides |
| discover_models() | changed | models.py:18 | cli.py:294 main (+6) | on | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
| PROVING | new | models.py:83 | reproof.py:50 _as (+4) | data | test_reproof::test_his_own_start_runs_in_a_pause_as_ever | same |
| proving() | new | models.py:85 | filmjudge.py:813 _tell (+5) | on | test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | same |
| model() | changed | models.py:86 | anim.py:134 gemini_image (+25) | on | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | both sides |
| _suspect() | new | models.py:694 | models.py:757 _gemini | on | test_reproof::test_a_look_that_meets_not_found_sets_the_replacement_going | same |
| _gemini() | changed | models.py:730 | drift.py:631 _answers (+9) | on | test_job51_high_detail::test_a_video_call_asks_high_resolution_on_the_high_road_and_low_on_the_low_road | both sides |
| CAND | new | reproof.py:13 | topicgate.py:211 rows_of (+2) | data | through rows_of: test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
| WF | new | reproof.py:14 | reproof.py:265 _start | data | through _start: test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| LOST_H | new | reproof.py:15 | reproof.py:103 asked | data | through asked: test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| ASK_AGAIN_H | new | reproof.py:16 | reproof.py:230 _gone (+1) | data | through _gone: test_reproof::test_a_judge_its_maker_retires_is_replaced_and_its_proof_started_once | same |
| JUST_SENT_MIN | new | reproof.py:17 | reproof.py:261 _start | data | through _start: test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| TRIES | new | reproof.py:18 | reproof.py:234 _gone | data | through _gone: test_reproof::test_a_judge_its_maker_retires_is_replaced_and_its_proof_started_once | same |
| AGAIN_DAYS | new | reproof.py:19 | reproof.py:241 _gone (+1) | data | through _gone: test_reproof::test_a_judge_its_maker_retires_is_replaced_and_its_proof_started_once | same |
| on() | new | reproof.py:22 | drift.py:572 _fell (+2) | reads DRIFT_ON TRUE, PROOF_SELF_ON TRUE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| begin() | new | reproof.py:26 | filmjudge.py:1264 <module> (+2) | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | both sides |
| _as() | new | reproof.py:47 | reproof.py:102 asked (+1) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| _rows_for() | new | reproof.py:56 | reproof.py:102 asked (+1) | on | test_models_22dec::test_a_model_the_role_has_left_never_comes_back_as_newer | same |
| _version() | new | reproof.py:63 | reproof.py:102 asked (+1) | on | test_models_22dec::test_a_model_the_role_has_left_never_comes_back_as_newer | same |
| _good() | new | reproof.py:68 | reproof.py:106 asked (+1) | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| _topic_ok() | new | reproof.py:74 | reproof.py:106 asked | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | both sides |
| _starts() | new | reproof.py:83 | reproof.py:231 _gone (+4) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| _open_start() | new | reproof.py:95 | reproof.py:101 asked (+1) | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| asked() | new | reproof.py:98 | reproof.py:227 _gone (+1) | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| carry() | new | reproof.py:111 | drift.py:1478 roll_back (+2) | on | test_models_22dec::test_a_model_the_role_has_left_never_comes_back_as_newer | same |
| fits() | new | reproof.py:127 | reproof.py:231 _gone (+1) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | both sides |
| bound() | new | reproof.py:144 | reproof.py:279 _card (+3) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| money_says() | new | reproof.py:150 | reproof.py:259 _start (+1) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| may_upgrade() | new | reproof.py:159 | drift.py:548 hold (+1) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| tick() | new | reproof.py:173 | manage.py:571 tick | on; its caller reads CASEFILES_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | both sides |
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
| PROTECTED | changed | tools/repair.py:12 | builds.py:441 _guarded (+1) | data | test_reproof::test_the_automatic_repair_never_merges_a_change_to_what_starts_a_paid_proof | both sides |
| cell STILLS_PROOF_MOST_INR | changed | core.py:1542 | manage.py:1509 stillscap_upgrade (+5) | default "100" | test_job45_stills_gate::test_the_proof_set_is_the_desks | same |
| cell JUDGE_TOPS_ON | new | core.py:1852 | judgetops.py:14 on | default "TRUE" | test_judgetops_22dec::test_the_cell_switches_it_off | same |
| cell JUDGE_TOPS_STATE | new | core.py:1853 | judgetops.py:24 _state (+1) | default "{}" | test_judgetops_22dec::test_a_read_that_failed_changes_nothing | same |
| cell STILLSCAP100_DONE | new | core.py:1873 | stillsproof.py:256 bounds_up | default "" | test_stillsbound_22dec::test_the_bound_is_100_and_nothing_else_was_raised | same |
| lines() | changed | costguard.py:340 | tools/gen_docs.py:377 _render (+28) | reads CAMERA_PATH_ON TRUE, DRAWN_EST_BY_ARM_ON TRUE | test_beat_22dec::test_the_first_caption_is_on_the_first_frame_and_no_other_caption_moves | both sides |
| whatifs/data/judge_spares.json (12 lines) | file | whatifs/data/judge_spares.json:1 | judgetops.py:18 spares | as its own switches | tests/test_judgetops_22dec.py (reads the file itself) | same |
| AV_KNOWN | new | drift.py:193 | drift.py:313 gemini_roles | data | through gemini_roles: test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| gemini_roles() | changed | drift.py:296 | drift.py:370 discover | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| discover() | changed | drift.py:357 | models.py:29 discover_models (+1) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _new_line() | changed | drift.py:391 | drift.py:378 discover | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _offer() | changed | drift.py:447 | reproof.py:250 _others (+1) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| AV_KINDS | new | drift.py:470 | drift.py:479 _offer_av | data | through _offer_av: test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _offer_av() | new | drift.py:472 | drift.py:384 discover | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| PROOFS | changed | drift.py:519 | changes.py:256 can_go_back (+12) | data | test_topicgate_advice_22dec::test_it_is_one_of_the_proofs_and_holds_no_model_by_itself | same |
| proofs_on() | changed | drift.py:522 | models.py:61 discover_models (+8) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| _proof_inr() | changed | drift.py:537 | reproof.py:147 bound (+2) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| mechanical_only() | changed | drift.py:761 | drift.py:582 propose | on | test_names_22dec::test_a_picture_model_of_an_unknown_family_gets_one_card_and_no_text_test | same |
| _av_price() | new | drift.py:790 | drift.py:785 mechanical_only | on | test_names_22dec::test_a_picture_model_of_an_unknown_family_gets_one_card_and_no_text_test | same |
| answer_new() | changed | drift.py:794 | steward.py:550 _answer | on | test_names_22dec::test_a_picture_model_of_an_unknown_family_gets_one_card_and_no_text_test | both sides |
| _google_cells() | new | drift.py:950 | drift.py:974 _google_price (+1) | on | test_models_22dec::test_the_makers_own_page_prices_a_model_for_free | same |
| kind_of() | new | drift.py:962 | drift.py:974 _google_price (+2) | on | test_models_22dec::test_the_makers_own_page_prices_a_model_for_free | same |
| _google_price() | changed | drift.py:973 | drift.py:999 page_price | on | test_models_22dec::test_the_makers_own_page_prices_a_model_for_free | same |
| free_price() | changed | drift.py:1001 | reproof.py:201 _topic (+5) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| calibrate() | changed | filmjudge.py:831 | filmjudge.py:1138 _cli | on | test_judgetops_22dec::test_the_proof_leaves_a_gone_pair_out_says_so_and_still_passes | same |
| _paid_run() | changed | filmjudge.py:862 | filmjudge.py:857 calibrate | on | test_judgetops_22dec::test_the_proof_leaves_a_gone_pair_out_says_so_and_still_passes | same |
| film_verdict() | changed | filmjudge.py:1150 | publicdoor.py:523 _judge | on | test_job45_stills_gate::test_a_short_whose_stills_answer_failed_cannot_pass_and_buys_no_look | same |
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
| weekly() | new | judgetops.py:64 | manage.py:534 tick | on; its caller reads CASEFILES_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| _tell() | new | judgetops.py:73 | judgetops.py:61 look | on | test_job45_stills_gate::test_film_verdict_stops_the_pair_looks_and_a_void_one_is_still_a_try | same |
| usable() | new | judgetops.py:87 | filmjudge.py:1196 film_verdict (+3) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| instead() | new | judgetops.py:98 | filmjudge.py:1217 film_verdict | on | test_job45_stills_gate::test_film_verdict_stops_the_pair_looks_and_a_void_one_is_still_a_try | same |
| for_proof() | new | judgetops.py:105 | filmjudge.py:840 calibrate | on | test_judgetops_22dec::test_the_proof_leaves_a_gone_pair_out_says_so_and_still_passes | same |
| tick() | changed | manage.py:415 | tools/rehearsal.py:680 run (+2) | reads CASEFILES_ON FALSE, FIRST_COMMENT_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | both sides |
| learn() | changed | manage.py:991 | tools/rehearsal.py:699 run (+1) | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | both sides |
| setup() | changed | manage.py:2461 | tools/demo.py:31 own_sheet (+4) | reads META_ON TRUE, PREMISE_BENCH_ON TRUE | test_v12_owner::test_every_row_of_the_table | both sides |
| tops_ready() | new | publicdoor.py:374 | judgejob.py:28 open_films (+2) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| may_start() | changed | publicdoor.py:438 | tools/livesim_checks.py:19 probe (+8) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | both sides |
| sweep() | changed | publicdoor.py:567 | judgejob.py:40 here (+1) | on | test_job45_stills_gate::test_a_short_whose_stills_answer_failed_cannot_pass_and_buys_no_look | both sides |
| begin() | changed | reproof.py:26 | filmjudge.py:1264 <module> (+2) | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| _topic_ok() | changed | reproof.py:74 | reproof.py:106 asked | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| fits() | changed | reproof.py:127 | reproof.py:231 _gone (+1) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | both sides |
| tick() | changed | reproof.py:173 | manage.py:571 tick | on; its caller reads CASEFILES_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| _topic() | new | reproof.py:191 | reproof.py:188 tick | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| pick_topic() | changed | shorts2.py:549 | shorts2.py:2681 run | on; its caller reads SHORT_GRADE_ON FALSE | test_m6_picture_stop::test_the_held_short_is_a_lost_place_and_not_made_again | both sides |
| BOUND_OLD | changed | stillsproof.py:235 | stillsproof.py:240 bound_upgrade | data | through bound_upgrade: test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | same |
| bound_upgrade() | changed | stillsproof.py:237 | stillsproof.py:256 bounds_up | on | test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | same |
| _bound_move() | new | stillsproof.py:243 | stillsproof.py:240 bound_upgrade (+1) | on | test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | same |
| bounds_up() | new | stillsproof.py:252 | manage.py:1038 learn (+3) | on | test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | same |
| calibrate() | changed | stillsproof.py:265 | stillsproof.py:369 row | on | test_job45_stills_gate::test_the_offline_run_writes_one_pass_row_when_the_look_keeps_the_rule | both sides |
| (NO_MONEY, NO_TITLES) | new | topicgate.py:37 | topicgate.py:428 calibrate (+1) | data | through calibrate: test_s1e_topic_gate::test_his_rejected_lines_fail | same |
| proven() | changed | topicgate.py:195 | reproof.py:196 _topic (+1) | on | test_reproof::test_no_upgrade_proof_before_five_shorts_are_public | same |
| asked_model() | new | topicgate.py:199 | reproof.py:197 _topic (+2) | on | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
| rows_of() | new | topicgate.py:206 | reproof.py:197 _topic (+1) | on | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
| judged() | new | topicgate.py:213 | topicgate.py:219 ready | on | test_reproof::test_the_topic_gate_of_a_candidate_is_kept_apart_and_counts_where_the_gate_is_in_force | same |
| ready() | changed | topicgate.py:217 | topicgate.py:229 in_force | on | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
| in_force() | new | topicgate.py:226 | costguard.py:393 lines (+8) | on | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
| judge() | changed | topicgate.py:297 | shorthook.py:125 topic_held (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| bank() | changed | topicgate.py:350 | shorts2.py:592 pick_topic | on | test_s1e_topic_gate::test_before_it_is_proven_it_holds_nothing_passes_nothing_and_only_writes_its_word | same |
| sieve() | changed | topicgate.py:356 | shorts2.py:311 _new_subject (+1) | on | test_m6_picture_stop::test_the_held_short_is_a_lost_place_and_not_made_again | same |
| voice_guard() | changed | topicgate.py:371 | shorts2.py:1276 voice | on; its caller reads SHORT_BEAT_ON TRUE | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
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
| .github/workflows/repair.yml (3 lines) | file | .github/workflows/repair.yml:16 | GitHub runs it | as its own switches | test_pr10_machine_time::test_t6_the_workflows | same |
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
| mission_control/mission_control.html (6 lines) | file | mission_control/mission_control.html:1158 | his dashboard page | as its own switches | test_pr10_machine_time::test_t11_the_money_tab_carries_the_machine_line | same |
| packages.lock (103 lines) | file | packages.lock:1 | every job's pip line (--constraint=packages.lock) | as its own switches | test_safechange_book::test_a_repair_of_the_code_never_touches_the_watch_the_book_or_the_lock | same |
| ROOT | new | tools/newest.py:6 | tools/newest.py:17 _workflows (+7) | data | test_pr10_machine_time::test_t6_the_workflows | same |
| (LOCK, WF, TRIAL) | new | tools/newest.py:7 | tools/newest.py:112 _checked (+5) | data | test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| LISTS | new | tools/newest.py:8 | tools/newest.py:44 needs | data | through needs: test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| SOON_DAYS | new | tools/newest.py:9 | drift.py:1986 probe_machine (+1) | data | through probe_machine: test_safechange_machine::test_an_end_that_is_far_changes_nothing_and_a_near_one_starts_the_trial_early | same |
| TORCH | new | tools/newest.py:10 | tools/newest.py:63 lock_for | data | through lock_for: test_safechange_machine::test_the_newest_python_is_the_newest_every_package_has_a_wheel_for | same |
| _LINE | new | tools/newest.py:11 | tools/newest.py:32 read_lock | data | through read_lock: test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| _SPEC | new | tools/newest.py:12 | tools/newest.py:52 needs | data | through needs: test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| _read() | new | tools/newest.py:14 | tools/newest.py:112 _checked (+7) | on | test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| _workflows() | new | tools/newest.py:17 | tools/newest.py:22 current (+2) | on | test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| current() | new | tools/newest.py:19 | drift.py:1971 machine_ends (+3) | on | test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| read_lock() | new | tools/newest.py:26 | tools/newest.py:112 _checked (+3) | on; its caller reads NEWEST_ON TRUE | test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| made() | new | tools/newest.py:37 | drift.py:2000 probe_packages | on; its caller reads NEWEST_ON TRUE | test_safechange_machine::test_a_red_trial_is_noted_and_a_trial_that_stopped_running_is_seen | same |
| needs() | new | tools/newest.py:41 | tools/newest.py:112 _checked (+1) | on | test_safechange_machine::test_every_job_names_its_image_its_python_and_the_exact_packages | same |
| _uv() | new | tools/newest.py:57 | tools/newest.py:63 lock_for | on | test_safechange_machine::test_the_newest_python_is_the_newest_every_package_has_a_wheel_for | same |
| lock_for() | new | tools/newest.py:61 | tools/newest.py:178 main (+1) | on | test_safechange_machine::test_the_newest_python_is_the_newest_every_package_has_a_wheel_for | same |
| _newest_actions() | new | tools/newest.py:68 | tools/newest.py:85 resolve | on | test_safechange_machine::test_the_newest_python_is_the_newest_every_package_has_a_wheel_for | same |
| resolve() | new | tools/newest.py:78 | tools/newest.py:173 main | on | test_safechange_machine::test_the_newest_python_is_the_newest_every_package_has_a_wheel_for | same |
| _api() | new | tools/newest.py:92 | builds.py:511 _merges (+5) | on | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| _runs() | new | tools/newest.py:100 | tools/newest.py:108 _green_last_month (+1) | on | test_safechange_machine::test_green_once_is_noted_and_nothing_moves | same |
| last_run() | new | tools/newest.py:102 | drift.py:1987 probe_machine (+1) | on; its caller reads NEWEST_ON TRUE | test_v12_drift::test_the_drift_book_runs_daily_and_weekly_from_the_real_jobs | same |
| _green_last_month() | new | tools/newest.py:106 | tools/newest.py:155 offer | on; its caller reads NEWEST_ON TRUE | test_safechange_machine::test_green_once_is_noted_and_nothing_moves | same |
| _checked() | new | tools/newest.py:110 | tools/newest.py:147 offer | on; its caller reads NEWEST_ON TRUE | test_safechange_machine::test_green_once_is_noted_and_nothing_moves | same |
| moved() | new | tools/newest.py:120 | tools/newest.py:152 offer | on; its caller reads NEWEST_ON TRUE | test_safechange_machine::test_green_once_is_noted_and_nothing_moves | same |
| propose() | new | tools/newest.py:132 | builds.py:564 go_back (+1) | on; its caller reads NEWEST_ON TRUE | test_safechange_back::test_the_tap_makes_the_pull_request_that_takes_the_change_out_and_waits_for_his_merge | same |
| offer() | new | tools/newest.py:140 | tools/newest.py:176 main | reads NEWEST_ON TRUE | test_safechange_machine::test_green_once_is_noted_and_nothing_moves | same |
| main() | new | tools/newest.py:171 | tools/newest.py:135 propose (+1) | on | test_m0_workflow::test_every_job_token_is_cut | same |
| PACKED | changed | tools/package.py:10 | tools/package.py:184 _dirty (+2) | data | test_v12_b10::test_a_buyers_channel_never_shows_the_sellers_name | same |
| PROTECTED | changed | tools/repair.py:12 | builds.py:441 _guarded (+1) | data | test_reproof::test_the_automatic_repair_never_merges_a_change_to_what_starts_a_paid_proof | same |
| _went_bad() | new | tools/repair.py:129 | tools/repair.py:141 main | on | test_pr10_machine_time::test_r8_the_api_route_never_repairs_a_file_the_job_itself_runs | same |
| main() | changed | tools/repair.py:140 | tools/repair.py:245 <module> | on | test_pr10_machine_time::test_r8_the_api_route_never_repairs_a_file_the_job_itself_runs | both sides |
| update_library() | changed | brain.py:91 | brain.py:330 daily | on; its caller reads BRAIN_ON TRUE | test_safechange_book::test_the_weight_of_an_opening_holds_still_and_moves_when_its_turn_comes | same |
| REFUSED_WHAT: fix.yml | changed | builds.py:35 | builds.py:43 _refused | data | test_long_l6::test_the_long_videos_font_step_retries_and_its_fonts_are_cached | same |
| REFUSED_WHAT: sheets.yml | changed | builds.py:35 | builds.py:43 _refused | data | test_safety::test_there_are_fifteen_workflows_and_all_parse | same |
| REFUSED_WHAT: preview.yml | changed | builds.py:35 | builds.py:43 _refused | data | test_safety::test_there_are_fifteen_workflows_and_all_parse | same |
| REFUSED_WHAT: checks.yml | changed | builds.py:35 | builds.py:43 _refused | data | test_pr10_machine_time::test_t6_the_workflows | same |
| REFUSED_WHAT: calibrate.yml | changed | builds.py:35 | builds.py:43 _refused | data | test_pr10_machine_time::test_t6_the_workflows | same |
| REFUSED_WHAT: newest.yml | new | builds.py:35 | builds.py:43 _refused | data | test_job_imports::test_every_job_imports_only_its_own_pip_line | same |
| REFUSED_WHAT | changed | builds.py:34 | builds.py:43 _refused | data | through _refused: test_partb_to::test_to2_a_start_github_refuses_is_one_alarm_that_leaves_when_github_accepts | same |
| NOT_CODE | new | builds.py:505 | builds.py:554 short_lost | data | test_safechange_back::test_the_words_of_a_provider_that_is_down_are_the_repair_jobs_own | same |
| _merges() | new | builds.py:507 | builds.py:520 _way_back (+1) | on; its caller reads GO_BACK_ON TRUE | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| _way_back() | new | builds.py:517 | builds.py:562 go_back (+1) | on; its caller reads GO_BACK_ON TRUE | test_safechange_back::test_a_green_job_that_fails_twice_after_a_merge_is_one_card_with_one_tap | same |
| went_bad() | new | builds.py:536 | tools/repair.py:137 _went_bad (+1) | reads GO_BACK_ON TRUE | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| short_lost() | new | builds.py:551 | shorts2.py:2891 run | on; its caller reads SHORT_GRADE_ON FALSE | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| go_back() | new | builds.py:557 | builds.py:569 _on_back | on | test_safechange_back::test_the_tap_makes_the_pull_request_that_takes_the_change_out_and_waits_for_his_merge | same |
| _on_back() | new | builds.py:567 | builds.py:578 ensure_registered | on | test_safechange_back::test_the_tap_makes_the_pull_request_that_takes_the_change_out_and_waits_for_his_merge | same |
| ensure_registered() | changed | builds.py:574 | dash.py:841 route (+3) | on; its caller reads GO_BACK_ON TRUE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| TAB | new | changes.py:16 | changes.py:182 _spans (+8) | data | test_af_L5::test_an_unconfirmed_claim_and_an_answered_change_open_nothing | same |
| (LOOK_MIN, LOOK_MAX, BEFORE_MIN, BEFORE_MAX, TRIAL_DAYS) | new | changes.py:17 | changes.py:196 read | data | test_safechange_watch::test_chance_alone_undoes_a_good_change_about_one_time_in_twenty | same |
| FALL_P | new | changes.py:18 | changes.py:197 read | data | test_safechange_watch::test_chance_alone_undoes_a_good_change_about_one_time_in_twenty | same |
| STILL_MIN | new | changes.py:19 | changes.py:196 read | data | through read: test_safechange_again::test_the_second_one_is_not_made_a_third_time_and_says_nothing_about_the_new_model | same |
| FALL_ALONE_P | new | changes.py:20 | changes.py:290 fall_alone | data | through fall_alone: test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| MOVES | new | changes.py:21 | changes.py:140 lines (+3) | data | test_beat_22dec::test_the_row_is_on_the_ledger_with_what_was_mended_and_a_broken_reader_never_stops_the_short | same |
| (KEPT, BACK, GONE) | new | changes.py:22 | changes.py:144 lines (+1) | data | test_v12_drift::test_every_upload_declares_no_paid_placement_and_reads_it_back | same |
| on() | new | changes.py:25 | org/risk.py:288 short_results (+1) | reads SHORT_WATCH_ON TRUE | test_safechange_book::test_a_setting_of_a_short_waits_and_how_many_shorts_does_not | same |
| _at() | new | changes.py:27 | changes.py:182 _spans (+6) | on | test_models_22dec::test_a_model_that_costs_no_more_is_taken_when_it_is_as_good | same |
| _js() | new | changes.py:29 | changes.py:76 may_start (+2) | on | test_models_22dec::test_a_model_that_costs_no_more_is_taken_when_it_is_as_good | same |
| reaches_a_short() | new | changes.py:36 | org/execute.py:906 _start (+1) | on; its caller reads ONE_CHANGE_ON TRUE | test_safechange_book::test_a_setting_of_a_short_waits_and_how_many_shorts_does_not | same |
| note() | new | changes.py:40 | eleven.py:117 take (+1) | on; its caller reads ONE_CHANGE_ON TRUE | test_safechange_book::test_a_setting_of_a_short_waits_and_how_many_shorts_does_not | same |
| note_lever() | new | changes.py:44 | org/execute.py:930 _applied | reads ONE_CHANGE_ON TRUE | test_safechange_book::test_a_setting_of_a_short_waits_and_how_many_shorts_does_not | same |
| close() | new | changes.py:48 | changes.py:281 take_back (+2) | on | test_reproof::test_his_go_back_brings_the_older_model_and_its_own_proof_back | same |
| went_back() | new | changes.py:53 | drift.py:1478 roll_back (+1) | on | test_reproof::test_his_go_back_brings_the_older_model_and_its_own_proof_back | same |
| _days() | new | changes.py:59 | changes.py:144 lines (+2) | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| on_trial() | new | changes.py:63 | changes.py:78 may_start (+2) | on | test_models_22dec::test_a_model_that_costs_no_more_is_taken_when_it_is_as_good | same |
| ASKS_DAYS | new | changes.py:71 | changes.py:77 may_start | data | through may_start: test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| may_start() | new | changes.py:73 | brain.py:96 update_library (+6) | reads ONE_CHANGE_ON TRUE | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| VOICES | new | changes.py:87 | changes.py:258 can_go_back (+3) | data | test_s1e_picks::test_his_picks_are_what_ships | same |
| _eleven() | new | changes.py:88 | changes.py:258 can_go_back (+2) | on | test_safechange_upgrades::test_his_tap_takes_it_and_it_goes_back_when_its_shorts_are_refused | same |
| in_use() | new | changes.py:92 | changes.py:252 can_go_back (+1) | on | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| _month_inr() | new | changes.py:102 | changes.py:113 cells_inr | on | test_safechange_again::test_a_new_clip_makers_refused_short_is_made_by_the_old_maker | same |
| cells_inr() | new | changes.py:111 | steward.py:138 switch (+1) | on | test_safechange_again::test_a_new_clip_makers_refused_short_is_made_by_the_old_maker | same |
| text_inr() | new | changes.py:116 | drift.py:1457 switch_text | on | test_models_22dec::test_a_model_the_role_has_left_never_comes_back_as_newer | same |
| NAMES: opus | new | changes.py:122 | changes.py:133 name | data | test_models_22dec::test_the_role_follows_the_price_beside_the_models_in_use | same |
| NAMES: fable | new | changes.py:122 | changes.py:133 name | data | test_models_22dec::test_the_role_follows_the_price_beside_the_models_in_use | same |
| NAMES: sonnet | new | changes.py:122 | changes.py:133 name | data | test_models_22dec::test_the_role_follows_the_price_beside_the_models_in_use | same |
| NAMES: haiku | new | changes.py:122 | changes.py:133 name | data | test_models_22dec::test_the_role_follows_the_price_beside_the_models_in_use | same |
| NAMES: gem_pro | new | changes.py:122 | changes.py:133 name | data | test_models_22dec::test_the_role_follows_the_price_beside_the_models_in_use | same |
| NAMES: gem_flash | new | changes.py:122 | changes.py:133 name | data | test_models_22dec::test_the_role_follows_the_price_beside_the_models_in_use | same |
| NAMES: gem_image | new | changes.py:122 | changes.py:133 name | data | test_job_imports::test_every_job_imports_only_its_own_pip_line | same |
| NAMES: gem_tts | new | changes.py:122 | changes.py:133 name | data | test_safechange_log::test_every_setting_of_a_short_and_every_role_has_a_plain_name | same |
| NAMES: eleven_v4 | new | changes.py:122 | changes.py:133 name | data | test_safechange_upgrades::test_his_tap_takes_it_and_it_goes_back_when_its_shorts_are_refused | same |
| NAMES: eleven_turbo | new | changes.py:122 | changes.py:133 name | data | through name: test_safechange_upgrades | same |
| NAMES: hero | new | changes.py:123 | changes.py:133 name | data | test_safechange_again::test_a_new_clip_makers_refused_short_is_made_by_the_old_maker | same |
| NAMES: living | new | changes.py:123 | changes.py:133 name | data | test_safechange_book::test_the_living_clip_maker_of_the_long_videos_holds_the_book_for_a_week_only | same |
| NAMES: still | new | changes.py:123 | changes.py:133 name | data | test_af_L3::test_at_the_cap_a_paid_text_call_and_a_paid_picture_send_nothing | same |
| NAMES: premium | new | changes.py:123 | changes.py:133 name | data | test_v101_steward::test_price_rule_blocks_an_expensive_jump | same |
| NAMES: SHORT_GRADE_ON | new | changes.py:124 | changes.py:133 name | data | test_onepr_d::test_d1_with_the_house_grade_on_the_margin_is_measured_on_the_graded_picture | same |
| NAMES: SHORT_MIN_S | new | changes.py:124 | changes.py:133 name | data | test_v12_short::test_the_shorts_studio_is_wired_and_its_levers_are_ruled | same |
| NAMES: SHORT_HOOK_WORDS_MAX | new | changes.py:124 | changes.py:133 name | data | test_safechange_watch::test_a_change_of_the_organisation_on_a_short_goes_back_through_the_engine | same |
| NAMES: SHORT_HOOK_BY_S | new | changes.py:124 | changes.py:133 name | data | test_batch2_join_22dec::test_a_short_that_starts_before_the_daily_pass_already_has_the_new_limit | same |
| NAMES: SHORT_NUMBERS_MAX | new | changes.py:125 | changes.py:133 name | data | test_v12_short::test_a_short_has_one_number_at_most_and_no_expert_word | same |
| NAMES: SHORT_EXPERT_MAX | new | changes.py:125 | changes.py:133 name | data | test_v12_short::test_a_short_has_one_number_at_most_and_no_expert_word | same |
| NAMES: SHORT_TELLS_MAX | new | changes.py:125 | changes.py:133 name | data | test_v12_exec::test_tabs_settings_and_the_lever_table_are_honest | same |
| NAMES: SHORT_PROMISE_WORDS_MAX | new | changes.py:125 | changes.py:133 name | data | test_v12_short::test_the_shorts_studio_is_wired_and_its_levers_are_ruled | same |
| NAMES: SHORT_SOUND_BY_S | new | changes.py:126 | changes.py:133 name | data | test_v12_motion::test_the_batch_is_wired_protected_and_documented | same |
| NAMES: SHORT_LOCALIZE_ON | new | changes.py:126 | changes.py:133 name | data | test_v12_exec::test_tabs_settings_and_the_lever_table_are_honest | same |
| NAMES: SHORT_THUMB_ON | new | changes.py:126 | changes.py:133 name | data | test_v12_release::test_the_cover_is_the_shorts_own_first_picture_upright_and_a_jpeg | same |
| name() | new | changes.py:128 | changes.py:143 lines | on | test_safechange_log::test_one_line_a_change_newest_first_in_plain_words | same |
| lines() | new | changes.py:135 | dash.py:764 build_snapshot | on; its caller reads FACTS_WATCH_ON TRUE | test_pr10_machine_time::test_t11_the_money_tab_carries_the_machine_line | same |
| STILL | new | changes.py:149 | changes.py:240 second_try (+1) | data | test_v12_owner::test_one_failing_video_never_stops_the_others_and_every_no_is_told | same |
| shorts() | new | changes.py:150 | changes.py:308 watch | on | test_safechange_again::test_the_second_one_is_not_made_a_third_time_and_says_nothing_about_the_new_model | same |
| chance() | new | changes.py:169 | changes.py:196 read | on | test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| _spans() | new | changes.py:180 | changes.py:286 fall_alone (+1) | on | test_safechange_again::test_the_second_one_is_not_made_a_third_time_and_says_nothing_about_the_new_model | same |
| read() | new | changes.py:184 | changes.py:288 fall_alone (+1) | on | test_safechange_again::test_the_second_one_is_not_made_a_third_time_and_says_nothing_about_the_new_model | same |
| words() | new | changes.py:202 | changes.py:132 name (+1) | on | test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| use_old() | new | changes.py:211 | shorts2.py:2900 run (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| old_failed() | new | changes.py:220 | drift.py:1504 report_failure (+1) | on; its caller reads TWO_SCREENS_ON TRUE | test_safechange_again::test_an_old_model_that_no_longer_answers_never_costs_the_new_one_its_place | same |
| AGAIN_DAYS | new | changes.py:226 | changes.py:241 second_try | data | through second_try: test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| second_try() | new | changes.py:228 | shorts2.py:2670 run | reads OLD_MODEL_RETRY_ON TRUE | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| can_go_back() | new | changes.py:248 | changes.py:232 second_try (+1) | on | test_safechange_again::test_a_refused_short_of_a_new_writer_is_made_once_more_by_the_old_one | same |
| take_back() | new | changes.py:262 | org/risk.py:292 _act_short | on | test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| fall_alone() | new | changes.py:283 | changes.py:309 watch | on | test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| tell_fall() | new | changes.py:294 | org/risk.py:293 _act_short | on | test_safechange_upgrades::test_a_fall_with_no_change_of_ours_is_told_once | same |
| watch() | new | changes.py:301 | org/risk.py:288 short_results | on | test_safechange_book::test_a_trial_of_the_learning_part_holds_the_book_like_any_other | same |
| review() | changed | clips.py:256 | scout.py:127 weekly | on; its caller reads SCOUT_ON TRUE | test_safechange_book::test_the_weekly_value_pick_waits_and_a_dead_clip_maker_does_not | same |
| TABS: Model_Changes | changed | core.py:124 | tools/gen_docs.py:359 _render (+26) | data | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| cell ELEVEN_MODEL | changed | core.py:713 | eleven.py:138 model_id (+2) | default "v4" | test_tools_v_eleven::test_v1_the_cache_never_pays_twice_and_is_keyed_by_engine_model_voice_text_and_direction | same |
| cell ELEVEN_IDS | new | core.py:1648 | eleven.py:101 in_use (+1) | default "{}" | through in_use: test_safechange_upgrades | same |
| cell SHORT_WATCH_ON | new | core.py:1649 | changes.py:25 on | default "TRUE" | test_safechange_watch::test_the_daily_job_really_asks_it | same |
| cell ONE_CHANGE_ON | new | core.py:1650 | changes.py:46 note_lever (+1) | default "TRUE" | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| cell CHANGE_QUEUE | new | core.py:1651 | changes.py:76 may_start | default "{}" | test_safechange_book::test_the_oldest_asker_goes_first | same |
| cell NEWEST_ON | new | core.py:1652 | drift.py:1983 probe_machine (+2) | default "TRUE" | test_safechange_machine::test_nothing_newer_an_open_offer_an_odd_answer_or_the_switch_off_moves_nothing | same |
| cell GO_BACK_ON | new | core.py:1653 | builds.py:539 went_bad | default "TRUE" | test_safechange_back::test_the_cell_switches_it_off | same |
| cell OLD_MODEL_RETRY_ON | new | core.py:1654 | changes.py:231 second_try | default "TRUE" | test_safechange_again::test_switched_off_a_refused_topic_is_given_up_as_before | same |
| FOR_RUN | new | core.py:2023 | changes.py:105 _month_inr (+3) | data | test_safechange_log::test_the_switches_themselves_write_what_they_cost | same |
| S() | changed | core.py:2024 | tools/livesim_checks.py:19 probe (+1538) | on; its caller reads ATMOSPHERE_ON TRUE | test_beat_22dec::test_the_rulings_own_plan_passes_every_row_a_plan_can_answer | same |
| build_snapshot() | changed | dash.py:731 | cli.py:350 main (+3) | reads FACTS_WATCH_ON TRUE, LOCALIZATIONS_ON TRUE | test_pr10_machine_time::test_t11_the_money_tab_carries_the_machine_line | both sides |
| _B | changed | drift.py:14 | drift.py:71 BOOK | data | test_v12_drift::test_every_outside_host_in_code_has_a_book_row | same |
| PROBES: R1 | new | drift.py:66 | drift.py:71 BOOK | data | test_pr10_machine_time::test_t5_each_message_once_a_month_and_his_two_taps | same |
| PROBES: R2 | new | drift.py:66 | drift.py:71 BOOK | data | test_safechange_machine::test_the_two_rows_have_a_look_of_their_own | same |
| PROBES | changed | drift.py:64 | drift.py:71 BOOK | data | test_v12_drift::test_every_outside_host_in_code_has_a_book_row | same |
| UNWATCHED_MAX | changed | drift.py:72 | none on the live path: a ratchet the tests read (6 rows of the book without a look; 0 in group 4) | data | test_safechange_machine::test_the_two_rows_have_a_look_of_their_own | same |
| log_change() | changed | drift.py:512 | reproof.py:216 _newer (+16) | on | test_models_22dec::test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched | same |
| answer_new() | changed | drift.py:794 | steward.py:550 _answer | on | test_names_22dec::test_a_picture_model_of_an_unknown_family_gets_one_card_and_no_text_test | same |
| switch_text() | changed | drift.py:1446 | reproof.py:240 _gone (+6) | on | test_models_22dec::test_a_model_the_role_has_left_never_comes_back_as_newer | same |
| roll_back() | changed | drift.py:1467 | changes.py:280 take_back (+3) | on; its caller reads DRIFT_ON TRUE | test_reproof::test_his_go_back_brings_the_older_model_and_its_own_proof_back | same |
| report_failure() | changed | drift.py:1496 | models.py:928 _drift_report | reads DRIFT_ON TRUE | test_safechange_again::test_an_old_model_that_no_longer_answers_never_costs_the_new_one_its_place | same |
| closing_look() | changed | drift.py:1562 | drift.py:1626 advance | on; its caller reads DRIFT_ON TRUE | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| advance() | changed | drift.py:1590 | drift.py:142 run | reads DRIFT_ON TRUE | test_models_22dec::test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more | same |
| _free_page() | new | drift.py:1961 | drift.py:1971 machine_ends | on | test_v12_drift::test_the_drift_book_runs_daily_and_weekly_from_the_real_jobs | same |
| machine_ends() | new | drift.py:1968 | tools/newest.py:149 offer (+1) | on; its caller reads NEWEST_ON TRUE | test_safechange_machine::test_the_end_dates_are_read_from_free_pages | same |
| probe_machine() | new | drift.py:1977 | drift.py:66 PROBES | reads NEWEST_ON TRUE | test_safechange_machine::test_an_end_that_is_far_changes_nothing_and_a_near_one_starts_the_trial_early | same |
| probe_packages() | new | drift.py:1993 | drift.py:66 PROBES | reads NEWEST_ON TRUE | test_safechange_machine::test_a_red_trial_is_noted_and_a_trial_that_stopped_running_is_seen | same |
| TTS | changed | eleven.py:21 | eleven.py:103 in_use (+1) | data | test_safechange_upgrades::test_a_newer_voice_never_speaks_by_itself_while_the_one_in_use_is_there | same |
| in_use() | new | eleven.py:99 | eleven.py:123 _newer (+3) | on | test_safechange_upgrades::test_a_newer_voice_never_speaks_by_itself_while_the_one_in_use_is_there | same |
| listed() | new | eleven.py:105 | drift.py:800 answer_new (+2) | on | test_safechange_upgrades::test_his_tap_takes_it_and_it_goes_back_when_its_shorts_are_refused | same |
| use() | new | eleven.py:110 | eleven.py:117 take | on | test_safechange_upgrades::test_his_tap_takes_it_and_it_goes_back_when_its_shorts_are_refused | same |
| take() | new | eleven.py:114 | drift.py:801 answer_new (+1) | on | test_safechange_upgrades::test_his_tap_takes_it_and_it_goes_back_when_its_shorts_are_refused | same |
| _newer() | new | eleven.py:119 | eleven.py:149 model_id | on | test_safechange_upgrades::test_a_newer_voice_never_speaks_by_itself_while_the_one_in_use_is_there | same |
| model_id() | changed | eleven.py:135 | voice_trial.py:209 _blind (+7) | on | test_safechange_upgrades::test_a_newer_voice_never_speaks_by_itself_while_the_one_in_use_is_there | same |
| FAKE_DRIFT: V1 | new | fakes.py:1016 | fakes.py:1028 drift_answer | data | test_m0_workflow::test_without_an_assembler_the_bought_files_go_as_they_are | same |
| FAKE_DRIFT: V3 | new | fakes.py:1016 | fakes.py:1028 drift_answer | data | test_v12_drift::test_the_drift_book_runs_daily_and_weekly_from_the_real_jobs | same |
| FAKE_DRIFT: V8 | new | fakes.py:1016 | fakes.py:1028 drift_answer | data | test_v12_drift::test_a_graph_version_meta_no_longer_serves_is_seen | same |
| FAKE_DRIFT: V9 | new | fakes.py:1017 | fakes.py:1028 drift_answer | data | test_v12_drift::test_a_graph_version_meta_no_longer_serves_is_seen | same |
| FAKE_DRIFT: K2 | new | fakes.py:1017 | fakes.py:1028 drift_answer | data | test_v12_drift::test_an_undated_key_alarms_once_and_a_readable_one_gets_its_date | same |
| FAKE_DRIFT: K3 | new | fakes.py:1017 | fakes.py:1028 drift_answer | data | test_v12_drift::test_an_undated_key_alarms_once_and_a_readable_one_gets_its_date | same |
| FAKE_DRIFT: R1 | new | fakes.py:1018 | fakes.py:1028 drift_answer | data | test_pr10_machine_time::test_t5_each_message_once_a_month_and_his_two_taps | same |
| FAKE_DRIFT: R2 | new | fakes.py:1018 | fakes.py:1028 drift_answer | data | test_safechange_machine::test_the_two_rows_have_a_look_of_their_own | same |
| FAKE_DRIFT | changed | fakes.py:1015 | fakes.py:1028 drift_answer | data | test_v12_drift::test_the_drift_book_runs_daily_and_weekly_from_the_real_jobs | same |
| OLDER | new | models.py:84 | changes.py:223 old_failed (+3) | data | test_v12_owner::test_the_newest_row_is_the_last_written_even_inside_one_clock_tick | same |
| model() | changed | models.py:86 | anim.py:134 gemini_image (+25) | on | test_beat_22dec::test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s | same |
| ask() | changed | models.py:951 | tools/rehearsal.py:524 run (+86) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| NAMES: go_back | new | notify.py:94 | tools/gen_docs.py:257 _cards (+1) | data | test_safechange_back (offers) | same |
| NAMES: build_wait | changed | notify.py:94 | tools/gen_docs.py:257 _cards (+1) | data | test_v12_owner::test_every_decision_has_a_plain_name | same |
| told() | new | notify.py:573 | tools/newest.py:165 offer (+2) | on | test_safechange_machine::test_an_offer_github_refuses_is_told_once_a_year | same |
| _start() | changed | org/execute.py:865 | org/execute.py:960 _on_answer (+3) | reads CORE_SCREEN_ON TRUE, INVEST_CASE_ON TRUE | test_safechange_book::test_a_setting_of_a_short_waits_and_how_many_shorts_does_not | same |
| _applied() | changed | org/execute.py:926 | org/execute.py:1038 _recover (+1) | reads INVEST_CASE_ON TRUE | test_safechange_book::test_a_setting_of_a_short_waits_and_how_many_shorts_does_not | same |
| undo_for() | changed | org/execute.py:1006 | changes.py:269 take_back (+1) | on | test_safechange_watch::test_a_change_of_the_organisation_on_a_short_goes_back_through_the_engine | same |
| await_turn() | new | org/memos.py:238 | org/execute.py:909 _start | on; its caller reads CORE_SCREEN_ON TRUE | test_safechange_book::test_a_setting_of_a_short_waits_and_how_many_shorts_does_not | same |
| short_results() | new | org/risk.py:285 | org/risk.py:593 WATCH | on | test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| _act_short() | new | org/risk.py:290 | org/risk.py:593 WATCH | on | test_safechange_upgrades::test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused | same |
| REGISTER_SEED | changed | org/risk.py:422 | org/risk.py:443 ensure_register | data | test_v12_v4c_12::test_the_existing_guards_are_in_the_register | same |
| WATCH | changed | org/risk.py:587 | org/rnd.py:318 gaps (+3) | data | test_safechange_watch::test_the_daily_job_really_asks_it | same |
| TABLE: go_back | new | plain.py:55 | plain.py:135 words | data | test_safechange_back (offers) | same |
| TABLE | changed | plain.py:14 | plain.py:135 words | data | test_beat_22dec::test_the_table_holds_the_rulings_numbers_and_says_which_rows_mend | both sides |
| _newer() | changed | reproof.py:205 | reproof.py:186 tick | on | test_reproof::test_a_newer_judge_is_proven_beside_the_one_in_use_and_then_both_change_together | same |
| run() | changed | shorts2.py:2632 | tools/demo.py:48 run (+4) | reads SHORT_GRADE_ON FALSE | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | both sides |
| _log() | changed | steward.py:23 | steward.py:635 sanitize (+1) | on | test_safechange_again::test_a_new_clip_makers_refused_short_is_made_by_the_old_maker | same |
| switch() | changed | steward.py:134 | changes.py:277 take_back (+8) | on | test_safechange_again::test_a_new_clip_makers_refused_short_is_made_by_the_old_maker | same |
| report_failure() | changed | steward.py:197 | media.py:313 animate (+1) | reads TWO_SCREENS_ON TRUE | test_v12_ms1::test_ms1_a_dead_winner_is_still_replaced | same |
| apply_planned() | changed | steward.py:531 | manage.py:603 tick | on; its caller reads CASEFILES_ON FALSE | test_safechange_book::test_a_retired_model_never_waits | same |
| test_candidates() | changed | steward.py:569 | manage.py:1180 learn | reads MODEL_AUTO_UPGRADE_ON TRUE | test_safechange_book::test_no_clip_test_is_paid_for_while_its_winner_could_not_go | same |

## c and d: half-price looks, a picture's thinking (16 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| look() | changed | beat.py:184 | shorts2.py:2143 make (+1) | on | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| cell HALF_LOOKS_ON | new | core.py:1543 | models.py:706 half | default "FALSE" | test_half_price_looks::test_the_switch_is_off_and_then_nothing_is_asked_otherwise | same |
| _asked() | changed | filmjudge.py:293 | tools/livesim_film.py:89 install (+3) | on | test_half_price_looks::test_the_switch_is_off_and_then_nothing_is_asked_otherwise | same |
| (HALF_WAIT_S, HALF_NOES, HALF_LEAST_S, HALF_GAP_S) | new | models.py:701 | models.py:709 half | data | through half: test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| half() | new | models.py:702 | beat.py:193 look (+7) | reads HALF_LOOKS_ON FALSE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _half_post() | new | models.py:712 | models.py:748 _gemini | on | test_half_price_looks::test_a_look_is_asked_at_half_price_and_booked_as_the_reply_says | same |
| _gemini() | changed | models.py:730 | drift.py:631 _answers (+9) | on | test_job51_high_detail::test_a_video_call_asks_high_resolution_on_the_high_road_and_low_on_the_low_road | both sides |
| ask_vision() | changed | models.py:1128 | bakeoff.py:79 judge_pair (+6) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| ask_video() | changed | models.py:1144 | outlier_lab.py:61 run (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _usage() | changed | samplekinds.py:230 | samplekinds.py:248 _usd | on | test_half_price_looks::test_a_pictures_thinking_is_booked_at_its_own_price | same |
| _usd() | changed | samplekinds.py:240 | samplekinds.py:283 call | on | test_half_price_looks::test_a_pictures_thinking_is_booked_at_its_own_price | same |
| PICTURE_HALF_KEEP | new | shorts2.py:1658 | beat.py:193 look (+2) | data | through look: test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _picture_eye() | changed | shorts2.py:1679 | beat.py:233 first_picture (+3) | on; its caller reads SHORT_SIGHTS_ON TRUE | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| _stills_eye() | changed | shorts2.py:1963 | stillsproof.py:123 look_of (+1) | on | test_beat_22dec::test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip | same |
| HALF_KEEP | new | stranger.py:114 | stranger.py:121 _ask | data | through _ask: test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |
| _ask() | changed | stranger.py:116 | tools/livesim_film.py:97 install (+1) | on | test_beat_22dec::test_a_short_that_misses_every_row_is_made_kept_and_handed_over_as_today | same |

## teacher T1 (desk/teacher-22dec) (17 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| FELL: per_msg_effort | new | drift.py:1632 | drift.py:1680 fell_back | data | through fell_back: tests/test_v12_drift.py | same |
| FELL: cache | new | drift.py:1632 | drift.py:1680 fell_back | data | test_long_l7::test_the_models_cache_is_keyed_on_the_list_of_models_the_code_loads | same |
| FELL: effort | new | drift.py:1632 | drift.py:1680 fell_back | data | test_v12_drift::test_a_new_family_is_a_candidate_never_a_role | same |
| FELL: sampling | new | drift.py:1633 | drift.py:1680 fell_back | data | test_v12_drift::test_a_request_fallback_cards_once_per_model_then_stays_quiet | same |
| FELL: max_tokens | new | drift.py:1633 | drift.py:1680 fell_back | data | test_v12_v5_5::test_the_older_video_call_is_not_changed | same |
| FELL: search_tool | new | drift.py:1633 | drift.py:1680 fell_back | data | test_v12_drift::test_a_refused_search_tool_tries_the_next_type_then_alarms_never_silently | same |
| FELL: thinking_level | new | drift.py:1634 | drift.py:1680 fell_back | data | through fell_back: tests/test_v12_drift.py | same |
| FELL | changed | drift.py:1632 | drift.py:1680 fell_back | data | test_v12_inside::test_a_fall_back_state_is_re_drawn_in_its_acts_direction_and_the_record_then_passes_camera_shown | same |
| _NO_THINK_LEVEL | new | models.py:161 | models.py:742 _gemini | data | test_teacher_watch_22dec (google) | same |
| _gemini() | changed | models.py:730 | drift.py:631 _answers (+9) | on | test_job51_high_detail::test_a_video_call_asks_high_resolution_on_the_high_road_and_low_on_the_low_road | both sides |
| (SHEET_ROOM, SHEET_THINK, SHEET_THINK_AGAIN) | new | models.py:1166 | models.py:1184 ask_sheet | data | through ask_sheet: test_teacher_watch_22dec::test_a_sheet_watch_asks_for_low_thinking_and_has_room_for_its_answer | same |
| ask_sheet() | changed | models.py:1168 | observatory.py:106 watch | on | test_teacher_watch_22dec::test_a_sheet_watch_asks_for_low_thinking_and_has_room_for_its_answer | same |
| (NO_ANSWER, CUT, NO_ROOM) | new | observatory.py:17 | observatory.py:19 TWICE (+2) | data | test_v12_v5_6::test_an_unwatched_pair_is_watched_in_the_next_run | same |
| OLD_CAUSE | new | observatory.py:18 | observatory.py:528 run (+1) | data | through run: test_teacher_watch_22dec::test_a_pair_whose_watch_was_cut_says_so | same |
| waiting() | changed | observatory.py:215 | observatory.py:515 run (+1) | on | test_teacher_watch_22dec::test_a_pair_whose_watch_was_cut_says_so | same |
| schedule_issues() | changed | observatory.py:297 | org/rnd.py:648 cadence_issues | on; its caller reads RESEARCH_ON TRUE | test_teacher_watch_22dec::test_a_pair_ended_under_the_older_words_stays_ended_and_is_no_voided_week | same |
| run() | changed | observatory.py:509 | tools/rehearsal.py:157 observatory_week (+1) | reads FIRST_COMMENT_ON FALSE | test_teacher_watch_22dec::test_a_pair_whose_watch_was_cut_says_so | same |

## newer orders 1: his Resume, old films and too early (desk/g2small-22dec) (10 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| mission_control/mission_control.html (2 lines) | file | mission_control/mission_control.html:269 | his dashboard page | as its own switches | test_tiny_numbers::test_the_page_colours_the_new_words | same |
| mission_control/sample.js (2 lines) | file | mission_control/sample.js:83 | his dashboard page | as its own switches | test_dash_panel::test_the_sample_snapshot_carries_its_28_day_views | same |
| _verdict() | changed | dash.py:1161 | dash.py:1256 _videos | reads JUDGED_ON TRUE | test_tiny_numbers::test_six_views_beside_four_and_one_is_not_strong | same |
| _seen() | new | dash.py:1234 | dash.py:1255 _videos | reads JUDGED_ON TRUE | test_tiny_numbers::test_the_dashboard_uses_the_same_words | same |
| _videos() | changed | dash.py:1243 | dash.py:628 _plain_plan (+1) | on; its caller reads MEASURES_ON TRUE | test_pr10_machine_time::test_t11_the_money_tab_carries_the_machine_line | same |
| judged() | changed | lifetime.py:95 | coldstart.py:27 cold_start (+5) | reads JUDGED_ON TRUE | test_tiny_numbers::test_the_line_is_the_outside_one_and_never_our_own_average | same |
| early() | new | lifetime.py:108 | dash.py:1169 _verdict (+1) | reads JUDGED_ON TRUE | test_tiny_numbers::test_the_paid_questions_follow_the_rule_and_an_older_digest_asks_nothing | same |
| keep_from() | changed | lifetime.py:117 | manage.py:635 tick | on; its caller reads CASEFILES_ON FALSE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| results() | changed | org/learning.py:1591 | org/learning.py:1649 results_refresh | on | test_tiny_numbers::test_one_view_is_no_best_and_five_of_fourteen_no_worst | same |
| results_questions() | changed | org/rnd.py:210 | org/rnd.py:285 gaps | reads JUDGED_ON TRUE | test_v12_v5_6::test_the_purge_runs_and_is_judged_with_the_observatory_switched_off | same |

## newer orders 2: the Claude credit is counted (desk/mends-22dec) (10 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| cell CREDIT_AHEAD_ON | changed | core.py:1335 | manage.py:1462 creditahead_upgrade (+4) | default "TRUE" | test_mends_22dec_credit::test_it_ships_true_and_his_sheet_moves_once | same |
| cell CREDIT_AHEAD_MOVED | new | core.py:1336 | manage.py:1464 creditahead_upgrade | default "" | test_mends_22dec_credit::test_it_ships_true_and_his_sheet_moves_once | same |
| month_fit() | changed | governor.py:482 | makeup.py:343 long_slots (+10) | reads CREDIT_AHEAD_ON TRUE | test_safechange_watch::test_the_daily_job_really_asks_it | same |
| motion_share() | changed | governor.py:921 | push.py:150 jan_decide (+2) | reads CREDIT_AHEAD_ON TRUE | test_mends_22dec_credit::test_no_cap_no_reserve_and_no_stop_moves_and_no_short_leaves_the_plan | same |
| split() | changed | governor.py:1152 | tools/rehearsal.py:345 run (+10) | reads CREDIT_AHEAD_ON TRUE | test_judgetops_22dec::test_the_tick_looks_once_a_week_and_before_it_starts_a_short | same |
| learn() | changed | manage.py:991 | tools/rehearsal.py:699 run (+1) | on | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| creditahead_upgrade() | new | manage.py:1458 | manage.py:1034 learn (+1) | reads CREDIT_AHEAD_ON TRUE | test_tiny_numbers::test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day | same |
| setup() | changed | manage.py:2461 | tools/demo.py:31 own_sheet (+4) | reads META_ON TRUE, PREMISE_BENCH_ON TRUE | test_v12_owner::test_every_row_of_the_table | same |
| CREDIT_KEPT_USD | new | org/finance.py:473 | org/finance.py:491 ahead | data | through ahead: test_tiny_numbers::test_judge_from_is_written_once_at_the_first_resume_and_a_later_pause_never_moves_it | same |
| ahead() | changed | org/finance.py:476 | governor.py:494 month_fit (+2) | reads CREDIT_AHEAD_ON TRUE | test_tiny_numbers::test_judge_from_is_written_once_at_the_first_resume_and_a_later_pause_never_moves_it | same |

## my own mends: what the whole suite found (1 rows)

| function or cell | new or changed | file:line (whatifs/) | live caller | on or off | test | text |
|---|---|---|---|---|---|---|
| TICK_TABS: + "Models" | changed | manage.py:412 | manage.py:418 tick | on | test_job2b_tick::test_an_idle_tick_reads_its_tabs_in_one_request_and_never_reads_a_tab_again_it_did_not_write | own |
