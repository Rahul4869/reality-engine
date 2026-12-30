# Silent Month Walk (35 Days, Zero Owner Taps)

This walks every place in `whatifs/` that waits for a human hand when the owner taps nothing for 35 days.

| Place | What waits | How long | What happens then | Cost in viewers |
| --- | --- | --- | --- | --- |
| `post_film` (Shorts) | Put Short on YouTube by hand (`POST_BY_HAND_H`) | 24 h (default; 0 = forever) | Oldest Short uploaded by pipeline; after 2 skipped in a row (`NOBODY_ROW`), later ones go out at their own hour | 1-day delay on first 2 Shorts; near 0 after |
| `post_film` (long comic) | Put long comic film on YouTube (`LONG_BY_HAND`, default empty) | 96 h (reminded at 24 h, 72 h; max 2 waiting) | Taken back and uploaded by pipeline when `COMIC_ON` is TRUE; stays waiting if `COMIC_ON` is FALSE | 4-day delay per waiting film |
| `prepublic` / `end_screen` | Add end screen in Studio (`Done`) | Until slot (`prepublic`) or 7 days (`end_screen`); weekly list until 21 days | Film goes public or stays up without an end screen | Lost click-through to next film (no YouTube API) |
| `linkpack` / `hit_lead` | Set Related video on Shorts (`Done`) | 6 days (weekly list; items drop at 21 days) or 7 days (`hit_lead`) | Card closes; description link and comment remain | Lost Short-to-long funnel (no YouTube API) |
| `pin_comment` | Pin first comment (`Done`) | 48 h | Comment stays posted but unpinned | Slightly lower comment engagement |
| Playlists | None (automatic via YouTube API) | 0 h | Shorts and long films added automatically | None |
| Community post | Copy text question to Community tab | 6 days (inside weekly `linkpack` / brief) | Card closes; no picture post is generated or waited on | Minor loss in returning-viewer touchpoints |
| `studio_week` / `studio_look` | Check Studio bell and Restrictions (`All clear`) | Replaced weekly (`studio_week`); `duty` copy stays open, re-asked every 15 days | Pipeline keeps running; claim watch now runs daily | None unless a non-claim Studio notice sits unseen |
| `duty` (other rows) | Dated manual chores (`Done`) | Stays open (`HIS_ONLY`, `WAITS`); urgent once overdue, re-asked every 15 days | Code-doable rows run by code (Flash price, run length); manual rows wait | None until a key or balance expires |
| `sheets_review` | Approve character pictures | 72 h (`SHEETS_DEFAULT_LOCK_H`) | Auto-locked so production continues | None (drafts used) |
| `title_pick` / `short_title` / `cover_swap` | Optional title or cover pick | Window expiry | Default pick or first cover stays | Minor CTR risk vs manual pick |
| `risk_gone` | Confirm if a removed video was deleted by owner | 12 h silence locks; 7 d wait (14 d if another vanishes) | Opens for 1 test film, waits 48 h, then clears (owner locks stay locked) | 7 d (+48 h probe) pause; no forever lock |
| `risk_lock` (strike) | YouTube Community Guidelines strike | 7 days (expires on day 8) | YouTube uploads stop (`lastday.strike_until`); IG/FB continue; YouTube resumes on day 8 | 7 days without YouTube uploads only |
| `copyright_claim` | Dispute claim on a public film's music | 5 days (caught daily by `ypp.claim_watch`) | Card closes after 5 days; held income goes to claimant; film stays public | Ad income lost on that film only |
| `judge_small` | Full check after a judge model misses a planted fault | 7 days | Full check runs automatically | Up to 7 days of held Shorts |
| `build_ready` / `repair_waiting` | Merge a code change | 24 h (green tweaks auto-merge); non-tweaks wait | Pipeline runs on existing code | None |
| `old_private` | Video older than `CARD_OLD_DAYS` (14 d) | 14 days | Stays private unless tapped | That single film gets 0 views |
| `budget_all` / `google_credit` / `phone_lost` | Spending cap, credit claim, phone-lost stop | Re-asked every 15 days (`HIS_ONLY`) | Lower caps / credit unclaimed / WhatsApp stays on | Fewer films if cap stays low |
| `expiry` / `backup_bad` / `sheet_full` / `wa_currency` | Key dates, backups, Sheet size, WA currency | Reminder / auto-close (`wa_currency` clears itself) | Pipeline runs until a key actually expires | None until a dead key stops jobs |

## Mends Made (27 Dec 2026)

1. `whatifs/digests.py`: `needs_tick()` no longer duplicates `notify.digest()` when WhatsApp is dead, keeps whole words up to 300 chars, and includes answer links.
2. `whatifs/ypp.py` and `whatifs/manage.py`: `claim_watch()` runs daily, states the 5-day dispute last day, expires at 5 days, and dedupes against `film_changed|{yt}|claim`.
3. `whatifs/lastday.py`, `whatifs/release.py`, and `whatifs/publish.py`: `strike_until()` stops YouTube uploads for 7 days after `risk.strike()`, IG/FB go on, YouTube resumes on day 8.
4. `whatifs/org/risk.py`, `whatifs/dash.py`, and `whatifs/release.py`: `gone` (7/14 d) and first `rejected` (14 d) locks reopen for 1 test film, wait 48 h, then clear (plain mail + dashboard each step); a second rejection within 90 days stays closed with a weekly note; owner locks stay locked.
5. `whatifs/caretaker.py`, `whatifs/core.py`, `whatifs/governor.py`, and `whatifs/cli.py`: daily `auto_restore()` checks tabs in 2 requests, catches tabs recreated by `ensure_tabs`/`fit_tabs` while keeping rows written since, stores the `Cost_Log` spend gap (`own + gap`), and `guard_settings()` stops work to restore a lost `Settings` tab (2 checks, 60 s apart).

## Remaining Intentional Waits

- Manual `UPLOAD_LOCK=on` or a second rejected film within 90 days: never opened by code.
- `POST_BY_HAND_H=0` or a film older than `LADDER_WINDOW_DAYS`: waits for a person (default `POST_BY_HAND_H=24` avoids this).
- `LONG_BY_HAND` with `COMIC_ON=FALSE`: waits for a person because automatic comic runs are turned off.
- `api_audit`: waits for Google's approval only if `UPLOAD_LOCK=on`.
- `budget_all`, `google_credit`, `duty`, `phone_lost`, `ypp_tier`: never decided by silence (`HIS_ONLY`); re-sent every 15 days.
