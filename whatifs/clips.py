"""The clip market (D6): the clip models as the provider's own pages state them, the rule that picks the best-ranked model the month's plan can pay, the request built from a model's row, and clips bought and priced by the second. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, math
from whatifs.core import S, log, set_setting, iso, now_utc, DEFAULTS, scrub

SCENE_S = 5                         # the seconds of one animated scene of a long video
LONGEST_S = 10                      # the longest shot ONE clip is asked to cover (the ranking tests every model at 10 seconds; a model's own limit may be lower)
OLD_CLIP_S = 5.0                    # with the clip market off: every clip is this long ...
OLD_STRETCH = 1.3                   # ... and may be played this much slower to cover its shot
SHAPES_OK = ("follows", "inferred")  # where a clip's shape comes from: the page says it follows the start picture / not stated and measured on every clip
STALE_PCT = 0.10                    # the listing's base price moved by more than this: the model's page must be read again
SHAPE_TOL = 0.12                    # how far a clip's shape (width / height) may be from its start picture's before it counts as another shape
LICENSED = "commercial"             # the only licence word of a provider's listing under which a clip is ever bought (v12 V2d-b: one model in use was "research")
ROLE_CELL = {"hero": "FAL_HERO_MODEL", "living": "FAL_LIVING_MODEL", "restyle": "FAL_RESTYLE_MODEL"}      # the two things a clip model is bought for, and the cell that names the model of each

def on(): return S("CLIP_VALUE_ON", bool)

def _rows(text):
    try: rows = json.loads(text or "[]")
    except Exception: return None
    return [r for r in rows if isinstance(r, dict) and str(r.get("id") or "").strip()] if isinstance(rows, list) else None

def table():
    """The clip models, one row each (cell CLIP_MODELS). An unreadable cell falls back to the built-in rows and says so."""
    rows = _rows(S("CLIP_MODELS"))
    if rows is None:
        log("CLIP_MODELS is not a readable table: the built-in rows are used", "WARN"); rows = _rows(DEFAULTS["CLIP_MODELS"][0]) or []
    return rows

TRIAL = {}                          # PATCH1 C3 (SG-MED5): {id: row} of a candidate DURING its paid test only (steward.test_candidates puts it here and takes it out)

def row(mid=None, rows=None):
    mid = str(mid or S("FAL_HERO_MODEL") or "").strip()
    r = next((r for r in (table() if rows is None else rows) if r.get("id") == mid), None)
    return TRIAL.get(mid) if r is None and rows is None else r

def add_row(r):
    """v12 MS1: a scouted model that won its paid test joins the table when its id is absent (False when it is already there), so the weekly refresh keeps its licence,
    schema and price honest."""
    rows = table()
    if any(x.get("id") == r.get("id") for x in rows): return False
    set_setting("CLIP_MODELS", json.dumps(rows + [dict(r)])); return True

def hero():
    """The row of the hero clip model while the clip market is on; None = the older way (a flat price for a 5-second clip)."""
    r = row() if on() else None
    return r if r is not None and usd_s(r) is not None else None

def ladder():
    """Is the motion ladder on (v12 V2d-b)? It needs the clip market: a living clip is bought from a row of the table or not at all."""
    return on() and S("MOTION_LADDER_ON", bool)

def living():
    """The row a still is BROUGHT TO LIFE with while the motion ladder is on: the model the cell FAL_LIVING_MODEL names when its row can be bought
    (a price, a commercial licence, alive) - else the hero's row: a living clip never comes from a model outside the table. None = the older way."""
    if not ladder(): return None
    r = row(S("FAL_LIVING_MODEL"))
    return r if r is not None and not issues(r) else hero()

def usd_s(r):
    """USD for one second of this model at the size its row buys; None when the row does not say."""
    try: return float((r.get("usd_s") or {})[str(r.get("res") if r.get("res") is not None else "-")])
    except (KeyError, TypeError, ValueError): return None

def secs(r, want):
    """The whole seconds to BUY for a shot of `want` seconds: rounded up, never under the model's shortest clip, never over its longest."""
    lo = int(r.get("min_s") or SCENE_S); hi = max(lo, int(r.get("max_s") or lo))
    return int(min(max(math.ceil(float(want) - 1e-6), lo), hi))

def usd(r, seconds): return round(usd_s(r) * secs(r, seconds), 6)

def longest(r=None):
    """The longest shot one clip covers: with the clip market on, the model's longest clip and at most LONGEST_S; else a 5-second clip played 30% slower."""
    r = hero() if r is None else r
    return float(min(LONGEST_S, int(r.get("max_s") or SCENE_S))) if r else OLD_CLIP_S * OLD_STRETCH

def buy(seconds=None):
    """(row, seconds bought, USD) for ONE hero clip that must cover `seconds` (None = a scene of a long video)."""
    r = hero(); want = SCENE_S if seconds is None else seconds
    if r: n = secs(r, want); return r, n, round(usd_s(r) * n, 6)
    return None, int(OLD_CLIP_S), S("PRICE_KLING_USD", float)

def hero_usd_s():
    """USD for one second of the hero clip model as the estimates count it."""
    r = hero()
    return usd_s(r) if r else S("PRICE_KLING_USD", float) / OLD_CLIP_S

def paid_s(per_shot, shots=1):
    """The seconds PAID for `shots` hero clips that each cover `per_shot` seconds."""
    r = hero()
    return shots * (secs(r, per_shot) if r else int(OLD_CLIP_S))

def args(r, image_url, prompt, seconds):
    """The request body of one clip, built from the model's row and nothing else: the prompt, the start picture in the field the row names, the
    seconds as the row's kind of value, the size where the model has a size field, and the row's own extra fields. Pure."""
    n = secs(r, seconds)
    body = {"prompt": prompt, str(r.get("start") or "image_url"): image_url}
    if str(r.get("dur") or "int") != "none": body["duration"] = str(n) if str(r.get("dur") or "int") == "str" else n      # v12 DRAWN-b (3.5): a restyle row has no duration field (its clip is as long as its input)
    if r.get("res_field") and r.get("res") not in (None, "", "-"): body[str(r["res_field"])] = r["res"]
    body.update(r.get("extra") or {})
    return body

def refused(r, body):
    """JOB 24 part C: what fal's 422 would say about this request body for the model of row `r` ("" = taken): a length outside the row's shortest
    and longest clip (min_s, max_s, read on the model's own page), or a size the row's page does not list (the keys of usd_s). Pure; it reads the
    body as sent, never `secs`. The offline stand-in (media.animate) raises it before any row is written (fal bills no refused request)."""
    det = []
    if "duration" in body:
        lo = int(r.get("min_s") or SCENE_S); hi = max(lo, int(r.get("max_s") or lo)); d = body.get("duration")
        try: v = float(d)
        except (TypeError, ValueError): v = None
        if v is None or v != int(v): det.append(("int_parsing", "duration", f"Input should be a valid integer, got {d!r}"))
        elif v < lo: det.append(("greater_than_equal", "duration", f"Input should be greater than or equal to {lo}"))
        elif v > hi: det.append(("less_than_equal", "duration", f"Input should be less than or equal to {hi}"))
    f = str(r.get("res_field") or "")
    if f and f in body and str(body[f]) not in {str(k) for k in (r.get("usd_s") or {})}:
        det.append(("enum", f, f"Input should be one of {sorted(str(k) for k in (r.get('usd_s') or {}))}"))
    if not det: return ""
    return "fal result 422: " + json.dumps({"detail": [{"type": t, "loc": ["body", loc], "msg": m, "input": body.get(loc)} for t, loc, m in det]})

# ------------------------------------------------------------------ the rule
def issues(r, dead=(), role="hero"):
    """Why this row cannot be the hero ([] = it can): it takes a start picture, gives an upright clip for an upright picture, has a price at the size
    it buys, is long enough for a scene, is listed and alive. v12 DRAWN-b (3.5, F-13): role "restyle" asks a video start ('video_url') and no
    minimum length, and refuses a row whose listed price moved (stale); every other role refuses a video-start row."""
    p = []
    st_ = str(r.get("start") or "").strip()
    if role == "restyle":
        if st_ != "video_url": p.append("a restyle row takes the cutaway in its field 'video_url'")
        if r.get("stale"): p.append("its listed price moved: its page must be read again")
    elif not st_: p.append("no field for a start picture")
    elif st_ == "video_url": p.append("a video-start row restyles a video: it never makes a clip from a picture")
    if str(r.get("shape") or "") not in SHAPES_OK: p.append("nothing says its clip takes the shape of the start picture")
    if usd_s(r) is None or usd_s(r) <= 0: p.append("no price at the size it would be bought in")
    if str(r.get("lic") or "").strip().lower() != LICENSED: p.append(f"its licence is '{r.get('lic') or 'not stated'}', not {LICENSED}")
    if role != "restyle" and int(r.get("max_s") or 0) < SCENE_S: p.append(f"its longest clip is under {SCENE_S} seconds")
    if str(r.get("status") or "active") != "active": p.append(f"fal lists it as {r.get('status')}")
    if r.get("schema"): p.append(f"its inputs changed: {r.get('schema')}")
    if r.get("id") in set(dead): p.append("it is failing or retired")
    return p

def pick(rows, line, floor=None, dead=()):
    """THE RULE (pure). Among the rows that can be the hero and have a rank: those that cost at most `line` USD a second (what the month's plan can
    pay) - the highest rank wins; rows whose error bands overlap the best one's are tied, and among the tied the cheaper wins. A row ranked under
    `floor` (the lower end of the band of the model in use) is never picked. When nothing is under the line the plan does not fit: the cheapest
    ranked row is taken and `fits` is False - quality is kept. The tools join part B (h2): a tool's price is never the reason - the line is priced
    after what yields (governor.yields: the new tools, never a video, a Short or a hero second); False means the month's limit is short of the plan
    itself, and the budget card's figure (governor.budget_figure) pays it. Returns {row, fits, why, tied, under} or None."""
    ok = [r for r in rows if not issues(r, dead) and r.get("elo") is not None and (floor is None or float(r["elo"]) >= float(floor))]
    if not ok: return None
    under = [r for r in ok if usd_s(r) <= float(line) + 1e-9]
    pool = under or [min(ok, key=lambda r: (usd_s(r), -float(r["elo"])))]
    best = max(pool, key=lambda r: float(r["elo"]))
    tied = [r for r in pool if float(r["elo"]) + float(r.get("ci") or 0) >= float(best["elo"]) - float(best.get("ci") or 0)]
    win = min(tied, key=lambda r: (usd_s(r), -float(r["elo"])))
    why = (f"{win.get('name') or win['id']}: {float(win['elo']):.0f} points on the ranking at USD {usd_s(win):g} a second"
           + (f"; tied by their error bands with {', '.join(str(t.get('name') or t['id']) for t in tied if t is not win)} and cheaper" if len(tied) > 1 else "")
           + (f"; the plan can pay up to USD {float(line):.3f} a second" if under else f"; NO ranked model costs at most USD {float(line):.3f} a second - the month's plan does not fit: its limit is short of the plan itself, after the month's reserve and the fewest moving seconds a Short may have"))
    return {"row": win, "fits": bool(under), "why": why, "tied": [t["id"] for t in tied], "under": [u["id"] for u in under]}

def floor_of(mid, rows=None):
    """The lower end of the error band of the model in use (None when it has no rank: then every ranked model is at least as good as what is known)."""
    r = row(mid, rows)
    return None if not r or r.get("elo") is None else float(r["elo"]) - float(r.get("ci") or 0)

def choice(dead=(), rows=None, role="hero"):
    """The pick as of now: the table, the line of the month's plan, the Steward's record of failing models. A model that is dead sets no floor.
    role "living" (v12 V2d-b) = the model a still is brought to life with: the SAME rule at the same line, its floor the living model in use."""
    from whatifs import steward as STW, governor as G
    rows = table() if rows is None else rows; cur = str(S(ROLE_CELL[role]) or "")
    gone = set(dead) | {r["id"] for r in rows if not STW.usable(r["id"])}
    return pick(rows, G.line_usd_s(), None if cur in gone else floor_of(cur, rows), gone)

# ------------------------------------------------------------------ v12 DRAWN-b (3.5): the restyle trial arm - a row of the market behind four locks
def restyle_table():
    """The restyle rows (cell RESTYLE_MODELS, the clip market's own row format); the built-in rows when the cell cannot be read."""
    rows = _rows(S("RESTYLE_MODELS")); return rows if rows is not None else (_rows(DEFAULTS["RESTYLE_MODELS"][0]) or [])

def restyle(within_line=True):
    """The row a code-made cutaway is RESTYLED with - None unless the owner's switch RESTYLE_ON is TRUE, RESTYLE_SHARE_PCT is above 0 and the row
    FAL_RESTYLE_MODEL names can be bought (a video start, a price, a commercial licence, listed and alive) at or under the month's line: paid from
    the motion money or not at all. within_line=False is the estimate's own call (the line is computed FROM the estimate)."""
    if not S("RESTYLE_ON", bool) or S("RESTYLE_SHARE_PCT", int) <= 0: return None
    rid = str(S("FAL_RESTYLE_MODEL") or "").strip(); r = row(rid, restyle_table()) if rid else None
    if r is None or issues(r, role="restyle"): return None
    if not within_line: return r
    from whatifs import governor as G
    return r if usd_s(r) <= G.line_usd_s() + 1e-9 else None

def restyle_preflight():
    """(ok, words): where the restyle trial stands - off, no row, a row that cannot be bought (a licence, a moved price), above the month's line,
    or buyable at its price and share. Pre-flight shows it as a warning row, never a block."""
    if not S("RESTYLE_ON", bool): return True, "the restyle trial is built and off (RESTYLE_ON is the owner's switch)"
    from whatifs import governor as G
    rid = str(S("FAL_RESTYLE_MODEL") or "").strip(); r = row(rid, restyle_table()) if rid else None
    if r is None: return False, f"{rid or 'no model'} has no row in RESTYLE_MODELS: nothing is restyled"
    bad = issues(r, role="restyle")
    if bad: return False, f"{rid}: " + "; ".join(bad)
    line = G.line_usd_s()
    if usd_s(r) > line + 1e-9: return False, f"{rid} costs USD {usd_s(r):g} a second, above the month's line USD {line:.3f}: nothing is restyled"
    return True, f"{rid} can be bought at USD {usd_s(r):g} a second (share {S('RESTYLE_SHARE_PCT', int)}%)"

# ------------------------------------------------------------------ the live listing: what a program CAN read
def _props(doc):
    """The input fields of a model from its OpenAPI document ({} when none is found)."""
    sch = ((doc or {}).get("components") or {}).get("schemas") or {}
    for want_input in (True, False):
        for name, s in sch.items():
            p = s.get("properties") if isinstance(s, dict) else None
            if isinstance(p, dict) and "prompt" in p and (not want_input or str(name).lower().endswith("input")): return p
    return {}

def schema_issues(r, props):
    """(problems, updates): does the model's live schema still take what its row says? A clip length the schema states wins over the row's."""
    p = []; upd = {}
    if not props: return ["no input schema on the listing"], upd
    if str(r.get("start") or "") not in props: p.append(f"no field '{r.get('start')}' for the start picture")
    d = props.get("duration") or {}
    for key, name in (("minimum", "min_s"), ("maximum", "max_s")):
        if isinstance(d.get(key), (int, float)) and int(d[key]) != int(r.get(name) or 0): upd[name] = int(d[key])
    if r.get("res_field"):
        enum = (props.get(str(r["res_field"])) or {}).get("enum")
        if str(r["res_field"]) not in props: p.append(f"no field '{r['res_field']}' for the size")
        elif enum and r.get("res") not in enum: p.append(f"size {r.get('res')} is not offered (it offers {', '.join(map(str, enum))})")
    return p, upd

def refresh(rows=None, save=True):
    """The table against fal's live listing (free; no model is called): is each model still listed and active, does its schema still take the
    start picture, the size and the clip lengths its row says, did the listing's BASE price move (then the row is marked stale: its page must be
    read again - the base price itself is never used, it is wrong for our setting), and - where the ranking's key exists - its newest rank. Returns the rows."""
    from whatifs import scout as SC
    rows = [dict(r) for r in (table() if rows is None else rows)]; before = json.dumps(rows, sort_keys=True); ids = [r["id"] for r in rows]; day = iso()[:10]
    def safe(fn, *a):
        try: return fn(*a)
        except Exception as e: log(f"clip market: {fn.__name__} not read ({scrub(e)[:100]})", "WARN"); return None
    status = safe(SC.fal_status, ids) or {}; prices = safe(SC.fal_prices, ids) or {}; ranks = safe(SC.aa_ranking) or {}; lics = safe(SC.fal_licence, ids) or {}
    for r in rows:
        if r["id"] in status: r["status"] = "active" if status[r["id"]] == "active" else str(status[r["id"]])
        if lics.get(r["id"]): r["lic"] = str(lics[r["id"]]).strip().lower()          # v12 V2d-b: the licence is read live - a model that turns to "research" is never bought again
        doc = safe(SC.fal_schema, r["id"])
        if doc is not None:
            bad, upd = schema_issues(r, _props(doc)); r.update(upd)
            if bad: r["schema"] = "; ".join(bad)[:200]
            else: r.pop("schema", None)
        p = prices.get(r["id"]) or {}
        if isinstance(p.get("unit_price"), (int, float)):
            seen = float(p["unit_price"])
            if r.get("base") is None: r["base"] = seen
            elif abs(seen - float(r["base"])) > STALE_PCT * max(float(r["base"]), 1e-9) and not r.get("stale"):
                r["stale"] = f"fal's listing moved its base price from {float(r['base']):g} to {seen:g} on {day}: read {r.get('page') or 'its page'} again"
        elo = ranks.get(str(r.get("name") or "").lower())
        if isinstance(elo, (int, float)) and float(elo) != float(r.get("elo") or 0): r.update(elo=float(elo), ranked=day)
    if save and json.dumps(rows, sort_keys=True) != before: set_setting("CLIP_MODELS", json.dumps(rows))
    return rows

def review(now=None):
    """Weekly, inside the tool scout: refresh the table, tell the owner ONCE about a row whose listing price moved, and make the pick again. A pick
    other than the model in use is switched by the Model Steward (tab Model_Changes, one message with 'Discuss'). Returns what it found."""
    if not on(): return {}
    from whatifs import steward as STW
    rows = refresh(); cur = str(S("FAL_HERO_MODEL") or ""); out = {"hero": cur, "stale": [r["id"] for r in rows if r.get("stale")]}
    rr = restyle_table()                                          # v12 DRAWN-b (3.5): the restyle row is read weekly from fal's listing like every row (status, licence, schema, a moved price)
    if rr:
        was = json.dumps(rr, sort_keys=True); nr = refresh(rows=rr, save=False)
        if json.dumps(nr, sort_keys=True) != was: set_setting("RESTYLE_MODELS", json.dumps(nr))
    for r in rows:
        if not r.get("stale"): continue
        try:
            from whatifs import notify as NT
            NT.send("clip_price", f"The price list of {r.get('name') or r['id']} changed ({r['stale']}). The estimates keep the price read on {r.get('read')} "
                    "until its page is read again; nothing was switched.", [("OK", "OK")], tier="week", default="ok", expires_h=24 * 6, dedupe_key=f"clipstale|{r['id']}|{r['stale'][:60]}")
        except Exception as e: log(f"clip market: the owner was not told about a moved price ({scrub(e)[:80]})", "WARN")
    p = choice(rows=rows)
    if not p: log("clip market: no model in the table can be the hero - the model in use stays", "WARN"); return dict(out, pick=None)
    out.update(pick=p["row"]["id"], fits=p["fits"], why=p["why"])
    five = usd(p["row"], SCENE_S)
    from whatifs import changes as CH
    waits = lambda role, mid: STW.usable(mid) and not CH.may_start(role, now)[0]      # SAFECHANGE: one change at a time; a dead or failing one is replaced at once
    if p["row"]["id"] != cur and not STW.won_paid_test(cur, rows) and waits("hero", cur): out["waits"] = p["row"]["id"]
    elif p["row"]["id"] != cur and not STW.won_paid_test(cur, rows): STW.switch("hero", {"id": p["row"]["id"], "usd": five}, "picked by value: " + p["why"], tier="week")
    elif p["row"]["id"] == cur and abs(S("PRICE_KLING_USD", float) - five) > 1e-9: set_setting("PRICE_KLING_USD", str(five))
    elif p["row"]["id"] != cur:                                    # CR-PKMS SF8: a paid test's winner holds its seat - its own price stays honest and the hold is said
        cr = row(cur, rows); cu = usd(cr, SCENE_S) if cr else None
        if cu is not None and abs(S("PRICE_KLING_USD", float) - cu) > 1e-9: set_setting("PRICE_KLING_USD", str(cu))
        log(f"clip market: the value pick {p['row']['id']} waits - {cur} holds its seat by a paid test (at most {STW.TEST_HOLD_DAYS} days)"); out["held"] = cur
    if ladder():                                                  # v12 V2d-b: the living tier is picked by the same rule (today the same model: nothing licensed is cheaper)
        pl = choice(rows=rows, role="living"); curl = str(S("FAL_LIVING_MODEL") or "")
        if pl:
            out.update(living=pl["row"]["id"]); fivel = usd(pl["row"], SCENE_S)
            if pl["row"]["id"] != curl and waits("living", curl): out["living_waits"] = pl["row"]["id"]
            elif pl["row"]["id"] != curl: STW.switch("living", {"id": pl["row"]["id"], "usd": fivel}, "picked by value: " + pl["why"], tier="week")
            elif abs(S("PRICE_LIVING_USD", float) - fivel) > 1e-9: set_setting("PRICE_LIVING_USD", str(fivel))
    return out

def preflight():
    """(ok, words) before a production job: the hero model has a row, fal lists it as active and its schema still takes what the row says."""
    if not on(): return True, "the clip market is off (CLIP_VALUE_ON)"
    from whatifs import scout as SC
    mid = str(S("FAL_HERO_MODEL") or ""); r = row(mid)
    if r is None: return False, f"{mid} has no row in CLIP_MODELS: its price per second and its inputs are not known"
    try:
        st = (SC.fal_status([mid]) or {}).get(mid, "missing")
        if st != "active": return False, f"fal lists {mid} as {st}"
        bad, _upd = schema_issues(r, _props(SC.fal_schema(mid)))
        if bad: return False, f"{mid}: " + "; ".join(bad)
    except Exception as e: return False, f"fal's listing was not read ({scrub(e)[:100]})"
    if ladder():                                                  # v12 V2d-b: the model that brings stills to life must be a row that can be bought
        lm = str(S("FAL_LIVING_MODEL") or ""); lr = row(lm)
        if lr is None or issues(lr): return False, f"the living model {lm} cannot be bought ({'no row in CLIP_MODELS' if lr is None else '; '.join(issues(lr))}): living clips come from {mid}"
    return True, f"{mid} is listed, active and takes the inputs its row says"

# ------------------------------------------------------------------ a measured guard
def _size(path):
    import cv2
    if str(path).lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        im = cv2.imread(path); return (im.shape[1], im.shape[0]) if im is not None else None
    cap = cv2.VideoCapture(path); w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0); cap.release()
    return (w, h) if w and h else None

def shape_ok(clip, picture):
    """(ok, words): did the clip come back in the shape of its start picture? Measured on the two files (one page does not say where its model
    takes the shape from). A file that cannot be measured is not judged."""
    a, b = _size(clip), _size(picture)
    if not a or not b: return True, "not measured"
    ra, rb = a[0] / a[1], b[0] / b[1]
    return abs(ra - rb) <= SHAPE_TOL * rb, f"the clip is {a[0]} x {a[1]}, its start picture {b[0]} x {b[1]}"
