"""fx.py: water, rain, light, lightning, speed: drawn in the paintings' own way (flat, ink edge, white core), always tied to the stage, so that it stands in the scene and not on the glass."""
import cv2, numpy as np, math
from puppet import TAU, sm, mix, rnd, VW, VH
def pts_(p): return (np.float64(p) * 16).round().astype(np.int32)
def stroke(m, p, w0, w1, v=255, belly=0.):
    """a brush stroke along p: thick w0 at its start, w1 at its end, with a belly"""
    p = np.float64(p); d = np.gradient(p, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.hypot(*d.T), 1e-6)[:, None]; u = np.linspace(0, 1, len(p)); w = (mix(w0, w1, u) + belly * np.sin(np.pi * u))[:, None] / 2
    cv2.fillPoly(m, [pts_(np.vstack([p + n * w, (p - n * w)[::-1]]))], v, cv2.LINE_AA, 4)
def put(st, m, col, a=1., glow=0., gcol=None, add=False):
    k = m.astype(np.float32) / 255 * a
    if glow > 0:
        q = cv2.resize(m, (st.W // 4, st.H // 4), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; g = cv2.GaussianBlur(q, (0, 0), glow * st.k / 4) * 1.5 + cv2.GaussianBlur(q, (0, 0), glow * st.k / 12) * .8; g = cv2.resize(g, (st.W, st.H), interpolation=cv2.INTER_LINEAR); st.im += np.minimum(g, 1.3)[..., None] * np.float32(gcol or col) * a
    if add: st.im += k[..., None] * np.float32(col)
    else: st.im *= (1 - k)[..., None]; st.im += k[..., None] * np.float32(col)
def new(st): return np.zeros((st.H, st.W), np.uint8)
RN = rnd(5).random((900, 5))
def rain(st, t, n=.6, wind=.16, near=True, col=(255, 226, 190)):
    """three depths; the near drops are long, soft and fast"""
    z = st.cam.z ** .5; ox, oy = -(st.cx - VW / 2) * st.k * .5, -(st.cy - VH / 2) * st.k * .5
    for lay, (cnt, L, w, v, a, blur) in enumerate(((330, 13, 1.0, 1.7, .26, 0), (130, 30, 1.7, 2.6, .34, 0), (16, 95, 4.5, 4.2, .20, 3.2))):
        if lay == 2 and not near: continue
        m = new(st)
        for x, y, c, d, e in RN[lay * 300:lay * 300 + int(cnt * n)]:
            s = v * (.8 + .4 * c); q = (y + t * s) % 1.3; X = ((x + wind * q * .56 + ox / st.W * (1 + lay)) % 1.15 - .07) * st.W; Y = (q - .15) * st.H + oy * .2; l = L * st.k * z * (.6 + .8 * d); cv2.line(m, (int(X * 16), int(Y * 16)), (int((X + wind * l) * 16), int((Y + l) * 16)), int(130 + 125 * e), max(1, round(w * st.k * z * .8)), cv2.LINE_AA, 4)
        if blur: m = cv2.GaussianBlur(m, (0, 0), blur * st.k)
        put(st, m, col, a, add=True)
def pats(st, t, P0, P1, n=26, seed=1, d=.6, size=1.):
    """rain hitting the planks: small crowns between the two lines P0 (far) and P1 (near)"""
    R = rnd(seed).random((n, 4)); m = new(st); k = st.k * st.cam.z * size
    for a, b, c, e in R:
        q = (t * 2.6 + c * 3) % 1; j = int(t * 2.6 + c * 3); a = (a + j * .37) % 1; b = (b + j * .61) % 1; p = mix(np.float64(P0[0]), np.float64(P0[1]), a); r = mix(np.float64(P1[0]), np.float64(P1[1]), a); x, y = st.to(mix(p, r, b), d); s = (2 + 5 * b) * k * (.3 + q); al = int(210 * (1 - q)); cv2.ellipse(m, (int(x), int(y)), (max(1, int(s)), max(1, int(s * .28))), 0, 0, 360, al, max(1, int(.7 * k)), cv2.LINE_AA)
        if q < .5:
            for w in (-1, 1): cv2.line(m, (int(x), int(y)), (int(x + w * s * .7), int(y - s * 1.1)), al, max(1, int(.8 * k)), cv2.LINE_AA)
    put(st, m, (255, 235, 205), .7)
_u = np.linspace(0, 1, 15); _r = np.where(_u < .8, (_u / .8) ** 1.5, np.sqrt(np.maximum(0, 1 - ((_u - .8) / .2) ** 2))); TEAR = np.vstack([np.stack([_u, _r], 1), np.stack([_u, -_r], 1)[::-1]])
class Spray:
    """a splash: drops with an ink-blue edge and a white core, thrown from a line, each with its own weight"""
    def __init__(s, n, seed, a, b, v=(150, 420), up=(.2, 1.), spread=60, g=620, size=(1.2, 5.), life=(.5, 1.2), over=.12, fan=0.):
        r = rnd(seed); u = r.random(n); s.p = mix(np.float64(a)[None], np.float64(b)[None], u[:, None]); sp = r.uniform(*v, n) * r.random(n) ** .35; an = np.radians(r.normal(0, spread, n) + fan * (u - .5) * 2); s.v = np.stack([np.sin(an) * sp, -np.cos(an) * sp * r.uniform(*up, n)], 1); s.g = g; s.z = r.uniform(size[0] ** .5, size[1] ** .5, n) ** 2; s.l = r.uniform(*life, n); s.t = r.random(n) * over
    def draw(s, st, t, d=.6, edge=(120, 62, 18), core=(255, 246, 228), add=False, scale=1.):
        if t < 0 or t > s.l.max() + s.t.max(): return
        m, c = new(st), new(st); k = st.k * st.cam.z * scale
        q = t - s.t; ok = (q > 0) & (q < s.l); P = s.p + s.v * q[:, None] + np.float64([0, .5]) * s.g * (q ** 2)[:, None]; V = s.v + np.float64([0, 1]) * s.g * q[:, None]; A = st.to(P, d); B = st.to(P - V * np.minimum(q, .062)[:, None], d)
        for i in np.where(ok)[0]:
            f = 1 - (q[i] / s.l[i]) ** 2; w = min(s.z[i] * .62, 2.6) * k * (.35 + .65 * f)
            if w < .5: continue
            a, b = A[i], B[i]
            if not (-50 < a[0] < st.W + 50 and -50 < a[1] < st.H + 50): continue
            n = a - b; ln = np.hypot(*n); ln, n = (ln, n / ln) if ln > 1e-6 else (1e-6, np.float64([0, 1])); w *= .8; ln = min(ln, 7 * w); o = np.float64([-n[1], n[0]])
            def drop(r): L = ln + r; z = L * (1 - TEAR[:, 0]); return pts_(a + n * r * .6 - n * z[:, None] + o * (TEAR[:, 1] * r)[:, None])      # one drop, one shape: a thin tail that swells into a round head
            if w > 1.3: cv2.fillPoly(m, [drop(w + .9 * k)], 255, cv2.LINE_AA, 4)
            cv2.fillPoly(c, [drop(max(w, .7))], 255, cv2.LINE_AA, 4)
        if edge is not None: put(st, m, edge, .42)
        put(st, c, core, .95, add=add)
def falls(st, P, t, L, seed=2, d=.6, wide=7., op=.92, speed=5.):
    """water that hangs from something and pours: P points under it, L length (units)"""
    if L < 3: return
    R = rnd(seed).random((len(P), 4)); m, c = new(st), new(st); k = st.k * st.cam.z
    for (x, y), (a, b, e, f) in zip(P, R):
        l = L * (.45 + .75 * a); q = np.linspace(0, 1, 14); xs = x + 1.1 * np.sin(q * 4 - t * speed * 2 + b * 9) * q; ys = y - 4 + l * q; A = st.to(np.stack([xs, ys], 1), d); w = wide * (.35 + .9 * e) * k; stroke(m, A, w + 2.4 * k, 1.5 * k, belly=w * .25); stroke(c, A, w * .55, .5 * k, belly=w * .1)
        for j in range(3):
            z = (t * (1.1 + .5 * f) + j / 3 + b) % 1; h = st.to(np.float64([x + 3 * math.sin(j * 5 + b * 9), y + l * (.8 + .9 * z * z)]), d); cv2.circle(c, (int(h[0]), int(h[1])), max(1, int((2.6 - 1.6 * z) * k * (.5 + e))), int(255 * (1 - z)), -1, cv2.LINE_AA)
    put(st, m, (196, 122, 46), op); put(st, c, (255, 240, 214), op)
def foam(st, a, b, t, h, seed=3, d=.6, n=26):
    """a boiling white edge between two points: where something stands in the water"""
    if h < 1: return
    a, b = np.float64(a), np.float64(b); R = rnd(seed).random((n * 3, 5)); m, c = new(st), new(st); k = st.k * st.cam.z
    for u, v, w, z, y0 in R:      # little licks of white that jump up where the water beats against it, never a row of beads
        q = (t * (1.3 + 1.2 * z) + v) % 1; p = mix(a, b, u) + (0, h * (.7 * y0 - .2)); L = h * (.35 + 1.1 * w) * math.sin(q * math.pi); s_ = (u - .5) * 1.1 * L + 2 * math.sin(v * 30); A = st.to(np.stack([p + (-1.2 * h * w * .5, 1.5), p + (s_ * .4, -L * .55), p + (s_, -L)]), d); W = h * (.16 + .22 * w) * k; stroke(m, A, W + 1.6 * k, 1.2 * k); stroke(c, A, W, .3 * k)
    put(st, m, (170, 104, 38), .5); put(st, c, (255, 244, 224), .9); return
    for i, (u, v, w, z, _) in enumerate(R):
        q = (t * (1.6 + z) + v) % 1; p = mix(np.float64(a), np.float64(b), (i + .5) / n + .02 * math.sin(t * 6 + v * 9)) + (0, -h * .5 * math.sin(q * math.pi) * w); r = h * (.35 + .5 * w) * (1 - .35 * q); x, y = st.to(p, d); cv2.ellipse(m, (int(x), int(y)), (int((r * 1.35 + 1.5) * k), int((r * .7 + 1.5) * k)), 0, 0, 360, 255, -1, cv2.LINE_AA); cv2.ellipse(c, (int(x), int(y - r * .12 * k)), (int(r * 1.2 * k), int(r * .55 * k)), 0, 0, 360, 255, -1, cv2.LINE_AA)
    put(st, m, (190, 118, 44), .9); put(st, c, (255, 244, 224), .95)
def blast(st, at, t, dirs=(20, 160), n=26, r0=40, r1=520, seed=4, d=.55, col=(255, 244, 226), op=.55, w=5., bend=.25):
    """a roar or a gust: tapered strokes that run outward"""
    R = rnd(seed).random((n, 5)); m = new(st); k = st.k * st.cam.z
    for a, b, c, e, f in R:
        q = (t * (1.7 + .9 * b) + c) % 1; an = math.radians(mix(dirs[0], dirs[1], (a + .13 * int(t * (1.7 + .9 * b) + c)) % 1)); ra = mix(r0, r1, q ** .8); L = (40 + 150 * e) * (.3 + q); s = np.linspace(0, 1, 10); r = ra + L * s; aa = an + bend * (f - .5) * s * 2 + .02 * np.sin(s * 9 + t * 20); p = np.stack([at[0] + np.cos(aa) * r, at[1] + np.sin(aa) * r * .8], 1); stroke(m, st.to(p, d), .3 * k, .3 * k, int(255 * math.sin(math.pi * min(1, q * 1.05))), belly=w * k * (.3 + .8 * e))
    put(st, m, col, op)
def gale(st, at, t, dirs=(10, 170), n=60, r0=50, r1=900, seed=4, d=.6, size=1., col=(255, 246, 230)):
    """what a roar throws at us: drops that fly out from the mouth, longer and bigger the nearer they come"""
    R = rnd(seed).random((n, 5)); m = new(st); k = st.k * st.cam.z
    for a, b, c, e, f in R:
        s = t * (1.5 + 1.1 * b) + c; q = s % 1; an = math.radians(mix(dirs[0], dirs[1], (a + .37 * int(s)) % 1)); g = q ** 1.7; r = mix(r0, r1, g); L = (10 + 74 * g) * (.6 + .8 * e); u = np.float64([math.cos(an), .82 * math.sin(an)]); p = np.float64(at) + u * r + (0, 40 * g * g); A = st.to(np.stack([p, p + u * L * .5, p + u * L]), d + .4 * g); stroke(m, A, .4, .5 * k, int(255 * min(1, q * 5) * (.55 + .45 * f)), belly=(.7 + 3.4 * g * (.4 + f)) * size * k)
    put(st, m, col, .85)
def lines_to(st, at, a, n=70, seed=0, r=(.42, 1.1), col=(8, 6, 10)):
    """speed lines that run to a point of the frame (at in frame shares)"""
    R = rnd(seed).random((n, 3)); m = new(st); c = np.float64([at[0] * st.W, at[1] * st.H])
    for u, v, w in R: an = TAU * u; d = np.float64([math.cos(an), math.sin(an)]); n_ = np.float64([-d[1], d[0]]); q = c + d * st.W * mix(r[0], r[0] + .3, v); e = c + d * st.W * r[1]; h = (2 + 9 * w) * st.k; cv2.fillPoly(m, [pts_([q, e + n_ * h, e - n_ * h])], 255, cv2.LINE_AA, 4)
    put(st, m, col, a)
def ring(st, c, r, flat, w, a, d=.6, col=(150, 232, 255), gcol=(40, 160, 255), front=None, rot=0.):
    """a hoop of light lying in the scene; front: True only its near half, False only the far one"""
    if a <= .01 or r < 1: return
    th = np.linspace(0, TAU, 121) if front is None else (np.linspace(0, math.pi, 61) if front else np.linspace(math.pi, TAU, 61)); p = np.stack([c[0] + r * np.cos(th), c[1] + r * flat * np.sin(th)], 1); m = new(st); cv2.polylines(m, [pts_(st.to(p, d))], front is None, 255, max(1, int(w * st.k * st.cam.z)), cv2.LINE_AA, 4); put(st, m, col, a, glow=16, gcol=gcol)
def zig(a, b, seed, amp=.12, n=5):
    r = rnd(seed); p = [np.float64(a), np.float64(b)]
    for i in range(n):
        q = [p[0]]
        for x, y in zip(p, p[1:]): d = y - x; q += [(x + y) / 2 + np.float64([-d[1], d[0]]) * r.normal(0, amp), y]
        p = q; amp *= .92
    return np.float64(p)
def bolt(st, a, b, seed, w=5., op=1., d=.5, col=(255, 250, 240), gcol=(255, 170, 60), amp=.12, twigs=3, glow=14, n=5):
    m = new(st); p = zig(a, b, seed, amp, n); k = st.k * st.cam.z; stroke(m, st.to(p, d), w * k, w * k * .35); r = rnd(seed + 99)
    for i in range(twigs): j = int(r.integers(4, len(p) - 4)); e = p[j] + (p[-1] - p[0]) * r.uniform(.1, .28) + np.hypot(*(p[-1] - p[0])) * r.normal(0, .16, 2); stroke(m, st.to(zig(p[j], e, seed + i + 7, amp, 4), d), w * .5 * k, .4 * k)
    put(st, m, col, op, glow=glow, gcol=gcol)
def flash(st, a, col=(255, 244, 230), at=None, r=.42, d=.66):
    """a burst of light. at = where it comes from, in units: bright there, falling off over the painting, and the corners of a dark night stay dark; without it one even veil (lightning over everything)"""
    if a <= .004: return
    if at is None: st.im *= 1 - .7 * a; st.im += np.float32(col) * a; return
    c = st.to(at, d); q = ((st.gx * st.W - c[0]) ** 2 + (st.gy * st.H - c[1]) ** 2) / (r * st.W) ** 2; w = (a * (.45 * np.exp(-14 * q) + .55 / (1 + 5 * q) ** 2)).astype(np.float32)[..., None]
    st.im += st.im * (1.5 * w) * (np.float32(col) / 255); st.im += np.float32(col) * w * (1 - .55 * np.clip(st.im / 255, 0, 1))      # what is painted there lights up in its own colour first, then the glow lies over it
def grade(st, mul=(1, 1, 1), vig=.32):
    if not hasattr(st, "vg"): x, y = st.gx - .5, st.gy - .5; st.vg = sm((np.sqrt(x * x + .8 * y * y) - .30) / .42).astype(np.float32)[..., None]
    st.im *= np.float32(mul) * (1 - vig * st.vg)
def bloom(st, a=.16, th=205):
    q = cv2.resize(st.im, (st.W // 6, st.H // 6), interpolation=cv2.INTER_AREA); q = np.clip(q - th, 0, 62) * 4; q = cv2.GaussianBlur(q, (0, 0), 3.2 * st.k); st.im += cv2.resize(q, (st.W, st.H), interpolation=cv2.INTER_LINEAR) * a
def shade(st, f, a): st.im *= 1 - a * f[..., None]
def ell(st, c, rx, ry, d=.5, soft=.35):
    """a soft round weight on the frame, placed in the scene"""
    x, y = st.to(np.float64(c), d); k = st.k * st.cam.z; q = np.sqrt(((st.gx * st.W - x) / (rx * k)) ** 2 + ((st.gy * st.H - y) / (ry * k)) ** 2); return sm((1 + soft - q) / (2 * soft)).astype(np.float32)
