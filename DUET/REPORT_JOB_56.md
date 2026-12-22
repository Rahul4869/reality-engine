# DUET JOB 56 - REPORT (22 Dec 2026)

Branch `duet/job56-firstfive`: made from `origin/desk/variety-22dec`, `origin/desk/measure-22dec` merged into it (clean), later `origin/main`
(b0a4b98) merged into it (clean). Model: Opus. No paid run, no workflow started by hand, no merge, no key or personal detail anywhere.
Files touched: `whatifs/formats.py`, `whatifs/lifetime.py`, `whatifs/coldstart.py`, `whatifs/core.py`, `whatifs/manage.py`,
`tests/test_job56_first_five.py` (new), five tests that pin a changed line (each with a comment), `docs/CURRENT/SYSTEM.md` (generated), this report.
`whatifs/filmjudge.py`, `whatifs/stillsproof.py`, `shorts2.py`, `publicdoor.py`, `cli.py` and every workflow are untouched.

## Commits
| commit | what |
|---|---|
| a4a3fac | the tests of the five items, alone (red before each item) |
| fe96d0b | item 1: form D's title is the plain what-if question; the first spoken sentence stays a statement |
| 5d6203e | item 2: form D's condition scene shows the impossible thing itself, big, at second 0 |
| 34fc772 | item 3: each Short read at 48 hours in three steps; COLD_VIEWS_48H 100 -> 900; PACE_WPS_MAX 3.2 -> 3.1; the one upgrade step |
| 0b48b00 | item 4: WINNER_FLOOR_VIEWS 1000 -> 1500 |
| (merge) | origin/main into the branch |
| a06fa88 | `python tools/gen_docs.py` (one setting more) |
| (merge) | origin/main (2e11ff7) into the branch again |
| 449ebdb | `python tools/gen_docs.py` again |
| (this) | this report |

## Red, then green
Each item's tests were run on a `git archive` copy of the commit before the item's commit (with the final test file copied in) and on the item's commit:

| tests | before | after |
|---|---|---|
| `-k test_1_` | 2 failed, 2 passed | 4 passed |
| `-k test_2_` | 1 failed | 1 passed |
| `-k test_3_` | 9 failed, 1 passed | 10 passed |
| `-k test_4_` | 1 failed, 1 passed | 2 passed |

The tests that pass before are guards the job asked for that already held: "a form D title with ? raises no issue", "formats A, B, C unchanged",
"one of them at 950: off" and "1,600 with its other bars met: one order".

## 1. Form D's title is the plain what-if question
Done: form D's brief now says the title asks the premise as ONE plain question, 'What if ...?', in everyday words, to the viewer ('you' or 'your'),
naming the thing and never giving its answer away. The JSON line keeps `"title": "<= 60 characters, the plain question"` and "the thing the title
asks about" (the two words that turned it back into a statement are gone). The first SPOKEN sentence: "the title asks, the first SPOKEN sentence is a
statement, never a question". The promise words on screen are unchanged.

DIFFERS FROM THE JOB TEXT: the job says "the first spoken sentence as a question still raises one". No check raised one before this job (git grep:
no form-D check reads a "?" in the first sentence). So I added ONE advice line to `formats.variety_issues` (form D's own advice for the writer's fix
rounds, never a gate): "THE FIRST SENTENCE IS A QUESTION: ... the first spoken sentence is a statement ...". It sits in formats.py, form D only,
but it is code, not text - say if you want it out.

Every place that could turn the title back into a statement or hold it:
- `formats.short_brief` (form D branch): turned the JSON title into "the plain statement, no question mark" - CHANGED (item 1).
- `formats.TITLE_STATEMENT` / `formats.title_text`: hold A and C only; D is not in them - nothing turns D's title. No change.
- `shorts2.title_form`: returns "" for a format not in TITLE_STATEMENT, so D never draws the statement arm. No change (file not mine anyway).
- `shortab.story_report` (the contract's short_story): its title checks run only for ending "whole" (C) and "next_day" (B); D ("counted") has none. No change.
- `shorthook` (the first-line judge and rewrite): touches only the first spoken sentence, never the title. No change.
- `contract`: no check reads a "?" in a form-D title. No change.
- `packaging.short_titles` (the packager's optional title pick): line 364 drops every ALTERNATIVE title with a "?" for form D (the premise and the
  first line). The Short's own title (title 1) is kept as written, so nothing is held or rewritten - but the premise ("What if ...?") is no longer
  offered as title 2. packaging.py is not in this job's files: LEFT, for a later job if you want it.
- `fakes._fake_short` (the offline writer) still writes form-D titles as statements ("A ... Just Moved Into Your House"): offline only, not in this job's files.
- Also reading a title's "?": `topicgate` (+0.23 for a "What if" title, -0.2 for a spoken "What if" first line), `brain.title_pattern`,
  `shorts2._form_of`, `notdone` - they score or record, they never hold or rewrite.

Tests: brief asks for a question title (red before); a form-D title with "?" raises no issue in variety_issues, short_kept_issues, story_issues,
shortseat.script_issues or story_report; a first spoken sentence that is a question raises one (red before); A, B, C's brief texts byte for byte
(sha256) and their JSON title words unchanged.

## 2. Frame one shows the impossible thing itself
Done: in form D's condition scene, words to the writer only: "its picture shows the impossible thing itself, big in the frame, already happening at
second 0 - never the calm before it and never only the man's reaction". No gate, no remake. Test: the words are in short_brief("D") and in no other form's brief.

## 3. Each Short read at 48 hours in three steps
Done: `lifetime.step(marks, days, covered, age, kind)` -> step 1 under 900 public views at 48 hours ("did not get the full first test"), 2 from 900
to 1,499 ("tested, not passed"), 3 at 1,500 or more ("passed"). Written beside the verdict on the Lifetime row, e.g.
"Too early to say: 2 of its first 7 days are read. 48 hours: step 2 of 3, tested, not passed (1,200 views)"; `lifetime.life()` returns `step` and
`step_from` ("mark" or "daily"). Empty until the mark is ripe; long videos have none. No new column: the Lifetime tab's columns live in core.TABS,
and core.py was open for two defaults only, so the step is computed from the row's own marks and days and said in the verdict cell.

A Short whose 48 hours end while the pipeline is PAUSED: `lifetime.tick` runs in a pause too (manage.tick calls it on the paused path), so its
day-2 mark is still taken at the first tick between 48 and 72 hours. The mark is LOST only when no tick runs in that day, or YouTube refuses the
count all day (a missed mark is never made up). Then the step is taken from its daily views of days 0 and 1 and the row says so: "its 48-hour mark
was missed, so this is from its daily views of days 0 and 1". With those two days not both read yet, it stays empty - never guessed.
NOTE (not changed, file not open for it): `breakout.monitor` does NOT run in a pause, so Monitor48's v48 - what cold start reads - is not written
during a pause; after the pause it is written late (more views than at 48 hours) while the Short is inside the monitor's window, or never. The step on
Lifetime is right; cold start can read a late figure for a Short paused across its 48 hours.

COLD_VIEWS_48H default 100 -> 900 (core.py). PACE_WPS_MAX 3.2 -> 3.1 (coldstart.py). `manage.job56_upgrade` (called at both places that call the
upgrades, after stillscap51_upgrade): his live COLD_VIEWS_48H 100 -> 900 and WINNER_FLOOR_VIEWS 1000 -> 1500, each only where it still holds the old
default; a typed figure is left; stamped `JOB56_FLIPS_DONE`, never twice. The stamp cell needed its own row in core.DEFAULTS (as every earlier move
has): that is a third small core.py line beside the two defaults.

Tests: three Shorts at 400, 500, 850 at 48 hours: cold start on (red before); one at 950: off; day-2 views 850, 1200, 1600: steps 1, 2, 3 (and 899,
900, 1499, 1500 at the edges); no step before the mark is ripe; a lost mark from the daily views, said so; the step beside the verdict on the row and
in life(); none for a long video; the old defaults move once; a cell typed 250 stays 250; the pace reading never asks more than 3.1 words a second.

## 4. No paid follow-up on a Short that failed its first test
Done: WINNER_FLOOR_VIEWS default 1000 -> 1500 (core.py); his cell moved once by the same upgrade step. Tests: 1,200 views on a usual of 50: no order
(red before); 1,600 with its other bars met (engaged 80%, watched 80%, 1,600 engaged views): one order.

## Who reads the two cells and PACE_WPS_MAX (git grep), and what changes on a channel whose Shorts get 14 to 53 views
- `COLD_VIEWS_48H` - read only by `coldstart.cold_start` (and its message `cold_text`). Through it: `coldstart.mode` / `cold_tell` (the daily learning
  run's message), `shorts2._cold` (pick_topic, hook_for, title_form), `premise.py` (cold-start topics), `shortseat._wps` and `shortab.views` (pace).
  At 14 to 53 views every Short was already under 100, so cold start was already on and stays on. What changes: it no longer ends when one Short
  passes 100 - it now ends at 900; his message says "under 900 views" and "passes 900 views".
- `WINNER_FLOOR_VIEWS` - read by `breakout.short_winner` (the monitor at the 24- and 48-hour marks on public views, and `analytics_verdict` on engaged
  views), `shorts2.py` line 404 (form B's next day earned), and the monitor's held-row words. At 14 to 53 views nothing reached 1,000 either: no paid
  follow-up before, none now. A Short between 1,000 and 1,499 is no longer followed; the near-winner's row says "under the 1,500 a follow-up needs".
- `PACE_WPS_MAX` - read only by `shortseat._wps`, only while cold start reads "pace" (COLD_WHY). There the words a second are min(3.1, SHORT_WPS + 0.2)
  instead of min(3.2, ...): with SHORT_WPS 3.0, 3.1 not 3.2 - the hook's word count (shortseat.hook_words) and the brief's word band for A, B, C are a
  little shorter. Form D's word band follows the film judge's own table and does not read it. Outside the pace reading, nothing changes.

## Checks run here (checks.yml steps)
Run in this job's own workspace (4 cores; the three test packages installed on Rahul's yes in this task).
- `python tools/plan_guard.py`: PLAN GUARD: GREEN (after each merge).
- `python tools/gen_docs.py`: run after each merge of origin/main; what it changed is committed (a06fa88, 449ebdb).
- Unit tests, the whole suite in 4 parts (RE_SHARD i/4, WI_FAKE=1, WI_NO_SKIPS=1), on a06fa88: 6,942 passed, 4 failed, 1 skipped.
  The 4 failures fail the same way on a clean copy of origin/main in this workspace, so they are this machine, not this job: its numpy is 2.5.3 and
  its OpenCV 4.14, outside the production pins (numpy >=1.26,<2.1). They are `test_v12_b0b::test_this_machine_runs_the_library_versions_production_pins`
  (says exactly that), `test_v91_core::test_the_v9_comparison_is_live_and_a_default_on_layer_fails_it` (asks for the verified versions),
  `test_job3_short_formats::test_a_made_short_of_format_b_counts_...` and `test_onepr_g::test_s1_the_name_mark_shows_...` (pixel measures).
  The skip: `test_dash_panel` (no headless Chrome here). GitHub's Checks install the pinned versions.
- The whole suite again after merging origin/main 2e11ff7 (on 449ebdb, the code of this push): 6,971 passed, the same 4 failed, 1 skipped (as above).
- Free rehearsal (`WI_FAKE=1 WI_SMALL=1 WI_WORK=<folder outside the repo> python -m whatifs.cli rehearsal`): REHEARSAL: GREEN. The first try failed at
  "his Rs 20,000 tap was not made" only because a run I had stopped left its state in the same work folder; in a clean folder it passed that step and
  ended GREEN (the same step passes on main). The fonts step could not run here (this workspace's network refused the font download), so the
  rehearsal used its fallback font.
- Dashboard `node --test mission_control/test_worker.mjs`: 17 passed, 0 failed. L1 renderer trial: optional (continue-on-error), not run.
- GitHub's own Checks run on PR 52 shows as cancelled; I started no workflow.

## Left, and why
- packaging.py line 364 (the optional title pick drops "What if ...?" alternatives for form D) - not in this job's files.
- The offline writer (fakes.py) writes form-D titles as statements - not in this job's files; offline only.
- Cold start reads Monitor48's v48, which is not written in a pause (see item 3) - not in this job's scope.
- No ENFORCEMENT_MATRIX row was added: docs/CURRENT/ is generated and its source was not in this job's files; the job's tests carry the proof.
