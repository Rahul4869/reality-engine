# SYSTEM - what Reality Engine does now

GENERATED from the code by `python tools/gen_docs.py`. Never edit by hand: change the code, run the generator, commit both.
`tests/test_docs_current.py` fails when this file differs from what the code says, or when any current doc names a retired concept.

## 1. Facts (read from the code)
- Channel: its name is the cell `CHANNEL_NAME` (brand Reality Engine). Concept: `docs/CURRENT/CONCEPT.md`. Owner requirements: `docs/CURRENT/OWNER_REQUIREMENTS_LEDGER.md`.
- TODAY'S FILM (`whatifs/comicfilm.py`): a long painted, moving what-if film with one narrator, 8 to 11 minutes by its voices; at most 25 begun a month, 6 in 7 days (7 while the last three passed every look at once). Its Shorts are upright scenes of public long films (`whatifs/scenecut.py`): at most 3 a film, 75 a month. Its switches, as shipped (the live Sheet wins): `PAINTED_ON` TRUE, `PAINT_FLOW_ON` TRUE, `PAINT_ALIVE_ON` TRUE, `COMIC_ON` FALSE, `FREE_MOTION_ON` FALSE, `SCENE_ON` FALSE.
- The older roads (the court-room and clip long videos, the 3D story Shorts) rest while `STORY_ON` is TRUE; what the lines below say of episodes, clips and the Writers' room is theirs.
- Money: The ceiling stands in the Sheet, cell `BUDGET_CEILING_INR` (AI and services in a month). Rs 20,000 a month for everything (his items 814 and 830, 18 Dec 2026), Rs 13,500 of it the pipeline's from January 2027 and the rest his (item 1414); every screen says it part by part from `whatifs/allin.py` `month_parts`. Until his tap Set Rs 20,000/month the cap cells for AI and services (`BUDGET_CEILING_INR`) stand lower (a new Sheet is seeded with Rs 6,370); extras pause at 90% of the cap; breakout fund carries over at most Rs 1,000. One month can be overridden in `MONTH_CAP_OVERRIDES`; from 2027-01 an entry you type there may name a month higher than the pipeline's part, up to Rs 15,000 less that month's GitHub most, for that month alone.
- Quality: 104 HARD contract checks (53 at the script stage and 29 on the final video of an episode, 8 at the short gate of a standalone Short and 1 at its release gate, after the uploads). A FAIL holds the episode and asks the owner (Rewrite / Approve anyway); a held Short is simply not made; a release row a platform did not keep is a problem memo to Publishing (the Short is public by then). No upload below Breakout Score 80.
- Today's films (`STORY_ON` TRUE as shipped): long drawn what-if story films (`whatifs/comicfilm.py`, cell `COMIC_ON`), at most 25 a month, 6 a week and 7 after three in a row pass; upright scene Shorts of them (`whatifs/scenecut.py`, cell `SCENE_ON`), up to 3 a film and 75 a month. The lines below about the writers' room, the animated scenes and the long videos' cadence are the older road, which rests.
- Writers' room: mode `v2` (3 drafts, blind cross-family jury, one checklist revision, joke tournament). Room v1 is an optional fallback.
- Animated scenes: 4 per long video on `heygen/heygen-video/image-to-video`; stills on `fal-ai/flux/schnell`; look `toybox_noir`; voice: the pick `eleven` (eleven = ElevenLabs `v4` on fal while fal's key is set and the month's ElevenLabs money is under USD 10; Google's voice, engine `gemini`, is the long videos' whole stand-by; a Short waits for its own voice, `voice_el_v4|Darian`).
- Older road's cadence: at most 4 long videos a month, on Sat (US Eastern); 3 standalone Shorts a week, 12 a month at most - every topic starts as a Short and the promote rule picks the long video's topic (`whatifs/ladder.py`); spin-offs: the Case Files countdown and the monthly Deep Trial.

## 2. How it runs
- Code: the Python package `whatifs/` runs on GitHub Actions (`python -m whatifs.cli <command>`). State lives in one Google Sheet (tabs and columns are
  append-only), media in Google Drive. A Cloudflare Worker (`mission_control/worker.js`) relays WhatsApp, serves the phone dashboard and is the watchdog clock.
- Providers: fal (clips and stills), Gemini (text, images, designed voices), Claude (showrunner, writer, jury member, chores), ffmpeg + OpenCV (render).
  Model names are never typed in code: they are discovered live (`whatifs/models.py`) or held in Settings cells.
- One long painted film: tick (`whatifs/manage.py`, which asks `whatifs/setfilm.py`) -> job `special.yml` -> idea (`whatifs/comicidea.py`) -> script (`whatifs/comicwrite.py`) -> voices -> paintings (`whatifs/paintfilm.py`) -> scenes, sound -> check and covers
  -> the film judge's door (`whatifs/publicdoor.py`) -> upload at its hour. Every step is kept in Drive before the next is paid.
- One long episode (older road): tick (`whatifs/manage.py`) -> writers' room (`whatifs/room2.py`, early through `whatifs/preprod.py`) -> script-stage contract ->
  voice -> shot plan -> paid pictures and clips -> render (`whatifs/render.py`) -> final-stage contract -> held for the owner or scheduled ->
  release step (the channel comment, status LIVE) -> 48-hour breakout monitor (`whatifs/breakout.py`) -> learning (`whatifs/brain.py`). Every paid step is checkpointed.
- Money: every paid call is logged (`core.cost`), estimated before it runs and stopped by the governor (`whatifs/governor.py`).
- Organisation: each step of the long-video pipeline that belongs to a department runs under the department contract (`whatifs/org/runner.py`, section 11).
- Fake mode: `WI_FAKE=1` replaces every provider (`whatifs/fakes.py`); the rehearsal (`tools/rehearsal.py`) runs the whole pipeline at zero cost.

## 3. The v12 Organisation build (status)
- Truth hygiene: one current truth (this file, the registry of retired concepts, check `docs_current`): **built**
- Knowledge Palace core (`whatifs/org/palace.py`: guarded items, life cycle, versions, bounded playbooks, founding knowledge, check `palace_health`; section 10): **built**
- Memos and the department contract (`whatifs/org/schemas.py`, `memos.py`, `registry.py`, `runner.py`; the long-video pipeline and the daily learning job run under it; checks `dept_contract`, `takeaways_written`; section 11): **built**
- Playbooks inside the creative departments' model prompts, cited back with quotes code verifies, the show's canon written by code and paid back in every script, creative memos (`whatifs/org/cite.py`, `canon.py`; checks `palace_injected`, `palace_cited`, `canon_in_brief`): **built (B6a)**
- Execution Engine (`whatifs/org/levers.py`, `execute.py`: a ticket becomes a typed change that is written down before and after, verified by later evidence or rolled back; checks `decisions_executed`, `lever_verified`; section 12): **built**
- R&D and the Review Board (`whatifs/org/rnd.py`, `board.py`; check `research_cadence`): **built (B5)**
- The Council (`whatifs/org/council.py`; check `council_held`; switched off by `COUNCIL_ON`): **built (B6b)**
- QA repair loop, learning loop with the Librarian's merges and outcome scores, Owner Office: **not built yet**

## 4. Truth rules (enforced by `whatifs/truth.py`)
- Follow only `docs/CURRENT/` and `CLAUDE.md`. `docs/ARCHIVE/` is history: never follow it.
- Version labels and rule numbers inside code comments are history labels, not instructions.
- Retired concepts (18 rules). Naming one in a current doc, a module docstring or a prompt fails Plan Guard, the tests and check `docs_current`:
  - `brand_what_ifs`: the brand is Reality Engine; the show's name is the cell CHANNEL_NAME.
  - `old_month_cap`: the cap is Rs 6,370 a month as shipped (the tools join part B, h6: the month's standing need for a new Sheet; was Rs 5,350, his item 395); the ceiling is Rs 20,000 a month for everything, Rs 13,500 of it the pipeline's and the rest his (his items 814, 830 and 1414), and until his tap Set Rs 20,000/month the cap cells stand lower; November 2026 only: Rs 5,226.
  - `kling_v3_path`: the hero clip model is the cell FAL_HERO_MODEL, picked by value from the table CLIP_MODELS (whatifs/clips.py); that old path was never a model fal lists.
  - `kling_25_hero`: the hero clip model is picked by value from the table CLIP_MODELS (whatifs/clips.py): the best-ranked model the month's plan can pay; older Kling models exist only as fallback rungs of MODEL_LADDERS.
  - `table_read_room`: the writers' room is v2 (diverse drafts + blind cross-family jury + one checklist revision); the table read belongs to the optional room v1.
  - `life_layer_active`: the breathing warp is OFF (measured ineffective); the world particle layer replaced it.
  - `technique_library_core`: Technique_Library is the outlier-video library; the learning core uses Technique_Evidence.
  - `case_file_you`: CASE FILE: YOU is parked and may return only as an R&D proposal that wins in the Council.
  - `master_build_plans`: the plan is the v12 Organisation build (BUILD_STATE.md of the build folder).
  - `history_pointer`: the only docs to follow are in docs/CURRENT (start at docs/CURRENT/SYSTEM.md).
  - `kernel_rule_number`: the numbered kernel rules are history; current rules are the checks listed in docs/CURRENT/ENFORCEMENT_MATRIX.md.
  - `old_version_tag`: current docs describe what the code does now, without the history of versions 7 to 10.
  - `old_long_cadence`: long films come first, 3 a week and 5 after three in a row pass at the first try; lines for viewers say 'every week'.
  - `no_kling_statement`: long films are drawn by our own stage or painted, then joined by ffmpeg; only the older long videos, which rest, buy clips.
  - `daily_shorts_cadence`: the Shorts cadence is set in weeks: SHORTS_PER_WEEK (3) and SHORTS_PER_MONTH (12); a Short is a scene of a long film drawn upright.
  - `cutdown_reels`: a Short is an upright scene of a long film, drawn again for the upright picture and never cut out of the wide one, each sent through whatifs/release.py; the pull from a Short to its long video is the related-video link, set by hand.
  - `presenter_silhouette`: a character is drawn or absent: it appears only as its approved character art (whatifs/living.py); without approved art nobody is shown and no shape is ever drawn in its place.
  - `shorts_cut_from_it`: a Short is an upright scene of a long film, drawn again for the upright picture and never cut out of the wide one.
- Every Settings cell must be read by code. 4 cells are read by NO code (their notes start with 'NOT ACTIVE'); changing one changes nothing. The list may only shrink (limit 4); a new unread cell fails Plan Guard, the tests and check `docs_current`:
  - `CACHE_ALIGN_EFFORT`: each call keeps the effort its task is routed with; two efforts on one cached prefix cost one extra cache write, logged on every run.
  - `RUNTIME_HARD_MAX_SEC`: the ceiling the code enforces is RUNTIME_MAX_SEC (sampler and governor).
  - `PKG_VARIANT_C_IMAGE`: the third packaging pair never gets an image of its own.
  - `PREMISE_BENCH_MAIL_MONTH`: no code writes or reads this bookkeeping cell.
- Every Sheet tab must be used by code and every function of `whatifs/` must be called by production code. 1 tabs and 0 functions are not (built but never wired); both lists may only shrink and a new one fails the same three guards:
  - `Repairs`: no code writes or reads it: the repair robot counts its repairs from the pull requests on GitHub.
- A short video reaches a platform only through Publishing's own run (`whatifs/release.py`: one master file, three native uploads, a receipt for every row). No older door is left.

## 5. Contract checks (`whatifs/contract.py` FEATURES)
| check | stage | what it guarantees |
|---|---|---|
| retention | script | re-hook at least every REHOOK_MAX_GAP_SEC, promise shown early, every opened question answered |
| brain_playbook | script | the channel's own proven/retired evidence reached the writer |
| no_retired | script | no technique the learning core retired |
| docs_current | script | one current truth: no retired concept in current docs, docstrings or prompts |
| palace_health | script | Knowledge Palace fit to feed departments: evidenced items tied to real code, nothing retired or expired served, playbooks inside their caps |
| dept_contract | script | every department that worked on the script ran under the department contract: memos and playbook loaded, work done, memos sent, takeaway written, tickets executed, run reported |
| decisions_executed | script | nothing the organisation decided stays text: every decision has tickets, every ticket is executed with proof, refused with a reason or escalated |
| owner_memos_honoured | script | every input of his is kept word for word, answered with its reason by the hour he was told or told late with the reason, and his 'do it anyway' has its ticket |
| problem_loop_closed | final | every repair is on the record and proven by the gate's own row or refused, never claimed; nothing is repaired by itself more often than its row of the book allows |
| lever_verified | script | every change made by ticket is written down before and after, verified by later evidence or rolled back; none sits past its window |
| strategy_live | script | the CEO is alive: Strategy reviewed within STRATEGY_STALE_H hours and every decision became a ticket the engine executes (no decision stays text) |
| aspect_map | script | every aspect of a release and of the channel is a row with an owner department and a check or a written reason (the aspect map) |
| council_held | script | the Council met on schedule with everything that waited for it; every decision is the code's own result on what was judged (the Review Board's verdict, or its own blind two-family jury with a rejected canary), was made in a session on record, cites what it closes and names the tickets that carry it |
| learning_due | script | every claim has its day and is heard on it; every test has a judge; the 48 h / 7 d / 28 d memos are written |
| long_cold | script | the drawn long films' cold start never touches the film being made: its change in force applies only to films begun after it was set (first shut door, one change at a time) |
| card_fields | script | every card that contests carries its four fields and an outside judge that is no model |
| doctor_learned | script | every doctor-note type whose rule is running and that code can count was measured on this script; it never fails on a count of findings |
| research_cadence | script | R&D researched on schedule with sources proven by code, and the Review Board judged every research memo in time, blind, across two model families, with a rejected canary and the verdict computed by code |
| viewer_promise | script | the video opens on a made picture and the thumbnail's promise is on screen within PROMISE_BY_SEC seconds (the viewer's seat) |
| viewer_breath | script | the voice breathes: a real pause at least every BREATH_EVERY_S seconds (the viewer's seat) |
| viewer_numbers | script | few numbers: a budget for the numbers a viewer hears and for full-screen number graphics, none in the opening (the viewer's seat) |
| viewer_plain | script | everyday words: a budget for the expert words a layman would not know - in the narration, in the first 30 s, in one sentence (the layman test) |
| viewer_probe | script | the promise line-up: from the first 30 s alone two first-time readers pick this video's title, and give none to a planted opening (the layman test) |
| format_kept | script | the script is what its format says: a format that is not a trial does not sound like one, a trial has its Show Plan (formats as data) |
| viewer_inside | script | the voice speaks to YOU, now: at least the format's share of sentences put the viewer inside the scene, never a run of sentences from outside longer than its limit, and no beat explains before it shows (inside the format) |
| camera_path | script | one place per act, seen from where the viewer stands: every act opens on a picture of its own, every picture at eye level holds its act's place, the acts are joined to an allowance (inside the format) |
| drawn_plan | script | the explaining moments drawn by code: a scene only in the drawn arm and only on an explaining moment, every word, number, name-value pair and arrow the script's own, readable at the work size, no composition twice and none repeating the last drawn video's (drawn by code) |
| format_ending | script | the video ends as its format ends - F1 on the question to the viewer, F3 on the arrival - with no ask and no pointer to another video in its last seconds, and carries only the asks of its format (inside the format) |
| cliffhanger | script | the launch pair keeps its promise: the flagship ends on ONE question about its own story - the format's own ending, no pointer, no ask, not the stock question - only with its Part 2 written down, and Part 2 opens on that question in its first seconds (the launch salvo) |
| psyche_tags | script | every long video carries its drives: one tag of psyche.DRIVES for the premise, the title, the thumbnail text, the hook and each beat, the lead never the house constant, and no drive leads more than 2 of the last 5 long videos (the variety floor, a free or a forced premise) |
| depth_frozen | script | a launch pair video's depth brief is frozen: exactly k of the room's drafts carried it between its markers, each hashing to the one addendum (N/A without a depth pass) |
| appetite_plan | final | no long video goes out without its appetite plan: ONE row on tab Appetite_Plans written before this gate, frozen (its JSON hashes to its sha) unless a flagship waits for its Part 2 |
| topic_ladder | script | every topic starts as a Short: this long video is about the topic of a Short the promote rule took, or was made under an override on record (the ladder) |
| opening_footage | script | a long video about a promoted Short opens on that Short's own footage, laid by code under its first sentences - or was made under an override, which has none (the opening) |
| one_story | script | one story: the thumbnail a viewer taps is the picture the video opens on - the first picture of the promoted Short whose footage opens it - and the runner-up thumbnail is another look at the same scene (one story) |
| palace_injected | script | the Knowledge Palace playbook was inside the model prompt of every creative run's key call (the writer, the packager, the director), and the exact text is stored |
| palace_cited | script | every creative run cited Palace knowledge it really applied: each counted citation has a quote that code found in the final output |
| canon_in_brief | script | the writer was given the show's canon (cast and the newest aired case), called back to that case in a line of the final script, and wrote this episode's case record |
| idea_evidence | script | the premise is backed by a film of others with IDEA_MIN_VIEWS views or more |
| joke_density | script | a [PUNCH] line at least every JOKE_EVERY_SEC_LONG seconds |
| send_and_awe | script | a [SEND] moment and an [AWE] peak (not in the last 20%) |
| hook_lab | script | 15-candidate Hook Lab, best opening applied |
| owners_cut | script | independent judge scores the script above the bar |
| cold_open | script | no greeting: the video opens inside the story |
| emotion_beat | script | one earned emotion beat |
| audience_asks | script | comment/predict/share asks placed by the rules |
| verdict_style | script | verdict style rotates (no same-outcome repetition) |
| originality | script | not a near-copy of an earlier script |
| end_tease | script | the video ends on the next case |
| research | script | the writers' room used the research brief |
| time_ladder | script | the case is examined on the time ladder (ticking clock) |
| exhibits | script | science claims entered as Exhibits with real sources |
| evidence_first | script | evidence first: each side moves the meter on an exhibit, the verdict follows the meter, and the deciding point stands on an exhibit with a real source |
| grimm_prototype | script | Grimm's failed Prototype demonstration (mad-scientist beat) |
| verdict_line | script | Nana's verdict opens with 'Here's what's true' |
| designed_voices | final | every character speaks in its designed voice |
| music_bed | final | music/ambience bed under the story |
| animation | final | minimum seconds of animated character scenes |
| real_motion | final | animated scenes really move (no template push-ins) |
| no_frozen_frames | final | no still picture held too long |
| slop_guard | final | anti-'AI slop' score under the hold line |
| thumbnails | final | thumbnail passes the phone check + runner-up |
| titles | final | several scored titles |
| chapters | final | YouTube chapters (at least 3) |
| self_review | final | 6-point creative self-review at or above the bar |
| promise_paid | final | the thumbnail's promise is on screen early |
| impact_map | final | Impact Map: hook in 3 s, timed punchlines, sound spacing, variety vs last 10, flash safety |
| visual_change | final | a new picture state every <= VISUAL_CHANGE_MAX_S, no overload |
| living_characters | final | a character is drawn or absent: every reaction cutaway shows the approved character, blinking, breathing and talking - and where no art is approved nobody is shown, never a shape |
| breakout_bar | final | Breakout Score >= BREAKOUT_HARD_BAR (no upload below it) |
| aliveness | final | no stretch of the video looks like a still photo |
| look_variety | final | the film's pictures are not mostly near-copies of the pictures of one of our last ten long videos (the look across uploads) |
| camera_shown | final | what the render recorded keeps the camera path: every still state of an act showed a picture of its own act, never moved backwards or rolled, and travelled one way (inside the format) |
| drawn_shown | final | what the render recorded keeps the drawn scenes honest: a scene recorded drawn was drawn, readable on the finished file, and a scene that could not be drawn or read was shown as its moving still with its reason (drawn by code) |
| opening_shown | final | the finished film opens on its Short's footage: the opening clips are the files cut from that Short's archive and the frames of the film match them (the opening) |
| moving_share | final | the share of the finished film that really moves - measured on the file where the renderer played a clip made by a model - is at least MOVING_SHARE_MIN_LONG, and the seconds of clip the video paid for are on screen and moving (the motion ladder) |
| stock_share | final | real footage (NASA, Pexels) is a short anchor: STOCK_SHARE_MAX_PCT of the film at most, never the first picture, never two in a row, changed, no clip whose title names a person, every credit in the description |
| viewer_floor | final | the judged floor: two strong first-time viewers of two model families named the first minute of this film over the video the owner rejected in every look, and kept the planted ladder - a film they cannot tell from it is held (the judged floor) |
| film_stranger | final | a stranger who sees ONLY the first LONG_STRANGER_S seconds of the finished long video, with its sound (one call), says what it is about, understood it by LONG_GET_IT_BY_S, heard a clear voice and would keep watching at least LONG_WATCH_MIN of 10 - a miss or a call that could not look keeps the film from his silence (private, his review card); never a hold of the upload, never a repair |
| look_bar | final | the look bar for a long video: a strong judge, blind, found at least LOOK_BAR_PCT of the look points in its pictures, in a call where the owner's reference sheets passed and the film's own flattened picture did not; its free fix is one more render with more light, a livelier place and more changes of framing; a long video still below the bar after it is kept and waits for his tap on its own card, never more than LOOK_HOLDS_MAX_RUN in a row |
| makers_line | final | the maker's line: a film that carries his line ends on it word for word after its lead-in, over the film's last picture, with the line on his record and in the description that is sent; a film without one speaks and writes none (the maker's line) |
| takeaways_written | final | every department run of this episode finished its six steps and wrote a valid takeaway |
| short_open | short | a Short opens on the moving promise picture, its hook has at most SHORT_HOOK_WORDS_MAX words and ends inside SHORT_HOOK_BY_S seconds of the real voice, the promise text is on screen in the first second (the viewer's seat for a Short) |
| short_plain | short | a Short a layman follows on one listen: one number at most, no expert word (the viewer's seat for a Short) |
| short_shape | short | a Short has its format's length, hands its last line back to the first, asks for nothing, is an animated clip in every second and loops into its first frame, captions above the buttons (the viewer's seat for a Short) |
| short_sights | short | a Short shows a new sight every few seconds, each planned from the sentence it is under: at least SHORT_SIGHTS_MIN different pictures per 30 s, none longer than SHORT_HOLD_MAX_S, at most SHORT_REPEAT_MAX_PCT replayed (the loop included), no two neighbours of the same subject and framing, the viewer's body only where a line is about it (PR14) |
| short_kept | short | a Short is what its Short format says and is not like the last ten Shorts (Short formats as data) |
| short_story | short | a Short of a scenes format (A, B, C) follows from its title's question as its format asks: its format's count of scenes, the subject the title asks about in every scene's picture, its labels climbing, A's and C's verdict in two words, A's last line unfinished, B's evening and C's finished last line (JOB 3, PART B C; another format: not part of it) |
| short_contract | short | every department that worked on a Short (the Shorts Studio, Sound, Audience) ran under the department contract before the short gate |
| short_psyche | short | every Short carries its drives: one tag of psyche.DRIVES for the premise, the title, the hook and each line, the lead never the house constant - checked before anything is made |
| compilation_new | compilation | 35%+ of the month's compilation is new spoken commentary (COMPILATION_NEW_MIN), measured on its finished file |
| compilation_shape | compilation | the month's compilation runs at least COMPILATION_MIN_S seconds, holds at least COMPILATION_CASES_MIN cases, shows none twice and frames each by a comment before and after |
| compilation_words | compilation | the month's compilation was judged before its voice was bought: its new words repeat no earlier compilation, no claim is judged wrong, and every look of two strong models put them above the cases' own words and above a fixed frame |
| short_moving | short_file | a Short moves in every second: every half second of its finished file changes (the motion ladder) |
| short_first | short_file | frame 1 of a Short reads on a phone in daylight: at least SHORT_FIRST_LUMA_MIN bright and SHORT_FIRST_CONTRAST_MIN spread of grey in the band that never carries words, measured on the finished file (PR14) |
| short_sound | short_file | a Short sounds from its first frame: its place's own sound inside SHORT_SOUND_BY_S seconds at full level, the guide's first word inside SHORT_VOICE_BY_S seconds - measured on the finished file |
| short_variety | short_file | the Short's pictures are not mostly near-copies of the pictures of one of our last ten Shorts |
| short_look | short_file | the look bar for a Short: a strong judge, blind, found at least LOOK_BAR_PCT of the look points in its pictures, in a call where the owner's reference sheets passed and the Short's own flattened picture did not; a Short below the bar twice - the second time after its free re-grade - is kept and waits for his tap, never more than LOOK_HOLDS_MAX_RUN Shorts in a row; a call that cannot be calibrated holds nothing |
| short_type | short_file | the top line and the captions of a Short of a scenes format (A, B, C) read at a glance on a phone: each at least SHORT_TYPE_MIN_PCT of the frame height, measured on the made file; the caption lines past 0.82 of the width or 0.80 of the height counted, never held (JOB 3; THIRD PR T8 WS1; another format: not part of it) |
| short_open_move | short_file | the first three seconds of a Short of a scenes format (A, B, C) move: every half second changes and the frame at 3 s has travelled from frame 1, measured on the made file; the whole Short's still share reported, never held yet (JOB 3; THIRD PR T8 WS4) |
| short_scenes | short_file | a Short of a scenes format (A, B, C) shows its planned scenes: the scenes counted on the made file are the plan's, inside the format's range (JOB 3) |
| short_stranger | short_file | a stranger who sees ONLY the finished Short, with its sound (one call), says in one sentence its premise's subject and event, understood it by SHORT_GET_IT_BY_S, found at most SHORT_MISMATCH_MAX scenes whose picture does not show what the voice says, heard a clear voice and would watch again at least SHORT_WATCH_MIN of 10 - code decides (his item 623) |
| short_bed | short_file | a Short of a scenes format (A, B, C) sounds a music bed 6 to 26 dB under the voice and an accent on every scene change, measured on the made file (JOB 3) |
| release_sheet | release | every setting of a Short's release sheet that code sets was kept by YouTube, Instagram and Facebook as each platform itself answers (or was repaired once), and each got the one master file (the release sheet) |

## 6. Settings that matter (defaults from `core.DEFAULTS`; the live Sheet wins)
**Money**

| setting | default | meaning |
|---|---|---|
| BUDGET_CEILING_INR | 6370 | hard monthly spending cap: pictures, clips, Claude writing incl. thinking, Gemini incl. TTS, the new voice and sound, retries and repairs - the same seed as BUDGET_FLOOR_INR (a NEW Sheet only; a live Sheet changes only by your tap). It stays the hard cap: the plan is costed with the 1.10 margin, the reserve (MONTH_RESERVE_INR), the organisation's caps and the chat's cap sit inside it; what yields first when it is too small is governor.YIELD_STEPS (the new tools, never a video, a Short or a hero second); a single month can be overridden in MONTH_CAP_OVERRIDES |
| BUDGET_FLOOR_INR | 6370 | monthly budget floor; paired with the ceiling for a hard cap (the cap cells: AI and services). This default only seeds a NEW Sheet; a live Sheet changes only by your tap on the budget card (governor.budget_figure, never above BUDGET_ALL_IN_INR less GITHUB_MONTH_MOST_INR) |
| MONTH_CAP_OVERRIDES | (blank) | one-month caps 'YYYY-MM=INR,...' set by the owner (the v11 upgrade writes 2026-11=5226: Rs 1,226 already spent + Rs 4,000 approved on 9 Nov for the rest of November; December is back to the BUDGET_CEILING_INR cap (Rs 6,370 as shipped, the tools join part B h6, was Rs 5,350, his item 395); his tap Set Rs 20,000/month writes 2026-12=15203 and takes January's entry out) |
| BUDGET_GUARD_PCT | 90 | at this % of the cap, extras pause (spin-offs, tool tests, follow-up Shorts); long episodes and the Shorts of the cadence keep their money; one alert per month |
| BREAKOUT_FUND_CAP_INR | 1000 | the most that carries over |
| BUDGET_MODE | standard | standard / runway (owner's tap: email link 'MODE RUNWAY' / dashboard) / growth (set by itself when revenue exists, GROWTH_AUTO_ON) |
| STANDARD_MAX_LONG_PER_MONTH | 4 | Old road, retired 26 December 2026 (it counts the older long videos; the drawn story films have COMIC_FILMS_MONTH and the money's own doors): Standard makes at most this many long videos a month (owner, 10 Nov 2026: 4 - each one built to break out; the Shorts and the spin-offs carry the volume) |

**Schedule and formats**

| setting | default | meaning |
|---|---|---|
| PUBLISH_DAYS | Sat | Old road, retired 26 December 2026 (long films are the drawn story films: COMIC_WEEK_FIRST begun a week, COMIC_WEEK_THEN while they pass): US Eastern day(s) of the long-video slots. Owner plan (10 Nov 2026): ONE long video a week, 4 a month; the month's count is capped by STANDARD_MAX_LONG_PER_MONTH and the money governor |
| SHORTS_TRACK_ON | TRUE | standalone Shorts - every topic starts as a Short (v12 V2c-b: SHORTS_PER_WEEK and SHORTS_PER_MONTH set how many) |
| SHORTS_PER_WEEK | 3 | v12 V2c-b (a lever of the Shorts Studio, D14): standalone Shorts in any 7 days (3 = inside the band of 2 to 4 a week in which a Short does best per post). They are spaced 24 x floor(7 / this) hours apart; a follow-up of a winner comes on top |
| SHORTS_PER_MONTH | 12 | v12 V2c-b (a lever of the Shorts Studio, D14): standalone Shorts in a calendar month at most (a follow-up of a winner comes on top); the desk's number of that day; this default only seeds a new Sheet. THE TOOLS JOIN PART B (h6): 12 again (MR-U1e had seeded 8 while the seed cap was 5350): at the seed cap, the standing need (BUDGET_FLOOR_INR), 4 long videos and 12 Shorts pay the hero clip with every new tool on. Strategy raises it when month_fit says the money pays more |
| LADDER_ON | TRUE | v12 V2c-b (the ladder, D10): TRUE = every topic starts as a Short; a long video is made only about a topic the promote rule took from the Shorts of the last LADDER_WINDOW_DAYS days, or with your recorded override (check topic_ladder) [FALSE = long videos take their topics from the premise bench as before; Shorts are still measured] |
| LADDER_WINDOW_DAYS | 30 | v12 V2c-b (a lever of Growth and Learning, D10): a Short can be promoted to a long video for this many days after it went public; then its topic is passed over and its kept footage is deleted |
| SHORT_MASTER_KEEP_DAYS | 0 | v12 B10 (issue 114): 0 = keep everything (as shipped). Set a number of days, for example 90: a Short's master and cover then leave your Drive that many days after the Short went public on every platform and was read back - only files this pipeline made, by their recorded id. They do not go to Drive's bin: this cannot be undone. |
| SHORTS_BREAKOUT_X | 3 | v12 V2c-b: a Short whose public views at the 24-hour or the 48-hour mark reach this many times the median of the channel's earlier Shorts at the same mark is a WINNER: one follow-up Short is ordered with a clock (FOLLOWUP_WITHIN_H) |
| FOLLOWUP_WITHIN_H | 48 | v12 V2c-b (a lever of the Shorts Studio, D14): a winner's follow-up Short must be made within this many hours of the order (never more than 24, ladder.FOLLOWUP_MOST_H; at twice this figure the order is given up); later the Shorts Studio gets a problem memo that climbs to the owner |
| CASEFILES_ON | FALSE | one Case Files countdown a month once enough episodes are archived. v12 V4: PAUSED, not built - it publishes a long video no gate has judged (a lever of D1 whose switching on waits for a tap, the desk's ruling) |
| DEEP_TRIAL_ON | FALSE | one long slot a month becomes a ~20-minute Deep Trial (three acts + a Jury Room segment). v12 V4: PAUSED, not built - it comes back only rebuilt (a lever of D1 whose switching on waits for a tap, the desk's ruling) |
| PREPROD_ON | TRUE | the writers' room for the next slot runs early (when nobody waits) through Message Batches at half price; production takes the result as written [FALSE = the room runs inside production] |
| PAUSED | FALSE | TRUE = a pause holds every film that is not public yet. No new film is started and no Short is sent. A long film with a date on YouTube loses it (at once from the dashboard's Pause; else at the next run, within 30 minutes, about 55 if GitHub is late) and gets a new one after the pause. A film you uploaded or dated yourself is not touched. Reading, mail and the dashboard go on |
| SCENE_FELT_OK | FALSE | The desk's rule of 22 Dec 2026 for the older Shorts, without effect while the stories run (STORY_ON); no program sets it: TRUE once a joined ten-second scene made you feel it. While it is not TRUE no Short of any kind is started or paid for, after your Resume too; Shorts already made are still checked and published |

**Writers' room and show**

| setting | default | meaning |
|---|---|---|
| ROOM_MODE | v2 | v2 = diverse drafts + blind cross-family jury + one checklist revision (no role memos); v1 = the previous room |
| ROOM_V2_DRAFTS | 3 | drafts per episode, each with a different cold-open archetype |
| SHOW_MODE | auto | auto = the Showrunner also returns a Show Plan (no extra AI call), validated and logged in Show_Log; off = the Showrunner prompt without a Show Plan |
| CONSTITUTION | (blank) | the Creative Constitution (blank = the built-in one in data.CONSTITUTION). Type your own text here to replace it; every department reads it |
| BRAIN_ON | TRUE | the learning core: features per video, Technique_Evidence from YouTube's engaged views, Thompson sampling with a holdout, forecasts scored against the median |
| BRAIN_HOLDOUT | 0.2 | share of Shorts that keep the default hook (the control the sampler must beat) |

**Pictures, motion, voice**

| setting | default | meaning |
|---|---|---|
| ART_STYLE | toybox_noir | the look of animated scenes, masters and the intro: toybox_noir (owner-approved 9 Nov 2026), photoreal (matches the first locked portraits) or illustrated. STYLE words only; faces and costumes always come from Characters.visual |
| FAL_HERO_MODEL | heygen/heygen-video/image-to-video | the hero clip model: every second of a Short and the animated scenes of a long video (v12 V2d: picked by value from the table CLIP_MODELS - the best-ranked model the month's plan can pay, bought by the second; whatifs/clips.py makes the pick again every week and the Model Steward switches and tells you) |
| FAL_STILL_MODEL | fal-ai/flux/schnell | cheap stills |
| ANIM_SHOTS | 4 | animated scenes per long video (~20 s) |
| PARTICLES_ON | TRUE | world particle layer on every still (dust in court/case, embers in the lab, rain in the office, wind outdoors) - independent motion that reads as alive |
| LIVING_CHARACTERS_ON | TRUE | reaction cutaways show the LOCKED expression still with blinks, breathing and word-synced mouth movement. v12 DRAWN-b (B1, F-2): ON again - the approved art is shown whole at its own shape (living.frame_of) and only portraits the owner locked himself talk (LIVING_HIS_LOCK_ONLY); FALSE turns the cast's cutaways off |
| LIFE_LAYER_ON | FALSE | breathing warp of the near part of a still. OFF: measured on 9 Nov it reads like a camera zoom (the still detector cannot tell it apart, and neither can a viewer); the world particle layer replaces it |
| VOICE_ENGINE_PICK | eleven | tools V1: which voice speaks the videos: eleven = ElevenLabs Eleven v4 on fal (the desk's pick; his tap on the voice card changes it); google = Google's voice exactly as before [google; also what an absent FAL_KEY means] |
| TTS_ENGINE | gemini | gemini = Gemini TTS (two speakers per request, expression tags, word timings derived by code) with automatic fallback to Kokoro on failure (a long video; a Short is never voiced by Kokoro: it is not made, and the next pass makes one); kokoro = the Kokoro blended voices [kokoro] |
| LIGHT_LEADS_ON | TRUE | TRUE = on a shot of a person or a thing everything else stands at 0.85 of its brightness with its colour kept (not in a street at night), and hair shades in one smooth curve; FALSE = every frame is drawn exactly as before |
| SCORE_ON | TRUE | The music follows the story (27 Dec 2026): TRUE = a long film (over 120 s, with shot rows) gets scored music part by part in whatifs/score.py instead of one mood for the whole film; FALSE = one mood as before. A Short and a film without rows are unchanged either way |
| STAGE_EFFECTS_ON | TRUE | TRUE = drawn effects for every deed on our stage (whatifs/stage/effects.js): dust at a run, a stop, a jump, a fall; impact strokes at a hit, a slap, a stick, a push or a table bang; splashes on wet ground and for a spilled cup; sparks for tyres, metal and a trolley; speed lines only above 2.5 m/s; scraps when papers are thrown or a crowd jumps back by a desk; steam over a hot cup or kettle; far things of the outdoor sets and the airport hall under a thin depth veil in a frame where a deed draws an effect (no scene is given clouds: paper.js asks for none, so none stands in front of a roof or a building). Code brings them from the row's deeds, its rain, its things, its crowd and its named sounds: at most two kinds in a picture, never on a face, never in a row that is read, and a scene without such a deed is drawn exactly as with the switch off. FALSE = every frame drawn exactly as before |
| STAGE_OUT_FPS | 60 | Pictures a second drawn out of a stage film's paper (the paper itself stays at 25 a second: every word, cut, hit and hold stands at its second). Whole numbers 25, 30, 50 or 60 only; anything else is drawn at 60 and said in the notes. 60 = the smoothest picture; at 50 and 60 the file is coded toward 16 Mbit/s, level 4.2. A film keeps its own rate in its script (out_fps), chosen once before its first scene: on Modal's road it falls to 30, then 25, when the free month cannot carry the films still planned at the cell |
| STAGE_FRAME_S | (blank) | auto - seconds one picture took to draw on Modal's ordinary processors, measured from the closed stage orders (the seconds each machine reported for its scenes over their pictures): the last five figures, comma separated; the middle one (never under 0.05, never over 1.0) stands in place of the shipped 0.32 estimate from the second order on. Empty = no order measured yet, the shipped figure stands |

**Quality gates**

| setting | default | meaning |
|---|---|---|
| CONTRACT_ON | TRUE | every promised feature is a mandatory check; a failure HOLDS the video (never uploaded) with an owner card |
| CONTRACT_OFF | (blank) | comma-separated feature ids switched off (owner decision only; shown in the ledger as not checked) |
| BREAKOUT_HARD_BAR | 80 | HARD - no upload below this Breakout Score (held with the weakest part named; owner can approve anyway) |
| REHOOK_MAX_GAP_SEC | 75 | longest stretch of script allowed without a re-hook (a question, a turn, a reveal) |
| JOKE_EVERY_SEC_LONG | 15 | at least one [PUNCH] line per this many seconds of narration (long) |
| VISUAL_CHANGE_MAX_S | 4 | V2 - longest a picture state may hold in a long video (graphics / clips 2x) |
| PROMISE_BY_SEC | 5 | v12 V1: 5 (was 30) - the promise is the FIRST picture of the video. v11: the thumbnail/title promise must be on screen by this second of a long video |
| IDEA_MIN_VIEWS | 20000 | v11.1, 23 Dec 2026: the public views a film of another channel needs to back a premise (was: a multiple of its channel's usual) |

**Owner**

| setting | default | meaning |
|---|---|---|
| WA_ON | TRUE | WhatsApp messages and chat (only once WA_TOKEN / WA_PHONE_ID / OWNER_WA secrets exist); email always goes too |
| BUILDS_ON | TRUE | owner-ordered changes and repairs are built by Claude Code in GitHub Actions on the pipeline's own pay-per-use Claude key (secret ANTHROPIC_KEY, the key the writing uses; item 630), inside the build money door (BUILD_EST_USD, BUILD_MAX_USD, BUILDS_MONTH_INR); FALSE = nothing is built automatically |
| DASH_ON | TRUE | the pipeline writes the dashboard snapshot to Cloudflare KV after each tick (only once CF_ACCOUNT_ID / CF_KV_NAMESPACE_ID / CF_KV_TOKEN exist) |

**Knowledge Palace**

| setting | default | meaning |
|---|---|---|
| PALACE_ON | TRUE | TRUE = the Knowledge Palace is kept up (founding knowledge, expiry, size caps, mirrors of the learning core and the show records) and check palace_health runs on every episode [FALSE = the Palace is left untouched and the check does not apply] |
| PALACE_PLAYBOOK_TOKENS | 1800 | hard cap, in estimated tokens, of the knowledge block one department receives from the Palace before it acts (200-6000) |
| PALACE_PLAYBOOK_TOKENS_BY_DEPT | {"D4": 2400, "C": 3000} | optional JSON {department id: cap} that overrides PALACE_PLAYBOOK_TOKENS for single departments, e.g. {"D4": 2400} |
| PALACE_LIMITS_SHARE | 0.4 | share of every department playbook reserved for limits (the owner's words, policy rules, failure lessons); limits are always served first (0.1-0.9) |
| PALACE_CANON_TOKENS | 700 | v12 B6a: estimated tokens a playbook may spend on the show's canon (the cast, then the newest aired cases), ON TOP of the department's cap, so canon never pushes out a limit or knowledge (100-2000) |
| PALACE_REVIEW_DAYS | (blank) | optional JSON {kind: days} that overrides how long an item stays valid before it must be re-validated (defaults: REVIEW_DAYS in whatifs/org/palace.py; 0 = never) |
| PALACE_KIND_CAPS | (blank) | optional JSON {kind: most served items}; over the cap the lowest-value item of that kind is expired by code (defaults: KIND_CAPS in whatifs/org/palace.py) |

**Creative departments**

| setting | default | meaning |
|---|---|---|
| ORG_PROMPT_INJECT | TRUE | v12 B6a: TRUE = the creative runs (D4 write and draft, D5 package, D6 plan) put their Palace playbook INTO the model prompts of their creative calls, the models cite what they applied with a quote and code verifies it (checks palace_injected, palace_cited, canon_in_brief) [FALSE = the playbook is handed over with the brief only; the three checks say NA] |
| CANON_CALLBACK_ON | TRUE | v12 B6a: TRUE = the newest aired case is a continuity debt: the script must call back to it in one spoken line, cited with that exact line (check canon_in_brief) |
| CREATIVE_MEMO_MAX_PER_RUN | 1 | v12 B6a: proposals (new ideas, experiments, joke or hook banks, world-building) a creative run may send to the Council as creative memos (0-3) |
| CREATIVE_MEMO_SAME_MAX | 0.5 | v12 B6a: a proposal whose words overlap an earlier creative memo this much (0-1) is dropped as the same idea - the Council sees distinct options |
| PALACE_PROMPT_EST_INR | 15 | v12 B6a: allowance per long video for the Palace playbook inside the creative prompts and the citations: about 2,000 input tokens at the end of each creative call (not cached, so the cached brief is never re-written; about Rs 10) plus about 120 output tokens of citations a call (about Rs 4); counted in the episode estimate while ORG_PROMPT_INJECT is on. Reconcile with Cost_Log after 2-3 videos |

**Organisation**

| setting | default | meaning |
|---|---|---|
| ORG_ON | TRUE | TRUE = every wired department runs under the department contract (load its memos and Palace playbook, act, emit memos, write a takeaway, execute tickets, report) and checks dept_contract and takeaways_written run on every episode [FALSE = the plain calls without the organisation; the organisation also needs PALACE_ON] |
| ORG_SLA_HOURS | (blank) | optional JSON {memo type: [acknowledge hours, resolve hours]} that overrides a memo type's two clocks (defaults: TYPES in whatifs/org/schemas.py) |
| ORG_ESCALATE_HOURS | (blank) | optional JSON {"1": [P0, P1, P2 hours a memo may sit with the Council], "2": [P0, P1, P2 hours between reminders to the owner]} (defaults: ESCALATE_H in whatifs/org/memos.py) |
| ORG_OWNER_REMINDS_MAX | 2 | how many times the owner is reminded of the same stuck item after the first message (0-9); after that it rests on his list |
| ORG_DEVIATION_PCT | 25 | a measure that moves this many percent against the median of a department's earlier runs turns the run's takeaway into a new finding for the Palace (5-200) |
| ORG_CAPS_INR | (blank) | optional JSON {department: rupees a month} for the organisation's own paid thinking (defaults in whatifs/org/registry.py: D2 300, D3 120, C 150, L 40, takeaways 60) |
| ORG_RUN_STALE_H | 6 | a department run still marked running after this many hours is flagged as abandoned and becomes a problem memo (1-48) |

## 7. Jobs (`.github/workflows/`)
| file | name | schedule (cron, UTC) | other triggers | cli commands |
|---|---|---|---|---|
| art_in.yml | Art in | - | workflow_dispatch | - |
| bakeoff.yml | Model bake-off | - | workflow_dispatch | bakeoff |
| brief.yml | Monthly Brief | 15 6 1 * * | workflow_dispatch | brief |
| calibrate.yml | Calibrate the film judge | - | workflow_dispatch | - |
| checks.yml | Checks | - | workflow_dispatch, push, pull_request | prready, rehearsal |
| claude-build.yml | Claude build | - | workflow_dispatch | build_paid, build_ready, build_used, check_road |
| dash.yml | Dashboard action | - | repository_dispatch | dash_action |
| fix.yml | Fix held video | - | workflow_dispatch, issues | fixheld |
| floorkit.yml | Floor kit | - | workflow_dispatch | floorkit, handfilm |
| free_motion.yml | Free motion proof | - | workflow_dispatch | - |
| google_signin.yml | Google Sign-in (one time) | - | workflow_dispatch | - |
| keepalive.yml | Keep Alive | 0 3 1,15 * * | workflow_dispatch | - |
| kit3d.yml | 3D kit | - | workflow_dispatch | kit3d, kit3dpart |
| learn.yml | Learning Loop | 41 9 * * * | workflow_dispatch | learn |
| lookahead.yml | Look Ahead | 40 2 3 * * | workflow_dispatch | rehearsal |
| merge.yml | Merge change | - | issues | - |
| ownmove.yml | Own movement | - | workflow_dispatch | ownpart |
| pipeline.yml | Pipeline | 7,37 * * * * | workflow_dispatch, repository_dispatch | dash_drain, produce, tick |
| preprod.yml | Pre-production | - | workflow_dispatch | preprod |
| preview.yml | Script Preview (no longer used) | - | workflow_dispatch, issues | preview, previewdecide |
| repair.yml | Repair Bot | - | workflow_run | - |
| research.yml | Research Brief | - | workflow_dispatch | research |
| restore.yml | Restore code | - | workflow_dispatch, push | - |
| sample.yml | Sample | - | workflow_dispatch | - |
| setup.yml | Setup | - | workflow_dispatch | setup |
| sheets.yml | Cast sheets (no longer used) | - | workflow_dispatch | sheets |
| special.yml | Films | - | workflow_dispatch | freepics, remix, special |
| stage.yml | Stage | - | workflow_dispatch | stage, stagepart |
| trends.yml | Trend Scout | 23 5 * * 1 | workflow_dispatch | trends |
| upload_check.yml | Upload check | - | workflow_dispatch | upload_check |
| voices.yml | Voice Lab (no longer used) | - | workflow_dispatch | voices |
| wa_setup.yml | WhatsApp setup | - | workflow_dispatch | wa_templates |
| whatsapp.yml | WhatsApp | - | repository_dispatch | wa_inbound |

## 8. Sheet tabs (`core.TABS`; append-only)
| tab | columns | first columns | note |
|---|---|---|---|
| Settings | 3 | key, value, note |  |
| Setup_Status | 4 | step, status, detail, updated |  |
| Models | 4 | role, provider, model, chosen_at |  |
| Premises | 10 | premise_id, grid, anchor, rule, lens, premise ... |  |
| Banned | 2 | phrase, reason |  |
| Strategies | 9 | dimension, name, definition, status, plays, score_sum ... |  |
| Episodes | 38 | episode_id, slot_et, premise, ptype, presentation_format, title ... |  |
| Cost_Log | 19 | ts, episode_id, item, provider, units, inr ... |  |
| Run_Log | 5 | ts, job, episode_id, level, message |  |
| Revenue_Log | 4 | month, source, inr_received, note |  |
| Trend_Brief | 6 | week, kind, item, detail, source, mark |  |
| Lessons | 4 | ts, lesson, evidence, applies_to |  |
| Playbook | 17 | rule_id, department, rule, metric, source, evidence ... | the older research rulebook (whatifs/playbook.py); NOT a Palace playbook |
| Strategy_Log | 7 | ts, dimension, action, name, replaces, mean_at_change ... |  |
| Analytics | 28 | episode_id, yt_id, pulled, views, avg_view_pct, avg_view_sec ... |  |
| Repairs | 5 | ts, file, error, result, pr |  |
| Research_Brief | 9 | brief_id, brief_date, kind, ref, item, detail ... |  |
| Hook_Candidates | 14 | episode_id, rank, line, words, type, clarity ... |  |
| Cut_Map | 11 | episode_id, cut_id, start, end, duration, kind ... |  |
| Reaction_Map | 7 | episode_id, t, kind, word, line, style ... |  |
| Table_Read | 8 | episode_id, arm, mode, kind, from_role, to_role ... |  |
| Cast | 14 | id, role, display_name, voice, gender, pitch ... |  |
| Voice_Check | 7 | ts, voice, source, listed, synth_ok, multi_speaker_ok ... |  |
| Premise_Scores | 16 | ts, episode_id, round, premise, headline, source ... |  |
| Craft_Notebook | 5 | added, note, applies_to, priority, active |  |
| Technique_Library | 16 | ts, video_id, title, channel, views, hook_device ... | the outlier-video library (techniques seen in other channels' outliers); NOT the learning core |
| Owners_Cut | 11 | ts, episode_id, round, inside_scene, weirdness_hook, emotional_peaks ... |  |
| Script_Previews | 11 | draft_id, created, status, premise, title, hook ... |  |
| Dash_Acks | 5 | ts, id, verb, ok, note |  |
| Localizations | 5 | ts, episode_id, yt_id, langs, ok |  |
| LanguageWatch | 8 | ts, id, yt_id, arm, days, minutes ... |  |
| Slop_Scores | 10 | ts, episode_id, slop, still, motion, template_sim ... |  |
| Data_Rules | 8 | ts, key, kind, text, videos, effect ... |  |
| Expiry_Calendar | 4 | item, expires, renew, reminded |  |
| Backups | 4 | ts, name, file, counts |  |
| Pilots | 8 | ts, id, bench_id, premise, hook, yt_id ... |  |
| Outlier_Lab | 5 | ts, video_id, title, status, shape |  |
| Bakeoff | 3 | ts, models, card |  |
| Script_Fingerprints | 3 | ts, episode_id, sig |  |
| Owner_Briefs | 10 | ts, id, target, premise, brief_json, scores_json ... |  |
| Impact_Maps | 4 | ts, episode_id, signature, summary |  |
| Tool_Scout | 8 | ts, endpoint_id, name, category, unit_price, unit ... |  |
| Reach | 6 | key, date, video_id, impressions, ctr, updated |  |
| Breakout_Scores | 8 | ts, episode_id, format, score, grade, weakest ... |  |
| Obs_Pairs | 17 | id, week, ring, chan, chan_h, small ... |  |
| Small_Watch | 15 | id, ts, ring, channel, channel_id, video_id ... |  |
| Monitor48 | 8 | yt_id, video_key, kind, published, v24, v48 ... |  |
| Breakout_Queue | 7 | ts, video_key, status, plan, left, due ... |  |
| Jury_Log | 7 | ts, episode_id, stage, judge, order, ranking ... |  |
| Video_Features | 14 | ts, video_key, yt_id, format, hook, title ... |  |
| Technique_Evidence | 19 | technique_id, format, family, level, alpha, beta ... | the learning core's evidence table (whatifs/brain.py) |
| Brain_Log | 6 | ts, event, technique_id, from, to, evidence |  |
| Forecasts | 11 | ts, video_key, format, metric, lo, mid ... |  |
| Feature_Ledger | 7 | ts, episode_id, stage, feature, status, evidence ... |  |
| Model_Changes | 7 | ts, role, from, to, why, kind ... |  |
| Viewer_Questions | 6 | ts, video_id, comment_id, author, text, used |  |
| Carousels | 6 | ts, episode_id, files, caption, status, ig_id |  |
| Specials | 33 | ts, id, kind, title, format, ask ... |  |
| WA_Outbox | 8 | ts, wamid, action_id, kind, status, waiting_body ... |  |
| WA_Chat | 4 | ts, msg_id, who, text |  |
| Owner_Actions | 19 | id, created, tier, kind, episode_id, text ... |  |
| Premise_Bench | 18 | bench_id, added, status, premise, headline, family ... |  |
| Demand_Signals | 9 | ts, video_id, title, channel, views, channel_median ... |  |
| Packaging_Tests | 15 | episode_id, yt_id, variant, title, thumb_text, thumb_file ... |  |
| Comment_Queue | 11 | ts, episode_id, comment_id, author, kind, text ... |  |
| Season | 8 | ts, episode_id, case, verdict, meter_final, jury_tally ... |  |
| Experiments | 26 | episode_id, created, premise_source, packaging_variant, intensity, hook_shape ... |  |
| Character_Sheets | 8 | ts, character, expression, hash, prompt, file ... |  |
| Show_Log | 11 | ts, episode_id, format, intensity, witness_twist, verdict_winner ... |  |
| Retention_Map | 10 | ts, episode_id, beat, start, end, shot_types ... |  |
| Role_ROI | 9 | ts, episode_id, role, calls, notes, accepted ... |  |
| Characters | 21 | id, name, speaker, role, philosophy, rhythm ... |  |
| Cache_Stats | 17 | updated, episode_id, job, run_id, calls, cached_calls ... |  |
| Palace_Items | 28 | id, kind, title, body_ref, summary, departments ... | the Knowledge Palace index (whatifs/org/palace.py) |
| Palace_Versions | 10 | version, ts, actor, action, item_id, item_version ... | one row per Palace change: running version + hash of the whole Palace |
| Risks | 12 | id, risk, dept, likelihood, damage, warning ... |  |
| Core_Screens | 7 | item, hash, verdict, rule, why, by ... |  |
| Palace_Playbooks | 11 | playbook_id, ts, dept, stage, topic, palace_hash ... | each distinct department playbook the Palace built (id = hash of its text) |
| Memos | 30 | id, type, from_dept, to_depts, holder, level ... | one row per memo between departments (whatifs/org/memos.py) |
| Sessions | 21 | id, key, dept, trigger, episode_id, attempt ... | one row per department run with its six chained receipts (whatifs/org/runner.py) |
| Takeaways | 17 | id, ts, session_id, dept, trigger, episode_id ... | what every department run learned; new findings are also proposed to the Palace |
| Org_Audit | 20 | ts, kind, run_id, dept, trigger, episode_id ... | one row per department run, escalation and watchdog pass that did something |
| Tickets | 25 | id, created, updated, from_dept, dept, lever_class ... |  |
| Lever_Changes | 12 | ts, change_id, ticket_id, lever_class, dept, target ... |  |
| Watch_Pages | 3 | url, hashes, ts |  |
| Features | 9 | id, week, url, class, what, claim ... |  |
| Research_Agenda | 18 | id, ts, updated, source, ref, signature ... |  |
| Gold | 9 | id, card, flaw, good, bad, source_ref ... |  |
| Exams | 13 | id, card, judge, chain, pairs, right_both ... |  |
| Doctor | 9 | id, episode, line, edits_offered, edits_taken, refused ... |  |
| Doctor_Notes | 7 | id, ts, episode_id, type, beat, note ... |  |
| Board_Log | 12 | ts, session_id, memo_ref, label, canary, judge ... |  |
| Council_Log | 16 | ts, session_id, kind, item_ref, label, form ... |  |
| Search_Terms | 5 | ts, since, term, views, engaged |  |
| Release_Sheet | 15 | ts, id, platform, kind, native_id, state ... |  |
| Ladder | 29 | id, topic, premise, title, format, hook ... |  |
| Stories | 12 | ts, kind, id, short_id, title, well ... |  |
| Orders_Out | 9 | cid, ts, episode_id, item, provider, inr ... |  |
| Free_Motion | 12 | run, month, ts, ep, state, asked ... |  |
| Floor_Log | 13 | ts, session_id, episode_id, sha, family, role ... |  |
| Look_Log | 15 | ts, session_id, episode_id, sha, kind, role ... |  |
| Look_Fingerprints | 4 | ts, episode_id, kind, sig |  |
| Duties | 9 | date, what, where, cells, done, told ... |  |
| Owner_Verdicts | 17 | ref, kind, title, url, topic, asked ... |  |
| Scoreboard | 7 | date, subs, hours, shorts_90, src, views_28 ... |  |
| Docket | 19 | id, kind, ref, claim, metric, direction ... |  |
| Snapshots | 6 | ts, yt_id, video_key, kind, age_min, views |  |
| Lifetime | 15 | yt_id, video_key, kind, published, marks, days ... |  |
| Line_Marks | 12 | episode_id, yt_id, ts, start, end, units ... |  |
| Traffic | 7 | yt_id, kind, window, source, views, share ... |  |
| Decisions | 18 | id, ts, rule, key, old, new ... |  |
| Card_Contests | 10 | id, ts, card, episode_id, maker_win, maker_lose ... |  |
| Optimizer | 11 | id, ts, card, round, old_hash, new_hash ... |  |
| Card_Text | 5 | card, version, text, state, ts |  |
| Results_Digest | 6 | ts, text, hash, measured, videos, json |  |
| Candidates | 11 | id, ts, kind, title, how, sources ... |  |
| Owner_Input | 1 | input |  |
| Owner_Desk | 16 | n, ts, sha, verbatim, verdict, how ... |  |
| HD_Wait | 10 | vid, kind, uploaded, cap_min, ai, state ... |  |
| Text_Batches | 9 | ts, key, batch_id, episode_id, role, family ... |  |
| Upload_Hashes | 7 | ts, yt_id, kind, file_sha, script_sha, public_at ... |  |
| Appetite_Plans | 12 | ts, ep, role, yt_id, plan, sha ... |  |
| Appetite | 10 | ts, ep, yt_id, h, views, likes ... |  |
| Contests | 7 | ts, card, video_key, n, k, won ... |  |
| Cards | 11 | card, version, ts, by, expert_move, raw_material ... |  |
| Replays | 9 | ts, card, case, a, b, a_value ... |  |
| Sound_Library | 9 | ts, kind, mood, bucket, file, seconds ... |  |
| Plan_Facts | 5 | day, pair, plan, fact, done |  |
| Decided_Traces | 4 | ts, id, film, value |  |
| Wave_Watch | 10 | id, ts, q, channel_id, video_id, title ... |  |

## 9. Modules
| module | purpose |
|---|---|
| whatifs/__init__.py | Reality Engine: the automated pipeline behind one YouTube channel (its name: the cell CHANNEL_NAME). |
| whatifs/acting.py | Painted people who really ACT (2 Jan 2027). |
| whatifs/actpage.py | Painted people who move. |
| whatifs/allin.py | His one tap "Set Rs 20,000 a month" (T27 of job 26, his items 795, 826-830): one card, one tap of his on the dashboard writes six cells, and after it no month's cap is above its figure. JOB 34A A1 (the desk, 19 Dec 2026; his item 830: "his ONE tap"): there is no second tap - the Claude credit's floor and month cover are written by this one tap while the credit's lane is open, and no cover is held out of a month's cap. |
| whatifs/anim.py | Animation director: places the animated (Kling) scenes of a long video at the retention cliffs and writes their motion prompts. |
| whatifs/art.py | Thumbnails and reel covers: premium key art, cinematic grade, bold type, phone-size readability check, brand mark. |
| whatifs/aspects.py | The aspect map: every aspect of a release and of the channel as one list of data - its owner department, its measure, its checks or the reason it has none - and the Observatory's sheet on the same rows. |
| whatifs/atmosphere.py | Atmosphere pack: code-only, deterministic per-shot overlays applied under the show overlay at zero API cost. |
| whatifs/badrule.py | The same check stopped three films or three stories in a row: one alarm, and its case goes to the repair road. |
| whatifs/badsecond.py | A BAD SECOND IS COVERED, A FILM IS NOT LOST (cell COVER_OVER_ON): a long film whose check still says no after its shots were drawn again gets another view, by our own movement, over the seconds named. |
| whatifs/baitclip.py | Bait clips: one 3:4 teaser cut from a finished long film and posted once to Instagram and Facebook. |
| whatifs/bakeoff.py | One-time, hand-started clip-model bake-off: the same scenes animated by the current hero model and each candidate, capped by BAKEOFF_CAP_INR. |
| whatifs/beat.py | The beat sheet: a Short's plan is made to the numbers of the top Shorts, a miss is mended for free or put on record, never a hold. |
| whatifs/beforevoice.py | The last small mends of a painted film's paper before its voice is paid: a chapter name that tells the end, a line of fact that is false, the film its last picture names. |
| whatifs/beside.py | THE CHANGED PICTURE BESIDE ITS SOURCE: what enlarging and the painting away of letters did to a painting is measured at full size, the places that differ most are shown next to what was painted there, and a no lays the source back. |
| whatifs/besidehit.py | THE BESIDE HIT (28 Dec 2026): one known long hit beside our opening and our highest moment, one blind look a film, what it holds less goes into the film's one mend round; and our covers, titles and Shorts on one board among real ones of their kind. |
| whatifs/brain.py | Channel Brain, the learning core: video features, engaged-view outcomes, Technique_Evidence (Beta-binomial), Thompson sampling with a holdout, forecasts and the weekly 'what we learned'. |
| whatifs/breakout.py | Breakout Protocol checks and tools: promise-paid, the aliveness (still-photo) detector, the Breakout Score and the 48-hour breakout monitor. |
| whatifs/breath.py | THE BREATH (T1, 29 Dec 2026): a passage is one take and is laid as one piece, only its silence is touched, and the shots take their length from it. |
| whatifs/builds.py | Owner builds and repairs through Claude Code in GitHub Actions (claude-build workflow) and the Merge / Reject / auto-merge rules. |
| whatifs/buyer.py | v12 B10 step 12 (d): `cli setup --ask` - the settings a buyer must give, asked one by one (whatifs/org/seed/buyer.json). |
| whatifs/calls.py | WHO CALLS IN A STORY CALLS IN WORDS (2 January 2027): where the story has somebody shout to be heard, the film holds the call itself, in the caller's own voice, in the gap after the narrator's sentence, and his painted mouth moves on it. |
| whatifs/caretaker.py | Keeps the channel safe and the owner informed without noise (policy rescue and related watch duties). |
| whatifs/carousel.py | Instagram 'Case Files' carousel per long episode: six slides from the episode's own stills and show plan. |
| whatifs/cast.py | The Cast tab: recurring experts and rotating guests, no-repeat guest rotation, and the cast brief for the writer. |
| whatifs/cellmoves.py | After a Merge the first job of any kind brings his Sheet the new settings: every one-time move of a cell, and the row of every new cell. |
| whatifs/charts.py | Charts as PNG images for WhatsApp and the digests (real numbers only; no data = no chart). |
| whatifs/checkpoint.py | Saves and restores an episode's expensive state (plan, assets) in the owner's Drive so a retry never pays twice. |
| whatifs/cli.py | Entry point for every GitHub workflow: python -m whatifs.cli <command>. |
| whatifs/clickrules.py | THE CLICK AND THE FIRST SECONDS (26 Dec 2026): a long film's title, its two covers (ordered, drawn by our own stage, painted over by the picture maker and measured), its first seconds, and the cover changed by itself after posting. |
| whatifs/clips.py | The clip market (D6): the clip models as the provider's own pages state them, the rule that picks the best-ranked model the month's plan can pay, the request built from a model's row, and clips bought and priced by the second. |
| whatifs/clipsound.py | Real sound for each moving clip: a video-to-audio model on fal makes the sound of what the clip shows, laid under the voice (CLIP_SOUND_ON). |
| whatifs/cloud_motion.py | FREE MOTION, the machine's side: an open model turns a Short's pictures into clips on one rented machine that counts its own money. It stands alone. |
| whatifs/cloud_paint.py | PAINTED SEGMENTS ON MODAL'S ORDINARY PROCESSORS, the machine's side: a segment's plan and pictures go over, its film comes back; it counts its own money and stands alone beside cloud_stage.py. |
| whatifs/cloud_pictures.py | FREE MOTION, the pictures' side: open models draw a felt Short's scenes and put the same man into them, each order on one rented machine that counts its own money. It stands alone beside cloud_motion.py. |
| whatifs/cloud_smooth.py | SMOOTH CLIPS, on the machine: a small open net makes the pictures between a clip's 24 a second, so that a film of 60 shows 60 of them. |
| whatifs/cloud_stage.py | THE STAGE ON MODAL'S ORDINARY PROCESSORS, the machine's side: a scene's paper goes over, its film comes back; it counts its own money and stands alone beside cloud_motion.py. |
| whatifs/coldstart.py | Cold start: the newest Shorts all under the line at 48 hours - topics, title form and opening change by themselves; he is told once a week. |
| whatifs/comebacks.py | Faults that come back: a fault seen on several days, counted once a month for the monthly look. |
| whatifs/comiccheck.py | THE COMIC CHECK: a comic film goes public without a person looking at it, so code finds its faults first (Rs 0) and a model is asked only what is broken and where (Job 73). |
| whatifs/comicfig.py | THE COMIC FIGURE: a person put together from drawn pieces (a whole body with a blank round head, and square faces) and made alive by code. It draws no person itself. |
| whatifs/comicfilm.py | THE COMIC FILM'S ROAD (Job 74): an idea on tab Stories becomes a drawn comic story film of 8 to 11 minutes, one film at a time, over as many jobs as it needs; a finished film handed in by file goes up as it stands. |
| whatifs/comicidea.py | The comic films' ideas (JOB 75): the wish behind each long hit of the small channels, never their title, and the ideas made from it. |
| whatifs/comicshots.py | THE COMIC SHOTS: rows of shots on the voice's clock become a film without sound, drawn like a quick comic from a library of art drawn once and moved by code (Job 70). |
| whatifs/comicstage.py | THE STAGE'S SHELL: a long film drawn by our own stage (whatifs/stage, three.js in a headless browser), called like comicshots.film. |
| whatifs/comicwrite.py | The comic film's writer (JOB 71): the spine, the strangers, the words, the readers and the shot table, each step counted and paid for under one money stop. |
| whatifs/community.py | Viewers' comments: sorted, answered and mined for finds; the old show's jury comment and tally rest behind JURY_COMMENT_ON. |
| whatifs/contract.py | Feature Contract: every promised feature is a named HARD check at a stage, judged from real evidence; a FAIL holds the episode and sends the owner a decision message. |
| whatifs/core.py | Settings, storage (Google Sheet or local rehearsal store), logging, cost log and Google sign-in. |
| whatifs/costguard.py | Cost controls that never touch pictures: the per-stage estimator, the spend monitor and the overrun ladder. |
| whatifs/coverquiet.py | coverquiet.py - a crowded cover made quieter by our own code, Rs 0, by LIGHT and never by blur: everybody with a face, what he holds, the impossible thing and the word stay as they are; the light behind and round them comes down, every line stays. |
| whatifs/craft.py | The owner's creative voice in the pipeline: the Creative Constitution, the Craft_Notebook tab and the outlier-video technique library. |
| whatifs/cta.py | The three audience asks (like, subscribe, share), written as witty in-show moments and placed by rules. |
| whatifs/cutmap.py | Reviewable cut map (edit-decision proposal) measured from the rendered video; nothing is ever cut automatically. |
| whatifs/cutout.py | THE STORY ROAD, a drawing cut from the plain ground it was drawn on: any plain ground (cut), and the green, blue or magenta one of a loose piece, with thin hair and no coloured rim (matte, parts). |
| whatifs/dash.py | The phone dashboard's data snapshot and its taps (never contains secrets, scripts or unreleased premises). |
| whatifs/data.py | Seed data loaded into the Sheet at setup: topic grids, banned list, strategy pools, director lessons. |
| whatifs/daytwo.py | Day-two rescue for drawn long films: one change at a time, title or cover, a second one three days later, and the wake list for old films. |
| whatifs/decided.py | The pipeline checks itself against what was decided: one list, three answers, and the mends that need no hand. |
| whatifs/deeptrial.py | The monthly Deep Trial: one long slot a month becomes a ~20-minute episode. |
| whatifs/demand.py | Search demand for bench premises from the YouTube search API (no scraping): did one film on this idea get there. |
| whatifs/digests.py | The daily and weekly WhatsApp briefs, built only from the owner view. |
| whatifs/direction.py | ONE DIRECTION, ONE PATH, ONE VIEWER (V1): the direction every question that invents, chooses or judges a film begins with, the send-on moment, the viewer's one thing. |
| whatifs/doctor.py | v12 V4c step 4: the script doctor reads a finished long script once on the credit, offers single-line edits and keeps one only when code and a blind pair agree; it never holds a video. |
| whatifs/dollar.py | What a dollar costs him in rupees, read once a day from the European Central Bank's free file. |
| whatifs/drawn.py | Drawn by code (D6): the house kit and its closed scene language - a scene is DATA (a template, its slots, its cue words), checked, expanded, laid out and timed here alone. |
| whatifs/drift.py | Outside-provider drift: the book of live checks, text-model candidates, prices by model id, the canary and the roll-back. |
| whatifs/earlylook.py | THE EARLY LOOK (cell EARLY_LOOK_ON): before any movement of a flowing film its one viewer sees the whole story, the weak scenes are painted once more and the better painting stays. |
| whatifs/eleven.py | ElevenLabs bought through fal (no account of its own): the voice on Eleven v4 with the service's own word timings, a Short's music bed and its two moment sounds; Google's voice is the long videos' whole stand-by. |
| whatifs/enddates.py | End dates of the sellers' pages: the monthly table and at most one repair build a month, bought only for a thing in use that ends or an error that keeps stopping. It sends no card of its own (a price and an ending key have theirs: whatifs/googleprices.py, whatifs/caretaker.py). |
| whatifs/enforce.py | Hard enforcement of the researched breakout rules: writer instruction, one automatic fix, then the Feature Contract check. |
| whatifs/engage.py | Engagement engine and emotion beats: typed, in-character audience prompts and one earned emotion beat in the writer brief. |
| whatifs/episode.py | One full episode in resumable stages: plan (writing, voice, shots), assets (paid pictures and clips) and the final render with its checks and packaging. |
| whatifs/eyelaws.py | Seven laws of the eye for the painted films (29 Dec 2026): one move once, a bridge between two places, who acts is seen large, only heard words are lettered, nothing small crosses a face, the look holds, a picture on a wall stays on it. |
| whatifs/eyemend.py | THE STRANGER MENDS (cell STRANGER_MENDS_ON): the finished long film is watched once in motion and with sound before anything is public, one mend round follows, and the better of the two films is kept. |
| whatifs/face.py | The five answers of his dashboard's first screen and of the Sunday message: what went up, who stays, what comes next, the month's rupees, what it learned. |
| whatifs/facewhole.py | A FACE IS WHOLE IN THE PICTURE OR NOT IN IT: the camera over a painting moves as little as it can until no edge stands between brow and chin. |
| whatifs/factafter.py | A fact found wrong after publishing: a claim the fact check of a later film finds false, met in a public film of ours, is one card for him. |
| whatifs/facts.py | The pipeline compares its plan with the facts once a day, one row a pair on tab Plan_Facts, and on the 1st the mix of long films and Shorts by the minutes watched for a rupee. |
| whatifs/facts_watch.py | Platform Facts watcher: weekly fingerprint of the official change-log pages; a changed page is classified by the organisation (one call a week, never handed to the owner), and switched off it sends the owner one message. |
| whatifs/fakes.py | Offline stand-ins for every model call (rehearsal mode WI_FAKE=1), including a fake prompt-cache server; zero cost. |
| whatifs/falbill.py | WHAT FAL REALLY CHARGED (cell FAL_TRUE_BILL_ON): an order is booked at its ceiling before it leaves and goes down to the sum on fal's own bill for exactly that request. |
| whatifs/families.py | A maker's model families by what they are: a new name is a candidate by its price, by what its maker says it reads and by its place on the maker's page. |
| whatifs/feeling.py | The dead-film floor: does a stranger, sound off, see something done to a body that grows worse; its bars, its set and its exam, not run. |
| whatifs/filefix.py | Free checks and mends of a finished film or Short by code: edge strips, a flash at a cut, stream headers, the loop's end. |
| whatifs/filmfacts.py | THE FACTS OF A FILM (2 Jan 2027, his 2001 and 2002). |
| whatifs/filmjudge.py | The film judge: the code half and the model half of one judge of a finished Short, and the run that proves it on named top Shorts. |
| whatifs/filmlaws.py | THE TEN LAWS OF A FILM'S PAPER (26 Dec 2026): faults(paper, kind) says what a paper breaks, one plain sentence each. |
| whatifs/filmmodels.py | Every paid model a story film cannot be made without, and what the pipeline does the day its maker ends one. |
| whatifs/filmrecord.py | THE RECORD OF EACH FILM (job 119): how it was made, kept in the Drive for good, for an appeal. |
| whatifs/filmteaser.py | THE FILM'S TEASER: every upright Short cut out of a long film ends with 3 to 5 seconds that make a stranger want that whole film. |
| whatifs/finish.py | The finishing look of a painted scene: one light for the whole scene, colour, depth, glow and crisp lines, in the pass that encodes it. |
| whatifs/firstrun.py | v12 B10 step 10: the first-run verification is code (issues 18, 92, 117, 212, 214; 01 section 12). |
| whatifs/firsttry.py | The long film's first-try book: one row a finished or given-up film, the steps right at their first go, what was made again and what its second goes cost. |
| whatifs/fixes.py | Repairs for problems full QC finds, in a fixed order with limits: free fixes first, paid fixes only up to a rupee cap. |
| whatifs/flagged.py | A PASSAGE THE VOICE'S SELLER WILL NOT SAY (1 Jan 2027): its content checker refuses WORDS, never the voice; the story's own writer tells the passage anew, then it is asked in its halves, then the one refused line plainly. |
| whatifs/flowplan.py | FLOW: one painting with everybody in it becomes one unbroken scene of whole-body action, for the film and for its Short. |
| whatifs/follow7.py | A long film that runs is followed for seven days: the follow's day rows on tab Stories (kind "follow7"), the Shorts it may cut beyond limit() and the one plain card when the follow ends. |
| whatifs/format_engine.py | Presentation-format controls (Settings cell PRESENTATION_FORMAT) and the code check of the script's format. |
| whatifs/formats.py | Formats: the show's formats as data - which one an episode is, what it tells the writers, and which devices it requires, allows or leaves out (the three-tier contract). |
| whatifs/freemotion.py | FREE MOTION: a form-D Short's clips from an open model on Modal's monthly free credit; today's maker makes every shot it does not bring home. |
| whatifs/freepics.py | The door for pictures drawn free outside the pipeline: one empty archive placed in Drive, his new version of it taken as pictures made ahead. |
| whatifs/googleprices.py | Google's price page, read once a week for every Google model in use: a new price counts at once, in the plan, at the money doors and in the book. |
| whatifs/governor.py | The money governor: hard monthly cap with a pre-flight gate, per-episode estimates, the extras guard and the breakout fund. |
| whatifs/greatdeeds.py | Three deeds our own movement draws over a painting (1 January 2027): the thing the voice names changes (a number, a level, the hand of a clock), a force runs round somebody or along a way, and a great thing leaves the picture or comes into it, with the ground behind it filled. |
| whatifs/growth.py | The click-through and retention layer of the learning loop: routed lessons, title choice, cold-open and retention rules (no model calls). |
| whatifs/handback.py | The way back to uploading by program, in three steps per kind (Shorts and long films apart), at the latest HAND_DAYS_MOST days after a person began to post by hand, and back to a person when reach drops or YouTube strikes, refuses or removes a film. |
| whatifs/handfilm.py | A long film a person made and put on YouTube by hand, entered in the pipeline's own memory: it is followed, linked, learned from and goes on in a second part like every other film of ours. |
| whatifs/hdgate.py | The HD gate (Publishing, D9): an upload that would go public at once goes up private, and code makes it public when YouTube shows it processed and in HD, or at its cap - never past a policy read that failed; a long video's public time is moved in steps while YouTube does not show it in HD, and his window is one card on its day. |
| whatifs/headseen.py | headseen.py - where our own people have their faces in a painted moving picture. |
| whatifs/herostill.py | Hero-still reels, per-character cinematic grammar and the courtroom composition (code only). |
| whatifs/hitshape.py | Hits teach shapes: the week's hits of the watched small channels become ONE shape (its opening, first turn, turns a minute, its end), set beside our last film's for the writer. |
| whatifs/hooks.py | Opening-line candidates per episode: written, validated by code, scored by an independent judge; the best one opens the video. |
| whatifs/hourfilm.py | THE JOINED FILMS: our own long films as one: the NIGHT film to fall asleep to (the best first, softer sound), and the FULL STORY of a film and the part that goes on from it. |
| whatifs/hours.py | Hours engine: more watch hours without new videos (localised titles and descriptions, and related helpers). |
| whatifs/ideaproof.py | The judge of ideas proves itself: the topic gate's hits, flops and refused lines, asked blind once for each model and wording, for Rs 15 at most; under the line a stronger model judges. |
| whatifs/immersion.py | First-person immersion: the Immersion Director maps the script to a viewer-inside-the-scene vantage, sensation and camera effects. |
| whatifs/inkpage.py | A page of eight painted drawings of one person on one flat ground (2 Jan 2027). |
| whatifs/inserts.py | The drawn moment of a form-D Short: one distance its sentence says, painted by code on the scene's own bought picture ("1 MILE"). Ships off (SHORT_INSERT_ON). |
| whatifs/insights.py | Flag-gated learning and community extras (retention map and others), each fail-safe and bounded. |
| whatifs/joinfilm.py | THE JOINED FILM: each time twelve finished story Shorts stand that are in no joined film yet, one wide long film of them, made by code, best first, with an opening, links, chapters, an ending, title and thumbnail of its own. |
| whatifs/judgejob.py | PR 0: where the film judge is asked - in the job that made the Short, else in one job with ffmpeg that the tick starts. |
| whatifs/judgenext.py | The next model of each judge sits the small proof while the old one still answers, so the door never shuts when Google ends a model. |
| whatifs/kit3d.py | OUR OWN 3D KIT AS A FILM'S DRAWER (cell KIT3D_ON, off as it ships): a long film's story becomes a scene paper, the kit in whatifs/stage3d draws it piece by piece over ten machines, and comicfilm joins, sounds and checks it. |
| whatifs/kitfresh.py | WHAT THE 3D DIRECTOR IS TOLD SO THAT NO FILM LOOKS LIKE THE LAST: where viewers left our last films and what was on screen, what they showed already, and a look for everybody. |
| whatifs/kitgrow.py | THE 3D KIT GROWS BY ITSELF: a place, thing or movement a story needs and the kit lacks is ordered as data, checked, looked at on stills, kept for ever and filmed with. |
| whatifs/kitmend.py | THE 3D PAPER'S MECHANICAL FAULTS, MENDED BY CODE (cell none: part of the kit's road): what the kit's checker names and needs no writer to put right. |
| whatifs/ladder.py | The ladder (Growth and Learning, D10): every topic starts as a Short - each Short's real numbers are written onto one record, the promote rule picks the long video's topic by code, a long video without a promoted Short is refused unless the owner's override is recorded, and a winner's follow-up Short is ordered with a clock. |
| whatifs/lastday.py | Cards that know their last day: a claim, a refused or stopped income and a strike, each with its date worked out from YouTube's help pages read 27 Dec 2026. |
| whatifs/launch.py | Launch checks: the zero-cost upload check, the private-lock detector and the uploads-open rule. |
| whatifs/leavelook.py | Where would you leave: one look at a finished story film after the judge's pass - the second a bored stranger swipes away, and why; a note, never a hold. |
| whatifs/leftover.py | What was left of a thing that was painted out: a half-erased wing, a smear, a sun that lost its shape. |
| whatifs/lessons.py | THE LESSON BOOK (27 Dec 2026): learns from our own films, weekly market pairs and blind reader choices, trials each lesson on 5 films, and hands holding/trial lessons to the writer. |
| whatifs/levelexam.py | The level exam: a new or a standing-in model writes, reads or judges a long film only when it does at least as well as the present one on our own questions, the same day. |
| whatifs/lifetime.py | Every public video measured for its whole life: its public views at widening ages to day 90, its numbers and its traffic sources day by day, and one plain verdict - reading only, so it runs while the pipeline is paused too. |
| whatifs/linecut.py | THE CUT BY CODE (cell LINECUT_ON): a told story is cut into its lines here, and the writer is asked once for the whole film what each line shows. |
| whatifs/living.py | Living characters: locked expression art in every reaction cutaway, with blink, breathing and mouth movement. |
| whatifs/longcold.py | The cold start of the drawn long films: the first shut door, worked on alone, one change at a time. |
| whatifs/longlearn.py | What our long story films teach: a hit's next idea, and the plain lines the writer of the long films reads. |
| whatifs/lookalike.py | The look guard: a fingerprint of a finished film's sampled pictures, compared with our last ten films of its kind. |
| whatifs/lookfirst.py | THE LOOK BEFORE THE MOVEMENT (cell LOOK_FIRST_ON): what is really in a finished painting is read off first, and the machine's order is written from that. |
| whatifs/looks.py | STAGE 1 D5, D7, D8: the look, the figure and the voice of a form-D Short - the sample card's own texts (looks.json), the figure's sheet, who makes which picture and clip, who speaks. |
| whatifs/loudcover.py | THE LOUD COVER (27 Dec 2026): a long film's two covers are loud pictures bought once each from the story writer's ideas, measured and looked at together, the two that pass and differ most kept. |
| whatifs/machine_time.py | Machine time: the month's GitHub machine minutes counted from job times, the warnings before the monthly limit and the room check before big jobs. |
| whatifs/maker.py | The maker's line (D7): one sentence of his own, asked at a topic's Short, spoken after a lead-in as the long video's last words and kept in its description - never cut, never mended. |
| whatifs/makeup.py | The buffer (ROLES B3, his item 636): a Short or a long video that failed or was held does not lose the month its place - it is made up in the same month at the next free slot while the month's money holds it; what the month's end leaves is carried into the next month until it is made (P1 of job 26: owed Shorts the money cannot hold wait for his word on ONE figure), and he gets ONE line with the count. |
| whatifs/makingof.py | The making-of film: after the third public long film and every tenth, one wide film of 60 to 100 seconds on how our best film was made, posted once by itself. |
| whatifs/manage.py | Scheduler and upkeep: tick, release, packaging rescue, hold/resume, trend scout, learning loop, guardian, setup, self-test and the one-time setting moves. |
| whatifs/marketeye.py | The market's new look once a week: three still pictures and the thumbnail of at most five rising long films of the small channels against our newest long film, one cheap look, at most three technique lines for the lesson book's trial. |
| whatifs/masters.py | The craft masters of a painted film: their guides, their learned lines, their three checked asks. |
| whatifs/media.py | fal.ai images and clips, free NASA/Pexels footage, depth maps, motion graphics and fake assets for rehearsal. |
| whatifs/meta_keys.py | Meta renewal instructions and the last known state of the two publishing keys. |
| whatifs/microscope.py | Retention Microscope: second-by-second retention turns shot types into boosters or killers for the writer's brief. |
| whatifs/models.py | Model discovery (names never typed in code), Claude and Gemini calls with prompt caching and routing, JSON repair, fallback and fake mode. |
| whatifs/monday.py | Monday's choice: every paper carries a wish label and once a week the next four films are chosen out of what lies ready. |
| whatifs/motion.py | The motion ladder (Visual Production, D6): the moving seconds of a video as a budget - placed by code on lines that can show a whole clip, cut by one rule the renderer and the checks share, and found again on the finished file. |
| whatifs/movers.py | WHO MOVES A PAINTED SCENE (cell MOVERS): when the film machine refuses, is empty or is shut, the next maker on the list takes the scene in the same visit, inside the film's own money. |
| whatifs/moverules.py | Rules of movement and light laid over a planned scene, called at one place in ownmove.planned(). Nothing is asked and nothing is paid. |
| whatifs/moves.py | THE MOVE LAW's measure (27 Dec 2026): the share of the picture that moves by itself in a finished silent film, the camera taken out - oc/motion_beside.py as a function, per row and for the film. |
| whatifs/musicmade.py | MUSIC MADE FOR THIS FILM: a composer's paper from the told story, one instrumental piece a great moment, heard once and cut so that its rise meets the moment; the library where that fails. |
| whatifs/names.py | Best answer last time: a public long film's dare answers become the next film's name line and viewer what-ifs become wishes. |
| whatifs/newpainter.py | A better painter is tried and taken by the pipeline itself. |
| whatifs/nextpaper.py | THE NEXT PAPER (1 Jan 2027): which waiting story is filmed next (the desk's own, then the listener's score, then age), the orders our own viewers' figures give the teller of the next stories, the teller's own voice, one narrator for one film. |
| whatifs/notdone.py | The mark of every technique the outside learning files (done by us, can do now, needs) and the weekly not-done lines. |
| whatifs/notify.py | The one owner-messaging layer with no-spam tiers; every owner message goes through notify.send(). |
| whatifs/observatory.py | The Breakout Observatory (D2): a fixed watch-list, a hit and its sibling of the same channel, both watched blind on the closed sheet of the aspect map, patterns counted by code, one bridge into the arm book. |
| whatifs/occasions.py | Calendar-aware special reels: the special-reel slots go first to the month's best-loved occasions. |
| whatifs/oldnew.py | THE OLD SCENE BESIDE THE NEW: a scene that was told or painted again is compared with the one it stands for, without names, in one question for all of them; the worse goes back. |
| whatifs/onestart.py | ONE START FOR A FILM AND ITS SHORTS (cell ONE_START_ON, FALSE as it ships): the film's clips, then those of its Shorts that are sure to be made, then the film's refused scenes, all on one machine that stays up between them. |
| whatifs/opening.py | The opening (Visual Production, D6): a long video about a promoted Short opens on that Short's kept footage - fetched from its archive, laid by code under the first sentences, shown through one window whose width follows the clip's real sharpness, and proven on the shot list and on the finished film. |
| whatifs/orchestra.py | Time-window rule so heavy optional jobs never run inside a release window or a production run. |
| whatifs/outbook.py | A paid order stands in the tab Orders_Out at its highest price before it leaves, until its answer is on the books; a film stands there too while it is made. |
| whatifs/outlier_lab.py | Outlier Lab: daily, videos doing unusually well in the wider space are analysed and their techniques stored for the writers. |
| whatifs/overlay.py | The speaker tag: a small code-drawn chip with level bars shown while a recurring role speaks. |
| whatifs/owner_brief.py | Owner Brief: the owner proposes a topic on WhatsApp, the Showrunner refines it with him, and 'lock' makes it the forced premise. |
| whatifs/owner_view.py | The owner view: one evidence-labelled data layer for WhatsApp, the dashboard, the digests and the chat brain. |
| whatifs/ownfilm.py | A FILM OR A SHORT WHOSE PAINTINGS OUR OWN MOVEMENT ALONE MOVES (movers.whole: MOVERS = own, OWN_MOVE_ON): the three places where paintalive asked a film machine ask this file instead. |
| whatifs/ownmove.py | OUR OWN MOVEMENT (cells OWN_MOVE_ON and MOVERS): every finished painting becomes two to four quick living shots by our own program, for no money, on GitHub's machines. |
| whatifs/ownscene.py | Writes hand-typed-style own scenes for a stage film's great moments: pick, brief, guard, try in node, mend once, lay or leave plain. |
| whatifs/ownshort.py | THE OWN SHORT: an upright painted Short that is a story of its own, written, voiced, painted, moved and checked on the long films' road, never a cut of a film. |
| whatifs/packaging.py | Title and thumbnail pairs per video, the owner pick, rotation in the first 48 hours, hook shapes and the ad-risk check. |
| whatifs/paintalive.py | The painted film comes alive: its paintings really move before it is drawn (RULES 81). |
| whatifs/paintband.py | A painted whole force: front, lit band, close and shouted word. |
| whatifs/paintbuy.py | PAINTED SHEETS: buy one wide picture of a sheet's fields through the sellers door, cut it by its layout, check and key each field, and measure its points; a bad sheet is ordered once more, then given up. |
| whatifs/paintcut.py | UPRIGHT SHORTS FROM A PAINTED FILM: the wide painted shots recomposed at 1080 x 1920 by code, never cropped. |
| whatifs/paintfilm.py | A LONG FILM MADE OF PAINTINGS: a finished script and its clock become painter sheets, painted shots and silent.mp4 by paintshot, shared over the machines like the stage's scenes. |
| whatifs/paintform.py | The painted road's answers put right by code: a wrong form never stops a film, a wrong sheet or shot costs that one alone. |
| whatifs/paintletters.py | FALSE LETTERS OUT: where the paid look at a painted sheet says writing stands in a field, the box is filled from the picture around it, free, before anything uses the field; a box over a face is left alone and told. |
| whatifs/paintlive.py | A PAINTING THAT LIVES: layers in depth, each bent by fields of its own (hair, cloth, breath, eyelids, a drink that sinks), with rain, light and camera. |
| whatifs/paintmove.py | PAINTED PICTURES BROUGHT INTO MOTION: depth out of the picture itself, a hard camera, blows, drawn effects, words lettered by us. |
| whatifs/paintpage.py | HOW MANY PICTURES STAND ON ONE PAINTED PAGE: six in place of four, tried once inside a film, and the wrong ones mended together on one page a film. |
| whatifs/paintplan.py | FROM A FINISHED SCRIPT TO PAINTINGS AND SHOTS: painter sheets, painted shots and one plan a shot, all written by code and the shot writer's model, buying and drawing nothing. |
| whatifs/paintseat.py | SEATING A BEING IN ITS PLACE: the place's light and rim on the figure, and a soft ground shadow or water entry with moving mirror and foam where it stands. |
| whatifs/paintshot.py | ONE SMALL LIBRARY FOR EVERY PAINTED SHOT: place, living, poses and the pieces of the sky, all by the second t, joined to one plan. |
| whatifs/papermend.py | THE MEND OF A WRITTEN PAPER (1 Jan 2027): picture orders, words with their speaker and place, and who calls in it, laid by the desk on tab Stories replace the written ones before a film's voices are ordered; asks no model, costs nothing, stops no film. |
| whatifs/path.py | The camera path (Visual Production, D6): one place per act seen from where the viewer stands, one direction of travel inside an act, no picture of another act. |
| whatifs/phonesound.py | THE GREAT BLOW ON A PHONE: a great blow that a phone speaker would not play gets a body it can play. |
| whatifs/pilots.py | Pilot Shorts' measurement: `measure` scores the rows of tab Pilots that were posted before; no pilot Short is made any more. |
| whatifs/plain.py | The owner's plain words for every kind of card: a title, what his tap does, what it costs, what happens if he leaves it, and its place in "Needs you". |
| whatifs/playbook.py | The research-based rulebook: weekly proposed practices, vetted by code (source, evidence label) and trialled on half the episodes. |
| whatifs/poses.py | A DEED IN PAINTED POSES: one being goes from pose to pose as drawn figures do: wind-up, stretch, an ink smear, a landing with weight, loose parts later. |
| whatifs/postlist.py | THE POST LIST: one strict list for every post of ours, read before its hour and again 2, 24 and 72 hours after it is public; what the code can make is made, what it cannot is named. |
| whatifs/postpage.py | The owner's part of putting a video on YouTube, in one place: which video waits for him, what the page's "Post this" shows of it (the snapshot's key `post`) and the words his message carries. |
| whatifs/preflight.py | Free health checks before any paid step; a red critical check stops the run before money is spent. |
| whatifs/premise.py | Premise quality: the generated premise bank, scoring and the Premise_Bench that ships the best premise; the judges and the makers of ideas work to rules measured on 15 Dec 2026 (prompts.IDEA_EVIDENCE: 465 Shorts of 40 channels, winners against the same channels' low performers). |
| whatifs/preprod.py | Pre-production: the writers' room for a future slot runs early through the Message Batches API and saves an approved draft. |
| whatifs/preview.py | Script Preview: scout and writers' room only, then one email with title, hook, script, shot list and estimated cost. |
| whatifs/prompts.py | Every role's brief (the prompt templates), packed for prompt caching; filled with fill(), never str.format. |
| whatifs/proof.py | The proof of every long comic film, kept in the private Drive, and the appeal film made from up to five proofs. |
| whatifs/publicdoor.py | The one door to the public: a film goes public only on the film judge's recorded pass for its own cut, never his refused ones, inside the month's count. |
| whatifs/publish.py | Publishing: YouTube upload (scheduled, verified), thumbnail, captions, playlist, AI label; Instagram and Facebook Reels; Drive archive; Gmail notices. |
| whatifs/push.py | The push to 31 Jan (ROLES B5, his item 639: "act more aggressively until jan end"): while he has tapped Start and until PUSH_UNTIL, the Shorts run at PUSH_SHORTS_PER_WEEK and the month's count follows; a Short that takes off gets one more Short a day on it while they pull, paid ONLY from the winner's part of the push's money; the push's money is set through the per-month cap override (MONTH_CAP_OVERRIDES). Every gate and the money door are unchanged. After the date or his Stop, the cells go back as before by themselves. |
| whatifs/qc.py | Quality checks before anything goes public; any FAIL stops the upload of that file. |
| whatifs/quietday.py | The quiet hours of the clock: a pass with nothing due is a light one, and pre-production's hourly look is part of the full one. |
| whatifs/reach.py | Impressions and thumbnail click-through per video per day from the YouTube Reporting API. |
| whatifs/reachhelps.py | Five helps for reach (a story of a live Reel, an odd planned minute, one wake for a stuck Short, hashtags later, a second opening); none holds up, repeats, hides or loses a post. |
| whatifs/reactions.py | Reaction moments: a short voiced reaction plus original code-drawn effects that amplify the feeling. |
| whatifs/realbill.py | The real bill: on day 3 the month before's Cost_Log is laid beside a seller's own meter, and its plan factor is kept in a cell. |
| whatifs/realprice.py | The pipeline corrects its own prices from the real bills (the Cost_Log rows of the real calls). |
| whatifs/recipes.py | Our own movement: the reader names places and a recipe in a finished painting, this code makes its shots (ownmove.planned). |
| whatifs/reelclose.py | THE REELS' CLOSING LINES (2 January 2027): one more piece of the film's own voice sitting speaks the line that closes each planned reel where it stands alone; the Short cut from that reel ends on it. |
| whatifs/release.py | The release sheet (Publishing, D9): every setting of every platform as data - who sets it, what it must be, how it is proven - one master file sent natively to YouTube Shorts, Instagram Reels and Facebook Reels, and a receipt for every row read back from the platform. |
| whatifs/remake.py | A film a judge refuses is made again, once: cut again from what is paid, or its topic told once more with the reason. |
| whatifs/render.py | The renderer: segments (parallax stills, crops, clips, graphics, particles) piped into FFmpeg, frame-accurate against the narration clock, with score and effects. |
| whatifs/repairread.py | A repair that would go live by itself is read first by one model of another maker than the one that wrote it: ok, harm or wait. |
| whatifs/replan.py | The mid-month re-planner: invests money that is truly free in breakout steps, each one a WhatsApp decision the owner can veto. |
| whatifs/research.py | Audience and topic research before topic selection, with observed evidence kept apart from interpretation. |
| whatifs/retell.py | The stranger's retelling of the opening, before a voice or a picture is bought. |
| whatifs/room.py | Writers' room v1 and the shared room steps: scout, showrunner, production bible, writer, critic and policy-safety gate, promise shot. |
| whatifs/room2.py | Writers' room v2 (the default): diverse drafts from one strong writer, a blind cross-family jury, one checklist revision and the joke tournament. |
| whatifs/saidseen.py | What is said is seen: the named things and deeds of a spoken line against the rows that run under it. |
| whatifs/sameman.py | The same narrator in every film: his voice is measured as soon as it is made, before a picture is paid, beside the films before it. |
| whatifs/samestory.py | NO TWO FILMS RUN THE SAME WAY: how a story runs, read from its written plot, beside our last 120 films. |
| whatifs/samplekinds.py | M0 v3 (NOTES/PLAN_SAMPLE_MAKER_18DEC.md R13 (2)-(3), R14 (3), T-B): THE ONE TABLE of what a sample run may buy, and the one call of each kind. |
| whatifs/sampler.py | The per-episode draw (runtime, counts, strategies): a bandit with exploration. |
| whatifs/samples.py | The desk's sample runs (workflow Sample): the gate, the books and his private copy, on main's own prices and stops. |
| whatifs/scenecut.py | THE UPRIGHT SCENE: a Short, an Instagram reel and a Facebook reel are one scene of a public film of our stage, drawn again by an upright camera, never cut out of the wide picture. |
| whatifs/scenedirector.py | WHO DIRECTS A FLOWING FILM'S SCENES: the strongest writer (cell SCENE_DIRECTOR_ROLE), the second reader where the money or the model does not carry it, and what that costs a film more. |
| whatifs/scenemend.py | A Short out of a long film: told back before it is chosen, mended once after a no of the film judge. |
| whatifs/scenerules.py | THE VIEWERS' RULES ON A FILM'S SCENES, checked by code before a picture is bought, and one question more in the look at every painting. |
| whatifs/scenes.py | Drawn by code (D6): which explaining moments of a long video carry a drawn scene - the arm, the writer's one call, the check that every word, number, pair and arrow is the script's own, the plan's report. |
| whatifs/score.py | THE MUSIC FOLLOWS THE STORY: a long film's score, part by part (borders, moods, pieces, joins, tension, one silence, the bed's level). |
| whatifs/scoreboard.py | The scoreboard: the Partner Program's own numbers every morning, each beside the pace its bar needs. |
| whatifs/scout.py | The weekly tool scout: new models, prices and deprecations from the fal catalog and Artificial Analysis. |
| whatifs/seedbook.py | The seed: 30 measured-pattern Short topics loaded once onto the premise bench as priors, through every gate a topic passes today. |
| whatifs/sellerprices.py | The price pages of Anthropic, read once a week under Google's price laws. |
| whatifs/sellers.py | STAGE 1 D4: the ONE door a form-D Short buys a picture or a clip through - the sample-maker's kinds, the money door first, the Cost_Log row by its state. |
| whatifs/seo.py | The words next to a story Short (X_SEO, 23 Dec 2026), every Short's caption file, the weekly typed search words and, off by default, the channel's own words. |
| whatifs/setfilm.py | THE LONG FILM OF A SET: wide, drawn, voiced and scored by the story road's own parts, over as many jobs as it needs; its money, its film file and its way to the public. |
| whatifs/setjudge.py | The judge of a set's long film: code first (Rs 0), then two looks at its opening, its joins and its last minute that only name faults; proven on planted copies before such a film may pass. |
| whatifs/setplan.py | A SET: one long wide story film and its 5 or 6 Shorts, planned together before the first Short is written: its form, its checks at Rs 0, its two waves and its writer. |
| whatifs/settle.py | Every open card asks "am I settled?" at each tick, by the test its kind registers; a settled card closes with a plain reason. |
| whatifs/sheets.py | The one-time character sheets workflow: expression sheets and the courtroom set under a hard lifetime image cap. |
| whatifs/shortab.py | JOB 3: the Short formats whose camera is "scenes" (DECISION.md): their story, plan, words and sound, and the checks of the made file. |
| whatifs/shorthook.py | A Short's first line scored by the hook lab's own judge before any voice is bought; under the bar rewritten, the best kept, never a hold. |
| whatifs/shortread.py | A STORY SHORT READ WITH THE SOUND OFF: who speaks by colour, numbers as figures, a high free hook, a clear cover, movement at once. |
| whatifs/shorts2.py | Shorts Studio (D14): the standalone Short as a product of its own - a Short format as data, three scripts judged blind, every second moving (a paid clip, or between clips a picture moved by code), the loop closed by code where the format loops (a whole story ends on a finished line), and the viewer's seat (D13) for a Short before any picture is paid. |
| whatifs/shortslab.py | Shorts Lab: the weekly list of winning Shorts for the owner to link to the full episode. |
| whatifs/shortvoice.py | The voice of a Short: every line directed by code from what its script already carries, one take, a voice per format, the Pro voice model only on his tap. |
| whatifs/shotjump.py | NO SHOT JUMPS OUT OF ITS ROW (cell SHOT_JUMPS_ON): every cut of a joined painted film or Short is measured; a flash back at a join is cut away, a clip that left its painting's colours is pulled back to them, once and for Rs 0. |
| whatifs/shotplan.py | Shot-plan rules: where the animated clips go, shot pacing (pieces_for) and related fixes; never adds a paid shot. |
| whatifs/show.py | Reality on Trial as code: the Show Plan contract with its validator, the character bible, the script-tag contract and the IP-similarity guard. |
| whatifs/showfx.py | The trial's signature devices drawn by code at render time (reconstruction stack, HUD, jury meter, exhibit pins, teacup, letterbox). |
| whatifs/shown.py | Shown to nobody, found the same day: two hours after a film went public one ordered list is asked of YouTube's own answer, and the first films of a new channel wait for each other. |
| whatifs/silence.py | The alarm of silence: the pipeline runs and nothing goes public - one urgent card with the last true reason. |
| whatifs/similarity.py | Script similarity guard: a MinHash fingerprint of every final script, compared with the last 10. |
| whatifs/skins.py | PAINTED SKINS FOR OUR STAGE: each place and light of a stage film gets painted front, far and floor skins, bought once, kept in Drive for ever and copied into every film that uses the place. |
| whatifs/skyfx.py | PIECES AT THE SCALE OF THE SKY, drawn by code: each has its second, its length and its strength, and lies over any picture. |
| whatifs/skyfx2.py | FIVE MORE PIECES AT THE SCALE OF THE SKY: a wall of water that stands still, a knee through the clouds, falling swords, golden snow, a face whose mouth tears open. |
| whatifs/skyfx3.py | THREE THINGS THAT RUN AND WHAT THEY MEET: a golden ripple, a black jag that comes the other way, a sea, a fist as large as a hill. |
| whatifs/skyfx4.py | SOUND ONE CAN SEE: lines that light up where a ripple washes over them, a picture that shivers, a sawtooth front that can be bent, a ribbon that carries earlier pictures. |
| whatifs/skyfx5.py | A LOUD FRONT THAT ONE SEES: rows of teeth of pressed air that come at us and grow, the water torn open under them. |
| whatifs/slop.py | Slop Guard: one 0-100 'AI slop' risk score per video from existing measurements. |
| whatifs/smallproof.py | The small proof of a judge whose model was retired: the new one answers and catches two planted faults, by itself, before films go on. |
| whatifs/smallwatch.py | The small channels' daily watch: their Shorts of 20,000 views or more, filed as proof of demand. |
| whatifs/sound.py | Sound design: code-generated textures under the shots, per-world beds, story events and a music bed that moves. |
| whatifs/specials.py | Specials: short cast reels that are not episode cut-downs (cast intro, occasion reels). |
| whatifs/spinoff.py | The 'Case Files' countdown spin-off: a long video built from past episodes, with originality gates. |
| whatifs/stagefilm.py | THE STORY ROAD, a film of loose pieces: what the stages of its shots need is counted, ordered, cut, looked at, kept, set on its place and laid by code; what fails falls back to the shot's own picture. |
| whatifs/stagejob.py | THE STAGE'S DRAWING JOB: the scenes of one film of the stage are drawn at once, by four machines of GitHub's or by Modal's ordinary processors. |
| whatifs/stagerows.py | THE STAGE'S SHOT ROW: the one form of a shot of a film drawn by our own stage (whatifs/stage: jointed figures in real rooms, any camera). |
| whatifs/stagesound.py | The sound of a stage film under its voices: the rooms, the music, what each shot does, its big moments and a power film's mark on a worked order. |
| whatifs/stagewrite.py | JOB 84: the writer's rooms and shot rows for a film of our own stage (the rows' form is stagerows.py), with code's mends and faults. |
| whatifs/steward.py | Model Steward: watches picture and clip models and prices, proposes upgrades and tells the owner in advance. |
| whatifs/stillsproof.py | The stills proof (M4 moved to the stills): the known films by their public address, our design plants frame by frame and three sets of our own stills, through the stills look's own question, twice. |
| whatifs/stock.py | Real footage (Visual Production, D6): free NASA and Pexels footage as a short 'reality anchor' of a long video - placed by code under its rules, kept with a record of where it came from, changed by the renderer and credited in the description. |
| whatifs/story.py | One story (D5): the thumbnail a viewer taps is the picture the long video opens on - the first picture of the promoted Short whose footage opens it - and its runner-up is another look at the same scene. |
| whatifs/storycam.py | THE STORY ROAD, the camera over every finished shot: a quick push to the deed or the face, a jolt when something heavy lands, each on the second of its cause; and how much of a film moves by itself. |
| whatifs/storyclear.py | THE STORY ROAD, nothing a shot hangs on lies under the app's own text: where the thing of each shot is, the least lift that brings it out, and what still lies there. |
| whatifs/storycold.py | The cold start of the story Shorts: what the Shorts feed did with each of them, what the next story changes by it, and the one line he gets. |
| whatifs/storycover.py | THE STORY ROAD, a film's cover: one picture, cut from the film or bought for it, that is understood as small as a phone shows it. A story with the field "cover" gets one picture from it and its words set by code (board L107, set_words); else no word is printed by code. |
| whatifs/storycut.py | THE STORY ROAD, a bought clip cut by its deed: which second of the clip is seen on which second of the shot, the camera over it and what crosses it. |
| whatifs/storydirect.py | The story road: THE DIRECTOR. A story that is written and judged goes once to the writer's own model as a director, who thinks in movement alone, before a picture is paid; code decides whether what comes back is filmed. |
| whatifs/storydraw.py | The story road: is every new picture one that a picture maker draws right at the first try? A hard one is turned into a simpler one that tells the same, once, before it is paid; it holds nothing. |
| whatifs/storyfind.py | THE STORY ROAD, the thing to find: the lost orange sock lies hidden once in a film, and the channel's own first comment asks for it. |
| whatifs/storyfx.py | THE STORY ROAD, one soft effect laid over a finished shot by code: a flash, a light that changes, rain, snow, sparks, a shiver, a pulse. |
| whatifs/storygrade.py | THE STORY ROAD, its colour: a pale film gets stronger colours and quieter rooms, skin protected; a strong one is not touched. |
| whatifs/storylarge.py | THE WIDE FILM, a bought picture made as fine as the film needs it when a part of it fills the screen. |
| whatifs/storylayer.py | THE STORY ROAD, a picture laid together by code: cut-outs on a ground, each turned, slid, sized or swapped on its own second, and a camera that glides over it. |
| whatifs/storylife.py | THE STORY ROAD, life in a picture that stands: who stands in it is cut out of it, breathes and starts at a sound, in every film; a film that still stands too long gets a push, then one small thing in the air, before it is refused. |
| whatifs/storylift.py | THE STORY ROAD, the lifted things of a shot: cut out of an earlier picture, laid on this one, each coming in from its side and moving its own way. |
| whatifs/storymarks.py | The story road: the finished film marked phrase by phrase from its own stills, as a note: has every phrase its picture, is it concrete, where does one smile; it holds nothing and orders nothing. |
| whatifs/storymask.py | THE STORY ROAD, a figure or a thing cut out of one of the film's own pictures, clean enough to lie on another of them. |
| whatifs/storymix.py | THE MIX (2 January 2027, his 1986): what each story is made of, chosen before its first line beside our last films, and its reels planned with it. |
| whatifs/storypics.py | THE STORY ROAD, its people, pictures and clips: every person a real clip, every picture and clip asked for hands, ears, arms and faces, made again or held. |
| whatifs/storypiece.py | THE STORY ROAD, the loose pieces a shot is laid together from: which pictures are ordered and in which words, how they are cut from their flat ground, what is looked at, and where each piece stands. |
| whatifs/storyplace.py | THE STORY ROAD, where the two kinds of words of a film stand on its picture: the opening's large ones and the small line of its search words. |
| whatifs/storyproof.py | 24 Dec 2026: the small dated file each story leaves behind that shows how it was made by us. |
| whatifs/storyready.py | The story road: a picture that is about to move, lit so that its people stand out from their room; the words that join each order, and a free look by code. |
| whatifs/storyrun.py | THE STORY ROAD, one story made into a Short: what is due, its money, its voices, its pictures and clips, the film, its checks and the hand-over. |
| whatifs/storysame.py | The same thing by another name, for the story checks: a title that is nearly the one of a story told or waiting, and one place that a story calls by two names. Counted by code, Rs 0. |
| whatifs/storyshort.py | THE STORY ROAD: a Short that is a story between people - found, written, checked and planned by the pipeline itself. |
| whatifs/storysound.py | THE STORY ROAD, its sound (Rs 0, on the voice's real times): place, breath and every action are real recordings (CC0), each on the frame of its cause; heart, silence and the music that follows the heart by code. |
| whatifs/storystage.py | THE STORY ROAD, the stage: cut-out pieces, twins and letters moved by twelve words over an empty place, with wind-up, overshoot, squash, breath and shadow, at no cost. |
| whatifs/storytake.py | THE STORY ROAD, a shot that buys nothing: an earlier picture or clip of the film taken again by code, from where it stopped, from its start, held, mirrored, nearer or at night. |
| whatifs/storytries.py | The first-try book of the story road: what each order of a film came home with at its first try; what failed at the first try in several films puts its own sentence into every later order, until it stops helping. |
| whatifs/storyugly.py | The story road: an ugly film of shapes and stick figures before the beautiful one; one cheap look says whether a new story is understood, before a picture is paid. |
| whatifs/storyview.py | The story road: does a viewer who saw nothing but the finished film know what it told? Two viewers who both do not know what happened hold it, and its weakest pictures are made once more. |
| whatifs/storyvoice.py | THE STORY ROAD, its voices: the narrator and each figure in its own voice, each line in its tone, and the film's clock made from the words as they were really spoken. |
| whatifs/storywords.py | The story road: a second version of a new story's weakest lines, and a reader who picks old or new side by side before a picture is paid; one round, it holds nothing. |
| whatifs/stranger.py | The stranger's eye and ear: one judge that sees only the finished film (or hears only the voice take); code decides. |
| whatifs/supervisor.py | THE SCRIPT SUPERVISOR OF A FLOWING FILM: one reading of all its scenes before any is painted, and the mends of what does not hold together. |
| whatifs/tableread.py | The optional table read of writers' room v1 (off by default; room v2 does not use it) and its with/without comparison. |
| whatifs/takeback.py | A merged change that turns the tests of main red is taken back by a pull request; a repair of the Repair Bot is merged back by the machine, any other merge waits for his Merge, and he reads one line. |
| whatifs/takepick.py | The sorter of machine-made clips: it looks at a finished take by code alone and says no only to what is surely broken, so that the machine makes it again while it is still up. |
| whatifs/talk.py | THE TALK LAW: in a talk the two who speak most stand together, face each other and are mostly seen together from one side, and no walk outruns its seconds. |
| whatifs/tellexample.py | The teller is shown one finished telling of ours, the measure of how well a story can be told, and takes nothing it tells. |
| whatifs/telling.py | THE TELLING (T1, 29 Dec 2026): the story is told first as prose, by one call, judged by one reader who knows nothing; the paper only divides its words. |
| whatifs/tellkind.py | THE KIND OF A STORY (30 Dec 2026): who it is for and how it is told is decided first, by its kind; its reader, scenes, cover and narrator follow it. |
| whatifs/topicgate.py | The topic gate: one judge of a topic and of the first words spoken, before any voice is paid, and the run that proves it. |
| whatifs/topickinds.py | Which kinds of topic explode: once a month a model reads the titles at the top and at the bottom of the watched channels' long films, in two halves of the channels, and the idea step is told the kinds. |
| whatifs/topicroad.py | The road of a Short's topic: 30 found, 8 kept by free code, the proven judge decides; until it is proven a live hit of others comes first and nothing is held. |
| whatifs/touches.py | His touches (PART O): his words read back before they act, and every tap of his optional - no tap, no reminder, the pipeline's own choice stands. |
| whatifs/truecolour.py | THE COLOURS A VIEWER SEES ARE THE PAINTED ONES: every piece is coded by the numbers of high definition and says so. |
| whatifs/truth.py | Truth Registry: the single statement of what is current and what is retired, and the scanner that enforces it in docs, docstrings and prompts. |
| whatifs/tts_gemini.py | Gemini TTS narration: chunked requests, designed voices, retries and timing (the model name is discovered live). |
| whatifs/turns.py | The plan's turning points, read once a day: five Shorts that were tried and did not pass, ten that were left, five long story films that stayed small, the first of July, and the switches that wait for our fourth and fifth film. |
| whatifs/typed.py | Daily YouTube autocomplete suggestions for what-if wishes, kept on tab Stories. |
| whatifs/unwatched.py | What goes wrong when only its owner looks for years: a restored Sheet that forgot the month's spending, a count that left the seller's own, a credit line that ends, a hit that leads nowhere. |
| whatifs/v91.py | Feature switchboard: on(flag) and the fail-safe guard(feature, episode) wrapper for flag-gated features. |
| whatifs/viewer.py | THE VIEWER (27 Dec 2026): a tired viewer at midnight, a stranger without words and code beside them name what tells nothing in a long film; those rows go back to the rows writer, the rest is mended on the stage itself, and what stays is written down, never a hold. |
| whatifs/viewers.py | 'Viewer v. Physics': weekly, viewers' what-if questions from comments are stored and handed to the scout as premise data. |
| whatifs/visual_lab.py | Visual Lab: weekly ranking of picture treatments by how viewers held during them, proposed at the same cost. |
| whatifs/voice.py | Narration voice and pacing: the TTS engine with its fallback, human-style timing, markers and the master chain. |
| whatifs/voice_lab.py | Voice samples and the voice check: samples emailed, uploaded to Drive and kept as a GitHub artifact. |
| whatifs/voice_trial.py | The one voice trial: the same lines of a Short three ways (directed, on the Pro voice model, a second voice), one tap each; his silence keeps the first. |
| whatifs/voiceear.py | The narrator is heard before a picture is paid: one ear on the whole voice, at most three passages spoken once more, the better take stays. |
| whatifs/voicefit.py | DOES EACH VOICE FIT ITS PERSON: one question inside the look at the finished film, told and never a hold. |
| whatifs/voiceheard.py | Every word heard in the finished film: while anybody speaks everything else together stands at least VOICE_OVER_DB under the voice in the voice band, and the finished file is listened to against the script. |
| whatifs/voiceq.py | Designed character voices (by voice ID) and voice loudness. |
| whatifs/wa.py | The WhatsApp control room: interactive buttons inside the 24-hour window, the approved template outside it, and inbound owner messages. |
| whatifs/wave.py | The wave board: what-if long films of others rising this week, the one wish three channels answer at once, and the one idea of our own it moves first. |
| whatifs/wayout.py | THE WAY OUT OF EVERY WAIT (cell WAY_OUT_ON): a painted film whose scenes are refused helps itself, in a fixed number of visits, and nobody has to. |
| whatifs/wholedraw.py | THE PROGRAM THAT DRAWS OUR OWN MOVEMENT: one finished painting, its depth, a hard camera, parts of it that act, light and weather. Called by wholemove.draw. |
| whatifs/wholefilm.py | A film that is up already is finished without a hand, and counts as whole only when YouTube shows every part of it (his items 1195, 1200). |
| whatifs/wholelook.py | THE WHOLE LOOK: every film counted in all its parts at once, what it never uses, and the floors that hold it. |
| whatifs/wholemove.py | One scene of our own movement out of its plan (ownmove.one): the program itself is wholedraw.py. |
| whatifs/whomoved.py | Who moved each second of a painted film, laid over where its viewers left: one list a film, kept with its numbers, and one plain fact for the writer after three films. |
| whatifs/whowatches.py | WHO WATCHES, AND WHICH WISH A FILM TOUCHED (job 102). |
| whatifs/wordcheck.py | One free word check of a form D Short before its voice: words that hurt us, and a title we studied. |
| whatifs/wordplace.py | WHERE A LOUD WORD OF OURS STANDS: where the picture is empty, never on a face, in a colour that is not the one behind it. |
| whatifs/worlds.py | A season of many worlds (27 Dec 2026): every idea is a WORLD joined with an ENGINE; the cards, the worlds of an idea, which worlds are hungry, the taking and the resting. |
| whatifs/worse.py | WHAT A FILM HAS FROM A WORSE WAY THAN OUR BEST: one plain line a kind on the film's record, named on the weekly card. |
| whatifs/yardstick.py | Every new long script read blind beside our best film (28 Dec 2026): the measure film, the blind reading, its one mend and the lesson-book line. |
| whatifs/ypp.py | The North-Star tracker: weekly YouTube Analytics progress toward the Partner Program thresholds. |
| whatifs/org/__init__.py | The Organisation: the departments and work stages every org module shares (Knowledge Palace now; memos, runner and registry build on these). |
| whatifs/org/appetite.py | The appetite engine (B3, items 141 and 148 to 150): every hour of a long video's first 48 it is read - views, likes, comments and the authors who ask for more - one row a video and hour. |
| whatifs/org/audience.py | Audience (D13): the viewer's seat - what a first-time viewer would meet is measured by code and repaired by code before any picture is paid: the promise as the first picture, a voice that breathes, few numbers. |
| whatifs/org/audit.py | The independent auditor, department A (V4c step 13): once a month a model that is not the CEO's reads facts only and points at most five things out; it changes nothing. |
| whatifs/org/board.py | Review Board (D3): every research memo judged blind by strong judges of two model families on a fixed yes/no checklist, with a planted canary in every session; scores and the verdict are computed by code. |
| whatifs/org/canon.py | World canon: the show's living bible as Palace items - the cast mirrored from the character bible, a case record written by code after every D4 write and accepted only when the upload is confirmed, the continuity debt the next script must pay, and the check canon_in_brief. |
| whatifs/org/cite.py | Creative citations: the rule the creative model calls receive, quote-anchored verification of every Palace item a model says it applied, creative memos with the same-idea guard, and the episode checks palace_injected / palace_cited. |
| whatifs/org/council.py | The Council (C): what research, the creative departments, his verdicts and the runs bring is taken up in one session - options drafted apart by two model families, compiled by the Execution Engine before anyone judges them, judged blind on a fixed checklist with a planted canary - and the decision, computed by code, leaves as a decision memo with its tickets. |
| whatifs/org/craftbook.py | Craft cards (D10, F-309): the four fields of every card that contests, the computed PROXY mark, and the blind jury replayed on our own aired pairs behind an exact coin line. |
| whatifs/org/cycle.py | v12 B10 step 8: the organisation's whole cycle (owner memo to playbook version + 1) as fourteen named links of data and ONE reader, walk, that only reads and names the first missing link. |
| whatifs/org/desk.py | The owner's desk: what he types in tab Owner_Input is kept word for word, judged by code and answered in the next brief. |
| whatifs/org/duties.py | The dated duties: a duty is a row with a clock on tab Duties, never a sentence in a guide (v12 B10 step 11; issue 159). |
| whatifs/org/earn.py | Every paid part earns its place (PART O O5n, his items 645, 646): the trace, the monthly ledger and the rule that quiets a traced part that reached no video. |
| whatifs/org/exam.py | Gold sets and exams (V4c step 3): pairs whose right answer is made, and the share of them a judge gets right - every call a credit-only call. |
| whatifs/org/execute.py | Execution Engine: turns a ticket into a typed change, writes it down before and after, verifies it with evidence another component wrote later, and rolls it back when that fails. |
| whatifs/org/finance.py | Finance (D11): the money is his own - the Claude credit's lane and meter, one boost that ends by itself, the daily watch. |
| whatifs/org/floor.py | The judged floor (D13): two strong first-time viewers of two model families compare the first minute of a finished long video with the video the owner rejected, in both orders, beside a planted ladder; the verdict is computed by code. |
| whatifs/org/inside.py | Inside the scene (D13): the voice is counted sentence by sentence - how much of it speaks to the viewer as something happening to him now, no lecture from outside, and every beat shows before it explains. |
| whatifs/org/layman.py | Layman test (D13): the expert words a first-time viewer would not know are counted by code, and the promise line-up asks two cheap readers whether the first 30 seconds say what the video is about. |
| whatifs/org/learning.py | The learning loop (D10 with every department): every claim the organisation acts on is filed with its day before its numbers exist, heard once on that day by code, and only a verdict moves a rule, a Palace item or the plan. |
| whatifs/org/levers.py | Lever registry: every Settings cell a department may change by ticket - type, range, largest step, the direction that needs the owner, the checks that judge it - and the scope of an automatic merge. |
| whatifs/org/librarian.py | The Librarian (L): once a week, by code alone, the Palace's duplicates are folded, its limits are fitted into every playbook, its tool facts are spread and renewed. |
| whatifs/org/look.py | The look bar (D13): one strong judge answers fixed yes/no questions about the art direction of a finished film's pictures, blind, beside the owner's reference sheets, the film's own flattened picture and the video he rejected; the verdict is computed by code. |
| whatifs/org/memos.py | Memos: the organisation's nervous system - validated on write, read only by their audience, moved only with proof, escalated by the SLA watchdog when a clock runs out. |
| whatifs/org/palace.py | Knowledge Palace: the one repository every department reads and writes - guarded items, life cycle, versions and bounded department playbooks. |
| whatifs/org/psyche.py | The psyche tags at making (v12 V4b step 7, D4): one vocabulary of drives, ONE tag call a video, the house constant never leads, the variety floor told first, repaired once, then held. |
| whatifs/org/registry.py | Department registry: what each department is for, the code it wraps, its rhythm, levers, thinking cap, owned checks and the call sites that really run under the runner. |
| whatifs/org/repairs.py | The repair loop (D8 with every department): a failed promise gets its one written repair where the broken thing is made, the gate's own ledger row is the proof a repair memo carries, and a class out of tries is parked with its reason for the Council and for him. |
| whatifs/org/risk.py | The watch book (D1): a danger has an owner, a measure and an act the same day; WATCH is data. |
| whatifs/org/rnd.py | R&D (D2): a research agenda computed from the organisation's own gaps, one bounded web-search question at a time, every source proven by code, research memos to the Review Board. |
| whatifs/org/runner.py | Department runner: the six-step contract of every department run - LOAD, ACT, EMIT, LEARN, EXECUTE, REPORT - each proven by a receipt the runner itself builds and chains. |
| whatifs/org/salvo.py | The launch salvo (D1, items 122 and 140): ONE launch flagship, armed by data (cli salvo, no lever), made in F1, with its Part 2 held. |
| whatifs/org/schemas.py | Memo schemas: every memo type the organisation can send - sender, audience, body, clocks, statuses and legal moves as data - with the validator that runs on every write. |
| whatifs/org/shortseat.py | Audience (D13): the viewer's seat for a Short - the first frame, the hook, plain words, the shape and the loop are measured by code and repaired by code before any picture is paid. |
| whatifs/org/strategy.py | Strategy (D1): the loop - a rule book as data, at most one decision a day, each a ticket told to him with an Undo. |
| whatifs/org/verdicts.py | His verdict (D13): one row and one tap a release on tab Owner_Verdicts - his tap is the strongest label, the judged floor is scored against it and the videos he approved are its references. |
| whatifs/org/wraps.py | Department wrappers: what each wrapped production step reports about its own output (measures, lessons, problem memos) when it runs under the department runner. |
| whatifs/stage3d/check.py | Reads a scene paper of our own 3D kit before anything is drawn and says in plain words what its writer must mend (started by whatifs/kit3d.py). |
| whatifs/stage3d/check_piece.py | Reads one grown piece (a place, thing, deed or person as plain data) before anything is drawn. |
| whatifs/stage3d/soften.py | A name the 3D kit does not know never stops a piece, and nothing left out of a paper crashes it (used by whatifs/stage3d and whatifs/kit3d.py). |
| whatifs/stage3d/sound_paper.py | From the 3D player's list of deeds to the sound list: side, distance, length and the place as the ear has it (started by whatifs/kit3d.py own_sounds). |
| whatifs/stage3d/sounds.py | What every deed and every place of our own 3D kit sounds like, made by this code alone from noise and sines (started by whatifs/kit3d.py own_sounds). |
| tools/alone60.py | Job 89: sixty days alone - the painted long films of tools/m7_months.py lived by tools/livesim.py from 2 January 2027 on the desk's January cells, nobody after Resume, then one trouble at a time. |
| tools/art_in.py | THE HAND-IN: every asset of the repository's DRAFT release named "painted" (seen only with contents: write, never public) is checked (a painted, head, head-list or painted-sheet-field picture, or a handed-in film film_<name>.mp4/.jpg/.srt/.json checked as a film) and put into the pipeline's Drive under its own name, replacing an older one of the same name; one line says how many were new, replaced and refused, with why, and never a word of a film's texts. |
| tools/atmos_bench.py | Render performance check: times one still shot through the real render path with the atmosphere layer off and on (run: python tools/atmos_bench.py [seconds]). |
| tools/beside_proof.py | THE PROOF OF THE TWO LOOKS BESIDE REAL HITS (besidehit.look and besidehit.shelf), by hand and never by a clock. |
| tools/bitten.py | Bitten: the check of a repair or a build on a private repository: the walks of a whole film, the money stops, the tests the change bites and the look ahead's list, on one machine. |
| tools/ci_report.py | CI report: turns the unit-test or rehearsal log of GitHub's Checks into annotations on the run page (readable without a sign-in), so a red run names its cause and a green run shows its totals and the rehearsal's episode id. |
| tools/cutout.py | A cut-out for the story road by hand: takes the plain ground away round a thing that was drawn alone on it. |
| tools/decision_proof.py | One small paid proof (1 Jan 2027): may Google's yes/no model (gemini-decision-2) be the FIRST eye on a painted page, before the long look? |
| tools/deed_proof.py | The clip judge's small proof: real clips with planted faults beside sound ones, put to him in the very question a film puts (paintalive.look). |
| tools/demo.py | v12 B10 step 12 (c): `cli demo` - one long video and one Short made offline, with no key, into a folder (demo/ unless --out says another). |
| tools/drill.py | Counts the letters of one word. Keep Alive and the Films job (kind drill) run it by hand to try the road of a failed job; no film, Sheet, money or message uses it. |
| tools/filmsize.py | SIZE (Job 62 part 7): one whole story film with stand-ins, offline, at the film's own size: its highest memory and its minutes by step. No key, no network, Rs 0. |
| tools/first_stills.py | Print the sample card of step "stills": one first picture per launch slate row, in the words its Short would buy it with. |
| tools/gen_docs.py | Generates docs/CURRENT/SYSTEM.md from the live code (run: python tools/gen_docs.py); the test suite fails when the committed file differs. |
| tools/google_signin.py | One-time Google sign-in helper run on GitHub: mails the sign-in links whole to the owner (GitHub hides the client's name in the log; when the main key is dead it prints them in two parts to put together without blanks), swaps the pasted address for a long-life key and emails it (never printed in the log). |
| tools/guide_check.py | Guide check: reads a guide paper and returns every fault - a step without its CHECK, a name the code does not hold, a quoted output line the code never prints. |
| tools/l1_trial.py | The L1 renderer trial: the drawn scenes' shapes drawn by our own drawing code and by one candidate library on the same display list, judged by a rule written before any number. |
| tools/listener_proof.py | The listener's proof: does the real model name what was planted in a told story, and leave the story as it is when nothing was? Without --go it asks nobody and only names its price. |
| tools/livesim.py | LIVESIM: the pipeline's real jobs live day by day (26 Dec 2026 to 5 Mar 2027) against a simulated outside world, and every break is written down. No network, no key, Rs 0. |
| tools/livesim_checks.py | What must hold every day of a life of tools/livesim.py, read from the outside: the videos, the messages, the runs and the Sheet as they stand, never the pipeline's own word that all is well. |
| tools/livesim_film.py | Inside a job of tools/livesim.py: the words an offline model answers, handed to the wire with the call, and the ready film that stands for the heavy ffmpeg work. |
| tools/livesim_long.py | The practice life's long stage films: an instant writer, a local drawer and one upright scene. |
| tools/livesim_ready.py | The ready film of tools/livesim.py: where the pipeline cuts, zooms and measures a film with ffmpeg, a small finished file stands in its place, with the cuts of the Short's own plan as its record. |
| tools/livesim_sheet.py | The observer's sheet of one life of tools/livesim.py: the 24 questions an observer asks, answered from what the life left in its folder, never from the pipeline's own word that all is well. |
| tools/livesim_words.py | The words tools/livesim.py's offline models say where whatifs/fakes.py repeats itself: a writer that hears its brief, and what-ifs that do not run dry by the fake's own poverty. |
| tools/livesim_world.py | The outside world of tools/livesim.py: every service the pipeline asks, answered at the wire (requests) from one memory. Nothing here is the pipeline's; nothing here calls out. |
| tools/lock.py | THE EXACT VERSIONS EVERY MACHINE INSTALLS (constraints.txt), made on a fresh machine and proven by listening there. |
| tools/m7_months.py | Job M7: tools/livesim.py lived from 30 December 2026 to 1 April 2027 as lives A, B and C (python tools/m7_months.py A <folder>; M7_SCENE=1, M7_END, M7_BUDGET_S, which needs dill). No network, no key. |
| tools/mem_probe.py | The memory of a run, measured (v12 U1, J 276): the WHOLE process tree of a command every 2 s and the machine's available memory, until the process ends; one json, one line, the command's own exit code. |
| tools/ownwalk.py | THE MONTH'S WALK WITH OUR OWN MOVEMENT. |
| tools/package.py | Package: one command zips what a buyer may have, taken from git, and scans that zip for anything personal or secret. |
| tools/paper_rows.py | The desk's own tool: a long film's script as the rows of tab Stories that storyshort.paper_of reads. |
| tools/perf_atmosphere.py | Render-time comparison of one rehearsal-size episode with ATMOSPHERE_ON true vs false (usage: WI_FAKE=1 WI_SMALL=1 python tools/perf_atmosphere.py). |
| tools/plan_guard.py | Plan Guard: runs on every push; RED when code breaks a locked rule (typed model names, flagged words, duplicate definitions, retired concepts in current docs or prompts). |
| tools/rehearsal.py | Full offline rehearsal: setup -> voices -> tick -> produce -> release -> trends -> learn -> brief with fake models, images and voice; proves every stage connects at zero cost. |
| tools/renew.py | CONSTRAINTS.TXT RENEWS ITSELF ONCE A MONTH (lookahead.yml, job renew): made anew, proven, offered as one pull request, never merged. |
| tools/repair.py | Repair bot: on a crashed job, sends the traceback and the failing file to the model, checks the fixed file with Plan Guard and the offline rehearsal, and opens a pull request. |
| tools/repair_exam.py | The second reader's exam: twenty small repairs of real functions (tests/data/repair_exam.json) put to it, and found, missed and false alarms printed. |
| tools/stage_frames.py | Three standard frames of the stage, drawn and compared with the kept ones, so that a change which alters every picture is red by itself. |
| tools/staircase.py | THE STAIRCASE: how many long films and Shorts a month carries, step upon step, asked of the planner itself (governor.long_kept, costguard.month_counted). |
| tools/sweep.py | Episode-id sweep: runs the whole fake pipeline once per FIXED episode id (the fake pipeline is seeded by the id) and writes one RESULT line per id; every hold, crash or warning class it shows is a fault to trace. |
| tools/told_proof.py | By hand only, paid (about Rs 4, never over Rs 15): does the real chooser name a scene nobody can follow without the film, and is a smeared hand found? |
| tools/tree_seen.py | Tree seen: answers whether a successful Checks run already tested this commit's exact tree, so a commit on main is not tested twice. |
| tools/ugly_film.py | The ugly film of a story as a silent film to watch. |
| tools/voiceear_proof.py | The planted proof of the ear on the narrator (whatifs/voiceear.py), with the real seller and the real listener. |
| tools/who_moved.py | Who moved each second of a painted film, and where its viewers left - read only, no key needed for a script file, Rs 0. |
| tools/yearlife.py | A coarse year of the pipeline with the real commands, a moved clock and stand-ins (WI_FAKE=1), a visit every six hours, no network. |

## 10. Knowledge Palace (`whatifs/org/palace.py`)
- One repository every department reads and writes. Index: tab `Palace_Items` (one row per item; enough to build a playbook in one read). Full bodies:
  founding items resolve from `whatifs/org/seed/`, runtime items live in the Drive folder palace/. Nothing is ever deleted.
- Kinds (11): takeaway, technique, strategy, plan, world_canon, style_rule, policy_rule, tool_fact, audience_insight, failure_lesson, owner_preference. Limits (served first, never dropped silently): policy_rule, owner_preference, failure_lesson and every item holding the owner's words.
- Statuses: proposed, accepted, testing, proven, retired, superseded, expired. Only proven, accepted, testing can reach a prompt (`palace.servable`, the guard that runs before any ranking).
- The write gate (`palace.check`): dated evidence is required, trust is computed from the evidence type, every `applied_in` reference must exist in the code,
  and text that names a retired concept, reads like an instruction to a model or proposes gaming the platform is refused.
- Evidence types and the trust code gives them: owner decision 1.0, own data 0.9, show record 0.9, measured 0.8, official 0.8, build record 0.7, practice 0.6, research digest 0.5, opinion 0.3, model 0.2.
- The owner's words change only by the owner. An item that is retired or superseded sends everything derived from it back for re-validation (`palace._cascade`).
- Expiry: past `review_by` an item leaves every playbook until re-validated; a limit stays served, marked review due, and is reported.
- Playbook (`palace.playbook(dept, stage, topic)`): guard, then lanes (limits, proven, accepted, testing), then relevance, filled under a hard cap of 1800 estimated tokens; limits hold a reserved share of 0.4. Same Palace state = byte-identical text; `playbook_id` is the hash of the text.
- Runs in production: `palace.daily` in the learning job, `palace.maintain` in Setup, contract check `palace_health` on every episode.
- Every wired department run loads its playbook (section 11); the creative runs (D4 write and draft, D5 package, D6 plan) put it INTO their model
  prompts and cite what they applied (v12 B6a). Not yet wired (later batches): the Librarian's merges, outcome scores.

**Founding knowledge** (258 items in `whatifs/org/seed/`; 0 invalid): breakout.json 15, build.json 165, feel.json 15, owner.json 34, platform.json 16, title_habits.json 13.
By kind: audience_insight 15, failure_lesson 7, owner_preference 30, plan 2, policy_rule 12, strategy 53, style_rule 6, takeaway 26, technique 79, tool_fact 28.
**Pinned core** (12 rows of `whatifs/enforce.py:CORE`, served as Palace items of priority 3 while CORE_PIN_ON is TRUE; v12 V4c step 6, owner's item 146): ai_label, not_for_kids, no_reused_or_repetitive, no_reupload_no_delete, c6_no_bait, slop_guard, accuracy_and_sources, his_taste, the_cast, money_caps, the_floor, breakout_test.

**Life cycle** (`palace.MOVES`; a move that is not listed is illegal for everyone)

| from | to | who may make the move |
|---|---|---|
| proposed | accepted | owner, council |
| proposed | retired | owner, council |
| proposed | superseded | owner, council, librarian, build |
| accepted | testing | owner, council, D10 |
| accepted | proven | D10 |
| accepted | retired | owner, council, D10 |
| accepted | expired | clock, librarian |
| accepted | superseded | owner, council, D10, librarian, build |
| testing | accepted | council, D10 |
| testing | proven | D10 |
| testing | retired | owner, council, D10 |
| testing | expired | clock, librarian |
| testing | superseded | owner, council, D10, librarian, build |
| proven | testing | D10 |
| proven | retired | owner, council, D10 |
| proven | expired | clock, librarian |
| proven | superseded | owner, council, D10, librarian, build |
| expired | accepted | owner, council, D10 |
| expired | testing | council, D10 |
| expired | proven | D10 |
| expired | retired | owner, council, D10, librarian |
| expired | superseded | owner, council, D10, librarian, build |
| retired | proposed | anyone |
| retired | testing | D10 |

**Review window and size cap by kind** (days before re-validation, 0 = never; most served items)

| kind | review days | cap |
|---|---|---|
| takeaway | 180 | 400 |
| technique | 120 | 300 |
| strategy | 180 | 80 |
| plan | 45 | 40 |
| world_canon | 0 | 600 |
| style_rule | 180 | 120 |
| policy_rule | 90 | 120 |
| tool_fact | 60 | 150 |
| audience_insight | 120 | 120 |
| failure_lesson | 365 | 200 |
| owner_preference | 0 | 150 |

**Departments** (`whatifs/org/__init__.py`; stage = the stage a playbook is built for when none is named). Stages: ideation, writing, packaging, visual, sound, qa, publishing, growth, finance, ops, planning, research.

| id | department | default stage |
|---|---|---|
| D0 | Owner Office | ops |
| D1 | Strategy & Planning | planning |
| D2 | R&D - Research | research |
| D3 | Review Board | research |
| D4 | Creative - Ideation & Writers' Room | writing |
| D5 | Packaging | packaging |
| D6 | Visual Production | visual |
| D7 | Sound | sound |
| D8 | QA & Enforcement | qa |
| D9 | Publishing & Distribution | publishing |
| D10 | Growth & Learning | growth |
| D11 | Finance | finance |
| D12 | Operations | ops |
| D13 | Audience | qa |
| D14 | Shorts Studio | writing |
| C | The Council | planning |
| L | The Librarian | ops |
| A | The Independent Auditor | qa |

## 11. The organisation: departments, the department contract, memos (`whatifs/org/`)
- Every department run goes through `runner.run` and its 6 steps, always in this order: LOAD -> ACT -> EMIT -> LEARN -> EXECUTE -> REPORT. Each step leaves a receipt that the
  runner builds from what code observed (the playbook it loaded, the ids the Sheet returned, the money and model calls it counted); the receipts are
  chained, stored in tab `Sessions`, and re-computed by the episode gates (`runner.verify`). A department cannot report its own progress.
- LOAD is strict: it raises before any work or money. After ACT nothing is thrown away: the other steps always run and are recorded, the error of ACT
  is re-raised, and a broken step is a BREACH. `runner.work` (existing production steps) records the breach and still returns the result - a paid
  or uploaded result is never lost - and the gates `dept_contract` (before picture money) and `takeaways_written` (before upload) then hold the video.
- Playbook: `brief` mode hands the department's Palace playbook over with the work order; `prompt` mode puts it into the cached layer of the system
  prompt at the one doorway for text calls (`models.ask`) and proves it was there. A run whose playbook never reached the work is a breach.
- Takeaway: every run writes at least one to tab `Takeaways`, built from what the run measured against the department's own earlier runs. A stock
  or empty one is refused (`schemas.check_takeaway`). Only a new finding (a deviation, a failed check, a failure) is proposed to the Palace, as
  `proposed`; it reaches no prompt until it is accepted. A takeaway cannot score itself.
- Memos (tab `Memos`): validated on write (`schemas.check_memo`), read only by their audience (`memos.inbox`), closed only with proof
  (`memos.resolve`), never rewritten while open, never reopened once closed. The id is the hash of type, sender, audience and dedupe key.
- Statuses: open, acknowledged, in_progress, escalated, resolved, rejected (closed: resolved, rejected). Two clocks per memo: acknowledge and resolve. Acknowledging stops only the first.
- The SLA watchdog (`memos.watchdog`, every tick): a memo whose clock ran out climbs department -> Council -> owner, skipping a level that has no
  wired run; the Council holds only the memo types it can decide. The owner hears about a stuck item once, then at most 2 reminders, 3 messages a pass at most.
- EXECUTE: every open ticket of the running department goes to the Execution Engine (`execute.apply`, section 12). With the engine switched off
  (`EXEC_ON`) a ticket is escalated at once with the reason - it is never left as text.

**Departments** (`whatifs/org/registry.py`). Wired = real call sites run it under the runner (checked against the code); pending = the build batch that wires it.

| id | department | rhythm | runs under the runner | playbook | thinking cap (Rs / month) | levers (Settings cells) |
|---|---|---|---|---|---|---|
| D0 | Owner Office | tick | desk (whatifs/org/desk.py) | brief | - | WA_ON, DASH_ON |
| D1 | Strategy & Planning | daily | review (whatifs/cli.py) | brief | - | STANDARD_MAX_LONG_PER_MONTH, PUBLISH_DAYS, VIDEOS_PER_MONTH_EST, FORMAT_SHARE_F1, FORMAT_SHARE_F2, FORMAT_SHARE_F3, THINK_BOOST_VARIANTS, SHORTS_PER_WEEK, SHORTS_PER_MONTH, MOVING_SHARE_LONG, DEEP_TRIAL_ON, CASEFILES_ON, DRAWN_SHARE_PCT, EXPLORE_ROUNDS_WEEK, DEPT_LINE_N, DEPT_LINE_HIST_MIN, DEPT_LINE_BAND_PCT |
| D2 | R&D - Research | daily | daily (whatifs/cli.py), weekly (whatifs/cli.py), observe (whatifs/cli.py), brief (whatifs/cli.py), trends (whatifs/cli.py) | brief | 300 | RESEARCH_ON, IDEA_MIN_VIEWS, RESEARCH_PER_WEEK, ASPECT_STALE_DAYS, OBS_CAP_INR, OBS_PAIRS_PER_WEEK, OBS_HIT_MULT, OBS_ALPHA |
| D3 | Review Board | weekly | assess (whatifs/cli.py) | brief | 120 | BOARD_MIN_EVIDENCE |
| D4 | Creative - Ideation & Writers' Room | episode | write (whatifs/episode.py), draft (whatifs/preview.py) | brief | - | ROOM_MODE, ROOM_V2_DRAFTS, REHOOK_MAX_GAP_SEC, JOKE_EVERY_SEC_LONG, COLD_OPEN_LORE_FREE_SEC, DOCTOR_SHARE_PCT |
| D5 | Packaging | episode | package (whatifs/episode.py), rescue (whatifs/manage.py) | brief | - | PROMISE_BY_SEC |
| D6 | Visual Production | episode | plan (whatifs/episode.py), assets (whatifs/episode.py), render (whatifs/episode.py), drawn (whatifs/episode.py), look_fix (whatifs/episode.py), repair (whatifs/org/repairs.py) | brief | - | ANIM_SHOTS, VISUAL_CHANGE_MAX_S, PARTICLES_ON, LIVING_CHARACTERS_ON, RESTYLE_SHARE_PCT, CAMERA_MOTION, OPENING_FIT, OPENING_ENLARGE_MAX, MOVING_SHARE_MIN_LONG, STOCK_SHARE_MAX_PCT, ACT_MIN_S, PLACE_CHANGES_PER_MIN_MAX, DRAWN_TEXT_MIN_PCT, SHORT_GRADE_ON, LOOK_SIMILAR_MAX |
| D7 | Sound | episode | voice (whatifs/episode.py), short_voice (whatifs/shorts2.py) | brief | - | SOUND_DESIGN_ON, TTS_ENGINE, SHORT_SOUND_BY_S, MAKER_LINE_MAX_WORDS |
| D8 | QA & Enforcement | episode | script_gate (whatifs/episode.py), final_gate (whatifs/episode.py), short_gate (whatifs/shorts2.py), short_file_gate (whatifs/shorts2.py), release_gate (whatifs/release.py) | brief | - | CONTRACT_OFF, BREAKOUT_HARD_BAR, CRITIQUE_MIN, GOLD_PAIRS_PER_CARD, EXAM_PASS_PCT, DRIFT_BAND_SLOP, DRIFT_BAND_SIMILAR, DRIFT_BAND_SOURCED_PCT, DRIFT_BAND_FLOOR_PCT, DRIFT_BAND_VARIETY |
| D9 | Publishing & Distribution | episode | publish (whatifs/episode.py), short_publish (whatifs/release.py) | brief | - | REEL1_DELAY_MIN, NEXT_LINK_ON, IG_TRIAL_REELS_ON, SHORT_THUMB_ON, SHORT_LOCALIZE_ON |
| D10 | Growth & Learning | daily | daily (whatifs/cli.py), promote (whatifs/ladder.py) | brief | - | BRAIN_ON, BRAIN_HOLDOUT, LADDER_WINDOW_DAYS, LADDER_MIN_ENGAGED |
| D11 | Finance | daily | watch (whatifs/cli.py) | brief | - | BUDGET_GUARD_PCT, BREAKOUT_FUND_CAP_INR, AUTO_FIX_PAID_INR, MONTH_RESERVE_INR, AUDIT_EVERY_M, FEATURES_EVERY_D, EXAM_EVERY_D, BUILD_CAPS |
| D12 | Operations | tick | operate (whatifs/org/execute.py) | brief | - | PREFLIGHT_ON |
| D13 | Audience | episode | seat (whatifs/episode.py), probe (whatifs/episode.py), short_seat (whatifs/shorts2.py), floor (whatifs/episode.py), verdict (whatifs/org/verdicts.py), short_look (whatifs/shorts2.py), look (whatifs/episode.py), repair (whatifs/org/repairs.py) | brief | - | NUMBERS_PER_MIN_MAX, GRAPHICS_MAX_LONG, GRAPHICS_FREE_SEC, BREATH_EVERY_S, PLAIN_HARD_PER_MIN_MAX, PLAIN_OPENING_HARD_MAX, PLAIN_HARD_PER_SENTENCE_MAX, SHORT_HOOK_WORDS_MAX, SHORT_HOOK_BY_S, SHORT_NUMBERS_MAX, SHORT_EXPERT_MAX, SHORT_PROMISE_WORDS_MAX, SHORT_TELLS_MAX, INSIDE_MIN_PCT_F1, INSIDE_MIN_PCT_F2, INSIDE_MIN_PCT_F3, LECTURE_MAX_F1, LECTURE_MAX_F2, LECTURE_MAX_F3, ENDING_FREE_S, VIEW_FLOOR_WATCH_S, VIEW_FLOOR_EYE_WAIT_H, VIEW_FLOOR_REFS_MAX, VIEW_FLOOR_DOWNS_MAX, LOOK_BAR_PCT |
| D14 | Shorts Studio | episode | write (whatifs/shorts2.py), make (whatifs/shorts2.py), special (whatifs/cli.py), casefiles (whatifs/cli.py) | brief | - | SHORT_SHARE_S1, SHORT_SHARE_S2, SHORT_SHARE_S3, SHORT_SHARE_A, SHORT_SHARE_B, SHORT_SHARE_C, SHORT_SHARE_D, SHORT_MIN_S, SHORT_MAX_S_S1, SHORT_MAX_S_S2, SHORT_MAX_S_S3, SHORTS_BREAKOUT_X, FOLLOWUP_WITHIN_H, CHALLENGER_SHARE_HOOK, CHALLENGER_SHARE_TITLE, CHALLENGER_SHARE_SHORT |
| C | The Council | weekly | session (whatifs/cli.py) | brief | 150 | ORG_SLA_HOURS, PROMISE_MIN_PCT |
| L | The Librarian | weekly | librarian (whatifs/cli.py) | brief | 40 | PALACE_PLAYBOOK_TOKENS, PALACE_PLAYBOOK_TOKENS_BY_DEPT, PALACE_LIMITS_SHARE, PALACE_REVIEW_DAYS, PALACE_KIND_CAPS |
| A | The Independent Auditor | monthly | audit (whatifs/manage.py) | brief | - | - |

Runs an episode needs before each gate: script: D4 write, D7 voice, D5 package, D6 plan, D13 probe, D13 seat; final: D4 write, D7 voice, D5 package, D6 plan, D13 probe, D13 seat, D8 script_gate, D6 assets, D6 render; short: D14 write, D7 short_voice, D13 short_seat; short_file: D14 write, D7 short_voice, D13 short_seat, D8 short_gate, D14 make; release: D9 short_publish.

**Memo types** (`whatifs/org/schemas.py` TYPES; clocks in hours at urgency P1)

| type | from | to | kind | acknowledge / resolve | closed by | purpose |
|---|---|---|---|---|---|---|
| owner_memo | D0 | any | ask | 1 / 24 | ticket_executed, owner_answer, desk_answered | the owner's words VERBATIM, the interpretation and the departments it affects |
| research_memo | D2 | D3 | ask | 24 / 48 | assessment_memo | a research question, what was found, the dated sources, proposed actions, expected impact, cost and the departments it targets |
| assessment_memo | D3 | C | ask | 168 / 168 | decision_memo | the blind cross-family jury's scores for one memo and its verdict |
| creative_memo | D4, D5, D6, D7 | C | ask | 84 / 84 | decision_memo, assessment_memo | a new idea, an experiment proposal, a joke or hook bank, a world-building proposal |
| performance_memo | D10 | any | inform | 24 / 24 | read_by_all, closed_unread | 48 h / 7 d / 28 d outcomes of a video, changes in technique evidence, breakouts |
| problem_memo | any | any | ask | 2 / 24 | repair_verified, owner_waived, episode_closed, repair_memo | what failed, where, the evidence and the attempt count |
| repair_memo | any | D8 | ask | 24 / 24 | repair_verified, repair_refused | the fix that was applied and the proof that it passed again |
| decision_memo | C | any | inform | 24 / 24 | read_by_all, closed_unread | what changes, why (the memos it cites), the lever class, the tickets and whether the owner must approve |
| ticket | C or any department | any | ask | 24 / 48 | lever_verified, rolled_back, owner_answer | ONE executable change: lever, target, value or diff, acceptance test, rollback |
| build_request | D12 | D12 | ask | 24 / 72 | merged_verified, owner_answer | a code change that no lever can make: the spec, the files, the tests to add and the acceptance |
| takeaway | any | L | record | 0 / 0 | - | one atomic learning from one department run (kept in the Takeaways tab, proposed to the Palace when it is new) |

**Who owns each contract check** (a failed check becomes a problem memo to that department): D0: owner_memos_honoured; D1: appetite_plan, breakout_bar, strategy_live; D2: aspect_map, research, research_cadence; D4: audience_asks, canon_in_brief, cliffhanger, cold_open, depth_frozen, emotion_beat, end_tease, evidence_first, exhibits, format_ending, format_kept, grimm_prototype, hook_lab, idea_evidence, joke_density, no_retired, originality, owners_cut, palace_cited, palace_injected, psyche_tags, retention, send_and_awe, short_psyche, time_ladder, verdict_line, verdict_style; D5: chapters, one_story, thumbnails, titles; D6: aliveness, animation, camera_path, camera_shown, drawn_plan, drawn_shown, impact_map, living_characters, look_variety, moving_share, no_frozen_frames, opening_footage, opening_shown, promise_paid, real_motion, short_moving, short_variety, slop_guard, stock_share, visual_change; D7: designed_voices, makers_line, music_bed, short_bed, short_sound; D8: dept_contract, problem_loop_closed, self_review, short_contract, takeaways_written; D9: compilation_new, compilation_shape, compilation_words, release_sheet; D10: brain_playbook, card_fields, doctor_learned, learning_due, long_cold, topic_ladder; D12: docs_current, lever_verified; D13: film_stranger, look_bar, short_first, short_look, short_open, short_open_move, short_plain, short_scenes, short_shape, short_sights, short_stranger, short_type, viewer_breath, viewer_floor, viewer_inside, viewer_numbers, viewer_plain, viewer_probe, viewer_promise; D14: short_kept, short_story; C: council_held, decisions_executed; L: palace_health.

## 12. The Execution Engine: from a decision to a change that runs (`whatifs/org/levers.py`, `execute.py`)
- A ticket is ONE change: lever class, target, value. The engine compiles it into a typed operation with a registered way to verify and to undo it,
  or refuses it with the reason. The ticket's free text (`acceptance_test`, `rollback`) is for people; code never executes it.
- States (tab `Tickets`, one row per ticket): queued, awaiting_owner (nothing changed yet) -> intent, applied, dispatched, pr_open, merged (a change is under way or waits for its
  proof) -> verified, rolled_back, refused, failed, dry. Tab `Lever_Changes` is the ledger: one appended row per event - `intent` BEFORE the change, `applied` with the
  read-back after it, then `verified` with the proof or `rolled_back` with what was restored. A row is never edited.
- A change is verified only by rows another component wrote AFTER it: a later department run, the check rows of a video made after it, the features
  of later videos, GitHub's own check runs. The engine's read-back is necessary, never enough.
- The tick pass (`execute.engine_tick`, next to the SLA watchdog) reads state, not events: it takes up every new ticket of a wired department at once,
  starts a waiting ticket when its moment is free, settles an apply that a killed job left half done, verifies or rolls back, follows a build to its
  merge, and takes back a change whose ticket a person closed. It records when it last finished (`EXEC_TICK_AT`); check `lever_verified` fails when
  tickets wait and that is more than a day old.
- A setting or an experiment changes BETWEEN videos (no video with status PLANNING / VOICING / VISUALS), and a department has at most one unverified setting or
  experiment at a time - so the checks of one video can be attributed to one change.
- Rollback of a setting is compare-and-swap: the old value returns only if the cell still holds what the engine wrote. A value typed by the owner afterwards wins.
- Windows: a change with no evidence after 14 days (`EXEC_VERIFY_DAYS`) is rolled back; knowledge that 3 complete runs of its department
  were not served is retired again; an arm must be in the features of 2 later long videos. While a ticket waits for its proof its resolve clock
  is the end of that window (`memos.await_proof`, at most 130 days); the engine itself rolls back when it ends.
- A ticket closes as `lever_verified` or `rolled_back` only when the ledger holds that row for it (`memos.resolve`); only the engine may close it that way.
- The owner: a move in the direction that weakens a gate, costs more or changes his plan waits for ONE pre-filled message (Approve / Reject); nothing
  changes before his tap. A change that could neither be verified nor undone is escalated to him at once.

| class | what it changes | how it is applied | verified by | undone by |
|---|---|---|---|---|
| A knowledge | a Palace item (`palace:<key>`) | accepted with the Council's authority; must fit the department's playbook at once | a later complete run of the department was served that version (and cited it, once the department runs in `prompt` mode) | retire it / restore the earlier text |
| B setting | a registered Settings cell | `levers.check` (owner department, type, range, one step), then written between videos | a video made after the change passes the lever's checks (no checks: the next complete run of the department) | compare-and-swap back to the old value |
| C experiment | a trial in the research rulebook (`playbook:<room role>`) | vetted by `playbook.vet`, needs a free trial slot (of 3) | the features of later long videos carry the arm, or the trial was judged on its data | the trial is retired |
| D prompt rule | a Palace rule item (style_rule / policy_rule) | as A; at most 12 rules made by ticket per department | as A | as A |
| E code | the repository (ticket to D12) | a `build_request`, the build workflow, at most 2 re-builds | merged AND every check on the merge commit green | pull request closed; after a merge a revert build the owner merges |

- Automatic merge of a code build (`levers.merge_scope`, switch `EXEC_AUTO_MERGE_ON`): decided on the REAL diff - only new files `tests/test_*.py` (plus the
  regenerated SYSTEM.md), nothing deleted, at least one new test, at most 400 added lines. Anything else gets the owner's Merge / Reject message with the reason.

**The lever table** (`whatifs/org/levers.py`). Range and step are refused, never clamped. Owner = the direction that needs his tap.

| lever (Settings cell) | department | type | range | largest step | needs the owner | judged by |
|---|---|---|---|---|---|---|
| WA_ON | D0 | bool | - | - | always: it is your own channel to the pipeline | the next complete run |
| DASH_ON | D0 | bool | - | - | always: it is your own dashboard | the next complete run |
| STANDARD_MAX_LONG_PER_MONTH | D1 | int | 4 to 8 | 1 | - | the next complete run |
| PUBLISH_DAYS | D1 | days | - | - | always: it changes the plan you set | the next complete run |
| VIDEOS_PER_MONTH_EST | D1 | int | 1 to 8 | 1 | always: it changes the plan you set | the next complete run |
| FORMAT_SHARE_F1 | D1 | int | 0 to 100 | 20 | - | the next complete run |
| FORMAT_SHARE_F2 | D1 | int | 0 to 100 | 20 | - | the next complete run |
| FORMAT_SHARE_F3 | D1 | int | 0 to 100 | 20 | - | the next complete run |
| THINK_BOOST_VARIANTS | D1 | int | 0 to 4 | 2 | - | the next complete run |
| SHORTS_PER_WEEK | D1 | int | 2 to 4 | 1 | - | the next complete run |
| SHORTS_PER_MONTH | D1 | int | 8 to 16 | 2 | - | the next complete run |
| MOVING_SHARE_LONG | D1 | int | 20 to 80 | 10 | - | moving_share |
| DEEP_TRIAL_ON | D1 | bool | - | - | on: it turns one of the month's long videos into a 20-minute trial | the next complete run |
| CASEFILES_ON | D1 | bool | - | - | on: it publishes a long video no gate has judged | the next complete run |
| DRAWN_SHARE_PCT | D1 | int | 0 to 50 | 25 | - | drawn_plan, drawn_shown |
| EXPLORE_ROUNDS_WEEK | D1 | int | 0 to 14 | 2 | - | the next complete run |
| DEPT_LINE_N | D1 | int | 2 to 12 | 1 | up: it weakens a quality gate | the next complete run |
| DEPT_LINE_HIST_MIN | D1 | int | 3 to 20 | 1 | up: it weakens a quality gate | the next complete run |
| DEPT_LINE_BAND_PCT | D1 | int | 2 to 40 | 2 | up: it weakens a quality gate | the next complete run |
| RESEARCH_ON | D2 | bool | - | - | off: it switches off something you rely on | research |
| IDEA_MIN_VIEWS | D2 | int | 5000 to 1e+06 | 50000 | down: it weakens a quality gate | idea_evidence |
| RESEARCH_PER_WEEK | D2 | int | 1 to 8 | 2 | up: it costs more money | research_cadence |
| ASPECT_STALE_DAYS | D2 | int | 14 to 120 | 15 | - | aspect_map |
| OBS_CAP_INR | D2 | int | 0 to 150 | 50 | up: it costs more money | research_cadence |
| OBS_PAIRS_PER_WEEK | D2 | int | 1 to 15 | 2 | up: it costs more money | research_cadence |
| OBS_HIT_MULT | D2 | float | 3 to 20 | 2 | down: it weakens a quality gate | research_cadence |
| OBS_ALPHA | D2 | float | 0.01 to 0.2 | 0.05 | up: it weakens a quality gate | research_cadence |
| BOARD_MIN_EVIDENCE | D3 | int | 3 to 9 | 1 | down: it weakens a quality gate | research_cadence |
| ROOM_MODE | D4 | enum | v2, v1 | - | value v1: v1 is the older writers' room without the blind jury | owners_cut |
| ROOM_V2_DRAFTS | D4 | int | 2 to 5 | 1 | up: it costs more money | owners_cut |
| REHOOK_MAX_GAP_SEC | D4 | int | 30 to 120 | 15 | up: it weakens a quality gate | retention |
| JOKE_EVERY_SEC_LONG | D4 | int | 8 to 60 | 10 | up: it weakens a quality gate | joke_density |
| COLD_OPEN_LORE_FREE_SEC | D4 | int | 10 to 45 | 10 | down: it weakens a quality gate | cold_open |
| DOCTOR_SHARE_PCT | D4 | int | 0 to 100 | 50 | - | the next complete run |
| PROMISE_BY_SEC | D5 | int | 5 to 60 | 10 | up: it weakens a quality gate | promise_paid, viewer_promise |
| ANIM_SHOTS | D6 | int | 2 to 8 | 1 | up: it costs more money | animation, real_motion |
| VISUAL_CHANGE_MAX_S | D6 | float | 2 to 8 | 1 | up: it weakens a quality gate | visual_change |
| PARTICLES_ON | D6 | bool | - | - | off: it weakens a quality gate | aliveness |
| LIVING_CHARACTERS_ON | D6 | bool | - | - | off: it weakens a quality gate | living_characters |
| RESTYLE_SHARE_PCT | D6 | int | 0 to 25 | 5 | - | living_characters |
| CAMERA_MOTION | D6 | enum | dynamic, gentle | - | - | no_frozen_frames |
| OPENING_FIT | D6 | enum | auto, fill, whole | - | - | opening_shown |
| OPENING_ENLARGE_MAX | D6 | float | 1 to 3 | 0.5 | up: it weakens a quality gate | opening_shown |
| MOVING_SHARE_MIN_LONG | D6 | int | 5 to 60 | 5 | down: it weakens a quality gate | moving_share |
| STOCK_SHARE_MAX_PCT | D6 | int | 0 to 20 | 5 | up: it weakens a quality gate | stock_share |
| ACT_MIN_S | D6 | float | 6 to 30 | 2 | - | camera_path |
| PLACE_CHANGES_PER_MIN_MAX | D6 | float | 0.5 to 3 | 0.25 | up: it weakens a quality gate | camera_path |
| DRAWN_TEXT_MIN_PCT | D6 | float | 4 to 8 | 0.5 | down: the smallest text of a drawn scene, in percent of the frame's height | drawn_plan |
| SHORT_GRADE_ON | D6 | bool | - | - | - | short_look, short_moving |
| LOOK_SIMILAR_MAX | D6 | float | 0.3 to 0.95 | 0.1 | up: it weakens a quality gate | look_variety |
| SOUND_DESIGN_ON | D7 | bool | - | - | off: it weakens a quality gate | music_bed |
| TTS_ENGINE | D7 | enum | gemini, kokoro | - | - | designed_voices |
| SHORT_SOUND_BY_S | D7 | float | 0.05 to 0.5 | 0.1 | up: it weakens a quality gate | short_sound |
| MAKER_LINE_MAX_WORDS | D7 | int | 20 to 60 | 5 | up: a longer line of yours makes a longer ending of every film that carries one | makers_line |
| CONTRACT_OFF | D8 | csv | - | - | always: it switches a promised check off | the next complete run |
| BREAKOUT_HARD_BAR | D8 | int | 50 to 95 | 5 | down: it weakens a quality gate | breakout_bar |
| CRITIQUE_MIN | D8 | float | 4 to 9 | 1 | down: it weakens a quality gate | self_review |
| GOLD_PAIRS_PER_CARD | D8 | int | 10 to 100 | 10 | - | the next complete run |
| EXAM_PASS_PCT | D8 | int | 60 to 95 | 5 | down: it weakens a quality gate | the next complete run |
| DRIFT_BAND_SLOP | D8 | int | 2 to 30 | 4 | up: it weakens a quality gate | the next complete run |
| DRIFT_BAND_SIMILAR | D8 | float | 0.02 to 0.2 | 0.03 | up: it weakens a quality gate | the next complete run |
| DRIFT_BAND_SOURCED_PCT | D8 | int | 2 to 20 | 3 | up: it weakens a quality gate | the next complete run |
| DRIFT_BAND_FLOOR_PCT | D8 | int | 5 to 50 | 5 | up: it weakens a quality gate | the next complete run |
| DRIFT_BAND_VARIETY | D8 | int | 0 to 4 | 1 | up: it weakens a quality gate | the next complete run |
| REEL1_DELAY_MIN | D9 | int | 0 to 120 | 30 | - | the next complete run |
| NEXT_LINK_ON | D9 | bool | - | - | - | the next complete run |
| IG_TRIAL_REELS_ON | D9 | bool | - | - | - | release_sheet |
| SHORT_THUMB_ON | D9 | bool | - | - | - | release_sheet |
| SHORT_LOCALIZE_ON | D9 | bool | - | - | - | release_sheet |
| BRAIN_ON | D10 | bool | - | - | off: the channel stops learning from its own videos | the next complete run |
| BRAIN_HOLDOUT | D10 | float | 0.05 to 0.5 | 0.1 | - | the next complete run |
| LADDER_WINDOW_DAYS | D10 | int | 14 to 60 | 7 | - | topic_ladder |
| LADDER_MIN_ENGAGED | D10 | int | 0 to 500 | 50 | - | topic_ladder |
| BUDGET_GUARD_PCT | D11 | int | 50 to 100 | 10 | up: it costs more money | the next complete run |
| BREAKOUT_FUND_CAP_INR | D11 | int | 0 to 3000 | 500 | up: it costs more money | the next complete run |
| AUTO_FIX_PAID_INR | D11 | int | 0 to 100 | 20 | up: it costs more money | the next complete run |
| MONTH_RESERVE_INR | D11 | int | 0 to 1000 | 100 | down: it removes the month's safety reserve | the next complete run |
| AUDIT_EVERY_M | D11 | int | 1 to 2 | 1 | - | the next complete run |
| FEATURES_EVERY_D | D11 | int | 7 to 14 | 7 | - | the next complete run |
| EXAM_EVERY_D | D11 | int | 30 to 60 | 30 | - | the next complete run |
| BUILD_CAPS | D11 | json | 0 to 600 | - | up: a larger cap lets a build use more turns and minutes of the month's build money | the next complete run |
| PREFLIGHT_ON | D12 | bool | - | - | off: paid steps would start without the free health checks | the next complete run |
| NUMBERS_PER_MIN_MAX | D13 | float | 1 to 8 | 1 | up: it weakens a quality gate | viewer_numbers |
| GRAPHICS_MAX_LONG | D13 | int | 0 to 8 | 1 | up: it weakens a quality gate | viewer_numbers |
| GRAPHICS_FREE_SEC | D13 | int | 0 to 180 | 30 | down: it weakens a quality gate | viewer_numbers |
| BREATH_EVERY_S | D13 | int | 15 to 60 | 10 | up: it weakens a quality gate | viewer_breath |
| PLAIN_HARD_PER_MIN_MAX | D13 | float | 1 to 5 | 1 | up: it weakens a quality gate | viewer_plain |
| PLAIN_OPENING_HARD_MAX | D13 | int | 0 to 3 | 1 | up: it weakens a quality gate | viewer_plain |
| PLAIN_HARD_PER_SENTENCE_MAX | D13 | int | 1 to 4 | 1 | up: it weakens a quality gate | viewer_plain |
| SHORT_HOOK_WORDS_MAX | D13 | int | 4 to 20 | 2 | up: it weakens a quality gate | short_open |
| SHORT_HOOK_BY_S | D13 | float | 1.5 to 6 | 1 | up: it weakens a quality gate | short_open |
| SHORT_NUMBERS_MAX | D13 | int | 0 to 4 | 1 | up: it weakens a quality gate | short_plain |
| SHORT_EXPERT_MAX | D13 | int | 0 to 3 | 1 | up: it weakens a quality gate | short_plain |
| SHORT_PROMISE_WORDS_MAX | D13 | int | 2 to 10 | 2 | up: it weakens a quality gate | short_open |
| SHORT_TELLS_MAX | D13 | int | 0 to 2 | 1 | up: it weakens a quality gate | short_plain |
| INSIDE_MIN_PCT_F1 | D13 | int | 20 to 80 | 5 | down: it weakens a quality gate | viewer_inside |
| INSIDE_MIN_PCT_F2 | D13 | int | 20 to 80 | 5 | down: it weakens a quality gate | viewer_inside |
| INSIDE_MIN_PCT_F3 | D13 | int | 20 to 80 | 5 | down: it weakens a quality gate | viewer_inside |
| LECTURE_MAX_F1 | D13 | int | 2 to 8 | 1 | up: it weakens a quality gate | viewer_inside |
| LECTURE_MAX_F2 | D13 | int | 2 to 8 | 1 | up: it weakens a quality gate | viewer_inside |
| LECTURE_MAX_F3 | D13 | int | 2 to 8 | 1 | up: it weakens a quality gate | viewer_inside |
| ENDING_FREE_S | D13 | int | 20 to 90 | 10 | down: it weakens a quality gate | format_ending |
| VIEW_FLOOR_WATCH_S | D13 | int | 30 to 120 | 15 | down: it weakens a quality gate | viewer_floor |
| VIEW_FLOOR_EYE_WAIT_H | D13 | int | 6 to 72 | 6 | down: it weakens a quality gate | viewer_floor |
| VIEW_FLOOR_REFS_MAX | D13 | int | 0 to 3 | 1 | up: more references void more sessions: fewer good films are passed | viewer_floor |
| VIEW_FLOOR_DOWNS_MAX | D13 | int | 0 to 2 | 1 | up: every down-canary adds four answers a good film must get right | viewer_floor |
| LOOK_BAR_PCT | D13 | int | 50 to 90 | 10 | down: it weakens a quality gate | short_look, look_bar |
| SHORT_SHARE_S1 | D14 | int | 0 to 100 | 20 | - | the next complete run |
| SHORT_SHARE_S2 | D14 | int | 0 to 100 | 20 | - | the next complete run |
| SHORT_SHARE_S3 | D14 | int | 0 to 100 | 20 | - | the next complete run |
| SHORT_SHARE_A | D14 | int | 0 to 100 | 20 | - | the next complete run |
| SHORT_SHARE_B | D14 | int | 0 to 100 | 20 | - | the next complete run |
| SHORT_SHARE_C | D14 | int | 0 to 100 | 20 | - | the next complete run |
| SHORT_SHARE_D | D14 | int | 0 to 100 | 20 | - | the next complete run |
| SHORT_MIN_S | D14 | int | 10 to 40 | 5 | down: it weakens a quality gate | short_shape |
| SHORT_MAX_S_S1 | D14 | int | 20 to 60 | 5 | up: it weakens a quality gate | short_shape |
| SHORT_MAX_S_S2 | D14 | int | 20 to 60 | 5 | up: it weakens a quality gate | short_shape |
| SHORT_MAX_S_S3 | D14 | int | 20 to 60 | 5 | up: it weakens a quality gate | short_shape |
| SHORTS_BREAKOUT_X | D14 | float | 2 to 10 | 1 | down: it costs more money | the next complete run |
| FOLLOWUP_WITHIN_H | D14 | int | 24 to 96 | 24 | - | the next complete run |
| CHALLENGER_SHARE_HOOK | D14 | int | 0 to 100 | 50 | - | the next complete run |
| CHALLENGER_SHARE_TITLE | D14 | int | 0 to 100 | 50 | - | the next complete run |
| CHALLENGER_SHARE_SHORT | D14 | int | 0 to 100 | 50 | - | the next complete run |
| ORG_SLA_HOURS | C | json | 0.25 to 720 | - | always: it changes how fast the organisation must act | the next complete run |
| PROMISE_MIN_PCT | C | int | 10 to 90 | 10 | down: it weakens a quality gate | the next complete run |
| PALACE_PLAYBOOK_TOKENS | L | int | 200 to 6000 | 600 | - | palace_health |
| PALACE_PLAYBOOK_TOKENS_BY_DEPT | L | json | 200 to 6000 | - | - | palace_health |
| PALACE_LIMITS_SHARE | L | float | 0.1 to 0.9 | 0.2 | - | palace_health |
| PALACE_REVIEW_DAYS | L | json | 0 to 3650 | - | - | palace_health |
| PALACE_KIND_CAPS | L | json | 1 to 5000 | - | - | palace_health |

## 13. The Council (`whatifs/org/council.py`; check `council_held`)
- It holds only the memo types it can decide: assessment_memo, creative_memo, research_memo; it also hears, through `council.SOURCES`: verdict, arm_book, repair.
- Options are drafted apart by two model families, compiled by the Execution Engine before anyone judges them, judged blind on a fixed checklist
  with a planted canary, in both orders; code decides; a family never carries its own draft. A decision is only ever a ticket the engine can run.
- The checklist: B1 (benefit) Would a first-time viewer notice this change in our next video (see it, hear it or feel it)?; B2 (benefit) Is it likely to move a breakout number (click-through, the share of a video that is watched, shares, returning viewers) more than changing nothing would?; B3 (benefit) Is it different from everything listed under WHAT WE ALREADY DO?; R1 (risk) Would it, as written, break a platform rule (mass-produced or repetitive content, a misleading title or thumbnail, bought views, made-for-kids rules)?; R2 (risk) Would it, as written, break one of THE SHOW'S RULES listed at the top, or state as a fact something that is not true?; R3 (risk) Would it, as written, make our videos more generic, more alike or cheaper-looking?; R4 (risk) Would it, as written, make a first-time viewer understand less on one listen (more numbers, more expert words, or back-story before the promise)?
- What an idea becomes: knowledge -> lever A, canon -> lever A, rule -> lever D, setting -> lever B, trial -> lever C.
- Cells: `COUNCIL_DIVERGE_ON` TRUE, `COUNCIL_EVERY_DAYS` 7, `COUNCIL_MAX_ITEMS` 5, `COUNCIL_MAX_RISK` 2.5, `COUNCIL_MIN_BENEFIT` 6.5, `COUNCIL_ON` TRUE, `COUNCIL_ORDERS` 2, `COUNCIL_OWNER_COST_INR` 250, `COUNCIL_TEST_TOKENS` 240. `COUNCIL_ON` FALSE switches the Council off.


## 14. What a video and a month cost (computed by `whatifs/costguard.py` from the shipped price cells; the live Sheet wins)
Every figure here is worked out for one day, 2027-01-11, whatever day this paper is made. Google's narration has a dated price, in USD a million tokens (sound out, text in): 9 and 0.5 until 2026-12-31, 18 and 1 from 2027-01-01; before that day the narration lines below are half.
### long
| line | count | price (Rs) | Rs |
|---|---|---|---|
| animated scenes of the hero model | 20 s | 4.095 | 81.9 |
| the reference-locked start picture of each animated scene | 4 | 7.839 | 31.36 |
| pictures | 83 | 0.702 | 58.27 |
| stills brought to life: seconds of a clip model of the market | 88 s | 4.095 | 360.36 |
| the thumbnail and its runner-up | 2 | 9.36 | 18.72 |
| the narration, by the second | 1 | 58.5679 | 58.57 |
| the writers' room, the juries and every edit of the script | 1 | 166.0 | 166.0 |
| thinking tokens of the text models | 1 | 40.0 | 40.0 |
| the premise judges, the Immersion Director, the Owner's Cut | 1 | 20.0 | 20.0 |
| the hook lab: ten opening lines and their judge | 1 | 4.0 | 4.0 |
| the psyche tags: one drive for the premise, the title, the thumbnail, the hook and each beat (one call; a second only when a drive led 2 of the last 4) | 1 | 1.0 | 1.0 |
| the Palace playbook inside the creative prompts | 1 | 22.0 | 22.0 |
| the promise line-up: two cheap readers | 1 | 0.5 | 0.5 |
| the judged floor: two strong first-time viewers of two model families watch the opening beside the rejected video's | 1 | 40.0 | 40.0 |
| a stranger who sees only the opening of the finished film, with its sound: one call | 1 | 5.86 | 5.86 |
| the same stranger hears the opening of the voice take before any picture is paid: one call | 1 | 4.39 | 4.39 |
| the look bar: one strong judge answers eight questions about the film's pictures beside the owner's reference sheets | 1 | 13.0 | 13.0 |
| the explaining scenes drawn by code: one writer's call for the video's diagrams | 0.25 | 38.0 | 9.5 |
| the blind judge of the drawn scenes: one look a judged moment | 1.5 | 10.0 | 15.0 |
| the blind judge's second look at a free-written scene: another slot, a planted picture beside it | 0.5 | 10.0 | 5.0 |
| one more ask for citations after a miss (at most one per judged run) | 3 call | 6.0 | 18.0 |
| the clips' own sounds: each second of a moving clip heard once by the video-to-audio model | 108 s | 0.117 | 12.64 |
| a small community line | 1 | 1.5 | 1.5 |
| a small community line | 1 | 1.5 | 1.5 |
| one video | | | 989.07 |
### ladder
| line | count | price (Rs) | Rs |
|---|---|---|---|
| animated scenes of the hero model | 15 s | 4.095 | 61.43 |
| the reference-locked start picture of each animated scene | 3 | 7.839 | 23.52 |
| pictures | 82 | 0.702 | 57.56 |
| stills brought to life: seconds of a clip model of the market | 81 s | 4.095 | 331.7 |
| the thumbnail and its runner-up | 2 | 9.36 | 18.72 |
| the narration, by the second | 1 | 58.5679 | 58.57 |
| the writers' room, the juries and every edit of the script | 1 | 166.0 | 166.0 |
| thinking tokens of the text models | 1 | 40.0 | 40.0 |
| the premise judges, the Immersion Director, the Owner's Cut | 1 | 20.0 | 20.0 |
| the hook lab, run only when the Short's hook has no question and no 'you' (V4's repair C25) | 1 | 4.0 | 4.0 |
| the psyche tags: one drive for the premise, the title, the thumbnail, the hook and each beat (one call; a second only when a drive led 2 of the last 4) | 1 | 1.0 | 1.0 |
| the Palace playbook inside the creative prompts | 1 | 22.0 | 22.0 |
| the promise line-up: two cheap readers | 1 | 0.5 | 0.5 |
| the judged floor: two strong first-time viewers of two model families watch the opening beside the rejected video's | 1 | 40.0 | 40.0 |
| a stranger who sees only the opening of the finished film, with its sound: one call | 1 | 5.86 | 5.86 |
| the same stranger hears the opening of the voice take before any picture is paid: one call | 1 | 4.39 | 4.39 |
| the look bar: one strong judge answers eight questions about the film's pictures beside the owner's reference sheets | 1 | 13.0 | 13.0 |
| the explaining scenes drawn by code: one writer's call for the video's diagrams | 0.25 | 38.0 | 9.5 |
| the blind judge of the drawn scenes: one look a judged moment | 1.5 | 10.0 | 15.0 |
| the blind judge's second look at a free-written scene: another slot, a planted picture beside it | 0.5 | 10.0 | 5.0 |
| one more ask for citations after a miss (at most one per judged run) | 3 call | 6.0 | 18.0 |
| the clips' own sounds: each second of a moving clip heard once by the video-to-audio model | 96 s | 0.117 | 11.23 |
| a small community line | 1 | 1.5 | 1.5 |
| a small community line | 1 | 1.5 | 1.5 |
| one video | | | 929.98 |
### short S1
| line | count | price (Rs) | Rs |
|---|---|---|---|
| the clips of the shots in which a person is seen, bought where the free machine's month does not reach | 45.0 s | 4.095 | 184.27 |
| the picture of each shot and the sheet of each new person, bought where the free machine's month does not reach | 13.0 | 5.8851 | 76.51 |
| the story found and written, and one rewrite | 1 | 66.5777 | 66.58 |
| a second version of the story's weakest lines, and a reader who picks old or new side by side, the old ones he keeps once more the other way round | 1 | 14.1617 | 14.16 |
| a second reader of another maker reads the rewrite before a picture is paid | 1 | 5.8804 | 5.88 |
| can each new picture be drawn at the first try, and a simpler one where not | 1 | 2.1598 | 2.16 |
| is the finished film understood: a stranger's answer set beside the story's own four lines | 1 | 0.4212 | 0.42 |
| a new story as coloured shapes, looked at once before a picture is paid, and one or two pictures told anew where it was not understood | 1 | 6.741 | 6.74 |
| a stranger tells the new story back from its pictures alone, before one is paid | 1 | 0.1228 | 0.12 |
| two questions about a new story's bare idea, before anything else of it is paid | 1 | 0.6154 | 0.62 |
| one judge reads the story and its five openings | 1 | 7.5418 | 7.54 |
| the guide's voice, by the second | 1 | 4.1214 | 4.12 |
| did a stranger see in the first picture what is odd there, in other words than the story's: asked where code finds no match, for at most two pictures | 2 | 0.3042 | 0.61 |
| one look at every picture and at every clip before it goes into the film, and a stranger's at the first picture, at most two; what their second tries leave of it finds where the thing of each shot lies | 24 | 4.16 | 99.84 |
| the film's own cover, after it passed its check: the pictures bought for it, a look at each | 1 | 10.0451 | 10.05 |
| a stranger who sees only the finished film, with its sound: one call (his item 623) | 1 | 4.39 | 4.39 |
| the film judge before the finished Short may go public: at most 3 looks at it, none beside other films | 3 | 2.6813 | 8.04 |
| one video | | | 492.05 |
### short S2
| line | count | price (Rs) | Rs |
|---|---|---|---|
| the clips of the shots in which a person is seen, bought where the free machine's month does not reach | 45.0 s | 4.095 | 184.27 |
| the picture of each shot and the sheet of each new person, bought where the free machine's month does not reach | 13.0 | 5.8851 | 76.51 |
| the story found and written, and one rewrite | 1 | 66.5777 | 66.58 |
| a second version of the story's weakest lines, and a reader who picks old or new side by side, the old ones he keeps once more the other way round | 1 | 14.1617 | 14.16 |
| a second reader of another maker reads the rewrite before a picture is paid | 1 | 5.8804 | 5.88 |
| can each new picture be drawn at the first try, and a simpler one where not | 1 | 2.1598 | 2.16 |
| is the finished film understood: a stranger's answer set beside the story's own four lines | 1 | 0.4212 | 0.42 |
| a new story as coloured shapes, looked at once before a picture is paid, and one or two pictures told anew where it was not understood | 1 | 6.741 | 6.74 |
| a stranger tells the new story back from its pictures alone, before one is paid | 1 | 0.1228 | 0.12 |
| two questions about a new story's bare idea, before anything else of it is paid | 1 | 0.6154 | 0.62 |
| one judge reads the story and its five openings | 1 | 7.5418 | 7.54 |
| the guide's voice, by the second | 1 | 4.1214 | 4.12 |
| did a stranger see in the first picture what is odd there, in other words than the story's: asked where code finds no match, for at most two pictures | 2 | 0.3042 | 0.61 |
| one look at every picture and at every clip before it goes into the film, and a stranger's at the first picture, at most two; what their second tries leave of it finds where the thing of each shot lies | 24 | 4.16 | 99.84 |
| the film's own cover, after it passed its check: the pictures bought for it, a look at each | 1 | 10.0451 | 10.05 |
| a stranger who sees only the finished film, with its sound: one call (his item 623) | 1 | 4.51 | 4.51 |
| the film judge before the finished Short may go public: at most 3 looks at it, none beside other films | 3 | 2.6813 | 8.04 |
| one video | | | 492.17 |
### short S3
| line | count | price (Rs) | Rs |
|---|---|---|---|
| the clips of the shots in which a person is seen, bought where the free machine's month does not reach | 45.0 s | 4.095 | 184.27 |
| the picture of each shot and the sheet of each new person, bought where the free machine's month does not reach | 13.0 | 5.8851 | 76.51 |
| the story found and written, and one rewrite | 1 | 66.5777 | 66.58 |
| a second version of the story's weakest lines, and a reader who picks old or new side by side, the old ones he keeps once more the other way round | 1 | 14.1617 | 14.16 |
| a second reader of another maker reads the rewrite before a picture is paid | 1 | 5.8804 | 5.88 |
| can each new picture be drawn at the first try, and a simpler one where not | 1 | 2.1598 | 2.16 |
| is the finished film understood: a stranger's answer set beside the story's own four lines | 1 | 0.4212 | 0.42 |
| a new story as coloured shapes, looked at once before a picture is paid, and one or two pictures told anew where it was not understood | 1 | 6.741 | 6.74 |
| a stranger tells the new story back from its pictures alone, before one is paid | 1 | 0.1228 | 0.12 |
| two questions about a new story's bare idea, before anything else of it is paid | 1 | 0.6154 | 0.62 |
| one judge reads the story and its five openings | 1 | 7.5418 | 7.54 |
| the guide's voice, by the second | 1 | 4.1214 | 4.12 |
| did a stranger see in the first picture what is odd there, in other words than the story's: asked where code finds no match, for at most two pictures | 2 | 0.3042 | 0.61 |
| one look at every picture and at every clip before it goes into the film, and a stranger's at the first picture, at most two; what their second tries leave of it finds where the thing of each shot lies | 24 | 4.16 | 99.84 |
| the film's own cover, after it passed its check: the pictures bought for it, a look at each | 1 | 10.0451 | 10.05 |
| a stranger who sees only the finished film, with its sound: one call (his item 623) | 1 | 4.39 | 4.39 |
| the film judge before the finished Short may go public: at most 3 looks at it, none beside other films | 3 | 2.6813 | 8.04 |
| one video | | | 492.05 |
### the month at the shipped settings
| line | count | price (Rs) | Rs |
|---|---|---|---|
| long videos | 4 | 989.07 | 3956.28 |
| Shorts (the formats' shares as the month's plan counts them) | 13 | 492.82 | 6406.66 |
| WhatsApp (the most a month can cost; 1000 service messages are free) | | | 100 |
| the comment agent | | | 0 |
| the Observatory (THE OBSERVATORY'S MONTH IS A LINE OF THE ONE TABLE) | | | 89.7 |
| the organisation's own questions (the lines of the organisation's own questions - never part of a video's estimate) | | | 121.99 |
| one month | | | 10674.63 |
| the ceiling (`BUDGET_CEILING_INR`) | | | 6370 |

## 15. What each card asks and what silence does (`whatifs/notify.py`: `NAMES`, `KINDS`, `WAITS`, `DEFAULTS`, `CARD_FALLBACK`)
| Card | Kind | Class | Group | If you do not answer |
|---|---|---|---|---|
| Channel text kept | channel_text | inform | plan | nothing changes; it stays on your dashboard |
| A second cover? | cover_swap | card | needs | nothing changes; it stays on your dashboard |
| Upload by phone | longcold_phone | card | needs | nothing changes; it stays on your dashboard |
| Shorts not shown yet | cold_start | inform | posted | nothing changes; it stays on your dashboard |
| Marked made for kids | kids_flag | alarm | needs | nothing changes; it stays on your dashboard |
| Policy watch | policy | alarm | needs | nothing changes; it stays on your dashboard |
| Uploads locked | risk_lock | alarm | needs | nothing changes; it stays on your dashboard |
| A video is gone | risk_gone | alarm | needs | what the card itself says will happen |
| Uploads kept private | uploads_private | alarm | needs | nothing changes; it stays on your dashboard |
| Monthly budget reached | money_stop | alarm | needs | nothing changes; it stays on your dashboard |
| A part stands still | pipeline_stop | alarm | needs | nothing changes; it stays on your dashboard |
| The watchdog stopped | org_watchdog | alarm | needs | nothing changes; it stays on your dashboard |
| A message was not read | input_unread | alarm | needs | nothing changes; it stays on your dashboard |
| Video held: a check | contract_hold | hold | needs | nothing changes; it stays on your dashboard |
| Video held: first view | floor_hold | hold | needs | nothing changes; it stays on your dashboard |
| Video held: its look | look_hold | hold | needs | nothing changes; it stays on your dashboard |
| Waits for your review | special_review | hold | needs | nothing changes; it stays on your dashboard |
| Video kept private | hd_blocked | hold | needs | nothing changes; it stays on your dashboard |
| Video still on its clock | door_private | hold | needs | nothing changes; it stays on your dashboard |
| Judge not ready yet | judge_void | inform | plan | nothing changes; it stays on your dashboard |
| Shorts wait for a scene | scene_wait | inform | plan | nothing changes; it stays on your dashboard |
| A setting needs your OK | org_lever | hold | needs | what the card itself says will happen |
| YouTube audit form | api_audit | hold | needs | nothing changes; it stays on your dashboard |
| Google's audit answer | api_audit_wait | card | needs | nothing changes; it stays on your dashboard |
| A repair needs you | repair_waiting | card | needs | it waits on your list |
| Apply for monetisation | ypp_tier | hold | needs | nothing changes; it stays on your dashboard |
| Pick the better model | bakeoff | card | needs | nothing changes; it stays on your dashboard |
| A video is taking off | breakout | card | needs | nothing changes; it stays on your dashboard |
| Something expires soon | expiry | card | needs | nothing changes; it stays on your dashboard |
| Replace a Meta key | meta_key_renewal | card | needs | it waits on your list |
| A change is ready | build_ready | card | needs | what the card itself says will happen |
| The next long video | ladder | card | needs | nothing changes; it stays on your dashboard |
| An occasion special | occasion | card | needs | nothing changes; it stays on your dashboard |
| The week's plan | replan | card | needs | nothing changes; it stays on your dashboard |
| Link Shorts to videos | linkpack | card | needs | nothing changes; it stays on your dashboard |
| A hit: link a 2nd film | hit_lead | card | needs | nothing changes; it stays on your dashboard |
| Look into Studio | studio_week | card | needs | nothing changes; it stays on your dashboard |
| A copyright claim? | copyright_claim | card | needs | nothing changes; it stays on your dashboard |
| A model stopped working | model_dead | card | needs | nothing changes; it stays on your dashboard |
| Pick the show's look | style_pick | card | needs | nothing changes; it stays on your dashboard |
| A visual idea | visual_idea | card | needs | nothing changes; it stays on your dashboard |
| Review the new video | creative_review | card | needs | what the card itself says will happen |
| Watch before it posts | floor_eye | card | needs | what the card itself says will happen |
| Your new Short is ready | special_ready | card | needs | what the card itself says will happen |
| Your line for the film | maker_line | card | needs | nothing changes; it stays on your dashboard |
| Your verdict | owner_verdict | card | needs | nothing changes; it stays on your dashboard |
| A department is stuck | org_stuck | card | needs | it waits on your list |
| Pin a comment | pin_comment | card | needs | nothing changes; it stays on your dashboard |
| Pick title + thumbnail | title_pick | card | needs | nothing changes; it stays on your dashboard |
| Pick a Short's title | short_title | card | needs | nothing changes; it stays on your dashboard |
| A script preview | script_preview | card | needs | nothing changes; it stays on your dashboard |
| Character pictures | sheets_review | card | needs | nothing changes; it stays on your dashboard |
| Voice samples | voice_pick | card | needs | nothing changes; it stays on your dashboard |
| Pick the Shorts' voice | voice_trial | card | needs | nothing changes; it stays on your dashboard |
| Before it goes public | prepublic | card | needs | nothing changes; it stays on your dashboard |
| A long film's end screen | end_screen | card | needs | nothing changes; it stays on your dashboard |
| A serious audit finding | audit_p0 | card | needs | nothing changes; it stays on your dashboard |
| Google Drive is full | drive_full | card | needs | nothing changes; it stays on your dashboard |
| A film was changed | film_changed | card | needs | nothing changes; it stays on your dashboard |
| A public fact is wrong | fact_wrong | card | needs | nothing changes; it stays on your dashboard |
| Google Sheet nearly full | sheet_full | card | needs | nothing changes; it stays on your dashboard |
| A backup is not whole | backup_bad | card | needs | nothing changes; it stays on your dashboard |
| A dated duty of yours | duty | card | needs | it waits on your list |
| Shorts are being kept | shorts_kept | card | needs | nothing changes; it stays on your dashboard |
| Budget guard | budget_guard | card | money | nothing changes; it stays on your dashboard |
| Shorts this month | split | card | money | nothing changes; it stays on your dashboard |
| Budget for new voice | voice_budget | card | money | nothing changes; it stays on your dashboard |
| A clip price changed | clip_price | card | money | nothing changes; it stays on your dashboard |
| A balance needs you | recharge | card | money | nothing changes; it stays on your dashboard |
| A price changed | scout_price | card | money | nothing changes; it stays on your dashboard |
| A model is retiring | scout_deprecated | card | plan | nothing changes; it stays on your dashboard |
| A model was switched | model_switch | card | plan | nothing changes; it stays on your dashboard |
| A planned model switch | model_plan | card | plan | nothing changes; it stays on your dashboard |
| A newer model appeared | model_new | card | plan | nothing changes; it stays on your dashboard |
| A model test result | model_upgrade | card | plan | nothing changes; it stays on your dashboard |
| A platform page changed | platform_change | card | plan | nothing changes; it stays on your dashboard |
| The advisor's note | advisor | card | plan | nothing changes; it stays on your dashboard |
| A change to leave or use | feature_b | card | plan | nothing changes; it stays on your dashboard |
| A check could not look | watch_blind | card | plan | nothing changes; it stays on your dashboard |
| A new text model | text_model_new | card | plan | nothing changes; it stays on your dashboard |
| Only a preview model | model_preview_only | card | needs | nothing changes; it stays on your dashboard |
| Model price not known | text_model_price | card | needs | nothing changes; it stays on your dashboard |
| A text model switched | text_model_switch | card | plan | nothing changes; it stays on your dashboard |
| A text model went back | text_model_back | card | plan | nothing changes; it stays on your dashboard |
| Another model answered | model_rerouted | card | plan | nothing changes; it stays on your dashboard |
| A provider setting moved | api_drift | card | plan | nothing changes; it stays on your dashboard |
| Web search stopped | search_lost | card | plan | nothing changes; it stays on your dashboard |
| YouTube quota used up | yt_quota | card | plan | nothing changes; it stays on your dashboard |
| Google sign-in expires | google_testing | card | needs | nothing changes; it stays on your dashboard |
| Google sign-in stopped | google_signin_dead | card | needs | nothing changes; it stays on your dashboard |
| A key has no end date | token_undated | card | needs | nothing changes; it stays on your dashboard |
| A cast voice is gone | voice_gone | card | needs | nothing changes; it stays on your dashboard |
| A new clip model family | clip_family_new | card | plan | nothing changes; it stays on your dashboard |
| A change waits for 1st | build_wait | card | needs | what the card itself says will happen |
| Keep this pace of Shorts | push_end | card | money | nothing changes; it stays on your dashboard |
| The film check needs you | judge_small | card | money | what the card itself says will happen |
| A sum cannot be read | money_cell | card | money | nothing changes; it stays on your dashboard |
| Paused: unreadable cell | paused_bad | card | needs | nothing changes; it stays on your dashboard |
| What this month needs | month_card | card | money | nothing changes; it stays on your dashboard |
| Posting rests for now | posting_rest | card | needs | nothing changes; it stays on your dashboard |
| The plan turns | plan_turn | inform | plan | nothing changes; it stays on your dashboard |
| Half a year: your word | half_year | card | money | nothing changes; it stays on your dashboard |
| Push for more Shorts | push | card | money | nothing changes; it stays on your dashboard |
| New tools wait: money | budget | card | money | nothing changes; it stays on your dashboard |
| Rs 20,000 a month | budget_all | card | money | it waits on your list |
| Your Google credit | google_credit | card | money | it waits on your list |
| Credit on Google's bill | google_proof | card | money | nothing changes; it stays on your dashboard |
| Old video kept private | old_private | card | needs | nothing changes; it stays on your dashboard |
| WhatsApp not in rupees | wa_currency | card | needs | it waits on your list |
| A viewer needs help | viewer_distress | card | needs | nothing changes; it stays on your dashboard |
| Phone is lost | phone_lost | card | needs | it waits on your list |
| Post this film | post_film | card | needs | it waits on your list |