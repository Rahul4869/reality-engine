"""Joints: key poses in the body's own axes (x = its left, y up, z forward; lengths in body heights), eased between, hands and feet reached by two-bone arms and legs."""
import numpy as np
from solid import V, F, unit
R_ = np.pi / 180
def Ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], F)
def Rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], F)
def Rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], F)
def rot(p, y=0, r=0): return Ry(y * R_) @ Rx(p * R_) @ Rz(r * R_)
def ease(k, u):
    u = min(1., max(0., u))
    if k == 'in': return u ** 2.6
    if k == 'out': return 1 - (1 - u) ** 2.6
    if k == 'over': s = 1.9; v = u - 1; return v * v * ((s + 1) * v + s) + 1
    if k == 'ring': return 1 - np.exp(-5.5 * u) * np.cos(11 * u) * (1 - u)
    if k == 'lin': return u
    return u * u * u * (u * (u * 6 - 15) + 10)
BASE = dict(root=(0, 0, 0), hip=(0, .43, 0), pel=(0, 0, 0), che=(0, 0, 0), look=(0, 0, 0), neck=(0, 0, 0), hl=('c', (.16, .40, .02)), hr=('c', (-.16, .40, .02)), el=(.35, -.2, -1), er=(-.35, -.2, -1),
    dl=('c', (0, -1, .1), (-1, 0, 0)), dr=('c', (0, -1, .1), (1, 0, 0)), gl=(.25, .1, .3), gr=(.25, .1, .3), fl=(.06, .055, 0), fr=(-.06, .055, 0), tl=(0, 8), tr=(0, -8), kl=(.15, 0, 1), kr=(-.15, 0, 1))
LAG = dict(look=-.04, neck=-.03, che=0, pel=-.02, hip=-.02, root=0)      # the head leads, the hands come last: overlapping action for every deed
def lp(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))
class Track:
    """keys: [(second, {changes}, ease)]; each key keeps what the one before it had"""
    def __init__(s, keys, lag=None):
        s.K = []; cur = dict(BASE); s.lag = {**LAG, **{k: .03 for k in BASE if k[0] in 'hdg' and k not in LAG}, **(lag or {})}
        for t, d, *e in keys: cur = {**cur, **d}; s.K.append((t, cur, e[0] if e else 'io'))
    def at(s, k, t):
        t = t - s.lag.get(k, 0); K = s.K
        if t <= K[0][0]: return K[0][1][k], K[0][1][k], 0.
        for (t0, a, _), (t1, b, e) in zip(K, K[1:]):
            if t < t1: return a[k], b[k], ease(e, (t - t0) / (t1 - t0))
        return K[-1][1][k], K[-1][1][k], 0.
    def pose(s, t, more=None):
        P = {}
        for k in BASE:
            a, b, u = s.at(k, t); P[k] = (a, b, u) if k in ('hl', 'hr', 'dl', 'dr') else lp(a, b, u)
        if more: more(P, t)
        return P
def bone2(a, b, l1, l2, hint, stretch=1.12):
    """shoulder a, wrist b -> elbow, wrist"""
    d = b - a; L = float(np.sqrt((d * d).sum())) + 1e-6; m = (l1 + l2)
    if L > m * .999:
        k = min(stretch, L / (m * .999)); l1, l2 = l1 * k, l2 * k; b = a + d * min(1, (l1 + l2) * .999 / L); d = b - a; L = float(np.sqrt((d * d).sum()))
    L = max(L, abs(l1 - l2) + 1e-3); u = d / L; x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = np.sqrt(max(0, l1 * l1 - x * x)); w = np.asarray(hint, F); w = w - u * (w * u).sum(); return np.asarray(a + u * x + unit(w) * h, F), np.asarray(b, F)
class Dims:
    def __init__(s, H=1., head=.135, torso=(.13, .155), sh=.080, arm=(.145, .145), leg=(.20, .185), hipw=.045, neck=.045): s.__dict__.update(H=H, head=head, torso=torso, sh=sh, arm=arm, leg=leg, hipw=hipw, neck=neck); s.hy = (leg[0] + leg[1] + .05) / .43
class Skel:
    def __init__(s, D, P):
        H = D.H; s.D, s.H = D, H; x, z, yaw = P['root'][:3]; lift = P['root'][3] if len(P['root']) > 3 else 0; C = Ry(yaw * R_); s.C = C; O = V(x, lift, z); s.O = O
        c = lambda v: O + C @ (np.asarray(v, F) * H); s.c = c
        s.Rp = C @ rot(*P['pel']); s.Rc = C @ rot(*P['che']); s.hip = c((P['hip'][0], P['hip'][1] * (1 if len(P['hip']) > 3 else D.hy), P['hip'][2])); s.p1 = s.hip + s.Rp[:, 1] * D.torso[0] * H; s.nb = s.p1 + s.Rc[:, 1] * D.torso[1] * H
        y, p, r = P['look']; s.Rh = rot(p, y, r); s.R = D.head * H
        s.hd = s.nb + unit(.62 * s.Rc[:, 1] + .38 * s.Rh[:, 1]) * (D.neck * H + s.R * .93) + C @ (np.asarray(P['neck'], F) * H)
        fr = dict(c=(O, C), s=(s.nb, s.Rc), h=(s.hd, s.Rh), w=(V(0, 0, 0), np.eye(3, dtype=F)))
        def pt(e): o, R = fr[e[0]]; q = np.asarray(e[1], F); return q if e[0] == 'w' else o + R @ (q * H)
        def vec(e, i): return fr[e[0]][1] @ unit(e[i])
        for a, sg in (('l', 1), ('r', -1)):
            S = s.nb - s.Rc[:, 1] * .042 * H + s.Rc[:, 0] * sg * D.sh * H; e0, e1, u = P['h' + a]; W = pt(e0) * (1 - u) + pt(e1) * u; E, W = bone2(S, W, D.arm[0] * H, D.arm[1] * H, C @ np.asarray(P['e' + a], F))
            d0, d1, u = P['d' + a]; f = unit(vec(d0, 1) * (1 - u) + vec(d1, 1) * u); n = vec(d0, 2) * (1 - u) + vec(d1, 2) * u; n = unit(n - f * (n * f).sum()); setattr(s, 'arm' + a, (S, E, W)); setattr(s, 'Rw' + a, np.stack([np.cross(f, n), f, n], 1).astype(F)); setattr(s, 'grip' + a, P['g' + a])
            h = s.hip + s.Rp[:, 0] * sg * D.hipw * H - s.Rp[:, 1] * .01 * H; A = c(P['f' + a]); K, A = bone2(h, A, D.leg[0] * H, D.leg[1] * H, C @ np.asarray(P['k' + a], F), 1.06); setattr(s, 'leg' + a, (h, K, A)); q = P['t' + a]; setattr(s, 'Rf' + a, C @ Ry(q[1] * R_) @ Rx(q[0] * R_))
class Spring:
    """a point on a spring that follows a goal late and swings past it"""
    def __init__(s, k=90., c=9.): s.k, s.c, s.x, s.v = k, c, None, None
    def go(s, goal, dt):
        goal = np.asarray(goal, F)
        if s.x is None: s.x, s.v = goal.copy(), goal * 0
        for _ in range(4): s.v = s.v + ((goal - s.x) * s.k - s.v * s.c) * dt / 4; s.x = s.x + s.v * dt / 4
        return np.asarray(s.x, F)
class Rope:
    """a braid: beads on a string, with weight, wind and the head's own swing"""
    def __init__(s, n, step): s.n, s.step, s.p, s.t = n, step, None, 0.
    def go(s, root, way, dt, g=(0, -3.2, 0), wind=(0, 0, 0), ball=None, stiff=.10):
        if s.p is None: s.p = np.stack([root + unit(way) * s.step * i for i in range(s.n)]).astype(F); s.q = s.p.copy()
        s.t += dt; w_ = np.asarray(wind, F); gust = 1 + .5 * np.sin(s.t * 3.1 + root[0] * 9) + .25 * np.sin(s.t * 7.3); wind = w_ * gust + np.array((0, .55 * np.sqrt((w_ * w_).sum()) * np.sin(s.t * 5.2 + w_[1]), 0), F)      # wind comes in gusts
        for _ in range(3):
            h = dt / 3; v = (s.p - s.q) * .94; s.q = s.p.copy(); s.p = s.p + v + (np.asarray(g, F) + np.asarray(wind, F)) * h * h * 3
            for _ in range(4):
                s.p[0] = root; s.p[1] += (root + unit(way) * s.step - s.p[1]) * (.5 + stiff)
                for i in range(1, s.n):
                    d = s.p[i] - s.p[i - 1]; L = np.sqrt((d * d).sum()) + 1e-6; m = d * (1 - s.step / L); w = 0 if i == 1 else .5; s.p[i - 1] += m * w; s.p[i] -= m * (1 - w)
                if ball is not None:
                    d = s.p[1:] - ball[0]; L = np.sqrt((d * d).sum(1)) + 1e-6; k = np.maximum(ball[1] / L, 1); s.p[1:] = ball[0] + d * k[:, None]
        return s.p
