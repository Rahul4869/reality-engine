# REPORT_FOREVER - it runs, mends and renews itself, and says so when it cannot (22 Dec 2026)
Branch desk/forever-22dec, cut from desk/batch2-22dec. Points 1 to 8 built. No paid call, no key, no workflow started, no pull request, no cap raised.
Proof version() before and after: film 6c6385c10ac3, stills 08c469298573, topic fd6dc0647683 - the same (CHECKED).
WHAT WORKS NOW (live caller; cell = default; the most a month)
1 ALARM: running and nothing public for 4 days = one urgent card with the last true reason, again weekly, closed by itself. manage.py:438, :477 (tick), reason kept at cli.py:311. SILENCE_DAYS=4. Rs 0.
2 MAKERS: a picture, clip or voice maker its seller no longer has = the next fitting one of the same job, told once. shorts2.py:2419 (before script and voice), steward.py:264, :285 (weekly, from manage.py:1163); at the purchase looks.py:303, :316 -> makers.py:225. MAKER_NEXT_ON=TRUE. No call of its own: the stand-in is bought in place of the gone one, at its own price, through the money door.
3 VOICE: a newer version speaks only after ONE test line in George's voice passed the voice checks. manage.py:1164 (Sunday), shorts2.py:2418 (only if the version in use is gone). VOICE_NEW_TEST_ON=TRUE. About Rs 1 a line: Rs 5; Rs 30 in a month in which v4 is gone and every test fails.
4 GITHUB KEY: a start refused with 401/403 is asked again with the job's own token; told once that the key ended. builds.py:33, used by every start (the Short's: manage.py:545). GH_SECOND_KEY_ON=TRUE. Rs 0.
5 NO TOPIC LEFT: one refill at once, at most every 7 days, then card 1. shorts2.py:2411. BENCH_EMPTY_REFILL_ON=TRUE. About Rs 45 a refill: Rs 225, inside the money door.
6 B1: the paid weekly clip test runs only if a Short format uses its winner (form D does not). steward.py:566. MODEL_TEST_SHORTS_ONLY=TRUE. Rs 0, saves up to Rs 400 a test.
  B2: fal's price list read weekly; a move of 10% or more goes into the plan (dearer: also into the doors and books), told once. steward.py:285 -> makers.py:151. MAKER_PRICES_ON=TRUE. Rs 0.
  B3: January's cheap picture maker stands until another entry. looks.py:43. SHORT_PLAIN_BY_MONTH as it was; the pins for February in test_s1e_picks.py moved with it. Rs 0.
7 C1: the page watch knows the channel; a change on money, monetisation, AI videos or the end of something in use = one plain card a week. facts_watch.py:176 (from drift.py:1684). PLATFORM_CARD_ON=TRUE. Same single call as before: Rs 0 more.
  C6: the scout is stamped done only after it worked, else tried again after 6 hours. manage.py:580. Rs 0.
8 C7: rows of Run_Log over 90 days leave the Sheet after the week's zip is saved; no other tab. caretaker.py:205 (from manage.py:1161). RUN_LOG_KEEP_D=90. Rs 0.
  C4: monthly, growing channels behind the scout's finds join the daily watch (5 a month, 30 in all) and dead ones leave it. manage.py:884. SMALL_WATCH_GROW_ON=TRUE. Rs 0. Kept of another channel: its id and two dates, 21 days at most without a new read.
TESTS (MEASURED), red first for the right reason, then green: tests/test_forever_ silence 29, makers 33, voice 18, github_key 11, topics 8, prices 21, pages 20, log 8, growers 11 = 159 (a few guard what already held and were green at once). Pins moved with a note: test_s1e_picks, test_company_short, test_v12_v4c_7, conftest.
WIDER (MEASURED, 375 of 559 test files that name a changed module or run the tick): 3776 + 2178 + 540 passed; 2 of mine went red there and are mended (a cost line pinned, a matrix row); 1 only because my copy's folder name reads like a model name (green in place). Offline rehearsal: GREEN. Plan guard: GREEN. SYSTEM.md regenerated.
RED BEFORE ME, on the untouched base branch too (CHECKED), so a pull request will show some of them: test_v12_floor (serial_runner_gives: test_judge_here.py and test_k2_losses.py ask for more than it allows), test_v12_b10 (keepalive.yml names no WI_CRASH_FILE); and three picture tests, likely only this machine (INFERRED): test_onepr_g (name_mark), test_job3_short_formats (format_a, format_b).
NOT DONE
- Point 4 covers STARTS only: reading a pull request's state and merging still need the first key; jobs without the job token have no second one.
- C4: TREND_CHANNELS and OBS_WATCHLIST stay fixed lists. C7: an old log row lives on only as long as its zip (BACKUP_KEEP = 8 weeks). After 90 days the repair job no longer sees that it once tried the same error, so it may try once more.
- Google has no price list to read: its pictures keep the typed price. Long videos' hero clips are not tested while only form D runs.
NOT CHECKED
- How fal and Google really answer for a retired model (INFERRED from their usual words); fal's live price list and that its first reading fits our typed prices; a real newer voice version; GitHub's real answer to an ended key; the real Sheet's delete request; the whole suite on GitHub (no pull request opened).
WRONG IN THE PAPERS: George is bought at fal, so its balance and not an ElevenLabs plan is what runs out; a won clip test changes only FAL_HERO_MODEL, which no form D Short uses; fal's list is a base figure, so only its move is used, never the figure.
FOR HIM: make the last GitHub key before 10 January a long one (366 days or no end): the second key starts the Shorts but does not merge.
OTHERS ALSO TOUCH (tried without touching a branch): desk/models-22dec joins clean. desk/thirtydays-22dec clashes in caretaker.py, core.py, smallwatch.py: keep this branch's side in all three.
desk/freemotion-22dec clashed with batch 2 before me in 11 files; mine adds looks.py. Point 2 meets it in looks.clip, looks.clip_kind, shorts2.make (the clip call) and costguard._hero_line. SYSTEM.md is generated: run tools/gen_docs.py after a join.
Protected files changed, to be named in the pull request: builds.py, core.py, costguard.py, eleven.py, governor.py, manage.py, premise.py, samplekinds.py, sellers.py, shorts2.py.
