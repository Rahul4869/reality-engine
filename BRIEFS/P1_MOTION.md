# P1 MOTION IN THE SHORTS - design, 22 Dec 2026 (for Fable to judge, an Opus builder to build)
Evidence words: CHECKED = file:line read; MEASURED = run by me; SEEN = I looked at frames, never at playback, never heard; SOURCE = a note or seller's page on file; INFERRED; NOT CHECKED.
Code read: main ad9bcee1 (scratch copy). Money figures: the code's own functions on his Sheet cells of 18 Dec as the tests hold them, NOT the live Sheet of today. USD_INR 117 (core.py:498).

## 1 THE ANSWER IN 5 LINES
1. BUILT: every shot of a Short's first 9-12 seconds is a bought moving clip, always; then as many later clips as an equal share of the month's money pays, at most 12. The fixed 25 s goes. Pull request A alone does this, in core.py, shortab.py, governor.py and one word in push.py: no shorts2.py, so it waits for nobody there.
2. ON SCREEN: today 1 clip, 4 of 45 shots, 5.5 of 60 s. After A in January at 23 Shorts: 5-6 clips, about 16-19 of 45 shots, 21-25 s, the whole opening moving. December and February: up to 12 clips, 37 of 45 shots, 49 s (MEASURED on a test plan of 15 scenes).
3. COST: no new money: it spends what the month already has. An opening is 3 clips = Rs 63 (Rs 68 with its look). A Short with 6 clips is about Rs 431-465, with 12 about Rs 590-658 (85%-70% first tries).
4. JANUARY at Rs 13,500, no Google credit: 23 SHORTS AND ONE LONG VIDEO is the point I recommend. 27 pays the opening and little else; 31 does not pay every opening. With the credit PROVEN on Google's bill: 27.
5. BIGGEST UNKNOWN: the real first-try rate of clips with the pipeline's own words. Our 4 HeyGen samples were made with better words than form D sends today (section 2, line 6).

## 2 WHAT THE CODE DOES TODAY (all CHECKED unless marked)
1. shortab.plan (shortab.py:252-314) pays scene 0 and then spreads clips evenly while they fit governor.short_clip_s_max() (governor.py:813-819): the cell SHORT_CLIP_S_MAX "25" (core.py:1501) = 5 clips, or fewer when the month is bridged. bridge_of (governor.py:780-811) only steps DOWN. Nothing ever raises it, whatever is left.
2. The spread ignores the opening: at 25 s the clips sit on scenes 1, 5, 6, 9, 11 of 15 - so scenes 2-4 (seconds 4 to 16) are panned stills. MEASURED.
3. One clip already serves two shots: shortab.views (:318-348) shows it again closer, running on. So "one 5 s clip cut into two shots" exists; a form-D scene is about 3.5-4 s.
4. MONEY LOCK: _budget_ok (shorts2.py:312-317) refuses a Short unless the price of every long video still to come stays in the purse: up to 4 x Rs 1,108. Pull request 44 stops long videos, so that money would be kept for films nobody may start, while the Shorts are refused.
5. CARRY: what December does not make of its 18 is added to January's count (makeup.py:22-27, 191-203). 9 made in December = January counts 32. An equal share over 32 would thin every opening.
6. CLIP WORDS: _sight_motion (shorts2.py:1098-1104) says "the camera stays close on it and moves around it" and names no action. The 18 Dec samples were bought with hand-written actions and a still camera. So those samples do not prove today's words.
7. A clip is bought once, its shape measured (looks.py:283-296), never looked at (shorts2.py:1580-1590). costguard has no line for a look or a retake.
8. Pull request 45 lets January be 27 when December's "clips" first-try rate is 75%, but reads it from step "file" (JAN_LINE) - the finished file's gate. No clip is looked at, so that rate says nothing about clips.

### The audit's sums, re-run (MEASURED; offline, nothing spent)
| Month, after his Rs 20,000 tap | room | clips a Short on main | what I correct in 3_WHAT_COMES_OUT.md |
|---|---|---|---|
| December, 12-18 Shorts, 4 long | 13,743 | 5 | same result |
| January, 23 Shorts, 4 long | 11,440 | 1 | short by Rs 584 after the Rs 300 reserve (884 before it), not 2,167. Of the rest about 1,380 looks like an extra script line the Claude credit itself pays (INFERRED) |
| February, 12 Shorts, 4 long | 12,340 | 5 | same result |
Without his tap: December room 6,315 and January 7,450, 1 clip each.

## 3 REUSE BEFORE BUILD (item 833)
| Part | Verdict |
|---|---|
| Clips for scene and view, the second shot of a long scene (shortab E5), the month's count (push.terms), room (production_room_inr), the "as if" pricing (governor.assume) | REUSE, ours |
| The look at a clip | REUSE _picture_eye's pattern (shorts2.py:1263-1290): own thread, 60 s limit, cost mark, unread = not trusted |
| "Does it move" by code | REUSE OpenCV (already a dependency), frame difference against the start picture |
| Outside video judges (VBench and similar) | NOT SEARCHED by me today; they need a GPU machine, which the pipeline does not have (INFERRED). A Flash look is enough for five yes/no questions |
| The money rule | BUILD: one function, nothing to reuse |

## 4 THE CHANGE
### Which clip (his 10 sample clips of 18 Dec, all first tries; 6 frames of each SEEN; change measured on every frame)
| clip | s | Rs | picture changed by 1.5 s | faults seen |
|---|---|---|---|---|
| HeyGen V1 | 5.2 | 20.48 | 17% | none; tornado, dust, debris move, man nearly still |
| HeyGen V1 #2 | 5.2 | 20.48 | 12% | shorts drift greyish from 3 s |
| HeyGen V1b (lying) | 5.2 | 20.48 | 31% | none; grass and shirt whip |
| HeyGen V2 (low-poly) | 5.2 | 20.48 | 20% | hair spiky and shorts grey at 3.1 s, back by 4.2 |
| H3 Max V1, V1 #2 | 3.0 | 28.08 each | 32%, 31% | hair becomes a tall brush from 1.2 s, shorts grey |
| H3 Max V1b | 3.0 | 28.08 | 58% | grass smears, browner; figure held |
| H3 Turbo V1 | 3.0 | 17.55 | 31% | hair stands up from 1.2 s, face changes a little |
| H3 Turbo V1b (face hidden) | 3.0 | 17.55 | 40% | none |
| Omni V1 | 3.0 | 29.25 | 20% | starts from another pose than our picture |
Price a second bought: HeyGen Rs 4.10, H3 Turbo 5.85, H3 Max 9.36, Omni 9.75. HeyGen starts slowly in all four: 0.15-0.33% change a frame in the first half second, 0.5-0.9% after 1.5 s.
Price of a 10 s opening, each clip with its sound (0.59) and look (1.5), first tries:
| Way | different pictures | Rs |
|---|---|---|
| a. 3 scenes, one HeyGen 5 s each, cut into 2 shots | 3 | 68 |
| e. frame 1's scene as a, then 4 shots of H3 Turbo 1.5 s | 5 | 85 |
| b. 6 shots of H3 Turbo 1.5 s | 6 | 93 |
| d. 2 HeyGen for faces, 4 H3 Turbo 1.5 s | 6 | 113 |
| c. 6 HeyGen | 6 | 153 |
PICK: HeyGen 5 s, way a, now. The 1.5 s kind (samplekinds.py:17, SECONDS 1.5 in sellers.py:8, covers a shot of at most 1.95 s) is NOT cheaper a screen second (Rs 7.9 against 6.3) because each needs a picture of its own (5.89). What it buys is MORE DIFFERENT PICTURES, for shots with no close face. It was never sampled, so it comes in pull request E after his eye.

### PULL REQUEST A - the opening and the share (first; about 70 lines and tests). On top of 44 and 45.
- core.py, beside :1501, new cells: SHORT_MOTION_ON "TRUE" (FALSE = today's bytes); SHORT_OPEN_S "9"; SHORT_OPEN_CLIPS "3" (clips an opening is counted with); SHORT_CLIPS_MOST "12" (about 80% of 15 scenes; the agreed plan: 43.9 of 60 s). SHORT_CLIP_S_MAX keeps the other forms and the long video's opening (opening.py:112).
- shortab.plan: `opening` = scene 0 and every scene starting before SHORT_OPEN_S that a clip covers; `paid` starts as `opening`, `spent` as its seconds; `order` skips it. Before that, an opening scene longer than kind_s x STRETCH_MAX becomes two rows, each its own picture (E5's rule for every opening scene).
- governor.motion_clips(now) -> int or None (None: switch off, or SHORT_SHARE_D 0):
```
owed = max(1, min(PU.terms(now,..)[1], push_shorts(..)) - SH.made_this_month(now))   # the month's own count, WITHOUT the carry
free = production_room_inr() - long_owed x full_episode_inr() x 1.1 - MONTH_RESERVE_INR x days_left/days
cost(k) = CG.total(CG.lines("short", fmt="D")) inside assume((), None, k x LK.clip_s())
k = clamp(SHORT_OPEN_CLIPS + floor((free/owed - cost(3)) / step), SHORT_OPEN_CLIPS, SHORT_CLIPS_MOST)    # step = (cost(12)-cost(3))/9
```
- governor.short_clip_s_max: outside `assume`, returns motion_clips x LK.clip_s() when not None. costguard, looks.clip_count and the plan all read it already.
- governor.episodes_left_this_month (:431): while "long" is not in publicdoor.JUDGED_KINDS, at most LONG_KEPT = 1 (the one film to be judged first). This one line frees the locked money in _budget_ok, split and replan; his "4" on the dashboard stays.
- governor.yields (:775-780): with the switch on, the plan is priced at motion_clips, not at the cell; else he is sent "Rs X short of the plan, at most 5 s of clip", which would be false. Price the long video inside `assume` there: full_episode_inr asks tool_on, which asks yields.
- push.py (pull request 45's JAN_LINE): step "file" -> "clips". Until D writes that step, "too few measured" keeps January at 23. PULL REQUEST 45 ITSELF NEEDS NO CHANGE: merge it.
WHY IT IS STABLE: the share is asked anew at each Short's start, from what is really left over what is still owed. Walked over a whole January with the prototype (MEASURED): 23 Shorts, 1 long: 6,6,6,7,...,10,12 clips when every clip is right first time; 6,6,6,7,...,5,4,3 when 30% are bought twice; Rs 17-29 left, never under 0. At 50% the 23rd Short was refused by the money door. Pull request D puts the retake into cost(k), which flattens the fall.
THE FLOOR: the opening. Its clips are never dropped, so a Short that cannot pay them is refused by the money door that exists (_budget_ok) before its first paid call, and its place is carried to the next month. SAID ONCE a month: "Shorts wait: this month's money no longer pays a moving opening. N are carried to <month>." (reuse MU's carry line; NO card that asks for money.)
FLOOR'S EVIDENCE: frame 1 already moves in 8 of 10 top Shorts (BAR_FIRST_SECOND); the subject itself moves in 18 of 37 half-second pairs of 6 watched English tops, median shot 1.4-1.75 s (BAR_WATCHED_18DEC); more different pictures in the first 9 tiles leans to the hit, 13 pairs to 2, WEAK (outliers_twins.md:135). No source gives a motion share of the first 9 s, so "all of it" is the help desk's rule, not a measured line. BAR_MOST_REPLAYED holds no motion figure.

### PULL REQUEST B - nothing leans on Ultra (finance.py; small; beside A)
| Place | Today | If the credit is missing, late or cancelled | Change |
|---|---|---|---|
| finance.google_credit_inr :252, set by his claim tap :312-328 | Rs 4,680 counts from the TAP, every month, for ever | DANGER: Google bills the card, no error comes, and the pipeline believes it has Rs 4,680 more: up to that much past Rs 13,500 | count only while GOOGLE_CREDIT_PROVEN_AT is under 35 days old |
| governor.py:361 (net spend), :654 (plan), :976 (split) | read that function | same | none, they follow it |
| google_card :298 | sent once from 1 Jan, "nothing changes" if ignored | nothing waits on it | keep; "the plan counts it" -> "it counts once Google's bill shows it" |
| google_pause :274 | on a Google billing error the credit counts 0 | works, but only when the prepaid is empty | keep |
| allin.ALL_IN 13,500 | Ultra's Rs 6,500 left out | films lose nothing | keep |
THE PROOF: a card 3 days after his claim and then monthly: "Open Google's billing page: does it show the credit used this month?" [Yes] [No or not sure]. No answer = 0. The pipeline cannot read that page itself (no key of ours reaches it: INFERRED). Freed money flows into clips by motion_clips; no other code.
Pictures, looks and judges are on the paid Google key and run without Ultra. Free money that needs nothing: the Claude USD 200 pays writing until 10 January and lowers net spend by itself; after it a Short costs Rs 16 less in Claude-lane lines (MEASURED), so nothing stops.

### PULL REQUEST C - words that move (formats.py after B3+; shorts2.py:1098-1104 after secondlook and Duet Job 54)
- SHORT_JSON_SCENES and form D's text: each beat gets "move": who or what does what, one clause, visible within half a second. Missing = the picture's words, never a failed Short.
- _sight_motion for form D: "{move}. The movement has already begun in the first frame. The camera holds still. {picture}. {AVOID}".
- _assemble: a clip with spare seconds starts 0.4 s in (never scene 0: its first frame is the checked frame 1 and the loop's end). Rs 0.

### PULL REQUEST D - each clip looked at, retaken once (shorts2.py clips pass :1580-1590, after C)
- _clip_eye(clip, start picture, sheet, line, move): code first, Rs 0: shape_ok, and a frozen clip (under 3% of the picture changed by 1.5 s; our ten: 12-58%). Then ONE Flash look at 6 frames + start picture + sheet, five yes/no: something moves by itself; the same man, hair, clothes; no face, hand or limb bends wrongly; nothing melts or doubles; it shows the line. Code decides; "why" is kept.
- Price: Rs 1.5 planned, at most Rs 2.1 now and Rs 4.2 from 1 January (4,000 tokens each way at core.py:572-575). Add a costguard line `clip_look` and `clip_retake` = clips x (1/rate - 1), rate = the last 30 days' measured, 0.70 until 10 are measured.
- FAIL ONCE: bought again, new seed, "only the wind, dust and light move; the man holds still". FAIL TWICE, later scene: its still moved by code (_sight_still), and the next unmoved scene gets the clip if the purse holds. FAIL TWICE, opening: one last take with H3 Turbo 3 s; then the Short is a FAIL: not posted, handed to B1's remake once. A pan never stands in the opening and nothing waits for ever.
- UNREAD look (slow or down): the clip is kept; the film judge still sees the film.
- STEP_NAMES gets "clips": 1 / m / h. This is also the self-correction after 10 January: the measured rate prices the share; under 40% over 10 clips, SHORT_CLIP_KIND moves to the next kind of a new cell SHORT_CLIP_NEXT ("clip_h3turbo_768_3s") and he is told once. No session needed.

### PULL REQUEST E - 5 pictures in the opening (after his eye on the sample)
Opening scenes 2 and 3 become two shots each, own picture; a shot without a close face takes the 1.5 s kind (looks.clip gets kind=). About Rs 17 more an opening, Rs 390 over 23 Shorts: a little under one later clip a Short.
ORDER: 44, 45 -> A (+ B) in batch 2 -> secondlook, Job 54 -> C -> D -> E. A does not wait for D: a wrong clip in between is caught only by the film judge, as today.

## 5 TESTS
New, red before / green after: tests/test_p1_open.py: every_shot_that_starts_before_9s_is_a_clip (12, 15, 17, 20 scenes; money 15, 25, 40 s) | long_opening_scene_becomes_two_pictures | later_clips_spread_after_the_opening | switch_off_is_todays_plan. tests/test_p1_share.py: share_rises_when_money_is_left | never_under_3_never_over_12 | a_walked_january_never_passes_the_room | early_shorts_do_not_eat_late_ones | carry_does_not_thin_the_share | long_door_shut_keeps_one_long_not_four | the_cap_and_the_count_are_untouched | no_short_of_the_plan_card_while_openings_are_paid. tests/test_p1_credit.py: a_claim_alone_counts_0 | proof_counts_35_days | no_ultra_no_change. D: frozen_clip_is_retaken_once | two_fails_later_is_a_still | two_fails_opening_is_never_a_pan | unread_look_keeps_the_clip.
Existing tests that pin what moves: on a scratch copy with A's first three functions in (not B-E, not yields, not the long-video line), 55 tests of 7 files ran: 53 green, 2 red, both green on main (MEASURED): tests/test_s1d_money.py::test_the_month_plan_prices_a_d_short_as_made (:46, the "1 to 5 clips" formula) and tests/test_s1d_plan.py::test_a_d_clip_is_planned_in_its_kinds_own_seconds (:84-87, the budget is the cell). Both are rewritten to the new rule. NOT RUN to the end (time): test_s1d_clips, s1d_picks, s1e_picks, s1e_hears, s1d_whole, third_t9, pr14_short_pictures, m_allin_tap, format_c:232, mend_11dec:463, and the whole suite.
tools/rehearsal.py and checks.yml name no clip count (grep, CHECKED).

## 6 MONEY AND TIME
Rows = first-try 85 / 70 / 50%. Cells = kept clips a Short, opening's 3 first. Under 3 = NOT every opening is paid. Arithmetic: base Rs 271.3 a Short in January (281.7 to 10 Jan, 265.7 after; pull request 45's 13 looks in), Rs 22.56 a take (20.48 clip + 0.59 sound + 1.5 look), long video Rs 653 x 1.1 (C7's flat look, INFERRED), reserve 300, winner part 900 already out of the room.
| JANUARY, room Rs 11,440, NO credit | 0 long | 1 long | 4 long |
|---|---|---|---|
| 18 Shorts | 12 / 10.8 / 7.7 | 11.6 / 9.5 / 6.8 | 7.1 / 5.8 / 4.2 |
| **23 Shorts** | 8.0 / 6.6 / 4.7 | **6.9 / 5.6 / 4.0** | 3.3 / 2.7 / 2.0 |
| 27 Shorts | 5.3 / 4.4 / 3.1 | 4.3 / 3.6 / 2.5 | 1.3 / 1.1 / 0.8 |
| 31 Shorts | 3.3 / 2.7 / 2.0 | 2.4 / 2.0 / 1.4 | 0 |
| BONUS: the same with Rs 4,680 PROVEN | | | |
| 23 Shorts | 12 / 12 / 9.2 | 12 / 12 / 8.5 | 11 / 9.0 / 6.5 |
| **27 Shorts** | 11.9 / 9.8 / 7.0 | **10.9 / 8.9 / 6.4** | 7.8 / 6.5 / 4.6 |
| 31 Shorts | 9.0 / 7.4 / 5.3 | 8.1 / 6.7 / 4.8 | 5.5 / 4.5 / 3.2 |
- With a 10% margin on the Shorts too (the code puts none): 23 Shorts, 1 long = 5.3 / 4.4 / 3.1. The opening still holds.
- At today's long-video price (Rs 1,108) 1 long = 6.0 / 5.0 / 3.5 and 4 long = 0. So no second long video in January before C7's cheaper look AND the proven credit.
- The figure-free pictures from the cheap maker (cell SHORT_PLAIN_UNDER_MOVING, add "2027-01"; his "a little lower" of item 1005) free Rs 28 a Short = one clip more. Never for an opening shot.
WHY 23: (1) every opening pays even at 50%; (2) small channels that broke did so at upload 21 in the middle, 20 of 27 inside 30 (outliers_twins.md:26): with about 9 in December the 21st upload falls near 16 January at 23, near 14 at 27, near 12 at 31, so more Shorts buy days, not a new chance; (3) CORRECTION TO THE BRIEF: the same file, line 265, says channels that did NOT break posted as much (6.5 against 7 in the week), "posting volume does not separate them". So tries are needed but do not decide; the opening should not pay for them.
| Other months | clips a Short |
|---|---|
| DECEMBER after his tap (13,743): 12 Shorts / 18 | 12 / 12 / 12 and 12 / 12 / 10.3 |
| DECEMBER before his tap (6,315): 6 / 9 / 12 Shorts | 12 all; 12 / 12 / 8; 8.3 / 6.8 / 4.9 |
| FEBRUARY, no credit, 12 Shorts (12,340): 0-1 long / 4 long | 12 all / 12 / 12 / 11 |
What December can still make: first three one a day, then at most 3 a day (makeup.py:95): Resume on 26 Dec = at most 12, 27 = 9, 28 = 6. The rest is carried. What December has already spent: NOT READ.
SETTINGS: December as built; January 23, 1 long, plain pictures from the cheap maker; February 12 and up to 4 long.
Once: A, B, C cost Rs 0 to prove (offline). D and E need the sample of section 8. GitHub: free while public.

## 7 WHAT IT COULD BREAK, AND WHAT HOLDS IT
- HIS RS 20,000: no cap cell is touched; the share is cut from production_room_inr, already under the cap; _budget_ok and the money stop still ask before each Short. Cost_Log prices what is bought.
- QUANTITY: no count is lowered. The carry stays. The 23rd Short may be refused only when the opening cannot be paid.
- 4 LONG VIDEOS A MONTH (item 547): money for one is kept while their door is shut (pull request 44). The day "long" is judged, all of them are kept again and the clips a Short fall by the table. He must be told this in one line.
- THE JOB'S TIME: 12 clips and a look each inside the Short's job limit: NOT CHECKED. The builder times one fake run and reads PICTURE_EYE_LEFT_MIN's rule before D.
- RATE LIMITS of fal at 12 clips in a row: NOT CHECKED.
- FILM JUDGE: its gate records motion only; more clips cannot fail it by a number. More moving faces means more chances of a fault, which is why D follows.
- OTHER FORMS, the long opening: untouched (SHORT_CLIP_S_MAX). dash.py:338 and governor.py:914 say clip seconds in words: check both sentences.
- AFTER 10 JANUARY: every rule reads the Sheet and the Cost_Log; no session, laptop or Ultra is asked.

## 8 THE PROOF FOR HIS EYE, AND OPEN FOR FABLE
AT RS 0, MADE: p1_samples/A_today_1_clip.mp4, B_planned_share.mp4, C_side_by_side_left_today_right_planned.mp4 (14.3 s, 1080x1920, H.264, 4-7 MB), tile.jpg. The tornado scene of 18 Dec with its own voice: A = 1 of 4 scenes moves, B = 3 of 4. SEEN as a tile: in B the dust and big leaves cross the man and the grass whips; in A the same pictures only grow. HONEST LIMITS: we own usable clips of two scenes only, so scenes 1 and 2 share a picture and scene 3 is a still in both; the stills use a flat push, not the pipeline's depth move; my own captions; not played, not heard. Because scene 3 is a pan in the opening, B is not yet the new rule.
PAID, the cheapest honest one: that same opening as 6 shots in 10 s from stills we own (V1.fig2, fig3, fig4, fig5, P.goog1, P.goog2): 2 HeyGen (fig3, fig4) + 4 H3 Turbo 1.5 s, with C's words = Rs 83, at most Rs 166 with every retake. It answers three things at once: the new words, the 1.5 s kind, 6 pictures against 3. The sample-maker allows no further run for that card, so it needs a new card; whether December's money holds it before his tap is NOT CHECKED.
1. 23 in January without the credit, 27 once proven? Mine: yes; 31 never without it.
2. Share without the carry (carried Shorts are made only from what is left)? Mine: yes; else a slow December thins every January opening.
3. One long video kept while their door is shut, not 0 or 4? Mine: one; it is the film that must be judged.
4. Opening fails three takes: not posted, B1's remake once? Mine: yes; items 768 and 1005 leave no other end.
5. May scene 0's clip also start 0.4 s in, so frame 1 is already moving? It changes the checked frame 1 and the loop. Mine: test it in the paid sample first.
6. The 2-clip opening of a 12-scene Short (6 shots, 2 pictures): ask the writer for a third picture inside 9 s? Mine: yes, in E, not before.

## 9 OWNER DESK 3'S ADDENDUM, 22 Dec 2026, 03:35 UTC (after the beat sheet, items 1006-1007; for Fable to rule with the rest)
1. THE CLASH: the beat sheet's row 4 asks at least 5 DIFFERENT pictures in the first 9 s, every one moving. The pick above (way a) shows 3 pictures cut into 6 shots. Section 6's own evidence for row 4 is WEAK (13 pairs to 2), but it is the strongest lean we have, and 5 different set-ups are what the watched tops show.
2. DESK'S PICK: way e's PICTURES with way a's KIND until the cheap kind has passed his eye: 5 opening shots of 1.5-2.0 s, each its own picture and its own HeyGen clip (the kind his samples showed), cut from the clip's best window, not from its first half second (HeyGen starts slowly: 0.15-0.33% a frame, then 0.5-0.9% after 1.5 s; scene 0 keeps its checked first frame). Cost: 5 x 22.6 + the two extra pictures = about Rs 125 an opening against 68 (INFERRED from the table above).
3. WHAT IT DOES TO THE COUNT (table of section 6, clips a Short): December after his tap: nothing, 10-12 clips are there. January, 23 Shorts, 1 long, no credit: 6.9 / 5.6 / 4.0 clips at 85 / 70 / 50%: the opening is paid at 70%, later shots stay stills; at 50% it falls to 4. So the cell is SHORT_OPEN_CLIPS "5" with a hard floor of 3 (under 5 the row is told as missed and held by the beat gate's rule Fable picks; under 3 the money door refuses).
4. So pull request E (the 1.5 s kind) is January's money saver and moves up: it needs the paid sample of section 8 (Rs 83, at most 166), which does NOT fit December's growth room beside the stills proof (about Rs 54 left, INFERRED). It fits after his Rs 20,000 tap. Not started without his word.
5. BUILT AHEAD: A and B are built now, before Fable's ruling, because every number Fable may change (9 s, 5, 3, 12, 23) is a cell or one constant. Fable's ruling then changes figures, not code.
QUESTIONS ADDED: 7. Five pictures from HeyGen now (Rs 125), or three until the cheap kind is seen (Rs 68)? Mine: five. 8. When January's money pays 3 or 4 but not 5: publish with the miss written on the card, or wait? Mine: publish (tries count, item 1005); December and the trial Short must meet 5.
AUTHOR'S CHECK OF SECTION 9 (MEASURED, section 6's arithmetic, opening = 5 HeyGen + 2 more pictures = Rs 125): January, no credit, 1 long, clips in all at 85 / 70 / 50%: 23 Shorts 6.4 / 5.3 / 3.8; 21 Shorts 8.0 / 6.6 / 4.7; 27 Shorts 3.9 / 3.2 / 2.3. Five fit at 23 down to a 70% first-try rate, with almost nothing after the opening. Two things A must then hold: scenes 2 and 3 cut into two rows each with its own picture (three lines in shortab.plan, no shorts2.py), and the hard floor of 3 as a cell of its own, since motion_clips clamps at SHORT_OPEN_CLIPS. "Cut from the clip's best window" is _assemble in shorts2.py, so it comes with C, not with A.
THE MONTH'S SUM WITH THREE AND WITH FIVE OPENING PICTURES (desk 3, 22 Dec 03:58 UTC; computed from section 6's own figures, two extra pictures at 5.89 each for five; the three-picture column gives section 6's table back, so the method is the same). Kept clips a Short, and in brackets what is left for LATER shots, at 85 / 70 / 50% first tries, one long video:
| January | three pictures | five pictures |
|---|---|---|
| 23 Shorts, no credit | 6.9 / 5.6 / 4.0 (3.9 / 2.6 / 1.0) | 6.4 / 5.3 / 3.8 (1.4 / 0.3 / NOT PAID) |
| 27 Shorts, no credit | 4.3 / 3.6 / 2.5 (1.3 / 0.6 / NOT PAID) | 3.9 / 3.2 / 2.3 (NOT PAID at any rate) |
| 31 Shorts, no credit | NOT PAID at any rate | NOT PAID at any rate |
| 23 Shorts, Google's credit proven | 14.5 / 12.0 / 8.5 before the limit of 12 | 14.1 / 11.6 / 8.3 before the limit of 12 |
| 27 Shorts, Google's credit proven | 10.9 / 8.9 / 6.4 | 10.4 / 8.6 / 6.1 |
SO, CORRECTED: "January just holds five" is true only at 23 Shorts and a first-try rate of 70% or better, and then nearly every later shot stays a still. That rate is NOT MEASURED with the pipeline's own words. December holds five either way (after his tap). A middle road for Fable: five in December and the trial, three in January until the cheap 1.5 s kind has passed his eye; the FIRST shot counts most (help desk 3) and is a clip in every case.
