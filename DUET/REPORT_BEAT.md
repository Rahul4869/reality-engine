REPORT - THE BEAT SHEET IN CODE (BEAT_BUILDER_BRIEF, part 2; 22 Dec 2026). Branch desk/beat-22dec from origin/main 844a592 (desk/motion-22dec has no motion_clips in governor.py: CHECKED), part 1 cherry-picked. Cost of the build Rs 0.

WHAT WORKS NOW THAT DID NOT. Table and checks: whatifs/beat.py. Switch: cell SHORT_BEAT_ON, default TRUE; form D only (the voice's start: every form)
- Rows 3, 4, 5, plan: shortab.plan -> paced -> beat.paced (shortab.py:356): views cut nearest 1.6 s, a first scene over 2 s cut by itself. 700 random plans (MEASURED): all four plan rows met 596 -> 688; held by the short gate 1 -> 0, none newly held.
- Row 9: beat.loop_start (shortab.py:275): last shot at least 1.2 s. Row 7: shortab.ass:843: first caption on frame one.
- Rows 2, 8, voice: shorts2.voice -> beat.head (:949) cuts the silent head, first word at 0.25 s; beat.retake (:946) speaks once more with its own gaps over 3.15 words a second. Rs 0.
- Rows 1, 6, first picture: shorts2.make -> beat.first_picture (:1576), before its clip: the ruling's own question; a "no" is made again inside the 2 tries that exist, under grey 86 once in clear light; it stands only if the picture eye passes it and it is better. Never a hold.
- Part 1's hole closed: picture 1 made again by the picture eye is held to the light floor too (:1573, lifted by code, Rs 0).
- The file: shorts2.run -> beat.record (:2174): one row a Short on Feature_Ledger (stage beat, status RECORD); his card: "Beat sheet: N of 9, M aims missed, K not measured - not proven on their file" (:2565, :2586).
- First sentence: cells SHORT_HOOK_BY_S 3 -> 3.6, SHORT_HOOK_WORDS_AIM 8 -> 10; live rows once, only where the old default stands (manage.beat_upgrade, manage.py:980 and :2386). TELL HIM: a tool change.

PROOF 1: R8's plan, row by row (beat.plan_rows; CHECKED)
2 pass: voice 0.25 s, sentence ends 3.5 | 3 pass: first change 1.6 s, 1 by 3 s | 4 pass: 6 shots, 6 different, 6 clips by 9 s | 5 pass: median 1.61, longest 1.8, 6 / 6 / 6 per 10 s | 8 pass: 2.96 words a second | 9 pass: last shot 1.5 s. (1, 6, 7 need a picture or a file.)
A WHOLE form-D Short offline (stand-in pictures, clips and voice), its file measured: 8 of 9, 3 aims missed, 0 not measured. Miss: 3.11 words a second. Aims: 3 different pictures by 9 s (5 wanted), 5 of 7 early shots are stills.
PROOF 2: how many of the six watched films pass each row. The banked notes are on another machine: these are BEAT_RULING.md's counts, NOT recounted; NOT PROVEN ON THEIR FILE
| 1 first picture | 2 first words | 3 first change | 4 by 9 s | 5 pace | 6 light | 7 caption | 8 words/s | 9 ending |
|---|---|---|---|---|---|---|---|---|
| not counted | 2 (voice 6; sentence by 3.6: 3, by 3.0: 0) | by 2.0: 4; 1-2 in 3 s: 5 | 5 shots: 4 | 2 (median 6; longest 5.0: 5; thirds 4.5: 4) | 6 INFERRED | 4 | 4 (2.7-3.15: 6) | last shot 6; loop 2 |

NO NEW HOLD: a whole Short that misses all nine rows is made, passes the same gates and reaches his card; no gate, door or judge reads the sheet (two tests).
version(), before = after: filmjudge 6c6385c10ac3, stillsproof 6531934f93dd, topicgate fd6dc0647683 (CHECKED). A test proves the sheet's cells cannot move them. The newest main (2e11ff7e, job 55) has stillsproof 08c469298573: that job's change, not this one's.

TESTS (CHECKED): tests/test_beat_22dec.py 57 green, each group seen red first for its own reason (the version() guard was green from the start; the no-hold test was red only for the missing row and card line). Older tests moved by design, red then green: test_m2_hook_limit 2, test_update2_e2 1, test_short_fixes 2, test_v12_short 2 (3 -> 3.6 s, 8 -> 10 words), test_s1z_fit 2 (the month needs Rs 20 to 40 more; December and February still fit).
Near files, two runs: 737 green of 741, then 1,784 of 1,785. Of the 5 reds, 2 are test_s1z_fit above. test_onepr_g (the name mark) and test_job3_short_formats (format B's file) are red on plain main on this machine too. test_v12_strategy (a whole long video) was red once in the parallel run on a date in palace_health and is green alone, here and on main: order-dependent, cause NOT CHECKED.
Rehearsal GREEN; sweep --mode short 6 of 6 ok; plan guard GREEN. The whole suite was NOT run here: it runs on GitHub at the pull request.

COST: at most 4 looks at picture 1, about Rs 1.8 a Short (ESTIMATED; line short_first_look, inside the money door), usually one. A "no" really buys up to 2 more pictures (about Rs 6 each): inside the tries the money door counted already, but more often used than before.
NOT DONE: under 3 different pictures by 9 s needs a paid picture: on record only (the motion builder's). A too-slow voice has no free mend. A first sentence past 3.6 s is still HELD by short_open after its 3 rewrites, as before (R1), though the ruling's table calls it an aim. The writer's words are the words builder's.
NOT CHECKED: the first-picture question on real pictures (R4's proof: 10 pictures, a few paid looks); any real clip or voice; a measure of the six films with our tools.
WRONG IN THE PAPERS: "start at 1.75 and keep the plan nearest 1.6" alone put 58 of 2570 plans outside the film judge's band, so longer steps are tried and the judge's band comes first. Row 6's "under 83" is 86 with part 1's margin.
FILES OTHERS TOUCH: shorts2.py, shortab.py, shortseat.py, costguard.py, core.py, manage.py (all but shortab.py PROTECTED), fakes.py, ENFORCEMENT_MATRIX.md, SYSTEM.md. Conflicts today (CHECKED, nothing merged): with main 2e11ff7e only SYSTEM.md (run tools/gen_docs.py).
With desk/motion-22dec 94e87c1a (it got motion_clips AFTER this branch was cut): SYSTEM.md, costguard.py (keep its two film_judge lines AND the short_first_look line), test_s1z_fit.py (count the month again). Tried together in a throwaway folder: these tests are green and a whole Short is 8 of 9 with all 5 early shots clips.
