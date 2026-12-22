# CARDS BRIEF (help desk 3, 22 Dec 2026, his item 1053) - only what needs him reaches him
HIS WORDS: "so make sure the cards i get in dashboard or other places are the important ones only then and not spamming unnecessary ones which the pipeline should handle by itself. that would help better management."
BRANCH: `desk/cards-22dec`, cut from the newest `origin/desk/batch2b-22dec` (NOT main: batch 2 is about to be merged). Report `DUET/REPORT_CARDS.md`, at most 40 lines. Rules: 00_ONLINE_RULES.md.

## What is there (read at ca925fc6)
- `notify.py:31-59` KINDS: 141 kinds; 65 are class card, 9 hold, 9 alarm. His own log so far, 8 Nov to 22 Dec: 185 rows, and he answered FIVE of them himself (two specials approved, one credit arrived, push start, one budget). 40 rows were `build_ready`, 22 `advisor`, 15 `platform_change`, 15 `clip_family_new`, 11 `model_new`: nearly all closed by themselves as "noted" or "ignored for now".
- The dashboard has the right rule: `dash.asks_him` (dash.py:415, JOB 23). WhatsApp's list (`wa.py:227`), the 18:00 list and its mail (`digests.needs_tick:186`) and the morning head (`digests.head:120`, `:20`) use the WIDER `notify.needs` (notify.py:143). So a card his dashboard hides still reaches his phone.
- The 18:00 list goes out EVERY day while one decision is open, the same list again.
- Several cards say "nothing changes" or "please choose" when nobody answers (`model_plan` steward.py:304, `model_new` steward.py:374 and drift.py:673, `clip_family_new` steward.py:358, `watch_blind`, `api_drift` drift.py:1400). Silence there means nobody does the job.

## Build
1. ONE RULE, one function, used by every screen: `notify.needs` and `dash.asks_him` become the same answer (one calls the other). Test: for every kind, dashboard, WhatsApp list, 18:00 mail and morning head agree.
2. EVERY KIND CARRIES ITS REASON, as data beside KINDS. A row may ask him only for one of these:
   - `only_he`: a recharge or low balance; a key, token or sign-in that ends; YouTube, Google, tax or law steps on his own account; a strike, claim or a video gone.
   - `his_money`: it would pass a limit or a number that is his (the Rs 20,000, a quantity, a new paid thing).
   - `his_eye`: a film no proven judge can judge (the first long videos), a special he asked for.
   - `stopped`: nothing can be made or posted, the pipeline has already tried to mend it, and says what it tried.
   Every other kind is `own`: the pipeline decides, does it, and writes it down. New models, clip families, prices inside his limit, changed platform pages, advisor notes, watch and drift notes, title, cover, style and voice picks, machine time are `own`.
   A test fails for a kind with no reason, so a feature added later cannot spam him: its builder must name the reason.
3. `own` IS NEVER A SHRUG. For each kind you move to `own`, the report names the function that really does the job (file:line, on the live path) and its default. Where nobody does it, do NOT hide it: list it under NOBODY DOES THIS in the report, keep the card, and say what is missing. (Models, tools, prices and safe changes are being built on desk/models-22dec, desk/judgetops-22dec, desk/tools-22dec and desk/safechange-22dec: look there, name the function on that branch.) `build_ready` stays his only where the change touches a file the pipeline may not change by itself; do not change any merge right here.
4. WHERE `own` SHOWS: one line in the weekly message, "Done by itself this week", at most five lines, only what changed his films, money or safety; everything stays on the dashboard's history page. Never a push, never a mail of its own.
5. NO REPEATS: one matter = one row, updated in place, across weeks too (the same page, model, key). The 18:00 list is sent only when something NEW needs him or a deadline falls within 24 hours; an open matter that stops videos or money may be said again once every 3 days, nothing else is. A matter that settles itself leaves every screen (it does today: keep it).
6. HIS OPTIONAL TAPS (Good, Don't publish, the coming topics, the A/B test, a ready reply) sit on the video's or topic's own row. They are never counted as "needs you" and never reminded.
7. A GUARD: a count of rows that asked him in the last 7 days. Over 5 (cell `NEEDS_WEEK_AIM`, default 5) the `his_eye` and `his_money` ones are joined into one row, never dropped; `only_he`, `stopped` and alarms are never held back, delayed or joined.
8. HIS OLD ROWS: at the first run after his Resume the open rows of `own` kinds close as "handled by the pipeline", once, with no message. Nothing is deleted.

## Never
Never quieten: the channel's safety (kids_flag, policy, risk_lock, risk_gone, uploads_private), money that stops or runs out, the pipeline stopped, a key or sign-in that ends, his Rs 20,000 tap (budget_all), `google_credit`. A test holds that each of them still reaches WhatsApp and the dashboard, in quiet hours as today. No alarm loses its rule (item 180). His silence publishes only what the proven gate passed: that does not change here.

## Prove
- Replay his real pattern: the counts above by kind, as fake rows with the real texts from the code, through the old and the new rule: how many would have asked him, how many lines he would have read a week. Aim: at most 3 a week in a normal week.
- Each red first, then green. Then the named older files: test_job23_needs, test_job23_plain_words, test_desk_q1_quiet, test_duet20_pins, test_b3_variety, test_v94b.
- A plain table at the end of the report: every kind | reason | who does it if `own`.
