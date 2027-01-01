"""eye.py: looks at a painting by itself and writes who is where: figures, their joints, what hangs loose on them, their faces. No hand-placed point.
Step 1 an open picture-reading model (Qwen3-VL, Apache-2.0, run by ollama on the machine itself) names every figure and points at its joints in its own crop.
Step 2 the program sets the points right by the painting: the ball of the head by its outline, eyes, brows and mouth by their ink.
python eye.py OUT.json PAINTING.png ... ; the pictures never leave the machine."""
import sys, os, json, base64, time, math, re, urllib.request, numpy as np, cv2
MODEL = os.environ.get("EYE", "qwen3-vl:8b-instruct"); VW, VH = 1280, 720
def ask(prompt, im, schema, n=1400):
    b = base64.b64encode(cv2.imencode(".jpg", im, [1, 93])[1].tobytes()).decode(); q = dict(model=MODEL, stream=False, format=schema, options=dict(temperature=0, num_predict=n, num_ctx=6144), messages=[dict(role="user", content=prompt, images=[b])])
    r = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps(q).encode(), {"Content-Type": "application/json"}); return json.loads(json.loads(urllib.request.urlopen(r, timeout=1500).read())["message"]["content"])
PT = dict(type="array", items=dict(type="integer"), minItems=2, maxItems=2); BOX = dict(PT, minItems=4, maxItems=4)
WHO = dict(type="object", properties=dict(figures=dict(type="array", maxItems=7, items=dict(type="object", properties=dict(name=dict(type="string"), kind=dict(type="string", enum=["person", "giant", "giant hand or fist", "animal"]), seen_from=dict(type="string", enum=["front", "back", "side"]), bbox_2d=BOX), required=["name", "kind", "seen_from", "bbox_2d"]))), required=["figures"])
ASK1 = "This is one painting of a drawn film. List every important figure that could act in it (people, giants, animals, or a giant hand or fist that enters the picture alone). Not the tiny crowd far away, not objects. For each: a short name, its kind, from where it is seen, and its bounding box bbox_2d [x1,y1,x2,y2] in coordinates from 0 to 1000 that holds the whole figure from top to toe with everything it wears."
JN = ["head_top", "chin", "neck", "belly", "left_shoulder", "left_elbow", "left_wrist", "left_hand", "right_shoulder", "right_elbow", "right_wrist", "right_hand", "left_hip", "left_knee", "left_ankle", "left_toe", "right_hip", "right_knee", "right_ankle", "right_toe"]
NUL = dict(anyOf=[PT, dict(type="null")])
PARTS = dict(type="object", properties=dict(**{k: NUL for k in JN}, loose=dict(type="array", maxItems=5, items=dict(type="object", properties=dict(what=dict(type="string"), fixed_end=PT, free_end=PT), required=["what", "fixed_end", "free_end"]))), required=JN + ["loose"])
ASK2 = "The picture shows {name} (seen from {seen}). Point at the joints of THIS figure so that it can be animated like a puppet. Coordinates [x,y] from 0 to 1000 in this picture. Left and right mean the side of the PICTURE, not of the figure: left_ is the arm or leg nearer to the left edge. A hand point is the middle of the hand, a toe point the tip of the shoe. A joint hidden under cloth: guess where it is inside. A joint outside the picture: null. Then loose: everything that hangs or flies free on this figure (coat tail, cape, hood, braid, beard, hair), each with the point where it is fixed and the point of its free end."
def crop(im, b, m=.10):
    h, w = im.shape[:2]; bw, bh = b[2] - b[0], b[3] - b[1]; x0, y0, x1, y1 = [int(v) for v in (max(0, b[0] - m * bw), max(0, b[1] - m * bh), min(w, b[2] + m * bw), min(h, b[3] + m * bh))]; c = im[y0:y1, x0:x1]; k = 960 / max(c.shape[:2]); return cv2.resize(c, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA), (x0, y0, x1, y1)
def ball(im, top, chin):
    """the head as a circle: the ring that lies best on edges, searched around the guess (pixels)"""
    g = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (0, 0), 1.6).astype(np.float32); c0 = (np.float64(top) + chin) / 2; r0 = max(8., np.hypot(*(np.float64(chin) - top)) / 2); th = np.linspace(0, 2 * math.pi, 96, endpoint=False); C, S = np.cos(th), np.sin(th); best = (-1e9, None); gx, gy = cv2.Sobel(g, 5, 1, 0), cv2.Sobel(g, 5, 0, 1)
    for step, n, rs in ((.10, 4, np.linspace(.78, 1.28, 11)), (.025, 4, np.linspace(.94, 1.06, 7))):
        cc, rr = (c0, r0) if best[1] is None else (np.float64(best[1][:2]), best[1][2]); best = (-1e9, best[1])
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                for q in rs:
                    r = rr * q; cx, cy = cc[0] + i * step * r0, cc[1] + j * step * r0; X, Y = (cx + r * C).astype(np.float32)[None], (cy + r * S).astype(np.float32)[None]; e = np.abs(cv2.remap(gx, X, Y, 1)[0] * C + cv2.remap(gy, X, Y, 1)[0] * S); v = np.minimum(e, np.percentile(e, 80) + 1).mean() + .5 * np.percentile(e, 30) - 26 * ((cx - c0[0]) ** 2 + (cy - c0[1]) ** 2) / r0 ** 2 - 40 * abs(r / r0 - 1.03)
                    if v > best[0]: best = (v, (cx, cy, r))
    return best[1]
def features(im, c):
    """eyes, brows, mouth by their ink inside the ball (pixels) -> face dict or None. A brow or a lid that lies on an eye is parted from it: where the ink stands higher than the stroke is thick, there is the eye."""
    cx, cy, r = c; h, w = im.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]; rad = np.hypot(xx - cx, yy - cy) / r; q = im.astype(np.float32).mean(2); 
    if (rad < .9).sum() < 200: return None
    lum = np.percentile(q[rad < .7], 65)
    if lum < 75: return None                      # the back of a dark head
    A = math.pi * r * r; E, B, M, LID = [], [], [], []
    def blobs(th, lim, lo):
        n, lb, st, _ = cv2.connectedComponentsWithStats(((q < lum * th) & (rad < lim)).astype(np.uint8))
        for i in range(1, n):
            if lo * A < st[i, 4] < .12 * A: yield (lb == i).astype(np.uint8), st[i]
    def shape(m):
        cs = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)[:, 0].astype(np.float32); (x, y), (p, s_), ang = cv2.minAreaRect(cs); L, T = max(p, s_), max(1., min(p, s_)); ang = ang if p < s_ else ang - 90; ang = (ang + 90) % 180 - 90; return dict(x=x, y=y, L=L, T=T, ang=ang, a=float(m.sum()), cs=cs, fill=float(m.sum()) / max(L * T, 1), rad=math.hypot(x - cx, y - cy) / r)
    def dark(m): return np.median(q[m > 0]) < .27 * lum
    def isbrow(o): return o["L"] / o["T"] > 1.7 and .10 * r < o["L"] < .95 * r and o["T"] < .30 * r
    for m, st in blobs(.5, .99, .0015):
        o = shape(m); 
        if len(o["cs"]) < 6: continue
        if abs(o["ang"]) < 56 and 1.2 < o["L"] / o["T"] < 4.8 and .66 < o["fill"] < .93 and .045 * r < o["T"] < .34 * r and .1 * r < o["L"] < .74 * r and o["rad"] < .93 and dark(m): E.append(o); continue
        x0, x1 = st[0], st[0] + st[2]; col = m[:, x0:x1] > 0; ln = col.sum(0).astype(float); top = np.where(ln > 0, col.argmax(0), 0).astype(float); T = np.percentile(ln[ln > 0], 22); tall = ln > max(1.7 * T, T + .05 * r); run = []
        for i, v in enumerate(tall):
            if v and (not run or i - run[-1][1] > 2): run.append([i, i])
            elif v: run[-1][1] = i
        run = [a for a in run if a[1] - a[0] > .05 * r]
        if run and st[2] > .16 * r:
            a, b = max(run, key=lambda v: v[1] - v[0]); wd = b - a + 1
            if wd < .85 * st[2] or T < .6 * ln.max():
                X = np.arange(len(ln)); ok = (ln > 0) & ((X < a - 1) | (X > b + 1)); fit = np.polyfit(X[ok], top[ok], 1) if ok.sum() > 4 else [0, np.median(top)]; tp = np.where((X >= a) & (X <= b), np.maximum(top, np.polyval(fit, X) - .3 * T), top); bm = np.zeros_like(m); em = np.zeros_like(m); Y = np.arange(h)[:, None]; inb = (Y >= tp - 1) & (Y <= tp + 1.12 * T); bm[:, x0:x1] = (col & inb) ; em[:, x0:x1] = col & ~inb & (X >= a - 1) & (X <= b + 1)
                if em.sum() > .002 * A and dark(em) and np.hypot(x0 + (a + b) / 2 - cx, np.where(em.any(1))[0].mean() - cy) < .93 * r and wd < .36 * r:
                    e = shape(em); ew = float(wd); bot = float(np.where(em.any(1))[0].max()); tp_ = float(np.mean(tp[a:b + 1])); eh = max(bot - tp_, 1.25 * ew); ok_ = np.where(em.any(0))[0]; low = np.where(em[int(max(0, bot - .18 * eh)):int(bot) + 1].any(0))[0].mean(); up = (ok_.min() + ok_.max()) / 2; an = math.degrees(math.atan2(up - low, eh * .4)) if eh > 0 else 0; E.append(dict(x=x0 * 0 + float(up), y=bot - eh / 2, L=eh, T=ew, ang=float(np.clip(an, -24, 24)), a=float(em.sum()) * 1.2, rad=math.hypot(up - cx, bot - eh / 2 - cy) / r)); l = shape(bm); l["slope"] = float(fit[0]); (LID if T < .075 * r else B).append(l); continue
        if isbrow(o) and dark(m) and o["y"] < cy + .3 * r: B.append(o)
    def pair(a, b): return abs(a["y"] - b["y"]) / r * 1.2 + abs(math.log(a["a"] / b["a"])) * .35 + abs(a["ang"] - b["ang"]) / 90 + (2 if abs(a["x"] - b["x"]) < .16 * r else 0)
    if len(E) >= 2:
        t = min(((a, b) for i, a in enumerate(E) for b in E[i + 1:]), key=lambda t: pair(*t)); E = list(t) if pair(*t) < 1.6 else [max(E, key=lambda o: o["a"])]
    if not E: return None
    E = sorted(E, key=lambda o: o["x"]); ey = float(np.mean([o["y"] for o in E])); ex = float(np.mean([o["x"] for o in E])); hh = np.mean([o["L"] for o in E]); B = [o for o in B if ey - 1.1 * r < o["y"] < ey + .1 * hh and o["y"] > cy - 1.0 * r]
    B = sorted(sorted(B, key=lambda o: min(abs(o["x"] - e["x"]) + abs(o["y"] - e["y"] + .7 * hh) for e in E))[:2], key=lambda o: o["x"])
    for m, st in blobs(.66, .84, .0004):
        o = shape(m); y0, y1 = st[1], st[1] + st[3]
        if o["y"] > ey + .5 * hh and y0 > ey + .1 * hh and abs(o["x"] - ex) < .6 * r and st[2] < .75 * r and st[2] > .05 * r and o["y"] - ey < 1.05 * r: M.append((o, st))
    def poly(o): return cv2.approxPolyDP(o["cs"][:, None], .02 * r, True)[:, 0].round(1).tolist()
    f = dict(c=[cx, cy], r=r, eyes=[[o["x"], o["y"], o["T"] / 2, o["L"] / 2, o["ang"]] for o in E], brows=[poly(o) for o in B if len(poly(o)) >= 3], w=.045, wipe=[poly(o) for o in LID if len(poly(o)) >= 3])
    if LID: f.update(lid=.28, lt=[float(np.clip(LID[min(i, len(LID) - 1)]["slope"], -.6, .6)) for i in range(2)])
    if M:
        o, st = max(M, key=lambda t: t[0]["a"] - .02 * A * abs(t[0]["x"] - ex) / r); near = [t for t in M if abs(t[0]["x"] - o["x"]) < .22 * r and abs(t[0]["y"] - o["y"]) < .2 * r]; x0, y0 = min(t[1][0] for t in near), min(t[1][1] for t in near); x1, y1 = max(t[1][0] + t[1][2] for t in near), max(t[1][1] + t[1][3] for t in near); f.update(mouth=[float((x0 + x1) / 2), float((y0 + y1) / 2)], mw=float(max(.07 * r, (x1 - x0) / 2)), mh=float(max(.05 * r, (y1 - y0) / 2 + .02 * r)))
    else: f.update(mouth=[ex, float(ey + .5 * r)], mw=.14 * r, mh=.06 * r)
    return f
def look(path, given=None):
    im = cv2.imread(path); h, w = im.shape[:2]; k = VW / w; t0 = time.time(); W = given or [dict(f, box=[f["bbox_2d"][0] * w / 1000, f["bbox_2d"][1] * h / 1000, f["bbox_2d"][2] * w / 1000, f["bbox_2d"][3] * h / 1000]) for f in ask(ASK1, cv2.resize(im, (1280, 720), interpolation=cv2.INTER_AREA), WHO)["figures"]]; out = []; print(os.path.basename(path), "who", round(time.time() - t0), "s", [(f["name"], f["kind"], [round(v * k) for v in f["box"]]) for f in W], flush=True)
    for f in W:
        o = dict(name=f["name"], kind=f["kind"], seen=f["seen_from"], box=[round(v * k, 1) for v in f["box"]])
        if f["kind"] != "giant hand or fist":
            c, b = crop(im, f["box"]); p = ask(ASK2.format(name=f["name"], seen=f["seen_from"]), c, PARTS); g = lambda v: None if v is None else [b[0] + v[0] * (b[2] - b[0]) / 1000, b[1] + v[1] * (b[3] - b[1]) / 1000]; J = {n: g(p[n]) for n in JN}; o["loose"] = [[l["what"], [v * k for v in g(l["fixed_end"])], [v * k for v in g(l["free_end"])]] for l in p["loose"]]
            if J["head_top"] and J["chin"]: q = ball(im, J["head_top"], J["chin"]); o["ball"] = [v * k for v in q]; fc = features(im, q); o["face"] = json.loads(json.dumps(fc)) if fc else None
            if o.get("face"): s = lambda v: [s(x) for x in v] if isinstance(v, list) else v * k; fc = o["face"]; ang = [e[4] for e in fc["eyes"]]; fc.update({n: s(fc[n]) for n in ("c", "r", "eyes", "brows", "mouth", "mw", "mh", "wipe") if n in fc}); [e.__setitem__(4, a) for e, a in zip(fc["eyes"], ang)]
            o["joints"] = {n: None if v is None else [v[0] * k, v[1] * k] for n, v in J.items()}
        out.append(o); print("  ", f["name"], round(time.time() - t0), "s", flush=True)
    return out
if __name__ == "__main__":
    R = {}
    for p in sys.argv[2:]:
        try: R[os.path.splitext(os.path.basename(p))[0]] = look(p)
        except Exception as e: print("FAILED", p, repr(e)[:300], flush=True)
        json.dump(R, open(sys.argv[1], "w"), indent=1)
