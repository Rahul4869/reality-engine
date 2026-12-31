# Job 95: small things that decide January (branch duet/job95-bar, from origin/main. STOP USD 60)

CHANGED 1 Jan 2027, 03:00 IST, this comes before everything below: Leave out item 4 (loudcover.py is built elsewhere). Item 7: ship the month's number EMPTY, not 5. Item 8: build no second rest; ypp.in_review already holds it. If you have already built the part that is left out, keep it in a commit of its own and say so.


Rules: DUET/NIGHT_RULES.md.

1. scoreboard.py: PACE_DAYS 28 becomes 7. The card for applying to the Partner Programme names the whole list in plain words: 2-Step on, terms, AdSense made or linked inside Studio only, wait for 'In Progress', delete, hide or rename nothing afterwards. No card for the small step (500 subscribers) before a date in a new cell SMALL_STEP_FROM, default 2027-02-01.
2. Never two Shorts of ONE long film in a row on YouTube: the second waits until another post is out, at most until day 6 after the film (waiting rule in scenecut.py near line 1482; if JOB_88 moved it, name the place and keep the change to one line).
3. facts.py: a day line that stops new films in the middle of a month although the month's cap still has room lets the film's date rule instead; the month's cap itself is untouched. Red: a planned film of the 16th at the full price is refused by the day line; green: it goes, and the month's cap still stops the one too many.
4. clickrules.py: before a cover goes up, our last five covers lie side by side in one look that already runs: at least three differ in place, main colour, distance and number of people; else the film's second cover is taken. No new paid call.
5. publish.py old_channel_film() and release.py: a Short made before the channel was marked as ours, but after the cell JUDGE_FROM, passes. If JOB_91 already did it, leave this out and say so.

Each with its own test, red before and green after.

ADDED 1 Jan 01:25 IST, three more of the same small kind:
6. IDEAS ON A DAY. New cell IDEAS_ROUND_DAY (a date, shipped empty): on that day comicidea.needed() says yes once, whatever the stock; the round's own stop in rupees and the pause stay as they are; the cell empties itself afterwards.
7. FILMS PER MONTH. New cell COMIC_FILMS_BY_MONTH, shipped {"2027-01": 5}, read in governor.comic_month() with the helper push._by_month. A month without an entry follows COMIC_FILMS_MONTH. facts.py takes its top from comic_month(). Tests: January 5, February the standing cell, a broken cell counts as none.
8. HANDS STILL WHILE THE PARTNER PROGRAMME READS. The card of item 1 gets one tap "I have applied", which writes the day into a new cell YPP_ASKED_AT. For 60 days from it, or until an answer is tapped, hourfilm.shut() is closed and daytwo and its wake list change no title and no cover. Empty = as today.
