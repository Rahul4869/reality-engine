# FELT_MACHINE (23 Dec 2026, Fable): how the pipeline makes a felt film alone
Read: RECIPE, NOTE, the frame sheet (SEEN); felt.py, shorts2.make (felt2-23dec); cloud_motion.py (job58); clipeye.py (mends-22dec); code/ten.py. Nothing run; no LABELS.csv yet. MEASURED = their meters; CHECKED = read in code; INFERRED = my sum.

## RULING
His words stand: the first 10 s "I felt it"; the whole 46.4 s only "it was better". So the hand-made film is NOT the goal. The machine makes a SHORTER, NARROWER film: about 30 s, 8 clips, ONE ordeal that only gets worse on one body; every clip one of 9 SHOT KINDS frozen from the ten seconds he felt; several takes each on the free machine; code throws out the broken; a look picks ONLY after its exam on the labelled takes. LOST against the hand: the set piece invented for one topic, effects tuned by eye, faults nobody listed.

## 0. WHAT LOSES HIM AFTER SECOND 10 (my judgment from the sheet and the table, not a fact; his own answer overrules it)
1. A LIST, not an ordeal: rain, frost, hail, lightning, canopy, no air, each 2 to 5 s, each starting on a fresh body. By second 15 the pattern is known.
2. The peak is at second 2 (the fall up, the hit, the stomach) and is never passed: the late rungs are IDEAS (glass brain, "she lived", an eye), not things done to his body.
3. No human sound: gasps made of noise, no scream.
4. Not quite one man (jaw, eyes, harness).
THE ONE CHANGE: MARKS STAY, THE CAMERA STAYS. After the opening there is ONE affliction; each clip starts from the last frames of the one before (ten.py:126), so the frost, the blood, the shaking of second 12 are still on him and worse at second 25; the worst is in the last 12%; one breath track rises with it (bought once from the voice seller, laid by code).
LENGTH: 30 s is the better first proof: the evidence of feeling is 10 s; 8 clips fail less and cost less than 12. Against the papers: WATCHED_GIANTS never tested length; it saw hits at about 32 s (djELHTBX23E) and at 49 to 93 s, so 30 s is NOT proven for reach, only not ruled out. The film judge holds under 45 s (GATES length_s 45-75, CHECKED filmjudge.py:40): GATES is not edited; in the felt form length_s joins RECORD_ONLY (OPEN_ROWS_2 ruling 1) behind cell FELT_LENGTH_HOLDS FALSE. If he feels 30 s: 45 s next (12 clips, USD 4.10).

## 1. WHO MAKES WHAT (one app run a film; each machine started once; 30 s film)
| part | maker, machine | tries | time | USD |
|---|---|---|---|---|
| scenes | Ming, H100, 1152x2048 | 8 x 8 seeds, 3 s each (MEASURED) | 192+60 s | 0.34 |
| same man, marks, inside | Qwen-Edit 25 steps, RTX-PRO-6000, 928x1664 | 8 x 2 + 3 mends, 44 s each (MEASURED) | 836+90 s | 1.02 |
| motion | Cosmos3 4-step, B200, 720x1280, 97 frames | 8 x 2, the opening's 3 x 3, + 4 remakes after code checks in the same start; 16.5 s each (CHECKED cloud_motion.py:16) | 380+212 s | 1.55 |
| sharpen | Real-ESRGAN, L40S, used frames only | 720 x 0.28 s (MEASURED) | 202+60 s | 0.17 |
| SUM | | | | 3.10 INFERRED; stop 3.60 |
Rates: code/ten.py:5, cloud_motion.py:9 (CHECKED); Ming's and Qwen's load INFERRED. Cross-check: the hand's meter, USD 0.28 a kept clip all in (MEASURED), x 8 = 2.24.
WHY FREE: what he felt IS these models; the paid makers (pic_google, clip_heygen_768_5s) stay the fall-back a clip, as freemotion has it. The pose is picked on Ming; the man is put on by ONE Qwen edit from one reference crop, never a third edit of an edit (colours burn).
TWO SAVINGS, OFF until a side-by-side sheet passes a fresh reader: (a) Qwen 8-step Lightning weights (INFERRED 44 -> 8 s; licence, face NOT CHECKED): -0.75; (b) 480x832 after second 10, sharpened (CHECKED 1.88 s a second): -0.30. Both: USD 2.05.
RUPEES a film (INFERRED): voice, breath, writer, topic, judges, looks: about Rs 200.

## 2. TRIES AND WHO PICKS
Tries are fixed (table). A. CODE, Rs 0, decides from day one (whatifs/takepick.py):
 - broken: clipeye.code_fault + cloud_motion.fault (CHECKED: frozen, flat, dark, short, shape); a frame changing 6x the clip's median = a jump.
 - still: filmjudge.still_time over 10% of the cut window. Way: OpenCV Farneback flow against the kind's way (felt.WAY).
 - same man: OpenCV YuNet + SFace against the reference crop (licences NOT CHECKED: read first). Gear: share of its colours in the body box.
 - THE SECOND: the 1 to 2 s of most change, after frame 12, ending 20 frames before the end.
B. THE LOOK (one vision call a clip, six moments on one sheet, as clipeye.look): ONLY closed questions, the fault list of LABELS.csv, yes/no (lipstick, melted strap, missing thumb, he poses). Never a score, never "engaging".
THE EXAM (takepick.exam on TAKES_23DEC; bars typed BEFORE the first look; tuned on odd shots, examined on even; under 20 examined shots = void):
 - code: throws out at most 1 kept take in 20; catches 70% of takes labelled still, frozen, wrong way, wrong man, broken.
 - look, clips: where a shot has a kept take and 2 or more takes, its choice is a kept one in 70% (chance 42%); a hard fault passes in at most 1 shot in 10.
 - look, pictures: a kept picture among its two best in 75% of sets (chance about 27%).
Unproven: the look writes on the row, chooses nothing; code's survivors stand, lowest seed first. Second exam: the proof film's takes, labelled blind by a fresh reader.

## 3. THE SIX POINTS OF HIS EYE
1. Frightens or poses: NOT with certainty. Form: felt.CALM words refused (CHECKED felt.py:39); "does he pose"; 8 seeds.
2. Same man and gear, 3. the second inside the clip: machine CAN (A).
4. Unknown faults: CANNOT. Form: RECIPE's failed words refused in every order.
5. Order and silence: no longer needed: one ordeal, chained; one silent breath (felt.breathe).
6. Effects tuned by eye: CANNOT. Form: THE LIBRARY, data/kinds.json: each kind = view, picture / edit / move words, frames, speed, cut rule, zoom / shake / blur numbers, sound cue, tries, proven. The nine (RECIPE): own legs over ground (code); face in weather; cut open inside; twin flash; first-to-last picture; goes on from the last frames; something breaks; thrown at the lens; black with the gauge. The first 2 s: own legs, or the face with the hit. The writer picks kinds, invents none; a topic with no opener among them is not made.

## 4. SHORTS A MONTH
- Free credit (stop USD 25): 8 films of 30 s at 3.10; 12 if both savings pass.
- Past it, or with no credit: the same form on the paid makers: 8 clips x 1.6 x Rs 20.48 + pictures + Rs 200 = about Rs 600 to 700 (INFERRED) = 18 a month in Rs 13,250, but their motion is NOT PROVEN as felt: one such film passes the same proof while the credit exists.
- Google credit: the looks only. Never needed.
TO HIM, one sentence: make 12 a month of 30 s, as many on the free machine as the credit carries, and no 23 until a machine-made film has passed 1,500 views.

## 5. THE BUILD (cells ship FALSE; tests red first; joined by 31 Dec)
| day | piece | file <- live caller | red test |
|---|---|---|---|
| 24 | library, one ordeal | whatifs/kinds.py, data/kinds.json <- felt.ORDER, misses, plan | unknown kind, a second affliction, a refused word: each a miss |
| 24-25 | code pick, exam | whatifs/takepick.py <- shorts2.make clips pass | frozen, wrong-way, wrong-man fixtures out; unproven look chooses nothing |
| 25-26 | pictures | whatifs/cloud_pictures.py; freemotion.pictures <- shorts2.make; FELT_FREE_PICTURES_ON | no proof pass = no machine, no key read |
| 26 | seeds, chains | cloud_motion: seeds, goes-on-from-last-frames, remake in the start; FELT_TRIES_ON | 8 clips ask 19 takes in ONE start; a chained clip waits for its parent's pick |
| 27 | join, money, length | shorts2.make; costguard by :172; FELT_FILM_USD 3.6; FELT_LENGTH_HOLDS | stop holds before a machine is asked; 30 s recorded, not held |
| 28-29 | FIRST PROOF | felt_machine_proof.yml | - |
CUT IN THIS ORDER: the sharpen machine (scale by code); the savings; the picture look. Never the chain.
FIRST PROOF: lake ice (DUET/felt/lake_ice.json, rewritten by the writer to one ordeal, 30 s), no hand at all. At most USD 3.60 and Rs 200. BEFORE HE SEES IT: (1) a fresh reader labels every chosen take blind: 7 of 8 clean, else he gets one line, not "the film"; (2) its sheet beside the ten seconds'; (3) marks of second 12 still seen at the end; still time, same-man score; (4) said: nobody heard it. He is asked one thing: where did it lose you.

## 6. THREE WAYS THIS FAILS, AND THE EARLY SIGN
1. THE PICKER IS A COIN. Sign: exam under 70% on the even shots; over 1 of 8 proof clips faulty. Then code alone picks, said so.
2. THE CHAIN DRIFTS OR STALLS: by hand a long clip stood still near its end and colours jumped. Sign: still time over 10% or a colour jump in the second chained clip. Then each link is cut 20 frames early.
3. THE CREDIT IS THINNER, OR THE LIBRARY DOES NOT TRAVEL. Sign: over USD 3.60 on a first film; no B200 in 5 minutes in 1 start of 3; five films' sheets alike. A new kind needs an eye once, and after 10 January nobody gives it: told to him now.
