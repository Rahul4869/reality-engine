# Job 115: hostile reading of update 3 (desk/update3-1jan at 074cb1a) - WORK IN PROGRESS
Started 13:00 UTC. Red tests: tests/test_job115_*.py (WI_FAKE=1). Nothing in whatifs/ changed.

F1 (Q4) whatifs/scenecut.py:163 carried(): on our own movement's road (FREE_SHORTS_FILM > 0) a further Short takes what is over while the month still wants one more long film. Red: tests/test_job115_shortfirst.py. Switch off: FREE_SHORTS_FILM = 0 (ships 0: dormant).
F2 (Q3/Q5) whatifs/comicfilm.py:4103 seen_public(): one yt_look for ALL private rows, and yt_look takes the first 50 ids; a film behind 50 private ones that is public is never POSTED, a dated first film never leaves FIRST_DATED. Red: tests/test_job115_seenpublic.py. Switch off: none for the look; PAINT_FIRST_WAIT_H = 0 keeps first films out of FIRST_DATED.
F3 (Q3) whatifs/release.py:1130 fb_film(): a page video whose finish Facebook did not answer (publish.Unsure) counts as a failed try; 2 hours later the whole film is sent again where the page's list does not show it yet. Red: tests/test_job115_fbtwice.py. Switch off: FB_FILM_ON = FALSE.
