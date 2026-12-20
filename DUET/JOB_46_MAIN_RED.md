DUET JOB 46 - MAIN IS RED: fix the test-order leak (first in the merge order). Read DUET/QUEUE_RULES.md first.
MODEL: Opus. STOP: USD 40. START: now. BRANCH: duet/job46-mainred from origin/main.
FILES: tests/conftest.py only. If the cause is elsewhere, stop and write it in the report before touching another file.
FACTS (help desk 3, CHECKED with gh, 20 Dec): Checks on main cfe8803 (after #31) FAILED; 03ff925 (after #32) was green.
The red: tests/test_v12_money.py::test_a_short_whose_real_plan_the_month_cannot_pay_is_not_made_and_no_picture_is_paid,
KeyError 'id' at :349, in shard 1. #33 fails the same test. #31 touched only filmjudge.py and its own test, but adding tests moved
the shard split. LIKELY cause (INFERRED): an import-order leak that stage 1b fixed in tests/conftest.py (its commit db5faa7 imports
"from whatifs import art as _art" before any test); main's conftest lacks it (CHECKED by grep).
STEPS
1. Reproduce shard 1 as .github/workflows/checks.yml runs it (its RE_SHARD / WI_NO_SKIPS settings, same test order): RED first,
   with the KeyError. If it does not go red, run the failing test after the shard's earlier files to find the leaking file.
2. The least fix: cherry-pick only the conftest line(s) of db5faa7 (git show db5faa7 -- tests/conftest.py), or the smallest
   equivalent. Shard 1 GREEN. The failing test alone stays green.
3. The whole suite as checks.yml runs it (all shards, plus its steps outside pytest). Push. Open ONE pull request to main titled
   "Main red: the test-order leak fixed in conftest (Duet job 46)", then comment "ABOUT TO MERGE <head sha>" on it. Do not merge.
REPORT: DUET/REPORT_JOB_46.md on the branch (the red reproduced, the fix, every shard's result).
