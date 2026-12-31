"""deghost.py FOLDER WHO.json [plate ...]: a filled background keeps no shadow or halo of the one who stood there.
The fine drawing of the filled place stays; only its broad light and colour are taken from what lies round it (a smooth sheet stretched over the hole)."""
import sys, json, os, shutil, numpy as np, cv2
def sheet(im, hole, sig=9.):
    """broad light: outside the hole as it is, inside stretched smoothly from the rim"""
    ok = (~hole).astype(np.float32)[..., None]; low = cv2.GaussianBlur(im * ok, (0, 0), sig) / np.maximum(cv2.GaussianBlur(ok, (0, 0), sig), 1e-4)[..., None]; pyr = [(im * ok, ok)]
    while min(pyr[-1][0].shape[:2]) > 4: a, b = pyr[-1]; pyr.append((cv2.pyrDown(a), cv2.pyrDown(b).reshape((a.shape[0] + 1) // 2, (a.shape[1] + 1) // 2, 1)))
    f = pyr[-1][0] / np.maximum(pyr[-1][1], 1e-4)
    for a, b in pyr[-2::-1]: f = cv2.resize(f, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR); w = np.clip(b * 1.2, 0, 1); f = a / np.maximum(b, 1e-4) * w + f * (1 - w)
    h = hole[..., None]; rim = np.where(h, f, low)
    for _ in range(500): rim = np.where(h, cv2.blur(rim, (7, 7)), low)
    return rim
def mend(D, n, name, keys, grow=20, keep=.75):
    f = f"{D}/{n}_plate_{name}_x2.jpg"
    if not os.path.exists(f): return
    if not os.path.exists(f + ".g0"): shutil.copy(f, f + ".g0")
    P = cv2.imdecode(np.fromfile(f + ".g0", np.uint8), 1); s = cv2.resize(P, (640, 360), interpolation=cv2.INTER_AREA).astype(np.float32); h = np.zeros((360, 640), np.uint8)
    for k in keys:
        m = cv2.imread(f"{D}/{n}_{k}.png", 0)
        if m is not None: g = grow * (2.1 if k in ("bolt", "ribbon") else .5 if k in ("splinter",) else 1.); g = int(g / 2) | 1; h = np.maximum(h, cv2.dilate((cv2.resize(m, (640, 360), interpolation=cv2.INTER_AREA) > 120).astype(np.uint8), cv2.getStructuringElement(2, (2 * g + 1, 2 * g + 1))))
    if h.mean() < .004: return
    low = cv2.GaussianBlur(s, (0, 0), 7.); q = np.clip(s, 0, 255).astype(np.uint8); q = np.minimum(q, np.dstack([cv2.medianBlur(q[..., c], 41) for c in range(3)])); q = np.minimum(q, cv2.medianBlur(q.min(2), 41)[..., None].astype(np.float32) + 60) if 0 else q      # thin gold rims of clouds do not count as the colour of the sky
    d = sheet(q.astype(np.float32), h > 0) - low; a = cv2.GaussianBlur(h.astype(np.float32), (0, 0), 3.)[..., None] * keep / .75; d = cv2.resize(d * np.minimum(a, 1), (P.shape[1], P.shape[0]), interpolation=cv2.INTER_CUBIC)
    L = cv2.resize(cv2.GaussianBlur(cv2.resize(P, (640, 360), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 7.), (P.shape[1], P.shape[0])); e = P - L; A = cv2.resize(np.minimum(a, 1), (P.shape[1], P.shape[0]))[..., None]; S = L + d; P = P - (np.maximum(e - 20, 0) + np.minimum(e + 20, 0)) * A * (S.max(2, keepdims=True) < 150)      # a rest of gold that hangs in the air goes as well
    cv2.imwrite(f, (P + d).clip(0, 255).astype(np.uint8), [1, 94]); print(n, name, "ghost taken out, most", round(float(np.abs(d).max())))
if __name__ == "__main__":
    D, W = sys.argv[1], json.load(open(sys.argv[2])); only = sys.argv[3:]
    for n, pl in W["plates"].items():
        for name, keys in pl.items():
            if not only or f"{n}_{name}" in only: mend(D, n, name, keys)
