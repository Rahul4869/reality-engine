REPORT JOB 69 - the comic figure (whatifs/comicfig.py). Branch duet/job69-comicfig from origin/desk/setjoin-25dec 9ab6a8e1. Model Opus. No pull request (as the job says).
Files: whatifs/comicfig.py (new), tests/test_comicfig.py (new), this report. Nothing else touched. Offline, WI_FAKE=1, no key, no paid call, no new package.
Each test was seen RED on the commit before its part (part 1: the module did not exist), then GREEN.

PARTS
1. Library and draw - c2cc0d4. library(lib) reads library.json (default whatifs/data/comic); a faulty row (point outside 0 to 1, file not there, no alpha, bad facing) is left out with one WARNING line (logger whatifs.comicfig).
   draw() lays the square face on 2 r at the head's centre and keeps it inside the circle (a soft one-dot round edge: the square's corners never show); flip mirrors the figure, anchor x = width - ax.
   Each pose + face + mouth is composed once and kept (COMPOSED counts). No folder / empty / broken json: a plain 648-high stand-in, noted in MISSING. Tests: 8 red -> 8 green.
2. Missing pieces and people() - 13353df (it also carries part 1's docstring, set to the repo's one-line rule). Tests: 5 of 6 new red -> 14 green.
3. The moves - aafbc13. move() for the 14 words, pose_at(), stretch(squash) = (height, width = 1 / squash: the area stays). Tests: 30 red -> 45 green.
4. Alive and crowd - 85ed7bb. Breath 1 per cent, period 3.6 to 4.4 s by seed; a blink in each 4 s slot +-0.5 s (3 to 5 s apart), 0.12 s; crowd() varied, repeats recoloured. Tests: 4 red -> 49 green.
5. Sheet and time - 3075662. python -m whatifs.comicfig sheet OUT.png LIB / time LIB [SECS]. Tests: 3 red -> 52 green (the sheet is made from the stand-ins by a test).

SECONDS A FRAME (measured, not guessed): 0.0122 and 0.0120 s a frame (goal 0.10), two runs of `python -m whatifs.comicfig time LIB` pinned to one processor (taskset -c 0, cv2.setNumThreads(1)):
60 s at 1920x1080, 1800 frames, three figures (walk, laugh, point) at scale 1.0, 2700 figure pictures (15 a second), frame at 30. Machine: Intel Xeon Processor @ 2.10GHz (cloud workspace), Python 3.13.18,
numpy 2.0.2, opencv-python-headless 4.14.0. Library: stand-ins of tests/test_comicfig.py (3 people, 9 poses, 4 faces). Real art larger than 648 high is shrunk once per pose+face+mouth, so the cost should stay near this; not measured.

ORDER OF NEAREST POSES (comicfig.NEAR; first that exists wins, "stand" last)
stand: stand | walk1: walk2 stand | walk2: walk1 stand | run: walk2 walk1 stand | sit: crouch stand | point: reach stand | reach: point grab stand
grab: reach point stand | lift: grab reach stand | throw: point reach stand | fall: crouch sit stand | jump: run walk2 walk1 stand | hug: reach grab stand | crouch: sit stand
Then: an unknown pose word -> stand; a person without any of the chain -> its first pose by the 14's order. Face missing -> calm (same mouth, then shut); mouth missing -> shut;
then any face of that mouth, then the first face; no faces at all -> a plain drawn face. Unknown person -> the library's first person. Each replacement once in MISSING.

WHERE THE TEXT WAS SILENT (the safer way taken)
- walk and run stay on their place (bob, lean, squash, feet change); carrying a figure across the frame is the shot's (job 70). At t = dur every move is at rest; fall ends lying (angle 90), hide small (squash 0.75, lean -8).
- angle and lean are degrees toward where the figure faces (mirror them with flip / facing left); angle turns the figure round its feet, lean slants it with the feet fixed; dx, dy in heights, dy < 0 = up.
- turn: the move only squashes and swings; mirroring the figure at half (t = dur / 2, when it is tallest) is the shot's.
- pose_at: walk gives walk1 / walk2 in turn as written; run gives run / walk2 in turn (so the drawn run pose is used; without it, NEAR gives walk2). stand before and after.
- freeze: rest at every t (breath only, from alive()). An unknown move word: rest, pose stand.
- Anchors are whole pixels. alive() and crowd() use fixed hashes (crc32 / numpy seeded): the same on every machine.
- Crowd colour: hue turned and lightness changed outside the head circle and the hands (coat and hair), so the face and hands keep theirs. The first of each person keeps its own colours.
- The time measure draws figures premultiplied with storystage's _pm and _over (imported, not changed).

WHAT AN ARTIST MUST STILL DRAW (whatifs/data/comic holds no art; no art was added)
- For each person (hero, dog, any other): 14 whole-body PNGs with alpha, blank round head, one per pose, and its library.json row (head [x,y,r], hands, feet, facing).
- Faces: 9 faces x 3 mouths = 27 square PNGs with alpha (blink: at least shut). The interface has no person on a face: every person shares the same faces, a dog too.

NOT CHECKED / LEFT
- docs/CURRENT/SYSTEM.md is generated and now lacks the new module: tests/test_docs_current.py system_md_is_generated and system_md_drift go RED until `python tools/gen_docs.py` is run.
  docs/ is not among this job's files; QUEUE_RULES puts gen_docs in the step before a merge. (test_the_repo_has_one_current_truth and contract_check_docs_current are red on 9ab6a8e1 too: tools/paper_rows.py.)
- How the moves look on real drawn art, and how job 70's comicshots uses move(), pose_at() and stretch(): neither exists here. comicshots / comicwrite were not written or imported.
- Memory: compositions are kept without limit (as the job says); a full library of many people x 14 poses x 27 faces could hold several GB if every one is used.
- The whole suite was not run; NEIGHBOURS was (see below).
- The job's USD 30 stop: this task cannot read its own cost counter; the work stayed small (one module, no paid call).
NEIGHBOURS
153 test files that read every module, the docs, a registry or storystage were run file by file on this branch (WI_FAKE=1). 23 files hold 57 failing tests; the same 23 files were run on 9ab6a8e1:
55 of the 57 fail there too, by the same name (examples: tools/paper_rows.py docstring, whatifs/storylife.py not on the paying list, real-production rehearsals in this workspace).
The only 2 new: tests/test_docs_current.py system_md_is_generated / system_md_drift (gen_docs, above). tests/test_v12_f301.py was cut by its 15-minute limit after 34 passes, none failed.
tests/test_comicfig.py: 52 passed. tools/plan_guard.py: no line about comicfig (its one red, tools/paper_rows.py, is on 9ab6a8e1 too).
