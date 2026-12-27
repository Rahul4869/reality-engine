"""PAINTED SHEETS: buy one wide picture of four fields through the sellers door, cut it by halves, check and key each field, and measure its points; a bad sheet is ordered once more, then given up. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import base64, json, math, os, re

from whatifs.core import S, WORK, log, scrub

KIND = "pic_google_wide"                 # the wide seller kind of the long films (sellers / samplekinds, as the painted skins use)
SHEET_KINDS = ("figure", "faces", "place", "things")
EDGES_MIN, GROUND_MIN, GROUND_MAX, BODY_MIN = 0.97, 0.25, 0.92, 0.85
WIDE_MIN = 1920                          # a field narrower than this is enlarged (storylarge), as a skin is
PLACE_FLAT_MAX, BLACK_MEAN = 0.60, 16.0
POINTS_SYSTEM = "You measure points on painted cartoon figures. Answer with JSON only."


def on():
    """The painted sheets switch (cell PAINTED_ON)."""
    return bool(S("PAINTED_ON", bool))


def _slug(x):
    return re.sub(r"[^a-z0-9]+", "_", str(x or "").lower()).strip("_") or "x"


def _ep(fid):
    return str(fid.get("id") or "") if isinstance(fid, dict) else str(fid or "")


def _sid(sheet):
    return str(sheet.get("id") or "") if isinstance(sheet, dict) else str(sheet or "")


def sheet_name(fid, sheet):
    """The sheet's file name for ever: paint_<film>_<sheet>.png (kept by film and sheet id)."""
    return f"paint_{_slug(_ep(fid))}_{_slug(_sid(sheet))}.png"


def field_name(fid, sheet, field):
    """A cut field's file name for ever: paint_<film>_<sheet>_<field>.png."""
    name = str(field.get("name") or "") if isinstance(field, dict) else str(field or "")
    return f"paint_{_slug(_ep(fid))}_{_slug(_sid(sheet))}_{_slug(name)}.png"


def _seller_kind():
    try:
        from whatifs import skins as SK
        return SK._seller_kind()
    except Exception:
        return KIND


def sheet_inr():
    """One sheet at today's price: the wide seller at its bound (comicfilm.picture_inr, as a skin)."""
    try:
        from whatifs import comicfilm as CF
        return float(CF.picture_inr())
    except Exception:
        from whatifs import sellers as SL
        return float(SL.usd(KIND)) * S("USD_INR", float)


def _wd(fid, wd=None):
    out = str(wd or os.path.join(WORK, _slug(_ep(fid)), "painted_sheets"))
    os.makedirs(out, exist_ok=True)
    return out


def _paper(fid):
    if isinstance(fid, dict):
        return fid if fid.get("id") else None
    try:
        from whatifs import comicfilm as CF
        return next((d for _r, d in CF.papers() if str(d.get("id")) == _ep(fid)), None)
    except Exception:
        return None


def _pays(fid, need_inr, pays=None):
    """The film's money stop before a buy, exactly as a painted skin asks it (skins._default_pays /
    comicfilm._pays, with the month's door inside); an injected pays(need_inr) is the test's purse."""
    if pays is not None:
        try:
            return bool(pays(float(need_inr)))
        except Exception as e:
            log(f"the painted sheet's purse could not be asked ({scrub(e)[:100]})", "WARN", _ep(fid)); return False
    p = _paper(fid)
    if not isinstance(p, dict) or not p.get("id"):
        log("no painted sheet is bought: no film paper, so no purse", "WARN", _ep(fid)); return False
    try:
        from whatifs import skins as SK
        return bool(SK._default_pays(p, float(need_inr)))
    except Exception as e:
        log(f"no painted sheet is bought: {scrub(e)[:120]}", "WARN", _ep(fid)); return False


def buy_sheet(fid, sheet, wd=None, buy=None, pays=None, force=False):
    """ONE sheet bought through the sellers door (the wide kind, refs empty: no other road stands in the
    code for a picture buy), kept by film and sheet id in Drive (skins._keep/_fetch) so it is never bought
    twice. The money stop is asked before the seller, as for a painted place. Returns the file, or None
    when nothing was bought (the caller goes the stage way; this never stops a film)."""
    ep, sid = _ep(fid), _sid(sheet)
    text = str(sheet.get("text") or "").strip() if isinstance(sheet, dict) else ""
    if not sid or not text:
        log("no painted sheet is bought: the sheet has no id or no order", "WARN", ep); return None
    folder = _wd(fid, wd); name = sheet_name(ep, sid); dest = os.path.join(folder, name)
    from whatifs import skins as SK
    if not force:
        if os.path.exists(dest):
            return dest
        try:
            if SK._fetch(name, dest):
                return dest
        except Exception:
            pass
    if not _pays(fid, sheet_inr(), pays):
        log(f"no painted sheet is bought for {sid}: the money stop said no", "WARN", ep); return None
    kind = _seller_kind()
    try:
        if buy is not None:
            try:
                buy(kind, text, ep, dest, refs=())
            except TypeError:
                buy(kind, text, ep, dest)
        else:
            from whatifs import sellers as SL
            SL.buy(kind, text, ep, dest, refs=())
    except Exception as e:
        log(f"the painted sheet {name} was not drawn ({scrub(e)[:120]}): the stage way is taken", "WARN", ep)
        try:
            if os.path.exists(dest): os.remove(dest)
        except OSError:
            pass
        return None
    if not os.path.exists(dest):
        log(f"the painted sheet {name} brought no file: the stage way is taken", "WARN", ep); return None
    try:
        SK._keep(name, dest)
    except Exception:
        pass
    return dest


# ------------------------------------------------------------------ cut and check

def _ground_mask(rgb, ground):
    """Ground-colour dots of an RGB array: the ground's own channels far ahead of the rest (the rule
    cutout.ground_of reads a green or magenta ground by)."""
    import numpy as np
    a = rgb.astype(np.int16); r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    if ground == "green":
        return (g - np.maximum(r, b) > 70) & (g > 45)
    if ground == "magenta":
        return (np.minimum(r, b) - g > 70) & (np.minimum(r, b) > 45)
    return np.zeros(rgb.shape[:2], bool)


def _checks(rgb, name, kind, ground):
    """A field's faults as sentences ("" list = it passes): for a green or magenta ground the four outer
    edges are ground, the ground is 25 to 92 percent, and the figure is one body of at least 85 percent
    of all that is not ground; for a place, no flat ground and not nearly black."""
    import cv2, numpy as np
    faults, info = [], {}
    if kind == "place":
        codes = (rgb[:, :, 0].astype(np.int32) << 16) | (rgb[:, :, 1].astype(np.int32) << 8) | rgb[:, :, 2].astype(np.int32)
        _v, counts = np.unique(codes, return_counts=True); flat = float(counts.max() / codes.size); mean = float(rgb.mean())
        info.update(flat_share=round(flat, 4), mean=round(mean, 2))
        if flat > PLACE_FLAT_MAX:
            faults.append(f"the place in field '{name}' is one flat colour with no painted ground in it.")
        if mean < BLACK_MEAN:
            faults.append(f"the place in field '{name}' is nearly black.")
        return faults, info
    if ground not in ("green", "magenta"):
        return faults, info
    mask = _ground_mask(rgb, ground); share = float(mask.mean())
    edges = [float(mask[0].mean()), float(mask[-1].mean()), float(mask[:, 0].mean()), float(mask[:, -1].mean())]
    info.update(ground_share=round(share, 4), edge_min=round(min(edges), 4))
    if min(edges) < EDGES_MIN:
        faults.append(f"the figure in field '{name}' crosses its field edge and touches the border.")
    if share < GROUND_MIN or share > GROUND_MAX:
        faults.append(f"the ground in field '{name}' covers the wrong share of the field, so nothing can be cut cleanly from it.")
    non = ~mask; total = int(non.sum())
    if total == 0:
        faults.append(f"there is no figure in field '{name}', only ground.")
    else:
        n, _lab, st, _c = cv2.connectedComponentsWithStats(np.uint8(non))
        largest = int(st[1:, cv2.CC_STAT_AREA].max()) if n > 1 else 0
        info["body_share"] = round(largest / total, 4)
        if largest / total < BODY_MIN:
            faults.append(f"the figure in field '{name}' is broken into pieces and is not one body.")
    return faults, info


def _enlarge(path, ep=""):
    """A field narrower than WIDE_MIN made fine by storylarge (only where it runs: offline nothing is
    enlarged by itself), as a kept skin is made finer; a broken enlarger stops nothing."""
    try:
        from PIL import Image
        with Image.open(path) as im:
            w = im.width
    except Exception:
        return path
    if w >= WIDE_MIN:
        return path
    try:
        from whatifs import storylarge as LG
        if not LG.on():
            return path
        out = path + ".big.png"; LG.larger(path, out); os.replace(out, path); return path
    except Exception as e:
        log(f"a painted field stays as fine as it was cut ({scrub(e)[:100]})", "WARN", ep); return path


def _keyed(raw, ground, kind, out, ep=""):
    """The field with its ground out (cutout.matte: soft edge, no shine of the ground on the rim) as a
    PNG with alpha; a place (or a field on no ground) is written whole with its alpha full."""
    from PIL import Image
    if ground in ("green", "magenta") and kind != "place":
        try:
            import cv2
            from whatifs import cutout as CUT
            im = cv2.imread(raw)
            if im is not None:
                bgra = CUT.matte(im, ground)
                rgba = bgra[:, :, [2, 1, 0, 3]]
                import numpy as np
                Image.fromarray(np.clip(rgba, 0, 255).astype("uint8"), "RGBA").save(out, "PNG"); return out
        except Exception as e:
            log(f"a painted field could not be keyed by the matte ({scrub(e)[:100]}): the plain key is used", "WARN", ep)
        import numpy as np
        with Image.open(raw) as im:
            rgb = np.array(im.convert("RGB")).astype(np.float32)
        g = np.array([0, 255, 0] if ground == "green" else [255, 0, 255], np.float32)
        d = np.linalg.norm(rgb - g, axis=2); a = np.clip(d / 90.0, 0, 1)
        keyed = rgb.copy()
        if ground == "green":
            keyed[:, :, 1] = np.minimum(keyed[:, :, 1], np.maximum(keyed[:, :, 0], keyed[:, :, 2]) + 30 * (1 - a))
        else:
            keyed[:, :, 0] = np.minimum(keyed[:, :, 0], keyed[:, :, 1] + 30 * (1 - a)); keyed[:, :, 2] = np.minimum(keyed[:, :, 2], keyed[:, :, 1] + 30 * (1 - a))
        rgba = np.dstack([keyed, a * 255]).clip(0, 255).astype("uint8")
        Image.fromarray(rgba, "RGBA").save(out, "PNG"); return out
    with Image.open(raw) as im:
        im.convert("RGBA").save(out, "PNG")
    return out


def cut(pic, sheet=None, out_dir=None, fid=""):
    """Cut a sheet picture by halves into its four fields: each field checked, enlarged where it runs
    and written keyed as a PNG with alpha in out_dir under its field name. Returns {ok, faults,
    fields: [{name, file, ok, faults, shares}], pic, sheet, kind, ground}; a field that fails is still
    written (its fault is named), and nothing here raises for a bad picture."""
    sheet = sheet or {}
    kind = str(sheet.get("kind") or "figure"); ground = str(sheet.get("ground") or "green")
    sid = _sid(sheet) or "sheet"
    spec = sheet.get("fields") or [{"name": n} for n in ("front", "three", "side", "back")]
    names = [str(f.get("name") or f"field{i + 1}") if isinstance(f, dict) else str(f) for i, f in enumerate(spec)]
    pic = str(pic)
    try:
        from PIL import Image
        with Image.open(pic) as im:
            im.load(); size = im.size; whole = im.convert("RGB")
    except Exception as e:
        log(f"a painted sheet could not be read ({scrub(e)[:100]})", "WARN", _ep(fid))
        return {"ok": False, "faults": ["the sheet picture could not be read."], "fields": [], "pic": pic, "sheet": sid, "kind": kind, "ground": ground}
    folder = str(out_dir or os.path.dirname(os.path.abspath(pic))); os.makedirs(folder, exist_ok=True)
    w, h = size; mx, my = w // 2, h // 2
    boxes = [(0, 0, mx, my), (mx, 0, w, my), (0, my, mx, h), (mx, my, w, h)]
    ep = _ep(fid); records, faults_all = [], []
    import numpy as np
    for i, box in enumerate(boxes):
        name = names[i] if i < len(names) else f"field{i + 1}"
        crop = whole.crop(box); rgb = np.array(crop)
        faults, info = _checks(rgb, name, kind, ground)
        raw = os.path.join(folder, f".{_slug(sid)}_{_slug(name)}.raw.png"); crop.save(raw)
        _enlarge(raw, ep)
        final = os.path.join(folder, field_name(ep, sid, name)); _keyed(raw, ground, kind, final, ep)
        try: os.remove(raw)
        except OSError: pass
        records.append(dict({"name": name, "file": final, "ok": not faults, "faults": faults}, **info)); faults_all += faults
    return {"ok": not faults_all and len(records) == 4, "faults": faults_all, "fields": records, "pic": pic, "sheet": sid, "kind": kind, "ground": ground}


# ------------------------------------------------------------------ points

def _detect_ground(path):
    try:
        import numpy as np
        from PIL import Image
        with Image.open(path) as im:
            rgb = np.array(im.convert("RGB"))
        shares = {g: float(_ground_mask(rgb, g).mean()) for g in ("green", "magenta")}
        best = max(shares, key=shares.get); return best if shares[best] > 0.4 else "none"
    except Exception:
        return "none"


def _body(path, ground):
    """(body mask, width, height) of a field picture: its alpha where it was keyed, else all that is
    not its ground."""
    import numpy as np
    from PIL import Image
    with Image.open(path) as im:
        w, h = im.size; arr = np.array(im)
    if arr.ndim == 3 and arr.shape[2] == 4 and int(arr[:, :, 3].min()) < 250:
        return arr[:, :, 3] > 128, w, h
    rgb = arr[:, :, :3]
    if ground in ("green", "magenta"):
        return ~_ground_mask(rgb, ground), w, h
    return np.ones((h, w), bool), w, h


def _pt(v):
    if isinstance(v, (list, tuple)) and len(v) >= 2:
        x, y = v[0], v[1]
    elif isinstance(v, dict):
        x, y = v.get("x", v.get("X")), v.get("y", v.get("Y"))
    else:
        return None
    try:
        x, y = float(x), float(y)
    except (TypeError, ValueError):
        return None
    return [round(x, 4), round(y, 4)] if math.isfinite(x) and math.isfinite(y) and 0 <= x <= 1 and 0 <= y <= 1 else None


def _lid(v, *keys):
    if isinstance(v, dict):
        for k in keys:
            if v.get(k) is not None:
                return _pt(v[k])
    return None


def _eye(v):
    if not isinstance(v, dict):
        return None
    up = _lid(v, "upper", "upper_lid", "up", "top"); low = _lid(v, "lower", "lower_lid", "low", "bottom")
    return {"upper": up, "lower": low} if up and low else None


def _mouth(v):
    if isinstance(v, dict):
        def pick(*keys):
            for k in keys:
                if v.get(k) is not None:
                    try: return float(v[k])
                    except (TypeError, ValueError): return None
            return None
        vals = [pick("x0", "x_min", "left", "min_x"), pick("y0", "y_min", "top", "min_y"),
                pick("x1", "x_max", "right", "max_x"), pick("y1", "y_max", "bottom", "max_y")]
    elif isinstance(v, (list, tuple)) and len(v) == 4:
        try: vals = [float(x) for x in v]
        except (TypeError, ValueError): return None
    elif isinstance(v, (list, tuple)) and len(v) == 2 and all(_pt(p) for p in v):
        a, b = _pt(v[0]), _pt(v[1]); vals = [a[0], a[1], b[0], b[1]]
    else:
        return None
    if any(x is None or not math.isfinite(x) or not 0 <= x <= 1 for x in vals) or not (vals[0] < vals[2] and vals[1] < vals[3]):
        return None
    return {"x0": vals[0], "y0": vals[1], "x1": vals[2], "y1": vals[3]}


def _clean(ans, path, kind, ground):
    """The measured points that pass the checks, and only those: every kept point lies in the figure's
    body, the eyes lie above the mouth, the mouth above the chest, and the hair touches the head."""
    import cv2, numpy as np
    out = {}
    if not isinstance(ans, dict):
        return out
    try:
        body, w, h = _body(path, ground)
    except Exception:
        return out
    k = max(3, (round(min(w, h) * 0.01) | 1))
    dil = cv2.dilate(np.uint8(body), np.ones((k, k), np.uint8)) > 0
    def inside(p):
        if not p: return False
        x, y = min(w - 1, max(0, round(p[0] * (w - 1)))), min(h - 1, max(0, round(p[1] * (h - 1))))
        return bool(dil[y, x])
    mouth = _mouth(ans.get("mouth"))
    if mouth:
        centre = [(mouth["x0"] + mouth["x1"]) / 2, (mouth["y0"] + mouth["y1"]) / 2]
        corners = [[mouth["x0"], mouth["y0"]], [mouth["x1"], mouth["y0"]], [mouth["x0"], mouth["y1"]], [mouth["x1"], mouth["y1"]]]
        if inside(centre) and sum(inside(c) for c in corners) >= 3:
            out["mouth"] = mouth
        else:
            mouth = None
    else:
        mouth = None
    eyes_raw = ans.get("eyes") if isinstance(ans.get("eyes"), dict) else {}
    eyes = {}
    for side in ("left", "right"):
        e = _eye(eyes_raw.get(side))
        if e is None:      # flat keys the looker may have used instead
            e = _eye({"upper": ans.get(f"{side}_eye_upper") or ans.get(f"eye_{side}_upper"),
                      "lower": ans.get(f"{side}_eye_lower") or ans.get(f"eye_{side}_lower")})
        if e is None or not (inside(e["upper"]) and inside(e["lower"])):
            continue
        if mouth and not ((e["upper"][1] + e["lower"][1]) / 2 < mouth["y0"]):
            continue
        eyes[side] = e
    if eyes:
        out["eyes"] = eyes
    chest = _pt(ans.get("chest"))
    if chest and inside(chest) and (not mouth or chest[1] > mouth["y1"]):
        out["chest"] = chest
    hair = ans.get("hair")
    if isinstance(hair, (list, tuple)) and 3 <= len(hair) <= 14:
        pts = [_pt(p) for p in hair]
        if all(pts):
            ys, _xs = np.where(body)
            if len(ys):
                zone = float(ys.min()) + 0.4 * (float(ys.max()) - float(ys.min()) + 1)
                if any(inside(p) and p[1] * (h - 1) <= zone for p in pts):
                    out["hair"] = pts
    if kind in ("figure", "faces") and isinstance(ans.get("same"), bool):
        out["same"] = ans["same"]
    return out


def _images(paths):
    out = []
    for p in paths:
        with open(p, "rb") as f:
            raw = f.read()
        mime = "image/png" if str(p).lower().endswith(".png") else "image/jpeg"
        out.append((mime, base64.b64encode(raw).decode("ascii")))
    return out


def _ask(look, system, prompt, images, episode):
    if look is not None:
        for fn in (lambda: look(system, prompt, images, episode=episode), lambda: look(system, prompt, images),
                   lambda: look(prompt, images), lambda: look(images)):
            try:
                return fn()
            except TypeError:
                continue
        return None
    from whatifs import models as M
    try:
        return M.ask_vision(system, prompt, images, episode=episode or None)
    except Exception as e:
        log(f"the painted sheet points were not asked ({scrub(e)[:120]})", "WARN", str(episode or "")); return None


def _parsed(ans):
    if isinstance(ans, str):
        try:
            v = json.loads(ans)
            return v if isinstance(v, dict) else None
        except Exception:
            return None
    return ans if isinstance(ans, dict) else None


def points(field, kind="figure", ground=None, look=None, episode=None):
    """Measure one field's points in ONE ask of the reading model (models.ask_vision, the door the
    looks use): eyes (each upper and lower lid middle), mouth (box), chest (point), hair (polygon of
    at most 14), all parts of 1. What fails the checks is left out, never guessed. Returns only the
    points that passed (and "same" where the answer gave it for a figure or faces)."""
    if isinstance(field, dict):
        path = str(field.get("file") or field.get("path") or ""); kind = str(field.get("kind") or kind)
        if ground is None: ground = field.get("ground")
    else:
        path = str(field)
    if ground is None:
        ground = _detect_ground(path)
    prompt = ("PAINTED SHEET POINTS. This picture is one field of a painted sheet. All coordinates are parts of 1: "
              "x from the left edge, y from the top edge, each from 0 to 1. Answer with JSON only in exactly this shape: "
              '{"eyes": {"left": {"upper": [x, y], "lower": [x, y]}, "right": {"upper": [x, y], "lower": [x, y]}}, '
              '"mouth": {"x0": 0, "y0": 0, "x1": 0, "y1": 0}, "chest": [x, y], "hair": [[x, y], ...]}. '
              "Each eye's upper is the middle of its upper lid and its lower the middle of its lower lid; the mouth is a box; "
              "the hair is a polygon of at most 14 points around the hair.")
    if kind in ("figure", "faces"):
        prompt += ' Also answer "same": true or false - is it the same being in every field of its sheet?'
    try:
        images = _images([path])
    except OSError as e:
        log(f"a painted field could not be read for its points ({scrub(e)[:100]})", "WARN", str(episode or "")); return {}
    return _clean(_parsed(_ask(look, POINTS_SYSTEM, prompt, images, episode)), path, kind, ground)


def _points_sheet(field_files, sheet, look, episode):
    """ONE ask with the sheet's four field pictures: the points of each field and "same" (the same
    being in all four). Returns ([cleaned points x4], same or None)."""
    kind, ground = str(sheet.get("kind") or "figure"), str(sheet.get("ground") or "green")
    prompt = ("PAINTED SHEET POINTS. The four pictures are the four fields of one painted sheet, in order. "
              "All coordinates are parts of 1 within their own picture: x from the left edge, y from the top edge. "
              'Answer with JSON only: {"fields": [{"eyes": {"left": {"upper": [x, y], "lower": [x, y]}, "right": '
              '{"upper": [x, y], "lower": [x, y]}}, "mouth": {"x0": 0, "y0": 0, "x1": 0, "y1": 0}, "chest": [x, y], '
              '"hair": [[x, y], ...]}, ...], "same": true or false}. "same" is true only if it is the same being in all four pictures. '
              "Each eye's upper is the middle of its upper lid and its lower the middle of its lower lid; the mouth is a box; "
              "the hair is a polygon of at most 14 points around the hair.")
    try:
        images = _images(field_files)
    except OSError:
        return [{} for _ in field_files], None
    ans = _parsed(_ask(look, POINTS_SYSTEM, prompt, images, episode))
    if not isinstance(ans, dict):
        return [{} for _ in field_files], None
    same = ans.get("same") if isinstance(ans.get("same"), bool) else None
    raw = ans.get("fields") or ans.get("points") or []
    cleaned = []
    for i, path in enumerate(field_files):
        one = raw[i] if isinstance(raw, list) and i < len(raw) else {}
        cleaned.append(_clean(one, path, kind, ground))
    return cleaned, same


# ------------------------------------------------------------------ the sheet, whole

def sheet_ready(fid, sheet, wd=None, buy=None, pays=None, look=None, vision=None):
    """Buy a sheet, cut and check it, and (for a figure or faces) measure its points and ask whether
    it is the same being in all four fields. A sheet that fails the cut checks or "same" is ordered
    ONCE more with one sentence added that names the fault; then it is given up. Returns {ready,
    fault, sheet_file, fields, points, same, used, inr}: ready False means the caller goes the stage
    way. Never raises, never stops a film. A ready record's "used" names are the field files kept in the
    store: put them in script["skins"]["used"] and skins.lay (comicstage, on the drawing machines) lays
    them in <stage>/painted, as a painted place travels."""
    look = look if look is not None else vision
    ep, sid = _ep(fid), _sid(sheet)
    kind = str(sheet.get("kind") or "") if isinstance(sheet, dict) else ""
    ground = str(sheet.get("ground") or "") if isinstance(sheet, dict) else ""
    fields = sheet.get("fields") if isinstance(sheet, dict) else None
    if kind not in SHEET_KINDS or ground not in ("green", "magenta", "none") or not isinstance(fields, list) or len(fields) != 4 or not sid:
        fault = "the painted sheet order itself is not whole, so nothing was bought."
        return {"ready": False, "fault": fault, "sheet_file": None, "fields": [], "points": None, "same": None, "used": [], "inr": 0.0}
    folder = _wd(fid, wd); fault, spent, last = "", 0.0, {}
    for attempt in range(2):
        trial = dict(sheet)
        if fault:
            trial["text"] = f"{str(sheet.get('text') or '').strip()} {fault}"
        path = buy_sheet(fid, trial, folder, buy=buy, pays=pays, force=attempt > 0)
        if not path:
            return {"ready": False, "fault": f"the painted sheet {sid} was not bought: the seller or the money stop said no.",
                    "sheet_file": None, "fields": last.get("fields") or [], "points": last.get("points"), "same": last.get("same"),
                    "used": [], "inr": round(spent, 2)}
        spent += sheet_inr()
        last = cut(path, sheet, os.path.join(folder, "fields"), fid=ep)
        if last["faults"]:
            fault = last["faults"][0]
            if attempt == 0:
                continue
            break
        points_list, same = None, None
        if kind in ("figure", "faces"):
            points_list, same = _points_sheet([f["file"] for f in last["fields"]], sheet, look, ep)
            if same is not True:
                fault = ("the four fields do not show the same being." if same is False else
                         "the look gave no answer on whether the four fields show the same being.")
                last.update(points=points_list, same=same)
                if attempt == 0:
                    continue
                break
        from whatifs import skins as SK
        used = []
        for f in last["fields"]:
            name = os.path.basename(f["file"]); used.append(name)
            try:
                SK._keep(name, f["file"])
            except Exception:
                pass
        return {"ready": True, "fault": "", "sheet_file": path, "fields": last["fields"], "points": points_list,
                "same": same, "used": used, "inr": round(spent, 2)}
    return {"ready": False, "fault": fault, "sheet_file": last.get("pic"), "fields": last.get("fields") or [],
            "points": last.get("points"), "same": last.get("same"), "used": [], "inr": round(spent, 2)}
