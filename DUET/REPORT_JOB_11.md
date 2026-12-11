CREDIT: USD unknown of 500 used (this job cannot read the figure; the last one known is USD 42, from job 10's report)

# REPORT JOB 11 - THE TOOLS SOAK: a fake month with the three new tools ON, one fault at a time

Heads (re-checked with git ls-remote): tools-v ee5d948, tools-s 744bd3e, tools-i 91e6706, join 76c98aa. None has moved.
Where it ran: a LOCAL scratch merge, never pushed. The three tools do NOT merge onto the join head 76c98aa: merging tools-v
alone conflicts in 10 files (docs/CURRENT/SYSTEM.md, tests/test_k12_voice.py, tests/test_v12_owner.py, whatifs/cli.py, core.py,
costguard.py, notify.py, shortab.py, voice.py, voice_trial.py). So the scratch merge is the three tools on their own base
b2394b8: ee5d948 + 744bd3e (conflict only in SYSTEM.md) + 91e6706 (conflicts in SYSTEM.md, whatifs/notify.py, where both lines
were kept, and the pin in tests/test_v12_owner.py, set to 73). Local commit cb7c252, in /home/claude/toolsmonth.
The walk: January 2027 on a moved clock (the core.now_utc trick from duet/year). Four long videos on the Saturdays, 12 Shorts and
2 builds. A long video runs voice.narrate (the real ElevenLabs road with fal answered by a stand-in), then clipsound.prefetch and
long_pieces on 4 bought clips. A Short runs shorts2's voice, music bed and 3 clip sounds. The rest of each video is booked at its
costguard lines. The clip-sound call runs its real (non-fake) road with fal_run stood in. Every cell is at its shipped default,
except the conftest pins put back to live values, SHORTS_PER_MONTH 12 (the live Sheet) and FAL_FUNDED_USD 1000.
No product code changed. Every run used WI_FAKE=1 and a dummy FAL_KEY. Nothing was bought and nothing reached the network.

## Faults, most serious first (all new; V-3, S-1, I-1 etc. of job 10 are not repeated, only measured where the month shows them)

### T-1, sure: with the ElevenLabs voice at its shipped price, the month can no longer pay any ranked hero clip, and the rehearsal goes RED
- Live, FAL_KEY is present, so eleven.picked() is True and costguard.lines("long") prices the narration at Rs 128.3. Google's
  voice costs Rs 24.8 (whatifs/costguard.py:276, voice_inr). governor.line_usd_s() (whatifs/governor.py:515) falls from
  USD 0.023 at base b2394b8 (0.0216 at the join head) to USD 0.0146 with the tools. The cheapest ranked hero clip,
  HeyGen Video 1, costs USD 0.02.
- So clips.pick (whatifs/clips.py:124-139) returns fits False: "NO ranked model costs at most USD 0.015 a second - the month's plan
  does not fit". By its own rule, "the month makes fewer Shorts".
- The repo's own rehearsal (one of the four checks every change must pass) stops at tools/rehearsal.py:276 with "the hero clip
  model is not the clip market's pick" (line USD 0.012 after the run's spending). This is with the tools on and FAL_KEY present.
  The same scratch merge WITHOUT FAL_KEY (as CI runs it) is REHEARSAL: GREEN, line USD 0.022.
- CI never sees this fault. Live, it shows as soon as the tools are merged.
- tools-v alone gives 0.0156, tools-s alone 0.022 and tools-i alone 0.023, so the voice's price is the cause.
- Failing test: tests/test_duet_toolsoak_line.py::test_duet_toolsoak_with_the_elevenlabs_voice_the_clip_market_still_fits_the_month
  ("the month can pay USD 0.0146 a hero clip second (Google's voice: USD 0.0220); the long video's voice line is Rs [128.3]
  (Google's: Rs [24.8])"). The control (Google's voice, all else the same) passes.

### T-2, sure: a SLOW ElevenLabs costs every long video 73 minutes and Rs 31.75, for no audio
- Every queued request is sent, waits its full 600 s (eleven.py:322-326 _call, fal_run timeout=600) and is booked "unsettled"
  (eleven.py:361). prime (eleven.py:413-421) submitted all of them up front.
- Live has 3 workers, so 22 requests of a long video take 22/3 x 600 s = 73 min of waiting. Then the whole narration is
  re-voiced by Google.
- Over the month: 102 requests booked unsettled, USD 3.09 of the month's USD 6 ElevenLabs stop gone with nothing voiced.
  Month spend Rs 3869 against Rs 3746 for the control.
- A Short waits up to 20 min (voice 600 s + music bed 600 s): late, inside its 60-min job.
- Root: V-3 (prime does not cancel the queue). This is its costliest form, with a delay V-3 did not measure.
- Failing test: tests/test_duet_toolsoak_month.py::test_duet_toolsoak_one_fault_a_month_no_video_lost_late_or_paid_twice_inside_the_cap[voice_slow]
  ("EP202701020807 (long) waited 73 min for the tools (one wait of each: 15 min)").

### T-3, sure: a film stopped after its narration and resumed pays the ElevenLabs narration twice
- The narration is made inside the plan stage (whatifs/episode.py:169). The plan checkpoint is saved only at episode.py:734,
  after the whole stage. The voice cache lives under the job's own WORK (whatifs/tts_gemini.py:446, WORK/_tts_cache), so a
  new GitHub job starts with an empty cache.
- A stop between the narration and the checkpoint re-buys every request: the narration is 11 requests, and the resumed film
  booked 22 (Rs 34.30 in all, Rs 17.15 of it the first time).
- This shape already existed with Google's voice. It now costs 5x as much.
- The clip sounds are safe on a resume after the assets checkpoint: 4 rows for 4 clips.
- Failing test: tests/test_duet_toolsoak_month.py::test_duet_toolsoak_a_film_stopped_after_its_narration_and_resumed_pays_the_voice_once.

### T-4, sure: a month in which a new tool never worked is told to nobody
- The voice down or slow (16 of 16 videos on Google's voice), or the clip sound failing, timing out or silent (16 of 16
  without it): the owner gets no message.
- The voice fallback goes to the log and core.note_degraded (whatifs/voice.py:343-345). Only a long video's Episodes notes
  read it (episode.py:1085 take_degraded); a Short gets nothing. Clip sound writes a log line only.
- With silent replies, 52 sounds were paid and none was heard.
- His only message all month was the build_wait note.
- Failing tests: tests/test_duet_toolsoak_month.py::test_duet_toolsoak_a_month_the_tool_never_worked_is_told_to_him_in_plain_words
  [voice_down, voice_slow, sound_fail, sound_timeout, sound_silent].
- Whether he should be told is a desk decision (FOR THE DESK 2). The test pins "told in plain words", as JOB 11 asks.

### T-5, sure, small: the month-stop note says "until the 1st", but later Shorts speak with ElevenLabs again
- eleven.py:290-291 (_note_month): "Until the 1st your videos are voiced by Google's voice". The door (eleven.py:300-303) only
  refuses an ask that does not fit what is left, so a smaller narration after the stop still passes.
- With the stop at USD 1.2, the long video of day 23 was refused (one note was sent). The Shorts of days 24 and 26 were then
  voiced by ElevenLabs.
- Failing test: ...[voice_stop] ("the note says Google's voice speaks until the 1st (day 23), but these later videos are voiced
  by ElevenLabs: ['SH202701240907', 'SH202701260907']").

### Measured, known (S-1 of job 10): a clip-sound time-out books each long video's sounds twice
- prefetch (clipsound.py:298-305), then long_pieces again (clipsound.py:310-322). 8 unsettled rows for 4 clips per long
  video, 68 rows in the month, up to 10 min of waiting.
- Failing test: ...[sound_timeout].

## What happened to the month, fault by fault

| failure put in | videos made / on time | stand-by | paid calls counted (stand-in calls -> Cost_Log rows) | month total vs cap | what the owner was told |
|---|---|---|---|---|---|
| none (control) | 16/16, no wait | not used: 16 ElevenLabs, 12 bought beds | ElevenLabs 70 -> 70 (USD 2.54); clip sound 52 -> 52 | Rs 3746 of 5350 | build_wait (the day-18 repair waits for the 1st) |
| voice down (503) | 16/16, no wait | whole: 16 Google narrations, 12 code beds | ElevenLabs 312 tries -> 0 rows; Google 32 rows; clip 52 -> 52 | Rs 3563 of 5350 | nothing about the voice (T-4) |
| voice slow (time-out) | 16/16 made; each long video +73 min, Shorts up to +20 min (T-2) | whole: 16 Google, 12 code beds | ElevenLabs 102 -> 102 unsettled (USD 3.09, nothing voiced) | Rs 3869 of 5350 | nothing about the voice (T-4) |
| voice without timings | 16/16, no wait | not needed: 16 ElevenLabs | 70 -> 70 | Rs 3746 of 5350 | nothing needed |
| month's voice stop mid-month (USD 1.2) | 16/16, no wait | day-23 long video Google; beds code all month (voice reserve) | ElevenLabs 45 -> 45 (USD 1.13, under the stop) | Rs 3618 of 5350 | one voice_month note, but later Shorts used ElevenLabs (T-5) |
| clip sound fails (500) | 16/16, no wait | whole: every clip keeps the code's sound | 68 tries -> 0 rows (long videos ask twice) | Rs 3735 of 5350 | nothing (T-4) |
| clip sound times out | 16/16, long videos up to +10 min | whole | 68 -> 68 unsettled: 8 per long video for 4 clips (S-1) | Rs 3749 of 5350 | nothing (T-4) |
| clip sound silent | 16/16, no wait | whole: code sound kept | 52 -> 52 (paid, nothing heard) | Rs 3746 of 5350 | nothing (T-4) |
| money door refuses | 16/16, no wait | whole: 16 Google, 12 code beds, 0 clip calls | 0 ElevenLabs, 0 clip; Google 32 | Rs 3404 of 5350 | 2 x build_wait (both builds wait for the 1st) |
| film stopped after its narration, resumed | 16/16 | n/a | first long video: 11 requests needed, 22 booked (T-3) | Rs 3763 of 5350 | nothing |

Every month stayed inside its cap; the largest was Rs 3869 of Rs 5350. No video failed or was lost. Each stand-by ran whole: one
engine per narration, one bed all bought or all code-made, each clip with its own sound or the code's.
The split at the start of every month, tools on: plan 12, fit 12, free_inr Rs 16 (need Rs 5334 of Rs 5350 on offer).

## FOR THE DESK
1. T-1 decides whether the tools can merge as they are. At the ElevenLabs price the clip market says the month does not fit.
   The live rehearsal (with FAL_KEY) would be red, and the governor would make fewer Shorts. The ways out are price levers
   and plan levers, and they are the desk's to choose. Note that CI cannot see this without a FAL_KEY-like condition in a test.
2. Should he be told when a new tool silently fell back for a whole month (T-4)? Today a whole month on Google's voice, or
   52 paid silent sounds, never reaches him. JOB 11 asks for plain words; the test pins that.
3. A slow fal service (T-2): whether the voice should stop sending after the first time-out. That is V-3's mend, and this soak
   puts its price at 73 min and Rs 31.75 a long video.
4. The month-stop note wording against the door's rule (T-5): change the words or the rule.
5. The narration before the plan checkpoint (T-3): re-buys on every resume. Where the voice cache or checkpoint should live is
   the desk's choice.
6. The three tools do not merge onto week-10dec-join 76c98aa (10 files). This soak ran on their own base b2394b8, so the join
   head with the tools was not walked.
7. Builds: in a normal 4 + 12 month, a repair on day 18 already waits for the 1st after one change on day 4 (job 10 listed it as
   possible; here it happens every month). With the tools on, the month's margin is Rs 16.

## Test runs (all in /home/claude/toolsmonth, the local scratch merge; . /home/claude/venv311/bin/activate)

1. `WI_FAKE=1 WI_SMALL=1 timeout 2400 python -m pytest tests/test_duet_toolsoak_month.py -q -s -p no:cacheprovider --tb=line`
   exit 1. Last 5 lines:
   ```
   FAILED tests/test_duet_toolsoak_month.py::test_duet_toolsoak_a_month_the_tool_never_worked_is_told_to_him_in_plain_words[voice_down]
   FAILED tests/test_duet_toolsoak_month.py::test_duet_toolsoak_a_month_the_tool_never_worked_is_told_to_him_in_plain_words[voice_slow]
   FAILED tests/test_duet_toolsoak_month.py::test_duet_toolsoak_a_film_stopped_after_its_narration_and_resumed_pays_the_voice_once
   9 failed, 6 passed in 585.09s (0:09:45)
   rc=1
   ```
   The 6 passes: the control, voice_down, voice_no_timings, sound_fail, sound_silent and door_refuses in the one-fault test.
   An earlier run (door_refuses still in the "told" list) ended "10 failed, 6 passed in 636.86s". A refusing door is fal's
   empty credit or the month's cap, which are told elsewhere, so it was taken out of that list.
2. `WI_FAKE=1 WI_SMALL=1 timeout 900 python -m pytest tests/test_duet_toolsoak_line.py -q -p no:cacheprovider --tb=line` exit 1. Last lines:
   ```
   /home/claude/toolsmonth/tests/test_duet_toolsoak_line.py:33: AssertionError: with the tools at their shipped defaults the month can pay USD 0.0146 a hero clip second (Google's voice: USD 0.0220); the long video's voice line is Rs [128.3] (Google's: Rs [24.8]); the clip market says: HeyGen Video 1: 1124 points on the ranking at USD 0.02 a second; NO ranked model costs at most USD 0.015 a second - the month's plan does not fit
   =========================== short test summary info ============================
   FAILED tests/test_duet_toolsoak_line.py::test_duet_toolsoak_with_the_elevenlabs_voice_the_clip_market_still_fits_the_month
   1 failed, 1 passed in 13.27s
   ```
3. The rehearsal, tools on, FAL_KEY dummy, no fault:
   `WI_FAKE=1 WI_SMALL=1 WI_WORK=/tmp/tsoak/reh_none FAL_KEY=dummy-fal-key-for-tests FONTCONFIG_FILE=/tmp/tsoak/fc/fonts.conf PYTHONPATH=. python /tmp/tsoak/runner/reh_run.py none`
   The wrapper runs `cli.main()` with argv rehearsal, blocks every socket, and counts calls. It is outside the repo. Exit 1. Last lines:
   ```
   AssertionError: ("the hero clip model is not the clip market's pick", "HeyGen Video 1: 1124 points on the ranking at USD 0.02 a second; NO ranked model costs at most USD 0.012 a second - the month's p
   JOB11 REH none calls {'elevenlabs/tts/eleven-v4': 15, 'clip_sound': 16, 'elevenlabs/music/v2.5': 1, 'elevenlabs/sound-effects/v3': 2} rows {('eleven_tts', 'characters'): 15, ('clip_sound', ''): 16, ('
   real	4m16.128s
   user	5m28.270s
   rc=1
   ```
   Before that point, both Shorts passed "contract short 8/8" and "short_file 9/9" with the ElevenLabs voice, bed and clip
   sounds. The long video passed "contract final 28/28" and was scheduled. Calls = rows for every tool.
   The FONTCONFIG alias (Anton -> DejaVu Sans) only stands in for the font the workflows fetch. Without it, the first try
   was held on short_type (this machine's font, known from jobs 9 and 10).
4. Same, WITHOUT FAL_KEY (as CI runs it): exit 0. Last lines:
   ```
   learning: 19 case(s), 7 window memo(s), the Librarian has not run
   ORG REHEARSAL: 14 / 14 links GREEN
   REHEARSAL: GREEN
   JOB11 REH none calls {'clip_sound': 34} rows {('gemini_tts', ''): 66, ('clip_sound', ''): 34}
   rc=0
   ```
5. `python tools/plan_guard.py` on duet/tools-check: `PLAN GUARD: GREEN`.

## Not run, and why
- No real service (ElevenLabs, fal, YouTube, Google, Sheets, mail): the brief forbids it. Every fault is a stand-in at fal_run /
  eleven._fake / MD._paid_dl. Real fal time-out and refund behaviour is not proven.
- The whole episode.produce per fault: too slow on this loaded machine (one rehearsal is 4 to 10 min). The month walks the
  tools' own roads (voice.narrate, clipsound.prefetch / long_pieces, shorts2 voice and bed, builds.dispatch) and books the rest
  of each video at its costguard lines. Render, upload and the gates per fault were not walked.
- The rehearsal was run only for the control (with and without FAL_KEY). The voice_slow rehearsal was planned and not reached.
- The join head with the tools: they do not merge onto it (see above).
- The clip-sound money door in FAKE: clipsound skips door and fal in FAKE by design, so the real road was forced (CS.FAKE False).
- The full test suite: forbidden on this machine. Only the two new files ran.
- "Paid twice" across two Shorts of one topic, and the voice cache across a re-take of a Short: not reached.

## Commits pushed (branch duet/tools-check only)
- 0197070 JOB 11: failing test - with the ElevenLabs voice at its shipped price the month's hero-clip line falls under every ranked clip
- 4f9ac8f JOB 11: the tools soak - a fake month of 4 long videos and 12 Shorts with the three tools on, one fault at a time
- the commit that adds this report, DUET/REPORT_JOB_11.md
The scratch merge (cb7c252) stays local and was never pushed.
