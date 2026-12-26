JOB 74 REPORT: the comic film's own road (whatifs/comicfilm.py). Branch duet/job74-comicfilm from duet/comic-base 4b3928b9. No pull request (the job says so), no merge, no workflow started, no key, no paid call.
Every test runs WI_FAKE=1, offline. Red = the new test run against the commit before its part (a git-archive copy for part 5).

PARTS
1. Cells, 245a7d86: COMIC_ON FALSE, COMIC_FILM_MAX_INR 450, COMIC_PICTURES_MOST 14, COMIC_FILMS_MONTH 12, right after the SET_ cells; no money cell changed. 1 test: red, then green.
   Its note first held the word that tests/test_rehearse_22dec.py allows only in its own files; 14e6898a takes it out (that test was red from 245a7d86 to 14e6898a).
2. The order, e263ec61: oldest waiting idea (its paper is written first, then the idea says "taken") -> comicwrite.run (its work folder kept before each of its paid calls and when it stops)
   -> voices in pieces of 50 s, each piece kept, joined, 540 to 840 s or held before any picture -> the clock -> pictures (each place and each "picture" row, most seconds on screen first, at most
   COMIC_PICTURES_MOST, the wide seller with the library's own figures as example pictures, each kept at once) -> comicshots.film, 4 scenes at a time, each new scene file kept -> the bed (music of the
   palette's mood, each row's recording), shortab.mix, the lines missed measured -> comiccheck, its mends (a scene, a line, a place or a picture alone; two rounds) -> 2 covers, title, chapters
   -> comic.json kept as "rec", the short record (kind comicrec), the Specials row (kind setfilm, format comic) -> the door's judge -> the send. 5 tests: red (no module), then green.
   a5dff5d6: tests/test_m9_public_door.py (only the judge writes a pass) was red on my first way (comicfilm recorded its own pass). Now our comiccheck is the film's own check and its mends, and the
   pass is written only by publicdoor.sweep (its judge: for format comic, job 73's branch of setjudge.verdict), asked by comicfilm inside the film's money; a no there is told once, by the door.
3. Money, d7353186. Before every paid call: spent + open Orders_Out rows of this film + the most this call can cost + the steps still to come (usual prices) + the looks still to come (at their
   most: the door's one look, and our own check, "the second look") <= the smaller of the film's own price at its most and COMIC_FILM_MAX_INR. No room: cheaper voice (ElevenLabs turbo), then no step 8, then no second look, then held. The month: at most
   COMIC_FILMS_MONTH papers begun; governor.film_holds at each job, governor.extras_allowed at each call (no room there = it waits 24 h). A paid call in flight when a job dies: the paper says so
   first; a picture is then left out (its place drawn flat), a voice piece, a writing call or a look holds the film. SENDING before an upload; a start that finds it holds the film with one card;
   only a quota hold (no request sent) sets it back. The paper is closed before the send and before a given-up film's card; a judged film is not judged again. 11 tests: red, then green.
4. Who starts it, 14e6898a: setfilm.due and setfilm.run each ask comicfilm first (one branch each); start() also starts with COMIC_ON TRUE; setfilm.unsent() never takes a comic row.
   Paused: nothing, except by hand: LONG_ALONE beginning "comic" with the start by hand (special --kind set --rehearse, as the workflow already runs it) makes one film, up PRIVATE.
   setplan.alone() gives None for "comic", "comic 450", "comic-kettle 300" (tested; it logs one warning that it found no such paper). special.yml unchanged.
   4 tests: 3 red then green; the one for COMIC_ON FALSE and SET_ON FALSE was green before and after (a guard: every old path as it was).
5. The whole road, 36b09e77: a real drawn and mixed 30 s film (comicshots.film, shortab.mix) whose verdict is pass; killed after every step in turn (20 kills) it finishes and pays each thing once
   (red before: a kept film was drawn and kept again, so the killed runs never ended); prices 1, 2, 4 and 8 times today's, every maker booking its most: never over Rs 450. 6 tests (2 red first).
Tests: tests/test_comicfilm.py, 28 green. On a5dff5d6: test_set_film 22 green; test_rehearse_22dec, test_job61_doors, test_m0_samples, test_ow24_cells, test_m9_public_door 174 green;
test_alonelong_25dec 23 green and 3 red (the "look" first pictures), the same 3 red on 4b3928b9.
Outside tests, the 121 files that read the whole code base, run in four parts: in parts 1 and 3, 27 red tests, every one red on 4b3928b9 too (v12_inside, v12_motion, v12_layman, v12_afb_bowner,
v12_drawn, v12_drawn_b, v12_floor_report, v12_u1fix_218, v82, audit_15dec_partc, alarms_24dec: cv2 has no CascadeClassifier in this workspace); test_m9_public_door was red because of the new
module and is green since a5dff5d6. Parts 2 and 4 ran out of their 55 minutes before naming theirs (31 red seen, not compared with the base): not checked.

RUPEES OF ONE FILM by the code's prices (USD_INR 117, today's cells)
- Usual, 690 s: Rs 413 (script 189 as comicwrite counts it, voices v4 97, 14 pictures 98, one look 29). With the three cuts: Rs 351.
- Highest (the film's own price, every call at its stop, four looks): Rs 1,254, so COMIC_FILM_MAX_INR 450 is the stop.
- The plan before the script, at 840 s and two looks at their most: Rs 600 (cheaper voice 541, no step 8 527, no second look 429). So AT TODAY'S PRICES EVERY FILM STARTS WITH ALL THREE
  CUTS: no check of its own, so no mend; the door's judge is its one look and its no gives the film up. Your choice: keep it, or raise COMIC_FILM_MAX_INR to about 600 to keep v4 and one mend round.

JOBS A FILM TAKES: script about 30 min, voices 15, 14 pictures about 15, drawing about 6 min for 11 minutes on 4 processors (job 70's figure), sound and check about 20: one or two
jobs of 90 minutes when nothing waits; at most 12 (JOBS_MOST), each kill counts as one.

FAKED AND NOT CHECKED
- comiccheck (job 73), the "picture" rows and layered places (job 72): stood in inside the tests, imported inside functions. Each place is bought as ONE flat picture, never far/mid/near.
- comicwrite.run, storyvoice.speak, sellers.buy and the uploads are stood in. The bridge to storyvoice (one beat a line; voices MAN, WOMAN, HE, SHE given in the order people first
  speak, never by a guess at who they are) was not run against the real voices.
- Missed lines are measured by loudness (12 dB under its own voice, or silent), nobody listens. Covers: laid by code on the most used place's picture (no paid cover), Pillow's own font.
- "The next film" link: the first line of the words under a film links the next comic film only when a newer one is up already; an older film's words are not edited later.
- A private upload by hand does not write publicdoor.record_sent (setfilm.send_private does). comiccheck.alike is not asked (no step of this job names it).
- Safer ways where the text is silent: a void verdict waits for the next job (the door's too); the row on Specials is written only after our own check passed; "two rounds" = two mend rounds.
- The door's tick may judge the row before comicfilm asks; a void there and later tries are paid by the door, outside this film's stop.
- QUEUE_RULES' merge of main and tools/gen_docs.py come before "ABOUT TO MERGE", and there is no pull request: not done, docs/CURRENT not regenerated.
- The cheaper voice and step 8 left out work by swapping, for that call only, looks.voice_pick and comicwrite.Purse.call in memory; neither file is changed.

WHAT PUBLICDOOR STILL SAYS THAT IS MADE FOR A SET: its judge's no on a comic film sends "The long film of a set is finished and stays private: its check found a fault in it. Its Shorts
stand as they are." (_set_failed); a no about its sound calls setfilm.again, which mends nothing for a comic row; a film lost after the door's days is held as a set's. may_go_public says nothing of sets.
OVERLAP: jobs 72, 73, 75 own comicshots, comiccheck and comicidea; this job wrote none of their files.
