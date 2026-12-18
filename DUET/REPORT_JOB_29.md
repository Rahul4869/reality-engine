CREDIT: I cannot see the meter from this chat. MODEL: the session began on Sonnet 5.5 and now runs on Fable 5.2; the effort is NOT the app's highest - said plainly, as START.md asks.
# REPORT JOB 29 - STAGE 1, FORM D (branch duet/stage1-formd, cut from origin/duet/mends-26 at 8d1f3ff; written 18 Dec 2026, about 07:00 UTC)
STATE: 3 of 14 tasks typed and pushed (D0, D1, D9). 11 are NOT done: 5 need a paper that is not in the repository, 1 waits for job 26, 5 are not started.
Every claim is marked RAN, READ or INFERRED. Machine: Linux, 4 cores, 15 GB, Python 3.11.18 (a venv with checks.yml's own pip line), ffmpeg 6.1.1.

## DONE
- D1 FORM D IS DATA (942d440, pins 559cbf9, e1e250a, and the voice-need mend). RED first, RAN: tests/test_s1d_form.py, 3 failed -
  "KeyError: 'D'", "assert (40, 10.0, 35.0) == (0, 45.0, 75.0)", "module 'whatifs.manage' has no attribute 'stage1_form_d'". GREEN, RAN: "4 passed".
  What it holds: the row "D" of formats.SHORTS (camera scenes, 12 to 20 scenes, 3 caption words), cells SHORT_SHARE_D 0 / SHORT_MIN_S_D 45 /
  SHORT_MAX_S_D 75 read by name, the lever of D14 (levers, registry, the strategy's arm and its plain words), the voice roads of shortvoice.py and
  voice_trial.py (A's until D8), manage.stage1_form_d (once: D 100, every other share 0, what it found kept in STAGE1_D_DONE), SYSTEM.md regenerated.
  PINS MOVED BY DESIGN, a commit of their own: the lever count 129 -> 130 (tests/test_v12_exec.py:62, tests/test_v12_strategy.py:904); the set of
  forms + D (tests/test_v12_short.py:58). No gate loosened, no test skipped.
  A FAULT D1 MADE AND MENDED, RAN: eleven.voice_need_usd counted every Short at D's 75 s while D ships at 0
  (tests/test_format_c.py::test_join_the_voice_need_counts_a_whole_story_only_as_the_plan_carries_it: "assert (75.0 == 64.0)"). D is now counted as C
  is, by its share of the plan; a new test proves D at 0 and D at 100 (red without the mend: "assert 0.158... < 1e-09").
  NOT typed of D1's list, because their content is DESIGN 13a's and that paper is not in the repository: the writer's rules (formats.SHORT_BRIEF has
  no "D"), the opening kind, the title rule, the writing allowance. breakout.py:134 and packaging.py:378 READ: D falls on their general branch
  (WINNER_APV_MIN; the title pick offered) - unchanged.
- D0 THE SAMPLE-MAKER'S KINDS (a merge of origin/m0-sample-workflow at 3643c8d; origin/main did not hold whatifs/samplekinds.py when I merged).
  SYSTEM.md regenerated, never merged by hand. RAN: tests/test_m0_kinds.py with tests/test_docs_current.py and tests/test_s1d_form.py "148 passed".
- D9 CAPTIONS. RED first, RAN: test_d_captions_sit_between_60_and_75_percent "assert 0.6 <= 0.579...". GREEN, RAN: "5 passed" (with D1's file).
  The row of form D names its own place (caption_margin 0.30) and shortab.plan reads it; every other form keeps REEL_CAPTION_MARGIN_PCT.
  test_d_caption_groups_hold_at_most_three_words was green at once (D1's row carries caption_words 3): it stands as a guard, said plainly.

## THE PINS RE-RUN FOR D1 (RAN, one process a file)
149 test files that name the Shorts' shares, the levers or the defaults. When this report was pushed: 129 files green, 16 of the slowest still
running, 3 with a red: tests/test_format_c.py (the voice need above, mended after), tests/test_onepr_g.py::test_s1_the_name_mark_... and
tests/test_job3_short_formats.py::test_a_made_short_of_format_b_... - the last two RAN red on 8d1f3ff too, untouched (this machine: no fonts
folder, ffmpeg 6.1.1; not caused by this branch). Plan Guard RAN: "PLAN GUARD: GREEN". The whole suite has NOT been run.

BEFORE THE PUSH, RAN: tests/test_v12_b10.py with tests/test_docs_current.py "1 failed, 162 passed" - the one red is
tests/test_v12_b10.py::test_the_unpacked_package_stands_alone ("tests/test_duet25_mends_t9.py:4: in <module>"), RAN red on 8d1f3ff too: it is in
job 26's branch, not caused by this one (listed, not mended). The package's personal-data scan in that file is green.

## NOT DONE, AND WHY
- D3 (writer), D5 (look and figure), D10 (the card's voice), D-TG (the title pairs): STOPPED AS THE RULES SAY - each needs words that are in no
  branch I can read: DESIGN_18DEC.md (13a; the tops' three endings), SAMPLE_CARD_K12_FINAL_18DEC.json (looks.A, looks.B, figure, sheet, the voice's
  name), BAR_OUTLIERS_VS_FLOPS_18DEC.md (the 15 title pairs). I did not invent them.
- D4 (sellers): must land in ONE commit with D5 (its only caller), so it waits with D5. READ for it: samplekinds.call, media._fal_video, core.cost.
- D2, D6, D7, D8, D11: not started. D2 needs D7's cell; D6 needs to know which scenes "explain" (the design's word, not defined in the plan).
- D12: waits for job 26's T10, T11, T12 - not on origin/duet/mends-26 at 8d1f3ff when I started (that branch has moved since: READ, not merged).

## FOR THE DESK (most important first)
1. Put DESIGN_18DEC.md, SAMPLE_CARD_K12_FINAL_18DEC.json and BAR_OUTLIERS_VS_FLOPS_18DEC.md on branch duet-jobs (the repository is public now:
   check them for names and addresses first). D3, D5, D4, D10 and D-TG can be typed the hour they are there.
2. A CHANGE TO THE PLAN, mine to say: the one-time move to form D is wired (setup and tick) but waits behind a new cell STAGE1_FORM_D_ON, FALSE as
   shipped. RAN: without it every test that builds a new Sheet drew a form D Short nothing can write or plan yet ("Short failed: 'D'" in four test
   files). D12 must turn it on (and then the tests that pin the mix A / B / C on a new Sheet move by design). Say if you want it another way.
3. The plan names whatifs/data/looks.json; whatifs/data.py is a MODULE of that name (READ). A folder beside it is confusing at best (INFERRED:
   the module still wins the import). I would put the file at whatifs/org/seed/looks.json or whatifs/looks.json - your call.
4. origin/m0-sample-workflow moved past the commit the plan read (c993b43 -> 3643c8d); I merged the newer head.
5. My first three commits on this branch end with a link to this chat's session (the app's own trailer, added before I read that the repository
   is public). It names nobody and opens only for the owner's login; later commits leave it out. Say if the branch should be rewritten.

## COULD NOT BE PROVEN HERE
No form D Short has been written, planned, made or judged: nothing of D can be seen or heard yet. The first D Short proves the form.
