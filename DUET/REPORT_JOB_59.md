REPORT JOB 59 (23 Dec 2026, branch duet/job59-stories from desk/feltk-23dec 7408f7c, Opus). The story writer is in; no pull request, as the job says.
COMMITS: f697024 shape + misses() + write() + next_story() + tests; 1c2bf19 twelve stories; this report. Red before: whatifs/filmstory.py did not exist (import error); green after.
FILES: whatifs/filmstory.py, whatifs/data/film_stories.json, tests/test_filmstory.py (32 tests, green), this file. Nothing else touched.
LINES FOR filmrun.py (the other session's file), in topic(), after its first line:
    if not t:                                                                   # JOB 59: the stories the writer wrote
        from whatifs import filmstory as FST
        t = next((x for x in FST.stories() if x["id"] == name and not FST.misses(x)), None)
  and, for a film the agent picks itself, where the name is read (before/agent): if name == "next": name = (FST.next_story(done)["story"] or {}).get("id") or "".
  `done` = the story ids already made: filmrun records none today, so that column is the other session's choice. These lines also turn the plan guard green (see below).
MONEY LINE USED: whatifs/filmstory.py:195 ask(ROLE...) with ROLE "short_writer", the role of the ordeal's own writer (shorts2.py:1071 and :1103); its line is costguard.py:407
  ("writing", text:short_writer) in WRITE_ROLES (costguard.py:100); its stop models.py:951 (governor.monthly_cap_reached), asked first at filmstory.py:174 so a spent month makes no call.
  No new stop, none raised, no model name typed. The line still counts n_var + 1 writer calls a Short: a written story adds up to 2 calls (plus 1-2 fact looks) that the estimate does not count.
SHAPE (state is a number 0 to 100): misses() checks 10-13 beats, 70-90 words, each line at most 12 words and no word over 12 letters, first line at most 10 words with the sign above 0,
  "you" in at least 3 lines, does/answers/view/state in every beat, no two neighbours with the same does and view, home at least 3 times rising, one cry at most, no blood/gore/brand/second person,
  no death in the end, one affliction (kinds.found), at least 3 facts each with source and https link, every number spoken found in a fact. Quicksand with the four keys (in the test) passes.
WRITER: write(premise, ep) asks once, gives the misses back once, then gives up with a reason; a passing story is looked up by shortfacts.look, once more by SF.SECOND when nobody could look (as filmrun._facts).
  Tests with a scripted stand-in: good at once, mended at the second try, bad twice = no story, a broken or nonsense answer = no story, money used up = no call, a source that refuses = no story.
DOOR: next_story(done, premise=None) gives the best kept story not in done that still passes misses(), else write(premise), else None. Best = the views the job text gives each premise.
TWELVE STORIES (title / first line):
  What If You Sink In A Grain Silo? / The corn under you starts to flow.  (OSHA fact sheet)
  What If You Get Stuck Floating In Space? / You push off the wall too softly. And you stop.  (Upworthy quoting Chris Hadfield; Space.com)
  What If You Get Caught In An Avalanche? / The slope cracks, and the snow takes you.  (Utah Avalanche Center)
  What If Your Tongue Gets Stuck To A Frozen Pole? / One touch, and your tongue is frozen to the pole.  (Live Science)
  What If You Stand At The Edge Of A Volcano? / The rim crumbles under you. You slide into a hollow.  (USGS)
  What If Your Elevator Falls? / A bang above you. The floor drops.  (Live Science)
  What If Your Car Sinks Into A Lake? / Your car is in the lake. It floats, for now.  (NPR quoting Dworkin, Giesbrecht)
  What If You Dive Too Deep? / One breath, and you dive down the rope.  (NOAA; SSI)
  What If You Fall From A Plane With No Parachute? / The door opens, and you fall out. No parachute.  (KCUR; Indiana Public Media; Wikipedia)
  What If The Air Had No Oxygen For 5 Seconds? / The oxygen is gone from the air. Right now.  (US Chemical Safety Board)
  What If Lightning Is About To Strike You? / Thunder. And you are on top of a bare hill.  (National Weather Service)
  What If Your Parachute Opens In A Thundercloud? / You jump into a storm cloud. Your parachute opens.  (Wikipedia on William Rankin; NOAA NSSL)
  Every source was opened in this job; a claim I could not open was left out (the NWS myths page would not load: no line says tires or trees).
TESTS: tests/test_filmstory.py 32 green. versions before and after, the same: filmjudge 6c6385c10ac3, stillsproof 08c469298573, topicgate fd6dc0647683.
  Whole suite in 4 parts side by side (6520 tests): 1374 red here, 1368 red on the base 7408f7c run alone (mostly the missing packages below; not mended).
  The 6 new reds share one cause, next_story has no caller yet: test_v12_cadence, test_v12_cutdowns, test_v12_ladder, test_patch2_runs, test_docs_current (2).
NOT CHECKED: 129 test files did not collect (cv2 112, soundfile 10, time_machine 7). The safer way: I installed nothing the repo lists, as no message of his here said yes to it;
  so most files that name filmrun, ordeal or shortfacts did not run (test_filmrun ran: its money case is red on the base too, not mended).
  The plan guard is RED on this branch only for filmstory.py:next_story (no caller): the filmrun lines above give it its caller.
  fakes.py has no reply for the fake key "film_story" (not my file): offline, write() through the real models.ask gives no story and no crash (run here). The views per premise are the job text's, not counted by me.
  docs/CURRENT was not regenerated (not my files). Non-number claims are checked by shortfacts in write(), not by misses(), which reads numbers only. No model call was paid.
