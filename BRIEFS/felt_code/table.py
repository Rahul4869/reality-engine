# the film as a table: name and frames (30 a second)
SHOTS = [("s1", 81), ("yank", 21), ("inside", 57), ("face", 15), ("mist", 36), ("tiny", 39), ("last", 21), ("hand", 57), ("rain1", 36), ("rain2", 36), ("drown", 18), ("frost", 150), ("fing", 30), ("hail", 72), ("hair", 24),
         ("bolt", 36), ("shock", 42), ("fold", 60), ("drop", 24), ("over", 42), ("blue", 51), ("glass", 87), ("black", 24), ("limp", 72), ("eye", 30), ("fall", 54), ("crash", 21), ("alive", 69), ("tower", 87)]
C5, C6 = "out/clips/c5/%s.mp4", "out/clips/c6/%s.mp4"
SRC = dict(s1="out/render/s1storm/s1storm.mp4", **{q: "out/up/u1/%s.mp4" % q for q in ("yank", "inside", "face", "mist", "last")}, tiny=C5 % "tiny0_3", hand=C5 % "hand_2", rain1=C6 % "rain_2", rain2=C6 % "clamp_1", drown=C6 % "rain_1", frost=C5 % "frB_3", fing=C5 % "fing_2",
           hail=C6 % "hail_2", hair=C6 % "hair_2", bolt="out/clips/c8/boltc_2.mp4", shock=C5 % "shock_2", fold="w/join/fold.mp4", over="w/join/over.mp4", blue=C5 % "blue_1", glass=C6 % "glassf_3", limp="out/clips/c8/limpc_2.mp4", eye=C5 % "eye0_1", fall="out/render/fall1/fall1.mp4", crash=C6 % "crash0_2", alive=C5 % "alive0_1", tower=C5 % "tower3_1")
START = dict(s1=0, yank=30, inside=13, face=16, mist=42, tiny=30, last=46, hand=12, rain1=16, rain2=54, drown=36, frost=9, fing=40, hail=18, hair=12, bolt=10, shock=0, fold=0, drop=60, over=0, blue=28, glass=8, limp=14, eye=44, fall=0, crash=22, alive=6, tower=22)
RATE = dict(tiny=1.3, hand=1.0, rain1=1.3, rain2=1.0, drown=1.2, frost=.945, fing=1.4, hair=1.5, eye=1.15, crash=1.6)
ALIAS = {"drop": "fold"}
MOVES = dict(
 tiny=dict(z=(1.30, 1.05), a=(.5, .52), b=(.5, .46), s=1.3, seed=14, dark=.06, enter=120), hand=dict(z=(1.05, 1.22), a=(.5, .55), s=1.2, seed=21, roll=(-3, 3), rain=.45), rain1=dict(z=(1.24, 1.12), a=(.60, .47), b=(.62, .48), s=2.0, seed=22, rain=.8, enter=90),
 rain2=dict(z=(1.06, 1.20), a=(.52, .44), b=(.52, .40), s=1.5, seed=23, rain=.8), drown=dict(z=(1.35, 1.20), a=(.55, .46), s=2.2, seed=24, rain=.7), fing=dict(z=(1.22, 1.05), a=(.5, .5), s=1.4, seed=25, snow=.5), hair=dict(z=(1.05, 1.16), a=(.5, .45), s=.35, seed=26),
 bolt=dict(z=(1.30, 1.10), a=(.5, .45), s=1.6, seed=27, roll=(4, -4)), fold=dict(z=(1.10, 1.22), a=(.5, .46), b=(.5, .50), s=1.7, seed=28, roll=(-4, 4), snow=.5), drop=dict(z=(1.30, 1.05), a=(.5, .6), s=2.0, seed=29, roll=(6, -8), snow=.8, enter=160),
 over=dict(z=(1.22, 1.04), a=(.5, .52), b=(.5, .44), s=1.8, seed=30, roll=(-16, 5), snow=.5, enter=120), blue=dict(z=(1.02, 1.12), a=(.5, .46), b=(.5, .47), s=.9, seed=31, snow=.4), limp=dict(z=(1.35, 1.05), a=(.5, .50), b=(.5, .50), s=.8, seed=32, roll=(5, -3), snow=.3), eye=dict(z=(1.12, 1.40), a=(.52, .42), b=(.60, .40), s=1.1, seed=33),
 crash=dict(z=(1.25, 1.08), a=(.5, .45), s=3.2, seed=35, roll=(-9, 6), enter=140), alive=dict(z=(1.12, 1.30), a=(.5, .36), b=(.52, .34), s=1.0, seed=36), tower=dict(z=(1.04, 1.16), a=(.50, .45), b=(.52, .38), s=.9, seed=37))
HAILHIT = 1.42
exec(open("code/voice.py", encoding="utf-8").read())               # SEGS, CAPS, LINES, rm
ALT = [(2.70, 1836), (3.40, 2150), (5.30, 2700), (7.0, 3250), (9.0, 4000), (10.4, 4400), (13.9, 5200), (19.5, 6300), (22.9, 7000), (24.9, 7500), (26.3, 7920), (27.0, 7950), (28.3, 7600), (29.1, 7130), (30.5, 8350), (31.2, 8849), (32.2, 9080), (35.1, 9500), (35.9, 9640), (37.9, 9900), (38.3, 9900), (39.3, 9480), (39.42, 1500), (41.1, 11), (45.3, 11)]
ALT = [(rm(a), b) for a, b in ALT]

def _last(f, W, H, u, j, t, k, c):                               # the ring of light closes; it ends dark grey, never black
    v = view(f, W, H, 1.06 + .24 * u, .5, .42, 2.0 * nz(t, 17) - 6 * u, .011 * nz(t, 18), .010 * nz(t, 19)); r = np.hypot((c["xx"] / W - .5) * .62, c["yy"] / H - .36); R = 1.0 - .62 * u ** 1.1
    return v, .02 + .50 * u ** 1.6, lambda x: x * np.clip((R - r) / .24 + .15, .06, 1)[..., None]
def _frostlens(W, H):                                            # ice needles that creep in from the edge of the glass
    r = np.random.default_rng(8); w, h = 540, 960; d = np.full((h, w), 9, F32); ice = np.zeros((h, w), F32)
    for _ in range(380):
        s = r.integers(0, 4); x, y = [(r.uniform(0, w), 0), (r.uniform(0, w), h), (0, r.uniform(0, h)), (w, r.uniform(0, h))][s]; an = [np.pi / 2, -np.pi / 2, 0, np.pi][s] + r.normal(0, .55); L = r.gamma(2.2, 42) + 14; n = int(L / 3)
        for q in range(n):
            x2, y2 = x + 3 * np.cos(an), y + 3 * np.sin(an); e = q / n; wd = max(int(5 * (1 - e)), 1); T = q * 3 / 210 + .0; m = np.zeros((h, w), np.uint8)
            if q % 3 == 0:
                for sg in (-1, 1): bl = (1 - e) * r.uniform(8, 26); cv2.line(ice, (int(x), int(y)), (int(x + bl * np.cos(an + sg * 1.05)), int(y + bl * np.sin(an + sg * 1.05))), float(r.uniform(.35, .8)), 1, cv2.LINE_AA)
            cv2.line(ice, (int(x), int(y)), (int(x2), int(y2)), float(r.uniform(.6, 1)), wd, cv2.LINE_AA); x, y = x2, y2; an += r.normal(0, .05)
    Y, X = np.mgrid[0:h, 0:w].astype(F32); ed = np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y) * .9) / 250; ed += .22 * cv2.resize(r.random((24, 14), F32) - .5, (w, h), interpolation=cv2.INTER_CUBIC)
    ice = np.clip(ice + .35 * cv2.GaussianBlur(ice, (0, 0), 6), 0, 1.1); return cv2.resize(ice, (W, H), interpolation=cv2.INTER_CUBIC), cv2.resize(ed, (W, H))
def _frost(f, W, H, u, j, t, k, c):
    if "fl" not in c["mem"]: c["mem"]["fl"] = _frostlens(W, H)
    ice, ed = c["mem"]["fl"]; z = 1.06 * (1.22 / 1.06) ** smooth(j / 92) * (1 + .10 * smooth((j - 92) / 58))
    if j >= 92: f = c["C"]["shut"].at(min(int((j - 91) * 1.06), 61))
    v = move(f, W, H, u, t, (z, z), (.5, .42), (.5, .34), 1.0 - .4 * u + (1.3 * min((j - 92) / 12, 1) if j >= 92 else 0), 24, (2, -2)).astype(F32); b = smooth((u - .35) / .6)
    l = (v @ np.array([.2, .5, .3], F32))[..., None]; cold = l * np.array([1.18, 1.0, .82], F32); v = v * (1 - .55 * b) + cold * .55 * b                         # the warm colour leaves him
    g = 1.0 * smooth((u - .10) / .9); a = np.clip((g - ed) / .10, 0, 1) * ice; v = v * (1 - .78 * a[..., None]) + a[..., None] * .78 * np.array([250, 240, 226], F32)
    return u8(v + 255 * (.35 + .3 * u) * c["snow"].at(t)), 0, None
def _hail(f, W, H, u, j, t, k, c):
    s = j / FPS; d = s - HAILHIT; kick = np.exp(-max(d, 0) / .12) * (d >= 0); v = move(f, W, H, u, t, (1.05, 1.22), (.5, .42), (.5, .36), 1.6, 41, (-3, 4)).astype(F32); v = view(u8(v), W, H, 1 + .10 * kick, .5, .5, 7 * kick * np.sin(d * 60), .03 * kick * np.sin(d * 85), .04 * kick * np.cos(d * 70)).astype(F32) if kick > .03 else v
    v = c["hail"].draw(v, t, light=1.05)
    if -.17 < d < .03:                                           # one stone comes for the lens
        e = (d + .17) / .20; px = int(H * (.05 + .62 * e ** 2.6)); sp = c["hail"].L[3]; q = cv2.resize(cv2.warpAffine(sp, cv2.getRotationMatrix2D((80, 80), 40 + 500 * d, 1), (160, 160)), (px, px), interpolation=cv2.INTER_CUBIC); q[..., :3] *= q[..., 3:] / 255; q = cv2.GaussianBlur(q, (0, 0), 1 + px * .012); q = cv2.blur(q, (1, max(int(px * .16), 1)))
        x0, y0 = int(W * (.62 - .10 * e) - px / 2), int(H * (1.02 - .55 * e) - px / 2); a0, b0, a1, b1 = max(x0, 0), max(y0, 0), min(x0 + px, W), min(y0 + px, H)
        if a1 > a0 and b1 > b0: p = q[b0 - y0:b1 - y0, a0 - x0:a1 - x0]; al = p[..., 3:] / 255; v[b0:b1, a0:a1] = v[b0:b1, a0:a1] * (1 - al) + p[..., :3] * .92
    if 0 <= d < .30:
        r = np.random.default_rng(77); g = np.exp(-d / .035); v = v * (1 - .6 * g) + 240 * .6 * g
        for q in range(70 if d > .02 else 0):
            an, sp, sz = r.uniform(0, 6.28), r.uniform(.5, 2.8), .006 + .05 * r.random() ** 3; R_ = sp * d * H * .9 + .03 * H; px = max(int(sz * H), 3); x0, y0 = int(W * .52 + R_ * np.cos(an) - px / 2), int(H * .47 + R_ * np.sin(an) - px / 2)
            p = cv2.resize(cv2.warpAffine(c["hail"].L[q % 9], cv2.getRotationMatrix2D((80, 80), r.uniform(0, 360) + 900 * d, 1) * np.float32([[1, 1, 1], [.55, .55, 1]]), (160, 160)), (px, px), interpolation=cv2.INTER_AREA); p[..., :3] *= p[..., 3:] / 255; a0, b0, a1, b1 = max(x0, 0), max(y0, 0), min(x0 + px, W), min(y0 + px, H)
            if a1 > a0 and b1 > b0: p = p[b0 - y0:b1 - y0, a0 - x0:a1 - x0]; v[b0:b1, a0:a1] = v[b0:b1, a0:a1] * (1 - p[..., 3:] / 255) + p[..., :3]
    return u8(v), 0, None
SK = {}
def _shock(f, W, H, u, j, t, k, c):
    if not SK: SK["s"] = cv2.imread("out/pics/w4/skel_b.jpg")
    h, w = f.shape[:2]; on = {0: .75, 1: 1, 4: 1, 5: 1, 6: 1, 7: 1, 10: .9, 11: 1, 12: .9, 15: .6, 16: .3}.get(j, 0)
    if on: f = u8(f * (1 - on) + cv2.resize(SK["s"], (w, h), interpolation=cv2.INTER_CUBIC).astype(F32) * 1.12 * on)
    v = move(f, W, H, u, t, (1.22, 1.08), (.5, .30), (.52, .38), 2.4, 43, (-4, 5))
    if j in (0, 4, 10): v = v.astype(F32); v = u8(v + (255 - v) * .5 * np.array([1.0, .80, .88], F32))
    return v, 0, None
def _glass(f, W, H, u, j, t, k, c):                              # region after region goes dark, from the rim to the middle
    m = c["mem"]; h, w = f.shape[:2]; g = f.astype(F32); hs = cv2.cvtColor(cv2.resize(f, (w // 4, h // 4), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2HSV); gm = ((hs[..., 0] > 9) & (hs[..., 0] < 30) & (hs[..., 1] > 110) & (hs[..., 2] > 90)); gm[int(h / 4 * (.40 + .12 * smooth(u / .6))):] = 0
    if "seeds" not in m: r = np.random.default_rng(12); m["seeds"] = np.stack([r.uniform(-1, 1, 46), r.uniform(-1, 1, 46)], 1); d = np.hypot(m["seeds"][:, 0], (m["seeds"][:, 1] - .25)); m["off"] = .10 + .86 * (1 - np.argsort(np.argsort(d)) / 45.0); m["box"] = None
    if gm.sum() > 300:
        ys, xs = np.nonzero(gm); b = np.array([np.percentile(xs, 3), np.percentile(xs, 97), np.percentile(ys, 3), np.percentile(ys, 97)]) * 4; m["box"] = b if m["box"] is None else m["box"] * .7 + b * .3
    s = m["off"]                                                  # rim first
    b = m["box"]; Y, X = np.mgrid[0:h // 4, 0:w // 4].astype(F32) * 4; nx, ny = (X - (b[0] + b[1]) / 2) / (b[1] - b[0]) * 2, (Y - (b[2] + b[3]) / 2) / (b[3] - b[2]) * 2; D = np.stack([np.hypot(nx - p[0], (ny - p[1]) * 1.1) for p in m["seeds"]]); ix = D.argmin(0); tm = .05 + .66 * s; q = (u - tm) / .03; r = np.random.default_rng(j // 2); lit = np.where(q < 0, 1, np.where(q < 1, (r.random(46) > .5) * .9, 0)).astype(F32)
    if u < .08: lit[:] = 1
    L = cv2.GaussianBlur(lit[ix], (0, 0), 2.2); L = cv2.resize(L, (w, h))[..., None]; hs2 = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); gold = np.clip((32 - np.abs(hs2[..., 0].astype(F32) - 19) * 2.2) / 10, 0, 1) * np.clip((hs2[..., 1].astype(F32) - 60) / 50, 0, 1); gold[int(h * (.42 + .12 * smooth(u / .6))):] = 0; gold = cv2.GaussianBlur(gold, (0, 0), 1.5)[..., None]; rim = np.clip((np.hypot(X - (b[0] + b[1]) / 2, (Y - (b[2] + b[3]) / 2) * .82) / (b[1] - b[0]) - .56) / .04, 0, 1); gold *= 1 - cv2.resize(rim.astype(F32), (w, h))[..., None]
    lum = (g @ np.array([.114, .587, .299], F32))[..., None]; dead = lum * .30 * np.array([1.15, 1.0, .9], F32); o = g * (1 - gold * (1 - L)) + dead * gold * (1 - L)
    if j < 12:                                                   # his living face turns to glass from the crown down
        if "face" not in m: m["face"] = cv2.resize(lips(cv2.imread("out/pics/w2/blue_e1.jpg"), .10, 111, (.3, .72, .42, .72)), (w, h), interpolation=cv2.INTER_CUBIC).astype(F32); m["wn"] = cv2.resize(np.random.default_rng(6).random((16, 9), F32) - .5, (w, h), interpolation=cv2.INTER_CUBIC)
        fc = m["face"]; e = cv2.resize(Y, (w, h)) / h; dd = np.hypot((cv2.resize(X, (w, h)) / w - .5) * .7, e - .14) + .10 * m["wn"]; Q = np.clip((j - 1) / 9.5, 0, 1); op = np.clip((Q * 1.05 - dd) / .10, 0, 1)[..., None]; gy = (fc @ np.array([.114, .587, .299], F32))[..., None] * .95 + np.array([24, 16, 8], F32); fc = fc * (1 - .8 * Q) + gy * .8 * Q
        o = fc * (1 - op) + o * op + 4 * op * (1 - op) * np.array([110, 95, 70], F32)
    z = 1.18 * (1.45 / 1.18) ** u; return move(u8(o), W, H, u, t, (z, z), (.5, .30), (.5, .28), .7, 45, (-3, 3)), .02 + .25 * smooth((u - .75) / .25), None
def _black(f, W, H, u, j, t, k, c): return np.zeros((H, W, 3), np.uint8), 0, None
def _fall(f, W, H, u, j, t, k, c): v = view(f, W, H, 1.04, .5, .5, 1.5 * nz(t, 51), .006 * nz(t, 52), .006 * nz(t, 53)); v = np.power(v.astype(F32) / 255, .84) * 266; l = v.mean(2, keepdims=True); return u8(l + (v - l) * 1.22), 0, None
def coldlip(f):                                                  # the painted lower lip takes the tone of his natural upper lip, paler
    g = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); H_, S_ = g[..., 0].astype(F32), g[..., 1].astype(F32); m = np.clip((H_ - 119) / 5, 0, 1) * np.clip((168 - H_) / 4, 0, 1) * np.clip((S_ - 85) / 30, 0, 1); y = int(.70 * len(m)); m[y:] = 0
    m = cv2.GaussianBlur(cv2.dilate(m, np.ones((9, 9))), (0, 0), 5)[..., None]; q = f.astype(F32); l = (q @ np.array([.2, .5, .3], F32))[..., None]; l = cv2.GaussianBlur(l, (0, 0), 4)[..., None] * .6 + l * .4
    return u8(q * (1 - m) + (l * .75 + 34 * np.clip((l - 25) / 50, 0, 1)) * np.array([1.02, .84, 1.26], F32) * m)
PUNCH = [(0, 1.95, (.50, .355), 34), (29, 2.30, (.44, .47), 58), (51, 1.10, (.5, .40), 2)]                      # first frame, zoom, looks at, first frame of the clip: one picture a word
def _alive(f, W, H, u, j, t, k, c):
    a, z, p, st = [x for x in PUNCH if x[0] <= j][-1]; q = (j - a) / FPS; f = coldlip(c["C"]["alivex"].at(int(st + j - a))); kick = np.exp(-q / .07)
    return move(f, W, H, q, t, (z * (1 + .10 * kick), z * 1.10), p, p, 1.2 + 2.5 * kick, 36), 0, None
STRIKE, SNAP, DROP, LOOP = 50, 69, 76, 82                       # bolt hits the tree, the branch bursts, he falls, the film's first picture
def _tower(f, W, H, u, j, t, k, c):
    C = c["C"]
    if j >= LOOP:
        q = j - LOOP; g = cv2.imread("w/pre/%04d.jpg" % (8 - (LEN["tower"] - j))); return vblur(cv2.resize(g, (W, H), interpolation=cv2.INTER_AREA), 420 * k * (1 - q / 5.0) ** 1.5 + 1), 0, None
    if j < STRIKE: v = move(C["tower"].at(j), W, H, j / STRIKE, t, (1.04, 1.12), (.50, .45), (.51, .42), .9, 37)
    elif j < DROP:
        e = (j - STRIKE) / (SNAP - STRIKE); n = 20 * e ** .8 if j < SNAP else 20 + (j - SNAP) * 1.7; sag = .035 * min(e, 1) ** 3; kick = np.exp(-(j - STRIKE) / 4.0) + (2.2 * np.exp(-(j - SNAP) / 3.0) if j >= SNAP else 0)
        v = view(C["snapa"].at(int(n)), W, H, 1.12 + .10 * min(e, 1), .5, .42 - sag, (1.2 + 5 * kick + 3 * min(e, 1) ** 2) * nz(t, 61), (.010 + .035 * kick + .016 * min(e, 1) ** 2) * nz(t * 1.6, 62), (.009 + .035 * kick + .016 * min(e, 1) ** 2) * nz(t * 1.6, 63))
        if j in (STRIKE, STRIKE + 1, SNAP): v = u8(v.astype(F32) + (255 - v.astype(F32)) * (.75 if j == STRIKE else .4) * np.array([1.0, .84, .90], F32))
    else:
        q = (j - DROP) / (LOOP - DROP); v = view(C["snapb"].at(int(9 + 13 * q)), W, H, 1.16, .5, .46 - .10 * q * q, 6 * q * q, .02 * nz(t, 64), 0); v = vblur(v, k * (20 + 330 * q ** 2))
    return u8(v + 255 * .35 * c["rain"].at(t, v=(2.6, 4.2, 7.0) if j < DROP else (-2, -3, -5))), 0, None
SPECIAL = dict(alive=_alive, tower=_tower, last=_last, frost=_frost, hail=_hail, shock=_shock, glass=_glass, black=_black, fall=_fall)
for _q in ("shut", "snapa", "snapb", "alivex"): SRC[_q] = "w/pick/%s.mp4" % _q
for _q in list(SRC):                                             # the sharpened copies hold only the frames used
    _p = "out/up/f2/%s.mp4" % {"bolt": "boltc", "limp": "limpc"}.get(_q, _q)
    if not os.path.exists(_p) and _q not in ("bolt", "limp"): _p = "out/up/f1/%s.mp4" % _q
    if os.path.exists(_p) and not os.environ.get("RAW"): SRC[_q] = _p; START[_q] = {'bolt': 2}.get(_q, 0)
