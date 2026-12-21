DUET JOB 49 - THE STILLS PROOF COUNTS AS PRODUCTION'S OWN COST WHILE NOTHING CAN PUBLISH WITHOUT IT. Read DUET/QUEUE_RULES.md first.
MODEL: Opus. STOP: USD 25. START: now. BRANCH: duet/job49-proofprod from origin/main.
FILES: whatifs/governor.py (extras_allowed only), whatifs/stillsproof.py (its one money ask, ~205), tests/test_job49_proof_prod.py.
FACTS (CHECKED in his Run_Log, 21 Dec 10:28 UTC): calibrate mode stills was refused by the money door: "paused to protect production
(Rs 4388 left after this, Rs 4631 needed for 1 video(s) and 10 Short(s))" (governor._production_kept, ~303, reached from
extras_allowed(kind="extra") at stillsproof.py ~205). But publicdoor.judge_ready needs a passing stills proof row, so while it is
missing NO Short can go public: the door protects production by blocking production's own precondition (items 852, 776).
DONE (least change; the desk's decision, help desk 3's reading):
- extras_allowed gains kind="precondition": the same checks as "extra" (the 90% guard of the cap, the growth allowance
  GROWTH_ALLOWANCE_INR) EXCEPT _production_kept, and ONLY while publicdoor.judge_ready() is False (nothing can publish). Once the
  judge is ready, "precondition" behaves exactly as "extra". The cap, the run's own bound (STILLS_PROOF_MOST_INR, run_bound) and
  every other money stop are unchanged. No cell, no raise.
- stillsproof.py's money ask uses kind="precondition". filmjudge.py is NOT touched.
Tests: judge not ready + production short -> allowed (inside allowance and guard); judge ready + production short -> refused as
before; allowance used -> refused; 90% guard -> refused; kind="extra" unchanged in all four.
PR TITLE: "The stills proof counts as production's own cost while nothing can publish without it (Duet job 49)". Then comment
"ABOUT TO MERGE <head sha>". Do not merge. Do not start any workflow.
