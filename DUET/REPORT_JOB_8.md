CREDIT: USD 129 of 500 used

# JOB 8 - THE FINAL HEAD ec6203f: every Checks step, then a stranger's review of origin/main...ec6203f (faults only)

Branch duet/final-check, cut at ec6203f. Nothing in the product is mended. The six review tests below are added
(tests/test_duet_final_*.py); each fails while its fault stands.

## 1. FINDINGS (most serious first; file:line on ec6203f)

| # | kind | sure | finding | proof |
|---|------|------|---------|-------|
| F2 | (e)(a) | sure | The kept-Shorts message to the owner has no clock (notify.py:58 WAITS; shorts2.py:90-104 `_breaker`). A late "Post it" goes specials.py:553-570 -> release.py:711-723 `approved(kept_ok=True)` and posts a Short that was held, days later, with no fresh look. It also waits on him for ever. | test_duet_final_release.py::test_f2: ('OPEN', ['SH209912100713'], 'posted ...') |
| F1 | (a)(c) | likely | An older row with checks="pass" whose short_look read N/A (the look could not look) is posted by `ready_sweep` (specials.py:490-505, :522-541 -> release.py:718). | test_f1: (['SH209912100900'], 1) |
| F1b | (a) | sure | `release.settle` and `_release` (release.py:725-753, :529-559) send a queued Short without asking the release rule; a queued row with no pass goes out. | test_f1b: ['SH209912100901'] |
| B1 | (b) | sure | A retry of a long video that died after the final gate pays the stranger's look again on every `_finish` (episode.py:1107); the same retry pays image_premium twice and vision once more. | test_duet_final_paid_again.py: paid 2 times |
| B2 | (b) | likely | A winner's follow-up order whose Short is made and KEPT (FILE_HELD) stays open, so it is re-ordered every 6 hours (shorts2.py ~1120-1122, ladder.py:421, :440): 16 paid Shorts in 96 hours, about Rs 1,700. | test_duet_final_reorder.py: "made 16 times in 96 h" |
| F3 | (a)(c) | sure | Near-copy pictures read PASS and the Short counts as fully checked while LOOK_HOLD_ON is FALSE (contract.py:221-233; shorts2.py:1171-1181). | test_f3 |
| B3 | (b) | sure | The stranger's lines in costguard (~273-276) have no `item` and no `calls`, and ask_video is not watched by tests/paid_calls.py, so its money is outside the one cost model's proof. | read |
| B4 | (b) | likely | The ear rewrite and the opening-line retries are paid outside the cost model (shorts2.py:971, ~900-912), and `stranger.miss_inr` prices the Pro voice at the flash rate. | read |
| F4 | (c) | possible | p_critique says N/A when the critic is missing (contract.py ~454, ~1745): a check that could not look does not hold. | read, not run |
| F5 | (c) | possible | CONTRACT_OFF drops a check's row instead of recording it (contract.py:1396). | read, not run |
| F6 | (e) | possible | A failed hand-over leaves the Short stuck with no retry and no message (shorts2.py:1205). | read, not run |
| F7 | (e) | possible | A long video can stay private with no message to the owner (episode.py ~1269). | read, not run |
| B5 | (b) | possible | shortab.py:199 slows a clip to cover a shot (the rule is to buy the seconds). | read |
| B6 | (b) | possible | The ear is paid again when a new process resumes (episode.py ~917). | read |
| T1 | (d) | likely | Two tests read the real clock: test_job2b_tick.py `release` and `idle tick` fail whenever a video slot is inside the production window (manage.py:546-552 adds "slot" to the answer and the idle tick does the slot's gate work: 18 reads against 12). Both were green in job 9 pass 2 and red here at 11 Dec ~19:00-22:30 UTC, before the 12 Dec 16:15 slot. A test fault, not a product fault. | run alone twice, both fonts |

(d) tests moved to agree with the code (each read in the diff; none skipped, none marked expected-fail):
- D1 test_v12_short: fixes 0 -> 1, gate 6 -> 8.
- D2 test_v12_money: the scenes formats are left out of "slows nothing"; bands moved.
- D3 opening-line retries 1 -> 3.
- D4 test_v12_motion: targets 189 -> 182; made_this_month 2 -> 1.
- D5 test_v12_look: status words changed.
- D6 test_v12_owner: 69 -> 72, while its comment says 71 -> 72.
- D7 u1fix_231/237, repairb_2, dash_panel: asserts moved to the log.
- D8 SHOW_CHECKS 73 -> 82, FEATURES 94 -> 103; test_v12_exec keeps 28 while the cut-downs count is 29 (now red).
- D9 setup changes only. No skip or xfail added anywhere in the diff.

## 2. THE CHECKS (every checks.yml step on exactly ec6203f, worktree final8, 4 cores, Python 3.11.18)

| step | command | rc | time | last lines |
|------|---------|----|------|------------|
| node test | node --test mission_control/test_worker.mjs | 0 | <1 s | # cancelled 0 / # skipped 0 / # todo 0 / rc=0 |
| plan guard | python tools/plan_guard.py | 0 | - | PLAN GUARD: GREEN |
| shard 1/6 | RE_SHARD=1/6 WI_NO_SKIPS=1 python -m pytest tests -q | 1 | 10282 s | 7 failed, 828 passed, 1 skipped, 4122 deselected |
| shard 2/6 | RE_SHARD=2/6 ... | 1 | 8673 s | 6 failed, 828 passed, 4124 deselected |
| shard 3/6 | RE_SHARD=3/6 ... | 1 | 10552 s | 7 failed, 824 passed, 4127 deselected |
| shard 4/6 | RE_SHARD=4/6 ... | 1 | 8933 s | 6 failed, 800 passed, 4152 deselected |
| shard 5/6 | RE_SHARD=5/6 ... | 1 | 6179 s | 9 failed, 802 passed, 4147 deselected |
| shard 6/6 | RE_SHARD=6/6 ... | 1 | 5059 s | 6 failed, 834 passed, 4118 deselected |
| rehearsal | WI_FAKE=1 WI_SMALL=1 WI_WORK=rh python -m whatifs.cli rehearsal | 0 | 1506 s | ORG REHEARSAL: 14 / 14 links GREEN / REHEARSAL: GREEN |
| L1 trial | python tools/l1_trial.py | 0 | 8 s | winner own (candidate not available: libEGL.so.1) |

41 reds, sorted by running each again alone (job 9 pass 3 on the same commit, and the two clock tests here):

- 13 FONT (green alone with DejaVu; red with the machine's default font, where short_type reads 3.9% against 4% and the
  Short is FILE_HELD; Checks does not fetch fonts/Anton-Regular.ttf): patch2_shipped s1, s2, s3, s4, s5; floor_his_word;
  opening_e2e (2); desk9_11; ladder end to end; motion whole long video; job3_short_formats format A; inside offline Short.
  The default-font rehearsal of job 9 pass 3 on this commit went RED on short_type too (it draws a format at random).
- 2 CLOCK (T1 above): job2b_tick [release], job2b_tick idle tick.
- 26 RED ON THIS HEAD, alone and with DejaVu:
  - test_v12_hdgate, 17 cases: TypeError 'NoneType' not subscriptable, StopIteration, KeyError 'sent', `_shown('')` None.
  - test_v12_look test_18: 78 against 76 + 1.
  - test_v89 (2): the long video's estimate is 338.87 against 330.22 (+8.65); camera moves now add cost.
  - test_v12_exec: 29 against 28 (D8).
  - test_v12_v5_5: the older video call now carries 4 more fields ('role' first).
  - test_v12_afb_bowner f2: a tick in the gap touches the final gate's message.
  - test_v12_mru1e [25] and [force]: at double the voice price a second may cost USD 0.0193, and no ranked clip model
    costs that (HeyGen Video 1 at USD 0.02): "the month's plan does not fit" (same fact as job 11 T-1).
  - test_v12_v5_m275: the variety row now carries 'short' beside 'ctx'.

Note: pass.sh ran the rehearsal with WI_WORK=rh inside the worktree (ignored by .gitignore). After it, the plan guard
flags rh/.../canary_card*.png. The guard step itself ran before the rehearsal and was GREEN, and is GREEN again with rh
moved out.

## 3. FOR THE DESK (most important first)

1. F2, F1b and F1: Shorts can reach the platforms without a fresh pass of the release rule. Is the kept-Shorts message
   to carry a clock, and are settle / `_release` / ready_sweep to ask the release rule again?
2. B1 and B2: paying twice. Is a retry after the final gate to read the stranger's look on record, and is a follow-up
   order to close when its Short is kept?
3. The 26 reds on this head: hdgate (17) looks like one change in the platform stand-in or read-back; the rest are
   test-versus-code drift (exec, v5_5, m275, look 18, v89) or the month's money (mru1e). Which side is right is your call.
4. T1: the two job2b_tick tests read the real clock; they need a fixed now.
5. The font: Checks should fetch fonts/Anton-Regular.ttf, or the 13 font reds stay machine-dependent.

## 4. COMMANDS

- /home/claude/scripts/pass.sh /home/claude/final8 /home/claude/logs/final8 (logs end "rc= seconds=", ALLDONE at the end).
- python -m pytest tests/test_duet_final_release.py tests/test_duet_final_reorder.py tests/test_duet_final_paid_again.py -q
  -> 6 failed in 223.40s (each is a finding above).
- python tools/plan_guard.py -> PLAN GUARD: GREEN (with the three new tests).
