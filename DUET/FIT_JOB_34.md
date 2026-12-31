# THE FIT AT RS 117 A DOLLAR - JOB 34 Z1 (19 Dec 2026)

Every figure below is RAN unless it says READ. Rupees, whole numbers.

## 1. How it was measured

- The code: this branch at abd0481 with E4's kept work (branch duet/stage1-e4, 86c39b6) merged in a scratch copy - a dollar counted at Rs 117 everywhere.
- The Sheet: a seeded test Sheet - every cell as the code ships it, plus the nine cells the desk saw on 18 Dec (tests/test_m_allin_tap.py, HIS_SHEET_18DEC:
  cap overrides 2026-12 = 7,775 and 2027-01 = 9,260, BUDGET 6,375, the push on, the Claude credit line open to 10 Jan). The owner's live Sheet was NOT READ.
- The taps: made as a tap is made (allin.card, then the dashboard's answer), the clock planted on 19 Dec, 1 Jan and 1 Feb. Nothing is counted as already made or
  already spent in a month, except where a line says "from 19 Dec".
- The plan: governor.plan_parts - 4 long videos and the month's Shorts, every moving second at the hero clip's price (USD 0.035 a second), every tool on.
- The command: `WI_FAKE=1 python -m pytest tests/test_zz_fit_measure.py -q -s`, last line "2 passed in 7.09s"; it printed 34 rows. That file only prints and
  is NOT in the repository (it plants the Shorts count, see section 6). Z2's test is to pin the after-tap figures in the repository.

## 2. What each column is

- cap: the month's cap after the tap named (governor.cap_inr).
- room: what the plan may use (governor.month_room_inr) = the cap less maintenance Rs 100, the earmark Rs 200, the organisation's caps Rs 610 and the push's
  winner part (Rs 550 in December, Rs 900 in January, 0 in February).
- whole plan: the long videos with their safety margin, the Shorts, every moving second at the hero's price. "a / b" = the sound library full / empty
  (empty adds the month's sound line, USD 1.5). One figure = both the same.
- gap: whole plan + the month's reserve (Rs 300) less the room. A minus sign = that much room is free. A plus sign = that much is missing.
- smallest cap that carries it: governor.month_need_inr.
- the bridge: what governor.yields does by itself - first the month's reserve, then every Short's hero clip is shortened, never under 5 s. The count of
  videos is never reduced by it.

## 3. FORM D = 100 (stage 1's Short) - the library full and empty give the same figures

One form-D Short as the plan counts it: Rs 368.65 (Rs 284.4 with its clip at the 5 s floor). One long video with its margin: Rs 1218.91
(Rs 1190.31 in February; INFERRED why: the Claude credit line ends on 10 Jan and a long video's Claude lines read Rs 170 in February against Rs 196).

### 3a. AFTER THE RS 20,000 TAP (overrides 2026-12 = 13,140, 2027-01 = 8,340; then the cells, 11,140)

| month, count | cap | room | whole plan | gap | smallest cap that carries it | what the code's own bridge does |
|---|---|---|---|---|---|---|
| December, 4 long + 12 Shorts | 13,140 | 11,680 | 9,299 | -2,081 | 11,060 | fits |
| January, 4 long + 12 Shorts | 8,340 | 6,530 | 9,299 | +3,069 | 11,410 | does NOT fit: Rs 1,758 short even at 5 s a Short |
| January, 4 long + 23 Shorts | 8,340 | 6,530 | 13,354 | +7,124 | 15,470 | does NOT fit: Rs 4,887 short even at 5 s a Short |
| January, 4 long + 27 Shorts | 8,340 | 6,530 | 14,829 | +8,599 | 16,940 | does NOT fit: Rs 6,025 short even at 5 s a Short |
| February, 4 long + 12 Shorts | 11,140 | 10,230 | 8,993 | -937 | 10,210 | fits |

- December from 19 Dec with nothing made (governor.month_fit): 2 long videos and 12 Shorts still to make need Rs 6,987; Rs 4,693 stays free.
  What December has really made and spent was NOT READ.
- January: the code itself prices 27 Shorts while the push runs (governor.push_shorts), so "the code as it stands" is the 27 row.

### 3b. AFTER THE SECOND TAP "My Claude credit pays" (2026-12 = 15,940; January's entry removed, so January reads 11,140)

| month, count | cap | room | whole plan | gap | smallest cap that carries it | what the code's own bridge does |
|---|---|---|---|---|---|---|
| December, 4 long + 12 Shorts | 15,940 | 14,480 | 9,299 | -4,881 | 11,060 | fits |
| January, 4 long + 12 Shorts | 11,140 | 9,330 | 9,299 | +269 | 11,410 | fits on the month's reserve |
| January, 4 long + 23 Shorts | 11,140 | 9,330 | 13,354 | +4,324 | 15,470 | does NOT fit: Rs 2,087 short even at 5 s a Short |
| January, 4 long + 27 Shorts | 11,140 | 9,330 | 14,829 | +5,799 | 16,940 | does NOT fit: Rs 3,225 short even at 5 s a Short |
| February, 4 long + 12 Shorts | 11,140 | 10,230 | 8,993 | -937 | 10,210 | fits |

### 3c. BEFORE ANY TAP (the old cells: 7,775, 9,260, then BUDGET 6,375) - what Z2 plans inside until he taps

| month, count | cap | room | whole plan | gap | smallest cap that carries it | what the code's own bridge does |
|---|---|---|---|---|---|---|
| December, 4 long + 12 Shorts | 7,775 | 6,315 | 9,299 | +3,284 | 11,060 | does NOT fit: Rs 1,974 short even at 5 s a Short |
| January, 4 long + 12 Shorts | 9,260 | 7,450 | 9,299 | +2,149 | 11,410 | does NOT fit: Rs 838 short even at 5 s a Short |
| January, 4 long + 23 Shorts | 9,260 | 7,450 | 13,354 | +6,204 | 15,470 | does NOT fit: Rs 3,967 short even at 5 s a Short |
| January, 4 long + 27 Shorts | 9,260 | 7,450 | 14,829 | +7,679 | 16,940 | does NOT fit: Rs 5,105 short even at 5 s a Short |
| February, 4 long + 12 Shorts | 6,375 | 5,465 | 8,993 | +3,828 | 10,210 | does NOT fit: Rs 2,517 short even at 5 s a Short |

## 4. THE OLDER MIX (A 42, B 25, C 33) - for comparison; "a / b" = library full / empty

### 4a. After the Rs 20,000 tap

| month, count | cap | room | whole plan | gap | smallest cap that carries it | what the code's own bridge does |
|---|---|---|---|---|---|---|
| December, 4 long + 12 Shorts | 13,140 | 11,680 | 7,787 / 7,963 | -3,593 / -3,417 | 9,550 / 9,730 | fits |
| January, 4 long + 12 Shorts | 8,340 | 6,530 | 7,340 / 7,516 | +1,110 / +1,286 | 9,460 / 9,630 | fits only with every Short's hero clip cut to 5 s |
| January, 4 long + 23 Shorts | 8,340 | 6,530 | 9,599 / 9,775 | +3,369 / +3,545 | 11,710 / 11,890 | does NOT fit: Rs 1,307 short even at 5 s a Short |
| January, 4 long + 27 Shorts | 8,340 | 6,530 | 10,421 / 10,596 | +4,191 / +4,366 | 12,540 / 12,710 | does NOT fit: Rs 1,792 short even at 5 s a Short |
| February, 4 long + 12 Shorts | 11,140 | 10,230 | 7,481 / 7,656 | -2,449 / -2,274 | 8,700 / 8,870 | fits |

### 4b. After the second tap

| month, count | cap | room | whole plan | gap | smallest cap that carries it | what the code's own bridge does |
|---|---|---|---|---|---|---|
| December, 4 long + 12 Shorts | 15,940 | 14,480 | 7,787 / 7,963 | -6,393 / -6,217 | 9,550 / 9,730 | fits |
| January, 4 long + 12 Shorts | 11,140 | 9,330 | 7,787 / 7,963 | -1,243 / -1,067 | 9,900 / 10,080 | fits |
| January, 4 long + 23 Shorts | 11,140 | 9,330 | 9,599 / 9,775 | +569 / +745 | 11,710 / 11,890 | fits only with every Short's hero clip cut to 20 s |
| January, 4 long + 27 Shorts | 11,140 | 9,330 | 10,421 / 10,596 | +1,391 / +1,566 | 12,540 / 12,710 | fits only with every Short's hero clip cut to 10 s |
| February, 4 long + 12 Shorts | 11,140 | 10,230 | 7,481 / 7,656 | -2,449 / -2,274 | 8,700 / 8,870 | fits |

### 4c. Before any tap

| month, count | cap | room | whole plan | gap | smallest cap that carries it | what the code's own bridge does |
|---|---|---|---|---|---|---|
| December, 4 long + 12 Shorts | 7,775 | 6,315 | 7,340 / 7,516 | +1,325 / +1,500 | 9,110 / 9,280 | does NOT fit: Rs 190 short even at 5 s a Short |
| January, 4 long + 12 Shorts | 9,260 | 7,450 | 7,340 / 7,516 | +190 / +366 | 9,460 / 9,630 | fits only with every Short's hero clip cut to 20 s |
| January, 4 long + 23 Shorts | 9,260 | 7,450 | 9,599 / 9,775 | +2,449 / +2,625 | 11,710 / 11,890 | does NOT fit: Rs 387 short even at 5 s a Short |
| January, 4 long + 27 Shorts | 9,260 | 7,450 | 10,421 / 10,596 | +3,271 / +3,446 | 12,540 / 12,710 | does NOT fit: Rs 872 short even at 5 s a Short |
| February, 4 long + 12 Shorts | 6,375 | 5,465 | 7,034 / 7,209 | +1,869 / +2,044 | 8,250 / 8,420 | does NOT fit: Rs 733 short even at 5 s a Short |

## 5. How the Claude credit is counted in January's 8,340

READ:
- whatifs/allin.py:11 - `OVERRIDES = {"2026-12": "13140", "2027-01": "8340"}`. The figure is typed, not computed (allin.py:10: "the target is these
  constants, never computed or read").
- DUET/JOB26/TAP_FIGURES.md line 12 (branch duet-jobs) gives its make-up: 8,340 + GitHub 2,360 + the Gemini plan 6,500 + the Claude lane's cover 2,800 =
  20,000. So 8,340 = the cells' 11,140 less Rs 2,800: the cover is held OUT of the cap until he says the credit pays.
- whatifs/allin.py:12-13 - the card says so: "Rs 8,340 in January until you tap My Claude credit pays". allin.py:124 and :172 - the second tap removes
  January's entry; allin.py:56 - January then reads the cells (11,140).
- whatifs/governor.py:293 (own_spend_inr) - when money is SPENT, the Claude rows the credit covers are taken off his spend, at most
  CREDIT_COVER_MONTH_MAX_INR a month (whatifs/org/finance.py:239, cover). The cell ships 3,300 (whatifs/core.py:1201); his live value was NOT READ.
- whatifs/governor.py:401 and :900 - when the month is PLANNED, Claude's calls are priced at list price inside the room: CREDIT_AHEAD_ON ships OFF
  (whatifs/core.py:1312).

RAN:
- The Claude lines inside the plan at list price (form D): one long video Rs 196, one Short Rs 58; January's plan carries Rs 1,480 of them at 12 Shorts,
  Rs 2,118 at 23 and Rs 2,350 at 27.
- With CREDIT_AHEAD_ON switched on for the measurement only, the code would take Rs 477 / 683 / 758 off January's need (12 / 23 / 27 Shorts): the credit line ends
  on 10 Jan, so it counts 10 of the month's 31 days. The cell was not changed.

So, in plain words: before the second tap the Claude credit is counted against January twice, both times on the careful side. Rs 2,800 is taken out of
the cap before the plan sees it, and the plan still prices every Claude call at list price inside the 8,340. Nothing of the credit is added to the plan's room.

## 6. What the code cannot price by itself

- A month at 23 Shorts. The plan's count is SHORTS_PER_MONTH (12) or, while the push runs, the push's own count (27 in January: governor.py:595). The Shorts
  owed from an earlier month are priced apart, on the owed-money card (whatifs/makeup.py:114, owed_figure = the count times one Short). For the 12, 23 and
  27 rows the count was planted for the measurement.
- What a month has already made and spent on his real Sheet (NOT READ; see section 1).

## 7. What the figures say (facts; the rulings are the desk's)

- December after the tap: the whole plan fits; Rs 2,081 of the room is free.
- February after the tap (12 Shorts, 4 long videos): the whole plan fits; Rs 937 is free.
- January at 8,340 with form D = 100: the whole plan fits at none of the three counts, not even with every Short's hero clip at 5 s. Still missing at
  the floor: Rs 1,758 at 12 Shorts, Rs 4,887 at 23, Rs 6,025 at 27.
- January after the second tap (11,140): 12 Shorts fit on the month's reserve; 23 are Rs 2,087 short and 27 are Rs 3,225 short at the 5 s floor.
- Before any tap no month carries the whole form-D plan at Rs 117 (section 3c).
