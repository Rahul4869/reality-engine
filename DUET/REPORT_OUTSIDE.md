# REPORT OUTSIDE - an alarm outside GitHub, a monthly doctor, a rule card that can order its repair (22 Dec 2026)
Branch desk/outside-22dec, cut from desk/forever-22dec 0f58106e. Not merged, no pull request, nothing deployed, no paid call, no key read, no workflow started.

## What works now that did not
1. ALARM OUTSIDE. mission_control/worker.js:210 `outside`, called by `watchdog` (:151) from Cloudflare's own clock (:371, every 10 minutes). Six starts refused in a row, or no good end for 12 hours: the Worker writes on WhatsApp once a day, at most 3 days, with GitHub's own reason and the one thing to do; then one line "It runs again". Quiet while paused for good (whatifs/dash.py:700 sends the pause's end). Setting: Cloudflare variable WATCHDOG_ALARM_H, default 12, 0 = off. **It is OFF until the owner does the steps below.** Rs 0 a month; at most 4 template messages an outage (ceiling Rs 1 each).
   Replay of GitHub's 622 real runs through the new clock: on 12 Dec it would have written at 08:18 UTC, 4 hours after the first refusal, and "It runs again" at 14:58 UTC; no false alarm after 5 Dec (MEASURED).
2. THE WAY TO CLOUDFLARE is by hand: no workflow deploys worker.js, only the page (CHECKED). Steps: mission_control/MISSION_CONTROL_BUILD_AND_DEPLOY.md, "Amendment OUTSIDE".
3. MONTHLY DOCTOR. .github/workflows/checkup.yml: the 2nd, tried again until the 6th; job `life` (:35, free, no key) then job `look` (:65) -> whatifs/cli.py:220 -> whatifs/checkup.py:141 `run`. Code counts what came back since the last Resume; one paid look (:169) names at most 3 faults of it; each is one card with "Build fix"; silence builds nothing. Nothing found = one line on the page (dash.py:1201), no message; nothing came back = no paid call. Cells: CHECKUP_ON TRUE, CHECKUP_MAX_INR 25. At most Rs 19.19 a look at the shipped prices (CHECKED), ordinary about Rs 5 to 10 (INFERRED), growth money (`governor.extras_allowed`).
4. RULE CARD. whatifs/manage.py:968 `_ask_pause` (weekly scout) and the late card (:430, every tick) offer "Build fix" beside "Pause 7 days". The order: caretaker.py:39 `policy_order`, the page's changed sentences (facts_watch.py:100), read only from YouTube's own page; sent by the tap (caretaker.py:77) as a feature build, which waits for Merge. Cell POLICY_ORDER, written by the code. Rs 0 a month; a tapped build costs what builds cost today.
   Never by itself: a page change on AI film, disclosure or income is no longer an "adopt it?" question of the organisation (org/rnd.py:346); before, its answer could end in a turned setting (INFERRED from the chain research, board, council, ticket).

## The owner's steps (once, about 5 minutes, after the merge)
1. GitHub: folder mission_control, file worker.js, "Copy raw file". 2. dash.cloudflare.com: Workers & Pages, `re-relay`, Edit code, replace everything, Deploy.
3. `re-relay`, Settings, Variables and Secrets, Add: type Secret, name WA_TOKEN, value = the same text as the GitHub secret WA_TOKEN; Deploy. This is the only key, typed only there.
4. Settings, Trigger events: `*/10 * * * *` must stand there. 5. Send `menu` to the bot: within 20 minutes "The alarm outside GitHub is on" comes. After an hour without it: paste the key again.

## Tests, red then green
test_worker.mjs 11 of 12 new red, now 29 of 29. test_outside_alarm.py 5. test_outside_doctor.py 32 and 1 skip with its reason. test_outside_rule.py 26 red, now 34. 29 planted breaks of points 3 and 4 were each caught.
Neighbours, from a copy of 49073b63: 116 files whole (1,962 passed) and, of 25 long files with film renders, 306 tests, among them all that touch this change; 1 red - test_v12_b0b.py, red on the base too: this machine's soundfile is newer than the pin (MEASURED). The other tests of those 25 files were not run.
Pins moved by design: 84 asking kinds, 28 workflows, the organisation's cost lines, the repair bot's list, the buttons of two policy cards. plan_guard GREEN, gen_docs without a difference.
version() before = after: filmjudge 6c6385c10ac3, stillsproof 08c469298573, topicgate fd6dc0647683 (CHECKED).

## Not done, not checked
- NOT CHECKED: a real WhatsApp from the Worker; whether its GitHub key may read the refusal's text (without it the message says "look at its billing page"); whether an old WhatsApp key stays valid when a new one is made; the real paid look; the whole suite and the rehearsal.
- tools/livesim.py appeared on its branch during this work, marked "work in progress". It is not copied here: the join brings it, and the seam starts it by itself. Run beside this branch: 11 days, no job ended red, one break: "2026-12: 0 public of 18 planned (made 0, held 0, failed 0)". The base without this branch gives the same line (MEASURED): not from here, cause not looked for, worth a look before the Resume. 70 days take about 10 minutes (INFERRED). It ends 0 with breaks too, so the doctor reads its break lines.
- The other card on page changes (`platform_change`) keeps its one button: two cards with Build fix for one rule could start two builds.
- One tap closes the rule card: after "Pause 7 days" its Build fix is gone (CHECKED).
- Commit 9a5f5477 was pushed with one pin red (test_repair_hears_shorts.py); 49073b63 mends it.
## Wrong in the papers: the Worker cannot write without a key of its own (none of its keys can send). The changed sentences were not kept anywhere, and the page watch runs before the rule card in the same job, so the card alone could not have had them.
## Files others also touch: manage.py, core.py, notify.py, plain.py, costguard.py, dash.py, models.py, rnd.py, repair.yml, SYSTEM.md, ENFORCEMENT_MATRIX.md. Protected files changed: manage.py, core.py, costguard.py, models.py, org/rnd.py.
