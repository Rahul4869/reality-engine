# THE FIRST 3 SHORTS BY HIS OWN LOOK, ONLY IF THE STILLS PROOF FAILS (design only, 22 Dec 2026; Fable rules; code: main ad9bcee1, whatifs/)
Evidence: CHECKED / MEASURED / SOURCE / INFERRED. Lock names are those of ROAD_TO_PUBLIC.md.

## THE ANSWER
- One correction to the case: the judge is two halves, and only ONE is unproven. The film judge's own calibration stands (row 103, SOURCE LIVE_CELLS); the stills look failed because it MISSED one of four known faulty films, twice, not because it blamed good pictures (4 of 4 clean, SOURCE STILLS_RUN4). So every Short is still judged in full, and his look replaces only that one missing half: "is it the same man, in one style, all through?" That is what his eye is best at.
- **Recommendation: write it now on its own branch, tested, and do NOT merge it. Merge it the hour the proof fails; drop it if the proof passes.** Same speed as "built and off", but no second way through the one public door lies in the live code for nothing. publicdoor.py is held by pull request 44, then the long judge: cut the branch from 44's head; if it is needed, it goes before the long judge.

## THE RULE
Open only when ALL hold: the cell FIRST3_BY_LOOK is TRUE (default FALSE); the film judge half is calibrated for form D at its current version; the stills proof has a FAIL row and has never passed; fewer than 3 films carry his tap. After one PASS of the proof it can never open again, not even when a model moves later (L4).
A Short goes out only with: every code gate passed, its own stills answer "pass", the film judge's "pass" for this very file, AND his tap on this film. A stills no, a judge's no or a look that did not answer = not released; his tap cannot change it.

## WHAT CHANGES
| Where | What | Lines |
|---|---|---|
| core.py | the cell, default FALSE | 1 |
| publicdoor.py, new, after 353 | first3(form): the rule above. "Only the stills half is missing" = judge_ready is no AND its reason is stills_proven's own reason (346-347) | 12 |
| publicdoor.py:365 may_start | open -> the Short may start, while taps + waiting films are under 3 and films made this way under 6 | 3 |
| publicdoor.py:459 sweep | the film is judged although the proof is missing | 1 |
| publicdoor.py:254 may_go_public | a pass marked `stills_unproven` needs the row `first3_tap` for this film, else "waits for his own tap" | 4 |
| filmjudge.py:1160, 1224 | lets the film be judged when first3 is open; marks its pass `stills_unproven`. version() does not hash these lines (107-125), so nothing needs a new proof | 3 |
| touches.py:303-318 | the card (below); his Good writes `first3_tap` BEFORE anything is sent | 6 |
| judgejob.py (PR 0) open_films | the same question | 1 |
publicdoor.py: about 20 lines; all: about 31. CHECKED for places, not typed.
- **At most 3, restart or not:** the count is the number of different film ids with a `first3_tap` row on his Sheet, read fresh at the door. The row is written first, so a crash can only use one up, never give one more. All taps run in one queue (group owner-actions), so two cannot race.
- **No silence:** the card is a `special_review`, which has no clock and no default (specials.py:506-511; ready_sweep takes only `special_ready`, 569). If any other road tried, the door itself refuses without the tap row.
- **The card says:** "Your new Short '<title>' waits for YOUR look. The check that compares its pictures is not proven yet, so nothing posts it but your tap. Please watch it with sound: is it the same man, in the same style, all through? Good posts it. Don't publish keeps it off." + the film's link. Today a card carries a Drive link that plays the film; no video inside WhatsApp was found.
- **Closes by itself:** the first PASS row ends it. A film already waiting keeps waiting for his tap.

## LOCKS ALSO IN ITS WAY
L1 (PR 0: without it no film gets a verdict at all); L3 (a mended Short keeps its "no"); S1 (one Drive error after his tap loses it on all platforms, and uses up one of the 3); S3 (his Good on a film the judge refused is answered wrongly: its 3 lines come first); D1 (72 h after one hold); L4 (if the film judge's own model moves, this door shuts too, rightly). His pause: a tap in a pause posts at Resume.

## TESTS (each red before the change)
Cell off = today's door, byte for byte. Open: judged pass + tap = out; no tap, silence, a late card, SHORT_EYE_ON FALSE = never out. Stills no, void, judge no, code gate no, another cut's hash + tap = never out. Fourth tap = refused, also after a restart. A PASS row = closed; then a model move = still closed. Film judge uncalibrated = closed. Long videos and samples = never. Then the whole suite once.

## COST AND RISK
- Building: Rs 0 of his money. Each Short costs what any Short costs, Rs 311 (395 after his tap), from production money. At most 6 made: Rs 2,370 at the worst.
- Risk 1: a changed figure reaches the public if he misses it too. At most 3 films. Risk 2: he misses the card and nothing is posted; this bends his own item 768 ("i can miss those approvals"), so it is a bridge and not a road. Risk 3: a second way through the one door; answered by not merging it unless needed.
- Gain: real viewers' numbers while the look is mended, instead of an empty channel. Told to him in one line if it is switched on (item 1001).
