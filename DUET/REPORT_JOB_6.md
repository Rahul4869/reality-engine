CREDIT: USD 16 of 500 used (the last reading the coordinator gave me, 11 Dec 06:50 UTC; I cannot read the meter myself)

# DUET job 6 - the first real run, proven on Linux: report

Started from: b570d4f (the newest head of week-10dec at the time, equal to week-10dec-join), branch duet/first-run.
Linux (Ubuntu 24.04, 4 cores), Python 3.11. 11 Dec 2026.

## Findings, the most serious first

1. research.yml:run could not reach the owner or check a build: it lacked GH_REPO (notify.py:132, builds.py:17), a GitHub token
   (builds.py:10, via execute._verify_build -> builds.pr_state) and WA_TOKEN / WA_PHONE_ID / OWNER_WA (wa.py:7,37,38, via
   runner._cap_message -> notify.send). Its timeout (15 min) was shorter than one overhead batch wait (ORG_BATCH_WAIT_MIN 20,
   palace.py:572) plus 10. Mended (049f189, fd04a5b). FOR THE DESK TO JUDGE: the mend hands GH_MERGE_TOKEN to the research
   job, which reads web pages through models. It is the token builds.pr_state already reads; the job runs no model-written
   code, but a narrower read-only token would be safer if one exists. Revert 049f189's GH_MERGE_TOKEN line if you disagree;
   the new test then names it red, by design.
2. An Approve tap releases a Short inline (specials.approve -> release.approved -> release.short), but dash.yml:act,
   whatsapp.yml:inbound and pipeline.yml:owner_inbox lacked META_PAGE_KEY (publish.py:711): Instagram and Facebook were recorded
   "not connected" and never retried. Mended (cb78130).
3. repair.yml:repair lacked GH_REPO (builds.py:17): the default repair route through claude-build.yml could never start, so
   every repair fell back to the API route. Mended (c3c49fb).
4. sheets.yml:sheets lacked GEMINI_KEY; every sheet image is a Google image call (anim.py:137, from sheets.py:154). Mended (3594074).
5. brief.yml:run: 20 min against a 40 min batch wait (BATCH_MAX_WAIT_MIN; ask_batch at manage.py:1834 has no max_wait_min).
   Mended to 60 (3f8a3ea).
6. Missing modules: none in any job at b570d4f (the 6 Dec cv2 fault is already mended on this line).

## The table (state at b570d4f)

| Job (file:line of timeout-minutes) | Missing modules | Missing env names | Time limit vs code wait |
|---|---|---|---|
| pipeline.yml:tick (:20) | none | none | 15; no wait - OK |
| pipeline.yml:owner_inbox (:81) | none | META_PAGE_KEY (whatifs/publish.py:711) - mended pipeline.yml:104 | 10 - OK |
| pipeline.yml:produce (:116) | none | none | 340 vs 40+10 - OK |
| pipeline.yml:release (:184) | none | none | 60 - OK |
| preprod.yml:due (:13) | none | none (CF_* judged: NEVER list) | 10; --check returns at preprod.py:28 - OK |
| preprod.yml:preprod (:51) | none | none | 330 vs 285+30+10 = 325 - OK, 5 min spare |
| special.yml:due (:25) / special (:66) | none | none | 10 / 60 - OK |
| dash.yml:act (:14) | none | META_PAGE_KEY (publish.py:711) - mended dash.yml:42 | 10 - OK |
| whatsapp.yml:inbound (:14) | none | META_PAGE_KEY - mended whatsapp.yml:41 | 10 - OK |
| research.yml:run (:14) | none | GH_REPO (notify.py:132, builds.py:17), GH token (builds.py:10), WA_TOKEN/WA_PHONE_ID/OWNER_WA (wa.py:7,37,38) - mended research.yml:26-30 | FAULT 15 < 20+10 (palace.py:572, ORG_BATCH_WAIT_MIN) - mended to 30 |
| sheets.yml:sheets (:13) | none | GEMINI_KEY (anim.py:137) - mended sheets.yml:23 | 40 - OK |
| brief.yml:run (:14) | none | none | FAULT 20 < 40+10 (manage.py:1834, BATCH_MAX_WAIT_MIN) - mended to 60 |
| learn.yml:run (:14) | none | none | 60 vs 40+10 - OK (sum risk: 10 overhead roles) |
| trends.yml:run (:14) | none | none | 30 vs 20+10 - OK, no spare |
| repair.yml:repair (:14) | none | GH_REPO (builds.py:17) - mended repair.yml:25 | 350 - OK |
| checks.yml:guard_and_rehearsal (:45) | none (real-voice imports judged: the step sets WI_FAKE=1, checks.yml:112) | offline | 350 |
| setup, voices, bakeoff, fix, floorkit, firstrun, preview, decide, upload_check, wa_setup, ready_mail, claude-build report, already_green, google_signin | none | none | OK |
| restore.yml:restore (:14) | inline `python -` script, not walked | - | 10 |

How item 1 was found (dynamic): a clean venv per job, built from exactly that job's pip lines; every repo module reachable from
the job's entry command imported (ast walk of whatifs.* imports, including imports inside functions, real and fake paths), and
every third-party import statement in them, with sockets blocked. `python /home/claude/job6/dyn.py`: 37 (job, command) entries,
all `[]` (e.g. `pipeline.yml:produce produce $SLOT [heavy] mods=147 stmts=115 []`). Negative control: the tick's modules in a
requests+numpy venv gave 65 failures (PIL, cv2), so the method does catch the 6 Dec kind of fault.

## The new test: tests/test_workflow_installs.py (6 tests, static, no network, about 7 s)

It fails when a reachable third-party import is not installed by the job that runs it, a pip package is unknown, an env name the
code reads is not passed and not judged, a judgement in its ACCEPTED table has gone stale, or a code wait plus 10 min outlasts
the job's timeout-minutes. A self-test plants four faults and each comes out red: the 6 Dec fault (tick without opencv), sheets
without GEMINI_KEY, brief back at 20 min, an unknown package. tests/test_job_imports.py (which runs hand-written-pip jobs in
fake mode) is kept; this test adds requirements.txt jobs, imports inside functions on paths it does not run, env names and waits.

- RED at e0578eb (the test alone, before the mends):
  `/home/claude/venv311/bin/python -m pytest tests/test_workflow_installs.py -q -p no:cacheprovider`
  -> `2 failed, 4 passed in 7.80s` (32 env lines missing; brief 20 < 40 + 10; research 15 < 20 + 10).
- GREEN at 83b6cf0: same command -> `6 passed in 7.06s`.

## Commits (oldest first)

- e0578eb tests/test_workflow_installs.py added alone (the red before).
- 3594074 sheets.yml:23 passes GEMINI_KEY.
- c3c49fb repair.yml:25 passes `GH_REPO: ${{ github.repository }}`.
- 049f189 research.yml:26-30 passes GH_REPO, GH_MERGE_TOKEN, WA_TOKEN, WA_PHONE_ID, OWNER_WA.
- cb78130 META_PAGE_KEY added to pipeline.yml:104 (owner_inbox), dash.yml:42 (act), whatsapp.yml:41 (inbound).
- 3f8a3ea brief.yml:14 timeout-minutes 20 -> 60.
- fd04a5b research.yml:14 timeout-minutes 15 -> 30.
- 83b6cf0 the test's row in docs/CURRENT/ENFORCEMENT_MATRIX.md (`pytest tests/test_v111_enforce.py -k matrix` -> 1 passed).
Every secret name added is already used by other workflows of the repository; no value was added anywhere.

## Other test files run after the mends (last lines)

- tests/test_safety.py: 38 passed (it first caught a trailing comment on the sheets.yml secret line; the comment was moved to its
  own line in that commit before any push).
- test_v83, test_pr10_machine_time, test_af_L7b, test_v891: 113 passed.
- test_safety, test_v94a, test_finish_7dec_b, test_v83: 126 passed.
- tests/test_job_imports.py: 3 passed. The sheets.yml pinning test (test_v12_f318) passed beside the new test.
- `python tools/plan_guard.py`: GREEN.
- The whole suite and the rehearsal were NOT run on this branch (job 9 runs them on the line).

## Could not install or run

- download.pytorch.org (the CPU index) was refused by this machine's network (403); torch came from PyPI through
  requirements.txt instead, so the CPU build itself is unproven.
- apt lines, espeak-ng and the ffmpeg action (no root); skia-python venv; the 6 Dec commit (shallow clone; the self-test plants
  that fault instead).

## Seen elsewhere (listed, not mended)

- `python tools/gen_docs.py` on b570d4f leaves a diff in docs/CURRENT/SYSTEM.md (film_stranger, short_stranger, 103 checks):
  the line's generated doc is stale. Not mine; not committed.
- The repair job also reads WA_* and CF_* when it tells him about a repair; without them it falls back to e-mail. Left out on
  purpose: that job runs model-written code. Judged in the test's ACCEPTED table, so adding them turns it red on purpose.
- learn.yml (60 min) can reach 10 overhead roles and trends.yml (30 min) 3, each allowed a 20 minute batch wait: one wait fits,
  several in a row would not. The test judges the longest single wait, not the sum.
- preprod has 5 minutes to spare, and PREPROD_JOB_MAX_HOURS has no upper bound in code: a Sheet value of 6 outlasts the
  330-minute job.
- During the pinned tests this machine's network refused connections to trends.google.com (a live feed) - in fake mode. Also
  seen in job 1; source not traced.
