"""A LOUD FRONT THAT ONE SEES: rows of teeth of pressed air that come at us and grow, the water torn open under them. See docs/CURRENT/SYSTEM.md."""
# drops {box, n, stop, late, one, size, seed} stand below; called by whatifs/skyfx.py like the others: roar {path [[x, y, size], ...] from far to near, go / tail [[second, share], ...], trench (0..1: so far along the way the water is open), horizon, spray, lean, rows, roofs [[x, y], ...], tiles, seed}
import math
import cv2, numpy as np
from whatifs.skyfx import F, INK, col, glow, lay, look, noise, shaped, sm, xy
from whatifs.skyfx2 import puffs
from whatifs.skyfx4 import along
SNOW, ICE, DEEP = col(255, 253, 248), col(226, 198, 160), col(74, 46, 16)


def fang(b0, b1, tip, n=9):
    """One tooth: from its left foot up a hollow curve to the tip, and down a hollow curve to its right foot."""
    u = np.linspace(0, 1, n)[:, None]; b0, b1, tip = np.array(b0), np.array(b1), np.array(tip); m = (b0 + b1) / 2; q = lambda a, b: (1 - u) ** 2 * a + 2 * u * (1 - u) * (a * .30 + m * .34 + tip * .36) + u * u * b; return q(b0, tip), q(tip, b1), m


def stroke(P, thick):
    """A line that swells and runs out thin at both ends."""
    P = np.array(P); d = np.gradient(P, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(*d.T)[:, None] + 1e-9); k = np.interp(np.linspace(0, 1, len(P)), [0, .10, .45, 1], [.10, .45, 1, .05])[:, None] * thick; return np.r_[P + n * k, (P - n * k)[::-1]]


def row(c, z, v, lean, seed, t, near):
    """One row of teeth that stands across the way: [(lit side, dark side, ink line)], and its whole outline."""
    g = np.random.RandomState(seed); m = 7 + seed % 3; up = np.array([v[0] * lean, v[1] * lean - (1 - lean)]); up /= np.hypot(*up) + 1e-9; a = np.array([1.0, .30 * v[1] * v[0]]); a = a if abs(v[1]) < .97 else np.array([1.0, 0.0]); x = np.linspace(-1, 1, m + 1) + np.r_[0, (g.rand(m - 1) - .5) * .7 / m, 0]; beat = np.random.RandomState(int(t * 14) * 97 + seed).rand(m); foot = lambda q: c + a * q * z * 1.25 - up * z * (.30 * q * q); T, out = [], []; side = 1 if v[0] < -.05 else -1 if v[0] > .05 else 0
    for i in range(m):
        q = (x[i] + x[i + 1]) / 2; h = z * (1.12 - .62 * abs(q) ** 1.4) * (.55 + .60 * g.rand()) * (.90 + .20 * beat[i]); tip = foot(q) + up * h + a * z * (.30 * q + .10 * (g.rand() - .5)) - np.array([.16 * h * side, 0]); L, R, mid = fang(foot(x[i] - .05), foot(x[i + 1] + .05), tip); first = side > 0 or side == 0 and q < 0
        T.append((np.r_[L, [mid]] if first else np.r_[R, [mid]], np.r_[[mid], R] if first else np.r_[[mid], L], stroke((L if first else R[::-1])[2:][::-1], z * .0125 * near))); out += [*L, *R]
    B = np.array([foot(q) for q in np.linspace(-1.1, 1.1, 12)]); return T, np.r_[out, B[::-1]], B


def torn(im, C, Z, s1, upto, q, t, X, Y):
    """The water torn open along the way: a dark bed between two white walls, foam on their edges; it lies on the water, so it is wide near us and narrow far away."""
    h, w = im.shape[:2]; hw = h / w; n = min(int(s1 * (len(C) - 1)), int(upto * (len(C) - 1))); y, x, z = C[:n + 1, 1], C[:n + 1, 0], Z[:n + 1]
    if n < 8: return im
    keep = np.r_[True, np.diff(np.maximum.accumulate(y)) > 1e-6]; y, x, z = y[keep], x[keep], z[keep]; H = q.get("horizon", .3) * hw
    if len(y) < 4: return im
    r = Y[:, 0]; bow = np.clip((r - y[-1]) / (.62 * z[-1]), 0, 1); cx, W = np.interp(r, y, x).astype(F)[:, None], (np.interp(r, y, z) * 1.42 * np.sqrt(1 - bow ** 2) + 1e-4).astype(F)[:, None]; far = sm((Y - max(H, y[0])) / (.35 * z[0] + .002)) * (bow[:, None] < 1); d = np.abs(X - cx) / W; dep = (.16 / (np.interp(r, y, z) * 1.42 + .01) - bow * .30).astype(F)[:, None] + .10 * (X - cx) / z[-1]; s = np.sign(X - cx); n1 = look(noise(171, 2.0), dep * .55 + t * 1.3, d * s * .22 + .5); n2 = look(noise(172, 1.7), dep * 1.1 + t * .9, d * s * .5 + .3)
    px = 1.5 / (W * w); on = lambda a, soft=1.0: sm((a - d) / (px * soft) + .5) * far; floor, wall, crest = on(.66 + .10 * n1), on(.98 + .16 * n2), on(1.10 + .50 * n1 * n2)
    im = lay(im, cv2.dilate(crest.astype(F), np.ones((3, 3))) * .55, INK); im = lay(im, crest * (.55 + .45 * sm((n2 - .25) / .1)), SNOW); im = lay(im, wall, ICE); im = lay(im, wall * sm((n1 - .52) / .05), SNOW); im = lay(im, wall * sm((.24 - n2) / .05) * .8, col(168, 122, 70)); im = lay(im, floor, DEEP); im = lay(im, floor * sm((n1 - .70) / .05) * .8, col(132, 92, 44)); return lay(im, floor * sm((n2 - .86) / .04), ICE)


def flown(im, q, t, front, vx):
    """What it tears off the roofs: each piece leaves its own roof when the front has come so far, and spins away with it."""
    h, w = im.shape[:2]; hw = h / w; R = np.array(q["roofs"], float) * [1, hw]; g = np.random.RandomState(19); lit, dk = [], []; s = np.r_[0, np.cumsum(np.hypot(*np.diff(R, axis=0).T))]
    for i in range(q["tiles"]):
        u = g.rand() * s[-1]; x, y = np.interp(u, s, R[:, 0]), np.interp(u, s, R[:, 1]); k = g.rand(5); born = front(x) + .12 * k[0]; a = t - born
        if not 0 < a < 1.3: continue
        v = (.35 + .55 * k[1]) * vx; X, Y = x + v * a * (1 + .5 * a), y - (.16 + .22 * k[2]) * a + .34 * a * a; z = q.get("tile", .6) * (.004 + .007 * k[3]) * (1 + 1.6 * a); r = 6.283 * k[4] + a * (7 + 9 * k[1]); c = .25 + .75 * abs(math.cos(1.7 * r)); P = lambda e: [((X + (px * math.cos(r) - py * math.sin(r)) * z * e) * w, (Y + (px * math.sin(r) + py * math.cos(r)) * z * e) * w) for px, py in ((-1, -.62 * c), (1, -.62 * c), (1, .62 * c), (-1, .62 * c))]; dk.append(P(1.28)); lit.append(P(1))
    if not lit: return im
    im = lay(im, shaped(w, h, dk), INK); im = lay(im, shaped(w, h, lit[::2]), col(66, 84, 178)); return lay(im, shaped(w, h, lit[1::2]), col(48, 58, 128))


def roar(im, q, t):
    """A front, not a thing: teeth of pressed air in rows across its way, small and far behind, large and near in front; what lies behind them shivers, only their leading edges have ink, and their feet dissolve."""
    key = lambda k, v: float(np.interp(t, *zip(*q[k]))) if q.get(k) else v; b, a = key("go", 1), key("tail", 0)
    if b <= .01 or a >= 1: return im
    if q.get("leave") and b >= 1 and not q.get("tail"): a = min(1.0, max(0.0, t - min(k[0] for k in q["go"] if k[1] >= 1) - q["leave"]) / .22)
    h, w = im.shape[:2]; hw = h / w; C, Z, D, long = along(q["path"], hw); N = len(C); S = np.linspace(0, long, N); X, Y = xy(im); seed = q.get("seed", 5); cum = np.r_[0, np.cumsum(np.diff(S) / (.42 * (Z[1:] + Z[:-1]) / 2))]; c0, c1 = np.interp([a * long, b * long], S, cum); im = im.astype(F); fade = 1 - a
    if q.get("trench", 0): old = im; im = torn(im, C, Z, b, q["trench"], q, t, X, Y); im = im if a == 0 else old + (im - old) * fade
    if q.get("spray", 1):
        G = np.linspace(.12, 1, 8); T0 = q.get("go", [[0, 1], [1, 1]])
        for i, s in enumerate(G):
            j = int(s * (N - 1)); born = float(np.interp(s, [k[1] for k in T0], [k[0] for k in T0])); z = (t - born) * 1.1
            if b > s and 0 < z < 1.6 and s <= max(q.get("trench", 1), .01): im = puffs(im, {"at": [C[j, 0], C[j, 1] / hw], "h": min(2.2, Z[j] * q.get("dust", 3.4)), "free": Z[j] * 1.5, "seed": seed + i}, z, [col(210, 178, 140), col(240, 222, 200), col(255, 252, 246)], True, X, Y)
    if q.get("spray", 1): im = column(im, q, C, Z, D, b, t, X, Y)
    ks = [k for k in range(q.get("rows", 9), -1, -1) if c1 - k > c0]; R = []
    for k in ks:
        s = np.interp(c1 - k, cum, S); i = s / long * (N - 1); c = np.array([np.interp(i, range(N), C[:, 0]), np.interp(i, range(N), C[:, 1])]); z = float(np.interp(i, range(N), Z)) * (1 if k else 1.08); R.append((k, z, *row(c, z, D[int(i)], q.get("lean", .30), seed + 13 * k, t, 1.0)))
    if not R: return im
    whole = shaped(w, h, [np.array(o) * w for _k, _z, _T, o, _B in R]); n = look(noise(173, 1.8), X * 2.2, Y * 2.2 - .5 * t); n2 = look(noise(174, 1.6), X * 1.1 + .9 * t, Y * 5.5 + .2 * t); soft = cv2.GaussianBlur(whole, (0, 0), .006 * w); m = .0062 * soft; im = cv2.remap(im, ((X + m * np.sin(70 * t + 34 * n)) * w - .5).astype(F), ((Y + m * np.cos(61 * t + 38 * n)) * w - .5).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    for k, z, T, o, B in R:
        air = (1 - .55 * k / max(1, q.get("rows", 9))) * fade; body, lit, dark, ink = (shaped(w, h, [np.array(p) * w for p in P]) for P in ([o], [x[0] for x in T], [x[1] for x in T], [x[2] for x in T])); u = (np.interp(X[0], B[:, 0], B[:, 1]).astype(F)[None] - Y) / z; up = sm(u / .95 + .32 * (n - .5) - .02); tear = sm((.8 * n + 1.5 * u - .50) / .10); thinned = sm((.9 * n + .55 * n2 + .55 * u - .62) / .06)
        im = lay(im, body * .30 * air * sm(1.6 * u + .5 * n - .30), col(236, 214, 184)); im = lay(im, dark * tear * thinned * (.35 + .5 * up) * air, ICE); im = lay(im, lit * tear * (.55 + .45 * up) * air, SNOW); im = lay(im, ink * tear * air, INK)
    return glow(im, whole * fade, col(255, 236, 214), .012, .22) if not q.get("roofs") else flown(glow(im, whole * fade, col(255, 236, 214), .012, .22), q, t, lambda x: when_at(q, C, x), -1 if D[:, 0].mean() < 0 else 1)


def column(im, q, C, Z, D, b, t, X, Y):
    """Where the way stands on end the water follows the front up: a torn pillar, dark at its heart, that starts a little later and falls apart from above."""
    up = np.flatnonzero(D[:, 1] < -.75)
    if len(up) < 9: return im
    K = q.get("go", [[0, 0], [0, 1]]); s = up / (len(C) - 1); born = np.interp(s, [k[1] for k in K], [k[0] for k in K]) + .05 + .10 * (s - s[0]) / (s[-1] - s[0] + 1e-9); on = up[(born < t) & (s <= b)]
    if len(on) < 4: return im
    h, w = im.shape[:2]; y = C[on, 1][::-1]; top = y[0]; r = Y[:, 0]; c, z = np.interp(r, y, C[on, 0][::-1]).astype(F)[:, None], np.interp(r, y, Z[on][::-1]).astype(F)[:, None]; age = t - born[0]; n1, n2 = look(noise(175, 1.9), X * 2.6, Y * 1.3 + 1.5 * t), look(noise(176, 1.6), X * 5.5, Y * 1.9 + 2.1 * t); foot = np.clip((Y - y[-1]) / (.5 * z) + 1, 0, 1); d = np.abs(X - c - .25 * z * (n1 - .5)) / (z * (.50 + .55 * foot ** 3)); hold = sm((Y - top) / (.8 * z) + .9 * n1 - .15) * (Y < y[-1] + .12 * z) * sm(1.9 * n2 + 2.4 - 2.6 * age)
    on = lambda a, e=.03: sm((a - d) / e + .5) * hold; whole = on(.80 + .45 * n2); im = lay(im, cv2.dilate(whole.astype(F), np.ones((3, 3))) * .6, INK); im = lay(im, whole, ICE); im = lay(im, on(.62 + .5 * n1) * sm((n2 - .42) / .05), SNOW); return lay(im, on(.30 + .35 * n1) * sm((.62 - n2) / .05), col(150, 104, 52))


def when_at(q, C, x):
    """The second at which the front has come to the height of x."""
    s = int(np.argmin(np.abs(C[:, 0] - x))) / (len(C) - 1); K = q.get("go", [[0, 0]]); return float(np.interp(s, [k[1] for k in K], [k[0] for k in K]))


def drops(im, q, t):
    """Water in the air: long drops that fall until stop, then round ones that hang where they are; at late a single one lets go."""
    h, w = im.shape[:2]; x0, y0, x1, y1 = q.get("box", [0, 0, 1, 1]); stop = q.get("stop", 1e9); big, lit = [], []; K = np.random.RandomState(q.get("seed", 1)).rand(q.get("n", 40), 6); own = int(np.argmax(K[:, 2] - 2 * np.abs((K[:, 1] + (.55 + .9 * K[:, 2] ** 3) * min(stop, 99) / (y1 - y0)) % 1 - .35))); one = int(q.get("one", own))
    for i in range(q.get("n", 40)):
        k = K[i]; near = k[2] ** 3; v = .55 + .9 * near; H = y1 - y0; y = y0 + (k[1] * H + v * min(t, stop)) % H; x = x0 + (x1 - x0) * k[0]; s = q.get("size", 1) * (.0016 + .0052 * near) * w; still = sm((t - stop) / .10) if t > stop else 0.0; late = t - q.get("late", 1e9)
        if i == one and late > 0: y += .5 * 2.2 * late * late; still = max(0.0, 1 - 4 * late)
        long = 1 + 2.6 * (1 - float(still)); cx, cy = x * w, y * h; a = np.linspace(0, 2 * np.pi, 13)[:-1]; P = np.stack([np.sin(a) * s * np.where(np.cos(a) > 0, 1 - .75 * (long > 1.2) * np.cos(a), 1), -np.cos(a) * s * np.where(np.cos(a) > 0, long, 1)], 1) + (cx, cy)
        if -.1 < y < 1.1: big.append(P); lit.append((P - (cx, cy)) * .42 + (cx - .25 * s, cy - .20 * s))
    if not big: return im
    m = shaped(w, h, big); im = lay(im.astype(F), cv2.dilate(m, np.ones((3, 3))) * .7, INK); return lay(lay(im, m, col(*q.get("col", [214, 176, 120]))), shaped(w, h, lit), SNOW)


PIECES5 = {f.__name__: f for f in (roar, drops)}
