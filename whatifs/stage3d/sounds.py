"""What every deed and every place of our own 3D kit sounds like, made by this code alone from noise and sines (started by whatifs/kit3d.py own_sounds). See docs/CURRENT/SYSTEM.md."""
# SOUNDS: what every deed and every place sounds like, made by this code alone from noise and sines. No file is loaded, nothing is bought.
# SOUNDS = { deed: [(seconds after its start, sound, strength[, more])] }; more = {'each': 0.34} again and again until the deed ends, {'long': 1} as long as the deed.
# PLACES = { place: what is always there (wind, room) and how the walls answer }.
# film(cues, stretches, seconds) -> stereo sound;  lay(voice, sound) -> the finished mix and a report. mix_film.py is the command.
# While the voice speaks everything else lies at least UNDER decibels below it; that is measured at the end, not hoped for. Two things touch the voice: a
# shot (it gives way for a quarter of a second) and a radio or a phone (a stretch with "via": it sounds as heard through one).
import importlib.util
import os

import numpy as np

SR, UNDER, GAP = 48000, 16.0, -3.0        # UNDER: below the voice while it speaks; GAP: how loud a shot may be in a pause, against the voice
BED, GIVE, HOLD = -21.0, -10.0, .25        # the place, always, against the voice; how far and how long the voice gives way to a shot
F4 = np.float32


def db(x):
    return 10 ** (x / 20)


# ---------- small tools
class Maker:
    """one sound being made; its own luck, so that no two steps are the same and a film is the same every time it is made"""

    def __init__(self, seed):
        self.r = np.random.default_rng(seed)

    def u(self, a, b):
        return float(self.r.uniform(a, b))

    def t(self, d):
        return np.arange(max(8, int(d * SR))) / SR

    def band(self, n, lo, hi, steep=4):
        """noise between two pitches with soft edges, loudness 1"""
        m = int(2 ** np.ceil(np.log2(max(n, 64))))
        f = np.fft.rfftfreq(m, 1 / SR)
        s = np.fft.rfft(self.r.standard_normal(m))
        x = np.fft.irfft(s / (1 + (lo / np.maximum(f, 1)) ** steep) / (1 + (f / hi) ** steep), m)[:n]
        return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)

    def low(self, n, lo, hi, sr, steep=6):
        """the same for low pitches, with fewer points a second"""
        k = int(2 ** np.ceil(np.log2(n + 1)))
        f = np.fft.rfftfreq(k, 1 / sr)
        x = np.fft.irfft((self.r.standard_normal(len(f)) + 1j * self.r.standard_normal(len(f))) / (1 + (lo / np.maximum(f, 1)) ** steep) / (1 + (f / hi) ** steep), k)[:n]
        return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)

    def walk(self, n, each, lo, hi):
        """a smooth wandering between lo and hi, a new aim every `each` seconds"""
        k = int(n / SR / each) + 3
        y = self.r.uniform(lo, hi, k)
        x = np.arange(n) / SR / each
        i = x.astype(int)
        w = x - i
        w = w * w * (3 - 2 * w)
        return y[i] * (1 - w) + y[i + 1] * w

    def modes(self, t, fs, d0, tilt=0.6, hit=0.5):
        """a struck body: each tone dies in its own time, the high ones first"""
        x = np.zeros(len(t))
        for f in fs:
            f *= self.u(0.985, 1.015)
            x += self.u(0.35, 1) * (fs[0] / f) ** tilt * np.sin(2 * np.pi * f * t + self.u(0, 6.28)) * np.exp(-t * (f / fs[0]) ** hit / d0)
        return x

    def grains(self, d, n, lo, hi, each, shape=None):
        """many tiny breaks: snow, ice, gravel"""
        L = int(d * SR)
        x = np.zeros(L + int(0.05 * SR))
        for _ in range(n):
            k = self.r.beta(1.3, 1.8) if shape is None else shape(self.r)
            i, m = int(k * (L - 1)), int(self.u(0.6, 1.6) * each * 5 * SR)
            m = min(m, len(x) - i)
            c = self.u(lo, hi)
            g = self.band(m, c * 0.6, c * 1.6) * np.exp(-np.arange(m) / SR / each)
            x[i:i + m] += g * self.u(0.2, 1) ** 1.5
        return x


def env(t, a, d):
    return np.minimum(1, t / a) * np.exp(-np.maximum(0, t - a) / d)


def hump(n, p=1.0, peak=0.5):
    k = np.arange(n) / n
    return np.sin(np.pi * k ** (np.log(0.5) / np.log(peak))) ** p


def add(x, y, at=0.0, g=1.0):
    i = int(at * SR)
    if i + len(y) > len(x):
        x = np.concatenate([x, np.zeros(i + len(y) - len(x))])
    x[i:i + len(y)] += y * g
    return x


STEEL = [58, 87, 131, 178, 243, 319, 402, 548, 701, 926, 1210, 1630, 2250]       # an empty steel box as large as a boat
BRASS = [2150, 3420, 5230, 7480]
LID = [310, 742, 1290, 2080, 3350]                                              # a helmet


# ---------- the sounds: m = Maker, d = wanted length for lasting ones, k = strength 0 to 1. Each is made at about the loudness 1 while it is loud
def crack(m, d, k):
    """the rifle, heard in the room it is fired from: snap, body, then the street takes it"""
    t = m.t(1.1)
    n = len(t)
    f0 = m.u(44, 52)
    x = m.band(n, 1100, 13000) * np.exp(-t / m.u(0.009, 0.013)) * 1.0 + m.band(n, 160, 1900) * np.exp(-t / 0.060) * 0.62
    x += np.sin(2 * np.pi * (f0 * t + 75 / 30 * (1 - np.exp(-30 * t)))) * np.exp(-t / 0.13) * 1.0 + m.band(n, 90, 500) * env(t, 0.03, 0.22) * 0.16
    return np.tanh(x * 1.7) * 1.9


def crack_far(m, d, k):
    """the same shot for him who stands in the street: first the whip of the bullet, then the dull report from the window"""
    t = m.t(1.3)
    n = len(t)
    x = m.band(n, 2200, 14000) * np.exp(-t / 0.0035) * 1.5 + m.band(n, 700, 5000) * np.exp(-t / 0.012) * 0.5
    late = m.u(0.15, 0.20)
    u = np.maximum(0, t - late)
    x += (t > late) * (m.band(n, 90, 900) * env(u, 0.004, 0.075) * 0.75 + np.sin(2 * np.pi * (46 * u + 1.6 * (1 - np.exp(-26 * u)))) * env(u, 0.003, 0.12) * 0.8)
    return np.tanh(x * 1.5) * 1.7


def hit(m, d, k):
    t = m.t(0.30)
    n = len(t)
    return np.tanh(m.band(n, 90, 850) * env(t, 0.001, 0.024) * 1.5) + np.sin(2 * np.pi * 72 * t) * env(t, 0.001, 0.045) + m.band(n, 1500, 5000) * env(t, 0.001, 0.006) * 0.3


def thud(m, d, k, f=43, soft=0.0):
    t = m.t(0.42)
    n = len(t)
    return np.sin(2 * np.pi * (f * t + 1.3 * (1 - np.exp(-35 * t)))) * env(t, 0.002 + 0.01 * soft, 0.075) * 1.3 + m.band(n, 120, 850 - 500 * soft) * env(t, 0.002 + 0.008 * soft, 0.035) * 0.5


def body(m, d, k):
    """a man goes down: hip, shoulder, then arms"""
    x = thud(m, 0, 1)
    x = add(x, thud(m, 0, 1, 50), m.u(0.10, 0.15), 0.75)
    x = add(x, cloth(m, 0.3, 1), 0.02, 0.35)
    return add(x, thud(m, 0, 1, 66, 0.4), m.u(0.23, 0.30), 0.35)


def body_soft(m, d, k):
    return add(thud(m, 0, 1, 48, 1.0) * 0.8, cloth(m, 0.35, 1), 0.0, 0.4)


def slide(m, d, k):
    """cloth and a body over ice: bright at first, then lower and slower"""
    d = d or 1.3
    t = m.t(d)
    n = len(t)
    v = np.maximum(0, 1 - t / d) ** 1.1
    x = m.band(n, 1100, 5200) * v ** 1.7 + m.band(n, 260, 1500) * v * 0.75
    return x * np.minimum(1, t / 0.04) * m.walk(n, 0.035, 0.45, 1.15)


def step(m, d, k):
    """boot on ice with a little snow: heel, crunch, toe"""
    t = m.t(0.20)
    x = np.sin(2 * np.pi * (m.u(60, 74) * t + 0.9 * (1 - np.exp(-45 * t)))) * env(t, 0.001, 0.028) * 0.8 + m.band(len(t), 180, 1100) * env(t, 0.001, 0.013) * 0.55
    x = add(x, m.grains(0.10, int(m.u(14, 22)), 1100, 5600, 0.0028), 0.004, 0.75)
    return add(x, m.grains(0.06, int(m.u(5, 10)), 1500, 6500, 0.0022), m.u(0.085, 0.115), 0.5)


def step_slow(m, d, k):
    """a slow careful step: the crunch is longer than the knock"""
    x = m.grains(0.26, int(m.u(34, 48)), 700, 4600, 0.0036) * 0.85
    return add(x, thud(m, 0, 1, 58, 0.6), 0.01, 0.35)


def step_board(m, d, k):
    t = m.t(0.25)
    return np.sin(2 * np.pi * (m.u(84, 100) * t + 0.6 * (1 - np.exp(-40 * t)))) * env(t, 0.002, 0.045) + m.band(len(t), 250, 1400) * env(t, 0.001, 0.014) * 0.4


def snow(m, d, k):
    """snow pushed by hands, knees, a boat's edge"""
    d = d or 0.45
    return m.grains(d, int(150 * d), 500, 3800, 0.004) * 0.8 + m.band(int((d + 0.05) * SR), 500, 3000)[:int(d * SR) + int(0.05 * SR)] * hump(int(d * SR) + int(0.05 * SR), 1.4, 0.4) * 0.3


def crawl(m, d, k):
    """belly and elbows over ice: a long pull, a short rest, again"""
    d = d or 1.6
    x = np.zeros(int(d * SR))
    at = 0.0
    while at < d - 0.35:
        e = m.u(0.42, 0.55)
        x = add(x, slide(m, e, 1)[::-1] * hump(int(e * SR), 0.8, 0.45)[:int(e * SR)], at, 0.6)
        x = add(x, m.grains(0.15, 16, 900, 4000, 0.003), at + 0.04, 0.5)
        at += e + m.u(0.14, 0.24)
    return x


def cloth(m, d, k, lo=450, hi=3600):
    d = d or 0.30
    n = int(d * SR)
    return m.band(n, lo, hi) * hump(n, 1.1, 0.42) * m.walk(n, 0.022, 0.25, 1.15)


def coat(m, d, k):
    """heavy wool on the move, lower than cloth"""
    return cloth(m, d or 0.45, k, 180, 2200)


def pat(m, d, k):
    return add(thud(m, 0, 1, 88, 0.8) * 0.5, cloth(m, 0.16, 1), 0, 0.6)


def air(m, d, lo, hi, peak, form):
    """breath: noise through a mouth"""
    n = int(d * SR)
    x = m.band(n, lo, hi) * 0.6
    for f, w in form:
        x = x + m.band(n, f * (1 - w), f * (1 + w), 8) * 0.55
    return x * hump(n, 1.3, peak)


def gasp(m, d, k):
    """a man comes back to life: one sharp breath in"""
    return add(air(m, 0.42, 1100, 5200, 0.62, [(1500, 0.18), (2700, 0.14)]), air(m, 0.55, 450, 1900, 0.28, [(700, 0.2)]), 0.52, 0.45)


def breath(m, d, k):
    return air(m, d or 0.60, 420, 2100, 0.30, [(650, 0.2), (1400, 0.15)])


def breath_in(m, d, k):
    return air(m, d or 0.45, 900, 4200, 0.62, [(1700, 0.2)])


def shiver(m, d, k):
    """teeth and breath in the cold"""
    d = d or 0.7
    n = int(d * SR)
    return breath_in(m, d, k) * (0.55 + 0.45 * np.sin(2 * np.pi * np.cumsum(m.walk(n, 0.1, 8, 12)) / SR))


def blow(m, d, k):
    return air(m, d or 0.75, 300, 2600, 0.35, [(900, 0.3)])


def bolt_one(m, t0, g, lo, hi):
    t = m.t(0.10)
    return (m.band(len(t), lo, hi) * env(t, 0.0004, 0.006) + m.band(len(t), 450, 1500) * env(t, 0.0008, 0.011) * 0.6 + m.modes(t, [1850, 3100, 4700], 0.010) * 0.5) * g


def bolt(m, d, k):
    """up, back, home, down: oiled steel"""
    x = np.zeros(int(0.75 * SR))
    for at, g, lo, hi in ((0, 0.7, 1900, 8000), (0.14, 1.0, 1200, 6000), (0.42, 0.9, 1200, 6000), (0.56, 0.75, 1900, 8000)):
        x = add(x, bolt_one(m, 0, g, lo, hi), at + m.u(0, 0.012))
    for at in (0.05, 0.31):
        n = int(0.10 * SR)
        x = add(x, m.band(n, 1500, 6000) * hump(n, 1, 0.6), at, 0.16)
    return x


def brass(m, d, k):
    """the empty case on the boards: three, four hops"""
    x = np.zeros(int(0.5 * SR))
    at, g = 0.0, 1.0
    while g > 0.12:
        t = m.t(0.14)
        x = add(x, m.modes(t, [3900, 6350, 8800], 0.028, 0.3), at, g)
        at += 0.13 * g ** 0.5
        g *= m.u(0.45, 0.62)
    return x


def jingle(m, d, k):
    """one buckle moves"""
    x = np.zeros(int(0.12 * SR))
    for _ in range(int(m.u(2, 5))):
        x = add(x, m.modes(m.t(0.10), BRASS, 0.016, 0.35), m.u(0, 0.09), m.u(0.3, 1))
    return x * 0.8


def buckle(m, d, k):
    """strap pulled, tongue in, click"""
    x = cloth(m, 0.20, 1, 700, 4200) * 0.35
    x = add(x, creak(m, 0.16, 1), 0.05, 0.25)
    return add(add(x, jingle(m, 0, 1), 0.10, 0.35), bolt_one(m, 0, 1.0, 1500, 6500), 0.24)


def buckle_miss(m, d, k):
    """he does not find the hole: brass ticks against brass, slips, again"""
    x = np.zeros(int(0.3 * SR))
    at = 0.0
    for _ in range(int((d or 1.5) / 0.36)):
        x = add(x, jingle(m, 0, 1), at, m.u(0.5, 0.9))
        x = add(x, cloth(m, 0.14, 1, 900, 4200), at + 0.08, 0.25)
        at += m.u(0.26, 0.46)
    return x


def belt(m, d, k):
    """a belt goes from hand to hand: leather and one buckle"""
    return add(cloth(m, 0.26, 1, 350, 2600) * 0.7, jingle(m, 0, 1), 0.12, 0.6)


def helmet(m, d, k):
    """a helmet is set down on the pile"""
    t = m.t(0.5)
    return add(m.modes(t, LID, 0.055) * 0.8 + m.band(len(t), 400, 3000) * env(t, 0.001, 0.008) * 0.4, m.modes(m.t(0.3), LID, 0.035), m.u(0.07, 0.11), 0.35)


def bag(m, d, k):
    return add(thud(m, 0, 1, 62, 0.9) * 0.6, cloth(m, 0.30, 1, 250, 2200), 0, 0.7)


def lift(m, d, k):
    return add(cloth(m, 0.28, 1, 250, 2400), jingle(m, 0, 1), 0.10, 0.10)


def creak(m, d, k):
    """leather or rope under load: a row of tiny slips that climbs"""
    d = d or 0.9
    n = int(d * SR)
    p = np.cumsum(np.linspace(28, 75, n) * m.walk(n, 0.08, 0.7, 1.35)) / SR
    hits = np.diff(np.floor(p), prepend=0) > 0
    x = np.zeros(n)
    t = m.t(0.03)
    for i in np.flatnonzero(hits):
        g = (np.sin(2 * np.pi * m.u(420, 560) * t) + 0.6 * np.sin(2 * np.pi * m.u(1000, 1350) * t) + 0.3 * m.band(len(t), 1500, 4000)) * np.exp(-t / 0.006) * m.u(0.4, 1)
        j = min(n, i + len(t))
        x[i:j] += g[:j - i]
    return x * hump(n, 0.6, 0.6)


def rope_tight(m, d, k):
    """ninety-seven belts come out of the snow and go tight: brass ticking along the line, then leather groaning"""
    d = d or 1.4
    x = snow(m, 0.5, 1) * 0.45
    for _ in range(int(9 * d)):
        q = m.r.beta(1.2, 1.6)
        x = add(x, jingle(m, 0, 1), q * d * 0.7, 0.45 * (1 - 0.6 * q))
    return add(x, creak(m, d * 0.7, 1), d * 0.35, 0.9)


def rope_pull(m, d, k):
    """one pull of many hands: load, brass, boots biting"""
    d = d or 0.9
    x = creak(m, d * 0.7, 1) * 0.8
    for _ in range(4):
        x = add(x, jingle(m, 0, 1), m.u(0.05, d * 0.6), 0.25)
    return add(x, m.grains(0.3, 40, 800, 4500, 0.003), 0.08, 0.6)


def rope_snap(m, d, k):
    """the bullet cuts the belt: a dry crack, the end whips back over the ice, buckles rattle out"""
    t = m.t(0.10)
    x = m.band(len(t), 900, 9000) * np.exp(-t / 0.006) * 1.4 + m.band(len(t), 200, 1200) * np.exp(-t / 0.018) * 0.7
    n = int(0.62 * SR)
    w = np.zeros(n)
    for c, s in ((2600, 0.0), (1700, 0.25), (1000, 0.5)):
        w += m.band(n, c * 0.6, c * 1.5) * np.exp(-((np.arange(n) / n - 0.25 - s * 0.9) / 0.20) ** 2)
    x = add(x, w, 0.04, 0.65)
    for i in range(16):
        q = (i / 16) ** 1.3
        x = add(x, jingle(m, 0, 1), 0.10 + q * 0.95, 0.55 * (1 - q) + 0.06)
    return x


def steel_hit(m, d, k, long=0.55):
    """something heavy against the steel box"""
    t = m.t(1.6)
    n = len(t)
    return m.modes(t, STEEL, long, 0.45, 0.62) * 0.55 + m.band(n, 200, 3500) * env(t, 0.001, 0.010) * 0.7 + np.sin(2 * np.pi * 49 * t) * env(t, 0.003, 0.11) * 0.6


def steel_knock(m, d, k):
    """he throws his weight against the front from inside: dull, short"""
    return add(steel_hit(m, 0, 1, 0.22) * 0.8, coat(m, 0.25, 1), 0, 0.3)


def steel_tip(m, d, k):
    """the dumpster goes over: groan, a moment of nothing, the great blow, rocking"""
    n = int(0.8 * SR)
    t = np.arange(n) / SR
    g = np.zeros(n)
    for f in (143, 214, 371, 560):
        ph = 2 * np.pi * np.cumsum(f * (1 + 0.10 * t / 0.8) * m.walk(n, 0.12, 0.985, 1.015)) / SR
        g += np.sin(ph + 1.5 * np.sin(ph * 0.5)) * 143 / f
    x = g * hump(n, 1.4, 0.7) * m.walk(n, 0.03, 0.3, 1) * 0.28
    x = add(x, steel_hit(m, 0, 1, 0.85), 0.95, 1.5)
    x = add(x, snow(m, 0.5, 1), 0.97, 0.5)
    return add(add(x, steel_hit(m, 0, 1, 0.4), 1.33, 0.45), steel_hit(m, 0, 1, 0.3), 1.58, 0.2)


def sung(m, n, body_, v):
    """noise that makes the steel sing: the faster, the brighter"""
    k = int(2 ** np.ceil(np.log2(n)))
    f = np.fft.rfftfreq(k, 1 / SR)
    s = np.fft.rfft(m.r.standard_normal(k))
    low = np.fft.irfft(s * sum((STEEL[0] / b) ** 0.35 / (1 + ((f - b) / (b * 0.035 + 2)) ** 2) for b in STEEL), k)[:n]
    low /= np.sqrt(np.mean(low ** 2)) + 1e-9
    hiss = m.band(n, 900, 6000)
    return low * v ** 0.8 * body_ + hiss * v ** 1.8 * 0.50


def steel_slide(m, d, k, inside=0.0, speed=None):
    """the boat over the ice: it starts, runs, loses its speed, a last tick when it stands"""
    d = d or 3.0
    t = m.t(d)
    n = len(t)
    v = speed(t / d) if speed else np.minimum(1, t / 0.5) * np.maximum(0, 1 - t / d) ** 0.75
    bump = m.walk(n, 0.05, 0.6, 1.2) * m.walk(n, 0.31, 0.75, 1.1)
    x = sung(m, n, 0.85 + 0.5 * inside, v) * bump
    if inside:
        x = x * (1 - 0.35 * inside) + m.band(n, 40, 160) * v * 0.5 * inside
    at = 0.25
    while at < d * 0.92:                     # seams of the ice
        s = float(np.interp(at / d, t / d, v))
        x = add(x, steel_hit(m, 0, 1, 0.12), at, 0.16 * s)[:max(n, 1)]
        at += m.u(0.22, 0.5) / max(0.25, s)
    return add(x, steel_hit(m, 0, 1, 0.10), max(0, d - 0.06), 0.10)


def steel_slide_in(m, d, k):
    return steel_slide(m, d, k, 1.0)


def steel_push(m, d, k):
    """men run and push: steel grinding in jerks that come faster"""
    d = d or 2.0
    return steel_slide(m, d, k, 0, lambda q: np.minimum(1, 0.15 + q * 0.95) * (0.75 + 0.25 * np.sin(2 * np.pi * (1.3 * q * d + 0.6 * d * q * q))))


def steel_kerb(m, d, k):
    """the boat runs into the far kerb in a cloud of snow"""
    return add(add(steel_hit(m, 0, 1, 0.5) * 1.2, snow(m, 0.9, 1), 0, 0.9), steel_hit(m, 0, 1, 0.2), 0.22, 0.3)


def orange(m, d, k):
    """a small round thing rolls over ice and loses its speed"""
    d = d or 3.0
    t = m.t(d)
    n = len(t)
    v = np.maximum(0.05, 1 - 0.95 * t / d)
    turns = np.cumsum(5.0 * v) / SR
    x = (m.band(n, 220, 1300) * 0.7 + m.band(n, 1500, 4200) * 0.22) * v ** 1.3 * (0.6 + 0.4 * np.cos(2 * np.pi * turns) ** 3)
    return x * np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.3)


def put_small(m, d, k):
    return thud(m, 0, 1, 150, 0.5) * 0.5


def drop(m, d, k):
    """a drop of water on steel"""
    t = m.t(0.18)
    return np.sin(2 * np.pi * (1150 * t + 1.1 * (1 - np.exp(-60 * t)) + 3500 * t * t)) * env(t, 0.001, 0.022) + m.band(len(t), 2500, 9000) * env(t, 0.0003, 0.002) * 0.5


def radio_key(m, d, k):
    """the button: click, the air opens"""
    x = bolt_one(m, 0, 0.9, 1400, 6000)
    n = int(0.30 * SR)
    return add(x, m.band(n, 700, 3100, 8) * np.minimum(1, np.arange(n) / 400) * np.exp(-np.arange(n) / SR / 0.16), 0.03, 0.40)


def radio_off(m, d, k):
    n = int(0.10 * SR)
    return add(m.band(n, 700, 3100, 8) * np.exp(-np.arange(n) / SR / 0.03) * 0.5, bolt_one(m, 0, 0.7, 1400, 6000), 0.05)


def radio_air(m, d, k):
    """an open channel nobody speaks on"""
    d = d or 2.0
    n = int(d * SR)
    return m.band(n, 600, 3000, 8) * m.walk(n, 0.4, 0.6, 1.0) * np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / 2400)


def cup(m, d, k):
    t = m.t(0.35)
    return m.modes(t, [1450, 2680, 4100], 0.045) * 0.7 + np.sin(2 * np.pi * 180 * t) * env(t, 0.001, 0.02) * 0.6


def rub(m, d, k):
    """a wooden stock against a cheek, a sleeve on the sill"""
    return cloth(m, d or 0.25, 1, 280, 1900)


def rush(m, d, k):
    """the camera itself flies through the cold air"""
    n = int((d or 1.6) * SR)
    return m.band(n, 220, 1500) * hump(n, 2, 0.5) + m.band(n, 1600, 5000) * hump(n, 3, 0.5) * 0.25


def low(m, d, k):
    """one low note that grows and stops dead: at most two or three times in a film"""
    d = d or 4.0
    t = m.t(d)
    return (np.sin(2 * np.pi * 41.2 * t) + 0.5 * np.sin(2 * np.pi * 61.9 * t + 0.4 * np.sin(2 * np.pi * 0.7 * t)) + 0.20 * np.sin(2 * np.pi * 123.6 * t)) * np.minimum(1, t / (d * 0.85)) ** 2 * np.minimum(1, (d - t) / 0.05) * 1.1


# name: (how, decibels against the voice at strength 1, how much the walls answer 0 to 1)
MAKE = dict(crack=(crack, 4, 1.0), crack_far=(crack_far, 3, 1.0), hit=(hit, -6, .25), body=(body, -8, .3), body_soft=(body_soft, -13, .25), thud=(thud, -10, .3), slide=(slide, -22, .15), step=(step, -19, .25),
            step_slow=(step_slow, -19, .25), step_board=(step_board, -20, .3), snow=(snow, -22, .1), crawl=(crawl, -21, .15), cloth=(cloth, -27, .05), coat=(coat, -25, .05), pat=(pat, -23, .05), gasp=(gasp, -17, .15),
            breath=(breath, -25, .05), breath_in=(breath_in, -25, .05), shiver=(shiver, -25, .05), blow=(blow, -24, .05), bolt=(bolt, -15, .35), brass=(brass, -25, .3), jingle=(jingle, -24, .1), buckle=(buckle, -18, .15),
            buckle_miss=(buckle_miss, -22, .1), belt=(belt, -22, .1), helmet=(helmet, -19, .25), bag=(bag, -19, .15), lift=(lift, -22, .05), creak=(creak, -20, .1), rope_tight=(rope_tight, -14, .25), rope_pull=(rope_pull, -15, .25),
            rope_snap=(rope_snap, -6, .6), steel_hit=(steel_hit, -9, .5), steel_knock=(steel_knock, -11, .3), steel_tip=(steel_tip, -7, .6), steel_slide=(steel_slide, -16, .3), steel_slide_in=(steel_slide_in, -14, .2),
            steel_push=(steel_push, -14, .35), steel_kerb=(steel_kerb, -8, .5), orange=(orange, -22, .1), put_small=(put_small, -21, .1), drop=(drop, -21, .25), radio_key=(radio_key, -18, .1), radio_off=(radio_off, -20, .1),
            radio_air=(radio_air, -33, 0), cup=(cup, -21, .3), rub=(rub, -27, .1), rush=(rush, -24, 0), low=(low, -15, 0))

# ---------- what each deed sounds like. A deed that is not here makes no sound of its own; `more` in the paper's sound list adds to it
E = lambda s: {'each': s}
L = {'long': 1}
SOUNDS = {
    # the sample's deeds
    'run': [(0, 'step', 1, E(.34)), (.1, 'coat', .7, E(.68))], 'fall_shot': [(0, 'hit', 1), (.44, 'body', 1), (.60, 'slide', .8)], 'sit_up': [(.05, 'cloth', .9), (.10, 'gasp', 1)], 'touch_chest': [(.25, 'pat', .8)], 'look_hand': [(.05, 'cloth', .4)],
    'scramble': [(0, 'cloth', .8), (.2, 'snow', .8)], 'duck': [(0, 'coat', .8)], 'peer': [(0, 'coat', .6)], 'settle': [(.05, 'cloth', .5)], 'blow_hands': [(.5, 'blow', .9)], 'grab': [(.1, 'cloth', .7), (.4, 'lift', 1)], 'raise_head': [(0, 'cloth', .4)],
    'wave_stop': [(.05, 'coat', .6), (.4, 'breath', .9), (.62, 'cloth', .6)], 'sink': [(0, 'cloth', .5)], 'sit_forward': [(0, 'coat', .8), (.05, 'breath_in', .7)], 'drop_back': [(.3, 'body_soft', .9), (.38, 'breath', .7)],
    'grip_leg': [(.30, 'cloth', 1), (.8, 'breath', .9), (1.25, 'cloth', 1)], 'fire': [(0, 'crack', 1)], 'work_bolt': [(.09, 'bolt', 1), (.95, 'brass', .9), (.80, 'rub', .6)], 'call': [(.1, 'breath', .8)],
    # bodies (lists.json, moves1)
    'walk': [(.05, 'step', .7, E(.52))], 'walk_open_hands': [(.1, 'step_slow', .9, E(.95))], 'stand_up': [(0, 'coat', .9), (.20, 'snow', .6)], 'arms_hang': [(.1, 'cloth', .5), (.35, 'breath', .6)], 'kneel_down': [(.05, 'coat', .8), (.45, 'body_soft', .4)],
    'sit_on_kerb': [(.1, 'coat', .8), (.75, 'body_soft', .6), (.95, 'breath', .7)], 'legs_fail': [(.05, 'coat', .8), (.45, 'body_soft', .6), (.6, 'shiver', .8)], 'crawl': [(0, 'crawl', 1, L)], 'fall_standing': [(0, 'hit', 1), (.50, 'body', 1), (.68, 'snow', .5)],
    # the steel box that becomes a boat: push_boat = him (or six) at it; the thing's own deeds begin with boat.
    'push_boat': [(0, 'steel_push', 1, L), (0, 'step', .9, E(.34))], 'tip_over': [(0, 'steel_tip', 1)], 'climb_in': [(0, 'coat', .8), (.35, 'steel_knock', .5), (.8, 'coat', .6)], 'climb_out': [(0, 'coat', .8), (.3, 'steel_knock', .45), (.9, 'step', .7)],
    'throw_weight': [(0, 'breath_in', .6), (.30, 'steel_knock', 1)], 'boat.slide': [(0, 'steel_slide', 1, L)], 'boat.slide_back': [(0, 'steel_slide', .9, L)], 'boat.tip': [], 'boat.shake': [(.05, 'steel_hit', .30), (.3, 'creak', .3)], 'boat.stop': [(0, 'snow', .7), (.02, 'steel_hit', .22)], 'boat.arrive': [(0, 'steel_kerb', 1)],
    # hands and things (moves2)
    'close_buckle': [(0, 'cloth', .5), (.7, 'buckle', 1.5)], 'take_off': [(.1, 'buckle', .7), (.55, 'belt', .8)], 'hand_over': [(.35, 'belt', .8)], 'receive': [(.35, 'cloth', .5)], 'fumble_buckle': [(.1, 'buckle_miss', 1, L), (.2, 'shiver', .6)], 'help_buckle': [(.75, 'buckle', 1)], 'hold_sleeve': [(.2, 'cloth', .8)],
    'tie_belts': [(.15, 'belt', .8), (.7, 'creak', .5, {'for': .5}), (1.05, 'buckle', .7)], 'pull_rope': [(.1, 'rope_pull', 1, E(1.0)), (.25, 'step', .6, E(1.0))], 'fall_back': [(.05, 'coat', .6), (.45, 'body', .8)], 'shield': [(.05, 'coat', .9), (.50, 'body_soft', .7)],
    'pulled_in': [], 'shielded': [], 'pull_in': [(.1, 'coat', .9), (.4, 'snow', .9), (.9, 'steel_knock', .4)], 'load': [(.05, 'bolt', 1), (.80, 'brass', .8)], 'eye_off': [(.05, 'rub', .6), (.25, 'breath', .5)], 'eye_on': [(.1, 'rub', .7)], 'press_radio': [(.35, 'radio_key', 1)], 'set_down': [(.45, 'put_small', .8)], 'give_push': [(.30, 'cloth', .5)],
    'laugh': [(0, 'breath', .6), (.28, 'breath', .5), (.52, 'breath', .35)], 'point': [(.05, 'cloth', .5)], 'talk': [],
    'orange.roll': [(0, 'orange', 1, L)], 'orange.roll_back': [(0, 'orange', .9, L)], 'rope.lift': [(0, 'rope_tight', 1, L)], 'rope.tighten': [(0, 'creak', 1, L)], 'rope.cut': [(0, 'rope_snap', 1)], 'rope.pulled': [(0, 'rope_pull', .6, E(1.0))], 'water_drop.hang': [], 'water_drop.fall': [(.30, 'drop', 1)], 'smoke.drift': [],
    # only for the writer's `sound` line: what no body does
    'helmet_down': [(0, 'helmet', 1)], 'bag_down': [(0, 'bag', 1)], 'cup_down': [(0, 'cup', .8)], 'radio_open': [(0, 'radio_air', 1, L)], 'radio_off': [(0, 'radio_off', 1)], 'rush': [(0, 'rush', 1, L)], 'low_note': [(0, 'low', 1, L)]}
# other builders' names for the same deed
SAME = {}

# ---------- the newer sounds and the rooms of other places: sounds_more.py beside this file (SOUNDS and BEDS, each name -> function(seconds, strength, seed) -> mono 48 kHz)
def _more_file():
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sounds_more.py')
    if not os.path.isfile(f):
        return None
    spec = importlib.util.spec_from_file_location('kit3d_sounds_more', f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MORE = _more_file()
AIR_OF = {'crowd': 'stadium', 'traffic': 'city'}      # a bed by another name; rain and fire have no room of their own there: their sound is the room


def _made_by(f):
    return lambda m, d, k: np.asarray(f(d or 2.5, min(1.0, k), int(m.r.integers(1 << 30))), np.float64)


for _n, _f in (getattr(MORE, 'SOUNDS', None) or {}).items():      # loudness and echo of each; one not named here is a middling one
    _big, _wet = {'rain': (-24, .1), 'sea': (-24, .1), 'water_splash': (-16, .25), 'fire': (-22, .1), 'crowd_murmur': (-24, .15), 'crowd_roar': (-12, .3), 'glass_breaking': (-10, .35), 'door': (-16, .3),
                  'engine': (-18, .15), 'thunder': (-8, .5), 'dog': (-14, .35), 'horse': (-15, .3), 'bird': (-22, .3), 'desert_wind': (-24, .05), 'machine_hall': (-22, .3), 'heartbeat': (-18, 0)}.get(_n, (-18, .2))
    MAKE.setdefault(_n, (_made_by(_f), _big, _wet))


def air_of(name):
    """the function of sounds_more.py that plays as this place's room, or None"""
    name = AIR_OF.get(name, name)
    return (getattr(MORE, 'BEDS', None) or {}).get(name) or (getattr(MORE, 'SOUNDS', None) or {}).get(name)


# ---------- places: wind = decibels under the voice, tone = (lowest, highest pitch), wall = how the place answers
PLACES = {
    'street': dict(wind=-27, tone=(160, 950), whistle=-43, wall='street'), 'behind_kerb': dict(wind=-31, tone=(140, 700), whistle=-50, wall='street'), 'window': dict(wind=-36, tone=(70, 330), whistle=-60, wall='room'),
    'scope': dict(wind=-42, tone=(60, 240), whistle=-70, wall='room'), 'boat': dict(wind=-36, tone=(80, 380), whistle=-52, wall='steel'), 'silence': dict(wind=-52, tone=(80, 400), whistle=-80, wall='street')}
# other places: `air` = the room of sounds_more.py that plays there, at `wind` decibels; while it is not there only a very soft air, never the street
for _n, _db, _wall in (('room', -44, 'room'), ('hall', -38, 'room'), ('kitchen', -38, 'room'), ('forest', -32, 'street'), ('sea', -28, 'street'), ('city', -30, 'street'), ('traffic', -30, 'street'), ('desert', -32, 'street'),
                       ('cave', -38, 'room'), ('ship', -34, 'steel'), ('stadium', -27, 'street'), ('crowd', -28, 'street'), ('rain', -28, 'street'), ('fire', -30, 'room')):
    PLACES[_n] = dict(wind=-54, tone=(80, 320), whistle=-90, wall=_wall, air=_n, air_db=_db)
WALLS = {'street': ([(.13, .22, 1400, -.7), (.24, .17, 1100, .7), (.41, .13, 850, -.4), (.63, .09, 650, .5), (.95, .05, 480, 0)], .55, .05), 'room': ([(.011, .30, 3500, -.5), (.019, .24, 3000, .5), (.033, .16, 2400, -.2)], .14, .16),
         'steel': ([(.006, .40, 3000, -.3), (.012, .32, 2600, .3), (.021, .25, 2000, 0)], .30, .18)}
_IR = {}


def wall(name):
    """the answer of a place, as a short sound of its own (left and right)"""
    if name not in _IR:
        m = Maker(77)
        hits, d, g = WALLS[name]
        n = int((d * 3 + hits[-1][0] + .12) * SR)
        ir = np.zeros((n, 2))
        for s in (0, 1):
            t = np.arange(n) / SR
            ir[:, s] += m.band(n, 120, 2600 if name != 'street' else 1200) * np.exp(-t / d) * np.minimum(1, t / .03) * g * .05
            for at, a, hi, pan in hits:
                k = int((at + .004 * s) * SR)
                q = m.band(int(.05 * SR), 110, hi) * np.exp(-np.arange(int(.05 * SR)) / SR / .012)
                ir[k:k + len(q), s] += q / np.sqrt(np.sum(q ** 2)) * a * (1 + pan * (1 if s else -1)) * .7
        _IR[name] = ir
    return _IR[name]


def conv(x, ir):
    n = len(x) + len(ir)
    k = int(2 ** np.ceil(np.log2(n)))
    return np.fft.irfft(np.fft.rfft(x, k)[:, None] * np.fft.rfft(ir, k, axis=0), k, axis=0)[:n]


def far_away(x, dist):
    """further off: softer and duller"""
    if dist <= 3:
        return x
    k = int(2 ** np.ceil(np.log2(len(x))))
    f = np.fft.rfftfreq(k, 1 / SR)
    return np.fft.irfft(np.fft.rfft(x, k) / (1 + (f / (16000 / (1 + dist / 12))) ** 2), k)[:len(x)]


def expand(cues):
    """deeds with their seconds -> single sounds with their seconds. A cue: {t, deed or sound, len, place, pan, dist, strength, more:[...]}"""
    out, dumb = [], set()
    fired = [c['t'] for c in cues if SAME.get(c.get('deed'), c.get('deed')) == 'fire']
    for c in cues:
        rows = list(c.get('more') or [])
        if c.get('deed') in ('fall_shot', 'fall_standing') and not any(c['t'] - .6 <= f <= c['t'] + .15 for f in fired):
            rows.append((0, 'crack', 1))                       # who is hit by a shot: it is heard, whether or not anybody is seen firing
        if c.get('sound'):
            rows.append((0, c['sound'], 1, {'for': c['len']} if c.get('len') else {}))
        d = c.get('deed')
        if d:
            d = SAME.get(d, d)
            if d in SOUNDS:
                rows += SOUNDS[d]
            elif c.get('own'):                                 # a deed that was ordered as data says itself what is heard
                rows += [(float(a), {'steel': 'steel_hit', 'knee': 'body_soft', 'strain': 'gasp'}.get(n, n), 1) for n, a in c['own'] if isinstance(a, (int, float))]
            elif not c.get('sound'):
                dumb.add(d)
        ln = c.get('len') or 0
        for r in rows:
            at, name, k, more = (list(r) + [{}])[:4] if len(r) > 2 else (r[0], r[1], 1, {})
            k *= c.get('strength', 1)
            base = dict(name=name, k=k, floor=c.get('floor'), place=c.get('place', 'street'), pan=c.get('pan', 0), dist=c.get('dist', 3))
            if 'each' in more:
                e, q = more['each'] * c.get('pace', 1), at
                while q < max(ln - .05, at + .01):
                    out.append(dict(base, t=c['t'] + q))
                    q += e
            elif at <= max(ln, .1) + .35:
                out.append(dict(base, t=c['t'] + at, d=ln - at if 'long' in more else more.get('for')))
    return sorted(out, key=lambda x: x['t']), sorted(dumb)


def bed(out, stretches, seconds, seed):
    """the wind, one long breath through the whole film; at a cut to another place its strength and colour change at once, as they would for an ear.
    Made with a sixth of the points (it is low), then brought to full length: quick enough for a long film"""
    by = 6
    sr, M0 = SR // by, len(out) // by + 2
    rest = []
    for s in stretches:                                        # a place with a room of its own: that is laid, and no wind
        p = PLACES[s['place']]
        f = air_of(p['air']) if p.get('air') else None
        if not f:
            rest.append(s)
            continue
        a, b = int(s['a'] * SR), min(len(out), int(s['b'] * SR))
        if b - a < SR // 20:
            continue
        x = np.asarray(f((b - a) / SR, 1.0, seed + a % 100003), np.float64)
        x = np.resize(x, b - a) * db(p['air_db']) / max(1e-9, float(np.sqrt(np.mean(x ** 2))))
        e = min(SR // 50, (b - a) // 2)
        x[:e] *= np.linspace(0, 1, e)
        x[-e:] *= np.linspace(1, 0, e)
        out[a:b] += x.astype(F4)[:, None]
    stretches = rest
    tones = sorted({PLACES[s['place']]['tone'] for s in stretches})
    block = 30 * sr
    for i0 in range(0, M0, block):
        i1 = min(M0, i0 + block)
        n = i1 - i0
        j = np.arange(i0, i1) / sr
        sum_ = np.zeros((n, 2))
        slow = .72 + .22 * np.sin(j * .9 + 1.3 * np.sin(j * .31)) + .14 * np.sin(j * 2.3 + 2 * np.sin(j * .17))
        for ti, tone in enumerate(tones):
            for part in (0, 1):                                # body and whistle
                g = np.zeros(n)
                for s in stretches:
                    p = PLACES[s['place']]
                    a, b = max(i0, int(s['a'] * sr)), min(i1, int(s['b'] * sr))
                    if p['tone'] == tone and b > a:
                        g[a - i0:b - i0] = db(p['whistle' if part else 'wind'] + s.get('wind', 0))
                if not g.any():
                    continue
                e = sr // 50                                   # 20 thousandths of a second soft at each cut
                c = np.cumsum(np.concatenate([np.full(e, g[0]), g, np.full(e, g[-1])]))
                g = (c[e:] - c[:-e])[e // 2:][:n] / e
                m = Maker(seed + i0 // block * 31 + part * 7 + ti * 101)
                lo, hi = tone if not part else (tone[1] * .95, tone[1] * 1.5)
                parts = 5 if not part else 3                   # no even hiss: each pitch swells in its own time, so the gust climbs and sinks
                edge = np.geomspace(lo, hi, parts + 1)
                x = np.zeros((n, 2))
                for q in range(parts):
                    u, z = q * 1.7 + part * 5, .21 + .067 * q
                    swell = .55 + .45 * np.sin(2 * np.pi * z * .55 * j + u + 1.6 * np.sin(2 * np.pi * .061 * j + u * 2.1)) * np.sin(2 * np.pi * .037 * (q + 1) * j + u * 3) if not part else np.maximum(0, np.sin(2 * np.pi * .085 * j + 1.4 * np.sin(.23 * j + seed) - q * .9)) ** 2
                    f, l, r = (m.low(n, edge[q], edge[q + 1], sr, 6 if not part else 12) for _ in range(3))
                    x += np.stack([f * .75 + l * .5, f * .75 + r * .5], 1) * (swell * (edge[0] / edge[q]) ** .35)[:, None] * .75
                sum_ += x * (g * slow)[:, None]
        if i0:                                                 # blocks meet without a click
            k = sr // 10
            w = np.linspace(0, 1, k)[:, None]
            sum_[:k] = sum_[:k] * np.sqrt(w) + tail[:k] * np.sqrt(1 - w)
        tail = sum_[::-1][:sr // 10].copy()
        o0, o1 = i0 * by, min(len(out), i1 * by)
        at = np.arange(o0, o1) / by - i0
        for s in (0, 1):
            out[o0:o1, s] += np.interp(at, np.arange(n), sum_[:, s]).astype(F4)


def film(cues, stretches, seconds, seed=5):
    """(wind and air, deeds, list, unknown names): everything but the voice, set for a voice of loudness 1 (lay() brings it to the real voice)"""
    N = int(seconds * SR)
    out = np.zeros((N, 2), F4)
    air_ = np.zeros((N, 2), F4)
    bed(air_, stretches, seconds, seed)
    one, dumb = expand(cues)
    where = lambda t: next((s['place'] for s in stretches if s['a'] <= t < s['b']), None)
    log = []
    for i, c in enumerate(one):
        name = c['name']
        if name == 'crack' and (where(c['t']) or c['place']) not in ('window', 'scope'):
            name = 'crack_far'                                 # the ear is where the camera is
        if name == 'steel_slide' and where(c['t']) == 'boat':
            name = 'steel_slide_in'
        if name == 'step' and (c['place'] in ('window', 'scope') or (c.get('floor') or 'snow') != 'snow'):
            name = 'step_board'
        if name not in MAKE:
            dumb.append('sound ' + name)
            continue
        how, big, wet = MAKE[name]
        m = Maker(seed * 1000 + i)
        x = how(m, c.get('d'), c['k'])
        x = far_away(x / max(1e-6, level(heard(np.pad(x, (480, 2400)))).max(), .6 * level(np.pad(x, (480, 2400))).max()), c['dist'])
        g = db(big + m.u(-1.2, 1.2)) * c['k'] * min(1, (3 / max(1.5, c['dist'])) ** .55) * (1.12 if c['dist'] < 1.5 else 1)
        if name.startswith('crack'):
            g = db(big + m.u(-.8, .8)) * c['k']
        p = float(np.clip(c['pan'], -.8, .8))
        y = np.stack([x * np.sqrt((1 - p) / 2) * 1.414, x * np.sqrt((1 + p) / 2) * 1.414], 1)
        if wet:
            a = conv(x, wall(PLACES.get(where(c['t']) or c['place'], PLACES['room'])['wall'])) * wet * .8
            a[:len(y)] += y
            y = a
        j = int(c['t'] * SR)
        if j < 0:
            y, j = y[-j:], 0
        y = y[:max(0, N - j)]
        k = min(len(y), 96)
        if k:
            y[-k:] *= np.linspace(1, 0, k)[:, None]
        out[j:j + len(y)] += (y * g).astype(F4)
        log.append((round(c['t'], 2), name, round(g, 4)))
    for s in stretches:
        if s.get('via') in ('radio', 'phone'):             # the line stays open and hisses, with a click at each end; lay() shapes the voice
            log.append((round(s['a'], 2), 'via', round(s['b'], 2)))
            for j, x in ((s['a'], radio_key(Maker(seed + int(s['a'] * 100)), None, 1)), (s['b'], radio_off(Maker(seed + int(s['b'] * 100)), None, 1)), (s['a'], radio_air(Maker(seed + 5 + int(s['a'] * 100)), s['b'] - s['a'], 1))):
                i = max(0, int(j * SR))
                x = x[:max(0, N - i)] / max(1e-6, float(np.abs(x).max()))
                out[i:i + len(x)] += (x * db(-30 if len(x) > SR else -20)).astype(F4)[:, None]
    return air_, out, log, sorted(set(dumb))


# ---------- the voice and the rest
def heard(x):
    """what the ear hears most: the deepest rumble and the very top count less (a simple form of the loudness norm's curve)"""
    x = x if x.ndim == 1 else x.mean(1)
    out = np.zeros(len(x), F4)
    B, O = 1 << 20, 1 << 14
    for i in range(0, len(x), B):
        a = max(0, i - O)
        q = x[a:i + B + O]
        k = int(2 ** np.ceil(np.log2(len(q) + 1)))
        f = np.fft.rfftfreq(k, 1 / SR)
        h = (f / 90) ** 2 / (1 + (f / 90) ** 2) * (1 + .58 * (f / 1700) ** 2 / (1 + (f / 1700) ** 2))
        y = np.fft.irfft(np.fft.rfft(q, k) * h, k)[:len(q)]
        out[i:i + B] = y[i - a:i - a + B]
    return out


H = 480                                                       # one measuring step: a hundredth of a second


def level(x, win=.05):
    """loudness in each hundredth of a second, looked at over win seconds"""
    n = len(x) // H
    e = np.mean(x[:n * H].reshape(n, H).astype(float) ** 2, 1)
    w = max(1, int(win * 100))
    c = np.cumsum(np.concatenate([[0], np.pad(e, (w // 2, w - w // 2), mode='edge')]))
    return np.sqrt(np.maximum(0, (c[w:] - c[:-w])[:n] / w))


def spread(x, back, on, how=np.max):
    """the largest (or smallest) value from `back` steps before to `on` steps after"""
    p = np.pad(x, (back, on), mode='edge')
    return how(np.lib.stride_tricks.sliding_window_view(p, back + on + 1), 1)


def talking(voice):
    """(loudness of the voice while it speaks, for each hundredth: speaks or not, its loudness there held over the small holes between syllables)"""
    v = level(heard(voice))
    top = np.percentile(v, 90)
    on = v > top * .09
    loud = float(np.sqrt(np.mean(v[on] ** 2))) if on.any() else .1
    return loud, spread(on.astype(float), 8, 12) > 0, np.maximum(spread(v, 14, 14), loud * .30)


def ease(need, back=5, on=3, up=.07):
    """down in time, up slowly"""
    g = spread(need, back, on, np.min)
    y, q = np.empty_like(g), 1.0
    for i, a in enumerate(g):
        q = a if a < q else q + (a - q) * up
        y[i] = q
    g = np.convolve(np.pad(y, 2, mode='edge'), np.ones(5) / 5, 'valid')
    return np.minimum(g, spread(need, 1, 1, np.min) * 1.06)


def turned(x, g):
    return x * np.interp(np.arange(len(x)), (np.arange(len(g)) + .5) * H, g).astype(F4)[:, None]


def through_a_phone(x):
    """the voice as one small loudspeaker gives it: only the middle, a little driven, as loud as it was"""
    k = int(2 ** np.ceil(np.log2(len(x) + 4800)))
    f = np.fft.rfftfreq(k, 1 / SR)
    h = (f / 380) ** 8 / (1 + (f / 380) ** 8) / (1 + (f / 3000) ** 10)
    y = np.fft.irfft(np.fft.rfft(x, k) * h, k)[:len(x)]
    top = max(1e-6, float(np.abs(y).max()))
    y = np.tanh(y / top * 1.8) * top
    return y * min(2.0, float(np.sqrt(np.mean(x ** 2) / max(1e-12, np.mean(y ** 2)))))


def lay(voice, wind, deeds, under=UNDER, log=()):
    """voice + the rest under it. The place sounds all the time at BED under the voice; the deeds are pressed down by a word, a shot is not: there the voice
    gives way. `log` is film()'s list. Returns the mix and what was measured"""
    N = len(deeds)
    if voice.ndim == 1:
        voice = voice[:, None]
    if voice.shape[1] == 1:
        voice = np.repeat(voice, 2, 1)
    voice = voice[:N]
    if len(voice) < N:
        voice = np.vstack([voice, np.zeros((N - len(voice), 2), F4)])
    loud, on, v = talking(voice)
    voice = voice.copy()
    for a, name, b in log:
        if name == 'via':
            i, j = max(0, int(a * SR)), min(N, int(b * SR))
            if j - i > SR // 10:
                fade = np.minimum(1, np.minimum(np.arange(j - i), j - i - np.arange(j - i)) / 480)
                for k in (0, 1):
                    voice[i:j, k] += ((through_a_phone(voice[i:j, k].astype(float)) - voice[i:j, k]) * fade).astype(F4)
    shots = [t for t, name, _g in log if str(name).startswith('crack')]
    way, free = np.ones(len(on)), np.zeros(len(on))        # for each hundredth: how much of the voice is left; where a shot must not be pressed down
    for t in shots:
        i = int(t * 100)
        way[max(0, i):max(0, i + int(HOLD * 100))] = db(GIVE)
        free[max(0, i - 4):max(0, i + 35)] = 1
    if shots:
        way = np.convolve(np.pad(way, 2, mode='edge'), np.ones(5) / 5, 'valid')
        free = np.convolve(np.pad(free, 2, mode='edge'), np.ones(5) / 5, 'valid')
        voice = turned(voice, way).astype(F4)
    w, s = wind * loud, deeds * loud
    w = turned(w, np.clip(loud * db(BED) / np.maximum(level(heard(w), 4.0), 1e-9), db(-12), db(36)))
    kept = s.copy()
    cap = np.where(on, v * db(-under - .7), loud * db(GAP + 3))
    w = turned(w, ease(np.minimum(1, cap * .8 / np.maximum(level(heard(w)), 1e-7)), 30, 30, .02))
    for turn in range(5):
        need = np.minimum(1, cap / np.maximum(level(heard(s + w)), 1e-7))
        if (need > .995).all():
            break
        s = turned(s, ease(need))
    if shots:
        s += turned(kept - s, free)                        # the shot at its own loudness
    s = s + w
    room = np.clip(.97 - np.abs(voice), .05, 1)
    q = s / room
    s = np.where(np.abs(q) > .7, np.sign(q) * (.7 + .27 * np.tanh((np.abs(q) - .7) / .27)), q) * room
    e = min(N, int(.12 * SR))
    s[-e:] *= np.linspace(1, 0, e)[:, None]
    l = level(heard(s))
    dist = 20 * np.log10(np.maximum(v, 1e-7) / np.maximum(l, 1e-7))[on & (free[:len(on)] < .01)]
    mix = (voice + s).astype(F4)
    gap = l[~on]
    return mix, dict(voice_loudness=round(loud, 4), speaks=round(float(on.mean()), 3), closest_under_voice_db=round(float(dist.min()), 1) if len(dist) else None, usual_under_voice_db=round(float(np.median(dist)), 1) if len(dist) else None,
                     loudest_in_pauses_db=round(float(20 * np.log10(gap.max() / loud)), 1) if len(gap) else None, usual_in_pauses_db=round(float(20 * np.log10(np.median(gap) / loud + 1e-9)), 1) if len(gap) else None, highest_point=round(float(np.abs(mix).max()), 3))


def covered(voice, log, need=('crack', 'crack_far', 'rope_snap', 'steel_tip', 'steel_kerb')):
    """the great sounds that fall on a word and are therefore pressed down, each with the nearest pause: for the writer of the film to move the deed"""
    _, on, _ = talking(voice)
    free = [i for i in range(len(on)) if not on[i:i + 18].any()]
    out = []
    for t, n, _ in log:
        i = int(t * 100)
        if n in need and i < len(on) and on[i:i + 10].any():
            j = min(free, key=lambda k: abs(k - i), default=None)
            out.append((t, n, None if j is None else round(j / 100, 2)))
    return out
