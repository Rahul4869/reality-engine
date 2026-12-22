REPORT - THE DARK CLIP START (BEAT_BUILDER_BRIEF, part 1; 22 Dec 2026). Branch desk/clipstart-22dec from origin/main 844a592. Cost Rs 0.

WHAT WORKS NOW THAT DID NOT
- shortseat.FIRST_MARGIN is 6 (was 3): whatifs/org/shortseat.py:47. A first picture under 75 + 6 = 81 is made again in clear light BEFORE any clip
  is bought; before, 78 was enough, and a paid clip starts 3.6 to 5.4 grey darker than its picture (79.8 gave 74.3, under the film judge's 75).
- Live caller: shorts2.run -> make (shorts2.py:2121 -> :1554-1556, first_floor :1646). No cell switches it (none did); it runs while SHORT_SIGHTS_ON is on.
- The same constant is read where a picture 1 made again after the look over all pictures is taken or set aside (shorts2.py:1520).
- One remake as before; still under the floor = lifted by code to the floor (Rs 0, _lift_first), as before. No new hold: the hold before the clips
  still asks the cells (70 / spread 20), never the margin. CHECKED (tests test_change5, test_d4 stay green).
- filmjudge.GATES["frame0_light"] stays 75. The three version() values, before = after: filmjudge 6c6385c10ac3, stillsproof 6531934f93dd,
  topicgate fd6dc0647683. CHECKED.

TESTS (tests/test_clipstart_22dec.py)
- RED on main, for the right reason: a first picture at 79.8 kept as made (no remake in the list of purchases); 78 - 5.4 is under 75. 2 failed.
- GREEN after: 2 passed (the remake stands before the first clip in the order of purchases).
- Beside it, green: test_third_margin, test_stage1b, test_onepr_d (25 passed); test_update_shorts, test_s1d_look, test_pr14_short_pictures, test_onepr_g and test_picture_mend_15dec together: 71 passed, 1 failed (CHECKED). The one red, test_onepr_g::test_s1_the_name_mark_shows_at_its_moments_above_the_labels_and_nothing_else_moves, is red on plain origin/main 844a592 on this machine too, with the same numbers ((80, 135): this machine's stand-in font measures 0.6 of a pixel over the band): not from this change.
- The whole suite was not run here: it runs on GitHub when the pull request opens.

COST: at most one more picture a Short (about Rs 6), only when picture 1 lies between 78 and 81, or its spread between 23 and 26. The estimate
already counts one remake of frame 1 in every Short (costguard.py:198-203): no line changed. CHECKED.

SAID PLAINLY
- One constant serves two things: the spread of grey (SHORT_FIRST_CONTRAST_MIN 20) is now asked at 26 too, not 23. It was one constant before as well.
  How much spread a paid clip loses is NOT CHECKED.
- 6 covers the largest of the four measured drops with half a level to spare, not more. What the finished file loses AFTER the clip (its last
  encoding) was never measured on a paid clip: NOT CHECKED. FIRST_PICTURES.md itself advises pictures of 82 or more, one level above this.
- The four single measurements are on another machine: the papers give their smallest, their largest and one pair, and the comment says that.
- FOUND, not touched here: when the picture eye makes picture 1 again (shorts2.py:1565-1567), its light is read again but not held to this floor, so a
  darker second picture can still go to a paid clip. Mended for free in part 2 (branch desk/beat-22dec).

FILES OTHERS ALSO TOUCH: whatifs/shorts2.py (one docstring line, in first_floor), whatifs/org/shortseat.py (the constant and its comment).
