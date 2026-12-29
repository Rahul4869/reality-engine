# M9b - second step, on top of M9.patch (apply M9, then M9b). Nothing pushed, no key used.
## GO-LIVE: paste the new mission_control/worker.js into Cloudflare by hand. Without it "New PIN" answers "Not saved".
## Done
1 Lost phone. Tokens were ALREADY bound to the PIN (worker.js sessionK); the gap: "Save PIN" never showed once a PIN existed. Added: controls, "New PIN"
  (worker.js api/pin): old PIN, then new twice. Every login ends, this phone's too. A phone only still signed in gets 403 (PIN must be typed within 5 min).
  Cloudflare's store can take about a minute (developers.cloudflare.com/kv/reference/faq/). Forgotten PIN still needs a helper.
2 Pause. core.py PAUSED note and 4 page texts: next run within 30 min (pipeline.yml cron), about 55 if GitHub is late (worker.js 45 + 10 min clock).
  cellmoves.true_notes swaps the old note on the live Sheet at the first job after the merge; a note he typed himself stays.
3 Money: CLAUDE.md:18 and SYSTEM.md (via gen_docs.py) say the ceiling stands in cell BUDGET_CEILING_INR; test_docs_current follows.
  README and docs/CURRENT: one old figure shown as current (ledger "Rs 5,000/month all-in"), now marked replaced.
4 All wrong relay/ and dashboard/ paths in the dashboard paper (not only lines 6 and 107); START_HERE step 6 follows.
5 publish.py _yt_said_no: a 4xx on upload (not 408, 429, quotaExceeded, or a lost session) on two days gives ONE card "A part stands still" with YouTube's words
  and "Open YouTube Studio on your phone, it says what it needs." New cell YT_REFUSED_ON; an accepted upload clears it. It stops nothing. One matrix row.
  "Two days in a row" = two days on which an upload was TRIED, none taken between: Shorts go 3 a week, so calendar days could miss it for good.
  The API has no field for "prove who you are". It would show as an upload error (developers.google.com/youtube/v3/docs/errors: youtubeSignupRequired,
  channelSuspended...). Accepted-then-"rejected" uploads already get a card (shown.py). longUploadsStatus speaks of long-upload rights only.
6 OWNER_HELP rewritten in plainer words, words explained; 53 lines.
## Corrections to what I told you in M9
- A PAUSE DOES NOT HOLD a drawn long film already dated on YouTube (hold_scheduled reads tab Episodes only; test_m9b pins it). Not "within the hour": at its own hour.
  I described it, did not change it. It is the fault I would mend next. The owner page says: set every Scheduled film to private in Studio.
- test_dash_panel was red only because Chrome could not start here. With a wrapper it is 24/24.
## Tests
- Red first: 8 test_m9b tests, 2 node tests, the changed docs test. Then green: node 25/25; test_m9b + test_help_pages; plan_guard; gen_docs run.
- New PIN walked in real Chrome against the real worker (wrong old PIN, mismatch, saved, old PIN dead, new one opens).
- Before you stopped the full run: 885 of 1168 files had a result. All 82 that drive the real upload road, read the cell notes or are mine: 2136 passed, 3 failed.
  Then test_v94b + test_v12_owner_face 35 passed; test_v12_b10 package/guide subset 15 passed.
- RED, and red on the untouched commit with the same test names: b_years2_24dec, clickkept_29dec, comicstage, family_27dec, job63_repairs, k1_repairread,
  lightleads_27dec, locked_voices_28dec, long_road, proof_27dec, row18_24dec, seams_26dec, signin_dead_22dec, stagefilm, stageframes_27dec, steady2_24dec.
## Not seen
- The whole suite; in particular 30-odd slow files that import publish or gen_docs only offline (most of test_v12_*) have no result here.
- A real Cloudflare worker, a real YouTube refusal, the live Sheet, a real phone. Browser-drawing tests found no drawer here (CHROME unset).
