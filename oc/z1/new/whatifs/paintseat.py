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


def _box_in_frame(L, P, t, w, h):
    """Return (x0, y0, x1, y1) of L's visible alpha box in frame pixels at time t, or None."""
    z, at, sl = _cam_at_t(P, t, w, h)
    near = L.L.get("near", 0)
    k = (1.0 + (z - 1.0) * (0.45 + near)) * L.L.get("size", 1.0)
    fn, sub, _s = _layer_pt_fn(L, P, t, w, h, k, at, sl * (near - 0.3) * w)
    if sub.abox is None:
        return None
    y0, y1 = sub.abox[0].start, sub.abox[0].stop - 1
    x0, x1 = sub.abox[1].start, sub.abox[1].stop - 1
    pts = [fn(x, y) for x in (x0, x1) for y in (y0, y1)]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _sample_place(layers, P, w, h):
    """Small (quarter-size) rendering of the place layer at t0 for fast light & water colour sampling."""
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
            im = PIECES[L0["piece"]](np.zeros((sh, sw, 3), np.float32), valued(L0, t0), t0).astype(np.float32)
            return im, sw / float(w)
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


def _seat_kind(L, layers, P, w, h):
    """Decide 'ground', 'water', or None for layer L based on explicit plan seat, place words, and motion/cut checks."""
    explicit = L.L.get("seat")
    if explicit in ("none", "sky", "off", False):
        return None
    if explicit in ("ground", "water"):
        kind = explicit
    else:
        L0 = layers[0] if layers else None
        if isinstance(L0, dict) and L0.get("piece") in ("sky", "stars"):
            return None
        pic0 = ""
        if hasattr(L0, "L") and isinstance(L0.L, dict):
            pic0 = str(L0.L.get("pic") or "")
        elif hasattr(L0, "from_l"):
            pic0 = str(L0.from_l.L.get("pic") or "")
        pic0_w = pic0.replace("_", " ").replace("-", " ")
        if SKY_RE.search(pic0_w):
            return None
        kind = "water" if WATER_RE.search(pic0_w) else "ground"

    # Check leaping / flying / vertical travel > 4% of height / cut-off at bottom >= 0.985*h
    T = P.get("span", [0.0, float(P.get("secs", 1.0))])
    t0, t1 = float(T[0]), float(T[1])
    if hasattr(L, "P"):
        for q in L.P:
            if float(q.get("hop", 0) or 0) > 0.005:
                return None
    if "path" in L.L:
        for pt in L.L.get("path") or []:
            if len(pt) >= 5 and abs(float(pt[4])) > 35.0:
                return None

    ts = np.linspace(t0, t1, 7) if t1 > t0 else [t0]
    bots = []
    for ts_i in ts:
        b = _box_in_frame(L, P, float(ts_i), w, h)
        if b is None:
            continue
        bots.append(b[3])
    if not bots:
        return None
    if max(bots) >= 0.985 * h:
        return None
    if (max(bots) - min(bots)) > 0.04 * h:
        return None
    return kind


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
    """Once per view: measure place light, apply A to every being (same numbers across all poses), and prepare B."""
    if P.get("contact") is False or not on() or not layers:
        return
    place_im, scale = _sample_place(layers, P, w, h)
    t0 = float(P.get("span", [0, 0])[0])

    for j, L in enumerate(layers):
        if not _is_being(L, j):
            continue
        try:
            subs = [q["layer"] for q in L.P] if hasattr(L, "P") else [L]
            if not subs or subs[0].abox is None:
                continue
            box = _box_in_frame(L, P, t0, w, h)
            info = _measure_light(place_im, scale, box, subs[0], w, h)
            if info is None:
                continue
            for sub in subs:
                _apply_light(sub, info)
            L._seat_light = info

            kind = _seat_kind(L, layers, P, w, h)
            if kind is None:
                L._seat = None
                continue

            feet_map = {}
            water_map = {}
            water_bgr = info["place_bgr"]
            if kind == "water" and place_im is not None and box is not None:
                sh, sw = place_im.shape[:2]
                wx0 = max(0, int(box[0] * scale))
                wx1 = min(sw, max(wx0 + 1, int(box[2] * scale)))
                wy0 = max(0, int((box[3] - 0.15 * (box[3] - box[1])) * scale))
                wy1 = min(sh, max(wy0 + 1, int(min(h, box[3] + 0.12 * (box[3] - box[1])) * scale)))
                wp = place_im[wy0:wy1, wx0:wx1]
                if wp.size > 0:
                    water_bgr = wp.reshape(-1, 3).mean(axis=0).astype(np.float32)

            for sub in subs:
                fm = _foot_metrics(sub)
                if fm is not None:
                    feet_map[id(sub)] = fm
                    if kind == "water":
                        ws = _prep_water_sub(sub, water_bgr, fm)
                        if ws is not None:
                            water_map[id(sub)] = ws
            if not feet_map:
                L._seat = None
                continue
            pb = info["place_bgr"]
            L._seat = {
                "kind": kind,
                "bright_side": info["bright_side"],
                "place_bgr": pb,
                "water_bgr": water_bgr,
                "feet": feet_map,
                "water": water_map,
                "noise": _noise_tile(73 + j * 17) if kind == "water" else None,
                "collars": {},
                "foam_cols": (
                    np.clip(np.array([78.0, 40.0, 18.0], np.float32) * 0.65 + water_bgr * 0.25, 0.0, 110.0),
                    np.clip(np.array([218.0, 224.0, 228.0], np.float32) * 0.74 + pb * 0.26, 0.0, 255.0),
                    np.clip(np.array([246.0, 248.0, 250.0], np.float32) * 0.86 + pb * 0.14, 0.0, 255.0),
                ) if kind == "water" else None,
            }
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
        fw, fh = max(2, int(round(rx * 4.2))), max(2, int(round(ry * 4.2)))
        fx0, fy0 = int(round(pc[0] - fw / 2)), int(round(pc[1] - fh / 2))
        big = cv2.resize(got[1], (fw, fh), interpolation=cv2.INTER_LINEAR)
        lo, hi = (fy0, fy0 + fh // 2) if half == "back" else (fy0 + fh // 2, fy0 + fh)
        x0, x1 = max(0, fx0), min(w, fx0 + fw)
        y0, y1 = max(0, lo), min(h, hi)
        if x1 <= x0 or y1 <= y0:
            continue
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
        fx0, fx1, fcx, fy, _bh, soles = fm
        p0 = fn(fx0, fy); p1 = fn(fx1, fy)
        span = max(4.0, math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
        ew = 1.15 * span
        rx = 0.5 * ew
        ry = max(3.0, ew / 12.0)
        lean = 0.25 * ew if seat["bright_side"] == "left" else (-0.25 * ew if seat["bright_side"] == "right" else 0.0)
        feet = [(fn(a, y), fn(b, y), fn(0.5 * (a + b), y)) for a, b, y in soles]
        pc = fn(fcx, sum(y for _a, _b, y in soles) / len(soles))      # between the feet, so the shade reaches the higher one too
        cx, cy = pc[0] + lean, pc[1] + ry * 0.12
        marks = [(cx, cy, rx, ry, 0.25, 0.62)]      # (x, y, half width, half height, hard part, strength): the soft ellipse, then a line under each sole
        for q0, q1, qc in feet:
            r = max(4.0, 0.56 * math.hypot(q1[0] - q0[0], q1[1] - q0[1]))
            rr = max(2.8, min(r * 0.2, ry * 0.5))
            marks.append((qc[0], qc[1] + rr * 0.1, r, rr, 0.4, 0.80))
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
        out[y0:y1, x0:x1] *= (1.0 - dark[..., None]).astype(np.float32)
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
        rip_h[..., 3] = np.clip(rip_h[..., 3] * rip_break, 0.0, 0.60)
        rip_h[..., :3] *= rip_h[..., 3:4]
        _over(out[ry0:ry1, rx0:rx1], cv2.resize(rip_h, (cw, ch), interpolation=cv2.INTER_LINEAR))

    # 2. The water's own shade inside each entry and the back of its foam (behind the legs)
    return _foam(out, seat, ws, fn, t, w, h, "back")


def after(out, L, P, t, w, h, k, at, o):
    """Per-frame front of the foam drawn AFTER the being so it wraps in front of the submerged entry."""
    seat = getattr(L, "_seat", None)
    if not seat or seat["kind"] != "water":
        return out
    fn, sub, _s = _layer_pt_fn(L, P, t, w, h, k, at, o)
    ws = seat["water"].get(id(sub))
    if ws is None:
        return out
    return _foam(out, seat, ws, fn, t, w, h, "front")
