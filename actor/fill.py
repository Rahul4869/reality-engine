"""The empty place: holes are filled with stretches of the same painting from about the same height (planks from planks, sky from sky). Plain numpy, no model.
python fill.py PICTURE HOLE OUT [KEEPDY]   hole: white = to be filled"""
import sys, numpy as np, cv2, time
F = np.float32
def nnf(img, hole, src, off, rng, dyc, its, R, lam, chunk=30000):
    """img h,w,3; off: h,w,2 source position for every pixel of the zone; patches (2R+1)^2"""
    h, w = hole.shape; zone = cv2.dilate(hole.astype(np.uint8), np.ones((2 * R + 1,) * 2)) > 0; zone[:R] = zone[-R:] = 0; zone[:, :R] = zone[:, -R:] = 0; Y, X = np.nonzero(zone); pad = np.arange(-R, R + 1); gy, gx = [g.ravel() for g in np.meshgrid(pad, pad, indexing='ij')]; flat = img.reshape(-1, 3); ok = src
    di = gy * w + gx; T = Y * w + X; N = len(Y)
    def cost(sy, sx):
        out = np.full(N, 1e9, F); v = (sy >= R) & (sy < h - R) & (sx >= R) & (sx < w - R); v &= ok[np.clip(sy, 0, h - 1), np.clip(sx, 0, w - 1)]; ix = np.flatnonzero(v)
        for i in range(0, len(ix), chunk): j = ix[i:i + chunk]; a = flat[(T[j, None] + di)]; b = flat[(sy[j] * w + sx[j])[:, None] + di]; out[j] = ((a - b) ** 2).sum((1, 2)) / len(di) + lam * ((sy[j] - Y[j]) / dyc) ** 2
        return out
    sy, sx = off[Y, X, 0].copy(), off[Y, X, 1].copy(); c = cost(sy, sx)
    def tr(ny, nx):
        nonlocal sy, sx, c
        k = cost(ny, nx); m = k < c; sy = np.where(m, ny, sy); sx = np.where(m, nx, sx); c = np.where(m, k, c); off[Y, X, 0], off[Y, X, 1] = sy, sx
    for it in range(its):
        for st in (1, 3) if it % 2 else (2, 1):
            for dy, dx in ((0, st), (0, -st), (st, 0), (-st, 0)):
                yy, xx = np.clip(Y + dy, 0, h - 1), np.clip(X + dx, 0, w - 1); m = zone[yy, xx]; tr(np.where(m, off[yy, xx, 0] - dy, sy), np.where(m, off[yy, xx, 1] - dx, sx))
        r = w // 2; tr(np.clip(Y + (rng.normal(0, dyc, N)).astype(int), 0, h - 1), rng.integers(0, w, N))
        while r > 1: tr(sy + rng.integers(-min(r, int(dyc) + 1), min(r, int(dyc) + 1) + 1, N), sx + rng.integers(-r, r + 1, N)); r //= 3
    return off, (Y, X, sy, sx, c), zone
def fill(im, hole, dy=.05, lam=60, seed=1, levels=5, bad=None, last=0, log=0):
    """bad: must not be copied from either"""
    rng = np.random.default_rng(seed); H, W = hole.shape; off = None; bad = hole if bad is None else (bad | hole)
    for L in range(levels - 1, last - 1, -1):
        k = 2 ** L; h, w = H // k, W // k; A = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA).astype(F); ho = cv2.resize(hole.astype(F), (w, h), interpolation=cv2.INTER_AREA) > .02; bd = cv2.resize(bad.astype(F), (w, h), interpolation=cv2.INTER_AREA) > .02; R = 3 if L >= 1 else 2; dyc = max(1.5, dy * h)
        src = cv2.erode((~bd).astype(np.uint8), np.ones((2 * R + 1,) * 2)) > 0; yy, xx = np.mgrid[0:h, 0:w]
        if off is None:
            off = np.stack([np.clip(yy + rng.normal(0, dyc, (h, w)), 0, h - 1), rng.integers(0, w, (h, w))], -1).astype(int); m = cv2.inpaint(np.clip(A, 0, 255).astype(np.uint8), ho.astype(np.uint8), 5, cv2.INPAINT_TELEA); cur = np.where(ho[..., None], m, A).astype(F)
        else: off = cv2.resize(off.astype(F), (w, h), interpolation=cv2.INTER_NEAREST); off = (off * 2 + np.stack([yy % 2, xx % 2], -1)).astype(int); off[..., 0] = np.clip(off[..., 0], 0, h - 1); off[..., 1] = np.clip(off[..., 1], 0, w - 1); up = A[off[..., 0], off[..., 1]]; cur = np.where(ho[..., None], up if L < 2 else cv2.resize(prev, (w, h), interpolation=cv2.INTER_CUBIC), A)
        for em in range({0: 1, 1: 3}.get(L, 6)):
            off, (Y, X, sy, sx, c), zone = nnf(cur, ho, src, off, rng, dyc, 2 if L else 1, R, lam); acc = np.zeros((h, w, 3), F); ws = np.zeros((h, w), F); wt = np.exp(-c / (2 * (np.percentile(c, 60) + 1)))
            for a in range(-R, R + 1):
                for b in range(-R, R + 1): q = np.exp(-(a * a + b * b) / (R * R)); np.add.at(ws, (Y + a, X + b), wt * q); np.add.at(acc, (Y + a, X + b), A[np.clip(sy + a, 0, h - 1), np.clip(sx + b, 0, w - 1)] * (wt * q)[:, None])
            vote = acc / np.maximum(ws, 1e-6)[..., None]; cur = np.where(ho[..., None], vote, A)
        prev = cur
        if log: print('level', L, h, w, int(ho.sum()), float(np.median(c)), flush=True)
    nn = A[np.clip(off[..., 0], 0, H - 1), np.clip(off[..., 1], 0, W - 1)]; m = np.where(ho[..., None], .65 * nn + .35 * cur, A)      # the copied dot itself: crisp as the painting
    return m
if __name__ == '__main__':
    im = cv2.imread(sys.argv[1]); ho = cv2.imread(sys.argv[2], 0) > 40; t = time.time(); r = fill(im, ho, float(sys.argv[4]) if len(sys.argv) > 4 else .05, log=1); a = cv2.GaussianBlur(ho.astype(F), (0, 0), 1.5)[..., None]; cv2.imwrite(sys.argv[3], np.clip(np.where(ho[..., None], r, im), 0, 255).astype('u1')); print(round(time.time() - t, 1), 's')
