REPORT FELTP (branch desk/feltp-23dec, cut from desk/felt2-23dec 6a4c83ba). Rs 0, no AI call. MEASURED on the 94 clips and 278 pictures of TAKES_23DEC, one eye's labels, not the owner's.

1. THE EXAM FAILED. Even shots, once, bars committed first (0cf59f8c), rules frozen first (8a95f388).
| | bar | even shots | odd (tuned on) |
|---|---|---|---|
| shots | 20 | 13 = VOID by size | 14 |
| kept takes thrown out | 1 in 20 | 2 of 16 FAILS | 0 of 16 |
| still, wrong way, wrong man, broken caught | 70% | 2 of 5 FAILS | 1 of 1 |
Even, by fault: wrong way 2 of 2; broken body 0 of 2; still 0 of 1; wrong man: none there; wrong gear 0 of 5; wrong thing 0 of 3; posed 0 of 2; other 0 of 2; colour 0 of 1. Odd: wrong man 1 of 1, wrong gear 0 of 9, wrong thing 2 of 9.
Pictures (one frame, no bar): kept thrown out 0 of 52; wrong man 2 of 2 (tuned on), broken body 0 of 4.
2. IT DOES NOT MAKE A FILM CLEAN. Of 46 faulty clips 41 pass. A take that passes is clean in 63% (mean over the shots), before the code 61%. Of 8 clips about 3 would carry a fault; the ruling's proof asks 7 of 8 clean. The faults that pass: wing canopy, bar over his head, smoke, poses: only an eye or a look sees them.
3. IT CANNOT PICK THE BEST. 25 shots with a choice: chance 40%; the best measure (least contrast, least sharp) 13 of 25 where chance gives 10; pure luck gives as good a best in 87 of 100 shuffles. Pictures: chance 22%, best 9 of 25, luck 40 of 100. Same-man is highest on the kept picture in 3 of 4 sets: too few. "First by name" 5 of 25 (early names are early rounds).
4. THE SECOND: it touches used_from..to in 32 of 32 kept clips (chance 93%); at least half of it lies inside in 24 of 32 (chance 67%). The plain middle of the clip: 25 of 32. So "most change" finds nothing the middle does not.
5. 30 s FROM 8 CLIPS DOES NOT ADD UP. Frame 12 to 20 before the end leaves 65 of 97 frames: 2.7 s at 24 a second, 2.2 s played at 30. Eight = 17 to 22 s. The eye used 2.0 s a kept clip on average, 1.75 the median. 30 s needs 12 to 14 clips, or 169-frame ones.

WHY IT FAILED (seen after the exam; nothing changed since)
- c7_overup_3: he comes at the lens, then falls away; the second of most change is the falling half. Mend, not made: look for the second only where he goes the right way. It could also let a wrong take in: needs new takes.
- c8_snapB_1: my typed view for that shot was wrong (a hand before trees, not a look up). A wrong "view" or "way" in kinds.json throws out good takes: part K must type them with care, "" where unsure.
- still: rain and cloth move, he does not. Broken: a body that smears is motion to code.
I had read all label words, even shots too, before I typed the rules; no even clip or number.

WHAT IT DOES WELL: files that are no take. Made-up faults on the 32 kept clips: frozen from the second on 32 of 32; another scene joined in 30 of 32; played backwards 5 of 8; judged against the labelled wrong man 5 of 9.

FOR PARTS K AND M
- code() reads of kind: "view" (felt.VIEWS), "way" (felt.WAY words, the way IN THE FILE: a clip played backwards is ordered the other way), "cut_s" (seconds the cut needs; without it 1 to 2 s). "in", "out", and up or down of a tiny man are not read. A jump is cut around; a fault only if inside the cut.
- m["not_checked"] names what nobody looked at (face too small, too near, hidden, no files). Never read ok as "same man": his face was readable in 9 of the 25 kept clips judged against him.
- It takes a picture too (one frame: flat, wrong man).
- The clip machine needs opencv-python-headless and whatifs/data/faces in its image: cloud_motion.py has neither. Without the files it says not checked.
- The look: a hook, look(paths that pass, kind, ref) -> place or None; LOOK_PROVEN is False, never asked.

FACES: YuNet MIT, 233 KB; SFace Apache 2.0, 10.7 MB (8-bit, 99.4% on its makers' test; full size 38.7 MB): both allow our use, shipped with their licences. The SFace paper trained on CASIA-WebFace, VGGFace2 and MS-Celeb-1M (withdrawn by its owner); which one this file used is NOT CHECKED: a small risk behind a clean licence.
From where: frozen, flat, short = clipeye.code_fault, cloud_motion.fault; still = filmjudge.still_time (it is on desk/onlywords-23dec, not in this base); 'dark' stays in cloud_motion (it needs the first picture).

MY ADVICE: use it as a sieve for dead files only; let "wrong way" write and not hold until new takes prove it; put the effort into the look's exam: these labels are ready for it.
TESTS: 29 of my own pass (seen red against the bars alone); test_docs_current and test_v12_b0b pass. test_job_imports has 1 red (short_due), the same on the untouched base. The whole suite was not run.
Repeat: python -m whatifs.takepick <folder of takes> even
