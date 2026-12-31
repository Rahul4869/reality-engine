# Report, job 95: small things that decide January

Branch duet/job95-bar. It starts from duet/job91-alone-mends (night rule of 1 Jan 01:35 IST), so it carries jobs 89 and 91 too. No pull request (same rule).
Left out as CHANGED 03:00 IST says: item 4 (loudcover.py is built elsewhere) and item 8 (ypp.in_review holds it; that module is not on main, so nothing was built). Item 7 ships EMPTY.
Money: none spent, no paid call added, no money cell or limit raised.

## What changed
1. The Partner Programme. whatifs/scoreboard.py:8 PACE_DAYS 28 -> 7 (and the "no pace yet" words read the number). :11 APPLY_STEPS, the whole list in plain words
   (2-Step Verification, the terms, AdSense made or linked inside Studio only, wait for 'In Progress', delete, hide or rename nothing afterwards), at the end of both
   apply cards (apply_now and _apply_both). :15 small_step_open: no card for the small step (the 500-subscriber first tier) before cell SMALL_STEP_FROM (new, 2027-02-01);
   _apply_both leaves the first tier out before it, and ypp.check's own 500-tier card waits too (whatifs/ypp.py:193, one log line).
2. Never two Shorts of one film in a row. whatifs/scenecut.py:1486 post_wait: the second (or later) scene Short of a long film waits while our newest public post
   (tab Specials, POSTED, by its public hour) is a Short of the same film; at most until APART_MOST_D = 6 days after the film (:1490). Job 88 is not on this branch;
   the rule stands where the job says, in post_wait.
3. The day line. whatifs/facts.py:61 held(): over the day line, but the month's cap still has room for one film at its price (governor.remaining_inr >= long_price),
   no film is stopped: comicfilm.room's own count and week's pace (the films' date rule) decide. With no room it still stops. The month's cap is untouched.
   The fact line says which of the two holds (:72).
5. Old channel. whatifs/publish.py:485 old_channel_film: a Short made before the marking but after JUDGE_FROM passes. Job 91 did not do this (its mend 7 only sets
   JUDGE_FROM to the new channel's oldest public upload), so it is built here; together the two let the new channel's own first Shorts out.
6. Ideas on a day. whatifs/comicidea.py:331 round_day, :345 needed(): on the day in cell IDEAS_ROUND_DAY (new, empty; India's day) the round is needed whatever
   the stock - all that day, so weekly's one round a day is the one round; a later day empties the cell. The round's rupee stop and the pause stay.
7. Films per month. Cell COMIC_FILMS_BY_MONTH (new, EMPTY). whatifs/governor.py:388 comic_month(now) reads it with push._by_month (push.py:95: it takes a `last`
   month now; the push's own cells still stop at 2026-12). A month without an entry or a broken cell = COMIC_FILMS_MONTH. facts.py and comicfilm.room pass their day.

## Red and green
- tests/test_job95_small.py, 7 tests: all red on the code before (run with each module put back), all green after.
- Changed old tests, to the new rules: tests/test_roles_b4.py and tests/test_v12_desk9_8.py set SMALL_STEP_FROM empty (their days lie in Nov 2026) and read
  "7 days"; tests/test_facts.py's "over the line" case now expects the film to go (the cap has room). Their other asserts are untouched.
- 198 tests around the scoreboard and the 500 card green after the change (roles_b4, desk9_8, v12_strategy, standards_29dec), facts and first_ten_days green.
- Neighbours (107 files naming the changed modules): see the end. WHOLE SUITE: see the end.

## What it costs a film
Nothing. post_wait reads tab Specials once more; no new call to YouTube.

## Settings cells
- SMALL_STEP_FROM, new, 2027-02-01. IDEAS_ROUND_DAY, new, empty (type a day like 2027-01-20 for one round). COMIC_FILMS_BY_MONTH, new, empty
  (type {"2027-01": 5} to make five in January). All three have their line in tests/data/standards.json; none is a TRUE switch.

## What is NOT proven without a real film
- That YouTube's apply page asks exactly the five steps (taken from the job's text, not read live tonight).
- That the second Short's wait ends by itself on a live channel: our newest "post" is read from tab Specials, not from YouTube.
- The ideas round on its day was only reached through needed(); no paid round was run.

## Neighbours and whole suite
Neighbours (107 files, 2,547 tests): 10 failed. 3 fail the same on main (named below); 1 (test_job67_sunday) passes alone. The other 6 were this job's:
a fault of mine, push._by_month read LAST_MONTH once when loaded, so a test that moves it was not heard (push.py:94, mended in 0e87b9e), and three old
tests now give the 500 step no date (SMALL_STEP_FROM ""). After the mend all 10 run: 7 green, the same 3 red as on main. test_job95_small: 7 green.
Whole suite: started on this machine (WI_FAKE=1) and stopped at 5% after 38 minutes, every test that ran green. At this pace it needs about 12 hours,
past the night's last hour, so the rest is NOT proven here.
Three tests fail on this machine and fail the same on main (the drawn letters, this machine's fonts): test_clickrules_26dec (2), test_proof_27dec (1).
Free rehearsal: GREEN on job 92's branch (0d3d8ad, which holds jobs 89 to 92). Plan Guard: GREEN. gen_docs: no change left.
