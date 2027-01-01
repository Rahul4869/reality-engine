# OWN MOVE: the pipeline moves its paintings itself (1 January 2027). One contract for everybody who builds a part.
WHY. Bought clips of a video machine were the dearest part of a film and its biggest rework: ordered, looked at, refused, ordered again. From now on NO film may need one. A finished painting is turned into 2 to 4 quick, different, living shots by our own code on a plain processor (4 cores, no GPU). One hand-made film was drawn this way: 492 seconds, 280 shots, 1.76 s a shot, 128 paintings, about 80 machine minutes. Its program lies here: DUET/own/engine_free.py (engine), engine_blink.py, engine_fold.py, engine_facecut.py, and its hand-written plan as the style to learn from: example_shots.py (only numbers: seconds, places, camera, acts, light).
IDEA THAT ENDS REWORK. The model never writes a camera path. It looks ONCE at a page of paintings (the same look that judges them) and gives only: is it usable, where are the heads, mouths, hands, hanging things, water, lights, and WHICH RECIPE from our list tells this moment, on which word it lands. Code turns recipe + places into shots, bounds them, and can never fail: what cannot be done safely is done smaller, then left out; the camera, the light and a second framing always remain. No clip is ever asked for twice.

## The plan of one scene (JSON; both parts meet only here)
{"scene":"s012","pic":"fields/s012.png","pic2":null,"secs":5.2,"tall":false,
 "heads":[{"who":"A","at":[x,y],"r":r,"mouth":[x,y,r]|null,"speaks":[[t0,t1]]}],
 "shots":[{"at":0.0,"cam":[[share,x,y,times,turn,ease],...],"acts":[...],"fx":[...],"hits":[[t,strength]],"rumble":[[t0,t1,amount]],"whip":0,"blink":[t],"to":{"pic":..,"t":..,"dur":..,"how":"ring|side|now","at":[x,y]}|null}]}
Places are shares of the painting's width and height, sizes shares of its width, seconds count from the shot's start ("speaks", "at" from the scene's start). Acts, fx and camera words are exactly those of engine_free.py (bend, draw, frame, paintmove.view).

## Laws (checked by code in BOTH parts; numbers as constants on top of the file)
1. A shot stands 0.7 to 3.2 s; the last of a quiet scene up to 4. Two neighbouring shots of one painting differ plainly: size by 1.35 times or more, or the centre by a quarter of the width.
2. The camera never shows beyond the painting's edge. It never comes so near that one pixel of the screen gets less than 0.55 pixel of the painting before the sharpener.
3. No frame edge cuts a head between brow and chin, or through a hat, crown, hair or beard: whole, or out. Lips never closer than one head's width to another face.
4. No fold: the bend's own size change stays above 0.45 everywhere; an act is made smaller until that holds; under a third of its wish it is left out. Still things (ground, walls, tables, boxes, horizon) do not bend.
5. In every shot somebody acts or something happens that means the moment: a head turns or nods, a hand pulls, hair and cloth blow, a mouth speaks, a blow lands, rain, sparks, a light comes. Never only a slow zoom.
6. A mouth moves only while its own person speaks ("speaks"), never under the narrator. A face larger than a sixth of the picture's height blinks once in 2.5 to 4 s, never on a hit.
7. The deed lands on its word: the word's second is given; hit, flash, ring and sound mark lie on that frame, and the cut comes at most 2 frames before it. "marks" [{"t":..,"kind":"blow|fall|magic|water|door|step"}] goes back to the sound department.
8. Same input, same film: no clock, no unseeded chance. The seed is the scene's name. No recipe twice in a row, no camera direction three times in a row.
9. Upright (1080 x 1920) is staged anew from the same places, never cropped from the wide film.
10. Nobody under 18 near a grown-up's face; no nearing of two faces; nothing flashes more than 3 times a second.
House rules: files LF, ASCII, no new dependency beyond numpy, opencv-python-headless, onnxruntime (already used), torch optional as in the engine; no network in tests; nothing pushed to any branch named desk/ or to main.
