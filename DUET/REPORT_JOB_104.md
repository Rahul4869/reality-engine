# Report, job 104: what a hostile reader found in the line 89, 91, 95, 97, 92

Branch duet/job104-mends-b from duet/job101-openings (6e3b342). Red = the new test on a git-archive copy of 6e3b342; green = on this branch.
Tests: tests/test_job104_mends_b.py (10) and tests/test_daytwo_27dec.py (one new, one changed). Machine: Python 3.13, cv2, soundfile, dill and
time-machine NOT installed (the owner's yes to install was asked, not yet given): empty stand-ins outside the repo; every test of this job needs none of them.

What a viewer or the lonely channel gains: no clip and no ideas round paid twice, no own Short money line passed, a title and cover never changed on a film
that may have been seen, the first painted film's private look kept for the next one, a pause's warnings not lost, a month set to no film makes none.

1. Clips paid twice. whatifs/ownshort.py:489 the move state is p["move"] on the paper; :564 clips bought but not yet looked at live in one["bought"], kept after EACH
   bought clip; a refused clip leaves it so the second try buys it again. The machine road (paintalive.phone) keeps its alive_asked on the same paper now too.
   Red/green: test_a_later_step_that_fails_never_buys_the_clips_again (red: 10 buys in two visits; green: 5).
2. Rows "ID|part" not counted. whatifs/ownshort.py:69 counts by ep.split("|")[0]. Other sums of the own road: _spent (comicfilm._spent and _out) split already;
   no other sum of Cost_Log in ownshort.py. test_the_own_money_counts_rows_written_as_id_and_part (red: Rs 0; green: Rs 500).
3. A seller's timeout taken as a refused proof. whatifs/ownshort.py prove(): a clip not delivered is kept as missing, bought proof clips stay on the paper (one["proof"]),
   the next visit buys only what is missing; the Short's own TRIES (3) are the end. Only a clip LOOKED AT and refused switches off (:541-548). :450 a Short left in
   st["now"] while OWN_SHORTS_ON is FALSE is laid aside once (failed: "switched off"). test_a_proof_clip_the_seller_did_not_deliver_is_no_refusal,
   test_a_short_left_half_made_while_the_switch_is_off_is_laid_aside (both red: switch FALSE and card / the half-made one stays).
4. "Shown to nobody" with no reader. whatifs/daytwo.py:112 _others_there, :526: no row counts as nobody only when the Reach reader holds rows of OTHER films for the
   film's day 0 to FIRST_DAYS. test_shown_to_nobody_counts_like_under_200 changed (a row of another film on N1's days); new test_no_row_is_no_proof_that_nobody_saw_it
   (red: N1's title and cover changed; green: untouched).
5. A dated first film counted as POSTED. whatifs/comicfilm.py:3484 FIRST_DATED = "PRIVATE (dated: it opens at its hour)", set by first_wait (:3513) with first_dated on its
   send record; seen_public makes it POSTED when YouTube shows it public. Readers checked: hold_dated takes its date in a pause (:3762), resume_dated gives it back as
   FIRST_DATED, publicdoor._comps_public keeps its place in the month (publicdoor.py:274), held_on_purpose/coming/meant_private read it as private (PRIVATE prefix),
   so it is not lost, not uploaded again, not failed. test_a_first_film_that_is_only_dated_stays_the_first_until_it_is_seen_public (red: no FIRST_DATED / POSTED).
6. Pause warning marked OPEN. whatifs/notify.py:1206 a PAUSE_TELLS card in a pause that went out on no road stays QUEUED, as a hit does.
   test_a_pause_warning_that_reached_him_on_no_road_stays_queued (red: OPEN).
7. Ideas round paid twice. whatifs/comicidea.py:901 _today counts India's day; needed(now) (:345) hands the run's now to round_day; weekly passes it.
   test_the_ideas_round_is_paid_once_on_its_india_day calls weekly() twice on one India day (red: two rounds; green: one).
8. 0 in COMIC_FILMS_BY_MONTH. whatifs/push.py:96 _by_month(zero=True) keeps 0 for this cell only; governor.comic_month asks it. test_a_month_set_to_zero_makes_no_film (red: 5).
9. Closed issue kept closed. whatifs/notify.py:1646 the 24-hour rule holds only while the newest issue of the kind is OPEN (its state, never its title).
   test_a_closed_alarm_issue_opens_again_for_a_new_card_of_its_kind (red: nothing sent; green: reopened, and still quiet while open).
10. facts.held: NO FAULT. A new film is begun only when no film is in the making (comicfilm.py:4648, p = current() or begin(...)), and begin() takes a film that
    stopped for money before anything new (comicfilm.py:185, _owed first). So no new film can start on money a begun film still needs.
11. The run's own now. comicfilm.room and facts.py (113, 261) already pass it on this branch; the one read left was governor.max_long_videos -> comic_month() with no now,
    used by long_kept: governor.py:396 max_long_videos(now), long_kept passes it. test_the_films_kept_for_a_month_read_that_months_own_count (red: TypeError / 5).

Cost a film: nothing new; fewer double purchases. No new paid call, no limit raised. Cells to set: none. Plan guard GREEN. gen_docs: SYSTEM.md unchanged; MONTH_MONEY.md moves the same way on the start commit on this machine, so it is not committed.
NOT proven without a real film: HeyGen's real files and timeouts; YouTube's answer for a dated private film and its public hour; GitHub's issue states;
when the Reach reader really writes its rows. Tests of cv2/soundfile files could not run here (stand-ins): the desk's whole suite decides.
