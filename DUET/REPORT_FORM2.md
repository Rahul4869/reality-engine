# REPORT FORM2: the second kind of Short, form E "THE COUNTED EVENT" (22 Dec 2026, branch desk/form2-22dec from bf92bdd8)
Labels: CHECKED = I read the line. MEASURED = I ran it. INFERRED = reasoned. NOT CHECKED = nobody did.
ANSWER: tasks 1 to 6 are built, tested and OFF; form D's order is byte for byte the same (`tests/test_form2_words.py`, MEASURED). E CANNOT TURN ON YET: it needs samples, 3 banked clips, a paid proof and learn's join.
BLOCK (MEASURED from the banked ledgers and run logs): the sample maker's Rs 500 total has at most Rs 38, at least Rs 14 left. The ten-second sample does not fit. I raised no stop.
## What was built (whatifs/ unless named; live caller of all: `shorts2.run`)
| Task | Where | Asked on the live road by | Cell, default |
|---|---|---|---|
| 1 form and order | formats.py:352 row, :359 `event`, :406-423 order; shortab.py:193 `_event_report`; org/shortseat.py:146, :179 | `short_pick`, the writer's brief, `short_gate`, contract.py:1245 | SHORT_SHARE_E 0, SHORT_MIN_S_E 36, SHORT_MAX_S_E 50 (core.py:1476-1478) |
| 2 nobody, one place | looks.py:91 `ready`, :137 `anchor`, :142 `_refs`, :315 `one_place`, :347 `clip_words` | shorts2.py:1932 in `make`, :2475 in `run` | SHORT_VOICE_D, SHORT_CLIP_KIND (form D's own cells; no voice is named) |
| 3 clips, counter, question | shortab.py:350 `event_plan`, :391 `counter_steps`, :413 `event_report`, :992 `event_words` | shortab.py:436 `plan`, :1046 `ass`; shortseat.py:256 | none; the counter is drawn every 0.2 s |
| 4 its own judge | filmjudge.py:112 `JUDGES`, :116 `table`; publicdoor.py:349, :373, :381; data/judge_set_E.json | `publicdoor.may_start`, `film_verdict`, shorts2.py:2668 | stop Rs 320, in the table |
| 5 money and guards | costguard.py:169, :213, :396; org/strategy.py:185; shorts2.py:463-497, :2464, :2467 | `est_inr` before the money door; `run`, `pick_topic`; the daily brief | none; org/strategy.py:185 leaves E out of the brief's count, as no rule may move its share |
| 6 samples, frame sheet | tools/form2_samples.py, tools/form2_topics.json, DUET/form2_samples/, DUET/form2_frames/ | none: a hand tool that buys nothing | none |
Reference picture: picture 1 is bought alone (`f0.png`); EVERY later picture gets it as its reference; if picture 1 is made again, picture 2 is its reference. A clip takes only its own start picture (this clip kind takes 0 references), so its words carry the same place, the same light and what went on in the clip before.
Guards: E never takes a slate row or a winner's follow-up; with no judged premise of its families (space, nature, scale) the Short is form D's.
## Money (at the price cells, USD at 117; MEASURED by `costguard.lines`)
- ONE SHORT OF FORM E: at most Rs 393 before its plan (10 clips 204.75, 11 pictures 64.74, writing 36, film judge 52.41, the rest 35.49); topic T1's real plan Rs 367. Form D: Rs 350 with moving pictures on.
- SAMPLES at bounds, each once: (a) first pictures Rs 7.02 each: T1 + T3 = 14.04, T2 = 7.02; (b) ten seconds of T1 = 3 pictures 21.06 + 3 clips 61.43 + 1 voice 4.68 = 87.17; (c) the same without the voice Rs 0. All Rs 108.23.
- STOPS NOW: first pictures Rs 70, 53.14 spent, so T1 + T3 fit and T2 does not. All samples Rs 500: 485.72 spent at most (409.18 + 53.14 + voices, at most 23.40, INFERRED). (b) also meets RUN1 Rs 300 (257.61 spent, 238.68 held back).
- FOR (b) HIS YES must move two stops in samples.py: RUN1_MOST_INR :10 from 300 to 520, BOTH_MOST_INR :11 from 500 to 600 (one try each).
- THE PROOF: priced Rs 305.33 with 3 rejected films, stop Rs 320 (`calibrate.yml`, form E, mode door). With 4 rejected films the least set does not fit and it stops at Rs 0. That file also re-ran the topic gate's proof (about Rs 66, and a chance fail would have shut form D's door): with form E it is now left out (calibrate.yml:67, red then green).
ORDER: his yes -> `python tools/form2_samples.py first|pictures|clips` writes samples/card.json on a side branch -> Sample run -> `film` joins the ten seconds free -> his look -> bank 3 clips (judge_bases_E/README.txt) -> proof -> FORM_ALT = "E".
## Join with desk/learn-22dec (2bca7c01), tried in a scratch copy: D, E, D, E ran, and E never while its judge was unproven (MEASURED)
1. core.py: learn :1897-1899 (FORM_FAIL_N, FORM_ALT, FORM_TOLD), word for word. 2. lifetime.py: learn :94 `row_step`. 3. coldstart.py :104-170 whole. 4. manage.py: learn :1065 `COLD.form_tell()`.
5. shorts2.py: learn :653-664 `_turned`; its two lines :2411 `picked = fmt` and :2412 (the call) AFTER my :2464 (`if brk and FMT.event`) and BEFORE `if rehearse:`; my :2467 stays after `pick_topic`; its :2433 reads `picked` (its one trial never sits on a turned Short; one my :2467 gave back to form D counts as form D's). If hitjoin comes too, its `_judged_form` goes after `_turned`.
6. Conflicts mine adds: shorthook.py:111 (keep mine, with `fmt=fmt`), costguard.py:213 (keep mine). With rft1b: looks.py docstring of `buyer`. With safechange: drift.py, filmjudge.py, publicdoor.py, calibrate.yml:67 (keep both conditions).
7. NOT BUILT: after the turn the month's plan still prices every Short as form D's (governor `short_inr` reads shares only), Rs 43 too little for each E. The money door asks E's own price each time, so no cap is passed.
Do not type FORM_ALT before the row JUDGE-E stands.
## Tests, red then green (named files, WI_FAKE=1)
form 22 (12 and 9 red, +1), words 2 (guards form D, green by design), make 13 (11, +1), plan 12 (10, +1), whole 2 (2), judge 16 (15, +1), money 9 (6 red; 3 guard what stood), samples 8 (8).
EVERY TEST FILE RAN HERE, in four runs on frozen copies as the code settled (MEASURED): 568 files, 7707 passed, 1 skipped, 3 red, none from this branch: test_job3_short_formats `..format_b_counts_its_fifteen_scenes..` and test_onepr_g `test_s1_the_name_mark..` are red on untouched bf92bdd8 here too; test_integration `test_prompts_mention_no_model_names` trips on my scratch folder's name and passes in the repo.
Three slips of mine it found, mended: the judge's money line had lost the text a test pins; form D's pinned words held the channel's name; the daily brief counted "E 0 of 8 Shorts".
REHEARSAL: GREEN. SWEEP with form E forced: 5 ids, 0 bad (the sixth was cut by my time limit; `--mode short`).
VERSIONS before = after: film judge 6c6385c10ac3, stills look 08c469298573, topic gate fd6dc0647683 (E's own: 4d4f1904a91a, moves when its clips are banked). Plan Guard GREEN (one push went out red for two file names; mended in the next).
## What in the papers was wrong, and smaller changes I took
- The proof is a little over the design's "Rs 250-300". Two of its 7 top films have no measured length: listed, never looked at. T3 and T2 have surprise 1 after 13 s, so positions are advice. T2's first sentence is 22 words against the limit of 17: shorten it.
- .gitignore hid every .mp4 outside form D's folder: E's banked clips would never have been committed. Mended.
- E's proof is weaker than D's and its row says so: no shot gates, M2 and M4 printed only. All 8 position looks must be readable.
## NOT CHECKED
- Whether 9 clips on one reference read as ONE place (sample b decides); the topics' facts at a source; how a real writer obeys the order; the live stills look on pictures with nobody in them (it was proven on form D's).
- The film's own font: its download was refused here (403), not retried. The frame sheet is in a wider stand-in. The live Sheet, December's room, GitHub's own test run (no pull request was opened), other branches' tests beside mine but learn's.
Files others also touch: core, formats, shorts2, shortab, shorthook, looks, costguard, filmjudge, publicdoor, drift, contract, strategy, ENFORCEMENT_MATRIX, SYSTEM, .gitignore, calibrate.yml.
