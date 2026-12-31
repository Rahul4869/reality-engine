"""Solid bodies drawn by ray marching in plain numpy: part by part, so each part costs only its own patch of the picture.
A part = distance function + what it is made of. The result is not a picture but its bones: which part, how far, which way it faces, which cloth, how deep in a fold."""
import numpy as np
F = np.float32
def V(*a): return np.array(a, F)
def dot(a, P): return a[0] * P[0] + a[1] * P[1] + a[2] * P[2]
def sub(P, a): return np.stack([P[0] - a[0], P[1] - a[1], P[2] - a[2]])
def ln(P): return np.sqrt(P[0] * P[0] + P[1] * P[1] + P[2] * P[2])
def unit(v): v = np.asarray(v, F); return v / max(1e-6, float(np.sqrt((v * v).sum())))
def loc(P, o, R):
    """world -> the part's own axes (R: columns = its x, y, z)"""
    q = sub(P, o); return np.stack([dot(R[:, 0], q), dot(R[:, 1], q), dot(R[:, 2], q)])
def smin(a, b, k): h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def cone(P, a, b, ra, rb):
    q = sub(P, a); ba = b - a; L = max(1e-7, float((ba * ba).sum())); h = np.clip((q[0] * ba[0] + q[1] * ba[1] + q[2] * ba[2]) / L, 0, 1)
    q[0] -= ba[0] * h; q[1] -= ba[1] * h; q[2] -= ba[2] * h; return ln(q) - (ra + (rb - ra) * h), h
def chain(P, pts, rs, k=0.02):
    """a bent tube through pts; gives the distance and how far along (0..n-1)"""
    d = None
    for i in range(len(pts) - 1):
        e, h = cone(P, pts[i], pts[i + 1], rs[i], rs[i + 1]); h = h + i
        if d is None: d, s = e, h
        else: s = np.where(e < d, h, s); d = smin(d, e, k) if k else np.minimum(d, e)
    return d, s
def ell(q, r): 
    k0 = np.sqrt((q[0] / r[0]) ** 2 + (q[1] / r[1]) ** 2 + (q[2] / r[2]) ** 2); return (k0 - 1) * min(r)
class Cam:
    """The camera the painting was painted with: horizon hor, middle cx, ground line of depth 0 at gy, S pixels for one unit of height there; lens in pixels f."""
    def __init__(s, W, H, S, hor, gy, cx=None, f=3930., k=1.0):
        s.k = k; s.W, s.H = int(round(W * k)), int(round(H * k)); s.f = f * k; s.S = S * k; s.hor = hor * k; s.cx = (W / 2 if cx is None else cx) * k
        s.D = f / S; s.h = (gy - hor) / S; s.O = V(0, s.h, s.D)
    def px(s, p):
        z = s.D - p[2]; return np.array([s.cx + s.f * p[0] / z, s.hor - s.f * (p[1] - s.h) / z, s.f / z])
    def world(s, x, y, z=0.):
        """painting pixel (unscaled) at depth z -> x, y in units"""
        d = s.D - z; return (x * s.k - s.cx) * d / s.f, s.h - (y * s.k - s.hor) * d / s.f
class Part:
    def __init__(s, name, grp, sdf, tex, bound, step=0.9, own=0): s.name, s.grp, s.sdf, s.tex, s.bound, s.step, s.own = name, grp, sdf, tex, bound, step, own
def normal(f, P, e=0.0016):
    n = 0
    for s in ((1, -1, -1), (-1, -1, 1), (-1, 1, -1), (1, 1, 1)): s = np.array(s, F); d = f(np.stack([P[0] + e * s[0], P[1] + e * s[1], P[2] + e * s[2]])); n = n + np.stack([d * s[0], d * s[1], d * s[2]])
    return n / (ln(n) + 1e-9)
def march(part, cam, C, r):
    """rays through the pixels of box C=(x0,y0,x1,y1) -> pixel numbers hit, distance, places"""
    x0, y0, x1, y1 = C; O = cam.O; Oy, Oz = float(O[1]), float(O[2]); g = 5; h, w = y1 - y0, x1 - x0; gw, gh = (w + g - 1) // g, (h + g - 1) // g; bd = [([float(v) for v in c], float(q)) for c, q in part.bound]
    # first broad rays, one for g x g pixels, as thick as the block: they say where there is nothing, and how far the fine rays may jump at once
    bx = np.tile((x0 + (np.arange(gw, dtype=F) + .5) * g - cam.cx) / cam.f, gh); by = np.repeat(-(y0 + (np.arange(gh, dtype=F) + .5) * g - cam.hor) / cam.f, gw); wide = g * .5 * 1.42 / cam.f; keep = np.zeros(bx.shape, bool); lo = min(Oz - c[2] - q for c, q in bd); hi = max(Oz - c[2] + q for c, q in bd)
    for c, q in bd: z = Oz - c[2]; keep |= (bx * z - c[0]) ** 2 + (by * z - (c[1] - Oy)) ** 2 < (q * 1.02 + 0.004 + wide * z) ** 2
    T0 = np.full(bx.shape, -1, F); ib = np.flatnonzero(keep); bx, by = bx[ib], by[ib]; t = np.full(ib.shape, lo, F); inv = 1 / np.sqrt(1 + bx * bx + by * by)
    for it in range(11):
        if not len(ib): break
        d = part.sdf(np.stack([bx * t, Oy + by * t, Oz - t])).astype(F); m = d * part.step - wide * t; hit = m < .0012
        T0[ib[hit]] = t[hit]; t = t + np.maximum(m, .0012) * inv; go = ~hit & (t < hi); ib, bx, by, t, inv = ib[go], bx[go], by[go], t[go], inv[go]
    T0[ib] = t
    T0 = np.repeat(np.repeat(T0.reshape(gh, gw), g, 0), g, 1)[:h, :w].ravel(); ix = np.flatnonzero(T0 > 0); t = T0[ix]; dx = ((ix % w).astype(F) + x0 + .5 - cam.cx) / cam.f; dy = -((ix // w).astype(F) + y0 + .5 - cam.hor) / cam.f; dx, dy = dx.astype(F), dy.astype(F); inv = 1 / np.sqrt(1 + dx * dx + dy * dy); eps = 0.35 / cam.S; H = []
    for it in range(20):
        if not len(ix): break
        if it > 8: eps = .7 / cam.S
        P = np.stack([dx * t, Oy + dy * t, Oz - t]); d = part.sdf(P).astype(F); hit = d < eps
        if hit.any(): H.append((ix[hit], t[hit], P[:, hit]))
        t = t + d * inv * part.step; go = ~hit & (t < hi); ix, dx, dy, t, inv = ix[go], dx[go], dy[go], t[go], inv[go]
    if not H: return None
    return np.concatenate([h[0] for h in H]), np.concatenate([h[1] for h in H]), np.concatenate([h[2] for h in H], 1)
class Buf:
    """What the marching leaves behind for one person, on a patch of the picture."""
    def __init__(s, cam, C):
        s.C = C; h, w = C[3] - C[1], C[2] - C[0]; s.shape = (h, w); s.z = np.full(h * w, 1e9, F); s.part = np.full(h * w, -1, np.int16); s.sub = np.zeros(h * w, np.int16); s.grp = np.full(h * w, -1, np.int16)
        s.mat = np.zeros(h * w, np.uint8); s.fold = np.zeros(h * w, F); s.n = np.zeros((3, h * w), F)
    def im(s, k): return getattr(s, k).reshape((-1,) + s.shape) if k == 'n' else getattr(s, k).reshape(s.shape)
def box(cam, parts, pad):
    x0 = y0 = 1e9; x1 = y1 = -1e9
    for p in parts:
        for c, r in p.bound: q = cam.px(c); a = r * q[2] + pad; x0, y0, x1, y1 = min(x0, q[0] - a), min(y0, q[1] - a), max(x1, q[0] + a), max(y1, q[1] + a)
    return [int(max(0, x0)), int(max(0, y0)), int(min(cam.W, x1 + 1)), int(min(cam.H, y1 + 1))]
def shoot(cam, parts, pad=30):
    C = box(cam, parts, pad)
    if C[2] - C[0] < 4 or C[3] - C[1] < 4: return None
    B = Buf(cam, C); w = C[2] - C[0]
    for i, p in enumerate(parts):
        c = box(cam, [p], 2)
        if c[2] <= c[0] or c[3] <= c[1]: continue
        r = march(p, cam, c, 0)
        if r is None: continue
        ix, t, P = r; cw = c[2] - c[0]; j = (ix // cw + c[1] - C[1]) * w + ix % cw + c[0] - C[0]; ok = t < B.z[j] - 1e-5
        if not ok.any(): continue
        j, t, P = j[ok], t[ok], P[:, ok]; n = normal(p.sdf, P); mat, fold, sb = p.tex(P, n)
        B.z[j] = t; B.part[j] = i; B.grp[j] = p.grp; B.sub[j] = sb; B.mat[j] = mat; B.fold[j] = fold; B.n[:, j] = n
    return B
