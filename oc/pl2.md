You are a careful three.js set designer and programmer working alone in this repository. Nobody can answer questions: decide, do it, finish. Do not commit, do not push, do not touch .github. ASCII only, LF line ends. Do not reformat, rename or tidy anything else. Never weaken or delete a test to get green.

THE JOB: our cartoon stage (whatifs/stage) draws story films for grown-ups: flat strong colours, ink lines, two-tone shade, no textures from outside. It has fourteen sets (place_*.js). Build TWO NEW SETS, each as whatifs/stage/place_NAME.js, in exactly the same style and by the same contract.

READ FIRST, whole: whatifs/stage/place_kitchen.js (its head is the contract), place_coffee.js, place_office.js, place_airport.js, stock.js (door, table, chair, lamp, plant, viewTex, Kit: use these before you build anything), ink.js (U, mat), shapes.js, law.js. Then tests/test_stageplaces.py and tools/stage_places.mjs.

EACH SET
1. At first glance everybody knows where they are: three or four BIG telling shapes, not many small ones. No words, no letters, no brand anywhere.
2. The colours: one ruling wall colour the other sets do not have yet, one warm accent, people in green, yellow, white and blue must stand out before it. Never beige, never pale all over.
3. Six spots, each on free floor, at least 0.6 m apart from each other and from any thing, inside the walls, seen from the front view; two of them side by side in the middle, 1.0 to 1.3 m apart, for two people talking. Where a seat is the point of the place (sofa, bed edge, table), one or two spots carry a seat the way place_bus.js or place_kitchen.js do it, and stand clear of the furniture otherwise.
4. Views front, left, right: from each the whole room reads and nothing stands before the lens. Lights day, evening, night, each clearly different (evening warm lamps, night blue with one warm pool), by lights() of stock.js as the other sets do. Weather only where there is a window or it is outside.
5. things: what a hand can open or work (a door, a drawer, a till, a tap). put: at least two tops where a thing can lie. walls: at least two free places for a note (inside sets). inside: the inside box, as place_coffee.js. reset() and update(t) as in the others: the same t gives the same picture.
6. A small true life: something that moves a little by update(t) (a screen that glows, steam, a clock hand, curtains).

THEN ENTER THEM: run "node tools/stage_places.mjs" (writes whatifs/stage/places.json; npm ci --ignore-scripts in whatifs/stage first if three is missing); whatifs/stagesound.py ROOM (the nearest existing sound); whatifs/stagerows.py LIFE where other people belong there (how many stand, sit or walk by in day, evening, night; none where the place is private). Look at both with your own eyes if you can: cd whatifs/stage; node run.mjs scene=look place=NAME light=day view=front w=1280 h=720 out=/tmp/x limit=200 ; also evening and night, left and right. Mend what looks empty, floats, is cut by a wall or hides a spot.
RUN: python -m pytest -q tests/test_stageplaces.py tests/test_stagecrowd_26dec.py tests/test_talkstage_27dec.py tests/test_stagerows.py tests/test_stage_law.py (skip a file that does not exist).
End with: what you built, what you saw in the pictures, which tests are red and why.

THE TWO SETS:
restaurant: a good restaurant in the evening. One round table for two in the middle with a white cloth to the floor, two chairs, candle, glasses; behind it a long red bench along the wall with two more tables, a bar with bottles at the side, a swing door to the kitchen, hanging lamps. Two seats at the table. Ruling wall colour: dark wine red with a brass line.
rooftop: the flat roof of a tall city house, outside. A low wall along the edge in front of a wide city skyline with lit windows at night, a stair house with a metal door, two big air units, a water tank on legs, a line of warm bulbs between two poles, a crate to sit on. The danger of the edge must be felt in the front view: the city lies far below. Weather yes.
