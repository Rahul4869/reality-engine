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
