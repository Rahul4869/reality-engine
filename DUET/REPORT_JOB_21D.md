CREDIT: USD 302 of 500 used

# JOB 21 PART D, ROUND 1 - FINAL HEAD 5 (42eaeb41), the checks as checks.yml runs them

## REDS SO FAR (pushed early; the six shards are still running)
FINAL HEAD 5 is RED on the date, today, on every machine: the 4 tests of 21A, unchanged in this commit.
Run alone on a clean copy of 42eaeb41 (13 Dec, real clock, WI_NO_SKIPS=1, no fonts folder, Python 3.11.18):
- FAILED tests/test_joinb.py::test_j7_guard_d_when_the_reserves_free_part_is_under_the_repairs_need_the_card_goes_out_at_once
  tests/test_joinb.py:306: AssertionError: 721.1 (assert 721.1 < 148.5) - shard 5
- FAILED tests/test_partb_to.py::test_to1b_a_build_the_1st_cannot_start_either_gets_one_card_with_the_budget_that_holds_it
  tests/test_partb_to.py:152: assert (not True) - shard 4
- FAILED tests/test_partb_to.py::test_to1g_a_repair_the_room_does_not_hold_gets_the_choice_at_once
  tests/test_partb_to.py:178: assert not True - shard 6
- FAILED tests/test_partb_to.py::test_to1_the_budget_said_really_holds_the_build
  tests/test_partb_to.py:186: assert (None) - shard 3
Cause: the build room counts the long-video Saturdays (US Eastern) and days left in the month from the real clock
(whatifs/governor.py:323-345, 358-366, 871-895); the tests were tuned on 12 Dec. Full analysis: DUET/REPORT_JOB_21A.md, A3 (0).
MEND: the test-only patch in 21A applies to 42eaeb41 unchanged (git apply --check passes; the four files are identical to d5c3d11).
Shards 5 and 6 already show one F each in the running suite.

The full shard results, the fonts step and the rehearsal follow in this file when the shards end.
