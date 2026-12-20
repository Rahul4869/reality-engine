# DUET JOB - STAGE 1 FINISH (written 19 Dec 2026 by stage-1 builder 3; self-contained)

REPO: github.com/Rahul4869/reality-engine (PUBLIC: no key, personal detail, Sheet id or Windows user path in any commit or log).
BRANCH: desk/stage1-finish-19dec, HEAD ac430212 (pushed). Base main = 5e6c1bd8 (judge PR #26 merged 11:24:46Z).
GOAL: ONE pull request desk/stage1-finish-19dec -> main, every check green, then "ABOUT TO MERGE #N" + the item-636 line to help desk 3; merge only on its OK (item 853).

RULES: Python files LF and ASCII (count CR bytes: tr -cd '\r' < f | wc -c stays 0). Least change that meets a checkable goal; nothing beside it touched.
Every change: its test red on the old code, green on the new. Run tests one file a process with WI_FAKE=1 (two files in one process can go red
from shared state: test_duet_settled_rows, test_review1_s, test_finish_7dec are green alone). Install what checks.yml line 62 installs (time-machine
included). Move a pinned figure only with the words "MOVED BY <reason>" and the old figure. Never change a name filmjudge.version() hashes
(main filmjudge.py:92-102: GATES, NO_FADE, SCENE_T, BAR, QUESTION, SYSTEM, LOOK_ROLE, the model, ANSWER_TOK, THINK_TOK, PLANT_*, MIN_*, FADE_*,
THIRD_FIELDS, PUBLISH_ROWS, PAIR_QUESTION, VERSUS/POSITION_*, PUBLISH_TOPS, PUBLISH_PASS, the set file, SHA256SUMS): a change voids the paid calibration.
Do NOT take on F11 or F12 (a separate auditor). Every fault to help desk 3 the same hour in one or two lines.

## ALREADY ON THE BRANCH (RAN, WI_FAKE=1)
- 331d51b: notify.WAITS + "google_credit" (whatifs/notify.py:65; the card is sent ONCE, a clock would lose his claim tap); tests/test_v12_owner.py:1008 kinds 81 -> 82.
  MOVED BY F5: tests/test_s1d_look.py:184,200; tests/test_s1z_fit.py:69-77,107-124 (Dec need 10,780; Feb 9,920; Jan 27 Shorts 16,300).
- ac43021: docs/CURRENT/SYSTEM.md regenerated (tools/gen_docs.py); 7 rows at the end of docs/CURRENT/ENFORCEMENT_MATRIX.md. test_v111_enforce 14, test_docs_current 37,
  test_v12_b10 126 passed; tools/plan_guard.py GREEN.

## ITEM 1 - F9 (typed and tested, NOT committed: the commit command was refused by the permission layer)
The change is the patch F9_STAGE1_PATCH_19DEC.diff (same notes folder; 127 lines): whatifs/formats.py (new _NOT_A_SUBJECT, _subject_words, subject_repeat
before short_kept_report; short_kept_report appends subject_repeat(sc)), whatifs/shorts2.py (write(): after the title_form line, stamp
o["subjects_used"] = [topic["frame"]] + used titles when topic origin "breakout", a frame and no day; _carried keeps subjects_used), new tests/test_s1f_f9_subject.py.
TEST: tests/test_s1f_f9_subject.py - old code 9 failed, new 9 passed. Neighbours: the 40 files that name short_kept, _carried, SH.write or shorts2.py
(26 of 40 passed, none failed, at 12:30 UTC; the rest were running). DONE LINE: committed with its message, the 40 neighbours green.

## ITEM 2 - merge origin/main into the branch
Conflicts only in whatifs/filmjudge.py and tests/test_s1j_calibrate.py (main changed 14 files; the branch 194).
- tests/test_s1j_calibrate.py: main's text + the branch's two Rs-117 pins (:322-326 late = TOPS[-1]; :364 14.2 < _worst_inr(75) < 14.8).
- whatifs/filmjudge.py: main's file + the branch's LIVE JUDGE block (LIVE_LOOKS, LIVE_TRIES, LIVE_ROWS, TRIED, LIVE_MARK, _mark, film_verdict; branch :~575-640).
TEST: tests/test_s1j_*.py, tests/test_s1d_joins.py, tests/test_s1d_dash.py, tests/test_m9_public_door.py. DONE LINE: merged, those green.

## ITEM 3 - REPORT_JOB_35's four mends (DUET/REPORT_JOB_35.md lines 38-42 on main)
(a) episode= through _asked: main filmjudge.py:260 _asked(src, question, road, fake, clean, episode=None) with
    `**(dict(road(), episode=str(episode)) if episode else road())`; look(src, seconds=SECONDS, episode=None) :289 and pair_look(first, second, episode=None) :304 pass it.
(b) film_verdict asks the publish gate, not the score mark: code gates (free) -> the money door holds the worst of 13 looks
    (3 x _worst_inr(length) + 10 x _worst_inr(length + SECONDS)) against governor.production_room_inr -> 2 looks of our small copy (+ ONE third look when
    third_due on PUBLISH_ROWS, + same_figure for a form with a figure) -> publish_rows (:448): "fail" stops (no pair looks bought); "hold" = a void TRY
    (PD._put TRIED, so at most LIVE_TRIES; else every tick re-buys) -> 10 pair looks beside load_set()["tops"][:PUBLISH_TOPS] by address(t["id"]),
    IN PAIRS top by top: [ours shown first, the top shown first] (the judge-fix branch desk/judge-fix-19dec reads them in that order; its rule:
    pass = ours chosen in BOTH orders beside at least 1 of 5, ('pass'|'fail', 'k/5')); _chose(a, "second") then _chose(a, "first");
    publish_choice (:374): pass/fail recorded; hold or a void pair look = a void try. All looks inside cost_mark(LIVE_MARK), episode=fid.
    TEST to move: tests/test_s1d_joins.py:90-156 (2 looks -> 2 + 10 pair looks; the money figure; void tries bounded).
(c) dash._judge_line (whatifs/dash.py:255) reads M6, not M7: "the pro was chosen beside our rejected films in k of n comparisons"; picking still only on
    the row's own "picking" == "pass". TEST: tests/test_s1d_dash.py CHECKED pins (:24-61).
(d) costguard's film_judge line (whatifs/costguard.py:384): 13 looks - 3 x FJ._look_inr() (measured) + 10 x FJ._pair_inr() (ESTIMATED, none measured) -
    about Rs 52 a Short at Rs 117 (report H); one line, key film_judge kept (finance's Google lines read it). TEST: tests/test_s1d_joins.py:152-156.
If desk/judge-fix-19dec merges to main first: merge main again before (b).
DONE LINE: each mend with its test red then green; filmjudge.version() unchanged (print it before and after).

## ITEM 4 - January's fit with the publish gate (for the PR body)
Probe (never committed): desk/janfit-19dec tests/test_zz_desk_janfit.py, changed so: plant cell REPO_VISIBILITY "public"/"private" (AI.CELLS is gone; call
allin.follow() after the clock is set); GOOGLE_CREDIT_MONTH_INR 0 or 4680 (plan_parts counts it in its room, google_inr); print the film_judge line.
Figures BEFORE mend (d) (judge Rs 10.24 a Short; gap = plan + reserve - room, + = short; clip 25 s / 5 s):
private no credit n23 +4,206/+2,269 n27 +5,586/+3,311 | private credit n23 +656/-1,282 n27 +1,461/-814 |
public no credit n23 +1,666/-271 n27 +3,046/+771 | public credit n23 -884/-2,822 n27 -79/-2,354.
Expected after (d): about +Rs 42 a Short (+966 at 23, +1,134 at 27). DONE LINE: the re-run table in the PR body, said as RAN.

## ITEM 5 - the whole check, the PR
Every test file one process each (WI_FAKE=1); every checks.yml step; tools/rehearsal.py with WI_FAKE=1 WI_SMALL=1; then ONE PR to main (body: what each
commit does, the Jan fit table, what is NOT CHECKED: real footage for SAME_MIN 0.42, the pair look's price, the live judge on a real film).

## ITEM 6 - three unowned fixes (help desk 3, NOTES/HELP_DESK/ALL_FIXES_19DEC.md "ADDED 19 Dec"); only after items 1-5
- F3: the Claude USD 200 credit (to 10 Jan 2027) used in full by the pipeline's runs; CREDIT_AHEAD_ON switched on after the stage-1 money check.
- F6: the uncalibrated duplicate checks (look, stranger, stranger_ear); short_localize and psyche_tags moved to Flash (about Rs 600 a month).
- His Windows user path in the 23 other old notes on main (git grep for the user folder name; replace with %USERPROFILE%, as a0f3332 did in 13 places).
