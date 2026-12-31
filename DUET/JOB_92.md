# Job 92: Shorts with a story of their own, moved without our own machine (branch duet/job92-own-shorts, from origin/main, STOP USD 100)

Rules: DUET/NIGHT_RULES.md. Start by applying DUET/K64.patch (git apply; it was made against origin/main of 31 December): whatifs/ownshort.py, cell OWN_SHORTS_ON default FALSE, OWN_SHORTS_MONTH.

WHY. Our own machine's month is used by the films and their Shorts. Rupees are left over. Shorts with a story of their own get their OWN money line and must never take a film's machine time or money.

WHAT.
1. THE MOVER. A cell OWN_SHORTS_MOVER, default 'heygen' = kind clip_heygen_768_5s, already in whatifs/samplekinds.py; 'machine' = as in the patch. With 'heygen' the machine dollars are neither asked nor counted. Read how that kind is asked and booked today; both prices stand in samplekinds.py.
2. ITS OWN MONEY. A cell OWN_SHORTS_INR_MONTH, default 0 = none may be bought, whatever the switch says. Each Short has one stop, all its paid calls together; the month's stop and the ceiling of the project stand above it as always. A film to come and its Shorts are always counted first.
3. A PROOF BEFORE THE FIRST ONE. Two test clips of one painted scene, judged by the same clip look as our own; if one is refused, the switch stays off and a card says why.
4. ENDING. Its own whole ending, then one line on screen for the channel. No teaser of a film it does not belong to.

PROVE. With fakes: an own Short from story to post with no machine call; month money 0 = nothing bought; a refused proof = off; the number of films in the month's plan is the same with the switch on and off.

ADDED 1 Jan 00:20 IST, from the list of everything built:
- STORIES FIRST FROM THE SHELF. whatifs/data/story/first/*.json holds 23 finished Short stories that no live road reads (the old stage road is off). Before a writer is paid for new ones, take these: take-back, repair, double and the-reply first, those already public left out (a small list in the file of the module says which). Each is retold ONCE by the writer for 30 to 40 seconds and at most 8 scenes in the present painted look; running jokes of the old look are left out. A story whose idea a planned long film has is not used in the same month.
- SECONDS stays (22, 40): the money of a Short is counted for eight clips of five seconds.
- The first own Short waits for the desk as in the patch; after it the rest go by themselves.

ADDED 1 Jan 01:28 IST: FIRST_OK goes. Nobody is there to say yes after 10 January. Only the very first own Short waits, at most 48 hours, for a look; with no answer and all its checks passed it goes out by the ordinary road. All later ones wait for nobody.
