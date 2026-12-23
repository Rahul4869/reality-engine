"""The drawn moment of a form-D Short: one distance its sentence says, painted by code on the scene's own bought picture ("1 MILE"). Ships off (SHORT_INSERT_ON). See docs/CURRENT/SYSTEM.md."""
import base64, hashlib, json, os, re, threading

import cv2
import numpy as np

from whatifs.core import S, log, scrub

KINDS = {"D": ("measure",)}      # the kinds a form may use (the writing ruling of 22 Dec 2026: a distance alone)
FROM_S = 9.0                     # never before this second: the opening's seconds are moving clips
HOME = (0.35, 0.60)              # the share of the film it belongs in (the hits': 37.7 of 70 s, 39.3 of 73 s, 25.7 of 63 s)
LEAST_S, SCENE_LEAST_S = 1.2, 2.4      # the paint shows at least this long, after the plain picture; a shorter scene keeps its cut of today
PUNCHES, PUSH = (1.25, 1.4, 1.6), 1.04      # it opens this much closer, the first of them the film judge's ruler counts as a cut (MEASURED on our own storm picture, 23 Dec: 0.25, 0.31, 0.33; the bar is 0.30), and is pushed 4% closer still
GROW_S, LAND_S = 0.5, 0.12       # the line runs away from the camera in half a second, then the words land
CLEAR = 0.02                     # the share of the height between the captions and the painted words
WORDS_H, WORDS_LEAST_H, WORDS_LEAST_W = 0.085, 0.045, 0.28      # the painted words' height (a share of the frame's), the least of it, and the least of their width
SPAN = (0.044, 0.82)             # their width stands left of the player's buttons (shortab.BADGE_SPAN)
YELLOW = (20, 200, 255)          # BGR. Never white: the captions are found by their white fill (shortab.text_height)
GROUND_LEAST = 0.12              # the least share of the picture the ground covers (the design's pick; the corner proof sets it)
LOOK_S = 60                      # the most seconds the look may take (as the picture eye's)
NUMBER = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
HAS_NUMBER = re.compile(r"\d|\b(?:%s|half|quarter|fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million)\b" % "|".join(NUMBER))
UNIT = re.compile(r"\b(?:miles?|mi|kilomet(?:er|re)s?|km|met(?:er|re)s?|m|feet|foot|ft|yards?|yd|inch(?:es)?|centimet(?:er|re)s?|cm)\b")

WORDS = ('ONE DRAWN DISTANCE (only where it fits; most stories have none). When ONE sentence of the count says a distance that can be laid on open ground - a road, a floor, a field, water - '
         'add to that ONE scene the field "insert": {"kind": "measure", "words": "<the distance exactly as its sentence or label writes it, at most three words, with its number>"}. '
         'That scene stands in the middle of the film, is never the first, the last or a surprise scene, and its sentence is long enough to be looked at. Its picture shows NO person '
         '("figure": false) and open, empty ground running straight away from the camera. Never write a sentence only to have a distance.')
ASK = ('This picture shows open ground - a road, a floor, a field or water. A straight painted line will be laid on it, running away from the camera. Name the four corners of the largest flat, empty '
       'strip of that ground: near-left, near-right, far-right, far-left, each as [x, y] from 0 to 1000 (x from the left edge, y from the top edge). Nothing may stand on the strip.\n'
       'Return ONLY JSON: {"ground": [[x, y], [x, y], [x, y], [x, y]]} - or {"ground": "none"} when no such ground can be seen.')


def words(fmt):
    """What the writer is told, after the form's own brief: "" for a form without a drawn moment and with the cell off."""
    return WORDS if S("SHORT_INSERT_ON", bool) and KINDS.get(fmt) else ""

def _plain(t): return " ".join(NUMBER.get(w, w) for w in re.sub(r"[^a-z0-9.,]+", " ", str(t or "").lower()).replace(",", "").split()).strip(" .")

def asked(b, i, n, at, fmt):
    """({kind, words} | None, why not) of scene `i` of `n`, which starts at second `at`: nothing is painted that its own sentence or label does not say."""
    from whatifs import looks as LK
    x = b.get("insert") if isinstance(b, dict) else None
    if not isinstance(x, dict) or not S("SHORT_INSERT_ON", bool): return None, "not asked for"
    w = " ".join(str(x.get("words") or "").split()); low = w.lower()
    for bad, why in ((x.get("kind") not in KINDS.get(fmt, ()), "no such kind in this form"), (not 0 < i < n - 1, "the first or the last scene"), (float(at) < FROM_S, f"before second {FROM_S:g}"),
                     (bool(str(b.get("surprise") or "").strip()), "a surprise scene"), (LK.shows_figure(b), "its picture shows a person"), (not 0 < len(w.split()) <= 3, "not one to three words"),
                     (not HAS_NUMBER.search(low) or not UNIT.search(low), "no distance with a number"), (f" {_plain(w)} " not in f" {_plain(b.get('line'))} . {_plain(b.get('label'))} ", "its sentence does not say it")):
        if bad: return None, why
    return {"kind": x["kind"], "words": w.upper()}, ""

def pick(beats, rows, total, fmt):
    """(row, insert) - the ONE drawn moment of a Short: of the scenes that may have one and are long enough for both views, the one nearest to the film's home (35 to 60%). (None, None) = none."""
    best = None
    for r, (a, e, bi) in enumerate(rows):
        got, why = asked(beats[bi], bi, len(beats), a, fmt)
        if got and e - a < SCENE_LEAST_S - 1e-6: got, why = None, f"its scene is {e - a:.1f} s long"
        if not got:
            if why != "not asked for": log(f"the drawn moment of scene {bi + 1} is left out: {why}")
            continue
        d = max(0.0, HOME[0] * total - a, a - HOME[1] * total)
        if best is None or d < best[0]: best = (d, r, got)
    return (best[1], best[2]) if best else (None, None)

def cut_at(s, step):
    """Where a drawn scene is cut in two: the plain picture for one step of the film's pace, the paint for the rest."""
    a, e = float(s["start"]), float(s["end"]); return round(min(a + step, e - LEAST_S), 2)

def _on(pl): return [s for s in (pl or {}).get("shots") or [] if s.get("src") == "same" and (s.get("insert") or {}).get("on")]

def knocks(pl):
    """The seconds at which a line was really painted: the sound of the change lands there too."""
    return [float(s["start"]) for s in _on(pl)]

def quiet(groups, pl):
    """The caption groups [(start, end, words, word starts)] without the words that stand painted on the picture under them."""
    for s in _on(pl):
        x0, x1, say = float(s["start"]), float(s["end"]), _plain(s["insert"]["words"]).split(); at = [i for i, g in enumerate(groups) if g[0] < x1 - 0.05 and g[1] > x0 + 0.05]
        flat = [(i, k, _plain(w)) for i in at for k, w in enumerate(groups[i][2].split())]; gone = set()
        for j in range(len(flat) - len(say) + 1):
            if [f[2] for f in flat[j:j + len(say)]] == say: gone |= {f[:2] for f in flat[j:j + len(say)]}
        out = []
        for i, g in enumerate(groups):
            ws = g[2].split(); keep = [k for k in range(len(ws)) if (i, k) not in gone]
            if len(keep) == len(ws): out.append(g); continue
            if g[0] < x0 - 0.05: out.append((g[0], x0) + tuple(g[2:]))
            if keep: out.append((max(g[0], x0), g[1], " ".join(ws[k] for k in keep), tuple(g[3][k] for k in keep) if len(g[3]) == len(ws) else g[3]))
        groups = out
    return groups


# ------------------------------------------------------------------ the ground: one look, its answer kept beside the picture
def eye(img, ep):
    """ONE look at the picture: the four corners of its open ground (0 to 1000), or None - no ground, no answer in LOOK_S, or one that cannot be read. Never an error."""
    from whatifs.core import cost_mark, COST_MARK
    from whatifs import models as M
    got, mk = {}, getattr(COST_MARK, "name", "")
    try:
        with open(img, "rb") as f: raw = f.read()
        mime = "image/jpeg" if raw[:3] == b"\xff\xd8\xff" else "image/webp" if raw[8:12] == b"WEBP" else "image/png"
        def look():
            try:
                with cost_mark(mk): got["r"] = M.ask_vision("You read the geometry of one picture. Answer only what you see.", ASK, [(mime, base64.b64encode(raw).decode())], episode=ep)
            except Exception as e: got["e"] = e
        t = threading.Thread(target=look, name=f"ground-{ep}", daemon=True); t.start(); t.join(LOOK_S)
        if "e" in got: raise got["e"]
        q = got["r"].get("ground") if isinstance(got.get("r"), dict) else None
        return [[float(x), float(y)] for x, y in q] if isinstance(q, list) and len(q) == 4 else None
    except Exception as e: log(f"Short {ep}: the ground of a picture could not be read ({scrub(e)[:100]}) - it stays a plain view", "WARN", ep); return None

def ground(img, ep, look):
    """The corners of this very picture: the answer kept beside it (a film made again asks nothing twice), else one look where `look` allows it."""
    with open(img, "rb") as f: p = os.path.join(os.path.dirname(img), f"ground_{hashlib.sha1(f.read()).hexdigest()[:12]}.json")
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as f: return json.load(f)
    if not look: return None
    q = eye(img, ep)
    with open(p, "w", encoding="utf-8") as f: json.dump(q, f)
    return q

def quad_ok(q):
    """Can a line be laid on these corners: four points inside the picture, near edge below and longer than the far one, not crossed, GROUND_LEAST of the picture or more."""
    try: p = np.array(q, np.float64)
    except (TypeError, ValueError): return False
    if p.shape != (4, 2) or not np.isfinite(p).all() or p.min() < 0 or p.max() > 1000: return False
    e = np.roll(p, -1, 0) - p; n = np.roll(e, -1, 0); turn = e[:, 0] * n[:, 1] - e[:, 1] * n[:, 0]
    x, y = p[:, 0], p[:, 1]; area = abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))) / 2e6
    return bool((turn < 0).all() and min(y[0], y[1]) > max(y[2], y[3]) and np.hypot(*(p[1] - p[0])) > np.hypot(*(p[2] - p[3])) and area >= GROUND_LEAST)


# ------------------------------------------------------------------ the paint
def _lay(H_, size, wh, band, aspect):
    """Where the words lie: {v0, v1, du (on the ground), g (their place in the frame), c (in the picture), box}, the widest place clear of the captions; None = no place."""
    W, H = wh; bw, bh = size
    def at(u, v): p = cv2.perspectiveTransform(np.array([[[u, v]]], np.float64), H_)[0, 0]; return float(p[0]), float(p[1])
    vs = np.linspace(0.02, 0.98, 193); mid = np.array([at(0.5, v) for v in vs]); best = None
    for lo, hi in ((band[1] + CLEAR, 0.80), (0.35, band[0] - CLEAR)):      # under the captions (down to the player's buttons), or above them (under the scene's label)
        h = min(WORDS_H, hi - lo)
        while h >= WORDS_LEAST_H - 1e-9:
            for gy in np.linspace(lo + h / 2, hi - h / 2, 9 if hi - lo > h + 1e-6 else 1):
                for k in range(0, len(vs), 3):
                    cx, cy = mid[k]; gx = min(max(0.5 * (SPAN[0] + SPAN[1]), (cx - bw + PUSH * W) / (PUSH * W), (cx - bw + W) / W), cx / (PUSH * W), cx / W)
                    if not all(-0.5 <= cy - gy * z * H <= bh - z * H + 0.5 and -0.5 <= cx - gx * z * W <= bw - z * W + 0.5 for z in (1.0, PUSH)): continue
                    v0, v1 = (float(np.interp(-(cy + d * h * H / 2), -mid[:, 1], vs)) for d in (1, -1))
                    if v1 - v0 < 1e-3 or v0 <= vs[0] or v1 >= vs[-1]: continue
                    wide = at(1.0, vs[k])[0] - at(0.0, vs[k])[0]; room = 2 * W * min(gx - SPAN[0], SPAN[1] - gx); du = min(0.86, room / wide, 1.7 * aspect * h * H / wide) / 2
                    pts = np.array([at(0.5 + a * du, v) for a in (-1, 1) for v in (v0, v1)]); top, low = (pts[:, 1].min() - cy) / H + gy, (pts[:, 1].max() - cy) / H + gy
                    score = 2 * du * wide / W * min(1.0, h / WORDS_H)
                    if top < lo - 0.004 or low > hi + 1e-6 or 2 * du * wide / W < WORDS_LEAST_W: continue
                    if best is None or score > best[0] + 1e-9: best = (score, dict(v0=v0, v1=v1, du=du, g=(gx, gy), c=(float(cx), float(cy)), box=(top, low)))
            h -= 0.01
    return best[1] if best else None

def _letters(text):
    """The words as one mask, cut to their ink (the captions' own font; where it is not on the machine media.font's stand-in, noted as everywhere)."""
    from PIL import Image, ImageDraw
    from whatifs import media
    f = media.font(400); x0, y0, x1, y1 = f.getbbox(text); im = Image.new("L", (x1 - x0, y1 - y0)); ImageDraw.Draw(im).text((-x0, -y0), text, font=f, fill=255); return np.asarray(im)

def clip(img, out, s, quad, band, paint=True, punch=PUNCHES[0]):
    """The scene's picture, closer, with the distance painted on its ground: the line runs away from the camera, then the words land. `band` = where the captions stand (shares of the
    height). Returns the painted words' (top, low) in the frame, or None where anything is wrong: the caller then shows the plain view. Rs 0."""
    from whatifs import render as RN, specials as SP
    try:
        im = cv2.imread(img)
        if im is None or not quad_ok(quad): return None
        W, H = SP._vsize(); bw, bh = int(np.ceil(W * punch * PUSH)), int(np.ceil(H * punch * PUSH)); ih, iw = im.shape[:2]; f = max(bw / iw, bh / ih); off = np.array([(iw * f - bw) / 2, (ih * f - bh) / 2])
        base = cv2.warpAffine(im, np.array([[f, 0, -off[0]], [0, f, -off[1]]]), (bw, bh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        q = (np.array(quad, np.float64) / 1000 * (iw, ih) * f - off).astype(np.float32); M_ = cv2.getPerspectiveTransform(np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32), q)
        ink = _letters(s["insert"]["words"]); lay = _lay(M_, (bw, bh), (W, H), band, ink.shape[1] / ink.shape[0])
        if lay is None: return None
        TW, TL = 1000, 3000; tex = np.zeros((TL, TW, 3), np.uint8); row = lambda v: int(round((1 - v) * (TL - 1)))      # the ground from above: red = the line, green = the words, blue = how far away
        def v_at(y): p = cv2.perspectiveTransform(np.array([[[0.5, v]] for v in np.linspace(0, 1, 400)], np.float64), M_)[:, 0, 1]; return float(np.interp(-y, -p, np.linspace(0, 1, 400)))
        lift = lambda share: lay["c"][1] + (share - lay["g"][1]) * H; edges = [lift(x) for x in (band[0] - CLEAR, band[1] + CLEAR)]      # the captions' band on the picture: no paint under it either
        gap = (min(lay["v0"], *(v_at(y) for y in edges)) - 0.01, max(lay["v1"], *(v_at(y) for y in edges)) + 0.01); near, far = 0.03, 0.97
        for a, b in ((near, gap[0]), (gap[1], far)):
            if b - a > 0.02: cv2.rectangle(tex, (485, row(b)), (515, row(a)), (0, 0, 255), -1)
        for v, t in ((near, 0.012), (far, 0.03)):
            if not gap[0] < v < gap[1]: cv2.rectangle(tex, (360, row(min(1.0, v + t / 2))), (640, row(max(0.0, v - t / 2))), (0, 0, 255), -1)
        x0, x1, y0, y1 = int((0.5 - lay["du"]) * TW), int((0.5 + lay["du"]) * TW), row(lay["v1"]), row(lay["v0"]); tex[y0:y1, x0:x1, 1] = cv2.resize(ink, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
        tex[:, :, 0] = np.linspace(255, 0, TL)[:, None]; T = M_ @ np.array([[1 / TW, 0, 0], [0, -1 / TL, 1], [0, 0, 1]])
        m = cv2.warpPerspective(tex, T, (bw, bh), flags=cv2.INTER_LINEAR).astype(np.float32) / 255; away, word, line = m[..., 0], m[..., 1], m[..., 2]
        grey = cv2.GaussianBlur(cv2.cvtColor(base, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.0); on = away > 0; mean = float(grey[on].mean()) if on.any() else 128.0
        shade = np.clip(1.0 + 0.5 * (grey / max(1.0, mean) - 1.0), 0.72, 1.0)[..., None]; col = np.array(YELLOW, np.float32) * shade; raw = base.astype(np.float32)      # the ground's own grain stays in the paint
        def painted(run, land): a = 0.94 * np.clip(line * (away <= run) + word * land, 0, 1)[..., None]; return np.clip(raw * (1 - a) + col * a, 0, 255).astype(np.uint8)
        n = max(2, int(round((float(s["end"]) - float(s["start"])) * RN.fps())) + 1); full = painted(1.0, 1.0)
        def frames():
            for k in range(n):
                t = k / RN.fps(); src = base if not paint else full if t >= GROW_S + LAND_S else painted(float(RN._ease(min(1.0, t / GROW_S))), max(0.0, (t - GROW_S) / LAND_S))
                z = PUSH - (PUSH - 1) * k / (n - 1); yield cv2.warpAffine(src, np.array([[z, 0, lay["c"][0] - lay["g"][0] * W * z], [0, z, lay["c"][1] - lay["g"][1] * H * z]]), (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        RN._pipe(out, frames(), n, W, H, plain=True); return lay["box"]
    except Exception as e: log(f"the drawn moment was not painted ({scrub(e)[:120]}) - the plain view stands", "WARN"); return None
