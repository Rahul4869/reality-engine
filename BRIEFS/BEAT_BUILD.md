# BUILD: THE BEAT SHEET IN CODE (owner desk 3, 22 Dec 2026, 03:45 UTC; design + brief for one Opus builder; code read: main ad9bcee1, whatifs/)
Numbers and why: ../BEAT_SHEET_22DEC.md section A. How theirs were measured: ../../STEP1_WHAT_WINS/BAR_WATCHED_18DEC.md. This file rules where they live. Fable reads it with P1.

## RULES OF THE BUILD
1. The numbers live in ONE new table, `beat.TABLE` (new module whatifs/beat.py). NEVER in filmjudge.GATES, BAR, QUESTION or shorts2.STILLS_*: filmjudge.version() (filmjudge.py:120) and stillsproof.version() hash those; one change shuts the public door until a Rs 470-563 proof. A test pins both versions unchanged.
2. Quality is made at the step, not thrown away at the end: the PLAN is made to the table before any picture is paid; the FILE is only measured to prove it.
3. One tool: cuts by the measure theirs were measured with (filmjudge's SCENE_T and shortab.cuts_of: say which one gives F1 its 38 cuts and median 1.75, use that one).
4. Free misses are mended until they are right (at most 3 passes, Rs 0). A miss that costs money is sent back ONCE. Still missing = the Short is held like any other gate failure, with the row's name; never published under the sheet.
5. Each row carries the tool's own measured error as its tolerance (from the known cuts of a made file), nothing wider.
6. A row that could not be measured is "NOT MEASURED" and holds; it is never a pass.

## WHERE EACH ROW IS HELD
| Row | Before money (plan, free) | On the finished file | Miss is mended by |
|---|---|---|---|
| 1 impossible thing on frame 0, big, moving | the first picture's own look (PICTURE_EYE, shorts2.py:1252; hashed by no proof) gets one more question for picture 1 only: is the premise's impossible event itself seen, large, already happening? | first half second moves (shortab.open_report's measure) | picture 1 made again before its clip is bought |
| 2 first words | hook sentence ends by 3.6 s of the real voice (cell SHORT_HOOK_BY_S = 3 stays: tighter) and says condition AND answer (writer's words, formats.py:434) | voice starts by 0.3 s | cut the voice file's silent head (free); the opening retry that exists (SHORT_OPEN_RETRY_ON) |
| 3 first change by 2.0 s, 1 or 2 changes in the first 3 s | shortab.paced / pace_report | cuts | re-cut |
| 4 at least 5 DIFFERENT pictures in the first 9 s, each moving | plan: distinct picture ids, none a still with a pan (what counts as moving = P1's clip rows; until P1 is in, count and report, hold on the count only) | cuts + short_report's cells | P1's clip money goes here first |
| 5 median 1.4-1.75, longest 4.5, 4.5 changes per 10 s in every third | formats.pace("D") returns the tighter of beat.TABLE and FJ.GATES | cuts | re-cut |
| 6 frame 0.0 light 80 | SHORT_FIRST_LUMA_MIN 70 -> 80 (core.py:1502) with FIRST_MARGIN | filmjudge._frame0, whole frame, and the band | picture 1 again |
| 7 spoken words on screen at 0.0 | the first caption group starts at 0.0 (shortab.py:838-840) | the caption file's first event = 0.00 | free |
| 8 words a second 2.8-3.1 | the word band | words / seconds | the voice retake that exists |
| 9 last shot 1.4-3.8 s, ends on frame 0 | the loop (shortab.py:273, 298) | last cut; last frame against first (LOOP_MAX) | re-cut |
Rows 3 and 4 meet: with 1.5 s shots, one or two changes by 3 s and six pictures by 9 s. Show it in a test on a real plan. The SHORT_FIRST_LUMA cell may stand in his Sheet at the old default: add the one-time upgrade row as manage.stillscap51_upgrade does.

## THE ROW AND THE DOOR
One row a Short in Feature_Ledger, stage "beat": file sha, each row's number, pass / miss / not measured, what was mended. publicdoor.may_go_public (kind short only) asks for that row's pass on the same sha, AFTER the film verdict. Long videos, carousels and samples: untouched. The gate runs in the MAKING job (it has ffmpeg), never in the tick.
His card gets one plain line: "Beat sheet: 9 of 9" with the two or three figures that matter, beside the same figures of the top Short.

## PROOF THAT IT IS A JUDGE (Rs 0)
- Their films: no copy is on this PC in RE_BACKUPS (looked 03:40 UTC). Look in the repo's own fixtures and in what calibrate.yml fetches online; if no file can be had without a download from YouTube by a session, use the shot tables of BAR_WATCHED Part A as the fixture (start + length per shot, SOURCE) for the plan half, and say NOT PROVEN ON THEIR FILE. Report how many of the six English hits pass each row: a row that fewer than 4 of 6 hits pass is written to the desk before it may hold anything.
- Ours: the rejected films we have on file must fail; name the rows.
- Planted: one made fake Short per row with only that fault; each caught by its own row; a clean one passes 9 of 9.

## TESTS, LANE, LIMITS
Files: beat.py (new), formats.py:349-358, shortab.py (paced, captions), shorts2.py (one call after the file gate, one question for picture 1), publicdoor.py (one question), core.py (cell). Red before green. Only touched tests on this PC (low memory), no whole suite, no paid call. Branch desk/beat-22dec from origin/main; rebased by the integrator after batch 1. LF and ASCII. No key, name or Sheet id. Not P1's work: which shots get clips, clip model, count a month.
