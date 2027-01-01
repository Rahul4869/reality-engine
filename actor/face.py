"""Faces: dot eyes, brows and mouth as curves on the ball of the head, so they slide round it when it turns. Every feeling is a set of numbers; between two feelings the numbers move."""
import numpy as np, skia
from solid import unit
B = dict(ex=.31, ey=.02, ew=.195, eh=.48, eo=1., lid=0., gx=0., gy=0., happy=0., by=.40, bi=0., bo=0., bl=.54, bc=.06, bt=.115, mx=0., my=-.44, mw=.20, mu=0., ml=0., mc=0., me=1., sk=0., teeth=0., tongue=0., sweat=0., tear=0.)
def f_(**k): return {**B, **k}
FACES = dict(calm=f_(), smirk=f_(lid=.52, bi=-.02, bo=.05, mw=.26, mc=.07, sk=.05), bold=f_(bi=-.17, bo=.08, bc=.0, mw=.32, mc=.08), shout=f_(bi=-.22, bo=.14, bc=.02, bt=.13, eh=.48, my=-.44, mw=.50, mu=.25, ml=.30, me=.80, sk=.10, tongue=.75),
    pain=f_(bi=-.20, bo=.05, bc=0., bt=.13, by=.36, eh=.40, ey=-.02, eo=.85, my=-.44, mw=.52, mu=.13, ml=.13, mc=-.07, me=.55, teeth=1.), strain=f_(bi=-.24, bo=.02, bc=0., bt=.13, by=.29, eh=.34, ey=-.03, eo=.55, my=-.38, mw=.50, mu=.11, ml=.12, mc=-.06, me=.5, teeth=1.),
    hit=f_(bi=.10, bo=-.02, by=.50, bc=.10, eh=.54, my=-.46, mw=.32, mu=.18, ml=.24, me=.95, tongue=.4), wonder=f_(by=.56, bi=.05, bo=-.05, bc=.15, eh=.50, my=-.48, mw=.30, mu=.11, ml=.16, me=1., tongue=.7), wary=f_(by=.46, bi=-.03, bo=.03, bc=0., bl=.66, bt=.125, eh=.50, my=-.52, mw=.36, mu=.13, ml=.15, me=.85, sk=.06, tongue=.8),
    frown=f_(by=.36, bi=-.15, bo=.11, bc=0., bt=.12, my=-.46, mw=.14, mu=.07, ml=.09, tongue=.5), fright=f_(by=.60, bi=.06, bo=-.06, bc=.15, bl=.60, bt=.115, eh=.56, ew=.21, my=-.50, mw=.34, mu=.17, ml=.22, tongue=.7), smile=f_(by=.48, bc=.12, mw=.46, mc=.15), soft=f_(by=.50, bi=.04, bo=-.03, bc=.12, eh=.46, mw=.38, mc=.11),
    grin=f_(by=.54, bi=.02, bo=0., bc=.16, eh=.46, my=-.38, mw=.58, mu=-.06, ml=.26, mc=.14, me=.75, tongue=.8), laugh=f_(by=.56, bi=.03, bo=-.05, bc=.12, bt=.09, happy=1., ey=.12, my=-.10, mw=1.22, mu=.05, ml=.80, mc=.07, me=.52, tongue=1., tear=1.), weep=f_(by=.46, bi=.14, bo=-.07, bc=.02, eo=.25, my=-.46, mw=.36, mc=-.10))
def mix(a, b, u): a, b = (FACES[x] if isinstance(x, str) else x for x in (a, b)); return {k: a[k] + (b[k] - a[k]) * u for k in B}
class Feel:
    """[(second, feeling, seconds it takes)]; blinks come by themselves"""
    def __init__(s, keys, seed=0, blinks=None): s.K = keys; s.seed = seed; s.b = blinks
    def at(s, t):
        K = s.K; f = FACES[K[0][1]] if isinstance(K[0][1], str) else K[0][1]
        for (t0, n, d) in K[1:]:
            if t > t0: u = min(1, (t - t0) / max(d, 1e-3)); u = 1 - (1 - u) ** 2.2; f = mix(f, n, u)
        f = dict(f); bl = 0
        for tb in (s.b if s.b is not None else [(s.seed * 1.37) % 1.6 + .5 + i * 2.3 for i in range(4)]): v = abs(t - tb) / .085; bl = max(bl, 1 - v) if v < 1 else bl
        f['eo'] = f['eo'] * (1 - .96 * min(1, bl * 1.6)); return f
INK = skia.Color(10, 8, 18)
def draw(cam, C, hd, R, Rh, f, skin, t=0., mouth=(74, 14, 26), tongue=(235, 84, 92)):
    """-> straight RGBA picture (float) of patch C with the features only"""
    w, h = C[2] - C[0], C[3] - C[1]; a = np.zeros((h, w, 4), np.uint8); sf = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), a.data, w * 4); c = sf.getCanvas(); c.translate(-C[0], -C[1])
    q = cam.px(hd); r = R * q[2]; view = unit(cam.O - hd); X = unit(np.cross(np.array([0, 1, 0]), view)); Y = np.cross(view, X)
    def P(u, v):
        az, el = np.asarray(u) * 1.0, np.asarray(v) * 1.0; d = np.stack([np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)]); d = Rh @ d; x, y, z = X @ d, Y @ d, view @ d; m = np.sqrt(x * x + y * y) + 1e-6; k = np.where(z < .0, 1 / m, 1); k = np.where(z < -.75, np.nan, k); return np.stack([q[0] + x * k * r * .985, q[1] - y * k * r * .985], -1), z
    def path(p, close=True):
        s = skia.Path(); p = p[~np.isnan(p).any(1)]
        if len(p) < 3: return s
        s.moveTo(*map(float, p[0])); [s.lineTo(float(x), float(y)) for x, y in p[1:]]
        if close: s.close()
        return s
    fill = lambda col: skia.Paint(Color=col, AntiAlias=True); st = lambda wd, col=INK: skia.Paint(Color=col, AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=float(wd), StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    n = np.linspace(0, 2 * np.pi, 72, endpoint=False); lw = max(1.6, r * .045)
    # mouth
    cx, sx = np.cos(n), np.sin(n); xx = np.sign(cx) * np.abs(cx) ** f['me']; yy = np.where(sx > 0, f['mu'], -f['ml']) * np.abs(sx) ** max(.6, f['me']); mx, my = f['mx'] + xx * f['mw'] / 2, f['my'] + f['mc'] * xx * xx + yy + f['sk'] * xx
    if f['mu'] + f['ml'] > .035:
        p = path(P(mx, my)[0]); c.save(); c.clipPath(p, True); c.drawPaint(fill(skia.Color(*mouth)))
        if f['tongue'] > .02: k = f['tongue']; m = np.linspace(0, 2 * np.pi, 40); c.drawPath(path(P(f['mx'] + .37 * f['mw'] * np.cos(m), f['my'] - f['ml'] * (1.18 - .32 * k) + f['ml'] * .50 * k * np.sin(m))[0]), fill(skia.Color(*tongue)))
        if f['teeth'] > .3:
            c.drawPaint(fill(skia.Color(244, 244, 248))); lp_ = P(np.linspace(-.5, .5, 20) * f['mw'] + f['mx'], f['my'] + f['mc'] * (np.linspace(-1, 1, 20)) ** 2 * .8 + f['sk'] * np.linspace(-1, 1, 20))[0]; c.drawPath(path(lp_, False), st(lw * .55))
            for g in np.linspace(-.36, .36, 6): c.drawPath(path(P(np.full(4, g * f['mw'] + f['mx']), f['my'] + f['mc'] * (2 * g) ** 2 + f['sk'] * 2 * g + np.linspace(-.2, .2, 4))[0], False), st(lw * .42))
        c.restore(); c.drawPath(p, st(lw))
    else: xl = np.linspace(-1, 1, 24); c.drawPath(path(P(f['mx'] + xl * f['mw'] / 2, f['my'] + f['mc'] * xl * xl + f['sk'] * xl)[0], False), st(lw))
    # eyes
    for s in (-1, 1):
        ex, ey = s * f['ex'] + f['gx'], f['ey'] + f['gy']
        if f['happy'] > .5: xl = np.linspace(-1, 1, 20); k = f['happy']; c.drawPath(path(P(ex * 1.12 + xl * .17, ey + .10 * k * (1 - xl * xl) - .03)[0], False), st(r * .095))
        else:
            eo = max(.0, f['eo'] * (1 - 2 * f['happy']));
            if eo < .13: xl = np.linspace(-1, 1, 14); c.drawPath(path(P(ex + xl * f['ew'] * .62, ey - .05 - .02 * (1 - xl * xl))[0], False), st(r * .06))
            else:
                px_, py_ = ex + f['ew'] / 2 * np.cos(n), ey + f['eh'] / 2 * eo * np.sin(n); top = ey + f['eh'] / 2 * eo * (1 - 1.55 * f['lid']); e = path(P(px_, np.minimum(py_, top))[0]); c.drawPath(e, fill(INK))
                if f['lid'] > .1: xl = np.linspace(-1, 1, 12); c.drawPath(path(P(ex + xl * f['ew'] * .85, top + .012 * xl * s)[0], False), st(lw * .8))
                elif eo > .5 and r > 60: g_ = P(ex - .03, ey + f['eh'] * .24 * eo)[0]; c.drawCircle(float(g_[0]), float(g_[1]), float(r * .016), fill(skia.Color(225, 225, 240)))
        # brow: inner end towards the nose
        xl = np.linspace(-.5, .5, 22); bx = s * max(f['ex'] + .02, f['bl'] / 2 + .08) + xl * f['bl'] + f['gx'] * .5; k = xl * s + .5; by = f['by'] + f['bi'] * (1 - k) + f['bo'] * k + f['bc'] * (1 - 4 * xl * xl) - f['bc'] * .5 + f['gy'] * .4
        th = f['bt'] * r * (1 - .45 * (np.abs(xl) * 2) ** 3) / 2; p, _ = P(bx, by); ok = ~np.isnan(p).any(1)
        if ok.sum() > 3: p, th = p[ok], th[ok]; g = np.gradient(p, axis=0); g = g / (np.sqrt((g * g).sum(1, keepdims=True)) + 1e-6); nn = np.stack([-g[:, 1], g[:, 0]], 1) * th[:, None]; c.drawPath(path(np.concatenate([p + nn, (p - nn)[::-1]])), fill(INK))
    for i in range(3):      # sweat running down
        if f['sweat'] > .05: u, v = ((.55, .55), (-.15, .62), (.80, .10))[i]; v = v - ((t * .35 + i * .37) % 1) * .35; g_, z = P(u, v); g_ = g_.ravel(); s_ = r * .075 * f['sweat']; d = skia.Path(); d.moveTo(g_[0], g_[1] - 2.2 * s_); d.quadTo(g_[0] + 1.3 * s_, g_[1], g_[0], g_[1] + s_); d.quadTo(g_[0] - 1.3 * s_, g_[1], g_[0], g_[1] - 2.2 * s_); c.drawPath(d, fill(skia.Color(214, 232, 255))); c.drawPath(d, st(lw * .45))
    sf.flushAndSubmit(); return a.astype(np.float32) / 255
