"""twin.py FOLDER A B KEY: two paintings of one scene: where B's mask has a piece that A's lost, and both paintings show the same thing there, A gets it back (and the other way round)"""
import sys, os, shutil, cv2, numpy as np
D, a, b, k = sys.argv[1:5]; S = (1672, 941); rd = lambda n, f=1: cv2.resize(cv2.imread(f"{D}/{n}", f), S, interpolation=cv2.INTER_AREA); L = lambda n: rd(n + "_x2.jpg", 0).astype(np.float32)
A, B = L(a), L(b); m = {n: cv2.imread(f"{D}/{n}_{k}.png", 0) for n in (a, b)}

for x, y in ((a, b), (b, a)):
    p, q = cv2.resize(m[x], S), cv2.resize(m[y], S); miss = ((q > 128) & (p < 128)).astype(np.uint8); miss = cv2.morphologyEx(miss, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); c, lb, st, _ = cv2.connectedComponentsWithStats(miss); add = np.zeros_like(p)
    for i in range(1, c):
        X, Y, w_, h_, ar = st[i]
        if ar < 60: continue
        e = 10; x0, y0, x1, y1 = max(e, X - 12), max(e, Y - 12), min(S[0] - e, X + w_ + 12), min(S[1] - e, Y + h_ + 12); src, dst = (B, A) if y == b else (A, B); t = cv2.matchTemplate(dst[y0 - e:y1 + e, x0 - e:x1 + e], src[y0:y1, x0:x1], cv2.TM_CCOEFF_NORMED); _, v, _, l = cv2.minMaxLoc(t); print(k, x, "lost", st[i].tolist(), "same thing there:", round(v, 2), "moved", l[0] - e, l[1] - e)
        if v > .55: add |= cv2.warpAffine(np.where(lb == i, 255, 0).astype(np.uint8), np.float32([[1, 0, l[0] - e], [0, 1, l[1] - e]]), S)
    if add.any():
        f = f"{D}/{x}_{k}.png"; os.path.exists(f + ".t0") or shutil.copy(f, f + ".t0"); add = cv2.dilate(add, np.ones((3, 3), np.uint8)); r = np.maximum(p, add); r = cv2.morphologyEx(r, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); r = np.where(cv2.dilate(add, np.ones((25, 25), np.uint8)) > 0, r, p); cv2.imwrite(f, cv2.resize(r, m[x].shape[::-1]))
