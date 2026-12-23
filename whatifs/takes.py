"""The takes of an ordeal (D6): pictures and clips asked several times of the free machines, sifted by code, the chosen one cut to its shot; what they do not bring is bought as before. See docs/CURRENT/SYSTEM.md."""
# FELTK 4 (23 Dec 2026, FELT_MACHINE). The machines are part M's (freemotion.pictures, freemotion.clips), the pick is part P's (takepick.choose): this file only asks, keeps, chooses and cuts. Neither in the
# tree, a cell off, a stop reached or a machine that breaks = the paid road, shot by shot, and the reason in the log and on the film's record. A film starts the machines once: a second make reads takes.json.
from __future__ import annotations
import json, math, os, random, re, shutil, subprocess, zlib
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


STATE_FRAMES, FALL_S, FALL_IN = 125, 0.5, 2.4      # a clip of a state; the seconds a fall goes into the dark at the end of its shot, and how much closer it gets there
SINKS = "From the very first frame he sinks straight down and away from us, fast, his hair and his hands flung up, until he is gone out of the picture. The camera stays where it is. One continuous shot, no cut, realistic physics."      # played backwards he shoots up: no maker gave that on time (ICE_LESSONS 4)

def wanted(pl): return bool((((pl or {}).get("felt")) or {}).get("ordeal"))
def _kind(s):
    k = KIN.get(s["kind"])
    if k["id"] == "own-legs": k["tries"], k["frames"] = 2, 125; k["words"]["picture"] = F.FRAMES["own-eyes-down"]; k["words"]["move"] = LEGS_MOVE
    if s.get("state") is not None: k["cut"], k["frames"] = {"head": 9, "tail": 20}, STATE_FRAMES      # it stands on a picture of its own: cut as every clip that does
    return k
def _need(s): return float(s["end"]) - float(s["start"])
def _shots(pl, src=("picture", "chain")): return [s for s in pl["shots"] if s.get("src") in src and s.get("kind")]
def _child(pl, s): return next((x for x in pl["shots"] if x.get("after") == s["i"] and x.get("src") == "chain"), None)

def stands(): return S("FELT_STATES_ON", bool) and S("FELT_FREE_PICTURES_ON", bool)
def _root(pl, s):
    """The shot whose own picture is the base of this one: man, place and camera."""
    by = {x["i"]: x for x in pl["shots"]}
    while s.get("src") == "chain": s = by[s["after"]]
    return by[s["state"]] if s.get("state") is not None else s
def _stand(st, pl):
    """The shots whose state came home as a picture: each stands on it from here on, and hangs on no clip."""
    for s, r in [(s, _root(pl, s)["i"]) for s in _shots(pl, ("chain",)) if str(s["i"]) in (st.get("state") or {})]: s.update(src="picture", state=r); s.pop("after", None)
def _ahead(pl): q = dict(pl, shots=[dict(s) for s in pl["shots"]]); _stand({"state": {str(s["i"]): 1 for s in _shots(q, ("chain",))} if stands() else {}}, q); return q      # the plan as it is hoped to stand: what is counted before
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
def _turn(pl):
    """The shot whose first picture gets the most tries: the one the turn of the film is seen in, or the one its clip runs on from."""
    n = ((pl.get("felt") or {}).get("flip") or {}).get("shot"); by = {s["i"]: s for s in pl["shots"]}; s = by.get(n if n is not None else 1)
    while s is not None and s.get("src") == "chain": s = by.get(s.get("after"))
    return s["i"] if s else None
def _seeds(pl, s): t = KIN.lib()["picture_tries"]; return t["turn"] if s["i"] == _turn(pl) else t["scene"]
def _edits(s): t = KIN.lib()["picture_tries"]; return t["edit_later"] if stands() and s["i"] >= KIN.lib()["opening"]["clips"] else t["edit"]      # with a picture for every state the film's money goes there
def _parts(n):
    """Tries of one picture as jobs: a machine makes no more than so many of one job (freemotion.MOST_TRIES)."""
    from whatifs import freemotion as FM
    m = (getattr(FM, "MOST_TRIES", None) or {}).get("scene") or n; return [min(m, n - a) for a in range(0, n, m)]
def _tries(s, k): return KIN.lib()["opening"]["tries"] if s["i"] < KIN.lib()["opening"]["clips"] else k["tries"]

def usd(pl):
    """What this film costs on the free machines, in dollars of their credit, at the meter's measured figures (kinds.json "meter"): {pictures, clips, sum, takes} - asked before a machine is."""
    L = KIN.lib(); m, t = L["meter"], L["picture_tries"]; pl = _ahead(pl); ss = _shots(pl); own = [s for s in ss if s["src"] == "picture" and not s.get("inside") and s.get("state") is None]
    changed = sum(1 for s in ss if s.get("state") is not None) + sum(1 for s in ss if s["src"] == "picture" for x in (_kind(s)["words"].get("last"), _kind(s)["words"].get("flash"), s.get("inside")) if x); clips = [(_frames(pl, s, _kind(s)), _tries(s, _kind(s))) for s in ss] + [(k["frames"], k["tries"]) for s in ss for k in [_kind(s)] if k.get("lead")]
    n = {"scene": sum(_seeds(pl, s) for s in own), "edit": sum(_edits(s) for s in own) + changed * t["change"], "clip": sum(c for _f, c in clips) + L["remakes"]}
    p = (m["scene"]["load_s"] + n["scene"] * m["scene"]["take_s"]) * m["scene"]["usd_s"] + ((2 if changed else 1) * m["edit"]["load_s"] + n["edit"] * m["edit"]["take_s"] + sum(_edits(s) for s in own) * m["edit"]["ref_s"]) * m["edit"]["usd_s"]
    c = (2 * m["clip"]["load_s"] + (sum(f * c for f, c in clips) + L["remakes"] * FRAMES_MOST) * m["clip"]["frame_s"]) * m["clip"]["usd_s"]      # two starts: the order and its one more round
    o = (m["clip"]["load_s"] + sum(f * c for f, c in clips) * m["clip"]["frame_s"]) * m["clip"]["usd_s"]; return {"pictures": round(p, 2), "clips": round(c, 2), "order": round(o, 2), "sum": round(p + c, 2), "takes": n}      # order = the first order of the clips alone: what the pictures cost over the forecast comes out of the one more round

def used(ep):
    """Dollars this film's own starts are on record with (the free machines' tab)."""
    from whatifs import freemotion as FM
    return sum(float(r.get("usd") or 0) for r in store().rows(FM.TAB) if str(r.get("ep")) == str(ep))

def shut(ep, cell, need):
    """Why no machine is asked now ('' = it is): the cell, the two other parts, then the film's stop and the month's. A count that cannot be read is a stop."""
    if not S(cell, bool): return f"{cell} is FALSE"
    try: from whatifs import freemotion as FM, takepick as _TP      # noqa: F401
    except ImportError: return "the free machines (freemotion) or the take pick (takepick) are not in this tree"
    if FM is None or not all(callable(getattr(FM, f, None)) for f in ("pictures", "clips", "stop_usd", "used_usd", "on")): return "the free machines have no pictures(), clips() or count in this tree"
    if not FM.on(): return "the free machines have no passed proof on file, or their switch is off (FREE_MOTION_PROOF, FREE_MOTION_ON)"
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
        st["table"].append({"shot": s["i"] + 1, "what": what, "take": n + 1, "file": name, "ok": bool(e.get("ok")), "why": list(e.get("why") or []), "used": bool(r) and r.get("i") == n, "chosen": str((r or {}).get("why") or "") if (r or {}).get("i") == n else "", "second": e.get("second"), "seen": e.get("seen") or [], "refuser": e.get("refuser") or {}, "m": e.get("m") or {}})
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
    """What code says of each take (takepick.choose), then the look's order over those that can be used: {i, why, each, order (the best first)}."""
    from whatifs import takepick as TP
    r = TP.choose(paths, kind, ref=ref); each = [dict(e, why=list(e.get("why") or [])) for e in r["each"]]; i = r["i"]; why = str(r.get("why") or "")
    for e in each: e["ok"] = bool(e.get("ok")) or bool(e["why"]) and set(e["why"]) <= NOTED
    ok = [n for n, e in enumerate(each) if e["ok"]]; i = i if i in ok else ok[0] if ok else None; ok = [i] + [n for n in ok if n != i] if ok else []
    q = look([paths[n] for n in sorted(ok)]) if look and len(ok) > 1 and S("FELT_EYE_ON", bool) else None
    if q:
        at = sorted(ok); ok = [at[n] for n in q]; i = ok[0]; why = f"the look put it first of {len(ok)}" + ("; it would cut none of them into the film" if look.none else "")
        for n, f in look.faults.items(): each[at[n]]["seen"] = f
    return {"i": i, "why": why, "each": each, "order": ok}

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
def _wears(s): g = F.worn_here(s).rstrip("."); return f"He wears {g}." if g else ""
def man_words(s, k): return " ".join((MAN_ON.format(gear=F.worn_here(s).rstrip(".")), k["words"]["edit"]))
def move_words(s, k, again=False):
    """What the clip maker is asked: his move, what he wears, the kind's own words. again = the one more round: what is seen first, the first of the move alone, and that nothing else comes in - when every try of a
    round failed the order was wrong, not the luck (ICE_LESSONS)."""
    m = "; ".join(s.get("moves") or [])
    if k.get("back"): return " ".join(x for x in (_line(s["picture"]) if again else "", _wears(s), SINKS, NOBODY if again else "") if x)
    return " ".join(x for x in (*((_line(s.get("seen") or s["picture"]), _line(m.split(",")[0]), NOBODY) if again else (_line(m),)), _wears(s), k["words"]["move"]) if x)
NOBODY = "Nothing and nobody else comes into the picture."
def _seed(ep, *w): return zlib.crc32("|".join([str(ep), *(str(x) for x in w)]).encode()) % 2 ** 31

def begin(sc, pl, ep, wd, sheet, redo=None):
    """Before the first picture is bought (shorts2.make): the film's takes on record, or a new record with every scene and every scene with the man in it, two orders a film. Never raises."""
    long_ = too_short(pl)
    if long_: raise RuntimeError(f"the film is too short for its words and is not begun: {long_}")
    p = os.path.join(wd, FILE); st = {"why": "", "pics": {}, "changed": {}, "raw": {}, "lead": {}, "second": {}, "table": [], "asked": [], "taken": 0, "done": [], "alone": [], "back": [], "state": {}, "dropped": [], "shots": [s["i"] for s in _shots(pl)]}
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as f: st = json.load(f)
        for i in redo or {}:      # a shot the finished film was held for: its take is not used again, nor what was drawn from its picture
            for d in ("raw", "lead"): st[d].pop(str(i), None)
            for k in [k for k in st["changed"] if k.split(":")[0] == str(i)]: st["changed"].pop(k)
        _stand(st, pl); return st
    u = usd(pl); why = shut(ep, "FELT_FREE_PICTURES_ON", u["pictures"] + (u["order"] if S("FELT_TRIES_ON", bool) else 0.0))      # the one more round asks for itself, with what is left then (_again)
    if why: _why(st, why, ep); _save(st, wd); return st
    log(f"Short {ep}: at most USD {min(u['sum'], S('FELT_FILM_USD', float)):.2f} of the free credit for this film ({u['takes']['scene']} scenes, {u['takes']['edit']} edits, {u['takes']['clip']} clips)", "INFO", ep)
    try:
        ref = man(sheet, wd); own = [s for s in _shots(pl, ("picture",)) if not s.get("inside")]; ks = {s["i"]: _kind(s) for s in own}
        got = _ask(st, "pictures", [{"key": str(s["i"]) + (f"+{q}" if q else ""), "make": "scene", "words": scene_words(s, ks[s["i"]]), "refs": [], "seeds": c, "w": SCENE[0], "h": SCENE[1]} for s in own for q, c in enumerate(_parts(_seeds(pl, s)))], ep); base = {}
        for s in own:
            t = [p for q in range(len(_parts(_seeds(pl, s)))) for p in got.get(str(s["i"]) + (f"+{q}" if q else "")) or []]
            if t: r = _pick(t, ks[s["i"]], None, Look(sc, s, ks[s["i"]], ep, wd, "scene")); q = _file(st, wd, s, "scene", t, r); base[s["i"]] = q[r["i"]] if r["i"] is not None else None
        got = _ask(st, "pictures", [{"key": str(s["i"]), "make": "edit", "words": man_words(s, ks[s["i"]]), "refs": [base[s["i"]], ref], "seeds": _edits(s), "w": EDIT[0], "h": EDIT[1]} for s in own if base.get(s["i"])], ep)
        for s in own:
            t = got.get(str(s["i"])) or []
            if t: r = _pick(t, ks[s["i"]], ref, Look(sc, s, ks[s["i"]], ep, wd, "edit")); q = _file(st, wd, s, "edit", t, r); st["pics"][str(s["i"])] = [q[x] for x in r["order"]]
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
    u = usd(pl); m = KIN.lib()["meter"]["edit"]; jobs = []; n = KIN.lib()["picture_tries"]["change"]
    for s in _shots(pl, ("chain",)) if stands() else []:      # one base picture holds the man, the place and the camera: every state is an edit of it, never of another edit
        img = os.path.join(wd, f"f{_root(pl, s)['i']}.png")
        if os.path.isfile(img): jobs.append((s, "state", f"{_kind(s)['words']['state']} {_line(s['picture'])} {_wears(s)}", img))
    for s in _shots(pl, ("picture",)):
        w = _kind(s)["words"]; img = os.path.join(wd, f"f{s['edit'] if s.get('inside') else s['i']}.png")
        if not os.path.isfile(img): continue
        if s.get("inside"): jobs.append((s, "inside", f"{w['edit']} {_line(s.get('seen') or s['picture'])}", img))
        elif w.get("last") and s.get("last"): jobs.append((s, "last", f"{w['last']} {_line(s['last'])} {_wears(s)}", img))
        if w.get("flash"): jobs.append((s, "flash", w["flash"], img))
    if not jobs: return
    why = shut(ep, "FELT_FREE_PICTURES_ON", (m["load_s"] + len(jobs) * n * m["take_s"]) * m["usd_s"] + (u["order"] if S("FELT_TRIES_ON", bool) else 0.0))
    if why: _why(st, why, ep); _save(st, wd); return
    st["done"].append("changes")
    try:
        ref = os.path.join(wd, "man.png"); got = _ask(st, "pictures", [{"key": f"{s['i']}:{what}", "make": "edit", "words": words, "refs": [img], "seeds": n, "w": EDIT[0], "h": EDIT[1]} for s, what, words, img in jobs], ep)
        for s, what, _w, _i in jobs:
            t = got.get(f"{s['i']}:{what}") or []
            if not t: continue
            r = _pick(t, _kind(s), ref if what in ("last", "state") and os.path.isfile(ref) else None, Look(sc, s, _kind(s), ep, wd, what)); q = _file(st, wd, s, what, t, r)
            if what in ("inside", "state"): st["pics"][str(s["i"])] = [q[x] for x in r["order"]]
            if what == "state": st["state"].update({str(s["i"]): 1} if offer(st, s["i"], os.path.join(wd, f"f{s['i']}.png")) else {}); st["taken"] -= str(s["i"]) in st["state"]      # no picture any maker is paid for
            elif what != "inside" and r["i"] is not None: st["changed"][f"{s['i']}:{what}"] = q[r["i"]]
    except Exception as e: _why(st, f"{type(e).__name__} ({scrub(e)[:80]})", ep)
    _stand(st, pl); _save(st, wd)

def _job(pl, s, k, ep, wd, st, tries, name, after, first):
    f = _frames(pl, s, k); return {"key": str(s["i"]), "first": first, "after": after, "last": st["changed"].get(f"{s['i']}:last"), "words": move_words(s, k, name == "again"), "kind": k, "tries": tries, "secs": round(f / KIN.lib()["fps"], 3), "w": CLIP[0], "h": CLIP[1], "seed": _seed(ep, s["i"], name)}

def clips(st, sc, pl, ep, wd):
    """Every clip of the film in ONE order: two or three takes each, a clip that goes on from the one before in the same start. What is not there after it is asked ONE more time (_again); what is not there then is
    bought. What can be used and fits together is in st["raw"]."""
    if "clips" in st["done"]: return
    why = shut(ep, "FELT_TRIES_ON", usd(pl)["order"])
    if why: _why(st, why, ep); _save(st, wd); return
    st["done"].append("clips"); fl = (pl["felt"].get("flip") or {}).get("shot"); way = F._dict(sc.get("flip")); jobs = []; kinds = {}; fps = KIN.lib()["fps"]
    for s in _shots(pl):
        k = _kind(s); k["cut_s"] = round(_need(s), 3); img = os.path.join(wd, f"f{s['i']}.png"); chain = s["src"] == "chain"
        if fl is not None and s["i"] in (fl - 1, fl): k["way"] = str(way.get("from" if s["i"] < fl else "to") or "")
        if not chain and not os.path.isfile(img): continue
        if stands() and s["i"] == fl and k.get("way") == "up" and not k.get("lead") and not k["words"].get("last") and not chain and _child(pl, s) is None: k["back"], k["way"] = True, "down"; st["back"].append(s["i"])
        kinds[s["i"]] = k; jobs.append(_job(pl, s, k, ep, wd, st, _tries(s, k), "clip", str(s["after"]) if chain else None, None if chain else img))
        if k.get("lead"): lk = dict(k, way="", cut_s=None); jobs.append(dict(jobs[-1], key=f"{s['i']}:lead", after=None, first=img, last=None, words=k["lead"]["move"], kind=lk, tries=k["tries"], secs=round(k["frames"] / fps, 3), seed=_seed(ep, s["i"], "lead")))
    try:
        ref = os.path.join(wd, "man.png"); ref = ref if os.path.isfile(ref) else None; got = _ask(st, "clips", jobs, ep); _take_in(st, sc, pl, got, kinds, ref, ep, wd, "clip", {})
        for s in _shots(pl):
            t = got.get(f"{s['i']}:lead") or []
            if t:
                r = _pick(t, dict(kinds[s["i"]], way="", cut_s=None), ref); q = _file(st, wd, s, "lead", t, r)
                if r["i"] is not None: st["lead"][str(s["i"])] = q[r["i"]]
        _again(st, sc, pl, kinds, ref, ep, wd)
    except Exception as e: _why(st, f"{type(e).__name__} ({scrub(e)[:80]})", ep)
    _save(st, wd); log(f"Short {ep}: {says(st)}", "INFO", ep)

def _take_in(st, sc, pl, got, kinds, ref, ep, wd, what, alone, old=None):
    """The takes of one order looked at, filed and chosen, a shot after the one it goes on from. `alone` = {shot: the picture it was started from} for a clip that goes on from a take that was already there.
    `old` = {shot: the take it has and the second question refused}: it stands first among the new ones and is ranked with them."""
    used_ = {}
    for s in _shots(pl):
        i = str(s["i"]); t = got.get(i) or []; k = kinds.get(s["i"])
        if not t: continue
        t = [(old or {})[i], *t] if i in (old or {}) else t
        r = _pick(t, k, ref, Look(sc, s, k, ep, wd, what))
        if s["src"] == "chain" and s["i"] not in alone:      # only a take that goes on from the one shown before it
            a = str(s["after"])
            for p, e in zip(t, r["each"]):
                if e["ok"] and not (a in used_ and _whose(got[a], p) == used_[a]): e["ok"] = False; e["why"].append("does not go on from the take used before it")
            if r["i"] is not None and not r["each"][r["i"]]["ok"]: r["i"] = next((n for n in r["order"] if r["each"][n]["ok"]), None)
        nxt = _child(pl, s); after = got.get(str(nxt["i"])) if nxt else None; own = [_whose(t, p) for p in after or []]
        if after and r["i"] is not None and r["i"] not in own:      # the machine went on from another take of this shot: that one, when it can be used too
            r["i"] = next((n for n in r["order"] if r["each"][n]["ok"] and n in own), r["i"])
        no = False
        if r["i"] is not None and what == "clip" and S("FELT_REFUSE_ON", bool): no, r["each"][r["i"]]["refuser"] = refuse(t[r["i"]], k, wish(s, k), Look(sc, s, k, ep, wd, what))
        q = _file(st, wd, s, what, t, r)
        if r["i"] is not None: used_[i] = r["i"]; st["raw"][i] = q[r["i"]]; st["second"][i] = {"jumps": (r["each"][r["i"]].get("m") or {}).get("jumps") or []}; st["alone"] += [s["i"]] if s["i"] in alone and not (i in (old or {}) and r["i"] == 0) else []
        if no and nxt is None: st.setdefault("refused", []).append(s["i"])      # a take the next shot goes on from is kept: a new one would tear that shot off

def _again(st, sc, pl, kinds, ref, ep, wd):
    """ONE more round for the shots without a take, then for those whose take the second question refused (a refused take is never lost: it is ranked with the new ones), inside the same money (kinds.json "remakes":
    so many takes over all of them), new seeds; what goes on from one without a take is asked again with it."""
    miss = [s for s in _shots(pl) if s["i"] in kinds and str(s["i"]) not in st["raw"]] + [s for s in _shots(pl) if s["i"] in (st.get("refused") or []) and str(s["i"]) in st["raw"]]; L = KIN.lib(); jobs = []; alone = {}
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
    _take_in(st, sc, pl, _ask(st, "clips", jobs, ep), kinds, ref, ep, wd, "again", alone, {str(s["i"]): st["raw"][str(s["i"])] for s in miss if str(s["i"]) in st["raw"]})

# ------------------------------------------------------------------ the look that ranks (the desk, 23 Dec: BRIEFS/EYE_EXAM.md - the question is the one that was measured, only its film, man, clothes and shot are
# this film's. It puts a good take first more often than luck does, its marks throw nothing out and its "none" is only written down: it cannot refuse)
LOOK_AT, SHEET_MOST, SIDE_MOST = 9, 6, 1990      # frames of a clip on a sheet; takes on a sheet; pixels a side
MOVING = ("clip", "again", "bought", "lead")
LOOK_SYSTEM = "You see takes of one shot and say what you see. Answer with one line of strict JSON and nothing else."
LOOK_ASKS = """You choose between takes made by an AI for one shot of a short vertical film. The film: {film} You see ONE sheet. Answer only from what you see on it.

THE SHOT: {wish}
THE MAN: {man}
THE SHEET: takes named {names}. {sheet}

STEP 1. For EVERY take answer these questions with yes or no. Write down only the names answered yes.
- other_man: is it clearly another man or another face than the man named above, or does his face turn into another one?
- broken_body: is a body, face or hand broken: a part missing, doubled, melted, bent as no body bends, grown into another thing?
- wrong_thing: is the main thing of the shot missing or drawn as something else, or is there a thing that does not belong in it?
- wrong_way: does he, or the world around him, move the wrong way for this shot? (clips only)
- still: does almost nothing move from frame to frame? (clips only)
- posed: does he pose like a model for a photo instead of being in it?
- wrong_gear: are clothes or gear wrong where they are seen? Right is: {gear}.
- ugly_colour: is there a false or ugly colour, such as lipstick, paint-like skin or burnt colours?

STEP 2. Rank ALL takes, best first: first the take you would cut into the film. In this order:
1. It shows the shot as asked, clear at first sight.
2. It has no fault a viewer would notice. A fault in the main thing or in his body weighs most, a small one at the edge least. Of a clip only its best 1 to 3 seconds are used: a fault outside them does not count.
3. Between takes equal so far: the one where wind, water, ice or force is seen to act most on his body, hair and clothes; without a man in it, the one that looks most like a real photo.
If you would cut none of them into the film, set none_usable to true, and rank them all the same.

ANSWER with one line of strict JSON and nothing else:
{{"sheet":"{name}","faults":{{"A":["wrong_gear"],"B":[]}},"rank":["B","A"],"none_usable":false}}"""
CLIP_SHEET = "A clip sheet has one row a take: 9 frames in time order from left to right, the second written small under each."
PICTURE_SHEET = "A picture sheet has one picture a take."
HIS_FACE = "as in the reference picture."
NO_FACE = "his face is not in this shot."
STAND_IN = "another man stands in for him in these pictures and is changed for him later: his face and his hair are no fault."

def wish(s, k, still=False):
    """THE SHOT in plain words: the picture, what moves, how it ends, and the kind's own line - what must be seen, what is wrong in it."""
    if k.get("back"): s = dict(s, moves=[SINKS.split(". ")[0]])      # he is seen sinking: the clip is turned round afterwards
    return " ".join(x for x in (_line(s.get("seen") if s.get("inside") else s["picture"]), "" if still else _line("; ".join(s.get("moves") or [])), _line("At its end: " + str(s["last"])) if s.get("last") and not still else "", k["eye"]) if x)

# THE SECOND QUESTION (BRIEFS/EYE_EXAM.md 2, the desk, 23 Dec): asked of the take that won. As a gate it FAILED its exam (it refuses 71 of 100 faulty takes and 26 of 100 good ones; the bar was 15), so only ONE of
# its answers orders anything, one more round, and the refused take is ranked with the new ones. Its words are the measured ones; the film, the man, the shot and how the take is shown are this film's.
REFUSE_ROLE, ORDERS = "take_refuse", "foreign_thing"
REFUSE_ASKS = """You check ONE take made by an AI for one shot of a short vertical film: {film} Think of a viewer who sees it once, at full speed, on a phone.

THE SHOT: {wish}
THE MAN: {man}
THE SHEET: a clip is shown as 12 frames in time order, row by row, the second under each. After it two of its frames are shown large. Blur and grain in the small frames are no fault.

FIRST write "seen": what a stranger who does not know the shot would say he sees, and in a clip what happens from first to last frame. At most 15 words.
THEN answer each question with yes or no. Yes only if the viewer would notice it without searching. Of a clip only its best 2 seconds in a row are used: yes only if no 2 seconds are free of it.
- main_thing_wrong: compare "seen" with THE SHOT. Is the main thing missing, or would the stranger call it something else? Storm cloud must look like soft cloud: yes if it looks like rock, a canyon, a waterfall, smoke, an explosion or a mushroom cloud. Water, ice, smoke and light must come from where they come in nature: yes if they shoot out of his mouth or head or trail behind him like a rocket. He must be where the shot puts him and in its danger: yes if he stands on the ground, or sits on or clings to a bare pole.
- man_too_far: the shot shows him from outside, and from head to foot, without the parachute, he is less than a twentieth of the height of the picture (in a clip: in most frames)?
- broken_body: is a face, hand, arm or leg missing, doubled, melted, turned to smoke, grown into something, or bent as no body bends? (glass, bones or ice that the shot asks for are no fault)
- other_man: is he another man than the one named above: another face, much older, a long beard?
- wrong_way: does he, or the world around him, move against the shot, such as sinking where he should be pulled up, or towards us where he should be torn away? (clips only)
- still: does he hang there with almost nothing happening to him? (clips only)
- foreign_thing: does something stand in it that does not belong and catches the eye: a bar or handle over his head, a second man or parachute, an object out of nowhere, writing?
NOT asked, never a reason to cut: colour of lips or skin, a colour cast, clothes, a sleeve, the shape of the parachute, a strange far background. Those are mended later.
LAST: would you have to cut this take out of the film because of a yes above? Yes or no. Name the one fault that weighs most, or "none".

ANSWER with one line of strict JSON and nothing else:
{{"take":"{name}","seen":"<at most 15 words>","yes":["main_thing_wrong"],"cut":"yes","fault":"main_thing_wrong"}}"""

def refuse(path, kind, wish, by):
    """The second question, on the winner of a shot (`by` = the look at this shot): (does it order one more round, {seen, yes, cut, fault} for the row). Only a thing that does not belong in the picture orders one;
    an answer nobody can read, or a look that breaks, orders nothing."""
    from whatifs import models as M
    try:
        import cv2
        name = f"winner_{by.s['i'] + 1}"; d = os.path.join(by.wd, FOLDER); os.makedirs(d, exist_ok=True); img = os.path.join(d, name + ".jpg"); v, fps = _read(path); one(v, fps, img); big = []
        for n, q in enumerate((0.33, 0.67)): big.append(os.path.join(d, f"{name}_{n + 1}.jpg")); f = v[int(q * (len(v) - 1))]; h = min(1280, f.shape[0]); cv2.imwrite(big[-1], cv2.resize(f, (int(f.shape[1] * h / f.shape[0]), h), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 92])
        man = os.path.join(by.wd, "man.png"); text = REFUSE_ASKS.format(film=by.film(), wish=wish, man=HIS_FACE if _faced(by.s, kind) else NO_FACE, name=name)
        r = M.ask_watch(REFUSE_ROLE, LOOK_SYSTEM, text, ([{"label": "THE MAN", "frames": [man]}] if os.path.isfile(man) else []) + [{"label": "THE SHEET", "frames": [img]}, {"label": "LARGE", "frames": big}], max_tokens=900, think=2500, waits=(30,), episode=by.ep, caption="{label}:")
        if not isinstance(r, dict) or not isinstance(r.get("yes"), list): raise ValueError("its answer cannot be read")
        yes = [str(w)[:20] for w in r["yes"]][:8]; return ORDERS in yes, {"seen": " ".join(str(r.get("seen") or "").split())[:160], "yes": yes, "cut": str(r.get("cut") or "")[:5], "fault": str(r.get("fault") or "")[:20]}
    except Exception as e: log(f"Short {by.ep}: the second question on the take of shot {by.s['i'] + 1} gave no answer ({type(e).__name__}: {scrub(e)[:120]}) - the take stands", "WARN", by.ep); return False, {}

def one(v, fps, out, n=12, cols=4, w=316):
    """One take alone on a sheet: n frames from its first to its last, row by row, the second under each."""
    import cv2, numpy as np
    h = int(w * v[0].shape[0] / v[0].shape[1]); cells = []
    for x in (int(round(q)) for q in np.linspace(0, len(v) - 1, n)): c = np.full((h + 22, w + 4, 3), 255, np.uint8); c[:h, :w] = cv2.resize(v[x], (w, h), interpolation=cv2.INTER_AREA); cv2.putText(c, f"{x / fps:.1f}", (4, h + 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1); cells.append(c)
    im = np.vstack([np.hstack(cells[a:a + cols]) for a in range(0, n, cols)]); k = min(1.0, SIDE_MOST / max(im.shape[:2])); cv2.imwrite(out, cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im, [cv2.IMWRITE_JPEG_QUALITY, 90])

def _dead(path, kind):
    """What makes a bought clip no clip of this film, by code alone (takepick.code: it cannot be read, stands still, is black, another scene is in it); "" = it can be used."""
    try: from whatifs import takepick as TP
    except ImportError: return ""
    e = TP.code(path, kind) or {}; return "" if e.get("ok") else ", ".join(w for w in e.get("why") or [] if w not in NOTED)

def _faced(s, k):
    """Is his face in this shot, by its own words?"""
    return k["view"] not in ("inside", "own-eyes-down", "black") and bool(re.search(r"\b(?:face|mouth|eyes?|head|jaw|chin|lips|brows?|lashes|teeth|cheeks?)\b", f"{s.get('picture') or ''} {' '.join(s.get('moves') or [])}", re.I))

class Look:
    """The look at one shot's takes: the places of the takes, the best first, or None when no answer can be read (then code's choice stands). `faults` = what it marked, by place; `none` = it would cut none of them."""
    def __init__(self, sc, s, k, ep, wd, what): self.sc, self.s, self.k, self.ep, self.wd, self.what, self.none, self.faults, self.n = sc, s, k, ep, wd, what, False, {}, 0; self.still = what not in MOVING; self.wish = wish(s, k)
    def __call__(self, paths):
        r = random.Random(_seed(self.ep, self.s["i"], self.what)); at = list(range(len(paths))); r.shuffle(at)
        try:
            parts = [at[a::math.ceil(len(at) / SHEET_MOST)] for a in range(math.ceil(len(at) / SHEET_MOST))]; got = [self._sheet(paths, p) for p in parts]
            if len(got) == 1: return got[0]
            keep = 2 if self.still else 1; last = [n for q in got for n in q[:keep]]; r.shuffle(last); top = self._sheet(paths, last); return top + [n for q in got for n in q[keep:]]      # more sheets than one: a final between their best
        except Exception as e: log(f"Short {self.ep}: the look at the takes of shot {self.s['i'] + 1} gave no answer ({type(e).__name__}: {scrub(e)[:120]}) - code's choice stands", "WARN", self.ep); self.none, self.faults = False, {}; return None
    def film(self): return f"{_line(self.sc.get('title')).replace('?.', '?')} One man; {' '.join(str(F._dict(self.sc.get('ordeal')).get('what') or '').split()).rstrip('.')}."
    def _sheet(self, paths, at):
        from whatifs import models as M
        self.n += 1; name = f"sheet_{self.s['i'] + 1}_{self.what}{'_' + str(self.n) if self.n > 1 else ''}.jpg"; img = os.path.join(self.wd, FOLDER, name); os.makedirs(os.path.dirname(img), exist_ok=True); sheet([paths[n] for n in at], img, self.still)
        names = [chr(65 + n) for n in range(len(at))]; man = os.path.join(self.wd, "man.png"); f = _faced(self.s, self.k)
        with open(img + ".json", "w", encoding="utf-8") as h: json.dump(dict(zip(names, at)), h)      # which take each letter was: for the next try
        text = LOOK_ASKS.format(film=self.film(), wish=wish(self.s, self.k, self.still), man=STAND_IN if self.what == "scene" and f else HIS_FACE if f else NO_FACE, names=", ".join(names),
                                sheet=PICTURE_SHEET if self.still else CLIP_SHEET, gear=F.worn_here(self.s).rstrip("."), name=name[:-4])
        views = ([{"label": "THE MAN", "frames": [man]}] if os.path.isfile(man) else []) + [{"label": "THE SHEET", "frames": [img]}]
        r = M.ask_watch(LOOK_ROLE, LOOK_SYSTEM, text, views, max_tokens=900, think=2500, waits=(30,), episode=self.ep, caption="{label}:"); q = r.get("rank") if isinstance(r, dict) else None
        if not isinstance(q, list) or sorted(map(str, q)) != names: raise ValueError(f"its order is {str(q)[:60]}, asked for {names}")
        self.none = r.get("none_usable") is True; fs = r.get("faults") if isinstance(r.get("faults"), dict) else {}
        for x, n in zip(names, at): self.faults[n] = [str(w)[:20] for w in fs.get(x) or []][:8] if isinstance(fs.get(x), list) else []
        return [at[names.index(x)] for x in q]

LOOK_ROLE = "take_look"

def sheet(paths, out, still=False):
    """At most SHEET_MOST takes on one sheet, named A, B, C ...: a clip is a row of LOOK_AT frames from its first to its last with the second under each, a picture stands alone."""
    import cv2, numpy as np
    big = [[cv2.imread(p)] if still else None for p in paths]; secs = [[""]] * len(paths)
    if not still:
        for n, p in enumerate(paths): got, _n, fps = few(p, lambda m, _f: [round(x) for x in np.linspace(0, m - 1, LOOK_AT)]); ns = [x for x, _g in got]; big[n] = [g for _x, g in got]; secs = secs[:n] + [[f"{x / fps:.1f}" for x in ns]] + secs[n + 1:]
    cols = min(3, len(paths)) if still else 1; rows = math.ceil(len(paths) / cols); one = (SIDE_MOST - 8) // cols; ra = max(b[0].shape[0] / b[0].shape[1] for b in big); w = int(min(562 if still else 210, (one - 40) / (1 if still else LOOK_AT), (SIDE_MOST / rows - 24) / ra)); h = int(w * ra); cells = []
    for n, b in enumerate(big):
        c = np.full((h + 22, 40 + w * len(b), 3), 255, np.uint8); cv2.putText(c, chr(65 + n), (6, 34), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 0), 3)
        for j, f in enumerate(b): g = cv2.resize(f, (w, min(h, int(w * f.shape[0] / f.shape[1]))), interpolation=cv2.INTER_AREA); c[:g.shape[0], 40 + j * w:40 + (j + 1) * w] = g; cv2.putText(c, secs[n][j], (44 + j * w, h + 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
        cells.append(c)
    while len(cells) % cols: cells.append(np.full_like(cells[0], 255))
    cv2.imwrite(out, np.vstack([np.hstack(cells[r * cols:(r + 1) * cols]) for r in range(rows)]), [cv2.IMWRITE_JPEG_QUALITY, 90])

def proven():
    """Has the look that chooses passed its exam (takepick.look_proven)? No take pick in the tree: no."""
    try:
        from whatifs import takepick as TP
        return bool(TP.look_proven())
    except Exception: return False

def looks_most(fmt):
    """The most looks at takes one film may ask (costguard's line): each own picture's scenes, the man put on, the pictures changed, the clips, one more round. 0 with its cell off, with the free machines off (one take
    has no order), and for every other form."""
    if not (F.on(fmt) and F.ordeal() and S("FELT_EYE_ON", bool)): return 0
    n, t = F._ord().SHOTS, KIN.lib()["picture_tries"]; own = n // 2; one = lambda q: 1 if q <= SHEET_MOST else math.ceil(q / SHEET_MOST) + 1
    return ((own - 1) * one(t["scene"]) + one(t["turn"]) + own * one(t["edit"]) + own + (n - own if stands() else 0) if S("FELT_FREE_PICTURES_ON", bool) else 0) + (n + KIN.lib()["remakes"] // (1 if S("FELT_REFUSE_ON", bool) else 2) if S("FELT_TRIES_ON", bool) else 0)

def refusals_most(fmt):
    """The most second questions one film may ask: one a shot, on its winner. 0 with its cell off, without the free clips, and for every other form."""
    return F._ord().SHOTS if F.on(fmt) and F.ordeal() and S("FELT_REFUSE_ON", bool) and S("FELT_TRIES_ON", bool) else 0

def eye_only(pl):
    """Why this film is for the desk's eye and is not published ('' = it may be): an ordeal, while the look that chooses its takes has not passed its exam."""
    return "one ordeal, its takes chosen by a look that has not passed its exam: for the desk's eye only" if wanted(pl) and not proven() else ""

def gate(pl, gf):
    """The gate of the finished file with that one line more (shorts2.run): what is held by it is made and kept and never handed on."""
    why = eye_only(pl); return gf if not why else dict(gf or {}, ok=False, failed=list((gf or {}).get("failed") or []) + [("take_look", why)])

# ------------------------------------------------------------------ frames
def few(path, pick):
    """([(number, frame)] for the numbers pick(how many, frames a second) names, how many, frames a second) of a clip, one frame held at a time beside them: a whole film is more than a machine holds."""
    import cv2
    cap = cv2.VideoCapture(str(path)); fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if n < 1:      # its header does not say: counted
        n = 0
        while cap.grab(): n += 1
        cap.release(); cap = cv2.VideoCapture(str(path))
    n = max(1, n); ns = [min(n - 1, max(0, int(x))) for x in pick(n, fps)]; got, i, f = {}, 0, None
    while i <= max(ns, default=0):
        ok, g = cap.read()
        if not ok: break
        f = g
        if i in ns: got[i] = f
        i += 1
    cap.release()
    if f is None: raise ValueError(f"{os.path.basename(str(path))} holds no picture")
    return [(x, got.get(x, f)) for x in ns], n, fps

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

def _window(n, fps, need, k, chained, followed, start=False, jumps=(), end=False):
    """(first frame, frame after the last one, speed) of a take of n frames for a shot of `need` seconds: the middle of what may be shown (the second of most change was no better: PART P's exam), its beginning
    (`start`), moved off a jump code found (`jumps`: the frames before one)."""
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
    w = want * sp; a = lo if chained else hi - w if followed or end else lo if start else min(max(lo, (lo + hi) / 2 - w / 2), hi - w); a = int(round(max(0.0, a)))
    if not chained and not followed and not end and any(a <= j < a + w - 1 for j in jumps): a = min((x for x in range(int(lo), int(hi - w) + 1) if not any(x <= j < x + w - 1 for j in jumps)), key=lambda x: abs(x - a), default=a)
    return a, min(n, int(round(a + w))), sp

def _nz(t, seed): return 0.5 * math.sin(13.2 * t + seed * 1.7) + 0.3 * math.sin(29.5 * t + seed * 2.9) + 0.2 * math.sin(52.0 * t + seed * 4.3)      # a hand that shakes: three waves, -1 to 1

def _view(f, W, H, z, x, y, rot, dx, dy):
    """The code's camera on one frame: z = how close, (x, y) = the point it looks at, rot in degrees; nothing outside the picture is seen."""
    import cv2
    h, w = f.shape[:2]; k = max(W / w, H / h) * z; hx, hy = W / k / w / 2, H / k / h / 2; x, y = min(max(x, hx), 1 - hx), min(max(y, hy), 1 - hy)
    m = cv2.getRotationMatrix2D((x * w, y * h), rot, k); m[0, 2] += W / 2 - x * w + dx * W; m[1, 2] += H / 2 - y * h + dy * H
    return cv2.warpAffine(f, m, (W, H), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)

def _dark(f):
    """The darkest place in the middle of a frame, as shares of its width and height: where a fall goes."""
    import cv2, numpy as np
    g = cv2.GaussianBlur(cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (45, 80)), (0, 0), 4); y, x = np.unravel_index(int(g[12:68, 7:38].argmin()), (56, 31)); return (x + 7.5) / 45, (y + 12.5) / 80

def cut(raw, out, s, W, H, followed=False, chained=False, jumps=(), lead=None, flash=None, alone=False, piece=None, back=False):
    """One take as its shot shows it, on the film's own grid (OUT_FPS): the window, the speed, the kind's camera (zoom, look, roll, shake, the blur a cut comes in with), him thrown at the lens (the other clip
    backwards, then this one), the skeleton that flashes. Returns {from, to, speed, lead_s}: frames of the take."""
    import cv2, numpy as np
    from whatifs import shorts2 as SH
    v, fps = _read(raw); k = _kind(s); k["cut"] = dict(k["cut"], head=1) if alone else k["cut"]; c = s["camera"]
    if back: v = v[::-1]; k["cut"] = {"head": k["cut"]["tail"], "tail": 1}; jumps = [len(v) - 2 - j for j in jumps]      # he sank: turned round he shoots up, and ends on the picture he was made from
    # alone = it goes on from one picture, not from five frames
    N = SH._frames(s); need = N / OUT_FPS; pre = []
    if lead:
        L, lf = _read(lead); sp = k["lead"]["speed"]; m = max(1, int(min(0.6 * need, (len(L) - 1) / lf / sp) * OUT_FPS)); pre = [L[min(len(L) - 1, int(round((m - 1 - j) / OUT_FPS * lf * sp)))] for j in range(m)]
    a, b, sp = piece or _window(len(v), fps, (N - len(pre)) / OUT_FPS, k, chained, followed, start=bool(pre), jumps=jumps, end=back)
    src = pre + [v[min(b - 1, a + int(j * (b - a) / max(1, N - len(pre))))] for j in range(N - len(pre))]
    if followed: src[-1] = v[b - 1]
    q = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(OUT_FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    fl = cv2.imread(flash) if flash else None; sd = int(s.get("take") or 0) * 3 + 1; (z0, z1), (p0, p1), (r0, r1), st = c["zoom"], c["look"], c["roll"], c["shake"]
    m_ = min(N - 1, int(FALL_S * OUT_FPS)); dk = _dark(src[-1]) if s.get("fall") else None
    try:
        for j, f in enumerate(src):
            u = j / max(1, N - 1); e = u * u * (3 - 2 * u); t = float(s["start"]) + j / OUT_FPS
            cam = (z0 * (z1 / z0) ** u, p0[0] + (p1[0] - p0[0]) * e, p0[1] + (p1[1] - p0[1]) * e, 1.6 * st * _nz(t, sd) * 0.6 + r0 + (r1 - r0) * u, 0.006 * st * _nz(t, sd + 7), 0.006 * st * _nz(t, sd + 13)); im = _view(f, W, H, *cam)
            if s.get("fall") and j >= N - m_: q_ = ((j - N + m_ + 1) / m_) ** 2; im = (_view(f, W, H, cam[0] * (1 + FALL_IN * q_), cam[1] + (dk[0] - cam[1]) * q_, cam[2] + (dk[1] - cam[2]) * q_, *cam[3:]) * (1 - 0.94 * q_)).astype(np.uint8)
            al = float((k.get("flash") or {}).get(str(j), 0)) if fl is not None else 0.0
            if al: im = cv2.addWeighted(_view(fl, W, H, *cam), al, im, 1 - al, 0)
            bl = int(c["blur"] * H / 1920 * (1 - j / 6)) if j < 6 and s["i"] and not chained else 0
            q.stdin.write((cv2.blur(im, (1, bl)) if bl > 1 else im).astype(np.uint8).tobytes())
    finally: q.stdin.close(); q.wait(300)
    if q.returncode: raise RuntimeError("ffmpeg did not write the cut")
    return {"from": a, "to": b, "speed": round(sp, 3), "back": back, "lead_s": round(len(pre) / OUT_FPS, 3)}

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
        r = cut(raw, clip, s, W, H, followed=nxt in raws, chained=chain, alone=chain and (not free_ or i in st["alone"]), jumps=(e.get("jumps") or ()) if free_ else (), lead=st["lead"].get(str(i)) if free_ else None,
                flash=st["changed"].get(f"{i}:flash"), back=free_ and i in (st.get("back") or [])); s["slow"] = 1.0; ends[str(i)] = r["to"]; _save(st, wd)
    if i in raws and (not chain or s["after"] in raws):
        try: piece(raws[i], True); return 0
        except ValueError as x: log(f"Short {ep}: the free take of shot {i + 1} is not used - {x}", "WARN", ep); raws.pop(i); st["raw"].pop(str(i), None)
    raws.pop(i, None); st["raw"].pop(str(i), None); img = os.path.join(wd, f"f{i}.png"); raw = os.path.join(wd, f"raw{i}.mp4"); paid = 0      # nothing that went on from a take that is not shown is used
    if chain: last_frame(st["shown"][str(s["after"])], img, ends.get(str(s["after"])))
    try:
        LK.clip(img, LK.clip_words(s), raw, ep, sheet, seed=f"{ep}|{i}|clip"); paid = 1
        dead = _dead(raw, _kind(s))
        if dead: raise RuntimeError(f"the clip bought for shot {i + 1} cannot be used either: {dead}")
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
