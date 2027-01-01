"""Our round-headed people as solid bodies: one kit, dressed by a look (jacket, sweater or robe; jeans, leggings or skirt; shoes or bare feet; bald, hair cap with braids, crown)."""
import numpy as np
from solid import *
from pose import Dims, Rope, Spring, R_, Rx, Ry
M = {n: i for i, n in enumerate('skin top trim shirt legs shoe sole hair rib crown crownd dark sock inside wax flame'.split())}
ip = lambda s, xs, ys: np.interp(s, xs, ys).astype(F)
def ang(x, z): return np.arctan2(x, z)
Z0 = lambda P: np.zeros(P.shape[1], np.int16)
class Person:
    def __init__(s, D, top='jacket', low='jeans', foot='shoe', head='bald', seat=0): s.D, s.top, s.low, s.foot, s.headk, s.seat = D, top, low, foot, head, seat; s.sim = {}; s.t = 0
    # ---------- pieces
    def torso(s, k, grow=0.):
        """coordinates along the bent back: s 0 hips .. 1 neck, x to its left, z to its front (all in body heights)"""
        H = k.H; a, b, c = k.hip, k.p1, k.nb; ax = c - a; L2 = float((ax * ax).sum()); X0, X1 = k.Rp[:, 0], k.Rc[:, 0]; Zp, Zc = k.Rp[:, 2], k.Rc[:, 2]
        def f(P):
            u = np.clip(dot(ax, sub(P, a)) / L2, -.6, 1.3)
            for _ in range(2):
                m = np.clip(u, 0, 1); T0, T1 = 2 * (b - a), 2 * (c - b); T = [T0[i] * (1 - m) + T1[i] * m for i in range(3)]; cc = [a[i] * (1 - m) ** 2 + 2 * m * (1 - m) * b[i] + m * m * c[i] + T[i] * (u - m) for i in range(3)]
                q = [P[i] - cc[i] for i in range(3)]; u = np.clip(u + (q[0] * T[0] + q[1] * T[1] + q[2] * T[2]) / (T[0] ** 2 + T[1] ** 2 + T[2] ** 2), -.6, 1.3)
            m = np.clip(u, 0, 1); return u, sum(q[i] * (X0[i] * (1 - m) + X1[i] * m) for i in range(3)) / H, sum(q[i] * (Zp[i] * (1 - m) + Zc[i] * m) for i in range(3)) / H
        return f
    def body(s, k, name, grp, mat, S, A, B, lo, hi, front=None, tex=None, wob=None, r=.13):
        H = k.H; T = s.torso(k); ls = float(np.sqrt(((k.nb - k.hip) ** 2).sum())) / H
        def f(P):
            u, x, z = T(P); a, b = ip(u, S, A), ip(u, S, B); q = np.sqrt((x / a) ** 2 + (z / b) ** 2 + 1e-9); d = (q - 1) * np.minimum(a, b)
            if wob: d = d + wob(u, x, z)
            l = lo(x, z) if callable(lo) else lo; d = np.maximum(d, (l - u) * ls); d = smax(d, (u - hi) * ls, .02)
            if front: w = front(u); d = np.maximum(d, np.minimum(z - .0, w - np.abs(x)))
            return d * H
        def tx(P, n):
            u, x, z = T(P); l = lo(x, z) if callable(lo) else lo; up = dot((k.nb - k.hip) / (ls * H), n); inn = (u < l + .035) & (up < -.75); mt = np.where(inn, M['inside'], M[mat]).astype(np.uint8); fo = np.zeros(len(u), F); sb = np.where(inn, 1, 0)
            if tex: mt, fo, sb = tex(u, x, z, n, mt, fo, sb, l)
            return mt, fo, sb
        return Part(name, grp, f, tx, [(k.hip + (k.p1 - k.hip) * .1, r * H), (k.hip - k.Rp[:, 1] * .05 * H, r * H), (k.p1, r * H), (k.nb - k.Rc[:, 1] * .05 * H, r * .9 * H), (k.nb, .08 * H)], .72)
    def tube(s, k, name, grp, mat, pts, rs, sm=.02, cut=None, bend=1, wr=0., mats=None, step=.85, crease=1., free=None, long=0.):
        """sleeve or trouser leg: bent tube with folds where it bends; cut = (point, outward axis): open end, dark inside"""
        H = k.H; pts = [np.asarray(p, F) for p in pts]; rs = [r * H for r in rs]; b = pts[bend]; inn = (pts[bend - 1] + pts[bend + 1]) / 2 - b if len(pts) > bend + 1 else V(0, 0, 0); sharp = min(1., float(np.sqrt((inn * inn).sum())) / (.055 * H)); inn = unit(inn)
        side = unit(np.cross(pts[bend] - pts[bend - 1], V(.3, .2, 1)))
        def wave(P, u):
            q = sub(P, b); th = np.arctan2(dot(side, q), dot(inn, q)); return np.cos(u * 15 + 1.8 * np.cos(th * 2 + 1) + (sum(map(ord, name)) % 5)), np.exp(-((u - bend) / .30) ** 2)
        def f(P):
            d, u = chain(P, pts, rs, sm * H)
            if wr: w, e = wave(P, u); d = d + wr * H * w * (.35 + e)
            if cut is not None: d = np.maximum(d, dot(cut[1], sub(P, cut[0])))
            return d
        def tx(P, n):
            d, u = chain(P, pts, rs, 0); w, e = wave(P, u); fo = np.clip((w - .40) * 3.2, 0, 1.5) * e * np.clip(dot(inn, n) * 1.3 + .25, 0, 1) * sharp * crease
            if long: q = sub(P, b); th = np.arctan2(dot(side, q), dot(inn, q)); v = np.cos(u * 7.5 + 1.5 * np.sin(th + 1.1) + 2.2 * th + long); g = np.clip((v - .80) * 8, 0, 1.7) * np.clip(1.1 - np.abs(((u * 1.7 + th * .35) % 1) - .5) * 1.6, 0, 1) * (u > .35); fo = np.maximum(fo, g)
            mt = np.full(len(u), M[mat], np.uint8); sb = Z0(P)
            if free is not None: sb[u > free] = 7
            if mats: mt, fo, sb = mats(u, n, mt, fo, sb, P)
            if cut is not None: i = dot(cut[1], n) > .9; i &= dot(cut[1], sub(P, cut[0])) > -.004 * H; mt = np.where(i, M['inside'], mt); sb = np.where(i, 9, sb); fo = np.where(i, 0, fo)
            return mt, fo, sb
        bd = []
        for i in range(len(pts) - 1):
            for q in (0., .34, .67, 1.): bd.append((pts[i] + (pts[i + 1] - pts[i]) * q, max(rs[i], rs[i + 1]) + (wr + .02) * H + float(np.sqrt(((pts[i + 1] - pts[i]) ** 2).sum())) * .17))
        return Part(name, grp, f, tx, bd, step)
    def hand(s, k, a, grp):
        H = k.H * getattr(s, 'handk', 1.); W, Rr = getattr(k, 'arm' + a)[2], getattr(k, 'Rw' + a); curl, spread, thumb = getattr(k, 'grip' + a); sg = -1 if a == 'l' else 1      # thumb side: x of the hand frame
        c = curl; segs = []; L = (.052, .060, .056, .044)
        for i in range(4):
            x = (.031, .0105, -.0105, -.031)[i] * sg; y0 = (.066, .072, .070, .060)[i]; sa = (1.5 - i) * .38 * spread * sg; a1 = c * 1.35; a2 = c * 2.9; l = L[i] * (1.20 - .20 * min(1, max(0, c)))
            p0 = V(x, y0, .002); d1 = V(np.sin(sa) * np.cos(a1), np.cos(sa) * np.cos(a1), np.sin(a1)); d2 = V(np.sin(sa) * np.cos(a2), np.cos(sa) * np.cos(a2), np.sin(a2)); p1 = p0 + d1 * l * .5; segs.append((p0, p1, p1 + d2 * l * .52))
        ta = .35 + .75 * thumb; q0 = V(.030 * sg, .026, .012); q1 = q0 + V(np.sin(ta) * sg, np.cos(ta), .45 * c + .15) * .034; q2 = q1 + V(np.sin(ta - .5 - c) * sg, np.cos(ta - .5 - c), .5 * c + .1) * .030; segs.append((q0, q1, q2)); rf = .0165
        def ds(q):
            D = [ell(sub(q, V(0, .040, 0)), (.044, .046, .026))]
            D[0] = smin(D[0], cone(q, V(0, -.02, 0), V(0, .02, 0), .026, .030)[0], .02)
            for (u, v, w) in segs: D.append(chain(q, (u, v, w), (rf * 1.02, rf, rf * .96), 0)[0])
            return D
        def f(P):
            D = ds(loc(P, W, Rr) / H); fi = np.minimum.reduce(D[1:]); return smin(D[0], fi, .008) * H
        def tx(P, n):
            q = loc(P, W, Rr) / H; D = np.stack(ds(q)); D[0] += .0035; i = D.argmin(0); return np.full(len(i), M['skin'], np.uint8), np.zeros(len(i), F), i
        C0 = W + Rr @ (V(0, .045, 0) * H); return Part('hand' + a, grp, f, tx, [(C0, .102 * H), (W + Rr @ (V(0, .1, .0) * H), .07 * H), (W + Rr @ (V(0, .07, .05) * H), .065 * H)], .8)
    def shoe(s, k, a, grp):
        q_ = getattr(s, 'shoek', 1.22); H = k.H * q_; Rr = getattr(k, 'Rf' + a); A = getattr(k, 'leg' + a)[2] + Rr @ V(0, .054 * (q_ - 1), .008) * k.H; K = [V(0, -.004, -.022), V(0, -.014, .040), V(0, -.024, .098)]; rr = (.043, .043, .037); g = lambda v: v * V(1, 0, 1)
        def f(P):
            q = loc(P, A, Rr) / H; d, u = chain(q, K, rr, .03); d = smax(d, -(q[1] + .040), .008); q2 = np.stack([q[0], q[1] * 0, q[2]]); e, _ = chain(q2, [g(v) for v in K], [r + .006 for r in rr], .03); e = smax(e, np.abs(q[1] + .042) - .012, .006); return np.minimum(d, e) * H
        def tx(P, n):
            q = loc(P, A, Rr) / H; up = Rr.T @ np.eye(3, dtype=F); mt = np.full(P.shape[1], M['shoe'], np.uint8); sb = Z0(P); so = q[1] < -.030; toe = (q[2] > .090 + .25 * (q[1] + .03)) & ~so
            lace = (np.abs(q[0]) < .024) & (q[2] > .012) & (q[2] < .078) & (q[1] > -.012) & ((q[2] * 1.0 / .0165) % 1 < .56) & ~so; mt[so | toe | lace] = M['sole']; sb = np.where(so, 1, np.where(toe, 2, np.where(lace, 0, sb))); un = so & (q[1] < -.052); mt[un] = M['sole']; fo = np.where(un, .8, 0).astype(F); return mt, fo, sb
        return Part('shoe' + a, grp, f, tx, [(A + Rr @ (V(0, -.01, -.02) * H), .06 * H), (A + Rr @ (V(0, -.015, .04) * H), .06 * H), (A + Rr @ (V(0, -.02, .10) * H), .056 * H)], .85)
    def bare(s, k, a, grp):
        H = k.H * (1.26 if s.seat else 1.10); h, K0, A = getattr(k, 'leg' + a); Rr = getattr(k, 'Rf' + a); sg = 1 if a == 'l' else -1; shin = (Rr.T @ (K0 - A)) / H * (.62 if s.seat else .12)
        toes = [(V(sg * x, -.030, z), r) for x, z, r in ((-.030, .112, .0175), (-.009, .118, .0140), (.0085, .114, .0128), (.0235, .106, .0118), (.0365, .095, .0108))]; K = [V(0, .012, -.004), V(0, -.018, .040), V(sg * .002, -.026, .088)]
        def ds(q):
            d = chain(q, K, (.031, .031, .034), .03)[0]; d = smin(d, cone(q, V(0, -.012, -.022), V(0, -.012, -.02), .032, .032)[0], .02); d = smin(d, cone(q, V(0, .0, -.004), shin, .030, .036)[0], .02); return [d] + [cone(q, c * V(.95, 1, .86), c, r, r)[0] for c, r in toes]
        def f(P): q = loc(P, A, Rr) / H; D = ds(q); return smin(D[0], np.minimum.reduce(D[1:]), .006) * H
        def tx(P, n): D = np.stack(ds(loc(P, A, Rr) / H)); D[0] += .003; i = D.argmin(0); return np.full(len(i), M['skin'], np.uint8), np.zeros(len(i), F), i
        return Part('foot' + a, grp, f, tx, [(A, .06 * H), (A + (K0 - A) * .28, .065 * H), (A + (K0 - A) * .5, .06 * H), (A + Rr @ (V(0, -.02, .05) * H), .07 * H), (A + Rr @ (V(0, -.02, .10) * H), .06 * H)], .85)
    def cone_(s, k, name, grp, mat, a, b, ra, rb, open_=1, rib=0, step=.85, slant=None):
        """a collar or cuff: short wide ring, dark inside, ribbed if knitted"""
        H = k.H; ax = unit(b - a); L = float(np.sqrt(((b - a) ** 2).sum())) / H; X = unit(np.cross(ax, V(.1, .2, 1))); Y = np.cross(ax, X)
        def f(P):
            q = sub(P, a) / H; y = dot(ax, q); r = np.sqrt(np.maximum(1e-9, (q * q).sum(0) - y * y)); h = np.clip(y / L, 0, 1); R = ra + (rb - ra) * h
            if rib: R = R + .0005 * np.cos(rib * np.arctan2(dot(X, q), dot(Y, q)))
            return smax(r - R, np.maximum(-y, y - L), .010) * H
        def tx(P, n):
            q = sub(P, a) / H; y = dot(ax, q); r = np.sqrt(np.maximum(1e-9, (q * q).sum(0) - y * y)); h = np.clip(y / L, 0, 1); R = ra + (rb - ra) * h; i = (y > L * .8) & (r < R - .009) & (dot(ax, n) > .7) if open_ else np.zeros(len(y), bool); mt = np.where(i, M['inside'], M[mat]).astype(np.uint8); fo = np.zeros(len(y), F)
            if rib: fo = np.clip(-np.cos(rib * np.arctan2(dot(X, q), dot(Y, q))) * 2 - 1.1, 0, 1) * .75; fo[i] = 0
            return mt, fo, np.where(i, 1, 0)
        return Part(name, grp, f, tx, [((a + b) / 2, (max(ra, rb) + L * .5) * H)], step)
    # ---------- whole person
    def parts(s, k, dt):
        H = k.H; D = s.D; P = []; R = k.R; C = k.C; sm = s.sim
        # head
        Rh, hd = k.Rh, k.hd
        def fh(P_): return ln(sub(P_, hd)) - R
        P.append(Part('head', 1, fh, lambda P_, n: (np.full(P_.shape[1], M['skin'], np.uint8), np.zeros(P_.shape[1], F), Z0(P_)), [(hd, R)], 1.))
        nk = .036; P.append(s.tube(k, 'neck', 1, 'skin', [k.nb - k.Rc[:, 1] * .03 * H, k.nb + (hd - k.nb) * .4, hd], [nk, nk, nk], .01))
        if s.headk == 'braids':
            def fc(P_): q = loc(P_, hd, Rh) / R; return smax(np.sqrt((q * q).sum(0)) - 1.045, q[2] - .46 - .10 * q[1], .05) * R
            P.append(Part('cap', 2, fc, lambda P_, n: (np.full(P_.shape[1], M['hair'], np.uint8), np.zeros(P_.shape[1], F), Z0(P_)), [(hd, R * 1.05)], .95))
            for i, sg in enumerate((1, -1)):
                rp = sm.setdefault('br%d' % i, Rope(6, .335 * R)); root = hd + Rh @ (V(sg * .52, -.10 - .0 * i, -.86) * R); way = Rh @ unit(V(sg * .55, -.25, -.8)); Q = rp.go(root, way, dt, wind=(s.wind[0], s.wind[1] + (.9, -1.5)[i], s.wind[2]), ball=(hd, R * 1.12)).copy(); pb = Q[:4]; tl = Q[3:]
                rb = (.178, .188, .182, .165)
                def fb(P_, pb=pb): return np.minimum.reduce([ln(sub(P_, c)) - r * R for c, r in zip(pb, rb)])
                def tb(P_, n, pb=pb): j = np.stack([ln(sub(P_, c)) - r * R for c, r in zip(pb, rb)]).argmin(0); return np.full(len(j), M['hair'], np.uint8), np.zeros(len(j), F), j
                P.append(Part('braid%d' % i, 3, fb, tb, [(c, r * R) for c, r in zip(pb, rb)], .95)); ax = unit(tl[2] - tl[0]); u1 = unit(np.cross(ax, V(0, .3, 1))); u2 = np.cross(ax, u1); fl = []
                for j in range(5): a_ = (j - 2) * .30; tip = tl[0] + ax * R * (.62 - .07 * abs(j - 2)) + u1 * R * np.sin(a_) * .55 + u2 * R * .1 * (j % 2 - .5); fl.append((tl[0] + ax * .1 * R, (tl[0] + tip) / 2 + u1 * R * np.sin(a_) * .10, tip))
                def ft(P_, fl=fl): return smin(np.minimum.reduce([chain(P_, q, (.10 * R, .085 * R, .012 * R), 0)[0] for q in fl]), ln(sub(P_, fl[0][0])) - .11 * R, .05 * R)
                P.append(Part('tuft%d' % i, 3, ft, lambda P_, n: (np.full(P_.shape[1], M['hair'], np.uint8), np.zeros(P_.shape[1], F), Z0(P_) + 5), [(tl[0] + ax * .35 * R, .62 * R)], .8))
        if s.headk == 'crown':
            N = 9; tilt = getattr(s, 'crown_tilt', 0.); Rc = Rh @ Rx(tilt); y0, yb, ys = .40, .64, 1.02
            def cr(q): th = np.arctan2(q[0], q[2]); u = (th / (2 * np.pi) * N) % 1; return th, u, np.sqrt(q[0] ** 2 + q[2] ** 2)
            def rad(y): return .955 + (y - .4) * .16
            cx_, cz_ = float(Rc[2, 0]), float(Rc[2, 2]); m_ = max(np.hypot(cx_, cz_), 1e-3); cx_, cz_ = cx_ / m_, cz_ / m_      # the points behind the head are left out, as the painter does
            def fk(P_):
                q = loc(P_, hd, Rc) / R; th, u, r = cr(q); a_ = (np.floor(th / (2 * np.pi) * N) + .5) / N * 2 * np.pi; face = (np.cos(a_) * cz_ + np.sin(a_) * cx_ > .12).astype(F); h = np.where(np.cos(a_) * cz_ + np.sin(a_) * cx_ < -.15, -9, yb + (ys - yb) * (1 - np.abs(2 * u - 1)) * face); d = np.maximum(np.abs(r - rad(q[1])) - .022, np.maximum(y0 - q[1], (q[1] - h) * .55)); return d * R
            def tk(P_, n):
                q = loc(P_, hd, Rc) / R; th, u, r = cr(q); inn = r < rad(q[1]) - .004; band = q[1] < y0 + .19; dk = (u > .5) & ~band; mt = np.where(inn | dk, M['crownd'], M['crown']).astype(np.uint8); return mt, np.where(inn, .55, 0).astype(F), np.where(inn, 3, np.where(band, 1, 2 + dk * 0))
            P.append(Part('crown', 4, fk, tk, [(hd + Rc @ (V(0, .7, 0) * R), 1.12 * R)], .55)); tips = [hd + Rc @ (V(np.sin(a) * rad(ys), ys + .04, np.cos(a) * rad(ys)) * R) for a in (np.arange(N) + .5) / N * 2 * np.pi if np.cos(a) * cz_ + np.sin(a) * cx_ > .12]
            P.append(Part('balls', 5, lambda P_: np.minimum.reduce([ln(sub(P_, c)) - .070 * R for c in tips]), lambda P_, n: (np.full(P_.shape[1], M['crown'], np.uint8), np.zeros(P_.shape[1], F), Z0(P_)), [(c, .07 * R) for c in tips], .95))
        # trunk
        if s.top == 'jacket':
            P.append(s.body(k, 'shirt', 6, 'shirt', (-.6, 0, .5, .9, 1.05), (.088, .086, .084, .062, .042), (.076, .072, .070, .052, .040), -.14, 1.04))
            lag = sm.setdefault('hem', Spring(70, 8)).go(k.hip, dt) - k.hip; lx, lz = float(dot(C[:, 0], lag)) / H, float(dot(C[:, 2], lag)) / H; W0 = getattr(s, 'open', 1.)
            fr = lambda u: ip(u, (-.4, 0, .6, .9, 1.1), (.058 * W0, .046 * W0, .038 * W0, .030, .026)); lo = lambda x, z: -.32 - getattr(s, 'corner', .13) * np.clip(z / .07, -.2, 1) * np.clip(1.2 - np.abs(np.abs(x) - .06) * 16, 0, 1)
            def tj(u, x, z, n, mt, fo, sb, l):
                w = fr(u); e = np.abs(x) - w; tr = ((e < .0125) & (z > -.004) | (u < l + .045)) & (mt == M['top']); fo = np.clip(1 - np.abs(u - .28 - .5 * (np.abs(x) - .03)) * 16, 0, 1) * (z > 0) * .75 + np.clip(np.cos(u * 26 + x * 40) - .55, 0, 1) * np.exp(-((u - .05) / .2) ** 2) * 1.2 * (np.abs(x) > .05); fo[tr] = 0; return np.where(tr, M['trim'], mt).astype(np.uint8), np.clip(fo, 0, 1), np.where(tr, 4, sb)
            P.append(s.body(k, 'jacket', 7, 'top', (-.5, -.1, .3, .7, .93, 1.08), (.146, .130, .114, .107, .077, .048), (.116, .102, .090, .087, .064, .046), lo, 1.06, fr, tj, lambda u, x, z: .010 * np.clip(-u, 0, 1) * np.cos(np.arctan2(x, z) * 5) - np.clip(-u, 0, .5) * (x * lx + z * lz) * 6, .15))
            hl = sm.setdefault('hood', Spring(120, 10)).go(k.nb, dt) - k.nb; hl = hl * min(1, .03 * H / (float(np.sqrt((hl * hl).sum())) + 1e-6)) if (hl * hl).sum() > (.03 * H) ** 2 else hl; Rq = k.Rc; pts = []; rs = []
            for a_ in np.linspace(-1, 1, 9): t_ = a_ * 2.62; b_ = 1 - abs(a_); pts.append(k.nb + Rq @ (V(np.sin(t_) * (.066 + .016 * b_), .008 + .030 * b_ - .055 * max(0, abs(a_) - .62) * 2.6, -np.cos(t_) * .064 - .026 * b_ + .008) * H) + hl * b_); rs.append((.019 + .036 * b_ ** .8) * H)
            nbk = k.nb + Rq @ (V(0, .02, 0) * H); upc = Rq[:, 1]
            def fo_(P_): return chain(P_, pts, rs, .02 * H)[0]
            def th(P_, n):
                q = loc(P_, nbk, Rq) / H; rr = np.sqrt(q[0] ** 2 + q[2] ** 2); nn = (n * np.stack([Rq[0, 0] * q[0] + Rq[0, 2] * q[2], Rq[1, 0] * q[0] + Rq[1, 2] * q[2], Rq[2, 0] * q[0] + Rq[2, 2] * q[2]])).sum(0) / (rr + 1e-6); up = dot(upc, n); phi = np.arctan2(up, nn); d, u = chain(P_, pts, rs, 0)
                inn = phi > 2.05; inn |= (phi < -2.4); tr = (phi > 1.72) & ~inn; fo = np.clip(np.cos(u * 3.3 + phi * 1.5) - .72, 0, 1) * 2.2 * (phi < 1.6) * (phi > -.4); fo = np.where(inn, .75, fo); return np.where(tr, M['trim'], M['top']).astype(np.uint8), np.clip(fo, 0, 1), np.where(tr, 4, np.where(inn, 1, 0))
            P.append(Part('hood', 8, fo_, th, [(p, r + .012 * H) for p, r in zip(pts, rs)] + [((p + q) / 2, max(r, r2) + .015 * H) for p, q, r, r2 in zip(pts, pts[1:], rs, rs[1:])], .85))
        elif s.top == 'sweater':
            def tw(u, x, z, n, mt, fo, sb, l):
                th = np.arctan2(x, z); rb = (u < l + .19) & (mt == M['top']); fo = np.where(rb, np.clip(-np.cos(th * 26) * 2 - 1.0, 0, 1) * .8, np.clip(np.cos(u * 17 + np.abs(x) * 34) - .72, 0, 1) * 2.4 * np.exp(-((u - .42) / .2) ** 2) * (np.abs(x) > .035)); return np.where(rb, M['rib'], mt).astype(np.uint8), np.clip(fo, 0, 1), np.where(rb, 4, sb)
            P.append(s.body(k, 'sweater', 7, 'top', (-.5, -.24, -.08, .02, .3, .7, .93, 1.08), (.100, .102, .108, .118, .114, .100, .070, .046), (.094, .096, .100, .110, .104, .090, .062, .046), -.17, 1.05, None, tw, None, .15))
            up = unit(hd - k.nb); P.append(s.cone_(k, 'polo', 8, 'rib', k.nb - k.Rc[:, 1] * .022 * H, k.nb + up * .040 * H, .070, .064, 1, 22))
        else:
            def tr_(u, x, z, n, mt, fo, sb, l): fo = np.clip(1 - np.abs(u - .55 - 1.6 * (np.abs(x) - .035)) * 11, 0, 1) * (z > 0) * (np.abs(x) > .02) * np.clip((.085 - np.abs(x)) * 60, 0, 1) * np.clip((n[2] * k.C[2, 2] + n[0] * k.C[0, 2]) * 3 - 1, 0, 1) * .8; return mt, fo, sb
            P.append(s.body(k, 'robe', 7, 'top', (-.6, 0, .35, .75, .94, 1.08), (.080, .090, .094, .096, .068, .042), (.070, .080, .080, .080, .058, .042), -.10, 1.05, None, tr_, None, .14))
            up = unit(.75 * k.Rc[:, 1] + .25 * unit(hd - k.nb)); P.append(s.cone_(k, 'collar', 8, 'top', k.nb - k.Rc[:, 1] * .018 * H, k.nb + up * .040 * H, .050, .056, 1))
        # arms
        for i, a in enumerate('lr'):
            S_, E, W = getattr(k, 'arm' + a); g = 10 + i; f1 = W - E; Lf = float(np.sqrt((f1 * f1).sum())); f1 = f1 / Lf; S2 = S_ + (E - S_) * .02
            if s.top == 'jacket':
                q = E + f1 * Lf * .34; P.append(s.tube(k, 'sleeve' + a, 7, 'top', [S2, E, q], [.055, .058, .056], .03, wr=.0028, free=.55, long=.5 + 2 * i)); P.append(s.cone_(k, 'cuff' + a, 7 + 50 + i, 'top', q - f1 * .020 * H, q + f1 * .026 * H, .061, .062, 1)); P.append(s.tube(k, 'arm' + a, g, 'skin', [E, W - f1 * .006 * H], [.030, .027], .01, bend=0))
            elif s.top == 'sweater':
                q = E + f1 * Lf * .70; P.append(s.tube(k, 'sleeve' + a, 7, 'top', [S2, E, q], [.052, .056, .056], .03, wr=.0025, free=.5)); P.append(s.cone_(k, 'cuff' + a, 7, 'rib', q - f1 * .008 * H, q + f1 * .042 * H, .047, .043, 0, 0)); P.append(s.tube(k, 'arm' + a, g, 'skin', [E + f1 * Lf * .7, W - f1 * .004 * H], [.027, .027], .01, bend=0))
            else:
                q = E + f1 * Lf * .93; dn = V(0, -1, 0); wide = getattr(s, 'sleevew', .060); P.append(s.tube(k, 'sleeve' + a, 7, 'top', [S2, E, q + f1 * .10 * H + dn * .014 * H], [.047, .050, wide], .03, cut=(q, f1), wr=.0022, free=.5)); P.append(s.tube(k, 'arm' + a, g, 'skin', [E, W - f1 * .004 * H], [.030, .027], .01, bend=0))
            P.append(s.hand(k, a, g))
        # legs
        if s.low == 'jeans':
            for i, a in enumerate('lr'):
                h, K, A = getattr(k, 'leg' + a); d = unit(A - K); Rf = getattr(k, 'Rf' + a); hemc = A - d * .004 * H; hx = unit(.75 * d - .25 * Rf[:, 1])
                def mt_(u, n, mt, fo, sb, P_, hemc=hemc, hx=hx): v = dot(hx, sub(P_, hemc)) / H; w = np.clip(np.cos(v * 210 + 2.5 * np.sin(np.arctan2(n[0], n[2]) + 1.3)) - .55, 0, 1) * 2.2 * np.exp(-((v + .035) / .034) ** 2) * np.clip(.5 + n[2], 0, 1); return mt, np.maximum(fo, w * .8), sb
                P.append(s.tube(k, 'leg' + a, 20, 'legs', [k.hip + k.Rp[:, 1] * .03 * H, h, K, A + d * .05 * H], [.076, .078, .060, .064], .03, cut=(hemc, hx), bend=2, wr=.0022, mats=mt_, long=1. + 2 * i))
                P.append(s.shoe(k, a, 22 + i))
        elif s.low == 'leggings':
            for i, a in enumerate('lr'):
                h, K, A = getattr(k, 'leg' + a); d = unit(A - K); P.append(s.tube(k, 'leg' + a, 20, 'legs', [k.hip, h, K, A - d * .035 * H], [.070, .062, .044, .034], .03, bend=2, crease=.5)); P.append(s.tube(k, 'sock' + a, 24 + i, 'sock', [A - d * .045 * H, A], [.034, .036], .01, bend=0)); P.append(s.shoe(k, a, 22 + i))
        else:
            for a, i in (('l', 0), ('r', 1)): P.append(s.bare(k, a, 22 + i))
            P.append(s.skirt(k, dt))
        for p in P: p.own = s
        return P + s.held(k)
    wind = (0, 0, 0); hold = None
    def held(s, k):
        """a candle in the hand: hold = (hand, how big the flame is)"""
        if not s.hold: return []
        a, fl = s.hold; H = k.H; W, Rr = getattr(k, 'arm' + a)[2], getattr(k, 'Rw' + a); up = unit(np.asarray(s.hold_up, F)) if hasattr(s, 'hold_up') else V(0, 1, 0); c = W + Rr @ (V(0, .052, .024) * H); s.candle = c + up * .142 * H; s.candle_up = up
        return [Part('candle', 60, lambda P: smax(cone(P, c - up * .05 * H, c + up * .14 * H, .025 * H, .027 * H)[0], dot(up, sub(P, c)) - (.128 * H + .006 * H * np.sin(9 * (P[0] - c[0]) / (.026 * H))), .006), lambda P, n: (np.full(P.shape[1], M['wax'], np.uint8), np.zeros(P.shape[1], F), Z0(P)), [(c + up * .035 * H, .12 * H)], .9)]
    def skirt(s, k, dt):
        H = k.H; C = k.C; wx = s.wind[0] * .012
        if s.seat:
            pts = {}; vf = {a: float(np.clip(-unit(getattr(k, 'leg' + a)[2] - getattr(k, 'leg' + a)[1])[1] * 1.15, 0, 1)) ** 2 for a in 'lr'}
            for a in 'lr': h, K, A = getattr(k, 'leg' + a); d = unit(A - K); g = unit(d + V(0, -.55, 0)); L = getattr(s, 'cloth', .125) * H * (.50 + .50 * float(np.clip(-d[1] * 1.1, 0, 1))); e = s.sim.setdefault('sk' + a, Spring(110, 9)).go(K + g * L, dt); g = unit(e - K); up = unit(K - h); lift = unit(np.cross(k.Rp[:, 0], up)); lift = lift if lift[1] > 0 or abs(up[1]) > .6 else -lift; pts[a] = (h + V(0, .01, 0) * H, K + V(0, .012, 0) * H, K + g * L, unit(g + V(0, -.5, 0)))
            def one(P, a):
                h, K, e, g = pts[a]; d, u = chain(P, (h, K, e + g * .06 * H), (.090 * H, .084 * H, .128 * H), .035 * H); return np.maximum(d, (dot(g, sub(P, e)) + .009 * H * vf[a] * np.sin((P[0] - K[0]) / H * 40 + 1)) * .9), u
            mid = unit(pts['l'][3] + pts['r'][3]); m0 = (pts['l'][1] + pts['r'][1]) / 2; m1 = (pts['l'][2] + pts['r'][2]) / 2; Z = C[:, 2]; ms = m0 + V(0, -.045, 0) * H; me = m1 + V(0, .035, 0) * H
            def fd(P):      # hanging folds, running down from the knees
                q = sub(P, m0); y = dot(mid, q) / H; x = dot(C[:, 0], q) / H; w = np.clip(y / .12 + .5, 0, 1.3); ph = x * 46 / (1 + .5 * w) + .9 * np.sin(x * 9 + 2); return w, np.abs(np.sin(ph)), ph
            def f(P):
                a, _ = one(P, 'l'); b, _ = one(P, 'r'); d = smin(smin(a, b, .065 * H), np.maximum(chain(P, (k.hip, ms, me), (.09 * H, .075 * H, .10 * H), .03 * H)[0], dot(mid, sub(P, me)) * .9), .07 * H); seat = ell(loc(P, k.hip - V(0, .012, 0) * H, C) / H, (.135, .085, .115)) * H; d = smin(d, seat, .05 * H); w, cr, _ = fd(P); return d + .015 * H * w * (.5 - cr) * np.where(a < b, vf['l'], vf['r'])
            def tx(P, n):
                a, u = one(P, 'l'); b, v = one(P, 'r'); L_ = a < b; g = np.where(L_[None], pts['l'][3][:, None], pts['r'][3][:, None]); e = np.where(L_[None], pts['l'][2][:, None], pts['r'][2][:, None]); o = ((P - e) * g).sum(0); inn = (o > -.010 * H) & ((n * g).sum(0) > .55); w, cr, ph = fd(P)
                fo = np.clip((w * .42 - cr) * 6, 0, 1) * np.clip(w * 1.6, 0, 1) * .95 * np.where(L_, vf['l'], vf['r']); q = sub(P, m0); x = dot(C[:, 0], q) / H; fo = np.maximum(fo, np.clip(1 - np.abs(x) * 34, 0, 1) * np.clip(dot(mid, q) / H * 5 + .9, 0, 1) * .8); return np.where(inn, M['inside'], M['top']).astype(np.uint8), np.where(inn, 0, fo).astype(F), np.where(inn, 1, 0)
            bd = []
            for a in 'lr':
                h, K, e, g = pts[a]
                for p, q, r0, r1 in ((h, K, .10, .10), (K, e, .10, .15)):
                    for t in (0, .33, .67, 1): bd.append((p + (q - p) * t, (r0 + (r1 - r0) * t + .03) * H))
            for t in (.2, .6, 1): bd.append((m0 + (m1 - m0) * t, .13 * H))
            bd.append((k.hip, .15 * H)); return Part('skirt', 7, f, tx, bd, .6)
        W0 = k.hip + k.Rp[:, 1] * .07 * H; g0 = k.O + C @ (np.asarray(getattr(s, 'hem', (0, 0, -.055)), F) * H); g0[1] = k.O[1]; g = s.sim.setdefault('hemg', Spring(38, 5.2)).go(g0 + V(wx, 0, 0), dt); g[1] = k.O[1]; yh = k.O[1] + .010 * H; X, Z = C[:, 0], C[:, 2]; n_ = 9; fz = s.t
        def co(P):
            u = np.clip((W0[1] - P[1]) / (W0[1] - g[1]), 0, 1.02); v = u ** 1.15; q = [P[0] - (W0[0] + (g[0] - W0[0]) * v), P[2] - (W0[2] + (g[2] - W0[2]) * v)]; x = (X[0] * q[0] + X[2] * q[1]) / H; z = (Z[0] * q[0] + Z[2] * q[1]) / H; return u, x, z, ip(u, (0, .25, 1), (.094, .100, .150)), ip(u, (0, .25, 1), (.084, .095, .158))
        def fold(u, x, z, a, b): th = np.arctan2(x / a, z / b); ph = th * n_ / 2 + .55 * np.sin(2 * th + 1) + .20 * np.sin(fz * 1.7 + th * 3) * u + .7 * u; return th, np.abs(np.sin(ph)), ph
        def f(P):
            u, x, z, a, b = co(P); th, cr, ph = fold(u, x, z, a, b); d = (np.sqrt((x / a) ** 2 + (z / b) ** 2 + 1e-9) - 1 - .080 * u ** 1.3 * (cr - .62)) * np.minimum(a, b); d = smax(d, (P[1] - W0[1]) / H - .02, .03); return np.maximum(d, (yh + .006 * H * np.sin(th * 5 + fz) - P[1]) / H) * H
        def tx(P, n): u, x, z, a, b = co(P); th, cr, ph = fold(u, x, z, a, b); w = .02 + .40 * u ** 1.5; fo = np.clip((w - cr) * 9, 0, 1) * np.clip(u * 5 - .4, 0, 1) * (np.sin(ph * 2) < .25); return np.full(len(u), M['top'], np.uint8), fo.astype(F), Z0(P)
        bd = [(W0 + (g - W0) * t, (.115 + .085 * t) * H) for t in (0, .15, .3, .45, .6, .75, .9, 1)]; return Part('skirt', 7, f, tx, bd, .65)
