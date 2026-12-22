"""The month's money count held beside the real bills: Google's typed once a month on his money page, fal's read by itself. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, math
import requests
from whatifs.core import S, log, store, iso, now_utc, set_setting, env, scrub, FAKE

# LESSONS 3 (22 Dec 2026, NO_HANDS row 28). ONE number a service: last month's bill over our own count of that month (its Cost_Log rows as written). It corrects the
# month's count (core.month_spend: the cap, the brakes, the money page) for every month AFTER it, until the next bill. The rows themselves are never rewritten.
LOW, HIGH = 0.6, 1.4                     # a bill outside this is no correction: it is refused with one line (another month, another account, a slip of the finger)
FROM_DAY = 3                             # last month's bill is asked for from this day on: before it is not whole
LEAST_INR = 100.0                        # a month we counted less for says nothing about the count
TRIES = 3                                # days fal's own page may stay silent before the box asks instead
PAGES = 20
USAGE = "https://api.fal.ai/v1/models/usage"      # read on fal's own page on 22 Dec 2026 (fal.ai/docs/platform-apis/v1/models/usage): GET, Authorization: Key; it needs billing:usage:read (a key made with the
NAMES = {"google": "Google", "fal": "fal"}        # preset BILLING or FULL) - an ordinary key is refused, then the box asks. The ElevenLabs voice is bought at fal (eleven.py): its money is in fal's number
ASKS = {"google": "Google's page says Rs __ for {m}", "fal": "fal's page says USD __ for {m}"}
HINTS = {"google": "The month's whole cost on Google's own page, in rupees, before any credit is taken off.",
         "fal": "The month's whole cost on fal's own page, in US dollars; the ElevenLabs voice is in it. The pipeline's key may not read it by itself."}
EMPTY = "It corrects our count for the months after. Left empty, nothing changes."

def on(): return S("REAL_BILLS_ON", bool)

def _last(now=None): return ((now or now_utc()).replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")

def _word(ym): return dt.date(int(ym[:4]), int(ym[5:7]), 1).strftime("%B")

def _state():
    """The cell BILL_FACTORS: {service: {"m" the month last settled, "why" told | read | far | box | again, "f" the factor in force, "of" the month it was found for}}."""
    try: d = json.loads(S("BILL_FACTORS") or "{}")
    except ValueError: d = {}
    return {k: v for k, v in d.items() if isinstance(v, dict)} if isinstance(d, dict) else {}

def _keep(svc, **k):
    d = _state(); d[svc] = dict(d.get(svc) or {}, at=iso(), **k); set_setting("BILL_FACTORS", json.dumps(d))

def factor(provider, month=None):
    """What the count of `provider` is multiplied by in `month` (YYYY-MM; none = this one): 1.0 without a bill of an earlier month."""
    if not on(): return 1.0
    b = _state().get(provider) or {}
    try: f, of = float(b["f"]), str(b["of"])
    except (KeyError, TypeError, ValueError): return 1.0
    return f if LOW <= f <= HIGH and (month or now_utc().strftime("%Y-%m")) > of else 1.0

def ours(svc, ym):
    """Our own count of a month, in rupees, as it was written: never a correction upon a correction."""
    tot = 0.0
    for r in store().rows("Cost_Log"):
        if r.get("provider") != svc or r.get("basis") == "summary" or not str(r.get("ts") or "").startswith(ym): continue
        try: tot += float(r.get("inr") or 0)
        except (TypeError, ValueError): pass
    return tot

def _unit(svc):
    """The rupees of OUR count in one unit of the service's page: fal's page is in US dollars, Google's in rupees before the card's fee and tax
    (dash.google_rupees: USD_INR holds both, 92.2 became 117)."""
    return 117.0 / 92.2 if svc == "google" else (S("USD_INR", float) or 117.0)

def _settle(svc, ym, bill, why):
    """The bill of a month held beside our count of it. -> (taken?, the ratio)."""
    x = bill * _unit(svc) / ours(svc, ym); ok = LOW <= x <= HIGH
    if ok: _keep(svc, m=ym, why=why, f=round(x, 4), of=ym, x=round(x, 4))
    return ok, x

def boxes():
    """The snapshot's part "The real bills" (dash._balances): a box for each bill of last month that is asked for, a line for each that is settled."""
    if not on() or now_utc().day < FROM_DAY: return []
    from whatifs.dash import recharge_urls
    ym = _last(); st = _state(); m = _word(ym); out = []
    for svc in NAMES:
        b = st.get(svc) or {}; mine = b if b.get("m") == ym else {}; why = mine.get("why") or ""
        row = {"id": svc, "name": NAMES[svc], "ask": False, "text": "", "note": "", "unit": "Rs" if svc == "google" else "USD", "url": recharge_urls()[svc], "src": "his typed bill or the service's own, over Cost_Log's rows of that month"}
        if why in ("told", "read"):
            row["note"] = f"{m}: {NAMES[svc]}'s bill" + (", read by itself," if why == "read" else "") + f" is {mine.get('x')} times our count. The count is corrected by it since."
        elif why == "far": row["note"] = f"{m}: {NAMES[svc]}'s bill, read by itself, is {mine.get('x')} times our count: too far apart, so it is not used."
        elif ours(svc, ym) < LEAST_INR or (svc == "fal" and why != "box"): continue      # nothing to hold beside it; or it is still read by itself
        else: row.update(ask=True, text=ASKS[svc].format(m=m), note=HINTS[svc] + " " + EMPTY)
        out.append(row)
    return out

def tell(svc, amount):
    """The tap BILL|<service>|<what its page says> (dash.route). (ok, note)."""
    if not on(): return False, "The real bills are switched off."
    if not any(b["id"] == svc and b["ask"] for b in boxes()): return False, "No bill of that service is asked for now."
    try: v = float(amount)
    except ValueError: v = 0.0
    if not (math.isfinite(v) and v > 0): return False, "No amount was typed: nothing changes."
    ym = _last(); ok, x = _settle(svc, ym, v, "told"); unit = "Rs" if svc == "google" else "USD"
    if not ok: return False, f"Not used: {unit} {v:,.2f} is {x:.2f} times our count for {_word(ym)} ({unit} {ours(svc, ym) / _unit(svc):,.2f}); only {LOW} to {HIGH} times is taken. Look at the month and the amount."
    return True, f"{NAMES[svc]}'s bill for {_word(ym)} is {x:.2f} times our count: the count is corrected by it from now on."

def _fal_usd(ym):
    """fal's own number for a month in US dollars. -> (usd | None, may this key read it?)."""
    end = (dt.date(int(ym[:4]), int(ym[5:7]), 28) + dt.timedelta(days=4)).replace(day=1).isoformat(); cur = None; seen = {}
    try:
        for _ in range(PAGES):
            p = {"start": f"{ym}-01", "end": end, "expand": "summary", "timezone": "UTC", "bound_to_timeframe": "false"}      # end is exclusive
            r = requests.get(USAGE, headers={"Authorization": f"Key {env('FAL_KEY')}"}, params=dict(p, cursor=cur) if cur else p, timeout=30)
            if r.status_code in (401, 403): return None, False
            if r.status_code != 200: return None, True
            j = r.json()
            for x in j["summary"]:
                if str(x.get("currency") or "USD").upper() != "USD": return None, True
                seen[json.dumps(x, sort_keys=True)] = float(x["cost_total"] if x.get("cost_total") is not None else x["cost"])      # a line a later page repeats is one line
            cur = j.get("next_cursor")
            if not (j.get("has_more") and cur): return sum(seen.values()), True
    except Exception as e: log(f"fal's own bill was not read ({scrub(e)[:120]})", "WARN")
    return None, True                                        # no whole answer is no number

def monthly():
    """Once a month, from its FROM_DAYth day (manage.money_check, the daily learning job): fal's bill of last month is read by itself and settled. Free: a reading, no
    paid call, no message. A key that may not read it, or TRIES silent days = the box asks. Never in fake mode."""
    if FAKE or not on() or now_utc().day < FROM_DAY or not env("FAL_KEY"): return
    ym = _last(); b = _state().get("fal") or {}; again = b.get("m") == ym
    if (again and b.get("why") != "again") or ours("fal", ym) < LEAST_INR: return
    n = (int(b.get("n") or 0) if again else 0) + 1; usd, may = _fal_usd(ym)
    if usd is None: _keep("fal", m=ym, why="again" if may and n < TRIES else "box", n=n); return
    ok, x = _settle("fal", ym, usd, "read")
    if not ok: _keep("fal", m=ym, why="far", x=round(x, 4))
    log(f"fal's own bill of {ym} is {x:.2f} times our count" + ("" if ok else ": not used"))
