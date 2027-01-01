"""The painter's hand: flat colour with one shadow, folds, ink of even width, the light edge inside the ink, the glow outside it. Nothing here knows what is told: a light is a set of numbers measured on the painting."""
import numpy as np, cv2
from solid import *
from people import M
import face as FC
F = np.float32
DIRS = [(np.cos(a), np.sin(a)) for a in np.arange(12) / 12 * 2 * np.pi]
def shift(a, dx, dy, fill):
    b = np.full_like(a, fill); h, w = a.shape; x0, x1 = max(0, dx), min(w, w + dx); y0, y1 = max(0, dy), min(h, h + dy); b[y0:y1, x0:x1] = a[y0 - dy:y1 - dy, x0 - dx:x1 - dx]; return b
def line(E, r):
    d = cv2.distanceTransform((~E).astype(np.uint8), cv2.DIST_L2, 5); d = cv2.GaussianBlur(d, (0, 0), .9); return np.clip(r + .5 - d, 0, 1)
def person(cam, B, who, k, light, pal, feel, t):
    """-> colour (h,w,3 linear 0..1 as in the picture), opacity, glow mask, all on patch B.C"""
    H = k.H; u = cam.S / 650.; z, part, sb, mat, fold, n, grp = B.im('z'), B.im('part'), B.im('sub'), B.im('mat'), B.im('fold'), B.im('n'), B.im('grp'); on = part >= 0; h, w = z.shape
    hole = (cv2.morphologyEx(on.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0) & ~on; nn, lb, stt, _ = cv2.connectedComponentsWithStats((~on).astype(np.uint8), connectivity=4); hole |= ~on & (stt[lb, cv2.CC_STAT_AREA] < 190 * u * u)
    if hole.any():      # a ray that got lost along a grazing edge takes its neighbour's place
        _, lb = cv2.distanceTransformWithLabels((~on).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(on); my = np.zeros(lb.max() + 1, int); mx = my.copy(); my[lb[ys, xs]] = ys; mx[lb[ys, xs]] = xs; a, b = my[lb[hole]], mx[lb[hole]]; z, part, sb, mat, fold, n, grp = (q.copy() for q in (z, part, sb, mat, fold, n, grp))
        for q in (z, part, sb, mat, fold, grp): q[hole] = q[a, b]
        n[:, hole] = n[:, a, b]; on = part >= 0
    lit = np.array([pal.get(m, pal['skin'])[0] for m in M], F)[mat] / 255; sha = np.array([pal.get(m, pal['skin'])[1] for m in M], F)[mat] / 255
    key = unit(light['key']); nl = n[0] * key[0] + n[1] * key[1] + n[2] * key[2]; s = 1 - np.clip((nl - light.get('lo', -.18)) / light.get('soft', .30), 0, 1); s = s * light.get('dark', .8)
    dx, dy = int(round(-key[0] * 13 * u)) or 1, int(round(key[1] * 13 * u)); zz = shift(z, dx, dy, 1e9); cast = (zz < z - .020 * H) & (zz > z - .30 * H); s = np.maximum(s, cv2.GaussianBlur(cast.astype(F), (0, 0), 1.2 * u) * light.get('cast', .75)); s = np.maximum(s, np.minimum(fold, 1) * light.get('fold', 1.)); s = cv2.GaussianBlur(s, (0, 0), .8 * u)[..., None]
    col = lit * (1 - s) + sha * s; deep = cv2.GaussianBlur(np.clip(fold - 1, 0, 1), (0, 0), .6 * u)[..., None]; col = col * (1 - .62 * deep)      # the bottom of a crease
    if 'head' in light:      # the soft turn of colour on the ball of a head
        i = [j for j, p in enumerate(who._parts) if p.name == 'head'][0]; hm = part == i; g = np.clip(.5 - .5 * n[1] + .25 * -n[0] * np.sign(key[0]), 0, 1) ** 2; col = np.where(hm[..., None], col * (1 - g[..., None] * light['head']) + g[..., None] * light['head'] * np.array(pal['skin'][1], F) / 255, col)
    yy, xx = np.mgrid[B.C[1]:B.C[3], B.C[0]:B.C[2]].astype(F); W = np.stack([(xx - cam.cx) * z / cam.f, cam.h - (yy - cam.hor) * z / cam.f, cam.D - z])
    lm = []
    for (lp, lc, li, lr) in light.get('lamps', []):      # candle, glowing chest
        pl_ = cam.px(lp); lx, ly = pl_[0] - xx, pl_[1] - yy; ld = np.sqrt(lx * lx + ly * ly) + 1; lm.append((lx / ld, ly / ld, np.clip(li * 1.7 / (1 + (ld / (cam.S * lr * 2.6)) ** 2), 0, 1), np.array(lc, F)))
        v = [lp[i] - W[i] for i in range(3)]; d = np.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) + 1e-4; nd = np.clip((n[0] * v[0] + n[1] * v[1] + n[2] * v[2]) / d * .75 + .25, 0, 1); a = (li * nd / (1 + (d / lr) ** 2))[..., None]; c_ = np.array(lc, F); lum = col.max(2, keepdims=True); col = np.where(on[..., None], (col * (1 + 1.15 * a * c_) + a * .10 * lum * c_) * (1 - .30 * np.minimum(a, 1) * (1 - c_)), col)
    # the light edge: the part turned to the light, seen before something farther away
    band = np.zeros((h, w), F); gold = band.copy(); wd = light.get('rimw', 7.4) * u; inn_ = light.get('rimin', .55); rl = light.get('rims', [((-.6, .8), 1.)])
    for ux, uy in DIRS:
        a = max(max(0, (ux * l[0] - uy * l[1]) / np.hypot(*l)) ** 1.5 * p for l, p in rl)
        if a < .05 and not lm: continue
        for q in (.62, 1.):
            sx, sy = int(round(-ux * wd * q)), int(round(-uy * wd * q)); zn = shift(z, sx, sy, 1e9); pn = shift(part, sx, sy, -1); gn = shift(grp, sx, sy, -1); gp = zn - z; edge = on & ((gn != grp) & (gp > .030 * H) | (pn != part) & (gp > .060 * H) | (gp > .085 * H)); band = np.maximum(band, np.where(edge, np.where(zn > 1e8, a, a * inn_), 0))
            for lx, ly, lw_, _ in lm: gold = np.maximum(gold, np.where(edge, np.clip(ux * lx + uy * ly + .15, 0, 1) * lw_, 0))
    nn, lb, stt, _ = cv2.connectedComponentsWithStats((band > .1).astype(np.uint8)); band = band * (stt[lb, cv2.CC_STAT_AREA] > 260 * u * u); band = cv2.GaussianBlur(band, (0, 0), .7 * u); rc = np.array(light['rim'], F) / 255; drk = np.isin(mat, [M['inside'], M['dark']]); band = np.where(drk, 0, band)[..., None] * light.get('rimk', .9)
    hairy = np.isin(mat, [M['hair']])[..., None]; hk = np.where(hairy, .30, 1); col = np.where(on[..., None], col * (1 - band * hk) + rc * band * hk, col)
    if lm: gold = np.where(drk, 0, cv2.GaussianBlur(gold, (0, 0), .7 * u))[..., None] * np.where(hairy, .6, 1); gc = np.clip(np.array((1.05, .84, .36), F), 0, 1); col = np.where(on[..., None], col * (1 - gold) + gc * gold, col)
    md = cv2.medianBlur((np.clip(col, 0, 1) * 255).astype(np.uint8), 5); sp = (np.abs(col - md.astype(F) / 255).max(2) > .2).astype(np.uint8); nn, lb, stt, _ = cv2.connectedComponentsWithStats(sp, connectivity=8); sp = (sp > 0) & (stt[lb, cv2.CC_STAT_AREA] < 16); col = np.where(sp[..., None], md.astype(F) / 255, col)      # single lost points
    # face
    i = [j for j, p in enumerate(who._parts) if p.name == 'head'][0]; feel = {**feel, 'by': min(feel['by'] - .09, .27), 'ey': feel['ey'] - .05 - max(0, feel['by'] - .40) * .5} if who.headk == 'crown' and feel['happy'] < .5 else feel; fa = FC.draw(cam, B.C, k.hd, k.R, k.Rh, feel, pal['skin'], t, pal.get('mouth', (74, 14, 26)), pal.get('tongue', (235, 84, 92))); m = np.clip(cv2.GaussianBlur((part == i).astype(F), (0, 0), .7), 0, 1)[..., None] * (part == i)[..., None]; col = col * (1 - fa[..., 3:] * m) + fa[..., :3] * m
    # ink
    O_ = np.zeros((h, w), bool); I_ = O_.copy(); T_ = O_.copy()
    for sl0, sl1 in (((slice(None), slice(0, -1)), (slice(None), slice(1, None))), ((slice(0, -1), slice(None)), (slice(1, None), slice(None)))):
        a, b = part[sl0], part[sl1]; ga, gb = grp[sl0], grp[sl1]; za, zb = z[sl0], z[sl1]; ao, bo = a >= 0, b >= 0; O_[sl0] |= ao != bo; both = ao & bo; gap = np.abs(za - zb); I_[sl0] |= both & (((ga != gb) & (a != b)) | (gap > np.where(a == b, .055, .030) * H) | ((a != b) & (gap > .015 * H))); fr = (sb[sl0] == 7) | (sb[sl1] == 7); I_[sl0] |= both & (a != b) & fr & ~((mat[sl0] == M['inside']) & (mat[sl1] == M['inside'])); T_[sl0] |= both & ((a == b) & (sb[sl0] != sb[sl1]) & ~fr | ((ga == gb) & (a != b) & (mat[sl0] != mat[sl1])))
    for E_ in (I_, T_):      # crumbs of a line are no line
        nn, lb, stt, _ = cv2.connectedComponentsWithStats(E_.astype(np.uint8), connectivity=8); E_[...] = E_ & (stt[lb, cv2.CC_STAT_AREA] > 34 * u)
    O_[on & (np.pad(on, 1)[2:, 1:-1] == 0)] = 1
    ro, ri, rt = light.get('ink', (3.3, 2.1, 1.35)); ink = np.maximum(np.maximum(line(O_, ro * u), line(I_, ri * u)), line(T_, rt * u)) if O_.any() else np.zeros((h, w), F)
    aa = np.clip(cv2.GaussianBlur(on.astype(F), (0, 0), .8), 0, 1); col = col * (1 - ink[..., None]) + np.array((.032, .026, .055), F) * ink[..., None]; al = np.maximum(np.where(on, np.maximum(aa, .5), 0), ink); return np.clip(col, 0, 1.2), al
