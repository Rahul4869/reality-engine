# JOB 99: repairs without a tap, written but not switched on

WHO IT SERVES: grown-up viewers of 18 to 34 who want to be IN the story. Read DUET/NIGHT_RULES.md first (test machines, new cells, no new pull request). STOP: USD 60. LAST HOUR for this job: 2 Jan 15:30 UTC.
BASE: the branch of job 98; NO pull request, in NO joined update

WHAT
DUET JOB, after JOB_98, BRANCH duet/job99-repair-films, from the branch of job 98. STOP USD 60. NO pull request, and it is in NO joined update. It loosens a stop, so it goes in only after his own written yes, which is asked on 8 January and only if the drill has put one repair in and taken it back once  last row,  6 Jan). It is written now because after that evening there is no time left to write it.

WHY. 243 of 341 program files wait for the owner's Merge; the bot may touch only about 6 of 100 code lines (bottleneck/open_share.py). After 10 January the first real fault in one of them stops the films until he taps.

DO, exactly as ordered in  page builds, number 7: (1) tools/repair.py: the names on PROTECTED in two lists. LIST A stays with the owner's Merge for ever: money and prices, budgets, keys, sign-ins, workflows, tools, publishing, the public door, all judges, deleting, takeback, repair, builds, core, governor, manage, notify, wa, costguard, sellers, samplekinds, freemotion. LIST B: files that write, paint, move, sound, cut and learn. Any file nobody sorted, and any file that buys something itself, counts as list A; the report names every file of list B with one reason. (2) New cell REPAIR_FILM_FILES_H, shipped 0 = exactly as today. At 48 a repair of a list B file goes in by the present road (builds.py repairs_in, _repair_held) only if all checks are green, the second reader found no harm, no test was weakened or removed, no number, limit or setting changed, and he tapped no No within 48 hours of the card. At most 3 a week. (3) takeback.py: besides red tests it takes back the bot's OWN last merge when a job then breaks twice in a function that merge changed; once for each merge. (4) The card says in plain words what broke and that he need do nothing.

MUST NOT CHANGE: the behaviour with the cell at 0; the guards on numbers and thresholds in _repair_held.
REPORT: DUET/REPORT_JOB_99.md: both lists, share of code lines open with 0 and with 48, red and green.

FILES
tools/repair.py; whatifs/builds.py; whatifs/takeback.py; whatifs/core.py (one cell); tests/test_job99_repairs.py (new); tests/test_job63_repairs.py (only the new column); docs/CURRENT/SYSTEM.md

RED_TEST
tests/test_job99_repairs.py: cell 0: every decision as today for each file of the project. Cell 48: a green, clean mend of a list B file goes in after 48 hours and not before; the same mend in a file of list A waits for him; a mend that changes a number, a limit or an old test waits for him; his No holds it; the fourth of a week waits. A merge of the bot after which a job breaks twice in the changed function is taken back once and not twice; a merge of his is never taken back.

REPORT: DUET/REPORT_JOB_99.md on your branch, at most 40 lines: file:line, red and green, what is not proven.
