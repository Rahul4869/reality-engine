"""headseen.py - where our own people have their faces in a painted moving picture. See docs/CURRENT/SYSTEM.md."""
# Code alone, Rs 0. The finder of OpenCV saw houses and hands while our people had round heads (ten clips, 1 Jan 2027); the grown-up look of 2 January it knows: 27 of 30 faces on four pages.
# A head of ours is one round, even patch of warm skin that ends all round; a FACE is one with something dark inside it (eyes, a mouth). Where none is surely found nothing is said: the caller keeps the whole picture.
from __future__ import annotations

import math

WIDE = 960                    # the pictures are looked at this wide
LEAST, MOST = 0.028, 0.24     # a head's radius as a share of the picture's height
EVERY_S = 0.25                # a clip is looked at so often
STEP_MOST = 0.07              # from one look to the next a head is the same one where it moved by less than this share of the picture's width


def heads(im):
    """Our people's faces in one BGR picture, the greatest first, as _round gives them: the grown-up ones OpenCV knows (facewhole.grown), else the older round heads."""
    from whatifs import facewhole as FW
    k = im.shape[1] / im.shape[0]; got = [(round(x, 4), round(y, 4), round(r * k, 4), True) for x, y, r in FW.grown(im) if LEAST * .8 <= r * k <= MOST * 1.2]
    return sorted(got, key=lambda q: -q[2])[:4] or _round(im)


def _round(im):
    """[(x, y, r, face?)] of our people's heads in one BGR picture, the greatest first: the middle as shares of the picture, the radius as a share of its height."""
    import cv2, numpy as np
    h0, w0 = im.shape[:2]; f = cv2.resize(im, (WIDE, max(1, int(round(h0 * WIDE / w0)))), interpolation=cv2.INTER_AREA); H, W = f.shape[:2]
    z = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); hue, sat, val = z[..., 0], z[..., 1], z[..., 2]
    skin = cv2.morphologyEx(np.uint8((hue >= 4) & (hue <= 19) & (sat >= 55) & (sat <= 165) & (val >= 95)), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); full = np.zeros_like(skin)
    for c in cv2.findContours(skin, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
        if cv2.contourArea(c) >= 250: cv2.drawContours(full, [c], -1, 1, -1)      # what stands inside a face belongs to it
    D = cv2.distanceTransform(full, cv2.DIST_L2, 5); Y, X = np.mgrid[0:H, 0:W]; out = []
    for _ in range(4):
        _a, r, _b, (x, y) = cv2.minMaxLoc(D)
        if r < LEAST * H: break
        d = np.hypot(X - x, Y - y); ring = (d > 1.35 * r) & (d < 1.6 * r); inside = d < r; even = f[inside & (skin > 0)].astype(int)
        if r <= MOST * H and ring.any() and full[ring].mean() <= .30 and skin[inside].mean() >= .72 and np.abs(even - np.median(even, 0)).max(1).mean() <= 26:
            dark = (val < 80) & (d < .85 * r) & (d < 1e9); out.append((round(x / W, 4), round(y / H, 4), round(r / H, 4), bool(dark.sum() >= .012 * math.pi * r * r)))
        D[d < 2 * r] = 0
    return sorted(out, key=lambda q: -q[2])


def track(path):
    """[[second, x, y, r]] of the one face that is seen longest in a clip, a look each EVERY_S; [] where nobody's is. A look at which it is not found is left out, so a reader sees the gap."""
    import cv2
    c = cv2.VideoCapture(path); rate = c.get(cv2.CAP_PROP_FPS) or 24.0; step = max(1, int(round(EVERY_S * rate))); looks, n = [], 0
    while c.grab():
        if n % step == 0:
            ok, im = c.retrieve()
            if ok: looks.append((round(n / rate, 3), heads(im)))
        n += 1
    c.release(); ways = []
    for t, found in looks:
        for x, y, r, face in found:
            w = next((w for w in ways if t - w[-1][0] <= 2.5 * EVERY_S and w[-1][0] < t and math.hypot(w[-1][1] - x, w[-1][2] - y) <= STEP_MOST and .6 < w[-1][3] / r < 1.67), None)
            if w is None: w = []; ways.append(w)
            w.append((t, x, y, r, face))
    seen = [w for w in ways if sum(q[4] for q in w) >= .6 * len(w)]
    return [list(q[:4]) for q in max(seen, key=lambda w: (len(w), w[0][3]))] if seen else []
