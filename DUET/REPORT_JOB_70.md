# REPORT JOB 70 - the comic shots (rows of shots on the voice's clock become a film without sound)
Branch duet/job70-comicshots from 9ab6a8e1. Model Opus. Files: whatifs/comicshots.py, tests/test_comicshots.py, DUET/job70_stills/ (8 PNG, 264 KB), this report.
Nothing else touched; pushed after each part; NO pull request, nothing merged. Tests: WI_FAKE=1, offline, no key, no paid call; packages = the Checks pip line.
Red proof: each part's tests were run red on the previous commit plus the new tests, before its code was typed (same as a git-archive copy).

| part | commit | tests | red before | green after |
|---|---|---|---|---|
| 1 check() and WORDS | 76fcf6ae | 15 | collection error (no module) | 15 |
| 2 frame and cut | 0bf20d86 | 8 | 7 failed (no picture, spans, mouth) | 23 |
| 3 the eleven kinds | 39a07975 | 6 | 6 failed (frames alike, count/map still) | 29 |
| 4 movement | 21612d96 | 49 | red (no stands, pose_of, thing_motion, camera moves) | 78 |
| 5 the film, fast | ed5dc249 | 5 | 4 failed (no scenes, film, LAST, _Pool) | 83 |
| 6 proof and time | 1896a7e9 | 6 | 6 failed (no demo_set, demo_library, standin_fig, CLI, stills) | 89 |
Whole file now: 89 passed in 223 s. ASCII and LF checked on both files.

THE TIME (measured, not guessed): Intel Xeon @ 2.10 GHz, 4 processors, Linux; `python -m whatifs.comicshots time` (60 s = 1798 frames at 1920x1080,
this process and its ffmpeg pinned to ONE processor): **0.071 s a frame drawn and coded**, 0.039 s drawn alone. Goal 0.10 met: three depths kept.
A film of 11 minutes: about 24 min on one processor, about 6 min with 4 scenes at a time on 4 processors. The demo (40 s) was made in 25.8 s on 4.
`python -m whatifs.comicshots demo OUT.mp4 [STILLS]`: 16 shots, 7 scenes, all 11 kinds, all 14 moves, all 6 cameras, all 14 motions; check() empty;
length = the clock's end to the frame (1198 frames); no stretch of 1.5 s stands still (stands() on the made mp4).

WHAT I TOOK FROM comicfig: only the interface (draw, people, move, alive, crowd) and pose_at where it exists. Not MISSING (only shown, never read).
Readings where the interface is silent (to check against Job 69): dy of move() is read DOWN the picture (image rows), so a jump must give dy < 0;
"lean" is a shear about the feet; "squash" scales the height and the width by 1/sqrt(squash); breath scales the height about the feet.
The row's move drives only who[0]; "turn" flips the figure at 45% of the shot; a calm face takes the move's face (laugh, freeze, shiver, hide, fall).
Faces "blink" when alive() says blink; the speaking person's mouth goes open/half 7.5 times a second while a word sounds, shut between and for all others.

WHERE THE TEXT WAS SILENT, THE SAFER WAY:
- A film shorter than a minute needs its share of 17 changes (floor of 17 x seconds / 60); "any minute" = every window starting at 0 or at a cut.
- "Comes back" = a place seen again after another place; the 35 per cent rule counts shots; the 8 per cent rule counts the time of rows with "words".
- The first shot runs from frame 0 even when its word starts later; frames of the figures follow a 15-a-second clock, the camera every frame.
- word, sign and count take their text from "words", else from thing.what (so only "words" counts toward the 8 per cent).
- count, map and calendar are drawn by my own code with drawn.font and drawn.ease: drawn.py's layers draw every frame at twice the size and would
  cost several times the frame budget; its templates are not used.
- "A slightly trembling line": the panel's ink border is drawn anew 15 times a second, a little off each time, so even a flat empty shot changes.
- A scene is drawn again when its rows, frames, the clock's words in it, the owners of the lines, its places' files, lib, fps or VERSION change.
- Scenes run in forked processes (Linux); Python 3.13 warns that forking a threaded process may deadlock. Tests and the demo ran clean;
  if it ever hangs, film(..., procs=1) draws one scene at a time.
- whatifs.comicfig is NOT on this branch (Job 69). demo and time use a stand-in inside comicshots.py (standin_fig, after the interface,
  reading a library made by demo_library in a temporary folder) ONLY when that import fails, and print that they did. Tests have their own stand-in.

NOT CHECKED / LEFT FOR HIM:
- No real art exists: every picture so far is stand-in figures; the look was seen only on the 8 stills and contact sheets, never judged.
- How Job 69's real move()/pose_at behave (signs, ranges); a cross-check once both branches meet.
- No sound (by the job); setjudge.code_half was not run on the film (it needs sound and a shot list). Only fps 30 was tried.
- docs/CURRENT is not my file: a new module makes docs/CURRENT/SYSTEM.md stale (python tools/gen_docs.py adds comicshots) - regenerate at merge.
- 7 neighbour tests are red (test_v12_b10 x4, test_v82 x2, test_v12_org x1): all 7 are red on the base 9ab6a8e1 as well (the docs_current
  contract and plan_guard name tools/paper_rows.py's docstring). plan_guard on this branch: no line about comicshots.py.
- No ENFORCEMENT_MATRIX row and no Settings switch (files outside this job). Nothing calls film() in production yet (Job 71 / later wiring).
- The job's USD 30 stop cannot be read from this session.
