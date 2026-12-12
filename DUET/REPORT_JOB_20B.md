CREDIT: USD 256 of 500 used

# DUET REPORT - JOB 20 STEP 2: REVIEW OF git diff bed808b...7a5a1fa (FINAL HEAD 3B)

Scope: 188 commits, 195 files, +13,123 / -793 (product code about 6,300 lines, tests about 6,800). Read as a stranger, for faults only,
under job 8's heads (a) to (e) and the job's (f), (g), (h). Four readers went over the diff by head; I then read every finding below
at the lines it names in the new tree (1 to 5, 7, 8, 10, 14, 15 and 20 traced end to end; 6, 9, 11 to 13 and 16 to 19 checked at the lines, not
run). "Sure" says how sure and why. The desk's known items (the long video's capitals, TV-e / W-e, test_safety's Windows restore, the S1-S3 old
sound bed with the ladder off, hdgate.py:106 / publish.py:372, V12_TOOLS_B_COUNTED) are not repeated. Nothing was mended.

## FINDINGS, THE MOST SERIOUS FIRST

1. (b) A clip's sound can be paid twice. whatifs/clipsound.py:160-164 (`_buy`) with :194-196 (`sound_of`).
   Case: live, the fal call returns and its Cost_Log row is written (:160); then `MD._paid_dl(url, reply)` (:164) fails all its tries
   (a RequestException / OSError), or `sf.read` / `sf.write` raises. That error is not `Billed`, so `sound_of`'s except never calls
   `_mark_paid`; no `.paid` mark is left. The next `sound_of` for the same clip finds no sound and no mark and buys again. A long video
   calls `sounds()` twice in one job (the prefetch after the assets, and again at the render), and a resume or re-render calls it again.
   `_buy`'s own docstring says "A failure after the row is written raises Billed" - the download and the decode break that promise.
   Sure: high (the code path is direct).

2. (b) A long video's outside-service failures have no bound on paid tries. whatifs/checkpoint.py:38-42 (`counted`), whatifs/manage.py:645
   and :646, whatifs/episode.py:129 and :933-935; switch OUTAGE_FREE_TRIES_ON, default TRUE (core.py:484).
   Case: a try fails with an error `steward.outside_cause` reads as outside (Claude 529 overloaded, a Gemini 429, "YouTube did not
   answer"). It is marked outside=1, so `counted` = attempts - outside = 0 while the slot is 6 or more hours away, and `tries < 2` stays
   true. When the failure came before the first checkpoint (in the writers' room), `_resumable` has nothing to resume, so the next tick
   (30 minutes) starts the writing again and pays it again. With PRODUCE_AHEAD_HOURS 30 and SLOT_MAKE_H 6 that is up to about 48 paid
   tries for one slot during an on-and-off outage; only the month's cap stops it. A failure after the render resumes from "hold" but
   pays the post-render paid looks again each time. No line in costguard counts these tries.
   Sure: medium-high (the count is plain; how often an outage flaps is the unknown).

3. (a)(c) A look check that could not judge can be released on his "Post it" as if it were a judgement. whatifs/shorts2.py:127-140
   (`JUDGED`, `judged_only`), whatifs/release.py:722-730 (`looked_not(word=True)`) and :732-750 (`rule`).
   Case: `short_look` comes back FAIL from contract.py:1450 "check crashed: ..." (any exception in the probe, e.g. Look_Log unreadable),
   or from contract.py:1121 "the stored verdict is not the code's verdict on its own answers" (an integrity fail: the stored look cannot
   be trusted). The Short is FILE_HELD (short_look); the breaker's `judged_only` sees FAIL for each name and offers "Post it";
   `looked_not(word=True)` accepts any FAIL; `rule(word=True)` passes; the Short is uploaded. Both docstrings say "never for a check that
   could not look". The newest commit (988d2db, "his Post it overrules a judgement only, never a measured fault") made exactly this rule.
   Sure: medium (the path is real; a crashed look is rare).

4. (e) A held repair sends the same card again after every answer. whatifs/builds.py:87-96 (`_priced`) and :152-189 (`wait`), with
   whatifs/notify.py:225-226 (`send` dedupes against OPEN rows only).
   Case: a failed run asks for a repair; the build money does not hold it; `wait` sends build_wait (key build_wait|<k>|<month>). He taps
   "Wait for the 1st" (row ANSWERED). The fault is still there, so the next failed run (often the next tick) asks for the same repair,
   `_priced` calls `wait` again, and `send` finds no OPEN row with that key: a new identical card goes out. A held repair opens no pull
   request, so tools/repair.py's recent-repair guards do not stop it. The docstring promises "ONE card a month".
   Sure: medium-high.

5. (f) An idle tick reads Premise_Bench outside its batch, every tick, for ever. whatifs/manage.py:467-469 -> whatifs/seedbook.py:102.
   Case: once SEED_DONE is set, every tick (paused or not, the paused branch reads first) runs `st.rows("Premise_Bench")`; Premise_Bench is
   not in TICK_TABS (manage.py:364). SEED_ON stays TRUE, so the read goes on after no WAITING seed is left. Sure: high.

6. (f) More reads outside the batch while one of his words waits. whatifs/touches.py:209 and :238 (`follow`, from desk._tick_two each tick).
   A row with use "once" reads Palace_Items and Palace_Playbooks (not in TICK_TABS) every tick until a creative run uses it; a row with
   use "topic" reads Premise_Bench every tick until its Short is made. Sure: medium-high.

7. (g) His tap on a push card is answered "Done: True", or "Done: recorded" when nothing happened. whatifs/push.py:187-192 with
   whatifs/notify.py:611-613. `_answer` returns `start()` / `stop()` / True; `answer` makes it `str(h(row, choice) or out)`. Start, Stop
   and Keep reply "Done: True"; a refused Start (push already on, or its date passed: push.py:144 returns False) becomes "" -> "recorded"
   -> "Done: recorded". He reads that a push started when it did not. Sure: high.

8. (e) The stall alarm closes on a false "made" and fires again for the same stall. whatifs/org/memos.py:409-418. `made` and the alarm key
   both come from the Episodes `updated` stamp, which the day 7-9 packaging check (manage.py:1683), `_judge_swaps` (manage.py:1717) and
   recover_stuck rewrite on an old LIVE row with no new video. Case: production stops, the alarm goes out; the packaging check stamps the
   last LIVE row; the next watchdog pass closes the alarm ("a long video is in the making again", false); seven days later a new alarm
   under a new key. Sure: medium (I traced the stamp writers; I did not run it).

9. (e) Two messages for one money stop, the second with a wrong cause. whatifs/org/memos.py:398 and :415-421, with governor.py:837-853.
   STALL_TOLD_BY looks only at money_stop rows OPEN or QUEUED. Once he answers the money alarm (or it lapses at 72 h) and 7 days pass
   with no video, "Production stopped ... the pipeline tries again at every run" is sent, though nothing starts until the 1st.
   Sure: medium.

10. (g) A cut time in the WhatsApp list. whatifs/wa.py:182-186 and :106 (`[:72]`). The row description is "<default> at <his_time>"
    (his_time is 19 characters, "Sat 12 Dec, 9:58 am"), cut at 72: CARD_FALLBACK's default (54 characters) shows "... message at Sat 12
    Dec, 9:"; a default of 70 characters loses the time. Sure: high (arithmetic on the strings).

11. (c) The long video's final check is cached by the master's hash, also when the picture judge did not look. whatifs/episode.py:1141-1152.
    The cache keeps `chk` unless a problem is `vision_unavailable`; qc.py:157 ("no frames") and :168 (QC_VISION_REQUIRED FALSE) return no
    problem with info "vision: no frames / unavailable", so a not-looked pass is cached and reused on a retry over the same master. The
    key also leaves out the QC cells and levers that may have moved between the tries. Sure: low-medium.

12. (b) The ElevenLabs blind card pays outside the extras door. whatifs/voice_trial.py:146-202 (`blind`, from `trial()` :61 once
    `EL.picked()`): 2 ElevenLabs takes and 1 Google Pro take, with no `governor.extras_allowed()` and no costguard line; the path it
    replaces asks (`trial()` :66-69). Side case: with `voice_short` yielding, the "eleven" take is spoken by Google, `_say` raises, the
    paid Gemini take is lost, ELEVEN_TRIAL_AT is already stamped and the card never comes. Sure: high on the fact, the money is small.

13. (b) A bought Short music piece can be paid again. whatifs/eleven.py:617-625: the cost row is written first; if `PUB.drive_upload`,
    `os.replace` or `safe_append` then fails, the paid piece is dropped and the next Short buys the same kind again. Live, `file` is
    "drive:<id>", so the own-piece lookup by tag (:633-635) never matches outside fake mode. Sure: medium.

14. (g) "Set Rs X" changes every later month; the cards say it is for now. governor.py:846-849 ("Tap Set Rs X to go on now") and
    builds.py:176-185 ("A month's budget of Rs y would, and it starts at once"). Both taps write BUDGET_FLOOR_INR and BUDGET_CEILING_INR
    (eleven._budget_answer), the cap of every later month too. Sure: medium-high.

15. (d) A pinned number turned into an either-or, and the "fewer Shorts" branch is pinned nowhere. tests/test_v12_money.py:317 (commit
    22ec66a). Was `not fits and fit == 6`; now `fit == 12 or (not fits and short_by > reserve and bridge.short_inr > 0)`. A bug that makes
    the else branch return 0 new Shorts passes it; :319 (MONTH_RESERVE_INR 0) now asserts 12 where 7 fitted, i.e. 12 Shorts on money for 7,
    bridged by shorter hero clips. The old comments ("nine, not twelve", "= 7") still stand beside the new numbers. The pins moved inside
    the code commit, not in a commit of their own. Sure: high on the test; the bridge itself is the desk's ruling (see DESK 2).

16. (d) A test that no longer looks for a card. tests/test_af_L7a.py:47-50 and :64-66 (commit 4f9336e): `builds._keep_open` is replaced by
    a recorder and the asserts became `cards == []`; nothing checks that the held build has its Merge card any more. Sure: low-medium.

17. (d) A cut with no lower bound. tests/test_patch1_owner.py:47 and :57 (d07ecda): `== text[:90]` became `len <= 90 and startswith`;
    `== 1500` became `<= 1500`. An empty cut passes. The reason (whole sentences) holds; the floor was not kept. Sure: low.

18. (b) Smaller money points, low: builds are booked at BUILD_EST_USD 1.5 while a run may spend up to BUILD_MAX_USD 2 and "a little more"
    (builds.py `_book` / `_priced`), so part of a build's real spend never reaches Cost_Log; shorts2.py:1051 prices a Short's re-voice with
    the long video's voice line (`CG.voice_inr(seconds)` without short=True) in a month where only voice_long yields.

19. (f) While a Sheet lacks Sound_Library (before the daily learn's ensure_tabs), every `yields()` call re-reads it and gets a 400:
    governor.py:638 and :676, eleven.py:596, core.py:376-384 (a failed read is never kept; safe_rows swallows it). hold() itself falls back
    correctly and does not loop. Dozens of failing reads a tick against the 50-a-minute pacing until the tab exists. Sure: medium.

20. (g) A raw date to the owner: whatifs/scoreboard.py:106-108 "(the numbers of 2026-12-11: ...)", not his "Fri 11 Dec". Sure: high, minor.

(h) Python 3.11: nothing more. Every .py file the diff adds or changes parses with Python 3.11.18 (ast.parse, all of them, by me and
again by a second reader); no 3.12-only call found (itertools.batched, typing.override, Path.walk, PEP 695, nested same quotes). Step 1
ran the whole suite on 3.11.18 as well.
(a) beyond 3: every Short path reaches `_release` and its `rule`; `hand_again` refuses a row whose checks is not "pass"; a FILE_HELD or KEPT
Short gets no Approve card. Nothing else found.

## FOR THE DESK (most important first)

1. GATE_RECORD_ROWS ships with nine rows that no longer hold anything (core.py:1810; contract.py:1422-1426; shorts2.py `_not_checked`;
   commit ea42246 ROLES B1, "his item 636"): council_held, strategy_live, research_cadence, learning_due, dept_contract, decisions_executed,
   takeaways_written, palace_cited and the Short gate's short_contract. A Short whose short_contract FAILs, or a long video whose
   dept_contract or palace_cited FAILs, is now posted. CLAUDE.md still names dept_contract and cite.verify as enforcing and short_contract
   as part of the Short gate; ENFORCEMENT_MATRIX.md has rows ROLES R1-R7 but none for ROLES B1 or B2, and the owner's ledger has no item
   636. conftest sets the cell to "" for every older test, so the old holding tests prove only the empty cell. If this is the owner's
   word, it needs its ledger line and matrix row; if not, it is the largest change of gate behaviour in this diff.
2. The count is kept by cutting hero seconds (22ec66a, "the desk's ruling"): split's fit is set to the plan whenever the reserve plus
   "fewer clip seconds in every Short" bridge the gap. CLAUDE.md:78 ("a plan that does not fit is said, never forced") and
   ENFORCEMENT_MATRIX.md:125 were not changed. Whether a shorter hero clip in every Short is better than one Short fewer is a breakout
   question (Hard rule 3), not a money one.
3. AUDITOR_ON and PREMORTEM_ON now ship FALSE and manage.roles_b2_upgrade turns them off in his live Sheet; ORG_QUIET_KINDS makes audit_p0
   a log line (266dbf8, "item 636"; no matrix row). The monthly auditor stops, and its P0 no longer reaches him.
4. The seeds moved to BUDGET 6370 and 12 Shorts (0bdf990). OWNER_REQUIREMENTS_LEDGER.md line 40 still says "The Settings defaults still
   seed a new Sheet with 5350 and 8" - now false. 6370 + GitHub's most (125) = Rs 6,495 all-in on a new Sheet, above his aim of Rs 6,000.
   test_v12_mru1e.py:27 and tools/rehearsal.py:303-304 now assert at the seed, so his live 5,800 is not rehearsed.
5. An open pull request's card now expires after 7 days and the change is closed (4f9336e, "TO2 by design"); the pin that protected the
   old promise was rewritten in the same code commit (tests/test_mend_11dec.py:418).

END
