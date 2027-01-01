"""undrop.py PLATE.jpg [max_y]: painted rain drops hang still while our own rain falls: every small bright thing that stands alone in smooth sky is taken out.
Smooth sky = little contrast in a wide ring round it, so windows, clouds, foam, moon stay. Keeps the first plate as PLATE.d0"""
import sys, os, shutil, cv2, numpy as np
p = sys.argv[1]; my = float(sys.argv[2]) if len(sys.argv) > 2 else 430; os.path.exists(p + ".d0") or shutil.copy(p, p + ".d0"); I = cv2.imdecode(np.fromfile(p + ".d0", np.uint8), 1); H, W = I.shape[:2]; K = W / 1280
s = cv2.resize(I, (1280, 720), interpolation=cv2.INTER_AREA); md = cv2.medianBlur(s, 31); md = cv2.medianBlur(md, 61); d = np.abs(s.astype(np.float32) - md).max(2); m = (d > 13).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 3), np.uint8)); n, lb, st, ce = cv2.connectedComponentsWithStats(m); o = np.zeros_like(m); k = 0
for i in range(1, n):
    x, y, w, h, a = st[i]
    if y + h > my or w > 60 or h > 120 or a < 4: continue
    x0, y0, x1, y1 = max(0, x - 12), max(0, y - 12), min(1280, x + w + 12), min(720, y + h + 12); r = lb[y0:y1, x0:x1]; big = [j for j in np.unique(r) if j and j != i and st[j, 4] > 900]
    if (big and min(w, h) > 24) or a > .75 * w * h and w > 30 or md[y0:y1, x0:x1].astype(np.float32).std(axis=(0, 1)).max() > 24: continue
    o[lb == i] = 1; k += 1
o = cv2.dilate(o, np.ones((7, 7), np.uint8)); a = cv2.GaussianBlur(cv2.resize(o.astype(np.float32), (W, H)), (0, 0), 2.2 * K)[..., None]; f = cv2.resize(cv2.inpaint(s, o, 7, cv2.INPAINT_TELEA), (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32); f = cv2.GaussianBlur(f, (0, 0), 2 * K); a = np.clip(a * 1.6, 0, 1)
cv2.imwrite(p, np.clip(I * (1 - a) + f * a, 0, 255).astype(np.uint8), [1, 95]); print(os.path.basename(p), "drops taken out", k)
