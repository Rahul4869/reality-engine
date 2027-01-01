"""A PAINTING THAT LIVES: layers in depth, each bent by fields of its own (hair, cloth, breath, eyelids, a drink that sinks), with rain, light and camera. See docs/CURRENT/SYSTEM.md."""
# usage: python -m whatifs.paintlive PLAN.json OUT_FOLDER [from to]      writes f00000.jpg ...; places are shares of the picture (0..1, 0..1), sizes shares of its width
# plan: w h fps secs, cam {push slide ease}, layers from the back to the front: {pic, green | magenta, mask, cell [i, n] = the i-th of n equal fields side by side ([i, n, pad]: wider by pad fields on both sides), path [[t, x, y, how high, degrees], ...] + pin = a thing on its own way, near, fields, lids, dots, freeze = the second at which its fields stand still, disc | hole [x, y, r] = only this circle of it, or all but it} | {poses} (whatifs/poses.py) | {piece} (whatifs/skyfx.py), rain {n, stop, wind, col}, sweep [{x0 x1 t0 t1 w top col k}], sparks [{at n t0 speed}], shade k, soft [n, r] = the first n layers out of focus, cuts [{t0, look [x, y, times] or the way of the camera [[t, x, y, times], ...] with all pieces, and anything of the plan}] = several views on one clock
# fields: wave {still, r, amp, f, len, lean} = everything outside the polygon "still" swings, the more the farther from it | pull {at r d} | turn {at r deg} | swell {at r k} | burst {at r amp f len}; each with when {f ph} or {t0 t1} or {shake}, and "in" (a polygon it stays in)
import json, math, os, sys
import cv2, numpy as np

LOST = set()      # the pieces a machine had to leave out, each named once
from whatifs import paintband as PB, truecolour as TC

FAST = True        # the fast drawing: a warp only in the box where a layer can show (and, with fields, only where something moves), fixed-point maps (cv2.convertMaps) kept per layer and re-used on a redraw, a still layer drawn once while its places repeat, blurs at quarter size. False = the old full-frame drawing below, kept as its measure (tests/test_paintfast_28dec.py compares the two)
_GRID = {}


def _grid2(w, h):
    """The frame's (X, Y) float grids, made once a picture size (read-only everywhere it is used)."""
    if (w, h) not in _GRID: _GRID[w, h] = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    return _GRID[w, h]


def _blurq(im, sigma):
    """A Gaussian blur: at quarter size where the eye cannot tell (a wide softening), full size for a fine one."""
    if not FAST or sigma <= 2: return cv2.GaussianBlur(im, (0, 0), sigma)
    h, w = im.shape[:2]; q = 4
    return cv2.resize(cv2.GaussianBlur(cv2.resize(im, (max(1, w // q), max(1, h // q)), interpolation=cv2.INTER_AREA), (0, 0), sigma / q), (w, h), interpolation=cv2.INTER_LINEAR)


def _aff_box(A, sb, sshape, dshape, msrc=0):
    """The (ys, xs) of the destination frame through which the source box sb (slices, widened by msrc source pixels) can show under the dest->source affine A (2x3); None = nothing of it can show. A box touching a source edge runs to that frame edge (a replicated edge shows there)."""
    if sb is None: return None
    sh, sw = sshape; dh, dw = dshape; m = int(math.ceil(msrc))
    y0, x0, y1, x1 = max(0, sb[0].start - m), max(0, sb[1].start - m), min(sh, sb[0].stop + m), min(sw, sb[1].stop + m)
    try: F = np.linalg.inv(np.vstack([np.asarray(A, float), [0, 0, 1]]))
    except np.linalg.LinAlgError: return (slice(0, dh), slice(0, dw))
    pts = np.array([[x0, y0, 1], [x1, y0, 1], [x0, y1, 1], [x1, y1, 1]], float) @ F.T
    bx0, bx1 = int(math.floor(pts[:, 0].min())) - 2, int(math.ceil(pts[:, 0].max())) + 2
    by0, by1 = int(math.floor(pts[:, 1].min())) - 2, int(math.ceil(pts[:, 1].max())) + 2
    if sb[1].start == 0: bx0 = 0
    if sb[1].stop == sw: bx1 = dw
    if sb[0].start == 0: by0 = 0
    if sb[0].stop == sh: by1 = dh
    bx0, by0, bx1, by1 = max(0, bx0), max(0, by0), min(dw, bx1), min(dh, by1)
    return (slice(by0, by1), slice(bx0, bx1)) if bx1 > bx0 and by1 > by0 else None


def _warp1(src, A, box, interp, border):
    """src sampled through the dest->source affine A, only into box: warpAffine (no maps to build)."""
    ys, xs = box
    M = np.float32([[A[0][0], A[0][1], A[0][2] + A[0][0] * xs.start + A[0][1] * ys.start],
                    [A[1][0], A[1][1], A[1][2] + A[1][0] * xs.start + A[1][1] * ys.start]])
    return cv2.warpAffine(src, M, (xs.stop - xs.start, ys.stop - ys.start), flags=interp | cv2.WARP_INVERSE_MAP, borderMode=border)


def _within(p, s, n):
    """Where a bent painting is read: p less its bend s, and never past the painting's own rim where the unbent one still covers. A field that pushes at the rim opened a black edge there (film one, 30 Dec 2026)."""
    q = p - s
    return np.where((p >= 0) & (p <= n - 1), np.clip(q, 0, n - 1), q).astype(np.float32)

def _field_maps(L, A, box, t):
    """The fixed-point maps (cv2.convertMaps) of layer L through affine A into box, its fields at t applied; kept on the layer and re-used while box, affine, second and any mouth scaling stand. The displacement is counted on the source slice the box samples."""
    mouth = tuple(tuple(g["f"].get("d") or ()) for g in L.F if isinstance(g.get("f"), dict) and g["f"].get("_mouth"))
    sig = (box, tuple(float(x) for row in A for x in row), t, mouth)
    if getattr(L, "_fmap", None) and L._fmap[0] == sig: return L._fmap[1], L._fmap[2]
    ys, xs = box
    X = np.arange(xs.start, xs.stop, dtype=np.float32)[None, :]; Y = np.arange(ys.start, ys.stop, dtype=np.float32)[:, None]
    px = (A[0][0] * X + A[0][1] * Y + A[0][2]).astype(np.float32); py = (A[1][0] * X + A[1][1] * Y + A[1][2]).astype(np.float32)
    x0, x1 = max(0, int(math.floor(float(px.min()))) - 3), min(L.w, int(math.ceil(float(px.max()))) + 4)
    y0, y1 = max(0, int(math.floor(float(py.min()))) - 3), min(L.h, int(math.ceil(float(py.max()))) + 4)
    if x1 <= x0 or y1 <= y0: x0, y0, x1, y1 = 0, 0, L.w, L.h
    dx, dy = L.moved(t, (slice(y0, y1), slice(x0, x1)))
    sx = cv2.remap(dx, px - x0, py - y0, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    sy = cv2.remap(dy, px - x0, py - y0, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    mx, my = cv2.convertMaps(_within(px, sx, L.w), _within(py, sy, L.h), cv2.CV_16SC2)
    L._fmap = (sig, mx, my); return mx, my


def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
FOLD_LEAST = .15      # no spot of a bent painting is pressed under so much of its size: under it a viewer sees a smear, under 0 a second edge

def cam_clamp(cx, cy, z, roll, w, h):
    """A camera place inside the picture: no rolled or zoomed frame ever shows beyond its edge."""
    a = float(h) / max(1.0, float(w)); r = math.radians(float(roll or 0.0)); c, s = abs(math.cos(r)), abs(math.sin(r))
    zmin = max(1.0, c + a * s, c + s / a)
    z = max(float(z or 1.0), zmin)
    ex, ey = (c + a * s) / (2 * z), (s / a + c) / (2 * z)
    return min(max(float(cx), ex), 1.0 - ex), min(max(float(cy), ey), 1.0 - ey), z

def _cam_ease(k, u):
    u = min(1.0, max(0.0, float(u)))
    if k == "in": return u * u
    if k == "out": return 1.0 - (1.0 - u) ** 2
    if k == "io": return u * u * (3.0 - 2.0 * u)
    if k == "snap": return 1.0 if u >= 1.0 else 0.0
    return u

def cam_at(C, t):
    """The camera at local second t from keys [t, x, y, zoom, roll, ease]: the place in the picture at its middle, zoom and roll in degrees."""
    K = [k for k in (C or {}).get("keys") or [] if isinstance(k, (list, tuple)) and len(k) >= 4]
    if not K: return .5, .5, 1.0, 0.0
    K = sorted(K, key=lambda k: float(k[0]))
    def row(k): return float(k[0]), float(k[1]), float(k[2]), float(k[3]), float(k[4]) if len(k) > 4 and isinstance(k[4], (int, float)) else 0.0
    if t <= row(K[0])[0]: return row(K[0])[1:]
    if t >= row(K[-1])[0]: return row(K[-1])[1:]
    for a, b in zip(K, K[1:]):
        ta, tb = row(a), row(b)
        if ta[0] <= t <= tb[0]:
            u = 0.0 if tb[0] <= ta[0] else (t - ta[0]) / (tb[0] - ta[0])
            e = a[5] if len(a) > 5 and isinstance(a[5], str) else "lin"
            v = _cam_ease(e, u)
            return tuple(ta[i] + (tb[i] - ta[i]) * v for i in range(1, 5))
    r = row(K[-1]); return r[1:]


def _cam_keys(C):
    """The keys of a camera with a timed move, or nothing for the older camera."""
    return C.get("keys") if isinstance(C, dict) and isinstance(C.get("keys"), list) and C["keys"] else None


def cam_zf(C):
    """The finer drawing scale of a camera with keys: its largest zoom, kept between 1.02 and 1.6."""
    K = _cam_keys(C)
    if not K: return 1.0
    zs = [float(k[3]) for k in K if isinstance(k, (list, tuple)) and len(k) >= 4]
    return min(1.6, max(1.02, max(zs) if zs else 1.0))


def when(w, t, i=0):
    """How strong a field is at second t: a swing, a move from t0 to t1, or a trembling; "hold" [a, b] gives only that stretch of time."""
    k = 1.0
    if "f" in w: k = math.sin(2 * math.pi * w["f"] * t + w.get("ph", 0)) * (1 + 0.25 * math.sin(2.3 * t + i))
    if "t0" in w: k *= float(smooth((t - w["t0"]) / max(1e-3, w["t1"] - w["t0"])))
    if "shake" in w: k *= 1 + w["shake"] * (math.sin(61 * t + i) + math.sin(97 * t + 2 * i)) if w.get("on_top") else w["shake"] * (0.6 * math.sin(61 * t + i) + 0.4 * math.sin(97 * t + 2 * i))
    return k


def poly(p, w, h, soft=0):
    m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [np.round(np.array(p) * [w, h]).astype(np.int32)], 255); return cv2.GaussianBlur(m, (0, 0), soft).astype(np.float32) / 255 if soft else m


def one_of(im, i, n, pad=0):
    """The i-th of n equal fields of a sheet, wider by pad fields on both sides; what belongs to a neighbour's figure is painted over with the plain ground; figures that touch are parted at the border of their fields."""
    h, w = im.shape[:2]; c = w / n; q = im[:, :, :3].astype(np.int16); ground = np.median(q[2:max(6, h // 100)].reshape(-1, 3), axis=0); m = (np.abs(q - ground).max(2) > 60).astype(np.uint8); k, lab = cv2.connectedComponents(m, connectivity=8); F = np.minimum((np.arange(w) / c).astype(int), n - 1); M = np.stack([np.bincount(lab[:, F == f].ravel(), minlength=k) for f in range(n)]); far = M[i] < .35 * M.max(0); far[0] = False; both = (M >= .35 * M.max(0)).sum(0) > 1; both[0] = False
    out = far[lab] | both[lab] & (F != i); own = cv2.dilate((~out & (m > 0)).astype(np.uint8), np.ones((5, 5))); bad = (cv2.dilate(out.astype(np.uint8), np.ones((5, 5))) > 0) & (own == 0); im = im.copy(); im[:, :, :3][bad] = ground; a, b = int(round((i - pad) * c)), int(round((i + 1 + pad) * c)); im = im[:, max(0, a):min(w, b)]
    return cv2.copyMakeBorder(im, 0, 0, max(0, -a), max(0, b - w), cv2.BORDER_CONSTANT, value=[float(v) for v in ground] + [0] * (im.shape[2] - 3)) if a < 0 or b > w else im


def _edge_free(a):
    """A thin stroke that touches the upper or a side edge of its cut-out ends there: the warp repeats the edge's own points, so two strokes of light round a thing became two dark cables up to the top of the frame (30 Dec 2026)."""
    if a.ndim != 2 or min(a.shape) < 40 or bool((a >= 1).all()): return a
    for row in (np.s_[0, :], np.s_[:, 0], np.s_[:, -1]):
        on = (a[row] > 0).astype(np.int8); n = len(on)
        if not on.any() or on.all(): continue
        d = np.flatnonzero(np.diff(np.r_[0, on, 0]))
        thin = [(s, e) for s, e in zip(d[::2], d[1::2]) if e - s < .12 * n]
        if thin:
            a = a.copy(); line = a[row]
            for s, e in thin: line[s:e] = 0
    return a


class Clip:
    """A clip's pictures, read as they are asked for: one of 60 a second held whole took 2 GB, and a drawing machine holds several clips in each of its workers."""
    def __init__(self, path):
        self.path = path; self.cap = cv2.VideoCapture(path); self.rate = self.cap.get(cv2.CAP_PROP_FPS) or 24.0; self.n = max(0, int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0))
        ok, self.pic = self.cap.read(); self.at = 0; self.old = not TC.shifted(path)      # what it is painted beside is coded by the numbers of today
        if ok and not self.old: self.pic = TC.seen(self.pic)
        if not ok: self.n = 0      # no first picture: no clip

    def __len__(self): return self.n

    def __getitem__(self, i):
        if i == self.at: return self.pic
        if i < self.at: self.cap = cv2.VideoCapture(self.path); self.at = -1
        while self.at < i - 1: self.cap.grab(); self.at += 1
        ok, f = self.cap.read(); self.at += 1
        if ok: self.pic = f if self.old else TC.seen(f)      # a picture that does not come: the one before stands
        return self.pic


class Layer:
    def __init__(self, L, folder):
        self.L = L; im = cv2.imread(os.path.join(folder, L["pic"]), cv2.IMREAD_UNCHANGED); assert im is not None, f"no picture {L['pic']}"
        if L.get("cell"): im = one_of(im, *L["cell"])
        im = self.fitted(im, L.get("fit")); self.rgb = im[:, :, :3].astype(np.float32); h, w = self.h, self.w = im.shape[:2]; a = im[:, :, 3].astype(np.float32) / 255 if im.shape[2] == 4 else np.ones((h, w), np.float32)
        if L.get("green") or L.get("magenta"): a = self.cut(bool(L.get("magenta")))
        if L.get("mask"): a = cv2.imread(os.path.join(folder, L["mask"]), 0); a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        for k in ("disc", "hole"):
            if L.get(k): x, y, r = L[k]; X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); m = np.clip(r * w - np.hypot(X - x * w, Y - y * h) + .5, 0, 1); a = a * (m if k == "disc" else 1 - m)
        self.a = a = _edge_free(a); self.F = [self.field(f, i) for i, f in enumerate(L.get("fields", []))]; self.lids = [self.lid(e) for e in L.get("lids", [])]
        ys, xs = np.nonzero(a > 0); self.abox = (slice(int(ys.min()), int(ys.max()) + 1), slice(int(xs.min()), int(xs.max()) + 1)) if len(ys) else None   # where anything of this layer can show, in its own pixels
        self.aone = bool((a >= 1).all()); self.seen_static = not self.lids and not L.get("ember") and not L.get("gold")
        self.dbound = self._dbound(); self._cache = None; self._fmap = None; self.film = None
        if isinstance(L.get("film"), dict) and L["film"].get("pic"): self._comes_alive(L["film"], folder)

    def _comes_alive(self, q, folder):
        """RULES 81: the painting moves. q = {"pic": its clip, "t0": the second of the view it starts at, "skip": seconds of it already seen, "speed"}: the clip's pictures stand in the painting's place, the
        camera, the beings laid in, the effects and the words stay as planned. A clip that cannot be read costs the movement, never the shot."""
        v = Clip(os.path.join(folder, str(q["pic"]))); rate = v.rate
        if len(v) < 2: print(f"[WARN] the clip {q['pic']} could not be read: the painting stands still", flush=True); return
        self.film = {"v": v, "rate": rate * float(q.get("speed") or 1), "t0": float(q.get("t0") or 0), "skip": float(q.get("skip") or 0), "at": -1, "sway": q.get("sway")}
        self.h, self.w = v[0].shape[:2]; self.a = np.ones((self.h, self.w), np.float32); self.aone, self.F, self.lids = True, [], []; self.abox = (slice(0, self.h), slice(0, self.w)); self.dbound = 0.0; self.seen_static = True; self.turn_to(0.0)

    def turn_to(self, t):
        """The clip's picture of second t of its view: the last one stands when it is over."""
        q = self.film; at = lambda s: min(len(q["v"]) - 1, max(0, int((max(0.0, s - q["t0"]) * q["rate"]) + q["skip"] * q["rate"] + 1e-6)))
        if q.get("sway") and t > float(q["sway"]["from"]): return self._sways(t)
        n = at(t); m = at(t + q["ahead"]) if q.get("ahead") else n      # in a held breath the camera and the light stay on the film's second
        if (n, m) != q["at"]: q["at"] = (n, m); self.rgb = (goes_on(q["v"][n], q["v"][m]) if m != n else q["v"][n]).astype(np.float32); self._cache = None

    def _sways(self, t):
        """The film's last picture after the last word ("sway" = {"from": that second, "a": seconds, "per": seconds}): its clip is played out slowly, then drifts back over its last moment and forth again, softly from picture to picture: water, hair and breath go on, nothing new happens."""
        q = self.film; s = q["sway"]; last = len(q["v"]) - 1; rate = q["v"].rate; came = min(last, (max(0.0, float(s["from"]) - q["t0"]) + 0.0) * q["rate"] + q["skip"] * q["rate"])
        slow = q["rate"] * SWAY_SLOW; out_s = (last - came) / slow; since = t - float(s["from"]); back = min(float(last), float(s["a"]) * rate)
        x = came + since * slow if since < out_s else last - back * (0.5 - 0.5 * math.cos(2 * math.pi * (since - out_s) / float(s["per"])))
        if "roll" not in q:      # the few pictures it drifts over, held: a clip is read forward only
            low = max(0, int(min(came, last - back))); q["low"], q["roll"] = low, [np.array(q["v"][i]) for i in range(low, last + 1)]
        i = min(len(q["roll"]) - 1, max(0, int(x - q["low"]))); j = min(len(q["roll"]) - 1, i + 1); u = min(1.0, max(0.0, x - q["low"] - i))
        self.rgb = cv2.addWeighted(q["roll"][i], 1 - u, q["roll"][j], u, 0).astype(np.float32); q["at"] = -1; self._cache = None

    def _dbound(self):
        """A safe bound, in this painting's pixels, on how far its fields can move a point (the mouth may scale its pull by up to about one and a half: bounded twice)."""
        w, b = self.w, 0.0
        for f in self.L.get("fields", []):
            if not isinstance(f, dict): continue
            wh = f.get("when", {}) or {}; vb = 1.3 if "f" in wh else 1.0
            if "shake" in wh: vb = max(vb, 1 + 2 * abs(wh["shake"])) if wh.get("on_top") else max(vb, abs(wh["shake"]))
            k = f.get("kind")
            if k == "wave": b += (abs(f["amp"]) * 1.25 + sum(abs(x) for x in f.get("lean", [0, 0])) * .5) * w
            elif k == "pull": d = f.get("d") or [0, 0]; b += max(abs(d[0]), abs(d[1])) * w * vb * 2
            elif k == "swell": b += abs(f["k"]) * max(f["r"] if isinstance(f["r"], list) else [f["r"]]) * w * vb
            elif k == "turn": b += abs(math.radians(f["deg"])) * max(f["r"] if isinstance(f["r"], list) else [f["r"]]) * w * vb
            elif k == "burst": b += abs(f["amp"]) * w
            elif k == "late": b += abs(f.get("r", 0)) * .75 * w
        return b

    @staticmethod
    def fitted(im, tall):
        """A painting shown much smaller than it was painted is made small once, so that its ink lines do not flicker."""
        k = (tall or 1e9) / im.shape[0]; return cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im

    def cut(self, magenta=False):
        """The figure cut from plain green, or from plain magenta if it wears green; what is left of that colour at its edge is taken out."""
        b, g, r = cv2.split(self.rgb); over = np.minimum(b, r) - g if magenta else g - np.maximum(b, r); a = 1 - smooth((over - 28) / 70); x = np.maximum(over, 0) * (1 - 0.12 * a) * (cv2.dilate(1 - a, np.ones((9, 9))) > 0.02)
        for c in ((0, 2) if magenta else (1,)): self.rgb[:, :, c] -= x
        return cv2.erode(a, np.ones((3, 3)))

    def grid(self):
        return np.meshgrid(np.arange(self.w, dtype=np.float32), np.arange(self.h, dtype=np.float32))

    def field(self, f, i):
        """What never changes of a field is counted once: its weight and its phase."""
        w, h = self.w, self.h; X, Y = self.grid(); k = f["kind"]; g = {"f": f, "i": i}
        if k == "wave":
            d = cv2.distanceTransform(255 - poly(f["still"], w, h), cv2.DIST_L2, 5) / w; g["m"] = np.clip(d / f["r"], 0, 1) ** f.get("pow", 1.4); g["p"] = 2 * np.pi * (d / f["len"]) + 2.1 * np.sin(X / w * 9 + 1.3) + 1.7 * np.sin(Y / w * 11)
        else:
            x, y = f["at"][0] * w, f["at"][1] * h; r = f["r"] if isinstance(f["r"], list) else [f["r"], f["r"]]; g["dx"], g["dy"] = X - x, Y - y; q = np.hypot(g["dx"] / (r[0] * w), g["dy"] / (r[1] * w)); core = f.get("core", 0); g["m"] = 1 - smooth((q - core) / (1 - core)) if k != "burst" else smooth(q / 0.35) * (1 - smooth((q - 0.75) / 0.25)); g["q"] = q
        if f.get("in"): g["m"] = g["m"] * poly(f["in"], w, h, f.get("soft", 0.0025) * w)
        g["m"] = g["m"].astype(np.float32); return g

    def moved(self, t, sl=None):
        """By how many pixels every point of the painting has moved at second t; sl (two slices) counts only that part of it. A bend that would fold the painting over itself or tear it thin is made smaller until it does not (unfolded)."""
        k = self.unfolded(min(t, self.L.get("freeze", 1e9))); dx, dy = self._bent(t, sl); return (dx, dy) if k >= 1 else (dx * k, dy * k)

    def unfolded(self, t):
        """The share of this second's bend that keeps every spot of the painting at least FOLD_LEAST of its size: 1 = all of it. Looked at on a coarse net over the whole painting, so that every part of it is held by the same share."""
        if any(g["f"].get("kind") == "late" for g in self.F): return 1.0      # what trails behind has a memory of its own
        if getattr(self, "_held_at", (None,))[0] == t: return self._held_at[1]
        n = max(2, int(self.w / 240)); dx, dy = self._bent(t, (slice(0, self.h, n), slice(0, self.w, n))); k = 1.0
        if min(dx.shape) >= 3:
            (xy, xx), (yy, yx) = np.gradient(dx, n), np.gradient(dy, n); tr, det = xx + yy, xx * yy - xy * yx; least = lambda q: float((1 + q * tr + q * q * det).min())
            if least(1.0) < FOLD_LEAST:
                lo, hi = 0.0, 1.0
                for _ in range(12): m = (lo + hi) / 2; lo, hi = (m, hi) if min(least(m), least(m / 2)) >= FOLD_LEAST else (lo, m)
                k = lo
        self._held_at = (t, k); return k

    def _bent(self, t, sl=None):
        w = self.w; shape = (self.h, w) if sl is None else tuple(len(range(*q.indices(n))) for q, n in zip(sl, (self.h, w)))
        dx = np.zeros(shape, np.float32); dy = np.zeros_like(dx); z = self.L.get("freeze", 1e9); t = min(t, z)
        for g0 in self.F:
            g = g0 if sl is None else {k: (v[sl] if isinstance(v, np.ndarray) else v) for k, v in g0.items()}
            f, m, i = g["f"], g["m"], g["i"]; k = f["kind"]
            if k == "wave": o = 2 * np.pi * f["f"] * t; gust = 0.75 + 0.45 * math.sin(1.9 * t + i) * math.sin(0.83 * t + 1); s = np.sin(o - g["p"]); c = np.sin(1.31 * o - 0.8 * g["p"] + 1.1); a = f["amp"] * w * gust; lean = f.get("lean", [0, 0]); dx += m * (a * (0.65 * s + 0.35 * c) + lean[0] * w * (gust - 0.75)); dy += m * (a * 0.7 * (0.5 * s - 0.5 * c) + lean[1] * w * (gust - 0.75)); continue
            if k == "burst": s = np.sin(2 * np.pi * (f["f"] * t - g["q"] * f.get("n", 5))) * m * f["amp"] * w; r = np.hypot(g["dx"], g["dy"]) + 1; dx += s * g["dx"] / r; dy += s * g["dy"] / r; continue
            if k == "late": q = self.drag(f.get("lag", .1), max(f["r"]) if isinstance(f["r"], list) else f["r"], t); dx += m * q[0]; dy += m * q[1]; continue
            v = when(f.get("when", {}), t, i)
            if k == "pull": dx += m * v * f["d"][0] * w; dy += m * v * f["d"][1] * w
            elif k == "swell": dx += m * v * f["k"] * g["dx"]; dy += m * v * f["k"] * g["dy"]
            elif k == "turn": a = math.radians(f["deg"] * v); dx += m * (g["dx"] * (math.cos(a) - 1) - g["dy"] * math.sin(a)); dy += m * (g["dy"] * (math.cos(a) - 1) + g["dx"] * math.sin(a))
        return dx.astype(np.float32), dy.astype(np.float32)

    def lid(self, e):
        """An eyelid: the upper and the lower line of an eye, drawn from left to right."""
        def even(p, n=40): p = np.array(p, float) * [self.w, self.h]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; q = np.linspace(0, s[-1], n); c = [np.polyfit(s / s[-1], p[:, j], min(4, len(p) - 1)) for j in (0, 1)]; return np.stack([np.polyval(c[j], q / s[-1]) for j in (0, 1)], 1)
        U, L = even(e["up"]), even(e["low"]); x, y = (np.array(e["skin"]) * [self.w, self.h]).astype(int); return {"U": U, "L": L, "col": np.median(self.rgb[y - 2:y + 3, x - 2:x + 3].reshape(-1, 3), axis=0), "e": e}

    def seen(self, t, shut):
        """The painting with its lids as far down as they are now."""
        rgb = self.rgb; K = self.L.get("ember")
        if K:                                                                                                  # seams of fire: keys [[second, how bright], ...]; at 0 they are ash
            if not hasattr(self, "hot"): b, g, r = cv2.split(rgb); self.hot = (smooth((r - 222) / 25) * smooth((g - 105) / 35) * smooth((r - b - 130) / 40))[..., None]
            k = float(np.interp(t, *zip(*K))); red, ash = np.array([26, 50, 158], np.float32), np.array([34, 30, 62], np.float32); q = min(1, 2 * (1 - k)); cool = red if k > .5 else ash + (red - ash) * 2 * max(0, k); rgb = rgb * (1 - self.hot * q) + self.hot * q * cool if k <= 1 else np.minimum(255, rgb + self.hot * (k - 1) * np.array([90, 120, 60], np.float32))
        if self.L.get("gold"):
            from whatifs.skyfx4 import Gold
            if not hasattr(self, "cast"): self.cast = Gold(self.L["gold"], self.rgb, self.a)
            rgb = self.cast.on(rgb, t)
        if not self.lids or shut <= 0.01: return rgb
        im = rgb.copy()
        for q in self.lids:
            U, L = q["U"], q["L"]; M = U + (L - U) * shut; ink = q["e"].get("ink", 0.0036) * self.w; lo = np.floor(np.minimum(U, L).min(0) - 14).astype(int); hi = np.ceil(np.maximum(U, L).max(0) + 14).astype(int); K = 4; b = im[lo[1]:hi[1], lo[0]:hi[0]]; sz = (b.shape[1] * K, b.shape[0] * K); m = np.zeros((sz[1], sz[0]), np.uint8); n = m.copy(); f = lambda p: np.round((p - lo) * K).astype(np.int32)
            up = U - [0, ink * 1.1]; cv2.fillPoly(m, [np.r_[f(up), f(M)[::-1]]], 255, cv2.LINE_AA); cv2.polylines(n, [f(M)], False, 255, max(1, int(ink * K)), cv2.LINE_AA)
            for a, c in ((m, q["col"] * 0.93), (n, np.array([14, 10, 16.0]))): a = (cv2.resize(a, (b.shape[1], b.shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32) / 255)[..., None]; b[:] = b * (1 - a) + c * a
        return im



def _force_cell(name, default, kind):
    """One Settings cell of the force, or its safe default when the sheet cannot be reached."""
    try:
        from whatifs.core import S
        return kind(S(name, kind))
    except Exception:
        return default


def _raw_picture(p, folder):
    """One force picture as an unpremultiplied RGBA float array in 0..255."""
    if isinstance(p, np.ndarray):
        m = np.asarray(p, np.float32)
        if m.ndim == 2: m = np.dstack([m, m, m, np.full(m.shape, 255, np.float32)])
        elif m.shape[2] == 3: m = np.dstack([m, np.full(m.shape[:2], 255, np.float32)])
        if m.size and float(np.nanmax(m)) <= 1.0: m = m * 255.0
        return np.ascontiguousarray(np.clip(m, 0, 255).astype(np.float32))
    q = str(p or "")
    if not q: raise ValueError("a force picture has no path")
    path = q if os.path.isabs(q) else os.path.join(folder, q)
    m = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if m is None: raise ValueError(f"no picture {p}")
    m = m.astype(np.float32)
    if m.ndim == 2: m = np.dstack([m, m, m, np.full(m.shape, 255, np.float32)])
    elif m.shape[2] == 3: m = np.dstack([m, np.full(m.shape[:2], 255, np.float32)])
    return np.ascontiguousarray(m)


def _force_lit(raw):
    """The same painted body, lit from inside so its middle burns brighter than its edge."""
    out = raw.copy(); out[..., :3] = np.clip(out[..., :3] * 1.45 + 38.0, 0, 255); return out


HIT_WIDER = 1.33


class Force:
    """An unseen force: its front, lit body, rushing close-up and shouted word along a path."""

    def __init__(self, L, folder, w=1920, h=1080):
        self.L = dict(L); self.folder = folder
        num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
        pics = self.L.get("pics") if isinstance(self.L.get("pics"), dict) else {}
        raw = {str(k): _raw_picture(v, folder) for k, v in pics.items() if v is not None}
        if "front" not in raw and self.L.get("pic") is not None:
            raw["front"] = _raw_picture(self.L["pic"], folder)
        if "front" not in raw: raise ValueError("a force layer has no front picture")
        if "body" not in raw: raw["body"] = raw["front"]
        self.raw = raw
        self.lit = _force_lit(raw["body"])
        self.close = raw.get("close")
        self.word = raw.get("word")
        path = self.L.get("path") if isinstance(self.L.get("path"), list) else []
        pts = []
        for p in path:
            if isinstance(p, (list, tuple)) and len(p) >= 2 and num(p[0]) and num(p[1]):
                pts.append([float(p[0]), float(p[1]), float(p[2]) if len(p) >= 3 and num(p[2]) and float(p[2]) > 0 else .3])
        self.path = pts if len(pts) >= 2 else [[.1, .5, .3], [.9, .5, .3]]
        go = self.L.get("go")
        if isinstance(go, (list, tuple)) and len(go) == 2 and num(go[0]) and num(go[1]):
            self.start, self.hit = float(go[0]), float(go[1])
        else:
            self.start, self.hit = 0.0, 1.0
        if self.hit <= self.start: self.hit = self.start + .01
        self.end = str(self.L.get("end") or "hit")
        self.say = bool(self.L.get("say")); self.say_t = self.L.get("say_t") if isinstance(self.L.get("say_t"), list) else None
        self.speed = max(.6, _force_cell("PAINT_FORCE_SPEED", .7, float))
        self.amp = min(.08, max(0.0, _force_cell("PAINT_FORCE_BREATH", .05, float)))
        self.hz = min(1.0, max(.01, _force_cell("PAINT_FORCE_BREATH_HZ", .6, float)))
        self.wmin = max(.01, _force_cell("PAINT_FORCE_WIDTH_MIN", .12, float))
        self.wmax = max(self.wmin, min(1.0, _force_cell("PAINT_FORCE_WIDTH_MAX", .6, float)))
        self.seed = int(self.L.get("seed", 5)) if num(self.L.get("seed", 5)) else 5
        self._scraps = self._cut_scraps()

    def _cut_scraps(self):
        """Torn pieces of the force's own matter for the blow and the torn end."""
        base = self.raw.get("pieces")
        if base is None: base = self.raw.get("body")
        if base is None: base = self.raw["front"]
        hh, ww = base.shape[:2]; out = []
        if min(hh, ww) < 2: return out
        g = np.random.RandomState(9100 + self.seed)
        for _i in range(4):
            pw = max(3, int(ww * (.09 + .08 * g.rand()))); x0 = int(g.rand() * max(1, ww - pw)); y0 = int(g.rand() * max(1, hh - max(3, hh // 3)))
            piece = base[y0:min(hh, y0 + max(3, hh // 2)), x0:x0 + pw]
            a = piece[..., 3] if piece.shape[2] == 4 else np.full(piece.shape[:2], 255.0)
            ys, xs = np.nonzero(a > 5)
            if len(ys): out.append(np.ascontiguousarray(piece[ys.min():ys.max() + 1, xs.min():xs.max() + 1]))
        return out

    def _screen_path(self, w, h, k, at, sl):
        near = self.L.get("near", 0); shift = np.array(self.L.get("shift", [0, 0]), float)
        ox, oy = sl * (near - .3) * w + shift * w
        path = []
        for p in self.path:
            sx = (p[0] * w - at[0] * w) * k + at[0] * w + ox
            sy = (p[1] * h - at[1] * h) * k + at[1] * h + oy
            zpx = max(2.0, p[2] * h * k / 2.0)
            path.append([sx / w, sy / h, zpx / w])
        return path

    def _sized(self, path, t):
        """The force as wide as the cells allow, breathing: PAINT_FORCE_WIDTH_MIN and MAX (of the picture width) and PAINT_FORCE_BREATH."""
        lo, hi = self.wmin / 2 / (1 - self.amp), self.wmax / 2 / (1 + self.amp)
        b = 1 + self.amp * math.sin(2 * math.pi * self.hz * (t - self.start))
        return [[x, y, min(hi, max(lo, r)) * b] for x, y, r in path]

    def _at_us_path(self, path, w, h):
        if self.end != "at us": return path
        pts = [list(p) for p in path]; lx, ly = pts[-1][0] * w, pts[-1][1] * h
        far = max(math.hypot(cx - lx, (cy - ly) * 1.12) for cx, cy in ((0, 0), (w, 0), (0, h), (w, h)))
        rneed = far / .30
        pts[-1][2] = max(pts[-1][2], rneed / w)
        if len(pts) > 2: pts[-2][2] = max(pts[-2][2], .35 * rneed / w)
        return pts

    def paint(self, out, t, w, h, k, at, sl):
        if t < self.start: return out
        path = self._screen_path(w, h, k, at, sl)
        if self.end == "hit": path = [[x, y, r * HIT_WIDER] for x, y, r in path]      # drawn with real paintings the hit was a little thin (29 Dec 2026)
        path = self._sized(path, t)
        if self.end == "at us": path = self._at_us_path(path, w, h)      # it comes until it covers the picture: wider than any limit
        go = [[self.start, 0.0], [self.hit, 1.0]]
        end = self.end
        said = self.say and (self.say_t is None or self.say_t[0] <= t <= self.say_t[1])      # the word stands only while the voice says it (eyelaws law 4)
        q = {"path": path, "tex": self.raw["body"], "head": self.raw["front"], "lit": self.lit,
             "go": go, "tail": [[self.start, 0.0]], "scraps": self._scraps, "n": 1,
             "seed": self.seed, "flow": 2.0 * self.speed, "breath": (self.amp, self.hz), "dark": .42, "bolts": 1}
        if end == "at us":
            near_s = self.start + (self.hit - self.start) * 2 / 3
            q.update({"ball": 1, "tex": self.raw["front"], "head": None, "lit": None,
                      "close": self.close if (self.close is not None and t >= near_s) else None,
                      "open": float(smooth((t - near_s) / min(.3, (self.hit - self.start) / 3)))})
            if said and self.word is not None:
                q["no"] = self.word; q["noon"] = [self.start, self.hit + .18]; q["ball"] = 1; q["nobig"] = 1.25
            return PB.band(out, q, t)
        if end == "hit":
            say = self.word if (said and self.word is not None) else np.zeros((4, 4, 4), np.uint8)
            q.update({"say": say, "glow": [[path[-1][0], path[-1][1], .32, .26]], "burn": .32,
                      "stay": .16, "melt": .12, "big": 1.0 if self.word is not None and said else .0001,
                      "grow": .22, "scraps": self._scraps})
            return np.asarray(PB.said(out, q, t), np.float32)      # its glow hands back float64, and a water line drawn after it raised
        if said and self.word is not None:
            q["no"] = self.word; q["noon"] = [self.start, self.hit + .18]
        return PB.band(out, q, t)

class Split:
    """A huge thing that breaks (D1): whole until the blow; then light bursts through a thin jagged crack that grows from it, pieces break off along the crack and fly each at its own pace,
    the halves turn a little with their broken faces glowing, dust stands in the gap, and they part. L = {split: one or two pictures, at, size (share of the height), t0 (the blow)}."""
    GROW, PART_AT, PART_S = .25, .3, .75

    def __init__(self, L, folder, w=1920, h=1080):
        self.L, self.aone, self.t0 = L, True, float(L["t0"])
        arts = []
        for q in L["split"]:
            one = Layer(dict(q), folder); ys, xs = one.abox
            arts.append(np.dstack([one.rgb[ys, xs], one.a[ys, xs] * 255]).astype(np.float32))
        tall = float(L["size"]) * h
        tall *= min(1.0, .9 * w / (1.42 * sum(a.shape[1] * tall / a.shape[0] for a in arts)))      # both halves stay in the picture when they have parted, wide or upright
        arts = [cv2.resize(a, (max(8, int(round(a.shape[1] * tall / a.shape[0]))), max(8, int(round(tall)))), interpolation=cv2.INTER_AREA) for a in arts]
        H, total = arts[0].shape[0], sum(a.shape[1] for a in arts)
        self.H, self.total, self.S = H, total, .17 * total
        A = self.A = max(5.0, .035 * total)
        padx, pady = int(A + .14 * H) + 8, int(.16 * H) + 8      # room for the light round the crack, which a tight canvas cut into a square
        cw, ch = self.cw, self.ch = total + 2 * padx, H + 2 * pady
        cx = cw / 2.0; g = np.random.RandomState(61)
        nodes = [0.0]
        while nodes[-1] < ch: nodes.append(nodes[-1] + H * (.025 + .11 * g.rand() ** 1.5))      # uneven teeth, long and short: an even zigzag looked drawn with a ruler
        self.jag = np.interp(np.arange(ch), nodes, [cx + A * (1 if i % 2 else -1) * (.12 + .88 * g.rand()) for i in range(len(nodes))]).astype(np.float32)
        X = np.arange(cw, dtype=np.float32)[None, :]
        left_of = np.clip(self.jag[:, None] - X + .5, 0, 1)
        def laid(art, x0):
            c = np.zeros((ch, cw, 4), np.float32); x0 = int(round(x0)); a0, a1 = max(0, x0), min(cw, x0 + art.shape[1])
            c[pady:pady + H, a0:a1] = art[:, a0 - x0:a1 - x0]
            return c
        if len(arts) == 2:
            trim = int(.035 * H) + 2      # the painter's own outline along a broken face would show as a black line through the whole thing
            halves = [laid(arts[0], cx + A + trim - arts[0].shape[1]), laid(arts[1], cx - A - trim)]
            both = (halves[0][..., 3] > 128).any(axis=1) & (halves[1][..., 3] > 128).any(axis=1)
            for k, c in enumerate(halves):      # a painted half that stops short of the crack is carried on to it: no hole before the blow
                line = int(.015 * H) + 3      # as wide as the painter's outline
                for y in np.flatnonzero(both):
                    on = np.flatnonzero(c[y, :, 3] > 128); j = int(self.jag[y]); way = 1 if k == 0 else -1
                    end = int(on[-1] if k == 0 else on[0]) - way * line
                    if way * (j + way * 2 - end) > 0:      # the edge or its outline reaches the crack: the paint inside it is mirrored on to the crack
                        to = np.arange(end, j + way * 2, way)
                        c[y, to] = c[y, np.clip(2 * end - way - to, on[0], on[-1])]
        else:
            whole = laid(arts[0], padx); halves = [whole, whole.copy()]
        for k, c in enumerate(halves):
            c[..., 3] *= left_of if k == 0 else 1 - left_of
            c[..., :3] *= c[..., 3:] / 255.0
        self.halves = halves
        self.dist = np.abs(X - self.jag[:, None]).astype(np.float32)
        self.yb = ch / 2.0
        self.shards = []
        for i in range(22):
            y = self.yb + (g.rand() - .5) * H * .92; side = -1 if i % 2 else 1; j = float(self.jag[int(y)])
            near = halves[0 if side < 0 else 1][int(y), int(np.clip(j + side * (A + 4), 0, cw - 1))]
            colour = near[:3] * 255.0 / near[3] if near[3] > 60 else np.float32([150, 150, 160])
            m = 4 + int(g.rand() * 3)
            self.shards.append({"x": j + side * A, "y": y, "born": .03 + self.GROW * abs(y - self.yb) / (H / 2) + .07 * g.rand(), "vx": side * (.4 + 1.3 * g.rand() ** 1.3) * total,      # off the crack at once: heaped on it they hid the light
                                "vy": (.18 - .75 * g.rand()) * H, "spin": (g.rand() - .5) * 13, "colour": colour,
                                "shape": [(math.cos(6.283 * n / m), math.sin(6.283 * n / m)) for n in range(m)], "r": H * (.012 + .028 * g.rand() ** 1.7), "len": [.6 + .8 * g.rand() for _n in range(m)]})

    def _into(self, out, part, ox, oy):
        """A premultiplied canvas part laid into the frame with its corner at (ox, oy)."""
        h, w = out.shape[:2]
        x0, y0, x1, y1 = max(0, ox), max(0, oy), min(w, ox + part.shape[1]), min(h, oy + part.shape[0])
        if x1 > x0 and y1 > y0:
            p = part[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
            o = out[y0:y1, x0:x1]; o *= 1 - p[..., 3:] / 255.0; o += p[..., :3]

    def _light(self, out, m, ox, oy, colour):
        """Light added where the canvas mask m (0..1) lies."""
        h, w = out.shape[:2]
        x0, y0, x1, y1 = max(0, ox), max(0, oy), min(w, ox + m.shape[1]), min(h, oy + m.shape[0])
        if x1 > x0 and y1 > y0:
            out[y0:y1, x0:x1] += m[y0 - oy:y1 - oy, x0 - ox:x1 - ox][..., None] * colour

    def paint(self, out, t, w, h):
        from whatifs.skyfx import puff
        u = t - self.t0; cw, ch, H = self.cw, self.ch, self.H
        ax, ay = float(self.L["at"][0]) * w, float(self.L["at"][1]) * h
        ox, oy = int(round(ax - cw / 2)), int(round(ay - ch / 2))
        if u < 0:
            self._into(out, self.halves[0] + self.halves[1], ox, oy)
            return out
        k = h / 1080.0 if h < w else w / 1080.0
        grow = float(smooth(u / self.GROW)); move = 1 - (1 - min(1.0, max(0.0, (u - self.PART_AT) / self.PART_S))) ** 3
        half_gap = max(1.6, (2.5 + 6.0 * float(smooth((u - .08) / .2))) * k)
        rows = np.arange(ch, dtype=np.float32)
        seen = np.clip((grow * H * .56 - np.abs(rows - self.yb)) / (6 * k + 2) + .5, 0, 1)[:, None].astype(np.float32)      # the crack runs from the blow both ways
        body = np.clip((self.halves[0][..., 3] + self.halves[1][..., 3]) / 255.0, 0, 1)
        power = 1.0 - float(smooth((u - .4) / .55))
        # 1. behind the halves: the light of the gap, white in its middle
        wide = half_gap + self.S * move * .2
        gap = np.clip((wide - self.dist) / (2.0 * k + 1) + .6, 0, 1) * seen * body * float(smooth(u / .05))
        core = np.clip(1 - self.dist / (wide + 1), 0, 1) ** .35      # mostly white: the light, with its colour at the rims
        solid = gap * power * (1 - float(smooth(move / .5)))      # gone once they are apart: a bar of light left in the open gap read as a third thing
        lit = np.zeros((ch, cw, 4), np.float32)
        lit[..., 3] = solid * 255.0
        lit[..., :3] = (np.float32([80, 190, 255]) + np.float32([175, 65, 0]) * core[..., None]) * solid[..., None]
        self._into(out, lit, ox, oy)
        # 2. the halves, their broken faces glowing, each turning a little as they part
        hot = float(smooth(u / .1)) * (1 - .8 * float(smooth((u - .65) / .9)))
        for n, c in enumerate(self.halves):
            side = -1 if n == 0 else 1
            im = c.copy()
            deep = self.A * .7 + 4 * k      # the broken face: hot orange, then one dark edge, so that the crack reads on a pale thing
            face = np.clip((half_gap + deep - self.dist) / (deep * .6), 0, 1) * seen * hot
            im[..., :3] += (np.float32([50, 160, 255]) * (im[..., 3:] / 255.0) - im[..., :3]) * face[..., None]
            edge = np.clip(1 - np.abs(self.dist - half_gap - deep) / (2.5 * k + 1), 0, 1) * seen * float(smooth(u / .08))
            im[..., :3] *= 1 - .85 * edge[..., None]
            im *= (1 - np.clip(half_gap - self.dist + .5, 0, 1) * seen)[..., None]
            pivot = (cw * (.18 if n == 0 else .82), ch * .92)
            M = cv2.getRotationMatrix2D(pivot, -side * 8.0 * move, 1.0)
            M[0, 2] += side * self.S * move; M[1, 2] += .02 * H * move
            room = int(self.S + .2 * H) + 8
            M[0, 2] += room; M[1, 2] += room
            self._into(out, cv2.warpAffine(im, M, (cw + 2 * room, ch + 2 * room), flags=cv2.INTER_LINEAR), ox - room, oy - room)
        # 3. the light that bursts out of the crack
        small = cv2.GaussianBlur(cv2.resize(gap, (max(2, cw // 8), max(2, ch // 8)), interpolation=cv2.INTER_AREA), (0, 0), max(1.0, 2.6 * k))
        self._light(out, cv2.resize(small, (cw, ch), interpolation=cv2.INTER_LINEAR) * (.6 * power * (1 - .5 * move)), ox, oy, np.float32([40, 130, 255]))
        burst = 1 - float(smooth((u - .05) / .45))
        if burst > 0:      # thin soft shafts out of the crack
            g = np.random.RandomState(17); rays = np.zeros((h, w), np.uint8); bx, by = ox + float(self.jag[int(self.yb)]), oy + self.yb
            for i in range(10):
                an = (i + g.rand() * .7) * 6.283 / 10; far = H * (.3 + .5 * g.rand()) * grow; wd = .012 + .022 * g.rand()
                cv2.fillConvexPoly(rays, np.int32([[bx, by], [bx + math.cos(an - wd) * far, by + math.sin(an - wd) * far], [bx + math.cos(an + wd) * far, by + math.sin(an + wd) * far]]), 255, cv2.LINE_AA)
            rays = cv2.resize(cv2.GaussianBlur(cv2.resize(rays, (w // 4, h // 4), interpolation=cv2.INTER_AREA), (0, 0), max(.8, 1.6 * k)), (w, h), interpolation=cv2.INTER_LINEAR)
            yy, xx = np.ogrid[0:h, 0:w]
            reach = np.clip(1 - np.hypot(xx - bx, yy - by).astype(np.float32) / (H * .85), 0, 1)
            out += (rays.astype(np.float32) / 255.0 * reach * .9 * burst * float(smooth(u / .05)))[..., None] * np.float32([120, 205, 255])
        # 4. dust stands in the gap
        e = u - self.PART_AT
        if e > 0:
            g = np.random.RandomState(23)
            for i in range(14):
                y = oy + self.yb + (g.rand() - .5) * H * .85; j = ox + float(self.jag[int(np.clip(y - oy, 0, ch - 1))])
                swell = 1 - math.exp(-e / .2); x = j + (g.rand() - .5) * self.S * (.3 + .7 * swell)
                puff(out, x, y + .05 * H * swell * (g.rand() - .3), H * (.035 + .06 * g.rand()) * (.35 + .65 * swell), .85 * (1 - float(smooth((e - .4) / .9))),
                     np.float32([80, 88, 104]), np.float32([160, 200, 236]), j, oy + self.yb)
        # 5. pieces that broke off, each at its own pace, with a short trail
        for s in self.shards:
            a = u - s["born"]
            if a <= 0 or a > 1.5: continue
            where = lambda a: (ox + s["x"] + s["vx"] * (1 - math.exp(-a / .8)) * .8, oy + s["y"] + s["vy"] * a + .42 * H * a * a)
            p, was = where(a), where(max(0.0, a - .06)); r = s["r"] * (1 - float(smooth((a - 1.0) / .5))); turn = s["spin"] * a
            if r < 1: continue
            cv2.line(out, (int(was[0] * 8), int(was[1] * 8)), (int(p[0] * 8), int(p[1] * 8)), (np.float32([120, 200, 255]) * .5 + s["colour"] * .5).tolist(), max(1, int(r * .6)), cv2.LINE_AA, 3)
            pts = np.array([[p[0] + (c * math.cos(turn) - q * math.sin(turn)) * r * m, p[1] + (c * math.sin(turn) + q * math.cos(turn)) * r * m] for (c, q), m in zip(s["shape"], s["len"])])
            cv2.fillPoly(out, [np.int32(pts * 8)], (s["colour"] * .85).tolist(), cv2.LINE_AA, 3)
            cv2.polylines(out, [np.int32(pts[:3] * 8)], False, (90.0, 200.0, 255.0), max(1, int(r * .28)), cv2.LINE_AA, 3)
        return out


def shut_at(P, t):
    """How far the eyes are closed: keys [[second, share], ...]."""
    K = P.get("shut") or [[0, 0]]
    for (a, x), (b, y) in zip(K, K[1:]):
        if a <= t <= b: return x + (y - x) * float(smooth((t - a) / max(1e-3, b - a)))
    return K[0][1] if t < K[0][0] else K[-1][1]


def fallen(R, t):
    """How far the rain has fallen at second t, and how fast it is: it comes to a stand at R["stop"]."""
    T = R.get("stop"); D = R.get("in", 0.35)
    if T is None or t < T: return t, 1.0
    u = min(1.0, (t - T) / D); return T + D * (u - u * u / 2), 1 - u


def rain(im, R, t, part, s):
    """One of three depths of rain: far and fine, middle, near and broad; where it stands, the strokes become drops."""
    h, w = im.shape[:2]; far, wd, ln, v, al, n = [(0, .0009, .03, .9, .42, 1.0), (1, .0014, .055, 1.4, .62, .5), (2, .0034, .12, 2.1, .6, .07)][part]; g = np.random.RandomState(31 + part); N = int(R["n"] * n); x0, y0, z = g.rand(N) * 1.2 - .1, g.rand(N) * 1.4, g.rand(N) * .5 + .75; d, sp = fallen(R, t); y = (y0 + d * v * z) % 1.4 - .2; x = (x0 + R.get("wind", .12) * y) * 1.0; o = np.zeros((h, w), np.uint8); q = 16
    for a, b, k in zip(x, y, z):
        L = max(ln * k * sp, wd * 2.6); p0 = (int(a * w * q), int(b * h * q)); p1 = (int((a - R.get("wind", .12) * L) * w * q), int((b - L) * h * q)); cv2.line(o, p0, p1, 255, max(1, int(round(wd * w * k * (1 + .9 * (1 - sp))))), cv2.LINE_AA, 4)
    a = (o.astype(np.float32) / 255 * al * (1 + .5 * (1 - sp)))[..., None]; return im * (1 - np.minimum(a, 1)) + np.array(R.get("col", [255, 240, 205]), np.float32) * np.minimum(a, 1)


def keyed(K, t):
    """Where something is at second t whose places are given as keys [[t, a, b, ...], ...]: it runs smoothly through all of them and rests at the first and the last."""
    K = [k if len(k) == max(map(len, K)) else list(k) + [0] * (max(map(len, K)) - len(k)) for k in K]; T = np.array([k[0] for k in K], float); V = np.array([k[1:] for k in K], float)
    if t <= T[0] or len(K) == 1: return V[0]
    if t >= T[-1]: return V[-1]
    i = int(np.searchsorted(T, t, "right")) - 1; s = np.diff(V, axis=0) / np.diff(T)[:, None]; m = np.zeros_like(V); a, b = s[:-1], s[1:]; m[1:-1] = np.where(a * b > 0, np.sign(a) * np.minimum(np.abs(a + b) / 2, 2.5 * np.minimum(np.abs(a), np.abs(b))), 0); h = T[i + 1] - T[i]; u = (t - T[i]) / h
    return (1 + 2 * u) * (1 - u) ** 2 * V[i] + u * (1 - u) ** 2 * h * m[i] + u * u * (3 - 2 * u) * V[i + 1] + u * u * (u - 1) * h * m[i + 1]


def valued(q, t): return {k: float(keyed(v["keys"], t)[0]) if isinstance(v, dict) and "keys" in v else v for k, v in q.items()}      # a number of a piece may be {"keys": [[t, value], ...]}


def _look_z(Q):
    q = Q.get("look"); return 1 if not q else min(Q.get("fine", 1.1), max(k[3] for k in q)) if isinstance(q[0], list) else min(2, max(1, q[2]))


def view(P, i):
    """The plan of one view: what it does not say itself it has from the whole plan; the clock runs on."""
    V = P["cuts"]; Q = {**{k: v for k, v in P.items() if k != "cuts"}, **V[i], "span": [V[i]["t0"], V[i + 1]["t0"] if i + 1 < len(V) else P["secs"]]}; z = _look_z(Q) * cam_zf(Q.get("cam")); Q["w"], Q["h"] = int(round(P["w"] * z)), int(round(P["h"] * z)); return Q


def closer(im, q, w, h):
    """The part of a picture round one place, as large as the whole."""
    H, W = im.shape[:2]; cw, ch = W / q[2], H / q[2]; x, y = np.clip(q[0] * W, cw / 2, W - cw / 2), np.clip(q[1] * H, ch / 2, H - ch / 2); s = w / cw; return cv2.warpAffine(im, np.float32([[s, 0, w / 2 - x * s], [0, s, h / 2 - y * s]]), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def stage(P, folder, _fine=None):
    """What a plan needs on its stage: its layers, or those of each view."""
    if P.get("cuts"): return [stage(view(P, i), folder, True) for i in range(len(P["cuts"]))]
    if _fine is None and _cam_keys(P.get("cam")):
        z = cam_zf(P.get("cam")); w, h = int(round(P["w"] * z)), int(round(P["h"] * z))
    else: w, h = P["w"], P["h"]
    if _fine is None: PB.CACHE.clear(); PB.PICS.clear()      # the pictures of the shot drawn before are let go: a force held about 70 MB a segment
    layers = [layer(x, folder, w, h) for x in P["layers"]]
    first = P["layers"][0] if P["layers"] else {}
    if first.get("piece") == "sky" and "horizon" not in first and not any("piece" in x for x in P["layers"][1:]):
        layers[0] = dict(first, horizon=1.15)      # nothing lies under it: left at its horizon, the lower fifth was black
    from whatifs import paintseat as _PS
    _PS.prepare(P, layers, w, h)
    return layers


def held_of(P):
    """The held breath of a plan in seconds: its own held, or the old tremble of papers already written, on the plan, a cut or a layer."""
    vals = []
    def add(d):
        if isinstance(d, dict):
            for k in ("held", "tremble"):
                v = d.get(k)
                if isinstance(v, (int, float)) and not isinstance(v, bool): vals.append(float(v))
    def visit(d):
        add(d)
        for L in (d or {}).get("layers") or []:
            add(L)
            if isinstance(L, dict):
                for q in L.get("poses") or []: add(q)
        for c in (d or {}).get("cuts") or []:
            if isinstance(c, dict):
                add(c)
                for L in c.get("layers") or []:
                    add(L)
                    if isinstance(L, dict):
                        for q in L.get("poses") or []: add(q)
    visit(P)
    return max(vals) if vals else 0.0


class Change:
    def __init__(self, L, folder):
        self.L = L; ch = L.get("change") if isinstance(L.get("change"), dict) else {}
        mk = lambda q: Layer(q if isinstance(q, dict) else {"pic": str(q or ""), "near": L.get("near", 0)}, folder)
        self.from_l = mk(ch.get("from")); self.to_l = mk(ch.get("to"))
        self.way = str(ch.get("way") or "left"); self.at = float(ch.get("at", 0.0)); self.secs = max(1e-6, float(ch.get("secs", 0.6)))
        self._noise = {}

    def noise(self, h, w, way):
        key = (h, w, "noise", way)
        if key in self._noise: return self._noise[key]
        g = np.random.RandomState({"burst": 17031, "left": 17032, "right": 17033, "up": 17034}.get(way, 17032))
        up = lambda k: (cv2.resize(g.rand(max(5, h // k), max(5, w // k)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) - .5) * 2.0
        n = .75 * up(max(24, min(h, w) // 7)) + .25 * up(max(8, min(h, w) // 40))      # large tongues with a fine edge, never rows of spikes and never a mist of small patches (30 Dec 2026)
        self._noise[key] = n; return n

    def dust(self, h, w):
        key = (h, w, "dust")
        if key in self._noise: return self._noise[key]
        g = np.random.RandomState(17041)
        n = cv2.resize(g.rand(max(8, h // 8), max(8, w // 8)).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
        self._noise[key] = n; return n

    def front(self, h, w, t):
        p = float(np.clip((t - self.at) / self.secs, 0.0, 1.0))
        if p <= 0.0 or p >= 1.0: return p, None, None
        X, Y = _grid2(w, h); a = h / w; margin = 0.06; tear = 0.03
        if self.way == "left": coord, span = X / w, 1.0
        elif self.way == "right": coord, span = 1.0 - X / w, 1.0
        elif self.way == "up": coord, span = (h - Y) / w, a
        else:
            coord = np.hypot(X / w - .5, Y / w - a / 2); span = math.hypot(.5, a / 2)
        front = -margin + p * (span + 2 * margin)
        dist = front + self.noise(h, w, self.way) * tear - coord
        mask = smooth(dist / 0.005 + .5).astype(np.float32)      # a torn edge is sharp: seven times wider, two paintings of people lay smeared over each other
        return p, mask, dist


def _paint_one(out, L, j, P, t, w, h, z, at, sl, shut):
    if isinstance(L, dict):
        from whatifs.skyfx import PIECES
        try: return PIECES[L["piece"]](out.copy(), valued(L, t), t).astype(np.float32)
        except Exception as e:      # one effect that cannot be drawn costs that effect, never the painted shot round it
            key = (str(L.get("piece")), type(e).__name__, str(e)[:60])
            if key not in LOST: LOST.add(key); print(f"[WARN] the piece '{L.get('piece')}' could not be drawn and is left out: {type(e).__name__} {str(e)[:120]}", flush=True)
            return out
    if isinstance(L, Split): return L.paint(out, t, w, h)
    near = L.L.get("near", 0); k = (1 + (z - 1) * (.45 + near)) * L.L.get("size", 1)
    if isinstance(L, Force): return L.paint(out, t, w, h, k, at, sl)
    if getattr(L, "film", None): L.turn_to(t - (P.get("span") or [0])[0])
    _seat = getattr(L, "_seat", None); _off = sl * (near - .3) * w
    if getattr(L, "_live", None):
        from whatifs import paintseat as _PS
        _PS.follow(L, t)
    if _seat:
        from whatifs import paintseat as _PS
        out = _PS.before(out, L, P, t, w, h, k, at, _off)
    if hasattr(L, "now"):
        out = acted(out, L, t, P["fps"], k, at, _off, shut)
        return _PS.after(out, L, P, t, w, h, k, at, _off) if _seat and (_seat.get("kind") == "water" or getattr(L, "planted", None)) else out
    if "path" in L.L:
        out = placed(out, L, t, k, at, _off, shut)
        return _PS.after(out, L, P, t, w, h, k, at, _off) if _seat and _seat.get("kind") == "water" else out
    W, H = L.w, L.h; f = max(w / W, h / H) * k; cx, cy = at[0] * W, at[1] * H; ox, oy = sl * (near - .3) * w + np.array(L.L.get("shift", [0, 0])) * w
    scroll = getattr(L, "_scroll", None)
    if scroll is not None: ox, oy = ox + float(scroll[0]), oy + float(scroll[1])
    if L.L.get("pinned"):      # fixed to its wall: its distance from the wall's middle grows with the wall
        wall = getattr(L, "_wall", np.zeros(2)); m = 1 + (z - 1) * (.45 + near); ox, oy = sl * (near - .3) * w + (wall + (np.array(L.L.get("shift", [0, 0]), float) - wall) * m) * w
    if not FAST:
        X, Y = _grid2(w, h)
        px, py = (X - at[0] * w - ox) / f + cx, (Y - at[1] * h - oy) / f + cy; px, py = px.astype(np.float32), py.astype(np.float32)
        if L.F: dx, dy = L.moved(t); sx = cv2.remap(dx, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); sy = cv2.remap(dy, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); px, py = _within(px, sx, L.w), _within(py, sy, L.h)
        a = cv2.remap(L.a, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[..., None]
        if j and P.get("shade"): q = P["shade"]; s = cv2.GaussianBlur(a, (0, 0), w * .012); m = np.float32([[1, 0, q["d"][0] * w + sweep_x(P, t) * w], [0, 1, q["d"][1] * w]]); out *= 1 - q["k"] * cv2.warpAffine(s, m, (w, h))[..., None] * (1 - a)
        out = out * (1 - a) + cv2.remap(L.seen(t, shut), px, py, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT) * a
        for i, d in enumerate(L.L.get("dots", [])): dot(out, a, L, d, i, t, f, at, (ox, oy), (w, h), (cx, cy))
    else:
        Af = [[1 / f, 0, cx - (at[0] * w + ox) / f], [0, 1 / f, cy - (at[1] * h + oy) / f]]
        dots = L.L.get("dots", []); dm = int(8 * max([d.get("r", .005) for d in dots] + [0]) * w / f) if dots else 0
        box = _aff_box(Af, L.abox, (H, W), (h, w), (L.dbound + 3 if L.F else 2) + dm) if scroll is None else (slice(0, h), slice(0, w))      # a ground that goes by is mirrored on beyond its rim
        if box is not None:
            outer = box
            if j and P.get("shade") and not L.aone:
                ex = int(w * .012 * 3.5) + 4; outer = (slice(max(0, box[0].start - ex), min(h, box[0].stop + ex)), slice(max(0, box[1].start - ex), min(w, box[1].stop + ex)))
            key = (outer, tuple(x for r in Af for x in r))
            if not L.F and L.seen_static and L._cache and L._cache[0] == key: rgbw, ab = L._cache[1], L._cache[2]
            else:
                seen = L.rgb if not L.F and L.seen_static else L.seen(t, shut)
                if L.F:
                    mx, my = _field_maps(L, Af, outer, t)
                    ab = None if L.aone else cv2.remap(L.a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[..., None]
                    rgbw = cv2.remap(seen, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
                else:
                    rgbw = _warp1(seen, Af, outer, cv2.INTER_CUBIC, cv2.BORDER_REFLECT)
                    ab = None if L.aone else _warp1(L.a, Af, outer, cv2.INTER_LINEAR, cv2.BORDER_REPLICATE)[..., None]
                if not L.F and L.seen_static: L._cache = (key, rgbw, ab)
            if j and P.get("shade") and ab is not None:
                q = P["shade"]; oy0, ox0 = outer[0].start, outer[1].start
                s = _blurq(ab[:, :, 0], w * .012); m = np.float32([[1, 0, q["d"][0] * w + sweep_x(P, t) * w], [0, 1, q["d"][1] * w]])
                out[outer] *= 1 - q["k"] * cv2.warpAffine(s, m, (outer[1].stop - outer[1].start, outer[0].stop - outer[0].start))[..., None] * (1 - ab)
            iy = slice(box[0].start - outer[0].start, box[0].stop - outer[0].start); ix = slice(box[1].start - outer[1].start, box[1].stop - outer[1].start)
            o = out[box]
            if ab is None: o[:] = rgbw[iy, ix]
            else:
                aib = ab[iy, ix]; o *= (1 - aib); o += rgbw[iy, ix] * aib
            for i, d in enumerate(dots): dot(out, ab, L, d, i, t, f, at, (ox, oy), (w, h), (cx, cy), (outer[1].start, outer[0].start))
    if _seat and _seat.get("kind") == "water": out = _PS.after(out, L, P, t, w, h, k, at, _off)
    return out


def _change_draw(out, L, j, P, t, w, h, z, at, sl, shut):
    if t < L.at: return _paint_one(out, L.from_l, j, P, t, w, h, z, at, sl, shut)
    if t >= L.at + L.secs: return _paint_one(out, L.to_l, j, P, t, w, h, z, at, sl, shut)
    out_from = _paint_one(out.copy(), L.from_l, j, P, t, w, h, z, at, sl, shut)
    out_to = _paint_one(out.copy(), L.to_l, j, P, t, w, h, z, at, sl, shut)
    p, mask, dist = L.front(h, w, t)
    if mask is None: return out_from if p <= .5 else out_to      # the very first and last instant of a change
    comp = out_from * (1 - mask[..., None]) + out_to * mask[..., None]
    band = np.exp(-(dist / 0.007) ** 2).astype(np.float32) + .35 * np.exp(-(dist / 0.022) ** 2).astype(np.float32) * (0.55 + 0.45 * L.dust(h, w))
    col = out_to.reshape(-1, 3).mean(axis=0); col = np.clip(col * (215.0 / max(60.0, float(col.max()))) + 18.0, 0, 255).astype(np.float32)      # the new place's own light burns along the edge
    comp = comp + (band * (0.25 + 0.75 * math.sin(math.pi * p) ** .5))[..., None] * col * 0.75
    if L.way != "burst":      # a few sparks run ahead of the edge, over what is still the old place (dist < 0 there)
        ahead = smooth((L.dust(h, w) - 0.78) / 0.08) * np.exp(-((dist + 0.035) / 0.018) ** 2)
        comp = comp + (ahead.astype(np.float32) * math.sin(math.pi * p) ** .5)[..., None] * np.clip(col + 70.0, 0, 255)
    return comp


def _cam_window(out, C, t, sw, sh, dw, dh):
    """The keyed camera's window taken out of a frame drawn larger than the final size, in one warp."""
    cx, cy, cz, roll = cam_at(C, t); cx, cy, cz = cam_clamp(cx, cy, cz, roll, dw, dh)
    r = math.radians(roll); co, si = math.cos(r), math.sin(r); sx, sy = sw / dw, sh / dh
    ax, ay = sx * co / cz, sx * si / cz; bx, by = -sy * si / cz, sy * co / cz
    M = np.float32([[ax, ay, sx * cx * dw - (ax * dw / 2 + ay * dh / 2)],
                    [bx, by, sy * cy * dh - (bx * dw / 2 + by * dh / 2)]])
    src = np.clip(out, 0, 255).astype(np.float32); s = cz / math.sqrt(sx * sy)
    if s < 1.0 - 1e-6:
        sig = .5 * (1.0 / s - 1.0)
        if sig > 0.01: src = cv2.GaussianBlur(src, (0, 0), sig)
        interp = cv2.INTER_LINEAR
    else: interp = cv2.INTER_CUBIC
    return cv2.warpAffine(src, M, (dw, dh), flags=interp | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)


def letters(img, words):
    """Loud words drawn by code over a finished frame: no painted text and no sheet holds them."""
    if not words: return img
    try:
        from whatifs.paintmove import letter, any_font
        font = any_font(); u = img if img.dtype == np.uint8 else np.clip(img, 0, 255).astype(np.uint8)
        for w in words:
            if isinstance(w, dict) and w.get("text") and isinstance(w.get("quad"), list) and len(w["quad"]) == 4:
                u = letter(u, w, font)
        return u if img.dtype == np.uint8 else u.astype(img.dtype)
    except BaseException:
        try:
            u = img if img.dtype == np.uint8 else np.clip(img, 0, 255).astype(np.uint8); h, w0 = u.shape[:2]
            for x in words:
                if isinstance(x, dict) and x.get("text"):
                    cv2.putText(u, str(x["text"]), (int(w0 * .2), int(h * .25)), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (40, 40, 220), 6, cv2.LINE_AA)
            return u if img.dtype == np.uint8 else u.astype(img.dtype)
        except Exception:
            return img


def bridge(out, kind, c, n):
    """What stands between two places of one deed (eyelaws): c of 1 covers the old or new place with foam, dust, light or a closed door; n is the frame."""
    h, w = out.shape[:2]; c = float(smooth(c))
    if c <= 0.001: return out
    if kind == "door":
        half = int(round(w / 2 * c)); wood = np.array([44, 74, 116], np.float32); dark = wood * .55; im = out.astype(np.float32)
        for a, b in ((0, half), (w - half, w)):
            if b <= a: continue
            im[:, a:b] = wood
            for x in range(a + max(2, w // 24), b, max(4, w // 12)): im[:, x:x + max(1, w // 300)] = dark
        t = max(2, w // 160)
        if half: im[:, max(0, half - t):half] = dark; im[:, w - half:w - half + t] = dark
        return im.astype(out.dtype)
    g = np.random.RandomState({"foam": 71, "dust": 72, "light": 73}.get(kind, 72)); small = g.rand(max(6, int(round(20 * h / w))), 20).astype(np.float32)      # round clouds, upright too
    grow = 1.0 + .25 * (n % 90) / 90.0; noise = cv2.resize(small, (int(w * grow) + 1, int(h * grow) + 1), interpolation=cv2.INTER_CUBIC)[:h, :w]
    X, Y = _grid2(w, h)
    if kind == "light":
        r = np.hypot(X / w - .5, (Y - h / 2) / w); a = np.clip(c * 2.2 - r * 1.4 + .15 * (noise - .5), 0, 1) * min(1.0, c * 1.6); col = np.array([215, 245, 255], np.float32)
    elif kind == "foam":      # it rises from below
        a = smooth((c * 1.45 - (1 - Y / h) + .22 * (noise - .5) - .1) * 4); col = np.array([250, 244, 232], np.float32)
    else:
        a = np.clip(c * 1.5 + .7 * (noise - .5) * min(1.0, 2 * c) - .25 * (1 - c), 0, 1) * min(1.0, c * 1.8); col = np.array([128, 158, 186], np.float32)
    a = a[..., None].astype(np.float32); body = col * (.9 + .2 * noise[..., None])
    im = out.astype(np.float32) * (1 - a) + body * a
    if kind == "foam":
        for _ in range(60):
            x, y, r = int(g.rand() * w), int(h - (c * 1.2 - g.rand() * .5) * h), max(2, int(w * (.004 + .012 * g.rand())))
            if 0 <= y < h: cv2.circle(im, (x, y), r, (255.0, 252.0, 246.0), max(1, r // 3), cv2.LINE_AA)
    return np.clip(im, 0, 255).astype(out.dtype)


def _bridged(out, P, n):
    """The frame with its bridge, by the frame's own second (a held breath does not hold the bridge)."""
    t = n / P["fps"]; a, b = P.get("bridge"), P.get("bridge_out")
    if a and t < a["secs"]: out = bridge(out, a["kind"], 1 - t / a["secs"], n)
    if b and t > P["secs"] - b["secs"]: out = bridge(out, b["kind"], (t - (P["secs"] - b["secs"]) + 1 / P["fps"]) / b["secs"], n)
    return out


def _moving_ground(layers, t):
    """An upright runner stays in the picture and the ground goes by under him (eyelaws law 9): one step back at each change of picture."""
    run = next((L for L in layers if getattr(L, "planted", None) and L.stride.get("treadmill")), None)
    for L in layers:
        if isinstance(L, Layer) and L.L.get("ground_scroll"):
            L._scroll = -run.planted[0] * int(t * run.planted[1] + 1e-6) if run is not None else None


def _wall_of(layers):
    """The shift of the place a pinned picture hangs on (the first place of the view)."""
    wall = next((L.L.get("shift", [0, 0]) for L in layers if isinstance(L, Layer) and "lids" not in L.L and "path" not in L.L), [0, 0])      # a place has no lids: every being and thing carries the key
    for L in layers:
        if isinstance(L, Layer) and L.L.get("pinned"): L._wall = np.array(wall, float)


SWAY_SLOW = 0.6      # the last picture's clip runs so much slower once the last word is said
CATCH_UP = 1.35      # after a held breath the picture runs at most so much faster until it is with its sound again
def breathed(P, t):
    """The second a picture shows at second t where it holds its breath (plan "breath" [from, to]): it stands from `from` to `to`, then runs CATCH_UP times as fast until it is on its word again."""
    a, b = P.get("breath") or (0.0, 0.0); a = max(0.0, a)
    return t if b <= a or t < a else a if t < b else min(t, a + CATCH_UP * (t - b))


def goes_on(held, now):
    """A held picture with what the clip's camera and light have done since (`now` = the clip's own picture of this second); the held picture itself where only figures have moved."""
    h, w = held.shape[:2]; k = min(1.0, 416 / w); small = lambda f: cv2.cvtColor(cv2.resize(f, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    a, b = small(held), small(now); out = held; even = np.clip(b * (float(a.mean()) / max(1.0, float(b.mean()))), 0, 255).astype(np.uint8)
    pts = cv2.goodFeaturesToTrack(a, 200, 0.01, 8)
    if pts is not None:
        to, ok, _err = cv2.calcOpticalFlowPyrLK(a, even, pts, None, winSize=(21, 21), maxLevel=3); good = ok.ravel() == 1
        M, inl = cv2.estimateAffinePartial2D(pts[good], to[good], ransacReprojThreshold=1.0) if good.sum() >= 12 else (None, None)
        spread = np.ptp(pts[good][inl.ravel() == 1].reshape(-1, 2), axis=0) / (a.shape[1], a.shape[0]) if M is not None and inl.any() else (0, 0)      # a camera moves all the picture, a figure only its own part
        if M is not None and inl.mean() >= 0.6 and min(spread) >= 0.6:
            c = np.float32([[0, 0], [a.shape[1], 0], [0, a.shape[0]], [a.shape[1], a.shape[0]]])
            if float(np.abs(cv2.transform(c[None], M)[0] - c).max()) >= 0.5:
                M = M.copy(); M[:, 2] /= k; out = cv2.warpAffine(held, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    cells = lambda f: cv2.resize(f, (16, 9), interpolation=cv2.INTER_AREA).astype(np.float32).mean(2) + 1
    light = float(np.median(cells(now) / cells(out)))
    return np.clip(out.astype(np.float32) * light, 0, 255).astype(np.uint8) if abs(light - 1) >= 0.03 else out


def draw(P, layers, n, _fine=False, _out=None):
    raw = n / P["fps"]; held = max(0.0, held_of(P))
    t = 0.0 if raw < held else 2 * (raw - held) if raw < 2 * held else raw      # the picture stands, catches up, and is on its word again
    was, t = t, breathed(P, t)
    for L in layers:
        if isinstance(L, Layer) and L.film: L.film["ahead"] = was - t
    if P.get("cuts"):
        i = sum(c["t0"] <= t + 1e-6 for c in P["cuts"]) - 1; Q = dict(view(P, i))
        for k in ("held", "tremble", "breath"): Q.pop(k, None)
        if Q.get("letters"): Q["letters"] = [x for x in Q["letters"] if not x.get("ask")]      # the small ask is written once, over the finished picture
        Q["layers"] = []; q = Q.get("look"); zl = _look_z(Q)
        out = (int(round(P["w"] * zl)), int(round(P["h"] * zl))) if q else (P["w"], P["h"])
        im = draw(Q, layers[i], round(t * P["fps"]), _fine=True, _out=out)
        im = closer(im, keyed(q, t) if isinstance(q[0], list) else q, P["w"], P["h"]) if q else im
        return letters(_bridged(im, P, n) if not _fine else im, [x for x in P.get("letters") or [] if x.get("t0", 0) <= t - P.get("span", [0])[0] <= x.get("t1", 1e9)])
    w, h = P["w"], P["h"]; T = P.get("span", [0, P["secs"]]); u = (t - T[0]) / max(1e-6, T[1] - T[0]); C = P.get("cam", {}); keyed_cam = _cam_keys(C) is not None; e = 1 - (1 - u) ** 2 if C.get("ease") == "out" else float(smooth(u)) if C.get("ease") == "io" else u; z = C.get("push", [1.03, 1.12]); z = z[0] + (z[1] - z[0]) * e; sl = np.array(C.get("slide", [0, 0]), float) * e; at = C.get("at", [.5, .5])
    if keyed_cam:
        if not _fine: zf = cam_zf(C); w, h = int(round(w * zf)), int(round(h * zf)); out_w, out_h = P["w"], P["h"]
        else: out_w, out_h = _out or (w, h)
        z, sl, at = 1.0, np.array([0.0, 0.0]), [.5, .5]
    out = np.zeros((h, w, 3), np.float32); shut = shut_at(P, t); R = P.get("rain")
    _moving_ground(layers, t); _wall_of(layers)
    under = P.get("sweep_under")
    for j, L in enumerate(layers):
        if P.get("soft") and j == P["soft"][0]: out = _blurq(out, P["soft"][1] * w)
        if j == under:      # a bar of light or shadow, and sparks, pass behind the head
            for q in P.get("sweep", []): out = beam(out, q, t)
            for q in P.get("sparks", []):
                if q.get("t0", 0) <= t <= q.get("t1", 1e9): out = sparks(out, q, t, w)
        if isinstance(L, Change): out = _change_draw(out, L, j, P, t, w, h, z, at, sl, shut)
        else: out = _paint_one(out, L, j, P, t, w, h, z, at, sl, shut)
        if R and j < len(layers) - 1: out = rain(out, R, t, 0 if j == 0 else 1, 0)
    for q in P.get("sweep", []) if under is None else []: out = beam(out, q, t)
    for q in P.get("sparks", []) if under is None else []:
        if q.get("t0", 0) <= t <= q.get("t1", 1e9): out = sparks(out, q, t, w)
    if R: out = rain(out, R, t, 2, 0) if len(layers) == 1 else rain(rain(out, {**R, "n": R["n"] * .5}, t, 1, 0), R, t, 2, 0)
    if keyed_cam:
        at_t = t
        pace = next((L.planted[1] for L in layers if getattr(L, "planted", None)), None) if C.get("word") == "follow" else None
        if pace: at_t = int(t * pace + 1e-6) / pace      # the ground moves when the picture changes, so the planted foot stays on its spot
        out = _cam_window(out, C, at_t - T[0], w, h, out_w, out_h)
    out = np.clip(out, 0, 255).astype(np.uint8)
    if not _fine: out = _bridged(out, P, n)
    return letters(out, [x for x in P.get("letters") or [] if x.get("t0", 0) <= t - T[0] <= x.get("t1", 1e9)])


def placed(out, L, t, k, at, o, shut):
    """A thing or a figure on its own path: its pin (a place in the painting) stands at x, y of the picture, it is so many pictures high, and turned by so many degrees."""
    h, w = out.shape[:2]; q = np.r_[keyed(L.L["path"], t), 0, 0][:4]; f = q[2] * h / L.h; a = math.radians(q[3]); c, s = math.cos(a) / f, math.sin(a) / f; pin = L.L.get("pin", [.5, .5])
    if not FAST:
        X, Y = _grid2(w, h); X, Y = (X - at[0] * w - o[0]) / k + (at[0] - q[0]) * w, (Y - at[1] * h - o[1]) / k + (at[1] - q[1]) * h; px, py = (c * X + s * Y + pin[0] * L.w).astype(np.float32), (c * Y - s * X + pin[1] * L.h).astype(np.float32)
        if L.F: dx, dy = L.moved(t); sx, sy = (cv2.remap(d, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for d in (dx, dy)); px, py = _within(px, sx, L.w), _within(py, sy, L.h)
        m = cv2.remap(L.a, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0) * L.L.get("a", 1); from whatifs.skyfx import box, lay; b = box(m)
        if b is None: return out
        see = np.zeros_like(out); see[b] = cv2.remap(L.seen(t, shut), px[b], py[b], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); return lay(out, m, see)
    ux, uy = (-at[0] * w - o[0]) / k + (at[0] - q[0]) * w, (-at[1] * h - o[1]) / k + (at[1] - q[1]) * h
    Af = [[c / k, s / k, c * ux + s * uy + pin[0] * L.w], [-s / k, c / k, -s * ux + c * uy + pin[1] * L.h]]
    box = _aff_box(Af, L.abox, (L.h, L.w), (h, w), L.dbound + 3 if L.F else 2)
    if box is None: return out
    fac = L.L.get("a", 1); seen = L.seen(t, shut)
    if L.F:
        mx, my = _field_maps(L, Af, box, t)
        m = cv2.remap(L.a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0) * fac
        see = cv2.remap(seen, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    else:
        m = _warp1(L.a, Af, box, cv2.INTER_LINEAR, cv2.BORDER_CONSTANT) * fac
        see = _warp1(seen, Af, box, cv2.INTER_CUBIC, cv2.BORDER_REPLICATE)
    o = out[box]; o *= (1 - m[..., None]); o += see * m[..., None]; return out


def acted(out, A, t, fps, k, at, o, shut):
    """A being in poses (whatifs/poses.py), set on its feet in the place."""
    from whatifs.poses import smeared
    h, w = out.shape[:2]; s = A.now(t, fps); L = s.layer; I = np.linalg.inv(s.M)
    if not FAST:
        X, Y = _grid2(w, h); X, Y = (X - at[0] * w - o[0]) / k + at[0] * w - s.pos[0], (Y - at[1] * h - o[1]) / k + at[1] * h - s.pos[1]
        if s.shadow: r = A.P[s.pose]["size"] * h * .34 * (1 - min(.6, s.lift / (.2 * w))); out = out * (1 - s.shadow * (1 - smooth((np.hypot(X / r, (Y - s.lift) / (r * .2)) - .55) / .45))[..., None])
        px, py = (I[0, 0] * X + I[0, 1] * Y + s.foot[0]).astype(np.float32), (I[1, 0] * X + I[1, 1] * Y + s.foot[1]).astype(np.float32)
        if L.F: dx, dy = L.moved(t); sx, sy = (cv2.remap(d, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for d in (dx, dy)); px, py = _within(px, sx, L.w), _within(py, sy, L.h)
        a = cv2.remap(L.a, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0); c = cv2.remap(L.seen(t, shut), px, py, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        if s.smear: a, c = smeared(a, c, s, w)
        return out * (1 - a[..., None]) + c * a[..., None]
    if s.shadow:
        r = A.P[s.pose]["size"] * h * .34 * (1 - min(.6, s.lift / (.2 * w)))
        cxd, cyd = at[0] * w + o[0] + k * (s.pos[0] - at[0] * w), at[1] * h + o[1] + k * (s.pos[1] + s.lift - at[1] * h)
        rx, ry = r * k * 1.05 + 2, r * .2 * k * 1.05 + 2
        x0, x1, y0, y1 = max(0, int(cxd - rx)), min(w, int(cxd + rx) + 1), max(0, int(cyd - ry)), min(h, int(cyd + ry) + 1)
        if x1 > x0 and y1 > y0:
            uu = (((np.arange(x0, x1, dtype=np.float32) - at[0] * w - o[0]) / k + at[0] * w - s.pos[0]) / r)[None, :]
            vv = (((np.arange(y0, y1, dtype=np.float32) - at[1] * h - o[1]) / k + at[1] * h - s.pos[1] - s.lift) / (r * .2))[:, None]
            out[y0:y1, x0:x1] *= (1 - s.shadow * (1 - smooth((np.hypot(uu, vv) - .55) / .45))[..., None])
    ax, ay = at[0] * w, at[1] * h
    Af = [[I[0, 0] / k, I[0, 1] / k, I[0, 0] * (-ax - o[0]) / k + I[0, 1] * (-ay - o[1]) / k + I[0, 0] * (ax - s.pos[0]) + I[0, 1] * (ay - s.pos[1]) + s.foot[0]],
          [I[1, 0] / k, I[1, 1] / k, I[1, 0] * (-ax - o[0]) / k + I[1, 1] * (-ay - o[1]) / k + I[1, 0] * (ax - s.pos[0]) + I[1, 1] * (ay - s.pos[1]) + s.foot[1]]]
    box = _aff_box(Af, L.abox, (L.h, L.w), (h, w), L.dbound + 3 if L.F else 2)
    if box is None: return out
    if s.smear:
        ex, ey = abs(s.v[0]) * s.smear + 3, abs(s.v[1]) * s.smear + 3
        box = (slice(max(0, box[0].start - int(ey)), min(h, box[0].stop + int(ey))), slice(max(0, box[1].start - int(ex)), min(w, box[1].stop + int(ex))))
    seen = L.seen(t, shut)
    if L.F:
        mx, my = _field_maps(L, Af, box, t)
        a = cv2.remap(L.a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        c = cv2.remap(seen, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    else:
        a = _warp1(L.a, Af, box, cv2.INTER_LINEAR, cv2.BORDER_CONSTANT)
        c = _warp1(seen, Af, box, cv2.INTER_CUBIC, cv2.BORDER_REPLICATE)
    if s.smear: a, c = smeared(a, c, s, w, (box[1].start, box[0].start))
    ob = out[box]; ob *= (1 - a[..., None]); ob += c * a[..., None]; return out


def layer(x, folder, w=1920, h=1080):
    """One layer of a plan: a piece of the sky, a being in poses, a painting, or one place changing into another."""
    if "piece" in x: return x
    if "force" in x: return Force(x, folder, w, h)
    if "split" in x: return Split(x, folder, w, h)
    if "poses" in x: from whatifs.poses import Acts; return Acts(x, folder, h, w)
    if "change" in x: return Change(x, folder)
    return Layer({**x, "fit": 1.25 * h * max(k[3] for k in x["path"])} if "path" in x and "fit" not in x else x, folder)


def sweep_x(P, t):
    q = (P.get("sweep") or [None])[0]
    if not q: return 0
    k = (t - q["t0"]) / (q["t1"] - q["t0"]); return -.05 * math.sin(math.pi * (np.clip(k, 0, 1) - .5))


def dot(out, a, L, d, i, t, f, at, o, wh, c, off=(0, 0)):
    """A red point that crawls over the cloth: drawn on the figure only, and it goes along with the breath. a is the figure's alpha (None = the figure is opaque there), off where a's crop stands in the picture."""
    x = d["at"][0] + d.get("go", .012) * (math.sin(1.7 * t + i * 2.1) + .4 * math.sin(4.3 * t + i)); y = d["at"][1] + d.get("go", .012) * 1.4 * math.sin(1.3 * t + i * 1.3); X, Y = (x * L.w - c[0]) * f + at[0] * wh[0] + o[0], (y * L.h - c[1]) * f + at[1] * wh[1] + o[1]; r = d.get("r", .005) * wh[0]; R = int(r * 7); x0, y0 = int(X) - R, int(Y) - R
    if x0 < 0 or y0 < 0 or x0 + 2 * R >= wh[0] or y0 + 2 * R >= wh[1]: return
    yy, xx = np.mgrid[y0:y0 + 2 * R, x0:x0 + 2 * R]; q = np.hypot(xx - X, yy - Y)
    if a is None: s = np.ones(q.shape + (1,), np.float32)
    elif off == (0, 0): s = a[y0:y0 + 2 * R, x0:x0 + 2 * R]
    else:
        s = np.zeros(q.shape + (1,), np.float32); ya, xa = y0 - off[1], x0 - off[0]
        y1, x1, y2, x2 = max(ya, 0), max(xa, 0), min(ya + 2 * R, a.shape[0]), min(xa + 2 * R, a.shape[1])
        if y2 > y1 and x2 > x1: s[y1 - ya:y2 - ya, x1 - xa:x2 - xa] = a[y1:y2, x1:x2]
    b = out[y0:y0 + 2 * R, x0:x0 + 2 * R]; core = np.clip(r - q + .5, 0, 1)[..., None] * s; g = (np.exp(-(q / (r * 2.3)) ** 2) * .8)[..., None] * s; b[:] = np.minimum(255, b + g * np.array([20, 20, 215.0])) * (1 - core) + np.array([70, 60, 255.0]) * core


def beam(im, q, t):
    """A searchlight that sweeps through the picture: what it meets grows bright, the rest steps back a little."""
    k = (t - q["t0"]) / (q["t1"] - q["t0"])
    if not 0 <= k <= 1: return im
    h, w = im.shape[:2]; xx, yy = _grid2(w, h); x = (q["x0"] + (q["x1"] - q["x0"]) * float(smooth(k))) * w; top = q["top"][0] * w, q["top"][1] * h; v = (yy - top[1]) / (h - top[1]); c = top[0] + (x - top[0]) * v; wd = (q["w"] * w) * (.12 + .88 * np.clip(v, 0, 1)); g = (1 - smooth((np.abs(xx - c) / wd - .55) / .45)) * (v > 0) * math.sin(math.pi * k) ** .5; return im * (1 - .12 * math.sin(math.pi * k) + q.get("k", .55) * g[..., None]) + g[..., None] * np.array(q.get("col", [60, 48, 36]), np.float32)


def sparks(im, q, t, w):
    """Glowing splinters thrown from one place; they fall and go out."""
    h = im.shape[0]; g = np.random.RandomState(q.get("seed", 5)); N = q["n"]; A, V, B, S = g.rand(N) * 2 * np.pi, .25 + .75 * g.rand(N), g.rand(N), .5 + g.rand(N); o = np.zeros_like(im); life = q.get("life", .7)
    for a, v, b, s in zip(A, V, B, S):
        k = ((t + b * life * 3) % life) / life; D = v * q["speed"] * (1 - (1 - k) ** 2); p = lambda e: (int((q["at"][0] + math.cos(a) * D * e) * w * 16), int((q["at"][1] * h + (math.sin(a) * D * e + .10 * k * k) * w) * 16)); cv2.line(o, p(.86), p(1), [c * (1 - k) for c in q.get("col", [90, 215, 255])], max(1, int(s * .0022 * w)), cv2.LINE_AA, 4)
    return im + o + .8 * _blurq(o, w * .004)


def main(plan, out, a=None, b=None):
    P = json.load(open(plan, encoding="utf-8")); os.makedirs(out, exist_ok=True); L = stage(P, os.path.dirname(os.path.abspath(plan))); N = int(round(P["secs"] * P["fps"]))
    at = [int(x) for x in a.split(",")] if a and "," in a else range(int(a or 0), min(N, int(b or N)))
    for n in at: cv2.imwrite(os.path.join(out, f"f{n:05d}.jpg"), draw(P, L, n), [cv2.IMWRITE_JPEG_QUALITY, 95])


if __name__ == "__main__": main(*sys.argv[1:])
