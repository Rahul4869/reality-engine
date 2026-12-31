# Job 91: it goes on alone, learns, and calls for help in time (branch duet/job91-alone-mends, from origin/main, STOP USD 120)

CHANGED 1 Jan 2027, 03:00 IST, this comes before everything below: Leave out item 5; handfilm.py does it. If you have already built the part that is left out, keep it in a commit of its own and say so.


Rules: DUET/NIGHT_RULES.md. Five small mends in ONE pull request, in this order. What is not whole at the last hour is taken out. No money stop, no limit and no key is touched.

1. WARNINGS THAT ARRIVE. mission_control/worker.js keeps only id, status and time of a message status: pass errors[0].code and errors[0].title on too, nothing else; whatifs/wa.py writes them on the message's row and logs one line. In the paused branch of whatifs/manage.py, after quiet hours, deliver queued cards of these kinds only: recharge or empty balance, key or credit end, pipeline stop. wa.send_action may start a message for these kinds too, at most one a day for all together.
2. THE FIRST FILM NEVER WAITS FOR EVER. whatifs/comicfilm.py: "first" means that no painted film that PASSED is public yet; a film kept private because it hardly moves, or by hand, does not use up that guard. New cell PAINT_FIRST_WAIT_H, default 48, 0 = as today: a film that is private ONLY because it is the first, passed every check and was opened by nobody, asks publicdoor.may_go_public again after those hours and then takes the next free slot by the ordinary road. Every other reason for private stays and never opens by itself.
3. HINTS FROM THE RIGHT FILMS. whatifs/craft.py hints(): only cards whose video is a LONG film with at least 1 million views on tab Demand_Signals; none left = no hint.
4. SHOWN TO NOBODY. whatifs/daytwo.py: 0 showings, or no row after 96 hours, counts like "under 200". Leave longcold alone.
5. FILMS PUT UP BY HAND TEACH TOO. One small command that takes a public video id and its kind (long or short) and writes ONE row into Specials with format 'hand', never 'comic' (that would take a place in the month: governor.long_videos_this_month). List in the pull request every reader of such rows: readers of figures may act on it; title or cover swaps, re-sends, going private and money may not. Running it twice adds nothing.

ALSO REPORT, build nothing: does anything notice several painted films in a row that stay private because too little moves? If not, say in five lines where a stop after two such films would stand.

PROVE. Each mend red before, green after; the whole suite; the steps of checks.yml outside pytest.

ADDED 1 Jan 00:20 IST, two more mends of the same kind (after the five):
6. A FILM THAT IS PUBLIC COUNTS AS PUBLIC. When a film the pipeline sent private is seen public on YouTube (or one put up by hand is entered by the command of mend 5), its Specials row becomes POSTED with the true public hour from YouTube, once. Today only POSTED rows get Shorts, first comment, day-two rescue and learning, and nothing ever turns a private row into one.
7. MARKING THE CHANNEL MUST NOT WIPE ITS FIRST FILMS. whatifs/publish.py _moved() sets JUDGE_FROM to the minute of marking and closes all older rows of tab Lifetime. If the newly marked channel already has public uploads, JUDGE_FROM becomes the hour of the oldest of them, and rows whose video belongs to the newly marked channel are not closed.
