"""Every open card asks "am I settled?" at each tick, by the test its kind registers; a settled card closes with a plain reason. See docs/CURRENT/SYSTEM.md."""
import re

from whatifs.core import S, iso, log, scrub, store

PREFIX = "closed by itself: "      # the answer of a card this module closed (both screens name it with notify.closed_label)
DEAD = ("KILLED", "DROPPED", "FAILED")
VIDEO_KINDS = ("special_ready", "special_review", "contract_hold", "floor_hold", "look_hold", "creative_review", "floor_eye", "shorts_kept",
               "title_pick", "short_title", "prepublic", "hd_blocked", "old_private")      # settled once the video is public or gone (an upload alone is not: most wait, private, for his Approve)
SHEET_LINE = re.compile(r"on the line ([A-Z][A-Z0-9_]{2,}) in your Sheet")

def _video(ref):
    """(tab, row) of the long video or Short `ref` names (its id or its YouTube id); (None, None) when no row names it."""
    ref = str(ref or "").strip()
    if not ref: return None, None
    for tab, keys in (("Episodes", ("episode_id", "yt_id")), ("Specials", ("id", "yt_id"))):
        for r in store().rows(tab):
            if any(str(r.get(k) or "") == ref for k in keys): return tab, r
    return None, None

def _public(tab, r):
    s = str(r.get("status") or "").upper()
    if tab == "Episodes":
        from whatifs.dash import PUBLIC_LONG
        return s in PUBLIC_LONG or bool(str(r.get("public_at") or "").strip())
    return s.startswith("POSTED") and bool(str(r.get("yt_id") or "").strip())

def video_settled(row):
    """A video's card: the video gone (killed, dropped, failed) or public settles it; uploaded and still private does not (it waits for his Approve)."""
    if row.get("kind") not in VIDEO_KINDS: return ""
    tab, r = _video(row.get("episode_id"))
    if not r: return ""
    if str(r.get("status") or "").upper() in DEAD: return "the video was dropped"
    if _public(tab, r): return "the video is public"
    return ""

def merge_settled(row):
    """A Merge card: its pull request merged or closed on GitHub by any route, or its change already in main."""
    from whatifs import builds as BD
    n = str(row.get("text_ref") or "").strip() or BD._pr_of(row)
    return BD.pr_settled(n) if n else ""

def repair_settled(row):
    """23 Dec 2026: a repair that waited for his Merge: the pull request its text names is merged or closed. A repair that did not come off names a run, not a change: his Done closes it."""
    from whatifs import builds as BD
    m = re.search(r"/pull/(\d+)", str(row.get("text") or ""))
    return BD.pr_settled(m.group(1)) if m else ""

def balance_settled(row):
    """A ran-out card: the balance reads good again."""
    from whatifs import dash as D
    p = str(row.get("dedupe_key") or "").split("|", 1)[-1]
    ids = {"anthropic": "claude"}.get(p, p)
    if ids == "google":                                          # G2: the card stands while the counted balance does not hold one Short
        from whatifs import publicdoor as DOOR
        if DOOR.google_short(): return ""
    b = next((b for b in D._balance_rows() if b.get("id") == ids), None)
    return f"{b['name']} reads enough again" if b and b.get("state") == "OK" else ""

def newer_settled(row):
    """A "newer version" card: the setting already holds the newer one."""
    m = re.match(r"^drift\|(?:cand|avnew|preview)\|([^|]+)\|(.+)$", str(row.get("dedupe_key") or ""))
    if not m: return ""
    from whatifs import drift as DR
    return "the newer version is already in use" if str(DR._current().get(m.group(1)) or "") == m.group(2) else ""

def sheet_settled(row):
    """A card that asks for a step in his Sheet: the cell it names holds a value (the YouTube audit: "sent" or "approved")."""
    if row.get("kind") == "api_audit":
        return "the audit form is marked sent in your Sheet" if str(S("API_AUDIT_STATUS") or "").strip().lower() in ("sent", "approved") else ""
    if row.get("kind") == "api_audit_wait": return "you wrote Google's answer in your Sheet" if str(S("API_AUDIT_STATUS") or "").strip().lower() == "approved" else ""
    m = SHEET_LINE.search(str(row.get("text") or ""))
    return "your Sheet holds it now" if m and str(S(m.group(1)) or "").strip() else ""

def machine_settled(row):
    """T28 of job 26: a machine-time line that is no longer true (machine_time.settled)."""
    from whatifs import machine_time as MT
    return MT.settled(row)

def advisor_settled(row):
    """T28 of job 26: the advisor's "This week: spend Rs X of Rs Y" - its ISO week is over, or Y is no longer the month's cap (the money section shows the live figures)."""
    import re as _re
    from whatifs import governor as G
    wk = str(row.get("dedupe_key") or "").split("|", 1)[-1]; now = G.now_utc()
    if wk != now.strftime("%G-W%V"): return "its week is over"
    m = _re.search(r" of Rs ([0-9,]+)", str(row.get("text") or ""))
    return "the month's cap changed since" if m and int(m.group(1).replace(",", "")) != round(G.cap_inr()) else ""

def advice_settled(row):
    """T28 of job 26: a recharge advice whose month is over or that names a day already past (gemini_low: its week is over)."""
    import re as _re
    from whatifs import governor as G
    k = str(row.get("dedupe_key") or "").split("|"); now = G.now_utc(); today = now.date().isoformat()
    if k[0] == "gemini_low": return "its week is over" if len(k) > 1 and k[1] != now.strftime("%G-W%V") else ""
    if k[0] != "advice": return ""
    if len(k) > 1 and k[1] < now.strftime("%Y-%m"): return "its month is over"
    return "a day it names has passed" if any(d < today for d in _re.findall(r"\b(\d{4}-\d{2}-\d{2})\b", str(row.get("text") or ""))) else ""

def credit_line_settled(row):
    """T28 of job 26: the ask "Has your Claude credit arrived?" once its line no longer waits in CLAUDE_CREDIT_PENDING (his tap on a later ask settled it)."""
    from whatifs.org import finance as FI
    k = str(row.get("dedupe_key") or "").split("|")
    if len(k) < 3: return ""
    return "" if any(p["from"] == k[1] and p["until"] == k[2] for p in FI.pending()) else "the credit line is settled"

def watchdog_settled(row):
    """DESK Q1 (22 Dec 2026): "the watchdog has not run" - the pipeline is paused (a paused tick returns before the watchdog), or it ran again."""
    from whatifs.manage import paused
    from whatifs.org import memos as MEM
    if paused(): return "the pipeline is paused and its watchdog rests with it"
    age = MEM.watchdog_age_h()
    return "the watchdog ran again" if age is not None and age <= MEM.WATCHDOG_LATE_H else ""

def currency_settled(row):
    """22 Dec 2026: the WhatsApp account's currency (wa.currency_watch, read every day) is the rupee now."""
    return "the WhatsApp account is in rupees" if str(S("WA_CURRENCY_SEEN") or "").startswith("INR") else ""

def month_stop_settled(row):
    """1 Jan 2027 (item 1882): a stop of ONE month's machine time ("until 1 Jan") whose month is over. Every other stop waits for its own cause or his Seen."""
    from whatifs import governor as G
    m = re.match(r"^pipeline_stop\|machine(?:_base)?\|(\d{4}-\d{2})$", str(row.get("dedupe_key") or ""))
    return "its month is over" if m and m.group(1) < G.now_utc().strftime("%Y-%m") else ""

def duty_settled(row):
    """1 Jan 2027: the dated duty "buy Claude credit before the free line ends", once a later free line pays: the card of that line's own end asks him (unwatched.claude_card)."""
    m = re.match(r"^duty(?:_late)?\|(\d{4}-\d{2}-\d{2})\|Claude API credit\b", str(row.get("dedupe_key") or ""))
    if not m: return ""
    from whatifs import governor as G
    from whatifs.org import finance as FI
    now = G.now_utc(); end = FI.free_until(now)
    return "a later free credit pays Claude now" if end > m.group(1) and end >= now.date().isoformat() else ""

TESTS = {"pipeline_stop": month_stop_settled, "duty": duty_settled, **{k: video_settled for k in VIDEO_KINDS}, "build_ready": merge_settled, "repair_waiting": repair_settled, "recharge": balance_settled,
         "text_model_new": newer_settled, "model_new": newer_settled, "model_preview_only": newer_settled, "api_audit": sheet_settled, "api_audit_wait": sheet_settled, "api_drift": sheet_settled,
         "machine_time": machine_settled, "advisor": advisor_settled, "advice": advice_settled, "credit_line": credit_line_settled,      # T28 of job 26
         "wa_currency": currency_settled, "org_watchdog": watchdog_settled}      # DESK Q1: the one alarm here - every other alarm waits for its own cause or his Seen

def register(kind, fn):
    """A kind's own test: fn(row) -> a plain reason when the card is settled, else ""."""
    TESTS[kind] = fn

def settled(row):
    """DESK Q1: the reason ONE open row is settled, or "" - also when its kind has no test, the test cannot look, or SETTLE_ON is off (notify.alarm_retry:
    an alarm is kept back only by a reason that was read). Never raises."""
    fn = TESTS.get(row.get("kind")) if S("SETTLE_ON", bool) else None
    try: return fn(row) if fn else ""
    except Exception as e: log(f"settle: {row.get('id')} could not be checked ({scrub(e)[:100]}) - it is still said", "WARN"); return ""

def run():
    """Ask every open card its kind's test; close the settled ones (ANSWERED, channel "self", the reason). A test that cannot look leaves its card. Returns how many closed."""
    if not S("SETTLE_ON", bool): return 0
    from whatifs import notify as NT
    n = 0
    for r in NT.open_rows():
        fn = TESTS.get(r.get("kind"))
        if not fn: continue
        try: why = fn(r)
        except Exception as e: log(f"settle: {r.get('id')} could not be checked ({scrub(e)[:100]}) - it stays open", "WARN"); continue
        if not why: continue
        try:
            store().update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": (PREFIX + why)[:120], "channel": "self"}); n += 1
        except Exception as e: log(f"settle: {r.get('id')} was not closed ({scrub(e)[:100]})", "WARN")
    if n: log(f"settle: {n} card(s) closed by themselves: their matter was settled by another route")
    return n
