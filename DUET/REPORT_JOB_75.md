REPORT JOB 75 (comic ideas), 25 Dec 2026. Branch duet/job75-comicidea from 4b3928b9. No pull request, nothing merged. WI_FAKE=1, offline, no key, no paid call.
Red = the new tests on a git-archive copy of the commit before; green = on the commit.
1 LONG HITS 8f45196: smallwatch.long_hits(vids, now): longer than SHORT_MAX_S, 60,000 views or more, at least 3 times the middle of the long uploads read, at most
  60 days old; fewer than 5 long uploads = none. Uses the uploads run() already read (no request); the middle lives in one local and is never kept, logged or shown.
  Shorts' part untouched. Red 6 failed / 1 passed (the Shorts-rows test is green on the base too, as it must be); green 7.
2 THE WISH 724b2de: comicidea.wish_of (the title once, one call, never asked again; at most 8 words; refused when 3 words in a row stand in its title, or unsafe) and
  file_wishes (row kind comicwish, json {"wish"} only). Red = collection error (module missing); green 12.
3 IDEAS 4ada190: make (12 ideas from up to 4 wishes, story_writer; the prompt lists only the words still allowed), screen (closed words; engine of the last 3,
  palette of the last 4, opening/ending of the last 2 comicrec rows, newest first; "What If You"; _share 0.6 against our last 20 comic films AND last 20 story rows,
  every waiting/taken idea and the batch itself; their titles: the round's long-hit titles and wordcheck.studied; unsafe words), judge (gem_pro through comicwrite's
  door: friend, loses, see; three yes stand; best first by its 1-10). Red 7 failed; green 19.
4 TAKEN b8999d3: untaken: demand._views_for('"title"'), 3 films or more = taken; a search that raises = not kept; at most 6 searches; stops once 3 wait.
  file_ideas: kind comicidea, json of the interface, state "waiting". Red 3 failed; green 22.
5 WHEN 362e4a4: comicidea.weekly from the end of smallwatch.run (its result unchanged; reference channels' long hits left out, as their Shorts). Only while COMIC_ON
  is TRUE (no cell = off), at most once in 7 days (a comicround row), and only when governor.extras_allowed(20) says yes. Purse: before each call, the larger of the
  round's own Cost_Log lines and the prices of its calls + this call's comicwrite.price (input + full answer) + the room kept for the ideas' two calls <= Rs 20.
  A broken round writes no wish and no idea and is one log line. Red 5 failed; green 27.
ONE ROUND: Rs 0.38 a wish (8 titles at most), Rs 7.16 the ideas, Rs 2.91 the judge = Rs 13.1 priced; held at Rs 20. YouTube: 0 more units for the long hits
  (same 2 a channel), up to 6 searches x 101 units (search 100 + videos 1) = 606 units, once a week.
BRUTAL TRUTHS (decide these):
- The Rs 20 does NOT hold the thinking room. models.ask gives each call 16,000 thinking tokens on top; full, a wish is Rs 19, the ideas Rs 45, the judge Rs 25.
  A hard Rs 20 needs a smaller thinking room for these roles (models.py or THINK_CAPS), not my files. Real calls rarely fill it; still, Rs 20 is not a ceiling.
- Policy: the ledger row of 23 Dec (ENFORCEMENT_MATRIX "never a usual, a ratio, a middle or a count over films") and this job disagree: long hits use a middle of
  one channel (in memory only) and "taken" counts films. Built as the job says; the owner should confirm the job wins.
- A broken round still writes its comicround row when it made a call or a search, so it cannot spend again every day (safer reading of "changes nothing").
SAFER CHOICES WHERE THE JOB IS SILENT: the wish asks story_reader; at most 8 titles a round, most viewed first; the newest 4 wishes feed the ideas; our last 20
  films = comic films and Shorts' stories; their long-hit titles are also screened against.
NOT CHECKED: no real channel, model or search was asked (stand-ins only). Our own list of refused ideas is not in the repository, so code cannot read it.
  "The odd half last" is told to the writer, not counted. _views_for sees only films of the last DEMAND_LOOKBACK_DAYS and the first 10 of its search.
  In fake mode _views_for always returns 5 films (every title taken) and fakes.py has no comic replies (not my file): a fake round keeps no idea.
LEFT FOR OTHERS: COMIC_ON cell (job 74), comicrec rows (jobs 73/74), costguard.lines row, ENFORCEMENT_MATRIX row and gen_docs (not my files).
SUITE: the whole suite (12,689 tests) is too slow on this machine (video tests, hours), so the 115 files that touch smallwatch, the comic code, the
  money and protected lists, the docs and the repo-wide scans were run: 3,665 green, 53 red in 19 files. 18 of those files are red the same way on 4b3928b
  (library versions here, cv2 without CascadeClassifier, SYSTEM.md stale, tools/paper_rows.py docstring). The one red that is ours: tests/test_job63_repairs.py
  test_every_file_that_pays_stands_on_the_list now names whatifs/comicidea.py beside comicshots, comicwrite and storylife (tools/repair.py is not my file).
  tools/plan_guard.py: only the base's paper_rows fault.
