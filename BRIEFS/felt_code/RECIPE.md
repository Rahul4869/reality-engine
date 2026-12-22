# RECIPE: a film like this from Modal credit, for a builder
[EYE] = a pick or order only a looking eye made. That is what the pipeline still cannot do.
The code and all order words lie in code\ beside this file (paths in it are relative to the build folder).

## Chain
1. Table of shots (code/table.py): name, frames, clip, first frame, speed, camera move, caption, altitude. The voice text fixes the times.
2. First pictures. New scene: Ming-Image-0.2-Design, its own default steps, 1152x2048, 3 s each. Same man again, or a change to a picture: Qwen-Image-Edit-2511, 25 steps, cfg 4, 928x1664, 44 s each, reference = one crop of the man (from frost_1).
3. Motion: Cosmos3-Super-Image2Video-4Step, 720x1280, 24 fps, 97 frames, 16 s each on a B200, load 43 s. All clips of a round in ONE start.
4. Look at every clip at 3 frames a second, pick [EYE], cut to the frames used, sharpen only those (Real-ESRGAN, L40S, 0.28 s a frame).
5. Edit in Python (code/film.py): zoom, shake, blur at the cut, rain, snow, hail, captions, altimeter. One clip frame per film frame (24 played at 30 = faster and harder).
6. Voice (code/voice.py): each line is cut out of the bought take, laid at its own second; captions start with the real words. The bed (noise and sines, code/sound2.py) is lowered line by line until the voice is 5 dB over it and 6 dB in the speech band; -14 LUFS.

## Each kind of shot
- OWN LEGS OVER GROUND (opening, last fall): not a video model. Three or four top-down pictures nested in scale + cut-out legs + height(t). Words: "map-like orthophoto, brilliant midday sun". Never name the storm there: it adds a horizon. The storm shadow is a dark front moved over the ground; the cloud wall is a pile of flat ragged layers (standing walls looked like a curtain, 3 tries).
- INSIDE THE BODY: (a) stomach: see the ten seconds. (b) Glass head: edit the man's own picture ("skin, hair and skull lose all colour and become clear grey glass, thin bright rim, inside his brain lit by hundreds of small golden lights"), move it from lit to a darkened copy; code then puts out 46 brain regions one by one, rim first. The living face opens to glass from the crown down in 11 frames: it fits because an edit keeps the framing. (c) Skeleton: X-ray edit of the shock picture, flashed over the first 17 frames while the pose still fits.
- ONE THING KEEPS CHANGING (frost, 5.0 s): first picture dry, last picture = the edit "covered in frost", one 169-frame clip between them (32 s). It stood still near its end, so frame 96 starts a second clip whose last picture is a close-up, eyes iced shut: he shakes, the camera drives in. Stop 20 frames before the end: background and colour jump there. Code adds frost on the lens and drains the colour.
- SOMETHING BREAKS (canopy): make the END picture first, then edit back to the START, then a 57-frame clip between; the next clip starts from the end picture: no seam.
- THE LOOP: strike and snap are one clip between two pictures (whole branch, broken branch), the drop is a second clip from the broken picture; then five frames of the opening, drawn before its own second 0, under a vertical blur. The sound ends at the level it starts with.
- THROWN AT THE LENS: order the opposite (ripped away from the camera), play it backwards at 3.6x, join at the shared first picture to "shoots up at the lens".
- HAIL: the picture model draws golf balls or eggs. Order the man being hit by nothing seen, add the ice by code.
- FACES IN RAIN, FEAR, COLD: a face close-up as first picture, then one violent act after another in words.

## Words that worked
"From the very first frame", "violently", named body parts with verbs (jerks, claws, kicks, darts), what the wind does to hair and cloth, "shoots upward past the lens", "the camera shakes", last line "One continuous shot, no cut, realistic physics."
## Words that failed
Comparisons (golf ball, egg, feather: drawn as such). "Crack" (a literal crack). "Blue lips" (lipstick; code gives the lower lip the tone of the upper). "Rain" alone (falls down). "Collapsed canopy" in a new picture (still open: 3 tries; as an edit it worked). Full gear list in a close-up (whole body appears). A third edit of an edit (colours burn: only the canopy was cut out of it).

## Tries (whole film, new work only)
159 pictures and edits; 60 clips; 25 clips in the film = 2.4 tries a kept clip. 2 shots by own geometry. 5 shots taken over from the ten seconds.
Meter from 6.24 to 13.36: about 0.28 USD a kept clip, pictures, tests and sharpening in it.

## Where my eye decided [EYE]
1. Picture before clip: does it frighten, or does it pose? About 1 in 7 passed.
2. Same man, same gear, round canopy.
3. The one second inside a 4 s clip where it happens (first 0.5 s is often still, the end drifts).
4. What a fault looks like: lipstick, paper splinters, straps that melt, a hand without a thumb.
5. The order of shots so that something reverses at each cut, and where silence goes.
6. Camera and code effects tuned by looking at 10 frames a second, 3 to 5 rounds.
A builder can code: the runs, 2 to 3 seeds a shot, still-frame and motion measures, orange/white/navy colour check, face match to the reference, caption-on-face check, loudness. NOT PROVEN: that any judge model picks 1 to 5 as well as an eye.
