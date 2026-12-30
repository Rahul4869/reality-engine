"""A painted whole force: front, lit band, close and shouted word. See docs/CURRENT/SYSTEM.md."""
import math
import cv2, numpy as np
F = np.float32; CACHE = {}; PICS = {}


def _has(v):
    return v is not None and (isinstance(v, np.ndarray) or bool(v))


def pic(p):
    """One picture as premultiplied RGBA float pixels, from a path or an RGBA array."""
    if isinstance(p, np.ndarray):
        key = id(p); hit = PICS.get(key)
        if hit is not None and hit[0] is p: return hit[1]
        m = np.asarray(p, F)
        if m.ndim == 2: m = np.dstack([m, m, m, np.full(m.shape, 255, F)])
        elif m.shape[2] == 3: m = np.dstack([m, np.full(m.shape[:2], 255, F)])
        elif m.shape[2] != 4: raise ValueError("a picture is not RGB or RGBA")
        out = m.astype(F).copy(); out[..., :3] *= out[..., 3:] / 255.0
        PICS[key] = (p, out); return out
    q = str(p)
    if q not in CACHE:
        m = cv2.imread(q, -1)
        if m is None: raise ValueError(f"no picture {q}")
        if m.ndim == 2: m = np.dstack([m, m, m, np.full(m.shape, 255, np.uint8)])
        elif m.shape[2] == 3: m = np.dstack([m, np.full(m.shape[:2], 255, np.uint8)])
        CACHE[q] = pic(np.ascontiguousarray(m))
    return CACHE[q]


def way(path, w, h, N=420):
    P = np.array(path, float) * [w, h, w]; P = np.r_[[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]; o = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]; u = np.linspace(0, 1, 90, endpoint=False)[:, None]
        o.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3))
    o = np.r_[np.concatenate(o), P[-2:-1]]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(o[:, :2], axis=0).T))]; q = np.linspace(0, s[-1], N)
    o = np.stack([np.interp(q, s, o[:, i]) for i in range(3)], 1); o[:, 2] = np.maximum(o[:, 2], 2); k = np.ones(15) / 15
    for i in range(3): o[:, i] = np.convolve(np.pad(o[:, i], 7, mode="reflect", reflect_type="odd"), k, "valid")
    d = np.gradient(o[:, :2], axis=0); d /= np.hypot(*d.T)[:, None] + 1e-9
    U = np.r_[0, np.cumsum((q[1] - q[0]) / ((o[1:, 2] + o[:-1, 2]) / 2))]; return o[:, :2].astype(F), o[:, 2].astype(F), d.astype(F), U.astype(F)


def strip(shape, W, i0, i1, wide=1.35):
    """Which place of the way each point belongs to, and how far across it lies: index (with its share), across in sizes."""
    h, w = shape; C, Z, D, U = W; n = np.stack([-D[:, 1], D[:, 0]], 1); L, R = C - n * Z[:, None] * wide, C + n * Z[:, None] * wide; m = np.full((h, w), -1, F)
    a, b = int(max(0, math.floor(i0))), int(min(len(C) - 1, math.ceil(i1)))
    for i in range(a, b): cv2.fillConvexPoly(m, np.int32(np.round(np.array([L[i], L[i + 1], R[i + 1], R[i]]) * 16)), float(i), 8, 4)
    y, x = np.nonzero(m >= 0)
    if not len(y): return None
    f = m[y, x] + .5; X = np.stack([x, y], 1).astype(F); step = float(np.hypot(*(C[1] - C[0])))
    G = lambda A, f: (lambda i, r: A[i] * (1 - r) + A[i + 1] * r)(np.clip(f.astype(int), 0, len(A) - 2), (np.clip(f, 0, len(A) - 1) - np.clip(f.astype(int), 0, len(A) - 2)).reshape((-1,) + (1,) * (A.ndim - 1)))
    for _ in range(3): f = np.clip(f + np.clip(((X - G(C, f)) * G(D, f)).sum(1) / max(step, .5), -3, 3) * .7, a, b)
    d, c, z = G(D, f), G(C, f), G(Z, f); v = ((X[:, 0] - c[:, 0]) * -d[:, 1] + (X[:, 1] - c[:, 1]) * d[:, 0]) / z; return y, x, f, v, G(U, f), z


def take(T, tx, ty, wrap):
    o = np.zeros((len(tx), 4), F); n = 16384
    for i in range(0, len(tx), n):
        k = tx[i:i + n]; o[i:i + n] = cv2.remap(T, k.reshape(1, -1), ty[i:i + n].reshape(1, -1), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP if wrap else cv2.BORDER_CONSTANT)[0]
    return o


def shrunk(T, size):
    """The painting at the size it is seen, so that it does not glitter."""
    k = 1
    while T.shape[0] / k > size * 3.2 and k < 32: k *= 2
    key = (id(T), k)
    if key not in CACHE: CACHE[key] = T if k == 1 else cv2.resize(T, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA)
    return CACHE[key]


def bolts(W, U0, U1, t, seed, h, w):
    """Lightning inside: a soft light and a thin broken line, once in a while, never twice in a second."""
    g = np.random.RandomState(seed); per = 1.15; k = math.floor(t / per + g.rand()); g = np.random.RandomState(seed * 31 + k); u = (t / per + np.random.RandomState(seed).rand()) - k; e = max(0, 1 - abs(u - .3) / .10) if u < .3 else max(0, 1 - (u - .3) / .17)
    e = 0 if e < .4 else .55 + .45 * e
    if e <= 0: return None
    C, Z, D, U = W; c = U0 + (U1 - U0) * (.25 + .6 * g.rand()); us = np.linspace(c - 1.0, c + 1.0, 15); us = us[(us > U0 + .2) & (us < U1 - .2)]
    if len(us) < 4: return None
    at = lambda q, v: (np.interp(q, U, C[:, 0]) - np.interp(q, U, D[:, 1]) * np.interp(q, U, Z) * v, np.interp(q, U, C[:, 1]) + np.interp(q, U, D[:, 0]) * np.interp(q, U, Z) * v)
    us = np.interp(np.linspace(0, len(us) - 1, 34), np.arange(len(us)), us) + g.normal(0, .012, 34); v = np.cumsum(g.normal(0, .085, len(us))); v = (v - v.mean()).clip(-.45, .45); P = [at(q, r) for q, r in zip(us, v)]; m = np.zeros((h, w), np.uint8); z = float(np.interp(c, U, Z)); th = max(1, int(min(z, .22 * w) * .016))
    for i in range(len(P) - 1): cv2.line(m, tuple(np.int32(np.array(P[i]) * 8)), tuple(np.int32(np.array(P[i + 1]) * 8)), 255, max(1, int(round(th * math.sin(math.pi * (i + 1) / len(P)) * 1.3))), cv2.LINE_AA, 3)
    for _ in range(3): i = g.randint(1, len(us) - 2); s = g.choice([-1, 1]); q = [at(us[i] + j * .13, v[i] + s * j * .13 + g.normal(0, .04)) for j in range(5)]; cv2.polylines(m, [np.int32(np.array(q) * 8)], False, 150, 1, cv2.LINE_AA, 3)
    return m, e, z


def flick(u, t, seed):
    """How bright the painted lightning is at each place of the painting: a glow, and about once a second a stroke with a short second beat."""
    k = np.floor(u / .7).astype(int); f = u / .7 - k; o = np.zeros(len(u), F)
    for c, sh in ((k, 1 - np.clip((f - .7) / .3, 0, 1)), (k + 1, np.clip((f - .7) / .3, 0, 1))):
        for j in np.unique(c): g = np.random.RandomState((seed * 31 + int(j) * 17) % 99991); per = 1.05 + .5 * g.rand(); a = (t / per + g.rand()) % 1; e = max(0, 1 - a / .20) if a > .03 else a / .03; e = max(e, .75 * max(0, 1 - abs(a - .27) / .07)); o += (c == j) * sh * (.34 + .66 * e)
    return o


def front(im, q, t):
    """It comes straight at us: a boiling front that grows, its rim the painting's own edge, its inside the dark cloud."""
    key = lambda k, d: float(np.interp(t, *zip(*q[k]))) if q.get(k) else d; b = key("go", 1)
    if b <= 0: return im
    h, w = im.shape[:2]; C, Z, D, U = way(q["path"], w, h); N = len(C) - 1; i = b * N; c = [float(np.interp(i, np.arange(N + 1), C[:, k])) for k in (0, 1)]; R = float(np.interp(i, np.arange(N + 1), Z)) * q.get("fat", 1.0); T = shrunk(pic(q["tex"]), R); th, tw = T.shape[:2]
    Y, X = np.mgrid[0:h, 0:w].astype(F); X -= c[0]; Y -= c[1]; r = np.hypot(X, Y * 1.12) / R; a = np.arctan2(Y, X); r = r / (1 + .10 * np.sin(3 * a + 1.7 * t) + .06 * np.sin(5 * a - 2.9 * t + 1) + .04 * np.sin(8 * a + 4 * t)); g = (a / math.pi + 1) % 2; flow = .22 * t
    at = lambda s, o: take(T, (((g + o + flow) % 1) * tw).astype(F).ravel(), ((s * r * .5 + .5) * th - .5).astype(F).ravel(), True).reshape(h, w, 4) * np.clip((1 - r) * th * .25, 0, 1)[..., None]
    k = np.clip(np.minimum(np.abs(g - .0), np.abs(g - 2)) * 6, 0, 1); k2 = np.clip((g - 1) * 6 + .5, 0, 1); one, two = at(1, 0), at(-1, .37); m = (k2 * k)[..., None]; L = one * (1 - m) + two * m; al = L[..., 3:] / 255
    s = np.clip(r / .62, 0, 1)[..., None]; L[..., :3] *= .25 + .75 * s; al = np.maximum(al, np.clip((.55 - r) * 8, 0, 1)[..., None])
    if _has(q.get("close")):                                                                  # its inside is a painting of its own, it opens towards us as it comes
        K = pic(q["close"]); kh, kw = K.shape[:2]; zo = .66 * R * (1 + .10 * math.sin(2.1 * t)); mx = (.5 + X / (2 * zo) * kh / kw * 1.0) * kw; my = (.5 + Y / (2 * zo)) * kh; I = cv2.remap(K, mx.astype(F), my.astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); nz = .5 + .5 * np.sin(7 * a + 5 * r - 3 * t) * np.sin(4 * a - 2.2 * t)
        fl = .55 + .45 * flick(np.zeros(1), t, q.get("seed", 5))[0]; o = q.get("open", 1.0); j = (np.clip((.74 + .16 * (nz - .5) - r) * 9, 0, 1) * (np.clip((o * (float(r.max()) + .15) - r) * 9, 0, 1) if o < 1 else 1.0))[..., None]; L[..., :3] = L[..., :3] * (1 - j) + I[..., :3] * j * F([1, .3 + .7 * fl, .1 + .9 * fl]); al = np.maximum(al, j); L[..., :3] = np.minimum(L[..., :3], 255 * al)
    hal = np.clip(1.5 - r, 0, .6)[..., None]; out = im.astype(F) * (1 - .6 * hal) * (1 - al) + L[..., :3]
    W = (np.stack([np.linspace(c[0] - R, c[0] + R, 60), np.full(60, c[1])], 1).astype(F), np.full(60, R, F), np.tile(F([[1, 0]]), (60, 1)), np.linspace(0, 2, 60).astype(F)); B = bolts(W, 0, 2, t, q.get("seed", 5), h, w) if q.get("bolts", 1) else None
    if B is not None:
        m, e, z = B; m = m.astype(F) / 255 * al[..., 0]; g2 = cv2.resize(cv2.GaussianBlur(cv2.resize(m, (w // 8, h // 8), interpolation=cv2.INTER_AREA), (0, 0), max(1, min(z, .3 * w) * .06)), (w, h)) * al[..., 0]; out = out + g2[..., None] * 9 * F([255, 160, 80]) * e * .5; out = out * (1 - m * min(1, e * 1.6))[..., None] + F([255, 244, 226]) * (m * min(1, e * 1.6))[..., None]
    return out.clip(0, 255)


RAMP = ([0, .18, .42, .7, 1], F([[120, 48, 6], [205, 112, 20], [250, 186, 80], [255, 236, 190], [255, 255, 252]]))


def spray(im, q, t):
    """A painted storm that streams: everything inside the shape runs outwards from its source, faster the farther it is; two copies half a turn apart take over from one another.
    spray = [x, y] of the source, shape = its outline, speed = how far a drop runs in one turn (natural log of the distance), turn = seconds of one turn."""
    h, w = im.shape[:2]; k = 2 if w > 1200 else 1; ax, ay = q["spray"][0] * w, q["spray"][1] * h; P = np.int32([[x * w / k, y * h / k] for x, y in q["shape"]]); m = np.zeros((h // k, w // k), np.uint8); cv2.fillPoly(m, [P], 255)
    m = cv2.resize(cv2.GaussianBlur(m, (0, 0), w * .012 / k), (w, h)).astype(F)[..., None] / 255; Y, X = np.mgrid[0:h, 0:w].astype(F); T = q.get("turn", .34); s = q.get("speed", .42); o = 0; im = im.astype(F); g = np.clip(m * 1.6 - .5, 0, 1)
    for j in (0, .5):
        p = (t / T + j) % 1; e = math.exp(-s * (p - .5)); u = (1 - abs(2 * p - 1)) ** 3 / ((1 - abs(2 * p - 1)) ** 3 + abs(2 * p - 1) ** 3); sw = .010 * w * np.sin(np.hypot(X - ax, Y - ay) / (w * .045) - t * 21 + j * 9); o = o + u * cv2.remap(im, (ax + (X - ax) * e).astype(F), (ay + (Y - ay) * e + sw * g[..., 0]).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return im * (1 - g) + o * g


def said(im, q, t):
    """An order that is seen: it leaves the mouth as a painted wave with the word riding on it, flies along the way, hits, and what it hits glows and obeys.
    say = the letters, go = [[mouth second, 0], [hit second, 1]], glow = [[x, y, rx, ry] ..] in widths/heights, burn = how long the glow lasts, big = the letters' height in sizes of the way."""
    h, w = im.shape[:2]; t0, t1 = q["go"][0][0], q["go"][-1][0]; im = im.astype(F); burn = q.get("burn", .9)
    if t < t0: return im
    if t >= t1 - .02 and t < t1 + burn and q.get("glow") and q.get("part") != "word":                              # the target takes the word's colour: its own drawing stays readable in it
        u = t - t1; e = np.clip((u + .02) / .05, 0, 1) * np.clip((burn - u) / (burn * .6), 0, 1); Y, X = np.mgrid[0:h, 0:w].astype(F); m = np.zeros((h, w), F); run = .35 + .65 * np.clip((u + .02) / .16, 0, 1); on = q.get('on')
        for x, y, rx, ry in q["glow"]: a = np.arctan2(Y / h - y, X / w - x); r = np.hypot((X / w - x) / (rx * run), (Y / h - y) / (ry * run)) * (1 + .10 * np.sin(5 * a + 9 * t) + .06 * np.sin(11 * a - 13 * t)); m = np.maximum(m, np.clip((1.12 - r) * 3.2, 0, 1))
        if on:
            c = np.zeros((h, w), F)
            for n, x, y, z, px, py in on: O = pic(n); k = z * h / O.shape[0]; c = np.maximum(c, cv2.warpAffine(O[..., 3], F([[k, 0, x * w - px * O.shape[1] * k], [0, k, y * h - py * O.shape[0] * k]]), (w, h), flags=cv2.INTER_AREA) / 255)
            halo = cv2.resize(cv2.GaussianBlur(cv2.resize(c, (w // 8, h // 8), interpolation=cv2.INTER_AREA), (0, 0), w * .0022), (w, h)); im = im + F([255, 160, 60])[None, None] * (halo * (1 - c) * m * e * .55)[..., None]; m = m * c
        l = np.clip((im.max(2) * .5 + im.mean(2) * .5) / 255 * 1.12 * q.get('lum', 1.0) + .06, 0, 1); b = np.dstack([np.interp(l, RAMP[0], RAMP[1][:, i]) for i in range(3)]); m = (m * e * q.get('mix', .9))[..., None]; im = im * (1 - m) + b * m
    if q.get("part") == "glow": return im.clip(0, 255)
    k = dict(q, say=0); k["go"] = q["go"]; L = q.get("long", .55); d = t1 - t0; k["tail"] = [[t0, 0], [t0 + d * L, .001], [t1, q.get('from', .25)], [t1 + .20, .6]]; k.setdefault("dark", .15); k.setdefault("hl", 1.7); k["bolts"] = 0; k["scraps"] = []
    if t < t1 + .15: fade_band = min(1.0, (t1 + .15 - t) / .15); im = im + (band(im.copy(), k, t) - im) * fade_band
    W = way(q["path"], w, h); C, Z, D, U = W; N = len(C) - 1; b = float(np.interp(t, *zip(*q["go"]))); lag = q.get("lag", .16); i = max(0, b - lag * min(1, b * 3)) * N; at = [float(np.interp(i, np.arange(N + 1), v)) for v in (C[:, 0], C[:, 1], Z)]; O = pic(q["say"]); age = t - t0; out = t - t1
    pop = np.interp(age, [0, .07, .12, .18], [.35, 1.16, .97, 1.0]) if out < 0 else 1 + q.get('grow', .22) * min(1, out / .10); fade = 1 if out < q.get('stay', .16) else max(0, 1 - (out - q.get('stay', .16)) / q.get('melt', .12)); hh = at[2] * q.get("big", 1.0) * pop
    if 0 <= out < .6:                                                                   # where it hits, the wave bursts into splinters of itself
        g = np.random.RandomState(q.get("seed", 5) + 77); bits = [pic(x) for x in q.get("scraps", [])]; x1, y1, z1 = C[-1][0], C[-1][1], min(float(Z[-1]), .30 * w)
        for j in range(26 if bits else 0):
            B = bits[j % len(bits)]; a = g.rand() * 2 * math.pi; v = (1.0 + 1.9 * g.rand()) * z1; u = out; r = v * (1 - math.exp(-5.5 * u)) / 1.6; x, y = x1 + math.cos(a) * r, y1 + math.sin(a) * r * .8 + .9 * z1 * u * u; sc = z1 * (.05 + .13 * g.rand() ** 2) * max(0, 1 - u / .6) ** .6 / max(B.shape[:2])
            if sc * max(B.shape[:2]) < 2: continue
            M = cv2.getRotationMatrix2D((B.shape[1] / 2, B.shape[0] / 2), -math.degrees(a) - 40, sc); rr = int(sc * max(B.shape[:2]) * .8 + 3); X0, X1, Y0, Y1 = max(0, int(x) - rr), min(w, int(x) + rr), max(0, int(y) - rr), min(h, int(y) + rr)
            if X1 - X0 < 2 or Y1 - Y0 < 2: continue
            M[:, 2] += [x - B.shape[1] / 2 - X0, y - B.shape[0] / 2 - Y0]; l = cv2.warpAffine(B, M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_AREA); im[Y0:Y1, X0:X1] = im[Y0:Y1, X0:X1] * (1 - l[..., 3:] / 255) + l[..., :3]
    hh = min(hh, .96 * w * O.shape[0] / O.shape[1])      # never wider than the picture: a cut word cannot be read
    if fade > 0 and hh > 4:
        sc = hh / O.shape[0]; O2 = cv2.resize(O, (max(2, int(O.shape[1] * sc)), max(2, int(hh))), interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_LINEAR); a = q.get("lean", 0) + (2.2 * math.sin(38 * age) * max(0, 1 - age / .2)); oh, ow = O2.shape[:2]; pw = int(abs(math.sin(math.radians(a))) * oh + 6); ph = int(abs(math.sin(math.radians(a))) * ow + 6); O2 = np.pad(O2, ((ph, ph), (pw, pw), (0, 0))); oh, ow = O2.shape[:2]
        O2 = cv2.warpAffine(O2, cv2.getRotationMatrix2D((ow / 2, oh / 2), a, 1), (ow, oh)); x0 = float(np.clip(at[0] + q.get("off", [0, 0])[0] * w, ow * .5 - pw, w - ow * .5 + pw)) - ow / 2; y0 = float(np.clip(at[1] + q.get("off", [0, 0])[1] * h, oh * .5 - ph, h - oh * .5 + ph)) - oh / 2
        M = F([[1, 0, x0], [0, 1, y0]]); l = cv2.warpAffine(O2, M, (w, h)); al = l[..., 3] / 255
        if fade < 1: g = np.random.RandomState(3); nz = cv2.resize(g.rand(14, 24).astype(F), (w, h), interpolation=cv2.INTER_CUBIC); c = np.clip((fade * 1.5 - .25 - nz) * 6 + .5, 0, 1); l = l * c[..., None]; al = al * c
        gl = cv2.resize(cv2.GaussianBlur(cv2.resize(al, (w // 8, h // 8), interpolation=cv2.INTER_AREA), (0, 0), max(1, hh * .02)), (w, h))[..., None]; im = im + F([255, 170, 70]) * gl * .45 * (1 - al[..., None]); im = im * (1 - al[..., None]) + l[..., :3]
    return im.clip(0, 255)


def answer(im, q, t):
    """The storm says its word: the letters ride at its head, in front of the cloud; where it comes straight at us they grow with it until they fill the picture.
    no = the letters, nobig = their height in half widths of the storm, nolag = how far behind the head (part of the way), noon = [first second, last second] they are seen."""
    h, w = im.shape[:2]; C, Z, D, U = way(q["path"], w, h); N = len(C) - 1; b = float(np.interp(t, *zip(*q["go"]))) if q.get("go") else 1; on = q.get("noon") or [-9, 99]; t0 = q["go"][0][0] if q.get("go") else 0
    if b <= 0 or t < max(t0, on[0]) or t > on[1]: return im
    i = max(0, b - q.get("nolag", .10)) * N if not q.get("ball") else b * N; x, y, z = [float(np.interp(i, np.arange(N + 1), v)) for v in (C[:, 0], C[:, 1], Z)]; age = t - max(t0, on[0]); hh = min(z * q.get("nobig", 1.25), q.get("nomax", .84) * h) * (1 + .03 * math.sin(2 * math.pi * q.get("breath", (0, .6))[1] * t)) * float(np.interp(age, [0, .08, .14, .2], [.5, 1.12, .97, 1]))
    out = np.clip((on[1] - t) / .10, 0, 1); O = pic(q["no"]); hh = min(hh, .96 * w * O.shape[0] / O.shape[1]); sc = hh / O.shape[0]
    if hh < 5: return im
    ow = O.shape[1] * sc; x = float(np.clip(x, .5 * ow, w - .5 * ow)) if q.get("ball") and ow < w else x; y = float(np.clip(y, .5 * hh, h - .5 * hh)) if hh < h else h / 2; M = cv2.getRotationMatrix2D((O.shape[1] / 2, O.shape[0] / 2), q.get("nolean", 0) + 1.6 * math.sin(29 * age) * max(0, 1 - age / .4), sc); M[:, 2] += [x - O.shape[1] / 2, y - O.shape[0] / 2]
    k = max(1, int(.5 / sc)) if sc < .5 else 1; P = cv2.resize(O, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA) if k > 1 else O; M[:, :2] *= k; l = cv2.warpAffine(P, F(M), (w, h), flags=cv2.INTER_LINEAR) * out; al = l[..., 3:] / 255
    f = .5 + .5 * flick(np.zeros(1), t, q.get("seed", 5) + 3)[0]; gl = cv2.resize(cv2.GaussianBlur(cv2.resize(al[..., 0], (w // 8, h // 8), interpolation=cv2.INTER_AREA), (0, 0), max(1, hh * .016)), (w, h))[..., None]; im = im.astype(F); im = im * (1 - .35 * gl * (1 - al)) + F([255, 90, 150]) * gl * (1 - al) * .55 * f
    br = np.clip((l[..., :3].max(2, keepdims=True) - 150) / 90, 0, 1); return (im * (1 - al) + l[..., :3] * (1 - br * .22 * (1 - f))).clip(0, 255)


def band(im, q, t):
    if _has(q.get("no")): return answer(band(im, dict(q, no=0), t), q, t)
    if q.get("spray"): return spray(im, q, t)
    if _has(q.get("say")): return said(im, q, t)
    key = lambda k, d: float(np.interp(t, *zip(*q[k]))) if q.get(k) else d; b, a = key("go", 1), key("tail", 0)
    if b <= 0 or b - a < .004 or q.get("go") and t < q["go"][0][0]: return im
    if q.get("two"): im = band(im, dict(q, two=0, scraps=[], fat=q.get("fat", 1.0) * 1.16, flow=q.get("flow", 2.6) * .62, turned=1, bolts=0), t); q = dict(q, two=0, dark=0, fat=q.get("fat", 1.0) * .92)
    if q.get("ball"): im = band(im, dict(q, ball=0, scraps=[]), t) if q["ball"] > 1 else im; return front(im, q, t)
    h, w = im.shape[:2]; W = way(q["path"], w, h); C, Z, D, U = W; N = len(C) - 1; T, Hd = pic(q["tex"]), pic(q["head"]) if _has(q.get("head")) else None; fat = q.get("fat", 1.0); Z = Z * F(fat); U = U / F(fat); W = (C, Z, D, U); flow = q.get("flow", 2.6)
    an = np.unwrap(np.arctan2(D[:, 1], D[:, 0])); bend = np.convolve(np.gradient(an) / max(1e-6, float(np.hypot(*(C[1] - C[0])))), np.ones(9) / 9, "same"); out = im.astype(F); parts = q.get("parts", [0, 1]); p = q["path"][0]; inside = 0 < p[0] < 1 and 0 < p[1] < 1; U0, U1 = float(np.interp(a * N, np.arange(N + 1), U)), float(np.interp(b * N, np.arange(N + 1), U)); HL = min(q.get("hl", 2.3), max(.4, U1 - U0)); A = np.zeros((h, w), F)
    for p0, p1 in zip(parts, parts[1:]):
        i0, i1 = max(a, p0) * N, min(b, p1) * N
        if i1 - i0 < .5: continue
        r = strip((h, w), W, i0, i1)
        if r is None: continue
        y, x, f, v, u, z = r; sway = 1 + .09 * np.sin(1.9 * u - 6.1 * t) + .06 * np.sin(4.3 * u - 9.7 * t + 1.3 * np.sign(v)); du = U1 - u; tip = np.clip(du / HL, 0, 1) ** .45 if Hd is None else 1.0; back = np.clip((u - U0 - q.get("rag", 0) * (.5 + .5 * np.sin(6.3 * v + 1) * np.sin(2.6 * v - .4) + .12 * np.sin(17 * v))) / q.get("back", 1.6), 0, 1) ** .7 if (a > 0 and not _has(q.get('lit'))) or inside else 1.0; v2 = v / np.maximum(sway * tip * back, .02); col = np.zeros((len(y), 4), F); near = float(np.median(z)); Q = shrunk(T, near); th, tw = Q.shape[:2]; per = tw / (th / 2.0)
        if q.get("turned"): v2 = -v2; u = u + .47 * per
        tu, tv = (((u - flow * t) % per) / per * tw).astype(F), ((v2 * .5 + .5) * th - .5).astype(F); body = take(Q, tu, tv, True)
        if _has(q.get("lit")): e = flick((u - flow * t) % per, t, q.get("seed", 5) + 7 * int(q.get("turned", 0)))[:, None]; body = body + (take(shrunk(pic(q["lit"]), near), tu, tv, True) - body) * e * np.hstack([np.ones_like(e), .45 + .55 * e, .12 + .88 * e * e, np.ones_like(e)])
        body = body * np.clip((1 - np.abs(v2)) * th * .25, 0, 1)[:, None]; k = np.clip((du - HL * .45) / (HL * .5), 0, 1)
        if Hd is not None:
            G = shrunk(Hd, near); gh, gw = G.shape[:2]; hd = take(G, ((1 - du / HL) * gw).astype(F), ((v2 * .5 + .5) * gh - .5).astype(F), False); nz = .5 + .5 * np.sin(7 * v + 3 * u - 4 * t) * np.sin(3.1 * v - 5 * u); k = np.clip((k - .5 + .5 * (nz - .5)) * 1.9 + .5, 0, 1)[:, None]; col = body * k + hd * (1 - k)
        else: col = body * np.clip(np.minimum(du, 9) * near * .3, 0, 1)[:, None]
        if a > 0 and _has(q.get("lit")) and not inside:                                      # its end is torn into tongues, each with its ink line, never a cut sheet
            tooth = lambda c, o: 1 - np.abs(((v * c + o + .13 * np.sin(2.1 * (U1 - du) + c)) % 1) * 2 - 1); e = U1 - du - U0 - .10 - 1.05 * tooth(1.35, .2 + .3 * t) ** 1.5 - .42 * tooth(3.1, .6 - .5 * t) ** 1.3 - .16 * tooth(6.7, .1); px = near * (U1 - U0 > 0); ed = np.clip(e * px * .5 + .5, 0, 1)[:, None]; ik = np.clip(1 - np.abs(e * px - 2.5) / 3.0, 0, 1)[:, None] * col[:, 3:] / 255; col = col * ed; col[:, :3] = col[:, :3] * (1 - ik) + F([34, 12, 22]) * ik * ed
        if inside: col = col * np.clip((u - U0) * 3.2, 0, 1)[:, None]
        cv = bend[np.clip(f.astype(int), 0, N)] * z * v; col = col * np.clip((.92 - cv) * 6, 0, 1)[:, None]
        if p0 > 0: col = col * np.clip((f - p0 * N) / 3 + 1, 0, 1)[:, None]
        L = np.zeros((h, w, 4), F); L[y, x] = col; al = L[..., 3:] / 255
        hal = cv2.GaussianBlur(cv2.resize(al[..., 0], (w // 8, h // 8), interpolation=cv2.INTER_AREA), (0, 0), max(1, .012 * w * min(1.5, near / (.2 * w)))); out = out * (1 - q.get("dark", .42) * cv2.resize(hal, (w, h)))[..., None]; out = out * (1 - al) + L[..., :3]; A = np.maximum(A * (1 - 0), al[..., 0])
    B = bolts(W, U0, U1, t, q.get("seed", 5), h, w) if q.get("bolts", 1) else None
    if B is not None:
        m, e, z = B; m = m.astype(F) / 255 * A; g = cv2.resize(cv2.GaussianBlur(cv2.resize(m, (w // 4, h // 4), interpolation=cv2.INTER_AREA), (0, 0), max(1, z * .035)), (w, h)) * A; g2 = cv2.resize(cv2.GaussianBlur(cv2.resize(m, (w // 8, h // 8), interpolation=cv2.INTER_AREA), (0, 0), max(1, z * .06)), (w, h)) * A
        out = out + (g[..., None] * 7 + g2[..., None] * 9) * F([255, 160, 80]) * e * .55; out = out * (1 - m * min(1, e * 1.6))[..., None] + F([255, 244, 226]) * (m * min(1, e * 1.6))[..., None]
    for i, s in enumerate(q.get("scraps", [])):                                       # torn from the edge, they fall behind, turn, and are gone
        O = pic(s)
        for j in range(q.get("n", 2)):
            g = np.random.RandomState(97 * i + 13 * j + q.get("seed", 5)); per = 1.1 + .5 * g.rand(); c = t / per + g.rand(); k = math.floor(c); g = np.random.RandomState(int(k) * 7 + 97 * i + 13 * j); u = c - k; sd = g.choice([-1, 1]); un = U0 + (U1 - U0) * (.15 + .8 * g.rand()) + .5 * u; vv = sd * (.75 + 1.0 * u)
            zz = float(np.interp(un, U, Z)); x, y = np.interp(un, U, C[:, 0]) - np.interp(un, U, D[:, 1]) * zz * vv, np.interp(un, U, C[:, 1]) + np.interp(un, U, D[:, 0]) * zz * vv + zz * .5 * u * u; sc = min(zz, .3 * w) * (.08 + .11 * g.rand()) * math.sin(math.pi * min(1, u * 1.02)) ** .5 / O.shape[0]
            if sc * O.shape[0] < 3: continue
            M = cv2.getRotationMatrix2D((O.shape[1] / 2, O.shape[0] / 2), g.rand() * 360 + 150 * u * sd, sc); M[:, 2] += [x - O.shape[1] / 2, y - O.shape[0] / 2]; r = int(sc * max(O.shape[:2]) * .8 + 3); x0, x1, y0, y1 = max(0, int(x) - r), min(w, int(x) + r), max(0, int(y) - r), min(h, int(y) + r)
            if x1 - x0 < 2 or y1 - y0 < 2: continue
            M[:, 2] -= [x0, y0]; l = cv2.warpAffine(O, M, (x1 - x0, y1 - y0), flags=cv2.INTER_AREA if sc > .5 else cv2.INTER_LINEAR); out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - l[..., 3:] / 255) + l[..., :3]
    return out.clip(0, 255)
