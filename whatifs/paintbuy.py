"""PAINTED SHEETS: buy one wide picture of a sheet's fields through the sellers door, cut it by its layout, check and key each field, and measure its points; a bad sheet is ordered once more, then given up. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import base64, json, math, os, re

from whatifs.core import S, WORK, log, scrub

KIND = "pic_google_wide2k"               # the seller kind a sheet is bought with by default (cell PAINT_SHEET_KIND; sellers / samplekinds)
FALLBACK_KIND = "pic_google_wide"        # the 1K wide kind: the way back when the seller refuses the size
SHEET_KINDS = ("figure", "faces", "place", "things", "move", "back")
FIGURE_KINDS = ("figure", "faces", "move", "back")   # the kinds whose fields carry a figure to measure (body, stand, points, same being)
LAYOUTS = {"row": (4, 1), "grid": (2, 2), "six": (3, 2)}   # (columns, rows) of a sheet's fields, by its "layout"
REF_SENTENCE = "exactly this character, same face, armour or clothes, colours and proportions"
INDEX = "painted_index.json"             # in a film's sheet folder: which sheet of which being was bought first, and its cut fields
EDGES_MIN, GROUND_MIN, GROUND_MAX, BODY_MIN = 0.97, 0.25, 0.92, 0.85
WIDE_MIN = 1920                          # a non-figure field narrower than this is enlarged (storylarge), as a skin is
FIG_MIN = 1300                           # a figure field is enlarged until the sheet's tallest figure is at least this many points high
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
    """The kind a sheet is bought with: the cell PAINT_SHEET_KIND when it names a kind of the sellers'
    table, else the default above (pic_google_wide2k); the 1K kind is the way back (buy_sheet)."""
    try:
        from whatifs import samplekinds as SK
        k = str(S("PAINT_SHEET_KIND", str) or "").strip()
        return k if k in SK.KINDS else KIND
    except Exception:
        return KIND


def sheet_inr():
    """One sheet at today's price: the kind in use at its bound (sellers.usd, as a picture is counted)."""
    try:
        from whatifs import sellers as SL
        return float(SL.usd(_seller_kind())) * S("USD_INR", float)
    except Exception:
        return 0.0


def _of(sheet):
    """The being (or place) a sheet is of: its "of" (paintplan's word), or "being" where a caller used that."""
    if not isinstance(sheet, dict):
        return ""
    return str(sheet.get("of") or sheet.get("being") or "").strip()


def _index_read(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _remember(folder, ep, sheet, fields):
    """Write down, in the sheet folder, that this sheet was bought for its being and where its cut fields
    lie, in buying order: the first sheet of a being is the reference for every later one (buy_sheet)."""
    sid, of = _sid(sheet), _of(sheet)
    if not sid or not of or not fields:
        return
    try:
        os.makedirs(folder, exist_ok=True); path = os.path.join(folder, INDEX)
        d = _index_read(path)
        d[sid] = {"of": of, "kind": str(sheet.get("kind") or ""), "ep": str(ep or ""),
                  "fields": [{"name": str(f.get("name") or ""), "file": str(f.get("file") or "")}
                             for f in fields if isinstance(f, dict) and f.get("file")]}
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(d, f)
        os.replace(tmp, path)
    except Exception:
        pass


def _ref_field(folder, sheet, refs=(), ep=""):
    """ONE reference picture for this sheet, as the seller door takes them (comicfilm.buy hands its
    people's pictures as refs): a handed-in reference first (the refs argument, then the sheet's own
    "ref" / "reference" / "refs"), else the first cut field of the first sheet bought for the same
    being in this folder (its index, accepted sheets of this film only). None = this is the first."""
    if refs:
        one = refs[0] if isinstance(refs, (list, tuple)) else refs
        if one:
            return one
    if isinstance(sheet, dict):
        for key in ("ref", "reference"):
            if sheet.get(key):
                return sheet[key]
        own = sheet.get("refs")
        if isinstance(own, (list, tuple)) and own and own[0]:
            return own[0]
        if isinstance(own, str) and own:
            return own
    of, sid, cur_ep = _of(sheet), _sid(sheet), _ep(ep)
    if not of:
        return None
    for osid, ent in _index_read(os.path.join(folder, INDEX)).items():
        if osid == sid or not isinstance(ent, dict) or str(ent.get("of") or "").strip().lower() != of.lower():
            continue
        ent_ep = str(ent.get("ep") or "").strip()
        if cur_ep and ent_ep and ent_ep != cur_ep:
            continue
        for f in ent.get("fields") or []:
            fp = str(f.get("file") or "") if isinstance(f, dict) else ""
            if fp and os.path.exists(fp):
                return fp
        break
    return None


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


def buy_sheet(fid, sheet, wd=None, buy=None, pays=None, force=False, refs=(), paper=None, skip_pays=False, before_full=None):
    """ONE sheet bought through the sellers door (cell PAINT_SHEET_KIND, pic_google_wide2k by default;
    the 1K wide kind is tried once when the seller refuses the size and nothing was billed), kept by film
    and sheet id in Drive (skins._keep/_fetch) so it is never bought twice. A later sheet of a being is
    ordered with ONE cut field of its first sheet as the reference picture (refs, as comicfilm.buy hands
    them to sellers.buy) and the sentence naming exactly this character; the first sheet of a being
    carries no reference. The money stop is asked before the seller, as for a painted place. Returns
    the file, or None when nothing was bought (the caller goes the stage way; this never stops a film)."""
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
    slot = f"{ep}|sheet|{sid}|{int(bool(force))}"
    p_obj = paper if isinstance(paper, dict) else _paper(fid)
    use_later, SL = False, None
    if buy is None and S("PICTURE_HALF_PRICE_ON", bool):
        from whatifs import sellers as SL
        use_later = SL.pic_later_active(slot, p_obj)
    if not skip_pays and not (use_later and SL.pic_known(slot)):
        if not _pays(fid, sheet_inr(), pays):
            log(f"no painted sheet is bought for {sid}: the money stop said no", "WARN", ep); return None
    ref = _ref_field(folder, sheet, refs, ep=ep)
    refs_list = [ref] if ref else []
    if ref and REF_SENTENCE not in text:
        text = f"{text} Use the reference picture: {REF_SENTENCE}."
    kind = _seller_kind()
    kinds = [kind] + ([FALLBACK_KIND] if kind != FALLBACK_KIND else [])
    err = None
    for k in kinds:
        try:
            if buy is not None:
                try:
                    buy(k, text, ep, dest, refs=refs_list)
                except TypeError:
                    buy(k, text, ep, dest)
            elif use_later:
                SL.picture_later(k, text, ep, dest, name=name, refs=refs_list, slot=slot, p=p_obj, before_full=before_full)
            else:
                from whatifs import sellers as SL
                SL.buy(k, text, ep, dest, refs=refs_list)
        except Exception as e:
            if SL is not None and isinstance(e, SL.PictureLater):
                raise
            err = e
            try:
                if os.path.exists(dest): os.remove(dest)
            except OSError:
                pass
            if type(e).__name__ in ("Unsettled", "Refused", "Declined") or k == kinds[-1]:
                break
            log(f"the painted sheet {name} was refused as {k} ({scrub(e)[:100]}): the 1K kind is tried", "WARN", ep)
            continue
        err = None
        break
    if err is not None:
        log(f"the painted sheet {name} was not drawn ({scrub(err)[:120]}): the stage way is taken", "WARN", ep)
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


def _rim_bad(line):
    """Is one rim row or column the ground colour or a separator: at least half its dots ground-coloured (green or magenta), or nine tenths of it one flat colour (a separator line)?"""
    import numpy as np
    a = np.asarray(line)
    if a.ndim != 2 or not len(a) or a.shape[1] < 3:
        return False
    ai = a[:, :3].astype(np.int16); r, g, b = ai[:, 0], ai[:, 1], ai[:, 2]
    if float((((g - np.maximum(r, b) > 70) & (g > 45)).mean())) >= 0.5:
        return True
    if float((((np.minimum(r, b) - g > 70) & (np.minimum(r, b) > 45)).mean())) >= 0.5:
        return True
    _v, counts = np.unique(ai.reshape(-1, 3), axis=0, return_counts=True)
    return float(counts.max() / len(ai)) >= 0.9


def _trim_place(rgb):
    """A place field trimmed inward until no rim row or column is the ground colour or a separator, at most 2 percent a side; still bad there, the field is not usable. Returns (trimmed, faults)."""
    import numpy as np
    out = np.asarray(rgb); faults = []
    if out.ndim != 3 or out.shape[0] < 3 or out.shape[1] < 3:
        return out, faults
    sides = (("top", 0), ("bottom", 1), ("left", 2), ("right", 3))
    trimmed = {name: 0 for name, _k in sides}
    for name, kind in sides:
        limit = int(0.02 * (out.shape[0] if kind < 2 else out.shape[1]))
        while trimmed[name] < limit and out.shape[0] > 2 and out.shape[1] > 2:
            line = out[0] if kind == 0 else out[-1] if kind == 1 else out[:, 0] if kind == 2 else out[:, -1]
            if not _rim_bad(line):
                break
            out = out[1:] if kind == 0 else out[:-1] if kind == 1 else out[:, 1:] if kind == 2 else out[:, :-1]
            trimmed[name] += 1
        line = out[0] if kind == 0 else out[-1] if kind == 1 else out[:, 0] if kind == 2 else out[:, -1]
        if _rim_bad(line):
            faults.append(f"the place field is not usable: its {name} rim is still the ground colour or a separator after trimming {trimmed[name]} row(s) or column(s) (at most 2 percent a side).")
    return out, faults


def _checks(rgb, name, kind, ground):
    """A field's faults as sentences ("" list = it passes): for a green or magenta ground the four outer
    edges are ground, the ground is 25 to 92 percent, and the figure is one body of at least 85 percent
    of all that is not ground; for a place, no flat ground and not nearly black. A figure field also
    records its figure: "body" the box of its largest piece as parts of the field and "stand" its
    lowest point (the box's bottom), so a row or six sheet keeps every pose's size and footing."""
    import cv2, numpy as np
    faults, info = [], {"body": None, "stand": None}
    h, w = rgb.shape[:2]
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
        if n > 1:
            comp = st[1 + int(st[1:, cv2.CC_STAT_AREA].argmax())]
            x0, y0, bw, bh = (int(comp[cv2.CC_STAT_LEFT]), int(comp[cv2.CC_STAT_TOP]),
                              int(comp[cv2.CC_STAT_WIDTH]), int(comp[cv2.CC_STAT_HEIGHT]))
            info["body"] = [round(x0 / w, 4), round(y0 / h, 4), round((x0 + bw) / w, 4), round((y0 + bh) / h, 4)]
            info["stand"] = info["body"][3]
            info["_box_px"] = [x0, y0, x0 + bw, y0 + bh]
        if largest / total < BODY_MIN:
            faults.append(f"the figure in field '{name}' is broken into pieces and is not one body.")
    return faults, info


def _enlarge(path, ep="", do=True):
    """A field made fine by storylarge where cut says it must be (only where it runs: offline nothing
    is enlarged by itself), as a kept skin is made finer; the enlarger keeps the field's own shape,
    never stretching it; a broken enlarger stops nothing."""
    if not do:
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


def _defaults(layout):
    return {"grid": ["front", "three", "side", "back"], "row": ["front", "three", "side", "back"],
            "six": [f"field{i + 1}" for i in range(6)]}.get(layout, ["front", "three", "side", "back"])


def cut(pic, sheet=None, out_dir=None, fid=""):
    """Cut a sheet picture by its layout into equal fields ("row" four side by side, each a quarter of
    the width and the full height; "grid" 2 by 2, the sheet's default; "six" 3 by 2): each field
    checked as a field always is, enlarged where it runs and written keyed as a PNG with alpha in
    out_dir under its field name. A figure sheet is enlarged as one sheet (storylarge on every field
    when its tallest figure is under FIG_MIN points high, so a kneeling figure keeps its smaller
    size: the scale comes from the sheet, never from one box) and no field is ever stretched. Each
    figure field records "body" and "stand"; a move sheet (kind "move" or layout "six") also carries
    one "ground_line" in every field and at the top: the median stand of its standing fields (those
    at least 80 percent as tall as its tallest figure). Returns {ok, faults, fields: [{name, file,
    ok, faults, shares, body, stand}], pic, sheet, kind, ground, layout, ground_line}; a field that
    fails is still written (its fault is named), and nothing here raises for a bad picture."""
    sheet = sheet or {}
    kind = str(sheet.get("kind") or "figure"); ground = str(sheet.get("ground") or "green")
    layout = str(sheet.get("layout") or "grid").lower()
    if layout not in LAYOUTS:
        layout = "grid"
    cols, rows = LAYOUTS[layout]; expected = cols * rows
    sid = _sid(sheet) or "sheet"
    spec = sheet.get("fields") or []
    defaults = _defaults(layout)
    names = [(str(f.get("name") or "") if isinstance(f, dict) else str(f)) or (defaults[i] if i < len(defaults) else f"field{i + 1}")
             for i, f in enumerate(spec)]
    names += [defaults[i] if i < len(defaults) else f"field{i + 1}" for i in range(len(names), expected)]
    pic = str(pic)
    try:
        from PIL import Image
        with Image.open(pic) as im:
            im.load(); size = im.size; whole = im.convert("RGB")
    except Exception as e:
        log(f"a painted sheet could not be read ({scrub(e)[:100]})", "WARN", _ep(fid))
        return {"ok": False, "faults": ["the sheet picture could not be read."], "fields": [], "pic": pic, "sheet": sid,
                "kind": kind, "ground": ground, "layout": layout, "ground_line": None}
    folder = str(out_dir or os.path.dirname(os.path.abspath(pic))); os.makedirs(folder, exist_ok=True)
    w, h = size
    xs = [round(i * w / cols) for i in range(cols + 1)]; ys = [round(i * h / rows) for i in range(rows + 1)]
    boxes = [(xs[c], ys[r], xs[c + 1], ys[r + 1]) for r in range(rows) for c in range(cols)]
    ep = _ep(fid); faults_all = []
    import numpy as np
    staged = []
    for i, box in enumerate(boxes):
        name = names[i]
        crop = whole.crop(box); rgb = np.array(crop)
        trim_faults = []
        if kind == "place" and on():      # a place field is trimmed of the green ground and separator at its rim before it is checked or kept (PAINTED_ON FALSE: cut exactly as before)
            rgb, trim_faults = _trim_place(rgb)
            from PIL import Image as _Im
            crop = _Im.fromarray(np.ascontiguousarray(rgb))
        faults, info = _checks(rgb, name, kind, ground)
        faults = trim_faults + faults
        raw = os.path.join(folder, f".{_slug(sid)}_{_slug(name)}.raw.png"); crop.save(raw)
        staged.append((name, box, raw, faults, info)); faults_all += faults
    heights = []
    for _name, _box, _raw, _faults, info in staged:
        px = info.get("_box_px")
        heights.append(float(px[3] - px[1]) if px else 0.0)
    if kind in FIGURE_KINDS:
        do = [bool(heights) and max(heights) < FIG_MIN] * len(staged)
    else:
        do = [(box[2] - box[0]) < WIDE_MIN for _n, box, _r, _f, _i in staged]
    is_move = kind == "move" or layout == "six"
    line = None
    if is_move:
        measured = [(float(info["_box_px"][3]) / float(box[3] - box[1]), heights[i])
                    for i, (_n, box, _r, _f, info) in enumerate(staged) if info.get("_box_px")]
        if measured:
            top = max(hh for _s, hh in measured)
            standing = sorted(s for s, hh in measured if top and hh >= 0.8 * top)
            if standing:
                mid = len(standing) // 2
                line = round(standing[mid] if len(standing) % 2 else (standing[mid - 1] + standing[mid]) / 2, 4)
    records = []
    for (name, _box, raw, faults, info), enlarge in zip(staged, do):
        _enlarge(raw, ep, do=enlarge)
        final = os.path.join(folder, field_name(ep, sid, name)); _keyed(raw, ground, kind, final, ep)
        try: os.remove(raw)
        except OSError: pass
        shown = {k: v for k, v in info.items() if not k.startswith("_")}
        rec = dict({"name": name, "file": final, "ok": not faults, "faults": faults}, **shown)
        rec.setdefault("body", None); rec.setdefault("stand", None)
        if is_move:
            rec["ground_line"] = line
        records.append(rec)
    out = {"ok": not faults_all and len(records) == expected, "faults": faults_all, "fields": records,
           "pic": pic, "sheet": sid, "kind": kind, "ground": ground, "layout": layout, "ground_line": line}
    if out["ok"]:
        _remember(folder, ep, sheet, records)
    return out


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
            # the hand-in's measured-mouth check (skins.mouth_fault): without it the face is still
            # used, but no mouth point leaves here, so it is never a speaking one
            try:
                from PIL import Image as _Im
                from whatifs import skins as SK
                with _Im.open(path) as im:
                    pic = im.convert("RGBA").copy()
                fault = SK.mouth_fault({"mouth": mouth}, pic)
            except Exception:
                fault = ""
            if fault:
                mouth = None
            else:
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
    if kind in FIGURE_KINDS and isinstance(ans.get("same"), bool):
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
    if kind in FIGURE_KINDS:
        prompt += ' Also answer "same": true or false - is it the same being in every field of its sheet?'
    try:
        images = _images([path])
    except OSError as e:
        log(f"a painted field could not be read for its points ({scrub(e)[:100]})", "WARN", str(episode or "")); return {}
    return _clean(_parsed(_ask(look, POINTS_SYSTEM, prompt, images, episode)), path, kind, ground)


def _points_sheet(field_files, sheet, look, episode):
    """ONE ask with the sheet's field pictures: the points of each field and "same" (the same
    being in every field). Returns ([cleaned points, one a field], same or None)."""
    kind, ground = str(sheet.get("kind") or "figure"), str(sheet.get("ground") or "green")
    n = len(field_files)
    prompt = (f"PAINTED SHEET POINTS. The {n} pictures are the fields of one painted sheet, in order. "
              "All coordinates are parts of 1 within their own picture: x from the left edge, y from the top edge. "
              'Answer with JSON only: {"fields": [{"eyes": {"left": {"upper": [x, y], "lower": [x, y]}, "right": '
              '{"upper": [x, y], "lower": [x, y]}}, "mouth": {"x0": 0, "y0": 0, "x1": 0, "y1": 0}, "chest": [x, y], '
              f'"hair": [[x, y], ...]}}, ...], "same": true or false}}. "same" is true only if it is the same being in all {n} pictures. '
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

def sheet_ready(fid, sheet, wd=None, buy=None, pays=None, look=None, vision=None, refs=(), paper=None, skip_pays=False, before_full=None, defer_retry=None):
    """Buy a sheet (its first sheet of a being first: every later sheet of it is ordered with one cut
    field of the first as its reference picture, see buy_sheet), cut and check it by its layout, and
    (for a figure, faces, back or move sheet) measure its points and ask whether it is the same being
    in every field. A sheet that fails the cut checks or "same" is ordered ONCE more with one
    sentence added that names the fault; then it is given up. Returns {ready, fault, sheet_file,
    fields, points, same, used, inr, layout, ground_line}: ready False means the caller goes the
    stage way. Never raises, never stops a film. A ready record's "used" names are the field files
    kept in the store: put them in script["skins"]["used"] and skins.lay (comicstage, on the drawing
    machines) lays them in <stage>/painted, as a painted place travels."""
    look = look if look is not None else vision
    ep, sid = _ep(fid), _sid(sheet)
    kind = str(sheet.get("kind") or "") if isinstance(sheet, dict) else ""
    ground = str(sheet.get("ground") or "") if isinstance(sheet, dict) else ""
    layout = str(sheet.get("layout") or "grid").lower() if isinstance(sheet, dict) else "grid"
    fields = sheet.get("fields") if isinstance(sheet, dict) else None
    expected = LAYOUTS.get(layout, (0, 0))[0] * LAYOUTS.get(layout, (0, 0))[1]
    if kind not in SHEET_KINDS or ground not in ("green", "magenta", "none") or layout not in LAYOUTS or not isinstance(fields, list) or len(fields) != expected or not sid:
        fault = "the painted sheet order itself is not whole, so nothing was bought."
        return {"ready": False, "fault": fault, "sheet_file": None, "fields": [], "points": None, "same": None, "used": [], "inr": 0.0,
                "layout": layout if layout in LAYOUTS else "grid", "ground_line": None}
    folder = _wd(fid, wd); fault, spent, last = "", 0.0, {}
    use_batch = buy is None and S("PICTURE_HALF_PRICE_ON", bool)
    for attempt in range(2):
        if use_batch and attempt == 0:
            from whatifs import sellers as _SL
            if _SL.pic_known(f"{ep}|sheet|{sid}|1"):
                continue
        trial = dict(sheet)
        if fault:
            trial["text"] = f"{str(sheet.get('text') or '').strip()} {fault}"
        path = buy_sheet(fid, trial, folder, buy=buy, pays=pays, force=attempt > 0, refs=refs,
                         paper=paper, skip_pays=skip_pays, before_full=before_full)
        if not path:
            return {"ready": False, "fault": f"the painted sheet {sid} was not bought: the seller or the money stop said no.",
                    "sheet_file": None, "fields": last.get("fields") or [], "points": last.get("points"), "same": last.get("same"),
                    "used": [], "inr": round(spent, 2), "layout": layout, "ground_line": last.get("ground_line")}
        if use_batch:
            from whatifs import sellers as _SL
            spent += (_SL.booked_inr() if _SL.booked_inr() is not None else sheet_inr())
        else:
            spent += sheet_inr()
        last = cut(path, sheet, os.path.join(folder, "fields"), fid=ep)
        if last["faults"]:
            fault = last["faults"][0]
            if attempt == 0:
                if use_batch:
                    try:
                        if os.path.exists(path): os.remove(path)
                    except OSError:
                        pass
                if defer_retry is not None:
                    retry_trial = dict(sheet)
                    retry_trial["text"] = f"{str(sheet.get('text') or '').strip()} {fault}"
                    defer_retry.append((sheet, retry_trial, 1, fault))
                    return None
                continue
            break
        points_list, same = None, None
        if kind in FIGURE_KINDS:
            if pays is not None:
                from whatifs import storyrun as STR
                if not _pays(fid, float(STR.look_inr()), pays):
                    fault = f"the painted sheet {sid} could not be measured: the money stop said no."
                    last.update(points=None, same=None)
                    break
            points_list, same = _points_sheet([f["file"] for f in last["fields"]], sheet, look, ep)
            if same is not True:
                fault = (f"the {expected} fields do not show the same being." if same is False else
                         f"the look gave no answer on whether the {expected} fields show the same being.")
                last.update(points=points_list, same=same)
                if attempt == 0:
                    if use_batch:
                        try:
                            if os.path.exists(path): os.remove(path)
                        except OSError:
                            pass
                    if defer_retry is not None:
                        retry_trial = dict(sheet)
                        retry_trial["text"] = f"{str(sheet.get('text') or '').strip()} {fault}"
                        defer_retry.append((sheet, retry_trial, 1, fault))
                        return None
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
        _remember(folder, ep, sheet, last["fields"])
        return {"ready": True, "fault": "", "sheet_file": path, "fields": last["fields"], "points": points_list,
                "same": same, "used": used, "inr": round(spent, 2), "layout": layout, "ground_line": last.get("ground_line")}
    return {"ready": False, "fault": fault, "sheet_file": last.get("pic"), "fields": last.get("fields") or [],
            "points": last.get("points"), "same": last.get("same"), "used": [], "inr": round(spent, 2),
            "layout": layout, "ground_line": last.get("ground_line")}
