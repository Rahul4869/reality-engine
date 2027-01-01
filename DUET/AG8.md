# AG8: uploading goes back to the program by itself, in three steps, and back to a person by itself when the reach drops

Base: branch `desk/minimum-2jan` of this public repository (fetch it fresh). You write ONE patch file, `AG8.patch`, made with `git diff` against that branch. You push nothing and open no pull request.

## Why
A new channel has earned no trust yet. So a person puts up the first films. Once YouTube really shows them to strangers, the program may take the work over, carefully, without the owner having to remember or switch anything; and if the reach drops, it gives the work back at once. Nothing may ever go up behind his back before trust is earned.

## Read first
`whatifs/handback.py` (whole), the cells PROGRAM_UPLOADS_ON, POST_BY_HAND_ON, POST_BY_HAND_STATE, LONG_BY_HAND, LONG_BY_HAND_STATE in `whatifs/core.py`, every caller (`git grep "HB\."`), `publish.py` near line 595 (ByHand), `publicdoor.py` (record_hand, hand_in), `comicfilm.py` near 4485 and 4709-4860, `release.by_phone`, and their tests.

## The faults of today's rule
1. A middle of ZERO passes: `SHARE * v >= base` is true for 0 >= 0. A channel nobody is shown would hand uploading back to the program. This must become impossible, for Shorts and for long films.
2. The way back to a person is looked at once only, and for long films never.
3. PROGRAM_UPLOADS_ON FALSE stops the whole rule, so nothing ever goes back by itself.

## To build
The cell PROGRAM_UPLOADS_ON reads three words: `FALSE` = by a person for ever; `TRUE` = by the program now (as today); `EARNED` = the steps below. It ships `EARNED`. With no figures, `EARNED` behaves exactly as `FALSE`: the lowest door in `publish.py` still refuses.
Shorts and long films each have their own step; the rule is the same.

STEP 1, a person. The program uploads nothing. It moves on only when TEN Shorts (for Shorts) or FOUR long films (for long films) that a person put up have their figures AND the newest of them are steady: each of the last three Shorts, or the last two long films, was shown to strangers, and the middle of the last five Shorts is at least 300 views in the first three whole days, the middle of the four long films at least 100 in the first seven. Count only YouTube's own spreading (Shorts: source SHORTS; long films: the home page, suggested videos and search; never the channel page, outside links or direct views; take the source names tab Lifetime already stores). No figure = no step. Each number is one constant with this reason beside it: these are the adviser's numbers the owner decided to follow.
STEP 2, private draft. The program uploads the next film as PRIVATE, with title, description, cover, captions and audience setting filled in, and the owner's card holds ONE link to that video's page in YouTube Studio and ONE sentence: what to press and at which hour. Nobody but he makes it public; if he does not, it stays private and he is reminded once a day, never more. After THREE such films that reach a third or more of the middle kept from step 1, it moves on. If two of them in a row stay under it: back to step 1.
STEP 3, the program uploads and publishes at its hour. This is watched for good, not once: when the middle of its newest THREE films is under a third of the middle kept from step 1, or YouTube refuses an upload, sends a strike, or removes a film, it goes back to step 1 by itself, and may try again after 30 days.
Every move: one plain line to the owner through the door `_tell` already uses, saying what he saw, what changes, and what he has to press from now on ("nothing" in step 3). At most one line a move.

## Limits
- Old values in the two STATE cells must still be read: mode "trial" counts as step 2, "program" as step 3, all else step 1.
- The hour after which the pipeline puts a waiting film up itself (POST_BY_HAND_H, HAND_OWN_H) stays 0 in steps 1 and 2.
- No new network call, no new model call, no new tab. Nothing in `proving/` or `shim/` is changed. Files LF, ASCII. Remove what the new rule replaces; the file should not grow by more than about 60 lines.
- Tests first, red without your change and green with it: (a) zeros never move a step; (b) nine Shorts or three long films do not, and ten with an unseen newest one do not; (c) ten steady Shorts do, four steady long films do, each for its own kind only; (d) a draft is uploaded private and never made public by the program; (e) step 3 falls back on a drop, on a strike and on a refusal; (f) FALSE refuses whatever the state says; (g) old states are read. Mend the near tests that describe the old rule; name each. Run only the near tests, never the whole suite.

## Hand over
`AG8.patch` and at most twelve lines: what you built, which tests ran with their result, which old tests changed and why, what you are not sure of.
