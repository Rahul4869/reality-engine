# REPORT JOB 88 - three whole little stories out of every long film (branch duet/job88-pieces)

Built: parts 1, 4, 6, 7 whole. NOT built: parts 2, 3 (nothing to change), 5 - see "Left out". Nothing merged, no paid run, no workflow started by hand.

## What changed (file:line)
- 1 THE MARKS. whatifs/scenecut.py:722-790 `marks_on`, `mark_faults`, `lawful_marks`, `marks_of`, `_MarkPurse`: a paper's `pieces` (up to 4) are read;
  a paper without them gets ONE small call of the film's writer (step `piecemarks`, role story_writer, sized at Rs 4 like hook_words, through the
  film's own stop and `governor.extras_allowed`, one more try on an unreadable reply, fake `fakes._fake_piecemarks`). Code refuses, with its reason:
  not 25-45 s by the voice's clock, a first line that goes on from the one before (and/but/so...) or follows a question or a broken-off line in the same
  place, a last line that asks or breaks off or whose next line in the place goes on, the film's own answer/end, a missing who/can/deed/turn/ends,
  an end kind outside laugh/shock/reversal, more than a third of its lines shared with a mark kept before it.
  scenecut.py:984 `pick_scenes(..., marks=)`: one shared `judge` for the search and the marks (the search unchanged); a mark is cut whole, only the
  drawing's laws stand. scenecut.py:1861 `_run`: marks asked once a film (kept in the Stories row, `_state`), none drawable = the present search.
- 4 NUMBER. scenecut.py:60 `limit` 0..3; :31 `AFTER_D` 1/3/5 days in `post_wait` (:1644) and `due` (:1666): the 2nd and 3rd are cut and posted on
  their day, never waiting for views (the shared-machine views gate is gone; `room()` still keeps one Short a film when the machine is short).
  :126 `with_yt`: the look's order (now "up to three, best first", LOOK_SYS) gives YouTube the best two; :122 `turns_of` marks the third `no_youtube=1`;
  whatifs/release.py:1236: such a piece is SKIPPED on YouTube, sent to Instagram and Facebook, and POSTED when one of them has it.
- 6 LAST LOOK. scenecut.py:1144-1180 `look_on`, `stranger_look`, `mend_for_stranger`; :1894 `_run`: before anything is drawn ONE cheap look (role
  flash, 300 tokens, the viewer's sentence, no direction, fake `fakes._fake_stranger`) reads only the piece's words: who, what, how it ends. Lost =
  one mend (the film's What-if line before it, if it still fits 59 s), then the piece is left out (a failed made row) and the next goes on.
  No room in the film's stop or a failed call = no look; the piece goes on as today and the reason is logged.
- 7 LEARNING. scenecut.py:844 `piece_kinds` in `scene_about`: piece (mark/search), opener (whatif/own_line), end_kind; :842 `LEARN_DIMS`: the
  present learning (`lean_weights`, `_lean_tier`) reads them; rows without them count on no side.
- Cells (core.py:2496-2500): SCENE_SHORTS now 0 to 3, default stays 2; new PIECE_MARKS_ON TRUE, PIECE_LOOK_ON TRUE. tellkind.STEPS: piecemarks.
  whatifs/data/decided_no_trace.json: the two switches' reasons; tests/data/standards.json: their signatures.
  docs/CURRENT/ENFORCEMENT_MATRIX.md: one row. tests/conftest.py: the older tests run with both new switches FALSE.

## Red and green
- tests/test_job88_pieces.py, 12 tests: all 12 RED on a git-archive copy of origin/main a837d46, all 12 GREEN on the branch.
- Changed by design: tests/test_k23_second_pass.py (a second Short at 4 days with 40 views is now due), tests/test_walk_30dec.py (scenecut has two
  model doors now: the story look and the stranger's look).
- This workspace has no opencv, soundfile or time-machine (not installed: not asked). 87 test files touching scenecut, release, tellkind and the
  learning ran here on base and branch with empty stand-ins: SEE THE PR for the compare. The whole suite, the rehearsal and plan guard run in the PR's
  Checks. Plan guard: GREEN here. gen_docs: no change.

## What it costs a film (offline price table, which prices every model at Pro rates; live prices not read tonight)
- Marking: one writer call a film, only for a paper without marks: sized like hook_words (Rs 4 of tokens; at most about Rs 41 with the model's
  thinking, the same bound hook_words has), inside the film's own stop.
- Stranger's look: one flash call a piece (two when mended): at most about Rs 7 each by the offline table; inside the film's own stop.
- A third piece itself: about Rs 64 and 0.45 dollars of machine (the job's own figure; not measured here).

## Settings cells
- SCENE_SHORTS: set to 3 for three pieces a film ONLY after part 5 is built (the month's plan does not count the third yet). Left at 2.
- PIECE_MARKS_ON TRUE, PIECE_LOOK_ON TRUE: shipped; FALSE turns each off.

## Left out (not whole by tonight; nothing half built is in this branch)
- 2 OWN FIRST AND LAST SENTENCE: needs a new take by the film's narrator and its sound splice; not built. Pieces still open as today.
- 3 PICTURES: no change needed (the upright staging road is untouched).
- 5 MONEY AND MACHINE as one unit (governor, costguard, flowplan, paintalive.SHORT_USD, long_kept) and ONE machine start for all pieces
  (paintalive.phone): not built. Until it is, keep SCENE_SHORTS at 2.

## NOT proven without a real film
- A whole fake film played through to three posts on their days (the drawing and sound steps need soundfile): only the parts are proven.
- How often a real writer's marks pass the code's laws, and whether the stranger's answers are strict enough on real words.
- The price of both new calls at live prices.
