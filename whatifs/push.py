"""The push to 31 Jan (ROLES B5, his item 639: "act more aggressively until jan end"): while he has tapped Start and until PUSH_UNTIL, the Shorts run at PUSH_SHORTS_PER_WEEK and the month's count follows; a Short that takes off gets one more Short a day on it for PUSH_WINNER_DAYS, paid ONLY from the winner's part of the push's money; the push's money is set through the per-month cap override (MONTH_CAP_OVERRIDES). Every gate and the money door are unchanged. After the date or his Stop, the cells go back as before by themselves. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, math, calendar, datetime as dt
from whatifs.core import S, log, store, iso, now_utc, parse_iso, set_setting

EP_PREFIX = "PSH"        # a winner's daily Short of the push: every cost of it is charged to the winner's part (governor.extras_allowed kind "push")

def _today(now=None):
    from whatifs.notify import IST
    return (now or now_utc()).astimezone(IST).date().isoformat()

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
    return {k: v for k, v in (m.items() if isinstance(m, dict) else []) if isinstance(v, dict) and len(str(k)) == 7}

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
    if not on(now): return 0.0
    try: return max(0.0, float((_entry(money(), _month(now)) or {}).get("winner") or 0))
    except (TypeError, ValueError): return 0.0

def winner_spend(now=None):
    """This month's Cost_Log rupees of the push's winner Shorts (episode ids starting PSH)."""
    mk = _month(now); tot = 0.0
    for r in store().rows("Cost_Log"):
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
    (that rate over the month's days, or his count in PUSH_MONTH_SHORTS); the gap 24 x floor(7 / the rate). Off: as given (old bytes)."""
    if not on(now): return per_w, per_m, None
    w = max(per_w, week_rate(now)); days = calendar.monthrange(now.year, now.month)[1]
    mk = now.strftime("%Y-%m"); fixed = month_shorts().get(mk)
    if fixed is None and mk == JAN and _desks_rate(): fixed = jan_count()      # JOB 53 item 2 (his item 873): January is 23, or 27 once December earned it - his own cells (a count, or a rate he typed) win over both
    return w, max(per_m, fixed if fixed is not None else math.ceil(w * days / 7)), 24.0 * max(1, 7 // max(1, w))

# ------------------------------------------------------------------ JOB 53 item 2: January's count, decided ONCE by the pipeline from December's own first tries
JAN, JAN_FROM = "2027-01", "2026-12"                                   # the month decided, and the month whose Shorts decide it
JAN_AT = dt.datetime(2026, 12, 31, 18, 30, tzinfo=dt.timezone.utc)      # 1 Jan 00:00 IST: the first tick on or after it decides (item 630: no Claude session waits for it)
JAN_LOW, JAN_HIGH, JAN_MIN_SHORTS = 23, 27, 4                           # his order (item 873): 23 at least; 27 only when earned, over at least 4 measured Shorts
JAN_LINE = (("stills", "pictures", 0.67), ("clips", "clips", 0.75))     # the desk's money plan (18 Dec): the good line of the first-try rate - pictures (shorts2 step 'stills'), clips (step 'clips': a look at each bought clip; the finished file's gate, step 'file', looks at no clip - until something writes 'clips' it is "too few measured" and January stays at JAN_LOW)
def jan_line():
    """JAN_LINE; while every Short is a story its first line alone: a story's look at its pictures AND clips is the one step 'stills' (storypics), nothing writes 'clips' (24 Dec 2026)."""
    from whatifs import storyshort as STY
    return JAN_LINE[:1] if STY.on() else JAN_LINE
JAN_MORE_CLIPS = 2                                                     # P1 (22 Dec): 27 also needs the opening's clips and at least two after them in every Short
_DECIDING = []                                                         # not empty while jan_decide prices January (jan_count then answers JAN_LOW)
JAN_STAGE, JAN_FEATURE, JAN_EP = "push", "jan_count", "PUSH-2027-01"    # its ONE row on Feature_Ledger, the evidence in it

def first_tries(month):
    """{step: (first tries, Shorts measured)} for the steps of JAN_LINE, over `month`'s Shorts - counted as the dashboard's pass line counts
    (dash._pass_line): each Short's own steps on Specials (column steps, shorts2.step: '1' first try, 'm' after a mend, 'h' held or lost)."""
    out = {k: [0, 0] for k, _n, _l in JAN_LINE}
    for r in store().rows("Specials"):
        if r.get("kind") != "short" or not str(r.get("ts") or "").startswith(month): continue
        try: st = json.loads(r.get("steps") or "{}")
        except ValueError: st = {}
        for k, c in (st.items() if isinstance(st, dict) else ()):
            if k in out and c in ("1", "m", "h"): out[k][0] += c == "1"; out[k][1] += 1
    return {k: tuple(v) for k, v in out.items()}

def jan_decision(feature=JAN_FEATURE):
    """The decision's row (the first one written), or None before it is made; P1 B: `feature` JAN_RAISE = the raise's row."""
    return next((r for r in store().rows("Feature_Ledger") if r.get("stage") == JAN_STAGE and r.get("feature") == feature), None)

JAN_RAISE, RAISE_BY, RAISE_CLIPS = "jan_raise", "2027-01-15", 9          # P1 B (P1_RULING 1.3): the raise's own row, the last day of the proof, and the clips a Short must have at 27
_RAISE_NO = {}                                                         # the last look that found too few clips: asked again on another day or after another Short

def jan_raise(now=None):
    """P1 B (P1_RULING 1.3 and 1.4): January 23 -> 27, ONCE, on a second row beside the decision's - when his Google credit is proven on Google's bill
    by RAISE_BY and the month's money, that credit in it, still gives each form-D Short RAISE_CLIPS moving clips at 27. Below that the money stays in the
    clips. His own cells win, as in jan_decide. Returns the new row; None when nothing is raised now."""
    now = now or now_utc(); proven = str(S("GOOGLE_CREDIT_PROVEN_AT") or "").strip()[:10]; day = now.strftime("%Y-%m-%d")
    if not proven.startswith(JAN) or proven > RAISE_BY or not day.startswith(JAN) or not on(now) or JAN in month_shorts() or not _desks_rate(): return None
    r = jan_decision()
    if not r or str(r.get("status")) != str(JAN_LOW) or jan_decision(JAN_RAISE): return None
    from whatifs import governor as G, shorts2 as SH
    from whatifs.org import finance as FIN
    if not G.motion_on() or FIN.google_credit_inr(now) <= 0: return None
    key = (day, proven, SH.made_this_month(now)); st = store()
    if _RAISE_NO.get("v") and _RAISE_NO["v"][0] is st and _RAISE_NO["v"][1] == key: return None
    _DECIDING.append(1)
    try: sh = G.motion_share(now, JAN_HIGH)
    finally: _DECIDING.clear()
    if sh["clips"] < RAISE_CLIPS: _RAISE_NO["v"] = (st, key); return None
    why = f"Google's bill shows your credit, and at {JAN_HIGH} each Short still gets {sh['clips']} moving clips"
    row = {"ts": iso(now), "episode_id": JAN_EP, "stage": JAN_STAGE, "feature": JAN_RAISE, "status": str(JAN_HIGH), "promise": "",
           "evidence": json.dumps({"count": JAN_HIGH, "was": JAN_LOW, "proven_at": proven, "clips_at_27": sh["clips"], "why": why}, sort_keys=True)}
    st.append("Feature_Ledger", [row]); log(f"push: January raised to {JAN_HIGH} - {why}")
    try:
        from whatifs import notify as NT
        NT.send("strategy", f"January: {JAN_HIGH} Shorts now, not {JAN_LOW}, because {why}.", tier="week", expires_h=NT.INFORM_KEEP_H, dedupe_key="push|jan_raise")
    except Exception as e: log(f"push: January's raise was made but not told ({type(e).__name__})", "WARN")
    return row

def jan_count():
    """January's Shorts while the push runs: the decision's count, JAN_LOW until it is made (never JAN_HIGH by default). Its first call at or after
    JAN_AT (the tick's own clock, never a planned month's date) makes the decision - a failure only leaves JAN_LOW and the next tick tries again."""
    if _DECIDING: return JAN_LOW                                         # P1: jan_decide prices the month (governor.motion_share), and a price asks the push's count
    try: r = jan_decision(JAN_RAISE) or jan_raise() or jan_decide() or jan_decision()      # P1 B: the raise, once made, is January's count
    except Exception as e: log(f"push: January's count could not be decided or read ({type(e).__name__}) - it counts {JAN_LOW}", "WARN"); return JAN_LOW
    try: return int(json.loads(r.get("evidence") or "{}").get("count")) if r else JAN_LOW
    except (TypeError, ValueError): return JAN_LOW

def jan_decide(now=None):
    """JOB 53 item 2: ONCE, at the first tick on or after JAN_AT while the push runs, his PUSH_MONTH_SHORTS holds no January entry and no rate he
    typed stands in PUSH_SHORTS_PER_WEEK (his cells decide January then, as before): JAN_HIGH when
    December's first-try rate is at or above the line for pictures AND clips over at least JAN_MIN_SHORTS measured Shorts each - and (P1, P1_RULING 1.2:
    27 is no gain when each moves less) the month's money, shared over JAN_HIGH, gives each form-D Short SHORT_OPEN_FLOOR + JAN_MORE_CLIPS clips or
    more (governor.motion_share; asked once January's own books are open) - else JAN_LOW. One row
    on Feature_Ledger (both rates and the count) and ONE plain line to him. Returns the new row; None when nothing was decided now."""
    now = now or now_utc()
    if now < JAN_AT or not on(now) or JAN in month_shorts() or not _desks_rate() or jan_decision(): return None
    ft = first_tries(JAN_FROM); ev = {"month": JAN_FROM, "min_shorts": JAN_MIN_SHORTS}
    for k, name, line in jan_line():
        a, n = ft[k]; ev[name] = {"step": k, "first": a, "measured": n, "rate": round(a / n, 4) if n else None, "line": line}
    few = [name for k, name, _l in jan_line() if ev[name]["measured"] < JAN_MIN_SHORTS]
    under = [name for k, name, line in jan_line() if not few and ev[name]["rate"] < line]
    ev["count"] = JAN_HIGH if not few and not under else JAN_LOW; poor = ""
    if ev["count"] == JAN_HIGH:
        from whatifs import governor as G
        if G.motion_on():
            if _month(now) != JAN: return None                          # P1: 1 Jan in India is still 31 Dec in the books (UTC) - December's last rupees never decide January
            _DECIDING.append(1)
            try: sh = G.motion_share(now, JAN_HIGH)
            finally: _DECIDING.clear()
            need = max(1, S("SHORT_OPEN_FLOOR", int)) + JAN_MORE_CLIPS; ev["clips_at_27"] = sh["clips"]
            if sh["clips"] < need: ev["count"] = JAN_LOW; poor = f"at {JAN_HIGH} the month's money gives each Short {sh['clips']} moving clips, and {need} are wanted"
    pct = lambda name: f"{name} {ev[name]['rate'] * 100:.0f}%"
    if few: why = "too few of December's Shorts were measured to judge (" + ", ".join(f"{name} {ev[name]['measured']}" for name in few) + f"; {JAN_MIN_SHORTS} are needed)"
    elif under: why = "December's first-try rate stayed under the plan's line (" + ", ".join(f"{pct(name)} of {line * 100:.0f}%" for k, name, line in jan_line() if name in under) + ")"
    elif poor: why = poor
    else: why = "December's Shorts passed at the first try often enough (" + " and ".join(pct(name) for k, name, _l in jan_line()) + f", over at least {JAN_MIN_SHORTS} Shorts)"
    ev["why"] = why
    row = {"ts": iso(now), "episode_id": JAN_EP, "stage": JAN_STAGE, "feature": JAN_FEATURE, "status": str(ev["count"]), "evidence": json.dumps(ev, sort_keys=True), "promise": ""}
    store().append("Feature_Ledger", [row])
    text = f"January: {ev['count']} Shorts, not {JAN_HIGH if ev['count'] == JAN_LOW else JAN_LOW}, because {why}."
    log(f"push: January's count decided - {text}")
    try:
        from whatifs import notify as NT
        NT.send("strategy", text, tier="week", expires_h=NT.INFORM_KEEP_H, dedupe_key="push|jan_count")      # one plain line, as the other one-line notices go (dashboard and WhatsApp)
    except Exception as e: log(f"push: January's count was decided but not told ({type(e).__name__})", "WARN")
    return row

def _desks_rate():
    """True while PUSH_SHORTS_PER_WEEK holds its default: the month's rate is the desk's (PUSH_WEEK_SHORTS), not one he typed."""
    from whatifs.core import DEFAULTS
    return str(S("PUSH_SHORTS_PER_WEEK") or "").strip() == DEFAULTS["PUSH_SHORTS_PER_WEEK"][0]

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

def _by_month(key):
    """{YYYY-MM: a whole number above 0} from a JSON cell; a bad cell or entry counts as none."""
    try: m = json.loads(S(key) or "{}")
    except Exception: m = {}
    out = {}
    for k, v in (m.items() if isinstance(m, dict) else []):
        try:
            if len(str(k)) == 7 and int(v) > 0: out[str(k)] = int(v)
        except (TypeError, ValueError): pass
    return out

def order_due(now=None):
    """The push's daily Short on a winner, or None: a Short the fast clock found a winner (ladder's follow-up order) in the last PUSH_WINNER_DAYS
    days, no follow-up Short of any winner tried in the last 24 hours (a planned Short that told one counts), fewer than PUSH_WINNER_DAYS follow-ups of
    that hit since its order (shorts2.hit_made: seven in all, planned Shorts counted), the month's count of push Shorts not reached (PUSH_WINNER_SHORTS_MONTH, never
    under one winner's PUSH_WINNER_DAYS: item 640, seven daily Shorts), and its topic not given up (held twice). An order dict like ladder's, with
    push=True and the winner's format. The money (kind 'push') is asked HERE as well as in the run: an order it refuses is told once and is not due,
    so it never stands before the planned Shorts. Asked by shorts2.extra_due, on a day with no planned Short due only."""
    now = now or now_utc()
    if not on(now): return None
    from whatifs import shorts2 as SH, ladder as LAD
    rows = SH._rows(); mk = _month(now)
    def t(r): return parse_iso(r.get("ts"))
    most = max(S("PUSH_WINNER_SHORTS_MONTH", int), S("PUSH_WINNER_DAYS", int))
    if sum(1 for r in rows if str(r.get("id") or "").startswith(EP_PREFIX) and str(r.get("ts") or "").startswith(mk)) >= most: return None
    if any((SH._followup(r) or str(r.get("follow_of") or "")) and t(r) and 0 <= (now - t(r)).total_seconds() < 86400 for r in rows): return None
    shorts = {str(r.get("id")): r for r in rows}; _made, dropped = SH._spent_premises(); days = S("PUSH_WINNER_DAYS", float)
    off = {x.get("video_key") for x in store().rows(LAD.QUEUE) if x.get("status") == "DECLINED"}      # his "Stop it" holds for the whole hit: after the first follow-up it is a row of its own
    for q in reversed(store().rows(LAD.QUEUE)):
        w = shorts.get(str(q.get("video_key") or "")); tq = parse_iso(q.get("ts"))
        if q.get("video_key") in off: continue
        if not str(q.get("plan") or "1 ").startswith("1 "): continue          # one owner of a hit: an order of more than one Short is the ladder's alone
        if not w or not tq or not 0 <= (now - tq).total_seconds() < days * 86400: continue
        prem = str(SH._order_premise(q)).strip().lower()
        if SH.given_up(q) or prem in dropped or SH.hit_made(q, rows) >= days: continue      # the hit join: seven in all for ONE hit, planned Shorts counted, also when the month turns
        from whatifs import formats as FMT, governor as G
        fmt = str(w.get("format") or ""); ok, why = G.extras_allowed(SH.est_inr(fmt) if fmt in FMT.SHORTS else G.short_inr(), kind="push")
        if ok: return dict(q, push=True, format=fmt)
        _tell_fit(w, SH.hit_made(q, rows), why); return None
    return None

def _tell_fit(w, made, why):
    """The month's money pays no further follow-up of this winner: he is told once, in one plain line, how many of its daily Shorts fitted."""
    try:
        from whatifs import notify as NT
        key = f"push|winner_fit|{w.get('id')}"
        if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return
        log(f"push: the winner {w.get('id')} gets {made} follow-up Short(s) - {why}")
        NT.send("strategy", f"'{w.get('title') or w.get('premise')}' took off: {made} of its {S('PUSH_WINNER_DAYS', int)} daily follow-up Shorts are made. The month's money pays its planned "
                "Shorts and long videos first and does not reach an extra one today; the planned Shorts due in its days go on with its follow-ups. Nothing to do.", tier="week", expires_h=NT.INFORM_KEEP_H, dedupe_key=key)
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
    return min(S("BUDGET_CEILING_INR", float), max(S("BUDGET_FLOOR_INR", float), G.last_month_revenue() * S("REVENUE_SHARE", float)))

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
    text = (f"Push to {end.day} {end:%b}: {S('PUSH_SHORTS_PER_WEEK', int)} Shorts a week, limit " + " / ".join(f"Rs {v:,.0f} {_names(k)}" for k, v in lim.items())
            + f". While a Short takes off, one more a day on it for {S('PUSH_WINNER_DAYS', int)} days (at most {S('PUSH_WINNER_SHORTS_MONTH', int)} a month), paid only from "
            + " / ".join(f"Rs {float((money().get(k) or {}).get('winner') or 0):,.0f}" for k in lim) + " of those limits. It ends by itself after "
            + f"{end.day} {end:%b}; Stop any day.")
    aid = NT.send("push", text, [("Start", "PUSH START"), ("Keep present plan", "PUSH KEEP")], tier="now", default="the present plan stays", expires_h=72, dedupe_key="push|offer")
    set_setting("PUSH_OFFERED", f"{iso(now)} {aid}"); return aid

def _parse(s):
    out = {}
    for part in str(s or "").split(","):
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
