"""THE COMIC FIGURE: a person put together from drawn pieces (a whole body with a blank round head, and square faces) and made alive by code. It draws no person itself. See docs/CURRENT/SYSTEM.md."""
# WHY (25 Dec 2026): a story film of 9 to 14 minutes looks like a quick drawn comic: a library of art drawn once, moved by code, at no cost a picture.
# The library is a folder (lib, default whatifs/data/comic) with library.json = {"pieces": [...], "faces": [...]}; every coordinate is a share 0 to 1 of its piece (r: of its height).
# Pure: no money, no model, no network. A wrong row is left out with one line in the log; what is missing is replaced and named once in MISSING; nothing here raises on the library.
from __future__ import annotations
import json, logging, math, os, zlib

import numpy as np

from whatifs.storystage import _cl, _eo, _lerp, _over as _layer, _pm, _ss      # the hand-made curves and layers of the stage (changed here never)

LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "comic")
HIGH = 648                      # scale 1.0 = a piece drawn so many pixels high
POSES = ("stand", "walk1", "walk2", "run", "sit", "point", "reach", "grab", "lift", "throw", "fall", "jump", "hug", "crouch", "sneak", "panic", "celebrate",      # Job 72: three more beside the 14
         "walk3", "walk4", "sneak2", "run2", "windup", "hit",      # Job 80: the in-betweens of a walk that goes somewhere, and the two of a hit
         "hold", "dive")      # Job 81: holding a thing in the hands, and a person flying in a leap
FACES = ("calm", "happy", "laugh", "surprised", "sad", "angry", "scared", "sly", "blink")
MOUTHS = ("shut", "half", "open")
FACING = ("left", "right", "front")      # the drawn view is "right" (three-quarter, looking right; a row without "facing" is so): a flip gives left
WORDS = {"kind": ("pair", "face", "hand", "crowd", "walk", "map", "count", "split", "word", "sign", "thought"),
         "crop": ("whole", "left", "middle", "right"),
         "light": ("day", "night", "dusk"),
         "move": ("walk", "run", "turn", "point", "grab", "lift", "throw", "fall", "jump", "hug", "shiver", "laugh", "hide", "freeze", "sneak", "panic", "celebrate"),
         "camera": ("snap", "whip", "follow", "pull", "jolt", "drift"),
         "motion": ("still", "comes", "goes", "flies", "drops", "leans", "nods", "hops", "shakes", "becomes", "blows", "bursts", "drains", "covers")}
NEAR = {"stand": ("stand",), "walk1": ("walk1", "walk2", "stand"), "walk2": ("walk2", "walk1", "stand"), "run": ("run", "walk2", "walk1", "stand"),
        "sit": ("sit", "crouch", "stand"), "point": ("point", "reach", "stand"), "reach": ("reach", "point", "grab", "stand"), "grab": ("grab", "reach", "point", "stand"),
        "lift": ("lift", "grab", "reach", "stand"), "throw": ("throw", "point", "reach", "stand"), "fall": ("fall", "crouch", "sit", "stand"),
        "jump": ("jump", "run", "walk2", "walk1", "stand"), "hug": ("hug", "reach", "grab", "stand"), "crouch": ("crouch", "sit", "stand"),
        "sneak": ("sneak", "crouch", "walk1", "stand"), "panic": ("panic", "run", "reach", "stand"), "celebrate": ("celebrate", "jump", "lift", "stand"),
        "walk3": ("walk3", "walk1", "walk2", "stand"), "walk4": ("walk4", "walk2", "walk1", "stand"), "sneak2": ("sneak2", "sneak", "crouch", "walk1", "stand"),
        "run2": ("run2", "run", "walk2", "walk1", "stand"), "windup": ("windup", "throw", "reach", "stand"), "hit": ("hit", "point", "reach", "stand"),
        "hold": ("hold", "grab", "reach", "point", "stand"), "dive": ("dive", "throw", "jump", "reach", "stand")}      # a missing pose takes the first there is; an unknown word: stand; no stand: the first pose of the person
MISSING: list = []              # each replacement once, in words: what was asked, what was drawn instead
COMPOSED = 0                    # how many times a pose + face + mouth was put together (each only once: then it is kept)
LOG = logging.getLogger(__name__)
_LIBS: dict = {}                # folder -> its read library
_MADE: dict = {}                # (folder, piece file, face file) -> (RGBA, (ax, ay)) at the piece's own size, the oldest first
KEEP = 40                       # compositions kept at most: past it the oldest goes (Job 72: 400; Job 81: 40, a library of 1024 pixel drawings held 1 GB)
IMGS_KEEP = 40                  # pictures read from the library kept at most (Job 81): a picture is read when it is drawn, never to know whether it is there
_IMGS: dict = {}                # file -> RGBA or None, the oldest first
_WAY: dict = {}                 # what was asked -> what is drawn


def forget():
    """Drops everything kept in memory (a library that changed on disk is read again)."""
    _LIBS.clear(); _MADE.clear(); _IMGS.clear(); _WAY.clear()


def _miss(line):
    if line not in MISSING: MISSING.append(line)


def _share(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and 0.0 <= v <= 1.0
def _pt(v): return isinstance(v, (list, tuple)) and len(v) == 2 and all(_share(x) for x in v)


def _bad_piece(p, lib):
    if not isinstance(p, dict): return "is no object"
    for k in ("person", "pose", "file"):
        if not isinstance(p.get(k), str) or not p[k].strip(): return f'has no "{k}"'
    h = p.get("head")
    if not (isinstance(h, (list, tuple)) and len(h) == 3 and all(_share(x) for x in h) and h[2] > 0): return "has a head outside 0 to 1"
    hd = p.get("hands")
    if not (_pt(hd) or (isinstance(hd, (list, tuple)) and len(hd) == 2 and all(_pt(x) for x in hd))): return "has hands outside 0 to 1"      # Job 81: one [x, y] = where the hands hold
    if not _pt(p.get("feet")): return "has feet outside 0 to 1"
    if p.get("facing", "right") not in FACING: return 'has a "facing" that is not left, right, front'
    if "plant" in p and not _pt(p["plant"]): return "has a plant (the foot that carries the weight) outside 0 to 1"
    tl = p.get("tilt", 0)
    if not (isinstance(tl, (int, float)) and not isinstance(tl, bool) and math.isfinite(tl) and -90 <= tl <= 90): return "has a tilt that is no number of degrees -90 to 90"
    if not os.path.isfile(os.path.join(lib, p["file"])): return f"names a file that is not there ({p['file']})"
    return ""


def _bad_face(f, lib):
    if not isinstance(f, dict): return "is no object"
    for k in ("face", "mouth", "file"):
        if not isinstance(f.get(k), str) or not f[k].strip(): return f'has no "{k}"'
    if "person" in f and (not isinstance(f["person"], str) or not f["person"].strip()): return 'has a "person" that names nobody'
    if not isinstance(f.get("whole", False), bool): return 'has a "whole" that is neither true nor false'
    if not os.path.isfile(os.path.join(lib, f["file"])): return f"names a file that is not there ({f['file']})"
    return ""


def _folder(lib): return os.path.abspath(lib or LIB)


def library(lib=None):
    """{"pieces": [...], "faces": [...]} of the folder, faulty rows left out (one log line each). No folder, no file or a broken file: both empty."""
    d = _folder(lib)
    if d in _LIBS: return _LIBS[d]
    out = {"pieces": [], "faces": []}; path = os.path.join(d, "library.json")
    try:
        with open(path, encoding="utf-8") as f: raw = json.load(f)
    except (OSError, ValueError) as e:
        if os.path.exists(path): LOG.warning("comic library %s could not be read: %s", path, str(e)[:120])
        raw = {}
    raw = raw if isinstance(raw, dict) else {}
    for key, bad in (("pieces", _bad_piece), ("faces", _bad_face)):
        rows = raw.get(key) if isinstance(raw.get(key), list) else []
        for i, r in enumerate(rows):
            why = bad(r, d)
            if why: LOG.warning("comic library: %s row %d %s: left out", key, i, why)
            else: out[key].append(r)
    _LIBS[d] = out
    return out


def _img(path):
    """RGBA of a PNG with alpha, or None. At most IMGS_KEEP are kept (Job 81)."""
    if path in _IMGS: _IMGS[path] = _IMGS.pop(path); return _IMGS[path]
    import cv2
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    _IMGS[path] = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA) if im is not None and im.ndim == 3 and im.shape[2] == 4 else None
    if _IMGS[path] is None: LOG.warning("comic library: %s is no picture with alpha: left out", path)
    while len(_IMGS) > IMGS_KEEP: _IMGS.pop(next(iter(_IMGS)))
    return _IMGS[path]


def _there(path):
    """Is the file there (and not empty)? Job 81: _find looks at the file only; the picture is read when it is drawn."""
    try: return os.path.getsize(path) > 0
    except OSError: return False


def _over(dst, src):
    """Straight-alpha src over dst (both RGBA float32 0..255, same size), in place."""
    a = src[..., 3:] / 255.0; b = dst[..., 3:] / 255.0; o = a + b * (1 - a)
    rgb = (src[..., :3] * a + dst[..., :3] * b * (1 - a)) / np.maximum(o, 1e-6)
    dst[..., :3] = rgb; dst[..., 3:] = o * 255


def _turned(im, tilt):
    """im turned by tilt degrees about its middle, the top going right (with the clock) for plus, on a canvas that holds it all."""
    import cv2
    if not tilt: return im
    h, w = im.shape[:2]; M = cv2.getRotationMatrix2D((w / 2, h / 2), -float(tilt), 1.0); c, s_ = abs(M[0, 0]), abs(M[0, 1]); nw, nh = int(math.ceil(w * c + h * s_)), int(math.ceil(w * s_ + h * c))
    M[0, 2] += (nw - w) / 2; M[1, 2] += (nh - h) / 2
    return cv2.warpAffine(im, M, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))


def _lay_face(body, face, head, whole=False, tilt=0.0):
    """(the body with its face, (dx, dy) the body moved by inside it). A square face: its width on 2 r, its middle on the centre, kept inside the circle.
    A whole head (hair, ears, glasses): 2 r wide in its own shape, its middle on the centre, over the body and NOT cut; the canvas grows where it reaches past the piece.
    tilt: the face or head turned by so many degrees about the head's centre, its top toward where the piece faces for plus."""
    import cv2
    h, w = body.shape[:2]; cx, cy, r = head[0] * w, head[1] * h, head[2] * h; n = max(2, int(round(2 * r)))
    if whole:
        fh, fw = face.shape[:2]; nh = max(2, int(round(n * fh / fw)))
        f = cv2.resize(face, (n, nh), interpolation=cv2.INTER_AREA if fw > n else cv2.INTER_LINEAR); f = _turned(f, tilt).astype(np.float32)
    else:
        f = cv2.resize(face, (n, n), interpolation=cv2.INTER_AREA if face.shape[0] > n else cv2.INTER_LINEAR); f = _turned(f, tilt)
        if f.shape[0] != n: m = (f.shape[0] - n) // 2; f = f[m:m + n, m:m + n]
        f = f.astype(np.float32); yy, xx = np.mgrid[0:n, 0:n]; x0, y0 = int(round(cx - n / 2)), int(round(cy - n / 2))
        f[..., 3] *= np.clip(r - np.hypot(x0 + xx + .5 - cx, y0 + yy + .5 - cy) + .5, 0, 1)        # a soft round edge one dot wide
    fh, fw = f.shape[:2]; x0, y0 = int(round(cx - fw / 2)), int(round(cy - fh / 2))
    px, py = max(0, -x0), max(0, -y0); qx, qy = max(0, x0 + fw - w), max(0, y0 + fh - h)
    out = body.astype(np.float32)
    if px or py or qx or qy: out = np.pad(out, ((py, qy), (px, qx), (0, 0))); x0 += px; y0 += py
    a, b = max(0, x0), max(0, y0); c, d = min(out.shape[1], x0 + fw), min(out.shape[0], y0 + fh)
    if c > a and d > b: _over(out[b:d, a:c], f[b - y0:d - y0, a - x0:c - x0])
    return np.clip(out + .5, 0, 255).astype(np.uint8), (px, py)


def _stand_in():
    """A plain coloured round-head figure 648 high with a plain face, for an empty library: (RGBA, anchor)."""
    import cv2
    h, w = HIGH, HIGH // 2; im = np.zeros((h, w, 4), np.uint8); c = (120, 130, 150, 255)
    hx, hy, hr = w // 2, int(.15 * h), int(.1 * h)
    cv2.rectangle(im, (w // 2 - 60, hy + hr), (w // 2 + 60, int(.65 * h)), c, -1)
    cv2.rectangle(im, (w // 2 - 50, int(.65 * h)), (w // 2 - 12, h - 1), c, -1); cv2.rectangle(im, (w // 2 + 12, int(.65 * h)), (w // 2 + 50, h - 1), c, -1)
    cv2.circle(im, (hx, hy), hr, (235, 215, 190, 255), -1, cv2.LINE_AA)
    for dx in (-hr // 3, hr // 3): cv2.circle(im, (hx + dx, hy - hr // 5), max(2, hr // 9), (30, 30, 30, 255), -1, cv2.LINE_AA)
    cv2.line(im, (hx - hr // 3, hy + hr // 3), (hx + hr // 3, hy + hr // 3), (30, 30, 30, 255), max(2, hr // 12), cv2.LINE_AA)
    return im, (w / 2.0, float(h))


def _plain_face(n=96):
    """A plain drawn face for a library that has none: two dots and a line on the skin of the head."""
    import cv2
    im = np.zeros((n, n, 4), np.uint8); cv2.circle(im, (n // 2, n // 2), n // 2, (235, 215, 190, 255), -1, cv2.LINE_AA)
    for x in (n // 3, 2 * n // 3): cv2.circle(im, (x, int(n * .4)), max(2, n // 14), (30, 30, 30, 255), -1, cv2.LINE_AA)
    cv2.line(im, (n // 3, int(n * .7)), (2 * n // 3, int(n * .7)), (30, 30, 30, 255), max(2, n // 20), cv2.LINE_AA)
    return im


def _find(lib, person, pose, face, mouth):
    """(piece row, face row or None) to draw, the nearest there is (each replacement named once in MISSING), or (None, None): the library has no piece at all."""
    d = _folder(lib); way = (d, person, pose, face, mouth)
    if way in _WAY: return _WAY[way]
    L = library(lib); ok = lambda r: _there(os.path.join(d, r["file"]))
    pieces = [p for p in L["pieces"] if ok(p)]; faces = [f for f in L["faces"] if ok(f)]
    if not pieces: _WAY[way] = (None, None); return _WAY[way]
    who = person if any(p["person"] == person for p in pieces) else next((p["person"] for p in pieces if p["person"] != "hero"), pieces[0]["person"])      # L134: a stranger never wears the hero's face
    if who != person: _miss(f"no person {person} in {d}: {who} is drawn")
    mine = {p["pose"]: p for p in reversed([p for p in pieces if p["person"] == who])}       # the first row of a pose counts
    order = NEAR.get(pose, (pose, "stand")) + tuple(q for q in POSES if q in mine) + tuple(mine)
    got = next(q for q in order if q in mine)
    if got != pose: _miss(f"{person} {pose} is missing in {d}: {who} {got} is drawn")
    fr = None
    for pool in ([f for f in faces if f.get("person") == who], [f for f in faces if not f.get("person")]):      # that person's own faces first (all the way down), then those for all
        for f_, m_ in ((face, mouth), (face, "shut"), ("calm", mouth), ("calm", "shut")):
            fr = next((f for f in pool if f["face"] == f_ and f["mouth"] == m_), None)
            if fr: break
        fr = fr or next((f for f in pool if f["mouth"] == mouth), None) or (pool[0] if pool else None)
        if fr: break
    if fr is None: _miss(f"no faces in {d} for {who}: a plain drawn face")
    elif (fr["face"], fr["mouth"]) != (face, mouth): _miss(f"face {face} {mouth} of {who} is missing in {d}: {fr['face']} {fr['mouth']} is drawn")
    _WAY[way] = (mine[got], fr)
    return _WAY[way]


def _compose(lib, person, pose, face, mouth):
    """(RGBA at the piece's own size (a whole head may make it larger), (ax, ay), piece row or None, the piece's own height): composed once, then kept."""
    global COMPOSED
    d = _folder(lib); piece, fr = _find(lib, person, pose, face, mouth)
    key = (d, piece["file"] if piece else "", fr["file"] if fr else "")
    if key not in _MADE:
        COMPOSED += 1
        if piece is None:
            _miss(f"no piece for {person} {pose} in {d}: a plain stand-in figure"); im, anc = _stand_in(); base = im.shape[0]
        else:
            im = _img(os.path.join(d, piece["file"]))
            if im is None: im = _stand_in()[0]; _miss(f"{person} {pose}: {piece['file']} is no picture with alpha: a plain stand-in figure")
            h, w = im.shape[:2]; base = h
            fi = _img(os.path.join(d, fr["file"])) if fr is not None else None
            im, (px, py) = _lay_face(im, fi if fi is not None else _plain_face(), piece["head"], bool(fr and fr.get("whole")), piece.get("tilt", 0))
            anc = (piece["feet"][0] * w + px, piece["feet"][1] * h + py)
        _MADE[key] = (im, anc, piece, base)
        while len(_MADE) > KEEP: _MADE.pop(next(iter(_MADE)))
    return _MADE[key]


def draw(person, pose, face, mouth, scale, flip=False, lib=None):
    """(RGBA numpy array in R,G,B,A order, (ax, ay) = the feet in its pixels). scale 1.0 = the piece 648 pixels high (a whole head over its top adds to that); flip mirrors the figure and its anchor."""
    import cv2
    im, (ax, ay), _p, base = _compose(lib, person, pose, face, mouth)
    s = scale if isinstance(scale, (int, float)) and math.isfinite(scale) and scale > 0 else 1.0
    h, w = im.shape[:2]; k = max(2, int(round(HIGH * min(s, 8.0)))) / base; nh, nw = max(2, int(round(h * k))), max(2, int(round(w * k)))      # the piece's own height is 648 x scale
    out = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR) if (nw, nh) != (w, h) else im.copy()
    ax, ay = ax * nw / w, ay * k
    if flip: out = np.ascontiguousarray(out[:, ::-1]); ax = nw - ax
    return out, (int(round(ax)), int(round(ay)))


def plant(person, pose, lib=None):
    """[x, y] shares of the piece drawn for (person, pose) where the foot that carries the weight stands (its row's "plant"), or None: the feet are the anchor."""
    piece = _find(lib, person, pose, "calm", "shut")[0]
    return list(piece["plant"]) if piece and _pt(piece.get("plant")) else None


def hand(person, pose, lib=None):
    """[x, y] shares of the piece drawn for (person, pose) where its hands hold a thing: its row's "hands" when that is one point (Job 81), else None (comicshots takes its table by pose)."""
    piece = _find(lib, person, pose, "calm", "shut")[0]
    return list(piece["hands"]) if piece and _pt(piece.get("hands")) else None


def head(person, pose, lib=None):
    """[x, y, r] of the head of the piece drawn for (person, pose) (shares; r of its height), or None."""
    piece = _find(lib, person, pose, "calm", "shut")[0]
    return list(piece["head"]) if piece else None


def way(person, pose, lib=None):
    """+1.0 when the piece drawn for (person, pose) faces right or front, -1.0 when it faces left: the sign of dx, angle and lean of move() before any flip."""
    piece = _find(lib, person, pose, "calm", "shut")[0]
    return -1.0 if piece and piece.get("facing") == "left" else 1.0


def people(lib=None):
    """{"poses": {person: [pose]}, "faces": [face]} of what exists in the library (the fourteen poses in their order first)."""
    L = library(lib); poses: dict = {}
    for p in L["pieces"]:
        if p["pose"] not in poses.setdefault(p["person"], []): poses[p["person"]].append(p["pose"])
    order = lambda q: (POSES.index(q) if q in POSES else len(POSES), q)
    faces = []
    for f in L["faces"]:
        if f["face"] not in faces: faces.append(f["face"])
    return {"poses": {k: sorted(v, key=order) for k, v in poses.items()}, "faces": faces}


# ------------------------------------------------------------------ the moves: every value is an offset from rest; angle and lean are degrees toward where the figure faces (mirror them with it)
# dx, dy: shares of the figure's height (dy < 0 = up); angle turns the whole figure round its feet; lean slants it (feet stay, head goes); squash 1.0 = none, its width is 1 / squash (stretch()).
# Each move: a small wind-up the other way, the action, an overshoot past rest and a settling. walk and run stay on their place: the shot carries the figure across.
STEPS = {"walk": 2.0, "run": 3.0, "sneak": 1.2}        # steps a second
REST = {"dx": 0.0, "dy": 0.0, "angle": 0.0, "lean": 0.0, "squash": 1.0}


def stretch(squash):
    """(height factor, width factor) of a squash: the area stays, low is wide."""
    s = squash if isinstance(squash, (int, float)) and squash > 0 else 1.0
    return float(s), 1.0 / s


def _u(t, dur):
    d = dur if isinstance(dur, (int, float)) and math.isfinite(dur) and dur > 1e-3 else 1e-3
    t = t if isinstance(t, (int, float)) and math.isfinite(t) else 0.0
    return _cl(t / d), min(max(t, 0.0), d), d


def _set(v, f=1.25):
    """1 at v = 0, 0 at v = 1, passing below 0 once on the way: an overshoot that settles."""
    v = _cl(v); return 0.0 if v > 1 - 1e-9 else math.cos(2 * math.pi * f * v) * (1 - v) ** 2


def _shape(u, back, peak, w=0.15, a=0.5):
    """0 -> back (the wind-up) -> peak (the action) -> past 0 -> 0."""
    if u < w: return back * _ss(u / w)
    if u < a: return _lerp(back, peak, _eo((u - w) / (a - w)))
    return peak * _set((u - a) / (1 - a))


def _env(u, a, b):
    """0 at both ends, 1 between: a ramp in of a, out of b (shares of the move)."""
    return _ss(u / a) * _ss((1 - u) / b) if 0 < u < 1 else 0.0


# (back, peak, wind-up end, action end) per value of the one-shot moves; squash is given as its change from 1
ONESHOT = {"point": {"lean": (-3, 7, .15, .45), "squash": (-.03, .03, .15, .45)},
           "grab": {"lean": (-4, 12, .15, .35), "dx": (-.01, .03, .15, .35), "squash": (-.04, .04, .15, .35)},
           "lift": {"lean": (4, -6, .25, .6), "dy": (.02, -.03, .25, .6), "squash": (-.15, .08, .25, .6)},
           "throw": {"lean": (-14, 20, .3, .5), "angle": (-6, 8, .3, .5), "squash": (-.05, .05, .3, .5)},
           "hug": {"lean": (-3, 10, .15, .45), "squash": (.03, -.08, .15, .45)},
           "turn": {"angle": (-4, 8, .15, .5), "squash": (-.03, .12, .15, .5)}}        # turn: the shot mirrors the figure at half, when it is tallest


def _cycle(kind, u, tc, d):
    sps = STEPS[kind]; big = kind == "run"; w = min(.1, .35 / d); e = min(.1, .4 / d); p = tc * sps; env = _env(u, w, e) if u > w else 0.0
    top = {"run": 12, "sneak": 8}.get(kind, 6)
    if u < w: lean = -2 * math.sin(math.pi * u / w)
    elif u < 1 - e: lean = top * _ss((u - w) / w)
    else: lean = top * _set((u - 1 + e) / e)
    step = abs(math.sin(math.pi * p))
    if kind == "sneak": return {"dy": -.01 * step * env, "lean": lean, "squash": 1 - (.12 + .02 * (1 - step)) * env}      # low, slow, on tiptoe
    return {"dy": -(.04 if big else .022) * step * env, "lean": lean, "squash": 1 - (.06 if big else .03) * (1 - step) * env}


def move(kind, t, dur):
    """{"dx","dy","angle","lean","squash"} of a move word at t seconds of dur. An unknown word, or freeze: rest (freeze breathes by alive())."""
    u, tc, d = _u(t, dur); out = dict(REST)
    if kind in ONESHOT:
        for k, (b, pk, w, a) in ONESHOT[kind].items(): out[k] = (1.0 + _shape(u, b, pk, w, a)) if k == "squash" else _shape(u, b, pk, w, a)
    elif kind in STEPS: out.update(_cycle(kind, u, tc, d))
    elif kind == "jump":
        if u < .2: out["squash"] = 1 - .25 * _ss(u / .2)
        elif u < .28: out["squash"] = _lerp(.75, 1.25, _ss((u - .2) / .08))
        elif u < .72: v = (u - .28) / .44; out["dy"] = -.45 * 4 * v * (1 - v); out["squash"] = _lerp(1.25, 1.0, _eo(v * 2))
        elif u < .8: out["squash"] = 1 - .25 * _ss((u - .72) / .08)
        else: v = (u - .8) / .2; out["squash"] = 1 - .25 * _set(v); out["dy"] = .012 * _set(v)      # the soft ground gives a hair, and back
    elif kind == "fall":
        if u < .15: out["angle"] = -8 * _ss(u / .15); out["squash"] = 1 + .03 * _ss(u / .15)
        elif u < .6: v = (u - .15) / .45; out["angle"] = _lerp(-8, 96, v * v); out["squash"] = 1.05
        else: v = (u - .6) / .4; out["angle"] = 90 + 6 * _set(v); out["squash"] = 1 - .15 * _set(v)      # it lies on the ground: its end pose
    elif kind == "hide":
        if u < .12: out["lean"] = 3 * _ss(u / .12); out["squash"] = 1 + .02 * _ss(u / .12)
        elif u < .45: v = _eo((u - .12) / .33); out["lean"] = _lerp(3, -11, v); out["squash"] = _lerp(1.02, .7, v)
        else: v = (u - .45) / .55; out["lean"] = -8 - 3 * _set(v); out["squash"] = .75 - .05 * _set(v)      # small and pulled back: its end pose
    elif kind == "shiver":
        env = _env(u, min(.15, .3 / d), min(.15, .3 / d)); q = 2 * math.pi * tc
        out.update(angle=(2.5 * math.sin(13 * q) + 1.5 * math.sin(7.3 * q + 1)) * env, dx=.006 * math.sin(11 * q) * env, lean=-3 * env, squash=1 + .015 * math.sin(17 * q) * env)
    elif kind == "panic":                                                     # a jerk forward, then thrown back and shaking, arms up (its pose)
        w = min(.1, .3 / d); e = min(.15, .4 / d); env = _env(u, w, e) if u > w else 0.0; q = 2 * math.pi * tc
        lean = 3 * math.sin(math.pi * u / w) if u < w else (-10 * _ss((u - w) / w) if u < 1 - e else -10 * _set((u - 1 + e) / e))
        out.update(lean=lean, angle=6 * math.sin(9 * q) * env, dy=-.02 * abs(math.sin(5 * q)) * env, squash=(1 - .06 * math.sin(math.pi * u / w)) if u < w else 1 + .05 * env)
    elif kind == "celebrate":                                                 # down, up in the air arms high, down again with a little bounce
        if u < .2: out["squash"] = 1 - .2 * _ss(u / .2)
        elif u < .28: out["squash"] = _lerp(.8, 1.2, _ss((u - .2) / .08))
        elif u < .68: v = (u - .28) / .4; out["dy"] = -.3 * 4 * v * (1 - v); out["squash"] = _lerp(1.2, 1.05, _eo(v * 2))
        elif u < .76: out["squash"] = 1 - .2 * _ss((u - .68) / .08)
        else: v = (u - .76) / .24; out["squash"] = 1 - .2 * _set(v); out["dy"] = .012 * _set(v)
    elif kind == "laugh":
        w = min(.12, .3 / d); env = _env(u, w, min(.15, .4 / d)) if u > w else 0.0; q = 2 * math.pi * tc
        out.update(lean=3 * math.sin(math.pi * u / w) if u < w else -8 * env, dy=-.012 * abs(math.sin(3 * q)) * env, squash=1 + .03 * math.sin(6 * q) * env)
    return {k: float(v) for k, v in out.items()}


def pose_at(kind, t, dur):
    """The pose word a move wants at t: walk walk1 / walk2 and run run / walk2 in turn, step by step; stand before and after."""
    u, tc, d = _u(t, dur)
    if kind in STEPS:
        if u < min(.1, .35 / d) or u > 1 - min(.1, .4 / d) or u >= 1: return "stand"
        if kind == "sneak": return "sneak"
        two = ("walk1", "walk2") if kind == "walk" else ("run", "walk2"); return two[int(tc * STEPS[kind]) % 2]
    if kind == "panic": return "panic" if min(.1, .3 / d) <= u < 1 - min(.15, .4 / d) else "stand"
    ways = {"point": ((.15, "stand"), (2, "point")), "grab": ((.15, "reach"), (2, "grab")), "lift": ((.25, "crouch"), (2, "lift")), "throw": ((.3, "reach"), (2, "throw")),
            "fall": ((.15, "stand"), (2, "fall")), "jump": ((.28, "crouch"), (.72, "jump"), (.85, "crouch"), (2, "stand")), "hug": ((.15, "reach"), (2, "hug")), "hide": ((.12, "stand"), (2, "crouch")),
            "celebrate": ((.28, "crouch"), (.68, "celebrate"), (.85, "crouch"), (2, "stand"))}
    return next((p for upto, p in ways[kind] if u < upto), "stand") if kind in ways else "stand"


# ------------------------------------------------------------------ alive: a figure that stands still still breathes and blinks
BREATH = 0.01                   # the chest's slow wave, a share of the height
BLINK_EVERY, BLINK_S = 4.0, 0.12        # a blink in each slot of 4 s, wandering half a second either way (so 3 to 5 s apart), lasting 0.12 s


def _h(*key):
    """A fixed share 0 to 1 of a key: the same words, the same share, on every machine."""
    return zlib.crc32("|".join(map(str, key)).encode()) / 2 ** 32


def alive(t, seed):
    """{"breath": the height factor of the breath near 1.0, "blink": bool}: the same for the same (t, seed), another rhythm for another seed."""
    t = float(t) if isinstance(t, (int, float)) and math.isfinite(t) else 0.0
    per = 3.6 + .8 * _h(seed, "breath"); breath = 1 + BREATH * math.sin(2 * math.pi * t / per + 2 * math.pi * _h(seed, "phase"))
    shift = BLINK_EVERY * _h(seed, "shift"); k0 = math.floor((t - shift) / BLINK_EVERY)
    blink = any(0 <= t - (shift + BLINK_EVERY * k + _h(seed, "blink", k) - .5) < BLINK_S for k in (k0 - 1, k0, k0 + 1))
    return {"breath": float(breath), "blink": bool(blink)}


# ------------------------------------------------------------------ the crowd: many from the few that are drawn
def _recolour(im, head, hands, k):
    """The coat and the hair of the k-th repeat of a person in another colour: the face and the hands keep theirs."""
    import cv2
    h, w = im.shape[:2]; cx, cy, r = head[0] * w, head[1] * h, head[2] * h; yy, xx = np.mgrid[0:h, 0:w]
    keep = np.hypot(xx + .5 - cx, yy + .5 - cy) <= r * 1.05
    for x, y in hands: keep |= np.hypot(xx + .5 - x * w, yy + .5 - y * h) <= r * .6
    hsv = cv2.cvtColor(np.ascontiguousarray(im[..., :3]), cv2.COLOR_RGB2HSV).astype(np.int32); m = ~keep & (im[..., 3] > 0)
    hsv[..., 0] = np.where(m, (hsv[..., 0] + 23 + 37 * k) % 180, hsv[..., 0])
    hsv[..., 2] = np.where(m, np.clip(hsv[..., 2] * (.8 + .1 * (k % 4)), 0, 255), hsv[..., 2])      # a grey coat gets lighter or darker
    out = im.copy(); out[..., :3] = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB); return out


def crowd(n, seed, lib=None):
    """n figures (RGBA, anchor) of varied person, pose, face, flip and size; a person that repeats wears other colours. The same seed, the same crowd."""
    n = int(n) if isinstance(n, (int, float)) and not isinstance(n, bool) and n > 0 else 0
    rng = np.random.default_rng(zlib.crc32(f"crowd|{seed}".encode())); P = people(lib)
    who = list(P["poses"]) or ["hero"]; faces = [f for f in P["faces"] if f != "blink"] or ["calm"]; seen: dict = {}; out = []
    for _i in range(n):
        person = who[int(rng.integers(len(who)))]; poses = P["poses"].get(person) or ["stand"]; pose = poses[int(rng.integers(len(poses)))]
        face = faces[int(rng.integers(len(faces)))]; flip = bool(rng.integers(2)); scale = float(rng.uniform(.45, .8))
        im, anc = draw(person, pose, face, "shut", scale, flip, lib); k = seen.get(person, 0); seen[person] = k + 1
        if k:
            piece = _find(lib, person, pose, face, "shut")[0]; head = list(piece["head"]) if piece else [.5, .15, .1]; hands = ([list(piece["hands"])] if _pt(piece["hands"]) else [list(x) for x in piece["hands"]]) if piece else []
            if flip: head[0] = 1 - head[0]; hands = [[1 - x, y] for x, y in hands]
            im = _recolour(im, head, hands, k)
        out.append((im, anc))
    return out


# ------------------------------------------------------------------ the sheet (what the library holds, by eye) and the time (what a frame costs)
def sheet(out, lib=None):
    """One PNG of every person and pose (calm face) and every face and mouth (on the first piece), labelled: (path, labels)."""
    import cv2
    P = people(lib); L = library(lib); cells = []
    for who, poses in P["poses"].items():
        for p in poses: cells.append((f"{who} {p}", draw(who, p, "calm", "shut", 1 / 3, lib=lib)[0]))
    first = next(iter(P["poses"].items()), None)
    if first:
        seen = []
        for f in L["faces"]:
            if (f["face"], f["mouth"]) not in seen: seen.append((f["face"], f["mouth"]))
        for fc, m in seen: cells.append((f"{fc} {m}", draw(first[0], first[1][0], fc, m, 1 / 3, lib=lib)[0]))
    if not cells: cells.append(("stand-in", draw("hero", "stand", "calm", "shut", 1 / 3, lib=lib)[0]))
    cw = max(160, max(im.shape[1] for _l, im in cells) + 16); ch = max(im.shape[0] for _l, im in cells) + 40; per = max(1, min(len(cells), 8))
    rows = -(-len(cells) // per); S = np.full((rows * ch, per * cw, 3), 255, np.uint8)
    for i, (label, im) in enumerate(cells):
        x0, y0 = (i % per) * cw, (i // per) * ch; h, w = im.shape[:2]; a = im[..., 3:] / 255.0; x = x0 + (cw - w) // 2
        S[y0 + 4:y0 + 4 + h, x:x + w] = (im[..., :3] * a + S[y0 + 4:y0 + 4 + h, x:x + w] * (1 - a) + .5).astype(np.uint8)
        cv2.putText(S, label[:22], (x0 + 6, y0 + ch - 12), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.imwrite(out, cv2.cvtColor(S, cv2.COLOR_RGB2BGR))
    return out, [l for l, _i in cells]


def _figure(person, kind, t, dur, seed, scale, lib):
    """(premultiplied RGBA of the figure moved, breathing and blinking at t, (x, y) of its feet in it)."""
    import cv2
    m = move(kind, t % dur, dur); a = alive(t, seed); pose = pose_at(kind, t % dur, dur)
    im, (ax, ay) = draw(person, pose, "blink" if a["blink"] else "calm", "shut", scale, lib=lib)
    piece = _find(lib, person, pose, "calm", "shut")[0]; way = -1.0 if piece and piece["facing"] == "left" else 1.0; h, w = im.shape[:2]
    sy, sx = stretch(m["squash"]); sy *= a["breath"]; th = math.radians(way * m["angle"]); sh = math.tan(math.radians(way * m["lean"]))
    A = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]]) @ np.array([[1, -sh], [0, 1]]) @ np.diag([sx, sy])
    corners = (np.array([[0, 0], [w, 0], [0, h], [w, h]], float) - (ax, ay)) @ A.T; lo, hi = corners.min(0).astype(int) - 2, corners.max(0).astype(int) + 2
    M = np.hstack([A, (-A @ np.array([ax, ay]) - lo)[:, None]]); size = (int(hi[0] - lo[0]), int(hi[1] - lo[1]))
    pm = _pm(im); out = cv2.warpAffine(pm, M, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    return out, (-lo[0] - way * m["dx"] * h, -lo[1] - m["dy"] * h)      # the feet as the frame should take them: moved by dx, dy


def _put(C, fig, feet, at):
    """A premultiplied figure on the frame C (RGB), its feet on at; what lies outside the frame is cut."""
    H_, W_ = C.shape[:2]; h, w = fig.shape[:2]; x0, y0 = int(round(at[0] - feet[0])), int(round(at[1] - feet[1]))
    a, b, c, d = max(0, x0), max(0, y0), min(W_, x0 + w), min(H_, y0 + h)
    if c > a and d > b: _layer(C, a, b, np.ascontiguousarray(fig[b - y0:d - y0, a - x0:c - x0]))


def timing(lib=None, secs=60.0, size=(1920, 1080), fps=30, figs=15):
    """Draws the figures of secs of film: three figures, their pictures made figs a second, the frame fps a second, cv2 only, one processor.
    {"s_frame": seconds a frame, "frames", "pictures": figure pictures made, "size", "changed": share of the last frame the figures cover}."""
    import time, cv2
    cv2.setNumThreads(1); W_, H_ = size; ground = np.full((H_, W_, 3), (205, 196, 178), np.uint8)
    who = list(people(lib)["poses"]) or ["hero"]; cast = [(who[i % len(who)], k, (W_ * (i + 1) / 4, H_ * .92)) for i, k in enumerate(("walk", "laugh", "point"))]
    n = max(1, int(round(secs * fps))); kept = [None] * len(cast); made = 0; C = ground
    t0 = time.perf_counter()
    for i in range(n):
        t = i / fps; tf = math.floor(t * figs + 1e-9) / figs; C = ground.copy()
        for j, (person, kind, at) in enumerate(cast):
            if kept[j] is None or kept[j][0] != tf: kept[j] = (tf, _figure(person, kind, tf, 4.0, j, 1.0, lib)); made += 1
            _put(C, *kept[j][1], at)
    took = time.perf_counter() - t0
    return {"s_frame": took / n, "frames": n, "pictures": made, "size": (W_, H_), "changed": float((C != ground).any(axis=2).mean())}


def _machine():
    import platform
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f: cpu = next((l.split(":", 1)[1].strip() for l in f if l.startswith("model name")), "")
    except OSError: cpu = ""
    return f"{cpu or platform.processor() or platform.machine()}, Python {platform.python_version()}"


if __name__ == "__main__":
    import sys
    args = sys.argv[1:]
    if args[:1] == ["sheet"] and len(args) >= 2:
        p, got = sheet(args[1], args[2] if len(args) > 2 else None); print(f"{p}: {len(got)} pictures")
    elif args[:1] == ["time"]:
        r = timing(args[1] if len(args) > 1 else None, float(args[2]) if len(args) > 2 else 60.0)
        print(f"{r['s_frame']:.4f} s a frame on one processor ({r['frames']} frames of {r['size'][0]}x{r['size'][1]}, {r['pictures']} figure pictures; {_machine()})")
    else: raise SystemExit("python -m whatifs.comicfig sheet OUT.png LIB  |  python -m whatifs.comicfig time LIB")
