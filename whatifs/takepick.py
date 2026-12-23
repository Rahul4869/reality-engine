"""The take pick: code throws out the takes of a felt shot that are broken, still, the wrong way, the wrong man or the wrong gear, and finds the second in which it happens. See docs/CURRENT/SYSTEM.md."""
# It stands alone: numpy and OpenCV only, nothing of the pipeline is read at import (it also runs inside the clip machine, whatifs/cloud_motion.py). The rulings: FELT_MACHINE 2, FELTM_BRIEF part P.
from __future__ import annotations
import os
import cv2, numpy as np

# ---- THE BARS (FELT_MACHINE ruling 2, "THE EXAM"). Typed 23 Dec 2026 BEFORE one take was measured and never moved after a result.
BARS = {"kept_out": 1 / 20,          # code throws out at most 1 kept take in 20
        "caught": 0.70,              # of the takes labelled with a fault of CATCH, this share is thrown out
        "shots": 20}                 # fewer examined shots than this = the exam is void, whatever it says
CATCH = ("still", "wrong_way", "wrong_man", "broken_body")      # the labels' own words for the ruling's "still, frozen, wrong way, wrong man, broken"
# Tuned on the odd shots, examined once on the even ones: the shots of the CLIPS sorted by name, the first = odd. A picture goes with the half of its shot (one shot never in both halves).
# "The second overlaps": two numbers, no bar in the ruling - any overlap at all, and at least half of the picked second inside used_from_s..used_to_s - each beside its chance (the same
# length laid at every place it could stand in that clip).
# The kept one first (a finding, no rule): shots with a kept take and 2 or more takes that pass; the measures are RANKERS, typed here before any was read.
# THE RESULT (23 Dec 2026, the even shots, once, with the rules below as they stand): VOID by its size (13 shots) and BOTH BARS FAILED: kept takes thrown out 2 of 16, faults caught 2 of 5
# (DUET/REPORT_FELTP.md). No measure of RANKERS puts the kept take first more often than luck. So: this code throws out what is plainly broken; it does not pick the best.
RANKERS = ("amount", "peak", "contrast", "face_size", "sharp", "light", "zoom", "same_man")

# ---- THE RULES' NUMBERS, each with the place it comes from
WIDE = 360                           # a take is read at this width (as clipeye._frames, desk/mends-22dec)
CHANGE_GREY, FROZEN_S, FROZEN_PCT = 12, 1.5, 3.0      # clipeye.CHANGE_GREY, FROZEN_S, FROZEN_PCT: under 3% of the picture is another one by second 1.5 = frozen
FLAT_STD, SAME_MEAN = 4.0, 0.3       # cloud_motion.fault (duet/job58-freemotion): the middle frame is one flat tone; first, middle and last frame are the same
BLACK = 6.0                          # own: the picked second is black (mean grey of 255). cloud_motion's 'dark' (beside the first picture) needs that picture and stays there
STILL_GREY, STILL_MOST = 1.0, 10.0   # filmjudge.still_time (desk/onlywords-23dec): a frame each 0.1 s at 36 x 64, still = under 1 of 255; the ruling: over 10% of the cut window
JUMP, SPIKE, CUT_GREY = 6.0, 3.0, 30.0      # the ruling: a frame that changes 6 times the clip's median; own: or 30 of 255 (in a violent clip the median itself is high), and 3 times the steps around it
HEAD, TAIL = 12, 20                  # the ruling: the second lies after frame 12 and ends 20 frames before the end
CORE_S, MOST_S, GROW = 1.0, 2.0, 0.6      # the second: the 1.0 s of most change, grown to at most 2.0 s while the next bit changes at least 0.6 as much (own)
WAY_ZOOM, WAY_SHIFT, WAY_SIZE, WAY_SHARE = 0.10, 0.05, 0.20, 0.6      # own: the wrong way over the second = the ground 10% of size, the body 5% of the picture's height, or he himself 20% of size the
                                     # other way, in at least 60% of the steps
HIM_LEAST = 0.004                    # own: his strongest colour fills at least 0.4% of the frame, else his size is not read
MAN_LEAST, MAN_FACES, FACE_LEAST = 0.363, 3, 0.70     # opencv_zoo's own line for SFace: cosine from 0.363 = the same person; at least 3 faces read, each found with 0.70
MAN_MOVING = 0.25                    # own, tuned on the odd shots: a face that screams in rain falls to 0.32 and is still him; under 0.25 it is another man
FACE_WIDE = (0.20, 0.90)             # own: a face narrower (62 pixels, behind his arms: 0.07 of himself) or wider (one eye) than this share of the frame says nothing about who he is
GEAR_START, GEAR_LEAST = 0.08, 0.35  # own: his shirt's colour fills at least 8% of the box under his face in the first frame, and keeps at least 0.35 of that in the second
FACES = os.environ.get("TAKEPICK_FACES") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "faces")
YUNET, SFACE = "face_detection_yunet_2023mar.onnx", "face_recognition_sface_2021dec_int8bq.onnx"      # opencv_zoo: MIT (233 KB), Apache 2.0 (10.7 MB)
PICTURE = (".jpg", ".jpeg", ".png", ".webp")
LOOK_PROVEN = False                  # the look has no exam yet: it is never asked


# ------------------------------------------------------------------ reading
def _small(f): return f if f.shape[1] == WIDE else cv2.resize(f, (WIDE, max(2, round(f.shape[0] * WIDE / f.shape[1]))), interpolation=cv2.INTER_AREA)

def _read(path):
    """(its frames in colour, WIDE pixels wide; frames a second) - a picture is one frame at 0; ([], 0) = it cannot be read."""
    if str(path).lower().endswith(PICTURE):
        f = cv2.imread(str(path)); return ([_small(f)], 0.0) if f is not None else ([], 0.0)
    cap = cv2.VideoCapture(str(path)); fps = float(cap.get(cv2.CAP_PROP_FPS) or 0) or 24.0; out = []
    while True:
        ok, f = cap.read()
        if not ok: break
        out.append(_small(f))
    cap.release(); return out, fps if out else 0.0

def _grey(f, w, h): return cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (w, h), interpolation=cv2.INTER_AREA)

def _broken(v, fps):
    """What makes a take no take at all: 'unreadable', 'short', 'flat', 'frozen' - or ''."""
    if not v: return "unreadable"
    if len(v) < fps: return "short"
    a, b, c = (_grey(v[k], 180, 320).astype(np.int16) for k in (0, len(v) // 2, len(v) - 1))
    if b.std() < FLAT_STD: return "flat"
    if max(np.abs(a - b).mean(), np.abs(b - c).mean()) < SAME_MEAN: return "frozen"
    t = _grey(v[min(len(v) - 1, int(FROZEN_S * fps))], 180, 320).astype(np.int16)
    return "frozen" if 100.0 * float((np.abs(t - a) > CHANGE_GREY).mean()) < FROZEN_PCT else ""


# ------------------------------------------------------------------ the second
def _jumps(g):
    """(the steps i -> i+1 that are a jump, all steps, the biggest beside the median): JUMP times the median or CUT_GREY, SPIKE times the steps around it, AND the picture stays another one - a flash of
    lightning gives it back."""
    d = np.abs(np.diff(g, axis=0)).mean(axis=(1, 2)); med = max(float(np.median(d)), 0.2); out = []
    for i in np.flatnonzero(d > min(JUMP * med, CUT_GREY)):
        near = np.concatenate([d[max(0, i - 3):i], d[i + 1:i + 4]])
        if d[i] > SPIKE * float(np.median(near)) and min(float(np.abs(x - y).mean()) for x in g[max(0, i - 6):i + 1] for y in g[i + 1:i + 7]) > 0.5 * d[i]: out.append(int(i))
    return out, d, float(d.max() / med)

def _second(d, jumps, n, fps, cut_s=None):
    """The frames (from, to) of the second in which it happens: the CORE_S of most change between HEAD and TAIL and clear of every jump, grown to MOST_S; `cut_s` = the length the cut asks for
    instead. The jump is in it only when no place is free of one."""
    lo, hi = (HEAD, n - TAIL) if n >= HEAD + TAIL + 24 else (n // 8, n - n // 5); hi = max(hi, lo + 2)
    core = max(2, min(hi - lo, round((float(cut_s) if cut_s else CORE_S) * fps))); s = np.concatenate([[0.0], np.cumsum(d)])
    at = [(s[a + core - 1] - s[a], a) for a in range(lo, hi - core + 1)]; free = [x for x in at if not any(x[1] <= j < x[1] + core - 1 for j in jumps)]
    a = max(free or at, key=lambda x: (x[0], -x[1]))[1]; b = a + core
    if cut_s: return a, b
    mean, bit = (s[b - 1] - s[a]) / max(1, core - 1), max(1, round(fps / 8)); most = round(MOST_S * fps)
    while b - a + bit <= most:
        def new(x, y): return (s[y] - s[x]) / bit if x >= lo and y < hi and not any(x <= j < y for j in jumps) else -1.0
        left, right = new(a - bit, a), new(b - 1, b - 1 + bit)
        if max(left, right) < GROW * mean: break
        a, b = (a - bit, b) if left > right else (a, b + bit)
    return a, b


# ------------------------------------------------------------------ the way
def _flow(v, a, b):
    """For the steps of two frames from a to b: (how much what moves grows, in log of its size; how far the middle goes down against the sides, in heights of the picture)."""
    h = round(90 * v[0].shape[0] / v[0].shape[1]); g = [_grey(f, 90, h) for f in v[a:b:2]]
    x, y = np.meshgrid((np.arange(90) - 44.5) / h, (np.arange(h) - (h - 1) / 2) / h); one, nul = np.ones_like(x), np.zeros_like(x)
    A = np.stack([np.concatenate([p.ravel(), q.ravel()]) for p, q in ((one, nul), (nul, one), (x, y), (-y, x))], axis=1)      # shift, shift, growth, turn
    zoom, down = [], []
    for p, q in zip(g, g[1:]):
        f = cv2.calcOpticalFlowFarneback(p, q, None, 0.5, 3, 15, 3, 5, 1.2, 0); m = np.hypot(f[..., 0], f[..., 1]); w = np.where(m > 0.15, np.minimum(m, 3.0), 0.0).ravel()
        if w.sum() < 20: zoom.append(0.0); down.append(0.0); continue
        w2 = np.concatenate([w, w]); W = A * w2[:, None]; t = np.concatenate([f[..., 0].ravel(), f[..., 1].ravel()]) / h
        zoom.append(float(np.linalg.lstsq(W.T @ A, W.T @ t, rcond=None)[0][2]))
        mid = f[h // 5:-(h // 5), 22:68, 1]; side = np.concatenate([f[:, :13, 1], f[:, -13:, 1]], axis=1); down.append(float(np.median(mid) - np.median(side)) / h)
    return np.array(zoom), np.array(down)

def _size(v, a, b, hue):
    """How much HE grows from frame to frame of the second, in log of his size: the share of the frame in his strongest colour (`hue`, else the strongest of the first frame). The flow of the whole
    picture cannot say it: clouds that rush at the lens grow while he shrinks. None = too little of the colour."""
    if hue is None:
        c = cv2.cvtColor(v[0], cv2.COLOR_BGR2HSV).reshape(-1, 3); c = c[(c[:, 1] > 110) & (c[:, 2] > 50), 0]
        if len(c) < HIM_LEAST * v[0].shape[0] * v[0].shape[1]: return None
        hue = int(np.convolve(np.tile(np.bincount(c, minlength=180), 3), np.ones(9), "same")[180:360].argmax())
    s = np.array([_share(f, hue) for f in v[a:b:3]]); return np.diff(np.log(np.maximum(s, 1e-4))) / 2 if len(s) > 2 and s.max() >= HIM_LEAST else None

LENS = {"forward": 1, "back": -1}                                                   # felt.WAY's words: at the lens = he grows, away from it = he shrinks
OWN = {"own-eyes-down": {"down": 1, "up": -1}, "own-eyes-up": {"up": 1, "down": -1}}      # out of his own eyes the ground (or the sky) grows or shrinks
def _way(kind, zoom, down, size):
    """(the way it goes over the second: over 0 = as ordered, the share of the steps that go the other way, what counts as far) - None when the kind asks for no way that can be seen (a tiny man in a
    wide shot: the camera goes with him, up and down are not read)."""
    way, view = str(kind.get("way") or ""), str(kind.get("view") or ""); s = OWN.get(view, {}).get(way)
    if s: x, least = zoom * s, WAY_ZOOM
    elif way in LENS: x, least = size() if view not in OWN else zoom, WAY_SIZE; x = None if x is None else x * LENS[way]
    elif way in ("up", "down") and view != "tiny-in-wide": x, least = down * (1 if way == "down" else -1), WAY_SHIFT
    else: return None
    if x is None: return None
    return float(x.sum()), float((x < 0).mean()) if len(x) else 0.0, least


# ------------------------------------------------------------------ the man and his gear
_TOOLS = {}
def _tools():
    """(finder, reader) of faces, or None: the two model files are not there, or this OpenCV has no face reader. None = NOT CHECKED, never a fault and never a pass that is said."""
    if FACES not in _TOOLS:
        try: _TOOLS[FACES] = (cv2.FaceDetectorYN.create(os.path.join(FACES, YUNET), "", (WIDE, 640), FACE_LEAST), cv2.FaceRecognizerSF.create(os.path.join(FACES, SFACE), ""))
        except Exception: _TOOLS[FACES] = None
    return _TOOLS[FACES]

def _face(f):
    """(the box of the biggest face of a frame, its numbers) - None when there is none. Read at two sizes: the finder was made for faces of 10 to 300 pixels."""
    find, read = _tools(); best = None
    for k in (1.0, 0.4):
        g = f if k == 1.0 else cv2.resize(f, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); find.setInputSize((g.shape[1], g.shape[0])); r = find.detect(g)[1]
        for x in ([] if r is None else r):
            x = x.copy(); x[:14] /= k
            if best is None or x[2] > 1.2 * best[2]: best = x
    if best is None: return None
    e = read.feature(read.alignCrop(f, best)).ravel().astype(np.float64); return tuple(float(z) for z in best[:4]), e / max(1e-9, float(np.linalg.norm(e)))

def _under(f, box):
    """The part of a frame under his face: where the shirt is."""
    x, y, w, h = box; H, W = f.shape[:2]; return f[int(np.clip(y + 1.1 * h, 0, H)):int(np.clip(y + 4.0 * h, 0, H)), int(np.clip(x - 0.8 * w, 0, W)):int(np.clip(x + 1.8 * w, 0, W))]

def _share(crop, hue):
    c = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV); d = np.abs(c[..., 0].astype(int) - hue); return float(((np.minimum(d, 180 - d) <= 9) & (c[..., 1] > 110) & (c[..., 2] > 50)).mean())

_REFS = {}
def _ref(path):
    """(his face's numbers, the hue of his shirt or None) of the reference crop; None = no face in it."""
    if path not in _REFS:
        f = cv2.imread(str(path)); r = _face(_small(f)) if f is not None else None
        if r is None: _REFS[path] = None
        else:
            c = _under(_small(f), r[0]); c = cv2.cvtColor(c, cv2.COLOR_BGR2HSV).reshape(-1, 3) if c.size else np.zeros((0, 3), np.uint8); c = c[(c[:, 1] > 110) & (c[:, 2] > 50), 0]
            _REFS[path] = (r[1], int(np.bincount(c, minlength=180).argmax()) if len(c) > 200 else None)
    return _REFS[path]


# ------------------------------------------------------------------ one take
def code(path, kind, ref=None):
    """{"ok", "why": [faults], "second": (from_s, to_s), "m": {measures}} of one take. `kind` = a row of kinds.json; read of it: "view" (felt.VIEWS), "way" (a word of felt.WAY: the way it must go IN THE
    FILE - a clip that is played backwards is ordered the other way), "cut_s" (the seconds the cut needs, else the 1 to 2 s of most change). `ref` = the man's reference crop.
    What could not be looked at is named in m["not_checked"] and is no fault."""
    v, fps = _read(path); return _judge(v, fps, kind or {}, ref)

def _judge(v, fps, kind, ref):
    why, m = [], {"n": len(v), "fps": round(fps, 2), "not_checked": []}
    one = len(v) == 1 and not fps                               # a picture: no second, no way
    bad = ("flat" if _grey(v[0], 180, 320).std() < FLAT_STD else "") if one else _broken(v, fps)
    if bad: return {"ok": False, "why": ["broken"], "second": (0.0, 0.0), "m": dict(m, broken=bad)}
    a, b = 0, 1
    if not one:
        hue = (_ref(ref) or (None, None))[1] if ref and _tools() else None; g = np.stack([_grey(f, 36, 64) for f in v]).astype(np.int16); jumps, d, peak = _jumps(g); a, b = _second(d, jumps, len(v), fps, kind.get("cut_s"))
        t = g[a:b:max(1, round(fps / 10))]; still = 100.0 * float((np.abs(np.diff(t, axis=0)).mean(axis=(1, 2)) < STILL_GREY).mean()) if len(t) > 1 else 0.0
        m.update(still=round(still, 1), jumps=jumps, peak=round(peak, 2), amount=round(float(d[a:b - 1].mean()), 3))
        if g[a:b].mean() < BLACK: why.append("broken"); m["broken"] = "black"
        if any(a <= j < b - 1 for j in jumps): why.append("jump")
        if still > STILL_MOST: why.append("still")
        zoom, down = _flow(v, a, b); w = _way(kind, zoom, down, lambda: _size(v, a, b, hue)); m.update(zoom=round(abs(float(zoom.sum())), 3), grows=round(float(zoom.sum()), 3), sinks=round(float(down.sum()), 3))
        if w:
            m.update(way=round(w[0], 3), way_wrong=round(w[1], 2))
            if w[0] < -w[2] and w[1] >= WAY_SHARE: why.append("wrong_way")
        elif kind.get("way"): m["not_checked"].append("wrong_way")
    mid = [_grey(v[i], 180, 320) for i in np.linspace(a, b - 1, 1 if one else 5).round().astype(int)]
    m.update(contrast=round(float(np.mean([x.std() for x in mid])), 1), light=round(float(np.mean([x.mean() for x in mid])), 1), sharp=round(float(np.mean([cv2.Laplacian(x, cv2.CV_64F).var() for x in mid])), 1))
    if ref and str(kind.get("view") or "") != "inside": why += _man(v, a, b, one, ref, m)
    return {"ok": not why, "why": why, "second": (round(a / fps, 2), round(b / fps, 2)) if fps else (0.0, 0.0), "m": m}

def _man(v, a, b, one, ref, m):
    """The faults of the man: another face than the reference's (from the start, or he turns into another by the end of the second), his shirt's colour gone."""
    r = _ref(ref) if _tools() else None
    if r is None: m["not_checked"] += ["wrong_man", "wrong_gear"]; return []
    at = [0] if one else sorted(set(np.linspace(a, b - 1, 10).round().astype(int).tolist())); start = _face(v[0]); out = []
    fits = lambda x: x is not None and FACE_WIDE[0] <= x[0][2] / WIDE <= FACE_WIDE[1]; got = [(i, x) for i, x in ((i, _face(v[i])) for i in at) if fits(x)]
    m["faces"] = len(got)
    if len(got) < (1 if one else MAN_FACES): m["not_checked"] += ["wrong_man", "wrong_gear"]; return []
    m.update(same_man=round(float(np.median([x[1] @ r[0] for _i, x in got])), 3), face_size=round(float(np.median([x[0][2] for _i, x in got])) / WIDE, 3))
    end = float(np.median([x[1] @ r[0] for _i, x in got[-3:]])); m["same_man_end"] = round(end, 3)
    if m["same_man"] < (MAN_LEAST if one else MAN_MOVING) or (fits(start) and start[1] @ r[0] >= MAN_LEAST and end < MAN_MOVING): out.append("wrong_man")
    if r[1] is None or not fits(start) or one: m["not_checked"].append("wrong_gear"); return out
    sh = [_share(c, r[1]) for c in (_under(f, x[0]) for f, x in [(v[0], start)] + [(v[i], x) for i, x in got]) if c.size > 600]
    if len(sh) < 1 + MAN_FACES or sh[0] < GEAR_START: m["not_checked"].append("wrong_gear"); return out
    m["gear"] = round(float(np.median(sh[1:])) / sh[0], 2)
    return out + ["wrong_gear"] * (m["gear"] < GEAR_LEAST)


# ------------------------------------------------------------------ the pick
def look_proven():
    """May a look choose among the takes that pass? Only after it has passed its own exam on labelled takes; none has."""
    return LOOK_PROVEN

def choose(paths, kind, ref=None, look=None):
    """{"i", "why", "each"}: the first take (lowest seed first, as they come) that code finds nothing wrong with; None = none. `look(paths that pass, kind, ref)` -> its place among them or None is
    asked only when look_proven()."""
    each = [code(p, kind, ref) for p in paths]; ok = [i for i, r in enumerate(each) if r["ok"]]
    if not ok: return {"i": None, "why": "no take passes: " + "; ".join(f"{i + 1} {' and '.join(r['why'])}" for i, r in enumerate(each)) if each else "no take came", "each": each}
    open_ = sorted({w for w in each[ok[0]]["m"]["not_checked"]}); say = f"the first of {len(ok)} of {len(each)} that pass" + (f" (not checked: {', '.join(open_)})" if open_ else "")
    if look and look_proven() and len(ok) > 1:
        try: k = look([paths[i] for i in ok], kind, ref)
        except Exception as e: return {"i": ok[0], "why": f"{say}; the look failed ({type(e).__name__})", "each": each}
        if isinstance(k, int) and not isinstance(k, bool) and 0 <= k < len(ok): return {"i": ok[k], "why": f"the look's choice among {len(ok)} of {len(each)} that pass", "each": each}
        say += "; the look chose none"
    return {"i": ok[0], "why": say, "each": each}


# ------------------------------------------------------------------ the exam (labelled takes lie beside the build, never in the repository: python -m whatifs.takepick <folder> [odd|even] [rows.json])
# The kind of each labelled shot: {the clip's name begins with, or its shot: (view, way)}. TYPED from the takes' own order words and RECIPE.md before one take was measured; the longest name wins.
# c7_over2 was ordered the opposite way (he falls away from the lens) to be played backwards; c2_lg are legs before a plain wall (no ground = no way); a pull into cloud walls has no way to see.
KINDS = {"s1": ("own-eyes-down", "up"), "c2_lg": ("own-eyes-down", ""), "yank": ("medium", "up"), "inside": ("inside", ""), "glass": ("inside", ""), "face": ("extreme-close", ""), "mist": ("own-eyes-down", "up"),
         "tiny": ("tiny-in-wide", "up"), "c2_s2u": ("tiny-in-wide", "back"), "c4_t": ("tiny-in-wide", "back"), "last": ("own-eyes-up", ""), "hand": ("own-hands", ""), "fing": ("own-hands", ""),
         "tower": ("own-hands", ""), "c8_snapB": ("own-eyes-up", "down"), "crash": ("own-eyes-down", "down"), "drop": ("medium", "down"), "over": ("medium", "forward"), "c7_over2": ("medium", "back"),
         "limp": ("tiny-in-wide", ""), "blue": ("extreme-close", ""), "eye": ("extreme-close", ""), "drown": ("extreme-close", ""), "rain1": ("extreme-close", "")}
REF = "pictures/w1_frost_1.jpg"      # RECIPE step 2: the one reference of the man; the takes of rounds b, c1 to c4 (the first ten seconds) were made before it and are not held against it
OWN_RULE = {"still": ("still",), "wrong_way": ("wrong_way",), "wrong_man": ("wrong_man",), "broken_body": ("broken", "jump"), "wrong_gear": ("wrong_gear",)}

def _kind(name, shot):
    k = max((k for k in KINDS if name.startswith(k) or k == shot), key=lambda k: (name.startswith(k), len(k)), default=None); view, way = KINDS.get(k, ("medium", "")); return {"view": view, "way": way}

def _one(job):
    path, kind, ref = job; cv2.setNumThreads(2)
    try: return code(path, kind, ref)
    except Exception as e: return {"ok": False, "why": ["broken"], "second": (0.0, 0.0), "m": {"broken": f"crash: {type(e).__name__}: {e}"[:160], "not_checked": []}}

def _made(job):
    """Known faults made from one kept take: does its rule see them? {fault: caught}."""
    path, kind, ref, stranger = job; cv2.setNumThreads(2); v, fps = _read(path); r = _judge(v, fps, kind, ref); m, out = r["m"], {}; a, b = (round(x * fps) for x in r["second"])
    out["stands still"] = not _judge(v[:a + 6] + [v[a + 6]] * (len(v) - a - 6), fps, dict(kind, cut_s=2.0), None)["ok"]
    out["another scene joined in"] = "jump" in _judge(v[:len(v) // 2] + [cv2.flip(255 - f, 1) for f in v[len(v) // 2:]], fps, dict(kind, cut_s=2.6), None)["why"]
    if m.get("way") is not None: out["played backwards"] = "wrong_way" in _judge(v[::-1], fps, kind, None)["why"]
    if ref and stranger and m.get("same_man") is not None: out["another man's reference"] = "wrong_man" in _judge(v, fps, kind, stranger)["why"]
    return out

def _map(f, jobs, n):
    if n < 2: return [f(j) for j in jobs]
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(n) as p: return list(p.map(f, jobs))

def _table(rows):
    """The counts of one kind of file: rows = (label row, code's answer). Each pair = [thrown out, of]."""
    out = lambda rs: [sum(not r["ok"] for _x, r in rs), len(rs)]; kept = [x for x in rows if x[0]["kept"] == "yes"]; no = [x for x in rows if x[0]["kept"] == "no"]
    f = {k: [x for x in no if x[0]["fault"] == k] for k in sorted({x[0]["fault"] for x in no} - {"none"})}; o = {"any": [0, 0], "half": [0, 0], "any_chance": 0.0, "half_chance": 0.0}
    for x, r in kept:
        if not x["used_from_s"] or not r["second"][1]: continue
        a, b = float(x["used_from_s"]), float(x["used_to_s"]); p, q = r["second"]; n = r["m"]["n"] / r["m"]["fps"]; both = lambda s: max(0.0, min(b, s + q - p) - max(a, s)); at = np.linspace(0, n - (q - p), 60)
        for k, need in (("any", 1e-6), ("half", (q - p) / 2)): o[k][0] += both(p) >= need; o[k][1] += 1; o[k + "_chance"] += float(np.mean([both(s) >= need for s in at]))
    for k in ("any", "half"): o[k + "_chance"] = round(o[k + "_chance"] / max(1, o[k][1]), 2)
    return {"shots": len({x[0]["shot"] for x in rows}), "kept": out(kept), "caught": out([x for k in CATCH for x in f.get(k, [])]), "spares": out([x for x in no if x[0]["fault"] == "none"]),
            "faults": {k: out(v) for k, v in f.items()}, "own_rule": {k: [sum(bool(set(r["why"]) & set(OWN_RULE[k])) for _x, r in v), len(v)] for k, v in f.items() if k in OWN_RULE}, "overlap": o,
            "kept_out": [(x["file"], r["why"]) for x, r in kept if not r["ok"]]}

def first(rows, seed=1, turns=4000):
    """A FINDING, no rule: among the takes of a shot that pass, how often does the biggest (or the smallest) of a measure stand on a kept one? {measure: [hits, shots]}, the chance, and how often
    pure luck gives the best of all these measures as many hits (the labels shuffled inside each shot)."""
    sets = []
    for s in sorted({x["shot"] for x, _r in rows}):
        g = [(x["kept"] == "yes", r["m"]) for x, r in rows if x["shot"] == s and r["ok"]]
        if len(g) > 1 and 0 < sum(k for k, _m in g) < len(g): sets.append(g)
    picks = {"the first by name": [0] * len(sets)}
    for k in RANKERS:
        for word, sign in (("most", 1), ("least", -1)): picks[f"{word} {k}"] = [None if all(m.get(k) is None for _k, m in g) else max(range(len(g)), key=lambda i: (g[i][1].get(k) is not None, sign * (g[i][1].get(k) or 0))) for g in sets]
    def hits(kept): return {k: (sum(kept[j][i] for j, i in enumerate(p) if i is not None), sum(i is not None for i in p), sum(np.mean(kept[j]) for j, i in enumerate(p) if i is not None)) for k, p in picks.items()}
    kept = [[k for k, _m in g] for g in sets]; got = hits(kept); over = lambda h: max((a - c for a, _n, c in h.values()), default=0.0); rng = np.random.default_rng(seed)
    luck = float(np.mean([over(hits([rng.permutation(k).tolist() for k in kept])) >= over(got) - 1e-9 for _ in range(turns)])) if sets else 1.0
    return {"shots": len(sets), "chance": round(float(np.mean([np.mean(k) for k in kept])), 2) if sets else 0.0, "hits": {k: [int(a), n, round(float(c), 1)] for k, (a, n, c) in got.items()}, "luck": round(luck, 3)}

def exam(folder, half="even", jobs=1, out=None):
    """The exam of FELT_MACHINE 2 on a folder with LABELS.csv, clips/ and pictures/: the odd half to tune on, the even half once. Prints its table; {"clips", "pictures", "made", "said"}."""
    import csv, json
    with open(os.path.join(folder, "LABELS.csv"), encoding="utf-8") as f: lab = list(csv.DictReader(f))
    names = sorted({x["shot"] for x in lab if x["file"].startswith("clips/")}); names += sorted({x["shot"] for x in lab} - set(names)); mine = set(names[half == "even"::2]); lab = [x for x in lab if x["shot"] in mine]
    ref, late = os.path.join(folder, *REF.split("/")), lambda n: not n.startswith(("b", "c1_", "c2_", "c3_", "c4_")); ref = ref if os.path.exists(ref) else None; asks = []
    for x in lab: n = os.path.basename(x["file"]); asks.append((os.path.join(folder, *x["file"].split("/")), _kind(n, x["shot"]), ref if late(n) else None))
    rows = list(zip(lab, _map(_one, asks, jobs))); r = {"half": half}
    for k in ("clips", "pictures"): r[k] = _table([x for x in rows if x[0]["file"].startswith(k)])
    stranger = os.path.join(folder, "pictures", "w8_shut.jpg"); stranger = stranger if os.path.exists(stranger) else None; made = {}
    for d in _map(_made, [(*q, stranger) for x, q in zip(lab, asks) if x["file"].startswith("clips/") and x["kept"] == "yes"], jobs):
        for k, v in d.items(): made.setdefault(k, [0, 0]); made[k][0] += bool(v); made[k][1] += 1
    c = r["clips"]; r["made"] = made; a, b = c["kept"], c["caught"]; good = (a[0] <= BARS["kept_out"] * a[1], b[1] > 0 and b[0] >= BARS["caught"] * b[1])
    r["said"] = ("VOID (%d shots, %d asked); on its numbers: " % (c["shots"], BARS["shots"]) if c["shots"] < BARS["shots"] else "") + f"kept takes thrown out {a[0]} of {a[1]}: {'holds' if good[0] else 'FAILS'}; faults caught {b[0]} of {b[1]}: {'holds' if good[1] else 'FAILS'}"
    print(f"THE EXAM, {half} shots\n{r['said']}\nmade-up faults caught: {made}")
    for k in ("clips", "pictures"): print(k, *(f"  {a}: {b}" for a, b in r[k].items()), sep="\n")
    if out: json.dump({"r": r, "rows": [(x, y) for x, y in rows]}, open(out, "w", encoding="utf-8", newline="\n"))
    return r

if __name__ == "__main__":
    import sys
    exam(sys.argv[1], (sys.argv[2:] + ["even"])[0], jobs=2, out=(sys.argv[3:] + [None])[0])
