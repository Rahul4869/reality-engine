DUET JOB 49 REPORT - THE STILLS PROOF COUNTS AS PRODUCTION'S OWN COST WHILE NOTHING CAN PUBLISH WITHOUT IT (21 Dec 2026)

BRANCH duet/job49-proofprod from origin/main c568691. Cost: Rs 0 (no paid run, no workflow started; a push's own Checks only).

WHAT CHANGED (the least change; FILES as the job lists them)
- whatifs/governor.py extras_allowed: new kind="precondition". It reads publicdoor.judge_ready()[0] once (a local import). While the judge is NOT
  ready, the 90% guard of the cap and the growth allowance (GROWTH_ALLOWANCE_INR) are asked exactly as for "extra", and then it returns
  (True, "production's own precondition: nothing can publish until it passes") instead of asking _production_kept. Once the judge is ready it
  falls through to _production_kept, i.e. behaves exactly as "extra". If judge_ready raises, a WARN is logged and it is asked as an "extra"
  (the safe side). The cap, STILLS_PROOF_MOST_INR, filmjudge.run_bound and every other money stop are unchanged. No cell, no raise.
- whatifs/stillsproof.py calibrate (~205): the money ask is G.extras_allowed(most, kind="precondition").
- whatifs/filmjudge.py, proving/, shim/: not touched.

COMMITS
- 4da80e6 extras_allowed kind="precondition"; the stills proof's money ask uses it; tests/test_job49_proof_prod.py.
- this report.

TESTS (tests/test_job49_proof_prod.py, WI_FAKE=1 from the repo root)
RED on a git-archive copy of c568691 (3 failed, 7 passed), GREEN after (10 passed):
- RED->GREEN judge not ready + production short: "precondition" allowed, "extra" refused "paused to protect production".
- RED->GREEN the real judge_ready with no calibration row (LEGACY off) is False, so "precondition" passes and "extra" does not.
- RED->GREEN stillsproof.calibrate asks extras_allowed(STILLS_PROOF_MOST_INR, kind="precondition").
- GREEN before and after (guards that the old behaviour stays): judge ready + production short -> "precondition" == "extra", refused;
  growth allowance used -> both refused (judge ready and not); 90% guard -> both refused (judge ready and not); with room "extra" is (True, "ok")
  unchanged; a judge that cannot be read -> "precondition" == "extra". They pass on the old code because an unknown kind already fell through
  to the "extra" path; they pin that "extra" is unchanged and that "precondition" never escapes the guard or the allowance.
Nearby suites, GREEN after: test_v94a, test_job45_stills_gate, test_s1j_calibrate, test_duet20_f12_blind_door, test_patch1_selfgrow,
test_v12_ladder, test_v12_repair_4, test_v12_craftbook_f309, test_audit_15dec, test_job49_proof_prod: 266 passed.
The whole suite: GitHub's Checks on the push (the local whole suite has hit the workspace's 2-hour limit before).

BEFORE "ABOUT TO MERGE": origin/main had not moved (c568691), so the merge was a no-op; python tools/gen_docs.py changed nothing.

WHAT THE DESK SHOULD KNOW
- While the judge is not ready, the stills proof can now spend up to its Rs 100 bound out of the month's growth allowance even when the month's
  production room is short; that is the point of the job (the door no longer blocks production's own precondition). The 90% guard and the
  allowance still stop it.
- The stills proof run itself is still not started; this job starts nothing. Whoever starts calibrate mode stills next should see the door say yes
  if the allowance and the guard have room.
- governor.py already held 2 non-ASCII characters on main (lines 28 and 229, the rupee sign in docstrings); this job added none and did not touch them.

LEFT: nothing of the done line. The merge is the owner's tap.
