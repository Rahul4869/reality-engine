"""FIVE MORE PIECES AT THE SCALE OF THE SKY: a wall of water that stands still, a knee through the clouds, falling swords, golden snow, a face whose mouth tears open. See docs/CURRENT/SYSTEM.md."""
# they are called by whatifs/skyfx.py like the others: {"piece": "wave" | "knee" | "swords" | "snow" | "mouth", ...}; colours are blue, green, red
import math
import cv2, numpy as np
from whatifs.skyfx import box, F, INK, col, glow, lay, look, mix, noise, out3, puff, shaped, sm, xy


def shifted(m, dx, dy): h, w = m.shape; return cv2.warpAffine(m, np.float32([[1, 0, dx * w], [0, 1, dy * w]]), (w, h), borderMode=cv2.BORDER_REPLICATE)


def wave(im, q, t):
    """A wall of water as high as the towers of a city. stop: at that second it stands, leans one breath farther, and from then on only trembles."""
    h, w = im.shape[:2]; X, Y = xy(im); hw = h / w; T = q.get("stop", 99); u = min(t, T) + .16 * out3((t - T) / .5) * (t > T); base = q.get("base", .86) * hw; tall = q.get("tall", .70) * hw * (.55 + .45 * out3(u / q.get("grow", 1.6))); C = [col(*c) for c in q.get("tones", [[74, 34, 8], [138, 84, 18], [196, 150, 52], [226, 206, 132]])]
    x1 = X; n = lambda s, a, b, e=2.2: look(noise(s, e), a, b)
    crest = base - tall * (.90 + .20 * n(71, X * .55 + .06 * u, np.zeros_like(X) + .3) + .10 * np.sin(X * 4 + 1)); v = np.clip((Y - crest) / np.maximum(base - crest, .01), -.5, 1.2); body = sm((Y - crest) * w / 3) * (Y < base + .02)
    flow = u * .55; side = (x1 - .5) * (.75 + .5 * np.clip(v, 0, 1)); a = n(72, side * 1.5 + .05 * n(73, side * 2, v * .6), v * .22 + flow * .4); b = n(74, side * 5, v * .30 + flow * .8, 2.0); st = a * .6 + b * .4
    c = mix(C[2], C[0], sm((v - .16) / .62)[..., None]); c = lay(c, sm((st - .54) / .03) * (1 - .55 * sm(v)), mix(C[3], C[1], sm((v - .12) / .5)[..., None])); c = lay(c, sm((.36 - st) / .03) * .75, C[0] * .72); lace = np.abs(n(75, side * 3.2, v * .8 + flow, 1.9) - .5); c = lay(c, sm((.016 + .016 * (1 - v) - lace) / .008) * sm((.9 - v) / .4) * .85, C[3] * 1.05)
    lip = .085 + .10 * n(76, side * 2.2 + .3, np.zeros_like(X) + .1 + .05 * u) + .075 * sm((n(77, side * 8, np.zeros_like(X) + .5 + .08 * u, 1.7) - .45) / .2); under = np.exp(-np.maximum(v - lip, 0) / .10) * (v > lip); c = c * (1 - .62 * under)[..., None]
    f1 = n(78, side * 3 + .02 * u, v * 1.1 - flow * .5, 2.0); f2 = n(78, side * 3 + .02 * u + .010, v * 1.1 - flow * .5 + .016, 2.0); fl = (f1 - f2) * 9 + .35 - 2.4 * v; foam = mix(mix(col(170, 112, 62), col(232, 200, 160), sm((fl + .12) / .06)[..., None]), col(255, 252, 246), sm((fl - .22) / .06)[..., None]); isf = sm((lip - v) / .008); c = lay(c, isf, foam); c = lay(c, sm(1 - np.abs(v - lip) / .010) * .9, INK)
    im = lay(im, body, c); im = lay(im, sm(1 - np.abs(Y - crest) * w / 3) * (Y < base) * .9, INK); im = glow(im, isf * body * sm((fl - .1) / .2), col(255, 236, 200), .012, .22)
    mist = np.exp(-np.abs(Y - base) / .030) * (.55 + .7 * n(79, X * 1.5 + .03 * t, Y * 2 - .02 * t)); im = lay(im, np.clip(mist * q.get("mist", 1), 0, 1), col(250, 238, 214)); g = np.random.RandomState(8); o = np.zeros((h, w), np.uint8)
    for i in range(int(q.get("drops", 150))):
        x0 = g.rand() * 1.1 - .05; p = (u * (.5 + .5 * g.rand()) + g.rand()) % 1; xi = int(np.clip(x0, 0, .999) * w); y0 = float(crest[0, xi]); x = x0 + (g.rand() - .5) * .10 * p; y = y0 + .02 - .10 * p * (.4 + g.rand()) + .13 * p * p; r = (.0009 + .0036 * g.rand() ** 3) * w; cv2.ellipse(o, (int(x * w * 16), int(y * w * 16)), (int(r * 16), int(r * (1 + (0 if t > T else .8)) * 16)), 0, 0, 360, 255, -1, cv2.LINE_AA, 4)
    m = o.astype(F) / 255; return lay(lay(im, np.clip(m - shifted(m, .0012, .0012), 0, 1) * .8, col(170, 110, 60)), np.minimum(m, shifted(m, .0009, .0009)), col(255, 250, 240))


def plate(im, w, parts, tone, a, b, C, trim, ink=1.0, n=None):
    """One plate of armour in three flat tones: a = across (-1 left .. 1 right), b = down; trim is the band of gold at its lower edge."""
    h = im.shape[0]; m = shaped(w, h, parts); l = -.62 * a - .35 * b + tone + (0 if n is None else (n - .5) * .5); c = mix(mix(C[0], C[1], sm((l + .20) / .03)[..., None]), C[2], sm((l - .34) / .03)[..., None]); c = lay(c, sm(1 - np.abs(l - .62) / .05) * .8, C[2] * 1.35)
    if trim: r = np.clip(m - shifted(m, 0, -trim), 0, 1); c = lay(c, r, mix(col(24, 70, 128), col(96, 196, 246), sm((l + .05) / .04)[..., None])); c = lay(c, np.clip(shifted(r, 0, -.0016) - r, 0, 1) * m, INK)
    im = lay(im, m, c); e = np.abs(cv2.GaussianBlur(m, (0, 0), .0011 * w * ink) - .5); return lay(im, sm((.40 - e) / .2) * .95, INK), m


def stones(im, q, z, C):
    """Broken blocks on their way up and down again, each in a lit and a dark tone."""
    h, w = im.shape[:2]; g = np.random.RandomState(q.get("seed", 21)); x0, y0 = q["at"][0], q["at"][1] * h / w
    for _ in range(q["stones"]):
        sg = 1 if g.rand() < .5 else -1; vx, vy = sg * (.04 + .34 * g.rand() ** 1.4), .16 + .42 * g.rand(); r = .004 + .017 * g.rand() ** 2.5; x = x0 + sg * q.get("free", .1) * g.rand() + vx * z; y = y0 - vy * z + .36 * z * z; a = 6.283 * g.rand() + (3 + 5 * g.rand()) * sg * z; n = 5 + int(3 * g.rand()); p = [(math.cos(a + 6.283 * i / n) * r * k, math.sin(a + 6.283 * i / n) * r * k) for i, k in enumerate(.7 + .5 * g.rand(n))]
        if y > y0 + .02: continue
        full = shaped(w, h, [[((x + c) * w, (y + s) * w) for c, s in p]]); lit = shaped(w, h, [[((x + c * .8 - r * .12) * w, (y + s * .55 - r * .30) * w) for c, s in p]]) * full; rim = shaped(w, h, [[((x + c * 1.16) * w, (y + s * 1.16) * w) for c, s in p]]); im = lay(im, rim, INK); im = lay(im, full, C[0] * .62); im = lay(im, lit, C[1])
    return im


def dust(im, q, t):
    """Dust thrown by a blow: soft round clouds that swell and slow down, small hard bits before them with their trails, lit from the blow: {at, t0, h, free, stones, tones, half}."""
    h, w = im.shape[:2]; z = t - q["t0"]; H = q.get("h", 1)
    if z <= 0 or not H: return im
    C = [col(*c) for c in q.get("tones", [[92, 74, 70], [150, 130, 122], [214, 198, 186]])]; x0, y0 = q["at"][0] * w, q["at"][1] * h; free = q.get("free", .1)
    out = im.astype(F).copy(); fire = col(120, 205, 255); flash = math.exp(-z / .09)
    big = max(w, h)      # sizes: in an upright picture dust measured by the width was a few specks at a being's feet
    R = .09 * H * big
    if flash > .03:      # the blow lights what is near it
        a0, a1, b0, b1 = max(0, int(x0 - R)), min(w, int(x0 + R) + 1), max(0, int(y0 - R * .6)), min(h, int(y0 + R * .6) + 1)
        if a1 > a0 and b1 > b0:
            d = np.hypot(np.arange(a0, a1, dtype=F)[None, :] - x0, (np.arange(b0, b1, dtype=F)[:, None] - y0) / .6) / R
            out[b0:b1, a0:a1] += fire * (sm(1 - d) * .5 * flash)[..., None]
    for far in (True, False):
        name = "far" if far else "near"
        if q.get("half", name) != name: continue
        g = np.random.RandomState(q.get("seed", 31) + far); clouds = []
        for i in range(11 if far else 15):
            sg = 1 if i % 2 else -1; a, g1, g2, g3 = g.rand(4)
            swell = 1 - math.exp(-z / .1); run = 1 - math.exp(-z / .18)      # quick at first, then they slow
            x = x0 + sg * (free * (.1 + .6 * g1) + (.02 + .26 * a) * run) * w
            y = y0 - H * (.17 if far else .075) * (1 - .5 * a) * (.35 + .85 * g2) * big * run * (1 - .85 * float(sm((z - .55) / 1.2)))
            r = H * big * (.038 if far else .032) * (.55 + .9 * g3) * (.45 + .55 * swell) * (1 - .5 * float(sm((z - 1.2) / 1.1)))
            clouds.append((y - r * .4, x, r, (.75 if far else .92) * (1 - float(sm((z - .65 - .5 * g1) / 1.1)))))
        dark, lit = (mix(C[0], C[2], .65), mix(C[2], col(255, 255, 255), .2)) if far else (mix(C[0], C[2], .35), C[2])      # close tones: with a dark side each puff read as a ball
        for y, x, r, a in sorted(clouds):
            near = 1 - float(sm(abs(x - x0) / (.3 * w)))      # the warm light of the blow is strongest close to it
            puff(out, x, y, r, a, dark, mix(lit, fire, max(.6 * flash, .65 * near)), x0, y0 - r)
    if q.get("half") != "far":      # hard bits fly before the clouds
        g = np.random.RandomState(q.get("seed", 31) + 7); fade = 1 - float(sm((z - 1.0) / .5))
        for i in range(int(q.get("stones", 14))):
            sg = 1 if i % 2 else -1; v, u, s, turn = g.rand(4)
            vx, vy = .18 + .42 * v, .12 + .3 * u; down = 2 * vy / .95; lie = (g.rand() - .35) * .04 * w      # each comes to rest on its own spot of the ground, not on one ruled line
            def at(e): e = min(e, down); return x0 + sg * (free * (1.25 + .7 * v) + vx * (1 - math.exp(-e / .3)) * .42) * w, y0 - (vy * e - .475 * e * e) * w + lie * e / down
            if fade <= 0: break
            p, was = at(z), at(max(0.0, z - .05)); r = max(2.6, big * H * (.004 + .007 * s * s)) * (.4 + .6 * fade); spin = turn * 6.283 + 9 * min(z, down) * sg
            cv2.line(out, (int(was[0] * 8), int(was[1] * 8)), (int(p[0] * 8), int(p[1] * 8)), mix(C[1], fire, .45 * flash + .2).tolist(), max(1, int(r * .5)), cv2.LINE_AA, 3)
            pts = np.array([[p[0] + math.cos(spin + j * 1.2566) * r * (1.25 if j % 2 else .85), p[1] + math.sin(spin + j * 1.2566) * r * (1.25 if j % 2 else .85)] for j in range(5)])
            cv2.fillConvexPoly(out, np.int32(pts * 8), (C[0] * .5).tolist(), cv2.LINE_AA, 3)
            to = np.array([x0 - p[0], y0 - p[1]]); to /= np.linalg.norm(to) + 1e-6
            cv2.fillConvexPoly(out, np.int32(((pts - p) * .55 + p + to * r * .4) * 8), mix(C[2], fire, flash * .7).tolist(), cv2.LINE_AA, 3)
    return out


def puffs(im, q, z, C, far, X, Y):
    """One depth of the dust: torn balls that burst away to both sides, climb, fall back and thin out."""
    h, w = im.shape[:2]; K = 2 if w < 1400 else 1; g = np.random.RandomState(q.get("seed", 31) + far); x0, yb = q["at"][0], q["at"][1] * h / w; H, free = q.get("h", 1), q.get("free", .1); N = 46 if far else 60; T = np.zeros((h * K, w * K), np.uint8); B = []
    for _ in range(N):
        sg = 1 if g.rand() < .5 else -1; a = g.rand(); v = (.10 + (.62 if far else .74) * a ** 1.15); x = x0 + sg * (free * (.5 + .6 * g.rand()) + v * out3(z / (1.1 + .9 * a))); up = H * (.21 if far else .10) * (1 - .55 * a) * (.35 + .85 * g.rand()); y = yb - up * out3(z / .38) * (1 - .86 * float(sm((z - .45 - .15 * a) / 1.15))); r = H * (.052 if far else .046) * (.45 + .9 * g.rand()) * (.30 + .70 * out3(z / .30)) * (1 - .92 * float(sm((z - .75 - .9 * g.rand()) / 1.0))); B.append((y - r, x, y, r))
    for _, x, y, r in sorted(B):                                                                               # the higher ones stand behind
        for k, ox, oy, s in ((1, 0, 0, 1.0), (2, -.10, -.16, .80), (3, -.24, -.40, .42)):
            if r > .0012: cv2.circle(T, (int((x + ox * r) * w * K), int((y + oy * r) * w * K)), max(1, int(r * s * w * K)), k, -1)
    b = box(T)
    if b is None: return im
    k = .030 * H ** .5; e = int((.9 * k + .003) * w) + 3; b = tuple(slice(max(0, s.start // K - e), min(m, s.stop // K + e)) for s, m in zip(b, (h, w))); X, Y, whole, im = X[b], Y[b], im.copy(), im[b]
    R = lambda i, u, v, e: look(noise(i, 3.0), X * u, Y * v + .11 * z) + e * (look(noise(i + 3, 2.3), X * u * 1.6 + .06 * z, Y * v * 1.6) - .5); n, n2, f = R(83, 3.4, 3.4, .75), R(84, 3.4, 3.4, .75), R(85, 2.6, 3.8, .30); mx, my = ((X + k * (n - .5)) * w * K - .5).astype(F), ((Y + k * (n2 - .5)) * w * K - .5).astype(F); at = lambda i: cv2.remap((T >= i).astype(F), mx, my, cv2.INTER_LINEAR); hole = sm((f - .10 - .30 * float(sm((z - .15) / 1.5)) - .9 * np.clip(yb - Y, 0, .3)) / (6 / w)); foot = sm((yb + .012 + .02 * (n - .5) - Y) * w / 3); m = [at(i) * hole * foot for i in (1, 2, 3)]
    ink = cv2.dilate(m[0], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(1, round(.0011 * w)) + 1,) * 2)); im = lay(im, ink * (.45 if far else .85), INK); im = lay(im, m[0], C[0]); im = lay(im, m[1], C[1]); whole[b] = lay(im, m[2], C[2]); return whole


def knee(im, q, t):
    """An armoured knee as large as a mountain: it comes down through the clouds between t0 and t1, strikes, and the dust runs away from it on both sides."""
    h, w = im.shape[:2]; X, Y = xy(im); hw = h / w; T0, T1 = q["t0"], q["t1"]; s = q.get("size", .30); x0 = q.get("at", [.5, .82])[0]; yb = q.get("at", [.5, .82])[1] * hw; k = np.clip((t - T0) / (T1 - T0), 0, 1); y0 = yb - (1 - k ** 1.7) * (hw + s * .6); z = t - T1; y0 += .010 * math.exp(-max(0, z) * 9) * math.sin(60 * max(0, z)) + (.012 * out3(z / .3) if z > 0 else 0); P = lambda a, b: ((x0 + a * s) * w, (y0 - b * s) * w)
    C = [col(*c) for c in q.get("tones", [[52, 34, 34], [98, 70, 66], [158, 124, 112]])]; A, B = (X - x0) / s, (y0 - Y) / s; n = look(noise(81, 1.8), A * .35, B * .35); arc = lambda cx, cy, rx, ry, g0, g1, N=18: [P(cx + rx * math.cos(math.radians(g)), cy + ry * math.sin(math.radians(g))) for g in np.linspace(g0, g1, N)]
    im, _ = plate(im, w, [[P(-.46, .30), P(.46, .30), P(.40, -.02), P(.10, -.16), P(-.10, -.16), P(-.40, -.02)]], -.42, A / .46, 0 * A, C, 0, n=n)
    for sg in (-1, 1): im, _ = plate(im, w, [[P(sg * .34, .72), P(sg * .66, .92), P(sg * .84, .74), P(sg * .80, .44), P(sg * .62, .22), P(sg * .36, .20)]], .05 * -sg, (A - sg * .6) / .3 * .7 + sg * .3, np.zeros_like(A), C, .034 * s, n=n)
    for i in range(7): r = .47 + .045 * i; lo = .74 + .30 * i; im, _ = plate(im, w, [arc(0, lo, r, .17, 180, 360) + [P(r * 1.02, lo + .62), P(-r * 1.02, lo + .62)]], .04 - .015 * i, A / r, np.zeros_like(A), C, .040 * s, n=n)
    cop = [arc(0, .46, .50, .46, 0, 180) + [P(-.47, .22), P(-.30, -.02), P(0, -.20), P(.30, -.02), P(.47, .22)]]; im, m = plate(im, w, cop, .10, A / .5, (.46 - B) * .8, C, .05 * s, 1.5, n); ridge = [[P(0, .93), P(.062, .50), P(0, -.20), P(-.062, .50)]]; im, _ = plate(im, w, ridge, .22, A / .07, 0 * A, C, 0)
    for i in range(9): g = math.radians(200 + 17.5 * i); p = (P(.41 * math.cos(g), .44 + .40 * math.sin(g))); r = .017 * s * w; cv2.circle(im, (int(p[0]), int(p[1])), max(1, int(r)), INK.tolist(), -1, cv2.LINE_AA); cv2.circle(im, (int(p[0] - r * .25), int(p[1] - r * .25)), max(1, int(r * .62)), (120, 205, 248), -1, cv2.LINE_AA)
    d = np.clip((y0 - Y) / (hw * .95), 0, 1); near = sm((np.abs(A) - .62) / .12) * sm((1.35 - np.abs(A)) / .4); wisp = look(noise(82, 2.2), X * 1.1 + .2, Y * 1.1 + .55 * min(t, T1 + .3)); veil = sm((wisp - .60 + .28 * d + (near - 1) * 1.2) / .03) * sm(d / .25); im = lay(im, veil * .9, mix(*[col(*v) for v in q.get("cloud", [[150, 100, 58], [236, 214, 184]])], sm((wisp - .72 + .2 * d) / .04)[..., None]))
    return dust(im, {"at": [x0, yb / hw], "t0": T1, "h": q.get("dust", 1), "free": s}, t)


def swords(im, q, t):
    """Ten thousand swords: they drop point down, strike the ground in a wave from the front to the horizon, stand, and ring."""
    h, w = im.shape[:2]; hw = h / w; H = q.get("horizon", .52) * hw; g = np.random.RandomState(q.get("seed", 6)); N = q.get("n", 2600); f = q.get("tilt", .62); S = []; T0, sp = q["t0"], q.get("spread", 1.1)
    for i in range(N): z = math.sqrt(1.15 + g.rand() * q.get("deep", 15) ** 2); x = (g.rand() - .5) * 1.25 * z; S.append((z, x, g.rand(5), i))
    for z, x, r, i in sorted(S, key=lambda a: -a[0]):
        T = T0 + .35 + sp * (.55 * min(1, z / 12) + .45 * r[0]); L = q.get("long", .34) * (.85 + .3 * r[1]); u = T - t; y = max(0, u) * 3.2 + 2.2 * max(0, u) ** 2
        if y / z > 1.4: continue
        an = (r[2] - .5) * .34 + (0 if u > 0 else .16 * math.exp(5 * u) * math.sin(-70 * u + i)); c, s = math.cos(an), math.sin(an); K = w / z; ox, oy = (.5 + x / z) * w, (H + f / z) * w - y * K; Q = lambda a, b: (int((ox + (a * c + b * s) * L * K) * 16), int((oy - (b * c - a * s) * L * K) * 16)); dim = min(1, z / 12); far = col(*q.get("far", [150, 104, 74])); t3 = [mix(col(*v), far, dim * .75).tolist() for v in ([122, 92, 78], [236, 222, 206], [44, 112, 190], [46, 34, 44])]; sink = .10 if u <= 0 else 0; th = max(1, round(w * .0011 / z ** .5))
        if u <= 0 and L * K > 24: cv2.ellipse(im, (int((ox + .10 * L * K) * 16), int(oy * 16)), (int(.17 * L * K * 16), int(.030 * L * K * 16)), 0, 0, 360, mix(INK, far, dim * .8).tolist(), -1, cv2.LINE_AA, 4)
        if L * K < 14: cv2.line(im, Q(0, -sink * 0), Q(0, 1), t3[1], 1, cv2.LINE_AA, 4); cv2.line(im, Q(-.13, .76), Q(.13, .76), t3[2], 1, cv2.LINE_AA, 4); continue
        bl = [Q(0, 0 if u > 0 else .02), Q(-.026, .10), Q(-.032, .74), Q(0, .74)]; br = [Q(0, 0 if u > 0 else .02), Q(.026, .10), Q(.032, .74), Q(0, .74)]
        for p, cl in ((bl, t3[1]), (br, t3[0]), ([Q(-.016, .77), Q(.016, .77), Q(.014, .93), Q(-.014, .93)], t3[3]), ([Q(-.03, .725), Q(.03, .725), Q(.11, .745), Q(.135, .785), Q(.10, .775), Q(-.10, .775), Q(-.135, .785), Q(-.11, .745)], t3[2]), ([Q(.028 * math.cos(v), .955 + .028 * math.sin(v)) for v in np.linspace(0, 5.5, 8)], t3[2])): cv2.fillPoly(im, [np.array(p)], cl, cv2.LINE_AA, 4); cv2.polylines(im, [np.array(p)], True, mix(INK, far, dim * .8).tolist(), th, cv2.LINE_AA, 4)
        if u > 0 and y > .05: cv2.line(im, Q(.0, 1.05), Q(0, 1.05 + min(1.1, y * 1.2)), mix(col(255, 255, 255), far, dim * .6).tolist(), th, cv2.LINE_AA, 4)
        if -.22 < u <= 0:
            a = -u / .22
            for j in range(7): e = math.pi * (.08 + .14 * j); p = lambda k: (int((ox + math.cos(e) * k * L * K) * 16), int((oy - math.sin(e) * k * .55 * L * K) * 16)); cv2.line(im, p(.10 + .30 * a), p(.16 + .42 * a), mix(col(150, 225, 255), far, dim * .5).tolist(), max(1, round(th * 1.6 * (1 - a))), cv2.LINE_AA, 4)
    return im


def snow(im, q, t):
    """Golden snow in three depths. burst {at t0}: what was there breaks into golden splinters first, and out of them comes the snow."""
    h, w = im.shape[:2]; X, Y = xy(im); hw = h / w; g = np.random.RandomState(q.get("seed", 4)); B = q.get("burst"); k = 1.0; L = col(*q.get("col", [70, 190, 255])); o = np.zeros((h, w, 3), F); soft = np.zeros((h, w), np.uint8)
    if B:
        u = t - B["t0"]
        if u < 0: return im
        k = float(sm((u - .25) / .8)); x0, y0 = B["at"][0], B["at"][1] * hw; d = np.hypot(X - x0, Y - y0); R = 1.1 * out3(u / 1.3); im = im + (np.exp(-u * 5) * np.exp(-d / .32) * 2.2 + np.exp(-((d - R) / (.012 + .03 * u)) ** 2) * math.exp(-u * 2) * 1.3)[..., None] * col(150, 225, 255)
        for i in range(B.get("n", 520)):
            a, v, r = g.rand() * 6.283, .12 + .95 * g.rand() ** .8, g.rand(4); D = v * (1 - math.exp(-3.4 * u)) * .95; x, y = x0 + math.cos(a) * D, y0 + math.sin(a) * D * .9 + .07 * u * u; s = (.0022 + .014 * r[0] ** 3) * max(0, 1 - u / (1.1 + r[1])); c = L * (.35 + .8 * abs(math.sin(9 * u * (.5 + r[2]) + i))); p = [(int((x + s * math.cos(j * 2.1 + i + 6 * u) * (1.7 if j == 0 else .8)) * w * 16), int((y + s * math.sin(j * 2.1 + i + 6 * u) * (1.7 if j == 0 else .8)) * w * 16)) for j in range(3)]
            if s > .0004: cv2.fillPoly(im, [np.array(p)], c.tolist(), cv2.LINE_AA, 4); cv2.fillPoly(soft, [np.array(p)], 200, cv2.LINE_AA, 4)
    if "t0" in q: k *= float(sm((t - q["t0"]) / q.get("in", .8)))
    for i in range(int(q.get("n", 1700) * k)):
        z = [.35, .6, 1, 2.1][0 if i % 9 < 4 else 1 if i % 9 < 7 else 2 if i % 45 else 3]; r = g.rand(6); v = (.045 + .03 * r[0]) * z * q.get("fall", 1); y = ((r[1] * 1.15 + v * t / hw) % 1.15 - .07) * hw; x = (r[2] * 1.1 + .012 * z * math.sin(1.3 * t + 6.3 * r[3]) + q.get("wind", .012) * z * t) % 1.1 - .05; s = .0032 * z * (.6 + .9 * r[4]) * w; tw = math.sin((2.2 + 2 * r[5]) * t + i); a = max(.16, abs(tw)); c = (L * (.55 + .45 * a) if tw > 0 else L * [.45, .62, .75]); big = z > 2
        cv2.ellipse(soft if big else im, (int(x * w * 16), int(y * w * 16)), (int(s * 16), int(s * a * 16)), 57 * r[3] * 6.3 + 40 * t * (r[0] - .5), 0, 360, 120 if big else np.minimum(c * 1.15, 255).tolist(), -1, cv2.LINE_AA, 4)
        if not big and z > .5 and a > .8: cv2.circle(soft, (int(x * w * 16), int(y * w * 16)), int(s * 20), 190, -1, cv2.LINE_AA, 4)
    return glow(im, soft.astype(F) / 255, L, .004, q.get("shine", .9))


def mouth(im, q, t):
    """A smooth face as large as the sky, two eyes and nothing else; at t0 a crack runs through it, and a mouth tears open, threads of the face still between its lips. light: a glow inside it."""
    h, w = im.shape[:2]; X, Y = xy(im); hw = h / w; T = q["t0"]; u = t - T; cx, cy = q.get("face", [.5, .46]); cy *= hw; s = q.get("size", .40); mx, my = q.get("at", [.5, .72]); my *= hw; run = out3(u / .22) if u > 0 else 0; op = (float(sm((u - .16) / q.get("dur", .55))) * (1 + .10 * math.exp(-max(0, u - .7) * 5) * math.sin(18 * max(0, u - .7))) if u > .16 else 0) * q.get("open", 1); W2 = s * .60 * run + 1e-5; hi = s * .70 * op
    dx = (X - mx) / W2; shape = np.clip(1 - np.abs(dx) ** 2.2, 0, 1) ** .62 * (np.abs(dx) < 1); j1 = (look(noise(91, 2.3), X * 2.4, np.zeros_like(X) + .2) - .5); j2 = (look(noise(92, 2.3), X * 2.4, np.zeros_like(X) + .7) - .5); mid = my - .05 * s * (1 - np.clip(dx, -1.3, 1.3) ** 2) * -1 * op + .035 * s * (look(noise(93, 1.8), X * 1.3, np.zeros_like(X) + .4) - .5); up = mid - hi * .42 * shape * (1 + .55 * j1 + .22 * np.abs((X * 13 + j1) % 1 - .5)) - .0012 * run * (np.abs(dx) < 1); lo = mid + hi * .58 * shape * (1 + .55 * j2 + .22 * np.abs((X * 11 + j2) % 1 - .5)) + .0012 * run * (np.abs(dx) < 1)
    pull = np.exp(-((X - mx) / (s * .75)) ** 2 - ((Y - my) / (s * .5)) ** 2) * hi; fy = Y + (np.where(Y < mid, .40, .55) * np.tanh((mid - Y) / (.16 * s))) * pull * .8; A, B = (X - cx) / (s * 1.02), (fy - cy) / (s * 1.34); taper = 1 - .26 * np.clip(B, 0, 1.2) ** 2; rr = np.hypot(A / taper, B); C = [col(*c) for c in q.get("tones", [[70, 46, 36], [140, 106, 88], [210, 184, 164]])]
    nz = np.sqrt(np.clip(1 - rr ** 2, 0, 1)); sock = sum(np.exp(-((A - e * .36) / .24) ** 2 - ((B + .12) / .17) ** 2) for e in (-1, 1)); cheek = sum(np.exp(-((A - e * .42) / .16) ** 2 - ((B - .34) / .20) ** 2) for e in (-1, 1)); l = -.55 * A - .50 * B + .55 * nz - .30 - .50 * sock - .16 * cheek + .06 * (look(noise(94, 2.4), A * .3, B * .3) - .5); c = mix(mix(C[0], C[1], sm((l + .10) / .03)[..., None]), C[2], sm((l - .26) / .03)[..., None]); e = 1 / (s * w)
    im = lay(im, sm((1 - rr) / (3 * e) + .5), c); im = lay(im, sm(1 - np.abs(rr - 1) / (4 * e)) * .9, INK); rim = sm((rr - .955) / .03) * (rr < 1) * sm((-A * .7 - B * .6) / .5); im = lay(im, rim, col(255, 240, 214)); im = glow(im, rim, col(255, 200, 140), .02, .6)
    for sg in (-1, 1):
        ex = (A - sg * .36) / .20; ey = (B + .075 + .042 * ex * sg + .016 * ex ** 2) / (.036 * (1 + .45 * op)); o = sm((1 - np.abs(ex) ** 2 - np.abs(ey)) / .10); im = lay(im, sm((1.35 - np.abs(ex) ** 2 - np.abs(ey) * .8) / .10), INK); g = col(*q.get("eyes", [255, 246, 220])); im = lay(im, o, g); im = glow(im, o, g * .8, .012, .9); im = lay(im, sm((.16 - np.hypot(ex * 2.6, ey * .16)) / .05) * o, INK)
    if u <= 0: return im
    ins = sm((Y - up) * w / 1.5) * sm((lo - Y) * w / 1.5) * (np.abs(dx) < 1); d = np.minimum(Y - up, lo - Y); thick = np.maximum(up - Y, Y - lo); im = lay(im, sm((.034 * s * (.4 + shape) - thick) / (.006 * s)) * (1 - ins) * (np.abs(dx) < 1.0) * min(1, op * 4), C[0] * .55); deep = mix(col(26, 14, 52), col(6, 2, 8), sm(d / (.10 * s))[..., None]); im = lay(im, ins, deep)
    if q.get("light", 1): tl = np.exp(-((X - mx) / (.16 * s)) ** 2 - ((Y - mid - hi * .10) / (.13 * s)) ** 2) * ins * op; gl = col(*q.get("glow", [90, 200, 255])); im = im + tl[..., None] * gl * 1.2; im = im + (np.exp(-((X - mx) / (.05 * s)) ** 2 - ((Y - mid - hi * .10) / (.045 * s)) ** 2) * ins * op)[..., None] * 255
    r = np.random.RandomState(5); U = lambda f, x: float(f[0, int(np.clip(x * w, 0, w - 1))]) if f.ndim == 2 else 0; line = lambda f, x: float(f[0, int(np.clip(x * w, 0, w - 1))]); te = []; N = 17
    for i in range(N):                                                                                         # teeth: uneven, many
        for f, sg, o in ((up, 1, 0), (lo, -1, .5)): x = mx + W2 * .93 * (2 * (i + o) / N - 1 + .02 * (r.rand() - .5)); ww = W2 * (.040 + .024 * r.rand()); ln = hi * (.13 + .17 * r.rand()) * max(0, 1 - ((x - mx) / W2) ** 2) ** .5; y = line(f, x); te.append([(int((x - ww) * w * 16), int((line(f, x - ww) - sg * .002) * w * 16)), (int((x + ww) * w * 16), int((line(f, x + ww) - sg * .002) * w * 16)), (int((x + ww * .25) * w * 16), int((y + sg * ln) * w * 16)), (int((x - ww * .15) * w * 16), int((y + sg * ln * 1.06) * w * 16))])
    for p in te: cv2.fillPoly(im, [np.array(p)], (196, 216, 224), cv2.LINE_AA, 4); cv2.polylines(im, [np.array(p)], True, INK.tolist(), max(1, round(w * .0014)), cv2.LINE_AA, 4)
    o = np.zeros((h, w), np.uint8)
    for i in range(q.get("threads", 24)):                                                                      # threads: thick at the lips, thin in the middle, each breaks at its own second
        x = mx + W2 * (2 * r.rand() - 1) * .97; a, b = line(up, x), line(lo, x); br = .22 + .75 * r.rand(); wd = s * (.006 + .016 * r.rand()); tilt = (r.rand() - .5) * .05 * s; gone = max(0, (op - br) / .22); ys = np.linspace(0, 1, 13)
        for part in ((ys, 1),) if gone == 0 else ((ys * .5 * max(0, 1 - gone), 1), (1 - ys * .5 * max(0, 1 - gone), 1)):
            Yc = part[0]; prof = wd * (.16 * (1 - min(1, op / br)) + .10 + .9 * np.abs(2 * Yc - 1) ** 2.4); xs = x + tilt * np.sin(np.pi * Yc); yy = a - .004 + (b - a + .008) * Yc; pl = np.r_[np.c_[xs - prof, yy], np.c_[xs + prof, yy][::-1]]; cv2.fillPoly(o, [np.round(pl * w * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    m = o.astype(F) / 255; im = lay(im, sm(cv2.GaussianBlur(m, (0, 0), .0012 * w) * 3), INK); im = lay(im, m, C[1]); edge = sm(1 - np.minimum(np.abs(Y - up), np.abs(Y - lo)) * w / (.0022 * w)) * (np.abs(dx) < 1); return lay(im, edge * .95, INK)


PIECES2 = {f.__name__: f for f in (dust, wave, knee, swords, snow, mouth)}
