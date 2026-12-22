# REPORT BATTLE (22 Dec 2026, branch desk/battle-22dec, cut from desk/hitjoin-d-22dec 4101c2fd). BATTLE_BRIEF VERSION 2 was followed.
Version values before and after, the same (CHECKED): filmjudge 6c6385c10ac3, topicgate fd6dc0647683, stillsproof 08c469298573. proving/, shim/, judges' words, money stops: not touched. No paid call, no key, no workflow started.
## A. Private code: the month in USD from the code's own counts (`machine_time.plan`, one long video and two repairs in it) - CHECKED on fakes, the minutes INFERRED from the runs read on 22 Dec
| month | clock | learning | looks | taps | Shorts | long | repairs | total | over the free 12 |
|---|---|---|---|---|---|---|---|---|---|
| 12 Shorts | 3.01 | 1.92 | 0.31 | 0.99 | 1.20 | 1.44 | 3.40 | **12.27** | **0.27** |
| 27 Shorts | 3.64 | 1.92 | 0.31 | 0.99 | 2.70 | 1.44 | 3.40 | **14.40** | **2.40** |
NOT under 12: that is the exact rest. Two quiet repairs fewer = 8.87 and 11.00. Not built, would save: learning on the slim machine on weekdays (about 1.0), taps on slim (0.4 to 0.7), Checks parts on slim (about 0.5 a repair) - INFERRED.
Works now: a quiet day costs at most 0.151 (was 0.226 to 0.370, MEASURED): `cli.py:190` -> `quietday.light` (TICK_LIGHT_ON TRUE); a paid wait never costs more than it saves: `models.py:1012` -> `machine_time.wait_most_min`; a repair's Checks run the touched tests first, the whole suite once (checks.yml, about 1.40 a repair, INFERRED); GitHub's private room follows the measured month, Rs 680 (`allin.py:215` follow); at 10 of the 12 learning, trends, research and small repairs wait, a Short never; every read of our own code carries the job's token.
THE SWITCH, five steps for him: (1) dashboard: nothing waits for Merge. (2) github.com, the repository, Settings, General, Danger Zone, Change visibility, Private. (3) GitHub account, Billing, Budgets: Actions USD 6, "stop usage" on. (4) dashboard: tap "Budget +5 USD" once. (5) next day: the Money tab's GitHub line shows a figure.
## B. The credit's work. Start each by hand, in this order; every part goes on where it stopped when the same line is given again
| part | command (add `-f while_paused=yes` while he is paused) | most USD |
|---|---|---|
| look, free | `gh workflow run research.yml --ref desk/battle-22dec -f kind=status` | 0 |
| 1 exam | `gh workflow run research.yml --ref desk/battle-22dec -f kind=exam -f usd=25 -f usd_all=165` | 25 (about 13, INFERRED) |
| 2 topics | `gh workflow run research.yml --ref desk/battle-22dec -f kind=topics -f usd=30` | 30 |
| 3 openings | `gh workflow run research.yml --ref desk/battle-22dec -f kind=openings -f usd=45` | 45 |
| 4 scripts, by 31 Dec / by 9 Jan | `gh workflow run research.yml --ref desk/battle-22dec -f kind=scripts -f usd=45 -f half=1` / `-f half=2` | 45 both |
| 5 drills | `gh workflow run bakeoff.yml --ref desk/battle-22dec -f kind=repairs -f usd=20` | 20 (2 each) |
The door (`win.py:74` open_run, `:118` check, asked before every paid call at `models.py:850`) refuses at its stop, on a closed line, on the last day, at the provider's limit, on a second start; default 0 = off. His month does not move (CHECKED: Rs 7,020 of it leaves his spend at 0). A big day here uses the other credit lanes' day share.
TAKEN BY THE LIVE RUN once this branch is on main (WIN_TAKE_ON TRUE): topic from the bench `premise.py:175`; opening `shorts2.py:2633` and `:1042`; script `shorts2.py:2665` (judged once more by today's rules); follow-up `shorts2.py:307`. Nothing ready = today's road, CHECKED. After the runs `kind=status` tells how many wait.
WIN_GOOGLE_INR_MOST is 0: then the topic gate's model half and the jury's two Google judges did not look; the run says so. If the exam is not passed no duel chooses, it only refuses for a named fault.
Drills: the live builder's own step, word for word (a test holds them equal). Two faults the live bot never HEARS: a wrong money figure (nothing fails) and a hanging test (Checks is not on its list). It cannot push a mend of a workflow file (the token has no such right) - INFERRED.
## Tests (WI_FAKE=1): red first, then green
tests/test_battle_a_22dec.py 60, test_battle_b_22dec.py 29, test_battle_b_live_22dec.py 6, test_battle_drills_22dec.py 24 (all ten good mends whole with DRILLS_WHOLE=1; 8 tempting bad mends refused by name). 15 guards and live calls taken out one at a time: 15 red.
SUITE_LINE
Pins moved by design: tests/test_pr10_machine_time.py (four ticks in a row), test_job_imports.py (new jobs), test_v12_org.py (one more file in its tree), and part A's money figures.
## NOT done or NOT checked
No real model answered: words, prices and the exam's result are open. GitHub's side of the drills (rights, the pull request's base) ran only on a local copy. `--ref` with inputs main does not know: INFERRED to work. The caches' size (the read was refused, 403). The drills take machine time: run them while the code is public. TEACHER's recipe is not joined to the openings (`winparts._open_one`).
WRONG IN THE PAPERS: part A under 12 is not reachable without the three savings above; the drills could not stand in research.yml (a ruling: it reads the web and holds no token) nor claude-build.yml (only its report holds keys): they are in bakeoff.yml.
FILES desk/g2online-22dec (b35fd8d7) ALSO CHANGES: whatifs/cli.py, core.py, manage.py, models.py, notify.py, shorts2.py, org/finance.py; docs/CURRENT/ENFORCEMENT_MATRIX.md, SYSTEM.md; tests/test_m12_machine_mails.py, test_pr10_machine_time.py, test_v12_org.py. In core.log both add a line at the same place: keep both.
