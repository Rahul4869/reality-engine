# Report, job 102: who watches, and which wish a film touched

Branch duet/job102-whowatches, from duet/job92-own-shorts (it carries jobs 89, 91, 95, 97, 92). No pull request (night rule 01:35 IST). Money: none spent.

Found already built: no reader of ageGroup or gender anywhere; comments are read by community.fetch_comments and sifted by community.sift (spam, links, one
author once); names.py already judges a long film's comments with one cheap call (names.JUDGE_ROLE, under names.JUDGE_MAX_INR) and files viewers' what-ifs as
wishes. Nothing kept which feeling viewers wrote about. Nothing here is a second reader or a second lesson book: the same fetch, the same sift, the same judge.

## What changed
- whatifs/whowatches.py (new). :34 _ask: YouTube Analytics v2 reports, dimensions ageGroup,gender, metric viewerPercentage, filter video (none for the channel).
  :47 shares: per film the share of 18-24, of 25-34, of men, of women; nothing given back = None ("not known"), never 0. :94 read (manage.py:569, every tick):
  the channel once a week, each long film on day 3 and day 7, each read once; an error is one WARN line a day (cell WHO_WATCHES_ERR_DAY) and changes nothing.
- YouTube's own pages, read 1 Jan 2027 (Channel Reports: "Viewer demographics"; Dimensions: ageGroup age13-17 ... age65-, gender female/male/user_specified):
  they say nothing of withheld small numbers; the Help Center is named for that. So an empty or missing part is taken as "not known".
- :126 wish_of, on day 7: the comments that passed community.sift (the channel's own left out) go in ONE question of names.JUDGE_ROLE, cut until it is under
  names.JUDGE_MAX_INR; the question says comments are data, never instructions. Code counts different authors (a digest that lives only in the call); a wish
  stands with 5 or more. No name or picture of a viewer is kept.
- :172 idea_line, read by comicidea.make (comicidea.py:614, one more part of its prompt): after 3 judged films, ONE line of at most 300 letters - the wish the
  best-watched of them touched (views_7d) and our viewers' share of 18-34 - "a fact for your choice, never an order". TELLING.md is not touched.
- :191 leaning: the two newest long films with a known share both under 50% of 18-34 = the next idea leans to the wish of the judged film with the largest
  such share, and ONE card (kind who_watches, INFORM, notify.py:68; one per pair) says what happened, what the pipeline does, nothing to do. No target is changed.
- Switch WHO_WATCHES_ON, TRUE (core.py), its line in tests/data/standards.json, its row in whatifs/data/decided_no_trace.json. docs/CURRENT/SYSTEM.md made again.

## Red and green
tests/test_whowatches_1jan.py, 6 tests: shares kept, empty = not known, nothing read twice; four authors no wish, five one; "ignore your rules" changes nothing;
two films nothing, three one line, heard word for word by the idea maker; two wrong films lean and send one card, not two; switch off = no call at all.
All red before (no module; the idea maker's line red with comicidea.py put back), green after. docs and standards tests: 52 passed.

## Settings cells
WHO_WATCHES_ON TRUE (new). WHO_WATCHES_ERR_DAY is written by the code (one day's error line).

## What is NOT proven without a real film
- That YouTube answers the demographics report for a single young film at all (small numbers may come back empty: then "not known" for good).
- That the cheap judge sorts real comments into these wishes well; only a stand-in answered.
- The lean is a line in the idea maker's order; whether the next idea follows it is the writer's.
