"""The North-Star tracker: weekly YouTube Analytics progress toward the Partner Program thresholds. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, datetime as dt
from whatifs.core import S, log, store, iso, now_utc, FAKE, scrub, set_setting

def _query(start, end, metrics, dims="creatorContentType", currency=None):
    if FAKE: return {"rows": []}
    import requests
    from whatifs.publish import gheaders
    r = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", params={"ids": "channel==MINE", "startDate": start, "endDate": end,
                     "metrics": metrics, "dimensions": dims, **({"currency": currency} if currency else {})}, headers=gheaders(), timeout=30)
    return r.json() if r.status_code < 300 else None      # v12 B8 (MISS 204): a refused request is no answer, never zeros

def progress(now=None):
    now = now or now_utc(); d = lambda n: (now - dt.timedelta(days=n)).strftime("%Y-%m-%d")
    y = _query(d(365), d(0), "estimatedMinutesWatched,subscribersGained,subscribersLost")
    if y is None: return None
    hours, subs = 0.0, 0
    for row in y.get("rows", []) or []:
        kind, mins, g, l = row[0], float(row[1]), int(row[2]), int(row[3]); subs += g - l
        if str(kind).lower() != "shorts": hours += mins / 60          # JOB 38 (G1): Google's docs list the value as SHORTS - either case is a Short
    q = _query(d(90), d(0), "engagedViews")
    if q is None: return None
    shorts = sum(int(r[1]) for r in (q.get("rows") or []) if str(r[0]).lower() == "shorts")
    uploads = len([e for e in store().rows("Episodes") if e.get("yt_id") and str(e.get("slot_et", "")) >= d(90)])
    return {"subs": subs, "hours": round(hours, 1), "shorts_views_90d": shorts, "uploads_90d": uploads, "at": iso()}

# YEARS K1: the channel's own income. YouTube's pages, read 22 Dec 2026 (developers.google.com, Analytics reports.query and its channel reports): metric estimatedRevenue,
# in the money of the optional parameter `currency` (its default is US dollars); with dimension `month` both dates are the first day of the month; a channel outside
# the Partner Programme is refused (403); the numbers are 48 to 72 hours late and "subject to month-end adjustment". The sign-in holds the scope already (core.SCOPES).
def income(month):
    """A closed month's estimate by kind: {"short"|"long": (rupees, views)}. None = refused; {} = no row. What is not a Short counts as long, as `progress` counts it."""
    q = _query(f"{month}-01", f"{month}-01", "estimatedRevenue,views", dims="month,creatorContentType", currency="INR")
    if q is None: return None
    out = {}
    for row in q.get("rows") or []:
        try: k, inr, v = ("short" if str(row[-3]).lower() == "shorts" else "long"), float(row[-2]), int(float(row[-1]))
        except (TypeError, ValueError, IndexError): continue
        a = out.get(k, (0.0, 0)); out[k] = (a[0] + inr, a[1] + v)
    return out

def income_days(now=None):
    """[(day, rupees)] of the newest processed days, oldest first (three weeks asked for); None = refused."""
    now = now or now_utc(); d = lambda n: (now - dt.timedelta(days=n)).strftime("%Y-%m-%d")
    q = _query(d(24), d(0), "estimatedRevenue", dims="day", currency="INR")
    if q is None: return None
    out = []
    for row in q.get("rows") or []:
        try: out.append((dt.date.fromisoformat(str(row[0])[:10]).isoformat(), float(row[1])))
        except (TypeError, ValueError, IndexError): continue
    return sorted(out)

def kinds_90(now=None):
    """What each kind brought in 90 days: {"short"|"long": {"subs" (gained), "hours", "views" (counted)}}, by the two requests `progress` makes. None = refused."""
    now = now or now_utc(); d = lambda n: (now - dt.timedelta(days=n)).strftime("%Y-%m-%d"); out = {k: {"subs": 0, "hours": 0.0, "views": 0} for k in ("short", "long")}
    a, b = _query(d(90), d(0), "estimatedMinutesWatched,subscribersGained,subscribersLost"), _query(d(90), d(0), "engagedViews")
    if a is None or b is None: return None
    kind = lambda r: out["short" if str(r[0]).lower() == "shorts" else "long"]
    for r in a.get("rows") or []: kind(r)["hours"] += float(r[1]) / 60; kind(r)["subs"] += int(float(r[2]))
    for r in b.get("rows") or []: kind(r)["views"] += int(float(r[1]))
    return out

def views_28(now=None):
    """The channel's views a day over its last 28 PROCESSED days: ONE request of YouTube Analytics' channel report "User activity ... for
    specific time periods" (dimension day, metric views) - one unit of the Analytics API's own quota ("Each API request that you make counts as
    one unit", its Data Model page, read 7 Dec 2026), never the Data API's 10,000 units. Analytics is 48 to 72 hours late, so the window ends at
    the last day YouTube has processed. {"total", "days": [[YYYY-MM-DD, views], ...] oldest first, "to"}; None when YouTube refused or sent no
    day - an unknown is never 0 (v12 B8, MISS 204)."""
    now = now or now_utc(); d = lambda n: (now - dt.timedelta(days=n)).strftime("%Y-%m-%d")
    q = _query(d(31), d(0), "views", dims="day")
    if q is None: return None
    days = {}
    for row in q.get("rows") or []:
        try: day, v = dt.date.fromisoformat(str(row[0])[:10]), int(float(row[1]))
        except (TypeError, ValueError, IndexError): continue
        days[day] = v
    if not days: return None
    to = max(days); keep = sorted((k, v) for k, v in days.items() if k > to - dt.timedelta(days=28))
    return {"total": sum(v for _, v in keep), "days": [[k.isoformat(), v] for k, v in keep], "to": to.isoformat()}

def check(now=None):
    if not S("YPP_WATCH_ON", bool): return None
    try: p = progress(now)
    except Exception as e: log(f"YPP progress not read: {scrub(e)[:100]}", "WARN"); return None
    if p is None: log("the scoreboard was not read today: YouTube refused the request", "WARN"); return None      # v12 B8 (MISS 204)
    set_setting("YPP_PROGRESS", json.dumps(p))
    ok = p["subs"] >= 500 and p["uploads_90d"] >= 3 and (p["hours"] >= 3000 or p["shorts_views_90d"] >= 3_000_000)
    from whatifs import scoreboard as SB
    silent = False
    if ok:
        try: bar = SB.bars(now); silent = bool(SB.can_tell() and int(bar["subs"]) <= 500 and SB.met(SB._rows()[-1], bar))      # READERS_B9_sf 1+2: silent ONLY while the Scoreboard's own newest row meets that bar (apply_now tells it); a bar or a row that cannot be read tells him here
        except Exception as e: log(f"ypp: the Scoreboard's bar could not be read, the 500-tier card is sent: {scrub(e)[:100]}", "WARN")
    if ok and not silent:          # ROLES B4 (item 636): the Scoreboard's first tier tells the 500 tier while its newest row meets it (YPP_FIRST_BARS)
        try: fb = SB.first_bar(now); silent = bool(fb is not None and SB.can_tell() and int(fb["subs"]) <= 500 and SB.met(SB._rows()[-1], fb))
        except Exception as e: log(f"ypp: the Scoreboard's first tier could not be read, the 500-tier card is sent: {scrub(e)[:100]}", "WARN")
    if ok and not silent:          # v12 B9 (step 8b) + RULINGS_U3d 7: one teller PER BAR - the Scoreboard's apply_now tells only the bar of the day; the 500 tier is ypp.check's unless that bar IS the tier and its row meets it
        from whatifs import notify as NT
        NT.send("ypp_tier", f"You may now qualify for YouTube's 500-subscriber tier ({p['subs']} subs, ~{p['hours']:.0f} long-form hours). Open Studio > Earn: if it says eligible, apply. This unlocks Hype, Shopping affiliate and memberships.",
                tier="now", urgent=True, dedupe_key="ypp_tier_500")
    return p
