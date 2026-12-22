"""The whole film. python film.py out.mp4 [scale] [first last]   frames at 30 fps; a clip gives one of its frames per film frame unless rate says more"""
import sys, subprocess, os, numpy as np, cv2
sys.path.insert(0, "code"); av = sys.argv; sys.argv = sys.argv[:1]
import edit as E
from edit import nz, ease, view, vblur, zblur, align, Text, Clip
from shot1 import height, HIT
import fall, fx
F32 = np.float32; FPS = 30; UP = "out/up/f1/%s.mp4"; OLD = "out/up/u1/%s.mp4"
exec(open("code/table.py", encoding="utf-8").read())             # SHOTS, SRC, START, CAPS, ALT, LAST
T0 = {}; n = 0
for k, m in SHOTS: T0[k] = n; n += m
TOTAL = n; LEN = dict(SHOTS)
def smooth(x): x = float(np.clip(x, 0, 1)); return x * x * (3 - 2 * x)
def u8(v): return np.clip(v, 0, 255).astype(np.uint8)
def grey(f, hips=None):                                          # navy webbing becomes the dark grey webbing of the other shots; the shorts stay navy
    g = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); H, S, V = (g[..., i].astype(F32) for i in range(3)); a = np.clip((S - 70) / 45, 0, 1) * np.clip((H - 88) / 6, 0, 1) * np.clip((150 - V) / 30, 0, 1); tight = np.clip((107 - H) / 3, 0, 1); wide = np.clip((119 - H) / 4, 0, 1)
    if hips is None: m = a * tight
    else: y = np.arange(f.shape[0], dtype=F32)[:, None] / f.shape[0]; w = np.clip((hips - y) / .012, 0, 1); m = a * (wide * w + tight * (1 - w))
    m = cv2.GaussianBlur(m, (0, 0), 1.2)[..., None]; l = (f.astype(F32) @ np.array([.2, .5, .3], F32))[..., None] * np.array([1.04, 1, .98], F32); return u8(f * (1 - m) + l * m)
def lips(f, s=.10, lo=119, box=(.2, .8, .15, .75)):                                              # painted violet lips become cold, pale ones
    g = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); H, S = g[..., 0].astype(F32), g[..., 1].astype(F32); m = np.clip((H - lo) / 5, 0, 1) * np.clip((168 - H) / 4, 0, 1) * np.clip((S - 45) / 30, 0, 1); hh, ww = m.shape; bx = np.zeros_like(m); bx[int(box[2] * hh):int(box[3] * hh), int(box[0] * ww):int(box[1] * ww)] = 1; m = cv2.GaussianBlur(m * cv2.GaussianBlur(bx, (0, 0), .02 * ww), (0, 0), 2)[..., None]; q = f.astype(F32); l = (q @ np.array([.2, .5, .3], F32))[..., None]
    c = (l * .80 + 44) * (1 - s) * np.array([1.07, 1.0, .97], F32) + q * s; return u8(q * (1 - m) + c * m)
def move(f, W, H, u, t, z, a, b=None, s=1.0, seed=1, roll=(0, 0), rs=1.6, dxy=.010):
    """one camera: zoom z0->z1, looks at a->b (parts of the picture), shakes with strength s"""
    b = b or a; q = smooth(u); return view(f, W, H, z[0] * (z[1] / z[0]) ** u, a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q, rs * s * nz(t, seed) + roll[0] + (roll[1] - roll[0]) * u, dxy * s * nz(t, seed + 7), dxy * s * nz(t, seed + 13))
ALTX = [a for a, _ in ALT]; ALTY = [b for _, b in ALT]
def alt(t):
    if t < 2.70: return height(t)
    if t >= (TOTAL - 5) / FPS: return height(t - TOTAL / FPS)
    f0 = T0["fall"] / FPS
    if f0 + .12 <= t < f0 + LEN["fall"] / FPS: return max(fall.height(t - f0) - 3, 11)
    return float(np.interp(t, ALTX, ALTY))
class Txt(Text):
    def draw(s, img, t, h, up, cap, age):
        y = .795
        if cap and "@" in cap: cap, y = cap.split("@"); y = float(y)
        img = Text.draw(s, img, t, h, up, None, 9); k = s.k; e = h - 8849
        tag = -8 <= e <= 230 and t < 37.4
        if not cap and not tag: return img
        p = E.Image.fromarray(img[:, :, ::-1]); d = E.ImageDraw.Draw(p, "RGBA"); W, H = p.size
        if tag:                                # the height of Everest slides down past the running number
            yy = int((292 + max(e, 0) * .5) * k); al = int(255 * min(1, (230 - e) / 80)); d.line([(int(58 * k), yy), (int(110 * k), yy)], fill=(255, 255, 255, al), width=max(int(5 * k), 1)); d.text((int(124 * k), yy), "EVEREST 8,849 m", font=s.unit, fill=(255, 255, 255, al), anchor="lm", stroke_width=int(5 * k), stroke_fill=(0, 0, 0, al))
        if cap:
            q = 1 + .16 * max(0, 1 - age / .10); F = s.cap.font_variant(size=int(96 * k * q)); wd = d.textlength(cap, font=F)
            if wd > W * .88: F = s.cap.font_variant(size=int(96 * k * q * W * .88 / wd))
            d.text((W // 2, int(H * y)), cap, font=F, fill=(255, 255, 255, 255), anchor="mm", stroke_width=int(9 * k), stroke_fill=(0, 0, 0, 255))
        return np.asarray(p)[:, :, ::-1]
def main():
    out = av[1]; k = float(av[2]) if len(av) > 2 else 1; a, b = (int(av[3]), int(av[4])) if len(av) > 4 else (0, TOTAL); W, H = int(1080 * k) // 2 * 2, int(1920 * k) // 2 * 2
    C = {q: Clip(p) for q, p in SRC.items()}; A = grey(cv2.imread("out/up/u1/A.png"), .775); Cst = cv2.imread("out/in/C.png"); tx = Txt(k); mem = {}
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-c:v", "libx264", "-crf", "15" if k == 1 else "20", "-preset", "medium", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", out], stdin=subprocess.PIPE)
    yy, xx = np.mgrid[0:H, 0:W].astype(F32); vig = ((xx / W - .5) ** 2 * 1.1 + (yy / H - .5) ** 2 * .9); hc = None
    wn = cv2.resize(np.random.default_rng(5).random((9, 6), F32), (720, 1280), interpolation=cv2.INTER_CUBIC) - .5
    rain, snow, hail = fx.Streaks(W, H, 1), fx.Streaks(W, H, 2, n=(260, 140, 40), ln=(.012, .03, .07), w=(1.6, 2.6, 5)), fx.Hail(n=120, speed=(5, 9), near=.8, far=5.5)
    for i in range(a, b):
        t = i / FPS; q = [s for s, _ in SHOTS if T0[s] <= i][-1]; j = i - T0[q]; u = j / LEN[q]; sh = lambda s, m: m * nz(t, s); post = None
        r = RATE.get(q, 1.0); src = ALIAS.get(q, q); f = C[src].at(int(START[q] + j * r)) if src in C else None; dark = 0.0
        if q == 'blue': f = lips(f, .10, 111, (.3, .72, .42, .72))
        if q == "s1":
            v = view(f, W, H, 1.02, dx=sh(1, .004), dy=0)
            if t >= HIT and t < HIT + .24: v = u8(zblur(v, .16 * (1 - (t - HIT) / .24)))
        elif q == "yank":
            f = grey(f); e = ease(j / 6); off = .30 * (1 - e) - (.055 * np.sin(np.pi * min(max((j - 4) / 6, 0), 1)) if j >= 4 else 0); c = smooth((j - 9) / 11)
            v = view(f, W, H, 1.12 * (720 / 460 / 1.12) ** c, .5 + (372 / 720 - .5) * c, .47 + ((260 + 409) / 1280 - .47) * c, sh(2, 1.8) + 5 * (1 - e), sh(3, .010), off + sh(4, .008)); v = vblur(v, 210 * k * (1 - j / 6) if j < 6 else 0)
        elif q == "inside":
            raw = f; f = grey(f, 2.0).astype(F32); h, w = f.shape[:2]
            m = ((f[..., 2] - f[..., 1] > 95) & (f[..., 2] - f[..., 0] > 70) & (f[..., 2] > 150)); m[: int(h * .40)] = 0; m[int(h * .75):] = 0
            m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
            if m.sum() > 800:
                ys, xs = np.nonzero(m); c = np.array([np.median(xs), np.median(ys)]); hc = c if hc is None or np.hypot(*(c - hc)) > 160 else hc * .5 + c * .5
            beat = (j / FPS * 2.9) % 1; p = np.exp(-((beat - .10) / .05) ** 2) + .6 * np.exp(-((beat - .31) / .055) ** 2)
            if hc is not None:
                R = int(105 * w / 720); x0, y0 = int(hc[0]) - R, int(hc[1]) - R; pt = f[y0:y0 + 2 * R, x0:x0 + 2 * R].copy(); gy, gx = np.mgrid[-R:R, -R:R].astype(F32); rr = np.hypot(gx, gy) / R; g = np.clip(1 - rr, 0, 1) ** 1.2 * .30 * p
                pt = cv2.remap(pt, (gx * (1 - g) + R).astype(F32), (gy * (1 - g) + R).astype(F32), cv2.INTER_LINEAR); pt[..., 2] += 60 * p * np.clip(1 - rr / .8, 0, 1); f[y0:y0 + 2 * R, x0:x0 + 2 * R] = pt
            if j < 11:
                M, inl = align(Cst, raw); Sx = w / 720; a0 = cv2.warpAffine(A, np.array([[M[0, 0] * w / A.shape[1], M[0, 1] * w / A.shape[1], M[0, 2] * Sx], [M[1, 0] * w / A.shape[1], M[1, 1] * w / A.shape[1], M[1, 2] * Sx]]), (w, h), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT_101).astype(F32)
                Y, X = np.mgrid[0:h, 0:w].astype(F32); X = X / w * 928; Y = Y / h * 1664; g = float(np.clip(j / 4, 0, 1)); lum = (a0 @ np.array([.114, .587, .299], F32))[..., None]; hy = 585 * M[1, 1] + M[1, 2] * 1.3; head = 1 / (1 + np.exp((Y - hy) / 16))[..., None]
                ag = a0 * (1 - g) + (lum * .95 + np.array([22, 15, 8], F32)) * g; ag = ag * (1 - head) + a0 * head; Q = float(np.clip((j - 1.5) / 8.0, 0, 1))
                dist = np.hypot((X - 505) / 560, (Y - 1120) / 980) + .10 * cv2.resize(wn, (w, h)); e = np.clip((Q * 1.30 - dist) / .15, 0, 1)[..., None]; f = ag * (1 - e) + f * e + 4 * e * (1 - e) * np.array([95, 75, 50], F32)
            kick = np.exp(-max(j - 26, 0) / 5) * np.sin(max(j - 26, 0) * .9) if j >= 26 else 0
            v = view(u8(f), W, H, 1.0 + .26 * u + .04, .5, .5 + .12 * u, sh(5, 1.5) + 2.4 * kick, sh(6, .009), sh(7, .008) - .035 * kick + (.05 * np.exp(-j / 2.5) * np.cos(j)))
        elif q == "face":
            e = ease(j / 8); v = view(f, W, H, 2.9 * (1.10 / 2.9) ** e, .5, .62 + (.47 - .62) * e, sh(8, 2.6), sh(9, .016), sh(10, .013)); dark = .08
            if j < 6: v = u8(zblur(v, .22 * (1 - j / 6)))
        elif q == "mist":
            v = view(f, W, H, 1.10 + .10 * u, .5, .45, sh(11, 2.4) + 7 * u, sh(12, .013), sh(13, .012) + (-.10 * (1 - ease(j / 5)))); v = vblur(v, 90 * k * (1 - j / 5) if j < 5 else 0); dark = .12 + .28 * u
        elif q in SPECIAL: v, dark, post = SPECIAL[q](f, W, H, u, j, t, k, dict(rain=rain, snow=snow, hail=hail, xx=xx, yy=yy, mem=mem, C=C))
        else:
            p = MOVES[q]; v = move(f, W, H, u, t, p["z"], p["a"], p.get("b"), p.get("s", 1), p.get("seed", 3), p.get("roll", (0, 0))); dark = p.get("dark", 0); e = p.get("enter", 0)
            if e and j < 6: v = vblur(v, e * k * (1 - j / 6))
            if p.get("snow"): v = u8(v + 255 * p["snow"] * snow.at(t))
            if p.get("rain"): v = u8(v + 255 * p["rain"] * rain.at(t, v=p.get("rv", (2.6, 4.2, 7.0))))
        v = v.astype(F32) / 255 * (1 - dark); g = 1.05 if q == "s1" else 1.10; v = np.clip((v - .42) * g + .42, 0, 1); v *= (1 - (.20 if q == "s1" else .50) * vig)[..., None]
        if post is not None: v = post(v)
        gr = cv2.resize(np.random.default_rng(1000 + i).standard_normal((H // 2, W // 2), F32), (W, H)); v += (gr * .014)[..., None]
        if t >= HIT and t < HIT + .034: v = v * .75 + .25
        cp = [(c, t - s) for s, e, c in CAPS if s <= t < e]; v = u8(v * 255); h = alt(t); up = alt(t + 1 / 30) >= h - .01 and HIT <= t < T0['fall'] / FPS
        v = tx.draw(v, t, h, up, cp[0][0] if cp else None, cp[0][1] if cp else 9); ff.stdin.write(np.ascontiguousarray(v).tobytes())
    ff.stdin.close(); ff.wait(); print("frames", b - a, "total", TOTAL, TOTAL / FPS, T0)
if __name__ == "__main__": main()
