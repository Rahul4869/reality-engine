# January counted whole - what a month costs

Made by the code, with the cells of the start day (`whatifs/costguard.py`, `paid_steps` and `month_counted`, which asks the planner itself; written by `python tools/gen_docs.py`). Every figure is read from the step's own price at today's prices, never typed twice. Painted places are bought once and kept, so they stand once below, not in every film.

## One long film

Written ahead, a paper's Claude steps go through Message Batches at half price; due at once, every step is asked directly at full price. Both roads stand below.

| step | count | usual, due at once (Rs) | usual, written ahead (Rs) | at most, due at once (Rs) | at most, written ahead (Rs) |
|---|---|---|---|---|---|
| the writer's step spine: 1 call(s) | 1 | 28.24 | 14.12 | 66.29 | 33.15 |
| the writer's step retell_a: 1 call(s) | 1 | 0.50 | 0.25 | 0.86 | 0.43 |
| the writer's step retell_b: 1 call(s) | 1 | 0.50 | 0.25 | 0.86 | 0.43 |
| the writer's step retell_c: 1 call(s) | 1 | 0.50 | 0.25 | 0.86 | 0.43 |
| the writer's step retell_judge: 1 call(s) | 1 | 1.71 | 0.85 | 20.95 | 10.47 |
| the writer's step retell_judge2: 1 call(s) | 1 | 1.71 | 0.85 | 20.95 | 10.47 |
| the writer's step retell_mend: 1 call(s) | 1 | 4.03 | 2.02 | 42.08 | 21.04 |
| the writer's step retell_mend2: 1 call(s) | 1 | 4.03 | 2.02 | 42.08 | 21.04 |
| the writer's step words: 3 call(s) | 3 | 60.51 | 30.25 | 174.65 | 87.33 |
| the writer's step master_acting: 1 call(s) | 1 | 6.05 | 3.02 | 25.07 | 12.54 |
| the writer's step master_light: 1 call(s) | 1 | 6.05 | 3.02 | 25.07 | 12.54 |
| the writer's step master_sound: 1 call(s) | 1 | 8.07 | 4.04 | 27.09 | 13.54 |
| the told road's step telling: 1 call, 3 at most | 1 | 42.36 | 21.18 | 127.08 | 63.54 |
| the told road's step telling_reader: 1 call, 1 at most | 1 | 4.03 | 4.03 | 4.03 | 4.03 |
| the told road's step telling_mend: 1 call, 2 at most | 1 | 6.05 | 3.02 | 12.10 | 6.05 |
| the told road's step openings: 1 call, 1 at most | 1 | 6.05 | 3.02 | 6.05 | 3.02 |
| the told road's step openings_pick: two hearings, in opposite orders | 1 | 3.03 | 3.03 | 3.03 | 3.03 |
| one mend of the paper by the film's laws, usually; repairs at most | 0 | 0.00 | 0.00 | 0.00 | 0.00 |
| the rooms of a stage film: the set of each place, with the two covers ordered in the same call | 1 | 4.00 | 2.00 | 23.02 | 11.51 |
| the voices, by the second | 1 | 74.91 | 74.91 | 149.81 | 149.81 |
| the lines that close its planned reels, spoken after the film's last piece: four lines of 8 to 14 words, for every second film | 1 | 2.09 | 2.09 | 5.33 | 5.33 |
| who calls in the story, in words and in a voice of his own: one call of two to four words in a usual film, three at most, none where nobody calls | 1 | 0.19 | 0.19 | 1.14 | 1.14 |
| one ear hears the whole voice beside its lines before a picture is paid; at most three passages are spoken once more and both takes compared | 1 | 13.14 | 13.14 | 20.00 | 20.00 |
| painted pages: its people's page, the pages of its scenes and one mending page for the pictures that came out wrong; each looked at once; a page that is not usable whole is ordered once more, three a film at most | 22 | 281.87 | 281.87 | 373.28 | 373.28 |
| action pages: eight drawings of one person in one moment, played over the painted place (ACT_PAGES_MOST); read by code; one that is not usable is painted once more in fewer words, then over a recorded guide page | 14 | 149.81 | 149.81 | 192.62 | 192.62 |
| the loud covers: the ideas, three pictures and one look; a fourth, a fifth and two second tries only while two have not passed | 1 | 39.63 | 39.63 | 85.09 | 85.09 |
| the painted covers: one painting over each drawn cover and one look beside the drawing; one second try in all at most | 0 | 0.00 | 0.00 | 34.09 | 34.09 |
| the music made for this film: three or four pieces, a bad one made once again, never over its cell of the most | 4 | 47.56 | 47.56 | 47.56 | 47.56 |
| the composer's paper for that music: one short ask of our own reader, once more where it cannot be read | 1 | 2.50 | 2.50 | 4.00 | 4.00 |
| two more titles for YouTube's own test: one small call of the title writer when a painted film's covers stand | 1 | 8.00 | 8.00 | 12.00 | 12.00 |
| the covers, and the quieter version of a crowded one, on one board among real ones; the cover that won under each of its titles; a new try after the covers once more | 2 | 8.46 | 8.46 | 12.69 | 12.69 |
| each Short cut from the film: its best pictures in their hooks on one board among real Shorts | 3 | 12.69 | 12.69 | 12.69 | 12.69 |
| the looks at the finished film: its check and the door's judge; mend rounds and redraws asked again at most | 2 | 44.72 | 44.72 | 225.51 | 225.51 |
| one long film, painted places apart | | 872.80 | 782.60 | 1,796.79 | 1,489.26 |
| its stop (the most one film may cost) | | | | | 1,500 |

## The directing of its scenes

A film directed ahead of its turn orders Claude's answers at half price too; on the free credit, or when its turn is less than a day away, every one is asked directly at full price.

| who | asks | usual, due at once (Rs) | usual, directed ahead (Rs) |
|---|---|---|---|
| the strong director, 32 scenes an ask | 3 | 80.12 | 40.06 |
| the second reader, 32 scenes an ask | 0 | 0.00 | 0.00 |
| all scenes read one after the other (Google) | 1 | 15.55 | 15.55 |
| its whole directing | | 95.67 | 55.61 |
| a whole painted, moving film with its Short's room, written and directed so | | 1,005.24 | 874.98 |

## One Short

| step | count | usual (Rs) | at most (Rs) |
|---|---|---|---|
| a Short that is a scene of a long film drawn again | 1 | 60.00 | 450.00 |

## A month: 15 long films and 45 Shorts, and all else

| line | count | usual (Rs) |
|---|---|---|
| 15 long films at what a painted, moving film costs (Rs 875 each) | 15 | 13,124.70 |
| their moving scenes past the machine's free dollars | 15 | 0.00 |
| 45 Shorts, each staged anew from a scene of a film | 45 | 459.00 |
| their moving pictures on the machine | 45 | 0.00 |
| new painted places this month, bought once and kept for ever | 1 | 0.00 |
| WhatsApp to him, at the most a month can cost | 1 | 100.00 |
| the kinds of topic, read once a month | 1 | 6.00 |
| what our own viewers' figures teach the teller, asked once when a film's figures are new | 1 | 8.00 |
| one pair of the market watched a week | 4.29 | 216.86 |
| the organisation's own questions and checks | 1 | 121.99 |
| one repair: a build and its second reading | 1 | 235.03 |
| kept free for what no estimate knows (not spent) | 1 | 300.00 |
| the month's top | | 14,750 |
| planned | | 14,571.58 |
| left under the top | | 178.42 |

## What gives way first when it gets tight

At the top the plan stands with 15 long films and 45 Shorts; what gave way: long films.
The long films have the month's money and the machine's free dollars first. Then one Short for each long film, staged anew with its own upright paintings, and moved by what no long film needs of the machine or by our own movement; further Shorts only from what is left, and never a still one. Every film is to have its three Shorts, also where the month then holds one or two long films fewer; where nothing is left that could move a Short, it waits.
Film 16 is held back by Rs 727 the month lacks.
Film 17 is held back by Rs 1,633 the month lacks.
Film 18 is held back by Rs 2,538 the month lacks.

## The tenth of January

The free Claude credit ends on 10 January. In its last days the shelf of written papers is raised, so what would lapse is written in time; after that day the writing is paid with bought credit, what a film costs its owner rises and the count of films the month pays falls with it. He reads it once, in plain words, on the Claude card. Nothing stops: papers already written are filmed, and the shelf stands at its own number again.
