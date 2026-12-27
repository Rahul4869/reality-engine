"""SOUND ONE CAN SEE: lines that light up where a ripple washes over them, a picture that shivers, a sawtooth front that can be bent, a ribbon that carries earlier pictures. See docs/CURRENT/SYSTEM.md."""
# called by whatifs/skyfx.py like the others: tremble {t0, dur, k, at, col} | saw {path [[x, y, size], ...], go, tail [[second, share], ...], col white | black, pics [{pic, s, h, a}], flow, tiles}
import math
import cv2, numpy as np
from whatifs.skyfx import F, INK, col, glow, lay, look, mix, noise, shaped, sm, xy

BLUE, PALE = [255, 150, 40], [255, 240, 205]


def contours(im, lo=26, hi=80):
    """Where the picture has an ink line or an edge between two flat colours, 0..1."""
    g = cv2.GaussianBlur(np.clip(im, 0, 255).astype(F).max(2), (0, 0), max(.6, im.shape[1] * .0006)); k = 1920 / im.shape[1]; return sm((np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)) / (4 * min(1.6, max(1, k ** .5))) * 2 - lo) / (hi - lo)).astype(F)


def tremble(im, q, t):
    """For half a second the whole picture shivers as the skin of a drum, its lines stand double in the colour of the ripple, and nothing else happens; then it is still at once."""
    u = (t - q["t0"]) / q.get("dur", .5)
    if not 0 < u < 1: return im
    h, w = im.shape[:2]; X, Y = xy(im); x, y = q.get("at", [.5, .5]); e = float(sm(u / .12)) * (1 - .55 * u) * q.get("k", 1); n = look(noise(151, 2.6), X * .8, Y * .8); d = np.hypot(X - x, Y - y * h / w) + .05 * n; a = 2 * math.pi * 15 * (t - q["t0"]) + .9; r = np.sin(d * 95 - .6 * a); fx, fy = (X - x) / (d + .02), (Y - y * h / w) / (d + .02); k = .0021 * e * math.sin(a); dx, dy = k * (r * fx + .55 * np.sin(Y * 70 + 3 * n)), k * (r * fy + .55 * np.sin(X * 62 + 4 * n))
    at = lambda s: cv2.remap(im.astype(F), ((X + s * dx) * w - .5).astype(F), ((Y + s * dy) * w - .5).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    out = at(1); L = contours(at(-1.5)) * e * (.45 + .55 * np.abs(r)); return glow(lay(out, L * .60, col(*q.get("col", BLUE))), L, col(*q.get("col", BLUE)), .006, .35)


def along(path, hw, N=700):
    """A smooth way through the given places, evenly walked: places, sizes, directions."""
    P = np.array(path, float) * [1, hw, 1]; P = np.r_[[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]; o = []
    for i in range(1, len(P) - 2): a, b, c, d = P[i - 1:i + 3]; u = np.linspace(0, 1, 80, endpoint=False)[:, None]; o.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3))
    o = np.r_[np.concatenate(o), P[-2:-1]]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(o[:, :2], axis=0).T))]; q = np.linspace(0, s[-1], N); o = np.stack([np.interp(q, s, o[:, i]) for i in range(3)], 1); d = np.gradient(o[:, :2], axis=0); return o[:, :2], np.maximum(o[:, 2], .001), d / (np.hypot(*d.T)[:, None] + 1e-9), s[-1]


def saw(im, q, t):
    """A front of teeth, a sound as one sees it on a screen, that runs along a way in depth; far it is small, near it is large, and it turns where the way turns."""
    key = lambda k, v: float(np.interp(t, *zip(*q[k]))) if q.get(k) else v; b, a = key("go", 1), key("tail", 0)
    if b <= 0 or b - a < .004 or q.get("go") and t < q["go"][0][0]: return im
    h, w = im.shape[:2]; hw = h / w; C, Z, D, long = along(q["path"], hw); N = len(C); black = q.get("col", "white") == "black"; body, dark, rim, ink = (col(16, 8, 10), col(46, 26, 30), col(250, 240, 230), col(16, 8, 10)) if black else (col(255, 252, 246), col(222, 196, 164), col(70, 40, 24), col(70, 40, 24)); S = np.linspace(0, long, N); at = lambda s: [np.interp(s, S, v) for v in (C[:, 0], C[:, 1], Z, D[:, 0], D[:, 1])]
    cum = np.r_[0, np.cumsum(np.diff(S) / (q.get("pitch", .62) * (Z[1:] + Z[:-1]) / 2))]; s0, s1 = a * long, b * long; c0, c1 = np.interp([s0, s1], S, cum); flow = (t * q.get("flow", 5)) % 1; ks = np.arange(math.floor(c0) - 1, math.ceil(c1) + 2) + flow; g = np.random.RandomState(q.get("seed", 7)); tall = lambda k: .62 + .38 * math.sin(2.1 * (k - t * q.get("flow", 5)) + 1.3) * math.sin(.83 * (k - t * q.get("flow", 5)))
    def edge(sg, wide, off=0.0):
        o = []
        for k in ks:
            for dk, r in ((off, .55 if q.get("pics") else .16), (off + .80, 1.0)):
                c = k + dk
                if not c0 <= c <= c1: continue
                s = np.interp(c, cum, S); x, y, z, vx, vy = at(s); end = min(1, (s1 - s) / (1.1 * z) + .25, (s - s0) / (1.6 * z) if a > 0 or q.get("thin", 1) else 1); r2 = r * (tall(k) if r == 1 else 1) * z * wide * max(0, end); o.append((x - sg * vy * r2, y + sg * vx * r2))
        return o
    def band(wide, off=0.0): up, lo = edge(-1, wide, off), edge(1, wide, off + .37); x, y, z, vx, vy = at(s1); return np.array(up + [(x + vx * z * .9 * wide, y + vy * z * .9 * wide)] + lo[::-1]) * w
    P = band(1.0); X, Y = xy(im)
    if len(P) < 5: return im
    m = shaped(w, h, [P]); zf = at(s1)[2]; sh = np.array([0, .20]); fat = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(1, round(.0022 * w)) + 1,) * 2)); halo = cv2.GaussianBlur(cv2.resize(m, (w // 4, h // 4)), (0, 0), max(1, .010 * w)); halo = cv2.resize(halo, (w, h)); n = look(noise(161, 1.8), X * 2.0 + .3 * t, Y * 2.0); k = .006 * halo; im = cv2.remap(im.astype(F), ((X + k * np.sin(60 * t + 30 * n)) * w - .5).astype(F), ((Y + k * np.cos(53 * t + 33 * n)) * w - .5).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    im = im * (1 - .40 * halo)[..., None] if black else glow(im, m, col(255, 240, 225), .02, .55); low = shaped(w, h, [P + np.array([0, max(1.0, .20 * zf * w * .25)])]); im = lay(im, np.maximum(cv2.dilate(low, np.ones((3, 3))), 0), ink if not black else rim * .55); im = lay(im, low, dark); im = lay(im, fat, rim); im = lay(im, m, body)
    for i, (wd, o, c) in enumerate(((.62, .30, dark), (.30, .62, body if not black else col(96, 60, 66)))): Q = band(wd, o); im = lay(im, shaped(w, h, [Q]) * m * (.85 if i == 0 else .9), c)
    if q.get("pics"):
        tube = np.maximum(m * .9, sm(cv2.GaussianBlur(shaped(w, h, [(x * w, y * w, z * w * .74, z * w * .74) for x, y, z, _, _ in (at(s) for s in np.linspace(s0, s1, 90))]), (0, 0), .004 * w)))
        for p in q["pics"]: im = window(im, p, at(p["s"] * long), tube, t)
        sg = 1 if at((s0 + s1) / 2)[3] >= 0 else -1; off = lambda c, r: (lambda x, y, z, vx, vy: ((x - sg * vy * r * z) * w, (y + sg * vx * r * z) * w))(*at(np.interp(c, cum, S))); C0 = np.linspace(c0, c1, 60); T = [np.array([off(k + a, .50), off(k + a + .30, .02 + .16 * tall(k)), off(k + a + .62, .50)]) for k in ks for a in (.1,) if c0 <= k + a and k + a + .62 <= c1]      # the near teeth stand before the pictures and point up into them, out of a rail
        fr = np.maximum(shaped(w, h, [np.array([off(c, .46) for c in C0] + [off(c, .66) for c in C0[::-1]])]), np.max([shaped(w, h, [p]) for p in T], 0) if T else 0); im = lay(im, cv2.dilate(fr, np.ones((3, 3))), rim * .8 if black else ink); im = lay(im, fr, body); im = lay(im, np.maximum(0, fr - np.roll(fr, int(.035 * zf * w), 0)) * .9, dark)
    if q.get("tiles") and 0 < b < 1: im = tiles(im, q, t, at, s1, w, h)
    return im


def window(im, p, at, m, t):
    """An earlier picture of a person inside the ribbon: pale, seen through, only as far as the ribbon goes."""
    h, w = im.shape[:2]; o = cv2.imread(p["pic"]).astype(F); b, g, r = cv2.split(o); a = 1 - sm((g - np.maximum(b, r) - 28) / 70); x, y, z, vx, vy = at; b = math.sin(1.15 * t + 9 * p.get("s", 0)); k = p.get("h", .3) * h / o.shape[0] * (1 + .016 * b); y -= .004 * b * p.get("h", .3); M = np.float32([[k, 0, x * w - o.shape[1] * k / 2], [0, k, y * w - o.shape[0] * k / 2]]); fl = cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR; o = cv2.warpAffine(o, M, (w, h), flags=fl); a = cv2.warpAffine(a.astype(F), M, (w, h), flags=fl); y0 = np.clip(o.mean(2), 0, 255)[..., None]; pale = np.minimum(255, y0 * np.array([1.0, .90, .82], F) * 1.35 + 62)
    return lay(im, a * m * p.get("a", .74), pale)


def tiles(im, q, t, at, s1, w, h):
    """What the front tears off spins ahead of it: small flat pieces in two tones."""
    g = np.random.RandomState(17); x, y, z, vx, vy = at(s1); lit, dk = [], []
    for i in range(q["tiles"]):
        u = (g.rand() + t * (1.1 + .8 * g.rand())) % 1; s = z * (.05 + .10 * g.rand()); f = z * (.6 + 3.2 * u); o = (g.rand() - .5) * z * (1.2 + 3.4 * u); cx, cy = x + vx * f - vy * o, y + vy * f + vx * o - z * .9 * math.sin(math.pi * u); a = 6.283 * g.rand() + t * (8 + 9 * g.rand()); c = math.cos(3 * a); R = lambda k: [((cx + (px * math.cos(a) - py * math.sin(a)) * s * k) * w, (cy + (px * math.sin(a) + py * math.cos(a)) * s * k) * w) for px, py in ((-1, -.6 * c), (1, -.6 * c), (1, .6 * c), (-1, .6 * c))]; dk.append(R(1.25)); (lit if i % 3 else dk).append(R(1))
    im = lay(im, shaped(w, h, dk), INK); return lay(im, shaped(w, h, lit), col(*q.get("tile", [70, 88, 176])))


GOLD = np.array([[6, 22, 52], [14, 74, 150], [40, 150, 232], [120, 216, 255], [225, 250, 255]], F)


def golden(rgb):
    """The same drawing cast in gold: ink stays ink, every tone finds its tone of gold."""
    v = np.clip(rgb.max(2) * .62 + rgb.mean(2) * .38, 0, 255) / 255; v = np.clip((v - .06) * 1.18, 0, 1) ** .86 * (len(GOLD) - 1); i = np.minimum(v.astype(int), len(GOLD) - 2); f = sm((v - i - .30) / .40)[..., None]; return GOLD[i] * (1 - f) + GOLD[i + 1] * f


def crystals(im, m, k, seed=5, n=420, size=.012):
    """Small facets that stand at the edge of the gold; m = how far inside each point lies, in widths, 0 at the edge."""
    h, w = im.shape[:2]; g = np.random.RandomState(seed); lit, dk = [], []; xs, ys, r, a = g.rand(n) * w, g.rand(n) * h, (.35 + .9 * g.rand(n) ** 2) * size * w, g.rand(n) * 6.283
    for x, y, s, b in zip(xs, ys, r, a):
        d = m[min(h - 1, int(y)), min(w - 1, int(x))]
        if not 0 < d < size * 3.2: continue
        s = s * math.sin(math.pi * min(1, d / (size * 3.2)) ** .7); c, e = math.cos(b), math.sin(b); T = (x + c * s * 1.5, y + e * s * 1.5); U, V, B = (x - e * s * .55, y + c * s * .55), (x + e * s * .55, y - c * s * .55), (x - c * s * .4, y - e * s * .4); lit.append([T, U, B]); dk.append([T, V, B])
    if not lit: return im
    im = lay(im, cv2.dilate(shaped(w, h, lit + dk), np.ones((3, 3))), GOLD[0]); im = lay(im, shaped(w, h, dk), GOLD[2]); return lay(im, shaped(w, h, lit), GOLD[4])


class Gold:
    """Gold that grows over one painted figure from one place, along its body, and goes back the same way: {at: [x, y] in the painting, k: [[second, share], ...], edge}."""
    def __init__(self, q, rgb, a):
        self.q = q; h, w = a.shape; k = 220 / max(h, w); s = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) > .4; H, W = s.shape; n = cv2.resize(noise(171, 1.9), (W, H)); cost = 1 + 1.5 * n; D = np.full((H, W), 1e9, F); p = np.argwhere(s); y, x = p[np.argmin(np.hypot(p[:, 1] - q["at"][0] * W, p[:, 0] - q["at"][1] * H))]; D[y, x] = 0
        for _ in range(4 * max(H, W)):                                                                        # the way through the figure, never through the air beside it
            O = D.copy(); Q = np.pad(D, 1, constant_values=1e9)
            for dy, dx, c in ((0, 1, 1), (1, 0, 1), (0, -1, 1), (-1, 0, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)): D = np.minimum(D, Q[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx] + c * cost)
            D[~s] = 1e9
            if (O == D).all(): break
        far = D[(D < 1e8)].max(); f = np.where(D < 1e8, D, 0); m = (D < 1e8).astype(F)
        for _ in range(3): f = np.where(m > 0, f, cv2.blur(f, (5, 5)) / np.maximum(cv2.blur(m, (5, 5)), 1e-3)); m = np.maximum(m, (cv2.blur(m, (5, 5)) > 0).astype(F))
        self.D = np.where(cv2.resize(m, (w, h)) > .5, cv2.resize(f.astype(F), (w, h), interpolation=cv2.INTER_CUBIC), far * 2) / far + (look(noise(172, 1.5), *(v.astype(F) * 2.2 / w for v in np.meshgrid(np.arange(w), np.arange(h)))) - .5) * .05; self.g = golden(rgb); self.far = far / (k * w)

    def on(self, rgb, t):
        k = float(np.interp(t, *zip(*self.q["k"])))
        if k <= 0: return rgb
        d = (k * 1.08 - .025 - self.D) * self.far; w = rgb.shape[1]; m = sm(d * w / 2.5 + .5).astype(F); o = lay(rgb, m, self.g); moving = 1 if 0 < k < 1 else 0
        if moving: b = np.exp(-(d / self.q.get("edge", .006)) ** 2).astype(F); o = crystals(o, d, k); o = lay(o, b, GOLD[4]); o = glow(o, b, col(30, 130, 255), .012, .9)
        z = (np.arange(w, dtype=F)[None] / w * .8 + np.arange(rgb.shape[0], dtype=F)[:, None] / w) - (t * .55 % 2.2); f = lambda c, r: 1 - sm((np.abs(z - c) - r) * w / 2); shine = np.maximum(f(0, .022), f(.045, .006)) * m * sm((self.g.max(2) - 120) / 60) * .6; return np.clip(lay(o, shine, GOLD[4]), 0, 255)


def seam(im, q, t):
    """A vein of gold that races along a surface, with side veins and small crystals, and drains back the same way: {path [[x, y], ...], k, w}."""
    k = float(np.interp(t, *zip(*q["k"])))
    if k <= 0: return im
    from whatifs.skyfx3 import track
    h, w = im.shape[:2]; hw = h / w; C = along([[*p[:2], 1] for p in q["path"]], hw)[0]; g = np.random.RandomState(q.get("seed", 4)); n = len(C); wd = q.get("w", .014); j = np.cumsum(g.randn(n)) ; j = (j - np.linspace(j[0], j[-1], n)); j = j / (np.abs(j).max() + 1e-6) * wd * .8; d = np.gradient(C, axis=0); d = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(*d.T)[:, None] + 1e-9); C = C + d * j[:, None]; e = max(3, int(k * n)); near = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(q["path"])), [p[2] if len(p) > 2 else 1 for p in q["path"]])
    def vein(P, a): r = a * (.45 + .75 * g.rand(len(P))); r = r * np.minimum(1, np.linspace(1, 0, len(P)) * 9); q2 = np.gradient(P, axis=0); q2 = np.stack([-q2[:, 1], q2[:, 0]], 1) / (np.hypot(*q2.T)[:, None] + 1e-9); return np.r_[P + q2 * r[:, None], (P - q2 * r[:, None])[::-1]] * w
    parts = [vein(C[:e:3], wd * near[:e:3])]
    for i in range(q.get("side", 26)):
        s, r = g.rand(), g.rand(3); go = min(1, (k - s) * 5); at = C[int(s * (n - 1))]; a = math.atan2(*(d[int(s * (n - 1))][::-1])) * 1 + (0 if r[0] > .5 else math.pi) + (r[1] - .5) * 1.5; L = wd * near[int(s * (n - 1))] * (2.5 + 7 * r[2]); P = track(at, at + np.array([math.cos(a), math.sin(a)]) * L, 40 + i, .2, 4)
        if go > .1: parts.append(vein(P[:max(3, int(go * len(P)))], wd * near[int(s * (n - 1))] * .42))
    m = np.minimum(1, sum(shaped(w, h, [p]) for p in parts)).astype(F); d0 = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5) / w; X, Y = xy(im); f = look(noise(181, 1.5), X * 3, Y * 3); im = lay(im, cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(1, round(.0016 * w)) + 1,) * 2)), GOLD[0]); im = lay(im, m, mix(mix(GOLD[1], GOLD[2], sm((f - .38) / .04)[..., None]), GOLD[3], sm((f - .60) / .04)[..., None])); im = lay(im, sm((d0 / (wd * .45) - .55) / .2) * m, GOLD[4]); im = crystals(im, np.where(m > .5, .004, 0) + (cv2.dilate(m, np.ones((5, 5))) > .1) * .008, k, 9, 900, .008)
    tip = C[e - 1]; T = np.exp(-np.hypot(X - tip[0], Y - tip[1]) / (.03 * near[e - 1])).astype(F) * (0 < k < 1); im = glow(im, m, col(20, 110, 230), .012, .6); return im + (T * 1.1)[..., None] * col(120, 215, 255)


def blocks(q, hw):
    """Blocks of warriors: wide men beside each other, lane men's room between two blocks, each block a fixed step deeper than the last."""
    H = q.get("horizon", .35) * hw; near = q.get("near", .11); g = np.random.RandomState(q.get("seed", 6)); foot = hw * q.get("foot", 1.12) - H; wide, lane, step = q.get("wide", 9), q.get("lane", 3.4), q.get("step", 1.75); deep, R = q.get("deep", 50), q.get("rows", 120); o = []; n = max(1, round(math.log(deep) / math.log(step))); per = max(3, round(R / n)); gap = near * q.get("gap", .80) * .82; P = (wide + lane) * gap
    for b in range(n - 1, -1, -1):
        for i in range(per - 1, -1, -1):
            d = step ** (b + q.get("full", .62) * i / per); a = np.arange(-int(.62 * d / P) - 2, int(.62 * d / P) + 3); m = (a[:, None] * P + (np.arange(wide)[None] - (wide - 1) / 2) * gap).ravel() + q.get("off", .5) * P; x = .5 + (m + (g.rand(len(m)) - .5) * .16 * gap) / d; x = x[(x > -.12) & (x < 1.12)]; o.append({"z": d, "s": near / d, "y": H + foot / d, "x": x, "j": g.rand(len(x)), "p": g.randint(0, 99, len(x))})
        d = step ** (b - .16); x = .5 + (np.arange(-int(.62 * d / P) - 2, int(.62 * d / P) + 3) * P + q.get("off", .5) * P) / d; x = x[(x > -.12) & (x < 1.12)]
        if b and len(x): o.append({"z": d, "s": 1.42 * near / d, "y": H + foot / d, "x": x, "j": np.full(len(x), .2), "p": g.randint(0, 99, len(x)), "lead": 1})
    return o


def places(q, hw):
    """Where every warrior stands: rows from the horizon to the front, each with its size and its places. blocks: they stand in formation, with lanes of empty ground along and across, and before each block its commander."""
    if q.get("blocks"): return blocks(q, hw)
    R = q.get("rows", 120); H = q.get("horizon", .35) * hw; near = q.get("near", .19); z = np.geomspace(q.get("deep", 50), 1, R); g = np.random.RandomState(q.get("seed", 6)); o = []
    for i, d in enumerate(z): s = near / d; gap = s * q.get("gap", .80); n = int(1.15 / gap) + 2; x = -.08 + (np.arange(n) - g.rand() + (g.rand(n) - .5) * .22) * gap; o.append({"z": d, "s": s, "y": H + (hw * q.get("foot", 1.12) - H) / d, "x": x, "j": g.rand(n), "p": g.randint(0, 99, n)})
    return o


def ranks(im, q, t):
    """Ten thousand warriors out of one or two paintings: their spears are down until the ripple has passed their row, then they snap upright; fold: from that second they go down row after row, low: the paintings they have then, tall: how high those are; blue 0: no ripple is seen."""
    h, w = im.shape[:2]; hw = h / w; pics = []
    for p in q["pics"] + q.get("low", []): o = cv2.imread(p).astype(F); b, g, r = cv2.split(o); v = g - np.maximum(b, r); a = 1 - sm((v - 28) / 70); o[..., 1] -= np.maximum(v, 0) * (1 - .1 * a); ys, xs = np.where(a > .5); pics.append((o[ys.min():ys.max() + 1, xs.min():xs.max() + 1], a[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(F)))
    pics, low = pics[:len(q["pics"])], pics[len(q["pics"]):]; rows = places(q, hw); zf = math.log(rows[0]["z"]); far = col(*q.get("far", [214, 186, 150])); T0, sp = q.get("t0", 1e9), q.get("speed", 1.0); im = im.astype(F).copy(); wood, iron = col(*q.get("wood", [40, 58, 96])), col(*q.get("iron", [226, 226, 216]))
    for r in rows:
        dep = math.log(r["z"]) / zf; curve = q.get("curve", .35) * (r["x"] - q.get("x", .5)) ** 2 * (1 - dep); order = (dep if q.get("from", "near") == "near" else 1 - dep) + curve; s, y = r["s"], r["y"]; haze = q.get("haze", .72) * dep ** 1.2; tall = s * w; here = T0 + order / sp; fold = q["fold"] + order / q.get("foldspeed", 1.4) if "fold" in q else 1e9
        u = (t - here - .10 * r["j"]) / .11; snap = np.where(u <= 0, 0, np.where(u < 1, sm(u), 1 + .16 * np.exp(-5 * np.maximum(u - 1, 0) * .11 * 4) * np.sin(np.maximum(u - 1, 0) * 1.9))); sway = np.radians(1.3) * np.sin(1.9 * t + 7 * r["j"] + 5 * r["x"]); ang = np.radians(q.get("down", 68) + 7 * (r["j"] - .5) + 2.5 * np.sin(5 * t + 9 * r["j"])) * (1 - snap); fo = np.clip((t - fold - .16 * r["j"]) / .34, 0, 1); fo = fo * fo * (3 - 2 * fo); bob = s * np.where(snap < .5, .012 * np.sin(7 * t + 6.28 * r["j"]), .006 * np.sin(2.6 * t + 6.28 * r["j"])); X = r["x"]; sh = [[], []]
        def spear(x, y0, a, k): c, e = -math.sin(a), -math.cos(a); L = s * 1.30; hx, hy = x + .16 * s, y0 - .52 * s * k; p = lambda l, o=0: ((hx + c * l * L - e * o * s) * w, (hy + e * l * L + c * o * s) * w); return [p(-.34, .009), p(.64, .009), p(.64, -.009), p(-.34, -.009)], [p(.62, 0), p(.66, .021), p(.80, 0), p(.66, -.021)]
        for x, j, a, f, b in zip(X, r["j"], ang, fo, bob): k = 1 - .78 * f; A = a + sway[len(sh[0])] * (1 - f) + f * 1.45; sp1, sp2 = spear(x, y + b, A, k); sh[0].append(sp1); sh[1].append(sp2)
        y0, y1 = int(max(0, (y - 1.9 * s) * w)), int(min(h, (y + .35 * s) * w))
        if y1 <= y0: continue
        cut = lambda L: [[(px, py - y0) for px, py in p] for p in L]; part = im[y0:y1]; mo = shaped(w, y1 - y0, cut(sh[0] + sh[1])); th = max(1, round(.012 * tall / 2)); part = lay(part, cv2.dilate(mo, np.ones((3, 3))) if tall > 26 else mo, mix(INK, far, haze)); part = lay(part, shaped(w, y1 - y0, cut(sh[0])), mix(wood, far, haze)); part = lay(part, shaped(w, y1 - y0, cut(sh[1])), mix(iron, far, haze * .6)); cache = {}
        for x, f, pi, b in zip(X, fo, r["p"], bob):
            kn = low and f > .5; K = (pi % len(low if kn else pics), -1 if kn else int(round(f * (3 if low else 8))), bool(pi % 2) and q.get("mirror", False))
            if K not in cache: c, a = (low if kn else pics)[K[0]]; e = max(0, K[1]); th2 = tall * q.get("tall", .66) if kn else tall; hh = max(2, int(round(th2 * (1 - .74 * e / 8)))); ww = max(1, int(round(th2 * c.shape[1] / c.shape[0] * (1 + .5 * e / 8)))); c2, a2 = cv2.resize(c, (ww, hh), interpolation=cv2.INTER_AREA), cv2.resize(a, (ww, hh), interpolation=cv2.INTER_AREA); cache[K] = (mix(c2, far, haze), a2[..., None])
            c, a = cache[K]; hh, ww = a.shape[:2]; X0, Y0 = int(round(x * w - ww / 2)), int(round((y + b) * w - hh)) - y0; xa, ya, xb, yb = max(0, X0), max(0, Y0), min(w, X0 + ww), min(y1 - y0, Y0 + hh)
            if xb <= xa or yb <= ya: continue
            q1, q2 = c[ya - Y0:yb - Y0, xa - X0:xb - X0], a[ya - Y0:yb - Y0, xa - X0:xb - X0]; part[ya:yb, xa:xb] = part[ya:yb, xa:xb] * (1 - q2) + q1 * q2
        im[y0:y1] = part; ages = t - here - .10 * r["j"]; on = (ages > 0) & (ages < .9)
        if q.get("dust", 1 if q.get("blocks") else 0) and tall > 5 and on.any():                                    # the order goes over the ground: dust jumps up at their feet
            a0, a1 = int(max(0, (y - .9 * s) * w)), int(min(h, (y + .5 * s) * w)); m = np.zeros((max(1, a1 - a0), w), np.uint8)
            for x, j, e in zip(X[on], r["j"][on], ages[on] / .9): R = s * w * (.10 + .30 * e) * (.6 + .8 * j); cv2.ellipse(m, (int((x + (j - .5) * .9 * s * e) * w), int((y - .30 * s * (1 - (1 - e) ** 2) * (.4 + j)) * w) - a0), (max(1, int(R * 1.5)), max(1, int(R * .7))), 0, 0, 360, int(190 * (1 - e)), -1)
            if a1 > a0: im[a0:a1] = lay(im[a0:a1], (m / 255.0).astype(F), mix(col(226, 236, 246), far, haze * .5))
    if not q.get("blue", 1) or t < T0 or t > T0 + 1.6 / sp + .5: return im
    X, Y = xy(im); near, F0, H0 = q.get("near", .19), hw * q.get("foot", 1.12), q.get("horizon", .35) * hw; dep = np.log(np.clip((F0 - H0 - .75 * near) / np.maximum(Y - H0, 1e-4), .3, rows[0]["z"])) / zf; o = (dep if q.get("from", "near") == "near" else 1 - dep) + q.get("curve", .35) * (X - q.get("x", .5)) ** 2 * (1 - dep); age = t - T0 - o / sp; on = (Y > H0 + .002) * 1.0; px = np.maximum(np.abs(np.gradient(age, axis=0)), 1e-5); c, l = col(*(q["blue"] if isinstance(q.get("blue"), list) else BLUE)), col(*q.get("light", PALE)); front = sm(age / .012) * np.exp(-np.maximum(age, 0) / .075) * on * (.45 if q.get("blocks") else 1); im = lay(im, np.clip(front * contours(im) * 1.1, 0, 1).astype(F), l); im = lay(im, (front * .30).astype(F), c); ring = np.zeros((h, w), F)
    for i in range(1 if q.get("blocks") else 3): ring = np.maximum(ring, np.clip((.0011 + .0016 * (1 - dep)) * w * (1 - .25 * i) - np.abs(age - .045 * i) / px + .5, 0, 1) * (1 - .3 * i) * on * (dep < .97))
    ring = ring * (.40 if q.get("blocks") else 1); return glow(lay(im, ring.astype(F), l), np.maximum(ring, .5 * front).astype(F), c, .010, .8)


PIECES4 = {f.__name__: f for f in (tremble, saw, seam, ranks)}
