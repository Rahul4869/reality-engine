"""THE STORY ROAD, a picture laid together by code: cut-outs on a ground, each turned, slid, sized or swapped on its own second, and a camera that glides over it. See docs/CURRENT/SYSTEM.md."""
# For what no picture maker and no clip maker holds: feet that turn about their heel on the frame of the squeak, three things on one exact line, one thing gone and nothing else moved by a hair. The pieces are pictures
# with a see-through ground (tools/cutout.py), drawn and looked at by the desk before they came into data/story/pieces: this module draws nothing and buys nothing. A film's file says it in a shot's field "layers":
#   {"ground": "shoes/floor.png" (or "" = the shot's own picture), "view": [{"t": 0, "at": [0.5, 0.75], "zoom": 2.0}, ...],
#    "pieces": [{"file": "shoes/shoe.png", "pivot": [0.5, 0.9], "shadow": 0.3, "keys": [{"t": 0, "at": [0.62, 0.7], "w": 0.2, "turn": 0, "show": true}, {"t": 0.3, "turn": -60}, ...]}, ...]}
# "at" = where the pivot stands, "w" = the piece's width, both as shares of the picture; "turn" = degrees with the clock; what a key does not say stays as it was. The times are the shot's planned ones and stretch with
# its real length, as its sounds do (storysound.score). "how" in a key = the way to it (HOW): soft when it says nothing, land (quick, then long to stop), leave (slow, then quick), even, over (a tenth past it and back).
# "h" = how high the piece is beside its own shape (1 = as drawn; 0.86 with a wider "w" = squashed), "lift" = how far it is off the ground, as a share of the picture: it goes up and its shadow stays, softer.
# A film with many moves is longer than a cell of the Sheet (its story lies in one): then the shot says only {"moves": "shoes/13"}, and what is written above stands under "13" in data/story/cuts/shoes.json (storycut).
# A piece whose file is not there: the whole field falls away and the shot is drawn and filmed as its words say.
from __future__ import annotations
import contextlib, functools, json, math, os, re
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

W, H = 1080, 1920
PIECES, KEYS = 16, 40           # the most pieces of a shot, the most keys of a piece
HOW = {"soft": lambda u: u * u * (3 - 2 * u), "land": lambda u: 1 - (1 - u) ** 4, "leave": lambda u: u ** 3, "even": lambda u: u, "over": lambda u: u * (4.70158 + u * (2.70158 * u - 6.40316))}      # the way to a key: 0 = the key before, 1 = this one
SHADOW = 0.3                    # how dark a piece lies on its ground when its file says nothing
_NAME, _GROUND = re.compile(r"[a-z0-9_-]+/[a-z0-9_-]+\.png"), re.compile(r"[a-z0-9_-]+/[a-z0-9_-]+\.(?:png|jpg)")

@contextlib.contextmanager
def size(w, h):
    """Everything laid, taken and cut inside draws at w by h: a set's long film is 1920 x 1080 (setfilm); a Short keeps W by H."""
    global W, H
    was = W, H; W, H = int(w), int(h)
    try: yield
    finally: W, H = was

def file(name): return name if os.path.isabs(name) else os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "pieces", *name.split("/"))
def cuts(name): return os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "cuts", name + ".json")

@functools.lru_cache(maxsize=64)
def _moves(name):
    """The moves of one shot from its film's file, read as if they stood in the shot; None = they are not there."""
    from whatifs import storyshort as ST
    film_, _, k = name.partition("/")
    if not re.fullmatch(r"[a-z0-9-]+/\d+", name): raise ST.Unread(f"'{name[:60]}' names no moves of a film")
    if not os.path.isfile(cuts(film_)): return None
    try:
        with open(cuts(film_), encoding="utf-8") as f: raw = json.load(f).get(k)
    except (OSError, ValueError): return None
    return read({**raw, "moves": ""}, f"the moves of {name}") if raw else None

def whole(lay): return _moves(lay["moves"]) if "moves" in lay else lay

def _alpha(path):
    import cv2
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    return im is not None and im.ndim == 3 and im.shape[2] == 4

def _ok_files(k, raw):
    import cv2
    g = raw.get("ground") or ""
    if g:
        gp = file(g)
        if not os.path.isfile(gp) or cv2.imread(gp) is None: return f"shot {k}: the ground file {gp} is missing or unreadable"
    for pc in raw.get("pieces") or []:
        pf = file(pc["file"])
        if not os.path.isfile(pf) or not _alpha(pf): return f"shot {k}: the piece file {pf} is missing or has no alpha channel"
    return ""

def bad_shot(k, raw):
    """One plain sentence naming shot k and the missing or unreadable layer file, or "" when every file is there."""
    if not isinstance(raw, dict): return ""
    if raw.get("moves"):
        name = str(raw["moves"]); film_, _, key = name.partition("/"); p = cuts(film_)
        if not os.path.isfile(p): return f"shot {k}: the moves file {p} is missing"
        try:
            with open(p, encoding="utf-8") as f: data = json.load(f)
        except (OSError, ValueError): return f"shot {k}: the moves file {p} cannot be read"
        entry = data.get(key) if isinstance(data, dict) else None
        if not isinstance(entry, dict): return f"shot {k}: no entry '{key}' in {p}"
        return _ok_files(k, entry)
    return _ok_files(k, raw)

def missing(st):
    """One plain sentence naming the shot and missing or unreadable layer or cut file of `st`, or "" when all are there."""
    from whatifs import storyshort as ST
    if st.get("_layers_bad"): return st["_layers_bad"][0]
    for k, x in enumerate(ST.shots(st), 1):
        if x.get("layers") and (why := bad_shot(k, x["layers"])): return why
    cp = cuts(str(st.get("id") or ""))
    if st.get("id") and os.path.isfile(cp):
        try:
            with open(cp, encoding="utf-8") as f: data = json.load(f)
        except (OSError, ValueError): return f"shot 1: the cuts file {cp} cannot be read"
        if isinstance(data, dict):
            for key, entry in sorted(data.items(), key=lambda kv: int(kv[0]) if str(kv[0]).isdigit() else 0):
                if isinstance(entry, dict) and "clip" in entry and (why := _ok_files(key, entry)): return why
    return ""


# ------------------------------------------------------------------ what a shot's file says
def read(raw, at):
    """The field "layers" of a shot, every number asked for; None when one of its files is not there. Raises storyshort.Unread with the first thing that is wrong."""
    from whatifs import storyshort as ST
    num = lambda *a: ST._f(*a, digits=4)      # a tenth of a dot: read to a hundredth, a leg stood five dots beside its man
    raw = ST._dict(raw, f"{at}: layers")
    if raw.get("moves"): got = _moves(str(raw["moves"])); return {"ground": got["ground"], "moves": str(raw["moves"])} if got else None
    two = lambda v, name, lo, hi: [num(x, lo, hi, name) for x in ST._list(v, name, 2, 2)]
    def name(v, may=False):
        v = str(v or "").strip()
        if (may and not v) or (_GROUND if may else _NAME).fullmatch(v): return v
        raise ST.Unread(f"{at}: '{v[:60]}' is no file of a piece")
    def keys(v, one, first):
        out = []
        for x in ST._list(v, f"{at}: keys", 1, KEYS):
            x = ST._dict(x, f"{at}: a key"); y = {"t": num(x.get("t") or 0, 0.0, 12.0, f"{at}: a key's t"), **one(x)}
            if x.get("how"):
                if str(x["how"]) not in HOW: raise ST.Unread(f"{at}: '{str(x['how'])[:40]}' is no way to come to a key: {', '.join(HOW)}")
                y["how"] = x["how"]
            if out and y["t"] < out[-1]["t"]: raise ST.Unread(f"{at}: a key comes before the one in front of it")
            out.append(y)
        if set(first) - set(out[0]): raise ST.Unread(f"{at}: the first key does not say {', '.join(sorted(set(first) - set(out[0])))}")
        return out
    def moved(x):
        y = {}
        if x.get("at") is not None: y["at"] = two(x["at"], f"{at}: a key's at", -1.0, 2.0)
        if x.get("w") is not None: y["w"] = num(x["w"], 0.01, 3.0, f"{at}: a key's w")
        if x.get("turn") is not None: y["turn"] = num(x["turn"], -720.0, 720.0, f"{at}: a key's turn")
        if x.get("h") is not None: y["h"] = num(x["h"], 0.3, 2.0, f"{at}: a key's h")
        if x.get("lift") is not None: y["lift"] = num(x["lift"], 0.0, 0.5, f"{at}: a key's lift")
        if x.get("show") is not None: y["show"] = x["show"] is True
        return y
    def piece(v): v[0] = {"turn": 0.0, "show": True, **{n: d for n, d in (("h", 1.0), ("lift", 0.0)) if any(n in k for k in v)}, **v[0]}; return v      # upright and seen from the first, when its file says nothing
    seen = lambda x: {"at": two(x.get("at"), f"{at}: a view's at", 0.0, 1.0), "zoom": num(x.get("zoom") or 1, 1.0, 4.0, f"{at}: a view's zoom")}
    out = {"ground": name(raw.get("ground"), True), "view": keys(raw["view"], seen, ()) if raw.get("view") else [],
           "pieces": [{"file": name(ST._dict(p, f"{at}: a piece").get("file")), "pivot": two(p.get("pivot") or [0.5, 0.5], f"{at}: a pivot", -1.0, 2.0), "shadow": num(SHADOW if p.get("shadow") is None else p["shadow"], 0.0, 1.0, f"{at}: a shadow"),
                       "keys": piece(keys(p.get("keys"), moved, ("at", "w")))} for p in ST._list(raw.get("pieces"), f"{at}: pieces", 0, PIECES)]}
    if not out["pieces"] and not out["view"]: raise ST.Unread(f"{at}: layers hold neither a piece nor a view")
    return out if all(os.path.isfile(file(n)) for n in [out["ground"]] * bool(out["ground"]) + [p["file"] for p in out["pieces"]]) else None

def _now(keys, t):
    """The values at second t: each goes from the last key that named it to the next one that does, the way that one says (HOW); "show" changes on its frame. The first key names them all."""
    out = {}
    for name in set(keys[0]) - {"how"}:
        said = [k for k in keys if name in k]; a = ([k for k in said if k["t"] <= t + 1e-6] or said[:1])[-1]; nxt = next((k for k in said if k["t"] > max(t, a["t"]) + 1e-6), None) if a["t"] <= t + 1e-6 else None; out[name] = a[name]
        if nxt is None or name == "show": continue
        u = (t - a["t"]) / (nxt["t"] - a["t"]); u = HOW[nxt.get("how", "soft")](u); mix = lambda p, q: p + (q - p) * u
        out[name] = [mix(p, q) for p, q in zip(a[name], nxt[name])] if isinstance(a[name], list) else mix(a[name], nxt[name])
    return out


# ------------------------------------------------------------------ the picture of one moment
@functools.lru_cache(maxsize=24)
def _piece(name, wide):
    """A cut-out in the size it is seen at most, its colors already weighed by how solid they are, on an empty edge of two pixels."""
    import cv2, numpy as np
    im = cv2.imread(file(name), cv2.IMREAD_UNCHANGED)
    if im is None or im.ndim != 3 or im.shape[2] != 4: raise RuntimeError(f"{name} is no cut-out")
    s = min(1.0, wide / im.shape[1]); a = im[:, :, 3:].astype(np.float32) / 255; im = np.concatenate([im[:, :, :3].astype(np.float32) * a, a], axis=2)
    if s < 1: im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    return cv2.copyMakeBorder(im, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))

def ground(path):
    """The ground as the film shows it: filled to W by H from its middle."""
    import cv2
    im = cv2.imread(path)
    if im is None: raise RuntimeError("the ground could not be read")
    h, w = im.shape[:2]; s = max(2 * W / w, 2 * H / h); im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC); h, w = im.shape[:2]; x, y = (w - 2 * W) // 2, (h - 2 * H) // 2
    return im[y:y + 2 * H, x:x + 2 * W]      # twice as fine as the film: the view may go near

def _px(m):
    """A move written for places (the corner of the picture is 0, 0) as OpenCV wants it: for the middles of the dots."""
    import numpy as np
    return np.float32((np.float64([[1, 0, -0.5], [0, 1, -0.5], [0, 0, 1]]) @ m @ np.float64([[1, 0, 0.5], [0, 1, 0.5], [0, 0, 1]]))[:2])

def frame(lay, base, t):
    """The picture at second t of the plan: base = ground(...). An array H by W by 3."""
    import cv2, numpy as np
    lay = whole(lay); v = _now(lay["view"] or [{"t": 0.0, "at": [0.5, 0.5], "zoom": 1.0}], t); z = max(1.0, v["zoom"]); cx, cy = (min(max(c, 0.5 / z), 1 - 0.5 / z) for c in v["at"])
    see = np.float64([[z, 0, W / 2 - z * cx * W], [0, z, H / 2 - z * cy * H], [0, 0, 1]]); g = base.shape[1] / W
    out = cv2.warpAffine(base, _px(see @ np.diag([1 / g, 1 / g, 1.0])), (W, H), flags=cv2.INTER_AREA if z < g else cv2.INTER_LINEAR if z < 1.2 * g else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    zoom = max([k["zoom"] for k in lay["view"]] or [1.0])
    for p in lay["pieces"]:
        n = _now(p["keys"], t)
        if not n["show"]: continue
        im = _piece(p["file"], round(W * zoom * max(k["w"] for k in p["keys"] if "w" in k))); ph, pw = im.shape[0] - 4, im.shape[1] - 4; s = max(0.001, n["w"]) * W / pw; tall = s * n.get("h", 1.0); r = math.radians(n["turn"]); c, d, e, f = s * math.cos(r), s * math.sin(r), tall * math.cos(r), tall * math.sin(r); up = n.get("lift", 0.0); px, py = 2 + p["pivot"][0] * pw, 2 + p["pivot"][1] * ph
        put = np.float64([[c, -f, n["at"][0] * W - c * px + f * py], [d, e, (n["at"][1] - up) * H - d * px - e * py], [0, 0, 1]])
        m = _px(see @ put); sigma, down = 0.012 * W * z * (1 + 12 * up), (0.006 + up) * H * z; reach = math.ceil(4 * sigma + down) + 3; ends = m @ np.float64([[0, im.shape[1], 0, im.shape[1]], [0, 0, im.shape[0], im.shape[0]], [1, 1, 1, 1]])
        x0, y0 = (max(0, math.floor(e.min()) - reach) for e in ends); x1, y1 = (min(most, math.ceil(e.max()) + reach) for e, most in zip(ends, (W, H)))      # only where the piece and its shadow lie: eight times as fast as the whole picture
        if x1 <= x0 or y1 <= y0: continue
        m[:, 2] -= (x0, y0); size = (x1 - x0, y1 - y0); q = cv2.warpAffine(im, m, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)); here = out[y0:y1, x0:x1]
        if p["shadow"]: a = cv2.GaussianBlur(cv2.warpAffine(q[:, :, 3], np.float32([[1, 0, 0], [0, 1, down]]), size), (0, 0), sigma); here *= 1 - p["shadow"] * max(0.45, 1 - 5 * up) * a[:, :, None]
        here *= 1 - q[:, :, 3:]; here += q[:, :, :3]
    return np.clip(out, 0, 255).astype(np.uint8)

def still(lay, base, out, t=0.0):
    """The picture as the shot opens (what the stranger and the cover see)."""
    import cv2
    if not cv2.imwrite(out, frame(lay, ground(base), t)): raise RuntimeError("the laid picture was not written")
    return out

def pipe(out, fps=30, size=None):
    """ffmpeg, waiting for the pictures of a shot one by one; size = the width and height of them, a Short's when nothing is said."""
    import subprocess
    size = size or (W, H)
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{size[0]}x{size[1]}", "-r", f"{fps:g}", "-i", "-", "-vf", TC.CODED, "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)

def film(lay, base, secs, planned, out, fps=30):
    """The shot as a clip of `secs` seconds; its keys were written for `planned` seconds."""
    g = ground(base); n = max(2, round(secs * fps)); p = pipe(out, fps)
    for i in range(n): p.stdin.write(frame(lay, g, i / fps * planned / max(0.1, secs)).tobytes())
    p.stdin.close()
    if p.wait(): raise RuntimeError("the laid shot could not be written")
    return out
