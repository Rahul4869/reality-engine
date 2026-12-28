# read220: cold read of oc1/res220 parts 0-4 on wtoc18 (1f006da4). Nothing built, no tests run.
Line numbers = the file AFTER that one patch is applied to wtoc18 (copies in gb/rd220_tmp/pN). SURE = read in the called code; SUSPECTED = not proven.
Verdicts: pl125 = part-1 AFTER MENDS. pl126 = part-3 AFTER MENDS. pl121 = part-4 THROW AWAY.

## pl125 (retell)
part-0: THROW AWAY. SURE: write() calls RT.rettel(), retell.py defines retell(): AttributeError in every long film, also with the cell FALSE. judge_step uses an undefined name `sys` (NameError). Cell is RETTELL_ON (order: RETELL_ON). No test file, tests.txt "not found".
Take from part-0 into part-1: RELL_ASK's meaning of each of the seven fields (part-1's stranger is shown "who": ... with no meaning).

part-1: base. Skeleton right; live it can never mend anything.
SHAM
1. SURE retell.py:172-173,185: the mend's system is CW._system(CW.MEND) = "THE MEND. Two strangers read only the scenes of the spine... Answer ONLY with the whole mended spine" (comicwrite.py:1343). The prompt (retell.py:117-127) asks for no {"lines":...} form at all. read_mends then fails twice -> Held -> swallowed at comicwrite.py:1979 with no log. Money spent, lines unchanged. Tests pass because the fake returns the lines form.
2. SURE retell.py:163: the judge's SYSTEM is the stranger's own format (RETELL_ORDER) plus "You are a person whose second language this is"; the prompt asks for {"marks":...}. Two contrary orders; an obedient answer is unreadable -> whole step silently off.
3. SURE retell.py:181: after the mend, "still lost" = the stranger wrote exactly "GUESS". A wrong answer counts as understood; no judge. unclear lines are never re-checked.
4. SURE retell.py:135-138: a changed line whose words+seen differ over 15% is dropped silently; a line under 7 words cannot gain one word, so "say it outright in one short sentence" mostly cannot pass. Nothing counts or logs the drop.
5. SURE comicwrite.py:1983: record merged as spine["lost"], spine["unclear"], spine["lesson"], not spine["retell"]. comicwrite.learned() reads none of it: lesson road not wired.
JUDGE / STRANGER
6. SURE retell.py:61: truth "falls" = gives_up.what = what the HERO loses, not how the foe is beaten. retell.py:59: "foe" = people[1], whoever that is (mother, friend). retell.py:64: promise "" always; no truth for "how" and "wait" at all. Marks are against wrong or missing truth.
7. SURE (the order's own flaw) strangers read 60 s of a 10 minute film but are asked how the foe is beaten ("falls"): an honest stranger writes GUESS on every film -> lost -> a mend on every film that pushes the writer to put the ending into the opening. Do not ask "falls".
8. SURE retell.py:47: stranger gets "[seen: ...]" (the script's stage direction, which the order asked for; no picture exists yet, and the mend can satisfy him by writing into "seen" only) but NOT who speaks each line, which a viewer hears. No title, no maker's notes: good.
9. SURE a model judge can answer "right" to all 14 and nothing checks it. Rounds: one mend, one stranger, one unchecked mend; no loop.
10. SURE retell.py:47 numbers lines from 1, _mend_prompt gives the writer "i" from 0: unclear line numbers are off by one.
WHAT IT BREAKS
11. SURE comicwrite.py:1975-1995: retell runs AFTER the law repairs; ends/counts/FL.faults then judge the mended lines and raise NotReady: the film is shelved by its retelling (order: never held). _mend_applies takes the whole new line, so marks (moment, find, plant, dare) the writer did not echo are lost (saidseen_step:1866ff keeps them for this reason).
12. SURE (written ahead at half price) outer book.get("retell") comicwrite.py:1978 + retell_b and judge both role story_reader, n=0: same order file retell.story_reader.0.order.json (comicwrite.py:440 rule). The judge is handed stranger B's order and answer; fails; second ordered try.
13. SURE same cause: nothing is saved until the end; each BatchLater visit asks retell_a (Gemini, direct) again and pays again. Nested book.get double counts book.usual/top and leaves purse.at None.
14. SURE except (Held, Away) at 1979: an outage or money stop leaves nothing saved; a later visit of the same paper asks again and may change lines after shots/rooms were made from the old ones. SUSPECTED same for a half-written Book with shots/stage kept, and for a waiting paper met by _relaw with no line change.
MONEY (code's own figures, MONTH_MONEY / Purse.call, asked before each, against had+most+keep<=stop)
15. Clear opening: 3 calls, Rs 3 usual (at most 24.57+20.59+20.59). Lost: +mend 18 (most 55.44) +retell_c 1 (24.57) +mend2 18 (55.44): about Rs 40 usual, about Rs 200 at most. The two mends are booked as "mend" (one call line), so the film's price holds Rs 4 only. Order: under Rs 4, each under its own step name: both missed. SUSPECTED: the extra Rs 36 pushes a painted film (about Rs 438 of 450) into its stop.
16. SURE costguard.py:557 lists every STEP_INR key: the four retell steps are priced with RETELL_ON FALSE too.
OTHER ORDER POINTS
17. SURE the exception "who he is" is nowhere stated (filmlaws, LONG_LAW, paintplan just drop the clause); comicwrite.py:1335 still says Wrong: "who the god is". part-0 states the exception; use its words.
18. Tests walk write() only with COMIC_DRAWER cutout. Older comicwrite tests stay green because an unreadable {} is swallowed.

## pl126 (cause seen)
part-2: THROW AWAY. All SURE.
- paintplan.py:989 cause_faults only in shot_faults (no-clock road); the painted film asks with the clock (paintfilm.py:626, 988). And it reads shot "say/seen/text", which _read_shots does not keep: it can never fire. No prompt tells the planner anything; "carries"-only layers are refused by _check_layer_tables.
- paintplan.py:990 power_faults gets the rows list as "plan": always [].
- paintplan.py:288 expects demanded of every figure that does NOT speak, cell never read, planner never told, _norm_sheets drops it: first sheets ask of every painted film refused (paid again; failing twice = fallback to stage).
- paintbuy.py:846 name check only `if look is not None`; live look is None (comicfilm.py:1981). If it ran: cell never read, all sheet kinds, prompt SAYS the name then asks without it, every word of the name must come back (:687), second miss = sheet not ready.
Take from part-2 into part-3: the compare + ONE repaint in sheet_ready (part-3 has none), rewritten as mend B below.

part-3: base.
19. SURE paintplan.py:1060-1080 with :1122ff: in the clock road hit t is FILM seconds (_hits_faults requires t0..t1), poses "when" and change "at" are SHOT seconds; `when >= hit_t - 0.08` is false for every shot after the first seconds. So a deed shot that obeys the new instruction fails "target must change", is mended, fails again and becomes the SAFE still shot (paintplan._shots_clock). The feature removes the climax picture. The new test uses t0 = 0 and shot_faults-like dicts, never the clock road.
20. SURE paintbuy.py:702,726,638-640: "called" is asked, never compared with anything: no repaint. _points_sheet cleans only ans["fields"], so a top level "called" is not even kept. A judge that changes nothing.
21. SURE paintfilm.py:289: paper rows carry "climax" only (no strike, moment, order, throw, spell), paintplan.py:227: the rule fires on about one line a film plus shots that volunteer "carries". Order: every deed TO somebody, the first always: missed.
22. SURE paintplan.py:141 with :491 and :99: every sheet gets the film's power_look; by owner "of" they are "different uses" of one colour -> "colours do not contrast" (no foe) or "changes between uses" (with foe) on every powered film; reaches the mend when a film is one part or on the no-clock road: a paid mend that cannot succeed.
23. SURE paintplan.py:2360-2397: letters drawn only for words already ALL CAPITALS in the row's say (a spoken "stop" never; "TV", "OK" yes), over the top of the whole shot, not inside a wave, with paintmove.letter not the loud lettering.
24. SURE each use carrying the same sheet is not checked (only per-shot power_look dicts the shot writer is never asked for); part-2 checked sheet ids. paintfilm.py:783 painted["power_look"] stored, never read.
25. SURE paintplan.py:565 orders "the film has one power_look" for every film; order: no power, no field.
26. SURE paintplan.py:38-55 non-ordinary = a word list without wind, winter, frost, fire, sea, sun, death: the order's own case (a being named after a force of nature) slips unless the word is listed; expects not checked to stand in the text (they are appended to the order at :1944, which is fine).
27. SURE tests/conftest.py:73-74 switches the cell OFF for 27 old painted test files (realwalk, paintfilm among them): the live default TRUE is not walked to a finished film. Order: they stay green.
28. SUSPECTED the sheets planner is never told to paint a field for what flies (word, wave, stone, shadow); the shot writer can only name sheet fields; no field = fault or safe plan.
Money: no new call ("called" rides on the points look). More paid mends and re-asks (19, 22). Half made: stored shots are kept; missing shots asked again under the rule.

## pl121 (three years): part-4 THROW AWAY, order again. All SURE unless marked.
29. manage.py:2717-2721: the block sits AFTER `if not MONTHLY_BRIEF_ON: return` (default FALSE): neither monthly part ever runs. And it calls callbacks.monthly(): no such name (NameError, swallowed) - comebacks would never run even with the brief on.
30. END_DATE_REPAIRS, the "repair bot's list", is read by nothing. All of parts 1 and 3 end in a cell nobody opens.
31. enddates.py:40: endoflife.date/api/python.json is a JSON ARRAY with "cycle"/"eol" (fetched and checked today: 3.11 eol 2027-10-31); code wants a dict: no Python end date ever, and table() overwrites the stored one. Images and actions always end "". Fake in the test is a dict.
32. enddates.py:104: `left in DAYS` = exactly 180/90/30 on a monthly run: almost never.
33. newest.yml:21-23: `cat; exit $?` exits with cat's 0: a red test run is green, red() never called. Python "3.14" typed, not newest; runs one new test file, not the quick tests; red() would write a setting with no Sheet key in the job.
34. scout.py:256,284-306: the one live part. Every fal text-to-image, image-to-image and speech model not in our few lists gets a card (up to 450 in the first week; kind model_new is a card kind). "Test it" TESTMOD| has no handler (steward._answer returns "recorded"; test_one was deleted); "Keep" sends KEEP| and the handler looks for "KEEP ". Not offered once (send() reuses only OPEN rows). Per model: two store reads + one price call; any error leaves SCOUT_LAST unset and the whole scout repeats every 6 h.
35. comebacks.py:69-74: history grows for ever (a Sheet cell holds 50,000 letters), a mended fault stays the "worst", and while the worst is inside 60 days nothing else is given.
Worth keeping as start text: comebacks.faults(), enddates.scan().

## Mends, in order
pl125 (part-1):
M1 retell.py:172 new system for the mend: MEND_ORDER text "mend only the lines named, answer ONLY {"lines":[{"i":n,"to":[line]}]}" + CW.LINE_FORM; never CW.MEND. Log every swallowed Held/Away.
M2 retell.py:163 judge gets its own system (judge only, marks JSON).
M3 retell.py:55-64 drop "falls" from FIELDS; "foe" only from a spine field that names the foe, else not asked; "how"/"wait" from uses[0].result and scene 2, else not asked; give the promise (idea title) to the JUDGE only.
M4 retell.py:181 after retell_c ask the judge again; still = not "right".
M5 comicwrite.py:1975-1987: keep the mended lines only if ends+counts+FL.faults gets no longer; take only say/seen from each new line (old marks stay); never raise NotReady because of retell.
M6 comicwrite.py:1978: no outer book.get; each of retell_a, retell_b, judge, mend, c, mend2 its own book key; skip the whole step when book.has("shots1") or "stage1".
M7 retell.py:47 number from 0, add who speaks.
M8 comicwrite.py:1983 spine["retell"]=record; its line into learned(); book mends as retell_mend / retell_mend2 in STEP_INR/ROLE/CALLS; costguard.py:557 drop retell* while RETELL_ON is FALSE.
M9 state the exception "except who he is: a line may say who he is before the first deed" at filmlaws.py, LONG_LAW L15, comicwrite.py:1335/1361, paintplan.py:923; delete "who the god is" as a Wrong example. RELL_ASK field meanings from part-0.
pl126 (part-3):
A paintplan.py:1122ff: turn hit t into shot seconds first (_hit_locals with start0 = shot t0 + cut offset) before comparing with path, when, at. Test through clock_shot_faults with t0 = 120.
B paintbuy.py: _points_sheet returns top level "called"; in sheet_ready, figure sheets with expects only, cell on: no word (3+ letters) of the name in "called" = the ONE repaint; second miss is KEPT.
C paintfilm.py:289 add strike (and moment/"big") to the rows; say in shots_system that a throw, blow, order, spell is such a cut.
D paintplan.py:99/141: walk only the top level power_look/foe_power_look, not the sheet copies.
E paintplan.py:565 "only a film with a power has power_look"; order one painted field for what flies.
F paintplan.py:2360: letters = the power_look's word when power_look.what is one spoken word, at the carries layer's time, any case; never other capitals.
G paintplan.py:38 add wind|winter|frost|fire|sea|ocean|sun|moon|night|death|time|rain|snow.
H conftest.py:73: run test_realwalk_28dec with the cell TRUE to film done before joining.
If A cannot be done before the join: ship CAUSE_SEEN_ON default FALSE.

## Collisions
These five: pl125 pair: comicwrite.write, STEP_INR/ROLE/CALLS, SPINE, WORDS_ASK, filmlaws._explains_before_deed/_first_deed, paintplan.FIRST_DEED_ORDER. pl126 pair: paintplan.sheet_faults, shot_faults and paintbuy.sheet_ready (never join both).
Chosen 1 + 3 + 4: no function shared; `git apply --check` of all three together on wtoc18 is clean. Shared files only: core.DEFAULTS, paintplan.py (FIRST_DEED_ORDER beside shots_system), docs (regenerate).
Watch against the sister patches (not read): comicwrite.write, STEP_INR, paintplan.shots_system/clock_shot_faults/plan, paintbuy.sheet_ready/points, manage.monthly_brief, scout.weekly, test_safety.py:70 workflow count.
