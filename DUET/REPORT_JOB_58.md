# REPORT JOB 58: free motion joined into batch 2 (22 Dec 2026; Opus; branch duet/job58-freemotion)
From desk/batch2-now-22dec be5691f4, joined desk/freemotion-22dec a780d1b2. No pull request, no workflow started, no merge, no paid run, no key.
Safer ways taken: the request said ask nobody, but installing packages needs his yes; he said yes in the thread (opencv-python-headless, soundfile, time-machine, here only).

## 1. The clashes and what I kept
- core.py: free motion's five cells (core.py:1516-1520), after batch 2's. costguard.py:391 batch 2 (the beat sheet's first-picture looks line).
- governor.py:861 batch 2 (the share also reads GOOGLE_CREDIT_PROVEN_AT, _PAUSED); free motion's `- FM.freed_inr()` (governor.py:432) came in by itself.
- push.py:87-123 and :131 batch 2 (jan_decision(feature), jan_raise; the raise is January's count).
- shortab.py: batch 2's `shows` (:332) and scenes_report (:1229): only a LATER picture of a scene already shown is excused.
- shorts2.py: batch 2's long videos left (:346), stills hold and the opening's count (:1920-1932). Free motion's call kept: `_free_clips` (:1858) at :1937,
  after every picture is judged; its words now come from batch 2's `_clip_shot`, as the bought clip's do; the buy line (:1954) passes `free=`.
- tests/test_job_imports.py: batch 2's repair line + free motion's proof scenario. test_p1_share.py, test_s1z_fit.py: batch 2 (its pinned money).
- ENFORCEMENT_MATRIX.md: both sides' rows; the free motion row now says TRUE ships. SYSTEM.md: made by tools/gen_docs.py, never by hand.

## 2-3. The switch and the money (tests/test_job58_freemotion.py, 17 tests; 1 red before the change: the shipped default)
- FREE_MOTION_ON ships TRUE (core.py:1516). Nothing runs without a pass: freemotion.py:20 `on()`. TRUE + no pass = today's maker for every shot,
  no key read, no machine, no row (`_ask`, `_run`, `_child`, `_env`, `_py`, Popen made to raise: none reached).
- With a pass: free clips first. busy / credit used up / a bad clip: that shot is bought from HeyGen (clip_heygen_768_5s) through sellers.buy,
  whose month door (sellers.py:24) comes first; a shut door buys nothing; every shot has its clip (the film is never lost).
- Month plan without a proof = batch 2's, pinned from be5691f4 (15 Jan, 10 Shorts made): cap 9,260, room 4,026, 23 Shorts, 3 clips a Short,
  Rs 342.40 a Short, need 15,720, also with rows on tab Free_Motion and with a failed proof.
- With a pass: free clips booked at Rs 0 (looks.py:302); own_spend and remaining unchanged; USD only on tab Free_Motion.
- The stops: on() freemotion.py:20; stop_usd max 30 :21; no start below the run's need :136; row at its most before a machine :100;
  one start a Short :146; time :52; machine's own end cloud_motion.py:85; Modal time-out :118; our clock :156; second start :168.
- Broken on purpose, each red: proof ignored (3), freed money without proof (1), client output kept (6), free clip in rupees (1), stop cap gone (1).

4. NOTHING PRIVATE IN A PUBLIC LOG: the client's output goes to /dev/null (freemotion.py `_child`). Test with six roads (fine, a client that never starts, refused, credit gone,
crash, hang killed): its workspace name, "View run at", modal.com/ and the keys are in no printed line, Sheet row or file, also when it fails.

## 5. Tests (whole suite: 554 files, 4 at a time, then resumable rounds after the 2-hour cap; no file left out)
7,551 passed, 4 failed, 1 skipped. The 4 fail alone on be5691f4 too (named, not mended): test_job3_short_formats format b;
test_onepr_g s1 name mark; test_v12_b0b and test_v91_core v9 comparison (numpy 2.5.3 here, outside the production pin).
My test file first broke test_v12_floor's serial-runner guard (monkeypatch.context): mended (3ec9eefd). Plan Guard GREEN; gen_docs clean.
Rehearsal (WI_FAKE=1 WI_SMALL=1) GREEN. Versions before = after: filmjudge 6c6385c10ac3, stillsproof 08c469298573, topicgate fd6dc0647683.
6. Fetch at the end: desk/batch2-22dec is still bcede627, already inside this branch: nothing to join.
NOT CHECKED: nothing ran on Modal (the client is a stand-in); non-ASCII already in core.py, governor.py, PLATFORM_FACTS.md, test_safety.py left as is.
## His steps for the proof, in order
1. modal.com > Settings > API Tokens > New Token (two values, shown once). 2. GitHub repo > Settings > Secrets and variables > Actions:
MODAL_TOKEN_ID and MODAL_TOKEN_SECRET. 3. modal.com > Usage & Billing: spend limit 0. 4. After the merge: Actions > "Free motion proof" > Run.
5. FREE_MOTION_PROOF says pass: free clips start by themselves (TRUE already). To stop: FREE_MOTION_ON FALSE.
