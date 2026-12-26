REPORT JOB 86: people behind the actors and animals for the stage (branch duet/job86-crowd, base 979cda3f). No pull request, nothing merged.
FILES: whatifs/stage/people_crowd.js, animals.js, crowd_check.mjs (their check), DUET/job86_stills/ (10 stills, 5 strips of 8, JPEG under 300 KB), paper.js 3 lines.
paper.js (there is no player.js; paper.js is what plays a scene): line 4 `import { stageExtras }`, line 10 `const EX = await stageExtras(P, K, sc)` after the place
  is added, line 51 `EX.frame(s, i, t, c, F)` before the render. A paper without crowd or animals draws as before (tests/test_stageinsert.py passes).
HOW: all people of one crowd() are ONE mesh (colour on the vertices, the ink.js shader through stock.js vcMat), ONE ink hull, ONE shadow mesh drawn in the
  shadow pass only (11 boxes a person). Parts are rigid on 20 bones and moved on the processor each frame; feet go by two-bone reach to where they were put.
MEASURED (renderer, street front view, 1920x1080, SwiftShader): no crowd 172 calls 163,460 triangles; 30 walkers 176 calls 220,614 (+4, +57,154).
  20 people as 3 crowds (stand, phone, walk): +12 calls, +38,461. check count: 30 people 3 calls 56,963 triangles; dog 3 calls 2,506; terrier 2,506;
  cat 2,548; pigeon 724; dog with leash 3,146 (all animals of a scene share one mesh too). Time a picture, street with 20 people vs none, 40 frames
  each, 3 pairs: 0.524 -> 0.600, 0.530 -> 0.608, 0.526 -> 0.562 s (+7 to +15 per cent; limit 25).
CHECK: node crowd_check.mjs -> 11 ok (same t same picture, seed, no two alike also across crowds of one picture, still unless asked + blinks 0.5-2.3 s,
  no foot slides > 12 mm on drawn soles/paws [walk_by, queue, dog walk/run, terrier trot, cat walk], nobody in a thing or another person [8 places],
  no actor's face covered [4 places x 3 views], freeze holds and lets go [crowd and a dog in the air], the limits, no Math.random/clock, ASCII/LF,
  clothes quiet). node crowd_check.mjs selftest -> good build passes, 11 of 11 planted faults caught. Red before: on a git archive of 979cda3f the check
  cannot load people_crowd.js (exit 1). The repo's tests that read the stage (7 files): 153 pass, 1 fails (test_stagecloud, row stands at its
  most) and fails the same on 979cda3f: not touched here.
A SCENE ASKS (on the paper, or on one shot for that shot's camera; names are people of the scene or spots of the place):
  1. "crowd": [{"n": 14, "deed": "walk_by"}, {"n": 6, "deed": "look_at", "target": "nina", "at": 0.6}]
  2. "crowd": [{"n": 10, "deed": "queue", "from": "queue", "to": [3.8, 3.65]}], "animals": [{"animal": "pigeon", "action": "peck", "spot": "front"}]
  3. "animals": [{"animal": "dog", "near": "nina", "action": "sit", "leash": "nina", "wag": 1}, {"animal": "cat", "action": "sleep", "spot": "d"},
     {"animal": "dog", "breed": "terrier", "action": "run", "from": "a", "to": "f"}, {"animal": "dog", "action": "jump", "spot": "b", "t0": 0.6}]
  Deeds: stand, sit (seats of bus and airport), walk_by, queue, look_at, hold_phone, clap, laugh, jump_back, duck, point_at, freeze (at, until).
  Dog: stand, sit, walk, trot, run, jump (catches the ball), bark (barks: [t]), wag, sniff, look_at, shake, freeze. Cat: sit, walk, jump, arch, wash,
  look_at (slow blink), sleep. Pigeon: peck, walk, fly_off. Things: leash (to the actor's right hand), ball, bowl ("animal": "bowl").
STILL CHEAP, one line each:
  - limbs are 6-sided tubes with round ends: elbows and knees read as joints of a jointed doll, and up close the facets show.
  - hair is a shell over the skull: from behind and in three-quarter it reads like a cap or a helmet; the bald ring reads like a band.
  - faces have no lids, no iris colour and no mouth shapes beyond a dark line that opens; fine in the back, thin in a medium shot.
  - the child on the arm is stiff and its arms do not hold on; the stick does not touch the floor at the same point twice in a walk.
  - from behind, crop hair reads as a beanie; a bag on the left hand stays even when the hands clap.
  - dogs: body of two turned halves, legs straight rods; the sitting dog is too upright; the run (gallop) tangles the legs in 2 of 8 pictures.
  - the cat's arch and wash are rough; ears of the dog are small cones; the pigeon's flight is a lift and flap, no glide.
  - walkers appear and vanish at the ends of a free run of floor where something blocks the way (office, airport), not only off the picture.
MISSING / DONE DIFFERENTLY: no push yet (the Task was told to ask the owner before a push to the public repository; work is kept in local commits and a
  bundle); no seats for office, park or canteen (sit works where seats are listed: bus, airport); a scene-level crowd is placed once from the place's
  front view (so nobody jumps at a cut), a shot-level crowd from that shot's camera; look_at and freeze strips show every 3rd and 7th picture, jump
  every 2nd (the deed is longer than 8 pictures); four rounds a part kept (people 4, animals 3).
NOT CHECKED: a whole film drawn by draw.mjs with crowds over many shots; a GPU (only SwiftShader); crowds on stairs or uneven floor; dark night light;
  that the 14 people read as grown-up to a viewer of 20 to 35 (judged by my eye only); tails and ears lag 0.1 s by construction, not measured.
