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

### Red 2 (run 2, 124 s): a Short's last 0.3 s is quieter than U14 allows
- Message: tools/rehearsal.py AssertionError ('O3: the checked Short was not handed to his eye, or something of it is out already',
  'SH202612130641', 'FILE_HELD (short_sound)'). Gate of the finished file: "short_sound: its last 0.3 s fade to 16 dB under the speaking
  level (within 13): the loop does not join" (contract.py:1027, SHORT_END_WITHIN_DB 13, core.py:1828). Format B, 51 s.
- What I measured on that run's own files: mix.wav is already at -14.0 LUFS (so shortab.master ran its loudness step), but its tail is
  still 15.7 dB under (the mp4 16.0). Running shortab.master again on a copy of that same mix.wav with the same timeline lifts the tail
  to 12.0 (passes). So in the run, master's lift step (shortab.py:838-843) did not act although the loudness step did: the units or the
  speaking level master saw differed from what the check measures, or the lift was skipped. I could not pin which in the time.
- Not every time: two more B Shorts in my runs were lifted correctly (18.3 dB -> 12.0) and passed.
- MEND (product, for the desk): make the gate and the master share one measurement - after the loudness step, measure the tail of the
  written file exactly as contract.py measures it (shortab.end_db on the file, the timeline the check uses) and lift again when it is still
  over SHORT_END_WITHIN_DB; and log master's end_db, lufs and peak into the Short's record so a red can be traced. Not a limit change.
- Related, from the pre-review (round 2 will confirm): master is one gain with no limiter (shortab.py:847), so a file can also miss the
  -16 to -12 LUFS band of the same check.

L1 trial: rc 0 (the candidate needs libEGL, absent here - same as before). Node 17/17, Plan Guard GREEN.
