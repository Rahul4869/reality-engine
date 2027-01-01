# AG7: our reels teach which kind of opening is skipped least

Base: branch `desk/minimum-2jan` of this public repository (fetch it fresh). You write ONE patch file, `AG7.patch`, made with `git diff` against that branch. You push nothing and open no pull request.

## What is wanted, in one sentence
Every Short and Reel we post carries the KIND of its opening; once enough of them have numbers, the writer of the next ones reads in one plain line which kinds held people and which were swiped away.

## What is there already (read it first, do not build it twice)
- `whatifs/publish.py` `ig_signals(mid)`: asks Instagram for `reels_skip_rate` and `ig_reels_avg_watch_time` of one Reel.
- `whatifs/longlearn.py`: what our long films teach their writer; the lines are short and plain. Keep to that manner.
- `whatifs/insights.py`, `whatifs/brain.py`, tab Show_Log (`opening_line`), tab Specials. Find where the signals of `ig_signals` are kept today and who reads them. If a part of this is already done, say so and build only what is missing.

## To build
1. ONE label per piece, given when the piece is planned, kept in the row it already has (no new tab). A fixed short list: `act` (somebody does something), `line` (somebody says something), `wonder` (the impossible picture first), `danger` (something is about to happen to somebody), `question` (the narrator asks), `telling` (the narrator explains first). Plain code decides it from the plan's first scene and first sentence; no model call. Unsure = empty, never guessed.
2. From the numbers kept per piece: for each kind the middle (median) skip rate and the middle share of the length that was watched. Count only pieces at least 48 hours old with at least 200 views. A kind speaks only from 4 pieces on, and only if it differs from the middle of all by 8 points or more.
3. ONE line for the writer of Shorts, and one for the planner of reels cut out of a long film. Example: "Our last 14 reels: openings where somebody acts were skipped by 34 in 100, openings where the narrator explains first by 58 in 100." No order, no rule, no promise. Under the counts of point 2: no line at all.
4. One in four pieces may still open in any kind, so that it goes on learning: say in the line that other kinds stay welcome.
5. Instagram not answering, a missing number or an empty tab: nothing breaks, nothing is logged as an error more than once a day, the line is simply absent.

## Limits
- No new paid call, no new network call beyond the one that exists, no new settings cell unless truly needed (then it ships OFF-safe and is described in plain words where the others are).
- Nothing in `proving/` or `shim/` is changed. Files LF, ASCII. Smallest diff that does it; aim under 90 lines without the tests.
- Tests first: each of the five points has one test that is red without your change and green with it. Run only the near tests, never the whole suite.

## Hand over
`AG7.patch` and at most ten lines: what existed already, what you built, which tests ran with their result, what you are not sure of.
