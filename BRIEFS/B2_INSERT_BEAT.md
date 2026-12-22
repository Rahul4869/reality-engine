# B2 - THE INSERT BEAT (22 Dec 2026; code read at main ad9bcee1)
Evidence words: CHECKED (code or file read by me) / MEASURED (run by me) / SOURCE (a page or note, named) / INFERRED / NOT CHECKED.

## 1. THE ANSWER IN 5 LINES
1. Built: one "drawn moment" in a form-D Short whose story has a distance. The scene's own bought picture is shown plainly, then code paints the distance on its road, floor or water ("1 MILE") while the sentence is said.
2. On screen: b2_samples/CONTACT_SHEET.png and insert_measure_2s.mp4. Of the three kinds I made, MEASURE is good enough to show him. FLOW is second choice. HEAT is a good picture but changes the art style. My eye at 400x711, no top Short beside it on screen (our notes only).
3. Cost: no extra picture, no extra clip. One Gemini Flash look per Short that has an insert: about Rs 1.01 counted, Rs 2.11 at the bound. January, 23 Shorts, if every one had it: Rs 23 to Rs 49. Once: a proof of the look, at most Rs 12.7.
4. Neither judge's version changes, and the stills look never sees the insert (CHECKED, section 7).
5. Biggest unknown: in the samples I set the road's corners BY HAND. Online, Flash must read them off each picture. NOT CHECKED. Nothing merges with the insert switched on before that proof and his eye.

## 2. WHAT THE CODE DOES TODAY (all CHECKED)
- Form D: formats.py:344-347, 12-20 scenes, 45-75 s; its pictures brief SHORT_SCENES_D (443-447) already asks for "the thing itself ... a cutaway or its inside", "figure": false, at least one scene in four.
- So the "inside" kind is already asked for, as a bought picture. What is missing is code that DRAWS on a picture; DESIGN_18DEC.md:65 row 7 promised it ("a still plus code-drawn lines, arrows and counters") and nothing in the Short's path does it.
- A scene is cut into views by shortab.views (321-346) and paced (349-357). Every view after the first has src "same": nothing bought. shorts2.make draws such a view of a still at 1573-1576 through _sight_still (1106-1111).
- The word "insert" exists today only in the stills look: a picture that shows no figure (STILLS_RULE, shorts2.py:1365-1367). It is a verdict word, not a beat.
- The stills look reads only pictures whose src is not "loop" or "same" (shorts2.py:1486).

What the top Shorts do. SOURCE: STEP1_WHAT_WINS/BAR_WATCHED_18DEC.md, watched by another helper in small frames; I did not re-watch them.
| Short | views | second | what is shown |
|---|---|---|---|
| sixequalsthree, quicksand (9_WNQtFkz3U) | 30.0M | 1.7 / 4.5 / 6.9 | cutaway pit 2.8 s / scale diagram 2.4 s / white up-arrows |
| sixequalsthree, rip current (jXH8kEj7Lks) | 17.8M | 1.9 / 16.2 / 39.3 | orange arrows 1.7 s / pool-lane diagram 2.3 s / measure bar "50 FT" |
| MolliKroni3D, super speed (hzKoTQZznos) | 9.4M | 6.9 / 36.5 | sound as arcs 2.8 s / speed counter |
| StickManiaw, titanoboa (GNI6NRZRIes) | 1.65M | 26 / 37.7 | heat vision / dashed "SCHOOL BUS 12 M" |
| StickManiaw, triceratops (0hZsdQiiGtc) | 0.52M | 18.3 / 25.7 | X-ray skull 3.2 s / ruler "9 m" 5 s |
Lengths noted there: 1.7 to 5 s, median 2.8 s. That is the basis for the beat's length.

## 3. REUSE BEFORE BUILD
| Part | Mark | What / why |
|---|---|---|
| Picture under the insert | REUSE | the scene's own bought still; no new purchase |
| Perspective, blending, letters | REUSE | opencv, numpy, pillow, already in requirements.txt:3-5; Anton from fonts/ |
| Look with a time limit | REUSE | the thread pattern of _picture_eye (shorts2.py:1263-1290), models.ask_vision (1070), PICTURE_EYE_LEFT_MIN (1247) |
| Growth curve | REUSE | drawn.ease (drawn.py:453-456) |
| Reading the ground's four corners | BUILD | one prompt and a sanity check. Depth and plane models need a model download on the runner; NOT CHECKED further |
| Painting a line and words on a plane | BUILD | about 100 lines, from b2_samples/SAMPLE_CODE.txt. No ready package searched for beyond opencv: NOT CHECKED |
| True 3D diagrams (Blender) | NOT CHOSEN | not on this machine; runner time NOT CHECKED; a second art style |

## 4. THE CHANGE
b2_samples/WIRE_PROVEN.diff holds the wiring of steps 1-3, run in a scratch copy (section 5). It does NOT hold the look, the painting or the make() hook.

**Step 1 - formats.py (4 places, all in one commit so B3+ and C4 can start beside)**
- After 345: a new line `"inserts": ("measure",),` in row "D". Not inside "pace" (test_s1d_joins.py:53 pins that set).
- After 447: the constant SHORT_INSERT, the writer's words, as in the diff. In short: when ONE sentence of the count is about a distance that can be laid on a road, floor, field or water, give that scene "insert": {"kind": "measure", "words": the distance as the sentence or label writes it, at most three words}; its picture has no person and shows open ground running away from the camera; at most one scene, never first or last; most stories have none.
- After 723: two new lines adding the "insert" field to the JSON for a row that has "inserts".
- 724: SHORT_INSERT appended after SHORT_SCENES_D.
- Beside B3_C4: that design edits 345, 365-371, 431-441, 690, 822-828 and one line after OUTCOME in short_brief (read in its file). No shared line except the neighbour 345/346, and its "stake" field may also touch the JSON at 723. Whoever merges second merges main first.

**Step 2 - whatifs/inserts.py (new)**
- `KINDS = ("measure",)`
- `asked(sc, kinds) -> ({beat, kind, words} | None, why)`: valid only when the kind is allowed, the scene is not first or last, its picture shows no figure (looks.shows_figure), and the words stand in that scene's own sentence or label. So no number appears that the script does not say.
- `eye(img, ep) -> [[x, y] * 4] | None`: ONE Flash look, answers 0-1000: near-left, near-right, far-right, far-left corners of the open ground, or "none". Same time limit and clock rule as the picture eye.
- `quad_ok(q)`: convex, inside the frame, at least 12% of it, near edge longer than far edge. The 12% is my pick from the samples (INFERRED); the proof sets it.
- `clip(img, out, s, ep) -> bool`: opens on a crop punched in 1.25 towards the ground, 4% slow push, the line grows away from the camera in 0.5 s, then the words land. False on ANY failure.
- Paint rules: yellow, never white (lowest channel at most 200), because type_report finds captions by white fill (shortab.py:1073-1097). Words between 0.715 and 0.80 of the height: under the captions, above the badge line (BADGE_LOW 0.80). My sample's words end near 0.816, so the builder moves them up a little.

**Step 3 - shortab.py (lines of ad9bcee1)**
- After 284: read `asked(...)`. 286: the drawn scene never becomes a paid clip, else its later view would be a clip, not a still. 293: the shot carries "insert".
- 321-338, views(): a drawn scene is cut in two, plain picture first (one normal step), the insert for the rest, at least 1.2 s; a scene under 2.4 s keeps today's cut and no insert.

**Step 4 - shorts2.py**
- 1576, the still branch of a "same" view: `if not (s.get("insert") and INS.clip(...)): _sight_still(...)`. This one line is the fallback: any failure gives today's picture, never a hold.
- 1292-1310, _picture_door: add one look to the estimate when a shot has "insert"; when the door is shut, no look and no insert.
- 1613: the insert's start joins the accent list of music_bed, so the knock lands with the line. No new sound file.
- Captions: unchanged; they run over the insert as over any view.

**Step 5** - fakes.py:813: an offline answer for the new look. docs/CURRENT/SYSTEM.md regenerated (a new module; tests/test_docs_current.py:60).
**PRs:** PR 1 = steps 1-5 together; test_v12_b0b.py:233-259 refuses a function without a caller, so the module cannot go first. PR 2, only if his eye likes it = "flow", the same corners with arrows.
Not built: heat, inside (already a bought picture), a counter, more than one insert a Short.

## 5. TESTS
MEASURED in the scratch copy with the wiring only (`tests/test_b2_wire.py`, 3 passed): the brief of D asks and A, B, C do not; `asked` refuses seven bad forms; on the repo's own form-D test script an insert in each of its 10 inner scenes keeps pace_report free of problems, median 1.56-1.61 s, longest view 1.9-3.23 s, and the same 3 paid clips as without it.
MEASURED there too: test_s1d_form, _writer, _plan, _joins and test_update_views, 26 passed, untouched by the wiring. (After that run `asked` was made stricter - no number, no insert - and only the 3 new tests were run again.) The whole suite was NOT run.
To write in PR 1 (tests/test_b2_insert.py), each red without its line of code:
1. test_brief_asks_only_form_d; 2. test_asked_refuses; 3. test_pace_with_an_insert (these three exist in the diff).
4. test_no_extra_buy: costguard's rows equal with and without the insert, apart from the one look.
5. test_bad_quad_is_the_plain_view: void, slow, crossed, tiny or out-of-frame corners all end in _sight_still.
6. test_door_shut_no_look: _picture_door closed = ask_vision not called for the insert.
7. test_paint_is_not_caption: text_height is 0 on a painted frame without captions, and type_report passes with them.
8. test_insert_opens_as_a_cut: scene score over SCENE_T between the plain view and the insert.
9. test_pins_stand: stillsproof.version() and filmjudge.version() equal their values before the change; the stills look's list has no insert.
Existing tests near the change: test_s1d_form.py:7-15, 66-77; test_s1d_joins.py:53, 56; test_s1d_plan.py:64-76; test_s1d_writer.py:38-48; test_s1e_picks.py:133; test_update_views.py:35-52; test_docs_current.py. Before the push: every step of checks.yml locally, tools/rehearsal.py included (it is outside pytest).

## 6. MONEY AND TIME
- One look, counted: (1,520 in x 0.75 + 2,000 out x 3.75) / 1e6 x 117 = Rs 1.01. Token counts INFERRED from stillsproof's constants (IMG_TOK 1120, OUT_TOK 2000). Bound, as _picture_door counts it: (0.75 + 3.75) x 4000 / 1e6 x 117 = Rs 2.11. Prices core.py:573, rupee rate core.py:498.
- December: per Short with an insert Rs 1.01, bound 2.11. Proof of the look: 3 banked stills x 2 passes = 6 looks, about Rs 6, at most Rs 12.7. That is inside the about Rs 15 of room but takes most of it (the Rs 15 is the common brief's figure, INFERRED there).
- January: at most 23 x 2.11 = Rs 49. core.py:573 says the Flash price is listed to rise on 1 Jan 2027; the new price NOT CHECKED.
- A picture-model insert instead would be Rs 5.9 each (USD 0.0503, looks.py:124), Rs 7.0 at the bound, but only if bought as an EXTRA picture; in the scene's own slot it adds nothing.
- Machine time: the sample code took 112 s for 60 frames of "measure" on this laptop with 2 processes (MEASURED). A real insert is 1.2 to 3.2 s, so as written it is minutes, not seconds. The builder paints the plane once and only warps it per frame; target under 60 s on the runner, NOT CHECKED. The repo is public through January, so GitHub minutes cost Rs 0 (item 892).

## 7. WHAT IT COULD BREAK, AND WHAT HOLDS IT
- **"Another figure"**: the stills look cannot see an insert, because it is a "same" view (shorts2.py:1486), and its scene's picture is judged plain, as a figure-free picture is today. CHECKED.
- **Version pins**: stillsproof.version() (58-71) hashes the STILLS_* texts, filmjudge.version() (113-123) its own gates and questions; no line of either is touched. CHECKED by reading; test 9 holds it.
- **Film judge**: it does see the insert's frames. A painted road is the same photo, so I expect no "design changes" (INFERRED; no paid judge run made). Thermal would risk it: its design question counts an art style that changes between shots.
- **Pace count**: painted on the uncropped picture, the scene score is 0.262, under SCENE_T 0.30, so the judge would not count the cut. Punched in 1.25 it is 0.451. MEASURED on the sample. That is why the crop is a rule.
- **Every second moves**: all half seconds of the three sample films move under motion.short_report. MEASURED.
- **Caption check**: under the captions the sample paint reads as 0.0% white text; the captions still read 4.2% (floor 4.0). MEASURED with a stand-in font.
- **Truth**: the number must stand in the script's own sentence. The picture is not to scale and claims no more than the sentence does.
- **A wrong quad that passes quad_ok** gives a skewed line on a live Short, and no judge asks about it. This is the real risk; the proof in section 8 is the guard.
- **His orders**: no quantity changed, no hold added, no raise asked. The Short's length and words are unchanged.

### The samples, honestly
| Frame | Verdict | Why |
|---|---|---|
| insert_measure | show him | reads at once at phone size; the paint keeps the asphalt's grain |
| insert_flow | second choice | round 3; can read as painted road arrows; the film reads better than the still |
| insert_heat | a kind to know, not v1 | convincing thermal look, but changes the style and fits only heat or cold stories |
Three rounds were used. Impact stands in for Anton. "91 F" is an example number. "2 minutes" is only 1 mile at 30 mph; that a tornado moves at 30 mph is NOT CHECKED.

## 8. OPEN FOR FABLE
1. **Kinds in v1?** RECOMMEND measure alone. It is the only one I would show without a caveat, and flow reuses its corners later.
2. **Corners by Flash, or a fixed trapezoid with a stricter picture prompt?** RECOMMEND Flash with the proof: the road and the slope in my two painted samples needed quite different corners. The fixed one costs Rs 0 but will miss on many pictures (INFERRED).
3. **When is the proof paid?** RECOMMEND 1 January's money, unless a December sample run has room under its own cap: Rs 12.7 at most against about Rs 15. Pass = all 6 answers within 5% of the frame of corners set by hand, and the painted frames looked at.
4. **How often?** RECOMMEND at most one a Short and none where no sentence fits. The biggest films use several, but ours already meets the one-in-four explaining share through figure-free pictures.
5. **The wind line of the overpass card (SAMPLE_CARDS_18DEC.md, K12)** says the wind under there "usually blows even faster". SOURCE weather.gov/oun/safety-overpass: wind is generally stronger higher up, and a speed-up under a bridge is only a "might". RECOMMEND the line becomes "higher up, the wind is stronger". My flow frame already says it that way.
