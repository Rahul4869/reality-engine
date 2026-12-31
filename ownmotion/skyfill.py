"""skyfill.py PLATE.jpg MASK.png [grow]: where a round thing stood in a starry or cloudy sky: the hole is filled with the sky beside it
(the side with the smaller difference at the seam), seamless clone, so stars stay stars. Keeps the first plate as PLATE.s0"""
import sys, os, shutil, cv2, numpy as np
p, mk = sys.argv[1:3]; grow = float(sys.argv[3]) if len(sys.argv) > 3 else 1.25; os.path.exists(p + ".s0") or shutil.copy(p, p + ".s0")
im = cv2.imdecode(np.fromfile(p + ".s0", np.uint8), 1); H, W = im.shape[:2]; m = cv2.resize(cv2.imread(mk, 0), (W, H)); y, x = np.where(m > 90); cx, cy = x.mean(), (y.min() + y.max()) / 2; r = grow * max(np.ptp(x), np.ptp(y)) / 2
Y, X = np.mgrid[:H, :W].astype(np.float32); d = np.hypot(X - cx, Y - cy) / r; a = np.clip((1.12 - d) / .24, 0, 1)[..., None]; best = None
for s in (-2.4, 2.4, -2.9, 2.9, -3.4):
    if cx + s * r - 1.1 * r < 0 or cx + s * r + 1.1 * r > W: continue
    q = cv2.warpAffine(im, np.float32([[1, 0, -s * r], [0, 1, 0]]), (W, H), borderMode=cv2.BORDER_REFLECT).astype(np.float32); ring = (np.abs(d - 1.05) < .1); e = np.abs(cv2.GaussianBlur(q, (0, 0), 25)[ring] - cv2.GaussianBlur(im, (0, 0), 25).astype(np.float32)[ring]).mean()
    if best is None or e < best[0]: best = (e, q, s)
e, q, s = best; I = im.astype(np.float32); w = ((d > 1.14) & (d < 1.5)).astype(np.float32); md = cv2.medianBlur(im, 2 * int(r * .05) + 5).astype(np.float32); B = 0; Z = 0
for g in (.12, .3, .8): k = cv2.GaussianBlur(w, (0, 0), r * g)[..., None]; v = cv2.GaussianBlur(md * w[..., None], (0, 0), r * g) / np.maximum(k, 1e-6); c = np.clip(k * 40, 0, 1) if g < .8 else 1.; B = B + v * c * (1 - Z); Z = Z + c * (1 - Z)
qm = cv2.medianBlur(q.astype(np.uint8), 2 * int(r * .05) + 5).astype(np.float32); st = np.clip(q - qm, -6, 255); D = cv2.GaussianBlur(B, (0, 0), r * .06)
cv2.imwrite(p, np.clip(I * (1 - a) + (D + st) * a, 0, 255).astype(np.uint8), [1, 95]); print("sky from", s, "seam", round(float(e), 1))
