# LIVE AUDIT - RESULT (step 3; read-only helper, 10 Dec 2026)
Status: DONE. Every verdict below rests on a line seen in a real run's log (run id given). Code read is origin/main 44346aa (7 Dec).

## Runs read
- gh run list since 2026-12-05: 401 runs (2026-12-05T00:50Z to 2026-12-10T17:23Z). Logs saved and read for all 200 finished
  non-Checks, non-Repair runs (RE_TOOLS/live_audit/logs); job lists for all of them (jobs.txt); 2 Repair Bot logs; Checks job times.
- Pipeline 159 (133 repository_dispatch "tick" from the Worker, 14 schedule, 9 workflow_dispatch; 1 queued since 7 Dec 19:21, no job),
  Repair Bot 167 (163 skipped), Checks 33, Pre-production 14, Special reel 9, Floor kit 8, Learning Loop 5, Setup 3, Trend Scout 1,
  WhatsApp setup 1, Restore code 1. No run since 5 Dec of: WhatsApp (inbound), Dashboard action, Monthly Brief, Research Brief,
  Keep Alive, Upload check, Voice Lab, Script Preview, Fix held video, Merge change, Claude build, Model bake-off, sheets.
- In the 159 Pipeline runs the jobs produce and release were SKIPPED every time: no long video was made or released.
- Timeline: ticks 5 Dec 00:50 - 6 Dec 09:57 "paused - nothing to do"; 6 Dec 10:30-12:12 "tick crashed: No module named 'cv2'"
  (3 runs); from 6 Dec 12:33 ticks run whole. 5 Dec 04:52 - 6 Dec 09:40: 35 runs on self-hosted "laptop-wsl-1/2/3" (his
  laptop); none after.

## The table (grouped by LEVEL 1 lines A to G)
| # | feature | line | owner code (file:function) | switch cell, default | REAL RUN EVIDENCE (run id: log line) | verdict |
|---|---|---|---|---|---|---|
| A1 | The clock (one tick ~hourly) | A | whatifs/manage.py:tick (Worker dispatch + pipeline.yml cron) | PAUSED FALSE | 48602839556 (10 Dec 17:23): 'ACTION {"action": "idle"}'; 158 finished Pipeline runs | WORKS (paused to 6 Dec ~10:00; cv2 crash 6 Dec mended same day) |
| A2 | Long video made (produce job) | A | manage.py:_produce_slot -> cli produce | STANDARD_MAX_LONG_PER_MONTH 4, SALVO_ON TRUE | jobs.txt: produce skipped in all 158 runs; 47573964101: "launch flagship armed" (5 Dec), never started | FIRES WRONG: 0 long videos; the flagship (Sat slot) is blocked, see A3 |
| A3 | Machine-time room for a long video | A/F | whatifs/machine_time.py:room, held | budget cell; MARGIN 0.30 USD | 48602839556: "not starting a new episode - USD 3.28 ... left; needs USD 1.44 and the clock needs USD 2.47 until 1 Jan" | FIRES WRONG: refused in 78 ticks, 8 Dec 02:52 to 10 Dec 17:23; the room shrinks ~0.3 USD a day |
| A4 | Tick dispatches a Short | A | manage.py:tick -> shorts2.py:due -> builds.dispatch(special.yml) | SHORTS_TRACK_ON TRUE, SHORTS_PER_WEEK 3, SHORTS_START_HOUR_IST 7 | tick 48206818716 01:40 -> Special reel 48207076601 01:42 (kind short, skip_wait false); same 48455670239 -> 48455788308 | WORKS (by timing; the dispatch writes no log line) |
| A5 | Shorts per month vs his 12 | A | shorts2.py:run | SHORTS_PER_MONTH 8 (code default; live cell not seen) | 5.7 days: 4 tried, 2 made (SH202612070132, SH202612100222), 2 held, 1 public | FIRES WRONG: pace ~5 public a month against his 12 |
| A6 | His Approve of the first Shorts | A/G | notify special_ready; cli dash_drain | SHORTS_REVIEW_FIRST_N 3 | 47753143493: "owner action ... (special_ready): SPECIAL APPROVE SH202612070132" (7 Dec 05:07) | WORKS when he taps |
| A7 | Silence publishes a checked Short (item 223) | A/G | notify card default (special_ready) | SHORTS_REVIEW_FIRST_N 3 | 48455788308: "SH202612100222 ... -> AWAITING_APPROVAL" (10 Dec 02:31); still no release line at 17:23 | CANNOT TELL (the card's default and expiry, in Owner_Actions, would tell) |
| A8 | Instagram Trial Reel + Facebook Reel from the same file | A | release.py (PUB.ig_reel), release.py:report | META_ON TRUE, IG_TRIAL_REELS_ON TRUE | 47753143493: release_sheet names only "YouTube Shorts: tags DRIFT"; no Instagram/Facebook line in any log | CANNOT TELL (a per-platform line or the Short's ig/fb ids would tell) |
| A9 | HD gate, Publishing settle | A | hdgate.py:tick, release.py:settle | HD_GATE_ON / TWO_SCREENS_ON TRUE | no line in any of the 158 tick logs | CANNOT TELL (they log only on fault) |
| A10 | Special reels | A | specials.py:run, due | SPECIALS_ON FALSE | 47574261736 (5 Dec): "paused - nothing to do"; later scheduled runs: job special skipped after due | NOT FIRED YET (switched off by SPECIALS_ON) |
| A11 | Case Files countdown, monthly compilation | A | spinoff.py (via tick dispatch) | CASEFILES_ON; compilation due | no dispatch line, no run with kind casefiles/compilation | NOT FIRED YET (needs archived long episodes / month start) |
| A12 | Every job online, never his laptop (item 542) | A | .github/workflows runs-on | - | 47634365123 (6 Dec 09:40): "Runner name: 'laptop-wsl-3'" is the last; all later runs hosted | WORKS since 6 Dec ~10:00 UTC |
| B1 | Trend Scout: outliers on small channels | B | manage.py:trend_scout (cli trends) | OUTLIER_RANK_ON TRUE, TECHNIQUE_RESEARCH_ON TRUE | 47875228775 (7 Dec): "demand signals: 3 new outlier(s) filed"; "technique library: 6 observation(s) filed" | WORKS |
| B2 | Playbook research | B | playbook research (PB.research in trend_scout) | PLAYBOOK_ON TRUE | 47875228775: "playbook: 3 new, 2 refused" | WORKS |
| B3 | Premise bench, two blind judges | B | learn job, bench | PREMISE_DUAL_SCORE_ON TRUE | 47942123245: "premise bench: 1 of 8 new premise(s) passed both blind judges (12 ready)" | WORKS |
| B4 | Search demand score | B | org/rnd daily | - | 48166262245: "search demand scored for 1 bench premise(s)" | WORKS |
| B5 | A Short's topic taken from what wins now + one change | B | shorts2.py premise pick | - | Short premises logged ("cave hotter than your blood", "kitchen sink drained into outer space"); no line ties one to an outlier | CANNOT TELL (the Short row's premise source would tell) |
| B6 | Promote rule: Short -> long video | B | ladder.py:gate, watch | LADDER_ON TRUE, LADDER_READ_DAYS 3 | no "ladder gate" line in any tick | NOT FIRED YET (the long slot stops at A3 before the gate) |
| B7 | Writers' room early (pre-production) | B/C | preprod (cli preprod) | PREPROD_ON TRUE | 47715708940 (6 Dec): "No module named 'cv2'"; 48166262245: "pre-production: nothing due" | NOT FIRED YET (nothing due while no long video can start) |
| C1 | Short gate, 6 checks (open, plain, shape, kept, contract, psyche) | C | contract.py short stage | SHORT_SEAT_ON TRUE | 48455788308: "contract short: 6/6 pass"; 47649971224: "HELD ... short_open: the hook ends at 3.6 s (limit 3 s)" | WORKS |
| C2 | One rewrite of a hook that ends late | C | shorts2.py (short_open retry) | SHORT_OPEN_RETRY_ON TRUE | 48207076601: "the hook ended at 3.34 s, now at 3.29 s (limit 3 s)" then HELD; 47729475097: 3.22 -> 2.75 s passed | FIRES WRONG: half the tries lost (2 of 4 held) |
| C3 | Short file checks (moving, sound, variety, look) | C | contract.py short_file | LOOK_BAR_PCT | 48455788308: "look bar: void (no look kit) - the film is not held" then "contract short_file: 4/4 pass" | FIRES WRONG: look counted passed without being judged |
| C4 | A new sight every 1-2 s | C | shorts2.py:make | - | 47729475097: "30 s, 3 clips"; 48455788308: "37 s, 6 clips" | FIRES WRONG: a new clip every ~10 s and ~6 s |
| C5 | Loop: last line back to first | C | contract.py short_shape | - | 47729475097: "loop 0.002"; 48455788308: "loop 0.004" | WORKS |
| C6 | Designed voices | C | voice step | DESIGNED_VOICES_ON TRUE | 48455788308: "Inspector Vale: voice ... (designed)", "Dr. Grimm: voice ... (designed)" | WORKS |
| C7 | Breathing pause (a long-video rule) inside a Short | C | viewer's seat (breath) | BREATH_EVERY_S (30) | 48455788308: "1 breathing pause(s) of 0.7 s placed in the voice (one at least every 30 s)" | CANNOT TELL (fires; whether 0.7 s silence costs swipes needs retention, D) |
| C8 | Second jury on a Short's lines | C | jury via gem_pro | CHALLENGER_ON TRUE | 47649971224: "jury via gem_pro failed: Gemini 404" -> "degraded: jury answered by backup model gem_flash"; no 404 on 9-10 Dec | WORKS since 9 Dec (fired wrong 6-7 Dec) |
| C9 | Model discovery | C/F | models.py refresh | - | 47875228775: "models refreshed: ... 'gem_pro': 'gemini-2.5-pro'" then "gemini-2.5-pro answers 'not found'" | FIRES WRONG: picks a dead model; drift repairs it (E5) |
| C10 | Release sheet read-back (YouTube) | C/E | release.py:report; contract.py:p_release_sheet | RELEASE_SHEET_ON | 47753143493: "release_sheet: YouTube Shorts: tags DRIFT (the platform shows [], sent ['science', 'what if', 'whatif'])" | WORKS (tags not kept by YouTube: small cost) |
| C11 | Short cover, hashtags, title translations | C | release.py | SHORT_THUMB_ON TRUE, SHORT_LOCALIZE_ON TRUE | no line; release_sheet named only tags | CANNOT TELL |
| C12 | Long-video making (room, 52 script + 28 final checks, render, thumbnails, titles) | C | room2.py, contract.py, render.py | - | no produce job ran | NOT FIRED YET (after A3 lets a long video start) |
| D1 | Daily learning job | D | manage.py:learn (learn.yml) | LEARN_LOOP_ON TRUE | 5 runs 5-10 Dec, 12-37 min each, e.g. 48438597370 | FIRES WRONG: runs, reads no real number (D2-D4) |
| D2 | Reach: impressions and CTR | D | reach.py:daily | - | every learn run: "reach report skipped: ... 403 ... YouTube Reporting API has not been used in project ... or it is disabled" | FIRES WRONG |
| D3 | View counts of published videos | D | manage.py:learn analytics loop; brain.py:daily | - | every learn run: "view count failed for b60bT4S-lq4: int() argument must be ... not 'NoneType'" | FIRES WRONG |
| D4 | Retention reading (Visual Lab, microscope) | D | visual_lab, microscope | - | 47683506319: "Visual Lab: 0 video(s) with retention data, waiting for 4" | NOT FIRED YET (needs 4 videos with retention) |
| D5 | 48-hour breakout monitor (Short winner) | D | breakout.py:monitor | BREAKOUT_MONITOR_ON, SHORTS_BREAKOUT_X 3 | no line in any tick (logs only on fault) | CANNOT TELL (its Sheet rows for the 7 Dec Short would tell) |
| D6 | A winner's follow-up | D | ladder.py:watch | - | no line | NOT FIRED YET (no winner) |
| D7 | Watch time by country (language lane) | D | watch_tick (language watch) | LANGUAGE_WATCH_ON TRUE, 7 + 3 days | 48441816128: "no Short has been read by country yet" | NOT FIRED YET (first due ~17 Dec) |
| D8 | Short format arms judged | D | rule SHORT_ARMS | SHORT_ARM_MIN 8 | no line | NOT FIRED YET (needs 8 measured Shorts) |
| D9 | His verdict asked on a release | D/G | org/verdicts.py:sync | - | 47891435840: "owner verdicts: asked about the short 'The Cave Where Your Skin Fogs Up' (SH202612070132)" | WORKS |
| D10 | Knowledge Palace upkeep | D | org/palace.py:daily | - | 47553307087: "258 items, 258 in use" -> 48438597370: "267 items, 259 in use" | WORKS (internal; holds no real number) |
| D11 | Council, Board, pre-mortem, audit | D | org council, rnd, risk, audit | COUNCIL_ON | 47942123245: "council jury: council_gemini order 1: left a whole option unanswered - not counted" | WORKS (runs; internal) |
| E1 | Platform page watch, weekly, no Claude | E | facts_watch.py:run (drift row W1) | FACTS_WATCH_ON TRUE, FACTS_WATCH_URLS (10) | 47875228775 (7 Dec): "facts watch: 10 page(s) checked, 0 changed and classed" | WORKS (but see list 4: the monetisation-policy pages are not among the 10) |
| E2 | Policy news from the research model, pause asked | E | manage.py:trend_scout -> _ask_pause / guardian | GUARDIAN_AUTO_PAUSE FALSE, GUARDIAN_NEEDS_OFFICIAL TRUE | 47875228775 ran whole; no "policy" line (no critical official item) | WORKS (ran, found nothing) |
| E3 | AI (altered) label on upload, read back | E | release.py (yt_body ai_label), release.py:report | AI_LABEL_DEFAULT TRUE, UPLOAD_VERIFY_ON TRUE | 47753143493: release_sheet named only tags as DRIFT (its "ai" row kept) | WORKS (1 Short) |
| E4 | Reused-file / reused-script door (hashes) | E | Upload_Hashes | ANTI_MYTH_ON TRUE | no line | CANNOT TELL |
| E5 | Drift watch (models, API lines) | E/F | drift.py:run | DRIFT_WATCH_ON TRUE | 47875228775: "drift: gem_pro now runs on gemini-3.1-pro-preview (gemini-2.5-pro answers 'not found')" | WORKS |
| E6 | Not like the last ten Shorts | E | contract.py short_kept, short_variety | SHORT_SIMILAR_MAX 0.4 | 48455788308: "contract short: 6/6 pass", "short_file: 4/4 pass" | WORKS |
| E7 | Ad-safe words, made-for-kids re-check | E | AD_SAFE_ON; costguard.kids_check | AD_SAFE_ON TRUE | no line | CANNOT TELL |
| F1 | Machine-time count | F | machine_time.py:each_tick | - | 47974048361 "USD 4.05 ... left" (8 Dec) -> 48602839556 "USD 3.28 ... left" (10 Dec) | WORKS (counts; its effect is A3) |
| F2 | Month close, breakout fund carried | F | governor.py:rollover_month, record_month_close | carry max Rs 1,000 | 47638703963: "month 2026-12: reserve Rs 0 ... (last month cap Rs 0, spent Rs 0)" then "month records skipped: No module named 'cv2'" | FIRES WRONG: November read as Rs 0 (setup 47481099040 wrote "Rs 1,226 spent") |
| F3 | Prices of the live models | F | core MODEL_PRICES, cost | - | 48455788308: "gemini-3.8-flash has no row in MODEL_PRICES: ... costed at the higher of the Flash prices" | FIRES WRONG (ledger over-counts, never under) |
| F4 | Half-price batches | F | batch path | BATCH_ON TRUE | 47942123245/48166262245/48438597370: "batch path not used for ... (batch result errored) - normal call instead" | FIRES WRONG: full price every time |
| F5 | Tool and price watch | F | scout.py:weekly; steward.py:scout_card | SCOUT_ON TRUE, SCOUT_WEEKDAY 2 | 48192001048: "tool scout: 150 new image-to-video model(s) logged"; 47683506319: "steward scout: 29 new ... 24 not read yet" | WORKS (fires; whether he was told a number: CANNOT TELL) |
| F6 | Sheet calls per tick | F | core store (sheet calls line) | - | 47537625192: "n 424, quota 14"; 48602839556: "n ~100-180, quota 0" | WORKS since 7 Dec (quota errors only when another job overlaps, list 2) |
| F7 | Model picked by value | F | steward (setup) | - | 47481099040: "hero ... -> heygen/heygen-video/image-to-video (picked by value ... USD 0.02 a second)" | WORKS |
| F8 | The month's ceiling cell (his Rs 6,500) | F | BUDGET_CEILING_INR (SYSTEM.md ships Rs 5,350) | - | no log prints the live cell | CANNOT TELL |
| G1 | Morning message | G | digests.py:tick, notify | DIGEST_WA_ON TRUE, WA_ON TRUE | 47537625192: "Meta refused the template (morning)" + "daily message sent (email)"; 7-10 Dec: "daily message sent (whatsapp)" | WORKS since 7 Dec |
| G2 | Weekly message | G | digests.py:tick | DIGEST_WEEKLY_DAY Sun | 47604447201 (6 Dec): "weekly message sent (email)" after "WhatsApp send failed 404" | WORKS (e-mail only that week) |
| G3 | Dashboard taps reach the pipeline | G | cli dash_drain (owner_inbox job) | - | 47753143493: "dashboard action handled (ok)"; 5-6 Dec: 45 owner_inbox jobs each handled 0 inputs | WORKS (empty runs ended 7 Dec) |
| G4 | His WhatsApp replies | G | whatsapp.yml (wa_inbound) | WA_ON TRUE | 0 runs of workflow WhatsApp since 5 Dec | CANNOT TELL (no reply sent, or the relay not wired; the Worker would tell) |
| G5 | Department memos escalated to him | G | org/memos.py:escalate | ORG on | 7 lines, e.g. 48455670239: "memo M-090ED9DE0883 escalated to the owner: not resolved in time" | FIRES WRONG: internal memos land on him |
| G6 | Technical alarm on a dead model | G | notify (model_dead) | - | 47729475097, 47733779038: "owner message queued (model_dead): quiet hours or daily cap" | FIRES WRONG: clutter (drift fixed it itself) |
| G7 | Dashboard snapshot | G | dash.py:publish | - | no line (dashboard not opened by rule) | CANNOT TELL |
| G8 | Quiet hours, daily cap | G | notify | - | 47729475097: "owner message queued ... quiet hours or daily cap" | WORKS |
| G9 | Repair Bot | G | repair.yml | - | 47639055902, 47647969208 (after the cv2 crash): "no valid artifacts found to download", "find: 'err': No such file" | FIRES WRONG: ran 3 times, repaired nothing |
| G10 | First-run check (his red-line tool) | G | cli firstrun (floorkit.yml) | - | 47816066332 (7 Dec 12:03): "FIRST RUN: RED - Run_Log: a Sheets quota error at 2026-12-06T18:13:44Z" | FIRES WRONG: red on one old quota error (later ticks quota 0) |

Count: WORKS 29, FIRES WRONG 17, NOT FIRED YET 9, CANNOT TELL FROM LOGS 12 (67 rows).

## (1) FIRES WRONG, ranked by what it costs the views or the owner (smallest mend, no code written)
1. A2/A3 No long video this month: the machine-time room refuses every tick (USD 3.28 left; 1.44 + clock 2.47 needed).
   Mend: the month's machine-time line raised by USD 5 (his money; his "Budget +5 USD" tap) or the tick's minutes lowered (a tick that finds nothing due ends before Python setup).
2. D1-D3 Learning reads no real number: Reporting API 403 every day; view reader crashes on one video's empty count.
   Mend: switch on "YouTube Reporting API" in the Google Cloud project (one console switch); the view reader skips a None count.
3. A5/C2 Shorts pace ~5 public a month vs his 12: half the tries held on a hook 0.3-0.6 s over 3 s, one rewrite shaved 0.05 s.
   Mend: the rewrite is told the measured overrun and gets up to 3 tries before the hold.
4. C4 A new sight every ~6-10 s, not 1-2 s (3 clips in 30 s; 6 in 37 s).
   Mend: code-made cuts inside each clip every 1.5 s (crop, angle, push; free), counted by a "new sight" check.
5. C3 short_look counted as pass with "no look kit": the look is never judged.
   Mend: a void look check counts as not passed in the summary and files one look kit.
6. G5/G6 Memos and technical alarms land on him (7 escalations, 2 model_dead).
   Mend: an escalation stops at the Council while no video is in production; model_dead goes to him only when drift could not switch.
7. F4 Half-price batches error every time; full price paid. Mend: read the batch result's error once and fix that request field.
8. F2 Month close read November as Rs 0; the breakout fund carried Rs 0. Mend: re-run the month close now that cv2 loads.
9. G9 Repair Bot finds no artifact of the failed run. Mend: the failing job uploads its last_error.txt artifact before it exits.
10. G10 firstrun stays red on one old quota error. Mend: count only quota errors of the last 24 hours.
11. C9/F3 Model refresh picks a dead model; two live models have no price row. Mend: the refresh skips a model answering 404; add the two price rows.

## (2) Features that BITE each other on real runs
- The clock and the test runs vs the long video, over one month of machine time: refused in 78 ticks (8-10 Dec) while Checks used
  4,586 job-minutes, ticks 404, learning 111, setup 74 since 5 Dec (job times from gh). The room falls ~0.3 USD a day; it never reopens this month.
- Learning Loop or a Short vs the tick, over the Sheets quota: tick 47683587369 (6 Dec 18:13) 8 quota errors while learn 47683506319 ran;
  tick 48455670239 (10 Dec 02:20) "quota": 2 while Special reel 48455788308 ran. That 6 Dec error then turned firstrun RED (G10) for days.
- Model refresh vs drift, over the one cell gem_pro: 47875228775 "models refreshed ... 'gem_pro': 'gemini-2.5-pro'" then
  "drift: gem_pro now runs on gemini-3.1-pro-preview"; on 6-7 Dec the Short jury fell to the backup model meanwhile (C8).
- First-Shorts review vs his order "silence publishes" (item 223): SH202612100222 "-> AWAITING_APPROVAL" 10 Dec 02:31, not released by 17:23.
- (Not proven) the long video's breathing pause put into a 30-37 s Short (C7): 0.7 s of silence; retention would tell.

## (3) What his messages said on real runs (as far as a log shows)
- No log carries a message's text; only its kind and the road it took.
- 5 Dec 15:42: morning and "needs" refused by WhatsApp ("Meta refused the template"); the morning message went by e-mail.
- 6 Dec 03:40: morning refused by WhatsApp; the weekly message went by e-mail; no "daily message sent" line that day.
- 7, 8, 9, 10 Dec 03:42-04:03 UTC: "daily message sent (whatsapp)".
- Cards: special_ready for SH202612070132 (he approved 7 Dec 05:07); verdict ask on that Short (7 Dec 18:31); special_ready for SH202612100222 (10 Dec).
- Clutter by kind: 7 department memos escalated to him (5-10 Dec); 2 model_dead alarms (7 Dec 01:33, 02:11) for a model drift had already replaced;
  the machine-time hold (MT.held) runs every tick from 8 Dec - its text and how often it reached him are not in the logs.

## (4) Lines A to G with NO living feature behind them
- D LEARN: nothing reads a published video's real numbers. Reach is 403, views crash, retention has 0 videos, the breakout monitor writes
  nothing to the log. Nothing changed the next pick: the premise bench is judged by two models, not by numbers. Still model-only, no Claude needed.
- E POLICY: the page watch is alive and Claude-free (10 pages weekly, 7 Dec). But only one is a YouTube page (support answer 72851, the YPP
  overview); the monetisation-policy pages (inauthentic / mass-produced, reused content) and the altered-content label page are not watched.
  The other policy road is a Gemini web search inside the Trend Scout, not a re-read of the pages.
- A SHOTS (long videos): no living path this month (A3). Cross-posting to Reels/Facebook: no log shows it alive (A8).
- B PICK: outliers are filed (B1) but no log ties a Short's topic to one (B5).

## (5) What could not be read, and why
- Message texts, the dashboard, the Sheet (Settings cells: PAUSED history, SHORTS_PER_MONTH, BUDGET_CEILING_INR, card defaults), the Worker's
  own clock and relay logs: barred by the brief; the code logs no text.
- Instagram/Facebook posting, HD gate, breakout monitor, dashboard snapshot, anti-myth, ad-safe, kids check: they log only on fault.
- Pipeline run 47900190641 (7 Dec 19:21, repository_dispatch): "queued", no job, never ran.
- Checks run logs (test runs, not the pipeline) and 163 skipped Repair Bot runs: not read (no app step ran).
- Code after origin/main 44346aa (7 Dec): not fetched (brief). Laptop-era runs (5-6 Dec) ran branch code of that day.
- 0 commands denied. Scratch: C:\Users\rrahu\RE_TOOLS\live_audit\ (logs, app, jobs.txt, runs.json, checks_jobs.txt).
