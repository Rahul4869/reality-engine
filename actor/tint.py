"""Takes the colours of the painted people. python tint.py PRIVATE MASKS OUT.json   PRIVATE/tint_who.json: {scene: [painting, {mask number: person}]}"""
import sys, json, numpy as np, cv2
import kit
F = np.float32; P, Mk, O = sys.argv[1:4]; WEAR = dict(man=(kit.PAL, 'skin top shirt legs shoe trim'), king=(kit.KINGP, 'skin top crown'), girl=(kit.GIRLP, 'skin top legs shoe'))
lab = lambda c: cv2.cvtColor(np.array(c, F).reshape(-1, 1, 3) / 255, cv2.COLOR_RGB2LAB)[:, 0]
out = {}
for sc, (n, who) in json.load(open(P + '/tint_who.json')).items():
    a = cv2.imread(f'{P}/{n}.png')[..., ::-1]; out[sc] = {}
    for i, w in who.items():
        m = cv2.erode(cv2.imread(f'{Mk}/{n}_m{i}.png', 0), np.ones((19, 19))) > 0; px = a[m].astype(F); L = lab(px); pal, names = WEAR[w]; names = names.split(); C = np.stack([lab(pal[x][0])[0] for x in names]); grey = np.hypot(*np.median(L, 0)[1:]) < 14; wt = np.array((1., .25, .25) if grey else (.45, 1.3, 1.3), F); d = (((L[:, None] - C[None]) * wt) ** 2).sum(2); j = d.argmin(1); r = {}
        for q, x in enumerate(names):
            k = (j == q) & (L[:, 0] > 9)
            if k.sum() < 350: continue
            l = L[k, 0]; p = px[k]; hi = p[(l >= np.percentile(l, 55)) & (l <= np.percentile(l, 88))]; lo = p[(l >= np.percentile(l, 8)) & (l <= np.percentile(l, 25))]; r[x] = [np.median(hi, 0).round().astype(int).tolist(), np.median(lo, 0).round().astype(int).tolist(), int(k.sum())]
        out[sc][w] = r; print(sc, w, 'grey' if grey else '', r)
json.dump(out, open(O, 'w'))
