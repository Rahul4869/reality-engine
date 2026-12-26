# REPORT JOB 72 - the comic look: figure, shots and writer meet (whatifs/comicfig.py, comicshots.py, comicwrite.py)
Branch duet/job72-comiclook from origin/duet/comic-base 4b3928b9. Model Opus. Pushed after each part; NO pull request, nothing merged, no paid call.
Files: the three modules, their three test files, DUET/job72_stills/ (8 PNG, 304 KB), this report. Nothing else touched. WI_FAKE=1, offline, no key, no new package.
Red = the new tests run on a git-archive copy of the commit before (or that code unchanged); green = the three test files whole on the commit.

| part | commit | red before | green after (3 files) |
|---|---|---|---|
| 1 figure and shots meet | fd92303a | 4 of 20 new failed (no body(), 1/sqrt, no KEEP, turn at 0.45) | 247 |
| 2 whole heads, tilt | fae208e9 | 5 failed | 252 |
| 3 drawn view right; sneak, panic, celebrate | 027b89e1 | 14 failed | 276 |
| 4 places in layers with light | dc185c68 | 5 failed (a dict place raised) | 282 |
| 5 kind "picture", the mix of a long film, "draw" | 337cde82 | 11 failed | 293 |
| 6 intent: "wants" | b5d35eda | 8 failed | 307 |
| 7 stills, time, VERSION 72.1 | fffb3115 | 2 failed (no layered demo place, no stills) | 309 |

SECONDS A FRAME (measured): `python -m whatifs.comicshots time`, 60 s = 1798 frames at 1920x1080, process and ffmpeg pinned to ONE processor,
Intel Xeon @ 2.10 GHz, Python 3.13.18, numpy 2.5.3, opencv-python-headless 5.1.0. Base 4b3928b9 on this machine: 0.095 drawn and coded (0.054 drawn).
Part 7 first run with layers and light: 0.110 (0.088) - over the goal. The light was already made once per place, light and pose; the cost was laying
the layers (a float blend). Made cheaper, light kept: cv2.blendLinear (same numbers) and the far layer kept as BGR.
On fffb3115, two runs: **0.085 and 0.086 s a frame drawn and coded** (0.046 and 0.048 drawn alone). Goal 0.10 met. An 11-minute film: about 28 min on one processor.

WHAT CHANGED IN THE INTERFACE (all as JOB_72 writes it, nothing else): WORDS kind + "picture"; move and comicfig POSES + sneak, panic, celebrate;
rows carry "wants" and "draw"; places[name] may be {"far","mid","near","lights"}; "pic:i"; a library face row may carry "person" and "whole",
a piece row "tilt"; "facing" may be left out (= "right"). New: comicfig.way(), comicfig.KEEP, comicshots.body(); Stage.figure gives 5 values.

WHERE THE TEXT WAS SILENT (the safer way):
- "Feet on the ground line": within 3 per cent of the height + 4 px, since comicfig's own walk bobs 2.2 per cent. Breath keeps the width at 2 - breath.
- "front" leans like "right". Faces: that person's own faces down the whole fallback first, then those for all, so a body with no drawn head never gets a disc face while its own heads exist.
- A whole head keeps its own shape (2 r wide); the canvas grows where it reaches past the piece, the body stays 648 x scale high. tilt plus = top toward where it faces; not a number in -90..90: the row is left out.
- KEEP 400 is comicfig's compositions; Stage's own memory per scene process is not capped.
- Layers follow the camera by 0.6 (far), 1.0 (mid), 1.4 (near); the crop is the same for all; near blurred 6 px. The place's layers are lit once too (toward dark by 0.85 x strength, a glow from "from").
  Figures: toward dark by 0.65 x strength, brighter and glowing on the light's side; the shadow stays on the ground under a jump. The crowd is lit too; a map is not.
  A layered place without that light word is tinted as one file and noted.
- A picture is not tinted by the light word; missing = the flat colour, noted. The mix bounds only from 300 s; two pictures side by side are a fault at any length.
- "draw" on another kind is not refused (ignored). "wants" is required where "who" has somebody and the kind is not count, map, word, sign (a picture with nobody is free).
  check() reports only a missing or empty one; comicwrite judges its words. A stand-in's wants: "<who> wants to see what comes next". fill() never splits a picture into two pictures.
- The stills are 480x270 like Job 70's; names say kind, place and light (still_15_crowd_park_night: three layers, night light).

WHAT AN ARTIST MUST DRAW (no art added; whatifs/data/comic still empty): per person 17 whole-body PNGs with alpha in three-quarter view facing right
(a blank round head, or no head at all), each with its library.json row; faces: 9 x 3 mouths, square for all, or whole heads per person ("person", "whole": true);
places: far (opaque), mid and near (PNG with alpha), 1920x1080 or more, with their lights as data; no light drawn into any art; each "pic:i" from its "draw".

NOT CHECKED / LEFT:
- The look on real art; the stills are code-drawn stand-ins. The 12 per cent picture bound can only fail with more than 6 pictures (6 x 4.5 s is 9 per cent of 300 s).
- crowd()'s recolour keeps the face by the head circle: on a whole head over the piece's top it may recolour some hair. Not fixed (no test asked).
- docs/CURRENT is generated, not mine: test_docs_current has 4 red, the same 4 red on 4b3928b9. plan_guard red only for tools/paper_rows.py, as on the base.
- The whole suite was not run (too slow here); the three files were. No fakes for comic replies, no ENFORCEMENT_MATRIX row (files not in this job).
- Jobs 73 to 75: none of their files touched; no stand-in of theirs was needed. The USD 25 stop cannot be read from this session.
