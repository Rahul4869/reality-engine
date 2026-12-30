"""A painting that is bent by a field at its own rim opens no black edge (official 30 Dec 2026: seen in the first minute of film one).
No key, no net, no money."""
import types
import numpy as np
from whatifs import paintlive as PL


def test_a_bend_at_the_rim_reads_the_painting_itself():
    p = np.linspace(-20, 219, 240, dtype=np.float32)[None, :]      # the picture's own pixels are 0 to 199; 20 more on either side
    inside = (p >= 0) & (p <= 199)
    for push in (12.0, -12.0):
        q = PL._within(p, np.full_like(p, push), 200)
        assert q.dtype == np.float32 and q[inside].min() >= 0 and q[inside].max() <= 199      # where the unbent painting covers, the bent one covers too
        assert np.allclose(q[~inside], (p - push)[~inside])      # outside it the picture ends where it ended
        mid = (p > 40) & (p < 160); assert np.allclose(q[mid], (p - push)[mid])      # and away from the rim nothing changes


def test_the_fast_maps_keep_a_full_painting_full():
    import cv2
    L = types.SimpleNamespace(w=200, h=120, F=[], a=np.ones((120, 200), np.float32), _fmap=None)
    L.moved = lambda t, cut: tuple(np.full((cut[0].stop - cut[0].start, cut[1].stop - cut[1].start), v, np.float32) for v in (9.0, -7.0))
    mx, my = PL._field_maps(L, [[1, 0, 0], [0, 1, 0]], (slice(0, 120), slice(0, 200)), .5)
    a = cv2.remap(L.a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    assert a.min() > .99
