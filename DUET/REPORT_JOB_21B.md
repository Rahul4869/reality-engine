CREDIT: USD 302 of 500 used

# JOB 21 PART B - figures for the owner, from the code's own price table (commit d5c3d11)

The code's price, not checked against the provider's page.

How I got them: I ran the code's own cost model in fake mode on a fresh Sheet after `setup` (every one-time move applied, so the
Short mix is the live A 42 / B 25 / C 33): costguard.lines (whatifs/costguard.py:271-377), governor.short_inr / full_episode_inr
(whatifs/governor.py:529-540) and governor.month_fit (whatifs/governor.py:380-401). Live, the voice is ElevenLabs on fal
(VOICE_ENGINE_PICK "eleven", whatifs/core.py:704), so the figures below price it that way; the fake Sheet has no fal key, so I made
eleven.picked() answer True and nothing else. Rupees at USD_INR 99 (whatifs/core.py:497).

## THE ANSWER FIRST
- One long video: Rs 810. One Short: A Rs 127, B Rs 137, C Rs 235.
- 4 long + 12 Shorts: Rs 5,226 of videos. The code's plan says it fits with Rs 24 to spare, but only because the plan counts no format C
  story at these prices (it prices every Short as A or B, Rs 131). Counted as the live mix (C 33%), it is Rs 391 over the plan's room.
- 4 + 23 (January): Rs 7,047 of videos; the code's plan is Rs 1,417 over the room of Rs 5,460.
- For January's money, 2 long videos buy 32 Shorts (as made) or 36 (as the plan prices them).

## Prices used (file:line)
| price | value | where |
|---|---|---|
| USD to rupees | 99 | whatifs/core.py:497 |
| hero and living clip second (HeyGen row of CLIP_MODELS, 768p) | USD 0.02 = Rs 1.98 | whatifs/core.py:1504, 525-526; whatifs/clips.py:83-86 |
| one still (FLUX schnell, USD 0.003 a megapixel, rounded up; 2 MP) | USD 0.006 = Rs 0.594 | whatifs/core.py:498; whatifs/media.py:154-157 |
| reference start picture (long video) | USD 0.067 = Rs 6.63 | whatifs/core.py:925 |
| thumbnail key art | USD 0.08 = Rs 7.92 | whatifs/core.py:498 |
| clip's own sound | USD 0.001 a second | whatifs/core.py:1537 |
| ElevenLabs v4 voice | USD 0.08 per 1,000 characters | whatifs/core.py:716; whatifs/eleven.py:333-343 |
| characters a second of narration | 150 words a minute x 6 characters = 15 | whatifs/core.py:491, 712; whatifs/eleven.py:337-339 |
| re-takes the estimate counts | 1 (the narration counted twice) | whatifs/core.py:677; whatifs/costguard.py:75-85 |
| Google voice (the stand-by) | USD 9 a million audio tokens, 25 a second; 18 from 1 Jan 2027 | whatifs/core.py:649-650; whatifs/tts_gemini.py:42-49 |
| text prices (Claude, Gemini) | the cells and models.prices | whatifs/core.py:501-502, 569-572, 1346-1355; whatifs/models.py:298 |
| AI writing of a long video | Rs 170 allowance (less the hook lab's 4) + thinking 40 + room 20 | whatifs/core.py:500, 676, 678, 1519 |
| AI writing of a Short | Rs 36 x the format's scale (C: 42 / 16 scenes = 2.625, so Rs 94.50) | whatifs/core.py:952; whatifs/formats.py:467-471; whatifs/costguard.py:116-123 |
| machine time (GitHub) | USD 0.006 a minute; estimates: long 1.44, Short 0.12, a day 0.25, a check run 1.59 | whatifs/core.py:1283-1285 |

## B1. One video, line by line (rupees)
| | long video | Short A | Short B | Short C |
|---|---|---|---|---|
| voice (ElevenLabs, counted twice) | 128.30 | 7.48 | 13.54 | 34.45 |
| pictures | 91.67 (83 stills 49.30, 4 start pictures 26.53, 2 key arts 15.84) | 6.53 (11) | 10.10 (17) | 25.54 (43) |
| clips | 213.84 (hero 20 s 39.60, living 88 s 174.24) | 49.50 (25 s) | 49.50 (25 s) | 49.50 (25 s) |
| music and sound | 10.69 (clips' own sound, 108 s) | 2.48 | 2.48 | 2.48 |
| AI writing | 283.50 | 41.00 | 41.00 | 99.50 |
| checks and judges | 82.15 | 20.12 | 20.79 | 23.09 |
| TOTAL (the code's estimate) | 810.15 | 127.11 | 137.41 | 234.56 |
| machine time, outside the rupee cap | USD 1.44 (Rs 143) | USD 0.12 (Rs 12) | same | same |
| with Google's voice instead | 706.63 | 121.08 | 126.49 | 206.76 |

Where each line comes from (whatifs/costguard.py):
- Long: hero clips :322 (KLING_CLIPS 4 scenes x 5 s); start pictures :323; stills :324 (83 = the full tier's 52 + one per living
  clip + the camera path's acts); living clips :317 (88 s = the 20% floor of moving pictures, governor.moving_floor); key art :326;
  voice :328 (540 s, RUNTIME_MAX_SEC); writing :329 (166); thinking :330 (40); room extras :331 (20); hook lab :332 (4); psyche :168 (1);
  Palace :340 (22); drawn scenes :367 (9.50); cite again :375 (3 x 6 = 18); comment mining and variety rewrite :425-427 (1.50 each).
  Checks and judges: probe :341 (0.50), floor :343 (40), stranger :358 (4.93), stranger's ear :359 (3.72), look :362 (13),
  drawn judge :369 (15), drawn turn :371 (5). Clips' sound :200.
- Short: hero clips :301 (5 clips x 5 s, SHORT_CLIP_S_MAX 25, whatifs/core.py:1467; costguard.short_shots :143-161); pictures :302
  (the most scenes + one remake of frame 1); writing :303; voice :304 (the middle of the format's length band: A 31.5 s, B 57 s,
  C 145 s); localize :307 (2 x 2); psyche :168; look :362's Short twin; stranger and ear (K11); clips' sound :200.
- No video carries a music line today: the sound library's line (costguard._sound_line :125-141) is 0 when the library is full
  (governor.sound_line_usd = 0 on this Sheet); the first piece of each kind is bought from the month reserve.

## Fixed monthly lines no video carries
| line | rupees a month | where |
|---|---|---|
| the month's cap (floor = ceiling) | 6,370 | whatifs/core.py:496 |
| maintenance reserve, kept inside the cap | 100 | whatifs/core.py:567; whatifs/governor.py:347-356 |
| the organisation's thinking caps (R&D 300, Review Board 120, C 150, L 40) | 610 | whatifs/governor.py:259-270 |
| earmark | 200 | whatifs/governor.py:169 |
| what is left for videos (production room) on the 1st | 5,460 | whatifs/governor.py:347-356 |
| month reserve the plan keeps free | 300 | whatifs/core.py:1518 |
| chat (WhatsApp and the panel), counted as spent | up to 250 | whatifs/core.py:1182 |
| the organisation's own questions (optimizer 258, card replay 40, feature watch 32) | 330 | whatifs/costguard.py:229-250 (never part of a video or of month_fit) |
| a build or repair by Claude Code | 148.50 each | whatifs/core.py:869; whatifs/costguard.py:263-269 |
| the Observatory (off: OBSERVATORY_ON FALSE) | 89.70 if on | whatifs/core.py:1785; whatifs/costguard.py:286-290 |
| the credit's wide lanes (doctor 120, gold pairs 1,980, exam 594) - paid from the API credit, not his month | 2,694 | whatifs/costguard.py:203-211 |
| machine time: GitHub's included USD 12; a day's base USD 0.25 (about USD 7.50 a month) | outside the rupee cap | whatifs/core.py:1282-1285 |

## B2. The month
Two ways: (a) the plain sum of the videos as the live mix makes them (Short Rs 165.49 = A 42 / B 25 / C 33); (b) the code's own plan,
month_fit: long x 1.10 (BUDGET_SAFETY_MARGIN, whatifs/core.py:566) + Shorts + reserve 300, against the room of Rs 5,460. At these
prices the plan carries NO format C story (formats.plan_shares, whatifs/formats.py:513-522: C is counted only as far as the room
carries it), so it prices every Short as A or B: Rs 131.
| month | Shorts | (a) videos as made | (a) + kept back 910 + chat 250 | (b) the plan's need | (b) against the room |
|---|---|---|---|---|---|
| 4 long + 12 Shorts | 12 | 5,226 | 6,386 | 5,436 | fits, Rs 24 free (as made: Rs 391 over) |
| January's 4 + 23 | 23 | 7,047 | 8,207 | 6,877 | Rs 1,417 over |
| 8 Shorts a week beside 4 long | 35 | 9,033 | 10,193 | 8,448 | Rs 2,988 over |
| 14 Shorts a week beside 4 long | 61 | 13,335 | 14,495 | 11,853 | Rs 6,393 over |
(8 and 14 a week = 35 and 61 a month at 4.35 weeks. Same results on 1 Dec 2026 and 1 Jan 2027: the Jan price steps touch only Google's voice and Flash text.)
- 2 long + how many Shorts for the money of 4 + 23: 32 Shorts as made (2 x 810.15 + 32 x 165.49 = 6,916 of 7,047); 36 as the plan
  prices them (2 x 891.2 + 300 + 36 x 131 = 6,798 of 6,877).
- Machine time a month: 4 + 12 about USD 14.70 (7.50 + 4 x 1.44 + 12 x 0.12); 4 + 23 about USD 16.00 - both above the included 12.
- What the code does when a month does not fit (governor.split, whatifs/governor.py:871-899): the count is never cut for want of the
  plan's money; the gap is bridged (the reserve's free room, then fewer clip seconds in every Short) and told to him once; only money
  really spent past the reserve and the bridge makes fewer Shorts.

## B3. Twice the pictures in every Short
The pictures line only (whatifs/costguard.py:302), at Rs 0.594 a picture:
- A: 11 -> 22 pictures, +Rs 6.53 (Rs 133.64 a Short); B: 17 -> 34, +Rs 10.10 (Rs 147.51); C: 43 -> 86, +Rs 25.54 (Rs 260.10).
- The live mix: +Rs 13.75 a Short; +Rs 165 a month at 12 Shorts, +Rs 316 at 23.

## B4. The voice
- ELEVEN_MONTH_USD 6 (whatifs/core.py:715) = Rs 594 a month, shared with the sound pieces (their own cap USD 1.5, whatifs/core.py:721;
  the voice has first call, eleven.door, whatifs/eleven.py:382-398). USD 6 buys 75,000 characters = 5,000 seconds (83 minutes) of
  narration in one take at the table's 15 characters a second.
- Which videos: whichever come first in the month; nothing reserves it for a kind (eleven.door). Each video needs, in one take:
  long 8,100 characters (USD 0.65), Short A 473 (USD 0.04), B 855 (USD 0.07), C 2,175 (USD 0.17). When the month's USD 6 is spent,
  Google's voice speaks until the 1st and one note goes out (whatifs/eleven.py:64-79, 345-356).
- 4 + 12: 3,068 seconds, 46,000 characters = USD 3.68 in one take - inside USD 6. 4 + 23: 3,901 s, 58,500 characters = USD 4.68.
  The cost model counts a re-take on every narration (TTS_RETAKES 1): then USD 7.36 and USD 9.36, above USD 6.
- Rupees a month for EVERY video in that voice at the table's rate, as the cost model counts it (with the re-take):
  4 + 12: Rs 729 (4 x 128.30 + 12 x 17.98); 4 + 23: Rs 927. In one take: Rs 364 and Rs 463.
  Google's voice for the same (also counted twice): 4 + 12 about Rs 141; 4 + 23 about Rs 179 (December's price; about double from 1 Jan 2027).

## FOR THE DESK
1. At ElevenLabs prices the plan counts no format C story in the month (C at 0 in plan_shares), while the live mix makes a third of
   the Shorts in C. So "4 + 12 fits" is true only for A and B Shorts; as made, the month is Rs 391 over the room and is bridged.
2. The cost model counts ElevenLabs on every video (Rs 729 at 4 + 12) while the code stops paying it at USD 6 (Rs 594); the plan is on
   the safe side here, but its voice line is not what is paid after the stop.
