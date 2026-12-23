"""The flat 2D sample's drawing kit (skia-python): easing, colour under two lights, the figure whose head is the dot of its question mark, the town, the sky, chips. See docs/CURRENT/SYSTEM.md."""
import math, random
import numpy as np
import skia

W, H, FPS = 1920, 1080, 30
INK = "#241C46"; PAPER = "#FFF3DF"; CORAL = "#FF4F2E"; SUN = "#FFC531"; INDIGO = "#37307A"


# ------------------------------------------------------------------ easing
def cl(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def rm(t, a, b): return cl((t - a) / (b - a)) if b != a else float(t >= b)
def io(x): x = cl(x); return x * x * (3 - 2 * x)
def out3(x): x = cl(x); return 1 - (1 - x) ** 3
def out5(x): x = cl(x); return 1 - (1 - x) ** 5
def in3(x): x = cl(x); return x ** 3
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
def face(name):
    """The house fonts the render job fetches (fonts/ of the folder it runs in): Anton for the large type, Inter at its bold weight for a chip."""
    if name not in _TF:
        f = {"big": "fonts/Anton-Regular.ttf", "chip": "fonts/Inter-Bold.ttf"}[name]; tf = skia.Typeface.MakeFromFile(f)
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

_VG = {}
def grade(a, i, vig=0.30):
    """The house finish on a finished frame (BGRA array): a soft vignette towards the ink colour, and grain that changes every second frame."""
    import cv2
    if vig not in _VG:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32); v = np.clip((np.hypot(x - W / 2, y - H / 2) / 1180 - 0.45) / 0.55, 0, 1) * vig; v = np.dstack([v] * 3)
        _VG[vig] = (np.clip((1 - v) * 255, 0, 255).astype(np.uint8), (v * np.array([0x3A, 0x0E, 0x16], np.float32)).astype(np.uint8))
    if "g" not in _VG: r = np.random.default_rng(4); _VG["g"] = [np.dstack([cv2.resize(np.clip(r.normal(128, 46, (H // 2, W // 2)), 0, 255).astype(np.uint8), (W, H))] * 3) for _ in range(4)]
    m, add = _VG[vig]; b = cv2.add(cv2.multiply(a[:, :, :3], m, scale=1 / 255), add); return cv2.addWeighted(b, 1.0, _VG["g"][(i // 2) % 4], 0.085, -0.085 * 128)
