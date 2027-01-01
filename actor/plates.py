"""Empty places from pairs of paintings. python plates.py PRIVATE MASKS OUT [NAMES]   what stands where lies in PRIVATE/plates.json"""
import sys, os, json, numpy as np, cv2, time
from fill import fill
P, Mk, O = sys.argv[1:4]; F = np.float32; only = sys.argv[4].split(',') if len(sys.argv) > 4 else None
def people(n):
    u = None
    for i in range(3):
        if os.path.exists(f'{Mk}/{n}_m{i}.png'): m = cv2.imread(f'{Mk}/{n}_m{i}.png', 0); u = m if u is None else cv2.bitwise_or(u, m)
    return u
el = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
def rects(sh, R):
    m = np.zeros(sh, bool)
    for x0, y0, x1, y1 in R: m[y0:y1, x0:x1] = 1
    return m
def heal(new, old, hole):
    """the borrowed stretch takes the brightness of its surroundings (Poisson)"""
    q = 24; mk = cv2.copyMakeBorder((hole * 255).astype(np.uint8), q, q, q, q, cv2.BORDER_CONSTANT); E = lambda z: cv2.copyMakeBorder(z, q, q, q, q, cv2.BORDER_REPLICATE); ys, xs = np.nonzero(mk); r = cv2.seamlessClone(E(new), E(new), mk, (int((xs.min() + xs.max()) // 2), int((ys.min() + ys.max()) // 2)), cv2.NORMAL_CLONE)[q:-q, q:-q]; return np.where(hole[..., None], r, old).astype(np.uint8)
for j in json.load(open(P + '/plates.json')):
    n = j['name']
    if only and n not in only: continue
    t = time.time(); A, B = cv2.imread(f"{P}/{j['a']}.png"), cv2.imread(f"{P}/{j['b']}.png"); H, W = A.shape[:2]; g = j['grow']; ha = cv2.dilate(people(j['a']), el(g)) > 0; hb = cv2.dilate(people(j['b']), el(g)) > 0; free = ha & ~hb; both = ~ha & ~hb
    d = np.abs(A.astype(F) - B.astype(F)).mean(2); w = cv2.GaussianBlur(both.astype(F), (0, 0), 25); lo = cv2.GaussianBlur(np.where(both, d, 0).astype(F), (0, 0), 25) / np.maximum(w, 1e-3); take = free & (lo < 9) & (w > .02); im = A.copy(); im[take] = B[take]
    hole = (ha & ~take) | rects((H, W), j['more']) | rects((H, W), j['sprites']); bad = rects((H, W), j['avoid'])
    if j['moon']:      # a disc is finished by turning it round its own middle
        cx, cy, r = j['moon']; yy, xx = np.mgrid[0:H, 0:W].astype(F); in_ = np.hypot(xx - cx, yy - cy) < r + 5
        for a in (40, -40, 65, -65, 90, -90, 120, -120, 150, -150):
            c, s = float(np.cos(np.radians(a))), float(np.sin(np.radians(a))); mx, my = cx + (xx - cx) * c - (yy - cy) * s, cy + (xx - cx) * s + (yy - cy) * c; ok = (mx > 2) & (mx < W - 3) & (my > 2) & (my < H - 3); hh = cv2.remap(hole.astype(F), mx, my, cv2.INTER_LINEAR, borderValue=1) < .01; m = hole & in_ & ok & hh
            if m.any(): q = cv2.remap(im, mx, my, cv2.INTER_CUBIC); im[m] = q[m]; hole = hole & ~m
    for fl in j['floor'] or []:      # planks from planks of the same row; a floor that runs away from us is first laid flat
        y0, y1, xv, yv = fl; y1 = min(H, y1); s0, h0, b0 = im[y0:y1], hole[y0:y1], bad[y0:y1]
        if xv is None: r = fill(cv2.resize(s0, None, fx=1, fy=4, interpolation=cv2.INTER_CUBIC), cv2.resize(h0.astype(np.uint8), None, fx=1, fy=4, interpolation=cv2.INTER_NEAREST) > 0, .012, 300, bad=cv2.resize(b0.astype(np.uint8), None, fx=1, fy=4, interpolation=cv2.INTER_NEAREST) > 0, levels=4); r = np.clip(cv2.resize(r, (W, y1 - y0), interpolation=cv2.INTER_AREA), 0, 255).astype(np.uint8)
        else:
            h = y1 - y0; Uw, sc_ = 2600, 1.0; k = (y1 - yv); uu, vv = np.meshgrid(np.arange(Uw, dtype=F), np.arange(h * 2, dtype=F)); yy = y0 + vv / 2; mx = xv + (uu - Uw / 2) * (yy - yv) / k * .75; my = yy - y0; f = cv2.remap(s0, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT); hf = cv2.remap(h0.astype(F), mx, my, cv2.INTER_LINEAR, borderValue=0) > .01; out = (mx < 1) | (mx > W - 2); bf = (cv2.remap(b0.astype(F), mx, my, cv2.INTER_LINEAR) > .01) | out
            r = fill(f, hf & ~out, .02, 150, bad=bf | hf, levels=4); yy, xx = np.mgrid[0:h, 0:W].astype(F); q = (yy + y0 - yv) / k * .75; r = cv2.remap(np.clip(r, 0, 255).astype(np.uint8), (xx - xv) / q + Uw / 2, yy * 2, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        im[y0:y1] = heal(np.where(h0[..., None], r, s0).astype(np.uint8), s0, h0); hole[y0:y1] = 0
    q = 8; E = lambda z: cv2.copyMakeBorder(z, q, q, q, q, cv2.BORDER_REFLECT); r = fill(E(im), E(hole.astype(np.uint8)) > 0, j['dy'], bad=E(bad.astype(np.uint8)) > 0)[q:-q, q:-q]; r = np.clip(np.where(hole[..., None], r, im), 0, 255).astype(np.uint8); r = heal(r, im, hole); cv2.imwrite(f'{O}/{n}.png', r)
    for i, (x0, y0, x1, y1) in enumerate(j['sprites']): e = np.abs(A[y0:y1, x0:x1].astype(F) - r[y0:y1, x0:x1]).max(2); m = cv2.morphologyEx((e > 38).astype(np.uint8), cv2.MORPH_CLOSE, el(4)); c, lb, st, _ = cv2.connectedComponentsWithStats(m); m = (lb == 1 + st[1:, 4].argmax()).astype(F); cv2.imwrite(f'{O}/{n}_s{i}.png', np.dstack([A[y0:y1, x0:x1], (cv2.GaussianBlur(m, (0, 0), .8) * 255).astype(np.uint8)]))
    print(n, round(time.time() - t, 1), 's', flush=True)
