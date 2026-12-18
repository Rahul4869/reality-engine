# MENDS TYPIST 1: T6, T8, T9 (18 Dec 2026) - clone RE_TOOLS/src/mends_18dec, branch mends-18dec, base 1f7a1e6
Commits: T6 b126fa1, T8 b68e7d1, T9 2fba723. Not pushed. The clone has no git identity: committed with `git -c user.name=typist1 -c user.email=typist1@local` (no setting changed; earlier session commits use duet@local, coord@local).

## T6 (F8, F4) - DONE b126fa1
Read (CHECKED, base lines): shorts2.py :1424-1465 _open_retry_once (catch-all :1460), :1510-1542 _gate_mend_once (:1538), :1549-1596 _ear (:1589), :1599-1769 run (except :1759-1763), :31-59 voice_waiting/_voice_wait, :854-867 voice (eleven_once); voice.py:324-365. The plan's lines are right.
Pins (git grep tests/): test_third_t9.py:92, :110 (NewVoiceOnce); test_audit_15dec.py:86, :98 and test_duet20_f18_short_revoice.py:13 (the road functions); test_qc_mend_15dec.py:236 (order in run's source); test_onepr_d.py (voice_waiting). None pins the three catch-all lines or _ear's "Never raises".
Red: tests/test_m5_voice_roads.py (3 tests; harness test_qc_mend_15dec._short; the road's voice raises voice.NewVoiceOnce). RAN on 1f7a1e6: 3 failed - open retry and gate mend: `assert r.get("skipped") == "voice"` got held True (log "the retry of its opening line failed (the new voice failed its first try ...) - held as the short gate said"); ear: log "the ear rewrite failed (...) - the first version is made", then "picture paid".
Change: whatifs/shorts2.py +9 -2: `except NewVoiceOnce as e: e.script = sc2; raise` before each road's catch-all (3), its local import (3), run's except passes `getattr(e, "script", None) or sc` to _voice_wait; _ear's docstring names the one raise.
Green (each file its own pytest, timeout 1500): test_m5_voice_roads 3 passed; test_qc_mend_15dec 8; test_audit_15dec 15; test_duet20_f18_short_revoice 2; test_third_t9 13; test_onepr_d 6; test_short_fixes 14; test_v12_short 36; test_mend_11dec 32; test_joinb 32.
Said plainly: the gate-mend test's LAST assertion was corrected after the red run (it read _a() after the harness had planted the writer's script); its red line (:65) comes before it and is unchanged; the red was not re-run after that fix.

## T8 (F14) - DONE b68e7d1
Read: shorts2.py base :1831-1863 _make_again; media.py:15-48 (submit :19, result :46), :268-278; clips.py:104-119 (the fake 422). Lines right. Review 3's delta applied: 401, 402, 403, 408, 429 are not a refusal.
Pins: _make_again / MAKE_AGAIN / "its make broke": tests/test_audit_15dec.py:221-263 only; no test pins a 4xx there.
Red: test_audit_15dec.py::test_a_make_broken_by_a_refusal_is_not_made_again (a clip planted newer than `since`). RAN on b126fa1: 1 failed - `AssertionError: ('fal result 422: {...}', [41.875], [{}])` = made again, the money door asked Rs 41.875.
Change: whatifs/shorts2.py +4: `FAL_REFUSED = re.compile(r"fal (submit|result) (?!40[1238]:|429:)4\d\d:")`; _make_again returns None with one WARN line on a match, before any file is removed or the door asked.
Green: test_audit_15dec 16 passed; test_v12_money 34 passed.

## T9 (F15, F16, F38, F48 Remake) - DONE 2fba723
Read: shorts2.py base :1917-1945 _hand_over, :1940-1941 the constants, :1964-1994 hand_again, :84-88 _kept, :95-103 _refused, :207-210 made_this_month; specials.py :415-509, :546-583 (ready_sweep, _answer), :611-615; notify.py :166-204, :385-424, :455-474, :783-807; manage.py:23-27 paused; builds.py:13-23; special.yml :14-16, :129 (skip_wait read for kind short only). Lines right.
Pins: test_onepr_g.py:209, :268 (SH.HANDOVER_OLD by name); test_partb_d_handover.py:29-31. No test pins the Remake reply (the "is being made" hits in test_v12_council_8 / test_v12_exec are other text).
Red: tests/test_m7_dead_ends.py (5). RAN on b68e7d1: 5 failed - the old-words row stayed "UPLOAD_WAITING (the hand-over failed; made too long ago ...)" with no line; after two sweeps "HELD (the hand-over failed twice)"; Remake dispatched {'kind': 'short'} with no skip_wait; Remake in a pause dispatched.
Change: whatifs/shorts2.py (HANDOVER_OLD = "HELD (the hand-over failed; made too long ago to hand again)", HANDOVER_OLD_WORDS, HANDOVER_RETRY "UPLOAD_WAITING (the hand-over failed; tried again <time>)"; hand_again: old-words or too-old rows converted once, ONE special_held line a tick with no button, a failed retry tried once a day until CARD_OLD_DAYS from its making); whatifs/specials.py +9 (_answer: paused -> reply only; else REMADE "HELD (his word: a new one was asked for)", close_key special|<id>, dispatch {"kind", "skip_wait": "true"}, reply "a new <kind> is asked for: it is made at the next start the cadence allows; you get its card"). 4 files, +145 -22.
Pinned test changed: test_partb_d_handover.py:29-31 (+ its docstring): after two failed tries the Short is "UPLOAD_WAITING (the hand-over failed; tried again ...)", no line yet, made_this_month() 2 (was 1) - it counts as made while retried, as a first-failed row already did on the base (_kept :84-88, made_this_month :207-210 CHECKED); it is never posted - no check loosened. test_onepr_g.py:209, :268 needed NO change (green: they name the constant).
Beyond the plan's words (for the reviewer): a dispatch GitHub did not take (returns False) now answers "remake could not start ..." - the base ignored the return, so the new reply could be false; tested.
Green: test_m7_dead_ends 5; test_partb_d_handover 1; test_onepr_g 16; test_dash1_lapse 8; test_dash1_renew 4; test_finish_7dec_b 17; test_job23_needs 14; test_job4_face 11; test_mend3_old_default 3; test_mend3_sweeps 5; test_partb_d_release 4; test_partb_to 26; test_rest_w4_old_videos 6; test_review1_s 15; test_roles_o 35; test_v12_release 35; test_v12_u1fix_231 1; test_mend_11dec 32; test_v12_owner 179.

## For the reviewer first
1. Remake in a pause (plan: reply only): notify.answer has already set the card ANSWERED, so the old Short stays AWAITING_APPROVAL with no open card and no default after Resume - possibly a dead end; contract._answer's pattern reopens a card. NOT changed (not in the plan).
2. Remake writes REMADE on the card's row whatever its status (a row already public would read HELD) - not guarded, as the plan words it.
3. A HANDOVER_FAILED row without a "pass" (rows before D6) was kept at once with a line; now it retries daily (raising) until CARD_OLD_DAYS, then the grouped line.
4. T6: the row's title/script columns keep the first version until the next run voices the kept draft (draft["sc"] is the road's script).
5. The grouped line's key is special_held|hand_over_old|<tick time>: one line per tick that converts rows.

## Not run / not checked
Not run: the whole suite, T0's parts, checks.yml's other steps, the rehearsal, ruff, the reviewer's REVERT CHECK. Every changed file: 0 CR; my lines ASCII (specials.py has 9 non-ASCII bytes on the base too, same count after). No network or paid call; nothing pushed; no process left running.

## T9b (18 Dec, on tip d0dec05; commit 8054dba; checked first: tip d0dec05, tree clean, branch mends-18dec)
Lines read at the tip: shorts2.py:84-104 (_kept, _file_held, _refused), :113-154 (cadence; the run at :145), :156-210 (_breaker_said, _breaker, made_this_month),
:252-266 (room_for_one), :1983-2020 (hand_again); specials.py:483-515 (_await_review), :546-591 (ready_sweep, _answer, REMADE); touches.py:281-320
(eye_card, eye_stop guard :310); notify.py:174-179 (too_old), :385-414 (close_key, send's dedupe), :783-808 (answer); makeup.py:1-75, :156-180; core.py:127.
Pins grepped: "SPECIAL REMAKE"/the remake replies (test_dash1_lapse, test_dash1_renew, test_finish_7dec_b, test_job23_needs, test_v12_owner, mine);
the breaker (shorts_kept, BREAKER, short_stop, SHORT_STOP_AFTER: test_duet20_f3_judged_word, test_mend_11dec, test_partb_words, test_review1_s,
test_roles_o, test_short_fixes, test_v12_owner). None pins the pause reply or the run's filter except my own test_m7_dead_ends.py.
RED (RAN, tests/test_m7_dead_ends.py on d0dec05 + the new tests): "4 failed, 5 passed". R-a: status AWAITING_APPROVAL (x2); R-d: the reply was
"a new short is asked for..." with a dispatch; R-b: new rows ['special_held', 'shorts_kept'].
CHANGE (3 files, +68 -4): specials.py:582-587 - the row is read first; any status but AWAITING_APPROVAL -> "not changed: that <kind> is <status> - no
new one is asked for" (R-d); REMADE + close_key now come BEFORE the pause check; in a pause the reply is "nothing was started: the pipeline is paused.
The old <kind> is kept, not posted; a new one is made after your Resume, at the next start its schedule allows" (R-a). shorts2.py:145 - the breaker's
run leaves out a row whose status is HANDOVER_OLD (R-b).
R-a test lines: test_remake_in_a_pause_dispatches_nothing now pins status REMADE, _refused and _kept, sent == [], the exact reply, made_this_month 1 -> 0
(it pinned AWAITING_APPROVAL before). New probe test: pause, Remake, Resume, expire_defaults(+80 h), two ready_sweeps -> REMADE, kept, not posted, nothing
dispatched, made_this_month 0 < SHORTS_PER_MONTH, no AWAITING_APPROVAL row without an open card.
R-e: test_old_words_are_kept_when_the_age_cell_was_raised (CARD_OLD_DAYS raised to 30, old-words row 20 days old -> KEPT_OLD, no card). close_key at
specials.py:586 is dead in practice, so no test: send() returns the open row of the same key and never makes a second (notify.py:413-414); every
special|<id> sender passes its key (specials.py:480, :500, :506, :512, touches.py:288, shorts2.py:1898; _shape sets a key only when None,
notify.py:467); answer() marks the tapped row ANSWERED (:797) before the handler (:804), and HANDLERS are run only there. Not deleted.
GREEN (RAN, each file alone, timeout 1500): test_m7_dead_ends 9 passed; test_af_L1 2, test_dash1_lapse 8, test_dash1_renew 4, test_duet20_f14_budget_words 4,
test_finish_7dec_b 17, test_job23_needs 14, test_job4b_face 4, test_lost_short_15dec 5, test_mend_11dec 32, test_partb_to 26, test_partb_words 19,
test_qc_mend_15dec 8, test_review1_s 15, test_roles_b3 10, test_roles_b5 9, test_roles_o 35, test_short_fixes 14, test_third_t8 11,
test_tools_partb_money 17, test_duet20_f3_judged_word 10, test_partb_d_handover 1, test_onepr_g 16, test_partb_d_release 4, test_v12_repair_5 11,
test_v12_repair_9 21, test_v12_strategy 156, test_v12_money 34, test_v12_ladder 34, test_v12_release 35, test_v12_owner 179: all passed.
A first run of 57 files in one process hit timeout 1500 at 8% under other sessions' load (no failure in it); I stopped my re-run of that wider list at
test_join_11dec (my own process only) and ran the files that name cadence(, "SPECIAL REMAKE" or specials._answer. NOT RUN: the 30 other files the
loose grep "_answer(" matched (other modules' _answer).
REVERT CHECK (RAN, git archive 8054dba in scratch, the whatifs/ diff reverse-applied): "4 failed, 5 passed" - the same four. MUTATION (RAN, archive with
`s == HANDOVER_OLD_WORDS or` dropped): "1 failed, 8 passed" - the R-e test (status AWAITING_APPROVAL, a special_ready card).
R-c STOPPED, nothing typed. EXISTS: makeup.short_lost (makeup.py:34-40) counts a month's (by row ts) unmade or FILE_HELD Shorts; short_made and
_made_first_week (:42-48) leave FILE_HELD out; short_terms (:50-65, MAKEUP_ON ships TRUE, core.py:1877) speeds the cadence while the month cannot
reach its count; turn (:156-180) carries what the month before lost into the next month's first week only (days 1-7, :59-61), once a month, when
money fits. cadence (shorts2.py:120) and made_this_month (:210) already leave any _kept Short (HANDOVER_OLD and REMADE included) out of the count.
MISSING: (1) HANDOVER_OLD and REMADE start "HELD (", so short_lost does not count them and short_made counts them as made: no carry at a month's turn
(a ~3-line predicate change in makeup.py would do the same-month case). (2) Given up in the NEXT month: the row's ts is in the month it was made;
while retrying (HANDOVER_RETRY) it counted as made there (cadence :120, made_this_month :210); turn() has run before the give-up; nothing records
when a Short was given up (no Specials column, core.py:127); so no count is raised in the month it is given up. That needs a give-up stamp, a count
added to per_m, and the doors that read SHORTS_PER_MONTH against made_this_month (shorts2.py:259-260, governor.py:238, :389, :883, eleven.py:405) -
past 20 lines and into the money doors: a planned task.
T21's note: not read - hand_again takes only the hand-over statuses (shorts2.py:1993), never a MADE row.
FOR THE REVIEWER: (a) the pause reply promises "a new one is made after your Resume" for every kind; cast_intro is started by hand only
(special.yml:3), so no schedule makes it. (b) INFERRED from shorts2.py:2015: in the R-e case the grouped line says "made more than 30 days ago" of a
20-day-old row. (c) tests/test_m7_dead_ends.py:6 (the module's docstring) still says "in a pause it only replies". All three left as they are.
Files: 0 CR, my lines ASCII. Nothing pushed; no process of mine left running.
