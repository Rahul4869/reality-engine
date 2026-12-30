"""SEATING A BEING IN ITS PLACE: the place's light and rim on the figure, and a soft ground shadow or water entry with moving mirror and foam where it stands. See docs/CURRENT/SYSTEM.md."""
import math, re
import cv2, numpy as np

SKY_RE = re.compile(r"\b(sky|clouds?|space|stars?)\b", re.I)
WATER_RE = re.compile(r"\b(sea|ocean|waves?|water|river|lake|trough|surf)\b", re.I)


def on():
    """TRUE when PAINT_CONTACT_ON is enabled (default TRUE when Settings cannot be reached, e.g. on a worker)."""
    try:
        from whatifs.core import S
        return bool(S("PAINT_CONTACT_ON", bool))
    except Exception:
        return True


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _luma(bgr):
    """Rec.601 brightness in [0, 1] for float32 BGR in [0, 255]."""
    return (0.114 * bgr[..., 0] + 0.587 * bgr[..., 1] + 0.299 * bgr[..., 2]) / 255.0


def _cam_at_t(P, t, w, h):
    """Camera (z, at, sl) at time t, matching paintlive.draw."""
    T = P.get("span", [0, P.get("secs", 1.0)])
    u = (t - T[0]) / max(1e-6, T[1] - T[0])
    C = P.get("cam") or {}
    if isinstance(C.get("keys"), list) and C["keys"]:
        return 1.0, [0.5, 0.5], np.array([0.0, 0.0], float)
    e = 1.0 - (1.0 - u) ** 2 if C.get("ease") == "out" else float(_smooth(u)) if C.get("ease") == "io" else u
    zp = C.get("push", [1.03, 1.12])
    z = zp[0] + (zp[1] - zp[0]) * e
    sl = np.array(C.get("slide", [0, 0]), float) * e
    at = C.get("at", [0.5, 0.5])
    return z, at, sl


def _layer_pt_fn(L, P, t, w, h, k, at, o):
    """Return a function (px, py) -> (dx, dy) mapping layer pixels to frame pixels, plus the active sub-Layer."""
    if hasattr(L, "now"):
        s = L.now(t, P.get("fps", 60))
        M = s.M; fx, fy = float(s.foot[0]), float(s.foot[1])
        ax, ay = at[0] * w, at[1] * h
        bx = ax + o[0] + k * (float(s.pos[0]) - ax)
        by = ay + o[1] + k * (float(s.pos[1]) - ay)
        m00, m01, m10, m11 = float(M[0, 0]) * k, float(M[0, 1]) * k, float(M[1, 0]) * k, float(M[1, 1]) * k
        def fn(px, py):
            ux, uy = px - fx, py - fy
            return bx + m00 * ux + m01 * uy, by + m10 * ux + m11 * uy
        return fn, s.layer, s
    if "path" in L.L:
        from whatifs import paintlive as PL
        q = np.r_[PL.keyed(L.L["path"], t), 0, 0][:4]
        f = float(q[2]) * h / max(1, L.h)
        ang = math.radians(float(q[3]))
        co, si = math.cos(ang) * f * k, math.sin(ang) * f * k
        pin = L.L.get("pin", [0.5, 0.5])
        px0, py0 = float(pin[0]) * L.w, float(pin[1]) * L.h
        bx = at[0] * w + o[0] + k * (float(q[0]) - at[0]) * w
        by = at[1] * h + o[1] + k * (float(q[1]) - at[1]) * h
        def fn(px, py):
            ux, uy = px - px0, py - py0
            return bx + co * ux - si * uy, by + si * ux + co * uy
        return fn, L, None
    W, H = L.w, L.h
    f = max(w / max(1, W), h / max(1, H)) * k
    cx, cy = at[0] * W, at[1] * H
    sh = L.L.get("shift", [0, 0])
    ox, oy = o[0] + sh[0] * w, o[1] + sh[1] * w
    bx, by = at[0] * w + ox, at[1] * h + oy
    def fn(px, py):
        return bx + (px - cx) * f, by + (py - cy) * f
    return fn, L, None


def _bob(L, s, k):
    """A runner's bob lifts the body, never the ground under it: how many frame pixels it has moved the feet."""
    meta = getattr(L, "stride", None)
    bob = meta.get("bob") if isinstance(meta, dict) else None
    return float(bob[s.pose]) * L.h * k if bob and s is not None and s.pose < len(bob) else 0.0


def _box_in_frame(L, P, t, w, h, level=False):
    """Return (x0, y0, x1, y1) of L's visible alpha box in frame pixels at time t, or None."""
    z, at, sl = _cam_at_t(P, t, w, h)
    near = L.L.get("near", 0)
    k = (1.0 + (z - 1.0) * (0.45 + near)) * L.L.get("size", 1.0)
    fn, sub, s = _layer_pt_fn(L, P, t, w, h, k, at, sl * (near - 0.3) * w)
    if sub.abox is None:
        return None
    y0, y1 = sub.abox[0].start, sub.abox[0].stop - 1
    x0, x1 = sub.abox[1].start, sub.abox[1].stop - 1
    pts = [fn(x, y) for x in (x0, x1) for y in (y0, y1)]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    lift = _bob(L, s, k) if level else 0.0
    return min(xs), min(ys) - lift, max(xs), max(ys) - lift


def _sample_place(layers, P, w, h, t=None):
    """Small (quarter-size) rendering of the place layer at second t (t0 if none) for fast light & water colour sampling; the camera stays where it stood at t0."""
    if not layers:
        return None, 1.0
    L0 = layers[0]
    q = 4
    sw, sh = max(32, w // q), max(32, h // q)
    t0 = float(P.get("span", [0, 0])[0])
    try:
        if isinstance(L0, dict) and "piece" in L0:
            from whatifs.skyfx import PIECES
            from whatifs.paintlive import valued
            im = PIECES[L0["piece"]](np.zeros((sh, sw, 3), np.float32), valued(L0, t0 if t is None else t), t0 if t is None else t).astype(np.float32)
            return im, sw / float(w)
        if hasattr(L0, "from_l") and t is not None:      # a place that turns into another: both, by how far it has turned
            p = float(_smooth((t - L0.at) / L0.secs))
            one, scale = _sample_place([L0.from_l], P, w, h)
            two, _s = _sample_place([L0.to_l], P, w, h)
            return (one, scale) if one is None or two is None else (one * (1.0 - p) + two * p, scale)
        src = L0.from_l if hasattr(L0, "from_l") else L0
        if not hasattr(src, "rgb"):
            return None, 1.0
        z, at, sl = _cam_at_t(P, t0, sw, sh)
        near = src.L.get("near", 0)
        k = (1.0 + (z - 1.0) * (0.45 + near)) * src.L.get("size", 1.0)
        W, H = src.w, src.h
        f = max(sw / max(1, W), sh / max(1, H)) * k
        cx, cy = at[0] * W, at[1] * H
        o = sl * (near - 0.3) * sw + np.array(src.L.get("shift", [0, 0])) * sw
        M = np.float32([[1.0 / f, 0.0, cx - (at[0] * sw + o[0]) / f],
                        [0.0, 1.0 / f, cy - (at[1] * sh + o[1]) / f]])
        im = cv2.warpAffine(src.rgb, M, (sw, sh), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
        return im.astype(np.float32), sw / float(w)
    except Exception:
        return None, 1.0


def _is_being(L, j):
    """True for figure, poses, stride and face layers; False for places, pieces, forces, things that shine, words."""
    if j == 0 or isinstance(L, dict):
        return False
    if hasattr(L, "from_l") or hasattr(L, "raw"):  # Change or Force
        return False
    ld = getattr(L, "L", None)
    if not isinstance(ld, dict):
        return False
    if ld.get("seat") in ("off", False):
        return False
    if ld.get("ember") or ld.get("gold") or ld.get("shine"):
        return False
    if hasattr(L, "now"):  # Acts (poses / stride)
        return True
    if getattr(L, "aone", True):  # opaque background layer
        return False
    return hasattr(L, "rgb") and hasattr(L, "a")


def _onto(F, P, t, w, h):
    """The affine of layer F's own pixels into the frame at second t, and the picture it shows then."""
    z, at, sl = _cam_at_t(P, t, w, h)
    near = F.L.get("near", 0)
    fn, sub, _s = _layer_pt_fn(F, P, t, w, h, (1.0 + (z - 1.0) * (0.45 + near)) * F.L.get("size", 1.0), at, sl * (near - 0.3) * w)
    o, x, y = np.array(fn(0, 0), float), np.array(fn(1, 0), float), np.array(fn(0, 1), float)
    return np.column_stack([x - o, y - o, o]), sub


def _surface(layers, j, P, w, h, box):
    """D1: what lies under the being's feet: a thing, a hand or a face drawn before it that holds the feet point and is wider than half the picture."""
    if box is None:
        return None
    t0 = float(P.get("span", [0, 0])[0])
    tall = box[3] - box[1]
    feet = [np.array([0.5 * (box[0] + box[2]), box[3] + d * tall]) for d in (-0.02, 0.03)]      # at the sole and just under it: a figure stands on a surface's upper edge
    for i in range(j - 1, 0, -1):
        F = layers[i]
        if isinstance(F, dict) or hasattr(F, "from_l") or hasattr(F, "raw") or not isinstance(getattr(F, "L", None), dict):
            continue
        if not hasattr(F, "now") and getattr(F, "aone", True):      # a painting that fills its field is a place, not a thing
            continue
        try:
            b = _box_in_frame(F, P, t0, w, h)
            if b is None or b[2] - b[0] <= 0.5 * w:
                continue
            M, sub = _onto(F, P, t0, w, h)
            for foot in feet:
                x, y = np.linalg.solve(M[:, :2], foot - M[:, 2])
                if 0 <= x < sub.w and 0 <= y < sub.h and sub.a[int(y), int(x)] > 0.5:
                    return i
        except Exception:
            continue
    return None


def _with_surface(im, scale, F, P, w, h):
    """The small place picture with the surface laid on it: the light on the figure is the light of what it stands on."""
    if im is None:
        return im
    M, sub = _onto(F, P, float(P.get("span", [0, 0])[0]), w, h)
    size = (im.shape[1], im.shape[0])
    a = cv2.warpAffine(sub.a, np.float32(M * scale), size, flags=cv2.INTER_LINEAR)[..., None]
    rgb = cv2.warpAffine(sub.rgb, np.float32(M * scale), size, flags=cv2.INTER_LINEAR)
    return im * (1.0 - a) + rgb * a


def _measure_light(place_im, scale, box, sub, w, h):
    """Measure place light around box (half as wide again on both sides) and left/right strips."""
    if place_im is None or box is None or sub.abox is None:
        return None
    mask = sub.a > 0.5
    if not np.any(mask):
        return None
    being_lum = float(_luma(sub.rgb[mask]).mean())
    if not math.isfinite(being_lum) or being_lum <= 1e-5:
        being_lum = 1e-4

    sh, sw = place_im.shape[:2]
    x0, y0, x1, y1 = box
    bw = max(4.0, x1 - x0)
    # Expanded box: half as wide again on both sides
    ex0 = max(0, int(math.floor((x0 - 0.5 * bw) * scale)))
    ex1 = min(sw, int(math.ceil((x1 + 0.5 * bw) * scale)))
    ey0 = max(0, int(math.floor(y0 * scale)))
    ey1 = min(sh, int(math.ceil(y1 * scale)))
    if ex1 <= ex0 or ey1 <= ey0:
        return None
    patch = place_im[ey0:ey1, ex0:ex1]
    if patch.size == 0:
        return None
    place_bgr = patch.reshape(-1, 3).mean(axis=0).astype(np.float32)
    place_lum = max(1e-4, float(_luma(place_bgr)))

    gain = float(np.clip((place_lum / being_lum) ** 0.35, 0.74, 1.10))

    # Left and right strips beside the being
    bx0 = max(0, min(sw, int(math.floor(x0 * scale))))
    bx1 = max(0, min(sw, int(math.ceil(x1 * scale))))
    l_patch = place_im[ey0:ey1, ex0:bx0] if bx0 > ex0 else place_im[ey0:ey1, ex0:max(ex0 + 1, (ex0 + ex1) // 2)]
    r_patch = place_im[ey0:ey1, bx1:ex1] if ex1 > bx1 else place_im[ey0:ey1, min(ex1 - 1, (ex0 + ex1) // 2):ex1]
    col_l = l_patch.reshape(-1, 3).mean(axis=0).astype(np.float32)
    col_r = r_patch.reshape(-1, 3).mean(axis=0).astype(np.float32)
    lum_l = max(1e-4, float(_luma(col_l)))
    lum_r = max(1e-4, float(_luma(col_r)))
    diff = abs(lum_l - lum_r) / max(lum_l, lum_r, 1e-4)
    if diff < 0.06:
        bright_side, rim_col, rim_strength = None, place_bgr, 0.0
    else:
        bright_side = "left" if lum_l > lum_r else "right"
        rim_col = col_l if bright_side == "left" else col_r
        rim_strength = float(min(0.55, (diff - 0.06) / 0.36 * 0.50))

    return {
        "place_bgr": place_bgr,
        "place_lum": place_lum,
        "being_lum": being_lum,
        "gain": gain,
        "bright_side": bright_side,
        "rim_col": rim_col,
        "rim_strength": rim_strength,
        "diff": diff,
    }


def _apply_light(sub, info):
    """Apply measured light (gain, 16% equal-brightness colour shift, and directional inner rim) once to sub.rgb."""
    if sub.abox is None or info is None:
        return
    rgb = sub.rgb
    a = sub.a
    Y = _luma(rgb)

    # Protect ink lines (Y < 0.12) and glowing parts (Y > 0.93)
    w_ink = _smooth((Y - 0.12) / 0.08)
    w_glow = 1.0 - _smooth((Y - 0.85) / 0.08)
    w_mid = (w_ink * w_glow)[..., None]

    gain = info["gain"]
    col_g = np.clip(rgb * gain, 0.0, 255.0)
    # Place colour of equal brightness to each pixel
    place_chroma = info["place_bgr"] / max(info["place_lum"] * 255.0, 1e-4)
    Y_g = np.clip(Y * gain * 255.0, 0.0, 255.0)[..., None]
    target_px = np.clip(place_chroma[None, None, :] * Y_g, 0.0, 255.0)
    col_shifted = col_g * 0.84 + target_px * 0.16
    out = rgb * (1.0 - w_mid) + col_shifted * w_mid

    # Directional rim of light: 1.6% of height wide, soft inside, on the brighter side
    if info["bright_side"] and info["rim_strength"] > 1e-4:
        bh = max(1, sub.abox[0].stop - sub.abox[0].start)
        rw = max(2.0, 0.016 * bh)
        inside = (a > 0.5).astype(np.uint8)
        dist = cv2.distanceTransform(inside, cv2.DIST_L2, 5)
        band = (1.0 - _smooth(dist / rw)) * (a > 0.5)
        a_blur = cv2.GaussianBlur(a, (0, 0), max(1.0, rw * 0.6))
        gx = cv2.Sobel(a_blur, cv2.CV_32F, 1, 0, ksize=3)
        pos = np.maximum(gx, 0.0) if info["bright_side"] == "left" else np.maximum(-gx, 0.0)
        nz = pos[pos > 1e-4]
        if nz.size > 0:
            scale_g = max(float(np.percentile(nz, 85)), 1e-4)
            dir_m = _smooth(pos / scale_g)
            # Keep ink lines black; brighten only painted pixels inside the ink
            rim_m = (band * dir_m * w_ink * info["rim_strength"])[..., None]
            rim_col = np.clip(info["rim_col"] * 1.12 + 12.0, 0.0, 255.0)[None, None, :]
            rim_target = np.maximum(out, rim_col)
            out = out * (1.0 - rim_m) + rim_target * rim_m

    sub.rgb = np.ascontiguousarray(np.clip(out, 0.0, 255.0).astype(np.float32))
    sub._cache = None
    if getattr(sub, "lids", None):      # an eyelid takes its colour from the skin: from the lit skin now
        sub.lids = [sub.lid(e) for e in sub.L.get("lids", [])]
    sub._seat_light = info


def _foot_metrics(sub):
    """Measure foot span, lowest point and each sole in layer pixels: (foot_x0, foot_x1, foot_cx, foot_y, bh, [(x0, x1, y) a sole])."""
    if sub.abox is None:
        return None
    y0, y1 = sub.abox[0].start, sub.abox[0].stop - 1
    x0, x1 = sub.abox[1].start, sub.abox[1].stop - 1
    bh = max(1, y1 - y0 + 1)
    bw = max(1, x1 - x0 + 1)
    band_top = max(y0, int(y1 - 0.06 * bh))
    _ys, xs = np.nonzero(sub.a[band_top:y1 + 1, :] > 0.5)
    if xs.size == 0:
        return None
    fx0, fx1 = float(xs.min()), float(xs.max())
    fcx = 0.5 * (fx0 + fx1)
    span = max(fx1 - fx0, 0.14 * bh)
    span = min(span, 0.92 * bw)
    fx0, fx1 = fcx - 0.5 * span, fcx + 0.5 * span
    band = sub.a[max(y0, int(y1 - 0.045 * bh)):y1 + 1, :] > 0.5      # each foot stands on its own sole (the rear one a little higher); a hem above them is no sole
    cols = np.nonzero(band.any(axis=0))[0]
    low = max(y0, int(y1 - 0.045 * bh)) + band.shape[0] - 1 - np.argmax(band[::-1, cols], axis=0)
    soles = []
    for g in np.split(np.arange(cols.size), np.nonzero(np.diff(cols) > max(1.0, 0.012 * bh))[0] + 1):
        if g.size and cols[g[-1]] - cols[g[0]] >= 0.03 * bh:
            soles.append((float(cols[g[0]]), float(cols[g[-1]]), float(np.percentile(low[g], 92))))
    return fx0, fx1, fcx, float(y1), float(bh), soles or [(fx0, fx1, float(y1))]


def _seat_kind(L, layers, P, w, h, on_thing=False):
    """Decide 'ground', 'water', or None for layer L based on explicit plan seat, place words, what lies under its feet, and motion/cut checks."""
    explicit = L.L.get("seat")
    if explicit in ("none", "off", False) or (explicit == "sky" and not on_thing):
        return None
    if on_thing:      # D1: what lies under the feet decides, never the place's name
        kind = "ground"
    elif explicit in ("ground", "water"):
        kind = explicit
    else:
        L0 = layers[0] if layers else None
        pic0 = ""
        if hasattr(L0, "L") and isinstance(L0.L, dict):
            pic0 = str(L0.L.get("pic") or "")
        elif hasattr(L0, "from_l"):
            pic0 = str(L0.from_l.L.get("pic") or "")
        pic0_w = pic0.replace("_", " ").replace("-", " ")
        sky = (isinstance(L0, dict) and L0.get("piece") in ("sky", "stars")) or SKY_RE.search(pic0_w)
        kind = None if sky else "water" if WATER_RE.search(pic0_w) else "ground"

    # A thing that flies or tumbles on its own path, and a painting that is cut off at the bottom in every frame, have no feet on anything
    T = P.get("span", [0.0, float(P.get("secs", 1.0))])
    t0, t1 = float(T[0]), float(T[1])
    if "path" in L.L:
        from whatifs import paintlive as PL
        keys = L.L.get("path") or []
        for pt in keys:
            if len(pt) >= 5 and abs(float(pt[4])) > 35.0:
                return None
        ys = [float(PL.keyed(keys, x)[1]) for x in np.linspace(t0, t1, 25)] if keys else []
        if ys and max(ys) - min(ys) > 0.04:
            return None

    ts = np.linspace(t0, t1, 7) if t1 > t0 else [t0]
    bots = []
    for ts_i in ts:
        b = _box_in_frame(L, P, float(ts_i), w, h, level=True)
        if b is None:
            continue
        bots.append(b[3])
    if not bots:
        return None
    if min(bots) >= 0.985 * h:
        return None
    return kind


def _screen_y(P, t, x, y, w, h):
    """Where a place of the drawing stands in the finished picture, as a share of its height (a keyed camera takes its window out of the drawing)."""
    C = P.get("cam") or {}
    if not (isinstance(C.get("keys"), list) and C["keys"]):
        return y / h
    from whatifs import paintlive as PL
    cx, cy, cz, roll = PL.cam_at(C, t - float(P.get("span", [0.0])[0]))
    cx, cy, cz = PL.cam_clamp(cx, cy, cz, roll, w, h)
    r = math.radians(roll)
    return (cz * (math.sin(r) * (x - cx * w) + math.cos(r) * (y - cy * h)) + h / 2) / h


def _footing(L, P, t, w, h, kind):
    """1 where the feet (in water: the water line) are in the picture and on the ground at second t, 0 where they are out of it or in the air."""
    b = _box_in_frame(L, P, t, w, h, level=True)
    if b is None:
        return 0.0
    line = b[3] - (0.12 * (b[3] - b[1]) if kind == "water" else 0.0)
    got = min(1.0, max(0.0, (1.0 - _screen_y(P, t, 0.5 * (b[0] + b[2]), line, w, h)) / 0.015))
    if hasattr(L, "P"):
        s = L.now(t, P.get("fps", 60))
        got *= float(1.0 - _smooth((s.lift / L.h - 0.005) / 0.015))      # a hop
        if any(q.get("air") and q["layer"] is s.layer for q in L.P):      # RULES 9: a pose painted in the air
            got = 0.0
        if getattr(L, "stride", None) is None:      # a pose set far above the lowest one is in the air; a runner going into the depth is not
            high = max(float(q["to"][1]) for q in L.P) - (float(s.pos[1]) + s.lift) / L.h
            got *= float(1.0 - _smooth((high - 0.10) / 0.04))
    return got


def _footing_track(L, P, w, h, kind):
    """(seconds, how much contact) over the shot, faded over a few frames; None where the contact is whole all the time."""
    T = P.get("span", [0.0, float(P.get("secs", 1.0))])
    ts = np.arange(float(T[0]) - 0.1, float(T[1]) + 0.1, 1.0 / 60)
    raw = np.array([_footing(L, P, float(x), w, h, kind) for x in ts])
    got = np.convolve(np.pad(raw, 3, mode="edge"), np.ones(7) / 7.0, "valid")
    return None if got.min() >= 0.999 else (ts, got)


def _looks(layers, P, w, h, box, sub, surface=None):
    """The place's light on the being at t0 and, where the place turns (a change, a piece), the light it turns to with how far it has turned by each second: [(light, water sample)], (seconds, share) or None."""
    on_it = (lambda im, sc: _with_surface(im, sc, layers[surface], P, w, h)) if surface is not None else (lambda im, sc: im)
    place_im, scale = _sample_place(layers, P, w, h)
    place_im = on_it(place_im, scale)
    info = _measure_light(place_im, scale, box, sub, w, h)
    if info is None:
        return [], None
    looks = [(info, place_im, scale)]
    L0 = layers[0]
    if not (hasattr(L0, "from_l") or (isinstance(L0, dict) and "piece" in L0)):
        return looks, None
    T = P.get("span", [0.0, float(P.get("secs", 1.0))])
    ts = np.arange(float(T[0]), float(T[1]) + 0.1, 0.1)
    seen = []
    for x in ts:
        im, sc = _sample_place(layers, P, w, h, float(x))
        im = on_it(im, sc)
        seen.append((_measure_light(im, sc, box, sub, w, h), im, sc))
    if any(i[0] is None for i in seen):
        return looks, None
    vec = lambda i: np.r_[i["gain"] / 0.03, i["place_bgr"] / 10.0]
    far = [float(np.abs(vec(i[0]) - vec(info)).max()) for i in seen]
    if max(far) < 1.0:      # the light stays as it is
        return looks, None
    other = seen[int(np.argmax(far))]
    d = vec(other[0]) - vec(info)
    share = np.array([np.clip(np.dot(vec(i[0]) - vec(info), d) / np.dot(d, d), 0.0, 1.0) for i in seen])
    share = np.convolve(np.pad(share, 2, mode="edge"), np.ones(5) / 5.0, "valid")      # never a flicker
    return looks + [other], (ts, share)


def _flashes(layers, j, P, t0, box, w, h):
    """The blows of the forces drawn before this being that light it: [(second of the hit, how near)]."""
    out = []
    cx, cy = 0.5 * (box[0] + box[2]) / w, 0.5 * (box[1] + box[3]) / h
    for F in layers[:j]:
        if getattr(F, "end", None) != "hit" or not hasattr(F, "path"):
            continue
        x, y = F.path[-1][0], F.path[-1][1]
        near = min(1.0, max(0.0, 1.6 - math.hypot((cx - x) / 0.32, (cy - y) / 0.26)))
        if near > 0:
            out.append((F.hit, near))
    return out


def follow(L, t):
    """The figure as it is at second t: the place's light of that second, a force's flash, and its legs wet only as far as it stands in the water."""
    live = getattr(L, "_live", None)
    if not live:
        return
    subl = L.now(t, live["fps"]).layer if hasattr(L, "now") else L
    var = live["subs"].get(id(subl))
    if var is None:
        return
    seat = getattr(L, "_seat", None)
    turn = round(float(np.interp(t, *live["light"])) * 64) / 64 if live["light"] else 0.0
    feet = round(float(np.interp(t, *seat["footing"])) * 32) / 32 if seat and seat.get("footing") else 1.0
    flash = 0.0
    for hit, near in live["flash"]:
        flash = max(flash, near * float(_smooth((t - hit + 0.15) / 0.15) * (1.0 - _smooth((t - hit - 0.05) / 0.35))))
    flash = round(flash * 64) / 64
    if seat is not None and "foam_two" in live and seat.get("step_light", 0.0) != turn:
        seat["step_light"] = turn
        seat["collars"].clear()      # the foam is painted anew in the light of this second
        seat["foam_cols"] = tuple(a + (b - a) * np.float32(turn) for a, b in zip(*live["foam_two"]))
    key = (turn, feet, flash)
    if var["key"] == key:
        return
    var["key"] = key
    mix = lambda v: v[0] if not turn or len(v) < 2 else v[0] + (v[1] - v[0]) * np.float32(turn)
    rgb, a = mix([x[0] for x in var["dry"]]), var["dry"][0][1]
    if var["wet"]:
        k = np.float32(feet)
        rgb = rgb + (mix([x[0] for x in var["wet"]]) - rgb) * k
        a = a + (var["wet"][0][1] - a) * k
    if flash:
        from whatifs.paintband import RAMP
        ink = _smooth((_luma(rgb) - 0.12) / 0.08)[..., None]      # the ink lines stay black
        rgb = rgb + np.maximum(RAMP[1][3] - rgb, 0.0) * ink * np.float32(0.35 * flash)
    subl.rgb, subl.a, subl._cache = np.ascontiguousarray(rgb, np.float32), np.ascontiguousarray(a, np.float32), None
    for i, lid in enumerate(subl.lids):
        lid["col"] = mix([c[i] for c in var["lids"]])
    ws = seat["water"].get(id(subl)) if seat else None
    if ws is not None and len(var["refs"]) > 1:
        ws["ref_rgba"] = np.ascontiguousarray(mix(var["refs"]), np.float32)


def _foam_colours(water_bgr, pb):
    return (
        np.clip(np.array([78.0, 40.0, 18.0], np.float32) * 0.65 + water_bgr * 0.25, 0.0, 110.0),
        np.clip(np.array([218.0, 224.0, 228.0], np.float32) * 0.74 + pb * 0.26, 0.0, 255.0),
        np.clip(np.array([246.0, 248.0, 250.0], np.float32) * 0.86 + pb * 0.14, 0.0, 255.0),
    )


def _prep_water_sub(sub, water_bgr, fm):
    """Once per pose: the feet under water (their lowest 12% of the being), each leg's entry, and the mirror sprite."""
    fx0, fx1, fcx, fy, bh, soles = fm
    y_min = sub.abox[0].start
    x0, x1 = sub.abox[1].start, sub.abox[1].stop
    line = lambda y: max(y_min + 2, min(int(fy), int(round(y - 0.12 * bh))))
    mids = np.array([0.5 * (a + b) for a, b, _y in soles])
    lines = np.array([line(y) for _a, _b, y in soles])
    wl = lines[np.abs(np.arange(sub.w)[:, None] - mids[None, :]).argmin(axis=1)].astype(np.float32)      # the water line of each column: that of the nearest leg
    y_top = int(lines.min())

    # 1. The mirror: what stands above each column's water line, flipped, squeezed to 0.6, gone within 0.4*bh, at most 0.60 strong
    crop_h = max(2, int(round(0.40 * bh)) + int(lines.max()) - y_top)
    aw = x1 - x0
    if aw < 2:
        return None
    yy = np.arange(crop_h, dtype=np.float32)[:, None] + y_top
    below = yy - wl[None, x0:x1]
    map_y = (wl[None, x0:x1] - 1.0 - below / 0.6).astype(np.float32)
    map_x = np.broadcast_to(np.arange(x0, x1, dtype=np.float32)[None, :], map_y.shape).astype(np.float32)
    ref_rgb = cv2.remap(sub.rgb, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    ref_a = cv2.remap(sub.a, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    fade = np.clip(1.0 - below / max(1.0, 0.40 * bh), 0.0, 1.0) ** 0.8 * 0.60
    ref_a = (ref_a * fade * (below >= 0)).astype(np.float32)
    ref_rgb = (ref_rgb * 0.84 + water_bgr[None, None, :] * 0.16).astype(np.float32)
    ref_rgba = np.ascontiguousarray(np.dstack([ref_rgb, ref_a]).astype(np.float32))

    # 2. Each leg's entry, measured before anything fades
    legs = []
    for (a, b, y), y_wl in zip(soles, lines):
        if y < fy - 0.10 * bh:
            continue
        xs = np.nonzero(sub.a[int(y_wl), int(a):int(b) + 1] > 0.5)[0]
        lo, hi = (a + xs.min(), a + xs.max()) if xs.size else (a, b)
        legs.append((float(0.5 * (lo + hi)), float(y_wl), float(max(hi - lo, 0.07 * bh) * 0.5)))

    # 3. The lowest 12% fade into the water's colour (at most 18% darker than it) and out
    Y = np.arange(y_top, sub.h, dtype=np.float32)[:, None]
    deep = np.maximum(1.0, fy - wl[None, :])
    u = np.clip((Y - wl[None, :]) / deep, 0.0, 1.0)
    under = (Y >= wl[None, :])[..., None]
    col_f = ((0.42 + 0.58 * _smooth(u / 0.55))[..., None] * under).astype(np.float32)
    sub.rgb[y_top:] = sub.rgb[y_top:] * (1.0 - col_f) + water_bgr * 0.82 * col_f
    sub.a[y_top:] = sub.a[y_top:] * np.where(under[..., 0], 0.88 * (1.0 - _smooth(u / 0.72)), 1.0).astype(np.float32)
    sub._cache = None

    return {"y_wl": float(y_top), "wcx": float(fcx), "x0": float(x0), "x1": float(x1), "ref_rgba": ref_rgba, "crop_h": float(crop_h), "legs": legs}


def _noise_tile(seed=73):
    """The painting's own uneven grain, once per view: what tears the foam."""
    g = np.random.RandomState(seed)
    n1 = cv2.resize(g.rand(9, 24).astype(np.float32), (192, 48), interpolation=cv2.INTER_CUBIC)
    n2 = cv2.resize(g.rand(16, 48).astype(np.float32), (192, 48), interpolation=cv2.INTER_LINEAR)
    return np.ascontiguousarray(np.clip(0.6 * n1 + 0.4 * n2, 0.0, 1.0).astype(np.float32))


def prepare(P, layers, w, h):
    """Once per view: measure place light, apply A to every being (same numbers across all poses), and prepare B; what changes within the shot is kept for follow."""
    if P.get("contact") is False or not on() or not layers:
        return
    t0 = float(P.get("span", [0, 0])[0])

    for j, L in enumerate(layers):
        if not _is_being(L, j):
            continue
        try:
            subs = [q["layer"] for q in L.P] if hasattr(L, "P") else [L]
            if not subs or subs[0].abox is None:
                continue
            box = _box_in_frame(L, P, t0, w, h)
            surface = _surface(layers, j, P, w, h, box)
            looks, turning = _looks(layers, P, w, h, box, subs[0], surface)
            if not looks:
                continue
            flash = _flashes(layers, j, P, t0, box, w, h)
            var = {}
            for i, sub in enumerate(subs):
                flip = hasattr(L, "P") and L.P[i].get("flip")      # its painting is mirrored on screen: the rim goes on the painting's other side
                raw = sub.rgb
                lit, lids = [], []
                for info, _im, _sc in looks:
                    sub.rgb = raw
                    _apply_light(sub, dict(info, bright_side={"left": "right", "right": "left"}.get(info["bright_side"])) if flip else info)
                    lit.append((sub.rgb, sub.a)); lids.append([q["col"] for q in sub.lids])
                sub.rgb = lit[0][0]
                for q, c in zip(sub.lids, lids[0]):
                    q["col"] = c
                var[id(sub)] = {"dry": lit, "wet": [], "lids": lids, "refs": [], "key": (0.0, 1.0, 0.0)}
            info = looks[0][0]
            L._seat_light = info
            L._seat = None

            kind = _seat_kind(L, layers, P, w, h, surface is not None)
            feet_map = {}
            water_map = {}
            water = []
            if kind == "water" and box is not None:
                for inf, place_im, scale in looks:
                    bgr = inf["place_bgr"]
                    if place_im is not None:
                        sh, sw = place_im.shape[:2]
                        wx0 = max(0, int(box[0] * scale))
                        wx1 = min(sw, max(wx0 + 1, int(box[2] * scale)))
                        wy0 = max(0, int((box[3] - 0.15 * (box[3] - box[1])) * scale))
                        wy1 = min(sh, max(wy0 + 1, int(min(h, box[3] + 0.12 * (box[3] - box[1])) * scale)))
                        wp = place_im[wy0:wy1, wx0:wx1]
                        if wp.size > 0:
                            bgr = wp.reshape(-1, 3).mean(axis=0).astype(np.float32)
                    water.append(bgr)

            for sub in subs if kind is not None else []:
                fm = _foot_metrics(sub)
                if fm is None:
                    continue
                feet_map[id(sub)] = fm
                if kind == "water":
                    v, ws = var[id(sub)], None
                    for n, (rgb, a) in enumerate(v["dry"]):
                        sub.rgb, sub.a = rgb.copy(), a.copy()
                        got = _prep_water_sub(sub, water[n], fm)
                        if got is None:
                            break
                        v["wet"].append((sub.rgb, sub.a)); v["refs"].append(got["ref_rgba"])
                        ws = ws or got
                    if ws is not None:
                        water_map[id(sub)] = ws
                        sub.rgb, sub.a = v["wet"][0]
                    else:
                        sub.rgb, sub.a = v["dry"][0]

            footing = None
            if feet_map:
                footing = _footing_track(L, P, w, h, kind)
                pb = info["place_bgr"]
                L._seat = {
                    "kind": kind,
                    "bright_side": info["bright_side"],
                    "place_bgr": pb,
                    "water_bgr": water[0] if water else pb,
                    "feet": feet_map,
                    "water": water_map,
                    "noise": _noise_tile(73 + j * 17) if kind == "water" else None,
                    "collars": {},
                    "footing": footing,
                    "foam_cols": _foam_colours(water[0], pb) if kind == "water" else None,
                }
            if turning or flash or (footing is not None and water_map):
                L._live = {"subs": var, "light": turning, "flash": flash, "fps": P.get("fps", 60)}
                if turning and kind == "water" and len(water) > 1:
                    L._live["foam_two"] = tuple(_foam_colours(water[n], looks[n][0]["place_bgr"]) for n in (0, 1))
        except Exception:
            continue


def _over(roi, rgba):
    """A premultiplied sprite laid on a part of the frame (cv2: several times faster than numpy here)."""
    ia = 1.0 - cv2.extractChannel(rgba, 3)
    roi[:] = cv2.add(cv2.multiply(roi, cv2.merge((ia, ia, ia))), cv2.cvtColor(rgba, cv2.COLOR_BGRA2BGR))


def _collar(seat, i, rx, ry, t):
    """One leg's torn white water a little under full size, once a step for both halves: (colour times cover, cover), premultiplied."""
    ink, mid, hi = seat["foam_cols"]
    tile = seat["noise"]
    th_n, tw_n = tile.shape
    hw, hh = max(12, int(rx * 3.0)), max(9, int(ry * 3.0))      # about seven tenths of the full size (4.2 half widths)
    u = np.broadcast_to(np.linspace(-2.1, 2.1, hw, dtype=np.float32)[None, :], (hh, hw)).astype(np.float32)
    v = np.broadcast_to(np.linspace(-2.1, 2.1, hh, dtype=np.float32)[:, None], (hh, hw)).astype(np.float32)
    d = np.hypot(u, v); a = np.arctan2(v, u)
    k = 3.7 * i
    lump = np.sin(3.0 * a + k + 0.7 * t) + 0.6 * np.sin(7.0 * a - k - 0.9 * t)
    front = _smooth((np.sin(a) + 0.25) / 1.1)      # thick in front, thin or gone behind
    width = 0.05 + front * (0.52 + 0.19 * lump) + 0.07 * np.maximum(lump - 0.6, 0.0)
    ring = 1.0 + 0.09 * np.sin(2.0 * a + 1.3 * k) + 0.05 * np.sin(5.0 * a + t)
    tear = cv2.remap(tile, ((a / (2.0 * math.pi) + 0.5) * tw_n * 2.0 + 9.0 * t + 31.0 * i).astype(np.float32),
                     (d * th_n * 0.9).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    body = 1.0 - np.abs(d - ring) / np.maximum(width, 0.02) + (tear - 0.55) * 1.7
    for gap in (-0.55 + k, 2.75 - k):      # two breaks, so the line never closes
        turn = np.abs(np.mod(a - gap + math.pi, 2.0 * math.pi) - math.pi)
        body -= 2.2 * _smooth(1.0 - turn / 0.34)
    g = np.random.RandomState(11 + i)
    for f in range(6):      # loose flecks outside
        at, far, size = g.uniform(-0.3, math.pi + 0.3), g.uniform(1.45, 1.85), g.uniform(0.05, 0.11)
        fx = math.cos(at) * far + 0.05 * math.sin(3.1 * t + f); fy = math.sin(at) * far * 0.9 - 0.08 * abs(math.sin(2.7 * t + f * 1.7))
        x0, x1 = max(0, int((fx - size * 2 + 2.1) / 4.2 * hw)), min(hw, int((fx + size * 2 + 2.1) / 4.2 * hw) + 2)
        y0, y1 = max(0, int((fy - size * 4 + 2.1) / 4.2 * hh)), min(hh, int((fy + size * 4 + 2.1) / 4.2 * hh) + 2)
        if x1 > x0 and y1 > y0:
            dot = 1.0 - np.hypot((u[y0:y1, x0:x1] - fx) / size, (v[y0:y1, x0:x1] - fy) / (size * 2.1))
            body[y0:y1, x0:x1] = np.maximum(body[y0:y1, x0:x1], dot)
    al = _smooth(body / 0.12) * 0.94
    m1 = _smooth((body - 0.14) / 0.08)[..., None]; m2 = _smooth((body - 0.55) / 0.1)[..., None]
    col = ink * (1.0 - m1) + (mid * (1.0 - m2) + hi * m2) * m1
    shade = 0.18 * _smooth((1.05 - d) / 0.6) * (v < 0)      # inside the entry, behind the leg: the water's own colour, a little darker
    cover = 1.0 - (1.0 - shade) * (1.0 - al)
    return np.ascontiguousarray(np.dstack([col * al[..., None], cover]).astype(np.float32))


def _foam(out, seat, ws, fn, t, w, h, half):
    """The torn white water round each leg, never a closed hoop: its back half is drawn before the being, its front half after."""
    for i, (cx, y_wl, half_w) in enumerate(ws["legs"]):
        p0 = fn(cx - half_w, y_wl); p1 = fn(cx + half_w, y_wl); pc = fn(cx, y_wl)
        rx = max(11.0, 0.5 * math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * 1.7) * (1.0 + 0.05 * math.sin(2.4 * t + 2.1 * i))
        ry = max(5.0, rx * 0.34)
        key = (i, id(ws))
        step = int(t * 12.0)      # foam on twos and threes, as a drawn film does it
        got = seat["collars"].get(key)
        if got is None or got[0] != step:
            got = seat["collars"][key] = (step, _collar(seat, i, rx, ry, step / 12.0))
        sw, sh = rx * 4.2, ry * 4.2
        left, top = pc[0] - sw / 2, pc[1] - sh / 2
        fx0, fy0 = int(math.floor(left)), int(math.floor(top))
        fw, fh = int(math.ceil(left + sw)) - fx0, int(math.ceil(top + sh)) - fy0
        kx, ky = sw / got[1].shape[1], sh / got[1].shape[0]      # placed between pixels: rounded to whole ones the ring shook under a still leg
        big = cv2.warpAffine(got[1], np.float32([[kx, 0, left - fx0 + 0.5 * kx - 0.5], [0, ky, top - fy0 + 0.5 * ky - 0.5]]), (fw, fh), flags=cv2.INTER_LINEAR)
        lo, hi = (fy0, fy0 + fh // 2) if half == "back" else (fy0 + fh // 2, fy0 + fh)
        x0, x1 = max(0, fx0), min(w, fx0 + fw)
        y0, y1 = max(0, lo), min(h, hi)
        if x1 <= x0 or y1 <= y0:
            continue
        if seat.get("footing"):
            big = big * np.float32(np.interp(t, *seat["footing"]))
        _over(out[y0:y1, x0:x1], big[y0 - fy0:y1 - fy0, x0 - fx0:x1 - fx0])
    return out


def before(out, L, P, t, w, h, k, at, o):
    """Per-frame seat drawn onto the place BEFORE the being: ground shadow, or water dark ring + moving mirror + back foam."""
    seat = getattr(L, "_seat", None)
    if not seat:
        return out
    fn, sub, s = _layer_pt_fn(L, P, t, w, h, k, at, o)
    if seat["kind"] == "ground":
        if s is not None and getattr(s, "shadow", 0):
            return out
        fm = seat["feet"].get(id(sub))
        if fm is None:
            return out
        here = float(np.interp(t, *seat["footing"])) if seat.get("footing") else 1.0
        if here <= 0.0:
            return out
        fx0, fx1, fcx, fy, _bh, soles = fm
        p0 = fn(fx0, fy); p1 = fn(fx1, fy)
        span = max(4.0, math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
        ew = 1.15 * span
        rx = 0.5 * ew
        ry = max(3.0, ew / 12.0)
        lean = 0.25 * ew if seat["bright_side"] == "left" else (-0.25 * ew if seat["bright_side"] == "right" else 0.0)
        feet = [(fn(a, y), fn(b, y), fn(0.5 * (a + b), y)) for a, b, y in soles]
        pc = fn(fcx, sum(y for _a, _b, y in soles) / len(soles))      # between the feet, so the shade reaches the higher one too
        bob = _bob(L, s, k) - (s.lift * k if s is not None else 0.0)      # nor does a hop
        feet = [(q0, q1, (qc[0], qc[1] - bob)) for q0, q1, qc in feet]
        cx, cy = pc[0] + lean, pc[1] - bob + ry * 0.12
        marks = [(cx, cy, rx, ry, 0.25, 0.62)]      # (x, y, half width, half height, hard part, strength): the soft ellipse, then a line under each sole
        for q0, q1, qc in feet:
            r = max(4.0, 0.56 * math.hypot(q1[0] - q0[0], q1[1] - q0[1]))
            rr = max(2.8, min(r * 0.2, ry * 0.5))
            marks.append((qc[0], qc[1] + rr * 0.1, r, rr, 0.4, 0.80))
        if getattr(L, "planted", None) and feet:      # D1: a runner's standing foot presses on the surface
            q0, q1, qc = max(feet, key=lambda f: (f[2][1], f[2][0] * (1 if L.planted[0][0] >= 0 else -1)))
            r = max(5.0, 0.6 * math.hypot(q1[0] - q0[0], q1[1] - q0[1]))
            marks.append((qc[0], qc[1] + r * 0.08, r * 1.15, max(3.0, r * 0.24), 0.55, 0.93))
        x0 = max(0, int(math.floor(min(m[0] - m[2] for m in marks))) - 2)
        x1 = min(w, int(math.ceil(max(m[0] + m[2] for m in marks))) + 2)
        y0 = max(0, int(math.floor(min(m[1] - m[3] for m in marks))) - 2)
        y1 = min(h, int(math.ceil(max(m[1] + m[3] for m in marks))) + 2)
        if x1 <= x0 or y1 <= y0:
            return out
        xs = np.arange(x0, x1, dtype=np.float32)[None, :]
        ys = np.arange(y0, y1, dtype=np.float32)[:, None]
        dark = 0.0
        for mx, my, a, b, hard, k in marks:
            dark = np.maximum(dark, k * (1.0 - _smooth((np.hypot((xs - mx) / a, (ys - my) / b) - hard) / (1.0 - hard))))
        out[y0:y1, x0:x1] *= (1.0 - here * dark[..., None]).astype(np.float32)
        return out

    # WATER: 1. Moving mirror in ONE 4-channel cv2.remap
    ws = seat["water"].get(id(sub))
    if ws is None:
        return out
    y_wl = ws["y_wl"]
    pc = fn(ws["wcx"], y_wl)
    pl = fn(ws["x0"], y_wl); pr = fn(ws["x1"], y_wl); pb = fn(ws["wcx"], y_wl + ws["crop_h"])

    rw = max(2, int(round(abs(pr[0] - pl[0]))))
    rh = max(2, int(round(abs(pb[1] - pc[1]))))
    dx0 = int(round(min(pl[0], pr[0])))
    dy0 = int(round(pc[1]))
    rx0, rx1 = max(0, dx0), min(w, dx0 + rw)
    ry0, ry1 = max(0, dy0), min(h, dy0 + rh)
    if rx1 > rx0 and ry1 > ry0:
        ref = ws["ref_rgba"]
        sh_src, sw_src = ref.shape[:2]
        sx0, sx1 = rx0 - dx0, rx1 - dx0
        sy0, sy1 = ry0 - dy0, ry1 - dy0
        ch, cw = sy1 - sy0, sx1 - sx0
        lam = max(8.0, rh * 0.14)
        hw, hh = max(2, cw // 2), max(2, ch // 2)
        rows_h = np.linspace(sy0, sy1 - 1, hh, dtype=np.float32)
        cols_h = np.linspace(sx0, sx1 - 1, hw, dtype=np.float32)
        if pr[0] < pl[0]:
            cols_h = (rw - 1.0) - cols_h
        amp_h = max(2.0, rw * 0.032) * (0.35 + 0.65 * (rows_h / max(1.0, float(rh))))
        shift_h = amp_h * (np.sin(2.0 * math.pi * (rows_h / lam - 1.35 * t)) +
                           0.5 * np.sin(2.0 * math.pi * (rows_h / (0.57 * lam) + 0.95 * t)))
        scale_x = (sw_src - 1.0) / max(1.0, rw - 1.0)
        scale_y = (sh_src - 1.0) / max(1.0, rh - 1.0)
        map_x = ((cols_h[None, :] + shift_h[:, None]) * scale_x).astype(np.float32)
        map_y = np.broadcast_to((rows_h * scale_y)[:, None], (hh, hw)).astype(np.float32)
        rip_h = cv2.remap(ref, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        rip_break = (0.84 + 0.16 * np.sin(2.0 * math.pi * (rows_h / (lam * 0.8) - 1.6 * t)))[:, None]
        rip_h[..., 3] = np.clip(rip_h[..., 3] * rip_break, 0.0, 0.60) * (float(np.interp(t, *seat["footing"])) if seat.get("footing") else 1.0)
        rip_h[..., :3] *= rip_h[..., 3:4]
        _over(out[ry0:ry1, rx0:rx1], cv2.resize(rip_h, (cw, ch), interpolation=cv2.INTER_LINEAR))

    # 2. The water's own shade inside each entry and the back of its foam (behind the legs)
    return _foam(out, seat, ws, fn, t, w, h, "back")


def _step_dust(out, seat, L, P, t, w, h, k, at, o):
    """D1: every step throws dust behind the foot that landed, or a splash in water: soft clouds in the surface's own light that swell and slow."""
    from whatifs.skyfx import puff
    step, cadence, steps = L.planted
    walker = L.stride.get("pace") == "walk"
    if walker and not seat["water"]: return      # a walker raises no dust; in water his steps still splash
    if L.stride.get("treadmill"): steps = int(t * cadence + 1e-6)
    way = 1.0 if step[0] >= 0 else -1.0
    grey = float(_luma(seat["place_bgr"])) * 255.0      # as bright as the surface, but the warm brown of dust: in the surface's own blue it read as foam
    lit = np.clip(np.array([0.78, 0.92, 1.02], np.float32) * grey + 50.0, 0, 255).astype(np.float32)
    dark = lit * np.float32(0.6)
    for j in range(max(1, int((t - 0.36) * cadence)), min(steps, int(t * cadence + 1e-6)) + 1):
        a = t - j / cadence
        if not 0.0 <= a < 0.34:
            continue
        fn, sub, _s = _layer_pt_fn(L, P, j / cadence, w, h, k, at, o)
        fm = seat["feet"].get(id(sub))
        if fm is None:
            continue
        _x0, _x1, fcx, fy, bh, soles = fm
        low = max(y for _a, _b, y in soles)
        sx, sy = max((fn(0.5 * (a0 + b0), y) for a0, b0, y in soles if y >= low - 0.04 * bh), key=lambda q: q[0] * way)
        tall = abs(fn(fcx, fy)[1] - fn(fcx, fy - bh)[1])
        swell, fade = 1.0 - math.exp(-a / 0.07), 1.0 - _smooth((a - 0.1) / 0.24)
        g = np.random.RandomState(500 + j)
        if seat["kind"] == "water":
            for i in range(14):
                vx, vy = (g.rand() - 0.6) * way * tall * 1.1, -(0.35 + 0.9 * g.rand()) * tall
                x, y = sx + vx * a, sy + vy * a + 2.6 * tall * a * a
                puff(out, x, y, tall * (0.012 + 0.014 * g.rand()), 0.95 * float(fade), np.float32([215, 190, 160]), np.float32([255, 252, 248]), sx, sy - tall)
        for i in range(9):      # low, loose and uneven, never a row of bubbles
            g1, g2, g3 = g.rand(3)
            back = way * tall * (0.02 * i + (0.03 + 0.2 * g1) * swell)
            x, y = sx - back, sy - tall * (0.01 + 0.09 * g2 * g2 * swell)
            puff(out, x, y, tall * (0.028 + 0.06 * g3 * g3) * (0.45 + 0.9 * swell), float((0.6 + 0.35 * g2) * fade), dark, lit, sx, sy - tall * 0.3)


def after(out, L, P, t, w, h, k, at, o):
    """Per-frame front of the foam drawn AFTER the being so it wraps in front of the submerged entry, and a runner's dust or splash."""
    seat = getattr(L, "_seat", None)
    if not seat:
        return out
    if seat["kind"] == "water":
        fn, sub, _s = _layer_pt_fn(L, P, t, w, h, k, at, o)
        ws = seat["water"].get(id(sub))
        if ws is not None:
            out = _foam(out, seat, ws, fn, t, w, h, "front")
    if getattr(L, "planted", None):
        _step_dust(out, seat, L, P, t, w, h, k, at, o)
    return out
