# REPORT TOOLS (22 Dec 2026, branch desk/tools-22dec, stands on desk/forever-22dec 0f58106e)
Paid calls: 0. Keys read: 0. Workflows, pull requests: none. No cap raised, no check loosened. proving/ and shim/ untouched.
version() before and after, the same: film judge 6c6385c10ac3, stills look 08c469298573, topic gate fd6dc0647683. CHECKED

## What works now that did not
1. THE LIST: DUET/TOOLS_LIST.md, 35 rows at file:line; its OPEN column is brought up to date. CHECKED
2. ROWS AND LOOKS: whatifs/toolwatch.py, 12 free looks; the book has 54 rows (drift.py:31-68), UNWATCHED_MAX 8 -> 2 (R1, R2). Caller: drift.run from the daily job (manage.py:2345) and the weekly one (manage.py:851, :2348). Daily: George (E1), fal's money (M2); weekly: stand-in makers M1, music and sounds E2, downloads D1, prices C1, V7, V11, V12, V13, O1, O3. Cells DRIFT_ON, DRIFT_PROBES_ON (TRUE, were there). A new host or package in the code without a row = red (tests/test_tools_watch.py).
3. WHEN A TOOL IS GONE. fal empty or its key dead, George gone: the tick starts nothing (manage.py:541 -> toolwatch.short_waits), one card with the one thing to do, and it goes on by itself (steward.fal_ready; FAL_STOP_MIN 60). Busy (429): asked again after 30, 90, 180 s (sellers._ask), then the Short keeps its script and waits 1 to 24 h (shorts2.py:2600). A changed answer: two unusable ones in a row = the next maker, told once (makers._answered). A dearer voice or maker: counted (makers.prices, C1). The voice is never another one.
4. BETTER TOOLS: whatifs/bettertools.py, caller manage.py:1171 (the learning job's Sunday block, never in a pause). The scout reads four categories (SCOUT_CATEGORIES; his live cell is moved once, manage.tools4_upgrade). A model released in the last 120 days, with a commercial licence, that takes what the job needs and whose OWN page names a price inside the scout's price rule gets one test beside the maker in use (3 pictures or 2 clips each), judged by the picture eye and the stills look, clips also by code (stands still, jumps, shape, length). Taken only when at least as good, a dearer one only when better; one card with "Put the old one back". A voice is only told, once a quarter at most. Cells BETTER_ON TRUE, BETTER_TEST_MOST_INR 120, SHORT_FIGURE_KIND pic_google.
5. PRICES: whatifs/pricebook.py, row C1. 58 prices with page and day; older than PRICE_AGE_D (45) days = read again free on the maker's page; dearer = counted that day, one line to him; cheaper = the count stays; three times away or unreadable for weeks = one card. Cell PRICE_READ_ON TRUE. MEASURED today: all 58 read live from 17 public pages, every one equal to what we count.

## Money, at most, in a month
Looks and prices: Rs 0. Tests of better makers: 2 x Rs 120 = Rs 240, inside BAKEOFF_CAP_INR, only when governor.extras_allowed says yes and no other paid test ran that week. Asking fal whether it works again: under Rs 1 a stop, and only when it works. The plan's free money and the price of a Short are the same with BETTER_ON TRUE and FALSE. MEASURED

## Tests
Seen red for the right reason first, then green: test_tools_watch.py 23, test_tools_gone.py 31, test_tools_better.py 33, test_tools_prices.py 20 = 107. Planted breaks: 10 of 10 (point 4) and 12 of 12 (point 5, one of them only after a test was added) are caught.
Moved by design: test_v12_drift.py (rows 54, the weekly set), test_pr11_growth.py (the scout's default), test_v12_v4c_7.py (the line better_test).
Neighbours: the 35 nearest files 725 passed, 1 red = the line better_test, moved by design, green since; 81 more files that name what I touched 2381 passed, 4 red; 20 more run alone, green. Plan guard GREEN, gen_docs no diff, rehearsal GREEN (exit 0). The whole suite (572 files) was NOT run here: GitHub does it when a pull request opens.
Red before my work too (same on 0f58106e, CHECKED): test_v12_b10.py::test_every_job_that_uploads_the_crash_record_names_where_it_is (keepalive.yml; mended on desk/mends-22dec); test_v12_floor.py::test_every_test_file_asks_only_for_what_the_proofs_serial_runner_gives (test_judge_here.py, test_k2_losses.py); test_job3_short_formats.py, the two tests that make a whole Short of format A and B (its cuts and a still second in the offline film, on this machine); test_repair_hears_shorts.py::test_a_pause_with_an_end_date_holds_a_repair_until_that_date, only when test_v12_repair_9.py ran before it in the same process.
A slip of point 3 found and mended: the tick's question to fal reached code that needs ffmpeg (test_judge_here.py).

## Still OPEN, said plainly
- George has no stand-in, by his rule: if he is gone, the Shorts wait for one answer from him.
- fal's balance is seen in time only if his fal key has the right billing:usage:read; else the first sign is the first refused order (nothing is lost, one card).
- Google's and OpenAI's newer picture models on fal are priced by tokens: no page says what one picture costs, so they are refused, not guessed.
- Fonts have one address. R1 and R2: desk/safechange-22dec. Modal needs its row when desk/freemotion-22dec is joined (else red). An untyped future price step is counted at most 52 days late.
- The seam to the one book of changes: bettertools.may_start asks whatifs/changes.py as soon as it is on the branch; until then its own rule (14 days). CHECKED against the real file of desk/safechange-22dec (6b933eb8) in a throwaway copy: it stops a second change, sees ours on trial, and its take_back brings the old maker back. When joining: steward.switch and _log need both sides' lines (kind and inr), Model_Changes keeps their columns.

## NOT CHECKED
A real picture or clip of a found maker (would be paid). His live Sheet and keys. api.github.com's version list and the font links (403 through this machine's proxy). Meta's cost numbers for his account.

## What in the papers was wrong
ElevenLabs is not an account of his: bought through fal by the character, so no plan and no characters left (eleven.py:21). Modal is not in this code. fal answers 401 both for a dead key and for a missing right: told apart by its free price list. safechange stands on models-22dec, not on forever-22dec.

## Files others also touch (git merge-tree today, nothing merged: where the lines collide, forever-22dec's own included)
safechange: core, drift, fakes, manage, notify, shorts2, steward, tools/repair.py, test_v12_drift.py. mends: cli, governor, looks, samplekinds, sellers, shorts2, steward. fivemends, learn: shorts2. outside: costguard. freemotion: core, costguard, governor, looks, shorts2. judgetops, models: core, manage, shorts2, tools/repair.py. All: the matrix or SYSTEM.md (run tools/gen_docs.py after joining).
Protected files changed (tools/repair.py): core, costguard, drift, manage, samplekinds, sellers; pricebook and bettertools are protected from now on.
