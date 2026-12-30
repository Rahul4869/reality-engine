"""The painted film comes alive: its paintings really move before it is drawn (RULES 81). See docs/CURRENT/SYSTEM.md."""
# A drawn film whose paintings only slide past the camera is a slideshow, and a viewer who has just seen a real hit leaves it.
# Before a painted film's segments are drawn, its paintings are made to move by the free month's film machine (freemotion.takes, kind "clip"): each painting that stands behind
# its views once, and, as far as the film's share of the free dollars carries, each view with its beings standing in it as ONE picture that moves whole. The clip stands in the
# painting's place in the plan (layer["film"], paintlive.Layer); the camera, the effects, the words and the sound stay as planned.
# Every no is a painting that stands still, as before: no credit, no key, no machine, a clip that cuts, melts or shows what was never there. It never holds a film and never
# raises; a film asks once (a job killed on the way does not ask again).
import copy, hashlib, json, os, re, shutil

from whatifs.core import S, log, scrub

CLIP_W, CLIP_H, FPS = 1280, 720, 24
LEAST_S, MOST_S, OPEN_S = 2.0, 3.0, 60.0      # a clip's length; and the first minute, where a viewer decides
VIEW_LEAST_S = 0.6                            # a shorter view is over before anything has moved
SLOWEST = 0.6                                 # a view longer than its clip plays it slower, never slower than this; then its last picture stands
FILM_MOST = 90                                # clips a film may order: about twelve minutes of the machine
MINUTES = 16                                  # what the job must still have
STILL, CUT = 0.6, 38.0                        # mean grey levels: a clip that moves less is no clip; one step that jumps more is a cut
SHEET_ROWS, PICS, THUMB = 8, 4, (256, 144)
HEAD = "A hand-drawn comic painting with bold ink outlines comes fully alive as big-budget feature animation. "
TAIL = (" Continuous, fast, physical movement in every part of the picture from the first frame to the last: bodies, cloth, hair, water, smoke and light. Everybody finishes the movement "
        "they are caught in. The camera stands still. The ink lines, faces, clothes, colours and light stay exactly as drawn, nobody and nothing new comes in. No cut, no text.")
EYE = "You check short clips made from paintings, before a film shows them. Answer with JSON only, naming only what you see."
ASK = ('Each row is one clip: its first picture is the painting, the next three are what became of it. For each row say whether the clip can be shown. It can NOT when a thing or a person '
       'appears that was not in the painting and does not belong (a second copy of somebody, a huge object from nowhere, lettering), when a face or a body melts or becomes somebody else, or '
       'when the picture is broken or indecent. Fast movement, spray, dust, people running or turning round are what is wanted and are fine. '
       'Answer: {"rows": [{"row": 1, "ok": true, "why": "a few words"}]}, one entry for every row.')
DIRECT = "You are the animation director of the most watched animated films. Answer with JSON only."
MOVES = ('Each numbered picture is the first frame of a shot of about two seconds, and its row below gives the words spoken over it. For each picture write in one or two plain English sentences what '
         'everybody and everything in it DOES in those two seconds: the biggest, clearest movement that fits the words and the moment, so that it tells the words with the sound off. '
         'Move what the moment forces to move, in the order the force reaches it: who or what starts it, which part moves first, what follows, resists or is left behind, and what has visibly changed when it ends. '
         'Where a picture is stronger dead still (a shock caught halfway, a stare, the second before the blow), write only HELD. Say who moves which part of the body and which way, and what cloth, hair, '
         'water, smoke, things and the crowd do. The action goes on from the pose that is drawn: a face changes what it feels, a fall falls, a crowd turns and runs, a lamp swings to its end. Every movement is full and strong, never "slightly", "gently" or "steady". Name people by how they '
         'look, not by name. Nobody new and nothing new comes in, no camera, no light effects, no word with two meanings (the front of a ship is its prow).\nAnswer: {"rows": [{"row": 1, "moves": "..."}]}, one entry for every number.\n\n')
DIRECT_PICS, DIRECT_THUMB = 12, (480, 270)
HELD, HELD_MOST = "HELD", 4                   # a picture the director wants dead still gets no clip: one in four at most, or it is a slideshow again


def on():
    try: return bool(S("PAINT_ALIVE_ON", bool))
    except Exception: return False


def film_usd():
    try: return max(0.0, float(S("PAINT_ALIVE_USD") or 0))
    except (TypeError, ValueError, KeyError): return 0.0


# ------------------------------------------------------------------ the views of a film
def views(plans):
    """Every view in film order: (shot, view, its plan)."""
    for i, q in enumerate(plans or []):
        for j, x in enumerate(q if isinstance(q, list) else [q]):
            if isinstance(x, dict) and not x.get("cuts"): yield i, j, x


def grounds(x):
    """The layers of a view that are whole paintings behind everything: the first one and the two of a change. (layer, the second it comes in)."""
    L = x.get("layers") or []
    if L and isinstance(L[0], dict) and L[0].get("pic"): yield L[0], 0.0
    for q in L:
        c = q.get("change") if isinstance(q, dict) else None
        if isinstance(c, dict):
            for side in ("from", "to"):
                if isinstance(c.get(side), dict) and c[side].get("pic"): yield c[side], (float(c.get("at") or 0) if side == "to" else 0.0)


def painting(path):
    """Is this file a whole painting and no figure cut out of its ground: a cut-out moved by itself would bring a black room with it."""
    import cv2
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED); return im is not None and (im.ndim < 3 or im.shape[2] < 4 or bool((im[:, :, 3] > 250).mean() > .995))


def bared(plans): return [[bare(x) if isinstance(x, dict) else x for x in q] if isinstance(q, list) else bare(q) if isinstance(q, dict) else q for q in plans or []]


def beings(x):
    return [q for q in (x.get("layers") or [])[1:] if isinstance(q, dict) and "piece" not in q]


def stands(x):
    """Can this view be made one picture: a painting with its beings standing in it, nobody travelling, nothing changing, no force and no letters laid into it."""
    b = beings(x)
    return bool(b) and next(grounds(x), None) is not None and not x.get("letters") and all(q.get("pic") and not any(k in q for k in ("path", "poses", "force", "split", "change", "spin", "to", "planted", "pinned")) for q in b)


def bare(x):
    """The view without anything alive() laid in: what its name is taken from, so that it is the same before and after."""
    x = copy.deepcopy(x)
    if isinstance(x.get("was"), list): x["layers"] = x.pop("was")
    for q, _ in grounds(x): q.pop("film", None)
    return x


def name_of(x):
    """A view's name: what stands in it and how, not when it comes in the film."""
    q = bare(x); return hashlib.sha256(json.dumps([q.get("layers"), q.get("w"), q.get("h")], sort_keys=True, default=str).encode()).hexdigest()[:12]


# ------------------------------------------------------------------ the clips into the plans
def _speed(secs, have): return 1.0 if secs <= have else max(SLOWEST, have / secs)


def _file(pic): return re.sub(r"\.up\d+(?=\.[a-z]+$)", "", os.path.basename(str(pic).replace("\\", "/")))      # the phone version shows a finer copy of the same painting (paintcut: quay.up160.png)


def lay(plans, known):
    """Every clip this film has, in its places; how many views move. A view that is one picture takes its own clip; every other one the clip of the painting behind it. The same painting in two views
    in a row goes on where it was. Laid again it says the same."""
    pics, whole, moving, last = known.get("pics") or {}, known.get("views") or {}, 0, ("", 0.0); phone = {_file(k): c for k, c in pics.items()}
    for _i, _j, x in views(plans):
        secs = float(x.get("secs") or 0)
        if isinstance(x.get("was"), list): x["layers"] = x.pop("was")
        for q, _ in grounds(x): q.pop("film", None)
        own = whole.get(name_of(x)) if stands(x) else None
        if own:
            x["was"] = x["layers"]
            x["layers"] = [{"pic": own["still"], "near": 0, "fields": [], "size": 1.0, "film": {"pic": own["pic"], "t0": 0.0, "skip": float(own.get("head") or 0), "speed": round(_speed(secs, own["secs"] - float(own.get("head") or 0)), 3)}}] + [copy.deepcopy(q) for q in x["was"] if isinstance(q, dict) and "piece" in q]
            moving += 1; last = ("", 0.0); continue
        hit, here = False, {}
        for q, at in grounds(x):
            c = pics.get(q["pic"]) or phone.get(_file(q["pic"]))
            if not c: continue
            if not at and q["pic"] in here: q["film"] = dict(here[q["pic"]]); continue      # a change's old side is the very picture that stands behind it
            skip = last[1] if last[0] == q["pic"] and last[1] + VIEW_LEAST_S < c["secs"] and not at else float(c.get("head") or 0)
            q["film"] = {"pic": c["pic"], "t0": round(at, 3), "skip": round(skip, 3), "speed": round(_speed(secs - at, c["secs"] - skip), 3)}; hit = True; here.setdefault(q["pic"], q["film"])
            last = (q["pic"], skip + (secs - at) * q["film"]["speed"])
        moving += hit
        if not hit: last = ("", 0.0)
    return moving


# ------------------------------------------------------------------ a clip as it came home
def read(path, pics=PICS):
    """(why it is no clip or '', its seconds, the second its movement begins, its few pictures for the look)."""
    import cv2, numpy as np
    cap = cv2.VideoCapture(path); rate = cap.get(cv2.CAP_PROP_FPS) or FPS; small, whole = [], []
    while True:
        ok, f = cap.read()
        if not ok: break
        small.append(cv2.resize(f, (96, 54), interpolation=cv2.INTER_AREA).astype(np.float32)); whole.append(cv2.resize(f, THUMB, interpolation=cv2.INTER_AREA))
    cap.release(); n = len(small)
    if n < int(LEAST_S * rate) - 4: return "short", 0.0, 0.0, []
    step = [float(np.abs(small[k + 1] - small[k]).mean()) for k in range(n - 1)]; off = [float(np.abs(s - small[0]).mean()) for s in small]
    if max(off) < STILL * 4: return "still", 0.0, 0.0, []
    if max(step) > CUT: return "cut", 0.0, 0.0, []
    begin = next((k for k, o in enumerate(off) if o > 0.12 * max(off)), 0)      # the machine starts from the still painting and takes a breath before anything happens: a shot has no time for it
    return "", n / rate, round(min(0.5, max(0, begin - 1) / rate), 3), [whole[round(k * (n - 1) / (pics - 1))] for k in range(pics)]


def look(rows, ep, ask=None):
    """The one look at every clip of an order, in one question: {key: ok}. rows = [(key, its few pictures)]. A clip nobody answered for is not shown."""
    import base64, cv2, numpy as np
    if not rows: return {}
    ask = ask or _ask_one
    images = []
    for a in range(0, len(rows), SHEET_ROWS):
        part = rows[a:a + SHEET_ROWS]; sheet = np.full((len(part) * THUMB[1], PICS * THUMB[0] + 60, 3), 255, np.uint8)
        for k, (_key, pics) in enumerate(part):
            sheet[k * THUMB[1]:(k + 1) * THUMB[1], 60:] = np.hstack([cv2.resize(x, THUMB) for x in pics]); cv2.putText(sheet, str(a + k + 1), (6, k * THUMB[1] + 84), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 2, cv2.LINE_AA)
        ok, buf = cv2.imencode(".jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
        if ok: images.append(("image/jpeg", base64.b64encode(buf.tobytes()).decode()))
    got = ask(EYE, ASK, images, ep); said = {}
    for r in (got.get("rows") if isinstance(got, dict) and isinstance(got.get("rows"), list) else []):
        try: n = int(r["row"]); said[n] = r.get("ok") is True; why = str(r.get("why") or "")[:80]
        except (TypeError, ValueError, KeyError): continue
        if not said[n]: log(f"the moving picture {n} of {len(rows)} is not shown: {scrub(why)}", "INFO", ep)
    return {key: said.get(k + 1) is True for k, (key, _p) in enumerate(rows)}


# ------------------------------------------------------------------ what a film orders
def _texts(painted):
    """{a painting's file: (its name, what was asked of the painter)}."""
    said = {str(f.get("name")): str(f.get("text") or "") for s in painted.get("sheets") or [] if isinstance(s, dict) for f in s.get("fields") or [] if isinstance(f, dict)}
    return {str(f["pic"]): (n, said.get(str(n), "")) for n, f in (painted.get("fields") or {}).items() if isinstance(f, dict) and f.get("pic")}


def _ask_one(system, prompt, images, episode):
    """One question with pictures, on the cheap road of the looks, booked under its own name."""
    from whatifs import models as M
    with M.cost_as("alive"): return M.ask_vision(system, prompt, images, episode=episode, roles=M.VISION_ROLES[:2], think=M.THINK_ROOM_BY_EFFORT["low"])


def moves(rows, ep, ask=None):
    """What each picture does in its two seconds, asked once for all of them: {key: a sentence}. rows = [(key, its picture's file, the words spoken over it)]. No answer = the painter's own words serve."""
    import base64, cv2, numpy as np
    W, H = DIRECT_THUMB; images = []
    for a in range(0, len(rows), DIRECT_PICS):
        part = rows[a:a + DIRECT_PICS]; sheet = np.full((-(-len(part) // 3) * H, 3 * W, 3), 255, np.uint8)
        for k, (_key, path, _say) in enumerate(part):
            im = cv2.imread(path); y, x = k // 3 * H, k % 3 * W
            if im is not None: sheet[y:y + H, x:x + W] = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
            for c, b in ((0, 7), (255, 2)): cv2.putText(sheet, str(a + k + 1), (x + 8, y + 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (c, c, c), b, cv2.LINE_AA)
        ok, buf = cv2.imencode(".jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
        if ok: images.append(("image/jpeg", base64.b64encode(buf.tobytes()).decode()))
    got = (ask or _ask_one)(DIRECT, MOVES + "\n".join(f"{k + 1}: {' '.join(str(say).split())[:240]}" for k, (_a, _b, say) in enumerate(rows)), images, ep); out = {}
    for r in (got.get("rows") if isinstance(got, dict) and isinstance(got.get("rows"), list) else []):
        try: n, t = int(r["row"]), " ".join(str(r["moves"]).split())
        except (TypeError, ValueError, KeyError): continue
        if 1 <= n <= len(rows) and (len(t) > 20 or t.strip(" .").upper() == HELD): out[rows[n - 1][0]] = t if len(t) > 20 else HELD
    return out


def words(texts):
    """The order for the machine in plain letters: who and what is in the picture, and that it moves on. A ship's bow is a prow: said "bow", the machine tied one round the ship (30 Dec 2026)."""
    import unicodedata
    t = " ".join(" ".join(re.sub(r"\b(Camera|View|Seen)\b[^.]*\.", " ", str(x)).split()) for x in texts if x)
    t = unicodedata.normalize("NFKD", t.replace("\u2014", ", ").replace("\u2013", "-").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')).encode("ascii", "ignore").decode()
    if re.search(r"\b(ship|liner|boat|hull|steamer|vessel|deck)\b", t, re.I) and not re.search(r"\b(violin|fiddl|cello|string|arrow|archer|quiver|tie|ribbon)", t, re.I): t = re.sub(r"\bbows?\b", "prow", t, flags=re.I)
    if len(t) > 1500: t = t[:1500].rsplit(" ", 1)[0]
    return HEAD + (t.strip() or "Everybody and everything in the picture goes on from this very moment.") + TAIL


def wanted(painted):
    """What this film would like to see moving, dearest first: [("pic", its file, seconds) or ("view", its name, seconds, (shot, view, plan))]. The great deeds, then the first minute as it runs, then the paintings
    that stand behind the rest (one clip serves all their views), then the rest of the beings, the longest first."""
    fields = painted.get("fields") or {}; great = {str(f.get("pic")) for f in fields.values() if isinstance(f, dict) and f.get("moment")}
    behind, seen, order, t = {}, set(), [], 0.0
    def pic(f): return ("pic", f, max(LEAST_S, min(MOST_S, behind[f])))
    V = list(views(painted.get("plans")))
    for i, j, x in V:
        secs = float(x.get("secs") or 0)
        for q, at in grounds(x): behind[q["pic"]] = max(behind.get(q["pic"], 0), secs - at)
    def add(row):
        if row[:2] not in seen: seen.add(row[:2]); order.append(row)
    for f in behind:
        if f in great: add(pic(f))
    late = []
    for i, j, x in V:
        secs = float(x.get("secs") or 0); start, t = t, t + secs
        if secs < VIEW_LEAST_S: continue
        own = ("view", name_of(x), max(LEAST_S, min(MOST_S, secs)), (i, j, x)) if stands(x) else None
        if start >= OPEN_S: late.append((own, x, secs)); continue
        if own: add(own)
        else:
            for q, _ in grounds(x): add(pic(q["pic"]))
    for own, x, _s in late:
        for q, _ in grounds(x): add(pic(q["pic"]))
    for own, _x, _s in sorted((r for r in late if r[0]), key=lambda r: -r[2]): add(own)
    return order


def picture(x, folder, to):
    """A view as one picture: its painting and its beings with their own light and shadow, nothing flying through it and the camera at rest."""
    import cv2
    from whatifs import paintfilm as PF, paintlive as PL
    q = PF._unkey(bare(x)); q["layers"] = [L for L in q["layers"] if "piece" not in L]
    for k in ("cam", "sweep", "sparks", "rain", "sweep_under", "soft", "held", "bridge", "bridge_out", "letters", "span"): q.pop(k, None)
    q.update(shut=[[0, 0]], fps=30, secs=max(0.2, float(q.get("secs") or 1)))
    im = PL.draw(q, PL.stage(q, folder), 0); cv2.imwrite(to, cv2.resize(im, (1920, 1080), interpolation=cv2.INTER_AREA) if im.shape[:2] != (1080, 1920) else im)
    return to


def order(p, script, wd, take=None, ask=None, room=None):
    """Asks once for everything this film can carry and brings home what may be shown: {"pics": {painting: clip}, "views": {view: clip}, "asked": how many, "why": why not all}. A clip = {"pic", "secs", "head"}."""
    import subprocess
    from whatifs import cloud_motion as CM, freemotion as FM
    painted = script["painted"]; texts = _texts(painted); out = {"pics": {}, "views": {}, "asked": 0, "why": ""}; want = wanted(painted)
    if room is None: room = min(film_usd(), FM.credit_left())
    jobs, keep, line = [], {}, {}
    said = [str(x.get("say") or x.get("text") or "") if isinstance(x, dict) else "" for x in script.get("lines") or []]
    for i, _j, x in views(painted.get("plans")):      # the words spoken over a picture: of the first shot it stands in
        shot = (painted.get("shots") or [])[i] if i < len(painted.get("shots") or []) else {}; say = " ".join(said[int(n) - 1] for n in (shot or {}).get("lines") or [] if str(n).isdigit() and 0 < int(n) <= len(said))
        for q, _ in grounds(x): line.setdefault(q["pic"], say)
        line.setdefault(name_of(x), say)
    for row in want:
        if len(jobs) >= FILM_MOST: break
        if not painting(os.path.join(wd, row[1] if row[0] == "pic" else next(grounds(row[3][2]))[0]["pic"])): continue
        key = ("p" if row[0] == "pic" else "v") + hashlib.sha256(str(row[1]).encode()).hexdigest()[:10]
        j = {"key": key, "secs": row[2], "w": CLIP_W, "h": CLIP_H, "tries": 1, "looked": True}
        if CM.takes_s([{**x, "n": CM.grid(x["secs"])} for x in jobs + [j]], False) * CM.RATE * 1.15 > room: break
        if row[0] == "pic": j.update(first=os.path.join(wd, row[1]), words=words([texts.get(row[1], ("", ""))[1]]))
        else:
            x = row[3][2]; still = f"fields/alive_{key}.png"
            j.update(first=os.path.join(wd, still), words=words([texts.get(q["pic"], ("", ""))[1] for q in reversed(beings(x))] + [texts.get(next(grounds(x))[0]["pic"], ("", ""))[1].split(". ")[0] + "."]))
            try: picture(x, wd, j["first"])
            except Exception as e: log(f"a view of {p['id']} could not be made one picture ({type(e).__name__})", "WARN", p["id"]); continue
        if not os.path.isfile(j["first"]): continue
        jobs.append(j); keep[key] = row
    try: does = moves([(j["key"], j["first"], line.get(keep[j["key"]][1], "")) for j in jobs], p["id"], ask) if jobs else {}
    except Exception as e: does = {}; log(f"nobody said how the pictures of {p['id']} move ({type(e).__name__}): the painter's own words serve", "INFO", p["id"])
    held = [j["key"] for j in jobs if does.get(j["key"]) == HELD]; still = set(held[::-1][:len(jobs) // HELD_MOST])      # the least dear ones: a great deed always moves
    if still: jobs = [j for j in jobs if j["key"] not in still]; log(f"{len(still)} picture(s) of {p['id']} are held still on purpose", "INFO", p["id"])
    does = {k: v for k, v in does.items() if v != HELD}
    from whatifs import packaging as PKG
    for j in jobs:      # the first words nobody can call harm: what it does, what was painted, or only that it goes on
        j["words"] = next((t for t in ([words([does[j["key"]]])] if j["key"] in does else []) + [j["words"]] if not PKG.ad_risk(t)), words([]))
    if not jobs: return {**out, "why": "no room in this month's free credit"}
    out["asked"] = len(jobs); got = (take or FM.takes)("clip", jobs, p["id"], film=room) or {}
    rows, clips = [], {}
    for key, files in got.items():
        why, secs, head, pics = read(files[0]) if files else ("none", 0, 0, [])
        if why: log(f"a moving picture of {p['id']} is not shown: {why}", "INFO", p["id"]); continue
        rows.append((key, pics)); clips[key] = (files[0], secs, head)
    try: good = look(rows, p["id"], ask)
    except Exception as e: good = {}; log(f"the look at the moving pictures of {p['id']} failed ({scrub(e)[:80]})", "WARN", p["id"])
    files = []
    for key, (src, secs, head) in clips.items():
        if not good.get(key): continue
        rel = f"fields/alive_{key}.mp4"; dest = os.path.join(wd, rel)
        try: done = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-an", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", dest], timeout=120).returncode == 0
        except Exception: done = False
        if not done or read(dest)[0]: shutil.copyfile(src, dest)      # a third of its weight, where that is possible: every drawing machine brings it down
        c = {"pic": rel, "secs": round(secs, 3), "head": head}; files.append(rel); row = keep[key]
        if row[0] == "pic": out["pics"][row[1]] = c
        else: c["still"] = f"fields/alive_{key}.png"; files.append(c["still"]); out["views"][row[1]] = c
    if files:
        from whatifs import setfilm as SF
        SF._store(p, "alive", wd, files, {"alive": out})
    return out


def fetch(script, wd, p=None):
    """The clips of a film onto this machine: its one archive. What is not there is a painting that stands still."""
    a = ((script or {}).get("painted") or {}).get("alive") or {}
    need = [c[k] for g in ("pics", "views") for c in (a.get(g) or {}).values() for k in ("pic", "still") if c.get(k)]
    if p and any(not os.path.isfile(os.path.join(wd, n)) for n in need):
        try:
            from whatifs import setfilm as SF
            SF._back(p, wd, "alive")
        except Exception as e: log(f"the moving pictures of {p.get('id')} did not come down ({type(e).__name__}): its paintings stand still", "WARN", p.get("id"))


def there(plan, wd):
    """The plan as this machine can draw it: a view whose one picture did not come down is drawn from its painting and its beings. Only what is drawn changes, never the plan's name: every machine calls the part alike."""
    L = (plan.get("layers") or [{}])[0]
    if isinstance(plan.get("was"), list) and isinstance(L, dict) and L.get("pic") and not os.path.isfile(os.path.join(wd, L["pic"])): return {**plan, "layers": copy.deepcopy(plan["was"])}
    return plan


def upright(ups, script):
    """The phone version's own views, composed anew: the clip of the painting behind them moves there too."""
    lay(ups, {"pics": (((script or {}).get("painted") or {}).get("alive") or {}).get("pics") or {}}); return ups


def again(p, script, wd):
    """A shot was mended and has a new plan: the clips this film has are laid into it, nothing is asked."""
    known = ((script or {}).get("painted") or {}).get("alive")
    if isinstance(known, dict) and (known.get("pics") or known.get("views")): lay(script["painted"]["plans"], known)


def step(p, script, v, wd, take=None, ask=None):
    """Once a film, before its first segment is drawn: its paintings come alive. After that the clips it has are laid into its plans again (a mended shot has a new plan). True = the plans were changed."""
    from whatifs import comicfilm as CF, freemotion as FM, paintfilm as PF, setfilm as SF
    painted = (script or {}).get("painted")
    if not isinstance(painted, dict) or not painted.get("plans"): return False
    known = painted.get("alive")
    if not isinstance(known, dict):
        if p.get("alive_asked"):      # a job was killed on the way: nothing is asked again; what it had brought home already lies in the archive, with its own list
            try: known = json.loads((SF._rows(p).get("alive") or {}).get("json") or "{}").get("alive") or {"why": "its job was killed on the way"}
            except Exception: known = {"why": "its job was killed on the way"}
        elif not on() or (take is None and not (all(os.environ.get(k) for k in FM.KEYS) and FM._py())): return False
        elif any(k.startswith("pscene") for k in SF._rows(p)): known = {"why": "its pictures were being drawn already"}
        else:
            SF._clock(MINUTES)
            try:
                from whatifs import viewer as VW
                CF._pays(p, "the look at its moving pictures", VW.look_inr(FILM_MOST // SHEET_ROWS + 1, len(EYE) + len(ASK)) + VW.look_inr(FILM_MOST // DIRECT_PICS + 1, len(DIRECT) + len(MOVES) + 240 * FILM_MOST), "pictures")
                PF.fetch_fields(script, wd, p); p["alive_asked"] = True; CF._keep(p)      # its own mark and not CF._sent: a call that went out is asked twice there and then holds its film, this one may do neither
                known = order(p, script, wd, take, ask)
            except CF.Held: known = {"why": "no room for the one look at them"}
            except CF.Waits:
                if not p.get("alive_asked"): raise      # the month's own door, before anything was asked
                known = {"why": "it had to wait after it had asked"}
            except Exception as e: known = {"why": f"{type(e).__name__}: {scrub(e)[:80]}"}
        painted["alive"] = known
    before = json.dumps(painted["plans"], sort_keys=True, default=str); n = lay(painted["plans"], known); all_ = sum(1 for _ in views(painted["plans"]))
    if known.get("said") is None:
        known["said"] = n; log(f"comic film {p['id']}: {n} of its {all_} views really move ({len(known.get('pics') or {})} paintings and {len(known.get('views') or {})} whole views came alive of {known.get('asked') or 0} asked" + (f"; {known['why']}" if known.get("why") else "") + ")", "INFO", p["id"])
    elif before == json.dumps(painted["plans"], sort_keys=True, default=str): return False
    PF._dump(p, script, wd); return True
