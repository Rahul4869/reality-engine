REPORT JOB 80 (Opus, 25 Dec 2026): more movement in the comic shots. Branch duet/job80-comicmove from duet/comic-base2 a02daec3. No pull request, nothing merged, no paid run.
Tests: WI_FAKE=1, red proved on a git-archive copy of the commit before each part (new test file put on it). Files: only the ten the job lists.

PARTS (commit / tests red before, green after)
1 beats 80770ee3 / 4 red, green. beat_at: dip to 0.94 in the 0.08 s before, in at 1.06, settled in 0.25 s, the face 0.05 s after the body; three beats = three changes on their frames.
2 walk 83a67aff / 9 red (collection error) + 2 in comicfig, green. stride(): steps = distance / (STEP_OF x height: walk .32, run .55, sneak .22); highest at mid step, lowest at
  contact (height stretched about the foot); walk1/2 + walk3/4, run/run2, sneak/sneak2; the planted foot moves 0 px (limit 4) for walk, run, sneak, both ways. Follow camera keeps up.
3 still 3221edca / 3 red, green. Jitter and the panel's tremble only for shiver, panic and 0.3 s after a hit; a freeze holds every pixel from its beat (its own beat with no dip).
4 second actor a4d2374e / 5 red, green. things/<what>_<state>.png; leap: crouch 0.12 s, a true parabola stretched along the way, angle follows, squash on the floor;
  hop small and repeated, run low arcs, hang, stop; the shadow stays on the floor and shrinks with height; the state shown = that of the last key passed.
5 hits b53816db / 3 + 1 red, green. Back 6 deg in 0.15 s, fast 0.08 s to 5 deg past, 0.05 s hold at the hit, back in 0.25 s; windup then the end pose (a slap = beat "hit");
  the thing hit gives way after the hold; comicfilm.bed lays the row's sound on the hit's frame.
6 idea in view 1e8d70b3 / 3 + 2 red, green. Props (text writes itself on the spoken words); check reports a row whose line or wants names a kept object not in the picture;
  comicwrite: spine "carrier" (required), line "strike", keep_idea() puts the carrier in by code (keep: first shown, every strike; plain where named).
7 motion d572286f / 4 + 2 red, green. Check: 60 per cent of person shots over 2 s move inside, no same place+crop+pose side by side, 3 freezes of 1.5 s; still_share() on frames.
  comicwrite asks for beats, "to", props, path, and liven() makes sure of them by code.
8 money be81aa68 / 8 red, green (11 guard tests green on both). Ordered 570 to 630 s; plan = 630 s at usual prices, two looks; cuts one at a time: step 8, pictures 13..10 (least seen
  first, drawn flat), one mend round at the check. Never the cheaper voice, never the second look. Stop unchanged (Rs 450, asked before every paid call).
9 scene 70ce83a7 / 3 red, green. python -m whatifs.comicshots demo OUT [DIR]: the 20 s scene, check empty, still 0.0 per cent, 6 strips in DUET/job80_strips (demo40 = the old film).
VERSION 72.1 -> 80.1.

SECONDS A FRAME (one processor, measured): time = 0.082 drawn and coded, 0.057 drawn (limit 0.12). The 20 s scene drawn: 0.052.

A 600 s FILM AT TODAY'S PRICES (usual, fake models): writing Rs 189 (step 8 is Rs 14 of it), voices Rs 84.24, 14 pictures Rs 98.28 (7.02 each), second look Rs 26.77,
door's look Rs 26.77 = Rs 425.06. The plan before the script reckons 630 s: Rs 430.68, so it starts with NO cut. At 1.06x prices: step 8 out; 1.105x: + 12 pictures;
1.15x: + 10 pictures; 1.3x: held before the script (tried step 8, 13, 12, 11, 10 pictures); 2x: held. A look's own call is still asked at its most (Rs 80.31).

THE STRIPS, LOOKED AT
1 sneak: no slide (the foot is planted by code), but the body hops (two drawings a step) and is one stiff drawing; it jumps half a step at set-off and arrival.
2 face: both changes read (dip, then in stretched); a blink lands near the second; "look right" draws the same face (no eye drawings).
3 leap: a true arc, stretched and turned, but the mouse is one flat picture turned along the way: still a sticker in flight; its shadow hardly shows on dark grass; the crowd pulls the eye.
4 slap: windup then hit reads; the note flies to the door as a turning flat sticker and sticks with no squash (a leap squashes only on the floor).
5 freeze: still (only the video coding's noise).
6 note: in view and writing itself ("NO L..."), but the letters are too small to read at this size; the hero is small.

THE LIBRARY STILL NEEDS (by name): for each person walk3, walk4, sneak2, run2, windup, hit; a "plant" ([x, y] of the foot that carries the weight) on every walk, run and sneak
piece (else the feet anchor stands in); eye drawings <face>_left and <face>_right; things/<name>_<state>.png for each second actor (the scene used mouse_sit, mouse_fly, note_flat).

WHAT IS NOT AS ASKED, OR NOT CHECKED
- "Drawn exactly as today, byte for byte": true up to part 2 (frames md5 equal to the base on the demo rows). Parts 3 and 5 change every row by their own text (no jitter or
  tremble; new reach timing for throw, grab, point). The in-repo test compares rows without the new fields with the same rows with them empty.
- The motion counts of check() hold for papers of the new interface (any row with beats, props, to or path, even empty: every paper comicwrite writes now). Rows made before it
  are not held to them: tests/test_comiccheck.py (not my file) builds rows without beats. A later job can give those rows beats and drop job80().
- Still time 2 per cent is measured on frames (still_share); check() sees rows only. comiccheck (not my file) still runs its own 3 per cent scan and should call still_share.
- A walk kind gets no "to" (its place goes by); the follow camera is now kept inside the place (it showed the place's mirror).
- comicwrite ALL_WORDS lower bound 1700 -> 1596 (570 s at 2.8 words a second), so the ordered length passes its own count.
- tests/test_comicfilm.py: 43 of 43 green alone; 14 of its road tests fail when it runs in one process with test_comiccheck: the very same 14 fail on the base so (an order effect, not this job).
- Not checked: real library art, real prices (fake models), a real film's frames, any paid call. Plan guard: one red, tools/paper_rows.py, also red on the base.
