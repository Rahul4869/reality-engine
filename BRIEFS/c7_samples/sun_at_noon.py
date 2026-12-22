"""C7 sample, the story half: the first 20 seconds of "What if the Sun vanished at noon?" (whatifs/seedbook.json, rank 1). Silent. Code only.
python sun_at_noon.py                 -> sun_at_noon_20s.mp4 (5 processes)
python sun_at_noon.py still 3.2 out.png     python sun_at_noon.py sheet out.png"""
import math, os, subprocess, sys, tempfile, time
import multiprocessing as mp
import numpy as np
import skia
import flatkit as K
from flatkit import *

HERE = os.path.dirname(os.path.abspath(__file__)); SM = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
_BG = {}
def plate(key_, draw, sigma=0.0, w=W, h=H):
    """A layer drawn once a process and kept (a soft background is dear to blur 60 times)."""
    if key_ not in _BG:
        s = skia.Surface(w, h); draw(s.getCanvas()); im = s.makeImageSnapshot()
        if sigma: s2 = skia.Surface(w, h); s2.getCanvas().drawImage(im, 0, 0, SM, skia.Paint(ImageFilter=skia.ImageFilters.Blur(sigma, sigma, skia.TileMode.kClamp))); im = s2.makeImageSnapshot()
        _BG[key_] = im
    return _BG[key_]
def put(c, im, x=0, y=0, s=1.0): c.save(); c.translate(W / 2 + x, H / 2 + y); c.scale(s, s); c.drawImage(im, -im.width() / 2, -im.height() / 2, K.LINEAR); c.restore()
class cam:
    """The camera of a shot: it arrives fast and settles, then drifts - never a dead hold."""
    def __init__(s, c, t, d, z0=1.0, z1=1.05, x0=0, x1=0, y0=0, y1=0, hit=0.07, at=(W / 2, H / 2)): s.c = c; k = io(t / d) * 0.6 + 0.4 * t / d; s.z = lerp(z0, z1, k) + hit * (1 - out5(t / 0.5)); s.x = lerp(x0, x1, k); s.y = lerp(y0, y1, k); s.at = at
    def __enter__(s): s.c.save(); s.c.translate(*s.at); s.c.scale(s.z, s.z); s.c.translate(-s.at[0] + s.x, -s.at[1] + s.y)
    def __exit__(s, *a): s.c.restore()


# 1 ---------------------------------------------------------------- he pulls the cord and the Sun goes off
def s1(c, t, d, i):
    PULL = 0.95; off = rm(t, PULL, PULL + 0.10); on = 1 - off; after = max(0, t - PULL)
    c.drawRect(R(0, 0, W, H), P(shader=lin((0, 0), (W, H), [(0, mix("#3B1E6E", "#0A0B2A", off), 1), (1, mix("#B23A5E", "#1A1748", off), 1)])))
    with cam(c, t, d, 1.0, 1.06, hit=0.0, at=(1000, 640)):
        milky(c, 0.25 + 0.6 * off, -18, 420); stars(c, 0.30 + 0.7 * off, t)
        sx, sy, r = 1235, 330, 262 * (1 + 0.035 * math.sin(max(0, 0.95 - t) * 9) * on); sun(c, sx, sy, r, t, on=on)
        if 0 < after < 0.7: k = out3(after / 0.7); c.drawCircle(sx, sy, r * (1 + k * 1.5), P("#FFE9A8", 0.75 * (1 - k), stroke=26 * (1 - k) + 1))
        if off > 0: c.drawCircle(sx, sy, r, P("#FF9A3D", 0.55 * math.exp(-after * 2.2), stroke=7))
        # the cord
        pull = key(t, [(0.30, 0), (0.62, -8), (PULL, 74), (PULL + 0.13, 60)]) if t < PULL + 0.13 else 60 * math.exp(-(after - 0.13) * 5) * math.cos((after - 0.13) * 17)
        cx = 905; sway = 0 if t < PULL + 0.13 else math.sin((after - 0.13) * 6.5) * 34 * math.exp(-(after - 0.13) * 1.1); ey = 612 + pull
        ax, ay = sx - r * 0.97, sy + r * 0.25; bc = mix("#6A60A0", "#FFF3DF", 0.35 + 0.65 * on); N = 17
        c.drawCircle(ax, ay, 15, P(mix("#4A4280", "#FFF3DF", 0.2 + 0.8 * on)))
        for j in range(N + 1): u = j / N; bx = (1 - u) ** 2 * ax + 2 * u * (1 - u) * (cx + 2) + u * u * (cx + sway); by = (1 - u) ** 2 * ay + 2 * u * (1 - u) * (ay + 16) + u * u * ey; c.drawCircle(bx, by, 6.4, P(bc))
        c.drawPath(poly([(cx + sway - 11, ey + 2), (cx + sway + 11, ey + 2), (cx + sway + 19, ey + 38), (cx + sway - 19, ey + 38)]), P(mix("#8A3A46", CORAL, 0.35 + 0.65 * on)))
        if after > 0.12:
            for j in range(7): u = after - 0.12 - j * 0.13; c.drawCircle(sx - r * 0.93 + math.sin(u * 3 + j) * 18, sy - r * 0.42 - 6 - u * 150, 12 + 30 * cl(u), P("#8E88C8", 0.34 * cl(u * 5) * cl(1.25 - u)) if u > 0 else P(INK, 0.0))
        # the little world he stands on
        c.drawCircle(700, 1370, 480, P(shader=rad((900, 960), 700, [(0, mix("#4A4590", "#F0A0A8", on), 1), (0.6, mix("#2A2760", "#A05A9A", on), 1), (1, mix("#1A183F", "#5A3480", on), 1)])))
        for x, y, z in ((560, 960, 34), (860, 985, 46), (700, 1010, 26), (420, 1040, 40), (1010, 1060, 30)): c.drawOval(R(x - z, y - z * 0.36, 2 * z, z * 0.72), P(mix("#1B1945", "#7A4390", on), 0.8)); c.drawOval(R(x - z * 0.9, y - z * 0.36 + 5, 1.8 * z, z * 0.6), P(mix("#25225A", "#9A58A6", on), 0.9))
        hand = (cx + 0 - 742, ey + 12 - 902)
        let = io(rm(t, PULL + 0.16, PULL + 0.42)); rest = (92, -205); rh = tuple(lerp(a, b, let) for a, b in zip((hand[0] / 0.98, hand[1] / 0.98), rest)); reach = io(rm(t, 0.0, 0.25)); rh = tuple(lerp(a, b, reach) for a, b in zip((110, -250), rh)) if t < 0.25 else rh
        lk = key(t, [(0, (0.9, -0.9)), (PULL + 0.25, (0.9, -0.9)), (PULL + 0.42, (0.25, 0.0))]); sq = key(t, [(0.3, -0.04), (0.62, -0.10), (PULL, 0.12), (PULL + 0.2, 0.0)])
        figure(c, 742, 902, 0.98, dict(rh=rh, lh=key(t, [(PULL + 0.3, (-70, -140)), (PULL + 0.6, (-52, -232))]), look=lk, tilt=key(t, [(PULL + 0.2, -9), (PULL + 0.5, 5)]), lean=key(t, [(0.3, 1), (PULL, -4), (PULL + 0.4, 0)]), sq=sq, turn=key(t, [(PULL + 0.2, 0.8), (PULL + 0.45, 0.15)]),
               mouth="smile" if t < PULL + 0.32 else "oops", brow=key(t, [(PULL + 0.1, 0.2), (PULL + 0.4, 1.0)]), blink=blink(t, (PULL + 0.34, 2.05)), curl=math.sin(t * 5) * 0.12 - 0.5 * math.exp(-after * 4) * math.sin(after * 16) * (after > 0), wide=0.75 * io(rm(t, PULL + 0.2, PULL + 0.4))),
               t, n=0.62 * off, rim=("#FFB45A", 0.95 * on, -9, 7) if on > 0.05 else ("#9FB8FF", 0.7, -7, 5), warm=0.9 * on)

# 2 ---------------------------------------------------------------- the street at noon: nobody knows
def s2(c, t, d, i):
    cx = 160 + t * 250
    with cam(c, t, d, 1.02, 1.07, hit=0.06, at=(900, 760)):
        street(c, cx, t); o = walk(t); fx = 800 + t * 34; folk(c, 1, 1660 - t * 215, GY + 70, 0.80, t, flip=True); folk(c, 0, 250 + t * 30, GY + 74, 0.82, t + 0.3)
        o.update(rh=(78, -218 + math.sin(t * 9) * 3), bend=(1, 1), prop=("r", lambda k, h: cup(k, h[0] + 4, h[1] - 14, 4, t, 1)), look=(0.6, 0.0), blink=blink(t, (0.7,)), turn=0.7)
        figure(c, fx, GY + 92, 0.92, o, t, warm=0.8, shadow=(0.55, -0.26, 0.34)); bird(c, 1420 - t * 210, 250 + math.sin(t * 3) * 14, t); bird(c, 1500 - t * 210, 300 + math.sin(t * 3 + 1) * 14, t + 0.13); car(c, -520 + 1500 * max(0, t - 0.25), 1086, 1.12, t, "#2F9F98")
    chip(c, "12:00 NOON", 300, 128, t - 0.18, 46)
def folk(c, k, x, y, s, t, n=0.0, flip=False, pose=None, rim=None):
    o = dict(walk(t, 1.6, 46)); o.update(dict(rh=(44 - math.cos(t * 1.6 * math.pi + math.pi) * 44, -146), look=(0.6, 0), turn=0.6, blink=blink(t % 1.9, (0.9,))) if pose is None else pose); o["skin"] = K.FOLK[k]
    figure(c, x, y, s, o, t, n=n, flip=flip, warm=0.7 * (n < 0.1), rim=rim, shadow=((-0.55 if flip else 0.55), -0.26, 0.30 * (1 - cl(n * 1.3))))
def bird(c, x, y, t, col=INK):
    f = math.sin(t * 17) * 15; q = skia.Path(); q.moveTo(x - 26, y - f); q.quadTo(x - 10, y - 9 - f * 0.4, x, y); q.quadTo(x + 10, y - 9 - f * 0.4, x + 26, y - f); c.drawPath(q, P(col, 0.8, stroke=6))

# 3 ---------------------------------------------------------------- close: a warm sip in the light
def closeup(c, t, n, pose, x=880, y=1500, s=2.42, rim=None, warm=0.0): figure(c, x, y, s, dict(legs=False, **pose), t, n=n, rim=rim, warm=warm)
def s3(c, t, d, i):
    with cam(c, t, d, 1.0, 1.06, x0=20, x1=-20, hit=0.05):
        put(c, plate("soft_noon", lambda k: street(k, 520, 0.4), 15), x=60 - t * 34, y=70, s=1.42)
        for a, b, r_ in ((300, 260, 70), (520, 150, 44), (1560, 330, 92), (1730, 180, 50)): c.drawCircle(a + t * 14, b, r_, P("#FFF6C8", 0.22))
        up = key(t, [(0.10, (96, -196)), (0.48, (52, -268)), (0.95, (52, -268)), (1.35, (104, -200))]); tl = key(t, [(0.15, 0), (0.5, -8), (0.95, -8), (1.3, 3)]); sh = cl(1 - abs(t - 0.72) / 0.32)
        closeup(c, t, 0, dict(rh=up, lh=(-70, -120), bend=(1, 1), prop=("r", lambda k, h: cup(k, h[0] + 6, h[1] - 14, key(t, [(0.2, 0), (0.5, -26), (0.95, -26), (1.3, 0)]), t, 1 - sh)), tilt=tl, blink=max(io(sh * 1.6), blink(t, (1.42,))), look=key(t, [(0.9, (0.6, 0.2)), (1.25, (0.8, -0.8))]), brow=0.3 + 0.4 * rm(t, 1.0, 1.3), turn=0.55, curl=math.sin(t * 4) * 0.10, mouth="smile"), warm=1.0, rim=("#FFF6C8", 0.9, -5, 4))
        c.drawRect(R(-100, -100, W + 200, H + 200), P(shader=lin((W, 0), (500, 900), [(0, "#FFF0A8", 0.42), (1, "#FFF0A8", 0.0)])))
    chip(c, "STILL WARM", 1450, 690, t - 0.55, 44, 2.0)

# 4 ---------------------------------------------------------------- look up: the Sun in the sky is old news
def s4(c, t, d, i):
    c.drawRect(R(0, 0, W, H), P(shader=rad((960, 420), 1300, [(0, "#FFF3B8", 1), (0.22, "#B8ECEB", 1), (0.7, "#4DBBE8", 1), (1, "#2C8FD0", 1)])))
    with cam(c, t, d, 1.0, 1.08, hit=0.07, at=(960, 420)):
        for k in range(16): a = k * math.pi / 8 + t * 0.10; c.drawPath(poly([(960, 420), (960 + 1500 * math.cos(a - 0.07), 420 + 1500 * math.sin(a - 0.07)), (960 + 1500 * math.cos(a + 0.07), 420 + 1500 * math.sin(a + 0.07))]), P("#FFFFFF", 0.13))
        cloud(c, 420 + t * 20, 210, 0.95, "#FFFFFF", 0.95); cloud(c, 1530 + t * 26, 660, 1.1, "#FFFFFF", 0.95); sun(c, 960, 420, 150, t, rays=True)
        # towers leaning in: the view of a man looking straight up
        for pts, col, ed in (([(-60, 1160), (-60, -60), (170, -60), (430, 1160)], "#F2785C", 1), ([(-60, 1160), (-60, 380), (330, 560), (620, 1160)], "#5B4BA8", 1), ([(1980, 1160), (1980, -60), (1720, -60), (1500, 1160)], "#5CB8B2", -1), ([(1980, 1160), (1980, 300), (1610, 520), (1330, 1160)], "#FFD98A", -1)):
            q = poly(pts); c.drawPath(q, P(mix(col, "#3A2468", 0.18))); c.save(); c.clipPath(q, True); a, b = pts[2], pts[3]; vx, vy = b[0] - a[0], b[1] - a[1]; L = math.hypot(vx, vy)
            for m in range(1, 5):
                for j in range(9): 
                    x0, y0 = a[0] + vx * (j + 0.5) / 9 - ed * (72 + (m - 1) * 112) * (0.60 + 0.07 * j), a[1] + vy * (j + 0.5) / 9 + (m - 1) * 8; ww = 60 * (0.55 + 0.07 * j); hh = L / 9 * 0.56; c.save(); c.translate(x0, y0); c.rotate(math.degrees(math.atan2(vy, vx)) - 90); rr(c, -ww / 2, -hh / 2, ww, hh, 5, P(mix("#BFEFF5", col, 0.25))); c.drawPath(poly([(-ww / 2, hh / 3), (ww / 4, -hh / 2), (ww / 2, -hh / 2), (-ww / 4, hh / 2)]), P("#FFFFFF", 0.4)); c.restore()
            c.drawLine(*a, *b, P(mix(col, "#FFFFFF", 0.45), stroke=20)); c.restore()
        for k in range(4): bird(c, 330 + t * 330 + k * 74 * (1 if k % 2 else 1.4), 330 - t * 60 + (k % 3) * 38, t + k * 0.09)
        # the tag that swings in on a string
        tt = t - 0.34
        if tt > 0:
            drop = out3(tt / 0.30); ang = 26 * math.exp(-tt * 2.6) * math.cos(tt * 9.5) - 3; c.save(); c.translate(960 + 92, 420 + 92); c.rotate(ang); y0 = lerp(-60, 150, drop)
            c.drawLine(0, 0, 0, y0, P(PAPER, stroke=6)); c.translate(0, y0); q = poly([(-60, 0), (60, 0), (250, 62), (250, 232), (-250, 232), (-250, 62)]); c.save(); c.translate(10, 16); c.drawPath(q, P(INK, 0.28, blur=9)); c.restore(); c.drawPath(q, P(PAPER)); c.drawPath(poly([(-250, 200), (250, 200), (250, 232), (-250, 232)]), P(CORAL)); c.drawCircle(0, 30, 13, P("#4DBBE8")); c.drawCircle(0, 30, 13, P(INK, stroke=5))
            text(c, "8 MINUTES OLD", 0, 160, 78, INK, "big", track=1.5); c.restore()

# 5 ---------------------------------------------------------------- the last light, still on its way
def s5(c, t, d, i):
    c.drawRect(R(0, 0, W, H), P(shader=lin((0, 0), (W, H), [(0, "#0B0A2C", 1), (0.6, "#1C1652", 1), (1, "#3A1F6B", 1)]))); k = io(rm(t, 0.15, d + 0.05)) * 0.6 + 0.4 * rm(t, 0.15, d + 0.05)
    with cam(c, t, d, 1.0, 1.05, x0=0, x1=-26, hit=0.07, at=(1300, 700)):
        milky(c, 0.55, -14, 760); stars(c, 0.9, t, dx=-t * 10)
        sx, sy, ex, ey = 235, 700, 1560, 700; c.drawCircle(sx, sy, 128, P("#120E30"))
        for j in range(26): a = j * 2 * math.pi / 26 + t * 0.12; c.drawArc(R(sx - 128, sy - 128, 256, 256), math.degrees(a), 7.5, False, P("#FFB347", 0.9, stroke=7))
        text(c, "?", sx, sy + 46, 128, "#FFB347", "big", 0.85)
        x0, x1 = sx + 170, ex - 250; hx = lerp(x0, x1 + 30, k)
        for j in range(28): xx = lerp(x0, x1, j / 27); c.drawCircle(xx, sy, 4.5, P("#8E86D8", 0.75 if xx > hx else 0.15))
        n_ = 5
        for j in range(n_): yy = sy + (j - (n_ - 1) / 2) * 27; hl = hx - abs(j - (n_ - 1) / 2) * 26; q = skia.Path(); q.moveTo(x0, yy); [q.lineTo(lerp(x0, hl, m / 40), yy + math.sin(m * 0.62 - t * 13 + j) * 7 * (m / 40)) for m in range(1, 41)]; c.drawPath(q, P(shader=lin((x0, 0), (hl, 0), [(0, "#FF7A2E", 0.0), (0.55, "#FFB52E", 0.65), (1, "#FFF1B0", 1.0)]), stroke=15)); c.drawCircle(hl, yy, 11, P("#FFF9DC"))
        c.drawCircle(hx, sy, 210, P(shader=rad((hx, sy), 210, [(0, "#FFE28A", 0.55), (1, "#FFB52E", 0.0)])))
        earth(c, ex, ey + 20, 205, t + 3, light=(-0.8, -0.35)); figure(c, ex - 6, ey - 176, 0.40, dict(rh=(92, -250 + math.sin(t * 11) * 14), lh=(-58, -150), look=(-1, 0), turn=-0.5, blink=blink(t, (1.1,)), curl=math.sin(t * 5) * 0.2, sq=0.02 * math.sin(t * 8)), t, warm=0.6, rim=("#FFE9A8", 0.9, 10, 4))
    sec = int(round(500 * k)); s = f"{sec // 60}:{sec % 60:02d}"; p = spring(t - 0.05, 2.2, 7); c.save(); c.translate(700, 330); c.scale(0.7 + 0.3 * p, 0.7 + 0.3 * p)
    text(c, s, 0, 0, 260, PAPER, "big", a=cl(t * 9), shadow=(0, 12, CORAL, 1.0), track=4); c.restore()
    chip(c, "LAST SUNLIGHT, STILL ON ITS WAY", 700, 432, t - 0.35, 38, -1.2)

# 6 ---------------------------------------------------------------- lunch, under a Sun that is not there
def s6(c, t, d, i):
    with cam(c, t, d, 1.0, 1.06, x0=-16, x1=16, hit=0.06, at=(960, 620)):
        put(c, plate("soft_cafe", lambda k: street(k, 1330, 0.4), 9), x=-30 + t * 22, y=-10, s=1.24)
        c.drawRect(R(-100, 900, W + 200, 400), P(shader=lin((0, 900), (0, 1100), [(0, "#EBCDA6", 1), (1, "#CFA27E", 1)])))
        bit = sum(1 for a in (0.45, 1.15) if t > a); up = key(t, [(0.12, 0), (0.40, 1), (0.56, 1), (0.80, 0.25), (1.05, 1), (1.22, 1), (1.45, 0.3)]); hx_, hy_ = lerp(74, 40, up), lerp(-196, -258, up)
        chew = 0.5 < t < 0.98 or t > 1.22; figure(c, 850, 1090, 1.42, dict(legs=False, rh=(hx_, hy_), lh=(-62, -170), bend=(1, 1), prop=("r", lambda k, h: sandwich(k, h[0] + 4, h[1] - 8, -14 + 10 * up, bit)), look=key(t, [(0.6, (0.4, 0.1)), (0.9, (1.0, 0.35))]), turn=0.7, mouth="o" if 0.33 < up and (0.30 < t < 0.45 or 1.0 < t < 1.15) else ("chew" if chew else "smile"), blink=blink(t, (0.62, 1.3)), tilt=3 * up, curl=0.05 * math.sin(t * 14) * chew, brow=0.4 * rm(t, 0.8, 1.0)), t, warm=0.8, rim=("#FFF6C8", 0.8, -7, 5))
        # table, plate, cup, a pigeon that wants some
        c.drawOval(R(360, 868, 1200, 170), P("#B8483A")); c.drawOval(R(360, 850, 1200, 170), P("#FFF6EA")); q = skia.Path(); q.addOval(R(360, 850, 1200, 170)); c.save(); c.clipPath(q, True)
        for a in range(-1, 14):
            for b in range(5): 
                if (a + b) % 2: c.drawPath(poly([(360 + a * 100 - b * 14, 850 + b * 36), (460 + a * 100 - b * 14, 850 + b * 36), (446 + a * 100 - b * 14, 886 + b * 36), (346 + a * 100 - b * 14, 886 + b * 36)]), P(CORAL, 0.9))
        c.drawOval(R(640, 900, 360, 80), P(INK, 0.16, blur=8)); c.restore(); c.drawOval(R(650, 880, 300, 66), P("#FFFFFF")); c.drawOval(R(690, 890, 220, 42), P("#E6E0F2")); cup(c, 560, 872, 0, t, 1)
        px, py = 1240, 905; pk = key(t, [(0.2, 0), (0.32, 1), (0.44, 0), (0.7, 0), (0.95, 0.0)]); st = io(rm(t, 0.75, 1.2)); px -= 70 * st; hb = abs(math.sin(t * 16)) * 10 * (0.75 < t < 1.2); pigeon(c, px, py, 1.5, pk, hb, look=-1)
        # the parasol
        for k in range(8): a, b = 210 + k * 190, 210 + (k + 1) * 190; q = skia.Path(); q.moveTo(960, -210); q.lineTo(a, 150); q.quadTo((a + b) / 2, 205, b, 150); q.close(); c.drawPath(q, P(CORAL if k % 2 else PAPER)); c.drawPath(q, P(shader=lin((0, -200), (0, 200), [(0, INK, 0.0), (1, INK, 0.16)])))
        c.drawRect(R(953, 150, 14, 60), P("#8C5A4A", 0.0))
    chip(c, "12:04", 250, 330, t - 0.15, 50)
def pigeon(c, x, y, s, peck, hb, look=1):
    c.save(); c.translate(x, y); c.scale(s * look, s); c.drawOval(R(-52, -4, 104, 16), P(INK, 0.18, blur=4)); 
    for lx in (-8, 10): c.drawLine(lx, -26, lx, 0, P("#FF7F5C", stroke=5)); c.drawLine(lx, 0, lx + 11, 0, P("#FF7F5C", stroke=5))
    q = skia.Path(); q.moveTo(-66, -44); q.cubicTo(-40, -90, 10, -92, 36, -66); q.cubicTo(44, -30, 10, -14, -16, -18); q.cubicTo(-40, -20, -56, -34, -66, -44); q.close(); c.drawPath(q, P("#8C93C8")); q = skia.Path(); q.moveTo(-56, -48); q.cubicTo(-30, -76, 0, -70, 12, -52); q.cubicTo(-6, -30, -30, -32, -56, -48); q.close(); c.drawPath(q, P("#6B70AE")); c.drawLine(-40, -46, 2, -46, P("#F4F1FF", stroke=5))
    c.translate(30 + hb * 0.7, -66); c.rotate(peck * 62); rr(c, -14, -34, 28, 46, 14, P("#5B9A94")); c.drawCircle(2, -38, 19, P("#6B70AE")); c.drawPath(poly([(18, -42), (40, -34), (18, -30)]), P("#FFC531")); c.drawCircle(8, -42, 6.5, P("#FFFFFF")); c.drawCircle(9.5, -42, 3.6, P(INK)); c.restore()

# 7 ---------------------------------------------------------------- the clock runs out
def s7(c, t, d, i):
    put(c, plate("brick", brick), x=8 - t * 14, y=0, s=1.06 + t * 0.02)
    with cam(c, t, d, 0.92, 1.0, y0=34, y1=34, hit=0.08, at=(960, 540)):
        k = io(rm(t, 0.12, 1.18)); m = lerp(4, 8 + 20 / 60, k); c.drawCircle(990, 600, 412, P(INK, 0.34, blur=26)); c.drawCircle(960, 540, 420, P("#2B2458")); c.drawCircle(960, 540, 398, P(CORAL)); c.drawCircle(960, 540, 366, P(PAPER)); q = skia.Path(); q.addCircle(960, 540, 366); c.save(); c.clipPath(q, True)
        c.drawPath(skia.Path().addArc(R(594, 174, 732, 732), -90, m * 6).lineTo(960, 540).close() if False else poly([(960, 540)] + [(960 + 380 * math.sin(math.radians(a)), 540 - 380 * math.cos(math.radians(a))) for a in np.linspace(0, m * 6, 40)]), P(SUN, 0.85))
        c.drawPath(poly([(594, 700), (1180, 120), (1420, 120), (700, 960)]), P("#FFFFFF", 0.35)); c.restore()
        for j in range(60): a = math.radians(j * 6); r1 = 340; r0 = 296 if j % 5 == 0 else 324; c.drawLine(960 + r0 * math.sin(a), 540 - r0 * math.cos(a), 960 + r1 * math.sin(a), 540 - r1 * math.cos(a), P(INK, stroke=13 if j % 5 == 0 else 5))
        def hand(ang, L, w, col, back=40): a = math.radians(ang); c.drawLine(960 - back * math.sin(a), 540 + back * math.cos(a), 960 + L * math.sin(a), 540 - L * math.cos(a), P(col, stroke=w))
        c.save(); c.translate(8, 12); hand(m * 0.5, 178, 26, mix(PAPER, INK, 0.25)); hand(m * 6, 268, 20, mix(PAPER, INK, 0.25)); c.restore(); hand(m * 0.5, 178, 26, INK); hand(m * 6, 268, 20, INK); hand((m % 1) * 360, 300, 8, CORAL, 70); c.drawCircle(960, 540, 24, P(CORAL)); c.drawCircle(960, 540, 9, P(PAPER))
        for j in range(3): bump = 1 if t > 1.2 else 0; c.drawCircle(960, 540, 420 + 60 * out3(rm(t, 1.2 + j * 0.05, 1.5)), P("#FFFFFF", 0.5 * bump * (1 - rm(t, 1.2, 1.5)), stroke=8))
        pigeon(c, 1010, 128, 1.35, key(t, [(0.3, 0), (0.42, 0.5), (0.54, 0)]), 0, look=-1 if t < 0.9 else 1)
    chip(c, "12:08", 1560, 850, t - 1.05, 58, 3.0)
def brick(k):
    k.drawRect(R(0, 0, W, H), P("#E8714F")); import random as _r; r = _r.Random(8)
    for y in range(0, 16):
        for x in range(-1, 14): xx = x * 152 + (76 if y % 2 else 0); rr(k, xx + 5, y * 70 + 5, 142, 60, 7, P(mix("#F2865F", r.choice(["#D85A40", "#FFA474", "#E8714F"]), 0.6 * r.random())))
    k.drawRect(R(0, 0, W, H), P(shader=lin((W, 0), (0, H), [(0, "#FFF0A8", 0.45), (0.45, "#FFF0A8", 0.0), (1, "#3A2468", 0.55)]))); k.drawPath(poly([(0, 420), (900, H), (0, H)]), P("#3A2468", 0.35, blur=3))

# 8 ---------------------------------------------------------------- 12:08:20 - everything, at once
def s8(c, t, d, i):
    O = 0.80; n = rm(t, O, O + 0.07); a_ = max(0, t - O); cx = 640
    if n > 0: c.drawRect(R(0, 0, W, H), P("#04051A"))
    with cam(c, t, d, 0.80, 0.84, hit=0.04, at=(900, 1000)):
        street(c, cx, t, n=n, near=False, st=n * io(rm(t, O + 0.02, O + 0.6))); o = walk(t * 0.999) if t < O - 0.10 else dict(); jump = 0
        if t >= O - 0.10: j = rm(t, O + 0.10, O + 0.50); jump = math.sin(j * math.pi) * 62; o = dict(lf=(-34, 0), rf=(34, 0), sq=key(t, [(O, 0.0), (O + 0.10, 0.16), (O + 0.22, -0.12), (O + 0.48, 0.0), (O + 0.56, 0.14), (O + 0.74, 0.0)]), lh=key(t, [(O + 0.1, (-60, -130)), (O + 0.26, (-112, -260)), (O + 0.75, (-92, -190))]))
        up = io(rm(t, O + 0.10, O + 0.26)); lose = t > O + 0.16; rh = tuple(lerp(p, q, up) for p, q in zip((78, -218), (116, -268)))
        o.update(rh=rh, bend=(1, 1), look=key(t, [(O, (0.6, 0)), (O + 0.12, (0.0, 0.0)), (O + 0.75, (0.0, 0.0)), (O + 0.95, (0.4, -1.0))]), wide=io(rm(t, O + 0.02, O + 0.12)), mouth="smile" if t < O + 0.05 else "o", brow=io(rm(t, O, O + 0.12)), turn=0.6 if t < O else 0.25, tilt=key(t, [(O + 0.75, 0), (O + 1.0, -12)]), curl=(-0.28 if t < O else math.sin(a_ * 15) * 0.9 * math.exp(-a_ * 3)))
        if not lose: o["prop"] = ("r", lambda k, h: cup(k, h[0] + 4, h[1] - 14, 4, t, 1 - n))
        for k_, x_, fl in ((1, 1500, True), (2, 330, False)): folk(c, k_, x_ + (-1 if fl else 1) * min(t, O) * 120, GY + 72, 0.82, min(t, O), n=0.62 * n, flip=fl, rim=("#A9C2FF", 0.6 * n, 7, 6), pose=None if t < O else dict(look=(0.2, -1.0), tilt=-10 * io(rm(t, O + 0.4, O + 0.7)), wide=io(rm(t, O + 0.05, O + 0.2)), mouth="o", lf=(-24, 0), rf=(26, 0), hip=0, lean=0, lh=(-64, -150), rh=(64, -150), turn=0.3, curl=0))
        X = 860 + min(t, O) * 40; Y = GY + 92; c.drawOval(R(X - 90 + jump * 0.3, Y - 12, 180 - jump * 0.6, 24), P(INK, 0.35 * n, blur=6)); figure(c, X, Y - jump, 0.92, o, t, n=0.62 * n, warm=0.8 * (1 - n), shadow=(0.55, -0.26, 0.34 * (1 - n)), rim=("#A9C2FF", 0.75 * n, 8, 6))
        if lose: f = t - O - 0.16; yy = min(Y - 280 - 420 * f + 1500 * f * f, Y - 26); land = yy >= Y - 27; c.save(); c.saveLayer(None, skia.Paint(ColorFilter=skia.ColorFilters.Matrix([0.5, 0, 0, 0, 0, 0, 0.5, 0, 0, 0, 0, 0, 0.85, 0, 0.04, 0, 0, 0, 1, 0]))); cup(c, X + 128 + min(f, 0.72) * 130, yy, min(f, 0.70) * 520 if not land else 92, t); c.restore(); c.restore()
        if n < 1: bird(c, 1300 - t * 210, 80, t)
    if t < O: chip(c, "12:08:19", 330, 128, 9, 46)
    else: chip(c, "12:08:20", 330, 128, 9 if a_ > 0.3 else 0.12 + a_, 46)

# 9 ---------------------------------------------------------------- close, in the dark
def roofs(k): k.translate(960, 1075); k.scale(0.6, 0.6); k.translate(-960, -1075); street(k, 700, 0.4, n=1.0, near=False)
def s9(c, t, d, i):
    c.drawRect(R(0, 0, W, H), P(shader=lin((0, 0), (0, H), [(0, "#05061C", 1), (1, "#1D1A55", 1)])))
    with cam(c, t, d, 1.02, 1.12, hit=0.05, at=(960, 560)):
        put(c, plate("soft_dark", roofs, 9), y=130, s=1.26); stars(c, 0.9, t, h=560, n=300)
        dart = key(t, [(0.30, (-0.9, 0.0)), (0.36, (-0.9, 0.0)), (0.44, (0.9, 0.0)), (0.80, (0.9, 0.0)), (0.92, (0.1, -1.0))])
        closeup(c, t, 0.74, dict(lh=(-86, -286 + math.sin(t * 30) * 2), rh=(94, -286 - math.sin(t * 30) * 2), bend=(-1, 1), look=dart, wide=1.0, brow=1.0, mouth="flat" if t < 0.85 else "o", turn=0.1, blink=blink(t, (0.18, 0.62, 0.70)), curl=0.25 + 0.05 * math.sin(t * 28), tilt=math.sin(t * 28) * 0.5 - 4 * rm(t, 0.8, 1.0)), x=960, y=1530, s=2.5, rim=("#A9C2FF", 0.95, -4, 4))

# 10 --------------------------------------------------------------- one by one, the windows
def s10(c, t, d, i):
    k = rm(t, 0.10, 1.9); dr = -t * 9
    with cam(c, t, d, 0.80, 0.62, hit=0.0, at=(960, 1075)):
        street(c, 980, t, n=1.0, near=False, st=0.0, windows_lit=k * 0.95, lamps=cl(spring(t - 0.30, 5, 9)) if t > 0.30 else 0.0); X = 1190; r_ = 0.85 * rm(t, 0.3, 0.4)
        folk(c, 2, 560, GY + 74, 0.82, t, n=0.6, rim=("#FFD98A", r_, -6, 7), pose=dict(look=(0.3, -1.0), tilt=-9, wide=0.5, mouth="o", turn=0.2)); folk(c, 1, 1760, GY + 74, 0.82, t, n=0.6, flip=True, rim=("#FFD98A", r_, -6, 7), pose=dict(look=(0.3, -1.0), tilt=-9, wide=0.5, mouth="o", turn=0.2, rh=(96, -300 + math.sin(t * 6) * 5)))
        figure(c, X, GY + 96, 0.86, dict(look=key(t, [(0.9, (0.2, -1.0)), (1.2, (-0.6, -0.8))]), tilt=-10, turn=-0.1, wide=0.55, brow=0.8, mouth="o" if t < 1.3 else "flat", blink=blink(t, (1.15, 2.2)), curl=math.sin(t * 3) * 0.12, lh=(-60, -128), rh=(60, -128), sq=0.015 * math.sin(t * 5)), t, n=0.55, rim=("#FFD98A", r_, -6, 7));
    p = t - 0.50
    if p > 0:
        for j, (w_, x_) in enumerate((("THIS IS", 575), ("NOON.", 1345))):
            q = spring(p - j * 0.30, 2.2, 7.5)
            if p > j * 0.30: c.save(); c.translate(x_, 392); c.scale(0.6 + 0.4 * q, 0.6 + 0.4 * q); text(c, w_, 0, 0, 262, PAPER if not j else SUN, "big", a=cl((p - j * 0.30) * 10), shadow=(0, 13, "#3A2C86" if not j else CORAL, 1.0), track=3); c.restore()


SHOTS = [(s1, 2.4), (s2, 2.1), (s3, 1.7), (s4, 1.8), (s5, 2.6), (s6, 1.7), (s7, 1.5), (s8, 2.2), (s9, 1.4), (s10, 2.6)]
TOTAL = sum(d for _, d in SHOTS); NF = int(round(TOTAL * FPS)); _G = []
def frame(i):
    t = i / FPS; a = 0.0
    for fn, d in SHOTS:
        if i < round((a + d) * FPS): break
        a += d
    if not _G: _G.append(skia.Surface(W, H))
    c = _G[0].getCanvas(); c.clear(skia.ColorBLACK); fn(c, t - a, d, i)
    return grade(_G[0].toarray(colorType=skia.kBGRA_8888_ColorType), i, 0.30 if fn in (s1, s5, s9, s10) else 0.13)
def chunk(a):
    k, lo, hi, d = a; p = os.path.join(d, f"c{k:02d}.mp4"); t0 = time.time()
    e = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-threads", "1", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-vf", "scale=out_color_matrix=bt709:out_range=tv", p], stdin=subprocess.PIPE)
    for i in range(lo, hi): e.stdin.write(frame(i).tobytes())
    e.stdin.close()
    if e.wait(): raise RuntimeError(f"ffmpeg failed on part {k}")
    return p, hi - lo, time.time() - t0
def main():
    t0 = time.time(); out = os.path.join(HERE, "sun_at_noon_20s.mp4")
    with tempfile.TemporaryDirectory() as d:
        n = 20; jobs = [(k, NF * k // n, NF * (k + 1) // n, d) for k in range(n)]
        with mp.Pool(5) as pool: got = pool.map(chunk, jobs, chunksize=1)
        open(os.path.join(d, "l.txt"), "w").write("".join(f"file '{p.replace(os.sep, '/')}'\n" for p, _, _ in got))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(d, "l.txt"), "-c", "copy", "-movflags", "+faststart", out], check=True)
    cpu = sum(x for _, _, x in got); print(f"{NF} frames, {time.time() - t0:.1f} s wall on 5 processes, {cpu / NF:.3f} s a frame of one process -> {out}")
def _cell(i): import cv2; return cv2.resize(frame(i), (640, 360), interpolation=cv2.INTER_AREA)
def sheet(p, per=2):
    idx = []; a = 0.0
    for _, d in SHOTS: idx += [int((a + d * (j + 0.5) / per) * FPS) for j in range(per)]; a += d
    with mp.Pool(6) as pool: cells = pool.map(_cell, idx)
    cols = 4; rows = -(-len(cells) // cols); g = np.zeros((rows * 366, cols * 646, 3), np.uint8)
    for k, a_ in enumerate(cells): y, x = (k // cols) * 366, (k % cols) * 646; g[y:y + 360, x:x + 640] = a_
    import cv2; cv2.imwrite(p, g)
if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "still": __import__("cv2").imwrite(sys.argv[3], frame(int(float(sys.argv[2]) * FPS)))
    elif len(sys.argv) > 2 and sys.argv[1] == "sheet": sheet(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2)
    else: main()
