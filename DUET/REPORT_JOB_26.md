# REPORT JOB 26 - the mends, typed test-first

Branch duet/mends-26, cut from mends-18dec (8054dba). Offline only (WI_FAKE=1); no pull request, no workflow, no paid or live call.
Each claim is marked RAN (a command I ran, its last line quoted), READ (code I read, file:line) or INFERRED (my reasoning, not run).
This file is pushed after each task; the last section says what was not reached.
MODEL AND METER (18 Dec): Opus 5.5; my effort setting is not visible to me. I cannot read the shared credit meter here: the last reading given to me was under USD 1 used at 18 Dec 01:32 UTC; I hold to the USD 490 stop.

## T0 - no test can reach the internet (commit 23e4e40)
- Red (RAN, on 8054dba): `tests/test_no_network.py` -> `ConnectionRefusedError` ... `1 failed in 0.28s` (the connect to 192.0.2.1 was attempted).
- Mend: tests/conftest.py, an autouse fixture `no_network` patches socket.connect / connect_ex; a non-loopback address raises `NetworkBlocked` (an OSError). Loopback stays open.
- Green (RAN): test_no_network + test_review1_b + test_pr11_growth: `52 passed in 171.61s`.
- Whole suite on 23e4e40 (RAN, in ten parts, in the background): part 1 of 10 `1 failed, 335 passed in 1434.33s` - the one red is the known Chrome-only `test_dash_panel.py::test_home_stays_within_its_height_at_390_and_no_view_scrolls_sideways_at_360` (DevToolsActivePort; red on every head here). The other parts are added when they end.
- INFERRED: on this machine every outside call goes through a loopback proxy, so the guard cannot stop those here (trends.google.com 403s still show in runs). On the check machine (no proxy) it blocks them.

## Job 25 part D faults, mended right after T0 (the red tests copied from duet/audit-18dec as they were)

### D1, D2 (T6) - commit e614036
- Red (RAN, on 23e4e40): `tests/test_duet25_mends_t6t8.py` - D1 `hearings 2, paid ear rewrites 2`; D2 `picture paid` -> `2 failed`.
- Mend: whatifs/shorts2.py - the voice wait keeps the repair roads already spent (`spent`) and the passing first version (`fallback`); on resume the sets are seeded from it, and a held second version falls back to the first one instead of paying the road again.
- Green (RAN): `2 passed`.
- Pins re-run, each file alone (RAN, all green): test_m5_voice_roads 3, test_qc_mend_15dec 8, test_audit_15dec 16, test_duet20_f18_short_revoice 2, test_third_t9 13, test_onepr_d 6, test_short_fixes 14, test_v12_short 36, test_mend_11dec 32, test_joinb 32, test_long_l2 4, test_v891 29.
- Left (INFERRED): inside the ear road one extra voice of the first version is still paid once; the plan does not cover it.

### D3-D9 (T9, T9b) - commit 578162f
- Red (RAN, on e614036): `tests/test_duet25_mends_t9.py` -> `7 failed`.
- Mend: shorts2.hand_again marks kept rows old only after the message went (D3), names their age only when all are aged (D4), a second failed hand-over is HELD and leaves the alarm (D9); specials: an old Short is never posted by silence (D5), a Remake in a pause says plainly no schedule makes a new one (D8), a Remake that could not start reopens his card without a default so silence never posts the Short he asked to remake (D7); makeup counts a kept made Short as lost (D6, the same-month part of R-c).
- Green (RAN): `7 passed`.
- Pins: 45 files re-running (log pins/d3d9.log); results added below when they end.

### D10-D14 (T21, T14) - commit d2710e1
- Red (RAN, on 578162f): `tests/test_duet25_mends_t21t14.py` -> `5 failed in 233.14s`: D10 `Short failed (nothing posted): the Sheet hiccuped`; D11 `assert None` (no ladder row); D12 `('ENSEMBLE', 'unknown') == ('S1', 'countdown')`; D13 `49.0 == 41.0` (his raise of 8 counted twice); D14 the held alarm, held card and pace card still `OPEN`.
- Mend: shorts2.py the reviewed count in a try, 0 on failure so he sees it first (D10); ladder.read adds every made Short of the window that has no ladder row, ERROR in the log (D11); brain.ingest_shorts tags a Short by its own format, hook and premise from tab Specials (D12); dash.funded keeps the raise when withdrawing its messages fails (D13); a told raise also drops the pace and hold tags and closes their cards (D14).
- Green (RAN): `5 passed in 225.17s`.
- Pins: re-running (log pins/d10d14.log).

## Lane A

### T7 - judge each picture before its clip (F12, F13, F33, DH) - commit 6ef60ce
- Red (RAN, on d2710e1): `tests/test_m6_picture_stop.py` -> `6 failed in 590.97s`: `assert 1 == 2` (one look, kept); `assert (None is not None)` (no PictureHeld, the make went on); `assert (1 == 1 and False)` (the held Short not FAILED (picture); `assert (1 == 2)` (no re-read); `assert (not [0, 2, 4, 6, 8])` x2 (clips bought after the eye closed).
- Mend: whatifs/shorts2.py - class PictureHeld; _picture_mend: an unreadable look is looked at once more inside its looks; still faulty after the re-makes raises PictureHeld before the clip; a picture never read (and, after the eye closed for time or slowness, every later picture; a frame taken from one) is marked unread and make() moves it by code as a still (_sight_still) - no clip bought; run: `except PictureHeld: raise` before the make-again road (FAILED (picture ...), never made again).
- Green (RAN): `6 passed in 257.93s`.
- Pinned tests that held the old rule (RAN, `tests/test_picture_mend_15dec.py`: `5 failed, 10 passed` with the mend): c, d (3 cases), j asserted the clip bought on a faulty or unread picture. Rewritten to the ruled rule, each stricter (c: PictureHeld, 3 looks, no clip; d: two looks each, no clip; j: no clip on an unread picture). RAN: `5 passed, 10 deselected`.
- Pins re-running (log pins/t7.log): the 18 test files that touch make, the picture door or the job clock.
- Not typed (found, needs more than the plan): when a re-make itself fails ("could not be made again"), make goes on with the faulty picture and buys its clip (shorts2.py _picture_mend, its except). READ.

### T22 - the finished-file hold guarded (F65; as the desk settled it) - commit 728f3b5
- `tests/test_m_gates_guarded.py::test_a_file_the_gate_fails_is_file_held_and_its_place_owed`: GREEN on the code (RAN: `1 passed in 92.20s`).
- MUTATION CHECK (RAN, a git-archive copy in /home/claude/scratch/t22_mut, left in place): the hold line made `if False:` -> `assert (1 == 1 and True and False)` ... `1 failed in 93.55s`.
- The plan's second guard (the money door) is not written: the desk ruled it is held already by test_v12_money and test_audit_15dec.

## T1 - the scene count, strict (lane B) - commit b3bd8ea
- RED on 728f3b5 (RAN: `pytest tests/test_m1_scene_joins.py`): `2 failed in 1.05s`. Quoted: test a `{'found': 8, 'planned': 8, ..., 'problems': [], ...}` (a flash at 7.9 s filled the count of a missing scene 5); test b `'problems': ['9 scenes found on the file, the plan holds 8 (cuts at 3.3, 6.6, 7.9, ... s)']` (no scene named).
- MEND (whatifs/shortab.py scenes_report): a planned start with no cut within 0.2 s -> "scene k (planned at X s) is missing: no cut within 0.2 s of its start"; a cut not at a planned start or a view start -> `extra` [(second, scene)] and "N scenes found on the file, the plan holds M (an unplanned jump at X s inside scene k)". The old count line stays when the count is off with no extra jump. 7 lines.
- GREEN (RAN): `2 passed in 1.14s`.
- The third test (a jump at a code seam passes) is NOT written: READ shortab.views (:305-327) and shorts2._assemble (:1154-1172) - the assembler joins whole shots, and a scenes Short's shots start only at a scene start or at a view start (`part`), which scenes_report already leaves out. No other seam exists.
- PINS (queued after D3-D9's pins, log pins/t1.log): test_job3_short_formats (holds :172 "8 scenes found on the file, the plan holds 7", which the new wording keeps), test_update_views, test_format_c. `grep -rln` of the touched words in tests/: test_job3_short_formats only (test_pr11_growth's "planned at" is another sentence).

## T2 - one hook number (lane B) - commit 5dcb61c
- RED on 80032f2 (RAN: `pytest tests/test_m2_hook_limit.py`): `3 failed in 1.63s`. Quoted: test 1 `hook: at most 8 words ... (about 8 words at the guide's pace)` at SHORT_WPS 3.0 (the one number is 7); test 2 `AssertionError: []` (an 8-word hook sentence, no THE HOOK issue); test 3 `('A', '', 6, 'A tiny moon landed on your table.') assert 7 <= 6` (the suite's pace allows 6; C's hook was 7 too).
- MEND: shortseat.hook_words(by=None, wps=None) = min(SHORT_HOOK_WORDS_AIM, SHORT_HOOK_WORDS_MAX, max(1, int((by - LEAD_S) x wps))); script_issues flags a hook SENTENCE (shortseat.hook, layman._SENT, as the gate counts it) over that number, without the old 1.15 margin, and names it in "(about N words)"; formats.short_brief tells the writer hook=hw=hook_words(); three offline hooks cut to six words (A: "A tiny {w} hit your table.", "A {w} dropped into your bathtub."; C: "A {w} grows in your garden."). The paid gate (open_report, SHORT_HOOK_WORDS_MAX 12, the timeline end) is untouched.
- GREEN (RAN): `3 passed in 1.99s`; test_update2_e2 `2 passed in 0.87s`; test_duet20_f18_short_revoice `2 passed in 1.01s`.
- CHANGED, computed from the helper, none loosened: test_mend2_11dec.py:22-24 (the seat's limit now without the 1.15: stricter) and :44; test_update2_e2.py:13 (and still <= 8); test_v12_short.py:70-71.
- PINS (queued, log pins/t2.log): test_mend2_11dec, test_v12_short, test_job3_short_formats, test_qc_mend_15dec, test_pr14_short_pictures, test_format_c, and the tests that hold the touched lines' words (test_join5_type, test_join6_rewrite_slot, test_third_t10).
- NOT PROVEN (READ, from the plan): the 16 Dec film's hook words; a take at 0.85-1.15 of the pace can still end a 7-word hook after 3.0 s - the paid gate catches it.

## T3 - sound asked raw is read raw (lane B) - commit 683fd03
- RED on b635f29 (RAN: `pytest tests/test_m5_decode.py`): `5 failed in 2.83s`. Quoted: `subprocess.CalledProcessError: Command '['ffmpeg', '-v', 'error', '-i', 'pipe:0', ...]' returned non-zero exit status 183.` (speak, raw voice whose first sample is -1); `AssertionError: the bought piece was not kept` (_buy music); the re-fetch and the too-short tests the same CalledProcessError (the decode sat outside any handling); `TypeError: _decode() takes 2 positional arguments but 3 were given` (the mp3 guard: its only red is the new argument).
- MEND (whatifs/eleven.py): `_decode(b, sr, asked="")` - asked "pcm_*" and no RIFF -> raw int16, never sniffed; empty or an odd byte count -> ValueError. speak decodes inside a loop of two: an answer that cannot be read, or one shorter than its own last word timing by more than 0.25 s, is fetched again once (free, a WARN line), then ElevenFailed as before. Callers pass what they asked (speak: `args["output_format"]`; _buy: the same). 18 lines.
- GREEN (RAN): `5 passed in 2.37s`; the re-fetch test proves ONE eleven_tts Cost_Log row for two fetches.
- PINS (queued, log pins/t3.log): test_tools_v_eleven, test_tools_clip_sound and the files that hold the touched words (test_duet20_f1_clip_sound_paid, test_onepr_g, test_third_t9, test_tools_partb_money, test_tv_bad_day, test_v12_floor, test_v12_opening).
- NOT PROVEN (from the plan, READ): the 16 Dec cause (its log line is cut), the runner's ffmpeg, fal's content_type. The desk's own proof file on its laptop was not reachable here; these five tests are mine.

## T4 - "Post it" never posts past the month's count (lane B) - commit e11e126
- RED on a7bb7f4 (RAN: `pytest tests/test_m3_thirteenth.py`): `4 failed, 1 passed in 1.19s`. Quoted: `where '' = <function rule ...>('SH202612129999', word=True)` (12 of 12 made, a kept Short with a judged FAIL: his word would post a 13th); the same `''` with a make-up being made; `assert ('')` for a kept Short of November; `AttributeError: module 'whatifs.makeup' has no attribute 'month_count'` (December with the push). The guard (11 made: his word posts it) passed before and after.
- MEND: makeup.month_count(mk, now=None) = push.terms' month count plus the first week's carry (makeup._carry_m, the lines that were inside short_terms, now shared); short_terms and short_left_over read it. release.rule, for a KEPT Short of the cadence only (shorts2._kept, never a winner's follow-up), after its checks: made in a month that has ended -> "it was made in November, a month that has ended: its place there is gone"; shorts2.made_this_month + rows MAKING this month (younger than MAKING_STALE_MIN) >= month_count -> "its place this month is taken: 12 of 12 Shorts are made; posting it would make 13".
- GREEN (RAN): `5 passed in 1.33s`; at once also test_duet20_f3_judged_word `10 passed`, test_roles_b5 `9 passed`, test_roles_b3 `10 passed`, test_lost_short_15dec `5 passed`, test_duet25_mends_t9 `7 passed`.
- December with the push (RAN in the test, fixed clock 12 Dec 2026): month_count = 23 (5 a week over 31 days); 22 made -> his word posts; 23 made -> refused. Ruling DB (December's own number) is not typed here.
- PINS (queued, log pins/t4.log): test_partb_d_release, test_mend_11dec, test_partb_to, test_review1_s, test_v12_hdgate, test_v12_motion, test_v12_opening_e2e, test_v12_owner, test_v12_release.
- INFERRED: short_left_over of a month the push ran in now counts the push's number (it counted SHORTS_PER_MONTH): what a pushed month leaves over can be larger. That is the plan's "ONE helper".

## T5 - lost means lost (lane B) - commit 3e3065d
- TYPED: only the parts the desk kept (DROPPED, _kept). The pause tally (PAUSE_TALLY, note_stop, stop_places, the Run_Log seed and the pause tests) is NOT typed: P1 (the desk, 18 Dec) replaces T5's make-up rule, and P1's own tests hold the pause. The lost-after-upload part is typed with T5b, where its red test lives.
- RED on 611c55f (RAN: `pytest tests/test_m4_pause_owed.py`): `2 failed in 1.09s`. Quoted: `assert MU.long_lost("2026-12", now=SUN) == 1 ... AssertionError: assert (0 == 1)` (a DROPPED row with yt_id abcDEF12345: _lost refused any slot that had a yt_id); `assert MU.short_made("2026-12") == 0 ... AssertionError: assert (1 == 0)` (a Short kept by the release rule counted as made, while shorts2.made_this_month already says 0).
- MEND (whatifs/makeup.py, 4 lines): MADE_LONG_BAD adds "DROPPED"; _lost takes a row with a yt_id when its status is exactly DROPPED or its notes hold lost_after_upload; short_made adds `and not SH._kept(r)`.
- GREEN (RAN): `pytest tests/test_m4_pause_owed.py tests/test_lost_short_15dec.py tests/test_audit_15dec_makeup.py tests/test_roles_b3.py` -> `19 passed in 6.11s`. The governor already left DROPPED out (governor.py:186, the join) - unchanged. ONE make-up slot (21 Dec), none after a replacement starts.
- CHANGED ASSERTION (one, a count not reduced): test_lost_short_15dec.py test_c, `MU.short_made("2026-12") == 1` -> `== 0` (the plan's F68; the month now owes that place while the Short stays kept). Its `_made_first_week == 1` is left: the plan names short_made only. For the desk: _made_first_week still counts a kept Short.
- PINS (queued after T3's, log pins/t5.log): every test file that holds long_lost, short_made, long_left_over, long_slots, short_terms or made_this_month (19 files, `git grep -ln` RAN) and test_face2, test_review1_b, test_join6_originality (they hold DROPPED rows).

## T5b - a long video that dies after its upload (lane B) - commit 5a70948
- RED on 892199a (RAN: `pytest tests/test_m4_pause_owed.py`): `AssertionError ... 'FAILED' == 'FAILED' and 'lost_after_upload' in 'timed out | attempts=1'` (a VISUALS row with yt_id abcDEF12345, untouched 7 h: made private and FAILED in silence, no line to him, not a lost place).
- MEND (whatifs/manage.py, _produce_slot's stale branch): a stale row with a yt_id gets the note lost_after_upload (T5's _lost reads it) and ONE line, kind slot_skipped, deduped per film: "<title> stopped after its upload; it is kept private; its slot is made again this month if the money holds." When the take-private call was refused the same line says "it could not be made private" instead (the plan's T11 asks again; not typed yet).
- GREEN (RAN): `pytest tests/test_m4_pause_owed.py tests/test_long_l2.py tests/test_long_l5.py` -> `11 passed in 465.74s`.
- NOT DONE: manage.py:680 (`taken |= FAILED rows with a yt_id`) is not changed - no red test of the plan covers it; the make-up comes on a free day by makeup.long_slots.

## The restart of 18 Dec 05:00 UTC
- The machine restarted at about 05:00 UTC and every background run ended: the pins of D3-D9 (31 of 45 files had ended green; test_v12_release had timed out under load), D10-D14 (7 green), T7, T1-T5, the T0 base split, and job 25's dated suite.
- What replaced them (RAN, started 05:10 UTC): ONE pin run at head 5a70948 of 80 files, the union of every list named above plus the files that hold the T5/T5b lines, each file alone, two lanes (logs pins/headA.log, pins/headB.log). The last 12 files of the D3-D9 list and the T0 base split are not re-run on their own: the whole suite at the end covers them, and a red there is run again on 8054dba to tell an old red from a new one.

## T5c - a long start waits when machine time cannot be counted (lane B) - commit 7840530
- RED on f668f6f (RAN: `pytest tests/test_m4_pause_owed.py -k room_check`): `AssertionError: assert '2026-12-18T07:05:00Z' is None` (MT.room raised "the Sheet hiccuped" and the long video due in 2 h was started).
- MEND (whatifs/manage.py, _produce_slot): an exception from MT.room is ok_m None (not an open gate); the existing hold reads `ok_m is False`; at the point a slot would start (after the ladder gate), ok_m None writes ONE Episodes row for that slot, status SKIPPED, notes "machine time could not be counted", a WARN line, and returns None. A slot not yet due is left alone.
- GREEN (RAN): `pytest tests/test_m4_pause_owed.py tests/test_pr10_machine_time.py` -> `42 passed in 214.50s`. The test also proves the skipped slot is a lost place (makeup.long_lost 1 once its time passed) and is not started late when the check works again.
- NOT DONE: the plan names "the blind mail (machine_time.py:226-229) tells him after 24 h" - that file is lane C's; it is READ, not changed here.

## T23 - his refusal and an open approval do not fill the month (lane B) - commit 1c1a04f
- RED on 6e0a738 (RAN: `pytest tests/test_m_t23_refused.py`): `3 failed in 1.79s`. Quoted: `assert 4 == 2` (LIVE, LIVE, HELD_BY_OWNER, AWAITING_APPROVAL counted as the month's 4); `assert 0 == 1` (long_lost of a refused film with its yt_id); `AttributeError: module 'whatifs.makeup' has no attribute 'waiting_long'`.
- MEND: governor.long_videos_this_month leaves out HELD_BY_OWNER and AWAITING_APPROVAL; makeup.LOST_LONG adds HELD_BY_OWNER; _lost takes a row with a yt_id whose status is HELD_BY_OWNER or KILLED (REFUSED); long_slots sends ONE line per refused film whose place is owed, kind slot_skipped, never a second (any Owner_Actions row with its key, open or closed): "<title> stays refused; one more long video is made this month if the money holds."; makeup.waiting_long(now) lists the AWAITING_APPROVAL rows for T12's sweep (T12 not typed yet).
- GREEN (RAN): `pytest tests/test_m_t23_refused.py tests/test_m4_pause_owed.py tests/test_roles_b3.py tests/test_audit_15dec_makeup.py` -> `19 passed in 6.84s`. The refused film's status is unchanged.
- PINS (RAN in the background at 1c1a04f, log pins/t23.log): the 30 test files that hold long_videos_this_month, HELD_BY_OWNER, AWAITING_APPROVAL, LOST_LONG, can_start_episode or _produce_slot and are not in the 80-file run; the rest of that grep is in the 80-file run (at 5a70948) and in the whole suite at the end.
- INFERRED: an AWAITING_APPROVAL film now frees its place in the count while it waits; if he approves it late, that month can hold one more than its count. The plan sends that to T12's sweep.

## Lane C
### T15 - a blank safety cell keeps its gate on - commit bdcd8f7
- RED on cfefe88 (RAN: `pytest tests/test_m_safety_cells.py`): `1 failed, 1 passed`. Quoted: `AssertionError: CONTRACT_ON ... assert False is True` (cell "" read as off, core.py S).
- MEND (whatifs/core.py): core.SAFETY_CELLS; in S(key, bool) a listed cell that is blank or not one of TRUE/YES/1/ON/FALSE/NO/0/OFF reads its shipped default, with one WARN line a cell a day. His FALSE still turns it off (proven in the test). A cell outside the list reads as before (COMPILATION_ON blank stays off - the test's guard).
- THE LIST (READ each cell's use; every default is TRUE, the test checks it): the plan's three (CONTRACT_ON, HOLD_ON_QC_FAIL, QC_VISION_REQUIRED) and KIDS_GUARD_ON (costguard.py:575), KILL_CHECK (manage.py:92, :718), UPLOAD_VERIFY_ON (publish.py:375), AD_SAFE_ON (packaging.py:277), SIMILARITY_STRICT_ON (similarity.py:38), SLOP_GUARD_ON (slop.py:49), PHOTOSENSITIVITY_QC_ON (qc.py:224), SPECIALS_REVIEW_ON (contract.py:1868), ANTI_MYTH_ON (episode.py:1289, manage.py:1788), SHORTS_GUARD_ON (governor.py:236), MASTER_FLOOR_ON (dash.py:80, :763).
- LEFT OUT (INFERRED, not read line by line): gate-named cells whose TRUE may buy a model call or a rewrite - FORMAT_GATE_ON, RETENTION_GATE_ON, IDEA_GATE_ON, PRE_VOICE_CHECK_ON, VIEW_FLOOR_ON, FACE_CHECK_ON, LOOK_GUARD_ON, FACT_CHECK_ON, QC_VISION_ON, the juries and judges. For the desk: a blank there still reads off.
- GREEN (RAN): `2 passed in 0.83s`. PINS (queued after T23's, log pins/t15.log): the 24 test files that name a listed cell.

### T16 - the picture QC and the slop score - commit 7f1e4c7
- RED on bdcd8f7 (RAN: `pytest tests/test_m_qc_slop.py`): `4 failed`. Quoted: `AssertionError: ([], {'vision': 'no frames'})` (qc.py:147, :157); `AssertionError: ([], {'vision': '8 frames, 0 weak match, 0 defects'})` for frames with no `match` (the default 10, qc.py:170); `assert None == 12` (slop.record returned {} when its row write raised, slop.py:52); `('FAIL', 'the...e this video') == ('N/A', 'the ...guard is off')` (contract.py:439).
- MEND: qc.vision_check sends no frames, and any returned frame without a numeric `match` (missing, text, true/false, NaN), down the "unavailable" road it already had: a vision_unavailable problem while QC_VISION_REQUIRED is TRUE, else no problem and the words "unavailable" (which episode._qc_keepable never keeps). slop.record writes its row inside its own try and keeps the score when the write fails (one WARN line). contract.p_slop: N/A "the slop guard is off" when SLOP_GUARD_ON is FALSE and there is no score; with the guard on, no score is still FAIL (the test's guard). The judge-unreachable lines (qc.py:166-168) are untouched.
- READ: slop.score itself reads the Sheet (slop.py:24, :39); when that READ fails there is still no score and p_slop still holds the film - could not look is held, as the plan says.
- GREEN (RAN): `79 passed in 120.16s` (test_m_qc_slop, test_v83, test_duet20_f11_qc_not_looked, test_v10_growth).
- PINS (queued after T15's, log pins/t16.log): the files that hold the touched text - test_v82, test_v932, test_v12_v4c_8, test_v12_owner, test_v12_look, test_v12_drawn_b, test_m_safety_cells.

### T17 - a message says only what happened - commit e6f94ae
- RED on 7f1e4c7 (RAN: `pytest tests/test_m_notify_truth.py`): `3 failed, 1 passed`. Quoted: `assert ('OPEN', '202...55Z', 'email') == ('OPEN', '', 'dashboard')` (notify.py:749); `assert 2 == 3` (the third row was QUEUED, not tried: notify.py:738-739); `assert 'QUEUED' == 'OPEN'`. The fourth test (an alarm never reaches _deliver_now; `_alarm` has no call to it) is a guard and passed before and after, as the plan says alarms are already right.
- MEND (whatifs/notify.py, one line): _deliver_now writes channel "email" and delivered_at only when the mail went; else status OPEN, channel "dashboard", no delivered_at. No retry added; nothing in flush or digests changed.
- F50 CLOSED BY READING, as the plan reads it: a QUEUED row stays on his dashboard (open_rows takes OPEN and QUEUED) and goes by flush at the next unpaused tick. READ notify.flush: with this mend a failed mail returns False and flush stops at it, as before.
- GREEN (RAN): `13 passed in 7.30s` (test_m_notify_truth, test_mend3_lapse_words, test_job2b_quiet, test_dash1_aged).
- PINS (queued after T16's, log pins/t17.log): the plan's five plus every test file that names delivered_at or the email channel (22 files).

### T18 - no paid job starts in a pause - commit 0a5487c
- RED on e6f94ae (RAN: `pytest tests/test_m_pause_paid.py`): `1 failed, 1 passed`. Quoted: `assert 'paused - nothing to do' in '{"ok": false}\n'` for `special --kind short` (cli.py:143 stopped only `--if-due`).
- MEND (whatifs/cli.py:143, one added condition): in a pause, `special` of every kind and `produce <slot>` print "paused - nothing to do" and return, unless `--force` is on the line (his hand-run) or it is the `--check` look. The old two stops (preprod; special --if-due, which also covers --if-due --check) are unchanged.
- FOR THE DESK (READ): the comment at cli.py:142 says "hand-started ones still run: cast intro"; a hand-started cast intro now needs `--force` in a pause, as the plan's "unless --force (a hand-run)" says. special.yml:129-130 passes no --force, so a dispatched one waits (READ).
- GREEN (RAN): `12 passed in 19.62s` (test_m_pause_paid, test_job_imports, test_patch2_owner). The test also checks no Cost_Log row and that --force and an unpaused run still run.
- PINS: no test file holds the touched line's text ("paused - nothing to do" appears in no test, RAN grep); the cli tests run in the whole suite at the end.

### T19 - two false things the long video said - commit 90119e7
- RED on the T18 head (RAN: `pytest tests/test_m_long_words.py`): `2 failed`. Quoted: `'New videos wait until you decide' is contained here: its card. New videos wait until you decide.</p>` (episode.py:1489); `assert ('"thumb_ok": okt,' in 'def _finish(...` (episode.py:1205 read `okt or have_art`).
- MEND (whatifs/episode.py): the hold mail now says "New videos wait only once N videos are held at the same time." (N = HOLD_BLOCK_AFTER, the rule manage.py:659 applies; at 1 it says "New videos wait while this video is held."). The contract's thumb_ok is `okt`, the phone check's own answer on the kept picture (READ: _main_thumb checks it, qc.check_thumb, episode.py:1063-1064).
- WHAT IT MEANS (INFERRED from the code read): a one-click fix whose kept thumbnail fails the phone check is now held for its thumbnail instead of passing; the fix does not redraw a kept picture (the redraw loop stops on have_art, episode.py:1067), so such a film waits for him. I changed nothing there: the plan asks only for the check's answer.
- GREEN (RAN): `17 passed in 24.47s` (test_m_long_words, test_partb_d_thumbs, test_v12_u1fix_231, test_v12_repair_2).
- PINS (queued after T17's, log pins/t19.log): the 16 test files that name _hold, _main_thumb or have_art.

### T20 - the voice card's label - commit 5c30ddb
- READING FIRST: part 1's 15 Dec line is not in any file I can read (RAN: git grep over duet-jobs DUET/ and NOTES/, the audit branches and mends-18dec; the only 15 Dec voice rows are in DUET/JOB26/OWNER_ACTIONS_OPEN_18DEC.md: row 115 "Google's stand-by voice spoke 4 of your videos" and row 118 the blind card at 03:30 UTC). So I read the blind card's code (voice_trial._blind) for a road where a take's label differs from what plays.
- FOUND (READ voice_trial.py:194-216, tts_gemini.py:397-402): take 3's label "GOOGLE PRO" and its price are fixed before the take is made; when the Pro model fails, tts_gemini lets today's model speak by itself (`fallback:`), _say returns no model, and the card still says Pro. His tap then sets SHORT_VOICE_PRO_ON TRUE for a voice he did not hear.
- RED, LIVE (RAN: `pytest tests/test_m_voice_label.py` on 90119e7, the Pro model made to fail through tts_gemini.synth): `assert 'VOICETRIAL GOOGLE PRO' == 'VOICETRIAL GOOGLE'`; the log shows `the voice model fake-tts-pro failed (404 model not found) - today's voice model speaks instead`.
- MEND (whatifs/voice_trial.py, two lines): a Google take whose Pro model did not speak becomes ("gemini", None, voice, "GOOGLE"); the month price line reads each take's own model (unchanged for every other take).
- NOT READ: whether an ElevenLabs take can be spoken by another Eleven model than its label (the engine itself is checked, voice_trial.py:89).
- GREEN (RAN): `1 passed`; test_duet20_f12_blind_door 4 passed, test_update2_d3 4 passed, test_partb_words 19 passed. test_mend_11dec ran past my 250 s limit: in the pins.
- PINS (queued after T19's, log pins/t20.log): test_mend_11dec, test_tools_v_eleven, test_joinb, test_job4b_face, test_tv_bad_day, test_v12_owner and the above.

### T23 follow-up - an unused helper removed - commit 479042e
- FOUND (RAN): `makeup.waiting_long`, added in T23, was called by no production code, so the docs check failed (`tests/test_docs_current.py`: "whatifs/makeup.py:waiting_long: this function is used by no production code") and that check held every long video at its gate (test_v12_money's whole-video test: `problems ['contract:docs_current']`).
- MEND: the helper removed (T12, which would call it, waits). The last test of test_m_t23_refused now checks that an open approval is neither made nor lost and keeps its row for the sweep.
- GREEN (RAN): test_m_t23_refused `3 passed`; test_docs_current `37 passed` after tools/gen_docs.py.

### T24a - the hero clip priced as fal charges, in the row and once in his live cell - commit b540b37
- RED before any change (RAN: `pytest tests/test_m_clip_price.py`): `4 failed, 1 passed`. Quoted: `{'768p': 0.02} != {'768p': 0.035}`; `AttributeError: module 'whatifs.manage' has no attribute 'clipprice_upgrade'`. The fifth test (every clip row names its page and read date) is the plan's guard and passed before and after.
- MEND: core.py - the heygen row's usd_s 0.02 / 0.035 / 0.075 / 0.075 (fal's page as the desk SAW it 17 Dec); PRICE_KLING_USD and PRICE_LIVING_USD defaults 0.10 -> 0.175 (5 s x 0.035); a new cell CLIPPRICE_FLIPS_DONE. manage.py - clipprice_upgrade(st), called after both v12v2c_upgrade calls: it moves the heygen row's usd_s only where they still equal the old four (every other field and row kept byte for byte), the two PRICE cells only where they hold "0.10", stamps the cell and never runs twice; a live row with other figures is left and one WARN line names it.
- LEFT AS THEY ARE (READ, not in the plan): MODEL_LADDERS' "living" heygen usd 0.10, and the row's "read" date (2026-11-13).
- OLDER TESTS MOVED TO THE TRUE PRICE (each counts MORE per clip, never less):
  - test_v12_money (RAN `33 passed, 1 failed` before gen_docs; the one was the docs check above): 12 lines - 0.02/0.06 -> 0.035/0.075, 7 x 0.02 -> 7 x 0.035, 0.14 -> 0.245, PRICE_KLING approx 0.10 -> 0.175 (4 lines), 5 x 0.02 -> 5 x 0.035, and one Short's estimate range 100-110 -> 140-155 (measured 147.7 = 106.1 + 28 hero seconds x USD 0.015 more).
  - test_v12_mru1e (RAN 4 red -> `4 passed`): `line >= usd_s` -> `line + 1e-9 >= usd_s`, the code's own margin at clips.py:151 and :188 (0.034999999999999996 vs 0.035).
  - test_v12_motion (RAN `7 failed, 56 passed` at the true price): 5 moved - the living second 0.02 -> 0.035, PRICE_LIVING approx 0.10 -> 0.175 (3 lines), a living clip 8 x 0.02 -> 8 x 0.035, the floor's rupees a second 0.02 -> 0.035 x USD_INR.
- LEFT RED, NOT EDITED (T24b's finding: the month no longer fits at the true price): test_v12_motion `test_the_line_the_model_pick_may_cost_pays_the_floor_too` (motion.py:184: the bridge now leaves a gap, `short_inr` 1938.91 instead of 0) and `test_what_the_split_leaves_free_buys_more_seconds_up_to_the_target` (:199: the split's free money -192); test_v12_f305 1 (`...the month still fits`), test_v12_learn_16 1 (`...the month still fits`), test_tools_partb_money 8 or more (h2, t11, h7, h8: the planted months turn the paid voices, music and sound off). docs/CURRENT/SYSTEM.md shows the same at the default cells: the clips' own sounds line goes and a Short's clip seconds fall from 25 to 15 (one long video Rs 706.63 -> 856.32, one month Rs 4,961.95 -> 5,535.49).
- GREEN (RAN, one run after gen_docs): test_v12_motion + test_m_clip_price + test_docs_current + test_v12_money's whole-video test: `2 failed, 104 passed in 1080.10s` - the two are the motion tests named above; test_v101 `14 passed`.
- T24a IS NOT TO BE MERGED BEFORE T24b is settled (the plan's rule).
- FOR THE DESK: before the paid run, read each clip row's "page" and correct any row lower than its page (never lower a figure); the other rows are NOT CHECKED by me.

### T27 - his one tap "Set Rs 20,000 a month" (TAP_FIGURES.md section 1) - commit d34901a
- RED before any change (RAN: `pytest tests/test_m_allin_tap.py`, the file first, on b540b37's code): `14 failed, 2 passed` - `ImportError: cannot import name 'allin' from 'whatifs'`; `assert 'AI.card()' in 'def learn(): ...'`; OWNER_ONLY lacked `BUDGET_ALL_IN_INR`, `GITHUB_MONTH_MOST_INR`, `PUSH_MONEY`. The two that passed are the plan's guards (before the tap the caps are today's: December 7,775, January 9,260; and a month with no override keeps the fund on top). A D-PRE test was added after that run and is red by the same code (no clamp before the tap).
- MEND:
  - new whatifs/allin.py: card() sends ONE card once (kind budget_all, tier now, key budget_all|20000, one button "Set Rs 20,000/month", 19 characters), never when the cells already say it, and closes an open card by itself when they do; _answer() takes only the exact choice "BUDGETALL 20000" and only on the dashboard's road (the row's channel re-read: "dash"), writes BUDGET_ALL_IN_INR 13500, GITHUB_MONTH_MOST_INR 2360, BUDGET_FLOOR_INR and BUDGET_CEILING_INR 11140, ELEVEN_MONTH_USD 20, MONTH_CAP_OVERRIDES 2026-12=13140 and 2027-01=8340 (his other keys kept), then the stamp BUDGET_ALL_TAP_AT last, then reads what yields again; a failed write puts the old cells back, opens the card again and answers "Not done: nothing changed - tap again".
  - governor.cap_inr: every return passes allin.limit. Before the tap: a month with his own override is capped AT it (D-PRE: the fund inside it), else as today. After it: a month the tap names stands at its own override; any other month at min(his override, cells_most_inr()) or cells_most_inr() (11,140), in every mode, the fund and growth's share inside it.
  - notify: kind budget_all in the money group, named "Rs 20,000 a month", in WAITS (no clock) and AGE_KINDS (closes after CARD_OLD_DAYS untapped); the handler registered. core.DEFAULTS: BUDGET_ALL_CARD_AT, BUDGET_ALL_TAP_AT. org/strategy.OWNER_ONLY: BUDGET_ALL_IN_INR, GITHUB_MONTH_MOST_INR, PUSH_MONEY. manage.learn: allin.card() beside the push's daily step (it runs in a pause).
- TWO CHOICES FOR THE DESK (INFERRED, not in the plan's words):
  - The card's words: TAP_FIGURES line 6 says "...is set..." - true only after the tap. The card says the same with the same four numbers before it ("Set Rs 20,000 a month for everything: the pipeline gets Rs 11,140 ..."), and the tap's reply and the answered card's text are line 6 word for word. No other number is on the card (a test counts them).
  - "No default": notify gives every card with a button a default or a fallback plus a 72 h clock (notify.py:468-470). The card carries the words "nothing changes: the present caps stay" with no default handler and no clock (WAITS), so his silence changes nothing, as the plan asks; no card_rule row is written (a test checks).
- TEST 5 STOPPED (the plan's own rule): today the machine-time clock's month limit is the cell MACHINE_LIMIT_USD (machine_time.py:160; default 12, his Sheet 53.00 as the desk SAW it), moved only by his Budget +5 / -5 taps (:253). Making it GITHUB_MONTH_MOST_INR / USD_INR would put USD 23.84 (2360 / 99) in place of his 53, and the plan says the tap never touches MACHINE_LIMIT_USD. Which one rules is a design choice, so I did not type it.
- OLDER TESTS: test_v12_owner's register test counts the asked kinds: 78 -> 79 (the new kind; the same rule, nothing loosened).
- GREEN (RAN): test_m_allin_tap `17 passed`; with test_v11_stage_a, test_roles_b5, test_v12_owner, test_v12_council_5, test_v12_exec, test_docs_current: `2 failed, 348 passed` before the two fixes above (the kind sent through a variable, the 78), then those two and the tap file `19 passed`; test_v12_strategy `156 passed`; plan_guard GREEN.
- PINS (queued, log t27/pins.log): the 52 test files that name cap_inr, OWNER_ONLY, the notify lists, the all-in cells, budget_figure, limit_inr or month_override_inr.

### T27b - his second tap "My Claude credit pays" (TAP_FIGURES.md section 1b) - commit 2984e53
- READ first (the plan's order): org/finance.py credit() and cover() and governor.py's lane reads. covered_month is bounded by the line less CREDIT_FLOOR_INR, so the cover CAN take the change by its cells; no redesign.
- RED before any change (RAN: `pytest tests/test_m_allin_credit.py` with the code stashed): `11 failed in 3.79s` - `AttributeError: module 'whatifs.allin' has no attribute 'credit_card'`.
- MEND (whatifs/allin.py, after T27's code): credit_card() offers ONE card (kind credit_pays, key credit_pays|200, its text the plan's line word for word, one button "My Claude credit pays") only after the first tap, only while the lane is open and only to 2027-01-10; it closes itself when no longer offered. His tap writes, in order: MONTH_CAP_OVERRIDES 2026-12=15940 (only in December) and no 2027-01 entry; CREDIT_FLOOR_INR 990; CREDIT_COVER_MONTH_MAX_INR = the credit's usable rest, never past the line's amount less 990; then the stamp. A failure part-way restores the cells written. Also: notify (card kind, WAITS, its name), core.DEFAULTS (CREDIT_PAYS_CARD_AT, CREDIT_PAYS_TAP_AT), strategy.OWNER_ONLY + CREDIT_FLOOR_INR, manage.learn calls it.
- GREEN (RAN): test_m_allin_credit + test_m_allin_tap `28 passed in 9.02s`; tools/plan_guard.py GREEN; tools/gen_docs.py wrote SYSTEM.md.
- PINS (RAN, each file alone, 27 files that name the touched lists, cells or kinds): no red. The one pin moved by design: test_v12_owner's count of asked kinds 79 -> 80.
- FOR THE DESK (RAN): the button's label is 21 characters; WhatsApp shows 20. The plan's words kept; shorten it if the desk prefers.
- FOR THE DESK (READ): T27's fixture of his Sheet holds CLAUDE_CREDIT_LINES as text ("24.68 2026-12-05 2026-12-09; 200.0 2026-12-13 2027-01-10"); finance._data reads ONLY JSON, so with that text there are no lines and the lane reads closed - the second card would never be offered. T27's tests check the cell byte for byte and are not affected; T27b's tests set the cell as JSON. If his live cell is that text, the lane is closed today for every reader.

## Second part of the job: T28, T10, T11, T12 (the desk's order of 05:37 UTC: T10, T11, T12 next)

### T28 - his inbox closes its stale lines on a paused tick - commit b0f3821
- RED before any change (RAN: `pytest tests/test_m28_stale_lines.py`, the file first): `8 failed, 1 passed`. The one that passed is the guard: a late duty still undone stays open.
- MEND: the paused tick (manage.tick's paused branch) now runs the settle pass; each family of rows closes by its own rule in settle.py (a line whose limit or date has passed, a month that is over, an answer that settled it). machine_time, governor, digests, allin and notify each give their rule one function.
- GREEN (RAN, 18 Dec, with T10, T11 and T12 in the tree): `tests/test_m28_stale_lines.py` 9 passed.
- FOR THE DESK (READ): two rows of the desk's list of 45 (rows 78 and 106) have no T28 rule; they stay open and the test says so. The test's rows carry neutral words where the desk's list named models (the repository is public from 18 Dec; plan_guard K11).

### T10 - no money before any free check; the line voiced is the line checked - commit 0bc47b8
- RED (RAN): the 8 tests of tests/test_m_t10_free_first.py red at b0f3821, green at 0bc47b8.
- MEND (READ, the commit): Short - shorthook.free_text (short_plain, short_kept, short_story, the hook's words, the time and pause stops) runs before before_spend's paid score and again right before every voice after the last rewrite (shorthook.pre_voice; the retry roads too). Long video - the script gate's text-only checks run on the room's script before any repair, right before the voice and on every extended script; a fail is SKIPPED (a lost place, made up). The floor is estimated from the words first. Compilation - spinoff.fills tries the layout over the guide's pace band before the word judges and the voice.
- PINS moved (RAN): two tests of tests/test_m5_voice_roads.py (the open-retry road and the gate-mend road) planted a script the free check now holds BEFORE any voice, so the road they test never ran. In those two tests only, shorthook.free_text is stubbed to pass, with a comment naming the free check's own tests. tests/test_v12_f301.py `test_cases_that_cannot_fill_the_film_after_the_voice_is_bought_say_so`: the same, spinoff.fills stubbed to True. Nothing else in those tests changed. Commit 6517c2a. RAN on T10's own code (0bc47b8 plus these edits): `pytest tests/test_m5_voice_roads.py tests/test_v12_f301.py` -> `42 passed in 1004.83s`; tests/test_v12_b10.py `126 passed`; plan_guard `PLAN GUARD: GREEN`.
- The rest of T10's pins (every test file holding a touched line's text) runs inside the whole-suite run of T11/T12 below; a first pin run, stopped early when T11 began, had found only the three above.
- INFERRED (for the desk):
  - The after-room free check may stop a script that the script doctor or the hook lab would have mended later; the plan asks the check first, so I kept the plan's order.
  - The word estimate may add an extend call a short room script did not need before.
  - A free fail on the retry road (_road_again) ends the Short as FAILED, like the road's other stops.
  - The compilation's check uses the whole guide band (GUIDE_WPS, 1.5 to 4.5 words a second) in quarter steps.
  - The free check now stops the open-retry and gate-mend roads for a fail that is text only, before they can mend it; that is why the two pins above moved.

### T11 - one door to the public (F22, F27, F29, F66 and the eleven roads) - commit 2bddc43 (one commit with T12: publicdoor.py holds both, typed in one tree)
- RED (RAN, on b0f3821 with only the new whatifs/publicdoor.py copied in, because a worktree at 0bc47b8 could not be checked out over an untracked file; the roads' code was b0f3821's): `pytest tests/test_m9_public_door.py` -> `16 failed, 9 passed in 371.47s`. The 9 that passed are the plan's guards, kept green through T11 and T12: his refusal stands for ever (three statuses), nothing defaults to pass, a sample film never passes, only the judge writes a pass, and the helpers' own cases.
- MEND: new whatifs/publicdoor.py. may_go_public(film, road, path, kind) is ok only on the newest "film_verdict" row of stage public_door being "pass" for THIS cut (the SHA-256 of the file about to go out, else of the cut recorded as sent), never a film he refused (HELD_BY_OWNER, KILLED, "HELD (his word"), never a sample film, inside the month's public count (12 Shorts, 4 long videos and compilations); a carousel asks the long video's pass and that it is public. Each road asks it first: R1 YouTube Short, R2 Instagram Reel (and the Drive link it needs), R3 Facebook Reel and its finish (release.py), R4 the HD gate (hdgate.go_public), R5 the long video's upload (episode.py: a refusal uploads it private with no clock), R6 his Approve (contract.approve), R7 resume_held, R8 the HD gate's long tick, R9 the compilation and Case Files (spinoff._publish_long), R11 the carousel. R10: every tick sweep_private takes a film that has a clock and no pass off its clock once (one confirmed take-private, asked again each tick while it fails, told once). The cut that went up is recorded (feature "sent") on each platform.
- A Short refused at the door: "fail" -> "FILE_HELD (film_verdict)" (the FILE_HELD family: its place is owed); no verdict -> "HELD (no film verdict)" with its release records left QUEUED, so release.settle sends it on the first tick after its pass. The breaker card says the film judge has not passed it, never "a fault the pipeline found".
- The scan (truth.public_door_issues, in truth.issues and so in plan_guard and check docs_current): every function in whatifs/ that calls a public platform call with a privacy that is absent or not a constant must call may_go_public or ask first. Exempt, each with its reason, at most 4 (the list may only shrink): voice_lab.main, voice_trial._blind, voice_trial._trial, voice_trial.up (unlisted voice trials).
- GREEN (RAN): tests/test_m9_public_door.py `25 passed`; with the shrink test below and T12's file and T10's file `51 passed in 462.64s`.
- THE LIST OF OLDER TEST FILES (tests/conftest.py LEGACY_DOOR_FILES), BUILT BY RUNNING (RAN): the whole suite with the door on and no list, in four lanes: 125 files had a red. In those 125 files a film with no verdict row passes and the judge counts as calibrated, as before the door; every other file meets the real door. `test_the_legacy_door_list_only_shrinks` holds it at 125 or fewer. A rerun of the 125 with the old door (in progress at the push) narrows it: a file still red with the old door is red for another reason and leaves the list.
- The scan before the push (RAN): `tests/test_v12_b10.py` `1 failed, 125 passed` with publicdoor.py untracked (the package is built from git: `names a file that does not exist (whatifs/publicdoor.py)`); after the commit, that test alone `1 passed`. tools/plan_guard.py `PLAN GUARD: GREEN`.
- INFERRED / FOR THE DESK:
  - The compilation and Case Files both ask the door as kind "compilation" (they share one road, R9).
  - The sweep of R10 renames a Short waiting for his Approve with a future slot and no pass to "HELD (no film verdict)", as the plan says.
  - A row typed by hand on the Sheet (Feature_Ledger, stage public_door, status pass) would still pass a film; only the code's writers are checked (test_only_the_judge_writes_a_pass scans whatifs/).

### T12 - every paid start asks one function; a film with no verdict has an end (F66, F78, F80, F22, F27, F29, F40) - commit 2bddc43
- RED (RAN: the 17 tests with a stand-in for the code before T12 - publicdoor.may_start always yes, no sweep, no judged-hours count, no lost-long mark - because T11 and T12 were typed in one tree): `17 failed in 3.92s`.
- MEND: publicdoor.judge_ready() is ok only when the newest row stage public_door, feature judge_calibrated says "pass" (and, once whatifs/filmjudge.py is in this code, for its current version()). may_start(kind) = judge_ready(); asked FIRST by cli produce (before the four catch-ups), manage._produce_slot, the tick's Short, Case Files and compilation dispatches, shorts2.run (after the not-due line: push orders, a voice that waited and force all ask), episode.produce and spinoff's two paid entries. Not ready: nothing starts and he is told once an outage (kind judge_void, "Nothing made until the judge is ready"), the line closed when the judge is ready again. sweep(now, paused) on every tick after kill_check: stamped every tick; nothing while paused or not ready, so those hours never count (B5); when ready every made-not-public film with no verdict (Shorts waiting at the door or for his Approve, long videos with a yt_id held or waiting for his Approve; never his refusals or a sample) is given to the per-film judge once, and while it gives none its judged hours grow; at CARD_OLD_DAYS x 24 hours it is lost and owed with one grouped line - a Short "FILE_HELD (no film verdict)", a long video "SKIPPED" with the note makeup.NO_VERDICT_NOTE, which makeup._lost now counts lost with its yt_id.
- The rehearsal and the demo stand in a calibrated judge in fake mode (tools/rehearsal.stand_in_judge: the calibration row, form "stand-in", and at the door a pass for the cut about to go out); the rehearsal checks the door's own rows for its first Short and that the real door holds a film with no verdict and a cut it never judged.
- GREEN (RAN): tests/test_m_judge_ready.py `17 passed`; with T11's file `25 passed`.
- STOPPED, written up (the plan's rule: more than the plan says, or the plan and the code disagree):
  - `test_void_hours_count_once_with_the_pause` and MU.note_stop(now, "void"): they need T5's PAUSE_TALLY, which was not typed (P1 replaces it, the desk's order puts P1 after T12). Not typed.
  - `test_a_pass_whose_slot_has_passed_gets_the_next_free_slot`: a long video held at R5 is uploaded private with no clock; the road that gives it a slot after a pass is not in the plan's words (which function picks "the next free release slot", and whether R6/R8 or a new road schedules it). Not typed: a design point for the desk.
  - The per-film judge is job 29's: the sweep calls whatifs.filmjudge.film_verdict(film_id, kind, path) -> (status, evidence) when that function exists (INFERRED interface; job 28's filmjudge.py on duet/judge-19dec has no per-film function yet). Until then a ready judge leaves films waiting and the 14 judged days run.
  - CARD_OLD_DAYS's own note says 0 = off: with 0 nothing is lost (it waits); a test says so.
  - A void judge reply is asked again on the next tick (only "pass" or "fail" ends the wait); if the per-film judge is paid, the desk may want a once-a-day limit.

### THE REHEARSAL IS RED FROM T24a ON (RAN; not T10, T11 or T12)
- `WI_FAKE=1 WI_SMALL=1 python -m whatifs.cli rehearsal`, each in its own tree and work folder:
  - at 479042e (before T24a): `REHEARSAL: GREEN`, rc=0;
  - at b540b37 (T24a): `AssertionError: ('at the seed limit a tool he hears yields', ['clip_sound', 'short_music', 'sound_variety', 'voice_long', 'voice_short'], 0.0349...)` (tools/rehearsal.py:305), rc=1;
  - at 0bc47b8 (T10) and with T11 and T12: the same line.
- INFERRED: T24a prices the hero clip at what fal charges, and at the rehearsal's seed limit the month's plan can then pay the hero only with every tool he hears turned off. That is T24b's open question (what the true price takes out of the month), which waits for design v2 and his word. I did not loosen the assertion. FOR THE DESK: the rehearsal stays red until T24b is settled, or T24a is held back as the plan says ("NOT MERGED before T24b").

### T5d - December's count is 18 (his item 800) - commit 34e6191
- RED (RAN, the test file with push.py and core.py as before): `2 failed, 2 passed` (the two that passed are guards: a month with no entry keeps the rate's 23; with the push off nothing changes).
- MEND: a DEFAULTS cell PUSH_MONTH_SHORTS '{"2026-12": 18}' (setup seeds a missing key, manage.setup); push.terms takes a month's entry (never below SHORTS_PER_MONTH) in place of the rate's count.
- GREEN (RAN): tests/test_m_t5d_december.py `4 passed`; with test_roles_b5, test_m3_thirteenth, test_dash1_figures `24 passed`; test_partb_to `26 passed`; test_roles_b3 `10 passed`; test_lost_short_15dec `5 passed`.
- PINS moved: test_m3_thirteenth's December count 23 -> 18 (his word); two tests of test_roles_b5 that prove the rate's own count (23, and the make-up needing it) plant PUSH_MONTH_SHORTS "{}" so they keep proving it. test_tools_partb_money: `11 failed, 6 passed`, the same 11 as before T5d (known reds of the base).

### P4 - January's 6 a week by itself - commit edcd5c5 (typed before P1 and P2: it touches only push.py and core.py)
- RED (RAN): `assert (5, 23, 24.0) == (6, 27, 24.0)`, `1 failed, 2 passed` (guards: a rate he typed wins; a month without a dated rate keeps the cell).
- MEND: DEFAULTS PUSH_WEEK_SHORTS '{"2027-01": 6}'; push.week_rate takes the month's entry only while PUSH_SHORTS_PER_WEEK still holds its default "5"; every reader of the rate goes through push.terms (READ: grep of PUSH_SHORTS_PER_WEEK in whatifs/).
- GREEN (RAN): tests/test_m_p4_january.py `3 passed` (1 Jan: (6, 27, 24 h); 31 Dec: (5, 18, 24 h); 1 Feb: the push ended, (3, 12, None)); test_partb_to `26 passed in 301.65s`.
- PINS moved: test_roles_b5's January rate and test_partb_to's January count read the dated rate (6; 27 made in January in its walk).
- INFERRED: the push's card (already sent in December) still says "5 Shorts a week"; it is not sent again.

### P5 - Google's voice price step of 1 Jan 2027 - commit 6cd4be8
- RED (RAN): the note test `1 failed, 1 passed` (the 2027 output price's note said "reported doubling; verify").
- MEND: no figure changed (the desk read the page on 18 Dec: the cells and tts_gemini's dated switch already hold 0.50/1.00 in, 9.00/18.00 out, 25 tokens a second); the note names the page and the read date. One test pins the four figures and the 1 Jan 2027 step.
- GREEN (RAN): with test_job4b_face and test_v12_mru1e `10 passed`.
