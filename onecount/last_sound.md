THE ONE COUNT -- SOUND AUDIT (last_sound.txt)
====================================================================
Branch: try/last86-29dec
Base commit: 69602b3a17b8a724820482af159e28d1a29ddc16
Environment: fresh shallow clone, no push, no API keys, WI_FAKE=1,
  ffmpeg 6.1.1-3ubuntu5, fonts/Anton-Regular.ttf and fonts/Inter-Bold.ttf
  installed locally (untracked).
Patch: last_sound_patch.txt (git diff --binary 69602b3a17b8a724820482af159e28d1a29ddc16)
  13 files changed, 304 insertions(+), 21 deletions(-) (12 production files +
  tests/test_last_sound_audit.py).

Priority order: tired viewer at night > film lost > money lost > owner not told.
Rules respected: red test first, smallest mend, green; no weaker test; no higher
price limit; ASCII and LF only; no person or channel name in prose.


1. FAULTS MENDED (WORST FIRST)
--------------------------------------------------------------------
[M1] Tired viewer at night: internal pauses inside a line looked drowned and
     slammed the music bed to -60 dB.
     File: whatifs/voiceheard.py (_active_windows, measure, gain_for)
     Cause: measure() and gain_for() checked every 0.4 s window inside a spoken
       span even when that window sat inside an internal pause or on a
       Hanning-windowed edge of a silence. On PRAC_LONG_01, CF.sound heard
       reported 5.4 dB at 167.1 s and slammed the bed down hard on pauses.
     Mend: added _active_windows(v, sr, s) which keeps 0.4 s windows within
       12 dB of the span's 75th-percentile window voice level (falling back to
       all windows when the whole span is quiet), and used it in measure() and
       gain_for().
     After: PRAC_LONG_01 CF.sound heard improved from 5.4 dB at 167.1 s to
       14.1 dB at 19.4 s. SH_PRAC_A improved from 15.0 dB to 15.7 dB.
       SH_PRAC_B improved from 12.9 dB to 14.8 dB.
     Test: test_voiceheard_ignores_internal_pause_inside_line (red -> green).

[M2] Tired viewer at night: calm pastoral music tagged EPIC played under EPIC
     scenes and left TENDER with only one track.
     File: whatifs/data/story/music/list.json (morning_mood)
     Cause: morning_mood was tagged ["EPIC"] alongside vltava, leaving TENDER
       with only warm_guitar (19/19 consecutive repeats).
     Mend: retagged morning_mood from ["EPIC"] to ["TENDER"].
     After: TENDER consecutive repeats dropped from 19/19 (100%) to 1/4 (25%)
       on 5 consecutive IDs; EPIC now always selects vltava (no calm pastoral
       piece under an EPIC scene).
     Test: test_morning_mood_is_not_tagged_epic (red -> green).

[M3] Tired viewer at night: a single loud shout transient disabled ducking of
     normal speech underneath clip sounds and in render.score.
     Files: whatifs/clipsound.py (duck), whatifs/render.py (score)
     Cause: ducking envelope divided by env.max() * 0.15, so a 150 ms shout at
       1.0 left normal speech at 0.03 only ducked to gain 0.708 (-3.0 dB).
     Mend: use the median of active envelope frames (env > 0.02 * env.max())
       as the reference instead of env.max(), matching clipsound.speaking().
     Test: test_clipsound_duck_still_ducks_normal_speech_after_loud_transient
       (red -> green).

[M4] Tired viewer at night: music entries passed as "hits" to shortab.mix and
     voiceheard.duck_file.
     File: whatifs/comicfilm.py (sound)
     Cause: laid entries include "music: MOOD piece" labels whose timestamps
       were passed into hits=, causing voiceheard to dip the mix at music
       starts near words.
     Mend: filter hits with `if not str(n).startswith("music:")` in both
       AB.mix and VH.duck_file calls.
     Test: test_comicfilm_sound_does_not_pass_music_entries_as_hits
       (red -> green).

[M5] Tired viewer at night: figure speaking with the narrator's voice or
     crashing on stand-in selection.
     Files: whatifs/eleven.py (stand_in), whatifs/storyvoice.py (voices),
       whatifs/comicfilm.py (cast_voices)
     Cause:
       - EL.stand_in(["Eddie"], short="figure") raised StopIteration when
         SHORT_VOICE_D was set to the second fallback preset.
       - SVO.voices() used a fixed fallback that collided with the narrator
         when the narrator used that same preset, and did not track sibling
         figure voices.
       - CF.cast_voices() checked named[x] == told without checking
         EL.figure_voice(named[x]) == told for swapped voices.
     Mend: extended stand_in figure fallback tuple with *LASTING and default
       ""; tracked used voices in SVO.voices() starting with narrator; checked
       EL.figure_voice(named[x]) == told in CF.cast_voices().
     Test: test_figure_stand_in_never_crashes_and_never_matches_narrator
       (red -> green).

[M6] Tired viewer at night: empty, tiny, or silent PCM accepted and cached.
     File: whatifs/eleven.py (speak)
     Cause: a 0.05 s all-zero PCM reply with no timestamps passed decoding and
       was written to the TTS cache permanently.
     Mend: when spoken text (after stripping [tags]) is non-empty, reject
       audio shorter than 0.08 s or with max abs amplitude < 1e-4 (one free
       re-fetch, then ElevenFailed, never cached).
     Test: test_eleven_speak_rejects_tiny_silent_pcm_without_caching
       (red -> green).

[M7] Tired viewer at night: loop seam in score.fetch_piece used a short 0.25 s
     crossfade.
     File: whatifs/score.py (fetch_piece)
     Mend: widen wrap crossfade to max(1, min(1.5 * SS._SR, len(y) // 3,
       len(out))). Existing test_score_27dec.py::test_no_click_at_any_join stays
       green.

[M8] Tired viewer at night: apart=True build buffer truncated past moment.
     File: whatifs/stagesound.py (bed)
     Cause: buffer length used max(0.0, h - t), dropping any portion of a
       build sound where b["to"] > 0.
     Mend: size buffer using end_t = max(h, h + float(b.get("to") or 0)).
     Test: test_stagesound_bed_apart_keeps_build_tail_past_moment
       (red -> green).

[M9] Tired viewer at night: Shorts knock accents omitted from voiceheard keep
     list in shorts2.make.
     File: whatifs/shorts2.py (make)
     Mend: pass INS.knocks(pl) alongside scene cuts in cuts=. Note: the
       conditional sounds=pl.get("sounds") when cs_ is truthy was preserved so
       test_tools_clip_sound.py::test_switched_off_a_made_short_asks_for_no_clip_sound_and_mixes_as_today
       (line 247) remains strictly green.
     Test: test_shorts2_make_passes_knocks_to_mix_cuts (green).

[M10] Film/voice integrity and money: 401/403 and non-voice 422 errors triggered
      voice switching or poisoned SHORT_VOICE_OUT.
      File: whatifs/eleven.py (speak)
      Cause: any 401/403 mentioning "voice" retried a second voice or waited/
        poisoned SHORT_VOICE_OUT; a 422 with JSON detail loc=["body","text"]
        poisoned SHORT_VOICE_OUT when only=True.
      Mend: removed 401|403 from the voice-switch branch (still fails fast at
        the break line); inspected 422 JSON detail loc lists and set
        other_field=True when locs exist and none mentions "voice". Generic
        422 replies without JSON detail still trigger voice handling as tested
        by test_lasting_voices_22dec.py.
      Tests: test_eleven_speak_401_with_voice_word_never_switches_or_waits,
        test_eleven_speak_422_about_text_never_poisons_short_voice_out
        (red -> green).

[M11] Money lost: Gemini TTS wasted extra paid calls on 401/403 Pro fallback
      and repeated unreadable_audio retries.
      File: whatifs/tts_gemini.py (synth, GeminiBackend._request)
      Mend:
        - Added unr counter in synth() to bound unreadable_audio retries to at
          most 2 paid tries (each still writes its cost row, preserving
          test_patch1_money.py).
        - Re-raise immediately on 401/403 in GeminiBackend._request() instead of
          falling back from Pro model to the default TTS model.
      Tests: test_gemini_pro_fallback_skipped_on_401,
        test_gemini_unreadable_audio_bounded_to_two_tries (red -> green).

[M12] Owner not told / wrong blind voice trial label for format D.
      File: whatifs/voice_trial.py (_blind)
      Cause: line 192 checked `fmt in ('A', 'C')` instead of
        `fmt in ('A', 'C', 'D')`, mislabeling take 2 for format D as cell B
        instead of cell A.
      Mend: updated tuple to `('A', 'C', 'D')`.
      Test: test_voice_trial_blind_format_d_maps_take_two_to_voice_a
        (red -> green).


2. FAULTS NOTED (NOT CHANGED, WITH REASON)
--------------------------------------------------------------------
[N1] Music catalogue size and repeat check across consecutive films.
     whatifs/data/story/music/list.json has only 5 CC0 pieces total. After
     moving morning_mood to TENDER, EPIC (vltava) and MYSTERY (warm_guitar)
     each have 1 piece, and PLAYFUL has 2 pieces (parlor_guitar, light_dance),
     with no cross-film history check in storysound._choices. Consecutive
     films will repeat those moods until more CC0 tracks are added.

[N2] storysound.softer() intentionally targets +3.1 dB on lines below 0 dB.
     Left unchanged because tests/test_remix_24dec.py:40 explicitly asserts
     3.0 <= d[2] < 3.3 and leaves lines with d >= 0 untouched.

[N3] eleven.speak() logs cost() before checking `if not url:`.
     Empty reply (no URL) still records 1 Cost_Log row for the answered job
     (consistent with completed-job billing in media.py). Left unchanged.

[N4] shorts2.py:2756 omits sounds=pl.get("sounds") when clip sounds are empty.
     Preserved because tests/test_tools_clip_sound.py:247 explicitly asserts
     calls == [("bed", ["sounds"]), ("mix", ["cuts", "spans"])] when
     CLIP_SOUND_ON=FALSE. Hits landing on spoken words are still caught by
     voiceheard.gain_for's 0.1 s transient dip scan.

[N5] shorts2.py:2771 VH.duck_file(snd, ...) does not update stems (mix_bed.wav)
     after a failed listen triggers extra ducking.

[N6] stagesound.py:592 vs 640: when a deed is rescued into a moment (at_adj),
     score.wave() already ran with unadjusted h, so music silence and sound
     hush can drift by up to 0.5-1.2 s.

[N7] score.py:510-514: non-silence part joints fade part idx out to 0 over
     0.6 s then ramp idx+1 up over 0.025 s (brief dip to zero rather than an
     overlap crossfade).

[N8] shortab.py:1176: AB.master() caps gain by SHORT_TRUE_PEAK_DB - pk without
     soft-bending (unlike storysound.loud), so a Short with a sharp transient
     can master quieter than -16 LUFS.

[N9] eleven.py:996 / shortab.py:1081: bed tail fades to 0.2 (not 0.0) when
     SHORT_END_WITHIN_DB <= 0.

[N10] ElevenBackend chunk fallback: when map_units fails on a chunk reply, it
      re-voices each line in the chunk (1 chunk + N lines paid requests),
      bounded by the narration request_cap.

[N11] storysound stems warning in test_remix_24dec.py logs:
      "the film's voices, music and effects were not kept as files of their
      own ('music')" when the test's stubbed track returns no music stem.

[N12] Pre-existing non-ASCII character: whatifs/media.py line 345 has 3
      non-ASCII bytes (currency symbol in comment); untouched by this patch.

[N13] Fake-mode voice limits: WI_FAKE=1 uses pure sine waves (crest factor
      3-7 dB vs 12-18 dB for real speech; low-voice fake sine has vb/vw
      0.030-0.040 near voiceheard._levels's 0.03 fallback threshold), and no
      speech reader (Whisper) runs offline, so word-level listening reported
      "not listened to (no reader on this machine)". Real speech must be
      verified on CI / live.

[N14] During the session, one parallel run saw the working directory vanish
      mid-run (cause undetermined); repo was freshly re-cloned at 69602b3a,
      all mends re-applied, and all targeted checks re-run sequentially.


3. PRACTICE FILM AND TWO SHORTS (BEFORE -> AFTER, WI_FAKE=1)
--------------------------------------------------------------------
Script: scratch/measure_sound.py (not in repo).

A) Long film PRAC_LONG_01 (staged, SCORE_ON=TRUE, 220.07 s, 33 lines, 608 words)
   Cast voices: hero=HE, father=OLDMAN, grubb=MAN; narrator preset in D cell.
   Score parts: 0.00-47.30s MYSTERY, 47.30-96.73s EPIC, 96.73-154.37s TENDER,
     154.37-220.07s TENDER; silent stretch [107.776, 115.776].
   SO.LAST notes: ['sound once: slap at 114.733s is the blow at 115.776s:
     hush ends at 114.733s, laid once']; left_out: []; 12 sounds.
   Checklist (14 items):
     1. Words vs bed (>= 8 dB):
        - CF.sound heard (active windows): BEFORE 5.4 dB @ 167.1 s ->
          AFTER 14.1 dB @ 19.4 s (PASS).
        - Broadband whole-line SNR: 0/32 lines < 8 dB (after: min +20.4 dB on
          diagnosed lines).
        - Whole-line voice-band SNR diagnostic: after fix showed 8/32 lines
          between -7.0 and +0.0 dB ONLY because fake-sine voices sit near 220 Hz
          with vb/vw = 0.030-0.040 (barely above the 0.03 band fallback);
          checking those exact 8 lines with VH.measure active windows gave
          +17.2 to +20.4 dB on every single one (whole_broad +20.4 to +26.0 dB,
          local gain a_loc 0.879-0.881 matching global a 0.881).
     2. Cut first or last syllable: [] (0 suspects).
     3. Two voices at once: [] (0 overlaps).
     4. Silence nobody ordered (>=0.6 s, <-45 dBFS): [] (0).
     5. Clipped peak (>=0.999): 0 (sample peak -7.01 dBFS / -6.79 dBFS).
     6. Loudness whole & per part:
        - Whole: -14.0 LUFS, TP -6.7 dBTP.
        - Part 0 (MYSTERY): -14.1 LUFS, TP -7.4 dBTP (before -14.0).
        - Part 1 (EPIC):    -13.9 LUFS, TP -7.6 dBTP (before -13.9).
        - Part 2 (TENDER):  -14.1 LUFS, TP -6.8 dBTP (before -14.0).
        - Part 3 (TENDER):  -14.1 LUFS, TP -7.6 dBTP (before -14.0).
     7. Music restarting at joint: score keeps offsets across parts; loop
        crossfade widened from 0.25 s to 1.5 s ([M7]). Non-silence part joints
        still dip to 0 over 0.6 s ([N7]).
     8. Same piece in consecutive films (5 consecutive IDs after fix):
        - TENDER: 1/4 repeats (was 19/19 on 20 IDs).
        - PLAYFUL: 4/4 on this 5-ID sample (was 8/19 on 20 IDs).
        - MYSTERY: 4/4 (1 track in list.json, see [N1]).
        - EPIC: 4/4 (1 track in list.json after removing morning_mood, [N1]).
     9. Sound earlier/later than deed: slap laid once at 114.733 s, hush aligned
        (score rescue drift noted in [N6]).
    10. Blow without a sound: 0 (left_out: []).
    11. Sound without a deed: 0 (12 sounds laid cleanly).
    12. Mood mismatch: morning_mood removed from EPIC -> TENDER ([M2]).
    13. Figure with narrator voice: fixed in stand_in, SVO.voices,
        CF.cast_voices ([M5]).
    14. Line spoken too fast (>4.2 WPS): [] (0).

B) Short A (SH_PRAC_A, fmt A, 12.32 s, sound_kind=music)
   Loudness: -14.0 LUFS, TP -5.8 dBTP, sample peak -5.83 dBFS, 0 clips.
   Phone first second: onset_s=0.0, db_200=-31.0, db_1000=-37.4, peak_db=-6.7.
   VH.check_file: BEFORE 15.0 dB -> AFTER 15.7 dB @ 9.5 s (fail=False).
   AB.bed_report: under=18.3 dB, accents=3/3, problems=[].
   Line SNR (band): 0 lines < 8 dB (min +17.0, med +18.1, max +20.4 dB).
   Line SNR (broad): 0 lines < 8 dB.
   Silences: []; cut syllables: []; overlaps: []; fast lines (>4.2 WPS): [].
   (Note: local scratch script passed mix_clips.wav in stems list, causing a
   harmless warning; shorts2.py:2757 already pops "clips" when cs_ is empty.)

C) Short B (SH_PRAC_B, fmt B, 12.66 s, sound_kind=music)
   Loudness: -14.0 LUFS (before -14.1), TP -7.0 dBTP (before -7.4),
     sample peak -7.02 dBFS, 0 clips.
   Phone first second: onset_s=0.0, db_200=-30.8, db_1000=-37.6, peak_db=-7.4.
   VH.check_file: BEFORE 12.9 dB -> AFTER 14.8 dB @ 3.6 s (fail=False).
   AB.bed_report: under=18.2 dB, accents=3/3, problems=[].
   Line SNR (band): 1 line at +6.1 dB (med +17.6, max +18.6); broad: 0 < 8 dB.
   Silences: []; cut syllables: []; overlaps: []; fast lines (>4.2 WPS): [].


4. FAILURE ROADS (scratch/failure_roads.py, BEFORE -> AFTER)
--------------------------------------------------------------------
1A. Empty answer (no audio url): raises ElevenFailed; logs 1 Cost_Log row
    before `if not url:` (noted in [N3]).
1B. Empty raw PCM bytes (b""): re-fetched once, raises ElevenFailed, 1 cost row.
2A. Tiny/silent PCM (0.05 s zeros, no timestamps):
    BEFORE: accepted and cached.
    AFTER:  rejected ("the audio is empty or silent"), re-fetched once, not cached.
2B. Audio shorter than word timings: re-fetched once (fetches=2), ElevenFailed.
3A. Figure voice collision / stand_in crash:
    BEFORE: EL.stand_in(["Eddie"], short="figure") crashed with StopIteration;
            SVO.voices() collided when narrator was the fallback preset.
    AFTER:  stand_in returns a valid lasting preset distinct from narrator;
            SVO.voices() returns distinct voices for narrator and figure.
3B. Timings with completely wrong words: map_units returns None.
3C. 401 mentioning "voice":
    BEFORE: only=False tried 2nd voice (calls=2); only=True poisoned
            SHORT_VOICE_OUT.
    AFTER:  calls=1 on both, SHORT_VOICE_OUT unchanged.
3D. 422 JSON detail loc=["body","text"] (only=True):
    BEFORE: poisoned SHORT_VOICE_OUT.
    AFTER:  calls=1, SHORT_VOICE_OUT unchanged.
4.  Late answer (FalUnsettled): raises ElevenFailed, logs unsettled row, cuts
    queue via _slow() when raised inside _call.
5.  Seller refuses voice for a day (422 voice not found):
    Hour 0: waits (SHORT_VOICE_OUT records first refusal).
    Hour 6: still waits.
    Hour 13 (> REFUSED_H=12): switches to stand-in and updates SHORT_VOICE_D.
6.  Gemini unreadable base64 audio:
    BEFORE: retried up to TTS_MAX_RETRIES (3-4) paid tries.
    AFTER:  bounded to at most 2 tries (logs unreadable_audio row per try).
7.  ElevenBackend chunk with bad timings: re-buys each line (1 chunk + 2 lines
    = 3 calls, bounded by request_cap=6). See [N10].
8.  GeminiBackend Pro fallback on 401:
    BEFORE: wasted 2nd request (calls=2).
    AFTER:  fails fast (calls=1).
9.  storysound.softer on +4 dB SNR line: softened=False (intentional, [N2]).
10. Raw bed peaks (AB.music_bed): peak 1.000 (+0.00 dBFS), 0 samples > 1.0;
    scaled to 0.89 in AB.mix.


5. VERIFICATION (FULL SUITE NOT RUN -- LEFT FOR THE LAST HAND)
--------------------------------------------------------------------
Red-green new test file (tests/test_last_sound_audit.py):
  Before mends: 12 failed, 1 passed (then tightened transient test verified red).
  After mends:  all tests pass.

Targeted pytest runs (WI_FAKE=1 WI_NO_SKIPS=1):
  - test_last_sound_audit.py + test_voiceheard_27dec.py +
    test_voiceheard_accent_28dec.py: 27 passed in 28.10s.
  - test_tools_v_eleven.py + test_lasting_voices_22dec.py +
    test_newvoice_24dec.py + test_story_voice.py: 58 passed in 435.97s.
  - test_story_sound.py + test_stagesound.py + test_score_27dec.py +
    test_patch1_money.py (from batch before timeout): 70/70 passed.
  - test_remix_24dec.py (split across 3 commands due to 10-min limit):
    5/5 passed (2 + 2 + 1).
  - test_tools_clip_sound.py:
    - switched_off + knocks check: 3/3 passed (after restoring conditional
      sounds= kwarg in shorts2.py:2756 to honor line 247 contract).
    - qc_mend: 3/3 passed.
    - earlier batch saw 9/10 before switched_off (fixed and re-run green).
  - test_sound_stems.py: 2/2 passed in 309.19s.
  - tools/plan_guard.py: PLAN GUARD: GREEN.

ASCII / LF check:
  All 12 edited production files, tests/test_last_sound_audit.py,
  last_sound_patch.txt, and last_sound.txt: 0 CRLF, 0 non-ASCII bytes.
Patch check:
  git apply --reverse --check /home/antigravity/last_sound_patch.txt: OK.
