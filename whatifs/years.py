"""The years: what the channel reads and decides by itself once a month - its own income, the phase it is in, the kind that leads, his one line. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, math
from whatifs.core import S, log, store, now_utc, parse_iso, set_setting
from whatifs import governor as G

# ---------------------------------------------------------------- the income (K1): YouTube's own estimate, one row a kind and month; it moves no mode, no count and no money
MARK = "(YouTube's estimate)"      # a row of ours, known by its source: his typed rows never end so
SOURCE = {"short": "youtube shorts " + MARK, "long": "youtube long " + MARK}
KEEP_FROM_DAY = 5                  # a month is asked for from the 5th of the next: Analytics is 48 to 72 hours late
RATE_FELL, VIEWS_HELD, ZERO_DAYS, SILENT_FROM_DAY = 0.5, 0.8, 14, 10

def back(now, n=1):
    """The month n months before now's, as YYYY-MM."""
    i = now.year * 12 + now.month - 1 - n; return f"{i // 12:04d}-{i % 12 + 1:02d}"

def name(month): return f"{dt.date.fromisoformat(month + '-01'):%B %Y}"

def _ours(r): return str(r.get("source") or "").strip().endswith(MARK)

def _youtubes(r):
    """Is a row he typed YouTube's own money? (dash._money's words: 'affiliate' is not, 'youtube' and 'ads' are)"""
    s = str(r.get("source") or "").lower(); return not _ours(r) and "affil" not in s and ("youtube" in s or "ad" in s)

def _rows(month=None): return [dict(r, month=G.month_key(r.get("month")), raw=r.get("month")) for r in store().rows("Revenue_Log") if month is None or G.month_key(r.get("month")) == month]

def earned(month):
    """What a month brought, by kind: {"short", "long"} from our own rows (YouTube's estimate), "typed" = every row he typed, "other" 0. None = no row at all."""
    rows = _rows(month)
    if not rows: return None
    out = {"short": 0.0, "long": 0.0, "other": 0.0, "typed": 0.0}
    for r in rows: out[next((k for k, s in SOURCE.items() if s == str(r.get("source")).strip()), "other") if _ours(r) else "typed"] += G.money_num(r.get("inr_received"))
    return out

def total(month):
    e = earned(month); return None if e is None else sum(e.values())

def income_keep(now=None):
    """Daily from the 5th: the month before's income onto tab Revenue_Log, one row a kind, found again by month and source and corrected (YouTube adjusts a month at
    its end), never doubled. A row he typed is never touched; where he typed YouTube's own money for the month, ours stands beside it with an empty amount. A refused
    or empty answer writes nothing - an unknown is never 0 - and Rs 0 is written only once a month before has earned."""
    now = now or now_utc()
    if not S("INCOME_READ_ON", bool) or now.day < KEEP_FROM_DAY: return 0
    from whatifs import ypp as YPP
    month = back(now); got = YPP.income(month)
    if not got: return 0
    rows = _rows(); had = any(_ours(r) and G.money_num(r.get("inr_received")) > 0 for r in rows); typed = any(_youtubes(r) and r["month"] == month for r in rows); n = 0
    for k, (inr, views) in got.items():
        mine = next((r for r in rows if r["month"] == month and str(r.get("source")).strip() == SOURCE[k]), None)
        if mine is None and inr <= 0 and not had: continue
        val = "" if typed else f"{inr:.2f}"; note = f"YouTube's estimate Rs {inr:,.2f}, read {now:%Y-%m-%d}" + ("; your own row for YouTube counts" if typed else "; the payment follows later")
        if mine is None: store().append("Revenue_Log", [{"month": month, "source": SOURCE[k], "inr_received": val, "note": note, "views": str(views)}])
        elif (bool(str(mine.get("inr_received") or "").strip()), G.money_num(mine.get("inr_received")), G.money_num(mine.get("views"))) != (bool(val), G.money_num(val), float(views)):      # by number: a Sheet shows 40.00 as 40
            store().update_where("Revenue_Log", {"month": mine["raw"], "source": mine["source"]}, {"inr_received": val, "note": note, "views": str(views)})
        else: continue
        n += 1; log(f"income of {month}, {k}: Rs {inr:,.2f} for {views:,} views (YouTube's estimate)")
    return n

def _rate(month, kind):
    """(rupees per 1,000 views, views) of a kind in a month from our own row; None = not known."""
    r = next((r for r in _rows(month) if str(r.get("source")).strip() == SOURCE[kind]), None); v = G.money_num((r or {}).get("views"))
    return (G.money_num(r.get("inr_received")) * 1000 / v, v) if r and v > 0 and str(r.get("inr_received") or "").strip() else None

def watch(now=None):
    """What his line says when the money changes its shape: words only, nothing is changed and nobody is asked. (1) a kind's rupees per 1,000 views at half or less of
    its three months before while its views held; (2) nothing earned for 14 processed days after two earning months running; (3) no answer for a month by the 10th."""
    now = now or now_utc(); out = []; m1 = back(now)
    for k, word in (("short", "Shorts"), ("long", "Long videos")):
        a = _rate(m1, k); before = [_rate(back(now, n), k) for n in (2, 3, 4)]
        if a is None or None in before: continue
        rate, views = (sum(x[i] for x in before) / 3 for i in (0, 1))
        if rate > 0 and a[0] <= RATE_FELL * rate and a[1] >= VIEWS_HELD * views:
            out.append(f"{word} paid Rs {a[0]:.2f} per 1,000 views in {name(m1)}, against Rs {rate:.2f} in the three months before, while the views held: ads limited or rates fell. Nothing is changed.")
    earning = [m for m in sorted({r["month"] for r in _rows() if _ours(r)}) if (total(m) or 0) > 0]
    if any(back(dt.date.fromisoformat(b + "-01")) == a for a, b in zip(earning, earning[1:])):
        from whatifs import ypp as YPP
        days = YPP.income_days(now)
        if days and len(days) >= ZERO_DAYS and all(v <= 0 for _d, v in days[-ZERO_DAYS:]): out.append(f"Nothing was earned for {ZERO_DAYS} days (to {days[-1][0]}) after months that earned. Nothing is changed; the reason stands in YouTube Studio, under Earn.")
    if now.day >= SILENT_FROM_DAY and earned(back(now, 2)) and any(_ours(r) for r in _rows(back(now, 2))) and not any(_ours(r) for r in _rows(m1)):
        out.append(f"YouTube has given no answer about the income of {name(m1)} yet; it is asked again every day.")
    return out

def newest_income():
    """The newest month with money on it: {"month", "inr", "est"} (est = our row, YouTube's estimate); None = nothing was ever earned."""
    ms = sorted({r["month"] for r in _rows() if r["month"] and G.money_num(r.get("inr_received")) > 0})
    return {"month": ms[-1], "inr": total(ms[-1]), "est": any(_ours(r) and G.money_num(r.get("inr_received")) > 0 for r in _rows(ms[-1]))} if ms else None

# ---------------------------------------------------------------- the phase and the kind that leads (K2): one reading a day, from the channel's own numbers only
READ_KEEP_D = 7                    # an older reading leads nothing: a week without an answer is no evidence
LEAD_DAYS = 90                     # what a kind brought and what it cost, over the same days
LEAD_MIN_SUBS = 10                 # fewer new subscribers than this from the better kind: a gap of three times is chance (10 against 3 at the same money: about 1 in 20)
UNIT_WORDS = {"subs": "new subscribers", "road": "progress on the nearer of watch hours and Shorts views", "income": "income"}

def phase(now=None):
    """BARS until income is read two months running, then EARNING; when the income stops it is the bars again. The month before is asked for from the 5th: until its row is there the two months before it count."""
    now = now or now_utc(); a, b, c = ((total(back(now, n)) or 0) > 0 for n in (1, 2, 3))
    return "EARNING" if (a and b) or (b and c and earned(back(now)) is None) else "BARS"

def _spent(ids, since, until=None):
    """The rupees of Cost_Log booked on these films between two times (what a kind cost)."""
    out = 0.0
    for r in store().rows("Cost_Log"):
        t = parse_iso(r.get("ts"))
        if r.get("basis") != "summary" and str(r.get("episode_id") or "") in ids and t and since <= t and (until is None or t < until): out += G.money_num(r.get("inr"))
    return out

def furthest(now=None):
    """(the bar that is furthest away: "subs" or "road", its gate, days) at the newest Scoreboard reading - subscribers, or the nearer of watch hours and Shorts views -
    of the first tier until it is met, then of the full gate. ("", None, None) with no reading or both met. A bar not reached at this pace is the furthest; of two
    such the one with the smaller share done."""
    from whatifs import scoreboard as SB
    rows = SB._rows()
    if not rows or SB._num(rows[-1].get("subs"), int) is None: return "", None, None
    r = rows[-1]; bar = next((b for b in (SB.first_bar(now), SB.bars(now)) if b and not SB.met(r, b)), None)
    if bar is None: return "", None, None
    def days(key, cast, need):
        v, p = SB._num(r.get(key), cast) or 0, SB._pace(rows, key, cast)
        return (0 if v >= need else math.inf if not p or p <= 0 else math.ceil((need - v) / p)), v / max(1, need)
    subs = days("subs", int, int(bar["subs"])); road = min(days("hours", float, int(bar["hours"])), days("shorts_90", int, int(bar["shorts"])), key=lambda x: (x[0], -x[1]))
    u = "subs" if (subs[0], -subs[1]) >= (road[0], -road[1]) else "road"; d = subs[0] if u == "subs" else road[0]
    return u, bar, (None if d == math.inf else d)

def lead_keep(now=None):
    """Once a day (the learning job): which kind brings LEAD_MIN_X times or more per rupee of what counts now - BARS: the furthest bar, each kind by its own share of it;
    EARNING: income. Kept in the cell LEAD_READ; the split of the month (strategy.py) reads it. Too few ripe films, or a gap under the line: nobody leads. None = YouTube
    refused: the last reading stands for READ_KEEP_D days."""
    from whatifs import ypp as YPP
    from whatifs.org import strategy as STR
    now = now or now_utc(); ph = phase(now); since = now - dt.timedelta(days=LEAD_DAYS); st = store()
    ids = {"short": {str(r.get("id")) for r in st.rows("Specials") if r.get("kind") == "short"}, "long": {str(e.get("episode_id")) for e in st.rows("Episodes")}}
    ripe = {"short": sum(1 for _a, t, _v in STR.short_items(st) if t >= since), "long": sum(1 for _a, _t, _v, at in STR.long_items(st) if at and at >= since)}
    out = {"day": f"{now:%Y-%m-%d}", "phase": ph, "unit": "", "kind": "", "x": None, "why": "", "days": None}
    if ph == "EARNING":
        unit = "income"; ms = [m for m in (back(now, n) for n in (1, 2, 3, 4)) if earned(m)][:3]
        got = {k: sum((earned(m) or {}).get(k, 0.0) for m in ms) for k in ("short", "long")}
        spent = {k: sum(_spent(ids[k], T0, T1) for T0, T1 in ((_first(m), _first(back(_first(m), -1))) for m in ms)) for k in got}
    else:
        unit, bar, out["days"] = furthest(now); spent = {k: _spent(ids[k], since) for k in ids}; got = {}
        if unit:
            k90 = YPP.kinds_90(now)
            if k90 is None: return None
            got = ({k: float(v["subs"]) for k, v in k90.items()} if unit == "subs" else
                   {"short": k90["short"]["views"] / max(1, int(bar["shorts"])), "long": k90["long"]["hours"] / max(1.0, int(bar["hours"]) * LEAD_DAYS / 365)})
    out["unit"] = unit; few = [f"{ripe[k]} {k}" for k, need in (("short", S("LEAD_MIN_SHORTS", int)), ("long", S("LEAD_MIN_LONG", int))) if ripe[k] < need]
    if not unit: out["why"] = "no bar is open and no income is read yet"
    elif few: out["why"] = f"too few measured films to compare ({' and '.join(few)} in {LEAD_DAYS} days)"
    elif min(spent.values()) <= 0: out["why"] = "what a kind cost is not known"
    else:
        per = {k: got[k] / spent[k] for k in got}; hi = max(per, key=per.get); lo = "long" if hi == "short" else "short"
        x = math.inf if per[lo] <= 0 < per[hi] else (per[hi] / per[lo] if per[lo] > 0 else 1.0); thin = unit == "subs" and got[hi] < LEAD_MIN_SUBS
        out["x"] = round(min(x, 99.0), 1); word = {"short": "Shorts bring", "long": "long videos bring"}[hi]
        if x >= S("LEAD_MIN_X", float) and not thin: out["kind"] = hi; out["why"] = f"{word} {'more than 99' if x > 99 else format(out['x'], 'g')} times the {UNIT_WORDS[unit]} per rupee over {LEAD_DAYS} days"
        else: out["why"] = "neither kind brings " + format(S("LEAD_MIN_X", float), "g") + f" times the {UNIT_WORDS[unit]} per rupee" + (" on enough of them" if thin else "")
    set_setting("LEAD_READ", json.dumps(out)); return out

def _first(month): return dt.datetime(int(month[:4]), int(month[5:7]), 1, tzinfo=dt.timezone.utc)

def lead_read(now=None):
    """The kept reading ({} without one, or when it is older than READ_KEEP_D days)."""
    now = now or now_utc()
    try: r = json.loads(S("LEAD_READ") or "{}"); age = (now.date() - dt.date.fromisoformat(str(r["day"]))).days
    except (ValueError, TypeError, KeyError): return {}
    return r if isinstance(r, dict) and 0 <= age <= READ_KEEP_D else {}

def lead(now=None): return lead_read(now).get("kind") or ""

# ---------------------------------------------------------------- his one line (section 9 of the design): words of what is read above; no message, no card, no question
def _spent_in(month): return sum(G.money_num(r.get("inr")) for r in store().rows("Cost_Log") if r.get("basis") != "summary" and str(r.get("ts") or "").startswith(month))

def _covered():
    """The first month that covered all of his money for everything (allin.TOTAL), else the first that covered the pipeline's part of it (allin.ALL_IN) - told once it has happened."""
    from whatifs import allin as AI
    ms = sorted({r["month"] for r in _rows() if r["month"]})
    for need, words in ((AI.TOTAL, "all of the Rs {:,}"), (int(AI.ALL_IN), "the pipeline's Rs {:,}")):
        m = next((m for m in ms if (total(m) or 0) >= need), None)
        if m: return f"{name(m)} was the first month that covered {words.format(need)}."
    return ""

def _from_shorts():
    """The share of the long videos' views that came from the Shorts feed, over their newest readings ("" = not read). No rule hangs on it."""
    st = store(); ids = {str(e.get("episode_id")) for e in st.rows("Episodes")}; got = {}
    for r in st.rows("Analytics"):
        if str(r.get("episode_id")) in ids and str(r.get("from_shorts") if r.get("from_shorts") is not None else "").strip(): got[str(r["episode_id"])] = (G.money_num(r["from_shorts"]), G.money_num(r.get("views")))
    v = sum(x[1] for x in got.values()); return f"{100 * sum(x[0] for x in got.values()) / v:.0f}% of the long videos' views came from the Shorts feed." if v > 0 else ""

def subjects():
    """How many different subjects (premise.key_of: a thing and a change; else the line itself) the Shorts made so far have used."""
    from whatifs import premise as PRM
    by = PRM._bench_by_text(); return len({PRM.key_of(by.get(p) or {"premise": p}) or p for p, _t, _r in PRM._made_shorts()})

def line(now=None):
    """The month in one paragraph: the phase, the furthest bar, the month before's income and spend, what this month makes and why, what the income watch saw."""
    from whatifs import push as PU, orders as ORD
    now = now or now_utc(); r = lead_read(now); m1 = back(now); e = earned(m1); out = []
    out.append(f"{now:%B %Y}: " + ("earning." if phase(now) == "EARNING" else "working toward the Partner Programme."))
    if r.get("phase") == "BARS" and r.get("unit"):
        bar = {"subs": "subscribers", "road": "watch hours or Shorts views"}[r["unit"]]
        out.append(f"The furthest bar is {bar}: " + ("not in reach at this pace." if r.get("days") is None else f"about {int(r['days']):,} days at this pace."))
    early = not e and now.day < KEEP_FROM_DAY and S("INCOME_READ_ON", bool) and bool(earned(back(now, 2)))      # a channel that earned: its last month is not read yet
    out.append((f"The income of {name(m1)} is read from the {KEEP_FROM_DAY}th," if early else f"In {name(m1)} " + (f"Rs {sum(e.values()):,.0f} was earned" + (" " + MARK if any(_ours(x) for x in _rows(m1)) else "") if e else "nothing was read as earned"))
               + f" and Rs {_spent_in(m1):,.0f} was spent.")
    n = PU.terms(now, max(1, S("SHORTS_PER_WEEK", int)), max(0, S("SHORTS_PER_MONTH", int)))[1]; L = G.max_long_videos(); sp = G.split(now)
    pays = f" (its money pays {sp['fit']})" if not sp["fits"] and sp["fit"] < n else ""      # his cadence stands; the money of this month may not reach it
    long_ = "no long video (none may start until its judge is proven)" if G._long_shut() else f"{L} long video{'' if L == 1 else 's'}"
    out.append(f"This month plans {n} Shorts{pays} and {long_}" + (f": {r['why']}." if r.get("why") else "."))
    out.append(f"{ORD.line(now)} Subjects used so far: {subjects():,}.")
    from whatifs import occasions as OC
    gone = OC.missing(now.year) if now.month == 1 else []
    if gone: out.append("No date is known this year for " + (" and ".join([", ".join(gone[:-1]), gone[-1]]) if len(gone) > 1 else gone[0]) + ", so nothing is planned for them.")
    return " ".join(x for x in out + [_from_shorts(), _covered()] + watch(now) if x)

def line_keep(now=None):
    """Daily (the learning job): the line into the cell YEARS_LINE; his page shows it under his goal (dash._goal)."""
    now = now or now_utc(); t = line(now); set_setting("YEARS_LINE", json.dumps({"day": f"{now:%Y-%m-%d}", "text": t})); return t

def line_read():
    try: return str(json.loads(S("YEARS_LINE") or "{}").get("text") or "")
    except (ValueError, TypeError, AttributeError): return ""
