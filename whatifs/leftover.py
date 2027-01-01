"""What was left of a thing that was painted out: a half-erased wing, a smear, a sun that lost its shape. See docs/CURRENT/SYSTEM.md."""
# The reader of our own movement names such a place (recipes.ORDER, "leftover": [x, y, r], parts of the width, y of the height). Its piece comes from another painting of the same place where that one is clean there
# (laid); where none is, the camera keeps off it (recipes.kept_off). Nothing is painted again and no film waits for it. Our own fills are held to the same measure (stands_out).
import math, os

SIDE = 960                 # everything is measured at this width
SAME, INK = 8.0, .004      # round the place two paintings differ by so much in the middle at most: then they show one place; and so small a part of the clean one may be drawn in ink: a thing stands there, not the bare place
STRANGE, STRANGE_MOST = 16.0, .06     # a colour that stands nowhere round a filled place is strange; of more than this part of it the eye says: here was something


def _round(shape, spot, a=0.0, b=1.0):
    import numpy as np
    h, w = shape[:2]; y, x = np.mgrid[0:h, 0:w]; d = np.hypot(x / w - spot[0], (y - spot[1] * h) / w) / max(1e-4, spot[2]); return (d >= a) & (d < b)


def _small(path):
    import cv2
    im = cv2.imread(path) if isinstance(path, str) else path
    return None if im is None else cv2.resize(im, (SIDE, round(SIDE * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA)


def clean(path, others, spot):
    """The painting among `others` that shows the same place and has nothing at `spot`, None where there is none."""
    import numpy as np
    me = _small(path); best = None
    if me is None: return None
    ring, here = _round(me.shape, spot, 1.15, 2.0), _round(me.shape, spot)
    for o in others:
        im = _small(o) if os.path.abspath(o) != os.path.abspath(path) else None
        if im is None or im.shape != me.shape or not ring.any() or not here.any(): continue
        if float(np.median(np.abs(im.astype(int) - me).mean(2)[ring])) > SAME or float(np.abs(im.astype(int) - me).mean(2)[here].mean()) < 2: continue      # another place, or the very same picture
        ink = float((im.max(2)[here] < 70).mean()); odd = stands_out(im, here)
        if ink <= INK and odd <= STRANGE_MOST and (best is None or odd < best[0]): best = (odd, o)
    return best and best[1]


def laid(path, other, spot, to, heads=()):
    """The painting with the clean piece of the other one laid in, soft at its edge; no head of this painting is touched."""
    import cv2, numpy as np
    me, im = cv2.imread(path), cv2.imread(other); h, w = me.shape[:2]; im = cv2.resize(im, (w, h), interpolation=cv2.INTER_CUBIC) if im.shape[:2] != (h, w) else im; y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot(x / w - spot[0], (y - spot[1] * h) / w) / spot[2]; m = np.clip((1.35 - d) / .3, 0, 1)
    for q in heads: m *= np.clip((np.hypot(x / w - q["at"][0], (y - q["at"][1] * h) / w) / q["r"] - 1.06) / .12, 0, 1)
    m = (m * m * (3 - 2 * m))[..., None]; cv2.imwrite(to, (me * (1 - m) + im * m + .5).astype(np.uint8)); return to


def stands_out(im, hole):
    """The part of a filled place whose colour stands nowhere close round it (0 to 1)."""
    import cv2, numpy as np
    hole = np.asarray(hole, bool)
    if not hole.any(): return 0.0
    n = max(3, int(math.sqrt(hole.sum()) * .35)); near = (cv2.dilate(hole.astype(np.uint8), np.ones((2 * n + 1,) * 2, np.uint8)) > 0) & ~(cv2.dilate(hole.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    if near.sum() < 50: return 0.0
    lab = cv2.cvtColor(cv2.GaussianBlur(im, (0, 0), 1.5), cv2.COLOR_BGR2LAB).astype(np.float32); cells, count = np.unique((lab[near] // 8).astype(int), axis=0, return_counts=True); cells = cells[count >= max(2, near.sum() * .0015)] * 8 + 4.0
    if not len(cells): return 0.0
    A = lab[hole]; A = A[::max(1, len(A) // 6000)]; d = np.sqrt(((A[:, None, :] - cells[None]) ** 2).sum(2)).min(1); return float((d > STRANGE).mean())
