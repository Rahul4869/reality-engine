CREDIT: USD 42 of 500 used (the coordinator's last reading, 11 Dec 08:28 UTC)

# REPORT JOB 10 - PART 1: a stranger's fault review of week-10dec-tools-v / -s / -i

Heads (re-checked with git ls-remote before writing): tools-v ee5d948, tools-s 744bd3e, tools-i 91e6706; all from 0d1c6f3.
Read: `git diff 0d1c6f3...<head>` for (a) to (h). No product code changed. Failing tests on duet/tools-check (from b570d4f).
The tests import the new modules inside each test (importlib), so on duet/tools-check itself they fail one by one with no
collection error ("8 failed in 0.69s"); they are meant to be run against the branch heads. Part 2 waits for a TOOLS HEAD line.

## Findings, most serious first

### 1. V-3 (a)+(b), sure: after one ElevenLabs request fails, every queued request is still sent and paid, then thrown away
- whatifs/eleven.py:420-421 at ee5d948 (ElevenBackend.prime): all speaker-run chunks are submitted to a ThreadPoolExecutor up
  front; the first f.result() raises, leaving the with-block runs shutdown(wait=True) without cancel_futures, so every queued
  chunk is still sent, each logging its eleven_tts cost at :371 before the audio check at :373. The narration then falls back
  whole to Google (the law), so those characters are paid for nothing, and the video waits for them.
- Test tests/test_duet_tools_v_eleven.py::test_duet_tools_v_once_a_paid_request_fails_no_more_of_that_narration_is_bought (first
  fake reply carries no audio). At ee5d948: "after the failed request 5 more were sent and 6 were paid". Control: a stub prime
  with ex.shutdown(cancel_futures=True) on the first failure passed (temporary file, deleted).

### 2. S-1 (a)+(b), sure: a clip sound billed but not kept is bought again at render
- At 744bd3e: whatifs/clipsound.py:133-135 (_buy books the cost for FalUnsettled and before the download), :147-175 (sound_of
  keeps nothing on failure), :298 (prefetch after the asset step), :310 (long_pieces asks again at render).
- Case: on a fal time-out (booked "unsettled") or a reply with no sound track (booked in full, then raises), nothing is kept;
  long_pieces misses the file and buys again: booked twice. Each try may wait CLIP_SOUND_WAIT_S (300 s); with 4 workers about
  2 x ceil(N/4) x 300 s extra on one video. Breaks the branch's own ENFORCEMENT_MATRIX.md:130 ("never fails or delays a video",
  "bought once"). Same for a clip of several parts: part 2 fails, part 1 is paid and thrown away.
- Seen, not tested (possible): a resume from stage assets that buys new sounds does not re-save the checkpoint (episode.py near 800).
- Test tests/test_duet_tools_s_clip_sound.py, parametrized [unsettled, no_sound_track]. At 744bd3e both fail: "requested 2 times
  and booked 2 times (['unsettled', 'unsettled'])" and "(['', ''])". Control: a fake reply with a sine sound track passes.

### 3. I-1 (f), likely: the books count less than a started build may spend
- whatifs/builds.py:68-69 (_priced: max_usd = min(BUILD_MAX_USD 2.00, room/USD_INR)) and :72-80 (_book writes BUILD_EST_USD 1.5,
  basis "estimate"). Each build is booked at Rs 148.50, but Claude Code may spend up to Rs 198.00 (--max-budget-usd, claude-build.yml
  line 106), and the CLI may overshoot by the turn it is in. Nothing reconciles the row with the real charge, so build_room_inr
  and the month's spend under-count by up to Rs 49.50 a build.
- Test tests/test_duet_tools_i_build_money.py::test_duet_tools_i_the_books_count_the_most_a_started_build_may_spend. At 91e6706:
  "booked Rs 148.50, but the build may spend up to Rs 198.00 (max_usd 2.00)". Control: BUILD_EST_USD=2 passes.

### 4. I-3 (d), sure: the Claude step holds two credentials
- .github/workflows/claude-build.yml:64 (job-level env GH_TOKEN: github.token), :91-93 (step env ANTHROPIC_KEY as
  anthropic_api_key), :48 (id-token: write, which also puts the OIDC request token in the environment). The job env is inherited
  by the Claude step, so the step that runs model-written code (the tests, gen_docs) holds ANTHROPIC_KEY and GH_TOKEN. The
  two-credential shape existed at 0d1c6f3 with CC_OAUTH_TOKEN; now the key is the pay-per-use money key. The branch's own
  tests/test_tools_i_no_plan.py checks only the step's env block, so it passes.
- Test test_duet_tools_i_the_claude_step_holds_one_credential_counting_the_jobs_env. At 91e6706: "the Claude step's environment
  holds ['ANTHROPIC_KEY', 'GH_TOKEN']". Control: with the job-level GH_TOKEN removed it passes.

### 5. V-1 (h), likely: a Short's sound line under-counts what that Short pays
- whatifs/eleven.py:452-460 (sound_inr: min(usd, ELEVEN_SOUND_USD_MONTH / SHORTS_PER_MONTH)), whatifs/costguard.py:89-94
  (_sound_line). The first Short buys the whole bed, rise and hit (empty library) and pays far more than its line;
  governor.split then fits too many Shorts in the month.
- Test test_duet_tools_v_a_shorts_sound_line_covers_what_that_short_pays_for_its_sound. At ee5d948: "Short's sound line is Rs
  18.56; the Short paid Rs 60.10". Control: ELEVEN_SOUND_USD_MONTH=100 passes.

### 6. V-2 (h), sure, small: the sound line names a Cost_Log item nothing writes
- whatifs/costguard.py:94 item "eleven_sound"; eleven._buy writes eleven_sound_music and eleven_sound_sfx, so costguard.reconcile
  and the sweep's money_of cannot match paid against the line.
- Test test_duet_tools_v_the_sound_line_names_the_cost_log_item_that_pays_it. At ee5d948: "line says 'eleven_sound'; Cost_Log
  says ['eleven_sound_music', 'eleven_sound_sfx']".

### 7. I-2 (e), likely, small: a Settings note names a Claude plan
- whatifs/core.py:1130, note of CLAUDE_CREDIT_USD_MONTH: "monthly Claude API credit from the owner's Max plan (100 or 200)". The
  branch's own no-plan regex does not catch "Max plan".
- Test test_duet_tools_i_no_settings_note_names_a_claude_plan: fails at 91e6706 naming that note.

### Possible or lower (no test written)
- tools-v (c): VOICE_ENGINE_PICK defaults to "eleven" and ELEVEN_SOUND_ON to TRUE: off is not the default, so a merge changes
  live behaviour unless the cells are written. With the pick at google, preflight still gains a "voice pick" row and the budget
  card says "new voice" when only the sound is on.
- tools-s (c): CLIP_SOUND_ON defaults to TRUE; even off, the dashboard snapshot gains a clip_sound key.
- tools-v (b): a compilation's commentary is voiced by Google (specials._voice_line -> TG.synth) over clips voiced by ElevenLabs:
  two engines in one video, by design (costguard google=True), against the one-voice law.
- tools-v (a): door() / month_usd flush and re-read the whole Cost_Log on every request (quota and delay on a long narration);
  speak() keys its cache with the voice first asked for, even after a refusal; a Sound_Library row is written only after the
  Drive upload, so a failed upload re-buys; the rise bucket is keyed by exact length (one variant per 0.5 s); map_units accepts
  word lists of equal length without checking the words.
- tools-s (h): _clip_sound_line takes the ceiling of the total seconds, each request the ceiling of its own clip (a 5.04 s clip
  pays 6 s, the line counts 5): the estimate errs low.
- tools-i (f): org/execute._dispatch retries a build as kind "repair", which can reach MONTH_RESERVE_INR; a held repair waits
  for the 1st while API repair is off (a broken run can stay broken up to a month); every distinct traceback makes its own
  build_wait card (noise); claude-build.yml:106 defaults --model to 'sonnet', a model alias typed in a workflow (Plan Guard does
  not scan workflows).
- Across: tools-v eleven.short_bed calls AB._layers without tools-s's keep argument, and both edit shortab.music_bed and the
  costguard Short lines: expect a merge conflict, or a texture under the clip sounds when both are on. The rehearsal never walks
  the ElevenLabs path (FAL_KEY absent in checks.yml).

## FOR THE DESK
1. The switches of tools-v and tools-s ship ON by default (VOICE_ENGINE_PICK eleven, ELEVEN_SOUND_ON TRUE, CLIP_SOUND_ON TRUE):
   decide whether the merge should change live behaviour, or the defaults go to off with a one-time move in manage.py.
2. The claude-build.yml Claude step: drop the job-level GH_TOKEN from its environment (finding 4).
3. The tools-v budget card may raise the ceiling to ELEVEN_BUDGET_OFFER_INR Rs 6,350, while CLAUDE.md says Rs 5,000 a month total
   (BUDGET_FLOOR_INR is already 5350 at the base).

## Test runs (WI_FAKE=1 WI_NO_SKIPS=1, one pytest process, each head in its own temporary worktree, since removed)

| Branch | Command | Exit | Last lines |
|---|---|---|---|
| tools-v ee5d948 | pytest tests/test_tools_v_eleven.py -q | 1 | FAILED ...test_v6_a_made_short_with_the_tools_live_passes_every_check_of_its_file[A] (short_type 3.9%); 1 failed, 18 passed in 160.71s |
| tools-v | pytest tests/test_v12_owner.py -q | 0 | 179 passed in 536.62s (pin moved 71 -> 72, marked BY DESIGN) |
| tools-v | python tools/plan_guard.py | 1 | RED tests/test_k12_voice.py:147: K11: model name typed in code (red at 0d1c6f3 too) |
| tools-v | node --test mission_control/test_worker.mjs | 0 | tests 17, pass 17, fail 0 |
| tools-v | pytest tests/test_duet_tools_v_eleven.py (against ee5d948) | 1 | 3 failed |
| tools-s 744bd3e | pytest tests/test_tools_clip_sound.py tests/test_dash_panel.py -q | 1 | FAILED ...test_a_made_short_of_format_a_with_its_clips_own_sounds_passes_every_check_of_its_file (short_type 3.9%); 1 failed, 32 passed, 1 skipped in 242.70s |
| tools-s | python tools/plan_guard.py | 1 | same test_k12_voice.py:147 line |
| tools-s | node --test mission_control/test_worker.mjs | 0 | 17 of 17 pass |
| tools-s | pytest tests/test_duet_tools_s_clip_sound.py (against 744bd3e) | 1 | 2 failed |
| tools-i 91e6706 | pytest tests/test_tools_i_no_plan.py tests/test_af_L7a.py tests/test_af_L7b.py tests/test_patch1_owner.py tests/test_v10_future.py tests/test_v12_v4c_17.py tests/test_v94a.py tests/test_v12_drift.py tests/test_v12_exec.py tests/test_v12_owner.py -q | 0 | 427 passed in 788.55s |
| tools-i | python tools/plan_guard.py | 1 | same line |
| tools-i | node --test mission_control/test_worker.mjs | 0 | 17 of 17 pass |
| tools-i | pytest tests/test_duet_tools_i_build_money.py (against 91e6706) | 1 | 3 failed |
| duet/tools-check | python tools/plan_guard.py | 0 | PLAN GUARD: GREEN (b570d4f deletes tests/test_k12_voice.py) |

The short_type 3.9% red on tools-v and tools-s is the same red job 9 finds on b570d4f: the format-A top line measures 25 px of
640 with this machine's fallback font for Anton (Inter), 26 px (4.1%) with DejaVu. It is not caused by these branches (it shows
with FAL_KEY removed and Google's voice too). The skip is test_dash_panel.py:348 (no headless Chrome on this machine).

## Not run, and why
- The six full shards and the rehearsal on each head: the machine is shared with job 9's pass; they run after it.
- The real ElevenLabs, fal, mmaudio and Anthropic paths: keys and paid calls are forbidden; only WI_FAKE and monkeypatched fal
  replies were exercised.

## Wrong elsewhere (listed, not mended)
- plan_guard is red at 0d1c6f3 and at all three heads (tests/test_k12_voice.py:147); green at b570d4f.
- caretaker EXPIRY_SEED (before these branches) still asks the owner to renew tokens (GH_MERGE_TOKEN, GH_DISPATCH_TOKEN, WA_TOKEN,
  META_PAGE_KEY) and a subscription ("Google AI Pro (Jio) ... renew AI Pro"): class (e).
- voice.narrate's engine_note uses an unscrubbed str(e)[:160]; it now carries fal or ElevenLabs error text.
- The node test leaves mission_control/_interop_payload.json modified (restored with git checkout).

## Commits (duet/tools-check)
- e7452b9 failing tests for week-10dec-tools-v (ee5d948): tests/test_duet_tools_v_eleven.py
- 6461c41 failing test for week-10dec-tools-s (744bd3e): tests/test_duet_tools_s_clip_sound.py
- 6695925 failing tests for week-10dec-tools-i (91e6706): tests/test_duet_tools_i_build_money.py
- this report
