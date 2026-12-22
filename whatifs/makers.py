"""The makers of a form-D Short that give way: one its seller no longer has is replaced by the next fitting maker of the same job. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, re
from whatifs.core import FAKE, S, env, log, now_utc, scrub, set_setting
from whatifs import samplekinds as SK

ROLE = "pic_role"           # no row of the sellers' table: Google's picture model of role gem_image (tab Models), which the pipeline tests and renews by itself - it takes the figure's sheet too
JOBS = {"figure": "the pictures with the man in them", "plain": "the pictures without him", "clip": "the moving clips"}
BOOK = {"short_figure": "figure", "short_plain": "plain", "short_clip": "clip"}      # the same jobs in the one book of changes (whatifs/changes.py, tab Model_Changes)
ORDER = {"figure": ("pic_google", ROLE), "plain": ("pic_plain", "pic_google", ROLE)}      # who may do the job, in order; the clips: every clip kind, the cheapest a second first
CLIP_LEAST_S = 3            # a stand-in's clip is never shorter than this
TIMES = 2                   # a model that went this often is not taken back: no see-saw between two makers


FOUND = {}                  # TOOLS 4: {kind: its job} of the makers this process knows from cell MAKERS_FOUND (or tests now) - never a stand-in for another
TYPED = {"figure": "pic_google", "plain": "pic_plain", "clip": "clip_heygen_768_5s"}      # ... and who makes the pieces when such a maker's row is lost

def on(): return S("MAKER_NEXT_ON", bool)

def found_rows():
    """{kind: its row} of cell MAKERS_FOUND: the makers the pipeline found, tested and took by itself (whatifs/bettertools.py); {} when it is empty or unreadable."""
    try: d = json.loads(str(S("MAKERS_FOUND") or "").strip() or "{}")
    except ValueError: return {}
    return d if isinstance(d, dict) else {}

def learn(kind, row=None):
    """A found maker stands in the sellers' table of this process: True, or False when nobody knows it."""
    row = row or found_rows().get(kind)
    if kind in SK.KINDS or not isinstance(row, dict): return kind in SK.KINDS
    try: SK.add(kind, row)
    except Exception as x: log(f"makers: the row of {kind} could not be read ({scrub(x)[:100]})", "WARN"); return False
    if row["job"] == "clip":
        from whatifs import sellers as SL
        SL.SECONDS[kind] = row["secs"]
    FOUND[kind] = row["job"]; return True

def forget(kind):
    """A maker that lost its test leaves the table again; a typed one never does."""
    from whatifs import sellers as SL
    if FOUND.pop(kind, None):
        for d in (SK.KINDS, SK.BODY, SK.FIXED_USD, SL.SECONDS): d.pop(kind, None)

def marks():
    """{model id: {on, why, n, told, back}} of cell MAKERS_GONE; {} when it is empty or unreadable (every maker then stands)."""
    try: d = json.loads(str(S("MAKERS_GONE") or "").strip() or "{}")
    except ValueError: return {}
    return d if isinstance(d, dict) else {}

def model_of(kind):
    if kind == ROLE:
        from whatifs import models as M
        try: return str(M.model("gem_image") or "")
        except Exception: return ""
    return SK.KINDS.get(kind, {}).get("model", "")

def bound(kind):
    """USD one piece of this maker is counted at before it is bought."""
    return S("PRICE_GEM_IMAGE_USD", float) if kind == ROLE else float(SK.KINDS[kind]["bound"]) * max(1.0, times(kind))      # FOREVER 6: a dearer price of the seller's list counts at once; a cheaper one never lowers a door

def is_gone(kind):
    m = model_of(kind); e = marks().get(m)
    return not m or bool(e and not e.get("back"))

def next_kind(job, kind, need=0.0):
    """The next maker that can do this job and is not gone, or None. A clip: one that takes the start picture, gives at least `need` seconds (never under
    CLIP_LEAST_S), the cheapest a second first."""
    if job == "clip":
        from whatifs import sellers as SL
        order = sorted((k for k in SL.SECONDS if k not in FOUND and SK.KINDS[k]["start"] and SL.SECONDS[k] >= max(float(need), CLIP_LEAST_S) - 0.05), key=lambda k: bound(k) / SL.SECONDS[k])
    else: order = ORDER[job]
    return next((k for k in order if k != kind and not is_gone(k)), None)

def use(job, kind):
    """The maker that does the job now: `kind`, or - when its seller no longer has it - the next one. A cell's odd value is handed back as it is; a found
    maker (a model's address, TOOLS 4) whose row is lost gives the work back to the typed one: a Short never stops for it."""
    if "/" in str(kind) and not learn(kind): kind = TYPED[job]
    if not on() or kind not in SK.KINDS or not is_gone(kind): return kind
    return next_kind(job, kind) or kind

def used():
    """[(job, maker)] of a form-D Short as the cells and the marks stand now."""
    from whatifs import looks as LK
    return [("figure", LK.figure_kind()), ("plain", LK.plain_kind()), ("clip", LK.clip_kind())]

def none_left():
    """'' or why no Short can be made: a job whose maker is gone and that has no other."""
    if not on(): return ""
    j = next((j for j, k in used() if (k in SK.KINDS or k == ROLE) and is_gone(k)), None)
    return f"no maker of {JOBS[j]} is left at the sellers" if j else ""

SHAPE = re.compile(r"holds no file|unreadable|no job address")      # TOOLS 3: a seller took the order and its answer cannot be used; a slow or broken moment has other words
STRIKES = 2                 # so many such answers in a row and the next maker takes the work

def _answered(kind, why=""):
    """TOOLS 3: a maker whose answers changed their shape is paid and gives nothing: counted a model (cell MAKER_STRIKES), a good answer counts from zero again.
    At STRIKES in a row it is marked as gone. Never raises."""
    try:
        m = model_of(kind); d = json.loads(str(S("MAKER_STRIKES") or "").strip() or "{}"); n = int(d.get(m) or 0)
        if not why and not n: return
        if why: d[m] = n + 1
        else: d.pop(m, None)
        if why and n + 1 >= STRIKES: d.pop(m, None); gone(kind, f"its answers changed: {STRIKES} orders in a row came back without a usable file")
        set_setting("MAKER_STRIKES", json.dumps(d) if d else "")
    except Exception as x: log(f"makers: the answer of {kind} was not counted ({scrub(x)[:100]})", "WARN")

def gone(kind, why, now=None, until=None):
    """This maker's model is gone (or goes on `until`): written once in MAKERS_GONE - every estimate, the plan and the next buy then take the next maker -
    and he is told ONCE a model, only when a Short really used it. Never raises."""
    try:
        m = model_of(kind); d = marks(); e = d.get(m) or {}
        if not on() or not m or (e and not e.get("back")): return False
        hit = [(j, k) for j, k in used() if model_of(k) == m]
        e = {"on": (now or now_utc()).strftime("%Y-%m-%d"), "why": scrub(str(why))[:160], "n": int(e.get("n") or 0) + 1, "told": bool(e.get("told"))}
        d[m] = e; set_setting("MAKERS_GONE", json.dumps(d)); log(f"makers: {m} is gone ({why}) - the next fitting maker takes its work", "WARN")
        for role, job in BOOK.items():                                # the join of 23 Dec 2026: a line of the one book - the Shorts after it are read against those before, and no other change is blamed for them
            n = next((use(j, k) for j, k in hit if j == job), kind)
            if model_of(n) != m: _book(lambda CH: CH.note(role, m, model_of(n), f"its seller no longer has it ({e['why']})", "switch", "", now or now_utc()))
        if hit and not e["told"]:
            _tell(m, hit, until, str(why)); e["told"] = True; set_setting("MAKERS_GONE", json.dumps(d))
        return True
    except Exception as x: log(f"makers: {kind} could not be marked as gone ({scrub(x)[:100]})", "WARN"); return False

def _book(fn):
    from whatifs import changes as CH
    try: fn(CH)
    except Exception as x: log(f"makers: the book of changes was not written ({scrub(x)[:100]})", "WARN")

def _tell(m, hit, until, why=""):
    from whatifs import notify as NT
    u = S("USD_INR", float); new = [(j, k, use(j, k)) for j, k in hit]; lost = [j for j, _k, n in new if is_gone(n)]
    head = f"The seller of {' and '.join(JOBS[j] for j, _k, _n in new)} of your Shorts " + (f"stops the maker in use ({m}) after {until.day} {until:%b %Y}." if until else f"no longer has the maker in use ({m})." if "answers changed" not in why else f"changed how it answers ({m}): {STRIKES} orders in a row brought no usable file.")
    if lost:
        NT.send("model_plan", f"{head} Open Claude, paste this message and ask it to add a maker of {' and '.join(JOBS[j] for j in lost)}. No other maker fits, so no new Short can be made until then.",
                [("OK", "OK")], tier="now", default="no new Short is made and nothing is paid until another maker is built in", expires_h=24 * 30, dedupe_key=f"maker|{m}")
        return
    says = "; ".join(f"{JOBS[j]}: {model_of(n)}, about Rs {bound(n) * u:.2f} each (before: Rs {bound(k) * u:.2f})" for j, k, n in new)
    NT.send("model_switch", f"{head} Another maker takes over by itself - {says}. The checks and the month's money limit stay as they are. Nothing for you to do.",
            [("OK", "OK")], tier="week", default="the new maker stays", expires_h=24 * 6, dedupe_key=f"maker|{m}")


# ------------------------------------------------------------------ is it still there? free to ask
def _google(mid):
    """Google's own list: True / False (it answers 404) / None (not read)."""
    import requests
    key = env("GEMINI_KEY")
    if not key: return None
    r = requests.get(f"{SK.GEM_MODELS}/{mid}", headers={"x-goog-api-key": key}, timeout=(10, 30))
    return True if r.status_code == 200 else False if r.status_code == 404 else None

def _page(mid):
    """fal's own page of the model: True / False (404, 410 or 'This endpoint is deprecated') / None (not read)."""
    from whatifs import steward as STW
    try: st = STW.parse_page(STW._fetch(f"https://fal.ai/models/{mid}"), mid)["status"]
    except Exception as x: return False if getattr(getattr(x, "response", None), "status_code", 0) in (404, 410) else None
    return False if st == "dead" else None if st == "unread" else True

def there(kind):
    """True / False / None = not known. Gone only when BOTH fal's listing and the model's own page say so (Google: its list answers 404): one missing
    line or an unread page never moves a maker."""
    if FAKE: return True
    try:
        m = model_of(kind)
        if kind == ROLE or SK.KINDS[kind]["provider"] == "google": return _google(m)
        from whatifs import scout as SC
        if (SC.fal_status([m]) or {}).get(m) == "active": return True
        return False if _page(m) is False else None
    except Exception as x: log(f"makers: {kind} was not looked up ({scrub(x)[:100]}) - it stands", "WARN"); return None

def look(now=None):
    """Asked before a form-D Short pays its script and its voice, and every week by the Steward: a maker in use that is gone gives way now. Free. Never raises."""
    moved = []
    if not on(): return moved
    try:
        for _ in range(len(SK.KINDS)):
            bad = next((k for _j, k in used() if (k in SK.KINDS or k == ROLE) and not is_gone(k) and there(k) is False), None)
            if not bad: break
            if not gone(bad, "its seller does not show it any more", now): break
            moved.append(bad)
    except Exception as x: log(f"makers: the look before the Short was not finished ({scrub(x)[:100]})", "WARN")
    return moved

def watch_ids():
    """The fal models whose pages the Steward reads every week for the Shorts: those in use and those marked as gone."""
    if not on(): return set()
    now = {model_of(k) for _j, k in used()} | set(marks())
    return now & {v["model"] for v in SK.KINDS.values() if v["provider"] == "fal"}

def weekly(seen, now=None):
    """The Steward's weekly look (steward.watch), `seen` = its reading of every page: a maker in use that is retired, or goes within MODEL_SWITCH_LEAD_DAYS, gives
    way before its last day; one that is back, and went only once, gets its job back."""
    if not on(): return
    now = now or now_utc()
    for _j, k in used():
        i = (seen or {}).get(model_of(k)) or {}; r = i.get("retire_on"); day = dt.date.fromisoformat(r) if r else None
        if i.get("status") == "dead": gone(k, "its page says it is retired", now)
        elif day and day >= now.date() and (day - now.date()).days <= S("MODEL_SWITCH_LEAD_DAYS", int): gone(k, f"it is retired on {r}", now, until=day)
    d = marks(); kinds = {v["model"]: k for k, v in SK.KINDS.items()}; was = {j: model_of(k) for j, k in used()}
    for m, e in d.items():
        i = (seen or {}).get(m)
        if e.get("back") or int(e.get("n") or 0) >= TIMES or m not in kinds or (i is not None and (i.get("status") != "ok" or i.get("retire_on"))): continue
        if there(kinds[m]) is True: e["back"] = now.strftime("%Y-%m-%d"); log(f"makers: {m} is there again - it takes its work back", "WARN")
    if d != marks(): set_setting("MAKERS_GONE", json.dumps(d))
    for role, job in BOOK.items():
        if model_of(dict(used())[job]) != was[job]: _book(lambda CH: CH.went_back(role, was[job], now))      # its stand-in's line of the book is over
    look(now); prices(now)


# ------------------------------------------------------------------ FOREVER 6: what they cost, read weekly from fal's price list
MOVE = 0.10                     # a price counts as moved from here on
ODD = 3.0                       # a price more than so many times up or down is no price move: the list counts something else

def _list():
    """{model: {base, unit, typed, x, on}} of cell MAKER_PRICES: the list's figure when the typed price was first compared, and x = how many times it the seller asks now."""
    try: d = json.loads(str(S("MAKER_PRICES") or "").strip() or "{}")
    except ValueError: return {}
    return d if isinstance(d, dict) else {}

def times(kind):
    """How many times its typed price a maker costs now (1.0 = as typed). The list's own figure is a base price, wrong for our setting (PLATFORM_FACTS): only its MOVE is used."""
    if kind not in SK.KINDS or not S("MAKER_PRICES_ON", bool): return 1.0
    e = _list().get(SK.KINDS[kind]["model"]) or {}
    try: return float(e.get("x") or 1.0) if float(e.get("typed") or 0) == float(SK.KINDS[kind]["bound"]) else 1.0
    except (TypeError, ValueError): return 1.0

def page_price(kind, x, day):
    """TOOLS 5: the maker's own page asks `x` times the typed price: counted from `day` as a move of the weekly list is; the list's own figure of today becomes the
    one that stands for it (base = None: the next weekly reading writes it), so the rise is never taken back by the list."""
    d = _list(); m = SK.KINDS[kind]["model"]; d[m] = {"base": None, "unit": (d.get(m) or {}).get("unit") or "", "typed": float(SK.KINDS[kind]["bound"]), "x": round(float(x), 4), "on": day.isoformat()}
    set_setting("MAKER_PRICES", json.dumps(d))

def prices(now=None):
    """Weekly, free: fal's price list for the makers of the Shorts in use and their voice (Google has no such list). The first reading is the base; a move of
    MOVE or more goes into every estimate, the plan and - when dearer - the doors and the books, and he is told once a move. Another unit or a price more
    than ODD times away is not followed: said once. Returns the models whose price was followed. Never raises."""
    if not S("MAKER_PRICES_ON", bool): return []
    moved = []
    try:
        from whatifs import eleven as EL, looks as LK, scout as SC, shorts2 as SH
        now = now or now_utc(); day = now.strftime("%Y-%m-%d"); who = {}
        for j, k in used():
            if k in SK.KINDS and SK.KINDS[k]["provider"] == "fal": who.setdefault(model_of(k), (k, JOBS[j]))
        v = LK.VOICE_KINDS.get(LK.voice_pick()[0])
        if v and v[0] == "eleven": who[EL.model_id(v[1])] = ("", "the voice")
        got = SC.fal_prices(sorted(who)) or {}; d = _list()
        for m, (k, job) in who.items():
            p = got.get(m) or {}; new, unit = p.get("unit_price"), str(p.get("unit") or "")
            if isinstance(new, bool) or not isinstance(new, (int, float)) or new <= 0: continue
            typed = float(SK.KINDS[k]["bound"]) if k else EL.usd_1k(m); e = d.get(m)
            if not e or float(e.get("typed") or 0) != typed: d[m] = {"base": new, "unit": unit, "typed": typed, "x": 1.0, "on": day}; continue
            if e.get("base") is None: e.update(base=new / float(e.get("x") or 1.0), unit=unit); continue      # TOOLS 5: the page said the price first
            r, x = new / float(e["base"]), float(e.get("x") or 1.0)
            if unit != e.get("unit") or not 1 / ODD <= r <= ODD:
                if e.get("odd") != [new, unit]: e["odd"] = [new, unit]; _tell_odd(m, job)
                continue
            if abs(r / x - 1) < MOVE - 1e-9: continue
            was = SH.est_inr("D")
            if k: e.update(x=round(r, 4), on=day)
            else:
                cell = "PRICE_ELEVEN_TURBO_USD_1K" if "turbo" in m else "PRICE_ELEVEN_V4_USD_1K"; to = f"{typed * r:.4g}"
                set_setting(cell, to); d[m] = {"base": new, "unit": unit, "typed": float(to), "x": 1.0, "on": day}
            set_setting("MAKER_PRICES", json.dumps(d)); moved.append(m); _tell_price(m, job, r / x, was, SH.est_inr("D"), day)
        if d != _list(): set_setting("MAKER_PRICES", json.dumps(d))
    except Exception as x: log(f"makers: fal's price list was not read ({scrub(x)[:100]}) - the prices stay as they are", "WARN")
    return moved

def _tell_price(m, job, r, was, now_, day):
    from whatifs import notify as NT
    pct = f"{abs(r - 1) * 100:.0f}% {'more' if r > 1 else 'less'}"
    NT.send("scout_price", f"The seller of {job} of your Shorts now asks {pct}. The month's plan counts with it from today: a Short costs about Rs {now_:.0f} instead of Rs {was:.0f}. "
            "The month's money limit stays as it is. Nothing for you to do.", [("OK", "OK")], tier="week", default="the plan uses the new price", expires_h=24 * 6, dedupe_key=f"price|{m}|{day}")

def _tell_odd(m, job):
    from whatifs import notify as NT
    log(f"makers: the price list's figure for {m} cannot be compared with the one before - not followed", "WARN")
    NT.send("scout_price", f"The seller of {job} of your Shorts changed how it lists the price ({m}), so the new price could not be read. "
            "Open Claude, paste this message and ask it to read the seller's price page and to mend the price. The plan keeps the old price.", [("OK", "OK")], tier="week", default="the plan keeps the old price", expires_h=24 * 6, dedupe_key=f"price|{m}|odd")


# ------------------------------------------------------------------ the buy
def _money(kind, was):
    """(ok, why) before a stand-in is asked: its seller's own door; and, dearer than the one before, the month's room at its own price."""
    from whatifs import sellers as SL, shorts2 as SH
    ok, why = SL.door("pic_google" if kind == ROLE else kind)
    return SH._budget_ok(bound(kind) * S("USD_INR", float)) if ok and bound(kind) > bound(was) else (ok, why)

def buy(job, kind, text, ep, path, start=None, sheet=None, seed=None, need=0.0):
    """One picture or clip of a form-D Short from `kind`; when its seller answers that the model is gone (nothing was billed), from the next fitting maker -
    each through the money door, each booked at its own price. No other refusal, and no answer that may have been billed, ever starts a second buy."""
    from whatifs import sellers as SL
    while True:
        try:
            if kind == ROLE:
                from whatifs import anim as AN
                ok, why = SL.door("pic_google")
                if not ok: raise RuntimeError(why)
                return AN.gemini_image(text, [sheet] if sheet else [], path, ep, "9:16"), kind
            SL.buy(kind, text, ep, path, refs=[sheet] if sheet and int(SK.KINDS[kind].get("max_refs") or 0) > 0 else (), seed=seed, **({"start": start} if start is not None else {})); _answered(kind); return path, kind
        except SL.Gone as x:
            if not on(): raise
            gone(kind, str(x)); nxt = next_kind(job, kind, need)
            if not nxt: raise
            ok, why = _money(nxt, kind)
            if not ok: log(f"makers: {nxt} is not asked in place of {kind} ({why})", "WARN", ep); raise
            kind = nxt
        except SL.Unsettled as x:
            if SK.GONE in str(x): gone(kind, str(x))      # it may be billed: never bought twice - the next Short goes to the next maker
            elif SHAPE.search(str(x)): _answered(kind, str(x))
            raise
