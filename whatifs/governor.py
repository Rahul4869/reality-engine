"""The money governor: hard monthly cap with a pre-flight gate, per-episode estimates, the extras guard and the breakout fund. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, re
from whatifs.core import S, store, month_spend, lifetime_spend_usd, now_utc, set_setting, log

def month_key(s):
    """'2027-03', '2027-03-01', '01/03/2027', '3/1/2027', 'Mar 2027' or a Sheets date number -> '2027-03'. Unknown -> ''."""
    s = str(s or "").strip()
    if not s: return ""
    m = re.match(r"^(\d{4})[-/.](\d{1,2})", s)
    if m: return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}"
    m = re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", s)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if a == 1 and b != 1: mon = b          # 01/03/2027 = day first (a typed month becomes the 1st)
        elif b == 1 and a != 1: mon = a        # 3/1/2027 = month first
        elif a > 12: mon = b
        elif b > 12: mon = a
        else: mon = b
        return f"{y:04d}-{mon:02d}" if 1 <= mon <= 12 else ""
    if re.match(r"^\d{5}(\.\d+)?$", s):     # Sheets serial date
        d = dt.date(1899, 12, 30) + dt.timedelta(days=int(float(s))); return d.strftime("%Y-%m")
    for f in ("%b %Y", "%B %Y", "%b-%Y", "%B-%Y", "%b %y", "%B %y", "%b-%y"):
        try: return dt.datetime.strptime(s, f).strftime("%Y-%m")
        except Exception: pass
    return ""

def money_num(s):
    """'1,234.50', '₹ 1,234', 'INR 900' -> float. Unknown -> 0."""
    t = re.sub(r"[^\d.\-]", "", str(s or ""))
    try: return float(t) if t not in ("", ".", "-") else 0.0
    except Exception: return 0.0

def last_month_revenue():
    last = (now_utc().replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
    rec = 0.0
    for r in store().rows("Revenue_Log"):
        if month_key(r.get("month", "")) == last:
            rec += money_num(r.get("inr_received"))
    return rec

def budget_mode():
    """v9.4a (K124): 'runway' only when the owner chose it (one tap); 'growth' by itself when last month had revenue (GROWTH_AUTO_ON); else 'standard'."""
    m = str(S("BUDGET_MODE") or "standard").strip().lower()
    if m == "runway": return "runway"
    if m == "growth" or (S("GROWTH_AUTO_ON", bool) and last_month_revenue() > 0): return "growth"
    return "standard"

def month_override_inr(mk=None):
    """v11 (owner 2026-11-09): a one-month cap set by the owner, e.g. MONTH_CAP_OVERRIDES = '2026-11=5226' (Rs 1,226 spent + Rs 4,000 approved for the
    rest of November). None when this month has no override."""
    mk = mk or now_utc().strftime("%Y-%m")
    for part in str(S("MONTH_CAP_OVERRIDES") or "").split(","):
        k, _, v = part.strip().partition("=")
        if k.strip() == mk:
            try: return float(v)
            except ValueError: return None
    return None

def breakout_fund_inr():
    """v11: last month's unspent money carried in as a BREAKOUT FUND (capped at BREAKOUT_FUND_CAP_INR), usable only by breakout follow-ups and extra long
    episodes on proven topics (kind 'breakout'); 0 when off or not set for this month (set once at the month's first tick by rollover_month())."""
    if not S("BREAKOUT_FUND_ON", bool) or str(S("BREAKOUT_FUND_MONTH") or "") != now_utc().strftime("%Y-%m"): return 0.0
    return max(0.0, S("BREAKOUT_FUND_INR", float))

BREAKOUT_EP_PREFIX = "BRK"      # follow-ups produced for a breakout use episode ids starting with this, so every one of their costs is counted here

def breakout_spend_inr():
    mk = now_utc().strftime("%Y-%m"); tot = 0.0; pre = _prefixes("BREAKOUT_ITEMS")
    for r in store().rows("Cost_Log"):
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
    for r in store().rows("Cost_Log"):
        if r.get("basis") == "summary" or not str(r.get("ts", "")).startswith(mk): continue
        key = f"{r.get('role') or ''} {r.get('item') or ''}".lower()
        if any(key.startswith(x) or f" {x}" in key for x in pre):
            try: tot += float(r.get("inr") or 0)
            except Exception: pass
    return tot

def quality_fund_left_inr():
    return max(0.0, quality_fund_inr() - quality_spend_inr())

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
        try: sv = FIN.savings(now.replace(day=1) - dt.timedelta(days=1))
        except Exception as e: sv = {}; log(f"month {mk}: the savings were not read ({str(e)[:100]}); the whole carry is the breakout pocket", "WARN")      # CR-2C F2
        own_saved = sv.get("batch", 0.0) + sv.get("under_estimate", 0.0) + sv.get("cheaper_model", 0.0)      # the savings are INSIDE the carry, never added again
        quality = min(carry, own_saved); breakout = carry - quality
        set_setting("QUALITY_FUND_INR", f"{quality:.2f}"); set_setting("QUALITY_FUND_MONTH", mk)
        set_setting("BREAKOUT_FUND_INR", f"{breakout:.2f}"); set_setting("BREAKOUT_FUND_MONTH", mk)
        log(f"month {mk}: reserve Rs {carry:.0f} = quality Rs {quality:.0f} + breakout Rs {breakout:.0f} (last month cap Rs {prev_cap:.0f}, spent Rs {prev_spend:.0f})")
        return breakout
    fund = min(S("BREAKOUT_FUND_CAP_INR", float), max(0.0, prev_cap - prev_spend)) if (S("BREAKOUT_FUND_ON", bool) and prev_cap > 0) else 0.0
    set_setting("BREAKOUT_FUND_INR", f"{fund:.0f}"); set_setting("BREAKOUT_FUND_MONTH", mk)
    log(f"month {mk}: breakout fund Rs {fund:.0f} (last month cap Rs {prev_cap:.0f}, spent Rs {prev_spend:.0f})")
    return fund

def record_month_close():
    """Keeps LAST_MONTH_* current every tick (the values at month end are what rollover uses)."""
    set_setting("LAST_MONTH_CAP_INR", f"{cap_inr():.0f}"); set_setting("LAST_MONTH_SPEND_INR", f"{own_spend_inr():.0f}")      # v12 V4: his own money (the credit's cover is his unspent money)

def cap_inr():
    rec = last_month_revenue()
    base = min(S("BUDGET_CEILING_INR", float), max(S("BUDGET_FLOOR_INR", float), rec * S("REVENUE_SHARE", float)))
    ov = month_override_inr()
    if ov is not None: base = ov                                                              # v11: the owner's one-month cap
    mode = budget_mode()
    if mode == "runway": return min(base, S("RUNWAY_CAP_INR", float))
    if mode == "growth": return _push_clamp(base + max(0.0, rec) * S("GROWTH_REVENUE_SHARE", float) + breakout_fund_inr())   # revenue funds extra on top of the cap
    return _push_clamp(base + breakout_fund_inr())                                                         # v11: the carried-in breakout fund (breakout use only)

def _push_clamp(c):
    """ROLES B5 (item 639): a month the push gives an all-in limit (PUSH_MONEY 'limit') never has a cap above it - the breakout fund and the revenue
    share inside it. Push off, or a month without a limit: as before."""
    try:
        from whatifs import push as PU
        lim = PU.limit_all_in()
    except Exception as e: log(f"push: its limit could not be read ({str(e)[:100]}) - the cap as before", "WARN"); lim = None
    return c if lim is None else min(c, lim)

def _push_winner_left():
    """ROLES B5: the push's winner part not yet spent this month - never production money; 0 when the push is off or on a failed read."""
    try:
        from whatifs import push as PU
        return PU.winner_left()
    except Exception as e: log(f"push: its winner part could not be read ({str(e)[:100]})", "WARN"); return 0.0

def month_spend_of(prefixes):
    """v9.4a: this month's spend on Cost_Log rows whose role or item starts with one of the prefixes (earmarked lines, growth extras)."""
    mk = now_utc().strftime("%Y-%m"); tot = 0.0
    for r in store().rows("Cost_Log"):
        if r.get("basis") == "summary" or not str(r.get("ts", "")).startswith(mk): continue
        key = f"{r.get('role') or ''} {r.get('item') or ''}".lower()
        if any(key.startswith(p) or f" {p}" in key for p in prefixes):
            try: tot += float(r.get("inr") or 0)
            except Exception: pass
    return tot

def _prefixes(key): return [x.strip().lower() for x in str(S(key) or "").split(",") if x.strip()]

def earmark_left_inr():
    """v9.4a: the owner's earmarked money (faces + dashboard) not yet spent this month; production can never use it (Standard and Growth)."""
    if budget_mode() == "runway": return 0.0
    return max(0.0, S("BUDGET_EARMARK_INR", float) - month_spend_of(_prefixes("BUDGET_EARMARK_ITEMS")))

def specials_left_inr():
    """v10 (K134): the owner's +₹300 for the twice-monthly special reels, kept out of production (0 in Runway or when specials are off)."""
    if budget_mode() == "runway" or not S("SPECIALS_ON", bool): return 0.0
    from whatifs.specials import spent_this_month
    return max(0.0, S("SPECIALS_EARMARK_INR", float) - spent_this_month())

def max_long_videos():
    return {"runway": S("RUNWAY_MAX_LONG_PER_MONTH", int), "growth": S("GROWTH_MAX_LONG_PER_MONTH", int)}.get(budget_mode(), S("STANDARD_MAX_LONG_PER_MONTH", int))

def long_videos_this_month(now=None):
    mk = (now or now_utc()).strftime("%Y-%m")                                                 # v12 V4: time can be planted (None = today)
    return sum(1 for e in store().rows("Episodes") if str(e.get("slot_et", "")).startswith(mk) and str(e.get("status", "")).upper() not in ("KILLED", "FAILED", "SKIPPED", "DROPPED"))      # the join (FACE2 F11, item 547): a dropped film frees its place

def credit_cover_inr():
    """v9.4a: this month's spend covered by provider credits (money view only; budget gates still count list prices, the safe side).
    Claude credit counts only until CLAUDE_CREDIT_UNTIL (Max ends 10 Dec 2026); Gemini credit while GEMINI_CREDIT_USD_MONTH > 0."""
    fx = S("USD_INR", float) or 99.0; out = 0.0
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

def extras_allowed(est_inr, kind="extra", ref=None):
    """v9.4a (K124, protected core): (ok, reason) for any growth extra (Shorts Lab, research, chat...). Allowed only while (a) the month's extras stay inside
    GROWTH_ALLOWANCE_INR and (b) after this spend the remaining slots' production still fits. Extras pause first; production is never squeezed."""
    if kind == "quality":                                                                     # v12 V4c step 14: the quality pocket pays only a change that WON its experiment
        row = _decision(ref)
        won = row is not None and str(row.get("class")) == "C" and str(row.get("state")) in ("kept", "verified")
        if not won: return False, "a quality spend needs a change that won its experiment"
        if est_inr <= quality_fund_left_inr(): return True, "quality pocket"
        return False, f"the quality pocket has Rs {quality_fund_left_inr():.0f} left"
    if kind == "push":                                                                        # ROLES B5 (item 639): the push's daily Short on a winner - ONLY its part pays it
        left = _push_winner_left()
        return (True, "the push's winner part") if est_inr <= left else (False, f"the push's winner part has Rs {left:.0f} left")
    if kind == "breakout":                                                                    # v11: breakout follow-ups first use the carried-in fund
        if est_inr <= breakout_fund_left_inr(): return True, "breakout fund"
    if own_spend_inr() + est_inr > S("BUDGET_GUARD_PCT", float) / 100.0 * cap_inr():          # v11: the 90% guard pauses extras (never production); v12 V4: of his own money. P2-M2 (audit MONEY L7): `if`, not `elif` - a breakout extra its fund cannot pay meets the guard like every other extra
        _guard_alert()
        return False, f"paused: the month is at {100 * own_spend_inr() / max(1.0, cap_inr()):.0f}% of the cap (guard {S('BUDGET_GUARD_PCT', float):.0f}%)"
    spent = month_spend_of(_prefixes("GROWTH_ITEMS"))
    if spent + est_inr > S("GROWTH_ALLOWANCE_INR", float): return False, f"growth allowance used (Rs {spent:.0f} of Rs {S('GROWTH_ALLOWANCE_INR', float):.0f})"
    left_slots = max(0, min(episodes_left_this_month(), max_long_videos() - long_videos_this_month()))
    need = left_slots * full_episode_inr()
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
        NT.send("budget_guard", f"Budget guard: Rs {own_spend_inr():.0f} of Rs {cap_inr():.0f} spent this month. Extras (spin-offs, tool tests, Shorts above 1 a day) "
                "are paused; scheduled long episodes keep their money.", [("OK", "OK")], tier="now", default="ok", expires_h=48, dedupe_key=f"guard|{mk}")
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
    return {d: float(caps[d]) for d in caps if _holds(REG, d) and (res or d not in ("D2", "D3"))}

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
        return round(sum(max(0.0, cap - REG.spent(d)) for d, cap in _org_wired_caps().items()), 2)
    except Exception as e:
        log(f"organisation reserve not computed: {str(e)[:100]}", "WARN"); return 0.0

def own_spend_inr(now=None):
    """v12 V4: what HIS money paid this month - the list-price spend less what the Claude credit covered (finance.cover: 0 with STRATEGY_ON FALSE or
    the lane closed, at most CREDIT_COVER_MONTH_MAX_INR - beyond it Claude's rows count against his cap again and the cap is the breaker it was) and
    less the credit's wide lanes' own cover (finance.wide_cover, v12 V4c step 2: a row of a wide lane is never his money)."""
    from whatifs.org import finance as FIN
    return month_spend() - FIN.cover(now) - FIN.wide_cover(now)

def remaining_inr(): return cap_inr() - own_spend_inr()

# item 630 (TOOLS I2, AMENDMENT 1): A BUILD IS A MAINTENANCE JOB AND NEVER TAKES MONEY A VIDEO NEEDS
BUILD_ITEM = "build_claude"          # the Cost_Log item (and role) of a build (builds.dispatch writes it)

def builds_spent_inr():
    """This month's build rows (Cost_Log item build_claude), in rupees. Its own reading (month_spend_of's rule, this item only): a reader of
    the growth or earmark lines is never asked for it."""
    mk = now_utc().strftime("%Y-%m"); tot = 0.0
    for r in store().rows("Cost_Log"):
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
    spent = builds_spent_inr(); whole = max(0.0, S("BUDGET_MAINT_RESERVE_INR", float))
    if spent <= 0 or whole <= 0 or getattr(build_reserve_used_inr, "_busy", False): return 0.0
    build_reserve_used_inr._busy = True
    try:
        sp = split(now); free = sp["free_inr"] - max(0, sp["plan"] - sp["fit"]) * sp["short_inr"]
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
    maint = max(0.0, max(0.0, S("BUDGET_MAINT_RESERVE_INR", float)) - build_reserve_used_inr() + min(0.0, room))      # production's overshoot into the reserve is not there to spend
    sp = split(now)
    free = sp["free_inr"] - max(0, sp["plan"] - sp["fit"]) * sp["short_inr"] + (sp["reserve_inr"] if repair else 0.0)      # every planned Short counts, not only those that fit
    stop = float("inf") if repair else max(0.0, S("BUILDS_MONTH_INR", float) - builds_spent_inr())
    return round(max(0.0, min(stop, maint + max(0.0, free))), 2)

def production_room_inr():
    """v8.7: what production may still spend this month. The maintenance reserve is kept INSIDE the cap (it was above it until v8.6, so a month could total
    the cap + Rs 100): production stops BUDGET_MAINT_RESERVE_INR below the cap; the last part is for maintenance jobs and an in-flight overshoot only."""
    from whatifs.org import floor as FLR                                                                              # imported here: floor imports governor
    return (remaining_inr() - (max(0.0, S("BUDGET_MAINT_RESERVE_INR", float)) - build_reserve_used_inr()) - earmark_left_inr() - specials_left_inr()      # v9.4a/v10: earmarks are never production money; item 630 (AMENDMENT 1): a build paid from the maintenance part leaves production's room as it was
            - breakout_fund_left_inr()                                                                                     # v11: nor is the breakout fund
            - quality_fund_left_inr()                                                                                      # v12 V4c step 14: nor the quality pocket
            - org_left_inr()                                                                                               # v12 B5: nor the organisation's thinking caps
            - _push_winner_left()                                                                                          # ROLES B5 (item 639): nor the push's winner part
            - FLR.pilot_left_inr())                                                                                        # code review C18 (8), RULINGS_U1c 4.2: nor what is left for a pilot still owed

def episodes_left_this_month(now=None):
    from zoneinfo import ZoneInfo
    days = [d.strip()[:3] for d in publish_days().split(",")]
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    today = (now or now_utc()).astimezone(ZoneInfo("America/New_York")).date(); n = 0; d = today      # v12 V4: time can be planted (None = today)
    while d.month == today.month:
        if names[d.weekday()] in days: n += 1
        d += dt.timedelta(days=1)
    return max(1, n)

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
    long = full_episode_inr() * S("BUDGET_SAFETY_MARGIN", float)
    long_left = max(0, min(episodes_left_this_month(now), int(n_long) - long_videos_this_month(now)))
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

def _balance(provider):
    """USD left with the provider: his recorded recharges minus its Cost_Log spending (plus the open Claude credit line). REVIEW1 A2: None when no
    recharge is told (`fund_told`) and no line is open - never a balance built from a shipped default; the provider's own page is then the word."""
    cell = "FAL_FUNDED_USD" if provider == "fal" else "ANTHROPIC_FUNDED_USD"
    bal = S(cell, float) - lifetime_spend_usd(provider) if fund_told(cell) else None
    if provider == "anthropic":                                                               # v12 V4: the router knows the Claude credit while its lane is open
        from whatifs.org import finance as FIN
        c = FIN.lane()
        if c: bal = (bal or 0.0) + c["left_inr"] / (S("USD_INR", float) or 99.0)
    return bal
def monthly_cap_reached(maintenance=False):
    """Stop starting new paid generations once logged/active-session costs hit the monthly cap.
    maintenance=True (trend scout / policy watch / playbook research, learning, brief) may use the BUDGET_MAINT_RESERVE_INR kept INSIDE the cap (v8.7)."""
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
    return dict(out, living_s=lf, living_target_s=max(lf, out["target_s"] - own), inr_s=round(usd * (S("USD_INR", float) or 99.0), 4))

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
    sh = FMT.short_shares(); tot = sum(sh.values()) or 1
    return sum(CG.total(CG.lines("short", fmt=f)) * w for f, w in sh.items()) / tot

def _org_caps_inr():
    """The monthly caps of the wired departments that think for money (their whole caps: the month's plan is made before anything is spent)."""
    if budget_mode() == "runway": return 0.0
    try:
        from whatifs.org import runner as ORG, registry as REG
        if not ORG.on(): return 0.0
        caps = REG.caps(); res = S("RESEARCH_ON", bool)
        return float(sum(float(caps[d]) for d in caps if _holds(REG, d) and (res or d not in ("D2", "D3"))))
    except Exception: return 0.0

def month_room_inr():
    """What a whole month has for production BEFORE anything is spent: the cap less the breakout fund (it has its own use), the maintenance
    reserve, the owner's earmarks and the organisation's thinking caps."""
    run = budget_mode() == "runway"
    return (cap_inr() - breakout_fund_inr() - max(0.0, S("BUDGET_MAINT_RESERVE_INR", float)) - (0.0 if run else S("BUDGET_EARMARK_INR", float))
            - (0.0 if run or not S("SPECIALS_ON", bool) else S("SPECIALS_EARMARK_INR", float)) - _org_caps_inr())

def line_usd_s():
    """THE LINE (v12 V2d): the highest price, in USD for one second of hero clip, at which the month's whole plan still fits - the long videos
    with the safety margin, SHORTS_PER_MONTH Shorts, everything that is not a hero clip at its own price, and MONTH_RESERVE_INR kept free. The clip
    market picks the best-ranked model at or under it (whatifs/clips.py). It does not depend on the PRICE of the model in use."""
    from whatifs import costguard as CG, formats as FMT
    u = S("USD_INR", float) or 99.0; m = S("BUDGET_SAFETY_MARGIN", float); n_long = max_long_videos(); n_short = max(0, S("SHORTS_PER_MONTH", int)) if S("SHORTS_TRACK_ON", bool) else 0
    def split_of(L):                                              # v12 V2d-b: the living seconds of the floor are seconds of the same market - the line must pay them too
        hero = [l for l in L if l["key"] == "hero_clips" or (l["key"] == "living_clips" and l.get("unit") == "s")]
        return (CG.total(L) - sum(l["inr"] for l in hero)), float(sum(l["n"] for l in hero))
    lo, ls = split_of(CG.lines("long")); sh = FMT.short_shares(); tot = sum(sh.values()) or 1; so = ss = 0.0
    for f, w in sh.items():
        o, s_ = split_of(CG.lines("short", fmt=f)); so += o * w / tot; ss += s_ * w / tot
    secs = n_long * ls * m + n_short * ss
    if secs <= 0: return 0.0
    return max(0.0, (month_room_inr() - max(0.0, S("MONTH_RESERVE_INR", float)) - n_long * lo * m - n_short * so) / secs / u)

def split(now=None):
    """THE MONTH'S SPLIT as the money sees it NOW: what production may still spend, what the long videos still to come need (with the safety
    margin), the part of MONTH_RESERVE_INR that belongs to the days left, what one Short costs - and how many Shorts FIT beside the long videos:
    this month in all (`fit`) against what SHORTS_PER_MONTH asks (`plan`). `fits` False = the plan is larger than the money: the cadence makes
    `fit` Shorts, spread over the month, and the owner is told once (split_tell)."""
    import calendar
    from whatifs import shorts2 as SH
    now = now or now_utc(); days = calendar.monthrange(now.year, now.month)[1]; left_days = days - now.day + 1
    plan = max(0, S("SHORTS_PER_MONTH", int)); made = SH.made_this_month(now)
    long_left = max(0, min(episodes_left_this_month(), max_long_videos() - long_videos_this_month()))
    need_long = long_left * full_episode_inr() * S("BUDGET_SAFETY_MARGIN", float)
    reserve = max(0.0, S("MONTH_RESERVE_INR", float)) * left_days / days
    room = production_room_inr(); one = max(1.0, short_inr()); ah = 0.0
    if S("CREDIT_AHEAD_ON", bool):           # PR11 G0b (ships OFF): the cover the open credit line will still pay; OFF = ah stays 0.0, list prices as before
        from whatifs.org import finance as FIN; ah = FIN.ahead(now, long_left, max(0, plan - made))
    more = max(0, int((room + ah - need_long - reserve) // one))
    fit = made + min(max(0, plan - made), more)
    return {"room_inr": round(room, 0), "long_left": long_left, "long_inr": round(full_episode_inr(), 1), "need_long_inr": round(need_long, 0), "reserve_inr": round(reserve, 0),
            "short_inr": round(one, 1), "made": made, "plan": plan, "fit": fit, "more": more, "fits": fit >= plan, "days_left": left_days,
            "free_inr": round(room + ah - need_long - reserve - max(0, fit - made) * one, 0)}

def split_tell(now=None):
    """Once a month, when fewer Shorts fit the money than SHORTS_PER_MONTH asks: one message with both numbers and why. True = sent now."""
    now = now or now_utc(); mk = now.strftime("%Y-%m")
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
    left = episodes_left_this_month(); need = full_episode_inr() * S("BUDGET_SAFETY_MARGIN", float) * left
    room = production_room_inr()
    return {"room_inr": round(room, 0), "videos_left": left, "need_inr": round(need, 0), "headroom_inr": round(room - need, 0),
            "per_video_inr": round(full_episode_inr(), 0), "cap_inr": round(cap_inr(), 0), "spent_inr": round(own_spend_inr(), 0)}      # v12 V4: his own money

def kling4_proposal():
    """A 4th Kling clip is proposed ONLY when the headroom pays for it in every remaining video (with the safety margin). None otherwise."""
    if not S("KLING_4TH_PROPOSE_ON", bool) or S("KLING_CLIPS", int) >= 4: return None
    h = headroom(); extra = S("PRICE_KLING_USD", float) * S("USD_INR", float) * S("BUDGET_SAFETY_MARGIN", float) * h["videos_left"]
    if h["headroom_inr"] < extra: return None
    return (f"Headroom this month: about Rs {h['headroom_inr']:.0f} after the {h['videos_left']} remaining video(s) at full quality. A 4th Kling clip in each "
            f"costs about Rs {extra:.0f} in total, so it fits: set KLING_CLIPS to 4 in Settings to use it (set it back to 3 any time).")

def gemini_left_usd():
    """Estimated prepaid Gemini credit left (GEMINI_FUNDED_USD minus everything logged for provider google, TTS included). None = not tracked."""
    f = S("GEMINI_FUNDED_USD", float)
    return None if f <= 0 else f - lifetime_spend_usd("google")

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

def can_start_episode():
    """(ok, reason). False = do not start paid work for a new episode this month; already scheduled videos still publish."""
    if long_videos_this_month() >= max_long_videos() + _makeup_room():
        return False, f"{budget_mode()} mode makes at most {max_long_videos()} long videos a month (this month's are done)"
    need = min_episode_cost_inr() * S("BUDGET_SAFETY_MARGIN", float); rem = production_room_inr()
    return rem >= need, f"Rs {rem:.0f} left for production this month (Rs {S('BUDGET_MAINT_RESERVE_INR', float):.0f} of the cap is kept for maintenance), a minimum episode needs about Rs {need:.0f}"

def _left_ok(provider):
    """REVIEW1 A2: more than USD 0.40 left with the provider - or a balance not told (`_balance` None), which never stops a paid call by itself."""
    b = _balance(provider); return b is None or b > 0.4

def fal_allowed():
    # Do not start new image/video jobs once the monthly budget is exhausted.
    return not monthly_cap_reached() and (S("AUTO_RELOAD_ON", bool) or _left_ok("fal"))

def claude_allowed():
    # When the cap is reached, model routing should prefer non-Claude fallback providers.
    return not monthly_cap_reached() and (S("AUTO_RELOAD_ON", bool) or _left_ok("anthropic"))

def opus_allowed(): return claude_allowed() and production_room_inr() > 150

def runway_days(provider):
    if provider == "anthropic":                                                               # v12 V4: no top-up mail while free Claude credit is left
        from whatifs.org import finance as FIN
        if FIN.lane(): return 999
    usd = lifetime_spend_usd(provider)
    rows = [r for r in store().rows("Cost_Log") if r.get("provider") == provider]
    if not rows: return 999
    first = min(str(r["ts"]) for r in rows)
    try: days = max(1.0, (now_utc() - dt.datetime.strptime(first, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)).days or 1)
    except Exception: days = 30
    per_day = usd / days; bal = _balance(provider)
    return 999 if per_day <= 0 or bal is None else bal / per_day      # REVIEW1 A2: no runway from a balance not told - no "runs out in N days" built on a shipped default

