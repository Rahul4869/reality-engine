"""PAINTED PICTURES BROUGHT INTO MOTION: depth out of the picture itself, a hard camera, blows, drawn effects, words lettered by us. See docs/CURRENT/SYSTEM.md."""
# usage: python -m whatifs.paintmove FOLDER PLAN.json OUT.mp4 [part i of n: i n]
# plan: w h fps end model font enc, words {pic: [{text, quad: 4 corners 0..1 from top left clockwise, ink}]}, shots [{pic, t0, t1, cam [[u, x, y, zoom, turn, ease]], hits [[t, strength]], rumble, whip, dir, lines, flash, at, par, drift, stage}]
import bisect, itertools, json, math, os, random, subprocess, sys
import cv2, numpy as np
from whatifs import truecolour as TC

SHEAR, SOFT = .15, 26      # how much the shift may change from pixel to pixel; how soft the depth is, in pixels at 1920
FLASH_LEAST, FLASH_APART_S = 0.8, 1.0      # a blow under this only shakes; two flashes never stand in one second (three in one second can hurt people with epilepsy)
KEEP = 2


def ease(u, k):
    u = min(1, max(0, u))
    return {"lin": u, "in": u ** 3, "out": 1 - (1 - u) ** 3, "io": u * u * (3 - 2 * u), "snap": 1 - (1 - u) ** 7, "back": 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2}[k]


def view(s, u, t, n, asp):
    """Where the camera stands at share u of the shot, second t of the film, frame n: always inside the picture, whatever turn, shake or depth adds."""
    keys = s["cam"]; a, b = keys[0], keys[-1]
    for i in range(len(keys) - 1):
        if keys[i][0] <= u <= keys[i + 1][0]: a, b = keys[i], keys[i + 1]; break
    k = ease((u - a[0]) / max(1e-6, b[0] - a[0]), b[5] if len(b) > 5 else "io"); cx, cy, z, r = [a[i] + (b[i] - a[i]) * k for i in (1, 2, 3, 4)]
    sh = sum(am * math.exp(-(t - ht) * 7) for ht, am in s.get("hits", []) if t >= ht - 1e-6) + sum(am for f, e, am in s.get("rumble", []) if f <= t <= e)
    rs = random.Random(n * 7 + 1); cx += (rs.random() - .5) * sh * .05; cy += (rs.random() - .5) * sh * .05; r += (rs.random() - .5) * sh * 2.2
    p = s.get("par", .05); px, py = (cx - keys[0][1]) * 1.6 + s.get("drift", 0) * (u - .5), (cy - keys[0][2]) * 1.6; h = 1 / asp; z = max(z, 1.0); c, si = abs(math.cos(math.radians(r))), abs(math.sin(math.radians(r)))
    for _ in range(12):      # so near that the turned view with its depth still fits into the picture
        pz = p * (z - keys[0][3]); ex, ey = .5 / z * c + .5 * h / z * si, .5 / z * si + .5 * h / z * c; mx, my = ex + .55 * (abs(px) * p * 3 + ex * abs(pz) * 2.2), ey + .55 * (abs(py) * p * 3 + ey * abs(pz) * 2.2); over = max(mx / .5, my / (.5 * h))
        if over <= 1: break
        z *= over * 1.001
    else: px = py = pz = 0; mx, my = ex, ey
    return {"cx": min(1 - mx, max(mx, cx)), "cy": min(h - my, max(my, cy * h)), "z": z, "r": r, "gx": px * p * 3, "gy": py * p * 3, "gz": pz * 2.2}


def where(v, X, Y, d):
    """The place in the picture (in widths of it) that the point X, Y of the screen shows, d = nearness less 0.45."""
    c, si = math.cos(math.radians(v["r"])) / v["z"], math.sin(math.radians(v["r"])) / v["z"]; x, y = X * c + Y * si, -X * si + Y * c
    return v["cx"] + x - d * (v["gx"] + x * v["gz"]), v["cy"] + y - d * (v["gy"] + y * v["gz"])


def any_font():
    for f in ("fonts/Anton-Regular.ttf", "C:/Windows/Fonts/impact.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(f): return f
    raise SystemExit("no font to letter the notes with")


EDGE, NEAR_LAB, READS = .12, 40, 4.5      # 1 Jan 2027, a loud word of ours: its black edge as a part of its height; a colour so near to the picture behind it is lost there; the least contrast to its edge


def loud_ink(ink, back):
    """The colour (b, g, r) of a loud word: its own, made lighter until it reads against its black edge; white where the picture behind it (back, pixels) has nearly that colour."""
    lum = lambda c: float(np.where(c <= .03928, c / 12.92, ((c + .055) / 1.055) ** 2.4) @ [.0722, .7152, .2126]); c = np.float64(ink) / 255
    for _ in range(20):
        if (lum(c) + .05) / .05 >= READS: break
        c = c + (1 - c) * .1
    lab = lambda x: cv2.cvtColor(np.float32(x).reshape(-1, 1, 3), cv2.COLOR_BGR2LAB).reshape(-1, 3); step = max(1, len(back) // 20000)
    if len(back) and float(np.median(np.linalg.norm(lab(back[::step] / 255.) - lab(c), axis=1))) < NEAR_LAB: return [255, 255, 255]
    return [int(round(255 * x)) for x in c]


def letter(img, w, font):
    """Words on a paper in the picture: as large as the paper bears, laid into its four corners. A loud word of ours ("by": "code") lies on no paper: it has a black edge, and one colour that reads on this picture for as long as it stands."""
    from PIL import Image, ImageDraw, ImageFont
    h0, w0 = img.shape[:2]; q = np.float32([[x * w0, y * h0] for x, y in w["quad"]]); pw = max(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[3])); ph = max(np.linalg.norm(q[3] - q[0]), np.linalg.norm(q[2] - q[1])); k = max(1.0, 900 / pw); W, H = int(pw * k), int(ph * k)
    t = w["text"].split(); best = None
    lines = [w["text"].split("\n")] if "\n" in w["text"] else [[" ".join(t[a:b]) for a, b in zip((0, *c), (*c, len(t)))] for m in range(min(4, len(t))) for c in itertools.combinations(range(1, len(t)), m)]
    for ls in lines:
        f = ImageFont.truetype(font, 200); wide = max(f.getlength(x) for x in ls); a, dn = f.getmetrics(); size = 200 * min(W * .86 / wide, H * .86 / ((a + dn) * .86 * len(ls)))
        if best is None or size > best[0]: best = (size, ls)
    f = ImageFont.truetype(font, max(8, int(best[0]))); pic = Image.new("L", (W, H), 0); d = ImageDraw.Draw(pic); step = H * .86 / len(best[1]) if best[0] * 1.6 * len(best[1]) > H * .86 else best[0] * 1.3; y0 = H / 2 - step * (len(best[1]) - 1) / 2
    lay = lambda p: cv2.warpPerspective(np.asarray(p), cv2.getPerspectiveTransform(np.float32([[0, 0], [W, 0], [W, H], [0, H]]), q), (w0, h0), flags=cv2.INTER_AREA)[..., None].astype(np.float32) / 255; ink = w.get("ink", [28, 15, 23])
    if w.get("by") == "code":
        if not w.get("fill"): x0, y1 = np.maximum(0, q.min(0).astype(int)); x1, y2 = q.max(0).astype(int); w["fill"] = loud_ink(ink, img[y1:y2, x0:x1].reshape(-1, 3))      # chosen on its first picture and kept: a colour that jumps is a flicker
        cap = -ImageFont.truetype(font, max(8, int(best[0]))).getbbox("H", anchor="ls")[1]; back = Image.new("L", (W, H), 0); e = ImageDraw.Draw(back)
        for i, x in enumerate(best[1]): e.text((W / 2, y0 + i * step), x, font=f, fill=255, anchor="mm", stroke_width=max(2, int(round(EDGE * cap))))
        img = img * (1 - lay(back)); ink = w["fill"]
    for i, x in enumerate(best[1]): d.text((W / 2, y0 + i * step), x, font=f, fill=255, anchor="mm")
    m = lay(pic); return (img * (1 - m) + np.float32(ink) * m).astype(np.uint8)


class Film:
    def __init__(s, folder, plan):
        s.D, s.P = folder, plan; s.W, s.H, s.fps = plan.get("w", 1920), plan.get("h", 1080), plan.get("fps", 25); s.C, s.lacks, s.flat, s.S, s.cap = {}, {}, [], None, (None, None, -1); s.k = s.W / 1280
        s.shots = plan["shots"]; s.f0 = [round(x["t0"] * s.fps) for x in s.shots]; s.end = round(plan["end"] * s.fps); s.yy, s.xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32); s.X, s.Y = (s.xx - s.W / 2) / s.W, (s.yy - s.H / 2) / s.W; s.last = np.zeros((s.H, s.W, 3), np.uint8)
        s.flash, last = {}, -1e9
        for f, kind in sorted([(round(t * s.fps), "blow") for x in s.shots for t, am in x.get("hits", []) if am >= FLASH_LEAST] + [(f, "white") for x, f in zip(s.shots, s.f0) if x.get("flash")]):
            if f > 0 and f - last >= FLASH_APART_S * s.fps: s.flash[f] = kind; last = f      # the first frame stands as the film's still: no flash on it

    def part(s, i, n): return round(s.end * i / n), round(s.end * (i + 1) / n)

    def depth(s, img, name):
        f = os.path.join(s.D, name + "_depth.png")
        if os.path.exists(f): return cv2.resize(cv2.imread(f, 0), (img.shape[1], img.shape[0])).astype(np.float32) / 255
        try:
            import onnxruntime as ort
            if s.S is None: s.S = ort.InferenceSession(s.P["model"], providers=["CPUExecutionProvider"])
            x = cv2.cvtColor(cv2.resize(img, (686, 392), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB).astype(np.float32) / 255; x = ((x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).astype(np.float32).transpose(2, 0, 1)[None]
            d = s.S.run(None, {s.S.get_inputs()[0].name: x})[0].squeeze(); d = (d - d.min()) / (d.max() - d.min() + 1e-6); d = cv2.dilate(d, np.ones((5, 5))); d = cv2.GaussianBlur(cv2.resize(d.astype(np.float32), (img.shape[1], img.shape[0])), (0, 0), 5)
        except Exception as e: print("no depth", name, repr(e)[:200]); s.flat.append(name); return np.full(img.shape[:2], .45, np.float32)
        cv2.imwrite(f, (d * 255).astype(np.uint8)); return d

    def pic(s, name):
        if not name: return None      # a view that has only its ready clip
        if name not in s.C:
            i = cv2.imread(os.path.join(s.D, name + ".png"))
            if i is None: return None
            h, w = i.shape[:2]; a = s.W / s.H      # cut to the screen's shape round its middle, never pressed
            if w / h > a: c = int(h * a); i = i[:, (w - c) // 2:(w - c) // 2 + c]
            else: c = int(w / a); i = i[(h - c) // 2:(h - c) // 2 + c]
            if i.shape[1] < s.W: i = cv2.resize(i, (s.W, s.H), interpolation=cv2.INTER_LANCZOS4)
            i = np.ascontiguousarray(i); d = cv2.GaussianBlur(s.depth(i, name), (0, 0), SOFT * i.shape[1] / 1920)
            for w in (s.P.get("words") or {}).get(name, []): i = letter(i, w, s.P.get("font") or any_font())
            while len(s.C) >= KEEP: s.C.pop(next(iter(s.C)))
            s.C[name] = (i, d)
        return s.C[name]

    def stage(s, name, k):
        f = os.path.join(s.D, name)
        if s.cap[0] != name or s.cap[2] >= k: s.cap = (name, cv2.VideoCapture(f), -1)
        n, c, at = s.cap; got = None
        while at < k:
            ok, g = c.read()
            if not ok: break
            got, at = g, at + 1
        if got is not None and TC.shifted(f): got = TC.seen(got)
        s.cap = (n, c, at if got is not None else -1 if at < 0 else at)
        return None if got is None else cv2.resize(got, (s.W, s.H))

    def maps(s, v, dep, IW):
        """The place in the picture each point of the screen shows. THE LAW OF THE WHOLE THING: from one screen pixel to the next the shift by depth changes by SHEAR of a pixel at most, else a face gets a second nose; where the camera asks for more, all depth of that frame grows less."""
        x0, y0 = where(v, s.X, s.Y, 0); d = cv2.remap(dep, x0 * IW, y0 * IW, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - .45
        gx, gy = where(v, s.X, s.Y, d); k = s.W * v["z"]; most = max(float(np.abs(np.diff(m, axis=i)).max()) for m in ((gx - x0) * k, (gy - y0) * k) for i in (0, 1))
        return (gx, gy) if most <= SHEAR else (x0 + (gx - x0) * (SHEAR / most), y0 + (gy - y0) * (SHEAR / most))

    def frame(s, n):
        i = max(0, bisect.bisect_right(s.f0, n) - 1); x = s.shots[i]; a, b = s.f0[i], s.f0[i + 1] if i + 1 < len(s.f0) else s.end; p = s.pic(x["pic"]); t, dt = n / s.fps, (n - a) / s.fps
        if p is None:
            g = s.stage(x["stage"], n - a) if x.get("stage") and os.path.exists(os.path.join(s.D, x["stage"])) else None
            if g is not None: s.last = g
            elif not (x.get("stage") and s.cap[0] == x["stage"] and s.cap[2] >= 0): s.lacks.setdefault(x["pic"] or f"no picture at {round(a / s.fps, 2)} s", round(a / s.fps, 2))
            return s.last
        img, dep = p; IW = img.shape[1]; v = view(x, (n - a) / max(1, b - a), t, n, s.W / s.H); gx, gy = s.maps(v, dep, IW)
        o = cv2.remap(img, gx * IW, gy * IW, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); w = x.get("whip", 0) * s.k
        if w and dt < .16 and n:
            L = int(w * (1 - dt / .16)) | 1
            if L > 2: o = cv2.blur(o, (L, 1) if x.get("dir", "x") == "x" else (1, L))
        for f, kind in ((f, s.flash.get(f)) for f in (n, n - 1)):
            if kind == "blow": m = cv2.cvtColor(o, cv2.COLOR_BGR2GRAY) > 110; o = np.where(m[..., None], np.uint8([60, 235, 255] if f == n else [20, 20, 20]), np.uint8([0, 0, 0] if f == n else [255, 255, 255])); break
        for ht, am in x.get("hits", []):
            q = (n - round(ht * s.fps)) / s.fps
            if .035 <= q < .5:
                hx, hy = x.get("at", [.5, .5]); X, Y = hx - v["cx"], hy * s.H / s.W - v["cy"]; c, si = math.cos(math.radians(v["r"])) * v["z"], math.sin(math.radians(v["r"])) * v["z"]; at = int((X * c - Y * si) * s.W + s.W / 2), int((X * si + Y * c) * s.W + s.H / 2); al = (1 - q / .5) * min(1, .35 + am)
                l = o.copy(); cv2.circle(l, at, int((40 + 1500 * q) * s.k), (170, 245, 255), max(2, int(46 * al * s.k)), cv2.LINE_AA); o = cv2.addWeighted(l, .75 * al, o, 1 - .75 * al, 0)
        if x.get("lines") and x["lines"][0] <= t <= x["lines"][1] and n:
            l = o.copy(); rs = random.Random((n // 2) * 13); W, H = s.W, s.H
            for _ in range(46):
                an = rs.random() * 2 * math.pi; w2 = .004 + rs.random() * .016; r0 = (.36 + .16 * rs.random()) * W; cv2.fillPoly(l, [np.int32([(W / 2 + math.cos(an) * r0, H / 2 + math.sin(an) * r0 * .72), (W / 2 + math.cos(an - w2) * W, H / 2 + math.sin(an - w2) * W), (W / 2 + math.cos(an + w2) * W, H / 2 + math.sin(an + w2) * W)])], (255, 255, 255), cv2.LINE_AA)
            o = cv2.addWeighted(l, .7, o, .3, 0)
        if x.get("flash") and s.flash.get(a) == "white" and dt < .12: k = x["flash"] * (1 - dt / .12); o = cv2.addWeighted(o, 1 - k, np.full_like(o, 255), k, 0)
        s.last = o; return o


def film(folder, plan, out, part=None):
    """The film, or its part (i, n), written to out. A shot's "pic" may be None or a picture that never came: its ready clip "stage" (a file of the folder or a whole path) stands in; without one the shot is named in "lacks"."""
    F = Film(folder, plan); a, b = F.part(*part) if part else (0, F.end); cv2.setNumThreads(4)
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{F.W}x{F.H}", "-r", str(F.fps), "-i", "-", "-vf", TC.CODED, *plan.get("enc", ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17"]), *TC.TAGS, "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for n in range(a, b): pr.stdin.write(F.frame(n).tobytes())
    pr.stdin.close(); return {"code": pr.wait(), "frames": [a, b], "lacks": F.lacks, "flat": sorted(set(F.flat)), "flashes": sorted(F.flash)}


if __name__ == "__main__":
    D, PLAN, OUT = sys.argv[1:4]; r = film(D, json.load(open(PLAN, encoding="utf-8")), OUT, (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else None); json.dump(r, open(OUT + ".json", "w"))
    print("made", OUT, r["frames"], "lacks", r["lacks"] or "nothing", "; no depth", r["flat"] or "none"); sys.exit(r["code"] or (3 if r["lacks"] else 0))
