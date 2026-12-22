# BEAT SHEET - what "beat the competitors" means in numbers (help desk 3, 22 Dec 2026; his items 1006, 1007: actions and results, no slogans)
Rule: every row has a number of theirs, a number of ours to reach, the place in the code that holds it, and what happens when we miss. A row without code is not done (997-998).
Sources: STEP1_WHAT_WINS/BAR_WATCHED_18DEC.md (B), BAR_FIRST_SECOND_18DEC.md (F: the 30 biggest Shorts), outliers_twins.md (T: 28 channels that broke), growers_vs_stoppers.md (G). MEASURED on their films unless marked. Nobody heard audio. These describe hits; they do not prove cause.

## A. THE FILM - measured on our finished file by the same tool that measured theirs, BEFORE it goes public
| # | What | Theirs | Ours must reach | Miss = |
|---|---|---|---|---|
| 1 | First frame shows the impossible thing itself, big and already moving | T: 9 pairs to 1 (WEAK); B: danger at 0.0 s in 5 of 6 hits | on frame 0.0, every Short | opening remade before any clip is bought |
| 2 | First words | F: spoken by 0.3 s in 22 of 30; "If you ..." + surprising answer in one sentence in 6 of top 10; "What if" opens 0 of top 10 | voice by 0.3 s, answer inside the first sentence, sentence over by 3.6 s | line rewritten (free) |
| 3 | First picture change | F: by 2.2 s in 9 of top 10; only 1-2 changes in the first 3 s in 8 of top 10 | first change by 2.0 s, 1-2 in the first 3 s | re-cut (free) |
| 4 | Different pictures in the first 9 s | T: more in the hit, 13 pairs to 2 (WEAK); B: 3.9 to 7.1 changes per 10 s | at least 5 in 9 s, all moving, none a panned still | P1's money goes here first |
| 5 | Pace after that | B: median shot 1.4-1.75 s, longest 3.0-6.4 s, no slow middle | median 1.4-1.75 s, longest 4.5 s, at least 4.5 changes per 10 s in EVERY third | re-cut or one more picture |
| 6 | Brightness of frame 0.0 | F: 80 of 255 or more in 8 of top 10 | 80 (today the code asks 70: SHORT_FIRST_LUMA_MIN, core.py:1502) | first picture remade |
| 7 | The first spoken words on screen at frame 0.0 | F: 6 of top 10, 2 of ranks 21-30 | every Short | caption fix (free) |
| 8 | Words a second | B: 2.7 to 3.15 | 2.8 to 3.1 (code: SHORT_WPS 3.0) | re-voiced |
| 9 | Ending | B: last shot 1.4-3.8 s, no outro or subscribe card, two loop | same; cuts back to frame 0.0 | re-cut (free) |
| 10 | A picture that explains (measure, arrow, cut-away) | B: in the top films | at least every fourth shot after the opening (B2, approved by his eye) | writer's plan refused |

## B. THE CHANNEL - what winners do that a slower channel does not
| # | What | Theirs | Ours | Held by |
|---|---|---|---|---|
| 11 | Tries | T: about 7 a week; break at the 21st upload (median), 20 of 27 inside 30 | one a day from Resume; 30 out by 31 January if the money holds it | P1's count, push.py |
| 12 | After a hit | T: 26 of 28 had another 100,000+ Short inside 14 days | 5 follow-ups READY before the hit: same format, new subject, first within 24 h | P2; its builder was not told "new subject": fix in its pull request |
| 13 | Watching them | - | the named channels' new Shorts re-counted every week; a new form that reaches 10x is tried by us within 7 days | B-c tracker + K3 |

## C. RESULTS (REWRITTEN 22 Dec about 03:45 UTC: the breaker killed the first version; breaker_22DEC.md R9, M1, M2, R8)
WRONG BEFORE: "no channel broke from under 1,200" (@AnatoPulseOfficial: usual 259, then 511,852) and "no 20,000 by Short 30 = drop the format" (it would have stopped five later winners).
| When | Read | What the pipeline does |
|---|---|---|
| Every Short, 48 hours after it is public | under 900 = YouTube did not give it the full first test; 900-1,499 = tested, did not pass; 1,500+ = passed (0 of 737 Shorts under 1,500 after a day reached 2,000 later) | writes which of the three; ours so far: 14 to 53 = the first |
| Two versions of the opening | ALTERNATED upload by upload, never month against month | keeps the better one; no count of Shorts is a deadline |
| A Short of 1,500+ | followed daily until a day adds under 1% | - |
| First Short at 20,000+ | the next ten do about 2.2 times better (39 channels) | row 12: follow-ups go out within 24 h, same format, new subject |
| A strong idea that fell flat | made AGAIN within days with another first frame (n = 1, see E) | one remake an idea, inside the month's count |

## E. THE FAST ONES (his item 1009: big within a couple of posts; public counts, MEASURED; outliers_twins.md rows 44, 46, 53, 75-76)
- @MolliKroni3D, 2nd Short: "What If The Sun Disappeared For 5 Seconds", 2.1M. @LunarzoneAnimates, 5th: "What if a black hole passed by Earth?", 5.1M. @OuterSpacejourney (an OLD account that restarted, like ours), 3rd: "What If 2 Neutron Stars Collided?", 940,000.
- The cleanest pair on file: @LunarzoneAnimates made ONE idea twice in four days ("1-mile asteroid hits the ocean 60 miles from you"). 4 Oct, 80 s, opens on a calm beach, no words: 73,428. 8 Oct, 65 s, opens with the asteroid already falling over the town, the question and a countdown on screen: 1,755,729.
- The other side, said plainly: seven channels with a usual under 500 like ours, 498 Shorts, none broke. Survivors are what we see.
- THE BUILD: a LAUNCH SLATE. The first five Shorts after Resume are not whatever the topic list holds next: each has a disaster or wonder everybody knows, already happening on frame 0.0, the question on screen, a countdown or counter where the story has one, 45 to 65 s. Ideas judged against REJECTED_BY_HIM.md and these four hits before a rupee is spent.

## D. WHO DOES IT
1. A measuring step `beat` (code, Rs 0): rows 1-9 measured on the finished file, written to one row a Short, a miss sends that part back once. Opus builder, batch 2, after P1. First proof: it must give the hits of B their own numbers back (F1: 38 cuts, median 1.75).
2. Section C as a checkpoint in the learn job (C5 + M1): the pipeline acts by itself and tells him in one line.
3. The trial Short is measured on this sheet beside 9_WNQtFkz3U and hzKoTQZznos and shown to him with both. It does not go public under any row of A.

CORRECTED BY FABLE, 22 Dec 03:55 UTC: DESIGNS_22DEC/BEAT_RULING.md is the number that counts for section A. My rows 2 and 5 were stricter than the hits themselves (2 of 6 met them whole); most rows mend or are told, few hold a film.
