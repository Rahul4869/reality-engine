# Job 81: hands, leaps, states (branch duet/job81-comichands from a4fc2313; no pull request, nothing merged)
Commits: cfa76904 (parts 1-10, 12), bb03c64d (part 10 fix: the scene read the whole film into memory), 8e4e3ef7 (part 11), this report.
The parts were built in one working tree and committed together, not one commit a part. RED: every new test below run on a git-archive copy of a4fc2313 with
the new test files: 31 red, 2 green by nature (the byte-for-byte guard and the time guard hold on the base too). GREEN: all on 8e4e3ef7.
Suites green: test_comicshots + test_comicfig 271 (+2 heavy run alone), test_comicwrite 110, test_comiccheck, test_comicidea, test_comicfilm 43.

PARTS (test names start test_job81_ unless said)
1 Hands: holds over the body at the hands' point (library row "hands" as ONE [x, y], else HANDS by pose), with the body's own matrix; "<pose>_fingers" over it.
  Never over the head: it tries the inner side, the outer side, then the hands at its top or bottom corner. Slap: stays on the place from the hit frame, under the body.
  Tests: held_thing_sits_at_the_hands (edge to hand <= 12 px every frame, head circle untouched), slapped_thing_stays, the_fingers_lie_over. New pose "hold".
2 Leap: leap_at (crouch 0.15 s, true arc, "dive" along the way of flight, shadow smaller with height, landing squash); a freeze stops it in the air (difference 0).
3 States: prop "states" with a pop of 0.16 s; a place {"file", "states", "painted"} and row "place_state": one state a shot, so the change is the cut.
4 Jolt: jolt_at = the hit of a reach or slap, else a landing; before it nothing moves; without either as before.
5 Light: "painted" lights are not tinted or lit again (the file comes out equal); _lit keeps ink (darker than 60: its own value), glow on the lit half only.
6 Thing: PATH_MOST 10; "loop" swaps two drawings; crouch, fly, land drawings are not squashed again; "flip" on a key faces left.
7 Text: text_layout breaks at spaces into 1 to 3 lines at the largest size with 8 per cent margin, never cut; letter by letter with fixed breaks (1, 12, 28, 60 letters);
  check() reports letters under 40 px (props, held things, signs). It estimates a named picture as square: a wide board gets larger letters than check() says.
8 Focus: face_focus puts the point beside the head on the side he looks to, the other side when needed, the place always filling the frame.
9 check(): an empty move, a figure cut at the feet ("crop": waist or chest, feet down to 1.7 or 2.2), a loop: no false report. New reports: a speaker under 65 per cent
  (pair, thought, walk, crowd), the same place and crop three shots running, a held thing without a pose that has hands; wrong shapes of every new field.
  These counts hold only for papers that use a Job 81 field (job81()), like job80(): rows made before are checked as before.
10 Memory: _find looks at the file (there, size over 0), never reads the picture; comicfig keeps 40 pictures and 40 compositions (KEEP was 400; its test changed);
  comicshots keeps 40 sized drawings. MEASURED (python -m whatifs.comicshots memory, 20 s scene, 60 drawings of 1024 px, one process):
  /usr/bin/time -v max RSS 378 MB (python); the whole tree with the encoder 672 MB at its peak (sampled every 0.2 s). Under 700, not by much: x264 at 1080p is ~300 MB.
11 Writer: SHOTS names holds, by, states, loop, focus, place_state one line each with when they help (+882 letters, limit +900); hold and dive in its poses;
  the paper check refuses wrong shapes (comicshots._new_faults); a stand-in writer passes, a wrong holds is mended once.
12 See it: python -m whatifs.comicshots demo81 OUT DUET/job81_strips, 9 shots, 20 s, check() clean, still 0 per cent.
TIME: python -m whatifs.comicshots time: 0.068 s a frame on one processor (drawn and coded), 0.045 drawn alone (base 0.070 / 0.044). Limit 0.12.

WHAT I SAW IN THE STRIPS
- strip1 write: the board hangs right of him (inner side would cover the head), its edge on the hand; letters appear in fixed places. The board reads as a sticker.
- strip3 slap: in the wind-up the hand goes above the head and the board jumps up with it (the wind-up is a pose swap); after the hit it stays tilted on the shed.
- strip5 chew: the jaw swaps; the sock pops into its holed drawing; the sock floats beside the goat's mouth, it is not in it; the hand kind's big hand covers the goat's back.
- strip6 dive: a true arc along the way of flight; the shadow at the bottom edge is hard to see; from the beat on it stands still.
- strip7 cut: from the frozen dive to the open shed: a hard cut, no fade.  strip9 face: what he sees is the shed's edge; the stand-in has no eye drawings (noted).

A LIBRARY MUST NOW HAVE: <person>_hold and <person>_dive (else grab and throw stand in); a piece row "hands": [x, y] where the hands hold (else the table by pose);
optional <pose>_fingers per person; things/<what>_<state>.png for every state and loop drawing; a place's state files and its "painted" lights.

NOT CHECKED: real library art, a real film's frames, the held thing with two hands, a leap that is not a freeze or that leaves the frame, check()'s letter size for
a wide picture, any paid call. Byte for byte holds for rows without the new fields against the same rows with them empty; against the base, parts 5 and 7 change
lit figures and sign texts by their own text.
