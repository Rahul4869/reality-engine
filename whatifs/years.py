"""The years: what the channel reads and decides by itself once a month - its own income, the phase it is in, the kind that leads, his one line. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt
from whatifs.core import S, log, store, now_utc, scrub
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
