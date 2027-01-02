"""The money governor: hard monthly cap with a pre-flight gate, per-episode estimates, the extras guard and the breakout fund. See docs/CURRENT/SYSTEM.md."""
import contextlib, datetime as dt, json, re, threading
from whatifs.core import cost_rows, DEFAULTS, S, store, month_spend, unread_costs, lifetime_spend_usd, now_utc, set_setting, log, month_key, parse_iso, row_usd, scrub


def money_num(s):
    """'1,234.50', '₹ 1,234', 'INR 900' -> float. Unknown -> 0."""
    t = re.sub(r"[^\d.\-]", "", str(s or ""))
    try: return float(t) if t not in ("", ".", "-") else 0.0
    except Exception: return 0.0

def _estimate_row(r):
    """Is this Revenue_Log row one of ours, marked as an estimate by YouTube (its source or note says so)?"""
    return "estimat" in f"{r.get('source') or ''} {r.get('note') or ''}".lower()

def _last_month_key(now=None):
    return ((now or now_utc()).replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")

def _revenue_parts(mk):
    """(typed, estimated, has_typed) rupees of one month (YYYY-MM) on Revenue_Log: money he typed himself, and the estimate rows
    fetch_youtube_revenue writes. A typed ROW is what counts (has_typed), never a typed sum: the estimate of a month he typed counts nothing."""
    typed = est = 0.0; has_typed = False
    for r in store().rows("Revenue_Log"):
        if month_key(r.get("month", "")) == mk:
            if _estimate_row(r): est += money_num(r.get("inr_received"))
            else: has_typed = True; typed += money_num(r.get("inr_received"))
    return typed, est, has_typed

def month_revenue(mk=None, now=None):
    """One month's revenue as every reader shows or plans with it: the typed sum when he typed a row for the month, else the estimate.
    Never both summed. mk defaults to last month (of now, else of the real clock)."""
    mk = mk or _last_month_key(now)
    typed, est, has_typed = _revenue_parts(mk)
    return typed if has_typed else est

def has_typed_revenue(mk):
    """Did he type a revenue row for this month (YYYY-MM)? Then that month's estimate counts nothing anywhere."""
    return _revenue_parts(mk)[2]

def typed_last_month_revenue():
    """Last month's TYPED revenue alone: the only revenue a cap is ever counted from (an estimate never raises a cap)."""
    return _revenue_parts(_last_month_key())[0]

def last_month_revenue():
    return month_revenue()

def _yt_asked_state(target):
    """REVENUE_YT_ASKED read back: (done, failed_tries, last_failed_day) for target. The cell holds '<month>',
    '<month>|<tries>|<day>' while asks keep failing, or '<month>|done' once the row stands or YouTube answered
    a readable zero. A plain month from before this rule is done, as it was written then."""
    parts = str(S("REVENUE_YT_ASKED") or "").strip().split("|")
    if not parts or parts[0] != target: return False, 0, ""
    if len(parts) == 1 or parts[1] == "done": return True, 10, ""
    try: tries = int(parts[1])
    except ValueError: tries = 0
    return False, tries, parts[2] if len(parts) > 2 else ""

def _yt_mark(target, value):
    """Write REVENUE_YT_ASKED; a failed write is logged, never raised (Revenue_Log itself is read before any write)."""
    try: set_setting("REVENUE_YT_ASKED", value)
    except Exception as e: log(f"the month {target} could not be marked ({scrub(e)[:100]}): Revenue_Log is still read before any write", "WARN")

def fetch_youtube_revenue(now=None):
    """Once a month, from the 3rd on, for the month before: YouTube Analytics' estimatedRevenue for that month,
    in rupees at USD_INR (whatifs/dollar.py keeps that cell), as ONE Revenue_Log row marked as an estimate by
    YouTube. The mark REVENUE_YT_ASKED is written only AFTER the row stands, or after YouTube answered a readable
    zero - never before the question. A call that failed is asked again the next day, at most ten days in a month.
    Revenue_Log itself is read right before anything is written, so nothing is doubled even when a job dies between
    the row and the mark. Never over a row the owner typed for that month. Returns the rupees written, else None."""
    now = now or now_utc()
    if now.day < 3: return None
    prev = now.replace(day=1) - dt.timedelta(days=1); target = prev.strftime("%Y-%m"); today = now.strftime("%Y-%m-%d")
    st = store()
    if any(month_key(r.get("month", "")) == target for r in st.rows("Revenue_Log")):
        return None
    done, tries, last_day = _yt_asked_state(target)
    if done:
        log(f"last month's YouTube income estimate ({target}) was already asked for: nothing is asked or written twice"); return None
    if tries >= 10:
        log(f"last month's YouTube income estimate ({target}) was asked on ten days and never read: it is not asked again this month"); return None
    if last_day == today:
        log(f"last month's YouTube income estimate ({target}) was asked today and could not be read: it is asked again tomorrow"); return None

    def failed(how):
        _yt_mark(target, f"{target}|{tries + 1}|{today}")
        log(f"last month's YouTube income estimate ({target}) {how}: nothing is written and it is asked again tomorrow ({tries + 1} of at most 10 days)", "WARN")
        return None

    from whatifs import ypp as YPP
    try: q = YPP._query(f"{target}-01", prev.strftime("%Y-%m-%d"), "estimatedRevenue", dims="creatorContentType")
    except Exception as e: return failed(f"was not read ({scrub(e)[:100]})")
    if q is None: return failed("was not read: YouTube refused the request")
    rows = q.get("rows") or []
    if not rows: return failed("gave no figure")
    total = 0.0
    for row in rows:
        if not row: return failed("could not be read whole")
        try: total += float(row[-1])
        except (TypeError, ValueError, IndexError): return failed("could not be read whole")
    if total <= 0:
        _yt_mark(target, f"{target}|done")
        log(f"last month's YouTube income estimate ({target}) is $0: the channel earned nothing, so no row is written"); return None
    fx = S("USD_INR", float)
    if not fx or fx <= 0: return failed("cannot be turned into rupees: no dollar rate stands in USD_INR")
    inr = round(total * fx, 2)
    if any(month_key(r.get("month", "")) == target for r in st.rows("Revenue_Log")): return None
    row = {"month": target, "source": "YouTube Analytics (estimate)", "inr_received": f"{inr:.2f}",
           "note": f"estimatedRevenue for {target} from YouTube Analytics, converted at Rs {fx:g} per dollar; an estimate by YouTube, not money received"}
    try: st.append("Revenue_Log", [row])
    except Exception as e: return failed(f"could not be written ({scrub(e)[:100]})")
    _yt_mark(target, f"{target}|done")
    log(f"last month's YouTube income estimate ({target}) written to Revenue_Log: Rs {inr:,.2f}", public=f"last month's YouTube income estimate written: Rs {inr:,.0f}")
    return inr

def budget_mode():
    """v9.4a (K124): 'runway' only when the owner chose it (one tap); 'growth' by itself when last month had revenue (GROWTH_AUTO_ON); else 'standard'.
    REST W2 (the desk's ruling, 13 Dec 2026): a mode he tapped (BUDGET_MODE_TAPPED) is kept until he taps another - growth never moves it by itself."""
    m = str(S("BUDGET_MODE") or "standard").strip().lower()
    if m == "runway": return "runway"
    if m == "growth" or (S("GROWTH_AUTO_ON", bool) and not S("BUDGET_MODE_TAPPED", bool) and last_month_revenue() > 0): return "growth"
    return "standard"

def month_override_inr(mk=None):
    """v11 (owner 2026-11-09): a one-month cap set by the owner, e.g. MONTH_CAP_OVERRIDES = '2026-11=5226' (Rs 1,226 spent + Rs 4,000 approved for the
    rest of November). None when this month has no override."""
    mk = mk or now_utc().strftime("%Y-%m")
    from whatifs.core import month_entries
    for part in month_entries(S("MONTH_CAP_OVERRIDES")):
        k, _, v = part.partition("=")
        if k.strip() == mk: return float(v) if re.fullmatch(r"-?\d+(\.\d+)?", v.strip()) else None      # no sum: no limit of its own, as its card says (tell_unreadable); the month's ordinary limit holds
    return None

def unreadable_money():
    """[(cell, what stands in it)] of the money cells whose text is no sum: the pipeline would go on with the shipped figure, or without that month's cap, and nobody would know. Empty = the shipped figure, by design."""
    from whatifs.core import DEFAULTS, MONTH_CELLS, plain_money, settings
    num = r"-?\d+(\.\d+)?"; ok = lambda k, v: all(re.fullmatch(rf"\d{{4}}-\d{{2}}\s*=\s*{num}", p.strip()) for p in v.split(",") if p.strip()) if k in MONTH_CELLS else re.fullmatch(num, v)
    return [(k, str(v).strip()) for k, v in settings().items() if k in DEFAULTS and (k in MONTH_CELLS or k.endswith("_INR") and re.fullmatch(num, str(DEFAULTS[k][0]).strip())) and str(v).strip() and not ok(k, plain_money(v).strip())]

def tell_unreadable():
    """Every tick, in a pause too: one card a money cell that cannot be read, once for each thing typed; it leaves by itself when the cell can be read. Returns how many were sent."""
    from whatifs import notify as NT
    from whatifs.core import DEFAULTS, MONTH_CELLS
    bad = unreadable_money(); n = 0
    for r in NT.open_rows():
        k = str(r.get("dedupe_key") or "")
        if k.startswith("money_cell|") and k not in {f"money_cell|{c}|{v}"[:200] for c, v in bad}: NT.close_key(k, "the cell can be read again")
        if k.startswith("paused_bad|") and str(S(k.split("|")[1]) or "").strip()[:40] != k.split("|", 2)[2]: NT.close_key(k, "the cell was typed again")
    for c, v in bad:
        key = f"money_cell|{c}|{v}"[:200]
        if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): continue
        left = "Until then that month has no limit of its own." if c == "MONTH_CAP_OVERRIDES" else "Until then it counts as not typed." if c in MONTH_CELLS else f"Until then Rs {float(DEFAULTS[c][0]):,.0f} counts, the figure it came with."
        NT.send("money_cell", f"I cannot read a sum of money in your Sheet: tab Settings, cell {c}, says '{v[:60]}'. Please type it as digits, for example {'2027-01=10000' if c in MONTH_CELLS else '10000'}. {left}", tier="now", default="the figure named here counts", dedupe_key=key); n += 1
    return n

def breakout_fund_inr():
    """v11: last month's unspent money carried in as a BREAKOUT FUND (capped at BREAKOUT_FUND_CAP_INR), usable only by breakout follow-ups and extra long
    episodes on proven topics (kind 'breakout'); 0 when off or not set for this month (set once at the month's first tick by rollover_month())."""
    if not S("BREAKOUT_FUND_ON", bool) or str(S("BREAKOUT_FUND_MONTH") or "") != now_utc().strftime("%Y-%m"): return 0.0
    return max(0.0, S("BREAKOUT_FUND_INR", float))

BREAKOUT_EP_PREFIX = "BRK"      # follow-ups produced for a breakout use episode ids starting with this, so every one of their costs is counted here

def breakout_spend_inr():
    mk = now_utc().strftime("%Y-%m"); tot = 0.0; pre = _prefixes("BREAKOUT_ITEMS")
    for r in cost_rows(store().rows("Cost_Log")):
        if r.get("basis") == "summary" or not str(r.get("ts", "")).startswith(mk): continue
        key = f"{r.get('role') or ''} {r.get('item') or ''}".lower()
        if str(r.get("episode_id") or "").startswith(BREAKOUT_EP_PREFIX) or any(key.startswith(x) or f" {x}" in key for x in pre):
            try: tot += float(r.get("inr") or 0)
            except Exception: pass
    return tot

def breakout_fund_left_inr():
    return max(0.0, breakout_fund_inr() - breakout_spend_inr())

def quality_fund_inr():
    """v12 V4c step 14: the QUALITY pocket of the reserve (set once a month by rollover_month); 0 when TREASURY_ON is off or it is not this month's."""
    if not S("TREASURY_ON", bool) or str(S("QUALITY_FUND_MONTH") or "") != now_utc().strftime("%Y-%m"): return 0.0
    return max(0.0, S("QUALITY_FUND_INR", float))

def quality_spend_inr():
    mk = now_utc().strftime("%Y-%m"); tot = 0.0; pre = _prefixes("QUALITY_ITEMS")
    for r in cost_rows(store().rows("Cost_Log")):
        if r.get("basis") == "summary" or not str(r.get("ts", "")).startswith(mk): continue
        key = f"{r.get('role') or ''} {r.get('item') or ''}".lower()
        if any(key.startswith(x) or f" {x}" in key for x in pre):
            try: tot += float(r.get("inr") or 0)
            except Exception: pass
    return tot

def quality_fund_left_inr():
    return max(0.0, quality_fund_inr() - quality_spend_inr())

def _floor_first(carry):
    """Help desk 3 ruling 6.2 (19 Dec 2026): after his one tap (allin.done) the month's cap is all-in, so the carry's pockets sit inside this
    month's own money - they take only what the month's own plan (its Shorts, its long videos and the reserve, nothing yielding, every second at
    the hero's price) leaves free; an unread plan leaves no carry (the planned Shorts come first; long films first: they do). Before the tap: the carry as it was."""
    from whatifs import allin as AI
    if not AI.done(): return carry
    try:
        from whatifs import clips as CL
        with assume((), None): p = plan_parts()
        return min(carry, max(0.0, p["left"] - CL.hero_usd_s() * p["secs"] * p["u"]))
    except Exception as e:
        log(f"the carry: the month's plan could not be read ({str(e)[:100]}) - no carry, {'the long films come first' if long_first() else 'the planned Shorts come first'}", "WARN"); return 0.0

def rollover_month(now=None):
    """Once per month: record last month's cap/spend and set this month's breakout fund = min(cap, unspent). Idempotent. v12 V4c step 14 (TREASURY_ON): the carry
    (unspent, at most RESERVE_CAP_INR, empty = one month's cap) is two pockets - the quality pocket first, up to the month's own-money savings, the rest breakout."""
    now = now or now_utc(); mk = now.strftime("%Y-%m")
    if str(S("BREAKOUT_FUND_MONTH") or "") == mk: return None
    prev_cap, prev_spend = S("LAST_MONTH_CAP_INR", float), S("LAST_MONTH_SPEND_INR", float)
    if S("TREASURY_ON", bool):
        from whatifs.org import finance as FIN
        raw = str(S("RESERVE_CAP_INR") or "").strip()
        try: cap = float(raw) if raw else cap_inr()
        except ValueError: cap = cap_inr()
        cap = min(cap, S("BREAKOUT_FUND_CAP_INR", float))      # CR-2C F1: the pockets sit INSIDE this month's cap (production_room_inr), so the reserve never takes more of it than v11's fund did
        carry = min(cap, max(0.0, prev_cap - prev_spend)) if (S("BREAKOUT_FUND_ON", bool) and prev_cap > 0) else 0.0
        carry = _floor_first(carry)                                   # ruling 6.2: the month's own plan first
        try: sv = FIN.savings(now.replace(day=1) - dt.timedelta(days=1))
        except Exception as e: sv = {}; log(f"month {mk}: the savings were not read ({str(e)[:100]}); the whole carry is the breakout pocket", "WARN")      # CR-2C F2
        own_saved = sv.get("batch", 0.0) + sv.get("under_estimate", 0.0) + sv.get("cheaper_model", 0.0)      # the savings are INSIDE the carry, never added again
        quality = min(carry, own_saved); breakout = carry - quality
        set_setting("QUALITY_FUND_INR", f"{quality:.2f}"); set_setting("QUALITY_FUND_MONTH", mk)
        set_setting("BREAKOUT_FUND_INR", f"{breakout:.2f}"); set_setting("BREAKOUT_FUND_MONTH", mk)
        log(f"month {mk}: reserve Rs {carry:.0f} = quality Rs {quality:.0f} + breakout Rs {breakout:.0f} (last month cap Rs {prev_cap:.0f}, spent Rs {prev_spend:.0f})", public=f"month {mk}: reserve set (quality and breakout pockets)")
        return breakout
    fund = min(S("BREAKOUT_FUND_CAP_INR", float), max(0.0, prev_cap - prev_spend)) if (S("BREAKOUT_FUND_ON", bool) and prev_cap > 0) else 0.0
    fund = _floor_first(fund)                                         # ruling 6.2: the month's own plan first
    set_setting("BREAKOUT_FUND_INR", f"{fund:.0f}"); set_setting("BREAKOUT_FUND_MONTH", mk)
    log(f"month {mk}: breakout fund Rs {fund:.0f} (last month cap Rs {prev_cap:.0f}, spent Rs {prev_spend:.0f})", public=f"month {mk}: breakout fund set")
    return fund

def record_month_close():
    """Keeps LAST_MONTH_* current every tick (the values at month end are what rollover uses)."""
    for k, v in (("LAST_MONTH_CAP_INR", f"{cap_inr():.0f}"), ("LAST_MONTH_SPEND_INR", f"{own_spend_inr():.0f}")):      # v12 V4: his own money (the credit's cover is his unspent money)
        if str(S(k) or "") != v: set_setting(k, v)                     # THIRD PR T13: written only when it changed (unchanged, an idle tick spent 4 Sheet requests on it)

def cap_inr():
    typed, _est, _has = _revenue_parts(_last_month_key())
    base = min(S("BUDGET_CEILING_INR", float), max(S("BUDGET_FLOOR_INR", float), typed * S("REVENUE_SHARE", float)))      # AN ESTIMATE NEVER RAISES A CAP, not even inside the floor-ceiling clamp: the base is counted from what he typed as received (typed) alone
    ov = month_override_inr()
    if ov is not None: base = ov                                                              # v11: the owner's one-month cap
    mode = budget_mode()
    if mode == "runway": return _allin_clamp(min(base, S("RUNWAY_CAP_INR", float)), ov)
    if mode == "growth": return _allin_clamp(_push_clamp(base + max(0.0, typed) * S("GROWTH_REVENUE_SHARE", float) + breakout_fund_inr()), ov)   # typed revenue only, added before the all-in limits (they cap it); an estimate never funds
    return _allin_clamp(_push_clamp(base + breakout_fund_inr()), ov)                                     # v11: the carried-in breakout fund (breakout use only)

def _allin_clamp(c, ov):
    """T27 of job 26 (his Rs 20,000 tap; the desk's rulings DI and D-PRE of 18 Dec): his own month override is all-in (the fund and any revenue
    share inside it), and after his tap no month is above allin.limit. Never raises: an unread limit leaves the cap at the last limit read this month (Job 125 (2): _kept_limit)."""
    try:
        from whatifs import allin as AI
        lim = _kept_limit("allin", AI.limit(now_utc().strftime("%Y-%m"), ov))
    except Exception as e:
        lim = _kept_limit("allin"); log(f"the all-in limit could not be read ({str(e)[:100]}) - the cap stays at most Rs {lim:,.0f}", "WARN")
        return min(c, lim)
    return c if lim is None else min(c, lim)

def _push_clamp(c):
    """ROLES B5 (item 639): a month the push gives an all-in limit (PUSH_MONEY 'limit') never has a cap above it - the breakout fund and the revenue
    share inside it. Push off, or a month without a limit: as before. The tools join part B (h8): the limit is ALL-IN, GitHub's machines included, so
    the cap cells hold it less GITHUB_MONTH_MOST_INR (January's Rs 9,000 = Rs 8,875 for AI and services + at most Rs 125 for GitHub)."""
    try:
        from whatifs import push as PU
        lim = _kept_limit("push", PU.limit_all_in())
    except Exception as e:
        kept = _kept_limit("push", unread=True)
        if kept is None:
            most = _kept_limit("push"); log(f"push: its limit could not be read ({str(e)[:100]}) and none was read this month - the cap stays at most Rs {most:,.0f}", "WARN"); return min(c, most)
        log(f"push: its limit could not be read ({str(e)[:100]}) - the last one read this month stands", "WARN"); lim = kept
    return c if lim is None else min(c, lim - max(0.0, S("GITHUB_MONTH_MOST_INR", float)))

_NOT_READ = object()
def _kept_limit(name, lim=_NOT_READ, unread=False):
    """Job 125 (2): a month's limit as read (lim: its figure, None = no limit) is kept for the month - in memory and in the one state cell (core.money_seen).
    Unread (lim not given): the last figure read this month, in the clamp's own terms; none read this month = the lower of BUDGET_CEILING_INR and the cap
    cells' most (cells_most_inr), never a figure above the cap as computed. unread=True: the last figure read, or None when there is none."""
    from whatifs.core import money_seen, money_seen_keep
    mk = now_utc().strftime("%Y-%m")
    if lim is not _NOT_READ:
        try:
            if lim is not None:
                seen = money_seen(); got = seen["limits"].setdefault(mk, {}); x = round(float(lim), 2)
                if got.get(name) != x: got[name] = x; money_seen_keep()
        except Exception as e: log(f"the month's {name} limit was read but not kept ({str(e)[:100]})", "WARN")
        return lim
    try: kept = money_seen()["limits"].get(mk, {}).get(name)
    except Exception: kept = None
    if unread: return None if kept is None else float(kept)
    if kept is not None: return float(kept)
    try: return min(S("BUDGET_CEILING_INR", float), float(cells_most_inr()))
    except Exception: return S("BUDGET_CEILING_INR", float)

def _push_winner_left():
    """ROLES B5: the push's winner part not yet spent this month - never production money; 0 when the push is off or on a failed read."""
    try:
        from whatifs import push as PU
        return PU.winner_left()
    except Exception as e: log(f"push: its winner part could not be read ({str(e)[:100]})", "WARN"); return 0.0

def plan_free_inr():
    """Ruling 7.3: the month's free room after the floor's plan - what the month's own plan (its Shorts, its long videos and the reserve, nothing
    yielding, every second at the hero's price) leaves of the month's room (ruling 6.2's figure); an unread plan leaves none."""
    try:
        from whatifs import clips as CL
        with assume((), None): p = plan_parts()
        return max(0.0, p["left"] - CL.hero_usd_s() * p["secs"] * p["u"])
    except Exception as e:
        log(f"the month's free room was not read ({str(e)[:100]}) - none counted", "WARN"); return 0.0

def _push_past_part():
    """Ruling 7.3: (rupees the push's winner Shorts spent past their own part this month, the free room after the plan)."""
    try:
        from whatifs import push as PU
        over = max(0.0, PU.winner_spend() - PU.winner_part())
    except Exception as e: log(f"push: its winner spend could not be read ({str(e)[:100]})", "WARN"); return 0.0, 0.0
    return over, (plan_free_inr() if over > 0 or PU.winner_part() > 0 else 0.0)

def push_pocket_used_inr():
    """Ruling 7.3: what the push's winner Shorts drew from the breakout pocket this month (their spend past their part and past the free room)."""
    over, free = _push_past_part()
    return max(0.0, over - free)

def _push_more_inr():
    """Ruling 7.3: what a push Short may still draw past the winner part - the free room after the plan, then the breakout pocket, less what the
    push's Shorts already drew past their part."""
    over, free = _push_past_part()
    return max(0.0, free - over) + max(0.0, breakout_fund_left_inr() - max(0.0, over - free))

def month_spend_of(prefixes, mk=None):
    """v9.4a: this month's spend (mk: another month's) on Cost_Log rows whose role or item starts with one of the prefixes (earmarked lines, growth extras)."""
    mk = mk or now_utc().strftime("%Y-%m"); tot = 0.0
    for r in cost_rows(store().rows("Cost_Log")):
        if r.get("basis") == "summary" or not str(r.get("ts", "")).startswith(mk): continue
        key = f"{r.get('role') or ''} {r.get('item') or ''}".lower()
        if any(key.startswith(p) or f" {p}" in key for p in prefixes):
            try: tot += float(r.get("inr") or 0)
            except Exception: pass
    return tot

def _prefixes(key): return [x.strip().lower() for x in str(S(key) or "").split(",") if x.strip()]

# NO MONEY LIES ASLEEP: long films first, a pocket holds what it really used in the last month, never above its cell; what bought nothing is the films'
def _pocket(cell_inr, used_last):
    """What a pocket of `cell_inr` rupees holds this month; used_last() = what was really paid out of it last month."""
    cell_inr = max(0.0, cell_inr)
    return min(cell_inr, max(0.0, used_last())) if cell_inr and long_first() else cell_inr

MAINT_FLOOR_INR = 100.0      # what the overhead roles could spend before K51 (the whole cell): the pocket never falls below it, or they are refused and the pipeline stands still

def maint_inr():
    """The maintenance part: its users are the month's builds and the overhead roles with no cap of their own (costguard.UNCAPPED). Never under MAINT_FLOOR_INR (or its cell, where that is lower)."""
    def used():
        from whatifs import costguard as CG
        mk = _last_month_key(); return sum(float(r.get("inr") or 0) for r in cost_rows(store().rows("Cost_Log")) if r.get("basis") != "summary" and str(r.get("ts", "")).startswith(mk)
                                           and (str(r.get("item") or "") == BUILD_ITEM or str(r.get("role") or "") in CG.UNCAPPED))
    cell = max(0.0, S("BUDGET_MAINT_RESERVE_INR", float)); return max(min(cell, MAINT_FLOOR_INR), _pocket(cell, used))

def earmark_inr():
    used = month_spend_of(_prefixes("BUDGET_EARMARK_ITEMS"), _last_month_key()) if long_first() else 0.0
    return S("BUDGET_EARMARK_INR", float) - (max(0.0, S("BUDGET_EARMARK_INR", float) - used) if long_first() else 0.0)      # only ever subtracted: 0 means nothing kept back

def specials_inr():
    def used():
        mk = _last_month_key(); return sum(float(r.get("inr") or 0) for r in cost_rows(store().rows("Cost_Log")) if r.get("basis") != "summary" and str(r.get("ts", "")).startswith(mk)
                                           and (str(r.get("episode_id") or "").startswith("SP") or str(r.get("role") or "") == "special"))
    return _pocket(S("SPECIALS_EARMARK_INR", float), used)

def org_held(caps):
    """{department: what its thinking cap holds this month} of the wired departments `caps`."""
    from whatifs.org import registry as REG
    before = now_utc().replace(day=1) - dt.timedelta(days=1)
    return {d: _pocket(c, lambda d=d: REG.spent(d, now=before)) for d, c in caps.items()}

def pilot_held_inr():
    """The floor's pilot (it judges the older long videos alone): long films first, what a pilot really cost last month, else nothing."""
    from whatifs.org import floor as FLR
    left = FLR.pilot_left_inr()
    def used():
        p = json.loads(S("VIEW_FLOOR_PILOT") or "{}"); return float(p.get("inr") or 0) if str(p.get("month") or "") == _last_month_key() else 0.0
    try: return min(left, _pocket(left, used))
    except (ValueError, TypeError, AttributeError): return 0.0 if long_first() else left

def earmark_left_inr():
    """v9.4a: the owner's earmarked money (faces + dashboard) not yet spent this month; production can never use it (Standard and Growth)."""
    if budget_mode() == "runway": return 0.0
    return max(0.0, earmark_inr() - month_spend_of(_prefixes("BUDGET_EARMARK_ITEMS")))

def specials_left_inr():
    """v10 (K134): the owner's +₹300 for the twice-monthly special reels, kept out of production (0 in Runway or when specials are off)."""
    if budget_mode() == "runway" or not S("SPECIALS_ON", bool): return 0.0
    from whatifs.specials import spent_this_month
    return max(0.0, specials_inr() - spent_this_month())

def long_first():
    """THE LONG FILMS COME FIRST (25 Dec 2026): the story road makes long films by itself (STORY_ON and COMIC_ON): the month's money and count are theirs first, the Shorts take what is left."""
    from whatifs import storyshort as STY
    return STY.on() and S("COMIC_ON", bool)

def shorts_plan(now=None):
    """The count of Shorts the month plans: SHORTS_PER_MONTH; while the story road runs: SHORTS_BESIDE_LONG at most, less where the month's entry in PUSH_MONTH_SHORTS says less while the push runs.
    It holds with COMIC_ON FALSE too: that cell switches only the long films' money, price and count."""
    from whatifs import storyshort as STY
    if not STY.on(): return max(0, S("SHORTS_PER_MONTH", int))
    from whatifs import push as PU
    most = max(0, S("SHORTS_BESIDE_LONG", int)); most = _mix("MIX_SHORT", most) if long_first() else most; said = PU.month_shorts().get((now or now_utc()).strftime("%Y-%m")) if PU.on(now) else None      # ruling 7 (26 Dec): an entry counts only while the push runs
    return most if said is None else min(most, said)

def _mix(cell, top):
    """A month's count as the mix moved it (cell MIX_LONG / MIX_SHORT, whatifs/facts.py): never above its top, which stands where the cell holds no number."""
    v = str(S(cell) or "").strip(); return min(top, int(v)) if v.isdigit() else top

def comic_month(now=None):
    """So many long story films may be begun this month. Job 95 (7): a month named in cell COMIC_FILMS_BY_MONTH ({"2027-01": 5}) takes its own number;
    a month without an entry, or a broken cell, follows COMIC_FILMS_MONTH."""
    from whatifs import push as PSH
    own = PSH._by_month("COMIC_FILMS_BY_MONTH", last="9999-12", zero=True).get((now or now_utc()).strftime("%Y-%m"))
    return _mix("MIX_LONG", max(0, own if own is not None else S("COMIC_FILMS_MONTH", int)))

def max_long_videos(now=None):
    if long_first(): return comic_month(now)      # job 104 (11): the run's own now
    return {"runway": S("RUNWAY_MAX_LONG_PER_MONTH", int), "growth": S("GROWTH_MAX_LONG_PER_MONTH", int)}.get(budget_mode(), S("STANDARD_MAX_LONG_PER_MONTH", int))

def by_hand(r):
    """Is this row of Specials a long film a person made and put up (handfilm)? It cost the pipeline nothing and takes none of its places in the month."""
    return str(r.get("slate") or "").startswith("hand:")

def long_videos_this_month(now=None):
    mk = (now or now_utc()).strftime("%Y-%m")                                                 # v12 V4: time can be planted (None = today)
    if long_first():      # the comic films made (their count and price are theirs alone: a set's film has SET_FILMS_MONTH): a held or failed one frees its place
        return sum(1 for r in store().rows("Specials") if r.get("kind") == "setfilm" and r.get("format") == "comic" and not by_hand(r) and str(r.get("ts") or "").startswith(mk) and not str(r.get("status") or "").upper().startswith(("HELD", "FILE_HELD", "FAILED")))
    return sum(1 for e in store().rows("Episodes") if str(e.get("slot_et", "")).startswith(mk) and str(e.get("status", "")).upper() not in ("KILLED", "FAILED", "SKIPPED", "DROPPED", "HELD_BY_OWNER", "AWAITING_APPROVAL"))      # the join (FACE2 F11, item 547): a dropped film frees its place; T23 (job 26, DF): so do his refusal and an open approval

def credit_cover_inr():
    """v9.4a: this month's spend covered by provider credits (money view only; budget gates still count list prices, the safe side).
    Claude credit counts only until CLAUDE_CREDIT_UNTIL (Max ends 10 Dec 2026); Gemini credit while GEMINI_CREDIT_USD_MONTH > 0."""
    fx = S("USD_INR", float) or 117.0; out = 0.0
    def spent(prefixes):
        return month_spend_of(prefixes)
    from whatifs.org import finance as FIN
    until = FIN._day(S("CLAUDE_CREDIT_UNTIL"))                                                  # v12 V4c step 18: a day typed without its zero is the same day; text that is no day counts nothing
    if S("CLAUDE_CREDIT_USD_MONTH", float) > 0 and (not str(S("CLAUDE_CREDIT_UNTIL") or "").strip() or (until is not None and now_utc().date() <= until)):
        out += min(spent(["writer", "memo", "objection", "critic", "bible", "showrunner", "scout", "owner_chat", "hook", "punchup", "editor", "claude"]),
                   S("CLAUDE_CREDIT_USD_MONTH", float) * fx)
    if S("GEMINI_CREDIT_USD_MONTH", float) > 0:
        out += min(spent(["gemini", "tts", "voice", "judge", "fact", "vision", "thumb_eye", "faces"]), S("GEMINI_CREDIT_USD_MONTH", float) * fx)
    return out

def _decision(ref):
    """The Decisions row `ref` names, with its lever class (the row's own, else the numbers' lever_class, else the ticket memo's body); None if there is none."""
    row = next((dict(r) for r in store().rows("Decisions") if ref and str(r.get("id")) == str(ref)), None)
    if row is None or row.get("class"): return row
    try:
        import json
        from whatifs.org import memos as MEM
        cls = (json.loads(row.get("numbers") or "{}") or {}).get("lever_class") or ((MEM.get(row.get("ticket")) or {}).get("body") or {}).get("lever_class")
    except Exception: cls = None
    row["class"] = cls or ""; return row

def extras_allowed(est_inr, kind="extra", ref=None, owed=True):
    """v9.4a (K124, protected core): (ok, reason) for any growth extra (Shorts Lab, research, chat...). Allowed only while (a) the month's extras stay inside
    GROWTH_ALLOWANCE_INR and (b) after this spend the remaining slots' production still fits. Extras pause first; production is never squeezed.
    kind="film" (25 Dec 2026): a long or a joined film is no research, so (a) does not hold it; the guard and (b) do. Long films first: instead of (b) what is begun keeps its money (film_room_inr); ref = the film that asks; one that names none (a joined film), or says owed=False (the hour film), is none of the films owed: it leaves each of them its money."""
    if costs_unread(): return False, UNREAD
    if kind == "quality":                                                                     # v12 V4c step 14: the quality pocket pays only a change that WON its experiment
        row = _decision(ref)
        won = row is not None and str(row.get("class")) == "C" and str(row.get("state")) in ("kept", "verified")
        if not won: return False, "a quality spend needs a change that won its experiment"
        if est_inr <= quality_fund_left_inr(): return True, "quality pocket"
        return False, f"the quality pocket has Rs {quality_fund_left_inr():.0f} left"
    if kind == "push":                                                                        # ROLES B5 (item 639): the push's daily Short on a winner - its part pays it first
        left = _push_winner_left()
        if est_inr <= left: return True, "the push's winner part"
        more = _push_more_inr()                                                               # ruling 7.3 (the desk: a daily Short on a winner): then the free room after the plan, then the breakout pocket
        if est_inr <= left + more:
            ok, why = _production_kept(est_inr - left)                                       # past its own part it spends production's surplus: production is never squeezed
            return (True, "the push's winner part, the month's free room after its plan and the breakout pocket") if ok else (False, why)
        return False, f"the push's winner part has Rs {left:.0f} left and the month's free room after its plan and the breakout pocket Rs {more:.0f}"
    pre = False
    if kind == "precondition":                                                                # JOB 49 (desk, 21 Dec): the stills proof is production's own precondition - publicdoor.judge_ready
        try:                                                                                  # needs its passing row - so while nothing can publish it is not squeezed out by _production_kept;
            from whatifs import publicdoor as PD                                              # the guard and the growth allowance still hold. Once the judge is ready it is an "extra" again
            pre = not PD.judge_ready()[0]
        except Exception as e:
            log(f"money door: the judge's state was not read, the precondition is asked as an extra: {str(e)[:100]}", "WARN")
    if kind == "breakout":                                                                    # v11: breakout follow-ups first use the carried-in fund
        if est_inr <= breakout_fund_left_inr() - push_pocket_used_inr(): return True, "breakout fund"      # ruling 7.3: what a push Short drew from the pocket is not drawn again
    line = 100.0 if kind == "film" and long_first() else S("BUDGET_GUARD_PCT", float)      # the guard pauses EXTRAS, never production: a long film is production and is held by the whole cap
    if own_spend_inr() + est_inr > line / 100.0 * cap_inr():          # v11: the 90% guard pauses extras (never production); v12 V4: of his own money. P2-M2 (audit MONEY L7): `if`, not `elif` - a breakout extra its fund cannot pay meets the guard like every other extra
        _guard_alert()
        return False, f"paused: the month is at {100 * own_spend_inr() / max(1.0, cap_inr()):.0f}% of the cap (guard {line:.0f}%)"
    spent = month_spend_of(_prefixes("GROWTH_ITEMS"))
    if kind != "film" and spent + est_inr > S("GROWTH_ALLOWANCE_INR", float): return False, f"growth allowance used (Rs {spent:.0f} of Rs {S('GROWTH_ALLOWANCE_INR', float):.0f})"
    if pre: return True, "production's own precondition: nothing can publish until it passes"
    if kind == "film" and long_first():
        try: kept = 0 if ref and owed else long_kept(); room = film_room_inr(ref, owed=owed) - long_keep_inr(kept)
        except Exception as e: log(f"money door: what is begun was not read, no film is started or gone on with: {str(e)[:100]}", "WARN"); return False, "what is begun was not read"
        return (True, "ok") if est_inr <= room else (False, f"Rs {room:,.0f} are left for films once what is begun{f' and {kept} film(s) still owed' if kept else ''} keeps its money, Rs {est_inr:,.0f} are needed")
    return _production_kept(est_inr)

def begun_shorts(now=None):
    """[(a story's id, the ids of its tries, what it may still cost)] of the Shorts that are begun and not finished: pictures paid, waiting for a voice, or cut off - each with something spent. Raises when it cannot be read."""
    from whatifs import shorts2 as SH, storyrun as STR, storyshort as STY
    names = [st["id"] for st in STY.half_paid(now)]; by = {str(r.get("short_id")): str(r.get("id")) for r in STY.rows()}
    for r in SH._rows():
        if STY.told(r) and not SH._made(r) and (str(r.get("status") or "").startswith(SH.VOICE_WAITING) or SH._cut(r, now)): names.append(by.get(str(r.get("id")), ""))
    out = []
    for n in dict.fromkeys(x for x in names if x):
        ids = STR.stopped_tries(n, ""); had = _paid_for(ids)
        if had > 0: out.append((n, ids, max(0.0, SH.est_inr(STR.FORM) - had)))
    return out

def begun_films():
    """[(the film's id, what it may still cost)] of the long films whose paper is open and for which something is spent: the set's while the sets are on, the one that stands alone, and that of our own stage."""
    from whatifs import setfilm as SF, setplan as SPL
    out = {}
    for p in (SPL.current() if S("SET_ON", bool) else None, SPL.alone()):
        ep = str(p["film"].get("ep") or "") if p else ""
        if ep and (had := _paid_for({ep})) > 0: out[ep] = max(0.0, SF._most(p) - had)
    out.update(_begun_comics())
    return list(out.items())

def road(name):
    """A module of the film road (whatifs/<name>.py) where this version has it, else None: missing = as before. One that is there and breaks still raises."""
    import importlib
    try: return importlib.import_module("whatifs." + name)
    except ModuleNotFoundError as e:
        if e.name != "whatifs." + name: raise
        return None

def _begun_comics():
    """Ruling 13 (26 Dec): [(its id, what it may still cost)] of the long films of the film road that are in the making and have something spent, the eldest first. While COMIC_ON is FALSE they do not go on and keep nothing."""
    CF = road("comicfilm") if S("COMIC_ON", bool) else None
    return [(str(p["id"]), max(0.0, CF.stop(p) - had)) for p in (CF.open_films() if CF else []) if (had := CF._had(p["id"])) > 0]      # what is spent and what is ordered; what it may still cost is up to its own stop

def film_room_inr(ref="", but=(), now=None, owed=True):
    """LONG FILMS FIRST: what a film may take now - production's room, less what other jobs hold, less what is begun and has no living job still needs, so that no half-made Short or film is left standing. A Short that is not
    begun keeps nothing. ref = the film that asks, but = the tries of the begun Short that asks. Raises when it cannot be read."""
    from whatifs import outbook as OB
    others = OB.others_inr(again=True); by, live = OB.held(ref); near = cap_inr() - own_spend_inr() - lowered_inr() < OB.NEAR_INR
    room = production_room_inr() + (others if near else 0.0) - sum(by.values())      # near the month's end remaining_inr took them off already
    # long_kept counts the film road's begun film among those still owed: a new ask that takes `kept` off as well (no ref, no begun Short) must not take its money twice
    mine = [ep for ep, _r in _begun_comics()]; young = mine[mine.index(ref):] if ref in mine else []      # the elder film in the making asks before the younger: what the younger still needs is never kept from it
    twice = mine[:long_kept(now)] if mine and not (ref and owed) and not but and long_first() else []
    return room - sum(r for _n, ids, r in begun_shorts(now) if not ids & (live | set(but))) - sum(r for ep, r in begun_films() if ep != ref and ep not in twice and ep not in young and ep not in live)

def begun_next(now=None):
    """The begun Short that the road takes up next, as begun_shorts says it, or None."""
    from whatifs import shorts2 as SH, storyshort as STY
    w = SH.voice_waiting(now); by = {str(r.get("short_id")): str(r.get("id")) for r in STY.rows()}; st = None if w else STY.goes_on(now)
    name = by.get(str(w["id"]), "") if w else st["id"] if st else ""
    return next((x for x in begun_shorts(now) if name and x[0] == name), None)

def _production_kept(est_inr):
    """After this spend the remaining slots' production (the long videos and, with the Shorts guard, the Shorts the month still pays) still fits
    production's room: (ok, why). Ruling 7.3: the push's winner Shorts meet it too for what they draw past their own part."""
    left_slots = long_kept()
    need = long_keep_inr(left_slots)
    sh_left = 0
    if S("SHORTS_GUARD_ON", bool) and S("SHORTS_TRACK_ON", bool) and S("SPLIT_ON", bool):              # PR11 G1: the Shorts the month's money still pays are kept as the long slots are
        from whatifs import shorts2 as SH
        sh_left = max(0, split()["fit"] - SH.made_this_month()); need += sh_left * short_inr()
    room = production_room_inr() - est_inr
    if room < need: return False, f"paused to protect production (Rs {room:.0f} left after this, Rs {need:.0f} needed for {left_slots} video(s)" + (f" and {sh_left} Short(s))" if sh_left else ")")
    return True, "ok"

def _guard_alert():
    """One WhatsApp/email card per month when the guard first pauses extras."""
    mk = now_utc().strftime("%Y-%m")
    if str(S("BUDGET_GUARD_ALERTED") or "") == mk: return
    try:
        from whatifs import notify as NT
        NT.send("budget_guard", f"Budget guard: Rs {own_spend_inr():.0f} of Rs {cap_inr():.0f} for AI and services spent this month. Extras (spin-offs, tool tests, Shorts above 1 a day) "
                "are paused; the long films keep their money.", [("OK", "OK")], tier="now", default="ok", expires_h=48, dedupe_key=f"guard|{mk}")
    except Exception: pass
    set_setting("BUDGET_GUARD_ALERTED", mk)

def _holds(REG, d):
    """A department whose cap the month keeps back: it can run - or PART O O5n made it quiet (its money stays unspent room, never production's)."""
    if REG.runnable(d): return True
    from whatifs.org import earn as EARN
    return EARN.held(d)

def _org_wired_caps():
    """{department: monthly cap} of exactly the departments that think for money AND are wired (D2 and D3 only while research is on); {} in Runway or with the organisation off."""
    if budget_mode() == "runway": return {}
    from whatifs.org import runner as ORG, registry as REG
    if not ORG.on(): return {}
    caps = REG.caps(); res = S("RESEARCH_ON", bool)
    return {d: float(caps[d]) for d in caps if _holds(REG, d) and (res or d not in ("D2", "D3")) and not REG.rests(d)}

def org_caps_inr():
    """v12 V4b step 9 (memo 3.9): the sum of the caps of exactly the departments org_left_inr counts - the part of the envelope production already keeps back."""
    try: return round(sum(_org_wired_caps().values()), 2)
    except Exception as e:
        log(f"organisation caps not computed: {str(e)[:100]}", "WARN"); return 0.0

def org_left_inr():
    """v12 B5: the organisation's own thinking money not yet spent this month - the unspent part of the monthly caps of the WIRED departments that
    think for money (R&D Rs 300 and the Review Board Rs 120 today, while research is on) - is never production money. 0 in Runway or with the
    organisation off. Without this the month's plan would count the same rupees twice. V4b step 9: built on org_caps_inr's departments."""
    try:
        from whatifs.org import registry as REG
        return round(sum(max(0.0, cap - REG.spent(d)) for d, cap in org_held(_org_wired_caps()).items()), 2)
    except Exception as e:
        log(f"organisation reserve not computed: {str(e)[:100]}", "WARN"); return 0.0

def spend_floor_inr(now=None):
    """Month spend gap kept after an auto-restore of Cost_Log: month|gap, 0 for any other month or empty."""
    now = now or now_utc(); mk, _bar, inr = str(S("SPEND_FLOOR") or "").partition("|")
    try: return max(0.0, float(inr)) if mk == now.strftime("%Y-%m") else 0.0
    except ValueError: return 0.0

def own_spend_inr(now=None):
    """v12 V4: what HIS money paid this month - the list-price spend less what the Claude credit covered (finance.cover: 0 with STRATEGY_ON FALSE or
    the lane closed, at most CREDIT_COVER_MONTH_MAX_INR - beyond it Claude's rows count against his cap again and the cap is the breaker it was) and
    less the credit's wide lanes' own cover (finance.wide_cover, v12 V4c step 2: a row of a wide lane is never his money) and less what his Google
    credit paid of Google's own rows (finance.google_cover, ruling 9: 0 until his claim tap and while Google pauses it)."""
    from whatifs.org import finance as FIN
    own = month_spend() - FIN.cover(now) - credit_past_cover_inr(now) - FIN.wide_cover(now) - FIN.google_cover(now)
    return own + spend_floor_inr(now)

def credit_past_cover_inr(now=None):
    """Ruling 35 (26 Dec 2026): what the free credit pays is covered by the credit's own rest, not counted as the month's money - also past CREDIT_COVER_MONTH_MAX_INR, where finance.cover ends. The meter's covered part never
    passes the credit less its floor; the month's held figure (CLAUDE_CREDIT_COVERED) keeps it after the line's last day.
    It is of the long films' plan (long_first): while none are made, the cover's monthly most is the breaker it was."""
    from whatifs.org import finance as FIN
    if not FIN.on() or not long_first(): return 0.0
    now = now or now_utc(); paid = max(FIN._f(FIN._held().get(now.strftime("%Y-%m"))), FIN.credit(now)["covered_month"])
    if str(S("CLAUDE_CREDIT_LINES") or "").strip():          # lines no longer open today cover nothing in FIN.credit's covered_month (open lines only): what a line that ended this month paid this month is still not his money
        try:
            L, osp, obf = FIN._spend(now, own=True, booked=True); floor = S("CREDIT_FLOOR_INR", float); today = now.strftime("%Y-%m-%d")
            ended = sum(max(0.0, min(float(o), max(0.0, float(l["amount_inr"]) - floor)) - min(float(b), max(0.0, float(l["amount_inr"]) - floor)))
                        for l, o, b in zip(L, osp, obf) if not (l["from"] <= today <= l["until"]))
            paid = max(paid, FIN.credit(now)["covered_month"] + ended)
        except Exception as e: log(f"the ended credit line's cover was not read ({str(e)[:100]}) - the held figure counts", "WARN")
    return max(0.0, paid - FIN.cover(now))

def lowered_inr():
    """BOARD row 18 (24 Dec 2026): by how much this month's cost rows were made smaller by hand (unwatched.check_spend): the stop goes by what was paid."""
    mk, _bar, inr = str(S("SPEND_LOWERED") or "").partition("|"); return float(inr) if mk == now_utc().strftime("%Y-%m") and inr.replace(".", "", 1).isdigit() else 0.0

_UNREAD_SAID = set()
UNREAD = "a cost of this month cannot be read in the Sheet (tab Cost_Log): nothing is bought until it can"
def costs_unread():
    """True while a cost cell of this month cannot be read: every door that spends is shut (unwatched.check_spend mends the cell or tells him). One log line a month and job."""
    if not unread_costs(): return False
    mk = now_utc().strftime("%Y-%m")
    if mk not in _UNREAD_SAID: _UNREAD_SAID.add(mk); log(UNREAD, "WARN", public=UNREAD)
    return True

def remaining_inr():
    """What the month still has; 0 while a cost of it cannot be read. Near its end, less what other jobs hold for orders that are out and films they are making (outbook, 24 Dec 2026)."""
    from whatifs import outbook as OB
    if costs_unread(): return 0.0
    left = cap_inr() - own_spend_inr() - lowered_inr()
    if left < OB.NEAR_INR:
        other = OB.others_inr()
        return 0.0 if costs_unread() else left - other
    return left

# item 630 (TOOLS I2, AMENDMENT 1): A BUILD IS A MAINTENANCE JOB AND NEVER TAKES MONEY A VIDEO NEEDS
BUILD_ITEM = "build_claude"          # the Cost_Log item (and role) of a build (builds.dispatch writes it)

def builds_spent_inr():
    """This month's build rows (Cost_Log item build_claude), in rupees. Its own reading (month_spend_of's rule, this item only): a reader of
    the growth or earmark lines is never asked for it."""
    mk = now_utc().strftime("%Y-%m"); tot = 0.0
    for r in cost_rows(store().rows("Cost_Log")):
        if r.get("basis") == "summary" or not str(r.get("ts", "")).startswith(mk) or str(r.get("item") or "") != BUILD_ITEM: continue
        try: tot += float(r.get("inr") or 0)
        except (TypeError, ValueError): pass
    return tot

def build_reserve_used_inr(now=None):
    """The part of BUDGET_MAINT_RESERVE_INR this month's builds used. TOOLS PART B TO1 (c), the desk's ruling: a build is paid from the FREE money
    first (the month's money left after every video still to be made is set aside: build_room_inr's `free`) and from the maintenance part LAST, so
    the maintenance part stays for a repair later in the month and no video's money is ever touched. The reserve carries only what the free money
    could not: min(reserve, builds, the free money's shortfall with the reserve whole). Inside that reading of the free money the reserve counts as
    whole (the guard below: split -> production_room_inr reads this function again). The free money unread = the reserve first, as before. No build
    row = 0.0: production's room is today's to the rupee."""
    spent = builds_spent_inr(); whole = maint_inr()
    if spent <= 0 or whole <= 0 or getattr(build_reserve_used_inr, "_busy", False): return 0.0
    build_reserve_used_inr._busy = True
    try:
        free = build_free_inr(False, now)      # THIRD PR T9 follow-up: build_room_inr's `free` by the same function (a bridge's saving is never a build's)
    except Exception as e:
        from whatifs.core import scrub
        log(f"the free money was not read ({scrub(e)[:120]}): this month's builds are counted on the maintenance part first", "WARN"); free = -spent
    finally: build_reserve_used_inr._busy = False
    return round(min(whole, spent, max(0.0, -free)), 2)

def build_room_inr(repair=False, now=None):
    """What a build may still spend this month - a MAINTENANCE job, never money a video needs: (1) what is left of the maintenance part
    (BUDGET_MAINT_RESERVE_INR, which production never uses), (2) the month's money free after the videos still to be made this month are set
    aside (the split: the long videos left with the safety margin, every Short of SHORTS_PER_MONTH still to make, the reserve of the days left),
    (3) for a repair (never an order of his) also the reserve of the days left (MONTH_RESERVE_INR). BUILDS_MONTH_INR is only an upper stop,
    never extra money: nothing here is above the cap. TOOLS PART B TO1 (g), the desk's ruling: the stop never applies to a REPAIR (a broken job
    is mended in the month it broke; a repair the room cannot hold is put to him at once - builds.wait)."""
    if monthly_cap_reached(maintenance=True): return 0.0
    room = production_room_inr()
    maint = max(0.0, maint_inr() - build_reserve_used_inr() + min(0.0, room))      # production's overshoot into the reserve is not there to spend
    free = build_free_inr(repair, now)
    stop = float("inf") if repair else max(0.0, S("BUILDS_MONTH_INR", float) - builds_spent_inr())
    return round(max(0.0, min(stop, maint + max(0.0, free))), 2)

def build_free_inr(repair=False, now=None):
    """Part (2) and (3) of build_room_inr WITHOUT its floor at 0 (builds.holds_at reads the same): the month's money free after the videos still to make."""
    sp = split(now)
    free = sp["free_inr"] - max(0, sp["plan"] - sp["fit"]) * sp["short_inr"] + (sp.get("reserve_free_inr", sp["reserve_inr"]) if repair else 0.0)      # every planned Short counts, not only those that fit; a repair never takes the reserve's part that bridges the month (part B)
    sh = None if repair else share_now(now)
    if sh is not None: free = min(free, sh["free_inr"] - sh["owed"] * sh["clips_inr"])      # P1: what the shut long videos' money frees is the Shorts' clips, every Short the month owes at its share - never a build's (a repair asks as before)
    if (sp.get("bridge") or {}).get("clip_s_max") is not None:      # THIRD PR T9 follow-up (item 557): while the bridge shrinks every Short's clip seconds, what that saves is the plan's, never a
        y = yields(now)                                              # build's - the Shorts still to make count at their whole price (else a poorer month, cut deeper, showed MORE room for a build)
        with assume(y.get("off") or (), y.get("variety_usd")): whole = max(1.0, short_inr())
        free -= max(0, max(sp["fit"], sp["plan"]) - sp["made"]) * max(0.0, whole - sp["short_inr"])
    return free

def production_room_inr():
    """v8.7: what production may still spend this month. The maintenance reserve is kept INSIDE the cap (it was above it until v8.6, so a month could total
    the cap + Rs 100): production stops BUDGET_MAINT_RESERVE_INR below the cap; the last part is for maintenance jobs and an in-flight overshoot only."""
    return (remaining_inr() - (maint_inr() - build_reserve_used_inr()) - earmark_left_inr() - specials_left_inr()      # v9.4a/v10: earmarks are never production money; item 630 (AMENDMENT 1): a build paid from the maintenance part leaves production's room as it was
            - breakout_fund_left_inr()                                                                                     # v11: nor is the breakout fund
            - quality_fund_left_inr()                                                                                      # v12 V4c step 14: nor the quality pocket
            - org_left_inr()                                                                                               # v12 B5: nor the organisation's thinking caps
            - _push_winner_left()                                                                                          # ROLES B5 (item 639): nor the push's winner part
            - pilot_held_inr())                                                                                            # code review C18 (8), RULINGS_U1c 4.2: nor what is left for a pilot still owed

def episodes_left_this_month(now=None):
    from zoneinfo import ZoneInfo
    days = [d.strip()[:3] for d in publish_days().split(",")]
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    today = (now or now_utc()).astimezone(ZoneInfo("America/New_York")).date(); n = 0; d = today      # v12 V4: time can be planted (None = today)
    while d.month == today.month:
        if names[d.weekday()] in days: n += 1
        d += dt.timedelta(days=1)
    return max(1, n)

def _long_shut():
    """P1: no long video may start - the public door's list of the kinds a proven judge can pass (publicdoor.JUDGED_KINDS) is there and holds no
    "long". Without the list nothing stops a long video: not shut. While the story road is on none starts either (publicdoor.OLD_LONGS)."""
    from whatifs import storyshort as STY
    if STY.on(): return True
    try:
        from whatifs import publicdoor as PD
        return "long" not in getattr(PD, "JUDGED_KINDS", ("long",)) and not PD.LEGACY
    except Exception as e: log(f"the long videos' door was not read ({str(e)[:100]}) - their money is kept as before", "WARN"); return False

def _pace_left(now, days_left):
    """So many long story films the week's pace (comicfilm.week_most) can still make in the days left, rounded up: money kept for more of them would only lie idle to the month's end."""
    from whatifs import comicfilm as CF
    try: return -(-CF.week_most(now) * days_left // 7)
    except Exception as e: log(f"the week's pace of long films was not read, money is kept for every one owed: {str(e)[:100]}", "WARN"); return days_left

def long_kept(now=None, left=None, pace=True):
    """P1 (P1_RULING section 3, breaks 5 a-c): how many long videos the month's money sums keep money for. `left` = those still to come as the reader
    counts them (None: the publishing days left, at most the month's count less those made) - and while no long video may start (_long_shut), at most
    LONG_KEPT_SHUT of them, 0 in the month's last LONG_RELEASE_DAYS days. A door opened inside a month (LONG_SHUT_MONTH holds it) raises nothing
    before the next month, less what was made since. The publishing calendar itself (episodes_left_this_month) is not changed.
    STAGE 1b row 13: while the story road is on nothing is kept for one - the money goes to the Shorts.
    Long films first (long_first): every long story film still owed is kept, one a day left at most and no more than the week's pace can still make
    (pace=False: without the pace, for a sum that asks what a count would cost), to the month's last day - and never more than the money carries (films_carried)."""
    from whatifs import storyshort as STY
    import calendar
    now = now or now_utc(); days_left = calendar.monthrange(now.year, now.month)[1] - now.day + 1
    if long_first():
        from whatifs import comicfilm as CF
        n = max(0, min(max_long_videos(now) + CF.above(now) - long_videos_this_month(now), days_left, _pace_left(now, days_left) if pace else days_left))
        from whatifs import paintalive as PA
        return films_carried(now, n) if pace and PA.planned() else n      # painted films that move: the money and the machine bound the count
    if left is None: left = max(0, min(episodes_left_this_month(), max_long_videos() - long_videos_this_month()))
    shut = _long_shut()
    if not shut and str(S("LONG_SHUT_MONTH") or "").strip() != now.strftime("%Y-%m"): return left
    if STY.on():      # Job 61: the old long videos rest; what the month keeps is the money of the sets' long films that it still carries (setplan.month_room), while the sets are on, one can still come (L64, 25 Dec 2026) and the month is not in its last days
        from whatifs import setplan as SPL
        if not S("SET_ON", bool) or days_left <= S("LONG_RELEASE_DAYS", int): return 0
        n = SPL.month_room(now); return n if n <= 0 or SPL.may_plan(now) else 1 if SPL.current() else 0
    keep = 0 if days_left <= S("LONG_RELEASE_DAYS", int) else max(0, S("LONG_KEPT_SHUT", int) - (0 if shut else long_videos_this_month(now)))
    return min(left, keep)

def at_half():
    """Are the month's films reckoned as written and directed ahead, Claude's answers at half price? While our own movement makes them (paintalive.own_only), the line ahead stands (COMIC_LINE) and the writer's switch is on: no film then waits for its story, so none is asked at the full price."""
    from whatifs import comicwrite as CW, paintalive as PA
    return bool(PA.own_only() and CW.half_on() and S("COMIC_LINE", int) > 0)

def _had_of(fid):
    """What this film has paid, in the plan's own prices: what a free credit paid directly, at the full price, counts as the half the plan reckons for it, or the film's other steps would seem paid too."""
    had = road("comicfilm")._had(fid)
    if not had or not at_half(): return had
    from whatifs.org import finance as FIN
    return had - (1.0 - S("PRICE_BATCH_DISCOUNT", float)) * FIN.on_credit_inr([fid])

def _usual_flow_inr():
    """The usual price of a flowing film with its bought scenes (flowplan.usual_inr); where films do not flow, or it cannot be told, no lower than the stop."""
    from whatifs import flowplan as FP
    try: return FP.usual_inr(ahead=at_half()) if FP.on() and S("PAINTED_ON", bool) else float("inf")
    except Exception as e: log(f"the usual price of a flowing film could not be told ({type(e).__name__}): its stop is kept", "WARN"); return float("inf")

# ------------------------------------------------------------------ 1 Jan 2027: A STORY THAT COSTS NOTHING ANY MORE KEEPS NO MONEY. The films' price holds its writing; eight films were counted where the month carried nine
def story_inr():
    """What the writing of one long film's story usually costs (what a waiting paper has behind it, by the one price list): it stands inside long_price."""
    from whatifs import costguard as CG
    k = "ahead_usual_inr" if at_half() else "usual_inr"; return round(sum(float(x[k]) for x in CG.paid_steps("long") if x["key"].startswith("writing_") and x["key"] not in ("writing_shots", "writing_moments")), 2)

def stories_free(n, now=None):
    """So many of the n long films still to come have a story nobody pays any more: those written and waiting, and those an open free Claude credit still writes (as many as may wait, never more than its rest pays).
    The film in the making and the films of the line are not among them: what they have paid is counted with them (_had_ahead). What cannot be read is counted as still to pay."""
    if n <= 0 or not long_first(): return 0
    try:
        from whatifs.org import finance as FIN
        CF = road("comicfilm"); now = now or now_utc(); have = len(CF._ready())
        if FIN.wide_open(now, "story"):
            have = max(have, min(CF.stock_most(now), have + int(max(0.0, FIN.credit(now)["left_inr"] - S("CREDIT_FLOOR_INR", float)) // max(1.0, story_inr() / (S("PRICE_BATCH_DISCOUNT", float) if at_half() else 1.0)))))
        return max(0, min(n - bool(_begun_fid()) - len(_line_ids()), have))
    except Exception as e: log(f"how many stories are written already was not read ({str(e)[:100]}): money is kept for every one", "WARN"); return 0

def direct_inr():
    """What the scene directing of one long film costs in the plan's own prices: it stands inside long_price, and it is Claude's."""
    from whatifs import flowplan as FP, kit3d as KT, paintfilm as PF, paintplan as PP, scenedirector as SD
    if KT.on(): return 0.0      # a 3D film has no scene director; its paper is counted as paid, credit or not
    return round(FP.asks_n(FP.scenes_n()) * PF.ask_usual(PP.SHOTS_STEP) * (SD.ahead_share() if at_half() else 1.0), 2)

def directed_free(n, now=None):
    """So many of the n long films still to come are directed by an open free Claude credit before it lapses: as many as the line takes (comicfilm.line_most), and never more than the credit's rest pays once it has written the stories counted on it
    (stories_free). Only while our own movement makes the films (at_half). The films of the line have theirs on their books. What cannot be read is counted as still to pay."""
    if n <= 0 or not long_first() or not at_half(): return 0
    try:
        from whatifs.org import finance as FIN
        CF = road("comicfilm"); now = now or now_utc()
        if not FIN.wide_open(now, "story"): return 0
        half = S("PRICE_BATCH_DISCOUNT", float) or 1.0; line = len(_line_ids()); free = stories_free(n, now)      # the credit is asked directly, at the full price
        rest = FIN.credit(now)["left_inr"] - S("CREDIT_FLOOR_INR", float) - max(0, free - len(CF._ready())) * story_inr() / half
        return max(0, min(free, CF.line_most(now) - line, int(max(0.0, rest) // max(1.0, direct_inr() / half))))
    except Exception as e: log(f"how many films the free credit directs was not read ({str(e)[:100]}): money is kept for every one", "WARN"); return 0

def stories_off_inr(n, now=None):
    """The rupees n long films still to come need not keep, because their stories are written or a free credit writes them, and because it directs them too."""
    k = stories_free(n, now); return round(k * min(story_inr(), long_price()) + directed_free(n, now) * direct_inr(), 2) if k else 0.0

# ------------------------------------------------------------------ 1 Jan 2027: THE LONG FILM FIRST, ITS SHORT FROM WHAT NO LONG FILM CAN USE
def unit_shorts(n, now=None):
    """So many Shorts each of n painted, moving long films may bring although no dollar of the machine is left for them: 1 where our own movement stands ready for the phone's upright paintings (paintalive.free_up is
    there and movers.own_up says so), else 0. It is counted only once the films are counted: no Short, its own or another's, ever lowers their number (films_carried)."""
    from whatifs import flowplan as FP, movers as MV, paintalive as PA, scenecut as SC
    if n <= 0 or not (S("SHORTS_TRACK_ON", bool) and SC.on() and FP.on() and PA.by_machine() and getattr(PA, "free_up", None)): return 0
    try: return int(getattr(MV, "own_up", lambda: False)() is True)
    except Exception as e: log(f"whether our own movement carries Shorts was not read ({type(e).__name__}): none is counted on it", "WARN"); return 0

def films_carried(now, most, unread=None):
    """THE COUNT OF FILMS: the largest number up to `most` that the month's rupees carry at full quality - each film at its own price alone (no Short is asked about here but with our own movement: film_lacks), and what their machine
    takes (paintalive.month_inr: dollars past the free ones, and scenes bought where all the machine's dollars do not reach), each still under its own stop."""
    if most <= 0: return 0
    try:
        lacks = film_lacks(now, most); return next((n for n in range(most, 0, -1) if (x := lacks(n))[0] <= 0.5 and x[2]), 0)
    except Exception as e:
        log(f"how many films the money carries was not read ({str(e)[:100]}) - money is kept for every one owed", "WARN"); return most if unread is None else unread

def one_more_film(now):
    """Job 98: do the month's rupees, the machine and fal's purse carry ONE film beside all those money is kept for? For a hit's next part in a month whose number is full; what cannot be read is a no."""
    k = long_kept(now, pace=False); purse = purse_films(now)
    return films_carried(now, k + 1, unread=0) > k and (purse is None or purse > k)

def reserve_left_inr(now):
    """The part of the month's reserve that belongs to the days left, as every plan keeps it free."""
    import calendar
    days = calendar.monthrange(now.year, now.month)[1]; return max(0.0, S("MONTH_RESERVE_INR", float)) * (days - now.day + 1) / days

def next_month_holds(inr, now=None):
    """(ok, why): may this month pay so many rupees for a film of the NEXT month? Only from what stays once every film it still makes has its whole money, the reserve stands and its Shorts of moved scenes have theirs."""
    now = now or now_utc(); ok, why = extras_allowed(inr, kind="film")
    if not ok: return ok, why
    try: kept = long_kept(now); room = film_room_inr(now=now) - long_keep_inr(kept) - reserve_left_inr(now) - free_shorts(kept, now) * SHORT_ASKS_INR
    except Exception as e: log(f"what this month has over was not read, nothing is bought for the next one: {str(e)[:100]}", "WARN"); return False, "what this month has over was not read"
    return inr <= room + 1e-6, f"Rs {max(0.0, room):,.0f} are over this month once its {kept} film(s) have their money, Rs {inr:,.0f} are needed for a film of the next one"

def line_free_inr(now=None):
    """What the films still to come have on their books and this month does not pay: their stories and their directing by a free Claude credit, and all that an earlier month paid. The month page takes it off, for it counts those films at their whole price."""
    from whatifs.org import finance as FIN
    try:
        ids = [_begun_fid(), *_line_ids()]; gone = FIN.not_this_month_inr(ids, now)
        return round(gone - (1.0 - S("PRICE_BATCH_DISCOUNT", float)) * FIN.on_credit_inr(ids, now) if at_half() else gone, 2)      # the credit's part at the half the plan reckons for it, as _had_of
    except Exception as e: log(f"what the free credit paid of the films in the line was not read ({str(e)[:100]}): nothing is taken off", "WARN"); return 0.0

def film_lacks(now, most):
    """What holds each long film of the month's plan back, as a function of n: (rupees the month lacks for n films, 0 or less = they are there; machine dollars it lacks for them, whose scenes are then bought elsewhere;
    does each film's own stop hold?). The month is read once."""
    from whatifs import paintalive as PA
    price = long_price()      # the month's reserve is kept free here as every other plan keeps it, so that the planner and the page count the same films
    had = _had_ahead(); room = production_room_inr() - reserve_left_inr(now)
    free = stories_free(most, now); story = min(story_inr(), price) if free else 0.0; told = directed_free(most, now); direct = direct_inr() if told else 0.0      # a film that has paid already, the begun one or one of the line, counts with what it paid (had), its story in it; the free stories are those of the films behind them
    usd = PA.month_usd_left()[1] if PA.by_machine() else float("inf"); credit = google_room_inr(now, most); each = credit and google_room_inr(now, 1); owed = firsts_owed_inr(now); each_more, more = furthers_inr(now); owed += more; google = lambda n: min(credit, n * each)      # one film never holds the whole credit
    return lambda n: (round(n * price - min(free, max(0, n - len(had))) * story - min(told, max(0, n - len(had))) * direct + PA.month_inr(n) - google(n) - room - sum(had[:n]) + owed + n * each_more, 2), round(max(0.0, n * PA.FILM_USD - usd), 2), PA.stop_holds(n, price))

def first_paint_inr():
    """What a film's first Short still pays for paintings of its own: nothing while our own 3D kit stages it anew."""
    from whatifs import flowplan as FP, kit3d as KT
    return 0.0 if KT.on() else FP.short_inr()

def of_this_drawer(rows):
    """Of these film rows those the drawer of today made (our own 3D kit, or the painter): what a painted film cost says nothing about a 3D one."""
    from whatifs import comicfilm as CF, kit3d as KT
    kit, by = KT.on(), {}
    for r in CF.ST.rows(CF.REC): by[str(r.get("id"))] = by.get(str(r.get("id"))) or CF._drawn_by(r)      # who drew it stands in the film's record, not in its row of Specials
    return [r for r in rows if (by.get(str(r.get("id"))) == KT.DRAWER) == kit]

def firsts_owed_inr(now):
    """What the films made already still pay for their first Short, with our own movement: it always goes, so it stands inside the count of films. A film's price holds it only until the film is made (1 Jan 2027)."""
    from whatifs import paintalive as PA, scenecut as SC
    return SC._first_owed(now) * (first_paint_inr() + film_short_inr()) if PA.own_only() and SC.on() else 0.0

def furthers_inr(now):
    """With our own movement a film is counted only where its second and third Short are covered too: (the rupees of those of ONE film still to come, the rupees of those the films made already still wait for). 2 Jan 2027: an 18th film had taken the last rupees of a third Short."""
    from whatifs import paintalive as PA, scenecut as SC
    return (max(0, SC.limit() - 1) * SHORT_ASKS_INR, SC._further_owed(now) * SHORT_ASKS_INR) if PA.own_only() and SC.on() else (0.0, 0.0)

def free_shorts(films, now=None):
    """So many Shorts the films of the month bring out of their own moved scenes (cell FREE_SHORTS_FILM): each asks only SHORT_ASKS_INR, no machine and no painting, so the month's count of Shorts does not bound them. 0 where that count is 0: then no Short is wanted."""
    from whatifs import flowplan as FP, scenecut as SC
    return max(0, films) * SC.free_most() if S("SHORTS_TRACK_ON", bool) and SC.on() and FP.on() and shorts_plan(now) > 0 else 0

def shorts_carried(now, films, money):
    """THE COUNT OF SHORTS, once the films are counted: only from what no long film can use. money = the rupees left then. Each film's own Short comes first: it moves by the machine where dollars are left that no film
    needs (paintalive.shorts_move), else it is made without bought movement where that road is open (unit_shorts). A second Short of a film comes only where every one of them moves and its film's stop holds its own paintings.
    Before them all stand the Shorts that need nothing new (free_shorts): f of them, for their few rupees alone. k counts the others.
    -> (Shorts, their own rupees, their machine's rupees)."""
    from whatifs import flowplan as FP, paintalive as PA, scenecut as SC
    if films <= 0: return 0, 0.0, 0.0
    most = min(shorts_plan(now), films * max(1, SC.limit())) if SC.on() else shorts_plan(now)
    f = min(free_shorts(films, now), max(0, int((money + 0.5) / SHORT_ASKS_INR))); most = max(0, most - f); money -= f * SHORT_ASKS_INR; still = max(0, films * unit_shorts(films, now) - f)
    machine = lambda k: 0.0; move = most; still = most if PA.own_only() else still      # our own movement asks no machine dollar: the rupees alone count them
    if PA.by_machine():
        move = min(most, PA.shorts_move(films)); most = max(move, min(most, still)); machine = lambda k: PA.month_inr(films, k) - PA.month_inr(films)
        if road("comicfilm").cap_inr() - long_price() - PA.share_inr(films) < FP.short_inr(): most = min(most, max(0, films - f))      # a second Short's paintings do not fit its film's stop
    own = lambda k: k * film_short_inr() + (min(k, max(0, f + k - films)) * FP.short_inr(True) if PA.by_machine() else 0.0)
    least = lambda k: max(0, k - still) if f + k <= films else k      # so many of k Shorts must move by bought means
    k = next((k for k in range(max(0, most), 0, -1) if least(k) <= move and own(k) + machine(least(k)) <= money + 0.5), 0)
    moved = next((m for m in range(min(k, move), least(k), -1) if own(k) + machine(m) <= money + 0.5), least(k)) if k else 0
    return f + k, round(f * SHORT_ASKS_INR + own(k), 2), round(machine(moved), 2)

SHORT_ASKS_INR = 10.2      # what a flowing film's Short asks under its own name until one has been made: the reading of its scene, its opening words and (Rs 4.20, 2 Jan 2027) the look at its pictures among real Shorts. Its paintings are its film's, its machine has a line of its own

def shorts_keep_inr(films):
    """What the films' Shorts ask under their own name, kept before a film may take more for itself: its first Short, or all that are made of its own moved scenes."""
    return max(films * film_short_inr(), free_shorts(films) * SHORT_ASKS_INR)

def film_short_inr():
    """What the month counts for the Short of a long film: of a flowing one only what the Short asks under its own name, for its paintings are counted with its film (the keep was Rs 60 a film counted twice). One of a 3D film asks no more than that, whatever the painted ones before it cost."""
    from whatifs import flowplan as FP, kit3d as KT
    if short_redrawn(): return min(redrawn_inr(), SHORT_ASKS_INR) if KT.on() or FP.on() and S("PAINTED_ON", bool) and not redrawn_shorts() else redrawn_inr()
    return short_inr()

def _begun_fid():
    """The long film in the making, else the one that stopped for money: it is finished first. "" = none."""
    CF = road("comicfilm") if S("COMIC_ON", bool) else None
    if not CF: return ""
    p = CF.current(); return str((p["id"] if p else (CF._owed() or (None, {}))[1].get("kept")) or "")

def _begun_comic_had():
    """What is spent or out for the long film in the making: it is one of the films counted at its whole price."""
    fid = _begun_fid(); return _had_of(fid) if fid else 0.0

def paid_ahead_inr(n, now=None):
    """What films_carried counts as paid for the n films still to come and long_keep_inr keeps all the same: what the eldest film in the making has paid already, and what the proven Google credit pays of them. 1 Jan 2027: a Short asked
    the month for that money a second time, so that with a film in the making, nearly always, hardly any second Short was ever paid for."""
    from whatifs import paintalive as PA
    if n <= 0 or not long_first() or not PA.planned(): return 0.0      # only there is the count of films bound by this sum
    return round(min(long_price(), _begun_comic_had()) + min(google_room_inr(now, n), n * google_room_inr(now, 1)), 2)

def _line_ids():
    """The films behind the eldest in the making that have paid a part already, in their order: the others in the making, then those of the line ahead (comicfilm._line) that are this month's. One made ahead for the next month is none of
    them until that month begins."""
    CF = road("comicfilm") if S("COMIC_ON", bool) else None; return [str(d["id"]) for d in CF.open_films()[1:] + [x for x in CF._line() if not CF.next_month(x)]] if CF else []

def _had_ahead():
    """What the films still to come have paid already, in their order, the begun one first: each is counted at its whole price, so this counts for it."""
    return [_begun_comic_had()] * bool(_begun_fid()) + [_had_of(i) for i in _line_ids()]

# ------------------------------------------------------------------ 1 Jan 2027: WHEN MONEY GETS SHORT. fal is the one shop a film pays from a purse filled by hand: where it carries fewer whole films than the month plans, fewer are begun
PURSE_FRESH_D = 3      # so long our own books count on from fal's last figure; older, it is a balance nobody could read, and that changes nothing
PURSE_FEW = 5          # no film, and fewer Shorts than this left in the purse: one a week

def _fal_usd(lines, most=False):
    """The dollars these lines of the one price list pay at fal: the voice, and what is bought in a kind fal sells."""
    from whatifs import samplekinds as SK
    sold = lambda k: SK.KINDS.get(str(k), {}).get("provider") == "fal"
    mine = lambda x: x["key"] in ("voice", "voices") or x["key"] == "painted_sheets" and sold(S("PAINT_SHEET_KIND").strip()) or any(k.startswith("sell:") and sold(k[5:]) for k in x.get("calls") or {})
    return sum(float(x["most_inr" if most else "usual_inr"]) for x in lines if mine(x)) / (S("USD_INR", float) or 117.0)

def fal_short_usd():
    """What a Short pays at fal; 0 for a scene of a long film drawn again: it speaks with the film's own voice."""
    from whatifs import costguard as CG
    return 0.0 if short_redrawn() else _fal_usd(CG.paid_steps("short"))

def fal_film_usd():
    """(what one long film with its Short pays at fal at its usual price, what its price may go over that)."""
    from whatifs import costguard as CG, kit3d as KT
    L = CG.paid_steps("long", kit=KT.on()); usual = _fal_usd(L); beside = fal_short_usd() if S("SHORTS_TRACK_ON", bool) and shorts_plan() > 0 else 0.0
    return usual + beside, max(0.0, _fal_usd(L, most=True) - usual)

def purse_left(now=None):
    """The dollars left at fal by fal's own figure (unwatched.balances) less what was paid since; None = it holds nothing back: it tops itself up (AUTO_RELOAD_ON), or nobody could read it lately."""
    at = parse_iso(S("FAL_SEEN_AT")); now = now or now_utc()
    if not at or now - at > dt.timedelta(days=PURSE_FRESH_D) or S("AUTO_RELOAD_ON", bool) or not long_first() or costs_unread(): return None
    return _balance("fal")

def _begun_fal(n=1):
    """What the next n films, the begun one first, have paid at fal already, in dollars, each never more than one film's usual part."""
    fid = _begun_fid(); ids = ([fid] if fid else []) + _line_ids() if n > 1 or not fid else [fid]; one = fal_film_usd()[0] if ids else 0.0
    paid = lambda i: min(one, sum(row_usd(r) for r in cost_rows(store().rows("Cost_Log")) if r.get("provider") == "fal" and r.get("basis") != "summary" and str(r.get("episode_id") or "") == i))
    return sum(paid(i) for i in ids[:max(0, n)])

def purse_films(now=None):
    """So many whole long films the purse at fal carries, the begun one first and counted with what it has paid; None = it bounds nothing."""
    try:
        left = purse_left(now)
        if left is None: return None
        one, over = fal_film_usd()
        if one <= 0: return None
        n = max(0, int((left + _begun_fal() - over) / one + 1e-9))
        while n < 31 and left + _begun_fal(n + 1) - over + 1e-9 * one >= (n + 1) * one: n += 1      # what the films ahead have paid already counts for them
        return n
    except Exception as e: log(f"how many films fal's purse carries was not read ({scrub(e)[:100]}): it holds nothing back", "WARN"); return None

def films_now(now=None):
    """The long films that may still be begun: long_kept, or fewer where the purse carries fewer. What the month KEEPS for its films stays long_kept: freed, that money would buy other things, and nothing would be left for the films after a recharge."""
    n = long_kept(now); purse = purse_films(now) if n > 0 else None; return n if purse is None else min(n, purse)

def purse_holds(now=None): return films_now(now) < long_kept(now)

def shorts_now(now=None):
    """While the purse holds films back: so many Shorts with a part at fal it carries beside the films still planned and the begun one; None = it bounds none."""
    try:
        left, one = purse_left(now), fal_short_usd()
        if left is None or one <= 0 or not purse_holds(now): return None
        n = max(films_now(now), 1 if _begun_fid() else 0); film, over = fal_film_usd(); return max(0, int((left - (n * film + over - _begun_fal(n) if n else 0.0)) / one + 1e-9))
    except Exception as e: log(f"how many Shorts fal's purse carries was not read ({scrub(e)[:100]}): it holds nothing back", "WARN"); return None

def short_held(now=None):
    """Why the purse lets no new Short begin now, or "": films first, then Shorts alone, then one a week, then none."""
    now = now or now_utc(); k = shorts_now(now)
    if k is None or k >= PURSE_FEW: return ""
    if k == 0: return "fal's prepaid money carries no Short"
    from whatifs import shorts2 as SH
    last = max((t for r in SH._rows() if SH._made(r) and (t := parse_iso(r.get("ts")))), default=None)
    return f"fal's prepaid money carries {k} more: one Short a week" if films_now(now) == 0 and last and now - last < dt.timedelta(days=7) else ""

def month_line(now=None):
    """The weekly card's one line: the long films made and still to come this month, and what the month has left; "" while long films are not made."""
    if not long_first(): return ""
    now = now or now_utc()
    left = "what is left cannot be read now" if costs_unread() else f"Rs {max(0.0, remaining_inr()):,.0f} of Rs {cap_inr():,.0f} left for AI and services"
    n, most = films_now(now), long_kept(now); short = f"; fal's prepaid money carries no more, {f'the other {most - n} come back by themselves' if most - n > 1 else 'the other one comes back by itself'} after a recharge" if n < most else ""
    hand = sum(1 for r in store().rows("Specials") if by_hand(r) and str(r.get("ts") or "").startswith(now.strftime("%Y-%m")))
    return f"Long films this month: {long_videos_this_month(now)} made{f' and {hand} put up by hand' if hand else ''}, {n} still to come{short}; {left}."

def long_keep_inr(n):
    """What `n` long films still to come keep: their price each, and what their machine costs in rupees."""
    if n <= 0: return 0.0
    extra = 0.0
    if long_first():
        from whatifs import paintalive as PA
        try: extra = PA.month_inr(n)
        except Exception as e: log(f"what the machine costs the films still to come was not read: {str(e)[:100]}", "WARN")
    price = long_price(); paid = sum(min(price, _had_of(i)) for i in _line_ids()[:max(0, n - bool(_begun_fid()))])      # what a film of the line has paid is not kept for it a second time
    return n * price + extra - paid - stories_off_inr(n)

def long_price(margin=False):
    """What one of long_kept's long films costs (long films first: COMIC_KEEP_INR, what the last ones really cost, never above COMIC_FILM_MAX_INR, its own stop): while the stories run the most a set's film may cost (its own stop, so no margin on top), else the old long video's estimate, with the safety margin when it is asked for."""
    from whatifs import storyshort as STY
    if long_first():
        kept = _kept_inr("COMIC_KEEP_INR", min(road("comicfilm").cap_inr(), _usual_flow_inr()))      # until three have ended: what such a film usually costs, not the stop, which would lock the month and leave no Short
        try:                                            # the month keeps a film at the one list's most, never above what is kept for it
            from whatifs import costguard as CG, kit3d as KT
            return min(kept, round(sum(x["inr"] for x in CG.paid_steps("long", most=True, kit=KT.on())), 2))
        except Exception as e:
            log(f"what one long film may cost was not read from the one list ({str(e)[:100]}): the kept figure stands", "WARN"); return kept
    return S("SET_COST_MAX_INR", float) if STY.on() else full_episode_inr() * (S("BUDGET_SAFETY_MARGIN", float) if margin else 1.0)

# ---------------------------------------------------------------- 26 Dec 2026: WHAT IS KEPT FOLLOWS WHAT A FILM REALLY COSTS (rulings 4 and 8). No stop moves: the keeps are only what the month's sums count
REDRAWN = "story_scene_of"      # the maker of a Short out of a long film's scene marks the Short's row (its `turns` cell: shown.scene_mark reads it), or its story's json on tab Stories

def _kept_inr(cell, stop):
    """What a keep cell says, never above the stop; the stop itself where it says nothing."""
    try: k = float(S(cell) or 0)
    except (TypeError, ValueError): k = 0.0
    return min(k, stop) if k > 0 else stop

def redrawn_shorts():
    """The rows of the Shorts that are a long film's scene drawn again (REDRAWN)."""
    from whatifs import shorts2 as SH, storyshort as STY, shown as SHOWN
    marked = set()
    for r in STY.rows():
        try:
            if json.loads(r.get("json") or "{}").get(REDRAWN): marked.add(str(r.get("short_id") or ""))
        except (ValueError, AttributeError): pass
    return [r for r in SH._rows() if SHOWN.scene_mark(r)[0] or str(r.get("id") or "") in marked]

def short_redrawn():
    """Does the month's plan count a Short as a scene drawn again? Long films first, and either the scene road is the only one that can make a Short (SCENE_ON, no 3D story: the price is right
    from the first day, before one is made) or one such Short is there. Else every Short keeps today's price."""
    return long_first() and ((S("SCENE_ON", bool) and not S("STORY_3D_ON", bool)) or bool(redrawn_shorts()))

def _short_stop():
    """The most one Short may cost: STORY_FILM_MAX_INR; 0 there switches that stop off, and a keep still never passes the figure the cell came with."""
    most = S("STORY_FILM_MAX_INR", float); return most if most > 0 else float(DEFAULTS["STORY_FILM_MAX_INR"][0])

def redrawn_inr():
    """What the plan counts for one redrawn Short (SHORT_KEEP_INR), never above the Short's stop. The stop itself is not touched."""
    return _kept_inr("SHORT_KEEP_INR", _short_stop())

def films_bare_inr():
    """What the last three finished films cost without what is planned beside a film or gives way in it (the machine, every bought clip, the stronger director, its own music): the dearest,
    with no tenth on top. None until three have ended. It is what a film asks of its own stop (paintalive.bare_film_inr): it rises when a film costs more and only then."""
    if costs_unread(): return None
    CF = road("comicfilm")
    gave = {str(d.get("id")): float(d.get("director_more") or 0) + float((d.get("music") or {}).get("usd") or 0) * S("USD_INR", float) + float((d.get("music") or {}).get("ask_inr") or 0) for _r, d in (CF.papers() if CF else ())}
    apart = {}
    for x in store().rows("Cost_Log"):
        item = str(x.get("item") or "")
        if (item in ("rented_machine", "hero_clip") or item.startswith("clip_")) and x.get("basis") != "summary":
            fid = str(x.get("episode_id") or "").split("|")[0]; apart[fid] = apart.get(fid, 0.0) + float(x.get("inr") or 0)
    got = []
    for r in sorted((r for r in of_this_drawer(store().rows("Specials")) if r.get("kind") == "setfilm" and r.get("format") == "comic" and r.get("id")), key=lambda r: str(r.get("ts") or ""), reverse=True):
        fid = str(r["id"]); cost = _paid_for({fid}) - apart.get(fid, 0.0) - gave.get(fid, 0.0)
        if cost > 0: got.append(cost)
        if len(got) == 3: return max(got)
    return None

def keeps_write():
    """THE ONE WRITER of the two keeps; the daily money step calls it (costguard.spend_monitor). A long film still owed keeps the dearest of the last three finished ones and a tenth, never above COMIC_FILM_MAX_INR; fewer than three: empty = that stop.
    A redrawn Short: the dearest of the last five and a tenth, never above STORY_FILM_MAX_INR; none yet: the cell stays. A film's cost is every row of Cost_Log with its id. Nothing is written while a cost cannot be read.
    Returns the cells written."""
    if costs_unread(): return {}
    from whatifs import shorts2 as SH
    # the machine's rupees and the clips bought beside a film's price are planned on their own lines (long_keep_inr, paintalive): a keep holds neither,
    # nor what gives way inside a film before it could cost one (flowplan.carries): the stronger director's extra and its made music
    beside = {}
    CF = road("comicfilm")
    for _r, d in (CF.papers() if CF else ()):
        beside[str(d.get("id"))] = float(d.get("beside_inr") or 0) + float(d.get("director_more") or 0) + float((d.get("music") or {}).get("usd") or 0) * S("USD_INR", float) + float((d.get("music") or {}).get("ask_inr") or 0)
    machine = lambda i: sum(float(r.get("inr") or 0) for r in store().rows("Cost_Log") if r.get("item") == "rented_machine" and str(r.get("episode_id") or "").split("|")[0] == i and r.get("basis") != "summary")
    def dearest(rows, n):
        got = []
        for r in sorted(rows, key=lambda r: str(r.get("ts") or ""), reverse=True):
            cost = max(0.0, _paid_for({str(r["id"])}) - beside.get(str(r["id"]), 0.0) - machine(str(r["id"]))) if r.get("id") else 0.0
            if cost > 0: got.append(cost)
            if len(got) == n: break
        return got
    keep = lambda got, stop: str(round(min(max(got) * 1.1, stop), 2))
    films = dearest([r for r in of_this_drawer(store().rows("Specials")) if r.get("kind") == "setfilm" and r.get("format") == "comic"], 3)
    shorts = dearest([r for r in redrawn_shorts() if SH._made(r)], 5)
    want = {"COMIC_KEEP_INR": keep(films, road("comicfilm").cap_inr()) if len(films) == 3 else ""}
    if shorts: want["SHORT_KEEP_INR"] = keep(shorts, _short_stop())
    moved = {k: v for k, v in want.items() if str(S(k) or "") != v}
    for k, v in moved.items(): set_setting(k, v)
    return moved

def long_shut_note(now=None):
    """P1: the tick writes the month in which long videos were last shut (LONG_SHUT_MONTH), once a month; a read never writes."""
    mk = (now or now_utc()).strftime("%Y-%m")
    if _long_shut() and str(S("LONG_SHUT_MONTH") or "").strip() != mk: set_setting("LONG_SHUT_MONTH", mk)

def slots(now=None, left=False):
    """v12 V4: how many publishing days (publish_days()) the calendar month has, on the US Eastern clock as episodes_left_this_month reads it -
    all of them, or (left=True) those from today on (0 after the month's last)."""
    from zoneinfo import ZoneInfo
    days = [d.strip()[:3] for d in str(publish_days() or "").split(",")]
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    today = (now or now_utc()).astimezone(ZoneInfo("America/New_York")).date(); d = today if left else today.replace(day=1); n = 0
    while d.month == today.month:
        if names[d.weekday()] in days: n += 1
        d += dt.timedelta(days=1)
    return n

def month_fit(n_long, n_short, extra_inr=0.0, now=None):
    """v12 V4: split()'s own arithmetic for OTHER counts - does a month of n_long long videos and n_short Shorts (plus extra_inr) fit the money left
    for production? It reads the Sheet and the clock. The long video is priced as split prices the NEXT one (no kind)."""
    import calendar
    from whatifs import shorts2 as SH
    now = now or now_utc(); days = calendar.monthrange(now.year, now.month)[1]; left_days = days - now.day + 1
    long = long_price(True)
    long_left = long_kept(now, max(0, min(episodes_left_this_month(now), int(n_long) - long_videos_this_month(now))), pace=False)
    short_left = max(0, int(n_short) - SH.made_this_month(now)); one = short_inr()
    reserve = max(0.0, S("MONTH_RESERVE_INR", float)) * left_days / days
    need = long_left * long + short_left * one + reserve + float(extra_inr or 0.0); room = production_room_inr()
    if S("CREDIT_AHEAD_ON", bool):           # PR11 G0b (ships OFF): the cover the open credit line will still pay; OFF = list prices, as before
        from whatifs.org import finance as FIN; need -= FIN.ahead(now, long_left, short_left)
    return {"room_inr": round(room, 0), "long_inr": round(long, 1), "short_inr": round(one, 1), "reserve_inr": round(reserve, 0), "need_inr": round(need, 0),
            "free_inr": round(room - need, 0), "fits": need <= room, "long_left": long_left, "short_left": short_left}

# v8.2 budget tiers. Code sets the numbers; Claude and Gemini are briefed with them and write/plan inside them. The floor is never cut:
# 8:25 minimum (the 8:10 mid-roll line plus margin), 3 Kling clips, both roles, captions, full QC. Order of trimming: living stills, stills, runtime.
TIERS = (("full", 600, 52, 8), ("lean", 600, 48, 4), ("slim", 570, 44, 0), ("floor", 505, 40, 0))     # name, runtime cap (s), new stills, living stills

def tier_saving(tier, full=TIERS[0], living_s=None, floor_s=None):
    """Rupees a tier saves against the full tier (living stills, stills, a small share of the AI-writing cost for the shorter script). v12 V2d-b:
    with the motion ladder (`living_s` = the living seconds the full tier buys) a smaller tier keeps the FLOOR's living seconds and saves the rest -
    never more: a long video under the floor of moving pictures is not made."""
    u = S("USD_INR", float)
    from whatifs import media as MD                          # v12 V2d: a still at the price the code really pays (megapixels rounded up), as the cost lines count it
    if living_s is not None:
        from whatifs import clips as CL
        lv = 0.0 if tier[0] == full[0] else max(0.0, float(living_s) - float(floor_s or 0)) * living_usd_s()
    else: lv = (full[3] - tier[3]) * S("PRICE_LIVING_USD", float)
    return (u * ((full[2] - tier[2]) * MD.still_usd(S("STILL_W", int), S("STILL_H", int)) + lv)
            + S("LLM_EST_INR", float) * 0.15 * (full[1] - tier[1]) / max(1, full[1]))

def plan_for_episode(est_full_inr, eps_left, living_s=None, floor_s=None):
    """Pick the budget tier for ONE episode (see TIERS) and keep the configured minimum Kling clips in every tier.

    Returns tier, runtime_cap (seconds), stills, living, kling, hold, reason. The cap is a planning guard, not a provider-side spending lock;
    the estimate includes the AI-writing and table-read allowances but real usage can differ (see Cost_Log). Nothing below the floor tier is ever
    produced: if even the floor does not fit the rest of the month, hold=True and the caller must not start any paid work.
    """
    if S("VISUALS_PROTECTED", bool):     # v8.11: a higher AI estimate never trims pictures or clips (real spend in `rem` still counts in full)
        est_full_inr -= max(0.0, S("LLM_EST_INR", float) + S("THINK_EST_INR", float) + S("ROOM_EXTRA_EST_INR", float) - S("AI_TIER_BASE_INR", float))
    rem = production_room_inr()          # v8.7: inside the cap, minus the maintenance reserve
    per = rem / max(1, eps_left)
    minimum_kling = max(0, S("KLING_MIN_CLIPS", int))
    requested_kling = max(minimum_kling, S("KLING_CLIPS", int))
    margin = S("BUDGET_SAFETY_MARGIN", float)
    cap_run = min(S("RUNTIME_MAX_SEC", int), TIERS[0][1]); run_min = max(S("RUNTIME_MIN_SEC", int) + 15, TIERS[-1][1])
    p = {"kling": requested_kling, "opus": True, "hold": False, "tier": "full", "reason": "full"}
    chosen = None
    for t in TIERS:                                    # richest tier that fits this video's fair share of the month
        cost = est_full_inr - tier_saving(t, living_s=living_s, floor_s=floor_s)
        if cost <= per and cost * margin <= rem: chosen = t; break
    if chosen is None:                                 # nothing fits the fair share: take the floor if the whole remaining month can still pay for it (the share is only a guide)
        floor_cost = est_full_inr - tier_saving(TIERS[-1], living_s=living_s, floor_s=floor_s)
        if floor_cost * margin <= rem: chosen = TIERS[-1]
        else:
            p.update(hold=True, tier="hold", living=0, stills=TIERS[-1][2], runtime_cap=TIERS[-1][1],
                     reason=f"budget hold: about Rs {rem:.0f} left this month, the cheapest complete episode needs about Rs {floor_cost * margin:.0f}")
            return p
    if living_s is not None:                           # v12 V2d-b: the living tier in SECONDS - the full tier buys what the month's money gave this video, every smaller tier the floor
        from whatifs import clips as CL
        ls = int(living_s if chosen[0] == TIERS[0][0] else min(int(living_s), int(floor_s or 0)))
        p.update(living_s=ls, living=ls // max(1, int(CL.SCENE_S)))
    p.update(tier=chosen[0], runtime_cap=max(run_min, min(chosen[1], cap_run)), stills=chosen[2], living=p["living"] if living_s is not None else min(chosen[3], S("LIVING_STILLS", int)),
             reason="full" if chosen[0] == "full" else f"budget tier '{chosen[0]}': runtime up to {chosen[1] // 60}:{chosen[1] % 60:02d}, {chosen[2]} new stills, "
                    + (f"{p.get('living_s')} living seconds (the floor)" if living_s is not None else f"{chosen[3]} living stills") + f", {requested_kling} Kling clips kept")
    return p

def fund_told(cell):
    """REVIEW1 A2 (FACE2 F13): his Sheet holds the funded cell with an amount above 0 (his own number, or one his "I have recharged" wrote). Absent,
    empty or 0: not told - S() would read core.DEFAULTS (10 and 25 USD), an amount nobody loaded."""
    return any(r.get("key") == cell and str(r.get("value") or "").strip() for r in store().rows("Settings")) and S(cell, float) > 0

def free_credit_apart():
    """C11: was the recharge that ANTHROPIC_FUNDED_USD holds told since 24 Dec 2026, when a recharge began to be written without what the free lines paid (dash.funded: ANTHROPIC_FUNDED_AT = its hour|the cell)?
    An older one, or a figure typed by hand, was written with it and keeps its old reckoning."""
    try: return float(str(S("ANTHROPIC_FUNDED_AT") or "").partition("|")[2]) == S("ANTHROPIC_FUNDED_USD", float)
    except ValueError: return False

def claude_credit_paid_usd(now=None):
    """C11 (24 Dec 2026): the dollars of Claude's bills the free credit lines paid, at most each line's own amount: they never came out of what he bought (as finance.google_credit_paid_usd for Google)."""
    from whatifs.org import finance as FIN
    if not FIN.on(): return 0.0
    L, spent, _before = FIN._spend(now or now_utc()); return sum(min(s, l["amount_inr"]) for l, s in zip(L, spent)) / (S("USD_INR", float) or 117.0)

def _balance(provider):
    """USD left with the provider: his recorded recharges minus its Cost_Log spending (plus the open Claude credit line). REVIEW1 A2: None when no
    recharge is told (`fund_told`) and no line is open - never a balance built from a shipped default; the provider's own page is then the word."""
    cell = "FAL_FUNDED_USD" if provider == "fal" else "ANTHROPIC_FUNDED_USD"
    bal = S(cell, float) - lifetime_spend_usd(provider) if fund_told(cell) else None
    if provider == "anthropic":                                                               # v12 V4: the router knows the Claude credit while its lane is open
        from whatifs.org import finance as FIN
        c = FIN.lane()
        if bal is not None and free_credit_apart(): bal += claude_credit_paid_usd()      # C11: a recharge made while the free line pays is not used up by it
        if c: bal = (bal or 0.0) + c["left_inr"] / (S("USD_INR", float) or 117.0)
    return bal
TRIAL_MOST_INR = 594.0         # his word, item 1057 (22 Dec 2026): the one trial Short costs at most this, all sellers together
STORY_TRIAL_MOST_INR = 600.0   # his word, item 1274 (24 Dec 2026), for the story road's one trial (the shoe story, made and not posted): "Yes, up to Rs 600". 0 = the line above stands and every Short of the launch slate counts into it
TRIAL_END_INR = 5.0            # no call starts in the last rupees: one look of the film judge is about Rs 4
TRIAL_ORDER_INR = 21.0         # the dearest single order to a maker: a 5 s clip at its bound
TRIAL_AFTER = ("look", "stranger", "short_localize", "film_judge", "story_view", "film_marks", "four_frames", "cover", "leave_look", "blunt_question")      # costguard's lines that are paid once the film exists: the makers never use their money, so the film is always judged
_TRIAL = {}                    # the stop of the one film this job makes: a trial's, or since 24 Dec 2026 every story's own ("film": its ceiling, "past": what its earlier tries cost, "mine": what this job paid for it, film_starts); {"from": the month's spend when the trial began, "after": what TRIAL_AFTER may cost, "fits": its clips were counted} - the trial's own job only

_FILM_LOCK = threading.Lock()

def _story_trial():
    if STORY_TRIAL_MOST_INR <= 0: return False
    from whatifs import storyshort as STY
    return STY.on()
def trial_most(): return _TRIAL.get("most") or (STORY_TRIAL_MOST_INR if _story_trial() else TRIAL_MOST_INR)
def trial_row(r, own=False):
    """Does this row of Specials belong to the trial? Every Short of the launch slate and every story; with a figure of the story road's own, stories alone. own = the trial of a film the pipeline
    invented itself: only a story that is not on the desk's list (storyshort.own_story); of a story of that list that was named for it (storyshort.listed) every film, and no other story's."""
    if own: from whatifs import storyshort as STY; it = STY.listed(); return r.get("slate") == STY.MARK + it if it else STY.own_story(r.get("slate"))
    s = str(r.get("slate") or "").strip(); return s.startswith("story:") if _story_trial() else bool(s)

def trial_starts(own=0.0):
    """THE TRIAL SHORT's own stop (called by its run in shorts2, before its first paid call): from here every paid door of this job is shut once the trial
    has used trial_most() less TRIAL_END_INR - and the makers' door (pictures, clips, voice, sounds) sooner, by what the looks at the finished film may cost.
    What an earlier, broken trial cost counts too: the Cost_Log rows of the launch slate's Shorts. own = the rupees he said for the one film the pipeline invents itself: its own stop, its own tries."""
    st = store(); ids = {str(r.get("id")) for r in st.rows("Specials") if trial_row(r, bool(own))}
    past = sum(float(r.get("inr") or 0) for r in cost_rows(store().rows("Cost_Log")) if r.get("basis") != "summary" and _film_of(r) in ids)
    after = _after_inr(); _TRIAL.clear(); _TRIAL.update({"from": month_spend() - past, "after": after, **({"most": min(float(own), STORY_TRIAL_MOST_INR)} if own else {})})
    return trial_left_inr(making=True)

def _film_of(r): return str(r.get("episode_id")).split("|")[0]      # a Short's voice is booked as "<its id>|short"
def _paid_for(ids):
    from whatifs import outbook as OB
    rows = [r for r in cost_rows(store().rows("Cost_Log")) if r.get("basis") != "summary" and _film_of(r) in ids] if ids else []
    return sum(float(r.get("inr") or 0) for r in rows) + (OB.unbooked_inr(ids, {r.get("cid") for r in rows}) if ids else 0.0)

def _film_tap(inr, *_a):
    with _FILM_LOCK:
        if "film" in _TRIAL: _TRIAL["mine"] += float(inr or 0)

def film_starts(ids=()):
    """ONE CEILING A FILM (24 Dec 2026, cell STORY_FILM_MAX_INR), by the trial's own stop: from here every paid door of this job is shut once the story has used it, and the makers' door sooner, by what the looks at the finished film may
    cost. Called when a story is begun and once more when it is known which one: ids = the tries of it before this job, whose cost counts too. What other jobs pay meanwhile does not count. A trial keeps the stop it has."""
    from whatifs import core
    most = S("STORY_FILM_MAX_INR", float)
    if most <= 0 or ("from" in _TRIAL and "film" not in _TRIAL): return
    if "film" not in _TRIAL: _TRIAL.clear(); _TRIAL.update({"from": 0.0, "film": most, "past": 0.0, "mine": 0.0, "ids": set(), "after": _after_inr()})
    if _film_tap not in core.COST_TAPS: core.COST_TAPS.append(_film_tap)
    new = {str(i) for i in ids} - _TRIAL["ids"]; _TRIAL["past"] += _paid_for(new); _TRIAL["ids"] |= new

def film_past(): return _TRIAL.get("past", 0.0)      # what the tries before this job cost the film

def film_over():
    """The film of this job is done with, made or not: its stop ends. A trial's stands until its job ends."""
    from whatifs import core, outbook as OB
    if "film" in _TRIAL: _TRIAL.clear()
    while _HOLDS: OB.back(_HOLDS.pop(), "over")
    if _film_tap in core.COST_TAPS: core.COST_TAPS.remove(_film_tap)

def film_most(): return _TRIAL["film"] if "film" in _TRIAL else trial_most()
def _whose(): return "this film" if "film" in _TRIAL else "the trial Short"

def trial_left_inr(making=False):
    """What the one film of this job may still spend (making: what a maker may still be paid): the trial, or a story under its ceiling (film_starts). None when no such stop stands."""
    if "from" not in _TRIAL: return None
    left = _TRIAL["film"] - TRIAL_END_INR - _TRIAL["past"] - _TRIAL["mine"] if "film" in _TRIAL else trial_most() - TRIAL_END_INR - (month_spend() - _TRIAL["from"])
    return round(left - (_TRIAL["after"] + (0.0 if _TRIAL.get("fits") else TRIAL_ORDER_INR) if making else 0.0), 2)

def trial_clips(n, inr, sounds=0.0):
    """How many of `n` clips at `inr` each the trial can still pay so that its film is judged inside TRIAL_MOST_INR, their own sounds counted. Outside a trial: all."""
    if trial_left_inr() is None: return n
    _TRIAL["fits"] = True; left = trial_left_inr(making=True) - sounds
    return max(0, min(n, int(left / inr + 1e-6))) if inr > 0 else n

def trial_clips_paid(): _TRIAL.pop("fits", None)      # the counted clips and their sounds are paid: from here a maker's order keeps TRIAL_ORDER_INR free again

def makers_shut():
    """The trial's makers' door: a picture, a clip, a voice, a sound is never paid with the money of the looks at the finished film. False outside a trial."""
    left = trial_left_inr(making=True)
    if left is None or left > 0: return False
    if not _TRIAL.get("told_makers"): _TRIAL["told_makers"] = True; log(f"{_whose()}: what is left of its Rs {film_most():.0f} is for the looks at its finished film; no new picture, clip or voice is ordered", "WARN")
    return True

class NoRoom(RuntimeError):
    """An order whose highest price does not fit any more: it was not sent, nothing is billed."""
_OUT = {"inr": 0.0}; _OUT_LOCK = threading.RLock()      # what the orders that are out now may cost at the most

def fits(inr):
    """THE ONE QUESTION BEFORE A PAID ORDER (24 Dec 2026): does its HIGHEST price still fit, with every order that is out counted at its own highest? Under the month's cap itself (the reserve below it is for exactly the
    last orders) and, for a trial or a film under its ceiling, under that figure. The doors above only ask whether anything is left; the last order could then cross the line."""
    left, film = remaining_inr(), trial_left_inr()
    return min(left, left if film is None else film + TRIAL_END_INR) - _OUT["inr"] >= float(inr or 0) - 0.005

@contextlib.contextmanager
def holding(inr, item="", provider="", ep=None, says=False, require_record=False):
    """One order goes out and holds its highest price until its answer is back; NoRoom when that does not fit. A named one (item) is written down before it leaves (outbook): it is counted although this machine dies, and near the
    month's end what the other jobs hold is read again once our own row stands, so two of them never both take the last rupees. says = its buyer says when the order leaves (outbook.sent): one that never left costs nothing when this machine dies."""
    from whatifs import outbook as OB
    inr = float(inr or 0); cid = ""
    with _OUT_LOCK:
        if not fits(inr): raise NoRoom(f"monthly budget cap reached for an order of up to Rs {inr:.0f}; it is not sent" if trial_left_inr() is None else f"{_whose()}'s Rs {film_most():.0f} or the monthly budget cap leave no room for an order of up to Rs {inr:.0f}; it is not sent")
        _OUT["inr"] += inr
    try:
        if item and (require_record or inr >= OB.FROM_INR):
            cid = OB.write(inr, item, provider, ep, OB.HELD if says else "out")
            if require_record and not cid: raise NoRoom("the order could not be reserved on the Sheet")
            if cid and not _still_fits(): OB.back(cid); cid = ""; raise NoRoom(f"another job took the last of the month's budget cap: an order of up to Rs {inr:.0f} is not sent")
        OB.now_is(cid, says); yield
    except Exception: OB.back(cid); raise      # answered, refused or cut off: its buyer books what it may cost. A job that is stopped here (no Exception) leaves its row: outbook.settle
    else: OB.back(cid)
    finally:
        OB.now_is("")
        with _OUT_LOCK: _OUT["inr"] = max(0.0, _OUT["inr"] - inr)

def _still_fits():
    """Asked with our own order counted already: near the month's end the books and what other jobs hold are read afresh."""
    from whatifs import core, outbook as OB
    if remaining_inr() >= OB.NEAR_INR: return True
    core.refresh_spend(); OB.others_inr(again=True); return remaining_inr() - _OUT["inr"] >= -0.005

def film_holds(ep, inr):
    """A film is begun: near the month's end what it may cost is held for it, so no other job's film or order takes it away half-way. False = another job was first; nothing is held then. Its hold ends in film_over."""
    from whatifs import core, outbook as OB
    cid = OB.write(inr, OB.FILM, "", ep)
    if not cid: return True
    if remaining_inr() < OB.NEAR_INR:
        core.refresh_spend(); OB.others_inr(again=True)
        if remaining_inr() < inr: OB.back(cid, "over"); OB.close(); return False
    _HOLDS.append(cid); return True

_HOLDS = []

def holding_usd(usd, item="", provider="", ep=None, says=False): return holding(float(usd or 0) * S("USD_INR", float), item, provider, ep, says)

def _after_inr():
    """What a film must keep for the looks at it once it is made: their counted price, and the difference to the dearest look, so the last one still fits."""
    from whatifs import costguard as CG, filmjudge as FJ
    return sum(float(x["inr"]) for x in CG.lines("short", fmt="D") if x["key"] in TRIAL_AFTER) + max(0.0, FJ.dearest_inr() - FJ._look_inr())

def monthly_cap_reached(maintenance=False):
    """Stop starting new paid generations once logged/active-session costs hit the monthly cap.
    maintenance=True (trend scout / policy watch / playbook research, learning, brief) may use the BUDGET_MAINT_RESERVE_INR kept INSIDE the cap (v8.7)."""
    left = trial_left_inr()
    if left is not None and left <= 0:
        if not _TRIAL.get("told"): _TRIAL["told"] = True; log(f"{_whose()} has used its Rs {film_most():.0f}: no new paid call is started", "WARN")
        return True
    return (remaining_inr() if maintenance else production_room_inr()) <= 0      # v8.7: maintenance may use the reserve, never more than the cap itself

def premium_images():
    """Premium (key-art) images per long video: the thumbnail, + the B thumbnail of the packaging rescue (v12 V2c-b2b: no reel covers - a long video makes no cut-down reels)."""
    return 1 + (1 if S("PKG_RESCUE_ON", bool) else 0)

def long_kind():
    """Which long video the NEXT one is, for the estimate: 'ladder' = a promoted Short waits for it and it will open on that Short's footage (one
    scene and one start picture fewer; its hook lab a ceiling, run only when the Short's hook has no question and no 'you'); else 'long' (an override, or the ladder off: it opens on its own pictures)."""
    try:
        from whatifs import ladder as LAD, opening as OP
        return "ladder" if (LAD.on() and OP.on() and LAD.waiting() and not str(S("OWNER_NEXT_PREMISE") or "").strip()) else "long"
    except Exception: return "long"

def min_episode_cost_inr():
    """Cheapest honest cost of ONE episode with the minimum animated scenes (used before an episode row is even created). v12 V2d: the lines of
    the one cost model (costguard.lines)."""
    from whatifs import costguard as CG
    return CG.total(CG.lines(long_kind(), kling=S("KLING_MIN_CLIPS", int), stills=S("STILLS_MIN", int), living=0))

OPENING_EST_S = 12            # the seconds of its Short's footage a long video about a promoted Short is COUNTED to show before it exists (the first whole runs showed 12.9 to 16.5: counted low, so the floor is met by what is bought)

def living_usd_s():
    """USD for one second of a still brought to life (0 with the motion ladder off)."""
    from whatifs import clips as CL
    r = CL.living(); return float(CL.usd_s(r)) if r else 0.0

def moving_floor(kind=None, runtime=None):
    """THE FLOOR of one long video (v12 V2d-b), before anything is spent: of `runtime` seconds at least MOVING_SHARE_MIN_LONG percent are moving pictures
    made by a model - its Short's footage (kind 'ladder': counted at OPENING_EST_S), its animated scenes and its LIVING stills. Returns {on, floor_s,
    target_s, own_s (footage + scenes), living_s (the floor's living seconds), living_target_s, inr_s}. Every estimate of a long video counts the
    floor's living seconds (costguard.lines); it never asks the month's split, so the split can ask it."""
    import math
    from whatifs import clips as CL
    kind = kind or long_kind(); run = float(runtime or S("RUNTIME_MAX_SEC", float)); usd = living_usd_s()
    k = max(0, S("KLING_CLIPS", int) - (1 if kind == "ladder" else 0)); own = k * CL.SCENE_S + (OPENING_EST_S if kind == "ladder" else 0)
    lo = max(0.0, S("MOVING_SHARE_MIN_LONG", float)); hi = max(lo, S("MOVING_SHARE_LONG", float))
    out = {"on": usd > 0, "kind": kind, "runtime_s": run, "own_s": own, "floor_pct": lo, "target_pct": hi, "floor_s": math.ceil(lo / 100 * run), "target_s": math.ceil(hi / 100 * run)}
    if usd <= 0: return dict(out, living_s=0, living_target_s=0, inr_s=0.0)
    lf = max(0, out["floor_s"] - own)
    return dict(out, living_s=lf, living_target_s=max(lf, out["target_s"] - own), inr_s=round(usd * (S("USD_INR", float) or 117.0), 4))

def moving_plan(kind=None, runtime=None, mine=False, now=None, ep=None):
    """THE MOVING SECONDS THIS LONG VIDEO GETS (v12 V2d-b): the floor, plus what the month's split leaves free (`split()["free_inr"]`: after the long
    videos still to come at their floor, the Shorts still to make and the reserve), shared by the long videos still to make, up to the target
    MOVING_SHARE_LONG. `mine` = the video being planned already has its row on tab Episodes, so the split no longer counts it among those to
    come: its own floor cost is taken from what is free first. Returns moving_floor's fields with living_s = what this video buys, bought_pct
    (the share its plan reaches) and free_inr. v12 V4c (P-E): ep = this video's id - with `mine` its OWN estimate is taken (the drawn line
    follows its arm)."""
    mf = moving_floor(kind, runtime)
    if not mf["on"]: return dict(mf, bought_pct=0.0, free_inr=0.0)
    m = S("BUDGET_SAFETY_MARGIN", float); sp = split(now); n = sp["long_left"] + (1 if mine else 0)
    free = float(sp["free_inr"]) - (full_episode_inr(kind=mf["kind"], ep=(ep if mine else None)) * m if mine else 0.0)      # v12 V4c (P-E): the video's OWN estimate - its drawn line at the bound in the arm, none outside it
    extra = max(0, int(free // (n * m * mf["inr_s"]))) if n > 0 else 0
    ls = min(mf["living_target_s"], mf["living_s"] + extra)
    return dict(mf, living_floor_s=mf["living_s"], living_s=ls, bought_pct=round(100.0 * (mf["own_s"] + ls) / max(1.0, mf["runtime_s"]), 1), free_inr=round(free, 0))

def palace_prompt_inr():
    """v12 B6a: the Palace playbook inside the creative model prompts (about 2,000 input tokens at the end of about 15 creative calls, outside the cached layers, plus the citations)."""
    if not (S("ORG_PROMPT_INJECT", bool) and S("ORG_ON", bool) and S("PALACE_ON", bool)): return 0.0
    return S("PALACE_PROMPT_EST_INR", float) + (S("CORE_PIN_EST_INR", float) if S("CORE_PIN_ON", bool) else 0.0)       # v12 V4c step 6: up to 1,200 more input tokens, the pinned core, at the Opus input cell

def full_episode_inr(kling=None, kind=None, ep=None):
    """Honest cost of one FULL-tier long video at the current settings. v12 V2d: the sum of the lines of the one cost model (costguard.lines) -
    every paid second and call; kind None = the next long video's own kind (long_kind). v12 V4c (P-E): ep = a named video - its drawn line
    follows its arm; None = the share's expected value (the split, month_fit, headroom and every caller of today)."""
    from whatifs import costguard as CG, scenes as SCN
    return CG.total(CG.lines(kind or long_kind(), kling=kling, drawn=(SCN.arm(ep) if ep else None)))

def short_inr():
    """What one Short costs as the month's plan counts it: the estimate of each Short format, weighted by the formats' shares."""
    from whatifs import costguard as CG, formats as FMT
    if short_redrawn(): return CG.total(CG.lines("redrawn"))      # ruling 8 (26 Dec): a long film's scene drawn again has its own price line
    sh = FMT.plan_shares(); tot = sum(sh.values()) or 1                # PART B C, rule h10: a whole story is counted as the month carries it (formats.whole_carried)
    return sum(CG.total(CG.lines("short", fmt=f)) * w for f, w in sh.items() if w) / tot

def _org_caps_inr():
    """The monthly caps of the wired departments that think for money (their whole caps: the month's plan is made before anything is spent)."""
    if budget_mode() == "runway": return 0.0
    try:
        from whatifs.org import runner as ORG, registry as REG
        if not ORG.on(): return 0.0
        caps = REG.caps(); res = S("RESEARCH_ON", bool)
        held = {d: float(caps[d]) for d in caps if _holds(REG, d) and (res or d not in ("D2", "D3")) and not (long_first() and REG.rests(d))}
        return float(sum(org_held(held).values()))
    except Exception: return 0.0

def month_room_inr():
    """What a whole month has for production BEFORE anything is spent: the cap less the breakout fund (it has its own use), the maintenance
    reserve, the owner's earmarks and the organisation's thinking caps - and (the tools join part B, h8) while the push runs, its winner part
    (PUSH_MONEY 'winner': only a winner's daily Shorts spend it, never production)."""
    run = budget_mode() == "runway"
    try:
        from whatifs import push as PU
        win = PU.winner_part()
    except Exception as e: log(f"push: its winner part could not be read ({str(e)[:100]})", "WARN"); win = 0.0
    return (cap_inr() - breakout_fund_inr() - maint_inr() - (0.0 if run else earmark_inr())
            - (0.0 if run or not S("SPECIALS_ON", bool) else specials_inr()) - _org_caps_inr() - win)

def plan_parts():
    """THE LINE TAKEN APART (v12 V2d; the tools join part B): the month's whole plan as the line prices it - room (month_room_inr), the reserve
    (MONTH_RESERVE_INR), a long video's lines that are not hero seconds (`long_other`, with the safety margin `m` on each of `n_long`) and its hero
    seconds (`long_s`), a Short's (`short_other`, `short_s`: the formats' shares weighted) for `n_short` Shorts, the month's hero seconds (`secs`), the
    rupees `left` for them and the `line` (USD a hero second). Priced with what yields this month (yields(); inside `assume`: as assumed)."""
    from whatifs import costguard as CG, formats as FMT
    u = S("USD_INR", float) or 117.0; m = S("BUDGET_SAFETY_MARGIN", float); n_long = max_long_videos(); lf = long_first(); n_short = shorts_plan() if S("SHORTS_TRACK_ON", bool) else 0
    if n_short and not lf:
        try: n_short = push_shorts(n_short)                        # the tools join part B (h8, the push): while the push runs, the Shorts its rate can still make
        except Exception as e: log(f"push: its count of Shorts could not be read ({str(e)[:100]}) - the plan's count as before", "WARN")
    from whatifs import realbill as RB
    def split_of(L):                                              # v12 V2d-b: the living seconds of the floor are seconds of the same market - the line must pay them too
        hero = [l for l in L if l["key"] == "hero_clips" or (l["key"] == "living_clips" and l.get("unit") == "s")]
        real = [dict(l, inr=RB.scale(l["inr"], l)) for l in L]      # 29 Dec 2026: the sellers' real bills, forecast only
        return (CG.total(real) - sum(RB.scale(l["inr"], l) for l in hero)), float(sum(l["n"] for l in hero))
    from whatifs.org import finance as FIN
    LL = [] if lf else CG.lines("long"); lo, ls = (long_price() * RB.ratio(lambda: CG.paid_steps("long")), 0.0) if lf else split_of(LL); ml = 1.0 if lf else m; sh = FMT.plan_shares(); tot = sum(sh.values()) or 1; so = ss = gs = 0.0      # PART B C, rule h10: a whole story counts as the month carries it
    for f, w in sh.items():
        SL = CG.lines("short", fmt=f); o, s_ = split_of(SL); so += o * w / tot; ss += s_ * w / tot; gs += FIN.google_line_inr(SL) * w / tot
    if short_redrawn(): so, ss, gs = short_inr() * RB.ratio(lambda: CG.lines("redrawn")), 0.0, 0.0      # no bought second, no line of Google's
    gcr = min(FIN.google_credit_inr(), n_long * FIN.google_line_inr(LL) + n_short * gs)      # ruling 9: his Google credit pays Google's own lines - the month's room for the rest grows by it
    room = month_room_inr() + gcr; res = max(0.0, S("MONTH_RESERVE_INR", float))
    secs = n_long * ls * ml + n_short * ss; left = room - res - n_long * lo * ml - n_short * so
    return {"u": u, "m": m, "n_long": n_long, "n_short": n_short, "room": room, "reserve": res, "long_other": lo, "long_s": ls, "short_other": so, "short_s": ss,
            "secs": secs, "left": left, "line": (max(0.0, left / secs / u) if secs > 0 else 0.0), "google_inr": round(gcr, 2)}

def google_parts():
    """Ruling 9: (a Short's on the formats' plan shares, a long video's) rupees of the lines billed wholly by Google (finance.google_line_inr)."""
    from whatifs import costguard as CG, formats as FMT
    from whatifs.org import finance as FIN
    sh = FMT.plan_shares(); tot = sum(sh.values()) or 1
    return sum(FIN.google_line_inr(CG.lines("short", fmt=f)) * w / tot for f, w in sh.items()), _long_google()

def _long_google():
    """The Google rupees of one long film: the old long video's, or while the stories run the pictures a set's film buys (setplan.RECIPE)."""
    from whatifs import costguard as CG, looks as LK, setplan as SPL, storyrun as STR, storyshort as STY
    from whatifs.org import finance as FIN
    if long_first(): return _film_google()
    return SPL.RECIPE[0] * (1 + STR.AGAIN) * LK.plan_usd() * S("USD_INR", float) if STY.on() else FIN.google_line_inr(CG.lines("long"))

def _film_google():
    """The rupees of one painted, moving long film that Google surely bills: its bought great scenes and the pictures of its loud covers while Google is their maker, its own music, the looks at its clips and at the
    finished film where a Google model gives them, at half price where the looks are asked so. A lower bound: what is not read is left out. Any other long film: 0, as before."""
    import math
    from whatifs import comicfilm as CF, costguard as CG, flowplan as FP, loudcover as LC, models as M, movers as MV, paintalive as PA, samplekinds as SK
    if not (FP.on() and S("PAINTED_ON", bool)): return 0.0
    try:
        k = PA.great_most(); long = min(3, k); ours = lambda secs: SK.KINDS[PA.sold(secs)]["provider"] == "google"
        great = FP.greats_inr(k, long) if k and not MV.great_named() and ours(FP.BEST_S) and ours(FP.LONG_BEST) else 0.0
        sec = float(CF.ORDER_S[1]); looks = PA.looks_inr(math.ceil(FP.scenes_n(sec) / PA.LOT), True, True) + CF.look_inr(sec) + CF.door_inr(sec) if str(M.VISION_ROLES[0]).startswith("gem") else 0.0
        by = {x["key"]: float(x["usual_inr"]) for x in CG.paid_steps("long")}; google = lambda kind: SK.KINDS[kind]["provider"] == "google"
        made = (by.get("film_music", 0.0) if google("music_made") else 0.0) + (LC.FIRST * CF.picture_inr() if "loud_covers" in by and google(CF.SELLER) else 0.0)
        return round(great + made + looks * (M.FLEX_DISCOUNT if S("FLEX_LOOKS_ON", bool) else 1.0), 2)
    except Exception as e: log(f"what Google bills of a long film was not read ({str(e)[:100]}): none of its credit is counted ahead", "WARN"); return 0.0

def google_room_inr(now=None, n=0):
    """What his proven Google credit still pays of n long films to come: what is left of it this month, never more than Google's own bill for them. 0 until the month's proof stands (finance.google_credit_inr), so the
    plan rises by itself on the day it does and falls back with the next month until that one's proof."""
    from whatifs.org import finance as FIN
    if n <= 0: return 0.0
    try: left = FIN.google_credit_inr(now) - FIN.google_cover(now); return round(min(left, n * _long_google()), 2) if left > 0 and long_first() else 0.0
    except Exception as e: log(f"the room of the Google credit was not read ({str(e)[:100]}): none is counted", "WARN"); return 0.0

def push_shorts(n_short, now=None):
    """The tools join part B (h8, THE PUSH): the month's count of Shorts the plan prices while the push runs - the Shorts made this month and what
    its rate (push.terms: PUSH_SHORTS_PER_WEEK) can make in the days left, at most the month's count the cadence follows, never under the plan's
    own count. Push off: `n_short` as given."""
    import calendar, math
    from whatifs import push as PU
    now = now or now_utc()
    if not PU.on(now): return n_short
    w, pm, _gap = PU.terms(now, max(1, S("SHORTS_PER_WEEK", int)), n_short)
    from whatifs import shorts2 as SH
    mk = now.strftime("%Y-%m")
    made = sum(1 for r in SH._rows() if str(r.get("ts") or "").startswith(mk) and not SH._followup(r) and not (SH._unmade(r) or SH._kept(r)))
    days = calendar.monthrange(now.year, now.month)[1] - now.day + 1
    return max(n_short, min(pm, made + math.ceil(w * days / 7)))

def line_usd_s():
    """THE LINE (v12 V2d): the highest price, in USD for one second of hero clip, at which the month's whole plan still fits - the long videos
    with the safety margin, SHORTS_PER_MONTH Shorts, everything that is not a hero clip at its own price, and MONTH_RESERVE_INR kept free. The clip
    market picks the best-ranked model at or under it (whatifs/clips.py). It does not depend on the PRICE of the model in use.
    The tools join part B (h1, h2): priced at the month's REAL limit with what yields this month (yields(): never a video, a Short or a hero second)."""
    if _assumed() is not None: return plan_parts()["line"]
    return yields()["line"]

# ---------------------------------------------------------------- THE TOOLS JOIN, PART B (the money list): every new tool inside his ceiling
# h1 the plan is priced at the month's real limit; h2 what yields when a limit is too small, in this order - never a video, a Short or a hero
# second; h7 the sound line is the library's real need and comes after the hero; h8 the figures (his Rs 6,500 all-in: BUDGET_ALL_IN_INR less
# GitHub's most, GITHUB_MONTH_MOST_INR, for the cap cells); W5 the "budget reached" alarm carries the budget card's one tap.
YIELD_STEPS = (("sound_variety",), ("voice_long",), ("voice_short", "short_music"), ("clip_sound",))
YIELD_WORDS = {"sound_variety": "new pieces for the Shorts' sound library (the pieces it holds are used again)",
               "voice_long": "the new voice on the long videos (Google's voice speaks them)",
               "voice_short": "the new voice on the Shorts (Google's voice speaks them)",
               "short_music": "new music for the Shorts (the pieces on file still play)",
               "clip_sound": "real sound under the clips (the code-made sound plays)"}
_ASSUME = threading.local()
_YMEMO = {}
YIELD_MEMO_S = 5.0            # a reading of yields() is used again for at most this many seconds, and only while the Settings, the day, the key and the library are the same

class assume:
    """with governor.assume(off, variety_usd): the plan computed AS IF the tools in `off` yielded and the month's sound variety line were
    `variety_usd` USD (None = the library's real need, sound_plan) and a Short's hero clip seconds were `clip_s` (None = SHORT_CLIP_S_MAX) - the
    yields' own arithmetic, the bridge's and the figures (nothing yields: assume((), ...))."""
    def __init__(self, off=(), variety_usd=None, clip_s=None): self.v = (frozenset(off), variety_usd, clip_s)
    def __enter__(self): self.was = getattr(_ASSUME, "v", None); _ASSUME.v = self.v; return self
    def __exit__(self, *a): _ASSUME.v = self.was; return False

def _assumed(): return getattr(_ASSUME, "v", None)

def _sound_pieces():
    """h7: [(format, kind, bucket, usd, held)] - the pieces a Short of each format planned this month (a share above 0, a mood of its own) takes
    from the library: its music, the rise and the hit; their price and how many the library holds. THIRD PR T11 (the desk, 12 Dec 2026): its music
    at EVERY length the format's band reaches (formats.short_len; fal bills music by the started minute - a B Short of 50-64 s takes a 60 s or a
    120 s bed), so every bed a Short can need has its first piece and its variety in the plan; a format's length is never shortened for it."""
    from whatifs import eleven as EL, formats as FMT, shortab as AB, costguard as CG
    out = []
    for f, w in FMT.short_shares().items():
        if w <= 0 or f not in EL.MOOD: continue
        for kind, b in [("music", m) for m in EL.music_buckets(f, CG.short_shots(f)[3])] + [("rise", EL._bucket("rise", AB.RISE_S)), ("hit", EL._bucket("hit", AB.HIT_S))]:
            out.append((f, kind, b, EL._price(kind, b), len(EL._rows(kind, f, b))))
    return out

def _variety_bought_usd(now=None):
    """h7: USD of the VARIETY pieces (a 2nd or 3rd of one kind, format and length) the library bought this month (tab Sound_Library)."""
    from whatifs.core import safe_rows
    mk = (now or now_utc()).strftime("%Y-%m"); seen = {}; tot = 0.0
    for r in sorted(safe_rows("Sound_Library"), key=lambda r: str(r.get("ts") or "")):
        k = (r.get("kind"), r.get("mood"), str(r.get("bucket"))); seen[k] = seen.get(k, 0) + 1
        if seen[k] > 1 and str(r.get("ts") or "").startswith(mk):
            try: tot += float(r.get("usd") or 0)
            except (TypeError, ValueError): pass
    return round(tot, 4)

def sound_plan(now=None):
    """h7 THE SOUND LINE IS THE LIBRARY'S REAL NEED: {first_usd: the FIRST pieces of a kind the library lacks for a format planned this month -
    not variety: without one a Short has no bed, so it is bought when that format's first Short is made, through the money door, from the room
    MONTH_RESERVE_INR keeps free (never a line of the plan); variety_usd: the 2nd and 3rd pieces it still lacks; bought_usd: the variety bought this
    month; line_usd: the month's sound line = min(variety_usd + bought_usd, ELEVEN_SOUND_USD_MONTH)} - all 0 with the sound off; line 0 with the library full."""
    from whatifs import eleven as EL
    if not EL.sound_on(): return {"first_usd": 0.0, "variety_usd": 0.0, "bought_usd": 0.0, "line_usd": 0.0}
    v = max(1, S("ELEVEN_SOUND_VARIANTS", int)); first = var = 0.0
    for _f, _k, _b, usd, held in _sound_pieces():
        if held == 0: first += usd
        var += max(0, v - max(1, held)) * usd
    got = _variety_bought_usd(now)
    return {"first_usd": round(first, 4), "variety_usd": round(var, 4), "bought_usd": got, "line_usd": round(min(var + got, max(0.0, S("ELEVEN_SOUND_USD_MONTH", float))), 4)}

def _tools_live():
    """A new tool can cost this month: the new voice picked (with fal's key), the Shorts' bought sound on, or the clips' own sound on."""
    from whatifs import eleven as EL
    return EL.picked() or EL.sound_on() or S("CLIP_SOUND_ON", bool)

def yields(now=None):
    """h2 WHAT GIVES WAY this month when the plan at its REAL limit (cap_inr) does not pay the hero clip in use (clips.hero_usd_s). JOB 30 E3 (T24b,
    ruled by the desk on 18 Dec 2026): what he HEARS is never turned off to buy motion - the new voice on the long videos and on the Shorts, the
    Shorts' music, the sound library's variety and the clips' own sound (YIELD_STEPS names them) all stay ON, whatever the limit. The MOVING SECONDS
    give way first: bridge_of - the month's reserve, then fewer seconds of moving clip in every Short, never under the first sight's clip (the motion
    floor). NEVER a video or a Short. Returns {off (always empty: the readers that ask it - tool_on, the cost model - find every tool on),
    variety_usd (the month's sound line: the library's real need), line (USD a hero second, after the bridge), hero, fits (False = even at the floor
    the plan does not pay the hero: `bridge`'s short_inr says how many rupees stay uncovered, and the month's one line to him says so), step (0),
    short_inr (the rupees the plan is short of the hero before the bridge), bridge (None, or bridge_of's answer)}. A reading is used again for at
    most YIELD_MEMO_S seconds (the cost model asks it on every line)."""
    from whatifs import clips as CL
    from whatifs import core as _core
    import time
    day = (now or now_utc()).strftime("%Y-%m-%d"); sto = _core.settings()
    key = (day, env_key(), len(_core.safe_rows("Sound_Library")), S("BUDGET_FLOOR_INR"), S("BUDGET_CEILING_INR"))
    hit = _YMEMO.get("v")
    if hit and hit[0] is sto and hit[1] == key and time.monotonic() - hit[2] < YIELD_MEMO_S: return hit[3]
    hero = CL.hero_usd_s()
    with assume((), None): var = sound_plan(now)["line_usd"] if _tools_live() else 0.0
    sh = share_now(now)
    if sh is not None:                                                              # P1: the share itself fits the clips to the money - no bridge, no "short of the plan" (opening_tell says what a month cannot pay)
        from whatifs import looks as LK
        with assume((), var, float(sh["clips"] * LK.clip_s())): p = plan_parts()
        out = {"off": frozenset(), "variety_usd": var, "line": max(p["line"], float(hero)), "hero": hero, "fits": sh["pays"] >= sh["owed"], "step": 0,
               "short_inr": round(max(0.0, sh["owed"] * sh["floor_inr"] - sh["free_inr"]), 2) if sh["pays"] < sh["owed"] else 0.0, "bridge": None}
        _YMEMO["v"] = (sto, key, time.monotonic(), out); return out
    with assume((), var): p = plan_parts()
    short = hero * p["secs"] * p["u"] - p["left"]                                   # rupees the plan is short of the hero (<= 0: it pays)
    out = {"off": frozenset(), "variety_usd": var, "line": p["line"], "hero": hero, "fits": True, "step": 0, "short_inr": round(max(0.0, short), 2), "bridge": None}
    if short > 1e-6:                                                                # JOB 30 E3 (T24b, ruled by the desk): WHAT HE HEARS IS NEVER TURNED OFF TO BUY MOTION -
        b = bridge_of(p, hero, frozenset(), var)                                       # no step of YIELD_STEPS is taken (off stays empty, the sound line keeps the library's need): the
        out.update(bridge=b, line=b["line"], fits=b["short_inr"] <= 0.005)            # moving seconds give way first (the reserve, then fewer seconds a Short, never under the floor)
    _YMEMO["v"] = (sto, key, time.monotonic(), out)
    return out

def bridge_of(p, hero, off=frozenset(), variety_usd=0.0):
    """THE COUNT IS NEVER REDUCED (the desk's ruling on the tools join part B): the month's plan `p` (plan_parts, every tool in `off` already
    yielded) is short of the hero clip at its limit - the gap is bridged, in this order, never by a Short or a long video: (1) the free room of the
    month's reserve (MONTH_RESERVE_INR), booked plainly (reserve_inr); (2) only past it, the hero clip seconds of EVERY Short shrink evenly - the
    most a Short buys (clip_s_max, whole clips of the hero's shortest) steps down from SHORT_CLIP_S_MAX (clip_s_was) until the plan, priced again,
    pays the hero; never under the first sight's clip (the opening still moves); a long video's plan is not touched. short_inr = what even both do
    not cover (the budget card says so). `variety_usd` = the month's sound line the plan keeps while it is priced again (JOB 30 E3: the library's
    need - what he hears stays on). Returns {gap_inr, reserve_inr, cut_s (a Short's seconds less, on the plan's average), clip_s_was,
    clip_s_max (None = no cut), short_inr, line}."""
    from whatifs import clips as CL
    u = p["u"]; res = max(0.0, p["reserve"]); cell = S("SHORT_CLIP_S_MAX", float); gap = max(0.0, hero * p["secs"] * u - p["left"])
    def done(q, clip):
        g = max(0.0, hero * q["secs"] * u - q["left"]); r = min(g, res)
        ln = max(0.0, (q["left"] + r) / q["secs"] / u) if q["secs"] > 0 else 0.0
        if 0 < g <= res and q["secs"] > 0: ln = float(hero)                         # JOB 30 E3: the reserve books exactly the gap, so the line IS the hero's price (the division left float dust under it)
        return {"gap_inr": round(gap, 2), "reserve_inr": round(r, 2), "cut_s": round(max(0.0, p["short_s"] - q["short_s"]), 2), "clip_s_was": cell,
                "clip_s_max": clip, "short_inr": round(max(0.0, g - r), 2), "line": ln}
    if gap <= res + 1e-6 or p["n_short"] <= 0 or hero <= 0: return done(p, None)
    try: step = max(1, int(CL.buy(0.1)[1]))                                       # the hero's shortest clip: what one Short's clip count is made of (org/shortseat.clip_count)
    except Exception: return done(p, None)
    q, clip, k = p, None, int(cell // step) - 1
    while k >= 1:
        with assume(off, variety_usd, float(k * step)): q = plan_parts()                 # JOB 30 E3: the sound line the plan keeps is priced at every step
        clip = float(k * step)
        if hero * q["secs"] * u - q["left"] <= res + 1e-6: break
        k -= 1
    return done(q, clip)

def short_clip_s_max(now=None):
    """The hero clip seconds one Short buys (org/shortseat.clip_count): SHORT_CLIP_S_MAX, or - while this month's gap is bridged past the
    reserve (bridge_of) - that less the even cut. Inside the plan's own arithmetic (assume) the cell itself."""
    cell = S("SHORT_CLIP_S_MAX", float); a = _assumed()
    if a is not None: return cell if len(a) < 3 or a[2] is None else float(a[2])
    b = yields(now).get("bridge")
    return b["clip_s_max"] if b and b.get("clip_s_max") is not None else cell

# ------------------------------------------------------------------ P1 (22 Dec 2026): THE MOVING OPENING - how many real clips one form-D Short gets
SHARE_CELLS = ("BUDGET_FLOOR_INR", "BUDGET_CEILING_INR", "MONTH_CAP_OVERRIDES", "SHORT_CLIP_KIND", "SHORT_OPEN_FLOOR", "SHORT_OPEN_PICS", "SHORT_OPEN_PICS_FROM",
               "SHORT_CLIPS_MOST", "PUSH_MONTH_SHORTS", "GOOGLE_CREDIT_MONTH_INR", "GOOGLE_CREDIT_PROVEN_AT", "GOOGLE_CREDIT_PAUSED")      # a tap or a cell of the rule itself: the share is read again
_SHARE = {}

def motion_on():
    """P1: the share decides a form-D Short's clips - the switch is on and form D alone is planned (another form's money is not told apart)."""
    from whatifs import formats as FMT
    return S("SHORT_MOTION_ON", bool) and S("SHORTS_TRACK_ON", bool) and set(FMT.short_shares()) == {"D"}

def _shorts_owed(now, made, count=None):
    """P1 (P1_RULING break 2): the Shorts the month's money is shared over - the month's OWN count (`count`, or the push's: push.terms) less those made,
    never more than the days left can make (the first looks.FIRST_D form-D Shorts one a day, then makeup.OWED_DAY_MAX a day); once its own are
    made, the Shorts carried into it."""
    from whatifs import push as PU, makeup as MU, looks as LK, shorts2 as SH
    n = shorts_plan(now)
    if long_first(): return max(0, min(shorts_plan(now) - made, MU._ist_days_left(now)))
    if not MU.on(): return max(0, (int(count) if count is not None else push_shorts(n, now)) - made)
    days = MU._ist_days_left(now); one = min(days, max(0, LK.FIRST_D - SH.d_made()))
    most = MU.day_most(now); can = one + most * (days - one)      # while every Short is a story: one a day
    own = (int(count) if count is not None else PU.terms(now, max(1, S("SHORTS_PER_WEEK", int)), n)[1]) - made
    if own <= 0 and count is None: own = MU.month_count(now.strftime("%Y-%m"), now) - made
    return max(0, min(own, can))

def motion_share(now=None, count=None):
    """P1 THE SHARE (P1_RULING section 3), asked anew at each Short from what is really left: free = production's room less the long videos' kept money
    (long_kept, with the safety margin) and the reserve of the days left, plus what the proven Google credit still pays of the lines to come (as
    split() adds it); the Short gets the most clips whose whole price fits free / owed AND the money door (shorts2._budget_ok), between
    SHORT_OPEN_FLOOR and SHORT_CLIPS_MOST. Nothing fits: the floor - and the door refuses the Short. `pays` = the owed Shorts the month's whole room
    still pays at the floor (the shut long videos' money is theirs in the last days). Every price is read inside `assume`, so the share never asks yields() for itself. `count` = the share as if the month made that many (makeup._paid_for). None while it does not decide."""
    if not motion_on(): return None
    import calendar
    from whatifs import costguard as CG, looks as LK, shorts2 as SH
    from whatifs.org import finance as FIN
    now = now or now_utc(); days = calendar.monthrange(now.year, now.month)[1]; left_days = days - now.day + 1
    made = SH.made_this_month(now); owed = _shorts_owed(now, made, count); lo = max(1, S("SHORT_OPEN_FLOOR", int)); hi = max(lo, S("SHORT_CLIPS_MOST", int))
    def price(k):
        with assume((), None, float(k * LK.clip_s())): return CG.total(CG.lines("short", fmt="D"))
    with assume((), None):
        kept = long_kept(now); long_ = long_keep_inr(kept); held = kept * long_price(True) + long_ - kept * long_price(); room = production_room_inr()
        left_g = max(0.0, FIN.google_credit_inr(now) - FIN.google_cover(now)); ahead = 0.0
        if left_g > 0: gs, gl = google_parts(); ahead = min(left_g, owed * gs + kept * gl)
        free = room - held - max(0.0, S("MONTH_RESERVE_INR", float)) * left_days / days + ahead
        door = room - long_; floor = price(lo); most = min(free / max(1, owed), door); k = lo
        for n in range(hi, lo, -1):
            if price(n) <= most + 1e-6: k = n; break
    open_ = floor <= door + 1e-6
    return {"clips": k, "owed": owed, "made": made, "kept": kept, "room_inr": room, "ahead_inr": ahead, "free_inr": free, "floor_inr": floor, "clips_inr": price(k), "door": open_,
            "pays": min(owed, max(0, int((room + ahead - (0.0 if _long_shut() and not long_first() else long_)) // floor))) if floor > 0 else owed}

def share_now(now=None):
    """P1 (P1_RULING break 1): the share, FIXED ONCE A SHORT - one reading a month and made count in this process (a Short's own pictures lower the
    room between its plan and its buy), read again when a Short is made or a cell of SHARE_CELLS changes. None: the share does not decide.
    An unread share gives the floor's clips and the money door still asks."""
    if not motion_on(): return None
    from whatifs import shorts2 as SH
    now = now or now_utc(); st = store(); key = (now.strftime("%Y-%m"), SH.made_this_month(now)) + tuple(str(S(k) or "") for k in SHARE_CELLS)
    hit = _SHARE.get("v")
    if hit and hit[0] is st and hit[1] == key: return hit[2]
    try: sh = motion_share(now)
    except Exception as e:
        log(f"the clips' share of the month was not read ({str(e)[:100]}) - a Short is planned with the fewest clips", "WARN")
        lo = max(1, S("SHORT_OPEN_FLOOR", int)); return {"clips": lo, "owed": 0, "made": 0, "kept": 0, "pays": 0, "door": True, "floor_inr": 0.0, "free_inr": 0.0}
    _SHARE["v"] = (st, key, sh); return sh

def motion_clips(now=None):
    """P1: the moving clips the next form-D Short gets (share_now), or None while the share does not decide (d_clip_s: the cell, as before)."""
    sh = share_now(now); return None if sh is None else sh["clips"]

def d_clip_s(now=None):
    """P1: the clip seconds one form-D Short buys (looks.clip_count, shortab.plan) - its share's clips in the kind's own seconds, else as every other
    form (short_clip_s_max). Another form never reads the share (P1_RULING break 6)."""
    if _assumed() is None:
        k = motion_clips(now)
        if k is not None:
            from whatifs import looks as LK
            return float(k * LK.clip_s())
    return short_clip_s_max(now)

def open_pics(clips):
    """P1 (P1_RULING 2.2): the fewest different pictures a form-D Short's opening is planned with - 3; five only with the cell SHORT_OPEN_PICS at 5 (C's
    switch) and a Short of SHORT_OPEN_PICS_FROM clips or more."""
    n = max(1, S("SHORT_OPEN_PICS", int)); lo = max(1, S("SHORT_OPEN_FLOOR", int))
    return n if n <= lo or clips >= S("SHORT_OPEN_PICS_FROM", int) else lo

def open_splits(clips):
    """P1: the most pictures the opening's cuts add to a form-D Short's scenes (shortab.opening) - two scenes over OPEN_SCENE_S fit before SHORT_OPEN_S, and
    five pictures need two cuts more. 0 with the switch off (costguard.short_shots: the estimate may only err upward)."""
    return 2 + max(0, open_pics(clips) - 3) if S("SHORT_MOTION_ON", bool) else 0

SPLIT_WAIT_H = 72      # a wait for the next Short that is worth a line to him: over three days

def _split_waits(now):
    """G2: does the month's split hold the next Short back for days? As many as it pays are made, or the cadence spreads the ones left SPLIT_WAIT_H or more apart."""
    from whatifs import shorts2 as SH
    sp = split(now) if S("SPLIT_ON", bool) else {"fits": True}
    if sp["fits"]: return False
    m = re.search(r"made (\d+) hours apart", SH.cadence(now)[1])
    return sp["made"] >= sp["fit"] or bool(m and int(m.group(1)) >= SPLIT_WAIT_H)

def opening_tell(now=None):
    """P1 (P1_RULING 1.6 and section 5 A): two plain lines, each at most once a month, none asks for money - (1) the month's money no longer pays a
    moving opening: the Shorts not made wait for the next month; (2) his Rs 20,000 tap is not made and the money as it stands pays fewer Shorts than
    the month still owes. Returns the row's id, '' when nothing is said."""
    from whatifs import notify as NT, allin as AI, makeup as MU
    import calendar
    now = now or now_utc(); sh = share_now(now); mk = now.strftime("%Y-%m"); last = calendar.monthrange(now.year, now.month)[1]
    if sh is None or sh["owed"] <= 0: return ""
    if long_first():      # the long films' money is never released to the Shorts, and no Short is carried: one plain line
        key = f"split|{mk}|opening"
        if sh["pays"] >= sh["owed"] or any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return ""
        return NT.send("split", f"This month's money is for the long films first. It pays {sh['pays']} of the {sh['owed']} Shorts still planned. Nothing to do.", [("OK", "OK")], tier="week", default="ok",
                       expires_h=max(1.0, (last - now.day + 1) * 24.0), dedupe_key=key)
    if sh["door"] and sh["kept"] and sh["pays"] > 0 and _long_shut() and _split_waits(now): sh = dict(sh, door=False)      # G2 (22 Dec 2026): the split lets none start though the share's door is open - the same wait, said in the same words
    if sh["door"] and sh["pays"] >= sh["owed"]: return ""
    nxt = calendar.month_name[now.month % 12 + 1]; here = calendar.month_name[now.month]
    if not sh["door"]:
        key = f"split|{mk}|opening"; n = max(sh["owed"], MU.month_count(mk, now) - sh["made"]); later = sh["pays"] if sh["kept"] and _long_shut() else 0; n -= later
        gone = f"{n} {'is' if n == 1 else 'are'} carried to {nxt}."
        text = f"Shorts wait: this month's money no longer pays a moving opening. {gone}"
        if later > 0:                                             # the shut long video's money comes to the Shorts in the month's last days: said as it will be
            text = (f"Shorts wait: the rest of this month's money is kept for one long video until {last - S('LONG_RELEASE_DAYS', int) + 1} {here}. It then pays {later} more "
                    f"Short{'s' if later != 1 else ''} with a moving opening" + (f"; {gone}" if n > 0 else "."))
    elif not AI.done():
        key = f"split|{mk}|tap"
        text = (f"{here}'s money as it stands (Rs {limit_inr():,.0f}) pays about {sh['made'] + sh['pays']} of its {sh['made'] + sh['owed']} Shorts with a moving opening; the rest are "
                f"carried to {nxt}. Your Rs {AI.TOTAL:,} for the month is not set yet.")
    else: return ""
    if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return ""
    left_h = max(1.0, (calendar.monthrange(now.year, now.month)[1] - now.day + 1) * 24.0)
    return NT.send("split", text, [("OK", "OK")], tier="week", default="ok", expires_h=left_h, dedupe_key=key)

def env_key():
    from whatifs.core import env
    return bool(env("FAL_KEY"))

def tool_on(item, now=None):
    """h2 at make time and in the cost model: False while this month's plan has `item` yield (YIELD_STEPS: sound_variety, voice_long, voice_short,
    short_music, clip_sound). A yield stops BUYING, never playing what the library already holds."""
    a = _assumed()
    if a is not None: return item not in a[0]
    return item not in yields(now)["off"]

def sound_line_usd(now=None):
    """h7 + h2: the month's sound variety line in USD as the plan prices it now - the library's real need less what yields (0 when it yields whole)."""
    a = _assumed()
    if a is not None:
        if "sound_variety" in a[0]: return 0.0
        return sound_plan(now)["line_usd"] if a[1] is None else float(a[1])
    return yields(now)["variety_usd"]

def variety_left_usd(now=None):
    """h7 at make time: USD the month's sound line still holds for a VARIETY piece (the 2nd or 3rd of a kind) - a piece is bought only while its
    price fits this; else a kept piece is used again. 0 when the variety yielded."""
    if not tool_on("sound_variety", now): return 0.0
    return round(max(0.0, sound_line_usd(now) - _variety_bought_usd(now)), 4)

def cells_most_inr():
    """h8: the most the cap cells (AI and services) may ever be: his all-in ceiling BUDGET_ALL_IN_INR less GitHub's most GITHUB_MONTH_MOST_INR."""
    return int(round(S("BUDGET_ALL_IN_INR", float) - max(0.0, S("GITHUB_MONTH_MOST_INR", float))))

def limit_inr():
    """The month's limit as the cap cells set it (the cap less the breakout fund: what his tap sets)."""
    return cap_inr() - breakout_fund_inr()

def month_need_inr(full_library=False, now=None, sound_usd=None):
    """h8: the smallest limit (rounded UP to Rs 10) at which the month's plan with EVERY new tool on - nothing yields - pays the hero clip in use:
    the sound line as the library stands this month (full_library=True: a standing month, the library full: the STANDING NEED, the seed).
    A build (BUILD_EST_USD, BUILDS_MONTH_INR) is never in it (h9): a build is paid from the maintenance part and money free after every video."""
    import math
    from whatifs import clips as CL
    with assume((), 0.0 if full_library else sound_usd): p = plan_parts()      # JOINB J3: sound_usd = the sound line assumed (None: as the library stands)
    need = limit_inr() + CL.hero_usd_s() * p["secs"] * p["u"] - p["left"]
    return int(math.ceil(need / 10.0 - 1e-9) * 10)

def budget_figure(now=None):
    """h8: the budget card's figure - the month's need, never above cells_most_inr() (Rs 6,375: Rs 6,375 + GitHub's machines = his Rs 6,500).
    JOINB J3 (M-b): ONE figure on every money card he sees (the budget card, the line of what yields or of the gap, the budget-reached alarm): the need
    of the DEAREST month - the sound line at its most (ELEVEN_SOUND_USD_MONTH, as when the library is still filling) - so a line sent in a month whose
    library is full never offers Rs 6,370 beside the card's Rs 6,375; one tap of it pays every month."""
    from whatifs import eleven as EL
    most = max(0.0, S("ELEVEN_SOUND_USD_MONTH", float)) if EL.sound_on() else 0.0
    return min(max(month_need_inr(now=now, sound_usd=most), month_need_inr(now=now)), cells_most_inr())

def yielded_words(off):
    """The plain words of what yields (h2), in YIELD_STEPS' order; the sound variety alone is the library filling as the money allows - not told."""
    return [YIELD_WORDS[i] for s in YIELD_STEPS for i in s if i in off and i != "sound_variety"]

TAP_HOLDS = "your budget from this month on, until you change it"      # THIRD PR (the desk, 12 Dec 2026; DUET 20 (14)): his Set Rs X tap writes the cap cells
#                                                                  (eleven._budget_answer) - the month's budget line says so in few words, inside the tap's sentence (his phone keeps it whole)

def yield_tell(now=None):
    """h2: ONE plain line to him while the month's limit is too small for the plan (JOB 30 E3: no tool he hears yields any more - the moving seconds
    give way, and below the floor the line says how many rupees stay uncovered), naming the tap (the budget card's: Set Rs <figure>) and what that
    tap really covers; it leaves by itself when the limit pays the plan. The sound variety alone is not told (nothing
    he hears changes: the library fills as the money allows). The desk's ruling: when the plan itself is short of the hero (yields' bridge) the line
    says by how many rupees, that every Short and long video is still made, how the gap is bridged, the tap and what else it brings back; it leaves
    when the limit is raised or the month ends. Returns the row's id, '' when nothing is told, None when it was closed."""
    from whatifs import notify as NT
    now = now or now_utc(); mk = now.strftime("%Y-%m"); pre = f"budget|{mk}|"
    try: y = yields(now)
    except Exception as e: log(f"what yields this month was not read: {str(e)[:100]}", "WARN"); return ""
    words = yielded_words(y["off"]); br = y.get("bridge")
    if not words and not br:
        NT.close_key("budget|", "every new tool is paid again this month", prefix=True); return None
    tag = ",".join(sorted(i for i in y["off"] if i != "sound_variety")) + (f"|short|{limit_inr():.0f}" if br else "")      # a new limit with a gap: a new line (the gap's figures change)
    for r in NT.open_rows():                                                  # a newer set of yields takes the older line's place; nothing piles up
        k = str(r.get("dedupe_key") or "")
        if k.startswith("budget|") and k != pre + tag: NT.close_key(k, "a newer line about this month's money took its place")
    fig = budget_figure(now); lim = limit_inr(); off = y["off"]
    can = fig > lim + 0.5
    no_bed = "short_music" in off and not any(held for _f, k, _b, _u, held in _sound_pieces() if k == "music")
    said = []                                                                  # his phone shows two sentences: the first says what waits, the second the tap
    if "voice_long" in off: said.append("the new voice (Google's voice speaks)" if "voice_short" in off else "the new voice on long videos (Google's voice speaks them)")
    if "short_music" in off: said.append("music for Shorts (none on file yet: the code-made sound plays)" if no_bed else "new music for Shorts (the music on file still plays)")
    if "clip_sound" in off: said.append("real sound under the clips")
    from whatifs import allin as AI28                                          # MONEY SCREEN (his item 1014): the whole Rs 20,000 is said by allin alone; T28 of job 26: while his Rs 20,000 card waits, the line names it
    allin = AI28.month_sum(now, ai=fig); most = " " + AI28.most_line().rstrip(".")
    if br:                                                                     # the desk's ruling: the plan itself is short - the facts, the count kept, the tap, what it brings back
        n_s = shorts_plan(now); cover = "the month's reserve covers the gap"
        rest = br["short_inr"] > 0.5                                             # his phone shows three sentences: the gap and the count, how it is bridged, the tap
        if br["clip_s_max"] is not None: cover = f"the reserve and shorter clips cover {'the rest' if rest else 'the gap'}: at most {br['clip_s_max']:.0f} s of moving clip in every Short, not {br['clip_s_was']:.0f}"
        back = ("; it also brings back " + ", ".join(w.split(" (")[0] for w in said)) if said else ""
        what = "it" if fig - lim >= br["gap_inr"] - 0.5 else f"Rs {fig - lim:,.0f} of it"      # JOB 30 E3: the tap's sentence says what the tap really covers (at the true clip price his most may be less than the gap)
        if not can: cover = cover[0].upper() + cover[1:]                         # no tap to offer (he is at his most): the sentence does not begin "Until you tap"
        text = (f"Rs {lim:,.0f} this month is Rs {br['gap_inr']:,.0f} short of the plan; all {n_s} Shorts and {max_long_videos()} long videos are "
                + (f"still planned, but Rs {br['short_inr']:,.0f} stays uncovered and the month's money stop holds the last of them." if rest else "still made.")
                + (f" Until you tap, {cover}." if can else f" {cover}.")
                + (f" Tap Set Rs {fig:,} to cover {what}{back} ({TAP_HOLDS}). {allin}" if can else most + "."))
    else:
        made = f"all {max_long_videos()} long videos and {shorts_plan(now)} Shorts are made either way"
        text = (f"Rs {lim:,.0f} this month does not pay every new tool, so these wait: " + "; ".join(said) + "."
                + (f" Tap Set Rs {fig:,} to bring them back ({TAP_HOLDS}); {made}. {allin}" if can else most + f"; {made}."))
    btns = [(f"Set Rs {fig:,}", f"BUDGETSET {fig}"), ("OK", "OK")] if can else [("OK", "OK")]
    import calendar
    left_h = max(1.0, (calendar.monthrange(now.year, now.month)[1] - now.day + 1) * 24.0)
    dflt = f"Rs {lim:,.0f} stays and the gap is bridged as said" if br else f"Rs {lim:,.0f} stays and these wait for the 1st"
    return NT.send("budget", text, btns, tier="week", default=dflt, expires_h=left_h, dedupe_key=pre + tag)

def cap_reached_tell(why):
    """W5: the month's money for AI and services is used up - ONE alarm a month, with the budget card's one tap (Set Rs <figure>: within his Rs
    6,500 all-in), never a trip to the Sheet. At the most already: no tap, said so. Returns the row's id."""
    from whatifs import notify as NT
    mk = now_utc().strftime("%Y-%m")
    if str(S("BUDGET_MAIL_MONTH") or "") == mk: return ""
    lim = limit_inr(); fig = cells_most_inr()                                  # the most his all-in order lets the cells hold
    can = fig > lim + 0.5
    head = f"This month's money for AI and services (Rs {lim:,.0f}) is used up: new videos wait for the 1st; videos already made still publish."
    from whatifs import allin as AI28                                          # MONEY SCREEN (his item 1014): the whole Rs 20,000 is said by allin alone; T28 of job 26: while his Rs 20,000 card waits, the alarm names it
    tail = (f" Tap Set Rs {fig:,} to go on now: it becomes your budget for this month and every month after, until you change it;"      # DUET 20 (14): the tap writes the cap cells (eleven._budget_answer)
            f" Keep Rs {lim:,.0f} leaves it as it is until the 1st. {AI28.month_sum(ai=fig)}"      # JOINB J8 (W-b, the cards proof of 0424ca0): his second button said too
            if can else " " + AI28.most_line())
    btns = [(f"Set Rs {fig:,}", f"BUDGETSET {fig}"), (f"Keep Rs {lim:,.0f}", "BUDGETSET KEEP")] if can else [("OK", "OK")]
    log(f"the month's money is used up ({str(why)[:200]}): his one alarm is sent", "WARN")      # JOINB J8 (W's words rule): the reason stays in the log - the alarm says it once, in its own sentence
    aid = NT.mail("money_stop", "Monthly budget reached", f"<p>{head}{tail}</p>", buttons=btns, default=f"Rs {lim:,.0f} stays until the 1st",
                  expires_h=72, dedupe_key=f"money_stop|{mk}", text=head + tail)
    set_setting("BUDGET_MAIL_MONTH", mk)
    return aid

def split(now=None):
    """THE MONTH'S SPLIT as the money sees it NOW: what production may still spend, what the long videos still to come need (with the safety
    margin), the part of MONTH_RESERVE_INR that belongs to the days left, what one Short costs - and how many Shorts FIT beside the long videos:
    this month in all (`fit`) against what SHORTS_PER_MONTH asks (`plan`). THE COUNT IS NEVER REDUCED (the desk's ruling on the tools join part B):
    `fit` is never under `plan` for want of hero money - a month whose money is short of the plan is bridged (yields' `bridge`: the reserve's free
    room, then fewer clip seconds in every Short - `short_inr` is the Short at those seconds) and put to him once (yield_tell); `more` is how many
    the money pays with the reserve kept whole, `short_by_inr` what the money as it stands now is short of the Shorts still to make. Only money
    really SPENT past the whole reserve and past the plan's own gap (the bridge's short_inr, which the budget line tells him) makes fewer."""
    import calendar
    from whatifs import shorts2 as SH
    now = now or now_utc(); days = calendar.monthrange(now.year, now.month)[1]; left_days = days - now.day + 1
    lf = long_first(); plan = shorts_plan(now); made = SH.made_this_month(now)
    long_left = long_kept(now)
    need_long = long_left * long_price(True)
    reserve = max(0.0, S("MONTH_RESERVE_INR", float)) * left_days / days
    room = production_room_inr(); one = max(1.0, short_inr()); ah = 0.0
    if S("CREDIT_AHEAD_ON", bool):           # PR11 G0b (ships OFF): the cover the open credit line will still pay; OFF = ah stays 0.0, list prices as before
        from whatifs.org import finance as FIN; ah = FIN.ahead(now, long_left, max(0, plan - made))
    try:                                     # ruling 9: what his Google credit still pays of the Google lines to come (0 until his claim and while Google pauses it)
        from whatifs.org import finance as FIN9
        left_g = max(0.0, FIN9.google_credit_inr(now) - FIN9.google_cover(now))
        if left_g > 0:
            gs, gl = google_parts(); ah += min(left_g, max(0, plan - made) * gs + long_left * gl)
    except Exception as e: log(f"the Google credit ahead was not read: {str(e)[:100]}", "WARN")
    sh = share_now(now); low = max(1.0, sh["floor_inr"]) if sh and sh["floor_inr"] else one      # P1: what the count is held against is a Short with the fewest clips; `one` is the next Short at its share
    more = max(0, int((room + ah - need_long - reserve) // low))
    short_by = max(0.0, max(0, plan - made) * low + need_long + reserve - room - ah)
    try: br = None if lf else yields(now).get("bridge")      # long films first: no bridge - the Shorts take what the long films leave
    except Exception as e: log(f"the month's bridge was not read: {str(e)[:100]}", "WARN"); br = None
    if lf: fit = made + min(max(0, plan - made), more)
    elif short_by <= reserve + (br["short_inr"] if br else 0.0) + 0.5: fit = max(made, plan)      # the desk's ruling: never fewer for want of the plan's money - the reserve and shorter clips bridge it, the rest is put to him (yield_tell) and held by the money stop (on head: made + min(plan - made, more))
    else: fit = made + min(max(0, plan - made), more)                            # money really SPENT past the whole reserve and past the plan's own gap: as on head (the money stop, his tap)
    return {"room_inr": round(room, 0), "long_left": long_left, "long_inr": round(long_price(), 1), "need_long_inr": round(need_long, 0), "reserve_inr": round(reserve, 0),
            "short_inr": round(one, 1), "made": made, "plan": plan, "fit": fit, "more": more, "fits": fit >= plan, "days_left": left_days,
            "free_inr": round(room + ah - need_long - reserve - max(0, fit - made) * one, 0), "bridge": br,
            "reserve_bridge_inr": round(br["reserve_inr"], 0) if br else 0, "reserve_free_inr": round(max(0.0, reserve - (br["reserve_inr"] if br else 0.0)), 0),
            "short_by_inr": round(short_by, 0)}

def split_tell(now=None):
    """Once a month, when fewer Shorts fit the money than SHORTS_PER_MONTH asks: one message with both numbers and why. True = sent now."""
    now = now or now_utc(); mk = now.strftime("%Y-%m")
    try: yield_tell(now)                                         # the tools join part B (h2): what yields is told (and leaves) at every tick, before the Shorts' count is read
    except Exception as e: log(f"the line about what yields this month was not written: {str(e)[:100]}", "WARN")
    try:                                                         # THIRD PR T2: the dashboard's whole-story line follows the plan at every tick (formats.whole_carried; nothing sent)
        from whatifs import formats as FMT
        FMT.whole_carried(now, write=True)
    except Exception as e: log(f"the whole-story reading was not refreshed: {str(e)[:100]}", "WARN")
    try: long_shut_note(now)                                      # P1: the month in which long videos were last shut
    except Exception as e: log(f"the month of the shut long videos was not written: {str(e)[:100]}", "WARN")
    if motion_on(): return bool(opening_tell(now))               # P1: with the share deciding, its own two plain lines take this one's place (none asks for money)
    if not S("SHORTS_TRACK_ON", bool) or str(S("SPLIT_TOLD_MONTH") or "") == mk: return False
    sp = split(now)
    if sp["fits"]: return False
    set_setting("SPLIT_TOLD_MONTH", mk)
    try:
        from whatifs import notify as NT
        NT.send("split", f"This month's money pays {sp['fit']} Shorts, not the {sp['plan']} planned: a Short costs about Rs {sp['short_inr']:.0f}, the {sp['long_left']} long "
                f"video(s) still to come keep Rs {sp['need_long_inr']:.0f}, and Rs {sp['room_inr']:.0f} is left for production. The Shorts are spread over the rest of the "
                "month; no quality check was lowered. More Shorts need a cheaper clip model or a higher cap.", [("OK", "OK")], tier="week", default="ok", expires_h=24 * 6,
                dedupe_key=f"split|{mk}")
    except Exception as e: log(f"the owner was not told about the month's split: {str(e)[:100]}", "WARN")
    return True

def headroom():
    """v8.10: what is left this month after every remaining video is made at the full tier (+ the safety margin). Positive = room for more."""
    left = long_kept(left=episodes_left_this_month()); need = long_price(True) * left
    room = production_room_inr()
    return {"room_inr": round(room, 0), "videos_left": left, "need_inr": round(need, 0), "headroom_inr": round(room - need, 0),
            "per_video_inr": round(long_price(), 0), "cap_inr": round(cap_inr(), 0), "spent_inr": round(own_spend_inr(), 0)}      # v12 V4: his own money

def kling4_proposal():
    """A 4th Kling clip is proposed ONLY when the headroom pays for it in every remaining video (with the safety margin). None otherwise."""
    from whatifs import storyshort as STY
    if not S("KLING_4TH_PROPOSE_ON", bool) or S("KLING_CLIPS", int) >= 4 or STY.on(): return None      # those clips are of the old long videos, which rest while STORY_ON stands
    h = headroom(); extra = S("PRICE_KLING_USD", float) * S("USD_INR", float) * S("BUDGET_SAFETY_MARGIN", float) * h["videos_left"]
    if h["headroom_inr"] < extra: return None
    return (f"Headroom this month: about Rs {h['headroom_inr']:.0f} after the {h['videos_left']} remaining video(s) at full quality. A 4th Kling clip in each "
            f"costs about Rs {extra:.0f} in total, so it fits: set KLING_CLIPS to 4 in Settings to use it (set it back to 3 any time).")

def gemini_left_usd():
    """Estimated prepaid Gemini credit left (GEMINI_FUNDED_USD minus everything logged for provider google, TTS included; what his Google credit paid is not taken from it:
    finance.google_credit_paid_usd). None = not tracked."""
    from whatifs.org import finance as FIN
    f = S("GEMINI_FUNDED_USD", float)
    return None if f <= 0 else f - lifetime_spend_usd("google") + FIN.google_credit_paid_usd()

def publish_days():
    """v9.4a: the publishing days of the current mode (Runway: RUNWAY_PUBLISH_DAYS)."""
    return S("RUNWAY_PUBLISH_DAYS") if budget_mode() == "runway" else S("PUBLISH_DAYS")

def long_videos_per_week():
    """How many long-video slots a week the current mode publishes (= the number of publishing days)."""
    return max(1, len([d for d in str(publish_days() or "").split(",") if d.strip()]))

def _makeup_room():
    """ROLES B3 (item 636): the long videos above the month's maximum its make-ups may hold (makeup.long_room: its held places, its carry); 0 when
    off or on a failed read - the month's maximum as before. The money door below still asks for every one."""
    try:
        from whatifs import makeup as MU
        return MU.long_room()
    except Exception as e:
        from whatifs.core import scrub
        log(f"make-up: its room could not be read ({scrub(e)[:100]}) - the month's maximum as before", "WARN"); return 0

COUNT_MET = "long videos a month (this month's are done)"      # JOINB J8 (the desk's ruling): start_reason tells his count met from money by it

def can_start_episode():
    """(ok, reason). False = do not start paid work for a new episode this month; already scheduled videos still publish."""
    if long_videos_this_month() >= max_long_videos() + _makeup_room():
        return False, f"{budget_mode()} mode makes at most {max_long_videos()} {COUNT_MET}"
    need = min_episode_cost_inr() * S("BUDGET_SAFETY_MARGIN", float); rem = production_room_inr()
    return rem >= need, f"Rs {rem:.0f} left for production this month (Rs {S('BUDGET_MAINT_RESERVE_INR', float):.0f} of the cap is kept for maintenance), a minimum episode needs about Rs {need:.0f}"

def start_reason(why):
    """JOINB J8 (the desk's ruling: a card never gives him a reason that is not the true one) - what can_start_episode's refusal is:
    'count' = the month's long videos are all made (his count met: nothing is sent, it is logged; the dashboard's count shows it);
    'money' = the month's money cannot carry another video (the production room's words, or the month's cap): the money alarm, once a month;
    'other' = anything else: told in its own words, never in the money words."""
    w = str(why or "")
    if COUNT_MET in w: return "count"
    if "left for production" in w or "cap is reached" in w or "money" in w: return "money"
    return "other"

def _left_ok(provider):
    """REVIEW1 A2: more than USD 0.40 left with the provider - or a balance not told (`_balance` None), which never stops a paid call by itself."""
    b = _balance(provider); return b is None or b > 0.4

def fal_allowed():
    # Do not start new image/video jobs once the monthly budget is exhausted.
    return not monthly_cap_reached() and not makers_shut() and (S("AUTO_RELOAD_ON", bool) or _left_ok("fal"))

def claude_allowed():
    # When the cap is reached, model routing should prefer non-Claude fallback providers.
    return not monthly_cap_reached() and (S("AUTO_RELOAD_ON", bool) or _left_ok("anthropic"))

def opus_allowed(): return claude_allowed() and production_room_inr() > 150

def runway_days(provider):
    if provider == "anthropic":                                                               # v12 V4: no top-up mail while free Claude credit is left
        from whatifs.org import finance as FIN
        c = FIN.lane()
        if c:                                                                                 # row 17a (24 Dec 2026): ... until its end is REFILL_WARN_DAYS away: then to its last day, and as far as his own money goes after it
            left = (dt.date.fromisoformat(FIN.free_until()) - now_utc().date()).days; own = _balance(provider) - c["left_inr"] / (S("USD_INR", float) or 117.0); burn = FIN._burn_usd_day(provider)
            return 999 if left > S("REFILL_WARN_DAYS", int) else left + (max(0.0, own) / burn if burn > 0 else 0.0)
    usd = lifetime_spend_usd(provider)
    rows = [r for r in store().rows("Cost_Log") if r.get("provider") == provider]
    if not rows: return 999
    first = min(str(r["ts"]) for r in rows)
    try: days = max(1.0, (now_utc() - dt.datetime.strptime(first, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)).days or 1)
    except Exception: days = 30
    per_day = usd / days; bal = _balance(provider)
    return 999 if per_day <= 0 or bal is None else bal / per_day      # REVIEW1 A2: no runway from a balance not told - no "runs out in N days" built on a shipped default

