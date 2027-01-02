"""First minute (2 Jan): every shot fall has its crack, loud and never under the voice; the street never dies; who is heard by radio sounds like a radio.
prep(cues) before film(); finish(mix, voice, cues) after lay()."""
import numpy as np
import sounds as S

SR = S.SR
FALLS = ('fall_shot', 'fall_reach', 'fall_fwd', 'fall_standing')
SHOTS_ = ('fire', 'fire_clean')
RADIO = [(54.92, 55.90), (56.81, 57.75), (58.06, 59.42), (60.27, 62.95), (63.04, 64.55), (64.67, 66.55)]   # seconds of the spoken lines that come by radio

for d in ('fall_reach', 'fall_fwd'):
    S.SOUNDS.setdefault(d, S.SOUNDS['fall_shot'])
S.SOUNDS['toss'] = [x for x in S.SOUNDS['toss'] if x[1] != 'crack']     # the shot at the snowball too
S.SOUNDS['fire_clean'] = []          # the crack is laid by finish()
S.SOUNDS['fire'] = [x for x in S.SOUNDS['fire'] if x[1] != 'crack']


def cracks(cues):
    at = [c['t'] for c in cues if c.get('deed') in SHOTS_]
    for c in cues:
        if c.get('deed') in FALLS and not any(abs(c['t'] - a) < 0.35 for a in at):
            at.append(max(0.0, c['t'] - 0.05))
    at += [c['t'] + 1.7 for c in cues if c.get('deed') == 'toss']
    return sorted(at)


def one_crack(seed):
    m = S.Maker(seed)
    x = S.crack(m, None, 1).astype(float)
    x = x / max(1e-6, np.abs(x).max())
    x = np.tanh(x * 2.6) / np.tanh(2.6)                              # more body under the same peak
    out = np.zeros(len(x) + int(1.0 * SR))
    out[:len(x)] += x
    for d, g, lp in ((.13, .30, 9), (.27, .20, 15), (.46, .13, 24), (.74, .08, 34)):     # the walls of the street give it back, duller each time
        y = np.convolve(x, np.ones(lp) / lp, 'same')
        out[int(d * SR):int(d * SR) + len(y)] += y * g
    return out.astype(np.float32)


def noise(n, lo, hi, rng):
    f = np.fft.rfftfreq(n, 1 / SR)
    h = (f / max(lo, 1)) ** 4 / (1 + (f / max(lo, 1)) ** 4) / (1 + (f / hi) ** 4)
    return np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * h, n)


def street(n, rng):
    """wind that breathes, and far off iron that knocks against iron"""
    t = np.arange(n) / SR
    w = noise(n, 120, 900, rng)
    w *= 1 + 0.22 * np.sin(2 * np.pi * t / 5.3) + 0.12 * np.sin(2 * np.pi * t / 2.1 + 1)
    w /= np.sqrt(np.mean(w ** 2))
    u = 1.6
    while u < n / SR - 1.5:
        k = np.arange(int(1.1 * SR)) / SR
        f0 = rng.uniform(280, 520)
        c = sum(np.sin(2 * np.pi * f0 * r * k) * np.exp(-k / (0.35 / (1 + i))) / (1 + i) for i, r in enumerate((1, 2.76, 5.4)))
        i = int(u * SR)
        w[i:i + len(c)] += c * rng.uniform(0.7, 1.2)
        u += rng.uniform(3.5, 7.0)
    return w


def radio(voice, rng):
    v = voice.copy()
    for a, b in RADIO:
        i, j = int((a - 0.04) * SR), min(len(v), int((b + 0.05) * SR))
        if i >= len(v):
            continue
        x = v[i:j].mean(1).astype(float)
        f = np.fft.rfftfreq(len(x), 1 / SR)
        h = (f / 450) ** 6 / (1 + (f / 450) ** 6) / (1 + (f / 2900) ** 8)
        y = np.fft.irfft(np.fft.rfft(x) * h, len(x))
        g = np.sqrt(np.mean(x ** 2)) / max(1e-9, np.sqrt(np.mean(y ** 2)))
        y = np.tanh(y * g * 3.0) / 3.0
        y += noise(len(x), 1200, 4000, rng) * 0.006
        v[i:j] = y[:, None].astype(np.float32)
        for at in (i - int(0.03 * SR), j):
            k = np.arange(int(0.025 * SR))
            c = noise(len(k), 900, 5000, rng) * np.exp(-k / SR / 0.004)
            c *= 0.22 / max(1e-9, np.abs(c).max())
            if 0 <= at < len(v) - len(c):
                v[at:at + len(c)] += c[:, None].astype(np.float32)
    return v


def finish(mix, voice, cues, seed=11):
    rng = np.random.default_rng(seed)
    n = len(mix)
    vo = np.zeros((n, 2), np.float32)
    vo[:min(n, len(voice))] = voice[:n]
    rest = mix - vo
    vr = radio(vo, rng)
    loud = S.talking(vo)[0]
    bed = street(n, rng)
    bed *= loud * S.db(-20.5) / np.sqrt(np.mean(bed ** 2))
    at = cracks(cues)
    duck = np.ones(n)
    shots = np.zeros((n, 2), np.float32)
    for k, t in enumerate(at):
        i = int(t * SR)
        a, b = max(0, i - int(0.012 * SR)), min(n, i + int(0.25 * SR))
        duck[a:b] = S.db(-4)
        r = int(0.05 * SR)
        duck[b:min(n, b + r)] = np.linspace(S.db(-4), 1, r)[:max(0, min(n, b + r) - b)]
        x = one_crack(seed + k)[:max(0, n - i)]
        shots[i:i + len(x)] += (x * 0.93)[:, None]
        duck_rest = slice(i, min(n, i + int(0.12 * SR)))
        rest[duck_rest] *= 0.5
    out = vr * duck[:, None].astype(np.float32) + rest + bed[:, None].astype(np.float32) + shots
    peak = np.abs(out)
    # the ceiling: send.sh lifts by 5.9 dB afterwards and the end may not pass -1 dB
    need = np.minimum(1.0, 0.42 / np.maximum(peak.max(1), 1e-9))
    w = int(0.004 * SR)
    low = np.lib.stride_tricks.sliding_window_view(np.pad(need, (w, w), mode='edge'), 2 * w + 1).min(1)
    g = np.convolve(np.pad(low, (w, w), mode='edge'), np.ones(2 * w + 1) / (2 * w + 1), 'valid')
    out = np.clip(out * g[:, None], -0.42, 0.42).astype(np.float32)
    shots = (shots * g[:, None]).astype(np.float32)
    vr = (vr * g[:, None]).astype(np.float32)
    # measured: at each crack, and between the words
    rms = lambda x: float(20 * np.log10(np.sqrt(np.mean(np.asarray(x, float) ** 2)) + 1e-9))
    on = S.talking(vo)[1]
    lv = S.level(S.heard(out))
    gap = lv[:len(on)][~on[:len(lv)]]
    rep = {'voice_db': round(float(20 * np.log10(loud)), 1),
           'cracks': [(round(t, 2), 'peak', round(float(20 * np.log10(np.abs(out[int(t * SR):int((t + .1) * SR)]).max() + 1e-9)), 1), 'crack_rms', round(rms(shots[int(t * SR):int((t + .1) * SR)]), 1),
                       'voice_rms_there', round(rms((vr * duck[:, None])[int(t * SR):int((t + .1) * SR)]), 1)) for t in at],
           'between_words_db_under_voice': {'usual': round(float(20 * np.log10(np.median(gap) / loud)), 1), 'lowest': round(float(20 * np.log10(gap.min() / loud)), 1)},
           'peak_db': round(float(20 * np.log10(np.abs(out).max())), 2)}
    return out, rep
