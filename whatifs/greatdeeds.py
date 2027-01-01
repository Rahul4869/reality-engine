"""Three deeds our own movement draws over a painting (1 January 2027): the thing the voice names changes (a number, a level, the hand of a clock), a force runs round somebody or along a way, and a great thing leaves the picture or comes into it, with the ground behind it filled."""
import math
import cv2
import numpy as np


def sm1(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ the thing the voice names
def value(f, t):
    """How far the change has gone at second t (0 to 1), and the number it stands at."""
    u = sm1((t - f["t0"]) / max(0.05, f["t1"] - f["t0"])); a, b = f.get("from", 0), f.get("to", 100); return u, int(round(a + (b - a) * u))


def _card(f, t, w, h):
    """The screen, dial or phone as it stands at second t, w x h pixels: its colours and how much it covers."""
    u, n = value(f, t); k = 2; W, H = max(8, w * k), max(8, h * k); im = np.zeros((H, W, 3), np.uint8); m = np.zeros((H, W), np.uint8); c = f.get("col", (120, 255, 140)); c = (c[2], c[1], c[0]); dark = tuple(int(v * .22) for v in c)
    def plate(x0, y0, x1, y1, r, col, on=True):
        r = int(min(r, (x1 - x0) / 2, (y1 - y0) / 2)); x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        for q, cc in ((im, col), (m, 255))[:2 if on else 1]:
            cv2.rectangle(q, (x0 + r, y0), (x1 - r, y1), cc, -1); cv2.rectangle(q, (x0, y0 + r), (x1, y1 - r), cc, -1)
            for x in (x0 + r, x1 - r):
                for y in (y0 + r, y1 - r): cv2.circle(q, (x, y), r, cc, -1, cv2.LINE_AA)
    if f.get("how") == "turn":      # the hands of a clock on its painted face: only they are drawn
        R = min(W, H) / 2; x, y = W / 2, H / 2
        for turns, long, thick in ((f.get("to", 1) - f.get("from", 0), .78, .07), ((f.get("to", 1) - f.get("from", 0)) / 12, .5, .11)):
            a = 2 * math.pi * turns * u - math.pi / 2 + (0 if long > .6 else -.9); p = (int(x + math.cos(a) * R * long), int(y + math.sin(a) * R * long)); cv2.line(im, (int(x), int(y)), p, (24, 16, 20), max(2, int(R * thick)), cv2.LINE_AA); cv2.line(m, (int(x), int(y)), p, 255, max(2, int(R * thick)), cv2.LINE_AA)
        cv2.circle(im, (int(x), int(y)), max(2, int(R * .09)), (24, 16, 20), -1, cv2.LINE_AA); cv2.circle(m, (int(x), int(y)), max(2, int(R * .09)), 255, -1, cv2.LINE_AA); return cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA), cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)
    b = 0
    if f.get("drawn"): plate(0, 0, W - 1, H - 1, W * .16, (20, 14, 12)); b = W * .075      # no painting holds it: a phone of our own, in ink
    plate(b, b, W - 1 - b, H - 1 - b, W * .10, dark); inner = H - 2 * b; level = b + inner * (1 - (n / max(1, f.get("to", 100)) if f.get("unit") == "%" else u))
    if f.get("how") in ("count", "fill"): keep = im.copy(); plate(b, b, W - 1 - b, H - 1 - b, W * .10, tuple(int(v * .72) for v in c), False); im[:int(level)] = keep[:int(level)]
    if f.get("how") == "count":
        s = f"{n}{f.get('unit', '')}"; z = 1.0; (tw, th), _ = cv2.getTextSize(s, cv2.FONT_HERSHEY_DUPLEX, z, 2); z = min((W - 2 * b) * .8 / tw, H * .3 / th); th_ = max(2, int(z * 2.4)); (tw, th), _ = cv2.getTextSize(s, cv2.FONT_HERSHEY_DUPLEX, z, th_); at = (int((W - tw) / 2), int((H + th) / 2)); cv2.putText(im, s, at, cv2.FONT_HERSHEY_DUPLEX, z, (18, 24, 14), th_ * 3, cv2.LINE_AA); cv2.putText(im, s, at, cv2.FONT_HERSHEY_DUPLEX, z, (255, 255, 255), th_, cv2.LINE_AA)
    return cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA), cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)


def gauge(o, f, v, t, seen, A):
    """The change on the painted thing (or on our own phone) laid into the picture. -> the picture, the soft light it throws (x, y, radius in pixels, strength, colour)."""
    H, W = o.shape[:2]; x, y, w, h = f["at"][:4]; came = sm1((t - f.get("comes", -9)) / .32); px = max(6, int(w * v["z"] * W)); py = max(6, int(h * v["z"] * W * A)); u, _n = value(f, t)
    if came <= 0: return o, None
    X, Y = seen(v, x, y); Y += (1 - came) * H * .7; im, m = _card(f, t, px, py); a = -(f["at"][4] if len(f["at"]) > 4 else 0) - v["r"] + (1 - came) * 40 + (1.5 * math.sin(t * 4) if f.get("drawn") else 0)
    M = cv2.getRotationMatrix2D((px / 2, py / 2), a, 1); M[:, 2] += [X - px / 2, Y - py / 2]; c = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR); al = (cv2.warpAffine(m, M, (W, H), flags=cv2.INTER_LINEAR).astype(np.float32) / 255 * (1 if f.get("drawn") or f.get("how") == "turn" else .92))[..., None]
    o = (o * (1 - al) + c * al).astype(np.uint8); done = math.exp(-(t - f["t1"]) * 4) if t >= f["t1"] else 0
    return o, (X, Y, max(px, py) * 1.1, 0 if f.get("how") == "turn" else .25 + .45 * u + .6 * done, f.get("col", (120, 255, 140)))


# ------------------------------------------------------------------ a force runs round somebody or along a way
def ways(f, t):
    """The bent line of the force at second t: [(x, y, is it behind him, how thick 0 to 1)] in shares of the painting; its head runs on, its tail follows."""
    u = (t - f["t0"]) / max(.05, f["t1"] - f["t0"]); n = 48
    if not 0 <= u <= 1: return []
    if f.get("path"):
        P = np.float32(f["path"]); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); d /= max(1e-6, d[-1]); S = [u * 1.5 - .5 * (1 - i / (n - 1)) for i in range(n)]
        return [(float(np.interp(s, d, P[:, 0])) + .006 * math.sin(s * 40 + t * 17), float(np.interp(s, d, P[:, 1])) + .009 * math.sin(s * 33 + t * 21), False, (i + 1) / n) for i, s in enumerate(S) if 0 <= s <= 1]
    x, y, r = f["at"]; A, rounds = f["A"], f.get("rounds", 2.2); out = []
    for i in range(n):
        q = i / (n - 1); h = 2 * math.pi * rounds * sm1(u) - 3.4 * (1 - q) + f.get("from", 0); rise = y + (5.2 - 5.0 * sm1(u) + .9 * (1 - q)) * r / A      # it climbs from his knees to his head
        wide = 2.5 * r * (1 + .12 * math.sin(h * 3 + t * 9)); out.append((x + wide * math.cos(h), rise + .55 * r / A * math.sin(h) + .004 * math.sin(h * 9 + t * 23), math.sin(h) < 0, (q * .85 + .15) * sm1(u / .12) * sm1((1 - u) / .15)))
    return out


def run(o, f, v, t, seen, W, A):
    """The force drawn: what is behind him is hidden by his head and body, what is before him is not. -> the picture, its light at a quarter of the size."""
    P = ways(f, t); H = o.shape[0]
    if len(P) < 3: return o, None
    c = f.get("col", (255, 226, 120)); c = (c[2], c[1], c[0]); th = f.get("th", .012) * v["z"] * W; L = []
    for behind in (True, False):
        l = np.zeros_like(o); hot = np.zeros_like(o)
        for a, b in zip(P, P[1:]):
            if a[2] == behind:
                p, q = seen(v, *a[:2]), seen(v, *b[:2]); p, q = tuple(int(z * 8) for z in p), tuple(int(z * 8) for z in q); cv2.line(l, p, q, c, max(2, int(th * a[3])), cv2.LINE_AA, 3); cv2.line(hot, p, q, (250, 255, 255), max(1, int(th * .5 * a[3])), cv2.LINE_AA, 3)
        if behind and f.get("at"):
            x, y, r = f["at"]
            for bx, by, rx, ry in ((x, y, r, r), (x, y + 3.4 * r / A, 1.5 * r, 2.7 * r)):
                X, Y = seen(v, bx, by)
                for q in (l, hot): cv2.ellipse(q, (int(X), int(Y)), (int(rx * v["z"] * W), int(ry * v["z"] * W)), v["r"], 0, 360, (0, 0, 0), -1, cv2.LINE_AA)
        m = l.max(2, keepdims=True).astype(np.float32) / 255; o = np.clip(o * (1 - m * .85) + l + hot.astype(np.float32) * .8, 0, 255).astype(np.uint8); L.append(cv2.resize(l, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32))
    g = L[0] * .5 + L[1]; return o, cv2.GaussianBlur(g, (0, 0), 9 * W / 1920) * 2.4 + cv2.GaussianBlur(g, (0, 0), 30 * W / 1920) * 1.6


# ------------------------------------------------------------------ a great thing leaves the picture, or comes into it
GROUND_MOST = 9.0      # so uneven may the sky or sea round it be: what stood behind it must be a guess nobody sees


def parted(im, great, heads, hands=()):
    """(the ground without the great thing, how much of each place belongs to it 0 to 1), or None where it cannot be taken out cleanly: it runs on into something else, a person stands in it, or what is round it is no plain sky or sea."""
    h0, w0 = im.shape[:2]; w = 960; h = round(h0 * w / w0); s = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA); x, y, rx, ry = great["at"]; Y, X = np.mgrid[0:h, 0:w].astype(np.float32); d = np.sqrt(((X / w - x) / rx) ** 2 + ((Y / h - y) / ry) ** 2)
    m = np.full((h, w), cv2.GC_BGD, np.uint8); m[d < 1.3] = cv2.GC_PR_BGD; m[d < .9] = cv2.GC_PR_FGD; m[d < .4] = cv2.GC_FGD; people = np.zeros((h, w), np.uint8)
    for hx, hy, hr in heads: cv2.circle(people, (int(hx * w), int(hy * h)), int(hr * w * 1.12), 1, -1); cv2.ellipse(people, (int(hx * w), int(hy * h + 3.2 * hr * w)), (int(1.5 * hr * w), int(2.4 * hr * w)), 0, 0, 360, 1, -1)
    for x0, y0, r0 in hands:      # a hand that touches it stays, with its arm
        cv2.circle(people, (int(x0 * w), int(y0 * h)), int(r0 * w * 1.1), 1, -1); near = min(heads, key=lambda q: math.hypot(q[0] - x0, (q[1] - y0) * h / w), default=None)
        if near: cv2.line(people, (int(x0 * w), int(y0 * h)), (int(near[0] * w), int(near[1] * h + 1.9 * near[2] * w)), 1, max(3, int(1.7 * r0 * w)))
    m[people > 0] = cv2.GC_BGD
    if not (m == cv2.GC_FGD).any() or not (m == cv2.GC_BGD).any(): return None
    cv2.setRNGSeed(7); cv2.grabCut(s, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK); g = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)).astype(np.uint8); g = cv2.morphologyEx(cv2.morphologyEx(g, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(g)
    if n < 2: return None
    g = (lab == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8); holes = cv2.bitwise_not(g * 255); ff = np.zeros((h + 2, w + 2), np.uint8)
    for px in (0, w - 1):
        for py in (0, h - 1):
            if holes[py, px] == 255: cv2.floodFill(holes, ff, (px, py), 128)
    g[holes == 255] = 1; g[people > 0] = 0; share = float(g.mean())
    rim = (d > 1.22) & (d < 1.3) & (g > 0) & (X > 3) & (X < w - 4) & (Y > 3) & (Y < h - 4)
    if not .015 < share < .6 or float(rim.sum()) > .06 * float(g.sum()) ** .5 * 8: return None
    wide = cv2.dilate(g, np.ones((15, 15), np.uint8)); ring = (cv2.dilate(g, np.ones((61, 61), np.uint8)) > 0) & (wide == 0) & (people == 0); gray = cv2.cvtColor(s, cv2.COLOR_BGR2GRAY).astype(np.float32); rough = float(np.abs(gray - cv2.blur(gray, (21, 21)))[ring].mean()) if ring.sum() > 400 else 99.0
    if rough > GROUND_MOST: return None
    good = ((wide == 0) & (people == 0)).astype(np.float32); base = s.astype(np.float32); out = base.copy(); left = wide > 0
    for z in (6, 12, 24, 48, 96, 192):      # from near to far: each place takes the colour of the nearest ground
        k = cv2.GaussianBlur(good, (0, 0), z); c = cv2.GaussianBlur(base * good[..., None], (0, 0), z) / np.maximum(k, 1e-4)[..., None]; take = left & (k > .08); out[take] = c[take]; left &= ~take
    if left.any(): out[left] = base[good > 0].mean(0)
    soft = cv2.GaussianBlur(out, (0, 0), 7); inner = cv2.GaussianBlur(wide.astype(np.float32), (0, 0), 3)[..., None]; out = out * (1 - inner) + soft * inner; big = lambda a: cv2.resize(a, (w0, h0), interpolation=cv2.INTER_CUBIC); wm = np.clip(big(cv2.GaussianBlur(cv2.dilate(g, np.ones((9, 9), np.uint8)).astype(np.float32) * (people == 0), (0, 0), 2)), 0, 1)[..., None]
    return (im * (1 - wm) + np.clip(big(out), 0, 255) * wm).astype(np.uint8), np.clip(cv2.GaussianBlur(big(g.astype(np.float32)), (0, 0), 1.2 * w0 / 1672), 0, 1)


def where(f, t):
    """How far the great thing stands from its painted place at second t: (across, down) in shares, and the line below which it is hidden (None = none)."""
    x, y, rx, ry = f["at"]; u = (t - f["t0"]) / max(.05, f["t1"] - f["t0"]); u = min(1.0, max(0.0, u)); goes = f["goes"]; up, down = -(y + ry * 1.45), 2.6 * ry
    if goes == "lifts": return 0.0, up * u ** 1.8, None      # slowly off, then faster and faster
    if goes == "falls": return 0.0, up * (1 - u ** 2.2), None
    if goes == "sinks": return .004 * math.sin(t * 9) * (u > 0) * (u < 1), down * sm1(u), y + ry * .96
    return .004 * math.sin(t * 9) * (u > 0) * (u < 1), down * (1 - sm1(u)), y + ry * .96      # rises
