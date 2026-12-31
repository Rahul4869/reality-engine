# Report, job 100: part (c) only, a program error is no lesson

Branch duet/job100-smallstops, from duet/job102-whowatches (the branch of the last finished job). No pull request (night rule 01:35 IST). Money: none.
Parts (a) telling.py and (b) musicmade.py were taken out by the CHANGED note of 1 Jan 03:00 IST; neither was built here, so no commit holds them.

## What changed
- whatifs/comicwrite.py:970 _reader_said(e): True only for a ValueError with words of its own; never a JSON error (json.JSONDecodeError, or models.parse_json's
  "model did not return valid JSON"), never "no answer", never _Failed (the ask itself failed), never words that are a program's own error.
- whatifs/comicwrite.py:1028/1036/1039 (the two lines the job named, then :1026 and :1029): ask_read calls FT.refused for a second try and for a fallback
  only when that fault was the reader's own no. A KeyError, TypeError, AttributeError or IndexError still gets its one more try, as today; it is told to nobody.
- whatifs/firsttry.py:252 TAUGHT_FROM 2026-12-30T20:57:00Z; :258 program_error(); :263 _taught_rows(): taught() leaves out rows older than that hour and rows
  whose words are a program's error ("list indices must be integers", "has no attribute", "valid JSON", ...). The rows stay in tab Lessons, untouched.
- Not changed: crafts/TELLING.md, telling.mark(), money stops, the listener's questions (none of their files is in this diff).

## Red and green
tests/test_smallstops_1jan.py, 4 tests. Red before (3 of 4; the fourth, a reader's own no still teaches, is green before and after, as it must be):
a 'list indices must be integers' fault is told to nobody, on a second try and on a fallback; a JSON error and a failed ask teach nobody; a row of
29-30 Dec and a program-error row stay in the tab and are not heard, a newer reader's row is. Green after: 4 passed.
Neighbours: the 41 test files that read the lesson book or call ask_read: 950 passed (16 min, -n 2).

## Settings cells
None new.

## What is NOT proven
- That every program error's words are caught by the list in firsttry.py:253; a new kind of Python error worded otherwise would still be heard
  if it came as a ValueError. The type check in comicwrite stops all KeyError/TypeError/AttributeError/IndexError, whatever their words.
- One thing changes beside the lesson: a step whose second try failed only on a program error is no longer marked "fallback used" in that film's
  count of pieces good at the first try (FT.stages reads the same rows). Its log line "held after one more try" is unchanged.
