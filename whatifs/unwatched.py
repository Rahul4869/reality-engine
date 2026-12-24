"""What goes wrong when only its owner looks for years: a restored Sheet that forgot the month's spending, a count that left the seller's own, a credit line that ends, a hit that leads nowhere. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json
from whatifs import core
from whatifs.core import S, iso, log, now_utc, parse_iso, scrub, set_setting, store

# ------------------------------------------------------------------ BOARD row 18: the month's spending outlives a Sheet that was brought back from a backup
MARK = "spend:mark"             # the key outside the Sheet (the dashboard's own store): this month's paid rows, each under its own id
OLD_H = 48                      # a job of ours ends several times a day, in a pause too: a Sheet whose own note is older than this is an old copy
SAME_INR = 1.0                  # less than a rupee apart is rounding
KEPT = ("ts", "episode_id", "item", "provider", "inr")
LIGHT = ("setup", "demo", "rehearsal", "prready", "build_ready", "build_used", "wa_inbound", "wa_templates", "dash_action", "dash_drain", "dash_snapshot")      # they start no film: the next job looks

def _paid(mk):
    """{a cost row's own id: its KEPT values} of one month; a row without an id goes by its hour, item and seller."""
    out = {}
    for r in store().rows("Cost_Log"):
        if not str(r.get("ts") or "").startswith(mk): continue
        try: inr = float(r.get("inr") or 0)
        except (TypeError, ValueError): inr = 0.0
        key = str(r.get("cid") or "|".join(str(r.get(k) or "") for k in ("ts", "item", "provider"))); out[key] = [str(r.get(k) or "") for k in KEPT[:4]] + [round(inr + (out[key][4] if key in out else 0), 2)]
    return out

def _mark(kv):
    try: m = json.loads(kv.get(MARK) or "{}"); return m if isinstance(m, dict) and m.get("month") and isinstance(m.get("rows"), dict) else {}
    except Exception as e: log(f"the cost rows kept outside the Sheet were not read: {scrub(e)[:120]}", "WARN"); return {}

def _say_once(text, key, default):
    from whatifs import notify as NT
    if not any(str(r.get("dedupe_key") or "") == key for r in store().rows("Owner_Actions")): NT.send("advice", text, tier="now", default=default, dedupe_key=key)

def keep_spend(cmd, now=None):
    """The end of a job: this month's paid rows are kept outside the Sheet; a row that stood there stays, at the larger of its two figures. The Sheet's own note of the hour (SPEND_MARK_AT) tells an old copy
    of it later. Never raises."""
    try:
        from whatifs import dash as D
        kv = D._kv(); now = now or now_utc(); mk = now.strftime("%Y-%m")
        if kv is None or cmd in LIGHT: return False
        had = _mark(kv); was = had["rows"] if had.get("month") == mk else {}; rows = dict(was)
        for k, v in _paid(mk).items():
            if v[4] > (rows[k][4] if k in rows else 0): rows[k] = v
        if (rows != was or had.get("month") != mk) and kv.put(MARK, json.dumps({"month": mk, "rows": rows})) >= 300: log("the month's cost rows were not kept outside the Sheet: a restored Sheet could not be corrected by them", "WARN")
        at = parse_iso(S("SPEND_MARK_AT"))
        if not at or now - at > dt.timedelta(hours=1): set_setting("SPEND_MARK_AT", iso(now))
        return True
    except Exception as e: log(f"the month's cost rows were not kept outside the Sheet: {scrub(e)[:120]}", "WARN"); return False

def check_spend(cmd, now=None):
    """The start of a job, before anything is paid: a paid row of this month that is GONE (the Sheet came back from a backup) is written again under its own id, so no door counts it as unspent. A row that stands
    there with a SMALLER figure was changed by hand: it stays as it is, he is told once, and the month's stop goes by the larger one (SPEND_LOWERED, governor.remaining_inr). An old Sheet and nothing kept outside
    it: the work goes on by the Sheet's own count, said once. Never raises."""
    try:
        from whatifs import dash as D
        kv = D._kv(); now = now or now_utc(); mk = now.strftime("%Y-%m")
        if kv is None or cmd in LIGHT: return
        m = _mark(kv); at = parse_iso(S("SPEND_MARK_AT"))
        if not m and at and now - at > dt.timedelta(hours=OLD_H):
            _say_once("Your Google Sheet is an older copy, and no other count of this month's spending is there to compare it with. The pipeline goes on by the Sheet's own count: a cost paid after that copy was made is not in it.",
                      f"spend_unknown|{mk}", "the work goes on")
        rows = m["rows"] if m.get("month") == mk else {}; have = _paid(mk) if rows else {}
        gone = {k: v for k, v in rows.items() if k not in have and v[4] > 0}
        if gone:
            store().append("Cost_Log", [dict(zip(KEPT, v), units=0, basis="restored", cid=k) for k, v in gone.items()]); core.refresh_spend()
            log(f"the Sheet had lost {len(gone)} cost row(s) of this month (a restored backup): Rs {sum(v[4] for v in gone.values()):,.0f} is counted again", "WARN", public="the Sheet had lost cost rows of this month: they are counted again")
        less = sum(v[4] - have[k][4] for k, v in rows.items() if k in have and v[4] - have[k][4] > SAME_INR); cell = f"{mk}|{less:.2f}" if less else ""
        if str(S("SPEND_LOWERED") or "") != cell: set_setting("SPEND_LOWERED", cell)
        if less: _say_once(f"In your Sheet, tab Cost_Log, this month's costs were made smaller by Rs {less:,.0f}. Your figures stay as you typed them; the monthly stop still goes by the larger sum, because that is what was paid.",
                           f"spend_lowered|{cell}", "the stop goes by the larger sum")
    except Exception as e: log(f"the month's cost rows were not compared with the ones kept outside the Sheet: {scrub(e)[:160]}", "WARN")


# ------------------------------------------------------------------ BOARD row 17b: what we count beside what the seller says
GAP, GAP_USD = 0.10, 1.0        # told from more than a tenth apart, and never for less than a dollar

def balances(now=None):
    """Once a day: the counted balance beside the seller's own, where the seller tells it to a program: fal (scout.fal_balance). Claude and Google tell it on their pages alone. A gap above GAP is told once a month at most,
    with the step that sets the count right; its line leaves when the two agree again."""
    from whatifs import dash as D, governor as G, notify as NT, scout as SC
    now = now or now_utc(); day = now.strftime("%Y-%m-%d")
    if S("BALANCE_READ_AT") == day or not core.env("FAL_KEY"): return ""
    set_setting("BALANCE_READ_AT", day); ours = G._balance("fal"); theirs = SC.fal_balance() if ours is not None else None
    if theirs is None: return ""
    key = f"balance_gap|fal|{day[:7]}"; apart = abs(ours - theirs)
    if apart <= max(GAP_USD, GAP * abs(theirs)): NT.close_key("balance_gap|fal|", "the count and the seller's own balance agree again", prefix=True); return ""
    log(f"fal says USD {theirs:.2f} is left, the count says USD {ours:.2f}", "WARN", public="a counted balance is more than a tenth away from the seller's own")
    if any(str(r.get("dedupe_key") or "") == key for r in store().rows("Owner_Actions")): return ""
    return NT.send("advice", f"fal's own account says USD {theirs:,.2f} is left; the pipeline counted USD {max(0.0, ours):,.2f}. To set the count right: your dashboard, tab Money, fal, tap I have recharged and type {theirs:.2f}. No money moves by that.",
                   tier="now", default="the pipeline goes on with its own count", dedupe_key=key)
