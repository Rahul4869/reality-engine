"""Google's price page, read once a week for every Google model in use: a new price counts at once, in the plan, at the money doors and in the book. See docs/CURRENT/SYSTEM.md."""
# Board Q12 (25 Dec 2026): in the practice world Google doubled its prices and Rs 1,810 were booked where Rs 2,240 were billed; nothing noticed it. fal's own list is read every day already (scout.prices).
# Words and thinking: the row in MODEL_PRICES (what a call is booked at) and the cells of the model's class (what the plan reads). The voice: its cells. The stories' pictures and a clip of Google's: scout.moved,
# as fal's. The start pictures of the older road: their cell moves by the same share. What was read and when stands in PRICES_LISTED, under "google".
from __future__ import annotations
import datetime as dt, json, math, re
from whatifs.core import S, env, iso, log, now_utc, scrub, set_setting

PAGES = ("https://ai.google.dev/gemini-api/docs/pricing", "https://aistudio.google.com/docs/pricing")
EVERY_D, SILENT_D = 7, 14                       # read so many days after the last good reading (a failed one: tomorrow); what could not be read for so many days is told
STEP = dt.date(2027, 1, 1)                      # from this day the code itself reads the cells that end on _2027 (models._flash_cells, tts_gemini.price_out)
TYPED = {"pic_google": 0.0336, "clip_omni_720_3s": 12.0}      # what the page said when our bounds were typed: a 1K picture, a million tokens of film
LABEL = re.compile(r"(input price|output price|context caching|grounding|used to improve|feature$|batch$|flex$|priority$)", re.I)
MONEY = re.compile(r"\$\s*(\d+(?:\.\d+)?)")
DATED = re.compile(r"(through|until|starting|from)\s+([A-Z][a-z]+ \d{1,2}, \d{4})")


# ------------------------------------------------------------------ the page
def _rows(text, mid):
    """{"input price": [lines], "output price": [lines]} of the model's own section, its first table alone (Standard: the slower, cheaper ways stand behind it)."""
    part, on = [], False
    for line in str(text or "").splitlines():
        if line.startswith("## "):
            if on: break
            on = "{#%s}" % mid in line
        elif on: part.append(line.strip())
    out, now = {}, ""
    for line in part:
        if m := LABEL.match(line):
            now = m.group(1).lower()
            if now in out: break
            out[now] = []
        elif now: out[now].append(line)
    return out

def _on(lines, tag, day):
    """(USD on that day, the next day on which another price begins or None): the first figure in force of the lines that carry `tag`, or that carry no tag at all."""
    now = after = None
    for line in lines:
        m, said = MONEY.search(line), re.search(r"\(([^)$]*)\)", line)
        if not m or (tag == "1k" and "per 1k image" not in line.lower()) or (tag != "1k" and said and tag not in said.group(1).lower()) or "per hour" in line: continue
        start = end = None
        for word, d in DATED.findall(line):
            d = dt.datetime.strptime(d, "%B %d, %Y").date()
            if word in ("through", "until"): end = d
            else: start = d
        if start and start > day: after = min(after or start, start)
        elif now is None and (end is None or end >= day): now = float(m.group(1))
    return now, after

def listed(text, mid, kind, day):
    """What the page asks for this model on `day`: {"in", "out", "next": the day the next price begins or None}; None = it gives no figure for it. kind: "text", "audio", "1k" (one picture), "video"."""
    rows = _rows(text, mid)
    a, n1 = _on(rows.get("input price", []), "text", day); b, n2 = _on(rows.get("output price", []), kind, day)
    return None if a is None or b is None else {"in": a, "out": b, "next": min((x for x in (n1, n2) if x), default=None)}


# ------------------------------------------------------------------ what is in use, and where its price stands
def used():
    """[(role or kind, model, how the page prices it, how he reads it)] of every Google model the pipeline pays today."""
    from whatifs import drift as DR, looks as LK, samplekinds as SK
    cur = DR._current(); out = [("gem_flash", cur.get("gem_flash"), "text", "the looks at pictures and films"), ("gem_pro", cur.get("gem_pro"), "text", "the second judge"), ("gem_tts", cur.get("gem_tts"), "audio", "Google's voice"),
                                ("pic_google", SK.KINDS["pic_google"]["model"], "1k", "the pictures"), ("gem_image", cur.get("gem_image"), "1k", "the start pictures")]
    if LK.clip_kind() == "clip_omni_720_3s": out.append(("clip_omni_720_3s", SK.KINDS["clip_omni_720_3s"]["model"], "video", "the clips"))
    return [x for x in out if x[1]]

def _cells(a, b, p, day):
    """The class cells: the ones of today, and the ones the code reads from STEP on where the page already names that price."""
    pairs = [(a, p)] + ([(b, p if day >= STEP else p.get("then"))] if b else [])
    for names, q in pairs:
        for cell, v in zip(names, (q["in"], q["out"]) if q else ()):
            try: same = abs(float(S(cell)) - v) < 1e-9
            except (TypeError, ValueError): same = False
            if not same: set_setting(cell, f"{v:g}")

def _before(role, mid, ms):
    """(in, out) we count today, on the page's own scale."""
    from whatifs import models as M, tts_gemini as TTS
    if role in ("gem_flash", "gem_pro"): return tuple(float(x) for x in M._gem_prices(role, mid)[:2])
    if role == "gem_tts": return TTS.price_in(mid), TTS.price_out(mid)
    now = (ms.get(mid) or {}).get("now") or TYPED.get(role); return None, float(now) if now else None

def _known_step(mid, p, day):
    """The dated price our own row already names, where the page names none: kept until its day, never under what the page asks today."""
    try: t = json.loads(S("MODEL_PRICES") or "{}")[mid]["then"]; return {"from": t["from"], "in": max(p["in"], float(t["in"])), "out": max(p["out"], float(t["out"]))} if _day(t["from"]) > day else None
    except (ValueError, KeyError, TypeError): return None

def _take(role, mid, p, ms, day):
    """The page's price becomes ours."""
    from whatifs import tts_gemini as TTS
    if role in ("gem_flash", "gem_pro"):
        try: rows = json.loads(S("MODEL_PRICES") or "{}")
        except ValueError: rows = {}
        rows = rows if isinstance(rows, dict) else {}; have = rows.get(mid) if isinstance(rows.get(mid), dict) else {}
        new = {"in": p["in"], "out": p["out"], **({"then": p["then"]} if p.get("then") else {})}
        said = {k: {x: v for x, v in have[k].items() if x != "read"} if k == "then" and isinstance(have[k], dict) else have[k] for k in ("in", "out", "then") if k in have}
        if said != new:
            rows[mid] = {**{k: v for k, v in have.items() if k != "then"}, **new, "url": PAGES[0], "at": day.isoformat()}; set_setting("MODEL_PRICES", json.dumps(rows, sort_keys=True))
        pro = role == "gem_pro" or "pro" in mid.lower()      # models._gem_prices' own rule
        _cells(("PRICE_GEM_PRO_IN", "PRICE_GEM_PRO_OUT"), None, p, day) if pro else _cells(("PRICE_GEM_FLASH_IN", "PRICE_GEM_FLASH_OUT"), ("PRICE_GEM_FLASH_IN_2027", "PRICE_GEM_FLASH_OUT_2027"), p, day)
    elif role == "gem_tts":
        if TTS.is_pro(mid): _cells(("PRICE_GEM_TTS_PRO_IN", "PRICE_GEM_TTS_PRO_OUT"), None, p, day)
        else: _cells(("PRICE_GEM_TTS_IN", "PRICE_GEM_TTS_OUT"), ("PRICE_GEM_TTS_IN_2027", "PRICE_GEM_TTS_OUT_2027"), p, day)
    else:
        e = ms.setdefault(mid, {}); e.setdefault("base", TYPED.get(role) or p["out"]); e.update(now=p["out"], unit="USD on Google's page")


# ------------------------------------------------------------------ once a week
def _day(v):
    try: return dt.date.fromisoformat(str(v))
    except ValueError: return None

def due(g, day):
    read, step = _day(g.get("read")), _day(g.get("next"))
    return _day(g.get("try")) != day and (not read or (day - read).days >= EVERY_D or bool(step and read < step <= day))

def read(now=None):
    """In the tick, beside fal's daily list. Returns the line he was sent ("" = none)."""
    from whatifs import drift as DR, notify as NT, scout as SC
    now = now or now_utc(); day = now.date(); d = SC._listed(); g = d.setdefault("google", {})
    if not env("GEMINI_KEY") or not due(g, day): return ""
    g["try"] = day.isoformat(); set_setting("PRICES_LISTED", json.dumps(d, separators=(",", ":"))); ms = d.setdefault("models", {}); pages, seen, moved, odd, steps = {}, {}, [], g.get("odd") or {}, []
    def page(url):
        if url not in pages:
            try: pages[url] = DR._fetch_page(url)
            except Exception as e: log(f"Google's price page was not read ({type(e).__name__}: {scrub(e)[:100]})", "WARN"); pages[url] = ""
        return pages[url]
    for role, mid, kind, what in used():
        a, b = (None, seen[mid]) if mid in seen else _before(role, mid, ms)      # one model may draw both kinds of picture
        p = next((x for x in (listed(page(u), mid, kind, day) for u in PAGES) if x), None)
        ok = bool(p) and all(math.isfinite(v) and v > 0 and (not was or 1 / SC.NONSENSE_X <= v / was <= SC.NONSENSE_X) for v, was in ((p["in"], a), (p["out"], b)))
        if not ok:
            log(f"Google's price page gives {p and (p['in'], p['out'])} for {mid} (counted: {a}, {b}): the price of before stays", "WARN"); e = odd.setdefault(f"{role}|{mid}", {"since": day.isoformat()}); e["what"] = what; continue
        odd.pop(f"{role}|{mid}", None); steps.append(p["next"]); at = p.pop("next")
        if at:
            q = next(x for x in (listed(page(u), mid, kind, at) for u in PAGES) if x); p["then"] = {"from": at.isoformat(), "in": q["in"], "out": q["out"]}
        elif role in ("gem_flash", "gem_pro") and (t := _known_step(mid, p, day)): p["then"] = t; steps.append(_day(t["from"]))
        if role == "gem_image" and b and abs(p["out"] / b - 1) > 1e-9: set_setting("PRICE_GEM_IMAGE_USD", f"{S('PRICE_GEM_IMAGE_USD', float) * p['out'] / b:.4g}")
        _take(role, mid, p, ms, day)
        if mid in seen: continue
        seen[mid] = b; k = max(((v / was - 1) for v, was in ((p["in"], a), (p["out"], b)) if was), key=abs, default=0.0)
        if abs(k) >= 0.005: moved.append((what, k))
    live = {f"{r}|{m}" for r, m, _, _ in used()}; g["odd"] = {k: v for k, v in odd.items() if k in live}
    if not g["odd"]: g["read"] = day.isoformat()
    g["next"] = min((x for x in steps if x), default=dt.date.max).isoformat(); say = ""
    if moved:
        up = any(k > 0 for _, k in moved); parts = ", ".join(f"{abs(k) * 100:.0f} percent {'more' if k > 0 else 'less'} for {w}" for w, k in moved)
        say = f"Google asks {parts} than before. From now on every film is counted and booked at the new price, so this month's money may make {'fewer' if up else 'more'} films. Nothing for you to do."
        NT.send("scout_price", say, [("OK", "OK")], tier="week", default="ok", expires_h=72, dedupe_key=f"price_google|{day}")
    old = [v for v in g["odd"].values() if not v.get("told") and (day - (_day(v["since"]) or day)).days >= SILENT_D]
    if old:
        for v in old: v["told"] = day.isoformat()
        NT.send("scout_price", f"For two weeks Google's price page has given no price that can be right for {', '.join(dict.fromkeys(v['what'] for v in old))}. Your films are counted at the price of before; if Google asks more, its bill is higher than our count. "
                "The page is read again every day. Nothing for you to do.", [("OK", "OK")], tier="week", default="ok", expires_h=72, dedupe_key=f"price_google_unread|{day}")
    set_setting("PRICES_LISTED", json.dumps(d, separators=(",", ":"))); return say
