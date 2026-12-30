"""The real bill: on day 3 the month before's Cost_Log is laid beside a seller's own meter, and its plan factor is kept in a cell. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json
from whatifs.core import S, log, now_utc, row_usd, scrub, set_setting

PROVIDERS = ("google", "anthropic", "fal")
NAMES = {"google": "Google", "anthropic": "Anthropic", "fal": "fal"}
LO, HI = 0.6, 1.4


def _json(cell):
    try:
        v = json.loads(S(cell) or "{}"); return v if isinstance(v, dict) else {}
    except Exception: return {}


def factor(provider):
    """The plan multiplier of one provider, held to 0.6..1.4 (1 = uncorrected)."""
    p = str(provider or "").strip().lower()
    if p not in PROVIDERS: return 1.0
    try: v = float(S(f"REALBILL_FACTOR_{p.upper()}", float))
    except (TypeError, ValueError): return 1.0
    return min(HI, max(LO, v)) if v == v else 1.0


def _shares(line, seen):
    """Who is paid for one cost line: {provider: share}. `seen` = what the month's own cost rows say by item (their provider column); else the line's own item, role and stage."""
    if not isinstance(line, dict): return {"google": 1.0}
    item = str(line.get("item") or ""); key = str(line.get("key") or ""); stage = str(line.get("stage") or "")
    if seen.get(item): return seen[item]
    if item in ("gemini_tts", "image_ref") or str(line.get("role") or "").startswith("gem_") or str(line.get("door") or "").startswith("models.ask_vi"): return {"google": 1.0}      # Google's voice, its Pro reader, its looks at pictures and film
    if line.get("claude") is True: return {"anthropic": 1.0}
    if stage == "tts" or item in ("hero_clip", "living_clip", "image", "image_premium", "clip_sound", "restyle_clip", "eleven_tts"): return {"fal": 1.0}
    if stage in ("ai_writing", "thinking") or key == "writing" or key.startswith("writing_"): return {"anthropic": 1.0}
    return {"google": 1.0}


def scale(amount, line=None, provider=None):
    """A rupee forecast after the provider's real-bill factor(s) of its line."""
    try: x = float(amount)
    except (TypeError, ValueError): return 0.0
    if all(factor(p) == 1.0 for p in PROVIDERS): return x
    sh = {provider: 1.0} if provider else _shares(line, _json("REALBILL_LAST").get("items") or {})
    return x * sum(share * factor(p) for p, share in sh.items())


def ratio(lines):
    """What the factors make of a figure whose parts are `lines()` (a list of cost lines): 1 while every factor is 1 (nothing is read then)."""
    if all(factor(p) == 1.0 for p in PROVIDERS): return 1.0
    L = lines(); was = sum(float(l.get("inr") or 0) for l in L)
    return sum(scale(l.get("inr") or 0, l) for l in L) / was if was > 0 else 1.0


def _day(v):
    try: return dt.date.fromisoformat(str(v))
    except ValueError: return None


def _fal_real(ym, meters):
    vals = []
    for d, v in ((meters.get("fal") or {}).items()):
        if str(d).startswith(ym):
            try: vals.append((str(d), float(v)))
            except (TypeError, ValueError): pass
    vals.sort()
    if len(vals) < 2: return None
    try:
        first, last = _day(vals[0][0]), _day(vals[-1][0])
    except Exception: return None
    if first is None or last is None: return None
    ndays = (dt.date(int(ym[:4]), int(ym[5:7]), 1) + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1)
    if not (1 <= first.day <= 2) or last.day < ndays.day - 1: return None
    spent, rose = 0.0, False
    for (_d0, a), (_d1, b) in zip(vals, vals[1:]):
        if b < a: spent += a - b
        rose = rose or b > a      # a top-up: what was spent in that gap is not seen, so the sum is only the least
    return round(spent, 6), rose


def _book(ym, items=None):
    """{provider: dollars booked in the month}; `items`, when given, is filled with each item's shares of its sellers, by the rows' own provider column."""
    from whatifs import core
    out = {p: 0.0 for p in PROVIDERS}; by = {}
    for r in core.store().rows("Cost_Log"):
        if str(r.get("ts") or "")[:7] != ym or str(r.get("basis") or "") == "summary": continue
        if core.cost_note(r): continue
        p = str(r.get("provider") or "").strip().lower()
        if p in ("gemini", "claude"): p = "google" if p == "gemini" else "anthropic"
        if p not in out: continue
        v = row_usd(r); out[p] += v
        if str(r.get("item") or ""): d = by.setdefault(str(r.get("item")), {}); d[p] = d.get(p, 0.0) + v
    if items is not None: items.update({i: {p: round(v / sum(d.values()), 4) for p, v in d.items()} for i, d in by.items() if sum(d.values()) > 0})
    return {p: round(v, 6) for p, v in out.items()}


def run(now=None):
    """Every day: keep fal's meter. On day 3: lay last month's books beside it, write the factors and the report once."""
    from whatifs import notify as NT, scout as SC
    now = now or now_utc(); day = now.date(); ym = now.strftime("%Y-%m")
    meters = _json("REALBILL_METERS")
    try:
        from whatifs.core import env
        fn = SC.fal_balance
        bal = fn() if (env("FAL_KEY") or getattr(fn, "__module__", "") != "whatifs.scout") else None
    except Exception as e:
        bal = None; log(f"fal's balance was not read for the real bill: {type(e).__name__}: {scrub(e)[:100]}", "WARN")
    if bal is not None:
        try: meters.setdefault("fal", {})[day.isoformat()] = round(float(bal), 6)
        except (TypeError, ValueError): pass
    if isinstance(meters.get("fal"), dict):
        cutoff = (day - dt.timedelta(days=70)).isoformat()
        meters["fal"] = {d: v for d, v in meters["fal"].items() if d >= cutoff}
    txt = json.dumps(meters, sort_keys=True, separators=(",", ":"))
    if txt != (S("REALBILL_METERS") or ""): set_setting("REALBILL_METERS", txt)
    prev = (day.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
    last = _json("REALBILL_LAST")
    if day.day < 3 or last.get("month") == prev: return last
    items = {}; book = _book(prev, items); got = _fal_real(prev, meters)
    real = {p: None for p in PROVIDERS}
    if got and not (got[1] and got[0] < book["fal"]): real["fal"] = got[0]
    report, missing = {"month": prev, "day": day.isoformat(), "providers": {}, "items": items}, []
    for p in PROVIDERS:
        b, r = book[p], real[p]
        f = min(HI, max(LO, r / b)) if r is not None and b > 0 else 1.0
        f = round(f, 4)
        set_setting(f"REALBILL_FACTOR_{p.upper()}", f"{f:g}")
        report["providers"][p] = {"book_usd": round(b, 4), "real_usd": (round(r, 4) if r is not None else None),
                                   "factor": f, "meter": r is not None}
        if b > 0 and r is None: missing.append(p)
    set_setting("REALBILL_LAST", json.dumps(report, sort_keys=True, separators=(",", ":")))
    if missing: log(f"the real bill for {', '.join(NAMES[p] for p in missing)} has no readable meter for {prev}: its forecast stays at our own count (factor 1)", "WARN")
    diff = [p for p in PROVIDERS if report["providers"][p]["real_usd"] is not None
            and report["providers"][p]["book_usd"] > 0
            and abs(report["providers"][p]["real_usd"] - report["providers"][p]["book_usd"]) > 0.1 * report["providers"][p]["book_usd"]]
    if diff:
        from whatifs import governor as G
        parts = "; ".join(f"{NAMES[p]}: we booked {report['providers'][p]['book_usd']:g} USD, it really billed {report['providers'][p]['real_usd']:g} USD" for p in diff)
        booked = sum(book.values()); billed = booked + sum(real[p] - book[p] for p in diff)
        films = G.max_long_videos() + G.shorts_plan(now)
        more = f" At those real prices the money for {films} films pays for about {int(round(films * booked / billed))}." if films and billed > 0 else ""
        NT.send("scout_price", f"The real bill of {prev}. {parts}. The month's forecast now counts the real price; no film's limit and no monthly ceiling moves.{more} Nothing for you to do.",
                [("OK", "OK")], tier="week", default="ok", expires_h=72, dedupe_key=f"realbill_diff|{prev}")
    return report
