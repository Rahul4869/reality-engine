"""Light rings, drops, flame, tears, dust: small drawn things of the place."""
import numpy as np, skia, cv2
F = np.float32
class Layer:
    def __init__(s, W, H): s.a = np.zeros((H, W, 4), np.uint8); s.sf = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), s.a.data, W * 4); s.c = s.sf.getCanvas()
    def over(s, img, k=1.): a = s.a.astype(F) / 255 * k; return img * (1 - a[..., 3:]) + a[..., :3]
    def add(s, img): a = s.a.astype(F) / 255; return 1 - (1 - np.clip(img, 0, 1)) * (1 - np.clip(a[..., :3], 0, 1))
def pen(col, a=1., w=None, blur=0):
    p = skia.Paint(Color4f=skia.Color4f(*[c / 255 for c in col], a), AntiAlias=True)
    if w: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(float(w)); p.setStrokeCap(skia.Paint.kRound_Cap)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, float(blur)))
    return p
def ring(L, x, y, rx, ry, w, col, a, k):
    r = skia.Rect.MakeXYWH(float(x - rx), float(y - ry), float(2 * rx), float(2 * ry))
    for ww, bl, aa in ((w * 5, w * 3, .5), (w * 1.7, w * .5, .9), (w * .45, 0, .9)): L.c.drawOval(r, pen(col if ww > w else (255, 252, 230), a * aa, ww * k, bl * k))
def drops(L, x, y, t, n, seed, k, sp=1., col=(214, 232, 255), up=1., spread=1.):
    """water thrown up at t=0"""
    if t < 0 or t > .8: return
    r = np.random.default_rng(seed)
    for i in range(n):
        vx, vy, s = r.normal(0, 95) * spread * sp, -(80 + 190 * r.random()) * up * sp, 1.6 + 2.6 * r.random(); px, py = x + (r.normal(0, 14) + vx * t) * k, y + (vy * t + 420 * t * t) * k; vy2 = vy + 840 * t
        if py > y + 6 * k: continue
        q = .022; L.c.drawLine(float(px), float(py), float(px - vx * q * k), float(py - vy2 * q * k), pen(col, .9 * (1 - t / .8) ** .4, s * k))
def flame(L, x, y, h, t, k, lean=0.):
    f = 1 + .10 * np.sin(t * 23) + .07 * np.sin(t * 41 + 1); h = h * k * f; w = h * .36; sw = (lean + .10 * np.sin(t * 17)) * h
    for s, c, b in ((1.35, (255, 150, 30), h * .16), (1., (255, 196, 60), 0), (.58, (255, 246, 205), 0)):
        p = skia.Path(); H = h * s; W = w * s; p.moveTo(float(x), float(y)); p.cubicTo(float(x - W), float(y - H * .15), float(x - W * .55 + sw * .4), float(y - H * .55), float(x + sw), float(y - H)); p.cubicTo(float(x + W * .6 + sw * .5), float(y - H * .5), float(x + W), float(y - H * .1), float(x), float(y)); L.c.drawPath(p, pen(c, .55 if b else 1, None, b))
def tear(L, x, y, r, ang, k):
    p = skia.Path(); r = r * k; p.moveTo(0, float(-2.3 * r)); p.cubicTo(float(.3 * r), float(-1.2 * r), float(r), float(-.6 * r), float(r), float(.1 * r)); p.cubicTo(float(r), float(1.1 * r), float(-r), float(1.1 * r), float(-r), float(.1 * r)); p.cubicTo(float(-r), float(-.6 * r), float(-.3 * r), float(-1.2 * r), 0, float(-2.3 * r)); L.c.save(); L.c.translate(float(x), float(y)); L.c.rotate(float(ang)); L.c.drawPath(p, pen((176, 216, 250))); L.c.drawPath(p, pen((14, 20, 48), 1, max(1.4, 2.6 * k))); L.c.drawCircle(float(-.3 * r), float(.05 * r), float(.28 * r), pen((255, 255, 255))); L.c.restore()
def mesh(img, W, H, fn, nx=56, ny=32):
    """the whole painting on a net; fn(x, y) -> where each knot goes (painting pixels 0..W)"""
    gx, gy = np.meshgrid(np.linspace(-.06, 1.06, nx) * W, np.linspace(-.06, 1.06, ny) * H); X, Y = fn(gx, gy); p = np.stack([X, Y], -1).reshape(-1, 2); q = np.clip(np.stack([gx, gy], -1), [1, 1], [W - 2, H - 2]).reshape(-1, 2); I = []
    for j in range(ny - 1):
        for i in range(nx - 1): a = j * nx + i; I += [a, a + 1, a + nx, a + 1, a + nx + 1, a + nx]
    im8 = np.dstack([np.clip(img * 255, 0, 255).astype(np.uint8), np.full(img.shape[:2], 255, np.uint8)]); im8 = np.ascontiguousarray(im8); s = skia.Image.fromarray(im8, colorType=skia.kRGBA_8888_ColorType); L = Layer(W, H); v = skia.Vertices(skia.Vertices.kTriangles_VertexMode, [skia.Point(float(a), float(b)) for a, b in p], [skia.Point(float(a), float(b)) for a, b in q], None, I); L.c.drawVertices(v, skia.Paint(Shader=s.makeShader(skia.SamplingOptions(skia.FilterMode.kLinear)), AntiAlias=False)); return L.a[..., :3].astype(F) / 255
def load(path, k):
    a = cv2.imread(path, cv2.IMREAD_UNCHANGED); a = cv2.copyMakeBorder(a, 46, 46, 30, 30, cv2.BORDER_CONSTANT); a = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA).astype(F) / 255; a = np.dstack([a[..., 2::-1], a[..., 3]]); a[..., :3] *= a[..., 3:]; return a
def bird(bg, a, x, y, t, k, amp=20., w=5., mid=.5, tilt=0.):
    """a bird cut from the painting beats its wings: the tips go far, the body hardly"""
    h, wd = a.shape[:2]; yy, xx = np.mgrid[0:h, 0:wd].astype(F); u = (xx / wd - mid) * 2; s = np.sin(t * w) + .25 * np.sin(2 * t * w + .6); d = (amp * s * (np.abs(u) ** 1.35 - .12) + tilt * u) * k; q = cv2.remap(a, xx, (yy + d).astype(F), cv2.INTER_LINEAR, borderValue=0); M = np.array([[1, 0, x - 30 * k], [0, 1, y - 46 * k]], F); H, W = bg.shape[:2]
    x0, y0 = int(np.floor(M[0, 2])), int(np.floor(M[1, 2])); M[0, 2] -= x0; M[1, 2] -= y0; q = cv2.warpAffine(q, M, (wd + 1, h + 1)); a0, b0, a1, b1 = max(0, x0), max(0, y0), min(W, x0 + wd + 1), min(H, y0 + h + 1)
    if a1 > a0 and b1 > b0: q = q[b0 - y0:b1 - y0, a0 - x0:a1 - x0]; bg[b0:b1, a0:a1] = bg[b0:b1, a0:a1] * (1 - q[..., 3:]) + q[..., :3]
    return bg
