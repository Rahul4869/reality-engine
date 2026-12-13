CREDIT: USD 256 of 500 used

DUET REPORT - JOB 20, STEP 2 ON FINAL HEAD 4: REVIEW OF git diff 7a5a1fa...d5c3d11

Scope: 89 commits, 111 files, +3,458 / -429. Read as a stranger, for faults only, under job 8's heads (a) to (e) and
the job's (f), (g), (h). Three readers went over the diff by head; I read the main findings again at their lines in the
new tree: I measured finding 1's grade myself, and traced findings 2 (count-met stall), 3 (blind card retry), 5 (infx)
and 8 (raw dates) in the code. The rest were checked at the lines by the readers, some reproduced by them on the fake
services (said where). The desk's known items are not repeated. Nothing was mended.

## FINDINGS, THE MOST SERIOUS FIRST

1. (a)(c) The look bar's free fix darkens frame 1 AFTER the margin was checked and the clips were bought, so a Short
   whose picture passed the margin is held by short_first, a measured fault he cannot post.
   Where: whatifs/shorts2.py:993-994 (the margin check on the picture), :1300-1311 (look fail -> `regrade` with
   render.GRADE, render.py:20 "eq=contrast=1.06:saturation=1.08:gamma=0.98,vignette=PI/5"), then contract.p_short_first
   (contract.py:988) on the regraded file; org/shortseat.py:47-50 (FIRST_MARGIN 3, measured on ungraded files).
   Case: frame 1's picture at grey 73 to 83 passes 70 + 3, the clips are bought, the look bar fails once, the free
   regrade runs. I put the exact grade on a 1080x1920 picture of grey L and spread 30 and measured shortseat's band
   (0.30-0.52 of the height): 72.6 -> 59.0, 79.6 -> 65.6, 83.6 -> 69.5, 89.6 -> 75.3 (spread about -0.6). So any
   frame-1 picture under about 84 fails short_first after the fix: FILE_HELD, kept, never remade (shorts2._file_hold),
   and not "judged only", so no "Post it". The free fix turns a look hold he could overrule into one he cannot.
   With SHORT_GRADE_ON TRUE (default FALSE) make() grades every Short (:1026) and the margin is short by about 11 every
   time. LOOK_BAR_ON ships TRUE. The margin should be measured after the grade, or the remake should know the grade.
   Sure: high (measured).

2. (e)(g) In a month whose long-video count is met before its last slot, a false "Production stopped" alarm goes out.
   Where: whatifs/org/memos.py:422-441 (`stall`), :406-416 (`_money_stops` steps aside only for reason "money"),
   manage.py:637-642 and governor `start_reason` "count".
   Case: PUBLISH_DAYS Sat, STANDARD_MAX_LONG_PER_MONTH 4; January 2027 has five Saturdays. Made 2, 9, 16, 23 Jan; the
   30 Jan slot is refused for "count" (JOINB J8 now sends nothing for it). On 30 Jan evening no video was uploaded in
   7 days and none is in the making, so he gets "No long video was made in 7 days ... The pipeline tries again at every
   run" - false: nothing starts until February, by design. The reader reproduced it on the fake services. Recurs in
   every month with five slot days. Sure: high.

3. (b) The F12 mend brings back paid retries with no limit. whatifs/voice_trial.py:146-168 (`blind`: ELEVEN_TRIAL_AT
   now stamped only after a card is sent, :167), :198-200 (take 1 failing re-raises), :89 (`_say` raises when Eleven did
   not voice it); cli.py:297 calls it after every made Short.
   Case: Eleven cannot speak (its month stop reached, fal credit empty, or it is failing), but G.tool_on("voice_short")
   and extras_allowed both say yes. Take 1 falls back to Google, a paid gemini_tts row is written, `_say` raises,
   nothing is stamped; the same after every later Short. Reproduced by the reader with ELEVEN_MONTH_USD 0: three calls,
   three paid Google takes, ELEVEN_TRIAL_AT empty. Small rupees a time, up to SHORTS_PER_MONTH a month, but unbounded,
   and the takes are not GROWTH_ITEMS so the growth allowance never sees them. The blind card still has no line in
   costguard.lines (hard rule 2). Sure: high.

4. (a) The remake-before-buy misses two more cases. whatifs/shorts2.py:993-994.
   (i) Spread has no margin: a picture at spread 20.0-20.5 is ok and not remade; scaling and x264 crf 19 smooth fine
   texture (a reader's run: 15.24 -> 14.73 through the same scale, crop and encode; the regrade takes about 0.6 more).
   tests/test_third_margin.py uses flat fields, whose spread survives, so it cannot see this. Sure: medium-high.
   (ii) A remade frame 1 still under the floor is measured again (`first = dict(... remade=True)`) and nothing acts on
   it: every clip is bought, then short_first holds it (a night premise). Sure: high on the path; whether to stop the
   buy is the desk's call.
   (iii) FIRST_MARGIN's drift (0.8 median, 1.4 most) was measured on fake clips, which start on the picture itself
   (media.py:246-257). When shot 0 is a paid hero clip, frame 1 is the video model's first frame, which re-renders the
   picture. The margin has no model drift in it, exactly where money is spent. Sure: medium-low (depends on the model).

5. (g) The "Strategy decided" card can say "infx" and "needs 0 of its own Shorts". org/strategy.py:153 (ratio = inf when
   the format's median is 0 and the others' is above 0), :162-164 (f"{ratio:.1f}x" -> "infx"; gap_need(inf) -> 0),
   reaching him through text_of (:581) / tell (:593). Sure: high on the text path; a median of 0 needs a small channel.

6. (e) The F8 mend changed the stall alarm's key (was the newest `updated`, now the newest `uploaded_at`, memos.py:400-404,
   :435), so a stall that is already alarmed when this merges gets a second identical alarm on the first watchdog pass:
   notify dedupes by key only. Also, a MADE row with no `uploaded_at` (videos made before 0f11ea9, 7 Dec) now counts as
   never made, with no fallback (earn.py:96 falls back to public_at, uploaded_at, updated). Sure: medium-high on the
   duplicate when a stall alarm is live at the merge; the second depends on the live rows.

7. (b) Format C's ear rewrite asks the money door for too little. shorts2.py:1164 (`est = STRG.miss_inr(...)`),
   stranger.py:182-185, call at :1177: the rewrite may return FMT.short_tokens("C") (about 2.6 times a B script) but is
   priced as one SHORT_VARIANT_EST_INR (Rs 12); costguard's writing line scales by short_scale, this door does not.
   About Rs 19 under-asked per C ear miss; the rewrite has no line of its own in costguard.lines (as for A and B).
   Sure: high on the code; the rupees are an estimate.

8. (g) F20 is mended in one line only: whatifs/scoreboard.py:139 and :212 (the urgent ypp_tier cards) still say "by our
   reading of 2026-12-11", and :112 says "The bars rise on 01 Feb 2027" (not his "Mon 1 Feb"). Sure: high.

9. (g) F7's kind remains in other tap handlers that dash.route and WhatsApp show after "Done: " (only push.py uses
   notify.UNDONE): eleven.py:823 "Done: not a number", :825 "Done: that is not the offered budget", :833 "Done: done: the
   month's budget is Rs 6,370" (word doubled), builds.py:212 "Done: it was no longer waiting". Sure: high; low harm.

10. (c) The verdict stamp is measured only when it was drawn. shortab.py:622-630 and :822: `ass()` skips the stamp when
    loop_at - a <= 0.3, so stamp_band is absent, type_report measures nothing and short_type passes a format A or C
    Short whose verdict never showed (story_report checks the words in the script, not the file). Sure: medium (needs a
    very short last scene).

11. (e) A VOICE_WAITING Short that the money door refuses stays due on every tick and, while it does, blocks orders, the
    push and the cadence (shorts2.py:240 and :1222-1226). Sure: medium (seen by the money reader at the lines).

12. (f) Low. The tick's one batch (manage.py:386) now pulls 55 whole tabs every tick, Run_Log and the dashboard's tabs
    included even with DASH_ON FALSE: one request, but the payload grows with Run_Log; a missing tab makes it 3
    requests until the next ensure_tabs. Sure: high on the code; the cost is small.

13. (d) Limits and pinned asserts that moved (each labelled as a design change; I found none made to pass a gate):
    showfx RED_SWING 0.10 (a 0.22 against 0.30 alternation is no longer a flash; proven both ways); drawn.BOUND shrank
    (label 48->43, t 14->12, text 34->30, unit_cmp 8->6, name 22->20) and media.clean_graphic now cuts a number card's
    time at 12 characters, so "After 1 minute" draws as "After 1", a number without its unit - the test
    test_v12_u1fix_217 was rewritten to "In 1 minute" rather than pinning the cut; tests/test_v12_strategy.py's fixture
    moved from a 3.4x to a 34x gap because the rule changed; test_mend_11dec.py's "not a matter of taste" now asserted
    only for rows that are not "not every gate ran" (the other branch asserted). No test deleted, skipped or marked
    expected-fail. Sure: high on the facts; the BOUND cut is the one that shows on screen.

14. (d) A new test that passes only with the film's font in the working folder. tests/test_format_c.py:239
    (test_c3_a_whole_story_is_planned_..., new in this diff) searches the captions for "NEW MOUNTAIN" on one line;
    shortab.fonts_dir() (shortab.py:409-411) takes fonts/ when it exists, else /usr/share/fonts, and in the fallback
    (DejaVu) the stamp wraps into "NEW" and "MOUNTAIN". GitHub's unit-test step has no fonts/ in any shard (the fonts
    step is shard 1 only, after the tests), so the test is very likely red on GitHub's shard 6 (report 20C, red 1).
    Sure: high (reproduced both ways).

(h): nothing. Every .py file the diff adds or changes passes py_compile and ast.parse(feature_version=(3,11)) on Python
3.11.18; no 3.12-only call found.
(a) beyond 1, 4 and 10, and (b) beyond 3 and 7: nothing found in release.py, contract.py, format C, clipsound's
`_by_url`, governor, costguard, checkpoint, episode, builds or media.

## THE MENDS (checked, not listed again)

- F1 clip sound: OK. Download, decode, write and a refused second part all leave the paid mark (clipsound.py:189-192,
  :210, :221); the test fails on the old code.
- F2 outage tries: OK. Per slot, shared across its failed rows: at most 2 + 3 tries; the test fails on the old code.
- F3 judged word: OK. release.judged (release.py:718-724) admits only the judges' own verdict words; all three doors use
  it; the test fails on the old code.
- F4 build card: OK. Answered, defaulted, expired and dropped cases fail on the old code; a new month still gets a card.
- F5 / F6 tick reads: OK. Premise_Bench, Palace_Items, Palace_Playbooks are in the held batch; test_third_t13 fails on
  the old code.
- F7 "Done: True": OK for the push; the same kind remains elsewhere (finding 9).
- F8 stall restamp: right for the case named; incomplete (finding 6).
- F9 money stop: OK for money; the count-met stop is not covered (finding 2).
- F10 his time cut: OK; the test fails on the old code.
- F11 QC cache: OK for "no frames" / "unavailable". Residue: the key is still the master's hash alone, so a
  "vision: off" result (QC_VISION_ON FALSE) is kept and reused after the switch is turned on.
- F12 blind card: incomplete (finding 3, and no costguard line).
- F13 Short music: OK for Drive, the Sheet row and os.replace. Residue: a fetch or decode failure after the Cost_Log row
  still drops the paid piece with no library row (eleven.py:659), so the next Short can buy again up to
  ELEVEN_SOUND_USD_MONTH.
- F14 "Set Rs X": OK; every text now says it holds for later months.
- F18 second part: OK; both retry paths pass short=True and the test records it.
- F20 raw date: incomplete (finding 8).
- FIRST_MARGIN remake: incomplete (findings 1 and 4).

## FOR THE DESK (most important first)

1. Finding 1 decides whether the margin works at all once the look bar fails: either measure FIRST_MARGIN after the
   house grade (about 14 levels, my measure) or let the remake know the grade. Today a margin of 3 holds a picture at 83.
2. The stall alarm needs the count-met stop beside the money stop (finding 2), and the key change wants a one-time
   carry-over at the merge (finding 6).
3. The blind voice card: stamp a try count, or stamp before paying as before, and give it a costguard line (finding 3).
4. Spread of frame 1 has no margin and a still-dark remake still buys (finding 4): a desk call on both.
5. test_c3 of format C needs fonts/ (finding 14): either the test reads the stamp's lines, or the unit-test step
   gets the fonts before the tests; as it stands the checks are very likely red on GitHub.

END
