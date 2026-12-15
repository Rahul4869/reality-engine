JOB 24: RED on 65c8fc7: part A (1) a paid path without a money door (the writer's extra rounds); parts B and C not done yet

CREDIT at start: USD 421 of 500 used (the last reading I was given, 14 Dec). This session has no meter tool, so I cannot read a live figure; the stop at USD 490 is kept on the coordinator's readings.

Branch duet/audit-15dec, made from origin/fix-15dec-1. Note: fix-15dec-1 has SEVEN commits since main 955e2e5, not six: after 456c5e7 there is 65c8fc7 "PICTURE CLOCK 15 Dec" (the picture eye's 60 s look and its 25-minute floor). This audit reads all seven.

## PART A - a second reading of the commits of 15 Dec

Commits read whole: 18da6fa IDEAS, 77ec094 QC MEND 1-2 (writer rounds, gate mend, one road), 20d5565 clip-sound seed, 1e7dd8e PICTURE MEND, 456c5e7 LOST SHORT, 65c8fc7 PICTURE CLOCK.

### A1 MONEY - worst case of ONE Short against the door of each part (defaults, Rs)

Computed from the cells' defaults and costguard.lines (scratch script, figures rounded):

| Format | Base estimate | Writer rounds 2-3 | Opening retry x3 | Gate mend x2 | Ear rewrite | Picture eye | Worst case |
|---|---|---|---|---|---|---|---|
| S1 | 123.6 | +24.0 | +42.8 | +28.5 | +14.3 | +98.0 | 331.2 (2.7x) |
| S2 | 126.3 | +24.0 | | | | +124.1 | 361.4 (2.9x) |
| S3 | 121.5 | | | | | +6.5 | 237.6 (2.0x) |
| A | 121.5 | | | | | | 304.1 (2.5x) |
| B | 126.9 | | | | | | 355.7 (2.8x) |
| C | 207.2 | +63.0 | | +78.3 | | +281.0 | 727.6 (3.5x) |

(The opening retry and the gate mend never both run their full count on one Short in practice - the gate mend skips a hold for short_open alone - so the true worst case is a little under the sum.)

The doors:
1. BITES (RED). The writer's rounds 2 and 3 (77ec094, write(): `while left and rounds < WRITE_FIX_TRIES`) are paid calls with NO money door. Every other new paid step asks one: the opening retry, the gate mend and the ear ask `_budget_ok` / `governor.extras_allowed`, the picture eye asks `_picture_door` once. The writing line of costguard counts the variants and ONE fix only until enough Shorts are measured (then the measured average absorbs the rounds). Mend in this branch: each round from the second asks the same door as the Short itself before it is paid (a breakout or push Short asks the winner's part); a refusal stops the rounds and the script as it stands goes on.
2. Does not bite. The opening retry, gate mend and ear: each asks the door with the rewrite, the tags, the voice AND the pictures still to buy, so a refused repair never leaves a Short that cannot pay its pictures.
3. Does not bite. The picture eye asks `_picture_door` once with its whole worst case (every shot, 3 looks and 2 stills); refused = no look, the make goes on.
4. Does not bite for the long videos: every door keeps the long slots' reserve. It bites the COUNT: a Short at up to 3.5x its estimate means fewer Shorts fit the month (governor.split). This is the price of the repairs, not a leak; for the desk.
5. 20d5565 (the seed) changes no money.

### A2 TIME - worst case minutes of one Short job against special.yml timeout-minutes 60 (SHORT_JOB_MIN) and MAKING_STALE_MIN 60

1. BITES. Before make() the repair roads have no clock: up to 2 more writer rounds, 3 opening-retry roads, 2 gate-mend roads and 1 ear road, each a whole voice + plan + seat + gate. They cannot run the job past 60 minutes, because run() checks `time_left_min() < MAKE_MIN` before any picture - but when that check fires every voice of every road is already paid and the Short ends FAILED (time) with nothing to show. Mend in this branch: the smallest sure one - each repair road (and each writer round) first asks whether its own measured time (the first road's seconds, the first writer call's seconds) still leaves MAKE_MIN for the make; if not, the repair is not tried and the Short goes on (or is held) as before. No timeout is raised.
2. Does not bite. Inside make(): the picture eye stops looking under PICTURE_EYE_LEFT_MIN (25) minutes left and a look is cut at 60 s; a re-make after a look is followed by the next look's clock read, so the eye can use at most the 5 minutes above MAKE_MIN. make() itself is unchanged (MAKE_MIN 20 still covers it).
3. Does not bite. MAKING_STALE_MIN (60) equals the job's limit, so a cut-off job's MAKING row is read as cut (shorts2._cut) only after the job is surely dead.

### A3 EVERY OTHER FEATURE these commits touch, played together

1. BITES (desk choice). LOST SHORT + the breaker's "Post it": `_file_held` says "nothing ever posts it", but a FILE_HELD Short kept ONLY by judgements (short_stranger, short_look: `judged_only`) is offered "Post it" on the breaker card and posts through specials.approve. If the make-up has already made its replacement, one place is paid twice and the month gets 13 Shorts. Not mended: either the make-up counts a judged-only FILE_HELD as lost only after its card is answered "Keep it", or "Post it" is refused once a make-up took the place. Which one is the desk's choice.
2. Does not bite. Opening retry then gate mend: the gate mend never runs for a hold of short_open alone, and each keeps its own once-per-id set; a test plays both on one Short.
3. Does not bite. The ear after a gate mend: the ear hears only a Short the gate passed, once per id (_EAR_HEARD); a test plays a mended Short into the ear.
4. Does not bite. The stop after Shorts held in a row (breaker): FILE_HELD counts as kept (`_kept`), so a run of file holds still stops the cadence; the make-up does not make Shorts past the stop.
5. Does not bite. The push and the follow-up orders: every new door uses `PU.kind(ep)` (BRK, PSH ids pay from their own part).
6. Does not bite. The dashboard rows: a FILE_HELD Short keeps one `special_held` row that asks nothing; the make-up's Short gets its own row.
Tests for 2-6 are added in this branch (tests/test_audit_15dec.py).

### A4 IDEA_EVIDENCE given to the long video's idea makers (SCOUT, SHOWRUNNER, the audience RESEARCH, PREMISE_BANK, PREMISE_JUDGE)

1. Where it bites. The evidence was measured on 465 SHORTS. Two of its rules push against what a long video needs: "ONE change, no second condition" and "HOMEWORK loses: a named place, person or event". A long video must carry 8-12 minutes; the Showrunner and the Scout may now prefer premises too thin to fill it, and the Premise Judge may score down the deeper ones the long slots need. The audience researcher is asked to report signals; with the rules in its prompt it may report only signals that fit them.
2. Where it does not bite: with the ladder on, a long video is made only about a promoted Short and the room keeps that premise word for word, so SCOUT and SHOWRUNNER ideas matter only under an override or with the ladder off; the premise bank serves both.
3. How the prompt should say it (not changed here, a desk choice): one line after the block for the long roles - "These rules were measured on Shorts: they decide the HEADLINE. A long video's idea must also carry its whole length: one clear change in the headline, with the stages, places and consequences that unfold it." The researcher should get the block only as "what to tag", never as a filter.

## PART B - every place a video can end not posted
Not done yet.

## PART C - every outside service beside its stand-in
Not done yet.

## NOT DONE
Parts B and C, the mends of A1 and A2, the tests of A3, the proof.

CREDIT at end of part A: USD 421 of 500 used (the last reading I was given; no live meter here).
