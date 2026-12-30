"""PIECES AT THE SCALE OF THE SKY, drawn by code: each has its second, its length and its strength, and lies over any picture. See docs/CURRENT/SYSTEM.md."""
# usage: python -m whatifs.skyfx PLAN.json OUT_FOLDER [from to | n,n,n]      plan: w h fps secs, base (a colour or a picture), do [{piece, t0, ...}] from the back to the front
# more in whatifs/skyfx2.py: wave (stop) knee swords snow (burst) mouth, and in whatifs/skyfx3.py: ripple (back) jag sea fist (heard) veil slash, and in whatifs/skyfx4.py: tremble saw seam ranks, and in whatifs/skyfx5.py: roar
# whole pictures: sky (clouds; ring {at t0 far} opens them) stars (die {t0 t1}) giant earth (ring) meteor city | over any picture: ground man bolts embers lines hit sun
# places are shares of the picture; colours are blue, green, red
import json, math, os, sys
import cv2, numpy as np
INK = np.array([24, 14, 12], np.float32); F = np.float32


def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def out3(x): return 1 - (1 - min(1, max(0, x))) ** 3
def mix(a, b, k): return a + (b - a) * k
def col(*c): return np.array(c, F)


_N = {}
def noise(seed=1, beta=2.1, n=1024):
    """A cloudlike field that repeats without a seam, 0..1."""
    if (seed, beta) not in _N:
        g = np.random.RandomState(seed); f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(n)[None, :] ** 2; f[0, 0] = 1; a = np.fft.ifft2(np.fft.fft2(g.randn(n, n)) * f ** (-beta / 2) * (f > (2.5 / n) ** 2)).real; r = np.argsort(np.argsort(a.ravel())).reshape(n, n) / (n * n); _N[seed, beta] = r.astype(F)
    return _N[seed, beta]


def look(a, u, v):
    """The field a at the places u, v; it repeats."""
    n = a.shape[0]; u, v = ((q - np.floor(q)) * n for q in (np.asarray(u, F), np.asarray(v, F))); return cv2.remap(a, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def box(m, over=0):
    """The part of the picture in which something of the mask m lies, as two slices; none = nothing at all."""
    r, c = np.flatnonzero(m.max(1) > over), np.flatnonzero(m.max(0) > over); return (slice(r[0], r[-1] + 1), slice(c[0], c[-1] + 1)) if len(r) else None
def xy(im): h, w = im.shape[:2]; return np.meshgrid((np.arange(w, dtype=F) + .5) / w, (np.arange(h, dtype=F) + .5) / w)      # both in widths of the picture


def glow(im, m, c, r, k=1.0):
    """Light that spreads: m = where it is bright (0..1), r = how far, in widths."""
    h, w = im.shape[:2]; d = 4 if r * w < 32 else 16; s = cv2.resize(m, (w // d, h // d), interpolation=cv2.INTER_AREA); s = cv2.GaussianBlur(s, (0, 0), max(.6, r * w / d)); return im + (cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR) * k)[..., None] * c


def lay(im, m, c):
    """A colour or a picture c over im where the mask m is; only that part is worked on."""
    b = box(m)
    if b is None: return im
    if (b[0].stop - b[0].start) * (b[1].stop - b[1].start) > .7 * m.size: m = m[..., None]; return im * (1 - m) + c * m
    k = m[b][..., None]; q = im[b]; out = im.copy(); out[b] = q * (1 - k) + (c[b] if np.ndim(c) == 3 else c) * k; return out


def puff(im, x, y, r, a, dark, lit, lx, ly):
    """One soft round cloud (x, y, r in pixels), thickest in its middle and fading at its rim, bright on the side toward the light at (lx, ly); laid into im (float32)."""
    h, w = im.shape[:2]
    x0, x1, y0, y1 = max(0, int(x - r)), min(w, int(x + r) + 1), max(0, int(y - r)), min(h, int(y + r) + 1)
    if r < 1 or a <= 0 or x1 <= x0 or y1 <= y0: return
    X = np.arange(x0, x1, dtype=F)[None, :] - x; Y = np.arange(y0, y1, dtype=F)[:, None] - y
    m = (sm((1 - np.sqrt(X * X + Y * Y) / r) / .5) * a)[..., None]
    n = math.hypot(lx - x, ly - y) or 1.0
    ux, uy = (lx - x) / n * .5 * r, (ly - y) / n * .5 * r - .25 * r
    s = sm(1.15 - np.hypot(X - ux, Y - uy) / (1.15 * r))[..., None]      # a round body: brightest on the shoulder that faces the light
    part = im[y0:y1, x0:x1]
    part += ((dark + (lit - dark) * s) - part) * m


def shaped(w, h, parts, K=2):
    """A mask out of polygons and discs whose places are in pixels; drawn larger and made small, so its edge is clean."""
    m = np.zeros((h * K, w * K), np.uint8)
    for p in parts: cv2.fillPoly(m, [np.round(np.array(p) * K).astype(np.int32)], 255) if not isinstance(p, tuple) else cv2.ellipse(m, (int(p[0] * K), int(p[1] * K)), (max(1, int(p[2] * K)), max(1, int(p[3] * K))), p[4] if len(p) > 4 else 0, 0, 360, 255, -1)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(F) / 255


def sky(im, q, t):
    """A ceiling of clouds in three flat tones, seen up to the horizon. ring: the clouds are pushed away from one place, what was there stands in the wall of the ring."""
    h, w = im.shape[:2]; X, Y = xy(im); H = q.get("horizon", .8) * h / w; up = (H - Y) * (.46 / H if H > .46 and not q.get("ring") else 1); d = 1 / np.maximum(up, .004); kx, kz = (X - .5) * d * .55, d * .5; n = noise(3, 2.7); fine = noise(8, 2.3); drift = q.get("wind", .012) * t; T = q.get("tones", [[92, 46, 18], [150, 92, 44], [214, 176, 120]]); c = [col(*x) for x in T]
    r = q.get("ring"); back = q.get("back", [[60, 22, 8], [190, 120, 40]]); clear = mix(col(*back[1]), col(*back[0]), sm(up / .42)[..., None]); wall = np.zeros_like(X); gone = np.zeros_like(X); R = 0
    if r:
        z0 = .5 / max(.02, H - r["at"][1] * h / w); x0 = (r["at"][0] - .5) * z0 * 1.1; u = max(0, t - r["t0"]); R = r.get("far", 5) * (1 - (1 - min(1, u / r.get("dur", 1.5))) ** 1.7) * (1 if u > 0 else 0); ax, az = kx - x0, kz - z0; rr = np.hypot(ax, az) + 1e-4
        if R > 0: k = np.sqrt(np.maximum(rr ** 2 - R ** 2, 0)) / rr; gone = sm((R - rr) / (.03 + .02 * rr) + .5); wall = np.exp(-np.maximum(rr - R, 0) / (.16 + .16 * R)) * (1 - gone); kx, kz = x0 + ax * k, z0 + az * k
    u, v = kx * .16 + drift, kz * .16; bend = look(n, u * 1.7 + .3, v * 1.7) - .5; a = look(n, u + bend * .05, v + bend * .05) * .86 + look(fine, u * 3.1 + drift, v * 3.1) * .14; b = look(n, u + bend * .05 + .012, v + bend * .05 - .016) * .86 + look(fine, u * 3.1 + drift, v * 3.1 - .03) * .14
    cover = q.get("cover", .30); den = np.clip(a - cover + wall * .7, 0, 1); e = .010 + .004 * np.minimum(d, 30); body = sm(den / e); lit = (a - b) * 7 + (a - .55) * .5 + wall * (.25 + .9 * look(fine, np.arctan2(kz - (z0 if r else 0), kx - (x0 if r else 0)) * .9, rr * .05 if r else v) if r else 0); m1, m2 = sm((lit + .10) / .05), sm((lit - .22) / .05); cl = mix(mix(c[0], c[1], m1[..., None]), c[2], m2[..., None]); edge = sm(1 - np.abs(den - e * .8) / (e * 1.1)) * body * np.minimum(1, up * 9); cl = lay(cl, edge * .45, INK)
    im2 = mix(clear, cl, (body * (1 - gone))[..., None]); haze = np.exp(-np.maximum(up, 0) / q.get("haze", .035)); im2 = mix(im2, col(*q.get("far", [205, 170, 120])), (haze * .85)[..., None]); im2 = np.where((up > 0)[..., None], im2, im)
    if r and R > 0:
        rays = look(noise(12, 1.2), np.arctan2(az, ax) * .42, np.zeros_like(rr) + .002 * t); im2 = im2 + (gone * sm((rays - .5) / .3) * np.exp(-rr / (.35 + .5 * R)) * (up > 0) * .55 * min(1, R))[..., None] * col(*r.get("col", [215, 245, 255]))
        torn = look(noise(13, 2.0), np.arctan2(az, ax) * .62 + .01 * bend, np.log(rr + .02) * .13 - .012 * u); tm = sm((torn - .60 - .10 * np.exp(-rr / .25)) / .02) * gone * sm((R - rr) / .5) * (up > .004); im2 = lay(im2, tm * .92, mix(c[1], c[2], sm((torn - .68) / .02)[..., None])); im2 = lay(im2, sm(1 - np.abs(torn - .61 - .10 * np.exp(-rr / .25)) / .008) * tm * .35, INK)
        near = np.exp(-((rr - R) / (.03 + .028 * R)) ** 2) * (up > 0) * (1 - .55 * min(1, R / r.get("far", 9))); L = col(*r.get("col", [215, 245, 255])); im2 = im2 + near[..., None] * L * .8; im2 = glow(im2, near, L, .02, .5); first = math.exp(-(t - r["t0"]) * 5); px, py = r["at"][0], r["at"][1] * h / w; im2 = im2 + (first * np.exp(-np.hypot(X - px, (Y - py) * 1.6) / .20))[..., None] * L * 2.2
    return im2


def city(im, q, t):
    """The rows of a city at the horizon, lit from behind."""
    h, w = im.shape[:2]; X, Y = xy(im); H = q.get("horizon", .8) * h / w; g = np.random.RandomState(q.get("seed", 4)); C = [col(*c) for c in q.get("tones", [[128, 84, 48], [84, 50, 28], [46, 26, 16]])]
    Z = q.get("out"); Q = q.get("size", 1); K = q.get("crush")
    for j in range(3):
        parts = []; win = []; x = -.02; s = [.6, 1, 1.7][j]; base = H + [.004, .02, .06][j] * Q
        while x < 1.02:
            b = s * Q * (.010 + .022 * g.rand()); a = s * Q * (.02 + .085 * g.rand() ** 2.2) * (1.3 if g.rand() < .1 else 1); a0 = a; a *= 1 - .86 * math.exp(-((x + b / 2 - K["at"]) / K["r"]) ** 4) * out3((t - K["t0"]) / .16) if K and t > K["t0"] else 1; parts.append([(x * w, base * w), (x * w, (base - a) * w), ((x + b) * w, (base - a * (1 if g.rand() < .93 else .93)) * w), ((x + b) * w, base * w)])
            if g.rand() < .25: parts.append([((x + b * .45) * w, (base - a) * w), ((x + b * .5) * w, (base - a * 1.28) * w), ((x + b * .55) * w, (base - a) * w)])
            for k in range(int(9 * s * b / .02 * a0 / .06)): win.append((x + b * (.12 + .74 * g.rand()), base - a * (.08 + .8 * g.rand()), g.rand()))
            x += b * (.86 + .3 * g.rand())
        if Z: win = [v for v in win if t <= Z["t0"] + abs(v[0] - Z["at"]) / Z["speed"] + .12 * v[2]]
        m = shaped(w, h, parts); m[int(base * w):] = 1; im = lay(im, m, C[j])
        o = np.zeros((h, w), np.uint8); a = max(1, round(w * .0011 * s)); [cv2.rectangle(o, (int(p * w), int(y * w)), (int(p * w) + a, int(y * w) + a), int(120 + 135 * z), -1) for p, y, z in win]; o = o.astype(F) / 255 * q.get("lamps", .8) * m; im = lay(im, o, col(110, 205, 255)); im = glow(im, o, col(40, 110, 170), .003, .8)
    return im


def stars(im, q, t):
    """A sky of stars with a pale band. die: they go out one after the other between t0 and t1; each flares up before it goes."""
    h, w = im.shape[:2]; X, Y = xy(im); D = q.get("die"); g = np.random.RandomState(q.get("seed", 11)); N = q.get("n", 2600); hw = h / w; x, y, z, c, life = g.rand(N), g.rand(N) * hw, g.rand(N) ** 5, g.rand(N), g.rand(N); share = sm((t - D["t0"]) / (D["t1"] - D["t0"])) if D else 0; s = X * .55 + Y * .84; band = np.exp(-((s - .52 + .10 * (look(noise(5), X * .7, Y * .7) - .5)) / .13) ** 2) * (.35 + 1.1 * look(noise(6, 1.9), X * .9, Y * .9) ** 1.5) * (1 - share)
    im = mix(col(46, 16, 6), col(26, 8, 4), (Y / hw)[..., None]) * q.get("night", 1) + band[..., None] * col(150, 92, 58) * .8; o = np.zeros((h, w, 3), np.uint8); big = np.zeros((h, w), np.uint8); near = np.exp(-((x * .55 + y * .84 - .52) / .12) ** 2)
    for i in range(N):
        b = .24 + .76 * z[i] + .25 * near[i]; r = (.0004 + .0019 * z[i]) * w
        if D:
            end = D["t0"] + (D["t1"] - D["t0"]) * (life[i] ** D.get("pow", .7)); left = end - t
            if left < 0:
                if left > -.18 and z[i] > .45: cv2.circle(big, (int(x[i] * w * 16), int(y[i] * w * 16)), int((.002 + .022 * -left / .18) * w * 16), int(150 * (1 + left / .18)), 1, cv2.LINE_AA, 4)
                continue
            if left < .12: b *= 1 + 2.5 * (1 - left / .12); r *= 1 + 1.4 * (1 - left / .12)
        b *= 1 + .18 * math.sin(9 * t + i); cl = [255, 235, 215] if c[i] < .6 else [255, 205, 150] if c[i] < .8 else [160, 215, 255]; cv2.circle(o, (int(x[i] * w * 16), int(y[i] * w * 16)), max(9, int(r * 16)), [min(255, v * b) for v in cl], -1, cv2.LINE_AA, 4)
        if z[i] > .86: L = r * (4 + 4 * z[i]); [cv2.line(o, (int((x[i] * w - a * L) * 16), int((y[i] * w - e * L) * 16)), (int((x[i] * w + a * L) * 16), int((y[i] * w + e * L) * 16)), [min(255, v * b * .7) for v in cl], 1, cv2.LINE_AA, 4) for a, e in ((1, 0), (0, 1))]
    o = o.astype(F); im = im + o + (big.astype(F))[..., None] * col(1, .9, .7); l = o.max(2) / 255; return glow(im, l * (l > .5), col(200, 150, 90), .004, 1.2)


def body(w, h, q, t):
    """The outline of the giant: a man without a face, cut out of the sky; he grows out of the lower edge."""
    x, y, s = q.get("at", [.5, 1.02])[0] * w, q.get("at", [.5, 1.02])[1] * h, q.get("size", .62) * w; u = out3((t - q.get("t0", 0)) / q.get("dur", 1.6)); y += (1 - u) * s * .5; lean = .05 * u; P = lambda a, b: (x + a * s + lean * s * b * .4, y - b * s); hand = u * q.get("hand", 1)
    side = [(.050, .64), (.062, .60), (.105, .565), (.175, .535), (.235, .49), (.272, .42), (.292, .30), (.30, .12), (.33, -.3)]; L = [P(-a, b) for a, b in side]; R = [P(a, b) for a, b in side]; parts = [L[::-1] + R, (*P(0, .775), s * .072, s * .098), [P(-.058, .745), P(.058, .745), P(.034, .69), P(-.034, .69)], [P(-.040, .72), P(.040, .72), P(.055, .58), P(-.055, .58)]]
    if hand > .02: b = P(.385, .27 + .10 * hand); c = P(.33, .33 + .30 * hand); parts += [[P(.215, .51), P(.285, .43), (b[0] + .030 * s, b[1] - .005 * s), (b[0] - .02 * s, b[1] + .045 * s), P(.22, .33)], (b[0], b[1] + .012 * s, .036 * s, .036 * s), [(b[0] - .045 * s, b[1] + .02 * s), (b[0] + .035 * s, b[1]), (c[0] + .032 * s, c[1]), (c[0] - .032 * s, c[1])], (c[0], c[1] - .03 * s, .043 * s, .05 * s), [(c[0] - .034 * s, c[1] - .04 * s), (c[0] - .030 * s, c[1] - .165 * s), (c[0] - .018 * s, c[1] - .175 * s), (c[0] - .006 * s, c[1] - .165 * s), (c[0] - .004 * s, c[1] - .04 * s)], (c[0] - .001 * s, c[1] - .075 * s, .012 * s, .03 * s), (c[0] + .016 * s, c[1] - .07 * s, .012 * s, .028 * s), (c[0] + .031 * s, c[1] - .06 * s, .011 * s, .026 * s), (c[0] - .045 * s, c[1] - .03 * s, .013 * s, .034 * s, -35)]
    m = shaped(w, h, parts, 1); return sm((cv2.GaussianBlur(m, (0, 0), s * .011) - .42) / .12)


def giant(im, q, t):
    """The colossal dark one: no body, only missing stars; a thin bright rim on the side of the light."""
    h, w = im.shape[:2]; m = body(w, h, q, t); X, Y = xy(im); d = q.get("light", [-.0022, -.0016]); k = lambda n: cv2.warpAffine(m, np.float32([[1, 0, -d[0] * w * n], [0, 1, -d[1] * w * n]]), (w, h), borderMode=cv2.BORDER_REPLICATE); n = look(noise(9, 1.5), X * 1.6 + .02 * t, Y * 1.6 - .05 * t); rim = np.clip(m - k(1.1), 0, 1) * (.35 + 1.1 * sm((n - .25) / .3)); soft = np.clip(m - k(7), 0, 1) * sm((n - .35) / .4); L = col(*q.get("col", [255, 236, 200])); im = lay(im, m, col(7, 2, 1)); im = im + soft[..., None] * L * .10; im = lay(im, np.clip(rim * 1.3, 0, 1), L); im = glow(im, rim, L, .006, 1.3); return glow(im, rim, col(230, 140, 60), .03, 1.0)


def earth(im, q, t):
    """The edge of the earth from orbit: night, lights of cities, clouds, a thin shell of air, the sun behind it. ring: a wave of light that runs over the globe."""
    h, w = im.shape[:2]; X, Y = xy(im); R = q.get("r", .95); cx, cy = q.get("at", [.5, 1.0]); cy = cy * h / w + R; dx, dy = (X - cx) / R, (Y - cy) / R; rr = np.hypot(dx, dy); ins = rr < 1; nz = np.sqrt(np.maximum(1 - rr ** 2, 0)); s0 = np.sqrt(2 / (1 + nz)); lon = dx * s0 * .30 + .010 * t + .13; lat = dy * s0 * .30 + .004 * t + .2; n1 = look(noise(21, 2.6), lon * .9, lat * .9); land = sm((n1 - .52) / .015); ld = np.hypot(dx + .34, dy + .97); day = np.clip(1.0 - ld * 1.35, 0, 1)
    sea = mix(col(58, 24, 10), col(190, 120, 40), day[..., None]); earthy = mix(col(40, 26, 18), col(96, 150, 92), day[..., None]); s = mix(sea, earthy, land[..., None]); s = lay(s, sm(1 - np.abs(n1 - .527) / .006) * .6, INK)
    towns = sm((look(noise(22, 1.1), lon * 2.2, lat * 2.2) - .62) / .1) * sm((look(noise(23, 2), lon * 1.3, lat * 1.3) - .42) / .3) * land * (1 - day) ** 2; pts = (look(noise(24, .2), lon * 5, lat * 5) > .72) * towns; lamp = (pts * 1.5)[..., None] * col(110, 205, 255) + towns[..., None] * col(30, 105, 185); behind = 0
    kl, kt = lon, lat; wave = hurt = 0; r = q.get("ring")
    if r and t > r["t0"]: p = np.array(r["at"], float); pz = math.sqrt(max(0, 1 - p @ p)); ang = np.arccos(np.clip(dx * p[0] + dy * p[1] + nz * pz, -1, 1)); A = r.get("far", 1.5) * out3((t - r["t0"]) / r.get("dur", 1.7)); wave = np.exp(-((ang - A) / .020) ** 2) * ins; trail = np.exp(-np.maximum(A - ang, 0) / .22) * (ang < A) * ins; kl = kl + .02 * np.exp(-((ang - A) / .08) ** 2) + .014 * sm((A - ang) / .05); behind = sm((A - ang) / .04) * ins; s = s * (1 - .30 * behind)[..., None]; hurt = sm((.030 - np.abs(look(noise(28, 2.0), np.arctan2(dy - p[1], dx - p[0]) * .8, ang * .10) - .5)) / .012) * behind
    c = look(noise(25, 2.3), kl * 3.2 + .3 * look(noise(27, 2.6), kl * 1.3, kt * 1.3), kt * 5.5) * .82 + look(noise(26, 1.9), kl * 8, kt * 11) * .18; cl = sm((c - .58) / .03) * (1 - .85 * hurt); s = lay(s, cl * .92, mix(col(98, 62, 38), col(255, 250, 240), sm(day * 1.4)[..., None])) if cl.ndim == 2 else s; s = s * (.45 + .55 * sm(nz * 1.6))[..., None]
    if r and t > r["t0"]: L = col(*r.get("col", [190, 240, 255])); s = s + trail[..., None] * L * .30 + wave[..., None] * L * 1.6
    s = s + lamp * (1 - np.asarray(behind))[..., None] * (1 - .8 * cl)[..., None]; e = 1 / (R * w); im = lay(im, sm((1 - rr) / (2 * e) + .5), s); air = np.exp(-np.maximum(rr - 1, 0) / .020) * (rr >= 1) + ins * np.exp(-(1 - rr) / .035) * .8; sun = np.clip(1.25 - ld * .8, .12, 1.2); im = im + (air * sun)[..., None] * col(255, 190, 90) * 1.15
    if r and t > r["t0"]: im = glow(im, np.clip(wave, 0, 1), col(255, 220, 150), .012, 1.4)
    if q.get("sun", 1): g = math.radians(-109); sx, sy = cx + math.cos(g) * R * 1.004, cy + math.sin(g) * R * 1.004; b = np.hypot(X - sx, Y - sy); im = im + (np.exp(-b / .035) * 1.6 + np.exp(-b / .16) * .55 + np.exp(-np.abs(Y - sy) / .0022) * np.exp(-np.abs(X - sx) / .17) * .8)[..., None] * col(190, 232, 255)
    return im


def meteor(im, q, t):
    """A mountain of iron over the city, its cracks burning; stop: at that second it stands still, the fire dies, the dust hangs."""
    h, w = im.shape[:2]; X, Y = xy(im); T = q.get("stop", 99); u = min(t, T) + .10 * out3((t - T) / .25) * (t > T); hot = 1 if t < T else max(.18, 1 - (t - T) * 2.2); hw = h / w; R = q.get("r", .30) * (1 + .10 * u); cx, cy = q["at"][0] - q.get("go", [.05, .10])[0] * (1.6 - u), q["at"][1] * hw - q.get("go", [.05, .10])[1] * (1.6 - u); sh = math.exp(-max(0, t - T) * 6) * (t > T) * .006 + (.0016 if t < T else 0); cx += sh * math.sin(97 * t); cy += sh * math.sin(131 * t)
    dx, dy = X - cx, Y - cy; an = np.arctan2(dy, dx); rr = np.hypot(dx, dy) / R; ro = look(noise(31, 1.7), np.cos(an) * .12 + .5, np.sin(an) * .12 + .5); edge = .84 + .30 * ro; ins = sm((edge - rr) / .008); g = math.atan2(-.86, -.5); along = (dx * math.cos(g) + dy * math.sin(g)) / R; ac = (-dx * math.sin(g) + dy * math.cos(g)) / R
    fl = look(noise(32, 1.5), ac * .30 + .5, along * .10 - (t if t < T else T + .2 * (t - T)) * .9); wide = 1.02 + .05 * along - .35 * np.maximum(0, along - 1); tail = sm((wide - np.abs(ac) + (fl - .5) * .5) / .12) * (along > -.4) * np.exp(-np.maximum(along - .2, 0) * .42) * hot; bow = sm((1.16 + .10 * (fl - .5) - rr) / .05) * hot; fire = np.maximum(tail, bow * .9); im = lay(im, np.clip(fire * .95, 0, 1), col(26, 60, 214)); im = lay(im, sm((fire * (.55 + .8 * fl) - .52) / .08), col(20, 140, 255)); im = lay(im, sm((fire * (.55 + .8 * fl) - .86) / .06), col(130, 235, 255))
    nx, ny = dx / R * .20, dy / R * .20; a = look(noise(33, 1.9), nx + .4, ny + .4); b = look(noise(33, 1.9), nx + .4 + .006, ny + .4 + .010); face = (a - b) * 7 - .42 * (dy / R) - .25 * (dx / R); c = mix(mix(col(26, 16, 18), col(62, 44, 46), sm((face + .12) / .05)[..., None]), col(120, 96, 98), sm((face - .30) / .05)[..., None]); k = np.abs(look(noise(34, 1.6), nx * 1.6, ny * 1.6) - .5); crack = sm((.020 * (1 + 2.0 * np.clip(dy / R, 0, 1)) - k) / .008); c = lay(c, sm((.045 - k) / .02) * .5, INK); c = lay(c, crack * hot, col(60, 170, 255)); belly = sm((dy / R - .25) / .6) * hot; c = c + belly[..., None] * col(10, 60, 170) * .8; line = sm(1 - np.abs(edge - rr) / .012); c = lay(c, line, INK); im = lay(im, ins, c); im = glow(im, crack * ins * hot, col(20, 110, 255), .008, .9); im = glow(im, np.clip(fire, 0, 1), col(10, 60, 190), .06, .55)
    g2 = np.random.RandomState(7); o = np.zeros((h, w), np.uint8)
    for i in range(90): A = g2.rand() * 6.283; r0 = R * (.95 + .8 * g2.rand() ** 2); v = g2.rand(); y = cy + math.sin(A) * r0 + (-.35 * v * (u % 1.3) if t < T else -.35 * v * (T % 1.3) + .004 * math.sin(2 * t + i)); x = cx + math.cos(A) * r0; s = (.0015 + .007 * g2.rand() ** 3) * w; p = [(int((x * w + s * math.cos(j * 1.05 + i) * (.7 + .5 * g2.rand())) * 16), int((y * w + s * math.sin(j * 1.05 + i) * (.7 + .5 * g2.rand())) * 16)) for j in range(6)]; cv2.fillPoly(o, [np.array(p)], 255, cv2.LINE_AA, 4)
    return lay(im, o.astype(F) / 255, col(34, 24, 28))


def man(im, q, t):
    """The small man seen from behind, hands in his pockets, his coat and his hair in the wind: the measure of everything else."""
    h, w = im.shape[:2]; s = q.get("h", .2) * w; x, y = q["at"][0] * w, q["at"][1] * h; y += q["sink"][1] * w * out3((t - q["sink"][0]) / .35) if q.get("sink") and t > q["sink"][0] else 0; wd = [math.sin(5.2 * t + i * .9) * .5 + math.sin(8.1 * t + i * 1.7) * .3 for i in range(9)]; k = q.get("wind", 1); G = t - q["gust"] if "gust" in q else -1; k *= 1 + (2.6 * min(1, G / .10) * math.exp(-.9 * G) if G > 0 else 0); P = lambda a, b: (x + a * s, y - b * s); D = lambda a, b, i, e: P(a + k * e * (.6 + .5 * wd[i]), b + k * e * .25 * wd[(i + 3) % 9])
    parts = [[P(-.095, .02), P(-.10, .40), P(-.005, .42), P(-.018, .02)], [P(.018, .02), P(.005, .42), P(.10, .40), P(.095, .02)], [P(-.115, 0), P(-.105, .035), P(-.012, .035), P(-.012, 0)], [P(.012, 0), P(.012, .035), P(.105, .035), P(.115, 0)]]; coat = [P(-.045, .845), P(-.125, .815), P(-.155, .76), P(-.13, .55), P(-.125, .45), D(-.15, .30, 0, .02), D(-.17, .20, 1, .05), D(-.10, .185, 2, .05), D(-.05, .215, 3, .05), D(0, .19, 4, .06), D(.06, .21, 5, .07), D(.13, .20, 6, .09), D(.20, .235, 7, .10), D(.155, .33, 8, .03), P(.125, .45), P(.13, .55), P(.155, .76), P(.125, .815), P(.045, .845)]; parts += [coat, [P(-.15, .78), P(-.20, .62), P(-.175, .50), P(-.115, .47), P(-.10, .60)], [P(.15, .78), P(.20, .62), P(.175, .50), P(.115, .47), P(.10, .60)], [P(-.032, .87), P(.032, .87), P(.045, .82), P(-.045, .82)], (*P(0, .915), .062 * s, .075 * s)]
    g = np.random.RandomState(3); [parts.append((*D(math.cos(a) * .072, .938 + math.sin(a) * .060, i % 9, .016), (.022 + .014 * g.rand()) * s, (.020 + .012 * g.rand()) * s)) for i, a in enumerate(np.linspace(-.35, 3.5, 15))]; m = shaped(w, h, parts); c = np.zeros((h, w, 3), F) + col(*q.get("dark", [26, 15, 12])); im = lay(im, m, c); L = col(*q.get("rim", [210, 240, 255])); r = np.clip(m - cv2.warpAffine(m, np.float32([[1, 0, q.get("side", -.0028) * w * q.get("h", .2) * 4], [0, 1, .0028 * w * q.get("h", .2) * 4]]), (w, h)), 0, 1); im = lay(im, np.clip(r * q.get("rk", 1), 0, 1), L); return glow(im, r, L, .004, .6 * q.get("rk", 1))


def ground(im, q, t):
    """The ground gives way round one place: it cracks, sinks, and throws up blocks that hang in the air."""
    h, w = im.shape[:2]; X, Y = xy(im); hw = h / w; H = q.get("horizon", .55) * hw; px, py = q["at"][0], q["at"][1] * hw; T = q["t0"]; u = t - T; k = out3(u / .35) if u > 0 else 0; st = q.get("k", 1); cam = 1.0; f = py - H; d = 1 / np.maximum(Y - H, .003); gx, gz = (X - .5) * d * f, d * f; ox, oz = (px - .5), 1.0; dx, dz = gx - ox, gz - oz; r = np.hypot(dx, dz); an = np.arctan2(dz, dx); C = [col(*c) for c in q.get("tones", [[74, 50, 40], [112, 80, 64], [158, 122, 100]])]; R = .62 * st * k + 1e-4; below = Y > H
    n = look(noise(41, 2.6), gx * .22, gz * .22); base = mix(C[0], C[1], sm((n - .45) / .05)[..., None]); tile = np.minimum(np.abs((gx * 4 + .5) % 1 - .5), np.abs((gz * 4 + .5) % 1 - .5)) * d ** 0; base = lay(base, sm((.012 + .006 * d - tile) / (.008 + .008 * d)) * .55 * np.minimum(1, (Y - H) * 14), INK); im = np.where(below[..., None], base, im)
    dp = q.get("deep", .07) * st * k; gz2 = np.where(below, f / np.maximum(Y - H - 0, .003), 9)
    if k > 0:
        ang = an * 11 / 6.283; jag = (look(noise(42, 2.4), np.cos(an) * .22 + .5 + r * .10, np.sin(an) * .22 + .5) - .5) * 1.5; ray = np.abs(((ang + jag) + .5) % 1 - .5); wide = np.clip(1 - r / (R * 2.6), 0, 1) * (.045 + .05 * look(noise(45, 2.2), np.cos(an) * .4, np.sin(an) * .4)); crack = sm((wide - ray) / .014) * sm((r / R - .10) / .12) * (r < R * 2.6); ringed = np.abs(((r / R * 3 + (look(noise(43, 2.5), gx * .3, gz * .3) - .5) * 1.6)) % 1 - .5); crack2 = sm((.07 - ringed) / .03) * (r < R * 1.15); hole = sm((R - r) / (.10 * R)); shade = np.clip(r / R, 0, 1); inner = mix(mix(C[0] * .30, C[0] * .75, sm((shade - .25) / .1)[..., None]), C[1] * .9, sm((shade - .72) / .06)[..., None]); far = dz > 0; Y2 = Y - dp; d2 = 1 / np.maximum(Y2 - H, .003); r2 = np.hypot((X - .5) * d2 * f - ox, d2 * f - oz); floor = sm((R * .93 - r2) / (.03 * R)); strata = .5 + .5 * np.sin((Y - H) * w / 2.2 / (w / 960) + 5 * n); rock = mix(C[0] * .22, C[0] * .55, sm((strata - .45) / .2)[..., None]); inner = mix(rock, mix(C[0] * .5, C[1] * .8, sm((r2 / R - .45) / .1)[..., None]), floor[..., None]); im = lay(im, hole * below, inner); im = lay(im, sm(1 - np.abs(r2 - R * .93) / (.03 * R)) * hole * below * .9, INK); L = np.maximum(crack, crack2 * .8) * below; im = lay(im, np.clip(L, 0, 1) * (1 - hole * (1 - floor)), INK); lip = sm(1 - np.abs(r - R * 1.03) / (.05 * R)) * below; im = lay(im, lip, C[2] * 1.25)
        if q.get("light"): lg = col(*q["light"]); core = np.exp(-(r / (R * .45)) ** 2) * below; im = im + core[..., None] * lg * .8; hotc = crack * below * np.exp(-r / (R * .8)) * (1 - hole * (1 - floor)); im = im + hotc[..., None] * lg
        dust = np.exp(-((r - R * (1 + 1.6 * out3(u / .9))) / (.12 + .25 * u)) ** 2) * sm((look(noise(44, 1.8), gx * .4 + u * .05, gz * .4) - .35) / .3) * below * max(0, 1 - u / 1.5); im = lay(im, dust * .75, C[2] * 1.15)
        v2 = t - q.get("drop", 1e9) - .30
        if v2 > 0: dust = np.exp(-((r - R * (.9 + .9 * out3(v2 / .8))) / (.25 + .25 * v2)) ** 2) * sm((look(noise(44, 1.8), gx * .4 - v2 * .05, gz * .4) - .3) / .3) * below * math.exp(-3 * v2); im = lay(im, dust * .85, C[2] * 1.15)
        g = np.random.RandomState(q.get("seed", 12)); B = []
        for i in range(q.get("n", 46)):
            a = g.rand() * 6.283; rr = R * (.35 + 1.05 * g.rand()) + .03; s = (.016 + .080 * g.rand() ** 2.4) * st * min(1, .55 + .45 * abs(math.cos(a))); v = .45 + .9 * g.rand(); late = .10 * g.rand(); fly = min(t, q.get("drop", 1e9)) - T; e = max(0, fly - late); hang = q.get("rise", .42) * v * st * (1 - math.exp(-5.5 * e)) + .022 * math.sin(2.1 * (fly + T) + i) * min(1, e); fell = max(0, t - q.get("drop", 1e9)); hang = max(0, hang - 2.6 * fell ** 2); B.append((oz + math.sin(a) * rr, ox + math.cos(a) * rr, hang, s, i, g.rand(8), e))
        for z, x, y, s, i, rn, e in sorted(B, key=lambda b: -b[0]):
            if z < .34 or e <= 0 or (z < 1.02 and abs(x - ox * z) < s + .10 * z): continue
            rot = [rn[0] * 6.3 + (rn[1] - .5) * (3 * min(e, 1.2) + 1.6 * e), (rn[2] - .5) * 1.6 * min(1, e * 3), (rn[3] - .5) * 1.6 * min(1, e * 3)]; n2 = 5 + int(rn[4] * 2.9); top = np.array([[math.cos(j * 6.283 / n2 + rn[5]) * s * (.75 + .5 * ((i * 7 + j * 5) % 9) / 9), 0, math.sin(j * 6.283 / n2 + rn[5]) * s * (.75 + .5 * ((i * 5 + j * 7) % 9) / 9)] for j in range(n2)]); th = s * (.45 + .6 * rn[6]); low = top * [.72, 1, .72] - [0, th, 0]; ca = [(math.cos(v), math.sin(v)) for v in rot]; M = np.array([[ca[0][0], 0, ca[0][1]], [0, 1, 0], [-ca[0][1], 0, ca[0][0]]]) @ np.array([[1, 0, 0], [0, ca[1][0], -ca[1][1]], [0, ca[1][1], ca[1][0]]]) @ np.array([[ca[2][0], -ca[2][1], 0], [ca[2][1], ca[2][0], 0], [0, 0, 1]]); V3 = np.r_[top, low] @ M.T + [x, y, z]; pj = lambda v: ((.5 + v[0] / v[2]) * w, (H + (f - v[1]) / v[2]) * w); faces = [list(range(n2)), list(range(2 * n2 - 1, n2 - 1, -1))] + [[j, n2 + j, n2 + (j + 1) % n2, (j + 1) % n2] for j in range(n2)]; vis = []
            for fc in faces: p = V3[fc]; nn = np.cross(p[1] - p[0], p[2] - p[0]); nn /= np.linalg.norm(nn) + 1e-9; nn = nn * (1 if nn @ (p.mean(0) - V3.mean(0)) > 0 else -1); vis.append((nn @ p.mean(0) < 0, p, nn))
            for ok, p, nn in vis:
                if not ok: continue
                l = nn @ np.array([-.5, .75, -.42]); c = C[2] * 1.12 if l > .45 else C[1] if l > -.05 else C[0] * .7; pt = np.array([[int(a * 16) for a in pj(v)] for v in p]); cv2.fillPoly(im, [pt], c.tolist(), cv2.LINE_AA, 4); cv2.polylines(im, [pt], True, INK.tolist(), max(1, round(w * .0011 * min(2.2, 1 / z))), cv2.LINE_AA, 4)
    return im


def bolt(o, a, b, g, wd, w, deep=0):
    """One jagged stroke of lightning with its branches."""
    P = [np.array(a, float), np.array(b, float)]; L = np.linalg.norm(P[1] - P[0]); k = L * .16
    for _ in range(6):
        Q = [P[0]]
        for p, q in zip(P, P[1:]): n = np.array([-(q - p)[1], (q - p)[0]]); n /= np.linalg.norm(n) + 1e-9; Q += [(p + q) / 2 + n * k * (g.rand() * 2 - 1), q]
        P = Q; k *= .54
    for i in range(len(P) - 1):
        s = wd * (1 - .75 * i / len(P)); cv2.line(o, tuple(int(v * w * 16) for v in P[i]), tuple(int(v * w * 16) for v in P[i + 1]), 255, max(1, round(s * w)), cv2.LINE_AA, 4)
        if deep < 2 and g.rand() < .05: d = P[i + 1] - P[i]; d = d / (np.linalg.norm(d) + 1e-9); a2 = (g.rand() - .5) * 1.9; r = np.array([d[0] * math.cos(a2) - d[1] * math.sin(a2), d[0] * math.sin(a2) + d[1] * math.cos(a2)]); bolt(o, P[i], P[i] + r * L * (.18 + .25 * g.rand()), g, s * .55, w, deep + 1)


def bolts(im, q, t):
    """Lightning: from "at" outward ("round") or down from the sky ("to"); every stroke stands three pictures of 24 and is then another."""
    if t < q["t0"] or t > q.get("t1", 99): return im
    h, w = im.shape[:2]; hw = h / w; b = int((t - q["t0"]) * q.get("rate", 11)); ph = (t - q["t0"]) * q.get("rate", 11) - b; g = np.random.RandomState(1000 * q.get("seed", 1) + b); o = np.zeros((h, w), np.uint8); k = q.get("k", 1) * (1 - .55 * ph)
    for i in range(q.get("n", 4)):
        if q.get("to"): x = q["at"][0] + (g.rand() - .5) * q.get("wide", .5); bolt(o, (x, q["at"][1] * hw), (q["to"][0] + (g.rand() - .5) * q.get("wide", .5) * .8, q["to"][1] * hw), g, q.get("w", .0034), w)
        else: a = g.rand() * 6.283; r0, r1 = q.get("r", [.03, .16]); r1 *= .6 + .6 * g.rand(); e = q.get("tall", 1); bolt(o, (q["at"][0] + math.cos(a) * r0, q["at"][1] * hw + math.sin(a) * r0 * e), (q["at"][0] + math.cos(a + .5) * r1, q["at"][1] * hw + math.sin(a + .5) * r1 * e), g, q.get("w", .0024), w)
    m = o.astype(F) / 255 * k; C = col(*q.get("col", [255, 220, 120])); im = glow(im, m, C, .018, 2.4); im = glow(im, m, C, .004, 1.6); im = lay(im, np.clip(m * 1.2, 0, 1), col(255, 252, 246)); return im * (1 + q.get("sky", 0) * (1 - ph) * (b % 3 == 0))


def embers(im, q, t):
    """Sparks that rise round a figure, and a flame of light close to it."""
    if t < q["t0"]: return im
    h, w = im.shape[:2]; hw = h / w; X, Y = xy(im); x, y = q["at"][0], q["at"][1] * hw; k = q.get("k", 1) * out3((t - q["t0"]) / .3); C = col(*q.get("col", [90, 205, 255])); wide, tall = q.get("size", [.075, .26]); dx, up = (X - x) / wide, (y - Y) / tall; n = look(noise(51, 2.3), X * 1.3 + .3, Y * .7 + t * 1.1) - .5; fl = q.get("flame", 1); sh = fl * np.clip(1 - np.abs(dx + n * .9 * np.clip(up, 0, 1)) ** 1.3 / np.maximum(.05, 1.02 - .86 * np.clip(up, 0, 1.2) + n * .5), 0, 1) * sm((up + .05) / .06) * (1 - sm((up - .75) / .4)); a1, a2 = sm((sh - .12) / .10), sm((sh - .48) / .10); im = im + ((a1 * .36 + a2 * .34) * k)[..., None] * C; im = glow(im, a1 * k, C, .03, .5)
    g = np.random.RandomState(q.get("seed", 2)); o = np.zeros((h, w), np.uint8)
    for i in range(q.get("n", 110)): a, v, p, s = g.rand() * 2 - 1, .5 + g.rand(), g.rand(), g.rand(); L = 1.1 / v; e = ((t + p * L) % L) / L; px = x + a * wide * (1.2 + 1.6 * e) + .008 * math.sin(7 * t + i); py = y + .01 - e * tall * 1.5 * v; ln = .010 * v * (1 - e); cv2.line(o, (int(px * w * 16), int(py * w * 16)), (int(px * w * 16), int((py + ln) * w * 16)), int(255 * (1 - e) * min(1, e * 9)), max(1, round((.0010 + .0018 * s ** 3) * w)), cv2.LINE_AA, 4)
    m = o.astype(F) / 255 * k; im = glow(im, m, C, .004, 1.6); return lay(im, m, mix(C, col(255, 255, 255), .6))


def lines(im, q, t):
    """Speed lines from the edge towards one place; every second picture of 24 they are others."""
    if not q["t0"] <= t <= q.get("t1", 99): return im
    h, w = im.shape[:2]; hw = h / w; g = np.random.RandomState(int(t * 12) + 77 * q.get("seed", 1)); x, y = q["at"][0], q["at"][1] * hw; hole = q.get("hole", .2); parts = []; k = q.get("k", 1)
    for i in range(int(q.get("n", 90))): a = 6.283 * g.rand(); wd = (.0012 + .010 * g.rand() ** 3); r0 = hole * (1 + 1.0 * g.rand() ** 1.5); c, s = math.cos(a), math.sin(a); e = 1.3; parts.append([((x + c * r0) * w, (y + s * r0 * .8) * w), ((x + c * e - s * wd * e * 1.6) * w, (y + s * e + c * wd * e * 1.6) * w), ((x + c * e + s * wd * e * 1.6) * w, (y + s * e - c * wd * e * 1.6) * w)])
    n = int(len(parts) * q.get("ink", .4)); im = lay(im, shaped(w, h, parts[:n]) * k, INK); return lay(im, shaped(w, h, parts[n:]) * k, col(*q.get("col", [255, 255, 255])))


def hit(im, q, t):
    """The blow: one picture of 24 in black and white, the next turned round, then the shake dies. Never two in one second."""
    u = t - q["t0"]; f = 1 / q.get("rate", 24)
    if u < -1e-6: return im
    h, w = im.shape[:2]
    if u < 2 * f - 1e-6: l = cv2.GaussianBlur(im, (0, 0), w * .0006) @ np.array([.114, .587, .299], F); c = np.percentile(l, q.get("cut", 58)); m = sm((l - c) / 2 + .5); X, Y = xy(im); r = np.hypot(X - q["at"][0], Y - q["at"][1] * h / w); b = lines(np.repeat((m * 255)[..., None], 3, 2).astype(F), {"t0": 0, "at": q["at"], "hole": .24, "n": 60, "ink": .5, "seed": 3}, t); return b if u < f - 1e-6 else 255 - b
    s = math.exp(-(u - 2 * f) * 9) * q.get("k", 1) * .016; n = int(u * 48)
    if s < .0004: return im
    g = np.random.RandomState(n); z = 1 + s * 1.5; M = np.float32([[z, 0, (1 - z) * w / 2 + (g.rand() - .5) * 2 * s * w], [0, z, (1 - z) * h / 2 + (g.rand() - .5) * 2 * s * w]]); return cv2.warpAffine(im.astype(F), M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * (1 + 14 * s)


def sun(im, q, t):
    """The sun; fire 0: calm, without flames; small: between t0 and t1 it shrinks to a marble, and the light of everything already drawn goes with it."""
    h, w = im.shape[:2]; X, Y = xy(im); x, y = q["at"][0], q["at"][1] * h / w; u = float(sm((t - q["t0"]) / (q["t1"] - q["t0"]))); r = q["r"][0] * (q["r"][1] / q["r"][0]) ** u; im = im * (1 - q.get("dark", .85) * u); d = np.hypot(X - x, Y - y); a = np.arctan2(Y - y, X - x); n = look(noise(61, 1.5), np.cos(a) * .25 + .5 + d * .2, np.sin(a) * .25 + .5 - t * .15); fl = sm((1 + .42 * n * (1 + .5 * u) - d / r) / .10) * q.get("fire", 1); im = im + (np.exp(-d / (r * 1.6 + .01)) * .9 + np.exp(-d / .30) * .5 * (1 - .8 * u))[..., None] * col(70, 170, 255); im = lay(im, fl, col(20, 130, 255)); s = look(noise(62, 1.8), (X - x) / r * .12 + .5 + .02 * t, (Y - y) / r * .12 + .5); disc = sm((r - d) / (.02 * r + .001)); im = lay(im, disc, mix(mix(col(40, 165, 255), col(110, 225, 255), sm((s - .35) / .06)[..., None]), col(235, 252, 255), sm((s - .62) / .06)[..., None])); return glow(im, disc, col(60, 150, 235), .03, .6)


PIECES = {f.__name__: f for f in (sky, city, stars, giant, earth, meteor, man, ground, bolts, embers, lines, hit, sun)}
if __name__ != "__main__": from whatifs.skyfx2 import PIECES2; from whatifs.skyfx3 import PIECES3; from whatifs.skyfx4 import PIECES4; from whatifs.skyfx5 import PIECES5; PIECES.update({**PIECES2, **PIECES3, **PIECES4, **PIECES5})                         # it takes its brushes from this file


def draw(P, n, base=None):
    w, h, t = P["w"], P["h"], n / P["fps"]; b = P.get("base", [40, 20, 12]); im = np.zeros((h, w, 3), F) + col(*b) if not isinstance(b, str) else cv2.resize(base, (w, h), interpolation=cv2.INTER_AREA).astype(F)
    for q in P["do"]: im = PIECES[q["piece"]](im, q, t).astype(F)
    return np.clip(im, 0, 255).astype(np.uint8)


def main(plan, out, a=None, b=None):
    P = json.load(open(plan, encoding="utf-8")); os.makedirs(out, exist_ok=True); N = int(round(P["secs"] * P["fps"])); base = cv2.imread(os.path.join(os.path.dirname(os.path.abspath(plan)), P["base"])) if isinstance(P.get("base"), str) else None
    for n in ([int(x) for x in a.split(",")] if a and "," in a else range(int(a or 0), min(N, int(b or N)))): cv2.imwrite(os.path.join(out, f"f{n:05d}.jpg"), draw(P, n, base), [cv2.IMWRITE_JPEG_QUALITY, 95])


if __name__ == "__main__": from whatifs.skyfx import main as run; run(*sys.argv[1:])
