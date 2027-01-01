# Report, job 107: alone for months without a flood of cards, and no door shut for good

Branch duet/job107-quiet-alone from duet/job104-mends-b (duet/job106-one-line did not exist at the start; day list C names job 104's branch).
Red = tests/test_job107_quiet_alone.py on a git-archive copy of job 104's last commit (02d3272); green = here. 9 of its 10 tests red there; the 10th
(drift.gone tells once a day) is the road point 3 leads into and was green before. Packages of DAY_RULES installed (the owner's yes, 03:24 UTC).

1. THE FLOOD. whatifs/notify.py:812 away(): a card that asks has waited 3 days (AWAY_DAYS) and he answered nothing since (a tap or typed answer;
   closed by itself does not count). notify.py:781-796: while away, every card that is no alarm is written as before (its default still runs, the
   dashboard holds it) but goes on no road (channel "away": no mail, no push, no publish of its own). Alarms (class alarm and PAUSE_TELLS: recharge,
   expiry, Meta key, credit, pipeline stop) keep job 91/97's road and are not counted. The ONE plain message a day is the morning message
   (digests.py:238): it opens with notify.away_text (:824), the day's three lines: what went up, what was learned, how many questions wait.
   The "N decisions need you" message waits (digests.py:286); the Tue/Sat/Sun digest waits (notify.py:1500). POST_BY_HAND_ON: away ends the 24 hours,
   a Short goes up by itself at its own hour, never beside another film (shorts2.py:417). His first answer brings the old way back.
   Tests: test_three_days_without_an_answer_hold_every_card_but_the_alarms, test_one_plain_message_a_day_and_the_first_answer_brings_the_old_way_back,
   test_three_days_without_an_answer_end_the_24_hours_of_post_by_hand (all red before).
   tools/alone60.py short (14 days from 2 Jan, nobody answers after Resume, all faked): before 22 WhatsApp + 32 mails = 54; after 20 + 28 = 48.
   From 9 Jan (away) each day brings the morning message alone; the daily "Nothing has gone out" line is the pipeline_stop alarm and stays, as asked.
   A first try that sent its own extra message a day gave 62 (more, not fewer): taken out, the morning message carries the lines instead.
2. META, CODE 190 ON ONE CALL. whatifs/meta_keys.py:52-66 a Page key refused on one platform's call is marked for that platform only (meta-dead:instagram);
   release.py:1031/1047, carousel.py:91/124, publish.py:1475 mark and read per platform, so Facebook goes on. meta_keys.ask_again (:124) asks again the
   same kind of call that failed: a free read of that platform's own account id (IG_USER_ID / FB_PAGE_ID), never /me, never a post; while it fails,
   meta_keys.remind keeps ONE open card (kind meta_key_renewal, which rings through its GitHub issue as job 97 set); the day it answers the mark goes and
   the card closes. Tests: test_a_190_on_instagram_stops_instagram_alone_and_facebook_goes_on, test_the_test_asks_the_kind_of_call_that_failed_... (red).
   release._trim_meta_backlog leaves a platform that still waits alone, settle skips by each platform's mark: test_what_waits_for_a_refused_platform_...
   (red). What waited then goes out by settle's own order and pace (the newest two a platform, nothing twice); that pace itself is not re-proven here.
3. THE JUDGE'S MODEL IS GONE. whatifs/models.py:1812 _look_gone: a look (ask_vision, ask_video: the Shorts' and the films' eyes) whose model answers 404
   walks the road a text call walks: models._refresh_models -> discover_models -> drift.revive, the role's next model of its OWN tier that answers a
   one-token call is switched in and the look is asked once more; none = drift.gone, one card the same day. The settings hold no "second model" cell,
   so the role's own tier list is its second model. A look with no answer stays None: nothing is passed unjudged; long films go on as now.
   Tests: test_a_look_whose_model_is_gone_asks_the_roles_next_model_once, test_with_no_successor_the_look_walks_... (red: no walk, no card).
4. A COST ROW WRITTEN TWICE. whatifs/core.py:2898 cost_rows(): core._spend_base's rule (one cid once, rows without a cid all count) as one helper.
   The sums that decide a STOP now use it: a film's (comicfilm._spent had it; governor.trial_starts and _paid_for; storyrun.past_inr), a month line's
   (governor month_spend_of, breakout, quality, maint, specials, builds; specials.spent_this_month; push.winner_spend), the month (_spend_base).
   A Short's stop is comicfilm._spent + _out (ownshort). A seller's stop is the money door (governor), so it follows. A day's stop: none sums Cost_Log.
   Only truer: test_a_row_written_twice_counts_once_in_every_stop_and_a_second_purchase_still_counts (red: 240 for 140; a second cid still counts).
5. THREE TICKS CUT BY 15 MINUTES: NOT MEASURED. In the 14-day plays (before and after) no tick was cut; the longest took 3.8 minutes. Job 89 saw the
   cut at publish.py:857 of its branch (yt_read on the stand-in world, i.e. where the clock ran out, not a slow step of its own). The 60-day play takes
   about 2.5 hours here and was not run, so which step eats the 7 to 8 minutes is not known and nothing was moved to the next tick.

Cost a film: Rs 0 new. No new paid call (the look asked once more is the same look of a new model at its own price), no limit raised, no new cell
or switch. Cells to set: none. Plan guard GREEN; gen_docs leaves SYSTEM.md as it is (MONTH_MONEY.md moves the same way on the start commit here).
Tests here: the new file (10) and 197 files that name what changed (4,781 tests), beside job 104's branch: no new failure. Five older tests asked
for the old rules and were changed: test_last86_29dec (a 190 on Instagram's list marks Instagram), test_asks_22dec (3) and test_silentmonth_27dec
(the evening list's own rules, with him answering). Red on job 104 as well, not touched: test_v12_owner (own_proof, job 92), test_v12_floor
(test_alone60_job89's skipif), test_rehearse_22dec, test_stage1b j4, test_seams_26dec (2), test_nowait's practice month, test_asks' who_watches.
The whole suite is the desk's.
NOT proven without a real film: Meta's real answers for a refused Instagram call and its account read; Google's real 404 and model list;
the morning message on a real phone; what real GitHub ticks cost in minutes.
