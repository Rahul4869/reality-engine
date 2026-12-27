"""THREE THINGS THAT RUN AND WHAT THEY MEET: a golden ripple, a black jag that comes the other way, a sea, a fist as large as a hill. See docs/CURRENT/SYSTEM.md."""
# called by whatifs/skyfx.py like the others: ripple {at, to, t0, t1, back, gone, horizon, foot, half} | jag {at, to, t0, t1} | sea {horizon} | fist {at, size, t0, t1, heard}
import math
import cv2, numpy as np
from whatifs.skyfx import F, INK, col, glow, lay, look, mix, noise, shaped, sm, xy
from whatifs.skyfx2 import plate


def ripple(im, q, t):
    """Rings of gold that leave one place, run to another and need their time for it; the picture itself bends in them and trembles behind them. back: at that second they are thrown back and break. half: only the far or only the near half of the rings, for a figure that stands inside. one: a single ring leads, one fine echo follows, and behind them the water itself is lit and pressed."""
    u = t - q["t0"]
    if u <= 0: return im
    h, w = im.shape[:2]; X, Y = xy(im); hw = h / w; x0, y0 = q["at"][0], q["at"][1] * hw; x1, y1 = q["to"][0], q["to"][1] * hw; D = math.hypot(x1 - x0, y1 - y0); go = q["t1"] - q["t0"]; way = lambda v: 1 - (1 - min(1, max(0, v))) ** 1.35; B = q.get("back"); torn = 0.0; T = q.get("gone", (B or 0) + .7)
    if B and t > B:
        torn = (t - B) / (T - B)
        if torn >= 1: return im
    p = way((min(t, B) if B else t) / go - q["t0"] / go) * (1 - torn ** 1.3); late = math.exp(-max(0, u - go) * q.get("fade", 2.2))
    if late < .012: return im
    L = col(*q.get("col", [60, 190, 255])); W = col(*q.get("light", [205, 248, 255])); n = look(noise(101, 2.2), X * .9 + .05 * t, Y * .9); fine = look(noise(102, 1.6), X * 1.5, Y * 1.5)
    vx, vy = (x1 - x0) / D, (y1 - y0) / D; al, pr = (X - x0) * vx + (Y - y0) * vy, -(X - x0) * vy + (Y - y0) * vx; b = np.zeros_like(X); s = np.full_like(X, -1.0); fx, fy = np.full_like(X, vx), np.full_like(X, vy); cone = np.ones_like(X)
    half, one = q.get("half"), q.get("one")
    for i in range(2 if one else q.get("n", 7)):                                                                             # hoops that fly one behind the other and grow; the near half of each is thick, the far half thin
        e = p - i * (.11 if one else q.get("gap", .085)) * (1 - .4 * torn)
        if e <= .012: continue
        R = (.012 + q.get("wide", .15) * e ** .8) * (1 + .10 * math.sin(9 * t - i)); x, y = x0 + vx * e * D, y0 + vy * e * D; o = 1.3 * R; z = (slice(max(0, int((y - o) * w)), max(0, int((y + o) * w) + 2)), slice(max(0, int((x - o) * w)), max(0, int((x + o) * w) + 2)))
        if b[z].size == 0: continue
        c, pz = al[z] - e * D, pr[z]; k = np.hypot(c / (R * .30), pz / R) + 1e-5; away = np.abs(k - 1) * R * (.30 + .70 * np.abs(pz / R / k)); th = (.0035 + .010 * e) * q.get("thin", 1) * (1 - (.72 if one else .085) * i) * (1.25 if one else 1) * (.55 + .45 * np.tanh(c / (R * .12))) * (.80 + .7 * (n[z] - .5)); th = np.maximum(th, .0012 * (1 - .4 * i)) if one else th; m = sm((th - away) / (.0012 + .15 * th) + .5) * (1 - .10 * i); m = m if not half else m * sm((c if half == "near" else -c) / (R * .03) + .7); m = m * ((0 if i else .22) + (1 if i else .78) * sm(c / (R * .05) + .5)) if one else m; b[z] = np.maximum(b[z], m); s[z] = np.maximum(s[z], np.where(k < 1.25, (p - e) * D + .001, -1))
    wake = sm((p * D - al) / (.16 if one else .02)) * sm(al / .03) * np.exp(-(pr / (.012 + q.get("wide", .15) * np.clip(al / D, 0, 1) ** .8)) ** 2 * 1.4) * (half != "near"); s = np.maximum(s, np.where(wake > .2, np.maximum(p * D - al, .001), -1))
    H = q.get("horizon")
    if H is not None:                                                                                          # over ground or water the rings lie flat and grow narrow with the distance
        H *= hw; yg = q.get("foot", .95) * hw; f = yg - H; gz = f / np.maximum(Y - H, .004); gx = (X - .5) * gz; zt = f / max(.006, q.get("land", H / hw + .05) * hw - H); r = np.hypot(gx - (x0 - .5), gz - 1) + 1e-5; sg = (zt - 1) * p - r + .30 * (n - .5); lg = .50 + .12 * r; eg = sm(sg / .10 + .5) * np.exp(-np.maximum(sg, 0) / 2.6) * np.minimum(1, (Y - H) * 26) * sm((.50 - np.abs(np.arctan2(gx - (x0 - .5), gz - 1) - math.atan2((x1 - .5) * zt * .5 - (x0 - .5), zt - 1))) / .4); low = Y > H; fl = np.cos(2 * np.pi * sg / lg) * eg * .72 * low * (half != "near"); b = np.maximum(b, fl); s = np.where(low & (eg > .05), np.maximum(s, sg * .1), s)
    if q.get("wash"):                                                                                          # every line it passes lights up, brightest at the front
        from whatifs.skyfx4 import contours
        wide = .012 + q.get("wide", .15) * 1.5 * np.clip(al / D, 0, 1.2) ** .8; front = p * D - al; m = sm(front / .012) * (np.exp(-(np.maximum(front, 0) / .06) ** 2) + .45 * np.exp(-np.maximum(front, 0) / .22)) * np.exp(-(pr / wide) ** 4) * sm(al / .02) * late * (1 - torn) * q["wash"]; m = np.clip(m * contours(im), 0, 1).astype(F); im = glow(lay(im, m * .95, mix(L, W, .35)), m, L, .006, .8)
    if one:                                                                                                    # broad soft folds of light that stand in the water behind the ring; what lies under them is moved by two or three points and stays there
        f1, f2 = look(noise(111, 2.6), al * 1.5, pr * .8), look(noise(112, 2.4), al * 2.6 + .4, pr * 1.4); on = np.clip(wake, 0, 1) * late * (1 - torn); fold = sm((f1 - .50) / .06) * on; im = cv2.remap(im.astype(F), ((X + (f1 - .5) * .007 * on) * w - .5).astype(F), ((Y + (f2 - .5) * .007 * on) * w - .5).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); im = im + ((.10 + .20 * fold) * on)[..., None] * L; im = lay(im, (sm((np.abs(f1 - .5) - .02) / -.010) * on * .30).astype(F), mix(L, W, .5))
    amp = q.get("k", 1) * late * (1 - .5 * torn) * (.35 if one else 1); a = cv2.GaussianBlur(b.astype(F), (0, 0), .004 * w) * .011 * amp; tr = np.exp(-np.maximum(s, 0) / .32) * (s > 0) * cone * .0019 * amp; jx, jy = tr * np.sin(96 * t + 7 * n + 40 * Y), tr * np.sin(83 * t + 8 * n + 34 * X + 1); im = cv2.remap(im.astype(F), ((X + fx * a + jx) * w - .5).astype(F), ((Y + fy * a + jy) * w - .5).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    hold = sm((fine - 1.15 * torn + .12) / .05) if torn else 1.0; m1, m2 = sm((b - .30) / .10) * hold * late, sm((b - q.get("core", .78)) / .10) * hold * late; ink = np.clip(cv2.GaussianBlur(m1.astype(F), (0, 0), .0016 * w) * 2.4, 0, 1); im = im + (wake * late * (1 - torn) * .30)[..., None] * L; im = lay(im, ink * .55, L * .42 if "col" in q else col(8, 46, 112)); im = lay(im, m1 * .92, L); im = lay(im, m2, W); im = glow(im, m1, L, .012, .85); return glow(im, m1, col(20, 110, 210), .05, .7)


def track(a, b, seed, rough=.17, deep=7):
    """A jagged way from a to b: hard corners, no curve."""
    g = np.random.RandomState(seed); P = [np.array(a, float), np.array(b, float)]; k = np.hypot(*(P[1] - P[0])) * rough
    for _ in range(deep):
        Q = [P[0]]
        for p, q in zip(P, P[1:]): v = q - p; n = np.array([-v[1], v[0]]) / (np.hypot(*v) + 1e-9); e = .5 + .22 * (g.rand() - .5); Q += [p + v * e + n * k * (g.rand() * 2 - 1), q]
        P = Q; k *= .56
    return np.array(P)


def jag(im, q, t):
    """A black jagged line with a pale rim that tears through the picture from one place to another; left and right of it the picture is shifted, as a pane that breaks."""
    u = (t - q["t0"]) / (q["t1"] - q["t0"])
    if u <= 0: return im
    h, w = im.shape[:2]; X, Y = xy(im); hw = h / w; a, b = np.array([q["at"][0], q["at"][1] * hw]), np.array([q["to"][0], q["to"][1] * hw]); seed = q.get("seed", 3); fade = 1 - float(sm((t - q["gone"]) / .35)) if "gone" in q else 1.0; u = min(1, u); u = u * u * (1.6 - .6 * u); v = b - a; D = np.hypot(*v); v = v / D; nrm = np.array([-v[1], v[0]]); th = q.get("w", .009) * fade
    if fade <= 0: return im
    al = ((X - a[0]) * v[0] + (Y - a[1]) * v[1]) / D; pr = (X - a[0]) * nrm[0] + (Y - a[1]) * nrm[1]; P = track(a, b, seed, .24, 4); base = np.interp(np.clip(al, 0, 1), ((P - a) @ v) / D, (P - a) @ nrm) if np.all(np.diff((P - a) @ v) > 0) else np.interp(np.clip(al, 0, 1), np.maximum.accumulate((P - a) @ v) / D, (P - a) @ nrm); side = np.sign(pr - base); e = np.exp(-np.abs(pr - base) / .11) * sm((u - al) / .06) * sm((al + .03) / .05) * .011 * fade * (1 + .15 * math.sin(60 * t)); im = cv2.remap(im.astype(F), ((X + side * e * v[0]) * w - .5).astype(F), ((Y + side * e * v[1]) * w - .5).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    g = np.random.RandomState(seed + int(t * 12)); parts = []; rim = []; gs = np.random.RandomState(seed)
    def limb(P, th, share):
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; L /= L[-1]; n = int(np.searchsorted(L, share)); K = np.r_[P[:max(1, n)], [np.array([np.interp(share, L, P[:, c]) for c in (0, 1)])]]; l = np.r_[L[:max(1, n)], share]
        if len(K) < 3: return
        d = np.gradient(K, axis=0); d = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(*d.T)[:, None] + 1e-9); l2 = l / max(share, 1e-6); wd = th * np.minimum(1, l2 / .16) * np.clip(1 - l2, 0, 1) ** .75 * (.70 + .75 * np.r_[gs.rand(len(L)), 1][:len(K)])
        for add, box in ((.0028 * fade, rim), (0, parts)): W2 = (wd + add)[:, None]; box.append(np.r_[K + d * W2, (K - d * W2)[::-1]] * w)
    limb(P, th, u)
    for i in range(q.get("limbs", 9)):
        s = .10 + .80 * gs.rand(); r = gs.rand(3); at = P[int(s * (len(P) - 1))]
        if s < u: an = math.atan2(v[1], v[0]) + (1 if r[0] > .5 else -1) * (.30 + .55 * r[1]); limb(track(at, at + np.array([math.cos(an), math.sin(an)]) * D * (.07 + .22 * r[2] ** 2), seed + 20 + i, .20, 3), th * .5, min(1, (u - s) * 4))
    tip = P[min(len(P) - 1, int(u * (len(P) - 1)))]
    for i in range(16 if u < 1 else 0): an = g.rand() * 6.283; r = .015 + .07 * g.rand(); s = .003 + .010 * g.rand(); c = tip + np.array([math.cos(an), math.sin(an)]) * r; parts.append(np.array([c + s * 1.8 * np.array([math.cos(an), math.sin(an)]), c + s * .5 * np.array([-math.sin(an), math.cos(an)]), c - s * .5 * np.array([-math.sin(an), math.cos(an)])]) * w)
    if not parts: return im
    mr, m = shaped(w, h, rim) if rim else np.zeros((h, w), F), shaped(w, h, parts); im = im * (1 - .45 * cv2.GaussianBlur(m, (0, 0), .02 * w))[..., None]; im = lay(im, mr, col(*q.get("rim", [250, 244, 236]))); return lay(im, m, col(10, 4, 6))


def sea(im, q, t):
    """A sea up to the horizon in flat tones, with the light of the sky lying on it."""
    h, w = im.shape[:2]; X, Y = xy(im); H = q.get("horizon", .6) * h / w; f = .30; gz = f / np.maximum(Y - H, .003); gx = (X - .5) * gz; C = [col(*c) for c in q.get("tones", [[64, 34, 26], [104, 62, 48], [150, 104, 88]])]; n = look(noise(111, 2.3), gx * .30 + .010 * t, gz * .75 - .035 * t); m = look(noise(112, 1.9), gx * .8 - .02 * t, gz * 1.7 - .06 * t); s = n * .6 + m * .4 + .03 * np.sin(gz * 9 - 2.2 * t); c = mix(mix(C[0], C[1], sm((s - .46) / .025)[..., None]), C[2], sm((s - .63) / .025)[..., None])
    lx = q.get("shine", .5); gl = sm((s - .56 + .10 * np.exp(-np.abs(X - lx) / .10) - .02) / .02) * np.exp(-((X - lx) / (.07 + .30 * (Y - H))) ** 2); c = lay(c, gl * .9, col(*q.get("sun", [150, 205, 255]))); c = mix(c, col(*q.get("far", [120, 130, 205])), (np.exp(-(Y - H) / .022) * .8)[..., None]); return np.where((Y > H)[..., None], c, im)


def block(x, y, a, b, turn=0, r=.30):
    """Eight corners of a plate with cut corners, in order round it."""
    c, e = math.cos(turn), math.sin(turn); p = [(sx * a * (1 - r * (j != i)), sy * b * (1 - r * (j == i))) for sx, sy, i in ((-1, -1, 0), (1, -1, 1), (1, 1, 0), (-1, 1, 1)) for j in (0, 1)]; return [(x + v[0] * c - v[1] * e, y + v[0] * e + v[1] * c) for v in p]


def fist(im, q, t):
    """An armoured fist as large as a hill that comes at us out of the sky; heard: at that second it trembles, fights, and stands still in the air."""
    h, w = im.shape[:2]; X, Y = xy(im); hw = h / w; hd = q.get("heard", 1e9); u = min(1, max(0, (min(t, hd) - q["t0"]) / (q["t1"] - q["t0"]))); u = u * u; z = t - hd; sh = .0055 * math.exp(-1.6 * z) * min(1, z * 12) if 0 < z < 1.3 else 0; s = q.get("size", .30) * (.30 + .70 * u); far = q.get("way", [.16, -.42]); x0 = q.get("at", [.6, .5])[0] + far[0] * (1 - u) + sh * math.sin(121 * t); y0 = (q.get("at", [.6, .5])[1] + far[1] * (1 - u)) * hw + sh * math.sin(149 * t + 1); P = lambda a, b: ((x0 + a * s) * w, (y0 - b * s) * w); A, B = (X - x0) / s, (y0 - Y) / s
    C = [col(*c) for c in q.get("tones", [[46, 30, 30], [92, 66, 62], [156, 122, 110]])]; n = look(noise(121, 1.8), A * .3, B * .3); disc = lambda x, y, r, r2, k=26: [P(x + r * math.cos(6.2832 * i / k), y + r2 * math.sin(6.2832 * i / k)) for i in range(k)]
    box = lambda *k: [P(*v) for v in block(*k)]
    lit = math.exp(-3.2 * z) if z > 0 else 0; before = im.copy()
    for i in range(8, 0, -1): x, y, r = far[0] * 1.15 * i ** .9, -far[1] * .62 * i ** .9, .66 * .93 ** i; im, _ = plate(im, w, [disc(x, y, r, r)], -.10 - .03 * i, (A - x) / r, (y - B) / r, C, .05 * s, 1, n)
    im, _ = plate(im, w, [box(0, .06, .70, .56, 0, .26)], -.24, A / .7, (.06 - B) / .6, C, 0, 1.4, n)
    for i, x in enumerate((-.51, -.175, .165, .495)):
        d = (.02, .07, .05, -.02)[i]; im, _ = plate(im, w, [box(x, -.18 + d, .165, .25, 0, .30)], -.04, (A - x) / .17, (-.18 + d - B) / .25, C, 0, 1.2, n); im, m = plate(im, w, [box(x, .28 + d, .178, .27, 0, .36)], .14, (A - x) / .18, (.28 + d - B) / .27, C, 0, 1.6, n); im = lay(im, shaped(w, h, [[P(x - .17, .06 + d), P(x + .17, .06 + d), P(x + .17, .10 + d), P(x - .17, .10 + d)]]) * m, col(72, 168, 226))
        for sg, tone in ((-1, .55), (1, -.25)): im, _ = plate(im, w, [[P(x, .50 + d), P(x + sg * .085, .30 + d), P(x, .19 + d)]], tone, 0 * A, 0 * A, C, 0, 1)
    for x, y, a, b, r in ((.46, -.40, .25, .150, .30), (.12, -.47, .25, .150, .06), (-.22, -.46, .20, .135, -.10)): im, _ = plate(im, w, [box(x, y, a, b, r, .42)], .08, (A - x) / a, (y - B) / b, C, 0, 1.5, n)
    if lit > .02: m = (np.abs(im - before).max(2) > 4).astype(F); im = im + (m * lit * .55)[..., None] * col(40, 150, 235); im = glow(im, m, col(30, 130, 220), .03, .5 * lit)
    return im


def veil(im, q, t):
    """Wisps of cloud that drift before something far too tall; they leave its middle free, and at t0 they are blown apart: {y: [heights], x, free, t0}."""
    h, w = im.shape[:2]; X, Y = xy(im); x0 = q.get("x", .5); u = max(0, t - q.get("t0", 1e9)); go = 1.5 * u ** 1.5; C = [col(*c) for c in q.get("tones", [[110, 74, 96], [150, 150, 220]])]
    if u > 1.2: return im
    for i, y in enumerate(q.get("y", [.4])):
        y = y * h / w; D = np.abs(X - x0); n = look(noise(131 + i, 2.3), (D - go) * 1.0 + .3 * (X > x0) + .02 * t, (Y - y) * 3.2 + .2 * i); p = look(noise(131 + i, 2.3), (D - go) * 1.0 + .3 * (X > x0) + .02 * t + .01, (Y - y) * 3.2 + .2 * i + .03); f = q.get("free", .2); m = n * np.exp(-((Y - y) / q.get("tall", .045)) ** 2) * sm((D - go - f) / .16) * (D > f); a = sm((m - .30 - .5 * u) / .012); im = lay(im, a * q.get("k", .94), mix(C[0], C[1], sm((n - p + (y - Y) * 4 + .02) / .05)[..., None])); im = lay(im, sm(1 - np.abs(m - .31 - .5 * u) / .008) * .4, INK)
    return im


def slash(im, q, t):
    """The arc a blade draws in the air: white at its front, fire behind it, thin at its tail: {at, r, r1, a0, a1 (degrees, up is 90), t0, t1, w, fade}."""
    u = (t - q["t0"]) / (q["t1"] - q["t0"]); late = max(0, t - q["t1"]) / q.get("fade", .16)
    if u <= 0 or late >= 1: return im
    h, w = im.shape[:2]; X, Y = xy(im); x, y = q["at"][0], q["at"][1] * h / w; u = min(1, u); u = 1 - (1 - u) ** 1.6; a = np.degrees(np.arctan2(y - Y, X - x)); d = 1 if q["a1"] > q["a0"] else -1; full = abs(q["a1"] - q["a0"]); s = ((a - q["a0"]) * d) % 360 / full; back = max(0, late ** .7 * 1.0); k = np.clip((s - back * u) / max(1e-3, u - back * u), 0, 1); on = (s <= u) & (s >= back * u); R = q["r"] + (q.get("r1", q["r"]) - q["r"]) * s; wd = q.get("w", .05) * k ** 1.3 * (1 - late); g = (R - np.hypot(X - x, Y - y)) / np.maximum(wd, 1e-4); n = look(noise(141, 1.6), s * .5, g * .02 + .1); m = on * sm((g + .02) / .06) * sm((1.0 - g - .35 * n) / .12) * (wd > .0012); hot = m * sm((.55 - g) / .15) * sm((k - .25) / .2)
    im = lay(im, m * .92, col(*q.get("col", [30, 130, 255]))); im = lay(im, hot, col(*q.get("light", [215, 245, 255]))); return glow(im, m, col(20, 90, 220), .02, .8)


PIECES3 = {f.__name__: f for f in (ripple, jag, sea, fist, veil, slash)}
