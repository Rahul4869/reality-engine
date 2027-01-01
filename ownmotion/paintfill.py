"""paintfill.py: a hole gets real painted stuff of the same painting. A smooth first filling (LaMa) says what belongs where; every small piece of it is exchanged for the piece of the untouched painting that is most like it and fits its neighbours (patch search after Barnes et al. 2009, own code), so that boards, rivets, clouds and waves keep their brush strokes."""
import numpy as np, cv2, numba as nb
@nb.njit(cache=True, fastmath=True)
def _cost(A, B, ay, ax, by, bx, r, best):
    c = 0.
    for j in range(-r, r + 1):
        for i in range(-r, r + 1):
            for k in range(A.shape[2]): d = A[ay + j, ax + i, k] - B[by + j, bx + i, k]; c += d * d
        if c >= best: return 1e18
    return c
@nb.njit(cache=True)
def _search(A, B, ok, ys, xs, NY, NX, idx, r, it, seed, near):
    np.random.seed(seed); H, W = ok.shape; n = len(ys); C = np.full(n, 1e18)
    good = np.argwhere(ok); m = len(good)
    for q in range(n):
        if NY[q] < 0: g = good[np.random.randint(m)]; NY[q], NX[q] = g[0], g[1]
        C[q] = _cost(A, B, ys[q], xs[q], NY[q], NX[q], r, 1e18)
    for t in range(it):
        sg = 1 if t % 2 == 0 else -1; rg = range(n) if sg == 1 else range(n - 1, -1, -1)
        for q in rg:
            y, x = ys[q], xs[q]
            for dy, dx in ((-sg, 0), (0, -sg)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and idx[yy, xx] >= 0:
                    p = idx[yy, xx]; by, bx = NY[p] - dy, NX[p] - dx
                    if 0 <= by < H and 0 <= bx < W and ok[by, bx]:
                        c = _cost(A, B, y, x, by, bx, r, C[q])
                        if c < C[q]: C[q], NY[q], NX[q] = c, by, bx
            w = near
            while w >= 1:
                by, bx = NY[q] + np.random.randint(-w, w + 1), NX[q] + np.random.randint(-w, w + 1)
                if 0 <= by < H and 0 <= bx < W and ok[by, bx]:
                    c = _cost(A, B, y, x, by, bx, r, C[q])
                    if c < C[q]: C[q], NY[q], NX[q] = c, by, bx
                w //= 2
    return C
@nb.njit(cache=True)
def _vote(S, ys, xs, NY, NX, C, r, H, W, sig):
    O = np.zeros((H, W, 3)); Z = np.zeros((H, W))
    for q in range(len(ys)):
        w = np.exp(-C[q] / sig) + 1e-4
        for j in range(-r, r + 1):
            for i in range(-r, r + 1):
                y, x = ys[q] + j, xs[q] + i; g = w * np.exp(-(j * j + i * i) / (.35 * r * r + .5))
                for k in range(3): O[y, x, k] += g * S[NY[q] + j, NX[q] + i, k]
                Z[y, x] += g
    return O, Z
def paint(im, first, hole, avoid=None, r=4, rounds=4, seed=1):
    """im: the painting; first: its smooth filling; hole: 0..255; avoid: places never to copy from (the figures themselves). -> the painting with the hole filled by its own strokes"""
    H, W = hole.shape; h = hole > 0; no = h.copy()
    if avoid is not None: no |= avoid > 0
    no = cv2.dilate(no.astype(np.uint8), np.ones((2 * r + 1,) * 2, np.uint8)); no[:r] = no[-r:] = 1; no[:, :r] = no[:, -r:] = 1; ok = no == 0
    todo = cv2.dilate(h.astype(np.uint8), np.ones((2 * r + 1,) * 2, np.uint8)) > 0; todo[:r] = todo[-r:] = False; todo[:, :r] = todo[:, -r:] = False; ys, xs = np.where(todo)
    if not len(ys) or ok.sum() < 500: return first
    idx = np.full((H, W), -1); idx[ys, xs] = np.arange(len(ys)); NY = np.full(len(ys), -1); NX = NY.copy(); S = im.astype(np.float32); cur = np.where(h[..., None], first, im).astype(np.float32); f0 = cv2.GaussianBlur(cur, (0, 0), 3.); bl = lambda q: cv2.GaussianBlur(q, (0, 0), 2.)
    L = cv2.GaussianBlur(S, (0, 0), 9.)
    for k in range(rounds):      # first by the broad colours the filling asks for, then more and more by the strokes themselves
        a = [1., .7, .35, .2][min(k, 3)]; A = np.dstack([bl(cur) * a + cur * (1 - a), f0 * .8]).astype(np.float32); B = np.dstack([bl(S) * a + S * (1 - a), cv2.GaussianBlur(S, (0, 0), 3.) * .8]).astype(np.float32); C = _search(A, B, ok, ys, xs, NY, NX, idx, r, 5 if k == 0 else 3, seed + k, max(H, W) // 2 if k < 2 else 24); O, Z = _vote(S, ys, xs, NY, NX, C, r, H, W, float(np.median(C)) + 1.); n = np.where(Z[..., None] > 0, O / np.maximum(Z, 1e-9)[..., None], cur); cur = np.where(h[..., None], n, im).astype(np.float32)
    C2 = C.reshape(-1); own = np.zeros((H, W, 3), np.float32); own[ys, xs] = S[NY, NX]; w = cv2.GaussianBlur(h.astype(np.float32), (0, 0), .8)[..., None]; cur = np.where(h[..., None], .5 * cur + .5 * np.where(own.sum(2, keepdims=True) > 0, own, cur), im)      # half the vote (calm), half the stroke itself (sharp)
    return np.clip(cur, 0, 255).astype(np.uint8)
