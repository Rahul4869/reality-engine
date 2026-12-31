# REPORT JOB 96 - a Short's question stays on the picture, no captions over paintings (branch duet/job96-question)

Built whole. BRANCH: Job 90's branch does not exist (Job 90 was not built tonight: it needs Job 88's own narrator line, Job 88 part 2, which is
not built), so this branch starts from duet/job88-pieces, where Job 90 would have started. Its pull request to main therefore also holds Job 88's
commits. Nothing merged, no paid run, no workflow started by hand. No new call, no cost.

## What changed (file:line)
- whatifs/scenecut.py:1459-1498 `stand_text`, `stand_overlay`: the little story's question (else its hook; at most 72 letters, cut at a whole word)
  as a transparent 1080x1920 picture: at most two short lines from row 330 (under the search words at row 264, above a staged head's eyes at .32 of
  the height = row 614), centred, clear of the apps' right column and the edges, inside clickrules.UPRIGHT_BAND; 60 px, smaller down to 40 px to fit
  two lines, then the last whole word goes. Faces: the line keeps to rows the staging leaves free of heads; no face finder is asked (none here
  without opencv), so a painting that puts a head that high is NOT proven free.
- scenecut.py:1500 `join(..., stand_png=)`: the line is laid on every picture, under the big opening hook, which stands its 2.5 s as before. Without
  stand_png the ffmpeg command is exactly today's.
- scenecut.py:1397-1410 `captions_on`, `caption_file`, `captions(..., spoken=)`: a Short of a PAINTED film burns no word-by-word captions while cell
  SCENE_CAPTIONS_ON is FALSE: its words file holds only the small writing and the end line. TRUE = byte for byte as before. Stage-road Shorts keep
  their captions. The spoken words still go to YouTube as our caption file (release row "captions", unchanged).
- scenecut.py:2114 `_finish`: the words file through caption_file, the standing line while SCENE_QUESTION_ON.
- core.py:2501-2502 SCENE_QUESTION_ON (TRUE), SCENE_CAPTIONS_ON (FALSE). decided_no_trace.json: SCENE_QUESTION_ON's reason. tests/data/standards.json:
  both signatures. tests/conftest.py: older tests run as before (no line, captions on). docs/CURRENT/ENFORCEMENT_MATRIX.md: one row.
- Not done: "during the teaser of job 90 the line may change to the teaser's own words" - there is no teaser (Job 90 not built).

## Red and green
- tests/test_job96_question.py, 4 tests: all 4 RED on a git-archive copy of duet/job88-pieces, all 4 GREEN here.
  - the line is in the first, a middle and the last picture of a joined file; the big hook as before at 0.05 s and gone at 3 s;
  - a painted film's Short with the cell FALSE: no caption event, its two small-writing events stay; TRUE: the words file byte for byte as today's;
    a stage-road Short keeps its captions;
  - the longest allowed two-line question stays inside the band, clear of the apps' column, under the search words, above row 614;
  - _finish makes the file with the standing line and the words file.
- Older scene tests: 116 files on the base and here, no new failure (WI_FAKE). Its pull request #94 was closed: the desk opens it. Plan guard GREEN. Workspace: no opencv or time-machine; soundfile an ffmpeg stand-in outside the repo.

## What it costs a film
- Nothing: no call, no picture, no money cell.

## Settings cells
- SCENE_QUESTION_ON TRUE (FALSE = no standing line). SCENE_CAPTIONS_ON FALSE (TRUE = captions over painted Shorts as before).

## NOT proven without a real film
- That no real painted Short puts a face in rows 330 to about 470 (staging says eyes at row 614; nothing measures it here).
- How a stranger reads the line on a phone at full speed.
