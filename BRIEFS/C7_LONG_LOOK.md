# C7 - THE LONG VIDEO'S LOOK: flat 2D, drawn by code, with bought flat back plates where the kit has no picture (22 Dec 2026)
Code read: main ad9bcee1. Evidence words as in 00_COMMON_BRIEF.md. MEASURED on his laptop means: while other test runs held its processor at 100%.

## 1. The answer in 5 lines
1. Built: a small drawing kit (our figure, neighbours, places, props, light, camera, type) plus a scene list the Director fills in for every line; a line whose thing the kit cannot draw gets a bought flat picture as its back, with our figure, light and type still drawn over it by code. No bought clips.
2. On screen: the sample `c7_samples/sun_at_noon_20s.mp4` (20 s, 1080p, silent, Rs 0): 10 shots, 11 picture changes in 20 s (MEASURED), our own figure whose head is the dot and whose curl is the hook of a question mark.
3. Cost: once, about Rs 13 for a 12-picture test. Per long video about Rs 653 (INFERRED, section 6) against Rs 1,108 today (MEASURED): about Rs 455 less each, about Rs 1,820 a month at 4 videos.
4. Would I show it to him: yes, today. It is silent and 20 seconds long: it proves the look, not a whole film and not the voice.
5. Biggest unknown: whether the cheap bought pictures come back in this flat style beside the drawn ones. NOT CHECKED; the Rs 13 test answers it before the road is wired. Second: the drawing speed on GitHub's machine, NOT CHECKED (free to measure).

## 1b. The sample, judged honestly
- Topic: "What if the Sun vanished at noon?" (whatifs/seedbook.json rank 1, CHECKED). Beats: our figure pulls the Sun's light cord; the street at 12:00 knows nothing; a warm sip; the Sun with a tag 8 MINUTES OLD; the last light crossing with a counter; lunch; the clock; 12:08:20, lights out; eyes in the dark; the town lights up, large type THIS IS NOON.
- Four rounds of looking at frames were used. Fixed on the way: the Sun read as cheese, type over windows, close-ups cropped, an empty street, stars drawn over houses, render time.
- Beside Hypo Room (KOHG4Ik5Hdk; I saw 12 small stills of it, NOT its motion or sound): INFERRED from those stills, ours is richer in the figure's face and body, light (one town, day and night), depth and texture. Theirs is stronger in the number of DIFFERENT places (bedroom, cave, classroom, map, checklist in one minute); ours shows one street in 6 of 10 shots. Theirs has a voice and a joke in the words; ours is silent.
- Weak spots I still see: a lamp post passes close behind the figure's head at about 3.5 s; the clock shot is plain; the first second moves little before the pull; soft paper grain makes the file 42 MB (a 6 MB copy for his phone is beside it).
- Fonts in the sample are Windows' own (Impact, Segoe UI Black). The pipeline must use Anton and Inter Bold, which it already fetches (.github/workflows/pipeline.yml, step Tools, CHECKED); the type will look slightly different.
- Code only reached the bar for THIS topic because its places were drawn by hand for it (about 60 KB of script, two files). A whole film on any topic needs the back plates of section 4: about 60 stills at Rs 0.702 = Rs 42.

## 2. What the code does today
- The desk's premise holds: no flat look exists on main. CHECKED: whatifs/anim.py:6-18 knows toybox_noir, photoreal, illustrated; an unknown name falls back to toybox_noir (anim.py:20-27); the default is toybox_noir (core.py:931).
- A long video today: felt-and-clay puppet diorama stills in a dark cinematic light, moved by code, plus 4 animated 5-second scenes and about 88 s of AI-moved stills. CHECKED in code, MEASURED in the estimate; no finished film was watched by me.
- Correction: "a new picture every 8-9 seconds" is only roughly right. The estimate buys 83 stills and 4 scenes for 540 s = one per about 6 s (INFERRED arithmetic), and each still is re-framed at least every 2.6 s in the opening 45 s and 3.2 s after (core.py:783-785, 613; shotplan.py:6-20, CHECKED). What is missing is new PLACES and a moving figure, not cuts.
- The road (CHECKED): episode.py:194 `_stage_plan` -> room.py:870 `plan_shots` (prompt prompts.py:150-169) -> room.py:904 `normalise_shots` (types still, living, kling, stock, graphic) -> episode.py:360 `anchor_shots` -> episode.py:401 `_assets` -> episode.py:573 `_render`, one line at a time, in one process. preprod.py only runs the writers' room early; it makes no picture.
- THE LEAK (CHECKED): media.py `still()` adds the words of ART_STYLE and of STYLE_LOCK to every picture it buys, and Shorts that are not form D buy through it (shorts2.py:1547 `still = MD.still`). A fourth ART_STYLE value would paint his realistic 3D Shorts flat. So the look must NOT be an ART_STYLE value.
- Checks that would hold a film without bought clips (CHECKED): contract.py:414 `p_animation` (needs ANIM_MIN_SEC 20 s of clips), contract.py:904 `p_moving_share` (floor 20% model-made motion). governor.py:567 `moving_floor` makes every estimate buy the living seconds.
- The pattern to copy exists: drawn.py + scenes.py (a closed scene language filled in by the writer, verified by code against the script's own words, drawn by code, judged blind) and `render.drawn_segment` (render.py:427).

## 3. Reuse before build (item 833; 3 web searches and 2 pages read, 22 Dec)
| Piece | What was found | Verdict |
|---|---|---|
| skia-python (drawing) | 144.1 on PyPI, BSD (SOURCE pypi.org/pypi/skia-python/json; its release date was not on the part read). Our own trial tool already knows it (tools/l1_trial.py) and checks.yml:67 installs `skia-python>=144,<145` on GitHub's machine | REUSE. One added package. Its page says Linux needs OpenGL, libEGL and fontconfig; whether the runner has them: NOT CHECKED |
| drawn.py, scenes.py, `_pipe`, fonts | in the repo | REUSE: the language, the verification, the encoder |
| Remotion (Node) | free for individuals and up to 3 people, own licence, not open source (SOURCE remotion.dev/docs/license) | No: needs a browser render, and it is a stage, not a rig or a figure |
| Rive, Lottie | players for art made in their editors | No: somebody must draw every scene by hand first |
| Motion Canvas, Manim, DragonBones, Spine | the searches returned nothing usable on licence or last release | NOT CHECKED; none is known to me as a kit that turns a script line into a scene |
| Open Peeps | CC0 figures (SOURCE openpeeps.com) | No: everyone's figure; ours must be our own |
| Microsoft Fluent emoji (objects as vector art) | MIT (SOURCE its GitHub page); that it holds flat SVG files was not on the page read | LATER: a free cupboard of props, drawn by skia's SVG reader (present, CHECKED). Risk: looks like emoji. Judge by eye first |
No maintained, licensed kit found that beats the 60 KB we now have (within these 3 searches). BUILD: the figure, the places, the glue.

## 4. The change
RECOMMENDED: BOTH, led by the kit. Kit alone fails on "any topic"; bought stills alone give a slideshow with a figure that changes from picture to picture. The kit owns everything that must stay the same and move (figure, faces, light, type, numbers, camera); a bought plate supplies only an empty place or a thing.

### The rule that makes the picture show the line, for any topic
Every picture names its `thing`: the word of the line that the viewer must see. Code checks that the word is in the line, then:
1. the kit has it (place, prop or diagram): drawn; 2. else a plate is bought: "<thing>, <where>, flat vector illustration, no people, no text" + our palette words; 3. a plate the eye refuses twice: the line's own words in large type over the last place, with the figure reacting. Never an unrelated kit street under a line about glaciers.
The figure is never in a bought picture (it would change); it is drawn over the plate, lit by the same light value.

### Three topics on file (the lines are my examples; topics CHECKED in seedbook.json)
| Topic | Drawn by the kit, Rs 0 | Bought plate, Rs 0.702 each |
|---|---|---|
| Rank 1, the Sun vanishes at noon | street, sky and clock by light value 0 to 1; last light crossing; thermometer falling (chip + bar); kitchen at night, breath fog; neighbours at a fire | the sea freezing from the top; a forest gone grey; a vent on the ocean floor; steam at a power plant in Iceland |
| Rank 28, the ocean at your beach drains in an hour | beach with a `water` value 1 to 0 so the line of the sea really runs away; tipping boat; figure walking out; depth counter; map card | the bare shelf with fish; a shipwreck; the edge of the deep trench; a harbour lying in mud |
| Rank 30, your body at 10 times gravity | room with desk; figure with `weight` 1 to 10 (body squashes, arm will not lift, cheeks sag); mug sinking; 70 kg -> 700 kg; colour draining out of the whole frame | the heart and vessels as a diagram back; a crushed car; a bridge giving way |
Share: about 107 of 177 pictures from the kit and 60 plates used about 70 times (INFERRED, not counted on a real script). PR B prints the true split on a rehearsal script before any money.

### Pace
First 60 s: a change every 2.0 to 2.5 s (about 27 pictures). After: every 3 to 3.5 s (about 150), with a hold of up to 5 s where the script lands a turn. Changes stay under the overload rule of contract.py:338 (5 or more in 2 s). A new place at every chapter turn; people in rooms, not lessons (SOURCE NOTES/STEP1_WHAT_WINS/BAR_MOST_REPLAYED_18DEC.md).

### Files, in build order
**PR A - the kit, switched off (no behaviour changes).**
- requirements.txt: `skia-python>=144,<145`. pipeline.yml produce job: `libegl1 libgl1` in the `extra:` list of the ffmpeg step, if the runner test shows they are missing.
- core.py DEFAULTS: `LONG_LOOK` "old" ("flat2d" = this look; long videos only), `FLAT_PLATES_MAX` 60, `FLAT_PIECE_SEC_FIRST` 2.4 and `FLAT_PIECE_SEC` 3.3 (basis: Hypo Room's 28 changes in 60 s, SOURCE TOP2 note; the sample's 11 in 20 s).
- new whatifs/flatkit.py: the sample's kit moved over; fonts through `media.font`. Adds places room, kitchen, beach, lab, map, space, inside-body, blank stage; props about 30; values `light`, `water`, `weight`, `cold`.
- new whatifs/flat2d.py:
  - `on(ep=None, fmt=None) -> bool`: LONG_LOOK is flat2d, ep is not a Short ("SH..."), format is F1 or F3.
  - `rules() -> str`: the closed vocabulary, printed from flatkit's own tables so the two never drift.
  - `clean(scene, line) -> dict`: {thing, place | plate, who, pose, face, props, camera, chip, big, values}; anything unknown is dropped, chip numbers must be in the line (scenes.py's `_nums` rule), at most 5 words of big type.
  - `normalise(shots, units) -> shots`: 1 to 3 pictures a line by the pace; no place more than twice running; type "flat".
  - `frame(scene, img, t, dur) -> array` and `segment(scene, img, path, nf, start, total)` through `render._pipe`.
  - `render_all(jobs, workers) -> {key: path}`: a process pool, since flat pieces do not depend on each other.
  - `flatkit` is imported inside functions only (jobs with a hand-written pip line must still import: tests/test_job_imports.py).
**PR B - the road, still switched off.**
- media.py `still(..., look=None)`: when given it REPLACES the lighting directive, STYLE_LOCK and the ART_STYLE words. None = byte for byte as today.
- prompts.py: `FLAT_DIRECTOR` beside DIRECTOR (150). room.py:870 `plan_shots`: that prompt when on; room.py:904 `normalise_shots`: `return flat2d.normalise(...)` as its first line when on (so no kling, living or look words).
- episode.py:941: no Short's footage passed when on (it is realistic 3D). episode.py:401 `_assets`: pictures only for shots with a plate, bought with `look=`; one eye look per sheet of 12 plates ("does each show its thing; any person or text"), one re-make.
- episode.py `_render`: before the line loop `render_all`; in `draw()` a branch before the "graphic" one (679) that takes the finished piece; no atmosphere, reaction or show overlay on flat pieces, only the subscribe chip.
- render.py `_enc_args` and `_pipe`: `grade=True`; flat passes False (today's vignette and noise would come twice).
- governor.py:567 `moving_floor`: {on: False, living_s: 0} when on. costguard.py `lines("long")`: k = 0, living = 0, stills = FLAT_PLATES_MAX, plus lines `flat_plan` and `flat_eye`.
- contract.py: `p_animation`, `p_motion`, `p_moving_share` answer NA "every picture is drawn moving" when on, and a NEW `p_flat` measures the finished file instead: a change at least every 2.6 s on average in the first minute, no picture frozen over 1 s, every line's thing shown. org/look.py: the look bar gets reference sheets cut from the approved flat sample.
**PR C - the switch**: LONG_LOOK default "flat2d", after his eye and the plates test. One line, one line back.

## 5. Tests
New, tests/test_flat2d.py (all offline, Rs 0):
- `test_a_short_never_gets_the_flat_look`: with LONG_LOOK flat2d, the words sent for a Short's picture are the same bytes as with "old". Red if ART_STYLE or a shared path is used.
- `test_every_line_shows_its_thing`: 3 scripts (ranks 1, 28, 30); red when a line's thing is neither in the kit nor in its plate's words.
- `test_no_number_the_script_does_not_say`; `test_unknown_words_are_dropped_not_drawn`.
- `test_same_scene_same_bytes`: a frame drawn twice, and in another process.
- `test_pace`: average at most 2.6 s in minute one, never 5 changes in 2 s.
- `test_old_look_is_untouched`: LONG_LOOK "old" gives the same estimate (his Rs 1,108.10 case) and the same shot list.
- `test_missing_skia_stops_before_money`: import fails -> the episode is held at plan with its reason, never made in the old look in silence.
- `test_no_clip_is_estimated_or_bought`: with the look on, no living or hero clip in the estimate or the cost log.
Existing tests that move (CHECKED by search):
- tests/test_v12_drawn.py:582 forbids the word skia anywhere in whatifs/. It must allow flatkit.py only. This is a rule of ours being changed: section 8, 1.
- tests/test_duet_resil_pins.py:42 wants an upper bound on each requirement (met). tests/test_v12_motion.py (33 mentions), test_v12_strategy.py, test_v12_v4c_1.py pin moving_floor, moving_plan, moving_share: green while the cell is "old". checks.yml:67 then installs skia twice; the unit-test line needs it as well. tools/rehearsal.py runs a whole episode: one more pass with the look on.

## 6. Money and time
Today, MEASURED with the repo's own estimate offline, his Sheet cells as on file from 18 Dec, before his Rs 20,000 tap: Rs 1,108.10, the figure of DUET/REPORT_JOB_45.md:59.
| Line (whatifs/costguard.py 403 on) | Today Rs | Flat Rs | Price at |
|---|---|---|---|
| stills brought to life, 88 s | 360.36 | 0 | clip market row |
| 4 animated scenes + start frames | 81.90 + 31.36 | 0 | core.py:937 for the frames |
| the clips' own sound | 12.64 | 0 | |
| stills: 83, then 60 plates | 58.27 | 42.12 | USD 0.003 a megapixel x 2 x 117 = Rs 0.702 (core.py:498-499, media.py:181-184) |
| eye on plates, 5 looks at the bound | 0 | 21.06 | January Flash price, core.py:574-575 |
| the Director's longer list, about 20,000 tokens out, 12,000 in | 0 | 26.20 | core.py:503 |
| everything else (voice 151.63, writing 166, thinking 40, judges, thumbnail) | 563.57 | 563.57 | |
| **Total** | **1,108.10** | **652.95** | INFERRED |
- Of today's Rs 1,108, Rs 544.53 is pictures, motion and clip sound; that is the only part this look touches.
- If the cheap plates fail his eye and 12 key ones come from Google's image model (Rs 7.84 each, core.py:937): about Rs 94 more, still about Rs 361 below today.
- Not in the total: the new long-video judge of C1 (its paper says Rs 135 a film).
- December: the plates test only, 12 x 0.702 = Rs 8.42 plus one eye look (Rs 2 to 4): about Rs 13. No flat long video is made in December by this plan. January: 4 videos x Rs 653 = Rs 2,612 against Rs 4,432.
- Drawing time, MEASURED here: the 20 s sample took 311 s on 5 processes; a frame costs 1.32 s of processor on average (0.55 the clock, 1.96 the lights-out street) against 0.88 s for today's moved still. So a 540 s film = 16,200 frames = about 5.9 processor-hours, about 1.5 hours on 4 cores (INFERRED at this laptop's loaded speed, without the encoder).
- The finish stage has 120 minutes (core.py:595) inside a job of 340 (pipeline.yml:117); the 30 clip minutes fall free. That is tight, not safe. FIRST STEP of PR A: run the sample on GitHub's machine and read the time. Above 0.4 s a frame across all cores (108 min), more layers are kept instead of redrawn, or the finish stage gets the clip minutes. Cores of the runner: NOT CHECKED; they may be fewer once the repo is private again.

## 7. What it could break, and how it is held
- Shorts: own cell, own module, `look=` never passed by shorts2.py; the byte test above.
- His eye first: the sample goes to him on 22 Dec with a top long video of the niche beside it; stated hour 23 Dec 09:00 IST. Unanswered: PR A and PR B go on (Rs 0, switched off). PR C waits for the plates test and a 20 s sample with the real voice and fonts, sent to him with its own hour.
- A machine without skia: held before money is spent, told to him; never the look he rejected in silence.
- Sameness from video to video (his taste, and YouTube's rule on mass-produced content): per topic its own palette turn, at least 40 new plates, no more than 2 kit places shared with the video before. INFERRED as enough; the C1 judge should ask it.
- Two looks in one film: the Short's 3D footage and the talking cast stay out of flat films (questions 3, 4).
- Money plan: the estimate goes down, no cell of his is raised; the freed rupees stay in the month's split. Quantity unchanged: 4 long videos.
- The figure is ours; no figure, room, words or layout of Hypo Room is used (items 673, 674).

## 8. OPEN FOR FABLE
1. May the product depend on skia-python? Our own test says never. RECOMMEND yes, for flatkit.py only: BSD, already on our checks machine, and none of the packages in requirements.txt gave me this look (I did not build the same frame in Pillow to prove it: NOT CHECKED).
2. The figure as the long videos' face (question-mark curl, yellow coat). RECOMMEND it, long videos only; Shorts keep their own figure. His eye decides.
3. A long video about a promoted Short opens on that Short's 3D footage today. RECOMMEND leaving it out of flat films: the first frame would promise another film.
4. The trial format (F2, 20% share, core.py:1439) needs its four cast members drawn flat. RECOMMEND F1 and F3 only for the first four films; the cast as neighbours in robes later.
5. Plates from the cheap model or Google's? RECOMMEND the Rs 13 test of the cheap one first, 12 plates for ranks 1, 28 and 30 set under our figure, looked at as pictures before PR B is merged.
6. `p_moving_share` (20% bought motion) was made for the old look. RECOMMEND the measured `p_flat` in its place for flat films; if the old floor stays, the look pays for clips it does not show.
