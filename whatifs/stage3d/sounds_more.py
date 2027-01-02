# stage3d/sounds_more.py
"""Mono effects and beds made from noise and sines. No samples or files.

SOUNDS[name](seconds, strength, seed) and BEDS[name](seconds, strength, seed)
return int(seconds * 48000) float32 samples. Strength runs from 0 to 1.
"""
import numpy as np

SR = 48000
TAU = 2 * np.pi


def _time(seconds):
    return np.arange(int(seconds * SR)) / SR


def _phase(hz):
    return (TAU / SR) * np.cumsum(hz)


def _env(t, attack, decay):
    return -np.expm1(-t / attack) * np.exp(-t / decay)


def _rms(x):
    return np.sqrt(np.mean(x * x))


def _add(x, y, at, gain=1.0):
    i = int(at * SR)
    n = min(len(y), len(x) - i)
    if n > 0:
        x[i:i + n] += gain * y[:n]


class Maker:
    def __init__(self, n, seed):
        self.r = np.random.default_rng(seed)
        self.u = self.r.uniform
        self.n = n
        self.d = n / SR

    def band(self, lo, hi, n=None):
        """Noise with soft edges and unit RMS. Make low bands at a lower rate."""
        n = self.n if n is None else n
        step = max(1, int(SR / (8 * hi)))
        count = n if step == 1 else n // step + 2
        size = 1 << (max(count, 256) - 1).bit_length()
        f = np.fft.rfftfreq(size, step / SR)
        s = self.r.standard_normal(len(f)) + 1j * self.r.standard_normal(len(f))
        s *= f**4 / (lo**4 + f**4) / (1 + (f / hi)**4)
        x = np.fft.irfft(s, size)[:count]
        if step > 1:
            x = np.interp(np.arange(n), np.arange(count) * step, x)
        return x / max(_rms(x), 1e-12)

    def walk(self, each, lo, hi, n=None):
        """Wander smoothly from one random aim to the next."""
        n = self.n if n is None else n
        p = np.arange(n) / (each * SR)
        i = p.astype(int)
        w = p - i
        w = w * w * (3 - 2 * w)
        a = self.u(lo, hi, i[-1] + 2)
        return a[i] + (a[i + 1] - a[i]) * w

    def modes(self, t, pitches, decay):
        """A struck object. Its high partials die first."""
        x = np.zeros(len(t))
        for f in pitches:
            ratio = f / pitches[0]
            wave = np.sin(TAU * f * self.u(.985, 1.015) * t + self.u(0, TAU))
            x += wave * np.exp(-t * np.sqrt(ratio) / decay) / np.sqrt(ratio)
        return x

    def grains(self, x, rate, lo, hi, decay, gain):
        for _ in range(self.r.poisson(rate * self.d)):
            t = _time(6 * decay * self.u(.6, 1.5))
            f = self.u(lo, hi)
            g = self.band(.65 * f, 1.6 * f, len(t)) * _env(t, .0002, t[-1] / 6)
            _add(x, g, self.u(0, self.d), gain * self.u(.15, 1)**2)


def _level(x):
    """Balance bass and treble with the ear curve from sounds.py."""
    # A longer silent tail should not turn up a single impact.
    y = x[:2 * SR]
    rms = max(_rms(y), 1e-12)
    size = 1 << (len(y) - 1).bit_length()
    f = np.fft.rfftfreq(size, 1 / SR)
    ear = f**2 / (f**2 + 90**2) * (1 + .58 * f**2 / (f**2 + 1700**2))
    heard = np.fft.irfft(np.fft.rfft(y, size) * ear, size)[:len(y)]
    weight = np.clip(_rms(heard) / rms, .8, 1.25)
    return weight * max(rms, _rms(x))


def _sound(draw):
    def make(seconds, strength, seed):
        if not np.isfinite(seconds) or seconds < 0 or not np.isfinite(strength):
            raise ValueError("Expected nonnegative seconds and finite strength")
        n = int(seconds * SR)
        k = float(np.clip(strength, 0, 1))
        if not n or not k:
            return np.zeros(n, np.float32)
        # Give different sources independent noise even with the same seed.
        m = Maker(n, [seed, *draw.__name__.encode("ascii")])
        x = draw(m, np.arange(n) / SR, k)
        edge = min(192, n // 3)
        if edge:
            fade = np.sin(np.linspace(0, np.pi / 2, edge))**2
            x[:edge] *= fade
            x[-edge:] *= fade[::-1]

        # Aim for -20 dBFS with the ear correction limited to about 2 dB.
        x *= .10 / _level(x)
        hot = np.abs(x) > .70
        a = x[hot]
        x[hot] = np.sign(a) * (.70 + .25 * np.tanh((np.abs(a) - .70) / .25))
        return (k * x).astype(np.float32)

    make.__name__ = draw.__name__
    make.__doc__ = draw.__doc__
    return make


# ---------- Water and fire
@_sound
def rain(m, t, k):
    x = m.band(700, 7400) * m.walk(.35, .25, .48) + .18 * m.band(180, 950)
    m.grains(x, 65 + 155 * k, 1300, 7800, .003, 1.6)
    m.grains(x, 24, 350, 1200, .011, 1.1)
    return x


@_sound
def sea(m, t, k):
    """A breaker comes down. The foam trails the weight of the water."""
    p = _phase(m.walk(1.4, .17, .26)) + m.u(-.6, .2)
    crest = .5 + .5 * np.sin(p)
    foam = .5 + .5 * np.sin(p - .65)
    x = m.band(42, 235) * (.28 + crest**3)
    x += m.band(210, 1450) * (.12 + crest**5) * m.walk(.11, .6, 1)
    return x + m.band(1400, 5300) * (.12 + .32 * k) * foam**2


def _drop(f):
    t = _time(.105)
    return np.sin(TAU * f * (t + 3 * t**2)) * _env(t, .0006, .014)


@_sound
def water_splash(m, t, k):
    x = m.band(70, 480) * _env(t, .003, .095)
    x += m.band(460, 5800) * _env(t, .025, .13 + .08 * k) * m.walk(.015, .4, 1)
    for _ in range(int(20 + 42 * k)):
        at = m.r.beta(1.3, 3) * min(.92, m.d)
        _add(x, _drop(m.u(430, 2600)), at, m.u(.18, .62))
    return x


@_sound
def fire(m, t, k):
    x = m.band(55, 340) * m.walk(.12, .16, .55)
    x += m.band(550, 2900) * m.walk(.045, .03, .18)
    m.grains(x, 12 + 25 * k, 1800, 7300, .002, 2.8)
    m.grains(x, 6, 400, 1600, .012, 1.6)
    return x


# ---------- Voices, glass and wood
def _crowd(m, cheer):
    """Overlapping voices, each with its own pitch contour and syllables."""
    x = .42 * m.band(210, 900)
    for _ in range(9):
        f = m.u(155, 335) if cheer else m.u(92, 204)
        p = _phase(f * m.walk(.14, .84, 1.18)) + m.u(0, TAU)
        # Bunch harmonics around the first two vowel resonances.
        a = round(m.u(550, 880) / f) if cheer else round(m.u(320, 640) / f)
        b = round(m.u(1000, 2100) / f)
        voice = .45 * np.sin(p) + (1 + .6 * np.cos(p)) * np.sin(a * p)
        voice += .38 * np.sin(b * p + .65 * np.sin(p))
        x += voice * m.walk(.32 if cheer else .09, .02, .9)**2
    return x


@_sound
def crowd_murmur(m, t, k):
    return _crowd(m, False) + m.band(720, 2200) * m.walk(.08, .06, .22)


@_sound
def crowd_roar(m, t, k):
    x = _crowd(m, True) + m.band(430, 1900) + (.22 + .5 * k) * m.band(1500, 4200)
    x *= (.25 + .75 * np.minimum(t / .32, 1)) * m.walk(.52, .6, 1)
    m.grains(x, 32, 1000, 3400, .012, 1.1)
    return x


@_sound
def glass_breaking(m, t, k):
    x = m.band(1100, 10500) * _env(t, .001, .045)
    x += m.modes(t, (630, 1330, 2710, 4500), .07)
    u = _time(.30)
    for _ in range(int(26 + 40 * k)):
        at = min(1.05, m.d) * m.u(0, 1)**2
        f = m.u(1550, 5900)
        g = m.modes(u, (f, 1.56 * f, 2.19 * f), m.u(.018, .066))
        gain = m.u(.16, .55) / (1 + 3 * at)
        _add(x, g, at, gain)
        _add(x, g, at + m.u(.026, .12), .3 * gain)
    return x


@_sound
def door(m, t, k):
    """A complaining hinge, the panel hitting the frame and the latch."""
    at = min(.64, .65 * m.d)
    p = _phase(m.walk(.06, 248, 320) + 110 * np.minimum(t / at, 1))
    x = (.15 * np.sin(p) + .07 * np.sin(3 * p)) * m.walk(.018, .15, 1)
    x *= np.sin(np.pi * np.minimum(t / at, 1))**2
    u = _time(.5)
    hit = m.modes(u, (86, 139, 235, 510), .083)
    hit += m.band(100, 1800, len(u)) * _env(u, .001, .024)
    _add(x, hit, at, .6 + .5 * k)
    _add(x, m.modes(u, (790, 1680, 3260), .018), at + .042, .45)
    return x


# ---------- Motors, weather and animals
@_sound
def engine(m, t, k):
    rpm = (860 + 2120 * k) * m.walk(.55, .92, 1.08)
    p = _phase(rpm / 60)
    x = .44 * np.sin(p) + np.sin(2 * p) + .52 * np.sin(4 * p + .4)
    x += .29 * np.sin(6 * p) + .16 * np.sin(12 * p)
    return x + m.band(75, 1300) * (.12 + .56 * np.cos(p)**8)


@_sound
def thunder(m, t, k):
    x = m.band(160, 2300) * _env(t, .002, .075) * k
    x += m.band(38, 320) * _env(t, .012, .36)
    roll = m.band(28, 152) * m.walk(.17, .25, 1.3) * np.minimum(1, t / .025)
    for at in (.13, .38, .81, 1.45):
        _add(x, roll, at * m.u(.8, 1.2), .5 / (1 + at))
    return (x + roll * _env(t, .11, 1.7)) * np.exp(-t / 2.4)


@_sound
def dog(m, t, k):
    x = np.zeros(m.n)
    u = _time(.34)
    for at in (0, m.u(.32, .5)):
        f = m.u(115, 155) + 115 * _env(u, .016, .095)
        p = _phase(f * m.walk(.009, .89, 1.11, len(u)))
        bark = np.sin(p) + .72 * np.sin(3 * p) + .4 * np.sin(5 * p)
        bark += (.3 + .4 * k) * m.band(350, 2200, len(u))
        _add(x, np.tanh(bark) * _env(u, .009, .072), at, 1 - at * .55)
    return x


@_sound
def horse(m, t, k):
    """Three uneven hoof strikes, then a gap while all four feet are up."""
    x = np.zeros(m.n)
    u = _time(.19)
    stride = .69 - .22 * k
    for start in np.arange(0, m.d, stride):
        for offset, gain in ((0, .9), (.23, .62), (.42, 1)):
            f = m.u(90, 128)
            hoof = m.modes(u, (f, 3.2 * f, 5.4 * f), .037)
            hoof += m.band(520, 2800, len(u)) * _env(u, .0006, .009)
            at = start + offset * stride * m.u(.94, 1.06)
            _add(x, hoof, at, gain)
            _add(x, hoof, at + .024, .3)
    return x


def _chirp(m):
    u = _time(m.u(.085, .19))
    q = u / u[-1]
    f = m.u(1900, 3400) + m.u(600, 1700) * np.sin(4 * q - .5)
    p = _phase(f + 105 * np.sin(145 * u))
    return (np.sin(p) + .18 * np.sin(2 * p)) * np.sin(np.pi * q)**2


@_sound
def bird(m, t, k):
    x = np.zeros(m.n)
    at = 0
    while at < m.d:
        _add(x, _chirp(m), at)
        _add(x, _chirp(m), at + m.u(.15, .24), .73)
        at += m.u(.61, 1.2)
    return x


@_sound
def desert_wind(m, t, k):
    gust = m.walk(.83, .18, 1)
    p = _phase(310 + 255 * gust + m.walk(.19, -16, 16))
    x = m.band(75, 620) * gust + .28 * np.sin(p) * gust**2
    return x + m.band(1500, 6400) * m.walk(.09, .05, .34) * gust**3 * k


@_sound
def machine_hall(m, t, k):
    p = _phase(m.walk(.5, 47, 49))
    x = .35 * np.sin(2 * p) + .18 * np.sin(13 * p) + .3 * m.band(95, 760)
    u = _time(.54)
    for at in np.arange(0, m.d, .76 - .23 * k):
        press = m.modes(u, (156, 344, 735, 1360, 2920), .16)
        _add(x, press, at)
        _add(x, press, at + .084, .34)
        air = m.band(1300, 5600, len(u)) * _env(u, .023, .095)
        _add(x, air, at + .17, .7)
    return x


@_sound
def heartbeat(m, t, k):
    x = np.zeros(m.n)
    u = _time(.23)
    at = 0
    while at < m.d:
        beat = 60 / (57 + 48 * k) * m.u(.97, 1.03)
        for lag, f, gain in ((0, 61, 1), (.31, 84, .65)):
            p = TAU * (f * u + .73 * (1 - np.exp(-48 * u)))
            wave = np.sin(p) + .36 * np.sin(2 * p) + .32 * m.band(42, 190, len(u))
            _add(x, wave * _env(u, .008, .039), at + lag * beat, gain)
        at += beat
    return x


SOUNDS = {f.__name__: f for f in (
    rain, sea, water_splash, fire, crowd_murmur, crowd_roar, glass_breaking,
    door, engine, thunder, dog, horse, bird, desert_wind, machine_hall, heartbeat,
)}


# ---------- The air that stays when the action stops
@_sound
def room(m, t, k):
    fan = np.sin(TAU * 100 * t + m.u(0, TAU)) + .3 * np.sin(TAU * 200 * t)
    return m.band(65, 440) + .16 * m.band(450, 1700) + .32 * fan


@_sound
def hall(m, t, k):
    air = m.band(93, 750) * m.walk(.85, .48, .85) + .45 * m.band(51, 125)
    x = air.copy()
    for delay, gain in ((.037, .48), (.091, .28), (.157, .18)):
        _add(x, air, delay, gain)
    return x + .24 * m.band(390, 460)


@_sound
def forest(m, t, k):
    x = m.band(165, 960) * m.walk(.72, .25, .68)
    x += m.band(1700, 7600) * m.walk(.12, .09, .34)
    x += .1 * np.sin(TAU * 4650 * t) * np.maximum(0, np.sin(67 * t))**4
    at = m.u(.18, .85)
    while at < m.d:
        _add(x, _chirp(m), at, .3)
        at += m.u(.8, 3.6)
    return x


@_sound
def sea_bed(m, t, k):
    """Offshore, well behind the line of breakers."""
    x = m.band(38, 155) * m.walk(1.8, .45, .94)
    x += m.band(160, 650) * m.walk(1.1, .24, .5)
    return x + m.band(680, 3200) * m.walk(.54, .08, .23)


@_sound
def city(m, t, k):
    x = .62 * m.band(50, 315) + .14 * m.band(300, 1900)
    p = _phase(m.walk(1.7, .22, .39)) + m.u(-2.7, -.8)
    passing = (.5 + .5 * np.cos(p))**4
    motor = np.sin(_phase(155 - 19 * np.sin(p)))
    return x + passing * (.47 * m.band(450, 3800) + .38 * motor)


@_sound
def desert(m, t, k):
    x = m.band(44, 260) * m.walk(1.65, .34, .85)
    x += .23 * m.band(330, 790)
    m.grains(x, 42, 2800, 6600, .005, .38)
    return x


@_sound
def cave(m, t, k):
    x = .3 * m.band(32, 115) + .09 * m.band(210, 520)
    at = m.u(.08, .58)
    while at < m.d:
        drip = _drop(m.u(580, 1260))
        for delay, gain in ((0, 1), (.093, .55), (.21, .33), (.35, .17)):
            _add(x, drip, at + delay, gain)
        at += m.u(.85, 2.8)
    return x


@_sound
def ship(m, t, k):
    p = _phase(m.walk(.87, 32, 34))
    hull = np.sin(p) + .58 * np.sin(2 * p) + .31 * np.sin(5 * p)
    x = hull * (.68 + .2 * np.sin(.16 * p)) + .6 * m.band(42, 180)
    return x + m.band(280, 1650) * m.walk(.65, .12, .48)


@_sound
def stadium(m, t, k):
    x = .42 * _crowd(m, True) + m.band(170, 740) + .37 * m.band(710, 2150)
    x *= m.walk(1.3, .48, 1)
    m.grains(x, 23, 800, 2800, .016, .72)
    return x


@_sound
def kitchen(m, t, k):
    p = _phase(m.walk(.39, 58, 61))
    x = .34 * np.sin(2 * p) + .13 * np.sin(4 * p) + .32 * m.band(90, 620)
    x += .19 * m.band(1800, 6800) * m.walk(.21, .54, 1)
    u = _time(.24)
    for at in np.arange(.2, m.d, 2.3):
        cup = m.modes(u, (1280, 2550, 4190), .048)
        _add(x, cup, at + m.u(0, .55), .43)
    return x


BEDS = dict(room=room, hall=hall, forest=forest, sea=sea_bed, city=city,
            desert=desert, cave=cave, ship=ship, stadium=stadium, kitchen=kitchen)
