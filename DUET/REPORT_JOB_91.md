# Report, job 91: it goes on alone, learns, and calls for help in time

Branch duet/job91-alone-mends. It starts from duet/job89-alone (night rule of 1 Jan 01:35 IST: the next job starts from the last finished one), so it carries job 89 too.
No pull request (same rule). Item 5 left out (CHANGED 03:00 IST: handfilm.py does it); nothing of it was built. Money: none spent, no paid call added, no limit raised.

## What changed
1. Warnings that arrive.
   - mission_control/worker.js:204 passes errors[0].code and errors[0].title of a status on, nothing else of it.
   - whatifs/wa.py:634 `_why`, :649: the two land in new WA_Outbox columns error_code, error_title (whatifs/core.py:131, at the end), one WARN line a status.
   - whatifs/notify.py:1208 PAUSE_TELLS = recharge, expiry, meta_key_renewal, credit_expiry, pipeline_stop; :1210 `flush_paused` delivers their queued 'now' cards outside the quiet hours (same road, same daily cap). whatifs/manage.py:514 calls it in the paused branch, whatever TWO_SCREENS_ON says.
   - whatifs/wa.py:529 `_warning_room`: those kinds may start a WhatsApp message, one a day (India's day) for all of them together; pipeline_stop is an alarm already and keeps its own road.
2. The first film never waits for ever. whatifs/comicfilm.py:3472 `_first_painted`: first = no painted film that is POSTED with a film-judge pass; one private because it hardly moves or by hand does not use the guard up. :3609 a film private ONLY for being first is marked first_only on its send record. :3485 `first_wait` (called at whatifs/manage.py:566, not in a pause): after PAINT_FIRST_WAIT_H hours from its upload, if YouTube shows it still private and undated, and publicdoor.may_go_public(R5) says pass, it gets the next free day (_next_free/publish_slot), POSTED. Any other reason on its paper (desk, still, hand, no_flow) keeps it private.
   - This REPLACES job 89's reading (d7a37b7: the earliest made is the first one). A second painted film made while the first waits now waits too, 48 hours at most. tests/test_firstpainted_job89.py is removed and its case lives in tests/test_job91_firstwait.py. tests/test_k25_first_private.py: the "second goes public" case now plants a POSTED first film with a pass, as the new rule asks.
3. Hints from the right films. whatifs/craft.py:182, :201: a card is a hint only when its video is on tab Demand_Signals (long films only; file_demand never files Shorts) with 1,000,000 views or more. None left = no hint.
4. Shown to nobody. whatifs/daytwo.py:516: 0 showings, or no Reach row at all after FULL_BY_H (96) hours, is door a ("under 200"): the second title and cover go on. Before 96 hours a film with no row still waits. longcold untouched.
6. A film that is public counts as public. whatifs/comicfilm.py:3516 `seen_public` (whatifs/manage.py:569): every Specials row that says PRIVATE is looked up in one videos.list; one YouTube shows public becomes POSTED once, YouTube's publishedAt goes on its send record and on its Upload_Hashes row (public_at, only if empty).
7. Marking the channel. whatifs/publish.py:458, :468 `_its_films`: when a new channel is marked, its last 50 uploads are read (uploads + yt_look); JUDGE_FROM is the hour of the oldest PUBLIC one, and Lifetime rows of its own videos are not closed. A read that fails counts from now, as before, with a WARN line.

## Red and green
Each new test was run against the code without its mend: red; with it: green.
- tests/test_job91_warnings.py (4, with node test JOB91-1 in mission_control/test_worker.mjs), tests/test_job91_firstwait.py (6), tests/test_job91_public.py (4), tests/test_technique_hints_31dec.py (+1, its helper now files a Demand_Signals row), tests/test_daytwo_27dec.py (+1; the old "no row after 100 hours = missing" case is changed to the new rule).
- Neighbours: 929 tests that name send_action, WA_Outbox or recharge passed (1 skipped: no headless Chrome); K25, daytwo, click K21, K26, K32, technique, switch-on audit all green. node test_worker.mjs: 26 passed.
- Plan Guard GREEN. docs/CURRENT/SYSTEM.md made again (WA_Outbox 8 columns).
- WHOLE SUITE: see the last section.

## What it costs a film
Nothing. One videos.list a tick for private rows (seen_public, 1 quota unit), one yt_status_full per first film past its hours, three reads once at a channel marking.

## Settings cells
- PAINT_FIRST_WAIT_H, new, shipped 48 (tests/data/standards.json has its line). Set 0 to keep today's road.
- Nothing else to set.

## What is NOT proven without a real film
- That Meta's status webhook carries errors[].code/title for our refusals (Meta's documented shape; no real refused message seen).
- That YouTube's snippet.publishedAt of a video uploaded private and opened later is the hour it went public (mends 6 and 7 trust it).
- That a real first painted film, 48 hours unopened, gets a slot on the live channel: only the stand-in schedule was called.

## Also report: several painted films in a row private because too little moves
Nothing notices it. Each one sends its own "uploads_private" card (paintalive.py:1354, dedupe per film) and the next film begins as usual.
A stop after two would stand in comicfilm.begin(): before a painted film is begun, read the papers of the last two finished painted films;
both with p["still"] = hold the new painted film (no paid call) and send ONE card that the film machine's clips are refused too often.
The same count belongs in paintalive.affordable(), so no clip is bought for a third such film.

## Neighbours and whole suite
Whole suite: started on this machine (WI_FAKE=1) and stopped at 5% after 38 minutes, every test that ran green. At this pace it needs about 12 hours,
past the night's last hour, so the rest is NOT proven here.
Three tests fail on this machine and fail the same on main (the drawn letters, this machine's fonts): test_clickrules_26dec (2), test_proof_27dec (1).
Free rehearsal: GREEN on job 92's branch (0d3d8ad, which holds jobs 89 to 92). Plan Guard: GREEN. gen_docs: no change left.
