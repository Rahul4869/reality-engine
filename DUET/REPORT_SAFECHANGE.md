# REPORT_SAFECHANGE - a change the machine makes by itself is watched, one at a time, and taken back (desk/safechange-22dec, 22 Dec 2026)
Cut from desk/judgetops-22dec (aed8cea6). Nothing paid, no key read, no workflow started, no pull request. Line numbers are this branch's. All line numbers and tests CHECKED unless marked.
**version()**, before = after: film judge `c04ef0628d56`, stills look `59b803e247a5`, topic gate `fd6dc0647683` (design look `4d220c34ea66`). `STILLS_PROOF_MOST_INR` is 100 in both places (core.py:1523; the one-time move reads it, stillsproof.py:256).

## What works now that did not (code | live caller | switch, default)
1. **The watch sees Shorts.** changes.py:301 `watch`, back by :262 `take_back` | daily learn.yml -> cli.py:59 -> org/risk.py:593 | `SHORT_WATCH_ON` TRUE. 5 to 10 Shorts after a change against up to 20 before: passed by the film judge at the first try, pictures made again. Views never count.
2. **One change at a time.** changes.py:73 `may_start` | drift.py:1617, steward.py:534 and :567, clips.py:278, reproof.py:213, brain.py:96, org/execute.py:906 | `ONE_CHANGE_ON` TRUE, queue in `CHANGE_QUEUE`. A dead model never waits; his own tap never waits.
3. **A refused topic once more with the old model.** changes.py:228 `second_try` | shorts2.py:2071 | `OLD_MODEL_RETRY_ON` TRUE. Now also for a new clip maker's frozen Short.
4. **The machine itself.** `packages.lock` (exact versions) on every pip line, ubuntu-24.04 named; newest.yml tries the newest once a month without a key, tools/newest.py:140 `offer` = one pull request, his Merge; end dates: drift.py:1976, :1992 (weekly) | `NEWEST_ON` TRUE.
5. **"Go back" for a code change.** builds.py:536 `went_bad` | tools/repair.py:141 (every failed job), shorts2.py:2263 (first Short after a merge lost) | `GO_BACK_ON` TRUE. One card, one tap, then his Merge.
6. **A change log.** changes.py:135 `lines` | dash.py:716 -> his page, "What the pipeline changed by itself". Costs come from the one cost model.
7. **Three holes the planted upgrades found**, closed: frozen clips (changes.py `read`), a newer ElevenLabs voice was taken at once, untested (eleven.py:109 `_newer` | every voice take; cell `ELEVEN_IDS` {}), a fall with no change of ours (changes.py:283 `fall_alone` | the same watch).

## Rupees a month: 0 more
The watch, book, trial, log and "Go back" are free. A second try takes the place and the money of the refused Short; the month's count and every cap stay.

## Planted bad upgrades (tests/test_safechange_upgrades.py, offline)
| Planted | Caught by | After how many Shorts | Old one back | He is told |
|---|---|---|---|---|
| writes worse | its shadow test; if it fools that, the watch | 0; else 5 to 10 | yes | no; else once |
| good text, broken form | the form test | 0 | never left | no |
| dies on day 5 | its first "not found" answer | 0 | yes, at once | once |
| four times the price | the price rule (better AND the plan holds it) | 0 | never left | no |
| same name, answers differently | the watch, at every 10th Short | 10 to 20 | **no: it no longer exists** | once a month at most |
| clip maker, clips stand still | the file gate holds each film; the watch | 2 to 3 | yes, topic made again | once, beside one line a held film |
| new voice, says numbers wrongly | it never speaks without his tap; then the watch | 0; after his tap 5 to 10 | yes | one card; once more if it goes back |
| package changes the picture size | the trial's size test, red | 0 | never left | no |

MEASURED by simulation: a change that harms nothing is undone about 1 time in 20 (clip maker: 1 in 100 when 1 film in 20 stands still anyway). First-try passes falling from 80 to 20 of 100 are caught 89 times in 100, to 40 only 54. The no-change-of-ours look: 72 and 30 in 100 per ten Shorts, false alarm 1 in 250. Three Shorts a week: 5 Shorts are about 12 days.

## NOT caught, plainly
- **A film judge that changes under its own name.** Its planted faults run only in its paid proof, so a softer judge would pass worse films and nothing would say so.
- **Small or slow falls** (80 to 60 of 100), and films the judge likes and viewers do not: views never take a change back.
- **A wrongly spoken number.** No code hears it; only the stranger's ear and the film judge may. A voice changed under its own name: the same. When fal takes the old voice away, the newer one speaks at once, unheard, and there is no way back.
- A package that changes sound or speed a little: the trial looks at sizes, colours and the free rehearsal. Long videos: the watch reads Shorts only.
- **Python 3.12 is the end of the automatic road (support to Oct 2028)**: our own bounds (numpy <2.1, torch <=2.15.0, transformers <=4.57.6, kokoro 0.9.4) need a builder after that.

## Tests, red first then green
watch 13, book 15, again 10, machine 19, parts 3, back 15, log 6, upgrades 20 (tests/test_safechange_*.py): 101 passed. A job of its own runs the monthly offer under its own packages (test_job_imports). The planted tests of what existed already were green at once; a good model that IS taken stands beside them.
- Neighbours on the finished code of points 1 to 7: 1,200 passed, 0 red (money, strategy, learning, judges, messages, steward, repairs, all of the above). In three more parts, run after point 7 first stood: 1,165 passed, 14 red, each read: 5 mended here (the sales package lacked packages.lock; the monthly job stood in no import test), 1 hung on the clock (red whenever a job's time holds "123", so all of 23 January: mended), 8 old. Free small rehearsal GREEN (before the last two small mends). Plan Guard GREEN.
- Moved by design: the old image and pin tests (m0_workflow, pr10_machine_time, safety, v12_drift), one count (v12_owner), and five tests that make two changes inside four weeks (models_22dec 2, reproof 1, v12_ms1 2: `ONE_CHANGE_ON` FALSE there).
- **Red and not mine**, the same on the start commit: 7 of test_job2b_tick `test_a_tick_with_work_due_starts_it...`, and test_v12_b10 `test_every_job_that_uploads_the_crash_record_names_where_it_is` (main has mended it).

## Not checked, for the desk, and what the papers had wrong
- NOT CHECKED: the live Sheet, a real model, a real run of newest.yml, the whole suite (GitHub, on a pull request), whether GH_MERGE_TOKEN may change workflow files (a refusal is told once a year).
- A pip line that comes in from another branch needs ` --constraint=packages.lock`, or tests/test_safechange_machine.py is red. A dry merge into today's main (git merge-tree) meets one conflict: keepalive.yml.
- desk/learn-22dec: its trials must ask `changes.may_start` and `note(..., "trial", ...)`; nobody calls that kind yet. Same files also in firstpic, outside, forever, mends (shorts2, manage, notify, eleven, brain).
- Protected files changed: core, models, builds, repair, execute, memos, clips, eleven, drift, reproof, org/risk, shorts2. New on that list: changes.py, newest.py, packages.lock.
- The papers list what is good already; they did not know that a newer ElevenLabs voice was taken at once, untested, and that a new clip maker is picked by price and rank, not by a test of ours (clips.py:280).
