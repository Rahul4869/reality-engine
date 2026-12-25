"""THE WIDE FILM, a bought picture made as fine as the film needs it when a part of it fills the screen. See docs/CURRENT/SYSTEM.md."""
# Seen 25 Dec 2026: a near shot shows some 625 dots of a 1K picture, 1,920 wide: soft. Google's 2K picture costs half as much again; this costs nothing. The enlarger is Real-ESRGAN's small general one (realesr-general-x4v3,
# Xintao Wang, BSD-3: data/story/enlarger/LICENSE.txt), as ONNX. It draws edges and hair clean and wipes the grain of cloth and skin away: a part of the drawn picture is laid back over it.
from __future__ import annotations
import hashlib, os

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "enlarger", "realesr-general-x4v3.onnx"); SUM = "1940a93ee08283a0a7286183186357b1688fe9fa8ede74604b424586aaddf112"
WIDE, OWN = 3840, 0.35      # as fine as storylayer.ground works; so much of the drawn picture stays
TILE, EDGE = 256, 16        # it is done in squares, each with so much of its neighbours that no seam shows
_NET = []

def right():
    with open(FILE, "rb") as f: return hashlib.sha256(f.read()).hexdigest() == SUM

def on():
    """Offline nothing is enlarged by itself: a practice film's cards gain nothing by it."""
    from whatifs import core
    return not core.FAKE

def _net():
    if not _NET:
        import onnxruntime as ort
        if not right(): raise RuntimeError("the enlarger's file is not the one we know")
        o = ort.SessionOptions(); o.enable_cpu_mem_arena = o.enable_mem_pattern = False; o.log_severity_level = 3; _NET.append(ort.InferenceSession(FILE, o, providers=["CPUExecutionProvider"]))
    return _NET[0]

def larger(pic, out):
    """`pic` up to four times as fine, never wider than WIDE, as the file `out`."""
    import cv2, numpy as np
    g = cv2.imread(pic)
    if g is None: raise RuntimeError("the picture could not be read")
    h, w = g.shape[:2]; net = _net(); name = net.get_inputs()[0].name; big = np.zeros((4 * h, 4 * w, 3), np.uint8); x = g[:, :, ::-1].astype(np.float32) / 255
    for t in range(0, h, TILE):
        for l in range(0, w, TILE):
            a, b, c, d = max(0, t - EDGE), min(h, t + TILE + EDGE), max(0, l - EDGE), min(w, l + TILE + EDGE); q = net.run(None, {name: x[a:b, c:d].transpose(2, 0, 1)[None]})[0][0].transpose(1, 2, 0)[:, :, ::-1]
            e, r = min(h, t + TILE), min(w, l + TILE); big[4 * t:4 * e, 4 * l:4 * r] = np.uint8(np.clip(q[4 * (t - a):4 * (e - a), 4 * (l - c):4 * (r - c)], 0, 1) * 255 + 0.5)
    s = min(4.0, WIDE / w); size = (round(w * s), round(h * s)); new = big if s == 4.0 else cv2.resize(big, size, interpolation=cv2.INTER_AREA)
    if not cv2.imwrite(out, cv2.addWeighted(new, 1 - OWN, cv2.resize(g, size, interpolation=cv2.INTER_CUBIC), OWN, 0), [cv2.IMWRITE_PNG_COMPRESSION, 1]): raise RuntimeError("the enlarged picture could not be written")
    return out
