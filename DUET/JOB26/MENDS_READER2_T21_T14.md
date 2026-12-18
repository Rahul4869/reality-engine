# MENDS READER 2 - T21 (76befa4) and T14 (d0dec05) on mends-18dec, and T22 settled (18 Dec 2026)
Labels: CHECKED = file:line read at d0dec05; RAN; INFERRED; NOT CHECKED. Clone read by git show/archive only; runs in scratchpad/reader2/mut.

## VERDICTS
- T21 76befa4: FIX FIRST (one item). The five tries do what F53 asks and nothing else (run() only, +1 test file, no old test touched);
  each try is guarded by its own case (table). FAULT: a LAD.enter raise is now caught (shorts2.py:1763-1764) and the Short is POSTED with
  NO ladder row, for good: nothing re-enters it (only caller shorts2.py:1763) and breakout.py:180 skips a Short with no ladder row, so a
  breakout among them is never followed up and its topic never gets the long video (ladder.read walks ladder rows only, ladder.py:130).
  One WARN is all; caretaker.last_runs counts ERROR only (caretaker.py:209). LEAST FIX: ladder.read (each tick) enters every made Specials
  Short with no ladder row (enter is once-only, ladder.py:65) and logs one ERROR. RED TEST: LAD.enter raises in SH.run; then
  LAD.read(now): LAD.row(sid) is not None (RED at d0dec05: None).
- T14 d0dec05: FIX FIRST (one fault, plus words). FAULT, new by T14: funded() for GitHub runs _machine_raise_told AFTER the limit is written
  (dash.py:1227, :1229); it re-reads Settings (set_setting clears the cache) and writes MACHINE_WARN_SENT unguarded (dash.py:1237-1238).
  A Sheet error there raises; handle_action acks "not done ... Tap it again in a few minutes" (dash.py:813); the second tap ADDS the
  figure again (dash.py:1226-1227): 33 + 8 + 8 = 49, so the pipeline counts 8 more than GitHub allows and the "nearly used" alarm comes
  too late (the F44 harm). RAN (scratch test, set_setting raising on MACHINE_WARN_SENT only): funded raised, limit already 41. LEAST FIX:
  try: _machine_raise_told(old + usd) / except -> log WARN (tags stay, as before T14). RED TEST: that case returns (True, ...), limit 41.
- T22 (not committed): the typist is right for this branch, the audit only for the files it ran (below). Add only the hold test.
## T21 - the five tries (what is lost when each fails and the Short goes on)
1 LAD.keep: practically never raises - keep catches all and returns "" (ladder.py:45-59). Lost: the footage archive; LAD.enter notes
  "footage not kept" (ladder.py:67); the long video would open with new pictures. CHECKED.
2 BR.tag: lost: the Video_Features row (brain.py:49-57). LATER WRONG, quietly: brain.ingest_shorts backfills a missing tag once the Short is
  public (brain.py:300-305) with hook "unknown", length from sec 0, lead ENSEMBLE, origin "ai", no arm, no holdout, the FORMAT as premise
  (brain.py:236-237): the learning core learns from false features. Follow-up (not blocking): the backfill reads hook, format, sec from
  the Specials row. INFERRED from the code read, not RAN.
3 BR.forecast: lost: one Forecasts row (brain.py:177-195), nothing depends on it. 4 put_thumb: practically never raises (own try; _kv()
  reads env only, dash.py:853-855); lost: the picture on his Recent row. Both CHECKED.
5 LAD.enter: see the T21 verdict; also went_public refuses (ladder.py:79) so drop_masters never frees its Drive master (ladder.py:106-107);
  a viewer Short is not counted in the weekly cap (shorts2.py:304-305) and its comment anchor is lost (ladder.py:68). CHECKED.
- Money twice: no (row made at :1758-1761; _spent_premises counts made rows, shorts2.py:287-295); before T21 a raise in 1-4 wrote FAILED,
  which it skips, so the premise could be bought again - closed. No stop-before-pay raise passes these tries (all after make; none pays).
  Posted without its record: 2 (wrong tag later), 5 (no ladder row). Who learns: one WARN in Run_Log; no row mark, retry or owner line.

## Flags ruled
(a) At the tip the LAD.enter raise no longer skips the hand-over: RAN - undoing its try gives "AssertionError: ('enter', [], 'MADE')". Not a
    dead end by that road any more. Residual, not T21's: a job killed between _put (:1761) and the hand-over (:1766) leaves status "MADE";
    hand_again takes only HANDOVER_* statuses (shorts2.py:1993); no other sweep found (grep specials, release, manage, makeup). INFERRED.
(b) footage None: harmless. The Sheet writes None as "" (core.py:460); every reader uses `or ""` (ladder.py:67, :85; opening.py:72, :244).
(c) pace not withdrawn: true (dash.py:1236 drops base and over only). The pace row (INFORM, closes itself after 336 h, notify.py:60,
    :465-467) keeps the earlier run-out date and its tag blocks a corrected pace mail; the 50/75/90 tags stay too, so the new limit's
    percentages are not told this month. Pessimistic, not dangerous; the base alarm still guards the stop. Follow-up.
(d) Read as the owner: "over" fires when GitHub still runs PAST the counted limit (machine_time.py:244), often because he raised already, yet
    says "After you raise GitHub's budget" - an invitation to raise his money again. Fix: "If you raised GitHub's budget, tap I raised it".
    "with the exact figure" (machine_time.py:13) vs the page's box "USD added to the budget" (mission_control.html:1119): say "with the US
    dollars you added", else he may type the new total (33 + 41 = 74). PAY's "To have it made now GitHub needs a payment method"
    (machine_time.py:15) is old text: no "it" in the pace and base mails, and he has a budget. Every machine_time mail still carries Budget
    +5 / -5 (BUTTONS, machine_time.py:11, kept by the plan) and a +5 tap replies "Tap again for each further USD 5" (:257): a raise of 8
    lands at 38 or 43, never 41 - F73 still reachable. Else at the tip (RAN grep): core.py:1289 note, mission_control.html:549 and
    DUET/DASH_HOME_RENDERED.html:549 (demo card), ENFORCEMENT_MATRIX.md:210, button pins; "once for each USD 5" only in test_m12's asserts.
(e) No true warning lost: RAN (scratch tests) - raised by 1, still over: over told again (old row ANSWERED, new one OPEN); raised by 1, still
    low: base told again the same way (dedupe by OPEN rows only, notify.py:413-414, :549-550). Gap: to the next tick. Not withdrawn by a
    raise (outside the plan): the "Held for machine time" alarm (no closer) and the Money tab's "Held" for the month (machine_time.py:177).

## T22 settled (RAN, mut copy of d0dec05, each gate `if False:` alone, each file alone)
- Plan door (shorts2.py:1691): tests/test_v12_money.py RED (KeyError 'id' at :349: the run went past the door); the audit's own files
  test_v11_shorts 6, test_short_fixes 14, test_onepr_d 6 passed - GREEN.
- File hold (shorts2.py:1765): tests/test_audit_15dec.py RED ("'MADE' == 'FILE_HELD (short_stranger)'"); the audit's own files
  test_lost_short_15dec 5, test_job3_short_formats 13, test_partb_to 26 passed - GREEN.
- The audit's GREEN held only for the files it ran (its own note, STRUCTURE_AUDIT_PART3:134); "no test guards" is false on this branch. At
  the audit's commit 65c8fc7 and on main 6ea856a (git show): the door test exists, test_audit_15dec.py does NOT - there the hold was
  unguarded (not run). Typist's guard file: the door test adds only a clearer message; the hold test ADDS publish=True checks the existing
  one lacks (one special_held line, MU.short_lost == 1, never handed to Publishing; the existing runs publish=False, asserts the status only).

## Mutation table (tip baselines GREEN: m12 3, keep 5, gates 2, v12_money 34, audit_15dec 16, my scratch extra 3)
| T21 try undone (keep / tag / forecast / put_thumb / enter, each alone); enter's WARN -> pass | test_m_keep_after_make | RED each, own case |
| T14 PAY, over, base old words; no _machine_raise_told; tags kept; base tag only; rows open; base row only | test_m12_machine_mails | RED each |
| T22 door / hold | see T22 | RED in the typist's files, GREEN in the audit's |  No T21/T14 mutation stayed GREEN; footage None vs "" not mutated (no reader differs).

## Not checked
Whole suite; any run on main; production Sheet; mails as rendered; BR.tag backfill (read only). Others' tests shared the laptop; no timeout; none of mine left.
