"""The drawing helpers do their work only where something is drawn, and give the same picture (whatifs/skyfx.py, skyfx2.py, skyfx3.py)."""
import time
import numpy as np
from whatifs import skyfx as SF, skyfx2 as S2, skyfx3 as S3

G = np.random.RandomState(3); IM = (G.rand(360, 640, 3) * 255).astype(np.float32); X, Y = SF.xy(IM)
def spent(f, n=5): f(); a = [0.0] * n; [a.__setitem__(i, -time.perf_counter() + (f(), time.perf_counter())[1]) for i in range(n)]; return min(a)


def test_a_layer_is_laid_as_before_and_leaves_the_old_picture_alone():
    m = np.zeros((360, 640), np.float32); m[100:140, 200:300] = G.rand(40, 100); old = IM.copy()
    for c in (SF.col(10, 200, 90), IM[::-1]): assert np.allclose(SF.lay(IM, m, c), IM * (1 - m[..., None]) + c * m[..., None], atol=.01) and (IM == old).all()
    assert np.allclose(SF.lay(IM, m * 0, SF.col(1, 2, 3)), IM)


def test_a_small_layer_is_quicker_than_a_whole_one():
    m = np.zeros((1080, 1920), np.float32); m[100:140, 200:300] = 1; big = np.zeros((1080, 1920, 3), np.float32); assert spent(lambda: SF.lay(big, m, SF.INK)) < .6 * spent(lambda: big * (1 - m[..., None]) + SF.INK * m[..., None])


def test_the_noise_repeats_without_a_seam_as_before():
    a = SF.noise(5, 2.0); n = a.shape[0]; u, v = X * 3 - 1.7, Y * 2 + 4.2; import cv2; b = cv2.remap(a, ((u * n) % n).astype(np.float32), ((v * n) % n).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); assert np.abs(SF.look(a, u, v) - b).max() < .01


def test_dust_touches_only_its_own_part_of_the_picture_and_costs_only_that():
    q = {"at": [.2, .4], "h": .12, "free": .01, "t0": 0}; big = np.zeros((720, 1280, 3), np.float32) + 90; im = S2.dust(big, q, .12); assert (im[600:] == 90).all() and (im != 90).any(); assert spent(lambda: S2.dust(big, q, .12), 3) < .75 * spent(lambda: S2.dust(big, {**q, "at": [.5, .9], "h": 1.6}, 1.0), 3)


def test_a_ripple_that_has_died_away_costs_nothing():
    q = {"at": [.1, .8], "to": [.6, .4], "t0": 0, "t1": .4, "fade": 3}; assert S3.ripple(IM, q, 2.4) is IM and np.abs(S3.ripple(IM, q, .5) - IM).max() > 30
