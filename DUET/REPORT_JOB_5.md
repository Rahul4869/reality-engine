CREDIT: USD 29 of 500 used (the coordinator's last reading, 11 Dec 07:28 UTC; I cannot read the meter myself)
Base: week-10dec head b570d4f. Branch duet/table-read.

# JOB 5 - THE TABLE-READ

Everything ran offline (WI_FAKE=1): no key, no network, no paid call. Code lines below are at b570d4f.
- Prompts: captured exactly in DUET/prompts/ (see INDEX.txt): short_A/, short_A_second/, short_B/ (14 calls each) and long/ (45 calls).
- Scripts: DUET/scripts/before.json and after.json.
- Seat readings: seat_before.txt was run on b570d4f, seat_after.txt on this branch.
- New prompt texts: DUET/prompts/after/.

## 1. Contradictions (stage | the two lines | what the viewer loses)

| # | Stage | Line 1 | Line 2 | What the viewer loses |
|---|---|---|---|---|
| 1 | Short writer A/B | formats.py:318 SHORT_HOUSE "The FIRST sentence is the hook: at most 12 words, short enough to be said inside 3 seconds" | formats.py:337/345 "each ONE sentence of about 8 to 11 words"; and the seat (shortseat.py:227-228) holds any hook over LEAD_S + words/2.5 > 3.45 s, so about 7 words | Every one of the six "before" hooks (10 to 12 words) was sent back to the one fix; the first second is spent on a sentence too long to land. FIXED c0547c5, abd4356 |
| 2 | Short writer A/B | HOOK ARCHETYPE impossible_number "open on one impossible-sounding number" / countdown "'In 8 minutes...'" (brain.py:7-13, formats.SHORT_HOOKS) | A/B "The numbers live in the labels, never in the spoken lines." (formats.py:337, 345) | The writer must break one of the two; the hook loses its number or the rule. FIXED c0547c5 ("the hook may say one", and "at most 1 spoken number" in the house) |
| 3 | Short writer A/B | house "at most 1 number in the whole Short" | A "label: the TIME PASSED ... as a number and a unit", B "the clock of the day (07:00, 09:30)" | It reads as if the labels break the rule. FIXED c0547c5 ("spoken number") |
| 4 | Short writer A | house "one law of nature is different" + the PREMISE line | A "The title asks ONE plain question - 'What if <the thing> appeared on your table?'" (formats.py:337) | The premise is bent into an object that appears. The fake run titled "your shadow arrived one second late" as "What If a Tiny Shadow Appeared on Your Table?". FIXED c0547c5 ("asks the premise as ONE plain question, in the viewer's own place") |
| 5 | Short writer B | B "the title is the stem and the day ... 'Your First Days on Mars (Day 1)'"; "give the series its stem in series"; "Give bar" | SHORT_JSON_SCENES (formats.py:357): title "the plain question", promise "IF THIS ...", verdict "two words", and no series or bar field | B is asked for a promise and a verdict that shortab.plan (shortab.py:199-205) throws away, and its JSON shape has no slot for the two fields story_report requires. FIXED c0547c5 (B's JSON: the series' title, series, bar; no promise or verdict) |
| 6 | Short writer B to the gate | B "exactly once, two scenes in a row are wrong - ... - and right - ..." with JSON "role": "<the beat's name from the format>" (beats arrive, hour, next) | short_kept_report (formats.py:497-503) holds B unless the role values are literally "wrong" then "right"; the WRONG WAY / RIGHT WAY badge reads only the role (shortab.py:305) | Following the prompt literally, all three B scripts were HELD at short_kept (the gate), and the badge never shows. FIXED c0547c5 ('have the roles "wrong" ... and "right"') |
| 7 | Short one fix, B | B brief "(3) next - the evening, its line says what tomorrow brings", no verdict | shortab.py:141 story_issues tail "give every scene after the first its label (the time passed, climbing), the verdict in two words, and leave the last line unfinished" (sent to B too) | A B script in its fix is told to end like A: the gate then fails "the last line does not say what tomorrow brings". FIXED abd4356 (tail deleted; each problem already says what to do) |
| 8 | Short one fix, B | short_kept problem "format B is arrive, then hour once a scene with wrong then right once, side by side, then next" | formats.py:523 "Keep exactly the beats arrive, hour, next with that ending" | The fix contradicts its own problem line. FIXED abd4356 ("Keep exactly the format's beats and ending") |
| 9 | Short jury | the jury gets only the spoken lines (shorts2 write -> R2.jury on short_lines) | SHORT_RUBRIC (formats.py:384) "(4) does every beat give the eye something new; (5) does the last line make you want to see the first picture again" | Two of seven questions are about pictures it never sees, so the ranking is guessed. FIXED 789c14e |
| 10 | Short writer A/B | SHORT_SCENES (formats.py:354) "the subject itself, close and bright" | B "(1) arrive - ... a person-height view of the place" | The first picture of B is either close or wide; small. NOT CHANGED |
| 11 | Short writer A/B | HOOK verdict_first "state the verdict ... in the first second" | A "verdict ... stamped on the last scene"; house "the LAST line hands back to the first picture" | Two endings are asked for. NOT CHANGED (the archetype picker is code: shorts2 / brain) |
| 12 | Short writer (Palace tap) | Palace D14 playbook, appended by runner._ask_tap: PI-119CE8859C "three Short formats rotate ... every second is animated", PI-99E2E06F01 "every second animated", PI-EE23AEC8C6 "length band 20 to 35 or 45 seconds", PI-268182321A "last seconds are its first clip played backwards", PI-F4B4F9EEE9 "first person" | A/B: 7-16 scenes, B 50-64 s, most scenes stills (shortab.plan), the guide speaks to "you" | About 3.9k characters of older rules beside the format's own. NOT CHANGED: it needs palace.supersede, an owner/D14 decision, not a prompt edit |
| 13 | Short writer | cite.py:12 PALACE CITATIONS "(mandatory): your JSON must also contain applied_items" | SHORT_JSON_SCENES "JSON only: {...}" with no such field; max_tokens 1500 | Two shapes for one answer, and a cut reply risk. NOT CHANGED |
| 14 | Long writer F1 | room.py:92 "FIRST LINE (proven by real viewers; fixed): begin with exactly this line" | room2.py:75 user "COLD-OPEN ARCHETYPE (mandatory ...): impossible_number"; Palace PI-6DA08CD58A "'you' question inside the first second"; and hooks.run_hooks (hooks.py:321-351) puts the lab's line BEFORE it. Captured: unit 0 "You find out what happens to you." before "Something is wrong with the rain." (long/033_director.txt) | The proven first line is not first; the cold open has three masters. NOT CHANGED |
| 15 | Long writer F1 | formats.py:36 F1 "This episode is NOT a trial ... never those words" | Palace LIMIT PI-0D8A962FE8 "put on trial in a Toybox Noir stop-motion puppet courtroom"; growth.py:249 cold-open fix "- names and the charge come after" | F1 is told to be no trial and to bring the charge. NOT CHANGED (the growth line is right for F2; the fix needs a per-format word) |
| 16 | Long writer | prompts.py:39 "Humour: ... max 3 spots"; formats.py:44 "HUMOUR: at most three dry asides" | room.py:316 "HUMOUR SHARE: at most 20%"; Palace PI-B83873DB1C "A real punchline at least every 15 seconds" | A 10-minute film cannot be both 3 asides and a punchline every 15 s. NOT CHANGED |
| 17 | Long writer | formats.py:45 "END ON THE QUESTION: 'would you keep it?' ... the LAST line"; formats.py:22 ONE_ASK "no share ask ... no ask of any kind near the end" | data.py:192 RETENTION "the biggest consequence ... in the last minute, before the share ask"; data.py:37 S6 "Final answer loops to the first"; critic role "conclusion distinguishes fact from speculation" | Four different last lines are demanded. NOT CHANGED |
| 18 | Long showrunner | room.py:150 "Choose ONE pitch for maximum clicks" | the ladder forces the first pitch and code keeps the premise word for word | A choice it is not allowed to make; the AUDIENCE RESEARCH candidates (pillows) leaked into the package: "What If Every Pillow Floated Away?" spoken as unit 4 of a film about rain. NOT CHANGED |
| 19 | Long director | format_engine.py:9 "a recurring world-map/timeline motif"; "The opening hook may be an unlabelled narrator line" | path.py:10 "ONE PLACE PER BEAT ... never an aerial or establishing view"; "no third voice"; prompts.py:122 camera list offers pull, kb_roll, pov_rush, which the path rule forbids | Moves the director chooses are then refused by code. NOT CHANGED |

Other findings by kind:

(b) An instruction the stage cannot follow: the Short jury (row 9); the B writer has no role names (row 6); the long director gets
narration units with the packager's title and subscribe lines, but no word that they are not story.

(c) Knowledge the repository holds that the Short prompts do not:
- WINNERS.md row 1 opens on a scale ("This black hole is the size of a coin").
- Row 11's wrong way is the myth people believe ("in the movies you climb into the fridge"); our B "wrong" reads as plain bad advice.
- Row 13 is concrete objects and a load bar with its number (30 KG).
- The outlier lab has ended (OBS_LAB_ENDS_ON TRUE), and its Technique_Library reaches only craft.py:47 (long video), not a Short.
- learning.card_prompt adds "" to the Short (OPTIMIZER_ON); the exam cards (org/exam.py) are judges' exams and never reach a writer.

(d) Noise: the D14 playbook (row 12); EARLIER SHORTS and STAY AWAY say the same thing twice; the long writers get Palace items about
cadence, Instagram and Deep Trial (PI-1047D84D9D, PI-531563CABB, PI-5806AD4234 and others); the retention pass's system says "ROLE: WRITER".

(e) A later stage that punishes the prompt: rows 1, 6, 7 (the seat and short_kept); shape_report's hand-back (a content word of line 1
must return in the last line) is one sentence inside the house rules, and A3, B1, B2 and B3 of the "before" scripts missed it.

B forces "a day" on any premise: "for one minute" is lost, and a day on mercury makes no sense. formats.short_pick does not read the
premise (code, not a prompt). NOT CHANGED.

## 2. The six scripts, before and after

Each script was written from the A or B writer prompt as captured (before) or as the code now builds it (after), with its premise
line. The captured prompt carried HOOK ARCHETYPE verdict_first. For each script, the stranger got only its lines in order. The
scripts are the exact files in DUET/scripts/before.json and after.json. The stranger answers for the "before" scripts were kept in
working notes that were condensed once during the work; the scripts themselves are exact.

The seat and gate reading of the "before" scripts. Command: `WI_FAKE=1 WI_SMALL=1 WI_WORK=<dir> python seat.py before.json` on a
worktree at b570d4f (DUET/scripts/seat_before.txt):
- All six were flagged at THE HOOK: about 4.3 to 5.1 s to say, against a 3 s limit.
- A3, B1, B2 and B3 also failed THE SHAPE: the last line does not hand back to the first picture.
- B1, B2 and B3 had a short_kept problem: "the beats are arrive, hour, ..., next; format B is arrive, then hour once a scene with
  wrong then right once, side by side, then next".
- story_report found no problems in any of the six.

The "after" scripts on this branch (DUET/scripts/seat_after.txt): all six seat CLEAN, short_kept none, story_report none.
Caveat: the after-scripts were written knowing what the seat measures, so CLEAN is not a blind result. The hooks also changed
because, at about 7 words, a hook can only state the impossible thing itself, which the house rule already asked for.

### A1 oxygen - BEFORE
title: What If Double Oxygen Appeared in Your Room? | subject: double oxygen | promise: IF THIS FILLED YOUR ROOM | verdict: Fire wins
1. [shock] Your candle just turned into a roaring torch, and you did nothing.
2. [clock, 0.3 seconds] Each breath feels sharp and cold, like mint.
3. [clock, 5 seconds] The wax boils and runs off your desk.
4. [clock, 15 seconds] A tiny spark jumps from your phone charger.
5. [clock, 20 seconds] Your rug does not smoke, it bursts into flame.
6. [clock, 40 seconds] The curtains burn faster than you can pull them.
7. [clock, 1 minute] The air turns normal, but your room is burning.
8. [verdict, 1 hour] And the candle you lit to relax is just...

Stranger: About: something about the air makes fire go wild and my room burns. Clear only by line 7 ("The air turns normal");
"oxygen" is never said. No picture: lines 2, 7. Watch to the end and again: 5/10 - vivid fire, but no cause until the end.

### A1 oxygen - AFTER
title: What If the Oxygen in Your Room Doubled? | subject: oxygen in your room | promise: IF YOUR AIR DOUBLED | verdict: Fire wins
1. [shock] The oxygen in your room just doubled.
2. [clock, 0.5 seconds] Your candle flame jumps a hand taller.
3. [clock, 5 seconds] Every breath tastes cold and sharp, like fresh mint.
4. [clock, 10 seconds] The candle roars, and hot wax floods across your desk.
5. [clock, 20 seconds] A spark leaps from your phone charger, and the rug ignites.
6. [clock, 40 seconds] The curtains burn faster than you can pull them.
7. [clock, 1 minute] The air turns normal, but the fire keeps going.
8. [verdict, 2 minutes] And the room you lit a candle in is still...

Stranger: About: the oxygen in your room doubles for a minute, your candle sets the room on fire, and the fire outlasts the minute.
Clear by line 1. No picture: line 3 (a taste). 7/10 - the cause is named in the first second and each line is a bigger fire; the
trailing end is weak.

### A2 mercury - BEFORE
title: What If a Pool of Mercury Appeared in Your Bath? | subject: pool of mercury | promise: IF THIS FILLED YOUR BATH | verdict: Breathe elsewhere
1. [shock] You jump into your bath and bounce off the mercury.
2. [clock, 0.3 seconds] You do not sink at all, you float like a cork.
3. [clock, 5 seconds] Push your arm down and the silver shoves it back.
4. [clock, 1 minute] It is cold and heavy, like lying on liquid steel.
5. [clock, 10 minutes] You climb out and silver beads roll across the tiles.
6. [clock, 5 hours] A vapor you cannot see rises into the bathroom air.
7. [clock, 3 days] Your head aches and your gums feel strangely sore.
8. [verdict, 6 days] And the bath you bounced on so easily is quietly...

Stranger: About: your bath is mercury; you float, then its invisible vapor poisons you. Clear by line 1. No picture: lines 4, 6, 7.
7/10 - the floating surprise is strong, the end limp.

### A2 mercury - AFTER
title: What If You Fell Into a Pool of Mercury? | subject: pool of mercury | promise: IF YOU FELL IN THIS | verdict: Get out
1. [shock] You fall in and bounce off mercury.
2. [clock, 0.5 seconds] You do not sink; you float like a cork.
3. [clock, 5 seconds] Push your arm down and the silver shoves it back up.
4. [clock, 30 seconds] It is cold and heavy, like lying on liquid steel.
5. [clock, 2 minutes] You crawl out, and silver beads roll off your skin.
6. [clock, 10 minutes] A vapor you cannot see rises off the pool.
7. [clock, 1 hour] Your head aches and your gums start to feel sore.
8. [verdict, 1 day] And the mercury you bounced on is quietly...

Stranger: About: you fall into mercury, float on it, and its invisible vapor makes you ill. Clear by line 1. No picture: lines 4, 6,
7. 7/10 - the bounce is a real surprise; the second half is a slow list of symptoms.

### A3 gravity - BEFORE
title: What If Double Gravity Appeared on Your Street? | subject: double gravity | promise: IF THIS HIT YOUR STREET | verdict: You crawl
1. [shock] Your knees fold and your phone smashes on the pavement.
2. [clock, 0.3 seconds] It feels like a second you climbed onto your back.
3. [clock, 5 seconds] Your cheeks sag and your arms hang like full shopping bags.
4. [clock, 1 minute] Standing up feels like climbing stairs that never end.
5. [clock, 10 minutes] Blood pools in your legs and the street starts to spin.
6. [clock, 1 hour] A pigeon flaps hard, then drops onto a parked car.
7. [clock, 1 day] Your heart pounds all night just to keep you lying still.
8. [verdict, 6 days] And the street you walked down every morning is now...

Stranger: About: everything suddenly gets much heavier - stronger gravity. Clear around lines 3-4; "gravity" is never said. No
picture: lines 2, 4, 7. 5/10 - relatable, no surprise, ends trailing.

### A3 gravity - AFTER
title: What If Your Street Had Twice Earth's Gravity? | subject: twice Earth's gravity | promise: IF THIS HIT YOUR STREET | verdict: You crawl
1. [shock] Gravity on your street just doubled.
2. [clock, 0.5 seconds] Your knees buckle and your phone smashes.
3. [clock, 5 seconds] Your cheeks sag and your arms hang like shopping bags.
4. [clock, 1 minute] Standing up feels like climbing stairs that never end.
5. [clock, 10 minutes] Blood pools in your feet and the street starts to spin.
6. [clock, 1 hour] A pigeon flaps hard, then drops onto a parked car.
7. [clock, 1 day] Your heart pounds all night just keeping you still.
8. [verdict, 6 days] And the street you walked every morning is now...

Stranger: About: gravity on your street doubles and everything, you included, collapses. Clear by line 1. No picture: lines 4, 7.
6/10 - clear and physical, but no turn; the middle says "heavy" five ways.

### B1 oxygen - BEFORE
title: Your First Days With Double Oxygen (Day 1) | subject: double oxygen | promise: IF THIS FILLED YOUR AIR | series: Your First Days With Double Oxygen | bar: FIRE | verdict: Stay cold
1. [arrive] You step outside and your match flares like a firework.
2. [hour, 07:00] Your morning run feels easy, your lungs light and full.
3. [hour, 08:00] The toaster's orange glow becomes a tall, hungry flame.
4. [hour, 09:30] Every lighter on your street now spits a long blue jet.
5. [hour, 11:00] A dropped cigarette sets a whole hedge alight in seconds.
6. [hour, 12:00] Most people light the grill for lunch like any other day.
7. [hour, 12:05] You leave the grill cold and eat your lunch uncooked.
8. [hour, 13:30] Your neighbor's barbecue roars up past the roof gutter.
9. [hour, 15:00] Fire trucks race past, sirens bending around every corner.
10. [hour, 16:30] The park's dry grass catches from one spark off a bike.
11. [hour, 18:00] You blow on your birthday candles and they only grow.
12. [hour, 19:30] After a whole day of it, your throat feels raw.
13. [hour, 21:00] You go to bed with every flame in the house out.
14. [next, 22:30] Tomorrow the oxygen stays, and the forests are bone dry.

Stranger: About: a day where every flame goes wild; the cause (oxygen) is named only in the last line. The general idea is clear by
lines 3-4. No picture: lines 2, 12. The wrong/right pair is not felt as such. 4/10 - repetitive, cause late.

### B1 oxygen - AFTER
title: Your First Days With Double Oxygen (Day 1) | subject: double oxygen | series: Your First Days With Double Oxygen | bar: FIRE
1. [arrive] You step into air with double oxygen.
2. [hour, 07:10] Your match flares up like a torch.
3. [hour, 07:30] Your morning run feels easy, your lungs light and full.
4. [hour, 08:15] The toaster's orange glow grows into a tall, hungry flame.
5. [hour, 09:40] Every lighter on your street spits a long blue jet.
6. [hour, 11:00] A dropped cigarette turns a whole hedge into a bonfire.
7. [wrong, 12:00] Most people light the grill for lunch like any other day.
8. [right, 12:05] You leave the grill cold and eat your lunch uncooked.
9. [hour, 13:30] Your neighbor's barbecue roars up past the roof gutter.
10. [hour, 15:00] Fire trucks race by, sirens bending round every corner.
11. [hour, 17:20] The park's dry grass catches from one spark off a bike.
12. [hour, 19:00] You blow on your birthday candles and they only grow.
13. [hour, 21:00] After a whole day of it, your throat feels raw.
14. [next, 22:30] Tomorrow the air stays rich, and you hide every match.

Stranger: About: a day living in air with double oxygen, where every flame becomes dangerous. Clear by line 1. No picture: lines 3,
13. 6/10 - clear now, but 14 lines of fires blur; the grill wrong/right is the one idea that sticks.

### B2 mercury - BEFORE
title: Your First Days in a Mercury Pool (Day 1) | subject: mercury pool | promise: IF YOU FELL IN THIS | series: Your First Days in a Mercury Pool | bar: POISON | verdict: Do not stay
1. [arrive] You fall in, and the mercury throws you straight back up.
2. [hour, 07:00] You lie on top of it like a toy on a mirror.
3. [hour, 08:00] Your phone slips from your pocket and floats beside you.
4. [hour, 09:00] Even a brick would bob on this silver like a duck.
5. [hour, 10:00] Most people try to swim and thrash their arms hard.
6. [hour, 10:05] You lie flat and roll to the edge like a log.
7. [hour, 11:30] The metal is cold, and your fingers go numb fast.
8. [hour, 13:00] Silver beads cling to your sleeves and roll into your shoes.
9. [hour, 14:30] The sun warms the pool, and the air above it shimmers.
10. [hour, 16:00] That shimmer is a vapor you breathe without smelling anything.
11. [hour, 18:30] By evening your head throbs and your gums feel sore.
12. [hour, 20:00] You strip off everything that touched the silver and seal it.
13. [next, 22:00] Tomorrow you meet the vapor you breathed all day today.

Stranger: About: a day stuck on a mercury pool: you float, then the fumes poison you. Clear by line 1. No picture: lines 7, 10, 11.
6/10 - fun float facts, but absurd to stay a day.

### B2 mercury - AFTER
title: Your First Days on a Mercury Pool (Day 1) | subject: mercury pool | series: Your First Days on a Mercury Pool | bar: POISON
1. [arrive] You fall onto mercury and bounce.
2. [hour, 08:00] You lie on top of it like a toy on a mirror.
3. [hour, 08:30] Your phone slips from your pocket and floats beside you.
4. [hour, 09:15] Even a brick would bob on this silver like a duck.
5. [wrong, 10:00] Most people try to swim and thrash their arms hard.
6. [right, 10:05] You lie flat and roll to the edge like a log.
7. [hour, 11:30] The metal is cold, and your fingers go numb fast.
8. [hour, 13:00] Silver beads cling to your sleeves and roll into your shoes.
9. [hour, 15:00] The sun warms the pool, and the air above it shimmers.
10. [hour, 17:00] That shimmer is a vapor you breathe without smelling anything.
11. [hour, 19:30] By evening your head throbs and your gums feel sore.
12. [hour, 21:00] You strip off everything that touched the silver and seal it.
13. [next, 22:00] Tomorrow you meet the vapor of the mercury you bounced on.

Stranger: About: a day stuck floating on a pool of mercury, then its fumes poison you. Clear by line 1. No picture: lines 7, 10, 11.
6/10 - fun float facts; staying a whole day on mercury still makes no sense. That is format B forced onto this premise; no prompt
edit fixes it.

### B3 gravity - BEFORE
title: Your First Days on a Heavy Planet (Day 1) | subject: heavy planet | promise: IF YOU LANDED HERE | series: Your First Days on a Heavy Planet | bar: LOAD | verdict: Lie down
1. [arrive] You step off the lander and your knees nearly snap.
2. [hour, 07:00] Your backpack feels like someone filled it with wet sand.
3. [hour, 08:00] Lifting your arm to wave takes all your breath.
4. [hour, 09:00] Most people jump down the last step of the ladder.
5. [hour, 09:05] You climb down slowly, one heavy rung at a time.
6. [hour, 10:30] A dropped wrench hits the ground before you can blink.
7. [hour, 12:00] The mountains here are short, wide, and flat on top.
8. [hour, 13:30] Your heart pounds just from standing still in the sun.
9. [hour, 15:00] Water poured from a cup falls in a hard straight line.
10. [hour, 16:30] Your feet swell inside your boots as the blood sinks.
11. [hour, 19:00] Lying down is the best part of your whole day.
12. [hour, 21:00] Even breathing in feels like lifting a blanket off your chest.
13. [next, 22:30] Tomorrow your sore legs try to climb that flat mountain.

Stranger: About: a first day on a planet where everything is heavier. Clear by line 2. A slip: line 1 is already off the lander,
then lines 4-5 are on the ladder. No picture: lines 2, 8, 12. 6/10 - concrete, but samey, and the planet is never named.

### B3 gravity - AFTER
title: Your First Days at Twice Earth's Gravity (Day 1) | subject: twice Earth's gravity | series: Your First Days at Twice Earth's Gravity | bar: LOAD
1. [arrive] Here, your own body weighs double.
2. [wrong, 07:05] Most people jump down the last rungs of the ladder.
3. [right, 07:10] You climb down slowly, one heavy rung at a time.
4. [hour, 08:00] Your backpack feels like someone filled it with wet sand.
5. [hour, 09:00] Lifting your arm to wave takes all your breath.
6. [hour, 10:30] A dropped wrench hits the ground before you can blink.
7. [hour, 12:00] The mountains here are short, wide, and flat on top.
8. [hour, 13:30] Your heart pounds just from standing still in the sun.
9. [hour, 15:00] Water poured from a cup falls in a hard straight line.
10. [hour, 17:00] Your feet swell inside your boots as the blood sinks.
11. [hour, 19:00] Lying down is the best part of your whole day.
12. [hour, 21:00] Even breathing in feels like lifting a blanket off your chest.
13. [next, 22:00] Tomorrow your sore body tries to climb that flat mountain.

Stranger: About: your first day on a planet where your body weighs double. Clear by line 1. No picture: lines 5, 8, 12. 7/10 - the
whole idea is said in the first second and the ladder's wrong/right lands at once; the middle is still a list.

Weakest after the edits: A3, B1 and B2 (6/10). What still holds them back is not in the writer's text: a list with no turn
(WINNERS.md row 11's "the wrong way is the myth people believe" is not in any Short prompt), and B forced onto a premise that is not
a day (the pick is code).

## 3. Commits, in order (branch duet/table-read)

- b6b907e JOB 5 step 1: the exact prompts. DUET/prompts/: 87 files plus INDEX.txt, capture_script.txt and split_script.txt. The
  wrapper lived outside the product tree (/home/claude/job5/capture.py); no product file changed. Non-ASCII text: only the long
  briefs (an em dash, format_engine.py:9), written escaped in the capture.
- c0547c5 Short writer brief (formats.py: SHORT_HOUSE, SHORT_BRIEF A and B, short_brief): the hook's words at the guide's pace
  "(about 7 words)", computed from the seat's own clock (LEAD_S, SHORT_HOOK_BY_S x 1.15, WPM); "the hook shorter" beside 8 to 11
  words a scene; "at most 1 spoken number"; "(the hook may say one)"; the A title asks the premise in its own words; B's roles
  "wrong" and "right" named; B's JSON: the series' stem and its day, series, bar; no promise or verdict.
- abd4356 Short one fix (shortab.story_issues, formats.short_kept_issues, shortseat.script_issues): the tail that told B to end like
  A is deleted; "Keep exactly the format's beats and ending"; the hook fix gives "(about 7 words)".
- 789c14e Short jury rubric: (4) "does every line bring something new", (5) "does the last line make you want to hear the first line again".
- 22f5c39 the six scripts, before and after: DUET/scripts/ (before.json, after.json, seat_before.txt from b570d4f, seat_after.txt
  from this branch, seat_script.txt) and DUET/prompts/after/ (the new A and B writer systems and the rubric, before the unchanged
  Palace tap).

Product diff: whatifs/formats.py, whatifs/shortab.py, whatifs/org/shortseat.py - 22 insertions, 18 deletions. Every changed text was
searched in tests/ first (`grep -rnF`). The only pins on these lines ("at most 12 words", "inside 3 seconds", the A/B words and the
"(7) ..." rubric sentence) are kept.

## 4. Checks (all WI_FAKE=1, python 3.11)

- `python tools/plan_guard.py` after each commit: "PLAN GUARD: GREEN".
- After c0547c5: `pytest tests/test_job3_short_formats.py tests/test_v12_short.py -q` -> "4 failed, 44 passed in 371.13s".
- After abd4356: `pytest tests/test_v12_short.py -q` -> "3 failed, 33 passed in 245.83s";
  `pytest tests/test_job3_short_formats.py tests/test_v12_learn_14b.py tests/test_v12_fx_e.py tests/test_v12_f301.py tests/test_mend_11dec.py tests/test_v12_learn_b8b.py -q -k "short or Short or seat or story or kept or fix or draft"`
  -> "1 failed, 40 passed, 97 deselected in 357.30s".
- `pytest tests/test_pr14_short_pictures.py -q` -> "1 failed, 17 passed in 183.20s".
- After 789c14e: `pytest tests/test_v12_short.py -k "human or voice or rubric or jury"` -> the rubric pin test PASSED, the hook test
  PASSED; 1 failed (listed below).

Every failure above also fails on b570d4f itself, run there with these edits stashed (so none is caused by job 5; job 9 classes them):
- test_job3_short_formats::test_a_made_short_of_format_a_has_big_words... - short_type "the top line is 3.9% of the frame height
  (at least 4%)". fonts/ is absent on this machine; only the pipeline workflows download Anton.
- test_v12_short::test_a_clean_script_needs_no_fix_and_only_clean_scripts_reach_the_jury - "assert (1 == 0)" on the count of short_fix.
- test_v12_short::test_the_real_production_makes_a_short_in_every_format - status "HELD (not every gate ran)", not "AWAITING_APPROVAL".
- test_v12_short::test_a_short_the_seat_refuses_is_held_not_made_and_the_owner_is_not_asked - "assert (3 == 2)".
- test_pr14_short_pictures::test_an_offline_short_clip_starts_on_the_picture_it_is_given.

The offline writer still passes the seat: test_v12_short::test_the_offline_writer_passes_its_own_seat_in_every_format passed in both
runs, and the fake A and B seat-clean tests in test_job3 passed.

`python tools/gen_docs.py` rewrites docs/CURRENT/SYSTEM.md on b570d4f itself (103 checks instead of 101, a film_stranger row, 171
modules). That drift was there before this work, so it is not committed.

Not run: `python tools/sweep.py --mode short` (whole Shorts per id on a machine at load 17); tests/test_v111_enforce.py (no check or
matrix row changed); a full rehearsal after the edits.

Rehearsal reds seen during capture (b570d4f, this machine): with WI_SHORT_FORMAT=A, and with the default draw, the run stopped at
tools/rehearsal.py:195 on short_type at 3.9% (no Anton font). With WI_SHORT_FORMAT=B, short_kept held the second Short: "88% of the
three-word phrases are the same (limit 40%)" - the offline B writer gives one script for every premise. The long capture therefore
ran with WI_SHORT_FORMAT=S1 and finished.

## 5. Left for the owner (not edited: each touches F2, a Settings default or the Palace)

1. Long cold open (row 14): let hooks.run_hooks keep the proven first line first, or drop the user line "COLD-OPEN ARCHETYPE
   (mandatory ...)" when a FIRST LINE is fixed. Tests test_v87.py:140 and test_v11_deeptrial.py:15 pin "COLD-OPEN ARCHETYPE".
2. growth.py:249: " - names and the charge come after" should be sent only to the trial format.
3. Endings (row 17): data.py:192 ", before the share ask" against ONE_ASK; one ending rule per format.
4. Humour (row 16): one number per format, replacing three.
5. Palace: supersede the D14 items of row 12 and the LIMIT PI-0D8A962FE8 for non-trial formats (palace.supersede).
6. Format pick: formats.short_pick could skip B for a premise that is not a place or a day (mercury), and skip number hooks for A/B.
   Code, not prompt.
7. The showrunner (row 18) should not be asked to choose when the ladder forces the pitch, and the packager should not get unrelated
   AUDIENCE RESEARCH candidates.
