"""The black ribbon with earlier pictures in it: teeth stand before and behind them, and they breathe (whatifs/skyfx4.py)."""
import cv2, numpy as np
from whatifs import skyfx  # noqa: F401  (first: the pieces take their brushes from it)
from whatifs.skyfx4 import saw

W, H = 640, 360; IM = np.full((H, W, 3), 120, np.float32)


def rib(tmp, t, **k):
    im = np.zeros((200, 160, 3), np.uint8); im[:] = (0, 255, 0); im[5:195, 10:150] = (210, 210, 210); im[5:195:12, 10:150] = (40, 40, 40); p = str(tmp / "a.png"); cv2.imwrite(p, im); return saw(IM, {"path": [[-.2, .5, .5], [.5, .5, .5], [1.2, .5, .5]], "col": "black", "flow": 0, "pitch": .4, "pics": [{"pic": p, "s": .5, "h": .8}], **k}, t)


def test_teeth_stand_before_the_picture_and_leave_its_upper_part_free(tmp_path):
    a = rib(tmp_path, 1.0); z = a[:, 230:410].max(2); assert (z[90:190] > 110).mean() > .55; low = z[215:300]; dark = (low < 90).mean(0); assert dark.max() > .75 and dark.min() < .55


def test_the_picture_breathes_while_the_ribbon_stands(tmp_path):
    d = np.abs(rib(tmp_path, 1.0) - rib(tmp_path, 2.1)).max(2)[90:200, 230:410]; assert d.mean() > .8 and np.abs(rib(tmp_path, 1.0) - rib(tmp_path, 1.02)).max(2)[90:200, 230:410].mean() < 1.5
