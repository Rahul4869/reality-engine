"""The weekly tool scout: new models, prices and deprecations from the fal catalog and Artificial Analysis. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, math
from whatifs.core import S, log, store, iso, now_utc, parse_iso, set_setting, env, FAKE, scrub

FAL = "https://api.fal.ai/v1"
AA = "https://artificialanalysis.ai/api/v2"

def used_endpoints():
    ids = {str(S(k) or "").strip() for k in ("FAL_HERO_MODEL", "FAL_LIVING_MODEL", "FAL_IMAGE_MODEL") if str(S(k) or "").strip()}
    return sorted(i for i in ids if "/" in i)

def _get(url, params=None, headers=None):
    import requests
    r = requests.get(url, params=params, headers=headers or {}, timeout=30)
    if r.status_code in (401, 403) and headers and url.startswith(FAL): r = requests.get(url, params=params, timeout=30)      # row 25 (24 Dec 2026): fal refused its list to our key; the list is open without one
    r.raise_for_status(); return r.json()

def fal_catalog(category="image-to-video", fetch=None):
    if FAKE and fetch is None:
        return [{"endpoint_id": "fal-ai/newvid/v1/image-to-video", "metadata": {"display_name": "NewVid 1", "status": "active", "date": "2026-11-08"}}]
    h = {"Authorization": f"Key {env('FAL_KEY')}"} if env("FAL_KEY") else {}
    get = fetch or _get
    out, params = [], {"category": category, "status": "active", "sort": "recent", "limit": 50}
    for _ in range(3):                                                        # newest first; 3 pages is plenty weekly
        j = get(f"{FAL}/models", params, h); out += j.get("models", [])
        if not j.get("has_more"): break
        params["cursor"] = j["next_cursor"]
    return out

def fal_balance():
    """The dollars left with fal by its own account, or None: it does not answer, this key may not ask (it needs billing:usage:read), or the answer is no sum in dollars (never a guess).
    https://fal.ai/docs/platform-apis/v1/account/billing, read 24 Dec 2026."""
    try:
        c = _get(f"{FAL}/account/billing", {"expand": "credits"}, {"Authorization": f"Key {env('FAL_KEY')}"})["credits"]; v = float(c["current_balance"])
        if c["currency"] != "USD": raise ValueError("not in dollars")
    except Exception as e: unread = f"fal did not tell its balance ({type(e).__name__}: {scrub(e)[:100]}): the pipeline's own count stands"
    else: unread = ""
    if unread: log(unread, "WARN"); return None      # Job 64 part 5: noted after the catch, as in prices
    return v if math.isfinite(v) else None

def fal_status(ids):
    if FAKE: return {i: "active" for i in ids}
    h = {"Authorization": f"Key {env('FAL_KEY')}"} if env("FAL_KEY") else {}
    j = _get(f"{FAL}/models", [("endpoint_id", i) for i in ids], h)
    got = {m["endpoint_id"]: (m.get("metadata") or {}).get("status", "active") for m in j.get("models", [])}
    return {i: got.get(i, "missing") for i in ids}

def fal_licence(ids):
    """{model id: the licence word of fal's own listing ("commercial", "research", ...)} - free, no key needed. v12 V2d-b: read live, because a model
    the code paid was licensed for research only. Offline: what each model's own row says."""
    if FAKE:
        from whatifs import clips as CL
        return {i: str((CL.row(i) or {}).get("lic") or "") for i in ids}
    h = {"Authorization": f"Key {env('FAL_KEY')}"} if env("FAL_KEY") else {}
    j = _get(f"{FAL}/models", [("endpoint_id", i) for i in ids], h)
    return {m["endpoint_id"]: str(m.get("license_type") or (m.get("metadata") or {}).get("license_type") or "") for m in j.get("models", [])}

def fal_prices(ids):
    if not ids: return {}
    if FAKE: return {i: {"unit_price": 0.07, "unit": "second", "currency": "USD"} for i in ids}
    h = {"Authorization": f"Key {env('FAL_KEY')}"}
    return {p["endpoint_id"]: p for p in _get(f"{FAL}/models/pricing", [("endpoint_id", i) for i in ids[:50]], h).get("prices", [])}

# ------------------------------------------------------------------ TODAY'S PRICE (24 Dec 2026, the steady recipe): our prices of the clips and the voice are typed; the seller's list moves
TOLD_SHARE, NONSENSE_X = 0.15, 5.0      # a change above this share is told; a listing more than so many times the one before it, or so many times less, is a slip of the list and not a price
def _listed():
    """Cell PRICES_LISTED: {"day": the last day it was read, "models": {model: {"base": the first listing seen, "now": the last one taken over, "told": the last one he knows, "unit", "odd": a nonsense one he was told of}}}."""
    try: d = json.loads(S("PRICES_LISTED") or "{}"); return d if isinstance(d, dict) and isinstance(d.get("models", {}), dict) else {}
    except ValueError: return {}

def moved(mid):
    """Today's listing of a fal model against the first one seen: OUR price of it times this is today's price (the listing is a base figure, wrong for our setting: only its change is used). 1.0 while nothing is known."""
    e = _listed().get("models", {}).get(mid)
    try: return float(e["now"]) / float(e["base"])
    except (TypeError, KeyError, ValueError, ZeroDivisionError): return 1.0

STAND_INS = ("clip_heygen_768_5s", "clip_h3turbo_768_3s")      # storypics.StandIn.CLIPS, written out: the tick's job makes no film and must not reach the makers (tests keep the two equal)
def _bought():
    """{fal model: how he reads it} of what the Shorts buy by the piece: the clips (the cell's maker and the stand-ins) and the voice."""
    from whatifs import eleven as EL, filmmodels as FMD, looks as LK, samplekinds as SK
    ids = [SK.KINDS[k]["model"] for k in (LK.clip_kind(), *STAND_INS, *FMD.movers(), LK.voice_pick()[0]) if SK.KINDS.get(k, {}).get("provider") == "fal"] \
        + [EL.model_id(), EL.TTS["turbo"]]
    return {i: "the voice (ElevenLabs)" if "eleven" in i else "the clips from HeyGen" if "heygen" in i else "the clips from MiniMax" if "minimax" in i else "the clips" for i in ids}

def prices(now=None, have=None):
    """Once a day, in the tick before it starts a Short: fal's own price list for what the Shorts buy. A listing up by x percent = our price up by x percent (moved), down too - in the plan, at the money doors and in Cost_Log.
    A model that cannot be read stays as it was (a line in the log), a nonsense listing is not taken over; that, and a change above TOLD_SHARE, are one plain line to him each. A fall is believed as one on Google's page is (googleprices._weigh, 25 Dec 2026): against the first listing seen, on two days, a deep one by his tap.
    have: {model: its listing} where it was read already (before_film)."""
    from whatifs import googleprices as GP
    now = now or now_utc(); day = now.strftime("%Y-%m-%d"); d = _listed()
    if not env("FAL_KEY") or d.get("day") == day: return
    d["day"] = day; ms = d.setdefault("models", {}); say = []
    for mid, what in _bought().items():
        try: p = (fal_prices([mid]) if have is None else have)[mid]; usd = float(p["unit_price"]); unit = f"{p.get('currency') or 'USD'} a {p.get('unit')}"; unread = ""      # each on its own: one model that left the list hides no other
        except Exception as e: unread = f"fal's price list was not read for {mid} ({type(e).__name__}: {scrub(e)[:120]}): it is counted at the price of before"
        if unread: log(unread, "WARN"); continue      # Job 64 part 5: noted after the catch, so it is no fault of the code (core.FAULTS) and the silent week never blames this file
        e = ms.setdefault(mid, {}); was = e.get("now")
        if not (math.isfinite(usd) and usd > 0) or was and (unit != e["unit"] or not 1 / NONSENSE_X <= usd / was <= NONSENSE_X):
            log(f"fal lists {mid} at {usd:g} {unit} (before: {was} {e.get('unit')}): not taken over", "WARN")
            if e.get("odd") != str(usd) + unit: e["odd"] = str(usd) + unit; say.append((mid, usd, f"The price list of our seller fal shows something for {what} today that cannot be right. It is not taken over: your films are counted at the price of before, and the list is read again every day. Nothing for you to do."))
            continue
        if not was: e.update(base=usd, told=usd)
        got = GP._weigh((usd,), (was,), (e["base"],), e, "now", now.date()) or ((was,), "odd"); e.pop("odd", None)
        if got[1]:
            log(f"fal lists {mid} at {usd:g} {unit} (before: {was}): the price of before stays ({got[1]})", "WARN")
            if got[1] == "deep": GP._ask(what, mid, (usd,), (was,), None, e, now.date(), True, GP.FAL)
            continue
        for k in ("low", "asked", "yes"): e.pop(k, None)
        e.update(now=usd, unit=unit); k = usd / e["told"] - 1
        if abs(k) > TOLD_SHARE + 1e-9:
            e["told"] = usd; say.append((mid, usd, f"Our seller fal asks {abs(k) * 100:.0f} percent {'more' if k > 0 else 'less'} for {what} than before. From now on every film is counted and booked at the new price, so this month's money may make {'fewer' if k > 0 else 'more'} films. Nothing for you to do."))
    set_setting("PRICES_LISTED", json.dumps(d, separators=(",", ":")))
    from whatifs import notify as NT
    for mid, usd, text in say: NT.send("scout_price", text, [("OK", "OK")], tier="week", default="ok", expires_h=72, dedupe_key=f"price_today|{mid}|{usd:g}|{day}")

PAGE_WAIT_S = 10.0      # K49: no price page holds a film longer than this, all of them together
def _in_time(reads):
    """{name: what its free read gave} of several reads side by side; one that failed or is not back within PAGE_WAIT_S is left out (it ends by itself: nothing waits for it)."""
    import threading, time
    got = {}
    def one(k, f):
        try: got[k] = f()
        except Exception: pass      # left out: before_film says it in its one line
    ts = [threading.Thread(target=one, args=x, daemon=True) for x in reads.items()]; until = time.monotonic() + PAGE_WAIT_S
    for t in ts: t.start()
    for t in ts: t.join(max(0.0, until - time.monotonic()))
    return {k: v for k, v in list(got.items()) if v}

def before_film(now=None):
    """K49 (order 1738): before a NEW film is begun fal, Google and Anthropic say what they charge today, once a day, a seller already read today not again; a changed price counts at once, under the laws of the
    daily and weekly look (prices, googleprices.read, sellerprices.read). A page that is dead, slow or unreadable holds nobody: the last known price counts, and one log line says so."""
    from whatifs import drift as DR, googleprices as GP, sellerprices as SP
    now = now or now_utc(); day = now.date(); d = _listed()
    if d.get("film") == day.isoformat(): return
    d["film"] = day.isoformat(); set_setting("PRICES_LISTED", json.dumps(d, separators=(",", ":"))); due = lambda k: GP.due(d.get(k) or {}, day, 1); reads = {}      # said first: whatever breaks, it is asked once a day
    if env("FAL_KEY") and d.get("day") != day.isoformat(): reads.update({("fal", m): lambda m=m: fal_prices([m])[m] for m in _bought()})
    if env("GEMINI_KEY") and due("google"): reads.update({("Google", u): lambda u=u: DR._fetch_page(u) for u in GP.PAGES})
    if env("ANTHROPIC_KEY") and due("anthropic"): reads["Anthropic", SP.ANTHROPIC_MD] = lambda: SP._fetch(SP.ANTHROPIC_MD)
    got = _in_time(reads); dead = []
    for who in dict.fromkeys(k for k, _u in reads):
        have = {u: got.get((who, u)) or "" for k, u in reads if k == who}
        if who == "fal": have = {u: v for u, v in have.items() if v}; good = bool(have)
        elif who == "Google": good = any(GP.listed(t, mid, kind, day) for t in have.values() if t for _r, mid, kind, _w in GP.used())
        else: good = any(SP.anthropic_page(t, mid) for t in have.values() for _r, mid, _w in SP.used_anthropic())
        if not good: dead.append(who)
        elif who == "fal": prices(now, have)
        else: (GP if who == "Google" else SP).read(now, have, 1)
    if dead: log(f"before this film the price page of {', '.join(dead)} was dead, slow or unreadable: the last known price counts", "WARN")

def fal_schema(endpoint_id):
    """The model's whole OpenAPI document from fal's listing (no key needed), or None when the listing has none. Offline: a document that says what
    the model's own row in CLIP_MODELS says (nothing is proven offline; the tests hand in their own documents)."""
    if FAKE:
        from whatifs import clips as CL
        r = CL.row(endpoint_id) or {}; props = {"prompt": {"type": "string"}, str(r.get("start") or "image_url"): {"type": "string"},
                                                "duration": {"type": "integer", "minimum": int(r.get("min_s") or 5), "maximum": int(r.get("max_s") or 5)}}
        if r.get("res_field"): props[str(r["res_field"])] = {"type": "string", "enum": list((r.get("usd_s") or {}).keys())}
        return {"components": {"schemas": {"Input": {"properties": props}}}}
    h = {"Authorization": f"Key {env('FAL_KEY')}"} if env("FAL_KEY") else {}
    j = _get(f"{FAL}/models", [("endpoint_id", endpoint_id), ("expand", "openapi-3.0")], h)
    doc = next(((m.get("openapi") or None) for m in j.get("models", []) if m.get("endpoint_id") == endpoint_id), None)
    return None if not isinstance(doc, dict) or doc.get("error") else doc

def aa_ranking(category="image-to-video"):
    key = env("AA_API_KEY")
    if FAKE or not key: return {}
    url = f"{AA}/media/image-to-video/models/free" if category == "image-to-video" else f"{AA}/media/{category}/models/free"      # PR11 G3b: the other categories' paths are not read yet
    j = _get(url, headers={"x-api-key": key})
    return {str(m.get("name", "")).lower(): m.get("elo") for m in j.get("data", [])}

# ------------------------------------------------------------------ PR11 G3b: the wider scout (SCOUT_CATEGORIES; default = today's one category)
CATEGORIES = ("image-to-video", "text-to-image", "image-to-image", "text-to-speech")
LINE_PRICE = {"text-to-image": (("megapixel", "PRICE_STILL_PER_MP", 1.0), ("image", "PRICE_THUMB_USD", 1.0)),       # stills (per megapixel) and key art (an image)
              "image-to-image": (("image", "PRICE_GEM_IMAGE_USD", 1.0),),                                          # start frames (an image)
              "text-to-speech": (("second", "PRICE_GEM_TTS_OUT", 25 / 1e6), ("minute", "PRICE_GEM_TTS_OUT", 60 * 25 / 1e6))}      # voice: USD per million audio tokens, 25 a second

def categories():
    """The categories of SCOUT_CATEGORIES that fal lists (CATEGORIES), in the cell's order; empty or unknown words -> today's image-to-video."""
    got = [c.strip().lower() for c in str(S("SCOUT_CATEGORIES") or "").split(",") if c.strip().lower() in CATEGORIES]
    return list(dict.fromkeys(got)) or ["image-to-video"]

def vs_price(category, p, elo=""):
    """The note of a new entry of another line: 'x% under / over the price in use' against that line's price cell when fal's unit is the cell's
    unit, else that the units differ; with an Artificial Analysis rank its Elo per rupee. Price only: no quality word without a rank."""
    try: up = float(p.get("unit_price"))
    except (TypeError, ValueError): return "no listed price"
    unit = str(p.get("unit") or "").lower(); out = f"unit {unit or '?'}: not comparable with the price in use"
    for word, cell, k in LINE_PRICE.get(category, ()):
        if unit.startswith(word):
            ref = S(cell, float) * k
            if ref > 0: out = f"{abs(up - ref) / ref * 100:.0f}% {'under' if up < ref else 'over' if up > ref else 'at'} the price in use ({cell}: USD {ref:.6g} per {word})"
            break
    if elo not in ("", None) and up > 0:
        try: out += f"; Elo {float(elo):.0f}, {float(elo) / (up * (S('USD_INR', float) or 117.0)):.1f} Elo per rupee of its unit; Data: Artificial Analysis"
        except (TypeError, ValueError): pass
    return out

def bakeoff_refresh(st, n=3, clip_s=5):
    """The bake-off's candidate list from Tool_Scout's newest image-to-video rows priced by the second: BAKEOFF_CLIP_MODELS and BAKEOFF_CLIP_PRICES
    (USD a clip_s-second clip). Written only when it changes; the bake-off stays the gate. Returns the ids written (or [])."""
    rows = [r for r in st.rows("Tool_Scout") if r.get("category") == "image-to-video" and str(r.get("unit") or "").lower().startswith("second")]
    keep = []
    for r in sorted(rows, key=lambda r: str(r.get("ts") or ""), reverse=True):
        try: usd = float(r.get("unit_price"))
        except (TypeError, ValueError): continue
        if usd > 0 and r.get("endpoint_id") and r["endpoint_id"] not in [k for k, _ in keep]: keep.append((r["endpoint_id"], usd * clip_s))
        if len(keep) >= n: break
    ms, ps = ",".join(k for k, _ in keep), ",".join(f"{v:.4g}" for _, v in keep)
    if not keep or (ms == str(S("BAKEOFF_CLIP_MODELS") or "") and ps == str(S("BAKEOFF_CLIP_PRICES") or "")): return []
    set_setting("BAKEOFF_CLIP_MODELS", ms); set_setting("BAKEOFF_CLIP_PRICES", ps); return [k for k, _ in keep]

def makers_week(cat=None):
    """JOB 66 part 3 (c, g): both clip makers of the story films looked up on fal's own list, free. An announced end is told once; a maker that answered 'gone'
    and is listed again is forgotten (filmmodels.clip_back), and it is asked again in no other way. A NEWER clip model of either maker on fal's list is one
    plain line for each version - never used by itself: a clip maker is chosen by looking at its clips. 2 Jan 2027: no line about any of them while our own movement
    makes every scene (own). Never raises."""
    from whatifs import filmmodels as FMD, notify as NT, paintalive as PA, samplekinds as SK
    out, own = {}, PA.own_only()
    try:
        ids = {SK.KINDS[k]["model"]: k for k in FMD._makers()}; beside = [k for k in FMD.watched() if k not in ids.values()]      # those of MOVERS (whatifs/movers.py): several may be one model
        for mid, s in fal_status(list(dict.fromkeys([*ids, *(SK.KINDS[k]["model"] for k in beside if SK.KINDS[k]["provider"] == "fal")]))).items():
            for k in beside:
                if SK.KINDS[k]["model"] != mid: continue
                out[k] = s
                if s == "active": FMD.clip_back(k)
                elif s != "missing" and not own:
                    NT.send("text_model_new", f"fal says the clip maker {FMD._name(k)}, which moves your films' scenes when the film machine cannot, is {s}: the day it stops, the next maker on the list takes over by itself. Nothing for you to do.",
                            default="the next maker on the list", dedupe_key=f"mover_ending|{k}|{s}")
            if mid not in ids: continue
            k = ids[mid]; out[k] = s
            if s == "active": FMD.clip_back(k)
            elif s != "missing" and not own:
                NT.send("text_model_new", f"fal says the clip maker {FMD._name(k)} is {s}: the day it stops, your films' clips are made by the other maker by themselves. Nothing for you to do.",
                        default="the other maker takes over by itself", dedupe_key=f"clip_ending|{k}|{s}")
        from whatifs import eleven as EL, looks as LK                    # JOB 66 part 4: the pinned voice model of the story films, on the same list
        eng, ver = LK.VOICE_KINDS.get(LK.voice_pick()[0]) or ("", None)
        if eng == "eleven":
            v = EL.TTS["turbo" if ver == "turbo" else "v4"]; s = fal_status([v]).get(v, "active"); out["voice"] = s
            if s != "active": FMD.voice_ended(v, s)
            else: FMD.voice_back(LK.voice_pick()[0])
        cat = fal_catalog() if cat is None else cat; dates = {m.get("endpoint_id"): str((m.get("metadata") or {}).get("date") or "") for m in cat}
        for mid, k in ids.items():
            mine = dates.get(mid, "")
            for m in cat:
                e, md = str(m.get("endpoint_id") or ""), m.get("metadata") or {}
                if own or e == mid or not e.startswith(mid.split("/")[0] + "/") or str(md.get("status") or "active") != "active" or (mine and str(md.get("date") or "") <= mine): continue
                NT.send("clip_family_new", f"The clip maker {FMD._name(k)} has a newer clip model on fal ({md.get('display_name') or e}). Nothing changes: your films keep the clips of the model they "
                        "use now, until its clips are looked at. Nothing for you to do.", default="nothing changes", dedupe_key=f"newer_clip|{e}")
                out.setdefault("newer", []).append(e)
    except Exception as e: log(f"the clip makers were not looked up on fal's list ({scrub(e)[:120]})", "WARN")
    return out

SCOUT_AGAIN_H = 6

def weekly(now=None):
    """The week's look on SCOUT_WEEKDAY. It is stamped done (SCOUT_LAST) only after it worked (22 Dec 2026 patch, joined to today's code); one that failed
    is tried again SCOUT_AGAIN_H hours later, on the days after too (a stamp older than a week is due on any day, so a week with no Wednesday tick is
    not lost)."""
    now = now or now_utc(); last, tried = parse_iso(str(S("SCOUT_LAST") or "")), parse_iso(str(S("SCOUT_TRIED_AT") or ""))
    if not S("SCOUT_ON", bool) or str(S("SCOUT_LAST") or "")[:10] == now.strftime("%Y-%m-%d"): return {}
    if now.weekday() != S("SCOUT_WEEKDAY", int) and not (last and (now - last).days >= 7): return {}
    if tried and 0 <= (now - tried).total_seconds() < SCOUT_AGAIN_H * 3600: return {}
    set_setting("SCOUT_TRIED_AT", iso(now)); res = {"new": [], "deprecated": []}
    try:
        st = store(); seen = {r.get("endpoint_id") for r in st.rows("Tool_Scout")}
        for i, s in fal_status(used_endpoints()).items():
            if s != "active": res["deprecated"].append((i, s))
        if res["deprecated"]:
            from whatifs import notify as NT
            NT.send("scout_deprecated", "URGENT: a model the pipeline uses is " + ", ".join(f"{i} ({s})" for i, s in res["deprecated"])
                    + ". The Steward will fall back down the ladder; tell me if you want a replacement chosen now.",
                    [("OK", "OK")], tier="now", urgent=True, default="ok", expires_h=72, dedupe_key="dep|" + ",".join(i for i, _ in res["deprecated"]))
        from whatifs import clips as CL
        if CL.on():                                                            # v12 V2d: the listing's price is a BASE figure, wrong for our setting in four of five models read on 13 Nov 2026 -
            res["clips"] = CL.review(now)                                      # it is watched (a move marks the row stale and tells the owner) and never written into the estimate
        hero = str(S("FAL_HERO_MODEL") or "")                                 # v11: the real price of our animated-scene model, from fal's pricing API
        p = fal_prices([hero]).get(hero) if (hero and not CL.on()) else None
        if p and str(p.get("unit", "")).lower().startswith("second"):
            real5 = round(float(p["unit_price"]) * 5, 4); cur = S("PRICE_KLING_USD", float)
            res["price_check"] = {"model": hero, "usd_per_5s": real5, "was": cur}
            if cur <= 0 or abs(real5 - cur) / cur > 0.10:
                set_setting("PRICE_KLING_USD", str(real5))
                from whatifs import notify as NT
                NT.send("scout_price", f"Price update: {hero} now costs ${real5:.3f} per 5-second scene (the cost model said ${cur:.3f}). The budget plan now uses "
                        "the real price.", [("OK", "OK")], tier="digest", default="ok", expires_h=72, dedupe_key=f"price|{hero}|{real5}")
        cats = categories(); whole = None                                      # PR11 G3b: SCOUT_CATEGORIES (default image-to-video = today's one read)
        for cn in cats:
            one = cn == "image-to-video"; seen |= set(res["new"]); before = len(res["new"])
            got = fal_catalog() if one else fal_catalog(cn); whole = got if one else whole
            cat = [m for m in got if m.get("endpoint_id") not in seen]
            prices = fal_prices([m["endpoint_id"] for m in cat]); aa = aa_ranking() if one else aa_ranking(cn); rows = []
            for m in cat:
                md = m.get("metadata") or {}; p = prices.get(m["endpoint_id"], {})
                elo = next((v for k, v in aa.items() if k and k in str(md.get("display_name", "")).lower()), "")
                rows.append({"ts": iso(now), "endpoint_id": m["endpoint_id"], "name": md.get("display_name", ""), "category": cn,
                             "unit_price": p.get("unit_price", ""), "unit": p.get("unit", ""), "aa_elo": elo,
                             "note": ("Data: Artificial Analysis" if elo else "") if one else vs_price(cn, p, elo)})
            if rows: st.append("Tool_Scout", rows); res["new"] += [r["endpoint_id"] for r in rows]      # desk ruling S4: one Sheet write a category, all its rows
            if len(res["new"]) > before: log(f"tool scout: {len(res['new']) - before} new {cn} model(s) logged in Tool_Scout")
        makers_week(whole)                                                     # JOB 66 part 3: both clip makers of the story films, on the list just read
        if cats != ["image-to-video"]: res["bakeoff"] = bakeoff_refresh(st)
        set_setting("SCOUT_LAST", iso(now)); set_setting("SCOUT_TRIED_AT", "")      # last: done only when it worked
    except Exception as e: log(f"tool scout skipped: {scrub(e)[:160]}", "WARN")
    from whatifs import eleven as EL; EL.newer()                               # ONE VOICE: a newer version of the voice model is told, never used
    return res


# ------------------------------------------------------------------ a model on the seller's list that no rule knows by name (29 Dec 2026)
def known_ids():
    """The ids the rules know: the used endpoints, the kinds' models and the Models tab."""
    from whatifs import samplekinds as SK
    ids = set(used_endpoints())
    for k in SK.KINDS.values():
        if isinstance(k, dict) and k.get("model"): ids.add(str(k["model"]))
    try:
        for r in store().rows("Models"):
            if r.get("model"): ids.add(str(r["model"]))
    except Exception:
        pass
    try:
        for r in store().rows("Tool_Scout"):
            if r.get("endpoint_id"): ids.add(str(r["endpoint_id"]))
    except Exception:
        pass
    return ids


NEW_DAYS, NEW_MOST = 31, 10      # only what the seller listed in the last month, the newest few: its lists hold hundreds of models


def unknown(fetch=None, now=None):
    """The newest models on the seller's (fal's) own list that make pictures or speech and that no rule knows by name."""
    out, seen, known = [], set(), known_ids()
    since = ((now or now_utc()) - dt.timedelta(days=NEW_DAYS)).strftime("%Y-%m-%d")
    for cat in ("text-to-image", "image-to-image", "text-to-speech"):
        for m in (fal_catalog(cat, fetch=fetch) if fetch is not None else fal_catalog(cat)):
            mid, md = str(m.get("endpoint_id") or ""), m.get("metadata") or {}
            day = str(md.get("date") or "")[:10]
            if not mid or mid in seen or mid in known or (day and day < since): continue
            seen.add(mid)
            out.append({"mid": mid, "name": str(md.get("display_name") or mid)[:60], "category": cat, "seller": "fal", "date": day})
    out = sorted(out, key=lambda x: x["date"], reverse=True)[:NEW_MOST]
    try: prices = fal_prices([m["mid"] for m in out]) if out else {}
    except Exception: prices = {}
    for m in out:
        p = prices.get(m["mid"]) or {}; m.update(unit_price=p.get("unit_price", ""), unit=str(p.get("unit") or ""))
    return out


def offer(fetch=None, now=None):
    """A model on the seller's list that no rule knows by name needs nothing of him by itself: one line in the log and one line in the monthly
    mail (whatifs/enddates.py:monthly_mail), noted once in the store. Never a card, never put in use by itself. Returns the models noted."""
    from whatifs import enddates as ED
    out, lines = unknown(fetch, now), []
    for m in out:
        note = vs_price(m["category"], {"unit_price": m["unit_price"], "unit": m["unit"]})
        text = (f"new model on the seller's list: {m['mid']} ({m['name']}, seller {m['seller']}, {m['category']}; "
                f"price {m['unit_price']} {m['unit']} against our rules: {note}) - nothing is used by itself")
        log(f"tool scout: {text}")
        lines.append(text)
    ED.note(lines, now)
    try:
        from whatifs import newpainter as NP
        if not FAKE and NP.on():
            NP.maybe_run(now=now)
    except Exception as e:
        log(f"new painter check skipped ({scrub(e)[:80]})", "WARN")
    return out
