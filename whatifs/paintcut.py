"""UPRIGHT SHORTS FROM A PAINTED FILM: the wide painted shots recomposed at 1080 x 1920 by code, never cropped. See docs/CURRENT/SYSTEM.md."""
# upright(plans, shots, fields, first, last): plans/shots are a painted film's (script["painted"], a plan may be a list of cuts),
# fields is {name: {"pic", points}}, first/last are shot indices, last excluded. The return is new paintshot plans at 1080x1920, 30 fps.
from __future__ import annotations
import copy, os, subprocess

from whatifs import paintplan as _PP
from whatifs import paintshot as PS
from whatifs.core import S

W, H, FPS = 1080, 1920, 30
TOP_S, LOW_S, SIDE_S = 220, 380, 90                    # rows/columns the story needs nothing in (the apps' own words stand there)
SAFE_X, SAFE_Y = (SIDE_S, W - SIDE_S), (TOP_S, H - LOW_S)
MID_X = (W // 3, 2 * W // 3)
FACE_Y = (0.22, 0.45)
WHOLE = (0.60, 0.80)
SPEAK_W = 0.40
ENLARGE_MAX = 1.6
_INFO = {}


def on():
    """The painted switch (cell PAINTED_ON): while FALSE the caller stays on the stage road and nothing here is taken."""
    return bool(S("PAINTED_ON", bool))


def _clamp(v, lo, hi): return max(lo, min(hi, v))


def _num(v, default=None):
    try: return float(v)
    except (TypeError, ValueError): return default


def _pt(v):
    if isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v):
        return [float(v[0]), float(v[1])]
    return None


def _resolve(pic, folder=None):
    """A field picture's real file: as given, else in folder, else in folder/painted. "" stays ""."""
    pic = str(pic or "")
    if not pic: return ""
    if os.path.exists(pic): return pic
    for base in ([folder] if folder else []) + ([os.path.join(folder, "painted")] if folder else []):
        for cand in (os.path.join(base, pic), os.path.join(base, os.path.basename(pic))):
            if os.path.exists(cand): return cand
    return os.path.join(folder, pic) if folder and not os.path.isabs(pic) else pic


def _info(path, ground=None):
    """(width, height, alpha box, head width in the top strip) of a picture, cached; a missing picture reads as a plain 800 square."""
    path = str(path or "")
    try: key = (os.path.abspath(path), os.path.getmtime(path), ground)
    except OSError: key = (path, 0, ground)
    if key in _INFO: return _INFO[key]
    out = {"w": 800, "h": 800, "bbox": (0, 0, 800, 800), "head_w": 320}
    try:
        import numpy as np
        from PIL import Image
        with Image.open(path) as im:
            im.load(); w, h = im.size; arr = np.array(im.convert("RGBA"))
        out.update(w=w, h=h)
        a = arr[:, :, 3]
        if a.min() < 250:
            mask = a > 96
        elif ground in ("green", "magenta"):
            r, g, b = (arr[:, :, i].astype(float) for i in range(3))
            over = (np.minimum(r, b) - g) if ground == "magenta" else (g - np.maximum(r, b))
            mask = over <= 28
        else:
            mask = np.ones((h, w), bool)
        ys, xs = np.where(mask)
        if len(xs):
            x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
            out["bbox"] = (x0, y0, x1, y1)
            strip = mask[y0:y0 + max(1, int(.35 * (y1 - y0)))]
            widths = []
            for row in strip:
                hit = np.where(row)[0]
                if len(hit): widths.append(int(hit.max()) - int(hit.min()) + 1)
            if widths: out["head_w"] = max(widths)
    except Exception:
        pass
    _INFO[key] = out; return out


def _field(fields, name):
    """One field's file and points, from whichever shape was kept: {"pic", "points": {...}} or the points beside the pic."""
    raw = (fields or {}).get(name) if name else None
    if isinstance(raw, str): raw = {"pic": raw}
    if not isinstance(raw, dict): raw = {}
    out = {}
    if isinstance(raw.get("points"), dict): out.update(raw["points"])
    for k, v in raw.items():
        if k not in ("points",): out[k] = v
    out["pic"] = str(raw.get("pic") or raw.get("file") or raw.get("path") or "")
    return out


def _avg_pt(v):
    p = _pt(v)
    if p: return p
    if isinstance(v, (list, tuple)) and v and all(_pt(x) for x in v):
        return [sum(x[0] for x in v) / len(v), sum(x[1] for x in v) / len(v)]
    return None


def _eyes(pts):
    """Eye middle points (shares of the picture) from the measured points, in either shape they are kept."""
    out = []
    eyes = (pts or {}).get("eyes")
    def lid(v):
        if isinstance(v, dict):
            for k in ("upper", "lower", "up", "low", "top", "bottom"):
                p = _avg_pt(v.get(k))
                if p: out.append(p)
        else:
            p = _avg_pt(v)
            if p: out.append(p)
    if isinstance(eyes, dict):
        for v in eyes.values(): lid(v)
    elif isinstance(eyes, list):
        for e in eyes:
            if isinstance(e, dict) and any(k in e for k in ("up", "low", "upper", "lower")): lid(e)
            else:
                p = _avg_pt(e)
                if p: out.append(p)
    return out


def _mouth_c(pts):
    m = (pts or {}).get("mouth")
    if isinstance(m, dict) and all(k in m for k in ("x0", "y0", "x1", "y1")):
        return [(float(m["x0"]) + float(m["x1"])) / 2, (float(m["y0"]) + float(m["y1"])) / 2]
    return _avg_pt(m)


def _speaker(shot):
    for k in ("words", "who", "speaker", "says"):
        v = shot.get(k) if isinstance(shot, dict) else None
        if isinstance(v, str) and v.strip() and len(v.split()) <= 3: return v.strip().lower()
        if isinstance(v, list) and v and isinstance(v[0], str) and len(v[0].split()) <= 3: return v[0].strip().lower()
    lines = shot.get("lines") if isinstance(shot, dict) else None
    if isinstance(lines, list):
        for ln in lines:
            if isinstance(ln, dict):
                for k in ("who", "speaker"):
                    if isinstance(ln.get(k), str) and ln[k].strip(): return ln[k].strip().lower()
    return ""


def _shot_secs(shot):
    for k in ("seconds", "secs", "sec"):
        v = _num((shot or {}).get(k)) if isinstance(shot, dict) else None
        if v and v > 0: return v
    return 3.0


def slice_for_window(shots, t0, t1):
    """(first, last) shot indices whose [start, start+seconds) meets [t0, t1); the shot at/after t0 when none meets it ((0, 0) for no shots)."""
    shots = [s for s in (shots or []) if isinstance(s, dict)]
    if not shots: return (0, 0)
    t = 0.0; spans = []
    for s in shots:
        start = _num(s.get("start"), None)
        if start is None: start = _num(s.get("t0"), t)
        spans.append((start, start + _shot_secs(s))); t = spans[-1][1]
    hit = [i for i, (a, b) in enumerate(spans) if b > t0 and a < t1]
    if hit: return (hit[0], hit[-1] + 1)
    nxt = next((i for i, (a, _b) in enumerate(spans) if a >= t0), len(spans) - 1)
    return (nxt, nxt + 1)


# ------------------------------------------------------------------ the strongest part of a place
def strongest(pic):
    """The strongest part of a place picture as shares (x, y): where its detail and colour pile up, blurred wide so a lit disc reads at its middle."""
    try:
        import numpy as np
        from PIL import Image
        with Image.open(pic) as im:
            im.load(); small = im.convert("RGB"); small.thumbnail((320, 320)); arr = np.array(small).astype(float)
        gray = arr.mean(axis=2)
        gx = np.gradient(gray, axis=1); gy = np.gradient(gray, axis=0)
        sal = np.hypot(gx, gy) + 0.6 * arr.std(axis=2)
        if float(sal.max()) <= 0: return (.5, .5)
        import cv2
        b = cv2.GaussianBlur(sal.astype("float32"), (0, 0), max(2.0, min(arr.shape) / 14))
        y, x = np.unravel_index(int(np.argmax(b)), b.shape)
        return (round((x + .5) / arr.shape[1], 4), round((y + .5) / arr.shape[0], 4))
    except Exception:
        return (.5, .5)


def _enlarge(path, factor):
    """A picture made finer by the enlarger's way (storylarge where it runs, else a Lanczos sizing), by at most the factor asked; its own shape kept."""
    if factor <= 1.001 or not path or not os.path.exists(path): return path
    folder, name = os.path.dirname(os.path.abspath(path)), os.path.basename(path)
    stem, ext = os.path.splitext(name)
    out = os.path.join(folder, f"{stem}.up{round(factor * 100)}{ext or '.png'}")
    try:
        import cv2
        im0 = cv2.imread(path)
        if im0 is None: return path
        h, w = im0.shape[:2]; size = (max(1, round(w * factor)), max(1, round(h * factor)))
        with __import__("PIL.Image", fromlist=["Image"]).open(out) as have:
            if have.size == size: return out
    except Exception:
        pass
    try:
        from whatifs import storylarge as LG
        if LG.on():
            big = out + ".src.png"; LG.larger(path, big)
            # the enlarger gives four times; size that file down to the factor asked, its part of the drawn picture laid back by storylarge itself
            from PIL import Image as _Im
            with _Im.open(big) as b:
                b.resize(size, _Im.LANCZOS).save(out)
            os.remove(big); return out
    except Exception:
        pass
    try:
        import cv2
        im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if im is None: return path
        h, w = im.shape[:2]; size = (max(1, round(w * factor)), max(1, round(h * factor)))
        interp = getattr(cv2, "INTER_LANCZOS4", cv2.INTER_CUBIC)
        if not cv2.imwrite(out, cv2.resize(im, size, interpolation=interp)): return path
        return out
    except Exception:
        return path


def _needed(w, h): return max(W / max(1, w), H / max(1, h))


def _choose_place(pic, field_name, fields, folder):
    """The place picture to fill the upright frame: enlarged to the frame's height by at most ENLARGE_MAX, else the place's closer field."""
    pic = _resolve(pic, folder)
    if not pic or not os.path.exists(pic): return pic
    inf = _info(pic); need = _needed(inf["w"], inf["h"])
    if need <= ENLARGE_MAX:
        return _enlarge(pic, need) if need > 1.001 else pic
    if _field(fields, field_name).get("moment"): return _enlarge(pic, ENLARGE_MAX)      # another field of a moment sheet is another moment
    stem = str(field_name or "").rsplit("_", 1)[0]
    pref = ("close", "near", "below", "front", "as")
    cands = []
    for name, raw in (fields or {}).items():
        if name == field_name or not stem or str(name).rsplit("_", 1)[0] != stem: continue
        cand = _resolve(_field(fields, name).get("pic", ""), folder)
        if not cand or not os.path.exists(cand): continue
        ci = _info(cand); cn = _needed(ci["w"], ci["h"])
        if cn >= need: continue
        suf = str(name).rsplit("_", 1)[-1]
        cands.append((round(cn, 4), pref.index(suf) if suf in pref else len(pref), str(name), cand, cn))
    if cands:
        cands.sort(); cand, cn = cands[0][3], cands[0][4]
        return _enlarge(cand, min(cn, ENLARGE_MAX)) if cn > 1.001 else cand
    return _enlarge(pic, ENLARGE_MAX)


# ------------------------------------------------------------------ reading a plan with its shot
def _descs(P, shot, fields, folder):
    """Each plan layer with its shot layer (in order), its field, its picture's box and its eye points; missing pieces stay missing."""
    shot = shot if isinstance(shot, dict) else {}
    slayers = [x for x in (shot.get("layers") or []) if isinstance(x, dict)] if isinstance(shot.get("layers"), list) else []
    by_pic = {}
    for name in sorted(fields or {}):
        pic = _field(fields, name).get("pic", "")
        if pic: by_pic.setdefault(os.path.basename(pic), name)
    speaker = _speaker(shot)
    def name_of(field_name, pic):
        return field_name or by_pic.get(os.path.basename(str(pic or "")), "")
    out, si = [], 0
    for L in P.get("layers") or []:
        if not isinstance(L, dict): continue
        sl, found = None, None
        for j in range(si, len(slayers)):
            cand = slayers[j]
            ok = (("piece" in L and "piece" in cand) or ("poses" in L and "poses" in cand) or ("change" in L and "change" in cand) or
                  ("force" in L and "force" in cand) or
                  ("pic" in L and any(k in cand for k in ("place", "alive", "face", "thing"))))
            if ok: found, sl = j, cand; break
        if found is not None: si = found + 1
        if "piece" in L:
            out.append({"plan": L, "shot": sl, "kind": "piece", "name": str(L.get("piece") or ""),
                        "pic": "", "info": None, "speaks": False, "whole": False})
            continue
        if "force" in L:
            nm = str((sl or {}).get("force") or L.get("force") or "")
            raw_pics = L.get("pics") if isinstance(L.get("pics"), dict) else {}
            pics = {}
            for role in ("front", "body", "close", "word", "pieces"):
                rp = raw_pics.get(role)
                if not rp and role in (fields or {}): rp = _field(fields, role).get("pic")
                if rp: pics[role] = _resolve(rp, folder)
            if not pics.get("front") and isinstance(L.get("pic"), str) and L["pic"]:
                pics["front"] = _resolve(L["pic"], folder)
            if not pics.get("front") and nm in (fields or {}):
                pics["front"] = _resolve(_field(fields, nm).get("pic", ""), folder)
            pic = pics.get("front", "")
            info = _info(pic, "green")
            out.append(_enrich({"plan": L, "shot": sl, "kind": "force", "name": nm, "pic": pic, "pics": pics, "info": info}, fields, folder)); continue
        if "poses" in L:
            poses = [q for q in L.get("poses") or [] if isinstance(q, dict)]
            first_name = ""
            if sl and isinstance(sl.get("poses"), list) and sl["poses"]: first_name = str(sl["poses"][0])
            if not first_name and poses: first_name = name_of("", poses[0].get("pic", ""))
            pic = _resolve(poses[0].get("pic", "") if poses else "", folder)
            info = _info(pic, "green" if poses and poses[0].get("green") else "magenta" if poses and poses[0].get("magenta") else None)
            d = _enrich({"plan": L, "shot": sl, "kind": "poses", "name": first_name, "pic": pic, "info": info}, fields, folder)
            d["speaks"] = bool(speaker and first_name and (speaker in first_name.lower() or first_name.lower().split("_")[0] == speaker))
            out.append(d); continue
        if "change" in L:
            ch = L.get("change") if isinstance(L.get("change"), dict) else {}
            slc = sl.get("change") if isinstance(sl, dict) and isinstance(sl.get("change"), dict) else {}
            a = ch.get("from") if isinstance(ch.get("from"), dict) else {}
            b = ch.get("to") if isinstance(ch.get("to"), dict) else {}
            na = str(slc.get("from") or "") or name_of("", a.get("pic", ""))
            nb = str(slc.get("to") or "") or name_of("", b.get("pic", ""))
            pic = _resolve((_field(fields, na).get("pic") if na else "") or a.get("pic", ""), folder)
            info = _info(pic, _field(fields, na).get("ground"))
            d = _enrich({"plan": L, "shot": sl, "kind": "change", "name": na, "pic": pic, "info": info}, fields, folder)
            d["to_name"] = nb; d["to_pic"] = _resolve((_field(fields, nb).get("pic") if nb else "") or b.get("pic", ""), folder)
            out.append(d); continue
        near = L.get("near", 0)
        if sl and "place" in sl: kind, nm = "place", str(sl.get("place") or "")
        elif sl and "face" in sl: kind, nm = "face", str(sl.get("face") or "")
        elif sl and "thing" in sl: kind, nm = "thing", str(sl.get("thing") or "")
        elif sl and "alive" in sl: kind, nm = "alive", str(sl.get("alive") or "")
        else:
            kind, nm = ("place" if not near else "alive"), name_of("", L.get("pic", ""))
        if isinstance(L.get("path"), list): kind = "thing"      # what crosses the picture itself is seated by its way, a being too
        nm = name_of("", L.get("pic", "")) or nm      # the plan's own picture names the field, whatever order the layers stand in
        pic = _resolve((_field(fields, nm).get("pic") if nm else "") or L.get("pic", ""), folder)
        ground = "green" if L.get("green") else "magenta" if L.get("magenta") else _field(fields, nm).get("ground")
        info = _info(pic, ground)
        d = _enrich({"plan": L, "shot": sl, "kind": kind, "name": nm, "pic": pic, "info": info}, fields, folder)
        if kind in ("alive", "face"):
            match = bool(speaker and nm and (speaker in nm.lower() or nm.lower().split("_")[0] == speaker or speaker.split()[0] in nm.lower()))
            if kind == "face" and sl and "speaks" in sl: d["speaks"] = bool(sl.get("speaks"))
            else: d["speaks"] = match or bool(sl and sl.get("speaks"))
        out.append(d)
    return out


def _enrich(d, fields, folder):
    info = d.get("info") or {"w": 800, "h": 800, "bbox": (0, 0, 800, 800), "head_w": 320}
    f = _field(fields, d.get("name", ""))
    eyes = _eyes(f)
    bx0, by0, bx1, by1 = info["bbox"]; bw, bh = max(1, bx1 - bx0), max(1, by1 - by0)
    if eyes:
        ex = sum(p[0] for p in eyes) / len(eyes); ey = sum(p[1] for p in eyes) / len(eyes)
        eye_px = (ex * info["w"], ey * info["h"])
        rel = _clamp((eye_px[1] - by0) / bh, .02, .65)
    else:
        eye_px = ((bx0 + bx1) / 2, by0 + .18 * bh); rel = .18
    d.update(field=f, eyes_share=eye_px, eye_rel=rel, whole=d["kind"] in ("alive", "poses"))
    return d


def _primary(descs):
    beings = [i for i, d in enumerate(descs) if d["kind"] in ("alive", "face", "poses")]
    if not beings: return None
    return max(beings, key=lambda i: (bool(descs[i].get("speaks")), descs[i]["kind"] == "poses", descs[i]["kind"] == "face", -i))


def _cam(P, shot):
    cam = copy.deepcopy(P.get("cam") or {})
    if not cam and isinstance(shot, dict) and shot.get("camera") in _PP.CAMERAS:
        cam = copy.deepcopy(_PP.CAMERAS[shot["camera"]][1])
    word = cam.get("word") if isinstance(cam.get("word"), str) else (shot.get("camera") if isinstance(shot, dict) else None)
    keys = cam.get("keys") if isinstance(cam.get("keys"), list) and cam.get("keys") else None
    cuts = isinstance(shot, dict) and bool(shot.get("cuts"))
    if word == "follow" and H > W and not cuts:
        secs = _num(P.get("secs"), 3.0); pts = _PP._follow_path(shot if isinstance(shot, dict) else {}, secs) or [(0, .5, .5)]
        d = _clamp(pts[-1][1] - pts[0][1], -.1, .1)
        a, b = (_PP.PL.cam_clamp(.5, .5 + s * d / 2, 1.18, 0, W, H) for s in (-1, 1))
        return {"word": "follow", "keys": [[0.0, a[0], a[1], a[2], 0.0, "io"], [secs, b[0], b[1], b[2], 0.0, "lin"]]}
    if word in _PP.NEW_CAMERAS:
        if not cuts:
            try:
                v = copy.deepcopy(shot) if isinstance(shot, dict) else {}
                tgt = _pt(cam.get("look_at")) or _pt(v.get("look_at"))
                if tgt: v["look_at"] = tgt
                secs = _num(P.get("secs"), None)
                if secs is None: secs = _num(v.get("secs"), 3.0)
                start0 = _num(P.get("t0"), None)
                if start0 is None: start0 = _num(v.get("t0"), 0.0)
                hits = P.get("hits") if isinstance(P.get("hits"), list) else v.get("hits")
                fresh = _PP._make_cam(v, word, secs, start0, hits, W, H)
                if tgt and word != "punch" and _PP._look_at_of(fresh) is None: fresh["look_at"] = list(tgt)
                return fresh
            except Exception:
                pass
        if keys and word == "rise" and H > W:
            try:
                cx = float(keys[0][1]); secs = _num(P.get("secs"), 3.0)
                fresh = _PP._make_cam({"look_at": [cx, .5]}, "rise", secs, 0.0, None, W, H)
                if fresh.get("keys"): return fresh
            except Exception:
                pass
        if keys:
            out = []
            for k in keys:
                if not (isinstance(k, (list, tuple)) and len(k) >= 4): continue
                roll = float(k[4]) if len(k) > 4 and _num(k[4], None) is not None else 0.0
                cx, cy, z = _PP.PL.cam_clamp(float(k[1]), float(k[2]), float(k[3]), roll, W, H)
                out.append([k[0], cx, cy, z, roll, k[5] if len(k) > 5 and isinstance(k[5], str) else "lin"])
            if out:
                cam["word"] = word; cam["keys"] = out
                return cam
    if keys or word in _PP.NEW_CAMERAS:
        tgt = _pt(cam.get("look_at")) or (_pt(shot.get("look_at")) if isinstance(shot, dict) else None)
        if word in _PP.NEW_CAMERAS:
            cam = {"push": list(_PP.CAMERAS[word][1]["push"])}
        cam.pop("keys", None); cam.pop("word", None); cam.pop("look_at", None)
        if tgt: cam["at"] = tgt
    push = cam.get("push") if isinstance(cam.get("push"), (list, tuple)) else [1.02, 1.08]
    a, b = _num(push[0], 1.02), _num(push[1], 1.08)
    cam["push"] = [_clamp(a, .95, 1.08), _clamp(b, .95, 1.12)]
    slide = cam.get("slide")
    if isinstance(slide, (list, tuple)) and len(slide) == 2 and _num(slide[0], 0):
        cam["slide"] = [0, float(slide[1]) + float(slide[0])]      # sideways, by the same share, becomes up or down
    return cam


def _zmid(cam):
    if isinstance(cam.get("keys"), list) and cam["keys"]:
        K = sorted([k for k in cam["keys"] if isinstance(k, (list, tuple)) and len(k) >= 4], key=lambda k: float(k[0]))
        if K:
            t = (float(K[0][0]) + float(K[-1][0])) / 2
            return float(_PP.PL.cam_at(cam, t)[2])
    p = cam.get("push") or [1, 1]
    return (float(p[0]) + float(p[1])) / 2


def _rotate_fields(L):
    for f in L.get("fields") or []:
        if isinstance(f, dict) and f.get("kind") == "pull" and isinstance(f.get("d"), (list, tuple)) and len(f["d"]) == 2:
            dx, dy = float(f["d"][0]), float(f["d"][1])
            if dx: f["d"] = [0, dy + dx]
    for q in L.get("poses") or []:
        if isinstance(q, dict): _rotate_fields(q)


def _clamp_at(obj, width_share=True):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "at":
                p = _pt(v)
                if p:
                    obj[k] = [_clamp(p[0], SIDE_S / W, 1 - SIDE_S / W),
                              _clamp(p[1], TOP_S / W if width_share else TOP_S / H, (H - LOW_S) / W if width_share else (H - LOW_S) / H)]
                    continue
            _clamp_at(v, width_share)
    elif isinstance(obj, list):
        for v in obj: _clamp_at(v, width_share)


# ------------------------------------------------------------------ geometry
def _living_set(L, d, desired_xy, f, at, zmid):
    info = d["info"]; near = _num(L.get("near"), .6)
    pushk = 1 + (zmid - 1) * (.45 + near)
    f_cover = max(W / info["w"], H / info["h"])
    L["size"] = f / (f_cover * pushk)
    ax, ay = at
    anchor = d["eyes_share"] if d["kind"] in ("alive", "face", "poses") else ((info["bbox"][0] + info["bbox"][2]) / 2, (info["bbox"][1] + info["bbox"][3]) / 2)
    L["shift"] = [(desired_xy[0] - ax * W - (anchor[0] - ax * info["w"]) * f) / W,
                  (desired_xy[1] - ay * H - (anchor[1] - ay * info["h"]) * f) / W]


def _whole_target(d, centre_x, eye_share=0.30):
    """(height px, feet px, eyes px y) for a whole being: face in its band and feet above the apps' lowest rows, where both can stand."""
    info = d["info"]; _x0, y0, _x1, y1 = info["bbox"]; bh = max(1, y1 - y0); rel = d.get("eye_rel", .18)
    h_px = feet = None
    for share in (eye_share, .27, .25, .23, .22):
        s = _clamp((1480 - share * H) / ((1 - rel) * H), WHOLE[0], .78)
        cand_h, cand_f = s * H, share * H + (1 - rel) * s * H
        if cand_f <= 1520: h_px, feet = cand_h, cand_f; break
    if h_px is None:
        h_px = WHOLE[0] * H; feet = .22 * H + (1 - rel) * h_px
    if d.get("speaks"):
        head_at = info["head_w"] * h_px / bh
        if head_at < SPEAK_W * W:
            s2 = min(WHOLE[1], (h_px / H) * (SPEAK_W * W) / max(1.0, head_at))
            if s2 * H > h_px:
                h_px = s2 * H
                feet = min(1520, .22 * H + (1 - rel) * h_px)
                if feet - (1 - rel) * h_px < FACE_Y[0] * H: feet = FACE_Y[0] * H + (1 - rel) * h_px
    return h_px, feet, feet - (1 - rel) * h_px


def _place_set(L, d, fields, folder, actor_xy, at, zmid):
    chosen = _choose_place(d["pic"] or L.get("pic", ""), d.get("name", ""), fields, folder)
    if chosen: L["pic"] = chosen
    info = _info(_resolve(L.get("pic", ""), folder))
    peak = strongest(_resolve(L.get("pic", ""), folder))
    near = _num(L.get("near"), 0); pushk = 1 + (zmid - 1) * (.45 + near)
    f = max(W / info["w"], H / info["h"]) * pushk * _num(L.get("size"), 1)
    ax, ay = at
    ox = actor_xy[0] - ax * W - (peak[0] * info["w"] - ax * info["w"]) * f
    oy = actor_xy[1] - ay * H - (peak[1] * info["h"] - ay * info["h"]) * f
    ox = _clamp(ox, (1 - ax) * (W - info["w"] * f), ax * (info["w"] * f - W))
    oy = _clamp(oy, (1 - ay) * (H - info["h"] * f), ay * (info["h"] * f - H))
    L["shift"] = [ox / W, oy / W]


def _change_set(L, d, fields, folder, actor_xy, at, zmid):
    ch = L.get("change")
    if not isinstance(ch, dict): return
    a, b = ch.get("from"), ch.get("to")
    if not isinstance(a, dict) or not isinstance(b, dict): return
    for side, field in ((a, d.get("name", "")), (b, d.get("to_name", ""))):
        chosen = _choose_place(_resolve(side.get("pic", ""), folder), field, fields, folder)
        if chosen: side["pic"] = chosen
    pic_a = _resolve(a.get("pic", ""), folder)
    if not pic_a or not os.path.exists(pic_a): return
    info = _info(pic_a); peak = strongest(pic_a)
    near = _num(L.get("near"), _num(a.get("near"), 0)); pushk = 1 + (zmid - 1) * (.45 + near)
    size = _num(a.get("size"), _num(L.get("size"), 1))
    f = max(W / info["w"], H / info["h"]) * pushk * size
    ax, ay = at
    ox = actor_xy[0] - ax * W - (peak[0] * info["w"] - ax * info["w"]) * f
    oy = actor_xy[1] - ay * H - (peak[1] * info["h"] - ay * info["h"]) * f
    ox = _clamp(ox, (1 - ax) * (W - info["w"] * f), ax * (info["w"] * f - W))
    oy = _clamp(oy, (1 - ay) * (H - info["h"] * f), ay * (info["h"] * f - H))
    for side in (a, b):
        side["near"] = near; side["size"] = size; side["shift"] = [ox / W, oy / W]


def _poses_set(L, d, target, at, zmid):
    h_px, feet = target[0], target[1]; info = d["info"]
    poses = [q for q in L.get("poses") or [] if isinstance(q, dict)]
    if not poses: return
    near = _num(L.get("near"), .5); pushk = 1 + (zmid - 1) * (.45 + near)
    bh = max(1, info["bbox"][3] - info["bbox"][1]); frac = bh / max(1, info["h"])
    size = (h_px / H) / (frac * pushk)
    f = h_px / bh
    first_to = _pt(poses[0].get("to")) or [.5, .92]
    for q in poses:
        q["size"] = size
        orig = _pt(q.get("to")) or first_to
        dx = orig[0] - first_to[0]                       # sideways travel becomes down/up by the same share
        foot = _pt(q.get("foot")) or [.5, .97]
        foot_screen_x = target[3] + (foot[0] * info["w"] - (info["bbox"][0] + info["bbox"][2]) / 2) * f
        new_y = _clamp(feet + dx * H, h_px + TOP_S + 10, H - LOW_S)
        q["to"] = [round(foot_screen_x / W, 5), round(new_y / H, 5)]


def _flight_set(L, oh, actor_x=None, being=False):
    """A thing that really travels (paintplan.flight) keeps its way in the tall picture: as big in points as in the wide one (a little larger), its landing place kept in the middle and off the face."""
    K = [list(k) for k in L["path"]]
    if not K: return
    land = K[-1][1:3]; ends = all(-.02 <= v <= 1.02 for v in land)
    x, y = land
    if ends:
        x = _clamp(x * W, SAFE_X[0], SAFE_X[1]); y = _clamp((.12 + .72 * y) * H, SAFE_Y[0], SAFE_Y[1])
        if actor_x is not None and abs(x - actor_x) < 260: x = actor_x + 280 if actor_x + 280 <= SAFE_X[1] else actor_x - 280
        x, y = x / W, y / H
    n = max(1, len(K) - 1); a = K[0]; d0, d1 = land[0] - a[1], land[1] - a[2]
    for i, k in enumerate(K):
        done = max((abs(k[1] - a[1]) / abs(d0)) if abs(d0) > .01 else 0, (abs(k[2] - a[2]) / abs(d1)) if abs(d1) > .01 else 0) if abs(d0) + abs(d1) > .01 else i / n      # how much of the way is done: the landing's shift grows with it
        k[1] += (x - land[0]) * min(1, done); k[2] += (y - land[1]) * min(1, done); k[3] = round(k[3] * (.9 if being else oh / H * 1.15), 4)
        k[1], k[2] = round(k[1], 4), round(k[2], 4)
    L["path"] = K


def _thing_set(L, d, ow, oh, at, zmid, actor_x=None):
    if isinstance(L.get("path"), list): return _flight_set(L, oh, actor_x, being=bool(d.get("shot") and not d["shot"].get("thing")))
    info = d["info"]; bx0, by0, bx1, by1 = info["bbox"]
    wide_share = (max(1, by1 - by0) * max(ow / info["w"], oh / info["h"]) * _num(L.get("size"), 1)) / max(1, oh)
    h_px = _clamp(wide_share, .10, .35) * H
    f = h_px / max(1, by1 - by0)
    _rotate_fields(L)
    disp = [0.0, 0.0]
    for fld in L.get("fields") or []:
        if isinstance(fld, dict) and fld.get("kind") == "pull" and isinstance(fld.get("d"), (list, tuple)):
            disp = [float(fld["d"][0]) * info["w"] * f, float(fld["d"][1]) * info["w"] * f]; break
    mid_x = (SAFE_X[0] + SAFE_X[1]) / 2
    if actor_x is not None:      # beside the being, never over its face
        half_w = (bx1 - bx0) * f / 2
        right = _clamp(actor_x + 280, SAFE_X[0] + half_w, SAFE_X[1] - half_w)
        mid_x = right if actor_x + 280 <= SAFE_X[1] - half_w + 1 else _clamp(actor_x - 280, SAFE_X[0] + half_w, SAFE_X[1] - half_w)
    cx, cy = mid_x - disp[0] / 2, (SAFE_Y[0] + SAFE_Y[1]) / 2 - disp[1] / 2
    cx = _clamp(cx, SAFE_X[0] - min(0, disp[0]), SAFE_X[1] - max(0, disp[0]))
    cy = _clamp(cy, SAFE_Y[0] - min(0, disp[1]), SAFE_Y[1] - max(0, disp[1]))
    _living_set(L, d, (cx, cy), f, at, zmid)      # a thing is anchored on its box centre, beside the being
    return (cx, cy, disp)


def _force_set(L, d, fields, folder):
    nm = d.get("name", "")
    raw_pics = L.get("pics") if isinstance(L.get("pics"), dict) else {}
    pics = {}
    for role in ("front", "body", "close", "word", "pieces"):
        rp = raw_pics.get(role) or (d.get("pics") or {}).get(role)
        if not rp and role in (fields or {}): rp = _field(fields, role).get("pic")
        if rp:
            q = _resolve(rp, folder)
            if q: pics[role] = q
    if not pics.get("front"):
        pic = _resolve(L.get("pic", ""), folder) or _resolve((_field(fields, nm).get("pic") if nm else ""), folder)
        if pic: pics["front"] = pic
    if not pics.get("front") and isinstance(L.get("pic"), str):
        pics["front"] = _resolve(L["pic"], folder)
    if pics:
        L["pics"] = pics; L["pic"] = pics.get("front", L.get("pic", ""))
    path = L.get("path")
    if isinstance(path, list):
        pts = []
        for p in path:
            if not (isinstance(p, (list, tuple)) and len(p) >= 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in p[:2])): continue
            q = [float(p[0]), float(p[1])]
            size = float(p[2]) if len(p) >= 3 and isinstance(p[2], (int, float)) and not isinstance(p[2], bool) and p[2] > 0 else .3
            if str(L.get("end") or "") == "at us":
                x, y = .5, .5
            else:
                x = _clamp(q[0], SIDE_S / W, 1 - SIDE_S / W)
                y = _clamp(q[1], TOP_S / H, 1 - LOW_S / H)
            pts.append([round(x, 5), round(y, 5), round(_clamp(size * .8, .01, 1.0), 5)])
        if pts: L["path"] = pts
    L.pop("width", None)


def _transform(P0, shot, fields, folder):
    if not isinstance(P0, dict) or not isinstance(P0.get("layers"), list) or not P0["layers"]:
        raise ValueError("no plan to compose")
    P = copy.deepcopy(P0)
    ow, oh = _num(P.get("w"), 1920), _num(P.get("h"), 1080)
    cam = _cam(P, shot); atp = _pt(cam.get("at")) or [.5, .5]; zmid = _zmid(cam)
    descs = _descs(P, shot, fields, folder)
    if folder is not None:
        for d in descs:
            if d["kind"] in ("alive", "face", "poses", "thing") and d["pic"] and not os.path.exists(d["pic"]):
                raise ValueError(f"no picture for the being in field '{d.get('name')}'")
            if d["kind"] == "change":
                ch = d["plan"].get("change") if isinstance(d["plan"].get("change"), dict) else {}
                for side, nm in (("from", d.get("name")), ("to", d.get("to_name"))):
                    q = ch.get(side) if isinstance(ch.get(side), dict) else {}
                    qp = _resolve(q.get("pic", ""), folder)
                    if not qp or not os.path.exists(qp):
                        raise ValueError(f"no picture for the place in field '{nm}'")
    prim = _primary(descs)
    beings = [i for i, d in enumerate(descs) if d["kind"] in ("alive", "face", "poses")]
    targets = {}
    prim_eye = (W / 2, .30 * H)
    if prim is not None:
        pd = descs[prim]
        centre_x = 400 if len(beings) > 1 else 540
        close_word = str((pd.get("shot") or {}).get("size") or (shot.get("size") if isinstance(shot, dict) else "") or "").lower() in ("face", "close", "close-up", "eyes")
        if pd["kind"] != "poses" and (pd["kind"] == "face" or close_word):
            targets[prim] = ("face", centre_x, .32 * H, .58 * W if pd.get("speaks") else .50 * W)
        else:
            h_px, feet, ey = _whole_target(pd, centre_x)
            targets[prim] = ("whole", centre_x, h_px, feet, ey)
        prim_eye = (targets[prim][1], targets[prim][2] if targets[prim][0] == "face" else targets[prim][4])
        prim_h = targets[prim][3] if targets[prim][0] == "face" else targets[prim][2]
        prim_feet = targets[prim][2] if targets[prim][0] == "face" else targets[prim][3]
        others = [i for i in beings if i != prim]
        for k, i in enumerate(others):
            d = descs[i]; cx = 700 if k % 2 == 0 else 390
            if d["kind"] == "face":
                targets[i] = ("face", cx, _clamp(prim_eye[1] - 120, 430, 700), .30 * W)
            else:
                h_px = _clamp(.42 * prim_h, .26 * H, .38 * H)
                feet = _clamp(prim_feet - .38 * prim_h - k * 60, h_px + TOP_S + 15, H - LOW_S)
                targets[i] = ("whole", cx, h_px, feet, feet - (1 - d.get("eye_rel", .18)) * h_px)
            d["plan"]["near"] = min(_num(d["plan"].get("near"), .5), .35)          # far, behind the first
        if len(beings) > 1: pd["plan"]["near"] = max(_num(pd["plan"].get("near"), .6), .5)
    for d in descs:
        if d["kind"] == "place": _place_set(d["plan"], d, fields, folder, (prim_eye[0], 620), atp, zmid)
        if d["kind"] == "change": _change_set(d["plan"], d, fields, folder, (prim_eye[0], 620), atp, zmid)
    for i, d in enumerate(descs):
        if i not in targets: continue
        t = targets[i]; L = d["plan"]
        if d["kind"] == "poses":
            base = (t[2], t[3], t[4], t[1]) if t[0] == "whole" else (t[2] * 1.0, t[2] + 500, t[2], t[1])
            _poses_set(L, d, base, atp, zmid)
        else:
            info = d["info"]
            if t[0] == "face":
                f = t[3] / max(1, info["head_w"])
                if d["kind"] == "face" and i == prim and info["bbox"][3] >= .9 * info["h"]:      # a close-up ends below the frame, never as a bust that floats: larger, and at most a little lower
                    for eye in (t[2], .36 * H, .40 * H, .44 * H):
                        need = (1.02 * H - eye) / max(1, info["bbox"][3] - d["eyes_share"][1])
                        if need * info["head_w"] <= .8 * W: break
                    f = max(f, need); t = (t[0], t[1], eye, t[3])
            else:
                f = t[2] / max(1, info["bbox"][3] - info["bbox"][1])
            _living_set(L, d, (t[1], t[2] if t[0] == "face" else t[4]), f, atp, zmid)
    for d in descs:
        if d["kind"] == "thing": _thing_set(d["plan"], d, ow, oh, atp, zmid, actor_x=prim_eye[0] if prim is not None else None)
        if d["kind"] == "force": _force_set(d["plan"], d, fields, folder)
        if d["kind"] == "piece": _clamp_at(d["plan"], True)
    slots = [i for i, d in enumerate(descs) if d["kind"] in ("alive", "face", "poses")]
    if prim is not None and len(slots) > 1:
        ordered = [descs[i]["plan"] for i in sorted(slots, key=lambda i: (i == prim, i))]
        for slot, layer in zip(slots, ordered): P["layers"][slot] = layer
    for L in P["layers"]:
        if isinstance(L, dict): _rotate_fields(L)
    for q in P.get("sparks") or []: _clamp_at(q, False)
    P.update(w=W, h=H, fps=FPS, secs=float(_num(P.get("secs"), None) or _shot_secs(shot)))
    P["cam"] = cam
    PS.check(P)
    return P


# ------------------------------------------------------------------ measuring back
def _measure(d, at, zmid, ow=1920, oh=1080):
    L = d["plan"]; info = d["info"]; ax, ay = at
    bx0, by0, bx1, by1 = info["bbox"]
    if d["kind"] == "poses":
        poses = [q for q in L.get("poses") or [] if isinstance(q, dict)]
        q0 = poses[0] if poses else {}
        near = _num(L.get("near"), .5); pushk = 1 + (zmid - 1) * (.45 + near)
        f = _num(q0.get("size"), .7) * H * pushk / max(1, info["h"])
        to = _pt(q0.get("to")) or [.5, .92]
        foot_s = (ax * W + (to[0] * W - ax * W) * pushk, ay * H + (to[1] * H - ay * H) * pushk)
        foot_p = _pt(q0.get("foot")) or [.5, .97]
        fx, fy = foot_p[0] * info["w"], foot_p[1] * info["h"]
        bbox = (foot_s[0] + (bx0 - fx) * f, foot_s[1] + (by0 - fy) * f, foot_s[0] + (bx1 - fx) * f, foot_s[1] + (by1 - fy) * f)
        ex, ey = d["eyes_share"]
        eyes = (foot_s[0] + (ex - fx) * f, foot_s[1] + (ey - fy) * f)
        path = [(((_pt(q.get("to")) or to)[0] * W), ((_pt(q.get("to")) or to)[1] * H)) for q in poses] or [foot_s]
        return {"kind": d["kind"], "name": d["name"], "speaks": bool(d.get("speaks")), "whole": bool(d.get("whole")),
                "bbox": tuple(round(v, 1) for v in bbox), "eyes": (round(eyes[0], 1), round(eyes[1], 1)),
                "head_w": round(info["head_w"] * f, 1), "path": [(round(x, 1), round(y, 1)) for x, y in path]}
    if d["kind"] == "thing" and isinstance(L.get("path"), list):
        k = L["path"][len(L["path"]) // 2]; e = L["path"][-1]; f = k[3] * H / max(1, info["h"]); cx, cy = k[1] * W, k[2] * H
        box = (cx + (bx0 - info["w"] / 2) * f, cy + (by0 - info["h"] / 2) * f, cx + (bx1 - info["w"] / 2) * f, cy + (by1 - info["h"] / 2) * f)
        lands = 0 <= e[1] <= 1 and 0 <= e[2] <= 1      # what flies out of the picture is meant to
        return {"kind": "thing", "name": d["name"], "speaks": False, "whole": False, "bbox": tuple(round(v, 1) for v in box), "eyes": (round(cx, 1), round(cy, 1)), "head_w": 0.0,
                "path": [(round(e[1] * W, 1), round(e[2] * H, 1))] if lands else []}
    near = _num(L.get("near"), .6 if d["kind"] != "place" else 0)
    pushk = 1 + (zmid - 1) * (.45 + near)
    f = max(W / info["w"], H / info["h"]) * pushk * _num(L.get("size"), 1)
    sh = L.get("shift") or [0, 0]
    cx, cy = ax * W + _num(sh[0], 0) * W, ay * H + _num(sh[1], 0) * W
    bbox = (cx + (bx0 - ax * info["w"]) * f, cy + (by0 - ay * info["h"]) * f, cx + (bx1 - ax * info["w"]) * f, cy + (by1 - ay * info["h"]) * f)
    ex, ey = d["eyes_share"]
    eyes = (cx + (ex - ax * info["w"]) * f, cy + (ey - ay * info["h"]) * f)
    path = []
    if d["kind"] == "thing":
        disp = [0.0, 0.0]
        for fld in L.get("fields") or []:
            if isinstance(fld, dict) and fld.get("kind") == "pull" and isinstance(fld.get("d"), (list, tuple)):
                disp = [float(fld["d"][0]) * info["w"] * f, float(fld["d"][1]) * info["w"] * f]; break
        bc = ((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
        path = [(round(bc[0], 1), round(bc[1], 1)), (round(bc[0] + disp[0], 1), round(bc[1] + disp[1], 1))]
    return {"kind": d["kind"], "name": d["name"], "speaks": bool(d.get("speaks")), "whole": bool(d.get("whole")),
            "bbox": tuple(round(v, 1) for v in bbox), "eyes": (round(eyes[0], 1), round(eyes[1], 1)),
            "head_w": round(info["head_w"] * f, 1), "path": path}


def boxes(plan, shot, fields, folder=None):
    """Where each being (and flying thing) stands in an upright plan, in screen points at the middle of its push: box, eyes, head width."""
    if not isinstance(plan, dict): return []
    descs = _descs(plan, shot if isinstance(shot, dict) else {}, fields or {}, folder)
    cam = _cam(plan, shot if isinstance(shot, dict) else {}); at = _pt(cam.get("at")) or [.5, .5]
    return [_measure(d, at, _zmid(cam)) for d in descs if d["kind"] in ("alive", "face", "poses", "thing")]


def report(plans, shots, fields, folder=None):
    """Laws 1 and 3 as sentences, [] when they hold: the speaking/acting being in the middle third with its face at 22-45 of 100 and
    a whole figure at 60-80 of 100, and nothing that lands or flies outside the middle (rows 220 and 1540 kept)."""
    faults = []
    shots = shots or []
    for i, P in enumerate(plans or []):
        shot = shots[i] if i < len(shots) and isinstance(shots[i], dict) else {}
        if not isinstance(P, dict): faults.append(f"shot {i + 1}: no plan"); continue
        descs = _descs(P, shot, fields or {}, folder)
        cam = _cam(P, shot); at = _pt(cam.get("at")) or [.5, .5]; zmid = _zmid(cam)
        prim = _primary(descs)
        if prim is not None:
            d = descs[prim]; b = _measure(d, at, zmid)
            if not (MID_X[0] - 3 <= b["eyes"][0] <= MID_X[1] + 3): faults.append(f"shot {i + 1}: its face is not in the middle third (x {b['eyes'][0]:.0f})")
            if not (FACE_Y[0] * H - 3 <= b["eyes"][1] <= FACE_Y[1] * H + 3): faults.append(f"shot {i + 1}: its face is not at 22 to 45 of 100 of the height (y {b['eyes'][1]:.0f})")
            if d.get("speaks") and b["head_w"] < SPEAK_W * W - 3: faults.append(f"shot {i + 1}: the speaking face is under 40 of 100 of the width ({b['head_w']:.0f})")
            if d["kind"] != "face":
                hs = (b["bbox"][3] - b["bbox"][1]) / H
                if not (WHOLE[0] - .015 <= hs <= WHOLE[1] + .015): faults.append(f"shot {i + 1}: a whole figure is not 60 to 80 of 100 of the height ({hs:.2f})")
                if b["bbox"][0] < -4 or b["bbox"][2] > W + 4: faults.append(f"shot {i + 1}: a whole figure is cut by the frame edge")
        for d in descs:
            if d["kind"] not in ("alive", "face", "poses", "thing"): continue
            b = _measure(d, at, zmid)
            for x, y in b["path"]:
                if not (SAFE_X[0] - 3 <= x <= SAFE_X[1] + 3 and SAFE_Y[0] - 3 <= y <= SAFE_Y[1] + 3):
                    faults.append(f"shot {i + 1}: what lands or flies is outside the middle (x {x:.0f}, y {y:.0f})")
    return faults


# ------------------------------------------------------------------ building a plan, and the last safe one
def _lid(v, fallback=None):
    p = _avg_pt(v)
    if p: return [[p[0] - .03, p[1]], list(p), [p[0] + .03, p[1]]]
    if isinstance(v, (list, tuple)) and v and all(_pt(x) for x in v): return [list(x) for x in v]
    return fallback


def _pp_files(shot, fields, folder):
    out = {}
    for L in (shot or {}).get("layers") or []:
        if not isinstance(L, dict): continue
        names = []
        for k in ("place", "alive", "face", "thing", "force"):
            if isinstance(L.get(k), str):
                names.append(L[k])
                if k == "force": names += [r for r in ("front", "body", "close", "word", "pieces") if r in (fields or {})]
        if isinstance(L.get("poses"), list): names += [x for x in L["poses"] if isinstance(x, str)]
        if isinstance(L.get("change"), dict):
            for k in ("from", "to"):
                v = L["change"].get(k)
                if isinstance(v, str): names.append(v)
        for name in names:
            f = _field(fields, name); rec = {"pic": _resolve(f.get("pic", ""), folder) or f.get("pic", ""), "ground": f.get("ground") or "none"}
            eyes = f.get("eyes")
            if isinstance(eyes, list) and eyes and isinstance(eyes[0], dict) and any(k in eyes[0] for k in ("up", "low", "upper", "lower")):
                rec["eyes"] = [{"up": _lid(e.get("up") or e.get("upper")), "low": _lid(e.get("low") or e.get("lower")), "skin": _avg_pt(e.get("skin")) or [.5, .4]}
                               for e in eyes if isinstance(e, dict)]
            elif isinstance(eyes, dict):
                lids = []
                for v in eyes.values():
                    if isinstance(v, dict):
                        up, low = _avg_pt(v.get("upper") or v.get("up")), _avg_pt(v.get("lower") or v.get("low"))
                        if up and low: lids.append({"up": _lid(up), "low": _lid(low), "skin": [(up[0] + low[0]) / 2, (up[1] + low[1]) / 2]})
                if lids: rec["eyes"] = lids
            elif isinstance(eyes, list):
                lids = []
                for e in eyes:
                    p = _avg_pt(e)
                    if p: lids.append({"up": _lid(p), "low": _lid(p), "skin": list(p)})
                if lids: rec["eyes"] = lids
            m = _mouth_c(f)
            if m: rec["mouth"] = m
            ch = _pt(f.get("chest"))
            if ch: rec["chest"] = ch
            hair = f.get("hair")
            if isinstance(hair, list) and hair and all(_pt(x) for x in hair): rec["hair"] = {"still": [list(x) for x in hair]}
            elif isinstance(hair, dict): rec["hair"] = hair
            out[name] = rec
    return out


def _build_plan(shot, fields, folder):
    shot = shot if isinstance(shot, dict) else {}
    built = {"n": shot.get("n") if isinstance(shot.get("n"), int) else 1, "secs": _shot_secs(shot),
             "layers": copy.deepcopy(shot.get("layers") or []),
             "camera": shot.get("camera") if shot.get("camera") in _PP.CAMERAS else "push",
             "words": _speaker(shot)}
    for k in ("size", "held", "tremble", "light", "blink"):
        if k in shot: built[k] = copy.deepcopy(shot[k])
    if built.get("camera") in _PP.NEW_CAMERAS:
        for k in ("look_at", "hits", "t0"):
            if k in shot: built[k] = copy.deepcopy(shot[k])
    return _PP.plan(built, _pp_files(shot, fields, folder))


def _safe_plan(shot, fields, folder):
    """The being alone on its place, slow push; a place alone if no being's picture stands, a drawn sky if nothing stands; a shot naming pictures none of which exists raises."""
    secs = _shot_secs(shot); layers = []; wanted = []
    raw_layers = (shot or {}).get("layers") or [] if isinstance(shot, dict) else []
    asked_sky = any(isinstance(L, dict) and L.get("piece") == "sky" for L in raw_layers)
    place_pic = being_pic = ""; change_pair = None
    for L in raw_layers:
        if not isinstance(L, dict): continue
        if not place_pic and isinstance(L.get("place"), str):
            place_pic = _resolve(_field(fields, L["place"]).get("pic", ""), folder); wanted.append(f"place '{L['place']}'")
        if not change_pair and isinstance(L.get("change"), dict):
            ch = L["change"]
            def _ch_pic(v):
                if isinstance(v, dict) and isinstance(v.get("pic"), str): return _resolve(v["pic"], folder)
                if isinstance(v, str): return _resolve(_field(fields, v).get("pic", ""), folder)
                return ""
            pa, pb = _ch_pic(ch.get("from")), _ch_pic(ch.get("to"))
            for v in (ch.get("from"), ch.get("to")):
                if isinstance(v, str): wanted.append(f"picture '{v}'")
                elif isinstance(v, dict) and isinstance(v.get("pic"), str): wanted.append(f"picture '{v['pic']}'")
            if pa and pb and os.path.exists(pa) and os.path.exists(pb):
                change_pair = (pa, pb, ch.get("way", "left"), ch.get("at", 0.0), ch.get("secs", 0.6))
            elif pa: place_pic = pa
        if not being_pic:
            for k in ("alive", "face"):
                if isinstance(L.get(k), str):
                    being_pic = _resolve(_field(fields, L[k]).get("pic", ""), folder); wanted.append(f"being '{L[k]}'")
            if isinstance(L.get("poses"), list) and L["poses"]:
                being_pic = _resolve(_field(fields, str(L["poses"][0])).get("pic", ""), folder); wanted.append(f"being '{L['poses'][0]}'")
        if not being_pic and isinstance(L.get("thing"), str):
            being_pic = _resolve(_field(fields, L["thing"]).get("pic", ""), folder); wanted.append(f"thing '{L['thing']}'")
    if not place_pic:
        for name in sorted(fields or {}):
            pic = _resolve(_field(fields, name).get("pic", ""), folder)
            if pic and os.path.exists(pic) and not _field(fields, name).get("moment"):
                inf = _info(pic)
                if inf["w"] >= inf["h"]: place_pic = pic; break
    if change_pair:
        pa, pb, way, at, csecs = change_pair
        layers.append(PS.change(PS.place(pa), PS.place(pb), way, at, csecs))
    elif place_pic and os.path.exists(place_pic): layers.append(PS.place(place_pic))
    if being_pic and os.path.exists(being_pic): layers.append(PS.living(being_pic, near=.6, size=1, shift=(0, 0)))
    if not layers:
        if wanted and not asked_sky: raise ValueError(f"shot {(shot or {}).get('n') or '?'}: no painted picture for {', '.join(dict.fromkeys(wanted))}")
        layers = [PS.piece("sky")]
    plan = PS.film(layers, secs=secs, camera={"push": [1.02, 1.08]}, w=1920, h=1080, fps=60)
    try:
        return _transform(plan, shot if isinstance(shot, dict) else {}, fields, folder)
    except Exception:
        plan.update(w=W, h=H, fps=FPS); PS.check(plan); return plan


def _entries(plans, idx):
    entry = None
    if isinstance(plans, (list, tuple)) and 0 <= idx < len(plans): entry = plans[idx]
    elif isinstance(plans, dict): entry = plans.get(idx, plans.get(str(idx)))
    if isinstance(entry, list): return [e if isinstance(e, dict) else None for e in entry] or [None]
    return [entry if isinstance(entry, dict) else None]


def upright(plans, shots, fields, first, last, folder=None):
    """The same shots composed anew for 1080 x 1920 (never a cropped wide picture): shot indices first..last-1 of a painted film.

    plans is script["painted"]["plans"] (one plan a shot, or a list of cuts a shot), shots its shots, fields its field pictures and points.
    Missing plans are built from the shots and fields; a shot that cannot be composed upright falls back to the being alone on its place, slow push.
    """
    fields = fields or {}; shots = [s if isinstance(s, dict) else {} for s in (shots or [])]
    try: first = int(first)
    except (TypeError, ValueError): first = 0
    try: last = int(last)
    except (TypeError, ValueError): last = len(shots)
    first, last = _clamp(first, 0, len(shots)), _clamp(last, 0, len(shots))
    out = []
    for idx in range(first, last):
        shot = shots[idx]
        for entry in _entries(plans, idx):
            try:
                plan = entry if entry is not None else _build_plan(shot, fields, folder)
                made = _transform(plan, shot, fields, folder)
            except Exception:
                try: made = _build_plan(shot, fields, folder); made = _transform(made, shot, fields, folder)
                except Exception: made = _safe_plan(shot, fields, folder)
            out.append(made)
    return out


def draw(plans, folder, wd, out):
    """The upright plans drawn (paintlive) to one silent mp4 at their own 30 a second: frames in wd, joined by ffmpeg."""
    import cv2
    from whatifs import paintlive as PL
    os.makedirs(wd, exist_ok=True)
    frames = os.path.join(wd, "paint_frames"); os.makedirs(frames, exist_ok=True)
    n = 0
    def _already_keyed(path):
        try:
            from PIL import Image
            import numpy as np
            with Image.open(path) as im:
                if im.mode != "RGBA":
                    return False
                return int(np.array(im)[:, :, 3].min()) < 250
        except Exception:
            return False
    for P0 in plans or []:
        P = copy.deepcopy(P0)
        for L in P.get("layers") or []:
            if not isinstance(L, dict): continue
            subs = list(L["change"].values()) if isinstance(L.get("change"), dict) else []
            for sub in [L] + [q for q in subs if isinstance(q, dict)]:
                if isinstance(sub.get("pic"), str):
                    sub["pic"] = _resolve(sub["pic"], folder)
                    if (sub.get("green") or sub.get("magenta")) and _already_keyed(sub["pic"]):
                        sub.pop("green", None); sub.pop("magenta", None)
                if isinstance(sub.get("mask"), str): sub["mask"] = _resolve(sub["mask"], folder)
            if isinstance(L.get("pic"), str) and (L.get("green") or L.get("magenta")) and _already_keyed(L["pic"]):
                L.pop("green", None); L.pop("magenta", None)
            if isinstance(L.get("mask"), str): L["mask"] = _resolve(L["mask"], folder)
            for q in L.get("poses") or []:
                if isinstance(q, dict) and isinstance(q.get("pic"), str):
                    q["pic"] = _resolve(q["pic"], folder)
                    if (q.get("green") or q.get("magenta")) and _already_keyed(q["pic"]):
                        q.pop("green", None); q.pop("magenta", None)
                if isinstance(q, dict) and isinstance(q.get("mask"), str): q["mask"] = _resolve(q["mask"], folder)
        layers = PL.stage(P, folder)
        for k in range(max(1, int(round(P["secs"] * P["fps"])))):
            cv2.imwrite(os.path.join(frames, f"f{n:05d}.jpg"), PL.draw(P, layers, k), [cv2.IMWRITE_JPEG_QUALITY, 95]); n += 1
    fps = plans[0].get("fps", FPS) if plans else FPS
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{fps:g}", "-i", os.path.join(frames, "f%05d.jpg"),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                   check=True, timeout=1800)
    import shutil
    shutil.rmtree(frames, ignore_errors=True)
    return out
