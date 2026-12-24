# The long film: what stands on this branch and what is open (24 Dec 2026, 12:50 UTC)

Branch: update 2 at b2abcb43 plus the seven commits of the sets' long film. Lines are those of this branch.

## What stands
- `whatifs/setplan.py` plans a set (one long wide film and its 5 or 6 Shorts), `whatifs/setfilm.py` makes the film, `whatifs/setjudge.py` judges it. All of it is off: cell SET_ON FALSE.
- Two films lie ready as files: `whatifs/data/story/sets/set-one.json` (OLD: version 1) and `set-two.json`. Their form: `whatifs/data/story/sets/README.md`.
- `setfilm.price` (setfilm.py:26) says the price by line; the limit is cell SET_COST_MAX_INR, 976.

## Ruled by the desk, build to it
1. ONE RECIPE, bought, the same price every month: 45 new pictures and 12 clips for the first film, inside Rs 976. Not the free machine: SET_FILM_USD must not be needed for the sum. Every other shot moves by our own code (storylayer, storycut).
2. The text of film one is BRIEFS/LONG_ONE_V2.md (76 pictures, 20 clips, 21 sounds). List the shots that would lose their clip or picture and what moves there instead; the desk chooses. Mark the list NOT RULED YET.
3. Exactly one ask in a long film, written into the story, a third to a half in (LONG_ONE_V2, ONE ASK); the long writer orders one for every later film.
4. Joined films of our Shorts as often as enough new Shorts are there (12), not once a month. No word of the old court show anywhere.

## Open, in the order to do it
1. `set-one.json` is version 1: write it anew from LONG_ONE_V2.md; `tests/test_setone_file_24dec.py` counts the old numbers.
2. PUBLIC DOOR: `publicdoor.JUDGED_KINDS` (publicdoor.py:344) holds only "short", so no ordinary long video and no joined film can go public. A joined film needs a check of its own (its parts were each judged as Shorts: what is new are the joins, the opening, the end, sound level, length) and then its kind in that list. The judge's own version must not move: `python -c "from whatifs import filmjudge as F; print(F.version())"` before and after.
3. HOW MANY A MONTH: the cell SET_FILMS_MONTH (2, asked in setfilm.py:319) caps the sets' films, but nothing asks `governor.max_long_videos()`, which says how many long films the month's money and rules carry (January: one). It must be asked before a set's film is planned and before it is made.
4. THE FILM'S OWN MONEY: `setfilm.py:205` takes the makers but never calls `storypics._counted`, so the stop of a film (`StandIn._let`, `_may`) counts nothing and a lost answer could be bought twice. `governor.film_holds` (governor.py:724) is asked by storyrun.py:334 only.
5. THE NEW FIELDS OF A SHOT are ignored by setfilm.py: "reverse", "layers", "moves", "take", "near", "flip", "light", "effect", "lifted". storypics.make shows how each is made for a Short (storytake, storylayer, storyfx, storylift, storycut). They draw at 1080 x 1920: a wide film needs 1920 x 1080.
6. `storyshort.PICTURES, CLIPS` (storyshort.py:39: 8 and 7) are the price of a SHORT: a set's long film must not get that note (storyshort.py:432).
7. THE DASHBOARD: a set's film has no bar (dash.py:642 names no long video while stories run).
8. THE LABEL "altered or synthetic": check that a set's film answers it as the Shorts do (publish.py:55).
9. Planner: a field "thumb" (which shot is the thumbnail, which two or three words); today setfilm.py:188 takes the title's words.
10. Film two: the weak places are 2:24 to 2:40 and 4:09 to 4:39 (standing pictures, little happens). Short 3's title says "Your Ex", but the two are a couple.

## How to work here
- Read tests/test_set_film.py, test_set_judge.py, test_set_plan.py first: they show the whole road without a key.
- A test first, seen failing, then the least code. Files are ASCII with LF line ends. Never change filmjudge.GATES, the text inside a judge's version, or a cell that holds money.
- Checked for this branch: every file compiles. The tests of the sets on this joined code: see the section below.

## The tests of the sets on this joined code (24 Dec, 13:45 UTC)
- First run: 292 passed, 59 failed (setfilm.py read a price by a name that is gone; mended). Second run (GitHub 51591336174, six files): 129 passed, 14 failed.
- One real fault in it, mended in this commit: setplan.may_plan asked storyshort.first() for something it no longer takes, so the planner would have stopped at once (6 of the 14). It now asks whether the next story is one of the first list.
- Two old expectations, mended in the tests: a missing plant is a note now, no fault; Rs 976 carry 90 pictures at today's price of a look, and the cell SET_PICTURES_MOST still holds a film at 85.
- SEVEN FAILURES STAY until the files are written anew, all for one reason: set-one.json and set-two.json were written from older texts of their Shorts, so a borrowed moment is not there any more and MUM is described in other words. The code refuses both files (seen: "the file set-one.json is not used"), so until then no long film is made from them.
  tests/test_setone_file_24dec.py: the_file_is_read_and_only_the_money_holds_it, it_is_taken_from_its_file, its_people_are_letter_for_letter, a_moment_of_a_short_is_a_beat
  tests/test_settwo_file_24dec.py: the_file_is_read_and_only_the_money_holds_it, the_files_give_set_one_first, a_moment_of_a_short_is_a_beat
  The new text for film one is BRIEFS/LONG_ONE_V2.md. Do not weaken these tests: write the files so that they pass.
