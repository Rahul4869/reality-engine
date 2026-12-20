DUET JOB 46 REPORT - MAIN IS RED (20 Dec 2026)

RESULT: the cause is NOT in tests/conftest.py and NOT a test-order leak. The job stopped at its own stop line ("If the cause
is elsewhere, stop and write it in the report before touching another file"); the owner then answered "Fix it" (20 Dec,
07:04 UTC) to the one-line fix below in tests/test_v12_money.py. tests/conftest.py is unchanged.

WHAT IS RED
tests/test_v12_money.py::test_a_short_whose_real_plan_the_month_cannot_pay_is_not_made_and_no_picture_is_paid, KeyError 'id' at :349.

THE CAUSE (CHECKED): a real-calendar date in the test, not a test-order leak
- The test fails ALONE on clean main cfe8803 (a git-archive copy, WI_FAKE=1, python 3.11 with the Checks' pinned packages),
  so no earlier test file is needed to turn it red.
- With the clock planted (time-machine, outside the repo): passes at 19 Dec 12:00, 20 Dec 00:30, 02:00, 03:00, 04:00 and 04:30
  UTC; FAILS at 20 Dec 05:00, 05:30 and 06:00 UTC. The edge is 05:00 UTC = 00:00 in New York on Sunday 20 Dec.
- Why: SH.run passes its planted `now` to nothing in the money gate. shorts2._budget_ok() calls
  governor.episodes_left_this_month() with no `now`, so it reads the REAL calendar on the US Eastern clock. PUBLISH_DAYS is Sat.
  Read inside the test (a spy, outside the repo):
    20 Dec 04:30 UTC: 2 Saturdays left (19, 26) -> "Rs 560 left after this, Rs 821 kept for 2 long slot(s)" -> refused (green)
    20 Dec 05:30 UTC: 1 Saturday left (26)     -> "Rs 560 left after this, Rs 411 kept for 1 long slot(s)" -> ALLOWED
  The plan Rs 5,000 dearer is then let through, the Short goes on to the clips (animate is faked to nothing), ffmpeg finds no
  c0.mp4, and run() returns a dict without "id" -> KeyError at :349.
- It stays red from 00:00 New York time 20 Dec until 31 Dec (one Saturday left; on 27-31 Dec episodes_left_this_month gives
  max(1, 0) = 1). On 1 Jan 2027 it turns green again by itself (5 Saturdays).
- The art import of db5faa7 does not change it: with that line in a copy of conftest the test still passes at 04:30 and
  fails at 05:30 UTC.

WHY 03ff925 LOOKED GREEN
The Checks run on 03ff925 (04:26 UTC) did not run the suite: already_green answered seen=yes (the same tree was tested green
earlier, before the New York midnight) and guard_and_rehearsal was skipped. The next real run (cfe8803, shard 1 started
05:02 UTC) was the first after 00:00 New York time. #31 did not cause it; #33 and #28 fail it for the same reason.

THE LEAST FIX (commit 26a7d3a, made on the owner's "Fix it"; outside this job's FILES)
One line in tests/test_v12_money.py, in that test, after `_bench(...)`:
    left = G.episodes_left_this_month; monkeypatch.setattr(G, "episodes_left_this_month", lambda now=None: left(now or DEC + dt.timedelta(hours=5)))
The gate then counts the long slots left on the test's own day (1 Dec: 4 Saturdays), whatever the real date. Production
code is unchanged. Proof:
- red before (clean main, real clock 20 Dec): 1 failed
- green after at 20 Dec 04:30, 20 Dec 05:30, 27 Dec 12:00, 2 Jan 2027 12:00 UTC and on the real clock: 1 passed each
- the whole tests/test_v12_money.py with it: 34 passed
- no test pins that function's source (grep tests/ for test_v12_money: imports of market/_covered/_summary and comments only)
- ASCII only, LF only

SHARD 1 AS CHECKS.YML RUNS IT (RE_SHARD=1/6, WI_NO_SKIPS=1, 1082 tests)
- clean main cfe8803 (git-archive copy): 1 failed (this test, KeyError 'id' at :349), 1080 passed, 1 skipped, 1:20:38
- with the fix: 1081 passed, 1 skipped, 1:19:50
- the 1 skip both times: tests/test_dash_panel.py::test_home_stays_within_its_height_at_390_and_no_view_scrolls_sideways_at_360
  (no headless Chrome on this machine; GitHub's runner has it). It sets exit code 1 under WI_NO_SKIPS here only.

THE REST OF THE SUITE
- python tools/gen_docs.py: no change. python tools/plan_guard.py: GREEN.
- Shards 2 to 6: run by the pull request's own Checks (on cfe8803 they were green at 05:02-05:59 UTC, after the New York
  midnight). Their result is in the "ABOUT TO MERGE" comment on the pull request.

COST: USD 0 spent on paid calls (WI_FAKE=1, no workflow started by hand; the pull request's own Checks run only).
