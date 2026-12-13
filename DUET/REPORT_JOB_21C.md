CREDIT: USD 302 of 500 used

# JOB 21 PART C - eight rows: what the code does TODAY (commit d5c3d11)

Read from the code; a cell's default is from whatifs/core.py DEFAULTS. "Live" = a value a one-time move in whatifs/manage.py writes.
Plain facts, no opinion. Where no check exists, it says so.

## (1) The voice
- Engine: ElevenLabs on fal (VOICE_ENGINE_PICK "eleven", whatifs/core.py:704); it needs FAL_KEY and TTS_ENGINE "gemini" (core.py:642;
  eleven.picked, whatifs/eleven.py:56-62). Model ELEVEN_MODEL "v4" (USD 0.08 per 1,000 characters) or "turbo" (USD 0.04) (core.py:705);
  the code reads fal's live list and uses the newest elevenlabs/tts/eleven-vN, else a pinned id (eleven.py:87-104).
- It speaks EVERY video, long and Short alike: no better voice is kept for some videos only (voice._eleven_wanted, whatifs/voice.py:513-519).
- Voices: Shorts A and C "Brian" (ELEVEN_VOICE_A), B and others "Chris" (ELEVEN_VOICE_B); long videos: the host "George|Alice"
  (ELEVEN_VOICE_DIRECTOR), every other speaker "Liam|Jessica" (ELEVEN_VOICE_SKEPTIC), by gender (core.py:706-709; eleven.py:146-164).
- Cap: ELEVEN_MONTH_USD 6 a month, shared with sound (its own cap ELEVEN_SOUND_USD_MONTH 1.5; the voice has first call) (core.py:715, 721;
  eleven.door, eleven.py:382-398). At the cap Google's Gemini voice speaks every video until the 1st; one note a month (eleven.py:64-79, 345-356).
- A narration is never mixed: if ElevenLabs fails, the whole narration is voiced by Google (voice.py:353-374); a Short's first failure
  does not fall back: it is voiced again at the next run (voice.py:332-335, 360-364).
- When the month's plan is short of money, long videos lose ElevenLabs first, then the Shorts (governor.YIELD_STEPS, whatifs/governor.py:612, 676-680).
- Google's voice: a Flash voice model found live (whatifs/models.py:49-51; tts_gemini.pick_tts, whatifs/tts_gemini.py:29-36); its Pro
  voice only on a Short and only after his tap (SHORT_VOICE_PRO_ON FALSE, core.py:1636; shorts2.py:687). Kokoro is the stand-by for
  long videos only (TTS_FALLBACK_ON TRUE, core.py:643); a Short is never voiced by Kokoro.

## (2) True motion clips (picture to video)
- Provider fal. The hero model is PICKED BY VALUE from CLIP_MODELS: the best rank at or under the USD a second the month can pay;
  overlapping error bands count as a tie, the cheaper wins (CLIP_VALUE_ON TRUE, core.py:1503-1504; clips.pick, whatifs/clips.py:124-141).
- Today: FAL_HERO_MODEL heygen/heygen-video/image-to-video, USD 0.02 a second at 768p, rank 1124 +/-14; it ties with MiniMax H3
  (1133 +/-14) and wins on price (core.py:526, 1504).
- Seconds: bought whole, never under the model's shortest or over its longest: HeyGen 5 to 15 s, so a 3-4 s scene is bought as 5 s
  (clips.secs / buy, clips.py:65-81). A Short buys at most SHORT_CLIP_S_MAX 25 clip seconds, fewer while a money gap is bridged
  (core.py:1467; governor.short_clip_s_max, governor.py:740-746).
- Shorts A, B, C: the FIRST scene is always a paid clip; more clips are spread evenly over the scenes while their seconds fit the 25 s
  (about 5 clips of 5 s); every other scene is a still moved by code (shortab.plan, whatifs/shortab.py:229-271, see 253-268).
- No rule places a clip at a Short's peak or verdict.
- S1, S2: a clip on the first picture, the rest spread, the first "unseen" view gets one (shorts2._plan_sights, shorts2.py:804-814);
  S3: one chained clip every second (shorts2.plan, shorts2.py:698-740). With SHORT_SIGHTS_ON, frame 1 is measured before its clip is
  bought (shorts2.py:992-994).
- Long video: opens on the promoted Short's kept footage, up to OPENING_SHORT_MAX_S 40 s (OPENING_SHORT_ON TRUE, core.py:1497, 1502);
  ANIM_SHOTS 4 animated scenes (cold open, about 3:00, about 6:00, the verdict; core.py:923-924); living stills up to
  MOVING_SHARE_LONG 40% of the film (MOTION_LADDER_ON TRUE, FAL_LIVING_MODEL, core.py:525, 1522-1523).

## (3) One art style, light and palette across one video
- Style lock: STYLE_LOCK (cinematic dark atmosphere, volumetric light, god rays, deep shadows, high contrast, film grain; whatifs/data.py:235,
  cell core.py:634) is added to every non-premium still, Shorts included (media.still, whatifs/media.py:197-198). ART_STYLE "toybox_noir"
  words go into every picture (core.py:919; media.py:199-203). LIGHTING_DIRECTIVE_ON TRUE adds a lighting line with a dominant and an
  accent hue to each prompt (core.py:1262; media.py:180-188).
- Seed: none per video; each picture has its own (shorts2.py:990 seed "{ep}|{i}"; episode.py:383; media.py:207).
- Reference picture: only for the animated cast scenes of a long video ("keep every character identical to the reference images",
  whatifs/anim.py:124-127; ANIM_DIRECTOR_ON TRUE). A Short has none.
- Palette check: NO code measures colour or palette consistency across a video's pictures.
- Nearest: the look bar - a model answers yes/no on "colour" and "one consistent world" (whatifs/org/look.py:15-24; LOOK_BAR_ON TRUE,
  core.py:1722). With LOOK_REFS blank (the default, core.py:1724) it is void for a Short (contract.py:1131).
- House grade (render.GRADE, whatifs/render.py:20) on long videos; on a Short only with SHORT_GRADE_ON (FALSE, core.py:1729) or as the
  look bar's free fix (shorts2.py:1026, 1033-1039). Re-used pictures in a long video get a warm, cool, contrast or dim grade on purpose
  (render._look, render.py:68-77).

## (4) How often the picture changes in a Short; what rejects a bad picture
- Live mix A 42 / B 25 / C 33, S1-S3 at 0 (manage.j3_short_formats, whatifs/manage.py:1228-1240); shipped defaults S1 40 / S2 40 /
  S3 20, A/B/C 0 (core.py:1427-1441).
- A: 7-10 scenes in 28-35 s, one sentence of 8-11 words a scene, about 3-4 s each (whatifs/formats.py:328, 364; core.py:1435-1436).
  B: 12-16 scenes in 50-64 s, about 4 s each (formats.py:332, 372; core.py:1438-1439). C: 30-42 scenes in 125-165 s, about 4 s each
  (formats.py:339, 380; core.py:1442-1443). One picture a scene, timed to the real voice; no hold limit for A/B/C (the sights rule says
  not applicable, whatifs/org/shortseat.py:77); the scene count is checked on the finished file (check short_scenes; shortab.scenes_report, shortab.py:871).
- S1/S2: a new picture about every SHORT_SIGHT_S 2.6 s, at most SHORT_HOLD_MAX_S 3.5 s on screen, at least SHORT_SIGHTS_MIN 8 pictures
  per 30 s, at most SHORT_REPEAT_MAX_PCT 8% repeats (core.py:1462-1465). S3 is one continuous shot.
- Long video only: QC_VISION_ON TRUE - Gemini Flash rates 12 frames (+ up to 6 of the opening + the first clips): does the picture
  match the line (0-10), garbled or misspelled text, a melted or distorted face or body (core.py:577, 836; whatifs/qc.py:141-175).
  A mismatch on 3+ frames (or 25%), or a defect on 2 frames or any clip, makes a paid remake of those stills and clips
  (episode.py:488-515; fixes.py:6). If the judge cannot be reached the video is held (QC_VISION_REQUIRED TRUE, core.py:598).
  Hands are not asked about by name.
- Shorts: NO per-picture check and NO remake for hands, faces or garbled text; the prompts only say "No text, no logo, no faces of
  people" (shorts2.py:826). The one remake: frame 1 once if too dark (SHORT_FIRST_LUMA_MIN 70; shorts2.py:992-994). The stranger watches
  the finished Short and allows at most SHORT_MISMATCH_MAX 1 scene that does not match its line (core.py:1451); a failing Short is not
  remade: it is made and waits for him (contract.py:1405; shorts2._file_hold, shorts2.py:1357). FACE_CHECK_ON covers specials only (core.py:903).

## (5) The sound mix
- Voice: each line levelled to -20 dB RMS, 3 dB headroom, limiter at -1 dBFS (VOICE_LEVEL_ON TRUE, core.py:764-767); a Google/Kokoro
  narration mastered to -16 LUFS, true peak -1.5 (voice._master, voice.py:541-551).
- Long video: music bed at -24 dB, ducked 9 dB under the voice (render.score, render.py:464, 539-547); final mix normalised to -14 LUFS,
  true peak -1.0, LRA 11 (render.write_mix, render.py:563-567); check: -17.5 to -11.5 LUFS, peak at or below -0.5 dBFS, else a free fix
  (qc.py:19-22). Effects: a whoosh 0.3 s before a "reveal" line, impacts and foley from the sound design - they follow the SCRIPT, not
  the cuts (episode.py:699; render.py:504-535).
- Shorts A/B/C: a bed made by code with an accent on frame 1 and on every scene change at least 6 dB above the bed (shortab.music_bed,
  shortab.py:683); for A and B, ElevenLabs music, rise and hit from a kept library (ELEVEN_SOUND_ON TRUE, core.py:720). The bed sits
  SHORT_BED_UNDER_DB 14 dB under the voice and is held there, no ducking (core.py:1457; shortab.mix, shortab.py:733-750); the check
  passes 6 to 26 dB. NO LUFS normalisation of a Short: the sum is only scaled to a peak of 0.89, about -1 dBFS (shortab.py:748-749).
- Clips' own sound: 18 dB under the voice, a further 10 dB under each word (CLIP_SOUND_ON TRUE, fal-ai/mmaudio-v2,
  CLIP_SOUND_UNDER_DB / CLIP_SOUND_DUCK_DB, core.py:1535-1539).
- Pauses: NOTHING is trimmed automatically (the cut map only proposes, cutmap.py:1); pauses are ADDED: BREATH_EVERY_S 30,
  BREATH_PAUSE_S 0.7, PUNCH_PAUSE_S 0.5 (core.py:944, 1371-1372).

## (6) The loop of a Short
- Writer rule: the last line hands back to the first picture - a word of the first sentence returns (SHORT_HOUSE, formats.py:345).
  Code check: no shared content word between the first and last lines = a problem for the writers' one fix (shortseat.shape_report,
  shortseat.py:213-214, 241). Endings: A unfinished "..." (formats.py:364); C finished with a full stop (formats.py:380); B's evening
  line says what tomorrow brings (formats.py:372).
- Picture loop: the last shot is the first clip played backwards, at most SHORT_LOOP_S 1.5 s (core.py:1466; shortab.py:271;
  shorts2.py:816); the shape check repairs a missing loop (shortseat.py:221, 333-334). On the file, last vs first frame, limit
  LOOP_MAX 0.01 (shorts2.py:9, 925-936); a miss is only a lesson for the department, NOT a hold (shorts2.make_lessons, shorts2.py:1044-1047).
- Start: the file must sound within SHORT_SOUND_BY_S 0.1 s, the first 0.2 s at least SHORT_SOUND_MIN_DB -40 dBFS, the first word within
  SHORT_VOICE_BY_S 1.0 s (core.py:1532-1534; check short_sound, contract.py:1002-1014).
- End: NO check measures silence or sound at the end; the bed runs the whole length (shortab.music_bed).

## (7) The long video
- Length: RUNTIME_MIN_SEC 490 (8:10) to RUNTIME_MAX_SEC 540 (9:00); RUNTIME_HARD_MAX_SEC 600 marked not active (core.py:490).
- Retention checks: the hook lab (HOOKS_ON TRUE, core.py:545) or the Short's own first line; no greeting opener (p_cold_open,
  contract.py:132); no lore words in the first COLD_OPEN_LORE_FREE_SEC 20 s (core.py:771); the promise on screen by PROMISE_BY_SEC 5 s
  (core.py:999); a re-hook at least every REHOOK_MAX_GAP_SEC 75 s (core.py:628; p_retention, contract.py:299); a new picture state at
  least every VISUAL_CHANGE_MAX_S 4 s (core.py:940; contract.py:338); viewer_promise, viewer_breath, viewer_numbers, viewer_plain,
  viewer_inside; the stranger must get the topic by LONG_GET_IT_BY_S 15 s (core.py:1454); viewer_floor, a blind look against the
  rejected video (contract.py:941).
- Thumbnail: premium key art from FAL_PREMIUM_MODEL flux-pro v1.1 at 1920x1080 (core.py:524; art.thumbnail, whatifs/art.py:81-90);
  code adds the grade, at most THUMB_MAX_WORDS 4 words and the brand (art.compose_thumbnail, art.py:62-75; core.py:620). Check: phone-size
  contrast over 38 and under 2 MB (qc.check_thumb, qc.py:32-35); a weak one gets 2 free redraws, then one new key art; still weak = the
  film is held (episode._main_thumb, episode.py:1056-1078; check thumbs, contract.py:442).
- His choice: a runner-up B with a different idea is made with each video (PKG_RESCUE_ON TRUE, core.py:613; episode.py:1443); one message
  "Keep A" / "Pick B", valid THUMB_APPROVAL_HOURS 6; A is already scheduled and goes out by default (THUMB_APPROVAL_ON TRUE, core.py:732-734;
  packaging.record, packaging.py:105-122).
- A/B: NO automatic split test (PKG_ROTATE_ON FALSE, core.py:735); a one-time swap to the runner-up at 72 h if views per hour are under
  0.7 of the median, after at least 3 earlier videos (core.py:613-616). YouTube's Test & Compare is started by him by hand: a reminder row
  comes (NATIVE_TEST_REMINDER_ON TRUE, core.py:1639) and code leaves the video alone for PKG_TEST_DAYS 14 (core.py:786).

## (8) What keeps two videos from being copies of each other
- Scripts: more than SCRIPT_SIMILARITY_MAX 0.35 similar to one of the last 10 = held (check originality; core.py:1135; similarity.check,
  similarity.py:36); unreadable earlier fingerprints = held too (SIMILARITY_STRICT_ON TRUE, core.py:1803).
- Openings and show plan: an opening more than VARIETY_MAX_SCORE 0.5 alike is rewritten once (VARIETY_REWRITE_ON TRUE, core.py:1277-1278);
  the show plan is compared with the last VARIETY_LOOKBACK 6 episodes (community.py:258).
- Shorts' text: held if it shares SHORT_SIMILAR_MAX 0.4 of its three-word phrases, or the same three opening words, with one of the last
  10 Shorts (core.py:1481; formats.short_kept_report, formats.py:646-686, check short_kept). Short formats rotate by their shares
  (formats.short_pick, formats.py:487-509).
- Pictures: each finished film is fingerprinted against the last 10 of its kind, limit LOOK_SIMILAR_MAX 0.6 (LOOK_GUARD_ON TRUE); with
  LOOK_HOLD_ON FALSE it is measured and reported, NEVER held (core.py:1799-1801; contract.py:222-240). The "slop" score (template
  likeness included) is recorded and holds nothing (qc.py:209-213).
- AI label: YouTube containsSyntheticMedia on every upload, long and Short (AI_LABEL_DEFAULT TRUE, core.py:512; publish.yt_body,
  publish.py:51; episode.py:1275; release.py:159, 399); if YouTube shows an explicit false it is set again (publish.py:366, 403-411).
  Meta: is_ai_generated (META_AI_LABEL_ON TRUE, core.py:1139; publish.py:765).
- "How it was made", no switch: Shorts "Made with AI tools from an original script: the pictures, the motion and the voice." on YouTube,
  Instagram and Facebook (release.py:110, 134-137); long videos "This video uses AI-assisted visuals and narration over an original
  script. Science is simplified for storytelling." (episode._description, episode.py:1567).
