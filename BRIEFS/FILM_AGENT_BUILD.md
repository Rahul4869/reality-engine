# FILM_AGENT_BUILD (23 Dec 07:11 IST, help desk 3): who builds what of FILM_AGENT.md. Read that ruling first; this file wins where they differ.
CORRECTION to its part 4, last line: the clip model's own filter is OFF (it needs a gated download; the model's licence, read at its source, has no clause on it). In its place, before EVERY clip: packaging.ad_risk on the words of the order, and the stills look on the picture. The runner does both inside clips(); the agent cannot skip them.

## THREE BUILDERS, NO FILE SHARED
| who | branch | owns | does not touch |
|---|---|---|---|
| A, the loop | desk/filmagent-23dec (from desk/feltk-23dec) | whatifs/filmagent.py, whatifs/data/film_handbook.md, tests/test_filmagent_*.py | filmtools.py, calibrate.yml, core.py, cloud_*.py |
| K, the tools and the mode | desk/feltk-23dec | whatifs/filmtools.py, the mode "filmagent" in calibrate.yml, the cells in core.py, the quicksand script, the fall-back chain | filmagent.py, cloud_*.py |
| M, the machines | desk/feltm-23dec | cloud_pictures.py, cloud_motion.py, freemotion.py | the rest |
K JOINS: takes in A and M when their reports stand, runs all their tests together, then the mode is ready for its start.

## THE SEAM (frozen; a change of it is told to the other two in this file)
filmtools.TOOLS = a dict: name -> {"schema": JSON schema of its arguments, "say": one line for the agent, "fn": fn(job, **args)}.
fn returns a plain dict: {"ok": bool, "usd": float (the machine's own bill of this ask, 0 for code), "files": [paths inside the work folder], "note": at most 300 characters}. It never raises for a bad order: ok False and why.
job = an object with .wd (work folder), .script (the approved script and its facts, data only), .left_usd (what the film's machine stop still has), .topic.
Names: pictures, edit, clips, sharpen, sheet, measure, mark, fall, rise, dark, dye, black_clock, shake, crop, strain, layer, caption, sound, join.
The LOOP owns by itself: shell, ledger, save, finish, the stops, what the agent still sees, the call to Claude.
MONEY: the two stops are cells: FILM_AGENT_API_USD 9.0, FELT_FILM_USD 4.0 in the proof. FILM_AGENT_ON ships FALSE.

## TWO JOBS IN THE RUN, not one
1. The agent's job: the Anthropic key and the Modal token in the RUNNER's environment only; no YouTube, no Sheet, no Drive credential; contents: read.
2. A second job with the Sheet and Drive credentials and WITHOUT the agent: takes the finished file and the ledger, writes the money rows, runs every gate, sends the film to the private Drive folder.
Between them: the ledger with numbers and codes, and the film file, kept off the public artifacts (the repository is public: the Modal volume, or an artifact encrypted with a key both jobs hold as a secret; K says which and why).

## THE REFERENCE FILM (added 23 Dec 07:21 IST)
The owner said of the ice film today: "the ICE movie was good". It is the first WHOLE film he calls good, made by one agent alone. So:
- A: the handbook names it as the form to match: 30 s; one ordeal, one place, one man; the hands as the clock; each shot the next worse moment; one look inside; the worst pain near the end; silence before the first hit; real breath; the end runs into the first shot.
- A: the proof film is counted beside it, shot for shot, not only against the bar.
- K: THE SECOND JOB IS ALSO A DOOR. It takes a finished film with its ledger, whoever made it: the ice film goes through the same gates (stills look, film judge, likeness, slop, facts, felt lock, costguard, the private Drive folder) as a film of the agent. No gate is skipped or softened for it; a gate that cannot judge it says so by name. Give the door its own mode, "filmdoor", with a stand-in test.
- TOPIC FACTS read on YouTube today: Zack D. Films' Short on falling through ice has 64.9M views (31 s, June 2024); on quicksand 20M (Zack D. Films) and 34.9M in six weeks (SixEqualsThree, November 2026). But about twenty small channels posted "What if you fell through the ice" in the last ten days, most at 200 to 5,600 views: the topic alone does not carry a film.


## ADDED 23 Dec 07:56 IST: two small tools for PART K (after the first film's road stands, not before)
1. look(file, from, to, crop, frames): stills of ONE moment and ONE part of a take or of the film, as large as the model reads them; the sheets show the whole only. Why: taking the close look away cost an editing agent 16 of 59 points in a published test (VIVID, MIT: github.com/yuwenhan07/VIVID, media.py; idea and shape, about 11% more tokens). Seconds and crop come back in the note, so that the agent can name what it saw.
2. check(picture, order): before a clip is asked from a picture, ONE fresh look by Sonnet with the question of BRIEFS/EYE_EXAM_evidence_question.txt: evidence per fault, then yes, no or cannot tell. It is a FLAG, never a gate: in our own exam it caught 15 of 19 faulted pictures and wrongly flagged 3 of 15 good ones; on CLIPS it caught 0 of 5, so it is not offered for clips. The agent looks at the named place and writes keep or remake. Only the pictures that go on to a clip (about 12 a film, about Rs 1.5 each), inside the USD 9.
For the handbook: the agent's own "finished" proves nothing (in a published count 95% of failing edits were called a success by their maker); agents cut less often than human editors.

## ADDED 23 Dec 09:10 IST, by the help desk: REPORT_FELTK.md is read (4eee94a8); five orders for PART K, in this order
1. Apply DUET/FILMAGENT_GUARD.diff now, as its own commit. Its first builder has finished: filmagent.py, the handbook and their tests are yours from here.
2. The author name in the nine commits is no fault: the same name with GitHub's no-reply address stands on main 1,387 times. Leave the history alone.
3. A VOICE FOR THE AGENT'S FILM. The film the owner liked spoke; this one cannot, and that is why three gates say "cannot judge". Build the step, OFF by default:
   - calibrate.yml, mode filmagent: one more input "voice" (choice: no, yes; default no). "no" = exactly today's film.
   - "yes": the job film_before makes ONE take of the topic's lines on the pipeline's own voice road (the cell SHORT_VOICE_D and its stand-ins, their own money line and stop; no new caller of the voice service), after every other question of why_not has said yes, booked like every voice. The agent's job still holds no voice key.
   - The take and the seconds of each word reach the agent's job sealed as your package is, never as a plain artifact. The agent may not change it; its seconds set the cuts (handbook, section 8); join lays it at least 5 dB over the rest and lights the captions word by word as a Short's are.
   - film.json then says voice true and carries the timeline, so that short_type, short_bed and short_sound really judge. A voice that cannot be made = "NOT BEGUN: voice", before any machine is asked.
   - The report says what one take costs in rupees, by costguard's own line. Nobody starts "yes" before the owner has agreed to that sum.
4. FIVE LINES FOR THE HANDBOOK, short, in its own style (two readers saw these faults on the pictures of the ice film):
   - Frost, hair, skin and hand colour agree from shot to shot: hold a new clip beside the last frame before it is used. (White-haired, then dark and pink-handed, then white again.)
   - Words that name a way out need a picture that shows it. ("Then roll away" stood over a man still in the water.)
   - Breath, fog and frost never lie over clothes: they turned a jumper into bare skin.
   - A word of doing needs the doing: under "gasp" the mouth works; one held scream reads as a still.
   - The first frame shows the whole man and the danger, bright and sharp. Boots on dark ice with a small clock lost clearly.
5. THE ORDER OF A REAL RUN in your report: add the exact inputs typed in the form for the machines' pass and for the agent's film, and what each prints when it is refused.
Limits as before: no real machine, model or voice is called by you, no run of calibrate.yml, nothing on main. When the wide run and these are done: push, and put "FELTK CLOSED", the head and the test count at the top of the report.

## ADDED 23 Dec 09:35 IST: order 6, THE MEASURE
The ice film was made a third time, and it held the owner to its last second: the first film of this build that did. The handbook's description of it is of the FIRST version; bring it up to this one, in as few lines as now:
- Its 17 pieces, by the second: 0.0 he falls through bright ice, whole man seen from outside; 1.3 the dark water comes up; 1.93 the first hit, his own hands under the ice; 4.07 his face under water; 6.6 he bursts out; 8.1 the gasps, close, the mouth shutting and opening; 10.5 he pulls and the edge snaps; 13.6 the look inside, 2 s; 15.6 frost, one hand close, the fingers open; 20.1 the sleeve freezes to the ice; 22.8 he strains, it holds; 23.7 he kicks, flat; 24.8 he rolls away from the hole; 25.5 out, the dead hands; 26.9 the blood comes back into one hand; 28.1 the scream, the loudest moment; 29.6 he stands up, the ice breaks: the first shot again.
- WORDS ON THE FIRST FRAME, against the handbook's "no title": five or six words, a promise of the worst thing to come, gone by 1.9 s. The top Shorts of the niche do the same. Never the topic's name alone.
- What a viewer should DO stands on the screen in a second colour, two to five words, each over the picture that shows it done.
- What was mended between the first and the third version, so do it right the first time: a dark first frame of boots; plaster and rubber hands; a cloud over the mouth; hair that changed colour; the way out told and not shown.
A film of yours is laid beside this list before you call it finished: where is it weaker, and can code or one clip mend it?
Never write a line of that film's voice or captions into the repo: it is not published.

## ADDED 23 Dec 09:45 IST: order 7, WHERE THE MEASURE STILL LOSES AGAINST THE BEST
A fresh judge set the ice film beside three Shorts it watched the same hour (Zack D. Films, ice, 64.9M views; SixEqualsThree, quicksand, 34.9M; Zack D. Films, skyscraper, 6.6M): close behind, not as good. Its first second is stronger than all three; it loses where a stranger without sound cannot tell WHERE he is. Four rules for the handbook, short; the first is a MUST for the quicksand film:
1. THE SIDE VIEW. By second 2 to 3 one shot from the side, the ground (or ice, or water) cut open: the surface and what lies under it in one picture, his whole body in it, how deep he is. Come back to the same view each time his state changes: stuck, the sand packs, water runs in, one leg free. Both top quicksand and ice Shorts stand on this view. Order it as a picture first (a clean cut through wet sand, daylight above the line, his legs below it), then clips from it.
2. ONE PLACE, ONE LANDMARK, the same in every shot (one rock, one groyne, the line of the sea), so that no cut feels like another beach. The hole and the ground keep their shape and colour.
3. EVERY SHOT CHANGES something: height, place or the state of his body. The same man at the same size with the same open mouth twice in a row = one of them goes. A scream is used once near the start and once at the worst moment, not all through. A clock that has reached its end leaves the picture.
4. WORDS KEEP ONE HEIGHT, low, clear of the lowest fifth where YouTube lays its own words; anything else on the screen points at the thing it names. Never three texts at once.

## ADDED 23 Dec 09:50 IST: order 8, TWELVE FILMS A MONTH, AND THE FIRST RUN SOONER
1. THE FIRST REAL RUN IS PULLED FORWARD. Close orders 1 to 7 first, before any more wide test runs: the handbook lines and the guard are short work. Write "FELTK CLOSED" with the head on top of DUET/REPORT_FELTK.md the moment they are in and their own tests are green; the wide run may go on after that word.
2. The machines' pass (mode felt_machines) can run before that: say in the report, in one line, whether anything still stands in its way besides the two Modal secrets.
3. THE CHEAPER HAND. A month's money holds 12 films only with the hand at half the price. Make sure the run can be started twice on the SAME script, once with each value of FILM_AGENT_MODEL, and that everything after the script is made anew: an input of the workflow for the hand, the dear one as shipped. The look at the joined draft (EYE) stays with the dear one in both: a cell of its own.
4. The report of a run shows, side by side for two runs: calls, tokens a call, USD of the hand, USD of the eye, USD of the machines, minutes, clips asked and kept.
5. Not now: no third hand, no new tools.

## ADDED 23 Dec 09:50 IST: order 9, WHAT PART M LEFT FOR YOU (desk/feltm-23dec fd1b61f9; you have the rest at FILMRUN 9)
1. TAKE TWO THINGS, by file and not by a whole merge: whatifs/freemotion.py (the mend `_interrupt`: on Windows a hanging client is ended; the online job is unchanged) and its four loosened tests (FELTM 11). Compare first: nothing of yours in those files may be lost.
2. THE EDIT'S PRICE. An edit that reads two pictures takes 68 s, not 44 (measured). With 8 edits of 3 tries each, the counted start passes its share and the third try is lost. As shipped: ONE picture an edit (44 s, and the man stays); two only when the agent says why, counted at 68.5 s. Say in the report that kinds.json holds these figures.
3. THE TAKES on the private volume are emptied by nothing. Not now; one line under "open" in the report, so that it is not lost.
4. The month's room: the meter stood at USD 19.42 at 09:39 IST, our stop is 25. The machines' pass and ONE film of 4.00 fit; a second film does not fit before 1 January. So the quicksand run is the only one of December on these machines: start it only when orders 1 to 7 are in.

## ADDED 23 Dec 10:00 IST: order 10, two lines for the handbook (seen in the ice film's frames by help desk 4)
1. WORDS KEEP ONE HEIGHT from the first to the last second, clear of the clock and of the face. In the ice film they jump from the middle to just under the clock at 20.2 s and to the bottom at 23 s. The code that draws them holds the height, not the agent's eye: one number a film; if a face or the clock is in the way in any shot, another height for the WHOLE film.
2. THE MAN CHANGES IN VIEW, NEVER AT A CUT. At 13.7 s his hair is dark and wet, in the next shot white with frost. A change of his state (frost, mud, blood drained, water height) is seen growing in one shot, or stands half-way in the shot between. For quicksand: how deep he is and how wet he is, shot by shot, as a column of the state table.

## ADDED 23 Dec 10:20 IST: order 11, WHAT A FINISHED SHORT MAY COST
1. TARGET: Rs 750 for a finished Short, everything in it (hand, eye, machines, script, voice, gates); the month carries at most Rs 925 at 12 Shorts. A target for the way it works, never a gate: no film is made worse for it, and no stop is moved by it.
2. THE BILL IS WHAT THE HAND WRITES (your own table: USD 4.26 at 3,000 tokens a turn, 8.69 at 7,500). So the first cheaper hand is the SAME model writing less. The workflow's input for the hand (order 8, point 3) gets three choices: opus with effort high (as shipped), opus with effort medium, sonnet with effort high. The EYE stays opus in all three.
3. In the handbook, one line on writing: orders and verdicts in short lines, no plan told twice, no picture described that is only kept.
4. The run's report splits the hand's bill into four: written tokens, new pictures read, new text read, read again from the cache; and gives the five dearest turns with what they were for. That table decides the next cut.
5. Nothing here delays the first run: point 2 needs only the input; the first run stays opus, effort high.

## ADDED 23 Dec 10:20 IST: order 12, THE FORM CHANGES. THIS WINS OVER EVERY EARLIER LINE ON FORM (order 6's 17 pieces by the second, "each shot the next worse moment", the clock)
WHY: strangers were shown the ice film: "average, overkill on visuals, little motion and continuity". Beside Zack D. Films' ice Short (64 million) both are true. His: about 5 long moves in 30 s, the whole man small in one wide place, he travels, never a close face, one small line of words. Ours: 16 pieces, a man from the waist up who goes nowhere, screaming from 4 s, and on the screen at once a clock, big words, a frost frame, a neon body and shake. Our picture changes as much as his; but the camera and the cuts move, not the man.
THE HANDBOOK SAYS NOW:
1. ONE JOURNEY. The film is one man going through one place: he stands, goes in, sinks, is held, turns, gets out, lies safe. A stranger without sound can say at every second where he is and which way he is going.
2. FIVE TO EIGHT LONG MOVES of 3 to 6 seconds, not 16 pieces. A long move = a clip and the clips that go on from its last frames (97 + 57 + 57 frames; the follower starts on the parent's last five). A cut only where the place or the side changes; after a cut he is where he was, facing the same way, as deep, as wet.
3. THE WHOLE BODY, in its place, in at least two thirds of the film. For quicksand: the ground cut open from the side, he and the sand line both seen, as the home view. At most two close views (hands, face), none before 5 s.
4. ONE THING ON THE SCREEN AT A TIME. The picture and one small line of words at one height. No clock, no label, no frame of frost or mud, no glow. A number stands on the screen only in place of the words.
5. THE CAMERA goes with him, slowly round, in or out. Shake: at the one hit, 0.3 s at most, once or twice a film.
6. THE FACE opens slowly: afraid, straining, one cry at the worst moment, relief. One cry a film.
7. The look inside only if the body itself turns to glass in the same picture (ZACK_D_WATCHED: same man, same pose); no drawn body under a photo head. For quicksand the cut-open ground IS the inside view: no body view needed.
WHAT STAYS from ice film 3: one ordeal that gets worse, true facts, "you", silence before the hit, real breath, the end that runs into the start.
CHECKS the runner makes on the shot list before a machine is asked: at most 8 moves; each names where he is, which way he faces and how deep; at least two thirds say "whole body"; else the hand writes it again.
MONEY: fewer pictures and fewer pieces to look at; report what it saves. NOT PROVEN: a chain of three clips keeps the man and the place. So the first ask of clips is ONE chain (the fall and the sinking, about 9 s); the hand looks at it before it asks for the rest; if the man changes in it, moves of two clips.

## ADDED 23 Dec, order 13: ORDER 12 WAS TOO STRICT. THIS WINS OVER ITS POINTS 2, 3 AND ITS CHECKS; its points 1, 4, 5, 6, 7 stand
WHY: order 12 rested on ONE film. Two more were watched as films (stills every 0.5 to 0.75 s, no sound, nothing kept): "What If Time Stopped For 5 Seconds" (T2IXHs8UKd0, 46 s, 16.5 million) and the first 42 s of "What If You Absorbed 1% of the Sun's Power?" (pmpFqIqFAwA). Both change the picture about every 2 s, as our ice film does, and the first shows faces close. So MANY PICTURES IS NOT THE FAULT. What both have and ours had not:
- HE ACTS AND THE WORLD ANSWERS, in nearly every picture: he lifts his hand in the black and does not see it; pushes the air and it holds; steps and cannot; pushes one raindrop and it stays. In ours he is only suffering.
- ONE PLACE THAT COMES BACK: the same street, tree and clock at 0, 8, 12 and 41 s, the same clothes. A cut then feels like one film. (The second film changes places; there the same jacket and the growing glow carry it.)
- ONE SIGN THAT GROWS or holds: the street clock; the glow on him.
- A CLEAN SCREEN: one small line of words at one height; a big number in two places only.
- A SMALL FACE: puzzled, looking, straining. No scream in what was seen.
THE HANDBOOK SAYS NOW, in place of points 2 and 3 of order 12:
2. SIX TO SIXTEEN PICTURES in 30 s, the hand chooses beat by beat: a LONG MOVE (3 to 6 s) where the body travels (the fall, the sinking, getting out), a SHORT PICTURE (about 2 s) where one fact is shown. None under 1.5 s but the hit. Two neighbours never show the same view with the same act.
3. EACH PICTURE IS ONE ACT AND ITS ANSWER. The shot list has two columns: HE DOES / THE SAND ANSWERS (pulls one foot up / the other goes deeper; presses his hands down / they go in; leans back and spreads / his legs come up). True facts only. A picture in which he only stands and suffers is cut.
3a. THE HOME VIEW: the same wide side view, ground cut open, with the one landmark, comes back at least three times, each time with the sand higher on him. The sand line on his body (shin, knee, waist, chest) is the one sign that grows; no clock.
3b. The whole man in at least half of the film. A close view only where it shows the act (foot, hand, mouth at the surface); a face alone at most twice.
CHECKS on the shot list before a machine is asked: 6 to 16 pictures; each names act, answer, place, side he faces, depth; the home view at least three times with the depth rising; whole body in at least half; else the hand writes it again.
MONEY AND RISK: short pictures are what the machines have already done, so the film no longer hangs on the chain of clips. The one chain (the fall and the sinking, about 9 s) is still asked first; if the man changes in it, that beat is told in short pictures from the home view. No stop is moved.
