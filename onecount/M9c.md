# M9c - a pause holds every film that is not public yet (on top of M9b; apply M9, M9b, M9c)
- Before: a drawn long film with a date on YouTube went public in a pause (hold_scheduled read tab Episodes only).
- whatifs/comicfilm.py hold_dated: a long film the program uploaded and dated loses its date; its row reads "PAUSED (the pause took its date)", tab Stories keeps the old hour ("was").
- Left alone: one a person uploaded, or whose hour on YouTube differs from the program's (he dated it; now also for tab Episodes, manage.his_date); public ones; in a
  pause with an end (PAUSED_UNTIL), one dated after the end.
- When: at the tap on the dashboard's Pause (dash.py route); else at the next tick, the quiet light tick too (manage.light_pass: without it a Sheet pause could wait 150 min).
- comicfilm.resume_dated (next tick after the pause): old order, one long film a day (Episodes days counted), own hour kept if still ahead and free; a film needs its pass again.
- YouTube refuses: ONE card a film, title + Open YouTube Studio, Visibility, Private, Save + link; it closes when the hold works. Same if the new date is refused.
- A held film is not read as public (shown.py) and keeps its place in the month's count (publicdoor.py), so no second film is bought for it.
- Words: cell note, 4 page texts, OWNER_HELP part 7 and 8, MANUAL, START_HERE (I took "the hand-over" to be START_HERE and MANUAL), one matrix row.
- test_m9b's test of the old rule now states the new one, as this job names it.
- Tests: 9 new, red first; 141 passed (mine, page, docs); 71 files that touch pause code finished with ONE red: test_long_road
  (a_line_mixed_softer...), red on the untouched commit too. plan_guard GREEN, gen_docs run.
- NOT seen: a real YouTube pause (does set-private always drop publishAt; a video's read-back delay); a real phone; the whole suite.
- NOT held: a film whose upload is in flight at the very second of the pause is caught one tick later. An old-road long video whose upload answer was lost is not looked for.
