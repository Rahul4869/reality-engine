# D-TG PAPERS - the topic gate's design, rules, anchors and calibration set (the desk, 18 Dec 2026; for job 30, E9)
Copied word for word from the desk's papers (DESIGN_18DEC.md 4.1 and 4.2; REJECTED_BY_HIM.md 13-15 and 26-32; BAR_OUTLIERS_VS_FLOPS_18DEC.md 9-12
and 84-99), except where marked. OTHERS' WORDS ARE NOT HERE: no title or spoken line of anyone else's channel is written in this public repository
(design 4.2 and 5.5). Their titles are fetched at run time by id and never stored - only scores. Abbreviations: BO = the title study (outliers
vs flops in the same channels); BF = the first-second study of the 30 top Shorts; VB, VW = two outside studies; RJ = the six tests below.

## 1. DESIGN 4.1 - what the evidence supports (a count, not a gate, unless every real hit line passes it)
- The opening: a condition aimed at the viewer (14 of 22 speakers) that already holds the surprising answer (6 of the top 10). A spoken "What if"
  first is scored down, not refused: 0 of the top 10 open so, but 4 of the 30 do. In the TITLE "What if" wording helps (+0.23, p 0.005 inside
  channels; x1.63 in VB).
- Titles: a plain fact statement is 14% of hits against 39% of flops; a size comparison 23% against 11%; a quiz 4 of 73 against 59 of 209; a
  hashtag in the title loses in both studies. These are SCORES: 10 real hit titles are fact statements, so none of them may be a gate.
- Topic order by what people WROTE under the films: a fear the viewer owns, a fantasy the viewer defends, my country, awe.
- Worn forms lose even when the family wins. OUR OWN choices, not taken from the tops: stay away from body damage, named cities, real tragedies,
  dares, others' characters, Roblox; the claim in sentence 1 is checked against a source.
- WHERE TWO STUDIES DISAGREE. A "?" in the title: no effect inside channels (-0.01, p 0.89); x0.63 across 13 channels (VB, p 0.04). Rule: no "?" -
  it helps in neither.
- The title alone decides little: one same title drew 8,047 and 5,371,993 views. The first frame and first sentence carry the weight.

## 2. DESIGN 4.2 - the topic-and-opening judge (PLAN's T13, topicgate)
- ONE CARD FORM: the title; THE FIRST 20 WORDS, in order, lower case, without punctuation, numbers written as words; the family. English only. No
  address, no channel, no view count, no mark of whose it is.
- THE LIVE, DAILY JUDGE SENDS NOTHING OF ANYONE ELSE'S. STEP 0, code, free: gates only where every one of the 22 real hit lines passes (section 6
  below gives them as numbers); our own gates: the stay-away list; not too like any of our own lines (the check against their word runs needs
  one-way hashes made once on the local disk - W0, NOT in this job); and a code SCORE from BO's four counted title rules (section 4), the no-model
  baseline. STEP 1, a model in a fresh context, twice: it reads OUR card alone and answers RJ's six tests (section 3) and the opening rules of 4.1
  one by one, yes or no with one reason; the score is the count of yeses; the card PASSES at or above the pass mark in both runs. STEP 2: the
  claim is checked against its source by a second model; a miss fails the candidate. OUR OWN ANCHORS: every call also carries two cards of ours
  with known answers - a line he rejected (R1-R3, section 5, and each later one), and, once we have posts, a line of ours that did well; if the
  model passes the rejected one, the call is void and is repeated.
- CALIBRATION, ONCE FOR EACH VERSION OF THE JUDGE (job 29's plan: a second step of calibrate.yml): on the 15 usable same-channel title pairs
  (section 7), titles fetched at run time, scores kept, titles never: the hit scores above its flop in at least 12 of 15 (a tie counted against;
  a coin does that 2 in 100), AND in more pairs than step 0's code score; R1-R3 all fail; its two runs agree on at least 9 cards in 10. Below any
  mark it is VOID: no topic is banked. The first-sentence marks need others' first 20 words, kept only on the local disk: NOT YET PROVEN, said so.
- THE LINE THAT IS VOICED IS THE LINE THAT WAS JUDGED: the bank keeps the judged card with its fingerprint; any rewrite that changes one of its
  first 20 words goes back through the judge BEFORE a voice is paid (T10's pre_voice); at the voice step code compares the fingerprint and buys
  nothing on a mismatch. The bank's row holds the whole judged card - title, first 20 words, family.
- WHERE IT RUNS: the weekly trends job and the daily learn job, before any script. A FAIL is logged, replaced, never made, never shown to him.
  COST: about Rs 1-2 a candidate for both runs (INFERRED from the token prices; no call was made).

## 3. RJ - WHAT A TOPIC OR LINE MUST PASS (the six tests of step 1)
1. ONE scenario the eye can picture in a third of a second - one subject, one place, no second comparison.
2. Stakes for "you": a fear, a wish or a memory the viewer already has.
3. The surprising answer or the stake is IN the first sentence, and it is physically and factually right (checked).
4. A form proven by a hit, in our own premise and our own words - never a winner's wording, never a mash of two winners.
5. Read aloud once: would a person say it to a friend? If it sounds written by a machine, it fails.
6. It ranks above R1-R3. (The desk: its second half, "beside the real first lines of the top Shorts, judged blind", is the calibration above,
   never the daily call - 4.2 withdrew others' words from every daily call.)

## 4. BO's FOUR COUNTED TITLE RULES (step 0's code score; the counts as measured, examples left out)
1. A scenario beats a fact: plain fact-statement titles are 14% of hits against 39% of flops (10/73 vs 81/209); lower in 8 of 11 channels where
   it varies; delta -0.31, p=0.002; time-matched -0.33.
2. "What if" titles are 51% of hits against 24% of flops (37/73 vs 50/209); higher in 7 channels, lower in 2; delta +0.23, p=0.005; time-matched
   +0.21. The 2 lower are space channels whose hits were size comparisons instead.
3. A size comparison anchored to a known thing: 23% of hits against 11% of flops (17/73 vs 22/209); higher in 7 channels, lower in 2; delta
   +0.24, p=0.005.
4. Quiz questions lose: 4/73 hits against 59/209 flops; lower in 6 channels, higher in 1; delta -0.13, p=0.005; time-matched only -0.07.
(And a hashtag in the title: 9/73 vs 85/209, delta -0.13, p=0.010 - a fifth score, not one of the four.)

## 5. R1-R3 - THE LINES HE REJECTED (ours; each must FAIL every version of the judge)
- R1 "Every night the Moon comes ten times closer. Night one."
- R2 "There's a T. rex in aisle five. Don't run."
- R3 (the worst, his word "extremely awful") "This black hole weighs as much as Everest. It's in your sink."

## 6. STEP 0's NUMBERS (COMPUTED by the desk from the 22 speakers' measured first sentences; the words themselves stay on the local disk)
- 19 of the 22 speak English (3 Hindi lines stay out of the marks). Their first sentence runs 5 to 18 words where the sentence ends inside the
  first 3.5 s of the record; the two longer ones end at 6.3 s and after 3.5 s (at 2.7-3.15 words a second: at most about 20 words). GATE: the
  first sentence is at most 20 words (numbers written as words). It ends by 3.6 s in 12 of the 22: a SCORE, not a gate.
- "you"/"your" is in the first sentence of 14 of the 22; 5 English hit lines have none. So "you" is NOT a gate (a score). Where it appears, the
  first "you" is word 2 to word 10. Today's form cells (hook at most 12 words, "you" in the first four: formats.py:356-362, core.py:1466-1468)
  fail two named tops; for form D the cells take these numbers (DESIGN_18DEC.md section 2, line 60: "the cells take the range the 22 real lines
  measure").

## 7. THE 15 USABLE SAME-CHANNEL PAIRS (BO rows 84-99 without row 8, whose two titles are the same) - public YouTube ids only
| row | channel | hit id | flop id |
|---|---|---|---|
| 1 | @KekLolFilms | dyicAM9Yhgg | DnqLAdWjuHk |
| 2 | @MolliKroni3D | yFdXrZv39fs | BbStoeSCZoM |
| 3 | @sixequalsthree | Z2fbxKC-H5o | 75TcCfdIseo |
| 4 | @TheHiddenComet | j6OX1lXh3kw | 5mpRyuR2YFM |
| 5 | @WatchSpaceGlitch | H0vF0z8c6LM | 30Sd9ZW-9wM |
| 6 | @ObservableZoom | yqHUi3iHDEA | vdbvm_DSba0 |
| 7 | @TheWhatIfAnimator | F52q3YmVZMg | d4TVSwPyadY |
| 9 | @worldsupclose | _CZc2rhQwZw | dniiX9rfHPE |
| 10 | @Rus_Merica | iFm7onlpA8U | l6kdvBIOF1c |
| 11 | @StickManiaw | GNI6NRZRIes | 0l8zO2g9Fyc |
| 12 | @SkyloxStory | YM9hir6xUbQ | i3E3At0F7-0 |
| 13 | @KekLolFilms | Heq_ToqeiQ0 | D0llEV_Uc3I |
| 14 | @MolliKroni3D | UPNdGw4Gy6c | dn4OzuR99gU |
| 15 | @sixequalsthree | 9_WNQtFkz3U | oPq5RkDFmYA |
| 16 | @TheHiddenComet | 6O3Rk9aqxAo | 3W_9GI5R0rg |
(Each pair: same channel, the hit among its top 10, the flop in its bottom quarter, lengths within 15% or 5 s, published within 30 days.)
