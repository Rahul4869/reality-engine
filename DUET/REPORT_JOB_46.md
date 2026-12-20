DUET JOB 46 REPORT - MAIN IS RED (20 Dec 2026)

RESULT: the cause is NOT in tests/conftest.py and NOT a test-order leak. The job stopped at its own stop line ("If the cause
is elsewhere, stop and write it in the report before touching another file"); the owner then answered "Fix it" (20 Dec,
07:04 UTC) to the test fix below in tests/test_v12_money.py. tests/conftest.py is unchanged.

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

THE FIX (commit 26a7d3a, then replaced by 4d16fdc on the owner's ask at 08:02 UTC; outside this job's FILES)
26a7d3a planted the slot count on the test's own day. The owner then asked why the PLAN check (whatifs/shorts2.py:1630-1637)
did not stop a plan Rs 5,000 too dear, on the real clock at 20 Dec 05:30 UTC.

The answer (CHECKED with a spy inside the test, outside the repo): the plan check DID run, and it was right.
- shorts2.py:1630 est2 = est_inr(fmt, pl) = Rs 5,089; 1631 est2 > est (Rs 106); 1632 ok, why = _budget_ok(est2).
- shorts2.py:271 left = max(0, min(G.episodes_left_this_month(), G.max_long_videos() - G.long_videos_this_month()))
  = min(1, 4 - 0) = 1: episodes_left_this_month() reads the real US Eastern calendar (PUBLISH_DAYS Sat; only Sat 26 Dec left).
- shorts2.py:272-273 room = Rs 5,649 - Rs 5,089 = Rs 560 >= 1 x Rs 411 kept -> (True, "Rs 560 left after this, Rs 411 kept
  for 1 long slot(s)"). The month really could pay it and still keep money for every long video it can still publish.
- So it is NOT a leak in the code, and whatifs/ is unchanged. In production run() is always called without `now` (no caller
  passes one; run uses now_utc()), so the gate and the run read the same day. The one mismatch is test-only: run() takes a
  planted `now` that _budget_ok (line 271) does not pass on. The test's own Rs 5,000 margin was the fault.

The test now (4d16fdc), so it proves the plan check and no calendar day can change it:
- the plan costs more than ALL of the month's production room (est_inr + production_room_inr() + 1 when a plan is given),
  so it is refused with any number of long slots kept, 0 included;
- both _budget_ok calls are recorded: the first (the format's estimate) must PASS, the second (the plan) must FAIL, the plan
  is dearer than the first estimate, and run()'s answer must be the plan check's own words; plus, as before, the
  {"ok": False, "skipped": "budget", "why", "id"} answer (only the plan check returns an "id"), no clip bought, the row
  FAILED (money: ...).
Proof:
- red with the plan check removed (shorts2.py:1631 made `if False and ...` in a scratch copy): KeyError 'id', the Short went on
  to the clips
- green at 1 Dec 06:00, 20 Dec 04:30, 20 Dec 05:30, 27 Dec 12:00, 2 Jan 2027 12:00 UTC and on the real clock
- the whole tests/test_v12_money.py: 34 passed
- no test pins that function's source; ASCII only, LF only

SHARD 1 AS CHECKS.YML RUNS IT (RE_SHARD=1/6, WI_NO_SKIPS=1, 1082 tests)
- clean main cfe8803 (git-archive copy): 1 failed (this test, KeyError 'id' at :349), 1080 passed, 1 skipped, 1:20:38
- with 26a7d3a (the first fix): 1081 passed, 1 skipped, 1:19:50
- with 4d16fdc (the test that proves the plan check): this head's Checks run (all six parts), and a local run (in the
  ABOUT TO MERGE comment)
- the 1 skip both times: tests/test_dash_panel.py::test_home_stays_within_its_height_at_390_and_no_view_scrolls_sideways_at_360
  (no headless Chrome on this machine; GitHub's runner has it). It sets exit code 1 under WI_NO_SKIPS here only.

THE REST OF THE SUITE
- python tools/gen_docs.py: no change. python tools/plan_guard.py: GREEN.
- Shards 2 to 6: run by the pull request's own Checks (on cfe8803 they were green at 05:02-05:59 UTC, after the New York
  midnight). Their result is in the "ABOUT TO MERGE" comment on the pull request.

COST: USD 0 spent on paid calls (WI_FAKE=1, no workflow started by hand; the pull request's own Checks run only).
