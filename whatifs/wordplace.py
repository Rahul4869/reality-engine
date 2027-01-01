"""WHERE A LOUD WORD OF OURS STANDS: where the picture is empty, never on a face, in a colour that is not the one behind it. See docs/CURRENT/SYSTEM.md."""
# Where a loud word of ours stands: where the picture is empty (1 Jan 2027). Never on a face or an eye: the face is what the viewer came for. Large where there is room, smaller where there is little, then low in the picture; and in a
# colour that is not the one behind it.
import cv2, numpy as np

SIZES = (.40, .35, .30, .26, .22)      # the height of the word's own box, parts of the picture's: a letter is half of it
SMALL = (.18, .15, .12)      # only where every larger one would touch a face
LARGE = 1.3      # a larger word may have more behind it, but less and less: where much happens everywhere it stays small
EDGE_X, TOP, FOOT, GAP = .035, .045, .93, .02      # so far from the picture's rims, and from a face
UP_TOP, UP_FOOT = .09, .78      # an upright picture: the top 9 % and the bottom 22 % belong to the apps
FACE_R = .13      # a face known by its middle alone: so large at least, parts of the picture's height
EMPTY = .45      # a place in which so little happens (busy, 0 to 1) is empty
GRID = (160, 90)


def text_width(text, high, font=None, wide=16 / 9):
    """How wide a word of one line stands, a part of the picture's width, its box being `high` parts of the height."""
    try:
        from PIL import ImageFont
        from whatifs.paintmove import any_font
        f = ImageFont.truetype(font or any_font(), 200); a, dn = f.getmetrics(); return f.getlength(text) / ((a + dn) * .86) * high / wide * 1.0
    except Exception: return .55 * len(text) * high / wide


def _busy(im):
    """How much happens at each spot of a small picture, 0 to 1: edges of form and colour, rain and brush strokes smoothed away."""
    lab = cv2.cvtColor(cv2.GaussianBlur(cv2.resize(im, GRID, interpolation=cv2.INTER_AREA), (0, 0), 1.0), cv2.COLOR_BGR2LAB).astype(np.float32); g = np.zeros(lab.shape[:2], np.float32)
    for c in range(3): g += cv2.Sobel(lab[..., c], cv2.CV_32F, 1, 0, scale=.25) ** 2 + cv2.Sobel(lab[..., c], cv2.CV_32F, 0, 1, scale=.25) ** 2
    return np.clip(np.sqrt(g) / 22.0, 0, 1)


def heads(im):
    """Our own people's heads by their colour, large pale warm rounds: [[x0, y0, x1, y1]], parts of the picture. A face of another kind is known from the look alone."""
    w, h = 320, 180; s = cv2.cvtColor(cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2HSV); m = ((s[..., 0] >= 5) & (s[..., 0] <= 24) & (s[..., 1] >= 30) & (s[..., 1] <= 140) & (s[..., 2] >= 170)).astype(np.uint8)
    n, _l, st, _c = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))); out = []
    for x, y, a, b, area in st[1:n]:
        if b >= .06 * h and a >= .06 * h and .4 < a / b < 2.2 and area > .45 * a * b: out.append([float(v) for v in ((x - .08 * a) / w, (y - .12 * b) / h, (x + 1.08 * a) / w, (y + 1.08 * b) / h)])
    return out


LOW, LOW_SIZES = .64, (.22, .18, .15, .12)      # where not every face is known: small, in the picture's lower third
def find(frames, text, faces=(), font=None, width=text_width, low=False):
    """(four corners, does it stand in an empty place) for a word over these pictures, all of one view. faces = [[x, y]] or [[x, y, radius]] as the look named them, or whole boxes [x0, y0, x1, y1]. low = somebody's face is not known: the lower third alone."""
    h, w = frames[0].shape[:2]; a = w / h; top, foot, lows = (UP_TOP, UP_FOOT, UP_FOOT - LOW_SIZES[0]) if h > w else (TOP, FOOT, LOW); busy = np.max([_busy(f) for f in frames], axis=0); keep = [b for f in frames for b in heads(f)]
    for f in faces or ():
        f = [float(v) for v in f]
        if len(f) >= 4: keep.append(f[:4])
        else: r = max(FACE_R, f[2] if len(f) > 2 else 0); keep.append([f[0] - r / a, f[1] - r, f[0] + r / a, f[1] + r])
    I = cv2.integral(busy.astype(np.float64)); gw, gh = GRID; best = None
    for high in LOW_SIZES if low else (*SIZES, *SMALL):
        if not low and high in SMALL and best is not None and best[2] <= 0: break
        wide = width(text, high, font, a) + .012
        if wide > 1 - 2 * EDGE_X: continue
        for y0 in np.arange(lows if low else top, foot - high + 1e-6, .02):
            for x0 in np.linspace(EDGE_X, 1 - EDGE_X - wide, max(2, int((1 - 2 * EDGE_X - wide) / .02) + 1)):
                x1, y1 = x0 + wide, y0 + high; over = sum(max(0.0, min(x1, q[2] + GAP) - max(x0, q[0] - GAP)) * max(0.0, min(y1, q[3] + GAP) - max(y0, q[1] - GAP)) for q in keep)
                i0, i1, j0, j1 = int(x0 * gw), max(int(x0 * gw) + 1, int(np.ceil(x1 * gw))), int(y0 * gh), max(int(y0 * gh) + 1, int(np.ceil(y1 * gh))); mean = (I[j1, i1] - I[j0, i1] - I[j1, i0] + I[j0, i0]) / ((i1 - i0) * (j1 - j0))
                cost = float(mean) * (1 + 2.5 * high) + .06 * abs((x0 + x1) / 2 - .5) + .05 * y0; spot = (cost - LARGE * high + (3 + 40 * over if over > 0 else 0), float(mean), over, [[x0, y0], [x1, y0], [x1, y1], [x0, y1]])
                if best is None or spot[0] < best[0]: best = spot
    if best is None: high = SIZES[-1]; return [[.05, foot - high], [.95, foot - high], [.95, foot], [.05, foot]], False
    return [[round(float(v), 4) for v in p] for p in best[3]], bool(best[2] <= 0 and best[1] <= EMPTY)


COVER_LESS = (1.0, .8, .62)
def on_cover(im, words, size, most, right=False, faces=(), font_of=None, edge=12, pad=(50, 30)):
    """(x, y, font) for the words of a cover we letter ourselves on the picture im (PIL), off everybody's brows and eyes (1 Jan 2027): in its own upper corner, else in the other, else low on the left (the time stands low on the right), and only then smaller.
    faces = [x, y, r] as the look named them, r in parts of the height; our own people are also known by their colour. Nobody known = its corner, as before."""
    from PIL import ImageDraw
    from whatifs import drawn as DR, facewhole as FW, shortread as RD
    font_of = font_of or DR.font; d = ImageDraw.Draw(im); w, h = im.size; font = font_of(size); best = None
    while d.textlength(words, font=font) > most and font.size > 60: font = font_of(int(font.size * .9))
    try: E = [[(x - RD.EYE_X * r) * w, y * h - RD.EYE_UP * r * w, (x + RD.EYE_X * r) * w, y * h + RD.EYE_DOWN * r * w] for x, y, r in FW._both(FW.rounds(np.ascontiguousarray(np.asarray(im.convert("RGB"))[..., ::-1]), 175), faces, h / w)]
    except Exception: E = []
    for k in COVER_LESS:
        f = font if k == 1 else font_of(max(40, int(font.size * k))); long = d.textlength(words, font=f); tall = d.textbbox((0, 0), words, font=f)[3]
        for x, y, low in ((w - pad[0] - long if right else pad[0], pad[1], False), (pad[0] if right else w - pad[0] - long, pad[1], False), (pad[0], h - 40 - tall, True)):
            b = d.textbbox((x, y), words, font=f, stroke_width=edge); over = sum(max(0.0, min(b[2], q[2]) - max(b[0], q[0])) * max(0.0, min(b[3], q[3]) - max(b[1], q[1])) for q in E + ([[.86 * w, .86 * h, w, h]] if low else []))
            if not over: return x, y, f
            if best is None or over < best[0]: best = (over, (x, y, f))
    return best[1]


def ink(own, back):
    """Its own colour (b, g, r) where that reads against its black edge and is not what lies behind it; else white or gold, whichever is further from the picture. back = the pixels behind it."""
    from whatifs.paintmove import loud_ink
    lab = lambda x: cv2.cvtColor(np.float32(x).reshape(-1, 1, 3) / 255, cv2.COLOR_BGR2LAB).reshape(-1, 3); own = loud_ink(own, np.zeros((0, 3), np.uint8)); B = lab(back.reshape(-1, 3)[::max(1, back.size // 60000)]) if back.size else np.zeros((1, 3), np.float32)
    far = lambda c: float(np.percentile(np.linalg.norm(B - lab(c), axis=1), 25)); a, b = lab(own)[0], np.median(B, axis=0); turn = abs((np.degrees(np.arctan2(a[2], a[1]) - np.arctan2(b[2], b[1])) + 180) % 360 - 180)
    return own if far(own) >= OWN_LEAST and not (turn < HUE_LEAST and np.hypot(b[1], b[2]) > 12) else max(([255, 255, 255], [63, 210, 255]), key=far)
OWN_LEAST, HUE_LEAST = 45.0, 45.0      # so far (CIE Lab) from the quarter of the picture behind it that is nearest to it; and never of its hue (degrees): blue on a blue sky is weak however light it is


def settle(plan, draw):
    """Every loud word of a plan that may choose ("free") gets its place and colour from the plan's own pictures at its first, middle and last moment: the same on every machine, whichever part it draws. draw(n) = the plan's picture n."""
    words = [q for q in plan.get("letters") or [] if isinstance(q, dict) and q.get("free") and q.get("text")]
    if not words: return plan
    held = plan["letters"]; fps = plan.get("fps") or 30; at = (plan.get("span") or [0])[0]; last = max(0, int((at + float(plan.get("secs") or 0)) * fps) - 1)
    try:
        plan["letters"] = []
        got = [[np.clip(draw(min(last, max(0, int((at + t) * fps)))), 0, 255).astype(np.uint8).copy() for t in (q["t0"] + .02, (q["t0"] + q["t1"]) / 2, q["t1"] - .02)] for q in words]
    finally: plan["letters"] = held
    films = [l["film"] for l in plan.get("layers") or [] if isinstance(l, dict) and isinstance(l.get("film"), dict) and l["film"].get("own")]
    for q, F in zip(words, got):
        stood = [b for f in films for t, B in f.get("faces") or [] for b in B if q["t0"] - .3 <= t / max(.05, float(f.get("speed") or 1)) - float(f.get("skip") or 0) + float(f.get("t0") or 0) - at <= q["t1"] + .3]      # our own movement cuts within a scene: every place a head stands in while the word does
        q["quad"], _empty = find(F, q["text"], stood if films else q.get("faces") or (), low=q["free"] == "low"); h, w = F[0].shape[:2]; (x0, y0), (x1, y1) = q["quad"][0], q["quad"][2]
        q["fill"] = ink(q.get("ink") or [40, 40, 220], np.concatenate([f[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)].reshape(-1, 3) for f in F])); q.pop("free")
    return plan
