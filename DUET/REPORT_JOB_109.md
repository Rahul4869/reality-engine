# Report job 109: every Short out of a film ends with a teaser for that film (branch duet/job109-teaser, from desk/monday-1jan f2935bbd)

LAST FIVE SECONDS: the little story ends on its own last word; for 3 to 5 seconds a moving scene of the same film it did not show (or that film's scene whole as a window over its own blurred picture), the film's sound comes up under the story's last ring, the narrator says one line of the film that asks or warns ("Who will catch the falling kettle?" in the test film), "FULL FILM: <channel name>" stands in one line; then the last picture turns into the first.

WHAT A VIEWER AND THE LONELY CHANNEL GAIN: a stranger who liked the Short learns that a whole film exists and what it still holds; before, every Short just stopped.

WHERE (file:line)
- whatifs/filmteaser.py (new): plan() decides once and keeps it on the Short's paper (p["tease"]); sentences() narrator lines 1.2-4.5 s, alone, early, open; look() one flash look, 300 tokens, in the film's own stop; choose_picture() ways a, b, c; sound() / unit() / words_line(); learned_short() the 2 s rule.
- whatifs/scenecut.py:1942 (the one step in _finish between cut_sound and join), :1954 (the one line joins the small writing), :1966 (turns tease=, tease_at=, tease_line=).
- whatifs/scenemend.py:152, :177 again(): the mended file's seconds count the teaser.
- whatifs/lifetime.py:60-74, :187-188: where people leave is read at the teaser's start second and one second later (kept in the Lifetime row's held).
- whatifs/core.py DEFAULTS: SCENE_TEASER_ON TRUE, SCENE_TEASER_S 4; tests/data/standards.json; whatifs/data/decided_no_trace.json; docs/CURRENT/SYSTEM.md (gen_docs); docs/CURRENT/ENFORCEMENT_MATRIX.md (one row).

RED AND GREEN
- tests/test_filmteaser_1jan.py, 16 tests: red on the start commit (filmteaser missing; with scenecut as it was, the whole-way test finds no tease= in the row), green now.
- Proven with an invented film of drawn moving test pictures: first Short = way c only; second Short = way a (the first Short's upright scene); way b when that scene is gone; no narrator line fits; the look fails; no room in the film's stop; film not public or held; 57 s of story = none, 55 s = 3 s; a job killed after the look asks nothing again; a job killed after the join makes the same teaser and ONE row; calls counted with tests/paid_calls.watch: no painting, no clip, no voice, no second look.
- Older tests that name scenecut, scenemend or lifetime: 104 files, about 2,000 tests, run in my workspace. Mine broke one (test_years_24dec test_26, a stand-in _points without the new word): mended, green. 19 others are red exactly the same on the start commit without my change (test_k23 x2, test_k61, test_last86, test_nowait, test_secondshort_month x2, test_long_road, test_longlife, test_scenemend_1jan x4, test_first_year, test_scenecut_26dec no_room, test_q1 x2, test_sceneshort test_6, test_upright): not mine, not touched.
- python tools/plan_guard.py GREEN; python -m tools.gen_docs wrote SYSTEM.md (+1 line). It also rewrites docs/MONTH_MONEY.md on this machine, on the start commit too: left as it was.

ONE REAL FILE (ffmpeg, 27.6 s story + 4.3 s teaser = 31.9 s), six pictures:
1. 26.6 s, last second of the story: the story's picture, caption "THE TABLE".
2. 27.55 s, its last frame: caption "18." (its last word).
3. 27.65 s, first frame of the teaser: the film's moving scene whole in a window above the middle, its blurred dark self behind; "FULL FILM: FAR KETTLES" under it; the story's last caption "18." still stands for about 0.1 s.
4. 29.75 s: window moving; caption "CATCH THE" lit as the narrator says it.
5. 31.15 s, last of the teaser: caption "KETTLE?".
6. 31.85 s, the turn into the start: the story's first picture over it, the one line still there for its last frame.
Loudness: story (its last 8 s) -13.9 LUFS, teaser -13.9 LUFS. Voice 14.4 dB over everything else in the teaser; no quarter second silent from the story's end on; no dark frame at the seam.

COST A FILM: at most one flash look a Short (up to 300 tokens out), booked in the film's own stop like the scene look; under Rs 1. No painting, clip or voice is bought. No money cell or limit raised; no cost line added (the scene look it sits beside has none either).

CELLS TO SET: none; SCENE_TEASER_ON TRUE and SCENE_TEASER_S 4 come as standards. CHANNEL_NAME must hold the real name (empty = FULL FILM ON YOUTUBE).

NOT PROVEN WITHOUT A REAL FILM
- way a and b on real Shorts: the other Short's upright scene must still be on the Drive (scenemend.tidy removes it once the judge has spoken); way b's painting drawn by paintcut.draw was stood in by a test, never drawn.
- MOVE_LEAST 1.5 (what counts as clear movement) is set on test pictures only.
- The one line is 68 px at 22 letters so that it stays inside the free width; whether that reads large enough on a phone needs a look at a real Short.
- The film's public hour before the Short's is read from a field publish_at on the film's row; I did not find that the program writes such a field, so today only "public now" gives a teaser.
- The 2 s rule needs five real Shorts with teasers read by YouTube's watching curve.
