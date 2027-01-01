"""puppet.py: takes painted figures apart and moves them like an animator does. Units everywhere: the painting laid on 1280 x 720 (an upright one on 720 x 1280).
Fig = one painted figure (mask, mesh, joints, bones); its drawing follows posed joints. Face = eyes, brows, mouth drawn on the ball of the head and turned with it.
Stage = camera with depth, layers, light. Nothing here knows a story."""
import cv2, numpy as np, math, os
from numba import njit, prange
cv2.setNumThreads(int(os.environ.get("CVT", "0")) or cv2.getNumberOfCPUs())
VW, VH = (int(v) for v in os.environ.get("VIEW", "1280x720").split("x"))      # a wide painting, or 720x1280: an upright one for the phone
SRC = os.environ.get("SRC", "prep/"); TEXW = int(os.environ.get("TEXW", "3344" if VW > VH else "1882")); TEXH = round(TEXW * (941 / 1672 if VW > VH else 1672 / 941)); KX, KY = TEXW / VW, TEXH / VH
TAU = 2 * math.pi
def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def mix(a, b, u): return a + (b - a) * u
def rnd(seed): return np.random.default_rng(seed)
# ---------------------------------------------------------------- pictures
_pic = {}
def pic(f):
    if f not in _pic:
        i = cv2.imread(SRC + f)
        if i is None: raise SystemExit("no picture " + SRC + f)
        _pic[f] = i if i.shape[1] == TEXW else cv2.resize(i, (TEXW, TEXH), interpolation=cv2.INTER_AREA if i.shape[1] > TEXW else cv2.INTER_CUBIC)
    return _pic[f]
def painting(n): return pic(f"{n}_x2.jpg")
def rawmask(n, k):
    m = cv2.imread(f"{SRC}{n}_{k}.png", 0); return cv2.resize(m, (TEXW, TEXH), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
class Tex:
    """a picture (3 or 4 channels, 4 = colour already times alpha) with smaller copies, so that it never flickers when it is drawn small"""
    def __init__(s, im):
        s.L = [im]; s.k = [1.0]
        while s.k[-1] > .16:
            k = s.k[-1] * .7071; s.k.append(k); s.L.append(cv2.resize(im, (max(8, round(im.shape[1] * k)), max(8, round(im.shape[0] * k))), interpolation=cv2.INTER_AREA))
    def at(s, mx, my, scale, border):
        """mx,my in pixels of the full picture; scale = screen pixels for one picture pixel"""
        i = 0
        while i + 1 < len(s.L) and s.k[i + 1] >= scale * .82: i += 1
        im = s.L[i]; kx, ky = im.shape[1] / s.L[0].shape[1], im.shape[0] / s.L[0].shape[0]
        return cv2.remap(im, (mx + .5) * kx - .5, (my + .5) * ky - .5, cv2.INTER_LINEAR if scale < 1.2 else cv2.INTER_CUBIC, borderMode=border)
@njit(cache=True)
def _ras(V, U, T, mx, my):
    H, W = mx.shape
    for t in range(T.shape[0]):
        a, b, c = T[t]; x0, y0 = V[a]; x1, y1 = V[b]; x2, y2 = V[c]; d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-6: continue
        lx = max(0, int(math.floor(min(x0, x1, x2)))); hx = min(W - 1, int(math.ceil(max(x0, x1, x2)))); ly = max(0, int(math.floor(min(y0, y1, y2)))); hy = min(H - 1, int(math.ceil(max(y0, y1, y2))))
        for y in range(ly, hy + 1):
            for x in range(lx, hx + 1):
                w1 = ((x - x0) * (y2 - y0) - (x2 - x0) * (y - y0)) / d; w2 = ((x1 - x0) * (y - y0) - (x - x0) * (y1 - y0)) / d; w0 = 1 - w1 - w2
                if w0 >= -1e-4 and w1 >= -1e-4 and w2 >= -1e-4: mx[y, x] = w0 * U[a, 0] + w1 * U[b, 0] + w2 * U[c, 0]; my[y, x] = w0 * U[a, 1] + w1 * U[b, 1] + w2 * U[c, 1]
@njit(cache=True)
def _geo(D, M, it):
    """distances that stay inside the figure, so that an arm never pulls the leg beside it"""
    H, W = M.shape; q = 1.41421
    for _ in range(it):
        ch = False
        for s in range(4):
            ys = range(H) if s < 2 else range(H - 1, -1, -1)
            for y in ys:
                xs = range(W) if s % 2 == 0 else range(W - 1, -1, -1)
                for x in xs:
                    if not M[y, x]: continue
                    b = D[y, x]
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            yy, xx = y + dy, x + dx
                            if (dx or dy) and 0 <= yy < H and 0 <= xx < W and M[yy, xx]:
                                v = D[yy, xx] + (q if dx and dy else 1.)
                                if v < b: b = v; ch = True
                    D[y, x] = b
        if not ch: break
    return D
# ---------------------------------------------------------------- figures
def segd(X, Y, a, b):
    ax, ay = a; dx, dy = b[0] - ax, b[1] - ay; L = dx * dx + dy * dy + 1e-9; t = np.clip(((X - ax) * dx + (Y - ay) * dy) / L, 0, 1); return np.hypot(X - ax - t * dx, Y - ay - t * dy)
def clean_mask(m, lo=.38, hi=.68, keep=None):
    a = sm((m - lo) / (hi - lo)); b = (a > .25).astype(np.uint8); n, lb, st, ce = cv2.connectedComponentsWithStats(b)
    if n > 2:
        big = st[1:, 4].max(); drop = [i for i in range(1, n) if st[i, 4] < (keep or .02) * big]
        if drop: a = a * ~np.isin(lb, drop)
    return a.astype(np.float32)
class Fig:
    """n picture, key(s) of its mask; J joints {name:(x,y)}; B bones [(name, from, to, radius, rigid)]; every joint's parent is the start of the bone that ends in it"""
    def __init__(s, n, key, J, B, cell=6., soft=9., tex=None, mask=None, face=None, minus=(), first=(), ball=None):
        s.first, s.ball = first, ball
        s.n, s.J, s.B = n, {k: np.float64(v) for k, v in J.items()}, B; s.par = {b[2]: b[1] for b in B}
        im = (tex if tex is not None else painting(n)); a = mask if mask is not None else clean_mask(np.max([rawmask(n, k) for k in ([key] if isinstance(key, str) else key)], 0))
        for k in minus: a = a * (1 - np.clip(rawmask(n, k) * 1.6, 0, 1))
        s.face = None
        if face: s.face = Face(face, s); im = s.face.wipe(im)
        s.alpha = a; ys, xs = np.where(a > .02); s.x0, s.y0 = max(0, xs.min() - 6), max(0, ys.min() - 6); x1, y1 = min(TEXW, xs.max() + 7), min(TEXH, ys.max() + 7)
        c = im[s.y0:y1, s.x0:x1].astype(np.float32); al = a[s.y0:y1, s.x0:x1]; s.tex = Tex(np.dstack([c * al[..., None], al * 255]).astype(np.uint8)); s._mesh(cell, soft)
    def _mesh(s, cell, soft):
        h, w = s.tex.L[0].shape[:2]; vx, vy = s.x0 / KX, s.y0 / KY; nx, ny = int(w / KX / cell) + 2, int(h / KY / cell) + 2
        g = 2.5; GX, GY = np.meshgrid(vx + np.arange(int(nx * cell / g) + 2) * g, vy + np.arange(int(ny * cell / g) + 2) * g)
        A = cv2.dilate(s.tex.L[0][..., 3], np.ones((5, 5), np.uint8)); M = cv2.remap(A, ((GX - vx) * KX).astype(np.float32), ((GY - vy) * KY).astype(np.float32), cv2.INTER_LINEAR, borderValue=0) > 40
        D = []
        for nm, a, b, r, rg in s.B:
            d = segd(GX, GY, s.J[a], s.J[b]); e = np.where((d <= max(r, g * 1.5)) & M, .35 * d / max(r, 1) * 4, 1e6); e = _geo((e / g).astype(np.float64), M, 60) * g; e = np.where(e > 1e5, d + 200, e); D.append(e)
        D = np.stack(D, -1); W = np.exp(-(D - D.min(-1, keepdims=True)) / soft); W /= W.sum(-1, keepdims=True); W = np.where(M[..., None], W, 0).astype(np.float32); m = M.astype(np.float32)
        for _ in range(3): W = np.dstack([cv2.blur(W[..., i], (5, 5)) for i in range(W.shape[2])]) / np.maximum(cv2.blur(m, (5, 5)), 1e-3)[..., None] * m[..., None]
        for _ in range(10):  # weights carried a little beyond the edge, for the corners of the mesh
            q = (W.sum(-1) > .5).astype(np.float32); bl = np.dstack([cv2.blur(W[..., i] * q, (3, 3)) for i in range(W.shape[2])]) / np.maximum(cv2.blur(q, (3, 3)), 1e-3)[..., None]; W = np.where(q[..., None] > 0, W, bl)
        X, Y = np.meshgrid(vx + np.arange(nx) * cell, vy + np.arange(ny) * cell); s.V = np.stack([X.ravel(), Y.ravel()], 1); gx, gy = ((s.V[:, 0] - vx) / g).astype(np.float32), ((s.V[:, 1] - vy) / g).astype(np.float32)
        s.W = np.stack([cv2.remap(W[..., i], gx[None], gy[None], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[0] for i in range(W.shape[2])], 1).astype(np.float64); s.W /= np.maximum(s.W.sum(1, keepdims=True), 1e-6)
        if s.ball and len(s.ball) == 4:   # (x, y, half width, half height) of a painted head: a ball stays a ball, the sleeve beside it gives way
            x, y, a, b = s.ball; d = (np.hypot((s.V[:, 0] - x) / a, (s.V[:, 1] - y) / b) - 1) * min(a, b); w = (1 - sm((d - cell * .8) / (cell * 2.2)))[:, None]; s.W = s.W * (1 - w) + w * np.float64([bb[0] == "head" for bb in s.B])[None]
        s.U = np.stack([(s.V[:, 0] - vx) * KX, (s.V[:, 1] - vy) * KY], 1); T = []
        big = cv2.dilate(A, np.ones((3, 3), np.uint8))
        for j in range(ny - 1):
            for i in range(nx - 1):
                a, b, c, d = int(j * cell * KY), int((j + 1) * cell * KY) + 1, int(i * cell * KX), int((i + 1) * cell * KX) + 1
                if big[a:b, c:d].size and big[a:b, c:d].max() > 3: q = j * nx + i; T += [(q, q + 1, q + nx), (q + 1, q + nx + 1, q + nx)]
        T = np.int64(T); lead = s.W.argmax(1)[T[:, 0]]; nm = [b[0] for b in s.B]; rank = np.array([0 if n in s.first else 2 if n == 'head' else 1.5 if n[:2] in ('br', 'xb', 'xc', 'xd') and n[2:].isdigit() else 1 for n in nm])[lead]; s.T = T[np.argsort(rank, kind='stable')]; s.flap = []
    def add_flap(s, a, t, wide, coat=False):
        """cloth: fast at a, free at t"""
        a, t = np.float64(a), np.float64(t); d = t - a; L = np.hypot(*d); u = ((s.V - a) @ d) / L / L; off = np.abs((s.V - a) @ np.float64([-d[1], d[0]])) / L
        w = sm(np.clip(u, 0, 1.3) / 1.0) * sm((wide * (1 + .4 * np.clip(u, 0, 1)) - off) / (wide * .45)) * (u > 0) * (1 - sm((u - 1.15) / .4)); lim = [i for i, b in enumerate(s.B) if b[0].startswith(("armA2", "armA3", "handA", "armB2", "armB3", "handB", "head"))]; w = w * (1 - np.clip(1.3 * s.W[:, lim].sum(1), 0, 1)) if lim else w   # an arm in a sleeve never blows about with the coat
        if coat:   # cloth beside a leg hangs on the body, never on the leg
            z = (sm((wide * (1 + .4 * np.clip(u, 0, 1)) - off) / (wide * .3)) * sm((u - .05) / .25))[:, None]; leg = np.array([bb[1][:2] in ("hL", "kL", "aL", "hR", "kR", "aR") or bb[2][:2] in ("kL", "kR") for bb in s.B]); up_ = next(i for i, bb in enumerate(s.B) if bb[1] == "hip" and bb[2] == "neck"); mv = (s.W * leg).sum(1, keepdims=True) * z; s.W = s.W * (1 - z * leg[None]); s.W[:, up_] += mv[:, 0]
        s.flap.append((a, d / L, L, np.clip(u, 0, 1.4), w)); return len(s.flap) - 1
    def desc(s, j): r = [k for k, p in s.par.items() if p == j]; return r + [y for k in r for y in s.desc(k)]
    def rest(s): return {k: v.copy() for k, v in s.J.items()}
    def mats(s, P):
        R = []
        for nm, a, b, r, rg in s.B:
            p0, p1, q0, q1 = s.J[a], s.J[b], P[a], P[b]; d, e = p1 - p0, q1 - q0; L, Q = np.hypot(*d), np.hypot(*e); th = math.atan2(e[1], e[0]) - math.atan2(d[1], d[0]); k = 1. if rg == 1 else Q / max(L, 1e-6)
            u = d / max(L, 1e-6); S = np.eye(2) + (k - 1) * np.outer(u, u) if rg != 2 else np.eye(2) * k   # rg: 0 stretches along itself, 1 stiff, 2 grows as a whole
            if rg == 0: S = S @ (np.eye(2) + (np.clip(k, .7, 2.) ** -.22 - 1) * (np.eye(2) - np.outer(u, u)))
            c, n = math.cos(th), math.sin(th); A = np.float64([[c, -n], [n, c]]) @ S; R.append((A, q0 - A @ p0))
        return R
    def verts(s, P, flaps=None, extra=None):
        R = s.mats(P); o = np.zeros_like(s.V)
        for i, (A, t) in enumerate(R): o += s.W[:, i:i + 1] * (s.V @ A.T + t)
        for i, f in enumerate(s.flap):
            v = (flaps or {}).get(i)
            if v is None: continue
            a, d, L, u, w = f; n = np.float64([-d[1], d[0]]); ang = v(u) if callable(v) else np.full(len(u), v)
            o += (w * L * np.minimum(u, 1.1) * np.sin(ang))[:, None] * n - (w * L * np.minimum(u, 1.1) * (1 - np.cos(ang)))[:, None] * d
        if extra is not None: o = extra(s.V, o)
        return o
    def headmat(s, P):
        for (nm, a, b, r, rg), m in zip(s.B, s.mats(P)):
            if nm == "head": return m
# ---- posing
def rot(f, P, j, deg, only=None):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); o = P[j]
    for k in f.desc(j):
        if only is None or k in only or any(k in f.desc(x) for x in only): d = P[k] - o; P[k] = o + np.float64([c * d[0] - s * d[1], s * d[0] + c * d[1]])
def shift(f, P, j, dx, dy, keep=()):
    for k in [j] + f.desc(j):
        if k not in keep: P[k] = P[k] + (dx, dy)
def ik(f, P, a, b, c, to, tail=(), stretch=1.06, give=.55):
    """two bones a-b-c reach the point; the elbow bends to the side it was painted on"""
    to = np.float64(to); L1, L2 = np.hypot(*(f.J[b] - f.J[a])), np.hypot(*(f.J[c] - f.J[b])); d = to - P[a]; D = np.hypot(*d); k = max(1., D / ((L1 + L2) * .999)); L1 *= min(k, stretch); L2 *= min(k, stretch); D0 = np.hypot(*(f.J[c] - f.J[a])); q_ = min(1., D / max(D0, 1e-6)) ** give; L1 *= q_; L2 *= q_
    D = min(D, (L1 + L2) * .999); D = max(D, abs(L1 - L2) + 1e-3); u = d / max(np.hypot(*d), 1e-6); r = f.J[b] - f.J[a]; q = f.J[c] - f.J[a]; sg = 1 if q[0] * r[1] - q[1] * r[0] >= 0 else -1
    ca = np.clip((L1 * L1 + D * D - L2 * L2) / (2 * L1 * D), -1, 1); sa = math.sqrt(1 - ca * ca) * sg; o = P[c].copy(); P[b] = P[a] + L1 * np.float64([ca * u[0] - sa * u[1], sa * u[0] + ca * u[1]]); P[c] = P[a] + u * D
    for t in tail: P[t] = P[t] + (P[c] - o)
def between(f, g, A, B, u, long=()):
    """the drawing between two painted poses: every bone turns and grows, the root goes straight. A, B posed joints of the two paintings. long: bones that turn the other way round"""
    root = f.B[0][1]; O = {root: mix(A[root], B[root], u)}; todo = list(f.B)
    while todo:
        b = todo.pop(0); a, c = b[1], b[2]
        if a not in O: todo.append(b); continue
        d, e = A[c] - A[a], B[c] - B[a]; t0, t1 = math.atan2(d[1], d[0]), math.atan2(e[1], e[0]); w = (t1 - t0 + math.pi) % TAU - math.pi
        if c in long: w = w - TAU * np.sign(w)
        t = t0 + w * u; L = mix(np.hypot(*d), np.hypot(*e), u); O[c] = O[a] + L * np.float64([math.cos(t), math.sin(t)])
    return O
# ---------------------------------------------------------------- faces on a ball
INK = (14, 11, 12)
def curve(p, n=6):
    p = np.float64(p); q = []
    for i in range(len(p) - 1): q += [mix(p[i], p[i + 1], k / n) for k in range(n)]
    return np.float64(q + [p[-1]])
class Face:
    """d: c centre, r radius, eyes [(x,y,half width,half height,degrees)], brows [[points round it]], mouth (x,y), mw half width, tilt degrees, lid (how far the lids hang), w stroke"""
    def __init__(s, d, fig): s.d = d; s.c = np.float64(d["c"]); s.r = float(d["r"]); s.fig = fig
    def wipe(s, im):
        """takes the painted features away: the skin is carried round the ball from beside them, rim and outline stay whole"""
        c, r = s.c, s.r; m = np.zeros((TEXH, TEXW), np.uint8); K = np.float64([KX, KY]); g = s.d.get("grow", .055) * r
        def poly(p, w): p = (np.float64(p) * K).round().astype(np.int32); cv2.fillPoly(m, [p], 255); cv2.polylines(m, [p], True, 255, max(1, int(2 * w * KX)), cv2.LINE_AA)
        for x, y, a, b, t in s.d["eyes"]: poly(cv2.ellipse2Poly((int(x * 8), int(y * 8)), (int(a * 8), int(b * 8)), int(t), 0, 360, 15) / 8., g)
        for b in s.d["brows"]: poly(b, g)
        for b in s.d.get("wipe", []): poly(b, g * .6)
        if s.d.get("mouth") and not s.d.get('beard'): x, y = s.d["mouth"]; w = s.d.get("mw", .15 * r) * 1.25; h = s.d.get("mh", .1 * r); t = math.radians(s.d.get("tilt", 0)); q = np.float64([[-w, -h], [w, -h], [w, h], [-w, h]]) @ np.float64([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]]); poly(q + (x, y), g * .4)
        bx = [int(v) for v in (max(0, (c[0] - r) * KX), max(0, (c[1] - r) * KY), min(TEXW, (c[0] + r) * KX), min(TEXH, (c[1] + r) * KY))]; sub = im[bx[1]:bx[3], bx[0]:bx[2]].astype(np.float32).mean(2); sm_ = m[bx[1]:bx[3], bx[0]:bx[2]]; yy, xx = np.mgrid[bx[1]:bx[3], bx[0]:bx[2]]; rad = np.hypot(xx / KX - c[0], yy / KY - c[1]) / r
        lum = np.median(sub[(rad < .6) & (sm_ == 0)]); dk = ((sub < lum * .62) & (rad < .93)).astype(np.uint8); n_, lb, st, _ = cv2.connectedComponentsWithStats(dk); hit = np.unique(lb[(sm_ > 0) & (dk > 0)]); lim = .06 * math.pi * r * r * KX * KY; near = cv2.dilate(sm_, np.ones((3, 3), np.uint8), iterations=max(1, int(.06 * r * KX))) > 0; add = np.zeros_like(sm_)
        for i in hit:
            if i: add[(lb == i) & ((st[i, 4] < lim) | (near & (not s.d.get('beard'))))] = 255
        sm_ |= cv2.dilate(add, np.ones((3, 3), np.uint8), iterations=max(2, int(.022 * r * KX)))   # what is left of a painted feature beside its given place is found by its darkness
        R = r * 1.25; N, Q = 1440, int(R * KX); th = np.arange(N) / N * TAU; rr = (np.arange(Q) + .5) / Q * R; X = (c[0] + np.outer(np.cos(th), rr)) * KX; Y = (c[1] + np.outer(np.sin(th), rr)) * KY; X, Y = X.astype(np.float32), Y.astype(np.float32)
        P = cv2.remap(im, X, Y, cv2.INTER_LINEAR).astype(np.float32); k = cv2.remap(m, X, Y, cv2.INTER_LINEAR) > 20; dark = (P.max(2) < 80); dkd = cv2.dilate(((P.mean(2) < lum * .72) & (rr[None] < r * (.97 if s.d.get('beard') else .0))).astype(np.uint8), np.ones((9, 13), np.uint8)) > 0   # hair, beard, ink: never carried into the skin
        for j in range(Q - 1, -1, -1):
            b = k[:, j]
            if b.sum() > N * .93 and j + 1 < Q: P[:, j] = cv2.blur(P[:, j + 1][None], (61, 1))[0]; k[:, j] = True
            elif b.any() and not b.all():
                g_ = np.where(~b & ~dkd[:, j])[0]; g_ = g_ if len(g_) > 24 else np.where(~b)[0]; x = np.arange(N); xp = np.concatenate([g_ - N, g_, g_ + N])
                for ch in range(3): sg = cv2.blur(P[:, j, ch][None], (1, 1))[0]; P[b, j, ch] = np.interp(x[b], xp, np.tile(sg[g_], 3))
        P2 = cv2.blur(P, (1, 31)); inn = (rr[None] < r * .9)[..., None] & k[..., None]; P = np.where(inn, P2, P); s.skin = im[int(c[1] * KY), int(c[0] * KX)]
        P[:, :6] = P[:, :6].mean((0, 1)) if k[:, :6].any() else P[:, :6]; yy, xx = np.mgrid[int((c[1] - r * 1.2) * KY):int((c[1] + r * 1.2) * KY), int((c[0] - r * 1.2) * KX):int((c[0] + r * 1.2) * KX)]; ok = (yy >= 0) & (yy < TEXH) & (xx >= 0) & (xx < TEXW); y0, y1, x0, x1 = max(0, yy.min()), min(TEXH, yy.max() + 1), max(0, xx.min()), min(TEXW, xx.max() + 1)
        yy, xx = np.mgrid[y0:y1, x0:x1]; dx, dy = xx / KX - c[0], yy / KY - c[1]; pr = np.hypot(dx, dy) / R * Q - .5; pt = (np.arctan2(dy, dx) % TAU) / TAU * N; Pw = np.vstack([P, P[:2]])
        f = cv2.remap(Pw, pr.astype(np.float32), pt.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); kk = np.vstack([k, k[:2]]).astype(np.float32); a = cv2.remap(kk, pr.astype(np.float32), pt.astype(np.float32), cv2.INTER_LINEAR); a = np.clip(cv2.GaussianBlur(a, (0, 0), 1.6) * 1.6, 0, 1)[..., None]
        o = im.copy(); o[y0:y1, x0:x1] = (im[y0:y1, x0:x1] * (1 - a) + f * a).astype(np.uint8); return o
    def turn(s, p, yaw, pitch):
        """points of the painting -> points after the ball has turned (degrees); second answer: how far each still faces us"""
        u = (np.float64(p) - s.c) / s.r; q = np.hypot(u[:, 0], u[:, 1]); u = u * np.minimum(1, .985 / np.maximum(q, 1e-9))[:, None]; z = np.sqrt(np.maximum(0, 1 - (u ** 2).sum(1))); a, b = math.radians(yaw), math.radians(pitch)
        x = u[:, 0] * math.cos(a) + z * math.sin(a); z = z * math.cos(a) - u[:, 0] * math.sin(a); y = u[:, 1] * math.cos(b) + z * math.sin(b); z = z * math.cos(b) - u[:, 1] * math.sin(b); q = np.hypot(x, y); k = np.where(z < 0, 1 / np.maximum(q, 1e-6), 1); return s.c + np.stack([x * k, y * k], 1) * s.r, z
    def shapes(s, e):
        """e: yaw, pitch, look (x,y share of the ball), lid 0..1 or [l,r], big (eye size), bi/bo (inner/outer end of the brow up, share of r), by (both up), bent, mo (open 0..1), mw (width), mc (smile +, frown -), mx,my, chew"""
        d, r = s.d, s.r; S = []; yaw, pit = e.get("yaw", 0), e.get("pitch", 0); lx, ly = e.get("look", (0, 0)); lid = e.get("lid", 0); lid = lid if isinstance(lid, (list, tuple)) else (lid, lid); base = d.get("lid", 0); sw = d.get("w", .045) * r; big = e.get("big", 1.)
        ey = [np.float64(v[:2]) for v in d["eyes"]]; F_ = np.float64([v + (lx * r, ly * r) for v in ey] + [np.float64(b).mean(0) for b in d["brows"]]); z0 = s.turn(F_, 0, 0)[1]; lo = np.minimum(.36, .92 * z0)
        for g_ in np.linspace(1, 0, 11):    # a head turns only so far that no eye and no brow slides over its rim: beyond that another painting is needed
            if (s.turn(F_, yaw * g_, pit * g_)[1] >= lo).all(): break
        yaw, pit = yaw * g_, pit * g_; t0 = lambda p: s.turn(p, yaw, pit)
        for i, (x, y, a, b, t) in enumerate(d["eyes"]):
            c = np.float64([x + lx * r, y + ly * r]); a, b = a * (big ** .6), b * big; ph = np.linspace(0, TAU, 33)[:-1]; q = np.stack([a * np.cos(ph), b * np.sin(ph)], 1); L = min(1., base + lid[i] * (1 - base)); T = math.radians(t); RM = np.float64([[math.cos(T), math.sin(T)], [-math.sin(T), math.cos(T)]])
            if .48 <= lid[i] <= .6: b *= .22; a = a * 1.3; c = c + (0, b * (.3 if d.get('beard') else 1.3)); L = 0.; q = np.stack([a * 1.12 * np.cos(ph), b * np.sin(ph)], 1)   # the drawing between open and shut: the whole eye pressed flat, never a hard lid
            if L > .02:
                cut = -b + 2 * b * min(L, 1) * (.55 if d.get('beard') else .93); lt = d.get('lt', (0, 0))[i]; q[:, 1] = np.maximum(q[:, 1], cut + lt * q[:, 0]); wl = a * (1.7 if L < .8 else 1.55); sag = (.10 if L < .75 else .24) * b * (L > .75 or base > 0); xs = np.linspace(-wl, wl, 9); ln = np.stack([xs, cut + lt * xs + sag * (1 - (xs / wl) ** 2) * (1 if L > .75 else -.6)], 1)
            if L < .93: p, z = t0(q @ RM + c); S.append(("fill", p, INK, 0, z.mean()))
            if L > .02: p, z = t0(ln @ RM + c); S.append(("line", p, INK, sw * (1.05 if L > .8 else .95), z.mean()))
        mid = np.mean(ey, 0)
        for x_, y_, a_, b_, t_, col_ in d.get("spots", ()):   # what sticks to a face (sauce, a freckle, a tear) turns with it
            T = math.radians(t_); ph = np.linspace(0, TAU, 25)[:-1]; w_ = 1 + .10 * np.sin(3 * ph + 1) + .06 * np.sin(5 * ph); q = np.stack([a_ * w_ * np.cos(ph), b_ * w_ * np.sin(ph)], 1) @ np.float64([[math.cos(T), math.sin(T)], [-math.sin(T), math.cos(T)]]); p, z = t0(q + (x_, y_)); S.insert(0, ("fill", p, tuple(col_), 0, z.mean()))
        for i, b in enumerate(d["brows"]):
            b = np.float64(b); cb = b.mean(0); x = b[:, 0] - cb[0]; w = np.abs(x).max(); inn = np.sign(mid[0] - cb[0]) or 1.; k = x / w * inn; bi, bo = e.get("bi", 0), e.get("bo", 0)
            if isinstance(bi, (tuple, list)): bi = bi[i]
            if isinstance(bo, (tuple, list)): bo = bo[i]
            b = b.copy(); b[:, 1] -= r * (e.get("by", 0) + bi * (k + 1) / 2 + bo * (1 - k) / 2 + e.get("bent", 0) * (1 - k * k)); b[:, 0] += lx * r * .4 + e.get("bin", 0) * r * inn; o_ = np.float64(d['brows'][i]); q0 = np.hypot(*(o_ - s.c).T) / r
            j = int(np.argmin([np.hypot(*(o_.mean(0) - v)) for v in ey])); eo = ey[j]; en = eo + np.float64([lx, ly]) * r; g_ = b.mean(0) - en; far = np.hypot(*g_) / r; ok_ = max(.42, min(np.hypot(*(o_.mean(0) - eo)) / r, .5)); b = b - g_ * max(0, 1 - ok_ / max(far, 1e-6))      # a brow is never further from its eye than a quarter of the head
            q1 = np.hypot(*(b - s.c).T) / r; b = s.c + (b - s.c) * np.minimum(1, np.maximum(q0, .86) / np.maximum(q1, 1e-6))[:, None]; p, z = t0(curve(np.vstack([b, b[:1]]), 4)[:-1]); q1 = np.hypot(*(p - s.c).T) / r; p = s.c + (p - s.c) * np.minimum(1, max(.92, min(q0.max(), .985)) / np.maximum(q1, 1e-6))[:, None]; S.append(("fill", p, INK, 0, z.mean()))
        if d.get("mouth") and not e.get("nomouth"):
            T = math.radians(d.get("tilt", 0) + e.get("mt", 0)); RM = np.float64([[math.cos(T), math.sin(T)], [-math.sin(T), math.cos(T)]]); c = np.float64(d["mouth"]) + np.float64([e.get("mx", 0), e.get("my", 0)]) * r; w = d.get("mw", .15 * r) * e.get("mw", 1.); o = e.get("mo", 0) * r; cu = e.get("mc", d.get("mc", 0)) * r
            if e.get("chew") is not None:
                h = e["chew"]; k = w * .9; q = [np.float64([[-k, .25 * k - h * k * .2], [-.35 * k, -.12 * k + h * k * .15], [.1 * k, .1 * k], [.55 * k, .3 * k - h * k * .2]]), np.float64([[-k * .72, -.45 * k], [-k * .8, -.1 * k], [-k, .35 * k]]), np.float64([[k * .95, -.6 * k], [k * .45, -.1 * k + h * k * .2], [k * .45, .3 * k], [k * .72, .85 * k]])]
                for v in q: v = cv2.GaussianBlur(curve(v, 6)[None], (3, 1), .8)[0]; p, z = t0(v @ RM + c); S.append(("line", p, INK, sw * .55, z.mean()))
            else:
                x = np.linspace(-1, 1, 17); y = -cu * x * x + cu * .5; a = np.sqrt(np.maximum(0, 1 - np.abs(x) ** 2.4))
                if o < .03 * r and d.get('beard'): pass
                elif o < .03 * r: p, z = t0(np.stack([x * w, y], 1) @ RM + c); S.append(("line", p, INK, sw * .62, z.mean()))
                else:
                    top = np.stack([x * w, y - o * .30 * a], 1); bot = np.stack([x * w, y + o * .70 * a], 1); q = np.vstack([top, bot[::-1]])
                    if e.get('nar', 1.) < 1: ph = np.linspace(0, TAU, 49)[:-1]; c_, s_ = np.cos(ph), np.sin(ph); g_ = lambda v: np.sign(v) * np.abs(v) ** .8; q = np.stack([w * g_(c_), o * (.2 + .5 * g_(s_))], 1); q[:, 0] *= 1 - (1 - e['nar']) * (.7 * o - q[:, 1]) / o
                    p, z = t0(q @ RM + c); S.append(("fill", p, (34, 16, 62), 0, z.mean()))
                    tx = np.linspace(-.78, .78, 13); hh = .52 if o > .1 * r else .4; tt = np.stack([tx * w, np.interp(tx, x, y) + o * .70 * np.sqrt(np.maximum(0, 1 - np.abs(tx) ** 2.4)) - o * hh * np.sqrt(np.maximum(0, 1 - (tx / .8) ** 2))], 1); bb = np.stack([tx * w, np.interp(tx, x, y) + o * .69 * np.sqrt(np.maximum(0, 1 - np.abs(tx) ** 2.4))], 1); p2, z2 = t0(np.vstack([tt, bb[::-1]]) @ RM + c); S.append(("fill", p2, (106, 98, 232), 0, z.mean())); S.append(("loop", p, INK, sw * .62, z.mean()))
        return S
# ---------------------------------------------------------------- the stage
class Cam:
    def __init__(s, x=VW / 2, y=VH / 2, z=1., rot=0., sx=0., sy=0., push=0.): s.x, s.y, s.z, s.rot, s.sx, s.sy, s.push = x, y, z, rot, sx, sy, push
def lens(a, b, u): return Cam(*[math.exp(mix(math.log(getattr(a, k)), math.log(getattr(b, k)), u)) if k == "z" else mix(getattr(a, k), getattr(b, k), u) for k in ("x", "y", "z", "rot", "sx", "sy", "push")])
def wet(tex):
    """where the painting may ripple: water and air, not the solid things in them (whatever is brown, grey or skin and thicker than a streak of light)"""
    if not hasattr(tex, "wet"):
        i = cv2.resize(tex.L[-1], (VW // 2, VH // 2), interpolation=cv2.INTER_AREA).astype(np.float32); b, g, r = i[..., 0], i[..., 1], i[..., 2]; ok = ((b - r > 10) | (i.min(2) > 135) | (i.max(2) < 16)).astype(np.uint8) * 255; no = cv2.morphologyEx(255 - ok, cv2.MORPH_OPEN, cv2.getStructuringElement(2, (5, 5))); no = cv2.dilate(cv2.morphologyEx(no, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)), np.ones((7, 7), np.uint8)); tex.wet = cv2.GaussianBlur(1 - no.astype(np.float32) / 255, (0, 0), 3.)
        for m in getattr(tex, "solid", ()): tex.wet = tex.wet * (1 - cv2.GaussianBlur(cv2.dilate(cv2.resize(m, (VW // 2, VH // 2), interpolation=cv2.INTER_AREA), np.ones((5, 5), np.uint8)).astype(np.float32) / 255, (0, 0), 2.))
    return tex.wet
class Stage:
    def __init__(s, W=1920, H=1080): s.W, s.H = W, H; s.k = W / VW; s.gx, s.gy = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H); s.gx, s.gy = s.gx.astype(np.float32), s.gy.astype(np.float32)
    def begin(s, cam, shake=(0, 0)):
        c = s.cam = cam; h = .5 / max(c.z, 1); s.cx = np.clip(c.x + shake[0], VW * h, VW * (1 - h)); s.cy = np.clip(c.y + shake[1], VH * h, VH * (1 - h)); s.im = np.zeros((s.H, s.W, 3), np.float32); s.c_, s.s_ = math.cos(c.rot), math.sin(c.rot)
    def to(s, P, d=.5):
        P = np.float64(P); c = s.cam; q = np.asarray(d, np.float64) - .5; q = q[:, None] if q.ndim else q; C = np.float64([s.cx, s.cy]); D = P + q * np.float64([c.sx, c.sy]) + (P - C) * q * c.push - C; k = c.z * s.k
        return np.stack([(D[..., 0] * s.c_ - D[..., 1] * s.s_) * k + s.W / 2, (D[..., 0] * s.s_ + D[..., 1] * s.c_) * k + s.H / 2], -1)
    def back(s, tex, depth=None, warp=None, light=1., near=1., mesh=(65, 37), bend=None):
        """the clean background: bends with its own depth, so the camera sees round things; warp(x,y)->x,y lets water and clouds live"""
        nx, ny = mesh; X, Y = np.meshgrid(np.linspace(-90, VW + 90, nx), np.linspace(-60, VH + 60, ny)); V = np.stack([X.ravel(), Y.ravel()], 1); d = np.full(len(V), .2) if depth is None else cv2.remap(depth, (np.clip(V[:, 0], 0, VW - 1) * depth.shape[1] / VW).astype(np.float32)[None], (np.clip(V[:, 1], 0, VH - 1) * depth.shape[0] / VH).astype(np.float32)[None], cv2.INTER_LINEAR)[0] * near
        i = np.arange(nx * ny).reshape(ny, nx)[:-1, :-1].ravel(); T = np.int64(np.concatenate([np.stack([i, i + 1, i + nx], 1), np.stack([i + 1, i + nx + 1, i + nx], 1)])); mx = np.full((s.H, s.W), -1e4, np.float32); my = mx.copy(); _ras(s.to(V if bend is None else bend(V.copy()), d), V, T, mx, my)
        if warp is not None:
            ox, oy = warp(mx, my); W = wet(tex); w = cv2.remap(W, mx * (W.shape[1] / VW) - .5, my * (W.shape[0] / VH) - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); mx, my = mx + (ox - mx) * w, my + (oy - my) * w
        o = tex.at(mx * KX - .5, my * KY - .5, s.cam.z * s.k / KX, cv2.BORDER_REFLECT_101).astype(np.float32); s.im = o * np.float32(light); return mx, my
    def layer(s, f, V, d=.5, light=1., op=1., add=0., clip=None, boil=None, tex=None, over=True):
        Q = s.to(V, d); x0, y0 = np.floor(Q.min(0)).astype(int) - 2; x1, y1 = np.ceil(Q.max(0)).astype(int) + 3; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(s.W, x1), min(s.H, y1)
        if x1 <= x0 or y1 <= y0: return None
        mx = np.full((y1 - y0, x1 - x0), -1e4, np.float32); my = mx.copy(); _ras(Q - (x0, y0), f.U, f.T, mx, my)
        if boil: mx, my = boil_(mx, my, boil)
        a0, b0, c0 = f.V[f.T[:, 0]], f.V[f.T[:, 1]], f.V[f.T[:, 2]]; o = (tex or f.tex).at(mx, my, s.cam.z * s.k / KX * getattr(f, "sc", 1.), cv2.BORDER_CONSTANT).astype(np.float32); A = o[..., 3:] / 255 * op
        if clip is not None: q = clip(s.gx[y0:y1, x0:x1] * s.W, s.gy[y0:y1, x0:x1] * s.H)[..., None]; A = A * q; o = o * q
        r = s.im[y0:y1, x0:x1]; r *= 1 - A * over; r += o[..., :3] * op * np.float32(light) + A * np.float32(add); return (x0, y0, x1, y1, A)
    def streak(s, f, VS, d=.5, light=1., op=.62):
        """the soft tail behind a fast thing: VS = its places from the oldest to the newest. The places are filled in so close
        (under 3 points on the screen) that no single outline can be seen, they fade towards the oldest; the thing itself is drawn whole on top by the caller"""
        L = [0.]
        for a, b in zip(VS, VS[1:]): L.append(L[-1] + float(np.abs(s.to(b, d) - s.to(a, d)).max()))
        if L[-1] < 8: return
        n = int(np.clip(L[-1] / 3., 8, 48)); keep = s.im; O_ = np.zeros_like(keep); A_ = np.zeros(keep.shape[:2] + (1,), np.float32); w = (np.arange(n) + .5) ** 1.1; w /= w.sum(); bx = None
        for i in range(n):
            q = (i + .5) / n * L[-1]; k = min(max(int(np.searchsorted(L, q)) - 1, 0), len(VS) - 2); u = (q - L[k]) / max(L[k + 1] - L[k], 1e-6); s.im = O_; r = s.layer(f, VS[k] * (1 - u) + VS[k + 1] * u, d, light, float(w[i]), over=False)
            if r: x0, y0, x1, y1, A = r; A_[y0:y1, x0:x1] += A; bx = r[:4] if bx is None else (min(bx[0], x0), min(bx[1], y0), max(bx[2], x1), max(bx[3], y1))
        s.im = keep
        if bx is None: return
        g = max(1.2, L[-1] / n * .8); m = int(3 * g) + 1; x0, y0, x1, y1 = max(0, bx[0] - m), max(0, bx[1] - m), min(s.W, bx[2] + m), min(s.H, bx[3] + m); C = cv2.GaussianBlur(O_[y0:y1, x0:x1], (0, 0), g); B = np.clip(cv2.GaussianBlur(A_[y0:y1, x0:x1], (0, 0), g), 0, 1)[..., None]; r = keep[y0:y1, x0:x1]; r *= 1 - B * op; r += C * op
    def face(s, f, P, e, d=.5, light=1.):
        A, t = f.headmat(P); k = s.cam.z * s.k; a = s.to(f.face.c @ A.T + t, d); S = f.face.shapes(e); R = f.face.r * 1.12 * k; x0, y0, x1, y1 = [int(v) for v in (max(0, a[0] - R), max(0, a[1] - R), min(s.W, a[0] + R + 1), min(s.H, a[1] + R + 1))]
        if x1 <= x0 or y1 <= y0: return
        q = 2 if k < 3 else 1; w, h = (x1 - x0) * q, (y1 - y0) * q; r = s.im[y0:y1, x0:x1]
        for kind, p, col, sw, z in S:
            if z < .02: continue
            p = (s.to(p @ A.T + t, d) - (x0, y0)) * q; m = np.zeros((h, w), np.uint8); i = (p * 16).round().astype(np.int32)
            if kind == "fill": cv2.fillPoly(m, [i], 255, cv2.LINE_AA, 4)
            else:
                th = max(1, int(round(sw * k * q * min(1, .55 + z)))); cv2.polylines(m, [i], kind == "loop", 255, th, cv2.LINE_AA, 4)
                if kind == "line": [cv2.circle(m, tuple(int(v) for v in e_), int(th * 8), 255, -1, cv2.LINE_AA, 4) for e_ in (i[0], i[-1])]
            m = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255; r *= 1 - m; r += m * np.float32(col) * (np.float32(light) if col != INK else 1)
    def out(s, W=VW, H=VH): return cv2.resize(np.clip(s.im, 0, 255), (W, H), interpolation=cv2.INTER_AREA).astype(np.uint8) if W != s.W else np.clip(s.im, 0, 255).astype(np.uint8)
@njit(cache=True, parallel=True)
def _boil(mx, my, seed, a, L):
    H, W = mx.shape; ox, oy = np.empty_like(mx), np.empty_like(my); s = seed * 2.399
    for y in prange(H):
        for x in range(W): u, v = mx[y, x], my[y, x]; ox[y, x] = u + a * math.sin(v / L + s) * math.cos(u / L * .7 + s * 1.7); oy[y, x] = v + a * math.sin(u / L * 1.1 + s * 2.3) * math.cos(v / L * .8 - s)
    return ox, oy
def boil_(mx, my, b): return _boil(mx, my, float(b[0]), float(b[1]) * KX, float(b[2]) * KX)
@njit(cache=True, parallel=True)
def ripple(mx, my, t, y0, y1, a, L):
    """water: waves small far away and long near; nothing moves above y0"""
    H, W = mx.shape; ox, oy = np.empty_like(mx), np.empty_like(my)
    for y in prange(H):
        for x in range(W):
            u, v = mx[y, x], my[y, x]; k = min(1., max(0., (v - y0) / (y1 - y0))); g = min(1., max(0., (v - y0) / 10.)); l = L * (.25 + k); am = a * (.25 + k) * g; ph = v / l * 2.6; ox[y, x] = u + am * (math.sin(ph - t * 4.1 + u / l * .45) + .6 * math.sin(ph * 1.7 + t * 3.0 - u / l * .8)); oy[y, x] = v + am * .55 * math.sin(ph * .8 + u / l * .65 - t * 3.3)
    return ox, oy
@njit(cache=True, parallel=True)
def drift(mx, my, t, y1, a):
    """clouds: slow swelling above y1"""
    H, W = mx.shape; ox, oy = np.empty_like(mx), np.empty_like(my)
    for y in prange(H):
        for x in range(W): u, v = mx[y, x], my[y, x]; g = min(1., max(0., (y1 - v) / 90.)); ox[y, x] = u + a * g * (math.sin(v / 70. + t * .7) + .7 * math.sin(u / 110. - t * .5 + v / 50.)); oy[y, x] = v + a * .6 * g * math.sin(u / 90. + t * .8)
    return ox, oy
# ---------------------------------------------------------------- timing
def keys(t, K, ease="s"):
    """K: [(time, value)] ; value number or tuple. Smooth between, held outside"""
    if t <= K[0][0]: return K[0][1]
    for (a, x, *m), (b, y, *n) in zip(K, K[1:]):
        if t < b:
            u = (t - a) / (b - a); e = n[0] if n else ease; u = {"s": lambda v: v * v * (3 - 2 * v), "l": lambda v: v, "in": lambda v: v ** 2.4, "out": lambda v: 1 - (1 - v) ** 2.6, "back": lambda v: 1 + 2.7 * (v - 1) ** 3 + 1.7 * (v - 1) ** 2, "hold": lambda v: 0.}[e](u)
            return tuple(mix(p, q, u) for p, q in zip(x, y)) if isinstance(x, tuple) else mix(x, y, u)
    return K[-1][1]
def spring(t, t0, f=3., d=4.): s = t - t0; return 0. if s < 0 else math.exp(-d * s) * math.sin(TAU * f * s)
def settle(t, t0, f=3., d=4.): s = t - t0; return 0. if s < 0 else 1 - math.exp(-d * s) * math.cos(TAU * f * s)
def blink(t, L, lo=0.):
    """drawings of a blink: half, shut, shut, half"""
    for b in L:
        s = (t - b) * 12
        if 0 <= s < 4: return max(lo, (.55, 1., 1., .5)[int(s)])
    return lo
class Follow:
    """what hangs on a moving thing comes after it: a damped spring driven by the anchor's path and the wind. path(t)->(x,y), gives the angle for the time t and each link"""
    def __init__(s, path, t0, t1, f=1.7, d=2.6, gain=.010, wind=lambda t: 0., links=3, lag=.07):
        s.t0, s.h = t0 - .4, 1 / 96; n = int((t1 - s.t0) / s.h) + 60; T = s.t0 + np.arange(n) * s.h; X = np.float64([path(max(t0, t)) for t in T]); A = np.gradient(np.gradient(X[:, 0], s.h), s.h) + .35 * np.gradient(np.gradient(X[:, 1], s.h), s.h); A = np.convolve(A, np.ones(7) / 7, "same"); w = TAU * f; a = v = 0.; s.a = np.zeros(n)
        for i in range(n): v += (-w * w * (a - wind(T[i])) - 2 * d * v - gain * A[i]) * s.h; v = max(-30, min(30, v)); a += v * s.h; s.a[i] = max(-1.3, min(1.3, a))
        s.links, s.lag = links, lag
    def at(s, t): i = (t - s.t0) / s.h; i = min(max(i, 0), len(s.a) - 2); k = int(i); return mix(s.a[k], s.a[k + 1], i - k)
    def cloth(s, t, wave=0., f=1.6): return lambda u: np.interp(t - s.lag * 3 * u, s.t0 + np.arange(len(s.a)) * s.h, s.a) + wave * np.sin(TAU * f * t - 3.2 * u) * u
