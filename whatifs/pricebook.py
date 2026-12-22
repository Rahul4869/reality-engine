"""Every price the money door counts with: its source and its day; one older than PRICE_AGE_D days is read again free on its maker's page, a rise counts from that day. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, re
from whatifs.core import FAKE, S, log, now_utc, scrub, set_setting
from whatifs import samplekinds as SK

READ = dt.date(2026, 12, 22)      # the day every page of BOOK was read and its figure compared with the count
ANTH, GOOGLE, HUB, FAL = "https://platform.claude.com/docs/en/about-claude/pricing", "https://ai.google.dev/gemini-api/docs/pricing", "https://docs.github.com/en/billing/reference/actions-runner-pricing", "https://fal.ai/models/"
MAKERS = {"platform.claude.com": "Anthropic", "ai.google.dev": "Google", "aistudio.google.com": "Google", "docs.github.com": "GitHub", "fal.ai": "fal"}
MORE_D = 21      # days past PRICE_AGE_D (three weekly looks) a price may stay unread before he is told
_U = r"\$\s?(\d[\d,]*(?:\.\d+)?)\s*"
STEP = dt.date(2027, 1, 1)      # the day the *_2027 cells take over (models._flash_cells, tts_gemini.price_out)
# price -> (its maker's page, how the page says it, how many of the page's figure the count holds). A page in {} is the model that cell holds now. How: words with one
# figure | (role of tab Models, part of its price) | ("size",) = a clip second at the size it is bought in | ("piece",) = a Google model's own words
BOOK = {**{f"PRICE_{f.upper()}_{c}": (ANTH, (f, p), 1.0) for f in ("fable", "opus", "sonnet", "haiku") for c, p in (("IN", "in"), ("OUT", "out"), ("CACHE_READ", "read"), ("CACHE_W5", "w5"), ("CACHE_W1H", "w1h"))},
        "ANTH_SEARCH_USD": (ANTH, _U + r"(?:usd )?per 1,000 searches", 0.001), "PRICE_BATCH_DISCOUNT": (ANTH, r"batch api[^$]{0,160}?(\d+) ?(?:percent|%) discount", 0.01),
        **{f"PRICE_GEM_{c}": (GOOGLE, (r, p), 1.0) for c, r, p in (("PRO_IN", "gem_pro", "in"), ("PRO_OUT", "gem_pro", "out"), ("FLASH_IN", "gem_flash", "in"), ("FLASH_OUT", "gem_flash", "out"), ("FLASH_IN_2027", "gem_flash", "in"), ("FLASH_OUT_2027", "gem_flash", "out"),
           ("TTS_IN", "gem_tts", "in"), ("TTS_OUT", "gem_tts", "out"), ("TTS_IN_2027", "gem_tts", "in"), ("TTS_OUT_2027", "gem_tts", "out"), ("TTS_PRO_IN", "pro_tts", "in"), ("TTS_PRO_OUT", "pro_tts", "out"), ("IMAGE_USD", "gem_image", "image"))},
        "PRICE_STILL_PER_MP": (FAL + "{FAL_STILL_MODEL}", _U + "per megapixel", 1.0), "PRICE_THUMB_USD": (FAL + "{FAL_PREMIUM_MODEL}", _U + "per megapixel", 2.0), "PRICE_CLIP_SOUND_USD_S": (FAL + "{FAL_CLIP_SOUND_MODEL}", _U + "per second", 1.0),
        "PRICE_KLING_USD": (FAL + "{FAL_HERO_MODEL}", ("size",), 5.0), "PRICE_LIVING_USD": (FAL + "{FAL_LIVING_MODEL}", ("size",), 5.0),
        "PRICE_ELEVEN_V4_USD_1K": (FAL + "elevenlabs/tts/eleven-v4", _U + "per 1000 character", 1.0), "PRICE_ELEVEN_TURBO_USD_1K": (FAL + "elevenlabs/tts/eleven-v4-turbo", _U + "per 1000 character", 1.0),
        "PRICE_ELEVEN_SFX_USD_S": (FAL + "elevenlabs/sound-effects/v3", _U + "per second", 1.0), "PRICE_ELEVEN_MUSIC_USD_MIN": (FAL + "elevenlabs/music/v2.5", _U + "per (?:output )?(?:audio )?minute", 1.0),
        "MACHINE_RATES:slim": (HUB, r"linux 1-core \(x64\)[^$\n]*" + _U, 1.0), "MACHINE_RATES:std": (HUB, r"linux 2-core \(x64\)[^$\n]*" + _U, 1.0),
        "pic_plain": (FAL + SK.KINDS["pic_plain"]["model"], _U + "per megapixel", 1.0), "pic_google": (GOOGLE, ("piece", _U + "per 1k image"), 1.0), "clip_omni_720_3s": (GOOGLE, ("piece", r"approximately " + _U + "per second"), 1.0),
        **{k: (FAL + SK.KINDS[k]["model"], ("size",), 1.0) for k in ("clip_heygen_768_5s", "clip_h3max_768_3s", "clip_h3turbo_768_3s", "clip_h3turbo_768_2s")}}
# what a maker of the Shorts asked on its page on READ (its typed `bound` holds seconds, tokens and a margin: only the page's MOVE since then is used)
ASKED = {"pic_plain": 0.003, "pic_google": 0.0336, "clip_omni_720_3s": 0.07, "clip_heygen_768_5s": 0.035, "clip_h3max_768_3s": 0.08, "clip_h3turbo_768_3s": 0.04, "clip_h3turbo_768_2s": 0.04}
SAME = {"voice_el_v4": "PRICE_ELEVEN_V4_USD_1K", "voice_el_turbo": "PRICE_ELEVEN_TURBO_USD_1K", "voice_google": "PRICE_GEM_TTS_OUT", "music_1min": "PRICE_ELEVEN_MUSIC_USD_MIN"}      # the same seller's price, read with that cell
WATCHED = {"USD_INR": "O3", "PRICE_WA_UTILITY_INR": "O3", "PRICE_WA_SERVICE_INR": "O3"}      # read every week by that row of the watch book (toolwatch.probe_rate)
OURS = {"PRICE_CITE_AGAIN_INR": "no maker's price: our own estimate of one more ask, from its caps"}


def on(): return S("PRICE_READ_ON", bool)

def _kept():
    """Cell PRICE_READ: {price: {"on": the day its page was last read, "said": the page's figure in the count's own unit}}."""
    try: d = json.loads(str(S("PRICE_READ") or "").strip() or "{}")
    except ValueError: return {}
    return d if isinstance(d, dict) else {}

def _clips():
    try: rows = json.loads(S("CLIP_MODELS") or "[]")
    except ValueError: return {}
    return {f"clip {r['id']}": r for r in rows if isinstance(r, dict) and r.get("id") and r.get("page")}

def _texts():
    try: rows = json.loads(S("MODEL_PRICES") or "{}")
    except ValueError: return {}
    return {f"text {m}": r for m, r in rows.items() if isinstance(r, dict) and "in" in r and "out" in r} if isinstance(rows, dict) else {}

def _day(s):
    try: return dt.date.fromisoformat(str(s)[:10])
    except ValueError: return dt.date(2026, 1, 1)

def day_of(key):
    """The day this price was last read on its maker's page."""
    if key.startswith("clip "): return _day(_clips()[key].get("read"))
    if key.startswith("text "): return _day(_texts()[key].get("at"))
    from whatifs import makers as MK
    f = MK.found_rows().get(key); own = [_day(f.get("on"))] if f else [READ]; k = _kept().get(key); return max(own + ([_day(k.get("on"))] if k else []))

def book():
    """{price: (page, how, per)} of BOOK, the makers the pipeline found itself, every row of the clip table and every price row of one text model."""
    from whatifs import makers as MK
    return {**{k: (re.sub(r"\{(\w+)\}", lambda m: str(S(m[1]) or ""), p), h, n) for k, (p, h, n) in BOOK.items()}, **{k: (FAL + r["model"], ("found",), 1.0) for k, r in MK.found_rows().items() if MK.learn(k)},
            **{k: (r["page"], ("size",), 1.0) for k, r in _clips().items()}, **{k: (ANTH if "claude" in k else GOOGLE, ("text",), 1.0) for k in _texts()}}

def count(key):
    """What the money door counts now, in the same unit as the page's figure."""
    if key.startswith("MACHINE_RATES:"): return float(re.search(key.split(":")[1] + r"=([\d.]+)", str(S("MACHINE_RATES")))[1])
    from whatifs import makers as MK
    return (ASKED[key] if key in ASKED else float(SK.KINDS[key]["bound"])) * MK.times(key) if key in SK.KINDS else S(key, float)


# ------------------------------------------------------------------ what a page says
def _claude(text, mid):
    """{in, out, read, w5, w1h} of one Claude model in the page's BASE table - known by its five prices: the fast table and the batch table name the same model with two."""
    from whatifs import drift as DR
    L = text.splitlines(); names = DR.id_names(mid)
    for i, l in enumerate(L):
        if not any(re.search(re.escape(n) + r"(?![-.]?\d)", l) for n in names): continue
        body = l
        for x in L[i + 1:i + 14]:
            if re.match(r"claude [a-z]+ \d", x): break
            body += "\n" + x
        n = [float(x.replace(",", "")) for x in re.findall(_U, body)][:5]
        if len(n) == 5:
            r, w5, w1 = sorted(n[2:])
            if r < n[0] < n[1] and n[0] <= w5 <= w1: return {"in": n[0], "out": n[1], "read": round(r / n[0], 6), "w5": round(w5 / n[0], 6), "w1h": round(w1 / n[0], 6)}
    return {}

def _on(words, day):
    """The first figure that holds on `day`: the page prints a dated step as '$a through <day>' and '$b starting <day>'."""
    for v, rest in re.findall(_U + r"([^$]*)", words):
        till, since = (re.search(w + r" (\w+ \d+, \d{4})", rest) for w in ("through", "starting"))
        if till and day > dt.datetime.strptime(till[1], "%B %d, %Y").date() or since and day < dt.datetime.strptime(since[1], "%B %d, %Y").date(): continue
        return float(v.replace(",", ""))

def _section(text, mid):
    """What Google's page says of one model: from its id to the next heading, the place that holds its prices."""
    for m in re.finditer(r"(?<![\w.-])" + re.escape(mid.lower()) + r"(?![\w.-])", text):
        s = re.split(r"\n## ", text[m.end():m.end() + 6000])[0]
        if "input price" in s and "output price" in s: return s
    return ""

def _google(text, mid, day):
    s = _section(text, mid); i, o = s.find("input price"), s.find("output price"); img = re.search(_U + "per 1k image", s)
    return {k: v for k, v in (("in", _on(s[i:o], day)), ("out", _on(s[o:o + 700], day)), ("image", float(img[1]) if img else None)) if v} if 0 <= i < o else {}

def _second(text, size):
    """USD a second of a clip at one size ('-' = the model has one size), in the three forms the makers write it."""
    z = re.escape(str(size).lower()); ways = (r"per second " + _U,) if z in ("-", r"\-") else (_U + r"(?:per second )?(?:at|for|in) " + z + r"\b", r"\b" + z + r":? " + _U)
    m = next((m for m in (re.search(w, text) for w in ways) if m), None); return float(m[1]) if m else None

def _ids(role, text):
    """The model ids a price of a role stands for: the one that answers now, then the one its cells were typed for."""
    from whatifs import drift as DR
    if role == "pro_tts": return re.findall(r"\{#([\w.-]*pro[\w.-]*tts)\}", text)
    st = DR._tstate().get(role) or {}; return [m for m in (DR._current().get(role), st.get("base")) if m]

def figure(key, text, day):
    """What the page says this price is on `day`, in the count's own unit; None = the page does not say it."""
    _p, how, per = book()[key]; t = "\n".join(re.sub(r"\s+", " ", l).strip() for l in str(text).lower().splitlines())
    if key.endswith("_2027"): day = max(day, STEP)
    if isinstance(how, str): m = re.search(how, t.replace("\n", " ") if "\\n" not in how else t); v = float(m[1].replace(",", "")) if m else None
    elif how[0] == "found":
        from whatifs import bettertools as BT, makers as MK
        r = MK.found_rows()[key]; v = BT.page_usd(text, r["job"], r.get("size") or ""); v = v and v * float(r.get("secs") or 1)
    elif how[0] == "size":
        from whatifs import clips as CL
        r = _clips().get(key) or CL.row(_p.split("/models/", 1)[-1]) or {}; v = _second(t.replace("\n", " "), "768p" if key in SK.KINDS else r.get("res") or "-")
    elif how[0] == "piece": m = re.search(how[1], _section(t, SK.KINDS[key]["model"]).replace("\n", " ")); v = float(m[1]) if m else None
    else: v = next((r[how[1]] for r in ((_claude(t, i) if _p == ANTH else _google(t, i, day)) for i in _ids(how[0], t)) if how[1] in r), None)
    return round(v * per, 6) if v else None


# ------------------------------------------------------------------ counted from that day
def put(key, new, day):
    """The money door counts with `new` from today."""
    if key.startswith("MACHINE_RATES:"): k = key.split(":")[1]; set_setting("MACHINE_RATES", re.sub(k + r"=[\d.]+", f"{k}={new:g}", str(S("MACHINE_RATES"))))
    elif key in SK.KINDS:
        from whatifs import makers as MK
        MK.page_price(key, new / (count(key) / MK.times(key)), day)
    else: set_setting(key, f"{new:.6g}")

def _row(key, text, day):
    """A row with several prices (the clip table, one text model): its dearer figures and its day are written. [(what, old, new)], or None = the page does not say its price."""
    t = "\n".join(re.sub(r"\s+", " ", l).strip() for l in text.lower().splitlines()); cell, tab = ("CLIP_MODELS", _clips()) if key.startswith("clip ") else ("MODEL_PRICES", _texts()); r = tab[key]; up = []
    if cell == "CLIP_MODELS": now, new = dict(r["usd_s"]), {z: _second(t.replace("\n", " "), z) for z in r["usd_s"]}; need = [str(r.get("res") or "-")]
    else:
        th = r.get("then") or {}; live = th and str(th.get("from") or "9999") <= day.isoformat(); now = {**r, **({k: v for k, v in th.items() if k != "from"} if live else {})}; need = ["in", "out"]
        new = _claude(t, key[5:]) if "claude" in key else {k: v for k, v in _google(t, key[5:], day).items() if k in need}
    if not all(new.get(k) for k in need): return None
    from whatifs import makers as MK
    if any(new[k] > MK.ODD * float(now[k]) for k in need): return None
    for k, v in new.items():
        if v and k in now and float(now[k]) * 1.001 < v <= MK.ODD * float(now[k]): up.append((k, float(now[k]), v)); now[k] = v
    if cell == "CLIP_MODELS": rows = json.loads(S(cell)); i = next(i for i, x in enumerate(rows) if x.get("id") == r["id"]); rows[i] = {k: v for k, v in dict(r, usd_s=now, read=day.isoformat()).items() if k != "stale"}
    else: rows = json.loads(S(cell)); rows[key[5:]] = {**{k: v for k, v in now.items() if not (live and k == "then")}, "at": day.isoformat()}
    set_setting(cell, json.dumps(rows, sort_keys=cell == "MODEL_PRICES")); return up

def _name(key):
    from whatifs import clips as CL
    m = SK.KINDS[key]["model"] if key in SK.KINDS else key.split(" ", 1)[1] if " " in key else ""; r = CL.row(m) or {} if m else {}
    return r.get("name") or m or {"MACHINE_RATES:std": "a minute of the machines", "MACHINE_RATES:slim": "a minute of the small machines"}.get(key) or re.sub(r"_(USD|INR|MIN|2027|1K|S)\b", "", key.replace("PRICE_", "")).replace("_", " ").lower()

def _tell(up, late, now):
    """At most two cards: what got dearer (counted already, nothing to do), and - once a quarter - what nobody could read for weeks (one thing to do)."""
    from whatifs import notify as NT
    def who(page): return MAKERS.get(page.split("/")[2], page.split("/")[2])
    if up:
        best = {}
        for k, page, a, b in up: n = (who(page), _name(k)); best[n] = max(best.get(n, 0), 100 * (b / a - 1))
        said = "; ".join(f"{w}: {n} +{p:.0f}%" for (w, n), p in sorted(best.items(), key=lambda x: -x[1])[:6]); said += f" and {len(best) - 6} more" if len(best) > 6 else ""
        NT.send("scout_price", f"Prices went up on their makers' own pages: {said}. The plan counts with them from today; your money limit stays as it is, so it may buy a little less. Nothing for you to do.", [("OK", "OK")], tier="week",
                default="the plan counts with the new prices", expires_h=24 * 6, dedupe_key=f"prices|up|{now:%Y-%m-%d}")
    if late:
        pages = sorted({p for _k, p, _d in late}); first = min(d for _k, _p, d in late)
        NT.send("scout_price", f"{len(late)} price{'s' if len(late) > 1 else ''} of the plan can no longer be read on the maker's page, last read on {first}: {', '.join(pages)[:400]}. "
                "Open Claude, paste this message and ask it to read these pages and to mend whatifs/pricebook.py. Until then the plan keeps the old prices.", [("OK", "OK")], tier="week", default="the plan keeps the old prices", expires_h=24 * 6,
                dedupe_key=f"prices|late|{now.year}-{(now.month - 1) // 3 + 1}")

def probe(now=None, fetch=None):
    """Book row C1 (weekly, free): every price older than PRICE_AGE_D days is read again on its maker's page, each page once. The same or cheaper = its day moves, the
    count stays (a cheaper page never lowers it by itself); dearer = counted from today, one card; more than makers.ODD times away or not on the page = not followed, and
    after MORE_D more days one card a quarter with the one thing to do."""
    if not on(): return "ok", "switched off (PRICE_READ_ON)"
    from whatifs import drift as DR, makers as MK
    now = now or now_utc(); day = now.date(); all_ = book(); age = S("PRICE_AGE_D", int); dead = lambda k: k + "_2027" in BOOK and day >= STEP      # the price before the step is never counted again
    old = {k: v for k, v in all_.items() if not dead(k) and (day - day_of(k)).days > age}
    if not old: return "ok", f"{len(all_)} prices have a source and a day, none is older than {age} days"
    if FAKE and fetch is None: raise RuntimeError("fake mode: no live look")
    text, up, late, kept, n = {}, [], [], _kept(), 0
    for page in sorted({p for p, _h, _n in old.values()}):
        try: text[page] = (fetch or DR._fetch_page)(page)
        except Exception as e: log(f"prices: {page} could not be read ({scrub(e)[:100]}) - its prices stay as they are", "WARN")
    for k, (page, how, _n) in old.items():
        odd = False; seen = day_of(k)
        if page in text and " " in k:
            got = _row(k, text[page], day)
            if got is not None: n += 1; up += [(k, page, a, b) for _w, a, b in got]; continue
        elif page in text:
            new, was = figure(k, text[page], day), count(k); odd = bool(new) and new > MK.ODD * was
            if new and not odd:
                if new > was * 1.001: put(k, new, day); up.append((k, page, was, new))
                elif new < was * 0.999: log(f"prices: {k} is {new:g} on {page}, counted at {was:g}: a cheaper page never lowers the count by itself")
                kept[k] = {"on": day.isoformat(), "said": new}; n += 1; continue
        if odd or (day - seen).days > age + MORE_D: late.append((k, page, seen))
    if kept != _kept(): set_setting("PRICE_READ", json.dumps(kept, sort_keys=True))
    _tell(up, late, now)
    if not text: return "blind", "none of the makers' price pages could be read"
    return "ok", f"{n} of {len(old)} old prices read again, {len(up)} dearer (counted from today)" + (f"; not read: {', '.join(k for k in old if k in [x[0] for x in late])[:90]}" if late else "")
