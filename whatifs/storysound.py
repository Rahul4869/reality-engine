"""THE STORY ROAD, its sound (Rs 0, by code, on the voice's real times): place, heart, breath, a music that follows the heart, silence, and every sound on the frame of its cause. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import functools, hashlib, os, re
import numpy as np

_SR = 48000
FPS = 30                        # shorts2.FPS: every heartbeat and every hit falls on a frame of the picture
SILENCE_S = 0.5                 # MOODS.md: half a second of nothing before the strongest moment
EARLY_S = 0.4                   # a new room is heard this long before its picture: the bridge between two places
ROOM_OUT_S = 0.5                # ... and is gone this fast when we go inside a body; it comes back as slowly
HEART_IN, HEART_OUT = 0.67, 0.3      # the heart's peak on the bed's scale (shortab.BED_RMS = 0.1): from inside a body, and beside a room
ROOM_UNDER, HIT_PEAK, BREATH_PEAK = 0.18, 0.4, 0.12      # the room beside the music; a hit; a breath
RAIN_ALONE = 0.55               # ... rain where the music is out: it carries the moment and is heard, not guessed (every other room stays low, else it covers the sounds placed in it)
UNDER_DB = 4.5                  # where nobody speaks the music lies this far under the voice (shortab.mix's under_db for a story): the finished coffee date's own balance, whose quiet half seconds are music and heart
DUCK_DB, DUCK_HITS = 10.5, 0.62 # ... and under every word the music goes this much lower, heart and hits by this share of it (measured in the hand-made film's mix)
RECORDED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "sounds")      # eight real recordings, CC0 (list.json has each one's maker and source)
TWO_HEARTS = 0.42               # two hearts out of step: the second one so many of its own periods later
JOINED_AT = 0.6                 # ... they beat as one from this share of the beat on
AWAY_LEAST = 0.12               # a heart one walks away from: how much of it is left at the end
CAST = {      # a figure's own voice, by its kind (storyshort.VOICES): a name of eleven.LASTING, nothing to buy; chosen from the list, heard by nobody yet
    "HE": "Lawrence",
    "SHE": "Jade",
    "MAN": "Finley",
    "WOMAN": "Florence",
    "NARRATOR": "",      # the voice that tells the Shorts, whichever it is (storyvoice.voices)
}
ROOMS = ((r"car park", "street"), (r"cafe|restaurant|party|bar\b|dinner|crowd|guests|school|class|market|square", "talk"), (r"rain|storm", "rain"), (r"\bpark\b|garden|pigeons?\b|birds?\b", "park"), (r"wind|sky|roof|cliff|sea\b|beach|mountain", "wind"), (r"fountain|water|river|bath|pool", "water"),
         (r"street|traffic|city|crossing|road|car\b|train|bus\b|station", "street"), (r"hospital|clinic", "ward"), (r"office|shop|store|lift|kitchen", "hum"), (r"", "air"))
ROOTS = {"PLAYFUL": 60, "EPIC": 50, "TENDER": 57, "MYSTERY": 52}


def _rng(*key): return np.random.default_rng(int(hashlib.md5("|".join(str(k) for k in key).encode()).hexdigest()[:8], 16))
def frame(t): return round(max(0.0, float(t)) * FPS) / FPS
def _hz(m): return 440.0 * 2 ** ((m - 69) / 12.0)
def _peak(x, p=1.0): return x * (p / (float(np.max(np.abs(x))) + 1e-9)) if len(x) else x
def _rms(x, r): return x * (r / (float(np.sqrt(np.mean(x ** 2))) + 1e-9)) if len(x) else x

def _band(n, lo, hi, rng):
    """Noise between two pitches, n samples."""
    X = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / _SR); X *= ((f > lo) & (f < hi))
    return np.fft.irfft(X, n)

@functools.lru_cache(maxsize=None)
def _rec(name):
    """One of our recordings, its samples at _SR, peak 1; None = it is not there or cannot be read (the sound made by code takes its place)."""
    try:
        import soundfile as sf
        x, r = sf.read(os.path.join(RECORDED, f"{name}.ogg"), dtype="float64"); x = x if x.ndim == 1 else x.mean(1); return _peak(x) if r == _SR and len(x) else None
    except Exception: return None

def _put(out, at, x, g=1.0):
    i = int(round(at * _SR)); e = min(len(out), i + len(x))
    if 0 <= i < e: out[i:e] += x[:e - i] * g


# ------------------------------------------------------------------ what is heard when: from the script and the voice's real times
def mood_at(st, k):
    """The mood of beat k (from 1): the main one, the second one from its turn on, the main one again from back_beat on."""
    m = st["mood"]
    return m["second"] if m["second"] and m["turn_beat"] <= k and not (m.get("back_beat") and k >= m["back_beat"]) else m["main"]

def _beats(st, clock):
    """[(k, beat, start, end, [its shots' clock])] - the clock is one {beat, start, end} a shot, in the film's order."""
    out = []
    for k, b in enumerate(st["beats"], 1):
        own = [c for c in clock if c["beat"] == k]; out.append((k, b, float(own[0]["start"]), float(own[-1]["end"]), own))
    return out

def _hearts(bs):
    """[(time, how loud 0..1, beat)] of every heartbeat, on frames: the rate slides from the beat's first number to its second; a heart that goes on from the beat before keeps its step."""
    out, last = [], None
    for k, b, a, e, own in bs:
        s = b["sound"]
        if not s["heart"]: last = None; continue
        r0, r1 = s["heart"]; rate = lambda t: r0 + (r1 - r0) * min(1.0, max(0.0, (t - a) / max(0.1, e - a))); loud = HEART_IN if s["inside_of"] else HEART_OUT
        t = last + 60.0 / r0 if last is not None else a + 0.1
        while t < a - 1e-6: t += 60.0 / r0
        mine = []
        while t < e - 0.05: mine.append(t); last = t; t += 60.0 / rate(t)
        gap = next((float(own[s["silence"] - 1]["start"]) for _ in (0,) if s["silence"]), a + JOINED_AT * (e - a))
        if s["event"] == "miss" and mine: mine.remove(min(mine, key=lambda x: abs(x - gap)))
        for t in mine:
            p = (t - a) / max(0.1, e - a); g = loud * (1 - (1 - AWAY_LEAST) * p if s["event"] == "away" else 1.0); out.append((frame(t), g, k))
            if s["event"] in ("join", "apart"):
                d = TWO_HEARTS * (1.0 if s["event"] == "apart" else max(0.0, 1 - p / JOINED_AT)) * 60.0 / rate(t)
                if frame(t + d) < e: out.append((frame(t + d), g * 0.8, k))      # 0 apart = the same frame: one beat, louder
    return out

def score(st, clock, total):
    """All that is heard, as times: {hearts, pulses, inside, silences, rooms, music, hits, breaths}. The one place that reads the script's sound column."""
    bs = _beats(st, clock); total = float(total); out = {"hearts": _hearts(bs), "inside": [], "silences": [], "rooms": [], "music": [], "hits": [], "breaths": [], "total": total}
    for k, b, a, e, own in bs:
        s = b["sound"]
        if s["inside_of"]: out["inside"].append((a, e))
        if s["silence"]: t = float(own[s["silence"] - 1]["start"]); out["silences"].append((max(0.0, t - SILENCE_S), t))
        if s["room"] and not s["inside_of"]:
            r = out["rooms"]; early = a - EARLY_S if k > 1 else 0.0
            if r and r[-1][2] == s["room"] and abs(r[-1][1] - a) < 1e-6: r[-1] = (r[-1][0], e, s["room"])
            else: r.append((max(0.0, early), e, s["room"]))
        m = (a, e, mood_at(st, k), s["music"]); q = out["music"]
        if q and q[-1][2:] == m[2:] and m[3] != "out": q[-1] = (q[-1][0], e, m[2], m[3])
        else: q.append(m)
        for h in s["hits"]:
            c = own[h["shot"] - 1]; planned = b["shots"][h["shot"] - 1]["seconds"]; real = float(c["end"]) - float(c["start"])
            out["hits"].append((frame(float(c["start"]) + min(real - 0.05, h["at"] * real / max(0.1, planned))), h["what"]))
        if s["breath"]:
            rate = (s["heart"] or [72, 72]); t = a + 0.5
            while t < e - 0.6: p = (t - a) / max(0.1, e - a); out["breaths"].append((round(t, 3), 0.5 + 0.5 * p)); t += 60.0 / (rate[0] + (rate[1] - rate[0]) * p) * 3.5
    first = next((r[2] for r in out["rooms"] if r[0] == 0.0), "")
    if first and (not out["rooms"] or out["rooms"][-1][2] != first): out["rooms"].append((max(0.0, total - EARLY_S), total, first))      # the end runs back into second 0
    out["pulses"] = sorted({t for t, _g, k in out["hearts"] if st["beats"][k - 1]["sound"]["inside_of"] and not any(a - 1e-6 <= t < e - 1e-6 for a, e in out["silences"])})
    return out


# ------------------------------------------------------------------ the sounds themselves
def beat_sound(gap=0.27):
    """One heartbeat, lub and dub, peak 1: low as in a chest, with overtones and a soft skin knock that a phone's small speaker can play."""
    m = int(0.55 * _SR); t = np.arange(m) / _SR; x = np.zeros(m)
    def thud(at, f, g):
        u = np.maximum(0.0, t - at); on = t >= at
        body = sum(w * np.sin(2 * np.pi * f * h * u) * np.exp(-u * d) for h, w, d in ((1, 0.9, 26), (2, 0.8, 30), (4, 0.6, 36), (8, 0.55, 46), (11, 0.35, 60)))
        x[:] += g * on * body * np.minimum(1.0, u / 0.003)
    thud(0.0, 58, 1.0); thud(gap, 50, 0.72)
    return _peak(x)

def breath_sound(rng):
    """In and out through a half open mouth, about 1.3 s, peak 1."""
    a, b = int(0.55 * _SR), int(0.7 * _SR); up = _band(a, 700, 4200, rng) * np.sin(np.pi * np.linspace(0, 1, a)) ** 1.5; down = _band(b, 350, 2400, rng) * np.sin(np.pi * np.linspace(0, 1, b) ** 0.6) ** 1.5
    return _peak(np.concatenate([_peak(up, 0.8), np.zeros(int(0.08 * _SR)), _peak(down)]))

def hit(what, rng):
    """One of the sounds a script may place (storyshort.HITS), peak 1, starting on its first sample."""
    def ring(sec, parts): t = np.arange(int(sec * _SR)) / _SR; return sum(w * np.sin(2 * np.pi * f * t + p) * np.exp(-t * d) for f, w, d, p in parts)
    def knock(f=190.0, d=22.0, sec=0.3): t = np.arange(int(sec * _SR)) / _SR; return np.sin(2 * np.pi * f * t) * np.exp(-t * d) + 0.5 * np.sin(2 * np.pi * f * 3.1 * t) * np.exp(-t * 48) + 0.5 * rng.standard_normal(len(t)) * np.exp(-t * 160)
    def row(x, times):
        n = int(max(times) * _SR) + len(x); y = np.zeros(n)
        for i, at in enumerate(times): j = int(at * _SR); y[j:j + len(x)] += x * (1.0 - 0.12 * (i % 2))
        return y
    def hiss(sec, lo, hi, shape): n = int(sec * _SR); return _band(n, lo, hi, rng) * shape(np.linspace(0, 1, n))
    t = lambda sec: np.arange(int(sec * _SR)) / _SR
    if _rec(what) is not None: return _rec(what)
    if what == "bell": x = ring(1.6, ((1320, 1, 3, 0), (2640, 0.6, 4, 0), (3960, 0.35, 6, 0), (5420, 0.25, 8, 0)))
    elif what == "glass": x = ring(1.2, ((2090, 1, 4, 0), (3310, 0.6, 5, 0), (5230, 0.4, 7, 0)))
    elif what == "cup": x = np.concatenate([ring(0.05, ((1750, 1, 60, 0), (3900, 0.7, 80, 0))), ring(0.35, ((1580, 0.8, 24, 0), (3120, 0.6, 30, 0), (4700, 0.3, 40, 0)))])
    elif what == "plop": u = t(0.22); x = np.sin(2 * np.pi * np.cumsum(260 + 900 * (u / 0.22) ** 2) / _SR) * np.sin(np.pi * u / 0.22) ** 0.6
    elif what == "tick": u = t(0.06); x = np.sin(2 * np.pi * 2300 * u) * np.exp(-u * 120) + 0.5 * rng.standard_normal(len(u)) * np.exp(-u * 260)
    elif what == "buzz": u = t(0.42); x = np.sign(np.sin(2 * np.pi * 172 * u)) * (0.6 + 0.4 * np.sin(2 * np.pi * 24 * u)) * np.minimum(1.0, np.minimum(u / 0.01, (0.42 - u) / 0.03)); x = x - np.convolve(x, np.ones(9) / 9, "same") * 0.4
    elif what == "knock": x = row(knock(), (0.0, 0.22, 0.44))
    elif what == "bonk": x = knock(260, 16, 0.4)              # a head on wood
    elif what == "snap": u = t(0.12); x = rng.standard_normal(len(u)) * np.exp(-u * 190) + 0.6 * np.sin(2 * np.pi * 1450 * u) * np.exp(-u * 90)
    elif what == "steps": x = row(knock(120, 30, 0.2) + 0.4 * np.pad(hiss(0.08, 900, 5000, lambda p: 1 - p), (0, int(0.2 * _SR) - int(0.08 * _SR))), (0.0, 0.55, 1.1, 1.65))
    elif what == "door": x = np.concatenate([_peak(hiss(0.35, 200, 1400, lambda p: np.sin(np.pi * p)), 0.35), knock(95, 14, 0.5)])
    elif what == "chair": x = np.concatenate([_peak(hiss(0.18, 600, 3000, lambda p: p), 0.5), row(knock(150, 18, 0.35), (0.0, 0.13))])
    elif what == "whistle": u = t(0.7); x = np.sin(2 * np.pi * np.cumsum(2850 + 130 * np.sign(np.sin(2 * np.pi * 34 * u))) / _SR) * np.minimum(1.0, np.minimum(u / 0.02, (0.7 - u) / 0.05))
    elif what == "horn": u = t(0.65); x = sum(w * np.sin(2 * np.pi * f * u) for f, w in ((415, 1), (520, 0.9), (830, 0.5), (1040, 0.45), (1660, 0.2))) * np.minimum(1.0, np.minimum(u / 0.02, (0.65 - u) / 0.08))
    elif what == "siren": u = t(2.4); x = np.sin(2 * np.pi * np.cumsum(np.where((u % 1.2) < 0.6, 660.0, 880.0)) / _SR) * np.sin(np.pi * u / 2.4)
    elif what == "whoosh": x = hiss(0.6, 300, 5000, lambda p: np.exp(-((p - 0.45) / 0.2) ** 2))
    elif what == "splash": x = hiss(0.8, 500, 7000, lambda p: np.minimum(1, p / 0.02) * np.exp(-p * 5)) + 0.0
    elif what == "boom": u = t(1.8); x = np.sin(2 * np.pi * np.cumsum(38 + 70 * np.exp(-u * 9)) / _SR) * np.exp(-u * 2.6) + 0.35 * np.sin(2 * np.pi * np.cumsum(140 + 420 * np.exp(-u * 12)) / _SR) * np.exp(-u * 7) + 0.4 * _peak(_band(len(u), 200, 1800, rng)) * np.exp(-u * 8)
    elif what == "brushing":                              # a toothbrush: to and fro, the way back a little darker
        q = [_peak(hiss(0.17, 1900 if i % 2 else 2700, 7000 if i % 2 else 9000, lambda p: np.sin(np.pi * p) ** 1.4), 1.0 - 0.15 * (i % 2)) for i in range(9)]; x = np.concatenate([np.concatenate([a, np.zeros(int(0.02 * _SR))]) for a in q])
    elif what == "coo":                                   # a pigeon: short, long and rolling, short
        def note(sec, f0, f1, g): u = t(sec); return g * np.sin(2 * np.pi * np.cumsum(f0 + (f1 - f0) * np.sin(np.pi * u / sec)) / _SR) * np.sin(np.pi * u / sec) ** 0.7 * (1 + 0.45 * np.sin(2 * np.pi * 24 * u)) * (1 + 0.12 * np.sin(2 * np.pi * 7 * u))
        n = lambda *a: note(*a) + 0.22 * note(a[0], 2 * a[1], 2 * a[2], a[3]); gap = np.zeros(int(0.07 * _SR)); x = np.concatenate([n(0.24, 370, 430, 0.7), gap, n(0.55, 390, 480, 1.0), gap, n(0.3, 370, 410, 0.75)])
    elif what == "wings":                                 # pigeons that fly up: many flaps, close together, then away
        x = np.zeros(int(1.7 * _SR))
        for b in range(3):
            for i in range(12): _put(x, 0.05 * b + i * (0.105 + 0.012 * b), hiss(0.07, 350, 4200, lambda p: np.minimum(1, p / 0.12) * np.exp(-p * 3.2)), (1.0 - 0.3 * b) * np.exp(-i * 0.13))
    elif what == "hiss": x = np.concatenate([hiss(0.75, 1800, 10000, lambda p: np.minimum(1, p / 0.03) * np.exp(-p * 2.6)), 0.8 * knock(110, 26, 0.3)])      # a bus door: air, then the door stands
    elif what == "drip":
        x = np.zeros(int(1.5 * _SR))
        for at, f, g in ((0.0, 900, 1.0), (0.42, 1150, 0.7), (0.71, 820, 0.85), (1.2, 1040, 0.75)): u = t(0.13); _put(x, at, np.sin(2 * np.pi * np.cumsum(f * (1 + 0.9 * (u / 0.13) ** 2)) / _SR) * np.exp(-u * 34) * np.minimum(1.0, u / 0.002), g)
    elif what == "phone":                                 # a phone rings: the same four notes twice
        x = np.zeros(int(1.6 * _SR))
        for i in range(8): _put(x, 0.75 * (i // 4) + 0.15 * (i % 4), ring(0.3, ((987.8 * 2 ** ((0, 4, 7, 12)[i % 4] / 12), 1, 13, 0), (1975.5 * 2 ** ((0, 4, 7, 12)[i % 4] / 12), 0.3, 20, 0))))
    elif what == "lift": x = ring(1.5, ((740, 1, 3.4, 0), (1480, 0.28, 5, 0), (2220, 0.1, 8, 0)))
    else: raise ValueError(f"no such sound: {what}")
    return _peak(np.asarray(x, np.float64))

def room_kind(words): return next(k for rx, k in ROOMS if re.search(rx, str(words or "").lower()))

def room(words, n, rng):
    """The place as one hears it, n samples, the level of the music (shortab.BED_RMS)."""
    from whatifs.shortab import BED_RMS
    kind = room_kind(words); t = np.arange(n) / _SR
    def slow(per): g = np.interp(t, np.arange(0, n / _SR + 2 * per, per), rng.uniform(0.0, 1.0, int(n / _SR / per) + 3)[:len(np.arange(0, n / _SR + 2 * per, per))]); return g
    if kind == "talk" and _rec("cafe") is not None: c = _rec("cafe"); x = np.resize(np.roll(c, -int(rng.integers(len(c)))), n)      # a real room; it is a loop, so any place in it may be the first
    elif kind == "talk":
        x = sum(_rms(_band(n, f, f * 3.2, rng), 1.0) * slow(0.19) * slow(1.7) for f in (240, 310, 420, 560))
        for at in np.cumsum(rng.exponential(2.6, max(1, int(n / _SR / 1.5)))): _put(x, float(at), hit("cup", rng), float(rng.uniform(1.0, 2.2)))
    elif kind in ("rain", "wind"):
        from whatifs.sound import texture
        x = texture(kind, n / _SR, str(rng.integers(1 << 30))).mean(1)[:n]; x = np.pad(x, (0, n - len(x))).astype(np.float64)
        if kind == "wind": x = _rms(x, 1.0) + 0.5 * _rms(_band(n, 400, 1500, rng), 1.0) * slow(0.8)      # what a phone plays of it
    elif kind == "water": x = _rms(_band(n, 500, 5000, rng), 1.0) * (0.6 + 0.4 * slow(0.07)) + 0.8 * _rms(_band(n, 250, 900, rng), 1.0) * slow(0.05)
    elif kind == "street": x = _rms(_band(n, 60, 500, rng), 1.0) + 0.7 * _rms(_band(n, 400, 2600, rng), 1.0) * slow(1.3) ** 2
    elif kind == "ward":
        x = 0.5 * _rms(_band(n, 90, 700, rng), 1.0); b = _peak(np.sin(2 * np.pi * 980 * np.arange(int(0.09 * _SR)) / _SR) * np.hanning(int(0.09 * _SR)))
        for at in np.arange(0.4, n / _SR, 1.1): _put(x, float(at), b, 1.6)
    elif kind == "park":                                  # air in leaves, pigeons now and then, a small bird far off
        x = 0.35 * _rms(_band(n, 300, 3000, rng), 1.0) * (0.6 + 0.4 * slow(1.1)); c = hit("coo", rng)
        for at in np.cumsum(rng.uniform(1.9, 3.6, int(n / _SR / 1.9) + 1)) - 1.6: _put(x, float(max(0.0, at)), c, float(rng.uniform(1.2, 2.2)))
        for at in np.cumsum(rng.uniform(2.5, 5.0, int(n / _SR / 2.5) + 1)):
            for i in range(3): u = np.arange(int(0.07 * _SR)) / _SR; _put(x, float(at) + 0.12 * i, np.sin(2 * np.pi * np.cumsum(3300 + 900 * np.sin(np.pi * u / 0.07)) / _SR) * np.hanning(len(u)), 0.35)
    elif kind == "hum": x = _rms(_band(n, 90, 420, rng), 1.0) + 0.35 * _rms(_band(n, 420, 2000, rng), 1.0)
    else:
        x = _rms(_band(n, 150, 1800, rng), 0.6)
        for at in np.arange(0.5, n / _SR, 1.0): _put(x, float(at), hit("tick", rng), 0.7)      # a quiet room: air and a clock
    return _rms(np.asarray(x, np.float64), BED_RMS)

@functools.lru_cache(maxsize=512)
def _note(m, sec, kind):
    """One note: pluck (a string under a finger), keys (a piano), box (a music box), glass, low (a bass), drum. The strings, the piano and the box are the hand-made film's own (its mix.py)."""
    n = int(sec * _SR); t = np.arange(n) / _SR; f = _hz(m); on = np.minimum(1.0, t / 0.004); off = np.minimum(1.0, (n - np.arange(n)) / (0.05 * _SR))
    if kind == "pluck":                                         # Karplus and Strong: a short noise that runs round and loses its edge
        p = int(_SR / f); r = _rng(m, "string").uniform(-1, 1, p); k = max(int(0.45 * p / 6), 1); r = np.convolve(np.r_[r, r], np.ones(k) / k, "same")[:p]; y = np.zeros(n + p); y[:p] = r - r.mean(); g = 0.5 ** (p / _SR / (sec * 0.22))
        for i in range(p, n + p, p): e = min(i + p, n + p); q = y[i - p:i]; y[i:e] = (g * (0.55 * q + 0.45 * np.r_[q[-1], q[:-1]]))[:e - i]
        x = np.interp(np.arange(n) * (f * p / _SR), np.arange(n), y[:n] * off); X = np.fft.rfft(x); h = np.fft.rfftfreq(n, 1 / _SR)
        return _peak(np.fft.irfft(X / np.sqrt(1 + (0.7 * f / np.maximum(h, 1e-3)) ** 6) / np.sqrt(1 + (h / 5200) ** 8), n))
    if kind in ("keys", "box"):
        parts, up, die = (((1, 1), (2, .42), (3, .20), (4, .11), (5, .06), (6, .03)), .006, 1.15) if kind == "keys" else (((1, 1), (3.0, .22), (5.4, .10)), .002, .75)
        return 0.6 * off * np.minimum(1.0, t / up) * sum(g * np.sin(2 * np.pi * f * h * np.sqrt(1 + .0003 * h * h) * t + h) * np.exp(-t / (die / (1 + .55 * (h - 1)))) for h, g in parts)
    if kind == "glass": return np.minimum(1.0, t / 0.05) * sum(w * np.sin(2 * np.pi * f * h * t) * np.exp(-t * d) for h, w, d in ((1, 1, 1.6), (2.76, 0.4, 2.4), (5.4, 0.15, 4)))
    if kind == "low": return on * (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) + 0.35 * np.sin(8 * np.pi * f * t) * np.exp(-t * 6)) * np.exp(-t * 4)
    return np.sin(2 * np.pi * np.cumsum(52 + 60 * np.exp(-t * 22)) / _SR) * np.exp(-t * 6) + 0.25 * np.sin(2 * np.pi * 180 * t) * np.exp(-t * 20)

@functools.lru_cache(maxsize=32)
def _pad(notes, sec, up, down, bright=1700):
    """Bowed strings on `notes`: they grow in `up` seconds and leave in `down`, about peak 1 for a chord."""
    n = int(sec * _SR); t = np.arange(n) / _SR; x = np.zeros(n)
    for m in notes:
        for d in (-.07, .02, .08): f = _hz(m + d); ph = 2 * np.pi * f * t + .0025 * f / 5 * np.sin(2 * np.pi * 5 * t + m); x += sum(np.sin(h * ph + m * h) / h ** 1.3 * np.exp(-(_hz(m) * h / bright) ** 2) for h in range(1, 9))
    return x / len(notes) / 3 * np.minimum(1.0, t / up) * np.clip((sec - t) / down, 0.0, 1.0)

BEAT_S = 0.6                    # a playful bar's beat: the speed of a heart that likes somebody (100 a minute)
CHORDS = {"PLAYFUL": ((48, 60, 64, 67), (45, 60, 64, 69), (41, 60, 65, 69), (43, 59, 65, 67)), "TENDER": ((41, 57, 64, 69), (45, 57, 60, 64), (38, 57, 60, 65), (43, 55, 59, 65), (41, 57, 60, 64), (43, 55, 59, 62))}
SONG = (76, None, 79, 76, 72, None, None, 74, None, 77, 76, 74, 71, None, 74, None)

def tune(mood, n, rng):
    """The mood's music by code (MOODS.md), n samples at shortab.BED_RMS: PLAYFUL plucked strings and finger clicks, EPIC a low drum and voices that grow, TENDER one
    piano with a music box, MYSTERY a pulse and a glass tone. No vocals with words, no held noise over the voice."""
    from whatifs.shortab import BED_RMS
    x = np.zeros(n); root = ROOTS[mood]; sec = n / _SR
    if mood == "PLAYFUL":
        click = _rec("snap") if _rec("snap") is not None else hit("tick", rng)
        for b in range(int(sec / BEAT_S) + 1):
            c = CHORDS[mood][(b // 4) % 4]; t = b * BEAT_S; tone = SONG[b % 16]
            if b % 2 == 0: _put(x, t, _note(c[0] - (0 if b % 4 == 0 or c[0] <= 45 else 5), 0.55, "pluck"), 1.26)
            else:
                for i, m in enumerate(c[1:]): _put(x, t + 0.006 * i, _note(m, 0.3, "pluck"), 0.63)
                _put(x, t, click, 0.35)
            if tone: _put(x, t, _note(tone, 0.45, "pluck"), 0.89); _put(x, t, _note(tone, 0.9, "box"), 0.32)
    elif mood == "EPIC":
        q = 60 / 84; prog = ((0, 7, 12, 15), (-4, 3, 8, 12), (3, 10, 15, 19), (-2, 5, 10, 14)); bar = 4 * q
        for i in range(int(sec / q) + 1): _put(x, i * q, _note(0, 0.7, "drum"), 1.6 if i % 4 == 0 else 0.8 if i % 4 == 2 else 0.35)
        for b in range(int(sec / bar) + 1): _put(x, b * bar, _pad(tuple(root + s for s in prog[b % 4]), bar + 0.3, 0.25, 0.4, 2400), 1.2 + 1.8 * min(1.0, b * bar / max(sec, 1.0)))
    elif mood == "TENDER":
        bar = 2.4
        for b in range(int(sec / bar) + 1):
            c = CHORDS[mood][b % 6]
            for j, m in enumerate(c): _put(x, b * bar + 0.03 * j, _note(m, bar + 1.2, "keys"), 1.0 if j == 0 else 0.7)
            for j, m in enumerate((c[-1] + 12, c[-2] + 12)): _put(x, b * bar + (1 + j) * bar / 3, _note(m, 2.2, "box"), 0.7)
    else:
        q = 60 / 72; bell = (12, 15, 19, 14)
        for i in range(int(sec / q) + 1):
            _put(x, i * q, _note(root - 12 + (0 if (i // 8) % 2 == 0 else -4), 0.7, "low"), 0.9 if i % 2 == 0 else 0.5)
            if i % 4 == 2: _put(x, i * q, _note(root + bell[(i // 4) % 4], 2.4, "glass"), 0.5)
    return _rms(x, BED_RMS)

def heart_tune(times, mood, n):
    """The music while we are inside a body: a low note under every heartbeat, from the third one a plucked note, from the sixth its octave - layer by layer, louder to the top."""
    x = np.zeros(n); root = ROOTS[mood]; minor = mood != "PLAYFUL"; steps = (0, 3 if minor else 4, 7, 12, 7, 15 if minor else 16, 12, 7)
    for i, t in enumerate(times):
        g = 0.55 + 0.45 * i / max(1, len(times) - 1); _put(x, t, _note(root - 12 + (0, 0, -4 if minor else -3, -5)[(i // 4) % 4], 0.8, "low"), 0.16 * g)
        if i >= 2: _put(x, t, _note(root + steps[i % 8], 0.9, "pluck" if mood in ("PLAYFUL", "EPIC") else "keys"), 0.16 * g)
        if i >= 5: _put(x, t, _note(root + 12 + steps[(i + 2) % 8], 0.7, "glass" if mood == "MYSTERY" else "pluck"), 0.08 * g)
    return x

def two(event, mood, sec):
    """What the strings say when two hearts meet or part, `sec` seconds: `join` opens into the major and grows, `apart` and `away` bend into the minor and stay; None for the rest."""
    if event not in ("join", "apart", "away") or sec < 1.0: return None
    root = ROOTS[mood]; return _pad(tuple(root + s for s in ((-7, 0, 5, 9, 17) if event == "join" else (-3, 0, 4, 9))), sec, min(1.2, 0.6 * sec), min(0.7, 0.3 * sec), 2400 if event == "join" else 1300)


# ------------------------------------------------------------------ from where a line is heard
WHERE = {"far": (0.55, 320.0, 3200.0, 0.45, 0.5), "unseen": (0.95, 90.0, 4600.0, 0.12, 0.2)}      # how loud, the pitches that are left of it, how long the place answers and how strongly (an ear has not judged it yet)

def heard(x, sr, how):
    """A spoken line as it sounds from there: softer, without its edges, and with what the place throws back, so that it is wider and rings on after its last word. "" = as it was spoken."""
    if not how or not len(x): return x
    g, lo, hi, sec, wet = WHERE[how]; m = int(sec * sr); n = len(x) + m; X = np.fft.rfft(np.asarray(x, np.float64), 2 * n); f = np.fft.rfftfreq(2 * n, 1 / sr); X *= g / np.sqrt(1 + (lo / np.maximum(f, 1.0)) ** 4) / np.sqrt(1 + (f / hi) ** 8)
    t = np.arange(m) / sr; r = _rng(how, "place").standard_normal(m) * np.exp(-6.9 * t / sec) * (t > 0.011); r *= wet / np.sqrt(np.sum(r ** 2)); return np.fft.irfft(X * (1 + np.fft.rfft(r, 2 * n)), 2 * n)[:n].astype(np.asarray(x).dtype)


# ------------------------------------------------------------------ all of it as one track
def _gate(n, spans, up, down):
    """1 inside the spans, 0 outside: opened in `up` seconds, closed in `down` seconds (both inside the neighbour's time, never inside the span)."""
    t = np.arange(n) / _SR; g = np.zeros(n)
    for a, b in spans: g = np.maximum(g, np.interp(t, [a - up, a, b, b + down], [0.0, 1.0, 1.0, 0.0]))
    return g

def curve(sc, n):
    """How much of the clips' own sounds is heard, sample by sample: none from inside a body and none in a silence."""
    g = 1.0 - _gate(n, sc["inside"], 0.0, ROOM_OUT_S); t = np.arange(n) / _SR
    for a, _b in sc["inside"]: m = (t >= a) & (t < a + ROOM_OUT_S); g[m] = np.maximum(g[m], 1 - (t[m] - a) / ROOM_OUT_S)
    return np.clip(g, 0, 1) * hush(sc, n)

def hush(sc, n):
    """0 in every silence, 1 elsewhere, 8 ms at its edges."""
    return 1.0 - _gate(n, [(a + 0.008, b - 0.008) for a, b in sc["silences"]], 0.008, 0.008)

def under(voice, n):
    """The music's gain under the voice: DUCK_DB lower while somebody speaks, back up within about half a second. voice = the file of the voices, or None (nobody speaks)."""
    if not voice: return np.ones(n)
    import soundfile as sf
    v, r = sf.read(voice, dtype="float64"); v = v if v.ndim == 1 else v.mean(1); blk = _SR // 1000; k = max(1, r // 1000); m = len(v) // k
    if not m: return np.ones(n)
    p = np.sqrt((v[:m * k].reshape(m, k) ** 2).mean(1)); p = p / (float(np.sqrt(np.mean(p[p > 0.05 * p.max()] ** 2))) + 1e-9) if p.max() > 0 else p      # 1 = the speaking level
    e = np.empty(m); at, u, d = 0.0, float(np.exp(-1 / 6.0)), float(np.exp(-1 / 260.0))
    for i in range(m): c = u if p[i] > at else d; at = c * at + (1 - c) * p[i]; e[i] = at
    down = np.clip((20 * np.log10(e + 1e-6) + 28.5) / 14.0, 0.0, 1.0); return np.interp(np.arange(n), (np.arange(m) + 0.5) * blk, 10 ** (-down * DUCK_DB / 20.0), right=1.0)

def track(st, clock, total, seed, path, keep=None, music=None, voice=None):
    """THE STORY'S SOUND UNDER ITS VOICES, written to `path` (mono as stereo, on the scale shortab.mix expects: the music at shortab.BED_RMS where nobody speaks). `keep` = 0
    where a clip's own sound takes the room's place (clipsound.keep); `music(mood, n)` = the mood's bought music or None; `voice` = the voices' file: music, room, heart and
    hits go down under its words. Returns {path, kind, score, curve}: the curve goes with the clips' own sounds, score["pulses"] to the picture that swells with the heart."""
    import soundfile as sf
    from whatifs.shortab import BED_RMS
    sc = score(st, clock, total); n = max(2, int(float(total) * _SR)); rng = _rng(seed, "story"); out = np.zeros(n); low = under(voice, n)
    alone = ROOM_UNDER + (RAIN_ALONE - ROOM_UNDER) * _gate(n, [(a, b) for a, b, _m, how in sc["music"] if how == "out"], 0.02, 0.25)
    for a, b, words in sc["rooms"]:
        i0, i1 = int(a * _SR), min(n, int((b + ROOM_OUT_S) * _SR))
        if i1 - i0 < 100: continue
        x = room(words, i1 - i0, rng) * _gate(i1 - i0, [(EARLY_S * 0.75 if a > 0 else 0.0, b - a)], EARLY_S * 0.75, ROOM_OUT_S); out[i0:i1] += x * (alone[i0:i1] if room_kind(words) == "rain" else ROOM_UNDER) * (np.asarray(keep[i0:i1]) if keep is not None and len(keep) >= i1 else 1.0)
    beds = {}
    for a, b, mood, how in sc["music"]:
        if how == "out": continue
        i0, i1 = int(a * _SR), min(n, int((b + 0.25) * _SR))
        if how == "heart": out += heart_tune([t for t in sc["pulses"] if a - 1e-6 <= t < b], mood, n); continue
        if mood not in beds: got = music(mood, n) if music else None; beds[mood] = _rms(np.asarray(got[:n], np.float64), BED_RMS) if got is not None and len(got) >= n else tune(mood, n, rng)
        out[i0:i1] += beds[mood][i0:i1] * _gate(i1 - i0, [(0.02 if a > 0 else 0.0, b - a)], 0.02, 0.25)
    for k, b, a, e, _own in _beats(st, clock):
        x = two(b["sound"]["event"], mood_at(st, k), e - a - 0.1)
        if x is not None: _put(out, a, x, 0.33)
    out = out * low; body = np.zeros(n); one, quick = beat_sound(), beat_sound(0.21)
    fast = {round(t, 4) for (t, _g, _k), (u, _h, _l) in zip(sc["hearts"], sc["hearts"][1:]) if u - t < 0.5}
    for t, g, _k in sc["hearts"]: _put(body, t, quick if round(t, 4) in fast else one, g)
    for t, g in sc["breaths"]: _put(body, t, breath_sound(rng), BREATH_PEAK * g)
    for t, what in sc["hits"]: _put(body, t, hit(what, rng), HIT_PEAK)
    out += body * (1.0 - (1.0 - low) * DUCK_HITS); out *= hush(sc, n); ramp = max(1, int(0.004 * _SR)); out[:ramp] *= np.linspace(0, 1, ramp)
    sf.write(path, np.stack([out, out], 1).astype(np.float32), _SR, subtype="FLOAT")
    return {"path": path, "kind": "story", "score": sc, "curve": curve(sc, n)}

def loud(path):
    """A story's finished mix brought to the Short's loudness, in place: one gain, and what stands over half of full scale is bent, not cut (a heart as loud as a voice would else keep the
    whole film quiet: MEASURED -17.3 LUFS with gain alone, 23 Dec 2026). shortab.master makes the last fraction. Returns the loudness it came to, None = left as it was."""
    import soundfile as sf
    from whatifs.core import S
    from whatifs.shortab import loudness
    want = S("SHORT_LUFS", float); lu = loudness(path)[0] if want < 0 else None
    if lu is None or lu >= want: return lu
    y, r = sf.read(path, dtype="float64"); g = 1.0
    for _k in (0, 1, 2):
        g *= 10 ** (min(9.0, want - lu) / 20.0); z = y * g; a = np.abs(z); z = np.where(a > 0.5, np.sign(z) * (0.5 + 0.35 * np.tanh((a - 0.5) / 0.35)), z); sf.write(path, z.astype(np.float32), r); lu = loudness(path)[0]
        if lu is None or want - lu < 0.3: break
    return lu

def plain_clock(st):
    """The story's own planned times, for a listen before there is a voice: one {beat, start, end} a shot."""
    out = []; t = 0.0
    for k, b in enumerate(st["beats"], 1):
        for x in b["shots"]: out.append({"beat": k, "start": round(t, 3), "end": round(t + x["seconds"], 3)}); t += x["seconds"]
    return out


def main(argv):
    """python -m whatifs.storysound <story id> <out.wav>: the sound of a story of the first list, without its voices (Rs 0)."""
    from whatifs import storyshort as ST
    st = next((x for x in ST.first_list() if x["id"] == argv[0]), None) if len(argv) == 2 else None
    if not st: raise SystemExit("python -m whatifs.storysound <" + " | ".join(x["id"] for x in ST.first_list()) + "> <out.wav>")
    ck = plain_clock(st); r = track(st, ck, ck[-1]["end"], st["id"], argv[1]); s = r["score"]
    print(f"{argv[1]}: {ck[-1]['end']:.1f} s, {len(s['hearts'])} heartbeats, {len(s['hits'])} hits, {len(s['silences'])} silences, rooms: {', '.join(dict.fromkeys(x[2] for x in s['rooms']))}")


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
