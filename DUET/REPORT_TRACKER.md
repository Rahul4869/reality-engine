DUET REPORT TRACKER - THE NICHE TRACKER THAT RE-READS, INSIDE 21 DAYS (22 Dec 2026)

BRANCH desk/tracker-22dec from origin/main 844a592. Rs 0. No paid call, no workflow, no pull request, no key read.

THE POLICY FIRST: NO, AGGREGATES MAY NOT BE KEPT PAST 30 DAYS. So this keeps a rolling 21-day window only, as the task says for that case.
- YouTube API Services Developer Policies III.E.4.b-d: statistics of other people's videos are stored at most 30 days, then deleted or refreshed.
- III.E.2.a and III.E.4.h also limit figures added up over several owners' channels, and figures derived from the data - as I read them, for any length of time.
- Way out: since 1 June 2026 a developer YouTube has audited and accepted (applied for in the quota extension form) may store views up to 36 months.
- The pages could not be opened here (the network refuses developers.google.com); read from a web search's extracts: CHECKED only that far.
- FOR THE DESK: "for years" needs that application. Until then the pipeline always has THIS week's numbers, never last month's.

WHAT WORKS NOW THAT DID NOT (whatifs/niche.py, new tab Niche_Shorts, switch NICHE_ON default TRUE)
- niche.keep (called at smallwatch.py:194): the views of each Short of the 51 channels at 1, 2, 3, 7, 10, 14 and 20 days, one row a Short, one write a day
  (a second one on a day rows go).
- Once a week four numbers: the share standing at 900-1,499 views and the share that reached 20,000 (both from a Short's newest mark at day 10 or later),
  the share at 1,500 or more at 48 hours, and the middle Short's growth from age to age. Under 20 Shorts a number is None, never 0.
- niche.numbers() is the one plain reading function. Its only live caller today is niche.keep (niche.py:55, "is a week over?"): NOBODY ACTS ON THE NUMBERS YET.
- niche.purge (called at smallwatch.py:162, before every switch): at day 21 the whole row goes, views too. Only the newest weekly reading is kept, 9 days at most.
- caretaker.backup leaves the tab out (8 weekly copies would have kept it 8 weeks), and no figure of it is written to the log.
- LIVE CALLER of all (CHECKED): manage.learn runs smallwatch.run at manage.py:1012, daily, paused or not.

DECIDED: only the 51 channels count. The watch also reads 14 more "growers" and 2 references; growers were picked because they grew and would lift every share.
READ THEM AS: these 51 channels, not the whole niche. 10 of the 51 are also on the growers' list, 2 on the references' and 4 are of other fields: likely above a usual channel.
LIMITS: read once a day, so a mark is up to half a day off its age ("48 hours" = 36 to 60). A channel with over 50 uploads in 20 days loses its later marks. The
growth numbers need about a week of days. The tab is cleared and written in one piece: if Google fails between the two, up to 21 days of marks are lost.

TESTS (tests/test_desk_tracker.py, WI_FAKE=1). RED on a names-only file: 19 failed, 3 passed (guards). GREEN: 22 passed. Five deliberate breaks each turn tests
red, the three guards among them. YouTube is asked exactly what it was asked before: 2 requests and 2 units a channel, tracker on or off.
NEARBY (MEASURED on this branch and desk/curve-22dec joined): 28 test files, 632 tests, 631 passed; the one red (test_integration, "claude-0") read my scratch folder's
name as a model name and passes in the repository's own folder. Offline rehearsal of both joined: GREEN. python tools/plan_guard.py GREEN, gen_docs leaves no diff.
The three version() values are the same before and after: filmjudge 6c6385c10ac3, topicgate fd6dc0647683, stillsproof 6531934f93dd.

NOT CHECKED: a real day of YouTube and the live Sheet (no key here); the whole suite (GitHub, with a pull request).
IN THE PAPERS: "51 channels" - the watch reads 67. OLDER THAN THIS, NOT TOUCHED: the weekly backup keeps 8 weeks of Small_Watch and Demand_Signals rows
with ids and titles, and Small_Watch keeps each hit's multiple for good - both sit badly with the same policy.
FILES OTHERS ALSO TOUCH: core.py merges cleanly with origin/duet/job56-firstfive and desk/curve-22dec; SYSTEM.md clashes with job56 (a count): run tools/gen_docs.py.
