"""The scoreboard: the Partner Program's own numbers every morning, each beside the pace its bar needs. See docs/CURRENT/SYSTEM.md."""
# v12 V4 (D10): subscribers, the Shorts views that count in 90 days, the long watch hours of 12 months; one row a day in tab Scoreboard; the bars are data (YPP_BARS).
from __future__ import annotations
import json, math, datetime as dt
from whatifs.core import S, log, store, iso, now_utc, parse_iso, FAKE, scrub, DEFAULTS

SRC = "YouTube Analytics (ypp.progress, ypp.views_28) + YouTube Data channels.statistics"
PACE_DAYS = 7                                    # a subscriber pace needs a reading at least this many days old (job 95 (1): a week, was 28)
TEN_YEARS = 3650
LOOK_FIRST = " Before you tap it, look once through our newest 15 films as YouTube's reviewer will: is each one a story of its own? Every step after that, from the terms to your bank: the page docs/OWNER_MONEY_DAY.md on your GitHub."      # row 29 (the plan's T7)
APPLY_STEPS = (" The whole list: 1. Turn on 2-Step Verification on the Google account of the channel. 2. Accept the Partner Programme's terms in Studio. "
               "3. Make or link the AdSense account from inside Studio only, never on AdSense's own site. 4. Wait until Studio says 'In Progress'. "
               "5. From then on delete, hide or rename nothing on the channel until the answer comes.")      # job 95 (1): the whole list in plain words

def small_step_open(now=None):
    """Job 95 (1): may a card tell the small step (the 500-subscriber tier)? Not before the day in cell SMALL_STEP_FROM (empty or unreadable = yes)."""
    try: d = dt.date.fromisoformat(str(S("SMALL_STEP_FROM") or "").strip())
    except ValueError: return True
    return _day(now) >= d

def on():
    """The scoreboard is part of the CEO (STRATEGY_ON); FALSE = exactly the code V4 is built on (no row, no line)."""
    return S("STRATEGY_ON", bool)

def _day(now): return (now or now_utc()).astimezone(dt.timezone.utc).date()

def _his_day(d):
    """DUET 20 (20): a reading's day (its row's UTC date) as every owner text says a day - notify.his_time's own day part ("Fri 11 Dec");
    what cannot be read is shown as it came."""
    from whatifs import notify as NT
    try: return NT.his_time(dt.datetime.combine(dt.date.fromisoformat(str(d or "").strip()), dt.time(12), dt.timezone.utc)).split(",")[0]
    except ValueError: return str(d or "")

def _subs():
    """The channel's subscriber count (exact under 1,000), or None with a WARN. The signed-in channel (`mine=true`): no name or id in code."""
    if FAKE: return None
    try:
        import requests
        from whatifs import publish
        r = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "statistics", "mine": "true"}, headers=publish.gheaders(), timeout=30)
        items = (r.json() or {}).get("items") or []
        return int(items[0]["statistics"]["subscriberCount"])
    except Exception as e:
        log(f"scoreboard: the subscriber count was not read: {scrub(e)[:120]}", "WARN"); return None

def read(now=None):
    """{subs, hours, shorts_90, at}: the numbers the Partner Program counts, as YouTube's APIs give them today; None when YouTube refused."""
    from whatifs import ypp
    ypp._SUBS_READ.clear()
    p = ypp.progress(now)
    if p is None: log("the scoreboard was not read today: YouTube refused the request", "WARN"); return None      # v12 B8 (MISS 204)
    hours = round(p["hours"] * S("SCOREBOARD_ELIGIBLE_PCT", float) / 100, 1)
    try: views = ypp.views_28(now)      # finish-7dec 9a: the channel's views of 28 days for the dashboard; refused or unread -> "" on the row
    except Exception as e: log(f"scoreboard: the channel's views were not read: {scrub(e)[:120]}", "WARN"); views = None
    subs = (ypp._SUBS_READ.get("subs") if ypp._SUBS_READ.get("live") else None) if ypp._SUBS_READ.get("day") == _day(now).isoformat() else _subs()      # progress already read the count (or found it on today's row): never a second call
    return {"subs": subs, "hours": hours, "shorts_90": p["shorts_views_90d"], "views": views, "at": iso()}

def keep(now=None):
    """One row for the UTC date (a second call on that date changes nothing). Called every day by the daily learning job (manage.learn)."""
    if not on(): return None
    day = _day(now).isoformat(); st = store()
    if any(str(r.get("date") or "") == day for r in st.rows("Scoreboard")): return None
    r = read(now)
    if r is None: return None      # v12 B8 (MISS 204): no row - the line keeps yesterday's number
    v = r.get("views")
    row = {"date": day, "subs": "" if r["subs"] is None else r["subs"], "hours": r["hours"], "shorts_90": r["shorts_90"], "src": SRC,
           "views_28": "" if not v else v["total"], "views_days": "" if not v else json.dumps(v["days"], separators=(",", ":"))}
    st.append("Scoreboard", [row]); return row

def _bars():
    try: b = json.loads(S("YPP_BARS") or "[]")
    except Exception: b = []
    return [x for x in b if isinstance(x, dict)] or json.loads(DEFAULTS["YPP_BARS"][0])

def bars(now=None):
    """The bar of today: the first entry whose `until` is empty or not yet past."""
    today = _day(now).isoformat(); b = _bars()
    return next((x for x in b if not str(x.get("until") or "") or str(x["until"]) >= today), b[-1])

def _num(v, cast):
    try: return cast(v) if str(v).strip() != "" else None
    except Exception: return None

def _rows():
    """The readings of our present channel, oldest first: one of a channel that was replaced says nothing of this one (6 subscribers of the old read as "6 lost in 7 days" on the new: 1 Jan 2027)."""
    from whatifs import face
    c = face.channel_from(); first = c.date().isoformat() if c else ""
    return sorted((r for r in store().rows("Scoreboard") if str(r.get("date") or "") >= (first or "0")), key=lambda r: str(r["date"]))

def sub_pace(rows, now=None):
    """Subscribers a day at the NEWEST reading: (its subs - the subs of the newest row dated at least 28 days before it) / the days between; None
    without both. A brief can leave before the day's reading: the pace is the reading's the line shows (V4's finish C5, P8)."""
    have = [r for r in rows if _num(r.get("subs"), int) is not None]
    if not have: return None
    c = have[-1]; day = dt.date.fromisoformat(str(c["date"]))
    old = [r for r in have if str(r.get("date")) <= (day - dt.timedelta(days=PACE_DAYS)).isoformat()]
    if not old: return None
    o = old[-1]; days = (day - dt.date.fromisoformat(str(o["date"]))).days
    return (_num(c["subs"], int) - _num(o["subs"], int)) / days

def eta(v, bar, pace):
    """Days to the bar at this pace: 0 when reached; None without a positive pace."""
    if v >= bar: return 0
    if pace is None or pace <= 0: return None
    return math.ceil((bar - v) / pace)

def _keep_line(now):
    """Board L72 (25 Dec 2026): when Shorts earn and what keeps the channel active, from the cell YPP_KEEP; "" when it is empty or cannot be read."""
    try:
        k = json.loads(S("YPP_KEEP")); day = dt.date.fromisoformat(k["from"]); n = {x: int(k[x]) for x in ("shorts_pay", "hours", "shorts", "long_films", "short_films")}
    except Exception: return ""
    return (f" {'Now' if _day(now) >= day else f'From {_his_day(day.isoformat())} {day.year}'} Shorts earn only in a month with {n['shorts_pay']:,} counted Shorts views in the last 90 days; long films are not touched by that."
            f" A channel stays in the programme with {n['hours']:,} long watch hours in 12 months, or {n['shorts']:,} Shorts views in 90 days, or {n['long_films']} long films or {n['short_films']} Shorts every 90 days.")

def line(now=None):
    """The first line of his brief (both briefs, a DEMO brief too): the bars in the Partner Program's own numbers and the pace each needs."""
    if not on(): return ""
    now = now or now_utc(); rows = _rows()
    if not rows: return "Scoreboard: no reading yet (the first comes with the daily learning job)."
    r = rows[-1]; bar = bars(now); b = _bars(); later = b[b.index(bar) + 1] if bar in b and b.index(bar) + 1 < len(b) else None
    subs = _num(r.get("subs"), int); hours = _num(r.get("hours"), float) or 0.0; shorts = _num(r.get("shorts_90"), int) or 0
    bar_subs, bar_s, bar_h = int(bar["subs"]), int(bar["shorts"]), int(bar["hours"])
    if subs is None: head = "subscribers: no reading"
    else:
        pace = sub_pace(rows, now); n = eta(subs, bar_subs, pace)
        if n == 0: P = "reached"
        elif pace is None: P = "no pace yet: 28 days of readings are needed"
        elif n is None or n > TEN_YEARS: P = "more than 10 years at this pace"          # a pace of 0 or less never reaches the bar (DESIGN QUESTION D-SB2 of the typing)
        else: P = f"about {n:,} days at this pace"
        head = f"{subs} of {bar_subs:,} subscribers ({P})"
    pct = S("SCOREBOARD_ELIGIBLE_PCT", float); E = "" if pct == 100 else f" (counted at {pct:g}% eligible)"
    R = ""
    if later and str(bar.get("until") or ""):
        rise = dt.date.fromisoformat(str(bar["until"])) + dt.timedelta(days=1)
        R = f" The bars rise on {_his_day(rise.isoformat())} {rise.year}: {int(later['hours']):,} hours or {int(later['shorts']):,} Shorts views."
    D = ("" if str(r.get("date") or "") == now.date().isoformat() else
         (f" (the numbers of {_his_day(r.get('date'))}: today's reading comes with the daily learning job)" if str(r.get("date") or "") == (now.date() - dt.timedelta(days=1)).isoformat()
          else f" (the numbers of {_his_day(r.get('date'))}: today's could not be read)"))      # DUET 20 (20): his kind of date, never 2026-12-11
    R += _keep_line(now)
    fb = first_bar(now)                                                          # ROLES B4 (item 636): both gates, each as have / need with its pace in weeks
    if fb is not None: return f"Scoreboard: {_gate('first tier', fb, rows)} | {_gate('full gate', bar, rows)}{E}.{R}" + D
    return (f"Scoreboard: {head} | Shorts views that count: {shorts:,} of {bar_s:,} in 90 days - {shorts / 90:,.0f} a day, the bar needs {bar_s / 90:,.0f}"
            f" | long watch hours: {hours:.1f} of {bar_h:,} in 12 months - {hours / 365:.2f} a day, the bar needs {bar_h / 365:.1f}{E}.{R}" + D)      # RUL-MU2fix 28 + CR-MU2fix 4: he judges what he sees - yesterday's number is never shown as today's, and the brief normally leaves before the day's job

def met(r, bar):
    """v12 B9 (step 8b): one Scoreboard row meets the Partner Program's bar - its subscribers AND (its long watch hours OR its Shorts views). A row with
    no subscriber reading is never "met": a failed read is not a finding. The 3 uploads in 90 days are not in a row (the card says Studio is the proof)."""
    subs = _num(r.get("subs"), int); hours = _num(r.get("hours"), float) or 0.0; shorts = _num(r.get("shorts_90"), int) or 0
    return subs is not None and subs >= int(bar["subs"]) and (hours >= int(bar["hours"]) or shorts >= int(bar["shorts"]))

def apply_now(now=None):
    """v12 B9 (step 8b, C4 "apply the same day the bar is met"): the day our newest reading meets the bar OF THAT DAY, ONE card to apply (kind ypp_tier,
    one per bar: again only when a later, higher bar is met - never for the same bar met again after a fall, RULINGS_U3n 1); else None. Called every day by the daily learning job right after `keep`."""
    rows = _rows() if on() else []
    if not rows: return None
    r = rows[-1]; today = bars(now)
    fb = first_bar(now)                                                          # ROLES B4 (item 636): one card the day EITHER gate is met
    if fb is not None: return _apply_both(r, today, fb, now)
    if not met(r, today): return None
    subs, hours, shorts = _num(r.get("subs"), int), _num(r.get("hours"), float) or 0.0, _num(r.get("shorts_90"), int) or 0
    road = (f"{hours:,.1f} of {int(today['hours']):,} long watch hours in 12 months" if hours >= int(today["hours"])
            else f"{shorts:,} of {int(today['shorts']):,} Shorts views in 90 days")
    text = (f"The Partner Program's bar is reached by our reading of {_his_day(r.get('date'))}: {subs:,} of {int(today['subs']):,} subscribers and {road}. "
            "YouTube also asks for 3 public uploads in the last 90 days - this card does not count them. "
            "Open YouTube Studio > Earn today: if it shows Apply, tap it. Studio's page is the proof, not this card." + APPLY_STEPS + LOOK_FIRST)
    from whatifs import notify as NT
    key = f"ypp_bar:{today['subs']}:{today['hours']}:{today['shorts']}"
    old = next((x for x in store().rows("Owner_Actions") if x.get("dedupe_key") == key), None) or _asked_lately(now)      # FIX-B9a (CR-B9 item 5): the bar is told ONCE, open or closed - with TWO_SCREENS_ON off too (notify's once-rule runs only while it is on)
    if old: return old["id"]
    return NT.send("ypp_tier", text, tier="now", urgent=True, dedupe_key=key)

# ------------------------------------------------------------------ ROLES B4 (his item 636): both gates, as YouTube counts them as near as the API allows
def first_bar(now=None):
    """The first tier of today (cell YPP_FIRST_BARS: the first entry whose `until` is empty or not yet past); None when the cell is empty - the
    one-bar line and its cards as before."""
    try: b = [x for x in json.loads(S("YPP_FIRST_BARS") or "[]") if isinstance(x, dict)]
    except Exception: b = []
    if not b: return None
    today = _day(now).isoformat()
    return next((x for x in b if not str(x.get("until") or "") or str(x["until"]) >= today), b[-1])

def _pace(rows, key, cast):
    """One number's change a day at the newest reading, against the newest row dated at least PACE_DAYS before it; None without both."""
    have = [r for r in rows if _num(r.get(key), cast) is not None]
    if not have: return None
    c = have[-1]; day = dt.date.fromisoformat(str(c["date"]))
    old = [r for r in have if str(r.get("date")) <= (day - dt.timedelta(days=PACE_DAYS)).isoformat()]
    if not old: return None
    o = old[-1]; return (_num(c[key], cast) - _num(o[key], cast)) / (day - dt.date.fromisoformat(str(o["date"]))).days

def gate_days(rows, bar):
    """Days to a gate at this pace: its subscribers AND the faster of its two roads (long watch hours or Shorts views), each from the newest
    reading's change over at least PACE_DAYS (the hours and the Shorts views are rolling windows: their own drift, never a promise). 0 = met;
    None = no pace yet (or no subscriber reading); math.inf = not at this pace."""
    r = rows[-1]
    if _num(r.get("subs"), int) is None: return None
    if met(r, bar): return 0
    paces = {k: _pace(rows, k, c) for k, c in (("subs", int), ("hours", float), ("shorts_90", int))}
    if all(p is None for p in paces.values()): return None
    def d(key, cast, need):
        v = _num(r.get(key), cast) or 0; p = paces[key]
        if v >= need: return 0
        return math.inf if p is None or p <= 0 else math.ceil((need - v) / p)
    return max(d("subs", int, int(bar["subs"])), min(d("hours", float, int(bar["hours"])), d("shorts_90", int, int(bar["shorts"]))))

def _gate(name, bar, rows):
    """One gate as he reads it: have / need of each number, then its pace in weeks - "met", "not at this pace", never a promise."""
    r = rows[-1]; subs = _num(r.get("subs"), int); hours = _num(r.get("hours"), float) or 0.0; shorts = _num(r.get("shorts_90"), int) or 0
    bs, bh, bsh = int(bar["subs"]), int(bar["hours"]), int(bar["shorts"]); n = gate_days(rows, bar)
    if subs is None: P = "no pace without a subscriber reading"
    elif n == 0: P = "met"
    elif n is None: P = f"no pace yet: {PACE_DAYS} days of readings are needed"
    elif n > TEN_YEARS: P = "not at this pace"
    else: P = f"at this pace: about {math.ceil(n / 7):,} weeks"
    return (f"{name} ({bs:,} subscribers and {bh:,} long watch hours or {bsh:,} Shorts views): {'no reading' if subs is None else f'{subs:,}'} / {bs:,} subscribers, "
            f"{hours:,.1f} / {bh:,} hours, {shorts:,} / {bsh:,} Shorts views - {P}")

def _road(r, bar):
    hours, shorts = _num(r.get("hours"), float) or 0.0, _num(r.get("shorts_90"), int) or 0
    return (f"{hours:,.1f} of {int(bar['hours']):,} long watch hours in 12 months" if hours >= int(bar["hours"])
            else f"{shorts:,} of {int(bar['shorts']):,} Shorts views in 90 days")

APPLY_AGAIN_D = 60      # a higher bar (1 Feb 2027) asks nobody to apply a second time so soon after the card of the lower one: YouTube reads an application for about a month

def _asked_lately(now=None):
    """The card that asked for the full gate in the last APPLY_AGAIN_D days, whatever its bar was; None where cell YPP_REVIEW says NO (nobody applied: he is told again)."""
    if str(S("YPP_REVIEW") or "").strip().upper() == "NO": return None
    since = (now or now_utc()) - dt.timedelta(days=APPLY_AGAIN_D)
    return next((x for x in store().rows("Owner_Actions") if str(x.get("dedupe_key") or "").startswith("ypp_bar:") and (t := parse_iso(x.get("created"))) and t > since), None)

def _apply_both(r, full, first, now=None):
    """ONE card the day EITHER gate is met: each gate is told once, open or closed (a full gate's card tells the first tier too); both met the same
    day are one card. Returns the card's id, the id of the card that told it, or None."""
    keys = {str(x.get("dedupe_key") or ""): x for x in store().rows("Owner_Actions")}
    fkey = f"ypp_first:{first['subs']}:{first['hours']}:{first['shorts']}"; key = f"ypp_bar:{full['subs']}:{full['hours']}:{full['shorts']}"
    told_full = keys.get(key) or _asked_lately(now); told_first = keys.get(fkey) or next((x for k, x in keys.items() if k.startswith("ypp_bar:")), None)
    want = [g for g, m, t in (("first tier", met(r, first), told_first), ("full gate", met(r, full), told_full)) if m and not t and (g != "first tier" or small_step_open(now))]
    if not want:
        old = told_full if met(r, full) else (told_first if met(r, first) else None)
        return old["id"] if old else None
    subs = _num(r.get("subs"), int)
    part = {"first tier": f"first tier ({subs:,} of {int(first['subs']):,} subscribers and {_road(r, first)})",
            "full gate": f"full gate ({subs:,} of {int(full['subs']):,} subscribers and {_road(r, full)})"}
    text = (f"Reached by our reading of {_his_day(r.get('date'))}: the Partner Programme's {' and its '.join(part[g] for g in want)}. "
            "YouTube also asks for 3 public uploads in the last 90 days - this card does not count them. "
            "Open YouTube Studio > Earn today: if it shows Apply, tap it. Studio's page is the proof, not this card." + APPLY_STEPS + LOOK_FIRST)
    from whatifs import notify as NT
    return NT.send("ypp_tier", text, tier="now", urgent=True, dedupe_key=key if "full gate" in want else fkey)

def can_tell():
    """v12 B9 (step 8b): the Scoreboard can look - STRATEGY_ON and its newest row has a subscriber reading; then its daily rule (apply_now) is the ONE
    teller of the bar of the day, and ypp.check's 500-tier card stays silent only while that bar is the tier itself (RULINGS_U3d 7). Otherwise ypp.check's
    card exactly as before: never a day on which nobody tells him."""
    if not on(): return False
    rows = _rows(); return bool(rows) and _num(rows[-1].get("subs"), int) is not None
