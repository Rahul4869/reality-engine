# REPORT JOB 71: the comic writer (whatifs/comicwrite.py)
Branch duet/job71-comicwrite from 9ab6a8e1 (as the job names; desk/setjoin-25dec is 3 commits further). No pull request, nothing merged, no paid call.
Files: whatifs/comicwrite.py, tests/test_comicwrite.py, whatifs/data/story/LONG_LAW.md (added only), this report. Nothing else touched.
Red = the new tests run on a git-archive copy of the commit before; green = on the commit itself (WI_FAKE=1, offline).

PARTS
1. 2be39598 counts(lines, clock, rows=()) and estimate(lines). Red: module missing. Green: 26 (one good set; one failing example for each count).
2. 7a988633 price(route, tokens) and Purse (the stop before each call). Red: the tests could not load (STEP_INR missing). Green: 43.
   f0aabead proof: a whole run whose every call costs its most is held before the stop (passed at once: it proves part 2, no code changed).
3. 8a42423d steps 2 to 8, write() and run(). Red: 13 failed. Green: 56.
4. e773cdb4 WORDS (word for word), rows_faults, stand_in, fill, steps 9 and 10. Red: 21 failed. Green: 75.
5. 56a3a4df LONG_LAW.md section THE ARC AND THE ENDS (19 numbered lines, the seven "- " rules untouched), ends(), chapters, NEXT_FILM.
   Red: 12 failed. Green: 87 + tests/test_sign_returns_25dec.py green (it still counts seven rules).
Now: tests/test_comicwrite.py 88 passed. The whole suite was too slow to finish here (no parallel runner); the 12 files that
scan every module or read the law: 261 passed, 1 failed (below).

MONEY (price() at today's cells: USD_INR 117; Opus 4/20, Sonnet 2/10, Gemini Pro 2/12 USD a million)
- One whole faked run, no mend needed: Rs 150.0 usual (spine 28, strangers 7, three acts 60, weak 14, readers 10, shot table 31).
  With every mend paid (4 mend 18 + strangers again 7, 8 bored 14, 10 reshoot 7): Rs 189 usual at most.
- The most those calls could cost, each with its max_tokens AND its thinking room full: Rs 476 (Rs 502 with the reshoot).
  That is over the Rs 265 that Rs 450 minus Rs 185 kept leaves, so the stop really works: at full ceilings the run is
  held at act 3 (Rs 229 counted). The thinking room is the big part: story_writer may think 16,000 tokens = Rs 37 a call.
  If real films are held there, the lever is the Settings cell THINK_CAPS (a story_writer entry); it is also the Shorts'
  writer, so that is the desk's call, not this job's (core.py not touched).
- usual = input + max_tokens full; most = usual + thinking room. max_tokens is sized from price() at call time.

ROLES: story_writer (route "script" -> opus, or fable when SCRIPT_MODEL says so; price follows), story_reader (sonnet),
gem_pro (Gemini Pro). models.ROUTES and CHAINS have no "gem_pro": models.ask would raise in chain_for. So the default ask
sends it as "board_gemini" (chain board_g = Gemini Pro alone), the same model price() reads. No model name in code.

CHOICES WHERE THE JOB IS SILENT (the safer way each time)
- A call is priced at the FIRST model of its chain; a fall-back to a dearer model is not counted in "most".
- After step 8 the lines must pass counts() and ends(): otherwise Held BEFORE the shot table is paid for.
- Strangers "tell the same rule and loss": each one's words against the other's and the spine's, a third of the telling
  words shared (storyshort.own). Crude: a true retelling in other words can fail it; one mend, then Held.
- Mend (step 4) only when a stranger would leave or they disagree; "what must you know next" goes along as a note.
- Step 6 picks the 3 to 6 windows with the most count faults, no joke, nothing new.
- Step 8 left out for money: a fact a reader called wrong goes; bored windows stay (said in "left").
- Counts added beyond the list: the voice must last 540 to 840 s; a greeting in the first 30 s; chapters 8 to 12 whose
  names share no telling word of the answer lines (beyond the title and names); NEXT_FILM in the last 12 s.
- rows_faults also refuses an unknown face, a place not in the lines, "at" outside 0..1, unsafe picture words.
- The table: one row a moment (the later one stays), opens at word 0, and code splits any shot over 4.5 s or a mean
  over 3.4 s (a copy with the next crop, camera snap). People = hero, dog, the speakers and the spine's people.

NOT CHECKED
- No faked answer says the words are good: the counts are counted, not the story's quality. No real model was asked.
- whatifs/fakes.py has no comic replies (not in this job's files): with no ask given, WI_FAKE runs end Held at the spine.
- Jobs 69 and 70: not read, not needed. Persons and poses are checked against the interface's lists, not against a
  library (comicfig.people(lib)); joining that check is for whoever joins the three jobs.
- No road calls run() yet (step 1 is a later job); no docs/CURRENT or ENFORCEMENT_MATRIX row (files not in this job).
- tools/plan_guard.py is RED on 9ab6a8e1 already (tools/paper_rows.py docstring), not from this job.
- ONE RED TEST, outside this job's files: tests/test_job63_repairs.py::test_every_file_that_pays_stands_on_the_list wants
  every file that calls models.ask in tools/repair.py PROTECTED. It is red on 9ab6a8e1 already (whatifs/storylife.py);
  comicwrite.py is now a second name. The fix: add "whatifs/comicwrite.py" (and "whatifs/storylife.py") to PROTECTED
  in tools/repair.py, line 34 - not done, the job allows only its four files.
