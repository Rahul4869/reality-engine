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


def poses(*p, near=.5): return {"near": near, "poses": list(p)}


def piece(name, **k): assert name in PIECES, f"no piece {name}: {', '.join(PIECES)}"; return {"piece": name, **k}


def blinks(at, down=.12, stay=.05, up=.18):
    """Seconds at which the eyes close and open again, as the keys of "shut"."""
    return [[0, 0]] + [k for t in at for k in ([t, 0], [t + down, 1], [t + down + stay, 1], [t + down + stay + up, 0])]


def film(layers, secs, camera=None, light=(), blink=(), shut=None, rain=None, sparks=(), shade=None, w=1920, h=1080, fps=60):
    return {"w": w, "h": h, "fps": fps, "secs": secs, "layers": list(layers), "cam": camera or {"push": [1.02, 1.08]}, "sweep": list(light), "sparks": list(sparks), "shut": shut or blinks(blink), **({"rain": rain} if rain else {}), **({"shade": shade} if shade else {})}


if __name__ == "__main__": main(*sys.argv[1:])
