"""Painted people who move. See docs/CURRENT/SYSTEM.md."""
# Painted people who move: guide pages in, painted drawings out, frames at 24 a second.
#
# Pure: numpy and opencv only, no network, no money, nothing written.
#
#   guide(action)                  -> path of the grey guide page
#   cells(page, action)            -> 8 dicts {rgba, ok, wrong, note, foot, index}
#   checks(page, action)           -> dict (figures, height, foot, colours, outline, good, usable)
#   play(place, cells, action, opts, seconds) -> generator of frames (same size as place, BGR)
#
# opts (all optional):
#   size    height of a standing grown-up: a fraction of the frame height (<= 5) or pixels.
#           Default 0.7 for full figures, 1.9 for half figures.
#   from    [x, y] where the feet stand at the start (fractions if both <= 1.5, else pixels)
#   to      [x, y] where he arrives (only for actions that travel)
#   mirror  True: he looks and travels to the left
#   shadow  False for none, or a strength (1.0 = normal)
#   light   [b, g, r] colour of the light of the place, or a brightness factor
#   behind  True: something in front hides a half figure's lower edge, so "from" may lie inside
#           the frame (a table, a counter). Without it a half figure always stands below the edge.
#   lead    seconds the first drawing stands before the action begins
#   fps     pictures a second (24; with 30 the entry's "hold30" is used as written)
#   camera  False: no easing in, no jolt (the caller moves its own camera)
#   smear   False: no stretched in-between picture
#   horizon height of the horizon (part of the frame's height) for actions that come towards us
#
# actions.json: hold = pictures at 24 a second, hold30 at 30; windup/hit = drawing numbers from 0 (-1 in
# loops); depth = body heights come nearer since the drawing before; rounds_most = rounds of a loop in one shot.
# camera(action, line, fps) and smear(before, after) are there for a caller with its own playing.
import json
import os

import cv2 as cv
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ACTIONS = os.path.join(HERE, "actions")
FPS = 24
LINE = 473
CELL = 512
MIN_GOOD = 5
_LIB = {}


def library():
    if not _LIB:
        with open(os.path.join(ACTIONS, "actions.json"), encoding="ascii") as f:
            _LIB.update(json.load(f))
    return _LIB


def entry(action):
    return library()[action]


def guide(action):
    entry(action)
    return os.path.join(ACTIONS, action + ".png")


def _read(page):
    if not isinstance(page, np.ndarray):
        data = np.fromfile(os.fspath(page), np.uint8)
        page = cv.imdecode(data, cv.IMREAD_UNCHANGED)
        if page is None:
            raise ValueError("not a picture")
    if page.ndim == 2:
        page = cv.cvtColor(page, cv.COLOR_GRAY2BGR)
    if page.shape[2] == 4:
        a = page[:, :, 3:].astype(np.float32) / 255
        page = (page[:, :, :3] * a + 255 * (1 - a) + 0.5).astype(np.uint8)
    return page


def _matte(page, grid):
    """-> (alpha 0..255, ink colours, foreground mask) of a page on a white ground."""
    cols, rows = grid
    cw, ch = CELL, CELL
    h, w = rows * ch, cols * cw
    if page.shape[:2] != (h, w):
        inter = cv.INTER_AREA if page.shape[1] > w else cv.INTER_CUBIC
        page = cv.resize(page, (w, h), interpolation=inter)
    edge = np.concatenate([page[:6].reshape(-1, 3), page[-6:].reshape(-1, 3), page[:, :6].reshape(-1, 3), page[:, -6:].reshape(-1, 3)])
    ground = np.maximum(np.percentile(edge, 70, axis=0), 225).astype(np.float32)
    dark = np.clip(ground - page, 0, 255).max(2).astype(np.uint8)
    hard = (dark > 16).astype(np.uint8)
    # cell lines and ground lines the painter may have copied: long, thin, on the known places
    zone_y = np.zeros((h, w), np.uint8)
    zone_x = np.zeros((h, w), np.uint8)
    for r in range(rows + 1):
        zone_y[max(0, r * ch - 9):r * ch + 9] = 1
        if r < rows:
            zone_y[r * ch + LINE - 6:r * ch + LINE + 9] = 1
    for c in range(cols + 1):
        zone_x[:, max(0, c * cw - 9):c * cw + 9] = 1
    flat = cv.morphologyEx(hard, cv.MORPH_OPEN, np.ones((1, 90), np.uint8))
    flat &= 1 - cv.morphologyEx(hard, cv.MORPH_OPEN, np.ones((9, 1), np.uint8))
    up = cv.morphologyEx(hard, cv.MORPH_OPEN, np.ones((90, 1), np.uint8))
    up &= 1 - cv.morphologyEx(hard, cv.MORPH_OPEN, np.ones((1, 9), np.uint8))
    lines = (flat & zone_y) | (up & zone_x)
    dark[cv.dilate(lines, np.ones((3, 3), np.uint8)) > 0] = 0
    near = np.pad((dark <= 16).astype(np.uint8), 1, constant_values=1)
    n, lab, stats, _ = cv.connectedComponentsWithStats(near, connectivity=4)
    total = np.bincount(lab.ravel(), weights=np.pad(dark, 1).ravel().astype(float), minlength=n)
    # background: the white that reaches the page's edge, and clean white gaps inside a figure
    back = (total / np.maximum(stats[:, 4], 1) < 7) & (stats[:, 4] > 60)
    back[lab[0, 0]] = True
    back[0] = False
    fg = (~back[lab][1:-1, 1:-1]).astype(np.uint8)
    inner = cv.erode(fg, np.ones((3, 3), np.uint8))
    alpha = np.clip((dark.astype(np.float32) - 6) / 110, 0, 1) * fg
    alpha[inner > 0] = 1
    a = alpha[:, :, None]
    ink = np.clip((page.astype(np.float32) - ground * (1 - a)) / np.maximum(a, 0.05), 0, 255)
    return (alpha * 255 + 0.5).astype(np.uint8), ink.astype(np.uint8), fg


def _figure(alpha):
    """Keep the figure of one cell: drop specks and far stray marks."""
    m = (alpha > 90).astype(np.uint8)
    n, lab, st, _ = cv.connectedComponentsWithStats(m)
    if n < 2:
        return np.zeros_like(m)
    big = 1 + int(np.argmax(st[1:, 4]))
    x0, y0, bw, bh = st[big, :4]
    keep = [big]
    for i in range(1, n):
        x, y, w, h, area = st[i]
        gap = max(x - (x0 + bw), x0 - (x + w), y - (y0 + bh), y0 - (y + h), 0)
        if i != big and area >= 50 and (gap < 40 or area > 0.05 * st[big, 4]):
            keep.append(i)
    return np.isin(lab, keep).astype(np.uint8)


def _box(m):
    x, y, w, h = cv.boundingRect(m)
    return (x, y, x + w, y + h) if w else None


def _colours(bgr, m):
    inner = cv.erode(m, np.ones((5, 5), np.uint8)) > 0
    if inner.sum() < 300:
        inner = m > 0
    lab = cv.cvtColor(bgr, cv.COLOR_BGR2LAB)[inner]
    # ink lines say nothing about the coat
    lab = lab[lab[:, 0] > 45]
    hist, _ = np.histogramdd(lab, bins=(4, 10, 10), range=((0, 256), (88, 188), (88, 188)))
    hist = hist.astype(np.float32)
    # soften bin edges in the two colour directions
    for ax in (1, 2):
        hist = 0.6 * hist + 0.2 * (np.roll(hist, 1, ax) + np.roll(hist, -1, ax))
    return hist.sum(0).ravel() / max(1.0, float(hist.sum()))


def _cut_cells(page, grid):
    alpha, ink, _ = _matte(page, grid)
    out = []
    for i in range(grid[0] * grid[1]):
        y, x = i // grid[0] * CELL, i % grid[0] * CELL
        al = alpha[y:y + CELL, x:x + CELL]
        m = _figure(al)
        al = np.where(cv.dilate(m, np.ones((3, 3), np.uint8)) > 0, al, 0).astype(np.uint8)
        out.append((np.dstack([ink[y:y + CELL, x:x + CELL], al]), m))
    return out


def _foot(m):
    b = _box(m)
    if not b or b[3] < LINE - 7:
        return None
    xs = np.where(m[b[3] - 6:b[3]].any(0))[0]
    runs = np.split(xs, np.where(np.diff(xs) > 3)[0] + 1)
    return [int(max(runs, key=len).mean()), b[3]]


def cells(page, action, guide_page=None):
    e = entry(action)
    grid = e.get("grid", [4, 2])
    half = e["crop"] == "half"
    painted = _cut_cells(_read(page), grid)
    grey = _cut_cells(_read(guide_page if guide_page is not None else guide(action)), grid)
    n = len(painted)
    pb = [_box(m) for _, m in painted]
    gb = [_box(m) for _, m in grey]
    here = [pb[i] is not None and gb[i] is not None and painted[i][1].sum() >= 0.4 * grey[i][1].sum() for i in range(n)]
    ratios = [(gb[i][3] - gb[i][1]) / (pb[i][3] - pb[i][1]) for i in range(n) if here[i] and gb[i][3] - gb[i][1] > 180]
    if not ratios:
        ratios = [(gb[i][2] - gb[i][0]) / (pb[i][2] - pb[i][0]) for i in range(n) if here[i]]
    scale = float(np.clip(np.median(ratios), 0.75, 1.3)) if ratios else 1.0
    drop = [pb[i][3] - gb[i][3] for i in range(n) if here[i]]
    usual = float(np.median(drop)) if drop else 0.0
    hists = {i: _colours(painted[i][0][:, :, :3], painted[i][1]) for i in range(n) if here[i]}
    ref = np.median(np.stack(list(hists.values())), axis=0) if hists else None
    if ref is not None:
        ref = ref / max(1e-6, float(ref.sum()))
    res = []
    for i in range(n):
        rgba, m = painted[i]
        d = {"index": i, "rgba": None, "ok": False, "wrong": [], "note": [], "foot": None}
        res.append(d)
        if not here[i]:
            d["wrong"].append("missing")
            continue
        x0, y0, x1, y1 = pb[i]
        gx0, gy0, gx1, gy1 = gb[i]
        gh = gy1 - gy0
        if abs((y1 - y0) * scale - gh) > max(0.12 * gh, 18):
            d["wrong"].append("height")
        off = y1 - gy1 - usual
        if off < -14:
            d["wrong"].append("floating")
        elif off > 14:
            d["wrong"].append("below the line")
        if (x0 <= 1 and gx0 > 4) or (x1 >= CELL - 1 and gx1 < CELL - 4) or (y0 <= 1 and gy0 > 4):
            d["note"].append("cut off by the cell edge")
        # onto the guide: one scale for the whole page, feet on the guide's line, best overlap sideways
        cx = (x0 + x1) / 2
        dy = gy1 - scale * y1
        mat = np.float32([[scale, 0, (gx0 + gx1) / 2 - scale * cx], [0, scale, dy]])
        pm = cv.warpAffine(m, mat, (CELL, CELL), flags=cv.INTER_NEAREST)
        gm = grey[i][1]
        reach = 48
        score = cv.matchTemplate(np.pad(pm, ((0, 0), (reach, reach))).astype(np.float32), gm.astype(np.float32), cv.TM_CCORR)[0]
        best = np.where(score >= score.max() - 0.5)[0]
        shift = reach - int(best[np.argmin(np.abs(best - reach))])
        mat[0, 2] += shift
        pre = rgba.astype(np.float32)
        pre[:, :, :3] *= pre[:, :, 3:] / 255
        pre = cv.warpAffine(pre, mat, (CELL, CELL), flags=cv.INTER_LINEAR)
        al = pre[:, :, 3:]
        pre[:, :, :3] = np.clip(pre[:, :, :3] * 255 / np.maximum(al, 1), 0, 255)
        d["rgba"] = (pre + 0.5).astype(np.uint8)
        am = (d["rgba"][:, :, 3] > 90).astype(np.uint8)
        covered = (gm & cv.dilate(am, np.ones((11, 11), np.uint8))).sum() / max(1, gm.sum())
        outside = (am & (1 - cv.dilate(gm, np.ones((45, 45), np.uint8)))).sum() / max(1, am.sum())
        if covered < 0.72 or outside > 0.4:
            d["wrong"].append("outline not over the guide")
        if len(hists) > 2 and float(np.minimum(hists[i], ref).sum()) < 0.70:
            d["wrong"].append("other colours")
        d["foot"] = None if half else _foot(am)
        d["ok"] = not d["wrong"]
    return res


def checks(page, action, guide_page=None):
    got = cells(page, action, guide_page)
    wrong = [d["wrong"] for d in got]
    has = lambda *w: any(x in ws for ws in wrong for x in w)
    good = sum(d["ok"] for d in got)
    return {
        "ok": good == len(got),
        "figures": sum("missing" not in w for w in wrong),
        "height": not has("height"),
        "foot": not has("floating", "below the line"),
        "colours": not has("other colours"),
        "outline": not has("outline not over the guide"),
        "good": good,
        "drop": [d["index"] for d in got if not d["ok"]],
        "wrong": wrong,
        "note": [d["note"] for d in got],
        "usable": good >= MIN_GOOD,
    }


def _holds(e, fps):
    if fps == 30 and e.get("hold30"):
        return list(e["hold30"])
    return [max(1.0, h * fps / 24) for h in e["hold"]]


def _timeline(e, good, frames, lead, speed, fps=FPS, way="travel"):
    """-> list of (drawing, body heights moved so far along `way`), one per picture."""
    n = len(e["hold"])
    loop = e["loop"]
    base = _holds(e, fps)
    hold = {i: float(base[i]) for i in good}
    # a dropped drawing: its neighbour before stands longer, the order never changes
    for i in range(n):
        if i in hold:
            continue
        before = [j for j in good if j < i]
        j = before[-1] if before else (good[-1] if loop else good[0])
        hold[j] += base[i]
    # its way is walked by the next drawing that is there
    travel, carry = {}, 0.0
    for i in range(n):
        carry += (e.get(way) or [0] * n)[i]
        if i in hold:
            travel[i], carry = carry, 0.0
    if loop:
        travel[good[0]] += carry
    else:
        travel[good[-1]] += carry
    hold = {i: max(1, int(round(h / speed))) for i, h in hold.items()}
    out = []
    pos = 0.0
    if lead > 0:
        out += [(good[0], 0.0)] * min(frames, lead)
    if not loop:
        room = max(1, frames - len(out))
        total = sum(hold.values())
        if total > room:
            hold = {i: max(1, int(h * room / total)) for i, h in hold.items()}
        for k, i in enumerate(good):
            pos += travel[i] if k else 0.0
            out += [(i, pos)] * hold[i]
        out += [(good[-1], pos)] * max(0, frames - len(out))
        return out[:frames]
    rounds = 0
    while len(out) < frames:
        h = dict(hold)
        if rounds and len(good) > 1:
            # from the second round on one drawing stands a picture longer, another one shorter
            a = good[(3 * rounds) % len(good)]
            b = good[(3 * rounds + len(good) // 2) % len(good)]
            if a != b and h[b] > 1:
                h[a] += 1
                h[b] -= 1
        for k, i in enumerate(good):
            pos += travel[i] if (rounds or k) else 0.0
            out += [(i, pos)] * h[i]
        rounds += 1
    return out[:frames]


def _point(p, w, h):
    x, y = float(p[0]), float(p[1])
    if abs(x) <= 1.5 and abs(y) <= 1.5:
        x, y = x * w, y * h
    return x, y


def _shade(m):
    """A soft contact shadow under one drawing, in cell pixels (rows LINE-32 .. LINE+32)."""
    s = np.zeros((64, CELL), np.float32)
    b = _box(m)
    low = m[max(0, b[3] - 120):b[3]]
    xs = np.where(low.any(0))[0]
    lift = max(0, LINE - b[3])
    body = max(0.08, 0.34 - lift / 90)
    cv.ellipse(s, (int((xs[0] + xs[-1]) / 2), 32), (int((xs[-1] - xs[0]) * 0.55) + 14, 11), 0, 0, 360, body, -1, cv.LINE_AA)
    if lift < 8:
        xs = np.where(m[b[3] - 9:b[3]].any(0))[0]
        for r in np.split(xs, np.where(np.diff(xs) > 4)[0] + 1):
            cv.ellipse(s, (int(r.mean()), 31), (int(len(r) * 0.6) + 6, 5), 0, 0, 360, 0.55, -1, cv.LINE_AA)
    return cv.GaussianBlur(s, (25, 9), 0)


def _lay(frame, layer, mat, colour=None):
    """Warp a cell-sized layer (premultiplied BGRA, or a shadow mask) into the frame."""
    h, w = frame.shape[:2]
    lh, lw = layer.shape[:2]
    pts = np.float32([[0, 0], [lw, 0], [0, lh], [lw, lh]]) @ mat[:, :2].T + mat[:, 2]
    x0, y0 = np.maximum(np.floor(pts.min(0)).astype(int) - 2, 0)
    x1 = min(int(np.ceil(pts[:, 0].max())) + 2, w)
    y1 = min(int(np.ceil(pts[:, 1].max())) + 2, h)
    if x1 <= x0 or y1 <= y0:
        return
    m = mat.copy()
    m[:, 2] -= [x0, y0]
    got = cv.warpAffine(layer, m, (int(x1 - x0), int(y1 - y0)), flags=cv.INTER_LINEAR)
    tile = frame[y0:y1, x0:x1]
    if got.ndim == 2:
        a = got[:, :, None]
        tile[:] = (tile * (1 - a) + np.float32(colour) * a + 0.5).astype(np.uint8)
    else:
        a = got[:, :, 3:] / 255
        tile[:] = np.clip(tile * (1 - a) + got[:, :, :3] + 0.5, 0, 255).astype(np.uint8)


def camera(action, line, fps=FPS):
    """line = the drawing shown in each picture -> [(zoom, dx, dy)] for each picture; dx, dy are parts of the
    frame's width and height. It eases in on the wind-up, jolts three pictures at the hit, then only creeps."""
    e = entry(action)
    n = len(line)
    ease = lambda t: t * t * (3 - 2 * t)
    w, k = e.get("windup", -1), e.get("hit", -1)
    hit = next((j for j, i in enumerate(line) if i >= k), None) if k >= 0 else None
    if e["loop"] or hit is None:
        return [(1 + 0.08 * ease(j / max(1, n - 1)), 0.0, 0.0) for j in range(n)]
    wind = [j for j, i in enumerate(line[:hit]) if i == w] or list(range(max(0, hit - 6), hit))
    end = next((j for j, i in enumerate(line) if i == 7 and j > hit + 2), n)
    strong = float(e.get("jolt", 1.0))
    jolt = [(0.045, 0.007, -0.011), (0.022, -0.006, 0.007), (0.008, 0.002, -0.002)]
    out = []
    for j in range(n):
        z, dx, dy = 1.0, 0.0, 0.0
        if wind and j >= wind[0]:
            z = 1 + 0.08 * ease(min(1.0, (j - wind[0] + 1) / len(wind)))
        if 0 <= j - hit < 3:
            jz, jx, jy = jolt[j - hit]
            z, dx, dy = z + jz * strong, jx * strong, jy * strong
        if j > end:
            z = min(1.15, z + 0.025 * (j - end) / fps)
        out.append((z, dx, dy))
    return out


def smear(before, after):
    """The one in-between picture: `after` with a stretched copy of the arm or leg that moved most, laid
    back along its way (behind the body). None where nothing moved enough. No blur."""
    a, b = (before[:, :, 3] > 90).astype(np.uint8), (after[:, :, 3] > 90).astype(np.uint8)
    wide = np.ones((9, 9), np.uint8)
    spots = []
    for m in (a & (1 - cv.dilate(b, wide)), b & (1 - cv.dilate(a, wide))):
        n, lab, st, mid = cv.connectedComponentsWithStats(m)
        if n < 2:
            return None
        big = 1 + int(np.argmax(st[1:, 4]))
        if st[big, 4] < 250:
            return None
        spots.append(((lab == big).astype(np.uint8), mid[big]))
    way = spots[0][1] - spots[1][1]
    if not 16 <= float(np.hypot(*way)) <= 260:
        return None
    part = after.astype(np.float32)
    part[:, :, 3] *= cv.dilate(spots[1][0], np.ones((13, 13), np.uint8))
    part[:, :, :3] *= part[:, :, 3:] / 255
    lay = np.zeros_like(part)
    for t in np.linspace(0.8, 0.1, 12):
        got = cv.warpAffine(part, np.float32([[1, 0, way[0] * t], [0, 1, way[1] * t]]), (part.shape[1], part.shape[0]))
        got *= 0.9 - 0.5 * t
        lay = got + lay * (1 - got[:, :, 3:] / 255)
    top = after.astype(np.float32)
    top[:, :, :3] *= top[:, :, 3:] / 255
    lay = top + lay * (1 - top[:, :, 3:] / 255)
    lay[:, :, :3] = np.clip(lay[:, :, :3] * 255 / np.maximum(lay[:, :, 3:], 1), 0, 255)
    return (lay + 0.5).astype(np.uint8)


def play(place, cells, action, opts=None, seconds=None):
    e = entry(action)
    o = dict(opts or {})
    bg = _read(place)
    h, w = bg.shape[:2]
    half = e["crop"] == "half"
    good = [i for i, d in enumerate(cells) if d and d.get("ok") and d.get("rgba") is not None]
    fps = int(o.get("fps") or FPS)
    if seconds is None:
        seconds = sum(_holds(e, fps)) / fps
    frames = max(1, int(round(seconds * fps)))
    if not good:
        for _ in range(frames):
            yield bg.copy()
        return
    comes = sum(e.get("depth") or [0]) > 0          # coming at us: start small, he grows
    size = float(o.get("size") or (2.5 if half else 0.42 if comes else 0.75))
    if size <= 5:
        size *= h
    s = size / e["tall"]
    mx = -1 if o.get("mirror") else 1
    x, y = _point(o.get("from") or [0.5, 1.0 if half else 0.92], w, h)
    to = _point(o["to"], w, h) if o.get("to") else None
    lead = int(round(float(o.get("lead", 0)) * fps))
    total = sum(e["travel"])
    speed = 1.0
    if to and e["loop"] and abs(total) > 1e-6:
        # nearer to the way he has to go: step a little faster or slower, so the feet slide less
        natural = abs(total) * size * (frames - lead) / max(1, sum(_holds(e, fps)))
        speed = float(np.clip(np.hypot(to[0] - x, to[1] - y) / max(1.0, natural), 0.75, 1.35))
    line = _timeline(e, good, frames, lead, speed, fps)
    end = line[-1][1]
    near = [d for _, d in _timeline(e, good, frames, lead, speed, fps, "depth")]
    horizon = float(o.get("horizon", 0.55)) * h
    moves = camera(action, [i for i, _ in line], fps) if o.get("camera", True) else None
    # a half figure keeps its head inside the frame: the cut goes further below the edge instead
    top = min(_box((cells[i]["rgba"][:, :, 3] > 90).astype(np.uint8))[1] for i in good)
    low = max(h + 2.0, 0.04 * h + (LINE - top) * s) if half else 0.0
    size_to = float(o.get("size_to") or 0)
    if 0 < size_to <= 5:
        size_to *= h
    strength = o.get("shadow", True)
    strength = 0.0 if strength is False else float(strength)
    light = o.get("light")
    layers, shades = {}, {}
    last, pic = None, None
    shown, stretched = None, 0
    for j, (i, pos) in enumerate(line):
        px, py, ps = x, y, s
        stretch = None
        if shown is not None and i != shown and e.get("windup", -1) < i <= e.get("hit", -1) and stretched < 2 and o.get("smear", True):
            stretch = smear(cells[shown]["rgba"], cells[i]["rgba"])
        shown = i
        if to and abs(end) > 1e-6:
            t = pos / end
            px, py = x + (to[0] - x) * t, y + (to[1] - y) * t
            if size_to:
                ps = s * (1 + (size_to / size - 1) * t)
        else:
            px = x + mx * pos * size
        if near[j]:
            # he comes nearer: larger, and his feet go down the ground towards us
            f = 6.0 / max(2.5, 6.0 - near[j])
            ps, py = ps * f, horizon + (py - horizon) * f
        if half and not o.get("behind"):
            py = max(py, low)
        key = (i, round(px, 1), round(py, 1), round(ps, 4), stretch is not None)
        if key != last:
            if i not in layers or stretch is not None:
                pre = (cells[i]["rgba"] if stretch is None else stretch).astype(np.float32)
                if light is not None:
                    if np.isscalar(light):
                        mult = np.float32([light] * 3)
                    else:
                        mult = np.float32(light) / max(1.0, float(max(light)))
                        mult = 0.65 + 0.35 * mult
                    pre[:, :, :3] = np.clip(pre[:, :, :3] * mult, 0, 255)
                pre[:, :, :3] *= pre[:, :, 3:] / 255
                layers[i] = pre
                if not half and strength > 0:
                    shades[i] = _shade((cells[i]["rgba"][:, :, 3] > 90).astype(np.uint8))
            pic = bg.copy()
            if i in shades:
                ms = np.float32([[mx * ps, 0, px - mx * ps * CELL / 2], [0, ps, py - ps * 32]])
                _lay(pic, np.clip(shades[i] * strength, 0, 1), ms, (24, 18, 14))
            m = np.float32([[mx * ps, 0, px - mx * ps * CELL / 2], [0, ps, py - ps * LINE]])
            _lay(pic, layers[i], m)
            last = key
            if stretch is not None:
                stretched += 1
                del layers[i]
        if moves is None or moves[j] == (1.0, 0.0, 0.0):
            yield pic.copy()
            continue
        z, dx, dy = moves[j]
        cx = min(max(px, 0.0), w - 1.0)
        cy = min(max(py - (LINE - top) * ps * 0.6, 0.0), h - 1.0)
        mz = np.float32([[z, 0, (1 - z) * cx + dx * w], [0, z, (1 - z) * cy + dy * h]])
        yield cv.warpAffine(pic, mz, (w, h), flags=cv.INTER_LINEAR, borderMode=cv.BORDER_REPLICATE)
