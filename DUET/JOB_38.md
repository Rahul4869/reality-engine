DUET JOB 38 - STAGE 1C: five gaps found on 20 Dec (self-contained; written 20 Dec 2026 by the owner desk for help desk 3)
MODEL: Sonnet (item 915). Keep each item small; 3 tries a fault, then write it in the report and go on.

WHAT THIS IS
The owner's YouTube "what if" Shorts pipeline. His goal: the Partner Programme before YouTube's bar rises on 1 Feb 2027
(new channels then need 1,000 subscribers + 20M qualified Shorts views in 90 days or 8,000 h; YouTube Help 12843009, read 19 Dec).
These items stop the pipeline from misreading his Shorts views, paying for follow-ups too early, and looking mass-produced.
Every claim below says what it rests on: CHECKED (run or read by the writer), INFERRED. Line numbers were read on
desk/stage1b-19dec at 1748d6a by fresh helpers (INFERRED for you): re-find each place by its function name.

REPO, BRANCH, START
- github.com/Rahul4869/reality-engine (PUBLIC). START only when PR #28 (stage 1, desk/stage1-finish-19dec) shows MERGED
  (gh pr view 28 --json state). Branch desk/stage1c-20dec from origin/main at that moment. If #28 is not merged, stop and say so.
- Python 3 + ffmpeg; tests run with WI_FAKE=1 (no keys, no network), from the repo root:  WI_FAKE=1 python -m pytest tests/<file> -q
- New tests go in tests/test_stage1c.py.

RULES (all hold for every commit)
- Files LF only and ASCII only (tr -cd '\r' < file | wc -c is 0; no byte over 0x7F).
- No key, password, personal detail, e-mail or Google Sheet id in any commit, log or test (the repo is public).
- NEVER change whatifs/filmjudge.py's version() constants (GATES, BAR, questions): that voids the judge's paid calibration.
- Do not edit: whatifs/filmjudge.py, whatifs/finance.py, whatifs/costguard.py. Nothing in proving/ or shim/.
- No push to main; one side branch, one pull request at the end; the Merge click is not this job's.
- Each item: a test RED on the code before the change and GREEN after (prove red on a git-archive copy of the previous commit).
  Commit and push after each item. The least change that meets the done line; nothing beside it touched.
- Tests pin the exact source text of some calls: grep tests/ for a line before changing it.
- Run every step of .github/workflows/checks.yml locally before the pull request (some steps are outside pytest).

ITEMS, in order of value
1. SHORTS VIEWS READ AS ZERO (G1). whatifs/ypp.py:21 and :24 match creatorContentType == "shorts" in lowercase; Google's
   dimension docs list the value as SHORTS (INFERRED from the docs; live rows NOT CHECKED). If rows come uppercase, Shorts views
   read 0 and Shorts minutes are counted as long-form hours, so the apply card (scoreboard.apply_now) can fire early.
   DONE: the match is case-insensitive on both sides; a test with rows typed "SHORTS" and one with "shorts" both count Shorts views
   as Shorts and leave Shorts minutes out of the long-form hours.
2. A WINNER BEFORE ITS NUMBERS EXIST (G2). whatifs/breakout.py:111 and short_winner (:124-130, marked at the 24/48 h mark :169-172)
   read PUBLIC viewCount, which counts replays and loops. retention_gate passes with "retention not read" when Analytics APV is
   None (:144), so LAD.order_followup (:191) can pay for a follow-up before any APV exists (Analytics lags 48-72 h).
   DONE: no winner and no paid follow-up while APV is None: the Short waits and is read again on the next run, up to 72 h; the
   winner test uses Analytics engagedViews (loops excluded) where read, never public viewCount alone; APV must meet WINNER_APV_MIN
   (core.py, 70). Tests: APV None -> no order_followup and a "waiting for Analytics" state; APV and engagedViews over the bar ->
   one order; high public views with low engagedViews -> no order.
3. SAME SITUATION, SAME OUTCOME (G3, and G5's outcome part). YouTube's inauthentic-content policy (Help 1311392) names "templated"
   AI storylines and characters in the same situation with the same outcome. Form D is one fixed structure with one hook type
   (whatifs/formats.py:345, you_pov) and a brief whose first line says "how it ends for you" (:435), with no rotation of the
   outcome. The only guards are likeness checks (org/risk.py:87-102, contract.py:1418, formats.py:699). Winner follow-ups
   (shorts2.py:746-754) are told "new subject" but nothing asks for a different outcome.
   DONE: each Form D brief carries one OUTCOME from {does not survive, survives, a twist, partly survives}, picked as the least
   used in the channel's last 8 Shorts (ties: in that order); a winner's follow-up gets a different outcome from its winner while
   keeping the series frame (title frame, look, narrator stay the same). The writer is told the outcome in plain words. Tests: 4
   briefs in a row carry 4 different outcomes; a follow-up's outcome differs from its winner's; the hook line and look are unchanged.
4. IS IT REALLY A PUBLIC SHORT (G8). verify_upload (whatifs/publish.py:372-380) reads back privacy, publishAt, the AI label and
   made-for-kids, but not whether YouTube treats the upload as a Short. The API has no Shorts flag (INFERRED from the research note).
   DONE: after a Short's upload, the read-back also checks contentDetails.duration is at most the Shorts limit (PLATFORM_MAX_S,
   formats.py:372) and the rendered file is vertical (height > width, read before upload); a failure sends ONE card to the owner's
   dashboard and WhatsApp ("Short N may not show as a Short: <reason>"), never a delete. Test with faked API replies.
5. RULES ON UNCHANGED PAGES NEVER REACH R&D (G12a). facts_watch.run (whatifs/facts_watch.py) acts only when a page's hash changes
   (:166); with FEATURE_WATCH_ON it sends only sentences new since a stored baseline and nothing on the first read
   (`fresh = [] if not old_hashes`, :171). So rules already on a page when it was first read (today's gaps) are never taken in.
   DONE: on a page's first read (no baseline), its rule sentences (at most 40 a page) go to R&D's classification once, the same
   road as a changed page; later reads behave as now. Test: first read -> one classification with the page's sentences; second
   read of the same page -> none.
6. NO CARD SENDS HIM TO A CLAUDE CHAT (G12c, his item 630: nothing rests on a Claude session after delivery).
   facts_watch.py:186 says "Ask the build chat (or the dashboard chat) to read it"; drift.py:130 says "a build session reads why".
   DONE: both texts point at what the pipeline itself does (R&D reads the page and files an action; the pipeline's own repair job),
   in his plain words; grep tests/ for pins first. Check drift.py:1525 too (seen only as a grep hit).

REPORT
DUET/REPORT_JOB_38.md on the branch: per item, the commit, the test (red before, green after), and anything left with its reason.
Then open ONE pull request desk/stage1c-20dec -> main titled "Stage 1c: Shorts views, winners on Analytics, outcome rotation,
Short read-back, first-read rules (Duet job 38)". Do not merge.
