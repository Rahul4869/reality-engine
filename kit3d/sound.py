# SOUND: wind, steps, the shot, the fall, breath: all made here from noise and sines, set to the picture's own seconds; the voice lies on top unchanged.
# python sound.py VOICE.wav OUT.wav
import re
import subprocess
import sys

import numpy as np
import soundfile as sf

SR, LEN = 48000, 31.3
N = int(SR * LEN)
R = np.random.default_rng(5)
mix = np.zeros((N, 2))
HIT, FIRE, STEP = 2.08, 1.93, 0.34


def band(n, lo, hi, soft=0.5):
    """noise between two pitches, soft edges"""
    f = np.fft.rfftfreq(n, 1 / SR)
    s = np.fft.rfft(R.standard_normal(n))
    g = 1 / (1 + (lo / np.maximum(f, 1)) ** (4 * soft * 2)) / (1 + (f / hi) ** (4 * soft * 2))
    x = np.fft.irfft(s * g, n)
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)


def put(x, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i < 0:
        x, i = x[-i:], 0
    x = x[:max(0, N - i)]
    mix[i:i + len(x), 0] += x * gain * np.sqrt((1 - pan) / 2) * 1.414
    mix[i:i + len(x), 1] += x * gain * np.sqrt((1 + pan) / 2) * 1.414


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-np.maximum(0, t - a) / d)


def keys(ks, n=N):
    t = np.arange(n) / SR
    return np.interp(t, [k[0] for k in ks], [k[1] for k in ks])


# the wind in the street; inside the window it is dull and far
out = keys([(0, .8), (1.34, .8), (1.38, .25), (2.03, .25), (2.07, .9), (4.5, 1), (5.04, 1), (5.08, .6), (12.2, .7), (13, 1), (16, 1), (16.4, .7), (19.4, .6), (21.6, .9), (25.6, 1), (28.8, 1.1), (28.9, .3), (31.3, .25)])
slow = 0.75 + 0.35 * np.interp(np.arange(N) / SR, np.arange(40), R.uniform(-1, 1, 40))
for p in (-.6, .6):
    put(band(N, 180, 700) * out * slow, 0, .0065, p)
    put(band(N, 700, 2600) * out * slow ** 2, 0, .0019, p)
put(band(N, 30, 110) * (1.2 - out * .6), 0, .005)


def step(t, g, pan=0.0):
    n = int(.16 * SR)
    put(band(n, 900, 5200) * env(n, .003, .022), t, .060 * g, pan)
    m = int(.10 * SR)
    put(band(m, 1800, 7500) * env(m, .020, .020), t + .035, .030 * g, pan)
    k = np.arange(n) / SR
    put(np.sin(2 * np.pi * (62 + 50 * np.exp(-k * 60)) * k) * env(n, .002, .035), t, .16 * g, pan)


for k in range(1, 7):
    t = HIT - k * STEP
    step(t, .35 if 1.36 < t < 2.04 else 1.0, .15 * (-1) ** k)


def breath(t, d, g, lo=900, hi=3200):
    n = int(d * SR)
    k = np.arange(n) / n
    put(band(n, lo, hi) * np.sin(np.pi * k ** .7) ** 1.5, t, g)


for t in (.10, .44, .78, 1.10):
    breath(t, .24, .018)
# the shot: crack, body, and the houses answering
n = int(2.6 * SR)
k = np.arange(n) / SR
crack = band(n, 900, 12000) * np.exp(-k / .012) * .9 + band(n, 150, 1800) * np.exp(-k / .07) * .55 + np.sin(2 * np.pi * (48 + 70 * np.exp(-k * 30)) * k) * np.exp(-k / .12) * .9
crack = np.tanh(crack * 1.6) * .42
put(crack, FIRE, 1.0)
for d, g, p in ((.13, .22, -.7), (.24, .17, .7), (.41, .13, -.4), (.63, .09, .5), (.95, .05, 0)):
    m = int(.9 * SR)
    put(band(m, 120, 1300) * env(m, .012, .10 + d * .16), FIRE + d, g * .45, p)
# it strikes him, he strikes the ice, he slides
n = int(.25 * SR)
k = np.arange(n) / SR
put(np.tanh(band(n, 90, 900) * env(n, .001, .022) * 1.4) * .5 + np.sin(2 * np.pi * 75 * k) * env(n, .001, .04) * .5, HIT + .005, .42)


def thud(t, g):
    n = int(.4 * SR)
    k = np.arange(n) / SR
    put(np.sin(2 * np.pi * (44 + 45 * np.exp(-k * 35)) * k) * env(n, .002, .07) + band(n, 120, 800) * env(n, .002, .03) * .35, t, g)


thud(HIT + .30, .18)
thud(HIT + .43, .42)
thud(HIT + .56, .20)
n = int(1.5 * SR)
k = np.arange(n) / SR
put(band(n, 700, 4200) * np.minimum(1, k / .05) * np.maximum(0, 1 - k / 1.35) ** 1.6 * (.8 + .3 * np.interp(k, np.arange(60) / 40, R.uniform(-1, 1, 60))), HIT + .42, .050, .2)


def cloth(t, d, g, lo=500, hi=3800):
    n = int(d * SR)
    k = np.arange(n) / n
    r = np.interp(k, np.linspace(0, 1, 14), R.uniform(.2, 1, 14))
    put(band(n, lo, hi) * np.sin(np.pi * k) * r, t, g)


def click(t, g, lo=1800, hi=8000):
    n = int(.06 * SR)
    put(band(n, lo, hi) * env(n, .0005, .007) + band(n, 500, 1500) * env(n, .001, .012) * .5, t, g)


# he wakes: one deep breath in, cloth, out; then up to the ridge of snow
breath(5.36, .42, .060, 1100, 4200)
cloth(5.36, .40, .030)
cloth(5.76, .22, .025)
breath(5.96, .50, .020, 500, 1900)
cloth(6.68, .40, .034)
thud(7.12, .10)
cloth(7.52, .22, .030)
cloth(8.24, .24, .024)
breath(8.55, .5, .014, 500, 1900)
cloth(9.55, .28, .014)
cloth(10.05, .35, .020)
cloth(10.95, .28, .026)
cloth(11.58, .20, .028)
cloth(12.0, .28, .018)
# over the ice: the air goes by
n = int(3.6 * SR)
k = np.arange(n) / n
put(band(n, 220, 1500) * np.sin(np.pi * k) ** 2, 12.7, .042)
put(band(n, 1500, 5000) * np.sin(np.pi * k) ** 3, 12.7, .010)
# the row at the ridge: one goes down, one looks round
cloth(16.78, .22, .022)
cloth(17.16, .18, .018)
cloth(18.0, .25, .014)
cloth(18.82, .20, .022)
# the bag: taken, pulled out of the snow, swung up
cloth(19.42, .26, .018)
cloth(19.70, .12, .045, 300, 2400)
cloth(19.84, .28, .035, 250, 2600)
cloth(20.48, .32, .040, 250, 2600)
thud(20.80, .07)
# he heaves himself up and falls back
cloth(21.56, .36, .030)
breath(21.60, .40, .020, 900, 3000)
thud(22.64, .16)
breath(22.72, .40, .022, 500, 1900)
# the bandage: cloth pulled tight, twice
cloth(23.38, .16, .020)
cloth(23.58, .22, .055, 900, 5200)
breath(23.74, .40, .040, 2600, 7000)
cloth(24.56, .22, .060, 900, 5200)
breath(24.74, .50, .022, 600, 2200)
# up the front of the house, a low note that stops with his last word
n = int(1.7 * SR)
k = np.arange(n) / n
put(band(n, 200, 1300) * np.sin(np.pi * k) ** 2, 25.6, .032)
n = int(4.35 * SR)
k = np.arange(n) / SR
w = np.minimum(1, k / 3.6) ** 2 * np.minimum(1, (4.35 - k) / .05)
put((np.sin(2 * np.pi * 41.2 * k) + .5 * np.sin(2 * np.pi * 61.9 * k + .4 * np.sin(2 * np.pi * .7 * k))) * w, 25.5, .045)
# the bolt: up, back, home, down; the brass on the boards; cheek to the wood
click(28.95, .07)
click(29.09, .09, 1200, 6000)
click(29.37, .08, 1200, 6000)
click(29.51, .07)
for t, g in ((29.78, .020), (29.90, .012), (29.98, .007)):
    n = int(.25 * SR)
    k = np.arange(n) / SR
    put((np.sin(2 * np.pi * 4100 * k) + .6 * np.sin(2 * np.pi * 6730 * k)) * env(n, .0005, .03), t, g, .3)
cloth(29.50, .24, .016, 300, 2000)

voice, sr = sf.read(sys.argv[1], always_2d=True)
assert sr == SR, sr
voice = voice[:N]
if voice.shape[1] == 1:
    voice = np.repeat(voice, 2, 1)
voice = np.vstack([voice, np.zeros((N - len(voice), 2))])
talk = np.convolve(np.abs(voice).max(1), np.ones(4800) / 4800, 'same')
loud = np.sqrt(np.mean(voice[talk > .01] ** 2))
mix *= loud / .10                       # the sounds are set for a voice of 0.10
duck = 1 - .35 * np.clip(talk / (loud * .8), 0, 1)
mix *= duck[:, None]
free = np.clip(.97 - np.abs(voice), .05, 1)
mix = np.clip(mix / free, -1.4, 1.4)
mix = np.where(np.abs(mix) > .7, np.sign(mix) * (.7 + .3 * np.tanh((np.abs(mix) - .7) / .3)), mix) * free
mix *= np.minimum(1, (LEN - np.arange(N) / SR) / .12)[:, None]


# the whole film at the loudness the platform plays: -14, no peak over -1.5 even after the packing (so 2 dB more room here); what stands out is held by a soft hand, 6 ms ahead
def loudness(x):
    sf.write(sys.argv[2], x, SR, subtype='PCM_24')
    t = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', sys.argv[2], '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    t = t[t.rindex('Summary'):]
    return float(re.search(r'I:\s+(-?[\d.]+)', t)[1]), float(re.search(r'Peak:\s+(-?[\d.]+)', t)[1])


def hold(x, top=.66):
    lid = np.full(len(x), top)
    lid[int((FIRE - .02) * SR):int((FIRE + .07) * SR)] = top * .66   # the packing makes the crack of the shot a third louder
    g = np.minimum(1, lid / np.maximum(np.abs(x).max(1), 1e-6))
    w = int(.006 * SR)
    v = np.lib.stride_tricks.sliding_window_view(np.pad(g, (w, w), constant_values=1), 2 * w + 1).min(1)
    k = np.hanning(2 * w + 1)
    return x * np.convolve(np.pad(v, (w, w), mode='edge'), k / k.sum(), 'valid')[:, None]


raw, gain = voice + mix, 1.0
for _ in range(5):
    x = hold(raw * gain)
    now, peak = loudness(x)
    if abs(now + 14) < .15:
        break
    gain *= 10 ** ((-14 - now) / 20)
print('voice', round(float(loud), 4), 'loudness', now, 'peak', peak, 'gain', round(gain, 2), 'sounds under the voice, dB', round(float(20 * np.log10(np.sqrt(np.mean(mix[int(5.9 * SR):int(31 * SR)] ** 2)) / loud)), 1))
