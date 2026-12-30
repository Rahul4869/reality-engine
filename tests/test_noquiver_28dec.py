"""Never trembling (28 Dec 2026): the standing wave, the blue ripple, the ribbon, the roar, the drum skin and the held fist do not jump back and forth from one frame to the next once they have struck."""
import numpy as np, pytest

from whatifs import skyfx  # noqa: F401 - the pieces are read through it
from whatifs import skyfx2, skyfx3, skyfx4, skyfx5

W, H = 640, 360
Y, X = np.mgrid[0:H, 0:W]
IM = np.repeat((((X // 3 + Y // 3) % 2) * 150 + 60)[..., None], 3, axis=2).astype(np.float32)      # a fine check: any shift of a pixel or two is seen
FOUR = [(skyfx2.wave, {"stop": 1}, 2.0),
        (skyfx3.ripple, {"at": [.1, .8], "to": [.8, .3], "t0": .2, "t1": 1.2}, 1.5),
        (skyfx4.saw, {"path": [[.9, .5, .02], [.4, .6, .08], [.3, .2, .05]], "go": [[.2, 0], [1.2, 1]]}, 2.2),
        (skyfx5.roar, {"path": [[.95, .44, .03], [.80, .50, .07], [.58, .64, .17], [.36, .88, .36]], "go": [[0, 0], [1, 1]], "seed": 3, "trench": 0, "spray": 0}, 2.4),
        (skyfx4.tremble, {"t0": .5, "dur": .5}, .7),
        (skyfx3.fist, {"at": [.6, .5], "t0": 0, "t1": 1, "heard": .6}, .9)]


def jumps(f, q, t):
    a, b, c = (np.asarray(f(IM.copy(), dict(q), t + k / 60), np.float32) for k in (0, 1, 2))
    d1, d2 = b - a, c - b
    return float(((np.abs(d1).max(2) > 25) & (np.abs(d2).max(2) > 25) & ((d1 * d2).sum(2) < 0)).mean())


@pytest.mark.parametrize("f,q,t", FOUR, ids=[f.__name__ for f, _q, _t in FOUR])
def test_no_jump_back_and_forth_once_it_has_struck(f, q, t):
    assert jumps(f, q, t) < (.001 if f is skyfx2.wave else .012)      # what is left is the flow of the ribbon and of the light; the old shivers measured .002 and .029 to .09
