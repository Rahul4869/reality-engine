# The one count: what a phone shows, and Instagram and Facebook

Commit 69602b3a17b8a724820482af159e28d1a29ddc16. 50 entries: 28 mended, 22 left as notes.
Line numbers are those of 69602b3a. All files are under whatifs/. Tests are in tests/test_last86_29dec.py.

The scene, painted and bait roads are switched off by default (SCENE_ON, PAINTED_ON, BAIT_CLIP_ON); the practice run switched the first two on. Posting by hand (POST_BY_HAND_ON) is on by default.

## The list, worst first

### 1. [MENDED] scenecut.py:1422-1424
- Wrong: A painted Short that opens with the spoken "What if" lead was drawn from the lead's own place in the long film. The pictures ran far ahead of the sound, whole shots were used untrimmed, and mouths did not follow the voice.
- Evidence: Practice Short 1 speaks of the street (57.0-79.75 s) but was drawn from 0 s: shots 0-20, 79.8 s of picture for 26.5 s of sound, kitchen on screen. Mend: painted_cut() cuts each view to the seconds its sound covers, puts the strongest shot under the lead, keeps each shot's clock, and drives mouths from the voice.
- Tests: test_a_painted_short_shows_the_pictures_of_its_own_seconds, test_a_trimmed_shot_keeps_its_own_clock_and_its_mouth_follows_the_voice

### 2. [MENDED] scenecut.py:1094
- Wrong: A two-row hook lay on top of the captions in the first seconds, so neither could be read.
- Evidence: Before: hook box y 1155-1468 over captions y 1347-1489. Mend: hook rows 1020-1300 (now y 1020-1298).
- Tests: test_the_hook_stands_over_the_captions

### 3. [NOTE] scenecut.py:357, 502, 852, 36
- Wrong: The Short ends on a turn, payoff or climax, not on an open question, and its picture and words do not point to the long film. The phrase "watch the full video" is stripped from hooks and titles.
- Evidence: Both practice Shorts close their small arc ("...every brick turns to feathers!", "...on the boss's shiny shoes!").
- Status: Left as a note: existing tests and scoring fix this ending design and ban that phrase (tests/test_sceneshort_27dec.py:252-255). The way to the long film is the description link (seo.py:111), the comment (ladder.py:706) and, on about half the scenes, where the film is found by name, an Instagram line (scenecut.py:164). Changing it is a design ruling.

### 4. [NOTE] scenecut.py:1506 (calls storyrun.seen)
- Wrong: The stillness gate of the finished file can hold scene Shorts back for good.
- Evidence: Practice painted Shorts measured 73.5% and 74.5% still before, 74.2% and 76.2% after, against a 25% limit (storyrun.py:16). They end as FILE_HELD; the owner gets one row with no Approve button (shorts2.py:3766).
- Status: Left as a note: the practice art is synthetic and its shots last 3.8 s, longer than the 1.8 s the planner allows a quiet shot, so this does not prove real films fail. The gate is outside this part and was not weakened. Worth watching on the first real Shorts.

### 5. [MENDED] paintcut.py:982
- Wrong: One shot that could not be drawn killed the whole painted Short.
- Evidence: Test: a broken second shot raised. Mend: the shot's place alone stands in with a slow push and a WARN is logged. If no shot at all can be drawn, it still raises.
- Tests: test_one_shot_that_cannot_be_drawn_does_not_lose_the_short

### 6. [MENDED] shorts2.py:441-443
- Wrong: With posting by hand (the default), the row was set POSTED before its Reels were queued. One failed write in between lost those Reels for good, silently.
- Evidence: Test. Mend: queue first, then mark POSTED; a failed queue write is tried again next tick.
- Tests: test_a_reel_of_a_film_put_up_by_hand_survives_one_failed_write

### 7. [MENDED] scenecut.py:1313
- Wrong: The cold-start film was returned by due() even when it had nothing left to cut, so no other film got a Short while it stood first.
- Evidence: Test. Mend: it is skipped when its scenes are done or it has none.
- Tests: test_a_finished_cold_film_does_not_hold_up_the_others

### 8. [MENDED] paintcut.py:532
- Wrong: Recomposing a running figure ignored its stride table, which alone moves it, so the runner kept the wide film's path and floor.
- Evidence: Test. Mend: a short run across the middle, on the new floor.
- Tests: test_a_runner_runs_inside_the_upright_picture

### 9. [MENDED] paintcut.py:933
- Wrong: Every view of a shot with several cuts was composed with the parent shot's layers and size.
- Evidence: Test. Mend: each view uses its own cut.
- Tests: test_each_view_of_a_cut_shot_is_composed_as_itself

### 10. [MENDED] paintcut.py:890-894
- Wrong: The last-resort stand-in picture could take a wide cut-out figure as the background place.
- Evidence: Test. Mend: a solid picture is preferred.
- Tests: test_the_stand_in_picture_takes_a_real_place

### 11. [MENDED] scenecut.py:1067, 1087
- Wrong: The 120 px side margins let words reach about x=948, inside the right button column.
- Evidence: Measured with a long hook: x to 948 before, 912 after. The practice captions themselves stayed inside (to x=901). Mend: separate 164 px margin both sides for hook and captions.
- Tests: test_words_stay_out_of_the_right_button_column

### 12. [MENDED] release.py:906, 915 (classifier of Meta errors)
- Wrong: Page and Instagram rate limits (codes 32, 613, 80001, 80002) and the daily publishing limit (subcode 2207042) counted as faults of the film; after 3 tries the Reel was FAILED.
- Evidence: Test. Mend: they count as passing, so the Reel waits and is tried every 6 h.
- Tests: test_metas_rate_limits_do_not_end_a_reel (5 cases)

### 13. [MENDED] shorts2.py:232
- Wrong: The comment on the hand-posting card (default road) had no link to the scene's long film.
- Evidence: Test. Mend: the same "Full story:" link the automatic comment carries.
- Tests: test_the_pinned_comment_of_the_hand_card_leads_to_the_long_film

### 14. [MENDED] scenecut.py:580-631
- Wrong: The two Shorts of one film could carry the same title.
- Evidence: Before: both practice Shorts had one title. Mend: a sibling's title is refused and the fallback takes a later line.
- Tests: test_two_shorts_of_one_film_never_share_a_title, test_the_fallback_title_is_not_the_siblings

### 15. [MENDED] publish.py:1290, 1315, 1319, 1339
- Wrong: A dead key (code 190) met while asking about an earlier container looked like "no answer yet". The key was not marked dead and nobody was told in the usual way.
- Evidence: Tests. Mend: reel_out raises meta_keys.Rejected; reel_there marks the key dead and still raises Unsure, as tests/test_twice_roads_24dec.py requires.
- Tests: test_a_dead_key_met_while_asking_is_known (4 cases), test_a_dead_key_met_in_the_list_is_marked

### 16. [NOTE] scenecut.py:844
- Wrong: The first words heard are the film's "What if" question, about 3.6 s in the practice Shorts, before the scene's own line.
- Evidence: Both practice Shorts have pre=True.
- Status: Left as a note: ruled and pinned by tests/test_upright_27dec.py:220. The picture under it is now the strongest shot. When that is also the first shot of the body, the same shot starts twice in a row, as seen in both practice Shorts.

### 17. [MENDED] publish.py:1323
- Wrong: A kept Instagram container that answered with an error after its 24 hours waited forever.
- Evidence: Test. Mend: after a day the account's list decides whether it is out.
- Tests: test_a_kept_container_that_no_longer_answers_after_a_day_is_settled

### 18. [MENDED] publish.py:1568
- Wrong: A Facebook Reel with an error in its publishing phase was returned as sent when the video was "ready"; expired and upload_failed waited ten minutes and went on.
- Evidence: Test. Mend: these raise.
- Tests: test_a_facebook_reel_that_failed_to_publish_is_no_success (3 cases)

### 19. [MENDED] scenecut.py:1381, 1434
- Wrong: Of a Short spanning two places only the first was recorded as taken, so the next Short could reuse the second.
- Evidence: Test.
- Tests: test_both_places_of_a_made_scene_count_as_taken

### 20. [MENDED] publish.py:1350
- Wrong: One lost status poll dropped an Instagram container already uploaded and cost a try.
- Evidence: Test. Mend: up to 3 lost polls in a row are tolerated.
- Tests: test_one_lost_poll_does_not_drop_the_container

### 21. [MENDED] clips.py:278
- Wrong: A clip maker that won a paid test kept its seat after it had a disqualifying issue, such as a lost licence.
- Evidence: Test.
- Tests: test_a_test_winner_that_lost_its_licence_loses_its_seat

### 22. [NOTE] scenecut.py:483-495
- Wrong: The fallback hook cuts a clause at six words and can leave half a sentence.
- Evidence: Practice hooks: "EVERY LIE YOU TOLD TURNED" and "HERO JUMP".
- Status: Left as a note: this fallback shows mainly when the hook writer gives nothing, as offline with no key. Finding whole clauses by rule is guesswork.

### 23. [NOTE] paintcut.py:660-670
- Wrong: In a two-figure shot the second figure is small and partly hidden behind the first.
- Evidence: After frames, Short 1 at 0-8 s and Short 2 at 8-11 s.
- Status: Left as a note: the near-and-far layout is pinned by tests/test_paintcut_28dec.py:210.

### 24. [NOTE] paintcut.py:552-563
- Wrong: A flying thing is half cut off at the frame edge as it enters.
- Evidence: After frames, Short 2 at about 12 s.
- Status: Left as a note: only its landing point is held inside the safe area; an entrance from the edge is brief and partly intended.

### 25. [NOTE] paintcut.py:532-548
- Wrong: A many-pose figure is measured on one pose's box, so a wider later pose can come near the edge.
- Evidence: Walk of the code; in the practice frames raised arms stayed inside.
- Status: Left as a note: not seen failing in the practice frames.

### 26. [NOTE] scenecut.py (stage road, drawn by comicstage)
- Wrong: On the stage road two faces overlap in several sampled frames.
- Evidence: 12 sampled frames of one stage Short, drawn at one frame per 2 s.
- Status: Left as a note: the staging and camera live outside this part.

### 27. [NOTE] scenecut.py:1374-1400
- Wrong: An error before a scene's tries are counted is only logged by run(), and the same film comes up again.
- Evidence: Walk: run() at 1357-1358 counts nothing.
- Status: Left as a note: most causes there are passing outages (Drive, store). Counting them could give up a good film for good. The owner hears through facts.py:121 once Shorts are 4 behind.

### 28. [NOTE] publish.py:1306, release.py:505, 1004
- Wrong: A container for which the publish call went out but no clear answer ever comes keeps the Reel waiting without end.
- Evidence: Walk. release.unanswered (release.py:515) gives one weekly line.
- Status: Left as a note: giving up or resending risks a double post, which this design guards against.

### 29. [NOTE] release.py:949-961
- Wrong: When a dead key is replaced, only the two newest waiting posts per platform are kept; older ones are skipped.
- Evidence: Walk of the code.
- Status: Left as a note: deliberate and outside the listed files.

### 30. [MENDED] scenecut.py:1496
- Wrong: Finishing a painted Short built the stage paper, which it then did not use; an error there lost the Short.
- Evidence: Test.
- Tests: test_a_painted_short_is_finished_without_the_stage_paper

### 31. [MENDED] shorts2.py:247
- Wrong: The substring "pin" (spinning, pink) in a title dropped the comment line from the hand card.
- Evidence: Test.
- Tests: test_a_title_with_pin_inside_keeps_the_comment_line

### 32. [MENDED] meta_keys.py:16
- Wrong: The renewal steps did not ask for instagram_manage_insights, so a renewed key could not read Reel plays.
- Evidence: publish.py:1477 names that right.
- Tests: test_the_renewal_steps_ask_for_the_right_the_plays_need

### 33. [NOTE] meta_keys.py:144
- Wrong: With no known end date there is no warning before the key ends. Without META_PAGE_APP_ACCESS the end date cannot be read (drift.py:1757-1759).
- Evidence: Walk.
- Status: Left as a note: the owner still hears once the key is refused. Closing it needs that extra key, which this job cannot supply.

### 34. [NOTE] release.py:983, 1267, 1310
- Wrong: A Reel SKIPPED for a wrong file fit, or after an unanswered look at the account, gets no NeverWentUp memo.
- Evidence: Walk. It appears only as "not sent" in the release summary (release.py:1445).
- Status: Left as a note: outside the listed files and deliberate in form.

### 35. [NOTE] publish.py:1516, 1571
- Wrong: The Facebook readback counts "ready" as published, and a Reel still processing after 10 minutes goes on with a log line.
- Evidence: Walk.
- Status: Left as a note: failing such a Reel could resend or lose one that is about to appear.

### 36. [NOTE] scenecut.py:1409, 1442
- Wrong: A scene given up after 3 tries is only logged.
- Evidence: Walk.
- Status: Left as a note: the monthly shortfall is told at facts.py:121.

### 37. [NOTE] paintcut.py:938
- Wrong: A view that cannot be recomposed falls back to a plainer one with no log line.
- Evidence: Walk.
- Status: Left as a note: the picture still appears.

### 38. [NOTE] scenecut.py:157-164
- Wrong: Which scenes carry the Instagram search line depends on the film's index in a list that shifts when a newer film arrives.
- Evidence: Walk.
- Status: Left as a note: pinned by tests/test_igsearch_28dec.py:75-77.

### 39. [MENDED] scenecut.py:563
- Wrong: Operator precedence made "None" a recent hook and ignored the top-level hook.
- Evidence: Test.
- Tests: test_a_record_without_a_hook_adds_none

### 40. [NOTE] shorts2.py:2101, 2104
- Wrong: The older caption writer uses 60 px side margins and can print 59.999 s as "0:00:60.00".
- Evidence: Walk.
- Status: Left as a note: used only for plans without scenes (shorts2.py:2734); margin changes there risk pinned layouts.

### 41. [NOTE] cta.py:205
- Wrong: When no calm slot exists within 8 lines, the ask goes at the target slot anyway, possibly on a peak.
- Evidence: Walk.
- Status: Left as a note: dropping the ask instead changes intended behaviour.

### 42. [NOTE] meta_keys.py:45
- Wrong: An old date-only key row ends at 00:00 UTC (05:30 IST) of that day.
- Evidence: Walk.
- Status: Left as a note: errs on the early side.

### 43. [MENDED] baitclip.py:290 (off by default)
- Wrong: After a lost answer to the publish call, the next try posted the bait clip again.
- Evidence: Test. Mend: the earlier container is asked about first.
- Tests: test_a_bait_clip_is_never_posted_twice_after_a_lost_answer

### 44. [MENDED] baitclip.py:313-320 (off by default)
- Wrong: One film without a usable bait clip, or with a lasting error, was retried forever and blocked all later films.
- Evidence: Test. Mend: wait 20 h after a failure, give up after 3.
- Tests: test_a_film_without_a_bait_clip_gives_way_to_the_next

### 45. [MENDED] baitclip.py:50 (off by default)
- Wrong: A story moment tied to a word, as filmlaws writes it, crashed the pick.
- Evidence: Test.
- Tests: test_a_moment_named_by_its_word

### 46. [MENDED] baitclip.py:92 (off by default)
- Wrong: The strength of a deed lowered its score.
- Evidence: Test.
- Tests: test_of_two_deeds_at_one_second_the_stronger_opens

### 47. [MENDED] baitclip.py:59 (off by default)
- Wrong: Actions written as "action" on stage rows were not seen as deeds.
- Evidence: Test.
- Tests: test_a_stage_action_is_a_deed

### 48. [MENDED] baitclip.py:119 (off by default)
- Wrong: A shot with several views had one focus for all of them.
- Evidence: Test.
- Tests: test_each_cut_view_has_its_own_focus

### 49. [NOTE] baitclip.py:85 (off by default)
- Wrong: The speech of a bait clip may stop after any word, mid-sentence.
- Evidence: Walk.
- Status: Left as a note: off by default; narrowing the ends could leave films with no clip.

### 50. [NOTE] baitclip.py:304 (off by default)
- Wrong: A bait clip that failed to post, or is now given up, is only logged.
- Evidence: Walk.
- Status: Left as a note: off by default and an extra clip beside the film.

Nothing wrong found in cutout.py or in notify.py's cards for these roads.

## Practice Shorts

Setup: the story and timing of tests/test_sceneshort_27dec.py (_rich_film) with the synthetic painted art of tests/test_paintcut_28dec.py, one 3.8 s shot per line, each place tinted its own colour. Cut offline by scenecut.run itself. Hook and title came from the code fallback, as no model runs offline. Only the door, budget and "long film is public" checks were stubbed.

- Short 1: lines 15-20 (street), 26.5 s.
- Short 2: lines 2-8 (kitchen, then hall), 30.3 s.
- Contact sheets: one 270x480 frame per second plus the last frame; Short 1 above Short 2.

Button zones used on 1080x1920, drawn red: right edge x >= 916 (last 15%), bottom y >= 1536 (last 20%).

| Check | Before | After |
|---|---|---|
| Right pictures | Both Shorts start in the kitchen; Short 1's street is never shown | Street for Short 1; kitchen then hall for Short 2, in step with the words |
| Face or deed centred | Main figure centred, or left of centre with the second behind | Same |
| Cut off | Close-ups crop the body; entering thing half off at the edge; side figure partly hidden | Same; no head is cut off |
| Overlap of words | Two-row hook (y 1155-1468) covers captions | Hooks in y 1020-1298; captions y 1347-1489, outline included |
| Words under buttons | Practice words inside (captions x 182-901); a long hook reached x=948 | Same captions; that long hook ends at x=912 |
| Opening | Spoken "What if" over the film's opening shots | Same spoken lead over the strongest shot; when that is the body's first shot it restarts at about 3.8 s |
| Ending | A closing beat, no open question | Unchanged (entry 3) |
| Titles | Identical | Different |
| Gate | Held: 73.5%, 74.5% still | Held: 74.2%, 76.2% still (entry 4) |

## The road to Instagram and Facebook

- Post twice: prevented. release._claim (release.py:449) gives one run the job. _mark (494) records the container before the publish call; a timeout becomes Unsure (1004) and _ask_reel (499) asks about that container on the next pass. _file_out (929) refuses the same file under another record. reel_there checks the account's list before sending for films put up by hand. A duplicate avoided this way is a log line. Gap mended: bait clips.
- Post never: with Meta not connected the record is OFF and counted as "not connected" (release.py:981, 1444). Gaps mended: lost hand-road queue write, stalled kept container. Remaining: unanswered container, SKIPPED without memo.
- Key ends: reminders 21, 10 and 3 days ahead, one card per key and one mail per reminder (meta_keys.py:139). A refused key (190) is marked dead, Reels wait, and the key is asked again once a day (meta_keys.py:95). No automatic refresh; the owner renews it. Gap mended: refusal met while asking about a container.
- Still working: Instagram is polled 60 times at 10 s (publish.py:1349); then the container is kept and asked each tick for up to 24 h, after which the account list decides. Facebook waits 60 polls and goes on. A waiting container is mentioned in the weekly line after a day.
- Refusal: 3 counted tries (RELEASE_TRIES_MAX), then FAILED and an owner-visible P1 memo, NeverWentUp (release.py:1308-1337). Passing errors wait and retry every 6 h, and fail if a later film got through (1009-1012). A file outside Meta's limits (publish.py:1383) is SKIPPED, mentioned in the release summary only. The YouTube post is unaffected in all cases.

## Decisions

- Edited two lines of release.py, outside the listed files, because that is where Meta errors are classified.
- Kept the spoken lead and the ending design, both fixed by existing tests.
- Used symmetric side margins so words stay centred.
- A broken single shot is replaced; no picture at all still stops.
- reel_there keeps raising Unsure on a dead key and marks it dead, to leave an existing test as it is.
- No price limit was raised and no existing test was changed.
- The offline harness and fonts stay out of the patch.

## Tests

New tests in tests/test_last86_29dec.py: 40 red on 69602b3a, 40 green after.

- test_a_painted_short_shows_the_pictures_of_its_own_seconds: red -> green
- test_a_trimmed_shot_keeps_its_own_clock_and_its_mouth_follows_the_voice: red -> green
- test_one_shot_that_cannot_be_drawn_does_not_lose_the_short: red -> green
- test_the_hook_stands_over_the_captions: red -> green
- test_words_stay_out_of_the_right_button_column: red -> green
- test_a_runner_runs_inside_the_upright_picture: red -> green
- test_each_view_of_a_cut_shot_is_composed_as_itself: red -> green
- test_the_stand_in_picture_takes_a_real_place: red -> green
- test_two_shorts_of_one_film_never_share_a_title: red -> green
- test_the_fallback_title_is_not_the_siblings: red -> green
- test_a_record_without_a_hook_adds_none: red -> green
- test_a_finished_cold_film_does_not_hold_up_the_others: red -> green
- test_both_places_of_a_made_scene_count_as_taken: red -> green
- test_a_painted_short_is_finished_without_the_stage_paper: red -> green
- test_the_pinned_comment_of_the_hand_card_leads_to_the_long_film: red -> green
- test_a_title_with_pin_inside_keeps_the_comment_line: red -> green
- test_a_dead_key_met_while_asking_is_known[instagram-False-False]: red -> green
- test_a_dead_key_met_while_asking_is_known[facebook-False-False]: red -> green
- test_a_dead_key_met_while_asking_is_known[instagram-True-False]: red -> green
- test_a_dead_key_met_while_asking_is_known[instagram-True-True]: red -> green
- test_a_dead_key_met_in_the_list_is_marked: red -> green
- test_a_kept_container_that_no_longer_answers_after_a_day_is_settled: red -> green
- test_one_lost_poll_does_not_drop_the_container: red -> green
- test_a_facebook_reel_that_failed_to_publish_is_no_success[status0]: red -> green
- test_a_facebook_reel_that_failed_to_publish_is_no_success[status1]: red -> green
- test_a_facebook_reel_that_failed_to_publish_is_no_success[status2]: red -> green
- test_metas_rate_limits_do_not_end_a_reel[{'code': 32}]: red -> green
- test_metas_rate_limits_do_not_end_a_reel[{'code': 613}]: red -> green
- test_metas_rate_limits_do_not_end_a_reel[{'code': 80001}]: red -> green
- test_metas_rate_limits_do_not_end_a_reel[{'code': 80002}]: red -> green
- test_metas_rate_limits_do_not_end_a_reel[{'code': 9, 'error_subcode': 2207042}]: red -> green
- test_the_renewal_steps_ask_for_the_right_the_plays_need: red -> green
- test_a_moment_named_by_its_word: red -> green
- test_a_stage_action_is_a_deed: red -> green
- test_of_two_deeds_at_one_second_the_stronger_opens: red -> green
- test_each_cut_view_has_its_own_focus: red -> green
- test_a_bait_clip_is_never_posted_twice_after_a_lost_answer: red -> green
- test_a_film_without_a_bait_clip_gives_way_to_the_next: red -> green
- test_a_test_winner_that_lost_its_licence_loses_its_seat: red -> green
- test_a_reel_of_a_film_put_up_by_hand_survives_one_failed_write: red -> green

Neighbouring tests: 98 files, 1757 passed, 2 failed, 0 skipped. In test_judge_here only the tests on ffmpeg reach were run: one first, counted again among the three at the end, so 1756 distinct tests passed.

The 2 failures fail the same way on 69602b3a and concern price makers: test_steady2_24dec.py::test_2_every_maker_a_short_buys_from_is_read and ::test_2_the_tick_reads_it_once_a_day_before_it_starts_a_short.

Skipped tests: none. ffmpeg, espeak-ng, fonts-dejavu-core and the Anton and Inter fonts were provided.

## Not proved

- Real Meta responses; everything ran on fake HTTP and the test store.
- Real painted art and model-written hooks.
- YouTube's actual overlay, which varies by phone; the zones are assumptions.
- The stage road beyond 12 sampled frames of one Short.
