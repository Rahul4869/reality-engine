"""ONE SMALL LIBRARY FOR EVERY PAINTED SHOT: place, living, poses and the pieces of the sky, all by the second t, joined to one plan. See docs/CURRENT/SYSTEM.md."""
# from whatifs.paintshot import *;  film([place("street.png"), piece("sky", ...), living("man.png", green=1, hair={...}, breath=[x, y], eyes=[...]), poses({...}, {...}), piece("hit", ...)], secs=3, camera={...}, light=[...], blink=[1.2])
# python -m whatifs.paintshot PLAN.json OUT_FOLDER [from to | n,n,n]
import math, re, sys
from whatifs.paintlive import layer, main                                                                     # noqa: F401
from whatifs.skyfx import PIECES


def place(pic, near=0, moves=(), **k):
    """The place without its figure, behind everything (near 0) or before it (near over 1)."""
    return {"pic": pic, "near": near, "fields": list(moves), **k}


def living(pic, near=.6, green=0, magenta=0, mask=None, hair=None, cloth=None, breath=None, eyes=(), moves=(), size=1, shift=(0, 0), dots=()):
    """A figure that stands and lives: hair and cloth {"still": polygon, "in": polygon, amp, f} swing inside "in" and outside what stands still; breath [x, y] is the middle of the chest; eyes are lids {"up", "low", "skin"}."""
    F = [{"kind": "wave", "r": .17, "amp": .0085, "f": .85, "len": .17, "lean": [-.012, -.004], **hair}] if hair else []; F += [{"kind": "wave", "r": .2, "amp": .006, "f": .7, "len": .22, **cloth}] if cloth else []
    if breath: F += [{"kind": "swell", "at": list(breath[:2]), "r": [.16, .14], "k": .01, "when": {"f": .29}}, {"kind": "pull", "at": list(breath[:2]), "r": [.2, .14], "d": [0, -.002], "when": {"f": .29}}]
    return {"pic": pic, "near": near, "size": size, "shift": list(shift), "fields": F + list(moves), "lids": list(eyes), "dots": list(dots), **({"green": 1} if green else {}), **({"magenta": 1} if magenta else {}), **({"mask": mask} if mask else {})}


def stand(pic, path, near=.5, pin=(.5, .5), **k):
    """A thing or a figure that stands or goes: path [[t, x, y, how many pictures high, degrees], ...]; pin is the place in the painting that stands there; cell [i, n] takes one field of a sheet."""
    return {"pic": pic, "near": near, "path": path, "pin": list(pin), **k}


def poses(*p, near=.5):
    """One being in painted poses: two to eight pictures, each with its own time t; the reader refuses more than eight."""
    return {"near": near, "poses": list(p)}


def change(frm, to, way="left", at=1.0, secs=0.6, near=0):
    """One place that turns into another: from lives until at, then a ragged front (left, right, up or burst) runs over it in secs and to lives on."""
    mk = lambda x: dict(x) if isinstance(x, dict) else place(x, near=near)
    return {"near": near, "change": {"from": mk(frm), "to": mk(to), "way": str(way), "at": float(at), "secs": float(secs)}}


def piece(name, **k): assert name in PIECES, f"no piece {name}: {', '.join(PIECES)}"; return {"piece": name, **k}


def force(pic, path, go=None, end="hit", say=False, **k):
    """An unseen force: front, lit body, rushing close-up and shouted word along a path of [x, y, size] points."""
    out = {"pic": pic, "force": str(k.get("force") or ""), "path": [list(p) for p in path],
           "go": [float(x) for x in (go or [0.0, 1.0])], "end": str(end), "say": bool(say), "green": 1}
    if isinstance(k.get("pics"), dict): out["pics"] = dict(k["pics"])
    for key in ("near", "size", "shift", "seed", "seed_close"):
        if key in k: out[key] = k[key]
    return out


def blinks(at, down=.12, stay=.05, up=.18):
    """Seconds at which the eyes close and open again, as the keys of "shut"."""
    return [[0, 0]] + [k for t in at for k in ([t, 0], [t + down, 1], [t + down + stay, 1], [t + down + stay + up, 0])]


def view(t, layers=None, camera=None, look=None, soft=None, sparks=None, light=None, fine=None):
    """One view of a film from second t on: its own layers, or a closer look [x, y, how many times] into the same picture (fine: at most so many times finer it is drawn for it, 1.1 if not said); soft [n, r] puts the first n layers out of focus. The clock runs on, so one sound can lie under all views."""
    return {"t0": t, **{k: v for k, v in (("layers", layers), ("cam", camera), ("look", look), ("soft", soft), ("sparks", sparks), ("sweep", light), ("fine", fine)) if v is not None}}


def film(layers, secs, camera=None, light=(), blink=(), shut=None, rain=None, sparks=(), shade=None, w=1920, h=1080, fps=60, cuts=(), held=0):
    assert not cuts or cuts[0]["t0"] == 0 and all(a["t0"] < b["t0"] < secs for a, b in zip(cuts, cuts[1:])), "the first view starts at 0, the others follow in order"
    hd = float(held or 0)
    return {**({"cuts": list(cuts)} if cuts else {}), "w": w, "h": h, "fps": fps, "secs": secs, "layers": list(layers), "cam": camera or {"push": [1.02, 1.08]}, "sweep": list(light), "sparks": list(sparks), "shut": shut or blinks(blink), **({"held": hd} if hd != 0 else {}), **({"rain": rain} if rain else {}), **({"shade": shade} if shade else {})}


SHIVER = re.compile(r"\b(shiver(?:s|ed|ing)?|trembl(?:e|es|ed|ing)|cold|freezing|fever(?:ish)?|fear(?:ful)?|afraid|scared|terrified)\b", re.I)


def _word_text(v):
    if isinstance(v, str): return v
    if isinstance(v, dict): return " ".join(_word_text(x) for x in v.values())
    if isinstance(v, (list, tuple)): return " ".join(_word_text(x) for x in v)
    return str(v) if v is not None and not isinstance(v, (int, float, bool)) else ""


def _shows_being(L):
    if not isinstance(L, dict) or "piece" in L or "force" in L: return False
    if any(k in L for k in ("poses", "path", "alive", "face", "stride")): return True
    if "pic" not in L: return False
    if any(k in L for k in ("lids", "dots", "shift", "green", "magenta", "mask", "speaks")): return True
    return "near" not in L


def _layer_field_list(L):
    out = []
    if isinstance(L, dict):
        for k in ("fields", "moves"):
            if isinstance(L.get(k), list): out += [f for f in L[k] if isinstance(f, dict)]
        for q in L.get("poses") or []:
            if isinstance(q, dict):
                for k in ("fields", "moves"):
                    if isinstance(q.get(k), list): out += [f for f in q[k] if isinstance(f, dict)]
        if isinstance(L.get("change"), dict):
            for q in L["change"].values():
                if isinstance(q, dict): out += _layer_field_list(q)
    return out


def _offence(f, L):
    kind = str(f.get("kind") or "")
    wh = f.get("when") if isinstance(f.get("when"), dict) else {}
    if "shake" in wh and wh["shake"] not in (0, None, False): return "shake"
    if "shake" in f and f["shake"] not in (0, None, False): return "shake"
    if isinstance(L, dict) and L.get("shake") not in (0, None, False): return "shake"
    if kind in ("pull", "turn"):
        for src in (wh, f):
            v = src.get("f")
            if isinstance(v, (int, float)) and not isinstance(v, bool) and abs(float(v)) > 1.0 + 1e-9: return "fast"
    return None


def _duration(f):
    for src in (f.get("when") if isinstance(f.get("when"), dict) else {}, f):
        a, b = src.get("t0"), src.get("t1")
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool) and b > a:
            return float(b) - float(a)
        h = src.get("hold")
        if isinstance(h, (list, tuple)) and len(h) == 2 and all(isinstance(x, (int, float)) for x in h) and h[1] > h[0]:
            return float(h[1]) - float(h[0])
    for k in ("secs", "seconds", "duration", "s"):
        v = f.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0: return float(v)
    return None


def _shoulders_only(f):
    for k in ("part", "only", "where", "body"):
        v = str(f.get(k) or "").strip().lower()
        if "shoulder" in v: return True
    if f.get("shoulders") is True: return True
    poly = f.get("in")
    if isinstance(poly, list) and len(poly) >= 3 and all(isinstance(p, (list, tuple)) and len(p) == 2 and all(isinstance(z, (int, float)) for z in p) for p in poly):
        ys = [float(p[1]) for p in poly]
        if min(ys) >= 0.12 and max(ys) <= 0.90 and max(ys) - min(ys) <= 0.45: return True
    at = f.get("at"); r = f.get("r")
    if isinstance(at, (list, tuple)) and len(at) == 2 and all(isinstance(x, (int, float)) for x in at):
        if r is None: small = True
        elif isinstance(r, (list, tuple)):
            rr = [float(x) for x in r if isinstance(x, (int, float))]
            small = (len(rr) >= 2 and rr[0] <= .35 and rr[1] <= .22) or (not rr)
        else: small = float(r or .2) <= .24
        if 0.22 <= float(at[1]) <= 0.68 and small: return True
    return False


def _mouth_talks(L, f):
    """A speaking mouth is no shaking: the layer says where it speaks, and the pull is that point's, small."""
    m = L.get("speaks"); r = f.get("r")
    return (isinstance(m, (list, tuple)) and str(f.get("kind")) == "pull" and list(f.get("at") or []) == list(m)
            and isinstance(r, (int, float)) and r <= .12 + 1e-9 and _offence(f, None) == "fast")


def _motion_faults(layers, words=""):
    bad = []
    for L in layers or []:
        if not isinstance(L, dict) or not _shows_being(L): continue
        for f in _layer_field_list(L):
            k = None if _mouth_talks(L, f) else _offence(f, None)
            if k: bad.append((L, f, k))
        if L.get("shake") not in (0, None, False): bad.append((L, None, "shake"))
    if not bad: return []
    text = _word_text(words)
    if len(bad) == 1 and SHIVER.search(text):
        L, f, kind = bad[0]
        if f is not None and _shoulders_only(f):
            d = _duration(f)
            if d is not None and d <= 0.6 + 1e-9:
                return []
    if any(k == "shake" for _L, _f, k in bad):
        return ["a being shakes on screen: no layer that shows a being may shake; a head, hand or body moves only from one painted pose to the next, and no turn or pull repeats faster than once a second (only in cold, fever or fear may the shoulders shiver, once, at most 0.6 s)"]
    return ["a being's turn or pull repeats faster than once a second: a head, hand or body moves only from one painted pose to the next; no turn or pull on a being repeats faster than once a second (only in cold, fever or fear may the shoulders shiver, once, at most 0.6 s)"]


def layer_motion_faults(layer, words=""):
    return _motion_faults([layer], words)


def _held_ok(d, what):
    if isinstance(d, dict) and "held" in d:
        v = d["held"]
        if not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0: raise ValueError(f"{what} held is no non-negative number of seconds")


def check(P, words=""):
    """Refuse a plan the reader cannot take, without drawing a frame: picture size and seconds, every layer a piece that exists, a picture, or at least two poses with a picture each, wave fields with the polygon that stands still, a camera the reader knows, a held breath that is no negative number, and no shaking or fast-repeating turn or pull on a being (unless the row's own words say he shivers, once, on the shoulders only, at most 0.6 s)."""
    if not isinstance(P, dict): raise ValueError("the plan is not a table")
    for k in ("w", "h", "fps", "secs"):
        if not isinstance(P.get(k), (int, float)) or P[k] <= 0: raise ValueError(f"the plan's {k} is no positive number")
    _held_ok(P, "the plan's")
    layers = P.get("layers")
    if not isinstance(layers, list) or not layers: raise ValueError("the plan has no layers")
    def number(x): return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(float(x))
    def point(v, what):
        if not (isinstance(v, (list, tuple)) and len(v) == 2 and all(number(x) for x in v)): raise ValueError(f"{what} is no place of two numbers")
    def fpoint(v, what):
        if not (isinstance(v, (list, tuple)) and len(v) in (2, 3) and all(number(x) for x in v[:2])): raise ValueError(f"{what} is no place of two numbers and a size")
        if len(v) == 3 and (not number(v[2]) or float(v[2]) <= 0): raise ValueError(f"{what} has no positive size")
    def fields(fs):
        if not isinstance(fs, list): raise ValueError("a layer's fields are no list")
        for f in fs:
            if not isinstance(f, dict) or "kind" not in f: raise ValueError("a field has no kind")
            if f["kind"] == "wave" and not isinstance(f.get("still"), list): raise ValueError("a wave field has no still polygon")
    for L in layers:
        if not isinstance(L, dict): raise ValueError("a layer is no table")
        if "piece" in L:
            if L["piece"] not in PIECES: raise ValueError(f"no piece {L['piece']}: {', '.join(PIECES)}")
        elif "change" in L:
            _held_ok(L, "a change layer's")
            ch = L["change"]
            if not isinstance(ch, dict): raise ValueError("a change layer has no table")
            if ch.get("way") not in ("left", "right", "up", "burst"): raise ValueError(f"change way '{ch.get('way')}' is not left, right, up or burst")
            cs, at = ch.get("secs"), ch.get("at")
            if not isinstance(cs, (int, float)) or isinstance(cs, bool) or not 0.2 <= float(cs) <= 1.5: raise ValueError("a change layer's secs is not 0.2 to 1.5")
            if not isinstance(at, (int, float)) or isinstance(at, bool) or at < 0 or at > P["secs"]: raise ValueError("a change layer's at is not a second in the shot")
            for side in ("from", "to"):
                q = ch.get(side)
                if not isinstance(q, dict) or not isinstance(q.get("pic"), str) or not q["pic"]: raise ValueError(f"a change layer's {side} has no pic")
                _held_ok(q, f"a change layer's {side}")
                fields(q.get("fields", []))
        elif "poses" in L:
            _held_ok(L, "a poses layer's")
            if not isinstance(L["poses"], list) or len(L["poses"]) < 2: raise ValueError("a poses layer needs at least two poses")
            if len(L["poses"]) > 8: raise ValueError("a poses layer holds at most eight pictures")
            for q in L["poses"]:
                if not isinstance(q, dict) or not isinstance(q.get("pic"), str) or not q["pic"]: raise ValueError("a pose has no pic")
                if not isinstance(q.get("t", 0), (int, float)) or q.get("t", 0) < 0: raise ValueError("a pose's t is no second")
                if "to" in q: point(q["to"], "a pose's to")
                if "foot" in q: point(q["foot"], "a pose's foot")
                fields(q.get("fields", []))
        elif "split" in L:
            if not isinstance(L["split"], list) or not 1 <= len(L["split"]) <= 2 or any(not isinstance(q, dict) or not isinstance(q.get("pic"), str) or not q["pic"] for q in L["split"]): raise ValueError("a split layer is not one or two pictures")
            point(L.get("at"), "a split layer's at")
            if not number(L.get("size")) or not number(L.get("t0")) or L["size"] <= 0 or L["t0"] < 0: raise ValueError("a split layer's size or blow second is no number")
        elif "force" in L:
            _held_ok(L, "a force layer's")
            pics = L.get("pics") if isinstance(L.get("pics"), dict) else {}
            if not isinstance(L.get("pic"), str) or not L["pic"]:
                if not isinstance(pics.get("front"), str) or not pics["front"]: raise ValueError("a force layer has no pic")
            if not isinstance(L.get("force"), str) or not L["force"].strip(): raise ValueError("a force layer has no force sheet id")
            path = L.get("path")
            if not isinstance(path, list) or not 2 <= len(path) <= 5: raise ValueError("a force layer's path is not two to five places")
            for p in path:
                fpoint(p, "a force layer's path point")
                if not isinstance(p, (list, tuple)) or len(p) != 3: raise ValueError("a force layer's path point is not [x, y, size]")
                if not all(0 <= float(x) <= 1 for x in p[:2]): raise ValueError("a force layer's path point is not in picture shares 0..1")
            go = L.get("go")
            if not (isinstance(go, (list, tuple)) and len(go) == 2 and all(number(x) for x in go)):
                raise ValueError("a force layer's go is not [start second, hit second]")
            if float(go[0]) < 0 or float(go[1]) <= float(go[0]): raise ValueError("a force layer's hit is not after its start")
            if number(P.get("secs")) and float(go[1]) > float(P["secs"]) + 1e-6: raise ValueError("a force layer's hit is after the shot ends")
            if str(L.get("end", "")) not in ("hit", "stay", "at us"): raise ValueError("a force layer's end is not hit, stay or at us")
            if "say" in L and not isinstance(L.get("say"), bool): raise ValueError("a force layer's say is not true or false")
            fields(L.get("fields", []))
        elif "pic" in L:
            _held_ok(L, "a picture layer's")
            if not isinstance(L["pic"], str) or not L["pic"]: raise ValueError("a picture layer has no pic")
            fields(L.get("fields", []))
            if not isinstance(L.get("lids", []), list) or any(not isinstance(e, dict) or not all(k in e for k in ("up", "low", "skin")) for e in L.get("lids", [])): raise ValueError("a lid is not up, low and skin")
        else: raise ValueError("a layer is no piece, poses, force or picture")
    cam = P.get("cam")
    if cam is not None:
        if not isinstance(cam, dict): raise ValueError("the camera is no table")
        for k in ("push", "slide"):
            if k in cam: point(cam[k], f"the camera's {k}")
        if cam.get("ease") not in (None, "out", "io"): raise ValueError(f"the camera's ease '{cam.get('ease')}' is not known")
        if "word" in cam and cam["word"] not in ("still", "push", "pull", "slide", "push_slide", "punch", "follow", "reveal", "dive", "rise", "lean"):
            raise ValueError(f"the camera's word '{cam['word']}' is not known")
        if "look_at" in cam:
            point(cam["look_at"], "the camera's look_at")
            if not all(0 <= float(x) <= 1 for x in cam["look_at"]): raise ValueError("the camera's look_at is not in picture shares 0..1")
        if "keys" in cam:
            keys = cam["keys"]
            if not isinstance(keys, list) or not keys: raise ValueError("the camera's keys are no non-empty list")
            last_t = -1.0
            for i, k in enumerate(keys):
                if not (isinstance(k, (list, tuple)) and 4 <= len(k) <= 6): raise ValueError(f"camera key {i} is not [t, x, y, zoom, roll, ease]")
                if any(not number(v) for v in k[:4]): raise ValueError(f"camera key {i} has a value that is no number")
                t, x, y, z = [float(v) for v in k[:4]]
                if t < 0 or t < last_t - 1e-9: raise ValueError(f"camera key {i} goes back in time")
                if z <= 0: raise ValueError(f"camera key {i} zoom is no positive number")
                if len(k) > 4 and not number(k[4]): raise ValueError(f"camera key {i} roll is no number")
                if len(k) > 5 and k[5] not in (None, "lin", "in", "out", "io"): raise ValueError(f"camera key {i} ease '{k[5]}' is not known")
                last_t = t
    if P.get("shut") is not None:
        if not isinstance(P["shut"], list): raise ValueError("shut is no list")
        for k in P["shut"]: point(k, "a shut key")
    w = " ".join([_word_text(words)] + [_word_text(P.get(k)) for k in ("words", "say", "text", "row", "row_words")])
    bad = _motion_faults(layers, w)
    if bad: raise ValueError(bad[0])
    return True


if __name__ == "__main__": main(*sys.argv[1:])
