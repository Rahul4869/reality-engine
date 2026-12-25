REPORT JOB 65 (25 Dec 2026) - the pipeline learns from its own films and reads every answer a seller gives
Branch duet/job65-learns from 813926b2 (head of desk/setjoin-25dec). Model Opus. No pull request, nothing merged. Offline only (WI_FAKE=1), no key, no money.
Each part: its test written first and seen red, then the code (part 4: green on the base, so no code). One commit a part, each pushed.

1. FOUR SELLER ANSWERS - mended (61735515). Test tests/test_job65_answers.py (5 tests, red before, green after).
 (a) fal's own safety flag (has_nsfw_concepts, fal's page for the picture maker: fal.ai/docs/model-api-reference/image-generation-api/flux-schnell.md):
     sellers.buy reads every answer through a small wrapper (_Heard); a flagged picture is booked (it was paid), never written, never looked at, and raises
     sellers.Refused (a RuntimeError, not Unsettled), the road a refusal takes. media.still: the same flag is a refusal, booked; the steward's next maker draws it.
 (b) Google's voice (voice_google in sellers): an Interactions answer whose status is not "completed" (Google's page ai.google.dev/api/interactions-api-v1:
     "incomplete" = cut, e.g. max tokens; the page names no finish reason), or a generateContent answer whose finishReason is not STOP = no answer: Unsettled at its bound.
 (c) Instagram Reel still IN_PROGRESS after ten minutes: its container is put on record (before(), the record release already keeps) and Unsure is raised; the
     next tick asks that container again (publish.reel_out -> _reel_waiting): FINISHED = the SAME container is published; ERROR, EXPIRED or a day gone
     (Instagram's container page: developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-container.md) = reel_there is asked
     before a second one may be made.
 (d) A fal job that says COMPLETED with error or error_type inside (fal's queue page fal.ai/docs/api-reference/inference-api/queue/status.md: a failed request
     is COMPLETED too): media.fal_run raises as for a failed job, fal_settle gives nothing; in sellers it is handed on as FAILED, so its result is never fetched.
2. REAL FIGURES BEFORE A GUESS - mended (f745fe38). tests/test_job65_real.py (2, red before). leavelook.real reads tab Lifetime: of 100 views how many played on
   past the first moment, between which read seconds most viewers left, the share watched. A film with them is shown by them, its guess not; none = the guess,
   named as a guess. Too few views for a share (lifetime.share_ok) = no figure. Nothing is made up: only what was read is said.
3. ITS OWN FILMS TEACH - mended (e5704024). tests/test_job65_taught.py (4, red before). storyshort.taught: length, clips, how long the first picture holds,
   share of stillness, who speaks first, the hour (India time, four bands), best third against weakest third by views and by who stayed, from 8 films on;
   a difference rests on 3 films a side or is not said; films under 900 views count. In came_back: the writer (ask_words) and the director (storydirect._asked)
   read the same line. storydirect.py needed no change. Nothing holds by it.
4. AFTER A RESTORED SHEET - not there (17b90368). tests/test_job65_restored.py: a job a day, a copy of three days ago put back; the next job's sum is right
   before its first paid call, each lost row comes back once under its own film. Green on the base: the code was left as it was.
5. A HIT LEADS ON - mended (bb8bcc1c). tests/test_job65_hitstudio.py. The hit's card has its own kind (hit_lead, named in notify and plain); three numbered steps;
   seven days or Done; its key stays linkpack|hit|<id>, so a film that had one never gets another. One assert of tests/test_b_years_24dec.py names the new kind.
6. ONE CARD A WEEK - mended (e67dca8b). Same test file. unwatched.studio_week (kind studio_week): the weekday of the first, one line, Done closes it, the next one
   closes an unanswered one, never two at once, none in a pause, none before a public film; asked from credit_end (each tick, in a pause too).
7. A TENTH KEPT - mended (3246bbb4). tests/test_job65_kept.py (3, red on the base). governor.lost_keep_inr = the larger of MONTH_RESERVE_INR and a tenth of
   what the month may still spend on films (0 in the month's last five days); governor.film_holds refuses a film that would take it; unwatched.month_films keeps it.
   No default of any money cell was changed. tests/test_b_years_24dec.py: the film counts of one test follow (18 -> 16, 15 -> 13).

NEIGHBOUR TESTS: all 590 test files that import a changed file, one by one: green but one. tests/test_audit_15dec_partc.py is red on the base too
(a title check's words): named, left. 14 slow render files passed their 15-minute limit and were run again alone: all green. My 17 tests green.
Plan Guard green (a test file was renamed for it: a2dc9936).

NOT CHECKED, OR LEFT (outside this job's files):
- samplekinds.call itself still drops the flags; sellers reads them beside it. tts_gemini.synth (the long videos' Google voice) does not read status either.
- outbook.brought fetches a dead job's clip on COMPLETED without looking for an error inside.
- org/duties.studio_look (the older weekly Studio card, not in my files) still exists. The new card uses its key, so it stays silent while ours stands,
  but in a long pause duties may send its own (it runs in a pause); the two weekly cards should become one in duties.py.
- Part 7: governor's other reserves (split, the clip count) still prorate the cell by the days left; storyrun/shorts2 log "another job holds the money"
  when film_holds refuses for the kept tenth (their words are not in my files). Part 1c, 6 and 7 run on real clocks of Meta, YouTube and the month: tested with stand-ins only.
- Nothing was run against a seller; no paid call, no workflow started.
