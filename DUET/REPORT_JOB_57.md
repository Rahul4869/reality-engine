DUET JOB 57 REPORT - THE LAUNCH SLATE: FIVE JUDGED IDEAS GO FIRST, WITH THEIR OWN FIRST PICTURE AND SENTENCE (22 Dec 2026)

BRANCH duet/job57-slate from origin/main 9236fe80, with origin/desk/variety-22dec on top (cherry-pick of 2b7350d4 -> 8a23af67; main had none of it).
Cost: Rs 0 (no paid run, no workflow started; a push's own Checks only). The named lines were read first: shorts2._owner_topic is called in pick_topic
as the job says, line 315 is _budget_ok's room line; nothing differed, no item was stopped.

WHAT CHANGED
1. THE FILE - whatifs/data/launch_slate.json, shipped as an EMPTY list. A row: {"id", "premise", "title", "first_picture", "first_sentence",
   "count_from", "count_to"} (the count fields may be ""). shorts2.launch_slate() reads it; a missing or broken file (not JSON, not a list of rows)
   is an empty slate and ONE WARN line, never a crash.
2. pick_topic - after a winner's follow-up and before _owner_topic: shorts2._slate_topic(fmt) returns the first row no MADE Short carries:
   {"premise", "origin": "slate", "slate_id", "title", "first_picture", "first_sentence", "count_from", "count_to"}.
   - The id goes on the Short's row (new Specials column "slate", at the end; the MAKING row is written before the first paid call, so a held or
     failed Short carries it too). A row a made Short carries (posted, or kept back after it was made) never comes again, also after a restart (it
     is read from the Sheet). A row carried by one held/failed Short is tried once more; by two, it is passed over with ONE log line (which
     names the two Shorts) and the next row is taken.
   - A row that fails its own checks (item 5) is passed over with one WARN line, never a stop.
   - JUDGMENT CALL: the slate is taken only for a form-D Short (formats.SLATE_FORMS = ("D",)), because only form D's brief takes the fixed lines
     (the job's FILES). For another drawn form the slate's next row waits (one log line) and the topic is chosen as before. Say if the slate
     should also go to other forms.
   READERS OF "origin" (each takes "slate" as an ordinary topic):
   - brain (BR.tag in shorts2.run; Video_Features.origin): "slate" is one more level of the family "origin"; no list of levels exists to break.
   - ladder (LAD.enter): reads origin only for "viewer" - a slate Short is a step like any other.
   - premise's USED mark (shorts2.run, K15a): the tuple is now ("bench", "viewer", "slate") - a slate premise that also waits on the bench is
     marked USED. _spent_premises already keeps a made premise off the bench either way.
   - makeup's count (makeup._cadence_rows/short_lost/short_made): reads no origin; it counts the cadence's rows by id (a slate Short is an SH row).
   - topic gate: TPG.sieve is not asked at the pick (as for his own topic: the slate is judged beforehand); the gate at the voice
     (shorthook.topic_held, before any voice is bought) reads the premise, title and first line, never the origin - it judges a slate Short like
     any other.
   - seedbook.hints: only for origin "bench" - a slate topic gets no seed's first-line hints beside its fixed lines.
   - shorts2.outcome_for / write's follow-up text / the viewer card: read "breakout" or "viewer" only.
3. THE WRITER GETS THE FIXED LINES
   - formats.short_brief(..., fixed=) (form D only): a "FIXED BY THE CODE" paragraph with the title, scene 1's sentence, scene 1's picture and,
     where given, the count from count_from (the first counted scene's label) to count_to (the last scene's label). For a slate topic the brief
     drops the HOOK ARCHETYPE line, the openers to stay away from and the OUTCOME line (the fixed first sentence already says how it ends).
     Without fixed lines the brief is byte for byte as before (tested).
   - shorts2.write: after the writer answers, shorts2._pin_slate puts the fixed texts into each of the contest's scripts where they differ
     (free) and logs each time; again after each fix round and on the script handed on. The scripts of the contest differ in the rest.
   - The first-line challenger (_first_line_contest, a paid call) is skipped for a slate topic: its line would be put back.
   - _slate_free: the writer's paid fix rounds are not asked to mend what the code puts back (THE HOOK - a fixed sentence may be above the
     writer's word aim while it passes SHORT_HOOK_WORDS_MAX -, SAME OPENING AGAIN, and SAME COUNT AGAIN where the count is fixed).
   - Later rewrites (the free mend, the opening retry, the gate mend, the ear) all ask with the same brief (_brief_of), so they are TOLD the fixed
     lines and that a rewrite may only shorten the first sentence, never change what happens. The code does not check "the event" after them:
     those roads are outside this job's FILES (lines 1244-1569 and the mends), see LEFT.
4. THE OTHER GUARDS STAY - the money door, the look-alike guards, the stills look and the film judge are not touched and see a slate Short like any
   other. WOULD TWO SLATE ROWS OF THE SAME FORM HOLD EACH OTHER?
   - SHORT_SIMILAR_MAX (0.4; formats.short_kept_report, a free check and the short gate): the second is held if it shares 40% of its three-word
     phrases with one of the last ten Shorts (or the last ten of its form) or OPENS WITH THE SAME THREE WORDS. Only the first sentence and title
     are fixed, so 40% is far off; but two rows whose first sentences begin with the same three words WOULD hold the second (the code puts the
     sentence back, so the rounds cannot mend it). The check on the shipped file (item 5) is red for that. A row whose first three words equal
     one of the last ten Shorts' cannot be checked in the file (the history is not known then): the free mend may then reword the opening.
   - The variety rules of desk/variety-22dec never hold a Short (advice for the writer's rounds only; the gate's pair rule is off for form D).
     Two slate rows in a row with the same kind of opening, or a count in the same unit, are named to the writer, the code puts the texts back,
     and _slate_free keeps those names out of the paid rounds. So no.
5. A TEST READS THE SHIPPED FILE - tests/test_job57_slate.py::test_the_shipped_file_passes_every_check: every row has exactly the seven fields,
   passes shorts2.slate_issues (plain ASCII text; one sentence; the code's opening rules - shortseat.open_report: at most SHORT_HOOK_WORDS_MAX
   words, no greeting; the topic gate's free step 0 - its 20-word cap, English, the stay-away list; form D's title: a statement, at most 60
   characters, no question mark; both count ends or neither), unique ids, and no two rows with the same first three words. The file is empty now,
   so it passes; a bad row turns it red in the Checks.

OUTSIDE THE JOB'S FILES (needed for the done line; the least change)
- whatifs/core.py: Specials + "slate" at the end (the row keeps the id: a key not in TABS is dropped by both stores).
- whatifs/shorts2.py run(): the record line carries "slate" when the topic has one (main's line 2040), and the USED tuple adds "slate" (main's line 2168).
  Both outside 315, 1244-1569 and 2450-2580.
- tests/test_v12_release.py (Specials[-15:]) and tests/test_b3_variety.py (Specials[-2], [-3]): column pins moved BY DESIGN, with a comment.
- docs/CURRENT/SYSTEM.md: regenerated by tools/gen_docs.py (Specials 30 -> 31 columns).

COMMITS
- 8a23af67 cherry-pick of desk/variety-22dec 2b7350d4.
- 8e5b3c07 the slate: file, pick_topic, the brief, the writer's put-back, the row's column, tests.
- f6d80268 SYSTEM.md regenerated.
- 576afe59 _slate_free: no writer's round paid for the fixed texts (+1 test).
- this report.

TESTS (tests/test_job57_slate.py, 16, WI_FAKE=1 from the repo root)
RED on a git-archive copy of 8a23af67 (the commit before): 13 failed, 2 passed. The 16th test (added in 576afe59) RED on a copy of 8e5b3c07.
GREEN after: 16 passed.
- RED->GREEN a slate row wins over his own topic and the bench; the slate done = his topic as before.
- RED->GREEN a used row never returns (made, or made and kept back), read from the Sheet.
- RED->GREEN held/failed once = tried again; twice = the next row, one log line naming both Shorts.
- RED->GREEN a bad row is passed over with a WARN line, never a stop; another form leaves the slate waiting.
- RED->GREEN a broken or missing file = today's choice and one WARN line (an empty file: no line at all - this half was green before).
- RED->GREEN the brief tells the fixed lines and drops the archetype, openers and outcome; without them the brief is unchanged.
- RED->GREEN SH.write's script: scene 1's sentence and picture, the title and the count's two ends are the fixed ones; every writer call's brief
  has them; the three contest prompts differ; the put-back is logged. Any other topic keeps the writer's own.
- RED->GREEN the put-back changes only what differs, twice = once, never raises; no count given = labels untouched.
- RED->GREEN a row breaking the opening rules is red (too many words, two sentences, a greeting, a stay-away word, a named city, a question
  title, a long title, one count end, an empty field, non-ASCII, a number for text).
- RED->GREEN the shipped file's check.
- RED->GREEN through the real shorts2.run (fake mode, stopped at the first spend): the Short's row carries "slate"; L1 twice, then L2.
- RED->GREEN the readers of "origin" (brain level, seed hints, the USED tuple, the topic gate at the voice, the column).
- RED->GREEN (576afe59) no writer's round is asked to shorten a fixed 11-word first sentence.
- GREEN before and after (guards): a winner's follow-up wins over the slate; the test's own rows differ as the shipped check asks.

CHECKS.YML STEPS RUN HERE: Plan Guard GREEN; node --test mission_control/test_worker.mjs 17 of 17; tools/gen_docs.py (SYSTEM.md count line);
LF and ASCII on every changed file (whatifs/core.py keeps the 10 non-ASCII bytes it already had on main; this job added none).
THE WHOLE SUITE: SUITE_RESULT
The free rehearsal and the L1 trial are left to the push's own Checks (part 1).

BEFORE "ABOUT TO MERGE": origin/main had not moved (9236fe80), so the merge was a no-op; tools/gen_docs.py changed nothing more.

WHAT THE DESK SHOULD KNOW / LEFT
- The file ships empty: the five rows are the desk's to type (text only). Keep each first sentence near shortseat.hook_words() (6 to 8 words at
  today's pace): longer ones (up to SHORT_HOOK_WORDS_MAX 12) pass the file's check, but the short gate may hold the voiced line for ending after
  SHORT_HOOK_BY_S, and the opening retry (a paid rewrite) then shortens it.
- shorts2.run still records the hook archetype hook_for drew (column "hook", the brain's hook tag) and the outcome outcome_for picked (column
  "outcome"), not the slate's own opening and ending - run() is outside this job's FILES. formats.past_turns reads the real opening from the
  words, so the variety rules are right; the brain's hook and the outcome counts are off for these few Shorts.
- The free mend, the opening retry, the gate mend and the ear rewrite are TOLD the fixed lines (the same brief) but nothing in code checks the
  first sentence's event or the title after them (outside the FILES). SHORT_HOOK_TRIES ships 0, so shorthook.before_spend does not rewrite the
  first line today; above 0 it could.
- Parallel jobs: core.py's Specials line (a one-word conflict with any job adding a column), formats.short_brief (Job 56, form D) and shorts2.py
  (Job 54) may need a merge; the code here keeps to new helpers and one-line hooks to make that small.
- LEFT of the done line: nothing. The merge is the owner's tap.
