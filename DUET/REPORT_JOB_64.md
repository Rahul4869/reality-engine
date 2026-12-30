# REPORT JOB 64 - true words (branch duet/job64-true-words, from desk/joins4-24dec 9dbcef6; no pull request, nothing merged)
Each part: a test first, seen red on the base, then the least code. Offline (WI_FAKE=1), stand-ins only. Rs 0 spent.

1. THE WEEKLY TEXT (notify.digest, commits b6bb5e8, d638a5b; tests/test_job64_week.py: 3 red on the base, 4 green).
   Before: "This week: The Moon, a long film [LIVE], A film that failed [FAILED], What if socks <could> talk? [public], ... Film SHC [finished, waits to go out]"; an empty week: "no videos yet".
   After: "This week: The last bus home (views not read yet), The Moon, a long film (4,321 views), What if socks <could> talk? (1,250 views)" - public films only, Shorts and long, newest first, six at most, then "and N more".
   An empty week: "nothing went public this week: <the silence alarm's own reason>." A long video still being made has its own line, "On the way: <title> [<status in plain words>]", never called public.
   Changed an older test: tests/test_lostdays_24dec.py pinned the old words in two asserts; they now hold the new ones.
2. A READY NOTICE (notify.send, notify.close_ready, commits bebd36c, 3f9af4d; tests/test_job64_ready.py: 9 red on the base, 14 green).
   Before: "Your new Short is ready..." could go out for a film already public; a ready card of a Short he refused, remade or that failed stayed open until its own clock ran out.
   After: no ready card (special_ready, special_review, creative_review, floor_eye, prepublic) for a film that is public; a waiting one closes itself (while SETTLE_ON is TRUE), "closed by itself: the video is public" or "... was dropped".
   Green on the base already: a card closing when its film went public or was killed. A film kept by its checks keeps its card; a long film on its clock (a public hour still to come) is not public yet.
3. THE SAME ASK AGAIN (notify.send, CAUSES, commit 8f930af; tests/test_job64_asks.py: 4 red on the base, 5 green).
   Google's bill (google_credit, google_proof, the month card's question): one open request answers for all; none twice in one India day; after one lapsed unanswered, the next waits 7 days (it was 4).
   Before: the month card asked "does Google's page show your Ultra credit" again two days later. After: that second card goes with his other needs only, or not at all if the question was all it asked.
   Green on the base already: the proof card held back while the month card's question stood.
   Other kinds seen sent more than once for one cause in the 14-day life (life g), NOT changed (each is a designed rule of another file, said here for the desk):
   - "A key has no end date": the head of the daily brief six days running, and the brief and the evening message on one day (27 Dec). The card itself was sent once.
   - The month card: sent again 48 hours later by design (finance.month_card); its non-Google needs are untouched.
   - "Put this film on the channel as PRIVATE": a matter that stops films is said again every 3 days (notify AGAIN_DAYS, CARDS 5).
4. CARDS THAT NEVER CLOSE (life g, 14 days, code 9dbcef6, tools/livesim.py --life g --days 14). No code changed.
   49 cards; at the end 27 open, each with its cause still there (verdicts in their 14 days, his Studio look, the Google claim, January's month card, informs on their 14-day clock, drift cards whose check still failed).
   Every closed card closed on its cause, its default or its clock. So the fault is not in this life: none found.
   Not lived, seen by reading only: a drift card ("could not look twice", "Something outside changed") stays until its 7-day clock even when the next look is right again. drift.py is not in this job's files.
5. THE WRONG FILE BLAMED (silence.red, scout noting, commit 040e690; tests/test_job64_blame.py: 3 red on the base, 3 green).
   Before: a silent week's red record held "File whatifs/scout.py ... KeyError: 'heygen/heygen-video/image-to-video'" (fal's list lacked a model, caught on purpose): the repair bot would mend scout.py.
   After: the record names only a fault of a step that starts or sends out a film (silence.FILM_STEPS: Shorts dispatch, release settle, HD gate, the public door, a film put up by hand, the two long dispatches), the Shorts' step last; else no file.
   scout.py notes its two caught reads (a price, the balance) after the catch, so they are no fault of the code at all.

TESTS: the 4 new files green (26). Every test file that imports notify, silence or scout (255 files, one by one): 4,817 passed, 3 red. Mended: tests/test_job23_needs.py (the settle switch: part 2's mend);
   red on the base too, named and left: tests/test_onepr_g.py s1 (a picture measure on this machine), tests/test_v12_b10.py clean texts (a line of tests/test_job62_guards.py). Earlier: part 1 left plain_status unused and 10 whole-pipeline tests held at docs_current; mended (d638a5b). plan_guard GREEN; gen_docs leaves no diff. LF, ASCII (notify.py keeps the two middle dots it had on the base).
NOT CHECKED: no paid run, no workflow, no live channel; the ENFORCEMENT_MATRIX rows (docs are generated, not in this job's files); the rehearsal (CLAUDE.md) was not run.
MONEY: the chain's stop (USD 240, Job 62) cannot be read from here; this job's cost is not known to me.
