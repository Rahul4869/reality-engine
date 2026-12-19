DUET JOB - STAGE 1B, THE REST (self-contained; written 19 Dec 2026 by stage 1b builder 2, help desk 3's usage rule, item 908)

WHAT THIS IS
The owner's YouTube "what if" Shorts pipeline. Stage 1b turns places where a paid Short is thrown away into remakes, inside his Rs 20,000 a month.
Every claim below says what it rests on: CHECKED (run or read by me), INFERRED.

REPO, BRANCH, HEAD
- github.com/Rahul4869/reality-engine (PUBLIC). Branch desk/stage1b-19dec, head 20c4fe9 (CHECKED: git ls-remote, 19 Dec).
- Cut from desk/stage1-finish-19dec (stage 1, NOT yet merged into main when written). Python 3 + ffmpeg; tests run with WI_FAKE=1 (no keys, no network).
- Run one test file:   WI_FAKE=1 python -m pytest tests/test_stage1b.py -q
- Line numbers below are at 20c4fe9.

RULES (all hold for every commit)
- Files LF only and ASCII only (check: tr -cd '\r' < file | wc -c is 0; no byte over 0x7F).
- No key, password, personal detail, e-mail or Google Sheet id in any commit, log or test (the repo is public).
- J6: NEVER change whatifs/filmjudge.py's version() constants (GATES, BAR, questions). Reading FJ.GATES is fine. Changing them voids the judge's paid calibration.
- Files owned by others, do NOT edit: whatifs/filmjudge.py (judge-fix branch desk/judge-fix-19dec), whatifs/finance.py, dash._judge_line,
  whatifs/costguard.py, the janfit test (stage 1 branch).
- Nothing in proving/ or shim/. No push to main; one side branch, one pull request; the Merge click is not this job's.
- Each item: a test that is RED on the code before the change and GREEN after (prove red by running the new test on a git-archive copy of the
  previous commit). Commit and push after each item. Least change that meets the done line; nothing beside it touched.
- Tests pin the exact source text of some calls (grep tests/ for a line before changing it); e.g. tests/test_v12_look.py:512-519 pins
  _assemble's filter byte for byte and the text 'grade=RN.GRADE if S("SHORT_GRADE_ON", bool) else ""' inside make().

DONE ON THE BRANCH (do not redo)
- 94f2461 J3 + J8: frame-1 floor 78 (judge's 75 + margin 3) before clips; the "steps" column (first try / mended / held) and the month's pass-rate line.
- 49fc556 J7 part: short_moving's frozen seconds re-buy only their shots.
- 20c4fe9 J7 rest: shorts2._code_fix (shorts2.py:2013) mends sound / bed / captions / frame 1 by code with every paid clip kept (pl["mend"] knobs,
  applied in make(); shortab.ass type_k). 6 tests in tests/test_stage1b.py, red on 49fc556, green at 20c4fe9 (CHECKED).

KNOWN RED BEFORE YOU START (CHECKED 19 Dec; fix them inside item 6)
- tests/test_onepr_d.py:30 (d1) and :46 (d4) are red at 49fc556 AND 20c4fe9: they pin the OLD frame-1 rule (floor 73, a dark frame 1 held).
  J3 (floor 78) and the code lift (_lift_first, shorts2.py ~1441) changed that on purpose. Update the two tests to the new rule; never revert J3.
- 5 tests of tests/test_v12_look.py (15, 16, 21, 25, 26) go red ONLY when run with -n 4 in one batch with other files: a picture fake from
  tests/test_qc_mend_15dec.py:70 reaches art.py:89 in a shared worker. Green when run alone (CHECKED). INFERRED: art.py keeps a reference to
  media.still past a test's monkeypatch. Find and fix the leak (test or art.py), or the whole suite stays flaky.

REMAINING ITEMS, in order of value

1. J4/J5 - JUDGE THE STILLS BEFORE ANY CLIP MONEY.
   Where: shorts2.make (shorts2.py:1332). Today it buys still -> picture eye (_picture_mend :1288) -> clip SHOT BY SHOT (loop at :1344).
   Shots that start on the previous clip's last frame have no still until that clip exists, so: split make() into a STILLS PASS (every
   src=="picture" shot and shot 0: buy the still, frame-1 light check, picture eye) and then a CLIPS PASS (unchanged buying of clips).
   Between them, ONE vision look over ALL the stills together (same figure, one style; and the look bar's still-picture points from
   whatifs/org/look.py:15-28) behind the picture money door (_picture_door :1274); a fail re-makes only the named stills at still price,
   once, then the clips pass. Keep redo= (file mend) and form D (LK.buyer / LK.sheet) working.
   Test (red then green): in fake mode, a Short whose all-stills look fails on still 2 -> no MD.animate call happens before still 2 is made
   again, and the clips are bought only after. Plus: with the look passing, the number and order of paid clips is the same as today.
   Done line: no clip is bought before every picture still of the Short has passed the picture eye and the all-stills look (or the eye was closed
   for time/money, as today); tests/test_stage1b.py + test_pr14_short_pictures + test_picture_mend_15dec + test_third_margin green.

2. "COULD NOT LOOK" RE-LOOKS AT LATER TICKS.
   Where: shorts2._not_checked (shorts2.py:2229) keeps a made Short HELD when any row is not PASS, including rows that could not look (a void
   judge, a tool that did not run). The stranger re-looks only within the same job (whatifs/stranger.py:22 RETRY_WAIT_S = (30, 90)).
   Change: a Short held ONLY for could-not-look rows (no FAIL row) is looked at again at the next ticks, at most 3 more tries, each through the
   money door; then held as today. Store the try count on its Specials row (an existing column or the "steps" column; Sheet columns are
   append-only, core.TABS).
   Test: a held Short whose only non-PASS row is a COULD NOT LOOK gets one more look at the next tick and is handed over when it passes; after 3
   void tries it stays held; a Short with any FAIL row is never re-looked.
   Done line: no made Short stays held for ever because a look could not run.

3. THE EYE'S "WHY" INTO THE STILL REMAKE, AS WHAT TO SHOW.
   Where: _picture_mend (shorts2.py:1288-1330): a faulty picture is remade with fixed words only, PICTURE_NOT_SHOWN / PICTURE_NOT_CLEAN
   (shorts2.py:1243-1244); the eye's r["why"] goes to the log only. RISK (INFERRED): the why names the fault ("a hand with six fingers");
   pasted into an image prompt it can draw the fault again (image models follow nouns, not negations).
   Change: ask the picture eye (_picture_eye :1246, its prompt PICTURE_EYE) for one more short field "show" = what the picture should show
   instead, in positive words, no fault nouns; add it at the END of the remake words; keep the fixed words. Never paste the raw why.
   Also (F11 change 5): a picture still faulty after its re-makes gets ONE last try with simpler words (one figure, no hands, no lettering)
   before PictureHeld (:1322).
   Tests: tests/test_picture_mend_15dec.py:66 (test a) and :80 (test b) pin the remake prompt exactly (st[1][3] == st[0][3] + CLEAN_WORDS):
   update them to the new words; add a test that a why naming "six fingers" never reaches the still prompt while its "show" does.
   Done line: every remade still carries the eye's positive "show" words, never the fault's own words.

4. OBSERVATORY ON, WATCHING THE NICHE'S TOP CHANNELS.
   Where: whatifs/core.py:1832 OBSERVATORY_ON ("FALSE"), :1833 OBS_CAP_INR ("150"), :1836 OBS_WATCHLIST (""); read by
   whatifs/observatory.py:122-140 as "ring:channel id" comma list (rings lane, near, far, own).
   Change: OBSERVATORY_ON default "TRUE"; OBS_WATCHLIST filled from the channel table of NOTES/TOP2_WE_CAN_MAKE_16DEC.md (owner's folder,
   outside the repo; e.g. its first row: Zack D. Films). The cell needs CHANNEL IDS (UC...), not names: read each id from the channel's own
   public page; never guess one. Cap stays Rs 150 a month.
   A changed default reaches the LIVE Sheet only through a one-time move in whatifs/manage.py (repo CLAUDE.md rule 6): add it, with a test.
   Test: the defaults say TRUE and a non-empty list that observatory.py:122 reads with zero bad entries; the manage.py move sets the live cells
   once and never again.
   Done line: the Observatory runs weekly on the named channels inside Rs 150.

5. J1/J2 - A JUDGE FAIL IS REMADE FROM ITS OWN REASONS WHILE THE CLIPS ARE ON DISK. DO THIS LAST, after the judge-fix PR (branch
   desk/judge-fix-19dec) is merged into main and main is merged into this branch; use that merged filmjudge.py, never a copy. J6 applies.
   Today: publicdoor.verdict (whatifs/publicdoor.py:37) returns only (status, digest); release._door (whatifs/release.py:633-648) marks
   "FILE_HELD (film_verdict)" and nothing remakes it; the judge runs on a later tick (publicdoor.waiting :331).
   Change: run the judge inside shorts2.run after the file gate (between shorts2.py:1943 and :1973) while the clips are on disk; turn its
   failing fields into the same road as the file mend: a gf-like {"ok": False, "failed": [(check, words)]} for _file_mend (shorts2.py:2118),
   whose _code_fix (:2013) already mends frame-1 light, sound, bed and captions by code, and _file_redo re-makes named scenes; judge once more.
   Test: a Short the judge fails for frame-1 light is lifted by code and passes the judge's second look with no picture or clip bought; a judge
   fail with no mendable reason is held exactly as today.
   Done line: a judge fail the code or a scene re-make can mend is mended before it is held.

6. THE PULL REQUEST.
   When stage 1 (desk/stage1-finish-19dec) is merged into main: merge main into this branch. Run the WHOLE suite with WI_FAKE=1, including the
   tests that pin the Specials columns (test_joinb, test_update2_h2, test_v11_shorts, test_v12_release) and the page tests (test_dash_panel,
   test_job23_*, test_face2, test_finish_7dec*) against the new "steps" column, and every step of .github/workflows/checks.yml locally
   (tools/gen_docs.py, tools/plan_guard.py, tools/rehearsal.py, ENFORCEMENT_MATRIX rows for new features). Open ONE pull request.
   Then tell help desk 3: "ABOUT TO MERGE #N" with the owner's one-line item-636 text (what the change gives him in videos).
   Done line: one PR, every check green, the two known-red tests and the order leak fixed.

ADDED BY HELP DESK 3 (the watch-list item: NOTES/TOP2_WE_CAN_MAKE_16DEC.md is NOT in the repo; its channel table, public channels only)
Studio 3D: Zack D. Films. 2D: Kurzgesagt; SolarBalls; The Infographics Show. Hand-made 3D: KekLol Films. Realistic 3D "you": SixEqualsThree;
Molli Kroni. Game-engine first person: OmegaIF. Blocky worlds: SkyloxStory. Photoreal space: nerlfield; Ouranos; The Hidden Comet.
Stick figures: Stickadox. Low-poly faceless: StickMania (@StickManiaw). Flat 2D one figure: Hypo Room (@thehypotheticalroom); Born in Lore.
Read each channel id (UC...) from its own public page; never guess one. Ring them by closeness to our look (lane = low-poly/flat 2D one figure
and realistic 3D one figure; near = the other "what if" makers; far = the big studios).
HOW TO REPORT: Duet cannot message help desk 3. Write DUET/REPORT_JOB_37.md on this branch (done items, test results, every fault) and STOP
before any merge; open the PR only after stage 1's PR has merged into main and main is merged into this branch.
