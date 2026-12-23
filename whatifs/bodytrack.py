"""The body of a felt Short in sound (D6): his heart and his breath under the whole film, faster and louder as it gets worse, gone where the film holds its breath; by code, Rs 0. See docs/CURRENT/SYSTEM.md."""
# FELTM (23 Dec 2026, FELT_MACHINE 0.3: "no human sound: gasps made of noise, no scream"; ICE_LESSONS: no breath is made from noise). The heart is the one of the film made by hand (sound2.py `heart`,
# `thump`), given a knock a phone's speaker can play: 44 to 78 Hz alone is silent on it. The breath is a real man's: BREATH, seven breaths out of two recordings in the public domain, the ones the hand laid
# under the ice film (whatifs/data/breath/README.txt); a take bought from the voice seller goes in its place by its path. NOBODY HERE HEARS IT: levels and times are counted, how it sounds is for the owner's ear.
from __future__ import annotations
import os
import numpy as np

BREATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "breath", "breath.flac")
SR = 48000
BPM = (96.0, 172.0)                  # beats a minute at the film's first second and in its worst shot (the hand's: 104 to 174)
EVERY = (2.3, 0.95)                  # seconds from one breath to the next, the same way
HEART_DB, BREATH_DB = (-9.0, 2.0), (-10.0, 0.0)      # against the bed's own level (shortab.BED_RMS), the same way
UNDER_WORDS_DB = -5.0                # while a word is said; the voice stays the first thing heard
BED_RMS = 0.1                        # shortab.BED_RMS


def _band(x, mid, width):
    f = np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1); return np.fft.irfft(np.fft.rfft(x) * np.exp(-0.5 * (np.log2(f / mid) / width) ** 2), len(x))

def _thump(f0, f1, dur, seed):
    """One knock of the heart: the hand's falling sine, and the wet knock at 180 and 420 Hz that is left of it on a phone."""
    n = int(dur * SR); t = np.arange(n) / SR; y = np.tanh(1.8 * np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / .05)) / SR) * np.exp(-t / (dur / 4)))
    x = np.random.default_rng(seed).standard_normal(n); k = _band(x, 180, .45) / (_band(x, 180, .45).std() + 1e-9) + .6 * _band(x, 420, .4) / (_band(x, 420, .4).std() + 1e-9)
    return (y + .45 * k * np.exp(-t / .045)) * np.minimum(t / .004, 1) * np.minimum((dur - t) / .03, 1).clip(0, 1)

def breaths(x, sr):
    """The single breaths of a bought take, quietest first: what stands between two silences, 0.1 to 2.5 s long; [] = nothing is found in it."""
    x = np.asarray(x, np.float64); x = x.mean(1) if x.ndim > 1 else x
    if sr != SR: x = np.interp(np.linspace(0, len(x) - 1, int(len(x) * SR / sr)), np.arange(len(x)), x)
    h = SR // 100; e = np.sqrt(np.maximum(np.convolve(x ** 2, np.ones(3 * h) / (3 * h), "same"), 0))[::h]
    if not len(e) or e.max() < 1e-4: return []
    on = np.concatenate([[False], e > 0.07 * e.max(), [False]]); at = np.flatnonzero(np.diff(on.astype(int))); out = []
    gap = [i for i in range(1, len(at) - 1, 2) if at[i + 1] - at[i] < 12]; at = np.delete(at, [j for i in gap for j in (i, i + 1)])      # a dip of a tenth of a second is inside one breath
    for a, b in zip(at[::2], at[1::2]):
        if not 10 <= b - a <= 250: continue
        y = x[max(0, a * h - h):min(len(x), b * h + 2 * h)].copy(); k = min(len(y) // 4, h); y[:k] *= np.linspace(0, 1, k); y[-3 * k:] *= np.linspace(1, 0, 3 * k) if len(y) > 3 * k else 1; out.append(y)
    return sorted(out, key=lambda y: float(np.sqrt(np.mean(y ** 2))))

def track(total, worst, hush=(), held=(), words=(), take=None, seed=1):
    """His body under a film of `total` seconds: mono samples at SR, to be added to the music bed before the voice goes over it. worst = (from, to) of the worst shot: everything rises to it and is back at
    the start's level at the film's end (the loop joins). hush = [(from, to)]: near silence before a hit, neither heart nor breath. held = [(from, to)]: the breath held before the worst, the heart alone.
    words = [(from, to)] of what is said. take = (samples, their rate) of a man breathing; None = the heart alone."""
    n = int(total * SR); a, b = float(worst[0]), min(float(worst[1]), total); heart, breath = np.zeros(n), np.zeros(n)
    how = lambda t: float(np.interp(t, [0, max(a, 0.01), max(min(b, total - .8), 0.02), max(total - .5, 0.03)], [0.0, 1.0, 1.0, 0.0])); mix = lambda two, h: two[0] + (two[1] - two[0]) * h
    inside = lambda t, spans, before=0.0: any(p - before <= t < q for p, q in spans)
    def put(bus, y, t, db):
        i = int(t * SR); y = y[:max(0, n - i)]; bus[i:i + len(y)] += y * 10 ** (db / 20)
    lub, dub = _thump(64, 44, .2, seed), _thump(78, 52, .16, seed + 1); lub, dub = (y / (np.sqrt(np.mean(y ** 2)) + 1e-9) * BED_RMS for y in (lub, dub)); t = 0.05
    while t < total - .25:
        if not inside(t, hush, .16): put(heart, lub, t, mix(HEART_DB, how(t))); put(heart, dub, t + .0725 * 96 / max(mix(BPM, how(t)), 96), mix(HEART_DB, how(t)) - 4)
        t += 60 / mix(BPM, how(t))
    own = breaths(*take) if take else []; t, k = 0.6, 0
    while own and t < total - .3:
        h = how(t); y = own[min(len(own) - 1, max(0, round(h * (len(own) - 1)) - k % 2))]      # the harder it gets, the harder the breath; two that follow each other are never the same
        v = 1 + .04 * ((k * 3) % 5 - 2); y = np.interp(np.arange(0, len(y) - 1, v), np.arange(len(y)), y)      # and never quite as long as the last time it was heard
        y = y / (np.sqrt(np.mean(y ** 2)) + 1e-9) * BED_RMS; stop = min([p for p, _q in (*hush, *held) if p > t], default=total); y = y[:int(max(0.0, stop - t) * SR)].copy(); f = min(len(y), SR // 50)
        if f and not inside(t, (*hush, *held)): y[-f:] *= np.linspace(1, 0, f); put(breath, y, t, mix(BREATH_DB, h))
        t += mix(EVERY, h) * (1 + .08 * ((k * 5) % 3 - 1)); k += 1
    g = np.ones(n); down = 10 ** (UNDER_WORDS_DB / 20)
    for p, q in words: g[int(max(0, p) * SR):int(max(0, q) * SR)] = down
    if len(words): w = int(.06 * SR); g = np.convolve(np.pad(g, w, "edge"), np.ones(w) / w, "same")[w:-w]
    return (heart + breath) * g

def add(bed, out, worst, hush=(), held=(), words=(), take=BREATH, seed=1):
    """The track laid into a music bed's file (before shortab.mix sets the bed under the voice). `take` = the file of the breath; None = the heart alone. Returns `out`."""
    import soundfile as sf
    x, sr = sf.read(bed, dtype="float64"); y = track(len(x) / sr, worst, hush, held, words, sf.read(take, dtype="float64") if take else None, seed)
    if sr != SR: y = np.interp(np.arange(len(x)) / sr, np.arange(len(y)) / SR, y)
    y = np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)]; sf.write(out, (x + (y[:, None] if x.ndim > 1 else y)).astype(np.float32), sr); return out

def lay(pl, units, bed, out, take=BREATH):
    """The track of a made plan (shorts2.make, before shortab.mix): the worst shot from pl["felt"]["worst"] (counted from 1), the near silence and the held breath from pl["sounds"] (`hush`, `hits`, `hole`), the
    words from the voice's units. Returns the file to mix: `out`, or the bed as it was when the plan names no worst shot."""
    k = int((pl.get("felt") or {}).get("worst") or 0) - 1; sd = pl.get("sounds") or {}; w = next((s for s in pl["shots"] if s["i"] == k), None)
    if w is None: return bed
    hush = ([sd["hush"][:2]] if sd.get("hush") else []) + [(float(h["at"]) - .5, float(h["at"])) for h in sd.get("hits") or []]
    return add(bed, out, (float(w["start"]), float(w["end"])), hush, [sd["hole"]] if sd.get("hole") else [], [(float(u["start"]), float(u["end"])) for u in units or []], take)

def sample(out, seconds=30.0):
    """A film's length of it alone, to listen to: python -m whatifs.bodytrack out.wav"""
    import soundfile as sf
    sf.write(out, np.zeros((int(seconds * SR), 2), np.float32), SR)
    return add(out, out, (seconds * .84, seconds * .97), hush=[(1.5, 2.0)], held=[(seconds * .84 - .9, seconds * .84)])

if __name__ == "__main__":
    import sys
    print(sample(sys.argv[1]))
