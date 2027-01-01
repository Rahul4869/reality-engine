# Report job 105: the second reader's points on line A (88, 93, 96, 98, 99, 103)
Branch duet/job105-mends-a = duet/job103-phone 475f269f + job 99 (41285d9, cherry-pick -x) + 15 commits (one takes point 3 back). Day list B, last hour 06:00 UTC.
12 points were made red first, mended, then green; point 3 is no fault (below). No new Settings cell, no new paid call, no cell to set.
1 (scenecut.py:138 _yt_count, :149 _yt_turn, called when a piece begins; _closed keeps yt/free): a piece's YouTube turn is decided when it
  begins, from the good pieces that really went to YouTube. If the first fails, the third moves up: YouTube still gets the best two.
  test_job105_youtube::test_when_the_first_piece_fails_the_third_moves_up_and_youtube_still_gets_two (red: False is True).
2 (same place): an ordered follow-up and a follow7 extra always go to YouTube and do not count against the two.
  test_an_ordered_follow_up_goes_to_youtube_even_after_the_best_two, test_a_follow_up_made_already_does_not_count_against_the_two,
  test_a_follow7_extra_goes_to_youtube (all red: False is True).
4 (release.py:1133-1141 _same_day): job 95's branch is not in this line; the rule here is release._same_day (two pieces of one film never
  on one India day). Day 6 over a planned day 5 was right already (test passes on the old code). The fault: a piece with no YouTube turn
  was never counted. Now its Instagram/Facebook post counts. test_a_piece_with_no_youtube_turn_still_counts_as_a_post_of_its_film (red).
3 NO FAULT, nothing changed (a mend was tried and taken back, commit d6c6451): the shared-month guard stands in room() (scenecut.py:66-77,
  K38e): a 2nd or 3rd piece only while PA.spare_usd() (month's machine less FILM_USD for every long film to come) holds a first Short for
  every film to come plus one; _run refuses under SHORT_USD. No road moves a Short without its own machine order, so the old views guard
  would only lose the 2nd and 3rd of an unwatched film: test_k23_second_pass (Job 88 rule) went red with it.
5 (scenecut.py:800 marks_of returns None on a refused check or failed call; _run keeps only a real answer; MARKS_TRIES 3 at :739):
  asked again at the next piece, 3 times in all, then the present search. 3 tests in test_job105_month (red: [] is None, asked once only).
6 (comicfilm.py:4598 _first_next follows begin()'s own order, read only): 3 tests that call room() then begin() (red: assert not True).
7 (comicfilm.py:4617): the last place is kept for a hit only when the month has more than one film. test_a_month_of_one_film_is_not_kept_for_a_hit.
10 (comicfilm.py:1709 _untouched_voice): the voice is kept untouched beside the lifted one; a second sound() lifts from the untouched one.
  test_the_sound_made_twice_lifts_the_deep_voice_once (red: lifted again).
8 (builds.py:1097 _film_look): a second reader that says "wait" or nothing ends in the owner's Merge card REPAIR_WAIT_H after its first
  reading; the paid reader is asked no more. test_job105_repairs::test_item8_... (red: no card at hour 73.5). builds.py is PROTECTED.
9 (builds.py:971 _repair_held, film road): any added or removed line that matches tools/repair.py's delete words holds the repair.
  3 cases (a delete aimed elsewhere, a wider rmtree, a delete taken out), red then green. tools/repair.py itself unchanged.
11 (phonesound.py:95 _is_nar, used in deep_lines and voice_measure): empty and NARRATOR, any case and blanks, are the narrator. 2 tests.
12 (stagesound.py grows, about 524): the great moment's build is placed first, a small one keeps its build only 0.5 s before it. 1 test.
13 Tests made real: test_job96_question runs _finish to join(); test_job88_pieces "asked once" runs two real _run visits through the gate;
  test_job98_stops "a fault from outside" runs CF._film with an outside fault. Each was shown to fail when its guard is broken.
  test_job105_join runs scenecut.join() with real ffmpeg 16 times (hook, question, words file, turn on/off): all chains make a whole file.
TESTS (own workspace, Python 3.11, WI_FAKE=1): the 6 new files + 88/96/98/99: 76 passed. plan_guard GREEN. gen_docs rewrites
  docs/MONTH_MONEY.md the same way on the untouched base, so it is left out. Wide run stopped at 05:40 UTC: 206 of the 480
  files naming a changed module, one by one: 3466 passed, 22 failed (21 the same on the untouched base; 1 was point 3's tried mend, now green),
  3 files cut at 10 minutes with no red (realwalk_28dec, comiccheck, k27_reach). The other 274 files were not run in time.
Faults already on the base, not from this job: test_upright_27dec, test_seams_26dec (no node three.js here), test_last86_29dec,
  test_nowait_29dec, test_long_road, test_longlife_26dec, test_comicfilm (4-5), test_paidtwice_29dec (5), test_clickrules_26dec (2),
  test_film1parts_27dec (2), test_clickkept_29dec, test_family_27dec (2).
Cost a film: 0 new rupees; point 5 can ask the writer's small marks call up to 3 times (inside the film's own stop); point 8 ends a paid asking.
NOT proven without a real film: real YouTube/Instagram posting order, real machine months, real voices heard on a phone, a real repair.
