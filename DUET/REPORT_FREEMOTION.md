# REPORT: FREE MOTION (22 Dec 2026, builder; branch desk/freemotion-22dec, cut from desk/motion-22dec 64a14129)
CHECKED = read or run here | MEASURED = a figure from a run | INFERRED | NOT CHECKED. Built and pushed, switched OFF. No pull request, no workflow started, no paid call, no real key.

## Works now (every live caller, CHECKED)
- The Short's clips: shorts2.make -> `_free_clips` (whatifs/shorts2.py:1591) -> `freemotion.clips` (:139), one call on one machine, before today's maker buys the first. A clip that comes home is taken in `looks.clip` (whatifs/looks.py:291) at Rs 0, after today's shape check; every other shot is bought by today's own line (shorts2.py:1608). Cell FREE_MOTION_ON, default FALSE, and it needs a passed proof (freemotion.py:20).
- The USD stop: before a start (freemotion.py:136); written at the run's most BEFORE the machine (`_run` :91, tab Free_Motion); inside the machine (cloud_motion.py:85); Modal's own time-out (:118); our clock (:156); a second start by Modal ends it (:168). Cell FREE_MOTION_USD_MONTH 18; no value lifts it above 30.
- Time: the smaller of 20 minutes and what the job has left above 20 (`_limit_s` :52). No machine after 5 minutes = today's maker.
- Logs: Modal's client runs in its own process, with only its two keys, its output thrown away (`_child` :63). Only our own words and codes are logged.
- His one line: Videos card (whatifs/dash.py:1193), at most one a month, gone when clips come again.
- Proof: .github/workflows/free_motion.yml, by hand only: three of our stills, own stop USD 1.50; writes pass or fail and the USD to FREE_MOTION_PROOF. It switches nothing on.

## Money
- All other money stops unchanged (CHECKED by diff): sellers.py:24 `door`, governor.py:145 `cap_inr`, :568 `monthly_cap_reached`, :1230 `fal_allowed`, shorts2.py:317 `_budget_ok`. They read `production_room_inr` (:422), which can only get smaller through this (:432).
- January left over (COMPUTED by walking 23 dates through the code's own share): Rs 1,290 with a Rs 9,260 month (21 Shorts, USD 13.2), Rs 3,808 with his tap to Rs 13,250 (23 Shorts, 6 to 12 clips each, USD 17.5). The clips of each Short are the same with the switch on or off. It stays unspent: governor.py:432. Switched off in mid-month, today's plan may use it.
- First 9 seconds at 1280x720: USD 20.6 for January at 1,170 s. Under the brief's 22, over the stop of 18, so it ships off (cell FREE_MOTION_SHARP_S 0).

## Tests
- My own: tests/test_freemotion.py, 41 tests, 41 passed on the final code. RED first (32 failed on empty stubs; each later one red on its own). 17 rules broken one at a time: each turned a test red (MEASURED).
- All 524 test files were run once (CHECKED), in three parts: 3,090 + 3,166 + 1,726 passed, 15 failed. 9 were mine (the repository's guards on workflows, imports and model lists) and are mended. The first 124 files ran on a slightly older commit of this branch; the closest were run again on the last one: 344 passed.
- 5 fail on the base branch too, not mine, not touched (CHECKED on 64a14129): test_s1d_look `every_figure_shot_carries_the_sheet` and `est_inr_of_d_counts_the_plain_kind_cell`; test_job3_short_formats, the made Shorts of formats a and b; test_onepr_g `s1_the_name_mark_shows...`. The 15th fails only by the name of my scratch folder; it passes in the repository's own.
- tools/sweep.py --mode short, 3 Shorts, switch off: 3 ok. Rehearsal GREEN. plan_guard GREEN, gen_docs clean. version() before = after: filmjudge 6c6385c10ac3, stillsproof 6531934f93dd, topicgate fd6dc0647683.

## NOT done, NOT proven
- Nothing has run on Modal from this code. NOT CHECKED: clips coming home as a stream (the test used files), GitHub's machine, the 5-minute wait, how long Modal keeps a run's pictures itself, what Modal answers when its credit is empty.
- The real client 1.7.1 was run here with no key and no network (CHECKED): it takes the file, says no, prints nothing. It refused one of my settings first; mended.
- "The eye on the clip", dead-clip and light checks do not exist for ANY maker on this branch (the brief says "the same checks"). Free clips have their own length, movement, light and shape checks; an eye built later behind `looks.clip` sees them too.
- A price rise at Modal makes our count too low: the prices are typed (cloud_motion.py:9). His spend limit of 0 (step 3) is the wall behind it.

## Papers that were wrong
January at 1,170 s is USD 18.5, over the stop of 18: the last Shorts are then bought. The file:lines had moved. No stills were on the base branch: I took three from desk/ownstills3-22dec, the same files.

## Files others touch too
shorts2.py, core.py, dash.py, looks.py (beat, clipstart, secondlook2, slate, words, threemends), special.yml (repairshorts2). Dry-run merges: my lines add no collision of their own. Run tools/gen_docs.py after a merge. The count of workflows is pinned at 28 in test_safety.py and test_pr10_machine_time.py: another branch that adds one moves it too.

## What he has to do, in this order
1. modal.com -> Settings -> API Tokens -> New Token. It shows two values once.
2. GitHub, this repository -> Settings -> Secrets and variables -> Actions -> New repository secret, twice: MODAL_TOKEN_ID and MODAL_TOKEN_SECRET.
3. modal.com -> Settings -> Usage & Billing: set the spend limit to 0 (then Modal itself never bills him).
4. After the merge: GitHub -> Actions -> "Free motion proof" -> Run workflow (about 10 minutes, free credit).
5. When FREE_MOTION_PROOF in tab Settings says "pass": set FREE_MOTION_ON to TRUE. To stop it: FALSE.
