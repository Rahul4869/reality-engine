Job 83, a Task of its own. Continue on branch duet/job83-places (it exists; its base is ready there). Rules: DUET/QUEUE_RULES.md on branch duet/queue-20dec, except its last step: open NO pull request. MODEL Opus. STOP: USD 25 by the Task's own counter, or two hours, whichever comes first; push after each place, so that a stop loses nothing. Ask nobody anything: installing node packages and a browser (Chrome or Chromium) in your own workspace is allowed. Where the text is silent, take the simplest way and write it in the report.

WHY: our long films are drawn by our own code: jointed figures with flat colours and an ink line, in real 3D rooms, any camera angle, no picture bought. The figures are being built elsewhere. YOU build the rooms and the things. The first film needs seven places, the next ones six more. They are judged by eye, beside the best grown-up drawn comedy channels: a viewer of 20 to 35 must not take it for a children's programme.

START: cd whatifs/stage; npm ci --ignore-scripts; node run.mjs scene=look place=kitchen w=1600 h=900 out=/some/dir. That gives nine stills of the kitchen (three lights, three views, the hero on all six spots) without a graphics chip, about 2 s each. LOOK at them. Read place_kitchen.js (its head is the contract every place keeps), look.js, kitchen.js, shapes.js (box, ball, cyl, lathe, tube, sheet, drawTex), ink.js (mat, inked, U).

BUILD
A. stock.js: what several places share, each once, as a function with options (size, colour): door in a frame (opens), window (day, evening, night or rain behind it; opens), table, chair, bed, wardrobe (opens), shelf, counter, lamp, wall clock (hands set by hour and minute), mirror, stairs, plant, lamp post, tree, bench, bin, fence, house front with windows and a balcony, car (three colours), bus. THE BUS is one thing in two parts: the outside (doors that open, a windscreen and side windows one can look through, a flat free place on its back and side for a note) and the inside.
B. things.js: what a hand holds: {root, grip: [x, y, z]}, true to size beside a hand of 0.10 m, a little larger than life where it must be read: pad of yellow paper, pencil, one loose note (text given by options, letters drawn by code, large), small dark-red booklet, slice of cake on a plate (it stands in kitchen.js), plate, fork, spoon, bowl, coffee cup, umbrella (opens), phone (a picture can be put on its glass), suitcase, folded coat, sock, broom, cooking strainer, hand microphone, paper bag, stack of paper, magnet, jam jar, guitar, tuba, ladder.
C. The places, each place_NAME.js, in this order. THE FIRST SEVEN are the first film: all seven stand, whole and pushed, before the eighth is begun. The other six are for the next films; if the stop comes before them, say so and end.
 1 kitchen (carry on place_kitchen.js): the other side of the room: a small table with two worn chairs, a door with a strip of light under it, a framed picture beside it, a round clock over the door; the window by day, evening and in rain; the fridge can be moved across the floor (things.fridge.move(x)).
 2 street: a row of old town houses with windows that open and one balcony, a kerb, lamp posts, a bin, room for the bus and a line of cars; dry and wet.
 3 airport: one bright hall with a belt barrier that folds, and at its side a glass wall with a glass door and a small sign with one person and one plane (drawn by code).
 4 bus: the inside: driver's seat and wheel, mirror, rows of seats with an aisle, back row, steps, lamps passing outside at night (moves with t).
 5 office: desks, a large wall clock with a thin red second hand, a lift with two doors, a printer, a window high above a town.
 6 coffee: a counter with a machine, a large window to a street, a back door.
 7 park: a path with three benches in a row, each far enough from the next that two strangers sit alone, grass, two trees, a bin, houses far behind; people sit on the benches, so two of the six spots are seats; by day.
 8 bedroom: bed, wardrobe, window with a wide night sky, shelf with an alarm clock, ceiling lamp.
 9 hall: narrow, a door, a mirror, coat hooks, stairs going down.
 10 hill: a plain road going up at night, a rail, the glow of a town and of runway lamps far off, wide sky.
 11 square: a round fountain with moving water, a lamp post, house fronts round it; dry and in rain.
 12 canteen: one long table and small ones at the walls, a serving counter.
 13 field: wet grass, a wire fence, a long lit runway, a puddle that mirrors nothing (a flat light shape is enough).
Lamps far off, houses at the back and rain are cheap flat shapes (sheet), never hundreds of solids.

THE LOOK, for every place
- CALMER THAN THE KITCHEN'S CUPBOARDS: people are the strongest colour in the picture. Walls and floors in clear but quiet colours, each place its own, so that one knows it at once. No cherry-red toy world, nothing cute. Measured on the three stills without people (folk=0): mean LAB chroma 12 to 24, chroma over 60 on at most 3 per cent. Bring the kitchen's cupboards into that too.
- A grown-up's flat and town: things a little worn, a crooked picture, a cable, a stain; three or four such small true things a place, not thirty.
- The hero (green jacket, dark hair, 1.8 m) stands out against the wall behind each spot in brightness or colour. No thing cuts through his head or grows out of it in any of the three views.
- Nothing flat grey or empty over more than a third of a picture. No written word anywhere except where an option gives it.
- day, evening and night are three lights, also what is seen through the windows; the fridge light and the moonlight in ink.js lie at fixed places of the kitchen: keep them off elsewhere.

THE LIMIT: a place without people has at most 450 draw calls and 200,000 triangles in any of its views (look.js prints both), because it is drawn 15,000 times without a graphics chip. Spheres and rounded boxes with few segments; what never moves and has one colour may be joined into one mesh.

HOW YOU WORK: per place: build, draw front, left and right in its main light, LOOK at the stills yourself at full size, write down what looks cheap or wrong, mend, look again; at most three rounds a place. Then the other lights, one look. check.mjs (a test first, red on a planted fault): loads every place with a stand-in for the canvas and proves the contract: six spots on free floor, 0.6 m from each other and outside every thing; the three cameras inside the scene with no thing nearer than 0.4 m before the lens; update(t) twice with the same t gives the same; reset() really resets; every open(k) moves something; the limit of triangles.

FILES: whatifs/stage/stock.js, things.js, place_*.js, kitchen.js, check.mjs, and DUET/job83_stills/ (three stills a place, 1600x900 JPEG under 300 KB each, with people on the spots). NOT yours, others work on them: figure*, face*, actions*, people*, player.js, look.js, run.mjs, film.js, ink.js, shapes.js, motion.js; if one of them must change, say in the report which line and why. Nothing outside whatifs/stage and DUET. The same t always gives the same picture: no Math.random, no clock. ASCII and LF only. No story, no name, no title in any file: the repository is public.

NOT IN THIS JOB: people, crowds, animals, the camera's movement.

THE REPORT, DUET/REPORT_JOB_83.md, at most 40 lines: a table (place, draw calls, triangles, mean chroma, share over 60, rounds), what still looks cheap in each place in one honest line, what is missing, what you did not check. Merge nothing. When it is pushed: end.
