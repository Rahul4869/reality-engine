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
    if k["id"] == "own-legs": k["tries"], k["frames"] = 2, 125; k["words"]["picture"] = F.FRAMES["own-eyes-down"]; k["words"]["move"] = LEGS_MOVE
    return k
def _need(s): return float(s["end"]) - float(s["start"])
def _shots(pl, src=("picture", "chain")): return [s for s in pl["shots"] if s.get("src") in src and s.get("kind")]
def _child(pl, s): return next((x for x in pl["shots"] if x.get("after") == s["i"] and x.get("src") == "chain"), None)

FRAMES_MOST = 169                         # the longest clip of the free machine (RECIPE)
def holds(pl, s, k):
    """The seconds the frames asked of a clip can show at the speed they were made in, without those never shown."""
    return (_frames(pl, s, k) - k["cut"]["head"] - (0 if _child(pl, s) is not None else k["cut"]["tail"])) / KIN.lib()["fps"]

def too_short(pl):
    """Why this film is not begun ('' = it is): a shot longer than the longest clip can show even slowed as far as a take ever is, or clips that together show less than the words over them last."""
    q = [(s["i"] + 1, _need(s), holds(pl, s, _kind(s))) for s in _shots(pl)]; bad = [f"shot {i} lasts {n:.1f} s and {FRAMES_MOST} frames show {h:.1f} s" for i, n, h in q if n > h * SLOW_MOST + 0.05]
    have, need = sum(h for _i, _n, h in q), sum(n for _i, n, _h in q); return "; ".join(bad or ([f"the clips show {have:.1f} s and the words last {need:.1f} s"] if have < need - 0.05 * len(q) else []))

def _frames(pl, s, k):
    """Frames asked of a clip (4n+1), at most FRAMES_MOST: what its shot shows at the kind's speed with the frames never shown, at least the kind's own number (room to choose the piece in) - but no more than it needs
    where the next clip goes on from its end."""
    fps = KIN.lib()["fps"]; on = _child(pl, s) is not None; n = _need(s) * fps * (1.0 if on else k["speed"]) + k["cut"]["head"] + (0 if on else k["cut"]["tail"]); n = max(49 if on else k["frames"], n); return min(FRAMES_MOST, 4 * math.ceil((n - 1) / 4) + 1)
def _tries(s, k): return KIN.lib()["opening"]["tries"] if s["i"] < KIN.lib()["opening"]["clips"] else k["tries"]

def usd(pl):
    """What this film costs on the free machines, in dollars of their credit, at the meter's measured figures (kinds.json "meter"): {pictures, clips, sum, takes} - asked before a machine is."""
    L = KIN.lib(); m, t = L["meter"], L["picture_tries"]; ss = _shots(pl); own = [s for s in ss if s["src"] == "picture" and not s.get("inside")]
    changed = sum(1 for s in ss if s["src"] == "picture" for x in (_kind(s)["words"].get("last"), _kind(s)["words"].get("flash"), s.get("inside")) if x); clips = [(_frames(pl, s, _kind(s)), _tries(s, _kind(s))) for s in ss] + [(k["frames"], k["tries"]) for s in ss for k in [_kind(s)] if k.get("lead")]
    n = {"scene": len(own) * t["scene"], "edit": (len(own) + changed) * t["edit"], "clip": sum(c for _f, c in clips) + L["remakes"]}
    p = (m["scene"]["load_s"] + n["scene"] * m["scene"]["take_s"]) * m["scene"]["usd_s"] + ((2 if changed else 1) * m["edit"]["load_s"] + n["edit"] * m["edit"]["take_s"]) * m["edit"]["usd_s"]
    c = (2 * m["clip"]["load_s"] + (sum(f * c for f, c in clips) + L["remakes"] * FRAMES_MOST) * m["clip"]["frame_s"]) * m["clip"]["usd_s"]      # two starts: the order and its one more round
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
        st["table"].append({"shot": s["i"] + 1, "what": what, "take": n + 1, "file": name, "ok": bool(e.get("ok")), "why": list(e.get("why") or []), "used": bool(r) and r.get("i") == n, "chosen": str((r or {}).get("why") or "") if (r or {}).get("i") == n else "", "second": e.get("second"), "m": e.get("m") or {}})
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

NOTED = {"wrong_way", "wrong_man", "wrong_gear"}      # written on the row, they throw nothing out (the desk, 23 Dec: the exam of code alone failed)
def _pick(paths, kind, ref, look=None):
    """takepick.choose, and what the look said beside it: {i, why, each, order (the takes that can be used, the best first), best (the second it named)}."""
    from whatifs import takepick as TP
    r = TP.choose(paths, kind, ref=ref, look=look); each = [dict(e, why=list(e.get("why") or [])) for e in r["each"]]; i = r["i"]
    for e in each: e["ok"] = bool(e.get("ok")) or bool(e["why"]) and set(e["why"]) <= NOTED
    ok = [n for n, e in enumerate(each) if e["ok"]]; seen = [n for n, e in enumerate(r["each"]) if e.get("ok")]
    if i is None and ok and not (look and look.none):      # code's older rule threw them all out for what is only noted: the look chooses among them, else the first
        seen = ok; k = look([paths[n] for n in ok], kind, ref) if look and TP.look_proven() else None; i = ok[k] if isinstance(k, int) else ok[0]
    if look and (look.none or look.order):
        order = [seen[n] for n in look.order]
        for n in ok:
            if n not in order: each[n]["ok"] = False; each[n]["why"].append("not what the shot asks")
        ok = order; i = order[0] if order else None
    best = look.best.get(seen.index(i)) if look and i in seen else None; return {"i": i, "why": "the look's choice" if look and look.order else r["why"], "each": each, "order": ok, "best": best}

def says(st):
    """The takes in one line: for the log and the film's row."""
    t = st["table"]; n = {w: sum(1 for r in t if r["what"] == w) for w in ("scene", "edit", "clip")}; bad = sum(1 for r in t if not r["ok"]); used_ = len(st["raw"]); miss = []
    for i in st.get("shots") or []:
        if str(i) in st["raw"]: continue
        why = sorted({w for r in t if r["what"] in ("clip", "again") and r["shot"] == i + 1 for w in r["why"]}); miss.append(f"shot {i + 1}" + (f" ({', '.join(why)})" if why else ""))
    return (f"free takes: {n['scene']} scenes, {n['edit']} edits, {n['clip']} clips, {bad} thrown out by code; used {used_} of {len(st.get('shots') or [])} clips and {st['taken']} pictures" + (f"; bought instead: {', '.join(miss)}" if miss else "") + "".join(f"; shot {i + 1} dropped" for i in st["dropped"])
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
    long_ = too_short(pl)
    if long_: raise RuntimeError(f"the film is too short for its words and is not begun: {long_}")
    p = os.path.join(wd, FILE); st = {"why": "", "pics": {}, "changed": {}, "raw": {}, "lead": {}, "second": {}, "table": [], "asked": [], "taken": 0, "done": [], "alone": [], "dropped": [], "shots": [s["i"] for s in _shots(pl)]}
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
            if t: r = _pick(t, ks[s["i"]], None, Look(s, ks[s["i"]], ep, wd, "scene")); q = _file(st, wd, s, "scene", t, r); base[s["i"]] = q[r["i"]] if r["i"] is not None else None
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

def _job(pl, s, k, ep, wd, st, tries, name, after, first):
    f = _frames(pl, s, k); return {"key": str(s["i"]), "first": first, "after": after, "last": st["changed"].get(f"{s['i']}:last"), "words": move_words(s, k), "kind": k, "tries": tries, "secs": round(f / KIN.lib()["fps"], 3), "w": CLIP[0], "h": CLIP[1], "seed": _seed(ep, s["i"], name)}

def clips(st, sc, pl, ep, wd):
    """Every clip of the film in ONE order: two or three takes each, a clip that goes on from the one before in the same start. What is not there after it is asked ONE more time (_again); what is not there then is
    bought. What can be used and fits together is in st["raw"]."""
    if "clips" in st["done"]: return
    why = shut(ep, "FELT_TRIES_ON", usd(pl)["clips"])
    if why: _why(st, why, ep); _save(st, wd); return
    st["done"].append("clips"); fl = (pl["felt"].get("flip") or {}).get("shot"); way = F._dict(sc.get("flip")); jobs = []; kinds = {}; fps = KIN.lib()["fps"]
    for s in _shots(pl):
        k = _kind(s); k["cut_s"] = round(_need(s), 3); img = os.path.join(wd, f"f{s['i']}.png"); chain = s["src"] == "chain"
        if fl is not None and s["i"] in (fl - 1, fl): k["way"] = str(way.get("from" if s["i"] < fl else "to") or "")
        if not chain and not os.path.isfile(img): continue
        kinds[s["i"]] = k; jobs.append(_job(pl, s, k, ep, wd, st, _tries(s, k), "clip", str(s["after"]) if chain else None, None if chain else img))
        if k.get("lead"): lk = dict(k, way="", cut_s=None); jobs.append(dict(jobs[-1], key=f"{s['i']}:lead", after=None, first=img, last=None, words=k["lead"]["move"], kind=lk, tries=k["tries"], secs=round(k["frames"] / fps, 3), seed=_seed(ep, s["i"], "lead")))
    try:
        ref = os.path.join(wd, "man.png"); ref = ref if os.path.isfile(ref) else None; got = _ask(st, "clips", jobs, ep); _take_in(st, pl, got, kinds, ref, ep, wd, "clip", {})
        for s in _shots(pl):
            t = got.get(f"{s['i']}:lead") or []
            if t:
                r = _pick(t, dict(kinds[s["i"]], way="", cut_s=None), ref); q = _file(st, wd, s, "lead", t, r)
                if r["i"] is not None: st["lead"][str(s["i"])] = q[r["i"]]
        _again(st, pl, kinds, ref, ep, wd)
    except Exception as e: _why(st, f"{type(e).__name__} ({scrub(e)[:80]})", ep)
    _save(st, wd); log(f"Short {ep}: {says(st)}", "INFO", ep)

def _take_in(st, pl, got, kinds, ref, ep, wd, what, alone):
    """The takes of one order looked at, filed and chosen, a shot after the one it goes on from. `alone` = {shot: the picture it was started from} for a clip that goes on from a take that was already there."""
    used_ = {}
    for s in _shots(pl):
        i = str(s["i"]); t = got.get(i) or []; k = kinds.get(s["i"])
        if not t: continue
        r = _pick(t, k, ref, Look(s, k, ep, wd, what))
        if s["src"] == "chain" and s["i"] not in alone:      # only a take that goes on from the one shown before it
            a = str(s["after"])
            for p, e in zip(t, r["each"]):
                if e["ok"] and not (a in used_ and _whose(got[a], p) == used_[a]): e["ok"] = False; e["why"].append("does not go on from the take used before it")
            if r["i"] is not None and not r["each"][r["i"]]["ok"]: r["i"] = next((n for n in r["order"] if r["each"][n]["ok"]), None)
        nxt = _child(pl, s); after = got.get(str(nxt["i"])) if nxt else None; own = [_whose(t, p) for p in after or []]
        if after and r["i"] is not None and r["i"] not in own:      # the machine went on from another take of this shot: that one, when it can be used too
            r["i"] = next((n for n in r["order"] if r["each"][n]["ok"] and n in own), r["i"])
        q = _file(st, wd, s, what, t, r)
        if r["i"] is not None: used_[i] = r["i"]; st["raw"][i] = q[r["i"]]; st["second"][i] = {"best": r["best"], "jumps": (r["each"][r["i"]].get("m") or {}).get("jumps") or []}; st["alone"] += [s["i"]] if s["i"] in alone else []

def _again(st, pl, kinds, ref, ep, wd):
    """ONE more round for the shots without a take, inside the same money (kinds.json "remakes": so many takes over all of them), new seeds; what goes on from one of them is asked again with it."""
    miss = [s for s in _shots(pl) if s["i"] in kinds and str(s["i"]) not in st["raw"]]; L = KIN.lib(); jobs = []; alone = {}
    if not miss or "again" in st["done"]: return
    st["done"].append("again"); miss = miss[:L["remakes"]]; tries = max(1, L["remakes"] // len(miss)); keys = set()
    for s in miss:
        a = str(s.get("after")); img = os.path.join(wd, f"f{s['i']}.png"); after = None
        if s["src"] == "chain":
            if a in keys: after, img = a, None
            elif a in st["raw"]: img = os.path.join(wd, FOLDER, f"from_{s['i'] + 1}.png"); last_frame(st["raw"][a], img); alone[s["i"]] = img
            else: continue      # the shot before it is not there and not asked: bought after it
        keys.add(str(s["i"])); jobs.append(_job(pl, s, kinds[s["i"]], ep, wd, st, tries, "again", after, img))
    m = L["meter"]["clip"]; why = shut(ep, "FELT_TRIES_ON", (m["load_s"] + sum(j["secs"] * L["fps"] * j["tries"] for j in jobs) * m["frame_s"]) * m["usd_s"])
    if why: _why(st, "no second round: " + why, ep); return
    _take_in(st, pl, _ask(st, "clips", jobs, ep), kinds, ref, ep, wd, "again", alone)

# ------------------------------------------------------------------ the look that chooses (the desk, 23 Dec: code alone picks no better than luck; asked only when its exam is passed - takepick.look_proven)
LOOK_AT = 5                               # so many frames of a take stand in its row
LOOK_ASKS = """SHOT {n}. The sheet holds {count} {what} of the same shot, one in each row{cols}.
{rows}
What the shot must show: {wish}
{man}Answer for every row, true or false: does_it = what must happen in this shot is seen in it, in that direction; one_whole_body = one body and only one, no limb too many, missing or melted, nothing that comes out of nowhere; same_man = it is the man of the second picture (true when no face can be seen).{best}
Then usable_best_first = the numbers of the rows that can be used, the best first. Leave out every row with a false. When none can be used the list is empty.
Answer as JSON only: {{"takes": [{{"take": 1, "does_it": true, "one_whole_body": true, "same_man": true{best_json}}}], "usable_best_first": [1]}}"""

def wish(s, k):
    """What the shot must show, in plain words: the picture, what moves, how it ends, the kind's own words."""
    return " ".join(x for x in (_line(s.get("seen") if s.get("inside") else s["picture"]), _line("; ".join(s.get("moves") or [])), _line("At its end: " + str(s["last"])) if s.get("last") else "", _line(k.get("says"))) if x)

class Look:
    """One shot's look, in the call shape of takepick.choose: every take on one sheet, closed questions, an order. `none` = it said that no take can be used; `why` = its words for the record."""
    def __init__(self, s, k, ep, wd, what): self.s, self.k, self.ep, self.wd, self.what, self.none, self.order, self.best, self.takes = s, k, ep, wd, what, False, [], {}, []
    def __call__(self, paths, kind, ref):
        import base64
        from whatifs import models as M
        from whatifs.core import cost_mark
        still = self.what == "scene"; img = os.path.join(self.wd, FOLDER, f"sheet_{self.s['i'] + 1}_{self.what}.jpg"); os.makedirs(os.path.dirname(img), exist_ok=True); at = sheet(paths, img, self.k, still)
        pics = [img] + ([ref] if ref else []); mime = lambda p: "image/png" if p.endswith(".png") else "image/jpeg"
        text = LOOK_ASKS.format(n=self.s["i"] + 1, count=len(paths), what="still pictures" if still else "moving takes", cols="" if still else f", its {LOOK_AT} frames from left to right in time", wish=wish(self.s, self.k), rows="\n".join(f"Row {n + 1}: take {n + 1}" for n in range(len(paths))),
                                man="The second picture is the man.\n" if ref else "There is no second picture: same_man is true.\n", best="" if still else f" best_moment = the number of the frame, 1 to {LOOK_AT}, in which it is seen best.", best_json="" if still else ', "best_moment": 3')
        with cost_mark(LOOK_MARK): r = M.ask_vision("You look at several takes of one shot of a short film. Judge only what you see.", text, [(mime(p), base64.b64encode(open(p, "rb").read()).decode()) for p in pics], episode=self.ep)
        q = r.get("usable_best_first") if isinstance(r, dict) else None; ts = r.get("takes") if isinstance(r, dict) else None
        if not isinstance(q, list) or not isinstance(ts, list) or any(isinstance(x, bool) or not isinstance(x, int) or not 1 <= x <= len(paths) for x in q): log(f"Short {self.ep}: the look at the takes of shot {self.s['i'] + 1} gave no answer that can be read - code's choice stands", "WARN", self.ep); return None
        self.takes = [t for t in ts if isinstance(t, dict)]; no = {t.get("take") for t in self.takes if not all(t.get(x) is True for x in ("does_it", "one_whole_body", "same_man"))}; self.order = [x - 1 for x in dict.fromkeys(q) if x not in no]; self.none = not self.order
        self.best = {t["take"] - 1: at[t["take"] - 1][t["best_moment"] - 1] for t in self.takes if not still and isinstance(t.get("take"), int) and isinstance(t.get("best_moment"), int) and 1 <= t["take"] <= len(paths) and 1 <= t["best_moment"] <= LOOK_AT}
        return self.order[0] if self.order else None

LOOK_MARK = "take look"

def sheet(paths, out, k, still=False, w=230):
    """The takes under one another, each a row of LOOK_AT frames of what may be shown of it (a picture: one). Returns the seconds of the frames, row by row."""
    import cv2, numpy as np
    rows, at = [], []
    for n, p in enumerate(paths):
        if still: v, fps, ns = [cv2.imread(p)], 1.0, [0]
        else: v, fps = _read(p); a, b = min(k["cut"]["head"], len(v) - 1), max(1, len(v) - k["cut"]["tail"]); ns = [int(round(x)) for x in np.linspace(a, max(a, b - 1), LOOK_AT)]
        fs = [cv2.resize(v[x], (w, int(w * v[x].shape[0] / v[x].shape[1])), interpolation=cv2.INTER_AREA) for x in ns]; bar = np.full((fs[0].shape[0], 46, 3), 255, np.uint8); cv2.putText(bar, str(n + 1), (8, 60), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 0, 0), 4)
        rows.append(np.hstack([bar] + fs)); at.append([x / fps for x in ns])
    h = max(r.shape[0] for r in rows); rows = [cv2.copyMakeBorder(r, 0, h - r.shape[0] + 8, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for r in rows]; cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88]); return at

def proven():
    """Has the look that chooses passed its exam (takepick.look_proven)? No take pick in the tree: no."""
    try:
        from whatifs import takepick as TP
        return bool(TP.look_proven())
    except Exception: return False

def looks_most(fmt):
    """The most looks at takes one film may ask (costguard's line): a shot's pictures, its clips, one more round, and what is bought instead. 0 while the look is not proven, and for every other form."""
    if not (F.on(fmt) and F.ordeal() and proven()): return 0
    n = F._ord().SHOTS; return n + (n if S("FELT_FREE_PICTURES_ON", bool) else 0) + (n + KIN.lib()["remakes"] if S("FELT_TRIES_ON", bool) else 0)

def eye_only(pl):
    """Why this film is for the desk's eye and is not published ('' = it may be): an ordeal, while the look that chooses its takes has not passed its exam."""
    return "one ordeal, its takes chosen by a look that has not passed its exam: for the desk's eye only" if wanted(pl) and not proven() else ""

def gate(pl, gf):
    """The gate of the finished file with that one line more (shorts2.run): what is held by it is made and kept and never handed on."""
    why = eye_only(pl); return gf if not why else dict(gf or {}, ok=False, failed=list((gf or {}).get("failed") or []) + [("take_look", why)])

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

def _window(n, fps, need, k, chained, followed, best=None, jumps=()):
    """(first frame, frame after the last one, speed) of a take of n frames for a shot of `need` seconds: the middle of what may be shown (the second of most change was no better: PART P's exam), or the piece around
    the second `best` the look named, moved off a jump code found (`jumps`: the frames before one)."""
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
    w = want * sp; a = lo if chained else hi - w if followed else min(max(lo, (float(best) * fps if best is not None else (lo + hi) / 2) - w / 2), hi - w); a = int(round(max(0.0, a)))
    if not chained and not followed and any(a <= j < a + w - 1 for j in jumps): a = min((x for x in range(int(lo), int(hi - w) + 1) if not any(x <= j < x + w - 1 for j in jumps)), key=lambda x: abs(x - a), default=a)
    return a, min(n, int(round(a + w))), sp

def _nz(t, seed): return 0.5 * math.sin(13.2 * t + seed * 1.7) + 0.3 * math.sin(29.5 * t + seed * 2.9) + 0.2 * math.sin(52.0 * t + seed * 4.3)      # a hand that shakes: three waves, -1 to 1

def _view(f, W, H, z, x, y, rot, dx, dy):
    """The code's camera on one frame: z = how close, (x, y) = the point it looks at, rot in degrees; nothing outside the picture is seen."""
    import cv2
    h, w = f.shape[:2]; k = max(W / w, H / h) * z; hx, hy = W / k / w / 2, H / k / h / 2; x, y = min(max(x, hx), 1 - hx), min(max(y, hy), 1 - hy)
    m = cv2.getRotationMatrix2D((x * w, y * h), rot, k); m[0, 2] += W / 2 - x * w + dx * W; m[1, 2] += H / 2 - y * h + dy * H
    return cv2.warpAffine(f, m, (W, H), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)

def cut(raw, out, s, W, H, followed=False, chained=False, best=None, jumps=(), lead=None, flash=None, alone=False, piece=None):
    """One take as its shot shows it, on the film's own grid (OUT_FPS): the window, the speed, the kind's camera (zoom, look, roll, shake, the blur a cut comes in with), him thrown at the lens (the other clip
    backwards, then this one), the skeleton that flashes. Returns {from, to, speed, lead_s}: frames of the take."""
    import cv2, numpy as np
    from whatifs import shorts2 as SH
    v, fps = _read(raw); k = KIN.get(s["kind"]); k["cut"] = dict(k["cut"], head=1) if alone else k["cut"]; c = s["camera"];      # alone = it goes on from one picture, not from five frames
    N = SH._frames(s); need = N / OUT_FPS; pre = []
    if lead:
        L, lf = _read(lead); sp = k["lead"]["speed"]; m = max(1, int(min(0.6 * need, (len(L) - 1) / lf / sp) * OUT_FPS)); pre = [L[min(len(L) - 1, int(round((m - 1 - j) / OUT_FPS * lf * sp)))] for j in range(m)]
    a, b, sp = piece or _window(len(v), fps, (N - len(pre)) / OUT_FPS, k, chained, followed, best=0.0 if pre else best, jumps=jumps)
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

def shot(st, raws, shots, s, clip, wd, ep, sheet, eye, W, H, worst=False):
    """This shot's piece of the film at `clip`: its free take cut to it, else a clip bought as before - from its own picture, or from the frame the clip before it was left on - looked at as the takes are, and cut the
    same way; else the shot is dropped (drop). Returns how many clips were bought (0 or 1)."""
    from whatifs import looks as LK
    i = s["i"]; chain = s.get("src") == "chain"; nxt = next((x["i"] for x in shots if x.get("after") == i and x.get("src") == "chain"), None); ends = st.setdefault("ends", {}); e = st["second"].get(str(i)) or {}
    def piece(raw, free_):
        st.setdefault("shown", {})[str(i)] = raw
        r = cut(raw, clip, s, W, H, followed=nxt in raws, chained=chain, alone=chain and (not free_ or i in st["alone"]), best=e.get("best") if free_ else None, jumps=(e.get("jumps") or ()) if free_ else (), lead=st["lead"].get(str(i)) if free_ else None,
                flash=st["changed"].get(f"{i}:flash")); s["slow"] = 1.0; ends[str(i)] = r["to"]; _save(st, wd)
    if i in raws and (not chain or s["after"] in raws):
        try: piece(raws[i], True); return 0
        except ValueError as x: log(f"Short {ep}: the free take of shot {i + 1} is not used - {x}", "WARN", ep); raws.pop(i); st["raw"].pop(str(i), None)
    raws.pop(i, None); st["raw"].pop(str(i), None); img = os.path.join(wd, f"f{i}.png"); raw = os.path.join(wd, f"raw{i}.mp4"); paid = 0      # nothing that went on from a take that is not shown is used
    if chain: last_frame(st["shown"][str(s["after"])], img, ends.get(str(s["after"])))
    try:
        LK.clip(img, LK.clip_words(s), raw, ep, sheet, seed=f"{ep}|{i}|clip"); paid = 1
        if proven():
            k = _kind(s); ref = os.path.join(wd, "man.png"); r = _pick([raw], k, ref if os.path.isfile(ref) else None, Look(s, k, ep, wd, "bought")); _file(st, wd, s, "bought", [raw], r)
            if r["i"] is None: raise RuntimeError(f"the clip bought for shot {i + 1} cannot be used either: {', '.join(r['each'][0]['why'])}")
        piece(raw, False)
    except Exception as x: drop(st, shots, s, clip, wd, ep, W, H, x, worst)
    return paid

def drop(st, shots, s, clip, wd, ep, W, H, err, worst=False):
    """A shot no maker can make is dropped, never shown faulty: the take before it goes on over its words, slowed a little at most. One a film; never the first, never the worst; no take long enough: `err` stands and the
    film is not made."""
    b = shots[s["i"] - 1] if s["i"] else None; raw = st.get("shown", {}).get(str(s["i"] - 1)); on = b is not None and b.get("src") in ("picture", "chain") and b.get("kind")
    if worst or st["dropped"] or not raw or not on or str(b["i"]) in st["lead"] or not os.path.isfile(raw): raise err
    from whatifs import shorts2 as SH
    v, fps = _read(raw); k = KIN.get(b["kind"]); chain = b["src"] == "chain"; lo = (1 if b["i"] in st["alone"] else k["cut"]["head"]) if chain else 0; n0, n1 = SH._frames(b), SH._frames(s); sp = min(1.0, (len(v) - lo) / ((n0 + n1) / OUT_FPS * fps))
    if sp < 1 / SLOW_MOST: raise err
    m = lo + int(round(n0 / OUT_FPS * fps * sp)); e = min(len(v), m + int(round(n1 / OUT_FPS * fps * sp))); out = os.path.join(os.path.dirname(clip), f"c{b['i']}.mp4"); s["camera"] = KIN.camera(KIN.get("goes-on"), b["camera"])
    cut(raw, out, b, W, H, chained=chain, piece=(lo, m, sp), flash=st["changed"].get(f"{b['i']}:flash")); cut(raw, clip, dict(s, kind="goes-on"), W, H, chained=True, piece=(m, e, sp)); s["slow"] = 1.0; st["dropped"].append(s["i"])
    st["shown"][str(s["i"])] = raw; st["ends"][str(s["i"])] = e; log(f"Short {ep}: shot {s['i'] + 1} is dropped, the one before it goes on over its words - {scrub(err)[:160]}", "WARN", ep); _save(st, wd)

def close(st, wd): _save(st, wd)
