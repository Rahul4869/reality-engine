CREDIT: USD 129 of 500 used

# JOB 12 - the owner's face, read as the owner (report only, nothing mended)

On the FINAL HEAD 2 bed808b (branch duet/face-read), fake mode. Samples: DUET/face_samples/*.txt (34 files, 40 characters a line):
27 message kinds caught as WhatsApp text, e-mail inbox line and body, and screen row; five dashboard states (empty, normal,
held, low balance, failed service) rendered with the page's own render_check.mjs; the morning, needs and digest lists.
Coverage: about 90 messages of 27 kinds were caught from the tests before the machine's load stopped the catching; every
other kind of the 191 send and mail call sites was read from its source text, not rendered. Finding 1 was checked again by
hand: core.py:1814 `_plain` turns every newline into a space, and wa.py's three senders pass every text through it.

## FINDINGS, worst first (where; what he sees now; what is wrong; how sure; the plain words in its place)

1. BLOCKER - WhatsApp sends every message as one run-on line. wa.py:77-98 (send_text, send_buttons, send_list) pass the
   text through core._plain (core.py:1814: newlines become spaces). On the wire: "*Marked made for kids* YouTube marked video
   abcDEF12345 as made for kids: it stays private and is not published. Check the audience setting in Studio; appeal if
   wrong." The morning list: "Morning message, Sat 12 Dec Scoreboard: no reading yet (...) Needs you: 3 (the first closes Sun
   03:56: auto-merge after 24 h green) Answers to your inputs: 1". JOB 4's phone shape (a headline, then three lines) is built
   by notify.phone() and joined back into one paragraph by the sender. Certain.
   In its place, on separate lines: "Marked made for kids" / "Rain That Falls Up is kept private." / "YouTube says it is made
   for kids." / [Open in YouTube Studio].

2. BLOCKER - every e-mail answer button is a GitHub "new issue" form, not one tap. notify.py:141-146 (link), publish.py:925-983,
   episode.py:1356-1360 and :1371-1373, preview.py:146-161. The form's title is "ACT A20261211120000000000001 REWRITE
   EP20261211A"; its body says "Press Submit new issue. The robot records your answer."; the held-video mail says "Click here,
   then press the green Submit new issue button"; without GH_REPO: "Open GitHub, Actions, 'Fix held video', and run it with
   this episode id." The closing comment: "Recorded. The Script_Previews tab shows the decision." A GitHub sign-in on a phone,
   three taps, an id and a code verb, a Sheet tab as the place to look; without GH_REPO no button at all. Certain.
   In its place: the button opens the card on his dashboard ("Open to answer"), or one tap that answers "Done: Rain That Falls
   Up will be rewritten. Nothing else to do."

3. BLOCKER - a held video looks like a small question on the dashboard, and Next video shows it as on its way.
   mission_control/mission_control.html:745-760 and :815; dash.py:96-111 and :755-757. The KIND table, the red style and the
   first place key on kind "held"; with TWO_SCREENS_ON the kinds are contract_hold, floor_hold, look_hold and hd_blocked, so
   none of them is red or first. Rendered (state held): the Needs-you list leads with "Change #41 (tweak) is built..."; the held
   film is the 4th entry, tagged "Your answer": "Rain That Falls Up is held at the script check: nothing goes public. ...
   [Rewrite] [Approve anyway] [Discuss] No deadline: it waits for your tap." Home says "Next video Sat, 12 Dec, 11:53 pm (in
   19 h 59 min)" and Next up says "Rain That Falls Up - Now: Uploaded". Certain.
   In its place: first, red, tagged "Video held": "Rain That Falls Up will NOT go out on Sat 12 Dec." Next up: "Rain That Falls
   Up - held, waits for you".

4. HIGH - mailed messages read with words glued together on WhatsApp and the dashboard, and the recharge link breaks.
   core.py:1814 (_plain drops tags with no space) and notify.py:290-299 (_screen_text). Rendered top-up reminder: "recharge by
   21 Decfal (pictures and clips)... credit left.Recharge fal: https://fal.ai/dashboard/billingAfter you recharge..." The link
   becomes ".../billingAfter". Every notify.mail row has the same glue (money, holds, sign-in, machine time, policy). The glue
   is certain; the broken page very likely.
   In its place: "fal runs out in about 9 days. Recharge by 21 Dec: https://fal.ai/dashboard/billing - then tap I have
   recharged and type what fal shows."

5. HIGH - the portrait entry says "No deadline" but the portraits lock by themselves. dash.py:128-133 (default_at "", label
   "Locks by itself after 72 h"), sheets.py:8-9 and :172 (auto_lock after SHEETS_DEFAULT_LOCK_H, shipped 72). He reads "Lock
   Rosa's portraits ... [Lock these] [Redo] No deadline: it waits for your tap." The opposite of what his silence does. Certain.
   In its place: "If you do nothing: they lock by themselves on Mon 14 Dec, 6 pm."

6. HIGH - his own input is answered with an id, jargon and Sheet tab names. org/desk.py:20, :150, :182, :436-437. Rendered:
   "Your input 1: TAKEN - kept word for word as your standing preference for Creative - Ideation & Writers' Room; it is served
   first in every brief of that department from the next script (Palace item PI-DBEA5F3A28, 2026-12-11). Take it back: <GitHub
   form link> Ideas go in the tab Owner_Input; your verdict on a video goes in Owner_Verdicts." Tags: TAKEN, READING, NOT DONE,
   PARKED ("the memory refused it: ..."). Certain.
   In its place: "Got it: 'More wonder, less lecture in the first minute' - every new script follows it from the next one.
   [Take it back]"

7. HIGH - the dashboard's answer to a tap shows cell names, and Redo is a dead end. dash.py:564 (f"{key} = {val}"), :545-546,
   :540, :520; preview.py:134; the page shows "Done: " plus the note (html:1230-1232). "Done: SHORTS_PER_WEEK = 3", "Done:
   UPLOAD_LOCK = off", "Done: standard", "Done: 1 portrait(s) locked"; Redo on the portraits: "Not done: Redo one expression
   with the email link 'REDO SHEET <NAME> <expression>' (lifetime image cap applies)". Certain from the code; not rendered.
   In its place: "Done: 3 Shorts a week from now on." / "Done: uploads are open again." / "Done: spending mode is Standard." /
   "Done: Rosa's portraits are locked." Redo either works or is not shown.

8. HIGH - key end-date messages ask him to edit the Sheet and show secret names (samples msg_key_undated.txt, msg_expiry.txt).
   Six at once, one per key: "GitHub merge key (GH_MERGE_TOKEN): this key has no end date on record: type the date it shows
   where it was made (its Expiry_Calendar row, 'expires', as YYYY-MM-DD)" - no button; "If you do nothing: it is asked once,
   never again." And: "Relay key (GH_DISPATCH_TOKEN, Cloudflare) expires on 22 Dec 2026 (11 days). How to renew: Regenerate it".
   Certain (rendered).
   In its place: one entry, "2 keys need their end dates. Tap to enter them", a date box per key; "The Cloudflare relay key
   ends 22 Dec. Open its page: <link>. Then tap Done."

9. HIGH - raw ids, codes and UTC stamps inside his messages (from the source; some in the samples). YouTube ids: hdgate.py:106
   and publish.py:360 ("YouTube marked video abcDEF12345 as made for kids"), hdgate.py:51, publish.py:123. Episode ids:
   packaging.py:118 and :176, episode.py:1374 ("Episode EP... was NOT uploaded", check codes in bold), manage.py:594 ("EP...:
   click to fix"), manage.py:195 and :647, publish.py:167, community.py:250, look.py:403. An ISO time: appetite.py:249 "Part 2
   is public since 2026-12-11T22:30:00Z". A cell name: floor.py:494 "VIEW_FLOOR_WATCH_S is ...". Memo and department codes
   (rendered org_stuck): "Stuck past its deadline: joke density failed at the script gate (problem memo from D8 to D4). Done
   when: the check passes for EP1 or the owner waives it" - it also calls him "the owner". Model ids: "Google no longer serves
   gemini-2.5-pro"; rendered: "The price of fake-sonnet (sonnet) is not known ... ($10 in / $50 out per million) [Discuss]".
   Certain from the source.
   In its place: the video's title and a Studio button, a date in his own clock time; no ids, codes or model names.

10. HIGH - WhatsApp headlines are code words for about 40 kinds. notify.py:69-89 (NAMES lacks them; name() falls back to the
    kind) and :435-443; wa.py:267-279. He reads "*Topup*", "*Budget pct*", "*Wa cap*", "*Hd late*", "*Api audit wait*",
    "*Ledger miss*", "*Decided post*", "*Pick ack*", "*Slop*", "*Org build held*", "*Preview none*", "*Dept line*", "*Credit
    window*", "*Appetite*", "*Desk*", "*Strategy*", "*Scheduled*", "*Live*", "*Below bar*", "*Region*", "*Drift*", "*Idea*",
    "*Mode ack*", "*Machine time*", "*Cost overrun*", "*Headroom*", "*Occasion dates*" and others. Certain.
    In its place: topup "Time to recharge"; budget_pct "This month's money"; wa_cap "WhatsApp limit reached"; hd_late "The HD
    copy is late"; ledger_miss "Upload not written down"; decided_post "Decided for you"; pick_ack "Your pick is in"; slop "A
    script sounded machine-made"; live "Now public".

11. HIGH - WhatsApp chat replies show status codes and error class names. wa.py:437-439, :446-447, :455, :459-460, :316-321.
    "Engine RUNNING (standard). Spend Rs 0 of Rs 5350..."; "I could not answer just now (TimeoutError)."; "Something failed on
    my side (KeyError). Nothing was changed."; "Build it (feature, on your Claude plan, Rs 0 API)?"; the chat model is told to
    "say which Settings cell the owner would change". Words certain from the code; the model's own replies not rendered.
    In its place: "Running, Standard mode. Rs 0 of Rs 5,350 spent. 4 things wait for you." / "I could not answer just now. Ask
    again in a minute." / "Build this change? (free)"

12. HIGH - the same thing arrives many times. A held video shows in up to five places: its own push and e-mail; "Needs you: N"
    in the morning message (digests.py:80-115); the 18:00 Needs-you push plus its own mail (digests.py:147-160); the Tue/Sat/Sun
    21:00 digest mail, which lists it under "Waiting for you (optional)" (notify.py:648-690, still run by notify.tick); for a
    final-check hold, a daily "Reminder: a video is waiting for your fix click" mail (manage.py:594). An unseen alarm is pushed
    again every 24 h as "x2 since Sat 03:52: ..." (24-hour clock, no date). Every e-mail prints its first sentence twice, as the
    heading and as the body's first line (publish.py:925-983 with notify._email_body). Certain.
    In its place: one morning message and one evening list; no digest while those two run; a hold told once, then only in the lists.

13. HIGH - the two screens disagree on how many things need him. Rendered: the dashboard "Needs you 5 waiting"; WhatsApp "Needs
    you: 3 decisions". dash.py:95 builds the cover-pick and portrait entries itself; notify.needs() counts only Owner_Actions
    rows. The digest calls holds "(optional)". Certain.
    In its place: one count from one list: "5 things wait for you."

14. MEDIUM - messages that can wait on him for ever. No clock on every HOLD kind (contract_hold, floor_hold, look_hold,
    special_review, hd_blocked, api_audit, ypp_tier), org_stuck and duty (WAITS; notify.py:58, :249-269). His ideas are "never
    parked" (wa.py:451-453); the appetite "Bring it back" row has expires_h=None (appetite.py:284). Every alarm stays until he
    taps "Seen", except org_watchdog and two pipeline_stop keys (notify.py:577-578). hd_blocked asks him to fix it in YouTube
    Studio and then tap Done; fixing it in Studio alone closes nothing. Certain.
    In its place: each says what his silence does: "If you do nothing it stays private; you can find it under Held videos."

15. MEDIUM - the e-mail's state word is guessed from the subject (publish.py:891-905, a pattern). "Production paused: a health
    check failed" gets "Act now", though it restarts by itself; "Video uploaded and held", which waits for his review, would
    get "No action needed", and as info it is not mailed at all with EMAIL_LEVEL minimal. The mail also says "(whole text:
    your dashboard)". Certain.
    In its place: the sender says ask or info; no guess.

16. MEDIUM - the morning mail and the digest carry status codes and tab names. Rendered: "In progress: Rain That Falls Up
    (HOLD_QC)", "[SCHEDULED]", "[Technique_Evidence]", "PROXY: 0", "craft cards with all four fields: 0 of 0", "(Trend_Brief)",
    "Source: Cost_Log", "*Decisions*" with the asterisks, "Visual idea: <b>Speed ramps</b>" with the tag visible, "Mode: standard".
    In its place: "Rain That Falls Up - held, waits for you", no source lines.

17. MEDIUM - the Money tab. Source lines "Cost_Log (item whatsapp)", "Cost_Log, Cache_Stats, Decisions", "the cost model's
    credit lines (Settings: the wide lanes' cells)", "The wide lanes are paid from your API credit...". An empty balance
    (rendered, dash.py:886-921 and the page): "fal EMPTY ... Rs -1,584, USD -16.00 left, Enough until about 12 Dec."
    In its place: "fal has run out - recharge to keep videos coming."

18. MEDIUM - the merge entry. "Change #41 (tweak) is built and its checks are running"; "If you don't tap: auto-merge after
    24 h green in 23 h 59 min" - the countdown is not what it says (it merges 24 h after the checks pass); "tweak" and "green"
    are jargon. At 390 px the line under it is one line ending in "..." and the time is cut off (html:190, .nmain small nowrap).
    In its place: "A small fix is ready. It goes in by itself a day after its checks pass. [Merge now] [Reject]"

19. LOW - the empty dashboard says "Needs you" twice and Health "Not read" twice on a fresh install; every entry carries a "Say
    something about this" box with [Send]; "Visual idea: Speed ramps [Discuss] [Switch on] [Park]" does not say what it is or
    what it costs; the Short-ready entry shows "Script: GUIDE: You wake up at noon." with the raw speaker tag.

## MESSAGE KINDS RENDERED (DUET/face_samples)

| What | Kinds or states |
|---|---|
| Alarm | pipeline_stop (8 texts), policy, input_unread, mail:pipeline_stop |
| Hold | contract_hold |
| Ask | build_ready, creative_review, expiry, token_undated (6), org_stuck (3), model_dead (2), special_ready (3), short_title, text_model_switch, visual_idea, voice_trial (2), watch_blind (2) |
| Inform | ab_ready, budget_pct, card_rule (3), comment_reply, idea (3), scheduled, mail:scheduled, mail:topup (2), special_held (8) |
| Wire and lists | the kids_flag push and its buttons, the morning list, the 18:00 needs list, the digest mail, the morning mail |
| Dashboard | four tabs, each in 5 states: empty, normal, held, low balance, failed |
| Read from the source only | the other kinds of the 191 call sites |

## FOR THE DESK (most important first)

1. The WhatsApp flattening (finding 1): every phone-shape decision of JOB 4 is invisible until it is changed; it is one place,
   _plain in wa.py's senders.
2. How an e-mail answer is given: the GitHub issue form cannot be his one tap. A signed dashboard link per entry would let the
   e-mail, WhatsApp and the page share one road.
3. The dashboard's urgent style and order could read the HOLD class from notify.klass instead of kind "held"; Next up needs a
   "held" state.
4. ONE evening summary: the Tue/Sat/Sun digest still runs beside the morning message and the 18:00 list.
5. A test that no owner-visible text holds a CELL_NAME, a Tab_Name, an EP/SH/A id, a YouTube id or an ISO stamp; today's tests
   check the phone shape, not these words.
6. NAMES filled for every kind, inform kinds included, and a kind without a plain name refused.

## HOW IT WAS DONE

Scratch scripts outside the repository (/home/claude/face_work) called the code's own builders in fake mode (WI_FAKE=1); the
dashboard states with mission_control's render_check.mjs. No real service was called. python tools/plan_guard.py: GREEN.
