"""Model Steward: watches picture and clip models and prices, proposes upgrades and tells the owner in advance. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, re
from whatifs.core import S, log, store, iso, now_utc, parse_iso, set_setting, DEFAULTS, FAKE, scrub

ROLE_SETTINGS = {"hero": ("FAL_HERO_MODEL", "PRICE_KLING_USD"), "living": ("FAL_LIVING_MODEL", "PRICE_LIVING_USD"),
                 "still": ("FAL_STILL_MODEL", None), "premium": ("FAL_PREMIUM_MODEL", "PRICE_THUMB_USD")}
DEAD_SIGNS = ("deprecat", "no longer supported", "not found", "does not exist", "application not found", "unknown endpoint", " 404", " 410", "retired")
CODE_MOTION = "code-motion"
FAMILY_RX = [r"fal-ai/kling-video/v(\d+(?:\.\d+)?)(?:-turbo)?/(?:pro|standard)/image-to-video", r"wan/v(\d+(?:\.\d+)?)/image-to-video(?:/flash)?",
             r"fal-ai/minimax/hailuo-(\d+(?:\.\d+)?)(?:-fast)?/(?:standard|pro)/image-to-video"]

def ladders():
    try: return json.loads(S("MODEL_LADDERS") or "{}")
    except Exception: return json.loads(DEFAULTS["MODEL_LADDERS"][0])

def health():
    try: return json.loads(S("MODEL_HEALTH") or "{}")
    except Exception: return {}

def _save(h): set_setting("MODEL_HEALTH", json.dumps(h)[:45000])

def _log(role, frm, to, why):
    store().append("Model_Changes", [{"ts": iso(), "role": role, "from": frm, "to": to, "why": str(why)[:300]}])

def usable(mid, today=None):
    if mid == CODE_MOTION: return True
    h = health().get(mid) or {}
    if h.get("status") == "failing" and account_fault(h.get("note")): return True      # JOB 19 (1): a mark that was the ACCOUNT's (no money, a refused key) is tried again by itself
    return h.get("status") not in ("dead", "failing")         # v10.1b: a retirement DATE never blocks a model by itself (it plans a switch;
                                                               # a model that really stops is caught by runtime failover the same minute)

# JOB 19 (1): A PROVIDER'S MONEY RUNS OUT. A refusal of the ACCOUNT - no money left, or a key it will not take - is never the model's fault: it is never
# counted against the model, never a step down the ladder, and an empty balance is ONE "recharge" card per provider (switch ACCOUNT_FAULT_ON).
_MONEY_WORDS = ("credit balance", "exhausted balance", "insufficient balance", "insufficient credit", "insufficient funds", "top up your balance",
                "payment required", "out of credit", "balance is too low", "balance too low", "credits are depleted")
_KEY_WORDS = ("invalid api key", "invalid x-api-key", "api key not valid", "authentication_error", "unauthorized", "permission_denied")
_EFFECT = {"fal": "New pictures and clips cannot be bought until it is topped up.",
           "claude": "Your Shorts go on: Google's models write and check them until it is topped up. Only the weekly improvements that need Claude's own opinion wait.",
           "google": "No new Short is made until it is topped up: its pictures and the looks at the finished film are Google's."}

def account_fault(err):
    """"money" (the provider says the balance or credit ran out, or HTTP 402), "key" (HTTP 401 or 403, or a refused key) or None (anything else:
    the model's own failure). The switch ACCOUNT_FAULT_ON FALSE: always None (every failure is the model's, as before)."""
    if not S("ACCOUNT_FAULT_ON", bool) or not err: return None
    t = " " + str(err).lower()
    if any(w in t for w in _MONEY_WORDS) or google_capped(t) or re.search(r"\b402\b", t): return "money"
    if re.search(r"\b40[13]\b", t) or any(w in t for w in _KEY_WORDS): return "key"
    return None

# MENDS 22 Dec 2026 point 4 (his item 1034): GOOGLE'S OWN MONTHLY SPEND CAP comes as the same 429 as a busy minute; only its words differ. It is the
# account's money, so Google is closed for EVERY job until the hold is over (cell GOOGLE_STOP_AT), then asked once again by itself; no paid start meanwhile.
_CAP_WORDS = re.compile(r"\bspend(?:ing)?[ _-]?cap\b", re.I)
CAP_PAGE = "https://aistudio.google.com/spend"          # Google's billing page: AI Studio, Spend, Monthly spend cap, Edit spend cap (PLATFORM_FACTS, 22 Dec 2026)

class GoogleWaits(RuntimeError):
    """Google was NOT asked: its last answer was a money stop and the hold is not over. Nothing was sent, nothing is billed."""

def google_capped(err): return bool(_CAP_WORDS.search(str(err or "")))

def google_waits(now=None):
    """True while Google said a money stop (its monthly cap, an empty balance) less than GOOGLE_STOP_MIN minutes ago - kept in the Sheet, so the next job knows it too."""
    t, m = parse_iso(S("GOOGLE_STOP_AT")), S("GOOGLE_STOP_MIN", float)
    return bool(t) and m > 0 and ((now or now_utc()) - t).total_seconds() < m * 60

def google_door():
    """Asked by every call to Google's models and picture maker right before it is sent: raises GoogleWaits while Google is stopped."""
    if google_waits(): raise GoogleWaits("Google is not asked: it said its monthly spending cap or its balance is used up, and it is asked again by itself")

def google_ready(now=None):
    """(ok, why) for a paid start (publicdoor.may_start). No stop on record: (True, '') and nobody is asked. Inside the hold: no. After it ONE short
    question goes to Google first, so a script is never paid to find out: the money answer again = no (the hold starts anew); any other answer = yes."""
    if not str(S("GOOGLE_STOP_AT") or "").strip() or S("GOOGLE_STOP_MIN", float) <= 0: return True, ""
    if not google_waits(now) and not FAKE:
        from whatifs import models as M
        try: M._gemini("gem_flash", "Answer with one word.", "Say OK.", 1, 0.0, False, False, think=0)
        except Exception as e: log(f"Google was asked whether it works again: {scrub(e)[:120]}", "WARN")
    return (False, "Google says its monthly spending cap or its balance is used up; it is asked again by itself") if google_waits(now) else (True, "")

def google_answers():
    """Google answered a paid call: its stop, if one stands, is over and its card leaves by itself."""
    if not str(S("GOOGLE_STOP_AT") or "").strip(): return False
    set_setting("GOOGLE_STOP_AT", ""); log("Google answers again: its money stop is over")
    from whatifs import notify as NT
    try: NT.close_key("google_cap", "Google answers again")
    except Exception as e: log(f"Google's cap card was not closed: {scrub(e)[:120]}", "WARN")
    _ANSWERED.discard("google"); account_ok("google"); return True

def tell_account(provider, err):
    """ONE card per provider when its balance ran out (`account_fault` "money"): what stops, the provider's recharge page (dash.recharge_urls) and what
    his silence does. A second refusal while the card is open is the same card (its key). Never raises. Returns True when the refusal was the money's."""
    try:
        if provider == "google" and account_fault(err) == "money": set_setting("GOOGLE_STOP_AT", iso())
        if provider == "google" and google_capped(err) and account_fault(err) == "money":
            from whatifs import notify as NT
            NT.send("google_cap", "Google stopped answering: the monthly spend cap of your Google project is used up. Nothing is lost: what is made waits, and no new "
                    f"video starts until Google answers. On Google's page open Monthly spend cap, then Edit spend cap, and set it higher: {CAP_PAGE} If you do nothing, "
                    "it opens again by itself on the 1st.", [("Seen", "SEEN")], tier="now",
                    default="nothing is raised: Google is asked again by itself every hour, and the work goes on once it answers", expires_h=72, dedupe_key="google_cap")
            log(f"Google's own monthly spend cap is reached: the owner is told once ({scrub(err)[:120]})", "WARN"); return True
        if provider == "google":                                   # ruling 9 (b): a Google billing or quota error pauses his Google credit at once (one line)
            from whatifs.org import finance as FIN
            if FIN.google_pause(err): _ANSWERED.discard(provider)
        if account_fault(err) != "money": return False
        from whatifs import notify as NT
        from whatifs.dash import RECHARGE, recharge_urls
        name = RECHARGE[provider][0]
        NT.send("recharge", f"Recharge {name}: {name}'s balance ran out. {_EFFECT.get(provider, '')} Recharge {name}: {recharge_urls()[provider]}",
                [("Seen", "SEEN")], tier="now", default=f"nothing changes: every run tries {name} again by itself and goes on once it answers",
                expires_h=72, dedupe_key=f"recharge|{provider}")
        log(f"{name}'s balance ran out: the owner is told once ({scrub(err)[:120]})", "WARN")
        _ANSWERED.discard(provider)                                # list R: the next call that works closes this card
        return True
    except Exception as e:
        log(f"the recharge card was not written: {scrub(e)[:120]}", "WARN"); return False

# TROUBLES 5 (23 Dec 2026): A FAILURE FROM OUTSIDE IS MARKED WITH ITS CAUSE, and once the cause is over it no longer counts toward the stop after failed
# Shorts in a row (shorts2.cadence). A maker counts as gone only when its own free page says so at the moment of the failure: words alone prove nothing.
_OUTSIDE = re.compile(r"^FAILED \(outside, (money|maker|sign-in|sheet)(?: (\w+))?: (.*)", re.S)

def google_model_there(mid):
    """One free read of a Google model's own page: True = there, False = gone or withdrawn (404, 410), None = nobody could say."""
    if FAKE: return True
    import requests
    from whatifs import samplekinds as SK
    from whatifs.core import env
    try: c = requests.get(f"{SK.GEM_MODELS}/{mid}", headers={"x-goog-api-key": env("GEMINI_KEY")}, timeout=30).status_code
    except Exception as e: log(f"whether {mid} is still there could not be read: {scrub(e)[:120]}", "WARN"); return None
    return True if c == 200 else False if c in (404, 410) else None

def maker_alive(kind):
    """One free read of a maker's own page (Google: the model by its name; fal: its listing): True = there, False = gone or withdrawn, None = nobody could say."""
    from whatifs import samplekinds as SK, scout as SC
    k = SK.KINDS.get(kind) or {}
    try:
        if k.get("provider") == "fal": return SC.fal_status([k["model"]]).get(k["model"]) == "active"
        return google_model_there(k["model"]) if str(k.get("model")).startswith("gemini") else None
    except Exception as e: log(f"whether {kind} is still there could not be read: {scrub(e)[:120]}", "WARN"); return None

def _maker_of(words):
    from whatifs import samplekinds as SK
    return next((k for k in re.findall(r"\b[a-z]+_\w+", str(words)) if k in SK.KINDS), "")

def outside(err):
    """The outside cause of a failure ("money <service>", "maker", "sign-in", "sheet") or "" (our own fault, or one nobody can prove: it counts as every failure)."""
    t = str(err or "")
    if re.search(r"\bGoogle (?:Drive )?sign-in failed", t): return "sign-in"
    if re.search(r"\bSheets (?:busy|40[13]|429|5\d\d)", t): return "sheet"
    if account_fault(t) == "money": return "money " + ("google" if re.search(r"google|gemini", t, re.I) else "claude" if re.search(r"claude|anthropic", t, re.I) else "fal")
    k = _maker_of(t); return "maker" if k and maker_alive(k) is False else ""

def outside_over(row, now=None):
    """Is this Short's failure one from outside whose cause is over? The Sheet and the sign-in: this row was read, so both answer. Google's money: Google answers
    again. fal's and Claude's: their recharge card closed since (he told a recharge, or the service answered). A maker: its free page says it is there."""
    m = _OUTSIDE.match(str(row.get("status") or ""))
    if not m: return False
    why, who, words = m.groups()
    if why == "maker": return maker_alive(_maker_of(words)) is True
    if why != "money": return True
    if who == "google": return google_ready(now)[0]
    c = [r for r in store().rows("Owner_Actions") if r.get("dedupe_key") == f"recharge|{who}"]
    return bool(c) and str(c[-1].get("answer") or "").startswith("done:") and str(c[-1].get("answered_at") or "") > str(row.get("ts") or "")

_ANSWERED = set()          # list R (rework of JOB 19 (1)): the providers this process has seen answer since their last recharge card - one look a process

def account_ok(provider):
    """List R (rework of JOB 19 (1)): a call to `provider` just worked, so its account answers again: its open recharge card leaves WhatsApp, the
    dashboard and the morning count by itself (notify.close_key; a late tap on it reads "That was already settled: fal answers again."). The
    Owner_Actions tab is read once a process for a provider, and again only after `tell_account` sent its card. Returns the cards closed; never raises."""
    if provider in _ANSWERED: return 0
    _ANSWERED.add(provider)
    if provider == "google" and _google_short(): return 0          # G2: one answer of a cheap model does not make the balance hold a Short: the card stays while it is true
    if provider == "google":                                       # ruling 9 (b): a Google call works - the prepaid is above 0 and the credit counts again
        try:
            from whatifs.org import finance as FIN; FIN.google_unpause()
        except Exception as e: log(f"the Google credit's pause was not read: {scrub(e)[:120]}", "WARN")
    try:
        from whatifs import notify as NT
        from whatifs.dash import RECHARGE
        return NT.close_key(f"recharge|{provider}", f"{RECHARGE[provider][0]} answers again")
    except Exception as e:
        log(f"the recharge card was not closed: {scrub(e)[:120]}", "WARN"); return 0

def _google_short():
    """G2: does Google's counted balance not hold one Short (publicdoor.google_short)? An unread answer = no: the card leaves as before."""
    try:
        from whatifs import publicdoor as DOOR
        return bool(DOOR.google_short())
    except Exception as e: log(f"Google's balance was not asked for its card: {scrub(e)[:120]}", "WARN"); return False

def price_of(role, mid):
    for e in ladders().get(role, []):
        if e.get("id") == mid: return float(e.get("usd") or 0)
    return None

def current(role):
    key, _ = ROLE_SETTINGS[role]
    return S(key)

def _price_ok(role, frm, cand_usd):
    cur = price_of(role, frm)
    if cur is None:
        _, pk = ROLE_SETTINGS[role]; cur = S(pk, float) if pk else 0.0
    cap = S("MODEL_MAX_USD_CLIP", float)
    return cand_usd <= cap and (cur <= 0 or cand_usd <= cur * S("MODEL_MAX_PRICE_RATIO", float) or cand_usd <= cur)

def next_candidate(role, after=None):
    """The best usable ladder entry other than `after` that passes the price rule (ladder order = preference)."""
    frm = after or current(role)
    if role == "hero":                                             # v12 V2d: the hero is picked by VALUE - the same rule that chose it (whatifs/clips.py), never a price ratio
        from whatifs import clips as CL
        if CL.on():
            p = CL.choice(dead={frm} if frm else ())
            return {"id": p["row"]["id"], "usd": CL.usd(p["row"], CL.SCENE_S)} if p and p["row"]["id"] != frm else None
    if role == "living":                                           # v12 V2d-b: so is the model that brings stills to life - never an entry of the older ladder (one was licensed for research only)
        from whatifs import clips as CL
        if CL.ladder():
            p = CL.choice(dead={frm} if frm else (), role="living")
            return {"id": p["row"]["id"], "usd": CL.usd(p["row"], CL.SCENE_S)} if p and p["row"]["id"] != frm else None
    for e in ladders().get(role, []):
        mid = e.get("id")
        if mid == frm or not usable(mid): continue
        if mid == CODE_MOTION or _price_ok(role, frm, float(e.get("usd") or 0)): return e
    return None

def switch(role, to_entry, why, tier="now"):
    key, pk = ROLE_SETTINGS[role]; frm = S(key)
    if not to_entry or to_entry.get("id") == frm: return frm
    set_setting(key, to_entry["id"])
    if pk and to_entry.get("usd") is not None: set_setting(pk, str(to_entry["usd"]))
    _log(role, frm, to_entry["id"], why); log(f"model steward: {role} {frm} -> {to_entry['id']} ({why})", "WARN")
    try:
        from whatifs import notify as NT
        NT.send("model_switch", f"The {role} picture/video model was switched from {frm} to {to_entry['id']} ({why}). Price per clip: ${to_entry.get('usd', '?')}. "
                "Quality checks and the budget cap still apply. Reply Discuss if you want a different choice.", [("OK", "OK"), ("Discuss", f"DISCUSS model {role}")],
                tier=tier, default="the new model stays", expires_h=72, dedupe_key=f"switch|{role}|{to_entry['id']}")
    except Exception: pass
    return to_entry["id"]

def ensure(role, mid=None):
    """The model to use now for this role: the current one, or the next healthy one if the current is dead/retired (switching it)."""
    mid = mid or current(role)
    if usable(mid): return mid
    nxt = next_candidate(role, mid)
    if nxt: return switch(role, nxt, f"{mid} is retired or failing")
    return mid                                                     # nothing better: keep trying (the error path reports it)

def report_success(mid):
    h = health(); e = h.get(mid)
    if e and (e.get("fails") or e.get("status") == "failing"):
        e["fails"] = 0
        if e.get("status") == "failing":                           # PATCH1 C1 (E2): one success heals a short outage; "dead" is never cleared here
            e.update(status="ok", note="worked again", checked=iso()); e.pop("noreplace", None)
        _save(h)
    _account_back()
    account_ok("fal")                                              # list R: fal answered - its recharge card, if one stands, leaves by itself

def _entry(role, mid):
    """The ladder entry of `mid` for `role`, with its price the way the switch away from it was priced (the clip market's row for a hero or living clip)."""
    usd = None
    if role in ("hero", "living"):
        try:
            from whatifs import clips as CL
            r = CL.row(mid) if (CL.on() if role == "hero" else CL.ladder()) else None
            if r is not None: usd = CL.usd(r, CL.SCENE_S)
        except Exception: usd = None
    return {"id": mid, "usd": usd if usd is not None else price_of(role, mid)}

def _account_back():
    """JOB 19 (1): a fal call just worked, so fal's account answers again. A role the Steward moved off a model only because the ACCOUNT refused (an
    older switch: its Model_Changes `why` reads as an account fault) goes back to that model - no permanent downgrade after he recharges. Read only
    while some model still carries such an account mark."""
    h = health()
    marked = {m for m, e in h.items() if e.get("status") == "failing" and account_fault(e.get("note"))}      # "dead" is never cleared here
    if not marked: return
    rows = store().rows("Model_Changes")
    for role in ROLE_SETTINGS:
        mine = [r for r in rows if r.get("role") == role and not r.get("kind")]
        if not mine: continue
        last = mine[-1]; frm = last.get("from")
        if frm in marked and last.get("to") == current(role) and account_fault(last.get("why")):
            switch(role, _entry(role, frm), f"{frm}: the account answers again")
    for m in marked:
        h[m].update(status="ok", fails=0, note="the account answers again", checked=iso())
    _save(h)

def report_failure(role, mid, err):
    """Returns the replacement model id (already switched) or None."""
    if account_fault(err):                                     # JOB 19 (1): the account's refusal is not the model's failure - never counted, never a step down
        log(f"{role} model {mid}: the account was refused, not the model ({scrub(err)[:120]})", "WARN"); return None
    text = " " + str(err).lower(); h = health(); e = h.setdefault(mid, {})
    if any(s in text for s in DEAD_SIGNS): e.update(status="dead", note=str(err)[:160], checked=iso())
    else:
        e["fails"] = int(e.get("fails") or 0) + 1
        if e["fails"] >= S("MODEL_FAILS_TO_SWITCH", int): e.update(status="failing", note=str(err)[:160], checked=iso())
    _save(h)
    if e.get("status") in ("dead", "failing"):
        nxt = next_candidate(role, mid)
        if nxt: return switch(role, nxt, f"{mid}: {str(err)[:100]}")
        try:
            from whatifs import notify as NT
            NT.send("model_dead", f"The {role} model {mid} stopped working and no approved replacement fits the price rule. Videos continue with what still works; please choose a model (Discuss).",
                    [("Discuss", f"DISCUSS model {role}")], tier="now", urgent=True, dedupe_key=f"dead|{mid}",
                    default="videos continue with what still works" if S("TWO_SCREENS_ON", bool) else None,      # v12 B-OWNER (PART 7): a card says what his silence does, and when
                    expires_h=72 if S("TWO_SCREENS_ON", bool) else None)
        except Exception: pass
    return None

_WHO = ((r"\byoutube\b", "YouTube"), (r"\bfal\b", "fal"), (r"\banthropic\b", "Claude"), (r"\bclaude\b", "Claude"), (r"\bgemini\b", "Google"),
        (r"generativelanguage", "Google"), (r"\bdrive\b", "Google Drive"), (r"\bsheets?\b", "the Google Sheet"), (r"\bwhatsapp\b", "WhatsApp"),
        (r"all models failed", "the writing models"))
_NO_ANSWER = re.compile(r"\b5\d\d\b|\b429\b|timed out|timeout|time-out|connection|unavailable|overloaded|rate limit|resource_exhausted|quota", re.I)

def outside_cause(text):
    """JOB 19 (2, 8): the plain words of a failure that was an OUTSIDE service's - "fal's balance ran out", "Claude refused the pipeline's key",
    "YouTube did not answer" - or None (our own failure: a check, a bug, the job's clock). A service must be named: "timed out" alone is our own job."""
    t = str(text or "")
    if not t or "stopped by the job clock" in t: return None
    low = t.lower(); who = next((w for k, w in _WHO if re.search(k, low)), None)
    if who is None: return None
    kind = account_fault(t)
    if kind == "money": return f"{who}'s balance ran out"
    if kind == "key": return f"{who} refused the pipeline's key"
    if _NO_ANSWER.search(t): return f"{who} did not answer"
    return None

# ------------------------------------------------------------------ weekly watch
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"], 1)}

def visible_text(html):
    """v10.1b: the page WITHOUT <script>/<style>/<noscript> blocks. fal model pages embed fal's whole list of deprecation rules (exact-match and
    prefix rules for MANY endpoints, e.g. 'fal-ai/veo3.1') in scripts; reading those gave every model another endpoint's date (live bug, 8 Nov 2026).
    The model's own notice is a visible heading: 'This endpoint will be deprecated on November 17, 2026.'"""
    h = re.sub(r"(?is)<(script|style|noscript)\b[^>]*>.*?</\1\s*>", " ", str(html or ""))
    return re.sub(r"(?s)<[^>]+>", " ", h)

def parse_page(text, mid=None):
    """{'status': 'dead'|'deprecating'|'ok'|'unread', 'retire_on': 'YYYY-MM-DD'|None, 'usd': float|None} from a fal model page (HTML or visible text).
    Only the endpoint-specific wording counts ('This endpoint will be deprecated on <date>' / 'This endpoint is deprecated').
    v12 DRIFT S9 (sweep F2): given the model's own id, a page that holds NEITHER a price sign NOR a retirement word NOR that id (an empty shell) is
    {'status': 'unread'} - never 'ok'. Without an id the page is judged as before."""
    t = re.sub(r"\s+", " ", visible_text(text)).lower(); out = {"status": "ok", "retire_on": None, "usd": None}
    has_price = "$" in t; has_date_word = bool(re.search(r"deprecat|retire|sunset|end of life|shut down", t)); mid_seen = mid is None or str(mid).lower() in t
    if not (has_price or has_date_word or mid_seen): return {"status": "unread"}
    m = re.search(r"this endpoint will be deprecated on (\w+) (\d{1,2}),? (\d{4})", t)
    if m and m.group(1) in MONTHS:
        out.update(status="deprecating", retire_on=dt.date(int(m.group(3)), MONTHS[m.group(1)], int(m.group(2))).isoformat())
    elif "this endpoint is deprecated" in t: out["status"] = "dead"
    p = re.search(r"for 5s video your request will cost \$(\d+(?:\.\d+)?)", t) or re.search(r"\$(\d+(?:\.\d+)?)\s*(?:/|per)\s*(?:video )?second", t)
    if p:
        v = float(p.group(1)); out["usd"] = round(v if "5s video" in p.group(0) else v * 5, 4)
    return out

def _fetch(url):
    import requests
    r = requests.get(url, timeout=25, headers={"User-Agent": "RealityEngine-model-steward/1.0"}); r.raise_for_status()
    return r.text                                             # v10.1b: parse_page removes scripts itself

def watch(fetch=None, now=None):
    """Weekly: retirement dates of every ladder/current model, planned switches with notice, and newer-version discovery. Returns a summary."""
    if not S("MODEL_STEWARD_ON", bool) or (FAKE and fetch is None): return {}
    sanitize()                                                # v10.1b: repairs state written by the old parser (idempotent)
    fetch = fetch or _fetch; now = now or now_utc(); h = health(); planned = {}; found = []
    ids = {e.get("id") for es in ladders().values() for e in es} | {current(r) for r in ROLE_SETTINGS}
    seen = {}
    for mid in sorted(i for i in ids if i and i != CODE_MOTION):
        try: seen[mid] = parse_page(fetch(f"https://fal.ai/models/{mid}"), mid)
        except Exception as e: log(f"steward: {mid} page not read ({str(e)[:80]})", "WARN"); seen[mid] = {"status": "unread"}      # CR-DRIFT 1: a page that cannot be fetched is unread, never passed
    dates = {}
    for mid, info in seen.items():
        if info.get("retire_on"): dates.setdefault(info["retire_on"], []).append(mid)
    for d, mids in dates.items():                             # v10.1b: one date on 3+ different models = a page-wide notice, never trusted
        if len(mids) >= S("MODEL_SHARED_DATE_MAX", int):
            log(f"steward: {len(mids)} models showed the same retirement date {d}: treated as a page-wide notice and ignored", "WARN")
            for mid in mids: seen[mid].update(status="ok", retire_on=None)
    for mid, info in seen.items():
        e = h.setdefault(mid, {}); e["checked"] = iso()
        if info["status"] == "unread": e["unread"] = int(e.get("unread") or 0) + 1; continue         # v12 DRIFT S9 (F2): an unreadable page changes nothing but its count
        e.pop("unread", None)
        e["status"] = info["status"] if info["status"] != "ok" or e.get("status") in (None, "", "ok", "deprecating") else e["status"]
        if info["status"] == "ok" and e.get("status") == "ok": e.pop("retire_on", None)
        if info.get("retire_on"): e["retire_on"] = info["retire_on"]
        if info.get("usd"): e["usd_seen"] = info["usd"]
    _save(h)
    try:                                                      # v12 DRIFT S9 (F2): a page unread 2 weeks in a row makes book row F2 blind (one watch_blind card)
        from whatifs import drift as DR
        if DR.on():
            bad = sorted(m for m in seen if (h.get(m) or {}).get("unread")); worst = max([int(h[m]["unread"]) for m in bad] or [0])
            if worst >= 2: DR.mark("F2", "blind", f"{len(bad)} fal model page(s) could not be read {worst} weeks in a row: " + ", ".join(bad[:3]), now, blinds=worst)
            elif not bad and seen: DR.mark("F2", "ok", "every model page was read", now)      # CR-DRIFT 1: no page looked at is no "ok"
    except Exception as e: log(f"steward: the page-reading look was not written: {str(e)[:100]}", "WARN")
    from whatifs import notify as NT
    changed = False
    for role in ROLE_SETTINGS:
        mid = current(role); e = h.setdefault(mid, {}) if mid and mid != CODE_MOTION else {}
        r = e.get("retire_on")
        if r and r < now.date().isoformat(): continue          # v10.1b: a past date with a still-working model is not acted on
        if e.get("status") == "dead" or (r and (dt.date.fromisoformat(r) - now.date()).days <= S("MODEL_SWITCH_LEAD_DAYS", int)):
            nxt = next_candidate(role, mid)
            if not nxt:                                         # AF-L4 (audit e): a model with no next rung is said once, never silently kept
                said = str(r or "dead")                         # PATCH1 C2 (E3): said once per death or per retirement date (notify dedupes OPEN rows only)
                if e.get("noreplace") != said:
                    txt = f"{mid} ({role}) retires on {r or 'fal now (it no longer works)'} and no replacement is listed. Please choose a model (Discuss)."
                    held = {x.get("id"): x.get("text") for x in NT.open_rows()}      # PATCH2 S2: an OPEN older card of this key swallows the send (notify returns its id, writes nothing)
                    aid = NT.send("model_plan", f"{mid} ({role}) retires on {r or 'fal now (it no longer works)'} and no replacement is listed. Please choose a model (Discuss).",      # = txt, written out (a planted fault of the proof finds this call by these words)
                                  [("Discuss", f"DISCUSS model {role}")], tier="week", default="the current model stays until it stops", expires_h=24 * 6,
                                  dedupe_key=f"noreplace|{mid}")
                    if held.get(aid, txt) == txt: e["noreplace"] = said; changed = True      # said only when the card that stands holds THESE words; else the next watch says them once the old card is closed
                continue
            if e.pop("noreplace", None) is not None: changed = True
            on = now.date() if e.get("status") == "dead" or not r else max(now.date(), dt.date.fromisoformat(r) - dt.timedelta(days=7))
            planned[role] = {"to": nxt["id"], "usd": nxt.get("usd"), "on": on.isoformat(), "why": f"{mid} retires {r or 'now'}"}
            NT.send("model_plan", f"{mid} ({role}) will be retired on fal {('on ' + r) if r else 'now'}. Plan: switch to {nxt['id']} (${nxt.get('usd')}/clip) on {on.isoformat()}.",
                    [("OK", "OK"), ("Keep until it stops", f"KEEP {role}"), ("Discuss", f"DISCUSS model {role}")], tier="week",
                    default=f"switch on {on.isoformat()}", expires_h=24 * 6, dedupe_key=f"plan|{role}|{nxt['id']}")
    if changed: _save(h)
    if planned:
        cur = json.loads(S("MODEL_PLANNED") or "{}"); cur.update(planned); set_setting("MODEL_PLANNED", json.dumps(cur))
    if S("MODEL_UPGRADE_SCOUT_ON", bool):
        try: found = discover(fetch, now)
        except Exception as e: log(f"steward discovery skipped: {str(e)[:100]}", "WARN")
    return {"checked": len(ids), "planned": planned, "new": found}

CLIP_ENDPOINT = re.compile(r"[\w.-]+(?:/[\w.-]+)+/image-to-video(?:/[\w.-]+)?")          # v12 DRIFT S9: an image-to-video endpoint on the listing
_FAM_SKIP = ("fal-ai", "image-to-video", "pro", "standard", "fast", "flash", "turbo", "lite", "preview", "models")

def _endpoint(found):
    return found.split("models/", 1)[-1] if found.startswith("models/") else found

def family_word(mid):
    """The family word of a clip endpoint: its first path part that is no vendor, tier or version (fal-ai/veo3/image-to-video -> veo)."""
    for seg in str(mid).lower().split("/"):
        if seg in _FAM_SKIP or re.fullmatch(r"v?\d+(?:\.\d+)*", seg): continue
        return re.sub(r"[\d.]+(?:-.*)?$", "", seg).strip("-") or seg
    return str(mid)

def _ver(s):
    try: return tuple(int(x) for x in str(s).split("."))
    except ValueError: return (0,)

def discover(fetch, now=None):
    """Newer versions of the ladder families on fal's listing -> automatic capped test (or a card when the price/schema is unknown). v12 MS1: then the scout (scout_new) reads the makers the build does not know."""
    page = fetch(PROVIDERS["fal"]["listing"])
    known = {e.get("id") for es in ladders().values() for e in es}
    best = {}
    for rx in FAMILY_RX:
        cur_vers = [_ver(m.group(1)) for m in (re.search(rx, k) for k in known) if m]
        if not cur_vers: continue
        top = max(cur_vers)
        for m in re.finditer(rx, page):
            mid, v = m.group(0), _ver(m.group(1))
            if mid not in known and v > top: best[mid] = v
    out = []
    from whatifs import notify as NT
    for mid in sorted({_endpoint(m) for m in CLIP_ENDPOINT.findall(page)}):         # v12 DRIFT S9 (F1): an endpoint of NO known family is said once, never added
        if mid in known or any(re.search(rx, mid) for rx in FAMILY_RX): continue
        word = family_word(mid); key = f"clip_family|{word}"
        if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): continue                 # once per family word, answered or not
        NT.send("clip_family_new", f"A clip model family the build does not know appeared: {mid}; it is not used.",
                [("Discuss", "DISCUSS clip family"), ("Noted", "NOTED")], tier="week", default="noted", expires_h=24 * 7, dedupe_key=key)
    from whatifs import clips as CL
    for mid in sorted(best):
        try: row, why = PROVIDERS["fal"]["read"](mid, fetch, now)       # AF-L4 (audit f): a family version is read by the scout's own reader and keeps its table row
        except Exception as e: row, why = None, f"check failed ({scrub(e)[:80]})"
        if row is None and str(why).startswith("fal lists it as"): continue          # a page that says dead / retiring: nothing to test (as before)
        usd = CL.usd(row, CL.SCENE_S) if row is not None and not CL.issues(row) else None
        cur = price_of("hero", current("hero")) or S("PRICE_KLING_USD", float)
        if usd and _price_ok("hero", current("hero"), usd) and S("MODEL_AUTO_UPGRADE_ON", bool):
            cand = json.loads(S("MODEL_CANDIDATES") or "[]")
            if not any(c.get("id") == mid for c in cand): cand.append({"id": mid, "usd": usd, "found": iso(), "row": row})
            set_setting("MODEL_CANDIDATES", json.dumps(cand[-6:]))
            NT.send("model_new", f"A newer video model appeared: {mid} (${usd}/5 s clip vs ${cur} now). It will be tested automatically (capped) and only adopted if it looks clearly better.",
                    [("OK", "OK"), ("Skip it", f"SKIPMODEL {mid}")], tier="week", default="tested automatically", expires_h=24 * 6, dedupe_key=f"new|{mid}")
        else:
            NT.send("model_new", f"A newer video model appeared: {mid}, but its price or inputs could not be read safely. Want it tested? (Discuss)",
                    [("Discuss", f"DISCUSS model {mid}")], tier="week", default="ignored for now", expires_h=24 * 6, dedupe_key=f"new|{mid}")
        out.append(mid)
    if S("MODEL_SCOUT_ON", bool):                                   # v12 MS1 (R2): after the family path, in its own try; what discover returns is unchanged
        try: scout_new(fetch, page, now)
        except Exception as e: log(f"steward: the model scout was skipped ({str(e)[:100]})", "WARN")
    return out

# ------------------------------------------------------------------ v12 MS1: the model scout (provider seam + discovery; N/DESIGN_PKMS_FOLDED.md section 5)
MODEL_RX = re.compile(r"(?:fal\.ai)?/models/((?:fal-ai/)?[a-z0-9][\w.-]*(?:/[\w.-]+){0,4}?/image-to-video(?:/(?!api\b|playground\b|requests\b)[\w.-]+)?)(?=[\"'?#\s<]|$)")
MODEL_BARE_RX = re.compile(r"(?:^|(?<=[\s>\"']))((?:fal-ai/)?[a-z0-9][\w.-]*(?:/[\w.-]+){0,4}?/image-to-video(?:/(?!api\b|playground\b|requests\b)[\w.-]+)?)(?=[\"'?#\s<]|$)")
SCOUT_DAYS = 28                                                  # a model's page is read again after this many days

def _fal_ids(page):
    """F9: every image-to-video endpoint on fal's listing - the link form (MODEL_RX; a model's /api, /playground and /requests links are no models) plus the bare-text form, deduplicated, sorted."""
    t = str(page or "")
    return sorted({m.group(1) for m in MODEL_RX.finditer(t)} | {m.group(1) for m in MODEL_BARE_RX.finditer(t)})

def _fal_read(mid, fetch, now=None):
    """One candidate as (row, why): the row in the shape of a CLIP_MODELS row from fal's own page, schema and licence, or (None, the reason). R4: the free page first (WITH the id), then schema and licence."""
    from whatifs import clips as CL, scout as SC
    url = PROVIDERS["fal"]["page"].format(id=mid)
    try: info = parse_page(fetch(url), mid)
    except Exception as e: log(f"steward scout: {mid} page not read ({str(e)[:80]})", "WARN"); return None, "page not read"
    if info.get("status") == "unread": return None, "page not read"
    if info.get("status") != "ok": return None, f"fal lists it as {info.get('status')}"
    if not info.get("usd"): return None, "no price"
    props = CL._props(SC.fal_schema(mid)); d = props.get("duration") if isinstance(props.get("duration"), dict) else {}
    start = "image_url" if "image_url" in props else next((k for k in props if str(k).endswith("image_url") and not str(k).startswith(("end", "last", "tail"))), "")     # F15: never an end/last/tail picture
    num = lambda v, dflt: int(v) if isinstance(v, (int, float)) else dflt
    return {"id": mid, "name": " ".join(w for w in mid.split("/") if w not in ("fal-ai", "image-to-video")) or mid, "usd_s": {"-": round(float(info["usd"]) / 5, 6)},
            "min_s": num(d.get("minimum"), 5), "max_s": num(d.get("maximum"), 5), "dur": "str" if d.get("type") == "string" else "int", "start": start, "shape": "inferred",
            "elo": None, "ci": 0, "lic": SC.fal_licence([mid]).get(mid, ""), "status": "active", "page": url, "read": (now or now_utc()).date().isoformat()}, ""

PROVIDERS = {"fal": {"listing": "https://fal.ai/explore/image-to-video-apis", "page": "https://fal.ai/models/{id}", "ids": _fal_ids, "read": _fal_read}}      # MS1: a second provider later is ONE entry here

def _scout_seen():
    try: seen = json.loads(S("MODEL_SCOUT_SEEN") or "{}")
    except Exception: seen = {}
    return seen if isinstance(seen, dict) else {}

def _scout_log(now=None):
    """This ISO week's record of the scout (cell MODEL_SCOUT_LOG); a cell of another week, or one that cannot be read, is a fresh record."""
    d = (now or now_utc()).isocalendar(); week = f"{d[0]}-W{d[1]:02d}"
    try: rec = json.loads(S("MODEL_SCOUT_LOG") or "{}")
    except Exception: rec = {}
    rec = rec if isinstance(rec, dict) and rec.get("week") == week else {}
    def n(v):
        try: return max(0, int(v))
        except (TypeError, ValueError): return 0
    def ls(k): return [x for x in rec[k] if x] if isinstance(rec.get(k), list) else []
    return {"week": week, "pages": n(rec.get("pages")), "found": ls("found"), "queued": ls("queued"), "skipped": ls("skipped"), "unread": n(rec.get("unread")),
            "tested": rec.get("tested"), "tested_week": rec.get("tested_week") or "", "listing": rec.get("listing") or ""}

def _scout_log_save(rec):
    set_setting("MODEL_SCOUT_LOG", json.dumps({**rec, "found": rec["found"][-60:], "queued": rec["queued"][-10:], "skipped": rec["skipped"][-30:]}))

def scout_new(fetch, page, now=None):
    """v12 MS1: the image-to-video models on the provider's listing that the build does not know are read (free pages, at most MODEL_SCOUT_PAGES_WEEK an ISO week); one that
    clips.issues passes, that the month's line can pay and the price rule allows is queued for the automatic capped test (MODEL_CANDIDATES, "scout": True); every outcome goes
    to this week's record. A page is read again only after 28 days, a model he skipped never. Returns the week's record."""
    from whatifs import clips as CL, governor as G
    now = now or now_utc(); day = now.date().isoformat(); rec = _scout_log(now); seen = _scout_seen()
    known = {e.get("id") for es in ladders().values() for e in es} | {r.get("id") for r in CL.table()} | {current(r) for r in ROLE_SETTINGS}
    def fresh(i):                                                  # True = to be read (never read, or read SCOUT_DAYS ago); "skip" and an unreadable day = not
        d = seen.get(i)
        if d is None: return True
        try: return (now.date() - dt.date.fromisoformat(str(d))).days >= SCOUT_DAYS
        except ValueError: return False
    if not PROVIDERS["fal"]["ids"](page):                           # CR-PKMS SF3: the listing always shows the ladder's own models - no id at all = the list was not read
        log("steward scout: fal's model list could not be read (no image-to-video model on it)", "WARN"); rec["listing"] = "unread"; _scout_log_save(rec); return rec
    if rec.get("listing"): rec["listing"] = ""; _scout_log_save(rec)
    ids = [i for i in PROVIDERS["fal"]["ids"](page) if i not in known and not any(re.search(rx, i) for rx in FAMILY_RX) and fresh(i)]
    if not ids: return rec
    try: cap = int(str(S("MODEL_SCOUT_PAGES_WEEK")).strip())      # F16: a cell that does not parse reads 0 pages; R1: the pages of this ISO week are counted in the record
    except ValueError: cap = 0
    left = max(0, cap - rec["pages"]); todo = ids[:left]
    seen = {k: v for k, v in seen.items() if not fresh(k)}         # a day older than SCOUT_DAYS drops out of the cell; "skip" stays
    new = []
    for mid in todo:
        seen[mid] = day; rec["pages"] += 1; row = None
        try:                                                       # F16: the whole check of ONE model in one try - an error skips that model only
            row, why = PROVIDERS["fal"]["read"](mid, fetch, now); why = [why] if row is None else CL.issues(row)
            if not why and not (CL.usd_s(row) <= G.line_usd_s()): why = ["over the month's line"]
            if not why:
                usd = CL.usd(row, CL.SCENE_S)
                if not _price_ok("hero", current("hero"), usd): why = ["over the price rule"]
            if not why and not S("MODEL_AUTO_UPGRADE_ON", bool): why = ["automatic tests are off"]
        except Exception as e:
            log(f"steward scout: {mid} check failed ({str(e)[:100]})", "WARN"); why = ["check failed"]
        if why == ["page not read"]: seen.pop(mid, None)                 # CR-PKMS SF4: read again later, never locked out for 28 days
        if why: rec["skipped"].append({"id": mid, "why": str(why[0])[:140]}); continue
        new.append({"id": mid, "usd": usd, "found": iso(now), "scout": True, "row": row}); rec["queued"].append({"id": mid, "name": row["name"], "usd": usd})
    if new:
        cand = json.loads(S("MODEL_CANDIDATES") or "[]")
        cand += [c for c in new if not any(x.get("id") == c["id"] for x in cand)]
        set_setting("MODEL_CANDIDATES", json.dumps(cand[-6:]))
    rec["found"] = rec["found"] + [i for i in ids if i not in rec["found"]]; rec["unread"] = len(ids) - len(todo)
    set_setting("MODEL_SCOUT_SEEN", json.dumps(seen)); _scout_log_save(rec)
    log(f"steward scout: {len(ids)} new model(s) on the listing, {len(todo)} page(s) read, {len(new)} queued, {len(ids) - len(todo)} not read yet")
    return rec

TEST_HOLD_DAYS = 56                                           # MS1 (F10): a paid test's winner keeps its seat at most 8 weekly reviews

def won_paid_test(mid, rows, now=None):
    """v12 MS1 (F10): True only while the model in use `mid` holds its seat by a paid test: it is alive, the newest hero row of Model_Changes put it in with a why
    "tested better", that row is at most TEST_HOLD_DAYS old, and its table row has no rank yet, is not stale and fits the month's line. Otherwise False (the weekly
    pick rules, clips.review). Never raises."""
    try:
        from whatifs import clips as CL, governor as G
        from whatifs.core import parse_iso
        last = [r for r in store().rows("Model_Changes") if r.get("role") == "hero"][-1:]
        if not last or last[0].get("to") != mid or not str(last[0].get("why") or "").startswith("tested better"): return False
        ts = parse_iso(last[0].get("ts")); r = CL.row(mid, rows)
        if ts is None or r is None or not usable(mid): return False
        if (now or now_utc()) - ts > dt.timedelta(days=TEST_HOLD_DAYS): return False
        return bool(r.get("elo") is None and not r.get("stale") and CL.usd_s(r) is not None and CL.usd_s(r) <= G.line_usd_s())
    except Exception as e:
        log(f"steward: the paid-test seat of {mid} could not be checked ({scrub(e)[:100]})", "WARN"); return False

def scout_card(now=None):
    """v12 MS1: the week's ONE scout card (kind model_new, one a week by its key) when the scout found or did anything: how many models it found, the test in rupees per
    5-second clip, what was skipped and why, how many pages still wait; a Skip button for each model still queued (at most 3). Nothing found, nothing tested = no card."""
    rec = _scout_log(now or now_utc()); week = rec["week"]; t = rec.get("tested") if isinstance(rec.get("tested"), dict) else None
    if not (rec["found"] or rec["queued"] or rec["skipped"] or rec["unread"] or t or rec.get("listing")): return None
    def rs(u): return "Rs %d" % round(float(u) * S("USD_INR", float))
    text = f"Model scout this week: found {len(rec['found'])} new image-to-video model(s)."
    if rec.get("listing") == "unread": text += " fal's model list could not be read this week."      # CR-PKMS SF3
    if t:
        text += f" Tested: {t.get('name') or t.get('id')} {rs(t['usd'])} a clip"
        if t.get("new_score") is not None:
            text += (f" scored {float(t['new_score']):.1f} vs {float(t['cur_score']):.1f} for the current model ({rs(t['cur_usd'])} a clip) - "
                     + (f"adopted on {t['adopted']}" if t.get("adopted") else "not adopted"))
        else: text += f" - not run: {t.get('why') or 'no result'}"
        text += "."
    sk = [x for x in rec["skipped"] if isinstance(x, dict)]
    if sk: text += " Skipped: " + "; ".join(f"{x.get('id')} ({x.get('why')})" for x in sk[:6]) + (f"; and {len(sk) - 6} more" if len(sk) > 6 else "") + "."
    if rec["unread"]: text += f" Not read yet: {rec['unread']}."
    try: held = {x.get("id") for x in json.loads(S("MODEL_CANDIDATES") or "[]") if isinstance(x, dict)}
    except Exception: held = set()
    buttons = [(f"Skip {q.get('name') or q['id']}", f"SKIPMODEL {q['id']}") for q in rec["queued"] if isinstance(q, dict) and q.get("id") in held][:3] or [("OK", "OK")]
    from whatifs import notify as NT
    return NT.send("model_new", text, buttons, tier="week", default="nothing changes", expires_h=24 * 6, dedupe_key=f"scout|{week}")

def apply_planned(now=None):
    """Daily: planned switches whose date has come (unless the owner said KEEP)."""
    sanitize()                                                # v10.1b: never apply a plan built on a misread date
    now = now or now_utc()
    try: plan = json.loads(S("MODEL_PLANNED") or "{}")
    except Exception: plan = {}
    done = []
    for role, p in list(plan.items()):
        if p.get("keep"): continue
        if p.get("on") and now.date().isoformat() >= p["on"]:
            switch(role, {"id": p["to"], "usd": p.get("usd")}, p.get("why", "planned"), tier="week"); done.append(role); plan.pop(role)
    set_setting("MODEL_PLANNED", json.dumps(plan)); return done

def _answer(row, choice):
    c = str(choice).upper()
    if c.startswith(("USENEW ", "KEEPNEW ")):                  # v12 DRIFT step 16: a voice / picture model_new card
        from whatifs import drift as DR
        return DR.answer_new(row, choice)
    if c.startswith("KEEP "):
        role = choice.split()[1].lower(); plan = json.loads(S("MODEL_PLANNED") or "{}")
        if role in plan: plan[role]["keep"] = True; set_setting("MODEL_PLANNED", json.dumps(plan))
        return f"kept the current {role} model until it stops (then the ladder takes over)"
    if c.startswith("SKIPMODEL "):
        mid = choice.split()[1]; cand = [x for x in json.loads(S("MODEL_CANDIDATES") or "[]") if x.get("id") != mid]
        set_setting("MODEL_CANDIDATES", json.dumps(cand))
        set_setting("MODEL_SCOUT_SEEN", json.dumps({**_scout_seen(), mid: "skip"}))      # v12 MS1 (F12): a model he skipped is never read again
        return f"{mid} will not be tested"
    if c.startswith("SWITCHNOW "):
        role = choice.split()[1].lower(); plan = json.loads(S("MODEL_PLANNED") or "{}")
        if role in plan: p = plan.pop(role); set_setting("MODEL_PLANNED", json.dumps(plan)); switch(role, {"id": p["to"], "usd": p.get("usd")}, "owner: switch now"); return "switched"
    return "recorded"

def register():
    from whatifs import notify as NT
    for k in ("model_plan", "model_new", "model_switch", "model_upgrade"): NT.register(k, on_answer=_answer)

def test_candidates(now=None):
    """Weekly: run the capped automatic bake-off for queued candidates; schedule a switch when one is clearly better."""
    if not S("MODEL_AUTO_UPGRADE_ON", bool): return None
    cand = json.loads(S("MODEL_CANDIDATES") or "[]")
    if not cand: return None
    c = cand[0]
    slog = _scout_log(now or now_utc()); week = slog["week"]
    if c.get("scout") and slog.get("tested_week") == week: return None          # MS1 (F11): one scouted test a week, however often the Sunday block runs
    if c.get("void_week") == week: return None                                  # PATCH1 C3: a test voided by an outage of the model in use is run again the next ISO week, never the same day
    if c.get("scout"): slog["tested_week"] = week; _scout_log_save(slog)
    from whatifs import bakeoff as BK, clips as CL
    cur_usd = price_of("hero", current("hero")) or S("PRICE_KLING_USD", float)
    if bool(c.get("row")): CL.TRIAL[c["id"]] = c["row"]                               # PATCH1 C3 (SG-MED5): the paid test buys the candidate's clips by its OWN row (a scouted model has no table row yet)
    try:
        try: res = BK.judge_pair(current("hero"), cur_usd, c["id"], c["usd"])
        except Exception as e:                                                        # CR-PKMS SF9: said on the card, the candidate leaves the queue; never a skipped weekly block
            log(f"steward: the test of {c['id']} failed ({scrub(e)[:100]})", "WARN"); res = {"ok": False, "why": f"the test failed: {scrub(e)[:100]}"}
    finally: CL.TRIAL.pop(c["id"], None)
    if (res or {}).get("void") and int(c.get("voids") or 0) < 1:                      # PATCH1 C3: an outage of the model in use voids the test - the candidate is tested once more, the next Sunday
        set_setting("MODEL_CANDIDATES", json.dumps([{**c, "voids": 1, "void_week": week}] + cand[1:]))
    else: set_setting("MODEL_CANDIDATES", json.dumps(cand[1:]))
    if c.get("scout"):                                                                # MS1: the result (both scores and prices, or why the cap refused it) goes to the week's record
        slog["tested"] = {"id": c["id"], "name": (c.get("row") or {}).get("name") or c["id"], "usd": c["usd"], "cur_usd": cur_usd, "adopted": "",
                          "cur_score": (res or {}).get("cur_score"), "new_score": (res or {}).get("new_score"), "why": str((res or {}).get("why") or "")[:140]}
        _scout_log_save(slog)
    if not res or not res.get("ok"): return res
    if res["new_score"] - res["cur_score"] >= S("MODEL_UPGRADE_MARGIN", float):
        on = ((now or now_utc()).date() + dt.timedelta(days=S("MODEL_UPGRADE_NOTICE_DAYS", int))).isoformat()
        plan = json.loads(S("MODEL_PLANNED") or "{}"); plan["hero"] = {"to": c["id"], "usd": c["usd"], "on": on, "why": f"tested better ({res['new_score']:.1f} vs {res['cur_score']:.1f})"}
        set_setting("MODEL_PLANNED", json.dumps(plan))
        if c.get("scout"): slog["tested"]["adopted"] = on; _scout_log_save(slog)
        if c.get("row"):                                                              # MS1 / AF-L4 (audit f): every winner's row joins the table, a family version's too (the weekly refresh keeps its licence, schema and price honest)
            from whatifs import clips as CL
            CL.add_row(c["row"])
        from whatifs import notify as NT
        NT.send("model_upgrade", f"Test result: {c['id']} scored {res['new_score']:.1f}/10 vs {res['cur_score']:.1f} for the current model, at ${c['usd']}/clip. Switching on {on}.",
                [("Keep current", "KEEP hero"), ("Switch now", "SWITCHNOW hero"), ("Discuss", "DISCUSS model hero")], tier="week", default=f"switch on {on}", expires_h=24 * 4, dedupe_key=f"upg|{c['id']}")
    return res

def sanitize():
    """v10.1b: undo what the old parser wrote: retirement dates shared by MODEL_SHARED_DATE_MAX+ models, plans built on them, a switch they
    caused, and their unanswered cards. Safe to run any number of times. Returns what it cleaned."""
    h = health(); dates = {}
    for mid, e in h.items():
        if e.get("retire_on"): dates.setdefault(e["retire_on"], []).append(mid)
    bad = {d for d, m in dates.items() if len(m) >= S("MODEL_SHARED_DATE_MAX", int)}
    if not bad: return {}
    for e in h.values():
        if e.get("retire_on") in bad:
            e.pop("retire_on", None)
            if e.get("status") == "deprecating": e["status"] = "ok"
    _save(h)
    try: plan = json.loads(S("MODEL_PLANNED") or "{}")
    except Exception: plan = {}
    dropped = [r for r, p in plan.items() if any(d in str(p.get("why", "")) for d in bad)]
    for r in dropped: plan.pop(r)
    set_setting("MODEL_PLANNED", json.dumps(plan))
    reverted = []
    from whatifs.drift import SWITCH_KINDS                 # v12 DRIFT (review change 6): only the switch rows, never a candidate / canary row
    for r in [x for x in store().rows("Model_Changes") if str(x.get("kind") or "") in SWITCH_KINDS]:
        if any(d in str(r.get("why", "")) for d in bad) and current(r.get("role", "")) == r.get("to"):
            key, pk = ROLE_SETTINGS[r["role"]]; set_setting(key, r.get("from")); reverted.append(r["role"])
            usd = price_of(r["role"], r.get("from"))
            if pk and usd is not None: set_setting(pk, str(usd))
            _log(r["role"], r.get("to"), r.get("from"), "undo: switch was based on a misread retirement date")
    n = 0
    for row in store().rows("Owner_Actions"):
        if row.get("kind") in ("model_plan", "model_switch") and str(row.get("status", "")).upper() in ("", "QUEUED", "PENDING", "SENT", "OPEN") \
                and any(d in str(row.get("text", "")) for d in bad):
            store().update("Owner_Actions", "id", row["id"], {"status": "WITHDRAWN", "answer": "withdrawn: misread retirement date"}); n += 1
    log(f"steward: cleaned a misread retirement date ({', '.join(sorted(bad))}): plans dropped {dropped}, switches undone {reverted}, cards withdrawn {n}", "WARN")
    return {"dates": sorted(bad), "plans": dropped, "reverted": reverted, "cards": n}

