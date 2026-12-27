import sys, json, os, subprocess, numpy as np
D, SFX, OUT = sys.argv[1:4]; J = json.load(open(D + '/sound.json')); R = 44100; N = int(J['end'] * R)
def load(p, extra=()):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, *extra, '-f', 'f32le', '-ac', '1', '-ar', str(R), '-'], capture_output=True).stdout
    return np.frombuffer(b, np.float32).copy()
def put(m, a, t, g):
    i = int(t * R); a = a[:max(0, N - i)] * 10 ** (g / 20); m[i:i + len(a)] += a
def norm(a, db): r = np.sqrt((a ** 2).mean() + 1e-9); return a * 10 ** (db / 20) / r
fx = np.zeros(N, np.float32); vo = np.zeros(N, np.float32); mu = np.zeros(N, np.float32)
for n, t, g, l in J['sfx']:
    p = f'{SFX}/{n}.ogg'
    if not os.path.exists(p): p = f'{D}/{n}.ogg'
    if not os.path.exists(p): print('no sound', n); continue
    a = load(p); a = a[:int(l * R)] if l else a[:int(2.5 * R)]
    a = a / (np.abs(a).max() + 1e-6) * .8; k = min(len(a), int(.03 * R)); a[-k:] *= np.linspace(1, 0, k); put(fx, a, t, g)
try:
    from kokoro_onnx import Kokoro; import soundfile as sf
    K = Kokoro('/tmp/m/kokoro.onnx', '/tmp/m/voices.bin')
    for i, v in enumerate(J['voice']):
        w = {'N': 'am_michael', 'hero': 'am_puck', 'grubb': 'am_onyx'}.get(v['who'], 'am_michael'); want = v['t1'] - v['t0']; sp = 1.0
        for _ in range(3):
            s, sr = K.create(v['say'], voice=w, speed=float(np.clip(sp, .7, 1.6)), lang='en-us'); s = np.trim_zeros(s); have = len(s) / sr
            if abs(have - want) < .12: break
            sp *= have / want
        sf.write('/tmp/v.wav', s, sr); a = norm(load('/tmp/v.wav'), -17); put(vo, a, v['t0'], 0); print(v['who'], round(have, 2), 'wanted', round(want, 2))
except Exception as e: print('NO VOICE', e)
for f, a, b, g, skip in J['music']:
    m = load(f'{D}/{f}', ('-ss', str(skip)))[:int((b - a) * R)]; m = m / (np.abs(m).max() + 1e-6); put(mu, m, a, 0)
    env = np.convolve(np.abs(vo), np.ones(R // 8) / (R // 8), 'same'); du = np.where(env > .008, 10 ** (g / 20), 10 ** ((g + 7) / 20)).astype(np.float32); du = np.convolve(du, np.ones(R // 10) / (R // 10), 'same'); mu *= du
import soundfile as sf
sf.write(OUT, np.clip(fx * .8 + vo + mu, -1, 1), R)
