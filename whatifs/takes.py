"""The takes of an ordeal (D6): pictures and clips asked several times of the free machines, sifted by code, the chosen one cut to its shot; what they do not bring is bought as before. See docs/CURRENT/SYSTEM.md."""
# FELTK 4 (23 Dec 2026, FELT_MACHINE). The machines are part M's (freemotion.pictures, freemotion.clips), the pick is part P's (takepick.choose): this file only asks, keeps, chooses and cuts. Neither in the
# tree, a cell off, a stop reached or a machine that breaks = the paid road, shot by shot, and the reason in the log and on the film's record. A film starts the machines once: a second make reads takes.json.
from __future__ import annotations
import json, math, os, shutil, subprocess, zlib
from whatifs import felt as F, kinds as KIN
from whatifs.core import S, log, scrub, store

FILE, FOLDER = "takes.json", "takes"      # in the film's own folder: every take that came, with what code said of it
SCENE, EDIT, CLIP = (1152, 2048), (928, 1664), (720, 1280)      # the sizes the hand-made film was made in (RECIPE)
SLOW_MOST, FAST_MOST = 1.3, 1.6           # a take is played at most this much slower or faster than it was made
JOIN_MOST = 6.0                           # grey steps of 255: the first frames of a clip that goes on are the last ones of the clip before it
OUT_FPS = 30
MAN_ON = ("Picture 1 is the scene, picture 2 is the man. Put the man of picture 2 into picture 1 in the place of the man there: his face, his hair, his build, wearing {gear}. Keep the pose, the framing, the light, the place and everything that "
          "is on his skin exactly as they are in picture 1.")
LEGS_MOVE = "From the very first frame his legs drop, jerk and kick, the ground rushes. The camera shakes. One continuous shot, no cut, realistic physics."      # his own legs, as long as they are filmed like any other shot


def wanted(pl): return bool((((pl or {}).get("felt")) or {}).get("ordeal"))
def _kind(s):
    k = KIN.get(s["kind"])
    if k["id"] == "own-legs": k["tries"] = 2; k["words"]["picture"] = F.FRAMES["own-eyes-down"]; k["words"]["move"] = LEGS_MOVE
    return k
def _need(s): return float(s["end"]) - float(s["start"])
def _shots(pl, src=("picture", "chain")): return [s for s in pl["shots"] if s.get("src") in src and s.get("kind")]
def _child(pl, s): return next((x for x in pl["shots"] if x.get("after") == s["i"] and x.get("src") == "chain"), None)

def _frames(pl, s, k):
    """Frames asked of a clip (4n+1): what its shot shows at the kind's speed with the frames never shown, at least the kind's own number - but no more than it needs where the next clip goes on from its end."""
    fps = KIN.lib()["fps"]; on = _child(pl, s) is not None; n = _need(s) * fps * (1.0 if on else k["speed"]) + k["cut"]["head"] + (0 if on else k["cut"]["tail"]); n = max(49 if on else k["frames"], n); return 4 * math.ceil((n - 1) / 4) + 1
def _tries(s, k): return KIN.lib()["opening"]["tries"] if s["i"] < KIN.lib()["opening"]["clips"] else k["tries"]

def usd(pl):
    """What this film costs on the free machines, in dollars of their credit, at the meter's measured figures (kinds.json "meter"): {pictures, clips, sum, takes} - asked before a machine is."""
    L = KIN.lib(); m, t = L["meter"], L["picture_tries"]; ss = _shots(pl); own = [s for s in ss if s["src"] == "picture" and not s.get("inside")]
    changed = sum(1 for s in ss if s["src"] == "picture" for x in (_kind(s)["words"].get("last"), _kind(s)["words"].get("flash"), s.get("inside")) if x); clips = [(_frames(pl, s, _kind(s)), _tries(s, _kind(s))) for s in ss] + [(k["frames"], k["tries"]) for s in ss for k in [_kind(s)] if k.get("lead")]
    n = {"scene": len(own) * t["scene"], "edit": (len(own) + changed) * t["edit"], "clip": sum(c for _f, c in clips) + L["remakes"]}
    p = (m["scene"]["load_s"] + n["scene"] * m["scene"]["take_s"]) * m["scene"]["usd_s"] + ((2 if changed else 1) * m["edit"]["load_s"] + n["edit"] * m["edit"]["take_s"]) * m["edit"]["usd_s"]
    c = (m["clip"]["load_s"] + (sum(f * c for f, c in clips) + L["remakes"] * max([f for f, _c in clips] or [0])) * m["clip"]["frame_s"]) * m["clip"]["usd_s"]
    return {"pictures": round(p, 2), "clips": round(c, 2), "sum": round(p + c, 2), "takes": n}

def used(ep):
    """Dollars this film's own starts are on record with (the free machines' tab)."""
    from whatifs import freemotion as FM
    return sum(float(r.get("usd") or 0) for r in store().rows(FM.TAB) if str(r.get("ep")) == str(ep))

def shut(ep, cell, need):
    """Why no machine is asked now ('' = it is): the cell, the two other parts, then the film's stop and the month's. A count that cannot be read is a stop."""
    if not S(cell, bool): return f"{cell} is FALSE"
    try: from whatifs import freemotion as FM, takepick as _TP      # noqa: F401
    except ImportError: return "the free machines (freemotion) or the take pick (takepick) are not in this tree"
    if FM is None or not all(callable(getattr(FM, f, None)) for f in ("pictures", "clips", "stop_usd", "used_usd")): return "the free machines have no pictures(), clips() or count in this tree"
    try: mine, stop, left = used(ep), S("FELT_FILM_USD", float), float(FM.stop_usd()) - float(FM.used_usd())
    except Exception as e: return f"what the free machines have used could not be counted ({type(e).__name__})"
    if mine + need > stop: return f"the film's stop: USD {mine + need:.2f} asked with what it used, at most {stop:g} (FELT_FILM_USD)"
    return f"the month's stop: USD {need:.2f} asked, {max(0.0, left):.2f} left" if need > left else ""

# ------------------------------------------------------------------ the film's own record of its takes
def _save(st, wd):
    with open(os.path.join(wd, FILE), "w", encoding="utf-8") as f: json.dump(st, f, default=str, indent=1)
def _why(st, why, ep):
    if why and why not in st["why"]: st["why"] = "; ".join(x for x in (st["why"], why) if x); log(f"Short {ep}: the free machines are not asked - {why}: bought as before", "WARN", ep)

def _file(st, wd, s, what, paths, r=None):
    """The takes of one order into the film's folder, a row each with what code said and which one is used. Returns their new places."""
    d = os.path.join(wd, FOLDER); os.makedirs(d, exist_ok=True); out = []
    for n, p in enumerate(paths):
        name = f"{s['i'] + 1}_{what}_{n + 1}__{os.path.basename(p)}"; to = os.path.join(d, name)
        if os.path.abspath(p) != os.path.abspath(to): shutil.copyfile(p, to)
        e = (r or {}).get("each", [])[n:n + 1]; e = e[0] if e else {"ok": True, "why": [], "m": {}}; out.append(to)
        st["table"].append({"shot": s["i"] + 1, "what": what, "take": n + 1, "file": name, "ok": bool(e.get("ok")), "why": list(e.get("why") or []), "used": bool(r) and r.get("i") == n, "second": e.get("second"), "m": e.get("m") or {}})
    return out

def _ask(st, what, jobs, ep):
    """One start of one machine; {} when it breaks or brings nothing."""
    from whatifs import freemotion as FM
    if not jobs: return {}
    try: got = getattr(FM, what)(jobs, ep) or {}
    except Exception as e: got = {}; _why(st, f"{type(e).__name__} while {what} were made", ep)
    got = {k: [p for p in v if p and os.path.isfile(p)] for k, v in got.items()}; st["asked"].append({"what": what, "jobs": len(jobs), "came": sum(len(v) for v in got.values())})
    if not any(got.values()): _why(st, f"no {what} came", ep)
    return got

def _pick(paths, kind, ref):
    from whatifs import takepick as TP
    return TP.choose(paths, kind, ref=ref)

def says(st):
    """The takes in one line: for the log and the film's row."""
    t = st["table"]; n = {w: sum(1 for r in t if r["what"] == w) for w in ("scene", "edit", "clip")}; bad = sum(1 for r in t if not r["ok"]); used_ = len(st["raw"]); miss = []
    for i in st.get("shots") or []:
        if str(i) in st["raw"]: continue
        why = sorted({w for r in t if r["what"] == "clip" and r["shot"] == i + 1 for w in r["why"]}); miss.append(f"shot {i + 1}" + (f" ({', '.join(why)})" if why else ""))
    return (f"free takes: {n['scene']} scenes, {n['edit']} edits, {n['clip']} clips, {bad} thrown out by code; used {used_} of {len(st.get('shots') or [])} clips and {st['taken']} pictures" + (f"; bought instead: {', '.join(miss)}" if miss else "")
            + (f"; {st['why']}" if st["why"] else ""))

# ------------------------------------------------------------------ the orders
def man(sheet, wd):
    """The one reference of the man: his head and shoulders cut out of the figure's sheet (the whole sheet when no face is found in it)."""
    import cv2
    im = cv2.imread(sheet); b = F.face_box(im) if im is not None else None; out = os.path.join(wd, "man.png")
    if im is None: raise ValueError("the figure's sheet cannot be read")
    if b:
        h, w = im.shape[:2]; fw, fh = (b[2] - b[0]) * w, (b[3] - b[1]) * h; x, y = (b[0] + b[2]) / 2 * w, (b[1] + b[3]) / 2 * h
        im = im[max(0, int(y - 1.3 * fh)):int(y + 2.2 * fh), max(0, int(x - 1.4 * fw)):int(x + 1.4 * fw)]
    cv2.imwrite(out, im); return out

def _line(x): x = " ".join(str(x or "").split()).rstrip(" ."); return x[:1].upper() + x[1:] + "." if x else ""
def scene_words(s, k):
    f = s["felt"]; return " ".join(x for x in (_line(k["words"]["picture"]), _line(s["picture"]), f"The man wears {F.worn_here(s).rstrip('.')}." if f.get("gear") else "", _line(f.get("thing")), "Light: " + _line(f["light"]) if f.get("light") else "",
                                               "Place: " + _line(f["place"]) if f.get("place") else "", F.RECIPE_PICTURE if f.get("view") == "medium" else "", f"A photograph, {F.LOOK_FRAME}, one man only, no lettering.") if x)
def man_words(s, k): return " ".join((MAN_ON.format(gear=F.worn_here(s).rstrip(".")), k["words"]["edit"]))
def move_words(s, k): return " ".join(x for x in (_line("; ".join(s.get("moves") or [])), k["words"]["move"]) if x)
def _seed(ep, *w): return zlib.crc32("|".join([str(ep), *(str(x) for x in w)]).encode()) % 2 ** 31

def begin(sc, pl, ep, wd, sheet, redo=None):
    """Before the first picture is bought (shorts2.make): the film's takes on record, or a new record with every scene and every scene with the man in it, two orders a film. Never raises."""
    p = os.path.join(wd, FILE); st = {"why": "", "pics": {}, "changed": {}, "raw": {}, "lead": {}, "second": {}, "table": [], "asked": [], "taken": 0, "done": [], "shots": [s["i"] for s in _shots(pl)]}
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as f: st = json.load(f)
        for i in redo or {}:      # a shot the finished film was held for: its take is not used again, nor what was drawn from its picture
            for d in ("raw", "lead"): st[d].pop(str(i), None)
            for k in [k for k in st["changed"] if k.split(":")[0] == str(i)]: st["changed"].pop(k)
        return st
    u = usd(pl); why = shut(ep, "FELT_FREE_PICTURES_ON", u["sum"] if S("FELT_TRIES_ON", bool) else u["pictures"])
    if why: _why(st, why, ep); _save(st, wd); return st
    log(f"Short {ep}: at most USD {u['sum']:.2f} of the free credit for this film ({u['takes']['scene']} scenes, {u['takes']['edit']} edits, {u['takes']['clip']} clips)", "INFO", ep); n = KIN.lib()["picture_tries"]
    try:
        ref = man(sheet, wd); own = [s for s in _shots(pl, ("picture",)) if not s.get("inside")]; ks = {s["i"]: _kind(s) for s in own}
        got = _ask(st, "pictures", [{"key": str(s["i"]), "make": "scene", "words": scene_words(s, ks[s["i"]]), "refs": [], "seeds": n["scene"], "w": SCENE[0], "h": SCENE[1]} for s in own], ep); base = {}
        for s in own:
            t = got.get(str(s["i"])) or []
            if t: r = _pick(t, ks[s["i"]], None); q = _file(st, wd, s, "scene", t, r); base[s["i"]] = q[r["i"]] if r["i"] is not None else None
        got = _ask(st, "pictures", [{"key": str(s["i"]), "make": "edit", "words": man_words(s, ks[s["i"]]), "refs": [base[s["i"]], ref], "seeds": n["edit"], "w": EDIT[0], "h": EDIT[1]} for s in own if base.get(s["i"])], ep)
        for s in own:
            t = got.get(str(s["i"])) or []
            if t: r = _pick(t, ks[s["i"]], ref); q = _file(st, wd, s, "edit", t, r); st["pics"][str(s["i"])] = [x for x, e in zip(q, r["each"]) if e["ok"]]
    except Exception as e: _why(st, f"{type(e).__name__} ({scrub(e)[:80]})", ep)
    _save(st, wd); return st

def offer(st, i, path):
    """The next free picture of shot i that code let through, put at `path`; False = none is left."""
    from PIL import Image
    q = st["pics"].get(str(i)) or []
    while q:
        p = q.pop(0)
        try:
            with Image.open(p) as im: im.convert("RGB").save(path, "PNG")
        except Exception: continue
        st["taken"] += 1; return True
    return False

def buyer(st, s, paid):
    """The shot's maker in the call shape of looks.buyer: its free takes first, one a call, then the paid maker as before."""
    def still(prompt, path, episode, seed=None, **k): return (path, None) if offer(st, s["i"], path) else paid(prompt, path, episode, seed=seed, **k)
    still.takes_first = getattr(paid, "takes_first", False)
    if hasattr(paid, "anew"): still.anew = paid.anew      # new words: no take on hand was asked with them
    return still

def changes(st, sc, pl, ep, wd):
    """After the pictures passed and before a clip is bought: the same pictures changed - how a shot ends, the skeleton that flashes, him cut open - in ONE order (an edit of an edited scene, never one more)."""
    if "changes" in st["done"] or not S("FELT_FREE_PICTURES_ON", bool): return
    u = usd(pl); m = KIN.lib()["meter"]["edit"]; jobs = []; n = KIN.lib()["picture_tries"]["edit"]
    for s in _shots(pl, ("picture",)):
        w = _kind(s)["words"]; img = os.path.join(wd, f"f{s['edit'] if s.get('inside') else s['i']}.png")
        if not os.path.isfile(img): continue
        if s.get("inside"): jobs.append((s, "inside", f"{w['edit']} {_line(s.get('seen') or s['picture'])}", img))
        elif w.get("last") and s.get("last"): jobs.append((s, "last", f"{w['last']} {_line(s['last'])}", img))
        if w.get("flash"): jobs.append((s, "flash", w["flash"], img))
    if not jobs: return
    why = shut(ep, "FELT_FREE_PICTURES_ON", (m["load_s"] + len(jobs) * n * m["take_s"]) * m["usd_s"] + (u["clips"] if S("FELT_TRIES_ON", bool) else 0.0))
    if why: _why(st, why, ep); _save(st, wd); return
    st["done"].append("changes")
    try:
        ref = os.path.join(wd, "man.png"); got = _ask(st, "pictures", [{"key": f"{s['i']}:{what}", "make": "edit", "words": words, "refs": [img], "seeds": n, "w": EDIT[0], "h": EDIT[1]} for s, what, words, img in jobs], ep)
        for s, what, _w, _i in jobs:
            t = got.get(f"{s['i']}:{what}") or []
            if not t: continue
            r = _pick(t, _kind(s), ref if what == "last" and os.path.isfile(ref) else None); q = _file(st, wd, s, what, t, r)
            if what == "inside": st["pics"][str(s["i"])] = [x for x, e in zip(q, r["each"]) if e["ok"]]
            elif r["i"] is not None: st["changed"][f"{s['i']}:{what}"] = q[r["i"]]
    except Exception as e: _why(st, f"{type(e).__name__} ({scrub(e)[:80]})", ep)
    _save(st, wd)

def clips(st, sc, pl, ep, wd):
    """Every clip of the film in ONE order: two or three takes each, a clip that goes on from the one before in the same start. What code lets through and what fits together is in st["raw"]; a shot that is not
    there is bought as before."""
    if "clips" in st["done"]: return
    why = shut(ep, "FELT_TRIES_ON", usd(pl)["clips"])
    if why: _why(st, why, ep); _save(st, wd); return
    st["done"].append("clips"); fl = (pl["felt"].get("flip") or {}).get("shot"); way = F._dict(sc.get("flip")); jobs = []; kinds = {}; fps = KIN.lib()["fps"]
    for s in _shots(pl):
        k = _kind(s); k["cut_s"] = round(_need(s), 3); img = os.path.join(wd, f"f{s['i']}.png"); chain = s["src"] == "chain"
        if fl is not None and s["i"] in (fl - 1, fl): k["way"] = str(way.get("from" if s["i"] < fl else "to") or "")
        if not chain and not os.path.isfile(img): continue
        kinds[s["i"]] = k; base = {"w": CLIP[0], "h": CLIP[1], "last": None, "after": None}
        jobs.append(dict(base, key=str(s["i"]), first=None if chain else img, after=str(s["after"]) if chain else None, last=st["changed"].get(f"{s['i']}:last"), words=move_words(s, k), kind=k, tries=_tries(s, k), secs=round(_frames(pl, s, k) / fps, 3), seed=_seed(ep, s["i"], "clip")))
        if k.get("lead"): lk = dict(k, way="", cut_s=None); jobs.append(dict(base, key=f"{s['i']}:lead", first=img, words=k["lead"]["move"], kind=lk, tries=k["tries"], secs=round(k["frames"] / fps, 3), seed=_seed(ep, s["i"], "lead")))
    try:
        ref = os.path.join(wd, "man.png"); ref = ref if os.path.isfile(ref) else None; got = _ask(st, "clips", jobs, ep); used = {}
        for s in _shots(pl):
            i = str(s["i"]); t = got.get(i) or []; k = kinds.get(s["i"])
            if not t: continue
            r = _pick(t, k, ref); r = dict(r, each=[dict(e, why=list(e.get("why") or [])) for e in r["each"]])
            if s["src"] == "chain":      # only a take that goes on from the one shown before it
                a = str(s["after"])
                for p, e in zip(t, r["each"]):
                    if e["ok"] and not (a in used and _whose(got[a], p) == used[a]): e["ok"] = False; e["why"].append("does not go on from the take used before it")
                if r["i"] is not None and not r["each"][r["i"]]["ok"]: r["i"] = next((n for n, e in enumerate(r["each"]) if e["ok"]), None)
            nxt = _child(pl, s); after = got.get(str(nxt["i"])) if nxt else None
            own = [_whose(t, p) for p in after or []]
            if after and r["i"] is not None and r["i"] not in own:      # the machine went on from another take of this shot: that one, when code lets it through too
                r["i"] = next((n for n, e in enumerate(r["each"]) if e["ok"] and n in own), r["i"])
            q = _file(st, wd, s, "clip", t, r)
            if r["i"] is not None: used[i] = r["i"]; st["raw"][i] = q[r["i"]]; st["second"][i] = r["each"][r["i"]].get("second")
            t = got.get(f"{i}:lead") or []
            if t:
                r = _pick(t, dict(k, way="", cut_s=None), ref); q = _file(st, wd, s, "lead", t, r)
                if r["i"] is not None: st["lead"][i] = q[r["i"]]
    except Exception as e: _why(st, f"{type(e).__name__} ({scrub(e)[:80]})", ep)
    _save(st, wd); log(f"Short {ep}: {says(st)}", "INFO", ep)

# ------------------------------------------------------------------ frames
def _read(path):
    import cv2
    cap = cv2.VideoCapture(str(path)); fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0); v = []
    while True:
        ok, f = cap.read()
        if not ok: break
        v.append(f)
    cap.release()
    if not v: raise ValueError(f"{os.path.basename(str(path))} holds no picture")
    return v, fps

def _ends(path, last):
    import cv2, numpy as np
    v, _f = _read(path); v = v[-5:] if last else v[:5]; return np.stack([cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (72, 128), interpolation=cv2.INTER_AREA).astype(np.float32) for f in v])
def joins(before, after):
    """Does this clip go on from that one: are its first frames the last ones of it?"""
    return _whose([before], after) == 0

def _whose(before, after):
    """Which of these takes the clip goes on from: the one whose last frames are nearest to its first (takes of one picture can end alike); None = none of them."""
    import numpy as np
    b = _ends(after, False); far = []
    for p in before: a = _ends(p, True); n = min(len(a), len(b)); far.append(float(np.abs(a[-n:] - b[:n]).mean()))
    return min(range(len(far)), key=far.__getitem__) if far and min(far) <= JOIN_MOST else None

def last_frame(raw, out, at=None):
    """The frame a clip is left on (`at` = the frame after it; None = the file's last): the picture a bought clip goes on from, before the code's camera."""
    import cv2
    v, _f = _read(raw); cv2.imwrite(out, v[max(0, min(len(v), at or len(v)) - 1)]); return out

def _window(n, fps, need, k, chained, followed, second):
    """(first frame, frame after the last one, speed) of a take of n frames for a shot of `need` seconds."""
    want = need * fps; lo = k["cut"]["head"] if chained or not followed else 0; hi = n if followed else n - k["cut"]["tail"]
    if chained and followed:
        sp = (n - lo) / want
        if not 1 / SLOW_MOST <= sp <= FAST_MOST: raise ValueError(f"the take is too {'short' if sp < 1 else 'long'} for its shot ({n / fps:.1f} s for {need:.1f} s)")
        return lo, n, sp
    sp = k["speed"]
    if want * sp > hi - lo: sp = max(1.0, (hi - lo) / want)      # first the speed gives way, then the frames never shown, then it is slowed a little
    if want * sp > hi - lo: hi = n
    if want * sp > hi - lo and not chained: lo = 0
    if want * sp > hi - lo: sp = (hi - lo) / want
    if sp < 1 / SLOW_MOST: raise ValueError(f"the take is too short for its shot ({n / fps:.1f} s for {need:.1f} s)")
    a = lo if chained else hi - want * sp if followed else min(max(lo, float((second or (lo / fps,))[0]) * fps), hi - want * sp); a = int(round(max(0.0, a))); return a, min(n, int(round(a + want * sp))), sp

def _nz(t, seed): return 0.5 * math.sin(13.2 * t + seed * 1.7) + 0.3 * math.sin(29.5 * t + seed * 2.9) + 0.2 * math.sin(52.0 * t + seed * 4.3)      # a hand that shakes: three waves, -1 to 1

def _view(f, W, H, z, x, y, rot, dx, dy):
    """The code's camera on one frame: z = how close, (x, y) = the point it looks at, rot in degrees; nothing outside the picture is seen."""
    import cv2
    h, w = f.shape[:2]; k = max(W / w, H / h) * z; hx, hy = W / k / w / 2, H / k / h / 2; x, y = min(max(x, hx), 1 - hx), min(max(y, hy), 1 - hy)
    m = cv2.getRotationMatrix2D((x * w, y * h), rot, k); m[0, 2] += W / 2 - x * w + dx * W; m[1, 2] += H / 2 - y * h + dy * H
    return cv2.warpAffine(f, m, (W, H), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)

def cut(raw, out, s, W, H, followed=False, chained=False, second=None, lead=None, flash=None):
    """One take as its shot shows it, on the film's own grid (OUT_FPS): the window, the speed, the kind's camera (zoom, look, roll, shake, the blur a cut comes in with), him thrown at the lens (the other clip
    backwards, then this one), the skeleton that flashes. Returns {from, to, speed, lead_s}: frames of the take."""
    import cv2, numpy as np
    from whatifs import shorts2 as SH
    v, fps = _read(raw); k = KIN.get(s["kind"]); c = s["camera"]; N = SH._frames(s); need = N / OUT_FPS; pre = []
    if lead:
        L, lf = _read(lead); sp = k["lead"]["speed"]; m = max(1, int(min(0.6 * need, (len(L) - 1) / lf / sp) * OUT_FPS)); pre = [L[min(len(L) - 1, int(round((m - 1 - j) / OUT_FPS * lf * sp)))] for j in range(m)]
    a, b, sp = _window(len(v), fps, (N - len(pre)) / OUT_FPS, k, chained, followed, (0.0,) if pre else second)
    src = pre + [v[min(b - 1, a + int(j * (b - a) / max(1, N - len(pre))))] for j in range(N - len(pre))]
    if followed: src[-1] = v[b - 1]
    q = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(OUT_FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    fl = cv2.imread(flash) if flash else None; sd = int(s.get("take") or 0) * 3 + 1; (z0, z1), (p0, p1), (r0, r1), st = c["zoom"], c["look"], c["roll"], c["shake"]
    try:
        for j, f in enumerate(src):
            u = j / max(1, N - 1); e = u * u * (3 - 2 * u); t = float(s["start"]) + j / OUT_FPS
            cam = (z0 * (z1 / z0) ** u, p0[0] + (p1[0] - p0[0]) * e, p0[1] + (p1[1] - p0[1]) * e, 1.6 * st * _nz(t, sd) * 0.6 + r0 + (r1 - r0) * u, 0.006 * st * _nz(t, sd + 7), 0.006 * st * _nz(t, sd + 13)); im = _view(f, W, H, *cam)
            al = float((k.get("flash") or {}).get(str(j), 0)) if fl is not None else 0.0
            if al: im = cv2.addWeighted(_view(fl, W, H, *cam), al, im, 1 - al, 0)
            bl = int(c["blur"] * H / 1920 * (1 - j / 6)) if j < 6 and s["i"] and not chained else 0
            q.stdin.write((cv2.blur(im, (1, bl)) if bl > 1 else im).astype(np.uint8).tobytes())
    finally: q.stdin.close(); q.wait(300)
    if q.returncode: raise RuntimeError("ffmpeg did not write the cut")
    return {"from": a, "to": b, "speed": round(sp, 3), "lead_s": round(len(pre) / OUT_FPS, 3)}

# ------------------------------------------------------------------ one shot of the film (shorts2.make, the clips pass)
def follow(redo, shots):
    """The shots made again, and with each of them every clip that goes on from it."""
    out = dict(redo)
    for s in shots:
        if s.get("src") == "chain" and s.get("after") in out: out.setdefault(s["i"], "")
    return out

def shot(st, raws, shots, s, clip, wd, ep, sheet, eye, W, H):
    """This shot's piece of the film at `clip`: its free take cut to it, else a clip bought as before - from its own picture, or from the frame the clip before it was left on - and cut the same way.
    Returns how many clips were bought (0 or 1)."""
    from whatifs import looks as LK
    i = s["i"]; chain = s.get("src") == "chain"; nxt = next((x["i"] for x in shots if x.get("after") == i and x.get("src") == "chain"), None); ends = st.setdefault("ends", {})
    def piece(raw, free_):
        st.setdefault("shown", {})[str(i)] = raw
        r = cut(raw, clip, s, W, H, followed=nxt in raws, chained=chain, second=st["second"].get(str(i)) if free_ else None, lead=st["lead"].get(str(i)) if free_ else None, flash=st["changed"].get(f"{i}:flash")); s["slow"] = 1.0; ends[str(i)] = r["to"]; _save(st, wd)
    if i in raws and (not chain or s["after"] in raws):
        try: piece(raws[i], True); return 0
        except ValueError as e: log(f"Short {ep}: the free take of shot {i + 1} is not used - {e}", "WARN", ep); raws.pop(i); st["raw"].pop(str(i), None)
    raws.pop(i, None); st["raw"].pop(str(i), None); img = os.path.join(wd, f"f{i}.png"); raw = os.path.join(wd, f"raw{i}.mp4")      # nothing that went on from a take that is not shown is used
    if chain: last_frame(st["shown"][str(s["after"])], img, ends.get(str(s["after"])))
    LK.clip(img, LK.clip_words(s), raw, ep, sheet, seed=f"{ep}|{i}|clip"); piece(raw, False); return 1

def close(st, wd): _save(st, wd)
