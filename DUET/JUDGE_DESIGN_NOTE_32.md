# JUDGE DESIGN NOTE 32 - for the desk and the help desk, BEFORE any code
No code and no bar change comes with this note (job 32, W3). READ = I read it in the code or in the desk's job text. INFERRED = my reasoning. NOT SEEN = nobody has it yet.

## 0. What the figures stand on
- READ (job text): run 2 made 68 looks for Rs 155.85 = Rs 2.29 a look. M1, M2, M4-figure, M6 pass; M3 6/9 planted and 0/3 clean, M4 4/6 tops and 0/1 design, M5 0/8 fail.
- READ (the code's price cells): Pro class USD 2 in / USD 12 out a million tokens, Rs 99 a dollar, 100 tokens a film-second, 9,000 output tokens of room a look.
  A 60-second look with 1,000 tokens out comes to Rs 2.43 by the cells (measured Rs 2.29). The most one 75-second look can be billed is Rs 12.24: the run's money stop counts that.
- READ (PLATFORM_FACTS, dated 15 Nov 2026): Google samples a film at ONE frame a second. "The first 3 seconds" is about three pictures and the sound.
- INFERRED (from the desk's figures, I cannot read the Sheet): about Rs 360 of the month's growth allowance is left. Two runs of today's size fit (about Rs 312), a third does not before 1 Jan; other growth spending draws on the same allowance.
- THE NEXT RUN AS THE CODE STANDS WILL FAIL AGAIN (M3-clean by construction, see a). It buys what W1 keeps - the answers - and nothing else.

## (a) M3-clean: our rejected films cannot be the clean half
READ: the clean half is each rejected film's own two looks (no fade measured, captions ok, a clean end). The owner rejected those films; 0/3 says the judge agrees with him.
INFERRED, and it reaches further than the clean half: every plant is made ON a rejected film. A text plant counts as found when captions_ok is "no" - on a film whose
captions were "no" before the plant, that proves nothing. So 6/9 planted is not evidence either. Whatever is chosen, a plant should count only on a base that was clean.
| option | what it is | more looks a run | more rupees a run | what stands against it |
|---|---|---|---|---|
| A1 | the tops' ADDRESS looks, already bought, as the clean half (captions ok and a clean end, both passes; no fade: there is no file) | 0 | 0 | another road than the plants (file, small copy); plants stay on rejected films |
| A2 | the tops' own COPIES by the small-copy road, as clean films and as the bases of the plants (the desk's example) | +6 (3 tops) to +12 (6) | +14 to +29 | the set's standing rule: nothing of theirs is downloaded or stored; it needs the desk's ruling and a lawful way to hold a file |
| A3 | films of OURS known to be good (owner-approved, or a public Short that did well), as clean films and bases | +6 (3 films) | +14 to +15 | NOT SEEN: whether three such Shorts with a master file exist |
The plants keep their 18 looks in A2 and A3 (they move to the new bases); our rejected films keep their 6 (M2 and M6 need them).
A1 costs nothing and can be read from the next run's kept lines before any code. One caution: captions_ok asks for words "clear of the middle" - that is OUR rule; a top may break it.

## (b) M5: options to fix BEFORE any new result
READ: a pair is won when the hit's mean score is ABOVE the flop's (a tie loses) and its opening is not below. The score is asked as 0 to 10, the opening in three steps (INFERRED: the scores come mostly as whole numbers).
What W1's lines will show, and what each would mean (INFERRED):
- TIES (hit and flop the same score): the scale cannot part two films of one channel. A forced choice (B1) removes ties.
- THE FLOP ABOVE: the judge's taste runs against the views. A new question may not mend it; views also turn on topic, title, timing and luck, which the film does not show.
- THE TWO PASSES DISAGREE: noise. More looks a film, or a choice asked in both orders.
- "The opening alone 0/8" fits ties: at three pictures for three seconds, "yes" for both films is the likely answer.
| option | what it is | calls a run | rupees a run | notes |
|---|---|---|---|---|
| B1 whole | ONE call sees hit and flop; "which wins in the first 3 seconds, and why"; pass 2 swaps the order; won = the hit named in BOTH orders | 16 | 58 to 77 (Rs 3.6 to 4.8 a call) | by chance a pair is won 1 time in 4; 7 of 8 by chance about 1 in 2,600. models.py's call already takes several parts. NOT READ by me: that Google takes two public addresses in one request |
| B1 openings | the same, each film cut to its first 10 seconds | 16 | 26 to 45 (Rs 1.6 to 2.8 a call) | still one frame a second: ten pictures a film |
| B2 | more frames of the opening | 32 looks, or inside B1's 16 calls | 46 to 72 (sketch) | NOT READ by me: the request field for frames a second and its price. models.py sends none today; Google's page must be read and dated in PLATFORM_FACTS first |
| B3 | a held-out set: 8 NEW pairs are the proof; the 8 old ones are for tuning only | 32 looks, or 16 calls as B1 | 73 to 78, or as B1 | see below |
If B1 REPLACES the 28 separate looks of the pair-only films (about Rs 64 today) the run stays near Rs 150 to 170; if it is ADDED it is near Rs 215 to 235. The first fits what is left twice, the second once.
B3, why: the 8 pairs have been run twice and W1 will now show their answers. A question changed after reading them and proved on the same 8 is fitted to them.
The rule to type first: the question, the bar and the new pairs' names are frozen (version() already hashes the question and the set) BEFORE the new pairs are looked at;
the old 8 may be read freely and never count again. INFERRED: the set's own numbering (P2 ... P15) says more candidate pairs were found; whether they hold is the desk's reading.
For the money stop: the most one B1 call can be billed is Rs 13.7 (whole films) or Rs 11.2 (openings).

## (c) Two definitions of "calibrated", side by side (no choice made here)
| | THE OWNER'S: ranks known top Shorts above known flops, and above our rejected films | M5's: a channel's hit above the SAME channel's flop, 7 of 8 |
|---|---|---|
| run 2 | tops above our rejected films: 18/18 in order, 9/10 agree - PASS. Tops above the known flops: NOT A MARK today and NOT SEEN (the scores were paid, not kept) | 0/8 - FAIL |
| what it proves | a film like our rejected ones scores under films like the tops, and the mark (6.75) parts them | the judge sees what wins when channel, style and polish are held the same |
| what it does not prove | that the judge sees WHY one well-made film beats another; a judge that scores polish alone passes it | nothing less; but it may ask what a film alone does not hold |
| the use it fits | a door that HOLDS a bad film of ours | PICKING among our good films, or saying which will be a hit |
| what is not known | whether the tops also stand above the 8 flops: 48 comparisons, Rs 0 more, from the next run's kept lines | whether a person watching blind reaches 7 of 8 on these pairs: no human baseline exists |
The row is read by ONE door today (may a Short go public). The two definitions can also be two rows: the door on the first, ranking unproven until the second passes.

## (d) M4: what W1's lines will show on the next run, and what each outcome would mean
READ: a top passes when BOTH looks say yes to explaining, captions_ok and look_ok - 6 answers a top, 36 for 6/6. The design mark is ONE film: design_changes yes in both looks.
For each of the two tops the kept line shows every field of each pass as yes, no or "-" (no answer).
1. THE SAME FIELD "no" IN BOTH PASSES - a steady judgement on a film with millions of views. Then the field tells:
   captions_ok: the question carries our own rule (clear of the middle); explaining: "one shot in four" may not fit a film that tells a story;
   look_ok: a fault seen at low resolution that a viewer does not see. Meaning: the ROW does not fit the tops on that field - a question or bar matter, typed before the next result.
2. "no" IN ONE PASS, "yes" IN THE OTHER - noise. 36 of 36 is a hard count: at 5 wrong answers in 100 a sound judge reaches 6/6 only 16 times in 100; at 2 in 100, 48 times.
   Meaning: the count (both passes, every field, every top) cannot tell a sound judge from a failing one; another count is a bar change, not this job's.
3. "-" - the model wrote a word the form does not know ("mostly"). The kept line cannot show the word (only what was read is kept); keeping it is one small follow-up.
4. BOTH FAILING TOPS ARE THE TWO THE SET DOES NOT CALL "realistic": the fields may not fit their style, rather than those two films.
The design top: yes + yes passes. no + no: at one frame a second, low resolution and its first 180 seconds the change is not seen - or the film is not what the set
believes (the set holds no channel for it). One film cannot prove a mark either way; a split is noise as in 2.

## What has to be decided, in the order one decision frees the next
1. (c) which definition the door's row must prove - it decides whether M5 holds the door at all.
2. (a) the clean half and the plants' bases - without it M3 fails every run.
3. Then ONE run of today's size to read W1's lines (M5's pattern, M4's fields, tops against flops) - or the same after 1 and 2 are typed, to save the allowance.
4. (b) and (d) from those lines, each with its question and bar typed before its proof.
