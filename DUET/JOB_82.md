Job 82 follows DUET/JOB_81.md in the same Task and on the same branch (duet/job81-comichands). Every rule of DUET/QUEUE_RULES.md holds, except its last step: open NO pull request. MODEL Opus. The money stop of the whole Task stands in Job 81. Ask nobody anything: the owner has said yes to every test and install this job needs. Where the text is silent, take the simplest way that keeps every test green and write it in the report.

WHY: a strong script of ten minutes was written by hand along the orders of whatifs/comicwrite.py and whatifs/data/story/LONG_LAW.md. In 22 places the pipeline's own order would have led to something flat, or a count would have thrown out the best scene. The pipeline must write the next films alone and at that level. So the ORDERS and the COUNTS change here. Read both files whole first. Write every order in plain words, with one made-up example where it helps (never from a real story of ours).

A. WHAT A LINE CARRIES (LINE, read_line, WORDS_ASK, the readers, the shot step)
1. "seen": one sentence, what the picture shows while the line is said (at most 30 words, asked for on every line). "shown": the words that stand on the carrier or a sign in that moment, else empty. Half of the jokes of a comic are only seen. Both go to the strangers' and readers' texts, to the weak and bored steps and to the shot step (step 9), which draws what "seen" says.
2. "hold": 0 to 1.5 seconds of silence after the line; a joke needs half a second, a hurt a whole one. estimate(), times(), windows() and every count reckon with it; at most 45 s in a film; comicfilm puts exactly that silence into the voice and into the clock (no second purchase of a voice for it). Test: the clock's next line starts later by the hold, within 0.03 s.
3. "who": "hero" for the hero's own spoken lines, empty for the narrator, else the person's name. comicfilm gives the hero the voice of his kind, never the narrator's.
4. "felt": "" or one of wonder, warm, suspense. A line with it counts like a joke, a hurt or a fact for the 12 second rule. No false marks are needed any more.
5. Joke kinds 5 (two things the hero started run into each other) and 6 (somebody who never speaks does it alone, only seen). Not all six must be used: at least four kinds, none over 40 per cent.
6. "tone" may be "sings". See how whatifs/storysound.py and storyvoice.py turn a tone into the voice's mark and add it there only if a tone unknown to them would be spoken as text; else leave those files alone. Say what a sung line sends.

B. THE SPINE (SPINE, read_spine, the strangers)
7. "scenes": 9 to 20 of them (was 9 to 12), each 15 to 50 s; from the third on at least two things the hero started run at once and get in each other's way.
8. New fields, each asked for and checked for being there: "first_again" (what the viewer sees in the FIRST picture when it returns in the middle that he could not know before), "choice" (what the hero could do that gives him everything, what he does instead, why what he gives up is his own), "ways_out" (the two or three ways a clever viewer would think of to get round the rule, and the picture in which each is shut, all before second 50).
9. "people": name, want, habit (one funny habit), voice (a key of storysound.CAST, read from the code, never a list of your own), and "moves" (the scene where the habit comes back and moves us). "thing" and "lack" go. comicfilm takes each person's voice from here, not from the order in which they first speak; two people never get the same voice while another of the same kind is free.
10. "carries": for each step that bit the hero in the first half, the scene in the last quarter where the same thing carries him. At least three of them.

C. THE WORDS (WORDS_ASK, words_step)
11. Each act gets the WHOLE act before it (say, who, seen) and the list of what is planted and not yet paid, not the last 8 lines. Mind the money stop: the size is counted before the call as today.
12. Never the same way twice running when the idea strikes: he says it, somebody else does it, or we only see it; the result comes within one line.
13. The hero says something aloud within 10 s, a second voice comes within 35 s, and no 40 s pass with the narrator alone.

D. THE COUNTS
14. A window with two lines marked hurt or felt is never weak for want of a joke (worst()). In the scene of the great choice and in one still scene of up to 60 s no joke is asked for, the 35 s of one place do not hold there, and the 9 s between new things become 15 s there. Mark such lines "still": true (at most two such runs in a film, one of them up to 60 s, the other up to 40 s).
15. The average of 20 s a place goes. Instead: at most 12 places in a film, each named the same way every time.
16. A true fact: none to two in the film, each with a source; none is no fault.
17. The weak step and the bored step are told: first ask which thing already running could get in the way here; a clash is better than a better sentence.
18. READER: "laughed", "felt", "wants" (wants to know what comes next), "bored", and "lost" (did not follow). A window with "wants" alone is good; "lost" counts as bored, with the reader's reason handed to the mend. The readers are also asked one question more: does any step break the ONE rule as you understood it, and where? What both name goes to the mend.

E. THE LAW (LONG_LAW.md), the same things in the writer's words
19. Point 3: each small step is caused by the one before (BUT, SO), never a list. Point 5: the bill comes at 40 to 55 per cent. Points 6 and 7: every step that bit him in the first half carries him in the last quarter. Point 10, 12, 14: as above. Point 2 agrees with 17. Point 19: the last picture is never broken: the hero's own situation sends us to the next film. New: the rule holds its maker too; the ways out are shut in pictures early; the great choice; the way out of the last trap keeps to the rule and is not a trick; one end, not five.
20. No order grows without need: the whole of what one call reads may be at most 1,500 letters longer than today, except for the act before.

TESTS: each point red on the base, green after; a made-up paper of 12 scenes with seen, hold, still, felt passes whole; the old form (a paper without the new fields) is still read, with a named soft fault for each missing one, so that nothing made before breaks; the price of a 600 second film with the longer orders is printed and stays under the stop of 450 with both looks and the good voice.

FILES: whatifs/comicwrite.py, whatifs/comicfilm.py (only: the voices of the people, the silence after a line, the hand-over of "seen"), whatifs/data/story/LONG_LAW.md, their test files, DUET/REPORT_JOB_82.md; storysound.py only under point 6. Never filmjudge.py, setjudge.py, setfilm.py, core.py, proving/, shim/. ASCII and LF only.
THE REPORT, at most 45 lines: each point with test red/green; the rupees step by step; the new SPINE and WORDS_ASK orders printed whole; what is not checked. Push after every letter A to E. Merge nothing.
