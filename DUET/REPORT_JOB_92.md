# Report, job 92: Shorts with a story of their own, moved without our own machine

Branch duet/job92-own-shorts. It starts from duet/job97-ring-finish (night rule of 1 Jan 01:35 IST), so it carries jobs 89, 91, 95 and 97. No pull request (same rule).
Step 0: DUET/K64.patch applied as it stood (git apply, clean), in a commit of its own.
Money: none spent tonight. OWN_SHORTS_ON ships FALSE and OWN_SHORTS_INR_MONTH ships 0: nothing of it can buy anything until both are set.

## What changed (whatifs/ownshort.py unless named)
1. The mover. Cell OWN_SHORTS_MOVER (new, 'heygen'); :51 mover(). With 'heygen' every whole view of the Short is moved by ONE clip of kind clip_heygen_768_5s
   (:18), bought through the sellers' door (sellers.buy: the money door, its Cost_Log row on the Short's own id, the kind's bound at today's price) by
   :545 heygen_move, judged by our own clip look (paintalive.read + paintalive.look, :512), and laid as the machine's clips are (paintalive.lay).
   The month's machine is neither asked nor counted (may_begin :144 asks it only for 'machine'; price_lines counts 8 HeyGen clips of 5 s instead). 'machine' = the patch.
2. Its own money. Cell OWN_SHORTS_INR_MONTH (new, 0). :58, :64: the own Shorts' rupees this month (ids OS..., what is out too). may_begin refuses with 0, and when
   one more would pass the line; the patch's own stop a Short (1.4 x its price, all its paid calls together), the month's stop and the films still to come stay above it.
3. A proof before the first one. :524 prove: while cell OWN_SHORTS_PROOF (new, empty) is empty, two HeyGen clips of the Short's first painted scene are bought and
   judged by the same clip look; both pass = the cell holds the day; one refused (or not bought) = OWN_SHORTS_ON is put FALSE and ONE card (kind own_proof) says why.
4. Ending. The law of the patch keeps its own whole ending; :579 end_line puts ONE line on screen for the channel at the very end (its name, CHANNEL_NAME) for
   END_LINE_S seconds, through scenecut.captions' small words. No teaser of any film.
- Stories first from the shelf. :267..:316: whatifs/data/story/first/*.json (23 stories) come before any new story is paid: take-back, repair, double, the-reply
  first, then the rest by name; each ONCE (its name on the made record); one whose title stands POSTED on tab Specials, or in SHELF_PUBLIC, is left out (SHELF_PUBLIC
  is empty: nothing in the repository records one as posted); one whose idea a planned long film has (paper or waiting idea, by its own words) waits for another month.
  retell: ONE writer call, 30 to 40 seconds, at most 8 scenes, the present painted look, the old look's running jokes left out.
- SECONDS stays (22, 40); the money of a Short is counted for eight clips of five seconds.
- FIRST_OK goes (:17 FIRST_WAIT_H = 48, :629): the very first own Short, all its checks passed, waits 48 hours for a look (specials._await_review: his silence posts it,
  with TWO_SCREENS_ON as every checked video); every later one goes the ordinary road of a checked Short and waits for nobody.

## Red and green
- tests/test_job92_own.py: the cells' values; money 0 buys nothing; HeyGen counts 8 clips and never the machine; an own Short from story to post with no
  machine call (paintalive.phone and the machine's dollars raise if touched), every clip on its own id, under its stop; the films' plan the same with the switch on and
  off; the end line; the shelf's order, once each, never beside a planned film, one already public left out; a retelling of 30 to 40 s in one call; a refused proof
  puts the switch off with its card. All new code: red before (the functions did not exist), green after - see the end for the run.
- tests/test_k64_31dec.py (the patch's own): its setup keeps the machine road and a money line (OWN_SHORTS_MOVER machine, OWN_SHORTS_INR_MONTH 100000) and
  leaves the shelf out; "the first three wait" became "only the very first waits 48 hours".

## What it costs a film
Nothing: a film and its Shorts are counted first, and an own Short buys from its own line only. One own Short is priced at its price_lines (8 HeyGen clips at the
kind's bound USD 0.175 each, the writer, the judge, the director, its voices, its sheets and their looks, the viewer); the proof adds two clips once.

## Settings cells
OWN_SHORTS_MOVER heygen, OWN_SHORTS_INR_MONTH 0 (set a rupee line to let any be bought), OWN_SHORTS_PROOF empty; OWN_SHORTS_ON FALSE and OWN_SHORTS_MONTH 8 as the patch.

## What is NOT proven without a real film
- No real HeyGen clip was bought: its look, its five seconds and its upright shape are the stand-in's.
- The clip look's judgement of HeyGen clips (the same look, on a real answer) and the retold shelf stories' quality are unseen.
- That a 30-40 s retelling of each shelf story keeps it whole in 8 scenes: only the length is checked by code.

## Neighbours and whole suite
Whole suite: started on this machine (WI_FAKE=1) and stopped at 5% after 38 minutes, every test that ran green. At this pace it needs about 12 hours,
past the night's last hour, so the rest is NOT proven here.
Three tests fail on this machine and fail the same on main (the drawn letters, this machine's fonts): test_clickrules_26dec (2), test_proof_27dec (1).
Free rehearsal: GREEN on job 92's branch (0d3d8ad, which holds jobs 89 to 92). Plan Guard: GREEN. gen_docs: no change left.
