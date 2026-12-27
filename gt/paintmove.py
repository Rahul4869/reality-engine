# Painted pictures brought into motion: depth from the picture itself, a hard camera, hits, drawn effects.
# usage: move.py FOLDER_WITH_PICTURES PLAN.json OUT.mp4 [from to]
import sys, json, math, os, subprocess
import numpy as np, cv2
D, PLAN, OUT = sys.argv[1:4]
P = json.load(open(PLAN)); W, H, FPS = P.get('w', 1280), P.get('h', 720), P.get('fps', 25)
T0 = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
T1 = float(sys.argv[5]) if len(sys.argv) > 5 else P['end']
cv2.setNumThreads(4)
SESS = None
def depth(img, name):
    f = os.path.join(D, name + '_depth.png')
    if os.path.exists(f): return cv2.imread(f, 0).astype(np.float32) / 255
    global SESS
    try:
        import onnxruntime as ort
        if SESS is None: SESS = ort.InferenceSession(P['model'], providers=['CPUExecutionProvider'])
        x = cv2.cvtColor(cv2.resize(img, (686, 392), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        x = ((x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).astype(np.float32).transpose(2, 0, 1)[None]
        d = SESS.run(None, {SESS.get_inputs()[0].name: x})[0].squeeze()
        d = (d - d.min()) / (d.max() - d.min() + 1e-6)
        d = cv2.dilate(d, np.ones((5, 5)))            # the near thing keeps its whole outline
        d = cv2.GaussianBlur(cv2.resize(d.astype(np.float32), (img.shape[1], img.shape[0])), (0, 0), P.get('blur', 26))
    except Exception as e:
        print('no depth', name, e); d = np.full(img.shape[:2], .5, np.float32)
    cv2.imwrite(f, (d * 255).astype(np.uint8)); return d
C = {}
def pic(name):
    if name not in C:
        i = cv2.imread(os.path.join(D, name + '.png')); i = cv2.resize(i, (1920, 1080), interpolation=cv2.INTER_LANCZOS4)
        C[name] = (i, depth(i, name))
    return C[name]
def ease(u, k):
    u = min(1, max(0, u))
    return {'lin': u, 'in': u ** 3, 'out': 1 - (1 - u) ** 3, 'io': u * u * (3 - 2 * u), 'snap': 1 - (1 - u) ** 7,
            'back': 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2}[k]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def shot(s, t):
    img, dep = pic(s['pic']); u = (t - s['t0']) / (s['t1'] - s['t0']); keys = s['cam']
    a, b = keys[0], keys[-1]
    for i in range(len(keys) - 1):
        if keys[i][0] <= u <= keys[i + 1][0]: a, b = keys[i], keys[i + 1]; break
    k = ease((u - a[0]) / max(1e-6, b[0] - a[0]), b[5] if len(b) > 5 else 'io')
    cx, cy, z, r = [a[i] + (b[i] - a[i]) * k for i in (1, 2, 3, 4)]
    sh = 0
    for ht, am in s.get('hits', []):
        if t >= ht: sh += am * math.exp(-(t - ht) * 7)
    for f, e, am in s.get('rumble', []):
        if f <= t <= e: sh += am
    n = int(t * FPS)
    rs = np.random.RandomState(n * 7 + 1); cx += (rs.rand() - .5) * sh * .05; cy += (rs.rand() - .5) * sh * .05; r += (rs.rand() - .5) * sh * 2.2
    p = s.get('par', .05) * P.get('soft', .3); px, py = (cx - keys[0][1]) * 1.6 + s.get('drift', 0) * (u - .5), (cy - keys[0][2]) * 1.6; pz = p * (z - keys[0][3])
    ra = abs(math.radians(r)); hw, hh = (.5 * math.cos(ra) + .5 * math.sin(ra) * H / W) / z + .012, (.5 * math.cos(ra) + .5 * math.sin(ra) * W / H) / z + .012
    if hw > .5 or hh > .5: q = max(hw, hh) / .5; z *= q; hw, hh = hw / q, hh / q
    cx, cy = min(1 - hw, max(hw, cx)), min(1 - hh, max(hh, cy))
    c, si = math.cos(math.radians(r)) / z, math.sin(math.radians(r)) / z
    X = (xx - W / 2) / W; Y = (yy - H / 2) / W
    mx = cx + X * c + Y * si; my = cy * H / W + (-X * si + Y * c)
    gx, gy = np.clip(mx * 1920, 0, 1919), np.clip(my * 1920, 0, 1079)
    d = cv2.remap(dep, gx, gy, cv2.INTER_LINEAR) - .45
    mx = mx - d * (px * p * 3 + (mx - cx) * pz * 2.2); my = my - d * (py * p * 3 + (my - cy * H / W) * pz * 2.2)
    o = cv2.remap(img, mx * 1920, my * 1920, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    w = s.get('whip', 0)
    if w and t - s['t0'] < .16:
        L = int(w * (1 - (t - s['t0']) / .16)) | 1
        if L > 2: o = cv2.blur(o, (L, 1) if s.get('dir', 'x') == 'x' else (1, L))
    for ht, am in s.get('hits', []):
        q = t - ht
        if 0 <= q < .045: g = cv2.cvtColor(o, cv2.COLOR_BGR2GRAY); m = g > 110; o = np.zeros_like(o); o[m] = (60, 235, 255) if am > .8 else (255, 255, 255)
        elif .045 <= q < .085 and am > .8: g = cv2.cvtColor(o, cv2.COLOR_BGR2GRAY); o = np.where((g > 110)[..., None], np.uint8([20, 20, 20]), np.uint8([255, 255, 255]))
        if .04 <= q < .5:
            hx, hy = s.get('at', [.5, .5]); hx, hy = int((hx - cx) * z * W + W / 2), int((hy - cy) * z * H + H / 2)
            R = int(40 + 1500 * q); al = 1 - q / .5; l = o.copy(); cv2.circle(l, (hx, hy), R, (170, 245, 255), max(2, int(46 * al)), cv2.LINE_AA); o = cv2.addWeighted(l, .75 * al, o, 1 - .75 * al, 0)
    if s.get('lines'):
        f, e = s['lines']
        if f <= t <= e:
            l = o.copy(); rs = np.random.RandomState((n // 2) * 13)
            for _ in range(46):
                an = rs.rand() * 2 * math.pi; w2 = .004 + rs.rand() * .016; r0 = (.36 + .16 * rs.rand()) * W
                q3 = [(W / 2 + math.cos(an) * r0, H / 2 + math.sin(an) * r0 * .72), (W / 2 + math.cos(an - w2) * W, H / 2 + math.sin(an - w2) * W), (W / 2 + math.cos(an + w2) * W, H / 2 + math.sin(an + w2) * W)]
                cv2.fillPoly(l, [np.int32(q3)], (255, 255, 255), cv2.LINE_AA)
            o = cv2.addWeighted(l, .7, o, .3, 0)
    fl = s.get('flash', 0)
    if fl and t - s['t0'] < .12: a2 = fl * (1 - (t - s['t0']) / .12); o = cv2.addWeighted(o, 1 - a2, np.full_like(o, 255), a2, 0)
    return o
pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
S = P['shots']; last = None
for n in range(int(T0 * FPS), int(T1 * FPS)):
    t = n / FPS; s = next((x for x in S if x['t0'] <= t < x['t1']), None)
    if s and os.path.exists(os.path.join(D, s['pic'] + '.png')): last = shot(s, t)
    elif last is None: last = np.zeros((H, W, 3), np.uint8)
    pr.stdin.write(last.tobytes())
pr.stdin.close(); pr.wait(); print('made', OUT)
