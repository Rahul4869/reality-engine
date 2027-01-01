"""Deeds: each gives key poses or a cycle for ANY of the people; the order of a scene names the deed, from where, to where, when."""
import numpy as np
from solid import *; from pose import *
UP, DN, FW = (0, 1, 0), (0, -1, 0), (0, 0, 1)
STAND = dict(hip=(0, .43, 0), pel=(0, 0, 0), che=(0, 0, 0), fl=(.055, .055, 0), fr=(-.055, .055, 0), tl=(0, 10), tr=(0, -10), hl=('c', (.17, .40, .02)), hr=('c', (-.17, .40, .02)), dl=('c', (.05, -1, .15), (-1, 0, 0)), dr=('c', (-.05, -1, .15), (1, 0, 0)))
def kneel(near='l', lean=0, sit=0):      # one knee down (the near one), the other foot planted
    n, f = ('l', 'r') if near == 'l' else ('r', 'l'); g = 1 if n == 'l' else -1
    return {'hip': (0, .262 - .03 * sit, -.03 + .0 * lean), 'f' + n: (g * .07, .135, -.215), 't' + n: (82, 0), 'k' + n: (g * .05, -1, .35), 'f' + f: (-g * .065, .055, .175), 't' + f: (0, -g * 6), 'k' + f: (-g * .15, .6, 1)}
FOURS = dict(hip=(0, .240, -.04), pel=(72, 0, 0), che=(90, 0, 0), fl=(.075, .072, -.262), fr=(-.075, .072, -.262), tl=(140, 0), tr=(140, 0), kl=(.05, -1, .2), kr=(-.05, -1, .2), hl=('c', (.165, .050, .285)), hr=('c', (-.165, .050, .275)), dl=('c', (.15, -.18, 1), (.1, -1, -.2)), dr=('c', (-.15, -.18, 1), (-.1, -1, -.2)), gl=(.05, .85, .7), gr=(.05, .85, .7), el=(.6, .2, -1), er=(-.6, .2, -1))
SQUAT = dict(hip=(0, .165, -.085), pel=(34, 0, 0), che=(42, 0, 0), fl=(.125, .055, .0), fr=(-.125, .055, .0), tl=(0, 32), tr=(0, -32), kl=(1.0, 1.0, .5), kr=(-1.0, 1.0, .5), hl=('c', (.060, .085, .135)), hr=('c', (-.040, .085, .150)), dl=('c', (.15, -.9, .6), (0, -.6, -.8)), dr=('c', (-.15, -.9, .6), (0, -.6, -.8)), gl=(.08, .8, .8), gr=(.08, .8, .8), el=(.5, 0, -1), er=(-.5, 0, -1))
SIT = dict(hip=(0, .085, -.075, 1), pel=(-4, 0, 0), che=(6, 0, 0), fl=(.092, -.215, .165), fr=(-.092, -.215, .165), tl=(28, 6), tr=(28, -6), kl=(.12, 1, .6), kr=(-.12, 1, .6))
def lerpP(A, B, w):
    """A: a pose given by a cycle, B: the pose of the keys; w 0..1"""
    for k in A:
        if k in ('hl', 'hr', 'dl', 'dr'): a, b, u = B[k]; B[k] = (A[k], b if u > .5 else a, w) if w < 1 else B[k]
        else: B[k] = lp(A[k], B[k], w)
def run(t, x0, v, z, yaw, D, step=.345, lean=24, hold=None, off=0., lift=1.):
    """running by distance: the foot on the ground stays where it was put"""
    H = D.H; s = abs(v) * t; L = 2 * step * H; ph = s / L + off; leg = D.hy; P = {}; d = .34; bk = .045; a = d * L / H / 2; pt = lambda p, q: tuple(sum(c * w for c, w in zip(col, ((1 - q) ** 3, 3 * q * (1 - q) ** 2, 3 * q * q * (1 - q), q ** 3))) for col in zip(*p))
    for k, o in (('l', 0.), ('r', .5)):
        p = (ph + o) % 1; g = 1 if k == 'l' else -1
        if p < d: u = p / d; y, zf, pi = .055 + .045 * max(0, u - .55) / .45, a * (1 - 2 * u) - bk, -14 * (1 - min(1, u * 4)) + 46 * max(0, u - .55) / .45
        else: u = (p - d) / (1 - d); y, zf = pt([(.10, -a - bk), (.36 * lift, -a - .20 - bk), (.30 * lift, a + .20 - bk), (.055, a - bk)], u); pi = 46 + 42 * np.sin(np.pi * min(1, u * 1.5)) - 70 * u ** 1.3 if u < 1 else -14
        P['f' + k] = (g * .038, y, zf); P['t' + k] = (pi, g * 3); P['k' + k] = (g * .08, .2, 1)
        q = np.cos(2 * np.pi * (p - .10)); P['h' + k] = ('c', (g * (.125 - .03 * abs(q)), .46 - .035 * q, .05 - .19 * q)); P['d' + k] = ('c', (0, .35 - .2 * q, 1 - .3 * q), (-g, 0, 0)); P['g' + k] = (.85, 0, 0); P['e' + k] = (g * .4, -.4, -1)
    b = np.cos(4 * np.pi * (ph - .09)); P['hip'] = (0, .410 - .030 * b, 0); P['pel'] = (lean * .7, 9 * np.sin(2 * np.pi * ph), 3 * np.sin(2 * np.pi * ph)); P['che'] = (lean, -12 * np.sin(2 * np.pi * ph), 0); P['neck'] = (0, .006 * b, .012)
    if hold: P['h' + hold] = ('c', ((-.05 if hold == 'r' else .05), .41 + .012 * b, .30)); P['d' + hold] = ('c', (0, .5, 1), ((1 if hold == 'r' else -1), 0, .1)); P['g' + hold] = (.62, 0, .2)
    P['root'] = (x0 + v * t, z, yaw); return P
def sm(t, a, b): u = min(1, max(0, (t - a) / (b - a))); return u * u * (3 - 2 * u)
