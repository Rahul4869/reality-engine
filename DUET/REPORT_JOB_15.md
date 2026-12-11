CREDIT: USD 64 of 500 used

# JOB 15 - every outside service fails in every way: report

Branch duet/outage, from week-10dec-join head 88b65b2. Everything ran offline with WI_FAKE=1: a planted stand-in network (tests/duet_outage_kit.py), the repo's own publish.FAKE_FAULTS, tests/paid_calls.py:watch and monkeypatched call functions. No product file was changed; no real service was called.

98 new tests: 78 pass, 20 fail on purpose. Each failing test is a fault the product code must fix. python tools/plan_guard.py was GREEN before every commit.

## FAULTS (most serious first)

F1. YouTube: a final answer without an `id` uploads the film three times.
- The last chunk gets a 200 with no `id`. go() raises KeyError, retry(go, 3) runs it again, _resume_point reads the same answer as None and the session is cleared. A NEW session starts each time: 3 sessions, 5 PUTs, 3 copies on the channel, and it still ends with KeyError 'id'.
- Test: tests/test_duet_outage_youtube.py::test_a_final_answer_of_the_wrong_shape_never_uploads_a_second_copy (FAILS).
- Must change: whatifs/publish.py:324 (return rr.json()["id"]), whatifs/publish.py:37 (_resume_point turns an unreadable 200/201 into None), whatifs/publish.py:293 (else: session.clear() opens a second session).

F2. fal: a picture or hero clip that fal took but whose answer was lost is bought again.
- media.fal_run raises FalUnsettled and writes the "unsettled" cost row (good); then the episode's own retry loop buys it again. Pictures: 4 purchases for 2 pictures. Hero clip: 2 purchases with KLING_RETRY_MAX=1.
- Tests: tests/test_duet_outage_fal.py::test_an_unsettled_picture_is_bought_a_second_time and ::test_an_unsettled_hero_clip_is_bought_again (both FAIL).
- Must change: whatifs/episode.py:366 (get_img: except Exception retries with a new seed after FalUnsettled), whatifs/episode.py:383 (get_clip, the same).

F3. A video whose upload was refused at the end is resumed, but its thumbnail art is bought again.
- Two full fake productions (215 s). Run 1: YouTube refuses every upload start; row FAILED, no yt_id, nothing published (good). Run 2: same episode, one upload, no still, clip, voice or text call paid again (good) - but the 2 premium pictures are bought again; the product's own reconcile warns "image_premium: 4 paid, 2 estimated".
- Test: tests/test_duet_outage_production.py::test_an_upload_refused_at_the_end_is_resumed_and_nothing_is_bought_twice (FAILS: {'image_premium': 2} bought again).
- Must change: whatifs/episode.py:1017 (have_art = fix and os.path.exists(...): key art reused only on a one-click fix), whatifs/episode.py:1320 (the same for thumb_b).

F4. A one-hour outage loses a slot of the month.
- Two failed tries in an outage use up the slot's tries; _produce_slot gives the slot up 24 h before its time and no later tick retries it. The control case (one failed try) keeps the slot.
- Test: tests/test_duet_outage_production.py::test_a_slot_whose_two_tries_failed_in_an_outage_is_given_up_with_a_day_left (FAILS).
- Must change: whatifs/manage.py:606 (tries < 2), whatifs/manage.py:613 (if tries >= 2: continue).

F5. fal: a missing or refused key, or an empty balance, is counted as the MODEL failing.
- The model is marked failing after 3 errors; the hero moves down the ladder (fal-ai/kling-video/o3/standard -> fal-ai/kling-video/v2.6/pro, o3 and v2.5-turbo also marked failing); with no replacement he gets a model_dead message asking him to pick a model, where "recharge fal" is the truth.
- Tests: tests/test_duet_outage_fal.py::test_a_key_or_balance_failure_never_marks_the_model_failing[key missing|key refused|balance used up] and ::test_a_hero_clip_balance_used_up_never_switches_the_hero_model (all FAIL).
- Must change: whatifs/steward.py:100-107 (report_failure counts every error) and its callers whatifs/media.py:187 and :245.

F6. Claude out of credit, or Google quota used up, is asked again by every call of the job.
- Nothing remembers the provider's own refusal. Claude: 10 calls of one job send 40 refused requests and sleep 220 s. Google critic route: the same, 40 and 220 s. Only our own balance estimate is consulted.
- Tests: tests/test_duet_outage_text.py::test_claude_out_of_credit_is_asked_again_by_every_call_of_the_job and ::test_google_quota_used_up_is_asked_again_by_every_call (both FAIL).
- Must change: whatifs/models.py:905 (the chain is filtered only by claude_allowed(), our estimate), whatifs/models.py:937-938 (generic except: same model asked again, then the next, every call).

F7. When a provider says the money ran out, he gets no message and no Recharge link.
- 0 owner messages for Claude's "credit balance is too low" and 0 for fal's exhausted balance. A Recharge link exists only in manage.money_check, driven by our own estimate (whatifs/manage.py:1827); the recharge table is whatifs/dash.py:740.
- Tests: tests/test_duet_outage_text.py::test_claude_out_of_credit_tells_him_once_with_a_recharge_link and tests/test_duet_outage_fal.py::test_a_balance_used_up_tells_him_once_with_a_recharge_link (both FAIL).
- Must change: the refusal paths whatifs/models.py:937 and whatifs/media.py:17 must reach notify once, with the dash.RECHARGE page.

F8. fal: a submit answer of the wrong shape (2xx JSON without status_url) is polled for 15 minutes.
- 151 requests, 750 s of waits: requests.get(None) raises a RequestException caught as "ask again".
- Test: tests/test_duet_outage_fal.py::test_a_submit_answer_of_the_wrong_shape_does_not_poll_for_fifteen_minutes (FAILS).
- Must change: whatifs/media.py:18 (no check that status_url / response_url exist) and :22-23.

F9. Cost_Log: a cost write whose answer is lost is written twice.
- The append succeeds, its answer times out, the rows are put back and appended again: the books show double spend.
- Test: tests/test_duet_outage_messages.py::test_a_cost_write_whose_answer_is_lost_is_written_twice (FAILS).
- Must change: whatifs/core.py:1876-1879 (_cost_buf[:0] = rows after any exception).

F10. Drive: a 200 answer without `id` stores the archive file three times (3 PUTs).
- Test: tests/test_duet_outage_messages.py::test_a_drive_answer_of_the_wrong_shape_stores_the_file_again (FAILS).
- Must change: whatifs/publish.py:667-668 (go() returns rr.json()["id"] inside retry(go, tries=3)).

F11. GitHub dispatch refused tick after tick: no Short starts and he is never told.
- 6 refused dispatches over 6 ticks, 0 messages, only a WARN log.
- Test: tests/test_duet_outage_messages.py::test_a_dispatch_refused_tick_after_tick_is_told_once (FAILS).
- Must change: whatifs/builds.py:18 (returns False with a log only), whatifs/manage.py:452 (the caller drops the False).

F12. The dashboard's store down for a day is never told.
- 48 refused snapshot writes, 0 messages.
- Test: tests/test_duet_outage_messages.py::test_a_dashboard_store_down_for_a_day_is_told_once (FAILS).
- Must change: whatifs/dash.py:465 (log only), callers whatifs/manage.py:389 and :526.

F13. The failed-tries mail does not say what failed.
- One mail goes (good), but each line reads only "Video N: stopped before it was finished (time)." even when the cause is known (Claude 401 invalid key). He cannot tell what to tap.
- Test: tests/test_duet_outage_production.py::test_the_failed_tries_note_says_what_failed (FAILS).
- Must change: whatifs/manage.py:1791-1795 (_failed_words) and the mail at :1781-1783. Design call under FOR THE DESK.

F14. An alarm WhatsApp refuses is pushed again on every tick, without end.
- 13 refused requests over 12 ticks; the 3-in-24-h cap counts only pushes that went.
- Test: tests/test_duet_outage_messages.py::test_an_alarm_whatsapp_refuses_is_pushed_again_on_every_tick_without_end (FAILS).
- Must change: whatifs/notify.py:369-370 (only rows with a wamid count). The design says "no cap" (R17 5a): FOR THE DESK.

## TABLE: service x failure -> what happened

Files under tests/, short names: text = test_duet_outage_text.py, fal = _fal.py, google = _google.py, yt = _youtube.py, msg = _messages.py, prod = _production.py. "ok" = the test passes.

| Service | Key missing | Key refused | Balance / quota used up | Model / endpoint gone | Time-out | Wrong shape | Upload cut half way |
|---|---|---|---|---|---|---|---|
| Writer's model (Claude, Gemini text) via models.ask | ok: one ask bounded, 8 requests, 44 s (text::test_one_ask_is_bounded_when_every_model_fails); preflight holds the production, mails once a day | ok: bounded, 8 requests | F6, F7: every call asks again (40 per 10 calls), no Recharge. One model out, next answers: ok | ok: one model refresh, bounded | ok: bounded, one cost row per request | ok: paid at most 3 times; "no text" bounded | n/a. Recovery ok (text::test_the_service_back_the_next_call_answers) |
| Google voice (tts_gemini.synth) | ok: 1 request | ok: 1 request | ok: 4 requests, bounded | ok: 1 request | ok: 4 requests, one row each | ok: 4 requests, unreadable audio on record | n/a. Recovery ok |
| Google pictures (start frame, image_ref) | not reached separately | ok: one still, 1 request, no paid image_ref row | ok: same | ok: same | ok: same | ok: same | n/a |
| Google look test (ask_watch) | not reached separately | ok: at most 3 requests, at most 330 s | ok: same | ok: same | ok: same | ok: same | n/a |
| Google hearing test | not reached (goes through models.ask; the text row applies) | not reached | not reached | not reached | not reached | not reached | not reached |
| fal pictures and clips | F5: model marked failing, model_dead message; submit buys nothing (ok) | F5 | F5, F7: hero switched down, no Recharge | ok: switches once, one model_switch message, one paid clip | ok: one unsettled row per job; F2: the episode buys it again | F8: wrong-shape submit polls 15 min. Wrong-shape result: paid once, raises (ok) | ok: download fetched again, never bought again |
| YouTube upload | ok: no upload request, at most 3 sign-in requests | ok: same (invalid_grant) | ok: 1 POST, quota held, at most 1 yt_quota message, retry sends no request | not reached separately (a 503 start is in prod) | ok: bounded (1 start, at most 8 PUTs), one pipeline_stop alarm, upload_unknown row; next run adopts the lost session with 0 POSTs | F1: 3 copies uploaded | ok: resumes in the same session, 1 POST. Refused at the end: held, unpublished, resumed once; F3 art bought again |
| YouTube schedule | not reached | ok: refused, 2 requests, raises | not reached | not reached | not reached | not reached | n/a |
| YouTube reading the numbers | not reached | ok: failed reads left out, no zero written | ok: same | ok: same | ok: same | yt_status raises ValueError on an HTML page (FOR THE DESK 8). Analytics (brain.ingest) not reached | n/a |
| Sheet (core.SheetStore._req) | not reached | ok: 1 request, raises | ok: at most 7 requests, at most 240 s | ok: 404, 1 request | ok: 1 request, raises | ok: 1 request, ValueError | cost rows survive a failed flush (ok); F9: a lost answer is written twice |
| Drive | not reached | ok: bounded, 3 POSTs | ok: storage full, bounded | not reached | ok: bounded; download fails: 1 request, raises | F10: stored 3 times | ok: bounded |
| E-mail | not reached | ok: 1 request, False; scope missing ok | ok: same | n/a | ok: the message still reaches the screens | ok: 500 HTML page, 1 request, False | n/a |
| WhatsApp | not reached | ok: 1 request per send; number blocked ok | not reached | n/a | ok: 1 request | ok: 1 request | n/a. F14: a refused alarm is pushed every tick |
| Dashboard store | not reached | ok: at most 2 writes a tick | ok: same | ok: same | ok: raises to the tick, which goes on | not reached | n/a. F12: a day down, never told |
| GitHub dispatch | not reached | ok: 1 request, False | ok: rate limit, same | ok: workflow gone, same | not reached | not reached | n/a. F11: refused every tick, never told |
| The month and the video | - | - | - | - | - | - | F4: a 1-hour outage loses the slot. F13: the mail does not say what failed. Resume after a refused upload works apart from F3 |

## FOR THE DESK

1. Provider-reported money ending (F6, F7): should a provider's own refusal (Anthropic "credit balance is too low", fal exhausted balance, Gemini 429 RESOURCE_EXHAUSTED on a paid tier) lock that provider for the month and send one Recharge message? Touches the governor (today only our estimate: governor.claude_allowed / fal_allowed) and the one recharge table (dash.RECHARGE, cell RECHARGE_URLS).
2. Steward rule (F5): telling "the account is refused" from "the model failed" changes how MODEL_FAILS_TO_SWITCH and DEAD_SIGNS are read. DEAD_SIGNS holds "not found", which a key or account message can also hold.
3. Slot rule (F4): tries < 2 is hard-coded. Should a try that failed on an outside outage count, and should the limit be a Settings cell? Either way a default changes.
4. Failure mail wording (F13): FACE2 T6 forbids raw errors in his text; the fix needs a plain-words class of the cause ("Claude's key was refused").
5. WhatsApp alarm retry (F14): R17 (5 a) says "no cap, no quiet hours"; job 15 says "not on every tick". Which stands.
6. Paid time-outs: a timed-out paid text call is retried and may be billed again; each request writes its own timeout_unread row (on record), up to 8 per ask. fal status polling waits 900 s (1500 s hero) per job. Bounded but costly; the numbers are defaults.
7. Key art on resume (F3): reusing thumb.jpg on a plain resume assumes the package did not change between runs. Does the key art belong to the checkpoint.
8. yt_status (whatifs/publish.py:570, :576) calls .json() unguarded and raises ValueError on an HTML error page; whether every caller catches it was not proven.

## TEST RUNS

Each file alone, one pytest process:
cd /home/claude/outage && . /home/claude/venv311/bin/activate && timeout 900 python -m pytest tests/<file> -q -p no:cacheprovider

| File | Exit | Last lines |
|---|---|---|
| test_duet_outage_text.py | 1 | 3 FAILED (claude out of credit asked again; claude out of credit tells him once; google quota asked again) - "3 failed, 12 passed in 2.42s" |
| test_duet_outage_fal.py | 1 | FAILED hero clip balance never switches the hero; wrong-shape submit polls; unsettled picture bought again; unsettled hero clip bought again (+3 key/balance cases, + recharge link) - "8 failed, 9 passed in 1.72s" |
| test_duet_outage_google.py | 0 | "19 passed in 1.71s" |
| test_duet_outage_youtube.py | 1 | "[WARN] job : youtube upload failed (try 1/3): 'id'" ... "(try 3/3): 'id'"; FAILED final answer of the wrong shape - "1 failed, 10 passed in 1.02s" |
| test_duet_outage_messages.py | 1 | FAILED cost write twice; drive wrong shape; whatsapp alarm every tick; dashboard down a day; dispatch refused - "5 failed, 28 passed in 2.88s" |
| test_duet_outage_production.py | 1 | FAILED upload refused resumed; slot given up with a day left; failed-tries mail - "3 failed in 231.20s (0:03:51)" |
| python tools/plan_guard.py | 0 | PLAN GUARD: GREEN |

Production test key lines:
- run 1 (YouTube refused): raised RuntimeError: YouTube start 503: offline fault; row FAILED yt_id=''; paid {voice_job 1, image 34, image_ref 4, clip_kling 4, clip 4, image_premium 2, vision 1}; upload tries 1
- run 2 (YouTube back): ok=True; row SCHEDULED; bought again {image_premium 2, vision 1}; text calls again 0; uploads 1. (vision running again is right and is not asserted.)

## WHAT WAS NOT RUN, AND WHY

- The hearing test as its own door (it goes through models.ask; only the text row covers it).
- Shorts end to end under an outage (shorts2.run): not run, budget; each production is 2 to 4 minutes on this loaded machine.
- A month-long walk across the Shorts cadence: only the long-video slot rule was proven (F4).
- fal recovery after a recharge (un-failing a model the Steward marked failing).
- Dispatch through to production (GitHub dispatch -> special.yml -> a Short): tested at its door only.
- YouTube Analytics (brain.ingest), Instagram and Facebook.
- The cells marked "not reached" (mostly key-missing variants, wrong shape for the dashboard and dispatch).
- The whole suite (rules: loaded machine, one pytest process).

## COMMITS (duet/outage)

- 1514af6 the outage kit and the text-model outage tests
- f2b8075 the fal outage tests (pictures and clips)
- b741e42 Google's voice, pictures and look test under every failure
- 711183d the YouTube outage tests (upload, quota, sign-in, schedule, numbers)
- bcff891 the Sheet, Drive, e-mail, WhatsApp, dashboard and dispatch outage tests
- 2b5c5c7 what happens to the video and the month (resume, slot rule, failure mail)
- this report

Files added: tests/duet_outage_kit.py, tests/test_duet_outage_text.py, _fal.py, _google.py, _youtube.py, _messages.py, _production.py.
