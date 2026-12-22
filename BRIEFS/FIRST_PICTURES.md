# FIRST PICTURES: frame 0.0 of slate rows 1-5 as stills, seen by him before any Short is paid, then used as scene 1 (22 Dec 2026, read 04:11-04:22 UTC)
Read: origin/main b0a4b98c and PR 51 b20cf746, paths under whatifs/. CHECKED = file:line read and followed. MEASURED = worked out at Rs 0 from banked files. LIVE = his Sheet, read this turn. No run started, no test run.
ANSWER: no road can do it today. One code PR (about 36 lines, 8 tests) opens the sample maker for stills and lets a Short start on a kept picture. Price Rs 29 expected, Rs 70 at worst.

## 1. How scene 1 is made today, and what it costs
- CHECKED road: shorts2.make:1543-1551 -> looks.words:117 + looks.buyer:269 -> sellers.buy:57 -> samplekinds.call:255. Words, at most 900 characters: look B + the figure's sentence (looks.json) + the scene's picture + SHORT_FIRST_LIGHT (core.py:1882). Reference: the man's sheet. The two fixed parts take 561, leaving 236 for the picture; the five rows are 65-100 long (MEASURED).
- CHECKED maker: pic_google = gemini-nano-banana-3, 9:16, 1K (samplekinds.py:12, 87); it comes back 756x1344. It takes NO seed, so the same words give another picture each time: approving words alone proves little, the FILE must be kept.
- PRICE: core.py:937 (USD 0.067) is NOT this picture; it prices long-video start frames (anim.py:144). Here: bound USD 0.06 = Rs 7.02; mean of 14 bought USD 0.0503 = Rs 5.89 (looks.py:124), range Rs 5.33-6.43.
- CHECKED after the buy, inside a Short: 1 light remake (:1554), the picture eye with up to 3 remakes and 4 looks (:1256-1262, 1323), the all-stills look with 1 remake and 1 look (:1504-1515). A look is counted at Rs 2.11 at most (:1301); its real price is NOT CHECKED (no such row in December's Cost_Log).
- Picture 1 inside a Short: expected about Rs 8 (one picture, one look), worst Rs 52.65 (6 pictures, 5 looks). Five: about Rs 40, worst Rs 263.
- As stills alone (no paid look, his eye judges): five = Rs 29.4 expected, Rs 35.1 at the bounds.

## 2. The road that buys stills: sample.yml ("Sample"), and its three blocks
- CHECKED: hand-started, no inputs; the purchases are samples/card.json on a side branch; MAIN's code buys through the same samplekinds.call. It never reads PAUSED (samples.py has no such word), so it runs while paused. calibrate.yml buys looks, not pictures; `special --kind short` makes a whole Short.
- BLOCK 1, the money stop: a new card must begin at step r1s1, whose ceiling is Rs 300 - run-1 spend - Rs 238.68 kept for a second stage (samples.py:210-215). The three runs of 18 Dec count Rs 257.61 there: below zero, "no money is left under the stops". Under the Rs 500 total, Rs 409.18 is counted and Rs 90.82 is left (MEASURED from the banked ledgers at Rs 117).
- BLOCK 2, the man: a reference must be a picture this card or an earlier run bought (samples.py:59-62). The sheet's run files are gone from GitHub (listed this turn). Buying a new sheet would give ANOTHER man.
- BLOCK 3, seeing it: step r1s1 sends nothing to his Drive (sample.yml, job send); the files stay 3 days on GitHub only.
- CURE, samples.py, about 14 lines: a step "stills" (pictures only, prev_runs [], held to the Rs 500 total and the month's room; the r1/r2 rules untouched) at :78-85 and :275-276; a reference "kept:sheet_B" that hands BUY the repo's own sheet (looks.kept_sheet:177, sha256 checked; the same bytes as the sheet bought on 18 Dec, MEASURED) at :59-62 and :306. sample.yml stays as it is: any step but r1s1 already goes to his Drive as private files "SAMPLE <key>.png".
- Time: 4 to 8 minutes a run (the three runs of 18 Dec, 14 to 17 purchases each).

## 3. Keeping the approved picture as scene 1
- CHECKED: not possible today. make() keeps only clips already in the same job's folder (:1541); no picture is saved by Short or slate id, and a broken make buys pictures again (:2365-2397).
- CHANGE, shorts2.py on top of PR 51, about 22 lines: slate_picture(slate_id) (new; copies the pattern of looks.kept_sheet: file + sha256 in the slate row, a mismatch = one WARN and today's buy); run() puts its path on the plan just before make; make() copies it to f0.png in place of the buy, measures its light, skips its remakes and its eye, also in a file mend; :1581 must not take shot 0 for a chained shot.
- The files: five PNG of 1-2.5 MB in whatifs/data/slate/, as figure/sheet_B.png already is. The repo is public: the five pictures can be seen there before the Shorts are out. The other way, private Drive ids in a Sheet cell, needs more code.
- TESTS (8): card words = looks.words of each slate row; the stills step and its ceiling; the kept sheet's bytes, and a changed file refused; no buy for shot 0 and its clip starts on these bytes; the stills look sees it and never redraws it; a wrong sha buys as today; a second voice try and a file mend keep it; each kept picture is upright and bright enough.
- Clip maker: YES, it takes any given picture (looks.clip:283-293, start=img; samplekinds.py:78). MEASURED on 4 banked HeyGen clips: the clip's first frame is the start picture, 3.6 to 5.4 grey levels darker.
- FAULT FOUND: the code allows only 3 levels for that loss (shortseat FIRST_MARGIN; picture floor 78, film gate 75). One banked picture at 79.8 gave a clip at 74.3: it passes as a picture and fails as a film. So approve only pictures of 82 or more; the margin itself needs its own small fix.
- Stills look: it sees picture 1 with the others but could not redraw it (:1505-1506); if it calls the figure or style different, the door holds the Short. Film judge: no change. costguard: counts one picture too many (about Rs 6), the safe side.
- The still is not the whole of frame 0.0: the Short lays its top words and caption over it (shortab.py:310-311).

## 4. The figure
- CHECKED: the same man in all Shorts: one sheet (SHORT_SHEET_FILE, set LIVE), one look (B), one sentence. Buying picture 1 early does not fix him for the rest: every other picture is drawn from the sheet, never from picture 1 (looks.py:279). Option, 2 lines: hand picture 1 along as a second reference (about Rs 0.2 a picture, INFERRED; effect NOT CHECKED).
- ROW 2 WILL FIGHT THE CODE: the fixed sentence demands an orange T-shirt, shorts and sneakers; the row wants a space suit. ROW 4 names no person ("one knee"): if the writer marks scene 1 figure-free, it is drawn with "No people anywhere" (looks.py:99-115). Write "the man" into both rows; row 2 also needs its suit in the words, and the still shows whether that wins.

## 5. Which money
- Month's cap (Rs 7,775 LIVE), not the growth allowance: the rows are "sample_pic_google", no GROWTH_ITEMS prefix (samples.py:383, core.py:868). Stops: the gate refuses a card whose bounds pass the ceiling, BUY checks before each picture and never loops, Rs 500 for all sample runs, the month's room.
- Growth allowance LIVE: Rs 1,049.12 of 1,170 used, Rs 120.88 left (not 109). A stills proof (bound Rs 51 on main, Rs 55 in PR 53) fits before or after this; the first pictures take nothing from it.
- His yes of item 853 names "both sample runs" inside Rs 500. That a further run falls under it is INFERRED: tell him in one line before it starts.

THE ROAD: (1) rows 2 and 4 reworded; the code PR of sections 2 and 3 built on PR 51 and merged. (2) Side branch from main with card.json, step "stills", five items, texts made by looks.words. (3) Desk starts Sample; the five land in his Drive; light measured at Rs 0. (4) Help desk shows him each beside its hit's first frame; a no = new words, a new card_id, one retake each. (5) Data PR: approved files, sha256 and the slate rows (PR 51's slate file is still empty). (6) After his Resume each Short starts on its own approved picture.
THE PRICE: five stills Rs 29 expected (Rs 35 at most); with one retake of every picture Rs 70 at most, inside the Rs 90.82 left; each approved picture saves its Short about Rs 6.
