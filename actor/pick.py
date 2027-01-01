"""Of several empty places takes the one that kept the painting best. python pick.py PRIVATE MASKS EMPTY OUT"""
import sys, json, os, glob, numpy as np, cv2
P, Mk, E, O = sys.argv[1:5]; F = np.float32
for j in json.load(open(P + '/plates.json')):
    n = j['name']; A = cv2.imread(f"{P}/{j['a']}.png"); H, W = A.shape[:2]; m = np.zeros((H, W), np.uint8)
    for f in glob.glob(f"{Mk}/{j['a']}_m*.png"): m |= cv2.imread(f, 0)
    for x0, y0, x1, y1 in j['sprites']: m[y0:y1, x0:x1] = 255
    k = cv2.dilate(m, np.ones((41, 41))) == 0; best = None
    for f in sorted(glob.glob(f"{E}/{j['a']}_*.png")):
        q = cv2.resize(cv2.imread(f), (W, H), interpolation=cv2.INTER_CUBIC); b = lambda z: cv2.GaussianBlur(z.astype(F), (0, 0), 3); d = np.abs(b(q) - b(A)).mean(2); s = float(d[k].mean()); g = cv2.Laplacian(b(q).mean(2), cv2.CV_32F); ins = (m > 0) & (np.arange(H)[:, None] > H * .6); t = float(np.abs(g[ins]).mean()); print(n, os.path.basename(f), 'differs', round(s, 2), 'restless where people stood', round(t, 3)); s += 30 * t
        if best is None or s < best[0]: best = (s, f, q)
    w = cv2.GaussianBlur(cv2.dilate(m, np.ones((61, 61))).astype(F) / 255, (0, 0), 14)[..., None]; cv2.imwrite(f'{O}/{n}.png', np.clip(best[2], 0, 255).astype(np.uint8)); print('->', n, os.path.basename(best[1]))
    for i, (x0, y0, x1, y1) in enumerate(j['sprites']):
        a = A[y0:y1, x0:x1].astype(F); e = np.abs(a - best[2][y0:y1, x0:x1]).max(2); u = (e > 60).astype(np.uint8); u = cv2.morphologyEx(u, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))); c, lb, st, _ = cv2.connectedComponentsWithStats(u); u = (lb == 1 + st[1:, 4].argmax()).astype(np.uint8); cs, _ = cv2.findContours(u, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(u, cs, -1, 1, -1); cv2.imwrite(f'{O}/{n}_s{i}.png', np.dstack([A[y0:y1, x0:x1], (cv2.GaussianBlur(u.astype(F), (0, 0), .8) * 255).astype(np.uint8)]))
