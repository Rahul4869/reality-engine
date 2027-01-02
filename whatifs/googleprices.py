"""Google's price page, read once a week for every Google model in use: a new price counts at once, in the plan, at the money doors and in the book. See docs/CURRENT/SYSTEM.md."""
# Board Q12 (25 Dec 2026): in the practice world Google doubled its prices and Rs 1,810 were booked where Rs 2,240 were billed; nothing noticed it. fal's own list is read every day already (scout.prices).
# Words and thinking: the row in MODEL_PRICES (what a call is booked at) and the cells of the model's class (what the plan reads). The voice: its cells. The stories' pictures and a clip of Google's: scout.moved,
# as fal's. The start pictures of the older road: their cell moves by the same share. What was read and when stands in PRICES_LISTED, under "google".
# What is believed (25 Dec 2026): a price up to 5 times what we count or what shipped, of today and of a day the page names ahead. A rise counts at once. A fall of more than FALL under the price that shipped counts when two
# days say the same; one of more than DEEP is his tap (scout_price's one card that asks). What cannot be read costs its own model alone.
from __future__ import annotations
import datetime as dt, json, math, re
from whatifs.core import S, env, iso, log, now_utc, scrub, set_setting

PAGES = ("https://ai.google.dev/gemini-api/docs/pricing", "https://aistudio.google.com/docs/pricing")
EVERY_D, SILENT_D = 7, 3                        # read so many days after the last good reading (a failed one: tomorrow); what could not be read for so many days is told
FALL, DEEP, AGAIN_D = 0.20, 0.60, 30            # against the price that shipped; the card of a deep fall comes again after so many days
STEP = dt.date(2027, 1, 1)                      # from this day the code itself reads the cells that end on _2027 (models._flash_cells, tts_gemini.price_out)
TYPED = {"pic_google": 0.0336, "clip_omni_720_3s": 12.0}      # what the page said when our bounds were typed: a 1K picture, a million tokens of film
LABEL = re.compile(r"(input price|output price|context caching|grounding|used to improve|feature$)", re.I)
TABLE = re.compile(r"[#*\s]*(standard|batch|flex|priority)[*\s]*$", re.I)      # the heading of one way of paying: ours is Standard
MONEY = re.compile(r"\$\s*(\d+(?:\.\d+)?)")
ONE_K = re.compile(MONEY.pattern + r" per 1k image", re.I)
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
WHEN = re.compile(r"\b(through|until|starting|beginning|effective|from)\s+(?:on\s+)?(?=([^$;)]{1,24}))", re.I)
DAY = re.compile(r"([a-z]{3,9})\.? (\d{1,2}),? (\d{4})\b", re.I)
DATE_LIKE = re.compile(r"(?:%s)[a-z]*\.?\s+\d|\d{1,4}[-/. ]" % "|".join(MONTHS), re.I)
CELLS = {("flash", 0): ("PRICE_GEM_FLASH_IN", "PRICE_GEM_FLASH_OUT"), ("flash", 1): ("PRICE_GEM_FLASH_IN_2027", "PRICE_GEM_FLASH_OUT_2027"), ("pro", 0): ("PRICE_GEM_PRO_IN", "PRICE_GEM_PRO_OUT"),
         ("tts", 0): ("PRICE_GEM_TTS_IN", "PRICE_GEM_TTS_OUT"), ("tts", 1): ("PRICE_GEM_TTS_IN_2027", "PRICE_GEM_TTS_OUT_2027"), ("tts pro", 0): ("PRICE_GEM_TTS_PRO_IN", "PRICE_GEM_TTS_PRO_OUT")}      # (class, 1 = from STEP on)


# ------------------------------------------------------------------ the page
def _rows(text, mid):
    """{"input price": [lines], "output price": [lines]} of the model's own section, its table headed Standard alone, wherever it stands (the slower, cheaper ways have their own); no such heading = nothing.
    K36: a numbered id of a family whose section bears the family's unnumbered name is read there."""
    from whatifs.families import family
    f = family(mid); mark = "{#%s}" % mid
    if f and f[1] and mark not in str(text or ""): mark = "{#%s}" % ("gem" "ini-" + f[0])
    part, on = [], False
    for line in str(text or "").splitlines():
        if line.startswith("## "):
            if on: break
            on = mark in line
        elif on: part.append(line.strip())
    out, now, on = {}, "", False
    for line in part:
        if m := TABLE.match(line):
            if on: break
            on = m.group(1).lower() == "standard"
        elif not on: continue
        elif m := LABEL.match(line):
            now = m.group(1).lower()
            if now in out: break
            out[now] = []
        elif now: out[now].append(line)
    return out

def _dates(line):
    """[(its word, the day)] of the days a price line names; ValueError where a day stands that cannot be read: such a line is no price."""
    out = []
    for word, said in WHEN.findall(line):
        if m := DAY.match(said): out.append((word.lower(), dt.date(int(m[3]), MONTHS.index(m[1][:3].lower()) + 1, int(m[2]))))
        elif DATE_LIKE.match(said): raise ValueError(f"a day that cannot be read: {line[:80]}")
    return out

def _on(lines, tag, day):
    """(USD on that day, the next day on which another price begins or None): the latest applicable start, for lines with `tag` or no tag."""
    now = after = None
    began = dt.date.min
    for line in lines:
        m, said = (ONE_K if tag == "1k" else MONEY).search(line), re.search(r"\(([^)$]*)\)", line)
        if not m or (tag != "1k" and said and tag not in said.group(1).lower()) or "per hour" in line: continue
        start = end = None
        for word, d in _dates(line):
            if word in ("through", "until"): end = d
            else: start = d
        if start and start > day: after = min(after or start, start)
        elif (end is None or end >= day) and (now is None or (start or dt.date.min) > began):
            now, began = float(m.group(1)), start or dt.date.min
    return now, after

def listed(text, mid, kind, day):
    """What the page asks for this model on `day`: {"in", "out", "next": the day the next price begins or None}; None = it gives no figure for it. kind: "text", "audio", "1k" (one picture), "video"."""
    rows = _rows(text, mid)
    try: a, n1 = _on(rows.get("input price", []), "text", day); b, n2 = _on(rows.get("output price", []), kind, day)
    except ValueError as e: log(f"Google's price page, {mid}: {e}", "WARN"); return None
    return None if a is None or b is None else {"in": a, "out": b, "next": min((x for x in (n1, n2) if x), default=None)}


# ------------------------------------------------------------------ what is in use, and where its price stands
def used():
    """[(role or kind, model, how the page prices it, how he reads it)] of every Google model the pipeline pays today."""
    from whatifs import drift as DR, looks as LK, samplekinds as SK
    cur = DR._current(); out = [("gem_flash", cur.get("gem_flash"), "text", "the looks at pictures and films"), ("gem_pro", cur.get("gem_pro"), "text", "the second judge"), ("gem_tts", cur.get("gem_tts"), "audio", "Google's voice"),
                                ("pic_google", SK.KINDS["pic_google"]["model"], "1k", "the pictures"), ("gem_image", cur.get("gem_image"), "1k", "the start pictures")]
    from whatifs import paintalive as PA
    if LK.clip_kind() == "clip_omni_720_3s" or PA.great_most(): out.append(("clip_omni_720_3s", SK.KINDS["clip_omni_720_3s"]["model"], "video", "the clips"))
    return [x for x in out if x[1]]

def _class(role, mid):
    from whatifs import tts_gemini as TTS
    if role == "gem_tts": return "tts pro" if TTS.is_pro(mid) else "tts"
    return "pro" if role == "gem_pro" or "pro" in mid.lower() else "flash"      # models._gem_prices' own rule

def _cells(role, mid, p, day):
    """The cells of the model's class: the ones of today, and the ones the code reads from STEP on where the page already names that price."""
    c = _class(role, mid)
    for step, q in ((0, p), (1, p if day >= STEP else p.get("then"))):
        for cell, v in zip(CELLS.get((c, step), ()), (q["in"], q["out"]) if q else ()):
            try: same = abs(float(S(cell)) - v) < 1e-9
            except (TypeError, ValueError): same = False
            if not same: set_setting(cell, f"{v:g}")

def _rows_known():
    try: r = json.loads(S("MODEL_PRICES") or "{}"); return r if isinstance(r, dict) else {}
    except ValueError: return {}

def _on_day(role, mid, day, rows, cell):
    """(in, out) of a model of words or the voice on `day`: its row's (with its dated step), else its class cells'. rows and cell: ours of today, or the ones that shipped."""
    r = rows.get(mid) if role != "gem_tts" else None
    if isinstance(r, dict) and "in" in r and "out" in r:
        t = r.get("then"); r = t if isinstance(t, dict) and (_day(t.get("from")) or dt.date.max) <= day else r; return float(r["in"]), float(r["out"])
    c = _class(role, mid); return tuple(float(cell(x)) for x in CELLS.get((c, int(day >= STEP))) or CELLS[c, 0])

def _shipped(role, mid, day, g, ms, was):
    """(in, out) the price every fall is measured against, so that falls never add up: what shipped with the code; of a model that came later, what we counted when the page was first read for it."""
    from whatifs import core, manage as MG
    if role == "gem_tts" or mid in MG.N3_PRICES: return _on_day(role, mid, day, MG.N3_PRICES, lambda k: core.DEFAULTS[k][0])
    if role in ("gem_flash", "gem_pro"): return tuple(g.setdefault("base", {}).setdefault(mid, list(was)))
    return None, (ms.get(mid) or {}).get("base") or TYPED.get(role) or was[1]

def _before(role, mid, ms):
    """(in, out) we count today, on the page's own scale."""
    from whatifs import models as M, tts_gemini as TTS
    if role in ("gem_flash", "gem_pro"): return tuple(float(x) for x in M._gem_prices(role, mid)[:2])
    if role == "gem_tts": return TTS.price_in(mid), TTS.price_out(mid)
    now = (ms.get(mid) or {}).get("now") or TYPED.get(role) or (S("PRICE_GEM_IMAGE_USD", float) if role == "gem_image" else None); return None, float(now) if now else None

def _weigh(page, was, ship, e, tag, day):
    """((in, out) to count from the page's, why not all of it: "" | "wait" = a fall another day must say again | "deep" = a fall that is his tap); None = it cannot be right. e: the open matter of this model."""
    from whatifs import scout as SC
    out, deep = [], False
    for x, w, s in zip(page, was, ship):
        known = [r for r in (w, s) if r]
        if not (math.isfinite(x) and x > 0) or known and not any(1 / SC.NONSENSE_X <= x / r <= SC.NONSENSE_X for r in known): return None
        falls = bool(w and s) and x < w - 1e-9 and x < s * (1 - FALL) - 1e-9; deep = deep or falls and x < s * (1 - DEEP) - 1e-9; out.append(w if falls else x)
    if tuple(out) == tuple(page): return tuple(page), ""
    low = e.setdefault("low", {}); said = low.get(tag) or [""]
    if said[:-1] != list(page): low[tag] = said = [*page, day.isoformat()]
    if (e.get("yes") == list(page)) if deep else said[-1] != day.isoformat(): return tuple(page), ""
    return tuple(out), "deep" if deep else "wait"

def _known_step(mid, p, day):
    """The dated price our own row already names, where the page names none that can be right: kept until its day, never under what we count today."""
    try: t = _rows_known()[mid]["then"]; return {"from": t["from"], "in": max(p["in"], float(t["in"])), "out": max(p["out"], float(t["out"]))} if _day(t["from"]) > day else None
    except (ValueError, KeyError, TypeError): return None

def _take(role, mid, p, ms, day):
    """The page's price becomes ours."""
    if role in ("gem_flash", "gem_pro"):
        rows = _rows_known(); have = rows.get(mid) if isinstance(rows.get(mid), dict) else {}
        new = {"in": p["in"], "out": p["out"], **({"then": p["then"]} if p.get("then") else {})}
        said = {k: {x: v for x, v in have[k].items() if x != "read"} if k == "then" and isinstance(have[k], dict) else have[k] for k in ("in", "out", "then") if k in have}
        if said != new:
            rows[mid] = {**{k: v for k, v in have.items() if k != "then"}, **new, "url": PAGES[0], "at": day.isoformat()}; set_setting("MODEL_PRICES", json.dumps(rows, sort_keys=True))
        _cells(role, mid, p, day)
    elif role == "gem_tts": _cells(role, mid, p, day)
    else:
        e = ms.setdefault(mid, {}); e.setdefault("base", TYPED.get(role) or p["out"]); e.update(now=p["out"], unit="USD on Google's page")


# ------------------------------------------------------------------ once a week
def _day(v):
    try: return dt.date.fromisoformat(str(v))
    except ValueError: return None

def due(g, day, every=EVERY_D):
    read, step = _day(g.get("read")), _day(g.get("next"))
    return _day(g.get("try")) != day and (not read or (day - read).days >= every or bool(step and read < step <= day))

def read(now=None, have=None, every=EVERY_D):
    """In the tick, beside fal's daily list. Returns the line he was sent ("" = none). have: {page: its text} where it was read already, every: due so many days after the last (scout.before_film)."""
    from whatifs import drift as DR, notify as NT, scout as SC
    now = now or now_utc(); day = now.date(); d = SC._listed(); g = d.setdefault("google", {})
    if not env("GEMINI_KEY") or not due(g, day, every): return ""
    g["try"] = day.isoformat(); set_setting("PRICES_LISTED", json.dumps(d, separators=(",", ":"))); ms = d.setdefault("models", {}); pages, seen, moved, odd, steps = dict(have or {}), {}, [], g.get("odd") or {}, []
    def page(url):
        if url not in pages:
            try: pages[url] = DR._fetch_page(url)
            except Exception as e: log(f"Google's price page was not read ({type(e).__name__}: {scrub(e)[:100]})", "WARN"); pages[url] = ""
        return pages[url]
    asks = lambda mid, kind, on: next((x for x in (listed(page(u), mid, kind, on) for u in PAGES) if x), None)
    for role, mid, kind, what in used():
        e = odd.setdefault(f"{role}|{mid}", {"since": day.isoformat()}); e.update(what=what, why="unread")      # it leaves below once the page is right
        try:
            a, b = (None, seen[mid]) if mid in seen else _before(role, mid, ms)      # one model may draw both kinds of picture
            p = asks(mid, kind, day); got = _weigh((p["in"], p["out"]), (a, b), _shipped(role, mid, day, g, ms, (a, b)), e, "now", day) if p else None
            if not got: log(f"Google's price page gives {p and (p['in'], p['out'])} for {mid} (counted: {a}, {b}): the price of before stays", "WARN"); continue
            whys, on = [got[1]], p.pop("next"); lows = {got[1]: ((p["in"], p["out"]), (a, b), None)}; p["in"], p["out"] = got[0]; steps.append(on)
            if role in ("gem_flash", "gem_pro", "gem_tts"):
                if on:
                    was = _on_day(role, mid, on, _rows_known(), S); ship = _shipped(role, mid, on, g, ms, (a, b)); q = asks(mid, kind, on); later = _weigh((q["in"], q["out"]), was, ship, e, "then", day) if q else None
                    if not later: log(f"Google's price page gives {q and (q['in'], q['out'])} for {mid} from {on} on: not taken over", "WARN"); whys.append("odd")
                    else: whys.append(later[1]); lows.setdefault(later[1], ((q["in"], q["out"]), was, on)); p["then"] = {"from": on.isoformat(), "in": later[0][0], "out": later[0][1]}
                if not p.get("then") and role != "gem_tts" and (t := _known_step(mid, p, day)): p["then"] = t; steps.append(_day(t["from"]))
            if role == "gem_image" and b and abs(p["out"] / b - 1) > 1e-9: set_setting("PRICE_GEM_IMAGE_USD", f"{S('PRICE_GEM_IMAGE_USD', float) * p['out'] / b:.4g}")
            _take(role, mid, p, ms, day)
        except Exception as x: log(f"Google's price of {mid} was not read ({type(x).__name__}: {scrub(x)[:100]}): the price of before stays", "WARN"); continue
        if not any(whys): odd.pop(f"{role}|{mid}", None)
        elif "deep" in lows: e["why"] = "deep"; _ask(what, mid, *lows["deep"], e, day, mid not in seen)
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
    old = [v for v in g["odd"].values() if not v.get("told") and v.get("why") != "deep" and (day - (_day(v["since"]) or day)).days >= SILENT_D]
    if old:
        for v in old: v["told"] = day.isoformat()
        NT.send("scout_price", f"For three days Google's price page has given no price that can be right for {', '.join(dict.fromkeys(v['what'] for v in old))}. Your films are counted at the price of before; if Google asks more, its bill is higher than our count. "
                "The page is read again every day. Nothing for you to do.", [("OK", "OK")], tier="week", default="ok", expires_h=72, dedupe_key=f"price_google_unread|{day}")
    set_setting("PRICES_LISTED", json.dumps(d, separators=(",", ":"))); return say


# ------------------------------------------------------------------ a fall too deep to be believed: his tap
GOOGLE = ("google_low", "Google's price page shows", f"slip of the page, so it is not taken over by itself. The page: {PAGES[0]}")
FAL = ("fal_low", "The price list of our seller fal shows", "slip of the list, so it is not taken over by itself. The page: https://fal.ai/models/{mid}")
def _ask(what, mid, page, was, on, e, day, tell, seller=GOOGLE):
    """One card a model: the page asks more than DEEP less than what shipped. Until he says yes the old price counts - too dear a count makes fewer films, too cheap a one spends past his month."""
    from whatifs import notify as NT
    last = e.get("asked") or [""]; key, shows, slip = seller
    if last[:-1] == list(page) and (day - (_day(last[-1]) or day)).days < AGAIN_D: return
    k = max(1 - v / w for v, w in zip(page, was) if w); e["asked"] = [*page, day.isoformat()]
    if not tell: return
    NT.send("scout_price", f"{shows} {k * 100:.0f} percent less for {what}{f' from {on.day} {on:%B %Y} on' if on else ''}. A fall this deep may be a {slip.replace('{mid}', mid)} - "
            "if it is not surely right, leave it: your films are then counted too dear, never too cheap.", [("Count the lower price", "GOOGLEPRICE YES"), ("Leave it as it is", "GOOGLEPRICE NO")],
            tier="week", default="the price of before stays", expires_h=24 * 14, dedupe_key="|".join([key, mid, *(f"{x:g}" for x in page)]))

def answer(row, choice):
    """His tap on that card: the sum he saw, of that model, is taken over at the next reading - if the page still says it."""
    from whatifs import scout as SC
    key = str(row.get("dedupe_key") or "").split("|")
    if key[0] == "anthropic_low":
        from whatifs import sellerprices as SP
        return SP.answer(row, choice)
    if key[0] not in ("google_low", "fal_low") or str(choice).upper() != "GOOGLEPRICE YES": return "the price of before stays" if key[0] in ("google_low", "fal_low") else ""
    d = SC._listed(); g = d.setdefault("google", {})
    if key[0] == "fal_low":
        e = (d.get("models") or {}).get(key[1]) or {}; e["yes"] = (e.get("asked") or [""])[:-1]; d["day"] = ""      # scout.prices reads it again at the next tick
    for k, e in (g.get("odd") or {}).items():
        if k.partition("|")[2] == key[1] and e.get("asked"): e["yes"] = e["asked"][:-1]
    g["try"] = ""; set_setting("PRICES_LISTED", json.dumps(d, separators=(",", ":"))); return "the lower price is taken over at the next reading, if the page still says it"

def register():
    from whatifs import notify as NT
    NT.register("scout_price", on_answer=answer)
