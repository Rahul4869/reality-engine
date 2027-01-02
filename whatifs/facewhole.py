"""A FACE IS WHOLE IN THE PICTURE OR NOT IN IT: the camera over a painting moves as little as it can until no edge stands between brow and chin. See docs/CURRENT/SYSTEM.md."""
# A face is whole in the picture or not in it (1 Jan 2027): no camera of ours stands with the picture's edge between somebody's brow and chin. In film one 72 of 268 shots did, and a viewer sees at once that nobody framed them.
# The camera moves as little as it can until every face is whole or out; and it never brings two faces that nearly touch nearer. Free: read from the painting itself, no look.
import os, re
import cv2, numpy as np

CUT_S, STEPS, LEAST_R = .4, 16, .035      # an edge may cross a face so long; so many moments of a view are looked at; a head smaller than this (half its height, parts of the picture's width) is nobody's face
STILL = .05      # a head that goes further than this from one moment to the next walks: whoever walks in or is thrown out crosses the edge by right
CLOSE, NEARER = .35, 1.05      # two heads with less than a third of the smaller one's half height between them nearly touch; so much larger than at its widest the camera may show them
ROOM = .08
SKIN_LEAST = .4      # so much of a face's middle is warm skin; a wall or a boot has less
K_MOST = 1.38      # nearer than this a film's picture gets soft
OVER = (0.0, .03, .06, .1, .15, .2, .26, .33)


_FACES = []      # OpenCV's own finder, opened once


def grown(im):
    """The faces of our grown-up people (the look of 2 January 2027: a jaw, a nose, small eyes): OpenCV's own finder knows them, the older round heads it did not. Only where warm skin is. [(x, y, r)] as rounds gives them; [] where it cannot look."""
    try:
        if not _FACES: _FACES.append(cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_alt2.xml")))
        W = 960; H = max(2, int(round(im.shape[0] * W / im.shape[1]))); s = cv2.resize(np.clip(im, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_AREA); z = cv2.cvtColor(s, cv2.COLOR_BGR2HSV); out = []
        for x, y, a, b in _FACES[0].detectMultiScale(cv2.cvtColor(s, cv2.COLOR_BGR2GRAY), 1.1, 4, minSize=(24, 24)):
            q = z[y + b // 4:y + b * 3 // 4, x + a // 4:x + a * 3 // 4].reshape(-1, 3).astype(int); skin = (q[:, 0] <= 22) & (q[:, 1] >= 20) & (q[:, 1] <= 190) & (q[:, 2] >= 70)
            if skin.mean() >= SKIN_LEAST and q[:, 2].std() >= 12: out.append((float((x + a / 2) / W), float((y + b * .47) / H), float(a * .62 / W)))
        return out
    except Exception: return []


_EYES = []      # OpenCV's own finder of eyes, opened once


def _iris(s, x, y, w):
    """The dark iris of the eye in this box of the enlarged face, with white beside it: (x, y), or None."""
    x0, y0 = x + int(.15 * w), y + int(.3 * w); q = s[y0:y + int(.85 * w), x0:x + int(.85 * w)]
    n, lab, st, mid = cv2.connectedComponentsWithStats((q.max(2) < 75).astype(np.uint8))
    got = [k for k in range(1, n) if .008 * w * w <= st[k, 4] <= .16 * w * w and .4 < st[k, 2] / st[k, 3] < 2.5]
    if not got: return None
    k = max(got, key=lambda k: st[k, 4]); cx, cy = int(x0 + mid[k][0]), int(y0 + mid[k][1])
    z = cv2.cvtColor(s[max(0, cy - int(.07 * w)):cy + int(.08 * w), max(0, cx - int(.24 * w)):cx + int(.24 * w)], cv2.COLOR_BGR2HSV)
    return (cx, cy) if z.size and ((z[..., 1] < 70) & (z[..., 2] > 110)).mean() >= .03 else None


def natural(im):
    """Both small natural eyes of the largest grown-up face whose two are surely found: [(x, y, rx, ry)] in the painting's own points, [] = none (so nothing is ever drawn where we are not sure)."""
    try:
        if not _EYES: _EYES.append(cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_eye.xml")))
        H, W = im.shape[:2]
        for fx, fy, r in sorted(grown(im), key=lambda q: -q[2]):
            a = r * W / .62; x0, y0 = int(fx * W - a / 2), int(fy * H - .47 * a); q = np.clip(im, 0, 255).astype(np.uint8)[max(0, y0):y0 + int(.7 * a), max(0, x0):x0 + int(a)]
            if min(q.shape[:2], default=0) < 12 or x0 < 0 or y0 < 0: continue
            S = 300 / q.shape[1]; s = cv2.resize(q, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC)
            E = [tuple(map(int, e)) for e in _EYES[0].detectMultiScale(cv2.cvtColor(s, cv2.COLOR_BGR2GRAY), 1.05, 3, minSize=(45, 45), maxSize=(135, 135))]
            E = [(x, y, w, h) for x, y, w, h in E if .24 < (y + h / 2) / 300 < .56]
            pairs = [(p, q2) for p in E for q2 in E if p[0] + p[2] / 2 < 150 < q2[0] + q2[2] / 2 and abs(p[1] + p[3] / 2 - q2[1] - q2[3] / 2) < 30 and .7 < p[2] / q2[2] < 1.4 and 75 < q2[0] + q2[2] / 2 - p[0] - p[2] / 2 < 180]
            if len(pairs) != 1: continue
            out = []
            for x, y, w, _h in pairs[0]:
                at = _iris(s, x, y, w)
                if at: out.append(((at[0] + x + w / 2) / 2 / S + x0, at[1] / S + y0, .33 * w / S, .2 * w / S))
            if len(out) == 2: return out
        return []
    except Exception: return []


def rounds(im, most=140):
    """Our own people's heads, drawn grown-up or round: [(x, y, r)], x and r parts of the picture's width, y of its height."""
    own = _round(im, most); hw = im.shape[0] / im.shape[1]; return own + [q for q in grown(im) if q[2] >= LEAST_R * .6 and not any(np.hypot(q[0] - o[0], (q[1] - o[1]) * hw) < max(q[2], o[2]) for o in own)]


def _round(im, most=140):
    """The older round heads in a painting by their colour, their round and the ink of eyes and brows in it, also those its own edge cuts: [(x, y, r)], x and r parts of its width, y of its height."""
    W = 480; H = max(2, int(round(im.shape[0] * W / im.shape[1]))); s = cv2.cvtColor(cv2.resize(np.clip(im, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2HSV)
    m = ((s[..., 0] >= 5) & (s[..., 0] <= 24) & (s[..., 1] >= 30) & (s[..., 1] <= most) & (s[..., 2] >= 170)).astype(np.uint8); n, lab, st, _c = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))); out = []; gy, gx = np.mgrid[0:H, 0:W]; dark = cv2.morphologyEx((s[..., 2] < 75).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    for k, (x, y, a, b, area) in enumerate(st[1:n], 1):
        side, top = int(x <= 1) - int(x + a >= W - 1), int(y <= 1) - int(y + b >= H - 1); d = max(a, b)      # a head at the painting's rim: its round goes on beyond it
        if d < 2 * LEAST_R * W or d > .8 * W or area < .4 * a * b or not (.55 < a / b < 1.8 or (side and a < b and a > .15 * b) or (top and b < a and b > .15 * a)): continue
        cx = x + a - d / 2 if side > 0 else x + d / 2 if side < 0 else x + a / 2; cy = y + b - d / 2 if top > 0 else y + d / 2 if top < 0 else y + b / 2; far = np.hypot(gx + .5 - cx, gy + .5 - cy) * 2 / d
        hull = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(hull, cv2.convexHull(np.argwhere(lab == k)[:, ::-1].astype(np.int32)), 1); fit = ((far <= 1) & (hull > 0)).sum() / max(1, ((far <= 1) | (hull > 0)).sum()); inner = far <= .72; ink = (dark & inner & (hull > 0)).sum() / max(1, inner.sum())
        if fit < (.78 if side or top else .54 if ink > .025 else .74) or not .002 < ink < .5: continue      # a petal, a vase, a hand or a foot is no head: no round, or no eyes in it
        out.append((float(cx / W), float(cy / H), float(d / 2 / W)))
    return out


def _both(own, faces, hw):
    """The heads found by their colour and the faces the look named that are none of these: [(x, y, r)], r in parts of the width. hw = the painting's height by its width."""
    named = [(float(q[0]), float(q[1]), float(q[2] if len(q) > 2 else .13) * hw) for q in faces or ()]; return [*own, *(q for q in named if not any(np.hypot(q[0] - o[0], (q[1] - o[1]) * hw) < max(q[2], o[2]) for o in own))]


def _tracks(L, eyes, times):
    """[[(x, y, r) or None at each of the times]] of every head of a painting, or of its clip."""
    h, w = L.h, L.w; film = getattr(L, "film", None); known = _both((), eyes, h / w)
    def heads(im): own = rounds(im); return own
    if not film:
        own = _both(heads(L.rgb), eyes, h / w); return [[q] * len(times) for q in own]
    v = film["v"]; at = [min(len(v) - 1, max(0, int((max(0.0, t - film["t0"]) + film["skip"]) * film["rate"]))) for t in times]; pics = {n: np.clip(v[n], 0, 255).astype(np.uint8).copy() for n in dict.fromkeys(at)}; out = []
    found = {n: heads(im) for n, im in pics.items()}
    for i, n in enumerate(at):
        for q in found[n]:
            t = min((t for t in out if len(t) == i and t[-1]), key=lambda t: np.hypot(t[-1][0] - q[0], t[-1][1] - q[1]), default=None)
            if t is not None and np.hypot(t[-1][0] - q[0], t[-1][1] - q[1]) < 2 * STILL + q[2]: t.append(q)
            else: out.append([None] * i + [q])
        for t in out:
            if len(t) == i: t.append(None)
    small = {n: cv2.cvtColor(cv2.resize(im, (320, max(2, int(320 * h / w)))), cv2.COLOR_BGR2GRAY) for n, im in pics.items()}
    for q in known:      # a giant's or a beast's face, known from the look: followed from its first picture on
        if any(t[0] and np.hypot(q[0] - t[0][0], (q[1] - t[0][1]) * h / w) < max(q[2], t[0][2]) for t in out): continue
        g = small[at[0]]; H, W = g.shape; r = q[2] * W; box = lambda x, y: (int(max(0, x * W - r)), int(max(0, y * H - r)), int(min(W, x * W + r)), int(min(H, y * H + r))); x0, y0, x1, y1 = box(*q[:2]); patch = g[y0:y1, x0:x1]; t, last = [], q
        for n in at:
            if patch.shape[0] < 6 or patch.shape[1] < 6 or patch.std() < 4 or last is None: t.append(last if n == at[0] else None); last = t[-1]; continue
            _a, best, _b, (px, py) = cv2.minMaxLoc(cv2.matchTemplate(small[n], patch, cv2.TM_CCOEFF_NORMED)); last = (q[0] + (px - x0) / W, q[1] + (py - y0) / H, q[2]) if best > .5 else None; t.append(last)
        out.append(t)
    return out


def _state(X, Y, r, asp, room=0.0):
    """(cut, out) of a head on the screen, X, Y parts of it, r of its width; asp = its width by its height. Whole = brow to chin and both eyes are in it; room = so much more of it, so that a mended view is not whole by a hair."""
    ry = r * asp; e, b, c = .62 + 2 * room, .5 + room, .8 + room; whole = np.maximum.reduce([e * r - X, X + e * r - 1, b * ry - Y, Y + (.62 + room) * ry - 1]); gone = np.maximum.reduce([-(X + c * r), X - c * r - 1, -(Y + (.75 + room) * ry), Y - c * ry - 1])
    return (whole > 0) & (gone < 0), gone >= 0


def _way(plan, L, times, w, h):
    """(the camera's own numbers, screen(numbers) -> ux, vx, uy, vy at each time: a point p of the painting stands at u + v p)."""
    from whatifs import paintlive as PL
    C = plan.get("cam") or {}; T = plan.get("span") or [0, plan["secs"]]; f0 = max(w / L.w, h / L.h); A, B = L.w * f0 / w, L.h * f0 / h; t = np.asarray(times, float)
    near, size, shift = float(L.L.get("near", 0)), float(L.L.get("size", 1)), L.L.get("shift", [0, 0])
    if PL._cam_keys(C):
        K = [list(k) for k in C["keys"]]
        def screen(q):
            c = np.array([PL.cam_clamp(*PL.cam_at({"keys": [[k[0], k[1] + q[0], k[2] + q[1], k[3] * q[2], *k[4:]] for k in K]}, x - T[0]), w, h) for x in t]); X, Y, z = c.T
            return .5 + (.5 - .5 * A * size - X + shift[0]) * z, A * size * z, .5 + (.5 - .5 * B * size - Y + shift[1] * w / h) * z, B * size * z
        return (0.0, 0.0, 1.0), screen, lambda q: {**C, "keys": [[k[0], round(float(k[1] + q[0]), 4), round(float(k[2] + q[1]), 4), round(float(k[3] * q[2]), 4), *k[4:]] for k in K]}
    u = np.clip((t - T[0]) / max(1e-6, T[1] - T[0]), 0, 1); e = 1 - (1 - u) ** 2 if C.get("ease") == "out" else PL.smooth(u) if C.get("ease") == "io" else u; push, at, sl = C.get("push", [1.03, 1.12]), C.get("at", [.5, .5]), C.get("slide", [0, 0]); g = .45 + near
    ox, oy = sl[0] * e * (near - .3) + shift[0], (sl[1] * e * (near - .3) + shift[1]) * w / h      # both are parts of the width in the drawer
    def screen(q): k = (q[2] + (q[3] - q[2]) * e) * size; return q[0] + ox - A * k * q[0], A * k, q[1] + oy - B * k * q[1], B * k
    return (float(at[0]), float(at[1]), 1 + (push[0] - 1) * g, 1 + (push[1] - 1) * g), screen, lambda q: {**C, "at": [round(float(v), 4) for v in q[:2]], "push": [round(float(1 + (v - 1) / g), 4) for v in q[2:]]}


def weigh(way, tracks, times, asp, rest=None, room=0.0):
    """(seconds in which a standing face is cut, seconds in which two that nearly touch are shown nearer than at rest or for the first time, whole faces a moment) of a camera's way."""
    ux, vx, uy, vy = way; n = len(times); dt = (times[-1] - times[0]) / max(1, n - 1); cut = close = 0.0; seen = []
    H = np.array([[q if q else (np.nan,) * 3 for q in t] for t in tracks], float).reshape(len(tracks), n, 3); X, Y, r = ux + vx * H[..., 0], uy + vy * H[..., 1], vx * H[..., 2]; bad, out = _state(X, Y, r, asp, room); there = np.isfinite(X); bad &= there & (r >= LEAST_R); out |= ~there
    step = np.hypot(np.diff(H[..., 0], axis=1), np.diff(H[..., 1], axis=1)); stands = np.zeros_like(bad); ok = step < STILL; stands[:, 1:] |= ok; stands[:, :-1] |= ok; bad &= stands
    cut = float(bad.any(axis=0).sum() * dt) if len(tracks) else 0.0; twos = {}
    for i in range(len(tracks)):
        for j in range(i):
            touch = np.hypot(X[i] - X[j], (Y[i] - Y[j]) / asp) - r[i] - r[j] < CLOSE * np.minimum(r[i], r[j]); on = touch & ~out[i] & ~out[j] & (np.minimum(r[i], r[j]) >= LEAST_R)
            if on.any(): twos[(j, i)] = (on, r[i])
    for k, (on, size) in twos.items():
        least = rest.get(k) if rest is not None else float(size[on].min()); close += float((on & (size > (least or 0) * NEARER)).sum() * dt)
    return cut, close, (~bad & ~out), {k: float(s[on].min()) for k, (on, s) in twos.items()}


def framed(plan, L, eyes=(), w=1920, h=1080):
    """(the camera that keeps every face whole or out, seconds cut before, after), or None: it is right as it is, or nothing better is found."""
    T0 = float((plan.get("span") or [0])[0]); times = np.linspace(T0, T0 + float(plan["secs"]), STEPS); tracks = _tracks(L, eyes, times); asp = w / h
    if not tracks: return None
    own, screen, cam = _way(plan, L, times, w, h); base = screen(own); cut0, close0, whole0, rest = weigh(base, tracks, times, asp)
    if cut0 <= CUT_S and close0 <= CUT_S: return None
    kept = whole0.mean(axis=1) >= .6; mid = lambda W: ((.5 - W[0]) / W[1], (.5 - W[2]) / W[3]); m0 = mid(base)
    def hurt(q):
        W = screen(q)
        if min(np.min(-W[0]), np.min(W[0] + W[1] - 1), np.min(-W[2]), np.min(W[2] + W[3] - 1)) < min(0.0, np.min(-base[0]), np.min(base[0] + base[1] - 1), np.min(-base[2]), np.min(base[2] + base[3] - 1)) - 1e-6: return None      # beyond the painting's rim
        cut, close, whole, _r = weigh(W, tracks, times, asp, rest, ROOM); m = mid(W); lost = float((whole0[kept] & ~whole[kept]).mean()) if kept.any() else 0.0
        far = np.mean(9 * ((m[0] - m0[0]) ** 2 + (m[1] - m0[1]) ** 2) + 2.6 * np.log(W[1] / base[1]) ** 2); still = abs((W[1][-1] - W[1][0]) - (base[1][-1] - base[1][0])); return cut * 3 + close * 3 + lost * 20 + far + .3 * still, cut, close, lost
    best, got = own, hurt(own); keyed = len(own) == 3
    if keyed: tries = [(x, y, z) for x in np.linspace(-.24, .24, 9) for y in np.linspace(-.24, .24, 9) for z in (1, 1.05, 1.1, 1.18, 1.27, 1.38)]
    else:
        flat = min(own[2:]); tries = [(x, y, a, b) for x in np.linspace(0, 1, 9) for y in np.linspace(0, 1, 9) for a, b in dict.fromkeys([(own[2] + i, own[3] + j) for i in OVER for j in OVER if abs(i - j) <= .1] + [(flat + i, flat + i) for i in OVER]) if 1 <= a <= max(K_MOST, own[2]) and 1 <= b <= max(K_MOST, own[3])]
    for fine in (None, .06, .03, .015):
        if fine: tries = [tuple(b + d * fine * (1 if i < 2 else .4) for i, (b, d) in enumerate(zip(best, D))) for D in np.array(np.meshgrid(*[(-1, 0, 1)] * len(own))).reshape(len(own), -1).T]
        if fine and not keyed: tries = [(min(1, max(0, q[0])), min(1, max(0, q[1])), max(1.0, q[2]), max(1.0, q[3])) for q in tries]
        for q in tries:
            c = hurt(q)
            if c and c[0] < got[0]: best, got = q, c
    return (cam(best), round(float(cut0), 2), round(float(got[1]), 2)) if best is not own and got[1] + got[2] <= .5 * (cut0 + close0) and got[3] <= .1 else None


# ------------------------------------------------------------------ a nearer view cut out of a painting (1 Jan 2027: a king lost his head and crown in the cut, a flame was cut off)
NEAR_MOST, LONE_MOST, LONE_S, WHOLE_S, FREE = 1.6, 2.0, 2.5, 2.0, 1.12      # so much nearer at most; a face or a hand alone, and so long; the whole painting stands so long once a scene; under this it is a slow push, no nearer view
ON_HEAD = re.compile(r"\b(?:crown|tiara|diadem|hat|helmet|helm|hood|cap|bonnet|turban|headdress|headscarf|veil|wreath|plume|horns?|antlers?|topknot|bun|halo)s?\b", re.I)
THING = re.compile(r"\b(?:flames?|fire|candles?|torch(?:es)?|lanterns?|lamps?|match|letters?|notes?|pages?|maps?|scrolls?|books?|keys?|rings?|coins?|seals?|photographs?|signs?|trays?|glasses|cups?|hooks?|knife|knives|swords?|hands?|fists?|fingers?|crowns?)\b", re.I)


def head_box(q, asp, high=False, beard=False):
    """[x0, y0, x1, y1] of a head with what tells who it is: hair, beard, and a crown or a hat where one is worn. q = (x, y, r), r in parts of the painting's width; asp = its width by its height. It ends at the painting's own rim."""
    x, y, r = q; s = r * asp; return [max(0.0, x - 1.25 * r), max(0.0, y - (2.4 if high else 1.5) * s), min(1.0, x + 1.25 * r), min(1.0, y + (1.9 if beard else 1.3) * s)]


def allowed(heads, thing, want, secs, others=(), lone=False):
    """The frame a nearer view of a painting may show. All boxes are [x0, y0, x1, y1] in parts of the painting. heads = those the view is about (wholly inside); thing = the box of what the scene is about, None = it is about no thing, "?" = it
    is, and nobody knows where it is; want = the frame asked for; others = heads that are wholly inside or wholly outside, and no body stands there without its head; lone = a face or a hand alone. Nothing known, or no room = the whole painting."""
    w, h = want[2] - want[0], want[3] - want[1]; near = 1 / max(w, h); a, b = w * near, h * near; c = ((want[0] + want[2]) / 2, (want[1] + want[3]) / 2); must = [list(q) for q in heads] + ([list(thing)] if isinstance(thing, (list, tuple)) else [])
    lay = lambda x, y, z: [x - a / z / 2, y - b / z / 2, x + a / z / 2, y + b / z / 2]; most = min(near, LONE_MOST if lone and secs <= LONE_S else NEAR_MOST)
    if thing == "?" or not must: most = 1.0
    e = 1e-6; got = None
    def lost(f):
        bad = sum(max(0.0, f[0] - q[0]) + max(0.0, f[1] - q[1]) + max(0.0, q[2] - f[2]) + max(0.0, q[3] - f[3]) for q in must)
        for q in others:
            part = max(0.0, min(f[2], q[2]) - max(f[0], q[0])) * max(0.0, min(f[3], q[3]) - max(f[1], q[1])); size = (q[2] - q[0]) * (q[3] - q[1]); tall = q[3] - q[1]
            if e < part < size - e: bad += .05 + min(part, size - part)
            elif part <= e and q[3] <= f[1] + e and f[1] - q[3] < 3 * tall and min(f[2], q[2]) - max(f[0], q[0]) > .3 * (q[2] - q[0]): bad += .05      # a body whose head stands above the frame
        return bad
    for z in [most / 1.03 ** k for k in range(int(np.log(most) / np.log(1.03)) + 1)] + [1.0]:
        xs, ys = ([min(1 - s / z / 2, max(s / z / 2, m))] + list(np.linspace(s / z / 2, 1 - s / z / 2, 25)) for s, m in ((a, c[0]), (b, c[1]))); best = min(((lost(lay(x, y, z)), (x - c[0]) ** 2 + (y - c[1]) ** 2, x, y) for x in xs for y in ys), key=lambda q: (round(q[0], 6), q[1])); got = lay(*best[2:], z)
        if best[0] <= e: break
    return [round(float(v), 5) for v in got]


def _views(plan, L, times, w, h):
    """(the frames [x0, y0, x1, y1] of the painting that the camera shows at those times, a camera's place and zoom for such a frame)."""
    own, screen, _cam = _way(plan, L, times, w, h); ux, vx, uy, vy = screen(own); f0 = max(w / L.w, h / L.h); A, B = L.w * f0 / w * float(L.L.get("size", 1)), L.h * f0 / h * float(L.L.get("size", 1)); sh = L.L.get("shift", [0, 0])
    def key(f): z = min(1 / (A * (f[2] - f[0])), 1 / (B * (f[3] - f[1]))); return [round((f[0] + f[2]) / 2 * A + .5 - .5 * A + sh[0], 4), round((f[1] + f[3]) / 2 * B + .5 - .5 * B + sh[1] * w / h, 4), round(max(1.0, z), 4)]
    return [[-ux[i] / vx[i], -uy[i] / vy[i], (1 - ux[i]) / vx[i], (1 - uy[i]) / vy[i]] for i in range(len(times))], key


def nearer(plan, L, tracks, times, w, h):
    """The camera of a view that stands nearer than its painting, by the law above, or None: it is no nearer view, or right as it is. A nearer view that is its scene's only one (plan["alone"]) ends on the whole painting."""
    F, key = _views(plan, L, times, w, h); near = [1 / max(f[2] - f[0], f[3] - f[1]) for f in F]; asp = L.w / L.h; T0, secs = float(times[0]), float(plan["secs"])
    if max(near) <= FREE: return None
    boxes = []
    for t in tracks:      # the whole way of a head that stands or only sways; whoever walks crosses the edge by right
        q = [t[i] for i in range(len(t)) if t[i] and t[i][2] >= LEAST_R and any(0 <= j < len(t) and t[j] and np.hypot(t[i][0] - t[j][0], t[i][1] - t[j][1]) < STILL for j in (i - 1, i + 1))]
        if q: b = [head_box(x, asp, plan.get("high"), plan.get("beard")) for x in q]; boxes.append([min(x[0] for x in b), min(x[1] for x in b), max(x[2] for x in b), max(x[3] for x in b)])
    thing = plan.get("thing"); inside = lambda q, f: f[0] <= (q[0] + q[2]) / 2 <= f[2] and f[1] <= (q[1] + q[3]) / 2 <= f[3]; ends = (F[0], F[-1]); mine = [q for q in boxes if any(inside(q, f) for f in ends)]; rest = [q for q in boxes if q not in mine]
    if not boxes and not thing and not plan.get("who"): thing = [.5, .5, .5, .5]; free = True      # a place without anybody: nothing can be cut, only the measure holds
    else: free = False
    if free: got = [f if n <= NEAR_MOST else allowed((), [(f[0] + f[2]) / 2, (f[1] + f[3]) / 2] * 2, f, secs) for f, n in zip(ends, (near[0], near[-1]))]
    else: got = [f if n <= 1.02 else allowed(mine, thing, f, secs, rest) for f, n in zip(ends, (near[0], near[-1]))]
    moved = max(abs(x - y) for f, g in zip(ends, got) for x, y in zip(f, g)) > .004; a, b = key(got[0]), key(got[1]); back = bool(plan.get("alone")) and secs >= WHOLE_S + 1.6 and min(1 / max(g[2] - g[0], g[3] - g[1]) for g in got) > 1.02
    if not moved and not back: return None
    if not getattr(L, "film", None) and a == b and a[2] <= 1.02: b = [*b[:2], 1.05]      # a still painting is never a frozen picture
    at = lambda t: round(float(t), 3)
    if back: return {"keys": [[0.0, *a, 0], [at(secs - WHOLE_S - 1.0), *b, 0, "io"], [at(secs - WHOLE_S), .5, .5, 1.0, 0], [at(secs), .5, .5, 1.0 if getattr(L, "film", None) else 1.03, 0]]}
    return {"keys": [[0.0, *a, 0, "io"], [at(secs), *b, 0]]}


SEEN = ".faces.json"      # beside a silent film of a Short: where every face stands in it, so that no letter is laid on its eyes
def seen(plan, layers):
    """[(seconds from the view's start, x, y, r)] of every face this view shows, as the finished camera shows it, x and r parts of the picture's width, y of its height; None = the view is not one painting alone: look at the drawn picture."""
    from whatifs import paintlive as PL
    pictures = [L for L in layers if not isinstance(L, dict)]
    if plan.get("cuts") or len(pictures) != 1 or type(pictures[0]) is not PL.Layer or "path" in pictures[0].L or not plan.get("secs"): return None
    L, w, h = pictures[0], int(plan.get("w") or 1920), int(plan.get("h") or 1080); T0 = float((plan.get("span") or [0])[0]); times = np.linspace(T0, T0 + float(plan["secs"]), STEPS); out = []
    F = _views(plan, L, times, w, h)[0]; tracks = _tracks(L, plan.get("faces") or (), times)
    for t in tracks: out += [(float(at - T0), float((q[0] - f[0]) / (f[2] - f[0])), float((q[1] - f[1]) / (f[3] - f[1])), float(q[2] / (f[2] - f[0]))) for at, f, q in zip(times, F, t) if q]
    return [q for q in out if -.1 < q[1] < 1.1 and -.1 < q[2] < 1.1] if tracks else None


def crop(im, near, at=(.5, .45), said="", faces=(), people=0):
    """A picture cut nearer and back at its size, by the same law; said = what is known of who and what is in it; faces = every face the look named ([x, y, r], r in parts of its height), people = how many of ours are in it. Only the look can say that
    nobody was missed (by colour alone a hand passes for a head, and a shaded head for none: 13 paintings of 1 Jan): fewer faces named than people, or a thing named whose place nobody knows = the whole picture."""
    if len(faces) < max(1, int(people or 0)): return im
    h, w = im.shape[:2]; x, y = (min(1 - .5 / near, max(.5 / near, float(v))) for v in at[:2]); want = [x - .5 / near, y - .5 / near, x + .5 / near, y + .5 / near]; boxes = [head_box(q, w / h, bool(ON_HEAD.search(said)), "beard" in said.lower()) for q in _both(rounds(im), faces, h / w)]
    mine = [q for q in boxes if want[0] <= (q[0] + q[2]) / 2 <= want[2] and want[1] <= (q[1] + q[3]) / 2 <= want[3]]; f = allowed(mine, "?" if THING.search(said) else None, want, 9.0, [q for q in boxes if q not in mine]); x0, y0, x1, y1 = int(f[0] * w), int(f[1] * h), int(np.ceil(f[2] * w)), int(np.ceil(f[3] * h))
    return im if f[2] - f[0] > .99 else cv2.resize(im[max(0, y0):y1, max(0, x0):x1], (w, h), interpolation=cv2.INTER_CUBIC)


COMES = re.compile(r"\b(?:walk|step|run|come|rush|burst|fly|fall|crash|slide|swim|ride|lean|peek|look|climb|creep|jump|leap|roll|sail|float)(?:s|es|ing)?\s+(?:back\s+)?(?:in|into|out|past|through)\b|\b(?:enter|leave|vanish|throw|hurl|fling|toss|drag|push|pull|knock|sweep)(?:s|es|ing)?\b", re.I)


def known(plans, at, script):
    """The plans with what the film knows of their painting: "faces" (every face with eyes the look named) and "edge" (in this scene somebody comes in, goes or is thrown: there the picture's edge belongs to the deed). at = the shot of each plan."""
    painted = (script or {}).get("painted") or {}; shots = painted.get("shots") or []; by = {os.path.basename(str(f.get("pic"))): f for f in (painted.get("fields") or {}).values() if isinstance(f, dict) and f.get("pic")}; out = []
    for P, i in zip(plans, at):
        L = next((l for l in P.get("was") or P.get("layers") or [] if isinstance(l, dict) and l.get("pic")), None) if isinstance(P, dict) else None      # under a clip too it is the painting that is known
        if L is None: out.append(P); continue
        f = by.get(os.path.basename(str(L["pic"]))) or {}; faces = [[float(v) for v in q[:3]] for q in (f.get("eyes") or f.get("faces") or [f.get("face"), f.get("face2")]) if isinstance(q, (list, tuple)) and len(q) >= 2]
        s = shots[i] if isinstance(i, int) and 0 <= i < len(shots) and isinstance(shots[i], dict) else {}; told = " ".join(str(g.get("does") or "") for g in (s.get("flow") or {}).get("goes") or [] if isinstance(g, dict))
        who = [x for x in (s.get("flow") or {}).get("who") or [] if isinstance(x, dict)]; looks = " ".join(str(x.get(k) or "") for x in who for k in ("called", "look", "clothes")) + " " + str((s.get("flow") or {}).get("worn") or "")
        near = bool(L.get("closer")) or bool(P.get("again")); only = bool(L.get("closer")) and sum(j == i for j in at) == 1      # a borrowed painting looked at nearer, and its scene has no other view
        out.append({**P, **({"faces": faces} if faces else {}), **({"edge": True} if COMES.search(told) else {}), **({k: v for k, v in (("who", bool(who)), ("high", bool(ON_HEAD.search(looks))), ("beard", "beard" in looks.lower()), ("thing", "?" if THING.search(told) else ""), ("alone", only)) if v} if near else {})})
    return out


def may_near(x, i, script):
    """May this scene's deed be shown once more, nearer: every head in it has a place the look named, and it is about no thing whose place nobody knows. Else the repeat would be the very same picture."""
    q = known([{**x, "again": True}], [i], script)[0]; return bool(q.get("faces")) and not q.get("thing")


def settle(plan, layers, ep=""):
    """The camera of a view that shows one painting (or its clip) alone, moved as little as needed. plan["faces"] = the faces the look named; plan["edge"] = somebody comes in or is thrown out in this scene: its deed needs the edge, it stays as it is.
    The same on every machine, whichever part it draws. Never raises: where nothing better is found the view stays as it was planned."""
    from whatifs import paintlive as PL
    try:
        pictures = [L for L in layers if not isinstance(L, dict)]
        if any(isinstance(l, dict) and (l.get("film") or {}).get("own") for l in plan.get("layers") or []): return plan      # our own movement framed every face itself, in several shots: the camera over them stands
        if plan.get("cuts") or len(pictures) != 1 or type(pictures[0]) is not PL.Layer or "path" in pictures[0].L or not plan.get("secs"): return plan
        L, w, h = pictures[0], int(plan.get("w") or 1920), int(plan.get("h") or 1080)
        if not plan.get("edge") and (got := framed(plan, L, plan.get("faces") or (), w, h)): plan["cam"] = got[0]
        if plan.get("who") or plan.get("thing") or plan.get("alone"):      # a nearer view of a scene of ours: last, for it only ever shows more
            T0 = float((plan.get("span") or [0])[0]); times = np.linspace(T0, T0 + float(plan["secs"]), STEPS); cam = nearer(plan, L, _tracks(L, plan.get("faces") or (), times), times, w, h)
            if cam: plan["cam"] = {**{k: v for k, v in (plan.get("cam") or {}).items() if k == "word"}, **cam}
    except Exception as e: print(f"[WARN] a view keeps its planned camera ({type(e).__name__}: {str(e)[:120]})", flush=True)
    return plan
