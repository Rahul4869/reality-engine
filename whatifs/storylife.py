"""THE STORY ROAD, life in a picture that stands: who stands in it is cut out of it, breathes and starts at a sound, in every film; a film that still stands too long gets a push, then one small thing in the air, before it is refused. See docs/CURRENT/SYSTEM.md."""
# WHY (25 Dec 2026, the help desk's rulings): people live in every standing shot, and a limit first MENDS, then refuses. Each step is measured on the shots before they are joined, with storycam's and filmjudge's own measures; the finished film is judged as before (storyrun.seen).
# WHAT WAS SEEN that day on ten pictures of ours: a breath alone, however deep, is no movement for the eye nor for the measure; leaves' shadows lie on faces like dirt; what helps is the figure itself, loose from its ground.
# Nothing is bought: the cutter is our own (storymask), its cut is asked for its faults, and a picture without a clean cut keeps its ground and its figure together.
from __future__ import annotations
import hashlib, math, os, re

from whatifs.core import log, scrub

SHARE = (0.012, 0.75)              # a figure smaller than this share of the picture is part of the place, one wider than this share of its width is a table with people round it: that one only comes nearer
BREATH, SWAY, START, LEAN = 0.013, 0.9, 0.035, 2.0      # how far a figure rises with a breath and with a start at a sound (of its height), how far it leans to and fro on its foot, and at a start (degrees)
HELD = 0.07                        # what lies under a figure's lower edge (a cloth in its fingers) goes with it, and less and less over so much of the picture's height
SAME = 26.0                        # so little apart (of 255) are the colours on both sides of a cut that went through one thing
NEARER = 0.035                     # so much nearer than its place it has come at the end of the shot
FAR = re.compile(r"cricket|^bee$|^fly$|gulls|hail|pigeons|rain|_far$|leaves|wind|hum|^fan$|motor|panting|shower|siren|snor|tap_run|burner|fizz|^steam$|vacuum|typewriter|keyboard|brushing|bath_fill|clock|bubbles|frying|^stop$|^go$")      # sounds that go on, or of the place: nobody starts at them
AIR = ((r"\bsnow\w*|\bblizzard", "snow"), (r"\brain\w*|\bstorm\w*|\bdownpour", "rain"))      # what the scene itself says lies in its air; else it is the dust in the light


# ------------------------------------------------------------------ a film of the stage: a protected hold stands on purpose
HOLDS_MOST, HOLDS_ALL_S = 3, 4.0      # of one film: so many holds and so many seconds of them are wanted stillness; more is a film that stands still


def _wanted(rows):
    """[(row, share of its shot, seconds, wanted?)] of every protected hold of a film, in the order of its rows: wanted while the film has had no more than the most."""
    from whatifs import stagerows as SR
    n, all_s, out = 0, 0.0, []
    for i, r in enumerate(rows):
        for at, secs, _who in SR.holds(r) if isinstance(r, dict) else []:
            n += 1; all_s += secs; out.append((i, at, secs, n <= HOLDS_MOST and all_s <= HOLDS_ALL_S + 1e-9))
    return out


def hold_faults(rows):
    """[(row, why)] of the protected holds over the most, each a fault the writer gets back."""
    return [(i, f"this hold is one too many: at most {HOLDS_MOST} holds a film and {HOLDS_ALL_S:g} s in all") for i, _at, _secs, ok in _wanted(rows) if not ok]


def wanted_stills(rows, clock):
    """[[from, to]] film seconds in which the picture may stand because a wanted hold says so (comiccheck)."""
    from whatifs import comicwrite as CW
    start = [CW._start(r, clock) for r in rows]; ends = start[1:] + [clock["words"][-1]["t1"] if clock.get("words") else 0.0]; out = []
    for i, at, secs, ok in _wanted(rows):
        a = start[i] + at * (ends[i] - start[i])
        if ok and min(ends[i], a + secs) > a: out.append([round(a, 3), round(min(ends[i], a + secs), 3)])
    return out


# ------------------------------------------------------------------ who stands there
STILL_SPARE = 5.0      # 27 Dec 2026: the finished film measured up to 3.2 per cent more than its shots together (22.1 -> 25.3, 22.2 -> 25.1) and was held when all of it was paid: the mending goes on until there is room


def loose(pic, wd, name):
    """(the place without its figures, [(figure with its see-through ground, (left, top, right, bottom) of it in shares, the dot of the picture at which it begins)], what each of them holds: see _held) of one picture, back to front. Raises when there is no clean cut."""
    import cv2, numpy as np
    from whatifs import storymask as MASK
    g = cv2.imread(pic); H, W = g.shape[:2]; m = MASK.masked(pic, os.path.join(wd, f"{name}_mask.png")); a = MASK.whole(cv2.imread(m, 0).astype(np.float32) / 255); d = MASK.measured(g, a)
    if bad := next((k for k, most in (("soft", MASK.SOFT), ("rim", MASK.RIM), ("holes", MASK.HOLES), ("ghost", MASK.GHOST)) if d.get(k, 0.0) > most), ""): raise ValueError(f"its cut is not clean: {bad} {d[bad]:.3f}")
    n, lab, st, _ = cv2.connectedComponentsWithStats(np.uint8(a > 0.35)); near = cv2.dilate(lab.astype(np.uint8), np.ones((9, 9), np.uint8)) if n < 250 else None; c = MASK.bare(g, a); out = []
    if near is None: raise ValueError("its cut is in pieces")
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if area < SHARE[0] * W * H: continue
        l, t, r, b = max(0, x - 6), max(0, y - 6), min(W, x + w + 6), min(H, y + h + 6); out.append((np.dstack([c, np.uint8(a * (near == i) * 255 + 0.5)])[t:b, l:r], (x / W, y / H, (x + w) / W, (y + h) / H), (l, t)))
    if not out: raise ValueError("nobody stands in it")
    on = np.zeros((H, W), np.uint8); r = max(5, W // 90)
    for f, _b, (l, t) in out: on[t:t + f.shape[0], l:l + f.shape[1]] |= np.uint8(f[:, :, 3] > 8)
    from whatifs import leftover as LO
    q = 4; best = None
    for wider in (1, 1.8, 2.6):      # the filled place is held against what lies round it: where a rest of the figure ran into it, the hole is cut wider; the best of three stays
        k = round(r * wider); hole = cv2.dilate(on, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1,) * 2))
        small = cv2.inpaint(cv2.resize(g, (W // q, H // q), interpolation=cv2.INTER_AREA), cv2.resize(hole, (W // q, H // q), interpolation=cv2.INTER_NEAREST), 5, cv2.INPAINT_TELEA)
        fill = cv2.GaussianBlur(cv2.resize(small, (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 3); s = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 3)[:, :, None]
        now = np.uint8(g * (1 - s) + fill * s); odd = LO.stands_out(small, cv2.resize(hole, (W // q, H // q), interpolation=cv2.INTER_NEAREST) > 0)
        if best is None or odd < best[0]: best = odd, now
        if best[0] <= LO.STRANGE_MOST: break
    place = best[1]; out.sort(key=lambda f: f[1][3]); return place, out, [_held(g, place, a, on, f, l, t) for f, _b, (l, t) in out]

def _held(g, place, a, on, f, l, t):
    """What hangs on one figure: (how much of the figure's own movement it takes, 1 at the figure's edge and less and less away from it, the place with that part as it was drawn, the dot at which both begin). It is what lies close under a lower edge (the
    cloth in its fingers), and what has the figure's own colour across the edge (a cut went through one thing). Without it a finger leaves the cloth it pulls up and a smear shows between them (FLOAT, 25 Dec 2026)."""
    import cv2, numpy as np
    H, W = g.shape[:2]; me = np.zeros((H, W), bool); me[t:t + f.shape[0], l:l + f.shape[1]] = f[:, :, 3] > 90; edge = me & ~np.vstack([me[1:], np.ones((1, W), bool)]); up, down = max(4, round(0.02 * H)), max(8, round(HELD * H)); w = np.zeros((H, W), np.float32); had = np.zeros(W, np.float32)
    for y in range(H): had = np.maximum(had - 1 / down, edge[y]); w[y] = had
    had = np.zeros(W, np.float32)
    for y in range(H - 1, -1, -1): had = np.maximum(had - 0.5 / up, 1.5 * edge[y]); w[y] = np.maximum(w[y], np.minimum(1.0, had) * me[y])
    soft = lambda q, s: cv2.GaussianBlur(q.astype(np.float32), (0, 0), s); side = lambda q: soft(g * q[:, :, None], W / 100) / (soft(q, W / 100)[:, :, None] + 1e-6); rim = me & ~(cv2.erode(np.uint8(me), np.ones((3, 3), np.uint8)) > 0); rim[-3:] = rim[:, :3] = rim[:, -3:] = False
    far = np.abs(side(me & (a > 0.97)) - side(a < 0.03)).max(2); same = rim & (soft(far * rim, W / 60) / (soft(rim, W / 60) + 1e-6) < SAME)
    if same.any(): w = np.maximum(w, 1 - cv2.distanceTransform(np.uint8(~same), cv2.DIST_L2, 5) / down)
    w = np.clip(soft(np.maximum(w, 0), W / 90) * 1.15, 0, 1); w[w < 0.02] = 0
    if not w.any(): return np.zeros((1, 1), np.float32), place[:1, :1], (0, 0)      # it is cut off by the picture's own edge: nothing lies under it
    ys, xs = np.nonzero(w); (x0, y0), (x1, y1) = (max(0, int(v.min()) - 60) for v in (xs, ys)), (min(n, int(v.max()) + 60) for v, n in ((xs, W), (ys, H)))
    base = place.copy(); own = np.zeros((H, W), bool); own[t:t + f.shape[0], l:l + f.shape[1]] = f[:, :, 3] > 0; others = cv2.dilate(np.uint8((on > 0) & ~own), np.ones((9, 9), np.uint8)) > 0; mine = np.where(w > 0.8, a < 0.5, (w > 0) & (a < 0.01)) & ~others; c = np.zeros_like(g); c[t:t + f.shape[0], l:l + f.shape[1]] = f[:, :, :3]; b = a[mine][:, None]
    under = (g[mine] - c[mine] * b) / (1 - b); good = ((under > -8) & (under < 263) & (np.abs(under - g[mine]) < 90)).all(1)[:, None]; base[mine] = np.uint8(np.clip(np.where(good, under, base[mine]) + 0.5, 0, 255)); return w[y0:y1, x0:x1], base[y0:y1, x0:x1], (x0, y0)      # under its soft edge lies what makes the drawn picture again

def pose(i, box, t, secs, starts):
    """How figure i stands at second t: (how much taller, how much wider, degrees of its lean, how much nearer). It never sinks under its drawn size: what lies behind it is covered. starts = the seconds of the sounds it starts at."""
    wide = box[2] - box[0] > SHARE[1]; long = 2.3 + 0.37 * (i % 3); b = 0.5 - 0.5 * math.cos(2 * math.pi * (t / long + 0.31 * i)); s, way = 0.0, 0.0
    for n, at in enumerate(starts):
        d = t - at - 0.05 * i
        if 0 <= d < 0.9: k = math.exp(-max(0.0, d - 0.09) / 0.20) * math.sin(min(1.0, d / 0.09) * math.pi / 2) * math.cos(2 * math.pi * 2.4 * max(0.0, d - 0.09)); s += k; way += k * (-1) ** (n + i)
    lean = 0.0 if wide else SWAY * math.sin(2 * math.pi * (t / (1.35 * long) + 0.23 * i)) + LEAN * way
    return BREATH * b + START * s, 0.5 * BREATH * b - 0.4 * START * s, lean, NEARER * min(1.0, t / max(0.1, secs))

def drawn(place, figures, see, t, secs, starts, size, held=(), air=None):
    """The picture at second t: the place, what they hold, and every figure on its foot. see = how a dot of `place` lies in the picture then, 3 by 3. air = what lies in the air behind them (a function of the picture): on a face it looks like dirt."""
    import cv2, numpy as np
    H, W = place.shape[:2]; out = cv2.warpAffine(place, see[:2], size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32); ways = []
    for i, (_f, box, _at) in enumerate(figures):
        tall, wide, lean, up = pose(i, box, t, secs, starts); px, py = (box[0] + box[2]) / 2 * W, box[3] * H; r = math.radians(lean); at = np.float64([[1, 0, px], [0, 1, py], [0, 0, 1]])
        ways.append(see @ at @ np.float64([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]]) @ np.diag([(1 + up) * (1 + wide), (1 + up) * (1 + tall), 1.0]) @ np.linalg.inv(at))
    def lies(m, h, w):      # only where it lies: (left, top, right, bottom) in the picture
        ends = m[:2] @ np.float64([[0, w, 0, w], [0, 0, h, h], [1, 1, 1, 1]]); return [max(0, math.floor(e.min())) for e in ends] + [min(n, math.ceil(e.max())) for e, n in zip(ends, size)]
    for m, (w, base, (l, u)) in zip(ways, held):
        x0, y0, x1, y1 = lies(see @ np.float64([[1, 0, l], [0, 1, u], [0, 0, 1]]), *w.shape)
        if x1 <= x0 or y1 <= y0: continue
        q = np.float32(np.linalg.inv(see)[:2]), np.float32(np.linalg.inv(m)[:2]); X, Y = np.meshgrid(np.arange(x0, x1, dtype=np.float32), np.arange(y0, y1, dtype=np.float32)); (ax, ay), (bx, by) = ((v[0, 0] * X + v[0, 1] * Y + v[0, 2] - l, v[1, 0] * X + v[1, 1] * Y + v[1, 2] - u) for v in q)
        k = cv2.remap(w, ax, ay, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0); on = k > 0.01; out[y0:y1, x0:x1][on] = cv2.remap(base, ax + (bx - ax) * k, ay + (by - ay) * k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[on]
    if air: out = air(out).astype(np.float32)
    for m, (f, _box, (l, u)) in zip(ways, figures):
        m = m @ np.float64([[1, 0, l], [0, 1, u], [0, 0, 1]]); x0, y0, x1, y1 = lies(m, *f.shape[:2])
        if x1 <= x0 or y1 <= y0: continue
        m = np.float64([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]]) @ m; q = cv2.warpAffine(f, m[:2], (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)).astype(np.float32); a = q[:, :, 3:] / 255; here = out[y0:y1, x0:x1]; here *= 1 - a; here += q[:, :, :3] * a
    return np.clip(out, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ a finished clip of a standing picture, and its own camera
def _way(clip):
    """The camera's own way in a clip of a picture that stands: from the first small picture to each, 3 by 3, as it was found and drawn smooth; (None, None) = it was not found, or it jolts."""
    import numpy as np
    from whatifs import storycam as CAM
    f = CAM.small(clip); now, ways = np.eye(3), [np.eye(3)]
    for a, b in zip(f, f[1:]):
        m, all_ = CAM._step(a, b)
        if all_ < 0.6: return None, None
        now = np.vstack([m, [0, 0, 1]]) @ now; ways.append(now)
    if len(ways) < 6: return None, None
    v = np.array([[m[0, 0], m[1, 0], m[0, 2], m[1, 2]] for m in ways]); n = len(v); w, h = CAM.SEE; fit = []
    for i in range(n): a = max(0, min(i - 2, n - 5)); fit.append([np.polyfit(np.arange(a, a + 5) - i, v[a:a + 5, j], 2)[2] for j in range(4)])      # over five pictures: a pan that stops at the edge still stops, a shaking camera is noticed
    ends = np.float64([[0, w, 0, w, w / 2], [0, 0, h, h, h / 2], [1, 1, 1, 1, 1]]); smooth = [np.float64([[a, -b, x], [b, a, y], [0, 0, 1]]) for a, b, x, y in fit]
    return (ways, smooth) if max(np.abs((m - n) @ ends).max() for m, n in zip(ways, smooth)) < 2.6 else (None, None)

def _picture(clip, ways):
    """(the whole picture a clip goes over, put together from its own frames, how a dot of the first frame lies in it)."""
    import cv2, numpy as np
    from whatifs import storycam as CAM
    cap = cv2.VideoCapture(clip); n = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT))); fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    def one(j):
        cap.set(cv2.CAP_PROP_POS_FRAMES, min(n - 1, round(j / CAM.STEP * fps))); ok, f = cap.read()
        if not ok: raise RuntimeError("a frame of the shot could not be read")
        return f
    first = one(0); H, W = first.shape[:2]; S = np.diag([W / CAM.SEE[0], H / CAM.SEE[1], 1.0]); big = [S @ m @ np.linalg.inv(S) for m in ways]; c = np.float64([[0, W, 0, W], [0, 0, H, H], [1, 1, 1, 1]])
    lie = np.hstack([np.linalg.inv(m) @ c for m in big]); x0, y0, x1, y1 = min(0.0, lie[0].min()), min(0.0, lie[1].min()), max(float(W), lie[0].max()), max(float(H), lie[1].max())
    if x0 > -0.01 * W and y0 > -0.01 * H and x1 < 1.01 * W and y1 < 1.01 * H: cap.release(); return first, np.eye(3)
    T = np.float64([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]]); size = (math.ceil(x1 - x0), math.ceil(y1 - y0))
    if size[0] * size[1] > 6 * W * H: raise RuntimeError("the shot goes over too wide a picture")
    whole = np.zeros((size[1], size[0], 3), np.float32); had = np.zeros((size[1], size[0]), np.uint8)
    for j in sorted({round(q * (len(big) - 1) / 6) for q in range(7)}):
        f = one(j); m = big[j] @ np.linalg.inv(T)
        if had.any():      # what is found from step to step drifts: it is laid on what is there already
            seen = cv2.warpAffine(whole, m[:2], (W, H)); on = cv2.warpAffine(had, m[:2], (W, H), flags=cv2.INTER_NEAREST) > 0; seen[~on] = f[~on]; g = lambda q: cv2.cvtColor(cv2.resize(np.uint8(np.clip(q, 0, 255)), (W // 2, H // 2), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
            q, all_ = CAM._step(g(seen), g(f)); half = np.diag([0.5, 0.5, 1.0]); m = np.linalg.inv(half) @ np.vstack([q, [0, 0, 1]]) @ half @ m if all_ > 0.5 else m
        inv = np.linalg.inv(m)[:2]; new = cv2.warpAffine(f.astype(np.float32), inv, size, borderMode=cv2.BORDER_REPLICATE); on = cv2.erode(cv2.warpAffine(np.ones((H, W), np.uint8), inv, size, flags=cv2.INTER_NEAREST), np.ones((5, 5), np.uint8), borderValue=0)
        a = np.where(had > 0, np.clip(1 - cv2.distanceTransform(had, cv2.DIST_L2, 5) / (0.03 * W), 0, 1), 1.0).astype(np.float32) * on; whole = whole * (1 - a[:, :, None]) + new * a[:, :, None]; had |= on
    cap.release(); return np.uint8(np.clip(whole, 0, 255)), T

_DONE = {}      # what was cut once in this process: a film is put together more than once (storyrun._mended)

def loosened(clip, wd, name):
    """Who stands in the clip of a standing picture, loose from the ground: {"place", "figures", "held", "way", "in"}. Raises and says why when nobody can be; None = that was said before."""
    import cv2
    from whatifs import storypics as PICS
    key = PICS._print(clip)
    if key not in _DONE:
        _DONE[key] = None; ways, smooth = _way(clip)
        if not ways: raise ValueError("its camera was not found")
        whole, T = _picture(clip, ways); pic = os.path.join(wd, f"{name}.png"); cv2.imwrite(pic, whole); place, figures, held = loose(pic, wd, name); _DONE[key] = {"place": place, "figures": figures, "held": held, "way": smooth, "in": T}
    return _DONE[key]

def before(clip, wd, name):
    """Who stands in front in a clip that nobody was loosened from, for dust lies behind them: {"who": the cutter's mask, "way", "in"}. Raises when its camera was not found."""
    import cv2, numpy as np
    from whatifs import storymask as MASK, storypics as PICS
    key = "before " + PICS._print(clip)
    if key not in _DONE:
        ways, smooth = _way(clip)
        if not ways: raise ValueError("its camera was not found")
        whole, T = _picture(clip, ways); pic = os.path.join(wd, f"{name}.png"); cv2.imwrite(pic, whole); _DONE[key] = {"who": MASK.whole(cv2.imread(MASK.masked(pic, os.path.join(wd, f"{name}_mask.png")), 0).astype(np.float32) / 255), "way": smooth, "in": T}
    return _DONE[key]

def made(clip, out, slow, secs, life=None, starts=(), keys=(), jolts=(), air="", hold=None, up=0.0):
    """The clip once more, as long as it was, with all of it in ONE writing, for each costs it a little of its light: who stands in it (`life`) breathes, sways a little on its foot and starts at the seconds `starts` of the shot; over it the camera
    (storycam's keys and blows) and the air of the scene (storyfx). Dust lies behind them, snow and rain before them. life = what loosened() gives, or before() when nobody is loose. hold = the second of the shot from which they hold their breath: the silence before a punch. up = how far it is lifted out of the app's own text (storyclear)."""
    import cv2, numpy as np
    from whatifs import storycam as CAM, storyclear as CLEAR, storyfx as FX, storylayer as LAY
    cap = cv2.VideoCapture(clip); fps = cap.get(cv2.CAP_PROP_FPS) or 30.0; W, H = (int(cap.get(q)) for q in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT)); S = np.diag([W / CAM.SEE[0], H / CAM.SEE[1], 1.0]); part = out[:-4] + "_part.mp4"; p = LAY.pipe(part, fps); i = 0
    try:
        while (r := cap.read())[0]:
            f, t = r[1], i / fps * slow; now = t if hold is None else min(t, hold)
            back = (lambda q: FX.frame(q, air, now, secs)) if air == "dust" and life else None
            if life:
                way = life["way"]; j = min(len(way) - 1.0, i / fps * CAM.STEP); a = int(j); m = way[a] * (1 - j + a) + way[min(a + 1, len(way) - 1)] * (j - a); see = S @ m @ np.linalg.inv(S) @ np.linalg.inv(life["in"])
                if "who" not in life: f = drawn(life["place"], life["figures"], see, now, secs, starts, (W, H), life["held"], back)
                elif back: who = cv2.warpAffine(life["who"], see[:2], (W, H), borderMode=cv2.BORDER_REPLICATE)[:, :, None]; f = np.uint8(f * who + back(f) * (1 - who) + 0.5)
            if len(keys) > 1 or jolts or (W, H) != (LAY.W, LAY.H): f = LAY.frame(CAM.seen(keys or [{"t": 0.0, "at": [0.5, 0.5], "zoom": 1.0}], jolts, t), f, 0.0)
            f = CLEAR.lifted(f, up)
            p.stdin.write((FX.frame(f, air, t, secs) if air and not back else f).tobytes()); i += 1
    finally: cap.release(); p.stdin.close(); bad = p.wait()
    if bad or not i: raise RuntimeError("the shot could not be written")
    os.replace(part, out); return out


# ------------------------------------------------------------------ the mending of a whole film
def _starts(x, s, hits, units):
    """The seconds of a shot at which who stands in it starts: its sounds, and the first word of a line one of its own figures says; never two within half a second."""
    from whatifs import storycam as CAM
    at = sorted([t - s["start"] for t, w in hits if s["start"] <= t < s["end"] - 0.2 and not CAM.STEPS.search(w) and not FAR.search(w)] + [u["start"] - s["start"] for u in units if u.get("speaker") in x["figures"] and s["start"] <= u["start"] < s["end"] - 0.2]); out = []
    for t in at:
        if not out or t - out[-1] >= 0.5: out.append(round(t, 3))
    return out

def _halted(rows, hits):
    """The shots that lie, wholly or in part, in a second in which the world is stopped (storysound's marks): in it nobody breathes and no dust falls."""
    from whatifs import storysound as SS
    out, at = set(), None
    for t, w in [*sorted(hits), (float("inf"), SS.GO)]:
        if w == SS.STOP and at is None: at = t
        elif w == SS.GO and at is not None: out |= {k for k, s in enumerate(rows, 1) if s["start"] < t and s["end"] > at}; at = None
    return out

def mended(st, pl, bare, shown, hits, units, wd, ep=None, silences=()):
    """The film's shots, with life in those that stand: (1) in EVERY film (the help desk, 25 Dec 2026) who stands is loose from the ground, breathes and starts at a sound; only when the film is still over one of storyrun's two limits (2) a push where no
    camera goes yet, the longest shot first, (3) the air of the scene, the longest first, measured after each. A shot held on purpose and a stopped world stay as they are, and in a silence (`silences`: before a punch) they hold their breath. Never a reason
    to stop a film: what is still over after it is refused by storyrun.seen."""
    from whatifs import filmjudge as FJ, stagefilm as SF, storycam as CAM, storypics as PICS, storyrun as RUN, storyshort as ST
    xs, rows, out, known, did = ST.shots(st), pl["shots"], list(shown), {}, {}; secs = [float(s["end"]) - float(s["start"]) for s in rows]; count = [k for k, x in enumerate(xs, 1) if not CAM._on_purpose(x)]
    def look(k):
        c = out[k - 1]
        if c not in known: known[c] = (FJ.still_time(c), CAM.stands(c))
        return known[c]
    def film(): return tuple(round(sum(look(k)[i] * secs[k - 1] for k in count) / max(0.1, sum(secs[k - 1] for k in count)), 1) for i in (0, 1))
    over = lambda v: v[0] > RUN.STILL_MOST - STILL_SPARE or v[1] > RUN.STANDS_MOST
    try:
        was = now = film(); laid = SF.laid(st)      # one whose stage fell is a picture that stands like any other
        slow = [float(s.get("slow") or 1.0) for s in rows]; life, stopped = {}, _halted(rows, hits); stand = sorted((k for k in count if look(k)[1] >= 50.0 and k not in stopped and k not in laid), key=lambda k: -secs[k - 1]); starts = {k: _starts(xs[k - 1], rows[k - 1], hits, units) for k in stand}
        hold = {k: min([max(0.0, round(a - float(rows[k - 1]["start"]), 3)) for a, b in silences if a < float(rows[k - 1]["end"]) - 1e-6 and b > float(rows[k - 1]["start"]) + 1e-6] or [None]) for k in stand}; starts = {k: [t for t in v if hold[k] is None or t < hold[k]] for k, v in starts.items()}; lost = 0
        def again(k, what, air=""):
            who = life.get(k)
            cam = rows[k - 1].get("cam") or {}; how = (slow[k - 1], round(secs[k - 1], 3), starts[k], cam.get("keys") or [], cam.get("jolts") or [], air, hold[k], cam.get("up") or 0.0)
            try:
                if air == "dust" and not who: who = before(bare[k - 1], wd, f"life{k}")
                path = os.path.join(wd, f"life{k}_{hashlib.sha256(repr((PICS._print(bare[k - 1]), bool(who), how)).encode()).hexdigest()[:10]}.mp4")      # a film is put together more than once: the same shot is not written again
                out[k - 1] = path if os.path.isfile(path) else made(bare[k - 1], path, how[0], how[1], who, *how[2:]); did.setdefault(k, []).append(what)
            except Exception as e: log(f"Short {ep}: shot {k} stands without {what} ({type(e).__name__}: {scrub(e)[:120]})", "WARN", ep)
        near = lambda k: 0 < k <= len(rows) and any(q.get("how") == "over" for q in (rows[k - 1].get("cam") or {}).get("keys") or [])      # the camera went to it quickly: never three such shots in a row
        for k in stand:
            if (look(k)[1] if out[k - 1] == bare[k - 1] else CAM.stands(bare[k - 1])) < 99.0 or any(xs[k - 1].get(q) for q in ("effect", "lifted", "layers")): continue      # more than one picture: something moves in it, falls into it or changes its light
            if lost > 1: break      # the cutter itself cannot work here: it is not asked shot after shot
            try: life[k] = loosened(bare[k - 1], wd, f"life{k}")
            except Exception as e: lost += not isinstance(e, ValueError); log(f"Short {ep}: nobody in shot {k} could be loosened from the ground ({type(e).__name__}: {scrub(e)[:120]})", "WARN", ep)
            if life.get(k): again(k, "breath")
        now = film()
        for k in stand:
            if not over(now): break
            if k == 1 or near(k) or near(k - 1) and near(k - 2) or near(k + 1) and near(k + 2) or near(k - 1) and near(k + 1) or CAM.travels(bare[k - 1]) > CAM.TRAVEL: continue
            t = next((q for q in starts[k] if 0.3 <= q <= secs[k - 1] - 0.6), round(0.4 * secs[k - 1], 3) if now[0] > RUN.STILL_MOST else 0.0)      # without a cause only where the picture would else stand dead
            if not t or hold[k] is not None and t >= hold[k]: continue
            keys, _j = CAM.way([(t, "deed")], [], lambda a, b: CAM._faces(bare[k - 1], a / slow[k - 1], b / slow[k - 1]), secs[k - 1], None, len(xs[k - 1]["figures"]), False, lambda t: CAM._crowns(bare[k - 1], t / slow[k - 1], wd), (rows[k - 1].get("thing") or {}).get("at") or [], (rows[k - 1].get("cam") or {}).get("up") or 0.0)
            if len(keys) < 2: continue
            rows[k - 1]["cam"] = {"jolts": [], **(rows[k - 1].get("cam") or {}), "keys": keys}; again(k, "a push"); now = film()
        for k in stand:
            if not over(now): break
            if xs[k - 1].get("effect"): continue
            what = next((w for rx, w in AIR if re.search(rx, xs[k - 1]["start"], re.I)), "dust"); again(k, what, what); now = film()
        for k, w in did.items(): rows[k - 1]["life"] = w
        what = "; ".join(f"{' and '.join(w)} in shot {k}" for k, w in sorted(did.items())) or "nothing that could be done"
        if over(was) or did: log(f"Short {ep}: it stood still in {was[0]:g} per cent, and nothing moved by itself in {was[1]:g}; now {now[0]:g} and {now[1]:g}, by {what}", "WARN" if over(now) else "INFO", ep)
    except Exception as e: log(f"Short {ep}: NOT MENDED: a film that may stand still too long stays as it was ({type(e).__name__}: {scrub(e)[:140]})", "WARN", ep); return list(shown)
    return out
