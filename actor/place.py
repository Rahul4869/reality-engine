"""The place lives: one empty painting, bent and lit a little anew at every picture. Regions come from a small list (what is water, what is sky); nothing here ever touches a person."""
import numpy as np, cv2
F = np.float32
def poly(W, H, P, soft): m = np.zeros((H, W), np.uint8); [cv2.fillPoly(m, [np.array(p, np.int32)], 255) for p in P]; return cv2.GaussianBlur(m, (0, 0), soft).astype(F) / 255
class Place:
    def __init__(s, img, reg, k=1.):
        """reg: [(kind, [polygon], soft edge, strength)]"""
        s.im = img.astype(F) / 255; H, W = img.shape[:2]; s.H, s.W = H, W; s.y, s.x = np.mgrid[0:H, 0:W].astype(F); s.k = W / 1672; s.reg = [(kd, poly(W, H, [np.array(p) * s.k for p in P], so * s.k), st) for kd, P, so, st in reg]
        g = s.im.max(2); s.hi = np.clip((g - .45) * 2.2, 0, 1); rng = np.random.default_rng(3); s.n = [cv2.GaussianBlur(cv2.resize(rng.random((H // 14 + 2, W // 26 + 2)).astype(F), (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 2) for _ in range(2)]
        s.fine = [cv2.resize(rng.random((H // 3 + 2, W // 9 + 2)).astype(F), (W, H), interpolation=cv2.INTER_LINEAR) for _ in range(2)]
        s.streak = cv2.resize(rng.random((max(4, int(H / (7 * s.k))), max(4, int(W / (75 * s.k))))).astype(F), (W, H), interpolation=cv2.INTER_CUBIC)
    def at(s, t, light=1., im=None):
        k = s.k; x, y = s.x, s.y; dx, dy = np.zeros_like(x), np.zeros_like(x); src = s.im if im is None else im; flow = []; tw = None
        for kd, m, st in s.reg:
            if kd == 'swell':      # breaking waves: they heave, lean and roll on
                dy += m * st * k * (9 * np.sin(x / (118 * k) + t * 2.1) + 4 * np.sin(x / (47 * k) - t * 3.3 + y / (60 * k))); dx += m * st * k * (12 * np.sin(x / (150 * k) + t * 2.1 + 1.4) + 3 * np.sin(y / (22 * k) + t * 3)); dx += m * st * k * 12 * (t - 2.3); dy += m * st * k * 7 * np.sin(t * 2.1 + x / (210 * k))
            if kd == 'sea': dx += m * st * k * (3.2 * np.sin(y / (5.5 * k) + t * 3.1 + 2 * np.sin(x / (90 * k))) + 1.6 * np.sin(y / (2.7 * k) - t * 4.3)); dy += m * st * k * 1.0 * np.sin(x / (30 * k) + t * 2.2); tw = m * st if tw is None else np.maximum(tw, m * st)
            if kd == 'sky': dx += m * st * k * 5.5 * (t - 2.3)      # one slow drift: two laid over each other would show ghosts
            if kd == 'wet': dx += m * st * k * .8 * np.sin(y / (4 * k) + t * 2.6); tw = m * st * .5 if tw is None else np.maximum(tw, m * st * .5)
        out = cv2.remap(src, x + dx, y + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        for m, v, T in flow:      # drift without end: two passes, one fading in while the other jumps back
            a = None
            for i in (0, .5): p = (t / T + i) % 1; q = cv2.remap(src, x + dx + v * (p - .5) * T / 2, y + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); w = 1 - abs(2 * p - 1); a = q * w if a is None else a + q * w
            out = out * (1 - m[..., None]) + a * m[..., None]
        if tw is not None: n = .5 + .5 * np.sin(t * 7 + s.fine[0] * 25) * np.sin(t * 4.1 + s.fine[1] * 25); out = out * (1 + (tw * s.hi)[..., None] * (n[..., None] * 1.1 - .45))
        return out * light
def lamp(img, x, y, r, col, a, k=1.):
    """a soft light laid over the picture (screen)"""
    H, W = img.shape[:2]; R = int(r * 3); x0, x1, y0, y1 = max(0, int(x - R)), min(W, int(x + R)), max(0, int(y - R)), min(H, int(y + R))
    if x1 <= x0 or y1 <= y0: return img
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(F); g = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * r * r))[..., None] * np.array(col, F) * a; p = img[y0:y1, x0:x1]; img[y0:y1, x0:x1] = 1 - (1 - np.clip(p, 0, 1)) * (1 - np.clip(g, 0, 1)); return img
def mirror(bg, r, foot, mask, noise, a=.42, ln=26, k=1.):
    """a person's broken picture on the wet planks"""
    c, al, B = r; x0, y0, x1, y1 = B.C; H, W = bg.shape[:2]; f = int(round(foot)); n = min(H - f, f - y0)
    if n < 4: return bg
    top = f - n - y0; q = np.dstack([c * al[..., None], al])[max(0, top):f - y0][::-1]; q = cv2.blur(q, (max(1, int(5 * k)) | 1, int(ln * k) | 1)); h = q.shape[0]; n = noise[f:f + h, x0:x1]; fade = np.clip(1 - np.arange(h) / (190 * k), 0, 1)[:, None]; w = mask[f:f + h, x0:x1] * a * fade * np.clip(.25 + 1.3 * n, 0, 1.1); p = bg[f:f + h, x0:x1]; A = np.clip(q[..., 3:] * w[..., None], 0, 1); col = q[..., :3] / np.maximum(q[..., 3:], 1e-3); bg[f:f + h, x0:x1] = p * (1 - A) + (col * .75 + p * .25) * A; return bg
def shade(bg, x, y, rx, ry, a):
    H, W = bg.shape[:2]; x0, x1, y0, y1 = max(0, int(x - 2.6 * rx)), min(W, int(x + 2.6 * rx)), max(0, int(y - 2.6 * ry)), min(H, int(y + 2.6 * ry))
    if x1 <= x0 or y1 <= y0: return bg
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(F); g = np.exp(-(((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2) * 1.2) * a; bg[y0:y1, x0:x1] *= (1 - g)[..., None]; return bg
