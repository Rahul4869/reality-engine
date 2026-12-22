"""The flat 2D drawing kit of the long videos (skia-python; the only module that knows it): the figure, its places, things, light and type - drawn by code from a scene that is data (whatifs/flat2d.py). See docs/CURRENT/SYSTEM.md."""
import math, os, random
import cv2, numpy as np
import skia

W, H, FPS = 1920, 1080, 30
INK = "#241C46"; PAPER = "#FFF3DF"; CORAL = "#FF4F2E"; SUN = "#FFC531"; INDIGO = "#37307A"


# ------------------------------------------------------------------ easing
def cl(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def rm(t, a, b): return cl((t - a) / (b - a)) if b != a else float(t >= b)
def io(x): x = cl(x); return x * x * (3 - 2 * x)
def out3(x): x = cl(x); return 1 - (1 - x) ** 3
def out5(x): x = cl(x); return 1 - (1 - x) ** 5
def lerp(a, b, k): return a + (b - a) * k
def spring(t, f=2.6, d=5.0):
    """0 at t<=0, overshoots, settles on 1."""
    return 0.0 if t <= 0 else 1 - math.exp(-d * t) * math.cos(2 * math.pi * f * t)
def key(t, pts):
    """Eased keyframes [(t, v)], v a number or a tuple."""
    if t <= pts[0][0]: return pts[0][1]
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if t < b:
            k = io((t - a) / (b - a))
            return tuple(lerp(p, q, k) for p, q in zip(x, y)) if isinstance(x, tuple) else lerp(x, y, k)
    return pts[-1][1]
def blink(t, at=()):
    """1 = shut. Each blink lasts 5 frames."""
    return max([0.0] + [1 - abs((t - a) / 0.085) for a in at if abs(t - a) < 0.085])


# ------------------------------------------------------------------ colour: every scene colour goes through ONE light (n: 0 = noon, 1 = no Sun)
def rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
def mix(a, b, k): a, b = rgb(a) if isinstance(a, str) else a, rgb(b) if isinstance(b, str) else b; return tuple(lerp(x, y, k) for x, y in zip(a, b))
NIGHT = (0.17, 0.19, 0.42)
def lit(c, n=0.0):
    c = rgb(c) if isinstance(c, str) else c
    if n <= 0: return c
    d = tuple(cl(v * m + a) for v, m, a in zip(c, NIGHT, (0.012, 0.014, 0.05)))
    return tuple(lerp(x, y, n) for x, y in zip(c, d))
def C(c, a=1.0): c = rgb(c) if isinstance(c, str) else c; return skia.Color4f(c[0], c[1], c[2], cl(a))
def P(c=INK, a=1.0, stroke=0.0, blur=0.0, shader=None, mode=None):
    p = skia.Paint(AntiAlias=True) if mode is None else skia.Paint(AntiAlias=True, BlendMode=mode); p.setColor4f(C(c, a))
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if shader is not None: p.setShader(shader); p.setAlphaf(cl(a))
    return p
def lin(p0, p1, stops):
    return skia.GradientShader.MakeLinear([skia.Point(*p0), skia.Point(*p1)], [C(c, a).toColor() for _, c, a in stops], [s for s, _, _ in stops])
def rad(p, r, stops):
    return skia.GradientShader.MakeRadial(skia.Point(*p), max(0.1, r), [C(c, a).toColor() for _, c, a in stops], [s for s, _, _ in stops])
def R(x, y, w, h): return skia.Rect.MakeXYWH(x, y, w, h)
def rr(c, x, y, w, h, r, p): c.drawRoundRect(R(x, y, w, h), r, r, p)
def poly(pts, close=True):
    q = skia.Path(); q.moveTo(*pts[0])
    for a in pts[1:]: q.lineTo(*a)
    if close: q.close()
    return q


# ------------------------------------------------------------------ drawn once a process, then only moved
_KEPT = {}
LINEAR = skia.SamplingOptions(skia.FilterMode.kLinear)
def kept(key, x, y, w, h, draw, res=1.0):
    """The layer `draw` paints over the box (x, y, w, h), as a picture kept under `key`."""
    if key not in _KEPT:
        old = [k for k in _KEPT if isinstance(k, tuple) and isinstance(key, tuple) and k[0] == key[0]]
        for k in old[:max(0, len(old) - 1)]: _KEPT.pop(k)                  # a layer that changes with the light keeps its last two states only (memory)
        sf = skia.Surface(int(w * res), int(h * res)); k = sf.getCanvas(); k.scale(res, res); k.translate(-x, -y); draw(k); _KEPT[key] = (sf.makeImageSnapshot(), R(x, y, w, h))
    return _KEPT[key]
def put_kept(c, it, a=1.0, dx=0.0):
    im, r = it; p = skia.Paint(); p.setAlphaf(cl(a)); c.drawImageRect(im, R(r.left() + dx, r.top(), r.width(), r.height()), LINEAR, p)


# ------------------------------------------------------------------ type
_TF = {}
FONTS = {"big": "fonts/Anton-Regular.ttf", "chip": "fonts/Inter-Bold.ttf"}; SPARE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def face(name):
    """The house fonts the render job fetches (fonts/ of the folder it runs in): Anton for the large type, Inter at its bold weight for a chip. A machine
    they were never fetched to (the unit tests) draws in the system's bold; flat2d.ready() lets no real film start without them."""
    if name not in _TF:
        f = next((x for x in (FONTS[name], SPARE) if os.path.exists(x)), FONTS[name]); tf = skia.Typeface.MakeFromFile(f)
        if tf is None: raise FileNotFoundError(f"{f}: the font could not be read")
        if name == "chip" and tf.getVariationDesignParameters():          # the file the job fetches is the variable Inter, which opens at weight 400
            VP = skia.FontArguments.VariationPosition; w = VP.Coordinates([VP.Coordinate(int.from_bytes(b"wght", "big"), 700.0)]); at = VP(w)          # skia copies neither: both are held
            args = skia.FontArguments(); args.setVariationDesignPosition(at); tf = tf.makeClone(args)
        _TF[name] = tf
    return _TF[name]
def tw(s, f): return f.measureText(s)
def text(c, s, x, y, size, col=PAPER, name="big", a=1.0, align=0.5, track=0.0, shadow=None):
    """One line, tracked, aligned on x (0 left, .5 centre, 1 right), y = baseline."""
    f = skia.Font(face(name), size); f.setEdging(skia.Font.Edging.kAntiAlias); f.setSubpixel(True)
    w = sum(tw(ch, f) for ch in s) + track * max(0, len(s) - 1); x0 = x - w * align
    for ch in s:
        if shadow: c.drawString(ch, x0 + shadow[0], y + shadow[1], f, P(shadow[2], a * shadow[3]))
        c.drawString(ch, x0, y, f, P(col, a)); x0 += tw(ch, f) + track
    return w

def chip(c, s, x, y, t, size=40, tilt=-2.0):
    """The small label: a paper ticket with a coral stub; it lands with a spring. x, y = its centre."""
    k = spring(t, 2.4, 7.5)
    if t <= 0: return
    f = skia.Font(face("chip"), size); w = tw(s, f) + size * 2.0; h = size * 1.75
    c.save(); c.translate(x, y); c.rotate(tilt + (1 - k) * 14); c.scale(0.4 + 0.6 * k, 0.4 + 0.6 * k)
    rr(c, -w / 2 + 6, -h / 2 + 10, w, h, 12, P(INK, 0.28 * cl(t * 8), blur=6))
    rr(c, -w / 2, -h / 2, w, h, 12, P(PAPER)); c.save(); c.clipRRect(skia.RRect.MakeRectXY(R(-w / 2, -h / 2, w, h), 12, 12), True)
    c.drawRect(R(-w / 2, -h / 2, size * 0.72, h), P(CORAL)); c.restore()
    for i in range(5): c.drawCircle(-w / 2 + size * 0.72, -h / 2 + h * (i + 0.5) / 5, 2.6, P(PAPER if i % 2 else PAPER))
    c.drawString(s, -w / 2 + size * 1.32, size * 0.36, f, P(INK)); c.restore()


# ------------------------------------------------------------------ the figure. Feet at (0, 0), about 540 tall with its curl; + x = the way it faces
def ik(a, b, l1, l2, bend):
    dx, dy = b[0] - a[0], b[1] - a[1]; d = max(1e-3, math.hypot(dx, dy))
    if d > l1 + l2 - 1: k = (l1 + l2 - 1) / d; b = (a[0] + dx * k, a[1] + dy * k); dx, dy = b[0] - a[0], b[1] - a[1]; d = l1 + l2 - 1
    u = (d * d + l1 * l1 - l2 * l2) / (2 * d); h = math.sqrt(max(0, l1 * l1 - u * u)) * bend
    return (a[0] + dx / d * u - dy / d * h, a[1] + dy / d * u + dx / d * h), b

def _limb(c, a, m, b, w, p):
    q = skia.Path(); q.moveTo(*a); k = 0.55
    q.cubicTo(lerp(a[0], m[0], k * 1.35), lerp(a[1], m[1], k * 1.35), lerp(b[0], m[0], k * 1.35), lerp(b[1], m[1], k * 1.35), *b); c.drawPath(q, p)

POSE = dict(lh=(-58, -128), rh=(58, -128), lf=(-26, 0), rf=(26, 0), hip=0.0, lean=0.0, sq=0.0, hx=0.0, hy=0.0, tilt=0.0, look=(0.0, 0.0), turn=0.35, blink=0.0,
            brow=0.0, wide=0.0, mouth="smile", curl=0.0, cheeks=1.0, prop=None, legs=True, steam=0.0, skin=None, bend=(1, -1))
HERO = dict(coat=SUN, shade="#E9A01F", line="#C9820F", scarf=CORAL, scarf2="#D93A1E", hair=CORAL, hair2="#FF8460", skin=PAPER, skin2="#F0CFB4", hat=None)
FOLK = [dict(HERO, coat="#3FA7A0", shade="#2C827D", line="#1F625E", scarf="#FFE9CF", scarf2="#E7C9A6", hair="#3B2A5E", hair2="#5B4A8E", skin="#D99A6C", skin2="#BC7C50", hat="bun"),
        dict(HERO, coat="#F58FA0", shade="#D96C82", line="#B44C64", scarf="#5E4BB8", scarf2="#463694", hair="#5E4BB8", hair2="#7A6BD0", skin="#8C5A44", skin2="#6F4232", hat="cap"),
        dict(HERO, coat="#6D5BD0", shade="#5141A8", line="#3A2D85", scarf="#FFC531", scarf2="#E09A1C", hair="#F3EDE2", hair2="#FFFFFF", skin="#F3C9A6", skin2="#D9A680", hat="puff")]

def _hand(c, p, ang=0.0, col=PAPER):
    c.save(); c.translate(*p); c.rotate(ang); c.drawCircle(0, 0, 17, P(col)); c.drawOval(R(4, -21, 13, 20), P(col)); c.restore()

def cup(c, x, y, ang=0.0, t=0.0, steam=0.0):
    c.save(); c.translate(x, y); c.rotate(ang)
    q = poly([(-20, -30), (20, -30), (15, 30), (-15, 30)]); c.drawPath(q, P("#FFFFFF")); c.save(); c.clipPath(q, True); c.drawRect(R(-30, -10, 60, 24), P(CORAL)); c.drawRect(R(6, -40, 20, 80), P(INK, 0.10)); c.restore()
    rr(c, -24, -39, 48, 12, 6, P("#5B4A8E")); c.restore()
    if steam > 0:
        for i in range(3):
            q = skia.Path(); x0 = x - 12 + i * 12; q.moveTo(x0, y - 48)
            for j in range(1, 9): q.lineTo(x0 + math.sin(t * 4 + i * 1.7 + j * 0.8) * j * 1.5, y - 48 - j * 8)
            c.drawPath(q, P("#FFFFFF", 0.45 * steam, stroke=5, blur=3))

def sandwich(c, x, y, ang, bites=0):
    c.save(); c.translate(x, y); c.rotate(ang); q = skia.Path(); q.addRoundRect(R(-52, -26, 104, 52), 16, 16)
    for i in range(bites):
        b = skia.Path(); b.addCircle(-52 + i * 16, -14 + (i % 2) * 20, 21); q = skia.Op(q, b, skia.PathOp.kDifference_PathOp)
    c.save(); c.clipPath(q, True); c.drawRect(R(-60, -30, 120, 22), P("#E8A24B")); c.drawRect(R(-60, -9, 120, 9), P("#7CCB5B")); c.drawRect(R(-60, -1, 120, 8), P("#FF6B57"))
    c.drawRect(R(-60, 7, 120, 24), P("#F2BA68")); c.drawRect(R(-60, -30, 120, 7), P("#F5C27A")); c.restore(); c.restore()

def _figure(c, pose, t):
    o = dict(POSE); o.update(pose); K = o["skin"] or HERO; sq = o["sq"]; hipy = -118 + o["hip"] + sq * 40
    c.save(); c.rotate(o["lean"]); hip = (0, hipy); sh_y = hipy - 118 + sq * 26; bw = 1 + sq * 0.35; tn = o["turn"]
    hl = (o["hx"] + tn * 8, sh_y - 92 + o["hy"] + sq * 14)                        # head centre
    slv, slv_b, leg, leg_b = K["coat"], K["shade"], "#3D3588", "#2A2462"
    # back limbs
    e, h_ = ik((-34 * bw - tn * 6, sh_y + 22), o["lh"], 62, 62, o["bend"][0]); _limb(c, (-34 * bw - tn * 6, sh_y + 22), e, h_, 27, P(slv_b, stroke=27));
    if o["prop"] and o["prop"][0] == "l": o["prop"][1](c, h_)
    _hand(c, h_, 0, K["skin"])
    if o["legs"]:
        for (fx, fy), col, x0, shoe in ((o["lf"], leg_b, -20, "#D9CDE6"), (o["rf"], leg, 20, "#FFFFFF")):
            k, f_ = ik((x0, hipy + 4), (fx, fy - 20), 56, 56, -1); _limb(c, (x0, hipy + 4), k, f_, 29, P(col, stroke=29))
            c.save(); c.translate(f_[0], f_[1] + 20); q = skia.Path(); q.moveTo(-19, 0); q.lineTo(-19, -16); q.cubicTo(-17, -31, 12, -31, 16, -20); q.cubicTo(38, -18, 42, -8, 40, 0); q.close(); c.drawPath(q, P(shoe)); c.drawRect(R(-19, -5, 59, 5), P(CORAL)); c.restore()
    # the coat: one bell shape
    b = 74 * bw; tp = 45 * bw; q = skia.Path(); q.moveTo(-tp, sh_y + 6); q.cubicTo(-tp + 4, sh_y - 22, tp - 4, sh_y - 22, tp, sh_y + 6)
    q.cubicTo(tp + 8, sh_y + 60, b, hipy - 30, b + 3, hipy + 14); q.cubicTo(b - 10, hipy + 36, -b + 10, hipy + 36, -b - 3, hipy + 14); q.cubicTo(-b, hipy - 30, -tp - 8, sh_y + 60, -tp, sh_y + 6); q.close()
    c.drawPath(q, P(K["coat"])); c.save(); c.clipPath(q, True)
    c.drawPath(poly([(-b - 9, sh_y - 30), (-tp + 16, sh_y - 30), (-b * 0.42, hipy + 50), (-b - 9, hipy + 50)]), P(K["shade"]))        # the side away from the light
    x_ = tn * 22; c.drawLine(x_, sh_y - 20, x_ + 4, hipy + 40, P(K["line"], stroke=5))
    for i in range(3): c.drawCircle(x_ + 15, sh_y + 22 + i * 36, 6.5, P(PAPER))
    c.drawRect(R(-b - 9, hipy + 8, 2 * b + 18, 30), P(K["shade"], 0.55)); c.restore()
    c.drawPath(poly([(tn * 40 + 14, hipy - 20), (tn * 40 + 46, hipy - 24), (tn * 40 + 47, hipy - 16), (tn * 40 + 15, hipy - 12)]), P(K["line"]))
    # scarf-collar
    rr(c, -tp + 1, sh_y - 20, 2 * tp - 2, 30, 15, P(K["scarf"])); rr(c, -tp + 1, sh_y - 4, 2 * tp - 2, 14, 7, P(K["scarf2"]))
    # the head and its curl: head = the dot, curl = the hook of a question mark
    c.save(); c.translate(*hl); c.rotate(o["tilt"]); hr = 91; s_ = o["curl"]
    def b_(x, y): k = max(0, (-y - 80)) / 140; return (x + s_ * 62 * k * k + tn * 4, y + abs(s_) * 16 * k * k)
    q = skia.Path(); q.moveTo(*b_(-2, -74)); q.lineTo(*b_(0, -108)); q.cubicTo(*b_(4, -136), *b_(56, -140), *b_(52, -182)); q.cubicTo(*b_(48, -222), *b_(-20, -230), *b_(-44, -186))
    if not K["hat"]: c.drawPath(q, P(CORAL, stroke=29))
    elif K["hat"] == "bun": c.drawCircle(-26, -100, 36, P(K["hair"])); c.drawCircle(-18, -106, 20, P(K["hair2"], 0.6))
    elif K["hat"] == "puff": [c.drawCircle(x, y, r, P(K["hair"])) for x, y, r in ((-72, -44, 40), (-44, -78, 44), (4, -92, 48), (50, -76, 42), (76, -40, 34))]
    q2 = skia.Path(); q2.moveTo(*b_(58, -178)); q2.cubicTo(*b_(52, -214), *b_(-10, -224), *b_(-36, -194)); _ = None if K["hat"] else c.drawPath(q2, P("#FF8460", stroke=8))
    q = skia.Path(); q.addOval(R(-hr, -hr * 0.95, 2 * hr, 1.9 * hr)); c.drawPath(q, P(K["skin"])); c.save(); c.clipPath(q, True)
    d = skia.Path(); d.addOval(R(-hr + 22, -hr * 0.95 - 14, 2 * hr + 10, 1.9 * hr)); c.drawPath(skia.Op(q, d, skia.PathOp.kDifference_PathOp), P(K["skin2"]))
    hp = skia.Path(); hp.moveTo(-100, -34); hp.cubicTo(-70, -66, -30 + tn * 20, -30, tn * 30, -62); hp.cubicTo(30 + tn * 30, -40, 70, -58, 100, -30); hp.lineTo(100, -120); hp.lineTo(-100, -120); hp.close(); c.drawPath(hp, P(K["hair"]))
    c.restore()
    if K["hat"] == "cap": q = skia.Path(); q.moveTo(-88, -36); q.cubicTo(-84, -112, 84, -112, 88, -36); q.close(); c.drawPath(q, P(K["scarf"])); rr(c, 10, -48, 116, 18, 9, P(K["scarf2"]))
    _ = 0; fx, fy = tn * 26, 8
    if o["cheeks"]:
        for sx in (-1, 1): c.drawOval(R(fx + sx * 46 - 14 + tn * 4, fy + 20, 28, 17), P("#FF8D78", 0.55 * o["cheeks"]))
    lx, ly = o["look"]; bl = o["blink"]; wd = o["wide"]
    for sx in (-1, 1):
        x, y = fx + sx * 29, fy
        if wd > 0.02: c.drawOval(R(x - 22 * wd, y - 27 * wd, 44 * wd, 54 * wd), P("#FFFFFF")); c.drawOval(R(x - 22 * wd, y - 27 * wd, 44 * wd, 54 * wd), P(INK, 0.9 * wd, stroke=4))
        ry = max(2.2, (17 - 5 * wd) * (1 - bl)); rx = 10.5 - 1.5 * wd + (3 * bl)
        c.drawOval(R(x + lx * 8 - rx, y + ly * 9 - ry, 2 * rx, 2 * ry), P(INK))
        if bl < 0.4: c.drawCircle(x + lx * 8 + 3.4, y + ly * 9 - ry * 0.42, 3.6, P("#FFFFFF"))
        by = y - 34 - 14 * o["brow"] - 6 * wd; q = skia.Path(); q.moveTo(x - 13, by + (4 if sx < 0 else -1) * (1 + o["brow"])); q.quadTo(x, by - 7, x + 13, by + (4 if sx > 0 else -1) * (1 + o["brow"])); c.drawPath(q, P(INK, stroke=6.5))
    m = o["mouth"]; mx, my = fx + tn * 3, fy + 38
    if m == "smile": q = skia.Path(); q.moveTo(mx - 13, my - 3); q.quadTo(mx, my + 10, mx + 13, my - 3); c.drawPath(q, P(INK, stroke=6))
    elif m == "flat": c.drawLine(mx - 11, my + 2, mx + 11, my + 2, P(INK, stroke=6))
    elif m == "oops": q = skia.Path(); q.moveTo(mx - 20, my + 2); [q.quadTo(mx - 15 + i * 10, my + (9 if i % 2 else -6), mx - 10 + i * 10, my + 2) for i in range(4)]; c.drawPath(q, P(INK, stroke=5.5))
    elif m == "o": c.drawOval(R(mx - 9, my - 7, 18, 24), P(INK)); c.drawOval(R(mx - 6, my + 6, 12, 9), P(CORAL))
    elif m == "chew": k = math.sin(t * 15); c.drawOval(R(mx - 13 + 3 * k, my - 6, 26, 12 + 5 * abs(k)), P(INK))
    c.restore()
    # front arm
    a = (36 * bw - tn * 4, sh_y + 22); e, h_ = ik(a, o["rh"], 64, 64, o["bend"][1]); _limb(c, a, e, h_, 28, P("#D08912", 0.35, stroke=33)); _limb(c, a, e, h_, 28, P(slv, stroke=27))
    if o["prop"] and o["prop"][0] == "r": o["prop"][1](c, h_)
    _hand(c, h_, 0, K["skin"]); c.restore()

def figure(c, x, y, s, pose, t, n=0.0, flip=False, rim=None, warm=0.0, shadow=None):
    """The figure under the scene's light. n = how dark; rim = (colour, alpha, dx, dy): the thin edge a light behind it draws; shadow = (dx, squash, alpha)."""
    rec = skia.PictureRecorder(); k = rec.beginRecording(R(-420, -760, 840, 860)); _figure(k, pose, t); pic = rec.finishRecordingAsPicture()
    c.save(); c.translate(x, y); c.scale(-s if flip else s, s); box = R(-420, -760, 840, 860)
    if shadow and shadow[2] > 0.01:
        c.save(); m = skia.Matrix(); m.setAll(1, shadow[0], 0, 0, shadow[1], 0, 0, 0, 1); c.concat(m)
        p = skia.Paint(ColorFilter=skia.ColorFilters.Blend(C(INK, 1).toColor(), skia.BlendMode.kSrcIn), ImageFilter=skia.ImageFilters.Blur(5, 5)); p.setAlphaf(shadow[2]); c.saveLayer(box, p); c.drawPicture(pic); c.restore(); c.restore()
    if n > 0:
        m_ = [lerp(1, v, n) for v in (0.34, 0.36, 0.66)]; f = skia.ColorFilters.Matrix([m_[0], 0, 0, 0, 0.01 * n, 0, m_[1], 0, 0, 0.01 * n, 0, 0, m_[2], 0, 0.05 * n, 0, 0, 0, 1, 0]); c.saveLayer(box, skia.Paint(ColorFilter=f))
    else: c.saveLayer(box)
    c.drawPicture(pic)
    if warm > 0: c.drawRect(box, P(shader=lin((-140, 0), (140, -300), [(0, "#7A2B6B", 0.30 * warm), (0.5, "#7A2B6B", 0.0), (1, "#FFF2A8", 0.35 * warm)]), mode=skia.BlendMode.kSrcATop))
    c.restore()
    if rim and rim[1] > 0.01:
        c.saveLayer(box); c.saveLayer(box, skia.Paint(ColorFilter=skia.ColorFilters.Blend(C(rim[0], 1).toColor(), skia.BlendMode.kSrcIn), Alphaf=cl(rim[1]))); c.drawPicture(pic); c.restore()
        c.saveLayer(box, skia.Paint(BlendMode=skia.BlendMode.kDstOut)); c.translate((-rim[2] if flip else rim[2]), rim[3]); c.drawPicture(pic); c.restore(); c.restore()
    c.restore()

def walk(t, rate=1.7, stride=52, lift=26):
    """Feet, hip bob and arm swing of a walk at `rate` steps a second."""
    ph = t * rate * math.pi; o = {}
    for k, sgn in (("lf", 0), ("rf", math.pi)):
        a = ph + sgn; o[k] = (math.cos(a) * stride, -max(0, -math.sin(a)) * lift)      # on the ground while it travels back
    o["hip"] = -abs(math.sin(ph)) * 9 + 4; o["hy"] = math.sin(2 * ph + 0.6) * 2.5; o["lean"] = 3.0
    o["lh"] = (-44 + math.cos(ph + math.pi) * 46, -142 - abs(math.cos(ph)) * 8); o["curl"] = -0.28 + math.sin(2 * ph + 0.9) * 0.16
    return o


# ------------------------------------------------------------------ the sky
_ST = [(random.Random(i * 7 + 1).random(), random.Random(i * 7 + 2).random(), random.Random(i * 7 + 3).random()) for i in range(620)]
def stars(c, a, t=0.0, dx=0.0, dy=0.0, h=H, n=420):
    if a <= 0.01: return
    for i, (x, y, z) in enumerate(_ST[:n]):
        r = 0.9 + (z ** 5) * 3.6; tw_ = 0.72 + 0.28 * math.sin(t * (1.4 + z * 3) + i); px = (x * 2200 - 140 + dx * (0.3 + z)) ; py = y * h + dy * (0.3 + z)
        c.drawCircle(px, py, r, P("#FFFFFF" if i % 5 else "#FFD9A0", a * tw_ * (0.35 + 0.65 * z)))
        if z > 0.985: q = 11 * tw_; c.drawLine(px - q, py, px + q, py, P("#FFFFFF", a * 0.6, stroke=1.6)); c.drawLine(px, py - q, px, py + q, P("#FFFFFF", a * 0.6, stroke=1.6))
def milky(c, a, ang=-24, cy=300):
    c.save(); c.translate(960, cy); c.rotate(ang); put_kept(c, kept("milky", -1700, -330, 3400, 660, _band, 0.5), a); c.restore()
def _band(k):
    for w_, col, al in ((330, "#4B3FA8", 0.36), (190, "#7E5FD0", 0.30), (80, "#D59BE8", 0.22)): k.drawOval(R(-1500, -w_ / 2, 3000, w_), P(col, al, blur=60))
    r = random.Random(5)
    for _ in range(260): k.drawCircle(r.gauss(0, 620), r.gauss(0, 58), r.random() * 1.9 + 0.7, P("#FFFFFF", 0.25 + 0.6 * r.random()))

def sun(c, x, y, r, t, on=1.0, rays=True):
    """The Sun as flat discs: a soft glow, two turning scalloped rings, the disc with drifting spots. `on` 1 -> 0 leaves a dark ember disc."""
    if on > 0.01:
        c.drawCircle(x, y, r * 3.4, P(shader=rad((x, y), r * 3.4, [(0, "#FFC24A", 0.95 * on), (0.36, "#FF8A2E", 0.55 * on), (0.6, "#FF5F3A", 0.22 * on), (1, "#FF4F2E", 0.0)])))
        if rays:
            for k, (m, col, al, nn, sp) in enumerate(((1.42, "#FF8A2A", 0.55, 14, 0.22), (1.21, "#FFA92E", 0.8, 11, -0.3))):
                q = skia.Path(); N = 220
                for i in range(N + 1):
                    a = 2 * math.pi * i / N; rr_ = r * (m + 0.055 * math.sin(nn * a + t * 2.2 * (1 if k else -1)) + 0.02 * math.sin(5 * a - t * 1.7)); a += t * sp
                    (q.moveTo if i == 0 else q.lineTo)(x + rr_ * math.cos(a), y + rr_ * math.sin(a))
                c.drawPath(q, P(col, al * on))
    q = skia.Path(); q.addCircle(x, y, r); c.drawPath(q, P(mix("#17122E", "#FFB930", on))); c.save(); c.clipPath(q, True); pu = 1 + 0.02 * math.sin(t * 5)
    for m, col, dk in ((0.86, "#FFCB3F", "#1C1637"), (0.67, "#FFE06A", "#211A40"), (0.45, "#FFF1A6", "#261E49"), (0.24, "#FFFBE0", "#2B2252")): c.drawCircle(x, y, r * m * pu, P(mix(dk, col, on)))
    if on > 0.02:
        rn = random.Random(3)
        for i in range(22): a = i * 2.399 + t * 0.10; d = r * (0.50 + 0.46 * rn.random()); L = 9 + 16 * rn.random(); c.drawArc(R(x - d, y - d, 2 * d, 2 * d), math.degrees(a), L, False, P("#FFF7CF" if i % 3 else "#F79A25", 0.75 * on, stroke=r * 0.028))
    c.restore()

def earth(c, x, y, r, t, light=(1, -0.2), lights=0.0):
    q = skia.Path(); q.addCircle(x, y, r); c.drawCircle(x, y, r * 1.35, P(shader=rad((x, y), r * 1.35, [(0.7, "#6FE3FF", 0.40), (1, "#6FE3FF", 0.0)]))); c.drawPath(q, P("#2E8FE0")); c.save(); c.clipPath(q, True)
    dr = (t * 14) % (r * 4)
    for bx, by, sc, sd in ((-0.5, -0.25, 0.55, 1), (0.45, 0.2, 0.6, 2), (1.35, -0.35, 0.5, 3), (-1.5, 0.3, 0.6, 4), (0.1, 0.85, 0.5, 5)):
        rn = random.Random(sd); g = skia.Path(); N = 13
        pts = [(x + bx * r + dr * 0.35 + sc * r * (0.72 + 0.38 * rn.random()) * math.cos(6.283 * i / N), y + by * r + sc * r * (0.5 + 0.34 * rn.random()) * math.sin(6.283 * i / N)) for i in range(N)]
        g.moveTo((pts[-1][0] + pts[0][0]) / 2, (pts[-1][1] + pts[0][1]) / 2)
        for i in range(N): a, b = pts[i], pts[(i + 1) % N]; g.quadTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        c.drawPath(g, P("#5FCB6B")); c.save(); c.clipPath(g, True); c.translate(-r * 0.05, -r * 0.06); c.drawPath(g, P("#86E07F", 0.8)); c.restore()
    for i in range(7): a = i * 1.7; c.drawRoundRect(R(x - r + ((a * r * 0.9 + dr * 0.8) % (2.6 * r)) - r * 0.4, y - r * 0.75 + (i * 0.23) * r, r * (0.34 + 0.12 * (i % 3)), r * 0.09), r * 0.045, r * 0.045, P("#FFFFFF", 0.8))
    d = skia.Path(); d.addCircle(x + light[0] * r * 0.62, y + light[1] * r * 0.62, r * 1.16); c.drawPath(skia.Op(q, d, skia.PathOp.kDifference_PathOp), P("#120E38", 0.72)); c.restore()

def cloud(c, x, y, s, col, a=1.0):
    for dx, dy, r in ((-90, 0, 44), (-35, -30, 62), (40, -22, 54), (95, 4, 38)): c.drawCircle(x + dx * s, y + dy * s, r * s, P(col, a))
    rr(c, x - 134 * s, y - 4 * s, 268 * s, 46 * s, 23 * s, P(col, a))


# ------------------------------------------------------------------ the town: one street, two lights
WALLS = ["#F2785C", "#FFD98A", "#5CB8B2", "#F7A9A0", "#8C7BD6", "#FFE9CF", "#4FA3D1", "#F4B04F"]
def _facade(c, x, w, h, gy, i, n, t, on, windows_lit):
    r = random.Random(i * 31 + 5); wall = WALLS[i % len(WALLS)]; top = gy - h; dark = mix(wall, "#3A2468", 0.26); lite = mix(wall, "#FFFFFF", 0.35)
    c.drawRect(R(x, top, w, h), P(lit(wall, n))); c.drawRect(R(x, top, w, h), P(shader=lin((0, top), (0, gy), [(0, lit("#FFFFFF", n), 0.16), (0.5, "#FFFFFF", 0.0), (1, "#3A2468", 0.18)])))
    c.drawRect(R(x - 10, top - 20, w + 20, 26), P(lit(lite, n))); c.drawRect(R(x - 4, top + 6, w + 8, 12), P(lit(dark, n))); c.drawRect(R(x + w - 16, top + 18, 16, h), P(lit(dark, n), 0.65))
    if i % 3 == 1:
        for k in range(int(h // 34)):
            for j in range(int(w // 90) + 1):
                if r.random() < 0.10: rr(c, x + 14 + j * 88 + (k % 2) * 30, top + 40 + k * 34, 40, 13, 3, P(lit(dark, n), 0.5))
    cols = max(2, int(w // 135)); gx = w / cols; shop = 236; rows = max(1, int((h - shop - 60) // 172)); style = i % 4
    for a in range(rows):
        for b in range(cols):
            wx, wy, ww, wh = x + gx * (b + 0.5) - 37, top + 62 + a * 172, 74, 108; seed = r.random(); glow = cl((windows_lit - seed * 0.92) * 14) if on else 0
            rr(c, wx - 9, wy - 9, ww + 18, wh + 18, 38 if style == 1 else 7, P(lit(lite, n)))
            gl = mix(lit(mix("#BFEFF5", "#7CC4E0", 0.4 + 0.3 * seed), n), "#FFD773", glow); q = skia.Path(); q.addRoundRect(R(wx, wy, ww, wh), 30 if style == 1 else 4, 30 if style == 1 else 4); c.drawPath(q, P(gl)); c.save(); c.clipPath(q, True)
            if n < 0.5: c.drawPath(poly([(wx - 10, wy + wh * 0.7), (wx + ww * 0.75, wy - 10), (wx + ww * 1.05, wy - 10), (wx + 8, wy + wh * 1.02)]), P("#FFFFFF", 0.42 * (1 - n)))
            cu = lit(mix("#FFF6E8", wall, 0.35), n * (1 - 0.55 * glow))
            if seed > 0.35: c.drawPath(poly([(wx, wy), (wx + ww * 0.36, wy), (wx + ww * 0.12, wy + wh), (wx, wy + wh)]), P(cu)); c.drawPath(poly([(wx + ww, wy), (wx + ww * 0.64, wy), (wx + ww * 0.88, wy + wh), (wx + ww, wy + wh)]), P(cu))
            else: c.drawRect(R(wx, wy, ww, wh * (0.2 + seed)), P(cu))
            c.restore(); c.drawRect(R(wx + ww / 2 - 2.5, wy, 5, wh), P(lit(lite, n))); c.drawRect(R(wx, wy + wh * 0.46, ww, 5), P(lit(lite, n))); c.drawRect(R(wx - 14, wy + wh + 7, ww + 28, 11), P(lit(dark, n)))
            if glow > 0.05: c.drawRect(R(wx - 60, wy - 50, ww + 120, wh + 100), P(shader=rad((wx + ww / 2, wy + wh / 2), 120, [(0, "#FFC95A", 0.34 * glow), (1, "#FFC95A", 0.0)])))
            if style in (0, 2) and seed > 0.55:
                rr(c, wx - 8, wy + wh - 8, ww + 16, 22, 5, P(lit("#8A4B3A", n))); [c.drawCircle(wx + 2 + j * 14, wy + wh - 12 - (j % 2) * 7, 11, P(lit("#4FAE62" if j % 3 else "#FF6F8B", n))) for j in range(6)]
    # the ground floor: a shop front or a door
    sy = gy - shop; c.drawRect(R(x, sy, w, shop), P(lit(mix(wall, "#2A1F55", 0.55), n))); dw = 92; dx = x + (30 if i % 2 else w - dw - 34); sg = cl((windows_lit - 0.12) * 10) if on else 0
    rr(c, dx, gy - 182, dw, 182, 8, P(lit(mix(wall, "#1C1442", 0.72), n))); rr(c, dx + 14, gy - 164, dw - 28, 84, 6, P(mix(lit("#A9E2EA", n), "#FFCF66", sg))); c.drawCircle(dx + dw - 16, gy - 62, 5.5, P(lit(SUN, n)))
    vx = x + (dw + 56 if i % 2 else 26); vw = w - dw - 86; rr(c, vx, gy - 178, vw, 138, 8, P(mix(lit("#C9F3F2", n), "#FFD773", sg))); c.save(); c.clipRect(R(vx, gy - 178, vw, 138), True)
    for j in range(int(vw // 44) + 1):
        hh = 30 + 34 * r.random(); cc = r.choice(["#FF7F5C", "#FFC531", "#7A6BD0", "#5CB8B2", "#FFFFFF", "#F58FA0"]); xx = vx + 10 + j * 44; rr(c, xx, gy - 42 - hh, 32, hh, 8 if j % 2 else 16, P(lit(cc, n * (1 - 0.5 * sg))));
    if n < 0.5: c.drawPath(poly([(vx + vw * 0.2, gy - 178), (vx + vw * 0.45, gy - 178), (vx + vw * 0.2, gy - 40), (vx - vw * 0.05, gy - 40)]), P("#FFFFFF", 0.34 * (1 - n)))
    c.restore(); c.drawRect(R(vx - 6, gy - 42, vw + 12, 10), P(lit(lite, n)))
    ax, aw = vx - 18, vw + 36; ay = gy - 206; ns = max(4, int(aw // 38)); sw = aw / ns; ac = [CORAL, "#2F8F8A", "#5E4BB8", "#E88A1C"][i % 4]
    for j in range(ns): q = skia.Path(); q.moveTo(ax + j * sw + 8, ay); q.lineTo(ax + (j + 1) * sw + (8 if j < ns - 1 else -8) - (0 if j < ns - 1 else 0), ay); q.lineTo(ax + (j + 1) * sw, ay + 50); q.arcTo(R(ax + j * sw, ay + 50 - sw / 2, sw, sw), 0, 180, False); q.close(); c.drawPath(q, P(lit(ac if j % 2 == 0 else PAPER, n * (1 - 0.35 * sg))))
    c.drawRect(R(ax, ay + 62, aw, 16), P(INK, 0.20))
    if sg > 0.05: c.drawRect(R(vx - 80, gy - 230, vw + 160, 330), P(shader=rad((vx + vw / 2, gy - 90), vw * 0.75, [(0, "#FFC95A", 0.30 * sg), (1, "#FFC95A", 0.0)])))

def tree(c, x, gy, s, n, t, i=0):
    c.drawPath(poly([(x - 10 * s, gy), (x - 6 * s, gy - 190 * s), (x + 8 * s, gy - 190 * s), (x + 12 * s, gy)]), P(lit("#7A4A3C", n))); sw = math.sin(t * 1.3 + i) * 5 * s
    for dx, dy, r, k in ((-52, -218, 66, 0), (50, -226, 70, 0), (0, -286, 82, 0), (-4, -214, 74, 0), (-26, -300, 50, 1), (36, -258, 38, 1), (-58, -240, 30, 1)): c.drawCircle(x + dx * s + sw * (-dy / 280), gy + dy * s, r * s, P(lit("#3F9E68" if not k else "#74C878", n)))
    for j in range(9): c.drawCircle(x + math.cos(j * 2.4) * 74 * s + sw, gy - 250 * s + math.sin(j * 2.4) * 66 * s, 7 * s, P(lit("#2F8258" if j % 2 else "#A6E08C", n)))

def lamp(c, x, gy, n, k=0.0):
    rr(c, x - 16, gy - 26, 32, 26, 5, P(lit("#2B2458", n))); c.drawRect(R(x - 6, gy - 430, 12, 410), P(lit("#2B2458", n))); c.drawPath(poly([(x - 34, gy - 432), (x + 34, gy - 432), (x + 22, gy - 494), (x - 22, gy - 494)]), P(mix(lit("#FFF2C9", n), "#FFE08A", k))); c.drawPath(poly([(x - 30, gy - 494), (x + 30, gy - 494), (x, gy - 524)]), P(lit("#2B2458", n))); c.drawRect(R(x - 38, gy - 436, 76, 9), P(lit("#2B2458", n)))
    if k > 0.01:
        c.drawPath(poly([(x - 30, gy - 428), (x + 30, gy - 428), (x + 250, gy + 60), (x - 250, gy + 60)]), P(shader=lin((0, gy - 430), (0, gy + 60), [(0, "#FFD983", 0.50 * k), (1, "#FFD983", 0.03)]))); c.drawCircle(x, gy - 462, 190, P(shader=rad((x, gy - 462), 190, [(0, "#FFE9A8", 0.8 * k), (1, "#FFC95A", 0.0)])))
        c.drawOval(R(x - 260, gy + 14, 520, 92), P(shader=rad((x, gy + 60), 260, [(0, "#FFD983", 0.42 * k), (1, "#FFD983", 0.0)])))

GY = 850
def _sky(k, n): k.drawRect(R(0, 0, W, H), P(shader=lin((0, -60), (0, GY), [(0, mix("#3FB4E6", "#04051A", n), 1), (0.62, mix("#A5E6EC", "#0D0F36", n), 1), (1, mix("#FFF0CC", "#1B1A52", n), 1)])))
def _haze(k): k.drawCircle(0, 0, 900, P(shader=rad((0, 0), 900, [(0, "#FFF6C2", 0.95), (0.12, "#FFF1B0", 0.70), (1, "#FFF1B0", 0.0)])))
def _skyline(k, n, lit_):
    r = random.Random(11); x = -260
    while x < 2 * W:
        w, h = 90 + r.random() * 130, 330 + r.random() * 260; col = mix(lit("#8FD0DA", n), lit("#BFE9EA", n), 0.35); k.drawRect(R(x, GY - h, w, h), P(col))
        if r.random() < 0.35: k.drawPath(poly([(x, GY - h), (x + w / 2, GY - h - 60), (x + w, GY - h)]), P(col))
        for a in range(int(h // 46)):
            for b in range(int(w // 30)):
                q = r.random()
                if q < 0.55: k.drawRect(R(x + 10 + b * 29, GY - h + 18 + a * 44, 12, 20), P(mix(lit("#A9DFE4", n), "#FFD773", cl((lit_ - q * 1.6) * 9)), 0.85))
        x += w + 6
def _fronts(k, n, lit_):
    widths = [430, 350, 470, 390, 420, 360, 450]; heights = [640, 760, 590, 700, 660, 780, 610]; i = -4; x = -560 - sum(widths[j % 7] for j in range(i, 0))
    while x < 3900: w = widths[i % 7]; _ = _facade(k, x, w, heights[(i * 3) % 7], GY, i, n, 0.0, True, lit_) if x + w > -1500 else None; x += w; i += 1
    if n < 1: k.drawPath(poly([(-1500, -300), (430, -300), (-60, GY), (-1500, GY)]), P("#3A2A8C", 0.26 * (1 - n), blur=2, mode=skia.BlendMode.kSrcATop))      # shade falls on the fronts, never on the sky
def _shafts(k):
    for xx in (760, 1180): k.drawPath(poly([(xx + 420, -60), (xx + 600, -60), (xx + 60, GY + 40), (xx - 190, GY + 40)]), P("#FFF4C0", 0.13, blur=14))
def street(c, cam, t, n=0.0, windows_lit=0.0, lamps=0.0, near=True, st=None):
    """The whole street seen from the road. cam = the camera's x; nearer layers slide faster. n = 0 noon, 1 no Sun; windows_lit / lamps 0..1 come on after."""
    c.save(); c.resetMatrix(); c.drawImage(kept(("sky", round(n, 2)), 0, 0, W, H, lambda k: _sky(k, n))[0], 0, 0); c.restore()
    if n > 0:
        c.save(); (None if near else (c.translate(-560, -900), c.scale(1.6, 1.6))); milky(c, 0.95 * n, -16, 210 if near else 420); stars(c, n if st is None or st == 0 else st, t, dx=-cam * 0.02, h=GY, n=420 if near else 620); c.restore()
    if n < 1: c.save(); c.translate(1500 - cam * 0.03, 60); put_kept(c, kept("haze", -900, -900, 1800, 1800, _haze, 0.25), 1 - n); c.restore()
    for i, (x, y, s) in enumerate(((180, 190, 1.0), (820, 110, 0.7), (1290, 250, 0.85), (2050, 160, 1.1))): cloud(c, x - cam * 0.06 + t * 9, y, s, lit("#FFFFFF", n), 0.92 * (1 - 0.75 * n))
    ql = round(windows_lit * 24) / 24; qn = round(n, 2)
    put_kept(c, kept(("skyline", qn, ql), -300, GY - 700, 2 * W + 600, 700, lambda k: _skyline(k, qn, ql), 0.8), 1.0, -cam * 0.18)
    put_kept(c, kept(("fronts", qn, ql), -1450, GY - 830, 5300, 832, lambda k: _fronts(k, qn, ql), 1.1), 1.0, -cam * 0.62)
    if n < 1: put_kept(c, kept("shafts", 480, -60, 1400, GY + 160, _shafts, 0.25), 1 - n, -cam * 0.4)      # two soft shafts of noon light
    c.drawRect(R(-900, GY, W + 1800, 118), P(lit("#F3DDBF", n))); c.drawRect(R(-900, GY, W + 1800, 18), P(lit("#C9A98F", n), 0.7))
    for j in range(-7, 22): xx = j * 160 - (cam % 160); c.drawLine(xx + 40, GY + 18, xx - 30, GY + 118, P(lit("#D9BD9C", n), stroke=3))
    c.drawLine(-900, GY + 62, W + 900, GY + 62, P(lit("#D9BD9C", n), stroke=3)); c.drawRect(R(-900, GY + 118, W + 1800, 20), P(lit("#FFF6E4", n))); c.drawRect(R(-900, GY + 138, W + 1800, 10), P(lit("#A78BA0", n)))
    c.drawRect(R(-900, GY + 148, W + 1800, 500), P(lit("#605B8F", n)))
    for j in range(-4, 12): xx = j * 300 - (cam * 1.12 % 300); c.drawPath(poly([(xx, GY + 186), (xx + 150, GY + 186), (xx + 136, GY + 200), (xx - 14, GY + 200)]), P(lit("#FFE9B0", n)))
    for j in range(-2, 6):
        xx = j * 760 - (cam % 760) + 210
        if n < 1: c.drawOval(R(xx - 230, GY + 32, 260, 34), P(INK, 0.20 * (1 - n), blur=5))
        tree(c, xx, GY + 48, 1.02, n, t, j); rr(c, xx - 46, GY + 34, 92, 20, 6, P(lit("#8C5A4A", n)))
        lamp(c, xx + 380, GY + 52, n, lamps)

def car(c, x, y, s, t, col=CORAL, n=0.0, beams=0.0):
    """Side view, driving right; y = the road under its wheels."""
    c.save(); c.translate(x, y); c.scale(s, s); c.drawOval(R(-230, -16, 470, 34), P(INK, 0.35, blur=7)); c.translate(0, math.sin(t * 21) * 1.6)
    q = skia.Path(); q.moveTo(-226, -40); q.cubicTo(-236, -120, -196, -128, -150, -130); q.cubicTo(-120, -206, -90, -214, -10, -214); q.cubicTo(60, -214, 84, -190, 122, -132); q.cubicTo(200, -124, 232, -112, 232, -40); q.close(); c.drawPath(q, P(lit(col, n))); c.save(); c.clipPath(q, True); c.drawRect(R(-240, -78, 500, 60), P(lit(mix(col, INK, 0.28), n))); c.drawRect(R(-240, -92, 500, 9), P(lit(PAPER, n), 0.9)); c.restore()
    for w_ in ([(-128, -132), (-104, -186), (-26, -192), (-26, -132)], [(-8, -132), (-8, -192), (44, -190), (92, -132)]): c.drawPath(poly(w_), P(lit("#BDEBF2", n)))
    if n < 0.5: c.drawPath(poly([(20, -132), (50, -186), (62, -178), (36, -132)]), P("#FFFFFF", 0.55))
    c.drawCircle(218, -84, 14, P(mix(lit("#FFF1B0", n), "#FFF6CF", beams)))
    if beams > 0: c.drawPath(poly([(226, -92), (820, -190), (820, 40), (226, -72)]), P(shader=lin((226, 0), (820, 0), [(0, "#FFE9A8", 0.6 * beams), (1, "#FFE9A8", 0.0)])))
    for wx in (-132, 140): c.drawCircle(wx, -34, 42, P(lit(INK, n * 0.5))); c.drawCircle(wx, -34, 23, P(lit("#D9CDE6", n))); a = t * 13; [c.drawLine(wx, -34, wx + 21 * math.cos(a + j * 2.09), -34 + 21 * math.sin(a + j * 2.09), P(lit("#8E84B8", n), stroke=5)) for j in range(3)]
    c.restore()


# =====================================================================================================================================
# THE FILM PART (C7 PR A): from here on a picture is DATA - {place, prop, who, pose, face, camera, side, chip, big, values}. The tables PLACES, PROPS,
# POSES and FACES are the whole vocabulary: flat2d.rules() prints them for the Director, so what is offered and what is drawn cannot drift.
# =====================================================================================================================================
HOUSE = [INK, PAPER, CORAL, SUN, INDIGO, "#FFFFFF", "#120E38", "#3FB4E6", "#A5E6EC", "#2E8FE0", "#3FA7A0", "#5CB8B2", "#74C878", "#3F9E68", "#F58FA0", "#F2785C", "#FFD98A", "#F4B04F",
         "#8C7BD6", "#6D5BD0", "#5E4BB8", "#8C5A4A", "#C9A98F", "#F3DDBF", "#605B8F", "#8E84B8", "#D9CDE6", "#1B1A52"]
OX, OY, OW, OH = -240, -140, 2400, 1360          # the box a place is painted in: the frame and the room its camera needs around it

def bird(c, x, y, t, col=INK, s=1.0):
    f = math.sin(t * 17) * 15 * s; q = skia.Path(); q.moveTo(x - 26 * s, y - f); q.quadTo(x - 10 * s, y - 9 * s - f * 0.4, x, y); q.quadTo(x + 10 * s, y - 9 * s - f * 0.4, x + 26 * s, y - f); c.drawPath(q, P(col, 0.8, stroke=6 * s))
def _hills(c, y, amp, col, seed, x0=OX, x1=OX + OW, step=40):
    r = random.Random(seed); a, b, d = r.random() * 6, r.random() * 6, 0.0021 + r.random() * 0.0012; q = skia.Path(); q.moveTo(x0, OY + OH)
    for x in range(int(x0), int(x1) + step, step): q.lineTo(x, y - amp * (0.55 * math.sin(x * d + a) + 0.45 * math.sin(x * d * 2.3 + b)))
    q.lineTo(x1, OY + OH); q.close(); c.drawPath(q, P(col))
def _back(c, stops): c.drawRect(R(OX, OY, OW, OH), P(shader=lin((0, OY), (0, OY + OH), stops)))
def _open_sky(c, n, top="#3FB4E6", mid="#A5E6EC", low="#FFF0CC", y=GY):
    _back(c, [(0, mix(top, "#04051A", n), 1), (0.45, mix(mid, "#0D0F36", n), 1), (min(1.0, (y - OY) / OH), mix(low, "#1B1A52", n), 1)])
    if n > 0.3: c.save(); milky(c, 0.8 * n, -16, 210); stars(c, n, 0.4, h=y - 60, n=420); c.restore()
def _window(c, x, y, w, h, n, frame_="#FFF6E8"):
    rr(c, x - 14, y - 14, w + 28, h + 28, 10, P(lit(frame_, n))); q = R(x, y, w, h); c.drawRect(q, P(shader=lin((0, y), (0, y + h), [(0, mix("#58BFE8", "#05061C", n), 1), (1, mix("#D8F3EE", "#1B1A52", n), 1)]))); c.save(); c.clipRect(q, True)
    if n > 0.4: [c.drawCircle(x + w * a, y + h * b, 2.6, P("#FFFFFF", n)) for a, b, _z in _ST[:26]]
    else: cloud(c, x + w * 0.6, y + h * 0.38, 0.5, "#FFFFFF", 0.9)
    _hills(c, y + h * 0.80, 20, lit("#74C878", n), 4, x - 40, x + w + 40); c.restore(); c.drawRect(R(x + w / 2 - 5, y, 10, h), P(lit(frame_, n))); c.drawRect(R(x, y + h / 2 - 5, w, 10), P(lit(frame_, n))); rr(c, x - 26, y + h + 10, w + 52, 18, 5, P(lit("#D9BD9C", n)))
    if n < 0.6: c.drawPath(poly([(x, y + h + 40), (x + w, y + h + 40), (x + w - 260, 1240), (x - 420, 1240)]), P("#FFF4C0", 0.20 * (1 - n), blur=8))
def _boards(c, y, col, n, step=230):
    c.drawRect(R(OX, y, OW, OY + OH - y), P(shader=lin((0, y), (0, OY + OH), [(0, lit(col, n), 1), (1, lit(mix(col, INK, 0.34), n), 1)]))); c.drawRect(R(OX, y, OW, 12), P(lit(mix(col, INK, 0.45), n)))
    for j in range(-8, 16): c.drawLine(960 + (j * step - 60) * 0.72, y + 12, 960 + (j * step - 60) * 1.7, OY + OH, P(lit(mix(col, INK, 0.22), n), stroke=4))
def _pine(c, x, y, s, n):
    c.drawRect(R(x - 7 * s, y - 40 * s, 14 * s, 40 * s), P(lit("#6B4438", n)))
    for j, (w_, h_) in enumerate(((92, 110), (74, 96), (52, 84))): yy = y - 30 * s - j * 62 * s; c.drawPath(poly([(x - w_ * s, yy), (x + w_ * s, yy), (x, yy - h_ * s)]), P(lit(mix("#2F7F5C", "#74C878", j * 0.25), n)))

# ------------------------------------------------------------------ the places: painted once (n = how dark), then only moved; `alive` moves over them
def pl_sky(c, n):
    _open_sky(c, n, y=900); put_kept(c, kept("haze", -900, -900, 1800, 1800, _haze, 0.25), (1 - n) * 0.9, 1380) if n < 1 else None
    _hills(c, 905, 34, lit("#5FB98A", n), 21); _hills(c, 975, 26, lit("#74C878", n), 8)
    for j in range(26): x = OX + 40 + j * 93; c.drawLine(x, 1000, x + 7, 972, P(lit("#3F9E68", n), stroke=5)); c.drawLine(x, 1000, x - 9, 976, P(lit("#3F9E68", n), stroke=5))
def al_sky(c, t, n):
    for i, (x, y, s) in enumerate(((260, 200, 1.25), (1500, 330, 1.0), (930, 120, 0.7))): cloud(c, x + t * (13 + 5 * i), y, s, lit("#FFFFFF", n), 0.94 * (1 - 0.8 * n))
    if n < 0.6: [bird(c, 1240 - t * 120 + k * 66, 480 + (k % 2) * 30 + math.sin(t * 3 + k) * 8, t + k * 0.11) for k in range(3)]
def pl_room(c, n):
    _back(c, [(0, lit("#F7B49B", n), 1), (0.7, lit("#FFD7B0", n), 1), (1, lit("#FFD7B0", n), 1)])
    for j in range(-1, 14): c.drawRect(R(OX + j * 190, OY, 74, 1000), P(lit("#F2A58C", n), 0.35))
    c.drawRect(R(OX, 800, OW, 34), P(lit("#FFF3DF", n))); _boards(c, 834, "#B97B5B", n); _window(c, 820, 190, 330, 360, n)
    c.drawOval(R(420, 900, 1120, 210), P(lit("#5CB8B2", n))); c.drawOval(R(480, 916, 1000, 176), P(lit("#A5E6EC", n), stroke=9))
    rr(c, 1330, 560, 520, 190, 46, P(lit("#5E4BB8", n))); rr(c, 1290, 660, 600, 170, 40, P(lit("#7A6BD0", n))); rr(c, 1350, 640, 240, 100, 26, P(lit("#8C7BD6", n))); rr(c, 1600, 640, 230, 100, 26, P(lit("#8C7BD6", n))); rr(c, 1660, 580, 110, 100, 20, P(lit(SUN, n)))
    for x in (1330, 1840): c.drawRect(R(x, 826, 18, 30), P(lit(INK, n)))
    rr(c, 90, 330, 330, 470, 8, P(lit("#8C5A4A", n)))                     # the shelf and its books
    for a in range(3):
        c.drawRect(R(108, 350 + a * 150, 294, 132), P(lit("#5B3A34", n))); r = random.Random(a + 3); x = 118
        while x < 372: w_, h_ = 18 + r.random() * 18, 74 + r.random() * 46; c.drawRect(R(x, 482 + a * 150 - h_, w_, h_), P(lit(r.choice(WALLS + [CORAL, SUN]), n))); x += w_ + 3
    rr(c, 500, 250, 190, 150, 6, P(lit("#FFF3DF", n))); c.drawRect(R(516, 266, 158, 118), P(lit("#4FA3D1", n))); _hills_in(c, 516, 266, 158, 118, n)
def _hills_in(c, x, y, w, h, n):
    c.save(); c.clipRect(R(x, y, w, h), True); c.drawCircle(x + w * 0.7, y + h * 0.36, h * 0.16, P(lit(SUN, n))); c.drawPath(poly([(x, y + h), (x + w * 0.35, y + h * 0.42), (x + w * 0.62, y + h)]), P(lit("#3F9E68", n))); c.drawPath(poly([(x + w * 0.4, y + h), (x + w * 0.75, y + h * 0.55), (x + w * 1.05, y + h)]), P(lit("#74C878", n))); c.restore()
def al_motes(c, t, n):
    for i, (x, y, z) in enumerate(_ST[40:66]): c.drawCircle(500 + x * 900 + math.sin(t * 0.8 + i) * 22, 240 + ((y * 640 + t * (10 + 14 * z)) % 640), 2.2 + 2.6 * z, P("#FFF6C8", 0.55 * (1 - 0.7 * n)))
def pl_kitchen(c, n):
    _back(c, [(0, lit("#BFE6DF", n), 1), (1, lit("#E4F5EC", n), 1)])
    for y in range(9):
        for x in range(-2, 17): rr(c, x * 142 + 4, 250 + y * 62, 134, 54, 6, P(lit("#FFFFFF" if (x + y) % 5 else "#A5E6EC", n), 0.85))
    for j, x in enumerate((-160, 120, 400, 1290, 1570, 1850)): rr(c, x, 10, 264, 226, 10, P(lit("#2F8F8A", n))); rr(c, x + 22, 32, 220, 182, 8, P(lit("#3FA7A0", n))); c.drawCircle(x + (226 if j % 2 else 38), 190, 8, P(lit(SUN, n)))
    _window(c, 800, 170, 340, 300, n); c.drawRect(R(OX, 640, OW, 34), P(lit("#FFF3DF", n))); c.drawRect(R(OX, 674, OW, 172), P(lit("#F2785C", n)))
    for x in range(-200, 2100, 230): rr(c, x, 692, 206, 140, 8, P(lit("#FF9478", n))); c.drawRect(R(x + 70, 706, 66, 9), P(lit(PAPER, n)))
    rr(c, 1330, 560, 330, 286, 10, P(lit("#D9CDE6", n))); rr(c, 1360, 690, 270, 130, 10, P(lit(INK, n))); [c.drawCircle(1380 + j * 62, 655, 13, P(lit(CORAL if j == 1 else INK, n))) for j in range(5)]; c.drawRect(R(1360, 546, 270, 16), P(lit(INK, n)))
    rr(c, 1420, 470, 150, 76, 14, P(lit(CORAL, n))); c.drawRect(R(1404, 462, 182, 14), P(lit("#B8483A", n))); c.drawRect(R(1480, 442, 30, 22), P(lit(INK, n)))
    rr(c, 150, 300, 300, 546, 20, P(lit("#FFFFFF", n))); c.drawRect(R(150, 500, 300, 8), P(lit("#8E84B8", n))); c.drawRect(R(410, 380, 12, 90), P(lit("#8E84B8", n))); c.drawRect(R(410, 540, 12, 130), P(lit("#8E84B8", n))); rr(c, 200, 350, 60, 60, 6, P(lit(SUN, n)))
    c.drawRect(R(OX, 846, OW, 400), P(lit("#F3DDBF", n)))
    for y in range(5):
        for x in range(-6, 16):
            if (x + y) % 2: a = 1 + y * 0.12; c.drawPath(poly([(960 + (x * 170 - 780) * a, 846 + y * 74), (960 + ((x + 1) * 170 - 780) * a, 846 + y * 74), (960 + ((x + 1) * 170 - 780) * (a + 0.12), 920 + y * 74), (960 + (x * 170 - 780) * (a + 0.12), 920 + y * 74)]), P(lit("#E0B98F", n)))
def _shore(c, x, y, s, n):
    c.save(); c.translate(x, y); c.scale(s, s); q = skia.Path(); q.moveTo(-14, 0); q.cubicTo(-10, -160, 20, -300, 70, -410); q.lineTo(92, -404); q.cubicTo(50, -290, 22, -150, 20, 0); q.close(); c.drawPath(q, P(lit("#8C5A4A", n)))
    for a in (-168, -140, -40, -12, 20, 158): q = skia.Path(); q.moveTo(80, -408); ex, ey = 80 + 230 * math.cos(math.radians(a)), -408 + 150 * math.sin(math.radians(a)) + 70; q.quadTo((80 + ex) / 2, -500 + ey * 0.05, ex, ey); q.quadTo((80 + ex) / 2, -430 + ey * 0.05, 80, -400); q.close(); c.drawPath(q, P(lit("#3F9E68" if a % 40 else "#74C878", n)))
    c.restore()
def pl_beach(c, n):
    _open_sky(c, n, y=560); c.drawRect(R(OX, 556, OW, 30), P(lit("#1F6FB8", n))); c.drawRect(R(OX, 580, OW, 700), P(shader=lin((0, 580), (0, 1220), [(0, lit("#E9C48F", n), 1), (0.4, lit("#F8DDA6", n), 1), (1, lit("#F2C987", n), 1)])))
    r = random.Random(6)
    for _ in range(60): x, y = OX + r.random() * OW, 640 + r.random() ** 0.6 * 560; c.drawOval(R(x, y, 30 + 60 * r.random(), 5), P(lit("#D9A868", n), 0.6))
    _shore(c, 1700, 860, 1.25, n); _shore(c, 1830, 880, 0.95, n)
    for x, y, col in ((330, 985, CORAL), (1190, 1010, "#FFFFFF"), (760, 1032, "#F58FA0")): c.drawPath(poly([(x - 20, y), (x + 20, y), (x + 12, y - 22), (x, y - 30), (x - 12, y - 22)]), P(lit(col, n)))
def al_beach(c, t, n, water=1.0):
    e = lerp(592, 872, water)                                             # where the sea ends on the sand: 1 = at his feet, 0 = gone to the horizon
    q = skia.Path(); q.moveTo(OX, 580); q.lineTo(OX + OW, 580)
    for x in range(int(OX + OW), int(OX) - 40, -40): q.lineTo(x, e + (10 + 14 * water) * math.sin(x * 0.006 + t * 1.4) * cl(water * 6 + 0.2))
    q.close(); c.drawPath(q, P(shader=lin((0, 580), (0, max(e, 581)), [(0, lit("#1F6FB8", n), 1), (0.6, lit("#35A3D8", n), 1), (1, lit("#8FE0E4", n), 1)]))); c.save(); c.clipPath(q, True)
    for j in range(7): y = lerp(596, e, (j + (t * 0.12) % 1) / 7); [c.drawLine(x, y, x + 60 + 60 * (j % 3), y, P("#FFFFFF", 0.5 * (1 - 0.7 * n), stroke=3 + j * 0.6)) for x in range(int(OX) + (j * 137) % 260, int(OX + OW), 330)]
    c.restore(); c.drawPath(q, P("#FFFFFF", 0.0)); [c.drawCircle(x, e + (10 + 14 * water) * math.sin(x * 0.006 + t * 1.4), 7 * cl(water * 4), P("#FFFFFF", 0.8 * (1 - 0.6 * n))) for x in range(int(OX), int(OX + OW), 26)]
def pl_sea(c, n):
    _open_sky(c, n, y=640); c.drawRect(R(OX, 620, OW, 640), P(shader=lin((0, 620), (0, 1220), [(0, lit("#2C86C6", n), 1), (1, lit("#123E7C", n), 1)])))
def al_sea(c, t, n):
    for j in range(6):
        y = 660 + j * j * 13 + j * 22; q = skia.Path(); q.moveTo(OX, OY + OH); s = 1 + j * 0.35
        for x in range(int(OX), int(OX + OW) + 30, 30): q.lineTo(x, y + 13 * s * math.sin(x * 0.012 / s + t * (1.5 - 0.1 * j) + j * 1.7))
        q.lineTo(OX + OW, OY + OH); q.close(); c.drawPath(q, P(lit(mix("#3C9BD6", "#154A8C", j / 6), n), 0.92)); [c.drawLine(x, y - 5 + 13 * s * math.sin(x * 0.012 / s + t * (1.5 - 0.1 * j) + j * 1.7), x + 50 * s, y - 5 + 13 * s * math.sin((x + 50 * s) * 0.012 / s + t * (1.5 - 0.1 * j) + j * 1.7), P("#FFFFFF", 0.45 * (1 - 0.6 * n), stroke=4)) for x in range(int(OX) + j * 90, int(OX + OW), int(300 * s))]
    b = 5 * math.sin(t * 1.5); c.save(); c.translate(0, b); [rr(c, 330 + j * 4, 928 + j * 22, 1260 - j * 8, 26, 12, P(lit(mix("#B97B5B", INK, 0.12 * j), n))) for j in range(3)]; [c.drawRect(R(x, 922, 20, 78), P(lit("#F3DDBF", n))) for x in (440, 1460)]; c.restore()          # the raft anyone stands on
def pl_deep(c, n):
    _back(c, [(0, mix("#1E78B4", "#05061C", n), 1), (0.45, mix("#0F3E7A", "#05061C", n), 1), (1, mix("#0A1C4A", "#05061C", n), 1)])
    for x in (420, 900, 1420): c.drawPath(poly([(x, OY), (x + 120, OY), (x - 60, 960), (x - 330, 960)]), P("#A5E6EC", 0.10 * (1 - n), blur=16))
    _hills(c, 850, 50, mix("#123A6B", "#070922", n), 14); _hills(c, 940, 26, mix("#C9A98F", "#141034", 0.45 + 0.5 * n), 3)
    for x, h_ in ((60, 420), (130, 330), (1770, 460), (1850, 300), (1000, 180)):
        q = skia.Path(); q.moveTo(x, 990); [q.lineTo(x + 18 * math.sin(j * 0.9 + x), 990 - h_ * j / 9) for j in range(1, 10)]; c.drawPath(q, P(mix("#2F8258", "#070922", n), stroke=17)); [c.drawOval(R(x + 18 * math.sin(j * 0.9 + x) - (44 if j % 2 else 0), 975 - h_ * j / 9, 46, 17), P(mix("#3F9E68", "#070922", n))) for j in range(2, 10)]
    for x, col in ((420, CORAL), (1330, "#F58FA0"), (1500, "#F4B04F")): [c.drawLine(x, 1000, x + 90 * math.cos(math.radians(a)), 1000 + 110 * math.sin(math.radians(a)), P(mix(col, "#070922", 0.2 + 0.7 * n), stroke=19)) for a in (-140, -105, -75, -40)]
def al_deep(c, t, n):
    for i, (x, y, z) in enumerate(_ST[70:104]): yy = 1000 - ((y * 1000 + t * (60 + 90 * z)) % 1060); c.drawCircle(x * 1960 + math.sin(t * 2 + i) * 9, yy, 4 + 10 * z, P("#CFF3FF", 0.5 * (1 - 0.6 * n), stroke=3))
    for i in range(6): x = ((i * 390 + t * 74) % 2300) - 190; y = 300 + (i * 97) % 380 + 8 * math.sin(t * 2 + i); _fish(c, x, y, 0.5, t + i, lit(["#F4B04F", "#F58FA0", "#5CB8B2"][i % 3], 0.35 + 0.6 * n))
def _fish(c, x, y, s, t, col):
    c.save(); c.translate(x, y); c.scale(s, s); w_ = math.sin(t * 9) * 14; c.drawPath(poly([(-62, 0), (-118, -40 + w_), (-104, 0), (-118, 40 + w_)]), P(mix(col, INK, 0.2))); q = skia.Path(); q.moveTo(-76, 0); q.cubicTo(-30, -70, 60, -62, 96, 0); q.cubicTo(60, 62, -30, 70, -76, 0); q.close(); c.drawPath(q, P(col)); c.save(); c.clipPath(q, True); [c.drawRect(R(x_, -80, 17, 160), P(PAPER, 0.75)) for x_ in (-32, 18)]; c.restore()
    c.drawPath(poly([(-10, -50), (26, -88), (44, -46)]), P(mix(col, INK, 0.2))); c.drawCircle(62, -12, 13, P("#FFFFFF")); c.drawCircle(65, -11, 7, P(INK)); c.restore()
def pl_lab(c, n):
    _back(c, [(0, lit("#DDEBF7", n), 1), (1, lit("#F4F8FF", n), 1)]); [c.drawRect(R(x, OY, 4, 1000), P(lit("#BFD3EA", n))) for x in range(-200, 2200, 240)]
    rr(c, 640, 120, 640, 400, 12, P(lit("#2F4A7A", n))); rr(c, 660, 140, 600, 360, 6, P(lit("#1D2F5C", n))); c.drawLine(720, 450, 1210, 450, P(lit("#A5E6EC", n), stroke=5)); c.drawLine(720, 450, 720, 180, P(lit("#A5E6EC", n), stroke=5))
    q = skia.Path(); q.moveTo(724, 440); q.cubicTo(900, 430, 960, 380, 1010, 300); q.cubicTo(1060, 220, 1120, 200, 1205, 190); c.drawPath(q, P(lit(SUN, n), stroke=9)); [c.drawCircle(x, y, 11, P(lit(CORAL, n))) for x, y in ((850, 418), (1010, 300), (1160, 195))]
    for x in (120, 1420): rr(c, x, 190, 380, 26, 5, P(lit("#8E84B8", n))); rr(c, x, 380, 380, 26, 5, P(lit("#8E84B8", n)))
    r = random.Random(12)
    for x0, y0 in ((130, 190), (1430, 190), (130, 380), (1430, 380)):
        for j in range(5): col = r.choice([CORAL, SUN, "#3FA7A0", "#8C7BD6", "#F58FA0"]); x, h_ = x0 + 16 + j * 74, 60 + 50 * r.random(); rr(c, x, y0 - h_, 46, h_, 10, P(lit("#FFFFFF", n), 0.8)); rr(c, x, y0 - h_ * 0.6, 46, h_ * 0.6, 10, P(lit(col, n)))
    c.drawRect(R(OX, 700, OW, 30), P(lit("#FFFFFF", n))); c.drawRect(R(OX, 730, OW, 130), P(lit("#5CB8B2", n))); [rr(c, x, 748, 250, 96, 8, P(lit("#7ACDC6", n))) for x in range(-220, 2200, 280)]; c.drawRect(R(OX, 860, OW, 400), P(lit("#BFC9E6", n))); [c.drawLine(x, 860, 960 + (x - 960) * 1.6, 1220, P(lit("#A6B2D6", n), stroke=4)) for x in range(-500, 2500, 210)]
def al_lab(c, t, n):
    for x, col in ((330, "#3FA7A0"), (1560, CORAL)):
        q = poly([(x - 26, 560), (x + 26, 560), (x + 26, 610), (x + 80, 700), (x - 80, 700), (x - 26, 610)]); c.drawPath(q, P(lit("#FFFFFF", n), 0.75)); c.save(); c.clipPath(q, True); c.drawRect(R(x - 90, 648 + 4 * math.sin(t * 4), 180, 60), P(lit(col, n))); [c.drawCircle(x - 40 + j * 20, 700 - ((t * 50 + j * 23) % 60), 6, P("#FFFFFF", 0.7)) for j in range(5)]; c.restore()
def _lands(c, n, col="#7FC98A", ed="#3F9E68"):
    for sd, (bx, by, sx, sy) in enumerate(((430, 330, 230, 170), (560, 640, 130, 190), (980, 290, 190, 130), (1010, 560, 170, 210), (1420, 330, 300, 190), (1560, 690, 150, 90))):
        r = random.Random(sd + 40); N = 15; pts = [(bx + sx * (0.72 + 0.38 * r.random()) * math.cos(6.283 * i / N), by + sy * (0.7 + 0.4 * r.random()) * math.sin(6.283 * i / N)) for i in range(N)]; g = skia.Path(); g.moveTo((pts[-1][0] + pts[0][0]) / 2, (pts[-1][1] + pts[0][1]) / 2)
        for i in range(N): a, b = pts[i], pts[(i + 1) % N]; g.quadTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        c.save(); c.translate(6, 10); c.drawPath(g, P(lit(ed, n))); c.restore(); c.drawPath(g, P(lit(col, n)))
def pl_map(c, n):
    c.drawRect(R(OX, OY, OW, OH), P(lit("#B97B5B", n))); [c.drawRect(R(OX, y, OW, 5), P(lit("#9A6148", n))) for y in range(-100, 1300, 118)]; c.drawRect(R(76, 56, 1790, 880), P(INK, 0.30, blur=16)); rr(c, 60, 34, 1800, 880, 8, P(lit("#CDEBEE", n)))
    [c.drawLine(x, 34, x, 914, P(lit("#A3D3DC", n), stroke=3)) for x in range(180, 1860, 150)]; [c.drawLine(60, y, 1860, y, P(lit("#A3D3DC", n), stroke=3)) for y in range(130, 914, 130)]; _lands(c, n)
    rr(c, 60, 34, 1800, 880, 8, P(lit(PAPER, n), stroke=18)); c.drawCircle(1740, 800, 62, P(lit(PAPER, n))); [c.drawPath(poly([(1740 + 14 * math.cos(math.radians(a + 90)), 800 + 14 * math.sin(math.radians(a + 90))), (1740 + 58 * math.cos(math.radians(a)), 800 + 58 * math.sin(math.radians(a))), (1740 - 14 * math.cos(math.radians(a + 90)), 800 - 14 * math.sin(math.radians(a + 90)))]), P(lit(CORAL if a == -90 else INK, n))) for a in (0, 90, 180, -90)]; _boards(c, 934, "#8C5A4A", n)
def al_map(c, t, n):
    pts = [(430, 640), (700, 470), (980, 560), (1240, 380), (1480, 330)]; k = cl(t / 1.6)
    for j in range(44): u = j / 43 * 4; a = min(3, int(u)); x, y = lerp(pts[a][0], pts[a + 1][0], u - a), lerp(pts[a][1], pts[a + 1][1], u - a) - 34 * math.sin((u - a) * math.pi); c.drawCircle(x, y, 7, P(lit(CORAL, n * 0.6), 1.0 if j / 43 <= k else 0.0))
    x, y = pts[-1]; b = 24 * abs(math.sin(t * 3.4)) * math.exp(-max(0, t - 1.6)); c.drawOval(R(x - 26, y - 6, 52, 14), P(INK, 0.3)); c.drawPath(poly([(x, y), (x - 34, y - 74 - b), (x + 34, y - 74 - b)]), P(lit(CORAL, n * 0.6))); c.drawCircle(x, y - 88 - b, 38, P(lit(CORAL, n * 0.6))); c.drawCircle(x, y - 88 - b, 15, P(lit(PAPER, n * 0.6))); c.drawCircle(x, y, 20 + 30 * (t % 1.2), P(lit(CORAL, 0), 0.6 * (1 - (t % 1.2) / 1.2), stroke=5))
def pl_space(c, n):
    _back(c, [(0, "#0B0A2C", 1), (0.6, "#1C1652", 1), (1, "#3A1F6B", 1)]); milky(c, 0.9, -18, 380); stars(c, 0.6, 0.0, n=620, h=960)
    c.drawCircle(960, 2360, 1480, P(shader=rad((1300, 900), 1500, [(0, lit("#C9C2E0", n * 0.7), 1), (0.6, lit("#8E84B8", n * 0.7), 1), (1, lit("#4B3F7E", n * 0.7), 1)])))
    for x, y, z in ((300, 1010, 70), (720, 960, 44), (1180, 1010, 88), (1580, 1000, 52), (960, 1060, 40), (90, 1080, 60)): c.drawOval(R(x - z, y - z * 0.3, 2 * z, z * 0.6), P(lit("#5B5192", n * 0.7))); c.drawOval(R(x - z * 0.92, y - z * 0.3 + 6, 1.84 * z, z * 0.5), P(lit("#A79DCB", n * 0.7)))
def al_space(c, t, n):
    stars(c, 0.8, t, dx=-t * 12, n=160, h=880); u = (t * 0.55) % 1.6; x, y = 1750 - u * 900, 90 + u * 330
    if u < 1: c.drawLine(x, y, x + 150 * (1 - u), y - 55 * (1 - u), P("#FFFFFF", 0.9 * (1 - u), stroke=5))
def pl_body(c, n):
    c.drawRect(R(OX, OY, OW, OH), P(shader=rad((960, 470), 1300, [(0, lit("#7A1F3A", n), 1), (0.35, lit("#B8364A", n), 1), (0.75, lit("#F2785C", n), 1), (1, lit("#F58FA0", n), 1)])))
    for k, m in enumerate((1.0, 0.76, 0.56, 0.40)):
        q = skia.Path(); N = 90
        for i in range(N + 1): a = 2 * math.pi * i / N; rr_ = 1 + 0.055 * math.sin(9 * a + k * 2) + 0.03 * math.sin(4 * a + k); x, y = 960 + 1180 * m * rr_ * math.cos(a), 480 + 660 * m * rr_ * math.sin(a); (q.moveTo if i == 0 else q.lineTo)(x, y)
        c.drawPath(q, P(lit(mix("#F2785C", "#5A1230", 0.24 * k + 0.1), n), 0.75)); c.drawPath(q, P(lit("#FFB0A0", n), 0.35, stroke=10))
    q = skia.Path(); q.moveTo(OX, 960); q.cubicTo(400, 860, 1500, 860, OX + OW, 960); q.lineTo(OX + OW, 1300); q.lineTo(OX, 1300); q.close(); c.drawPath(q, P(shader=lin((0, 880), (0, 1220), [(0, lit("#F58FA0", n), 1), (1, lit("#B8364A", n), 1)])))
    for x in range(-200, 2160, 190): c.drawOval(R(x, 975 + (x % 3) * 30, 120, 22), P(lit("#FFC1BC", n), 0.5))
def al_body(c, t, n):
    for i, (x, y, z) in enumerate(_ST[110:136]):
        u = (x + t * (0.12 + 0.16 * z)) % 1.0; s = 0.35 + 1.1 * z; px, py = -160 + u * 2240, 190 + y * 560 + 16 * math.sin(t * 2 + i); c.save(); c.translate(px, py); c.rotate(30 * math.sin(t + i)); col = lit(CORAL if i % 5 else "#FFF3DF", n)
        c.drawOval(R(-46 * s, -30 * s, 92 * s, 60 * s), P(mix(col, "#5A1230", 0.25))); c.drawOval(R(-44 * s, -32 * s, 86 * s, 54 * s), P(col)); c.drawOval(R(-20 * s, -15 * s, 40 * s, 22 * s), P(mix(col, "#5A1230", 0.35))); c.restore()
STAGES = [("#5E4BB8", "#8C7BD6", SUN), ("#2F8F8A", "#5CB8B2", PAPER), ("#D9573F", "#F2785C", SUN), ("#2C6FB0", "#4FA3D1", PAPER), ("#B44C78", "#F58FA0", PAPER), ("#C9820F", "#FFC531", CORAL)]
def pl_stage(c, n, hue=0):
    a, b, s = STAGES[hue % len(STAGES)]; _back(c, [(0, lit(a, n), 1), (1, lit(b, n), 1)]); c.drawCircle(960, 470, 560, P(lit(mix(b, "#FFFFFF", 0.22), n))); c.drawCircle(960, 470, 430, P(lit(mix(b, "#FFFFFF", 0.38), n)))
    for j in range(22): x, y, z = _ST[150 + j + hue * 5]; x, y = OX + 80 + x * (OW - 160), 20 + y * 760; (c.drawCircle(x, y, 8 + 12 * z, P(lit(s, n), 0.65)) if j % 3 else c.drawLine(x - 16, y, x + 16, y, P(lit(s, n), 0.65, stroke=9)))
    c.drawOval(R(OX, 850, OW, 560), P(lit(mix(a, INK, 0.30), n))); c.drawOval(R(OX + 60, 868, OW - 120, 560), P(lit(mix(a, INK, 0.16), n)))
def al_stage(c, t, n): [c.drawCircle(960, 470, 430 + 130 * ((t * 0.45 + j / 3) % 1), P("#FFFFFF", 0.30 * (1 - ((t * 0.45 + j / 3) % 1)) * (1 - 0.6 * n), stroke=6)) for j in range(3)]
def _berg(c, x, y, s, n, seed):
    r = random.Random(seed); top = [(x - 1.0 * s, y), (x - 0.72 * s, y - (0.5 + 0.2 * r.random()) * s), (x - 0.30 * s, y - (0.8 + 0.3 * r.random()) * s), (x + 0.05 * s, y - (1.0 + 0.35 * r.random()) * s), (x + 0.45 * s, y - (0.66 + 0.2 * r.random()) * s), (x + 1.0 * s, y)]
    c.drawPath(poly(top), P(lit("#E6F7FF", n))); c.drawPath(poly([top[3], top[4], top[5], (x + 0.18 * s, y)]), P(lit("#8FCBEA", n))); c.drawPath(poly([top[2], top[3], (x + 0.18 * s, y), (x - 0.12 * s, y)]), P(lit("#C2E7F7", n))); c.drawLine(*top[2], x - 0.12 * s, y, P(lit("#A5D8F0", n), stroke=5))
def pl_ice(c, n):
    _open_sky(c, n, "#7FC4EC", "#CDEBF7", "#F6FBFF", 700); _berg(c, 330, 720, 380, n, 1); _berg(c, 1560, 730, 460, n, 2); _berg(c, 960, 712, 250, n, 5); c.drawRect(R(OX, 706, OW, 100), P(lit("#5FB3DE", n)))
    for x in range(-200, 2200, 260): c.drawPath(poly([(x, 750), (x + 150, 744), (x + 170, 768), (x + 20, 776)]), P(lit("#E6F7FF", n)))
    _hills(c, 815, 22, lit("#DDF1FB", n), 9); _hills(c, 900, 22, lit("#F6FBFF", n), 17); [c.drawOval(R(x, 960 + (x % 5) * 18, 130, 12), P(lit("#BFE0F2", n))) for x in range(-180, 2200, 220)]
def al_ice(c, t, n): [c.drawCircle((x * 2100 - 90 + 30 * math.sin(t + i) - t * 26) % 2100 - 60, (y * 1100 + t * (60 + 90 * z)) % 1120 - 20, 3 + 5 * z, P("#FFFFFF", 0.9)) for i, (x, y, z) in enumerate(_ST[200:252])]
def pl_field(c, n):
    _open_sky(c, n, y=640); _hills(c, 640, 60, lit("#8FD0A0", n), 31); _hills(c, 720, 46, lit("#74C878", n), 12); c.drawPath(poly([(1380, 690), (1380, 520), (1470, 440), (1560, 520), (1560, 690)]), P(lit(CORAL, n))); c.drawPath(poly([(1360, 526), (1470, 424), (1580, 526), (1560, 540), (1470, 456), (1380, 540)]), P(lit(PAPER, n))); rr(c, 1436, 590, 68, 100, 4, P(lit("#7A2B2B", n)))
    c.drawRect(R(OX, 780, OW, 480), P(lit("#F4C55A", n)))
    for j in range(-14, 15): c.drawLine(960 + j * 66, 780, 960 + j * 210, OY + OH, P(lit("#C98F2E", n), stroke=9))
    for a, y in enumerate((800, 850, 920)): [(c.drawLine(x, y + 46, x + 4, y - 10, P(lit("#D9A23A", n), stroke=6 + a)), c.drawOval(R(x - 7, y - 40, 20, 42), P(lit("#FFE08A", n)))) for x in range(int(OX) + a * 17, int(OX + OW), 66 + a * 12)]
    tree(c, 210, 800, 1.25, n, 0.4, 2)
def pl_mountain(c, n):
    _open_sky(c, n, "#4FA3D1", "#BFE6F2", "#FFE9CF", 760)
    for x, y, s, col in ((250, 800, 560, "#6D7FB8"), (1650, 800, 620, "#5F6EA8"), (980, 800, 760, "#4B5794")):
        top = y - s * 0.92; c.drawPath(poly([(x - s * 0.8, y), (x, top), (x + s * 0.8, y)]), P(lit(col, n))); c.drawPath(poly([(x, top), (x + s * 0.8, y), (x + s * 0.12, y)]), P(lit(mix(col, INK, 0.25), n))); k = 0.30; c.drawPath(poly([(x, top), (x + 0.8 * s * k, top + 0.92 * s * k), (x + 0.10 * s, top + 0.20 * s), (x + 0.02 * s, top + 0.30 * s), (x - 0.09 * s, top + 0.19 * s), (x - 0.8 * s * k, top + 0.92 * s * k)]), P(lit("#FFFFFF", n)))
    _hills(c, 800, 30, lit("#3F8E6A", n), 19); [_pine(c, x, 850 + (x % 7) * 5, 1.0 + (x % 5) * 0.12, n) for x in (-90, 60, 190, 1690, 1800, 1930)]; _hills(c, 900, 18, lit("#74C878", n), 5); c.drawPath(poly([(880, 880), (1000, 880), (1330, OY + OH), (560, OY + OH)]), P(lit("#F3DDBF", n)))
def pl_city(c, n):
    _open_sky(c, n, "#4B6FC0", "#F5B8A6", "#FFD98A", 860); ql = cl((n - 0.35) * 2); r = random.Random(77)
    for lay, (col, base, lo, hi) in enumerate((("#8C7BD6", 900, 420, 740), ("#5E4BB8", 930, 300, 600))):
        x = OX
        while x < OX + OW:
            w_, h_ = 110 + r.random() * 120, lo + r.random() * (hi - lo); c.drawRect(R(x, base - h_, w_, h_ + 400), P(lit(col, n))); c.drawRect(R(x + w_ - 18, base - h_, 18, h_ + 400), P(lit(mix(col, INK, 0.3), n)))
            for a in range(int(h_ // 52)):
                for b in range(int(w_ // 34)):
                    if r.random() < 0.55: c.drawRect(R(x + 13 + b * 33, base - h_ + 20 + a * 50, 16, 26), P(mix(lit(mix(col, "#FFE9CF", 0.5), n), "#FFD773", ql if r.random() < 0.8 else 0)))
            if r.random() < 0.4: c.drawRect(R(x + w_ / 2 - 4, base - h_ - 70, 8, 70), P(lit(col, n)))
            x += w_ + 8
    c.drawRect(R(OX, 876, OW, 400), P(lit("#C9A98F", n))); c.drawRect(R(OX, 846, OW, 44), P(lit("#F3DDBF", n))); c.drawRect(R(OX, 890, OW, 12), P(INK, 0.25)); rr(c, 1560, 720, 210, 130, 8, P(lit("#D9CDE6", n))); [c.drawRect(R(1580, 744 + j * 26, 170, 9), P(lit("#8E84B8", n))) for j in range(4)]; rr(c, 120, 640, 180, 170, 16, P(lit("#8C5A4A", n))); c.drawPath(poly([(104, 646), (316, 646), (210, 570)]), P(lit("#6B4438", n))); [c.drawRect(R(x, 808, 12, 50), P(lit("#6B4438", n))) for x in (136, 272)]
def pl_cave(c, n):
    _back(c, [(0, "#1D1436", 1), (1, "#3B2A5E", 1)]); c.drawCircle(960, 620, 760, P(shader=rad((960, 640), 760, [(0, mix("#F4B04F", "#241C46", 0.25 + 0.6 * n), 0.85), (1, "#3B2A5E", 0.0)]))); r = random.Random(3)
    q = [(OX, OY), (OX, 330)]; x = OX
    while x < OX + OW: w_ = 90 + r.random() * 130; q += [(x + w_ * 0.5, 130 + r.random() * 330), (x + w_, 90 + r.random() * 70)]; x += w_
    c.drawPath(poly(q + [(OX + OW, OY)]), P(mix("#5B4A8E", INK, 0.3 + 0.4 * n))); _hills(c, 880, 40, mix("#6B4F86", INK, 0.2 + 0.5 * n), 26)
    for x, h_ in ((120, 210), (300, 130), (1650, 240), (1810, 160)): c.drawPath(poly([(x - 60, 930), (x + 60, 930), (x + 8, 930 - h_), (x - 8, 930 - h_)]), P(mix("#5B4A8E", INK, 0.25 + 0.4 * n)))
    [c.drawPath(poly([(x, 1030), (x + 120, 1030), (x + 140, 1060), (x - 10, 1060)]), P(mix("#8C5A4A", INK, 0.2 + 0.4 * n))) for x in range(-200, 2160, 240)]; c.drawRect(R(OX, 1020, OW, 12), P(mix("#D9CDE6", INK, 0.3 + 0.4 * n))); c.drawRect(R(OX, 1062, OW, 14), P(mix("#D9CDE6", INK, 0.3 + 0.4 * n)))
def al_cave(c, t, n):
    for x in (520, 1400): k = 0.8 + 0.2 * math.sin(t * 9 + x); c.drawCircle(x, 470, 210, P(shader=rad((x, 470), 210, [(0, "#FFD98A", 0.55 * k), (1, "#FFC95A", 0.0)]))); c.drawLine(x, 180, x, 430, P(INK, stroke=6)); rr(c, x - 26, 430, 52, 72, 12, P("#FFE9A8")); rr(c, x - 32, 420, 64, 16, 6, P(INK)); rr(c, x - 32, 496, 64, 14, 6, P(INK))
def pl_desert(c, n):
    _open_sky(c, n, "#F2A65A", "#FFD98A", "#FFF0CC", 720); put_kept(c, kept("haze", -900, -900, 1800, 1800, _haze, 0.25), (1 - n), 1300) if n < 1 else None
    _hills(c, 700, 70, lit("#E8A95C", n), 41); _hills(c, 800, 60, lit("#F0BC72", n), 23); _hills(c, 905, 30, lit("#F8D08A", n), 6)
    for x, y, s in ((240, 850, 1.1), (1680, 870, 1.35)): rr(c, x - 24 * s, y - 270 * s, 48 * s, 280 * s, 24 * s, P(lit("#3F9E68", n))); rr(c, x - 100 * s, y - 200 * s, 36 * s, 110 * s, 18 * s, P(lit("#3F9E68", n))); rr(c, x - 100 * s, y - 120 * s, 100 * s, 34 * s, 17 * s, P(lit("#3F9E68", n))); rr(c, x + 66 * s, y - 230 * s, 36 * s, 120 * s, 18 * s, P(lit("#2F8258", n))); rr(c, x, y - 142 * s, 100 * s, 34 * s, 17 * s, P(lit("#2F8258", n)))
def al_dust(c, t, n): [c.drawLine((x * 2200 + t * (150 + 200 * z)) % 2200 - 140, 620 + y * 440, (x * 2200 + t * (150 + 200 * z)) % 2200 - 80, 620 + y * 440, P(lit("#FFF3DF", n), 0.5, stroke=3)) for x, y, z in _ST[260:284]]
def pl_class(c, n):
    _back(c, [(0, lit("#FFE3A8", n), 1), (1, lit("#FFF3DF", n), 1)]); rr(c, 470, 120, 980, 480, 12, P(lit("#8C5A4A", n))); rr(c, 492, 142, 936, 436, 6, P(lit("#2F6F5E", n)))
    q = skia.Path(); q.moveTo(560, 480); q.cubicTo(660, 200, 780, 200, 880, 480); c.drawPath(q, P(lit("#EAF7EE", n), 0.8, stroke=7)); c.drawCircle(1130, 330, 84, P(lit("#EAF7EE", n), 0.8, stroke=7)); c.drawLine(1130, 330, 1130, 246, P(lit("#EAF7EE", n), 0.8, stroke=7)); [c.drawLine(1250, 440 + j * 34, 1390, 440 + j * 34, P(lit("#EAF7EE", n), 0.6, stroke=6)) for j in range(3)]
    _window(c, 110, 170, 250, 330, n); rr(c, 1560, 180, 250, 170, 6, P(lit("#4FA3D1", n))); _hills_in(c, 1560, 180, 250, 170, n); c.drawRect(R(OX, 720, OW, 26), P(lit("#5CB8B2", n))); _boards(c, 846, "#D9A868", n)
    for x in (180, 960, 1740): rr(c, x - 190, 770, 380, 28, 6, P(lit("#B97B5B", n))); [c.drawRect(R(x + d, 796, 14, 110), P(lit("#5B3A34", n))) for d in (-170, 156)]; rr(c, x - 60, 744, 90, 26, 4, P(lit(CORAL, n))); rr(c, x - 52, 722, 80, 22, 4, P(lit("#5E4BB8", n)))
def pl_road(c, n):
    _open_sky(c, n, y=620); _hills(c, 620, 54, lit("#7FB8C9", n), 51); _hills(c, 668, 26, lit("#74C878", n), 13); c.drawRect(R(OX, 690, OW, 560), P(lit("#8FCB7A", n))); c.drawPath(poly([(900, 660), (1020, 660), (2050, OY + OH), (-130, OY + OH)]), P(lit("#605B8F", n))); c.drawPath(poly([(900, 660), (908, 660), (-60, OY + OH), (-130, OY + OH)]), P(lit(PAPER, n))); c.drawPath(poly([(1012, 660), (1020, 660), (2050, OY + OH), (1980, OY + OH)]), P(lit(PAPER, n)))
    for x, y, s in ((560, 730, 0.34), (380, 800, 0.55), (90, 930, 0.95), (1350, 730, 0.34), (1530, 800, 0.55), (1830, 930, 0.95)): _pine(c, x, y, s * 1.7, n)
def al_road(c, t, n):
    for j in range(7): u = ((j + t * 1.3) % 7) / 7; y0, y1 = 664 + 560 * u * u, 664 + 560 * min(1.2, (u + 0.05)) ** 2; w0, w1 = 3 + 26 * u * u, 3 + 26 * (u + 0.05) ** 2; c.drawPath(poly([(960 - w0, y0), (960 + w0, y0), (960 + w1, y1), (960 - w1, y1)]), P(lit("#FFE9B0", n)))
def _none(c, t, n): pass
PLACES = {
    "street": dict(says=("street", "town", "neighbourhood", "neighborhood", "pavement", "shop", "neighbour", "neighbor"), draw=None, alive=_none, tint="#FFF6C8"),
    "sky": dict(says=("sky", "horizon", "noon", "daylight", "air", "atmosphere", "wind"), draw=pl_sky, alive=al_sky, tint="#FFF6C8"),
    "room": dict(says=("room", "bedroom", "home", "sofa", "wall", "floor", "ceiling"), draw=pl_room, alive=al_motes, tint="#FFF6C8"),
    "kitchen": dict(says=("kitchen", "breakfast", "dinner", "fridge", "stove", "tap"), draw=pl_kitchen, alive=al_motes, tint="#FFF6C8"),
    "beach": dict(says=("beach", "shore", "sand", "coast", "tide", "island"), draw=pl_beach, alive=al_beach, tint="#FFF6C8"),
    "sea": dict(says=("sea", "ocean", "wave", "tsunami", "flood"), draw=pl_sea, alive=al_sea, tint="#DDF6FF"),
    "deep": dict(says=("deep", "seabed", "seafloor", "underwater", "reef", "trench"), draw=pl_deep, alive=al_deep, tint="#8FE0E4"),
    "lab": dict(says=("lab", "laboratory", "experiment", "scientist", "chemical", "test"), draw=pl_lab, alive=al_lab, tint="#EAF4FF"),
    "map": dict(says=("map", "country", "continent", "border", "world", "nation"), draw=pl_map, alive=al_map, tint="#FFF3DF"),
    "space": dict(says=("space", "orbit", "star", "galaxy", "universe", "asteroid"), draw=pl_space, alive=al_space, tint="#A9C2FF"),
    "body": dict(says=("body", "blood", "vein", "muscle", "stomach", "lung", "cell"), draw=pl_body, alive=al_body, tint="#FFC1BC"),
    "ice": dict(says=("ice", "glacier", "snow", "frost", "iceberg", "arctic", "antarctica", "winter"), draw=pl_ice, alive=al_ice, tint="#CDEBF7"),
    "field": dict(says=("field", "farm", "crop", "wheat", "harvest", "farmer"), draw=pl_field, alive=al_motes, tint="#FFF1B0"),
    "mountain": dict(says=("mountain", "hill", "cliff", "peak", "valley", "forest"), draw=pl_mountain, alive=al_sky, tint="#FFE9CF"),
    "city": dict(says=("city", "skyline", "building", "roof", "rooftop", "tower", "skyscraper"), draw=pl_city, alive=_none, tint="#FFD9B0"),
    "cave": dict(says=("cave", "underground", "tunnel", "bunker", "basement", "crust"), draw=pl_cave, alive=al_cave, tint="#FFC95A"),
    "desert": dict(says=("desert", "dune", "drought", "sahara"), draw=pl_desert, alive=al_dust, tint="#FFE08A"),
    "classroom": dict(says=("school", "classroom", "class", "teacher", "lesson", "student"), draw=pl_class, alive=al_motes, tint="#FFF3C8"),
    "road": dict(says=("road", "highway", "traffic", "motorway"), draw=pl_road, alive=al_road, tint="#FFF6C8"),
    "stage": dict(says=(), draw=pl_stage, alive=al_stage, tint="#FFFFFF"),
}


# ------------------------------------------------------------------ the things: base at (0, 0), as tall as `size` says; `air` = it hangs in the air
def _lp(c, pts, col, n=0.0, a=1.0): c.drawPath(poly(pts), P(lit(col, n), a))
def pr_sun(c, t, n): sun(c, 0, -190, 118, t, on=1 - n)
def pr_moon(c, t, n):
    c.drawCircle(0, -190, 230, P(shader=rad((0, -190), 230, [(0.5, "#CFE0FF", 0.45), (1, "#CFE0FF", 0.0)]))); c.drawCircle(0, -190, 150, P("#EDE9F7")); q = skia.Path(); q.addCircle(0, -190, 150); c.save(); c.clipPath(q, True); c.drawCircle(-60, -220, 190, P("#C9C2E0", 0.0)); [c.drawCircle(x, y, r, P("#C9C2E0")) for x, y, r in ((-60, -240, 34), (40, -260, 22), (54, -150, 42), (-30, -130, 26), (-96, -170, 18))]; c.drawPath(poly([(60, -360), (170, -360), (170, 0), (20, 0)]), P("#8E84B8", 0.28, blur=26)); c.restore()
def pr_earth(c, t, n): earth(c, 0, -190, 165, t + 2, light=(-0.8, -0.35))
def pr_cup(c, t, n): c.save(); c.translate(0, -150); c.scale(4.3, 4.3); cup(c, 0, 0, 0, t, 0); c.restore(); _steam(c, 0, -330, t, 1 - n)
def _steam(c, x, y, t, a):
    for i in range(3):
        q = skia.Path(); x0 = x - 46 + i * 46; q.moveTo(x0, y); [q.lineTo(x0 + math.sin(t * 3 + i * 1.7 + j * 0.8) * j * 3.4, y - j * 15) for j in range(1, 8)]; c.drawPath(q, P("#FFFFFF", 0.5 * a, stroke=15, blur=5))
def pr_food(c, t, n):
    c.drawOval(R(-190, -46, 380, 60), P(lit("#FFFFFF", n))); c.drawOval(R(-140, -40, 280, 36), P(lit("#D9CDE6", n))); c.save(); c.translate(0, -120); c.scale(2.6, 2.6); sandwich(c, 0, 0, -6 + 2 * math.sin(t * 2), 1); c.restore(); c.drawLine(0, -300, 0, -190, P(lit(INK, n), stroke=8)); c.drawCircle(0, -308, 22, P(lit("#74C878", n)))
def pr_candle(c, t, n):
    k = 1 + 0.07 * math.sin(t * 13) + 0.05 * math.sin(t * 29); c.drawCircle(0, -350, 300, P(shader=rad((0, -350), 300, [(0, "#FFD983", 0.60 * k), (1, "#FFC95A", 0.0)]))); c.drawOval(R(-120, -40, 240, 56), P(lit("#B8483A", n * 0.4))); rr(c, -52, -250, 104, 236, 16, P(PAPER)); c.drawRect(R(14, -236, 38, 216), P("#F0CFB4")); rr(c, -52, -262, 104, 34, 17, P("#FFFFFF")); rr(c, 24, -240, 26, 96, 13, P("#FFFFFF")); c.drawLine(0, -262, 0, -292, P(INK, stroke=7))
    sw = 9 * math.sin(t * 7); q = skia.Path(); q.moveTo(-34, -300); q.cubicTo(-44, -360, -6 + sw, -390, sw, -440 * k); q.cubicTo(10 + sw, -390, 44, -360, 34, -300); q.cubicTo(20, -276, -20, -276, -34, -300); q.close(); c.drawPath(q, P("#FF8A2A")); q = skia.Path(); q.moveTo(-18, -300); q.cubicTo(-20, -340, sw * 0.6, -350, sw * 0.6, -384 * k); q.cubicTo(6, -350, 20, -340, 18, -300); q.close(); c.drawPath(q, P("#FFF1A6"))
def pr_bulb(c, t, n):
    on = 1.0 if n < 0.8 else 0.25 + 0.2 * (math.sin(t * 23) > 0.3); c.drawCircle(0, -250, 330, P(shader=rad((0, -250), 330, [(0, "#FFE9A8", 0.65 * on), (1, "#FFC95A", 0.0)]))); q = skia.Path(); q.moveTo(-50, -116); q.cubicTo(-54, -170, -122, -190, -122, -264); q.cubicTo(-122, -400, 122, -400, 122, -264); q.cubicTo(122, -190, 54, -170, 50, -116); q.close(); c.drawPath(q, P(mix("#6F6A9A", "#FFE58A", on))); c.drawPath(q, P("#FFFFFF", 0.5, stroke=6)); c.drawPath(poly([(-30, -120), (-44, -240), (-14, -210), (0, -250), (14, -210), (44, -240), (30, -120)], False), P(CORAL, stroke=8)); [rr(c, -48, -112 + j * 30, 96, 24, 10, P(lit("#8E84B8" if j % 2 else "#D9CDE6", n * 0.5))) for j in range(3)]; c.drawCircle(0, -16, 18, P(INK))
def pr_thermometer(c, t, n, v=None):
    cold = (v or {}).get("cold", 0.0) or n; k = lerp(0.82, 0.14, cold) + 0.012 * math.sin(t * 3); rr(c, -62, -420, 124, 330, 62, P(lit("#FFFFFF", n * 0.6))); c.drawCircle(0, -84, 92, P(lit("#FFFFFF", n * 0.6))); col = mix(CORAL, "#3FB4E6", cold); c.drawCircle(0, -84, 68, P(col)); rr(c, -24, -120 - 270 * k, 48, 290 * k, 24, P(col)); [c.drawLine(30, -150 - j * 42, 58 if j % 2 else 70, -150 - j * 42, P(lit(INK, 0), stroke=6)) for j in range(6)]; c.drawCircle(-22, -106, 16, P("#FFFFFF", 0.6))
def pr_clock(c, t, n):
    c.drawCircle(8, -192, 190, P(INK, 0.25, blur=8)); c.drawCircle(0, -200, 190, P(lit("#2B2458", n * 0.4))); c.drawCircle(0, -200, 172, P(lit(CORAL, n * 0.6))); c.drawCircle(0, -200, 150, P(lit(PAPER, n * 0.6))); [c.drawLine(136 * math.sin(a), -200 - 136 * math.cos(a), (112 if j % 3 == 0 else 124) * math.sin(a), -200 - (112 if j % 3 == 0 else 124) * math.cos(a), P(INK, stroke=9 if j % 3 == 0 else 5)) for j, a in ((j, j * math.pi / 6) for j in range(12))]
    a = t * 1.6; c.drawLine(0, -200, 74 * math.sin(a / 12 - 0.3), -200 - 74 * math.cos(a / 12 - 0.3), P(INK, stroke=14)); c.drawLine(0, -200, 116 * math.sin(a), -200 - 116 * math.cos(a), P(INK, stroke=10)); c.drawLine(0, -200, 122 * math.sin(round(t * 4) * 0.52), -200 - 122 * math.cos(round(t * 4) * 0.52), P(CORAL, stroke=5)); c.drawCircle(0, -200, 13, P(CORAL)); [c.drawLine(x, -20, x * 1.3, 0, P(lit("#2B2458", n * 0.4), stroke=20)) for x in (-90, 90)]
def pr_fire(c, t, n):
    c.drawCircle(0, -150, 420, P(shader=rad((0, -150), 420, [(0, "#FFB347", 0.55 + 0.05 * math.sin(t * 11)), (1, "#FF8A2A", 0.0)]))); [rr(c, x - 120, -34 + (i % 2) * 10, 240, 34, 17, P(mix("#8C5A4A", INK, 0.2 * i))) for i, x in enumerate((-40, 40, 0))]
    for m, col, sp in ((1.0, CORAL, 7), (0.74, "#FF8A2A", 9), (0.5, SUN, 11), (0.27, "#FFF1A6", 13)):
        q = skia.Path(); q.moveTo(-130 * m, -30); pts = [(-140, -130), (-84, -250), (-60, -170), (-6, -400), (40, -210), (76, -290), (142, -120)]; px, py = -130 * m, -30
        for i, (x, y) in enumerate(pts): x, y = x * m + 12 * math.sin(t * sp + i * 1.3), -30 + (y + 30) * m * (1 + 0.06 * math.sin(t * sp + i)); q.quadTo(px + (x - px) * 0.1, (py + y) / 2, x, y); px, py = x, y
        q.quadTo(140 * m, -60, 130 * m, -30); q.close(); c.drawPath(q, P(col))
    for i in range(6): u = (t * 0.7 + i / 6) % 1; c.drawCircle(-90 + i * 36 + 20 * math.sin(t * 3 + i), -260 - 190 * u, 6 * (1 - u) + 1, P(SUN, 1 - u))
def pr_boat(c, t, n):
    c.save(); c.rotate(3.5 * math.sin(t * 1.6)); _lp(c, [(-230, -120), (240, -120), (170, -4), (-160, -4)], CORAL, n); _lp(c, [(-214, -86), (222, -86), (204, -58), (-198, -58)], PAPER, n); c.drawRect(R(-8, -400, 14, 284), P(lit("#5B3A34", n))); _lp(c, [(16, -392), (16, -150), (190, -150)], PAPER, n); _lp(c, [(-18, -360), (-18, -150), (-150, -150)], SUN, n); rr(c, -150, -168, 90, 50, 6, P(lit("#5CB8B2", n))); c.drawCircle(-104, -142, 13, P(lit("#A5E6EC", n))); c.restore()
def pr_fish(c, t, n): c.save(); c.translate(10 + 8 * math.sin(t * 2), -170 + 14 * math.sin(t * 2.4)); _fish(c, 0, 0, 2.0, t, lit("#F4A03F", n)); c.restore(); [c.drawCircle(190 + 8 * math.sin(t * 3 + i), -230 - ((t * 70 + i * 60) % 180), 9 + 3 * i, P("#FFFFFF", 0.7, stroke=5)) for i in range(3)]
def pr_heart(c, t, n):
    k = 1 + 0.07 * max(0, math.sin(t * 7)) ** 3; c.save(); c.translate(0, -180); c.scale(1.55 * k, 1.55 * k); [c.drawPath(skia.Path().moveTo(x0, y0).cubicTo(x0, y0 - 60, x1, y1 + 20, x1, y1), P(lit(col, n), stroke=30)) for x0, y0, x1, y1, col in ((-24, -50, -70, -130, "#4FA3D1"), (20, -56, 10, -138, CORAL), (40, -46, 84, -116, CORAL))]
    q = skia.Path(); q.moveTo(6, 112); q.cubicTo(-120, 40, -118, -76, -44, -76); q.cubicTo(-10, -76, 2, -54, 8, -40); q.cubicTo(20, -70, 60, -84, 92, -56); q.cubicTo(136, -10, 90, 70, 6, 112); q.close(); c.drawPath(q, P(lit("#D9363E", n))); c.save(); c.clipPath(q, True); c.drawCircle(-40, -30, 84, P(lit("#FF6B57", n))); c.drawPath(skia.Path().moveTo(20, -40).cubicTo(40, 0, 10, 40, 24, 90), P(lit("#8E1F30", n), stroke=8)); c.drawPath(skia.Path().moveTo(30, 0).cubicTo(60, 10, 60, 30, 74, 20), P(lit("#8E1F30", n), stroke=6)); c.restore(); c.restore()
def pr_car(c, t, n): car(c, 0, 0, 1.25, t * 0.3, "#2F9F98", n, cl((n - 0.5) * 2))
def pr_bridge(c, t, n):
    [c.drawRect(R(x, -400, 34, 400), P(lit("#B8483A", n))) for x in (-190, 156)]; [c.drawPath(skia.Path().moveTo(a, -380).quadTo((a + b) / 2, m, b, -380 if abs(b) < 200 else -150), P(lit(CORAL, n), stroke=13)) for a, b, m in ((-173, 173, -40), (-173, -330, -170), (173, 330, -170))]; [c.drawLine(x, -140, x, -380 + 170 * (1 - (x / 173) ** 2) if abs(x) < 173 else -300 + (abs(x) - 173) * 0.8, P(lit("#F2785C", n), stroke=5)) for x in range(-300, 301, 40) if abs(abs(x) - 173) > 12]
    c.drawRect(R(-330, -150, 660, 34), P(lit(INK, n * 0.3))); c.drawRect(R(-330, -156, 660, 9), P(lit(PAPER, n))); x = -330 + (t * 150) % 600; rr(c, x, -186, 64, 28, 8, P(lit(SUN, n))); [c.drawCircle(x + d, -158, 8, P(INK)) for d in (15, 49)]
def pr_scale(c, t, n):
    _lp(c, [(-130, 0), (130, 0), (90, -44), (-90, -44)], "#5E4BB8", n); rr(c, -150, -80, 300, 40, 12, P(lit("#8C7BD6", n))); c.drawCircle(0, -230, 150, P(lit("#5E4BB8", n))); c.drawCircle(0, -230, 126, P(lit(PAPER, n * 0.7))); [c.drawLine(104 * math.sin(a), -230 - 104 * math.cos(a), 120 * math.sin(a), -230 - 120 * math.cos(a), P(INK, stroke=6)) for a in (j * 0.5 - 2.5 for j in range(11))]; a = lerp(-2.3, 2.2, out3(t / 1.2)) + 0.07 * math.sin(t * 9); c.drawLine(0, -230, 98 * math.sin(a), -230 - 98 * math.cos(a), P(CORAL, stroke=12)); c.drawCircle(0, -230, 16, P(INK))
def pr_tree(c, t, n): tree(c, 0, 0, 1.12, n, t, 3)
def pr_cloud(c, t, n): cloud(c, 0 + 10 * math.sin(t), -200, 1.7, lit("#FFFFFF", n)); cloud(c, 90, -130, 1.0, lit("#D9ECF7", n)); [c.drawLine(-150 + i * 50, -60 + ((t * 190 + i * 37) % 80), -160 + i * 50, -26 + ((t * 190 + i * 37) % 80), P(lit("#3FB4E6", n * 0.4), stroke=9)) for i in range(7)]
def pr_phone(c, t, n):
    c.save(); c.rotate(-5 + 2 * math.sin(t * 24) * (t % 1.4 < 0.4)); rr(c, -118, -420, 236, 420, 34, P(lit(INK, n * 0.2))); rr(c, -102, -396, 204, 372, 20, P("#4FA3D1")); c.drawRect(R(-102, -300, 204, 160), P("#A5E6EC")); [rr(c, -84, -276 + j * 52, (150, 110, 132)[j], 34, 17, P("#FFFFFF" if j % 2 else SUN)) for j in range(3)]; c.drawCircle(0, -80, 28, P(CORAL)); c.drawCircle(76, -372, 20, P(CORAL)); c.restore()
def pr_screen(c, t, n):
    rr(c, -250, -380, 500, 310, 18, P(lit(INK, n * 0.2))); c.drawRect(R(-228, -358, 456, 266), P("#1D2F5C")); q = skia.Path(); q.moveTo(-220, -220); [q.lineTo(-220 + j * 11, -220 - 74 * math.sin(j * 0.45 - t * 6) * math.exp(-((j - 20) / 11) ** 2)) for j in range(41)]; c.drawPath(q, P(SUN, stroke=9)); [c.drawRect(R(-200 + j * 60, -120, 36, -20 - 26 * abs(math.sin(j + t))), P("#5CB8B2")) for j in range(7)]; c.drawRect(R(-26, -70, 52, 50), P(lit("#8E84B8", n))); rr(c, -110, -26, 220, 26, 10, P(lit("#8E84B8", n)))
def pr_book(c, t, n):
    _lp(c, [(-230, -40), (0, -4), (230, -40), (230, -260), (0, -220), (-230, -260)], "#B8483A", n); [_lp(c, [(0, -26), (s * 212, -62), (s * 212, -276), (0, -240)], PAPER if s > 0 else "#F3DDBF", n) for s in (-1, 1)]; [c.drawLine(s * 30, -210 + j * 34, s * 180, -236 + j * 34, P(lit("#A78BA0", n), stroke=8)) for s in (-1, 1) for j in range(5)]
    u = (t * 0.8) % 1; a = math.pi * u; _lp(c, [(0, -26), (212 * math.cos(a), -62 - 90 * math.sin(a)), (212 * math.cos(a), -276 - 90 * math.sin(a)), (0, -240)], "#FFFFFF", n, 0.95)
def pr_bird(c, t, n): c.save(); c.translate(0, -190 + 18 * math.sin(t * 3)); [bird(c, x, y, t + k, lit(INK, 0), s) for k, (x, y, s) in enumerate(((0, 0, 4.4), (-170, 80, 2.3), (160, 100, 2.6), (110, -90, 1.8)))]; c.restore()
def pr_plant(c, t, n):
    _lp(c, [(-84, -130), (84, -130), (60, 0), (-60, 0)], CORAL, n); rr(c, -96, -150, 192, 36, 10, P(lit("#B8483A", n)))
    for a, L, col in ((-52, 210, "#3F9E68"), (-22, 270, "#74C878"), (6, 300, "#3F9E68"), (30, 250, "#74C878"), (58, 200, "#3F9E68")): a += 3 * math.sin(t * 1.6 + a); r_ = math.radians(a); ex, ey = L * math.sin(r_), -150 - L * math.cos(r_); nx, ny = math.cos(r_) * 34, math.sin(r_) * 34; q = skia.Path(); q.moveTo(0, -146); q.quadTo((ex) / 2 - nx, (ey - 150) / 2 - ny, ex, ey); q.quadTo(ex / 2 + nx, (ey - 150) / 2 + ny, 0, -146); q.close(); c.drawPath(q, P(lit(col, n)))
def pr_bottle(c, t, n):
    q = skia.Path(); q.moveTo(-82, 0); q.lineTo(-82, -220); q.cubicTo(-82, -280, -34, -290, -34, -340); q.lineTo(34, -340); q.cubicTo(34, -290, 82, -280, 82, -220); q.lineTo(82, 0); q.close(); c.drawPath(q, P(lit("#CFF3FF", n), 0.9)); c.save(); c.clipPath(q, True); y = -210; w_ = skia.Path(); w_.moveTo(-90, 0); [w_.lineTo(-90 + j * 12, y + 9 * math.sin(j * 0.6 + t * 5)) for j in range(16)]; w_.lineTo(90, 0); w_.close(); c.drawPath(w_, P(lit("#2E8FE0", n))); c.drawRect(R(-90, -150, 180, 70), P(lit(PAPER, n))); c.drawCircle(0, -115, 22, P(lit("#3FB4E6", n))); c.drawRect(R(44, -300, 16, 300), P("#FFFFFF", 0.4)); c.restore(); rr(c, -42, -380, 84, 46, 10, P(lit(CORAL, n)))
def pr_battery(c, t, n): rr(c, -50, -410, 100, 40, 12, P(lit("#8E84B8", n))); rr(c, -112, -380, 224, 380, 30, P(lit(INK, n * 0.2))); k = 4 - int((t * 1.3) % 4); [rr(c, -88, -88 - j * 88, 176, 72, 12, P([CORAL, SUN, "#74C878", "#74C878"][k - 1] if j < k else "#3A3368")) for j in range(4)]
def pr_rocket(c, t, n):
    c.save(); c.translate(3 * math.sin(t * 31), -8 * abs(math.sin(t * 3))); k = 1 + 0.2 * math.sin(t * 37); _lp(c, [(-40, -70), (40, -70), (0, 46 * k)], "#FF8A2A"); _lp(c, [(-22, -70), (22, -70), (0, 6 * k)], "#FFF1A6"); [_lp(c, [(s * 60, -170), (s * 128, -60), (s * 50, -80)], CORAL, n) for s in (-1, 1)]; q = skia.Path(); q.moveTo(-68, -80); q.cubicTo(-90, -240, -50, -360, 0, -430); q.cubicTo(50, -360, 90, -240, 68, -80); q.close(); c.drawPath(q, P(lit("#FFFFFF", n * 0.7))); c.save(); c.clipPath(q, True); c.drawRect(R(-90, -450, 180, 110), P(lit(CORAL, n * 0.7))); c.drawRect(R(20, -340, 80, 300), P(INK, 0.12)); c.restore(); c.drawCircle(0, -250, 36, P(lit("#8E84B8", n))); c.drawCircle(0, -250, 25, P("#A5E6EC")); c.restore()
def pr_satellite(c, t, n): c.save(); c.translate(0, -200); c.rotate(-18 + 4 * math.sin(t)); [(rr(c, s * 170 - 90, -46, 180, 92, 6, P(lit("#2C6FB0", n * 0.5))), [c.drawLine(s * 170 - 90 + j * 36, -46, s * 170 - 90 + j * 36, 46, P("#A5E6EC", stroke=4)) for j in range(1, 5)]) for s in (-1, 1)]; c.drawLine(-90, 0, 90, 0, P("#D9CDE6", stroke=12)); rr(c, -58, -74, 116, 148, 12, P(lit(SUN, n * 0.5))); c.drawLine(0, -74, 0, -130, P("#D9CDE6", stroke=9)); c.drawArc(R(-46, -190, 92, 92), 0, 180, False, P("#FFFFFF")); [c.drawArc(R(-r / 2, -160 - r / 2, r, r), 230, 80, False, P(CORAL, 1 - ((t * 1.2 + r / 130) % 1), stroke=8)) for r in (70, 130, 190)]; c.restore()
def pr_brain(c, t, n):
    c.save(); c.translate(0, -180); k = 1 + 0.015 * math.sin(t * 4); c.scale(k, k); rr(c, -14, 90, 54, 90, 22, P(lit("#D96C82", n))); c.drawOval(R(40, 60, 120, 76), P(lit("#B44C78", n))); [c.drawCircle(x, y, r, P(lit("#F58FA0", n))) for x, y, r in ((-110, 10, 74), (-70, -70, 74), (10, -100, 80), (90, -60, 76), (130, 20, 66), (40, 20, 100), (-50, 40, 80))]
    [c.drawPath(skia.Path().moveTo(*a).cubicTo(*b, *d, *e), P(lit("#D96C82", n), stroke=11)) for a, b, d, e in (((-150, 0), (-110, -40), (-90, 30), (-40, -10)), ((-90, -90), (-50, -50), (-20, -130), (20, -80)), ((30, -140), (70, -90), (50, -60), (110, -70)), ((0, 0), (40, -40), (80, 30), (150, -10)), ((-70, 70), (-20, 30), (20, 90), (70, 50)))]
    for i in range(5): u = (t * 1.7 + i * 0.37) % 1; x, y = ((-90, -30), (20, -60), (100, -20), (-20, 40), (60, 40))[i]; c.drawCircle(x, y, 9 + 20 * u, P(SUN, 1 - u))
    c.restore()
def pr_bone(c, t, n): c.save(); c.translate(0, -180); c.rotate(-34 + 3 * math.sin(t * 2)); rr(c, -150, -34, 300, 68, 30, P(lit(PAPER, n * 0.7))); [c.drawCircle(x, y, 52, P(lit(PAPER, n * 0.7))) for x, y in ((-168, -36), (-168, 36), (168, -36), (168, 36))]; c.drawRect(R(-140, 10, 280, 16), P(lit("#D9CDE6", n * 0.7))); c.drawPath(poly([(10, -40), (-12, -10), (14, 4), (-6, 40)], False), P(lit(INK, 0), stroke=9)); c.restore()
def pr_bolt(c, t, n): f = 0.5 + 0.5 * (math.sin(t * 19) > 0); c.drawCircle(0, -200, 300, P(shader=rad((0, -200), 300, [(0, "#FFF6CF", 0.7 * f), (1, "#FFC531", 0.0)]))); q = poly([(40, -430), (-110, -190), (-14, -190), (-64, 0), (120, -250), (16, -250), (92, -430)]); c.drawPath(q, P(INK, stroke=26)); c.drawPath(q, P(mix(SUN, "#FFFFFF", 0.5 * f)))
def pr_magnet(c, t, n): c.save(); c.translate(0, -30); q = skia.Path(); q.moveTo(-104, 0); q.lineTo(-104, -170); q.arcTo(R(-104, -274, 208, 208), 180, 180, False); q.lineTo(104, 0); c.drawPath(q, P(lit(CORAL, n), stroke=84)); [c.drawRect(R(x - 42, -26, 84, 66), P(lit("#FFFFFF", n))) for x in (-104, 104)]; [c.drawArc(R(-104 - r, -10 - r * 0.7, 208 + 2 * r, 2 * r * 0.7 + 60), 20, 140, False, P("#A5E6EC", 0.8 * (1 - ((t + r / 90) % 1)), stroke=8)) for r in (20, 60, 100)]; c.restore()
def pr_coin(c, t, n): [(c.drawOval(R(-120 + dx, -60 - j * 40, 240, 70), P(lit("#C9820F", n))), c.drawOval(R(-120 + dx, -72 - j * 40, 240, 70), P(lit(SUN, n))), c.drawOval(R(-88 + dx, -62 - j * 40, 176, 50), P(lit("#FFE58A", n)))) for j, dx in enumerate((0, 10, -8, 6, 0))]; k = abs(math.cos(t * 4)); c.drawOval(R(-70 * k - 4, -430, 140 * k + 8, 140), P(lit("#C9820F", n))); c.drawOval(R(-56 * k, -416, 112 * k, 112), P(lit("#FFE58A", n)))
def pr_calendar(c, t, n):
    rr(c, -170, -390, 340, 380, 18, P(lit("#FFFFFF", n * 0.7))); c.save(); c.clipRect(R(-170, -392, 340, 96), True); rr(c, -170, -390, 340, 140, 18, P(lit(CORAL, n * 0.7))); c.restore(); [rr(c, x - 10, -416, 20, 60, 9, P(lit(INK, 0))) for x in (-90, 90)]; k = int(t * 5) % 20
    for j in range(20): x, y = -140 + (j % 5) * 60, -276 + (j // 5) * 62; rr(c, x, y, 42, 42, 8, P(lit("#D9CDE6" if j > k else SUN, n * 0.7))); (c.drawLine(x + 6, y + 6, x + 36, y + 36, P(lit(CORAL, 0), stroke=7)) if j < k else None)
def pr_door(c, t, n): k = 0.5 + 0.5 * math.sin(t * 1.1 - 1.2); rr(c, -140, -420, 280, 420, 8, P(lit("#5B3A34", n))); c.drawRect(R(-112, -394, 224, 394), P(shader=lin((0, -394), (0, 0), [(0, "#FFF1B0", 1), (1, "#FFB347", 1)]))); w_ = 224 * (1 - 0.55 * k); _lp(c, [(-112, -394), (-112 + w_, -394 + 30 * k), (-112 + w_, 24 * k), (-112, 0)], "#2F8F8A", n); [_lp(c, [(-112 + w_ * 0.18, y0 + 8 * k), (-112 + w_ * 0.82, y0 + 22 * k), (-112 + w_ * 0.82, y1 + 14 * k), (-112 + w_ * 0.18, y1 + 6 * k)], "#3FA7A0", n) for y0, y1 in ((-360, -220), (-180, -40))]; c.drawCircle(-112 + w_ * 0.88, -196, 11, P(SUN))
def pr_window(c, t, n): rr(c, -170, -410, 340, 400, 12, P(lit("#FFF6E8", n))); q = R(-144, -384, 288, 348); c.drawRect(q, P(shader=lin((0, -384), (0, -36), [(0, mix("#58BFE8", "#05061C", n), 1), (1, mix("#D8F3EE", "#1B1A52", n), 1)]))); c.save(); c.clipRect(q, True); [c.drawCircle(-144 + 288 * a, -384 + 348 * b, 3, P("#FFFFFF", n)) for a, b, _z in _ST[:30]]; cloud(c, -60 + 20 * math.sin(t * 0.7), -270, 0.8, lit("#FFFFFF", n), 1 - 0.8 * n); c.restore(); c.drawRect(R(-7, -384, 14, 348), P(lit("#FFF6E8", n))); c.drawRect(R(-144, -216, 288, 14), P(lit("#FFF6E8", n))); rr(c, -196, -34, 392, 34, 8, P(lit("#D9BD9C", n))); s = 8 * math.sin(t * 2); [_lp(c, [(x * 170, -404), (x * 96, -404), (x * 120 + s, -30), (x * 180 + s, -30)], CORAL, n, 0.95) for x in (-1, 1)]
def pr_bed(c, t, n): rr(c, -280, -300, 40, 300, 12, P(lit("#8C5A4A", n))); rr(c, 250, -190, 34, 190, 12, P(lit("#8C5A4A", n))); rr(c, -250, -150, 510, 100, 20, P(lit("#FFFFFF", n))); rr(c, -236, -210, 150, 80, 34, P(lit("#D9ECF7", n))); q = skia.Path(); q.moveTo(-90, -60); q.lineTo(-90, -160); q.cubicTo(-20, -230 - 9 * math.sin(t * 2), 150, -220 - 9 * math.sin(t * 2), 256, -160); q.lineTo(256, -50); q.close(); c.drawPath(q, P(lit("#5E4BB8", n))); c.save(); c.clipPath(q, True); [c.drawRect(R(x, -240, 26, 220), P(lit("#8C7BD6", n))) for x in range(-60, 260, 76)]; c.restore()
def pr_stone(c, t, n):
    _lp(c, [(-210, 0), (-180, -150), (-90, -270), (60, -300), (170, -190), (220, 0)], "#8E84B8", n); _lp(c, [(60, -300), (170, -190), (220, 0), (90, 0), (40, -140)], "#605B8F", n); _lp(c, [(-180, -150), (-90, -270), (60, -300), (40, -140), (-60, -110)], "#B5ADD3", n); c.drawPath(poly([(-60, -110), (-90, -60), (-60, -30), (-80, 0)], False), P(lit(INK, 0), stroke=7)); [c.drawCircle(-150 + 60 * i + 8 * math.sin(t * 4 + i), -8 - 12 * ((t + i * 0.3) % 1), 7, P(lit("#D9CDE6", n), 1 - ((t + i * 0.3) % 1))) for i in range(6)]
def pr_atom(c, t, n):
    c.save(); c.translate(0, -200)
    for j in range(3): a = 60 * j; c.save(); c.rotate(a); c.drawOval(R(-190, -66, 380, 132), P(lit("#A5E6EC", n * 0.4), stroke=9)); u = t * 3 + j * 2; c.drawCircle(190 * math.cos(u), 66 * math.sin(u), 20, P(CORAL)); c.restore()
    [c.drawCircle(x, y, 32, P(lit(col, n * 0.4))) for x, y, col in ((-22, -14, CORAL), (22, -14, SUN), (0, 24, CORAL), (0, -36, SUN), (28, 20, "#5CB8B2"))]; c.restore()
def pr_germ(c, t, n):
    c.save(); c.translate(0, -190); c.rotate(12 * math.sin(t * 1.4)); [(c.drawLine(120 * math.cos(a), 120 * math.sin(a), 178 * math.cos(a), 178 * math.sin(a), P(lit("#2F8258", n), stroke=13)), c.drawCircle(184 * math.cos(a), 184 * math.sin(a), 19, P(lit(CORAL, n)))) for a in (j * math.pi / 6 + 0.05 * math.sin(t * 6 + j) for j in range(12))]; c.drawCircle(0, 0, 134, P(lit("#3F9E68", n))); c.drawCircle(-14, -14, 112, P(lit("#74C878", n))); [c.drawCircle(x, y, r, P(lit("#3F9E68", n))) for x, y, r in ((50, 50, 26), (-60, 46, 18), (60, -50, 16))]
    for x in (-36, 26): c.drawOval(R(x - 18, -48, 36, 46), P("#FFFFFF")); c.drawCircle(x + 4, -22, 10, P(INK))
    c.drawArc(R(-34, 4, 60, 40), 20, 140, False, P(INK, stroke=9)); c.restore()
def pr_plane(c, t, n): c.save(); c.translate(0, -200 + 10 * math.sin(t * 2)); c.rotate(-10); _lp(c, [(-200, -10), (-260, -120), (-200, -120), (-130, -20)], CORAL, n); rr(c, -230, -50, 450, 96, 48, P(lit("#FFFFFF", n * 0.8))); c.save(); c.clipRect(R(-230, 6, 450, 60)); rr(c, -230, -50, 450, 96, 48, P(lit("#8C7BD6", n * 0.8))); c.restore(); [c.drawCircle(-130 + j * 44, -14, 12, P(lit("#3FB4E6", n * 0.4))) for j in range(6)]; _lp(c, [(-20, 10), (70, 10), (-60, 150), (-120, 150)], "#D9CDE6", n * 0.8); [c.drawLine(-280 - j * 60 - (t * 200) % 60, 40 + j * 26, -330 - j * 60 - (t * 200) % 60, 46 + j * 26, P("#FFFFFF", 0.7, stroke=8)) for j in range(3)]; c.restore()
def pr_train(c, t, n): c.save(); c.translate(0, 1.6 * math.sin(t * 23)); rr(c, -300, -270, 600, 220, 44, P(lit("#D9363E", n))); c.drawRect(R(-300, -120, 600, 26), P(lit(PAPER, n))); [rr(c, -270 + j * 112, -236, 88, 84, 12, P(mix(lit("#A5E6EC", n), "#FFD773", cl(n * 1.5)))) for j in range(4)]; rr(c, 190, -236, 92, 96, 18, P(lit("#CFF3FF", n))); c.restore(); [c.drawCircle(x, -40, 34, P(lit(INK, n * 0.4))) for x in (-220, -110, 110, 220)]; c.drawRect(R(-340, -10, 680, 10), P(lit("#8E84B8", n)))
def pr_umbrella(c, t, n): c.save(); c.rotate(6 * math.sin(t * 1.8)); c.drawLine(0, -380, 0, -20, P(lit("#5B3A34", n), stroke=15)); c.drawArc(R(0, -44, 56, 56), 0, 180, False, P(lit("#5B3A34", n), stroke=15)); [c.drawPath(skia.Path().moveTo(0, -400).quadTo(-200 + j * 80 - 20 + (0 if j < 2 else 40), -370, -210 + j * 84, -200).quadTo(-168 + j * 84, -236, -126 + j * 84, -200).quadTo(-120 + j * 70, -370, 0, -400).close(), P(lit(CORAL if j % 2 == 0 else PAPER, n))) for j in range(5)]; c.drawLine(0, -424, 0, -398, P(lit("#5B3A34", n), stroke=12)); c.restore()
def pr_gear(c, t, n):
    for x, y, r, N, col, sp in ((-60, -200, 130, 12, "#8C7BD6", 1), (128, -96, 84, 8, SUN, -1.5)): c.save(); c.translate(x, y); c.rotate(t * 40 * sp); [(c.save(), c.rotate(j * 360 / N), rr(c, -r * 0.17, -r * 1.22, r * 0.34, r * 0.5, 6, P(lit(col, n))), c.restore()) for j in range(N)]; c.drawCircle(0, 0, r, P(lit(col, n))); c.drawCircle(0, 0, r * 0.62, P(lit(mix(col, INK, 0.3), n))); c.drawCircle(0, 0, r * 0.24, P(lit(PAPER, n))); c.restore()
def pr_drop(c, t, n): q = skia.Path(); q.moveTo(0, -420 + 10 * math.sin(t * 3)); q.cubicTo(-30, -320, -140, -240, -140, -150); q.cubicTo(-140, -30, 140, -30, 140, -150); q.cubicTo(140, -240, 30, -320, 0, -420 + 10 * math.sin(t * 3)); q.close(); c.drawPath(q, P(lit("#2E8FE0", n))); c.save(); c.clipPath(q, True); c.drawCircle(30, -190, 150, P(lit("#4FB3EE", n))); c.restore(); c.drawArc(R(-96, -220, 120, 130), 110, 80, False, P("#FFFFFF", 0.85, stroke=18)); [c.drawOval(R(-130 - 70 * u, -14 - 10 * u, 260 + 140 * u, 24 + 20 * u), P("#A5E6EC", 1 - u, stroke=7)) for u in ((t * 0.9) % 1, (t * 0.9 + 0.5) % 1)]
def pr_egg(c, t, n):
    c.save(); c.rotate(5 * math.sin(t * 3)); q = skia.Path(); q.moveTo(0, -330); q.cubicTo(110, -330, 160, -20, 0, 0); q.cubicTo(-160, -20, -110, -330, 0, -330); q.close(); c.drawPath(q, P(lit("#FFE9CF", n))); c.save(); c.clipPath(q, True); c.drawCircle(-30, -190, 170, P(lit("#FFF6E8", n))); c.drawPath(poly([(-118, -170), (-60, -140), (-30, -186), (20, -136), (62, -180), (118, -150)], False), P(lit(INK, 0), stroke=9)); c.restore(); c.restore()
def pr_house(c, t, n):
    rr(c, -190, -260, 380, 260, 6, P(lit("#FFD98A", n))); _lp(c, [(-230, -250), (0, -430), (230, -250)], CORAL, n); c.drawRect(R(110, -420, 46, 100), P(lit("#8C5A4A", n))); rr(c, -40, -150, 80, 150, 8, P(lit("#5B3A34", n))); g = mix(lit("#A5E6EC", n), "#FFD773", cl(n * 1.6)); [(c.drawRect(R(x, -200, 80, 74), P(lit(PAPER, n))), c.drawRect(R(x + 8, -192, 64, 58), P(g))) for x in (-154, 74)]; [c.drawCircle(133 + 12 * math.sin(t + j), -440 - ((t * 60 + j * 40) % 120), 16 + 0.14 * ((t * 60 + j * 40) % 120), P(lit("#FFFFFF", n), 0.6 * (1 - ((t * 60 + j * 40) % 120) / 120))) for j in range(3)]
def pr_box(c, t, n): k = 0.5 + 0.5 * math.sin(t * 2.2); c.drawCircle(0, -260, 200, P(shader=rad((0, -260), 200, [(0, "#FFF1B0", 0.8 * k), (1, "#FFC531", 0.0)]))); _lp(c, [(-180, -220), (0, -170), (0, 0), (-180, -50)], "#C98F5B", n); _lp(c, [(180, -220), (0, -170), (0, 0), (180, -50)], "#A8703F", n); _lp(c, [(-180, -220), (0, -270), (180, -220), (0, -170)], "#5B3A34", n); _lp(c, [(-180, -220), (0, -170), (-60, -210 - 70 * k), (-240, -260 - 70 * k)], "#E0B07A", n); _lp(c, [(180, -220), (0, -170), (60, -210 - 70 * k), (240, -260 - 70 * k)], "#D9A068", n); c.drawPath(poly([(-110, -120), (-70, -108), (-70, -60), (-110, -72)]), P(CORAL))
def pr_telescope(c, t, n): [c.drawLine(0, -170, x, 0, P(lit("#5B3A34", n), stroke=17)) for x in (-110, 0, 110)]; c.save(); c.translate(0, -190); c.rotate(-32 + 3 * math.sin(t * 1.4)); rr(c, -190, -40, 180, 80, 14, P(lit("#5E4BB8", n))); rr(c, -30, -54, 200, 108, 14, P(lit("#8C7BD6", n))); rr(c, 156, -66, 44, 132, 12, P(lit(SUN, n))); rr(c, -226, -26, 44, 52, 10, P(lit(INK, 0))); c.restore(); c.drawCircle(0, -180, 26, P(lit(CORAL, n)))
def pr_skull(c, t, n): c.save(); c.translate(0, -190); c.rotate(3 * math.sin(t * 2)); c.drawOval(R(-150, -190, 300, 270), P(lit(PAPER, n * 0.6))); rr(c, -84, 40, 168, 120 + 8 * abs(math.sin(t * 5)), 24, P(lit("#F0CFB4", n * 0.6))); rr(c, -84, 40, 168, 80, 20, P(lit(PAPER, n * 0.6))); [c.drawCircle(x, -40, 44, P(INK)) for x in (-62, 62)]; _lp(c, [(0, 0), (-20, 38), (20, 38)], INK); [c.drawLine(x, 84, x, 150, P(INK, stroke=7)) for x in (-46, -16, 16, 46)]; c.restore()
def pr_volcano(c, t, n):
    c.drawCircle(0, -390, 200, P(shader=rad((0, -390), 200, [(0, "#FF8A2A", 0.7), (1, CORAL, 0.0)]))); [c.drawCircle(-10 + 40 * math.sin(i * 2 + t), -400 - ((t * 90 + i * 40) % 160), 30 + 0.3 * ((t * 90 + i * 40) % 160), P(lit("#605B8F", n), 0.8 * (1 - ((t * 90 + i * 40) % 160) / 160))) for i in range(5)]; _lp(c, [(-290, 0), (-70, -330), (70, -330), (290, 0)], "#6B4438", n); _lp(c, [(20, -330), (70, -330), (290, 0), (120, 0)], "#4A2E34", n); _lp(c, [(-70, -330), (70, -330), (50, -300), (30, -170), (6, -260), (-20, -120), (-44, -290)], CORAL); _lp(c, [(-46, -330), (46, -330), (20, -300), (0, -210), (-18, -300)], SUN)
    [c.drawCircle((-60 + i * 24) * (1 + 1.6 * u), -340 - 260 * u + 330 * u * u, 11, P(SUN if i % 2 else CORAL)) for i, u in ((i, (t * 0.8 + i * 0.17) % 1) for i in range(6))]
def pr_meteor(c, t, n): c.save(); c.translate(-20, -170 + 6 * math.sin(t * 17)); [c.drawPath(poly([(-70 + j * 14, 40 - j * 10), (-20 + j * 8, -60 + j * 8), (300 - j * 60, -240 + j * 44 + 14 * math.sin(t * 13 + j))]), P(col)) for j, col in enumerate((CORAL, "#FF8A2A", SUN))]; c.drawCircle(-40, 10, 92, P(lit("#6B4438", 0.1))); c.drawCircle(-54, 24, 76, P(lit("#4A2E34", 0.1))); [c.drawCircle(x, y, r, P(lit("#8C5A4A", 0.1))) for x, y, r in ((-70, -20, 18), (-14, 30, 22), (-80, 50, 13), (-10, -30, 11))]; c.restore()
def pr_dino(c, t, n):
    c.save(); c.rotate(1.6 * math.sin(t * 2)); g, d = lit("#3F9E68", n), lit("#2F8258", n); q = skia.Path(); q.moveTo(-300, -60); q.cubicTo(-190, -60, -170, -190, -60, -210); q.cubicTo(40, -226, 60, -300, 96, -356); q.cubicTo(120, -410, 236, -404, 240, -346); q.cubicTo(240, -314, 176, -314, 156, -306); q.cubicTo(150, -200, 130, -110, 60, -90); q.lineTo(-110, -90); q.cubicTo(-180, -90, -220, -30, -300, -60); q.close(); c.drawPath(q, P(g)); [rr(c, x, -130, 54, 130, 20, P(col)) for x, col in ((-96, d), (20, g))]; [_lp(c, [(x, y), (x + 40, y - 34), (x + 58, y + 6)], CORAL, n) for x, y in ((-190, -140), (-120, -196), (-50, -214), (20, -240), (58, -300))]; c.drawCircle(186, -366, 12, P("#FFFFFF")); c.drawCircle(189, -365, 7, P(INK)); c.drawLine(120, -216, 156, -196, P(d, stroke=17)); c.restore()
def pr_people(c, t, n): [figure(c, x, 0, 0.62, dict(walk(t * 0.4 + k), look=(0.2, 0), turn=0.3, skin=FOLK[k], rh=(60, -150)), t + k, n=0.6 * n) for k, x in enumerate((-190, 0, 190))]
def pr_tank(c, t, n): [c.drawRect(R(-200 + j * 180, -90, 30, 90), P(lit("#5B3A34", n))) for j in range(3)]; rr(c, -230, -330, 460, 250, 30, P(lit("#D9CDE6", n))); c.save(); q = skia.Path(); q.addRoundRect(R(-230, -330, 460, 250), 30, 30); c.clipPath(q, True); w_ = skia.Path(); w_.moveTo(-240, -60); [w_.lineTo(-240 + j * 20, -210 + 9 * math.sin(j * 0.5 + t * 4)) for j in range(25)]; w_.lineTo(240, -60); w_.close(); c.drawPath(w_, P(lit("#74C878", n))); c.restore(); rr(c, -40, -376, 80, 50, 10, P(lit(CORAL, n))); c.drawCircle(150, -290, 24, P(lit(PAPER, n))); c.drawLine(150, -290, 150 + 17 * math.sin(t * 3), -307, P(CORAL, stroke=6))
PROPS = {
    "sun": dict(says=("sun", "sunlight", "sunrise", "sunset", "sunshine"), draw=pr_sun, size=(300, 340), air=True), "moon": dict(says=("moon", "lunar", "midnight", "night"), draw=pr_moon, size=(310, 350), air=True),
    "earth": dict(says=("earth", "planet", "globe"), draw=pr_earth, size=(340, 360), air=True), "cup": dict(says=("cup", "mug", "coffee", "tea", "drink"), draw=pr_cup, size=(210, 380), hold=True),
    "food": dict(says=("food", "lunch", "bread", "meal", "sandwich", "eat"), draw=pr_food, size=(380, 330)), "candle": dict(says=("candle", "flame", "wick"), draw=pr_candle, size=(240, 440)),
    "bulb": dict(says=("bulb", "lamp", "light", "electricity", "power"), draw=pr_bulb, size=(250, 390)), "thermometer": dict(says=("thermometer", "temperature", "degree", "heat", "cold", "freeze", "freezing"), draw=pr_thermometer, size=(190, 430), v=True),
    "clock": dict(says=("clock", "hour", "minute", "second", "time", "watch"), draw=pr_clock, size=(380, 400)), "fire": dict(says=("fire", "burn", "smoke", "wood", "campfire"), draw=pr_fire, size=(320, 410)),
    "boat": dict(says=("boat", "ship", "sail", "sailor", "harbour", "harbor"), draw=pr_boat, size=(460, 410)), "fish": dict(says=("fish", "shark", "whale"), draw=pr_fish, size=(430, 310), air=True),
    "heart": dict(says=("heart", "heartbeat", "pulse"), draw=pr_heart, size=(390, 390), air=True), "car": dict(says=("car", "taxi", "driver", "engine"), draw=pr_car, size=(580, 280)),
    "bridge": dict(says=("bridge",), draw=pr_bridge, size=(660, 410)), "scale": dict(says=("scale", "weight", "kilo", "kilogram", "weigh", "gravity", "heavy"), draw=pr_scale, size=(310, 390)),
    "tree": dict(says=("tree", "leaf", "leaves", "oxygen"), draw=pr_tree, size=(250, 420)), "cloud": dict(says=("cloud", "rain", "storm", "weather"), draw=pr_cloud, size=(420, 330), air=True),
    "phone": dict(says=("phone", "call", "message", "signal", "internet"), draw=pr_phone, size=(250, 425)), "screen": dict(says=("screen", "computer", "television", "news", "data", "machine"), draw=pr_screen, size=(500, 380)),
    "book": dict(says=("book", "page", "history", "story", "library"), draw=pr_book, size=(470, 300)), "bird": dict(says=("bird", "crow", "pigeon", "wing"), draw=pr_bird, size=(440, 330), air=True),
    "plant": dict(says=("plant", "seed", "flower", "garden", "grow"), draw=pr_plant, size=(400, 450)), "bottle": dict(says=("bottle", "water", "thirst"), draw=pr_bottle, size=(170, 385)),
    "battery": dict(says=("battery", "energy", "charge"), draw=pr_battery, size=(230, 410)), "rocket": dict(says=("rocket", "launch", "astronaut"), draw=pr_rocket, size=(260, 440)),
    "satellite": dict(says=("satellite", "gps", "station"), draw=pr_satellite, size=(540, 380), air=True), "brain": dict(says=("brain", "mind", "memory", "think", "sleep"), draw=pr_brain, size=(390, 380), air=True),
    "bone": dict(says=("bone", "skeleton", "spine", "rib"), draw=pr_bone, size=(400, 360), air=True), "bolt": dict(says=("lightning", "thunder", "electric", "shock"), draw=pr_bolt, size=(240, 435), air=True),
    "magnet": dict(says=("magnet", "magnetic", "compass", "pole"), draw=pr_magnet, size=(300, 350)), "coin": dict(says=("coin", "money", "price", "cost", "gold", "bank"), draw=pr_coin, size=(260, 430)),
    "calendar": dict(says=("calendar", "day", "week", "month", "year", "tomorrow"), draw=pr_calendar, size=(350, 415)), "door": dict(says=("door", "outside", "exit"), draw=pr_door, size=(290, 420)),
    "window": dict(says=("window", "curtain", "glass"), draw=pr_window, size=(400, 410)), "bed": dict(says=("bed", "pillow", "blanket"), draw=pr_bed, size=(560, 300)),
    "stone": dict(says=("stone", "rock", "brick", "boulder", "iron", "ground"), draw=pr_stone, size=(430, 300)), "atom": dict(says=("atom", "electron", "molecule", "nuclear", "radiation", "gas"), draw=pr_atom, size=(400, 400), air=True),
    "germ": dict(says=("germ", "virus", "bacteria", "disease", "infection"), draw=pr_germ, size=(400, 390), air=True), "plane": dict(says=("plane", "airplane", "pilot", "flight", "airport"), draw=pr_plane, size=(560, 360), air=True),
    "train": dict(says=("train", "metro", "subway", "rail"), draw=pr_train, size=(640, 280)), "umbrella": dict(says=("umbrella", "shade", "shadow"), draw=pr_umbrella, size=(430, 430)),
    "gear": dict(says=("gear", "factory", "motor", "wheel", "pump"), draw=pr_gear, size=(400, 370)), "drop": dict(says=("drop", "tear", "sweat", "liquid"), draw=pr_drop, size=(300, 425)),
    "egg": dict(says=("egg", "shell"), draw=pr_egg, size=(260, 335)), "house": dict(says=("house", "family", "hut", "shelter"), draw=pr_house, size=(460, 440)),
    "box": dict(says=("box", "package", "secret", "surprise"), draw=pr_box, size=(480, 350)), "telescope": dict(says=("telescope", "astronomer", "lens"), draw=pr_telescope, size=(400, 380)),
    "skull": dict(says=("skull", "death", "dead", "die", "skin"), draw=pr_skull, size=(300, 380), air=True), "volcano": dict(says=("volcano", "lava", "eruption", "ash"), draw=pr_volcano, size=(580, 440)),
    "meteor": dict(says=("meteor", "comet", "impact", "crater"), draw=pr_meteor, size=(420, 370), air=True), "dinosaur": dict(says=("dinosaur", "extinct", "fossil", "animal"), draw=pr_dino, size=(560, 410)),
    "people": dict(says=("people", "crowd", "everyone", "friend", "human", "somebody", "nobody"), draw=pr_people, size=(540, 340)), "tank": dict(says=("fuel", "petrol", "oil", "barrel"), draw=pr_tank, size=(470, 385)),
}


# ------------------------------------------------------------------ what the figure does (t seconds into the picture) and how it feels
def _sway(t, k=1.0): return dict(curl=0.13 * math.sin(t * 2.6) * k, hy=2.0 * math.sin(t * 2.2), sq=0.012 * math.sin(t * 2.2))
def po_stand(t): return dict(_sway(t), lh=(-60, -130 + 2 * math.sin(t * 2.2)), rh=(62, -132 + 2 * math.sin(t * 2.2 + 1)))
def po_walk(t): return dict(walk(t, 1.6), rh=(44 - math.cos(t * 1.6 * math.pi + math.pi) * 44, -146))
def po_run(t): return dict(walk(t, 3.0, 78, 48), lean=11.0, rh=(60 - math.cos(t * 3 * math.pi + math.pi) * 60, -200), lh=(-50 + math.cos(t * 3 * math.pi + math.pi) * 60, -200), curl=-0.7 + 0.15 * math.sin(t * 19))
def po_point(t): k = spring(t - 0.12, 2.2, 7); return dict(_sway(t), lh=(-62, -150), rh=(lerp(66, 150, k), lerp(-140, -266, k)), lean=2.0, bend=(1, 1))
def po_reach(t): k = io(t / 0.6); return dict(_sway(t), lh=(lerp(-50, 40, k), lerp(-140, -236, k)), rh=(lerp(60, 146, k), lerp(-140, -238 + 5 * math.sin(t * 3), k)), lean=6.0 * k, bend=(1, 1))
def po_sip(t): k = key(t, [(0.25, 0.0), (0.7, 1.0), (1.5, 1.0), (1.9, 0.0)]); return dict(_sway(t), rh=(lerp(100, 70, k), lerp(-196, -240, k)), lh=(-66, -132), bend=(1, 1), tilt=-7 * k, prop=("r", lambda c, h: cup(c, h[0] + 5, h[1] - 14, -24 * k, t, 1 - k)))
def po_shrug(t): k = spring(t - 0.15, 1.9, 6); return dict(_sway(t), lh=(lerp(-60, -118, k), lerp(-130, -214, k)), rh=(lerp(60, 118, k), lerp(-130, -214, k)), hy=6 * k, bend=(-1, 1), tilt=6 * k)
def po_arms_up(t): k = spring(t - 0.08, 2.2, 6); return dict(_sway(t, 2), lh=(lerp(-60, -124, k), lerp(-130, -330 + 9 * math.sin(t * 9), k)), rh=(lerp(60, 124, k), lerp(-130, -330 - 9 * math.sin(t * 9), k)), bend=(-1, 1), sq=-0.05 * k)
def po_wave(t): return dict(_sway(t), lh=(-62, -132), rh=(116 + 16 * math.sin(t * 10), -322), bend=(1, 1), tilt=4 + 2 * math.sin(t * 5))
def po_crouch(t): k = io(t / 0.45); return dict(sq=0.55 * k, lh=(-74, -96 - 40 * k), rh=(74, -96 - 40 * k), curl=0.35 * k + 0.05 * math.sin(t * 5), lf=(-34, 0), rf=(36, 0), hy=8 * k)
def po_jump(t): j = (t % 1.1) / 1.1; h_ = math.sin(max(0, (j - 0.2) / 0.6) * math.pi) if j < 0.8 else 0; return dict(up=92 * max(0, h_), sq=0.16 * (1 - h_) * (j < 0.2 or j > 0.8) - 0.05 * max(0, h_), lh=(-100 - 14 * h_, -190 - 110 * h_), rh=(100 + 14 * h_, -190 - 110 * h_), lf=(-30 - 10 * h_, -10 * h_), rf=(32 + 8 * h_, -24 * h_), curl=-0.5 * math.cos(j * 6.28), bend=(-1, 1))
def po_think(t): k = io(t / 0.4); return dict(_sway(t), lh=(-20, -170), rh=(lerp(60, 46, k), lerp(-140, -238, k)), bend=(1, 1), tilt=-6 * k + 1.5 * math.sin(t * 1.7))
def po_hands_on_head(t): k = spring(t - 0.06, 2.4, 8); return dict(_sway(t), lh=(lerp(-60, -92, k), lerp(-130, -300, k)), rh=(lerp(60, 92, k), lerp(-130, -300, k)), bend=(-1, 1), tilt=2.2 * math.sin(t * 9), curl=0.3 * math.sin(t * 9))
def po_push(t): k = io(t / 0.4); return dict(lean=15 * k, lh=(lerp(-40, 88, k), -206), rh=(lerp(60, 128, k), -214), lf=(-64 - 3 * math.sin(t * 7), 0), rf=(30, 0), bend=(1, 1), curl=-0.5 + 0.12 * math.sin(t * 7), sq=0.03 * math.sin(t * 7))
def po_stagger(t): return dict(lean=9 * math.sin(t * 2.6), lh=(-112, -230 + 30 * math.sin(t * 5.2)), rh=(112, -230 - 30 * math.sin(t * 5.2)), lf=(-44, 0), rf=(40, -8 * max(0, math.sin(t * 5.2))), bend=(-1, 1), curl=0.6 * math.sin(t * 2.6 + 0.7), tilt=-5 * math.sin(t * 2.6))
def po_look_up(t): k = io(t / 0.5); return dict(_sway(t), tilt=-13 * k, look=(0.3 * k, -1.0 * k), lh=(-62, -134), rh=(64, -134), turn=0.3)
def po_shiver(t): return dict(lh=(26 + 2 * math.sin(t * 41), -206), rh=(-22 - 2 * math.sin(t * 41), -196), bend=(-1, 1), hx=2.4 * math.sin(t * 44), sq=0.07, curl=0.16 + 0.08 * math.sin(t * 37), tilt=1.2 * math.sin(t * 39))
def po_heavy(t): return dict(sq=0.30 + 0.02 * math.sin(t * 4), lh=(-92, -34 + 2 * math.sin(t * 5)), rh=(92, -30 + 2 * math.sin(t * 5 + 1)), hy=26, curl=0.8, lf=(-46, 0), rf=(48, 0), tilt=3 * math.sin(t * 1.9), bend=(1, -1))
POSES = {"stand": po_stand, "walk": po_walk, "run": po_run, "point": po_point, "reach": po_reach, "sip": po_sip, "shrug": po_shrug, "arms_up": po_arms_up, "wave": po_wave, "crouch": po_crouch,
         "jump": po_jump, "think": po_think, "hands_on_head": po_hands_on_head, "push": po_push, "stagger": po_stagger, "look_up": po_look_up, "shiver": po_shiver, "heavy": po_heavy}
FACES = {"smile": dict(mouth="smile"), "happy": dict(mouth="smile", brow=0.7, cheeks=1.6), "flat": dict(mouth="flat"), "oops": dict(mouth="oops", brow=0.9, wide=0.35), "wow": dict(mouth="o", brow=1.0, wide=0.8),
         "worried": dict(mouth="oops", brow=1.0), "scared": dict(mouth="o", brow=1.0, wide=1.0, cheeks=0.2), "sleepy": dict(mouth="flat", blink=0.62, brow=-0.3), "chew": dict(mouth="chew"), "stern": dict(mouth="flat", brow=-0.7, cheeks=0.3)}

# ------------------------------------------------------------------ the frame: where the figure, the thing and the words stand (all pure numbers)
#          figure: scale, feet y, x on the left / right   thing: scale, foot y, x when the figure is left / right   the place: zoom, softness
CAMS = {"far": dict(s=0.50, y=908, x=(700, 1220), ps=0.72, py=912, px=(1230, 690), z=0.90, soft=0), "wide": dict(s=0.90, y=948, x=(590, 1330), ps=1.02, py=952, px=(1280, 640), z=1.0, soft=0),
        "mid": dict(s=1.42, y=1206, x=(560, 1360), ps=1.36, py=990, px=(1340, 580), z=1.22, soft=0), "close": dict(s=2.24, y=1452, x=(600, 1320), ps=1.18, py=980, px=(1420, 500), z=1.5, soft=12),
        "object": dict(s=0.0, y=0, x=(0, 0), ps=1.80, py=925, px=(960, 960), z=1.42, soft=9)}
SIDES = ("left", "right"); AIR = {"far": 250, "wide": 250, "mid": 220, "close": 150, "object": 60}          # how high a thing of the air hangs over the ground line
CROWD = {"far": ((-250, 2, .82), (230, 0, .84), (430, 1, .8)), "wide": ((-330, 0, .80), (270, 2, .82)), "mid": (), "close": (), "object": ()}
BUSY_MAX = 0.060             # the share of strong edges type may stand on before it gets a ribbon of its own (MEASURED: a calm sky 0.00, the fronts of the houses 0.12)
TYPE = {"big": PAPER, "shadow": CORAL}
def _i(sc): return SIDES.index(sc.get("side")) if sc.get("side") in SIDES else 0
def _cam(sc): return sc.get("camera") if sc.get("camera") in CAMS else "wide"
def hit(a, b): return bool(a and b) and a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
def head_boxes(sc):
    """The head and curl of everybody in the picture, with the room the camera's push needs."""
    k = CAMS[_cam(sc)]; who = sc.get("who") or "you"
    if who == "nobody" or not k["s"]: return []
    f = [(k["x"][_i(sc)], k["y"], k["s"])]
    if who in ("two", "crowd"): f += [(k["x"][_i(sc)] + dx * (1 if _i(sc) == 0 else -1), k["y"] - 6, k["s"] * m) for dx, _k, m in CROWD[_cam(sc)][:1 if who == "two" else 3]]
    return [(x - 106 * s, y - 566 * s, 212 * s, 336 * s) for x, y, s in f]
def prop_box(sc):
    p = sc.get("prop")
    if p not in PROPS: return None
    k = CAMS[_cam(sc)]; w, h = PROPS[p]["size"]; x, s = _prop_at(sc); y = k["py"] - (AIR[_cam(sc)] * bool(PROPS[p].get("air")))
    return (x - w * s / 2, y - h * s, w * s, h * s)
def _prop_at(sc):
    k = CAMS[_cam(sc)]; w, h = PROPS[sc["prop"]]["size"]; x = k["px"][_i(sc)]; s = min(k["ps"], 700.0 / w, (760.0 if _cam(sc) == "object" else 620.0) / h)
    if _cam(sc) == "object" and sc.get("big"): x = (1370, 550)[_i(sc)]; s = min(s, 900.0 / w * 0.8)
    if (sc.get("who") or "you") == "nobody" and _cam(sc) != "object": x = 960
    return x, s
def _tw(s, size, name="big", track=0.0): return tw(s, skia.Font(face(name), size)) + track * max(0, len(s) - 1)
def lines_of(s, two=False):
    """The large type in one line, or cut in two where the halves are most equal."""
    w = str(s).upper().split()
    if not two or len(w) < 2: return [" ".join(w)]
    j = min(range(1, len(w)), key=lambda j: abs(len(" ".join(w[:j])) - len(" ".join(w[j:])))); return [" ".join(w[:j]), " ".join(w[j:])]
def big_box(sc, at):
    cx, y, size = at[:3]; ls = lines_of(sc["big"], len(at) > 3 and at[3] == 2); w = max(_tw(x, size) for x in ls) + 8
    return (cx - w / 2, y - size * 0.92, w, size * (1.06 + 1.04 * (len(ls) - 1)))
def chip_box(sc, at): w = _tw(sc["chip"], at[2], "chip") + at[2] * 2.0; return (at[0] - w / 2 - 10, at[1] - at[2] * 0.98, w + 20, at[2] * 1.96)
def _zones(sc):
    """The rooms the large type may stand in, best first: (centre x, top y, width, height, lines)."""
    far = {"far": (1500, 300), "wide": (1560, 290), "mid": (1640, 250), "close": (980, 470), "object": (900, 520)}[_cam(sc)]; o = {"close": (1370, 550), "object": (500, 1420) if sc.get("prop") else (960, 960)}.get(_cam(sc), (960, 960))[_i(sc)]
    z = [(o, 60, far[0], far[1], 1), (o, 60, far[0], far[1] + 120, 2)]; h = (1390, 530)[_i(sc)]
    return z + [(h, 60, 900, 330, 2), (h, 60, 900, 260, 1), (h, 330, 900, 300, 2), (960, 60, 1700, 230, 1), (o, 690, far[0] * 0.8, 300, 2)]
def type_places(sc):
    """Every place the large type fits: [(cx, baseline, size, lines)], the clear ones only (inside the frame, off every head, off the thing)."""
    out = []
    for cx, top, w, h, n in _zones(sc):
        ls = lines_of(sc["big"], n == 2)
        if n == 2 and len(ls) < 2: continue
        size = min(230.0, h / (1.06 if n == 1 else 2.10), 230.0 * w / max(1.0, max(_tw(x, 230) for x in ls)))
        for k in (1.0, 0.86, 0.72):
            at = [int(cx), int(top + size * k * 0.92), int(size * k), n]
            if at[2] >= 84 and not _clash(sc, at) and at not in out: out.append(at)
    return out
def _clash(sc, at):
    b = big_box(sc, at); pad = (b[0] - 26, b[1] - 16, b[2] + 52, b[3] + 32); p = prop_box(sc)
    return pad[0] < 0 or pad[1] < 0 or pad[0] + pad[2] > W or pad[1] + pad[3] > H or any(hit(pad, h) for h in head_boxes(sc)) or hit(b, p and (p[0] + p[2] * .08, p[1] + p[3] * .05, p[2] * .84, p[3] * .9))
def chip_place(sc, at=None):
    """[cx, cy, size] of the small label: the first corner that is off every head, the thing and the large type."""
    b = big_box(sc, at) if sc.get("big") and at else None; keep = head_boxes(sc) + [x for x in (b, prop_box(sc)) if x]
    for size in (46, 40, 34):
        w = _tw(sc["chip"], size, "chip") + size * 2.0; xs = (70 + w / 2, W - 70 - w / 2) if _i(sc) else (W - 70 - w / 2, 70 + w / 2)
        for y in (112, 400, 250, 540, 690, 820, 1000):
            for x in xs + (960,):
                c = [int(x), y, size]; q = chip_box(sc, c)
                if q[0] >= 20 and q[0] + q[2] <= W - 20 and q[1] >= 20 and q[1] + q[3] <= H - 14 and not any(hit(q, k) for k in keep): return c
    return None
def place(sc):
    """Where the words of a picture stand when nobody has said (flat2d.settle says it, once, and keeps it in the picture)."""
    at = dict(sc.get("at") or {})
    if sc.get("big") and not at.get("big"): z = type_places(sc); at["big"] = z[0] if z else None
    if sc.get("chip") and not at.get("chip"): at["chip"] = chip_place(sc, at.get("big"))
    return at
def busy(im, box):
    """The share of strong edges under a box of the 1920 x 1080 picture (any size of picture): 0 = plain."""
    k = im.shape[1] / W; x, y, w, h = [int(round(v * k)) for v in box]; a = im[max(0, y):y + h, max(0, x):x + w]
    if a.size == 0: return 1.0
    g = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float32); f = max(1, int(round(3 * k)))
    if f > 1: g = cv2.resize(g, (max(2, g.shape[1] // f), max(2, g.shape[0] // f)), interpolation=cv2.INTER_AREA)
    m = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)) / 4; return float((m > 17).mean())
def layout_problems(sc, measure=False, img=None):
    """Ruling 1.5, the code half of the layout: [what is wrong] - words outside the frame, over a head, over the thing or over each other; with `measure`
    the picture is drawn and type that stands on a busy area without its ribbon is named too."""
    at, p, heads = place(sc), [], head_boxes(sc); b = q = None
    if sc.get("big"):
        if not at.get("big"): return ["there is no room for the large type"]
        b = big_box(sc, at["big"]); b = (b[0] - 26, b[1] - 16, b[2] + 52, b[3] + 32) if sc.get("band") else b
        if b[0] < 0 or b[1] < 0 or b[0] + b[2] > W or b[1] + b[3] > H: p.append("the large type leaves the frame")
        if any(hit(b, h) for h in heads): p.append("the large type stands over a head")
        t = prop_box(sc)
        if t and hit(big_box(sc, at["big"]), (t[0] + t[2] * .08, t[1] + t[3] * .05, t[2] * .84, t[3] * .9)): p.append("the large type stands over the thing of the line")
        if measure and not sc.get("band") and busy(still(dict(sc, big="", chip=""), img, 1.0, 2.0, finish=False), b) > BUSY_MAX: p.append("the large type stands on a busy area")
    if sc.get("chip"):
        if not at.get("chip"): return p + ["there is no room for the label"]
        q = chip_box(sc, at["chip"])
        if q[0] < 0 or q[1] < 0 or q[0] + q[2] > W or q[1] + q[3] > H: p.append("the label leaves the frame")
        if any(hit(q, h) for h in heads): p.append("the label stands over a head")
        if hit(q, b): p.append("the label stands over the large type")
    return p

# ------------------------------------------------------------------ a bought picture: in our colours, cut to the frame, only ever a back
_LUT = {}
def house(path):
    """A bought plate as the kit's own back (RGB, 1920 x 1080): flattened (edge-keeping smoothing) and every colour drawn to the nearest of our palette - by
    code, the same plate the same colours (ruling 1.6). cv2 cannot read it = FileNotFoundError, never a grey card."""
    a = cv2.imread(path)
    if a is None: raise FileNotFoundError(f"{os.path.basename(str(path))}: the bought picture could not be read")
    k = max(W / a.shape[1], H / a.shape[0]); a = cv2.resize(a, (int(math.ceil(a.shape[1] * k)), int(math.ceil(a.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    y, x = (a.shape[0] - H) // 2, (a.shape[1] - W) // 2; a = cv2.bilateralFilter(a[y:y + H, x:x + W], 7, 34, 7)
    if "t" not in _LUT:
        N = 33; g = np.linspace(0, 255, N, dtype=np.float32); q = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3)                      # (r, g, b)
        pal = np.array([[v * 255 for v in rgb(c)] for c in HOUSE], np.float32); lab = lambda m: cv2.cvtColor((m / 255.0).astype(np.float32)[None], cv2.COLOR_RGB2LAB)[0]
        d = np.linalg.norm(lab(q)[:, None] - lab(pal)[None], axis=2); w_ = np.exp(-((d - d.min(1, keepdims=True)) / 7.0) ** 2); w_ /= w_.sum(1, keepdims=True)
        _LUT["t"] = (q * 0.22 + (w_ @ pal) * 0.78).reshape(N, N, N, 3)
    r = cv2.cvtColor(a, cv2.COLOR_BGR2RGB); i = np.minimum((r.astype(np.uint16) * 32 + 127) // 255, 32); out = _LUT["t"][i[..., 0], i[..., 1], i[..., 2]]; return np.clip(out + 0.5, 0, 255).astype(np.uint8)

# ------------------------------------------------------------------ one picture
SM = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear); _BG = {}; BG_KEEP = 5
def _bg(key_, draw, soft):
    """The painted place of a picture (2400 x 1360), kept while the film stays there."""
    if key_ not in _BG:
        while len(_BG) >= BG_KEEP: _BG.pop(next(iter(_BG)))
        s = skia.Surface(OW, OH); k = s.getCanvas(); k.translate(-OX, -OY); draw(k); im = s.makeImageSnapshot()
        if soft: s2 = skia.Surface(OW, OH); s2.getCanvas().drawImage(im, 0, 0, SM, skia.Paint(ImageFilter=skia.ImageFilters.Blur(soft, soft, skia.TileMode.kClamp))); im = s2.makeImageSnapshot()
        _BG[key_] = im
    else: _BG[key_] = _BG.pop(key_)
    return _BG[key_]
def _hue(sc): return sum(ord(ch) * (i + 3) for i, ch in enumerate(str(sc.get("thing") or sc.get("prop") or ""))) % len(STAGES)
def _val(sc, name, t):
    """A value of the picture now: it slides from what the picture before had (`was`) to its own in the first second."""
    d = {"light": 1.0, "water": 1.0 if sc.get("place") == "beach" else 0.0, "weight": 0.0, "cold": 0.0}[name]; b = float((sc.get("values") or {}).get(name, d)); a = float((sc.get("was") or {}).get(name, b)); return lerp(a, b, io((t - 0.35) / (0.12 if name == "light" else 1.3)))
def _paint(sc, img, n):
    pl = sc.get("place")
    if pl == "plate":
        def plate(k): im = skia.Image.fromarray(cv2.cvtColor(house(img), cv2.COLOR_RGB2RGBA), colorType=skia.kRGBA_8888_ColorType); k.drawImageRect(im, R(OX, OY, OW, OH), SM); (k.drawRect(R(OX, OY, OW, OH), P("#0A0B2E", 0.72 * n)) if n > 0 else None)
        return ("plate", img, n), plate
    if pl == "street": return ("street", n), lambda k: (k.translate(160, 0), street(k, 620, 0.4, n=n, near=True, windows_lit=0.9 * n, lamps=n), k.translate(-160, 0))
    if pl not in PLACES or pl == "stage": return ("stage", _hue(sc), n), lambda k: pl_stage(k, n, _hue(sc))
    return (pl, n), lambda k: PLACES[pl]["draw"](k, n)
def frame_canvas(c, sc, img, t, dur):
    """The whole picture `sc` at t seconds of its `dur`, painted on a 1920 x 1080 canvas."""
    k = CAMS[_cam(sc)]; pl = sc.get("place") if sc.get("place") == "plate" or sc.get("place") in PLACES else "stage"; i = _i(sc); who = sc.get("who") or "you"; dur = max(0.4, float(dur)); u = cl(t / dur)
    dark = 1 - cl(_val(sc, "light", t)); cold = cl(_val(sc, "cold", t)); weight = cl(_val(sc, "weight", t)); water = cl(_val(sc, "water", t)); drift = 0.6 * io(u) + 0.4 * u; live = pl == "street" and _cam(sc) in ("far", "wide")
    push = 0.055 * (1 - out5(t / 0.5)) + lerp(0.0, 0.05, drift); z = (1 + push) * (1.0 if live else k["z"]); sx = (14 - 34 * drift) * (1 if i == 0 else -1) * (1.6 if _cam(sc) in ("far", "wide") else 1.0)
    c.save(); c.translate(960, 640); c.scale(z, z); c.translate(-960 + sx, -640 + (0 if _cam(sc) in ("far", "wide") else 60 if _cam(sc) == "mid" else 90))
    if live:                                                              # the town is walked through: its layers slide
        if _cam(sc) == "far": c.translate(960, 900); c.scale(0.86, 0.86); c.translate(-960, -900)
        street(c, 300 + 40 * i + _hue(sc) * 90 + t * 70, t, n=dark, windows_lit=0.95 * io(rm(t, 0.6, 2.2)) * dark if (sc.get("was") or {}).get("light", 0) else 0.9 * dark, lamps=dark * cl(rm(t, 0.5, 0.7) if (sc.get("was") or {}).get("light", 0) else 1), near=_cam(sc) == "wide")
    else:
        for q, a in (((round(dark * 4) / 4), 1.0),) if dark in (0.0, 1.0) or not (sc.get("was") or {}).get("light", 0) else ((0.0, 1.0), (1.0, dark)):
            key_, draw = _paint(dict(sc, place=pl), img, q); p = skia.Paint(); p.setAlphaf(a); c.drawImage(_bg(key_ + (k["soft"],), draw, k["soft"]), OX, OY, SM, p)
        if pl == "beach": al_beach(c, t, dark, water)
        elif pl == "stage": al_stage(c, t, dark)
        elif pl in PLACES and not (k["soft"] and pl == "map"): PLACES[pl]["alive"](c, t, dark)
    c.restore()
    c.save(); z = 1 + push; c.translate(960, 700); c.scale(z, z); c.translate(-960 + sx * 0.35, -700); ind = pl in ("space", "deep", "cave", "body"); n_ = 0.62 * dark * (0.4 if ind else 1); rim = ("#A9C2FF", 0.8 * dark, 7, 6) if dark > 0.05 else (PLACES[pl]["tint"] if pl in PLACES else "#FFF6C8", 0.85, -6, 5); sh = (0.5 if i == 0 else -0.5, -0.22, 0.30 * (1 - dark) * (_cam(sc) in ("far", "wide")) * (pl not in ("space", "deep")))
    prop = sc.get("prop") if sc.get("prop") in PROPS else None; box = prop_box(sc); held = bool(prop and PROPS[prop].get("hold") and sc.get("pose") == "sip" and who != "nobody" and k["s"])
    if prop and not held:
        x, s = _prop_at(sc); y = k["py"] - AIR[_cam(sc)] * bool(PROPS[prop].get("air")) + 26 * weight; pop = spring(t - 0.05, 2.1, 7.5) if _cam(sc) == "object" else spring(t - 0.02, 1.8, 8)
        if not PROPS[prop].get("air"): c.drawOval(R(x - box[2] * 0.52, y - 14 * s, box[2] * 1.04, 34 * s), P(INK, 0.24 * (1 - 0.5 * dark), blur=9))
        c.save(); c.translate(x, y + (7 * math.sin(t * 1.9) if PROPS[prop].get("air") else 0)); c.scale(s * (0.72 + 0.28 * pop) * (1 + 0.10 * weight), s * (0.72 + 0.28 * pop) * (1 - 0.14 * weight)); glow = PROPS[prop]["draw"] in (pr_candle, pr_fire, pr_bulb, pr_sun, pr_moon, pr_bolt)
        PROPS[prop]["draw"](c, t, dark if glow else n_, sc.get("values") or {}) if PROPS[prop].get("v") else PROPS[prop]["draw"](c, t, dark if glow else n_); c.restore()
    if who != "nobody" and k["s"]:
        def man(x, y, s, skin, tt, flip):
            o = dict(turn=0.45, look=(0.55, 0.0)); o.update(POSES.get(sc.get("pose"), po_stand)(tt)); f = dict(FACES.get(sc.get("face"), FACES["smile"])); f["blink"] = max(f.get("blink", 0.0), blink(tt % 2.9, (0.9, 2.3))); o.update(f); up = o.pop("up", 0.0) * s
            if skin: o["skin"] = skin; o.pop("prop", None)
            if weight > 0: o["sq"] = max(o.get("sq", 0), 0.30 * weight); o["hy"] = o.get("hy", 0) + 22 * weight; o["lh"], o["rh"] = tuple(tuple(lerp(a, b, 0.8 * weight) for a, b in zip(o.get(h, d), d)) for h, d in (("lh", (-88, -52)), ("rh", (88, -48))))
            if cold > 0: o["hx"] = o.get("hx", 0) + 2.0 * cold * math.sin(tt * 43)
            step = (tt - dur / 2) * (74 if sc.get("pose") == "walk" else 150 if sc.get("pose") == "run" else 0) * s * (-1 if flip else 1) * 0.6
            if _cam(sc) in ("mid", "close"): o["legs"] = False; step *= 0.2
            figure(c, x + step, y - up, s, o, tt, n=n_, flip=flip, rim=rim, warm=0.7 * (1 - dark), shadow=sh)
            if cold > 0.3: u_ = (tt * 0.7) % 1; c.drawCircle(x + step + (-1 if flip else 1) * s * (112 + 90 * u_), y - s * (292 + 34 * u_), s * (15 + 44 * u_), P("#FFFFFF", 0.42 * (1 - u_) * cold, blur=8 * s))
        X, Y, S_ = k["x"][i], k["y"], k["s"]; ex = CROWD[_cam(sc)][:1 if who == "two" else 3] if who in ("two", "crowd") else ()
        for j, (dx, f_, m) in enumerate(ex): man(X + dx * (1 if i == 0 else -1), Y - 6, S_ * m, FOLK[f_], t + 0.37 * (j + 1), i == 1)
        man(X, Y, S_, FOLK[0] if who == "neighbour" else None, t, i == 1)
        if weight > 0.5: [c.drawPath(poly([(X, Y + 6), (X + d * 70, Y + 14), (X + d * 120, Y - 2), (X + d * 210, Y + 22)], False), P(INK, 0.7 * weight * cl(t * 2), stroke=8)) for d in (-1, 1)] if _cam(sc) in ("far", "wide") else None
    if water > 0.01 and pl != "beach":                                     # the water comes up in front of everything
        y0 = lerp(1100, 430, water)
        for j, (col, a) in enumerate((("#2E8FE0", 0.50), ("#3FB4E6", 0.42))):
            q = skia.Path(); q.moveTo(-200, 1300); [q.lineTo(x, y0 + 16 * j + 12 * math.sin(x * 0.009 + t * (2.1 - 0.6 * j) + j)) for x in range(-200, 2160, 24)]; q.lineTo(2160, 1300); q.close(); c.drawPath(q, P(lit(col, dark), a))
    c.restore()
    if cold > 0.02:
        c.drawRect(R(0, 0, W, H), P("#6FB7E8", 0.20 * cold)); [c.drawCircle((x * 2100 + 26 * math.sin(t + j) - t * 30) % 2000 - 40, (y * 1160 + t * (70 + 120 * z_)) % 1130 - 20, 3 + 6 * z_, P("#FFFFFF", 0.85 * cl(cold * 1.4))) for j, (x, y, z_) in enumerate(_ST[300:370])]
        for x, y, a in ((0, 0, 0), (W, 0, 90), (W, H, 180), (0, H, 270)): c.save(); c.translate(x, y); c.rotate(a); [c.drawPath(poly([(0, j * 62), (150 * cold - j * 24, 20 + j * 40), (0, j * 62 + 34)]), P("#FFFFFF", 0.7 * cold)) for j in range(5)]; c.restore()
    at = place(sc)
    if sc.get("big") and at.get("big") and t > 0.10:
        cx, y, size = at["big"][:3]; ls = lines_of(sc["big"], len(at["big"]) > 3 and at["big"][3] == 2); b = big_box(sc, at["big"]); g = spring(t - 0.10, 2.2, 7.5); c.save(); c.translate(cx, b[1] + b[3] / 2); c.scale(0.7 + 0.3 * g, 0.7 + 0.3 * g); c.translate(-cx, -(b[1] + b[3] / 2)); a = cl((t - 0.10) * 9)
        if sc.get("band"): rr(c, b[0] - 26, b[1] - 16, b[2] + 52, b[3] + 32, 16, P(INK, 0.94 * a)); c.drawRect(R(b[0] - 26, b[1] + b[3] + 6, b[2] + 52, 10), P(CORAL, a))
        pale = pl in ("ice", "lab", "map", "classroom") and not sc.get("band") and dark < 0.5
        for j, x in enumerate(ls): text(c, x, cx, y + j * size * 1.04, size, INK if pale else SUN if j else PAPER, "big", a=a, track=1.0, shadow=None if sc.get("band") else (0, size * 0.045, PAPER if pale else "#241C46", 0.9))
        c.restore()
    if sc.get("chip") and at.get("chip"): chip(c, sc["chip"].upper(), at["chip"][0], at["chip"][1], t - 0.22, at["chip"][2])

# ------------------------------------------------------------------ the finish and the pixels
_VG = {}; GRAIN = 0.030      # the paper grain, a new one every 6th frame: the sample's own (0.085, every 2nd) made 41.5 MB of 20 s; a 9-minute film stays under 600 MB
def paper(a, i, vig=0.16):
    """The house finish on a drawn frame (BGR): a soft vignette towards the ink colour and the paper grain."""
    if vig not in _VG:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32); v = np.clip((np.hypot(x - W / 2, y - H / 2) / 1180 - 0.45) / 0.55, 0, 1) * vig; v = np.dstack([v] * 3); _VG[vig] = (np.clip((1 - v) * 255, 0, 255).astype(np.uint8), (v * np.array([0x3A, 0x0E, 0x16], np.float32)).astype(np.uint8))
    if "g" not in _VG: r = np.random.default_rng(4); _VG["g"] = [np.dstack([cv2.resize(np.clip(r.normal(128, 46, (H // 2, W // 2)), 0, 255).astype(np.uint8), (W, H))] * 3) for _ in range(4)]
    m, add = _VG[vig]; b = cv2.add(cv2.multiply(a, m, scale=1 / 255), add); return cv2.addWeighted(b, 1.0, _VG["g"][(i // 6) % 4], GRAIN, -GRAIN * 128)
_SURF = []
def still(sc, img, t, dur, size=(W, H), finish=True, i=0):
    """The picture `sc` at t seconds as a BGR array of `size` - always painted at 1920 x 1080 first, so a small copy is the film's own frame made smaller."""
    if not _SURF: _SURF.append(skia.Surface(W, H))
    c = _SURF[0].getCanvas(); c.resetMatrix(); c.clear(skia.ColorBLACK); frame_canvas(c, sc, img, float(t), float(dur)); a = _SURF[0].toarray(colorType=skia.kBGRA_8888_ColorType)[:, :, :3]
    a = paper(a, i) if finish else np.ascontiguousarray(a); return a if tuple(size) == (W, H) else cv2.resize(a, tuple(size), interpolation=cv2.INTER_AREA)
