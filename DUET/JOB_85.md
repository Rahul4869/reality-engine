Job 85 follows Job 84 in the same Task, on the same branch (duet/job84-stagepaper), with the same rules and the same money stop. Commit and push after each letter.

WHY: a comic film goes public without a person looking at it, so code finds its faults first (whatifs/comiccheck.py). Its limits were made for loose drawings that stand on a flat picture. A film of the stage moves in every frame, its camera turns through a room, its people breathe. The old limits would call good films broken and let dead figures pass. A record says which drawer made it: rec["drawer"] == "stage" (Job 84); without that word every limit is as today, byte for byte.

FOR A FILM OF THE STAGE:
1. CUTS come from the paper (the starts of the rows on the clock), never from how much of the picture changed: a fast turn is no cut. The rule stays: 17 a minute at least, no shot over 4.5 seconds. And the paper is proven by the picture: at each such start the frame before and after differ (CUT_SHARE of the pixels or more); where they do not, the row was not drawn: a fault.
2. FROZEN: nothing changes for over 0.8 seconds (today 1.5), and still time in all at most 3 per cent as today. An insert (kind "insert") may stand still for its whole length.
3. A DEAD FIGURE behind a moving camera: the drawer writes in each scene's note, for the middle of each shot with people, how much of the picture changes from one frame to the next while the camera is held: rec["life"] = {"row": share}. Under 0.002 of the pixels: a fault ("nobody moves in row 12"). No note for a row with people: "not checked", said as that, never a pass in silence.
4. THE TREMBLING LINE at the picture's edge is not there: EDGE is 0 for these films.
5. BLACK OR EMPTY PICTURES: the drawing engine can die and hand out black frames. Any frame whose mean brightness is under 6 of 255, or which has one single colour over 97 per cent of it, outside an insert and outside the last second of the film: a fault that names the scene; its mend draws that scene again (free).
6. STRONG COLOUR: over the film's frames the median frame has LAB chroma over 35 on at least 22 per cent and a mean chroma of at least 20: else a soft fault (a note, it holds nothing).
7. THE CAMERA: more than one shot in four with a move other than still, two shots side by side with the same view and size, 20 seconds without an insert, fewer than half of the shots near: soft faults, by stagewrite's own counts (call them, do not write them twice).
8. FACE AND HANDS IN THE PICTURE: the drawer writes rec["inside"] = {"row": {"person": share of head and working hand inside the frame}} for the middle of each shot; under 0.9 for the person the camera is on: a fault. No note: not checked.
9. THE WORDS on inserts are read as today (read_words); the font and the sizes come from the insert's note rec["texts"] = {"row": {"text", "px"}} if it is there.
10. comicshots.check has a sister for the stage's rows, stagewrite.faults (Job 84): comiccheck calls that one for these films.
All else stays: length, sound, silences, loudness, the two looks and their price.

TESTS, tests/test_stagecheck.py, small films made in the test by ffmpeg and numpy (grey boxes will do, under 10 seconds each): each point red first; a camera that turns fast over a room is no cut; a standing figure behind a moving camera is found by its note; a film with six black frames is found and the right scene is named; the old test file of comiccheck unchanged and green.
FILES: whatifs/comiccheck.py, tests/test_stagecheck.py, DUET/REPORT_JOB_85.md, docs/CURRENT by tools/gen_docs.py. Nothing else; never filmjudge.py, proving/, shim/. ASCII and LF only.
THE REPORT, at most 25 lines: each point with its test red and green, what of the notes (life, inside, texts) the drawer must write and in which form, what is not checked. Push. Then end.
