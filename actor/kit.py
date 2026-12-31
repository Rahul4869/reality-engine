"""The three people as looks, and one call that draws a person at a moment."""
import numpy as np, time
from solid import *; from pose import *; from people import Person, M; import paint, face as FC
def man(): return Person(Dims(H=1.04, head=.133, torso=(.125, .150), sh=.084, arm=(.140, .135), leg=(.195, .185), hipw=.047, neck=.020), 'jacket', 'jeans', 'shoe', 'bald')
def king(seat=0): return Person(Dims(H=1.0, head=.146, torso=(.125, .160), sh=.066, arm=(.150, .150), leg=(.215, .195), hipw=.045, neck=.030), 'robe', 'skirt', 'bare', 'crown', seat)
def girl(): p = Person(Dims(H=.73, head=.175, torso=(.115, .125), sh=.066, arm=(.125, .125), leg=(.160, .150), hipw=.042, neck=.018), 'sweater', 'leggings', 'shoe', 'braids'); p.handk = .95; return p
PAL = dict(skin=((253, 188, 146), (206, 124, 92)), top=((30, 58, 38), (12, 26, 22)), trim=((226, 176, 60), (140, 92, 30)), shirt=((236, 232, 240), (150, 140, 175)), legs=((34, 52, 112), (15, 22, 58)), shoe=((44, 50, 84), (22, 24, 48)), sole=((240, 240, 246), (150, 150, 182)), hair=((26, 24, 36), (14, 12, 22)), rib=((246, 172, 8), (178, 104, 6)), crown=((226, 184, 60), (150, 104, 26)), crownd=((172, 126, 36), (112, 76, 20)), dark=((14, 12, 24),) * 2, sock=((236, 230, 240), (170, 160, 190)), inside=((16, 14, 28),) * 2, wax=((250, 226, 170), (214, 160, 96)))
KINGP = {**PAL, 'top': ((40, 46, 100), (19, 22, 52))}
GIRLP = {**PAL, 'top': ((252, 182, 8), (190, 116, 8)), 'legs': ((58, 40, 54), (32, 20, 32)), 'shoe': ((248, 128, 170), (178, 70, 116))}
def draw(cam, who, pose, light, pal, feel, t=0., dt=1 / 24, clip=None):
    who.t = t; k = Skel(who.D, pose); k.C = k.C.astype(F); who.k = k; P = who.parts(k, dt); who._parts = P
    if clip: P = [p for p in P if clip(p)]; who._parts = P
    B = shoot(cam, P)
    if B is None: return None
    c, a = paint.person(cam, B, who, k, light, pal, feel, t); return c, a, B
def over(bg, r):
    c, a, B = r; x0, y0, x1, y1 = B.C; bg[y0:y1, x0:x1] = bg[y0:y1, x0:x1] * (1 - a[..., None]) + c * a[..., None]; return bg
