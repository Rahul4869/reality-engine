# JOB 98: three small stops that last for months

WHO IT SERVES: grown-up viewers of 18 to 34 who want to be IN the story. Read DUET/NIGHT_RULES.md first (test machines, new cells, no new pull request). STOP: USD 60. LAST HOUR for this job: 1 Jan 15:30 UTC.
BASE: the branch of the last finished job of your list; desk/all-1jan holds the desk's own joined update, read it where a line number does not fit

WHAT
DUET JOB, last line of NIGHT_A.md, BRANCH duet/job98-small-stops, started from the branch of the last finished job of list A (NIGHT_RULES.md). The desk writes the file and the list line before Duet A ends its list, and sets the last hour for list A to 1 Jan 21:00 IST; then he need not paste a new line. STOP USD 60. Each item is its own commit, red then green.

ITEM 1, A HIT IS NOT KEPT WAITING. comicfilm.py:2315-2321 (_no_paper on desk/all-1jan) refuses every new paper while the stock is full. Up to 24 to 36 papers are written on the free credit; when it ends the limit falls to 6 by itself (stock_most, 2310-2313). With 24 papers waiting and 7 films a month, the second part of a hit could then not be WRITTEN for about two and a half months (own sum: 18 films). DO: if the first idea waiting to be written carries 'first' and no paper that is ready or ordered carries it, one paper may be written over the full stock. Every other question of _no_paper and the money doors stay. If the branch does not yet hold PR 92, build it against longlearn's present 'first' mark.

ITEM 2, A CRASH OF OURS COSTS ONE DAY AND BURNS NO SECOND MONTH. Today a film broken by our own code holds the line up to 3 days and is then given up (comicfilm.py:909-918), and the next film may run into the same fault with everything paid again. DO: (a) keep on the paper WHERE it broke (deepest function of ours in the error) and the commit; (b) a film whose voice is paid and that broke at the same place for 24 hours is laid aside by _lay_aside() with all it has, and the next film begins; (c) if the next film breaks at the same place under the same commit, no third film is begun until another commit runs or a new month begins; one card of the kind 'pipeline stop', which JOB_97 lets ring on GitHub too. First look whether room() or _refused_row() already does a part of this and say so. This mends nothing; it saves days and money until the mend is in.

ITEM 3, FEWER WASTED TEST RUNS, AND ROOM FOR THE PRIVATE ROAD. .github/workflows/checks.yml: a concurrency group per pull request that cancels the older run of the SAME pull request only; pushes to main and starts by hand get a group of their own and are never cancelled. timeout-minutes of the job 'bitten' from 60 to 120, because one short check would need about 65 minutes by sum; tests/test_private_minutes_29dec.py line 61 follows. Nothing else in that file: no new job names, no draft road, builds.py stays untouched.

MUST NOT CHANGE: paintalive.py, lookfirst.py, governor.py, scenecut.py, any money cell, the last line of comicfilm.room() except for the one added question of item 2 (c).
REPORT: DUET/REPORT_JOB_98.md, at most 40 lines: file:line, red and green, what is not proven.

FILES
whatifs/comicfilm.py; .github/workflows/checks.yml; tests/test_job98_stops.py (new); tests/test_private_minutes_29dec.py (one line); docs/CURRENT/SYSTEM.md

RED_TEST
tests/test_job98_stops.py, red before: a full stock and an idea marked 'first' give a paper, a second such idea does not, an ordinary idea does not. A fake film that breaks at the same place for 24 hours is laid aside with its voice and paintings kept and the next one begins; the next one breaking at the same place stops the start of a third; another commit or a new month opens it again; a fault that comes from outside (network, Drive, money) changes nothing. checks.yml: two pushes to one pull request leave one run, a push to main is never in that group, 'bitten' has 120 minutes.

ITEM 4, A HIT AT THE END OF THE MONTH DOES NOT WAIT FOR THE NEXT ONE. comicfilm.room() refuses every new film once begun(now) reaches the month's number (governor.comic_month()), so the second part of a film that broke out on the 22nd would begin on the 1st. DO: until the 25th of the month the LAST free place is given only to an idea marked 'first'; from the 25th any idea may take it. If a hit appears when the month is already full, ONE film marked 'first' may be begun above the number when the month's money doors (governor.films_now, facts.held, paintalive.affordable) all say yes; never two. No money stop is touched. RED: five of six places taken on the 20th: an ordinary idea is refused, a 'first' idea begins; on the 26th the ordinary one begins; a full month with money left begins one 'first' film and not a second; with no money left none.

REPORT: DUET/REPORT_JOB_98.md on your branch, at most 40 lines: file:line, red and green, what is not proven.
