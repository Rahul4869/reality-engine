# EYE EXAM, 23 Dec 2026. Rs 0, blind, bars typed first
Labels = one AI eye's, not the owner's, of these model families: a hit means "the machine repeats the hand", never "the film is good".

## 1. THE RANKER
| counted run | clips: kept or good twin | hard fault chosen | pictures: one of 2 best | first picture good | says "none" when nothing is good |
|---|---|---|---|---|---|
| BAR | 70% | max 10% | 75% | - | - |
| luck | 57% | 15% | 66% | 45% | - |
| Haiku 5.5 | 68% FAILS | 12% FAILS | 79% | 22 of 35 | 0 of 7 |
| Sonnet 5.6 (2nd run) | 72% (72%) | 4% (4%) | 74.7% FAILS by one (79%) | 26 (27) of 35 | 1 (2) of 7 |
| Opus 5.6 | 72% | 4% | 69% FAILS | 24 of 35 | 2 of 7 |

25 clip shots, 25 picture shots (35 asks). RULING: none passes whole; SONNET 5.6 ranks. Clips not proven above luck (as good in 6 to 7 of 100 shuffles), first picture is (under 1 in 1,000). Same first take twice: 22 of 27 clip sheets, 44 of 55 picture sheets. My eye on 10 misses, not blind: hand right 4, both usable 5, judge 1.
Send man.jpg, one sheet, this text. {MAN} = "as in the reference picture." or "his face is not in this shot."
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
Sheet: at most 6 takes, random order, letters only; clip = 9 frames, 176 to 210 px wide; max 1,990 px a side. More takes: more sheets, then a final (clips: first of each; pictures: two best).
Fails: cannot refuse; marks a fault on 60 of 145 good takes; names "posed" on 5 of 41; Haiku leans to A. NOT CHECKED: a bare call, another film.
A 30 s film (Anthropic's prices of 23 Dec; 19 clips, 64 pictures, 20 edits = my guess; 31 calls): Sonnet $0.39 = Rs 37, Opus Rs 79, Haiku Rs 3; as a batch half.

## 2. THE REFUSER (Sonnet 5.6, one large take a look): FAILS
| | faulted takes refused | kept takes refused |
|---|---|---|
| BAR | 70% or more | 15% at most |
| HALF 2, once, frozen | 30 of 42 = 71% | 9 of 34 = 26% FAILS |
| luck | 51% | 51% |
| its clips / pictures | 5 of 9 / 25 of 33 | 1 of 9 / 8 of 25 |
| half 1, tuned, 2nd wording | 81% | 11% |

Of the 9, 4 were mended later by hand or code. Lets through: 3 of 4 mushroom clouds though named, bowels lumped or cut out (3), a ghost figure, ground below him (2), a knee before the belly (2), "only cloth moves".
ONE FAULT THAT MAY REFUSE ALONE: foreign_thing: 16 of 42 faulted, 1 of 34 kept. Weak proof: 11 of the 16 are one shot (eggs and golf balls for hail); half 1: 2 of 42 and 3 of 35.
Arithmetic, 8 shots, one more round when refused (Rs 27 a round, RECIPE.md):
| | hard fault left | any named fault left | extra rounds |
|---|---|---|---|
| ranker alone | 0.3 to 0.9 | 2.2 to 3.6 | 0 |
| + refuser | 0.2 to 0.6 | 2.1 to 3.4 | 2.3 to 2.5 |
| + foreign_thing only | 0.2 to 0.6 | 2.2 to 3.5 | 0.3 to 0.6 |

Low = a good take is always there; high = a first round of 2.4 takes, 24% of shots with none. What stays is gear, colour, weak action: not asked here. Both looks: $0.70 = Rs 67 a film.
Sheet: 12 frames of 316 px or the picture at 1,000 px, crops of face, hands, main thing (Haiku gives the boxes).
```
You check ONE take made by an AI for one shot of a short vertical film: a young man under a parachute is sucked up into a thundercloud, freezes, is struck at by lightning, falls and survives. Think of a viewer who sees it once, at full speed, on a phone.

THE SHOT: {WISH}
THE MAN: {MAN}
THE SHEET: a clip is shown as 12 frames in time order, row by row, the second under each. A picture is shown whole. Beside or below it the same take is enlarged: his face, his hands, the main thing, where they are seen. Blur and grain in the small frames are no fault.

FIRST write "seen": what a stranger who does not know the shot would say he sees, and in a clip what happens from first to last frame. At most 15 words.
THEN answer each question with yes or no. Yes only if the viewer would notice it without searching. Of a clip only its best 2 seconds in a row are used: yes only if no 2 seconds are free of it.
- main_thing_wrong: compare "seen" with THE SHOT. Is the main thing missing, or would the stranger call it something else? Storm cloud must look like soft cloud: yes if it looks like rock, a canyon, a waterfall, smoke, an explosion or a mushroom cloud. Water, ice, smoke and light must come from where they come in nature: yes if they shoot out of his mouth or head or trail behind him like a rocket. He must be where the shot puts him and in its danger: yes if he stands on the ground, or sits on or clings to a bare pole.
- man_too_far: the shot shows him from outside, and from head to foot, without the parachute, he is less than a twentieth of the height of the picture (in a clip: in most frames)?
- broken_body: is a face, hand, arm or leg missing, doubled, melted, turned to smoke, grown into something, or bent as no body bends? (glass, bones or ice that the shot asks for are no fault)
- other_man: is he another man than the one named above: another face, much older, a long beard?
- wrong_way: does he, or the world around him, move against the shot, such as sinking where he should be pulled up, or towards us where he should be torn away? (clips only)
- still: does he hang there with almost nothing happening to him? (clips only)
- foreign_thing: does something stand in it that does not belong and catches the eye: a bar or handle over his head, a second man or parachute, an object out of nowhere, writing?
NOT asked, never a reason to cut: colour of lips or skin, a colour cast, clothes, a sleeve, the shape of the parachute, a strange far background. Those are mended later.
LAST: would you have to cut this take out of the film because of a yes above? Yes or no. Name the one fault that weighs most, or "none".

ANSWER with one line of strict JSON and nothing else:
{"take":"<name>","seen":"<at most 15 words>","yes":["main_thing_wrong"],"cut":"yes","fault":"main_thing_wrong"}
```
## 3. ANOTHER FILM (ice, 132 takes, both questions untouched): IT DOES NOT HOLD
| Sonnet 5.6 | clips | hard chosen | pictures | faulted refused | kept refused |
|---|---|---|---|---|---|
| BAR | 70% | max 10% | 75% | 70% | max 15% |
| ice (luck) | 4 of 12 = 33% (64%) | 17% (20%) | 5 of 7 = 71% (95%) | 14 of 32 = 44% (32%) | 8 of 37 = 22% (32%) |
| both films (luck) | 22 of 37 = 59% (59%) | 8% (16%) | 74% (73%) | 44 of 74 = 59% | 17 of 71 = 24% |

VOID on size: 12 clip and 7 picture shots; nearly all ice pictures were good, so they test nothing. It cried "none usable" 4 times, 3 wrongly; without that, clips 6 of 12.
"AGAIN" BY SHOT (it refuses the ranker's pick, or every take where none was ranked): nothing usable as it came 9 of 15; a good take there 3 of 19 (luck 1 in 100). It sees the ugly: frost needles, claws, gore, bare shoulders. It misses the wrongly READ: both 8 of 8 (hands and face "under" the ice that read as on top), the late fall and the closing fists (4 of 4 each), red gloves (3 of 3). foreign_thing alone: 3 of 15 and 0 of 19.
RULING: neither decides alone. Film first what mostly comes right.

KINDS, usable as they came / tries, both films (grouped by me after the labels; film 1 has no list of mends, so it may flatter; 8 ice boots pictures left out, their order was wrong):
| CLIPS | |
|---|---|
| whole body near, one blow or pull | 18/23 YES |
| own hands or the sky, first person | 14/18 YES |
| face close | 9/20 yes |
| a deed in two steps | 3/7 yes |
| own legs, first person | 6/15 yes, ice 0/4 |
| glass body | 2/7 no |
| small man under a whole parachute | 5/25 no |
| frost or blood grows on him | 0/8 no |
| hands in pain at the lens | 0/7 no |
| PICTURES | |
| edit of face or place only | 3/3 yes |
| man held by ice, water, ground | 30/36 YES |
| land from above, cloud wall | 20/34 yes |
| own hands or up, first person | 22/41 yes |
| glass body | 8/18 yes |
| own legs, first person | 13/31 yes |
| face close | 18/51 yes |
| small man, whole parachute | 8/49 no |
| man in the blow, in the air | 6/48 no |
| edit: frost, blood, wet on him | 3/23 no |
| under the ice, first words | 0/16 no; new words 16/16 |

Scripts, keys, answers: scratchpad\eye_key, eye_ans, refuse_key, refuse_ans, ice_key, ice_ans.
