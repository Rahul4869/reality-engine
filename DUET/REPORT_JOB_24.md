JOB 24: RED on 23695aa: tests/test_dash_panel.py::test_home_stays_within_its_height_at_390_and_no_view_scrolls_sideways_at_360 (needs Chrome, which this machine has not; red on every head before this job too). Every other step green.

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

Searched in whatifs/: HELD, FILE_HELD, HOLD_QC, HELD_BY_OWNER, SKIPPED, DROPPED, FAILED, STUCK_PRIVATE, UPLOAD_WAITING, "not made", "kept", skip_slot and every CON.run gate. Line numbers are on bc864ef. "Whole" = the month still reaches 4 long videos and 12 Shorts: a Short the cadence does not count as made (unmade or kept, shorts2.made_this_month) is made again by the cadence and by the make-up; a long slot counted lost (makeup.LOST_LONG) gets a make-up slot while the month's money holds it.

### Shorts

| # | Where (file:line) | Trigger | Repairs before it (rounds) | Already paid | What happens after | Month whole? | Verdict |
|---|---|---|---|---|---|---|---|
| S1 | shorts2.py:1639 FAILED (set aside: no money for its voice again) | a Short waiting for its voice (NewVoiceOnce) whose second voice the money door refuses | the voice waits one run and is tried again (_voice_wait, 1) | its writing | row FAILED; cadence and make-up make another | yes | REPAIRS FIRST |
| S2 | shorts2.py:1677 HELD (<checks>) at the short gate | a check of the script, voice or plan fails | writer's fix up to 3 rounds (now behind the money door and the clock, e61b10e), opening retry up to 3 (short_open alone), gate mend up to 2, ear rewrite 1; short_contract is never mended | writing, voice(s), the judges | nothing bought for pictures; HELD_WAIT_H before the next paid writing; cadence and make-up | yes | REPAIRS FIRST |
| S3 | shorts2.py:1685 FAILED (money: ...) | the Short's money door refuses the plan's pictures and clips | none: the money rule (Rs 5,000) decides | writing, voice | make-up asks the door again later | yes, while money frees | DEAD END by the money rule - kept as it is (a repair would spend what the cap refuses) |
| S4 | shorts2.py:1695 FAILED (<time or pause>) | less than MAKE_MIN (20) minutes of the job left, or the pipeline paused | e61b10e: every repair road before it now asks the clock, so it is reached less often | writing, voice | make-up | yes | REPAIRS FIRST |
| S5 | shorts2.py:1767 FAILED (<error>) - the make broke | a provider error, a failed download or ffmpeg inside make() | WAS none (DEAD END: every clip bought before the break was lost). MENDED bc864ef: made again once in the same job, every clip that make wrote kept, only the missing shots bought, after the money door and the clock (shorts2._make_again, 1701) | the pictures and clips up to the break | breaks again: FAILED as before, make-up | yes | REPAIRS FIRST (was DEAD END, mended) |
| S6 | shorts2.py:1874 FILE_HELD (short_stranger) | the stranger's eye on the finished file named scenes that miss the voice's words or show a deformed face or hand | WAS none: every clip paid, kept (the 15 Dec loss). MENDED 245d895: the named scenes made again once from new pictures told what was missed, the rest kept, judged again (shorts2._file_mend, 1732) | the whole Short | still failing: FILE_HELD once, one plain line; LOST SHORT's make-up and the cadence | yes | REPAIRS FIRST (was DEAD END, mended) |
| S7 | shorts2.py:1874 FILE_HELD (any other file check: short_moving, short_sound, short_scenes, short_type, short_open_move, short_bed and the viewer checks) | the finished file fails a measured check | the picture eye before each clip (PICTURE MEND), the look bar's one re-grade; no re-make of the file | the whole Short | kept, one plain line; cadence and make-up make another | yes (count), no (money: one Short) | DEAD END - not mended (see below) |
| S8 | shorts2.py:1992 HELD (the hand-over failed twice) | a fully checked Short's hand-over (Drive, the card or Publishing) fails | one more hand-over at the next tick (hand_again, 1) | the whole Short | kept, ONE plain line, nothing to tap; the cadence makes another | yes (count), no (money: a passed Short) | REPAIRS FIRST (one retry; more tries over a day would save a passed Short - a desk choice) |
| S9 | shorts2.py:1941 HANDOVER_OLD | a failed hand-over made more than CARD_OLD_DAYS (14) ago, met by hand_again | none (no stale card) | the whole Short | kept, nothing posted | it is counted made (its status is not "HELD (" or FILE_HELD): if it was made this month the month is one Short short. Reached only when no tick ran for 14 days | HIS HAND ONLY |
| S10 | specials.py:467 kept_status: "HELD (<checks>)" by the release rule | a Short whose checks did not all run and pass | none at release (the gates ran before) | the whole Short | one plain line, no tap (keep_short); the cadence makes another | yes | DEAD END for its money, by the release rule K1 - kept as it is |
| S11 | release.py:596, 600, 617 UPLOAD_WAITING | uploads not confirmed open, the pipeline paused, a platform refused | release.settle every tick, bounded tries | the whole Short | past its tries: release.missing memo and his card (release.again) | yes | REPAIRS FIRST |
| S12 | touches.py:273 STOPPED "HELD (his word: not published)" | his Don't publish | - | the whole Short | kept | yes (kept is not counted made) | HIS HAND ONLY |
| S13 | the breaker's stop (LOST SHORT) | his tap | - | - | - | - | HIS HAND ONLY |

### Long videos

| # | Where (file:line) | Trigger | Repairs before it (rounds) | Already paid | What happens after | Month whole? | Verdict |
|---|---|---|---|---|---|---|---|
| L1 | episode.py:893 HOLD_QC (script gate) | a contract check of the script fails | the repair loop, then one rewrite (RP.rewrite) | research, script, voice; no pictures | his card: Rewrite drops it (contract.py:1817) and a fresh episode takes the same slot | yes: HOLD_QC is a lost place | REPAIRS FIRST |
| L2 | premise.py:339 skip_slot SKIPPED (called from episode.py) | no premise reaches the bar | the premise search's own tries | research and premise only | one mail; WAS never made up: SKIPPED was neither made nor lost, the month ended a long video short. MENDED 938b544: a lost place, made up while the make-up's money door holds it | yes (was no) | REPAIRS FIRST (was DEAD END for the count, mended) |
| L3 | episode.py:936 FAILED | an error in production | resumed from its checkpoint; up to 2 counted tries per slot (outside causes do not count, manage._produce_slot) | up to the stage reached | make-up | yes | REPAIRS FIRST |
| L4 | episode.py:1167, 1247, 1250, 1251 -> _hold (1475) HOLD_QC (final check) | the final QC or the final contract gate fails | QC.full_check + FIX.auto_fix (bounded by AUTO_FIX_PAID_INR), the contract repair loop | the whole video | waits for his click (fix_held); HOLD_BLOCK_AFTER 2 stops new long videos | yes: HOLD_QC is a lost place, made up | HIS HAND ONLY (by design a held film never posts itself) |
| L5 | contract.py:1605 DROPPED on his silence | the stranger's eye did not pass it and his card expired | the final repairs of L4 | the whole video | kept private; the card says "the next long video takes its place this month" - WAS not true: DROPPED was neither made nor lost. MENDED 938b544 | yes (was no) | HIS HAND ONLY (his card), count mended |
| L6 | contract.py:1817 DROPPED for a rewrite | his Rewrite tap or the repair loop | L1 | research, script, voice | a fresh episode takes the same slot; if it never went up the slot was never made up - MENDED 938b544 (a slot whose fresh episode is under way or went up is never made up) | yes (was no) | REPAIRS FIRST |
| L7 | contract.py:1939 HELD_BY_OWNER | his hold | - | the whole video | his tap | held is counted | HIS HAND ONLY |
| L8 | manage.py:125 HELD | the pipeline paused | - | - | re-scheduled after the pause | yes | HIS HAND ONLY |
| L9 | manage.py:220 STUCK_PRIVATE | YouTube never made it public (the API lock) | recover_stuck: checked twice a day for 30 days | the whole video | LIVE when it turns public; his alarm | counted | REPAIRS FIRST |
| L10 | manage.py:647, 651 FAILED (timed out, resuming past its slot) | the job ran out of time | counted tries, checkpoint | up to the stage reached | make-up | yes | REPAIRS FIRST |

### Mends of part B (most money lost first; each its own commit with a test that plays the failed repair to the end)

1. 245d895 FILE MEND (S6): the whole Short was lost. Tests: test_audit_15dec.py test_b_a_file_held_short_has_its_named_scenes_made_again_and_goes_on (mended, passes), test_b_a_file_mend_that_fails_is_held_once_with_the_newest_reason_and_never_mended_twice (the failed repair to the end), test_b_a_file_hold_a_scene_remake_cannot_mend_or_a_refused_door_is_held_as_before. Red before (no _file_mend), green after. Switch SHORT_FILE_MEND_ON (TRUE).
2. bc864ef MAKE AGAIN (S5): the clips bought before a break were lost. Tests: test_b_a_make_that_broke_after_paid_clips_is_made_again_keeping_them_and_goes_on (every clip bought once), test_b_a_make_that_breaks_again_fails_once_as_before_and_is_never_made_a_third_time (FAILED once, the make-up counts it, the doors, the clock, the switch). Red before, green after. Switch SHORT_MAKE_AGAIN_ON (TRUE).
3. 938b544 LONG MAKE-UP (L2, L5, L6): the month ended a long video short. Test: test_audit_15dec_makeup.py (SKIPPED and DROPPED; the money door, the switch, a refilled slot). Red before, green after. Switch MAKEUP_ON (as before).
4. 8599dca: test_short_fixes.py test_f3 counted the money calls before e61b10e's new round door; it now counts 3 and also checks the round door's amount (stricter).

### Not mended in part B, and why

- S7, the other file checks: no sure repair by code. short_scenes counts a cut on the file that is not at a planned scene change or a view (shortab.scenes_report, 1116); an extra cut can only come from inside a paid clip (the clip model cutting) or from a detector reading a fast move as a cut. Settling which needs the frames of the 15 Dec files; this job has no live system and the offline clips never cut, so it is NOT settled and the limit is untouched. If the frames show real cuts inside clips, the smallest repair is the FILE MEND's road: the shot that holds the cut (start <= cut < end) bought again once. A desk choice after the frames are read.
- S8: one more hand-over try over the next day would save a Short that passed every check; today it is kept after the second failure. A desk choice.
- S9: a HANDOVER_OLD Short is counted made though never posted (only after 14 days without a tick).
- A small mismatch for the desk: makeup.short_made counts a Short kept by the release rule ("HELD (<checks>)") as made, while the cadence (made_this_month) does not; only the carry into the next month reads short_made.

## PART C - every outside service beside its stand-in
Every limit below is one the repo records (the file named). "Code keeps" = the code never sends a value outside it (where it is cut, folded or refused before the request). "Stand-in refuses" = the offline stand-in refuses it as the service does - before 65c8fc7 / now. Each mend is its own commit with a test in tests/test_audit_15dec_partc.py that is red on the old stand-in and green now (each red seen). A limit the repo does not record is UNKNOWN: no real call and no browsing was made to find it.

| Service and call | Stand-in | Limit (where recorded) | Code keeps | Stand-in refuses (before / now) | Mend |
|---|---|---|---|---|---|
| YouTube videos.insert (publish.yt_upload) | yt_upload FAKE branch | title at most 100 characters, no < or >; description at most 5,000 bytes, no < or > (growth.py:65, hours.py:38, clean_meta) | Y (clean_meta in yt_body) | N / Y (RuntimeError "YouTube start 400") | 94463e2 |
| YouTube videos.update title, description (yt_set_title, yt_set_description) | FAKE branches | the same | Y (clean_meta) | N / Y (False, nothing recorded) | 94463e2 |
| YouTube tags | yt_upload FAKE | YouTube's own tag limit is not recorded (clean_meta keeps its own: 30 characters a tag, 450 in all, 30 tags) | own limit Y | UNKNOWN | - |
| YouTube thumbnails.set (yt_thumbnail) | FAKE branch | at most 2 MB (episode.py:1466, qc.check_thumb) | was N (only the long video's key art was weighed; a Short's cover, the packaging test, the rescue were not) / now Y (_thumb_fit) | N / Y (False) | 934fe59 |
| YouTube thumbnails.set before processing (Shorts) | FAKE branch | "might not be applied", no error (PLATFORM_FACTS) | Y (release waits for yt_read processed) | the stand-in records it even while processing; it cannot tell a Short from a long video, which is set at once. NOT mended (no refusal to copy: YouTube answers 200) | - |
| YouTube videos.insert quota | drift.yt_exceeded | the upload bucket (drift.py) | Y (QuotaHeld before any request) | Y (the same door runs before the stand-in) | - |
| fal hero and living clip (media._fal_video, clips.args) | media.animate FAKE | duration inside the row's min_s..max_s, a size the row's page lists (CLIP_MODELS; PLATFORM_FACTS 3 to 15 s) | Y (clips.secs) | N / Y ("fal result 422", before the cost row) | a0db2e6 + 23695aa (no placeholder web address) |
| fal clip sound seed (clipsound) | clipsound._fake_refusal | seed 0-65535 | Y | Y (20d5565, before this job) | - |
| ElevenLabs on fal: voice, sound, music (eleven._call) | eleven._fake | voice text at most 5,000; sound text 450, 0.5-30 s; music prompt 4,100, 3,000-600,000 ms (eleven.py lines 4-10) | sound and music length was N (a rise over 30 s, a bed over 10 min went as asked) / now Y (_bucket); voice text: chunks keep requests to TEXT_MAX, but ONE line over 5,000 characters would go whole (it would be refused and the narration falls to Google's voice) | N / Y ("fal result 422") | f53e200 |
| Instagram Reel container (ig_reel) | FAKE branch | trial_params graduation_strategy MANUAL or SS_PERFORMANCE (PLATFORM_FACTS) | Y (release.py:493 sends only SS_PERFORMANCE) | N / Y (RuntimeError "IG container") | b91a76a |
| Instagram Reel file | FAKE branch | 3 s to 15 min, 23-60 frames, at most 1,920 wide (release.fit) | Y (fit: SKIPPED, never sent) | N / Y | b91a76a + b3a717b (an unreadable file is judged by no recorded limit) |
| Instagram caption, audio name | FAKE branch | Instagram's caption limit and audio-name limit are not recorded (the code keeps its own 2,100 and 100) | own limit Y | UNKNOWN | - |
| Facebook Reel (fb_reel) | FAKE branch | 3 to 90 s, upright, at least 540 x 960, 24-60 frames (PLATFORM_FACTS) | Y (fit) | N / Y (RuntimeError "FB upload") | b91a76a + b3a717b (an unreadable file is judged by no recorded limit) |
| Facebook description | fb_reel_finish | Facebook's limit not recorded (the code keeps its own 2,000) | own limit Y | UNKNOWN | - |
| Meta posts a day (FB 30, IG 100) | - | PLATFORM_FACTS | a Short a day at most (cadence) | no stand-in counts it. NOT mended: the pipeline posts far under it | - |
| Gemini inline video or voice look (models.ask_video) | FAKE branch | a request at most 20 MB (models.INLINE_MAX) | Y on the real road (stranger._door and ask_video keep the small copy under 20 MB) | N, left as is. A door before the stand-in (f2f4643) refused the offline judge, which sends the full master on purpose (stranger._judge: the small copy is made only on the real road), and turned tests/test_v12_owner.py row9 red; it was withdrawn in 723e0c8. The real road was never at fault | withdrawn |
| Claude Messages (models._claude) | fakes.FakeAnthropic | at most 4 cache breakpoints, a 1-hour one never after a 5-minute one, no cache on an empty block, max_tokens 0 not with stream or thinking, no output_config inside a message without the beta (fakes.py, models.py) | Y | Y (it answers 400 already) | - |
| Claude max_tokens ceiling | FakeAnthropic | the service's own ceiling is not recorded (the code's OUT_CEILING 64000 is its own) | own limit Y | UNKNOWN | - |
| WhatsApp Cloud API (wa.wire_raw) | FAKE branch | at most 3 reply buttons, a title of 20; at most 10 list rows, a row title of 24, a description of 72; an interactive body of 1,024; a template parameter with no line break, tab or run of spaces (wa.py) | Y (send_buttons, send_list, _body, _one_line) | N / Y ("" and a WARN line, as on a 400) | e9d0603 |
| WhatsApp outside the 24-hour window | wa._post | only a template (131047) | Y | Y (before this job) | - |
| Google Sheets (SheetStore, LocalStore) | LocalStore | 50,000 characters a cell (shorts2.py:42, drift.py) | Y (core._cell cuts at 49,000 in both stores) | the stand-in never receives a longer value (the same cut runs before it) | - |
| Gmail send, Google Drive upload, GitHub, Cloudflare KV, Pexels (200 an hour, 20,000 a month: a rate, not a field) | fake branches | no request-field limit recorded | - | UNKNOWN | - |

## PROOF (every step of checks.yml, on 23695aa)
- Six shards (RE_SHARD 1/6 to 6/6, WI_NO_SKIPS=1, after the restore): 5,970 passed, 1 failed (the Chrome test above), nothing skipped. Shard times 2:07 to 2:20.
- A first pass on 2527f68 found three reds made by my own Part C stand-ins, each mended and then green on 23695aa: tests/test_v12_b10.py::test_a_platform_copy_is_deleted_but_never_the_recorded_master and ::test_a_platform_copy_drive_will_not_delete_is_a_warn_row_never_quiet (the Meta stand-in refused a placeholder file; b3a717b), tests/test_v12_drift.py::test_every_outside_host_in_code_has_a_book_row (a made-up web address in the clip check; 23695aa).
- Worker tests (node --test test_worker.mjs): 17 passed, 0 failed.
- Plan Guard: GREEN. gen_docs: no diff left.
- Free rehearsal (WI_FAKE=1 WI_SMALL=1, work folder outside the repo): REHEARSAL: GREEN.
- tools/l1_trial.py: winner skia, rc 0.
- For the desk: during the shards something in the code under test reached for trends.google.com three times (whatifs/manage.py:807 or whatifs/research.py:88); this machine's network refused it, so no live call was made, and the tests stayed green. A test that can reach a live address is against NO LIVE SYSTEM; it was there before this job.

## NOT DONE
- A thumbnail set before YouTube has processed a Short: no refusal to copy (YouTube answers 200), not mended.
- The UNKNOWN limits above (YouTube tags, Instagram caption and audio name, Facebook description, Claude max_tokens ceiling, Gmail, Drive, GitHub, Cloudflare KV, Pexels): the repo does not record them; no real call or browsing was made.
- ONE voice line over 5,000 characters would go to ElevenLabs whole and fall back to Google's voice; no line that long is written today. A desk choice whether to split it.
- Part B's S7, S8, S9 and the makeup mismatch, as written above.

CREDIT at end: USD 421 of 500 used (the last reading I was given, 14 Dec; no live meter here).
