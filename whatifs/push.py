"""The push to 31 Jan (ROLES B5, his item 639: "act more aggressively until jan end"): while he has tapped Start and until PUSH_UNTIL, the Shorts run at PUSH_SHORTS_PER_WEEK and the month's count follows; a Short that takes off gets one more Short a day on it while they pull, paid ONLY from the winner's part of the push's money; the push's money is set through the per-month cap override (MONTH_CAP_OVERRIDES). Every gate and the money door are unchanged. After the date or his Stop, the cells go back as before by themselves. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, math, calendar, datetime as dt
from whatifs.core import cost_rows, S, log, store, iso, month_entries, now_utc, parse_iso, set_setting

EP_PREFIX = "PSH"        # a winner's daily Short of the push: every cost of it is charged to the winner's part (governor.extras_allowed kind "push")

def _today(now=None):
    from whatifs.notify import IST
    return (now or now_utc()).astimezone(IST).date().isoformat()

LAST_MONTH = "2026-12"   # ruling 28 (26 Dec 2026): from January the push has no money and no counts of its own - long films come first

def _past(now=None): return _month(now) > LAST_MONTH

NO_END = "no end"        # row 28 (24 Dec 2026): the word in PUSH_UNTIL that lets the push go on - written by his tap (ask_end) alone; an empty cell is no such word, it switches the push off

def _until(): return str(S("PUSH_UNTIL") or "").strip()[:10]

def endless(): return _until().lower() == NO_END

def on(now=None):
    """The push runs: his Start set PUSH_ON, and his India date is not past PUSH_UNTIL, or that cell holds the word "no end". FALSE = the old bytes everywhere."""
    return S("PUSH_ON", bool) and bool(_until()) and (endless() or _today(now) <= _until())

def _entry(m, mk):
    """The month's entry in a cell by month; with no end the newest one before it, so a month nobody wrote in goes on as the last one did. Never read so: a month's money limit (limit_all_in) -
    after the last written month his own cap cells hold it."""
    return m.get(mk) if mk in m or not endless() else next((m[k] for k in sorted(m, reverse=True) if k < mk), None)

def money():
    """{month: {"add": rupees on top of the month's present cap | "limit": the month's cap all-in, "winner": the part spendable only on a winner's
    daily Shorts}} from cell PUSH_MONEY (the desk's figures; his own figures go in the same cell)."""
    try: m = json.loads(S("PUSH_MONEY") or "{}")
    except Exception: m = {}
    return {k: v for k, v in (m.items() if isinstance(m, dict) else []) if isinstance(v, dict) and len(str(k)) == 7 and str(k) <= LAST_MONTH}

def _month(now=None): return (now or now_utc()).strftime("%Y-%m")

def limit_all_in(now=None):
    """The month's cap all-in (the breakout fund and the revenue share inside it) while the push's money stands for a month with a 'limit': the
    figure the push wrote, as long as MONTH_CAP_OVERRIDES still holds it (a value he changed since is his, as before) - from his Start to the
    daily job's end of it, so the hours between the India date's end and that job never pass it. None otherwise."""
    if not S("PUSH_ON", bool): return None
    mk = _month(now); w = _parse(S("PUSH_WROTE")).get(mk)
    if w is None or "limit" not in (money().get(mk) or {}) or _parse(S("MONTH_CAP_OVERRIDES")).get(mk) != w: return None
    try: return float(w)
    except ValueError: return None

def winner_part(now=None):
    if not on(now) or _past(now): return 0.0
    try: return max(0.0, float((_entry(money(), _month(now)) or {}).get("winner") or 0))
    except (TypeError, ValueError): return 0.0

def winner_spend(now=None):
    """This month's Cost_Log rupees of the push's winner Shorts (episode ids starting PSH)."""
    mk = _month(now); tot = 0.0
    for r in cost_rows(store().rows("Cost_Log")):
        if r.get("basis") == "summary" or not str(r.get("ts", "")).startswith(mk) or not str(r.get("episode_id") or "").startswith(EP_PREFIX): continue
        try: tot += float(r.get("inr") or 0)
        except Exception: pass
    return tot

def winner_left(now=None):
    """The winner's part not yet spent this month: kept out of production's room (governor.production_room_inr) and the only money a push winner
    Short may spend (governor.extras_allowed kind 'push'). 0 while the push is off."""
    return max(0.0, winner_part(now) - winner_spend(now)) if on(now) else 0.0

# ------------------------------------------------------------------ the cadence
def terms(now, per_w, per_m):
    """(Shorts a week, Shorts this month, gap hours or None): while the push runs, the month's rate (week_rate) and the month's count follows it
    (that rate over the month's days, or his count in PUSH_MONTH_SHORTS); the gap 24 x floor(7 / the rate). Off: as given (old bytes). While the story road runs the count is
    governor.shorts_plan, push on or off; long films first: the rate and the gap stay as given too."""
    from whatifs import governor as G, storyshort as STY
    if G.long_first(): return per_w, G.shorts_plan(now), None      # long films first: the push never raises the Shorts above the month's count
    top = G.shorts_plan(now) if STY.on() else None
    if not on(now) or _past(now): return per_w, per_m if top is None else top, None
    w = max(per_w, week_rate(now)); days = calendar.monthrange(now.year, now.month)[1]
    fixed = month_shorts().get(now.strftime("%Y-%m"))
    return w, max(per_m, fixed if fixed is not None else math.ceil(w * days / 7)) if top is None else top, 24.0 * max(1, 7 // max(1, w))

def week_rate(now):
    """The push's Shorts a week this month: PUSH_SHORTS_PER_WEEK, or - while that cell still holds its default - the month's entry in PUSH_WEEK_SHORTS."""
    from whatifs.core import DEFAULTS
    if str(S("PUSH_SHORTS_PER_WEEK") or "").strip() == DEFAULTS["PUSH_SHORTS_PER_WEEK"][0]:
        dated = _entry(_by_month("PUSH_WEEK_SHORTS"), now.strftime("%Y-%m"))
        if dated is not None: return dated
    return S("PUSH_SHORTS_PER_WEEK", int)

def month_shorts():
    """{YYYY-MM: the month's Shorts count he set by his word} from cell PUSH_MONTH_SHORTS; a bad cell or entry counts as none (the rate's figure)."""
    return _by_month("PUSH_MONTH_SHORTS")

def _by_month(key, last=None, zero=False):
    """{YYYY-MM: a whole number above 0} from a JSON cell; a bad cell or entry counts as none. `last` = the latest month read (job 95 (7): the films' cell reads every month).
    zero=True (job 104 (8), the films' cell only): a month set to 0 is kept as 0 = none that month."""
    try: m = json.loads(S(key) or "{}")
    except Exception: m = {}
    out = {}
    for k, v in (m.items() if isinstance(m, dict) else []):
        try:
            if len(str(k)) == 7 and str(k) <= (last or LAST_MONTH) and (int(v) > 0 or zero and int(v) == 0): out[str(k)] = int(v)      # LAST_MONTH read now, not when the module loaded
        except (TypeError, ValueError): pass
    return out

def order_due(now=None):
    """The push's daily Short on a winner, or None: a Short the fast clock found a winner (ladder's follow-up order) that is not over (shorts2.hit_over: it still
    pulls; the desk, 24 Dec 2026: no number of follow-ups, no last day, no count for all hits of a month - the money below is the limit), no follow-up Short of any
    winner tried in the last 24 hours (a planned Short that told one counts), and its topic not given up (held twice). An order dict like ladder's, with
    push=True and the winner's format. The money (kind 'push') is asked HERE as well as in the run: an order it refuses is told once and is not due,
    so it never stands before the planned Shorts. Asked by shorts2.extra_due, on a day with no planned Short due only."""
    now = now or now_utc()
    if not on(now): return None
    from whatifs import shorts2 as SH, ladder as LAD
    rows = SH._rows()
    def t(r): return parse_iso(r.get("ts"))
    if any((SH._followup(r) or str(r.get("follow_of") or "")) and t(r) and 0 <= (now - t(r)).total_seconds() < 86400 for r in rows): return None
    shorts = {str(r.get("id")): r for r in rows}; _made, dropped = SH._spent_premises()
    off = {x.get("video_key") for x in store().rows(LAD.QUEUE) if x.get("status") == "DECLINED"}      # his "Stop it" holds for the whole hit: after the first follow-up it is a row of its own
    for q in reversed(store().rows(LAD.QUEUE)):
        w = shorts.get(str(q.get("video_key") or "")); tq = parse_iso(q.get("ts"))
        if q.get("video_key") in off: continue
        if not str(q.get("plan") or "1 ").startswith("1 "): continue          # one owner of a hit: an order of more than one Short is the ladder's alone
        if not w or not tq or tq > now: continue
        prem = str(SH._order_premise(q)).strip().lower()
        if SH.given_up(q) or prem in dropped or SH.hit_over(q, rows): continue
        from whatifs import formats as FMT, governor as G
        fmt = str(w.get("format") or ""); ok, why = G.extras_allowed(SH.est_inr(fmt) if fmt in FMT.SHORTS else G.short_inr(), kind="push")
        if ok: return dict(q, push=True, format=fmt)
        _tell_fit(w, SH.hit_made(q, rows), why); return None
    return None

def _tell_fit(w, made, why):
    """The month's money pays no further follow-up of this winner: he is told once, in one plain line, how many of its daily Shorts fitted."""
    try:
        from whatifs import governor as G, notify as NT
        key = f"push|winner_fit|{w.get('id')}"
        if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return
        log(f"push: the winner {w.get('id')} gets {made} follow-up Short(s) - {why}")
        NT.send("strategy", f"'{w.get('title') or w.get('premise')}' took off: {made} follow-up Short{' is' if made == 1 else 's are'} made. The month's money pays "
                f"{'its long films first, then its planned Shorts,' if G.long_first() else 'its planned Shorts and long videos first'} and does not reach an extra one today; the planned Shorts go on with its follow-ups while they pull. Nothing to do.", tier="week", expires_h=NT.INFORM_KEEP_H, dedupe_key=key)
    except Exception as e: log(f"push: the winner's count that fits was not told ({type(e).__name__})", "WARN")

def kind(ep):
    """The money kind of a follow-up Short: 'push' for the push's winner Short (paid only from the winner's part), else 'breakout' (as before)."""
    return "push" if str(ep or "").startswith(EP_PREFIX) else "breakout"

# ------------------------------------------------------------------ his card, his Start, his Stop, the date
def _base(mk):
    """The month's cap as it stands before the push, without what the code adds on top (the breakout fund, the revenue share): his override, else
    the cap's own rule."""
    from whatifs import governor as G
    ov = G.month_override_inr(mk)
    if ov is not None: return ov
    return min(S("BUDGET_CEILING_INR", float), max(S("BUDGET_FLOOR_INR", float), G.typed_last_month_revenue() * S("REVENUE_SHARE", float)))      # the cap's own rule: an estimate never raises a cap, so the base is counted from typed revenue alone

def _writes(now=None):
    """{month: the override the push writes} for this month and later: 'add' = the month's cap as it stands + add; 'limit' = the limit."""
    now = now or now_utc(); here = _month(now); out = {}
    for mk, m in sorted(money().items()):
        if mk < here: continue
        try: out[mk] = float(m["limit"]) if "limit" in m else _base(mk) + float(m.get("add") or 0)
        except (TypeError, ValueError): continue
    return out

def limits(now=None):
    """{month: its cap under the push, as he reads it}: 'add' = the month's present cap (with what the code adds on top: the breakout fund, the
    revenue share) + add; 'limit' = the limit, all-in."""
    from whatifs import governor as G
    now = now or now_utc(); here = _month(now); out = {}
    for mk, v in _writes(now).items():
        m = money()[mk]; out[mk] = v if "limit" in m else v + (max(0.0, G.cap_inr() - _base(here)) if mk == here else 0.0)
    return out

def _names(mk): return dt.date(int(mk[:4]), int(mk[5:7]), 1).strftime("%B")

def offer(now=None):
    """ONE card, once: the push, with its figures - Start or Keep present plan (THIRD PR T14: 17 characters, whole on WhatsApp's 20). Only his tap on Start turns PUSH_ON on; silence keeps the plan."""
    now = now or now_utc()
    if str(S("PUSH_OFFERED") or "").strip() or S("PUSH_ON", bool) or not _until() or endless() or _today(now) > _until(): return None
    from whatifs import governor as G, notify as NT
    if G.budget_mode() == "runway": return None
    lim = limits(now)
    if not lim: return None
    end = dt.date.fromisoformat(_until())
    from whatifs import storyshort as STY
    pace = f"{'long films first, then ' if G.long_first() else ''}up to {G.shorts_plan(now)} Shorts a month" if STY.on() else f"{S('PUSH_SHORTS_PER_WEEK', int)} Shorts a week"
    text = (f"Push to {end.day} {end:%b}: {pace}, limit " + " / ".join(f"Rs {v:,.0f} {_names(k)}" for k, v in lim.items())
            + f". While a Short takes off, one more a day on it while they pull, paid only from "
            + " / ".join(f"Rs {float((money().get(k) or {}).get('winner') or 0):,.0f}" for k in lim) + " of those limits. It ends by itself after "
            + f"{end.day} {end:%b}; Stop any day.")
    aid = NT.send("push", text, [("Start", "PUSH START"), ("Keep present plan", "PUSH KEEP")], tier="now", default="the present plan stays", expires_h=72, dedupe_key="push|offer")
    set_setting("PUSH_OFFERED", f"{iso(now)} {aid}"); return aid

def _parse(s):
    out = {}
    for part in month_entries(s):
        k, _, v = part.strip().partition("=")
        if k.strip(): out[k.strip()] = v.strip()
    return out

def _join(d): return ",".join(f"{k}={v}" for k, v in sorted(d.items()))

def start(now=None):
    """His Start: the push's money goes into MONTH_CAP_OVERRIDES (what was there is kept to put back), PUSH_ON TRUE, the panel line."""
    now = now or now_utc()
    if S("PUSH_ON", bool) or not endless() and _today(now) > _until(): return False
    cur = str(S("MONTH_CAP_OVERRIDES") or ""); d = _parse(cur)
    wrote = {k: f"{v:.0f}" for k, v in _writes(now).items()}; d.update(wrote)
    set_setting("PUSH_SAVED", cur); set_setting("PUSH_WROTE", _join(wrote)); set_setting("MONTH_CAP_OVERRIDES", _join(d)); set_setting("PUSH_ON", "TRUE")
    log(f"push: started by his tap - month caps {_join(wrote)} (were: {cur or 'none'}), until {_until()}")
    panel(now); return True

def stop(why, now=None):
    """The push ends (his Stop, or its date passed): every month cap it wrote goes back to what was there (a value he changed since stays his),
    PUSH_ON FALSE, the panel line closes. No tap is needed."""
    now = now or now_utc(); cur = _parse(S("MONTH_CAP_OVERRIDES")); saved = _parse(S("PUSH_SAVED")); wrote = _parse(S("PUSH_WROTE"))
    for k, v in wrote.items():
        if cur.get(k) != v: continue                                  # he changed it after the Start: his
        if k in saved: cur[k] = saved[k]
        else: cur.pop(k, None)
    set_setting("MONTH_CAP_OVERRIDES", _join(cur)); set_setting("PUSH_WROTE", ""); set_setting("PUSH_ON", "FALSE")
    from whatifs import notify as NT
    NT.close_key(END_KEY, f"the push ended: {why}", prefix=True)
    st = store()
    for r in st.rows("Owner_Actions"):
        if r.get("dedupe_key") == "push|on" and r.get("status") in ("OPEN", "QUEUED"):
            st.update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(now), "answer": f"ended: {why}"[:120]})
    log(f"push: ended ({why}) - the month caps are back as before: {_join(cur) or 'none'}")
    return True

def panel(now=None):
    """His panel's one line while the push runs: until when, this month's spend / its limit, Stop. Kept current by the daily job."""
    now = now or now_utc()
    if not on(now): return None
    from whatifs import governor as G, notify as NT
    end = None if endless() else dt.date.fromisoformat(_until())
    text = f"Push on {till()}: Rs {G.own_spend_inr():,.0f} spent of Rs {G.cap_inr():,.0f} this month for AI and services (winner Shorts Rs {winner_spend(now):,.0f} of Rs {winner_part(now):,.0f})."
    st = store(); row = next((r for r in st.rows("Owner_Actions") if r.get("dedupe_key") == "push|on" and r.get("status") in ("OPEN", "QUEUED")), None)
    if row:
        st.update("Owner_Actions", "id", row["id"], {"text": text}); return row["id"]
    last = dt.datetime.combine((end or now.astimezone(NT.IST).date() + dt.timedelta(days=31)) + dt.timedelta(days=1), dt.time(0, 0), tzinfo=NT.IST)          # it stands until the push ends (the daily job closes it); never the 14-day close of an inform row
    return NT.send("push_on", text, [("Stop", "PUSH STOP")], tier="week", expires_h=max(1.0, (last - now).total_seconds() / 3600 + 24), dedupe_key="push|on")

def daily(now=None):
    """The daily learning job: the one offer (once), the date's end (by itself), the panel line's numbers."""
    now = now or now_utc()
    if S("PUSH_ON", bool) and not on(now): return stop("its date passed", now)
    if on(now): ask_end(now); return panel(now)
    return offer(now)

def till():
    """How long the push runs, as he reads it."""
    return "with no end date" if endless() else f"until {_on_day(_until())}"

END_KEY, END_LAST_DAYS = "push|noend", 7

def ask_end(now=None):
    """Row 28: ONE card at his Resume and, unanswered, once more in the push's last week: may the count go on after its last day? Only his tap writes the word; silence lets the date end it.
    His money limits are not touched by either answer."""
    from whatifs import makeup as MU, notify as NT
    from whatifs.manage import paused
    now = now or now_utc()
    if MU.no_count(): NT.close_key(END_KEY, "no count ends a month any more"); return None      # board row 5: the films go on as the money pays them, whatever he would answer
    if not on(now) or endless() or paused(): return None
    end = dt.date.fromisoformat(_until()); left = (end - dt.date.fromisoformat(_today(now))).days; asked = [r for r in store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(END_KEY)]
    key = END_KEY + ("|last" if left <= END_LAST_DAYS else "")
    if any(r.get("dedupe_key") == key or str(r.get("answer") or "").startswith("PUSH ") for r in asked): return None
    NT.close_key(END_KEY, "asked again in the last week")
    nx = end + dt.timedelta(days=1); after = f"{nx:%B}" if nx.day == 1 else f"the time after {_on_day(_until())}"; days = calendar.monthrange(nx.year, nx.month)[1]; few = S("SHORTS_PER_MONTH", int)
    most = max(few, math.ceil(week_rate(dt.datetime(nx.year, nx.month, nx.day, tzinfo=dt.timezone.utc)) * days / 7))
    last = dt.datetime.combine(nx, dt.time(0, 0), tzinfo=NT.IST)
    return NT.send("push_end", f"Tap No end date (recommended): {after} then makes as many Shorts as its money carries, {most} at most. Without it the faster pace ends on {_on_day(_until())} and {after} makes {few}. "
                   "Your money limits stay as they are, and Stop is there any day.", [("No end date", "PUSH NOEND"), (f"End it on {_on_day(_until())}", "PUSH END")], tier="now",
                   default=f"the faster pace ends on {_on_day(_until())}; then {few} Shorts a month", expires_h=max(1.0, (last - now).total_seconds() / 3600), dedupe_key=key)

def _on_day(u):
    try: d = dt.date.fromisoformat(u); return f"{d.day} {d:%b}"
    except ValueError: return ""

def _answer(row, choice):
    """His tap, answered in a plain sentence: WhatsApp and the dashboard show it after "Done: " (THIRD PR T14: never a bare True). A Start that did
    not start (start() refused it: the push is on already, or its last day passed) is said after "Not done: ", with why (notify.UNDONE; Duet's F7)."""
    from whatifs import notify as NT
    c = str(choice or "").strip().upper(); u = _until(); day = _on_day(u)
    if c == "PUSH START":
        if start(): return f"the push is on until {day}."
        if not u or _today() > u: return NT.UNDONE + "the push did not start - its last day" + (f", {day}," if day else "") + " has passed; the present plan stays."
        return NT.UNDONE + f"the push did not start - it is already on, until {day}."
    if c == "PUSH STOP": stop("his Stop"); return "the push is stopped; the month limits are back as they were."
    if c == "PUSH KEEP": log("push: he kept the present plan"); return "the present plan stays."
    if c == "PUSH END": return f"the faster pace ends on {day}."
    if c == "PUSH NOEND":
        if not on(): return NT.UNDONE + "the faster pace is not running any more; tell the desk that it should start again."
        set_setting("PUSH_UNTIL", NO_END); log("push: his tap gave it no end date"); panel(); return "the pace goes on with no end date, inside your month's money; Stop is on your panel any day."
    return False

def register():
    from whatifs import notify as NT
    NT.register("push", on_answer=_answer); NT.register("push_on", on_answer=_answer); NT.register("push_end", on_answer=_answer)
