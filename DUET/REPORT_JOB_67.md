REPORT JOB 67 - films in order, true books, the way back to uploading by program (branch duet/job67-years from a5cc4b02; no pull request)
The task's USD 160 stop cannot be read from here; no paid call was made. Each part: its test red on a git-archive copy of the base, green after; WI_FAKE=1.
The parts were made side by side from a5cc4b02 (1-3, 5, 7-9) or from abddc3d3 (4, 6, 10) and put on this branch in order.
1 MENDED (b731ee53). release.settle walks hit follow-ups first, then by the hour a film was made; an older film of the same kind held this tick
  holds the newer one back (no try counted), at most 6 h from the first time it held one ("holds_since"); a closed record holds nobody.
  tests/test_job67_order.py. Not checked: the clock is not reset if the older one waits again long after its first hold.
2 MENDED (e0655ce2). silence.limit_days on the story road goes by the month's money (motion_share, split) and never by a count cell; money not
  read = one film a day = card after 72 h. The 79-hour life gives the card; one film in five days gives none on day four (green on base too).
  tests/test_job67_silence.py; tests/test_paper_24dec.py line 30 now plants money, not a count. Left: makeup._paid_for (makeup.py:111) and
  the cadence (shorts2.py:479, even_out) still fall back to the count when money is unread; silence.py:158's reason still says "after 24 hours".
3 MENDED (f2baad7f). storyrun: a stopped try counts into the next ceiling only what is taken over (taken_inr, past_inr), at most what it paid for
  pictures and clips; the rest stays in the month; a story never costs more than two ceilings. tests/test_job67_tries.py.
  Note: it adds to governor's _TRIAL["past"] under its lock without editing governor.py; a public governor.film_past(inr) would be cleaner.
4 MENDED (f9ff3ba4). Practice life g, 3 days: fal and Claude books matched the bill within 1%; Google read Rs 358.69 against Rs 303.01 billed.
  The whole gap: pictures of the Google picture model priced all output tokens at the picture rate (samplekinds.py:270 _usd). Now the first
  1,120 tokens at the picture rate, the rest at the text rate. tests/test_job67_books.py; tests/test_m0_kinds.py follows the price.
  Left: looks.py:185 MEASURED_USD pic_google 0.0503 was measured the old way, so the plan counts a picture about 27% dearer (others' file).
5 MENDED (35952401). New whatifs/handback.py and cell POST_BY_HAND_STATE (no money); the readers of POST_BY_HAND_ON ask handback.by_hand().
  Ten films put up by a person with Shorts-feed views open one trial upload by the program; after 3 days its first two Pacific days of feed
  views against the median of the last five: a third or more = program from then on, less = by hand, asked again in 30 days; no figures = wait;
  a late upload of our own counts as the trial; the way back once. Lines use the existing card kind plan_turn. tests/test_job67_handback.py.
  Not checked: a live trial film going public end to end.
6 MENDED (b1d2fb85). shorts2: from the second film in a row nobody put up, the next ones go up at their own hour without the 24 hours; a person
  putting one up brings the 24 hours back. tests/test_job67_nobody.py. 30 days nobody: test clock 31 made / 29 public before, 31 / 31 after;
  practice life e (3 films a week): 18 made, 16 public before, 17 after, longest gap 74 h. NOT MET there: 48 h, because that life plans
  one film every 48 h and its clock missed 27 h once. A life with one film a day planned was not run to the end.
7 MENDED (70222a8e). Cost_Log has a last column "usd"; lifetime_spend_usd, the Claude credit and Google's credit add dollars; an old row counts at
  117 when a day's rate was read since, else at USD_INR; the month's rupees stay the booked rupees. unwatched.py KEPT and _paid carry usd at the end;
  Job 65 must keep rupees at index 4 and add fields after usd; keep_spend would need one line to give old kept rows their dollars.
  tests/test_job67_dollars.py; tests/test_ow19_jobname.py pins the new last column.
8 MENDED (e161a5dd). The Sunday steps each run alone with one log line for a failure. Festival dates ask Claude only while its money allows, then
  Gemini's quick model once; a shut month door asks nobody; no answer = next Sunday. Board and Council are not due while Claude has no money.
  tests/test_job67_sunday.py. Left: the quick model's cost role "occasions_check:flash" is not counted by costguard.uncapped_month (outside).
9 MENDED (abddc3d3). release._one: an error that says nothing against the film (no connection, 401/408/429/5xx, dead sign-in, Meta codes 1, 2, 4,
  17, 341 and 190) waits after the quick tries and is tried every 6 h, the channel asked first; a plain no ends after three; a later film that got
  through ends it; a film of the present channel YouTube never had is sent however old. tests/test_job67_retries.py; one line each in
  tests/test_v12_repairc_2.py and tests/test_onepost.py (a 503 now waits). Meta's page was not read (no network): the job's codes were used.
  Left: publish._ig_finish and fb_reel turn Meta's answer into Unsure and lose the code (Job 65's Reel).
10 READ (990df7a2), no code change. The Rs 200 counts rows starting faces, thumb_eye, owner_chat or dashboard (governor.py:237); only the chat
  books under them today (wa.py:426/436, owner_brief.py:36); faces and thumb_eye are only read (dash.py:331, governor.py:274). The chat's own
  limit CHAT_MONTHLY_CAP_INR (core.py:1283, Rs 250) switches to the cheap model, it never stops; the deep chat and the brief coach stop only at
  the month's cap (models.py:974). At 0 the plan has exactly Rs 200 more; nothing divides by it or reads 0 as no limit.
  tests/test_job67_earmark.py, green on the base: nothing to mend.
Docs regenerated (86237ad9). plan_guard GREEN. Changed files LF; no new byte over 0x7F (manage.py keeps base bytes on lines not touched).
Neighbour tests: each helper ran its files (all green but the reds below). Red on a5cc4b02 too: test_alarms_24dec first-line test,
test_job3_short_formats format_b, test_onepr_g s1 name mark. Order or load only, green alone: a few in test_v12_owner, test_years_24dec,
test_checker_24dec, test_t3_held_long. The whole suite on the branch was stopped at 36% when the owner asked to end: 4 reds seen by then,
not named (the run was cut before its summary). NOT RUN: the rest of the whole suite on the joined branch.
