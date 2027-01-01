"""mend.py FOLDER : puts right what the outline program left out, by rules that hold for any painting.
1 crumbs: bits that hang on nothing are dropped. 2 holes: what differs from the clean background behind the figure belongs to the figure (a box lid, a sleeve). 3 what comes in over the upper edge has no gap above it."""
import sys, os, glob, json, numpy as np, cv2
S = sys.argv[1].rstrip("/") + "/"; W = json.load(open(sys.argv[2]))
def comps(m): return cv2.connectedComponentsWithStats(m.astype(np.uint8))
for n in [k for k in W if k != "plates"]:
    im = cv2.imread(S + n + "_x2.jpg")
    if im is None: continue
    im = cv2.resize(im, (1672, 941), interpolation=cv2.INTER_AREA).astype(np.float32); P = W["plates"].get(n, {})
    for k in W[n]:
        f = f"{S}{n}_{k}.png"; a = cv2.imread(f, 0)
        if a is None or os.path.exists(f + ".first"): continue
        o = a.copy(); q, l, s, _ = comps(a > 100); big = s[1:, 4].max(); drop = np.isin(l, [i for i in range(1, q) if s[i, 4] < .004 * big]); a[cv2.dilate(drop.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0] = 0; h = 0
        pl = [p for p, L in P.items() if k in L]
        if pl:
            b = cv2.imread(f"{S}{n}_plate_{pl[0]}.png"); b = b if b is not None else cv2.resize(cv2.imread(f"{S}{n}_plate_{pl[0]}_x2.jpg"), (1672, 941)); d = np.abs(im - b.astype(np.float32)).max(2); y, x = np.where(a > 100); box = [y.min(), y.max(), x.min(), x.max()]
            others = np.zeros_like(a)
            for k2 in W[n]:
                if k2 != k and os.path.exists(f"{S}{n}_{k2}.png"): others = np.maximum(others, cv2.imread(f"{S}{n}_{k2}.png", 0))
            c = (a < 100) & (others < 60); q, l, s, _ = comps(c)      # closed holes only
            for i in range(1, q):
                z = l == i
                if s[i, 4] < 60 or s[i, 4] > .2 * big or s[i, 0] == 0 or s[i, 1] == 0 or s[i, 0] + s[i, 2] >= 1672: continue
                ring = (cv2.dilate(z.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0) & ~z
                if (d[z] > 26).mean() > .5 and (a[ring] > 100).mean() > .6: a[cv2.dilate(z.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 255; h += 1
        t = a[:4].max(0) > 60
        if t.sum() > 60 and (a > 100).sum() > .08 * a.size:          # a giant part that comes from above: the metal on it, and what is shut in between it and the edge
            yy = np.arange(941)[:, None]; core = cv2.morphologyEx((a > 128).astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((31, 31), np.uint8)); gold = (im[..., 2] > im[..., 0] + 14) & (yy < .32 * 941) & (cv2.dilate(core, np.ones((61, 61), np.uint8)) > 0) & (others < 60); gold = cv2.morphologyEx(gold.astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); q, l, s, _ = comps(gold); gold[np.isin(l, [i for i in range(1, q) if s[i, 4] < 700])] = 0
            a2 = cv2.morphologyEx(np.maximum(a, gold), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); e = np.vstack([np.full((1, 1672), 255, np.uint8), a2]); q, l, s, _ = comps(e < 100); 
            for i in range(1, q):
                z = l[1:] == i
                if s[i, 0] > 0 and s[i, 0] + s[i, 2] < 1672 and s[i, 1] + s[i, 3] < 900 and not (z & (others > 60)).sum() > 40 and np.percentile(im[z].mean(1), 90) < 190: a2[cv2.dilate(z.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 255; h += 100
            a = np.maximum(a, a2)
        q, l, s, _ = comps(a < 90); outer = np.isin(l, [i for i in range(1, q) if s[i, 4] > 400 or s[i, 4] < 3]) & (a < 90); a[cv2.erode((~outer).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0] = 255      # inside a figure nothing is half there
        q, l, s, _ = comps(a > 60); a[np.isin(l, [i for i in range(1, q) if s[i, 4] < .004 * big])] = 0
        if not np.array_equal(a, o): cv2.imwrite(f + ".first.png", o); os.replace(f + ".first.png", f + ".first"); cv2.imwrite(f, a); print(n, k, "holes", h)
