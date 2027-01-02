"""The phone dashboard's data snapshot and its taps (never contains secrets, scripts or unreleased premises). See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import base64, datetime as dt, json, re, statistics
from whatifs.core import S, log, store, iso, now_utc, parse_iso, env, set_setting, scrub, FAKE

MODE_IDS = {"lean": "runway", "runway": "runway", "standard": "standard", "growth": "growth"}
SETTINGS_MAP = {"shorts_per_week": ("SHORTS_PER_WEEK", "week"), "localizations": ("LOCALIZATIONS_ON", "bool"), "affiliate_block": ("AFFILIATE_ON", "bool"),   # v12 V2c-b: standalone Shorts a week, 1 to 5 (the owner's own tap); v12 B9 (issue 102): the two entries the comment had swallowed
                "native_test_reminder": ("NATIVE_TEST_REMINDER_ON", "bool"), "visual_lab": ("VISUAL_LAB_ON", "bool"), "facts_watch": ("FACTS_WATCH_ON", "bool"),
                "shorts_series": ("SHORTS_SERIES_ON", "bool"), "hype_ask": ("HYPE_ASK_ON", "bool")}      # v12 B9 (step 8, miss 312): his two Partner Program switches - a tap is kept; nothing in production reads them yet
LATER = ()      # v12 B9 (RULINGS_U3b 1): the entries of SETTINGS_MAP whose cell is not in core.DEFAULTS yet - a tap answers "that switch arrives with a later release"; a name leaves this list the day its cell arrives (the list only shrinks)

# ------------------------------------------------------------------ snapshot
def _f(v, d=0.0):
    try: return float(v)
    except (TypeError, ValueError): return d

def _two():
    return S("TWO_SCREENS_ON", bool)

PRIVATE_LINE = "{name}: the text is in WhatsApp and your e-mail."      # v12 B-OWNER (PART 6): a row whose text holds a script or an unreleased premise
SPECIAL_LINE = "Your new {what} waits for your Approve. Remake makes a new one."      # item 596: a special's card names the thing and his tap, never its script; REVIEW1 A4: its film is "Watch it: <link>" right after, never "the link in your e-mail"
NOTES = {"department_line": "The department line is built. It speaks after about ten long videos: each of its five numbers needs 4 new videos against 6 before. It needs nothing from you.",          # R5-5 (4): where a row's batch has not landed the section says so
         "treasury": "The savings line is below. Once a month the recharge advice comes in your morning message: each balance, how long it lasts and one suggested top-up. It needs nothing from you.",      # FACE2 T5: the treasury has landed
         "features": "The feature watch comes after the launch. It needs nothing from you.",
         "appetite": "Each new long video is read every hour of its first 48 hours: its views, likes, comments and the viewers asking for more. It needs nothing from you.",      # FACE2 T5: it has landed; never a batch name
         "appetite_off": "The hourly reading of a new long video is switched off.", "treasury_off": "The monthly recharge advice is switched off; the top-up reminders reach you as before."}
SOURCE_KEYS = ("v", "value", "views", "inr", "pct")      # a number under one of these keys needs a non-empty `src` beside it (P13's lesson)

def _text(r, n=None):
    """v12 B-OWNER (PART 6): what a row of Owner_Actions shows on the dashboard - its text without tags, or, for a kind whose text holds a script or an
    unreleased premise (`notify.DASH_PRIVATE`), only the kind's plain name (a special's card: `SPECIAL_LINE`); its buttons still show. PATCH1 R2-M9b: an idea row shows up to 1,500
    characters (the words its BUILD tap builds, `route`), every other row 400, unless the caller names a length."""
    from whatifs import notify as NT
    n = (1500 if r.get("kind") in ("idea", "meta_key_renewal") or NT.long_card(r) else 400) if n is None else n
    film = NT.watch(r.get("text"))[1]; w = f" Watch: {film}" if film else ""      # K5 (MEND list): a card about a made film always shows its link - whole, after the words
    if r.get("kind") in ("special_ready", "special_review"): return SPECIAL_LINE.format(what=_special_what(r)) + (f" Watch it: {film}" if film else "")
    if r.get("kind") in NT.DASH_PRIVATE: return PRIVATE_LINE.format(name=NT.name(r.get("kind"))) + w
    t = "\n".join(NT.lines_of(r.get("text", "")))      # TOOLS PART B W1/W13: his card's lines, one a line (the page keeps them); a tag never glues two words
    return (NT.fit(NT.watch(t)[0], n, NT.labels(r)) + w) if film else NT.fit(t, n, NT.labels(r))      # W2: whole sentences; what a button does is never cut

def _special_what(r):
    """Item 596: what a special's card is, from its own Remake verb ("SPECIAL REMAKE <kind>", specials._await_review): "Short", "cast intro" or "special"."""
    try: verbs = [str(v) for _l, v in json.loads(r.get("buttons") or "[]")]
    except Exception: verbs = []
    kind = next((v.split()[2] for v in verbs if v.upper().startswith("SPECIAL REMAKE ") and len(v.split()) > 2), "")
    return {"short": "Short", "cast_intro": "cast intro"}.get(kind.lower(), "special")

def _builds(r):
    """PATCH2 O2: the words an idea row's "Build it" tap builds where the page sends it - ACT|<id>|<i>, the road WhatsApp's own card shares (wa.py
    440): notify.answer -> wa._idea_answer -> wa._idea_spec, the spec kept in the row's key - written as WhatsApp's card writes them ("Build this?
    <words>", whole). "" when the key holds no spec (the tap then builds the row's own text, which the card shows) or cannot be read (the tap builds nothing)."""
    from whatifs import wa as WA
    try: words = str(WA._idea_spec(r)[0])
    except Exception: return ""
    return "" if words == str(r.get("text", "")) else f"Build this? {words}"

def _verbs(r):
    """FINISHED BY FABLE (CB-7): the taps an OPEN row still offers, in the docket's shape {label: "ACT|<id>|<i>"} (`route` answers them); a closed row offers none.
    DASH1 L (4): nor does a row past its deadline (its default runs at the next tick, or it lapses)."""
    from whatifs import notify as NT
    if r.get("status") not in ("OPEN", "QUEUED") or NT.overdue(r): return {}
    try: btns = json.loads(r.get("buttons") or "[]")
    except Exception: btns = []
    return {str(lbl)[:24]: f"ACT|{r['id']}|{i}" for i, (lbl, _v) in enumerate(btns)}

LINK_RX = re.compile(r"https://[^\s<>\"')\]]+")
def _links(r):
    """FINISHED BY FABLE (CB-8): the https addresses a row's text holds, for the page's own link buttons (a card's `links`): one tap, never an
    address to copy by hand. None for a kind whose text the dashboard does not show (`notify.DASH_PRIVATE`); at most three."""
    from whatifs import notify as NT
    if r.get("kind") in NT.DASH_PRIVATE: return []
    out = []
    for u in LINK_RX.findall(re.sub(r"<[^>]+>", " ", str(r.get("text", "")))):
        u = u.rstrip(".,;:!?")
        if u not in out: out.append(u)
    return out[:3]

def _low_master(ch):
    """v12 F318: the dashboard's words for a master draft the judge scored under the floor - the same fact the masters' card says."""
    if not S("MASTER_FLOOR_ON", bool): return ""
    from whatifs import sheets as SH
    floor = S("MASTER_MIN_IDENTITY", float)
    for r in store().rows("Character_Sheets"):
        if r.get("character") == ch and r.get("expression") == "master" and str(r.get("status") or "").startswith("DRAFT"):
            sc = SH.status_score(r.get("status"))
            if sc is not None and sc < floor: return f" The judge scored this master {sc:.0f}/10 against your portrait, under {floor:.0f}/10: Redo remakes it."
    return ""

DEAD = ("KILLED", "DROPPED", "FAILED")      # FACE2 F9: the statuses of a film that never goes out

def _docket():
    from whatifs import notify as NT
    st = store(); cards = []; two = _two()
    from whatifs.notify import INFORM_KINDS
    for r in (NT.needs(st.rows("Owner_Actions")) if two else st.rows("Owner_Actions")):      # v12 B-OWNER: with the switch on the docket IS "Needs you" (PART 1), of any tier
        if two:
            if r.get("kind") in ("title_pick", "sheets_review") and not NT.cards_on(): continue      # PART 2: the dashboard builds these two cards itself, from Packaging_Tests and Character_Sheets (below)
        elif r.get("status") not in ("OPEN", "QUEUED") or r.get("tier") == "fyi" or r.get("kind") in INFORM_KINDS: continue      # v12 V4: what was done for him is not waiting
        btns = json.loads(r.get("buttons") or "[]")
        kind = r.get("kind"); verbs = {}
        if kind == "build_ready":
            m = re.search(r"#(\d+)", r.get("text", "")); n = m.group(1) if m else ""
            verbs = {"Merge now": f"MERGE|{n}", "Reject": f"REJECT|{n}"}; kind = "merge"
        else:
            verbs = {str(lbl)[:24]: f"ACT|{r['id']}|{i}" for i, (lbl, _v) in enumerate(btns)}
        exp = parse_iso(r.get("expires_at")); created = parse_iso(r.get("created"))
        renewal = kind == "meta_key_renewal"
        txt = _text(r) if two or renewal else re.sub(r"<[^>]+>", "", r.get("text", ""))[:1500 if r.get("kind") == "idea" else 400]
        if r.get("kind") == "idea": txt = _builds(r) or txt                  # PATCH2 O2: an idea card shows the words its tap (ACT) builds, whole
        late = two and NT.overdue(r)                                          # DASH1 L (4): past its deadline - no live tap, never "in now": what happens, in words
        tap = "" if late else NT.tap_words(r)                                # DASH1 B1: what each tap changes and costs, and what no tap means
        cards.append({"id": r["id"], "kind": kind, "title": txt[:90], "why": (txt if r.get("kind") == "idea" or two or renewal else txt[:400]) + (" " + tap if tap else ""),      # TOOLS PART B W2: `_text` cut it already, never half a sentence
                      "default_label": NT.overdue_words(r) if late else r.get("default_action") or "Nothing happens", "default_at": NT.deadline(r),
                      "window_h": round((exp - created).total_seconds() / 3600) if exp and created else 0, "verbs": {} if late else verbs,
                      **({"links": _links(r)} if two or renewal else {}), **({"overdue": True} if late else {})})
    return cards if two and NT.cards_on() else cards + _own_cards(st, two)      # CARDS 1: the docket is "Needs you", row for row; the two cards the page builds itself are his optional taps (`_optional`)

def _own_cards(st, two):
    """The two cards the dashboard builds itself: a film's cover pick, from Packaging_Tests, and a character's portraits, from Character_Sheets."""
    from whatifs import packaging as PK, notify as NT
    cards = []
    # title/thumbnail picks still open (before the 2-hour freeze)
    eps = {e.get("episode_id"): e for e in st.rows("Episodes")}
    by = {}
    for r in st.rows("Packaging_Tests"): by.setdefault(r.get("episode_id"), []).append(r)
    asked = {r.get("episode_id") for r in NT.open_rows() if r.get("kind") == "title_pick"}      # JOB 19 (12, job 16 C5): a cover he was asked to pick - one card on every face
    for ep, rows in by.items():
        if any(r.get("picked_by") == "owner" for r in rows): continue
        if two and ep not in asked: continue                                           # JOB 19 (12, C5): never asked (THUMB_APPROVAL_ON off, or its card closed) - not counted here alone
        e = eps.get(ep) or {}
        if str(e.get("status") or "").upper() in DEAD: continue                       # FACE2 F9: no cover to pick for a film that is killed, dropped or failed
        rows = list({r.get("variant"): r for r in rows}.values())                      # FACE2 F9: one card a film, each variant once - the newest set (a re-upload adds a set)
        dl = PK.pick_deadline(ep)
        if not dl or now_utc() >= dl: continue
        cards.append({"id": f"pick-{ep}", "kind": "pick", "title": "Pick the cover for " + str(e.get("title") or ep)[:60],
                      "why": "Three title and thumbnail pairs are ready. A is scheduled; your pick switches it before release.",
                      "default_label": "A goes out", "default_at": dl.strftime("%Y-%m-%dT%H:%M:%SZ"), "window_h": 34,
                      "options": [{"key": r.get("variant"), "label": str(r.get("title") or "")[:90], "detail": "", "thumb_text": str(r.get("thumb_text") or "")[:24],
                                   "hue": [20 + 60 * i, 200 + 20 * i]} for i, r in enumerate(sorted(rows, key=lambda x: x.get("variant", "")))],
                      "verbs": {"pick": f"PICK|{ep}|{{key}}"}})
    for r in st.rows("Character_Sheets"):
        if str(r.get("status") or "").startswith("DRAFT"):
            ch = r.get("character")
            if not any(c["id"] == f"sheets-{ch}" for c in cards):
                cards.append({"id": f"sheets-{ch}", "kind": "sheets", "title": f"Lock {str(ch).title()}'s portraits",
                              "why": "Locked portraits let this character appear on thumbnails and in scenes, always the same face." + _low_master(ch),
                              "default_label": f"Locks by itself after {S('SHEETS_DEFAULT_LOCK_H', float):g} h" if S("SHEETS_DEFAULT_LOCK_H", float) > 0 else "Stays a draft", "default_at": "", "window_h": S("SHEETS_DEFAULT_LOCK_H", float),
                              "verbs": {"Lock these": f"LOCKSHEETS|{ch}", "Redo": f"REDOSHEETS|{ch}"}})
    return cards

def _decided():
    """v12 V4: what was decided for him (kinds strategy and desk) - a list of its own ("Decided for you - tap to undo"), never in the count of open decisions."""
    from whatifs.notify import INFORM_KINDS
    if _two(): return _decided_two()
    out = []
    for r in store().rows("Owner_Actions"):
        if r.get("status") not in ("OPEN", "QUEUED") or r.get("kind") not in INFORM_KINDS: continue
        btns = json.loads(r.get("buttons") or "[]")
        out.append({"id": r["id"], "kind": "decided", "title": re.sub(r"<[^>]+>", "", r.get("text", ""))[:90], "why": re.sub(r"<[^>]+>", "", r.get("text", ""))[:400],
                    "default_label": r.get("default_action") or "It stays", "default_at": "", "window_h": 0, "verbs": {str(lbl)[:24]: f"ACT|{r['id']}|{i}" for i, (lbl, _v) in enumerate(btns)}})
    return out

def _decided_two(now=None):
    """v12 B-OWNER (PART 6, R17): "Decided for you" - the open STANDING_KINDS rows whose group is "decided" (strategy, decided_post: each with its Undo or
    "Take it down"), a repair that went live by itself (repair_back: "Take it back") and every row of any kind DEFAULTED in the last 48 hours ("ran by default": his silence decided it; a closed row has no button left).
    A desk or idea row is under his inputs, never here."""
    from whatifs import notify as NT
    since = ((now or now_utc()) - dt.timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%SZ"); out = []
    for r in store().rows("Owner_Actions"):
        k = r.get("kind")
        if r.get("status") in ("OPEN", "QUEUED") and (k in NT.STANDING_KINDS and NT.group(k) == "decided" or k == "repair_back") and not NT.stale(r, now): ran = False      # DASH1 B2: never one past CARD_OLD_DAYS
        elif r.get("status") == "DEFAULTED" and str(r.get("answered_at") or "") >= since: ran = True
        elif r.get("status") == "ANSWERED" and r.get("channel") == "self" and str(r.get("answered_at") or "") >= since: ran = True      # PK1: closed by itself, 48 hours
        else: continue
        btns = [] if ran else json.loads(r.get("buttons") or "[]"); txt = _text(r); tap = "" if ran else NT.tap_words(r)      # DASH1 B1
        out.append({"id": r["id"], "kind": "decided", "title": txt[:90], "why": txt + (" " + tap if tap else ""),      # TOOLS PART B W2: `_text` cut it at 400, never half a sentence
                    "default_label": NT.closed_label(r) if r.get("channel") == "self" else NT.ran_label(r) if ran else (r.get("default_action") or "It stays"),
                    "default_at": (r.get("answered_at") or "") if ran else "", "window_h": 0, "links": _links(r),
                    "verbs": {str(lbl)[:24]: f"ACT|{r['id']}|{i}" for i, (lbl, _v) in enumerate(btns)}})
    return out

STAY_MIN = 3      # v12 V4 (P13): a median of his own needs three Shorts read
TREND_N, TREND_BAND = 3, 0.05      # U3Q-260 (J11 F3): a tile's trend = the mean of its newest three readings against the three before; within 5% = steady
def _trend(v):
    """U3Q-260 (J11 F3): "up", "down" or "flat" from one tile's readings in the order first read (newest last); "" (no trend said) under 2 x TREND_N."""
    if len(v) < 2 * TREND_N: return ""
    new, old = sum(v[-TREND_N:]) / TREND_N, sum(v[-2 * TREND_N:-TREND_N]) / TREND_N
    return "flat" if abs(new - old) <= TREND_BAND * abs(old) else ("up" if new > old else "down")

def _progress():
    rows = store().rows("Analytics")
    views = sum(_f(r.get("views")) for r in rows)
    hours = sum(_f(r.get("views")) * _f(r.get("avg_view_sec")) for r in rows) / 3600
    seen = [r for r in rows if _f(r.get("views")) > 0]
    def tile(key, unit, label):
        v = [_f(r.get(key), None) for r in rows if r.get(key) not in (None, "")]
        v = [x for x in v if x is not None]                                              # U3Q-261 (J11 F4): nothing read is said, never shown as 0
        return ({"v": round(sum(v) / len(v), 2), "unit": unit, "good": "higher is better"} if v else {"v": "-", "unit": "", "good": "no reading yet"}) | {"label": label, "trend": _trend(v)}
    subs = sum(_f(r.get("subs")) for r in rows)
    shorts = [r for r in rows if str(r.get("days") or "").strip() and _f(r.get("views")) > 0 and str(r.get("engaged_views") or "").strip()]      # v12 V4 (P13): the Shorts' own readings (brain.ingest_shorts), in the order first read
    stay = [100.0 * _f(r.get("engaged_views")) / _f(r.get("views")) for r in shorts]
    from whatifs import scoreboard as SBD
    bar = SBD.bars(); bar_src = "72851" if str(bar.get("until") or "") else "12843009"                                     # the Partner Program's bar of today (YPP_BARS) and its page
    sb = SBD._rows()[-1] if SBD.can_tell() else None                                   # v12 B9 (step 8b): the row the card and the weekly head quote
    k = {"ctr": tile("ctr", "%", "Click-through"),
         "rel30": tile("ret30", "", "30-s hold"),
         "apv": tile("avg_view_pct", "%", "Average % watched"),
         "stay": ({"v": round(100.0 * sum(_f(r.get("engaged_views")) for r in shorts) / sum(_f(r.get("views")) for r in shorts)), "unit": "%",       # U3Q-258 (J11 F1): every Short's engaged views over every Short's views, not the last row
                   "good": f"your own median: {round(statistics.median(stay))}% over {len(stay)} Shorts"} if len(stay) >= STAY_MIN
                  else {"v": "-", "unit": "", "good": f"not enough Shorts yet ({len(stay)} of {STAY_MIN} read)"}) | {"label": "Shorts: engaged views per view (a proxy)", "trend": _trend(stay)},
         "subs1k": ({"v": round(subs / views * 1000, 2), "unit": "", "good": "rising is the goal"} if views else {"v": "-", "unit": "", "good": "no reading yet"})
                   | {"label": "Subs per 1,000 views", "trend": _trend([1000.0 * _f(r.get("subs")) / _f(r.get("views")) for r in seen])},
         "hours_week": {"v": round(hours, 1), "unit": " h", "label": "Watch hours (all videos)", "good": f"the bar: {int(bar['hours']):,} h of long videos in 12 months and {int(bar['subs']):,} subscribers (YouTube Help {bar_src})",
                        "trend": _trend([_f(r.get("views")) * _f(r.get("avg_view_sec")) / 3600 for r in seen])}}
    top = {"subs": int(subs), "watch_hours": round(hours), "shorts_views_90d": int(sum(_f(r.get("shorts_views")) for r in rows))}
    if sb:
        h, sh = SBD._num(sb.get("hours"), float), SBD._num(sb.get("shorts_90"), int)      # FIX-B9a (CR-B9 item 10): a blank reading keeps the Analytics value - never a false zero on his page
        top = {"subs": SBD._num(sb.get("subs"), int), "watch_hours": round(h) if h is not None else top["watch_hours"], "shorts_views_90d": sh if sh is not None else top["shorts_views_90d"]}
        if h is not None: k["hours_week"] = k["hours_week"] | {"v": round(h, 1), "label": "Watch hours (long videos, 12 months - the Scoreboard's reading)"}
        else: top["watch_hours_note"] = "Analytics, all videos - the Scoreboard's reading was blank"      # READERS_B9_sf 3: the meter says where its number came from
    return top | {
            "old_bar_deadline": "2027-01-31", "series_14d": [], "kpis": k}

def _cover():
    """v12 V4: the Claude credit lane's cover with STRATEGY_ON, the older money view without."""
    from whatifs import governor as G
    from whatifs.org import finance as FIN
    return FIN.cover() if FIN.on() else G.credit_cover_inr()

JUDGE_FORM = "D"                                     # STAGE 1 D11: the form stage 1 makes - the film judge's check writes THE ROW of this form (episode_id JUDGE-<form>)

def _felt_line():
    """No Short is paid before he felt a scene: the door's own line on the Videos card as long as it is so, "" once his cell SCENE_FELT_OK is TRUE."""
    from whatifs import publicdoor as PD
    return PD.FELT_LINE if PD.felt_lock() else ""

def _sheet_line():
    """JOB 30 E6: the figure's sheet on the Videos card - '' while stage 1 is off and once the sheet is filed (its address never reaches his page);
    else 'not yet set' with the reason the pipeline's last look left (SHORT_SHEET_NOTE), and what that means for him."""
    from whatifs import storyshort as STY
    if STY.on() or not S("STAGE1_FORM_D_ON", bool) or str(S("SHORT_SHEET_FILE") or "").strip(): return ""      # B13: no story waits for it
    why = str(S("SHORT_SHEET_NOTE") or "").strip().partition(" ")[2].strip() or "the pipeline has not looked for it yet"
    return f"The figure's sheet: not yet set ({why}). No Short in the new form is made until it is."

def _judge_line():
    """STAGE 1 D11: the film judge's ONE line on the Videos card, read from the NEWEST row its check wrote for the form (Feature_Ledger: the door's
    stage and feature, episode_id JUDGE-<form>) and decided by the door's own question (D12: publicdoor.judge_ready(form) - the page and the door
    never disagree): ready = 'checked on <his day>' with the row's own two numbers; anything else = 'not yet trusted' with the plain reason (not
    checked yet, the check did not pass, the judge changed since its check, a pass that left no numbers) and what that means for him. '' while
    stage 1 is off (STAGE1_FORM_D_ON) and when the record cannot be read just now (no claim either way). Never a number that is not on the row; the
    row's own codes never reach his page. JOB 36 item 3 (c) (JOB 35's mend 1; job 35 took M7 from the door to picking, and a set sized without
    picking's looks writes M7 "0/48"): the two numbers are THE DOOR's - M6, the pairs of our rejected films beside the pro that went to the pro, read only in the pairwise mark's
    own words ("k/n pairs to the pro"). PICKING (M5: a channel's hit above the same channel's flop) is said after it ONLY when the row's own evidence key
    "picking" is "pass" and M5's two numbers are on the row; the door does not read it, so nothing else may claim it. Main's judge fix (PR #27, merged
    by JOB 36): a pair seen in both orders is ONE decision, and M6 reads "k/n pairs to the pro, x to ours, a/b orders agree" - the line says k of n pairs."""
    from whatifs import storyshort as STY
    if STY.on() or not S("STAGE1_FORM_D_ON", bool): return ""      # no story waits for the judge of the old Short (as _sheet_line)
    from whatifs import publicdoor as PD
    try:
        rows = [r for r in store().rows("Feature_Ledger") if (r.get("stage"), r.get("feature"), r.get("episode_id")) == (PD.STAGE, PD.CALIBRATED, "JUDGE-" + JUDGE_FORM)]
        ready, why_r = PD.judge_ready(JUDGE_FORM) if rows else (False, "")
    except Exception as e: log(f"dashboard: the film judge's record could not be read ({type(e).__name__})", "WARN"); return ""
    not_yet = "Film judge: not yet trusted ({}). No new Short is made or posted until it is; Shorts not made are made up within the month."
    if not rows: return not_yet.format("it has not been checked yet")
    r = rows[-1]; t = parse_iso(r.get("ts"))                                       # the newest row = the last written, as the door reads it
    d = (t + dt.timedelta(hours=5, minutes=30)).date() if t else None; day = f"{d.day} {d:%b}" if d else "an unknown day"      # his day (India), as the page's other days
    if str(r.get("status") or "").strip().lower() != "pass" and not ready: return not_yet.format(f"its check on {day} did not pass")      # JOB 39 (the M4 caller patch): a row that failed on M4's design part alone is the door, once its design row passed (publicdoor.judge_ready)
    if not ready: return not_yet.format(why_r if ("design look" in why_r or "stills look" in why_r) else f"the judge has changed since its check on {day}")      # JOB 39: the design look's own reason (not proven yet, its proof failed, or changed since it), in its own plain words
    try: ev = json.loads(r.get("evidence") or "{}"); marks = ev.get("marks") or {}
    except (ValueError, AttributeError): ev, marks = {}, {}
    num = lambda k: re.match(r"\s*(\d+)/(\d+)", str(marks.get(k) or "") if isinstance(marks, dict) else "")
    m = re.match(r"\s*(\d+)/(\d+) pairs to the pro", str(marks.get("M6") or "") if isinstance(marks, dict) else "")      # THE DOOR's own number (JOB 36 item 3 c): the pro chosen beside our rejected films - never M7, which is picking's since job 35
    if not m: return not_yet.format(f"its check on {day} left no numbers to read")
    line = f"Film judge: checked on {day}: beside our rejected films it chose the pro Short in {m.group(1)} of {m.group(2)} pairs, each pair seen in both orders, and it failed every film of ours you turned down."
    p = num("M5") if ev.get("picking") == "pass" else None                         # picking is claimed only on the row's own word, with the row's own numbers
    return line + (f" It also ranked {p.group(1)} of {p.group(2)} top Shorts above the weaker Shorts of their own channels." if p else "")

PASS_STEPS = (("text", "script checks"), ("gate", "short gate"), ("stills", "pictures"), ("file", "finished file"), ("judge", "film judge"))      # STAGE 1B J8: shorts2.STEP_NAMES in his words

def _posts_line(now=None):
    """JOB 110 (1 Jan 2027): are our newest posts whole on their platforms (postlist.board_line)? It stands where the film judge's line stood while Shorts were not stories."""
    try:
        from whatifs import postlist as PLI; return PLI.board_line(now)
    except Exception as e: log(f"dashboard: the post list could not be read ({type(e).__name__})", "WARN"); return ""

def _pass_line(now=None):
    """STAGE 1B J8 (F12 part 4; DUET/F12_JUDGE_SIDE_19DEC.md gap 8): the month's pass rate per step of the Shorts, so every mend can be shown to work -
    counted from what the rows say, never estimated: each Short's own steps (Specials column steps, written by shorts2.step: '1' first try, 'm' after a
    mend, 'h' held or lost) and, for the film judge, its verdict rows (Feature_Ledger, publicdoor.VERDICT: the newest pass after a fail = after a
    remake). One plain line on the Videos card; '' when no Short of the month has a step on record or the record cannot be read just now."""
    now = now or now_utc(); mon = now.strftime("%Y-%m")
    try:
        rows = [r for r in store().rows("Specials") if r.get("kind") == "short" and str(r.get("ts") or "").startswith(mon)]
        tally = {k: [0, 0, 0] for k, _ in PASS_STEPS}
        for r in rows:
            try: st = json.loads(r.get("steps") or "{}")
            except ValueError: st = {}
            for k, c in (st.items() if isinstance(st, dict) else ()):
                if k in tally and k != "judge" and c in ("1", "m", "h"): tally[k]["1mh".index(c)] += 1
        ids, seen = {str(r.get("id")) for r in rows}, {}
        if ids:
            from whatifs import publicdoor as PD
            for r in store().rows("Feature_Ledger"):
                s = str(r.get("status") or "").strip().lower()
                if (r.get("stage"), r.get("feature")) == (PD.STAGE, PD.VERDICT) and str(r.get("episode_id")) in ids and s in ("pass", "fail", PD.COVERED): seen.setdefault(str(r["episode_id"]), []).append(s)
        for v in seen.values(): tally["judge"][(0 if set(v) == {"pass"} else 1) if v[-1] in ("pass", PD.COVERED) else 2] += 1
    except Exception as e: log(f"dashboard: the Shorts' pass rates could not be read ({type(e).__name__})", "WARN"); return ""
    parts = [f"{name} {a} of {a + b + c} first time" + (f", {b} after a mend" if b else "") + (f", {c} held" if c else "") for k, name in PASS_STEPS for a, b, c in [tally[k]] if a + b + c]
    return ("Shorts passed this month: " + "; ".join(parts) + ".") if parts else ""

def _whole_line():
    """PART B C10; THIRD PR T2 (the desk's ruling 1, 12 Dec 2026): the whole-story line under the month's money, read from cell WHOLE_CARRIED (formats.whole_carried
    writes it at each draw and at every tick, worked out by the month's plan at the real limit - never typed): 'Whole-story Shorts this month: the money carries
    N of M.' and, while N is under M, the ONE all-in figure a month that carries them all; when all are carried: '... the money carries all M.' (the figure
    leaves by itself) - '' when no whole story is wanted this month (M 0, the cell of another month, or format C at 0). One line on the page: no card, no button."""
    from whatifs import formats as FMT
    p = str(S("WHOLE_CARRIED") or "").split("|")
    try: n, m = (int(x) for x in p[0].split(" of ")); x = int(float(p[1] or 0))
    except (ValueError, IndexError): return ""
    if m <= 0 or p[2:3] != [now_utc().strftime("%Y-%m")] or not FMT.short_shares().get("C"): return ""
    from whatifs import costguard as CG                                               # THIRD PR T8 (WS9, C-b): once C's writing is measured, the line says it
    try: w = CG.write_inr("C")
    except Exception: w = {"measured": False}
    ws9 = f" Their writing is priced on its real bill: Rs {w['inr']:,.0f} a Short." if w.get("measured") else ""
    if n >= m: return f"Whole-story Shorts this month: the money carries all {m}." + ws9
    return f"Whole-story Shorts this month: the money carries {n} of {m}." + (f" Rs {x:,} a month for AI, services and GitHub's machines would carry all {m}." if x > 0 else "") + ws9

def _first_try():
    from whatifs import firsttry as FT, storytries as TRY
    parts = []
    try:
        if (x := FT.line()): parts.append(x)
    except Exception as e: log(f"dashboard: the line of the long films' first tries was not read: {scrub(e)[:120]}", "WARN")
    try:
        if (x := TRY.line()): parts.append(x)
    except Exception as e: log(f"dashboard: the line of the first tries was not read: {scrub(e)[:120]}", "WARN")
    return " ".join(parts)

def _money():
    from whatifs import governor as G
    try: spent = G.own_spend_inr()                                                     # v12 V4: his own money (= the list-price spend with STRATEGY_ON FALSE)
    except Exception: spent = 0.0
    from whatifs import face                                   # 1 Jan 2027: the old groups asked for a column Cost_Log does not have: nearly every rupee stood under "Other"
    mk = now_utc().strftime("%Y-%m"); lines = dict(face.spent_on())
    rev = {"affiliate": 0, "ads": None, "clients": 0}; typed_rev = G.has_typed_revenue(mk)
    for r in store().rows("Revenue_Log"):
        if typed_rev and G._estimate_row(r): continue      # he typed this month's revenue: its estimate counts nothing, here either
        if str(r.get("month", "")).startswith(mk):
            src = str(r.get("source") or "").lower(); key = "affiliate" if "affil" in src else ("ads" if "ad" in src or "youtube" in src else "clients")
            rev[key] = (rev[key] or 0) + _f(r.get("inr_received"))
    from whatifs import allin as AI                           # MONEY SCREEN (his item 1014): the tile and the tab say his whole Rs 20,000, part by part, from the one function
    try: whole = AI.month_parts()
    except Exception as e: log(f"dashboard: the month's Rs {AI.TOTAL:,} could not be read: {scrub(e)[:120]}", "WARN"); whole = {}
    try:                                                      # the desk's ruling (the count is never reduced): the reserve's read-out shows what of it bridges this month's plan
        br = G.yields().get("bridge")
        res_line = (f"Month's reserve: Rs {br['reserve_inr']:,.0f} of Rs {S('MONTH_RESERVE_INR', float):,.0f} holds this month's plan until your budget tap"
                    + (f"; every Short has at most {br['clip_s_max']:.0f} s of moving clip, not {br['clip_s_was']:.0f}" if br.get("clip_s_max") is not None else "")) if br else None
    except Exception: res_line = None
    return {"month_spend": round(spent), "cap": round(G.cap_inr()), "credit_cover": round(_cover()), "label": "AI and services", "all_in": AI.TOTAL,
            "all_in_line": AI.month_sum(), "tile": whole.get("tile", ""), "parts": whole.get("parts", []), "parts_head": f"Your Rs {AI.TOTAL:,} for {whole['month']}" if whole else "",
            "read_line": whole.get("read", ""),
            "reserve_line": res_line,
            "lines": [{"label": k, "inr": round(v)} for k, v in sorted(lines.items(), key=lambda x: -x[1]) ], "revenue": rev,
            "first_try": _first_try(),
            "whole": _whole_line(),                                                                     # PART B C10 hook: the whole-story line under the month's money
            "modes": _modes()}

def _modes():
    """The three spending modes his Money tab offers (his tap MODE). DASH1 C: each says what it makes from its own cells (RUNWAY_/STANDARD_/GROWTH_MAX_LONG_PER_MONTH,
    SHORTS_PER_MONTH) and, as every tap must, what the tap changes and what staying put means; with DASH_TIDY_ON FALSE the words as before."""
    if not S("DASH_TIDY_ON", bool):
        return [{"id": "lean", "name": "Runway", "cost": round(S("RUNWAY_CAP_INR", float)), "text": "One long film a week (Saturdays), Shorts kept, smaller research and chat caps."},
                {"id": "standard", "name": "Standard", "cost": round(S("BUDGET_CEILING_INR", float)), "text": "Two long films a week (Tue + Sat), Shorts, research and chat."},
                {"id": "growth", "name": "Growth", "cost": None, "text": "Standard plus a share of last month's revenue, capped by any month limit or your Rs 20,000 tap. Switches on by itself when revenue arrives."}]
    from whatifs import governor as G
    from whatifs import allin as AI; sh = G.shorts_plan(); most = lambda cell: G.max_long_videos() if G.long_first() else S(cell, int); stay = " A tap switches to this mode from now on, until you tap another; with no tap the mode you are in stays."
    return [{"id": "lean", "name": "Runway", "cost": round(S("RUNWAY_CAP_INR", float)), "text": f"At most {most('RUNWAY_MAX_LONG_PER_MONTH')} long films and {sh} Shorts a month, smaller research and chat." + stay},
            {"id": "standard", "name": "Standard", "cost": round(S("BUDGET_CEILING_INR", float)), "text": f"At most {most('STANDARD_MAX_LONG_PER_MONTH')} long films and {sh} Shorts a month, research and chat." + stay},
            {"id": "growth", "name": "Growth", "cost": None, "text": f"Standard plus a share of last month's revenue, capped by any month limit or your Rs {AI.TOTAL:,} tap: up to {most('GROWTH_MAX_LONG_PER_MONTH')} long films a month. It switches on by itself when revenue arrives, unless you tapped Runway or Standard. A tap here lets it switch by itself again."}]

HEALTH_NOTE = {"ok": "",
               "none": "No run has been read yet, so there is nothing to judge. This is not a green light.",
               "failed": "The health check itself could not be read this time. This is not a green light. It is read again on the next run."}

def _health():
    """CE-2 (CR-7-2): a reading that failed is SAID, never shown as health. `read`: "ok" = the runs were read and at least one was found; "none" = read,
    none found; "failed" = an error or a timeout. `note`: the plain words the page shows. `expiry_read`: False when the renewal dates were not read."""
    from whatifs import caretaker as CT
    out = {"expiring": [], "last_runs": [], "read": "ok", "expiry_read": True}
    try:
        out["last_runs"] = list(CT.last_runs() or [])
        if not out["last_runs"]: out["read"] = "none"
    except Exception as e: out["last_runs"] = []; out["read"] = "failed"; log(f"dashboard health: the runs could not be read ({type(e).__name__})", "WARN")
    try: out["expiring"] = list(CT.expiring() or [])
    except Exception as e: out["expiry_read"] = False; log(f"dashboard health: the renewal dates could not be read ({type(e).__name__})", "WARN")
    out["note"] = HEALTH_NOTE[out["read"]]
    out["wa_refused"] = ""                                                # U3Q-319 (R1-109, CR-4-2): a template Meta refused in the last 48 hours is said here
    try:
        since = (now_utc() - dt.timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%SZ")
        ref = [r for r in store().rows("WA_Outbox") if r.get("status") == "refused_template" and str(r.get("ts") or "") >= since]
        if ref: out["wa_refused"] = (f"WhatsApp: Meta refused the message template {len(ref)} time{'s' if len(ref) != 1 else ''} in 48 hours, the last at "
                                     f"{_his_time(ref[-1].get('ts'))}. Outside the 24-hour window WhatsApp is silent - the e-mail and this dashboard carry every alarm.")
        ref = [r for r in store().rows("WA_Outbox") if r.get("status") == "refused_send" and str(r.get("ts") or "") >= since]
        if ref: out["wa_refused"] = " ".join(x for x in (out["wa_refused"], f"WhatsApp: Meta refused {len(ref)} message{'s' if len(ref) != 1 else ''} in 48 hours, the last at {_his_time(ref[-1].get('ts'))}. The e-mail and this dashboard carry every alarm.") if x)
    except Exception as e: log(f"dashboard health: the WhatsApp outbox could not be read ({type(e).__name__})", "WARN")
    out["fb_wait"] = ""                                                   # K74: why the whole film waits for our Facebook page (release._fb_wait_note), said here and never by mail
    try:
        held = json.loads(S("FB_FILM_WAIT") or "{}")
        if S("FB_FILM_ON", bool) and held.get("why"): out["fb_wait"] = f"The whole film waits for our Facebook page since {_his_time(held.get('since'))}: {held['why']}. YouTube goes on as before."
        if not out["fb_wait"] and S("FB_FILM_ON", bool): from whatifs import release as REL; out["fb_wait"] = REL.fb_film_lost(now_utc())
    except Exception as e: log(f"dashboard health: the Facebook wait could not be read ({type(e).__name__})", "WARN")
    return out

def _lab():
    try:
        from whatifs import microscope as MS
        rules = MS.active_rules()
    except Exception: rules = []
    fmt = lambda r: {"text": str(r.get("text"))[:140], "effect": f"{float(r.get('effect') or 0) * 100:+.0f}% vs usual", "videos": int(float(r.get("videos") or 0))}
    return {"experiments": [], "boosters": [fmt(r) for r in rules if r.get("kind") == "booster"][:4], "killers": [fmt(r) for r in rules if r.get("kind") == "killer"][:4]}

# ------------------------------------------------------------------ v12 B-OWNER (PART 6): both screens show the same, and he sees the learning
# Every field below exists in both switch states (the page reads them: tests/test_v94b.py); with TWO_SCREENS_ON FALSE no row is read for them.
def _alarms(two):
    """The open rows of class ALARM, newest first (pinned first on Home): an incident with its count and the time of its newest firing."""
    from whatifs import notify as NT
    if not two: return []
    from whatifs.manage import paused
    rests = paused(); rows = [r for r in NT.open_rows() if NT.klass(r.get("kind")) == NT.ALARM and not NT.stale(r) and not _idle_stall(r, rests)]      # DASH1 L: one past its lapse is listed nowhere
    def said(r):                                                             # DASH1 L: a live alarm with taps says what each does and what no tap does, and when
        tap = "" if NT.tap_gone(r) else NT.tap_words(r); t = parse_iso(r.get("expires_at"))      # REST W3: a protective row keeps its taps while open
        on = f" Meanwhile: {str(r['default_action']).rstrip('.')}." if NT.stand(r) and r.get("default_action") else ""      # 24 Dec 2026: a stop says what goes on
        return on + ((" " + tap + (f" If you don't tap: {str(r.get('default_action')).rstrip('.')} {NT.his_time(t)}." if r.get("default_action") and t and not NT.overdue(r) else "")) if tap else "")
    return [{"id": r["id"], "kind": r.get("kind"), "name": NT.headline(r), "hushed": NT.hushed(r), "title": _text(r, 90), "text": _text(r) + (" " + NT.overdue_words(r) if NT.overdue(r) else "") + said(r), "count": int(_f(r.get("count"), 1) or 1), "last_at": r.get("last_at") or r.get("created") or "", "links": _links(r),
             "buttons": {} if NT.tap_gone(r) else {str(lbl)[:24]: f"ACT|{r['id']}|{i}" for i, (lbl, _v) in enumerate(json.loads(r.get("buttons") or "[]"))}}
            for r in sorted(rows, key=lambda x: str(x.get("created") or ""), reverse=True)]

WORKSHOP = ("api_drift", "text_model_price")      # 1 Jan 2027 (item 1882): notes of the workshop (a model's setting, a price page not read) that ask nothing: under Settled, never on the first screen

def _idle_stall(r, rests):
    """"No long video was made ... the pipeline tries again at every run" is not true in a pause: the page's head says Paused; after Resume the line is back while it lasts."""
    return rests and str(r.get("dedupe_key") or "").startswith("pipeline_stop|stall|")

INFO_MAX = 5      # JOB 23: "For your information - no tap" shows this many rows, newest first; older ones are under Settled
SETTLED_DAYS = 7      # JOB 23: Settled lists what closed in this many days, newest first

def _act_verbs(r):
    """The taps an open row offers on the page: {label: "ACT|<id>|<i>"}; a Merge card's own two; none once its deadline passed (a protective row keeps them)."""
    from whatifs import notify as NT
    if NT.tap_gone(r): return {}
    if r.get("kind") == "build_ready":
        n = (re.search(r"#(\d+)", r.get("text", "")) or [None, ""])[1]
        return {"Merge now": f"MERGE|{n}", "Reject": f"REJECT|{n}"} if n else {}
    try: btns = json.loads(r.get("buttons") or "[]")
    except Exception: btns = []
    return {str(lbl)[:24]: f"ACT|{r['id']}|{i}" for i, (lbl, _v) in enumerate(btns)}

def asks_him(r):
    """JOB 23 (the entry rule of "Needs you"): an open row, not settled (not past its lapse), of a kind that is his to decide (never the pipeline's own
    decisions or the desk's memos), that carries a tap that changes something or the one link he must act on."""
    from whatifs import notify as NT, plain as PL
    if NT.cards_on(): return NT.asks_him(r)                                  # CARDS 1: one rule on every screen
    k = r.get("kind")
    if r.get("status") not in ("OPEN", "QUEUED") or NT.stale(r) or NT.klass(k) == NT.INFORM or k in ("title_pick", "sheets_review"): return False
    if NT.tap_gone(r): return False
    return PL.changes(r) or (k in PL.BY_LINK and bool(_links(r)))

def _need_row(r):
    from whatifs import notify as NT, plain as PL
    kind = "merge" if r.get("kind") == "build_ready" else r.get("kind")
    w = PL.words(r)
    return {"id": r["id"], "kind": kind, **w, "due": NT.deadline(r), "created": r.get("created") or "", "verbs": _act_verbs(r), "links": _links(r), "text": _text(r)}

def recharge_key(r):
    """The key a provider's balance goes by on both screens: "bal:<its id on the page>", of a "recharge" row or of a balance row."""
    p = str(r.get("dedupe_key") or "").split("|", 1)[-1]
    return "bal:" + {"anthropic": "claude"}.get(p, p)

def low_rows():
    """CARDS 1: each balance that is EMPTY or LOW as a row of "Needs you", shaped as a row of Owner_Actions, so WhatsApp, the 18:00 list and the morning
    message count what the dashboard shows. It is no row of the Sheet: it is there while the balance is low and leaves with it. Never raises."""
    from whatifs import plain as PL
    rows = _section(_balance_rows); out = []
    for b in rows if isinstance(rows, list) else []:
        if b.get("state") not in ("EMPTY", "LOW"): continue
        day = parse_iso(f"{str(b.get('until') or '')[:10]}T00:00:00Z"); said = f"{day.day} {day:%b}" if day else ""      # his words for a day, never its code form
        w = PL.words({"kind": "balance_" + b["state"].lower()}, name=b["name"], until=said, until_line=_until_line({"until": said}))
        out.append({"id": "bal:" + b["id"], "created": "", "tier": "week", "kind": "balance_" + b["state"].lower(), "episode_id": "", "text": f"{w['title']}. {w['tap'][:1].upper() + w['tap'][1:]}. {b.get('url') or ''}".strip(),
                    "buttons": "[]", "default_action": w["leave"], "expires_at": "", "status": "OPEN", "dedupe_key": "bal:" + b["id"], "until": b.get("until") or "", "links": [b["url"]] if b.get("url") else []})
    return out

def _until_line(b):
    """What an empty or low balance does if it is left, in his words."""
    return f"it runs out about {b['until']}; then new videos wait" if b.get("until") else "when it runs out, new videos wait"

def _optional_list(two):
    """CARDS 6: his optional taps (`notify.optional`), each with the video or topic it belongs to: `of` = the id its row has in the list of videos ("" =
    no video), `title` = that video's title, else what it is about. The film's cover and the portraits are the two cards built here (`_own_cards`).
    None with the one rule off: the page then draws nothing of it."""
    from whatifs import notify as NT
    if not (two and NT.cards_on()): return None
    st = store(); own = _own_cards(st, two)
    titles = {str(r.get(k)): (str(r.get(k0) or ""), str(r.get("title") or "")) for tab, k0 in (("Episodes", "episode_id"), ("Specials", "id")) for r in st.rows(tab) for k in (k0, "yt_id") if r.get(k)}
    out = []; built = {c["id"] for c in own}; faces = any(c["kind"] == "sheets" for c in own)
    for r in sorted(NT.open_rows(), key=lambda r: str(r.get("created") or "")):
        if not NT.optional(r) or f"pick-{r.get('episode_id')}" in built and r.get("kind") == "title_pick" or faces and r.get("kind") == "sheets_review": continue      # their own card is drawn in their place
        ref, title = titles.get(str(r.get("episode_id") or ""), ("", ""))
        out.append({"id": r["id"], "kind": r.get("kind"), "of": ref, "title": title or NT.name(r.get("kind")), "name": NT.name(r.get("kind")), "text": _text(r, 300), "leave": str(r.get("default_action") or ""),
                    "at": NT.deadline(r), "verbs": _verbs(r), "links": _links(r)})
    for c in own:
        out.append({"id": c["id"], "kind": c["kind"], "of": c["id"][len("pick-"):] if c["kind"] == "pick" else "", "title": c["title"], "name": c["title"], "text": c["why"], "leave": c["default_label"], "at": c["default_at"],
                    "verbs": c["verbs"] if c["kind"] == "sheets" else {}, "links": [], "card": c if c["kind"] == "pick" else None})
    return out

def _needs_list(two):
    """JOB 23 (PART 1): the ONE "Needs you" list - every row `asks_him` lets in, the dashboard's own cover and portrait cards, and a balance that is
    EMPTY or LOW - each with its plain words (whatifs/plain.py) and its buttons, in his order: what stops videos now, a made video waiting for his
    Approve (soonest first), money that will stop videos (by its date), any other choice with a deadline (soonest first), choices with none."""
    from whatifs import plain as PL
    if not two or not S("NEEDS_LIST_ON", bool): return None
    out = []
    rows = _section(_balance_rows); bal = [b for b in (rows if isinstance(rows, list) else []) if b.get("state") in ("EMPTY", "LOW")]
    from whatifs import notify as NT, unwatched as UNW
    one = UNW.purse_names(NT.open_rows()); bal = [b for b in bal if b["id"] not in one and not (b["id"] == "claude" and b["state"] == "LOW" and any(str(r.get("dedupe_key") or "").startswith(f"recharge|{UNW.CLAUDE_KEY}|") for r in NT.waiting()))]; shown = {b["id"] for b in bal}      # 1 Jan 2027: the one card of a short month names its sellers
    one_rule = NT.cards_on(); listed = [r for r in NT.waiting() if r.get("kind") not in ("balance_empty", "balance_low")] if one_rule else store().rows("Owner_Actions")      # CARDS 1 and 7: the list every screen shows
    for r in listed:
        if one_rule and r.get("rows"):                                     # CARDS 7: a busy week's decisions in one row, each with its own taps
            out.append({"id": r["id"], "kind": r["kind"], **PL.words(r, n=len(r["rows"])), "due": r.get("expires_at") or "", "created": r.get("created") or "", "verbs": {}, "links": [], "text": "", "rows": [_need_row(x) for x in r["rows"]]}); continue
        if not one_rule and not asks_him(r): continue
        if r.get("kind") == "recharge" and {"anthropic": "claude"}.get(str(r.get("dedupe_key") or "").split("|", 1)[-1], str(r.get("dedupe_key") or "").split("|", 1)[-1]) in shown: continue      # its balance row says it, with the recharge link
        out.append(_need_row(r))
    for c in _docket():
        if c.get("kind") not in ("pick", "sheets"): continue
        w = PL.words({"kind": c["kind"], "default_label": c.get("default_label"), "default_at": c.get("default_at"), "episode_id": str(c["id"])[5:] if c["kind"] == "pick" else ""})
        if c["kind"] == "sheets": w["title"] = c["title"]
        out.append({"id": c["id"], "kind": c["kind"], **w, "due": c.get("default_at") or "", "created": "", "verbs": c.get("verbs") or {}, "links": [], "card": c})
    for b in bal:
        w = PL.words({"kind": "balance_" + b["state"].lower()}, name=b["name"], until=b.get("until") or "", until_line=_until_line(b))
        out.append({"id": "bal:" + b["id"], "kind": "balance", **w, "due": b.get("until") or "", "created": "", "verbs": {}, "links": [b["url"]] if b.get("url") else [], "fund": b["id"], "state": b["state"]})
    return sorted(out, key=lambda x: (x["rank"], x["due"] or "9999", x["created"]))

def _info_list(two, needs):
    """JOB 23: "For your information - no tap" - his open rows that ask nothing (no tap that changes something), newest first, at most INFO_MAX (an
    alarm or a held video among them always shows); never the pipeline's own decisions or the desk's memos. Returns (shown, older)."""
    from whatifs import notify as NT
    if needs is None: return None, []
    from whatifs.manage import paused
    ids = {n["id"] for n in needs}; rows = []; rests = paused()
    for r in store().rows("Owner_Actions"):
        k = r.get("kind")
        if r.get("status") not in ("OPEN", "QUEUED") or r["id"] in ids or NT.stale(r) or k in NT.STANDING_KINDS or k in ("title_pick", "sheets_review"): continue
        if NT.klass(k) == NT.INFORM and NT.group(k) in ("decided", "inputs"): continue
        if NT.cards_on() and NT.optional(r): continue                               # CARDS 6: it has a tap, and stands on its video's own row
        if r.get("kind") == "recharge" and asks_him(r): continue                    # its balance row is in the list
        if _idle_stall(r, rests): continue
        rows.append(r)
    rows.sort(key=lambda r: str(r.get("created") or ""), reverse=True)
    must = [r for r in rows if NT.klass(r.get("kind")) in (NT.ALARM, NT.HOLD)]
    shown = (must + [r for r in rows if r not in must and r.get("kind") not in WORKSHOP])[:max(INFO_MAX, len(must))]
    shown.sort(key=lambda r: str(r.get("created") or ""), reverse=True)
    item = lambda r: {"id": r["id"], "kind": r.get("kind"), "text": _text(r, 200) + (" " + NT.overdue_words(r) if NT.overdue(r) else ""), "at": r.get("created") or "", "links": _links(r)}
    return [item(r) for r in shown], [item(r) for r in rows if r not in shown]

def _settle_reason(r):
    """How Settled names what closed a row: his tap and where, his silence, or the matter settled by itself."""
    from whatifs import notify as NT
    st, ch, ans = r.get("status"), str(r.get("channel") or ""), str(r.get("answer") or "")
    if st == "DEFAULTED": return NT.ran_label(r)
    if st in ("LAPSED", "EXPIRED") or ch in ("self", "lapse", ""): return ans or "its time ended"
    try: lab = next((str(l) for l, v in json.loads(r.get("buttons") or "[]") if str(v).strip().upper() == ans.strip().upper()), "")
    except Exception: lab = ""
    said = f" {lab}" if lab else ""
    return {"dash": f"you tapped{said}", "sheet": "you answered in your Sheet"}.get(ch, f"you answered{said}")

def _settled_list(two, older, now=None):
    """JOB 23: "Settled" - every row closed in the last SETTLED_DAYS days by any route (his tap on any screen, his silence, the matter settled by
    itself), newest first, each with its reason; then the information rows older than the newest INFO_MAX."""
    from whatifs import notify as NT, plain as PL
    if older is None or not two: return None
    since = ((now or now_utc()) - dt.timedelta(days=SETTLED_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ"); out = []
    for r in store().rows("Owner_Actions"):
        if r.get("status") in ("OPEN", "QUEUED") or str(r.get("answered_at") or "") < since or r.get("kind") in NT.INFORM_KINDS: continue
        if NT.klass(r.get("kind")) == NT.INFORM and NT.group(r.get("kind")) == "inputs": continue
        out.append({"id": r["id"], "kind": r.get("kind"), "title": PL.words(r)["title"] if NT.klass(r.get("kind")) != NT.INFORM else _text(r, 90), "why": _settle_reason(r), "at": r.get("answered_at") or ""})
    out.sort(key=lambda x: x["at"], reverse=True)
    return out[:40] + [{"id": i["id"], "kind": i["kind"], "title": i["text"], "why": "for your information", "at": i["at"]} for i in older[:20]]

def _groups(two, now=None):
    """The eight groups of the morning message (`notify.GROUPS`), each its newest 20 rows by `notify.group_rows` - the rows WhatsApp's groups show.
    A row shows 300 characters of its text; PATCH2 O2: an idea row shows, whole, the words its "Build it" tap builds (`_builds`, else its own text)."""
    from whatifs import notify as NT
    if not two: return {g: [] for g in NT.GROUPS}
    tap = lambda r: (" " + NT.tap_words(r)) if _verbs(r) and NT.tap_words(r) else ""      # DASH1 B1: a row offered with its taps says what each does
    return {g: [{"id": r["id"], "kind": r.get("kind"), "text": ((_builds(r) or _text(r)) if r.get("kind") == "idea" else _text(r, 300)) + tap(r), "at": r.get("created") or "", "verbs": _verbs(r)}
                for r in NT.group_rows(g, now, limit=20)] for g in NT.GROUPS}

def _inputs(two):
    """His newest 20 inputs from every channel (tab Owner_Desk), each with its verdict as he reads it (`desk.SHOWN`) and its answer."""
    if not two: return []
    from whatifs.org import desk as DESK
    rows = sorted(store().rows(DESK.DESK), key=lambda r: int(_f(r.get("n"))), reverse=True)[:20]
    return [{"n": int(_f(r.get("n"))), "at": r.get("ts") or "", "text": str(r.get("verbatim") or ""), "verdict": DESK.SHOWN.get(r.get("verdict"), r.get("verdict") or ""),
             "answer": DESK._said(r) if r.get("how") else "", "channel": r.get("channel") or "sheet", **({"clock": DESK.clock(r)} if DESK.clock_on() else {})} for r in rows]

def _desk(two):
    """v12 B9 (step 7): the desk's one line and the memos' one line for the head of "Your inputs" (a memo at his level is "at your level", never "late")."""
    from whatifs.org import desk as DESK, memos as MEM
    if not two or not DESK.clock_on(): return {"line": "", "memos": ""}      # CODEREVIEW_B9_3 (test_v94b): the page reads S.desk.memos - the state carries it, empty when off (the page then shows "Kept word for word" and no memo line, as with {})
    s = MEM.stats(); return {"line": DESK.summary(), "memos": f"The organisation's memos: {s['live']} open, {s['overdue']} past their own clock, {s['with_owner']} at your level"}

def _older_rests():
    """K32: on the story road no older video is made, so the switches that move only those are not drawn (their cells stay)."""
    from whatifs import storyshort as STY
    return STY.on()

def _program(two):
    """v12 B9 (step 8, miss 312): his two Partner Program switches as the cells hold them (the page's switch rows); FALSE until he taps them."""
    return {"shorts_series": S("SHORTS_SERIES_ON", bool), "hype_ask": S("HYPE_ASK_ON", bool)} if two and not _older_rests() else {}

def _section(fn, *a):
    """One part of the learning or the plan; a part that fails says so and never stops the snapshot."""
    try: return fn(*a)
    except Exception as e:
        log(f"dashboard: a part of the snapshot is not available ({type(e).__name__})", "WARN"); return {"empty": "Not available right now."}      # FACE2 T2: the error's name is the log's

def _learning(two, learned):
    """What the channel learns: lessons (the snapshot's `learned`), research and observations with their source and date, experiments, and the notes of
    what lands with a later batch."""
    out = {"lessons": [], "research": {"topics": [], "outliers": [], "observations": []}, "experiments": [],
           "appetite": {"note": NOTES["appetite" if S("APPETITE_ON", bool) else "appetite_off"]}, "features": {"note": NOTES["features"]}, "department_line": {"note": NOTES["department_line"]}, "register": []}
    if not two: return out
    from whatifs import owner_view as OV
    from whatifs.org import risk as RISK
    out["register"] = _section(lambda: {"rows": sorted(RISK._risk_rows(__import__("whatifs.core", fromlist=["store"]).store()), key=RISK._score, reverse=True), "src": "Risks"})      # V4c step 12: the live register, by likelihood x damage
    if S("FEATURE_WATCH_ON", bool):                                                  # V4c step 16: what the feature watch classed (the note stays; the rows come beside it)
        from whatifs import facts_watch as FW
        out["features"] = {"note": "Each week the feature watch classes what changed on the platform pages; its rows are below.", **_section(lambda: {"rows": FW.recent(), "src": "Features"})}
    hot = _section(OV.hot_topics); obs = _section(OV.observations); xs = _section(OV.experiments)
    out["lessons"] = list(learned)
    out["research"] = {"topics": hot.get("topics") or [], "outliers": hot.get("outliers") or [], "observations": obs.get("items") or [],
                       "empty": " ".join(x for x in (hot.get("empty"), obs.get("empty")) if x)}
    out["experiments"] = xs.get("running") or []
    return out

def _plan(two, now=None):
    """The plan: the CEO's lines of today (`strategy.brief`) and the rule-based plan (`owner_view.strategy`), the next five slots (times only: a title
    not yet released is a premise), and the department line's note."""
    out = {"lines": [], "slots": [], "department_line": {"note": NOTES["department_line"]}, "dept_line": {}, "changes": {}, "scorecard": {}}
    if not two: return out
    from whatifs.org import risk as RISK
    out["dept_line"] = _section(lambda: dict(RISK.dept_line(), src="Analytics"))      # V4c step 9: the five numbers and the weakest link
    from whatifs import owner_view as OV
    from whatifs.org import strategy as STR
    from whatifs.manage import next_slots
    out["changes"] = _section(lambda: {"rows": STR.changes(now), "src": "Tickets, Cost_Log"})      # V4c step 10: every change of the month with its cost
    out["scorecard"] = _section(lambda: dict(STR.scorecard(now), company=STR.company_line(now)))      # V4c step 10: the month's scorecard and the company line
    brief = _section(lambda: {"lines": [x for x in str(STR.brief(now) or "").splitlines() if x.strip()]})
    rule = _section(OV.strategy)
    out["lines"] = (brief.get("lines") or []) + (rule.get("plan") or [])
    if S("DASH_TIDY_ON", bool):                                                  # DASH1 P: a few plain lines he reads in ten seconds; the CEO's full brief stays in its own tab and on WhatsApp
        out["lines"] = _section(lambda: {"lines": _plain_plan(now)}).get("lines") or []; out["department_line"] = {"note": ""}      # its note is a builder's line, not his
    try: out["slots"] = [] if OV.next_story(now) else [{"at": s.strftime("%Y-%m-%dT%H:%M:%SZ")} for s in next_slots(5)]
    except Exception as e: log(f"dashboard: the next slots are not available ({type(e).__name__})", "WARN")
    return out

def _plain_plan(now=None):
    """DASH1 P (his word of 13 Dec 2026: the plan read like a log): at most six plain lines read from the rows and cells the page already shows -
    this month's videos made of planned (`_videos`), the next slot and its topic, the next Short's topic (`owner_view.recommendations`, the
    pipeline's own order), the month's money used of its cap (`governor`), the push while it runs (`push.terms`). No markup, no internal counts."""
    from whatifs import allin as AI, governor as G, owner_view as OV, push as PU
    now = now or now_utc(); out = []
    m = (_videos().get("month") or {}); lg, sh = m.get("long") or {}, m.get("shorts") or {}
    from whatifs import storyshort as STY
    lf = G.long_first(); stories = not lf and bool(OV.next_story(now)) and not lg.get("done")                # the older long videos rest while the stories are made
    out.append("This month: " + ("" if stories else f"{lg.get('done', 0)} of {lg.get('plan', 0)} long {'films' if lf else 'videos'} and ") + f"{sh.get('done', 0)} of {sh.get('plan', 0)} Shorts made.")
    from whatifs import setfilm as SF
    b = SF.bar(now); step = next((x["name"] for x in (b or {}).get("steps", []) if x["state"] in ("now", "held")), "")
    if b and step: out.append(f"Long film '{b['title']}': {'held at' if any(x['state'] == 'held' for x in b['steps']) else 'now at'} {step}.")      # Job 61: the set's long film, one plain line
    rec = OV.recommendations(1); t = OV.today(now)
    idea = ((rec.get("next_cases") or [{}])[0]).get("premise") or ""
    slot = (t.get("next_slot") or {}).get("ist") or ""
    if slot: out.append(f"Next long video: {slot}" + (f" - {idea}." if idea else " - its topic is chosen before it is written."))
    if rec.get("shorts"): out.append(f"Next Short: {rec['shorts'][0].get('topic') or ''}.")
    out.append(f"Money this month: Rs {G.own_spend_inr():,.0f} used of Rs {G.cap_inr():,.0f} for AI and services. {AI.month_tile(now)}")
    if PU.on(now):
        w = PU.terms(now, max(1, S("SHORTS_PER_WEEK", int)), max(1, S("SHORTS_PER_MONTH", int)))[0]
        out.append(f"The push runs {PU.till()}: {'' if STY.on() else f'{w} Shorts a week, '}a winner followed daily.")
    y = _yardstick(now)                                                          # DASH1 Y: his 15-day yardstick, one line while it stands
    if y: out.append(y)
    return [l.replace("*", "") for l in out][:6]

def _big(n):
    """DASH1 Y: a count as he says it - 1 crore, 25 lakh, else 21,500."""
    n = int(n)
    if n >= 10_000_000 and n % 10_000_000 == 0: return f"{n // 10_000_000} crore"
    if n >= 100_000 and n % 100_000 == 0: return f"{n // 100_000} lakh"
    return f"{n:,}"

def _yardstick(now=None):
    """DASH1 Y (the yardstick he set, 13 Dec 2026): for FIRST15_DAYS days from the first public post dated on or after FIRST15_FROM, one line - the best
    post's views (the highest of the window's posts: Analytics `views` of a public long video by its Episodes `slot_et`, Specials `views_7d` of a
    posted Short by its `ts`) and the subscribers gained (Scoreboard `subs`: the newest row less the newest row dated on or before the first post's
    day) against FIRST15_VIEWS and FIRST15_SUBS; two more days a closing line; then nothing. Before the first post nothing. Rows only read."""
    days = S("FIRST15_DAYS", int); frm = str(S("FIRST15_FROM") or "").strip()[:10]
    if days <= 0 or not frm: return ""
    now = now or now_utc()
    posts = [p for p in _released_long(now) + _released_shorts() if parse_iso(p.get("at")) and (parse_iso(p["at"]) + dt.timedelta(hours=5, minutes=30)).date().isoformat() >= frm]
    if not posts: return ""
    first = min(parse_iso(p["at"]) for p in posts); d0 = (first + dt.timedelta(hours=5, minutes=30)).date()
    n = (_ist_today() - d0).days + 1
    if n > days + 2: return ""
    end = first + dt.timedelta(days=days)
    seen = [p["views"] for p in posts if parse_iso(p["at"]) < end and p.get("views") is not None]
    _SBD, rows, last = _sb(); base = [r for r in rows if str(r.get("date") or "")[:10] <= d0.isoformat()]
    subs = (last["subs"] - _SBD._num(base[-1].get("subs"), int)) if base and last.get("subs") is not None and _SBD._num(base[-1].get("subs"), int) is not None else None
    if n > days:
        return (f"Your first {days} days: best post {_big(max(seen)) + ' views' if seen else 'views not read yet'}"
                + (f", {_big(max(0, subs))} subscribers gained." if subs is not None else "."))
    return (f"Day {n} of {days}: your best post has {_big(max(seen)) + ' views' if seen else 'views not read yet'}"
            + (f"; the channel gained {_big(max(0, subs))} subscribers." if subs is not None else ".")
            + f" Your yardstick: {_big(S('FIRST15_VIEWS', int))} views on one post and {_big(S('FIRST15_SUBS', int))} subscribers by day {days}.")

def _owner_money(two, now=None):
    """The Money tab's new lines: his WhatsApp month (`costguard.owner_messages`, PART 8), the treasury's note and (v12 V4b step 10) the credit's field and (V4c step 14) the monthly savings line
    and (PR10) the month's GitHub machine time (`machine_time.reading`)."""
    out = {"whatsapp": {}, "treasury": {"note": NOTES["treasury" if S("RECHARGE_ADVICE_ON", bool) else "treasury_off"]}, "credit": {}, "savings": {"line": "", "src": "Cost_Log, Cache_Stats, Decisions"}, "machine": {"line": "", "tag": "", "src": ""}}
    try:
        from whatifs.org import finance as FIN
        out["savings"]["line"] = FIN.savings_line()                                  # v12 V4c step 14: the monthly savings line (snapshot field money.savings)
    except Exception as e: log(f"dash: the savings line could not be read: {str(e)[:120]}", "WARN"); out["savings"]["line"] = "the savings line could not be read"      # RUL-MU2fix 10
    try:
        from whatifs import machine_time as MT
        r = MT.shown(); out["machine"] = {"line": r["line"], "tag": r["tag"], "src": r["src"]}      # PR10: the Money tab's machine-time line (snapshot field money.machine)
    except Exception as e: log(f"dash: the machine time could not be read: {str(e)[:120]}", "WARN"); out["machine"]["line"] = "machine time could not be read"
    if two:
        from whatifs import costguard as CG
        out["whatsapp"] = {**_section(CG.owner_messages), "src": "Cost_Log (item whatsapp)"}
        out["credit"] = _section(_credit_field, now or now_utc())
    return out

def _credit_field(now):
    """v12 V4b step 10 (memo 3.10 THE REPORT (b)): the Money tab's field beside `costguard.lines_daily` - the two lines of the day (while the ring-fence is on) and, per OPEN
    Claude-credit line, what WILL lapse at the measured pace (`finance.line_state`); every dict carries its `src`."""
    from whatifs import costguard as CG
    from whatifs.org import finance as FIN
    src = "Cost_Log (provider anthropic) and CLAUDE_CREDIT_LINES"
    return {"daily": CG.lines_daily(now) if S("RING_FENCE_ON", bool) else "", "src": src,
            "lines": [{"until": ls["until"], "amount_inr": ls["amount_inr"], "spent_inr": ls["spent_inr"], "will_lapse_inr": ls["will_lapse_inr"], "behind_inr": ls["behind_inr"],
                       "state": ls["state"], "src": src} for ls in (FIN.line_state(now) if FIN.on() and S("CREDIT_BURN_ON", bool) else []) if ls["open"]]}

def unsourced(snap):
    """NEVER A NUMBER WITHOUT ITS SOURCE (P13's lesson): every dict in `learning`, `plan`, `groups` and the new parts of `money` that carries a number
    under v, value, views, inr or pct and no non-empty `src`."""
    bad = []
    def walk(x):
        if isinstance(x, dict):
            if any(isinstance(x.get(k), (int, float)) and not isinstance(x.get(k), bool) for k in SOURCE_KEYS) and not str(x.get("src") or "").strip(): bad.append(x)
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    for k in ("learning", "plan", "groups"): walk(snap.get(k))
    for k in ("whatsapp", "treasury", "credit", "savings"): walk((snap.get("money") or {}).get(k))
    for k in ("channel", "goal", "videos", "balances", "home"): walk(snap.get(k))                    # the phone panel's numbers (dashboard redesign)
    return bad

def _without(x, bad):
    """`x` with every dict of `bad` (by identity) taken out of the list or the dict that held it."""
    ids = {id(b) for b in bad}
    if isinstance(x, dict): return {k: _without(v, bad) for k, v in x.items() if id(v) not in ids}
    if isinstance(x, list): return [_without(v, bad) for v in x if id(v) not in ids]
    return x

def _scrubbed(x):
    """Every string of the snapshot through `core.scrub`: no key reaches the page."""
    if isinstance(x, dict): return {k: _scrubbed(v) for k, v in x.items()}
    if isinstance(x, list): return [_scrubbed(v) for v in x]
    return scrub(x) if isinstance(x, str) else x

def build_snapshot():
    from whatifs import governor as G, launch as LA
    from whatifs.manage import paused, next_slots
    st = store(); eps = st.rows("Episodes")
    nxt = sorted([e for e in eps if parse_iso(e.get("slot_et")) and parse_iso(e.get("slot_et")) > now_utc()], key=lambda e: e.get("slot_et"))
    nr = nxt[0] if nxt else None
    from whatifs import owner_view as OV
    if not nr and not OV.next_story():                       # while every Short is a story no hour of an older long video is promised
        try: s = next_slots(1)[0]; nr = {"episode_id": "", "title": "next film (not written yet)", "slot_et": s.strftime("%Y-%m-%dT%H:%M:%SZ")}
        except Exception: nr = None
    mode = G.budget_mode()
    lessons = [{"text": str(r.get("lesson"))[:200], "confidence": "medium", "loop": "medium"} for r in [r for r in st.rows("Lessons") if not str(r.get("applies_to") or "").startswith("maker:")][-5:]]
    rules = [{"text": str(r.get("rule"))[:200], "confidence": "high" if r.get("status") == "active" else "medium", "loop": "fast"} for r in st.rows("Playbook") if r.get("status") in ("active",)][-3:]
    two = (now_utc() - dt.timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%SZ")
    acks = [{"id": str(r.get("id") or ""), "verb": r.get("verb"), "at": r.get("ts"), "ok": str(r.get("ok")) == "TRUE", "note": str(r.get("note") or "")[:120]} for r in st.rows("Dash_Acks") if str(r.get("ts", "")) >= two]
    on = _two(); learned = (rules + lessons)[-6:]
    snap = {"generated_at": iso(),
            "engine": {"status": "paused" if paused() else "running", "mode": "lean" if mode == "runway" else mode, "owner_mode": "minimal",
                       "upload_lock": LA.lock_state() == "on",
                       "next_release": {"episode": nr.get("episode_id", ""), "title": str(nr.get("title") or "")[:90], "case_no": len([e for e in eps if e.get("yt_id")]) + 1,
                                        "slot_iso": nr.get("slot_et")} if nr else None},
            "docket": _docket(), "decided": _decided(), "progress": _progress(), "learned": learned,
            "lab": _lab(), "money": {**_money(), **_owner_money(on)},
            "health": _health(),
            "settings": {"shorts_per_week": None if _older_rests() else S("SHORTS_PER_WEEK", int),
                         "localizations": bool(S("LOCALIZATIONS_ON", bool)) if "LOCALIZATIONS_ON" in __import__("whatifs.core", fromlist=["DEFAULTS"]).DEFAULTS else False,
                         "visual_lab": bool(S("VISUAL_LAB_ON", bool)), "facts_watch": bool(S("FACTS_WATCH_ON", bool)),
                         "wa_answers": bool(S("WA_ANSWERS_ON", bool))},      # 27 Dec 2026: the page reads it for the phone-lost tap
            "acks": acks, "whatsapp": str(S("WA_BOT_NUMBER") or ""),
            "alarms": _alarms(on), "groups": _groups(on), "inputs": _inputs(on), "learning": _learning(on, learned), "plan": _plan(on), "desk": _desk(on), "program": _program(on)}      # v12 B-OWNER (PART 6)
    needs = _section(_needs_list, on); needs = needs if isinstance(needs, list) or needs is None else None      # JOB 23: the one list (None with its switch off)
    info, older = _info_list(on, needs)
    snap.update({"needs": needs, "info": info or [], "settled": (_settled_list(on, older) if needs is not None else None) or []})      # off: needs is null and the page draws the older Home; every field the page reads exists (test_v94b)
    opt = _section(_optional_list, on); snap["optional"] = opt if isinstance(opt, list) else []      # CARDS 6
    snap.update(panel(snap))                                                                 # the phone panel's sections (dashboard redesign)
    from whatifs import postpage as PP
    post = _section(PP.snapshot); post = post if isinstance(post, dict) and "empty" not in post else None      # HAND1: "Post this"; a part that fails is not there
    snap["home"] = {}
    if not on: return {**snap, "post": post}
    from whatifs import face; snap["home"] = face.home(snap.get("videos"))                    # 1 Jan 2027 (his item 1882): the first screen's answers
    bad = unsourced(snap)
    if bad:                                                                                  # a number without its source never reaches the page
        log(f"dashboard: {len(bad)} number(s) without a source were left out of the snapshot", "ERROR"); snap = _without(snap, bad)
    return {**_scrubbed(snap), "post": post}                                                 # HAND1: attached after the scrub: the words he copies go out exactly (postpage._clean)

def publish():
    """Write the snapshot to Cloudflare KV. Quiet no-op until the dashboard is set up (no CF secrets) or DASH_ON is off."""
    if not S("DASH_ON", bool): return False
    acc, ns, tok = env("CF_ACCOUNT_ID"), env("CF_KV_NAMESPACE_ID"), env("CF_KV_TOKEN")
    if not (acc and ns and tok) or FAKE: return False
    import requests, hashlib, os
    base = f"https://api.cloudflare.com/client/v4/accounts/{acc}/storage/kv/namespaces/{ns}/values/"
    page = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mission_control", "mission_control.html")
    if os.path.exists(page):                                       # the page itself (key app_html), only when it changed
        html = open(page, encoding="utf-8").read(); h = hashlib.sha256(html.encode()).hexdigest()[:16]
        if S("DASH_APP_HASH") != h:
            rp = requests.put(base + "app_html", headers={"Authorization": f"Bearer {tok}", "Content-Type": "text/html"}, data=html.encode(), timeout=30)
            if rp.status_code < 300: set_setting("DASH_APP_HASH", h)
    snap = build_snapshot()
    ok = _put_snapshot(_CFKV(acc, ns, tok), snap)
    _down(ok)
    if ok:
        try:
            from whatifs import digests as DGS; DGS.board_told()      # 1 Jan 2027: no morning message goes; what waited for its stamp is stamped here, once a day
        except Exception as e: log(f"what the dashboard told was not stamped: {scrub(e)[:120]}", "WARN")
    return ok

def _down(ok):
    """JOB 19 (9): the dashboard's store refusing every write is told to him ONCE - one row, delivered as its tier says, after DASH_DOWN_TELL_AFTER refused writes in
    a row (cell DASH_DOWN_COUNT; 0 = never told, as before). A write that goes clears the count, so a later outage is told again. Never raises."""
    try:
        after = S("DASH_DOWN_TELL_AFTER", int); n = S("DASH_DOWN_COUNT", int) or 0
        if ok or after <= 0:
            if n: set_setting("DASH_DOWN_COUNT", "0")
            if ok and after > 0 and n >= after:                    # list R: he was told - the note leaves once the store takes updates again
                from whatifs import notify as NT
                NT.close_key("dash_down", "the dashboard updates again")
            return
        n += 1; set_setting("DASH_DOWN_COUNT", str(n))
        if n == after:
            from whatifs import notify as NT
            NT.send("dash_down", f"Your dashboard is not updating: its store refused the last {n} updates, so it still shows the last numbers it got. "
                    "Videos and messages go on as before. If you do nothing, the dashboard stays as it is and updates again by itself once its store takes them.",
                    tier="now", default="the dashboard updates again by itself once its store takes the updates", dedupe_key="dash_down")
    except Exception as x: log(f"dashboard: the refused writes could not be counted ({type(x).__name__})", "WARN")

def _put_snapshot(kv, snap):
    """The ONE writer of the dashboard's snapshot (KV key `snapshot`): `publish` and the alarm that needs no Google (`alarm_on_top`, v12 DRIFT S8
    step 23) both write through it. True when Cloudflare took it."""
    code = kv.put("snapshot", json.dumps(snap, ensure_ascii=False).encode(), "application/json")
    if code >= 300: log(f"dashboard snapshot not written ({code})", "WARN"); return False
    return True

def alarm_on_top(row, kv=None):
    """v12 DRIFT S8 step 23: the dashboard half of notify.out_of_band - the LAST snapshot in KV re-published through `_put_snapshot` with `row` (the
    shape of `_alarms`) on top of its alarm list. It reads no Setting and no Sheet (the alarm is that they are gone); the next good snapshot is
    built from the Sheet and clears the row by itself. False when KV is not set up or holds no snapshot."""
    kv = kv if kv is not None else _kv()
    if kv is None: return False
    try: snap = json.loads(kv.get("snapshot") or "")
    except ValueError: return False
    if not isinstance(snap, dict): return False
    snap["alarms"] = [row] + [a for a in (snap.get("alarms") or []) if isinstance(a, dict) and a.get("id") != row.get("id")]
    return _put_snapshot(kv, snap)

# ------------------------------------------------------------------ taps
def encrypt(obj, key_b64=None):
    """As worker.js reads it (its decrypt): the relay key both sides hold."""
    import os
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    iv = os.urandom(12); ct = AESGCM(base64.b64decode(key_b64 or env("WA_RELAY_KEY"))).encrypt(iv, json.dumps(obj).encode(), None)
    return {"c": base64.b64encode(ct).decode(), "n": base64.b64encode(iv).decode()}

def decrypt(payload, key_b64=None):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = base64.b64decode(key_b64 or env("WA_RELAY_KEY"))
    return json.loads(AESGCM(key).decrypt(base64.b64decode(payload["n"]), base64.b64decode(payload["c"]), None))

def _ack(aid, verb, ok, note):
    store().append("Dash_Acks", [{"ts": iso(), "id": str(aid)[:64], "verb": str(verb)[:120], "ok": "TRUE" if ok else "FALSE", "note": str(note)[:300]}])

def route(verb):
    """(ok, note) for one dashboard verb."""
    parts = str(verb).split("|"); head = parts[0]
    from whatifs import notify as NT, preview as PV, builds as BD
    BD.ensure_registered()
    if head == "PICK" and len(parts) == 3: return True, str(PV.decide(f"PICK {parts[1]} {parts[2]}"))
    if head == "MODE" and len(parts) == 2 and parts[1].lower() in MODE_IDS:
        m = MODE_IDS[parts[1].lower()]
        if m == "growth":                                                    # REST W2: his tap on Growth hands the mode back to the revenue (no tap of his kept)
            set_setting("BUDGET_MODE", "standard"); set_setting("BUDGET_MODE_TAPPED", "FALSE")
            return True, "Growth switches on by itself when revenue arrives; until then the mode is Standard"
        return True, str(PV.decide(f"MODE {m.upper()}"))
    if head in ("MERGE", "REJECT") and len(parts) == 2 and parts[1].isdigit():
        return BD.tap(parts[1], head, "dash")      # K12 (MEND list): the card closes only when GitHub really merged or closed it; #1 never closes #10 to #19
    if head == "ACT" and len(parts) == 3:
        row = next((r for r in store().rows("Owner_Actions") if r.get("id") == parts[1]), None)
        if not row: return False, "that card is gone"
        btns = json.loads(row.get("buttons") or "[]")
        try: choice = btns[int(parts[2])][1]
        except (ValueError, IndexError): return False, "unknown button"
        out = NT.answer(parts[1], choice, who="dash")
        if out.startswith(NT.UNDONE): return False, out[len(NT.UNDONE):]      # THIRD PR T14 (Duet's F7): his tap did not do what it asked - "Not done: " and why
        return not out.startswith(NT.SETTLED), out      # REVIEW1 A11: a late tap changed nothing - "Not done: That was already settled: ..."
    if head in ("BUILD", "PARK") and len(parts) == 2:
        row = next((r for r in store().rows("Owner_Actions") if r.get("id") == parts[1]), None)
        if head == "PARK":
            if row: NT.answer(parts[1], "PARK", who="dash")
            return True, "parked"
        if not row: return False, "that idea is gone"
        spec = _text(row)                                                    # PATCH1 R2-M9b: what the card shows is what is built
        if row.get("kind") in NT.DASH_PRIVATE: return False, "that card cannot be built from the dashboard"
        ok = BD.request_build(spec, "feature")
        if row.get("kind") != "idea": NT.answer(parts[1], "BUILD", who="dash")
        elif row.get("status") in ("OPEN", "QUEUED"):                        # PATCH2 O1: ONE build a tap, of the words the card shows - the idea row is answered here as notify.answer
            store().update("Owner_Actions", "id", parts[1], {"status": "ANSWERED", "answered_at": iso(), "answer": "BUILD", "channel": "dash"})      # writes it; its handler (wa._idea_answer) would start a second build, of its key's words
        return ok, BD.said(ok)      # item 630 (TOOLS I2): a build the money door holds is said to wait for the 1st
    if head == "LINKED" and len(parts) == 2:
        for r in NT.open_rows():
            if r.get("kind") in ("linkpack", "link_pack") and r.get("episode_id") == parts[1]: NT.answer(r["id"], "LINKED", who="dash")
        return True, "marked as linked"
    if head == "LOCKSHEETS" and len(parts) == 2:
        n = 0
        for r in store().rows("Character_Sheets"):
            if r.get("character") == parts[1] and str(r.get("status") or "").startswith("DRAFT"):
                store().update_where("Character_Sheets", {"hash": r["hash"]}, {"status": "LOCKED", "approved_at": iso() + " (dashboard)"}); n += 1
        from whatifs import sheets as SH; SH.settle_review()             # JOB 19 (12, job 16 C2): the card leaves WhatsApp and the counts too
        return n > 0, f"{n} portrait(s) locked"
    if head == "REDOSHEETS" and len(parts) == 2:
        if S("MASTER_FLOOR_ON", bool) and any(r.get("character") == parts[1] and r.get("expression") == "master" and str(r.get("status") or "").startswith("DRAFT") for r in store().rows("Character_Sheets")):
            from whatifs import sheets as SH                                 # v12 F318: his Redo on a master's draft is the card's Remake - one road (sheets.decide)
            said = str(SH.decide(f"REDO SHEET {parts[1]} master")); return said.startswith("cleared"), said      # code review U1FIX-b (5): ok only when a live master was cleared
        return False,"Redo one expression with the email link 'REDO SHEET <NAME> <expression>' (lifetime image cap applies)"
    if head == "UNPOST" and len(parts) == 2 and _two():                      # v12 B-OWNER (PART 7): "Take it down" - private and his Hold, never a delete
        from whatifs import contract as CON
        said = CON.unpost(parts[1]); return "is private again" in said, said
    if head == "WALOST" and len(parts) == 1:                     # 27 Dec 2026: his phone is lost - stop WhatsApp answers at once (any road that reaches route may stop them; turning them back on is WABACK below, dashboard only)
        from whatifs import wa as WA
        WA.stop_answers(); return True, "WhatsApp answers are stopped: messages are read but not obeyed until you tap your dashboard"
    if head in ("PAUSE", "RESUME") and len(parts) == 1:
        if head == "RESUME":                                                 # FACE2 F3: Resume ends EVERY pause (his "Pause 7 days" too) - the one road of the policy card's Resume
            from whatifs import caretaker as CT
            return True, str(CT._policy_answer({}, "RESUME"))
        set_setting("PAUSED", "TRUE"); log("paused by the owner")
        try:                                                             # M9c: at once - a film due before the next tick must not slip out
            from whatifs.manage import hold_scheduled; hold_scheduled("paused by the owner")
        except Exception as x: log(f"the films were not held at the tap, the next tick holds them: {scrub(x)[:120]}", "WARN")
        return True, "paused"
    if head == "SET" and len(parts) == 3 and parts[1] in SETTINGS_MAP:
        key, kind = SETTINGS_MAP[parts[1]]
        from whatifs.core import DEFAULTS
        if parts[1] in LATER or key not in DEFAULTS: return False, "that switch arrives with a later release"
        val = parts[2]
        if kind == "bool": val = "TRUE" if val.lower() in ("true", "1", "yes", "on") else "FALSE"
        elif kind == "onoff": val = "on" if val.lower() in ("true", "1", "yes", "on") else "off"      # a cell read as on / off (UPLOAD_LOCK)
        else:
            try: val = str(max(1, min(5, int(float(val))))) if kind == "week" else str(max(0, min(4, int(float(val)))))
            except ValueError: return False, "not a number"
        if key == "WA_ANSWERS_ON" and val == "TRUE": return False, "WhatsApp answers come back on only with a tap on your dashboard, after its PIN"      # 27 Dec 2026: route serves WhatsApp too - it may stop answers, never resume them
        set_setting(key, val)
        if key == "UPLOAD_LOCK":
            if val == "off":                                                                     # FACE2 F5: his switch opened the uploads - the lock's alarms leave with it
                set_setting("UPLOAD_LOCK_META", "{}")
                NT.close_key("risk_lock|", "you opened the uploads", prefix=True); NT.close_key("uploads_private", "you opened the uploads")
            else:
                set_setting("UPLOAD_LOCK_META", json.dumps({"reason": "owner", "at": iso(), "stage": "manual"}))
        try:                                                                                     # v12 V4: his own tap on a portfolio key is a hand: the key is frozen
            from whatifs.org import strategy as STR
            if STR.on() and key in STR.PORTFOLIO: STR.hand(key, val)
        except Exception as e: log(f"dashboard: the hand on {key} was not recorded: {scrub(e)[:120]}", "WARN")
        return True, f"{key} = {val}"
    if head == "FUNDED" and len(parts) == 3: return funded(parts[1], parts[2])          # "I have recharged" (dashboard redesign)
    return False, "That action is not allowed."

CARD_RX = re.compile(r"[A-Za-z0-9_.:\-]{1,64}")      # the Worker's rule for the card a word was typed under (mission_control/worker.js, api/input)

def _input(msg, aid):
    """v12 B-OWNER (PART 6): the page's box ("Type anything") and the line under a card - his words go to his desk, word for word (`desk.take`, channel
    "dashboard", ref = this action's id, the card it was typed under); the Dash_Acks row holds the verb and "Saved as input N", never his words."""
    from whatifs.org import desk as DESK
    card = str(msg.get("card") or "")
    if card == "filmidea": return _film_idea(str(msg.get("text") or ""))
    n, _line = DESK.take(str(msg.get("text") or ""), "dashboard", ref=aid, card=card if CARD_RX.fullmatch(card) else "")
    return (True, f"Saved as input {n}") if n else (False, "nothing to save")

def _film_idea(words):
    """Row 14: his story idea from the page's field "My film idea" - comicidea.owner_idea's road (the same checks as every idea, marked his,
    older than every other so it is written first); the same road a "Film idea: ..." on WhatsApp takes through the desk."""
    from whatifs import comicidea as CI
    return CI.owner_idea(words)

def handle_action(payload_json):
    """repository_dispatch 'dash_action' entry point. Never prints the verb or any text (public logs, K32)."""
    try: msg = decrypt(json.loads(payload_json) if isinstance(payload_json, str) else payload_json)
    except Exception as e: log(f"dashboard action not readable ({type(e).__name__})", "WARN"); return False
    aid, verb = str(msg.get("id") or ""), str(msg.get("verb") or "")
    if any(r.get("id") == aid for r in store().rows("Dash_Acks")): log("dashboard action already handled"); return True
    try:
        if verb == "WABACK":                                     # 27 Dec 2026: only this road (a dashboard tap, after the Worker's PIN session) turns WhatsApp answers back on - route() itself refuses it everywhere else
            from whatifs import wa as WA
            WA.start_answers(); ok, note = True, "WhatsApp answers are on again"
        else: ok, note = _input(msg, aid) if verb == "INPUT" and _two() else route(verb)
    except Exception as e: ok, note = False, "not done: it stopped on an error. Tap it again in a few minutes"; log(f"dashboard action failed: {scrub(e)[:160]}", "WARN")      # REVIEW1 A8: the next step is said      # FACE2 T2: the error is the log's, never his note
    _ack(aid, verb, ok, note); log(f"dashboard action handled ({'ok' if ok else 'not done'})")
    try: publish()
    except Exception: pass
    return ok

class _CFKV:
    """CE-1b: the inbox keys of Cloudflare KV, listed, read and deleted with the token `publish` writes with (CF_KV_TOKEN); v12 DRIFT S8: `put`
    is the write `publish` and `alarm_on_top` share (it returns the status code)."""
    def __init__(s, acc, ns, tok): s.base, s.h = f"https://api.cloudflare.com/client/v4/accounts/{acc}/storage/kv/namespaces/{ns}", {"Authorization": f"Bearer {tok}"}
    def keys(s, prefix):
        import requests; r = requests.get(s.base + "/keys", params={"prefix": prefix, "limit": 1000}, headers=s.h, timeout=30); r.raise_for_status()
        return [k["name"] for k in r.json().get("result", [])]
    def get(s, key):
        import requests; from urllib.parse import quote; r = requests.get(s.base + "/values/" + quote(key, safe=""), headers=s.h, timeout=30); return r.text if r.status_code == 200 else None
    def raw(s, key):
        """A kept file as it is, in bytes; None = it is not there."""
        import requests; from urllib.parse import quote; r = requests.get(s.base + "/values/" + quote(key, safe=""), headers=s.h, timeout=120); return r.content if r.status_code == 200 else None
    def put(s, key, data, ctype="text/plain"):
        import requests; from urllib.parse import quote
        return requests.put(s.base + "/values/" + quote(key, safe=""), headers=dict(s.h, **{"Content-Type": ctype}), data=data, timeout=30).status_code
    def delete(s, key):
        import requests; from urllib.parse import quote; requests.delete(s.base + "/values/" + quote(key, safe=""), headers=s.h, timeout=30)

THUMB_RX = re.compile(r"^(EP[0-9]{6,14}|DRAFT[0-9]{6,14}|SH[0-9]{6,14}|BRK[0-9]{6,14})$")      # finish-7dec 19: the ids worker.js serves a picture for (/api/thumb/<id>/<A|B|C>)

def put_thumb(vid, path, key="A"):
    """finish-7dec 19 (02 item 596, 9b): the video's picture where the Worker serves it - KV `thumb:<id>:A`, the route /api/thumb/<id>/A of
    worker.js: the long video's chosen thumbnail, the Short's own cover (else its first frame). One write a video, at most 480 px on its long side,
    JPEG. Quiet where the dashboard is not set up (no Cloudflare lines, fake mode); never raises - a picture is never worth a video. True when
    Cloudflare took it."""
    kv = _kv()
    if kv is None or not THUMB_RX.match(str(vid or "")) or not path: return False
    try:
        import io, os
        if not os.path.exists(path): return False
        from PIL import Image
        im = Image.open(path).convert("RGB"); im.thumbnail((480, 480)); buf = io.BytesIO(); im.save(buf, "JPEG", quality=82, optimize=True)
        code = kv.put(f"thumb:{vid}:{key}", buf.getvalue(), "image/jpeg")
        if code >= 300: log(f"the picture of {vid} was not stored for the dashboard ({code}): its Recent row shows no picture", "WARN"); return False
        return True
    except Exception as e: log(f"the picture of {vid} was not stored for the dashboard ({scrub(e)[:120]}): its Recent row shows no picture", "WARN"); return False

def _kv():
    acc, ns, tok = env("CF_ACCOUNT_ID"), env("CF_KV_NAMESPACE_ID"), env("CF_KV_TOKEN")
    return None if (FAKE or not (acc and ns and tok)) else _CFKV(acc, ns, tok)

def _when(key, item):
    """CH-1 (FR-CE1b-1): the moment he gave a kept input, in milliseconds - a dash item's `ts` (the Worker's Date.now()), a WhatsApp message's `ts`
    (Meta's timestamp, in SECONDS); none or unreadable -> 0 (first, in KV's order)."""
    try:
        if key.startswith("inbox:wa:"): return float(((item.get("messages") or [{}])[0] or {}).get("ts") or 0) * 1000
        return float(item.get("ts") or 0)
    except (TypeError, ValueError, AttributeError): return 0.0

DRAIN_TRIES = 3                  # U1 fix 237 (J19-3): a kept key whose handling raised this many runs is passed over (kept) and named in one alarm
KEPT_MAX_H = 24                  # PATCH1 R2-L6: a kept tap or message older than this (a real clock time) is told to him and NOT done

def _told(aid, dkey):
    """PATCH2 O4: an alarm sent through notify.send is known to have reached him - its row (key `dkey`) reads back in Owner_Actions (both screens
    show it, and notify.alarm_retry pushes it until WhatsApp takes it), or its push went (a WA_Outbox row with its id and a message id). With
    TWO_SCREENS_ON `notify._alarm` never raises: a row the Sheet refused and a push that failed are only logged, so its return alone proves nothing.
    A read that fails is not known: False (the caller keeps what it would have dropped)."""
    try:
        if any(r.get("dedupe_key") == dkey for r in store().rows("Owner_Actions")): return True
        return bool(aid) and any(r.get("action_id") == aid and r.get("wamid") for r in store().rows("WA_Outbox"))
    except Exception: return False

def kept():
    """How many inputs of his the Worker still keeps (`inbox:` keys), for the tick's output: "?" when it cannot be counted - the drain job then runs as before."""
    try:
        kv = _kv(); return "?" if kv is None else str(len(kv.keys("inbox:")))
    except Exception: return "?"

def drain(kv=None, now=None):
    """CE-1b (R1-144 (b)): every input and message of his the Worker kept (`inbox:<id>`) before its dispatch is handled exactly once - a WhatsApp
    message through `wa.handle_inbound` (deduped by its id), the rest through `handle_action` (an acked id is skipped) - and its key deleted. A run
    that was cancelled, replaced, failed or stalled loses nothing. Never logs a word of his. Returns the number of keys handled.
    CH-1 (FR-CE1b-1): KV lists the keys by their random names, so the kept inputs are handled OLDEST FIRST by the moment he gave them (`_when`) -
    his last word stands; one whose handling raised stops the drain, and the later ones stay for the next run, which does them in order. The run
    drains BEFORE its own payload, so KV not answering never stops it: nothing is handled from KV, everything stays, the run does its own tap.
    PATCH1 R2-L6: a kept input given more than KEPT_MAX_H hours ago (a real clock time) and not already handled by its own run (Dash_Acks / WA_Chat) is NOT done - one input_unread row tells him, then its key
    is deleted (it is not counted as handled); a time that is not a real clock time (none, or a small number) is handled as before."""
    kv = kv or _kv()
    if kv is None: return 0
    now_ms = (now or now_utc()).timestamp() * 1000
    kept = []
    try: listed = [(key, kv.get(key)) for key in kv.keys("inbox:")]
    except Exception as e: log(f"the kept inputs were not read ({type(e).__name__}); they stay for the next run", "WARN"); return 0
    for key, val in listed:
        if val is None: continue
        try: item = decrypt(json.loads(val))                        # unreadable in this run (a wrong or missing key): the key STAYS - never deleted unhandled
        except Exception as e: log(f"a kept input was not readable ({type(e).__name__}); it stays for the next run", "WARN"); continue
        kept.append((_when(key, item), len(kept), key, val))
    n = 0
    try: tries = json.loads(S("DASH_DRAIN_TRIES") or "{}")                # U1 fix 237 (J19-3): the failed tries of each kept key
    except Exception: tries = {}
    tries = {k: v for k, v in (tries if isinstance(tries, dict) else {}).items() if any(k == x[2] for x in kept)}
    tries = {k: v for k, v in tries.items() if type(v) is int and 1 <= v <= DRAIN_TRIES}      # U1b finding 3 (ii): the cell is read into numbers ONCE, here - a value not a whole number from 1 to DRAIN_TRIES (a hand edit) counts as 0
    done = {}                                                          # PATCH1 R2-L6: the ids already handled by their own run (Dash_Acks, WA_Chat), read once, only when an old key is met
    def _handled_before(key):
        """True or False; None when its tab could not be read (PATCH2 O3: each tab is read on its own - one failed read never throws away the other)."""
        if not done:
            for tab, col, k in (("Dash_Acks", "id", "dash"), ("WA_Chat", "msg_id", "wa")):
                try: done[k] = {str(r.get(col)) for r in store().rows(tab)}
                except Exception: done[k] = None
        seen = done["wa"] if key.startswith("inbox:wa:") else done["dash"]
        if seen is None: return None
        return key[len("inbox:wa:"):] in seen if key.startswith("inbox:wa:") else key[len("inbox:"):] in seen
    for _t, _i, key, val in sorted(kept):
        if _t >= 1e12 and now_ms - _t > KEPT_MAX_H * 3.6e6 and _handled_before(key) is None:      # PATCH2 O3: not known whether its own run did it - neither done (too late)
            log("a kept input too old to act on could not be checked against its own run's record; it stays for the next run", "WARN"); continue      # nor told NOT done (he would give it again: twice)
        if _t >= 1e12 and now_ms - _t > KEPT_MAX_H * 3.6e6 and not _handled_before(key):      # PATCH1 R2-L6: a real clock time, older than a day, not done by its own run - never acted on this late
            hours = (now_ms - _t) / 3.6e6
            try:
                from whatifs import notify as NT
                aid = NT.send("input_unread", f"One tap or message you gave {hours:.0f} hours ago was kept while the pipeline could not run. It is too old to "
                              "act on safely, so it was NOT done. Give it again if you still want it.", tier="now", dedupe_key=f"input_unread|old|{key}")
            except Exception as e:                                         # not told: the key stays (never deleted untold); the next run tells him
                log(f"a kept input too old to act on was not told ({type(e).__name__}); it stays for the next run", "WARN"); continue
            if not _told(aid, f"input_unread|old|{key}"):                  # PATCH2 O4: notify._alarm never raises - deleted only when its alarm is known to have reached him
                log("a kept input too old to act on was not told (its alarm was neither written nor pushed); it stays for the next run", "WARN"); continue
            tries.pop(key, None)
            try: kv.delete(key)
            except Exception as e: log(f"a kept input too old to act on was not deleted ({type(e).__name__}); the next run finds it told", "WARN")
            continue
        try:
            if key.startswith("inbox:wa:"):
                from whatifs.wa import handle_inbound; handle_inbound(val)
            else: handle_action(val)
        except Exception as e:
            k_ = tries.get(key, 0) + 1                                     # no int() of the cell in here: a hand-edited cell never raises out of the drain (U1b finding 3 (ii))
            if k_ < DRAIN_TRIES:
                tries[key] = k_
                log(f"a kept input was not handled ({type(e).__name__}); it and the later ones stay for the next run", "WARN"); break
            if k_ > DRAIN_TRIES:                                           # U1b finding 3 (i): told already - passed over with no alarm, the cell unchanged, no write
                log(f"a kept input is passed over again ({type(e).__name__}); its alarm was sent", "WARN"); continue
            log(f"a kept input failed {k_} runs ({key}, {type(e).__name__}); it stays kept and is passed over, the later ones are handled", "WARN")      # FACE2 T2: its key and the error's name are the log's
            try:                                                           # ONE alarm - never a word of his, never a code name
                from whatifs import notify as NT
                aid = NT.send("input_unread", "One message you sent could not be read by the pipeline three runs in a row. It is kept, not lost, and your later messages "      # U1 J 237: the one
                              "are handled. If it mattered today, send it again in other words.", tier="now", urgent=True,                                                   # thing he can do; the key
                              dedupe_key=f"input_unread|{key}")                                                                                                            # stays for the repair; U1b finding 4: its own kind
                if _told(aid, f"input_unread|{key}"): tries[key] = DRAIN_TRIES      # U1b finding 2: the count reaches DRAIN_TRIES only when the alarm was SENT (PATCH2 O4: known to have reached him)
                else: log("the kept input's alarm was neither written nor pushed; it is owed, tried again at the next run", "WARN")
            except Exception as e2: log(f"the kept input's alarm was not sent ({type(e2).__name__}); it is owed, tried again at the next run", "WARN")
            continue
        tries.pop(key, None)
        try: kv.delete(key)
        except Exception as e: log(f"a handled input's key was not deleted ({type(e).__name__}); the next run finds it handled", "WARN")
        n += 1
    try:
        if json.dumps(tries, sort_keys=True) != (S("DASH_DRAIN_TRIES") or "{}"): set_setting("DASH_DRAIN_TRIES", json.dumps(tries, sort_keys=True))
    except Exception as e: log(f"the kept inputs' tries were not stored ({type(e).__name__})", "WARN")
    if n: log(f"dashboard inbox: {n} kept input(s) handled")
    return n


# ------------------------------------------------------------------ the phone panel (dashboard redesign, NOTES/DASHBOARD_REDESIGN/BRIEF.md)
# Six sections beside the old ones: channel, goal, videos, balances, events, switches. Each is built on its own (`_section`: one that fails says
# so and never stops the snapshot); every number carries its `src` (SOURCE_KEYS, `unsourced`); a number not read is None ("no data yet"), never 0.
RECHARGE = {"fal": ("fal", "", "https://fal.ai/dashboard/billing"),                 # the ONE table of the recharge pages; a Settings cell
            "google": ("Google", "", "https://aistudio.google.com/usage"),                       # RECHARGE_URLS ("fal=https://...,github=https://...")
            "claude": ("Claude", "", "https://platform.claude.com/settings/billing"),      # replaces any of them
            "github": ("GitHub", "", "https://github.com/settings/billing")}      # fal, Google, Claude: the addresses the reminders carry; GitHub: the brief's
FUND_CELLS = {"fal": "FAL_FUNDED_USD", "google": "GEMINI_FUNDED_USD", "claude": "ANTHROPIC_FUNDED_USD", "github": "MACHINE_LIMIT_USD"}      # "I have recharged" sets these from the balance he types (REVIEW1 A2); "I raised it" adds to GitHub's
FUND_MAX_USD = 1000.0
FUND_WORDS = "type the balance {whose} own page shows now, in US dollars"      # REVIEW1 A2: the ONE wording of what he types after a recharge (dashboard, top-up mail)
SETTINGS_MAP.update({"auto_reload": ("AUTO_RELOAD_ON", "bool"), "upload_lock": ("UPLOAD_LOCK", "onoff"),      # the switches the e-mails name (the desk's P1b notes)
                     "skip_below_bar": ("SKIP_IF_BELOW_BAR", "bool"), "character_theater": ("CHARACTER_THEATER_ON", "bool"), "wa_answers": ("WA_ANSWERS_ON", "bool")})      # 27 Dec 2026: off = his phone is lost; on again only by WABACK here (route refuses it)
_JOB_WORDS = {"tick": "The regular check", "learn": "The daily learning", "money": "The money check", "release": "Publishing", "trends": "The weekly trend scout",
              "brief": "The monthly brief", "setup": "Setup", "prready": "A change you ordered", "produce": "Making a video", "dash": "Your dashboard taps"}
_TAP_WORDS = {"PAUSE": "Pause", "RESUME": "Resume", "PICK": "a cover", "MODE": "a spending mode", "MERGE": "Merge", "REJECT": "Reject", "ACT": "an answer",
              "SET": "a switch", "FUNDED": "I have recharged", "BUILD": "Build it", "PARK": "Park", "LINKED": "Mark as done", "LOCKSHEETS": "Lock these",
              "REDOSHEETS": "Redo", "UNPOST": "Take it down", "UNDO": "Undo", "INPUT": "Send", "WALOST": "stop WhatsApp answers", "WABACK": "turn WhatsApp answers back on"}
_STEPS = ("Written", "Voiced", "Pictures", "Uploaded", "Scheduled", "Public")
_STAGE = {"PLANNING": 0, "VOICING": 1, "VISUALS": 2, "RESUMING": 2, "UPLOADED": 3,      # the join (LONG L5): a try the clock stopped cleanly is at its pictures
           "AWAITING_APPROVAL": 3, "HELD": 3, "HOLD_QC": 3, "STUCK_PRIVATE": 3, "SCHEDULED": 4, "LIVE1": 5, "LIVE": 5}

def recharge_urls():
    """The recharge page of each paid service: the table's address unless the cell RECHARGE_URLS names another https one for it."""
    out = {k: v[2] for k, v in RECHARGE.items()}
    for part in str(S("RECHARGE_URLS") or "").split(","):
        k, _, u = part.partition("="); k, u = k.strip().lower(), u.strip()
        if k in out and re.fullmatch(r"https://[^\s\"'<>]+", u): out[k] = u
    return out

def _dword(iso):
    """A date as he reads it: "12 Dec"."""
    try: d = dt.date.fromisoformat(str(iso)[:10]); return f"{d.day} {d:%b}"
    except ValueError: return str(iso)

def _ist_today():
    return (now_utc() + dt.timedelta(hours=5, minutes=30)).date()

def _change_7d(rows, key):
    """The newest reading minus the newest one at least 7 days older (Scoreboard rows, oldest first); None without both."""
    have = [r for r in rows if str(r.get(key) or "").strip() != ""]
    if not have: return None
    try:
        day = dt.date.fromisoformat(str(have[-1]["date"])[:10]); old = [r for r in have if str(r["date"])[:10] <= (day - dt.timedelta(days=7)).isoformat()]
        return round(_f(have[-1][key]) - _f(old[-1][key]), 1) if old else None
    except ValueError: return None

def _sb():
    from whatifs import scoreboard as SBD
    rows = SBD._rows(); last = rows[-1] if rows else {}
    num = lambda k, cast: SBD._num(last.get(k), cast) if last else None
    return SBD, rows, {"subs": num("subs", int), "hours": num("hours", float), "shorts": num("shorts_90", int)}

def _released_long(now=None):
    """The long videos that are public (a YouTube id and a slot already past), newest first, with their 72-hour views from Analytics (None = not read)."""
    now = now or now_utc(); st = store(); views = {}
    for r in st.rows("Analytics"):
        if str(r.get("views") or "").strip() != "": views[r.get("episode_id")] = _f(r.get("views"))
    eps = [e for e in st.rows("Episodes") if e.get("yt_id") and parse_iso(e.get("slot_et")) and parse_iso(e.get("slot_et")) <= now
           and str(e.get("status") or "").upper() in PUBLIC_LONG]                      # FACE2 F4: only a film that is really public (never killed, held, taken down or stuck private)
    old = [{"id": e.get("episode_id"), "kind": "long", "title": str(e.get("title") or "")[:90], "at": e.get("slot_et"), "views": views.get(e.get("episode_id")),
            "src": "Analytics (72-hour views)"} for e in sorted(eps, key=lambda e: str(e.get("slot_et")), reverse=True)]
    from whatifs import face                                    # 1 Jan 2027: a film of the channel that was replaced is no film of this one
    return sorted([x for x in _long_films(now) + old if face.ours(x["at"])], key=lambda x: str(x["at"]), reverse=True)

def _long_films(now):
    """Row 57: the posted long films (tab Specials, kind setfilm) as long videos, with the most views any tab counted for them (None = none counted yet)."""
    from whatifs import shown as SHOWN, lifetime as LIFE
    films = SHOWN.long_films(now)
    if not films: return []
    seen = {str(r.get("yt_id")): LIFE.counted(r) for r in store().rows(LIFE.TAB)}
    most = lambda r: max(_f(r.get("views_7d")) or 0, seen.get(str(r.get("yt_id")), 0)) or None
    return [{"id": r.get("id"), "kind": "long", "film": True, "title": str(r.get("title") or "")[:90], "at": iso(t), "views": most(r), "src": "Lifetime (views so far)"} for r, t in films]

PUBLIC_LONG = ("LIVE", "LIVE1")      # FACE2 F4: a long video's statuses once its release step saw it public (manage.release, recover_stuck, _give_up_stuck)

def _released_shorts():
    from whatifs import face
    rows = [r for r in store().rows("Specials") if str(r.get("kind") or "").lower() == "short" and r.get("yt_id")
            and str(r.get("status") or "").upper().startswith("POSTED")]      # FACE2 F4: a Short by its posted status (release.py writes POSTED with its YouTube id)
    return [{"id": r.get("id"), "kind": "short", "title": str(r.get("title") or "")[:90], "at": r.get("ts"),
             "views": _f(r.get("views_7d")) if str(r.get("views_7d") or "").strip() != "" else None, "src": "Specials (7-day views)"}
            for r in sorted(rows, key=lambda r: str(r.get("ts")), reverse=True) if face.ours(r.get("ts"))]

def _verdict(v, peers, kind=""):
    """One word against his own usual (the median of the same kind, at least 3 read): Strong, Good, Usual, Below; Waiting when not read yet. A Short under YouTube's first test is neither good nor bad, and no measure for others."""
    from whatifs.lifetime import STEP_TESTED
    if v is None: return "Waiting"
    low = STEP_TESTED if kind in ("short", "long") else 0      # K19 (29 Dec 2026): a long film too: 8 views against a usual 4 were called Strong
    if v < low: return "Not tested yet"
    read = [p for p in peers if p is not None and p >= low]
    if len(read) < 3: return ""
    med = statistics.median(read)
    if med <= 0: return ""
    r = v / med
    return "Strong" if r >= 1.5 else "Good" if r >= 1.0 else "Usual" if r >= 0.7 else "Below"

def _channel():
    from whatifs.core import channel_name
    SBD, rows, last = _sb(); mk = now_utc().strftime("%Y-%m")
    best = max((x for x in _released_long() if str(x["at"]).startswith(mk) and x["views"] is not None), key=lambda x: x["views"], default=None)
    day0 = rows[-1]["date"] if rows else ""
    pts = [[str(r["date"])[:10], SBD._num(r.get("subs"), int)] for r in rows if SBD._num(r.get("subs"), int) is not None
           and str(r["date"])[:10] >= (dt.date.fromisoformat(str(day0)[:10]) - dt.timedelta(days=27)).isoformat()] if day0 else []
    views, line = _views(SBD, rows, day0)
    return {"name": channel_name(), "src": "Scoreboard, Analytics", "read": str(day0)[:10], **line,
            "tiles": views + [{"id": "subs", "label": "Subscribers", "v": last["subs"], "change_7d": _change_7d(rows, "subs"), "unit": "", "empty": "Comes with the first daily reading", "src": "Scoreboard"},
                      {"id": "hours", "label": "Watch hours, 12 months", "v": last["hours"], "change_7d": _change_7d(rows, "hours"), "unit": " h", "empty": "Comes with the first daily reading", "src": "Scoreboard"},
                      {"id": "best", "label": "Best video this month", "v": best["views"] if best else None, "unit": " views", "title": best["title"] if best else "",
                       "empty": "Shows when a video of this month has its 72-hour views", "src": best["src"] if best else "Analytics (72-hour views)"}],
            "series": {"label": "Subscribers, last 28 days", "src": "Scoreboard", "points": pts}}

def _views(SBD, rows, day0):
    """finish-7dec 9a: the "views_28" tile and the daily views line, from the Scoreboard's views columns (scoreboard.keep -> ypp.views_28, one
    Analytics request a day). Only the newest row that carries them and is at most 2 days older than the newest row; else ([], {}): the page then
    draws nothing in their place (desk ruling R-A, 6 Dec) - an unknown is never shown as 0."""
    have = [r for r in rows if SBD._num(r.get("views_28"), int) is not None]
    if not have or not day0 or str(have[-1]["date"])[:10] < (dt.date.fromisoformat(str(day0)[:10]) - dt.timedelta(days=2)).isoformat(): return [], {}
    r = have[-1]
    try: pts = [[str(a)[:10], int(b)] for a, b in json.loads(str(r.get("views_days") or "[]"))]
    except (ValueError, TypeError): pts = []
    src = "YouTube Analytics" + (f", days to {dt.date.fromisoformat(pts[-1][0]):%d %b}" if pts else "")
    tile = {"id": "views_28", "label": "Views, last 28 days", "v": SBD._num(r["views_28"], int), "change_7d": _change_7d(have, "views_28"), "unit": "", "src": src}
    return [tile], ({"views_series": {"label": "Views a day, last 28 days", "src": src, "points": pts}} if pts else {})

# THIRD PR T8 (WS8; the research of 12 Dec 2026, NOTES/STEP1_WHAT_WINS/GAPS_CLOSED_12DEC.md row 7): the Programme's odds, said plainly and never promised
PROGRAMME_ODDS = ("Of 39 small channels like this one, counted in December 2026, 10 reached 1 million Shorts views in 90 days and 4 reached 10 million - "
                  "the Shorts pool's bar from 1 Feb 2027: about 1 in 10. That is what others reached, never a promise.")

def _goal():
    SBD, rows, last = _sb(); bar = SBD.bars(); allb = SBD._bars(); until = str(bar.get("until") or "")[:10]
    days = (dt.date.fromisoformat(until) - _ist_today()).days if until else None
    nxt = allb[allb.index(bar) + 1] if bar in allb and allb.index(bar) + 1 < len(allb) else None
    after = ""
    if nxt and until:
        d = dt.date.fromisoformat(until) + dt.timedelta(days=1)
        after = f"From {d.day} {d:%b %Y} the bar is {int(nxt.get('hours') or 0):,} watch hours or {int(nxt.get('shorts') or 0):,} Shorts views."
    pace = SBD.sub_pace(rows); eta = SBD.eta(last["subs"], int(bar.get("subs") or 1000), pace) if last["subs"] is not None else None
    mk = now_utc().strftime("%Y-%m")
    from whatifs import governor as _G; inc = _G.month_revenue(mk)      # typed rows, else the estimate - never both summed
    bars = [] if not rows else [
        {"id": "subs", "label": "Subscribers", "v": last["subs"], "of": int(bar.get("subs") or 0), "change_7d": _change_7d(rows, "subs"), "unit": "", "src": "Scoreboard"},
        {"id": "hours", "label": "Public watch hours of long videos, 12 months", "v": last["hours"], "of": int(bar.get("hours") or 0), "change_7d": _change_7d(rows, "hours"), "unit": " h", "src": "Scoreboard"},
        {"id": "shorts", "label": "Or: Shorts views, 90 days", "v": last["shorts"], "of": int(bar.get("shorts") or 0), "change_7d": _change_7d(rows, "shorts_90"), "unit": "", "src": "Scoreboard"}]
    return {"name": "YouTube Partner Programme", "deadline": until, "days_left": days, "after": after, "bars": bars,
            "pace": "Subscribers: the bar is reached." if eta == 0 else (f"Subscribers: about {eta} days at this pace." if eta else ""), "odds": PROGRAMME_ODDS,
            "income": {"inr": round(inc), "src": "Revenue_Log", "earning": inc > 0}}

def _life(vid):
    """Desk M1: the plain words on a video's life so far (lifetime.life); "" = not measured yet, or the tab could not be read - the list never falls with it."""
    from whatifs import lifetime as LIFE
    try: return (LIFE.life(vid) or {}).get("verdict", "")
    except Exception as e: log(f"dashboard: a video's life was not read: {scrub(e)[:120]}", "WARN"); return ""

def _videos():
    from whatifs import governor as G, freemotion as FM
    now = now_utc(); longs, shorts = _released_long(now), _released_shorts()
    eps = sorted([e for e in store().rows("Episodes") if parse_iso(e.get("slot_et")) and parse_iso(e.get("slot_et")) > now], key=lambda e: str(e.get("slot_et")))
    nxt = None
    if eps:
        e = eps[0]; at = _STAGE.get(str(e.get("status") or "").upper())
        steps = [{"name": n, "state": ("done" if i < at else ("held" if i == at and str(e.get("status")).upper() in ("HELD", "HOLD_QC", "STUCK_PRIVATE") else "now") if i == at else "")}
                 for i, n in enumerate(_STEPS)] if at is not None else []
        nxt = {"episode": e.get("episode_id", ""), "title": str(e.get("title") or "next film (not written yet)")[:90], "kind": "long", "slot": e.get("slot_et"), "steps": steps}
    from whatifs import owner_view as OV
    if not nxt:      # THE LONG FILM OF A SET has its bar while it is made, judged and sent (Job 61)
        from whatifs import setfilm as SF
        b = SF.bar(now); nxt = {"episode": "", "title": b["title"][:90], "kind": "long", "slot": "", "steps": b["steps"]} if b else None
    if not nxt:      # row 57: a long film that waits to be sent comes before the next Short
        from whatifs import publicdoor as DOOR
        w = next((r for r in reversed(store().rows("Specials")) if r.get("kind") == "setfilm" and not r.get("yt_id") and r.get("status") == DOOR.NO_VERDICT and DOOR.verdict(str(r.get("id")))[0] != "fail"), None)
        if w: nxt = {"episode": "", "title": str(w.get("title") or "")[:90], "kind": "long", "slot": "", "steps": []}
    if not nxt and OV.next_story(now): nxt = {"episode": "", "title": OV.next_story(now)[:90], "kind": "short", "slot": "", "steps": []}      # while every Short is a story: the next one, without an hour that nobody has promised
    recent = sorted(longs[:5] + shorts[:5], key=lambda x: str(x["at"]), reverse=True)[:5]
    films = [x for x in longs if x.get("film")]; rest = [x for x in recent if not x.get("film")]      # row 57: his long films stand first, three places at least when other videos fill the rest
    recent = (films[:max(3, 5 - len(rest))] + rest)[:5]
    for x in recent: x.update(verdict=_verdict(x["views"], [y["views"] for y in (longs if x["kind"] == "long" else shorts)], x["kind"]), life=_life(x["id"]),
                              thumb=f"api/thumb/{x['id']}/A" if THUMB_RX.match(str(x.get("id") or "")) else "")      # finish-7dec 19: the picture `put_thumb` stored; none stored -> the page drops the broken picture (its data-thumb error handler)
    sp = G.split(now)
    from whatifs.manage import MADE_STATUSES                                       # FACE2 F11: "done" on his page = films really made this month (the money door's own count is untouched)
    made = sum(1 for e in store().rows("Episodes") if str(e.get("slot_et") or "").startswith(now.strftime("%Y-%m")) and str(e.get("status") or "").upper() in MADE_STATUSES)
    if G.long_first(): made = G.long_videos_this_month(now)                        # long films first: the long story films made, not the older long videos
    making = max(0, G.long_videos_this_month(now) - made)                         # REVIEW1 A7: the money door's count less the made ones - one month, one count, told in two parts
    return {"month": {"long": {"done": made, "making": making, "plan": G.max_long_videos()}, "shorts": {"done": sp["made"], "plan": sp["plan"]},
                      "src": "Episodes, Specials; plan: the long videos of this spending mode and SHORTS_PER_MONTH; in the making: the money door's count of the month less the made ones"},
            "next": nxt, "recent": recent, "cost": {"long_inr": sp["long_inr"], "short_inr": sp["short_inr"], "src": "governor estimate"},
            "judge": _judge_line() or _posts_line(now),      # STAGE 1 D11: the film judge's line, under the month's two counts
            "passes": _pass_line(now),   # STAGE 1B J8: the month's pass rate per step
            "figure": " ".join(x for x in (_felt_line(), _sheet_line(), FM.line()) if x)}     # why no Short is made: he has not felt a scene yet | JOB 30 E6: the figure's sheet, while it is not set - and why; the free machines' own trouble, one line a month, gone when it is over

def github_state(r):
    """JOB 23: the GitHub balance's word from what is left NOW (machine_time.reading `r`): EMPTY only when nothing is left or a job of his waits for
    machine time now; LOW when what is left is under the clock's share until the month renews; else OK. A "held" message sent earlier this month no
    longer keeps it EMPTY (the once-a-month rule for the messages themselves stays in machine_time)."""
    try: waiting = bool(json.loads(S("MACHINE_HELD_BUILDS") or "[]"))
    except Exception: waiting = False
    if waiting: return "EMPTY"
    wall = r.get("wall"); return balance_word(r["left"], (wall - _ist_today()).days if wall else None, r["left"] < float(r.get("reserve") or 0.0))

def balance_word(v, days, low=False):
    """MONEY SCREEN C2 (help desk 3, 22 Dec): THE ONE RULE for a balance's word - his page, the top-up mail and WhatsApp's money lines read it here.
    Nothing left: EMPTY; under the service's own low line, or "enough until" today, past or within REFILL_WARN_DAYS: LOW; else OK. None = not told."""
    if v is None: return "UNTRACKED"
    return "EMPTY" if v <= 0 else "LOW" if low or (days is not None and int(days) <= S("REFILL_WARN_DAYS", int)) else "OK"

def google_rupees():
    """MONEY SCREEN C5: Google's page shows him rupees before the card's fee and tax, USD_INR holds both (core.py: 92.2 became 117): what he divides them by."""
    return f"Google's rupees divided by {(S('USD_INR', float) or 117.0) * 92.2 / 117.0:.0f}"

def google_word(left, days): return balance_word(left, days, left is not None and left < S("GEMINI_LOW_USD", float))

def _balance_rows():
    from whatifs import governor as G, manage as MG
    fx = S("USD_INR", float) or 117.0; auto = S("AUTO_RELOAD_ON", bool); urls = recharge_urls(); today = _ist_today()
    def row(k, v, days, state, src, note=""):
        until = (today + dt.timedelta(days=int(days))).isoformat() if days is not None and days < 999 else ""
        from whatifs import steward as STW
        return {"id": k, "name": RECHARGE[k][0], "what": STW.what_stops(k, names=True), "v": None if v is None else round(v, 2), "unit": "USD",
                "inr": None if v is None or k == "github" else round(v * fx), "src": src, "state": state, "until": until, "videos": None,
                "auto": bool(auto and k in ("fal", "claude")), "url": urls[k], "fund": k, "note": note,
                "hint": "" if k == "github" else "Right without a recharge too: it sets the count straight." + (f" In US dollars: {google_rupees()}." if k == "google" else "") + free(k)}
    def free(k):                                       # BOARD row 17b (25 Dec 2026): the free Claude line is counted by itself (governor._balance): typed with the rest it would be counted twice
        from whatifs.org import finance as FIN
        c = FIN.lane() if k == "claude" else None; return f" Leave the free credit out (USD {c['left_inr'] / fx:.2f} by our count): it is counted by itself." if c else ""
    read = S("BALANCE_READ_AT").partition("|")
    ours = lambda k: f"fal's own figure, read on {_dword(read[0])}, less what was paid since." if k == "fal" and read[2] == "fal" else f"Counted by the pipeline, not {RECHARGE[k][0]}'s own figure."      # MONEY SCREEN C1
    out = []
    for k, prov in (("fal", "fal"), ("claude", "anthropic")):
        from whatifs.org import finance as FIN
        lane = prov == "anthropic" and FIN.lane()
        if not lane and not _fund_told(FUND_CELLS[k]):                                # FACE2 F13: never a balance built from the shipped default of an absent cell
            out.append(row(k, None, None, "UNTRACKED", "not counted: no recharge recorded yet", f"How much is loaded on {RECHARGE[k][0]} is not told yet. "
                           "Tap I have recharged and " + FUND_WORDS.format(whose=f"{RECHARGE[k][0]}'s") + ".")); continue
        if S(FUND_CELLS[k], float) <= 0 and not lane: out.append(row(k, None, None, "UNTRACKED", "not counted: no recharge recorded yet")); continue
        bal, days = G._balance(prov), G.runway_days(prov)
        if auto and bal > 0: days = None                      # the provider tops it up itself: no day it runs out, so never LOW
        st = balance_word(bal, days, bal <= 0.4)      # governor._left_ok: nothing is bought from here on
        out.append(row(k, bal, days, st, (f"the recharges recorded for {RECHARGE[k][0]}, minus its spending in Cost_Log" + (", plus the open Claude credit line" if lane else ""))
                       if G.fund_told(FUND_CELLS[k]) else f"the open Claude credit line only: no {RECHARGE[k][0]} recharge recorded yet", ours(k)))      # REVIEW1 A2: never a shipped default beside the line
    left = G.gemini_left_usd(); days = MG._pace_days("google", left)
    out.insert(1, row("google", left, days, google_word(left, days), "the recharges recorded for Google, minus its spending in Cost_Log", "" if left is None else ours("google")))
    try:
        from whatifs import machine_time as MT
        r = MT.shown()                                                                  # MONEY SCREEN: GitHub's own bill where it was read, else the count
        gst = github_state(r)
        gh = row("github", r["left"] if r["fresh"] else None, None, gst if r["fresh"] else "UNTRACKED", r["src"],
                 (f"USD {r['used']:.2f} of {r['limit']:.2f} used this month." + (f" At this pace the limit is reached on {r['wall'].day} {r['wall']:%b}." if r["wall"] else "")) if r["fresh"] else "Not counted recently.")
        if r["wall"]: gh["until"] = r["wall"].isoformat()
        out.append(gh)
    except Exception as e:
        log(f"dashboard: the machine time could not be read ({type(e).__name__})", "WARN"); out.append(row("github", None, None, "UNTRACKED", "machine time could not be read"))
    return out

def _keys():
    from whatifs import caretaker as CT
    rows = [x for x in (CT.expiring() or []) if str(x.get("date") or "") >= _ist_today().isoformat()]
    if not rows: return {}
    x = rows[0]
    try: days = (dt.date.fromisoformat(str(x["date"])[:10]) - _ist_today()).days
    except ValueError: days = None
    return {"name": str(x.get("name") or ""), "date": str(x["date"])[:10], "days": days, "renew": x.get("renew") or "Renew it on its own page before then; a reminder comes 14 and 3 days before."}

def _balances():
    rows = _section(_balance_rows); rows = rows if isinstance(rows, list) else []
    due = sorted([b for b in rows if b["state"] in ("LOW", "EMPTY")], key=lambda b: (b["state"] != "EMPTY", b["until"] or "9999"))
    rem = None; tail = lambda b: "has run out, recharge it now" if b["state"] == "EMPTY" else f"recharge by {_dword(b['until'])}" if b["until"] else "runs low, recharge it"
    if due:
        b = due[0]
        rem = {"id": b["id"], "state": b["state"], "by": b["until"],
               "text": f"{b['name']} ({b['what']}) " + ("has run out." if b["state"] == "EMPTY" else f"runs out first: recharge by {_dword(b['until'])}." if b["until"] else "runs low: recharge it.")}
    ok = sorted([b for b in rows if b["state"] == "OK" and b["until"]], key=lambda b: b["until"])
    from whatifs import costguard as CG
    return {"final": "What the pipeline counts. The provider's own page is the final word.", "rows": rows, "reminder": rem,
            "reminders": [{"id": b["id"], "state": b["state"], "by": b["until"], "text": f"{b['name']} ({b['what']}): {tail(b)}"} for b in due],      # MONEY SCREEN C3: every one that runs low, the soonest first
            "credit": _section(CG.credit_line),      # finish-7dec 7: the launch pack's step 90
            "next": f"The first to run out is {ok[0]['name']}, about {_dword(ok[0]['until'])}." if ok and not due else "",
            "keys": _section(_keys)}

def _events(acks):
    from whatifs import caretaker as CT
    out = [{"at": r.get("at") or "", "kind": "ok" if r.get("ok") else "bad", "text": f"{_JOB_WORDS.get(r.get('workflow'), 'A job of the pipeline')} " + ("ran fine." if r.get("ok") else "had an error. It is tried again at its next run.")}
           for r in (CT.last_runs() or [])]
    for a in acks or []:
        head = str(a.get("verb") or "").split("|")[0]
        out.append({"at": a.get("at") or "", "kind": "tap", "text": f"You tapped {_TAP_WORDS.get(head, 'a button')}: " + ("done." if a.get("ok") else "not done.")})
    return {"src": "Run_Log, Dash_Acks", "rows": sorted(out, key=lambda x: str(x["at"]), reverse=True)[:10]}

SETTINGS_MAP.update({"clip_sound": ("CLIP_SOUND_ON", "bool")})      # TOOLS S1: his switch for the clips' own sounds (the page's row "Real sound under every clip")

def _switches():
    from whatifs import launch as LA
    every = {"affiliate_block": bool(S("AFFILIATE_ON", bool)), "auto_reload": bool(S("AUTO_RELOAD_ON", bool)), "upload_lock": LA.lock_state() != "off",
             "skip_below_bar": bool(S("SKIP_IF_BELOW_BAR", bool)), "character_theater": bool(S("CHARACTER_THEATER_ON", bool)),
             "wa_answers": bool(S("WA_ANSWERS_ON", bool)),      # 27 Dec 2026: the phone-lost stop, read by the page's Controls tap
             "clip_sound": bool(S("CLIP_SOUND_ON", bool))}      # TOOLS S1
    older = ("affiliate_block", "skip_below_bar", "character_theater", "clip_sound")
    return {k: v for k, v in every.items() if not (k in older and _older_rests())}

def panel(snap):
    """The panel's six sections for the snapshot `snap` (its acks are re-worded as events)."""
    out = {"channel": _section(_channel), "goal": _section(_goal), "videos": _section(_videos), "balances": _balances(),
           "events": _section(_events, snap.get("acks")), "switches": _section(_switches)}
    if S("MEASURES_ON", bool) and isinstance(out["goal"], dict):   # PART O O4: the two measures on the goal card, one line each, this month beside last month (whatifs/touches.py)
        from whatifs import touches as TO
        out["goal"]["measures"] = _section(TO.measures)
    return out

def funded(svc, amount):
    """The tap FUNDED|<service>|<USD> ("I have recharged", "I raised it"). REVIEW1 A2: for fal, Google and Claude the amount is the BALANCE the
    provider's own page shows now (FUND_WORDS): the cell becomes what was spent so far plus it, so what is left is what he typed - every time, the
    first recharge and every later one (never added to a shipped default or to an older count). GitHub: the USD he raised the budget by, added to
    its limit. (ok, note)."""
    from whatifs.core import lifetime_spend_usd
    cell = FUND_CELLS.get(str(svc))
    if not cell: return False, "unknown service"
    try: usd = round(float(amount), 2)
    except ValueError: return False, "not a number"
    if not ((1 if svc == "github" else 0) <= usd <= FUND_MAX_USD): return False, "the amount must be " + ("1" if svc == "github" else "0") + " to 1,000 US dollars"
    old = S(cell, float) if svc == "github" else lifetime_spend_usd({"claude": "anthropic"}.get(svc, svc))
    if svc == "google":
        from whatifs.org import finance as FIN
        old -= FIN.google_credit_paid_usd()      # group 2b, f: gemini_left_usd leaves out what his Google credit paid, so what is left stays what he typed
    if svc == "claude": from whatifs import governor as GOVC; old -= GOVC.claude_credit_paid_usd(); set_setting("ANTHROPIC_FUNDED_AT", f"{iso()}|{max(0.01, old + usd):.2f}")      # C11: governor._balance leaves out what the free lines paid
    set_setting(cell, f"{max(0.01, old + usd):.2f}")      # 0.00 in the cell reads as "not told" (governor.fund_told): a typed 0 with nothing spent yet is a cent
    if svc == "fal": set_setting("BALANCE_READ_AT", "")      # fal's own figure is read again at the next tick (unwatched.balances)
    if svc != "github": _close_topups(svc)
    else:
        try: _machine_raise_told(old + usd)      # T14 (F44): the raise he told withdraws this month's "nearly used" and "over" messages
        except Exception as x: log(f"GitHub's raise is counted; its old messages were not withdrawn ({scrub(x)[:120]}) - the next watch tells only what is still true", "WARN")      # JOB 26 D13 (T14b): never asks him to tap again
    return True, f"{RECHARGE[svc][0]}: USD {usd:.2f} counted"

def _machine_raise_told(limit):
    """T14 (F44): a GitHub raise he told ("I raised it") drops this month's base and over tags of machine_time.watch (MACHINE_WARN_SENT) and closes
    their open rows (the keys watch gives them): the next watch tells again only what is still true by the new limit."""
    from whatifs import notify as NT
    m = now_utc().strftime("%Y-%m"); gone = lambda t: t in (f"{m}:base", f"{m}:over", f"{m}:pace") or t.startswith(f"{m}:held:")      # JOB 26 D14 (T14b): the pace and the holds too
    sent = [t for t in str(S("MACHINE_WARN_SENT") or "").split(",") if t]
    if any(gone(t) for t in sent): set_setting("MACHINE_WARN_SENT", ",".join(t for t in sent if not gone(t)))
    why = f"you told a raise of GitHub's budget; the pipeline counts with USD {limit:g}"
    NT.close_key(f"pipeline_stop|machine_base|{m}", why); NT.close_key(f"machine_time|{m}|over", why)
    NT.close_key(f"pipeline_stop|machine|{m}", why); NT.close_key(f"machine_time|{m}|pace", why); NT.close_key(f"machine_time|{m}|held|", why, prefix=True)

def _fund_told(cell):
    """FACE2 F13: True when his Sheet holds the funded cell with a value (his own number, or one a recharge wrote); False when the cell is absent
    or empty - S() would then read core.DEFAULTS (10 and 25 USD), an amount nobody loaded."""
    return any(r.get("key") == cell and str(r.get("value") or "").strip() for r in store().rows("Settings"))

def _close_topups(svc, alone=False):
    """FACE2 F2: his recorded recharge closes the open top-up reminders that name this service (the success point closes its own rows, as
    manage.kill_check does); what is still due is told again by the next daily money check, in fresh numbers. The mail's last words name fal and Claude whatever is low: they are not looked at.
    alone (25 Dec 2026, fal's own daily figure): only a reminder that names no other service. Returns how many closed."""
    from whatifs import notify as NT
    named = lambda k, r: re.search(r"\b" + re.escape(RECHARGE[k][0]) + r"\b", str(r.get("text") or "").partition("If you do nothing")[0], re.I); n = 0
    for r in NT.open_rows():
        if r.get("kind") == "topup" and named(svc, r) and not (alone and any(named(k, r) for k in RECHARGE if k != svc)):
            store().update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": f"done: you recorded a {RECHARGE[svc][0]} recharge"}); n += 1
    return n


def _his_time(t):
    """JOIN3 P3 (his item 638): a clock time in his time, never a UTC clock (notify.his_time; imported here, notify imports this module)."""
    from whatifs.notify import his_time
    return his_time(t)
