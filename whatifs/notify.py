"""The one owner-messaging layer with no-spam tiers; every owner message goes through notify.send(). See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, itertools, json, re
from zoneinfo import ZoneInfo
from whatifs.core import S, log, store, iso, now_utc, parse_iso, env, set_setting, scrub, _plain, FAKE, count_in

IST = ZoneInfo("Asia/Kolkata")
TIERS = ("now", "week", "fyi")
HANDLERS = {}          # kind -> callable(row, answer) run when the owner answers; registered by features
DEFAULTS = {}          # kind -> callable(row) run when the row expires unanswered; registered by features


def _ensure_handlers():
    """Every feature's answer/default handlers are known before an answer or a default runs (any entry point: email, dashboard, WhatsApp, tick)."""
    for mod, fn in     (("whatifs.builds", "ensure_registered"), ("whatifs.org.appetite", "register"), ("whatifs.visual_lab", "register"), ("whatifs.wa", "register"), ("whatifs.caretaker", "register"), ("whatifs.bakeoff", "register"), ("whatifs.steward", "register"), ("whatifs.googleprices", "register"), ("whatifs.drift", "register"), ("whatifs.contract", "register"), ("whatifs.specials", "register"), ("whatifs.sheets", "register"), ("whatifs.breakout", "register"), ("whatifs.ladder", "register"), ("whatifs.replan", "register"), ("whatifs.org.memos", "register"), ("whatifs.org.execute", "register"), ("whatifs.org.floor", "register"), ("whatifs.org.look", "register"), ("whatifs.org.verdicts", "register"), ("whatifs.maker", "register"), ("whatifs.factafter", "register"), ("whatifs.org.strategy", "register"), ("whatifs.org.risk", "register"), ("whatifs.org.desk", "register"), ("whatifs.org.duties", "register"), ("whatifs.machine_time", "register"), ("whatifs.org.finance", "register"), ("whatifs.packaging", "register"), ("whatifs.voice_trial", "register"), ("whatifs.community", "register"), ("whatifs.push", "register"), ("whatifs.smallproof", "register"), ("whatifs.storycold", "register"), ("whatifs.turns", "register"), ("whatifs.allin", "register"), ("whatifs.unwatched", "register"), ("whatifs.longcold", "register")):
        try: getattr(__import__(mod, fromlist=[fn]), fn)()
        except Exception as e: log(f"handlers from {mod} not loaded: {scrub(e)[:80]}", "WARN")

def register(kind, on_answer=None, on_default=None):
    if on_answer: HANDLERS[kind] = on_answer
    if on_default: DEFAULTS[kind] = on_default


INFORM_KINDS = ("strategy", "desk")      # v12 V4: rows that tell him what was done ("Nothing to do"): never counted or listed as waiting for him, never expire
STANDING_KINDS = INFORM_KINDS + ("idea", "decided_post", "appetite")      # v12 B-OWNER: rows that tell him what was done, with an undo or a next step: never counted as waiting, never given an expiry by the inform rule (the older path reads INFORM_KINDS, word for word)

# ------------------------------------------------------------------ v12 B-OWNER: THE REGISTER - every kind of message to him, what it is and where it shows (data)
ALARM, HOLD, CARD, INFORM = "alarm", "hold", "card", "inform"
GROUPS = ("needs", "posted", "learned", "research", "plan", "inputs", "money", "decided")
def _kinds(klass_, group_, *kinds): return {k: (klass_, group_) for k in kinds}
KINDS = {
    # ALARM, the fixed list (item 180): the channel's safety (five), money stopping, the pipeline stopping; U1b finding 4: a message of his the pipeline could not read
    **_kinds(ALARM, "needs", "kids_flag", "policy", "risk_lock", "risk_gone", "uploads_private", "money_stop", "pipeline_stop", "org_watchdog", "input_unread"),
    # HOLD, the named hold list (item 150): (a) a quality or policy hold; (b) what only he can lawfully do. (c), the launch un-pause, is his own sitting and has no card
    **_kinds(HOLD, "needs", "contract_hold", "floor_hold", "look_hold", "special_review", "hd_blocked", "org_lever", "api_audit", "ypp_tier",
             "door_private"),      # T11 of job 26: a long video with no pass from the film judge that YouTube did not take private
    # CARD, a decision with a deadline and a default
    **_kinds(CARD, "needs", "bakeoff", "breakout", "expiry", "meta_key_renewal", "build_ready", "ladder", "occasion", "replan", "linkpack", "model_dead", "style_pick", "visual_idea",
             "creative_review", "floor_eye", "special_ready", "maker_line", "owner_verdict", "org_stuck", "pin_comment", "title_pick", "short_title", "script_preview", "drive_full", "film_changed", "fact_wrong", "sheet_full", "backup_bad",
              "sheets_review", "voice_pick", "voice_trial", "prepublic", "end_screen", "audit_p0", "model_preview_only", "text_model_price", "google_testing", "google_signin_dead", "token_undated", "voice_gone", "phone_lost", "viewer_distress"),      # V4c step 13: only a P0 finding of the independent auditor reaches him; 27 Dec 2026: phone_lost - the one card whose tap stops WhatsApp answers; viewer_distress - a plea for help under a film, never answered (community.answer_viewers)
    **_kinds(CARD, "needs", "duty", "shorts_kept"),      # v12 B10 step 11: a dated duty of his (a price page to re-read, a credit that ends) - told 7 days before its day, again urgent when the day passes undone; it waits on his list for his Done
    **_kinds(CARD, "money", "budget_guard", "split", "clip_price", "scout_price", "voice_budget", "push", "recharge"),      # JOB 19 (1): "recharge" - a provider says its balance ran out, one card per provider (steward.tell_account); tools V5: the budget card of the new voice and sound, once; ROLES B5: "push" - the one card: Start or Keep present plan; "push_on" (plan): his panel line with Stop
    **_kinds(CARD, "needs", "posting_rest"),  # row 26: three Shorts in a row that YouTube showed to almost nobody (storycold.rest)
    **_kinds(CARD, "money", "month_card"),    # row 27: on the 1st, all that needs him in one card (finance.month_card)
    **_kinds(CARD, "money", "judge_small"),   # row 25: the paid check of a judge whose new model missed a planted fault twice (smallproof)
    **_kinds(CARD, "money", "money_cell"),    # 24 Dec 2026: a money cell of his Sheet holds no sum (governor.tell_unreadable)
    **_kinds(CARD, "needs", "paused_bad"),    # 26 Dec 2026: PAUSED or PAUSED_UNTIL holds a word nobody can read, so everything stays paused (manage.paused); it leaves once the cell is typed again
    **_kinds(CARD, "money", "push_end"),      # row 28 (24 Dec 2026): may the count of Shorts go on after the push's last day (push.ask_end)
    **_kinds(CARD, "money", "budget", "budget_all", "google_credit", "google_proof"),      # the tools join part B (h2): the one plain line while a tool he hears waits for money this month, with the tap that brings it back; it leaves by itself
    **_kinds(CARD, "needs", "build_wait"),      # item 630 (TOOLS I2, AMENDMENT 1): a build the month's build money does not hold waits for the 1st - Build on the 1st (silence) / Drop it
    **_kinds(CARD, "needs", "repair_waiting", "api_audit_wait"),      # 23 Dec 2026 (the reader of pull request 63): a repair that waits for his Merge or did not come off, and Google's audit answer he writes in his Sheet - his, so a card and a mail
    **_kinds(CARD, "needs", "wa_currency"),      # 22 Dec 2026: his WhatsApp account at Meta is not in rupees (wa.currency_watch): told once, no clock, it leaves by itself once the account is in rupees
    **_kinds(CARD, "needs", "hit_lead", "studio_week"),      # JOB 65 parts 5 and 6: a hit's one card (its Related video in Studio), and the weekly look into Studio for a warning, a claim or a message
    **_kinds(CARD, "needs", "copyright_claim"),      # 27 Dec 2026: a film with views and exactly $0 while the channel earned may carry a claim that blocks nothing (ypp.claim_watch, weekly)
    **_kinds(CARD, "needs", "post_film"),        # row B22 (24 Dec 2026): a finished film a person posts with the YouTube app (cell POST_BY_HAND_ON): it closes once YouTube shows the film
    **_kinds(CARD, "needs", "cover_swap"),      # 26 Dec 2026 (clickrules): a long film's showings and clicks could not be read - one tap shows its second cover; silence keeps the first
    **_kinds(CARD, "needs", "longcold_phone"),      # the drawn long films' cold start, door 0: four in a row shown to almost nobody - put the next film up from your phone (a test of the way we upload); silence changes nothing
    **_kinds(CARD, "needs", "old_private"),      # REST W4: a video passed over for its age - Publish it / Leave it private; silence does nothing (OLD_KIND)
    **_kinds(CARD, "plan", "scout_deprecated", "model_switch", "model_plan", "model_new", "model_upgrade", "platform_change", "advisor", "feature_b", "watch_blind", "text_model_new",
             "text_model_switch", "text_model_back", "model_rerouted", "api_drift", "search_lost", "yt_quota", "clip_family_new"),      # V4c step 16 (R16.3): a class B platform change - leave it (default), 7 days
    # INFORM, what was done - by group
    **_kinds(INFORM, "decided", "strategy", "decided_post", "pick_ack", "sheets_locked", "special_held", "appetite", "dept_line"),      # v12 V4b step 6c: "appetite" - the early release told, its Undo and Bring it back
    **_kinds(INFORM, "decided", "lapsed"),      # DASH1 L: the one line that old items whose time ended while the pipeline was not running were closed with nothing done (written closed: 48 hours, then it leaves)
    **_kinds(INFORM, "inputs", "desk", "desk_late", "idea", "drift", "readback", "dash_down"),      # JOB 19 (9): "dash_down" - the dashboard's store refuses every write, told once (dash._down); PART O O1: "readback" - what was understood of his words and what is done, with Not what I meant (optional, it leaves by itself)
    **_kinds(INFORM, "posted", "scheduled", "live", "audio_drop", "below_bar", "slot_skipped", "floor_kit", "hd_late", "look_run", "ledger_miss", "ab_ready", "comment_reply", "short_why"),      # JOB 4 (c): his optional one-taps (the A/B test kept ready; a ready reply), never waiting for him; RUL-U1d D: an upload whose ledger row was not written - told, nothing to tap (RUL-U1c C3)
    **_kinds(INFORM, "decided", "repair_back"),      # 23 Dec 2026: a repair that broke the tests was taken back by the pipeline itself (takeback.py): told, nothing to do
    **_kinds(INFORM, "plan", "plan_turn"),    # row 29: the numbers turned the plan (turns.daily) - told once
    **_kinds(INFORM, "decided", "repair_film"),      # job 99: a small repair of a film job goes in by itself after its hours; his No is there if he wants it, nothing waits for him
    **_kinds(INFORM, "plan", "own_proof"),      # job 92: the two test clips of the Shorts with a story of their own were refused, so these stay off - told once
    **_kinds(INFORM, "plan", "who_watches"),      # job 102: two long films in a row reached too few of 18 to 34 - the next idea leans; nothing to do
    **_kinds(CARD, "money", "half_year"),     # row 29: the first of July, one card, his tap (turns._half)
    **_kinds(INFORM, "plan", "channel_text"),      # X_SEO item 8: a channel description typed by hand is left as it is - told once
    **_kinds(INFORM, "plan", "scene_wait"),      # 22 Dec 2026: no Short is paid before he felt a ten-second scene (publicdoor.felt_lock) - told once
    **_kinds(INFORM, "plan", "judge_void"),      # T12 of job 26 (job 26 follow-up: its group was missing, so the kind was never registered): nothing is made or paid for while the film judge cannot pass a film - told once an outage
    **_kinds(INFORM, "posted", "short_shape"),      # JOB 38 (G8): a Short YouTube may not show as a Short (too long, or not vertical) - told once, nothing deleted
    **_kinds(INFORM, "posted", "short_part"),      # 23 Dec 2026 (his item 1195): a Short is up without its own cover or its caption file (release._tell_parts) - told once
    **_kinds(INFORM, "posted", "cold_start"),      # UPDATE 1 U5: cold start told once (coldstart.cold_tell) - what changed by itself and the one hand check; it leaves when a Short passes the line
    **_kinds(INFORM, "research", "comments_digest", "region", "similar_script", "slop"),
    **_kinds(INFORM, "plan", "monthly_brief", "yearly_look", "preview_none", "org_cap", "org_build_held", "occasion_dates", "card_rule", "carry", "push_on", "week_pick"),      # PART O O2: "week_pick" - the topics coming up, his optional taps; ROLES B3: "carry" - last month's lost videos made in this month's first week (one line a month)
    **_kinds(INFORM, "money", "voice_month", "budget_pct", "cost_overrun", "cost_check", "headroom", "topup", "mode_ack", "wa_cap", "advice", "credit_expiry", "credit_window", "machine_time", "credit_line", "part_quiet"),      # PART O O5n: "part_quiet" - a paid part made quiet, its Turn back on
}
ALARM_KINDS = tuple(k for k, v in KINDS.items() if v[0] == ALARM)
HOLD_KINDS = tuple(k for k, v in KINDS.items() if v[0] == HOLD)
DASH_PRIVATE = ("script_preview", "special_ready", "special_review", "ladder", "occasion", "week_pick")      # kinds whose text holds a script or an unreleased premise: the dashboard shows their plain name only (PART O O2: + the weekly pick's coming topics)
INFORM_KEEP_H = 336          # an inform row of a kind outside STANDING_KINDS closes by itself after this many hours (its key holds the India date)
CARD_FALLBACK = "nothing changes; it stays on your dashboard"      # the default of a card sent without one (the build refuses such a call: the card scan)
_SEEN_VERBS = ("OK", "NOTED", "SEEN")
WAITS = ("meta_key_renewal", "org_stuck", "duty", "budget_all", "google_credit", "wa_currency", "repair_waiting", "post_film", "phone_lost")       # ruling 9 (a): google_credit is sent ONCE (GOOGLE_CREDIT_CARD_AT) - a clock would lose his claim tap and the USD 40 a month with it (item 811); REVIEW1 S11: the kept-Shorts card is out - it leaves with the stop's wait (shorts2._breaker); v12 B-OWNER, FINISHED BY FABLE (CA2-12; R1-99 (3)): cards with no clock - a thing still open waits on his list until he taps or it closes (its sender clears the older card)

def klass(kind):
    """The kind's class: alarm, hold, card or inform. An unknown kind is a card under "Needs you" - never lost, never silent."""
    return KINDS.get(kind, (CARD, "needs"))[0]

def group(kind):
    """The kind's group on both screens (one of GROUPS). An unknown kind is under "Needs you"."""
    return KINDS.get(kind, (CARD, "needs"))[1]

NAMES = {      # v12 B-OWNER: the plain name of every kind that can ask him or alarm him - what a list row and the dashboard call it (within 24 characters, WhatsApp's limit for a row's title); a layman reads these, never the code's word
    "channel_text": "Channel text kept", "cover_swap": "A second cover?", "longcold_phone": "Upload by phone",
    "cold_start": "Shorts not shown yet",      # UPDATE 1 U5
    "kids_flag": "Marked made for kids", "policy": "Policy watch", "risk_lock": "Uploads locked", "risk_gone": "A video is gone",
    "uploads_private": "Uploads kept private", "money_stop": "Monthly budget reached", "pipeline_stop": "A part stands still", "org_watchdog": "The watchdog stopped", "input_unread": "A message was not read",
    "contract_hold": "Video held: a check", "floor_hold": "Video held: first view", "look_hold": "Video held: its look", "special_review": "Waits for your review", "hd_blocked": "Video kept private", "door_private": "Video still on its clock", "judge_void": "Judge not ready yet", "scene_wait": "Shorts wait for a scene",
    "org_lever": "A setting needs your OK", "api_audit": "YouTube audit form", "api_audit_wait": "Google's audit answer", "repair_waiting": "A repair needs you", "ypp_tier": "Apply for monetisation",
    "bakeoff": "Pick the better model", "breakout": "A video is taking off", "expiry": "Something expires soon", "meta_key_renewal": "Replace a Meta key", "build_ready": "A change is ready",
    "ladder": "The next long video", "occasion": "An occasion special", "replan": "The week's plan", "linkpack": "Link Shorts to videos", "hit_lead": "A hit: link a 2nd film", "studio_week": "Look into Studio", "copyright_claim": "A copyright claim?",
    "model_dead": "A model stopped working", "style_pick": "Pick the show's look", "visual_idea": "A visual idea", "creative_review": "Review the new video",
    "floor_eye": "Watch before it posts", "special_ready": "Your new Short is ready", "maker_line": "Your line for the film", "owner_verdict": "Your verdict",
    "org_stuck": "A department is stuck", "pin_comment": "Pin a comment", "title_pick": "Pick title + thumbnail", "short_title": "Pick a Short's title", "script_preview": "A script preview",
    "sheets_review": "Character pictures", "voice_pick": "Voice samples", "voice_trial": "Pick the Shorts' voice", "prepublic": "Before it goes public", "end_screen": "A long film's end screen", "audit_p0": "A serious audit finding",
    "drive_full": "Google Drive is full", "film_changed": "A film was changed", "fact_wrong": "A public fact is wrong", "sheet_full": "Google Sheet nearly full", "backup_bad": "A backup is not whole", "duty": "A dated duty of yours", "shorts_kept": "Shorts are being kept", "budget_guard": "Budget guard", "split": "Shorts this month", "voice_budget": "Budget for new voice", "clip_price": "A clip price changed", "recharge": "A balance needs you", "scout_price": "A price changed",
    "scout_deprecated": "A model is retiring", "model_switch": "A model was switched", "model_plan": "A planned model switch", "model_new": "A newer model appeared",
    "model_upgrade": "A model test result", "platform_change": "A platform page changed", "advisor": "The advisor's note", "feature_b": "A change to leave or use", "watch_blind": "A check could not look", "text_model_new": "A new text model", "model_preview_only": "Only a preview model", "text_model_price": "Model price not known",
    "text_model_switch": "A text model switched", "text_model_back": "A text model went back", "model_rerouted": "Another model answered", "api_drift": "A provider setting moved", "search_lost": "Web search stopped", "yt_quota": "YouTube quota used up", "google_testing": "Google sign-in expires", "google_signin_dead": "Google sign-in stopped", "token_undated": "A key has no end date", "voice_gone": "A cast voice is gone", "clip_family_new": "A new clip model family",
    "build_wait": "A change waits for 1st",      # item 630 (TOOLS I2, AMENDMENT 1)
    "push_end": "Keep this pace of Shorts", "judge_small": "The film check needs you", "money_cell": "A sum cannot be read", "paused_bad": "Paused: unreadable cell", "month_card": "What this month needs", "posting_rest": "Posting rests for now", "plan_turn": "The plan turns", "half_year": "Half a year: your word",
    "push": "Push for more Shorts",      # ROLES B5 (item 639): the push's one card
    "budget": "New tools wait: money", "budget_all": "Rs 20,000 a month", "google_credit": "Your Google credit", "google_proof": "Credit on Google's bill",      # the tools join part B (h2)
    "old_private": "Old video kept private",      # REST W4
    "wa_currency": "WhatsApp not in rupees",
    "viewer_distress": "A viewer needs help",
    "phone_lost": "Phone is lost",
    "post_film": "Post this film",
}

def title_of(ref, start=False):
    """JOINB J8 (W-c, W's words rule): the video a card is about, by its TITLE in quotes - never its id - from the episode id, a Short's id or a YouTube
    id; 'a video' when no row names it ('A video' at the start of a sentence: start=True)."""
    ref = str(ref or "")
    if ref:
        st = store()
        for tab, keys in (("Episodes", ("episode_id", "yt_id")), ("Specials", ("id", "yt_id"))):
            t = next((str(r.get("title") or "").strip() for r in st.rows(tab) if any(str(r.get(k) or "") == ref for k in keys)), "")
            if t: return f"'{t}'"
    return "A video" if start else "a video"

def name(kind):
    """The kind's plain name, as a list row and the dashboard show it (within 24 characters, WhatsApp's limit): `NAMES`; a kind outside it keeps its own
    word with spaces ("pick_ack" -> "Pick ack")."""
    return NAMES.get(kind) or str(kind or "message").replace("_", " ").strip().capitalize()[:24]

ASKS_NOTHING = r"(?!.*(?:Nothing for you to do|did not answer when it was asked))"
SHORTS_GO_ON, OUT_GO_ON, MADE_GO_ON = "the Shorts have their own job, which goes on", "finished films still go out, and it is asked again at every run", "films are still made; once two of them wait, the next is made when one is up"
STAND = (      # ONE MATTER, ONE CARD (24 Dec 2026): (the start of a stop's key, and what its words must hold; its name, 24 letters at most; what goes on meanwhile; does it need his hand; does it mostly heal within a day)
    (r"^pipeline_stop\|films_wait\|", "Production stopped", "", False, False),      # the only one that says so: no new film is made and none goes up
    (r"^longfilm\|silence", "Long videos stopped", SHORTS_GO_ON, False, False),
    (r"^pipeline_stop\|silence" + ASKS_NOTHING, "Nothing has gone out", "", True, False), (r"^pipeline_stop\|silence", "Nothing has gone out", "", False, False),
    (r"^pipeline_stop\|github\|" + ASKS_NOTHING, "A job was not started", OUT_GO_ON, True, False), (r"^pipeline_stop\|github\|", "GitHub does not answer", OUT_GO_ON, False, True),
    (r"^pipeline_stop\|clock_silent", "The outside clock stands", "GitHub's own clock goes on", True, True),
    (r"^pipeline_stop\|channel_mute", "YouTube gives no answer", MADE_GO_ON, False, True), (r"^pipeline_stop\|channel_unnamed", "Uploads are on hold", MADE_GO_ON, False, False),
    (r"^pipeline_stop\|(?:channel_|wrong_channel)", "Films wait to go up", MADE_GO_ON, True, False),
    (r"^pipeline_stop\|yt_signin", "YouTube sign-in ended", MADE_GO_ON, True, False),
    (r"^pipeline_stop\|drive_signin", "Drive sign-in ended", "what is already up stays up, and the Sheet and the mail still work", True, False),
    (r"^pipeline_stop\|preflight\|", "A health check failed", SHORTS_GO_ON, True, False), (r"^pipeline_stop\|start\|", "Long videos wait", SHORTS_GO_ON, False, False),
    (r"^pipeline_stop\|fails", "Three tries failed", SHORTS_GO_ON, False, False), (r"^pipeline_stop\|stall\|", "No new long video", SHORTS_GO_ON, False, False),
    (r"^pipeline_stop\|ourfault\|", "New long films wait", "the films begun before go on, and so do the Shorts", False, False),      # Job 98: two films in a row broke at the same place of our code
    (r"^pipeline_stop\|torn\|", "A film is drawn again", "the other films and the Shorts go on", False, False), (r"^pipeline_stop\|files\|", "A film lacks one file", "it is drawn without it, and the others go on", False, False),      # ownfilm._card
    (r"^pipeline_stop\|machine_base\|", "Machine time runs out", "everything goes on until then", True, False), (r"^pipeline_stop\|machine\|", "Held for machine time", "finished films still go out", False, False),
    (r"^pipeline_stop\|same_check\|(?!.*(?:Nothing for you to do|The pipeline is repairing it))", "Same stop three times", "the next ones are still tried", True, False), (r"^pipeline_stop\|same_check\|", "Same stop three times", "the next ones are still tried", False, False),
    (r"^pipeline_stop\|main\|", "The code was changed", "", True, False), (r"^pipeline_stop\|default\|", "A choice was not applied", "it is tried again at the next run", False, False),
    (r"^(?:norow|upbad|upunknown)\|", "One upload needs a look", "the other films go on", True, False),
    (r"^org_watchdog\|", "The watchdog stopped", "it is looked at again at every run", False, True))

def stand(row):
    """The line of STAND this stop has, None = it has none (then `name` names it)."""
    if row.get("kind") not in ("pipeline_stop", "org_watchdog"): return None
    said = f"{row.get('dedupe_key') or ''} {row.get('text') or ''}"; return next((s for s in STAND if re.search(s[0], said, re.S)), None)

def headline(row):
    """What a list, a push, a mail and the dashboard call THIS row: a stop by its own matter, any other row by its kind."""
    s = stand(row); return s[1] if s else name(row.get("kind"))

def group_rows(g, now=None, limit=20):
    """The rows a group shows on both screens, newest first: "needs" = `needs()`; every other group = its open rows, and "decided" also every row
    of any kind DEFAULTED in the last 48 hours ("ran by default": his silence decided it)."""
    if g == "needs": rows = waiting()
    else:
        now = now or now_utc(); since = (now - dt.timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%SZ")
        left = {r.get("id") for r in needs()} if cards_on() and g in ("plan", "posted") else None      # CARDS 4 and 6: a row of the group "Needs you" that does not ask him is read under "Plan and changes", a video's own optional tap under "Posted and next"
        rows = [r for r in store().rows("Owner_Actions")
                if (left is not None and group(r.get("kind")) == "needs" and klass(r.get("kind")) != ALARM and r.get("status") in ("OPEN", "QUEUED") and r.get("id") not in left and not stale(r, now)
                 and (g == "posted") == (r.get("kind") in OPTIONAL))
                or (group(r.get("kind")) == g and klass(r.get("kind")) not in (ALARM, HOLD) and r.get("status") in ("OPEN", "QUEUED") and not stale(r, now))      # DASH1 L: one past its lapse is listed nowhere
                or (g == "decided" and r.get("status") == "DEFAULTED" and str(r.get("answered_at") or "") >= since)
                or (g == "decided" and r.get("status") == "ANSWERED" and r.get("channel") == "self" and str(r.get("answered_at") or "") >= since)]      # PK1: closed by itself, 48 hours
    return sorted(rows, key=lambda r: str(r.get("created") or ""), reverse=True)[:limit]

def outcome(row, text):
    """v12 B-OWNER (PART 6 with PART 7): what his silence really did, written on the card that defaulted - `expire_defaults` writes the default's
    label BEFORE the handler runs, and a default that could not run must not read as one that did."""
    if row and row.get("id"): store().update("Owner_Actions", "id", row["id"], {"answer": str(text)[:120]})

def ran_label(row):
    """How both screens name a row his silence decided: "ran by default: " and what really happened (the row's answer; the default's label when no
    handler wrote one)."""
    return "ran by default: " + str(row.get("answer") or row.get("default_action") or "nothing changed")

def asks(row):
    """Does the row ask him to decide - a button whose verb is not OK, NOTED or SEEN?"""
    try: btns = json.loads(row.get("buttons") or "[]")
    except Exception: btns = []
    return any(str(v).strip().split(" ")[0].upper() not in _SEEN_VERBS for _l, v in btns if str(v).strip())

# ------------------------------------------------------------------ CARDS 2 (22 Dec 2026): WHY each kind may ask him, as data beside KINDS
# "only_he": nobody else can (a recharge, a key or sign-in that ends, a step on his own YouTube, Google, tax or law account, a strike, a claim, a video gone).
# "his_money": it would pass a limit or a number that is his. "his_eye": a film no proven judge can judge, or a special he asked for. "stopped": nothing can be
# made or posted, and what was tried did not mend it. "own": the pipeline decides, does it and writes it down - OWN_BY names the function that does it.
# A NEW KIND NEEDS ITS LINE HERE: tests/test_asks_22dec.py fails for a kind without one. At run time a kind with no line asks him - never lost.
ONLY_HE, HIS_MONEY, HIS_EYE, STOPPED, OWN = "only_he", "his_money", "his_eye", "stopped", "own"
REASONS = {
    **{k: ONLY_HE for k in ("kids_flag", "policy", "risk_lock", "risk_gone", "uploads_private", "input_unread", "expiry", "meta_key_renewal", "recharge", "drive_full", "film_changed", "sheet_full", "backup_bad", "google_credit", "google_proof", "google_testing", "google_signin_dead", "token_undated",
                            "hd_blocked", "door_private", "api_audit", "ypp_tier", "duty", "topup", "advice", "credit_expiry", "credit_line", "balance_empty", "balance_low", "month_card", "posting_rest",
                            "paused_bad", "repair_waiting", "api_audit_wait", "wa_currency", "post_film", "hit_lead", "studio_week", "copyright_claim", "channel_text", "cover_swap", "longcold_phone", "go_back", "monthly_fault", "google_cap", "phone_lost", "audit_p0")},      # the last three: kinds of the branches joined after this one
    **{k: HIS_MONEY for k in ("money_stop", "budget", "budget_all", "voice_budget", "push", "push_end", "judge_small", "money_cell", "half_year", "org_lever", "budget_pct")},
    **{k: HIS_EYE for k in ("contract_hold", "floor_hold", "look_hold", "special_review", "creative_review", "floor_eye", "special_ready",
                           "fact_wrong", "scene_wait")},      # scene_wait: no Short before he felt a scene (item 1081) - an INFORM line told once, never counted as "Needs you", never said again
    **{k: STOPPED for k in ("pipeline_stop", "org_watchdog", "shorts_kept", "judge_void", "dash_down")},
}
OWN_BY = {      # CARDS 3: "own" is never a shrug - the function that really does the job, on the live path
    # the models, their prices and the pages that change
    "model_dead": "whatifs.steward:next_candidate", "model_plan": "whatifs.steward:next_candidate", "model_switch": "whatifs.steward:switch", "model_new": "whatifs.steward:discover", "model_upgrade": "whatifs.steward:test_candidates",
    "clip_family_new": "whatifs.steward:scout_new", "clip_price": "whatifs.clips:review", "scout_price": "whatifs.scout:weekly", "scout_deprecated": "whatifs.steward:next_candidate", "bakeoff": "whatifs.clips:review",
    "model_preview_only": "whatifs.drift:mechanical_only", "model_rerouted": "whatifs.drift:rerouted", "text_model_new": "whatifs.drift:advance", "text_model_price": "whatifs.drift:find_price",
    "text_model_switch": "whatifs.drift:switch_text", "text_model_back": "whatifs.drift:roll_back", "voice_gone": "whatifs.voice:narrate", "search_lost": "whatifs.drift:probe_search_tool", "yt_quota": "whatifs.drift:yt_allowed",
    "api_drift": "whatifs.drift:fell_back", "watch_blind": "whatifs.drift:run", "drift": "whatifs.drift:run", "platform_change": "whatifs.facts_watch:classify", "carry": "whatifs.makeup:turn",
    # the month's money and machine time, inside his limits
    "budget_guard": "whatifs.governor:extras_allowed", "split": "whatifs.shorts2:cadence", "voice_month": "whatifs.eleven:door", "cost_overrun": "whatifs.costguard:ladder_mail", "cost_check": "whatifs.costguard:weekly_deviation_mail",
    "headroom": "whatifs.governor:kling4_proposal", "wa_cap": "whatifs.wa:send_open", "credit_window": "whatifs.org.finance:boost", "machine_time": "whatifs.machine_time:held", "part_quiet": "whatifs.org.earn:month_round",
    "repair_back": "whatifs.takeback:look", "repair_film": "whatifs.builds:_film_look", "own_proof": "whatifs.ownshort:prove",
    "push_on": "whatifs.push:daily", "strategy": "whatifs.org.strategy:decide", "who_watches": "whatifs.whowatches:idea_line",
    # what is made and when it goes out
    "breakout": "whatifs.ladder:order_followup", "ladder": "whatifs.ladder:promote", "occasion": "whatifs.occasions:slot_for", "occasion_dates": "whatifs.occasions:refresh_lunar_dates", "replan": "whatifs.org.strategy:next_move",
    "style_pick": "whatifs.sheets:auto_lock", "sheets_review": "whatifs.sheets:auto_lock", "sheets_locked": "whatifs.sheets:auto_lock", "title_pick": "whatifs.packaging:rotate_tick", "short_title": "whatifs.packaging:short_titles",
    "voice_pick": "whatifs.manage:tick", "voice_trial": "whatifs.eleven:picked", "script_preview": "whatifs.preprod:run", "maker_line": "whatifs.maker:attach", "owner_verdict": "whatifs.org.verdicts:sync",
    "scheduled": "whatifs.manage:release", "live": "whatifs.manage:release", "audio_drop": "whatifs.manage:release", "below_bar": "whatifs.premise:below_bar_mail", "slot_skipped": "whatifs.manage:_produce_slot", "hd_late": "whatifs.hdgate:long_tick",
    "plan_turn": "whatifs.turns:daily", "decided_post": "whatifs.contract:approve_by_silence", "special_held": "whatifs.shorts2:_file_hold", "short_shape": "whatifs.publish:short_readback", "short_part": "whatifs.release:_tell_parts", "cold_start": "whatifs.coldstart:mode", "look_run": "whatifs.org.look:run",
    "floor_kit": "whatifs.org.floor:session", "ab_ready": "whatifs.packaging:rotate_tick", "comment_reply": "whatifs.community:process_comments", "viewer_distress": "whatifs.community:answer_viewers", "short_why": "whatifs.touches:weigh_picks", "week_pick": "whatifs.touches:picks",
    "ledger_miss": "whatifs.publicdoor:record_adopted", "similar_script": "whatifs.similarity:check", "slop": "whatifs.slop:record", "preview_none": "whatifs.preview:run",
    # the changes of the code, the organisation and what he wrote
    "build_ready": "whatifs.builds:merge_pr", "build_wait": "whatifs.builds:start_waiting", "advisor": "whatifs.org.strategy:next_move", "monthly_brief": "whatifs.manage:monthly_brief", "yearly_look": "whatifs.caretaker:yearly_look",
    "org_stuck": "whatifs.org.memos:watchdog", "org_cap": "whatifs.org.runner:work", "dept_line": "whatifs.org.runner:work", "card_rule": "whatifs.notify:send",
    "appetite": "whatifs.org.appetite:fire", "comments_digest": "whatifs.community:process_comments", "region": "whatifs.community:experiment_results", "desk": "whatifs.org.desk:weigh", "desk_late": "whatifs.org.desk:weigh",
    "idea": "whatifs.org.desk:weigh", "readback": "whatifs.touches:tap", "mode_ack": "whatifs.preview:decide", "pick_ack": "whatifs.packaging:apply_pick", "lapsed": "whatifs.notify:expire_defaults",
    "long_rule": "",      # the branch that brings the kind names its doer
}
NOBODY = {      # CARDS 3: jobs nobody does by itself today - said here and in the report, never hidden; the card stays as an optional tap (`OPTIONAL`)
    "org_build_held": "a code change the organisation asks for is not built while ORG_BUILDS_ON is FALSE: the request stays on its ticket",
    "linkpack": "YouTube lets no program set a Short's Related video: only a hand in Studio can", "pin_comment": "YouTube lets no program pin a comment", "prepublic": "YouTube lets no program add an end screen", "end_screen": "YouTube lets no program add an end screen",
    "feature_b": "a switch inside an app that only a person can turn: it is left as it is", "visual_idea": "no code builds a visual idea: it stays parked", "old_private": "no code decides to publish a film older than CARD_OLD_DAYS: it stays private",
}
REASONS.update({k: OWN for k in [*OWN_BY, *NOBODY]})
ROW_REASONS = {      # CARDS 2: a kind sent for two matters - (what is looked for in the row's text, key and taps; the reason then; words that must stand in the sender's code)
    "model_dead": ((r"please choose a model|no approved replacement fits", STOPPED, "no approved replacement fits the price rule"), (r"No Short or video is made until", STOPPED, ""), (r"No film goes out until|so the films wait for it|From that day no Short goes out|films are weaker or wait", STOPPED, "")),      # 1 Jan 2027: both clip makers gone stood under "the pipeline decides it itself"; nobody picks one: the card stays. The second words: the proof of a new judge, joined later
    "model_preview_only": ((r"Long films stop until", STOPPED, ""),),      # 1 Jan 2027: without his tap no long film is finished
    "model_plan": ((r"please choose a model|no replacement is listed", STOPPED, "and no replacement is listed"), (r"no new Short can be made until", STOPPED, "")),
    "model_new": ((r"without your tap", ONLY_HE, "'Use the new one' switches it on probation"),),                    # a newer voice or picture model: only his tap switches it
    "api_drift": ((r"\|(label|paid)\||^(label|paid)\|", ONLY_HE, "In YouTube Studio open"), (r"drift\|move\|", ONLY_HE, "Build the move")),
    "build_ready": ((r"^(?!.*It merges by itself 24 h)", ONLY_HE, "It merges by itself 24 h after every check is green"),),      # his only where the change may not go in by itself
    "build_wait": ((r"BUDGETSET ", HIS_MONEY, "BUDGETSET "),),
    "scout_price": ((r"GOOGLEPRICE ", HIS_MONEY, "GOOGLEPRICE YES"),),                                                 # 25 Dec 2026: a price that fell too deep to be believed is counted by his tap alone
    "linkpack": ((r"linkpack\|hit\|", ONLY_HE, "linkpack|hit|"),),                                                     # GAP_B 15 (24 Dec 2026): a hit's own card is worth his minute; the weekly list stays optional
    "org_stuck": ((r"Your instruction has not been carried out", ONLY_HE, "Your instruction has not been carried out in time"),),
    "special_ready": ((r"SPECIAL (GOOD|REMAKE short)", OWN, "SPECIAL GOOD "),),                                      # a Short the proven gate passed: Good and Don't publish are his optional taps
}

def reason(row):
    """CARDS 2: why this row may ask him - its kind's reason, or the row's own where one kind is sent for two matters; "" = a kind nobody described."""
    k = row.get("kind"); said = " | ".join(str(row.get(c) or "") for c in ("dedupe_key", "text", "buttons"))
    if k == "pipeline_stop" and (stand(row) or [0] * 5)[3]: return ONLY_HE      # 24 Dec 2026: a stop that ends only by his hand is a card that waits for him, on every screen
    return next((why for rx, why, _w in ROW_REASONS.get(k, ()) if re.search(rx, said, re.I | re.S)), REASONS.get(k, ""))

def own(row):
    """CARDS 4: is this a row the pipeline decides itself (with the one rule on)?"""
    return cards_on() and reason(row) == OWN

WEEKLY_TOLD = ("model_switch", "text_model_switch", "text_model_back", "model_rerouted", "model_upgrade", "voice_gone", "special_held", "decided_post", "build_ready", "budget_guard", "split", "scout_price", "machine_time")
#              CARDS 4: the own kinds that changed his films, his money or their safety, the most telling first; every other own row is only on the dashboard

TOLD_ONCE = ("breakout",)      # 23 Dec 2026: the pipeline's own too, but the one result that matters to him: one WhatsApp message and one mail a hit, never a repeat, never "Needs you"

def done_by_itself(now=None, most=5):
    """CARDS 4: "Done by itself this week" - at most `most` lines, one a kind of WEEKLY_TOLD: the newest row's first words, and how many more there were. Only what was really done: a change of the code counts once it is merged."""
    now = now or now_utc(); since = now - dt.timedelta(days=7); got = {}
    for r in sorted(store().rows("Owner_Actions"), key=lambda r: str(r.get("created") or ""), reverse=True):
        k = r.get("kind"); t = when(r.get("answered_at") if k == "build_ready" else r.get("created"))
        if k not in WEEKLY_TOLD or not t or not since < t <= now or reason(r) != OWN: continue
        if k == "build_ready" and not str(r.get("answer") or "").startswith("merged"): continue
        got.setdefault(k, []).append(r)
    said = lambda k, rs: (f"A small change of the pipeline went in after its checks: {rs[0]['answer']}" if k == "build_ready" else subject(rs[0].get("text"), 110)).rstrip(" .") + (f" (and {len(rs) - 1} more)" if len(rs) > 1 else "") + "."
    return [said(k, got[k]) for k in WEEKLY_TOLD if got.get(k)][:most]

OPTIONAL = ("special_ready", "short_title", "title_pick", "ab_ready", "comment_reply", "short_why", "week_pick", "maker_line", "owner_verdict", "script_preview", "sheets_review", "style_pick", "voice_pick", "voice_trial",
            "linkpack", "pin_comment", "prepublic", "end_screen", "feature_b", "visual_idea", "old_private", "occasion")      # CARDS 6: the kinds whose taps are his if he likes - they sit on the video's or the topic's own row

def optional(row, now=None):
    """CARDS 6: is this open row an optional tap of his - Good, Don't publish, a title, a topic, a ready reply, a step in Studio? It is shown on the
    video's or the topic's own row (`dash._optional_list`), never counted as "Needs you", never said again."""
    from whatifs import dash as D, plain as PL
    return (row.get("kind") in OPTIONAL and own(row) and row.get("status") in ("OPEN", "QUEUED") and not stale(row, now) and not tap_gone(row, now)
            and (PL.changes(row) or (row.get("kind") in NOBODY and bool(D._links(row)))))

AGAIN_DAYS = 3        # CARDS 5: an open matter that stops his videos or his money is said again once in this many days; nothing else is
STOPS = ("recharge", "drive_full", "balance_empty", "balance_low", "google_cap", "money_stop", "risk_lock", "uploads_private", "google_signin_dead", "api_audit")      # ... beside every row whose reason is "stopped"

def stops(row):
    """CARDS 5: does this open matter stop his videos or his money?"""
    return reason(row) == STOPPED or row.get("kind") in STOPS

# ------------------------------------------------------------------ 1 Jan 2027 (his item 1882): THE LAW OF HIS MESSAGES. He gets a message only when (1) something is broken that he alone can mend, or money or a key ends,
# (2) a decision only he can take waits - said once, and again only on its last day, (3) a film or a Short really broke out, (4) it is Sunday (digests.week_text). Everything else stands on his dashboard and nowhere else.
# One matter goes by ONE road: WhatsApp, and by mail only when WhatsApp did not take it. Both roads only for what stops the films (TWICE).
BOTH, ONE, BOARD = "both", "one", "board"
SAID_DAYS = 7
TWICE = ("pipeline_stop", "money_stop", "uploads_private", "policy", "risk_lock", "google_signin_dead", "recharge", "model_dead", "model_preview_only", "judge_small")      # the films stop, or the account they go to is in danger: a message lost on one road must reach him on the other
ON_BOARD = {      # kinds that are his by `reason` and still start no message: kind -> why the dashboard (and the Sunday line "waits for you") is enough
    "org_watchdog": "it runs again by itself", "duty": "dated work that waits without harm", "studio_week": "the same look every week", "hit_lead": "the hit itself is told", "api_audit_wait": "he wrote the answer himself", "wa_currency": "nothing stands still",
    "channel_text": "his own words are left as they are", "cover_swap": "silence keeps the first cover", "longcold_phone": "a test he may make or leave", "posting_rest": "posting goes on by itself", "scene_wait": "a note", "token_undated": "no key has ended",
    "budget": "no raise is ever put to him", "budget_all": "no raise is ever put to him", "voice_budget": "no raise is ever put to him", "push": "no raise is ever put to him", "budget_pct": "a figure of the month",
    "google_credit": "the money tab holds it", "google_proof": "the money tab holds it", "credit_line": "a question about a credit", "advice": "a note about money", "monthly_fault": "a note",
    "build_ready": "the pipeline runs on without it (64 of them in December); a repair that waits for his Merge is repair_waiting", "model_new": "today's model goes on", "api_drift": "the version in use goes on", "month_card": "Sunday's message names what waits",
    "push_end": "silence has its answer"}

def few_on():
    """The law of his messages (cell MESSAGES_FEW_ON); FALSE = each kind's roads as before."""
    return _on() and S("MESSAGES_FEW_ON", bool)

def road(row):
    """Which road this row takes to him: BOTH (WhatsApp and the mail), ONE (WhatsApp, the mail only when WhatsApp did not take it) or BOARD (the dashboard alone). A kind nobody described is ONE - never lost."""
    k = row.get("kind"); key = str(row.get("dedupe_key") or "")
    if k in TOLD_ONCE: return ONE                                            # a hit
    if k == "backup_bad" and key.startswith(("tab_restored|", "sheet_back|")): return BOARD      # it was mended already
    if k == "advice" and "Nothing is bought until" in str(row.get("text")): return ONE      # the films wait for a number only he can type
    if k == "org_lever" and row.get("tier") != "now": return BOARD
    if k in TWICE and reason(row) != OWN: return BOTH
    return BOARD if k in ON_BOARD or reason(row) == OWN or k == "phone_lost" else ONE

_STAMP = re.compile(r"\|\d{4}-(?:W\d{2}|\d{2}-\d{2}(?:T\S*)?)$")      # a week, a day or a time at the end of a key

def matter(key):
    """CARDS 5: what a row is about - its key without the week or day it was sent in, so the same page, model or key is ONE matter across weeks."""
    return _STAMP.sub("", str(key or ""))

def _said_row(kind, key, episode):
    """CARDS 5: the row this matter already has: the newest of its kind with the same `matter`, not one he answered himself. Never a video's own
    row, an alarm or a held film (each has its own rule), nor a kind whose silence runs something (its closed row is the record of what ran)."""
    if not cards_on() or episode or klass(kind) in (ALARM, HOLD): return None
    if klass(kind) == INFORM and matter(key) == key: return None                # a note of what happened is an event; only one that is sent by the day or the week is a matter
    rows = [r for r in store().rows("Owner_Actions") if r.get("kind") == kind and matter(r.get("dedupe_key")) == matter(key) and r.get("status") != "ANSWERED"]
    if rows: _ensure_handlers()                                                 # which kinds have a silence that runs something is known only once their modules are registered
    if kind in DEFAULTS: return None
    return max(rows, key=lambda r: str(r.get("created") or "")) if rows else None

def _again(old, row, fresh=True):
    """CARDS 5: the matter's row updated in place - today's words, taps and clock, how often it came - and open again. `fresh` False: he was told in the
    last AGAIN_DAYS days, so its first time stays."""
    put = {k: row[k] for k in ("text", "buttons", "default_action", "expires_at", "dedupe_key", "tier", "urgent")}
    store().update("Owner_Actions", "id", old["id"], {**put, "status": "OPEN", "answered_at": "", "answer": "", "channel": "", "count": count_in(old.get("count"), 1) + 1, "last_at": row["created"],
                                                      **({"created": row["created"]} if fresh else {})})
    return old["id"]

def cards_on():
    """CARDS (22 Dec 2026): the one rule for what may ask him (cell CARDS_RULE_ON); FALSE = each screen's own rule, as before."""
    return _on() and S("CARDS_RULE_ON", bool)

def may_ask(row):
    """CARDS 1: could this row ask him at all, whatever its status or its clock? Its tap changes something, or it holds the one link he must act on
    (`plain.BY_LINK`); a row of a kind the register does not know always asks - never lost."""
    from whatifs import dash as D, plain as PL
    k = row.get("kind"); why = reason(row)
    if not why: return True                                                  # a kind nobody described
    if k == "phone_lost": return False                                       # 27 Dec 2026: a standing offer, never a decision waiting in "Needs you" - its roads are the mail link and the dashboard Controls tap
    if why == OWN: return False                                              # CARDS 2: the pipeline decides it itself
    if PL.changes(row): return True
    if klass(k) == HOLD or why == ONLY_HE and klass(k) != INFORM: return True      # a step only he can take, or a film held for him, asks though its words hold no address and its one button is "Done"
    return klass(k) != INFORM and (why != REASONS.get(k) or (k in PL.BY_LINK and bool(D._links(row))) or k not in KINDS)      # the row's own words say his hand is needed; or one link he must act on

def asks_him(row, now=None):
    """CARDS 1 (his word of 22 Dec 2026: "the important ones only"): THE one rule of every screen - the dashboard, WhatsApp's list, the 18:00 list with
    its mail and the morning message: an open row, not settled and not past its deadline, that `may_ask`."""
    return row.get("status") in ("OPEN", "QUEUED") and not stale(row, now) and not tap_gone(row, now) and not hushed(row) and may_ask(row)

def waiting(now=None):
    """CARDS 1: THE list every screen shows as "Needs you" and counts: the rows of `needs`, and a balance that is empty or low (`dash.low_rows`) - then
    without that provider's own "a balance ran out" row, which says the same."""
    if not cards_on(): return needs()
    from whatifs import dash as D
    rows, low = needs(), D.low_rows(); end = any(str(r.get("dedupe_key") or "").startswith("recharge|claude_end|") for r in rows)      # the card of the free credit's end asks for the same money, and says how much and why
    from whatifs import unwatched as UNW
    asked = {"bal:" + s for s in UNW.purse_names(rows)}      # 1 Jan 2027: the one card of a short month names its sellers
    low = [r for r in low if not (end and r["dedupe_key"] == "bal:claude") and r["dedupe_key"] not in asked]; said = {r["dedupe_key"] for r in low}
    return joined([r for r in rows if not (r.get("kind") == "recharge" and D.recharge_key(r) in said)] + low, now)

def said_once(r, now=None):
    """A card about a key with no end date heads one morning and then only the weekly message (Duet job 64: it stood first six days running); it stays on his page until it lapses."""
    now = now or now_utc(); t = lambda x: parse_iso(x.get("created")); return all(x.get("kind") == "token_undated" and t(x) and now - t(x) > dt.timedelta(days=1) for x in r.get("rows") or [r])

def first_card(now=None, weekly=False):
    """24 Dec 2026: the name of the card he should read first while one waits for HIM, "" = none does: an alarm that needs his hand, then "Needs you" in its own order. What every brief's subject and the dashboard's first line go by."""
    from whatifs import plain as PL
    rows = {r.get("id"): r for r in [r for r in open_rows() if klass(r.get("kind")) == ALARM and reason(r) != STOPPED and not stale(r) and not hushed(r)] + [x for r in waiting(now) for x in r.get("rows") or [r] if weekly or not said_once(x, now)]}
    said = [(klass(r.get("kind")) != ALARM, (w := PL.words(r))["rank"], str(r.get("expires_at") or "9999"), w["title"]) for r in rows.values()]
    return min(said)[3] if said else ""

def mail_subject(what, now=None):
    """The subject of a mail that tells him of everything (the morning's, the week's, the digest): never "No action needed" while a card waits for him - it names that card first."""
    try: first = first_card(now, weekly=str(what).startswith("weekly"))
    except Exception as e: first = ""; log(f"the first card was not read for the {what}: {scrub(e)[:120]}", "WARN")
    return f"{NEEDS_YOU}{subject(first, 60)} - {what}" if first else f"Reality Engine{':' if 'digest' in what else ''} {what}"

NEEDS_YOU = "Needs you: "      # how such a subject begins; publish.mail_state reads it

JOINED, TOGETHER = "joined", "films_and_money"      # CARDS 7: the id and the kind ("Films and money") of the one row a busy week's decisions stand in
ALONE = ("budget_all",)      # his Rs 20,000 tap is never joined

def asked_in_week(now=None):
    """CARDS 7: how many messages of the last seven days asked him something, answered or not."""
    since = (now or now_utc()) - dt.timedelta(days=7)
    return len([r for r in store().rows("Owner_Actions") if (when(r.get("created")) or since) > since and may_ask(r)])

def joined(rows, now=None):
    """CARDS 7: the guard - over NEEDS_WEEK_AIM messages that asked him in seven days, the decisions about his films (`his_eye`) and his money (`his_money`)
    stand in ONE row, `rows` = the rows themselves, each with its own taps; none is dropped. What only he can do, what stands still, an alarm and his Rs 20,000 are never held back or joined. 0 = off."""
    aim = S("NEEDS_WEEK_AIM", int); both = [r for r in rows if reason(r) in (HIS_EYE, HIS_MONEY) and klass(r.get("kind")) != ALARM and r.get("kind") not in ALONE]
    if aim <= 0 or len(both) < 2 or asked_in_week(now) <= aim: return rows
    both.sort(key=lambda r: str(r.get("expires_at") or "9999")); first = next((r for r in both if r.get("expires_at") and not overdue(r)), {})
    text = f"{len(both)} decisions about your films and your money, together: " + " ".join(f"({i + 1}) {subject(r.get('text'), 90)}" for i, r in enumerate(both))
    return [r for r in rows if r not in both] + [{"id": JOINED, "created": max(str(r.get("created") or "") for r in both), "tier": "week", "kind": TOGETHER, "episode_id": "", "text": text[:1500], "buttons": "[]", "status": "OPEN",
                                                  "default_action": "each one does what it says itself", "expires_at": deadline(first), "dedupe_key": JOINED, "rows": both}]

def needs(rows=None):
    """THE one definition of "Needs you" (CARDS 1: `asks_him`, on every screen). With CARDS_RULE_ON FALSE, as before: open HOLD rows, open CARD rows that ask him (`asks`), and open rows of a kind the register does not know.
    DASH1 L: never a row whose deadline passed more than CARD_LAPSE_H hours ago (`stale`): it no longer waits for him - the next tick closes it with nothing done."""
    rows = open_rows() if rows is None else [r for r in rows if r.get("status") in ("OPEN", "QUEUED")]
    if cards_on(): return [r for r in rows if asks_him(r)]
    return [r for r in rows if not stale(r) and (r.get("kind") not in KINDS or klass(r.get("kind")) == HOLD or r.get("kind") == "meta_key_renewal" or (klass(r.get("kind")) == CARD and asks(r)))]

# ------------------------------------------------------------------ DASH1 L (the desk's ruling, 13 Dec 2026): A CARD THAT WENT STALE WHILE THE PIPELINE WAS NOT RUNNING LAPSES WITH NOTHING DONE
LAPSED = "LAPSED"      # the status of a row closed by `lapse`: its default did not run; the row and what it concerned are kept
LAPSE_WORDS = "lapsed: its time ended while the pipeline was not running, so nothing was done"      # the row's answer (what a late tap is told: `settled`)

def stale(row, now=None):
    """DASH1 L: is this open row's deadline more than CARD_LAPSE_H hours past (0 = off)? A running pipeline ticks several times a day and runs a due
    default within hours; a row this late is one whose time ended while nothing ran (a pause, an outage) - a card he never saw live."""
    if row.get("kind") in PROTECTIVE: return False                    # MEND3 M2: a protective card is never stale - never lapsed, never hidden from either screen
    h = S("CARD_LAPSE_H", float); t = parse_iso(row.get("expires_at"))
    return bool(h > 0 and t and (now or now_utc()) - t > dt.timedelta(hours=h)) or aged(row, now)

AGE_KINDS = ("org_stuck", "strategy")      # DASH1 B2: rows with no clock of their own that would otherwise stand for ever; never "idea": his own ideas are never closed by silence or age (v12 B-OWNER, wa.py; the desk's ruling of 13 Dec 2026); never "budget_all" (22 Dec 2026): his one money card is sent once - closed by age, every later month would stay at the low caps

def aged(row, now=None):
    """DASH1 B2: an open row of AGE_KINDS with no deadline of its own (a stuck item's wait, a decision's Undo) older than CARD_OLD_DAYS days
    (0 = off): it closes as LAPSED with nothing done - the decision stays in force, the stuck
    item stays with its department (a later reminder is a new, current card)."""
    d = S("CARD_OLD_DAYS", float); c = parse_iso(row.get("created"))
    return bool(d > 0 and row.get("kind") in AGE_KINDS and not str(row.get("expires_at") or "").strip() and c and (now or now_utc()) - c > dt.timedelta(days=d)) or unanswered(row, now) and row.get("kind") not in HIS_ONLY

HIS_ONLY = ("budget_all", "google_credit", "duty", "ypp_tier", "phone_lost")      # row 6a: never decided by silence (a money ceiling, his credit, a dated duty such as a key, the Partner Programme's door, the phone-lost stop): the same card comes again, fresh

def unanswered(row, now=None):
    """Row 6a (help desk 4's rule of 24 Dec 2026): a question - a held film's card too - that he has not answered for CARD_ASK_DAYS days (0 = off). It closes by its own default (`aged`, `lapse`), one of HIS_ONLY comes again (`_afresh`). A card whose own time ended
    is closed by that clock, in its own words, as before."""
    d = S("CARD_ASK_DAYS", float); c = parse_iso(row.get("created")); k = row.get("kind"); t = parse_iso(row.get("expires_at"))
    return bool(d > 0 and c and not (t and (now or now_utc()) >= t) and klass(k) in (HOLD, CARD) and k not in (*AGE_KINDS, *PROTECTIVE) and (now or now_utc()) - c > dt.timedelta(days=d))

def _afresh(row, now):
    """Row 6a: the one card of HIS_ONLY again, on its own row (its old buttons still work): new day, said again as the first time."""
    put = {"created": iso(now), "status": "OPEN", "delivered_at": ""}; store().update("Owner_Actions", "id", row["id"], put)
    log(f"{row['id']} ({row.get('kind')}): not answered for {S('CARD_ASK_DAYS', float):g} days and only he can decide it: the same card comes again")
    if row.get("tier") == "now": _deliver_now(dict(row, **put))

def when(s):
    """MEND3 M6/M7: a time on record as a UTC datetime, or None - "...Z" with or without fractions, "+00:00" or no zone (UTC, as the Sheet keeps it)."""
    t = parse_iso(str(s or "").strip())
    if t is None and str(s or "").strip():
        try: t = dt.datetime.fromisoformat(str(s).strip().replace("Z", "+00:00"))
        except ValueError: return None
    return t if t is None or t.tzinfo else t.replace(tzinfo=dt.timezone.utc)

def too_old(row, now=None, keys=("created",)):
    """MEND3 M6 (the desk's ruling, 13 Dec 2026): is this row older than CARD_OLD_DAYS days (0 = off), by the first of `keys` that reads as a time
    (a card: "created"; a Short: "made", then "ts")? What is that old is never re-asked, posted, approved or merged by a sweep or a default; a row
    with no readable time is never called old by a guess."""
    d = S("CARD_OLD_DAYS", float); c = next((t for t in (when((row or {}).get(k)) for k in keys) if t), None)
    return bool(d > 0 and c and (now or now_utc()) - c > dt.timedelta(days=d))

PROTECTIVE = {"risk_gone"}      # MEND3 M2 (the desk's ruling, 13 Dec 2026; Duet R4): a protective default (the uploads close for a video gone from YouTube: reversible - an upload after
#                                a real take-down is not) is never lapsed, renewed or hidden by the stale filter; late, it RUNS at the first tick, as before DASH1 (the lock alarm says so, with its undo tap)

OLD_KIND = "old_private"      # REST W4 (the desk's design, 13 Dec 2026): a video a sweep or the HD gate passes over for its age (M6, M7) - ONE row, asked once; neither in DEFAULTS nor PROTECTIVE
OLD_PUBLISH, OLD_KEEP = "OLDVID PUBLISH", "OLDVID KEEP"

def old_hold(row, ref, now=None, keys=("created",), what="video"):
    """REST W4: is the video `ref` (a film's episode id, a special's id, a Short's YouTube id) passed over because `row` is older than CARD_OLD_DAYS
    (`too_old`) and his "Publish it" has not waived that for it? Passed over: he is asked once (`old_ask`). After his "Publish it" the caller sends it
    down its own checked path, the same as a fresh one - the tap itself publishes nothing."""
    if not too_old(row, now, keys) or old_waived(ref): return False
    old_ask(ref, what); return True

def old_waived(ref):
    """REST W4: did he tap "Publish it" on the one row about this video?"""
    return any(r.get("kind") == OLD_KIND and r.get("episode_id") == str(ref) and r.get("status") == "ANSWERED" and str(r.get("answer") or "").upper().startswith(OLD_PUBLISH)
               for r in store().rows("Owner_Actions"))

def old_ask(ref, what="video"):
    """REST W4: ONE row a video, whatever became of it (key old_private|<ref>): which video, that it is kept private, Publish it / Leave it private.
    No tap: it stays private and the row leaves by itself after CARD_OLD_DAYS (item 638). Never raises; the row id or ""."""
    key = f"{OLD_KIND}|{ref}"
    try:
        if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return ""
        d = S("CARD_OLD_DAYS", float); vid = title_of(ref, start=True)
        txt = (f"{vid} was made more than {d:g} days ago, so it was not published by itself: it is kept private. "
               f"Publish it: it goes through the same checks as a new {what} and goes up only if they pass. Leave it private: it stays private.")
        return send(OLD_KIND, txt, [("Publish it", f"{OLD_PUBLISH} {ref}"), ("Leave it private", f"{OLD_KEEP} {ref}")], episode=str(ref), tier="week",
                    default="it stays private", expires_h=d * 24, dedupe_key=key)
    except Exception as e: log(f"the old {what} {ref} kept private was not told: {scrub(e)[:120]}", "WARN"); return ""

def _old_answer(row, choice):
    if str(choice).upper().startswith(OLD_PUBLISH): return "it goes through its checks at the next run and goes up only if they pass."
    return "it stays private."
register(OLD_KIND, on_answer=_old_answer)

def renewable(row, now=None):
    """DASH1 L (the desk's rule, 13 Dec 2026): a row whose deadline ended more than CARD_LAPSE_H hours ago (a pause, an outage) but whose card is younger
    than CARD_OLD_DAYS days, of a kind whose silence does something (a default handler): what it is about is current - a checked video of the running
    pipeline is never lost to an outage - so the next tick gives the same card a fresh window (its own length) instead of closing it. Older: it lapses."""
    _ensure_handlers()
    d = S("CARD_OLD_DAYS", float); c = parse_iso(row.get("created")); t = parse_iso(row.get("expires_at")); h = S("CARD_LAPSE_H", float)
    late = bool(h > 0 and c and t and row.get("kind") in DEFAULTS and row.get("kind") not in PROTECTIVE and not aged(row, now) and (now or now_utc()) - t > dt.timedelta(hours=h))
    return late and d > 0 and (now or now_utc()) - c <= dt.timedelta(days=d)

def renew(row, now=None):
    """DASH1 L: the card of `renewable` gets its window again from now (expires - created, at least one hour); nothing runs, nothing is closed."""
    now = now or now_utc(); c = parse_iso(row.get("created")); t = parse_iso(row.get("expires_at"))
    w = max(dt.timedelta(hours=1), (t - c) if c and t and t > c else dt.timedelta(hours=24))
    store().update("Owner_Actions", "id", row["id"], {"expires_at": (now + w).strftime("%Y-%m-%dT%H:%M:%SZ")})
    why = f"it is younger than {S('CARD_OLD_DAYS', float):g} days"
    log(f"{row['id']} ({row.get('kind')}): its time ended while the pipeline was not running; {why}, so it waits a fresh window")

def lapse_words(row, now=None):
    """DASH1: the answer a LAPSED row keeps - what happened, in his words."""
    if not aged(row, now) and (stale(row, now) or not too_old(row, now)): return LAPSE_WORDS      # MEND3 M5: a card lapsed by its age alone (M1) is told so
    if unanswered(row, now) and row.get("default_action") and row.get("kind") not in DEFAULTS: return f"closed after {S('CARD_ASK_DAYS', float):g} days: {row['default_action']}"
    d = S("CARD_ASK_DAYS" if unanswered(row, now) else "CARD_OLD_DAYS", float)
    if row.get("kind") == "strategy": return f"closed after {d:g} days: the decision stays in force"
    return f"closed after {d:g} days with nothing done"

def overdue(row, now=None):
    """DASH1 L (4): is this row's deadline past? Its default runs at the next tick (or it lapses): both screens offer it no live tap and never say "in now"."""
    t = parse_iso(row.get("expires_at")); return bool(t and (now or now_utc()) >= t)

def tap_gone(row, now=None):
    """REST W3: does an open row past its deadline show no live tap? Yes (`overdue`), except a protective row (PROTECTIVE): his tap on it always runs
    (`answer`), so both screens keep its taps while it is open, beside the words of what happens with no tap."""
    return overdue(row, now) and row.get("kind") not in PROTECTIVE

def overdue_words(row, now=None):
    """DASH1 L (4): what an open row past its deadline does, in his words - the line both screens show in place of its taps.
    MEND3 M4 (Duet R9): the handlers are registered first (a paused tick's dash.publish had DEFAULTS empty) and the words follow the rules as they
    will stand at the check they speak of: a protective default runs (M2); a kind whose silence acts runs, waits a fresh window or closes by the
    card's age then (CARD_LAPSE_H, CARD_OLD_DAYS: M1); any other kind runs by CARD_LAPSE_H alone."""
    from whatifs.manage import paused
    _ensure_handlers()
    now = now or now_utc(); t = parse_iso(row.get("expires_at")); d = str(row.get("default_action") or "it closes").strip().rstrip(".")
    if not t: return ""
    h = S("CARD_LAPSE_H", float); k = row.get("kind"); shut = "it closes with nothing done"; again = "it waits for you again for as long as it did at first"
    acts = k in DEFAULTS and k not in PROTECTIVE; dd = S("CARD_OLD_DAYS", float); c = parse_iso(row.get("created"))
    old_at = c + dt.timedelta(days=dd) if acts and dd > 0 and c else None                    # after this moment the card's default never runs (M1)
    if not paused():
        if k in PROTECTIVE or not stale(row, now): return f"Its time ended {his_time(t)}: " + (shut if acts and too_old(row, now) else d) + " at the next check."
        return f"Its time ended {his_time(t)}: " + (again if renewable(row, now) else shut) + " at the next check."
    if h <= 0 or k in PROTECTIVE:
        return f"Its time ended {his_time(t)}, while paused: " + (f"if you resume by {his_time(old_at)}, {d} at the first check; later {shut}." if old_at and now <= old_at
                                                                   else f"{shut} at the first check after the pause." if old_at else f"{d} at the first check after the pause.")
    by = min(t + dt.timedelta(hours=h), old_at) if old_at else t + dt.timedelta(hours=h)
    renew_by = old_at if acts and old_at and old_at > by else None                            # renewable: a card no older than CARD_OLD_DAYS when he resumes
    head = f"Its time ended {his_time(t)}, while paused: "
    if now <= by: return head + f"if you resume by {his_time(by)}, {d} at the first check; " + (f"if you resume by {his_time(renew_by)}, {again}; later {shut}." if renew_by else f"later {shut}.")
    if renew_by and now <= renew_by: return head + f"if you resume by {his_time(renew_by)}, {again}; later {shut}."
    return head + f"{shut} at the first check after the pause."

def lapse(rows, now=None, tell=True):
    """DASH1 L: close `rows` as LAPSED - their default handler does NOT run (nothing posted, merged or changed) and nothing is deleted: the row keeps its
    kind, text and episode, the made video and the branch stay where they are. `tell`: ONE closed row "Old items closed" (both screens show it 48 hours as
    a row closed by itself, the digest lists it once, then it leaves) - never a flood. Never raises; returns how many were closed."""
    now = now or now_utc(); n = asked = 0
    for r in rows:
        try:
            store().update("Owner_Actions", "id", r["id"], {"status": LAPSED, "answered_at": iso(now), "answer": lapse_words(r, now)[:120], "channel": "lapse"}); n += 1
            if unanswered(r, now): asked += 1; log(f"{r['id']} ({r.get('kind')}): no answer, {lapse_words(r, now)}")
        except Exception as e: log(f"the stale row {r.get('id')} was not closed: {scrub(e)[:120]}", "WARN")
    if n > asked: log(f"{n - asked} owner row(s) whose time ended more than {S('CARD_LAPSE_H', float):g} hours ago closed as {LAPSED}: no default ran")
    if n and tell:
        from whatifs.manage import paused
        late = any(not aged(r, now) and stale(r, now) for r in rows)    # DASH1 B2: a row closed by age alone was not "from before the pause" (MEND3: nor one of M1)
        ends = sorted(t for t in (parse_iso(r.get("expires_at")) for r in rows if not aged(r, now) and stale(r, now)) if t)
        a, b = (ends[0].astimezone(IST), ends[-1].astimezone(IST)) if ends else (None, None)      # REST W5: the days his answers were due, in his dates
        span = ("" if not ends else f"on {a.day} {a:%b}" if a.date() == b.date() else f"{a.day}-{b.day} {b:%b}" if (a.year, a.month) == (b.year, b.month)
                else f"{a.day} {a:%b}-{b.day} {b:%b}")                                  # short: the line stays whole in the dashboard's 90-character title
        when = "from before the pause" if paused() else (f"due {span}" if span else "whose time had long passed")      # MEND3 M5 (b): "the pause" only while it stands
        txt = (f"{n} old item{'s' if n != 1 else ''} {when if late else 'open more than ' + format(S('CARD_OLD_DAYS', float), 'g') + ' days'} "
               f"{'were' if n != 1 else 'was'} closed. Nothing was posted, merged or changed.")
        try:
            store().append("Owner_Actions", [{"id": _new_id(), "created": iso(now), "tier": "week", "kind": "lapsed", "episode_id": "", "text": txt, "buttons": "[]",
                                              "default_action": "", "expires_at": "", "status": "ANSWERED", "answered_at": iso(now), "answer": f"{SELF_CLOSED}: nothing was needed",
                                              "channel": "self", "delivered_at": "", "dedupe_key": f"lapsed|{iso(now)}", "urgent": ""}])
        except Exception as e: log(f"the line about the closed old items was not written: {scrub(e)[:120]}", "WARN")
    return n

def tap_words(row):
    """DASH1 B1 (his word of 13 Dec 2026: taps "like candies which may change things i may not know about"): one plain line saying what each tap of
    an idea, a stuck item or a decision changes, what it costs and what no tap means - read from the cells; "" for any other kind (its own text says it)."""
    if not S("DASH_TIDY_ON", bool): return ""
    try: btns = [(str(l), str(v).strip().upper()) for l, v in json.loads(row.get("buttons") or "[]")]
    except Exception: return ""
    lab = lambda verb, d: next((l for l, v in btns if v.startswith(verb)), d)
    k = row.get("kind"); verbs = {v.split(" ")[0] for _l, v in btns}
    if k == "idea" and "BUILD" in verbs:
        try:
            from whatifs.builds import est_inr
            est = f"about Rs {est_inr():,.0f}, "
        except Exception: est = ""
        return (f"{lab('BUILD', 'Build it')}: the pipeline writes this change ({est}at most Rs {S('BUILD_MAX_USD', float) * S('USD_INR', float):,.0f}, from the month's "
                f"build money) and it comes back to you as a card with Merge and Reject" + (": a small change goes in by itself 24 hours after its checks pass unless you tap Reject; "      # MEND3 M9 (a): builds.py 453
                "a larger one waits for your Merge." if S("AUTO_MERGE_TWEAKS_ON", bool) else " before it goes in.") + f" {lab('PARK', 'Park')}: nothing is built; your words stay on record.")
    if k == "org_stuck" and {"KEEP", "DROP"} <= verbs:
        return (f"{lab('KEEP', 'Keep pushing')}: one more window for it (a Short that never went up is sent once more) and you are told again if it is still stuck; "
                f"the tap itself costs nothing. {lab('DROP', 'Drop it')}: it is closed as your decision. No tap: nothing happens until you tap.")
    if k == "risk_gone" and "RISK" in verbs:                                             # DASH1 L: a renewed late one says when it was found
        return (f"Found {his_time(parse_iso(row.get('created')))}. {lab('RISK MINE', 'I deleted it')}: the uploads stay open. "
                f"{lab('RISK CLOSE', 'Close the uploads now')}: no video goes up until you open them again; it costs nothing.") if parse_iso(row.get("created")) else ""
    if k == "strategy" and "STRATEGY" in verbs:
        return (f"{lab('STRATEGY UNDO', 'Undo')}: this decision, and any later one on the same setting, is taken back and no rule moves that setting for "
                f"{S('STRATEGY_UNDO_FREEZE_DAYS', int)} days; it costs nothing. No tap: it stays.")
    return ""

def _on():
    return S("TWO_SCREENS_ON", bool)

def _india_day(): return now_utc().astimezone(IST).date().isoformat()

def his_time(t, day=True):
    """JOIN3 P3 (his item 638): a clock time as he reads it - India's time (IST: the zone his quiet hours, digest and day run on; no cell names
    another), short and human, no zone letters: "Mon 14 Dec, 5:49 pm" (day=False: "5:49 pm"). `t`: an aware datetime, one with no zone (UTC,
    as the Sheet keeps it) or an ISO time ("...Z"); what cannot be read is shown as it came."""
    x = t if isinstance(t, dt.datetime) else parse_iso(str(t or "").strip())
    if x is None:
        try: x = dt.datetime.fromisoformat(str(t or "").strip().replace("Z", "+00:00"))      # "...00.000Z", "2026-12-12 15:00"
        except ValueError: return str(t or "")
    x = (x if x.tzinfo else x.replace(tzinfo=dt.timezone.utc)).astimezone(IST)
    clock = f"{x.hour % 12 or 12}:{x:%M} {'am' if x.hour < 12 else 'pm'}"
    return f"{x:%a} {x.day} {x:%b}, {clock}" if day else clock

# NO HOUR WHILE PAUSED (24 Dec 2026): in a pause nothing goes public, so an hour at which a film would is untrue on every screen. YouTube's own schedule (a film "goes public by itself at ...") asks no pause: its hour stays
GOES_OUT = ("special_ready", "creative_review", "floor_eye", "prepublic")      # the cards whose silence lets a film go public
READY_KINDS = GOES_OUT + ("special_review",)      # Job 64 part 2: the cards that say a film is ready and wait for his tap before it goes out

def gone(row):
    """Job 64 part 2: why a ready card (READY_KINDS) no longer waits - its film is public, or it was dropped (killed, failed, refused: publicdoor.his_refusal); "" = it still waits.
    A film kept by its checks is no drop: his tap may still send it out. Never raises."""
    if row.get("kind") not in READY_KINDS or not str(row.get("episode_id") or "").strip(): return ""
    try:
        from whatifs import dash as DS, publicdoor as DOOR, settle as SET
        tab, r = SET._video(row["episode_id"])
        if not r: return ""
        out = (when(r.get("public_at")) or now_utc() + dt.timedelta(days=1)) <= now_utc() or str(r.get("status") or "").upper() in DS.PUBLIC_LONG if tab == "Episodes" else SET._public(tab, r)      # a long video's public_at may be a time still to come (hdgate)
        if out: return "the video is public"
        s = str(r.get("status") or "")
        return "the video was dropped" if s.upper().split(" (")[0] in (*SET.DEAD, "HELD_BY_OWNER") or DOOR.his_refusal(r.get("id") or r.get("episode_id"), s) else ""
    except Exception as e: log(f"a ready card's film was not looked up ({row.get('id')}): {scrub(e)[:100]}", "WARN"); return ""

def close_ready():
    """Every tick (Job 64 part 2): a ready card closes itself once its film is public or dropped (gone); nothing with SETTLE_ON FALSE, the switch of every self-close. Returns how many closed."""
    from whatifs import settle as SET
    n = 0
    if not S("SETTLE_ON", bool): return 0
    for r in open_rows():
        why = gone(r)
        if not why: continue
        try: store().update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": (SET.PREFIX + why)[:120], "channel": "self"}); n += 1
        except Exception as e: log(f"the ready card {r.get('id')} was not closed: {scrub(e)[:100]}", "WARN")
    return n
_OUT_AT = re.compile(r"\b([Gg]oes (?:public|live))(?:(?: at| on)(?: its slot,| the next free slot,)?)? [A-Z][a-z]{2} \d{1,2} [A-Z][a-z]{2}, \d{1,2}:\d\d [ap]m(?: \(India time\))?")

def no_hour(text):
    """`text` as it is true in a pause: "goes public <hour>" is "goes public after your Resume". Not paused: as it is."""
    from whatifs.manage import paused
    return _OUT_AT.sub(r"\1 after your Resume", str(text)) if paused() else str(text)

def deadline(row):
    """The moment a screen names beside what his silence does - none in a pause for a film's card. The row's own clock runs on: his Resume finds it as before."""
    from whatifs.manage import paused
    return "" if row.get("kind") in GOES_OUT and paused() else row.get("expires_at") or ""

def pause_words():
    """Each tick of a pause: the open cards from before it lose the hour they name."""
    for r in open_rows():
        t = no_hour(r.get("text") or "")
        if t != str(r.get("text") or ""): store().update("Owner_Actions", "id", r["id"], {"text": t})

def link(verb, aid):
    """The one-tap link of an owner action (v12 V4: public - the brief's Undo links use it)."""
    from urllib.parse import quote
    repo = env("GH_REPO")
    if not repo: return ""
    return f"https://github.com/{repo}/issues/new?title={quote(f'ACT {aid} {verb}')}&body={quote('Press Submit new issue. The robot records your answer.')}"


_SEQ = itertools.count(1)
def _new_id(): return "A" + now_utc().strftime("%Y%m%d%H%M%S%f") + f"{next(_SEQ) % 100:02d}"      # 22 digits: unique even within one microsecond


def in_quiet_hours(now=None):
    now = (now or now_utc()).astimezone(IST)
    try:
        a, b = str(S("QUIET_HOURS_IST") or "00:30-08:00").split("-")
        h1, m1 = [int(x) for x in a.split(":")]; h2, m2 = [int(x) for x in b.split(":")]
    except Exception: return False
    t = now.hour * 60 + now.minute; lo, hi = h1 * 60 + m1, h2 * 60 + m2
    return (lo <= t < hi) if lo <= hi else (t >= lo or t < hi)


def _sent_today(rows):
    d = now_utc().astimezone(IST).date()
    n = 0
    for r in rows:
        t = parse_iso(r.get("delivered_at")) if r.get("tier") == "now" else None
        if t and t.astimezone(IST).date() == d and not str(r.get("kind", "")).startswith("digest"): n += 1
    return n


def now_room():
    """v12 V1c: how many 'act now' places are left today (NOTIFY_NOW_MAX_PER_DAY minus the ones sent): an ask that can wait never takes the last one."""
    return S("NOTIFY_NOW_MAX_PER_DAY", int) - _sent_today(store().rows("Owner_Actions"))


def open_rows(tier=None):
    return [r for r in store().rows("Owner_Actions") if r.get("status") in ("OPEN", "QUEUED") and (tier is None or r.get("tier") == tier)]


def close_key(key, why, prefix=False):
    """FACE2 F5: the point that SAW a cause gone closes the open rows of its key (`prefix`: every key that starts with `key`), as manage.kill_check
    closes its own: status ANSWERED, answer "done: <why>". The morning message and both screens then stop showing it. Never raises; returns how many closed."""
    n = 0
    try:
        for r in open_rows():
            k = str(r.get("dedupe_key") or "")
            if k == key or (prefix and k.startswith(key)):
                store().update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": ("done: " + str(why))[:120]}); n += 1
    except Exception as e: log(f"the rows of {key} were not closed: {scrub(e)[:120]}", "WARN")
    return n


# ------------------------------------------------------------------ Job 64 part 3: one cause, one ask - asked once, reminded at most once a week, never twice in one day by two roads
REMIND_DAYS = 7                                    # a request about one cause that lapsed unanswered is put to him again at most this often
BILL_NEED = "look for your Google AI Pro credit"           # finance._month_needs' own words for the Google question on the month card (tests/test_job64_asks.py holds the two together)

def _bill(kind, buttons):
    """Is this a request about Google's bill - his free Google credit (claim it, does the bill show it)? The claim card, the proof card and a month card that asks it."""
    if kind in ("google_credit", "google_proof"): return True
    from whatifs.org import finance as FIN
    return kind == "month_card" and any(str(v) == FIN.PROOF_YES for _l, v in buttons)

CAUSES = {"google_bill": _bill}                    # one cause -> its test (kind, buttons); every kind found sent more than once for one cause is a line here (DUET/REPORT_JOB_64.md lists them)

def _his(r):
    """Did HE answer this row - a tap of one of its own buttons? A row closed by a newer one, by itself or by its default is no answer of his."""
    try: taps = [str(v) for _l, v in json.loads(r.get("buttons") or "[]")]
    except (TypeError, ValueError): taps = []
    return r.get("status") == "ANSWERED" and str(r.get("answer") or "") in taps

def _cause_says(kind, buttons):
    """(the cause, a reason to hold this send back or "" - "open:<its id>" for a request that stands): an open request about the same cause stands (asked once), one went out today (two roads, one day), or the last one lapsed without
    his answer less than REMIND_DAYS ago (a reminder at most once a week). His own answer ends a request: what follows it is a new question."""
    cause = next((c for c, test in CAUSES.items() if test(kind, buttons)), "")
    if not cause: return "", ""
    now = now_utc(); rows = []
    for r in store().rows("Owner_Actions"):
        try: same = CAUSES[cause](r.get("kind"), json.loads(r.get("buttons") or "[]"))
        except (TypeError, ValueError): same = CAUSES[cause](r.get("kind"), [])
        if same: rows.append(r)
    op = next((r for r in rows if r.get("status") in ("OPEN", "QUEUED")), None)
    if op: return cause, "open:" + str(op.get("id"))
    last = max(rows, key=lambda r: str(r.get("created") or ""), default=None); t = when(last.get("created")) if last else None
    if t and t.astimezone(IST).date() == now.astimezone(IST).date(): return cause, "one went out today"
    if t and not _his(last) and now - t < dt.timedelta(days=REMIND_DAYS): return cause, f"the last one lapsed less than {REMIND_DAYS} days ago"
    return cause, ""

def _bill_off(text):
    """The month card without its Google question (it is the last of its numbered needs), or "" when that question was all it asked."""
    m = re.match(r"^(\S+) needs (\d+) things? from you: (.*?)\. Do nothing", text); n = int(m.group(2)) if m else 0
    if n < 2 or not m.group(3).endswith(", " + BILL_NEED) or f" {n}. " not in text: return ""
    head = f"{m.group(1)} needs {n - 1} thing{'s' * (n > 2)} from you: {m.group(3)[:-len(', ' + BILL_NEED)]}. Do nothing"
    return head + text[m.end():text.rindex(f" {n}. ")]


def send(kind, text, buttons=(), episode=None, tier="week", default=None, expires_h=None, urgent=False, dedupe_key=None, mailed=False, hushed=False):
    """Create the owner action (and deliver it if its tier says so). Returns the row id, or the id of an identical open row.
    v12 B-OWNER: mailed=True = the caller has mailed it already (notify.mail): an alarm is then not mailed a second time. With TWO_SCREENS_ON a kind of
    the ALARM list is an incident (`_alarm`): it can never be muted, and a repeat is counted on it."""
    tier = tier if tier in TIERS else "week"
    if kind != "org_stuck" and kind in quiet_kinds():             # ROLES B2 (item 636): an organisation notice that needs no act of his is the desk's log line, never a message (cell ORG_QUIET_KINDS)
        log(f"for the desk, not sent to the owner ({kind}): {scrub(str(text))[:300]}", "WARN"); return ""
    if phone_on() and kind in TECH_KINDS:                         # JOB 4 (a): a technical note that needs no act of his never reaches him - the desk reads it in the log
        log(f"for the desk, not sent to the owner ({kind}): {scrub(str(text))[:300]}", "WARN"); return ""
    cause, held = _cause_says(kind, buttons)                     # Job 64 part 3: one cause, one ask
    if held and kind == "month_card":                             # the month card holds his other needs too: it goes without the Google question
        from whatifs.org import finance as FIN
        text, buttons = _bill_off(str(text)), [("All done", FIN.MONTH_DONE)]
        if not text: log(f"not sent: the month card asked only about Google's bill, and {held.split(':')[0]}", "WARN"); return ""
    elif held.startswith("open:"): return held[5:]                  # the request that stands is the answer, as an open row of the same key
    elif held: log(f"not sent: {kind} about {cause.replace('_', ' ')}: {held}", "WARN"); return ""
    if kind in READY_KINDS and episode and gone({"kind": kind, "episode_id": episode}) == "the video is public":      # Job 64 part 2: a public film is never announced as ready
        log(f"not sent: {kind} for {episode}, which is public already", "WARN"); return ""
    if kind in PAUSE_TELLS and not few_on(): by_github(kind)      # under the law of his messages it goes by WhatsApp, else by mail, and GitHub rings only where neither took it (unheard); job 97 (1): a balance, a key or a credit that ends and a stopped pipeline also ring through GitHub (once a day a kind)
    if _on() and klass(kind) == ALARM: return _alarm(kind, text, buttons, episode, default, expires_h, dedupe_key, mailed=mailed)
    quiet = klass(kind) != ALARM and kind not in PAUSE_TELLS and (not few_on() or klass(kind) == INFORM and kind not in TOLD_ONCE) and away()      # job 107 (1): he is away: the card is written (its default runs), on no road. Under the law of few messages no morning message names it, so only a plain note waits for Sunday; what needs him and a hit still come
    if _on(): buttons, default, expires_h, dedupe_key = _shape(kind, episode, buttons, default, expires_h, dedupe_key)
    st = store(); key = dedupe_key or f"{kind}|{episode or ''}"; text = no_hour(text)
    if _on() and kind == "ypp_tier":                              # v12 B-OWNER (R7's round 2): the tier is told ONCE - any row with its key, open or closed, stands
        for r in st.rows("Owner_Actions"):
            if r.get("dedupe_key") == key: return r["id"]
    for r in open_rows():
        if r.get("dedupe_key") == key: return r["id"]
    if few_on() and klass(kind) == INFORM and not hushed and road({"kind": kind, "text": text, "dedupe_key": key}) != BOARD: tier = "now"      # the law: a note that is worth a message goes at once - no list carries a note
    aid = _new_id(); exp = (now_utc() + dt.timedelta(hours=float(expires_h))).strftime("%Y-%m-%dT%H:%M:%SZ") if expires_h else ""
    row = {"id": aid, "created": iso(), "tier": tier, "kind": str(kind)[:40], "episode_id": episode or "", "text": str(text)[:1500],
           "buttons": json.dumps([[str(l)[:30], str(v)[:120]] for l, v in buttons]), "default_action": default or "", "expires_at": exp,
           "status": "OPEN", "answered_at": "", "answer": "", "channel": AWAY_ROAD if quiet else "", "delivered_at": "", "dedupe_key": key, "urgent": "TRUE" if urgent else ""}
    old = _said_row(kind, key, episode)
    if old: aid = row["id"] = _again(old, row, fresh=not hushed)      # CARDS 5: one matter = one row, updated in place
    else: st.append("Owner_Actions", [row])
    if quiet: return aid      # job 107 (1): no mail, no push, no dashboard publish of its own; the day's one message names it
    lately = few_on() and old and (t := when(old.get("delivered_at"))) and now_utc() - t < dt.timedelta(days=SAID_DAYS)      # the law: the same matter is not said again within the week - the Sunday message names it
    if tier == "now" and not lately and (not own(row) or kind in TOLD_ONCE and not old): _deliver_now(row)          # CARDS 4: what the pipeline decides itself is never a push, never a mail of its own - but a hit is told, once
    if env("CF_KV_TOKEN") and (needs([row]) or cards_on() and optional(row)):      # finish-7dec 11 (02 item 596): a row that asks him is on his dashboard in the run that wrote it - an optional tap of his too (G2: a new Short's Good and Don't publish waited for the next tick)
        _ASKED.append(aid)
        if not DEFER[0]: show()
    return aid


# ------------------------------------------------------------------ job 107 (1): alone for months without a flood of cards
AWAY_DAYS = 3                      # no card answered for so many days: he is away
AWAY_ROAD = "away"                 # the channel of a card written while he is away: on no road (its default still runs), named in the day's message

def _asks(r):
    try: return bool(json.loads(r.get("buttons") or "[]"))
    except ValueError: return False

def away(now=None, rows=None):
    """Job 107 (1): has a card that asks waited AWAY_DAYS days with no answer of his since (a tap or a typed answer; what closed by itself is none)? Alarms never wait for this."""
    now = now or now_utc(); rows = store().rows("Owner_Actions") if rows is None else rows
    his = [t for r in rows if r.get("status") == "ANSWERED" and str(r.get("channel") or "") not in ("", "self") and (t := parse_iso(r.get("answered_at")))]
    last = max(his, default=None)
    first = min((t for r in rows if _asks(r) and (t := parse_iso(r.get("created"))) and (last is None or t > last)), default=None)
    return bool(first) and now - first >= dt.timedelta(days=AWAY_DAYS)

def _first_line(r):
    if r.get("kind") in DASH_PRIVATE: return name(r.get("kind"))
    t = " ".join(str(r.get("text") or "").split()); return (re.split(r"(?<=[.!?])\s", t, maxsplit=1)[0] or name(r.get("kind")))[:140]

def away_text(now=None):
    """Job 107 (1): while he is away, the day's three most useful lines - what went up, what was learned, what waits - for the ONE message of the day (the morning
    message, digests._send_new, which stays one a day); "" while he answers. The cards written meanwhile went on no road (AWAY_ROAD) and wait on his dashboard."""
    now = now or now_utc(); rows = store().rows("Owner_Actions")
    if not away(now, rows): return ""
    day = now - dt.timedelta(hours=24); new = [r for r in rows if r.get("channel") == AWAY_ROAD and (parse_iso(r.get("created")) or now) > day]
    up = next((r for r in reversed(new) if group(r.get("kind")) == "posted"), None); learned = next((r for r in reversed(new) if group(r.get("kind")) == "learned"), None)
    waits = sum(1 for r in open_rows() if _asks(r))
    lines = [f"Went up: {_first_line(up)}" if up else "Nothing new went up.", f"Learned: {_first_line(learned)}" if learned else "",
             f"Waiting for you: {waits} question(s); each goes by its default if you do nothing."]
    return f"No card was answered for {AWAY_DAYS} days or more, so this is the one message of the day; alarms still come at once. " + " ".join(x for x in lines if x)


_ASKED = []          # finish-7dec 11: ids of rows that ask him, written in this process since the dashboard was last published from here
DEFER = [False]      # True while the tick runs: it publishes the snapshot itself, and `show` once more when it returns (cli tick) - never once a card

def show():
    """finish-7dec 11 (02 item 596): the dashboard's snapshot published now when a row that asks him (`needs`) was written since the last call - the
    card is on his dashboard in the run that made it, not at the next tick. Its own try: a publish that fails never fails the job (WARN; the next
    tick publishes). True when Cloudflare took it."""
    if not _ASKED: return False
    del _ASKED[:]
    try:
        from whatifs import dash as DS
        return bool(DS.publish())
    except Exception as e: log(f"the dashboard was not updated after a card that asks - the next tick shows it: {scrub(e)[:120]}", "WARN"); return False


def said_key(kind, thing, value):
    """FINISHED BY FABLE (CA2-3; R1-99 (2)): the key of a message that says what was just done to ONE thing (a mode, a pick, a repaired file). The same
    words as the NEWEST open row of this kind and thing reuse its key (one row: `send` returns it); other words get a new key - a new row, now the
    newest. So A, B, A on one day are three rows and the newest says A; A, A is one. With the switch off: None (the call of today)."""
    value = str(value).replace("|", "/")                              # FINISHED BY FABLE (CA3-9; the Fable consult): a value holding "|" is never read as another value's key
    if not _on(): return None
    pre = f"{kind}|{thing}|"; mine = [r for r in open_rows() if str(r.get("dedupe_key") or "").startswith(pre)]
    last = mine[-1] if mine else None      # v12 B-OWNER (R1-224): the newest is the last row written - two ids of one clock tick are ordered only by a counter that wraps 99 -> 00
    if last and str(last["dedupe_key"]).startswith(f"{pre}{value}|"): return last["dedupe_key"]
    n = 1 + sum(1 for r in store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(f"{pre}{value}|"))
    return f"{pre}{value}|{n}"


def _shape(kind, episode, buttons, default, expires_h, dedupe_key):
    """v12 B-OWNER (switch TWO_SCREENS_ON): what the register says a row of this kind must carry, each only where its caller gave none.
    A HOLD without a button gets ("Done", "OK") - his tap closes it; an inform row outside STANDING_KINDS closes by itself after INFORM_KEEP_H hours
    and its key holds the India date (a second one on another day is a new row, never swallowed); a CARD with buttons and no default or no expiry is
    stored with CARD_FALLBACK and 72 hours, an error is logged and one `card_rule` row a kind a day names it (nothing he is sent may be lost). A HOLD carries no expiry, whatever its caller gave: it never closes by time."""
    buttons = list(buttons or ()); k = klass(kind)
    if k == HOLD and not buttons: buttons = [("Done", "OK")]
    if k == HOLD and kind != "org_lever": expires_h = None                              # v12 B-OWNER (DQ-CR1): a hold never closes by time - its row stays OPEN until his tap, or until contract.hold_sweep finds the video no longer held
    if kind in WAITS: expires_h = None                              # FINISHED BY FABLE (CA2-12): a card for a thing still open never closes by time, whatever its caller gave
    if k == CARD and not buttons and kind not in WAITS and not expires_h: expires_h = INFORM_KEEP_H      # FACE2 F8: a card with no answer to give closes as an inform row does, never stays for ever
    if k == INFORM and kind not in STANDING_KINDS:
        if expires_h is None: expires_h = INFORM_KEEP_H
        if dedupe_key is None: dedupe_key = f"{kind}|{episode or ''}|{_india_day()}"
    if k == CARD and buttons and kind not in STANDING_KINDS and (not default or (not expires_h and kind not in WAITS)):
        log(f"a card of kind {kind} was sent without a default or an expiry: stored with the fallback default and 72 hours", "ERROR")
        default = default or CARD_FALLBACK; expires_h = None if kind in WAITS else (expires_h or 72)      # FINISHED BY FABLE (CA3-9): a card with no clock keeps none, even sent without a default
        try: send("card_rule", f"A message of kind '{kind}' was sent without a default or an expiry. It was given '{CARD_FALLBACK}' and 72 hours.",
                  tier="week", dedupe_key=f"card_rule|{kind}|{_india_day()}")
        except Exception as e: log(f"the card rule's report was not written: {scrub(e)[:120]}", "WARN")
    return buttons, default, expires_h, dedupe_key


_LINK = re.compile(r"<a\s[^>]*href=['\"](https://[^'\"\s<>?#]+)['\"][^>]*>(.*?)</a>", re.I | re.S)      # an https address with no query and no fragment: a one-tap, signed or keyed link never reaches a row

def whole(text, n):
    """R1-55: `text` cut at `n` characters - exactly `text[:n]`, unless the cut would fall inside an https address: then the text ends before that
    address (an address is whole or it is not there; never half of one)."""
    text = str(text); s = text.rfind("https://", 0, n + 7)
    if len(text) > n and s >= 0 and s + len(re.match(r"\S+", text[s:]).group(0)) > n: return text[:s].rstrip()
    return text[:n]

_BREAK = re.compile(r"<br\s*/?>|</(?:p|div|li|tr|h[1-6]|ul|ol|table)\s*>", re.I)      # TOOLS PART B W1: the tags that end a line

def lines_of(text):
    """TOOLS PART B W1/W13: a text or a mail's html as its plain lines - a line break, <br> and the end of a paragraph, a list item or a table row end
    a line (a tag that ends a line never glues two words: "Late?Uploaded" was one); every other tag goes; the spaces of a line run together; no
    empty line. `core._plain` stays the one plain line of each."""
    t = _BREAK.sub("\n", str(text or "")).replace("\r", "\n")
    return [x for x in (" ".join(_plain(p).split()) for p in t.split("\n")) if x]

def one_line(text):
    """TOOLS PART B W1: the lines as ONE line, for a place that takes no line break (a template's parameter, an e-mail subject): a line that does not
    end in its own stop ends in " -", so no two lines run together."""
    ls = lines_of(text)
    return " ".join(x if k == len(ls) - 1 or x.rstrip("\"')")[-1:] in ".!?:;" else x + " -" for k, x in enumerate(ls))

def subject(text, n=70):
    """finish-7dec 12 (02 item 596): an e-mail subject from a row's words, at most `n` characters: the whole sentences that fit; when the first one
    alone is longer, its whole words that fit and "..." - never a cut inside a word (the cut at 70 made "If you do nothing" read "If you do not": the
    opposite of the card)."""
    t = " ".join(one_line(text).split())
    if len(t) <= n: return t
    ends = [m.end() for m in re.finditer(r"[.!?](?=\s)", t) if m.end() <= n]
    if ends: return t[:ends[-1]]
    return t[:n - 3].rsplit(" ", 1)[0].rstrip(" ,;:-") + "..."

def _screen_text(subject, html, buttons=()):
    """R1-52 (4), inside PART 2 (item 149: the screens are the road, the mail the copy): a mail's words as its row shows them. A link he must follow is
    written out as the memo writes one in a row - "<the link's words>: <address>" - before the tags go: only https, never an address with a query or a
    fragment, and never in a row that carries a button that asks (there the button is the road). The cut at 1,500 characters never leaves half an
    address. `core._plain` stays the one definition of a plain line. TOOLS PART B W1/W13: the mail's lines stay lines (`lines_of`)."""
    body = str(html)
    if not asks({"buttons": json.dumps([[str(l), str(v)] for l, v in (buttons or ())])}):
        body = _LINK.sub(lambda m: m.group(2) if _plain(m.group(2)) == m.group(1) else f"{m.group(2)}: {m.group(1)}", body)
    return whole("\n".join(lines_of(str(subject) + ". " + body)), 1500)


def mail(kind, subject, html, level="essential", screens=True, buttons=(), episode=None, default=None, expires_h=None, dedupe_key=None, text=None):
    """v12 B-OWNER (ONE ROAD, item 149): every mail to him goes through here - e-mail is only the copy. TWO_SCREENS_ON FALSE = the call of today, word
    for word. TRUE = the e-mail goes exactly as today (his storage); then, when `screens`, the same message is a row of its kind (`send`), so WhatsApp
    and the dashboard carry it (screens=False: the screens carry it already through another row). `text` = the row's own words where the mail holds
    what no screen may show (a script, an unreleased premise: rows 32 and 38 of PART 2's table). Returns the row id, or the mail's own result.
    R22 (10): THE ROW DOES NOT HANG ON ITS COPY - with the switch on an e-mail that raises is logged and the row is sent all the same (mailed=False, so an
    alarm's own "URGENT" mail is still tried); with screens=False a raise returns False. With the switch off the call is today's, raising as today."""
    from whatifs import publish as PUB                     # looked up on the module at call time: the older tests replace PUB.email
    if not _on(): return PUB.email(subject, html, kind=level)
    was = _incident(kind, dedupe_key, now_utc()) if kind in STANDS and screens else None
    if was and not hushed(was) and not _owed(was, now_utc()): return send(kind, text or _screen_text(subject, html, buttons), buttons, episode, default=default, expires_h=expires_h, dedupe_key=dedupe_key, mailed=True)      # the same stop: counted, mailed only when it is said again
    if few_on():
        like = {"kind": kind, "text": text or html, "buttons": json.dumps([list(b) for b in buttons]), "dedupe_key": dedupe_key or f"{kind}|{episode or ''}", "tier": "now"}; r = road(like)
        if kind == "phone_lost": return PUB.email(subject, html, kind=level)      # WhatsApp itself is what was lost
        if not screens: return _its_card(kind, dedupe_key, episode, lambda: PUB.email(subject, html, kind=level)) if r != BOARD else True
        said = lambda tier, **kw: send(kind, text or _screen_text(subject, html, buttons), buttons, episode, tier=tier, default=default, expires_h=expires_h, dedupe_key=dedupe_key, **kw)
        if r == BOARD: return said("week", hushed=True)
        if r == ONE or klass(kind) != ALARM or (stand(like) or [0] * 5)[4]: return said("now")      # one road; or a stop that mostly heals by itself within a day, said when it does not
    if own({"kind": kind, "text": text or html, "buttons": json.dumps([list(b) for b in buttons]), "dedupe_key": dedupe_key}):      # CARDS 4: no mail of its own; its row is on the dashboard
        return send(kind, text or _screen_text(subject, html, buttons), buttons, episode, tier="week", default=default, expires_h=expires_h, dedupe_key=dedupe_key) if screens else False
    said = _said_row(kind, dedupe_key, episode) if matter(dedupe_key) != str(dedupe_key or "") else None; t0 = when((said or {}).get("created"))      # CARDS 5: a mail that is sent by the day (the top-up reminder)
    if screens and t0 and now_utc() - t0 < dt.timedelta(days=AGAIN_DAYS) - dt.timedelta(hours=2):      # he was told in the last three days: the row says today's words, no mail (two hours of play: a daily job never starts at the same second)
        return send(kind, text or _screen_text(subject, html, buttons), buttons, episode, tier="week", default=default, expires_h=expires_h, dedupe_key=dedupe_key, hushed=True)
    went = False                                           # FINISHED BY FABLE (CA3-14, R1-105): "mailed" = the mail WENT - PUB.email answering False (Gmail >= 400, no OPERATOR_EMAIL) is not mailed
    try: sent = PUB.email(subject, html, kind=level); went = bool(sent)
    except Exception:                                      # R22 (10): the copy failed; the row is sent all the same
        log(f"the e-mail copy failed: {subject}", "WARN"); sent, went = False, False
    if not screens: return sent
    return send(kind, text or _screen_text(subject, html, buttons), buttons, episode, tier="week", default=default, expires_h=expires_h, dedupe_key=dedupe_key, mailed=went)


def _its_card(kind, key, episode, post):
    """The law: a mail whose matter stands on a card already (screens=False) tells him by that card's road - nothing when the card was told (a key's end is told at each of its dates), the mail itself when there is no card."""
    rows = [r for r in open_rows() if r.get("kind") == kind and (not key or r.get("dedupe_key") == key) and (not episode or r.get("episode_id") == episode)]
    if not rows: return post()
    r = max(rows, key=lambda r: str(r.get("created") or ""))
    return bool(r.get("delivered_at") and kind != "meta_key_renewal" or _deliver_now(dict(r, tier="now")) or r.get("status") == "QUEUED")


# ------------------------------------------------------------------ v12 B-OWNER (PART 3, item 180): ALARMS CAN NEVER BE MUTED
def _alarm(kind, text, buttons, episode, default, expires_h, key, mailed=False, now=None):
    """An alarm is an INCIDENT (the switch TWO_SCREENS_ON). An OPEN incident with this key: the firing is COUNTED on it (count, last_at, last_text) and
    pushed again only when `_owed` says so (after three days, then once a week), the count in its first words - never a second alarm, never dropped. No open
    incident: a row of tier "now", urgent, count 1 (a "Seen" button when the caller gave none), then AT ONCE, each in its own try: the mail (unless
    `mailed`), the WhatsApp push, the dashboard's snapshot. WHAT MOSTLY HEALS BY ITSELF WITHIN A DAY (STAND) is a row of tier "week" first: the dashboard only; `alarm_retry` says it when it still stands after a day. It reads NO quiet hours, NO daily cap, NO WhatsApp money cap, NO lever, NO Palace item
    and calls no model. `delivered_at` is stamped by the first push that returned a message id; where WhatsApp is not set up (outside fake mode)
    nothing is retried and it is stamped when the mail went (R17 ADDS (F)). Returns the incident's id."""
    from whatifs import wa as WA
    now = now or now_utc(); st = store(); key = key or f"{kind}|{episode or ''}"; s = stand({"kind": kind, "dedupe_key": key, "text": text}) or ("", "", "", False, False)
    if few_on() and road({"kind": kind, "dedupe_key": key, "text": text, "tier": "now"}) == BOARD: s = (*s[:4], True)      # the law: it stands on the dashboard only
    r = _incident(kind, key, now)
    if r:
        n = count_in(r.get("count"), 1) + 1; put = {"count": n, "last_at": iso(now), "last_text": str(text)[:300]}
        if hushed(r) and not s[4]:                                    # it was silent, now it refuses: said at once
            r = dict(r, **put, text=str(text)[:1500]); _first_word(r, now); return r["id"]
        owed = not hushed(r) and _owed(r, now)
        if owed and r.get("status") == "ANSWERED": put.update(status="OPEN", answered_at="", answer="", channel="")      # he has seen it and it still lasts: the reminder, on the same card
        try: st.update("Owner_Actions", "id", r["id"], put)      # a repeat is counted, never dropped
        except Exception as e: log(f"the {kind} alarm's count was not written - it is still told: {scrub(e)[:120]}", "WARN")      # FINISHED BY FABLE (CA3-15, R1-105): a Sheet error never stops an alarm
        if owed:
            since = (parse_iso(r.get("created")) or now).astimezone(IST)
            _tell(r, now, f"x{n} since {his_time(since)}: {str(text)[:1400]}")      # TOOLS PART B W7: his India clock words
        return r["id"]
    aid = _new_id(); exp = (now + dt.timedelta(hours=float(expires_h))).strftime("%Y-%m-%dT%H:%M:%SZ") if expires_h else ""
    btns = list(buttons or ()) or [("Seen", "SEEN")]
    row = {"id": aid, "created": iso(now), "tier": "week" if s[4] else "now", "kind": str(kind)[:40], "episode_id": episode or "", "text": str(text)[:1500],
           "buttons": json.dumps([[str(l)[:30], str(v)[:120]] for l, v in btns]), "default_action": default or s[2], "expires_at": exp,
           "status": "OPEN", "answered_at": "", "answer": "", "channel": "", "delivered_at": "", "dedupe_key": key, "urgent": "TRUE",
           "count": 1, "last_at": iso(now), "last_text": str(text)[:300]}
    try: st.append("Owner_Actions", [row])
    except Exception as e: log(f"the {kind} alarm's row was not written - its mail and push still go: {scrub(e)[:120]}", "WARN")      # FINISHED BY FABLE (CA3-15, R1-105): a Sheet error never stops the mail or the push
    if not s[4]: _first_word(row, now, mailed)
    try:
        from whatifs import dash as DS; DS.publish()                   # the dashboard's snapshot now, not at the tick's end
    except Exception as e: log(f"the alarm's dashboard snapshot failed: {scrub(e)[:120]}", "WARN")
    return aid


ALARM_REGROUP_H, ALARM_WEEK_H = 72, 168      # an alarm that lasts is said again once after so many hours, then once in so many (24 Dec 2026; it was every 24 hours: one stop came 10 to 23 times)
HEAL_H = 24                 # what mostly heals by itself is said only when it still stands after so many hours
STANDS = ("pipeline_stop", "org_watchdog")      # the alarms about a stop: his Seen on one holds for as long as the stop lasts

def hushed(row):
    """An open alarm that is not said yet: the dashboard shows it, no push, no mail and no brief does (STAND; tier "week" until it is said)."""
    return row.get("tier") == "week" and not row.get("delivered_at") and bool((stand(row) or [0] * 5)[4])

def _owed(row, at):
    """Is a reminder of this alarm due at `at`? ALARM_REGROUP_H, then ALARM_WEEK_H, counted from the push he was given (two hours of play: a daily job never starts at the same second)."""
    given, born = parse_iso(row.get("delivered_at")), parse_iso(row.get("created")); first = dt.timedelta(hours=ALARM_REGROUP_H)
    if not given or not at: return False
    return at - given >= (dt.timedelta(hours=ALARM_WEEK_H) if born and given - born >= first - dt.timedelta(hours=2) else first) - dt.timedelta(hours=2)

def _incident(kind, key, now):
    """The row this firing belongs to: the open one of its key; of a stop (STANDS) also the one he closed with Seen while it goes on being seen (fired in the last two days: every detector looks at least daily)."""
    rows = [r for r in store().rows("Owner_Actions") if r.get("dedupe_key") == key]
    r = next((r for r in rows if r.get("status") in ("OPEN", "QUEUED")), None)
    if r or not rows or kind not in STANDS: return r
    last = parse_iso(rows[-1].get("last_at")); return rows[-1] if rows[-1].get("answer") == "SEEN" and last and now - last <= dt.timedelta(days=2) else None

def _first_word(row, now, mailed=False):
    """The first time he hears of an alarm, each road in its own try: the mail (unless `mailed`), the WhatsApp push. A row that was only on the dashboard until now becomes one of tier "now"."""
    from whatifs import wa as WA
    st = store(); aid = row["id"]; went = bool(mailed)
    if row.get("tier") != "now":
        row = dict(row, tier="now"); st.update("Owner_Actions", "id", aid, {k: row.get(k) for k in ("tier", "text", "count", "last_at", "last_text")})
    one = few_on() and road(row) == ONE
    if one and not mailed and (WA.configured() or FAKE) and _tell(row, now): st.update("Owner_Actions", "id", aid, {"channel": "whatsapp"}); return      # the law: one road; the mail follows only when WhatsApp did not take it
    if not mailed:                                                     # R17 (5 c): an alarm that came through notify.mail is mailed once
        try:
            from whatifs import publish as PUB
            head = subject(row["text"])                                # finish-7dec 12: a whole sentence or whole words, never a cut inside one
            went = bool(PUB.email(head if head.upper().startswith("URGENT") else "URGENT: " + head, _email_body(row)))      # never "URGENT: URGENT: ..."
        except Exception as e: log(f"the alarm's e-mail failed: {scrub(e)[:120]}", "WARN")
    if not went and not FAKE:                                          # C1: no mail carried it - unheard() asks whether WhatsApp did
        try: st.update("Owner_Actions", "id", aid, {"channel": NO_MAIL})
        except Exception as e: log(f"that no mail went was not written: {scrub(e)[:120]}", "WARN")
    if one:
        if went: st.update("Owner_Actions", "id", aid, {"delivered_at": iso(now), "channel": "email"})
    elif WA.configured() or FAKE: _tell(row, now)
    elif went: st.update("Owner_Actions", "id", aid, {"delivered_at": iso(now)})      # R17 ADDS (F): WhatsApp is not set up - the mail went, the dashboard shows it


def _tell(row, now=None, text=None):
    """One WhatsApp push of an alarm (`wa.push("alarm")`: its own text, or `text` for a repeat). `delivered_at` is stamped only when the push returned a
    message id - the push he was given. Never raises; returns the message id or ''."""
    from whatifs import wa as WA
    now = now or now_utc(); wamid = ""
    try: wamid = WA.push("alarm", dict(row, text=text) if text else row, now=now)
    except Exception as e: log(f"the alarm was not pushed on WhatsApp ({type(e).__name__})", "WARN")
    if wamid: store().update("Owner_Actions", "id", row["id"], {"delivered_at": iso(now)})
    return wamid


def _tell_together(rows, now):
    """DESK Q1: the alarms owed in one tick as ONE WhatsApp message (`wa.push("alarm", [rows])`), stamped on every one of them. A push that did not go stamps
    nothing: the next tick says them again. Never raises; returns how many were told. A NEW alarm never waits for this: `_alarm` pushes it at once."""
    from whatifs import wa as WA
    try: wamid = WA.push("alarm", rows, now=now)
    except Exception as e: log(f"{len(rows)} alarms were not pushed on WhatsApp ({type(e).__name__})", "WARN"); return 0
    if not wamid: return 0
    for r in rows: store().update("Owner_Actions", "id", r["id"], {"delivered_at": iso(now)})
    return len(rows)


ALARM_REFUSED, ALARM_REST_H = 3, 6      # after so many alarms Meta refused inside 24 hours, one try in so many hours (24 Dec 2026: an account it had blocked was asked again at every tick, for days)

def wa_rests(out, now):
    """How many alarms Meta refused in the last 24 hours with none that went since, while the pause after them lasts; 0 = an alarm may be sent."""
    no = []
    for x in out:
        if x.get("kind") != "alarm": continue
        if x.get("wamid"): no = []
        elif str(x.get("status")) in ("refused_send", "refused_template"): no.append(parse_iso(x.get("ts")))
    no = [t for t in no if t and dt.timedelta(0) <= now - t < dt.timedelta(days=1)]
    return len(no) if len(no) >= ALARM_REFUSED and now - max(no) < dt.timedelta(hours=ALARM_REST_H) else 0

def alarm_retry(now=None):
    """R17 (5 a): AN ALARM WHATSAPP DID NOT TAKE IS SENT AGAIN. An alarm is TOLD when its LAST WA_Outbox row with a message id is not marked "failed" by Meta and no reminder is owed (CA3-16, `_owed`); every
    open alarm not yet told is pushed again at every tick - no cap, no quiet hours; after ALARM_REFUSED refusals of Meta once in ALARM_REST_H hours (wa_rests). Where WhatsApp is not set up there is nothing to retry (R17 ADDS (F)).
    The switch TWO_SCREENS_ON FALSE: nothing (the older path). DESK Q1 (22 Dec 2026; his items 570, 638): an alarm whose matter is settled is not said
    again (settle.settled), and several owed in one tick go as ONE message. Returns how many were told now."""
    if not _on(): return 0
    from whatifs import settle as SETTLE, wa as WA
    now = now or now_utc(); last, recent, due = {}, {}, []
    for r in open_rows():                                              # 24 Dec 2026: what mostly heals by itself and still stands after a day is said now
        if hushed(r) and not (few_on() and road(r) == BOARD) and now - (parse_iso(r.get("created")) or now) >= dt.timedelta(hours=HEAL_H) and not SETTLE.settled(r): _first_word(dict(r, text=r.get("last_text") or r.get("text")), now)
    if not (WA.configured() or FAKE): return 0
    out = store().rows("WA_Outbox")
    if (no := wa_rests(out, now)): log(f"WhatsApp refused the last {no} alarms: the next try comes {ALARM_REST_H} hours after the last one; the e-mail and the dashboard carry them", "WARN"); return 0
    for x in out:                                                      # FINISHED BY FABLE (CA3-16, R1-109): TOLD = the LAST message id Meta has not marked "failed" (the status webhook, wa.py 337)
        if not x.get("wamid"): continue
        last[x.get("action_id")] = x; t = parse_iso(x.get("ts"))
        if t and (now - t).total_seconds() < 86400: recent[x.get("action_id")] = recent.get(x.get("action_id"), 0) + 1      # R1-116: its pushes that went (each a Cost_Log row) in 24 h
    for r in open_rows():
        if klass(r.get("kind")) != ALARM or hushed(r) or few_on() and (road(r) == BOARD or r.get("channel") == "email"): continue      # the law: what the mail carried because WhatsApp did not is told
        owed = _owed(r, parse_iso(r.get("last_at")))      # a reminder whose push returned '' (`_alarm`): it fired when one was due, and none was taken since
        if r.get("id") in last and last[r["id"]].get("status") != "failed" and not owed: continue
        if recent.get(r.get("id"), 0) >= 3: continue                   # R1-116: three pushes in 24 h - it waits; the e-mail and the dashboard carry it
        if SETTLE.settled(r): continue                                 # DESK Q1: its matter is gone - SETTLE.run closes it later in this tick
        k = count_in(r.get("count"), 1)
        words = f"x{k} since {his_time(parse_iso(r.get('created')) or now)}: {str(r.get('last_text') or r.get('text'))}" if k > 1 else None      # TOOLS PART B W7
        due.append((r, words))
    if len(due) > 1: return _tell_together([dict(r, text=w) if w else r for r, w in due], now)
    return sum(1 for r, w in due if _tell(r, now, w))


# ------------------------------------------------------------------ JOB 4 (a): every message reads on a phone (cell PHONE_SHAPE_ON)
PHONE_LINES = 3            # a message on his phone: a headline, at most this many lines, one action
PHONE_LINE_CHARS = 160     # a line longer than this ends with its whole words that fit and " ..." (an https address is never cut)
TECH_KINDS = ("card_rule", "org_cap")      # technical notes that need no act of his: the desk's log line, never a message to him
OUTSIDE_WORDS = ("comment_reply",)      # K8: kinds whose text carries words written by someone outside (a viewer's comment): escaped in every e-mail body
PHONE_HEADS = {"voice_month": "The voice and sound this month", "special_held": "Kept, not posted", "ab_ready": "A/B test is ready", "comment_reply": "A reply is ready",
               "desk_late": "About your input", "similar_script": "A script was too alike"}      # REVIEW1 A8: never a headline made from a kind name      # the headline of a row that asks nothing (NAMES names the kinds that ask)

def phone_on(): return _on() and S("PHONE_SHAPE_ON", bool)

LONG_CARD = "A long film "      # JOB K16: a card that begins so holds a title to copy: every screen shows it whole
def long_card(row):
    t = str(row.get("text") or "")
    from whatifs.clickrules import TITLES_HEAD      # K40: the test reminder that holds titles to copy is shown whole too
    from whatifs import postpage as PP             # HAND1: so does every card about a video to put on YouTube
    return PP.is_card(row) or (row.get("kind") in ("post_film", "film_changed") and t.startswith(LONG_CARD)) or (row.get("kind") in ("end_screen", "studio_week") and "\n1. " in t) or (row.get("kind") == "ab_ready" and TITLES_HEAD in t)

def quiet_kinds():
    """ROLES B2 (item 636): the organisation's notice kinds that need no act of his (cell ORG_QUIET_KINDS); empty = every one is sent as before."""
    return {x.strip() for x in str(S("ORG_QUIET_KINDS") or "").split(",") if x.strip()}

def sentences(text):
    """The sentences of a text, in order - a line of the text (`lines_of`) always ends one; never a cut inside quotes, nor before a small letter
    (a quoted sentence inside a sentence: 'It opens "The moon stops." and promises ...')."""
    out = []
    for t in lines_of(text):
        cuts = [m for m in re.finditer(r"(?<=[.!?])\s+(?![a-z])|(?<=[.!?]\")\s+(?![a-z])", t) if t[:m.start()].count('"') % 2 == 0      # never inside quotes
                and not re.fullmatch(r"\s*\d{1,3}[.)]", t[:m.start()])]                                       # W2: nor after a list's "1." at a line's start
        out += [x for x in (t[a:b].strip() for a, b in zip([0] + [m.end() for m in cuts], [m.start() for m in cuts] + [len(t)])) if x]
    return out

def labels(row):
    """The words of a row's buttons, as he sees them."""
    try: return [str(l) for l, _v in json.loads(row.get("buttons") or "[]") if str(l).strip()]
    except Exception: return []

def says_button(s, names):
    """TOOLS PART B W2 (ruling A5): does sentence `s` say what one of his buttons does - it names the button's words, as they are written on it
    (a numbered one also by its range: "Topic 1 to Topic 8" names "Topic 3")?"""
    def _in_range(b):
        m = re.fullmatch(r"(.+) (\d+)", str(b))
        return bool(m) and any(int(a) <= int(m.group(2)) <= int(z) for a, z in re.findall(re.escape(m.group(1)) + r" (\d+) to " + re.escape(m.group(1)) + r" (\d+)", s))
    return any(re.search(r"(?<![A-Za-z0-9])" + re.escape(b) + r"(?![A-Za-z0-9])", s) or _in_range(b) for b in names)

def phone_lines(text, n=PHONE_LINES, width=PHONE_LINE_CHARS, buttons=()):
    """A row's words as at most `n` lines for a phone: its first sentences, each whole when it fits `width` characters, else its whole words that
    fit and " ..." - an https address is whole or not there. Returns (lines, cut): cut = some words were left out.
    TOOLS PART B W2 (ruling A5): a sentence that says what one of his `buttons` does is always kept, whole and in its place (never cut, never
    left for another screen); the first sentence (what the card is) stays too; the next sentences fill the room left, and only these make the lines
    more than `n`."""
    sents = sentences(text)
    if n <= 0 or not sents: return [], bool(sents)
    said = [k for k, s in enumerate(sents) if buttons and says_button(s, buttons)]
    need = ([0] if said and 0 not in said else []) + said
    keep = sorted(set(need) | set([k for k in range(len(sents)) if k not in need][:max(0, n - len(need))]))
    out = []
    for k in keep:
        s = sents[k]
        if len(s) > width and k not in said:
            keep_ = ""
            for w in s.split(" "):
                if keep_ and len(keep_) + 1 + len(w) > width - 4:                 # JOB 34 Z2: the " ..." that ends a cut line is inside the width (a line cut at 157 to 160 characters came out 161 to 164)
                    if w.startswith("https://"): keep_ += " " + w
                    break
                keep_ = f"{keep_} {w}".strip()
            s = keep_.rstrip(" ,;:-") + " ..."
        out.append(s)
    return out, out != sents

def fit(text, n, buttons=()):
    """TOOLS PART B W2: `text` in at most `n` characters, its lines kept - whole sentences only, never half of one (the first alone longer: its whole
    words and " ..."); a sentence that says what one of his `buttons` does is kept whole even past `n`."""
    t = str(text or "")
    if len(t) <= n: return t
    out, size, full = [], 0, False
    for line in t.split("\n"):
        keep = []
        for s in sentences(line):
            if says_button(s, buttons) or (not full and size + len(s) + 1 <= n): keep.append(s); size += len(s) + 1
            elif not full and size == 0: keep.append(subject(s, n).rstrip(".") + " ..."); size = n; full = True
            else: full = True
        if keep: out.append(" ".join(keep))
    return "\n".join(out)

WATCH_RE = re.compile(r"\bWatch[^:.<]{0,40}: (https://[^\s<>\"']+?)(?=[.,;]?(?:\s|$|<))")      # K5: 'Watch: <link>', 'Watch it (private): <link>', 'Watch that minute: <link>'

def watch(text):
    """K5 (MEND list): (the text without its Watch phrase, the film's link or "") - a card about a made film shows 'Watch: <link>' on a line of its
    own, on WhatsApp, in the e-mail and on the dashboard, never cut and never counted in the PHONE_LINES."""
    t = str(text or ""); m = WATCH_RE.search(t)
    if not m: return t, ""
    return (t[:m.start()].rstrip() + " " + t[m.end():].lstrip(".,; ")).strip(), m.group(1)

def phone(row, tail=None):
    """His WhatsApp words of a row: the headline (its plain name), at most PHONE_LINES lines - what his silence does (`tail`; by default its
    default_action) is the last - and, where words were left out, where the whole text is (the dashboard).
    TOOLS PART B W2 (ruling A5): the card ITSELF says what each of his buttons does (`phone_lines` keeps those sentences) and what his silence does;
    it never sends him to the e-mail - a kind whose text no screen shows (DASH_PRIVATE) names no other place."""
    d = str(row.get("default_action") or "")
    tail = (f"If you do nothing: {d}." if d else "") if tail is None else tail
    from whatifs import postpage as PP                             # HAND1: a card about a video to put up goes with the page's link
    if PP.is_card(row): row = dict(row, text=PP.full(row, desc=False))
    words, film = watch(row.get("text"))                          # K5: the film's link is a line of its own, outside the PHONE_LINES
    btn = labels(row); lines, cut = phone_lines(words, PHONE_LINES - (1 if tail else 0), buttons=btn)
    if long_card(row): lines, cut = lines_of(words), False
    if btn == ["Seen"] and lines and not says_button(words, btn): lines[-1] += " Seen closes this message."      # TOOLS PART B W2: an alarm's one button, said
    if cut and lines and row.get("kind") not in DASH_PRIVATE: lines[-1] += " (whole text: your dashboard)"
    return "\n".join([f"*{PHONE_HEADS.get(row.get('kind')) or headline(row)}*"] + lines + ([f"Watch: {film}"] if film else []) + ([tail] if tail else []))

def _email_body(row):
    btns = json.loads(row.get("buttons") or "[]")
    links = " ".join(f"<a href='{link(v, row['id'])}'>{l}</a>" for l, v in btns if link(v, row["id"]))      # dashboard redesign: the mail template makes the first answer its one button
    d = str(row.get("default_action") or ""); said = next((l for l, v in btns if v == d), "")      # the default in his words: the answer it stands for
    dflt = ("<p><i>If you do nothing: " +(f"&ldquo;{said}&rdquo; is chosen for you" if said else d) + (f" (by {his_time(deadline(row))})" if deadline(row) else "") + ".</i></p>") if d else ""
    from whatifs import postpage as PP
    if PP.is_card(row): return PP.mail_html(row, links) + dflt      # HAND1: one link to the page, a thin line, each thing alone on its line
    words = row["text"]
    if row.get("kind") in OUTSIDE_WORDS and not (phone_on() and row.get("kind") not in DASH_PRIVATE):
        from html import escape                                   # K8 (MEND list, review 12): a viewer's words are text, never mark-up, on this path too
        words = escape(str(words or ""), quote=False)
    if long_card(row):
        from html import escape
        words = escape(str(words or ""), quote=False).replace("\n", "<br>")
    elif phone_on() and row.get("kind") not in DASH_PRIVATE:        # JOB 4 (a): three lines and one button; the e-mail of a kind no screen shows keeps every word
        words, film = watch(words)                                # K5: the film's link on a line of its own, outside the three lines
        lines, cut = phone_lines(words, PHONE_LINES - (1 if d else 0), buttons=labels(row))      # TOOLS PART B W2: what each button does stays
        from html import escape
        words = "<br>".join(escape(x, quote=False) for x in lines) + (" <i>(whole text: your dashboard)</i>" if cut else "") + (f"<br>Watch: <a href='{escape(film)}'>{escape(film)}</a>" if film else "")
    else: words = str(words or "").replace("\n", "<br>")          # TOOLS PART B W13: a row's lines stay lines in the mail
    return f"<p>{words}</p>" + (f"<p data-answers='1'>{links}</p>" if links else "") + dflt


def _deliver_now(row):
    """Email now (WhatsApp later through wa.send when that module exists). Caps and quiet hours apply unless urgent; a held message is QUEUED and flushed by tick()."""
    st = store(); hit = cards_on() and row.get("kind") in TOLD_ONCE; urgent = str(row.get("urgent")) == "TRUE" and not hit      # a hit is good news: no "URGENT", and one of the night waits for the end of the quiet hours
    way = road(row) if few_on() else ""
    if way == BOARD: st.update("Owner_Actions", "id", row["id"], {"status": "OPEN", "channel": "dashboard"}); return False      # the law of his messages
    rows = st.rows("Owner_Actions")
    if not urgent and (in_quiet_hours() or not hit and _sent_today(rows) >= S("NOTIFY_NOW_MAX_PER_DAY", int)):
        if row.get("status") != "QUEUED": st.update("Owner_Actions", "id", row["id"], {"status": "QUEUED"})      # one that waits already is not written again at every tick
        log(f"owner message queued ({row['kind']}): quiet hours or daily cap"); return False
    sent = pushed = False
    if way == ONE:                                                # WhatsApp first: what it took is not mailed too
        try:
            from whatifs import wa as WA
            pushed = bool(WA.send_action(row))
        except Exception: pass
        if pushed: st.update("Owner_Actions", "id", row["id"], {"status": "OPEN", "channel": "whatsapp", "delivered_at": iso()}); return True
    try:
        from whatifs import publish as PUB
        sent = bool(PUB.email(("URGENT: " if urgent else "") + subject(row["text"]), _email_body(row)))      # finish-7dec 12: never cut into the opposite
    except Exception as e: log(f"owner message email failed: {scrub(e)[:120]}", "WARN")
    try:                                                          # v9.4b hook: WhatsApp when configured
        from whatifs import wa as WA
        if way != ONE and hasattr(WA, "send_action"): pushed = bool(WA.send_action(row))
    except Exception: pass
    from whatifs.manage import paused
    if (hit or row.get("kind") in PAUSE_TELLS and paused()) and not sent and not pushed: st.update("Owner_Actions", "id", row["id"], {"status": "QUEUED"}); return False      # job 104 (6): a warning of a pause that reached him on no road stays queued too      # neither the message nor the mail went: he was not told, the next tick tries again
    st.update("Owner_Actions", "id", row["id"], {"status": "OPEN", "channel": "email", "delivered_at": iso()} if sent else {"status": "OPEN", "channel": "whatsapp", "delivered_at": iso()} if pushed and way else {"status": "OPEN", "channel": "dashboard"})      # T17 (job 26, F61): stamped only when the mail went
    return sent or pushed


PAUSE_TELLS = ("recharge", "expiry", "meta_key_renewal", "credit_expiry", "pipeline_stop")      # job 91 (1): what still reaches him in a pause - a balance to fill, a key or a credit that ends, the pipeline stopped

def flush_paused(now=None):
    """Job 91 (1): THE WARNINGS THAT ARRIVE IN A PAUSE. The paused tick runs no `tick`, so a queued card waited for the pause's end; outside the quiet
    hours the queued 'now' cards of PAUSE_TELLS only are delivered (the same road, the same daily cap). Every other queued card waits as before."""
    if in_quiet_hours(now): return 0
    n = 0
    for r in store().rows("Owner_Actions"):
        if r.get("status") == "QUEUED" and r.get("tier") == "now" and r.get("kind") in PAUSE_TELLS:
            if _deliver_now(r): n += 1
            else: break
    return n


def mail_instead(now=None):
    """The law's other half: WhatsApp took a message and Meta could not deliver it (its status webhook says "failed"): the same words go by mail, once. Returns how many."""
    if not few_on(): return 0
    from whatifs import publish as PUB
    rows = [r for r in open_rows() if r.get("channel") == "whatsapp" and road(r) != BOARD]
    if not rows: return 0
    last = {x.get("action_id"): x.get("status") for x in store().rows("WA_Outbox") if x.get("wamid")}; n = 0
    for r in rows:
        if last.get(r.get("id")) != "failed": continue
        try: went = bool(PUB.email(("URGENT: " if str(r.get("urgent")) == "TRUE" else "") + subject(r["text"]), _email_body(r)))
        except Exception as e: went = False; log(f"the mail for a message WhatsApp could not deliver failed: {scrub(e)[:120]}", "WARN")
        if went: store().update("Owner_Actions", "id", r["id"], {"channel": "email", "delivered_at": iso(now)}); n += 1
        elif klass(r.get("kind")) == ALARM and not FAKE: store().update("Owner_Actions", "id", r["id"], {"channel": NO_MAIL})      # unheard(): GitHub tells him
    return n


def flush():
    """Deliver QUEUED 'now' messages once quiet hours end / the cap allows."""
    n = 0
    for r in store().rows("Owner_Actions"):
        if r.get("status") == "QUEUED" and r.get("tier") == "now":
            if _deliver_now(r): n += 1
            else: break
    return n


UNDONE = "Not done: "      # THIRD PR T14 (Duet's F7): the first words of a handler's answer when his tap did NOT do what it asked (a refused push Start);
#                            dash.route answers it as not done, with the words after it
SETTLED = "That was already settled: "      # REVIEW1 A11: the first words of the answer to a late or second tap

def settled(row):
    """REVIEW1 A11: what a late or second tap is told, in plain words - what happened to the message (never its id, never "already ANSWERED")."""
    st, a = str(row.get("status") or ""), str(row.get("answer") or "").strip().rstrip(".")
    try: label = next((str(l) for l, v in json.loads(row.get("buttons") or "[]") if str(v) == a), "")
    except Exception: label = ""
    if st == LAPSED: what = "its time ended while the pipeline was not running, so it closed with nothing done" if not a or a.startswith("lapsed:") else "it " + a      # DASH1 L, B2
    elif st == "DEFAULTED": what = f"it ran by default ({a or row.get('default_action') or 'nothing changed'})"
    elif st == "EXPIRED": what = "it closed by itself; nothing was needed"
    elif a.startswith(SELF_CLOSED): what = "it " + a
    elif a.startswith("done: "): what = a[len("done: "):]
    elif a == "cleared": what = "a newer message took its place"
    elif label: what = f'you tapped "{label}"'
    elif not a or re.match(r"^[A-Z]{2,}(\s|\||$)", a): what = "it was answered"      # a verb no button names is never shown to him
    else: what = a
    return SETTLED + what.rstrip(".") + "."

def answer(aid, choice, who="owner"):
    """The owner's tap. Verbs the old flows understand (PICK..., MODE..., APPROVE DRAFT...) are passed to preview.decide; others are recorded + handled."""
    _ensure_handlers()
    st = store(); row = next((r for r in st.rows("Owner_Actions") if r.get("id") == aid), None)
    if not row: raise RuntimeError(f"unknown action {aid}")
    if row.get("status") == "ANSWERED" and row.get("answer") == "cleared" and row.get("kind") in WAITS:      # FINISHED BY FABLE (CA3-3; R1-104 (b)): a tap on a card a newer reminder replaced reaches the card that stands - its verb names the memo
        pre = str(row.get("dedupe_key") or "").rsplit("|", 1)[0] + "|"; tail = str(row.get("dedupe_key") or "").split("|", 1)[-1]      # JOB 19 (12, C6): or the same matter under a
        new = next((r for r in open_rows() if r.get("kind") == row["kind"] and (str(r.get("dedupe_key") or "").startswith(pre)                # later key (duty|<day>|<what> -> duty_late|<day>|<what>)
                    or (row["kind"] == "duty" and str(r.get("dedupe_key") or "").split("|", 1)[-1] == tail))), None)
        if new: return answer(new["id"], choice, who)
    if row.get("status") not in ("OPEN", "QUEUED"): return settled(row)
    if stale(row) and not renewable(row) and row.get("kind") in DEFAULTS:      # DASH1 L: a tap on an old message whose time ended long ago acts on nothing - it closes, and he is told so;
        #                                                                         MEND3 M3 (Duet R8): only a kind whose silence acts - any other tap (decided_post "Take it down") is his own act and runs
        lapse([row], tell=False); return settled(dict(row, status=LAPSED, answer=lapse_words(row)))
    st.update("Owner_Actions", "id", aid, {"status": "ANSWERED", "answered_at": iso(), "answer": str(choice)[:120], "channel": who})
    _default_alarms_gone()                                        # REVIEW1 A9: his tap settles the card - an alarm of its failed default leaves now
    out = ""
    try:
        if re.match(r"^(PICK |MODE |APPROVE DRAFT|REJECT DRAFT|APPROVE SHEET|REDO SHEET)", str(choice).upper()):
            from whatifs import preview as PV
            out = str(PV.decide(choice))
        h = HANDLERS.get(row.get("kind"))
        if h: out = str(h(row, choice) or out)
    except (Exception, SystemExit) as e: log(f"action handler failed for {aid}: {scrub(e)[:160]}", "WARN"); out = f"recorded (handler failed: {str(e)[:80]})"
    log(f"owner action {aid} ({row.get('kind')}): {choice}"); return out or "recorded"


def expire_defaults(now=None):
    """Silence = the default. Runs the registered default and marks the row DEFAULTED (or EXPIRED when there is no default); a default that raised is opened again for the next tick (P2-M3).
    DASH1 L: a row whose deadline passed more than CARD_LAPSE_H hours ago is never defaulted: it LAPSES (`lapse`) - no default runs, one line says so."""
    _ensure_handlers()
    now = now or now_utc(); st = store(); n = 0; old = []
    for r in st.rows("Owner_Actions"):
        if r.get("status") not in ("OPEN", "QUEUED"): continue
        if r.get("kind") in HIS_ONLY and unanswered(r, now):         # row 6a
            try: _afresh(r, now)
            except Exception as e: log(f"the card {r.get('id')} was not sent again: {scrub(e)[:120]}", "WARN")
            continue
        if aged(r, now): old.append(r); continue                     # DASH1 B2: no clock of its own and older than CARD_OLD_DAYS - closed with nothing done
        t = parse_iso(r.get("expires_at"))
        if not t or now < t: continue
        if stale(r, now):                                            # DASH1 L: late past CARD_LAPSE_H - a young card waits again, an old one lapses
            if renewable(r, now):
                try: renew(r, now)
                except Exception as e: log(f"the late card {r.get('id')} was not given a fresh window: {scrub(e)[:120]}", "WARN")
            else: old.append(r)
            continue
        if r.get("kind") in DEFAULTS and r.get("kind") not in PROTECTIVE and too_old(r, now):      # MEND3 M1 (Duet R1): THE ONE PLACE defaults run - never for a card made more
            old.append(r); continue                                                                  # than CARD_OLD_DAYS ago (a renewed card is judged again when its fresh window ends): it lapses
        status = "DEFAULTED" if r.get("default_action") else "EXPIRED"
        st.update("Owner_Actions", "id", r["id"], {"status": status, "answered_at": iso(), "answer": r.get("default_action") or ""})
        d = DEFAULTS.get(r.get("kind"))
        if d:
            try: d(r)
            except Exception as e:      # P2-M3 (audit MATRIX L5): a default that raised did NOT run - its card is open again for the next tick and ONE alarm says so (never "ran by default" of a default that did not run)
                log(f"default action failed for {r['id']}: {scrub(e)[:160]}", "WARN")
                try: st.update("Owner_Actions", "id", r["id"], {"status": r.get("status"), "answered_at": r.get("answered_at") or "", "answer": r.get("answer") or ""})
                except Exception as x: log(f"the card {r['id']} whose default failed was not opened again: {scrub(x)[:120]}", "WARN")
                try: send("pipeline_stop", f"A default stopped with an error: \"{name(r.get('kind'))}\" - \"{r.get('default_action') or 'its expiry'}\" may not have been applied. "      # FACE2 T2: the error's name is in the log line above
                          "The message stays open and the default is tried again at the next run.", tier="now", urgent=True,      # MEND3 M9 (b): its card shows no taps once past its time
                          episode=r.get("episode_id") or None, dedupe_key=f"pipeline_stop|default|{r['id']}")
                except Exception as x: log(f"the alarm for the failed default of {r['id']} was not sent: {scrub(x)[:120]}", "WARN")
                continue
        n += 1
    if old: lapse(old, now)
    _default_alarms_gone(now)
    return n

def _default_alarms_gone(now=None):
    """REVIEW1 A9 (Duet job 16 A4): the alarm "A default stopped with an error" (key pipeline_stop|default|<card>) closes by itself once its card is no
    longer open - the default ran at a later try, his tap answered the card, or its sender closed it: status ANSWERED, channel "self", "closed by
    itself: ..." (both screens show it 48 hours as the other self-closed alarms). Never raises. Returns how many closed."""
    n = 0
    try:
        rows = store().rows("Owner_Actions"); by = {r.get("id"): r for r in rows}; pre = "pipeline_stop|default|"
        for a in rows:
            k = str(a.get("dedupe_key") or "")
            if a.get("status") not in ("OPEN", "QUEUED") or not k.startswith(pre): continue
            c = by.get(k[len(pre):])
            if not c or c.get("status") in ("OPEN", "QUEUED"): continue      # a card not on record is never closed by a guess; an open card keeps its alarm
            why = ("the default ran at a later try" if c.get("status") == "DEFAULTED" else "its message closed with nothing done, so the default was not tried again"      # MEND3 M5 (a)
                   if c.get("status") == LAPSED else "you answered the message" if c.get("channel") not in ("", "self", None)
                   and not str(c.get("answer") or "").startswith("done: ") else "the message was settled")
            store().update("Owner_Actions", "id", a["id"], {"status": "ANSWERED", "answered_at": iso(now), "answer": (SELF_CLOSED + ": " + why)[:120], "channel": "self"}); n += 1
    except Exception as e: log(f"the alarms of failed defaults were not closed: {scrub(e)[:120]}", "WARN")
    return n


# ------------------------------------------------------------------ v12 PK1: ALARMS THAT CLOSE THEMSELVES (never money, publishing, policy, sign-in, his message)
SELF_CLOSE = ("org_watchdog", "pipeline_stop")      # PK1: the only alarms whose detector re-checks its own cause; never money, publishing, policy, sign-in, his message
SELF_CLOSE_KEYS = ("org_watchdog|", "pipeline_stop|preflight|", "pipeline_stop|fails", "pipeline_stop|machine_base|")      # T28 of job 26: + the machine time base alarm      # and of those kinds only these keys
SELF_CLOSED = "closed by itself"

def cleared(prefix, why, now=None, since=None):
    """PK1: a detector saw its own cause gone. Every OPEN alarm of a SELF_CLOSE kind whose key starts with `prefix` (one of SELF_CLOSE_KEYS)
    and that last fired before `since` (None = any) is closed, logged and shown for 48 hours as "closed by itself". Anything else: nothing
    is closed and a WARN is logged. Never raises. Returns how many were closed."""
    try:
        kind = str(prefix).split("|")[0]
        if not _on(): return 0
        if kind not in SELF_CLOSE or klass(kind) != ALARM or str(prefix) not in SELF_CLOSE_KEYS: log(f"cleared() refused for {prefix}: not a self-closing alarm", "WARN"); return 0
        now = now or now_utc(); n = 0
        for r in open_rows():
            if r.get("kind") != kind or not str(r.get("dedupe_key") or "").startswith(str(prefix)): continue
            fired = parse_iso(r.get("last_at") or r.get("created"))
            if since is not None and (fired is None or fired >= since): continue
            try:
                store().update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(now), "answer": (SELF_CLOSED + ": " + str(why))[:120], "channel": "self"})
                log(f"alarm {r['id']} ({kind}) {SELF_CLOSED}: {str(why)[:100]}"); n += 1
            except Exception as e: log(f"the {kind} alarm was not closed: {scrub(e)[:120]}", "WARN")
        return n
    except Exception as e: log(f"cleared() failed: {scrub(e)[:120]}", "WARN"); return 0

def self_closed(now=None, since=None):
    """PK1: the alarms that closed themselves (status ANSWERED, channel "self") answered after `since` (a datetime; None = the 7 days before
    `now`) - what the digest lists once. Compared as parsed datetimes, never as strings (R6)."""
    now = now or now_utc(); since = since if since is not None else now - dt.timedelta(days=7); out = []
    for r in store().rows("Owner_Actions"):
        if r.get("status") != "ANSWERED" or r.get("channel") != "self": continue
        t = parse_iso(r.get("answered_at"))
        if t is not None and t > since: out.append(r)
    return sorted(out, key=lambda r: str(r.get("answered_at") or ""))

def closed_label(row):
    """PK1: how both screens name a self-closed row - its answer ("closed by itself: <reason>")."""
    return str(row.get("answer") or SELF_CLOSED)


def _digest_due(now=None):
    now = (now or now_utc()).astimezone(IST)
    days = [d.strip()[:3] for d in str(S("DIGEST_DAYS") or "Tue,Sat,Sun").split(",")]
    if now.strftime("%a") not in days or now.hour < S("DIGEST_HOUR_IST", int): return False
    return str(S("DIGEST_SENT_AT") or "")[:10] != now.date().isoformat()


STATUS_WORDS = {"RESUMING": "the job's time ran out mid-way; it carries on from where it stopped at the next run, nothing is bought again - nothing to do"}      # the join (LONG L5)

def plain_status(status):
    """The join: a long video's status as he reads it - STATUS_WORDS, else the status as it is."""
    return STATUS_WORDS.get(str(status or "").strip().upper(), str(status or ""))

def plain_notes(text):
    """The join (LONG L2, L5, L6): an Episodes note as he reads it - never "attempts=N", "moved=1", "stops=N" or "degraded: ..."; each says what happened
    and what he gets, with nothing for him to do."""
    out = []; kept = 0
    for part in [x.strip() for x in str(text or "").split(" | ") if x.strip()]:
        low = part.lower()
        if re.fullmatch(r"attempts=\d+", low): out.append(""); continue
        if low == "moved=1": out.append("It was moved once to the next free slot."); continue
        m = re.fullmatch(r"stops=(\d+)", low)
        if m: out.append(f"The job's clock stopped it cleanly {m.group(1)} time(s); each time it went on from where it stopped."); continue
        if low.startswith("stopped by the job clock: "):
            out.append(f"The job's time ran out ({part[len('stopped by the job clock: '):].strip()}): it carries on at the next run, nothing is bought again."); continue
        if low.startswith("degraded: "):
            said = [("its on-screen words used a plain font (the house font could not be fetched)" if x.strip().lower().startswith("plain font") else x.strip())
                    for x in part[len("degraded: "):].split("; ") if x.strip()]
            out.append("Made with a stand-in: " + "; ".join(said) + ". Nothing to do."); continue
        out.append(part if part.endswith(".") else part + "."); kept += 1
    return str(text or "").strip() if kept == len(out) else " ".join(x for x in out if x)      # no mark in it: his words exactly as they were written

def digest_at():
    """When the last digest went, None = never or not read. parse_iso reads only the Z format, the digest writes an IST isoformat."""
    raw = str(S("DIGEST_SENT_AT") or ""); t = parse_iso(raw)
    if t is None:
        try: t = dt.datetime.fromisoformat(raw)
        except Exception: return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)

WEEK_FILMS = 6      # Job 64 part 1: the evening message names at most so many of the week's public films, then "and N more"

def _views_read(rows):
    """{key: the highest view count on record} of rows (key, count): a count only grows, so the highest is the last one read. Empty and unreadable cells are left out."""
    out = {}
    for k, v in rows:
        try: n = int(float(str(v).replace(",", "")))
        except (TypeError, ValueError): continue
        if k and n >= 0: out[k] = max(n, out.get(k, -1))
    return out

def _week_public(now=None):
    """Job 64 part 1: the films that went PUBLIC in the last seven days, Shorts and long, newest first, each as (when, title, views as last read or None). Public as the silence alarm counts it
    (silence.last_public): a long video by its public status and slot, a Short by its posted status and the day on its ladder row, a film the gate keeps private (tab HD_Wait) from the hour it opened."""
    from whatifs import dash as DS, ladder as LAD, shown as SHOWN
    now = now or now_utc(); st = store(); hd = {str(r.get("vid")): r for r in st.rows("HD_Wait")}; posted = LAD.posted_at(); out = []
    mon = _views_read((r.get("yt_id"), r.get(c)) for r in st.rows("Monitor48") for c in ("v24", "v48"))
    ana = _views_read((r.get("episode_id"), r.get("views")) for r in st.rows("Analytics")); lad = _views_read((r.get("id"), r.get("views")) for r in st.rows("Ladder"))
    def life(vid):
        from whatifs import face as FACE
        try: return FACE.views(vid)
        except Exception: return None
    def gate(vid, else_):
        r = hd.get(str(vid))
        return else_ if r is None else (r.get("public_at") if str(r.get("state")) in ("PUBLIC", "CAP") else "")
    def add(t, title, *counts):
        t = when(t); seen = [c for c in counts if c is not None]
        if t and dt.timedelta(0) <= now - t < dt.timedelta(days=7): out.append((t, str(title)[:50], max(seen) if seen else None))
    for e in st.rows("Episodes"):
        if str(e.get("yt_id") or "").strip() and str(e.get("status") or "").upper() in DS.PUBLIC_LONG: add(gate(e["yt_id"], e.get("slot_et")), e.get("title") or e.get("episode_id"), ana.get(e.get("episode_id")), mon.get(e["yt_id"]), life(e["yt_id"]))
    for r in st.rows("Specials"):
        if r.get("kind") != "making" and str(r.get("yt_id") or "").strip() and str(r.get("status") or "").upper().startswith("POSTED"):
            add(SHOWN.public_hour(r, now) if r.get("kind") == "setfilm" else gate(r["yt_id"], posted.get(r.get("id")) or r.get("made") or r.get("ts")), r.get("title") or r.get("id"), lad.get(r.get("id")), mon.get(r["yt_id"]), _views_read([(1, r.get("views_7d"))]).get(1), life(r["yt_id"]))
    return sorted(out, key=lambda x: x[0], reverse=True)

def week_line(now=None):
    """The words after "This week:": the week's public films (_week_public) by title and views, at most WEEK_FILMS, then "and N more"; none = that, and the reason the silence alarm knows (silence.reason)."""
    now = now or now_utc(); films = _week_public(now)
    if films:
        said = ", ".join(f"{title} ({'views not read yet' if v is None else f'{v:,} views'})" for _t, title, v in films[:WEEK_FILMS])
        return said + (f" and {len(films) - WEEK_FILMS} more" if len(films) > WEEK_FILMS else "")
    from whatifs import silence as SIL
    return "nothing went public this week: " + SIL.reason(now, now - dt.timedelta(days=7))[0].rstrip(". ") + "."

def digest(now=None, force=False):
    """The Tue/Sat/Sun evening message: this week's videos, money vs cap, open actions (the 'This week' tier lives here). One per day at most."""
    if not force and (few_on() or not _digest_due(now)): return False      # the law: no evening mail
    if not force and away(now): return False      # job 107 (1): while he is away the morning message is the one message of the day
    from whatifs import governor as G
    raw = str(S("DIGEST_SENT_AT") or ""); prev = digest_at()      # PK1 (R6): the last digest, BEFORE anything is written
    if prev is None and raw.strip(): log("digest: DIGEST_SENT_AT not read - the self-closed alarms of the last 7 days are listed", "WARN")      # CR-PKMS SF5
    opens = [r for r in open_rows("week") + open_rows("now") if r.get("kind") not in INFORM_KINDS]      # v12 V4: "Nothing to do" is never shown as waiting
    if _on(): opens = [x for r in waiting() for x in r.get("rows") or [r]]                                                          # v12 B-OWNER: "Waiting for you" is "Needs you" - one definition (notify.needs)
    try: spent = G.own_spend_inr()                                                     # v12 V4: his own money (= the list-price spend with STRATEGY_ON FALSE)
    except Exception: spent = 0.0
    try:
        from whatifs.org import finance as FIN
        cover = FIN.cover() if FIN.on() else G.credit_cover_inr()
    except Exception: cover = 0.0
    try:
        from whatifs import scoreboard as SB; sb = SB.line(now)                      # v12 V4: the scoreboard is the digest's first paragraph ("" with STRATEGY_ON FALSE)
    except Exception as e: sb = ""; log(f"digest: the scoreboard line was not built: {scrub(e)[:120]}", "WARN")
    lines = (["<p>" + sb.replace("&", "&amp;").replace("<", "&lt;") + "</p>"] if sb else [])
    if S("STRATEGY_ON", bool):                                                               # v12 V4: what he reads of his money
        lines.append(f"<p><b>Mode:</b> {G.budget_mode()} · Your money this month: Rs {spent:.0f} of Rs {G.cap_inr():.0f}." + (f" Claude credit paid another Rs {cover:.0f}." if cover > 0 else "") + "</p>")
    else: lines.append(f"<p><b>Mode:</b> {G.budget_mode()} · <b>spend this month:</b> Rs {spent:.0f} of Rs {G.cap_inr():.0f}"
                       + (f" (about Rs {cover:.0f} of it covered by free credits)" if cover > 0 else "") + "</p>")
    try:                                                                                   # MONEY SCREEN (his item 1014): his whole Rs 20,000, part by part
        from whatifs import allin as AI
        lines.append("<p>" + "<br>".join(AI.month_lines(now)) + "</p>")
    except Exception as e: log(f"digest: the month's whole money was not listed: {scrub(e)[:120]}", "WARN")
    try: films = week_line(now)                                                            # Job 64 part 1: the week's PUBLIC films, Shorts and long, with their views (a week of public Shorts read "no videos yet")
    except Exception as e: log(f"digest: the week's public films were not read: {scrub(e)[:120]}", "WARN"); films = "the week's films could not be read"
    lines.append("<p><b>This week:</b> " + films.replace("&", "&amp;").replace("<", "&lt;") + "</p>")
    try:                                                                                   # Q1: a film's first tries, only when they were bad
        from whatifs import firsttry as FT
        if bad := FT.evening(now): lines.append("<p>" + bad.replace("&", "&amp;").replace("<", "&lt;") + "</p>")
    except Exception as e: log(f"digest: the line of the first tries was not built: {scrub(e)[:120]}", "WARN")
    try:                                                                                   # ... and the long videos of the week still on their way, by their status in plain words (never called public)
        from whatifs import dash as DS, makeup as MU
        week_ago = iso((now or now_utc()) - dt.timedelta(days=7)); way = [f"{str(e.get('title') or e.get('episode_id'))[:50]} [{plain_status(e.get('status'))}]" for e in store().rows("Episodes")
                                                                         if str(e.get("slot_et") or "") >= week_ago and str(e.get("status") or "").upper() not in (*DS.PUBLIC_LONG, *MU.LOST_LONG)]
        if way: lines.append("<p><b>On the way:</b> " + ", ".join(way).replace("&", "&amp;").replace("<", "&lt;") + "</p>")
    except Exception as e: log(f"digest: the long videos on their way were not read: {scrub(e)[:120]}", "WARN")
    if _on():                                                                              # PK1: every self-close since the previous digest, once
        try:
            from html import escape as _esc
            for r in self_closed(now or now_utc(), since=prev): lines.append("<p>Closed by itself: " + _esc(str(r.get("text") or "")[:160]) + " (" + _esc(closed_label(r)) + ")</p>")
        except Exception as e: log(f"digest: the self-closed alarms were not listed: {scrub(e)[:120]}", "WARN")
    if opens:
        lines.append("<p><b>Waiting for you (optional):</b></p><ul>" + "".join(f"<li>{r['text'][:160]} " + " ".join(f"<a href='{link(v, r['id'])}'>{l}</a>" for l, v in json.loads(r.get('buttons') or '[]') if link(v, r['id'])) + "</li>" for r in opens[:12]) + "</ul>")
    else: lines.append("<p>Nothing is waiting for you.</p>")
    try:                                                                                   # 27 Dec 2026: the phone-lost stop rides on this mail, as every answer link does
        from whatifs import wa as WA
        if WA.answers_on():
            prow = WA.phone_row(); url = link("WALOST", prow["id"]) if prow else ""
            if url: lines.append(f"<p>If your phone is lost, stop WhatsApp answers from here: <a href='{url}'>My phone is lost: stop WhatsApp</a>. Messages from WhatsApp are then read but not obeyed until you tap your dashboard.</p>")
    except Exception as e: log(f"digest: the phone-lost link was not written: {scrub(e)[:120]}", "WARN")
    try:
        from whatifs import publish as PUB
        PUB.email(mail_subject((now or now_utc()).astimezone(IST).strftime("%a %d %b") + " digest", now), "".join(lines))
    except Exception as e: log(f"digest email failed: {scrub(e)[:120]}", "WARN")
    set_setting("DIGEST_SENT_AT", (now or now_utc()).astimezone(IST).isoformat()); return True      # v10.2: the digest's own IST date (was wall-clock UTC)


HANDLED = "handled by the pipeline"

def close_old(now=None):
    """CARDS 8: ONCE, at the first run after his Resume (cell CARDS_OLD_CLOSED empty, not paused): the open rows from before it that the pipeline decides
    itself close as "handled by the pipeline" - no message, nothing deleted, all on the history page. Never a row whose silence runs something (a checked
    Short, a merge: its own rule decides), an idea or input of his, or an Undo. A row that could not be closed is tried again at the next tick."""
    from whatifs.manage import paused
    if not cards_on() or str(S("CARDS_OLD_CLOSED") or "").strip() or paused(): return 0
    _ensure_handlers(); now = now or now_utc(); n = bad = 0
    for r in open_rows():
        t = when(r.get("created"))
        if not own(r) or r.get("kind") in DEFAULTS or r.get("kind") in STANDING_KINDS or group(r.get("kind")) in ("inputs", "decided") or not t or now - t < dt.timedelta(hours=1): continue
        try: store().update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": HANDLED, "channel": "lapse"}); n += 1
        except Exception as e: bad += 1; log(f"the old row {r.get('id')} was not closed: {scrub(e)[:100]}", "WARN")
    if not bad: set_setting("CARDS_OLD_CLOSED", iso())
    if n: log(f"{n} old row(s) the pipeline decides itself closed once: {HANDLED}")
    return n


def tick():
    """Called from the half-hourly tick: flush queued messages, run defaults, send the digest when due. Never raises.
    v12 B-OWNER: it begins with `alarm_retry` (an alarm WhatsApp did not take is pushed again; nothing with the switch off)."""
    try:
        from whatifs import builds as BD; BD.ensure_registered()      # v9.4a (WP3): Merge / Reject / auto-merge handlers
        from whatifs import visual_lab as VL; VL.register()            # v9.4a: Visual Lab answers
    except Exception: pass
    out = {}
    from whatifs import settle as SETTLE                               # JOB 23: a card settled by another route leaves before any default runs
    for name, fn in (("alarms", alarm_retry), ("mailed", mail_instead), ("old", close_old), ("settled", SETTLE.run), ("ready", close_ready), ("flushed", flush), ("defaulted", expire_defaults), ("digest", digest)):
        try: out[name] = fn()
        except Exception as e: log(f"notify {name} failed: {scrub(e)[:120]}", "WARN")
    return out


# ------------------------------------------------------------------ v12 DRIFT S8 step 23: the alarm that must not need Google
_OOB_SENT = set()          # (kind, day) sent by out_of_band in this process - its once-a-day dedupe when KV is not set up

def out_of_band(kind, text, kv=None):
    """The alarm that must not need Google: when the Google sign-in (or the Sheets store itself) is dead, no Sheet row and no Gmail can carry it.
    It calls NO `S()` and no `store()`. WhatsApp: the Open template built here from core.DEFAULTS (WA_GRAPH_VERSION, WA_OPEN_TEMPLATE,
    WA_TEMPLATE_LANG) and the env keys, ALWAYS as the template (the 24-hour window cannot be read without the Sheet), payload OPEN|needs, posted
    through wa.wire_raw - no WA_Outbox row and no Cost_Log row (the Sheet is gone; the next good run bills nothing for it: one template a day at
    Meta's template price, inside the worst-month line). The dashboard: the last snapshot re-published with this alarm on top (dash.alarm_on_top).
    Once a day per kind: the KV key alarm_oob:<kind> (in this process only, when KV is not set up). Returns {"whatsapp", "dashboard"}, or None
    when it was sent today already."""
    from whatifs import core as C, wa as WA, dash as D
    day = now_utc().strftime("%Y-%m-%d"); key = f"alarm_oob:{kind}"
    try: kv = kv if kv is not None else D._kv()
    except Exception: kv = None
    try: seen = (kind, day) in _OOB_SENT or (kv is not None and kv.get(key) == day)
    except Exception: seen = (kind, day) in _OOB_SENT
    if seen: return None
    line = whole(one_line(scrub(text)), 700) or "-"                  # TOOLS PART B W1: a template's parameter is one line, no two lines run together
    d0 = C.DEFAULTS
    body = {"type": "template", "template": {"name": d0["WA_OPEN_TEMPLATE"][0], "language": {"code": d0["WA_TEMPLATE_LANG"][0]}, "components": [
        {"type": "body", "parameters": [{"type": "text", "text": "Alarm"}, {"type": "text", "text": line}]},
        {"type": "button", "sub_type": "quick_reply", "index": "0", "parameters": [{"type": "payload", "payload": "OPEN|needs"}]}]}}
    try: wa = bool((FAKE or (env("WA_TOKEN") and env("WA_PHONE_ID") and env("OWNER_WA"))) and WA.wire_raw(d0["WA_GRAPH_VERSION"][0], body))
    except Exception: wa = False
    row = {"id": f"OOB-{kind}", "kind": kind, "title": line[:90], "text": line, "count": 1, "last_at": now_utc().strftime("%Y-%m-%dT%H:%M:%SZ"), "links": [], "buttons": {}}
    try: dsh = bool(kv is not None and D.alarm_on_top(row, kv))
    except Exception: dsh = False
    _OOB_SENT.add((kind, day))
    try:
        if kv is not None: kv.put(key, day)
    except Exception: pass
    log(f"out-of-band alarm {kind}: WhatsApp {'sent' if wa else 'NOT sent'}, dashboard {'updated' if dsh else 'NOT updated'}", "ERROR")
    if not wa and kind != SIGNIN: by_github(NO_ROAD)                  # C1: it has no mail by design; the dead sign-in is told there by preflight.signin_dead, sent or not
    return {"whatsapp": wa, "dashboard": dsh}


# ------------------------------------------------------------------ C1 (24 Dec 2026): THE THIRD ROAD, which needs neither Google nor WhatsApp: GitHub mails him itself
SIGNIN, NO_ROAD, SHEET, BELL = "google_signin_dead", "no_road", "sheet_down", "test_bell"      # three matters and the test bell, one issue each
NO_MAIL = "none"                                                       # stands in the cell `channel` of an open alarm no mail carried
GH_AGAIN_H, SHEET_DOWN_H, SHEET_KEY, GH_BOT = 24, 6, "sheet:down", "github-actions[bot]"
GH_SAYS = {      # matter -> (title, words). The repository can be public: the code's own words only - never an alarm's text, a figure of money or anything of his
    SIGNIN: ("Your pipeline stands still: its Google sign-in has ended",
             "The Google sign-in of the pipeline has ended. Until it is made again no film is made or posted, and its e-mails and its Sheet do not work.\n\n"
             "Did you change your Google password? Then do the sign-in again, once:\n\n"
             "1. Here on GitHub open the tab Actions, choose \"Google Sign-in (one time)\", tap Run workflow with the box empty.\n"
             "2. That run mails you both links whole by e-mail (subject \"[Reality Engine] Your two sign-in links\"): GitHub hides the client's name in its log, so no link in a run page works. Open link 1 from that mail, sign in, allow everything. The last page does not load; that is right. Copy its whole address. If the main key itself has ended, no mail can come: that same run then prints the links in two parts in its log, to put together without blanks.\n"
             "3. Run the same workflow again with that address in the box. The key comes to you by e-mail.\n"
             "4. Save it here under Settings, Secrets and variables, Actions, as G_REFRESH.\n"
             "5. The key that only sends mail ends with the password too: run the workflow with the word channel in the box, follow its second link from the mail that run sends you in the same way, and save that key as G_REFRESH_MAIL."),
    NO_ROAD: ("Your pipeline has an alarm that could not reach you",
              "The pipeline has an alarm for you, and neither WhatsApp nor e-mail took it. Open your dashboard: it stands at the top there, with what to do."),
    SHEET: ("Your pipeline stands still: it cannot read its Google Sheet",
            "For more than six hours the pipeline could not read its Google Sheet. Until it can, no film is made or posted. Its Google sign-in works.\n\n"
            "1. Open the Sheet on your phone. If it is not there, look into the bin of Google Drive and restore it. Gone for good? The page docs/OWNER_IF_SOMETHING_IS_GONE.md here says how it comes back from the weekly copy.\n"
            "2. If it opens, Google itself may be down: wait a day, it goes on by itself.\n"
            "3. If this still stands tomorrow: here on GitHub open the tab Actions, then the last red run named after the tick: its last lines say what Google answered."),
    BELL: ("Test bell: if your phone rang, all is well", "This is only a test of the alarm that rings through GitHub when nothing else reaches you. You need do nothing.")}
_OPEN_IT = "Open your dashboard: it stands at the top there, with what to do. This issue closes by itself once it is settled."
GH_SAYS.update({      # job 97 (1): the cards that must ring. The code's own words only: no figure of money, no name, nothing of the card's own text
    "recharge": ("Your pipeline needs money on one of its accounts", "One of the paid services the pipeline uses says its balance has run out or is about to. " + _OPEN_IT),
    "expiry": ("A key or a credit of your pipeline ends", "A key, a sign-in or a credit the pipeline needs ends soon or has ended. " + _OPEN_IT),
    "meta_key_renewal": ("The Facebook and Instagram key of your pipeline ends", "The key the pipeline posts to Facebook and Instagram with ends soon or has ended. " + _OPEN_IT),
    "credit_expiry": ("A free credit of your pipeline ends", "A free credit the pipeline works on ends soon or has ended. " + _OPEN_IT),
    "pipeline_stop": ("Your pipeline has stopped a step", "A step of the pipeline has stopped and waits for you. " + _OPEN_IT)})
WARN_ROADS = ("recharge", "expiry", "meta_key_renewal", "credit_expiry", "pipeline_stop")      # = PAUSE_TELLS: their issue is reopened when it comes back, and closed when no card of its kind is open
GH_SETTLES = "You need not close this: once it is settled, its title says so."

def _gh_call(method, path, body=None):
    """GitHub's issues with the job's OWN key alone (GH_ACTIONS_TOKEN; pipeline.yml's tick holds issues: write). Never the owner's key: GitHub mails nobody about what he wrote himself, and an issue of his starts jobs."""
    import requests
    r = requests.request(method, f"https://api.github.com/repos/{env('GH_REPO')}{path}", json=body, timeout=20,
                         headers={"Authorization": f"Bearer {env('GH_ACTIONS_TOKEN')}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    if r.status_code >= 300: raise RuntimeError(f"GitHub answered {r.status_code}")
    return r.json()

_GH_MARK = re.compile(r"<!-- alarm:(\w+)(?: settled:(\S+))? -->")
def _gh_mark(what, settled=""): return f"<!-- alarm:{what}{' settled:' + settled if settled else ''} -->"

def _gh_mine():
    """Our own alarms at GitHub: [(issue, its matter, "" or the hour of its last word when it is settled)]. Only what the workflow's own robot wrote: in a public repository anybody can write an issue that looks like one."""
    return [(i, m[1], m[2] or "") for i in _gh_call("GET", "/issues?state=all&sort=updated&direction=desc&per_page=100") or []
            if isinstance(i, dict) and "pull_request" not in i and (i.get("user") or {}).get("login") == GH_BOT and (m := _GH_MARK.search(str(i.get("body") or "")))]

def by_github(what, now=None):
    """Tell him this matter through its ONE issue, assigned to the owner of the repository: opened the first time, a line added after that. ONE FAULT = ONE MAIL: never within GH_AGAIN_H of its last word
    (GitHub keeps that hour: no Sheet and no store is needed), and a Sheet that cannot be read is not told again by its own issue while another of ours has just told him that all stands still.
    A list that cannot be read opens nothing. Never raises; True when GitHub took it."""
    if FAKE or not (env("GH_ACTIONS_TOKEN") and env("GH_REPO")): return False
    try:
        now = now or now_utc(); all_ = _gh_mine(); mine = [x for x in all_ if x[1] == what]; all_ = [x for x in all_ if x[1] != BELL]      # a test never keeps a real alarm quiet
        shut = bool(mine) and mine[0][0].get("state") != "open"      # job 104 (9): the newest issue of its kind is closed: a new card of its kind opens it again at once
        if any(now - (parse_iso(told or i.get("updated_at")) or now) < dt.timedelta(hours=GH_AGAIN_H) for i, w, told in (all_ if what == SHEET else mine) if not (shut and w == what)): return False
        title, words = GH_SAYS[what]; body = f"{words}\n\n{GH_SETTLES}\n\n{_gh_mark(what)}"; was = next((x for x in mine if x[0].get("state") == "open"), None) or (mine[0] if what in WARN_ROADS and mine else None)      # job 97 (1): ONE issue a kind, a closed one is opened again
        if not was: _gh_call("POST", "/issues", {"title": title, "body": body, "assignees": [env("GH_REPO").split("/")[0]]})
        else:
            n = int(was[0]["number"]); back = bool(was[2]) or was[0].get("state") != "open"; _gh_call("POST", f"/issues/{n}/comments", {"body": ("" if what == BELL else "It is back. " if back else "It still stands. ") + words})
            if back: _gh_call("PATCH", f"/issues/{n}", {"title": title, "body": body, **({"state": "open"} if was[0].get("state") != "open" else {})})
        log(f"the alarm {what} was told through GitHub", "WARN"); return True
    except Exception as e: log(f"the alarm {what} was not told through GitHub: {scrub(e)[:120]}", "WARN"); return False

def test_bell(now=None):
    """1 Jan 2027: nobody had ever seen the alarm at GitHub ring on his phone. Workflow Pipeline, started by hand with the box "bell": the tick rings ONCE by the real roads, GitHub (by_github, as the robot, assigned to
    him) and WhatsApp (wa.push), each at most once in GH_AGAIN_H hours; the next tick marks the issue settled (third_road; not closed: a closing is one more mail). Any other start rings nothing. Never raises."""
    if str(env("TEST_BELL") or "").strip().lower() != "true": return {}
    from whatifs import wa as WA
    now = now or now_utc(); out = {"github": by_github(BELL, now), "whatsapp": False}
    try:
        late = lambda r: not (t := parse_iso(r.get("ts"))) or now - t >= dt.timedelta(hours=GH_AGAIN_H)
        if all(late(r) for r in store().rows("WA_Outbox") if r.get("action_id") == BELL and r.get("wamid")):
            out["whatsapp"] = bool(WA.push("alarm", {"id": BELL, "kind": BELL, "text": "Test bell: if your phone rang, all is well. You need do nothing."}, now))
    except Exception as e: log(f"the test word by WhatsApp was not sent: {scrub(e)[:120]}", "WARN")
    log(f"test bell: GitHub {'rang' if out['github'] else 'did not ring'}, WhatsApp {'took the word' if out['whatsapp'] else 'sent nothing'} (each at most once in {GH_AGAIN_H} hours)"); return out

def sheet_down(now=None):
    """Asked by every job that fell of anything but a dead sign-in (cli.main): can the Sheet be read? The hour it first could not is kept outside of it, in the dashboard's store; a tick that finds it
    unreadable for SHEET_DOWN_H hours, for whatever reason, tells him through GitHub. Never raises."""
    if FAKE: return
    from whatifs import core as C
    try: C.settings(refresh=True); C.store().rows("Episodes"); reads = True
    except Exception: reads = False
    try:
        from whatifs import dash as D
        now = now or now_utc(); kv = D._kv()
        if kv is None: return
        since = parse_iso(kv.get(SHEET_KEY) or "")
        if reads:
            if since: kv.put(SHEET_KEY, "")
        elif since is None: kv.put(SHEET_KEY, iso(now))
        elif now - since >= dt.timedelta(hours=SHEET_DOWN_H): by_github(SHEET, now)
    except Exception as e: log(f"how long the Sheet cannot be read was not counted: {scrub(e)[:120]}", "WARN")

def unheard():
    """The open alarms that reached him on no road: no mail carried them (NO_MAIL) and WhatsApp's last word on them is no message, or one Meta could not deliver."""
    rows = [r for r in open_rows() if r.get("channel") == NO_MAIL and klass(r.get("kind")) == ALARM and not hushed(r)]
    if not rows: return []
    last = {x.get("action_id"): x.get("status") for x in store().rows("WA_Outbox") if x.get("wamid")}
    return [r for r in rows if last.get(r.get("id"), "failed") == "failed"]

def third_road(now=None):
    """At the end of every tick, in a pause too (cli tick): an alarm that reached him on no road goes to GitHub; what is healthy again is marked "Settled" there. A tick that got here has read its
    Sheet, so the sign-in works. SETTLED AND NOT CLOSED: GitHub mails him at a closing (its page Email notification headers, reason state_change), and one fault is one mail; a changed title is
    no reason for a mail there. Never raises."""
    if FAKE: return
    try:
        lost = any(r.get("kind") not in WARN_ROADS for r in unheard())      # job 97 (1): those kinds ring through their own issue, whatever road took them
        from whatifs import dash as D
        kv = D._kv()
        if kv is not None and kv.get(SHEET_KEY): kv.put(SHEET_KEY, "")
        if not (env("GH_ACTIONS_TOKEN") and env("GH_REPO")): return
        if lost: by_github(NO_ROAD, now)
        if few_on():
            told = [r for r in open_rows() if r.get("kind") in WARN_ROADS and r.get("tier") == "now" and r.get("channel") == "dashboard" and not r.get("delivered_at") and road(r) != BOARD and not hushed(r)]
            for k in sorted({r.get("kind") for r in unheard() + told} & set(WARN_ROADS)): by_github(k, now)      # 1 Jan 2027: under the law of few messages send() leaves these to this place; a balance, a key or a stop neither WhatsApp nor the mail took was told nowhere
        for i, what, settled in _gh_mine():
            if i.get("state") != "open" or settled or what not in GH_SAYS or what == NO_ROAD and (lost or S("CHANNEL_SHUT_AT")): continue
            if what in WARN_ROADS:      # job 97 (1): closed by the program once no card of its kind stands open
                if any(r.get("kind") == what for r in open_rows()): continue
                _gh_call("PATCH", f"/issues/{int(i['number'])}", {"state": "closed", "title": f"Settled, nothing to do. It was: {GH_SAYS[what][0]}", "body": f"This is settled, you need do nothing. If it comes back, this issue opens again.\n\n{_gh_mark(what, i['updated_at'])}"})
                log("an alarm at GitHub was closed: its cause is gone"); continue
            _gh_call("PATCH", f"/issues/{int(i['number'])}", {"title": f"Settled, nothing to do. It was: {GH_SAYS[what][0]}", "body": f"This is settled, you need do nothing. If it comes back, it is told here again.\n\n{_gh_mark(what, i['updated_at'])}"})
            log("an alarm at GitHub was marked settled: it is healthy again")
    except Exception as e: log(f"the alarms at GitHub were not looked at: {scrub(e)[:120]}", "WARN")
