REPORT JOB 77 (25 Dec 2026). Branch duet/job77-small from a58f1e8a. Model Opus. No pull request (the job says so); nothing merged. Offline, WI_FAKE=1, no key, no paid call, no new package.
Red = the new test run on a git-archive copy of the commit before; green = on the commit. Known faults are tests that pass while the fault stands and turn red when it is
mended (a strict xfail in effect: the proof's serial runner takes no xfail mark, tests/test_v12_floor.py; changed so in 1885670a).

PART 1 (L58), pictures drawn free outside - a3b24ec2. tests/test_freepics.py: red 9 failed (no module) -> green 9 passed.
- whatifs/freepics.py: place <story> makes ONE empty free_<story>.zip in Drive (found by name = nothing made). take <story> reads its newest version; only paid_<shot>.png,
  sheet_<ID>.png and first.png are taken (any other name stays), each must open whole and stand upright at 9:16, then the film's own look (storypics._eyed). Whole ones are
  kept as ahead() keeps them: back() first, _note_paid, save(): back.json and the row of kind paid stand as after a stopped film. Picture 1 waits as first.png/json
  (frame_zero finds it) and as picture 1 (paid() needs it for the shots "like" it). Never orders a picture; a kept one is never overwritten.
- Money: a door before every look call (a second look and one more try too): Cost_Log of the story (role story_look) or calls x storyrun.look_inr, the higher; a call that
  would pass Rs 60 is not made and its picture is not kept. The stop is the story's over all its takes. A second take pays nothing.
- Safer ways: ANY fault leaves a picture out (no second try exists); a sheet is checked whole and upright only, never looked at; a look with no answer ends the take.
- For the desk (not my files). special.yml, "Make and post the reel", after the "sound " line:
  elif [ "$SPECIAL_KIND" = "short" ] && [ "${SPECIAL_REHEARSE#free }" != "$SPECIAL_REHEARSE" ]; then python -m whatifs.cli freepics "${SPECIAL_REHEARSE#free }"
  cli.py, beside "remix":
  elif cmd == "freepics":                                          # JOB 77 part 1 (special.yml: rehearse = "free place <story>" | "free take <story>")
      what, _, story = (sys.argv[2] if len(sys.argv) > 2 else "").partition(" ")
      if what not in ("place", "take") or not story.replace("-", "").isalnum() or len(story) > 60: print("refused: freepics needs place or take and one story id"); return
      from whatifs import freepics as FP; r_ = (FP.place if what == "place" else FP.take)(story); flush_log(); print(json.dumps(r_, default=str))
  tools/repair.py PROTECTED: add "whatifs/freepics.py" (it pays for looks; test_job63_repairs asks it, beside storyclear.py that is missing at a58f1e8a already).
- What a person does: 1. Start special.yml by hand, kind short, rehearse "free place <story id>": free_<story id>.zip appears in the pipeline's Drive folder.
  2. In Drive on that file: Manage versions, Upload new version: one zip with paid_<shot>.png (9:16), sheet_<ID>.png per new person, first.png = picture 1.
  3. Start it again with rehearse "free take <story id>": its line says what was kept, what was left out and why. The film then pays clips and voices only.

PART 2, the mail-only key stays alive - 2e73e332. tests/test_mailkey.py: red 1 failed + 8 errors -> green 9 passed.
- caretaker.mail_key_alive(), first in clock_check: once in 7 days ONE refresh of G_REFRESH_MAIL at the token address with core.google_form; no mail. New cell at the end of
  core.DEFAULTS: MAIL_KEY_KEPT = "<ok|refused|failed> <day>" (the day only; no money cap). 400 invalid_grant = ONE card (in the words of the sign-in renew text, step 5),
  closed by the next ok. Network fault, 5xx or any other answer = failed, tried at the next run, no card (safer way: an unknown 4xx makes no card). No key = nothing.
- No key, token or Google answer text in a log, card, error text or cell (test). test_second_channel_key.py and test_codex1_24dec.py green.

PART 3 (C3) - 42e93245, 1885670a. tests/test_dashwish.py: texts test red -> green; road test green before and after; 1 known break.
- MEND already said dashboard. Changed only the six do-texts that still said "your panel" (STOPS upload_check_unread and no topic; _doors: Run the full check, Approve,
  the GitHub key, more money). None said WhatsApp. The test reads every do-text of STOPS and _doors from the code (ast).
- The road with fakes, green: dash._input (the box) -> desk.take -> weigh -> touches.plan -> idea card with Build it (made at touches.py:122, not wa.py:552-566: wa.chat is not
  on this road) -> dash.route tap -> notify.answer -> wa._idea_answer -> builds.request_build (his very words) -> builds.build_ready -> the Merge card.
- BREAK: a wish typed as a QUESTION goes to wa.chat, but touches.py:85 (desk.py:523 with the read-back off) keeps only its reply [0]: the SPEC line is lost, no Build it card.

PART 4 (C10, free half), tests only - b4398e99, 1885670a. tests/test_maker_gone.py: 7 passed on the commit before and after. No code changed.
- Picture maker 404: sellers.buy asks once more of the newest on Google's list (_next_picture), ONE card (_new_maker), booked at the kind's bound (sellers.usd); a whole bought
  film is drawn inside its own stop. None on the list: nothing billed, no card. First clip maker gone: the second makes every clip, one maker a film, inside the stop.
- FAULT, not mended: storypics.py:1221 runs over() only when the clips came from an EARLIER try; a first clip maker that dies in the middle of a fresh film leaves it Held at
  storypics.py:1224. Never two makers (test); the next try is whole by the second alone (test), but the clips the first one brought are paid for nothing.

NEIGHBOURS (220 test files that read these modules, the cells, the docs or the guards, each run alone)
- Red here AND on a58f1e8a: alone_film_25dec 1, alarms_24dec 1, job63_repairs 1, judge_here 1, monthcount_24dec 1, onepr_g 1, remix_24dec 5, story_run 1, v12_b0b 1,
  v12_b10 1, v12_floor 1 (the same tests; my files are not named in v12_floor's list).
- Red only here: docs_current 2 and v12_b10 test_the_unpacked_package_stands_alone: docs/CURRENT/SYSTEM.md needs its generated line for freepics.py: run tools/gen_docs.py at the join.
- Plan Guard green. My lines LF and ASCII (core.py has 10 non-ASCII lines at a58f1e8a, none of mine). The whole suite was not run (about 870 files; too slow here).
- Not checked: no real Drive (a new version of a file the pipeline made, read with its own key), no real Google token address, no seller; cv2 here has no CascadeClassifier.
