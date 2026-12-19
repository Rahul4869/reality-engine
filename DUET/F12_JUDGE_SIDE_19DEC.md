F12, THE JUDGE'S SIDE (19 Dec 2026; read only, no code typed; for stage 1b to type)
Asked by help desk 3 after his item 903: films are made in full, the judge fails them, and they are thrown away.
Refs read: S = origin/desk/stage1-finish-19dec (35f4905), the production chain and the live judge film_verdict. W = main after #26 (5e6c1bd), the calibrated judge's rules (publish_choice, publish_rows).
Marks: CHECKED = I read the line myself. SEEN = read by a fresh read-only helper, not re-read by me. INFERRED = reasoned, not read.

IN ONE LINE: the calibrated judge runs only after the whole film is built and every clip is paid for. When it fails a film, its reasons are saved and never read again. No remake is made from them, nothing is judged a second time, and no pass rate reaches the dashboard.

(a) WHAT COULD BE JUDGED BEFORE THE CLIP MONEY
- The first money spent: a still at S shorts2.py:1347 (CHECKED), then a clip at S shorts2.py:1365, LK.clip for form D (CHECKED; MD.animate at :1366 SEEN). Both run inside make(), called at :1858 (SEEN).
- The live judge runs only from publicdoor.sweep, on a later tick, on films already made: S publicdoor.py:371-377 (CHECKED). That is after all the clip money.
- Check by check (where it runs today, all on S):
  - Pacing gates (median_shot_s, longest_shot_s, first_change_s, last_shot_s, third_rate_per_10s): already checked BEFORE clips, on the plan (shortab.pace_report reads formats.py:350-356, called from shortseat.py:235 inside the short gate at shorts2.py:1814; SEEN). The plan's cuts may differ from ffmpeg's cuts on the film (INFERRED).
  - length_s, words_per_s: checked BEFORE clips on the writer's word band (formats.py:513-523) and the shape check (shortseat.py:251; SEEN). On the film the judge counts words over the file's length (filmjudge.py:102-105; SEEN), so the two can differ (INFERRED).
  - frame0_light: checked BEFORE clips on the frame-1 still, against SHORT_FIRST_LUMA_MIN 70 (core.py:1499, CHECKED) plus a margin of 3 (shortseat.py:47, SEEN), at shorts2.py:1353-1356 (CHECKED). The judge's gate is 75 (filmjudge.py:21, CHECKED). GAP: a frame 1 between 73 and 75 passes before the clips, then fails a free gate after them.
  - opening (hook): checked BEFORE clips (the short gate's short_open via :1814; SHH.before_spend at :1802; the topic gate at shorthook.py:114-122, advisory until proven, topicgate.py:286-292; the stranger hears the voice alone at :1678-1690; SEEN).
  - look_ok, explaining: the picture eye looks at each still before its clip (:1252, :1357-1359; SEEN). The money door can switch it off, and then "the finished film's gate judges them" (:1274; SEEN).
  - captions_ok: NOT checked before clips. Captions are drawn only at assembly (:1376-1378); before that only the caption margin is checked (shortseat.py:232-233; SEEN).
  - same_figure, design_changes: NO check across the stills before clips. No use was found outside filmjudge (SEEN by search).
  - ends_clean / fade: read only on the finished file. The film is built with no fade-out (:1397; SEEN). An assembly from stills, at no clip money, could be read the same way (INFERRED).
  - score and the pairwise choice beside top Shorts: film only. A look at a rough cut of stills, voice and captions would have to be calibrated first (INFERRED).
  - Premise, seed and topic judges: run first, while the bench is built (premise.py:100, seedbook.py:13; topic gate at the pick, shorts2.py:451; SEEN).

(b) WHEN A FILM FAILS
- film_verdict writes its reasons into its evidence (why and said: S filmjudge.py:639-642; SEEN). The sweep saves them to Feature_Ledger (publicdoor.py:376-377; CHECKED).
- THE REASONS ARE DROPPED: publicdoor.verdict returns only (status, digest) (S publicdoor.py:37-42; CHECKED). release._door then holds the film as "FILE_HELD (film_verdict)" and sends it nowhere (S release.py:645-648; CHECKED). No writer or shot maker reads the reasons (SEEN by search).
- NOT JUDGED AGAIN: waiting() picks up only films whose verdict is "void" (S publicdoor.py:338; CHECKED).
- NO REMAKE: the lost place is counted (makeup.py:39-45; CHECKED: short_lost counts FILE_HELD Shorts) and filled by a NEW Short with a new topic (shorts2.py:1766-1771; SEEN). The new Short passes the normal money doors (:1779-1784, :1840-1847; SEEN), but nothing of the failed film's reasons reaches it.
- Earlier checks in the same job DO feed instructions back, each behind its money door:
  - the short-gate mend sends the gate's words to the writer (:1653-1658; door :1646-1651);
  - the picture mend adds fixed phrases, not the eye's own "why" (:1313; door :1263-1275);
  - the file mend covers only short_stranger and short_scenes (FILE_MEND_CHECKS, :1943, CHECKED); fixed phrases per scene (:1973), door :1991-1994, judged again at :1894 (SEEN).

(c) PASS RATES
- None is written or shown. dash.py's judge line reads only the judge's calibration row (S dash.py:232-258, read at :244; CHECKED). No pass_rate / first-try count was found in the package (SEEN by search).
- The raw rows exist: Feature_Ledger verdict rows (publicdoor.py:32-34, :49) and topic-gate rows (topicgate.py:314); the Specials statuses HELD(...) (shorts2.py:1833), FILE_HELD(...) (:2055) and FILE_HELD (film_verdict) (release.py:648); the short gate's counts on the Takeaways tab (wraps.py:48-52, runner.py:389-411). SEEN. dash.py reads none of them.

GAPS, WITH WHERE EACH FIX GOES (all S unless said):
1. The judge's reasons are dropped (publicdoor.py:37-42, release.py:645-648). Pass the failing fields and the "why" to a remake path beside the file mend (shorts2.py:1978), behind its money door.
2. The judge runs on a later tick, after hand-over (publicdoor.py:357-378). Run it inside run(), between shorts2.py:1890 and :1920, while the paid clips are still on disk, so a remake can reuse them.
3. Frame-1 floor 70 + 3 is below the judge's 75. Read FJ.GATES["frame0_light"] at shorts2.py:1353-1356.
4. Captions are never checked before clips. Draw them over the stills and look before shorts2.py:1363.
5. No same-figure or style check across the stills. One vision look over all stills before the first clip (shorts2.py:1357-1366).
6. film_verdict fails a film when any one look says no (filmjudge.py:631; SEEN). W's rules (publish_choice W filmjudge.py:374, publish_rows :448; a third look on a disagreement) are not in it (REPORT_JOB_35's mend 2). version() hashes only the named constants (GATES, BAR, the questions, LOOK_ROLE and its model, the caps, PUBLISH_ROWS, PUBLISH_TOPS, PUBLISH_PASS and the rest), the set file and SHA256SUMS. It does NOT hash the source (W filmjudge.py:92-102; CHECKED). So the mends keep today's calibration (run 50481554834) valid ONLY if none of those constants changes. A changed constant changes version(), and judge_ready stays false (publicdoor.py:257-258; SEEN) until another paid calibration.
7. The file mend covers only 2 checks (shorts2.py:1943). A fail on any other file check is held with no repair.
8. No pass rate. Write it where verdicts land (publicdoor.py:376-378, shorts2.py:1831-1836) and add a line beside dash.py:232-258: first try, after a mend, held, each step.
9. No check of score or the pairwise choice on a cheap rough cut (between shorts2.py:1856 and :1858). It needs its own calibration first (INFERRED).
