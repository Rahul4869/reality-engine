import sys, os, json, time, hashlib, subprocess
sys.path.insert(0, os.getcwd())
import numpy as np, cv2, torch, urllib.request
from torch import nn
from whatifs import cloud_smooth as CS, cloud_motion as CM

names = sys.argv[1].split("+"); os.makedirs("out", exist_ok=True); tag = sys.argv[2]
def read(n):
    cap = cv2.VideoCapture("private/" + n + ".mp4"); v = []
    while True:
        ok, f = cap.read()
        if not ok: break
        v.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
    return v
v = read(names[0])
if len(names) > 1: v = v[-13:] + read(names[1])[40:53]      # a hard jump in the middle
CS.fetch("."); net = CS.load(".", "cpu")
P = CS.Pairs(net, v, v); at = CS.places(len(v), 60); off = [0.0] * len(at); raw = [None] * len(at); new = []
for k, (i, t) in enumerate(at):
    if t and i + 1 < len(v): new.append(k)
    else: raw[k] = v[i]
t0 = time.time()
for x in range(0, len(new), 4):
    ks = new[x:x + 4]; made, bad = P.between([at[k] for k in ks])
    for k, f, o in zip(ks, CS._u8(made), bad): raw[k] = f; off[k] = o
print("clip", tag, "pictures", len(at), "made in", round(time.time() - t0, 1), "s; off p50 %.3f p90 %.3f p99 %.3f max %.3f" % tuple(np.percentile([off[k] for k in new], [50, 90, 99, 100])), "over", sum(o > CS.OFF_MOST for o in off))
t0 = time.time(); out, held = CS.smooth(net, v, lot=4); print("smooth() in", round(time.time() - t0, 1), "held", held, "of", len(out), "; differs from one-by-one:", max(float(np.abs(out[k].astype(np.int16) - raw[k]).mean()) for k in new if off[k] <= CS.OFF_MOST))
per = {}
for k in new: per.setdefault(at[k][0], []).append(k)
print("off by source pair", {i: round(max(off[k] for k in ks), 2) for i, ks in per.items() if max(off[k] for k in ks) > 0.06})
def size(fr, path, fps, crf):
    h, w = fr[0].shape[:2]
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", str(crf), "-preset", "fast", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in fr: p.stdin.write(np.ascontiguousarray(f).tobytes())
    p.stdin.close(); p.wait(); return os.path.getsize(path)
size(out, "out/%s_60.mp4" % tag, 60, 16)
worst = max(range(len(at)), key=lambda k: off[k]); a = max(0, min(len(at) - 12, worst - 5))
lab = ["%d off%.2f" % (k, off[k]) for k in range(a, a + 12)]
def sheet(fr, path):
    ch, cw = 240, 416; g = np.zeros((3 * ch, 4 * cw, 3), np.uint8)
    for q, f in enumerate(fr):
        c = cv2.resize(f, (cw, ch), interpolation=cv2.INTER_AREA); cv2.putText(c, lab[q], (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 0, 255), 2)
        g[(q // 4) * ch:(q // 4 + 1) * ch, (q % 4) * cw:(q % 4 + 1) * cw] = c
    g[ch::ch, :] = (255, 0, 255); g[:, cw::cw] = (255, 0, 255)
    cv2.imwrite(path, cv2.cvtColor(g, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
sheet(raw[a:a + 12], "out/%s_worst_raw.jpg" % tag); sheet(out[a:a + 12], "out/%s_worst_gated.jpg" % tag)
sheet([v[at[k][0]] for k in range(a, a + 12)], "out/%s_worst_held24.jpg" % tag)
# one second sharpened, as the machine sends it: what a smooth file weighs beside one of 24 (crf 20, the machine's own setting)
urllib.request.urlretrieve(CM.SHARP_URL, "sharp.pth")
body = [nn.Conv2d(3, 64, 3, 1, 1), nn.PReLU(64)]
for _ in range(16): body += [nn.Conv2d(64, 64, 3, 1, 1), nn.PReLU(64)]
sn = nn.Module(); sn.body = nn.ModuleList(body + [nn.Conv2d(64, 48, 3, 1, 1)])
q = torch.load("sharp.pth", map_location="cpu", weights_only=True); sn.load_state_dict(q.get("params", q)); sn.eval()
d = [float(np.abs(v[i + 1].astype(np.int16) - v[i]).mean()) for i in range(len(v) - 1)]
s = max(range(max(1, len(d) - 11)), key=lambda x: sum(d[x:x + 12])); part = v[s:s + 13]
big = CM.sharpen(sn, part); t0 = time.time(); sm, h = CS.smooth(net, part, big, lot=4)
a24 = size(big[:12], "out/s24.mp4", 24, 20); a60 = size(sm[:30], "out/%s_hd60.mp4" % tag, 60, 20)
print("1080p half second: 24 a second %d bytes, 60 a second %d bytes, x%.2f; smooth() there %.1f s held %d" % (a24, a60, a60 / a24, time.time() - t0, h)); os.remove("out/s24.mp4")
