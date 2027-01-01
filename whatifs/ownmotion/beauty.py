"""beauty.py: paused at any moment, a picture of the clip must be as beautiful as the painting. Lays a picture beside the same piece of the painting (same camera) and measures detail, light and colour; 1.00 = as the painting, under .90 = not good enough."""
import cv2, numpy as np
def stats(i):
    """detail: what a fine brush leaves; light: mean brightness; colour: mean strength of the colours"""
    f = np.float32(i); g = f @ np.float32([.114, .587, .299]); return dict(detail=float(np.abs(g - cv2.GaussianBlur(g, (0, 0), 1.5 * max(i.shape[:2]) / 1920)).mean()), light=float(g.mean()), colour=float((f.max(2) - f.min(2)).mean()))
def ratio(pic, ref): a, b = stats(pic), stats(ref); return {k: a[k] / max(b[k], 1e-6) for k in a}
def piece(st, tex, cam=None):
    """the same piece of the painting, through the camera the stage has now"""
    import copy
    keep = st.im; c = st.cam; sx, sy, pu = c.sx, c.sy, c.push; c.sx = c.sy = c.push = 0; st.back(tex); r = st.out(st.W, st.H); st.im = keep; c.sx, c.sy, c.push = sx, sy, pu; return r
_T = {}
def against(st, pic, REF, t):
    """REF: [(from, to, name of the painting)]"""
    import puppet; n = next(c for a, b, c in REF if a <= t + 1e-3 < b); q = lambda f: puppet.SRC + f
    if n not in _T: import os; f = q(n + "_whole.jpg"); i = cv2.imread(f if os.path.exists(f) else q(n + "_x2.jpg")); _T[n] = puppet.Tex(cv2.resize(i, (puppet.TEXW, puppet.TEXH), interpolation=cv2.INTER_AREA))
    r = piece(st, _T[n]); return ratio(pic, cv2.resize(r, (pic.shape[1], pic.shape[0]), interpolation=cv2.INTER_AREA))
