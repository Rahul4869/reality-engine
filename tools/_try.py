import sys, os, json, time, hashlib, math, urllib.request
sys.path.insert(0, os.getcwd())
import numpy as np, cv2, torch
from torch import nn
from torch.nn import functional as F
from whatifs import cloud_smooth as CS, cloud_motion as CM

name = sys.argv[1]; T = time.time(); os.makedirs("out", exist_ok=True)
cap = cv2.VideoCapture("private/" + name + ".mp4"); v = []
while True:
    ok, f = cap.read()
    if not ok: break
    v.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
CS.fetch("."); print("net sha", hashlib.sha256(open(CS.AT, "rb").read()).hexdigest(), os.path.getsize(CS.AT))
net = CS.load(".", "cpu")
d = [float(np.abs(v[i + 1].astype(np.int16) - v[i]).mean()) for i in range(len(v) - 1)]
s = max(range(len(d) - 23), key=lambda a: sum(d[a:a + 24]))
print("fastest from frame", s, "diffs", [round(x, 1) for x in d])
N = round(len(v) * 2.5)
def place(k):
    p = min(k * 24 / 60, len(v) - 1); i = int(p + 1e-6); return i, max(0.0, p - i) if p - i > 1e-4 else 0.0
def u8(x): return (x.clamp(0, 1) * 255).round().byte()[0].permute(1, 2, 0).numpy()
P = CS.Pair(net, 1); made, met = [], []; t0 = time.time(); n = 0
for k in range(N):
    i, t = place(k)
    if t == 0: made.append(v[i]); met.append({"k": k, "i": i, "t": 0}); continue
    P.set(v[i], v[i + 1], i, i + 1); wa, wb, m = P.at(t); made.append(u8(wa * m + wb * (1 - m))); n += 1
    dis = (wa - wb).abs().mean(1)[0]
    small = F.avg_pool2d(dis[None, None], 16)[0, 0]
    met.append({"k": k, "i": i, "t": round(t, 2), "src": round(d[i], 2), "dis": round(float(dis.mean()) * 255, 2), "bad": round(float((dis > 0.15).float().mean()), 4), "block": round(float(small.max()) * 255, 1), "blocks": round(float((small > 0.2).float().mean()), 4)})
print("made", n, "in", round(time.time() - t0, 1), "s")
json.dump(met, open("out/%s_met.json" % name, "w"))
def film(fr, path, fps):
    h, w = fr[0].shape[:2]
    import subprocess
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in fr: p.stdin.write(np.ascontiguousarray(f).tobytes())
    p.stdin.close(); p.wait()
film(made, "out/%s_60.mp4" % name, 60)

def window(a, b, cw, ch):
    """the part of the picture that moves most between source frames a..b"""
    acc = sum(np.abs(v[i + 1].astype(np.int16) - v[i]).sum(2).astype(np.float32) for i in range(a, min(b, len(v) - 1)))
    H, W = acc.shape; S = cv2.boxFilter(acc, -1, (cw, ch), normalize=False)
    S = S[ch // 2:H - ch // 2 + 1, cw // 2:W - cw // 2 + 1]; y, x = np.unravel_index(S.argmax(), S.shape); return int(x), int(y)
def sheet(fr, x, y, cw, ch, path, labels):
    g = np.zeros((3 * ch, 4 * cw, 3), np.uint8)
    for q, f in enumerate(fr[:12]):
        c = f[y:y + ch, x:x + cw].copy(); cv2.putText(c, labels[q], (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 0, 255), 2)
        g[(q // 4) * ch:(q // 4 + 1) * ch, (q % 4) * cw:(q % 4 + 1) * cw] = c
    g[ch::ch, :] = (255, 0, 255); g[:, cw::cw] = (255, 0, 255)
    cv2.imwrite(path, cv2.cvtColor(g, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
def held(k): return v[min(int(k * 0.4 + 1e-6), len(v) - 1)]
# the fastest run of 12 pictures at 60, and the run round the worst disagreement
fast = max(range(int(s * 2.5), min(N - 12, int((s + 24) * 2.5) - 12)), key=lambda a: sum(d[min(int(k * .4), len(d) - 1)] for k in range(a, a + 12)))
worst = max((m for m in met if m["t"]), key=lambda m: m["blocks"] * 100 + m["dis"])["k"]
spots = {"fast": fast, "worst": max(0, min(N - 12, worst - 5))}
for tag, a in spots.items():
    lab = ["%d %s" % (k, "src" if place(k)[1] == 0 else "t%.1f" % place(k)[1]) for k in range(a, a + 12)]
    i0, i1 = int(a * .4), int((a + 11) * .4) + 1
    x, y = window(i0, i1, 416, 360)
    sheet([held(k) for k in range(a, a + 12)], x, y, 416, 360, "out/%s_%s_before.jpg" % (name, tag), lab)
    sheet(made[a:a + 12], x, y, 416, 360, "out/%s_%s_after.jpg" % (name, tag), lab)
    print(tag, a, x, y)

# the way the machine would do it: sharpened to 1920x1080 first, the net on that (its flow on half the size)
urllib.request.urlretrieve(CM.SHARP_URL, "sharp.pth")
body = [nn.Conv2d(3, 64, 3, 1, 1), nn.PReLU(64)]
for _ in range(16): body += [nn.Conv2d(64, 64, 3, 1, 1), nn.PReLU(64)]
sn = nn.Module(); sn.body = nn.ModuleList(body + [nn.Conv2d(64, 48, 3, 1, 1)])
q = torch.load("sharp.pth", map_location="cpu", weights_only=True); sn.load_state_dict(q.get("params", q)); sn.eval()
sharp = {}
def big(i):
    if i not in sharp: sharp[i] = CM.sharpen(sn, [v[i]])[0]
    return sharp[i]
Q = CS.Pair(net, 2)
for tag, a in spots.items():
    t1 = time.time(); fr, before, lab = [], [], []
    for k in range(a, a + 12):
        i, t = place(k); before.append(big(min(int(k * .4 + 1e-6), len(v) - 1))); lab.append("%d %s" % (k, "src" if t == 0 else "t%.1f" % t))
        if t == 0: fr.append(big(i)); continue
        Q.set(big(i), big(i + 1), i, i + 1); wa, wb, m = Q.at(t); fr.append(u8(wa * m + wb * (1 - m)))
    x, y = window(int(a * .4), int((a + 11) * .4) + 1, 312, 260); W, H = 720, 600
    X, Y = min(1920 - W, int(x * 1920 / 832)), min(1080 - H, int(y * 1080 / 480))
    sheet(before, X, Y, W, H, "out/%s_%s_before_hd.jpg" % (name, tag), lab)
    sheet(fr, X, Y, W, H, "out/%s_%s_after_hd.jpg" % (name, tag), lab)
    print(tag, "hd in", round(time.time() - t1, 1))
print("all", round(time.time() - T, 1))
