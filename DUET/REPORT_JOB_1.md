# DUET job 1 - the Short repair: report

Branch: duet/short-repair, made from short-pictures at 4cb7996. Nothing was pushed to any other branch; no pull request, issue,
workflow, setting, secret, release or tag was touched. Every run below used the offline services (WI_FAKE=1); no key was used.

## 1. What was wrong (the cause, with proof)

The rehearsal refused the S1 practice Short of run 47960822187 (id SH202612080208, 23.65 s): loop difference 0.013 against
LOOP_MAX 0.01 (tools/rehearsal.py:216).

It was the way the loop is BUILT, not the offline stand-in pictures:

- whatifs/shorts2.py `_assemble` cut every shot of a Short by TIME: `trim=0:<seconds>`. A shot's edges are hundredths of a second
  (2.72 s = 81.6 frames), so each cut is rounded by up to one frame, and the shots together drifted from the planned length by whole
  frames. When the joined picture came out longer than the plan, the file's closing `-t <total>` cut the extra frames from the END -
  the last frames of the loop shot - and the file no longer ended on its first picture.
- Same id, same Short, two machines: the GitHub log of run 47960822187 (job "guard_and_rehearsal (1)") says
  `Short SH202612080208 (S1 ..., hook verdict_first; 24 s, 5 clips, loop 0.013)`. Here, `tools.rehearsal.run(ep_id='EP202612080208')`
  makes the same Short (same hook, same title, 23.65 s) and measures `loop 0.004`. The only difference is the machine: that run's
  log says `Image: ubuntu-26.04` and `ffmpeg version 8.0.1-3ubuntu2`; this machine has Ubuntu 24.04 and ffmpeg 6.1.1. The two
  ffmpeg versions round the time cuts differently. (GitHub's `ubuntu-latest` has moved to 26.04; the owner's laptop and this
  machine never ran ffmpeg 8.)
- In the red Short the loop's last frame was about two frames of motion away from frame 1: in this machine's copy, frame 1 against
  the last frames of the file measures 0.0044, 0.0046, 0.017, 0.017, 0.025 (last, last-1, last-2 ...). Two frames lost = red.
- Not the stand-in: on clips that move EVERY frame and carry texture (ffmpeg testsrc2, scrolled - the clips
  tests/test_v12_short.py already uses as "real-like" footage), the old cut on ffmpeg 6.1.1:

| plan (eight shots + a 1.5 s loop) | frames wanted | frames in file | loop difference, old cut | new cut |
|---|---|---|---|---|
| GitHub's red S1 (2.72, 3.02, 3.05, 3.27, 2.77, 2.93, 2.08, 2.31 s) | 709.5 | 710 / 710 | 0.001 | 0.001 |
| edges that round up (8 x 2.72 s) | 697.8 | 698 / 698 | **0.014 (red)** | 0.001 |
| edges that round down (8 x 2.68 s) | 688.2 | **685** / 688 | 0.001 | 0.001 |

  Command: `WI_FAKE=1 WI_SMALL=1 python <probe>` calling `shorts2._reverse` and `shorts2._assemble` on testsrc2 clips
  (the probe's body is the new test below). With the old cut a plan whose edges round up opens the loop on real-like
  footage; a plan whose edges round down loses picture at the end (685 of 688 frames).
- The offline stand-in (media.fake_clip) moves its crop in 2-pixel steps every other frame (yuv420p crops on even pixels), so its
  frames come in identical pairs. That made the stand-in a little MORE forgiving than real footage (one lost frame of a pair costs
  nothing), not less. The stand-in was not changed.

## 2. What I changed

- whatifs/shorts2.py `_frames` (new, next to `_assemble`): a shot's frame count - its start and end put on the 30 fps grid, so all
  shots add up to exactly round(total x 30) frames.
- whatifs/shorts2.py `_assemble`: every shot is cut by that frame count (`trim=end_frame=<n>`) instead of by time; the loop shot keeps
  its LAST n frames (`reverse,tpad,trim=end_frame=<n>,reverse`), so the file always ends on the frame the reversed first clip ends on.
  The closing `-t <total>` can no longer cut into the loop (the picture is never longer than the plan). Nothing else changed: the
  same clips, sound, captions, grade and encoder; LOOP_MAX, LOOP_BAND and the rehearsal's assert are untouched.
- tests/test_v12_short.py `test_the_loop_stays_closed_when_shot_edges_fall_between_frames` (new): eight shots whose edges round up,
  clips that move every frame; the file must hold every planned frame and loop (<= LOOP_MAX); a loop shot that is not the reversed
  first clip must still be seen as open. Proven both ways: on the old `_assemble` it fails with `AssertionError: 0.014`; on the new
  one it passes.
- tests/test_v12_look.py test_10 (its own commit): it rebuilds the Short's filter by hand and compares it byte for byte; it held the
  old `trim=0:<seconds>` text. It now holds `trim=end_frame=60` / `45` (its 2.0 s and 1.5 s shots). Everything else in it is the same.

Commits: b8ab13b (the fix and the new test), 237e09c (test_10's expected text), then this report.

## 3. The checks (every step of .github/workflows/checks.yml, this machine)

Machine: Ubuntu 24.04, 4 cores, 15 GB, Python 3.11.18 (as the workflow), the workflow's pip pins (numpy 2.0.2, opencv-python-headless
4.14.0.94, pillow 12.3.0, skia-python 144.1), node 22, ffmpeg 6.1.1. NOT the same as GitHub's ffmpeg 8.0.1 - see section 4.

RESULTS_TABLE

## 4. Still red or unproven

- ffmpeg 8.0.1 (what GitHub's checks now run on) could not be installed on this machine, so the fix is proven on ffmpeg 6.1.1 only.
  The fix does not depend on how a version rounds time (it counts frames), but only a run on GitHub proves it there.

## 5. Seen elsewhere (listed, not mended)

- whatifs/opening.py (opening_shown, FLAT, SAME_MIN): CONFIRMED. A footage frame whose detail is just above FLAT (1.0 grey levels) is
  compared, and its detail is mostly noise. A test picture of faint shapes in fog (detail 2.37 grey levels) put through a grade with
  grain scored `alike = 0.484` against its OWN footage (SAME_MIN 0.5): held wrongly. With 3.96 grey levels it scored 0.727, with 7.12
  0.889. (Illustration: the grain was stronger than the house's, noise=alls=6.) The reverse also holds: when every frame of the
  opening is below FLAT, nothing is compared (n = 0) and the check passes without having looked.
- During the WI_FAKE rehearsal this machine's network refused three connections to trends.google.com (a live public feed). Fake
  mode is meant never to look live. The code that names that host: whatifs/research.py:88 (collect_trends; `_collect` uses fake
  signals in fake mode), whatifs/manage.py:657 (inside `if not FAKE`) and whatifs/drift.py:57 (book row O1). I did not pin down
  which one made the call.
- A run of the steps rewrites the tracked file mission_control/_interop_payload.json (new random key and nonce), leaving the tree
  dirty after a local run.
- A rehearsal run with WI_WORK=rh inside the checkout leaves files that the Plan Guard flags ("card" in file names) if the guard is
  run again afterwards; on GitHub the guard runs before the rehearsal, so it does not show there.
