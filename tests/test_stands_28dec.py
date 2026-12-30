"""An order one sees without a ring: the water itself is lit and pressed behind one leading ring, drops hang, one falls late (whatifs/skyfx3.py, skyfx5.py)."""
import cv2, numpy as np
from whatifs import skyfx as SF, skyfx3 as S3, skyfx5 as S5

W, H = 640, 360; IM = np.zeros((H, W, 3), np.float32); IM[:] = (110, 90, 40); IM[:, ::20] = (190, 170, 110); IM[:, 1::20] = (190, 170, 110)
R = {"at": [.1, .8], "to": [.8, .35], "t0": 0, "t1": .5, "col": [250, 135, 35], "light": [252, 240, 210], "thin": .42, "wash": 1, "wide": .5, "n": 9, "gap": .07}
light = lambda a: ((a.min(2) > 200).astype(np.uint8))


def test_one_ring_and_at_most_one_echo():
    """Bright lines met on the way from its place to its aim, on a dark flat picture; two that touch within a hundredth of the width are one."""
    def rings(q): a = S3.ripple(IM * 0 + 25, {**q, "wash": 0}, .42)[..., 1]; a = cv2.dilate(a, np.ones((7, 7))); u = np.linspace(.15, 1.3, 900); v = a[((.8 - .45 * u) * H).astype(int).clip(0, H - 1), ((.1 + .7 * u) * W).astype(int).clip(0, W - 1)] > 150; return int((np.diff(v.astype(int)) == 1).sum())
    assert rings(R) >= 5 and 1 <= rings({**R, "one": 1}) <= 2


def test_the_water_behind_it_is_lit_and_pressed_softly():
    a = S3.ripple(IM, {**R, "one": 1}, .5); z = (slice(210, 270), slice(150, 260)); assert (a - IM)[z][..., 0].mean() > 18 and light(a)[z].mean() < .06; q = {**R, "one": 1, "wash": 0}; g = lambda t: S3.ripple(IM, q, t)[230, 150:260].max(1); assert np.abs(g(.5) - g(.54)).mean() < 14


def test_drops_fall_then_hang_and_a_single_one_falls_late():
    q = {"box": [.1, .1, .9, .9], "n": 40, "stop": 1.0, "late": 2.0, "seed": 2}; d = lambda t: S5.drops(IM * 0, q, t).max(2); assert np.abs(d(.5) - d(.55)).mean() > .1 and np.abs(d(1.3) - d(1.8)).max() < 1; m = np.abs(d(2.3) - d(1.8)) > 30; assert m.any() and cv2.connectedComponents(cv2.dilate(m.astype(np.uint8), np.ones((9, 9))))[0] <= 3 and (d(1.5) > 60).sum() > 60


def test_a_hanging_drop_is_round_a_falling_one_is_long():
    q = {"box": [.3, .2, .7, .8], "n": 1, "stop": 1.0, "seed": 4, "size": 4}
    def tall(t): y, x = np.where(S5.drops(IM * 0, q, t).max(2) > 60); return np.ptp(y) / max(1, np.ptp(x))
    assert tall(.6) > 1.8 * tall(1.5) and tall(1.5) < 1.6


def test_plans_can_call_them(): assert "drops" in SF.PIECES
