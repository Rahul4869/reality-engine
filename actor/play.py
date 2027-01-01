"""Draws one scene. python play.py SCENES.py NAME OUT [k=1.0] [every=1] [part=i/n] [from=0] [to=4.7] [still=t,t,t] [plain=1]
A scene = where the painting's camera stands, who is there, what each does when (deeds), what each feels when, the light of the painting, what of the place moves."""
import sys, os, time, json, importlib.util, numpy as np, cv2, resource_ as rs
from kit import *; import place as PL, fx as FX
A = dict(a.split('=', 1) for a in sys.argv[4:]); K = float(A.get('k', 1)); EV = int(A.get('every', 1)); OUT = sys.argv[3]; os.makedirs(OUT, exist_ok=True); cv2.setNumThreads(1)
sp = importlib.util.spec_from_file_location('scenes', sys.argv[1]); sc = importlib.util.module_from_spec(sp); sys.modules['scenes'] = sc; sp.loader.exec_module(sc); SC = sc.SCENES[sys.argv[2]](); base = os.path.dirname(os.path.abspath(sys.argv[1]))
S, hor, gy = SC['cam']; cam = Cam(1672, 941, S, hor, gy, k=K); W, H = cam.W, cam.H; rd = lambda n: cv2.resize(cv2.imread(os.path.join(base, n)), (W, H), interpolation=cv2.INTER_AREA)[..., ::-1]
if A.get('plain'): pl = np.full((H, W, 3), 120, np.uint8)
else: pl = rd(SC['plate'])
P = PL.Place(pl, SC['regions']); wet = PL.poly(W, H, [np.array(SC['wet']) * K], 3 * K); N = int(round(SC['T'] * 24)); part, of = map(int, A.get('part', '0/1').split('/')); still = [int(round(float(x) * 24)) for x in A['still'].split(',')] if 'still' in A else None
f0, f1 = int(float(A.get('from', 0)) * 24), int(round(float(A.get('to', SC['T'])) * 24)); want = still or [f for f in range(f0, f1, EV) if (f // (2 * EV)) % of == part]; G = dict(base=base, cam=cam, K=K, W=W, H=H, FX=FX, PL=PL, P=P, sc=SC, wet=wet); ones = SC.get('ones', []); w = {}; R = None; held = -1; T0 = time.time(); tm = []; pp = lambda L, s: PL.poly(W, H, [np.array(q) * K for q in L], s * K) if L else np.zeros((H, W), F)
G['far'] = pp(SC.get('far'), 2) * (1 - pp(SC.get('posts'), 1)); G['low'] = pp(SC.get('low'), 30); st_ = 1 - np.clip(cv2.dilate(pp(SC.get('posts'), .1), np.ones((int(13 * K) | 1,) * 2)), 0, 1); st_ = cv2.GaussianBlur(st_, (0, 0), 1.5 * K); P.reg = [(kd, m * st_ if kd == 'sea' else m, s_) for kd, m, s_ in P.reg]      # what stands in the water stands still
for f in range(N):
    t = f / 24; t1 = time.time(); sh = f in want; hold = f % 2 == 1 and not any(a <= t < b for a, b in ones) and not still      # people are drawn 12 times a second, and 24 times where it goes fast
    if not hold: w = {}
    for c in SC['cast'] if not hold else []:      # everybody moves at every picture, drawn or not: braids and hems need their past
        if t < c.get('t0', -1) or t > c.get('t1', 99): continue
        p = c['who']; p.t = t; pose = c['track'].pose(t, (lambda Q, tt, c=c: c['more'](Q, tt, w)) if 'more' in c else None); k = Skel(p.D, pose); k.C = k.C.astype(F); p.k = k; p._parts = p.parts(k, (1 if any(a <= t < b for a, b in ones) or still else 2) / 24); w[c['id']] = (p, k)
    if not sh: continue
    G.update(t=t, w=w, f=f); L = SC['light'](t, G) if callable(SC['light']) else SC['light']; bg = SC['back'](G, P.at(t)) if 'back' in SC else P.at(t); again = hold and held == f - 1
    if not again: R = []; held = f - (1 if hold else 0)
    for c in [] if again else sorted([c for c in SC['cast'] if c['id'] in w], key=lambda c: w[c['id']][1].O[2] + c.get('front', 0)):
        p, k = w[c['id']]; B = shoot(cam, p._parts)
        if B is None: continue
        fl_ = c['feel'].at(p.t); fl_ = c['fmod'](fl_, p.t) if 'fmod' in c else fl_; a, al = paint.person(cam, B, p, k, L, c['pal'], fl_, p.t); R.append((c, p, k, (a, al, B)))
    nz = .5 + .5 * np.sin(P.streak * 14 + t * 2.0)
    for c, p, k, r in R:
        if SC.get('mirror', 1): bg = PL.mirror(bg, r, cam.px(k.O)[1] + 2 * K, wet, nz, SC.get('mirror', .42), k=K)
    for c, p, k, r in R:
        h = k.H; pts = [(k.legl[2], .085, 1), (k.legr[2], .085, 1), (k.legl[1], .07, .8), (k.legr[1], .07, .8), (k.arml[2], .06, .8), (k.armr[2], .06, .8)] if not p.seat else [(k.hip, .16, 1)]
        for q, rr, st in pts:
            y = q[1] / h
            if y < .20 and y > -.05: g = cam.px(V(q[0], 0, q[2])); bg = PL.shade(bg, g[0], g[1] + 2 * K, rr * h * cam.S, .020 * h * cam.S, .72 * st * (1 - max(0, y - .06) / .14))
        if p.low == 'skirt' and not p.seat: g = cam.px(k.O - k.C[:, 2] * .05 * h); bg = PL.shade(bg, g[0], g[1] + 2 * K, .20 * h * cam.S, .022 * h * cam.S, .75)
    if 'mid' in SC: bg = SC['mid'](G, bg)
    for c, p, k, r in R:      # the soft halo outside the ink, then the person
        a, al, B = r; x0, y0, x1, y1 = B.C; q = cv2.GaussianBlur(al, (0, 0), L.get('halo', 9) * K); g = np.array(L['rim'], F) / 255 * L.get('halok', .5); m = bg[y0:y1, x0:x1]; hl = np.clip(q * 1.2, 0, 1)[..., None] * g; bg[y0:y1, x0:x1] = 1 - (1 - np.clip(m, 0, 1)) * (1 - hl * .75)
        bg = over(bg, r)
        if 'near' in SC: bg = SC['near'](G, bg, c['id'])
    if 'front' in SC: bg = SC['front'](G, bg)
    z, cx, cy = SC['push'](t, G); s = z * 1280 / W; M_ = np.array([[s, 0, 640 - cx * K * s], [0, s, 360 - cy * K * s]], F); M_[0, 2] = min(0, max(1280 - W * s, M_[0, 2])); M_[1, 2] = min(0, max(720 - H * s, M_[1, 2]))
    if s < .9: bg = cv2.GaussianBlur(bg, (0, 0), .42 / s - .1)
    o = cv2.warpAffine(bg, M_, (1280, 720), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); cv2.imwrite(f'{OUT}/f{f:05d}.{"png" if still else "jpg"}', (np.clip(o, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8), [1, 96] if not still else []); tm.append(time.time() - t1)
print(sys.argv[2], 'part', part, 'pictures', len(tm), 's a picture', round(float(np.mean(tm)), 3) if tm else 0, 'whole', round(time.time() - T0, 1), 'peak MB', rs.peak()); json.dump(dict(scene=sys.argv[2], n=len(tm), s=float(np.mean(tm)) if tm else 0, mb=rs.peak()), open(f'{OUT}/t{part}.json', 'w'))
