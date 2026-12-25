REPORT JOB 76 (25 Dec 2026): the story judge's six faults, and the shelf judged once more. Branch duet/job76-judge from a58f1e8a. No pull request, nothing merged.
WI_FAKE=1, offline, no key, no paid call, no new package. Each red was proven on a git-archive copy; the books under data/story and their sums are unchanged.

PART 1 - desk/rules-25dec (95985579) laid by hand
- 4ecba49d: the diff d531051e..95985579 laid line by line (no merge, rebase or cherry-pick). storyshort.py: update 3's lines kept, the lessons' lines
  set in beside them (the ask line next to update 3's new "few" line). The changed lines are the same as on that branch; storycold.py, the three
  stories (float, stop-time, the-powers: their ask beat alone), test_judge_24dec.py and test_shelf_lessons_25dec.py are letter for letter its own.
- 560c7685: six planted faults, each with ONE bad story and ONE good story, both ways of the judge (one call and the five sides, STORY_JUDGE_SPLIT_ON):
  (1) a rule that does not hold (rule_broken, HEAVY); (2) the ask at the peak (a beat with the held breath), in the first 8 s or last (storycold.ask_fits,
  by code); (3) a name heard before one knows whose it is (nowhere, HEAVY); (4) a narrator who keeps accounts (stiff); (5) wish and danger clear in the
  first third (clear_by); (6) a beat smaller than the one before (smaller). The questions stand word for word as on that branch.
  Red/green: tests/test_shelf_lessons_25dec.py, 12 new tests: 12 red on a58f1e8a, 36 of 36 green here.
- WHAT IS NOT CHECKED: the reader in these tests is faked. It answers a fault only when the prompt it was sent asks that question in the new words
  and the story holds the planted line. That proves the question is asked and its answer becomes a note; it can never show that a LIVE judge sees
  the fault. That proof stays with the desk.
- Reds on the laid branch: the "four reds of a wide run" were looked for in every test file that reads the laid files (185 files, run one by one,
  on a58f1e8a and on the branch). None of them is the branch's own: the same 11 tests are red on a58f1e8a, word for word
  the same ids (none of this job's files): test_view_24dec [same0-True] (storyshort.again counts a kin story whose want, choice and ending match; the
  test says a kin story never does: a rule for the desk), test_hunt_outside_25dec test_mood (fly-unseen's beats carry no "mood"), test_cliporder_25dec
  [every other story], test_points_24dec (the turn beat), test_looks_24dec (2), test_monthcount_24dec, test_job61_long, test_job63_repairs and
  test_price_days_24dec (2); the last two are mended on e4acc638 already.
  Three files ran past 20 minutes; alone, all green on the branch (test_v12_inside 99, test_alonelong_25dec 37, test_job61_joined 8). Nothing mended:
  no red had its cause in the laid lines.
- MONEY of the judge (Gemini Pro at Rs 117/USD, $2 in / $12 out a million; tokens = letters / 4, as models.py counts them; the 19 stories of the first list):
  by the cost line (storyrun.JUDGE_TOK, SIDE_TOK, not changed: storyrun.py is not this job's) one call Rs 7.51, five calls Rs 19.30, before and after.
  Measured: one call, largest story, 4,821 tokens in before, 5,014 after (estimate 16,500): Rs 4.78 -> 4.82; five calls Rs 17.30 -> 17.35, largest
  side 3,064 tokens before and after (estimate 4,500). The new questions add about 190 tokens (Re 0.05) a call: both forms stay under their stops.

PART 2 - the shelf judged once more (ff0c6d7b, mend 8afea0ad)
- storyshort.rejudge runs at the start of write_ahead. A film counts when its Short's views are counted (views) and it is no film nobody was shown
  (storycold.never). With 10 such films that no earlier round took, a row kind "rejudged" with the ten ids (note and json) is kept BEFORE a call.
- Each story that waits is read by the judge with came_back's lessons (its numbers and _counts) put before it (judge(..., taught=)); the weakest
  third (notes counted, a HEAVY note twice; only a story with a note) is written anew once: write(draft=..., judged=that judge's notes), so the judge
  is not asked a second time for the draft. The rewrite is read once more with the same lessons; kept only when it has fewer weighted notes.
- Money: every call through finance.wide_run("story", STORY_AHEAD_EST_INR), as write_ahead's own; no new cap, no new cell. No room = the round waits;
  a story is marked asked or tried on the round's row before its call, so a run that dies is not paid twice. A rewrite that fails (Held), comes back
  unchanged, gets no answer or is liked no better leaves the old story; a replaced one stays on the tab as "was ahead", the new one is "ahead" with
  the same id. Pictures paid, told, a set's story, or one waiting whole for a month (_dear): left alone. Fewer than ten films: nothing, nobody asked.
- Red/green: tests/test_rejudge.py, 16 tests: 16 red on 560c7685, 16 green here. Six mutations (HEAVY once, the same ten twice, "no better" kept,
  tried not marked first, paid not left alone, old row not kept) each turn at least one red.

SAFER WAY TAKEN WHERE THE JOB IS SILENT
- "Weakest third" = the judged stories // 3, so of one or two judged stories none is rewritten. A judge that does not answer leaves that story out.
- The month's own stock money (_stock_due) never pays a round: only the credit's door. A story's judgment that died mid-call is not asked again.
- write() leaves the draft itself out of its earlier stories (else a shelf story would be "told before" by itself). ahead_due is also true when a
  round is due and the shelf is full, else the hourly job would never start it on a full shelf.
- A rewritten story is not directed again here (storydirect directs one on its film's day, as write_ahead's own "no room" does).
- No cell switches the round off alone: STORY_ON and the credit lane do. No ENFORCEMENT_MATRIX row (docs/ is not this job's): say if one is wanted.
CHECKS: gen_docs leaves SYSTEM.md as it is; Plan Guard GREEN; LF and ASCII in every changed file. The base moved on to e4acc638 (four test and tools
files, none of this job's): not taken in. The job's USD 45 stop cannot be read from here; this task made no paid call.
