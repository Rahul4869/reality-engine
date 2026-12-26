"""THE STORY ROAD, a drawing cut from the plain ground it was drawn on: any plain ground (cut), and the green, blue or magenta one of a loose piece, with thin hair and no coloured rim (matte, parts). See docs/CURRENT/SYSTEM.md."""
# cut: the ground's color is read from the picture's own edge; what has that color goes, the holes inside too; the rim takes the color of the thing beside it, so that it keeps no shine of the ground (tools/cutout.py calls it by hand).
# matte: the way the hand films' pieces were cut (25 Dec 2026): the color of the figure is carried outward from its solid inside, and every dot of the edge is measured on the line between ground and figure.
import cv2, numpy as np

NEAR, FAR = 9.0, 26.0           # how far a color lies from the ground's (Lab): under the first it is ground, over the second it is the thing
RIM = 4                         # so many dots deep the ground may shine into the thing's edge
OWN = 40.0                      # a dot of the rim whose color is no mix of ground and thing (a lace, a hair) keeps its own

def cut(im):
    """(the thing as BGRA, its share of the picture, its parts)."""
    im = im[:, :, :3]; h, w = im.shape[:2]; e = max(4, w // 60); rim = np.concatenate([im[:e].reshape(-1, 3), im[-e:].reshape(-1, 3), im[:, :e].reshape(-1, 3), im[:, -e:].reshape(-1, 3)]); g = np.median(rim, axis=0)
    lab = lambda x: cv2.cvtColor(np.uint8(x), cv2.COLOR_BGR2LAB).astype(np.float32); far = np.linalg.norm((lab(im) - lab(g.reshape(1, 1, 3)))[:, :, :] * np.float32([0.5, 1, 1]), axis=2)      # light counts half: a soft shadow on the ground is ground
    a = np.clip((far - NEAR) / (FAR - NEAR), 0, 1); solid = np.uint8(a > 0.5); n, lab_, st, _c = cv2.connectedComponentsWithStats(solid); keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 0.004 * h * w]
    if not keep: raise SystemExit("nothing stands on this ground")
    body = np.uint8(np.isin(lab_, keep)); a = a * cv2.dilate(body, np.ones((5, 5), np.uint8)); core = cv2.erode(body, np.ones((2 * RIM + 1, 2 * RIM + 1), np.uint8)); f = im.astype(np.float32)
    if core.any():      # the rim: how much of the thing beside it is in each dot, and that thing's color
        _d, near = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); of = np.zeros((near.max() + 1, 3), np.float32); of[near[core > 0]] = f[core > 0]; c = of[near]; d = c - np.float32(g)
        m = np.clip(((f - g) * d).sum(axis=2) / np.maximum((d * d).sum(axis=2), 1.0), 0, 1); mix = np.linalg.norm(f - g - m[:, :, None] * d, axis=2) < OWN; rim = (a > 0) & (core == 0) & mix; a = np.where(rim, m, a); f = np.where(rim[:, :, None], c, f)
    ys, xs = np.where(a > 0.02)
    out = np.dstack([f, a * 255]).round().astype(np.uint8)[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return out, float((a > 0.5).mean()), len(keep)

# ------------------------------------------------------------------ the ground of a loose piece
DOMINANT = {"green": (1,), "blue": (0,), "magenta": (0, 2)}      # the channels (blue, green, red) such a ground is made of
STRAY = (0.012, 0.035)          # a patch so small beside the largest thing, and so far from everything (shares of its size and of the height): a maker's mark in the corner, no part of anything
CRUMB = 0.0004                  # a patch smaller than this share of the picture is dust and goes
SHADOW = 7                      # dots: a dark patch of the pure ground at least so wide is a shadow that lies on it, and goes with it; a narrower one is dark hair against it

def ground_of(im, colour):
    """(the ground as it came: one color, how even it is: the share of the picture's edge that has it, whether it is the color that was ordered)."""
    h, w = im.shape[:2]; e = max(4, w // 80); edge = np.concatenate([im[:e].reshape(-1, 3), im[-e:].reshape(-1, 3), im[:, :e].reshape(-1, 3), im[:, -e:].reshape(-1, 3)]).astype(np.float32); d = list(DOMINANT[colour]); o = [c for c in (0, 1, 2) if c not in d]
    k = edge[:, d].min(1) - edge[:, o].max(1); near = k > 70
    if near.mean() < 0.2: return np.median(edge, axis=0), float(near.mean()), False
    g = np.median(edge[near], axis=0); return g, float((np.abs(edge - g).max(1) < 45).mean()), True

def _plain(fg, bg, d, inner, one):
    """The rim and the dark hair without the ground's shine: what lies on the way to the ground's hue, seen from the color of the thing a little further in, takes that color; light and shade stay. d = how far each dot is from the ground."""
    lab = cv2.cvtColor(np.clip(fg, 0, 255) / 255.0, cv2.COLOR_BGR2LAB); g = cv2.cvtColor(np.clip(bg, 0, 255) / 255.0, cv2.COLOR_BGR2LAB); u = g[:, :, 1:].reshape(-1, 2).mean(0); u = u / max(1e-3, float(np.linalg.norm(u))); w = (inner & (d > 6)).astype(np.float32); A = np.zeros_like(lab[:, :, 1:]); W = np.zeros_like(w)
    z = 4; h_, w_ = w.shape; small = lambda v: cv2.resize(v, (w_ // z, h_ // z), interpolation=cv2.INTER_AREA); ws, abs_ = small(w), small(lab[:, :, 1:] * w[:, :, None]); A, W = 0.0, 0.0
    for s, n in ((8.0, 1.0), (32.0, 1e-3)): A = A + cv2.GaussianBlur(abs_, (0, 0), s * one / z) * n; W = W + cv2.GaussianBlur(ws, (0, 0), s * one / z) * n
    near = cv2.resize(A / np.maximum(W, 1e-7)[:, :, None], (w_, h_), interpolation=cv2.INTER_LINEAR); known = np.clip(cv2.resize(W, (w_, h_), interpolation=cv2.INTER_LINEAR) * 1e4, 0, 1); over = np.maximum(0, (lab[:, :, 1:] - near) @ u - 1.0)
    m = np.maximum(np.clip((14 - d) / 4, 0, 1), np.clip((34 - lab[:, :, 0]) / 8, 0, 1) * np.clip((70 - d) / 15, 0, 1)) * known; lab[:, :, 1:] += (near - lab[:, :, 1:]) * (np.clip(over / 7.0, 0, 1) * m)[:, :, None]; return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR) * 255.0

def matte(im, colour, ground=None):
    """The whole picture as blue, green, red, alpha (0 to 255, float): the ground gone, also in the holes, between the curls and where a shadow lies on it; no rim of its color."""
    f = im[:, :, :3].astype(np.float32); h, w = f.shape[:2]; one = w / 941.0; d_ = list(DOMINANT[colour]); o_ = [c for c in (0, 1, 2) if c not in d_]; g0 = ground_of(im, colour)[0] if ground is None else ground
    lead, rest = f[:, :, d_].min(2), f[:, :, o_].max(2); k = lead - rest; k0 = max(60.0, float(min(g0[c] for c in d_) - max(g0[c] for c in o_)))
    sure = (k > 0.86 * k0).astype(np.float32); s = 48.0 * one; small = lambda v: cv2.resize(v, (w // 8, h // 8), interpolation=cv2.INTER_AREA); n = cv2.GaussianBlur(small(sure), (0, 0), s / 8)
    bg = (cv2.GaussianBlur(small(f * sure[:, :, None]), (0, 0), s / 8) + np.float32(g0) * 1e-3) / (n + 1e-3)[:, :, None]; bg = cv2.resize(bg, (w, h), interpolation=cv2.INTER_LINEAR)      # the ground as it is just here: a maker's flat ground is a little darker in a corner
    kb = np.maximum(bg[:, :, d_].min(2) - bg[:, :, o_].max(2), 50.0); q = k / kb
    pure = np.uint8((rest < 0.22 * lead) & (lead > 45) & (q < 0.8)); size = max(3, round(SHADOW * one)) | 1; shade = cv2.morphologyEx(pure, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))) > 0
    ground_ = (q > 0.8) | shade; d = np.minimum(cv2.distanceTransform((~ground_).astype(np.uint8), cv2.DIST_L2, 5), 1e6); mixed = (q > 0.17) & (rest < 0.6 * lead); solid = ((d > 3.0 * one) & (q < 0.17)) | ((d > 7.0 * one) & (q < 0.42) & ~mixed)      # mixed: ground that shines through a gap too small to be seen as ground, however deep inside; a pale blue thing on blue is not
    w0 = solid.astype(np.float32); F = np.zeros_like(f); W = np.zeros_like(w0)
    for s, g in ((2.0 * one, 1.0), (5.0 * one, 1e-3)): ww = cv2.GaussianBlur(w0, (0, 0), s) * g; F += cv2.GaussianBlur(f * w0[:, :, None], (0, 0), s) * g; W += ww
    F = F / np.maximum(W, 1e-7)[:, :, None]; v = F - bg; a1 = np.clip(((f - bg) * v).sum(2) / np.maximum((v * v).sum(2), 1), 0, 1); a0 = 1 - np.clip((q - 0.04) / 0.9, 0, 1); conf = np.clip(W * 1e4, 0, 1)
    a = a1 * conf + a0 * (1 - conf); a[solid] = 1; a[ground_] = 0
    fg = np.clip((f - (1 - a[:, :, None]) * bg) / np.maximum(a, 0.05)[:, :, None], 0, 255); t = np.maximum(np.clip((a - 0.55) / 0.4, 0, 1), 1 - conf)[:, :, None]; fg = fg * t + F * (1 - t)
    e = cv2.GaussianBlur((d < 9 * one).astype(np.float32), (0, 0), 1.5 * one); more = np.maximum(0, fg[:, :, d_].min(2) - fg[:, :, o_].max(2) - 2) * e
    for c in d_: fg[:, :, c] -= more * (1.0 if c != 2 else 1.3)
    fg = _plain(fg, bg, np.where(cv2.dilate(np.uint8(mixed), np.ones((5, 5), np.uint8)) > 0, 0, d / one), solid & (q < 0.12), one); a = np.clip((a - 0.16) / 0.76, 0, 1); n, lab, st, _c = cv2.connectedComponentsWithStats(np.uint8(a > 0.3)); dust = np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] < CRUMB * h * w]); a[dust] = 0; far = cv2.dilate(np.uint8(a > 0.3), np.ones((9, 9), np.uint8)) == 0; a[far] = 0
    return np.dstack([np.clip(fg, 0, 255), a * 255])

def shine(rgba, colour):
    """How much of the thing itself still has the ground's color: the share of its solid dots."""
    d_ = list(DOMINANT[colour]); o_ = [c for c in (0, 1, 2) if c not in d_]; on = rgba[:, :, 3] > 200; f = rgba[:, :, :3].astype(np.float32); lead, rest = f[:, :, d_].min(2), f[:, :, o_].max(2)
    return float(((lead - rest > 90) & (rest < 0.45 * lead) & on).sum() / max(1, on.sum()))

def parts(alpha, n, wide=0.022):
    """The picture's solid dots as groups, one a piece: (labels: 0 = nothing, 1.. = the group, how many groups). What lies nearer together than `wide` of the height is one group as long as more than n are left; a crumb goes to its nearest."""
    h, w = alpha.shape; z = max(1, w // 384); small = np.uint8(cv2.resize(alpha.astype(np.float32), (w // z, h // z), interpolation=cv2.INTER_AREA) > 90); m, lab, st, _c = cv2.connectedComponentsWithStats(small)
    ids = sorted(range(1, m), key=lambda i: -st[i, cv2.CC_STAT_AREA])[:24]; group = {i: i for i in ids}; dist = {i: cv2.distanceTransform(np.uint8(lab != i), cv2.DIST_L2, 5) for i in ids}
    stray = [i for i in ids[1:] if st[i, cv2.CC_STAT_AREA] < STRAY[0] * st[ids[0], cv2.CC_STAT_AREA] and min(float(dist[j][lab == i].min()) for j in ids if j != i) > STRAY[1] * small.shape[0]]; ids = [i for i in ids if i not in stray]; group = {i: i for i in ids}
    area = lambda g: sum(int(st[i, cv2.CC_STAT_AREA]) for i in ids if group[i] == g); gap = lambda a, b: min(float(dist[i][lab == j].min()) for i in ids if group[i] == a for j in ids if group[j] == b)
    while len(gs := sorted(set(group.values()), key=lambda g: -area(g))) > 1:
        big = area(gs[0]); pairs = [(gap(a, b), a, b) for x, a in enumerate(gs) for b in gs[x + 1:]]; crumbs = [p for p in pairs if area(p[2]) < 0.04 * big] if len(gs) > n else []
        go = min(crumbs) if crumbs else min(pairs)
        if not crumbs and (len(gs) <= n or go[0] > wide * small.shape[0]): break
        for i in ids: group[i] = go[1] if group[i] == go[2] else group[i]
    gs = sorted(set(group.values()), key=lambda g: -area(g)); near = np.zeros_like(lab, np.uint8); best = np.full(lab.shape, 1e9, np.float32)
    for x, g in enumerate(gs, 1):
        for i in ids:
            if group[i] == g: closer = dist[i] < best; near[closer] = x; best = np.where(closer, dist[i], best)
    out = cv2.resize(near, (w, h), interpolation=cv2.INTER_NEAREST); out[alpha <= 4] = 0
    if stray: out[cv2.resize(cv2.dilate(np.uint8(np.isin(lab, stray)), np.ones((7, 7), np.uint8)), (w, h), interpolation=cv2.INTER_NEAREST) > 0] = 0
    return out, len(gs)
