# EYE EXAM, 23 Dec 2026: can a model pick takes as the hand did? Rs 0, blind, bars typed first
The labels are one AI eye's, not the owner's, and that eye is of these model families: a hit says "the machine repeats the hand", never "the film is good".

| counted run | clips: kept or good twin | hard fault chosen | pictures: one of its 2 best | first picture good (no bar) | "none usable" on sheets with nothing good |
|---|---|---|---|---|---|
| BAR | 70% | 10% at most | 75% | - | - |
| luck (4,000 shuffles) | 57% | 15% | 66% | 45% | - |
| Haiku 5.5 | 68% FAILS | 12% FAILS | 79% | 22 of 35 | 0 of 7 |
| Sonnet 5.6 | 72% | 4% | 74.7% FAILS by one | 26 of 35 | 1 of 7 |
| Sonnet, 2nd run | 72% | 4% | 79% | 27 of 35 | 2 of 7 |
| Opus 5.6 | 72% | 4% | 69% FAILS | 24 of 35 | 2 of 7 |

Size: 25 clip shots; 25 picture shots in 35 asks (a shot ordered as different things is split by its order words; each shot weighs 1). Not void. "None usable" counts as a miss.
RULING: NO model passes whole in the run that counts (the first). Best: SONNET 5.6: one picture shot short, and over all three bars in its 2nd run, so it stands ON the line. Use it to RANK, not as the gate. Its clip score is not proven above luck (luck does as well in 6 to 7 of 100 shuffles); its first picture is (under 1 in 1,000).
Sonnet with itself: same first take on 22 of 27 clip sheets, 44 of 55 picture sheets. Its misses are mostly the same both times: taste, not chance; asking twice mends nothing.
My eye on 10 of its misses (I knew the hand's reasons): hand right 4, both usable 5, judge right 1.

## The question, word for word
Send: man.jpg (his face and chest), the sheet, this text. {MAN} = "as in the reference picture." or "his face is not in this shot."
```
You choose between takes made by an AI for one shot of a short vertical film. The film: a young man under a parachute is sucked up into a thundercloud, freezes, is struck at by lightning, falls and survives. You see ONE sheet. Answer only from what you see on it.

THE SHOT: {WISH}
THE MAN: {MAN}
THE SHEET: takes named A, B, C ... A clip sheet has one row a take: 9 frames in time order from left to right, the second written small under each. A picture sheet has one picture a take.

STEP 1. For EVERY take answer these questions with yes or no. Write down only the names answered yes.
- other_man: is it clearly another man or another face than the man named above, or does his face turn into another one?
- broken_body: is a body, face or hand broken: a part missing, doubled, melted, bent as no body bends, grown into another thing?
- wrong_thing: is the main thing of the shot missing or drawn as something else, or is there a thing that does not belong in it?
- wrong_way: does he, or the world around him, move the wrong way for this shot? (clips only)
- still: does almost nothing move from frame to frame? (clips only)
- posed: does he pose like a model for a photo instead of being in it?
- wrong_gear: are clothes or gear wrong where they are seen? Right is: orange T-shirt with one white band, navy shorts, white trainers, dark grey harness with a strap up from each shoulder, a ROUND orange parachute.
- ugly_colour: is there a false or ugly colour, such as lipstick, paint-like skin or burnt colours?

STEP 2. Rank ALL takes, best first: first the take you would cut into the film. In this order:
1. It shows the shot as asked, clear at first sight.
2. It has no fault a viewer would notice. A fault in the main thing or in his body weighs most, a small one at the edge least. Of a clip only its best 1 to 3 seconds are used: a fault outside them does not count.
3. Between takes equal so far: the one where wind, water, ice or force is seen to act most on his body, hair and clothes; without a man in it, the one that looks most like a real photo.
If you would cut none of them into the film, set none_usable to true, and rank them all the same.

ANSWER with one line of strict JSON and nothing else:
{"sheet":"<name>","faults":{"A":["wrong_gear"],"B":[]},"rank":["B","A"],"none_usable":false}
```
Sheet: at most 6 takes, random order, letters only; a clip = 9 frames from first to last, each 176 to 210 px wide, seconds under it; at most 1,990 px a side. More takes: more sheets, then a final (clips: the first of each; pictures: the two best).

## What fails
1. It cannot refuse: see the last column. Something else must say "make it again".
2. It lets pass: a bar over his head, a mushroom cloud, cloud like a waterfall, a man too far away. "posed" is named on 5 of 41. Write such traps into THE SHOT.
3. It marks a fault on 60 of 145 good takes: its marks must not throw takes out.
4. It cannot know what code mends later (violet lips) or needs (a straight road that nests): say it in THE SHOT.
5. Haiku puts A first on 37 of 82 sheets (luck 22).
6. NOT CHECKED: one bare call. The judges were agents with 27 sheets each. Another film: not tried.
7. The man's reference is a crop of one frost picture, so the dry frost pictures were left out.

## Price of a 30 s film (platform.claude.com/docs pricing, read 23 Dec 2026)
19 clips + 64 pictures + 20 edits (20 is my guess) = 31 calls, 138,000 tokens in (888 a clip, 750 a picture); answers as measured: 359, 453, 907 tokens. More thinking costs more.
| | $ in / out a million | a film | as a batch (half) |
|---|---|---|---|
| Sonnet 5.6 | 2 / 10 | $0.39 = Rs 37 | Rs 18 |
| Opus 5.6 | 4 / 20 | $0.84 = Rs 79 | Rs 40 |
| Haiku 5.5 | 0.10 / 0.50 | $0.03 = Rs 3 | Rs 1 |
Cut: batch; text and man cached (Sonnet Rs 29); full sheets of 6; dead files out by code first.
Scripts, key, answers: scratchpad\eye_key, eye_ans.
