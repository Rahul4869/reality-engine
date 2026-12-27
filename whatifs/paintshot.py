"""ONE SMALL LIBRARY FOR EVERY PAINTED SHOT: place, living, poses and the pieces of the sky, all by the second t, joined to one plan. See docs/CURRENT/SYSTEM.md."""
# from whatifs.paintshot import *;  film([place("street.png"), piece("sky", ...), living("man.png", green=1, hair={...}, breath=[x, y], eyes=[...]), poses({...}, {...}), piece("hit", ...)], secs=3, camera={...}, light=[...], blink=[1.2])
# python -m whatifs.paintshot PLAN.json OUT_FOLDER [from to | n,n,n]
import sys
from whatifs.paintlive import layer, main                                                                     # noqa: F401
from whatifs.skyfx import PIECES


def place(pic, near=0, moves=(), **k):
    """The place without its figure, behind everything (near 0) or before it (near over 1)."""
    return {"pic": pic, "near": near, "fields": list(moves), **k}


def living(pic, near=.6, green=0, magenta=0, mask=None, hair=None, cloth=None, breath=None, eyes=(), moves=(), size=1, shift=(0, 0), dots=()):
    """A figure that stands and lives: hair and cloth {"still": polygon, amp, f} swing outside what stands still; breath [x, y] is the middle of the chest; eyes are lids {"up", "low", "skin"}."""
    F = [{"kind": "wave", "r": .17, "amp": .0085, "f": .85, "len": .17, "lean": [-.012, -.004], **hair}] if hair else []; F += [{"kind": "wave", "r": .2, "amp": .006, "f": .7, "len": .22, **cloth}] if cloth else []
    if breath: F += [{"kind": "swell", "at": list(breath[:2]), "r": [.16, .14], "k": .022, "when": {"f": .29}}, {"kind": "pull", "at": list(breath[:2]), "r": [.26, .17], "d": [.0008, -.005], "when": {"f": .29}}]
    return {"pic": pic, "near": near, "size": size, "shift": list(shift), "fields": F + list(moves), "lids": list(eyes), "dots": list(dots), **({"green": 1} if green else {}), **({"magenta": 1} if magenta else {}), **({"mask": mask} if mask else {})}


def stand(pic, path, near=.5, pin=(.5, .5), **k):
    """A thing or a figure that stands or goes: path [[t, x, y, how many pictures high, degrees], ...]; pin is the place in the painting that stands there; cell [i, n] takes one field of a sheet."""
    return {"pic": pic, "near": near, "path": path, "pin": list(pin), **k}


def poses(*p, near=.5):
    """One being in painted poses: two to eight pictures, each with its own time t; the reader refuses more than eight."""
    return {"near": near, "poses": list(p)}


def piece(name, **k): assert name in PIECES, f"no piece {name}: {', '.join(PIECES)}"; return {"piece": name, **k}


def blinks(at, down=.12, stay=.05, up=.18):
    """Seconds at which the eyes close and open again, as the keys of "shut"."""
    return [[0, 0]] + [k for t in at for k in ([t, 0], [t + down, 1], [t + down + stay, 1], [t + down + stay + up, 0])]


def view(t, layers=None, camera=None, look=None, soft=None, sparks=None, light=None, fine=None):
    """One view of a film from second t on: its own layers, or a closer look [x, y, how many times] into the same picture (fine: at most so many times finer it is drawn for it, 1.1 if not said); soft [n, r] puts the first n layers out of focus. The clock runs on, so one sound can lie under all views."""
    return {"t0": t, **{k: v for k, v in (("layers", layers), ("cam", camera), ("look", look), ("soft", soft), ("sparks", sparks), ("sweep", light), ("fine", fine)) if v is not None}}


def film(layers, secs, camera=None, light=(), blink=(), shut=None, rain=None, sparks=(), shade=None, w=1920, h=1080, fps=60, cuts=()):
    assert not cuts or cuts[0]["t0"] == 0 and all(a["t0"] < b["t0"] < secs for a, b in zip(cuts, cuts[1:])), "the first view starts at 0, the others follow in order"
    return {**({"cuts": list(cuts)} if cuts else {}), "w": w, "h": h, "fps": fps, "secs": secs, "layers": list(layers), "cam": camera or {"push": [1.02, 1.08]}, "sweep": list(light), "sparks": list(sparks), "shut": shut or blinks(blink), **({"rain": rain} if rain else {}), **({"shade": shade} if shade else {})}


def check(P):
    """Refuse a plan the reader cannot take, without drawing a frame: picture size and seconds, every layer a piece that exists, a picture, or at least two poses with a picture each, wave fields with the polygon that stands still, and a camera the reader knows."""
    if not isinstance(P, dict): raise ValueError("the plan is not a table")
    for k in ("w", "h", "fps", "secs"):
        if not isinstance(P.get(k), (int, float)) or P[k] <= 0: raise ValueError(f"the plan's {k} is no positive number")
    layers = P.get("layers")
    if not isinstance(layers, list) or not layers: raise ValueError("the plan has no layers")
    def point(v, what):
        if not (isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v)): raise ValueError(f"{what} is no place of two numbers")
    def fields(fs):
        if not isinstance(fs, list): raise ValueError("a layer's fields are no list")
        for f in fs:
            if not isinstance(f, dict) or "kind" not in f: raise ValueError("a field has no kind")
            if f["kind"] == "wave" and not isinstance(f.get("still"), list): raise ValueError("a wave field has no still polygon")
    for L in layers:
        if not isinstance(L, dict): raise ValueError("a layer is no table")
        if "piece" in L:
            if L["piece"] not in PIECES: raise ValueError(f"no piece {L['piece']}: {', '.join(PIECES)}")
        elif "poses" in L:
            if not isinstance(L["poses"], list) or len(L["poses"]) < 2: raise ValueError("a poses layer needs at least two poses")
            if len(L["poses"]) > 8: raise ValueError("a poses layer holds at most eight pictures")
            for q in L["poses"]:
                if not isinstance(q, dict) or not isinstance(q.get("pic"), str) or not q["pic"]: raise ValueError("a pose has no pic")
                if not isinstance(q.get("t", 0), (int, float)) or q.get("t", 0) < 0: raise ValueError("a pose's t is no second")
                if "to" in q: point(q["to"], "a pose's to")
                if "foot" in q: point(q["foot"], "a pose's foot")
                fields(q.get("fields", []))
        elif "pic" in L:
            if not isinstance(L["pic"], str) or not L["pic"]: raise ValueError("a picture layer has no pic")
            fields(L.get("fields", []))
            if not isinstance(L.get("lids", []), list) or any(not isinstance(e, dict) or not all(k in e for k in ("up", "low", "skin")) for e in L.get("lids", [])): raise ValueError("a lid is not up, low and skin")
        else: raise ValueError("a layer is no piece, poses or picture")
    cam = P.get("cam")
    if cam is not None:
        if not isinstance(cam, dict): raise ValueError("the camera is no table")
        for k in ("push", "slide"):
            if k in cam: point(cam[k], f"the camera's {k}")
        if cam.get("ease") not in (None, "out", "io"): raise ValueError(f"the camera's ease '{cam.get('ease')}' is not known")
    if P.get("shut") is not None:
        if not isinstance(P["shut"], list): raise ValueError("shut is no list")
        for k in P["shut"]: point(k, "a shut key")
    return True


if __name__ == "__main__": main(*sys.argv[1:])
