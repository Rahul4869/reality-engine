REPORT JOB 68 - looks at half price ("flex") (branch duet/job68-flex from a5cc4b02; no pull request)
The task's USD 160 stop cannot be read from here; no paid call was made. WI_FAKE=1, stand-ins only. Ended early at the owner's word: part 6 not done.
1 CARRIED (69bf4087). DUET/JOB_68_FLEX.patch applied as it is: cell FLEX_LOOKS_ON, the half-price road in models._gemini, storyrun.judged side by
  side, tests/test_flex_25dec.py (20 green). tests/test_v12_floor.py: 117 green, test_three_unpaid_failures_are_no_look red, as the job says.
2 MENDED (7598629a). _gemini sends no second request after a half-price try: a refusal or a wait that ran out is one of the look's own tries;
  every later try of the same look is normal; two refusals in a row = normal for 30 minutes. Counted for ask_vision, ask_video, ask_watch and
  the film judge's call: never more requests than the base. tests/test_flex_tries_26dec.py; test_three_unpaid_failures_are_no_look green unchanged;
  two patch tests that pinned the inner fallback changed with a line each.
3 MENDED (42534555). A look left waiting writes one row at its most at half price (marked unread); a late answer turns that row (by cid, in the
  buffer or in the Sheet) into its true price; a refusal writes none; holding_usd covers both requests while both are out.
  tests/test_flex_books_26dec.py. Left: a late answer that comes during a flush of that row keeps it at its most, with a log line.
4 MENDED (7e21113b). The 60-second looks of the older road always ask normally (models.normal_looks; 60 s unchanged). Half price only where the
  job's time left holds the wait and all still to do; one film's waits at most 15 minutes; never later than two hours before its hour (Episodes
  slot, the ready card's expiry, else storyrun.slot; none = far). The live film judge always asks normally. tests/test_flex_clock_26dec.py.
5 BACK ONE AFTER THE OTHER (699c9fed). Side by side changed what is sent and written: when the first look raised, two more were already paid; cost
  rows lost the thread's task; the thread's last call and vision_down were stale; the order moved. judged is again byte for byte a5cc4b02's;
  the half price is still won inside _gemini. tests/test_job68_side.py; the patch's side-by-side test is replaced by one line saying why.
6 NOT DONE: the bill of one story film, cell FALSE and TRUE, and the proof that no plan figure moves. Stopped at the owner's word.
Judges: filmjudge.version() 6c6385c10ac3 and stillsproof.version() 08c469298573, the same before and after (test).
plan_guard GREEN; changed files LF and no new byte over 0x7F. Neighbour tests run by the helpers: 33 Gemini-road files, 12 money files, 18 picture
and look files, 12 storyrun files - green except test_alarms_24dec's first-line test (red on a5cc4b02 too). NOT RUN: the rest of the ~212 files
that import models and the ~64 that import storyrun.
Only a real call to Google can show: how a half-price refusal really comes (503, 429, 400 and its words); where the served tier is reported;
whether a request we stopped waiting for is billed, and at which tier; whether a connection held 20 minutes brings the late answer; the real waits.
