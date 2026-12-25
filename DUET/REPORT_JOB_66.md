REPORT JOB 66 - what the pipeline does when a model ends (branch duet/job66-switches from a5cc4b02; no pull request, as the job says)
Tests: tests/test_job66_switches.py (35), each red on a git-archive copy of the commit before its part, green after; WI_FAKE=1, no key, no paid call. The task's USD 160 stop cannot be read from here; nothing paid was started.
1 MENDED (3e5cf0b6, 2db94b15). drift.judge_ends reads Google's page of ending models once an ISO week (cell JUDGE_ENDS_READ) through drift._fetch_page, free;
  drift.ends_of takes the shutdown cell of the row whose FIRST cell is the model; discover writes it with drift._expiry. Page read 25 Dec (a stored copy
  of https://ai.google.dev/gemini-api/docs/deprecations): tables Model | Release date | Shutdown date | Recommended replacement, days "Month D, YYYY" or
  "Month YYYY". Safer way: a month alone counts as its first day. Tests: right day, right model; a replacement row gives nothing; another form gives
  nothing and one log line; the second reading in a week asks nobody; a page not read is read again at the next look; with WI_FAKE=1 the page is never fetched.
2 MENDED (b1f5cf31, 2db94b15, b9a2ce95). New whatifs/judgenext.py, called in the judge's job after smallproof.run (cli.py:368); judgejob.start starts that job when a look
  is owed, a Google key is set, and a day and the look's gap have passed since the last start (cell JUDGE_NEXT_AT). It walks drift.gemini_roles "ranked" (no preview) and has the newest untried model sit smallproof's own
  exam (smallproof._one, new arg room) under mod._model and drift.forced, both given back in a finally. The row stands as a small_proof row under ITS
  model and version, so smallproof.counts reads it the day the role moves. drift.discover and drift.revive take the proven one before a newer one;
  drift.switch_text then sends a plain line (no tap, no proof fell). A miss is never asked again. None passed under 14 days: one card (the kind
  model_dead that already exists; no new kind, notify.py and plain.py untouched); caretaker's reminders of that day are tagged renewed so they never come as a second card. Money: Rs 60 a model (smallproof's own), Rs 120
  a month for both roles, a proof starts only where a whole Rs 60 fits; the door is governor.extras_allowed as in smallproof._one. Safer way: with no
  end known the first monthly look comes a month after this code first runs (tests/test_years_24dec.py pins that nothing is proven again while the paid
  exam stands). Tests: end on day 40, pass on day 5, takeover on day 40 with no second proof and no tap; misses then the next, one card; the month's
  limit; a crash in the middle gives the judge its own model back; filmjudge.version() and stillsproof.version() unchanged.
3 MENDED (79ab5517, efce4d8c). New whatifs/filmmodels.py: a 404, 410, "model not found" or "no longer available" in a maker's answer (order or result) is kept in
  cell CLIP_GONE with the day; StandIn.__init__ leaves that maker out, clips() notices it, anew() never takes a gone one. One line at the first end
  (which, who now, Rs more or less a film); both gone = Held and one card. scout.makers_week (weekly, free): listed active again = forgotten; an announced
  end told; a newer model of either maker one line each, never used. The price and text-length lines ask filmmodels.clip_maker() (storydirect.py:102,
  storyrun.py:44/46, storyshort.py:305/310, storypics.py:174/521): to the paisa as before while nothing ended (test). Tests: first gone; 429, 5xx, no
  connection, 422, 403, FAILED are no end; an end mid-film brings no second maker; both gone; back again.
  NOT REACHABLE: a 404 on fal's STATUS address (samplekinds._fal reads only the body and waits it out; samplekinds.py is not in this job's files).
4 MENDED (b6931433, e75a42c5). filmmodels.TABLE: writer, readers, gem_pro, gem_flash, picture maker, clip makers, voice, sounds and music, translator,
  viewer answers - each with the cell that names it, who notices, the film that day, who is told; filmmodels.unlisted turns a test red for a paid
  story-film cost line with no row. Open line found: the voice (eleven.speak reads a gone model as a refused voice: waits three days, then asks his other
  two voices, which a gone model refuses too; its card names voices). Mend in my files: scout.makers_week looks the pinned voice model up weekly and sends
  ONE card naming the model; the voice never changes. NOT MENDED: eleven's own wording and wait (its voice part is outside this job); its voice card may
  still come later as a second card. Sounds and music: a story film buys none (storysound plays our recordings and tune()). Both clip makers gone: no
  picture is bought for a film the bought makers would make (StandIn.__init__); a free machine's film goes on. The walk test calls each model's own
  handling on two days (not a whole film per model): made or waits, never two cards.
  newpicture.py: my list would call its maker() and listed(); done twice: its reading of Google's list and judgenext.candidates - one should serve both.
5 MENDED (9d77f9b3) and MEASURED. shorts2.stock now counts on_way's films: four too old to be sent or with a closed YouTube record are no stock, an
  APPROVED one is. Before the first push only POST_BY_HAND_ON reads FIRST_MOST: with it on (as in life g) two finished films wait, so a stock of four
  holds at two until the first push (shorts2.hand_full:170).
  Life g, same seed, stock 0 against 4 (21 days on 3c41339a; 34 days on e75a42c5, seeds 1 and 2):
  days seed stock | public made refused | longest silence | days with no film out | Rs booked | left waiting
   21   1    0    |   17    20     3    |     1.7 d       |          4            |   6081    |     1
   21   1    4    |   17    20     4    |     1.7 d       |          4            |   6093    |     1
   34   1    0    |   25    30    10    |     5.2 d       |          9            |   9522    |     1
   34   1    4    |   25    30    10    |     5.2 d       |          9            |   9505    |     1
   34   2    0    |   26    31    12    |     4.8 d       |          9            |   9798    |     1
   34   2    4    |   25    30    12    |     5.2 d       |          9            |   9473    |     1
  Four is no better than none: one film is made and one sent a day, so stock never builds past one; the silences come from refused films, not an
  empty shelf; the cost is the same, and a held film would not know the figures of the one before it.
Neighbour tests (drift's importers and the money files) run on my branch. Still red, not mine to mend: tests/test_alarms_24dec.py (first line names the waiting card) is red on a5cc4b02 too. tests/test_job63_repairs.py wants tools/repair.py's
  PROTECTED to list whatifs/filmmodels.py and whatifs/judgenext.py (they hold price lines); tools/repair.py is on this job's never-touch list, so its
  owner must add them. Two in tests/test_job23_needs.py go red only in the parallel run and pass alone, here and on a5cc4b02.
Docs regenerated with tools/gen_docs.py. NOT CHECKED: real fal or Google answers (stand-ins only); the page's form after 25 Dec; whole story films per model in the walk.
