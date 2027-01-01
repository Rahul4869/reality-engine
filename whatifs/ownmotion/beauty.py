"""beauty.py: paused at any moment, a picture of the clip must be as beautiful as the painting. Lays a picture beside the same piece of the painting (same camera) and measures detail, light and colour; 1.00 = as the painting, under .90 = not good enough. See docs/CURRENT/SYSTEM.md."""
import cv2, numpy as np
def stats(i):
    """detail: what a fine brush leaves; light: mean brightness; colour: mean strength of the colours"""
    f = np.float32(i); g = f @ np.float32([.114, .587, .299]); return dict(detail=float(np.abs(g - cv2.GaussianBlur(g, (0, 0), 1.5 * max(i.shape[:2]) / 1920)).mean()), light=float(g.mean()), colour=float((f.max(2) - f.min(2)).mean()))
def ratio(pic, ref): a, b = stats(pic), stats(ref); return {k: a[k] / max(b[k], 1e-6) for k in a}
def piece(st, tex, cam=None):
    """the same piece of the painting, through the camera the stage has now"""
    import copy
    keep = st.im; c = st.cam; sx, sy, pu = c.sx, c.sy, c.push; c.sx = c.sy = c.push = 0; st.back(tex); r = st.out(st.W, st.H); st.im = keep; c.sx, c.sy, c.push = sx, sy, pu; return r
