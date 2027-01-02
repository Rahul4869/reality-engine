"""A page of eight painted drawings of one person on one flat ground (2 Jan 2027): the figures are found by themselves, cut out and put on equal squares, so that acting can play them. The painter keeps neither
a grid nor one exact green: the ground is measured at the edge of each page, the figures are its connected parts, sorted in two rows of four. Pure: a picture in, drawings out; no network, no money, nothing written."""
import cv2, numpy as np

LINE = 473 / 512      # the row of a square on which a figure stands (the same as in the recorded guide pages)
FULL = .80            # the tallest figure's part of its square
ROWS, COLS = 2, 4


def _key(page):
    """(how much of each dot is the figure, its colours without the ground's light on the soft edges)"""
    e = np.concatenate([page[:12].reshape(-1, 3), page[-12:].reshape(-1, 3), page[:, :12].reshape(-1, 3), page[:, -12:].reshape(-1, 3)]).astype(np.float32); g = np.median(e, axis=0); p = page.astype(np.float32)
    f = cv2.cvtColor(p / 255, cv2.COLOR_BGR2LAB); gl = cv2.cvtColor((g / 255).reshape(1, 1, 3).astype(np.float32), cv2.COLOR_BGR2LAB)[0, 0]
    d = np.sqrt(((f[..., 0] - gl[0]) * .55) ** 2 + (f[..., 1] - gl[1]) ** 2 + (f[..., 2] - gl[2]) ** 2); a = np.clip((d - 7) / 11, 0, 1)
    col = np.clip((p - g * (1 - a[..., None])) / np.maximum(a[..., None], .15), 0, 255); soft = (a < .98) | (cv2.erode(a, np.ones((5, 5))) < .5)
    if g[1] >= max(g[0], g[2]): col[..., 1] = np.where(soft, np.minimum(col[..., 1], np.maximum(col[..., 0], col[..., 2]) + 4), col[..., 1])      # a green ground
    elif min(g[0], g[2]) > g[1] + 20:      # a magenta one, for whoever wears green
        over = np.maximum(0, np.minimum(col[..., 0], col[..., 2]) - col[..., 1] - 4)
        for c in (0, 2): col[..., c] = np.where(soft, col[..., c] - over, col[..., c])
    return a, col.astype(np.uint8)


def drawings(page, near=False):
    """([eight drawings, BGRA, on equal squares, None where one is not usable], [what is wrong with each, "" = nothing]). near = seen from the chest up: laid by the shoulders; else by the lowest solid part."""
    page = cv2.imread(page) if isinstance(page, str) else page; n_ = ROWS * COLS
    if page is None: return [None] * n_, ["it could not be read"] * n_
    a, col = _key(page); H, W = a.shape; n, lab, st, cen = cv2.connectedComponentsWithStats(cv2.morphologyEx((a > .5).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)))
    big = [i for i in range(1, n) if st[i, 4] > .006 * H * W]; usual = float(np.median([st[i, 4] for i in big])) if big else 0.0; at, wrong = {}, ["nobody is drawn there"] * n_
    for i in sorted(big, key=lambda i: -st[i, 4]):
        x, y, w, h = st[i, :4]; k = min(ROWS - 1, int((y + h / 2) / (H / ROWS))) * COLS + min(COLS - 1, int((x + w / 2) / (W / COLS)))
        if w > 1.5 * W / COLS or h > 1.3 * H / ROWS: wrong[k] = "it touches the drawing beside it"
        elif not usual / 3 < st[i, 4] < 3 * usual: wrong[k] = "it has another size than the others"
        elif (x <= 1 or x + w >= W - 1 or y <= 1 or y + h >= H - 1) and not (near and y + h >= H - 1 and y > 1 and x > 1 and x + w < W - 1): wrong[k] = "it is cut off by the edge of the page"
        elif k in at:      # two in one place: the painter kept his rows, not the grid
            wrong[k] = ""; free = [q for q in range(n_) if q // COLS == k // COLS and q not in at]
            if free: at[min(free, key=lambda q: abs(q % COLS - (x + w / 2) / (W / COLS)))] = i
        else: at[k] = i; wrong[k] = ""
    for r in range(ROWS):      # in each row from left to right, whatever the grid says
        ks = sorted(k for k in at if k // COLS == r); these = sorted((at[k] for k in ks), key=lambda i: cen[i][0])
        for k, i in zip(ks, these): at[k] = i; wrong[k] = ""
    if not at: return [None] * n_, wrong
    figs = {}
    for k, i in at.items():
        x, y, w, h = st[i, :4]; own = lab == i
        for j in range(1, n):      # a loose end beside it: a scarf, a strap, dust of the blow
            if j not in big and st[j, 4] > 60 and x - 20 < cen[j][0] < x + w + 20 and y - 20 < cen[j][1] < y + h + 20: own = own | (lab == j)
        x0, y0, x1, y1 = max(0, x - 6), max(0, y - 6), min(W, x + w + 6), min(H, y + h + 6); al = (a * cv2.dilate(own.astype(np.uint8), np.ones((3, 3), np.uint8)))[y0:y1, x0:x1]; m = al > .5; ys, xs = np.nonzero(m)
        low = int(ys.max()) + 1; mid = float(xs[ys > ys.max() - .3 * (y1 - y0)].mean()) if near else float(xs.mean()); figs[k] = (np.dstack([col[y0:y1, x0:x1], (al * 255).astype(np.uint8)]), mid, low)
    C = int(np.ceil(max(max(f.shape[0] for f, _m, _l in figs.values()) / FULL, max(2 * max(m, f.shape[1] - m) + 4 for f, m, _l in figs.values())))); out = [None] * n_
    for k, (f, mid, low) in figs.items():
        q = np.zeros((C, C, 4), np.uint8); q[:, :, :3] = f[:1, :1, :3]; x0, y0 = round(C / 2 - mid), round(C * LINE - low); t = max(0, -y0); b = min(f.shape[0], C - y0); q[y0 + t:y0 + b, x0:x0 + f.shape[1]] = f[t:b]; out[k] = q
    return out, wrong


def tallest(cut):
    """The height of the tallest of these drawings, in parts of their square."""
    best = 0.0
    for c in cut:
        if c is not None: r = np.nonzero((c[:, :, 3] > 127).any(1))[0]; best = max(best, (r[-1] - r[0] + 1) / c.shape[0]) if len(r) else best
    return best or FULL


def widest(cut):
    """How wide the widest of these drawings reaches, counted evenly to both sides of the middle on which it is laid, in parts of its square."""
    best = 0.0
    for c in cut:
        if c is not None: r = np.nonzero((c[:, :, 3] > 127).any(0))[0]; best = max(best, 2 * max(c.shape[1] / 2 - r[0], r[-1] + 1 - c.shape[1] / 2) / c.shape[1]) if len(r) else best
    return best or FULL
