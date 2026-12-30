REPORT JOB 73 - the comic check (whatifs/comiccheck.py). Branch duet/job73-comiccheck from 4b3928b9. No pull request (the job says so), nothing merged.
Tests: tests/test_comiccheck.py, 35 tests, WI_FAKE=1, offline, no key, nothing paid. Red = the new tests on a git-archive copy of the commit before.
PART 1 code on the film - 01e6c2a6. Red: 14/14 (no module). Green: 14/14. Planted, each found: length 64 s outside 540-840 (bound injected for the clean film);
  1280x720; bars (scale+pad); frozen 1.6 s (1.5 s is not flagged); silent 1.3 s (0.7 s is not); 9 picture changes in a minute; still 3.2 s of 64 (4 stills
  of 0.8 s, none frozen); black 3.5 s; loudness -20 dB; peak +14 dB; missed line 3; a row's sound never placed (and one placed after the end); words 24 px high,
  words at contrast 1.7:1, words in the lowest fifth, words of the row not on the picture; neighbours with the same kind and crop (comicshots.check).
  Unreadable file, missing record, wrong hash, record without rows/clock: each "void", never "pass". The clean 64 s film: no fault.
PART 2 sameness - fdcd6024. Red 6/6, green 6/6: engine within 3, palette within 4, opening/ending within 2 (and one film further back is fine), words
  by similarity.check (100 per cent caught, other words not), frames by lookalike.check (same film caught, another not), inside the film the three
  comicshots.check sameness faults - called, not copied (a test swaps CS.check and greps that no 0.35 is in comiccheck.py).
PART 3 two looks - fc43ae11. Red 7/7, green 7/7, faked answers: both asked only after clean code; page = one sheet of 24 stills (2880x1080); a broken still
  fails at its second and the whole film is then not bought; a named second fails there; an answer that only praises adds nothing; unreadable answers void;
  no money = void before any look; room for the page but not the film = void after the page; default roads = models.ask_vision and models.ask_video.
  Prompts ask only what is broken and where; a test greps them for good/best/score/rate/like/enjoy/funny.
  RUPEES by the code's prices here (fake model rows, so the higher Flash/Pro prices): the page at most Rs 46.13 (Flash, Pro, Flash, each with its full
  thinking room), the whole film at most Rs 39.35 at 600 s, Rs 44.96 at 840 s. So at most about Rs 91 a film; the usual bill is far lower (not measured).
PART 4 mending - 0300cad6. Red 3/5 (2 passed before: a pure mapping test, and "void leaves the round" which nothing wrote yet), green 5/5. Mends:
  {"scene": first row of the scene}, {"line": n}, {"place": name}, {"picture": i}. Specials "checks" gets "mend 1", then "mend 2", then "final".
  Every judged row's checks ends "NOT CHECKED: is it funny, is it felt, voice by ear, a title already taken" (+ "words inside a drawn picture",
  "the running numbers of a count" when the film has them).
PART 5 setjudge branch - 48e828d3. Red 1/2 (version test was green before, as it must be), green 2/2. format "comic" -> comiccheck.verdict(row, path),
  before ready(); a joined row and a set row as before; setjudge.version() is still 98210e8ceb9c.
EXTRA - af1df621 (red 1, green 1): Job 74's branch (comicfilm.py) calls comiccheck.verdict(rec, path) with the full record, before its Specials row
  exists. verdict now takes that too (the record as given, the film must be at hand); the rounds are then its maker's to count (it keeps ROUNDS = 2).
CHOICES WHERE THE JOB IS SILENT (the safer way): length, size, bars, loudness, peak and "no sound" have no mend among the four kinds: such a fail is final at
  once, no mend asked. Look (b) runs only when look (a) found nothing (no money on a film already failed). Black uses qc's own blackdetect (2.5 s).
  The panel's trembling ink line (4 per cent of each side) is left out when stillness is measured. Text is found by matching the row's own words, drawn
  with drawn.font at 52 sizes (and leaning -4..4 degrees for word and sign), against the frame: under a match of 0.7 = "cannot be read by code".
  alike(row, last, path=None): frames are compared only when the film's file is given; alike is not called inside verdict (the job lists it apart).
  None of the thresholds is calibrated on a real comic film: they are the job's numbers or mine, named in the file.
NOT CHECKED by anything here: is it funny, is it felt, voice by ear, a title already taken; words inside a model's drawn picture; the counting numbers.
OTHER TESTS (819 tests of 20 neighbouring files: set judge, joined films, comic files, docs, imports, module scans): 812 green, 7 red, and the same 7
  are red at 4b3928b9 (run there too): 4 in test_docs_current (SYSTEM.md already stale at comicfig.py; tools/paper_rows.py docstring), test_alarms_24dec
  (cv2 has no CascadeClassifier in the headless package), 2 in test_v82. Red because of the new module: none new; test_docs_current will also want
  comiccheck.py's line - docs/CURRENT is generated (python tools/gen_docs.py at the merge step), never hand-edited, so not done here.
OVERLAP: job 72 changes comicshots.check (kind "picture" and more): comiccheck calls it, so it follows. Job 74 calls comiccheck.verdict (see EXTRA).
  Job 75 does not call it. No file of another job was written. Whole suite (12,662 tests) not run: about an hour per 800 here.
LEFT FOR THE OWNER: regenerate docs at merge; a real comic film to see the thresholds against; a real paid look to learn the usual price.
