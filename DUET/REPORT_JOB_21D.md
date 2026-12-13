CREDIT: USD 302 of 500 used

# JOB 21 PART D, ROUND 1 - FINAL HEAD 5 (42eaeb41), the checks as checks.yml runs them

## REDS SO FAR (pushed early; the six shards are still running)
FINAL HEAD 5 is RED on the date, today, on every machine: the 4 tests of 21A, unchanged in this commit.
Run alone on a clean copy of 42eaeb41 (13 Dec, real clock, WI_NO_SKIPS=1, no fonts folder, Python 3.11.18):
- FAILED tests/test_joinb.py::test_j7_guard_d_when_the_reserves_free_part_is_under_the_repairs_need_the_card_goes_out_at_once
  tests/test_joinb.py:306: AssertionError: 721.1 (assert 721.1 < 148.5) - shard 5
- FAILED tests/test_partb_to.py::test_to1b_a_build_the_1st_cannot_start_either_gets_one_card_with_the_budget_that_holds_it
  tests/test_partb_to.py:152: assert (not True) - shard 4
- FAILED tests/test_partb_to.py::test_to1g_a_repair_the_room_does_not_hold_gets_the_choice_at_once
  tests/test_partb_to.py:178: assert not True - shard 6
- FAILED tests/test_partb_to.py::test_to1_the_budget_said_really_holds_the_build
  tests/test_partb_to.py:186: assert (None) - shard 3
Cause: the build room counts the long-video Saturdays (US Eastern) and days left in the month from the real clock
(whatifs/governor.py:323-345, 358-366, 871-895); the tests were tuned on 12 Dec. Full analysis: DUET/REPORT_JOB_21A.md, A3 (0).
MEND: the test-only patch in 21A applies to 42eaeb41 unchanged (git apply --check passes; the four files are identical to d5c3d11).
Shards 5 and 6 already show one F each in the running suite.


## THE UNIT TESTS, SHARD BY SHARD - ROUND 1 CLOSED
- Shard 1: 3 failed, 967 passed, 1 skipped (Chrome only), rc 1, 84 min (U1 two tests, U2).
- Shard 2: 962 passed, rc 0, 151 min. GREEN.
- Shard 3: 2 failed, 942 passed, rc 1, 155 min (the date test to1; U3 t13).
- Shards 4, 5, 6: stopped by me at 69%, 69% and 74% when FINAL HEAD 6 was named (08:40 UTC), so the machine runs HEAD 6.
  Reds seen until then: shard 4 the date test to1b and U4 patch2_s1; shard 5 the date test j7 guard d; shard 6 the date test
  to1g, U3 t13, U4 b10 buyer, and U5 below. Their rest is covered by HEAD 6's run (DUET/REPORT_JOB_21E.md).
- U5 (shard 6; red alone too): tests/test_v12_owner.py::test_every_decision_has_a_plain_name - AssertionError: ['cold_start'],
  a kind with a plain name that is not asked. On HEAD 6 it is ['cold_start', 'lapsed'], with a test-only mend in 21E (E1-2).
On HEAD 6, U2, U3 and the 4 date tests are green.

Shard 1: 3 failed, 967 passed, 1 skipped (the Chrome-only skip), 4744 deselected, rc 1, 84 min.
The reds of shards 2 to 6 below were found while they run: each F's place in the -q dot line, matched to the shard's own
collected order (RE_SHARD=i/6 --collect-only); the method put the 4 date tests at their right places. Each was then run
again alone on a clean copy of 42eaeb41 (no fonts folder, WI_NO_SKIPS=1). Beyond the 4 date tests above:

### U1. Two Short productions held: the title arm (rehearsal Red 1), then the tail of a Short (Red 2) - shard 1
- FAILED tests/test_v12_floor_his_word.py::test_a_long_video_about_a_promoted_short_ends_on_his_line_and_pays_nothing_for_it
  AssertionError: the Short of this id was not made: {"ok": false, "held": true, "id": "SH209911120900", "kind": "short",
  "format": "A", "failed": ["short_story"], "premise": "What if the wind kept every word you said?"}
- FAILED tests/test_patch2_shipped_s2.py::test_two_shorts_are_made_and_released_under_the_shipped_switches
  tests/test_patch2_shipped_s2.py:20: checks {'FAIL': 1, 'N/A': 1, 'PASS': 6} (assert 1 == 0)
Cause: the same fault as rehearsal Red 1 (the offline writer does not know the title arm). With the title mend in, both
move on and stop at short_sound, "13.3 dB under (within 13)", the same every run at their fixed ids: rehearsal Red 2.
In one hand run of s2's production with the title mend, its C Short stopped first at 123 s: rehearsal Red 3. These two
tests go green only when Reds 1, 2 and 3 are all mended. Red 2's mend (master() measured with the gate's own end_db, the
lift held under -1 dBFS) lifts a saved file 13.3 -> 12.0 with peak -1.0, but the test stays red. Traced inside the test
(SH209911120900, format A): before master the last 0.3 s sit 32.4 dB under the speaking level; master makes mix.wav 12.0;
the gate reads the made SH209911120900.mp4 at 13.2. Two reasons: (a) the made file is AAC - it decodes 28.331 s against the
mix's 28.310 s, so the gate's last 0.3 s is shifted by about 21 ms of encoder tail and loses the louder start of the window
(the mix's last 0.3 s: -21.9 dBFS at its start, -40 at its end - the end itself decays); (b) the lift cannot go further,
because the region it lifts holds a loud hit (-20.8 dBFS at 0.4 s from the end) and one flat gain would clip it - so a
third try, landing the lift 3 dB inside the limit, still made 11.8 in the mix and 13.1 in the file.
I stopped after three tries at this fault, as START.md says. The desk's choice of mend, each a product change:
- measure and lift on the made file itself (master after _assemble, re-mux the audio once; shorts2.py:1148, 1093), and
- let the sound after the last word hold to the last frame instead of decaying (a bed that sustains, or a short limiter on
  the lifted region), which is U14's own promise, "no fade-out at the end".
Not a mend: raising SHORT_END_WITHIN_DB or END_LIFT_MAX_DB (limits).
Side note from the same run: with the title mend, floor_his_word fails at its O3 line, 'FILE_HELD (short_sound)', and its
message lists three platform files of SH209911120900. Not a product fault as far as I can see: with no card for his eye (the
Short was held), the test's own t0 is None (its lines 87-88) and it then lists every file of that id in the shared
_platform folder, earlier tests' included. The real red is the status, FILE_HELD by short_sound.

### U2. The sellable package carries other creators' channel ids - shard 1
- FAILED tests/test_v12_b10.py::test_the_real_package_texts_are_clean_beyond_the_named_baseline
  tests/test_v12_b10.py:570: 65 personal hits of kind channel_id, for example
  'whatifs/smallwatch.json:131: channel_id ("key": "UCS_SDs_CE5-Z2cJjiasP1Cw"' and
  'tests/test_update_watch.py:35: channel_id (setting("SMALL_WATCH_LIST", "@onehandle, grower:UCabcdefghijklmnopqrstuv, ...'
Cause: UPDATE 1 U2 added whatifs/smallwatch.json (61 real YouTube channel ids of watched small channels) and its test
(4 made-up ids); tools/package.py personal_hits finds them and neither file is in the named baseline (_allowed, package.py:142).
Mend: the desk's choice, not a test change of mine - leave smallwatch.json out of the package (it names other people's
channels in a product meant for a buyer) or name both files in the baseline. Widening the baseline to get green would be
loosening a check, so I give no patch.

### U3. The idle tick reads Technique_Library alone - shards 3 and 6 (PRODUCT MEND, tested)
- FAILED tests/test_third_t13.py::test_t13_an_idle_tick_reads_no_tab_alone_while_his_words_wait_and_after_the_seeds_are_judged
  tests/test_third_t13.py:67: tabs read alone in the idle tick: ['Technique_Library']   (shard 3)
- FAILED tests/test_third_t13.py::test_t13_an_idle_tick_with_the_dashboard_reads_no_tab_alone_that_it_did_not_write
  tests/test_third_t13.py:39: tabs read alone in the idle tick: ['Technique_Library']   (shard 6)
Cause: UPDATE 1 U11 put notdone.week_lines() into the dashboard's observations (whatifs/owner_view.py:124-126), which the
snapshot builds in every tick; notdone.pending reads TABS_SEEN (notdone.py:27, 130) and Technique_Library is not in the
tick's one batch read (manage.py DASH_TABS). On the live road that is one more Sheet request every 30 minutes.
Mend: read it in the batch. With it: tests/test_third_t13.py and tests/test_job2b_tick.py 13 passed; Plan Guard GREEN.
```
--- a/whatifs/manage.py	2026-12-13 07:37:28.037647834 +0000
+++ b/whatifs/manage.py	2026-12-13 08:23:55.300700137 +0000
@@ -363,10 +363,11 @@
 
 DASH_TABS = ("Lessons", "Playbook", "Dash_Acks", "Analytics", "Scoreboard", "Data_Rules", "Cache_Stats", "Decisions", "Run_Log", "Expiry_Calendar", "Risks", "Features",
              "Trend_Brief", "Demand_Signals", "Slop_Scores", "Model_Changes", "Experiments", "Palace_Items", "Exams", "Core_Screens", "Breakout_Scores", "Premise_Bench", "Outlier_Lab",
-             "LanguageWatch", "Candidates")      # THIRD PR T13: the dashboard snapshot's tabs (dash.publish, every tick on the live road) came alone, one Sheet
+             "LanguageWatch", "Candidates", "Technique_Library")      # THIRD PR T13: the dashboard snapshot's tabs (dash.publish, every tick on the live road) came alone, one Sheet
 #                                                         request each; the tick's one batch reads them with TICK_TABS (tick() below). LanguageWatch and Candidates: the
 #                                                         weekly line in the snapshot's plan (strategy.brief -> weekly) while it is due. Premise_Bench and Palace_Items are
 #                                                         also read in every tick by seedbook.judge once the seeds are in (Duet's F5) and by touches.follow (F6)
+#                                                         Technique_Library: the snapshot's "not done by us yet" lines (notdone.week_lines, UPDATE 1 U11) read it in every tick
 WORD_TABS = ("Palace_Playbooks",)      # THIRD PR (Duet's F6): touches.follow reads it in every tick while a word of his waits to be used once
 
 def _exam_tab():
```

### U4. Two tests red inside their shard and green alone (order-dependent) - shards 4 and 6
- tests/test_patch2_shipped_s1.py::test_one_long_video_is_made_whole_under_the_shipped_switches (shard 4)
- tests/test_v12_b10.py::test_a_buyers_channel_never_shows_the_sellers_name (shard 6)
Both pass when run alone on the same copy, so a test run before them leaves state behind. Their own messages print when
the shards end; I add them and the cause then.

## THE REHEARSAL IS RED ON FINAL HEAD 5 (fonts folder in, as checks.yml's shard 1)
Two runs, two different reds. Both depend on the time the Short is drawn, so GitHub can be green or red on the same commit.

### Red 1 (run 1, 142 s): a Short's title - the offline writer does not know the title arm of UPDATE 1 U7
- Message: tools/rehearsal.py:218 AssertionError "the rehearsal's Shorts were not made"; Short SHB...0631 (format A) HELD at the short gate,
  check short_story: "the title 'What If a Tiny Rain Appeared on Your Table?' is not ONE plain statement with 'you' or 'your' in its first three
  words and no question mark; ... has 0 words in capitals".
- Cause: U7 gives formats A and C two title arms (core.py:1819 SHORT_TITLE_ARMS; formats.py:609-625 TITLE_STATEMENT). shorts2.title_form
  (shorts2.py:465-478) picks the arm fewer made Shorts carry, a tie broken by sha1 of the Short's id. When it says "statement",
  shortab.py:178-183 demands a statement title. The arm reaches the writer only in the SYSTEM brief (formats.title_text); the offline
  writer (fakes.fake_reply -> _fake_short, fakes.py:378) gets only the user part of the ask, and fakes.py is not in the diff: its A and C
  titles are always questions (fakes.py:295, 329). So the rehearsal is red whenever an A or C Short draws "statement" (by the id = the clock).
- Proven: forced title_form "statement" for A and C (wrapper, no file changed): red the same way without the mend; with the mend below the
  Shorts are made (short gate 7/7) and the rehearsal goes on.
- MEND (one line of product, three of the offline writer; CLAUDE.md: "The offline writer (fakes._fake_short) must pass the seat for every
  premise"). The product line puts the arm into the ask too, so the real writer also reads it next to the brief (a few tokens, no new call):

```diff
diff --git a/whatifs/fakes.py b/whatifs/fakes.py
index b25017a..2f540fd 100644
--- a/whatifs/fakes.py
+++ b/whatifs/fakes.py
@@ -388,6 +388,9 @@ def _fake_short(prompt):
         if fmt == "B":                                                        # a part of a series: its stem, the day the prompt names, the word that fills
             dm = re.search(r"SERIES DAY: (\d+)", str(prompt)); day = int(dm.group(1)) if dm else 1
             return json.dumps({"title": f"{g(title)} (Day {day})", "series": g(title), "subject": g(subj), "promise": f"Day {day}", "bar": verdict, "beats": bs})
+        if re.search(r"^TITLE FORM: statement\b", str(prompt), re.M):             # UPDATE 1 U7: the statement arm the code chose (shorts2.write) is a statement
+            pm2 = re.search(r"\b[Yy]our (\w+)", title); place = pm2.group(1).title() if pm2 else "Room"
+            title = f"Your {place} Just Got a {w.split()[-1].upper() if w.split() else 'THING'}"
         return json.dumps({"title": g(title), "subject": g(subj), "promise": g(promise), "verdict": verdict, "beats": bs})
     title, promise, beats = _SHORT_FAKE[fmt][len(before) % len(_SHORT_FAKE[fmt])]
     f = lambda t: t.replace("{W}", w.title()).replace("{w}", w)
diff --git a/whatifs/shorts2.py b/whatifs/shorts2.py
index 24a37f8..a04b6c7 100644
--- a/whatifs/shorts2.py
+++ b/whatifs/shorts2.py
@@ -675,6 +675,7 @@ def write(topic, fmt, hook, ep, hist, title=""):
         system += LRN0.card_prompt("short")      # v12 B8 step 14b: the card's rule text, "" while it has none
     except Exception as e: log(f"short card text not read: {type(e).__name__}: {scrub(e)[:160]}", "WARN", ep)      # SHORT_FIXES F2: the fault's own words, not its type only
     base = f"PREMISE: {topic['premise']}\nSHORT FORMAT: {fmt} \"{FMT.short_name(fmt)}\"\n" + (f"EARLIER SHORTS (format: opener): {' | '.join(before)}\n" if before else "")
+    if title == "statement" and fmt in FMT.TITLE_STATEMENT: base += "TITLE FORM: statement - the title says the premise as ONE plain statement, no question mark (the brief's title rule)\n"      # UPDATE 1 U7: the arm in the ask too (the offline writer reads only this part)
     from whatifs import shortab as AB
     day = AB.day_of(topic["premise"]) if AB.on(fmt) and FMT.SHORTS[fmt].get("ending") == "next_day" else 0      # JOB 3: a Short of format B tells one day of its premise's series
     if topic.get("origin") == "breakout":                              # v12 V2c-b: the follow-up of a winner continues it - a repeat would be held by short_kept
```

### Red 2 (run 2, 124 s; seen again in a third run): a Short's last 0.3 s is quieter than U14 allows
- Message: tools/rehearsal.py AssertionError ('O3: the checked Short was not handed to his eye, or something of it is out already',
  'SH202612130641', 'FILE_HELD (short_sound)'). Gate of the finished file: "short_sound: its last 0.3 s fade to 16 dB under the speaking
  level (within 13): the loop does not join" (contract.py:1027, SHORT_END_WITHIN_DB 13, core.py:1828). Format B, 51 s.
- What I measured on that run's own files: mix.wav is already at -14.0 LUFS (so shortab.master ran its loudness step), but its tail is
  still 15.7 dB under (the mp4 16.0). Running shortab.master again on a copy of that same mix.wav with the same timeline lifts the tail
  to 12.0 (passes). So in the run, master's lift step (shortab.py:838-843) did not act although the loudness step did: the units or the
  speaking level master saw differed from what the check measures, or the lift was skipped. I could not pin which in the time.
- Not every time: two more B Shorts in my runs were lifted correctly (18.3 dB -> 12.0) and passed.
- SEEN AGAIN (third run, format A, 28 s): "its last 0.3 s fade to 13.4 dB under the speaking level (within 13)". Here the cause is clear.
  On that run's own mix.wav: measured as shortab.master measures (the 48 kHz samples) the tail is 12.0 dB under - exactly master's target
  (within - 1); measured as the check measures (shortab.end_db: ffmpeg, 16 kHz mono) the SAME file is 13.3, the mp4 13.4. The two
  measures differ by more than master's 1 dB margin, so master stops at "pass" and the gate fails.
- A SECOND FAULT IN THE SAME LIFT (product, money-neutral, sound): that mix.wav is written PCM_16 and has 26 clipped samples at 27.80 s,
  just after the last word (27.48 s) - the lift raised a sound after the last word past full scale. Its true peak reads +0.3 dBTP
  (ffmpeg ebur128), above the -1 dBTP that master promises (SHORT_TRUE_PEAK_DB; shortab.py:840-848). No check reads the peak, so a
  clipped Short passes the gate whenever the tail happens to pass.
- MEND (product, for the desk): make the gate and the master share one measurement - after the loudness step, measure the tail of the
  written file exactly as contract.py measures it (shortab.end_db on the file, the timeline the check uses) and lift again when it is still
  over SHORT_END_WITHIN_DB; and log master's end_db, lufs and peak into the Short's record so a red can be traced. Not a limit change.
- Related, from the pre-review (round 2 will confirm): master is one gain with no limiter (shortab.py:847), so a file can also miss the
  -16 to -12 LUFS band of the same check.

### Red 3 (with the title mend in, two runs, 123 s and 124 s): the whole-story Short (format C) is too short
- Message: tools/rehearsal.py AssertionError ('the whole-story Short was not made', ... 'SHC2026121307..', 'failed': ['short_shape']);
  the short gate: "short_shape: the Short is 124 s long (format C: 125 to 165 s)". Seen with the title arm forced to question as well
  as to statement, so it is not the title mend.
- Cause: THE ONE PR q2 caps the silence between a Short's lines at SHORT_GAP_MAX_S 0.25 s (core.py:1824; voice.py, the gap_cap lines),
  and U12 directs the guide at SHORT_WPS 3.0. The offline writer's one C script (fakes.py:329-364, 34 lines, 370 words) was sized for
  the old gaps and pace; it now speaks for 123-124 s, under the band. fakes.py is not in the diff.
- Why no one-file mend fits: test_format_c.tl_of (tests/test_format_c.py:204) still times a script at 0.40 s a word and 0.42 s gaps. On
  that clock the same script is 162.58 s (band top 165); on the new voice it is 124 (band floor 125). The two clocks differ by about
  30% and the band is 125-165, so lengthening the script by 12 words made the rehearsal's clock fit but test_c3 and test_c4 red
  (167.38 s) - I tried it and threw it away.
- MEND (for the desk; test + offline writer, no limit touched): time test_format_c.tl_of at the product's own pace - 1/SHORT_WPS seconds
  a word and SHORT_GAP_MAX_S between lines (on that clock today's script is 132.3 s) - and lengthen the C script by about 40 plain words so
  both clocks sit near the middle of the band (about 145 s). test_c4's own explicit paces stay as they are.

### Red 4 (fourth run, format A): the bed of a Short measures out of its band
- Message: rehearsal O3 again, 'FILE_HELD (short_bed)': "short_bed: the bed is 27.2 dB under the voice (from 6 to 26 dB)".
- Cause (traced from the code, one run seen): U13 moves SHORT_BED_UNDER_DB 14 -> 20 (core.py, manage.py UPDATE1_FLIPS) and makes the bed
  beat-led with no held note (SHORT_BED_PAD_ON FALSE), while check short_bed (shortab.py:1015-1031) still measures the bed only inside the
  Short's pauses against the fixed band BED_UNDER (6, 26) (shortab.py:52). With the q2 gap cap the pauses are short ("the music needs
  1 s of pause to be measured" in the log), a beat-led bed has quiet gaps between its notes, and 6 dB of room over a 20 dB target is
  not enough: the made file read 27.2.
- MEND (product, for the desk): set the bed's gain from the check's own measurement on the mixed file (as the fix-up of red 2 should),
  or measure the bed on its own track before the mix. Changing BED_UNDER is a limit change and the desk's call, not mine.

### What the rehearsal reds mean
Four separate causes, each tied to the clock or the Short's id, so GitHub's rehearsal can be red or green on the same commit. In my six
runs on FINAL HEAD 5 (two plain, four with the title arm forced) it went red every time, at a different point. Red 1 has a tested mend (above); reds 2, 3 and 4 need product or test
changes the desk should choose.

L1 trial: rc 0 (the candidate needs libEGL, absent here - same as before). Node 17/17, Plan Guard GREEN.
