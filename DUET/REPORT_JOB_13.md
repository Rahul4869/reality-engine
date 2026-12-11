CREDIT: USD 129 of 500 used

# JOB 13 - the papers are true, and one page for him

Head checked: bed808b (the final head), on branch duet/papers. Documents only: no product code and no other document was changed.
Added: docs/CURRENT/AFTER_DELIVERY.md. `python tools/gen_docs.py` left SYSTEM.md unchanged (nothing to commit); `python tools/plan_guard.py` GREEN;
docs tests green (see the end).

How the check was done. The five buyer papers (BYPRODUCTS, DAILY_ROUTINE, FIRST_RUN, MANUAL, SETUP_GUIDE) were read sentence by sentence and each
fact looked up in the code and in core.DEFAULTS. CONCEPT was checked by hand on every number and name (shares, lengths, cadence, cells, checks).
PLATFORM_FACTS: only whether the code follows each row (no web). OWNER_REQUIREMENTS_LEDGER and ENFORCEMENT_MATRIX by script: every backticked
reference (a `contract:` check, an `fn:` function, a path, a cell, a dotted name) was resolved against the head (import + getattr, contract.FEATURES,
core.DEFAULTS, core.TABS, files), and each `fn:` name was required to appear at least twice in the code outside tests (defined + used); plus the
meta-tests tests/test_v111_enforce.py and tests/test_docs_current.py (51 passed). Ledger money figures were spot-checked against core.DEFAULTS.

## (a) FALSE sentences, most harmful first

1. MANUAL.md, "Settings": "`PAUSED` set to TRUE stops everything." FALSE. The daily learning job is not stopped by the pause and its weekly deep
   research is paid: whatifs/cli.py:179-183 (learn runs research_round with no pause test), whatifs/cli.py:13-23 (research_round), whatifs/org/rnd.py:332-340
   (deep_due asks no pause). The hand-started jobs also still run: whatifs/cli.py:133-134. (The cell's own note says the same false thing: whatifs/core.py:463.)
   Harm: he pauses to stop spending and money still goes out.
2. DAILY_ROUTINE.md, after step 3: "It is generated from the code and never typed, so it is never out of date" (about SYSTEM.md section 15, "what
   silence does"). FALSE in effect: the generator writes "nothing changes" for any kind without a registered default handler (tools/gen_docs.py:257),
   but the card itself carries a different default that does run. "A video is taking off": table says nothing changes; the card says the follow-up is
   made and it is already ordered (whatifs/ladder.py:398-408, default "the follow-up is made"). Also "An occasion special" (whatifs/occasions.py:125,
   "it goes ahead as planned"), "Pick title + thumbnail" (whatifs/packaging.py:118, "A goes out"), "The next long video" (whatifs/ladder.py:256,
   "this topic is made"). Harm: he believes his silence changes nothing when it spends money or publishes.
3. MANUAL.md, "Money": "`BUDGET_CEILING_INR` is the most a month may cost, everything included". FALSE: the cell's own note calls it the cap for AI and
   services with Rs 6,500 all-in as the ceiling (whatifs/core.py:481, BUDGET_CEILING_INR note); GitHub machine time is a separate USD limit
   (whatifs/core.py:1222 MACHINE_LIMIT_USD) and builds and repairs run on his Claude plan, outside the cap (.github/workflows/claude-build.yml:2-3).
4. DAILY_ROUTINE.md, step 2 IF RED: "a card that stays open is answered by its own rule when its time ends". FALSE for cards with no clock: whatifs/notify.py:58
   (WAITS: "cards with no clock"), whatifs/specials.py:486-489 (a Short with no check result: no expiry), whatifs/builds.py:178-181 (a change card never
   expires while its pull request is open). Harm: he waits for a card to settle itself that never will.
5. CONCEPT.md, "Every topic starts as a Short": "Three Shorts a week, twelve a month". FALSE on the head: SHORTS_PER_MONTH ships 8 (whatifs/core.py:945;
   SYSTEM.md section 1 "8 a month at most"). Twelve is his plan and the live Sheet's value, not what the code ships.
6. MANUAL.md, "Secrets": "Keys live only in your repository's secrets and in your own environment". FALSE: the dashboard Worker holds its own keys
   (relay key, GitHub dispatch key, session key) in Cloudflare's secrets: mission_control/worker.js:18-27.
7. DAILY_ROUTINE.md, step 1: "it goes to WhatsApp if you set that up, else to the address in `OPERATOR_EMAIL`". FALSE in its "else": the morning message is
   mailed every time, WhatsApp or not (whatifs/digests.py:128 push and :133 mail, both always tried). Harmless.
8. MANUAL.md, "Money": "No paper of this package states a price". FALSE: PLATFORM_FACTS.md states prices (for example the hero clip model "USD 0.02 a
   second") and the generated SYSTEM.md section 14 states rupee costs. Harmless.

Not a sentence of a paper, but found while checking (see FOR THE DESK 1): the dashboard button "Undo the last change" does nothing -
mission_control/mission_control.html:1335-1337 sends the verb UNDO, and whatifs/dash.py:489-564 (route) has no UNDO branch: it answers
"That action is not allowed." (proved: `dash.route('UNDO')` -> (False, 'That action is not allowed.')). The confirm sheet promises "The last setting
or merged change is reverted".

## Counts per document (units: sentences; table rows for the two tables)

| document | units | true | false | cannot tell | how |
|---|---|---|---|---|---|
| BYPRODUCTS | 20 | 17 | 0 | 3 | by hand; the baseline "25 hits in 13 files" recomputed (truth.PERSONAL_BASELINE: 25, 13) |
| DAILY_ROUTINE | 13 | 8 | 3 | 2 | by hand |
| FIRST_RUN | 7 | 6 | 0 | 1 | by hand (cli.py:139-166, 257-265; firstrun.py) |
| MANUAL | 31 | 24 | 4 | 3 | by hand |
| SETUP_GUIDE | 24 | 21 | 0 | 3 | by hand (google_signin.py, buyer.json, setup.yml, voice wait 72 h) |
| CONCEPT | 73 | 60 | 1 | 12 | by hand on numbers and names; 41 code references resolve |
| PLATFORM_FACTS | 61 (59 rows + 2) | 30 | 0 | 31 | "true" = the row names code and that code exists and follows it (29 rows + 1 sentence); the rest name no code consequence |
| OWNER_REQUIREMENTS_LEDGER | 245 | 140 refs resolve | 0 | the prose | script: 141 references, 140 resolve; the 1 other (`owner.platform_features`) is a Palace key that exists in whatifs/org/seed/owner.json:140; money figures match core.DEFAULTS |
| ENFORCEMENT_MATRIX | 415 rows | 407 | 0 | 8 | script: all 1,443 references resolve; 407 rows name a check or function that exists and is used; 8 rows name none; meta-test green |

CANNOT TELL, grouped by reason:
- Live data the code cannot show: CONCEPT "No real video has been made by this code yet"; DAILY_ROUTINE "no message by the afternoon means the clock stopped"
  (it may also mean the mail failed); FIRST_RUN step 3's "it names the cause".
- Aims and taste, not code facts: CONCEPT "The product is a feeling" block (awe, wit, "never AI slop"), MANUAL "It is a tool, not a promise".
- Behaviour of a person or of another program: SETUP_GUIDE "A Claude Code session does everything code can do and never types a key", "the session never
  sees the values"; MANUAL "Each ends on one line you can trust"; "Code writes some cells itself; the note says so" (not checked on all 1,295 notes).
- Outside platforms: 30 PLATFORM_FACTS rows that name no code consequence; PLATFORM_FACTS "a build updates the matching flag" (no code makes a build from a
  platform change by itself: whatifs/facts_watch.py:186 only sends a card).
- The ledger's prose beyond its references (decisions and his words, recorded history): a record of what he said cannot be contradicted by code.
- ENFORCEMENT_MATRIX: the script proves each named check or function exists and is used, not that the row's prose equals its behaviour; spot-checked
  rows (alarms never muted: notify.py:319-325; tweak auto-merge: builds.py:160-181) matched.

## (b) AFTER_DELIVERY.md, sentence by sentence, with the code line

What runs by itself, and when
1. Every 30 minutes the regular check runs on GitHub's machines, makes and releases what is due, carries out taps - .github/workflows/pipeline.yml:4 (cron 7,37), SYSTEM.md section 7 (dash_drain, tick, produce); whatifs/manage.py:368 tick.
2. Every hour pre-production can write a coming slot's script early - .github/workflows/preprod.yml:6 (cron 17 * * * *); whatifs/preprod.py:1 (the writers' room for a future slot runs early).
3. Daily about 3:11 pm India time, learning reads numbers and runs the week's research when due - .github/workflows/learn.yml:4 (41 9 UTC = 15:11 IST); whatifs/cli.py:179-183; whatifs/org/rnd.py:332-340.
4. Mondays the trend scout; the 1st the monthly brief - .github/workflows/trends.yml:4 (23 5 * * 1); .github/workflows/brief.yml:4 (15 6 1 * *); whatifs/cli.py:177-185.
5. At most four long videos a month on Saturdays (US Eastern), three Shorts a week, at most eight a month, fewer when money does not pay - whatifs/core.py:812 (STANDARD_MAX_LONG_PER_MONTH 4), :465 (PUBLISH_DAYS Sat), :944-945 (3 a week, 8 a month), :1447 (SPLIT_ON).
6. Every topic starts as a Short; the long video is about the Short its numbers picked, unless Make it anyway - whatifs/core.py:1412 (LADDER_ON); whatifs/ladder.py:311-316 (refuse card, "Make it anyway").
7. Every morning at or after 9:00 India time one message, by e-mail and on WhatsApp when set up; Sundays the weekly one with the week's numbers - whatifs/core.py:870-872; whatifs/digests.py:40-47 (due), :88-94 (weekly numbers), :128 and :133 (push and mail); whatifs/manage.py:505.
8. "Needs you:" counts waiting cards; each open alarm gets "ALARM open:" - whatifs/digests.py:95-99.

The cards
9. A card reaches dashboard, e-mail and WhatsApp when set up; a tap in any is the same answer - whatifs/core.py:1655 (TWO_SCREENS_ON note); whatifs/notify.py:13-14 (any entry point: email, dashboard, WhatsApp); whatifs/notify.py:508 (answer).
10. After a dashboard tap, the recent events say done or not done - whatifs/dash.py:576-598 (handle_action, _ack); whatifs/dash.py:946-952 (_events "You tapped ...: done./not done.").
11. Alarms at once, any hour, no daily limit, with their buttons - whatifs/notify.py:319-325 (_alarm: no quiet hours, no daily cap); whatifs/org/risk.py:72 (Open the uploads), :79 (I deleted it / Close the uploads now); whatifs/manage.py:798, :814 (Pause 7 days / Resume now); whatifs/manage.py:604 (money_stop); whatifs/notify.py:33 (alarm kinds incl. pipeline_stop).
12. Failed check held: Rewrite or Fix, Approve anyway where offered, Drop it, Discuss records - whatifs/contract.py:1641-1650 (owner_card buttons); whatifs/contract.py:1731 (Discuss "recorded").
13. Held after first-view or look test: Publish anyway, Drop it, Discuss - whatifs/org/floor.py:574; whatifs/org/look.py:285.
14. First three long videos and first three Shorts wait for Approve - whatifs/core.py:1053 (CREATIVE_REVIEW_FIRST_N 3), :950 (SHORTS_REVIEW_FIRST_N 3); whatifs/episode.py:1284-1290; whatifs/shorts2.py:1254-1256.
15. Long video: Approve, Hold, Discuss; Short: Approve and Remake (a new one) - whatifs/contract.py:1847; whatifs/specials.py:474; whatifs/dash.py:21.
16. Merge puts a change live, Reject closes it - whatifs/builds.py:194, :67-84 (merge_pr, close_pr), :112 (tap).
17. Verdict Good / Not good on every public Short and live long video; "Your line for the film" asks one sentence - whatifs/org/verdicts.py:107; whatifs/maker.py:77; CONCEPT.md (his verdict, the maker's line; checks owner verdicts and makers_line).
18. Taking off: Stop it; the follow-up is already being made - whatifs/ladder.py:398-408.
19. Other cards: pick / OK / Done; a done-for-you card carries Undo or Take it down - whatifs/packaging.py:118; whatifs/replan.py:45; whatifs/steward.py:75; whatifs/org/duties.py:121; whatifs/org/strategy.py:542 (Undo); whatifs/contract.py:1526 and whatifs/episode.py:1277 (Take it down).

Silence
20. At a card's end its written default is carried out - whatifs/notify.py:531-556 (expire_defaults).
21. A checked long video waiting for review: approved by silence after three days or sooner when the slot is closer, public on its slot; Take it down until the slot - whatifs/contract.py:1825-1830 (await_approval arithmetic and tail); whatifs/core.py:1663-1664 (72 h, 12 h).
22. A long video the stranger's look did not pass is never posted by silence; the next long video takes its place - whatifs/contract.py:1536 (STRANGER_DROP), :1557; whatifs/episode.py:1288-1290.
23. After the first three, a long video is scheduled by itself with Take it down - whatifs/episode.py:1276-1277.
24. A checked Short is posted after three days; a Short whose checks did not all pass never by silence - whatifs/specials.py:480-483 (CREATIVE_REVIEW_WAIT_H), :484-489, :452-455 (keep_short: no clock); whatifs/shorts2.py:1250-1253.
25. A film the first-view test could not judge goes public by itself after about 20 hours, sooner near its slot - whatifs/episode.py:1292-1295; whatifs/org/floor.py:541-546; whatifs/core.py:1335.
26. A failed-check video stays held - whatifs/contract.py:1641 (default "stays held").
27. A change ordered from the dashboard and every repair wait for Merge - whatifs/dash.py:517 (BUILD -> kind "feature"); whatifs/builds.py:189-195 (only a tweak auto-merges); tools/repair.py:102 (repair kind); whatifs/core.py:503 (AUTO_MERGE_REPAIRS FALSE).
28. A setting the pipeline wants stays until approved - whatifs/org/execute.py:924-926 (default "it stays as it is" / "nothing changes until you answer").
29. A dated duty stays until Done - whatifs/org/duties.py:121-124.
30. While paused no default runs; they run at the first check after resume - whatifs/manage.py:385-407 (the paused branch never calls notify.tick, comment "no default runs"); whatifs/notify.py:700 (defaults run in notify.tick).

Ordering a change or a repair
31. The box "Type anything: an idea, a wish, a worry"; kept word for word and answered - mission_control/mission_control.html:1125; whatifs/dash.py:568-574 (_input); whatifs/org/desk.py:358-381 (take).
32. Some wishes taken at once (Shorts a week); a code change comes back with Build it / Not now - whatifs/org/desk.py:11-14 (PATTERNS), :409-411 (change_request -> idea), :517 (Build it / Not now).
33. Build it starts Claude Code on GitHub; branch, checks, then the Merge/Reject card - whatifs/dash.py:509-521 (BUILD); whatifs/builds.py:21-34 (request_build); .github/workflows/claude-build.yml:76-95 (builder), :144-146 (Checks, build_ready); whatifs/builds.py:183-195.
34. Runs on his Claude plan, not his Claude balance, uses machine time, starts only when machine time has room, at most 40 turns or 90 minutes - .github/workflows/claude-build.yml:2-3 ("on the owner's Claude plan ... no API money"), :24-31 (40, 90); whatifs/builds.py:31-33 (MT.room); whatifs/core.py:828 (BUILDS_ON note).
35. A crashed job is repaired the same way, at most three a week, never twice for one error - .github/workflows/repair.yml:1-12; tools/repair.py:82-87, :98-103; whatifs/core.py:504, :1187.
36. If Claude Code cannot start, Claude's paid service writes the repair from his balance - tools/repair.py:104-110 (falls back to models.ask("repair") with the API key).
37. Weighing his words costs at most 40 rupees a month - whatifs/core.py:1706 (DESK_MONTHLY_CAP_INR 40); whatifs/org/desk.py:383-393 (weigh, one strong call), :486-490 (the cap).

Balances
38. One row per service: fal, Google, Claude, GitHub - whatifs/dash.py:741-744 (RECHARGE), :886-930 (_balance_rows).
39. Each row: recorded recharges minus spending, about when it runs out; the service's page is the final word - whatifs/dash.py:905-909 (src), :889-891 (until), :942 ("The provider's own page is the final word").
40. Recharge opens the service's own page; GitHub's is Raise budget - whatifs/dash.py:741-744; mission_control/mission_control.html:997-998 (rechargeLink, "Raise budget").
41. After paying, I have recharged + the balance in USD; GitHub: I raised it + the dollars added - mission_control/mission_control.html:808; whatifs/dash.py:747 (FUND_WORDS), :965-981 (funded).
42. "Not counted" until a first recharge is recorded - whatifs/dash.py:901-904 (UNTRACKED rows).
43. When fal has run out, no new picture or clip is bought until recharged - whatifs/governor.py:564-570 (_left_ok > USD 0.40; fal_allowed); whatifs/media.py:164, :226, :298 and whatifs/episode.py:803 ("fal credit exhausted"). (Claude was left out on purpose: claude_allowed only gates extras - whatifs/org/finance.py:251, strategy.py:417 - so an empty Claude balance is not proven to stop work.)
44. Once a month the recharge advice in the morning message - whatifs/dash.py:23 (NOTES treasury), :357; whatifs/core.py:1524 (RECHARGE_ADVICE_ON TRUE).

When a service fails
45. A failed job is tried again at its next run; the events say so - whatifs/dash.py:948-949 ("had an error. It is tried again at its next run.").
46. A dead model: a backup answers, a replacement is looked for at every run - whatifs/drift.py:529-531.
47. Month's money reached: scheduled videos still go out, new ones start on the 1st - whatifs/manage.py:599-606.
48. YouTube keeps uploads private: new videos wait, nothing spent - whatifs/manage.py:223 (audit_gate); whatifs/core.py:744.

What he never needs
49. No step runs on a computer of his: every job runs on GitHub's machines; he answers on his phone - .github/workflows/*.yml (every job runs-on ubuntu-latest); mission_control/worker.js:7-16 (the phone dashboard).
50. He never opens Claude Code himself: it builds changes and repairs on GitHub - .github/workflows/claude-build.yml:75-79 (anthropics/claude-code-action).
51. The one plan the code relies on is his Claude plan, for builds and repairs; fal, Google and Claude's service are recharged balances; GitHub against his budget - .github/workflows/claude-build.yml:2-3, :81-83 (CC_OAUTH_TOKEN); whatifs/dash.py:741-747; whatifs/core.py:1222 (MACHINE_LIMIT_USD).
52. WhatsApp is optional; without it every message reaches him by e-mail and on the dashboard - whatifs/notify.py:301-318 (mail: every message, the screens), :319-325 (alarm mailed; "where WhatsApp is not set up ... stamped when the mail went"); whatifs/digests.py:133.
53. A few cards ask for a step in YouTube Studio (set to private; link a Short to its long video); no code can do those - whatifs/contract.py:1840-1843 (Set it to Private in YouTube Studio); CONCEPT/PLATFORM_FACTS related-video row and whatifs/release.py (the owner's row, never done by the machine); whatifs/shortslab.py:45 (linkpack, Done).

## FOR THE DESK (most important first)

1. The dashboard's "Undo the last change" is a dead button (mission_control/mission_control.html:1335-1337 sends UNDO; whatifs/dash.py:489-564 has no
   branch; answer "That action is not allowed."). Its confirm sheet promises a revert. Either build the UNDO route or take the button out. The page I wrote
   does not mention it.
2. "He never needs any subscription" cannot be written truthfully: every change and every Claude Code repair runs on his Claude plan (secret
   CC_OAUTH_TOKEN, .github/workflows/claude-build.yml:2-3, :81-83; BUILDS_ON note whatifs/core.py:828). The page says so in plain words. If the plan is to
   be avoided, the build route needs the API (paid, from the balance) as its default - a build decision.
3. PAUSE does not stop all spending (FALSE 1). The weekly deep research and the Observatory run in the learning job while paused. Decide: either the
   learning job's paid parts ask manage.paused(), or MANUAL/the cell note stop promising "stops everything". My page states what the code does.
4. SYSTEM.md section 15 ("what silence does") reads only the register, not the card's own default (tools/gen_docs.py:257); for "A video is taking off",
   "An occasion special", "Pick title + thumbnail" and "The next long video" it says "nothing changes" while silence makes, posts or picks something.
   DAILY_ROUTINE sends him there. The generator should read each kind's real default (the `default=` its callers pass).
5. SETUP_GUIDE never sets up the dashboard (Cloudflare Worker, CF_* secrets), the Claude plan secret CC_OAUTH_TOKEN, the merge token GH_MERGE_TOKEN, or the
   Meta keys for Instagram and Facebook; yet AFTER_DELIVERY (true to the code) describes the dashboard, Build it and Merge. A buyer following SETUP_GUIDE alone
   has no dashboard and no builds. Needs a setup step or a pointer to mission_control/MISSION_CONTROL_BUILD_AND_DEPLOY.md.
6. SETUP_GUIDE sets PAUSED TRUE only at step 7, after the secrets (steps 3-5) and the Sheet (step 6) exist while the pipeline's 30-minute schedule is
   already live from step 1, and PAUSED ships FALSE (whatifs/core.py:463). The voice wait (manage.py:545-551) and the upload lock "unknown = locked"
   (core.py:744) probably keep anything from going out in that window, but nothing in the guide says so. Consider PAUSED TRUE as the shipped default of a
   new Sheet, or step 7 before step 3.
7. The dashboard's Money modes text says Standard = "Two long cases a week (Tue + Sat)" (whatifs/dash.py:233-234) while the code ships one a week on
   Saturdays, four a month (core.py:465, :812). Wording on his screen that is not true.
8. The cell note of SHORTS_PER_MONTH ships 8 while his plan (ledger, CONCEPT) is 12; the live Sheet holds 12 per the notes. CONCEPT says twelve; a new
   Sheet gets eight. Pick one truth for the papers.
9. Whether the YouTube Studio steps (set private, link a Short, A/B test start) can be done on a phone is an outside-platform fact; I did not claim it.

## Docs checks run after adding the page

- python tools/gen_docs.py: wrote SYSTEM.md, no diff.
- python tools/plan_guard.py: PLAN GUARD: GREEN.
- python -m pytest tests/test_docs_current.py tests/test_patch1_wf.py tests/test_v89.py -q -p no:cacheprovider: 87 passed.
- python -m pytest tests/test_v111_enforce.py tests/test_docs_current.py: 51 passed (before the page).
- python -m pytest tests/test_v12_b10.py tests/test_v111_enforce.py tests/test_v12_exec.py (the other tests that name docs/CURRENT): 230 passed (16 min).
- After the last two sentence edits of the page: tests/test_docs_current.py 37 passed; gen_docs no diff; plan_guard GREEN.
