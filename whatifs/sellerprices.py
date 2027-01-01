"""The price pages of Anthropic, read once a week under Google's price laws. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, math, re
from whatifs.googleprices import _day, due
from whatifs.core import S, env, log, now_utc, scrub, set_setting

ANTHROPIC = "https://platform.claude.com/docs/en/about-claude/pricing"
ANTHROPIC_MD = ANTHROPIC + ".md"
EVERY_D, SILENT_D = 7, 3
STEP = "2027-01-01"
ANTH_SELLER = ("anthropic_low", "Anthropic's price page shows", f"slip of the page, so it is not taken over by itself. The page: {ANTHROPIC_MD}")


def _fetch(url):
    import requests
    r = requests.get(url, timeout=25, headers={"User-Agent": "RealityEngine-sellerprices/1.0"}); r.raise_for_status()
    return r.text


def _listed():
    from whatifs import scout as SC
    return SC._listed()


def _save(d): set_setting("PRICES_LISTED", json.dumps(d, separators=(",", ":")))




# ------------------------------------------------------------------ what we pay for
def used_anthropic():
    """[(role, model id, how he reads it)] of every Claude model in use."""
    from whatifs import drift as DR, models as M
    cur = DR._current()
    return [(r, cur[r], f"the {r.title()} model") for r in M.CLAUDE_FAMILIES if cur.get(r)]


# ------------------------------------------------------------------ the pages
_NUM = re.compile(r"\$\s*(\d+(?:\.\d+)?)")
_HEAD = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_MD_COLS = {"Base input tokens": "in", "5m cache writes": "w5", "1h cache writes": "w1h", "Cache hits and refreshes": "read", "Output tokens": "out"}


def _md_clean(cell):
    """A table cell's markdown noise off: links, parentheticals and <sup>."""
    s = str(cell or "").strip()
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)      # a link keeps its words: a model's name may be one
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return " ".join(s.split())


def _md_key(name):
    return re.sub(r"[^a-z0-9]", "", str(name or "").lower())


def _md_table(text):
    """(columns, rows) of the first markdown table after the "## Model pricing" heading."""
    lines = str(text or "").splitlines()
    start = None
    for i, line in enumerate(lines):
        m = _HEAD.match(line.strip())
        if m and "model pricing" in m.group(2).lower():
            start = i + 1
            break
    if start is None: return None, None
    cols, rows, seen_head = None, [], False
    body = False
    for line in lines[start:]:
        if not body:
            if line.strip().startswith("|"): body = True
            else: continue
        if not line.strip().startswith("|"): break
        cs = [x.strip() for x in line.strip().strip("|").split("|")]
        if not seen_head:
            if cs and cs[0] == "Model": cols = [_MD_COLS.get(c) for c in cs]
            seen_head = True
            continue
        if all(not c or set(c) <= set(":- ") for c in cs): continue
        rows.append(cs)
    return cols, rows


def anthropic_page(text, mid):
    """{"in", "out", "read", "w5", "w1h"} in a MODEL_PRICES row's units (USD per million; cache shares of input), or None."""
    cols, rows = _md_table(text)
    if not cols or not rows: return None
    try:
        ci, co = cols.index("in"), cols.index("out")
        cw5, cw1h, cr = (cols.index(k) for k in ("w5", "w1h", "read"))
    except ValueError:
        return None
    key = _md_key(re.sub(r"-\d{8}$", "", str(mid or "")))      # a dated id is the page's plain name
    for cs in rows:
        if len(cs) <= max(ci, co, cw5, cw1h, cr): continue
        if _md_key(_md_clean(cs[0])) != key: continue
        vals = {}
        for i in (ci, co, cw5, cw1h, cr):
            m = _NUM.search(cs[i])
            if not m: return None
            vals[cols[i]] = float(m.group(1))
        if any(vals.get(k) is None or not math.isfinite(vals[k]) or vals[k] <= 0 for k in ("in", "out", "read", "w5", "w1h")): return None
        return {"in": vals["in"], "out": vals["out"], "read": vals["read"] / vals["in"], "w5": vals["w5"] / vals["in"], "w1h": vals["w1h"] / vals["in"]}
    return None


# ------------------------------------------------------------------ taking a price over
def _before_anth(role, mid):
    from whatifs import models as M
    p = M.prices(role, mid)
    return (float(p["in"]), float(p["out"]), float(p["read"]), float(p["w5"]), float(p["w1h"]))


def _take_anth(role, mid, vals, day):
    from whatifs import models as M
    try: rows = json.loads(S("MODEL_PRICES") or "{}")
    except ValueError:
        log("Anthropic's MODEL_PRICES row is unreadable; nothing is written", "WARN"); return
    if not isinstance(rows, dict):
        log("Anthropic's MODEL_PRICES row is unreadable; nothing is written", "WARN"); return
    old = rows.get(mid) if isinstance(rows.get(mid), dict) else {}
    row = {**old, "in": vals[0], "out": vals[1], "read": vals[2], "w5": vals[3], "w1h": vals[4], "url": ANTHROPIC, "at": day.isoformat()}
    rows[mid] = row
    if old != row: set_setting("MODEL_PRICES", json.dumps(rows, sort_keys=True))
    if role in M.CLAUDE_FAMILIES:
        F = role.upper()
        for cell, v in ((f"PRICE_{F}_IN", vals[0]), (f"PRICE_{F}_OUT", vals[1]), (f"PRICE_{F}_CACHE_READ", vals[2]),
                        (f"PRICE_{F}_CACHE_W5", vals[3]), (f"PRICE_{F}_CACHE_W1H", vals[4])):
            try: same = abs(float(S(cell)) - float(v)) < 1e-9
            except (TypeError, ValueError): same = False
            if not same: set_setting(cell, f"{float(v):g}")


def answer(row, choice):
    """His tap on a deep-fall card of either seller."""
    from whatifs import scout as SC
    key = str(row.get("dedupe_key") or "").split("|")
    if key[0] != "anthropic_low" or not key[1].startswith("claude") or str(choice).upper() != "GOOGLEPRICE YES":
        return "the price of before stays" if key[0] == "anthropic_low" else ""
    d = SC._listed(); g = d.setdefault("anthropic", {})
    for k, e in (g.get("odd") or {}).items():
        if str(k).partition("|")[2] == key[1] and e.get("asked"): e["yes"] = e["asked"][:-1]
    g["try"] = ""; _save(d)
    return "the lower price is taken over at the next reading, if the page still says it"


# ------------------------------------------------------------------ one seller's week
def _read_seller(d, key, day, items, odd_key, moved, pages, show, seller, page_vals, was_of, take, every=EVERY_D):
    """Read one seller's used pages under Google's laws. True when a page was due and tried."""
    from whatifs import googleprices as GP
    g = d.setdefault(key, {})
    if not due(g, day, every): return False
    g["try"] = day.isoformat(); _save(d)
    items_st = d.setdefault(odd_key, {})
    odd = g.setdefault("odd", {})
    for uid, mid, cell, what in items():
        k = f"{uid}|{mid}"; e = odd.setdefault(k, {"since": day.isoformat()}); e.update(what=what, why="unread")
        try:
            url = ANTHROPIC_MD
            text = pages(url); p = page_vals(key, text, uid, mid)
            if not p:
                log(f"{show}'s price page gives no price for {mid}: the price of before stays", "WARN"); continue
            st = items_st.setdefault(k, {})
            was = tuple(was_of(uid, mid, cell)); base = tuple(st.setdefault("base", list(was)))
            got = GP._weigh(tuple(p), was, base, e, "now", day)
            if not got:
                log(f"{show}'s price page gives {p} for {mid} (counted: {was}): the price of before stays", "WARN"); continue
            out, why = got
            take(uid, mid, cell, out, day); st["now"] = list(out)
            if why == "deep": e["why"] = "deep"; GP._ask(what, mid, tuple(p), was, None, e, day, True, seller)
            elif why == "wait": e["why"] = "wait"
            else: e.pop("why", None); odd.pop(k, None)
            ch = max((abs(a / b - 1) for a, b in zip(out, was) if b), default=0.0)
            if ch >= 0.005:
                sign = 1 if sum((a - b) for a, b in zip(out, was) if b) >= 0 else -1
                moved.append((what, sign * ch))
        except Exception as x:
            log(f"{show}'s price of {mid} was not read ({type(x).__name__}: {scrub(x)[:100]}): the price of before stays", "WARN")
    live = {f"{u}|{m}" for u, m, _c, _w in items()}
    g["odd"] = {k: v for k, v in odd.items() if k in live}
    if not g["odd"]: g["read"] = day.isoformat()
    g["next"] = dt.date.max.isoformat(); _save(d)
    return True


def _silent(d, key, day, label):
    g = d.get(key) or {}; out = []
    for k, e in (g.get("odd") or {}).items():
        if e.get("told") or e.get("why") == "deep": continue
        if (day - (_day(e.get("since")) or day)).days >= SILENT_D:
            e["told"] = day.isoformat(); out.append(f"{e.get('what') or k} on {label}")
    _save(d); return out


def read(now=None, have=None, every=EVERY_D):
    """In the daily tick beside Google's weekly read. Returns the line he was sent ("" = none). have, every: as googleprices.read."""
    from whatifs import notify as NT
    now = now or now_utc(); day = now.date(); d = _listed(); was = json.dumps(d, sort_keys=True); moved = []; silent = []
    pages = dict(have or {})
    def page(url):
        if url not in pages:
            try: pages[url] = _fetch(url)
            except Exception as e: log(f"a seller's price page was not read ({type(e).__name__}: {scrub(e)[:100]})", "WARN"); pages[url] = ""
        return pages[url]
    if env("ANTHROPIC_KEY"):
        def anth_values(key, text, uid, mid):
            p = anthropic_page(text, mid)
            return (p["in"], p["out"], p["read"], p["w5"], p["w1h"]) if p else None
        def anth_take(uid, mid, cell, out, day_): _take_anth(uid, mid, out, day_)
        def anth_was(uid, mid, cell): return _before_anth(uid, mid)
        did_anth = _read_seller(d, "anthropic", day, lambda: [(r, m, None, w) for r, m, w in used_anthropic()], "anthropic_items", moved, page,
                     "Anthropic", ANTH_SELLER, anth_values, anth_was, anth_take, every)
        if did_anth:
            silent += _silent(d, "anthropic", day, "Anthropic's price page")
    say = ""
    if json.dumps(d, sort_keys=True) != was: _save(d)      # RULES 20: an idle tick writes nothing (it wrote the cell at every tick)
    if moved:
        parts = ", ".join(f"{abs(k) * 100:.0f} percent {'more' if k > 0 else 'less'} for {w}" for w, k in moved)
        films = "fewer" if all(k > 0 for _w, k in moved) else "more" if all(k < 0 for _w, k in moved) else "fewer or more"
        say = f"Our sellers' pages show {parts} than before. From now on every call is counted and booked at the new price, so this month's money may make {films} films. Nothing for you to do."
        NT.send("scout_price", say, [("OK", "OK")], tier="week", default="ok", expires_h=72, dedupe_key=f"price_sellers|{day}")
    if silent:
        NT.send("scout_price", f"For three days a seller's price page has given no price that can be right for {', '.join(dict.fromkeys(silent))}. Your films are counted at the price of before; if the seller asks more, its bill is higher than our count. "
                "The page is read again every day. Nothing for you to do.", [("OK", "OK")], tier="week", default="ok", expires_h=72, dedupe_key=f"price_sellers_unread|{day}")
    return say
