"""The weekly tool scout: new models, prices and deprecations from the fal catalog and Artificial Analysis. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
from whatifs.core import S, log, store, iso, now_utc, parse_iso, set_setting, env, FAKE, scrub

FAL = "https://api.fal.ai/v1"
AA = "https://artificialanalysis.ai/api/v2"

def used_endpoints():
    ids = {str(S(k) or "").strip() for k in ("FAL_HERO_MODEL", "FAL_LIVING_MODEL", "FAL_IMAGE_MODEL") if str(S(k) or "").strip()}
    return sorted(i for i in ids if "/" in i)

def _get(url, params=None, headers=None):
    import requests
    r = requests.get(url, params=params, headers=headers or {}, timeout=30); r.raise_for_status(); return r.json()

def fal_catalog(category="image-to-video"):
    if FAKE:
        return [{"endpoint_id": "fal-ai/newvid/v1/image-to-video", "metadata": {"display_name": "NewVid 1", "status": "active", "date": "2026-11-08"}}]
    h = {"Authorization": f"Key {env('FAL_KEY')}"} if env("FAL_KEY") else {}
    out, params = [], {"category": category, "status": "active", "sort": "recent", "limit": 50}
    for _ in range(3):                                                        # newest first; 3 pages is plenty weekly
        j = _get(f"{FAL}/models", params, h); out += j.get("models", [])
        if not j.get("has_more"): break
        params["cursor"] = j["next_cursor"]
    return out

def fal_key(): return {"Authorization": f"Key {env('FAL_KEY')}"} if env("FAL_KEY") else {}

def fal_each(ids, one):
    """one(some ids) -> {id: entry}. ONE unknown id and fal answers 404 for the whole question (measured 22 Dec 2026): then each is asked alone and the
    unknown ones are left out. Any other refusal raises - it says nothing about a model."""
    def lost(e): return getattr(getattr(e, "response", None), "status_code", 0) == 404
    try: return one(ids)
    except Exception as e:
        if not lost(e): raise
    got = {}
    for i in ids if len(ids) > 1 else ():
        try: got.update(one([i]))
        except Exception as x:
            if not lost(x): raise
    return got

def fal_listed(ids, extra=(), get=None):
    """{model id: its entry on fal's listing, None = fal does not know it}. A reply without the list raises: it says nothing about a model."""
    ids = list(ids); got = fal_each(ids, lambda some: {m["endpoint_id"]: m for m in (get or _get)(f"{FAL}/models", [("endpoint_id", i) for i in some] + list(extra), fal_key())["models"]})
    return {i: got.get(i) for i in ids}

def fal_status(ids):
    if FAKE: return {i: "active" for i in ids}
    return {i: str((m.get("metadata") or {}).get("status") or "active") if m else "missing" for i, m in fal_listed(ids).items()}

def fal_licence(ids):
    """{model id: the licence word of fal's own listing ("commercial", "research", ...)} - free, no key needed. v12 V2d-b: read live, because a model
    the code paid was licensed for research only. Offline: what each model's own row says."""
    if FAKE:
        from whatifs import clips as CL
        return {i: str((CL.row(i) or {}).get("lic") or "") for i in ids}
    return {i: str(m.get("license_type") or (m.get("metadata") or {}).get("license_type") or "") for i, m in fal_listed(ids).items() if m}

def fal_prices(ids):
    if not ids: return {}
    if FAKE: return {i: {"unit_price": 0.07, "unit": "second", "currency": "USD"} for i in ids}
    return fal_each(list(ids)[:50], lambda some: {p["endpoint_id"]: p for p in _get(f"{FAL}/models/pricing", [("endpoint_id", i) for i in some], fal_key()).get("prices", [])})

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

SCOUT_AGAIN_H = 6

def weekly(now=None):
    """The week's look on SCOUT_WEEKDAY. FOREVER 7 (C6): it is stamped done (SCOUT_LAST) only after it worked; one that failed is tried again SCOUT_AGAIN_H hours
    later, on the days after too (a stamp older than a week is due on any day)."""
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
        cats = categories()                                                    # PR11 G3b: SCOUT_CATEGORIES (default image-to-video = today's one read)
        for cn in cats:
            one = cn == "image-to-video"; seen |= set(res["new"]); before = len(res["new"])
            cat = [m for m in (fal_catalog() if one else fal_catalog(cn)) if m.get("endpoint_id") not in seen]
            prices = fal_prices([m["endpoint_id"] for m in cat]); aa = aa_ranking() if one else aa_ranking(cn); rows = []
            for m in cat:
                md = m.get("metadata") or {}; p = prices.get(m["endpoint_id"], {})
                elo = next((v for k, v in aa.items() if k and k in str(md.get("display_name", "")).lower()), "")
                rows.append({"ts": iso(now), "endpoint_id": m["endpoint_id"], "name": md.get("display_name", ""), "category": cn,
                             "unit_price": p.get("unit_price", ""), "unit": p.get("unit", ""), "aa_elo": elo,
                             "note": ("Data: Artificial Analysis" if elo else "") if one else vs_price(cn, p, elo),
                             **({"released": str(md.get("date") or "")[:10], "licence": md.get("license_type") or ""} if cats != ["image-to-video"] else {})})      # TOOLS 4: bettertools tests only a new one that may be used in a film
            if rows: st.append("Tool_Scout", rows); res["new"] += [r["endpoint_id"] for r in rows]      # desk ruling S4: one Sheet write a category, all its rows
            if len(res["new"]) > before: log(f"tool scout: {len(res['new']) - before} new {cn} model(s) logged in Tool_Scout")
        if cats != ["image-to-video"]: res["bakeoff"] = bakeoff_refresh(st)
        set_setting("SCOUT_LAST", iso(now)); set_setting("SCOUT_TRIED_AT", "")      # last: done only when it worked
    except Exception as e: log(f"tool scout skipped: {scrub(e)[:160]}", "WARN")
    return res
