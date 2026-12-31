"""unring.py FOLDER PLATE MASK [MASK ...]: a filled background keeps no dark or bright ring where the outline of the removed one stood.
A band along that outline gets its broad light anew, stretched from both sides; the first copy is kept as .u0"""
import sys, os, shutil, numpy as np, cv2
from deghost import sheet
D, n, ms = sys.argv[1], sys.argv[2], sys.argv[3:]; f = f"{D}/{n}_x2.jpg"
if not os.path.exists(f + ".u0"): shutil.copy(f, f + ".u0")
P = cv2.imdecode(np.fromfile(f + ".u0", np.uint8), 1); H, W = P.shape[:2]; s = cv2.resize(P, (640, 360), interpolation=cv2.INTER_AREA).astype(np.float32); m = np.zeros((360, 640), np.uint8)
for k in ms: m |= (cv2.resize(cv2.imread(f"{D}/{k}.png", 0), (640, 360), interpolation=cv2.INTER_AREA) > 100).astype(np.uint8)
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); e = lambda r: cv2.getStructuringElement(2, (2 * r + 1, 2 * r + 1)); band = (cv2.dilate(m, e(19)) > 0) & ~(cv2.erode(m, e(9)) > 0)
low = cv2.GaussianBlur(s, (0, 0), 3.); q = np.dstack([cv2.medianBlur(np.clip(s, 0, 255).astype(np.uint8)[..., c], 25) for c in range(3)]).astype(np.float32); d = sheet(q, band, 5.) - low; a = cv2.GaussianBlur(band.astype(np.float32), (0, 0), 2.5)[..., None]
d = cv2.resize(d * a, (W, H), interpolation=cv2.INTER_CUBIC); cv2.imwrite(f, (P + d).clip(0, 255).astype(np.uint8), [1, 94]); print(n, "ring taken out, most", round(float(np.abs(d).max())))
