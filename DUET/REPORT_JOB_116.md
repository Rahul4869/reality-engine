# Report job 116 part A: the end of a Short out of a film gives a reason, never a label (branch duet/job116-ends-wip, from duet/job109-teaser 150858f1 + DUET/FILMTEASER_116.patch, 7b2cfe8)

WHAT A VIEWER GAINS: a Short out of a film no longer ends on a label (FULL FILM: and the channel's name). Its question stays open to the last picture, and under it a smaller row
points at the one thing a viewer can tap, the Related video: "THE ANSWER IS ONE TAP DOWN" / "ONE TAP DOWN: WHAT HAPPENS", by turns, each with a drawn arrow down. Where the
narrator's sentence is said, a fact of what happens next ("then", at most 5 words) stands over the pointer. The lonely channel learns which last row sends people on and which brings subscribers.

1. No label (whatifs/filmteaser.py:27-28 POINTERS, :451 _arrow, :458 _letters, :525 ending, :534 words_line, :543 turns). ASK_TAKES is gone: the question stands from the teaser's
   first picture to its last. The arrow is an ASS drawing ({\p1}m ... {\p0}) in the letters' own colour and edge; no emoji, no font symbol.
   RED: 3 failed (FULL FILM: FAR KETTLES stood; no FT.POINTERS). GREEN: tests/test_filmteaser_116.py point-1 tests pass.
2. "then" (:42 LOOK_SYS asks for it with the invented example THEN THE DRAWING MOVED., :268 then_of, plan keeps t["then"]). The same program checks as `question`: every name and thing
   in the film's first four fifths, not the title, not said in this Short, not another Short's, packaging.ad_risk. Only where a narrator line is said and no question stands; none = the pointer alone.
   RED: 12 failed (no then_of, no then field). GREEN: all pass.
3. True or not there (:503 places, :511 last_row, :517 end_of; core.py:2506 cell RELATED_LINK_SURE). YouTube lets no program set a Short's Related video (notify.py "linkpack",
   truth.py: "set by hand"), so the cell says a person sets it; ships TRUE. release.py sends ONE master file byte for byte to YouTube, Instagram and Facebook while Meta is connected
   (publish.meta_ready). So: pointer only when the teaser exists (plan already requires true_now: film public) AND RELATED_LINK_SURE AND the file goes to YouTube alone.
   Else YouTube alone: "SUBSCRIBE." over the then; one file for all: the words true on all - the question to the last picture, or the then alone, no pointer, no SUBSCRIBE/FOLLOW.
   No then and no question: nothing stands (a bare SUBSCRIBE. is a label). RED: 3 failed (no cell, no places/last_row). GREEN: all pass.
   NOTE: while Instagram and Facebook are connected, the pointer never shows (the job's own rule for one file). "FOLLOW." exists in code but needs a file that goes to Meta alone.
4. Learning (:124 LEARN_EACH, :128 end_reading, :151 better_pointer, :159 went_line, :490 pointer_turn). Turns now keep ;tease_end=p1|p2|sub|follow|(empty). end_reading gives per last
   row of 1,000 views: went on (held "went", else went() from the film's SHORTS_CONTENT_LINKS) and subscribed (subscribersGained IS stored per Short: tab Lifetime, column days, 6th number).
   After 6 read Shorts of each pointer the one that sends more on (subscribers break a tie) gets two turns of three, never three in a row. RED: 2 failed. GREEN: all pass.
5. Placement (:476 READ_640 = 11 px capitals at 360 x 640, :479 read_px). Rows stack UP from the old foot row 1285 (pointer lowest), centred inside EDGE 164: tested by burning the rows
   with libass and reading the ink: right of 918 and below 1536 nothing; capitals read with shortab.text_height on the 360 x 640 picture. A row that would be set smaller than a phone reads
   breaks into two rows (pointers at a fixed break), three if needed. RED: 3 failed (the pointer at 64 with Anton's measured ratio 0.485 = 10.3 px). GREEN: all pass.

TESTS (this machine has no cv2, soundfile, time_machine, dill; nothing installed): ALL runs used throwaway stubs in /tmp/stubs_a (soundfile a small wave+numpy stand-in). They must be
repeated with the real packages. tests/test_filmteaser_116.py 30 passed; tests/test_filmteaser_1jan.py 27 of 28 - test_the_whole_way_of_a_scene_short_... fails the SAME way on the base
(its file "did not pass", a cv2 stub). Changed 1jan tests only where they pinned FULL FILM, ASK_TAKES or the old turns end, and set META_ON FALSE where they test the pointer.
plan_guard: RED on ONE fault that is on the base too: filmteaser.went_line is used by no production code (the weekly mail never calls it; wiring it is outside this job's files).
Side files (gen_docs' tests, docs_current, standards, decided, v111_enforce, job40_linkpack, k27_reach; 467 tests): 36 failed AFTER and the SAME 36 on the base (cv2 stub, the went_line fault); none new.
gen_docs: docs/CURRENT unchanged (SYSTEM.md lists no cells); docs/MONTH_MONEY.md changed by itself on this machine (not ours, not committed).

COST A FILM: no new call, no picture, clip or voice. The one cheap look already paid reads about 100 more input tokens and may write one more short field (same LOOK_TOKENS cap).
CELLS: RELATED_LINK_SURE = TRUE (new; standards.json line; reason in decided_no_trace.json because decided.json is full). Set FALSE if nobody sets the Related video in Studio.
NOT PROVEN WITHOUT A REAL FILM: that the look writes a good "then"; that people tap the Related video; the pointer on screen with the real Anton font (tested with this machine's font
and with Anton's recorded ratio); that the rows never meet the narrator's captions (they stand over them, as job 109's row did); that the film's open question at the top (scenemend,
last 1.8 s) and the teaser's question together do not crowd the end; went_line reaching the owner (unwired, above).
