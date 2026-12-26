You are a careful programmer working alone in this repository. Nobody can answer questions: decide, do it, finish within the time. Do not commit, do not push, do not touch .github. ASCII only, LF line ends. Do not reformat, rename or tidy anything else. Never weaken or delete a test. No outside library beyond what the repository uses, no picture or sound files, no names of real persons.
THE JOB: board row L199, THE PAINTED COVER, by the design below; its "Tests" section is what you must reach (all but the looking). Read whole first: whatifs/clickrules.py, tests/test_clickrules_26dec.py, whatifs/sellers.py (buy, refs, pic_google_wide), whatifs/samplekinds.py, how comicfilm.py calls the covers and stops for money (_pays), and whatifs/filmmodels.py (a maker that is away). Nothing is bought here: every test uses stand-ins, there is no key on this machine. The prompt is a template in one place, filled only from the script (never a real name). The cell COVER_PAINTED_ON goes into whatifs/core.py beside the other cover cells, and whatever list a repository test asks of a new cell or a new road (docs: run python tools/gen_docs.py at the end). The check asks a model that can see, by the same road the film check uses, one call a picture, its cost under the film id. A painted cover is kept once made: a job that dies and comes back never pays twice.

SEEN: covers drawn by the stage alone (desk/click-26dec) are readable but look flat and cheap beside the hits. The same two drawings, given to Nano Banana 3 as the model picture, came back at the FIRST try each with the same two people, the right words and the light of the hits (NOTES/SAMPLES_18DEC/COVERS_26DEC/COVERS_BEFORE_NOW.jpg). So: OUR STAGE DESIGNS, THE PICTURE MAKER PAINTS.

## The road (least change; everything exists)
1. clickrules.covers draws cover k as today and measures it (words at 168 x 94).
2. sellers.buy("pic_google_wide", words, ep, path, refs=[the drawn cover]) paints it: gemini-nano-banana-3, 16:9, 2K. Price read 26 Dec: USD 0.0504 a 2K picture (bound in samplekinds 0.06), about Rs 6; two covers and one second try at most Rs 21 a film, paid by the free Google credit (L198).
3. ONE LOOK of the check at the painted picture beside the drawn one: same people, clothes, sides? exactly the note's words, nothing else written? hands with five fingers? both feelings plain at 168 x 94? no visible maker's mark? A no: one second try with the fault named; still no, or the seller away: the DRAWN cover goes (1461, L193).
4. The first frame of the film must show the same moment (law 13 of CLICK).
5. Shorts: the same with 9:16.
Cell COVER_PAINTED_ON, TRUE. Money stop: _pays before each picture, as for places.

## The words that worked (fill the slots from the script; keep the order)
Make one picture, 16:9, from the attached drawing. It is the cover of our own cartoon film and it must win the click on a phone.
KEEP from the drawing: the same two people with the same faces, hair, skin, glasses and clothes; {A} on the left, {B} on the right; thick black ink outlines, flat cartoon colours. The yellow note with exactly these two lines in heavy black letters: {W1} / {W2}. No other writing anywhere.
MAKE BETTER: {place and hour}. Bigger faces, cropped close, both from the chest up, each head about half the height of the picture. {A's deed and pleased, sly face}. {B stopped in the middle of the deed, furious, a hand's breadth away}. {The danger or the prize, right behind or between them}. {ONE small thing hanging in the air or spilled}. Strong rim light on both: {warm light of the scene} against {cold light behind}. Background dark, a little out of focus, so that skin, note and {thing} jump forward. Rich shadows on faces and cloth, glossy highlights, clean and sharp at thumbnail size. No logo, no signature, no extra people in front.

## Tests (red, then green)

## Seen at phone size (12:05Z): the painted note came out SMALLER than the drawn one, its letters are too small on a phone
So the words say it plainly: "The note is at least a third of the picture's height and its letters are as big as in the drawing; no hand and no thumb covers a letter." And the measure of the drawn cover (letters 12 px high at 168 x 94) is run again on the painted one: under it = the second try. The background also a little brighter and more colourful than in the test: beside the hits ours is the darker one.

RUN: python -m pytest -q tests/test_paintedcover_27dec.py tests/test_clickrules_26dec.py tests/test_comicfilm.py tests/test_freecredit_26dec.py ; python tools/plan_guard.py
AT THE END say in at most 15 lines what you did, file by file, what each test proves, and what you are not sure of.
