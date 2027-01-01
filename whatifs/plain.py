"""The owner's plain words for every kind of card: a title, what his tap does, what it costs, what happens if he leaves it, and its place in "Needs you". See docs/CURRENT/SYSTEM.md."""
import json
import re

STOPS, APPROVE, MONEY, DEADLINE, OPEN = 1, 2, 3, 4, 5      # the order of "Needs you" (JOB 23 PART 1): what stops videos now; a made video waiting for Approve; money that will stop videos; a choice with a deadline; a choice with none
NOT_A_CHANGE = ("OK", "NOTED", "SEEN", "DISCUSS")          # a tap that only says "seen" or opens a talk changes nothing: such a card is for his information

HELD = "the video stays where it is; nothing goes out"
WAITS = "it waits for your tap; nothing else stops"
FREE = "nothing"

# kind -> (rank, title, tap, cost, leave). {video}: the video's title; {default}: what happens with no tap; {when}: its deadline in his time;
# {labels}: the card's own buttons. A rank of DEADLINE is OPEN for a card with no deadline. None = the rule's own words (see `words`).
TABLE = {
    # what stops videos now: the alarms
    "kids_flag": (STOPS, "A video is marked made for kids", "open the video and set who it is for", FREE, "it stays marked; it earns and reaches less"),
    "policy": (STOPS, "A YouTube policy question", "{labels}", FREE, "{default}"),
    "risk_lock": (STOPS, "Uploads are locked", "Open the uploads lets videos go up again", FREE, "no video goes up"),
    "risk_gone": (STOPS, "A video is gone from the channel", "I deleted it keeps uploads open; Close the uploads stops them until you open them", FREE, "{default}"),
    "uploads_private": (STOPS, "Uploads are kept private", "open the page and do the step it names", FREE, "new videos stay private"),
    "money_stop": (STOPS, "This month's budget is reached", "{labels}", "what you allow, from next month's money", "no new paid work until the 1st"),
    "pipeline_stop": (STOPS, "{stop}", "read it and do the step it names; {labels} closes the card", FREE, "{default}"),      # its name: notify.STAND, by its own matter
    "org_watchdog": (STOPS, "The watchdog stopped", "{labels}", FREE, "it is checked again at the next run"),
    "input_unread": (STOPS, "A message of yours was not read", "{labels}", FREE, "your message stays unread"),
    "viewer_distress": (OPEN, "A viewer under a film asked for help", "open the comment on the film if you want to look", FREE, "no reply was sent"),
    # what stops videos now: the holds
    "contract_hold": (STOPS, "{video} is held by a check", "{labels}", "Fix or Rewrite uses a little of the month's money; the other answers cost nothing", HELD),      # two senders, other buttons: his own labels
    "floor_hold": (STOPS, "{video} is held: a first-time viewer would leave", "Publish anyway sends it out; Drop it ends it", FREE, HELD),
    "look_hold": (STOPS, "{video} is held for its look", "Publish anyway sends it out; Drop it ends it", FREE, HELD),
    "hd_blocked": (STOPS, "{video} is kept private for a policy read", "open the page and read what it asks", FREE, "it stays private"),
    "door_private": (STOPS, "{video} has no pass from the film judge and is still on YouTube's clock", "open the page and set it to Private", FREE, "it can go public on its time"),      # T11 of job 26
    "api_audit": (STOPS, "Send YouTube's audit form", "open the form and send it", FREE, "new videos stay paused and private"),
    # a made video waiting for his Approve
    "special_review": (APPROVE, "{video} waits for your review", "{labels}", "Approve costs nothing; Remake makes a new one from the month's money", "{default}"),
    "special_ready": (APPROVE, "{video} is ready", "{labels}", "Approve costs nothing; Remake makes a new one from the month's money", "{default}"),
    "creative_review": (APPROVE, "Review {video}", "{labels}", FREE, "{default}"),
    "floor_eye": (APPROVE, "Watch {video} before it posts", "{labels}", FREE, "{default}"),
    "prepublic": (APPROVE, "{video}: one step before it goes public", "do the step it names, then tap Done", FREE, "{default}"),
    "end_screen": (APPROVE, "{video}: its end screen", "do the steps it names, then tap {labels}", FREE, "{default}"),
    "shorts_kept": (APPROVE, "A Short is kept back", "Post it sends it out; Keep it keeps it back", FREE, "it stays kept back"),
    # money that will stop videos
    "recharge": (MONEY, "A balance needs you", "recharge it on its own page, then type the new balance under Money{seen}", "what you add", "{default}"),
    "drive_full": (MONEY, "Your Google Drive is full", "make room in Drive", FREE, "no new Short is started until there is room"),
    "sheet_full": (DEADLINE, "Your Google Sheet is nearly full", "copy the Sheet, then delete the oldest rows of its fullest tab", FREE, "you are reminded next month"),
    "backup_bad": (DEADLINE, "A backup of your Google Sheet is not whole", "make a copy of the Sheet by hand: File, then Make a copy", FREE, "the next weekly backup is tested"),
    "film_changed": (STOPS, "YouTube changed one of your films", "look at it in Studio", FREE, "the other films go on"),
    "fact_wrong": (APPROVE, "A public Short says something wrong", "Take it down makes it private; Leave it keeps it public", FREE, "it stays public"),
    "budget_guard": (MONEY, "The budget guard spoke", "{labels}", FREE, "{default}"),
    "voice_budget": (MONEY, "Set the budget for a new voice", "{labels}", "the amount you set, from the month's money", "{default}"),
    "budget": (MONEY, "New tools wait for money", "{labels}", "the amount on the button, from the month's money", "{default}"),
    "budget_all": (MONEY, "Rs 20,000 a month for everything", "{labels} sets the month's money to Rs 20,000", "Rs 20,000 a month in all. {parts}", "{default}"),      # T27 of job 26: his one tap of TAP_FIGURES section 1
    "google_credit": (MONEY, "Your Google credit", "{labels}: tap it once the credit is there; it counts when Google's bill shows it", FREE, "{default}"),      # ruling 9 (a); P1 B
    "google_proof": (MONEY, "Does Google's bill show your credit?", "{labels}, from your dashboard", FREE, "{default}"),      # P1 B (finance.google_proof_card)
    # any other choice
    "org_lever": (DEADLINE, "A setting change needs your OK", "Approve makes the change; Reject keeps it as it is", FREE, "{default}"),
    "ypp_tier": (DEADLINE, "Apply for monetisation", "apply in YouTube Studio and accept its terms", FREE, "you are told again"),
    "bakeoff": (DEADLINE, "Pick the better model", "{labels}", FREE, "{default}"),
    "breakout": (DEADLINE, "A video is taking off", "{labels}", "the follow-ups come from the month's money", "{default}"),
    "expiry": (DEADLINE, "Something expires soon", "renew it on its own page, then tap Done", FREE, "it stops working on its date"),
    "meta_key_renewal": (OPEN, "{stop}", "follow the steps on this card", FREE, "{default}"),
    "build_ready": (DEADLINE, "A change to the pipeline is ready", "Merge puts it in; Reject drops it", FREE, "{default}"),
    "build_wait": (DEADLINE, "A change waits for next month's build money", "{labels}", "the amount on the button, from the build money", "{default}"),
    "ladder": (DEADLINE, "The next long video", "{labels}", FREE, "{default}"),
    "occasion": (DEADLINE, "An occasion special", "{labels}", FREE, "{default}"),
    "replan": (DEADLINE, "The week's plan", "Approve all starts it; Not now keeps the plan you have", FREE, "{default}"),
    "linkpack": (DEADLINE, "Link each Short to its long video", "add the links in YouTube Studio, then tap Done", FREE, "{default}"),
    "hit_lead": (DEADLINE, "A hit: send its viewers on", "set its Related video in YouTube Studio, then tap Done", FREE, "{default}"),      # JOB 65 part 5
    "studio_week": (DEADLINE, "Look into YouTube Studio", "look for a warning, a claim or a message, then tap All clear or what you found", FREE, "{default}"),      # JOB 65 part 6; 27 Dec 2026: the five taps
    "api_audit_wait": (STOPS, "Google's audit answer", "when Google approves, write approved in your Sheet, on the line the card names", FREE, "new videos stay paused"),
    "repair_waiting": (DEADLINE, "The pipeline's code needs a repair", "open its page and do what the card says, then tap Done", FREE, "the fault stays as it is"),
    "model_dead": (STOPS, "A model stopped working", "{labels}", FREE, "{default}"),
    "style_pick": (DEADLINE, "Pick the show's look", "tap the look you want", FREE, "{default}"),
    "visual_idea": (OPEN, "A visual idea", "{labels}", "Build it or Switch on uses the build money; Discuss and Park cost nothing", "{default}"),
    "maker_line": (DEADLINE, "Your line for {video}", "My line opens the box for your one sentence", FREE, "the video goes out without a line of yours"),
    "owner_verdict": (DEADLINE, "Your verdict on {video}", "Good or Not good teaches the pipeline", FREE, "{default}"),
    "org_stuck": (OPEN, "A department is stuck", "{labels}", FREE, "{default}"),
    "pin_comment": (DEADLINE, "Pin a comment", "pin it in YouTube Studio, then tap Done", FREE, "{default}"),
    "title_pick": (DEADLINE, "Pick the cover for {video}", "tap the title and picture you want", FREE, "{default}"),
    "short_title": (DEADLINE, "Pick the title of {video}", "{labels}", FREE, "{default}"),
    "script_preview": (DEADLINE, "A script preview", "Approve keeps it; Reject drops it", FREE, "{default}"),
    "sheets_review": (DEADLINE, "Character pictures", "{labels}", "Remake makes new pictures from the month's money", "{default}"),
    "voice_pick": (OPEN, "Voice samples", "{labels}", FREE, "{default}"),
    "voice_trial": (DEADLINE, "Pick the Shorts' voice", "{labels}", FREE, "{default}"),
    "audit_p0": (DEADLINE, "A serious audit finding", "{labels}", FREE, "{default}"),
    "wa_currency": (DEADLINE, "Your WhatsApp account is not in rupees", "say yes in your chat to a rupee account, then tap Done", FREE, "WhatsApp may not deliver from 1 January 2027; your dashboard and your e-mail carry everything"),
    "phone_lost": (STOPS, "If your phone is lost, stop WhatsApp", "{labels}", FREE, "WhatsApp answers stay on until you tap"),      # 27 Dec 2026
    "copyright_claim": (OPEN, "A film may carry a copyright claim", "look in YouTube Studio for a claim, then tap Seen", FREE, "{default}"),      # 27 Dec 2026
    "longcold_phone": (DEADLINE, "Put long films up from your phone", "tap it, and each long film comes to you to upload", FREE, "{default}"),      # 27 Dec 2026
    "post_film": (OPEN, "A film to post by hand", "put its file up as private; the pipeline writes the words and opens it", FREE, "{default}"),
    "cover_swap": (DEADLINE, "A second cover for {video}", "show the second cover, or keep the first", FREE, "{default}"),
    "duty": (OPEN, "A dated duty of yours", "do what it says, then tap Done", FREE, WAITS),
    "split": (DEADLINE, "How many Shorts this month", "{labels}", FREE, "{default}"),
    "clip_price": (DEADLINE, "A clip price changed", "{labels}", FREE, "{default}"),
    "scout_price": (DEADLINE, "A price changed", "{labels}", FREE, "{default}"),
    "scout_deprecated": (DEADLINE, "A model is retiring", "{labels}", FREE, "{default}"),
    "model_switch": (DEADLINE, "A model was switched", "{labels}", FREE, "{default}"),
    "model_plan": (DEADLINE, "A planned model switch", "{labels}", FREE, "{default}"),
    "model_new": (DEADLINE, "A newer model appeared", "{labels}", FREE, "{default}"),
    "model_upgrade": (DEADLINE, "A model test result", "{labels}", FREE, "{default}"),
    "model_preview_only": (DEADLINE, "Only a preview model is offered", "{labels}", FREE, "{default}"),
    "model_rerouted": (DEADLINE, "Another model answered", "{labels}", FREE, "{default}"),
    "platform_change": (DEADLINE, "A platform page changed", "{labels}", FREE, "{default}"),
    "advisor": (DEADLINE, "The advisor's note", "{labels}", FREE, "{default}"),
    "feature_b": (DEADLINE, "A change to leave or use", "{labels}", FREE, "{default}"),
    "watch_blind": (DEADLINE, "A check could not look", "{labels}", FREE, "{default}"),
    "text_model_new": (DEADLINE, "A new text model", "{labels}", FREE, "{default}"),
    "text_model_price": (DEADLINE, "A model's price is not known", "{labels}", FREE, "{default}"),
    "text_model_switch": (DEADLINE, "A text model switched", "{labels}", FREE, "{default}"),
    "text_model_back": (DEADLINE, "A text model went back", "{labels}", FREE, "{default}"),
    "api_drift": (DEADLINE, "A provider setting moved", "{labels}", FREE, "{default}"),
    "search_lost": (DEADLINE, "Web search stopped", "{labels}", FREE, "{default}"),
    "yt_quota": (STOPS, "YouTube's daily quota is used up", "{labels}", FREE, "uploads wait for tomorrow's quota"),
    "google_testing": (DEADLINE, "The Google sign-in expires", "open the page and renew it", FREE, "the pipeline stops when it expires"),
    "google_signin_dead": (STOPS, "The Google sign-in stopped", "open the page and sign in again", FREE, "the pipeline cannot read your Sheet"),
    "token_undated": (DEADLINE, "A key has no end date", "type its end date in your Sheet", FREE, "{default}"),
    "voice_gone": (DEADLINE, "A cast voice is gone", "{labels}", FREE, "{default}"),
    "clip_family_new": (DEADLINE, "A new clip model family", "{labels}", FREE, "{default}"),
    "push": (DEADLINE, "Push for more Shorts", "Start makes more Shorts this month; Keep present plan changes nothing", "the push's own money, shown on the card", "{default}"),
    "plan_turn": (DEADLINE, "The plan turns", "{labels}", FREE, "{default}"),
    "half_year": (MONEY, "After half a year: spend less?", "{labels}", "nothing more: the first button halves the month's money", "{default}"),
    "posting_rest": (DEADLINE, "Posting rests for now", "Post again now ends the rest; without it the Shorts wait and go out by themselves", FREE, "{default}"),
    "month_card": (MONEY, "What this month needs", "{labels}, from your dashboard", "only what you recharge yourself", "{default}"),
    "judge_small": (DEADLINE, "The film check needs you", "One tap runs the full check of the model that judges your films", "the check only, at most the sum the message names", "{default}"),
    "money_cell": (MONEY, "A sum in your Sheet cannot be read", "type it as digits in your Sheet, tab Settings", FREE, "{default}"),
    "paused_bad": (OPEN, "Everything is paused: a cell cannot be read", "type it again in your Sheet, tab Settings", FREE, "{default}"),
    "push_end": (DEADLINE, "Keep this pace of Shorts", "No end date keeps it; the other button lets it end on its day", "nothing more: the month's money limit stays as it is", "{default}"),
    "old_private": (DEADLINE, "An old video is kept private", "{labels}", FREE, "{default}"),
    "cold_start": (DEADLINE, "Shorts are not shown yet", "{labels}", FREE, "{default}"),
    # the dashboard's own cards (dash.py builds them, not a sender)
    "merge": (DEADLINE, "A change to the pipeline is ready", "Merge now puts it in; Reject drops it", FREE, "{default}"),
    "pick": (DEADLINE, "Pick the cover for {video}", "tap the title and picture you want", FREE, "A goes out"),
    "sheets": (DEADLINE, "Lock a character's portraits", "Lock these keeps them; Redo makes new ones", "Redo makes new pictures from the month's money", "{default}"),
    "films_and_money": (APPROVE, "{n} decisions about your films and your money, together", "each one below has its own tap", "what each one says", "each one does what it says itself"),      # CARDS 7: a busy week's decisions in one row
    "balance_empty": (STOPS, "{name} has run out", "recharge it on its own page, then tell the dashboard", "what you add", "new videos wait until it is recharged"),
    "balance_low": (MONEY, "{name} runs low", "recharge it on its own page, then tell the dashboard", "what you add", "{until_line}"),
}
DASH_KINDS = ("merge", "pick", "sheets", "balance_empty", "balance_low")      # rows the dashboard builds itself
BY_LINK = ("kids_flag", "uploads_private", "hd_blocked", "door_private", "api_audit", "recharge", "drive_full", "film_changed", "ypp_tier", "expiry", "meta_key_renewal", "google_testing", "google_signin_dead", "prepublic", "end_screen", "copyright_claim")      # a card whose act is one link he must open

def labels(row):
    """The card's own button labels, in order."""
    try: return [str(l) for l, _v in json.loads(row.get("buttons") or "[]")]
    except Exception: return []

def changes(row):
    """Does one of the card's buttons change something (a verb other than OK, Noted, Seen or Discuss)?"""
    try: btns = json.loads(row.get("buttons") or "[]")
    except Exception: return False
    return any(str(v).strip().split(" ")[0].upper() not in NOT_A_CHANGE for _l, v in btns if str(v).strip())

def _fill(t, vals):
    return re.sub(r"\{(\w+)\}", lambda m: str(vals.get(m.group(1), "")), t)

# 1 Jan 2027 (items 695 and 1882): what each answer does, in one short clause - read from the button's own verb. A card whose row of TABLE says only the names of its buttons says this in "Your tap"
MEANS = (("APPROVE SHEET", "these pictures are used"), ("APPROVE", "it goes out"), ("FLOOR DROP", "it is never posted"), ("FLOOR", "it goes out as it is"), ("HOLDREVIEW", "nobody sees it"), ("REMAKE", "it is made once more"), ("REWRITE", "its story is written again"), ("FIX", "only the weak part is made again"),
         ("REJECT", "it does not go in"), ("MERGE", "it goes in now"), ("UNPOST", "nobody sees it any more"), ("FACT DOWN", "nobody sees it any more"), ("DISCUSS", "a talk opens, nothing changes"), ("RESUME", "the pipeline starts again"), ("PAUSE", "nothing new is made or posted for a week"),
         ("PREVIEW", "the pipeline works with it from now on"), ("USENEW", "the pipeline works with it from now on"), ("KEEPNEW", "the new one stays"), ("WAIT1ST", "nothing is paid before the 1st"), ("WAIT", "nothing changes for now"), ("REST END", "posting starts again at once"), ("BREAKOUT NO", "no follow-up is made"),
         ("PART ON", "this part works and costs again"), ("TAKEBACK", "the change is taken out again"), ("STRATEGY UNDO", "the change is taken back"), ("DESK UNDO", "the change is taken back"), ("RISK MINE", "uploads stay open"), ("RISK CLOSE", "no film goes up until you open them again"), ("BUILD", "the pipeline writes this change"),
         ("PARK", "nothing is built"), ("DROP", "it is closed for good"), ("KEEP", "it goes on as it is"), ("TEST", "it is tried once, paid from the month's money"), ("BUDGETSET KEEP", "the month's money stays as it is"))

def means(row):
    """What each tap of this card does, one clause a button: "Approve: it goes out. Remake: it is made once more."; "" when one of its buttons is not described (its text then stands whole on the card)."""
    import json
    try: btns = [(str(l), str(v).strip().upper()) for l, v in json.loads(row.get("buttons") or "[]")]
    except (ValueError, TypeError): return ""
    out = [(l, next((w for stem, w in sorted(MEANS, key=lambda m: -len(m[0])) if v == stem or v.startswith(stem + " ")), "")) for l, v in btns]
    seen = [v in NOT_A_CHANGE or v in ("DONE", "RENEWED", "LINKED") for _l, v in btns]
    if not out or any(not w and not k for (_l, w), k in zip(out, seen)) or all(seen): return ""
    return " ".join(f"{l}: {w or 'nothing changes'}." for l, w in out)

OWN_TITLE = ("duty", "recharge")      # 1 Jan 2027: two duties stood under one title, "A dated duty of yours": what it is stands in the card's own first sentence

def own_title(row):
    """The card's own first sentence, when it is short enough for a title; else ""."""
    t = re.sub(r"^LATE - a duty of yours was due on [\d-]+ and is not done: ", "", " ".join(str(row.get("text") or "").split()))
    s = re.match(r"(.{8,80}?)(?:[.!]|(\?))(?= |$)", t)
    return s.group(1) + (s.group(2) or "") if s and "http" not in s.group(1) else ""

def words(row, now=None, **vals):
    """The row's plain words: {title, tap, cost, leave, rank}. `row` is a row of Owner_Actions (or a dashboard card with `kind`); `vals` add figures."""
    from whatifs import notify as NT
    from whatifs.core import parse_iso
    kind = str(row.get("kind") or "")
    rank, title, tap, cost, leave = TABLE.get(kind) or (STOPS if NT.klass(kind) in (NT.ALARM, NT.HOLD) else DEADLINE, NT.name(kind), "{labels}", FREE, "{default}")
    if kind == "post_film" and NT.long_card(row): tap = "follow the numbered steps on the card"      # JOB K16
    t = parse_iso(NT.deadline(row) if row.get("expires_at") else row.get("default_at") or "")
    default = str(row.get("default_action") or row.get("default_label") or "").strip().rstrip(".")
    lab = labels(row) or list((row.get("verbs") or {}).keys())
    v = {"stop": NT.headline(row), "video": NT.title_of(row.get("episode_id"), start=True) if row.get("episode_id") else "A video",
         "default": (f"at {NT.his_time(t)}: {default}" if t and default else default or ("it closes " + NT.his_time(t) if t else WAITS)),
         "parts": str(row.get("text") or "").partition(". ")[2],                       # MONEY SCREEN (his item 1014): the Rs 20,000 card's own parts, after its first sentence
         "when": NT.his_time(t) if t else "", "seen": "; Seen only puts the card away" if "Seen" in lab else "; then tap Done" if "Done" in lab else "", "labels": " or ".join(lab) if lab else "open it and read it", **vals}
    if rank == DEADLINE and not t: rank = OPEN
    out = {k: _fill(x, v).strip() for k, x in (("title", title), ("tap", tap), ("cost", cost), ("leave", leave))}
    if kind == "recharge" and default and not vals: out["leave"] = default      # it happens when the balance ends, not when the card does
    if row.get("dedupe_key") == "expiry|hiskey" and not vals: out.update(title=own_title(row), tap="make the new key on GitHub; the card closes by itself when it works", leave=default or out["leave"])      # it has ended already, and it has no Done (builds._his_key)
    if kind in OWN_TITLE and not vals: out["title"] = own_title(row) or out["title"]
    out["title"] = out["title"][:1].upper() + out["title"][1:]
    out["leave"] = out["leave"] or WAITS
    if tap == "{labels}" and not vals and (said := means(row)): out["means"] = said
    out["rank"] = rank
    return out
