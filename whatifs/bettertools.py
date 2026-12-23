"""Better makers of a Short's pictures and clips: found by the scout, tested once beside the one in use, taken when at least as good; a voice is only proposed. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, os, re, subprocess
from whatifs.core import FAKE, S, WORK, cost_mark, iso, log, now_utc, parse_iso, scrub, set_setting, store
from whatifs import looks as LK, makers as MK, samplekinds as SK, scout as SC, sellers as SL, shorts2 as SH, steward as STW

JOBS = {"figure": "image-to-image", "clip": "image-to-video", "plain": "text-to-image"}      # a job of a Short -> the scout's category its makers stand in
NEW_D, AGAIN_D = 120, 90      # a model older than this when the scout first saw it was there when the makers in use were chosen; one refused or beaten is looked at again after AGAIN_D days
PAGES_MOST = 4                # the most models whose page and inputs are read a week (free)
MONTH_MOST = 2                # the most tests paid for in a calendar month, each at most BETTER_TEST_MOST_INR
YOUNG_D = 14                  # while the book of changes (whatifs/changes.py) is not on this branch: another change younger than this and nothing is tested
LEAST_SIDE = 700              # the short side of a picture he would be shown (the makers in use give 720 and more)
MARK = "better_test"
SIZES = ("768p", "720p", "1080p")
# what the makers are asked for: his man in three lights and distances; the same without him; two shots that must move
SHOTS = {"figure": ("He stands on a dry sea bed at noon, one hand shading his eyes, old ships lying on their sides far behind him", "He walks up a wide stone stair in heavy rain at night, seen from the side, one lit window behind him",
                    "Close view of his face in cold morning light, snow settling on his hair and his collar"),
         "plain": ("A dry sea bed at noon, old ships lying on their sides, the horizon wide and clear", "An empty city street under a metre of clear water at dusk, the street lamps lit", "The Moon very large above a calm harbour, small boats in front of it")}
MOVES = ("He turns his head slowly towards us and takes one step, the wind moving his coat and his hair.", "The water runs steadily through the whole street, the lamps shake in the wind, the clouds move.")


def on(): return S("BETTER_ON", bool)

def _book():
    """Cell BETTER_SEEN: {"seen": {model: [day, why it was not taken]}, "paid": [the days of the tests paid for], "voice": the day of the last word on a voice}."""
    try: d = json.loads(str(S("BETTER_SEEN") or "").strip() or "{}")
    except ValueError: d = {}
    d = d if isinstance(d, dict) else {}
    return {"seen": dict(d.get("seen") or {}), "paid": list(d.get("paid") or []), "voice": str(d.get("voice") or "")}

def _keep(b): set_setting("BETTER_SEEN", json.dumps({**b, "seen": dict(sorted(b["seen"].items(), key=lambda x: str(x[1]))[-150:]), "paid": b["paid"][-6:]}))

def may_start(role, now):
    """(ok, why): one change at a time, asked before a test is paid for. The book of changes decides once it is on the branch (whatifs/changes.py of
    desk/safechange-22dec); until then a change of a model or a maker younger than YOUNG_D days makes the next one wait."""
    try: from whatifs import changes as CH
    except ImportError: CH = None
    if CH is not None: return CH.may_start(role, now)
    r = next((r for r in reversed(store().rows("Model_Changes")) if str(r.get("kind") or "") in ("", "switch") and r.get("to") and dt.timedelta(0) <= now - (parse_iso(r.get("ts")) or now - dt.timedelta(days=999)) < dt.timedelta(days=YOUNG_D)), None)
    return (True, "") if r is None else (False, f"one change at a time: {r['role']} changed on {str(r['ts'])[:10]}")


# ------------------------------------------------------------------ one candidate, from its maker's own page and inputs (free)
def page_usd(text, job, size=""):
    """USD one piece costs at our size, as the maker's own page says it: the DEAREST figure for one picture (or one second of a clip) at our size, and the fee
    of the one sheet a picture of the man is asked with. None = the page prices it by tokens or by machine time, or not at all: never guessed."""
    t = re.sub(r"\s+", " ", STW.visible_text(text)).lower(); usd = r"\$\s?(\d+(?:\.\d+)?)\s*"
    def got(what): return [float(x) for x in re.findall(usd + what, t)]
    if job == "clip":
        sec = r"(?:/|per)\s*(?:video |output |generated )?second"
        return max((size and got(sec + r"\s*(?:at|for|in)\s*" + re.escape(size.lower()))) or got(sec) or [0]) or None
    one = got(r"(?:/|per)\s*(?:output |generated )?image\b") + got(r"at\s*1k\b"); mp = got(r"(?:/|per)\s*(?:output )?(?:megapixel|mp)\b")      # 720 x 1280 is billed as one megapixel
    if re.search(r"per 1m\b|million tokens|per 1k tokens|compute second", t) or not (one or mp): return None
    fee = max(got(r"(?:/|per)\s*(?:input|reference) (?:image|megapixel)") or [0.0 if one else max(mp)]) if job == "figure" else 0.0
    return round(max(one or mp) + fee, 6)

def _words(p):
    """The values an input takes ([] = any)."""
    return list((p or {}).get("enum") or next((x["enum"] for x in (p or {}).get("anyOf") or [] if isinstance(x, dict) and x.get("enum")), []))

def _inputs(doc):
    """(the input fields, the ones it will not do without) of a model's own document."""
    from whatifs import clips as CL
    p = CL._props(doc); s = next((s for s in (((doc or {}).get("components") or {}).get("schemas") or {}).values() if isinstance(s, dict) and s.get("properties") is p), {})
    return p, list(s.get("required") or [])

def _request(job, p):
    """({the fixed part of the request, the fields the pictures go in}, "") or (None, why this model cannot do the job)."""
    if not p: return None, "its inputs could not be read"
    a, row = {}, {"seed": "seed" in p}; low = {str(x).lower(): x for x in _words(p.get("resolution"))}
    if job == "clip":
        start = "image_url" if "image_url" in p else next((k for k in p if k.endswith("image_url") and not k.startswith(("end", "last", "tail", "mask"))), "")
        if not start: return None, "it takes no start picture"
        need = SL.SECONDS[LK.clip_kind()]; d = p.get("duration")
        if not isinstance(d, dict): return None, "it does not say how long its clip is"
        fit = sorted((float(re.sub(r"[^\d.]", "", str(x))), x) for x in _words(d) if re.search(r"\d", str(x)) and float(re.sub(r"[^\d.]", "", str(x))) >= need)
        if _words(d) and not fit: return None, "its clip is too short"
        if fit: secs, a["duration"] = fit[0]
        else:
            secs = max(float(need), float(d.get("minimum") or 0)); a["duration"] = secs if d.get("type") == "number" else str(int(secs)) if d.get("type") == "string" else int(secs)
            if secs > float(d.get("maximum") or secs): return None, "its clip is too short"
        size = next((x for x in SIZES if x in low), "")
        if low and not size: return None, "it does not give our size"
        if size: a["resolution"] = low[size]
        if "9:16" in _words(p.get("aspect_ratio")): a["aspect_ratio"] = "9:16"
        row.update(start=start, secs=int(secs) if secs == int(secs) else secs, size=size)
    else:
        sz = p.get("image_size") or {}
        if any("$ref" in x or x.get("type") == "object" for x in [sz] + list(sz.get("anyOf") or [])): a["image_size"] = {"width": 720, "height": 1280}
        elif "portrait_16_9" in _words(sz): a["image_size"] = "portrait_16_9"
        elif "9:16" in _words(p.get("aspect_ratio")):
            a["aspect_ratio"] = "9:16"
            if "1k" in low: a["resolution"] = low["1k"]
        else: return None, "it gives no upright picture"
        if job == "figure":
            refs = next((k for k in ("image_urls", "reference_image_urls", "input_image_urls", "image_url") if k in p), "")
            if not refs: return None, "it does not take the man's sheet"
            row.update(refs=refs, one=refs == "image_url")
    a.update({k: v for k, v in (("num_images", 1), ("enable_safety_checker", True), ("generate_audio", False)) if k in p})
    if job != "clip" and "png" in _words(p.get("output_format")): a["output_format"] = "png"
    return dict(row, args=a), ""

def read(job, mid, fetch, now_usd):
    """(row, "") = this model can do the job at a price inside the scout's price rule; (None, why)."""
    text = fetch(f"https://fal.ai/models/{mid}"); st = STW.parse_page(text, mid)["status"]
    if st != "ok": return None, "its page could not be read" if st == "unread" else "it is being retired"
    p, need = _inputs(SC.fal_schema(mid) or {}); row, why = _request(job, p)
    if row is None: return None, why
    more = [k for k in need if k not in row["args"] and k not in ("prompt", row.get("start"), row.get("refs"))]
    if more: return None, "it also needs " + ", ".join(more)
    usd = page_usd(text, job, row.get("size") or "")
    if usd is None: return None, "its page names no price for one piece"
    usd = round(usd * float(row.get("secs") or 1), 6)
    if usd > now_usd * S("MODEL_MAX_PRICE_RATIO", float) or usd > S("MODEL_MAX_USD_CLIP", float): return None, f"over the price rule (USD {usd:g} against {now_usd:g} now)"
    return dict(row, job=job, model=mid, bound=usd), ""

def usd_now(job): return LK.clip_usd() if job == "clip" else LK.plan_usd(job == "figure")

def _fits(job, more):
    """May the month carry a dearer maker? What it adds to every Short of the month's plan stands inside what the plan leaves free."""
    from whatifs import costguard as CG, governor as G
    key = {"figure": "pictures", "plain": "pictures", "clip": "hero_clips"}[job]; n = next((sum((x.get("calls") or {}).values()) for x in CG.lines("short", fmt="D") if x["key"] == key), 0)
    return more * S("USD_INR", float) * n * S("SHORTS_PER_MONTH", int) <= float(G.split().get("free_inr") or 0)

def find(now, fetch, b):
    """The first maker of the week that passes every free look: {job, row, now: the maker in use, usd: its price}; None = nobody. Newest first; every refusal is
    kept with its day and its reason (cell BETTER_SEEN)."""
    day = now.date(); left = PAGES_MOST; typed = {v["model"] for v in SK.KINDS.values()}; use = dict(MK.used()); rows = store().rows("Tool_Scout")
    def fresh(i):
        d = b["seen"].get(i)
        return not d or (str(d[1]) != "skip" and (day - dt.date.fromisoformat(str(d[0])[:10])).days >= AGAIN_D)
    for job, cat in JOBS.items():
        usd = usd_now(job); mine = {}
        for r in rows:
            try: age = (day - dt.date.fromisoformat(str(r.get("released") or "")[:10])).days
            except ValueError: continue
            i = str(r.get("endpoint_id") or "")
            if r.get("category") == cat and age <= NEW_D and str(r.get("licence") or "").lower() == "commercial" and i not in typed and fresh(i) and STW.usable(i): mine[i] = str(r["released"])
        for i in sorted(mine, key=mine.get, reverse=True):
            if left <= 0: return None
            left -= 1
            try: row, why = read(job, i, fetch, usd)
            except Exception as e: row, why = None, f"it could not be read ({scrub(e)[:80]})"
            if row and row["bound"] > usd * 1.001 and not _fits(job, row["bound"] - usd): row, why = None, "dearer, and the month's plan has no room for it"
            if row and worst_inr(job, usd, row["bound"]) > S("BETTER_TEST_MOST_INR", float): row, why = None, "its test would cost more than BETTER_TEST_MOST_INR"
            if row: return {"job": job, "row": row, "now": use[job], "usd": usd}
            b["seen"][i] = [day.isoformat(), why]; log(f"better tools: {i} for {MK.JOBS[job]}: {why}")
    return None


# ------------------------------------------------------------------ one small test beside the maker in use
def worst_inr(job, usd_cur, usd_new):
    """The most one test can cost, in rupees: every piece of both makers and every look at its bound (the sizes the picture eye's own money door counts)."""
    u = S("USD_INR", float); i, o = S("PRICE_GEM_FLASH_IN", float) * 4000 / 1e6 * u, S("PRICE_GEM_FLASH_OUT", float) * 4000 / 1e6 * u; n = len(MOVES) if job == "clip" else len(SHOTS[job])
    buy = n * (max(usd_cur, MK.bound(dict(MK.used())[job])) + usd_new) + (sum(LK.usd(f) for f in (True, False)) if job == "clip" else 0)
    return round(buy * u + 2 * n * (i + o) + (2 * (4 * i + o) if job == "clip" else 2 * (n * i + o) + 2 * n * i + o), 2)

def _piece(kind, text, ep, path, sheet=None, start=None, seed=1):
    """One picture or clip of one maker through the sellers' door (money asked, booked); a refusal is that maker's own."""
    if kind == MK.ROLE:
        from whatifs import anim as AN
        AN.gemini_image(text, [sheet] if sheet else [], path, ep, "9:16"); return path
    return SL.buy(kind, text, ep, path, refs=[sheet] if sheet and int(SK.KINDS[kind]["max_refs"]) else (), seed=seed, **({"start": start} if start else {}))

class Void(RuntimeError):
    """No verdict: a look could not look, or the maker in use failed. The candidate is tested again another week."""

def _eye(img, shot, ep):
    e = SH._picture_eye(img, shot, shot, ep)
    if not isinstance(e, dict): raise Void("a look at a picture gave no answer")
    return bool(e["ok"])

def _set(paths, ep):
    v = SH.stills_verdict(SH._stills_eye(paths, ep), len(paths))
    if v is None: raise Void("the look over the pictures gave no answer")
    return v

def _clip_faults(path, start, secs):
    """What code can see on one clip: its shape, its length, a picture that stands still, a jump inside it."""
    from whatifs import clips as CL, motion as MOT, shortab as AB
    ok, said = CL.shape_ok(path, start)
    if not ok: return [f"another shape than its picture ({said})"]
    r = MOT.short_report(path); out = []
    if r["duration"] < secs - 0.3: out.append(f"it is {r['duration']:g} s long, not {secs:g}")
    if r["still"]: out.append("it stands still")
    if AB.cuts_of(path, max(0.1, r["duration"] - 0.1)): out.append("it jumps inside")
    return out

def _judged(tag, job, kind, ep, wd, sheet, starts):
    """One maker's pieces, bought and looked at: {eye: how many a viewer would pass, noes: what the look over all of them says no to, faults, files}."""
    r = {"eye": 0, "noes": [], "faults": [], "files": []}
    for i, shot in enumerate(MOVES if job == "clip" else SHOTS[job]):
        p = os.path.join(wd, f"{tag}{i}." + ("mp4" if job == "clip" else "png"))
        if job == "clip":
            _piece(kind, shot, ep, p, start=starts[i], sheet=sheet if i == 0 else None); r["faults"] += _clip_faults(p, starts[i], float(SL.SECONDS[kind]))
            for k, s in enumerate((0.1, SL.SECONDS[kind] / 2, SL.SECONDS[kind] - 0.4)):
                f = os.path.join(wd, f"{tag}{i}_{k}.png"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{s:.2f}", "-i", p, "-frames:v", "1", f], check=False)
                if os.path.exists(f): r["files"].append(f)
            r["eye"] += _eye(r["files"][-1], SHOTS["figure" if i == 0 else "plain"][i], ep) if r["files"] else 0
        else:
            _piece(kind, LK.words({"picture": shot, "figure": job == "figure"}), ep, p, sheet=sheet if job == "figure" else None); r["files"].append(p)
            from PIL import Image
            with Image.open(p) as im:
                if im.width >= im.height or im.width < LEAST_SIDE: r["faults"].append(f"its picture is {im.width} x {im.height}")
            r["eye"] += _eye(p, shot, ep)
    return r

def test(job, row, kind, ep):
    """The candidate beside the maker in use `kind`, on the same words: {ok, why}. Raises Void when nobody can say. As good = no fault code can see, as many pieces
    a viewer would pass, a clean look over all of them (the stills look a Short must pass, at its own bar) that says no to nothing more than for the one in use -
    and for pictures: both makers' pictures looked at as ONE set show the same man in one style. A dearer one must win outright."""
    wd = os.path.join(WORK, ep); os.makedirs(wd, exist_ok=True); new, starts = row["model"], []
    def cur(fn, *a, **k):
        try: return fn(*a, **k)
        except Void: raise
        except Exception as e: raise Void(f"the maker in use failed during the test ({scrub(e)[:100]})")
    sheet = cur(LK.sheet, wd)
    if job == "clip":
        for i, j in enumerate(("figure", "plain")): starts.append(cur(_piece, dict(MK.used())[j], LK.words({"picture": SHOTS[j][i], "figure": j == "figure"}), ep, os.path.join(wd, f"start{i}.png"), sheet=sheet if j == "figure" else None))
    try: b = _judged("new", job, new, ep, wd, sheet, starts)                    # the candidate first: one that cannot deliver loses before the other is paid
    except Void: raise
    except SL.Busy as e: raise Void(str(e)[:120])
    except Exception as e: return {"ok": False, "why": f"it could not deliver ({scrub(e)[:120]})"}
    if b["faults"]: return {"ok": False, "why": "; ".join(b["faults"])[:200]}
    a = cur(_judged, "cur", job, kind, ep, wd, sheet, starts); va, vb = _set(a["files"], ep), _set(b["files"], ep); a["noes"], b["noes"] = va["noes"], vb["noes"]; n = len(MOVES if job == "clip" else SHOTS[job])
    said = f"{b['eye']} of {n} pieces clean against {a['eye']} of {n}"
    if b["eye"] < a["eye"]: return {"ok": False, "why": said}
    if not vb["ok"] or len(b["noes"]) > len(a["noes"]): return {"ok": False, "why": "the look over its pictures says no to " + ", ".join(b["noes"])}
    if job != "clip":
        both = _set([f for p in zip(a["files"], b["files"]) for f in p], ep); no = [k for k in SH.STILLS_ONE if k in both["noes"]]
        if no: return {"ok": False, "why": "beside the maker in use it is not the same man" if "figure" in no else "beside the maker in use it is another style"}
    if row["bound"] > usd_now(job) * 1.001 and not (b["eye"] > a["eye"] or len(b["noes"]) < len(a["noes"])): return {"ok": False, "why": "as good, but dearer: a dearer one must be better"}
    return {"ok": True, "why": said + ", the look over all of them clean"}


# ------------------------------------------------------------------ taken, told, taken back
def card(role, frm, to, why):
    """The words and the answers of a change of a Short's maker (steward.switch sends them)."""
    job = role.split("_", 1)[1]; u = S("USD_INR", float); rs = lambda k: f"about Rs {MK.bound(k) * u:.2f} each" if k in SK.KINDS or k == MK.ROLE else "its old price"
    return (f"{MK.JOBS[job][:1].upper()}{MK.JOBS[job][1:]} of your Shorts are now made by {to}, {rs(to)} (before: {frm}, {rs(frm)}): {why}. Every Short is checked as before; the month's money limit stays. Nothing for you to do.",
            [("OK", "OK"), ("Put the old one back", f"OLDMAKER {role}")])

def take(job, row, frm, why, now):
    """The candidate makes that job's pieces from now on: its row in cell MAKERS_FOUND, then the switch (a row of Model_Changes, one card)."""
    d = MK.found_rows(); d[row["model"]] = dict(row, on=now.date().isoformat()); set_setting("MAKERS_FOUND", json.dumps(dict(list(d.items())[-6:])))
    return STW.switch("short_" + job, {"id": row["model"]}, f"tested beside it: {why}", tier="week")

def put_back(role):
    """His tap: the maker before this one is back, and this one is never offered again."""
    r = next((r for r in reversed(store().rows("Model_Changes")) if r.get("role") == role and r.get("to") == STW.current(role)), None)
    if r is None: return "that maker is not in use any more: nothing to put back"
    b = _book(); b["seen"][r["to"]] = [now_utc().date().isoformat(), "skip"]; _keep(b); STW.switch(role, {"id": r["from"]}, "your tap: the old one back", tier="week", kind="rollback")
    return f"{r['from']} makes {MK.JOBS[role.split('_', 1)[1]]} again"

def voice(now, b):
    """A voice is never tested nor switched by itself (items 874 and 1057: his ear chose it, cell SHORT_VOICE_D). A cheaper commercial voice maker that came since the last word is told, once a quarter at most."""
    from whatifs import eleven as EL, notify as NT
    if b["voice"] and (now.date() - dt.date.fromisoformat(b["voice"])).days < AGAIN_D: return ""
    mine = EL.usd_1k(EL.model_id((LK.VOICE_KINDS.get(LK.voice_pick()[0]) or ("", None))[1])); best = None
    for r in store().rows("Tool_Scout"):
        try: usd, age = float(r.get("unit_price")), (now.date() - dt.date.fromisoformat(str(r.get("released") or "")[:10])).days
        except (TypeError, ValueError): continue
        if r.get("category") == "text-to-speech" and age <= NEW_D and "1000 char" in str(r.get("unit") or "").lower() and str(r.get("licence") or "").lower() == "commercial" and 0 < usd < mine and (best is None or usd < best[0]): best = (usd, r)
    if not best: return ""
    b["voice"] = now.date().isoformat(); usd, r = best; name = LK.voice_pick()[1]
    NT.send("model_new", f"A cheaper voice maker is on the market: {r.get('name') or r['endpoint_id']} asks {100 * (1 - usd / mine):.0f}% less than {name}'s. Nothing changes: {name} speaks every Short. "
            f"To hear it: Open Claude, paste this message and ask it for one test line of {r['endpoint_id']} beside {name}, for your ear. A voice is changed only by you.", [("OK", "OK")], tier="week", default=f"{name} speaks on", expires_h=24 * 6, dedupe_key=f"voice_offer|{b['voice'][:7]}")
    return r["endpoint_id"]

def weekly(now=None, fetch=None):
    """manage's Sunday block, never in a pause and only when no other paid test ran this week: at most ONE test a week and MONTH_MOST a month, inside the scout's
    own money (BETTER_TEST_MOST_INR each, never over BAKEOFF_CAP_INR). Returns {job, taken, why}; {} = switched off or not asked. Never raises."""
    if not on() or (FAKE and fetch is None): return {}
    try:
        from whatifs import formats as FMT, governor as G
        now = now or now_utc(); fetch = fetch or STW._fetch; b = _book(); slog = STW._scout_log(now)
        voice(now, b); _keep(b)
        if "D" not in FMT.short_shares(): return {"why": "no Short is made from these makers"}
        if slog.get("tested_week") == slog["week"]: return {"why": "this week's test is made"}
        if sum(str(d)[:7] == now.strftime("%Y-%m") for d in b["paid"]) >= MONTH_MOST: return {"why": f"{MONTH_MOST} tests were paid for this month"}
        c = find(now, fetch, b); _keep(b)
        if not c: return {"why": "no maker that is new, fits the job and stands inside the price rule"}
        job, row, mid = c["job"], c["row"], c["row"]["model"]; ok, why = may_start("short_" + job, now)
        if ok: ok, why = G.extras_allowed(min(worst_inr(job, c["usd"], row["bound"]), S("BAKEOFF_CAP_INR", float)))
        if ok: ok, why = SL.door("pic_plain")
        if not ok: log(f"better tools: {mid} waits for its test: {why}"); return {"why": why}
        b["paid"].append(now.date().isoformat()); b["seen"][mid] = [now.date().isoformat(), "its test was cut off"]; _keep(b); slog["tested_week"] = slog["week"]; STW._scout_log_save(slog)      # on record BEFORE it is paid
        ep = f"BKA{now:%Y%m%d%H%M}"; MK.learn(mid, row); void = False
        try:
            with cost_mark(MARK): r = test(job, row, c["now"], ep)
        except Void as e: r, void = {"ok": False, "why": str(e)[:200]}, True
        if void: b["seen"].pop(mid)
        elif not r["ok"]: b["seen"][mid][1] = r["why"][:160]
        _keep(b); store().append("Bakeoff", [{"ts": iso(now), "models": f"{MK.JOBS[job]}: {mid} beside {c['now']}: {'no verdict' if void else 'taken' if r['ok'] else 'not taken'} - {r['why']}"[:400], "card": ""}])
        log(f"better tools: {mid} tested beside {c['now']} for {MK.JOBS[job]}: {r['why']}", "INFO", ep)
        if r["ok"]: take(job, row, c["now"], r["why"], now)
        else: MK.forget(mid)
        return {"job": job, "taken": mid if r["ok"] else "", "why": r["why"], "void": void}
    except Exception as e: log(f"better tools: the week's look was not finished ({scrub(e)[:140]}) - every maker stays", "WARN"); return {"why": scrub(e)[:140]}
