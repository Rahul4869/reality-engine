"""The road of a flat 2D long video: the bought backs, the eye on every sheet of finished pictures, the drawing of the film and the measure of its finished file. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import base64, concurrent.futures as cf, json, os, time
import numpy as np
from whatifs import flat2d as FL, media as M, motion as MOT, render as RN
from whatifs.core import S, log, scrub

READ_FPS = MOT.READ_FPS
FIRST_S = 60; CHANGE_MAX_S = 2.6          # in the first minute the picture changes at least this often on average (C7, PR B)
FROZEN_MAX_S = 1.0; GAP = 6; STILL_MAX = 0.5      # ... and none stands still longer. The small grey copies of the file are compared over GAP reads (0.75 s). MEASURED 22 Dec at full size: a drawn
                                          # picture changes at least 1.32 there, one HELD under the film's grain at most 0.22 - so a held picture is told from a moving one
CUT_MIN = 8.0                             # a new picture changes the small grey copy at least this much (MEASURED: 22.8 the least of ten)
PLACES_MIN = 5; PLACE_SHARE_MAX = 0.25    # ruling 1.4: five places in the first minute, a new one at each chapter, none over a quarter of the pictures
MB_MAX = 600.0; MB_SEC = 540.0            # ruling 1.8: a 9-minute master under 600 MB
MORE_LOOKS = 2                            # sheets looked at a second time, at most: what was made again
CELL_W, CELL_H = 480, 270
EYE = ("You check the finished pictures of a drawn film before anybody sees it. Each picture on the sheet has a number; for each you are told the THING it must show and the LINE spoken over it. "
       "shows = a viewer who hears the line can see that thing (where the picture is large words: those words). clean = nothing is broken: no lettering cut off, unreadable or misspelled, no words over a face, no head cut by something, "
       "no second person hidden in the back, no garbled shapes. The simple flat cartoon style is wanted and never a fault. Judge only what you see, strictly: a street under a line about a glacier does not show it. "
       'Return JSON only: {"pictures":[{"n":1,"shows":true,"clean":true,"why":"at most ten words"}]}')

# ------------------------------------------------------------------ the bought backs
def still_of(thing, words, path, ep, turn=0):
    """One back from the shop (its own words, ours, nothing else), tried twice; its file, or None - then the line's own words stand there."""
    last = None
    for attempt in range(2):
        try: return M.still(words, path, ep, seed=f"{ep}|{thing}|{turn}|{attempt}", look=FL.LOOK_WORDS)[0]
        except M.FalUnsettled as e:                                  # fal took the job and may bill it: asked again, never bought anew
            got = M.settled(e)
            if not got: log(f"back '{thing}': fal took the job but its picture could not be read - not bought again ({e})", "WARN", ep)
            return got[0] if got else None
        except Exception as e: last = e; time.sleep(2)
    log(f"back '{thing}' failed twice: {scrub(last)[:160]}", "WARN", ep); return None

def _pics(shots, img): return {shots[int(i)].get("plate_thing"): p for i, p in (img or {}).items() if int(i) < len(shots) and shots[int(i)].get("plate_thing")}
def _img(shot, pics): return pics.get((shot or {}).get("plate_thing"))

# ------------------------------------------------------------------ the eye on finished pictures (ruling 1.5)
def _sheet(items, units, path):
    """One sheet of up to 12 finished pictures, each with its number, drawn by the kit as the film shows them."""
    import cv2
    K = FL._kit(); cols = 4; rows = -(-len(items) // cols); a = np.full((rows * (CELL_H + 34), cols * CELL_W, 3), 24, np.uint8)
    for n, it in enumerate(items):
        y, x = divmod(n, cols); y *= CELL_H + 34; x *= CELL_W; a[y + 34:y + 34 + CELL_H, x:x + CELL_W] = K.still(it["scene"], it["img"], it["dur"] * 0.62, it["dur"], size=(CELL_W, CELL_H))
        cv2.putText(a, str(n + 1), (x + 8, y + 27), cv2.FONT_HERSHEY_SIMPLEX, 0.95, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.imwrite(path, a, [cv2.IMWRITE_JPEG_QUALITY, 88]); return path

def ask_eye(sheet, items, ep):
    """One look at one sheet: {pictures: [{n, shows, clean, why}]}, or None when no judge could be reached."""
    from whatifs.models import ask_vision
    say = "\n".join(f'{n}. THING "{it["scene"].get("thing") or "?"}"' + (" (as large words)" if it["how"] == "words" else "") + f' - LINE "{it["line"][:160]}"' for n, it in enumerate(items, 1))
    return ask_vision(EYE, f"These are finished pictures of a drawn film.\n{say}", [("image/jpeg", base64.b64encode(open(sheet, "rb").read()).decode())], ep)

def _look(keys, shots, units, pics, out, ep, name):
    """({(line, picture): '' (right) | why it is refused | None (nobody looked)}, looks asked). A sheet nobody answered for is asked once more."""
    items = []
    for i, k, dur in keys:
        sc = shots[i]["scenes"][k]; items.append({"key": (i, k), "scene": sc, "img": _img(shots[i], pics) if sc.get("place") == "plate" else None, "dur": dur, "line": str(units[i].get("text") or ""), "how": FL.shown(sc, shots[i])})
    groups = [items[a:a + FL.SHEET] for a in range(0, len(items), FL.SHEET)]; paths = [_sheet(g, units, os.path.join(out, f"eye_{name}{n:02d}.jpg")) for n, g in enumerate(groups)]
    def one(n):
        asked = 0; got = {}
        for _ in range(2):
            asked += 1; r = ask_eye(paths[n], groups[n], ep); by = {}
            for x in (r or {}).get("pictures") or [] if isinstance(r, dict) else []:
                try: by[int(x["n"])] = x
                except (KeyError, TypeError, ValueError): continue
            got = {it["key"]: (("" if by[m].get("shows") is True and by[m].get("clean") is True else (str(by[m].get("why") or "") or "refused")[:120]) if m in by else None) for m, it in enumerate(groups[n], 1)}
            if None not in got.values(): break
        return got, asked
    res = {}; n_ = 0
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        for got, asked in ex.map(one, range(len(groups))): res.update(got); n_ += asked
    return res, n_

def _plain(sc):
    """The same thing, as plainly as the kit can show it: alone and large, or its place seen whole, without any lettering."""
    o = {k: v for k, v in sc.items() if k not in ("at", "band", "chip", "big")}
    if FL.shown(sc, None) == "words": return dict(sc, place="stage", who="nobody", camera="wide", chip="")
    return dict(o, camera="object", who="nobody") if sc.get("prop") else dict(o, camera="far", who="you", pose="look_up")

def _words(sc, line, shots, i, k):
    """The line's own words in large type, our figure under them, in a place its neighbours do not have: what stands where nothing right could be shown."""
    flat = [(a, b) for a, s in enumerate(shots) for b in range(len(s.get("scenes") or []))]; at = flat.index((i, k)); near = {shots[a]["scenes"][b].get("place") for a, b in flat[max(0, at - 1):at] + flat[at + 1:at + 2]}
    used = [shots[a]["scenes"][b].get("place") for a, b in flat]; place = sc.get("place") if sc.get("place") not in (None, "", "plate") and FL.shown(sc, None) != "words" else min((p for p in FL.ROUND if p not in near), key=used.count)
    big = FL.own_words(line) or "..."; return {"thing": (FL._toks(big) or [""])[0], "place": place, "who": "you", "pose": "shrug", "face": "oops", "camera": "mid", "side": sc.get("side") or "left", "big": big, "values": sc.get("values") or {}}

def assets(shots, units, out, ep, have=None, save=None):
    """What a drawn film needs before it is drawn, in the shape of episode._assets: the backs (bought once a thing, through our palette by the kit), where the words
    stand, and ONE look at every sheet of 12 FINISHED pictures. A refused back is bought once more, a refused drawing is made plainer, both are looked at again;
    what is refused twice becomes the line's own words. The answer is written into the shots and kept in files['flat']: a resume buys no look and no back twice."""
    os.makedirs(out, exist_ok=True); have = have or {}; img = {int(i): p for i, p in (have.get("img") or {}).items()}; old = have.get("flat") or {}
    files = lambda rec=None: {"img": img, "clips": {}, "anchors": sorted(img), "missing": [], "delivered": {"kling": 0, "living": 0}, "urls": {}, "opening": {}, "stock": {}, "flat": rec or {}, "saved": None}
    if old.get("shots") and len(old["shots"]) == len(shots):
        for s, o in zip(shots, old["shots"]): s.update(o)
        log("flat 2D: the pictures of this film were looked at already - nothing is bought or asked again", episode=ep); return files(old)
    need = {}
    for i, s in enumerate(shots):
        if s.get("plate_thing"): need.setdefault(s["plate_thing"], i)
    todo = [(t, i) for t, i in need.items() if i not in img]; most = max(0, S("FLAT_PLATES_MAX", int)); bought = len(need); gone = []
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        for (t, i), p in zip(todo, ex.map(lambda x: still_of(x[0], shots[x[1]]["plate"], os.path.join(out, f"img{x[1]:03d}.jpg"), ep), todo)):
            if p: img[i] = p
            else: gone.append(t)
    if todo and save: save(files())                                 # what is bought is saved at once
    n_ = _his(shots); P_ = [p for p in FL.pieces(shots, units, float(units[-1]["end"])) if p["i"] < n_] if units else []; lost = [p for p in P_ if shots[p["i"]].get("plate_thing") in gone and p["scene"].get("place") == "plate"]
    if len(lost) > 0.15 * max(1, len(P_)): return dict(files(), anchors=sorted(need.values()), missing=[need[t] for t in gone])      # the shop is down: the caller keeps what was made and tries again later
    words = 0
    def stand(i, k):
        nonlocal words
        shots[i]["scenes"][k] = _words(shots[i]["scenes"][k], str(units[i].get("text") or ""), shots, i, k); words += 1
        if not any(x.get("place") == "plate" for x in shots[i]["scenes"]): shots[i].update(plate="", plate_thing="")
    for p in lost: stand(p["i"], p["k"])
    pics = _pics(shots, img); dur = {(p["i"], p["k"]): p["t1"] - p["t0"] for p in P_}
    def settle(keys):
        for i, k in keys: sc = shots[i]["scenes"][k]; shots[i]["scenes"][k] = FL.settle(sc, _img(shots[i], pics) if sc.get("place") == "plate" else None)
    settle(dur); res, looks = _look([(i, k, d) for (i, k), d in dur.items()], shots, units, pics, out, ep, "a"); bad = [k for k, v in res.items() if v]; again = set(); told = {k: res[k] for k in bad}
    for key in bad[:]:                                              # one mend a picture
        i, k = key; sc = shots[i]["scenes"][k]; t = shots[i].get("plate_thing")
        if len(again) >= MORE_LOOKS * FL.SHEET: break
        if sc.get("place") == "plate":
            if any(q in again for q in dur if shots[q[0]].get("plate_thing") == t): continue      # its back is bought again already
            if bought >= most: continue
            bought += 1; p = still_of(t, shots[i]["plate"], os.path.join(out, f"img{need[t]:03d}b.jpg"), ep, turn=1)
            if not p: continue
            img[need[t]] = p; pics[t] = p; again |= {q for q in dur if shots[q[0]].get("plate_thing") == t and shots[q[0]]["scenes"][q[1]].get("place") == "plate"}
        else:
            new = _plain(sc)
            if new != {x: v for x, v in sc.items() if x not in ("at", "band")}: shots[i]["scenes"][k] = new; again.add(key)
    if again:
        if save: save(files())
        settle(again); r2, n2 = _look([(i, k, dur[(i, k)]) for i, k in sorted(again)], shots, units, pics, out, ep, "b"); looks += n2; res.update(r2)
    for i, k in [q for q in dur if res.get(q)]: stand(i, k); settle([(i, k)])
    unseen = sum(1 for v in res.values() if v is None)
    _his(shots)
    for s in shots: s["scenes"] = json.loads(json.dumps(s.get("scenes") or []))
    rec = {"shots": [{"scenes": s["scenes"], "plate": s.get("plate") or "", "plate_thing": s.get("plate_thing") or ""} for s in shots], "looks": looks, "seen": len(dur) - unseen, "unseen": unseen, "words": words,
           "mended": sum(1 for q in bad if res.get(q) == ""), "refused": [f"{shots[i]['scenes'][k].get('thing')}: {w}" for (i, k), w in list(told.items())[:20]], "backs": len(need), "bought": bought}
    log(f"flat 2D: {len(dur)} finished pictures, {looks} look(s) at their sheets: {len(bad)} refused, {rec['mended']} right at the second try, {words} now show the line's own words"
        + (f"; {unseen} NOT LOOKED AT (no judge answered)" if unseen else ""), "WARN" if unseen else "INFO", ep)
    f = files(rec)
    if save and save(f): f["saved"] = len(img)
    return f

def _his(shots):
    """His own last words are spoken over the film's last picture, held (maker.mark): never a picture of their own, never one the eye is asked about."""
    n = next((i for i, s in enumerate(shots) if s.get("maker")), len(shots)); last = shots[n - 1] if n else {}
    for s in shots[n:]: s.update(scenes=[json.loads(json.dumps(last["scenes"][-1]))] if last.get("scenes") else [], plate=last.get("plate") or "", plate_thing=last.get("plate_thing") or "")
    return n

def mend(job, idx):
    """The final check's own picture judge named lines whose pictures do not fit: their pictures become the line's own words (free). True when any changed."""
    n = 0
    for i in sorted({int(i) for i in idx or [] if 0 <= int(i) < len(job.shots) and not job.shots[int(i)].get("maker")}):
        for k, sc in enumerate(job.shots[i].get("scenes") or []):
            if FL.shown(sc, None) != "words": job.shots[i]["scenes"][k] = FL.settle(_words(sc, str(job.units[i].get("text") or ""), job.shots, i, k), None); n += 1
        job.shots[i].update(plate="", plate_thing="")
    _his(job.shots); return n > 0

# ------------------------------------------------------------------ the drawing of the film
def draw(job):
    """Every picture of the film as its own file, frame-exact on the narration's clock: [files], and the record of what was drawn in job.segmeta. Nothing lies
    over a drawn picture but the one chip that asks for the subscription; one that cannot be drawn stops the film (never another picture in its place)."""
    from whatifs import maker as MAKER
    shots, units, total, fps = job.shots, job.units, job.vo.duration, RN.fps(); P_ = FL.pieces(shots, units, total); pics = _pics(shots, job.files.get("img")); n_all = int(round(total * fps)); at = [int(round(p["t0"] * fps)) for p in P_] + [n_all]
    RN.set_overlay(None); job.chips = []; own = len(MAKER.script_units(shots, units)); jobs = []
    for n, p in enumerate(P_):
        s = shots[p["i"]]; img = _img(s, pics) if p["scene"].get("place") == "plate" else None; path = os.path.join(job.out, f"seg{p['i']:03d}_{p['k']}.mp4")
        if at[n + 1] > at[n]: jobs.append({"key": (p["i"], p["k"]), "scene": p["scene"], "img": img, "path": path, "nf": at[n + 1] - at[n], "f0": at[n], "seed": f"{job.ep}{p['i']}{p['k']}"})
    done = FL.render_all(jobs, units=_chip_units(job))
    for j in jobs:
        i, k = j["key"]; his = bool(shots[i].get("maker"))
        job.segmeta.append({"path": done[j["key"]], "i": i, "k": k, "f0": j["f0"], "nf": j["nf"], "img": j["img"], "type": "still" if his else "flat", "short": False, "clip": False, "act": None, "src": own - 1 if his else i, "move": "", "sign": 0,
                            "fallback": False, "drawn": False, "scene": j["scene"]})
    return [m["path"] for m in job.segmeta]

def record(job):
    """What the render really drew, for check flat_film: every picture's stretch and scene, the layout of its words measured on the picture, the eye's count."""
    fps = float(job.fps); f = {k: v for k, v in (job.files.get("flat") or {}).items() if k != "shots"}; K = FL._kit(); states = []; wrong = []
    for m in job.segmeta:
        if not m.get("nf") or not m.get("scene"): continue
        sc = m["scene"]; states.append({"t0": round(m["f0"] / fps, 3), "t1": round((m["f0"] + m["nf"]) / fps, 3), "i": m["i"], "k": m["k"], "scene": sc})
        if sc.get("big") or sc.get("chip"): wrong += [f"{m['f0'] / fps:.0f} s: {w}" for w in K.layout_problems(sc, measure=bool(sc.get("big")), img=m.get("img"))]
    return dict(f, states=states, layout=wrong)

def again(job, times):
    """The pictures around the given seconds (a black or a frozen stretch) drawn once more, each as itself."""
    hit = [m for m in job.segmeta if m.get("scene") and any(m["f0"] / job.fps - 1.0 <= t <= (m["f0"] + m["nf"]) / job.fps + 1.0 for t in times)]
    if hit: FL.render_all([{"key": (m["i"], m["k"]), "scene": m["scene"], "img": m["img"], "path": m["path"], "nf": m["nf"], "f0": m["f0"]} for m in hit], units=_chip_units(job))
    return len(hit)

def _chip_units(job):
    from whatifs import maker as MAKER
    return MAKER.script_units(job.shots, job.units) if S("CTA_ON", bool) and S("CTA_CHIP_ON", bool) else None

# ------------------------------------------------------------------ the measure of the finished file (check flat_film)
def _sec(t): return sum(float(x) * 60 ** n for n, x in enumerate(reversed(str(t).split(":"))))
def _place(st, shot): p = (st.get("scene") or {}).get("place") or "stage"; return f"plate {(shot or {}).get('plate_thing')}" if p == "plate" else p

def report(fr, fps, total, rec, shots, chapters=(), mb=0.0):
    """(ok, why): the small grey pictures of the FINISHED FILE (`fr`, `fps` a second) against the render's own record - pace, stillness, places, every line's
    thing, the words' layout, the eye's looks and the file's size. Pure: the same numbers, the same answer."""
    st = [s for s in rec.get("states") or [] if not (shots[s["i"]] if s["i"] < len(shots) else {}).get("maker")]; p = []
    if not st or not rec.get("seen") and not rec.get("unseen"): return False, "there is no record of what was drawn"
    if rec.get("unseen"): p.append(f"{rec['unseen']} finished pictures were not looked at (no judge answered)")
    if "layout" not in rec: p.append("the layout of the words was not measured")
    p += [f"{w} (the words of a picture)" for w in (rec.get("layout") or [])[:3]]
    cap = MB_MAX * max(1.0, total / MB_SEC)
    if mb > cap: p.append(f"the file has {mb:.0f} MB (at most {cap:.0f} MB)")
    ch = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2)) if len(fr) > 1 else np.zeros(0); first = min(FIRST_S, total); cuts = 0
    for s in st:                                                    # a change counts only where the finished file really changes
        if s["t0"] >= first: break
        j = int(round(s["t0"] * fps)); cuts += s["t0"] <= 0 or bool(len(ch)) and float(ch[max(0, j - 2):j + 2].max(initial=0.0)) >= CUT_MIN
    every = first / max(1, cuts)
    if every > CHANGE_MAX_S: p.append(f"in the first {first:.0f} s the picture changes every {every:.1f} s on average (at most {CHANGE_MAX_S} s)")
    run = worst = 0; where = 0
    for j, v in enumerate(np.abs(fr[GAP:] - fr[:-GAP]).mean(axis=(1, 2)) if len(fr) > GAP else ()):
        run = run + 1 if v < STILL_MAX else 0
        if run > worst: worst, where = run, j - run + 1
    if worst and (worst - 1 + GAP) / fps > FROZEN_MAX_S: p.append(f"the picture stands still for {(worst - 1 + GAP) / fps:.1f} s at {where / fps:.0f} s (at most {FROZEN_MAX_S:.0f} s)")
    places = [_place(s, shots[s["i"]] if s["i"] < len(shots) else None) for s in st]; early = {q for q, s in zip(places, st) if s["t0"] < first}; least = max(1, min(PLACES_MIN, round(PLACES_MIN * first / FIRST_S)))
    if len(early) < least: p.append(f"only {len(early)} places in the first {first:.0f} s (at least {least})")
    top = max(set(places), key=places.count); share = places.count(top) / len(places)
    if share > PLACE_SHARE_MAX: p.append(f"{share:.0%} of the pictures are in one place ({top}): more than a quarter")
    for t, *_ in list(chapters or [])[1:]:
        j = next((n for n, s in enumerate(st) if s["t0"] >= _sec(t) - 0.5), None)
        if j and places[j] == places[j - 1]: p.append(f"the chapter at {t} opens in the place it left ({places[j]})")
    p += [f"the chapter at {c[0]} is a question ({c[1]})" for c in chapters or [] if len(c) > 1 and FL.asks(c[1])]
    lost = [s for s in st if not FL.shown(s.get("scene") or {}, shots[s["i"]] if s["i"] < len(shots) else None)]
    if lost: p.append(f"{len(lost)} picture(s) do not show" .replace("(s) do not", " does not" if len(lost) == 1 else "s do not") + f" the thing of their line (first at {lost[0]['t0']:.0f} s: {(lost[0].get('scene') or {}).get('thing') or 'nothing'})")
    if p: return False, "; ".join(p)[:600]
    return True, f"{len(st)} drawn pictures, a new one every {every:.1f} s in the first {first:.0f} s, {len(early)} places there and {len(set(places))} in the film (the most used {share:.0%}), none stands still, every line's thing shown, {mb:.0f} MB"
