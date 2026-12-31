# THE FIT AGAIN, AFTER HIS ONE TAP - JOB 34A A2, A3, A4 (19 Dec 2026)

Every figure below is RAN unless it says READ or INFERRED. Rupees, whole numbers, a dollar at Rs 117.

## 1. How it was measured

- The code: this branch with JOB 34A A1's one tap (the commit before this paper). A dollar counts at Rs 117 everywhere.
- The Sheet: the same seeded test Sheet as DUET/FIT_JOB_34.md - every cell as the code ships it, plus the nine cells the desk saw on 18 Dec
  (tests/test_m_allin_tap.py, HIS_SHEET_18DEC) and the Claude credit line open to 10 Jan. Form D = 100. The owner's live Sheet was NOT READ by this chat.
- The tap: made as a tap is made (allin.card, then the dashboard's answer) with the clock planted on 19 Dec 12:00 UTC.
- December's spend to date: the desk's reading (Rs 1,783 booked 2 to 18 Dec at Rs 99, about Rs 2,107 at Rs 117) was planted as ONE Cost_Log row of
  Rs 2,107 dated 10 Dec. No December long video and no December Short is counted as made.
- The command: `WI_FAKE=1 python -m pytest tests/test_zz_fit34a.py -q -s`, last line "2 passed in 3.22s"; it printed 21 rows. That file only prints
  and is NOT in the repository (it plants the Shorts count and the spend).
- Columns as in DUET/FIT_JOB_34.md section 2. New here: each row is given at form D's own hero length (25 s a Short) AND with every Short's hero
  clip at the 5 s floor; "Google-billed lines" = section 4's wholly Google-billed lines times the month's counts.

## 2. A1 - WHAT THE ONE TAP WRITES NOW (RAN on the seeded Sheet)

| cell | before | after the one tap |
|---|---|---|
| BUDGET_ALL_IN_INR | 6500 | 13500 |
| GITHUB_MONTH_MOST_INR | 125 | 2790 |
| BUDGET_FLOOR_INR and BUDGET_CEILING_INR | 6375 | 10710 |
| MONTH_CAP_OVERRIDES | 2026-12=7775,2027-01=9260 | 2026-12=15203 (January's entry is taken out) |
| ELEVEN_MONTH_USD | 10 | 20 |
| CREDIT_FLOOR_INR (only while the Claude lane is open) | 2970 | 990 |
| CREDIT_COVER_MONTH_MAX_INR (only while the lane is open) | 3300 | 22410 on the seeded line of USD 200 |

- The months then read: December 15,203; January 10,710; February 10,710 (governor.cap_inr).
- GitHub's most, READ: DUET/JOB26/TAP_FIGURES.md section 1 (branch duet-jobs) makes 2,360 from "the highest month's gross machine-time line in the
  plan's bad case (January 2,348, February 2,289, March 2,357)" and, in the same table, counts December's USD 41 as Rs 4,059 - that is Rs 99 a dollar.
  Machine time is counted in dollars (whatifs/machine_time.py:163, MACHINE_LIMIT_USD; whatifs/core.py:1291). The plan's own paper
  (NOTES/PLAN_20K_18DEC.md) is on no branch, so the bad case was NOT RUN again here. INFERRED: 2,360 is dollars counted at Rs 99;
  2,357 x 117 / 99 = 2,785.5, typed as 2,790; the cells become 13,500 - 2,790 = 10,710 (governor.py:774, cells_most_inr).
- The credit's cover, READ: whatifs/org/finance.py:215 (credit), :234 (lane), :239 (cover: at most CREDIT_COVER_MONTH_MAX_INR a month) and
  whatifs/governor.py:293 (own_spend_inr takes the cover off his spend). The tap sets the cover to what the month already covered plus the credit's
  rest above the new floor, never past the credit line less CREDIT_FLOOR_INR, and never lower than it was (whatifs/allin.py:84, _answer; :136, _lane_open).
  With no open lane, or after 10 Jan, both cells stay as they are.
- CREDIT_AHEAD_ON stays OFF: Claude's calls stay at list price inside the plan (whatifs/governor.py:401).
- There is no second tap any more: its kind, card, cells and tests are gone (whatifs/allin.py, notify.py, plain.py, manage.py, core.py).

## 3. A2 - DECEMBER MAKES JANUARY'S FIRST SHORTS: THE ROAD DOES NOT EXIST (READ) - typing STOPPED, the count is in section 5

- whatifs/shorts2.py:133 (cadence) and :155 - `if month >= per_m: return False`: once the month's count is made, no further Short is made that month.
- whatifs/shorts2.py:285 (room_for_one) asks the money of the CURRENT month for a Short of the current month; whatifs/shorts2.py:240
  (made_this_month) books a Short to the month of its own row.
- whatifs/makeup.py:22 (carried), :192 (short_left_over), :204 (month_count), :363 (turn): the buffer the code has runs the OTHER way - what a month
  owed and did not make is carried FORWARD into the next month. Nothing makes a later month's Short early.
- whatifs/release.py:601 and :879: the release rule is asked at the moment a Short is sent; there is no state "made, held for its own day next month".
- What the road would need (more than a small change, so nothing was typed): (1) a term in the cadence that lets December make Shorts beyond its count
  while its free room holds them; (2) a held state for such a Short, sent on its own January day through the calibrated gate and the public door, never
  before; (3) the Short's cost booked to December while its count is January's (made_this_month, month_count and the push's count read the row's own
  month today); (4) January's plan, cadence and bridge pricing its count less the k already made; (5) a test for each. The money side of it is
  measured below as k.

## 4. A3 - GOOGLE'S LINES (governor.plan_parts reads costguard.lines; rupees at Rs 117; "Google" = billed by Google, wholly)

One form-D Short: Rs 368.65 at its own 25 s of hero clip (Rs 284.40 at the 5 s floor).

| line | seller | Rs | price read at | billed by Google |
|---|---|---|---|---|
| hero_clips, 25 s x 4.095 | fal (HeyGen Video 1) | 102.38 (20.48 at 5 s) | whatifs/costguard.py:186; whatifs/samplekinds.py:14 | no |
| pictures, 21 x 7.02 | Google (the picture kind pic_google; counted at the dearer maker) | 147.42 | whatifs/costguard.py:165; whatifs/samplekinds.py:12 | YES |
| writing | Anthropic (the writer) and Google (the blind jury's first seat) | 45.00 | whatifs/costguard.py:371; whatifs/models.py:718 | mixed, not split by the line |
| voice | ElevenLabs through fal | 16.85 | whatifs/costguard.py:173 and :87 | no |
| look | Anthropic | 13.00 | whatifs/costguard.py:442 | no |
| psyche_tags | Anthropic | 1.00 | whatifs/costguard.py:217 | no |
| stranger | Google (Gemini Pro watches the film) | 5.12 | whatifs/costguard.py:438 | YES |
| stranger_ear | Google (Gemini Pro) | 4.17 | whatifs/costguard.py:439 | YES |
| short_localize, 2 x 2.00 | Anthropic | 4.00 | whatifs/costguard.py:375 | no |
| clip_sound, 25 s x 0.117 | fal | 2.93 (0.59 at 5 s) | whatifs/costguard.py:249; whatifs/core.py:1567 | no |
| short_hook_score | Google (Gemini Flash) | 0.54 | whatifs/costguard.py:379 | YES |
| film_judge, 2 x 5.12 | Google (Gemini Pro) | 10.24 | whatifs/costguard.py:384 | YES |
| challenger_calls | Anthropic | 13.00 | whatifs/costguard.py:235 | no |
| short_first_line_jury | the jury: Google first, Anthropic behind | 3.00 | whatifs/costguard.py:240 | mixed, not split by the line |

Wholly Google-billed in one form-D Short: Rs 167.49 (pictures 147.42, stranger 5.12, stranger_ear 4.17, short_hook_score 0.54, film_judge 10.24).
The two mixed lines (Rs 48.00) hold Gemini calls the line does not split. From January a plain picture can be bought from fal instead
(whatifs/looks.py:38): the plan still counts all 21 at Google's price.

One long video: Rs 1,108.10 (Rs 1,218.91 with its safety margin).

| line | seller | Rs | price read at | billed by Google |
|---|---|---|---|---|
| hero_clips, 20 s | fal (the clip market's hero) | 81.90 | whatifs/costguard.py:402 | no |
| start_frames, 4 | Google's image model | 31.36 | whatifs/costguard.py:403; whatifs/core.py:934 | YES |
| stills, 83 | fal (FLUX) | 58.27 | whatifs/costguard.py:404; whatifs/core.py:499 | no |
| living_clips, 88 s | fal | 360.36 | whatifs/costguard.py:397 | no |
| key_art, 2 | fal | 18.72 | whatifs/costguard.py:406 | no |
| voice | ElevenLabs | 151.63 | whatifs/costguard.py:408 | no |
| writing | Anthropic and Google | 166.00 | whatifs/costguard.py:409 | mixed, not split by the line |
| thinking | Anthropic and Google | 40.00 | whatifs/costguard.py:410 | mixed |
| room_extras | Anthropic and Google | 20.00 | whatifs/costguard.py:411 | mixed |
| hook_lab | Anthropic | 4.00 | whatifs/costguard.py:412 | no |
| psyche_tags | Anthropic | 1.00 | whatifs/costguard.py:217 | no |
| challenger_calls, 2 | Anthropic | 26.00 | whatifs/costguard.py:235 | no |
| palace | Anthropic and Google | 22.00 | whatifs/costguard.py:420 | mixed |
| probe | Google (Gemini Flash) and Anthropic, half each | 0.50 | whatifs/costguard.py:421 | mixed |
| floor | 2 Gemini Pro and 2 Anthropic watchers | 40.00 | whatifs/costguard.py:423 | mixed |
| stranger | Google (Gemini Pro) | 5.83 | whatifs/costguard.py:438 | YES |
| stranger_ear | Google (Gemini Pro) | 4.39 | whatifs/costguard.py:439 | YES |
| look | Anthropic | 13.00 | whatifs/costguard.py:442 | no |
| drawn_scenes | Anthropic | 9.50 | whatifs/costguard.py:447 | no |
| drawn_judge | Google (Gemini Pro) | 15.00 | whatifs/costguard.py:449 | YES |
| drawn_turn | Google (Gemini Pro) | 5.00 | whatifs/costguard.py:451 | YES |
| cite_again, 3 calls | Anthropic and Google | 18.00 | whatifs/costguard.py:455 | mixed |
| clip_sound, 108 s | fal | 12.64 | whatifs/costguard.py:249 | no |
| comment_mining | Anthropic and Google | 1.50 | whatifs/costguard.py:505 | mixed |
| variety_rewrite | Anthropic and Google | 1.50 | whatifs/costguard.py:507 | mixed |

Wholly Google-billed in one long video: Rs 61.58 (start_frames 31.36, stranger 5.83, stranger_ear 4.39, drawn_judge 15.00, drawn_turn 5.00).
The mixed lines (Rs 309.50) hold Gemini calls the lines do not split.
Whether his Ultra's Google credit can pay any of these is the desk's to check; nothing here says it can.

## 5. A4 - THE FIT AFTER THE ONE TAP (form D = 100; the sound library full and empty give the same figures)

### 5a. The whole month, as if nothing were made or spent yet

| month, count | cap | room | whole plan (own 25 s / 5 s floor) | gap (own / floor) | smallest cap that carries it (own) | what the code's own bridge does | Google-billed lines in the plan |
|---|---|---|---|---|---|---|---|
| December, 4 long + 12 Shorts (the count the plan prices) | 15,203 | 13,743 | 9,299 / 8,288 | -4,144 / -5,154 | 11,060 | fits | 2,256 |
| December, 4 long + 18 Shorts | 15,203 | 13,743 | 11,511 / 9,995 | -1,932 / -3,448 | 13,280 | fits | 3,261 |
| January, 4 long + 23 Shorts, none made ahead | 10,710 | 8,900 | 13,354 / 11,417 | +4,754 / +2,817 | 15,470 | does NOT fit: Rs 2,517 short even at 5 s a Short | 4,099 |
| January, 4 long + 27 Shorts, none made ahead (the code's own count) | 10,710 | 8,900 | 14,829 / 12,555 | +6,229 / +3,955 | 16,940 | does NOT fit: Rs 3,655 short even at 5 s a Short | 4,769 |
| February, 4 long + 12 Shorts | 10,710 | 9,800 | 8,993 / 7,982 | -507 / -1,518 | 10,210 | fits | 2,256 |

- room = the cap less maintenance Rs 100, the earmark Rs 200, the organisation's caps Rs 610 and the push's winner part (Rs 550 in December, Rs 900
  in January, 0 in February).
- December: on 19 Dec the plan itself prices 12 Shorts (governor.push_shorts: what the push's rate can still make in the days left, never under the
  plan's 12), while the cadence's count for December reads 18 (makeup.month_count). Both rows are given.
- January: the code itself prices 27 Shorts while the push runs, so "the code as it stands" is the 27 row.

### 5b. December from 19 Dec, with Rs 2,107 already spent (governor.month_fit)

| December from 19 Dec, Rs 2,107 spent | still to make | needs (own 25 s / 5 s floor) | room left | free (own / floor) | k = Shorts for January the free room buys (own / floor) | Google-billed lines still to buy |
|---|---|---|---|---|---|---|
| as it stands: 12 Shorts | 2 long + 12 Shorts | 6,987 / 5,976 | 11,636 | 4,649 / 5,660 | 12 / 19 | 2,133 |
| at 18 Shorts | 2 long + 18 Shorts | 9,199 / 7,683 | 11,636 | 2,437 / 3,953 | 6 / 13 | 3,138 |

- 2 long videos, not 4: on 19 Dec the month has 2 publishing days left and the money check counts no more long videos than that
  (governor.py:390, month_fit; governor.py:368, episodes_left_this_month).
- k = the free room divided by one form-D Short at that row's hero length (Rs 368.65 at 25 s, Rs 284.40 at 5 s), whole Shorts. The "5 s floor"
  figures assume December's own Shorts are made at the floor too.
- The code does not make these k Shorts today (section 3). k is what the money would hold.

### 5c. January at 23 and at 27 Shorts with its 4 long videos, the first k made in December

| January (cap 10,710, room 8,900), 4 long videos | Shorts January still makes | whole plan (own 25 s / 5 s floor) | gap (own / floor) | smallest cap that carries it (own) | what the code's own bridge does | Google-billed lines in the plan |
|---|---|---|---|---|---|---|
| 23 Shorts, 0 made in December | 23 | 13,354 / 11,417 | +4,754 / +2,817 | 15,470 | does NOT fit: Rs 2,517 short even at 5 s a Short | 4,099 |
| 27 Shorts, 0 made in December | 27 | 14,829 / 12,555 | +6,229 / +3,955 | 16,940 | does NOT fit: Rs 3,655 short even at 5 s a Short | 4,769 |
| 23 Shorts, 6 made in December | 17 | 11,143 / 9,711 | +2,543 / +1,111 | 13,260 | does NOT fit: Rs 811 short even at 5 s a Short | 3,094 |
| 27 Shorts, 6 made in December | 21 | 12,617 / 10,848 | +4,017 / +2,248 | 14,730 | does NOT fit: Rs 1,948 short even at 5 s a Short | 3,764 |
| 23 Shorts, 12 made in December | 11 | 8,931 / 8,004 | +331 / -596 | 11,050 | fits only with every Short's hero clip cut to 20 s | 2,089 |
| 27 Shorts, 12 made in December | 15 | 10,405 / 9,142 | +1,805 / +542 | 12,520 | does NOT fit: Rs 242 short even at 5 s a Short | 2,759 |
| 23 Shorts, 13 made in December | 10 | 8,562 / 7,720 | -38 / -880 | 10,680 | fits | 1,921 |
| 27 Shorts, 13 made in December | 14 | 10,037 / 8,857 | +1,437 / +257 | 12,150 | fits only with every Short's hero clip cut to 5 s and Rs 257 of the reserve | 2,591 |
| 23 Shorts, 19 made in December | 4 | 6,350 / 6,013 | -2,250 / -2,587 | 8,470 | fits | 916 |
| 27 Shorts, 19 made in December | 8 | 7,825 / 7,151 | -775 / -1,449 | 9,940 | fits | 1,586 |
| 23 Shorts and 5 carried from December (P1) | 28 | 15,198 / 12,839 | +6,598 / +4,239 | 17,310 | does NOT fit: Rs 3,939 short even at 5 s a Short | 4,936 |
| 27 Shorts and 5 carried from December (P1) | 32 | 16,672 / 13,977 | +8,072 / +5,377 | 18,790 | does NOT fit: Rs 5,077 short even at 5 s a Short | 5,606 |

- k = 12 and 19: December as it stands (12 Shorts), at its own hero length and at the floor. k = 6 and 13: December at 18 Shorts, the same two ways.
- The Shorts made in December are counted against December's money (5b) and are taken off January's count here; nothing else of January changes.

### 5d. December's Shorts not all made by 31 Dec (P1, RAN: makeup.turn on 1 Jan)

- Planted: December's count 18 (as the cadence reads it), 13 made by 31 Dec. On 1 Jan the turn carries 5 Shorts and 2 long videos; January's count
  reads 32 (the push's 27 + 5); the owed-money figure for the 5 is Rs 1,422 (5 Shorts at the price the plan then counts for one, the 5 s floor).
- What January then carries is the last two rows of 5c: 23 + 5 is Rs 3,939 short even at the floor, 27 + 5 is Rs 5,077 short.

### 5e. February

- 12 Shorts and 4 long videos fit: Rs 507 free at form D's own hero length, Rs 1,518 at the floor (5a, last row). Google-billed lines: Rs 2,256.

## 6. January at 23 does not fit at form D's own hero length unless at least 13 Shorts were made in December

- The gap at the own hero length: Rs 4,754 with none made ahead; Rs 2,543 with 6; Rs 331 with 12 (the code then cuts every Short's hero clip to 20 s
  and fits); with 13 it fits with Rs 38 free.
- The hero-clip tools in the code's price table, READ (whatifs/core.py:1534, CLIP_MODELS; the hero is the cell FAL_HERO_MODEL, whatifs/core.py:527;
  the price of a second is the row's size, whatifs/clips.py:60). No tool was switched.

| tool (seller fal) | the size the row buys | USD a second | Rs a second at 117 | other sizes in its row (USD a second) |
|---|---|---|---|---|
| HeyGen Video 1 - the hero today | 768p | 0.035 | 4.10 | 480p 0.02; 1080p 0.075; 2k 0.075 |
| MiniMax H3 (768p) | 768P | 0.06 | 7.02 | 480P 0.05; 2K 0.13; 4K 0.16 |
| MiniMax H3 Max | 768P | 0.08 | 9.36 | 480P 0.05; 1080P 0.16 |
| PixVerse V6 | 720p | 0.045 | 5.27 | 360p 0.025; 540p 0.035; 1080p 0.09 |
| Kling 3.0 Omni (Standard) | one size | 0.084 | 9.83 | none |

- The sample kinds' own clip bounds, READ (whatifs/samplekinds.py:14-18; a bound is the most ONE call may cost): HeyGen 768p 5 s USD 0.175
  (0.035 a second, Rs 4.10); H3 Max 768p 3 s USD 0.35 (0.117 a second, Rs 13.65); H3 Max Turbo 768p 3 s USD 0.15 (0.05, Rs 5.85) and 2 s USD 0.09
  (0.045, Rs 5.27); Gemini Omni 720p 3 s USD 0.25 (0.083 a second, Rs 9.75; billed by Google).
- No tool in either table is cheaper a second than the hero at the size it buys today.

## 7. What the figures say (facts; the rulings are the desk's)

- After the one tap December fits at 12 and at 18 Shorts, with Rs 2,107 spent: Rs 4,649 (12) or Rs 2,437 (18) stays free at form D's own hero length.
- That free room would buy 12 of January's Shorts (December at 12) or 6 (December at 18) at the own hero length; 19 or 13 at the 5 s floor.
- January at 10,710 carries neither 23 nor 27 Shorts by itself, not even at the floor (Rs 2,517 and Rs 3,655 short).
- January at 23 fits at the own hero length when 13 or more are made in December, and with the clip cut to 20 s when 12 are. Only "December as it
  stands" reaches that (k = 12 at the own length, 19 at the floor). With December at 18 Shorts, k = 6 at the own length leaves January at 23 Rs 811
  short even at the floor; k = 13 (everything at the floor) fits.
- January at 27 fits with 19 made in December; with 13 it fits only at the 5 s floor and on Rs 257 of the reserve; with 12 it is Rs 242 short at the floor.
- If December leaves 5 Shorts unmade, January is Rs 3,939 (23 + 5) or Rs 5,077 (27 + 5) short at the floor.
- February fits.
- The code cannot make January's Shorts in December today (section 3): the k figures are money only.
