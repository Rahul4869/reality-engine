# REPORT JOB 93 - the great moment is heard coming (branch duet/job93-buildup, from origin/main a837d46)

Built whole. Nothing merged, no paid run, no workflow started by hand. Nothing is bought: the build is made by our own code.

## What changed (file:line)
- whatifs/stagesound.py:482-546. `RISER` "our_rise": a sound our code makes (`riser`): a tone climbing 90 to 360 Hz under noise that thins as it
  goes (it narrows); level from end to end, peak 1. `build()` (:504) now takes RISER beside a recording and a per-build `gain`; for the old stage
  road nothing changes (no row names RISER). `grows()` (:515): for a painted film's moments, at most three builds (GROWS_MOST): the one deep moment
  last, longest (6 s) and largest (gain 1.0), earlier ones 4.5 s / 0.75 and 3 s / 0.55; each grows (BUILD_LOW to BUILD_PEAK, as build() always did)
  in the seconds before the moment's silence (`hush_window`) and is cut dead where the silence begins; shortened so it never starts before the film
  or the moment ahead of it; under 3 s it is left out. `clear_of_words()` (:535): the build is taken out (50 ms fades) under every spoken word and
  60 ms around it, so it never covers a word. `grow_on()` (:487): cell BUILDUP_ON.
- whatifs/comicfilm.py:1596, the painted road of `bed()`: after the rooms' breaths and before the rooms are added, each build is laid into the bed,
  and named in its laid list and in stagesound.LAST["plan"] (whence "build"). told_moment's moment (the strike or climax of the second half) gets its
  build there too. The silence, the blow, the music's break-out and the blow-alone windows are as before.
- whatifs/core.py:2499 cell BUILDUP_ON (TRUE). whatifs/data/decided_no_trace.json: its reason; tests/data/standards.json: its signature. tests/conftest.py: older tests run with it FALSE.
  docs/CURRENT/ENFORCEMENT_MATRIX.md: one row.
- A film's Shorts are cut from the film's own sound (scenecut.cut_sound of film.mp4), so a piece that holds the moment takes the build over.

## Red and green
- tests/test_job93_buildup.py, 5 tests. On a git-archive copy of origin/main: 4 RED, 1 green (the word test: with no build nothing can cover a word).
  On the branch: 5 GREEN.
  - the bed before the deep silence grows steadily where nobody speaks (each 0.2 s window louder than the one before, +5 dB and more in the heard part
    alone), stops dead at the silence, the silence and the blow at 106 s are today's;
  - under every word the bed is today's sample for sample;
  - five moments give three builds, the last the largest and longest, all 3 to 6 s, all our own sound, all cut dead;
  - a film without a great moment: bed file and sound plan byte for byte as with the cell off;
  - no text, picture or clip call is made.
- This workspace has no opencv or time-machine (not installed: not asked); soundfile is an ffmpeg-backed stand-in outside the repository. 85 test
  files that touch stagesound, the bed, told_moment or the decided list ran on main and on the branch: see the pull request. Plan guard GREEN.

## What it costs a film
- Nothing. No paid call, no recording, no money cell changed.

## Settings cells
- BUILDUP_ON: TRUE shipped; FALSE = the bed as before.

## NOT proven without a real film
- How the build sounds in a real mix after the voice ducking and loudness (measured here on the bed alone, with the music held still).
- Whether "taken out under every word" leaves a build too broken where the narrator speaks right up to the silence; the heard part can then be short.
